#include <metal_stdlib>
using namespace metal;
struct Score {float4 pose, face, gesture, frame, light, muscle, expression, speech, saturday;};
struct Mesh {float4 p, n, uv, jaw, blink, purse, brow, down, side, pinch, jawNormal, blinkNormal;};
struct Out {float4 clip [[position]];float3 n, pos, rest;float4 uv;float2 xy;float4 aux, local;};
struct Back {float4 clip [[position]];float2 xy;};
constexpr sampler linearTex(filter::linear,mip_filter::linear,address::clamp_to_edge);
float2 rot(float2 p,float a) {float c=cos(a), s=sin(a);return float2(c*p.x-s*p.y,s*p.x+c*p.y);}
float gate(constant Score& s){return min(2.03,max(1.667,s.frame.y));}
float2 crop(constant Score& s){return float2(gate(s)/s.frame.y,gate(s));}
float2 center(constant Score& s){
    float2 drift=float2(.004*sin(s.frame.x*.43),.0025*s.frame.w-.5*(gate(s)-1.78));
    drift.y-=.14*smoothstep(1.23,1.63,s.frame.z)*(1.-s.light.z);
    return float2(-.107,-.29)*(s.frame.z-1) + drift + float2(.29,.64)*s.light.z;
}
float3 finish(float3 rgb,float2 xy,constant Score& s){
    float vignette=1-.46*smoothstep(.32,1.48,length(xy));
    float l=dot(rgb,float3(.26,.65,.09));
    rgb=mix(float3(l),rgb,.90);
    float g=fract(52.982*fract(dot(floor(xy*float2(920,510)),float2(.06711056,.00583715))+floor(s.frame.x*24)*.008));
    return saturate((rgb*vignette+float3(.002,.006,.008)+(g-.5)*.014)*(1-s.light.y));
}
vertex Back backdrop(uint id [[vertex_id]]){
    float2 xy=float2(id==1 ? 3:-1,id==2?3:-1);
    return {float4(xy,1,1),xy};
}
fragment float4 cottage(Back in [[stage_in]],constant Score& s [[buffer(1)]],texture2d<float> room [[texture(0)]]) {
    float2 uv=(in.xy-center(s))/crop(s)/s.frame.z *float2(.5,-.5/.6)+.5;
    float3 c=room.sample(linearTex,uv).rgb;
    // The light in the cottage falls away on the lake side of the frame.
    if(s.saturday.x>.5)return float4(finish(c*float3(.88,.90,.93),in.xy,s),1);
    c=pow(c,float3(1.48))*mix(float3(.32,.43,.50),float3(.74,.59,.43),smoothstep(.19,.62,uv.x));
    return float4(finish(c,in.xy,s),1);
}
float3 turn(float3 p,float3 a) {
    p.yz=rot(p.yz,a.x);p.xy=rot(p.xy,a.y);p.xz=rot(p.xz,a.z);return p;
}
vertex Out poseVertex(uint id [[vertex_id]],device const Mesh* vertices [[buffer(0)]],constant Score& s [[buffer(1)]]) {
    Mesh v=vertices[id];
    float3 p=v.p.xyz;
    float4 f=s.face;
    int m=int(v.uv.z+.5);
    float3 n=v.n.xyz;
    float4 aux=float4(1),local=float4(0);
    float signX=sign(p.x);
    float asym=signX*s.expression.x;
    float narrow=(s.muscle.w*.78+.029*signX)*(1-f.y);
    float lid=saturate(f.y+(1-f.y)*(.051+.158*s.gesture.x+.106*narrow+asym*.071));
    if (m==0 && v.p.w>.99) {
        float inner=f.w*(1+asym);
        float worry=s.muscle.z*(1.-asym);
        p+=v.jaw.xyz*f.x+v.purse.xyz*(f.z*float3(.82,.89,.22))+v.blink.xyz*lid+v.brow.xyz*inner;
        p+=v.down.xyz*s.muscle.x+v.side.xyz*s.muscle.y+v.pinch.xyz*(worry*.67);
        p+=float3(v.jaw.w,v.blink.w,v.purse.w)*narrow;
        p+=float3(v.brow.w,v.down.w,v.side.w)*worry;
        // A small unilateral corrugator pull and compression above the nose.
        float2 delta=(abs(p.xz)-float2(.021,1.56))*float2(56.,95.);
        float pull=exp(-dot(delta,delta));
        p.x-=signX*worry*.0035*pull;
        p.z+=pull*(inner*.0042-worry*.00086);
        // The lip edge rolls towards the teeth on F/V. Use the original
        // jaw weights to distinguish upper and lower even where they meet.
        float2 mouth=(v.p.xz-float2(0,1.486))*1000.;
        float2 distance=mouth/float2(21.,10.);
        float oral=exp(-dot(distance,distance))*smoothstep(.102,.132,-v.p.y);
        float lower=smoothstep(.011,.022,-v.jaw.z);
        float tuck=s.speech.x*oral*lower;
        float seal=s.expression.w*oral;
        float raise=s.speech.y*oral*(1.-lower);
        float spread=s.muscle.x;
        p.z-=seal*.0026*smoothstep(.002,.012,abs(v.p.x));
        p.y+=.0059*tuck+.0009*seal;
        p.z+=.0018*tuck+.0033*raise+.0012*seal*(lower-.57);
        // Shorten the commissures as she forms a round vowel, and press
        // them together on the sides without stretching the central opening.
        float sides=oral*smoothstep(.0,13.,abs(mouth.x));
        p.x+=signX*sides*(.006*spread-.006*f.z);
        float oval=1.-smoothstep(2.,13.5,abs(mouth.x));
        p.z+=oral*f.z*(lower-.37)*(.0055-.0095*oval)*(1.-s.expression.w);
        // The chin travels a little to her right. The nostril and cheek
        // move with the upper lip rather than following the jaw rigidly.
        p.x-=.0043*f.x*lower*smoothstep(.072,.129,-v.p.y);
        float2 noseMove=(abs(v.p.xz)-float2(.013,1.508))*float2(94.,93.);
        float flare=exp(-dot(noseMove,noseMove))*(s.expression.z+.82*s.speech.y);
        p.x+=signX*.00076*flare;
        p.z+=.00095*flare;
        // Cheek compression, a little unequal at the mouth corners.
        float2 cheek=(abs(p.xz)-float2(.036,1.52))*float2(53,66);
        float lift=exp(-dot(cheek,cheek))*(narrow+.69*spread+.25*s.speech.w);
        p.y-=.0018*lift;
        p.z+=.0025*lift;
        float2 corner=(abs(p.xz)-float2(.019,1.485))*float2(122,104);
        p.z+=.0019*exp(-dot(corner,corner))*(asym+worry*signX*.31+signX*.43*s.speech.w);
        p.x+=.00057*exp(-dot(corner,corner))*inner;
        n+=v.jawNormal.xyz*f.x+v.blinkNormal.xyz*lid;
        n.x+=.13*signX*sides*(f.z-spread);
        n.z+=.29*tuck-.16*raise;
        aux=float4(v.pinch.w,v.jawNormal.w,v.blinkNormal.w,1);
        // The hand weight lane on head vertices carries a packed normal
        // offset. Move it with the original morphs so it follows the smile.
        uint packed=uint(v.n.w);
        float3 broad=(float3(uint3(packed,packed>>8,packed>>16)&255u)-128.)/160.;
        local.xyz=turn(normalize(n+broad),s.pose.xyz);
    } else if (m==2) {
        // Rotate around the centres of the two globes. Linear morphs
        // flattened the cornea at the edge of a glance.
        float3 c=float3(.02847*signX,-.10933,1.54723);
        float3 angles=float3(s.gesture.x*.327-.036 - .67*(s.pose.x-.055-.19*s.gesture.x/.64), s.gesture.y*.49-signX*.024,0);
        p=c+turn(p-c,angles);
        n=turn(n,angles);
        local=float4(p-c,lid);
        aux.xyz=turn(normalize(float3((p.x-c.x),-.01365,(p.z-c.z))),s.pose.xyz);
    } else if (m==6) {
        p+=v.blink.xyz*lid;
        p.z+=narrow*(v.p.z>1.547?-.0015:.0016);
        n+=v.blinkNormal.xyz*lid;
    } else if (m==8) {
        aux=float4(turn(v.jaw.xyz,s.pose.xyz),v.purse.x);
        local=v.blink;
        // Damped motion of the finer ends, anchored at the crown.
        if(v.purse.x>0.)p.x+=.0015*(1.-local.z)*pow(v.uv.y,2.)*sin(s.frame.x*1.82+3.1*v.uv.y);
    } else {
        p+=v.jaw.xyz*f.x+v.pinch.xyz*s.gesture.z;
        n+=v.jawNormal.xyz*f.x;
        if(m==3){
            bool lower=v.jaw.z<-.01;
            p.z-= lower ? .0027+.003*f.x : .00345;
            local.w=lower?1.:0.;
        }
        if(m==4){
            float tip=smoothstep(.088,.122,-v.p.y);
            float curl=saturate(s.speech.z), dental=saturate(-s.speech.z);
            p.y+=.004-tip*(.004*curl+.014*dental);
            p.z+=-.0045+tip*(.010*curl+.004*dental);
        }
        p+=s.light.w*float3(v.jaw.w,v.blink.w,v.purse.w);
        n+=s.light.w*float3(v.brow.w,v.down.w,v.side.w);
    }
    float3 pivot=float3(0,-.041,1.504);
    p=pivot+turn(p-pivot,s.pose.xyz*v.p.w);
    n=turn(n,s.pose.xyz*v.p.w);
    float h=m==0 && v.p.w>.99 ? 0. : v.n.w;
    float lift=h*(s.gesture.w-1);
    float3 wrist=float3(-.151,-.302,1.277);
    float twitch=h*(s.gesture.z*.063-.04*s.light.w);
    p=wrist+turn(p-wrist,float3(.01*twitch,twitch,.36*twitch));
    n=turn(n,float3(.01*twitch,twitch,.36*twitch));
    float3 elbow=float3(-.223,-.13,1.134);
    p=elbow+turn(p-elbow,float3(-1.25*lift,0,.24*lift));
    n=turn(n,float3(-1.25*lift,0,.24*lift));
    float torso=1-v.p.w;
    p.xy=rot(p.xy,-.15*torso);
    n.xy=rot(n.xy,-.15*torso);
    p+=float3(.004*h*sin(s.frame.x*2.7),-s.pose.w,.0032*s.frame.w)*(1-.7*h);
    // The fingers already curl around a cylinder. Turn the axis from her
    // little finger to her index finger upright, then follow the paper cup.
    // The rim and the wrist use the same path in Pool/Hall.metal.
    if(s.saturday.w>1. && h>.03) {
        float sip=s.saturday.w-1.;
        float3x3 grip=transpose(float3x3(float3(.552,-.403,.730),float3(.831,.192,-.522),
                                        float3(.070,.895,.441)));
        float3 hand=grip*(v.p.xyz-float3(-.09465,-.3135,1.323));
        float3 hn=grip*v.n.xyz;
        float r=length(hand.xy);
        float tilt=-.03-.545*smoothstep(.71,1.,sip);
        float radius=.032+.071*hand.z;
        if(r<radius && r>.0001 && m==0)hand.xy*=mix(1.,radius/r,.94);
        hand.z-=.055+.064*smoothstep(.038,.142,-hand.x);
        hand.yz=rot(hand.yz,tilt);
        hn.yz=rot(hn.yz,tilt);
        hand+=mix(float3(-.129,-.319,1.117),float3(.0,-.191,1.469),sip);
        float follow=smoothstep(.065,.95,h)*smoothstep(0.,.32,sip);
        p=mix(p,hand,follow);
        n=normalize(mix(n,hn,follow));
    }
    float3 q=p-float3(-.055,-1.20,1.521);
    q.yz=rot(q.yz,.102445);
    float2 ndc=q.xz*(2*37./36.)/q.y*crop(s)*s.frame.z+center(s);
    if(s.saturday.w>.5) ndc+=s.saturday.yz;
    return {float4(ndc*q.y,q.y-.1,q.y),normalize(n),p,v.p.xyz,v.uv,ndc,aux,local};
}
float3 spec(float3 n,float3 l,float3 v,float shininess,float3 color) {
    return color*pow(saturate(dot(n,normalize(l+v))),shininess);
}
// Scattering at the terminator is broader in red than in green and blue.
// Work in linear light and leave the room's transfer curve for the last step.
float3 wrapSkin(float nl) {
    float3 wrap=float3(.43,.28,.21);
    return pow(saturate((nl+wrap)/(1.+wrap)),float3(1.59,1.56,1.48));
}
float ellipse(float2 p,float2 r) {
    float2 q=p/r;
    return exp(-dot(q,q));
}
float boxLight(float2 p,float2 size,float blur) {
    float2 d=abs(p)-size;
    return 1.-smoothstep(-blur,blur,max(d.x,d.y));
}

