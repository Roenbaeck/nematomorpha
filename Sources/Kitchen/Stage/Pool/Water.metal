// The live pool. Compiled together with Hall.metal, whose camera and helpers it uses.
//
// Waves: small-amplitude gravity waves on lane one, solved exactly in frequency space sixty times
// a second. Her body displaces the surface, the walls throw waves back and the lane rope damps them.
// The grid is a ten-metre stretch that follows her. It wraps round, so nothing is copied as it moves.
//
// Light: everything here is scene light, developed with the film response of the backgrounds.

constant int NX=512, NY=128;
constant float CELL=25./1280.;
constant float LENGTH=25., WIDTH=10., EDGE=2.5;
constant float TILE=3.2;
constant float AIR=1./1.333;

struct Limb {float4 a,b,u,v;};      // two ends with radii, and their velocities
struct Basin {
    int4 window;                    // first cell, first cell a step ago, limbs, starting afresh
    float4 step;                    // seconds, clock, horizontal, vertical pixels
    float4 eye;
};
struct Crest {float2 k; float size,phase,rate,spare0,spare1,spare2;};

float square(float x) {return x*x;}
int wrapped(int g) {return ((g%NX)+NX)%NX;}
int cellAt(int i,int first) {return first+wrapped(i-first);}

// How much of her stands in the water above a point of the floor, weighted towards the surface.
float column(float2 p,constant Limb* limbs,int count,thread float& near,thread float& froth,thread float& stir) {
    float most=0.;
    near=1.;froth=0.;stir=0.;
    for(int i=0;i<count;i++) {
        constant Limb& l=limbs[i];
        float2 d=l.b.xy-l.a.xy;
        float s=saturate(dot(p-l.a.xy,d)/max(1e-6,dot(d,d)));
        float3 q=mix(l.a.xyz,l.b.xyz,s);
        float r=mix(l.a.w,l.b.w,s),away=distance(p,q.xy);
        near=min(near,away-r);
        float half2=r*r-away*away;
        if(half2>0.) {
            float half1=sqrt(half2),top=min(0.,q.z+half1),low=q.z-half1;
            if(low<0.)most=max(most,(exp(5.*top)-exp(5.*low))*.2);
        }
        // Air is carried down where a limb breaks the surface at speed.
        float3 v=mix(l.u.xyz,l.v.xyz,s);
        float cut=exp(-square((q.z+.01)/(r+.05+.05*step(1.4,l.u.w))));
        float speed=length(v);
        float around=exp(-square(max(0.,away-r*.6)/(.028+.5*r)));
        froth+=around*cut*(smoothstep(1.15,3.2,speed)*1.6+smoothstep(.35,1.6,abs(v.z))*1.5)*l.u.w;
        stir+=around*exp(-max(0.,-q.z)*7.)*smoothstep(.3,1.9,speed);
    }
    return most;
}

kernel void disturb(uint2 id [[thread_position_in_grid]],constant Basin& q [[buffer(0)]],
                    constant Limb* limbs [[buffer(1)]],device const float4* water [[buffer(2)]],
                    device const float4* air [[buffer(3)]],device float4* nextWater [[buffer(4)]],
                    device float4* nextAir [[buffer(5)]],device float4* waves [[buffer(6)]]) {
    uint at=id.y*NX+id.x;
    int g=cellAt(int(id.x),q.window.x);
    // Beyond an end wall lies the mirror image of the pool. That is what a wall does to a wave.
    int m=g<0?-g-1:g>=1280?2559-g:g;
    float2 p=float2((float(m)+.5)*CELL,(float(id.y)+.5)*CELL);
    bool fresh=q.window.w!=0||m<q.window.y||m>=q.window.y+NX;
    uint from=id.y*NX+uint(wrapped(m));
    float4 w=fresh?float4(0):water[from];
    float dt=q.step.x,near,froth,stir;
    float4 a=0.;
    if(!fresh) {
        // Foam travels with the water at the surface, which swirls where she has stirred it.
        int row=int(id.y)*NX,l=wrapped(m-1),r=wrapped(m+1),up=min(int(id.y)+1,NY-1)*NX,low=max(int(id.y)-1,0)*NX;
        int c=wrapped(m);
        float2 run=float2(water[row+r].y-water[row+l].y,water[up+c].y-water[low+c].y)/(2.*CELL);
        float2 e=float2(.03,0.);
        #define EDDY(p) (cloud((p)*9.+q.step.y*.35)+.5*cloud((p)*21.-q.step.y*.6))
        run+=air[from].z*.16*float2(EDDY(p+e.yx)-EDDY(p-e.yx),EDDY(p-e.xy)-EDDY(p+e.xy))/.06*.12;
        #undef EDDY
        float2 back=clamp(run*dt/CELL,-3.,3.),o=float2(float(m),float(id.y))-back,f=fract(o);
        int2 g0=int2(metal::floor(o));
        int x0=wrapped(g0.x),x1=wrapped(g0.x+1),y0=clamp(g0.y,0,NY-1)*NX,y1=clamp(g0.y+1,0,NY-1)*NX;
        a=mix(mix(air[y0+x0],air[y0+x1],f.x),mix(air[y1+x0],air[y1+x1],f.x),f.y);
    }
    float body=column(p,limbs,q.window.z,near,froth,stir);
    float h=w.x+(fresh?0.:(body-w.z)*.74),flow=w.y;
    // The rope of floats takes most of a wave. Beyond it and at both ends of the stretch all is calm.
    float ends=min(float(g-q.window.x),float(q.window.x+NX-1-g))*CELL;
    float calm=9.*exp(-square((p.y-2.)/.07))+7.*smoothstep(2.08,2.42,p.y)+5.*smoothstep(1.,.0,ends);
    float keep=exp(-calm*dt);
    h*=keep;flow*=keep;
    float slack=smoothstep(2.05,1.9,p.y);
    float ragged=cloud(p*float2(19.,23.)+q.step.y*float2(1.3,-2.1));
    froth*=slack*(.12+1.75*ragged*ragged*(.5+cloud(p*61.-q.step.y*3.)));
    // Foam thins out within a second or two, the cloud of fine bubbles under it a little later.
    a.x=min(1.25,a.x*exp(-dt*(1.0+1.1*(1.-saturate(a.x))))+dt*froth*7.);
    a.y=min(1.2,a.y*exp(-dt*.85)+dt*froth*6.);
    a.z=min(1.,a.z*exp(-dt*.62)+dt*stir*4.*slack);
    a.w=body;
    nextWater[at]=float4(h,flow,body,near);
    nextAir[at]=a;
    waves[at]=float4(h,0.,flow,0.);
}

