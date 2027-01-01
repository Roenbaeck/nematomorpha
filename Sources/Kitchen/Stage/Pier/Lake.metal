#include <metal_stdlib>
using namespace metal;
// take.w is the pass: 0 sun map, 1 reflection, 2 view, 3 close shadow map around Elin,
// at dusk the one from the lamp in the hatch.
// dimensions.z is the number of samples. expression is smile, eyelids, gaze, wetness.
// performance.w is how much the lens attends to something in the player's hands.
// hinge is where the serving hatch hangs and how far it is open. take.z is the kiosk's turn.
// The rest is only read at dusk. torch is a lamp in somebody's hand and its strength, beam the place it
// points at. above is the middle of the map seen from the sky. hour is how far the gloom has come and
// whether anybody stands in the light from the hatch.
struct Shot { float4 eye, lens, take, hinge, dimensions, performance, expression, focus, torch, beam, above, hour; };
struct BeachVertex {float4 p, n, c;};
// Position and material, normal and occlusion, texture lanes, jaw, smile, packed joints
// and weights, eyelids. Hair keeps its tangent and strand data in the jaw and smile lanes.
// Cloth keeps its flat pattern position and the distance to the nearest hem there.
struct PersonVertex {float4 p, n, uv, jaw, smile; uint joint, weight; float2 blink;};
constant uint JOINTS=27;
struct Scene {
    float4 clip [[position]];
    float3 pos;
    half3 n, tint;
    // Material with the atlas column in its fraction, and the variation or atlas row.
    float2 mark;
#ifdef WHITE
    // The place and direction before a door or a cart was moved, for the grain of its boards.
    float3 own;
    half3 facing;
#endif
};
// The same for the vertex stage, which also cuts everything off at the surface of the lake. A
// fragment that discards would make the GPU shade what stands behind it as well.
struct Built {
    float4 clip [[position]];
    float3 pos;
    half3 n, tint;
    float2 mark;
#ifdef WHITE
    float3 own;
    half3 facing;
#endif
    float above [[clip_distance]];
};
struct Person {
    float4 clip [[position]];
    // Taken inside the triangle. At the middle of an edge pixel they could lie far outside it, and
    // a sliver of skin would flash for one picture.
    float3 pos [[centroid_perspective]], n [[centroid_perspective]], rest [[centroid_perspective]], soft [[centroid_perspective]];
    float4 uv [[centroid_perspective]], a [[centroid_perspective]], b [[centroid_perspective]];
    int kind [[flat]];
    float cut [[clip_distance]];
};
struct Covered {float4 color [[color(0)]];uint mask [[sample_mask]];};
struct Back {float4 clip [[position]];float2 xy;};
// The simulated splash: corner and width of its patch, time as a slice, and whether it runs.
struct Splash {float4 patch;float4 centre;float slice,on,count,spare;};
// People who disturb the lake: place, how much and how wide. Clouds of silt: place, radius and
// density. A ring from one heavy movement: place, seconds since and strength. The blue lamp on the
// road: place and brightness. state is whether Elin stands in the lake, after her splash has settled, and
// how many there are of the first two.
struct Stir {float4 waders[8];float4 silt[3];float4 ring,beacon,state;};
struct Drop {packed_float3 p;float born;packed_float3 v;float radius;float life,sheet,froth,tau;};
constexpr sampler tex(filter::linear, mip_filter::linear, address::clamp_to_edge);
// The ground is seen almost edge on, where an ordinary sampler would smear it.
constexpr sampler flat_(filter::linear,mip_filter::linear,max_anisotropy(4),address::clamp_to_edge);
constexpr sampler horizon(filter::linear,mip_filter::linear,s_address::repeat,t_address::clamp_to_edge);
constexpr sampler wrap(filter::linear,mip_filter::linear,address::repeat);
constexpr sampler volume(filter::linear,address::clamp_to_edge);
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
#ifdef DUSK
// The sun has gone behind the woods. What is left comes from the sky, most of it from where the sky is
// open: over the lake and towards the west. This file is compiled a second time for that hour.
float3 sun() {return float3(.3714,.2971,.8797);}
constant float3 WEST=float3(.9285,-.3714,0.);
#ifdef WHITE
// The other times it is compiled for a morning with an even white sky. The light comes from above then, too,
// and no lamp is lit. TARN is the little lake in the forest, HUT the beach with the room inside the kiosk.
constant float3 HAZE=float3(.735,.765,.775);
#else
constant float3 HAZE=float3(.335,.392,.478);
#endif
#else
float3 sun() {return normalize(float3(.81,-.33,.60));}
constant float3 HAZE=float3(.532,.642,.692);
#endif
// The sun map reaches from the end of the pier to the wall behind the kiosk. Seen from the sun
// that stretch is wider than it is tall.
constant float2 SUNMAP=float2(13.6,9.2);
#ifdef DUSK
// At dusk a map looks straight down the light instead, and travels with the player. It only has to
// say what covers a place from the sky. The same numbers as PierSight.sky.
constant float OVERHEAD=14.;
float4 lightClip(float3 p,constant Shot& s) {
    float3 right=normalize(cross(float3(0,0,1),sun()));
    float3 up=cross(sun(),right);
    float3 q=p-s.above.xyz;
    return float4(dot(q,right)/OVERHEAD,dot(q,up)/OVERHEAD,.50-dot(q,sun())/55.,1);
}
// The kiosk's own axes: x to the south, y out through the hatch, z up from the yard. The numbers are
// those of place() in shore.py and of the hatch and the lamps in kiosk.py.
float3 yard(float3 p) {
#ifdef TARN
    // There is no kiosk here.
    return float3(0.,-1000.,0.);
#endif
    float2 d=p.xy-float2(-9.2,-4.5);
    return float3(d.x*.20791-d.y*.97815,d.x*.97815+d.y*.20791,p.z-.62);
}
constant float3 LAMPS[2]={float3(-.62,-1.15,2.17),float3(.78,-1.45,2.17)};
constant float3 BETWEEN=float3(.08,-1.30,2.17);
constant float3 LAMPLIGHT=float3(1.,.53,.205);
// What the lamps see through the hatch: a second map, for the shadows of those who stand before it.
constant float NEAREST=1.31,FURTHEST=17.;
float4 lampClip(float3 p) {
    float3 q=yard(p)-BETWEEN;
    float w=q.y;
    return float4(q.x/1.75,(q.z+.40*w)/.66,(w/NEAREST-1.)/(1./NEAREST-1./FURTHEST),w);
}
#else
float4 lightClip(float3 p) {
    float3 right=normalize(cross(float3(0,0,1),sun()));
    float3 up=cross(sun(),right);
    float3 q=p-float3(-3.7,3.0,1);
    return float4(dot(q,right)/SUNMAP.x,dot(q,up)/SUNMAP.y,.50-dot(q,sun())/55.,1);
}
#endif
// Where the lake begins. The same line as in Tools/Opening/shore.py.
float shore(float x) {
#ifdef TARN
    // The gap between the second and the third shed, and the slip inside the third.
    float gap=smoothstep(2.3,2.5,x)*smoothstep(4.1,3.9,x),slip=smoothstep(3.9,4.1,x)*smoothstep(8.5,8.3,x);
    return .05*sin(x*.41+2.4)+.04*sin(x*.97)-3.4*gap-2.4*slip-34.*smoothstep(31.,64.,abs(x));
#endif
    float w=(x+29.)/14.,e=(x-27.)/10.5;
    return 1.18+.13*sin(x*.41+2.4)+.06*sin(x*.97)+4.4*exp(-w*w)+5.*exp(-e*e)-34.*smoothstep(31.,64.,abs(x));
}
// A tighter map that travels with Elin. Millimetres per texel instead of centimetres.
float4 portraitClip(float3 p,constant Shot& s) {
    float3 right=normalize(cross(float3(0,0,1),sun()));
    float3 up=cross(sun(),right);
    float3 q=p-s.focus.xyz;
    return float4(dot(q,right)/s.focus.w,dot(q,up)/s.focus.w,.50-dot(q,sun())/9.,1);
}
#ifdef TARN
// How far a place lies inside the shed that stands in the lake, between its walls and below its roof: 0 or 1,
// and between them at its two open ends. Its walls are thicker than the step that takes a surface off them.
float roofed(float3 p) {
    float in=step(4.02,p.x)*step(p.x,8.38)*step(p.z,2.90+1.40*(1.-abs(p.x-6.2)/2.2)-.02);
    return in*smoothstep(-7.70,-7.35,p.y)*smoothstep(1.90,1.55,p.y);
}
#endif
#ifdef HUT
// The same for the room of the kiosk, with its hatch towards the yard and its door in the south wall.
float roofed(float3 p) {
    float3 q=yard(p);
    return step(q.z,2.62)*step(-3.37,q.y)*smoothstep(.12,-.14,q.y)*smoothstep(2.24,2.02,abs(q.x));
}
#endif
#ifdef WHITE
float roofed(float3 p,float3 n) {return roofed(p+n*.12);}
#endif
float dither(float2 pixel) {return fract(52.9829189*fract(dot(floor(pixel),float2(.06711056,.00583715))));}
float grain(float2 pixel) {return hash(floor(pixel)*1.37+4.1);}
float2 spiral(int i,float count,float turn) {
    float a=i*2.39996323+turn*6.2831853;
    return float2(cos(a),sin(a))*sqrt((i+.5)/count);
}
#ifdef DUSK
// Pixels are worked out four at a time. Each of the four looks in other directions, and all of them get the
// mean, so that a few samples do for a shade without grain. Only where all four come past.
float even(float v,float2 pixel) {
#ifdef QUADS
    // Past the edge of a shape some of the four are not worked out. Differences between them would then hold
    // anything at all, which glinted along the edge of the table. Only those that take part count here.
    return quad_sum(v)/quad_sum(1.);
#else
    float2 side=1.-2.*fmod(floor(pixel),2.);
    v+=.5*side.x*dfdx(v);
    return v+.5*side.y*dfdy(v);
#endif
}
// What each of the four texels that gather() gives has to say about a place between them. It rounds the place
// to 1/256 of a texel before it picks them, so half of that goes on top, or the two disagree along the edges.
float4 shares(float2 at) {
    float2 f=fract(at-.5+1./512.);
    return float4((1.-f.x)*f.y,f.x*f.y,f.x*(1.-f.y),(1.-f.x)*(1.-f.y));
}
// How much of the sky a place still sees. Dark where something touches it, and gone an arm's length on.
// The lake asks for each pixel alone, since its waves break up any grain.
// HIGH is how far up something may be and still take light away, in depths of the map. Each is 55 m.
#ifdef WHITE
constant float HIGH=.0255;
#else
constant float HIGH=.085;
#endif
float shadow(depth2d<float> depth,depth2d<float> portrait,float3 p,float3 n,float2 pixel,constant Shot& s,bool alone=false) {
    // The waves break up what the lake shows of this.
    if(s.take.w<1.5)return 1.;
    #define EVEN(v) (alone?(v):even(v,pixel))
#ifdef WHITE
    // Under the roof of the shed no light falls from above at all. skylight() knows what comes in at its ends.
    float covered=roofed(p,n);
    if(EVEN(covered<1.?1.:0.)<.1)return 0.;
#else
    const float covered=0.;
#endif
#ifdef WHITE
    // An upright board is read further out, or it shades itself halfway down.
    float3 coords=lightClip(p+n*mix(.02,.12,smoothstep(.75,.35,n.z)),s).xyz;
#else
    float3 coords=lightClip(p+n*.02,s).xyz;
#endif
    float k=smoothstep(.88,1.,max(abs(coords.x),abs(coords.y)));
    if(EVEN(k<1.?1.:0.)<.1)return 1.-covered;
    int own=int(fmod(pixel.x,2.))+2*int(fmod(pixel.y,2.));
    float turn=alone?dither(pixel):0.;
    // The map fills a tenth of its sheet. That is fine enough here, and quicker to read.
    float2 uv=coords.xy*float2(.15625,-.15625)+.15625;
    float found=0,sum=0;
    for(int i=0;i<2;i++) {
        // Four neighbours in the map at once, so that its squares do not show on a smooth wall.
        float2 at=uv+spiral(i*4+own,8,turn)*(.42*.15625/OVERHEAD);
        float4 d=coords.z-depth.gather(nearest,at);
        // Branches and wires high above take nothing away.
        float4 w=smoothstep(.0006,.0017,d)*step(d,HIGH)*shares(at*2048.);
        found+=dot(w,1.);sum+=dot(w,d);
    }
    found=EVEN(found);sum=EVEN(sum);
    if(found<.02)return 1.-covered;
    float reach=sum/found*55.;
    float radius=clamp(reach*.42,.035,.55)*.15625/OVERHEAD;
    float a=0;
#ifdef WHITE
    // A white sky comes in from every side, so only what is close above counts. Wherever a branch is the
    // first thing the map met, nothing is.
    for(int i=0;i<6;i++) {
        float2 at=uv+spiral(i*4+own,24,turn)*radius;
        float4 d=coords.z-.0011-radius*.32-depth.gather(nearest,at);
        a+=1.-dot(step(0.,d)*step(d,HIGH),shares(at*2048.));
    }
#else
    for(int i=0;i<6;i++)a+=depth.sample_compare(pcf,uv+spiral(i*4+own,24,turn)*radius,coords.z-.0011-radius*.32);
#endif
    a=EVEN(a);
    #undef EVEN
    // The higher the cover, the more light finds its way in under it.
#ifdef WHITE
    float open=.16+.84*smoothstep(.12,1.3,reach);
#else
    float open=.10+.62*smoothstep(.25,3.2,reach);
#endif
    return mix(1.,mix(open,1.,a/6.),(1.-k)*saturate(found*7.))*(1.-covered);
}
// Whether anybody stands between a place and the lamps in the kiosk.
float shaded(depth2d<float> lamps,float3 p,float2 pixel,constant Shot& s) {
    if(s.hour.y<.5||s.take.w<1.5)return 1.;
    float4 c=lampClip(p);
    float3 q=c.xyz/c.w;
    float lit=c.w<1.5||max(abs(q.x),abs(q.y))>.99||q.z>1.?0.:1.;
    if(even(lit,pixel)<.1)return 1.;
    int own=int(fmod(pixel.x,2.))+2*int(fmod(pixel.y,2.));
    float2 uv=q.xy*float2(.5,-.5)+.5;
    const float span=1./NEAREST-1./FURTHEST;
    float found=0,sum=0;
    for(int i=0;i<2;i++) {
        float2 at=uv+spiral(i*4+own,8,0.)*.045;
        float4 away=1./(1./NEAREST-lamps.gather(nearest,at)*span);
        float4 w=smoothstep(c.w-.03,c.w-.08,away)*shares(at*1024.)*lit;
        found+=dot(w,1.);sum+=dot(w,away);
    }
    found=even(found,pixel);sum=even(sum,pixel);
    if(found<.02)return 1.;
    float before=sum/found;
    // Two lamps and a lit room behind them make a wide source.
    float radius=clamp((c.w-before)/before*.34/(2.*1.75),.002,.07);
    float bias=.03/(c.w*c.w*span);
    float a=0;
    for(int i=0;i<8;i++)a+=lamps.sample_compare(pcf,uv+spiral(i*4+own,32,0.)*radius,q.z-bias);
    return mix(1.,even(a,pixel)/8.,lit*saturate(found*7.));
}
#else
// The world casts a soft-edged shadow. Hers sharpens towards whatever it touches.
float shadow(depth2d<float> depth,depth2d<float> portrait,float3 p,float3 n,float2 pixel,constant Shot& s) {
    float turn=dither(pixel)+.13*grain(pixel);
    float3 coords=lightClip(p+n*.014).xyz;
    float2 uv=coords.xy*float2(.5,-.5)+.5;
    float k=smoothstep(.94,1.,max(abs(coords.x),abs(coords.y)));
    // Mean of a rotated disc. The turn differs per pixel, so banding becomes fine grain.
    float a=0;
    for(int i=0;i<6;i++) a+=depth.sample_compare(pcf,uv+spiral(i,6,turn)*.0096/SUNMAP,coords.z-.00030);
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
#endif
float4 project(float3 p,constant Shot& s) {
#ifdef DUSK
    if(s.take.w<.5) return lightClip(p,s);
    if(s.take.w>2.5) return lampClip(p);
#else
    if(s.take.w<.5) return lightClip(p);
    if(s.take.w>2.5) return portraitClip(p,s);
#endif
    if(s.take.w<1.5)p.z=-p.z;
    float3 c=(p-s.eye.xyz)*basis(s);
    return float4(c.xy/(s.lens.y*float2(s.lens.z,1)),c.z-.043,c.z);
}
// under is how much of the gloom reaches a place: all of it below the trees, little in the open.
float3 grade(float3 rgb,float2 xy,constant Shot& s,float under=1.) {
    if(s.take.w<1.5)return rgb;
#ifdef WHITE
    // White light, without contrast. Green is quieter in it than in the sun.
    rgb=mix(float3(dot(rgb,float3(.24,.65,.11))),rgb,.88);
    return max(rgb*float3(.990,1.,1.004)+float3(.008,.010,.011),0.);
#endif
#ifdef DUSK
    // Colours sink towards blue as the light goes. Later, under the trees, hardly any are left.
    float seen=dot(rgb,float3(.24,.65,.11)),gloom=s.hour.x*under;
    rgb=mix(float3(seen),rgb,mix(.90,.46,gloom));
    rgb*=mix(float3(1.),float3(.53,.60,.73)*(.80+.45*seen),gloom);
    rgb=rgb*float3(.975,1.,1.03)+mix(float3(.012,.018,.032),float3(.010,.016,.030),gloom);
    return max(rgb*(1.-.20*smoothstep(.27,.79,length(xy-.5))),0.);
#endif
    float d=length(xy-.5);
    float vignette=1.-.24*smoothstep(.27,.79,d);
    float grain=hash(floor(xy*s.dimensions.xy)+floor(s.lens.w*24))-.5;
    float lum=dot(rgb,float3(.24,.65,.11));
    rgb=mix(float3(lum),rgb,.86);
    if(s.hour.z>.5)rgb=rgb*float3(1.01,1.068,1.126)+float3(.022,.031,.042);
    else rgb=rgb*float3(1.035,1.,.959)+float3(.016,.023,.036);
    if(s.take.y>.5) {
        rgb=mix(rgb,float3(lum),.23)*float3(1.,.95,.847)+float3(.089,.043,.045);
        rgb+=.055*grain;
        vignette*=1.-.28*smoothstep(.28,.78,d);
    }
    // Highlights stay above one here. The lens pass rolls them off.
    return max(rgb*vignette+.013*grain,0.);
}
#ifdef DUSK
// The beach, the yard and the lake lie open to the sky. The woods begin behind them.
float wooded(float y) {return smoothstep(-5.,-14.,y);}
#endif
// Distance along the lens travels in alpha for focus and contact shading.
float4 record(float3 rgb,float4 clip,constant Shot& s) {
    float2 xy=clip.xy/s.dimensions.xy;
#ifdef DUSK
    float3 ray=float3((xy*2.-1.)*float2(s.lens.z,-1.)*s.lens.y,1.);
    float under=wooded(s.eye.y+(basis(s)*ray).y/clip.w);
    return float4(grade(rgb,xy,s,under),s.take.w<1.5?1.:1./clip.w);
#endif
    return float4(grade(rgb,xy,s),s.take.w<1.5?1.:1./clip.w);
}
#ifdef DUSK
// How far a ray points towards the place where the sun went down, and the clear sky there.
float westward(float3 ray) {
    float w=.5+.5*dot(ray.xy,WEST.xy)/max(.001,length(ray.xy));
    return w*w*w;
}
float3 heavens(float up,float glow) {
    float3 c=mix(float3(.360,.475,.665),float3(.755,.830,.915),exp(-up*1.7));
    return mix(c,mix(float3(.830,.810,.840),float3(1.240,.985,.730),glow),exp(-up*mix(4.6,2.6,glow)));
}
#endif
// The far shore and the sky, all the way round and up to straight overhead. The numbers are those
// at the top of panorama.py.
// Alpha says at dusk how much of it is open sky.
float4 surroundings(texture2d<float> env,float3 ray,float blur) {
    float2 uv=float2(.5+.5*atan2(ray.x,ray.y)/M_PI_F,(1308.-832.6*asin(min(abs(ray.z),1.)))/1368.);
    float3 c=env.sample(horizon,uv,level(blur)).rgb;
#ifdef WHITE
    // This shore was painted in its own light. What stands in the water is a little darker than itself.
    return float4(ray.z<0.?c*float3(.90,.92,.92):c,1.);
#endif
#ifdef DUSK
    // The painting gives the trees and the shapes of the clouds. Leaves hold almost no blue, which
    // tells them from the sky, and the sky's own colours are new.
    float up=(1308.-1368.*uv.y)/832.6;
    float open=smoothstep(.36-.035*blur,.56+.045*blur,c.b);
    float glow=westward(ray);
    float3 heaven=heavens(up,glow);
    // Clouds have lost the sun. Those towards the west still have a little rose underneath.
    float cloud=smoothstep(.04,.36,c.r/max(.01,c.b)-(up<.3?1.02:.62+.40/(1.+3.3*(up-.3)*(1.+up))))*open;
    float3 grey=mix(float3(.600,.625,.730),float3(1.140,.820,.720),.16+.70*glow/(1.+1.6*up))*(.62+.50*dot(c,float3(.3,.5,.2)));
    heaven=mix(heaven,grey,cloud*.72);
    float shape=dot(c,float3(.35,.45,.20));
    float3 trees=mix(float3(shape),c,.40)*float3(.42,.52,.58)+float3(.030,.044,.064);
    c=mix(trees,heaven,open);
    if(ray.z<0.)c*=float3(.60,.67,.70);
    return float4(mix(c,mix(float3(.440,.480,.570),float3(.70,.60,.55),glow),.16*saturate(1.-3.5*up)),open);
#endif
    // Just below the horizon the far shore stands on its own reflection.
    if(ray.z<0.)c*=float3(.60,.67,.70);
    return float4(mix(c,float3(.53,.655,.718),.14*exp(-4.3*abs(ray.z))),0.);
}
float3 landscape(texture2d<float> env,float3 ray,float blur=0.) {return surroundings(env,ray,blur).rgb;}
float3 tilt(float3 p,float a,float turn) {
    float2 side=float2(-sin(turn),cos(turn));
    float v=dot(p.xy,side);
    float2 yz=rot(float2(v,p.z),a);
    return float3(p.xy+side*(yz.x-v),yz.y);
}
vertex Built beach(uint id [[vertex_id]],device const BeachVertex* data [[buffer(0)]],constant Shot& s [[buffer(1)]]
#ifdef WHITE
                   ,constant float4x4& move [[buffer(8)]]
#endif
                   ) {
    BeachVertex v=data[id];
    float3 p=v.p.xyz,n=v.n.xyz;
    int m=int(v.p.w+.5);
#ifdef WHITE
    // Doors, a cart and a boat. For everything else this changes nothing.
    p=(move*float4(p,1.)).xyz;n=(move*float4(n,0.)).xyz;
#ifdef HUT
    if(v.c.a>.5) {
        p=s.hinge.xyz+tilt(p-s.hinge.xyz,s.hinge.w,s.take.z);
        n=tilt(n,s.hinge.w,s.take.z);
    }
    // A little air off the lake.
    if(m==8)p.z+=.012*sin(s.lens.w*1.6+p.x+p.y*.42);
    if(m==16)p.xy+=v.n.w*v.n.w*.007*sin(1.6*s.lens.w+p.x*2.3+p.y*1.7)*float2(1.,.4);
    if(m==10)p.x+=.018*sin(1.3*s.lens.w+p.z*.7+p.y);
#else
    // There is no wind.
    if(m==10)p.x+=.004*sin(.8*s.lens.w+p.z*.7+p.y);
#endif
    half3 tint=half3(v.c.rgb);
    float mark=v.n.w;
#ifdef HUT
    // The fishing line keeps the way it runs where others have their colour, and how far its lid is tilted.
    if(m==19) {
        tint=half3(.5+.5*(move*float4(v.c.rgb*2.-1.,0.)).xyz);
        mark=acos(clamp(move[2].z,-1.,1.));
    }
#endif
    return {project(p,s),p,half3(n),tint,float2(v.p.w,mark),v.p.xyz,half3(v.n.xyz),s.take.w<.5?1.:p.z};
#else
    if(v.c.a>.5){
        p=s.hinge.xyz+tilt(p-s.hinge.xyz,s.hinge.w,s.take.z);
        n=tilt(n,s.hinge.w,s.take.z);
    }
    if(m==17) {
        float a=saturate((-p.x-.975)*1.6),t=s.lens.w;
        p.y+=a*(.042*sin(1.94*t+p.x*9.)+.024*sin(2.23*t+p.y*30.));
        p.z+=a*.013*sin(t*3.1+p.y*15.+p.x*7.);
    }
    if(m==8)p.z+=.021*sin(s.lens.w*2.+p.x+p.y*.42);
    if(m==16)p.xy+=v.n.w*v.n.w*(.012*sin(1.9*s.lens.w+p.x*2.3+p.y*1.7)+.006*sin(5.3*s.lens.w+p.x*9.))*float2(1.,.4);
    if(m==10)p.x+=.048*sin(1.71*s.lens.w+p.z*.7+p.y);
    // What lies on the ground today shades it, but not in the childhood picture.
    float mark=v.n.w;
    if(m==5&&s.take.y<.5)mark*=1.-v.c.a/.45;
    return {project(p,s),p,half3(n),half3(v.c.rgb),float2(v.p.w,mark),s.take.w<.5||(m==17&&s.take.w>1.5)?1.:p.z};
#endif
}

#ifdef DUSK
#ifdef TARN
// What comes in at an open end of the shed: how much of what a surface sees it is. The middle of the opening
// stands for all of it, drawn towards whoever is close to it.
float opening(float3 n,float3 p,float3 low,float3 high,float out) {
    float3 to=mix(.5*(low+high),clamp(p,low,high),.45)-p;
    float r2=dot(to,to)+.05;
    float2 size=(high-low).xz;
    float3 d=to/sqrt(r2);
    float area=size.x*size.y*(.35+.65*saturate(d.y*out));
    return area/(M_PI_F*r2+area)*saturate((dot(n,d)+.18)/1.18);
}
#endif
#ifdef HUT
// The same for an opening in the walls of the kiosk, in its own axes. out points through it to the open.
float opening(float3 n,float3 p,float3 low,float3 high,float3 out,float area) {
    float3 to=mix(.5*(low+high),clamp(p,low,high),.45)-p;
    float r2=dot(to,to)+.05;
    float3 d=to/sqrt(r2);
    area*=.35+.65*saturate(dot(d,out));
    return area/(M_PI_F*r2+area)*saturate((dot(n,d)+.18)/1.18);
}
#endif
// What reaches a surface from the sky, by the way it faces.
float3 skylight(float3 n,float3 p) {
#ifdef TARN
    // The whole sky is white. The woods stand close on three sides, and only the lake lies open.
    float in=roofed(p,n),deep=smoothstep(-8.,-17.,p.y);
    float3 l=0.;
    if(in<1.) {
        float3 up=float3(.960,.985,1.005)*mix(1.,.82,deep);
        float3 side=mix(float3(.385,.402,.378),float3(.600,.628,.645),smoothstep(-.8,.9,n.y))*mix(1.,.80,deep);
        float3 below=mix(float3(.215,.206,.172),float3(.350,.370,.376),smoothstep(-1.5,1.,p.y));
        l=n.z>0.?mix(side,up,n.z):mix(side,below,-n.z);
    }
    if(in>0.) {
        // Nobody sees the inside before the big doors stand open.
        float lake=opening(n,p,float3(4.35,1.8,.02),float3(7.95,1.8,2.75),1.);
        float road=opening(n,p,float3(4.80,-7.6,.5),float3(7.60,-7.6,2.85),-1.);
        float3 room=float3(1.03,1.065,1.08)*lake+float3(.80,.825,.785)*road;
        // Old boards hand on some of what falls on them, most near the ends.
        room+=float3(.092,.087,.077)*(.30+exp(-.45*abs(1.8-p.y))+exp(-.45*abs(p.y+7.6)))*(.75+.25*n.z);
        l=mix(l,room,in);
    }
    return l;
#endif
#ifdef HUT
    // The lake and the sand lie open to the white sky. Behind the kiosk stand the woods.
    float in=roofed(p,n),deep=smoothstep(-8.,-17.,p.y);
    float3 l=0.;
    if(in<1.) {
        float3 up=float3(1.120,1.145,1.160)*mix(1.,.86,deep);
        float3 side=mix(float3(.470,.485,.450),float3(.745,.775,.790),smoothstep(-.8,.9,n.y))*mix(1.,.84,deep);
        float3 below=mix(float3(.235,.226,.190),float3(.375,.360,.320),smoothstep(-6.,-1.,p.y));
        below=mix(below,float3(.350,.375,.385),smoothstep(0.,2.,p.y));
        l=n.z>0.?mix(side,up,n.z):mix(side,below,-n.z);
    }
    if(in>0.) {
        float3 q=yard(p),m=float3(n.x*.20791-n.y*.97815,n.x*.97815+n.y*.20791,n.z);
        float hatch=opening(m,q,float3(-1.27,0.,1.04),float3(1.27,0.,2.36),float3(0.,1.,0.),3.35);
        float pane=opening(m,q,float3(-2.12,-2.24,1.08),float3(-2.12,-1.40,1.90),float3(-1.,0.,0.),.69);
        float door=opening(m,q,float3(2.12,-2.30,.22),float3(2.12,-1.46,2.10),float3(1.,0.,0.),1.58);
        float3 room=float3(1.42,1.455,1.47)*hatch+float3(1.45,1.49,1.51)*pane+float3(1.20,1.225,1.17)*door;
        // Pale boards hand on a good part of what falls on them, most near the openings.
        room+=float3(.262,.254,.232)*(.46+.50*exp(-1.0*max(0.,-q.y))+.34*exp(-1.0*max(0.,2.1-q.x)))*(.84+.16*m.z);
        l=mix(l,room,in);
    }
    return l;
#endif
    // The woods stand close behind the beach and shut out the south.
    float inland=smoothstep(-7.,-15.,p.y);
    float3 up=float3(.440,.522,.660)*mix(1.,.80,inland);
    float3 side=mix(float3(.105,.132,.146),float3(.319,.376,.470),smoothstep(-.8,.9,n.y))*mix(1.,.62,inland);
    side+=float3(.225,.140,.080)*pow(saturate(.5+.5*dot(n,WEST)),2.)*mix(1.,.45,inland);
    float3 below=mix(float3(.105,.102,.096),float3(.095,.122,.150),smoothstep(-.5,1.5,p.y-1.2));
    return n.z>0.?mix(side,up,n.z):mix(side,below,-n.z);
}
// The lamps in the kiosk, as far as they shine out through the open hatch, and the lit room itself.
// round is how far the light creeps round an edge: further on skin and cloth than on stone.
float3 hatchlight(float3 n,float3 p,float cast,float round=.12) {
#ifdef WHITE
    // They are not lit by day.
    return 0.;
#endif
    float3 q=yard(p);
    if(q.y<.02||q.y>11.||abs(q.x)>2.+2.2*q.y)return 0.;
    float3 m=float3(n.x*.20791-n.y*.97815,n.x*.97815+n.y*.20791,n.z);
    float sum=0.;
    for(int k=0;k<2;k++) {
        float3 d=LAMPS[k]-q;float r2=dot(d,d),r=sqrt(r2);d/=r;
        // Where the ray passes the opening, and the edge of the counter before it.
        float3 at=q+d*((q.y-.03)/max(.01,-d.y));
        float soft=.05+.02*q.y;
        float through=smoothstep(-soft,soft,1.27-abs(at.x))*smoothstep(-soft,soft,2.36-at.z)*smoothstep(-soft,soft,at.z-1.04);
        if(q.y>.5)through*=smoothstep(-soft,soft,q.z+d.z*((q.y-.5)/max(.01,-d.y))-1.045);
        // The shades above the lamps keep the light below them.
        sum+=through*smoothstep(-.02,.16,d.z)*saturate((dot(m,d)+round)/(1.+round))/(r2+2.);
    }
    float3 d=float3(clamp(q.x,-1.,1.)*.6,-.05,1.72)-q;float r2=dot(d,d);d/=sqrt(r2);
    float room=saturate(-d.y*1.1)*saturate((dot(m,d)+.30)/1.30)/(r2+.9);
    sum=sum*26.*cast+room*6.*mix(cast,1.,.45);
    return LAMPLIGHT*sum/(1.+.20*sum)*smoothstep(11.,7.,q.y);
}
// The lamp that somebody points at the lake.
float3 torchlight(float3 n,float3 p,constant Shot& s) {
#ifdef WHITE
    return 0.;
#endif
    if(s.torch.w<=0.)return 0.;
    float3 d=s.torch.xyz-p;float r2=dot(d,d);d/=sqrt(r2);
    float aim=dot(-d,normalize(s.beam.xyz-s.torch.xyz));
    float spot=smoothstep(.955,.992,aim)+.10*smoothstep(.70,.96,aim);
    return float3(.80,.93,1.)*spot*s.torch.w*saturate((dot(n,d)+.1)/1.1)/(r2+.25);
}
float3 shade(float3 c,float3 n,float3 view,float occlusion,float cast,float gloss,float3 p,float lamps,constant Shot& s) {
#ifdef WHITE
    // In the shed the light from its ends is all there is, and nothing above takes any more away.
    float in=roofed(p,n);
    cast=mix(cast*mix(.55,1.,cast),1.,in);
    float3 l=c*c*skylight(n,p)*cast*occlusion;
    l+=pow(saturate(dot(n,normalize(view+sun()))),24.)*gloss*cast*(1.-in)*float3(.34,.35,.36);
#else
    float3 l=c*c*(skylight(n,p)*mix(.55,1.,cast)*cast*occlusion+hatchlight(n,p,lamps)*(.4+.6*occlusion)+torchlight(n,p,s));
    float3 h=normalize(view+sun());
    l+=pow(saturate(dot(n,h)),24.)*gloss*cast*float3(.12,.15,.20);
#endif
    return sqrt(max(l,float3(.0006))/(1.+.21*l));
}
#endif
float3 shade(float3 c,float3 n, float3 view,float occlusion,float cast,float gloss) {
    float light=saturate(dot(n,sun()));
    float3 sky=mix(float3(.169,.146,.119),float3(.243,.309,.397),.5+.5*n.z);
    float3 key=float3(1.50,1.115,.735)*light*cast;
    float3 h=normalize(view+sun());
    float spec=pow(saturate(dot(n,h)),63.)*gloss*cast;
    float3 l=c*c*(key+sky)*occlusion+spec*float3(1.,.808,.495);
    return sqrt(max(l,float3(.001))/(1.+.21*l));
}
// The lamp on the ambulance, thrown on whatever stands around it.
float3 flash(float3 p,float3 n,constant Stir& q) {
    float3 d=q.beacon.xyz-p;float r=length(d);
    return float3(.045,.20,1.)*q.beacon.w*(.25+.75*saturate(dot(n,d/r)))*exp(-r*.055)/(1.+r*.16);
}
#ifdef DUSK
// The stones in gravel. Each has a place, a size and a grey of its own. Gives how the nearest of them
// leans, how much of it is there and its grey. wide is how many places are searched each way. With
// two of them the rows would show, unless larger stones lie on top.
float4 pebbles(float2 p,int wide) {
    float2 b=floor(p-.5*(3-wide));
    float4 best=float4(0.,0.,0.,.5);
    float top=0.;
    for(int y=2-wide;y<2;y++)for(int x=2-wide;x<2;x++) {
        float2 c=b+float2(x,y);
        float3 v=fract(c.xyx*float3(.1031,.1030,.0973));
        v+=dot(v,v.yxz+33.33);v=fract((v.xxy+v.yzz)*v.zyx);
        float2 d=p-c-.5-(wide>2?.70:.36)*(v.xy-.5);
        // Longer one way than the other.
        d=float2(d.x+d.y*(v.z-.5),d.y*(.8+.5*v.x));
        float r=.26+.36*v.z*v.z,h=1.-dot(d,d)/(r*r);
        if(h*r>top){top=h*r;best=float4(d/r,h,fract(v.x*7.+v.y*3.));}
    }
    return best;
}
#endif
// Trodden sand: broad dimples with smaller ones inside.
float trodden(float2 p) {return noise(p*3.3)*.034+noise(p*8.1+17.)*.016;}
float3 develop(float3 l);
#ifdef DUSK
// Inside the kiosk the colours carry the light of the fridge and of the evening outside, see light() in
// kiosk.py. Now the two lamps are on as well.
float3 lamplit(int m,float3 c,float3 n,float3 q,float3 label) {
    for(int k=0;k<2;k++) {
        float3 d=q-LAMPS[k]-float3(0,0,.0);
        // The globe and the white underside of its shade.
        if(length(d.xy)<.115&&d.z<.03&&d.z>-.08)return float3(4.2,3.1,1.9);
    }
    float3 e=float3(0.);
    for(int k=0;k<2;k++) {
        float3 d=LAMPS[k]-q;float r2=dot(d,d);d/=sqrt(r2);
        e+=saturate((dot(n,d)+.10)/1.10)*(.10+.90*smoothstep(-.10,.10,d.z))/(r2+.35);
    }
    float3 warm=LAMPLIGHT*(e*3.2+.62+.16*n.z);
    // The colour of the thing itself, without its old light.
    float3 own=m==12?label:c/max(.05,max(c.r,max(c.g,c.b)))*mix(.35,.86,smoothstep(.03,.40,max(c.r,max(c.g,c.b))));
    return own*own*warm+c*c*(m==12?label*label:float3(1.))*.5;
}
#endif
#ifdef HUT
// Where the light comes from that the fishing line on the lid throws back.
constant float3 GLINT=float3(.203,.457,.866);
#endif
fragment float4 timber(Scene i [[stage_in]],constant Shot& s [[buffer(1)]],
                       texture2d<float> env [[texture(0)]],texture2d<float> surfaces [[texture(6)]],
                       depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]],
                       texture2d<float> signs [[texture(16)]],texture2d<float> display [[texture(18)]],
                       constant Stir& q [[buffer(6)]]) {
    float3 p=i.pos;
    int m=int(i.mark.x+.5);
    float3 n=normalize(float3(i.n)),c=float3(i.tint),view=normalize(s.eye.xyz-p);
    float occ=1.,gloss=.038,variation=i.mark.y;
#ifdef WHITE
    const float3 own=i.own,facing=float3(i.facing);
#else
    const float3 own=p,facing=n;
#endif
    float dist=length(s.eye.xyz-p);
    if(m==17) {
        float glint=.5+.5*sin(p.x*39.+p.y*19.+s.lens.w*4.);
        float3 wet=c*(.74+.28*n.z+.46*glint);
        return record(mix(wet,float3(.055,.185,.193),.25),i.clip,s);
    }
    float2 st=float2((i.mark.x-m)/.8+.5,variation);
#ifdef HUT
    if(m==18) {
        // A phone that lies there with its screen lit. The page is kept on its side, as for the one in her hand.
        constexpr sampler page(filter::linear,mip_filter::linear,address::clamp_to_edge);
        float3 colour=display.sample(page,float2(st.y,1.-st.x),bias(-.5)).rgb;
        float3 sky=develop(skylight(normalize(reflect(-view,n)+float3(0.,0.,.2)),p));
        return record(mix(colour*.90,sky,.06+.62*pow(1.-saturate(dot(view,n)),4.)),i.clip,s);
    }
    if(m==19) {
        // Clear nylon. Only when the lid throws back the sky does it show as a thread of light, brightest where
        // it stands across the light and the eye. Otherwise one sees what lies behind it.
        float tilt=i.mark.y;
        if(tilt<.30||tilt>.84)discard_fragment();
        float3 along=normalize(c*2.-1.),half_=normalize(view+GLINT);
        float lies=dot(along,half_);
        float glow=smoothstep(.30,.44,tilt)*(1.-smoothstep(.66,.84,tilt))*(.34+.66*exp(-lies*lies*26.))*(.72+.28*saturate(n.z*1.4));
        return record(mix(float3(.46,.45,.43),float3(1.34,1.37,1.40),glow),i.clip,s);
    }
#endif
    if(m==12||m==14) {
        // Inside the kiosk the light is already part of the colour.
        if(m==12)c*=signs.sample(tex,st).rgb;
        // The blue lamps on the ambulance turn. Everything else that glows here is steady.
        if(m==14&&c.b>1.)c*=.45+.75*min(1.6,q.beacon.w);
#if defined(DUSK)&&!defined(WHITE)
        float3 at=yard(p);
        if(max(abs(at.x)-2.3,abs(at.y+1.7)-1.9)<0.) {
            float3 lit=lamplit(m,c,float3(n.x*.20791-n.y*.97815,n.x*.97815+n.y*.20791,n.z),at,m==12?signs.sample(tex,st).rgb:float3(1.));
            return record(develop(lit),i.clip,s);
        }
#endif
        float3 l=c*c*1.35;
        float3 rgb=mix(sqrt(l/(1.+.21*l)),HAZE,.22*smoothstep(8.,44.,dist));
        return record(rgb,i.clip,s);
    }
    float cast=shadow(depth,portrait,p,n,i.clip.xy,s);
    if(m==1 || m==2 || m==3) {
        // Upright boards run their grain along the wall they stand in, whichever way it faces.
        // Straight along x or y, since turning with the surface would squeeze the grain round a post.
        float2 wall=abs(facing.z)>=.9?float2(.71,.71):(abs(facing.x)>abs(facing.y)?float2(0.,1.):float2(1.,0.));
        float2 q=m==1?own.xy:(m==2?own.yx:float2(own.z,dot(own.xy,wall)));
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
                c=float3(i.tint)*(.50+.15*smoothstep(-.6,.8,sin(rings))+.12*noise(p.xy*140.+p.z*90.)-.24*crack);
                c*=mix(.45,1.,smoothstep(.0,.07,edge))*mix(.72,1.,smoothstep(.35,.43,p.z));
            }
            c*=.92+.137*noise(p.xy*1.04);
            n.xy+=float2(.04,-.137)*(fiber-.5);
            n=normalize(n);
            gloss=.14;
        }
        if(m==3) {
            // Rain has washed the paint thin in streaks.
            float streak=noise(float2(q.x*.9+3.,q.y*31.))*noise(float2(q.x*2.7,q.y*9.));
            c=mix(c,c*float3(1.22,1.35,1.42)+.02,.55*smoothstep(.28,.62,streak));
        }
    } else if(m==4) {
        float3 r=reflect(-view,n);
        float3 metal=landscape(env,float3(r.xy,abs(r.z)),1.65);
        if(r.z<0)metal*=float3(.42,.52,.57);
        c=mix(c,metal,.68)+.17*pow(1.-saturate(dot(n,view)),2.);
        gloss=1.6;
    } else if(m==11) {
        c*=signs.sample(tex,st).rgb;
        gloss=.05;
#if defined(DUSK)&&!defined(WHITE)
        // The window on the lake side has a curtain, and the lamps are on behind it.
        float3 at=yard(p);
        if(abs(at.x+2.16)<.06&&abs(at.y+1.82)<.45&&abs(at.z-1.49)<.45)
            return record(develop(c*c*(skylight(n,p)+LAMPLIGHT*2.2*(1.1-.5*abs(at.z-1.6)))),i.clip,s);
#endif
    } else if(m==13) {
        float3 wood=surfaces.sample(tex,st).rgb;
        c*=wood*1.12*(.90+.2*noise(own.xy*3.1+own.z*2.));
        gloss=.05;
#ifdef HUT
        // Leaning over the counter one sees its fibres and pores.
        float close=smoothstep(1.2,.55,dist)*smoothstep(.6,.9,abs(n.z));
        if(close>0.) {
            float2 g=yard(p).xy;
            g.y+=.0016*noise(g*float2(11.,70.));
            float fibre=.6*noise(g*float2(24.,760.))+.4*noise(g*float2(51.,1430.)+5.);
            float pore=smoothstep(.68,.84,noise(g*float2(70.,1150.)+3.));
            c*=1.+close*(.72*(fibre-.5)-.34*pore);
        }
#endif
    } else if(m==15) {
        // Granite: speckled, lichen on top, a damp foot at the edge of the lake.
        float2 q=p.xy+p.z*float2(.7,1.3);
        float speck=noise(q*61.),grit=noise(q*23.+4.);
        float grain=smoothstep(.74,.90,speck);
#ifdef HUT
        // From where somebody sits on it one sees its crystals: black mica, pale feldspar and glassy quartz.
        float close=smoothstep(1.9,.9,dist);
        if(close>0.) {
            float2 a=float2x2(.83,.56,-.56,.83)*q,b=float2x2(.36,.93,-.93,.36)*q;
            float mica=.6*noise(a*430.)+.4*noise(b*260.),spar=.5*noise(a*250.+7.)+.5*noise(b*410.+1.);
            grain=mix(grain,.25*grain+.80*smoothstep(.62,.74,mica)*smoothstep(.35,.62,noise(b*70.+3.)),close);
            c*=1.+close*(.38*(spar-.5)+.16*(noise(a*820.)-.5));
        }
#endif
        c*=1.30*(.70+.24*noise(p.xy*2.3+p.z*5.)+.22*grit+.20*speck);
        c=mix(c,float3(.27,.26,.25),.55*grain);
        float3 lean=float3(noise(q*11.)-.5,noise(q*11.+31.)-.5,noise(q*11.+67.)-.5);
        n=normalize(n+.42*lean+.22*(float3(speck,grit,.5)-.5));
        float lichen=smoothstep(.55,.78,noise(p.xy*1.9+p.z*3.+9.+variation))*smoothstep(.0,.6,n.z)*smoothstep(.25,.6,grit);
        c=mix(c,float3(.56,.57,.44)*(.72+.5*noise(p.xy*33.)),.60*lichen);
        c*=mix(float3(.50,.52,.53),float3(1.),smoothstep(.02,.15+.05*grit,p.z));
        occ*=.62+.38*smoothstep(-.7,.25,n.z);
        gloss=mix(.30,.02,smoothstep(.03,.14,p.z));
    } else if(m==16) {
#ifdef DUSK
        c=mix(c,float3(dot(c,float3(.35,.50,.15))),.30);
        float3 lit=skylight(normalize(float3(n.xy*.5,.8)),p)*(.30+.62*variation)*mix(.5,1.,cast)+(hatchlight(n,p,1.)*.6+torchlight(n,p,s));
        return record(mix(develop(c*c*lit),HAZE,.24*smoothstep(8.,44.,dist)),i.clip,s);
#endif
        // Blades of grass and reed let the low sun through.
        float3 l=c*c*(float3(1.50,1.115,.735)*cast*(.42+.58*abs(dot(n,sun())))+float3(.215,.255,.250)*(.45+.55*variation));
        l+=c*c*float3(1.2,1.15,.32)*cast*(.16+.95*pow(saturate(.5-.5*dot(view,sun())),2.))*variation;
        float3 rgb=mix(sqrt(l/(1.+.21*l)),HAZE,.30*smoothstep(8.,44.,dist));
        return record(rgb,i.clip,s);
    } else if(m==5) {
        // The colour holds how much of the ground is grass, gravel and forest floor.
        float3 share=saturate(c);
        float2x2 turned=float2x2(.80,.60,-.60,.80);
        float2 a=1.-abs(fract(p.xy*.31)*2.-1.),b=1.-abs(fract(turned*p.xy*.243+.37)*2.-1.);
        float patchy=smoothstep(.35,.65,noise(p.xy*.71+5.));
        float3 sand=mix(surfaces.sample(flat_,float2(.025,.485)+a*float2(.456,.493)).rgb,surfaces.sample(flat_,float2(.025,.485)+b*float2(.456,.493)).rgb,patchy);
        float3 turf=mix(surfaces.sample(flat_,float2(.524,.486)+a*float2(.453,.493)).rgb,surfaces.sample(flat_,float2(.524,.486)+b*float2(.453,.493)).rgb,patchy);
        float broad=noise(p.xy*.8),mid=noise(p.xy*6.),grit=noise(p.xy*122.);
        float tuft=noise(p.xy*4.7)*.6+noise(p.xy*13.)*.4;
        // Seen almost edge on, the tufts would draw out into long smears.
        tuft=mix(.5,tuft,mix(.35,1.,saturate(view.z*4.)));
        // Sand lies in the hollows of the turf and the turf's highest straws reach over it.
        float green=smoothstep(.30,.70,share.r+(turf.g-.42)*.55+(tuft-.5)*.42);
        float stone=smoothstep(.25,.75,share.g+(grit-.5)*.35+(mid-.5)*.4);
        float wood=smoothstep(.2,.8,share.b+(tuft-.5)*.5);
        float3 beach=float3(.793,.681,.484)*(.43+.965*sand)*(.70+.20*broad+.13*mid+.20*grit);
        // Most of the beach is one of the three. What does not show is not worked out.
        float3 lawn=turf,gravel=float3(.60,.555,.475);
        if(green>0.)lawn*=mix(float3(.92,1.02,.52),float3(1.18,1.10,.60),smoothstep(.45,.8,noise(p.xy*.33+2.)))*(.66+.42*tuft+.22*broad);
        if(stone>0.)gravel*=.60+.36*grit+.24*noise(p.xy*47.)+.16*broad;
#ifdef DUSK
        // Close enough to tell one stone from the next, with dust and grit between them.
        float near=stone*smoothstep(6.5,2.,dist*mix(1.7,1.,saturate(view.z*1.6)));
        if(near>.01) {
            float4 one=pebbles(p.xy*38.,3);
            float whole=smoothstep(.0,.30,one.z);
            if(whole<1.)one=mix(pebbles(turned*p.xy*92.,2),one,whole);
            float3 grey=mix(float3(.47,.45,.43),float3(.86,.81,.74),one.w)*mix(float3(1.),float3(1.07,.97,.87),step(.7,fract(one.w*5.)));
            gravel=mix(gravel,mix(gravel*.78,grey*(.74+.16*broad+.18*grit),smoothstep(.0,.45,one.z)),near*.85);
            n=normalize(n+float3(one.xy*.40*near,0.));
        }
#endif
        float3 needles=turf*float3(.86,.66,.40)*(.62+.42*tuft);
        c=mix(beach,gravel,stone);c=mix(c,mix(lawn,needles,wood),green*(1.-stone*.92));
#ifdef DUSK
        c=mix(c,float3(dot(c,float3(.35,.50,.15)))*float3(.93,.99,.97),.34*green);
#endif
        float loose=(1.-green)*(1.-.75*stone);
        if(dist<34.&&loose>.01) {
            float2 e=float2(.035,0);float h=trodden(p.xy);
            float2 slope=float2(trodden(p.xy+e.xy)-h,trodden(p.xy+e.yx)-h)/e.x;
            n=normalize(n-float3(slope*1.5*loose*smoothstep(.02,.12,p.z)*smoothstep(34.,16.,dist),0.));
        }
        n=normalize(n+green*float3(tuft-.5,mid-.5,0)*.55);
        occ*=mix(1.,.70+.45*tuft,green);
        // Baked shade under and around everything that stands on the ground.
        occ*=variation;cast*=mix(1.,variation,.35);
        // What the last waves left behind, then the wet edge that still mirrors the sky.
        float reachUp=p.z+.030*(broad-.5)+.012*(mid-.5);
        if(abs(reachUp-.105)<.065) {
            float drift=exp(-pow((reachUp-.105)/.013,2.))*smoothstep(.48,.72,noise(p.xy*44.)*.7+noise(p.xy*9.)*.3)*loose;
            c=mix(c,float3(.27,.21,.14),.60*drift);
        }
        float wet=(1.-smoothstep(.030,.072,reachUp))*(1.-green*.6);
        c*=mix(float3(1.),float3(.57,.56,.56),wet);
        gloss=mix(.006,.10,wet);
        if(wet>.02) {
            float3 r=reflect(-view,normalize(mix(n,float3(0,0,1),.8)));
            float sheen=wet*(.05+.55*pow(1.-saturate(dot(view,float3(0,0,1))),4.));
            c=mix(c,landscape(env,float3(r.xy,abs(r.z)+.03),3.6),sheen);
        }
    } else if(m==6) {
        // Fired clay, darker where rain runs and spotted with lichen.
        float2 q=float2(dot(p.xy,float2(cos(s.take.z),sin(s.take.z))),dot(p.xy,float2(-sin(s.take.z),cos(s.take.z))));
        float grit=noise(q*41.+variation);
        c*=.70+.26*noise(q*float2(5.,7.)+variation)+.26*grit;
        float lichen=smoothstep(.56,.76,noise(q*3.7+11.))*smoothstep(.35,.65,grit);
        c=mix(c,float3(.50,.51,.40)*(.7+.5*grit),.52*lichen);
        gloss=.03;
    } else if(m==9) {
        bool birch=c.r>.6;
        float around=atan2(n.x,n.y)*2.3;
        c*=.62+.36*noise(float2(around*3.,p.z*4.))+.24*noise(float2(p.x+p.y,p.z*21.));
        if(birch) {
            // Fine lenticels, dark scars where branches were shed, and rough bark at the foot.
            float own=floor(p.x)*3.1+floor(p.y)*7.7;
            float dash=noise(float2(around*1.1+floor(p.z*17.)*3.7+own,p.z*52.));
            c=mix(c,float3(.30,.275,.25),.75*smoothstep(.72,.84,dash));
            float scar=noise(float2(around*1.5+own,p.z*2.3+own));
            c=mix(c,float3(.15,.135,.125),smoothstep(.76,.84,scar+.10*noise(float2(around*9.,p.z*33.))));
            c=mix(c,float3(.23,.20,.175),.75*smoothstep(1.5,.6,p.z+.8*noise(float2(around*3.,p.z*4.))));
        } else {
            float plates=noise(float2(around*4.4,p.z*3.1))*noise(float2(around*9.,p.z*8.));
            c*=.50+1.7*plates;
            // The bark turns thin and orange higher up, as it does on Scots pine.
            c=mix(c,c*float3(1.62,1.12,.72),smoothstep(3.2,7.,p.z+1.5*noise(p.xy*.3)));
        }
    }
    if(m==1||m==2||m==3)occ*=.67+.33*smoothstep(.19,.429,p.z);
    if(m!=5)occ*=.56+.44*smoothstep(.004,.113,p.z);
    // Broken shade from the crowns further away than the sun map reaches.
    float inland=smoothstep(-.4,1.4,shore(p.x)-p.y);