float3 eyeLight(Out i,float3 v,float3 pattern,float phone) {
    float2 u=i.uv.xy-(i.rest.x>0?float2(.294,.707):float2(.707,.294));
    float radial=length(u)/.125;
    float3 cornea=normalize(i.aux.xyz);
    float3 reflection=reflect(-v,cornea);
    float3 film=float3(.016,.019,.016);
    float pupil=smoothstep(.401,.467,radial);
    float irisEdge=1.-smoothstep(.907,1.045,radial);
    float3 iris=mix(float3(.063,.082,.065),float3(.22,.312,.293),pattern.r);
    iris+=float3(.098,.041,.013)*exp(-pow((radial-.5)*8.,2.));
    iris*=.33+1.04*pattern.r;
    iris*=mix(1.,.15,smoothstep(.67,.97,radial));
    iris*=.82+.37*saturate(u.y*13.);
    iris=mix(float3(.003,.003,.004),iris,pupil);
    float2 xy=float2(abs(i.local.x),i.local.z)*1000.;
    float inner=saturate((xy.x-6.)/6.);
    // The upper lid occludes the iris. The inner corner is warmer than the sclera.
    float upper=4.75-.025*xy.x*xy.x-i.local.w*9.3;
    float lid=.16+.84*smoothstep(.07,5.75,upper-xy.y);
    float3 sclera=mix(float3(.385,.355,.343),float3(.205,.124,.114),inner*.86);
    sclera*=mix(.91,1.07,pattern.g);
    float3 eye=mix(sclera,iris,irisEdge);
    float exposure=.80+.18*sign(i.rest.x)+.089*phone;
    eye*=float3(.30,.268,.238)*lid*exposure;
    eye+=film*.085;
    // A broad window on the left and the warm rectangle above the table.
    float2 r=reflection.xz;
    float2 a=r-float2(-.47,.16);
    float pane=boxLight(a,float2(.132,.12),.065);
    float bar=.34+.66*smoothstep(.001,.036,min(abs(a.x),abs(a.y)));
    float2 k=r-float2(.46,.26);
    float glint=boxLight(k,float2(.045,.034),.044);
    float gloss=smoothstep(-.8,1.34,upper-xy.y);
    eye+=gloss*(float3(.40,.66,1.)*pane*bar*.35+
               float3(1.,.78,.53)*glint*1.93+
               float3(.24,.42,.71)*phone*boxLight(r-float2(-.15,-.44),float2(.12,.046),.036));
    eye+=float3(.007,.010,.015)*ellipse(r-float2(-.43,.18),float2(.30,.42));
    // Tear film just above the lid.
    float line=xy.y+3.68-.019*xy.x*xy.x;
    eye+=float3(.23,.20,.16)*exp(-line*line*22.)*(.085+.75*smoothstep(.45,.94,r.x));
    return eye;
}

