#include <metal_stdlib>
using namespace metal;

// The frame and all the moving objects look through the same 36 mm camera.
// All colours are in display space except the desk actor's lighting.
struct Hall {
    float4 eye, forward, right, up; // lens / 36, seconds, aspect, Elin's shift
    float4 crop, window;           // centre, extent / depth sign, condensation, wipe
    float4 swimmer;                // head x, direction, prone, head y
    float4 cup;
    float4 movement;               // sip, glance, mouth, still view
    float4 leftHand, rightHand;    // fingertips in the pool
    float4 bakedForward, bakedRight, bakedUp;
};
constexpr sampler linearTex(filter::linear, address::clamp_to_edge);
float hash(float2 p) {
    return fract(52.982*fract(dot(p,float2(.06711056,.00583715))));
}
float cloud(float2 p) {
    float2 g=floor(p), u=fract(p);
    u=u*u*(3.-2.*u);
    return mix(mix(hash(g),hash(g+float2(1,0)),u.x),
               mix(hash(g+float2(0,1)),hash(g+1.),u.x),u.y);
}
float2 screen(float2 uv, constant Hall& h) {
    return (uv-h.crop.xy)*float2(2,-2)/h.crop.zw;
}
float4 project(float3 p, constant Hall& h) {
    float3 d=p-h.eye.xyz;
    float w=max(.01,dot(d,h.forward.xyz));
    float2 uv=.5+h.eye.w*float2(dot(d,h.right.xyz),-2*dot(d,h.up.xyz))/w;
    return float4(screen(uv,h)*w,w-.12,w);
}
float2 rotate(float2 a, float t) {
    float s=sin(t), c=cos(t);
    return float2(a.x*c-a.y*s,a.x*s+a.y*c);
}
// At the first window the metal frame and a pole for the backstroke
// flags pass between the camera and lane one. Test the same sight line
// for the wake, submerged skin and spray, including at a grazing angle.
bool obstructed(float2 d, constant Hall& h) {
    if(h.movement.w<.5)return false;
    if(h.eye.x<3.) {
        float2 jamb=float2(2.953,-1.93)-h.eye.xy;
        if(d.x*jamb.y>d.y*jamb.x)return true;
    }
    float2 pole=float2(h.eye.x>12.?20.:5.,-.74)-h.eye.xy;
    return abs(d.x*pole.y-d.y*pole.x)<.024*length(d);
}
struct Wall {float4 clip [[position]]; float2 uv;};
vertex Wall wall(uint i [[vertex_id]], constant Hall& h [[buffer(1)]]) {
    float2 xy=float2(i==1?3:-1,i==2?3:-1);
    return {float4(xy,1,1),h.crop.xy+xy*float2(.5,-.5)*h.crop.zw};
}
float2 path(float a) { return float2(cos(a),sin(a)); }
fragment float4 gallery(Wall input [[stage_in]],constant Hall& h [[buffer(1)]],
                        texture2d<float> image [[texture(0)]]) {
    float t=h.forward.w;
    float2 uv=input.uv;
    float2 pos=(uv-.5)*float2(1,-.5);
    float3 v=h.forward.xyz+(h.right.xyz*pos.x+h.up.xyz*pos.y)/h.eye.w;
    if(h.movement.w>.5) {
        float2 sensor=float2(dot(v,h.bakedRight.xyz),-2.*dot(v,h.bakedUp.xyz));
        uv=.5+h.bakedForward.w*sensor/dot(v,h.bakedForward.xyz);
    }
    float3 c=image.sample(linearTex,uv).rgb;
    float grain=hash(floor(uv*float2(2160,1080))+floor(t*19.)*.37);
    if(abs(h.swimmer.y)>.5) {
        float3 plane=h.eye.xyz-h.eye.z*v/min(-.0001,v.z);
        float edge=h.eye.z*plane.y/max(.01,plane.y-h.eye.y);
        float mask=smoothstep(.35,.38,edge)*smoothstep(.0,.08,min(min(plane.x,25.-plane.x),10.-plane.y));
        mask*=smoothstep(.016,.14,c.b-c.r+.05);
        // Keep the floats, deck fittings and window mullions rigid.
        float wire=mix(h.eye.y,plane.y,1.-.025/h.eye.z);
        float width=.065*length(float2(1.,(plane.y-h.eye.y)/h.eye.z));
        mask*=smoothstep(width,width+.084,abs(wire-2.*round(wire*.5)));
        if(obstructed(v.xy,h))mask=0.;
        if(mask>.0) {
            float2 q=plane.xy-h.swimmer.xw;
            q.x*=h.swimmer.y;
            float u=saturate(-q.x);
            float relief=cloud(plane.xy*float2(5.3,12.)+float2(-t*1.54,t));
            float wake=.92*exp(-3.2*abs(abs(q.y)-.23-.13*u)-.8*abs(q.x))*
                       smoothstep(.5,-.25,q.x)*h.swimmer.z;
            float wave=(1.+.82*h.cup.w)*sin(length(q)*35.-t*9.)*exp(-1.6*length(q));
            // Disturb the surface as the fingertips enter, well ahead of the wake.
            float2 r=float2(distance(plane.xy,h.leftHand.xy),distance(plane.xy,h.rightHand.xy));
            float2 z=float2(h.leftHand.z,h.rightHand.z);
            float2 touch=(1.-smoothstep(.026,.21,abs(z+.032)))*exp(-6.*r)*h.swimmer.z;
            float foam=dot(touch,float2(1.));
            wave+=dot(touch,sin(r*58.+z*8.-t*11.))*1.6;
            float2 shift=float2(relief-.5,cloud(plane.xy*8.+t*.73)-.5);
            float bend=h.bakedForward.w/h.eye.w;
            float2 ripple=shift*(.005+.019*wake)+wave*.004;
            float3 water=image.sample(linearTex,uv+ripple*bend).rgb;
            water+=float3(.094,.124,.139)*(relief-.5)+max(.0,wave)*.13;
            float chop=cloud(plane.xy*float2(47.,72.)-t*3.);
            water+=float3(.58,.73,.77)*(wake*.75+foam)*(chop+.42)*smoothstep(.27,.75,relief);
            float2 shadow=float2((q.x+.51*h.swimmer.z)*.47,q.y+.075);
            water*=1.-.39*exp(-10.*dot(shadow,shadow));
            // Broken reflection of the swimming cap just below the head.
            float mirror=length((q+float2(.012,.305)+shift*.15)*float2(1,.32));
            water=mix(water,float3(.65,.163,.1),.29*smoothstep(.15,.021,mirror));
            c=mix(c,water,mask);
        }
    }
    if(h.window.z>0.) {
        float2 delta=(uv-h.window.xy)*float2(2,1);
        float r=length(delta);
        float arc=atan2(delta.y,delta.x)+3.142;
        float wiped=(1.-smoothstep(.198,.229,r+sin(arc*6.)*.006))*
                     smoothstep(arc-.29,arc+.01,h.window.w*6.66);
        float fog=cloud(uv*6.)*.6+cloud(uv*16.)*.3+cloud(uv*40.)*.1;
        float condensation=(.08+.36*fog+.09*grain)*h.window.z;
        condensation+=.39*h.window.z*smoothstep(.265,.015,r);
        condensation*=1.-wiped*(.95+.045*sin(r*340.));
        float2 cell=uv*float2(240.,119.);
        float mote=hash(floor(cell));
        float2 d=fract(cell)-.5;
        d.y*=.77;
        float drop=smoothstep(.17,.13,length(d))*step(.878,mote);
        float3 blur=float3(0);
        for(int i=0;i<6;i++) {
            float2 v=path(1.0472*i+grain*.32);
            blur+=image.sample(linearTex,uv+v*float2(.0031,.0062)*condensation).rgb;
        }
        c=mix(c,mix(blur/6.,float3(.73,.81,.82),.54),condensation);
        c+=condensation*(drop*(.17+d.y)+.043*(grain-.5));
    }
    float vignette=1.-.295*smoothstep(.23,.64,length(pos));
    c=(c*float3(.95,.992,1.)+.007)*vignette+(grain-.5)*.021;
    return float4(c,1);
}