#ifdef DUSK
    // Out on the open beach there are no crowns.
    if(inland>0.&&p.y<-5.) {
#else
    if(inland>0.) {
#endif
        float canopy=noise(p.xy*.53+p.z*.13)+.34*noise(p.xy*3.1+p.z*.77);
#ifdef DUSK
#ifdef TARN
        // Here the crowns begin behind the road.
        occ*=mix(1.,.74+.26*smoothstep(.22,.80,canopy),smoothstep(-12.,-19.,p.y));
#else
        float crowns=smoothstep(-5.,-13.,p.y);
#ifdef HUT
        crowns*=1.-roofed(p,n);
#endif
        occ*=mix(1.,.66+.34*smoothstep(.22,.80,canopy),crowns);
#endif
    }
    float lamps=1.;
#ifndef WHITE
    float3 from=yard(p);
    if(even(from.y>.4&&from.y<8.&&abs(from.x)<5.?1.:0.,i.clip.xy)>.1)lamps=shaded(portrait,p,i.clip.xy,s);
#endif
    float3 lit=shade(c,n,view,occ,cast,gloss,p,lamps,s);
    if(m==4)lit+=c*.10;
    if(q.beacon.w>0.)lit+=c*flash(p,n,q);
    return record(mix(lit,HAZE,.26*smoothstep(8.,44.,dist)),i.clip,s);
#else
        float2 far=abs(lightClip(p).xy);
        float beyond=smoothstep(.80,1.,max(far.x,far.y));
        cast*=mix(1.,.32+.68*smoothstep(.22,.74,canopy),inland*mix(.30,1.,beyond));
        occ*=mix(1.,.80+.23*noise(p.xy*.83+p.z*.47),inland);
    }
    float3 rgb=shade(c,n,view,occ,cast,gloss);
    if(m==4)rgb+=c*.18;
    if(q.beacon.w>0.) {
        rgb+=c*flash(p,n,q);
    }
    rgb=mix(rgb,HAZE,.30*smoothstep(8.,44.,dist));
    return record(rgb,i.clip,s);