// Two complex numbers at a time: the height and the flow.
float4 turned(float4 v,float a) {
    float c=cos(a),s=sin(a);
    return float4(v.x*c-v.y*s,v.x*s+v.y*c,v.z*c-v.w*s,v.z*s+v.w*c);
}
template<int N> void transform(threadgroup float4* a,threadgroup float4* b,float sign,uint lane,uint lanes) {
    threadgroup float4* from=a;threadgroup float4* to=b;
    for(int n=1;n<N;n*=2) {
        for(uint j=lane;j<uint(N/2);j+=lanes) {
            uint k=j%n,out=(j/n)*n*2+k;
            float4 x=from[j],y=turned(from[j+N/2],sign*M_PI_F*float(k)/float(n));
            to[out]=x+y;to[out+n]=x-y;
        }
        threadgroup_barrier(mem_flags::mem_threadgroup);
        threadgroup float4* t=from;from=to;to=t;
    }
    // 512 takes nine passes and ends in the other half.
    if(from!=a) {
        for(uint j=lane;j<uint(N);j+=lanes)a[j]=from[j];
        threadgroup_barrier(mem_flags::mem_threadgroup);
    }
}
kernel void along(uint row [[threadgroup_position_in_grid]],uint lane [[thread_index_in_threadgroup]],
                  uint lanes [[threads_per_threadgroup]],device float4* waves [[buffer(6)]],
                  constant float& sign [[buffer(7)]],threadgroup float4* a [[threadgroup(0)]],
                  threadgroup float4* b [[threadgroup(1)]]) {
    device float4* line=waves+row*NX;
    for(uint i=lane;i<uint(NX);i+=lanes)a[i]=line[i];
    threadgroup_barrier(mem_flags::mem_threadgroup);
    transform<512>(a,b,sign,lane,lanes);
    float scale=sign>0.?1./float(NX):1.;
    for(uint i=lane;i<uint(NX);i+=lanes)line[i]=a[i]*scale;
}
kernel void across(uint col [[threadgroup_position_in_grid]],uint lane [[thread_index_in_threadgroup]],
                   uint lanes [[threads_per_threadgroup]],constant Basin& q [[buffer(0)]],
                   device float4* waves [[buffer(6)]],threadgroup float4* a [[threadgroup(0)]],
                   threadgroup float4* b [[threadgroup(1)]]) {
    const int M=2*NY;
    // The near wall is a mirror as well.
    for(uint i=lane;i<uint(M);i+=lanes)a[i]=waves[(i<uint(NY)?i:uint(M-1)-i)*NX+col];
    threadgroup_barrier(mem_flags::mem_threadgroup);
    transform<256>(a,b,-1.,lane,lanes);
    float dt=q.step.x,kx=float(int(col)<NX/2?int(col):int(col)-NX)*2.*M_PI_F/(float(NX)*CELL);
    for(uint i=lane;i<uint(M);i+=lanes) {
        float ky=float(int(i)<NY?int(i):int(i)-M)*2.*M_PI_F/(float(M)*CELL);
        float k=length(float2(kx,ky));
        if(k<1e-4){a[i]=0.;continue;}
        float up=k*tanh(min(1.5*k,8.)),pull=9.81+7.4e-5*k*k,rate=sqrt(up*pull);
        float c=cos(rate*dt),s=sin(rate*dt);
        float fade=exp(-dt*(.10+7.5e-4*k*k))*smoothstep(150.,95.,k);
        float4 z=a[i];
        a[i]=float4(c*z.xy+up/rate*s*z.zw,c*z.zw-rate/up*s*z.xy)*fade;
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    transform<256>(a,b,1.,lane,lanes);
    for(uint i=lane;i<uint(NY);i+=lanes)waves[i*NX+col]=a[i]/float(M);
}
kernel void settle(uint2 id [[thread_position_in_grid]],constant Basin& q [[buffer(0)]],
                   device float4* water [[buffer(4)]],device const float4* air [[buffer(5)]],
                   device const float4* waves [[buffer(6)]],texture2d<float,access::write> surface [[texture(0)]],
                   texture2d<float,access::write> froth [[texture(1)]]) {
    uint at=id.y*NX+id.x;
    float4 z=waves[at];
    water[at].xy=float2(z.x,z.z);
    uint row=id.y*NX,l=(id.x+NX-1)%NX,r=(id.x+1)%NX;
    uint below=(id.y>0?id.y-1:0)*NX,above=min(int(id.y)+1,NY-1)*NX;
    float2 slope=float2(waves[row+r].x-waves[row+l].x,waves[above+id.x].x-waves[below+id.x].x)/(2.*CELL);
    float h=.13*tanh(clamp(z.x/.13,-8.,8.));
    surface.write(float4(h,slope/(1.+.95*length(slope)),water[at].w),id);
    froth.write(air[at],id);
}

// The pool at rest is never quite still. A square of long-crested ripples from every side, repeated.
kernel void ripples(uint2 id [[thread_position_in_grid]],constant Crest* crests [[buffer(0)]],
                    constant float2& clock [[buffer(1)]],texture2d<float,access::write> tile [[texture(0)]]) {
    float2 p=(float2(id)+.5)*TILE/256.;
    float3 sum=0.;
    for(int i=0;i<int(clock.y);i++) {
        constant Crest& c=crests[i];
        float a=dot(c.k,p)-c.rate*clock.x+c.phase,s=sin(a);
        sum+=c.size*float3(cos(a),-c.k*s);
    }
    tile.write(float4(sum,dot(sum.yz,sum.yz)),id);
}
// Light follows the ripples down and gathers on the floor.
kernel void gather(uint2 id [[thread_position_in_grid]],texture2d<float> tile [[texture(0)]],
                   device atomic_uint* floor [[buffer(0)]]) {
    constexpr sampler s(filter::linear,address::repeat);
    float2 uv=(float2(id)+.5)/512.;
    float2 slope=tile.sample(s,uv,level(0.)).yz;
    float2 at=(uv*TILE+slope*.25*1.45)/TILE*256.-.5,f=fract(at);
    int2 g=int2(metal::floor(at));
    for(int k=0;k<4;k++) {
        int2 o=int2(k&1,k>>1),c=(g+o)&255;
        float w=(o.x?f.x:1.-f.x)*(o.y?f.y:1.-f.y);
        atomic_fetch_add_explicit(&floor[c.y*256+c.x],uint(w*256.),memory_order_relaxed);
    }
}
kernel void spread(uint2 id [[thread_position_in_grid]],device atomic_uint* floor [[buffer(0)]],
                   device uint* light [[buffer(1)]],texture2d<float,access::write> caustics [[texture(1)]]) {
    float sum=0.;
    for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++) {
        int2 c=(int2(id)+int2(x,y))&255;
        sum+=float(light[c.y*256+c.x])*(x==0?2.:1.)*(y==0?2.:1.);
    }
    caustics.write(float4(sum/(16.*1024.)),id);
}
kernel void darken(uint id [[thread_position_in_grid]],device uint* light [[buffer(0)]]) {light[id]=0;}

