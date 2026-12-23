#include <metal_stdlib>
using namespace metal;
// take.w is the pass: 0 sun map, 1 reflection, 2 view, 3 close shadow map around Elin.
// dimensions.z is the number of samples. expression is smile, eyelids, gaze, wetness.
struct Shot { float4 eye, lens, take, hinge, dimensions, performance, expression, focus; };
struct BeachVertex {float4 p, n, c;};
// Position and material, normal and occlusion, texture lanes, jaw, smile, packed joints
// and weights, eyelids. Hair keeps its tangent and strand data in the jaw and smile lanes.
// Cloth keeps its flat pattern position and the distance to the nearest hem there.
struct PersonVertex {float4 p, n, uv, jaw, smile; uint joint, weight; float2 blink;};
constant uint JOINTS=27;
struct Scene {
    float4 clip [[position]];
    float3 pos, n;
    float4 info;
    float4 rest;
};
struct Person {
    float4 clip [[position]];
    float3 pos, n, rest, soft;
    float4 uv, a, b;
    int kind [[flat]];
};
struct Covered {float4 color [[color(0)]];uint mask [[sample_mask]];};
struct Back {float4 clip [[position]];float2 xy;};
constexpr sampler tex(filter::linear, mip_filter::linear, address::clamp_to_edge);
constexpr sampler horizon(filter::linear,mip_filter::linear,s_address::mirrored_repeat,t_address::clamp_to_edge);
constexpr sampler wrap(filter::linear,mip_filter::linear,address::repeat);
constexpr sampler nearest(filter::nearest,address::clamp_to_edge);
constexpr sampler pcf(filter::linear, compare_func::less_equal, address::clamp_to_edge);

float2 rot(float2 p, float a) { return float2(p.x*cos(a)-p.y*sin(a),p.y*cos(a)+p.x*sin(a)); }
float hash(float2 p) {
    float3 v=fract(p.xyx*float3(.1031,.1030,.0973));
    v+=dot(v,v.yzx+33.33);
    return fract((v.x+v.y)*v.z);
}
float noise(float2 p) {
    float2 b=floor(p),f=fract(p); f=f*f*(3.-2.*f);
    return mix(mix(hash(b),hash(b+float2(1,0)),f.x),
               mix(hash(b+float2(0,1)),hash(b+1.),f.x),f.y);
}
float3x3 basis(constant Shot& s) {
    float p=s.lens.x,a=s.eye.w;
    float3 r=float3(cos(a),-sin(a),0), f=float3(sin(a)*cos(p),cos(a)*cos(p),sin(p));
    return float3x3(r,cross(r,f),f);
}
float3 sun() {return normalize(float3(.81,-.33,.60));}
float4 lightClip(float3 p) {
    float3 right=normalize(cross(float3(0,0,1),sun()));
    float3 up=cross(sun(),right);
    float3 q=p-float3(-2,5,1);
    return float4(dot(q,right)/13.,dot(q,up)/13.,.50-dot(q,sun())/55.,1);
}
// A tighter map that travels with Elin. Millimetres per texel instead of centimetres.
float4 portraitClip(float3 p,constant Shot& s) {
    float3 right=normalize(cross(float3(0,0,1),sun()));
    float3 up=cross(sun(),right);
    float3 q=p-s.focus.xyz;
    return float4(dot(q,right)/s.focus.w,dot(q,up)/s.focus.w,.50-dot(q,sun())/9.,1);
}
float dither(float2 pixel) {return fract(52.9829189*fract(dot(floor(pixel),float2(.06711056,.00583715))));}
float grain(float2 pixel) {return hash(floor(pixel)*1.37+4.1);}
float2 spiral(int i,float count,float turn) {
    float a=i*2.39996323+turn*6.2831853;
    return float2(cos(a),sin(a))*sqrt((i+.5)/count);
}
// The world casts a soft-edged shadow. Hers sharpens towards whatever it touches.
float shadow(depth2d<float> depth,depth2d<float> portrait,float3 p,float3 n,float2 pixel,constant Shot& s) {
    float turn=dither(pixel)+.13*grain(pixel);
    float3 coords=lightClip(p+n*.014).xyz;
    float2 uv=coords.xy*float2(.5,-.5)+.5;
    float k=smoothstep(.94,1.,max(abs(coords.x),abs(coords.y)));
    // Mean of a rotated disc. The turn differs per pixel, so banding becomes fine grain.
    float a=0;
    for(int i=0;i<6;i++) a+=depth.sample_compare(pcf,uv+spiral(i,6,turn)*.00074,coords.z-.00030);
    float world=mix(a/6.,1.,k);
    float3 q=portraitClip(p+n*.0048,s).xyz;
    if(max(abs(q.x),abs(q.y))>.985||q.z>1.||q.z<0.)return world;
    uv=q.xy*float2(.5,-.5)+.5;
    float found=0,sum=0;
    for(int i=0;i<6;i++) {
        float d=portrait.sample(nearest,uv+spiral(i,6,turn)*.016);
        if(d<q.z-.0005){found+=1;sum+=d;}
    }
    if(found<.5)return world;
    float reach=(q.z-sum/found)*9.;
    float radius=clamp(reach*.017/(2.*s.focus.w),.0009,.021);
    a=0;
    for(int i=0;i<16;i++) a+=portrait.sample_compare(pcf,uv+spiral(i,16,turn)*radius,q.z-.00055-radius*.030);
    return min(world,a/16.);
}
float4 project(float3 p,constant Shot& s) {
    if(s.take.w<.5) return lightClip(p);
    if(s.take.w>2.5) return portraitClip(p,s);
    if(s.take.w<1.5)p.z=-p.z;
    float3 c=(p-s.eye.xyz)*basis(s);
    return float4(c.xy/(s.lens.y*float2(s.lens.z,1)),c.z-.043,c.z);
}
float3 grade(float3 rgb,float2 xy,constant Shot& s) {
    if(s.take.w<1.5)return rgb;
    float d=length(xy-.5);
    float vignette=1.-.24*smoothstep(.27,.79,d);
    float grain=hash(floor(xy*s.dimensions.xy)+floor(s.lens.w*24))-.5;
    float lum=dot(rgb,float3(.24,.65,.11));
    rgb=mix(float3(lum),rgb,.86);
    rgb=rgb*float3(1.035,1.,.959)+float3(.016,.023,.036);
    if(s.take.y>.5) {
        rgb=mix(rgb,float3(lum),.23)*float3(1.,.95,.847)+float3(.089,.043,.045);
        rgb+=.055*grain;
        vignette*=1.-.28*smoothstep(.28,.78,d);
    }
    // Highlights stay above one here. The lens pass rolls them off.
    return max(rgb*vignette+.013*grain,0.);
}
// Distance along the lens travels in alpha for focus and contact shading.
float4 record(float3 rgb,float4 clip,constant Shot& s) {
    return float4(grade(rgb,clip.xy/s.dimensions.xy,s),s.take.w<1.5?1.:1./clip.w);
}
float3 landscape(texture2d<float> env,float3 ray,float blur=0.) {
    float theta=atan2(ray.x,ray.y);
    float2 uv=float2(.5+theta/M_PI_F,.72-asin(clamp(ray.z,0.,.999))*1.15);
    float3 c=env.sample(horizon,uv,level(blur)).rgb;
    c=mix(c,float3(.53,.655,.718),.14*exp(-4.3*abs(ray.z)));
    return mix(c,float3(.55,.706,.849),smoothstep(.76,1.27,ray.z));
}
float3 tilt(float3 p,float a) {
    float2 side=float2(.6758,.7371);
    float v=dot(p.xy,side);
    float2 yz=rot(float2(v,p.z),a);
    return float3(p.xy+side*(yz.x-v),yz.y);
}
vertex Scene beach(uint id [[vertex_id]],device const BeachVertex* data [[buffer(0)]],constant Shot& s [[buffer(1)]]) {
    BeachVertex v=data[id];
    float3 p=v.p.xyz,n=v.n.xyz;
    int m=int(v.p.w+.5);
    if(v.c.a>.5){
        p=s.hinge.xyz+tilt(p-s.hinge.xyz,s.hinge.w);
        n=tilt(n,s.hinge.w);
    }
    if(m==8)p.z+=.021*sin(s.lens.w*2.+p.x+p.y*.42);
    if(m==10)p.x+=.048*sin(1.71*s.lens.w+p.z*.7+p.y);
    return {project(p,s),p,n,float4(v.c.rgb,v.n.w),v.p};
}