#endif
}

float gauss(float2 p,float2 r) {float2 q=p/r;return exp(-dot(q,q));}
#ifdef DUSK
// The lamps are part of what surrounds people, so that everything they wear answers to them.
float3 surround(float3 n,float3 p) {return skylight(n,p)*1.18+hatchlight(n,p,1.,.45);}
#ifdef WHITE
// The brightest part of a white sky is the one straight above.
constant float3 SUNLIGHT=float3(.250,.255,.258);
#else
constant float3 SUNLIGHT=float3(.270,.290,.340);
#endif
#else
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
#endif
// The transfer curve shared with the pier, extended for highlights.
float3 develop(float3 l) {return sqrt(max(l,.0)/(1.+.21*min(l,4.)));}
// Which part of a spray is leaf. Ragged outline, so no spray ends in a straight edge.
float leafage(float2 q,float seed,float3 leaf) {
    float a=atan2(q.y,q.x);
    float r=length(q)*(1.+.13*sin(a*3.+seed)+.09*sin(a*7.+seed*2.1));
    return saturate((leaf.r-.42)*4.)*(1.-smoothstep(.66,1.,r+.34*(leaf.g-.5)));
}
constant float LEAFSIZE=.52;
fragment void dapple(Scene i [[stage_in]],texture2d<float> sheet [[texture(12)]]) {
    float seed=floor(i.mark.y);
    float2 q=float2((i.mark.x-10.)*2.5,(i.mark.y-seed-.5)*2.5);
    float3 leaf=sheet.sample(wrap,q*LEAFSIZE+float2(seed*.371,seed*.713),level(1.)).rgb;
    if(leafage(q,seed,leaf)<.4)discard_fragment();
}
fragment Covered foliage(Scene i [[stage_in]],constant Shot& s [[buffer(1)]],texture2d<float> sheet [[texture(12)]],
                         depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]],
                         constant Stir& w [[buffer(6)]]) {
    float3 p=i.pos;
    float seed=floor(i.mark.y);
    float2 q=float2((i.mark.x-10.)*2.5,(i.mark.y-seed-.5)*2.5);
    float2 st=q*LEAFSIZE+float2(seed*.371,seed*.713);
    float3 leaf=sheet.sample(wrap,st,bias(-.6)).rgb;
    float3 view=normalize(s.eye.xyz-p),n=normalize(float3(i.n));
    // A spray seen from the side would be a dark line hanging in the air.
    float facing=abs(dot(normalize(cross(dfdx(p),dfdy(p))),view));
    float cover=leafage(q,seed,leaf)*smoothstep(.10,.30,facing);
    if(cover<.06)discard_fragment();
    float dist=length(s.eye.xyz-p);
#ifdef DUSK
    float cast=1.;
#else
    float cast=shadow(depth,portrait,p+sun()*.35,n,i.clip.xy,s);
#endif
    float canopy=noise(p.xy*.53+p.z*.13)+.34*noise(p.xy*3.1+p.z*.77);
    cast=max(cast,.35*smoothstep(3.5,8.,p.z))*(.30+.70*smoothstep(.22,.74,canopy));
    float3 c=float3(i.tint);c*=c;
    c*=float3(.86,.98,.70)*(.36+1.22*leaf.g);
    c=mix(c,c*float3(1.9,1.25,.42),.55*step(.86,hash(float2(seed,floor(leaf.g*9.)))));
    n=normalize(n+float3(leaf.b-.5,.5-leaf.b,(leaf.g-.5)*.6)*.95);
    float nl=dot(n,sun());
    float clump=noise(p.xz*1.1+p.y*.7);
    float inner=mix(.40,1.,smoothstep(.18,.74,clump));
#ifdef DUSK
    // Green is the first colour to go.
#ifdef WHITE
    c=mix(float3(dot(c,float3(.3,.55,.15))),c,.86)*float3(.90,.92,.90);
#else
    c=mix(float3(dot(c,float3(.3,.55,.15))),c,.66)*float3(.80,.80,.88);
#endif
    float3 l=c*(skylight(n,p)*1.5*inner+hatchlight(n,p,1.)*.8+torchlight(n,p,s));
#else
    float3 l=c*(float3(1.72,1.26,.80)*saturate((nl+.32)/1.32)*cast+(surround(n,p+float3(0,0,1.6))*1.25)*inner);
    // Late sun shining through the leaves that stand between it and the lens.
    float through=.30+.95*pow(saturate(.5-.5*dot(view,sun())),2.);
    l+=c*float3(1.35,1.38,.34)*through*saturate(.55-.45*nl)*cast*inner;
    float3 h=normalize(view+sun());
    l+=float3(1.,.86,.62)*.055*pow(saturate(dot(n,h)),18.)*cast;
#endif
    if(w.beacon.w>0.)l+=c*3.*flash(p,n,w);
    float3 rgb=develop(l);
    rgb=mix(rgb,HAZE,.17*smoothstep(8.,44.,dist));
    int count=int(s.dimensions.z+.5);
    float threshold=dither(i.clip.xy+seed*3.);
    uint mask=0;
    for(int k=0;k<count;k++)if(cover*count>k+threshold)mask|=1u<<k;
    if(mask==0)discard_fragment();
    return {record(rgb,i.clip,s),mask};
}
// From above, whatever stands in the lake looks shorter below the surface.
float3 refracted(float3 p,constant Shot& s) {
    if(p.z<0.&&s.take.w>1.5&&s.take.w<2.5)p.z*=.76;
    return p;
}
// Brown silt from the bottom, in slow billows.
float murk(float2 p,float t,constant Stir& q) {
    float sum=0.;
    for(int k=0;k<int(q.state.z);k++) {
        float4 c=q.silt[k];
        float2 d=(p-c.xy)/c.z;
        if(dot(d,d)>2.2)continue;
        float2 drift=float2(noise(p*1.9+t*.07+k*7.),noise(p*1.9+40.-t*.06))-.5;
        float2 fold=p*3.4+drift*3.2;
        float billow=.62*noise(fold)+.28*noise(fold*2.7+t*.10)+.10*noise(fold*6.1);
        sum+=c.w*(1.-smoothstep(.42,1.12,length(d+drift*.55)+.62*(.5-billow)))*(.62+.62*billow);
    }
    return saturate(sum);
}
// How the people in the lake tilt its surface.
float2 wake(float2 p,float t,constant Stir& q) {
    float2 slope=0.;
    for(int k=0;k<int(q.state.y);k++) {
        float4 w=q.waders[k];
        float2 d=p-w.xy;float r=length(d);
        if(r>4.2)continue;
        float2 u=d/max(r,.02);
        // Nobody stands still enough for even rings. The waders change places in the list from
        // one picture to the next, so nothing here may depend on k.
        float uneven=noise(u*2.3+float2(t*.55,0.))+.5*noise(u*5.1-float2(0.,t*.8));
        float out=max(0.,r-w.w);
        float shape=exp(-out*1.25)*smoothstep(4.2,2.6,r);
        slope+=u*w.z*shape*(.25+uneven)*(cos(out*25.-t*13.5+uneven*2.2)+.55*cos(out*43.-t*18.+uneven*3.1));
    }
    if(q.ring.w>0.) {
        float2 d=p-q.ring.xy;float r=length(d),age=q.ring.z;
        float2 u=d/max(r,.02);
        float wide=.24+.17*age,front=(r-.62*age)/wide;
        float uneven=noise(u*2.+3.);
        slope+=u*q.ring.w*exp(-front*front)*cos((r-.95*age)*(19.-min(9.,age*1.4))+uneven*1.6)*(.6+.6*uneven)/(1.+.42*age);
    }
    return slope;
}
// Somebody standing in the lake: what still shows through the water, and the wet line round them.
float standing(thread float3& l,float3 p,constant Shot& s,constant Stir& q) {
    if(s.take.w<1.5)return p.z<0.?0.:1.;
    float t=s.lens.w;
    float ripple=.010*(noise(p.xy*17.+t*2.1)-.5)+.004*sin(p.x*31.+t*5.)+.004*sin(p.y*23.-t*4.1);
    float below=ripple-p.z;
    if(below<=0.) {
        float film=smoothstep(.013,.0,-below);
        l=mix(l,l*.55+float3(.10,.13,.14),film*(.35+.5*noise(p.xy*70.+t*3.)));
        return 1.;
    }
    float3 v=normalize(s.eye.xyz-p);
    float path=below/max(.10,v.z);
    float mud=murk(p.xy,t,q);
    l=l*exp(-path*float3(3.9,2.0,2.7))*mix(1.,.60,smoothstep(0.,.05,path))+mix(float3(.010,.040,.042),float3(.050,.032,.012),mud)*(1.-exp(-path*3.));
    float cover=.88*exp(-path*(2.5+22.*mud))*(1.-.62*pow(1.-saturate(v.z),4.));
    cover*=.80+.40*noise(p.xy*24.+t*2.4);
    return mix(1.,cover,smoothstep(.0,.028,path))*(1.-smoothstep(.55,1.15,path));
}
vertex Person perform(uint id [[vertex_id]],device const PersonVertex* data [[buffer(0)]],
                      constant Shot& s [[buffer(1)]],device const float4x4* poses [[buffer(2)]],
                      constant Stir& q [[buffer(6)]],constant float2& level [[buffer(7)]]) {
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
        float across=s.expression.z-side*.03, pitch=.045;
        if(s.hour.w>0.) {
            // Aim each eye at the sibling independently. A glance begins before the head turns.
            float4x4 head=poses[4];
            float3 ray=normalize(s.eye.xyz-(head*float4(c,1.)).xyz);
            float3 gaze=ray*float3x3(head[0].xyz,head[1].xyz,head[2].xyz);
            across=mix(across,clamp(atan2(gaze.x,-gaze.y),-.41,.41),s.hour.w);
            pitch=mix(pitch,clamp(-asin(clamp(gaze.z,-1.,1.)),-.27,.30),s.hour.w);
        }
        q.xy=rot(q.xy,across);
        bend.xy=rot(bend.xy,across);
        q.yz=rot(q.yz,pitch);
        if(s.hour.w>0.)bend.yz=rot(bend.yz,pitch);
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
        // The last matrix is not a joint. It carries how far her hair trails her head.
        p+=loose*poses[JOINTS][0].xyz*1.25;
        p.xy+=loose*.007*sin(s.lens.w*2.1+rest.z*17.)*float2(.8,.6);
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
    if(q.state.x>.5)p=refracted(p,s);
    Person o;
    o.clip=project(p,s);o.pos=p;o.n=n;o.rest=rest;o.soft=soft;
    o.cut=p.z*level.x+level.y;
    o.uv=float4(v.uv.xyz,kind==8?v.uv.w:0.);
    o.a=float4(kind==8?along:v.jaw.xyz,v.n.w);
    o.b=v.smile;
#ifdef HUT
    // Tells the palm of a hand from its back. The number says that it is Elin.
    if(kind==0)o.b=float4(v.n.xyz*float3(side,1,1),9.);
#endif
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
#ifdef DUSK
    // A face keeps some of its warmth, or it would look like chalk under so blue a sky.
#ifdef WHITE
    l=l*float3(1.,.95,.90)+albedo*float3(.020,.006,.0)*occlusion;
#else
    l=l*float3(.93,.81,.69)+albedo*float3(.030,.010,.0)*occlusion;
#endif
#endif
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
#ifdef DUSK
    base*=1.+float3(.10,-.17,-.20)*(mask.r-.19);
#else
    base*=1.+float3(.30,-.24,-.28)*(mask.r-.19);
#endif
    base*=1.-float3(.06,.36,.22)*lip;
    // The shade under the goggles, or the faint marks they leave.
    base*=1.-float3(.36,.44,.48)*mask.b*(1.-.80*s.performance.y);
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
    // The shade on the vertices was worked out with the goggles on.
    float freed=s.performance.y*smoothstep(1490.,1512.,q.y)*smoothstep(1626.,1604.,q.y);
    ao=mix(ao,.80+.12*ao,freed*(1.-hair));
    // The mouth stays dark behind the lips instead of glowing like a surface.
    return skinLight(base,normalize(n+bump*.08*close),N,soft,v,i.pos,cast,ao,rough,oil,env);
}
#ifdef HUT
// How far a point is from a bent line in the palm.
float palmLine(float2 p,float2 a,float2 b,float2 c) {
    float2 last=a;float d=1.;
    for(int k=1;k<=5;k++) {
        float t=k/5.;
        float2 to=mix(mix(a,b,t),mix(b,c,t),t),e=to-last,q=p-last;
        d=min(d,length(q-e*saturate(dot(q,e)/dot(e,e))));last=to;
    }
    return d;
}
// The palm of a hand, as it hangs along the thigh in the model: redder than the arm, with its lines.
float3 palm(float3 rest,float inner) {
    float2 p=rest.yz;
    float px=max(length(fwidth(rest)),.00004),grain=noise(p*900.)-.5;
    float fingers=smoothstep(.922,.902,p.y+(p.x+.22)*.35);
    // The pads and the heel are full of blood. The hollow of the palm is paler.
    float pads=gauss(p-float2(-.214,.950),float2(.026,.013))+gauss(p-float2(-.186,.934),float2(.013,.016))+.8*gauss(p-float2(-.222,.914),float2(.030,.007))+.75*fingers;
    float3 l=mix(float3(1.),float3(.88,.70,.645)*(1.-float3(.05,.17,.15)*saturate(pads))*(1.+.10*(noise(p*260.)-.5)),inner);
    float life=palmLine(p,float2(-.243,.9245),float2(-.206,.922),float2(-.180,.951));
    float head=palmLine(p,float2(-.243,.9250),float2(-.212,.9285),float2(-.181,.9195));
    float heart=palmLine(p,float2(-.236,.9150),float2(-.219,.9215),float2(-.190,.9120));
    float line=0.;
    for(float d:{life,head,heart})line=max(line,1.-smoothstep(.00025,.0009+px,d+.0004*grain));
    // Where the fingers bend. Each finger has its own.
    float base=p.x<-.249?.9095:p.x<-.232?.9000:p.x<-.208?.8965:.8985,mid=p.x<-.257?.8940:p.x<-.232?.8745:p.x<-.208?.8715:.8800;
    float slant=(p.x+.22)*.10;
    line=max(line,.8*(1.-smoothstep(.0002,.0010+px,min(abs(p.y-base-slant),abs(p.y-mid-slant))+.0004*grain))*step(p.y,.914));
    return l*(1.-float3(.14,.34,.32)*line*inner*(1.-.6*smoothstep(.0004,.0012,px)));
}
#endif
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
#ifdef HUT
    if(i.b.w>8.&&i.rest.z<.985&&abs(i.rest.x)>.3) {
        float inner=smoothstep(.15,-.35,dot(i.b.xyz,float3(.793,-.356,.494)))*smoothstep(.980,.962,i.rest.z);
        base*=palm(i.rest,inner);
    }