// ---------------------------------------------------------------------------------------------

constexpr sampler repeating(filter::linear,mip_filter::linear,address::repeat,max_anisotropy(8));
constexpr sampler laneTex(filter::linear,mip_filter::linear,s_address::repeat,t_address::clamp_to_edge);
constexpr sampler smoothTex(filter::linear,mip_filter::linear,address::clamp_to_edge);

float3 develop(float3 light,texture2d<float> tone) {
    float3 x=saturate((log2(max(light*.6286,1e-4))+10.)/16.)*31.;
    float z=min(floor(x.b),30.);
    float2 uv=float2(x.r+.5,(x.g+.5)*32.)/1024.;
    uv=float2((x.r+.5)/1024.,(x.g+.5)/32.);
    float3 a=tone.sample(linearTex,uv+float2(z/32.,0)).rgb,b=tone.sample(linearTex,uv+float2((z+1.)/32.,0)).rgb;
    return mix(a,b,x.b-z);
}
// The hall in any direction from the water, seen from the mirrored camera.
float3 hallLight(float3 d,float blur,texture2d<float> mirror) {
    d.y=max(abs(d.y),.02);
    float across=atan2(d.x,d.y),up=asin(clamp(d.z/length(d),-1.,1.));
    up=max(up,.030);
    float2 uv=float2(across/M_PI_F+.5,1.-up/(70.*M_PI_F/180.));
    return exp2(mirror.sample(smoothTex,uv,level(blur)).rgb*16.-10.);
}
float4 curved(texture2d<float> t,float2 uv,float2 size) {
    // A cubic spline in four reads. Between two cells of the grid a straight line would show as a facet.
    float2 p=uv*size-.5,i=floor(p),f=p-i;
    float2 w0=(1.-f)*(1.-f)*(1.-f)/6.,w3=f*f*f/6.,w1=2./3.-f*f*(1.-.5*f),w2=1.-w0-w1-w3;
    float2 a=w0+w1,b=w2+w3,x=(i-.5+w1/a)/size,y=(i+1.5+w3/b)/size;
    return (t.sample(laneTex,float2(x.x,x.y),level(0.))*a.x+t.sample(laneTex,float2(y.x,x.y),level(0.))*b.x)*a.y
          +(t.sample(laneTex,float2(x.x,y.y),level(0.))*a.x+t.sample(laneTex,float2(y.x,y.y),level(0.))*b.x)*b.y;
}
float2 lane(float2 p) {return float2(p.x/(float(NX)*CELL),p.y/EDGE);}
float inLane(float2 p,constant Basin& q) {
    float x=p.x/CELL-float(q.window.x);
    return smoothstep(4.,24.,min(x,float(NX)-x))*smoothstep(EDGE-.02,EDGE-.3,p.y)*step(0.,p.y);
}
struct Swell {float h; float2 slope; float lost,churn;};
Swell swell(float2 p,float2 dx,float2 dy,bool fine,constant Basin& q,texture2d<float> tile,
            texture2d<float> surface,texture2d<float> froth) {
    const float2x2 aslant=float2x2(float2(.809,.588),float2(-.588,.809));
    float2 u=p/TILE,w=(aslant*p)/(TILE*.58)+.37;
    float4 a=tile.sample(repeating,u,gradient2d(dx/TILE,dy/TILE));
    float4 b=tile.sample(repeating,w,gradient2d(aslant*dx/(TILE*.58),aslant*dy/(TILE*.58)));
    Swell s;
    s.h=a.x+b.x*.30;
    s.slope=a.yz+(float2(b.y,b.z)*aslant)*.52;
    // Ripples too small for the pixel make the reflection wider instead.
    s.lost=max(0.,a.w-dot(a.yz,a.yz))+.27*max(0.,b.w-dot(b.yz,b.yz));
    s.churn=0.;
    float here=inLane(p,q);
    if(here>0.) {
        float4 z=curved(surface,lane(p),float2(NX,NY));
        s.churn=froth.sample(laneTex,lane(p),level(1.)).z*here;
        s.h+=z.x*here;
        s.slope+=z.yz*here;
        if(fine) {
            // A steep wave carries small ripples on its back. Without them it would look like oil.
            float2 k=p/(TILE*.31)+float2(-.016,.021)*q.step.y;
            float4 c=tile.sample(repeating,k,gradient2d(dx/(TILE*.31),dy/(TILE*.31)));
            float steep=min(.62,length(z.yz)*2.4)*here;
            s.slope+=c.yz*steep;
            s.lost+=max(0.,c.w-dot(c.yz,c.yz))*steep*steep;
        }
        if(fine&&s.churn>.01) {
            // Broken water where a hand or a foot has just been.
            float2 k=p/(TILE*.17)+float2(.02,.013)*q.step.y;
            float4 c=tile.sample(repeating,k,gradient2d(dx/(TILE*.17),dy/(TILE*.17)));
            float4 d=tile.sample(repeating,(aslant*p)/(TILE*.093)-.011*q.step.y,gradient2d(aslant*dx/(TILE*.093),aslant*dy/(TILE*.093)));
            s.slope+=(c.yz*.75+d.yz*.55)*s.churn;
            s.h+=(c.x*.06+d.x*.03)*s.churn;
        }
    }
    return s;
}
float2 cellular(float2 p) {
    float2 g=floor(p);
    float2 best=8.;
    for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++) {
        float2 c=g+float2(x,y);
        float2 o=c+.5+.42*float2(sin(hash(c)*41.),sin(hash(c+17.3)*37.))-p;
        float d=dot(o,o);
        if(d<best.x)best=float2(d,best.x);else best.y=min(best.y,d);
    }
    return sqrt(best);
}
// Foam: closed and lumpy where there is much of it, a net of bubbles as it thins, then single specks.
float lace(float2 p,float amount,float time,float px,thread float& lumps) {
    lumps=.5;
    if(amount<.01)return 0.;
    float2 drift=.012*float2(sin(p.y*17.+time*.9),sin(p.x*15.-time*.8));
    p+=drift;
    float2 a=cellular(p*27.),b=cellular(p*69.+3.7);
    float fine=saturate(1.4-px*150.);
    float net=(1.-smoothstep(.0,.30,a.y-a.x))*.6+(1.-smoothstep(.0,.36,b.y-b.x))*.4;
    net=mix(.42,net,fine);
    float broad=cloud(p*9.)*.42+cloud(p*23.)*.33+cloud(p*61.)*.25;
    float clump=smoothstep(.22,.78,broad);
    lumps=saturate(clump*.62+(1.-b.x)*.55*fine+.22*(1.-fine)-.08);
    float full=saturate(amount)*(.25+1.05*clump);
    // Closed only in the thickest clumps. Around them the bubbles hang together in strings.
    float strings=smoothstep(.05,.50,full)*smoothstep(1.0-full*.95,1.36-full*.75,net+.24);
    return saturate(strings*.80+smoothstep(.72,1.25,full+.22*net)*.75);
}
float grout(float2 p,float size,float2 across) {
    float2 f=abs(fract(p/size)-.5);
    float2 w=max(across/size,.004);
    float2 line=smoothstep(.5-.016-w,.5-.016+w,f);
    return max(line.x,line.y)*saturate(1.2-max(w.x,w.y)*3.);
}
constant float3 DIM=float3(.42,.075,.050);           // what a metre of water takes
constant float3 GLOW=float3(.030,.300,.345);         // and what it gives back
float3 bottom(float3 at,float3 ray,float2 blur,constant Basin& q,texture2d<float> tile,texture2d<float> caustics,
              texture2d<float> surface,texture2d<float> froth,thread float& path) {
    // Floor, then the walls.
    float slope=.04;
    float t=(-1.10-slope*at.x-at.z)/(ray.z+slope*ray.x);
    int side=0;
    if(ray.y>1e-4){float w=(WIDTH-at.y)/ray.y;if(w<t){t=w;side=1;}}
    else if(ray.y<-1e-4){float w=-at.y/ray.y;if(w<t){t=w;side=1;}}
    if(ray.x>1e-4){float w=(LENGTH-at.x)/ray.x;if(w<t){t=w;side=2;}}
    else if(ray.x<-1e-4){float w=-at.x/ray.x;if(w<t){t=w;side=2;}}
    t=max(t,0.);
    path=t;
    float3 p=at+ray*t;
    float3 base;
    float deep=-p.z;
    if(side==0) {
        base=float3(.040,.43,.55)*(1.-.42*grout(p.xy,.124,blur*(1.+deep)));
        base*=.95+.10*cloud(floor(p.xy/.124)*7.31);
        float y=abs(p.y-1.-2.*round((p.y-1.)*.5)),w=.012+blur.y*(1.+deep);
        float line=smoothstep(.11+w,.11-w,y);
        if(p.y>10.||p.y<0.)line=0.;
        base=mix(base,float3(.012,.072,.135),line);
    } else {
        base=side==1?float3(.58,.60,.54):float3(.66,.68,.64);
        float2 g=side==1?p.xz:p.yz;
        base*=1.-.30*grout(g,.153,blur*(1.+t));
        float y=abs(p.y-1.-2.*round((p.y-1.)*.5));
        if(side==2)base=mix(base,float3(.012,.072,.135),smoothstep(.12,.10,y)*smoothstep(.62,.60,deep-.6)*step(.6,deep));
    }
    // Lamps overhead, and daylight that comes in low over the far side.
    float2 lit=p.xy+float2(0.,.30)*deep;
    float focus=smoothstep(.1,1.2,deep);
    float net=caustics.sample(repeating,lit/TILE,level(1.2+2.*(1.-focus))).x;
    float net2=caustics.sample(repeating,(p.xy-float2(.1,.06)*deep)/TILE*1.31+.21,level(2.)).x;
    float dapple=mix(1.,.38+.50*net+.12*net2*net2,focus*.92);
    float shade=1.;
    float2 over=p.xy+float2(.0,.16)*deep;
    float here=inLane(over,q);
    if(here>0.) {
        float2 u=lane(over);
        float blurry=2.2+1.2*deep;
        shade-=here*min(.62,3.6*froth.sample(laneTex,u,level(blurry)).w+.25*froth.sample(laneTex,u,level(blurry)).y);
        float2 e=float2(.055,0.);
        float bend=surface.sample(laneTex,lane(over+e.xy),level(0.)).y-surface.sample(laneTex,lane(over-e.xy),level(0.)).y
                  +surface.sample(laneTex,lane(over+e.yx),level(0.)).z-surface.sample(laneTex,lane(over-e.yx),level(0.)).z;
        dapple*=clamp(1.-bend/.11*.25*deep*.55*here,.45,2.1);
    }
    float3 down=exp(-DIM*deep*1.15);
    float window=mix(.86,1.16,smoothstep(0.,10.,p.y));
    float3 light=float3(.94,.99,1.01)*1.42*window*dapple*shade*down;
    if(side!=0)light*=mix(.72,.60,smoothstep(0.,1.2,deep));
    return base*light;
}
struct Lit {float4 colour [[color(0)]]; float depth [[depth(any)]];};
float3 graded(float3 c,float2 pos,float grain) {
    float vignette=1.-.295*smoothstep(.23,.64,length(pos));
    return (c*float3(.95,.992,1.)+.007)*vignette+(grain-.5)*.021;
}
// The two sheets of the gallery window lie between every camera and the pool.
float3 throughPane(float3 l) {return l*float3(.703,.790,.781)+float3(.010,.012,.012);}