// Local geometry for the glasses, cap and close-up props.
struct Form {
    float3 p,n,albedo;
};
struct Vertex {
    float4 clip [[position]];
    float3 p,n,albedo;
    float2 uv;
    float kind;
};
float2 grid(uint i) {
    uint a=i%6;
    float x=(i/6%24)+(a==1||a==2||a==4?1.:0.);
    float y=(i/144)+(a==2||a==4||a==5?1.:0.);
    return float2(x/24.,y/14.);
}
float3 globe(float2 g) {
    float2 s=path(g.x*6.283185);
    float2 v=path((g.y-.5)*3.141592);
    return float3(s*v.x,v.y);
}
Form oval(float3 v, float3 p, float3 size, float3 col) {
    return {p+v*size, normalize(v/size), col};
}
struct Local {float4 p,n,uv,jaw,tint; uint joint,weight; float2 blink;};

Vertex throughWater(float3 p, float3 n, float3 albedo, float2 uv, float kind, constant Hall& h) {
    // At this low viewing angle the submerged part of the body appears raised.
    float3 seen=p;
    float below=smoothstep(.0,.11,-p.z);
    seen.z*=mix(1.,.51,below);
    seen.xy+=below*.013*sin(p.yx*47.+p.xy*31.-h.forward.w*6.);
    return {project(seen,h),float3(seen.xy,p.z),n,albedo,uv,kind};
}
vertex Vertex swimmer(uint id [[vertex_id]],device const Local* data [[buffer(0)]],
                      constant Hall& h [[buffer(1)]], constant float4x4* pose [[buffer(2)]]) {
    Local a=data[id];
    uint4 j=uint4(a.joint,a.joint>>8,a.joint>>16,a.joint>>24)&255u;
    float4 w=unpack_unorm4x8_to_float(a.weight);
    float4x4 transform=pose[j.x]*w.x+pose[j.y]*w.y+pose[j.z]*w.z+pose[j.w]*w.w;
    float3 p=(transform*float4(a.p.xyz,1.)).xyz;
    float3 n=(transform*float4(a.n.xyz,0.)).xyz;
    float3 color=a.p.w>16.5 ? float3(.046,.108,.174) : float3(a.n.w,a.p.z,0.);
    return throughWater(p,n,color,a.uv.xy,a.p.w,h);
}

