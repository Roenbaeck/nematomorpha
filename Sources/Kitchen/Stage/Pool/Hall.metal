#include <metal_stdlib>
using namespace metal;

// The frame and all the moving objects look through the same 36 mm camera.
// All colours are in display space. Water.metal and Desk.metal develop theirs from linear light.
struct Hall {
    float4 eye, forward, right, up; // lens / 36, seconds, aspect, Elin's shift
    float4 crop, window;           // centre, extent / depth sign, condensation, wipe
    float4 number;                 // the depth figures in the live frame
    float4 cup;
    float4 movement;               // sip
    float4 around;                 // a panorama's reach: left, right, below, above. Else zero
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
// The picture behind everything, seen along a direction from the eye.
float3 baked(float3 v, constant Hall& h) {
    return float3(dot(v,h.bakedRight.xyz),dot(v,h.bakedUp.xyz),dot(v,h.bakedForward.xyz));
}
float2 panorama(float3 v, constant Hall& h) {
    float3 d=normalize(baked(v,h));
    return float2(atan2(d.x,d.z)-h.around.x,h.around.w-asin(d.y))/float2(h.around.y-h.around.x,h.around.w-h.around.z);
}
float3 sight(float2 uv, constant Hall& h) {
    float2 pos=(uv-.5)*float2(1,-.5);
    return h.forward.xyz+(h.right.xyz*pos.x+h.up.xyz*pos.y)/h.eye.w;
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
// How much of the line of sight goes through the glass of the gallery, and not past a post or a rail.
// Away from where she stands the pane is clear.
float glazed(float3 v, float2 uv, constant Hall& h) {
    if(v.y<=.001)return 0.;
    // On the pane, and where the front of the posts is. She sees most of them from the side.
    float2 p=h.eye.xz+v.xz*(-2.013-h.eye.y)/v.y;
    float front=h.eye.x+v.x*(-2.1075-h.eye.y)/v.y;
    float middle=(p.x+front)*.5;
    float post=abs(middle-(middle>24.5?26.:4.*round((middle+1.)*.25)-1.))-abs(p.x-front)*.5;
    float2 w=fwidth(p)+.002;
    return step(-2.,p.x)*step(p.x,27.)*smoothstep(.0575,.0575+w.x,post)*smoothstep(.6545,.6545+w.y,p.y)*smoothstep(3.0415,3.0415-w.y,p.y)
           *smoothstep(1.35,.62,length((uv-.5)*float2(1.,.7)));
}
// Breath on the inner pane, with the circle she has wiped clear.
float condensation(float2 uv, float grain, constant Hall& h, thread float& drop) {
    drop=0.;
    if(h.window.z<=0.)return 0.;
    float2 delta=(uv-h.window.xy)*float2(2,1);
    float r=length(delta);
    float arc=atan2(delta.y,delta.x)+3.142;
    float wiped=(1.-smoothstep(.198,.229,r+sin(arc*6.)*.006))*
                 smoothstep(arc,arc+.3,h.window.w*6.66);
    float fog=cloud(uv*6.)*.6+cloud(uv*16.)*.3+cloud(uv*40.)*.1;
    float cover=(.08+.36*fog+.09*grain)*h.window.z;
    cover+=.39*h.window.z*smoothstep(.265,.015,r);
    cover*=1.-wiped*(.95+.045*sin(r*340.));
    float2 cell=uv*float2(240.,119.);
    float2 d=fract(cell)-.5;
    d.y*=.77;
    drop=smoothstep(.17,.13,length(d))*step(.878,hash(floor(cell)))*(1.+d.y/.17);
    return cover;
}
// The breath as a layer on the picture: colour and cover, for a direction from the eye.
float4 breathed(float3 v, float grain, constant Hall& h, texture2d<float> image) {
    if(h.window.z<=0.)return float4(0);
    float3 d=baked(v,h);
    if(d.z<.05)return float4(0);
    float2 uv=.5+h.bakedForward.w*float2(d.x,-2.*d.y)/d.z;
    float drop,cover=condensation(uv,grain,h,drop)*glazed(v,uv,h);
    if(cover<.002)return float4(0);
    float2 at=panorama(v,h),wide=.0036*cover/float2(h.around.y-h.around.x,h.around.w-h.around.z);
    float3 blur=float3(0);
    for(int i=0;i<6;i++)blur+=image.sample(linearTex,at+path(1.0472*i+grain*.32)*wide).rgb;
    return float4(mix(blur/6.,float3(.73,.81,.82),.54)+drop*.17+.043*(grain-.5),cover);
}
fragment float4 gallery(Wall input [[stage_in]],constant Hall& h [[buffer(1)]],
                        texture2d<float> image [[texture(0)]]) {
    float t=h.forward.w;
    float2 uv=input.uv;
    float2 pos=(uv-.5)*float2(1,-.5);
    float3 v=sight(uv,h);
    float3 c=image.sample(linearTex,h.around.y>0.?panorama(v,h):uv).rgb;
    float grain=hash(floor(uv*float2(2160,1080))+floor(t*19.)*.37);
    float4 mist=breathed(v,grain,h,image);
    c=mix(c,mist.rgb,saturate(mist.a));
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

// A silicone cap dipping below the ears, two mirrored lenses and straps.
// The contours are in the same rest coordinates as the skinned head.
Form worn(uint id,uint piece,constant Hall& h) {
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
    return f;
}
// Use a real hand from the cast in the wipe. Turn its resting palm flat to
// the glass. The only other thing in view is the ribbed end of her sleeve.
float2 contact(constant Hall& h) {
    float w=h.window.w;
    float2 wipe=path(3.142+6.283185*w)*.125;
    float enter=1.-smoothstep(0.,.17,w)+smoothstep(.82,1.,w);
    return screen(h.number.xy+wipe*float2(.5,1)*h.eye.w/h.bakedForward.w,h)*float2(h.right.w,.999)*.5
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
        // The sleeve goes on out of the picture, also when she reaches up.
        float z=piece==0 ? (g.y>0. ? -.745+.574*g.y : -1.4) : -.194+.104*g.y;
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