fragment Lit pool(Wall input [[stage_in]],constant Hall& h [[buffer(1)]],constant Basin& q [[buffer(3)]],
                  texture2d<float> image [[texture(0)]],texture2d<float> mask [[texture(1)]],
                  texture2d<float> mirror [[texture(2)]],texture2d<float> tone [[texture(3)]],
                  texture2d<float> tile [[texture(4)]],texture2d<float> surface [[texture(5)]],
                  texture2d<float> froth [[texture(6)]],texture2d<float> caustics [[texture(7)]],
                  texture2d<float> below [[texture(8)]],texture2d<float> sunk [[texture(9)]],
                  texture2d<float> doubled [[texture(10)]]) {
    float t=h.forward.w;
    float2 uv=input.uv,pos=(uv-.5)*float2(1,-.5);
    float3 v=h.forward.xyz+(h.right.xyz*pos.x+h.up.xyz*pos.y)/h.eye.w;
    if(h.movement.w>.5) {
        float2 sensor=float2(dot(v,h.bakedRight.xyz),-2.*dot(v,h.bakedUp.xyz));
        uv=.5+h.bakedForward.w*sensor/dot(v,h.bakedForward.xyz);
    }
    float3 c=image.sample(linearTex,uv).rgb;
    float open=mask.sample(linearTex,uv).r;
    Lit o;
    o.depth=.99999;
    v=normalize(v);
    float3 at=h.eye.xyz-h.eye.z*v/min(-.0001,v.z);
    float2 dx=dfdx(at.xy),dy=dfdy(at.xy);
    if(open>.002&&v.z<-.01) {
        // Where the line of sight meets the moving surface.
        for(int i=0;i<3;i++) {
            Swell s=swell(at.xy,dx,dy,false,q,tile,surface,froth);
            at=h.eye.xyz+(s.h-h.eye.z)*v/v.z;
        }
        at.xy=clamp(at.xy,float2(.001),float2(LENGTH,WIDTH)-.001);
        Swell s=swell(at.xy,dx,dy,true,q,tile,surface,froth);
        at.z=s.h;
        float3 n=normalize(float3(-s.slope,1.));
        float facing=dot(-v,n);
        if(facing<.06){n=normalize(n-v*(.06-facing));facing=.06;}
        // How much the slope changes from this pixel to the next, read off the surface itself.
        float2 sx=swell(at.xy+dx,dx,dy,true,q,tile,surface,froth).slope-s.slope;
        float2 sy=swell(at.xy+dy,dx,dy,true,q,tile,surface,froth).slope-s.slope;
        float2 turn=abs(sx)+abs(sy);
        float rough=sqrt(s.lost+.0004+.003*s.churn+min(.05,.18*dot(turn,turn)));
        float f=.0204+.9796*pow(1.-facing,5.)/(1.+6.*rough);
        float3 up=reflect(v,n);
        up.z=max(up.z,.02);
        // How much of the hall one pixel takes in, counted in pixels of the mirrored picture.
        float3 seen=hallLight(up,clamp(log2(max(rough*110.,length(turn)*1000.)),0.,6.5),mirror);
        // Her own reflection, and the part of her under the surface, both bent by the slope.
        float2 dims=q.step.zw,here=input.clip.xy/dims;
        #define LOOK(p) (project(p,h).xy/project(p,h).w*float2(.5,-.5)+.5)
        float2 centre=LOOK(at);
        float2 swayUp=LOOK(at-float3(s.slope*.22,0.))-centre;
        float2 tall=float2(below.get_width(),below.get_height());
        #define WIDEN(k) max(0.,log2(max(length((LOOK(at+float3(sx*(k),0.))-centre)*tall),length((LOOK(at+float3(sy*(k),0.))-centre)*tall))+1e-4))
        float4 twin=doubled.sample(smoothTex,here+swayUp,level(min(5.,WIDEN(.22))));
        seen=mix(seen,twin.rgb/max(twin.a,.001),saturate(twin.a));
        float3 down=refract(v,n,AIR);
        float path;
        float3 under=bottom(at,down,abs(dx)+abs(dy)+.45*turn,q,tile,caustics,surface,froth,path);
        // Roughly how deep she lies here. Taken from a blurred picture, so that the bending never jumps.
        float close=below.sample(smoothTex,here,level(4.)).a;
        float depth=close>.004?clamp(sunk.sample(smoothTex,here,level(4.)).r/close,.04,.6):.15;
        float2 bent=here+(LOOK(at+float3(s.slope*.36*depth,0.))-centre);
        float wide=min(5.,WIDEN(.36*depth));
        float4 her=below.sample(smoothTex,bent,level(wide));
        depth=sunk.sample(smoothTex,bent,level(wide)).r/max(her.a,.001);
        float cover=saturate(her.a);
        float reach=mix(path,min(path,max(0.,depth+s.h)/max(.3,-down.z)),cover);
        under=mix(under,her.rgb/max(her.a,.001),cover);
        float3 clear=exp(-DIM*reach);
        float haze=1.-exp(-.62*reach);
        under=under*clear+GLOW*haze*.62;
        float3 light=mix(under,seen,f);
        float inside=inLane(at.xy,q);
        if(inside>0.) {
            float4 air=froth.sample(laneTex,lane(at.xy),level(0.))*inside;
            // A cloud of fine bubbles below, foam on top.
            float cloudy=saturate(air.y*(.30+.85*cloud(at.xy*float2(7.,9.)+s.slope*.3)))*.66;
            light=mix(light,mix(float3(.30,.62,.66),seen,f),cloudy);
            float lumps,foam=lace(at.xy+s.slope*.02,saturate(air.x),t,length(dx)+length(dy),lumps);
            float3 white=float3(.80,.90,.92)*(.34+.86*lumps)*(.72+.6*saturate(n.y*1.6+.35));
            light=mix(light,white,foam*.86);
        }
        float3 water=develop(throughPane(light),tone);
        c=mix(c,water,open);
        if(open>.5)o.depth=1.-.12/max(.13,dot(at-h.eye.xyz,h.forward.xyz));
    }
    float grain=hash(floor(uv*float2(2160,1080))+floor(t*19.)*.37);
    o.colour=float4(graded(c,pos,grain),1.);
    return o;
}