float3 shade(float3 c,float3 n, float3 view,float occlusion,float cast,float gloss) {
    float light=saturate(dot(n,sun()));
    float3 sky=mix(float3(.169,.146,.119),float3(.243,.309,.397),.5+.5*n.z);
    float3 key=float3(1.50,1.115,.735)*light*cast;
    float3 h=normalize(view+sun());
    float spec=pow(saturate(dot(n,h)),63.)*gloss*cast;
    float3 l=c*c*(key+sky)*occlusion+spec*float3(1.,.808,.495);
    return sqrt(max(l,float3(.001))/(1.+.21*l));
}
fragment float4 timber(Scene i [[stage_in]],constant Shot& s [[buffer(1)]],
                       texture2d<float> env [[texture(0)]],texture2d<float> surfaces [[texture(6)]],
                       depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]]) {
    float3 p=i.pos;
    if(p.z<0.)discard_fragment();
    int m=int(i.rest.w+.5);
    float3 n=normalize(i.n),c=i.info.rgb,view=normalize(s.eye.xyz-p);
    float occ=1.,gloss=.038,variation=i.info.a;
    float dist=length(s.eye.xyz-p);
    float cast=shadow(depth,portrait,p,n,i.clip.xy,s);
    if(m==1 || m==2 || m==3 || m==7) {
        float2 q=m==1?p.xy:(m==2?p.yx:float2(p.z,p.x+p.y));
        q.y+=variation*21.;
        float knot=noise(q*float2(1.9,6.1));
        q.y+=.003*sin(q.x*4.+variation)+.012*knot;
        float fiber=noise(q*float2(4.,118.));
        float fine=noise(float2(q.x*21.,q.y*460.));
        float warp=noise(q*float2(.7,27.));
        c*=.649+.268*warp+.166*knot+.247*fiber+.129*fine;
        if(m==1 || m==2) {
            float along=m==1?p.x:p.y-11.67;
            float across=m==1?p.y+1.:p.x-.986;
            
            float x=.5+along*(hash(float2(variation,5.))>.5?.41:-.41)+.144*(sin(variation)-.5);
            float row=floor(hash(float2(variation,4.))*4.99);
            float acrossBoard=mix(fract(across/.198),saturate((p.z-.35)*10.),1.-abs(n.z));
            float2 st=float2(x,(row+.067+.86*acrossBoard)*.0922);
            float3 board=surfaces.sample(tex,st,level(clamp(log2(dist*.37),0.,3.))).rgb;
            float edge=min(fract((m==1?p.y+1.:p.x-.986)/.198),1.-fract((m==1?p.y+1.:p.x-.986)/.198));
            c*=mix(.67,1.,smoothstep(.014,.075,edge));
            c=mix(c,float3(.54,.536,.513),.11+.17*warp);
            c*=mix(float3(1.),board*1.82,.64);
            c*=1.-.24*(1.-abs(n.z));
            c=mix(c,float3(.505,.495,.463),.16);
            // Sawn ends show their growth rings and stay darker than the walking surface.
            bool end=m==1?abs(i.n.x)>.7:abs(i.n.y)>.7;
            if(end) {
                float2 ring=float2(fract(across/.198)-.5+.5*(hash(float2(variation,8.))-.5),(p.z-.29-.05*hash(float2(variation,2.)))*4.6);
                float rings=length(ring)*float(58)+4.*noise(ring*9.+variation);
                float crack=smoothstep(.93,.99,noise(float2(atan2(ring.x,ring.y)*7.+variation,3.)));
                c=i.info.rgb*(.50+.15*smoothstep(-.6,.8,sin(rings))+.12*noise(p.xy*140.+p.z*90.)-.24*crack);
                c*=mix(.45,1.,smoothstep(.0,.07,edge))*mix(.72,1.,smoothstep(.35,.43,p.z));
            }
            if(m==1&&p.y>2.36&&p.y<2.57)c=mix(c,float3(.952,.935,.865),.5);
            c*=.92+.137*noise(p.xy*1.04);
            n.xy+=float2(.04,-.137)*(fiber-.5);
            n=normalize(n);
            gloss=.14;
        }
        if(m==7)c*=1.24;
    } else if(m==4) {
        float3 r=reflect(-view,n);
        float3 metal=landscape(env,float3(r.xy,abs(r.z)),1.65);
        if(r.z<0)metal*=float3(.42,.52,.57);
        c=mix(c,metal,.68)+.17*pow(1.-saturate(dot(n,view)),2.);
        gloss=1.6;
    } else if(m==5) {
        float2 sandTile=1.-abs(fract(p.xy*.193)*2.-1.);
        float3 sand=surfaces.sample(tex,float2(.025,.485)+sandTile*float2(.456,.493)).rgb;
        float3 grass=surfaces.sample(tex,float2(.524,.486)+sandTile*float2(.453,.493)).rgb;
        float bank=1.-smoothstep(-6.,-1.,p.y+noise(p.xy*.75)*1.6);
        c=mix(c*(.43+.965*sand),grass*float3(.62,.79,.40),bank);
        c*=.643+.218*noise(p.xy*.8)+.203*noise(p.xy*6.)+.208*noise(p.xy*122.);
        c*=mix(float3(.498,.561,.586),float3(1.),smoothstep(.013,.109,p.z));
        gloss=.006;
    } else if(m==6) {
        float2 q=float2(p.x*.676+p.y*.737,p.z);
        c*=.748+.286*noise(q*5.)+.118*cos(q.x*39.);
    } else if(m==9) {
        bool birch=c.r>.6;
        float around=atan2(n.x,n.y)*2.3;
        c*=.62+.36*noise(float2(around*3.,p.z*4.))+.24*noise(float2(p.x+p.y,p.z*21.));
        if(birch) {
            float dash=noise(float2(around*2.2+floor(p.z*13.)*3.7,p.z*31.));
            c=mix(c,float3(.17,.155,.142),smoothstep(.66,.80,dash));
            c=mix(c,float3(.23,.20,.175),.75*smoothstep(1.7,.5,p.z+noise(p.xz*5.)));
        } else {
            float plates=noise(float2(around*4.4,p.z*3.1))*noise(float2(around*9.,p.z*8.));
            c*=.55+1.6*plates;
            c=mix(c,c*float3(1.75,1.12,.72),smoothstep(2.2,5.4,p.z));
        }
    }
    if(m==1||m==2||m==3)occ*=.67+.33*smoothstep(.19,.429,p.z);
    occ*=.56+.44*smoothstep(.004,.113,p.z);
    // Broken shade thrown by the trees onto the bank and clapboard.
    if(p.y<1.6) {
        float canopy=noise(p.xy*.53+p.z*.13)+.34*noise(p.xy*3.1+p.z*.77);
        cast*=.32+.68*smoothstep(.22,.74,canopy);
        occ*=.782+.25*noise(p.xy*.83+p.z*.47);
    }
    float3 rgb=shade(c,n,view,occ,cast,gloss);
    if(m==4)rgb+=c*.18;
    rgb=mix(rgb,float3(.532,.642,.692),.30*smoothstep(8.,44.,dist));
    return record(rgb,i.clip,s);
}

