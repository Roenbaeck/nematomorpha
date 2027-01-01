// Somebody at the distance of a conversation. Compiled together with Lake.metal, whose sun, sky, lamps and
// shadows it uses. Tools/Near/pack.py writes the points, Near.swift draws them.
namespace near {
// A place on cloth or on the sheet of the skin, the square root of the colour with the kind behind it, and
// in extra how much of its surroundings a point sees, then the distance to a hem and to a seam. On the head
// extra goes on with what the point sees when the eyes are closed. The rest of it and shut are its direction then.
// On other skin the second, and on cloth the fourth, is what the point sees when a shirt or a blanket is off.
struct Point {packed_float3 p;uint n;uchar4 weight,joint;short2 st;uchar4 colour,extra;ushort morph,shut;};
struct Hair {packed_short3 p;ushort morph;packed_char3 out;uchar open;uchar width,flags,tone,seed;};
struct Moment {
    float4 face[3];  // the weights of the eleven expressions
    float4 eye[2];   // the middle of each eye at rest, and how far it is turned aside
    float4 head;     // the joint of the head at rest, and how far the eyes are raised
    float4 fall;     // which way the ends of the hair fall when the head bends, in metres
    float4 more;     // how much wider the hairs are drawn, where their last group begins, how much of it shows, and 1 for somebody undressed for swimming
    float4 wet;      // how high up they are wet in metres above the soles, and how wet the hair is
    float4 iris[2];  // the colour of the eyes at the pupil and at the rim
    float4 hair[2],brow[2];  // the darkest hair and the lightest, on the head and on the face
};
enum Kind {head,arm,stripes,apron,trousers,leather,wool,button,tape,eye,tooth,tongue,swim,jersey,fleece,uniform_,vest,reflective,rubber,metal_,glass,print_};
bool isSewn(int k) {return (k>=stripes&&k<=tape)||k>=swim;}
struct Lit {
    float4 clip [[position]];
    float3 pos [[centroid_perspective]],n [[centroid_perspective]],rest [[centroid_perspective]],albedo [[centroid_perspective]];
    float2 st [[centroid_perspective]];
    float3 extra [[centroid_perspective]];
    int kind [[flat]];
};
// A point of a hair in the picture: where it is, how far its edge lies from it, and the light it sends to the lens.
struct Spun {float4 clip;packed_float3 light;float cover;float2 edge;float seed,room;};
struct Strand {float4 clip [[position]];float3 light [[centroid_perspective]];float cover [[centroid_perspective]];float seed [[flat]];};
constexpr sampler fine(filter::linear,mip_filter::linear,max_anisotropy(4),address::clamp_to_edge);
float3 moved(float3 p,uint m,constant Moment& now,device const packed_short3* morphs) {
    if(m==65535u)return p;
    for(uint i=0;i<11;i++) {
        float w=now.face[i>>2][i&3];
        if(abs(w)>.001)p+=float3(short3(morphs[m*11+i]))*(w*.06/32767.);
    }
    return p;
}
float3 unfolded(float2 q) {
    float3 n=float3(q,1.-abs(q.x)-abs(q.y));
    if(n.z<0.)n.xy=(1.-abs(n.yx))*select(float2(-1),float2(1),n.xy>=0.);
    return normalize(n);
}
// The kiosk's own axes: x to the south, y out through the hatch, z up from its yard. Lake.metal has the same.
float3 stall(float3 p) {
#ifdef WHITE
    return float3(0.,-1000.,0.);
#endif
    float2 d=p.xy-float2(-9.2,-4.5);
    return float3(d.x*.20791-d.y*.97815,d.x*.97815+d.y*.20791,p.z-.62);
}
float3 stalled(float3 n) {return float3(n.x*.20791-n.y*.97815,n.x*.97815+n.y*.20791,n.z);}
float3 worldly(float3 m) {return float3(m.x*.20791+m.y*.97815,-m.x*.97815+m.y*.20791,m.z);}
constant float3 OPEN[2]={{-1.27,.03,1.06},{1.27,.03,2.34}};
// How much of what a surface sees is the open hatch, from its four corners.
float window(float3 q,float3 m) {
    float3 a=normalize(float3(OPEN[0].x,.03,OPEN[0].z)-q),b=normalize(float3(OPEN[1].x,.03,OPEN[0].z)-q),
           c=normalize(float3(OPEN[1].x,.03,OPEN[1].z)-q),d=normalize(float3(OPEN[0].x,.03,OPEN[1].z)-q);
    #define EDGE(u,v) (cross(u,v)*(acos(clamp(dot(u,v),-.9999,.9999))/max(length(cross(u,v)),1e-4)))
    float3 f=(EDGE(a,b)+EDGE(b,c)+EDGE(c,d)+EDGE(d,a))*.1591549;
    #undef EDGE
    float whole=length(f);
    if(whole<1e-4)return 0.;
    // The part of it below the horizon of the surface is left out.
    float up=abs(dot(f,m))*(dot(f,normalize(float3(0,.03,1.7)-q))*dot(f,m)>0.?1.:-1.);
    return max(0.,(whole*whole+up)/(whole+1.));
}
// Where a ray from a place inside or before the kiosk passes the opening. soft is how wide the ray has become.
float through(float3 q,float3 d,float soft) {
    float t=(.03-q.y)/(abs(d.y)<1e-4?1e-4:d.y);
    if(t<=0.)return 0.;
    float2 at=q.xz+d.xz*t;float w=.012+soft*t;
    float2 low=smoothstep(-w,w,at-OPEN[0].xz),high=smoothstep(-w,w,OPEN[1].xz-at);
    return low.x*low.y*high.x*high.y;
}
// 1 inside the kiosk, 0 outside.
float indoors(float3 q) {return smoothstep(.10,.03,q.y)*step(max(abs(q.x)-2.4,abs(q.y+1.7)-1.9),0.);}
#ifdef DUSK
// One of the two lamps: the way to it, and what of its light gets here past the opening and the counter.
float lamp(int k,float3 q,thread float3& d) {
    float3 to=LAMPS[k]-q;float r2=dot(to,to),r=sqrt(r2);to/=r;
    // Whoever stands beside the kiosk has its wall between them and the lamps.
    float open=indoors(q);
    if(q.y>.02) {
        open=through(q,to,.05);
        if(q.y>.5)open*=smoothstep(-.06,.06,q.z+to.z*((q.y-.5)/max(.01,-to.y))-1.045);
    }
    d=worldly(to);
    return open*smoothstep(-.02,.16,to.z)*26./(r2+2.)*smoothstep(11.,7.,q.y);
}
#endif
// All that falls on a surface from around it, without the sun and the lamps.
float3 around(float3 n,float3 p,float ao) {
    float3 q=stall(p);float in=indoors(q);
#ifdef HUT
    // skylight() knows this room.
    float3 l=skylight(n,p)*1.18;
#elif defined(DUSK)
    float3 l=skylight(n,p)*1.18*mix(1.,.35,in);
#else
    float3 l=surround(n,p);
    if(in>0.) {
        // A dark room with one bright side: the yard in morning light, and the sunlit counter below it.
        float3 m=stalled(n);
        float3 day=float3(.74,.765,.775)*window(q,m);
        float3 room=float3(.052,.054,.055)+float3(.070,.050,.032)*saturate(.35+.65*m.y-.55*m.z)*exp(-max(0.,-q.y-.5)*1.1);
        l=mix(l,day+room,in);
    }
#endif
    return l*ao;
}
// What a surface mirrors. blur is 0 for glass and 1 for skin.
float3 seen(texture2d<float> env,float3 p,float3 d,float blur) {
    float3 q=stall(p),m=stalled(d);float in=indoors(q);
    float3 sky=mirrorSky(env,d,mix(1.2,5.8,blur));
    float hole=through(q,m,.02+.45*blur);
#ifdef HUT
    // From inside only the hatch is bright.
    if(in>0.)sky=mix(sky,mix(float3(.105,.104,.098),sky,hole),in);
#elif defined(DUSK)
    if(q.y>0.&&q.y<9.&&m.y<0.) {
        // The kiosk itself, a lit room behind dark red boards.
        float t=-q.y/m.y;float2 at=q.xz+m.xz*t;
        float wall=smoothstep(2.9,2.5,abs(at.x))*smoothstep(3.1,2.7,at.y);
        sky=mix(sky,mix(float3(.030,.013,.011),LAMPLIGHT*.62,hole),wall*smoothstep(9.,6.,q.y));
    }
#else
    if(in>0.)sky=mix(sky,mix(float3(.026,.027,.027),sky*1.5+.22,hole),in);
#endif
    return sky;
}
// How much of it a surface returns, over a whole lobe.
float gleam(float f0,float rough,float nv) {
    float4 r=rough*float4(-1,-.0275,-.572,.022)+float4(1,.0425,1.04,-.04);
    float a=min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y;
    return f0*(-1.04*a+r.z)+1.04*a+r.w;
}
float lobe(float3 n,float3 l,float3 v,float rough,float f0) {
    float nl=saturate(dot(n,l)),nv=saturate(dot(n,v))+.02;
    float3 h=normalize(l+v);
    float nh=saturate(dot(n,h)),a2=rough*rough*rough*rough,d=nh*nh*(a2-1.)+1.;
    float k=rough*rough*.5;
    float see=.25/((nl*(1.-k)+k)*(nv*(1.-k)+k));
    return nl*see*a2/(M_PI_F*d*d+1e-5)*(f0+(1.-f0)*pow(1.-saturate(dot(v,h)),5.));
}
// A distance that is two per cent too long tells finishLens that the shade where things touch is there already.
float4 kept(float3 rgb,float4 clip,constant Shot& s) {
    float4 c=record(rgb,clip,s);
    return float4(c.rgb,s.take.w<1.5?c.a:c.a*1.02);
}
float3 bumped(float3 n,float3 p,float height) {
    float3 dx=dfdx(p),dy=dfdy(p),a=cross(dy,n),b=cross(n,dx);
    float d=dot(dx,a);
    float3 slope=dfdx(height)*a+dfdy(height)*b;
    // At the rim of a triangle two pixels can stand almost on the same place. Then the slope means nothing.
    float steep=length(slope),most=.9*abs(d);
    return normalize(abs(d)*n-sign(d)*slope*min(1.,most/max(steep,1e-12)));
}
struct Air {float cast,lamps;float3 v;};
// Light on something that lets it in a little way. red, green and blue each see their own surface: red light
// has gone farther under the skin and knows less of its small folds. round is how far light creeps round an edge.
// What comes from the lamps goes into warm, by itself.
float3 fallen(float3 n,float3 m,float3 round,float3 p,float ao,Air air,thread float3& warm) {
    float3 key=saturate((float3(dot(n,sun()),mix(dot(n,sun()),dot(m,sun()),.65),dot(m,sun()))+round)/(1.+round));
    float3 l=SUNLIGHT*key*pow(float3(air.cast),float3(.70,.92,1.));
#ifdef HUT
    // Pale walls and a white sky fill them, without a colour of their own.
    float3 shade=pow(float3(ao),float3(.66,.70,.72));
#elif defined(DUSK)
    // Under an open evening sky there is no warm wall whose light could fill the hollows.
    float3 shade=pow(float3(ao),float3(.86,1.,1.05));
#else
    float3 shade=pow(float3(ao),float3(.72,1.,1.12));
#endif
    float3 a=around(n,p,1.),b=around(m,p,1.);
    warm=0.;
    l+=float3(a.r,mix(a.g,b.g,.65),b.b)*shade;
#ifdef DUSK
#ifdef WHITE
    return l*mix(.55,1.,max(air.cast,roofed(p,n)));
#endif
    l*=mix(.55,1.,air.cast);
    float3 q=stall(p),e=0.;
    for(int k=0;k<2;k++) {
        float3 d;float power=lamp(k,q,d);
        e+=power*pow(saturate((float3(dot(n,d),mix(dot(n,d),dot(m,d),.65),dot(m,d))+round)/(1.+round)),float3(1.15));
    }
    e*=pow(float3(air.lamps),float3(.75,.95,1.));
    // The lit room behind them is wide and soft.
    float room=window(q,stalled(normalize(n+m)))*(q.y>0.?1.:0.)*mix(air.lamps,1.,.4);
    e=LAMPLIGHT*(e/(1.+.20*e))+LAMPLIGHT*room*1.25;
    warm=e*mix(shade,float3(1.),.45);
#endif
    return l;
}
float3 fallen(float3 n,float3 m,float3 round,float3 p,float ao,Air air) {
    float3 warm,l=fallen(n,m,round,p,ao,air,warm);
    return l+warm;
}
// Light thrown back at the surface itself.
float3 glint(float3 m,float3 p,float rough,float f0,Air air) {
    float3 l=SUNLIGHT*3.1*lobe(m,sun(),air.v,rough,f0)*air.cast;
#ifdef DUSK
    l*=.25;
#ifdef WHITE
    return l;
#endif
    float3 q=stall(p);
    for(int k=0;k<2;k++) {
        float3 d;float power=lamp(k,q,d);
        l+=LAMPLIGHT*(power/(1.+.12*power))*3.*lobe(m,d,air.v,max(rough,.16),f0)*air.lamps;
    }
#endif
    return l;
}
#define DASH(d,w) (1.-smoothstep((w)-px*.55,(w)+px*.75,abs(d)))
// How wet a place is, 0 to 1. The edge wanders with the cloth.
float soaked(float3 rest,constant Moment& now) {
    if(now.wet.x<=0.)return 0.;
    float edge=.05*(noise(float2(rest.x*19.+rest.y*23.,rest.z*7.))-.5)+.02*(noise(rest.xz*90.)-.5);
    return smoothstep(.022,-.012,rest.z-now.wet.x-edge);
}
float3 cloth(Lit i,constant Shot& s,constant Moment& now,float3 n,bool inside,float ao,Air air,texture2d<float> env) {
    float2 st=i.st;
    float3 base=i.albedo;
    float2 sx=dfdx(st),sy=dfdy(st);
    float px=max(max(length(sx),length(sy)),.00004);
    #define CLEAR(size) saturate(1.7-px*2.2/(size))
    float hem=i.extra.y*.08,seam=i.extra.z*.08;
    float height=0.,rough=.82,sheen=.6,f0=.022;
    float3 round=.12;
    float stitch=0.,groove=0.;
    float run=sin((st.x+st.y)*2.*M_PI_F/.0030);
    float dash=mix(.62,smoothstep(-.45,.15,run),CLEAR(.0022));
    // Soft, uneven wear, and slubs along the threads.
    float worn=noise(st*float2(37.,29.))*.5+noise(st*float2(9.,7.)+3.)*.5-.5;
    if(i.kind==stripes) {
        // Blue stripes on white, a broad one and a thin one, woven in with coloured yarn.
        float wave=.0002*(noise(float2(st.x*70.,st.y*160.))-.5);
        float f=(fract(st.x/.0145)-.5)*.0145+wave,far=smoothstep(.0028,.0075,px);
        float broad=mix(DASH(f,.0030),.41,far),thin=mix(DASH(abs(f)-.0058,.0004),.11,far);
        float ink=saturate(broad+thin*.7);
        float yarn=noise(float2(st.x*3400.,st.y*260.))*CLEAR(.00035);
        base*=mix(float3(1.),float3(.145,.275,.52)*(1.+.35*(yarn-.5)),ink*.86);
        float weave=sin(st.x*2.*M_PI_F/.00055)*sin(st.y*2.*M_PI_F/.00055)*CLEAR(.0006);
        height=weave*.00004+noise(st*float2(900.,260.))*.00005*CLEAR(.0014)+worn*.00022;
        base*=1.+.05*weave+.10*worn;
        round=.20;
        stitch=max(DASH(hem-.0052,.00034),DASH(seam-.0022,.00034))*dash*.55;
        groove=max(DASH(seam,.00055)*.60,.25*DASH(hem-.0056,.0006));
        height-=(DASH(seam,.0011)+.5*DASH(hem-.0052,.0008)*dash)*.00016;
    } else if(i.kind==apron||i.kind==trousers||i.kind==tape) {
        // Twill: steep ribs across the threads.
        float pitch=i.kind==trousers?.0009:.0012;
        float rib=sin((st.x+st.y*.55)*2.*M_PI_F/pitch)*CLEAR(pitch*.9);
        float slub=noise(float2(st.x*420.,st.y*75.))*.6+noise(float2(st.x*90.,st.y*520.))*.4-.5;
        base*=(1.+.12*rib+.16*slub*CLEAR(.004))*(1.+.22*worn);
        height=rib*.00006+slub*.00006+worn*.0003;
        rough=.74;sheen=1.1;round=.08;
        if(i.kind==apron||i.kind==tape) {
            float at=i.kind==apron?.0115:.0022;
            float row=max(DASH(hem-at,.00042),max(DASH(seam-.0020,.00042),DASH(seam-.0072,.00042)));
            stitch=row*dash;
            groove=DASH(seam,.0006)*.55;
            height-=(DASH(hem-at,.0011)*.6+DASH(seam-.0020,.0011)*.5+DASH(seam,.0010))*.00022;
            // The fold of a hem lies a little higher.
            height+=.00030*smoothstep(at+.0020,at,hem)*step(i.kind==tape?1.:0.,.5);
            base=mix(base,base*1.9+.012,stitch*.75);stitch=0.;
        }
    } else if(i.kind==swim) {
        // A smooth, elastic knit with two rows of stitches along every edge.
        float knit=sin(st.x*2.*M_PI_F/.00062)*sin(st.y*2.*M_PI_F/.00048)*CLEAR(.0007);
        float wet=soaked(i.rest,now);
        base*=(1.+.10*knit)*(1.+.14*worn);
        height=knit*.00002+worn*.00010+noise(st*float2(260.,190.))*.00003;
        float row=max(DASH(hem-.0062,.0003),DASH(hem-.0092,.0003))*dash;
        height-=(row*.6+DASH(seam,.0009)+.4*DASH(hem-.0077,.0030))*.00014;
        groove=max(DASH(seam,.0005)*.6,row*.35);
        base*=mix(1.,.50,wet);
        rough=mix(.52,.30,wet);f0=.030;sheen=mix(.9,.35,wet);round=.06;
    } else if(i.kind==jersey) {
        // A T-shirt: fine ribs of knitting, and yarn that is a little uneven.
        float rib=sin(st.x*2.*M_PI_F/.00085),loop=rib*sin(st.y*2.*M_PI_F/.00070+rib)*CLEAR(.0009);
        float slub=noise(float2(st.x*1300.,st.y*60.))*.5+noise(float2(st.x*160.,st.y*820.))*.5-.5;
        float wet=soaked(i.rest,now);
        base*=(1.+.07*loop+.10*slub*CLEAR(.0016))*(1.+.15*worn);
        height=loop*.00003+slub*.00005*CLEAR(.002)+worn*.00030;
        float row=max(DASH(hem-.0150,.00034),DASH(hem-.0186,.00034))*dash;
        height-=(row*.5+DASH(seam,.0011))*.00020;
        groove=max(DASH(seam,.0006)*.55,row*.22);
        base*=mix(1.,.46,wet);
        rough=mix(.86,.36,wet);sheen=mix(.8,.2,wet);round=.17;
    } else if(i.kind==fleece) {
        // A felted woollen blanket. Loose fibres catch the light, and its edge is sewn over with thick yarn.
        float tuft=noise(st*float2(240.,170.))*.6+noise(st*float2(700.,520.))*.4*CLEAR(.0018)-.5*mix(.6,1.,CLEAR(.0018));
        float hairs_=(noise(float2(st.x*1900.+st.y*600.,st.y*260.))-.5)*CLEAR(.0010);
        base*=(1.+.34*tuft+.30*hairs_)*(1.+.24*worn);
        height=tuft*.00042+hairs_*.00012+worn*.0006;
        rough=1.;f0=.012;sheen=2.0;round=.24;
        float whip=smoothstep(.0085,.0070,hem)*(.55+.45*sin(st.y*2.*M_PI_F/.0062+st.x*2.*M_PI_F/.0062));
        height+=whip*.0006*CLEAR(.004);groove=DASH(hem-.0085,.0008)*.45;
    } else if(i.kind==uniform_) {
        // A close twill with a little sheen.
        float rib=sin((st.x+st.y*.7)*2.*M_PI_F/.00080)*CLEAR(.0008);
        float slub=noise(float2(st.x*520.,st.y*90.))*.5+noise(float2(st.x*110.,st.y*640.))*.5-.5;
        base*=(1.+.10*rib+.12*slub*CLEAR(.003))*(1.+.20*worn);
        height=rib*.00004+slub*.00005+worn*.00028;
        rough=.68;sheen=1.0;round=.07;
        float row=max(DASH(hem-.0022,.00034),max(DASH(seam-.0016,.00034),DASH(seam-.0064,.00034)));
        groove=max(DASH(seam,.00055)*.6,row*dash*.25);
        height-=(DASH(seam,.0010)+row*dash*.5)*.00020;
        base=mix(base,base*1.7+.006,row*dash*.5);
    } else if(i.kind==vest) {
        // Fluorescent mesh: small holes in rows, and colour that is brighter than the light on it.
        float2 cell=float2(st.x/.0021+.5*floor(st.y/.0018),st.y/.0018),at=fract(cell)-.5;
        float hole=mix(.20,1.-smoothstep(.16,.30,length(at)),CLEAR(.00125));
        float knit=sin(st.x*2.*M_PI_F/.00070)*CLEAR(.0008);
        base*=(1.-.45*hole+.05*knit)*(1.+.08*worn);
        height=-hole*.00020+knit*.00002+worn*.00022;
        rough=.50;f0=.035;sheen=.5;round=.16;
        float row=max(DASH(hem-.0024,.00036),DASH(seam-.0024,.00036))*dash;
        groove=max(DASH(seam,.0006)*.5,row*.25);height-=(DASH(seam,.0010)+row*.5)*.00020;
    } else if(i.kind==reflective) {
        // A silver band. Under its clear face lie rows of tiny diamonds.
        float2 cell=float2(st.x+st.y,st.x-st.y)/.0046,at=abs(fract(cell)-.5);
        float net=smoothstep(.44,.49,max(at.x,at.y))*CLEAR(.0030);
        base*=(1.-.22*net)*(1.+.10*worn);
        height=net*.00005+worn*.00016;
        rough=.36;f0=.10;sheen=.2;round=.04;
        float row=DASH(hem-.0024,.00036)*dash;groove=row*.35;height-=row*.00012;
    } else if(i.kind==rubber) {
        height=noise(st*1400.)*.00003*CLEAR(.0012);rough=.40;f0=.042;sheen=.15;round=.03;
        base*=.92+.16*noise(st*300.);
    } else if(i.kind==metal_) {
        height=noise(float2(st.x*2600.,st.y*160.))*.00001*CLEAR(.0008);rough=.26;f0=.55;sheen=0.;round=0.;base*=.30;
    } else if(i.kind==glass) {
        rough=.07;f0=.045;sheen=0.;round=0.;
    } else if(i.kind==print_) {
        rough=.62;f0=.035;sheen=.2;round=.05;
        base*=.95+.10*noise(st*900.);
    } else if(i.kind==leather) {
        height=noise(st*700.)*.00006;rough=.42;f0=.045;sheen=.1;
        base*=.85+.3*noise(st*160.);
    } else if(i.kind==wool) {
        height=sin(st.x*2.*M_PI_F/.0022)*.0001*CLEAR(.002);rough=.9;
    } else {
        // Buttons.
        rough=.24;f0=.05;sheen=0.;
        base*=.92+.16*noise(i.rest.xz*900.);
    }
    base=mix(base,float3(.66,.67,.68),stitch);
    base*=1.-.55*groove;ao*=1.-.35*groove;
    // The edge of a piece shades what it lies on. The points know that only roughly.
    float3 m=bumped(n,i.pos,height);
    if(inside) {ao*=.45;base*=.9;}
    float nv=saturate(dot(m,air.v));
    float3 l=base*fallen(n,m,round,i.pos,ao,air);
    // Between the folds light goes to and fro and takes the colour of the cloth.
    l*=mix(sqrt(max(base,.001))*1.25+.10,float3(1.),smoothstep(0.,.80,ao));
    float edge=pow(1.-nv,3.5);
    l+=(base*.7+.010)*edge*sheen*(around(m,i.pos,ao)+SUNLIGHT*.3*air.cast*saturate(dot(m,sun())+.3));
    l+=glint(m,i.pos,rough,f0,air)*(.4+.6*ao);
    l+=seen(env,i.pos,reflect(-air.v,m),saturate(rough*1.15))*gleam(f0,rough,nv)*ao*ao*.8;
    if(i.kind==vest)l+=base*float3(.06,.13,.00)*around(m,i.pos,ao).b*2.;
    if(i.kind==reflective) {
        // It throws light back to where it came from: some of the sky behind the player, and most of a torch.
#ifdef DUSK
        l+=base*(.10+.22*nv)*float3(.80,.90,1.)*ao;
#else
        l+=base*(.20+.40*nv)*float3(.86,.93,1.)*ao;
#endif
    }
    return l;
    #undef CLEAR
}
#undef DASH
// The sheet of the skin: the face above the hands, with the relief as its fourth channel.
constant float FACE=1200./1570.;
constant float4 HANDS=float4(.355,.795,.770,.995);
float3 skin(Lit i,constant Shot& s,constant Moment& now,float3 n,float ao,Air air,texture2d<float> env,texture2d<float> atlas,
            texture2d<float> photo) {
    float3 base=i.albedo,m=n;
    float2 q=float2(i.rest.x+i.rest.y*.6,i.rest.z);
    float rough=.46,oil=1.;
    // What is finer than a pixel only flickers.
    float px=length(fwidth(i.rest)),close=1.-smoothstep(.00012,.00034,px),near=1.-smoothstep(.0004,.0010,px);
    if(i.kind==head) {
        // The sheet covers head and throat. The neck below it has its colour from the points.
        float2 on=i.st*2.,rim=min(on,1.-on);
        float in=smoothstep(.004,.05,min(rim.x,rim.y));
        float4 sheet=atlas.sample(fine,clamp(on,.002,.998)*float2(1,FACE));
        base=mix(base,pow(sheet.rgb,float3(2.2)),in);
        float relief=mix(.62,sheet.a,in);
        // Pores between the points of the sheet.
        float pore=(noise(q*2100.)*.6+noise(q*float2(3300.,3100.)+7.)*.4-.5)*close;
        m=bumped(n,i.pos,relief*.0013+pore*.00004);
        base*=1.+pore*float3(.05,.08,.08);
        rough=mix(.56,.43,smoothstep(.45,.72,relief));
        oil=.62+.6*smoothstep(.5,.75,relief);
    } else {
        float2 on=(i.st-HANDS.xy)/(HANDS.zw-HANDS.xy),uv=clamp(on,.002,.998)*float2(1,1.-FACE)+float2(0,FACE);
        float3 c=pow(photo.sample(tex,i.st).rgb,float3(2.2)),wide=pow(photo.sample(tex,i.st,level(4.)).rgb,float3(2.2));
        float4 sheet=atlas.sample(fine,uv);
        float3 hand=pow(sheet.rgb,float3(2.2));
        float relief=sheet.a;
        // No triangle lies on both sides of the edge of the hands.
        bool in=all(on>=0.)&&all(on<=1.);
        base=in?hand:base*clamp(c/max(wide,.02),.72,1.2);
        m=bumped(n,i.pos,noise(q*1500.)*.00005*close+noise(q*float2(620.,700.))*.00009*near+(in?relief*.0013:noise(q*95.)*.0004));
        // Towards the shoulders it goes over into the skin of the neck.
        float high=smoothstep(1.15,1.38,i.rest.z);
        rough=mix(.50,.47,high);oil=mix(.75,.90,high);
    }
    base*=1.+float3(.03,-.05,-.06)*(noise(q*38.)*.6+noise(q*120.)*.4-.5);
    // Water on skin is a smooth film with some drops, which dries in patches.
    float wet=soaked(i.rest,now);
    if(wet>0.) {
        wet*=now.wet.z*smoothstep(.18,.55,noise(q*float2(31.,17.))*.7+noise(q*110.)*.3+.12);
        base*=1.-.12*wet;rough*=1.-.38*wet;oil+=1.1*wet;
    }
    float nv=saturate(dot(m,air.v));
    float3 warm,l=base*fallen(n,m,float3(.34,.17,.10),i.pos,ao,air,warm);
    // Light that has gone round inside comes out red, most where little else reaches.
#ifdef DUSK
    l*=mix(float3(1.14,.98,.95),float3(1.),smoothstep(.15,.85,ao));
#else
    l*=mix(float3(1.32,.96,.90),float3(1.),smoothstep(.15,.85,ao));
#endif
    l+=base*float3(.62,.20,.09)*pow(1.-nv,3.)*saturate(.35+dot(-air.v,sun()))*air.cast*SUNLIGHT*.5;
#ifdef DUSK
    // A face keeps some of its warmth, or it would look like chalk under so blue a sky.
#ifdef WHITE
    l=l*float3(1.,.965,.93)+base*float3(.016,.005,.0)*ao;
#else
    l=l*float3(.98,.88,.78)+base*float3(.022,.008,.0)*ao;
#endif
    // The lamps are orange already. More red on top of that, and she would glow.
    l+=base*warm*float3(.94,1.04,1.22);
#else
    // Under the dark roof the light is blue from the lake. It would take the blood out of her face.
    l*=float3(1.01,.90,.83);
#endif
    float3 r=reflect(-air.v,m);
    float3 shine=glint(m,i.pos,rough,.028,air)*.75+glint(m,i.pos,rough*1.5,.028,air)*.5;
    shine+=seen(env,i.pos,r,.82)*gleam(.028,rough,nv)*ao*ao*.85;
    return l+shine*oil;
}
float3 ball(Lit i,constant Shot& s,constant Moment& now,float3 n,float ao,Air air,constant float4x4& joint,texture2d<float> env) {
    int side=i.extra.y>.5;
    float turn=now.eye[side].w,lift=now.head.w;
    float3 gaze=float3(sin(turn)*cos(lift),-cos(turn)*cos(lift),sin(lift));
    float3 across=normalize(cross(float3(0,0,1),-gaze)),up=cross(-gaze,across);
    float3 d=normalize(i.rest-now.eye[side].xyz);
    float along=dot(d,gaze);
    float3 off=(d-gaze*along)/.445;
    float r=along>0.?length(off):9.,soft=clamp(fwidth(r),.02,.3);
    // Behind the cornea the iris lies deeper than the white: it shifts as one looks from the side.
    float3 look=normalize(air.v*float3x3(joint[0].xyz,joint[1].xyz,joint[2].xyz));
    float2 at=float2(dot(off,across),dot(off,up))-float2(dot(look,across),dot(look,up))*.16*smoothstep(1.,.6,r);
    float in=length(at),a=atan2(at.y,at.x);
    float fibre=noise(float2(a*9.+side*7.,in*2.))*.6+noise(float2(a*23.,in*3.+4.))*.4;
    // One colour round the pupil and another at the rim.
    float3 iris=mix(now.iris[0].rgb,now.iris[1].rgb,smoothstep(.40,.62,in+.12*fibre));
    iris*=.50+1.0*fibre;
    iris*=1.-.70*smoothstep(.76,1.,in);
    iris*=1.+.60*smoothstep(.1,-.8,at.y);
    iris=mix(float3(.004),iris,smoothstep(.33-soft,.33+soft,in));
    // The white has aged: a little yellow, and red towards the corners.
    float vein=smoothstep(.62,.80,noise(float2(a*16.+side*3.,r*2.2)+noise(d.xz*60.)*.6))*smoothstep(1.2,2.0,r);
    float3 white=i.albedo*mix(float3(1.),float3(1.02,.84,.78),smoothstep(1.25,2.1,r))*(1.-float3(.0,.16,.16)*vein);
    float3 base=mix(iris,white,smoothstep(.96-soft,1.05+soft,r));
    // The upper lid shades the ball.
    float lid=mix(.42,1.,smoothstep(.95,.05,d.z*2.6+.25*now.face[1].y));
    float3 m=r<1.15?normalize(n+.28*(joint*float4(off,0)).xyz):n;
    float nv=saturate(dot(m,air.v));
    float3 l=base*fallen(n,n,float3(.30,.22,.18),i.pos,ao*lid,air);
    float open=smoothstep(.10,.50,ao)*mix(.35,1.,lid);
    l+=seen(env,i.pos,reflect(-air.v,m),.06)*gleam(.030,.08,nv)*open*(r<1.1?1.1:.55);
    l+=min(glint(m,i.pos,.12,.03,air),2.5)*open*(r<1.1?1.:.5);
    return l;
}
// The light one hair sends to the lens: from its surface, through it, and once round inside it.
// After Marschner and Karis, as in Tools/Pool/desk.py, for one direction of light.
// `clear` is how much of the light from the surface and through the hair gets past the hairs beside it.
float3 shine(float3 l,float3 v,float3 t,float3 tone,float past,float rough,float clear) {
    constexpr float shift=.035;
    float sl=clamp(dot(t,l),-1.,1.),sv=clamp(dot(t,v),-1.,1.);
    float cd=cos(.5*abs(asin(sv)-asin(sl)));
    float3 lp=l-sl*t,vp=v-sv*t;
    float phi=dot(lp,vp)/sqrt(dot(lp,lp)*dot(vp,vp)+1e-4),half_=sqrt(saturate(.5+.5*phi));
    #define BELL(b,x) (exp(-.5*(x)*(x)/((b)*(b)))/(2.5066*(b)))
    #define EDGE(c) (.0465+.9535*pow(1.-saturate(c),5.))
    float m=BELL(rough*rough*1.414*max(half_,.25),sl+sv+4.*shift*(half_*sqrt(1.-sv*sv)));
    float3 c=m*.25*half_*EDGE(sqrt(saturate(.5+.5*dot(v,l))))*2.*past*clear;
    float n=1.19/cd+.36*cd,h=half_*(1.+(.6-.8*phi)/n),f=EDGE(cd*sqrt(saturate(1.-h*h)));
    c+=BELL(rough*rough*.5+.03,sl+sv-shift)*(1.-f)*(1.-f)*exp(-3.65*phi-3.98)*.6*pow(tone,float3(.5*sqrt(saturate(1.-h*h/(n*n)))/cd))*sqrt(past)*clear*clear;
    f=EDGE(cd*.5);
    c+=BELL(rough*rough*2.,sl+sv-4.*shift)*(1.-f)*(1.-f)*f*exp(17.*phi-16.78)*pow(tone,float3(.8/cd))*past;
    #undef BELL
    #undef EDGE
    // Light that has met many hairs has their colour.
    float wrap=saturate((dot(normalize(vp),l)+1.)*.25);
    c+=pow(tone,float3(.90))*((wrap*.67+(1.-abs(sl))*.33)*.62/M_PI_F)*sqrt(past);
    return c;
}
}
vertex near::Lit nearing(uint id [[vertex_id]],device const near::Point* data [[buffer(0)]],
                         constant Shot& s [[buffer(1)]],device const float4x4* poses [[buffer(2)]],
                         device const packed_short3* morphs [[buffer(3)]],constant near::Moment& now [[buffer(5)]]) {
    device const near::Point& v=data[id];
    float3 rest=near::moved(float3(v.p),v.morph,now,morphs);
    float3 n=float3(int3(int(v.n<<22)>>22,int(v.n<<12)>>22,int(v.n<<2)>>22))/511.,p=0,m=0,extra=float3(v.extra.xyz)/255.;
    if(v.colour.w==near::head&&v.morph!=65535u) {
        float shut=saturate(now.face[1].y);
        n=mix(n,near::unfolded(float2(v.extra.z|uint(v.extra.w)<<8,v.shut)/65535.*2.-1.),shut);
        extra.x=mix(extra.x,extra.y,shut);
    }
    for(uint i=0;i<4;i++) {
        float w=v.weight[i]/255.;
        if(w<=0.)continue;
        float4x4 j=poses[v.joint[i]];
        p+=w*(j*float4(rest,1)).xyz;m+=w*(j*float4(n,0)).xyz;
    }
    int kind=v.colour.w;
    float3 c=float3(v.colour.xyz)/255.;
    float2 st=float2(v.st)/32767.;
    if(near::isSewn(kind)) {st*=2.;extra.x=mix(extra.x,v.extra.w/255.,now.more.w);}
    else if(kind==near::arm)extra.x=mix(extra.x,extra.y,now.more.w);
    return {project(p,s),p,m,float3(v.p),c*c,st,extra,kind};
}
namespace near {
float3 lit(Lit i,constant Shot& s,constant float4x4& joint,constant Moment& now,constant Stir& q,texture2d<float> env,
           texture2d<float> photo,depth2d<float> depth,depth2d<float> portrait,texture2d<float> atlas,bool clockwise) {
    Air air;
    air.v=normalize(s.eye.xyz-i.pos);
    float3 n=normalize(i.n);
    bool sewn=isSewn(i.kind),inside=sewn&&!outside(clockwise,s);
    if(inside)n=-n;
    n=normalize(n+air.v*max(0.,.06-dot(n,air.v)));
    air.cast=shadow(depth,portrait,i.pos,n,i.clip.xy,s);
#ifdef DUSK
    air.lamps=shaded(portrait,i.pos+n*.012,i.clip.xy,s);
#else
    air.lamps=1.;
#endif
    float ao=i.extra.x;
#ifdef DUSK
    // Lamps behind somebody light the rim of the head, but not the hollow between the lips.
    if(i.kind==head) {
        float3 d=worldly(normalize(float3(0,-1.3,2.17)-stall(i.pos)));
        air.lamps*=mix(1.,smoothstep(.25,.75,ao),saturate(-2.*dot(d,air.v)));
    }
#endif
    float3 l;
    // The back of the skin shows only when she opens her mouth.
    if(i.kind==head&&!outside(clockwise,s))l=i.albedo*float3(.030,.012,.010);
    else if(i.kind<=arm)l=skin(i,s,now,n,ao,air,env,atlas,photo);
    else if(sewn)l=cloth(i,s,now,n,inside,ao,air,env);
    else if(i.kind==eye)l=ball(i,s,now,n,ao,air,joint,env);
    else {
        // Teeth and tongue sit in the shade of the lips.
        float deep=ao*saturate(.35+1.6*now.face[0].x),front=smoothstep(.15,.60,dot(n,air.v));
        // A lamp behind their head does not reach in there.
        air.lamps*=front;
        l=i.albedo*fallen(n,n,float3(.3,.2,.15),i.pos,deep,air)*saturate(deep*2.2)+seen(env,i.pos,reflect(-air.v,n),.3)*gleam(.04,.3,saturate(dot(n,air.v)))*deep*.6*front;
#ifdef DUSK
        // Teeth are more yellow than one thinks, and under a blue sky they would look like chalk.
        l*=float3(.86,.76,.63);
#endif
    }
    if(q.beacon.w>0.)l+=i.albedo*1.6*flash(i.pos,n,q);
#ifdef DUSK
    l+=i.albedo*torchlight(n,i.pos,s)*(i.kind==reflective?4.:1.);
#endif
    return l;
}
}
#define SOMEBODY near::Lit i [[stage_in]],constant Shot& s [[buffer(1)]],constant float4x4& joint [[buffer(2)]],\
    constant near::Moment& now [[buffer(5)]],constant Stir& q [[buffer(6)]],\
    texture2d<float> env [[texture(0)]],texture2d<float> photo [[texture(1)]],\
    depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]],\
    texture2d<float> atlas [[texture(20)]],bool clockwise [[front_facing]]