// A silicone cap dipping below the ears, two mirrored lenses and straps.
// The contours are in the same rest coordinates as the skinned head.
vertex Vertex equipment(uint id [[vertex_id]],uint piece [[instance_id]],
                        constant Hall& h [[buffer(1)]], constant float4x4* pose [[buffer(2)]]) {
    float2 g=grid(id);
    Form f;
    if(piece==0) {
        float2 a=path(g.x*6.283185);
        float2 b=path(g.y*1.570796);
        float rim=1.536-.049*a.y+.022*a.y*a.y;
        float crease=.0013*sin(7.*a.x+5.*b.y)*b.x;
        float shape=b.x+smoothstep(-.4,.75,a.y)*(.105*sin(g.y*3.141592)-.285*pow(1.-b.y,5.));
        f.p=float3(a*float2(.0885,.113)*shape,mix(rim,1.698,b.y)+crease);
        f.p.y-=.051-.003*b.y;
        f.n=normalize(float3(a*float2(1.16,.91)*b.x,b.y+.15*a.y*b.x));
        f.albedo=float3(.89,.076,.044);
    } else if(piece<=2) {
        float s=piece==1 ? -1. : 1.;
        f=oval(globe(g),float3(s*.034,-.144,1.568),float3(.034,.022,.021),float3(.028,.079,.102));
    } else {
        float s=piece==3 ? -1. : 1.;
        float2 q=path(mix(-.83,1.571,g.x));
        f.p=float3(s*.089*q.x,-.051+.12*q.y,1.57+.025*g.x+.012*(g.y-.5));
        f.n=float3(q.x*s,q.y,0.);
        f.albedo=float3(.053,.081,.092);
    }
    float3 p=(pose[4]*float4(f.p,1.)).xyz;
    float3 n=(pose[4]*float4(f.n,0.)).xyz;
    return throughWater(p,n,f.albedo,g,float(piece),h);
}
fragment float4 lengthLight(Vertex i [[stage_in]], constant Hall& h [[buffer(1)]],
                            texture2d<float> skin [[texture(1)]]) {
    float3 n=normalize(i.n), v=normalize(h.eye.xyz-i.p);
    float2 q=i.p.xy;
    float t=h.forward.w;
    float z=i.p.z+.013*sin(q.x*24.+q.y*41.+t*7.)+.009*sin(q.y*32.-t*5.);
    float edge=(h.eye.z*q.y-i.p.z*h.eye.y)/(q.y-h.eye.y);
    if(edge<.347 || z<-.43 || q.x<0. || q.x>25.)discard_fragment();
    if(obstructed(q-h.eye.xy,h))discard_fragment();

    bool flesh=abs(i.kind-16.)<.1;
    float3 color=flesh ? skin.sample(linearTex,i.uv).rgb*float3(.926,.749,.669)*i.albedo.x : i.albedo;
    if(flesh)color*=1.-.2*smoothstep(1.47,1.55,i.albedo.y);
    float3 light=normalize(float3(-.25,.84,.86));
    float spec=pow(saturate(dot(n,normalize(v+light))),flesh?39.:65.);
    float3 refl=reflect(-v,n);
    float window=smoothstep(.78,.93,refl.y)*smoothstep(.0,.42,refl.z);
    float edgeLight=pow(1.-saturate(dot(n,v)),3.);
    float3 c=color*(.50+.32*saturate(n.z)+.23*saturate(dot(n,light))+.11*saturate(-n.y));
    c+=spec*.36+window*.26+float3(.095,.167,.178)*edgeLight;
    if(i.kind==1. || i.kind==2.)c+=float3(.081,.205,.26)*smoothstep(-.5,.57,refl.z);
    if(flesh)c+=.045*pow(saturate(n.z),2.)*float3(.69,.86,1.);
    if(i.kind<.5) {
        float seam=abs(sin(i.uv.x*6.283185))*(1.-i.uv.y);
        c+=.054*smoothstep(.022,.002,seam)+.034*sin(i.uv.x*67.+i.uv.y*4.)*(1.-i.uv.y);
    }
    c=mix(c,float3(.56,.74,.75),.057+.13*h.window.z);
    float submerged=1.-smoothstep(-.072,.014,z);
    c=mix(c,float3(.087,.442,.456),submerged*.64);
    float flicker=cloud(q*33.+t*3.);
    c+=.34*(1.-smoothstep(0.,.024,abs(z)))*(.37+flicker);
    c=mix(c,float3(.78,.93,.92),.34*submerged*flicker);
    return float4(c,.97*smoothstep(-.43,.017,z));
}