float gauss(float2 p,float2 r) {float2 q=p/r;return exp(-dot(q,q));}
// The sky above, trees to the side, and warm light coming back up off the boards.
float3 surround(float3 n,float3 p) {
    float height=p.z-.44;
    float3 deck=float3(.36,.215,.112)*exp(-max(height,0.)*.55);
    float3 water=float3(.105,.158,.170);
    float3 below=mix(water,deck,smoothstep(-.35,.05,height));
    float3 side=float3(.205,.212,.196)+float3(.075,.052,.025)*dot(n.xy,normalize(sun().xy));
    return n.z>0.?mix(side,float3(.288,.372,.482),n.z):mix(side,below,-n.z);
}
constant float3 SUNLIGHT=float3(1.74,1.26,.80);
// The transfer curve shared with the pier, extended for highlights.
float3 develop(float3 l) {return sqrt(max(l,.0)/(1.+.21*min(l,4.)));}
fragment Covered foliage(Scene i [[stage_in]],constant Shot& s [[buffer(1)]],texture2d<float> sheet [[texture(12)]],
                         depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]]) {
    float3 p=i.pos;
    if(p.z<0.)discard_fragment();
    float seed=floor(i.info.a);
    float2 q=float2((i.rest.w-10.)*2.5,(i.info.a-seed-.5)*2.5);
    float2 st=q*.31+float2(seed*.371,seed*.713);
    float3 leaf=sheet.sample(wrap,st,bias(-.6)).rgb;
    // Ragged outline, so no spray ends in a straight edge.
    float a=atan2(q.y,q.x);
    float r=length(q)*(1.+.13*sin(a*3.+seed)+.09*sin(a*7.+seed*2.1));
    float cover=saturate((leaf.r-.42)*4.)*(1.-smoothstep(.66,1.,r+.34*(leaf.g-.5)));
    if(cover<.06)discard_fragment();
    float3 view=normalize(s.eye.xyz-p),n=normalize(i.n);
    float dist=length(s.eye.xyz-p);
    float cast=shadow(depth,portrait,p+sun()*.35,n,i.clip.xy,s);
    float canopy=noise(p.xy*.53+p.z*.13)+.34*noise(p.xy*3.1+p.z*.77);
    cast=max(cast,.35*smoothstep(3.5,8.,p.z))*(.30+.70*smoothstep(.22,.74,canopy));
    float3 c=i.info.rgb;c*=c;
    c*=float3(.86,.98,.70)*(.36+1.22*leaf.g);
    c=mix(c,c*float3(1.9,1.25,.42),.55*step(.86,hash(float2(seed,floor(leaf.g*9.)))));
    n=normalize(n+float3(leaf.b-.5,.5-leaf.b,(leaf.g-.5)*.6)*.95);
    float nl=dot(n,sun());
    float clump=noise(p.xz*1.1+p.y*.7);
    float inner=mix(.26,1.,smoothstep(.18,.74,clump));
    float3 l=c*(float3(1.72,1.26,.80)*saturate((nl+.32)/1.32)*cast+(surround(n,p+float3(0,0,1.6))*1.25)*inner);
    // Late sun shining through the leaves that stand between it and the lens.
    float through=.30+.95*pow(saturate(.5-.5*dot(view,sun())),2.);
    l+=c*float3(1.35,1.38,.34)*through*saturate(.55-.45*nl)*cast*inner;
    float3 h=normalize(view+sun());
    l+=float3(1.,.86,.62)*.055*pow(saturate(dot(n,h)),18.)*cast;
    float3 rgb=develop(l);
    rgb=mix(rgb,float3(.532,.642,.692),.17*smoothstep(8.,44.,dist));
    int count=int(s.dimensions.z+.5);
    float threshold=dither(i.clip.xy+seed*3.);
    uint mask=0;
    for(int k=0;k<count;k++)if(cover*count>k+threshold)mask|=1u<<k;
    if(mask==0)discard_fragment();
    return {record(rgb,i.clip,s),mask};
}
vertex Person perform(uint id [[vertex_id]],device const PersonVertex* data [[buffer(0)]],
                      constant Shot& s [[buffer(1)]],device const float4x4* poses [[buffer(2)]]) {
    PersonVertex v=data[id];
    int kind=int(v.p.w+.5);
    float3 rest=v.p.xyz,pt=rest,bend=v.n.xyz,soft=bend;
    float jaw=s.performance.x,smile=s.expression.x,lids=s.expression.y;
    float side=rest.x<0.?-1.:1.;
    if(kind==1) {
        // Lips part before the jaw travels. A smile narrows the eyes with it.
        pt+=v.jaw.xyz*jaw+v.smile.xyz*smile*.74;
        pt.yz+=v.blink*max(lids,.10*smile);
        // Pull the corners up and back into the cheeks, and stretch the lips over the teeth.
        float2 corner=(float2(abs(rest.x),rest.z)-float2(.0275,1.4245))*float2(88,84);
        float pull=exp(-dot(corner,corner))*smile*smoothstep(-.070,-.090,rest.y);
        pt+=float3(side*.0046,.0036,.0078)*pull;
        // The upper lip stays low over the teeth instead of lifting off the gums.
        float over=(rest.z-1.4325)/.0062;
        pt.z-=.0023*exp(-over*over)*smile*(1.-smoothstep(.013,.025,abs(rest.x)))*smoothstep(-.070,-.090,rest.y);
        float2 cheek=(float2(abs(rest.x),rest.z)-float2(.036,1.460))*float2(46,60);
        float lift=exp(-dot(cheek,cheek))*smile;
        pt.y-=.0024*lift;pt.z+=.0021*lift;
        uint code=uint(v.uv.w+.5);
        soft=normalize(bend+(float3(uint3(code,code>>8,code>>16)&255u)-128.)/160.);
    } else if(kind==2) {
        float3 c=float3(.02847*side,-.10933,1.48723);
        float3 q=pt-c;
        q.xy=rot(q.xy,s.expression.z-side*.03);
        bend.xy=rot(bend.xy,s.expression.z-side*.03);
        q.yz=rot(q.yz,.045);
        pt=c+q;
    } else if(kind==3||kind==4) {
        bool lower=v.jaw.z<-.01;
        pt+=v.jaw.xyz*jaw;
        if(kind==3)pt.z-=lower?.0027:.0030-.0012*smile;
        else pt.yz+=float2(.004,-.0045);
    } else if(kind==6)pt.yz+=v.blink*max(lids,.10*smile);
    if(s.take.y>.5) {
        float head=smoothstep(1.30,1.393,pt.z);
        pt+=.19*head*(pt-float3(0,-.038,1.348));
        pt.x*=mix(.875,1.,head);
        pt.y*=mix(.81,1.,head);
    }
    uint4 j=uint4(v.joint,v.joint>>8,v.joint>>16,v.joint>>24)&255u;
    float4 w=unpack_unorm4x8_to_float(v.weight);
    j+=JOINTS*uint(clamp(round(s.take.x*30.),0.,420.));
    float4x4 skin=poses[j.x]*w.x+poses[j.y]*w.y+poses[j.z]*w.z+poses[j.w]*w.w;
    float3 p=(skin*float4(pt,1.)).xyz;
    float3 n=(skin*float4(bend,0.)).xyz;
    float3 along=v.jaw.xyz;
    if(kind==8)along=(skin*float4(along,0.)).xyz;
    soft=(skin*float4(soft,0.)).xyz;
    if(kind==7||kind==8) {
        // The ponytail and loose ends lag behind the head in the air.
        float loose=smoothstep(.02,.16,rest.y)*smoothstep(1.52,1.32,rest.z);
        if(kind==8)loose=max(loose,(1.-v.smile.z)*v.uv.y*v.uv.y*.30);
        float air=smoothstep(10.2,10.5,s.take.x)*(1.-smoothstep(10.95,11.1,s.take.x));
        p.z+=loose*air*.13;
        p.xy+=loose*(.007*sin(s.lens.w*2.1+rest.z*17.)+.02*air)*float2(.8,.6);
    }
    if(s.take.x<0.) {
        float top=smoothstep(.78,1.45,rest.z);
        p.xy=rot(p.xy-float2(.14,9.65),s.take.z)+float2(.14,9.65);
        n.xy=rot(n.xy,s.take.z);
        soft.xy=rot(soft.xy,s.take.z);
        along.xy=rot(along.xy,s.take.z);
        p.z+=.0035*s.performance.y*top;
        p.xy+=.008*top*float2(sin(s.lens.w*.93),cos(s.lens.w*.71));
    }
    if(s.take.y>.5) {
        float3 o=float3(1.34,9.44,.89);
        p=o+(p-o)*.768;
        if(s.performance.z>.5) {
            // The sibling stands immediately in front of Mum's camera.
            float3x3 camera=basis(s);
            float3 local=float3(-rest.x,rest.z-1.495,-rest.y-.03);
            float3 place=float3(-.169,-.158,.469);
            p=s.eye.xyz+camera*(place+.734*local);
            n=camera*float3(-v.n.x,v.n.z,-v.n.y);
            soft=n;
            along=camera*float3(-v.jaw.x,v.jaw.z,-v.jaw.y);
        }
    }
    Person o;
    o.clip=project(p,s);o.pos=p;o.n=n;o.rest=rest;o.soft=soft;
    o.uv=float4(v.uv.xyz,kind==8?v.uv.w:0.);
    o.a=float4(kind==8?along:v.jaw.xyz,v.n.w);
    o.b=v.smile;
    o.kind=kind;
    return o;
}