#endif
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
#ifdef DUSK
    white*=.80;
#endif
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

// Crumpled cloth, as in an armpit, gets normals that point into it once it is stretched. This turns
// them towards the lens wherever the surface itself faces it, and leaves real outlines alone.
float3 ironed(float3 n,float3 p,float3 v) {
    float3 g=cross(dfdx(p),dfdy(p));
    float facing=abs(dot(g,v))/max(length(g),1e-12);
    return normalize(n+v*max(0.,.3-dot(n,v))*smoothstep(.15,.5,facing));
}
// The winding tells an outside from an inside. The mirror image is wound the other way.
bool outside(bool clockwise,constant Shot& s) {return clockwise==(s.take.w<1.5);}
float4 figure(Person i,constant Shot& s,texture2d<float> env,texture2d<float> skin,texture2d<float> complexion,
              texture2d<float> features,texture2d<float> details,depth2d<float> depth,depth2d<float> portrait,
              bool clockwise) {
    float3 v=normalize(s.eye.xyz-i.pos),n=normalize(i.n);
    float3 flat=ironed(n,i.pos,v);
    bool woven=i.kind==5||i.kind==9,out=outside(clockwise,s);
    if(woven&&out)i.n=n=flat;
    // The inside of a sleeve or a trouser leg faces the lens.
    bool inside=woven&&!out&&dot(n,v)<-.12;
    if(inside)i.n=-i.n;
    float cast=s.performance.z>.5?.96:shadow(depth,portrait,i.pos,normalize(i.n),i.clip.xy,s);
    float3 l;
    if(i.kind==1)l=faceSkin(i,s,v,cast,skin,complexion,features,details,env);
    else if(i.kind==0)l=bodySkin(i,s,v,cast,skin,env);
    else if(i.kind==5||i.kind==9)l=cloth(i,s,v,cast,env)*(inside?.42:1.);
    else l=trim(i,s,v,cast,env);
#ifdef HUT
    // The back of the lips, seen past them from close by. No part of their outside lies behind this curve.
    if(i.kind==1&&abs(i.rest.z-1.4265)<.0215&&abs(i.rest.x)<.034&&i.rest.y<-.05) {
        float x=i.rest.x*i.rest.x;
        l*=mix(float3(1.),float3(.17,.12,.12),smoothstep(.0,.0045,i.rest.y+.1335-7.*x-9000.*x*x));
    }
#endif
    return float4(l,1.);
}
#define FIGURE Person i [[stage_in]],constant Shot& s [[buffer(1)]],\
    texture2d<float> env [[texture(0)]],texture2d<float> skin [[texture(1)]],texture2d<float> complexion [[texture(3)]],\
    texture2d<float> features [[texture(7)]],texture2d<float> details [[texture(8)]],\
    depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]],bool clockwise [[front_facing]]