float4 groomLight(Out i, float3 normal, float3 view, float3 key, float3 rim) {
    float3 T=normalize(i.aux.xyz);
    float3 N=normal;
    float coord=i.uv.x;
    float lengthwise=i.uv.y;
    float phase=i.local.w;
    float along=sin(lengthwise*13.+phase*.74)*.19+.23*cos(lengthwise*5.2+phase);
    float fiber=coord+along;
    float detail=1.-smoothstep(.11,.64,fwidth(fiber));
    float striation=(.54*sin(fiber*8.15+sin(fiber*2.35)*1.6)+.46*sin(fiber*15.3)) * detail;
    float bundles=sin(fiber*1.45+phase)+.61*sin(fiber*3.12+phase);
    float variation=max(.18,.89+striation*.68+bundles*.198);
    float root=smoothstep(.005,.099,lengthwise);
    float layer=i.local.y;
    float3 pigment=float3(.047,.019,.009)*i.uv.w*variation*(.48+.65*root)*layer;
    float3 side=normalize(cross(N,T));
    N=normalize(N+side*(bundles*.099+striation*.19));
    float3 diffuse=float3(.053,.060,.071);
    diffuse+=float3(.99,.52,.264)*max(.0,dot(N,key));
    diffuse+=float3(.23,.52,.94)*max(.0,dot(N,rim))*1.45;
    // Shifted longitudinal lobes, one from the fibre surface and the other
    // tinted by the pigment inside it.
    float3 T1=normalize(T+N*(.09+.018*bundles+.044*striation));
    float3 T2=normalize(T-N*.15);
    float h=dot(T1,normalize(view+key));
    float b=dot(T2,normalize(view+key));
    float edge=dot(T1,normalize(view+rim));
    float glossy=(.076*exp(-h*h*117.)+.033*exp(-b*b*42.))*saturate(dot(N,key)+.19);
    float reflected=.119*exp(-edge*edge*83.)*saturate(dot(N,rim)+.36);
    float sheen=(.41+root*.76)*variation*layer;
    float skylight=dot(T1,normalize(view+float3(-.44,-.54,.72)));
    float lamp=dot(T2,normalize(view+float3(.72,-.44,.58)));
    float3 color=diffuse*pigment;
    color+=sheen*(float3(.99,.61,.34)*glossy+float3(.24,.57,.97)*reflected);
    color+=sheen*(float3(.006,.011,.018)*exp(-skylight*skylight*74.)*saturate(-N.x+.23)
               +float3(.031,.017,.007)*exp(-lamp*lamp*99.)*saturate(N.x+.11));
    color+=float3(.095,.056,.029)*pow(1.-saturate(dot(N,view)),4.)*max(0.,dot(N,key))*variation;
    color*=.18+.82*smoothstep(1.445,1.589,i.rest.z);
    float part=(1.-smoothstep(.0,.019,lengthwise))*i.local.z;
    color+=float3(.067,.034,.021)*part*(.32+.41*variation);
    color*=1.-.83*smoothstep(-.05,.044,i.rest.y);
    float feather=smoothstep(.0,.11,min(i.local.x,1.-i.local.x));
    float opacity=i.local.z>.5 ? .56+.44*feather : saturate(.63+.14*striation+.12*bundles);
    opacity*=mix(1.,.34,smoothstep(.72,1.,lengthwise)*(1.-i.local.z));
    opacity*=.84+.16*feather;
    // Break up the leading edges of broad strips, leaving space for the
    // shorter rooted fibres in front. Their ends fade into the scalp.
    if(i.local.z>.5){
        float front=smoothstep(-.017,.058,i.aux.w+.008*bundles+.011*striation);
        opacity*=mix(front,1.,smoothstep(.25,.55,lengthwise));
    }else if(i.aux.w<0.){
        float fine=i.aux.w<-.75 ? .4:.91;
        opacity*=fine*smoothstep(0.,.29,lengthwise)*(1.-smoothstep(.61,.99,lengthwise));
        color+=float3(.029,.013,.008)*smoothstep(.1,.6,lengthwise);
    }
    if(opacity<.028)discard_fragment();
    return float4(color,opacity);
}