float ggx(float3 n,float3 l,float3 v,float a) {
    float nl=saturate(dot(n,l)),nv=saturate(dot(n,v));
    float3 h=normalize(l+v);
    float nh=saturate(dot(n,h)),a2=a*a;
    float d=1.-(1.-a2)*nh*nh;
    float visible=.5/max(.10,nl*mix(nv,1.,a)+nv*mix(nl,1.,a));
    float fresnel=.034+.966*pow(1.-saturate(dot(v,h)),5.);
    return nl*visible*fresnel*a2/(M_PI_F*d*d);
}
float3 mirrorSky(texture2d<float> env,float3 r,float blur) {
    float3 c=landscape(env,normalize(float3(r.xy,abs(r.z)+.02)),blur);
    return c*c*(r.z<0.?float3(.52,.46,.38):float3(1.));
}
// Light bleeds under the skin: far in red, a little in green, hardly at all in blue.
float3 skinLight(float3 albedo,float3 n,float3 fine,float3 soft,float3 v,float3 p,float cast,float ao,
                 float rough,float oil,texture2d<float> env) {
    float3 wide=float3(.40,.22,.14);
    float3 sharp=pow(saturate((dot(n,sun())+wide)/(1.+wide)),float3(1.55,1.45,1.35));
    float3 broad=pow(saturate((dot(soft,sun())+wide)/(1.+wide)),float3(1.55,1.45,1.35));
    float3 key=mix(sharp,broad,float3(.68,.34,.18))*pow(float3(cast),float3(.62,.90,1.));
    float3 occlusion=pow(float3(ao),float3(.55,.95,1.15));
    float3 l=albedo*(SUNLIGHT*key+surround(normalize(mix(n,soft,.5)),p)*occlusion);
    // Thin edges facing away from the lens pick up the low sun.
    // Shaded skin still glows a little from the light inside it.
    l+=albedo*float3(.060,.018,.006)*(1.-key.r*.6);
    float edge=pow(1.-saturate(dot(n,v)),3.);
    l+=albedo*float3(.62,.20,.09)*edge*saturate(.35+dot(-v,sun()))*cast;
    float3 shine=SUNLIGHT*cast*(ggx(fine,sun(),v,rough)*1.9+ggx(n,sun(),v,.48)*.85);
    float3 r=reflect(-v,fine);
    shine+=mirrorSky(env,r,5.6)*(.030+.34*pow(1.-saturate(dot(fine,v)),4.6))*ao;
    return l+shine*oil*mix(.6,1.,ao);
}
float3 faceSkin(Person i,constant Shot& s,float3 v,float cast,texture2d<float> skin,texture2d<float> complexion,
                texture2d<float> features,texture2d<float> details,texture2d<float> env) {
    // Millimetres on the kitchen's face, which sits 60 mm higher.
    float2 q=float2(abs(i.rest.x),i.rest.z+.06)*1000.;
    float2 uv=(i.rest.xz-float2(-.1,1.575))*float2(5,-5);
    float3 detail=complexion.sample(tex,uv).rgb,mask=features.sample(tex,uv).rgb,fine=details.sample(tex,uv).rgb;
    float zone=smoothstep(1442.,1464.,q.y)*smoothstep(.02,-.02,i.rest.y);
    detail=mix(float3(.5,.5,.72),detail,zone);mask=mix(float3(.16,0,0),mask,zone);fine*=zone;
    float3 base=pow(skin.sample(tex,i.uv.xy).rgb,float3(2.2))*float3(.98,.735,.60);
    float lip=fine.b*smoothstep(.109,.135,-i.rest.y);
    float brow=mask.g,hair=saturate(.99*fine.g+fine.r*.64)*smoothstep(1.447,1.495,i.rest.z);
    base*=1.+float3(1.0,1.22,1.4)*(detail.b-.72);
    base*=1.+float3(.30,-.24,-.28)*(mask.r-.19);
    base*=1.-float3(.06,.36,.22)*lip;
    base*=1.-float3(.36,.44,.48)*mask.b;
    base*=1.-.16*gauss(q-float2(29,1547),float2(18,9.5));
    // A little pink from sun and cold water across the nose and cheeks.
    float flush=gauss(q-float2(40,1522),float2(22,15))+.8*gauss(q-float2(0,1517),float2(12,10));
    base*=1.+float3(.05,-.13,-.10)*flush;
    base=mix(base,float3(.036,.017,.010)*(.6+.7*detail.r),hair);
    base=mix(base,float3(.050,.024,.015),saturate(brow*1.05));
    float3 n=normalize(i.n),soft=normalize(i.soft);
    float3 bump=float3(.5-detail.x,0,detail.y-.5);
    float close=saturate(1.6-fwidth(q.x)*.9);
    float3 N=normalize(n+bump*(.62+.22*lip)*close);
    float nose=gauss(q-float2(0,1519),float2(13,14)),brows=gauss(q-float2(0,1580),float2(34,15));
    float rough=.33-.07*nose-.10*lip+.10*(1.-close)-.10*s.expression.w;
    float oil=(.72+.45*nose+.30*brows+.75*lip+.30*flush)*(1.-hair)*(1.-.8*brow)*(1.+1.5*s.expression.w);
    float ao=i.a.w*mix(1.,.72,smoothstep(1.352,1.332,i.rest.z)*smoothstep(-.02,-.07,i.rest.y));
    // The mouth stays dark behind the lips instead of glowing like a surface.
    return skinLight(base,normalize(n+bump*.08*close),N,soft,v,i.pos,cast,ao,rough,oil,env);
}
float3 bodySkin(Person i,constant Shot& s,float3 v,float cast,texture2d<float> skin,texture2d<float> env) {
    float3 t=skin.sample(tex,i.uv.xy).rgb;
    float3 base=pow(t,float3(2.2))*float3(.98,.735,.60);
    float2 q=float2(i.rest.x+i.rest.y*.6,i.rest.z);
    float mottled=noise(q*38.)*.6+noise(q*120.)*.4;
    base*=1.+float3(.05,-.07,-.08)*(mottled-.5);
    // Knees, knuckles, elbows and soles run a little redder.
    float joint=gauss(float2(i.rest.z-.452,i.rest.y+.07),float2(.034,.05));
    joint+=smoothstep(.93,.90,i.rest.z)*step(.3,abs(i.rest.x))*.5+.6*smoothstep(.03,.0,i.rest.z);
    base*=1.+float3(.03,-.13,-.12)*saturate(joint);
    float3 n=normalize(i.n);
    float3 fine=normalize(n+.05*float3(noise(q*420.)-.5,noise(q*420.+9.)-.5,noise(q*420.+21.)-.5));
    return skinLight(base,n,fine,n,v,i.pos,cast,i.a.w,.40-.17*s.expression.w,.72+1.3*s.expression.w,env);
}
// Matt woven swimwear. The pattern is drawn on the flat cloth, so seams follow the folds.
float3 cloth(Person i,constant Shot& s,float3 v,float cast,texture2d<float> env) {
    float3 q=i.a.xyz,n=normalize(i.n);
    float hem=i.b.x,wet=s.expression.w;
    bool top=i.kind==5,child=s.take.y>.5;
    float ax=abs(q.x),px=max(fwidth(q.x)+fwidth(q.z),.0004);
    #define LINE(d,w) (1.-smoothstep((w)-px*.5,(w)+px*.8,abs(d)))
    float3 base,yarnColor;
    float stitched=0.;
    if(top) {
        float3 trunk=child?float3(.60,.105,.045):float3(.022,.150,.168);
        float3 arm=child?float3(.42,.055,.030):float3(.014,.050,.082);
        yarnColor=child?float3(.85,.62,.34):float3(.80,.36,.19);
        // One raglan seam from the collar to the armpit, then around under the arm.
        float raglan=dot(float2(ax,q.z)-float2(.132,1.165),float2(.928,.372));
        float field=q.z<1.165?(ax-mix(.132,.176,saturate((1.165-q.z)*30.)))*.93:raglan;
        base=mix(trunk,arm,smoothstep(-px,px,field));
        base*=1.-.35*LINE(abs(field)-.0050,.0005);
        stitched=.8*LINE(field,.0009);
        float collar=step(1.27,q.z)*step(ax,.12);
        base=mix(base,arm*.9,collar*(1.-smoothstep(.0145-px,.0145+px,hem)));
        // A small faded club mark on the chest: two waves in a ring.
        if(q.y<-.03) {
            float2 m=(float2(q.x,q.z)-float2(.066,1.222))*1000.;
            float r=length(m);
            float wave=min(abs(m.y+3.4-1.9*sin(m.x*.36)),abs(m.y-2.8-1.9*sin(m.x*.36+.6)));
            float mark=(1.-smoothstep(1.,1.9,abs(r-15.5)))+(1.-smoothstep(1.,1.9,wave))*step(r,12.6);
            base=mix(base,float3(.70,.67,.55),saturate(mark)*.86*(.75+.35*noise(m*1.4)));
        }
    } else {
        base=child?float3(.030,.150,.170):float3(.020,.034,.066);
        yarnColor=child?float3(.72,.58,.36):float3(.115,.165,.235);
        float outer=abs(q.y+.004-.02*smoothstep(.9,.55,q.z));
        float strip=(1.-smoothstep(.019-px,.019+px,outer))*step(.10,ax);
        base=mix(base,child?float3(.60,.12,.05):float3(.035,.155,.185),strip);
        stitched=LINE(outer-.0205,.0008)*step(.10,ax)+.7*LINE(q.x,.0007)*step(.70,q.z);
        base*=1.-.35*smoothstep(.914,.918,q.z);
    }
    stitched+=.62*LINE(hem-.0165,.0007)+.62*LINE(hem-.0200,.0007);
    base=mix(base,yarnColor,saturate(stitched)*.75);
    // Weave and pilling fade out before they can shimmer.
    float close=saturate(1.5-px*900.);
    float2 yarn=float2(q.x+q.y,q.z)*1600.;
    float weave=(sin(yarn.x)*sin(yarn.y)*.5+noise(yarn*.21)-.5)*close;
    float fade=noise(float2(q.x*17.+q.y*11.,q.z*13.))*.6+noise(float2(q.x*61.,q.z*49.)+q.y*30.)*.4;
    base*=(.86+.28*fade)*(1.+.22*weave);
    // Fine creases gather at the elbows, the waist and behind the knees.
    float2 g=float2(q.x+q.y*.8,q.z);
    float gather=top?(ax>.24?.9:.35+.4*smoothstep(1.02,.92,q.z)):.5;
    float e=.0035;
    float a=noise(g*float2(34.,92.)),b=noise((g+float2(e,0))*float2(34.,92.)),c=noise((g+float2(0,e))*float2(34.,92.));
    float3 across=normalize(cross(n,float3(.1,.05,1.)));
    n=normalize(n+(across*(a-b)+cross(across,n)*(a-c))*gather*.62+weave*.045);
    base*=mix(1.,.44,wet);
    float ao=i.a.w*mix(.72,1.,smoothstep(0.,.006,hem));
    float nl=dot(n,sun());
    float3 l=base*(SUNLIGHT*saturate((nl+.10)/1.10)*cast+surround(n,i.pos)*ao);
    float edge=pow(1.-saturate(dot(n,v)),3.2);
    l+=(base*.9+.018)*edge*(surround(n,i.pos)+SUNLIGHT*.35*cast*saturate(nl+.3))*ao*(1.-.6*wet);
    l+=SUNLIGHT*cast*(ggx(n,sun(),v,mix(.52,.26,wet))*mix(.34,1.5,wet));
    l+=mirrorSky(env,reflect(-v,n),5.4)*wet*(.03+.30*edge)*ao;
    return l;
    #undef LINE
}
float3 eyeball(Person i,constant Shot& s,float3 v,float cast,texture2d<float> iris,texture2d<float> env) {
    float2 u=i.uv.xy-(i.rest.x>0.?float2(.294,.707):float2(.707,.294));
    float r=length(u)/.125;
    float3 pattern=iris.sample(tex,i.uv.xy).rgb;
    float3 n=normalize(i.n);
    float3 white=float3(.62,.565,.53)*mix(.92,1.05,pattern.g);
    float3 colour=mix(float3(.085,.125,.105),float3(.27,.40,.36),pattern.r)+float3(.13,.06,.02)*exp(-pow((r-.5)*8.,2.));
    colour*=mix(1.,.22,smoothstep(.70,.98,r));
    colour=mix(float3(.004),colour,smoothstep(.37,.44,r));
    float3 base=mix(white,colour,1.-smoothstep(.92,1.05,r));
    float lid=.38+.62*smoothstep(.0062,-.0005,i.rest.z-1.4872+.006*s.expression.x);
    float3 l=base*(SUNLIGHT*.55*saturate(dot(n,sun())+.35)*max(cast,.25)+surround(n,i.pos))*lid;
    l+=mirrorSky(env,reflect(-v,n),3.2)*.055*lid;
    l+=float3(1.,.93,.82)*pow(saturate(dot(n,normalize(v+sun()*.6+float3(0,0,.5)))),240.)*.9;
    return l;
}
// Two shifted highlights along each lock, with pigment inside the second one.
float3 groom(Person i,constant Shot& s,float3 v,float cast,thread float& cover) {
    float3 T=normalize(i.a.xyz),N=normalize(i.n);
    float along=i.uv.y,phase=i.b.w,layer=i.b.y;
    bool cap=i.b.z>.5;
    float fiber=i.uv.x+sin(along*13.+phase*.74)*.19+.23*cos(along*5.2+phase);
    float width=fwidth(fiber);
    float detail=1.-smoothstep(.10,.55,width),bundle=1.-smoothstep(.8,2.6,width);
    float striation=(.54*sin(fiber*8.15+sin(fiber*2.35)*1.6)+.46*sin(fiber*15.3))*detail;
    float locks=(sin(fiber*1.45+phase)+.61*sin(fiber*3.12+phase))*bundle;
    // Individual hairs appear when the lens is close enough to resolve them.
    float hairs=noise(float2(fiber*31.,along*5.+phase))-.5+.7*(noise(float2(fiber*83.,along*9.))-.5);
    hairs*=1.-smoothstep(.006,.045,width);
    float variation=max(.25,.92+striation*mix(.52,.20,1.-smoothstep(.006,.05,width))+locks*.20+hairs*.62);
    float3 side=normalize(cross(N,T));
    N=normalize(N+side*(locks*.11+striation*.15+hairs*.30));
    float wet=s.expression.w;
    float3 pigment=float3(.098,.046,.0215)*i.uv.z*variation*mix(.70,1.,smoothstep(.0,.10,along))*layer;
    // Sun has bleached the ends and the top layer.
    pigment*=mix(float3(1.),float3(1.38,1.30,1.16),smoothstep(.35,.95,along)*.6);
    if(s.performance.z>.5)pigment*=float3(1.5,1.62,1.75);
    pigment*=mix(1.,.36,wet);
    float nl=dot(N,sun());
    float around=i.a.w;
    float depthShade=mix(.52,1.,smoothstep(1.375,1.50,i.rest.z));
    float3 l=pigment*(SUNLIGHT*1.05*saturate((nl+.28)/1.28)*cast+surround(N,i.pos)*1.05)*depthShade*around;
    float3 half1=normalize(v+sun()),half2=normalize(v+float3(-.25,.1,.95));
    float a=dot(normalize(T+N*(.085+.02*locks+.04*striation)),half1);
    float b=dot(normalize(T-N*(.15+.03*locks)),half1);
    float c=dot(normalize(T+N*.05),half2);
    float lit=saturate(nl+.22)*cast*variation*layer;
    l+=SUNLIGHT*lit*(.060*exp(-a*a*mix(150.,320.,wet))*(1.+1.4*wet)+pigment*1.55*exp(-b*b*46.));
    l+=float3(.40,.52,.68)*.034*exp(-c*c*70.)*variation*saturate(N.z+.35)*depthShade;
    // The low sun catches the outline.
    float rim=pow(1.-saturate(dot(normalize(i.n),v)),3.);
    l+=(pigment*2.4+.012)*SUNLIGHT*rim*saturate(.45+dot(-v,sun())+.4*nl)*cast;
    if(cap) {
        float front=smoothstep(-.017,.058,i.uv.w+.008*locks+.011*striation);
        cover=mix(front,1.,smoothstep(.25,.55,along));
        cover*=.60+.40*smoothstep(0.,.10,min(i.b.x,1.-i.b.x));
        cover*=1.-.45*smoothstep(.86,1.,along);
    } else {
        cover=saturate(.80+.18*striation+.12*locks)*(1.-smoothstep(.70,1.,along)*.8);
        if(i.uv.w<0.)cover*=(i.uv.w<-.75?.42:.90)*smoothstep(0.,.29,along)*(1.-smoothstep(.61,.99,along));
    }
    return l;
}
float3 trim(Person i,constant Shot& s,float3 v,float cast,texture2d<float> env) {
    bool sibling=s.performance.z>.5;
    float3 n=normalize(i.n),base=float3(.86,.80,.66);
    float rough=.34,strength=1.1,through=0.;
    if(i.kind==11) {
        base=sibling?float3(.012,.42,.62):float3(.96,.235,.012);
        through=.34;rough=.27;strength=1.5;
    } else if(i.kind==13) {base=float3(.030,.036,.042);rough=.22;strength=1.5;through=.1;}
    else if(i.kind==14) {base=sibling?float3(.55,.80,.86):float3(1.,.44,.08);rough=.20;strength=1.7;}
    float nl=dot(n,sun());
    float3 l=base*(SUNLIGHT*saturate((nl+through)/(1.+through))*mix(cast,1.,through*.4)+surround(n,i.pos)*i.a.w);
    float edge=pow(1.-saturate(dot(n,v)),4.);
    l+=SUNLIGHT*cast*ggx(n,sun(),v,rough)*strength;
    l+=mirrorSky(env,reflect(-v,n),3.8)*(.035+.42*edge)*i.a.w*strength*.8;
    return l;
}