fragment float4 nearby(SOMEBODY) {
    return near::kept(develop(near::lit(i,s,joint,now,q,env,photo,depth,portrait,atlas,clockwise)),i.clip,s);
}
// A hair is much thinner than a pixel. It is drawn one pixel wide and covers as much of it as it should,
// so that it neither breaks up nor crawls.
kernel void comb(uint k [[thread_position_in_grid]],device const near::Hair* data [[buffer(0)]],
                 constant Shot& s [[buffer(1)]],device const float4x4* poses [[buffer(2)]],
                 device const packed_short3* morphs [[buffer(3)]],constant near::Moment& now [[buffer(5)]],
                 constant Stir& q [[buffer(6)]],device near::Spun* spun [[buffer(7)]],
                 depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]]) {
    using namespace near;
    device const Hair& a=data[k];
    device const Hair& before=data[a.flags&4?k:k-1];
    device const Hair& after=data[a.flags&8?k:k+1];
    constexpr float span=.35/32767.;
    float3 p=float3(short3(a.p))*span,d=(float3(short3(after.p))-float3(short3(before.p)))*span;
    // The ends fall most, and stay as long as they were.
    float loose=(a.flags>>4)/15.;
    if(loose>0.) {
        float r=length(p);
        p+=loose*now.fall.xyz;p*=mix(1.,r/length(p),.6);
        d=normalize(d+1e-7)+loose*now.fall.xyz*9.;
    }
    p=moved(p+now.head.xyz,a.morph,now,morphs);
    p=(poses[4]*float4(p,1)).xyz;
    float3 t=normalize((poses[4]*float4(d,0)).xyz+1e-7),out=normalize((poses[4]*float4(float3(char3(a.out))/127.,0)).xyz);
    // The last matrix is not a joint. It carries how far the hair trails the head.
    p+=loose*poses[JOINTS][0].xyz;
    int kind=a.flags&3;
    float4 clip=project(p,s),on=project(p+t*.004,s);
    float2 picture=s.dimensions.xy*.5;
    float2 way=(on.xy/on.w-clip.xy/clip.w)*picture;
    way=length(way)>1e-5?normalize(way):float2(0,1);
    float wide=a.width/255.*.0005*now.more.x*picture.y/(s.lens.y*clip.w)*(kind==0?1.:1./now.more.x);
    // The last group fades in, so that no hairs come and go while she sways.
    if(k>=uint(now.more.y))wide*=now.more.z;
    float drawn=max(wide,1.05);
    float2 edge=float2(-way.y,way.x)*.5*drawn/picture*clip.w;
    float seed=a.seed/255.,white=a.tone/255.,open=a.open/255.;
    float3 v=normalize(s.eye.xyz-p);
    // From the darkest of their hairs to the lightest. Each has a warmth of its own.
    float3 tone=mix(kind==0?now.hair[0].rgb:now.brow[0].rgb,kind==0?now.hair[1].rgb:now.brow[1].rgb,white)*(1.+.10*(seed-.5)*float3(1.,.2,-1.));
    // Wet hair lies smooth, and its light is narrow.
    float rough=mix(.30,.19,kind==0?now.wet.y:0.);
    // White hair hands on what falls on it. Dark hair swallows most of it, and keeps its colour.
    float clear=mix(kind==0?.14:.18,1.,smoothstep(.20,.60,dot(kind==0?now.hair[1].rgb:now.brow[1].rgb,float3(.333))));
    float cast=1.,lamps=1.;
    constexpr sampler near_(filter::linear,compare_func::less_equal,address::clamp_to_edge);
#ifdef DUSK
    if(s.hour.y>.5) {
        float4 c=lampClip(p+out*.02);float3 u=c.xyz/c.w;
        if(c.w>1.5&&max(abs(u.x),abs(u.y))<.99)lamps=portrait.sample_compare(near_,u.xy*float2(.5,-.5)+.5,u.z-.03/(c.w*c.w*(1./NEAREST-1./FURTHEST)),level(0));
    }
#else
    {
        float3 u=lightClip(p+out*.02).xyz;float2 at=u.xy*float2(.5,-.5)+.5;
        if(max(abs(u.x),abs(u.y))<1.) {
            cast=0.;
            for(int i=0;i<4;i++)cast+=.25*depth.sample_compare(near_,at+(float2(i&1,i>>1)-.5)*.012/SUNMAP,u.z-.0004,level(0));
        }
    }
#endif
    // Hair before a point takes light away, less on the side that faces the light.
    #define PAST(l) pow(open,1.25-.95*dot(out,l))
    float3 c=0.;
    if(cast>0.)c+=SUNLIGHT*M_PI_F*shine(sun(),v,t,tone,PAST(sun()),rough,clear)*cast;
    // The rest of what is around, from six sides.
    float3 side=normalize(cross(float3(0,0,1),v)),ahead=normalize(float3(v.xy,.25)),up=float3(0,0,1);
    float3 from[6]={up,normalize(side+up*.4),normalize(-side+up*.4),ahead,normalize(-ahead+up*.6),-up};
    for(int i=0;i<6;i++)c+=around(from[i],p,1.)*(2.*M_PI_F/3.)*shine(from[i],v,t,tone,PAST(from[i]),rough,clear);
#ifdef DUSK
    float3 at=stall(p);
    for(int i=0;i<2;i++) {
        float3 l;float power=lamp(i,at,l);
        if(power>.01)c+=LAMPLIGHT*(power/(1.+.55*power))*M_PI_F*shine(l,v,t,tone,PAST(l),rough,clear)*lamps;
    }
    c+=tone*torchlight(out,p,s);
#endif
    #undef PAST
    if(q.beacon.w>0.)c+=tone*1.6*flash(p,out,q);
    // Brows and lashes lie in the hollow of the eye. At dusk the light comes from above, and finds even less of them.
#ifdef DUSK
    // Under so blue a sky brows would turn blue, too, where they lie flat.
#ifdef WHITE
    if(kind>0)c*=kind==1?float3(.34,.32,.30):float3(.18);
#else
    if(kind>0)c*=kind==1?float3(.30,.26,.215):float3(.16);
#endif
#else
    if(kind>0)c*=kind==1?.42:.22;
    // A lock before her ear lies alone in the light from the hatch. It may shine, not blaze.
    else c/=1.+1.6*max(0.,dot(c,float3(.333))-.20);
#endif
    spun[k]={clip,c,min(1.,wide/drawn),edge,seed,0.};
}
// The light is worked out once for each point, not for either edge of the ribbon.
vertex near::Strand combed(uint id [[vertex_id]],device const near::Spun* spun [[buffer(0)]]) {
    device const near::Spun& a=spun[id/2];
    float4 clip=a.clip;
    clip.xy+=id&1?a.edge:-a.edge;
    return {clip,float3(a.light),a.cover,a.seed};
}
fragment Covered tress(near::Strand i [[stage_in]],constant Shot& s [[buffer(1)]]) {
    int count=int(s.dimensions.z+.5);
    // Hairs over each other take turns with the samples of a pixel.
    float threshold=fract(dither(i.clip.xy)+i.seed*7.31);
    int have=int(i.cover*count+threshold);
    if(have==0)discard_fragment();
    int first=int(i.seed*61.)+int(dither(i.clip.yx)*4.);
    uint mask=0;
    for(int k=0;k<have;k++)mask|=1u<<((first+k)%count);
    return {near::kept(develop(i.light),i.clip,s),mask};
}