// Approximate the finite size of the light in the width of the specular
// lobe. The softer lobe survives when a phone pixel covers many pores.
float skinSpec(float3 n,float3 l,float3 v,float a){
    float nl=saturate(dot(n,l)), nv=saturate(dot(n,v));
    float3 h=normalize(l+v);
    float nh=saturate(dot(n,h));
    float a2=a*a;
    float d=1.-(1.-a2)*nh*nh;
    float visibility=.5/max(.12,nl*mix(nv,1.,a)+nv*mix(nl,1.,a));
    float fresnel=.031+.969*pow(1.-saturate(dot(v,h)),5.);
    return nl*visibility*fresnel*a2/(M_PI_F*d*d);
}
float3 scatter(float3 n,float3 soft,float3 light){
    float3 high=wrapSkin(dot(n,light));
    float3 low=wrapSkin(dot(soft,light));
    return mix(high,low,float3(.74,.37,.21));
}
float3 faceLight(Out i,constant Score& s,float3 n,float3 v,float3 key,float3 rim,float3 phone,
                 float3 albedo,float3 detail,float3 mask,float3 skin,float ao) {
    float2 p=float2(i.rest.x,i.rest.z)*1000.;
    float2 q=float2(abs(p.x),p.y);
    float nose=ellipse(q-float2(0,1519),float2(13,14));
    float cheeks=ellipse(q-float2(40,1526),float2(25,18));
    float lid=ellipse(q-float2(29,1547),float2(18,9.5));
    float under=ellipse(q-float2(29,1539),float2(16,5.9));
    float center=ellipse(q-float2(0,1563),float2(12,21));
    float lip=skin.b*smoothstep(.109,.135,-i.rest.y);
    float brow=mask.g;
    float hair=saturate(.99*skin.g+skin.r*.64)*smoothstep(1.507,1.555,i.rest.z);
    float faceZone=smoothstep(1442.,1464.,p.y);
    float3 base=albedo*float3(.95,.66,.538);
    detail=mix(float3(.5,.5,.72),detail,faceZone);
    mask=mix(float3(.16,.0,.0),mask,faceZone);
    base*=1.+float3(1.05,1.30,1.49)*(detail.b-.72);
    base*=1.+float3(.28,-.255,-.30)*(mask.r-.21);
    base*=1.-float3(.14,.28,.184)*under;
    base*=1.-float3(.21,.32,.27)*lid;
    base*=1.-float3(.078,.291,.16)*lip;
    float philtrum=ellipse(q-float2(2.4,1499.),float2(2.1,4.6));
    float cheekFold=ellipse(float2(q.x-16.-.465*(1508.-q.y),q.y-1502.),float2(2.3,9.3));
    base*=1.-.12*philtrum-(.06+.21*s.muscle.x+.08*s.muscle.z+.082*s.speech.w)*cheekFold;
    float belowLip=ellipse(q-float2(0,1473.5),float2(14.,2.8));
    base*=1.-.137*belowLip;
    base*=1.-float3(.52,.61,.66)*mask.b;
    float hairOcclusion=smoothstep(1.558,1.61,i.rest.z)*.51 + smoothstep(48.,68.,q.x)*.44;
    hairOcclusion*=smoothstep(1496.,1553.,q.y);
    base*=1.-.88*hairOcclusion;
    float crease=ellipse(q-float2(20,1559),float2(6,5));
    float strain=ellipse(q-float2(6,1563),float2(1.5,8));
    base*=1.-s.muscle.z*(.15*crease+.168*strain);
    base=mix(base,float3(.026,.012,.008)*(.63+.64*detail.r),hair);
    base=mix(base,float3(.042,.019,.012)*(.72+detail.r),saturate(brow*1.09));
    // Freckles and pores stay anchored to the unposed face instead of sliding
    // with eye movement. Weight most of the fine normals into specular only.
    float3 bump=turn(float3(.5-detail.x,0,detail.y-.5),s.pose.xyz);
    float3 N=normalize(n+bump*(.72+.24*lip));
    float3 soft=normalize(mix(n,i.local.xyz,smoothstep(1.412,1.455,i.rest.z)));
    float3 areas=saturate(i.aux.xyz);
    float3 warm=float3(1.,.596,.381),cool=float3(.235,.528,.91);
    float3 bounce=float3(.013,.009,.011)+cool*.024*(1.-n.x);
    float3 ambient=bounce+float3(.029,.011,.008)*saturate(-soft.y);
    float3 direct=normalize(n+bump*.075);
    float3 softShadow=mix(float3(.32,.12,.08),float3(1),areas.x);
    float3 energy=ambient;
    energy+=warm*1.17*scatter(direct,soft,key)*softShadow;
    energy+=cool*1.59*scatter(direct,soft,rim)*areas.y;
    energy+=float3(.37,.73,1.)*.22*s.light.x*scatter(direct,soft,phone)*areas.z;
    // Grazing scattering around the cheek, nose, nostril and thin ears.
    float back=pow(saturate(1.-abs(dot(n,rim))),3.)*saturate(-n.x);
    energy+=float3(.105,.026,.014)*back*(.42+.58*cheeks);
    float contour=ellipse(q-float2(53,1500),float2(23,18));
    float cheekBone=ellipse(q-float2(42,1530),float2(22,9));
    energy*=1.-.26*contour+.16*cheekBone;
    float wing=ellipse(q-float2(9.5,1510.3),float2(6.5,4.7));
    float thickness=saturate(dot(n-soft,n-soft)*4.);
    energy+=float3(.11,.021,.011)*(wing+.34*thickness+.21*under)*areas.x;
    float3 glass=normalize(float3(-.72,-.51,.45));
    energy+=float3(.13,.41,.76)*.142*scatter(n,soft,glass)*areas.y;
    float hollow=ellipse(q-float2(9,1502),float2(12.,5.3));
    energy*=1.-.21*hollow-.13*belowLip;
    float3 occlusion=ao*mix(float3(1.),float3(ao),float3(.07,.38,.48));
    float3 color=energy*max(base,.003)*occlusion;
    float oil=.43+.69*nose+.45*cheeks+.24*center+.29*lid+.32*lip;
    float rough=.245-.087*nose-.046*center-.053*lip+.13*(detail.b-.72);
    float3 ceiling=normalize(float3(.38,-.88,.34));
    float3 glints=warm*areas.x*(2.85*skinSpec(N,key,v,rough)+1.4*skinSpec(n,key,v,.45));
    glints+=float3(1.,.87,.71)*2.56*skinSpec(N,ceiling,v,rough)*(.68+.32*areas.x);
    glints+=cool*2.96*skinSpec(N,rim,v,.28)*areas.y;
    glints+=float3(.39,.73,1.)*1.56*skinSpec(N,phone,v,.26)*s.light.x*areas.z;
    float lowerLid=ellipse(q-float2(29,1542.5),float2(14.,1.4));
    glints+=spec(N,normalize(float3(-.25,-.94,.45)),v,116.,float3(.43,.39,.33))*(lowerLid+lip*.44);
    glints+=float3(.33,.64,.98)*1.48*skinSpec(N,glass,v,.21)*areas.y;
    glints+=spec(N,normalize(float3(.28,-.92,.56)),v,147.,float3(.23,.20,.18))*(.21+nose+.24*lowerLid);
    glints+=spec(N,normalize(float3(-.009,-.90,.36)),v,242.,float3(.47,.37,.31))*(lowerLid+.23*lip);
    color+=glints*oil*ao*(1.-.91*brow)*(1.-hair);
    float peach=pow(1.-saturate(dot(N,v)),3.6);
    color+=peach*(cool*(.08*areas.y+.016)*saturate(-n.x)+warm*.044*saturate(n.x))*ao;
    float throat=smoothstep(1.419,1.463,i.rest.z);
    float3 neck=albedo*float3(.93,.65,.51)*
        (float3(.017,.014,.018)+cool*.043+warm*.38*saturate(dot(n,key))+
         cool*.64*saturate(dot(n,rim)));
    float contact=.32+.68*smoothstep(1.361,1.463,i.rest.z);
    float sternum=ellipse(float2(q.x-21.-(q.y-1412.)*.35,q.y-1410.),float2(7.,46.));
    float underChin=smoothstep(.04,.081,-i.rest.y)*smoothstep(1.359,1.438,i.rest.z);
    neck*=1.+.21*sternum-.24*underChin;
    color=mix(neck*mix(.36,1.,ao),color,throat)*contact;
    return color;
}