float4 figure(Person i,constant Shot& s,texture2d<float> env,texture2d<float> skin,texture2d<float> complexion,
              texture2d<float> features,texture2d<float> details,depth2d<float> depth,depth2d<float> portrait) {
    float3 v=normalize(s.eye.xyz-i.pos),n=normalize(i.n);
    // The inside of a sleeve or a trouser leg faces the lens.
    bool inside=(i.kind==5||i.kind==9)&&dot(n,v)<-.12;
    if(inside)i.n=-i.n;
    float cast=s.performance.z>.5?.96:shadow(depth,portrait,i.pos,normalize(i.n),i.clip.xy,s);
    float3 l;
    if(i.kind==1)l=faceSkin(i,s,v,cast,skin,complexion,features,details,env);
    else if(i.kind==0)l=bodySkin(i,s,v,cast,skin,env);
    else if(i.kind==5||i.kind==9)l=cloth(i,s,v,cast,env)*(inside?.42:1.);
    else l=trim(i,s,v,cast,env);
    return float4(l,1.);
}
#define FIGURE Person i [[stage_in]],constant Shot& s [[buffer(1)]],\
    texture2d<float> env [[texture(0)]],texture2d<float> skin [[texture(1)]],texture2d<float> complexion [[texture(3)]],\
    texture2d<float> features [[texture(7)]],texture2d<float> details [[texture(8)]],\
    depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]]