// ---------------------------------------------------------------------------------------------
// The swimmer: above the surface, through it, and upside down in it.

struct Bather {
    float4 clip [[position]];
    float3 p,n,albedo,rest;
    float2 uv,plate;
    float kind;
};
constant int ABOVE=0, BELOW=1, MIRRORED=2;
Bather placed(float3 p,float3 n,float3 albedo,float3 rest,float2 uv,float kind,int view,constant Hall& h) {
    Bather o;
    float4 clip;
    if(view==MIRRORED)clip=project(float3(p.xy,-p.z),h);
    else if(view==BELOW&&p.z<0.) {
        // Where the ray from this point leaves flat water on its way to the camera.
        float2 d=p.xy-h.eye.xy;
        float far=length(d),deep=-p.z,up=h.eye.z,s=far*up/(up+deep*.6);
        for(int i=0;i<4;i++) {
            float a=sqrt(s*s+up*up),r=far-s,b=sqrt(r*r+deep*deep);
            float g=s/a-1.333*r/b,slope=up*up/(a*a*a)+1.333*deep*deep/(b*b*b);
            s=clamp(s-g/slope,0.,far);
        }
        float3 leaves=float3(h.eye.xy+d*(s/max(far,1e-4)),0.);
        clip=project(leaves,h);
        float w=clip.w+distance(p,leaves);
        clip=float4(clip.xy/clip.w*w,w-.12,w);
    } else clip=project(p,h);
    o.clip=clip;o.p=p;o.n=n;o.albedo=albedo;o.rest=rest;o.uv=uv;o.kind=kind;
    // The place on the background, for whatever stands in front of her.
    float3 ray=(view==MIRRORED?float3(p.xy,-p.z):p)-h.eye.xyz;
    o.plate=.5+h.bakedForward.w*float2(dot(ray,h.bakedRight.xyz),-2.*dot(ray,h.bakedUp.xyz))/dot(ray,h.bakedForward.xyz);
    return o;
}
vertex Bather bather(uint id [[vertex_id]],device const Local* data [[buffer(0)]],constant Hall& h [[buffer(1)]],
                     constant float4x4* pose [[buffer(2)]],constant int& view [[buffer(4)]]) {
    Local a=data[id];
    uint4 j=uint4(a.joint,a.joint>>8,a.joint>>16,a.joint>>24)&255u;
    float4 w=unpack_unorm4x8_to_float(a.weight);
    float4x4 m=pose[j.x]*w.x+pose[j.y]*w.y+pose[j.z]*w.z+pose[j.w]*w.w;
    return placed((m*float4(a.p.xyz,1.)).xyz,(m*float4(a.n.xyz,0.)).xyz,float3(a.n.w,a.tint.xy),a.p.xyz,a.uv.xy,a.p.w,view,h);
}
vertex Bather cap(uint id [[vertex_id]],uint piece [[instance_id]],constant Hall& h [[buffer(1)]],
                  constant float4x4* pose [[buffer(2)]],constant int& view [[buffer(4)]]) {
    Form f=worn(id,piece,h);
    return placed((pose[4]*float4(f.p,1.)).xyz,(pose[4]*float4(f.n,0.)).xyz,f.albedo,f.p,grid(id),float(piece),view,h);
}
float3 wetLook(Bather i,float3 v,float brim,float under,constant Hall& h,constant Basin& q,
               texture2d<float> skin,texture2d<float> mirror,texture2d<float> caustics) {
    bool flesh=abs(i.kind-16.)<.1,suit=abs(i.kind-17.)<.1;
    float3 n=normalize(i.n);
    float ao=flesh||suit?clamp(i.albedo.x,.2,1.):1.;
    float3 base;
    if(flesh) {
        base=pow(skin.sample(smoothTex,i.uv).rgb,float3(2.2))*float3(.86,.66,.56);
        // Arms and shoulders flush with the work, and the cold.
        base*=float3(1.02,.94,.92)+.05*(cloud(i.rest.xz*43.)-.5);
    } else if(suit)base=float3(.0135,.0225,.0500);
    else base=pow(i.albedo,float3(2.2))*.85;
    float height=i.p.z-brim;
    // Water runs off in sheets. It lies thick near the surface and thins higher up.
    float film=mix(1.,.55,smoothstep(.02,.22,height));
    float2 g=i.rest.xy*float2(70.,46.)+i.rest.z*float2(23.,-61.);
    float3 bump=float3(cloud(g)-.5,cloud(g+31.)-.5,cloud(g+57.)-.5);
    float3 wet=normalize(n+bump*(flesh?.16:.10)+(cloud(g*2.7+h.forward.w*2.)-.5)*.10*film);
    // Broad light: ceiling and lamps above, daylight from the far windows, green from the pool below.
    float3 sky=hallLight(normalize(float3(n.x*.5,abs(n.y)*.6+.45,max(n.z,.0)+.55)),6.5,mirror);
    float3 light=sky*(.34+.66*saturate(n.z*.6+.5))*ao*1.05;
    light+=float3(.98,1.02,1.06)*.62*saturate(dot(n,normalize(float3(-.10,.72,.62)))*.8+.2)*ao;
    light+=float3(1.05,.98,.88)*.45*saturate(n.z*.85+.15)*ao;
    light+=float3(.10,.42,.46)*.55*saturate(.45-.55*n.z)*exp(-max(0.,height)*1.6)*mix(.6,1.,ao);
    if(flesh)light+=float3(.10,.030,.018)*saturate(.55-abs(dot(n,normalize(float3(-.1,.72,.62)))));
    float3 l=base*light;
    if(under>.5) {
        if(i.kind<.5)l*=float3(1.45,1.1,1.1);
        float net=caustics.sample(repeating,(i.p.xy+float2(0,.3)*max(0.,-i.p.z))/TILE*1.4,level(1.)).x;
        return l*float3(.80,.93,.93)*(.76+.36*net*saturate(n.z+.3));
    }
    float facing=saturate(dot(wet,v));
    float gloss=.024+.976*pow(1.-facing,5.);
    l=mix(l,hallLight(reflect(-v,wet),flesh?2.8:suit?4.6:3.0,mirror),saturate(gloss*film*(suit?.42:.88)+(i.kind<.5?.03:0.)));
    float3 lamp=normalize(float3(.12,.30,1.));
    float half1=saturate(dot(wet,normalize(v+lamp)));
    l+=(suit?pow(half1,18.)*.035:pow(half1,flesh?46.:70.)*.10+pow(half1,240.)*.30)*film*float3(1.,.97,.92)*ao;
    if(i.kind==1.||i.kind==2.)l=mix(l,hallLight(reflect(-v,n),2.,mirror)*float3(.55,.85,1.),.30);
    if(i.kind<.5) {
        float seam=abs(sin(i.uv.x*6.283185))*(1.-i.uv.y);
        l+=.05*smoothstep(.022,.002,seam);
        l*=1.+.10*sin(i.uv.x*67.+i.uv.y*4.)*(1.-i.uv.y);
    }
    // The last centimetre stands in a clinging edge of water.
    l=mix(l,l*float3(.62,.80,.84),smoothstep(.030,.004,height)*.7);
    return l;
}
#define BATHER Bather i [[stage_in]],constant Hall& h [[buffer(1)]],constant Basin& q [[buffer(3)]],\
    texture2d<float> skin [[texture(0)]],texture2d<float> mask [[texture(1)]],texture2d<float> mirror [[texture(2)]],\
    texture2d<float> tone [[texture(3)]],texture2d<float> tile [[texture(4)]],texture2d<float> surface [[texture(5)]],\
    texture2d<float> froth [[texture(6)]],texture2d<float> caustics [[texture(7)]]