// Whatever is clear of the water. It never leaves a pixel out, so the GPU only shades what ends up
// in the picture. The vertex stage cuts the body off at the surface.
fragment float4 swimmer(FIGURE) {
    return record(develop(figure(i,s,env,skin,complexion,features,details,depth,portrait,clockwise).rgb),i.clip,s);
}
// Height of the lake above its rest level, on the simulated patch and in the rings beyond it.
float swell(float2 p,constant Splash& w,texture3d<float> lift,texture2d_array<float> rings) {
    if(w.on<.5)return 0.;
    float2 uv=(p-w.patch.xy)/w.patch.z;
    float2 o=p-w.centre.xy;float r=length(o);
    float inside=1.-smoothstep(1.05,1.45,r);
    float h=0.;
    if(inside>0.)h=lift.sample(volume,float3(uv,(w.slice+.5)/w.count)).r*inside;
    if(inside<1.) {
        float2 at=float2((r/.02+.5)/400.,(w.slice+.5)/w.count);
        float4 a=rings.sample(volume,at,0);float b=rings.sample(volume,at,1).r;
        float2 d=o/max(r,.001);float c2=d.x*d.x-d.y*d.y,s2=2.*d.x*d.y;
        h+=(a.x+a.y*d.x+a.z*d.y+a.w*c2+b*s2)*(1.-inside)*(1.-smoothstep(6.,7.8,r));
    }
    return h;
}
// Seen through the surface: green-brown lake water swallows her within a metre, and the
// refracted outline wavers. Returns how much of her still shows.
float submerge(thread float3& l,float3 p,constant Shot& s,constant Splash& w,texture3d<float> lift,
               texture2d_array<float> rings,texture3d<float> froth,constant Stir& q) {
    if(q.state.x>.5)return standing(l,p,s,q);
    if(s.take.x<10.8)return p.z<0.?0.:1.;
    float ripple=.007*(noise(p.xy*21.+s.lens.w*2.3)-.5)+.004*sin(p.x*31.+s.lens.w*5.);
    float below=ripple+swell(p.xy,w,lift,rings)-p.z;
    float3 v=normalize(s.eye.xyz-p);
    // Water between her and the lens: the near wall of the hole she makes, or the lake above her.
    float path=0.;
    if(p.z<.34) {
        float climb=max(.12,v.z),stretch=min(1.7,(.36-p.z)/climb),step=stretch/9.;
        for(int k=0;k<9;k++) {
            float3 at=p+v*step*(k+.5);
            path+=step*smoothstep(-.012,.012,ripple+swell(at.xy,w,lift,rings)-at.z);
        }
    }
    if(below<=0.) {
        // A bright meniscus where wet cloth meets the lake.
        // It belongs to the plunge. Coming up, the water simply slides off her.
        float film=smoothstep(.007,.0,-below)*(1.-smoothstep(11.4,12.,s.take.x));
        l=mix(l,float3(.34,.43,.46),film*(.12+.36*noise(p.xy*70.+s.lens.w*3.)));
    }
    if(path<.004)return 1.;
    // Air dragged down with her makes the water milky for a while.
    float2 uv=(p.xy+v.xy*path*.5-w.patch.xy)/w.patch.z;
    float milk=w.on>.5?froth.sample(volume,float3(uv,(w.slice+.5)/w.count)).g:0.;
    l=l*exp(-path*float3(5.2,2.3,2.9))*mix(1.,.62,smoothstep(0.,.05,path))+float3(.010,.040,.042)*(1.-exp(-path*3.));
    float cover=.92*exp(-path*(3.1+7.*milk))*(1.-.45*pow(1.-saturate(v.z),3.));
    cover=mix(1.,cover*(.78+.44*noise(p.xy*24.+s.lens.w*2.7)),smoothstep(.0,.03,path));
    return cover*(1.-smoothstep(.45,.95,path));
}
fragment Covered waterline(FIGURE,constant Splash& w [[buffer(3)]],texture3d<float> lift [[texture(13)]],
                          texture3d<float> froth [[texture(14)]],texture2d_array<float> rings [[texture(15)]],
                          constant Stir& q [[buffer(6)]]) {
    float3 l=figure(i,s,env,skin,complexion,features,details,depth,portrait,clockwise).rgb;
    float cover=submerge(l,i.pos,s,w,lift,rings,froth,q);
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
                         depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]],
                         constant Splash& w [[buffer(3)]],texture3d<float> lift [[texture(13)]],
                         texture3d<float> froth [[texture(14)]],texture2d_array<float> rings [[texture(15)]],
                         constant Stir& q [[buffer(6)]]) {
    if(i.pos.z<(s.take.x<10.8&&(q.state.x<.5||s.take.w<1.5)?0.:-.9))discard_fragment();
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
#ifdef HUT
        // On the wall one sits so close that the side teeth show, and they lie in the shade of the cheek.
        inside*=mix(1.,i.kind==3?.16:.5,smoothstep(.0105,.0195,abs(i.rest.x)));
#endif
        float3 base=i.kind==3?float3(.93,.88,.78):float3(.34,.10,.085);
        l=base*(surround(n,i.pos)*.9+SUNLIGHT*.42*cast*saturate(dot(n,sun())+.25))*inside;
        if(i.kind==3)l+=.05*inside*pow(saturate(dot(n,normalize(v+float3(0,0,.4)))),60.);
    }
    cover*=submerge(l,i.pos,s,w,lift,rings,froth,q);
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
#define WATER texture2d<float> env [[texture(0)]],depth2d<float> depth [[texture(4)]],\
    depth2d<float> portrait [[texture(11)]],texture2d<float> mirror [[texture(5)]],\
    constant Splash& w [[buffer(3)]],texture3d<float> lift [[texture(13)]],\
    texture3d<float> froth [[texture(14)]],texture2d_array<float> rings [[texture(15)]],constant Stir& q [[buffer(6)]]