fragment float4 swimmer(FIGURE) {
    if(i.pos.z<0.)discard_fragment();
    return record(develop(figure(i,s,env,skin,complexion,features,details,depth,portrait).rgb),i.clip,s);
}
// Seen through the surface: green-brown lake water swallows her within a metre, and the
// refracted outline wavers. Returns how much of her still shows.
float submerge(thread float3& l,float3 p,constant Shot& s) {
    if(s.take.x<10.8)return p.z<0.?0.:1.;
    float ripple=.007*(noise(p.xy*21.+s.lens.w*2.3)-.5)+.004*sin(p.x*31.+s.lens.w*5.);
    float below=ripple-p.z;
    if(below<=0.) {
        // A bright meniscus where wet cloth meets the lake.
        float film=smoothstep(.017,.0,-below);
        l=mix(l,float3(.42,.52,.55),film*(.30+.5*noise(p.xy*70.+s.lens.w*3.)));
        return 1.;
    }
    float3 v=normalize(s.eye.xyz-p);
    float path=below*(1.+.75/max(.25,v.z));
    l=l*exp(-path*float3(5.2,2.3,2.9))*.62+float3(.010,.040,.042)*(1.-exp(-path*3.));
    float cover=.92*exp(-path*3.1)*(1.-.45*pow(1.-saturate(v.z),3.));
    return cover*(.78+.44*noise(p.xy*24.+s.lens.w*2.7))*(1.-smoothstep(.45,.95,path));
}
fragment Covered waterline(FIGURE) {
    float3 l=figure(i,s,env,skin,complexion,features,details,depth,portrait).rgb;
    float cover=submerge(l,i.pos,s);
    int count=int(s.dimensions.z+.5);
    float threshold=dither(i.clip.xy);
    uint mask=0;
    for(int k=0;k<count;k++)if(cover*count>k+threshold)mask|=1u<<k;
    if(mask==0)discard_fragment();
    return {record(develop(l),i.clip,s),mask};
}
// Hair, lashes and eyes. Coverage goes into the multisample mask, so fine strands
// thin out smoothly without having to be sorted.
fragment Covered strands(Person i [[stage_in]],constant Shot& s [[buffer(1)]],
                         texture2d<float> env [[texture(0)]],texture2d<float> cards [[texture(2)]],
                         texture2d<float> iris [[texture(9)]],texture2d<float> lashes [[texture(10)]],
                         depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]]) {
    if(i.pos.z<(s.take.x<10.8?0.:-.6))discard_fragment();
    float3 v=normalize(s.eye.xyz-i.pos);
    float cast=s.performance.z>.5?.96:shadow(depth,portrait,i.pos,normalize(i.n)*2.2,i.clip.xy,s);
    float cover=1.;
    float3 l;
    if(i.kind==8)l=groom(i,s,v,cast,cover);
    else if(i.kind==7) {
        float4 t=cards.sample(tex,i.uv.xy);
        cover=smoothstep(.18,.62,t.a);
        float3 n=faceforward(normalize(i.n),-v,normalize(i.n));
        float3 pigment=float3(.105,.049,.023)*(.32+1.25*t.r)*mix(1.,.36,s.expression.w);
        if(s.performance.z>.5)pigment*=1.7;
        float h=dot(normalize(float3(.05,.1,1.)),normalize(v+sun()));
        l=pigment*(SUNLIGHT*saturate((dot(n,sun())+.3)/1.3)*cast+surround(n,i.pos));
        l+=SUNLIGHT*cast*.05*t.r*exp(-h*h*22.)*saturate(dot(n,sun())+.2);
    } else if(i.kind==6) {
        cover=saturate(lashes.sample(tex,i.uv.xy).a*(i.rest.z<1.487?.55:1.));
        l=float3(.012,.007,.005);
    } else if(i.kind==2)l=eyeball(i,s,v,cast,iris,env);
    else {
        // Teeth and tongue sit in the shade of the lips.
        float3 n=normalize(i.n);
        float open=saturate(.46+1.5*s.performance.x+.36*s.expression.x);
        float inside=smoothstep(-.084,-.120,i.rest.y)*open;
        float3 base=i.kind==3?float3(.93,.88,.78):float3(.34,.10,.085);
        l=base*(surround(n,i.pos)*.9+SUNLIGHT*.42*cast*saturate(dot(n,sun())+.25))*inside;
        if(i.kind==3)l+=.05*inside*pow(saturate(dot(n,normalize(v+float3(0,0,.4)))),60.);
    }
    cover*=submerge(l,i.pos,s);
    int count=int(s.dimensions.z+.5);
    float threshold=dither(i.clip.xy+float2(i.kind*5,i.kind*11));
    uint mask=0;
    for(int k=0;k<count;k++)if(cover*count>k+threshold)mask|=1u<<k;
    if(mask==0)discard_fragment();
    return {record(develop(l),i.clip,s),mask};
}
// Tinted, faintly mirrored prescription lenses. Her eyes stay visible behind them.
fragment float4 goggles(Person i [[stage_in]],constant Shot& s [[buffer(1)]],texture2d<float> env [[texture(0)]],
                        depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]]) {
    if(i.pos.z<0.)discard_fragment();
    float3 v=normalize(s.eye.xyz-i.pos),n=normalize(i.n);
    if(dot(n,v)<0.)n=-n;
    float cast=s.performance.z>.5?.9:shadow(depth,portrait,i.pos,n,i.clip.xy,s);
    float3 r=reflect(-v,n);
    float facing=saturate(dot(n,v));
    float fresnel=.055+.80*pow(1.-facing,3.6);
    float edge=smoothstep(.62,1.,1.-i.uv.y);
    float3 sky=mirrorSky(env,r,2.4);
    // Colour deepens towards the thick edge of the glass.
    float3 tint=float3(.016,.105,.128)*(.45+.55*cast)*(.55+.9*edge);
    float3 l=tint+sky*fresnel*float3(.82,1.02,1.10);
    float glint=pow(saturate(dot(r,sun())),420.)*5.+pow(saturate(dot(r,sun())),30.)*.10;
    l+=SUNLIGHT*cast*glint;
    float cover=saturate(.30+.26*edge+fresnel*.8);
    float3 rgb=grade(develop(l),i.clip.xy/s.dimensions.xy,s);
    return float4(rgb*cover+max(develop(l)-1.,0.)*(1.-cover),cover);
}