// Wrist and foot strikes are sampled once from the animation when it is
// exported. Spray leaves the hand and then falls back under gravity.
struct Drop {float4 clip [[position]]; float2 uv; float alpha;};
vertex Drop droplets(uint id [[vertex_id]], uint piece [[instance_id]],
                     constant Hall& h [[buffer(1)]], constant float4& hit [[buffer(2)]]) {
    float2 seed=float2(piece%13,piece/13)+hit.xy;
    float age=hit.z-.096*hash(seed*float2(5.18,7.89));
    float k=hash(seed*float2(6.517,2.314));
    float2 dir=path(6.283185*hash(seed*float2(1.47,6.389)));
    float force=.25+.75*hit.w;
    float2 flow=dir*(.21+.83*hash(seed*float2(2.23,1.88)))+float2(.37*h.swimmer.y,0.);
    float3 pos=float3(hit.xy+dir*.043+flow*force*age,age*((.45+1.57*k)*force-4.9*age));
    float2 uv=float2(id==1||id==2||id==4?1.:-1.,id==2||id==4||id==5?1.:-1.);
    float radius=.0022+.006*pow(hash(seed*float2(3.229,3.98)),2.);
    pos+=radius*(uv.x*h.right.xyz+uv.y*h.up.xyz*(1.9-.83*k));
    float alpha=(.36+.44*k)*smoothstep(0.,.017,pos.z);
    float edge=(h.eye.z*pos.y-pos.z*h.eye.y)/(pos.y-h.eye.y);
    if(edge<.347 || age<0. || obstructed(pos.xy-h.eye.xy,h))alpha=0.;
    return {project(pos,h),uv,alpha};
}
fragment float4 sprayLight(Drop i [[stage_in]]) {
    float a=i.alpha*(1.-smoothstep(.26,1.,dot(i.uv,i.uv)));
    if(a<.018)discard_fragment();
    return float4(float3(.82,.955,1.)-.18*i.uv.y,a);
}