// The lake at one point, wherever the splash has lifted it. `near` is 1 on the simulated patch.
float3 water(float3 at,float3 ray,float dist,float2 uv,float4 clip,float near,constant Shot& s,constant Splash& w,
             texture2d<float> env,depth2d<float> depth,depth2d<float> portrait,texture2d<float> mirror,
             texture3d<float> lift,texture3d<float> froth,texture2d_array<float> rings,constant Stir& people) {
    float3x3 camera=basis(s);
    float t=s.lens.w;
    float2 p=at.xy;
#ifdef TARN
    // No wind. The surface breathes so little that only a straight edge in the picture on it gives it away.
    float2 calm=(float2(noise(p*.61+float2(t*.05,3.)),noise(p*.57+float2(9.,-t*.04)))-.5)*.0034;
    calm+=(float2(noise(p*3.1+float2(t*.21,1.)),noise(p*2.9-float2(5.,t*.19)))-.5)*.0016;
    if(people.state.y+people.ring.w>0.&&dist<40.)calm-=wake(p,t,people);
    float3 up=normalize(float3(calm,1.)),away=reflect(ray,up);
    away.z=abs(away.z);
    float2 bent=(float3(calm,0.)*camera).xy;
    bent/=max(1.,length(bent)/.55);
    float4 beside=mirror.sample(tex,uv+float2(.14*bent.x,.43*bent.y)*2.);
    float3 above=beside.rgb+landscape(env,away,.4)*(1.-beside.a);
    float shine=.021+.979*pow(1.-saturate(dot(-ray,up)),5.);
    // The water of a forest lake is brown. The bottom shows for a step or two and is gone.
    float depth_=max(p.y-shore(p.x),abs(p.x)-62.);
    float bed=noise(p*2.3)*.5+noise(p*9.)*.3+noise(p*31.)*.2;
    float3 brown=mix(float3(.40,.31,.19)*(.62+.60*bed),float3(.105,.090,.062),smoothstep(-.1,1.7,depth_+.5*bed));
    brown*=mix(.62,1.,shadow(depth,portrait,float3(p,0.),float3(0,0,1),clip.xy,s,true));
    // Pollen and a needle here and there lie on the surface and do not move.
    float2 cell=floor(p*17.);
    float speck=step(.988,hash(cell+3.))*smoothstep(.20,.10,length(fract(p*17.)-.5+.5*(float2(hash(cell+7.),hash(cell+11.))-.5)));
    float3 still_=sqrt(mix(brown*brown,above*above,shine)+float3(.10,.10,.065)*speck*smoothstep(9.,3.,dist));
    return mix(still_,HAZE,.10*smoothstep(30.,140.,dist));
#endif
    float g=waves(p,t);
    float e=clamp(dist*.0029,.019,.14);
    float2 slope=(float2(waves(p+float2(e,0),t),waves(p+float2(0,e),t))-g)*(.0132/e);
    float3 stir=0.;float steep=0.;
    if(w.on>.5&&length(p-w.centre.xy)<8.) {
        float k=mix(.022,.034,smoothstep(1.,3.,length(p-w.centre.xy)));
        float2 d=float2(swell(p+float2(k,0),w,lift,rings)-swell(p-float2(k,0),w,lift,rings),
                        swell(p+float2(0,k),w,lift,rings)-swell(p-float2(0,k),w,lift,rings))/(2.*k);
        slope-=d*mix(1.7,1.,near);
        steep=length(d)*near;
        float2 q=(p-w.patch.xy)/w.patch.z;
        if(all(q>.01)&&all(q<.99))stir=froth.sample(volume,float3(q,(w.slice+.5)/w.count)).rgb;
        // Falling drops leave the surface too rough for the grid to follow.
        float2 c=float2(noise(p*37.+t*float2(2.1,-1.7)),noise(p*37.+91.-t*float2(1.6,2.3)))-.5;
        c+=.6*(float2(noise(p*83.-t*3.1),noise(p*83.+57.+t*3.4))-.5);
        // Water on the move wrinkles too, most where it stands steepest.
        slope+=c*(stir.b*.62+min(.22,steep*.40));
    }
    float mud=0.;
    if(people.state.y+people.state.z+people.ring.w>0.&&dist<40.) {
        slope-=wake(p,t,people);
        mud=murk(p,t,people);
    }
    slope/=max(1.,length(slope)/1.6);
    float3 n=normalize(float3(slope,1.));
    float3 ref=reflect(ray,n);
    ref.z=abs(ref.z);
    float churn=saturate(steep*3.2+.7*stir.b);
    float3 reflection=landscape(env,ref,2.36+.84*g+2.6*churn);
#ifdef DUSK
    // Small waves lean back and gather the brighter sky from above the trees.
#ifdef WHITE
    // The whole sky is as bright as its brightest part, so even far out they turn the lake pale.
    reflection=mix(reflection,float3(.880,.900,.905),.30+.22*exp(-dist*.055));
#else
    reflection=mix(reflection,heavens(ref.z+.42,westward(ref)),.10+.30*exp(-dist*.055));
#endif
#endif
    if(churn>.02) {
        // A wrinkled face mirrors a tall piece of shore and sky at once, which melts the treeline.
        float reach=.26*churn;
        float3 low=landscape(env,normalize(float3(ref.xy,abs(ref.z-reach))),4.6);
        float3 mid=landscape(env,normalize(float3(ref.xy,ref.z+reach*.55)),4.6);
        float3 high=landscape(env,normalize(float3(ref.xy,ref.z+reach*1.25)),4.6);
        reflection=mix(reflection,reflection*.22+low*.18+mid*.30+high*.30,smoothstep(.02,.35,churn));
    }
    float2 warp=(float3(slope,0)*camera).xy;
    warp/=max(1.,length(warp)/.55);
    warp*=1.-.7*saturate(steep*3.2+.7*stir.b);
    float4 local=mirror.sample(tex,uv+float2(.14*warp.x,.43*warp.y));
    reflection=local.rgb+reflection*(1.-local.a);
    float fres=.174+.76*pow(1.-saturate(dot(-ray,n)),3.82);
#ifdef DUSK
    // Nothing shines up from the bottom any more, so the surface carries more of the sky.
    fres=.25+.72*pow(1.-saturate(dot(-ray,n)),3.4);
#endif
    // The first hand's breadth is a clear film over wet sand.
    // Past the ends of the modelled shore everything is open water.
    float deep=max(p.y-shore(p.x),abs(p.x)-62.),lip=smoothstep(0.,.45,deep+.05*g);
    fres*=mix(.25,1.,lip);
#ifdef DUSK
    float cast=shadow(depth,portrait,float3(p,max(0.,at.z)),float3(0,0,1),clip.xy,s,true);
#else
    float cast=shadow(depth,portrait,float3(p,max(0.,at.z)),float3(0,0,1),clip.xy,s);
#endif
    float3 base=mix(float3(.55,.469,.262),float3(.067,.204,.223),smoothstep(-.2,4.1,deep+.57*g));
    base*=mix(.66,1.,lip);
#ifdef WHITE
    // Less green in it than in the sun.
    base=mix(base,float3(dot(base,float3(.3,.5,.2))),.45)*(.52+.48*cast);
#elif defined(DUSK)
    base*=.40+.30*cast;
#else
    base*=.5+.58*cast;
#endif
    // Raised water is thin enough for the evening sun to shine through.
    base+=float3(.034,.076,.062)*smoothstep(.02,.22,at.z)*(.35+.9*cast);
    // Silt stands in the water like milk in tea and hides everything below it.
#ifdef DUSK
    base=mix(base,float3(.185,.160,.115)*(.44+.42*cast)*(.86+.28*noise(p*5.3+t*.2)),mud*.93);
#else
    base=mix(base,float3(.335,.262,.155)*(.44+.62*cast)*(.86+.28*noise(p*5.3+t*.2)),mud*.93);
#endif
    fres*=1.-.30*mud;
    // Fine air below the surface scatters light back, green-white and soft.
    float milk=stir.g*(.72+.56*noise(p*6.3+t*.31))*(.80+.4*noise(p*19.-t*.5));
    base=mix(base,float3(.43,.56,.55)*(.40+.58*cast),saturate(milk*.86));
    float3 l=sqrt(mix(base*base,reflection*reflection,fres*(1.-.45*saturate(milk))));
#ifdef DUSK
#ifdef WHITE
    return mix(l,HAZE,.16*smoothstep(13.,110.,dist));
#endif
    l=mix(l,float3(.430,.480,.560),.22*smoothstep(13.,88.,dist));
    if(s.torch.w>0.) {
        // The beam goes into the lake and lights whatever floats in it, a green cloud with a soft edge.
        float3 from=s.torch.xyz,to=normalize(s.beam.xyz-from);
        float3 d=float3(p,-.18)-from;float r2=dot(d,d);
        float aim=dot(d/sqrt(r2),to);
        float pool=smoothstep(.940,.996,aim)+.16*smoothstep(.80,.97,aim);
        float drift=.72+.56*noise(p*5.1+t*.23)*(.7+.6*noise(p*13.-t*.4));
        float3 cloud=float3(.16,.44,.40)*pool*drift*s.torch.w/(r2+.4)*.42;
        // And each wave throws a splinter of the lamp back.
        float3 back=normalize(from-at);
        float glance=saturate(dot(ref,back));
        float seen=.05+.95*smoothstep(.55,.99,dot(normalize(at-from),to));
        cloud+=float3(.80,.93,1.)*s.torch.w*seen*(pow(glance,420.)*.14+pow(glance,40.)*.0035);
        l=sqrt(l*l+cloud);
    }
    return l;
#endif
    l=mix(l,float3(.422,.596,.652),.35*smoothstep(13.,88.,dist));
    // The sun breaks into sparks: many small faces, each of which catches it for a moment.
    float aim=saturate(dot(ref,sun()));
    float glint=pow(aim,184.)*1.22;
    float fine=1.-smoothstep(6.,24.,dist);
    if(aim>.78&&fine>0.) {
        float2 m=float2(noise(p*31.+t*float2(1.3,-.9)),noise(p*31.+37.-t*float2(1.1,1.2)))-.5;
        m+=.55*(float2(noise(p*67.-t*float2(1.5,1.1)),noise(p*67.+71.+t*float2(1.3,-1.4)))-.5);
        // They gather on the wave faces that lean towards the sun.
        float3 facet=normalize(float3(slope*1.5+m*.25,1.));
        float hit=saturate(dot(reflect(ray,facet),sun()));
        float sparks=pow(hit,1100.)*1.7+pow(hit,190.)*.24+pow(aim,48.)*.13;
        glint=mix(glint,sparks,fine);
    }
    l+=cast*float3(.995,.87,.645)*glint;
    if(stir.r>.004) {
        // Foam opens into lace as it thins, and each bubble film shades itself.
        float2 q=p+.05*float2(noise(p*7.+t*.4),noise(p*7.+31.-t*.4));
        float cells=noise(q*31.)*.50+noise(q*67.+7.)*.32+noise(q*141.)*.18;
        float veins=1.-abs(2.*noise(q*14.+3.)-1.);
        float pattern=.58*cells+.42*veins;
        float d=stir.r;
        float cover=smoothstep(1.-d*1.12,1.-d*1.12+.26,pattern)*smoothstep(.0,.10,d);
        float fine=noise(q*230.);
        // Bubbles thin from the middle of each patch, so its edge lets the lake show through.
        float3 white=float3(.74,.79,.78)*(float3(.30,.38,.44)+float3(.58,.50,.38)*cast*saturate(.45+.7*dot(n,sun())))*(.72+.42*fine+.25*(cells-.5));
        l=mix(l,white,cover*(.45+.40*d));
    }
    return l;
}
fragment float4 lake(Back i [[stage_in]],constant Shot& s [[buffer(1)]],WATER) {
    float3 ray=normalize(basis(s)*float3(i.xy*float2(s.lens.z,1.)*s.lens.y,1.));
    float2 uv=i.xy*float2(.5,-.5)+.5;
    float dist=ray.z<-.003?-s.eye.z/ray.z:1000.;
    float3 rgb=0.;
    float under=1.;
    // The far shore, and the haze in which the lake meets it.
    if(dist>173.) {
        float4 far=surroundings(env,ray,.35);
        rgb=far.rgb;
#ifdef DUSK
        // The woods all round grow dark, less so across the lake. The sky stays light for long.
        under=mix(mix(.92,.45,smoothstep(-.10,.45,ray.y)),.16,far.a);
#endif
    }
    if(dist>=1000.)return float4(grade(rgb,uv,s,under),1000.);
    float3 at=float3(s.eye.xy+ray.xy*dist,0);
    float3 l=water(at,ray,dist,uv,i.clip,0.,s,w,env,depth,portrait,mirror,lift,froth,rings,q);
    float far=smoothstep(173.,561.,dist);
    rgb=mix(l,rgb,far);
#ifdef DUSK
    under=mix(.16,under,far);
#endif
    return float4(grade(rgb,uv,s,under),dist*dot(ray,basis(s)[2]));
}
// The part of the lake the splash deforms, as real geometry.
struct Swell {float4 clip [[position]];float3 pos;};
constant int WEAVE=180;
vertex Swell heave(uint id [[vertex_id]],constant Shot& s [[buffer(1)]],constant Splash& w [[buffer(3)]],
                   texture3d<float> lift [[texture(13)]],texture2d_array<float> rings [[texture(15)]]) {
    const uint2 corner[6]={uint2(0,0),uint2(1,0),uint2(0,1),uint2(0,1),uint2(1,0),uint2(1,1)};
    uint cell=id/6;
    float2 g=float2(uint2(cell%WEAVE,cell/WEAVE)+corner[id%6])/WEAVE;
    float2 xy=w.centre.xy+(g-.5)*2.9;
    float edge=1.-smoothstep(1.15,1.42,max(abs(xy.x-w.centre.x),abs(xy.y-w.centre.y)));
    float3 p=float3(xy,swell(xy,w,lift,rings)*edge);
    float4 c=project(p,s);
    // Kept behind everything solid. Her body decides for itself how much water covers it.
    c.z=c.w*(.9962+.0036*saturate(c.w/14.));
    return {c,p};
}
fragment float4 heaving(Swell i [[stage_in]],constant Shot& s [[buffer(1)]],WATER) {
    float3 ray=i.pos-s.eye.xyz;float dist=length(ray);ray/=dist;
    float2 uv=i.clip.xy/s.dimensions.xy;
    float3 l=water(i.pos,ray,dist,uv,i.clip,1.,s,w,env,depth,portrait,mirror,lift,froth,rings,q);
    return float4(grade(l,uv,s),1./i.clip.w);
}