vertex Back sky(uint id [[vertex_id]]) {
    float2 xy=float2(id==1?3:-1,id==2?3:-1);
    return {float4(xy,1,1),xy};
}
float waves(float2 p,float t) {
    float2 q=rot(p,1.05);
    return .41*noise(q*float2(2.63,6.41)+float2(.893,t*1.615))+
           .23*noise(p*float2(6.78,11.3)-float2(1.38*t,t))+
           .115*noise(q*float2(15.51,20.72)+float2(1.97*t,-t*1.73))+
           .035*noise(p*float2(44.3,36.)-t*3.);
}
fragment float4 lake(Back i [[stage_in]],constant Shot& s [[buffer(1)]],texture2d<float> env [[texture(0)]],
                     depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]],
                     texture2d<float> mirror [[texture(5)]]) {
    float3x3 camera=basis(s);
    float3 ray=normalize(camera*float3(i.xy*float2(s.lens.z,1.)*s.lens.y,1.));
    float2 uv=i.xy*float2(.5,-.5)+.5;
    float3 rgb=landscape(env,ray,.35);
    float away=1000.;
    if(ray.z<-.003) {
        float t=s.lens.w;
        float dist=-s.eye.z/ray.z;
        float2 p=s.eye.xy+ray.xy*dist;
        float w=waves(p,t);
        float e=clamp(dist*.0029,.019,.14);
        float2 slope=(float2(waves(p+float2(e,0),t),waves(p+float2(0,e),t))-w)*(.0132/e);
        float elapsed=max(0.,s.take.x-10.915);
        float2 source=p-float2(2.025,9.417);
        float r=length(source);
        float wave=r-1.093*elapsed;
        float ring=step(.01,elapsed)*exp(-2.6*abs(wave))*(1.-smoothstep(1.5,3.8,elapsed));
        slope+=.154*ring*sin(wave*30.)*source/(r+.01);
        float3 n=normalize(float3(slope,1.));
        float3 ref=reflect(ray,n);
        ref.z=abs(ref.z);
        float3 reflection=landscape(env,ref,2.36+.84*w);
        float2 warp=(float3(slope,0)*camera).xy;
        float4 local=mirror.sample(tex,uv+float2(.14*warp.x,.43*warp.y));
        reflection=local.rgb+reflection*(1.-local.a);
        float fres=.174+.76*pow(1.-saturate(dot(-ray,n)),3.82);
        away=dist*dot(ray,camera[2]);
        float cast=shadow(depth,portrait,float3(p,0),float3(0,0,1),i.clip.xy,s);
        float3 base=mix(float3(.55,.469,.262),float3(.067,.204,.223),smoothstep(1.,5.3,p.y+.57*w));
        base*=.5+.58*cast;
        float3 lake=sqrt(mix(base*base,reflection*reflection,fres));
        lake=mix(lake,float3(.422,.596,.652),.35*smoothstep(13.,88.,dist));
        float glint=pow(saturate(dot(ref,sun())),184.)*1.22;
        lake+=cast*float3(.995,.87,.645)*glint;
        float foam=(1.-smoothstep(.15,.43+elapsed*.352,r+.269*w))*(1.-smoothstep(.57,2.52,elapsed))*step(.02,elapsed);
        float swim=length(p-float2(2.427,9.584));
        foam+=.67*smoothstep(12.88,13.43,s.take.x)*(1.-smoothstep(.16,.53,swim));
        float bubbles=noise(p*57.+w*3.);
        lake=mix(lake,float3(.818,.882,.892),saturate((.33+.84*bubbles)*foam+.177*ring)*smoothstep(.1,.45,w));
        rgb=mix(lake,rgb,smoothstep(173.,561.,dist));
    }
    return float4(grade(rgb,uv,s),away);
}
struct Drop {float4 clip [[position]];float2 xy;float4 varying;};
// A crown of torn, stretched water rises first, with low foam at its foot, then a cloud
// of fine drops drawn out by their speed.
vertex Drop droplets(uint id [[vertex_id]],uint index [[instance_id]],constant Shot& s [[buffer(1)]]) {
    float2 corners[6]={float2(-1,-1),float2(1,-1),float2(-1,1),float2(-1,1),float2(1,-1),float2(1,1)};
    float2 q=corners[id];
    float a=hash(float2(index,12.))*6.283;
    float b=hash(float2(index,4.)),j=hash(float2(index,1.)),k=hash(float2(index,3.));
    bool second=index>=2450,jet=index<520,puff=index<70;
    float t=s.take.x-(second?12.966:10.922)-(jet?.12:.27)*k;
    if(t<0.)return {float4(2.,2.,2.,1.),q,float4(0)};
    // Fingers of the crown: neighbours rise together, so it breaks into tongues.
    float tongue=.62+.38*sin(a*7.+2.*sin(a*3.));
    float speed=puff?1.2*b:(second?1.82:jet?3.75*tongue:4.5)*(.34+.66*b);
    float r=(second?.10:.15)+(jet?.55+.45*b:.50+1.15*j)*t*(second?.55:1.);
    float2 out=float2(cos(a),sin(a));
    float3 centre=float3(second?float2(2.421,9.584):float2(1.98+.12*k,9.42),0);
    float3 p=centre+float3(out*r,speed*t-4.9*t*t);
    float3 velocity=float3(out*(jet?.8:1.05),speed-9.8*t);
    if(p.z<-.02)return {float4(2.,2.,2.,1.),q,float4(0)};
    float3x3 camera=basis(s);
    float2 along=(velocity*camera).xy;
    float pace=length(along);
    along=pace>.01?along/pace:float2(0,1);
    float radius=puff?.10+.09*j:jet?.016+.040*j*j:.0016+.0072*b*b*(.4+.6*j);
    float reach=puff?1.:jet?(.055+.075*k+.030*pace)/radius:1.+.42*pace;
    float2 o=float2(-along.y,along.x)*q.x*radius+along*q.y*radius*reach;
    p+=camera*float3(o,0);
    float life=jet?exp(-t*2.2)*smoothstep(0.,.05,t):1.;
    float fade=puff?.34:jet?.95:.40+.5*k;
    return {project(p,s),q,float4(fade*life*(second?.7:1.),t,puff?2.:jet?1.:0.,index*1.37)};
}
fragment float4 spray(Drop d [[stage_in]],constant Shot& s [[buffer(1)]]) {
    float r=dot(d.xy,d.xy);
    if(r>1.)discard_fragment();
    float alpha;float3 c;
    float kind=d.varying.z,seed=d.varying.w;
    if(kind>1.5) {
        float torn=noise(d.xy*3.1+seed)*.6+noise(d.xy*9.+seed)*.4;
        alpha=smoothstep(.34,.72,torn)*(1.-r);
        c=float3(.74,.82,.84);
    } else if(kind>.5) {
        // Ligaments: strands along the motion that thin out and tear with time.
        float strand=noise(float2(d.xy.x*3.4+seed,d.xy.y*1.3+seed*2.))*.62+noise(float2(d.xy.x*8.+seed,d.xy.y*4.5))*.38;
        float tear=.36+.34*saturate(d.varying.y*1.7)+.10*d.xy.y;
        alpha=smoothstep(tear,tear+.13,strand)*(1.-smoothstep(.35,1.,r));
        float ridge=smoothstep(tear+.10,tear+.30,strand);
        c=mix(float3(.46,.62,.67),float3(1.22,1.14,1.00),ridge);
        alpha*=.50+.50*ridge;
    } else {
        // Each drop is a tiny lens: dark at the rim with one bright point of sun.
        float spark=pow(saturate(1.-length(d.xy-float2(.25,.30))*1.35),2.);
        alpha=(1.-smoothstep(.45,1.,r))*(.42+.75*spark);
        c=mix(float3(.40,.55,.60),float3(1.55,1.40,1.12),spark);
    }
    return float4(grade(c,d.clip.xy/s.dimensions.xy,s),saturate(alpha*d.varying.x));
}