// The reception worker uses an existing adult rig, re-costumed, with his own
// blocking, glance and mouth track. The counter conceals him below the waist.
vertex Vertex reception(uint id [[vertex_id]],device const Local* data [[buffer(0)]],
                        constant Hall& h [[buffer(1)]]) {
    Local a=data[id];
    int kind=int(a.p.w+.5);
    float3 p=a.p.xyz, n=a.n.xyz;
    float t=h.forward.w;
    float glance=h.movement.y;
    if(kind==16)p+=h.movement.z*a.jaw.xyz;
    if(kind==16||kind==18)p.yz+=a.blink*saturate(1.-abs(fmod(t,4.16)-1.24)*10.);
    float face=smoothstep(1.48,1.574,p.z);
    float lift=p.z-1.534;
    float turn=face*(.024*sin(t*1.58)+.51*glance-.05);
    p.yz=rotate(float2(p.y,lift),face*(-.093+.073*glance+.037*h.movement.z));
    p.z+=1.534;
    p.xy=rotate(p.xy,turn);
    n.xy=rotate(n.xy,turn);
    float side=sign(p.x);
    uint4 j=uint4(a.joint,a.joint>>8,a.joint>>16,a.joint>>24)&255u;
    float4 w=unpack_unorm4x8_to_float(a.weight);
    float arm=dot(w,select(float4(0.),float4(1.),((j>=6u)&(j<=11u))|((j>=17u)&(j<=22u))));
    p.xz=rotate(p.xz-float2(.178*side,1.44),-.66*side*arm)+float2(.178*side,1.44);
    n.xz=rotate(n.xz,-.66*side*arm);
    p.x+=.021*sin(t*1.04)+glance*.023;
    p.z+=.004*sin(t*1.97);
    p.y*=1.+face*.025;
    p=float3(8.539-p.x,-5.012-p.y,.34+p.z);
    n.xy=-n.xy;
    return {project(p,h),p,n,float3(a.n.w,a.tint.xy),a.uv.xy,float(kind)};
}
fragment float4 clerk(Vertex i [[stage_in]],constant Hall& h [[buffer(1)]],
                      texture2d<float> skin [[texture(1)]]) {
    float3 p=i.p;
    float height=(p.z-h.eye.z)*(-4.61-h.eye.y)/(p.y-h.eye.y)+h.eye.z;
    if(height<1.399 || (p.x<8.126 && height<1.90))discard_fragment();
    float3 n=normalize(i.n), v=normalize(h.eye.xyz-p);
    float3 key=normalize(float3(-.72,.68,1.));
    float ao=clamp(i.albedo.x,.24,1.);
    float3 base;
    int part=int(i.kind+.5);
    if(part==16) {
        base=pow(skin.sample(linearTex,i.uv).rgb,float3(2.2))*float3(.634,.367,.253);
    } else if(part==19) {
        float2 u=i.uv-(i.uv.x>.5?float2(.707,.294):float2(.294,.707));
        base=mix(float3(.024,.031,.029),float3(.462,.431,.384),smoothstep(.085,.108,length(u)));
        ao=.68;
    } else if(part==18) {
        base=float3(.075,.052,.04);
        ao=.82;
    } else {
        base=float3(.018,.111,.117)*(.93+.06*cloud(153.*p.xz)+.12*sin(40.*p.z+27.*p.x));
        float2 badge=p.xz-float2(8.424,1.708);
        if(abs(badge.x)<.051&&abs(badge.y)<.022&&p.y> -4.97)
            base=(abs(badge.y)<.004 && abs(badge.x)<.036)?float3(.12,.15,.13):float3(.64,.61,.504);
    }
    float light=saturate(dot(n,key)*.55+.45);
    float grain=hash(floor(i.clip.xy));
    float3 c=base*(float3(.19,.254,.306)+light*light*float3(.987,.913,.819))*ao;
    c+=pow(saturate(dot(n,normalize(key+v))),part==19?104.:39.)*(part==19?.67:.024);
    c+=float3(.093,.14,.148)*pow(1.-saturate(dot(n,v)),3.);
    c*=.46+.54*smoothstep(1.37,1.81,p.z);
    return float4(pow(c/(.77+c),float3(.455))+(grain-.5)*.028,1);
}

// Use a real hand from the cast in the wipe. Turn its resting palm flat to
// the glass. The only other thing in view is the ribbed end of her sleeve.
float2 contact(constant Hall& h) {
    float w=h.window.w;
    float2 wipe=path(3.142+6.283185*w)*.125;
    float enter=1.-smoothstep(0.,.17,w)+smoothstep(.82,1.,w);
    return screen(h.window.xy+wipe*float2(.5,1),h)*float2(h.right.w,.999)*.5
           +float2(.13,-.78)*enter;
}
float4 reach(float3 p, constant Hall& h) {
    p.xz=rotate(p.xz,.337+.195*sin(6.283185*h.window.w));
    float2 xy=2.*(contact(h)+p.xz)/float2(h.right.w,1.);
    return float4(xy,.42+p.y*.6,1);
}
vertex Vertex fingers(uint id [[vertex_id]],device const Local* data [[buffer(0)]],
                      constant Hall& h [[buffer(1)]]) {
    Local a=data[id];
    float3 z=normalize(float3(-.02914,-.06627,-.04798));
    float3 y=normalize(cross(z,float3(-.019,.05,-.031)));
    float3 x=cross(y,z);
    float3x3 basis=transpose(float3x3(x,y,z));
    float3 p=1.36*(basis*(a.p.xyz-float3(-.45146,-.17406,1.0202)));
    p.z-=.108;
    float3 n=basis*a.n.xyz;
    return {reach(p,h),p,n,float3(1),a.uv.xy,9.};
}