fragment float4 surfaced(BATHER) {
    float level1=curved(surface,lane(i.p.xy),float2(NX,NY)).x;
    if(i.p.z<level1-.05)discard_fragment();
    float3 v=normalize(h.eye.xyz-i.p);
    float3 l=wetLook(i,v,level1,0.,h,q,skin,mirror,caustics);
    float front=mask.sample(linearTex,i.plate).g;
    float2 pos=((h.crop.xy+(i.clip.xy/q.step.zw*2.-1.)*.5*h.crop.zw)-.5)*float2(1,-.5);
    float grain=hash(floor(i.clip.xy)+floor(h.forward.w*19.)*.37);
    return float4(graded(develop(throughPane(l),tone),pos,grain),1.-front);
}
struct Sunk {float4 colour [[color(0)]]; float depth [[color(1)]];};
fragment Sunk submerged(BATHER) {
    float level1=curved(surface,lane(i.p.xy),float2(NX,NY)).x;
    if(i.p.z>level1+.02)discard_fragment();
    float3 v=normalize(h.eye.xyz-i.p);
    return {float4(wetLook(i,v,level1,1.,h,q,skin,mirror,caustics),1.),max(0.,-i.p.z)};
}
fragment float4 reflected(BATHER) {
    if(i.p.z<-.01)discard_fragment();
    float3 v=normalize(float3(h.eye.xy,-h.eye.z)-i.p);
    return float4(wetLook(i,v,-1.,0.,h,q,skin,mirror,caustics),1.);
}