// Water in the air. Every drop adds its thickness to a buffer, sheets as wide soft patches
// that pull together into beads, all of them drawn out by their speed while the shutter is open.
struct Bead {float4 clip [[position]];float2 xy;float4 body [[flat]];float2 light [[flat]];};
vertex Bead spatter(uint id [[vertex_id]],uint index [[instance_id]],constant Shot& s [[buffer(1)]],
                    const device Drop* drops [[buffer(4)]],depth2d<float> depth [[texture(4)]]) {
    const float2 corner[6]={float2(-1,-1),float2(1,-1),float2(-1,1),float2(-1,1),float2(1,-1),float2(1,1)};
    float2 q=corner[id];
    Drop d=drops[index];
    float t=s.take.x-d.born;
    Bead none={float4(2.,2.,2.,1.),q,float4(0),float2(0)};
    if(t<0.||t>d.life)return none;
    float ex=exp(-t/d.tau),e=(1.-ex)*d.tau;
    float3 v=float3(d.v),p=float3(d.p)+v*e;
    p.z=d.p[2]+(v.z+9.81*d.tau)*e-9.81*d.tau*t;
    v*=ex;v.z-=9.81*d.tau*(1.-ex);
    float seed=fract(index*.61803399);
    // A young sheet is wide and thin. It gathers into ropes and beads as it stretches.
    float torn=smoothstep(.07,.26+.20*seed,t);
    float skin=d.sheet*(1.-torn);
    float wide=mix(d.radius,.015+.013*seed,skin);
    float thick=mix(1.7*d.radius,.0011,skin);
    // Drops finer than a pixel keep their light but not their size.
    float pixel=s.lens.y*4.6/s.dimensions.y;
    float shrink=min(1.,wide/(pixel*.85));
    wide=max(wide,pixel*.85);thick*=shrink*shrink;
    float3x3 camera=basis(s);
    float2 along=(v*camera).xy;float pace=length(along);
    along=pace>.01?along/pace:float2(0,1);
    float reach=wide+pace*.0092+d.sheet*(1.-smoothstep(.25,.62,t))*.012*seed*seed;
    float2 o=float2(-along.y,along.x)*q.x*wide+along*q.y*reach;
    float3 view=(p-s.eye.xyz)*camera;
    // One sample of the sun map is enough for something this small.
#ifdef DUSK
    float3 c=lightClip(p,s).xyz;
#else
    float3 c=lightClip(p).xyz;
#endif
    float lit=depth.sample_compare(pcf,c.xy*float2(.5,-.5)+.5,c.z-.0006,level(0));
    // The cloud of water shades itself: brightest towards the sun, dim on the far side and low down.
    float3 out=(p-float3(2.12,9.45,.22))/float3(.62,.62,.55);
    lit*=.30+.70*smoothstep(-.75,.95,dot(out,sun()));
    p+=camera*float3(o,0);
    float gone=1.-smoothstep(d.life-.03,d.life,t);
    float strength=thick*mix(wide/reach,1.,skin*.75)*gone*smoothstep(-.001,.02,t);
    return {project(p,s),q,float4(strength,view.z,d.froth*mix(1.,1.25,torn),seed),float2(lit,1.-skin)};
}
fragment float4 bead(Bead i [[stage_in]],constant Shot& s [[buffer(1)]],texture2d<float> scene [[texture(0)]]) {
    float r=dot(i.xy,i.xy);
    if(r>1.)discard_fragment();
    // Alpha of the scene is the distance along the lens. Water fades into what it touches.
    float clear=smoothstep(-.02,.04,scene.read(uint2(i.clip.xy)).a-i.body.y);
    float chord=sqrt(1.-r);
    float t=i.body.x*mix((1.-r)*(1.-r)*1.8,chord,i.light.y)*clear;
    return float4(t,t*i.body.z,t*i.light.x,t*i.light.y);
}
// Light through the gathered water: it bends what lies behind it, mirrors the sky at its
// edges, sparkles in the sun and turns white where it is mostly air.
fragment float4 drench(Back i [[stage_in]],constant Shot& s [[buffer(1)]],texture2d<float> scene [[texture(0)]],
                       texture2d<float> film [[texture(1)]],texture2d<float> env [[texture(2)]]) {
    float2 uv=i.xy*float2(.5,-.5)+.5;
    float4 back=scene.read(uint2(i.clip.xy));
    float4 a=film.read(uint2(i.clip.xy));
    float t=a.r;
    if(t<.00003)return back;
    float2 px=1./s.dimensions.xy*max(1.,s.dimensions.y/1080.);
    float2 g=float2(film.sample(tex,uv+float2(px.x,0)).r-film.sample(tex,uv-float2(px.x,0)).r,
                    film.sample(tex,uv-float2(0,px.y)).r-film.sample(tex,uv+float2(0,px.y)).r);
    float2 broad=float2(film.sample(tex,uv+float2(px.x*4.,0)).r-film.sample(tex,uv-float2(px.x*4.,0)).r,
                        film.sample(tex,uv-float2(0,px.y*4.)).r-film.sample(tex,uv+float2(0,px.y*4.)).r);
    // Thickness changes over a couple of millimetres on screen at her distance.
    float metre=back.a>0.?s.lens.y*2.*4.4/1080.:.0022;
    float3x3 camera=basis(s);
    float3 local=normalize(float3(-(g*.75+broad*.16)/(2.*metre),1.));
    float3 n=normalize(camera*float3(local.xy,-local.z));
    float3 ray=normalize(camera*float3(i.xy*float2(s.lens.z,1.)*s.lens.y,1.));
    float lit=a.b/t,froth=a.g/t,loose=a.a/t;
    float amount=1.-exp(-t/.0032);
    float2 bend=float2(local.x/s.lens.z,-local.y)*.055*amount;
    float3 through=scene.sample(tex,uv+bend).rgb*mix(float3(1.),float3(.80,.93,.92),amount);
    float facing=saturate(dot(-ray,n));
    float fres=.03+.80*pow(1.-facing,4.);
    float3 r=reflect(ray,n);
    float3 sky=landscape(env,float3(r.xy,abs(r.z)),3.2)*(.55+.45*smoothstep(-.4,.5,r.z));
    #define FILMED(c) grade(c,uv,s)
    float3 l=mix(through,FILMED(sky),fres*amount);
    // Broken water is full of edges that scatter light. More of it means whiter.
    float white=1.-exp(-t*froth/.0044);
    // Dense froth has no single surface to catch the light.
    n=normalize(mix(n,-ray,.45*white));
    float wrap=saturate(.52+.48*dot(n,sun()));
    float forward=pow(saturate(dot(ray,sun())*.5+.5),3.);
    float3 glow=float3(.84,.89,.90)*(float3(.25,.33,.39)+lit*float3(.80,.69,.52)*(.20+.72*wrap+.30*forward));
    l=mix(l,FILMED(glow),white*.82);
    float spark=pow(saturate(dot(r,sun())),70.)*(.6+2.2*amount)+pow(saturate(dot(r,sun())),9.)*.10*amount;
    l+=lit*float3(1.25,1.10,.84)*spark*(.4+.6*loose);
    float cover=smoothstep(.00003,.00055,t);
    return float4(mix(back.rgb,l,cover),back.a);
}