// Foreground on the two short gestures. Units here are fractions of image height.
vertex Vertex gesture(uint id [[vertex_id]],uint piece [[instance_id]],constant Hall& h [[buffer(1)]]) {
    float2 g=grid(id);
    float3 v=globe(g);
    float3 skin=float3(.783,.589,.478), fabric=float3(.192,.252,.237);
    float3 paper=float3(.849,.814,.714);
    float y=h.movement.x;
    Form f;
    float2 centre;
    if(y>0.) {
        float2 radial=path(g.x*6.283185);
        float z=(g.y-1.)*.104;
        float3 paperCup=float3(radial*(.036+.071*z),z);
        if(piece==0)f={paperCup,normalize(float3(radial,-.071)),paper};
        else if(piece==1) {
            float2 rim=path(g.y*6.283185);
            f={float3(radial*(.036+rim.x*.0017),rim.y*.0017),float3(radial*rim.x,rim.y),paper};
        } else if(piece==2)f=oval(v,float3(0,0,-.008),float3(.0358,.0358,.0006),float3(.111,.056,.021));
        else f=oval(v,float3(0,0,-.104),float3(.029,.029,.0004),paper);
        float tilt=-.03-.545*smoothstep(.71,1.,y);
        f.p.yz=rotate(f.p.yz,tilt);
        f.n.yz=rotate(f.n.yz,tilt);
        f.p+=mix(float3(-.129,-.319,1.117),float3(.0,-.191,1.469),y);
        float3 q=f.p-float3(-.055,-1.20,1.521);
        q.yz=rotate(q.yz,.102445);
        float gate=clamp(h.right.w,1.667,2.03);
        float2 ndc=q.xz*(2.*37./36.)/q.y*float2(gate/h.right.w,gate)*h.cup.z+h.cup.xy;
        return {float4(ndc*q.y,q.y-.1,q.y),f.p,f.n,f.albedo,g,float(piece)};
    } else {
        float2 radial=path(g.x*6.283185);
        float z=piece==0 ? -.745+.574*g.y : -.194+.104*g.y;
        float folds=sin(z*89.+radial.x*3.)*.004+sin(z*38.+radial.y*4.)*.003;
        float radius=piece==0 ? .086+folds+.042*abs(z) : .068+.015*(1.-g.y);
        float3 p=float3(radial*radius,z);
        p.x+=.145*max(0.,-z-.12);
        p.z+=radial.x*.011;
        return {reach(p,h),p,normalize(float3(radial,folds*37.)),fabric,g,float(piece)};
    }

}
fragment float4 detail(Vertex i [[stage_in]],constant Hall& h [[buffer(1)]],texture2d<float> skin [[texture(1)]]) {
    float3 n=normalize(i.n);
    float grain=hash(floor(i.clip.xy));
    float3 color=i.albedo;
    if(h.movement.x<=0.) {
        if(i.kind==9.) {
            if(i.p.z<-.156 || abs(i.p.x)>.153 || abs(i.p.y)>.145) discard_fragment();
            color=skin.sample(linearTex,i.uv).rgb*float3(.94,.77,.66)*(.76+.24*smoothstep(-.121,.02,i.p.z));
        } else {
            color*=.85+.22*grain+.061*sin(i.uv.x*480.);
        }
    }
    if(h.movement.x>0. && i.kind<.5 && abs(i.uv.y-.44)<.193)
        color=float3(.184,.316,.308);
    if(h.movement.x>0. && i.kind==3.)color*=.46;
    float3 c=color*(.47+.343*saturate(dot(n,normalize(float3(-.6,-.44,.78)))+.42)+.094*n.z);
    c+=.103*pow(1.-saturate(-n.y),2.3)+.043*(grain-.5);
    return float4(c,1);
}