fragment float4 portrait(Out i [[stage_in]],constant Score& s [[buffer(1)]],
                         texture2d<float> tex [[texture(0)]],texture2d<float> pores [[texture(1)]],
                         texture2d<float> complexion [[texture(2)]],texture2d<float> features [[texture(3)]],
                         texture2d<float> skinDetails [[texture(4)]]) {
    int m=int(i.uv.z+.5);
    float3 n=normalize(i.n), pos=i.pos;
    float3 v=normalize(float3(-.055,-1.2,1.52)-pos);
    float3 key=normalize(float3(.87,-.47,.5)),rim=normalize(float3(-.85,.61,.21));
    float3 warm=float3(1.,.55,.29),cold=float3(.23,.60,.96);
    if(s.saturday.x>.5){
        key=normalize(float3(-.80,-.60,.43));
        rim=normalize(float3(.82,.48,.28));
        warm=float3(.94,.91,.86);
        cold=float3(.61,.79,.96);
    }
    if(s.saturday.w>.5) {
        key=normalize(float3(-.46,-.68,.64));
        warm=float3(.83,.92,.85);
        cold=float3(.42,.78,.85);
    }
    float3 phone=normalize(float3(-.24,-.57,1.08)-pos);
    float4 t=tex.sample(linearTex,i.uv.xy);
    float3 albedo=pow(t.rgb,float3(2.2));
    float ao=i.uv.w;
    float4 surface;
    if(m==8 || m==2 || (m==0 && i.rest.z>1.345 && i.rest.y>-.186)) {
        if(m==8){
            surface=groomLight(i,n,v,key,rim);
        } else if(m==2) {
            surface=float4(eyeLight(i,v,t.rgb,s.light.x),1);
        } else {
            float2 uv=(i.rest.xz-float2(-.1,1.635))*float2(5,-5);
            float3 micro=complexion.sample(linearTex,uv).rgb;
            float3 feature=features.sample(linearTex,uv).rgb;
            float3 skin=skinDetails.sample(linearTex,uv).rgb;
            float3 face=faceLight(i,s,n,v,key,rim,phone,albedo,micro,feature,skin,ao);
            surface=float4(face,1);
        }
        float3 c=max(surface.rgb,float3(0));
        if(s.saturday.x>.5)c=c*float3(1.21,1.40,1.64)+.014;
        c=sqrt(c/(c+.79));
        return float4(finish(c,i.xy,s),surface.a);
    }
    float alpha=1.;
    if(m==6) {
        alpha=saturate(t.a*(i.rest.z<1.547?.57:.97));
        if(alpha<.04)discard_fragment();
    }
    if(m==7 && t.a<.38) discard_fragment();
    if(m==0){
        float3 grain=pores.sample(linearTex,i.uv.xy).rgb-.5;
        n=normalize(n+float3(grain.x,0,grain.y)*.19);
        albedo*=float3(.94,.68,.53);
    }
    if(m==1) {
        float s0=sin(pos.x*120+15*pos.z+sin(pos.y*36)*1.8);
        float s1=sin(pos.x*28-pos.z*58.-cos(30*pos.x));
        float weave=fract(sin(dot(floor(i.uv.xy*1420),float2(127.1,311.7)))*43758.);
        n=normalize(n+float3(s0,.04,s1)*.07+(weave-.5)*.11);
        albedo=float3(.047,.094,.1)*(.36+.92*t.g)*(.72+.5*weave);
        albedo*=.33+.67*smoothstep(1.28,1.42,pos.z+abs(pos.x)*.38);
    }
    if(m==7) {
        n=faceforward(n,-v,n);
        float strand=.84+.16*cos((i.rest.x+i.rest.z*.23+sin(i.rest.y*47.)*.003)*1716.);
        albedo=float3(.053,.022,.010)*(.055+1.25*t.r)*strand;
    }
    if(m==9)albedo=float3(.075,.112,.12)*(.86+.14*sin(i.uv.y*651.));
    if(m==6)albedo=float3(.036,.015,.013);
    if(m==3||m==4)albedo*=float3(.26,.26,.24);
    float3 irradiance=float3(.018,.021,.029)+.031*cold*(1-n.x);
    irradiance+=warm*1.19*pow(saturate((dot(n,key)+.18)/1.18),1.78);
    irradiance+=cold*1.48*pow(saturate(dot(n,rim)),1.75);
    irradiance+=float3(.44,.77,1.)*.17*s.light.x*saturate(dot(n,phone));
    float3 shine=spec(n,key,v,61,warm*.055)+spec(n,rim,v,48,cold*.116);
    if(m==0){
        // Warm light leaking into the shadow side of thin skin.
        irradiance+=float3(.056,.026,.018)*saturate(-n.y+.2);
        float3 glint=normalize(float3(.2,-.99,.64));
        shine+=spec(n,glint,v,128,float3(.06,.046,.038));
        float lowerLip=length((i.rest.xz-float2(0,1.482))*float2(35.,160.));
        shine+=spec(n,glint,v,42,float3(.09,.068,.054))*saturate(1.-lowerLip);
    }
    if(m==3||m==4)shine*=.1;
    if(m==1)shine*=.12;
    if(m==7)shine*=.35*t.r;
    if(m==6)shine*=.031;
    float3 color=irradiance*albedo*ao*ao+shine*ao;
    float edge=pow(1-saturate(dot(n,v)),3.);
    color+=edge*(m==7?.12:.042)*(cold*saturate(-n.x)+warm*saturate(n.x))*ao;
    color*=.35+.65*smoothstep(1.14,1.52,pos.z);
    if(m==4)color=float3(.094,.026,.022)*(.2+.8*saturate(-n.y))*
        (.14+.52*abs(s.speech.z))*smoothstep(.087,.129,-i.rest.y);
    if(m==3){
        float direct=saturate(.23+1.40*s.face.x+.56*s.speech.y-i.local.w*.52-.52*s.face.z);
        color=albedo*float3(.72,.64,.59)*direct*(.58+.42*saturate(-n.y))*
            (1.-.76*smoothstep(.007,.023,abs(i.rest.x)));
    }
    if(s.saturday.w>1. && m==0)color*=float3(.94,.69,.63);
    if(s.saturday.x>.5)color=color*float3(1.15,1.28,1.4)+.007;
    color=pow(max(float3(0),color/(color+.79)),float3(.50));
    return float4(finish(color,i.xy,s),alpha);
}