// Small circle of confusion in the distance and a little halation from sunlit surfaces.
fragment float4 finishLens(Back i [[stage_in]],constant Shot& s [[buffer(1)]],
                           texture2d<float> image [[texture(0)]],depth2d<float> depth [[texture(1)]]) {
    float2 uv=i.xy*float2(.5,-.5)+.5;
    float2 size=s.dimensions.xy;
    float d=image.read(uint2(i.clip.xy)).a;
    // Contact shading. Compare nearby distances with the plane through this pixel.
    float contact=0.;
    #define FAR(at) (1.-depth.sample(nearest,at))
    float here=FAR(uv);
    if(s.dimensions.w>.5 && here>.0030) {
        // Inverse distance is linear on screen across any flat surface.
        float reach=.17*here/(.043*s.lens.y*2.);
        float2 px=1./size;
        float r=FAR(uv+float2(px.x,0))-here,l=here-FAR(uv-float2(px.x,0));
        float b=FAR(uv+float2(0,px.y))-here,t=here-FAR(uv-float2(0,px.y));
        float2 slope=float2(abs(r)<abs(l)?r:l,abs(b)<abs(t)?b:t);
        float turn=dither(i.clip.xy)+.13*grain(i.clip.xy),stretch=.86+.28*grain(i.clip.xy+37.);
        for(int k=0;k<20;k++) {
            float2 o=spiral(k,20.,turn)*reach*stretch;o.x/=s.lens.z;
            float plane=.043/max(1e-5,here+dot(slope,o*size));
            float gap=plane-.043/max(1e-5,FAR(uv+o));
            contact+=smoothstep(.006,.045,gap)*(1.-smoothstep(.10,.34,gap));
        }
        contact=saturate(contact/20.*1.5-.05)*smoothstep(.0030,.0045,here);
        // Nothing below the lake surface touches anything.
        float3x3 camera=basis(s);
        float3 ray=camera*float3(i.xy*float2(s.lens.z,1.)*s.lens.y,1.);
        contact*=smoothstep(.0,.03,s.eye.z+ray.z*d);
    }
    #undef FAR
    float focus=mix(3.,5.,smoothstep(.0,4.,s.eye.x));
    float circle=max(smoothstep(focus+1.,focus+15.,d),6.*(1.-smoothstep(.50,1.35,d)));
    float2 texel=1./size;
    float2 scale=texel*(.61+size.y*(.00036+.00125*circle));
    float3 c=image.sample(tex,uv).rgb;
    float3 sum=0.,hot=0.;
    for(int k=0;k<8;k++) {
        float angle=k*2.39996;
        float2 offset=float2(cos(angle),sin(angle))*sqrt(float(k+1)*.125);
        float3 sample=image.sample(tex,uv+offset*scale).rgb;
        sum+=sample*sample;
        float3 wide=image.sample(tex,uv+offset*texel*(.009*size.y)).rgb;
        hot+=min(max(wide-.636,0.),1.4);
    }
    c=sqrt(mix(c*c,sum*.125,min(1.,.54+.35*circle)));
    c*=1.-float3(.44,.50,.52)*contact;
    c+=hot*.043*float3(1.,.876,.675);
    float l=dot(c,float3(.219,.698,.083));
    float3 cool=float3(.006,.026,.034);
    // Roll bright values off like film before the contrast curve.
    c=select(c,.80+.22*(1.-exp(-(c-.80)/.22)),c>.80);
    c=mix(c,c*c*(3.-2.*c),.236);
    c+=cool*(1.-l)+float3(.084,.044,.008)*smoothstep(.33,.86,l);
    c*=1.-.114*smoothstep(.22,.685,length(uv-.5));
    float grain=hash(floor(i.clip.xy)+floor(s.lens.w*24))-.5;
    return float4(saturate(c+grain*.021),1);
}