#ifdef HUT
// How closely the player looks at something, from 0 to 1. Leaning over a counter they look at things of a
// centimetre or two, and so they do at a phone on the wall beside them. A face at arm's length stays as it is.
float minute(float2 uv,float d,constant Shot& s) {
    float2 at=float2(uv.x*2.-1.,1.-uv.y*2.);
    float z=s.eye.z+(basis(s)*float3(at*float2(s.lens.z,1.)*s.lens.y,1.)).z*d;
    return 1.-smoothstep(.50,z<1.10&&z>.98?1.35:.72,d);
}
#endif
// Contact shading. Compare nearby distances with the plane through a pixel. Gives the share of them that
// touch it, the inverse distance of the pixel itself and how that changes to the right and downwards.
float4 touched(depth2d<float> depth,float2 uv,float here,float turn,float stretch,float count,constant Shot& s) {
    #define FAR(at) (1.-depth.sample(nearest,at))
    float2 size=s.dimensions.xy;
    // Inverse distance is linear on screen across any flat surface.
    float fine=1.;
#ifdef HUT
    fine=1.-.74*minute(uv,.043/max(1e-5,here),s);
#endif
    float reach=.17*fine*here/(.043*s.lens.y*2.);
    float2 slope=0.;
    for(float step:{1.,max(1.,floor(reach*size.y*.14))}) {
        float2 px=step/size;
        float r=FAR(uv+float2(px.x,0))-here,l=here-FAR(uv-float2(px.x,0));
        float b=FAR(uv+float2(0,px.y))-here,t=here-FAR(uv-float2(0,px.y));
        float2 found=float2(abs(r)<abs(l)?r:l,abs(b)<abs(t)?b:t)/step;
        // Two centimetres away the facets of a mesh even out. An edge keeps the nearest pixels.
        slope=step>1.?mix(found,slope,smoothstep(.09,.16,abs(found-slope)*reach*size.y*.043/(here*here))):found;
    }
    float contact=0.;
    for(int k=0;k<count;k++) {
        float2 o=spiral(k,count,turn)*reach*stretch;o.x/=s.lens.z;
        float plane=.043/max(1e-5,here+dot(slope,o*size));
        float gap=plane-.043/max(1e-5,FAR(uv+o));
        contact+=smoothstep(.006*fine,.045*fine,gap)*(1.-smoothstep(.10*fine,.34*fine,gap));
    }
    #undef FAR
    return float4(contact/count,here,slope);
}
// Farther off the baked shade does this, and the bends in the sand would show as facets.
// What the player holds is so close that its facets would show. It brings its own shade.
bool touchable(float here,float d,constant Shot& s) {
    return (s.performance.w<=0. || d>.79-.30*s.performance.w) && here>.0045;
}
#ifdef DUSK
// At dusk there is hardly any other shade, and single samples would show as grain on skin and cloth. So
// every fourth pixel is done with care. Sixteen neighbours never look in the same directions, and
// finishLens takes the mean of all sixteen, which leaves no pattern to see.
fragment float4 touch(Back i [[stage_in]],constant Shot& s [[buffer(1)]],depth2d<float> depth [[texture(1)]]) {
    uint2 at=uint2(i.clip.xy);
    uint2 pixel=min(at*2,uint2(s.dimensions.xy)-1);
    float here=1.-depth.read(pixel);
    if(!touchable(here,.043/max(1e-5,here),s))return float4(0.,here,0.,0.);
    uint odd=at.x^at.y,place=(odd&1)<<3|(at.y&1)<<2|(odd&2)|(at.y&2)>>1;
    return touched(depth,(float2(pixel)+.5)/s.dimensions.xy,here,(place+.5)/16.,.86+.28*((place*5+3)%16+.5)/16.,16.,s);
}
// The mean of the sixteen around a pixel, as far as they lie on the same surface.
float together(texture2d<float> touches,uint2 pixel,float here) {
    int2 first=int2(pixel>>1)-1,last=int2(touches.get_width(),touches.get_height())-1;
    float sum=0.,all=0.;
    for(int y=0;y<4;y++)for(int x=0;x<4;x++) {
        int2 at=clamp(first+int2(x,y),int2(0),last);
        float4 t=touches.read(uint2(at));
        float apart=abs(t.y+dot(t.zw,float2(int2(pixel)-at*2))-here)*.043/(here*here);
        float w=saturate(1.-apart*32.)+.002;
        sum+=t.x*w;all+=w;
    }
    return sum/all;
}
#endif
// Small circle of confusion in the distance and a little halation from sunlit surfaces.
fragment float4 finishLens(Back i [[stage_in]],constant Shot& s [[buffer(1)]],
#ifdef DUSK
                           texture2d<float> touches [[texture(2)]],
#endif
                           texture2d<float> image [[texture(0)]],depth2d<float> depth [[texture(1)]]) {
    float2 uv=i.xy*float2(.5,-.5)+.5;
    float2 size=s.dimensions.xy;
    float d=image.read(uint2(i.clip.xy)).a;
    float contact=0.;
    float here=1.-depth.sample(nearest,uv);
#ifdef HUT
    float jump=fwidth(here);
#endif
    if(s.dimensions.w>.5 && touchable(here,d,s)) {
        // Those in Near.metal are told by a distance two per cent too long.
        float close=smoothstep(1.006,1.014,d*here/.043);
#ifdef HUT
        // On an edge a pixel holds two distances and tells nothing. There its neighbours do.
        if(close<1.&&(abs(d*here/.043-1.)>.0006||jump>here*.006)) {
            float beside=0.;
            for(int2 o:{int2(2,0),int2(-2,0),int2(0,2),int2(0,-2)}) {
                uint2 at=uint2(clamp(int2(i.clip.xy)+o,int2(0),int2(size)-1));
                float there=1.-depth.read(at);
                beside+=step(abs(image.read(at).a*there/.043-1.02),.004)*step(abs(there-here),here*.12);
            }
            close=max(close,step(1.5,beside));
        }
#endif
#ifdef DUSK
        contact=together(touches,uint2(i.clip.xy),here);
#else
        float turn=dither(i.clip.xy)+.13*grain(i.clip.xy),stretch=.86+.28*grain(i.clip.xy+37.);
        contact=touched(depth,uv,here,turn,stretch,20.,s).x;
#endif
#ifdef HUT
        contact*=1.+1.3*minute(uv,d,s)*(1.-close);
#endif
        contact=saturate(contact*1.5-.05)*smoothstep(.0045,.0065,here);
        // Those in Near.metal bring most of their own.
        contact*=1.-.75*close;
        // Nothing below the lake surface touches anything.
        float3x3 camera=basis(s);
        float3 ray=camera*float3(i.xy*float2(s.lens.z,1.)*s.lens.y,1.);
        contact*=smoothstep(.0,.03,s.eye.z+ray.z*d);
    }
    float focus=mix(3.,5.,smoothstep(.0,4.,s.eye.x));
#ifdef DUSK
    // People stand close to the player and talk. A face at arm's length is sharp.
#ifdef HUT
    // So is what lies on a counter they lean over.
    float close=smoothstep(.14,.32,d);
#else
    float close=smoothstep(.20,.50,d);
#endif
#else
    // On Saturday we lean far enough in to see the rope and speak to Elin at arm's length.
    float close=s.hour.z>.5?smoothstep(.14,.43,d):smoothstep(.50,1.35,d);
#endif
#ifdef WHITE
    // In white light the lens is stopped down and holds the far shore, too.
    focus=16.;
#endif
    float circle=max(smoothstep(focus+1.,focus+15.,d),6.*(1.-close)*(1.-s.performance.w));
    if(s.hour.z>.5) {
        float nearPier=1.-smoothstep(1.2,3.8,abs(s.eye.y-5.8));
        float nearCounter=1.-smoothstep(.28,1.27,length(s.eye.xy-float2(-7.49,-4.14)));
        circle=max(circle,2.1*max(nearPier,nearCounter)*smoothstep(2.45,5.2,d));
    }
    // While the player holds something up, what lies behind it is softer.
    circle=max(circle,2.6*s.performance.w*smoothstep(.75,2.6,d));
    float2 texel=1./size;
    float2 scale=texel*(.61+size.y*(.00036+.00125*circle));
    float3 c=image.sample(tex,uv).rgb;
    float3 sum=0.,hot=0.;
    for(int k=0;k<8;k++) {
        float angle=k*2.39996;
        float2 offset=float2(cos(angle),sin(angle))*sqrt(float(k+1)*.125);
        float4 found=image.sample(tex,uv+offset*scale);
        float3 sample=s.performance.w>0.&&found.a<d*.7?c:found.rgb;
        sum+=sample*sample;
        float3 wide=image.sample(tex,uv+offset*texel*(.009*size.y)).rgb;
        hot+=min(max(wide-.636,0.),1.4);
    }
    c=sqrt(mix(c*c,sum*.125,min(1.,.54+.35*circle)));
#ifdef DUSK
    // Close by, a cheek or a neck is round enough to shade itself.
    contact*=mix(.60,1.,smoothstep(.9,2.6,d));
    c*=1.-float3(.60,.58,.54)*contact;
#ifdef WHITE
    c+=hot*.030;
#else
    c+=hot*.060*float3(1.,.800,.560);
#endif
    if(s.torch.w>0.) {
        // The lamp itself, if nothing stands before it.
        float3 to=(s.torch.xyz-s.eye.xyz)*basis(s);
        if(to.z>.3) {
            float2 at=to.xy/(to.z*s.lens.y*float2(s.lens.z,1.));
            float free=0.;
            for(int k=0;k<6;k++) {
                float2 q=(at+spiral(k,6.,.0)*float2(1./s.lens.z,1.)*.05/(to.z*s.lens.y))*float2(.5,-.5)+.5;
                free+=image.sample(nearest,q).a>to.z-.30?1.:0.;
            }
            float2 off=(i.xy-at)*float2(s.lens.z,1.)*to.z*s.lens.y;
            float r=length(off),towards=saturate(dot(normalize(s.beam.xyz-s.torch.xyz),normalize(s.eye.xyz-s.torch.xyz)));
            float power=(.35+.65*towards+2.*pow(towards,24.))*free/6.;
            float disc=max(.022,to.z*s.lens.y*2.2/size.y);
            c+=float3(.86,.95,1.)*power*(2.2*(1.-smoothstep(disc*.7,disc*1.3,r))+.30*exp(-r/.07)+.07*exp(-r/.30));
        }
    }
#else
    c*=1.-float3(.44,.50,.52)*contact;
    c+=hot*.043*float3(1.,.876,.675);
#endif
    float l=dot(c,float3(.219,.698,.083));
    float3 cool=float3(.006,.026,.034);
    // Roll bright values off like film before the contrast curve.
    c=select(c,.80+.22*(1.-exp(-(c-.80)/.22)),c>.80);
#ifdef DUSK
#ifdef WHITE
    c=mix(c,c*c*(3.-2.*c),.22);
    c+=float3(.008,.012,.012)*(1.-l)+float3(.008,.006,.0)*smoothstep(.40,.90,l);
#else
    c=mix(c,c*c*(3.-2.*c),.16);
    c+=float3(.004,.012,.026)*(1.-l)+float3(.022,.012,.004)*smoothstep(.40,.90,l);
#endif
#else
    c=mix(c,c*c*(3.-2.*c),.236);
    c+=cool*(1.-l)+float3(.084,.044,.008)*smoothstep(.33,.86,l);
#endif
    c*=1.-.114*smoothstep(.22,.685,length(uv-.5));
    float grain=hash(floor(i.clip.xy)+floor(s.lens.w*24))-.5;
    return float4(saturate(c+grain*.021),1);
}