// Drops thrown up where a hand or a foot goes in, and those that run off her arm on the way forward.
struct Bead {float4 clip [[position]]; float2 uv,plate; float alpha,size;};
vertex Bead beads(uint id [[vertex_id]],uint piece [[instance_id]],constant Hall& h [[buffer(1)]],
                  constant float4* hit [[buffer(2)]]) {
    float2 seed=float2(piece%17,piece/17)+hit[0].xy*7.;
    float late=hash(seed*float2(5.18,7.89)),k=hash(seed*float2(6.517,2.314)),m=hash(seed*float2(3.23,8.98));
    float age=hit[0].z-.11*late*late;
    float2 dir=path(6.283185*hash(seed*float2(1.47,6.389)));
    float force=hit[0].w;
    // Most are thrown forward and outward in a low fan. A few climb.
    float climb=(.55+1.75*k*k)*sqrt(force);
    float2 flow=dir*(.18+.75*m)*(.4+.6*force)+hit[1].xy*(.35+.3*k);
    float drag=1.-.35*age;
    float3 start=float3(hit[0].xy+dir*(.02+.05*m),.0),at=start+float3(flow*age*drag,age*(climb-4.9*age));
    float3 speed=float3(flow,climb-9.81*age);
    float2 uv=float2(id==1||id==2||id==4?1.:-1.,id==2||id==4||id==5?1.:-1.);
    float radius=.0011+.0042*pow(hash(seed*float2(9.229,3.98)),4.);
    // A drop in flight draws a short line, as long as the shutter is open.
    float4 a=project(at,h),b=project(at-speed*.011,h);
    float2 screenA=a.xy/a.w,screenB=b.xy/b.w,line=(screenA-screenB)*float2(h.right.w,1.);
    float long1=length(line);
    float2 along=long1>1e-6?line/long1:float2(1,0),across=float2(-along.y,along.x);
    float scale=2.*h.eye.w*2./h.crop.w/a.w;
    float2 offset=along*uv.x*(radius*scale+long1*.5)+across*uv.y*radius*scale;
    float2 middle=(screenA+screenB)*.5+offset/float2(h.right.w,1.);
    float alpha=age>0.&&at.z>.0?(.55+.45*k)*smoothstep(0.,.012,at.z):0.;
    alpha*=min(1.,radius*scale/(radius*scale+long1*.35)+.25);
    Bead o;
    o.clip=float4(middle*a.w,a.z,a.w);
    o.uv=uv;o.alpha=alpha;o.size=radius;
    float3 ray=at-h.eye.xyz;
    o.plate=.5+h.bakedForward.w*float2(dot(ray,h.bakedRight.xyz),-2.*dot(ray,h.bakedUp.xyz))/dot(ray,h.bakedForward.xyz);
    return o;
}
fragment float4 beadLight(Bead i [[stage_in]],constant Hall& h [[buffer(1)]],texture2d<float> mask [[texture(1)]],
                          texture2d<float> mirror [[texture(2)]],texture2d<float> tone [[texture(3)]]) {
    float r=dot(i.uv,i.uv);
    float a=i.alpha*(1.-smoothstep(.45,1.,r))*(1.-mask.sample(linearTex,i.plate).g);
    if(a<.02)discard_fragment();
    // A drop shows the hall upside down, with a bright rim.
    float3 l=hallLight(normalize(float3(-i.uv.x*.8,.8,.5-i.uv.y*.6)),4.,mirror)*(.75+.5*smoothstep(.2,.9,r));
    l+=smoothstep(.12,.0,length(i.uv-float2(-.3,.35)))*1.6;
    return float4(develop(throughPane(l),tone),a);
}

// Breath on the gallery window lies in front of everything.
fragment float4 breath(Wall input [[stage_in]],constant Hall& h [[buffer(1)]],texture2d<float> image [[texture(0)]]) {
    float2 uv=input.uv;
    float grain=hash(floor(uv*float2(2160,1080))+floor(h.forward.w*19.)*.37);
    float drop,cover=condensation(uv,grain,h,drop);
    if(cover<.002)discard_fragment();
    float3 c=misted(uv,grain,cover,h,image)+(drop*(.17)+.043*(grain-.5));
    return float4(graded(c,(uv-.5)*float2(1,-.5),grain),saturate(cover));
}
