#include <metal_stdlib>
using namespace metal;

// The frame and all the moving objects look through the same 36 mm camera.
// All colours are in display space except the desk actor's lighting.
struct Hall {
    float4 eye, forward, right, up; // lens / 36, seconds, aspect, Elin's shift
    float4 crop, window;           // centre, extent / depth sign, condensation, wipe
    float4 swimmer;                // head, direction, prone, stroke
    float4 cup;
    float4 movement;               // sip, glance, mouth, still view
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
    float3 c=image.sample(linearTex,uv).rgb;
    float2 pos=(uv-.5)*float2(1,-.5);
    float grain=hash(floor(uv*float2(2160,1080))+floor(t*19.)*.37);
    if(abs(h.swimmer.y)>.5) {
        float3 v=h.forward.xyz+(h.right.xyz*pos.x+h.up.xyz*pos.y)/h.eye.w;
        float3 plane=h.eye.xyz-h.eye.z*v/min(-.0001,v.z);
        float edge=h.eye.z*plane.y/max(.01,plane.y-h.eye.y);
        float mask=smoothstep(.35,.38,edge)*smoothstep(.0,.08,min(min(plane.x,25.-plane.x),10.-plane.y));
        mask*=smoothstep(.016,.14,c.b-c.r+.05);
        if(h.movement.w>.5)mask*=1.-smoothstep(.768,.797,uv.x);
        if(mask>.0) {
            float2 q=plane.xy-float2(h.swimmer.x,1.29);
            q.x*=h.swimmer.y;
            float u=saturate(-q.x);
            float relief=cloud(plane.xy*float2(5.3,12.)+float2(-t*1.54,t));
            float wake=.92*exp(-3.2*abs(abs(q.y)-.23-.13*u)-.8*abs(q.x))*
                       smoothstep(.5,-.25,q.x)*h.swimmer.z;
            float wave=(1.+.82*h.cup.w)*sin(length(q)*35.-t*9.)*exp(-1.6*length(q));
            float2 shift=float2(relief-.5,cloud(plane.xy*8.+t*.73)-.5);
            float3 water=image.sample(linearTex,uv+shift*(.007+.041*wake)+wave*.015).rgb;
            water+=float3(.094,.124,.139)*(relief-.5)+max(.0,wave)*.13;
            water+=float3(.66,.8,.82)*wake*smoothstep(.33,.79,relief);
            water*=1.-.24*exp(-3.*length(q+float2(.06,.0)));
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

// Articulated volumes. Axes, lengths and joints are in metres. Only the part
// above the deck line can be seen. Submerged limbs break up at the surface.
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
Form limb(float3 v,float3 a,float3 b,float r,float3 col) {
    float3 z=normalize(b-a);
    float3 x=normalize(cross(z,abs(z.x)>.87?float3(0,1,0):float3(1,0,0)));
    float3 y=cross(z,x);
    float3 radial=(x*v.x+y*v.y);
    float d=.5*distance(a,b);
    float3 pt=(a+b)*.5+radial*r+z*(v.z*r*.92+d*clamp(v.z*2.,-1.,1.));
    return {pt,normalize(radial+z*v.z),col};
}
struct Local {float4 p,n,uv,jaw,tint; uint joint,weight; float2 blink;};
float lift(constant Hall& h) {
    return .5-.5*cos(h.swimmer.w*3.58);
}
float3 crown(constant Hall& h) {
    return float3(0,0,mix(.218,.006+.097*lift(h),h.swimmer.z)
                        -.172*smoothstep(.04,.69,h.cup.w));
}
float pitch(constant Hall& h) {
    return h.swimmer.z*(1.09-.72*lift(h))+.37*h.cup.w;
}
Vertex swimmerPart(Form f,float2 g,constant Hall& h) {
    float turn=h.cup.w;
    float2 heading=float2(h.swimmer.y*cos(turn*1.570796),sin(turn*1.570796));
    float2x2 yaw=float2x2(heading,float2(-heading.y,heading.x));
    f.p.xy=yaw*f.p.xy;
    f.n.xy=yaw*f.n.xy;
    f.p.xy+=float2(h.swimmer.x,1.29);
    if(f.p.z<0.)f.p.z*=.65;
    return {project(f.p,h),f.p,f.n,f.albedo,g,0};
}
// Adult head and neck from the same company as the beach, with a silicone
// cap and goggles. The crown and the goggle strap move with the face.
vertex Vertex swimHead(uint id [[vertex_id]],device const Local* data [[buffer(0)]],
                       constant Hall& h [[buffer(1)]]) {
    Local a=data[id];
    float3 p=float3(-a.p.y-.065,a.p.x,a.p.z-1.551);
    float3 n=float3(-a.n.y,a.n.x,a.n.z);
    p.xz=rotate(p.xz,-pitch(h));
    n.xz=rotate(n.xz,-pitch(h));
    Form face={p+crown(h),n,float3(a.n.w)};
    Vertex o=swimmerPart(face,a.uv.xy,h);
    o.kind=a.p.z;
    return o;
}
vertex Vertex lengthSwimmer(uint id [[vertex_id]],uint piece [[instance_id]],constant Hall& h [[buffer(1)]]) {
    float2 g=grid(id);
    float3 v=globe(g);
    float t=h.swimmer.w, swim=h.swimmer.z;
    piece+=1;
    float stroke=t*3.58;
    float pull=(.5-.5*cos(stroke))*swim;
    float3 skin=float3(.80,.565,.441);
    float3 suit=float3(.063,.125,.178);
    float3 head=crown(h);
    float3 neck=head+float3(-.052*swim,0,-.139+.071*swim);
    float3 shoulders=neck+float3(-.074*swim,0,-.066+.044*swim);
    float3 waist=shoulders+float3(-.445*swim,0,-.47+.432*swim);
    float tilt=pitch(h);
    Form f;
    if(piece<7) {
        float3 cap=float3(.842,.051,.041);
        float d=piece%2==0?1.:-1.;
        if(piece==1)f=oval(v,float3(-.023,0,.065),float3(.111,.088,.093),cap);
        if(piece==2)f=oval(v,float3(-.065,0,.041),float3(.072,.081,.082),cap);
        if(piece==3||piece==4)f=oval(v,float3(.084,.036*d,.012),float3(.023,.034,.021),suit);
        if(piece==5||piece==6)f=limb(v,float3(.08,.053*d,.015),float3(-.074,.102*d,.021),.007,suit);
        f.p.xz=rotate(f.p.xz,-tilt);
        f.n.xz=rotate(f.n.xz,-tilt);
        f.p+=head;
    } else if(piece==7)f=limb(v,neck,shoulders,.061,skin);
    else if(piece==8) {
        f=limb(v,shoulders,waist,.107,suit);
        f.p.y*=1.43;
    } else {
        float side=piece%2==0?1.:-1.;
        float3 shoulder=shoulders+float3(.006,side*.143,-.016);
        float3 elbow=shoulder+float3(swim*(.262-.339*pull),side*(.04+pull*.185),-.258+.213*swim);
        float3 hand=elbow+float3(.164+swim*(.159-.224*pull),-side*(.089+.186*pull),-.14+.102*swim);
        if(piece<11)f=limb(v,shoulder,elbow,.058,skin);
        else if(piece<13)f=limb(v,elbow,hand,.043,skin);
        else {
            float3 hip=waist+float3(0,.091*side,0);
            float kick=sin(stroke*2.)*side*swim;
            f=limb(v,hip,hip+float3(-.79*swim,0,-.759+.695*swim+.062*kick),.071,suit);
        }
    }
    return swimmerPart(f,g,h);
}
fragment float4 lengthLight(Vertex i [[stage_in]], constant Hall& h [[buffer(1)]],
                            texture2d<float> skin [[texture(1)]]) {
    if(i.kind>0. && i.kind<1.416)discard_fragment();
    float3 n=normalize(i.n), v=normalize(h.eye.xyz-i.p);
    float2 q=i.p.xy;
    float t=h.forward.w;
    float z=i.p.z+.015*sin(q.x*24.+q.y*41.+t*7.)+.01*sin(q.y*32.-t*5.);
    float edge=(h.eye.z*q.y-i.p.z*h.eye.y)/(q.y-h.eye.y);
    float2 screenPoint=project(i.p,h).xy/project(i.p,h).w;
    float u=.5*screenPoint.x*h.crop.z+h.crop.x;
    if(edge<.347 || z<-.22 || q.x<0. || q.x>25.)discard_fragment();
    if(h.movement.w>.5 && u>.789)discard_fragment();
    float spec=pow(saturate(dot(n,normalize(v+normalize(float3(.3,1,1))))),31.);
    float3 color=i.kind>0.?skin.sample(linearTex,i.uv).rgb*float3(.9,.752,.687)*i.albedo.x:i.albedo;
    float3 c=color*(.50+.32*saturate(n.z)+.18*saturate(-n.y))+.29*spec;
    c+=.018*cloud(q*77.);
    c=mix(c,float3(.41,.69,.723),.067);
    c+=float3(.065,.141,.15)*pow(1.-saturate(dot(n,v)),2.);
    float submerged=smoothstep(.019,-.046,z);
    c=mix(c,float3(.088,.46,.481),submerged*.67);
    c+=.24*smoothstep(.024,0.,abs(z));
    float a=smoothstep(-.112,.045,z)*.86+.093;
    c=mix(c,float3(.78,.93,.92),.44*smoothstep(.011,-.033,z)*cloud(q*16.-t*3.));
    return float4(c,a);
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
