// Everybody but Elin. Compiled together with Lake.metal, whose light, water and shadows it uses.
// Kinds: 16 skin, 17 cloth, 18 hair, 19 eyes. Tools/Cast/cast.py explains the lanes.
// How far the mouth and the eyelids have moved, how high the clothes are soaked in metres above
// the soles, and how wet the hair is.
struct Guise {float mouth,lids,soaked,hair;};
vertex Person enact(uint id [[vertex_id]],device const PersonVertex* data [[buffer(0)]],
                    constant Shot& s [[buffer(1)]],device const float4x4* poses [[buffer(2)]],
                    constant Guise& g [[buffer(5)]],constant Stir& q [[buffer(6)]],
                    constant float2& level [[buffer(7)]]) {
    PersonVertex v=data[id];
    int kind=int(v.p.w+.5);
    float3 pt=v.p.xyz;
    if(kind==16) {
        pt+=v.jaw.xyz*g.mouth;
    }
    // Lids and lashes.
    if(kind==16||kind==18)pt.yz+=v.blink*g.lids;
    uint4 j=uint4(v.joint,v.joint>>8,v.joint>>16,v.joint>>24)&255u;
    float4 w=unpack_unorm4x8_to_float(v.weight);
    float4x4 skin=poses[j.x]*w.x+poses[j.y]*w.y+poses[j.z]*w.z+poses[j.w]*w.w;
    float3 p=refracted((skin*float4(pt,1.)).xyz,s);
    Person o;
    o.clip=project(p,s);o.pos=p;o.cut=p.z*level.x+level.y;
    o.n=(skin*float4(v.n.xyz,0.)).xyz;o.soft=o.n;
    o.rest=v.p.xyz;
    o.uv=v.uv;
    o.a=float4(v.jaw.xyz,v.n.w);
    o.b=v.smile;
    o.kind=kind;
    return o;
}
// The edge of the wet part wanders with the cloth. It darkens at once and dries slowly.
float soaking(Person i,constant Guise& g) {
    float edge=.05*(noise(float2(i.rest.x*19.+i.rest.y*23.,i.rest.z*7.))-.5)+.02*(noise(i.rest.xz*90.)-.5);
    return smoothstep(.022,-.012,i.rest.z-g.soaked-edge);
}
float3 bare(Person i,constant Shot& s,constant Guise& g,float3 v,float cast,texture2d<float> skin,texture2d<float> env) {
    float3 base=pow(skin.sample(tex,i.uv.xy).rgb,float3(2.2))*float3(.98,.735,.60)*i.b.xyz;
    float2 q=float2(i.rest.x+i.rest.y*.6,i.rest.z);
    float grain=0.;
#ifdef DUSK
    // Here people stand within arm's reach. What the soft photograph of the skin shows is drawn more
    // sharply, and pores come out between.
    float near=1.-smoothstep(.0006,.0020,length(fwidth(i.rest)));
    if(near>0.) {
        float3 c=skin.sample(tex,i.uv.xy,level(0.)).rgb,wide=skin.sample(tex,i.uv.xy,level(3.)).rgb;
        base*=mix(float3(1.),clamp(pow(c/max(wide,.02),float3(1.5)),.55,1.25),near);
        grain=near*(noise(q*1500.)*.6+noise(q*float2(2600.,2300.)+7.)*.4-.5);
        base*=1.+grain*float3(.14,.19,.19);
    }
#endif
    base*=1.+float3(.05,-.07,-.08)*(noise(q*38.)*.6+noise(q*120.)*.4-.5);
    // Brows, stubble and the hair on chest and shins.
    float hairs=saturate(i.b.w*(.55+.9*noise(q*float2(310.,140.))));
    base=mix(base,float3(.050,.034,.024),hairs*.86);
    float3 n=normalize(i.n);
    float wet=soaking(i,g);
    float3 fine=normalize(n+.05*float3(noise(q*420.)-.5,noise(q*420.+9.)-.5,noise(q*420.+21.)-.5)+.10*grain);
    return skinLight(base,n,fine,n,v,i.pos,cast,i.a.w,.42-.18*wet,(.62+1.35*wet)*(1.-.7*hairs),env);
}
float3 dressed(Person i,constant Shot& s,constant Guise& g,float3 v,float cast,texture2d<float> env) {
    float3 q=i.a.xyz,n=normalize(i.n),base=i.b.xyz;
    float2 st=i.uv.xy;
    int pattern=int(i.uv.z+.5);
    float hem=i.b.w,px=max(max(fwidth(st.x),fwidth(st.y)),.0003);
    float close=saturate(1.5-px*900.);
    float rough=.54,shine=.34,fuzz=1.,crease=.5,band=0.;
    #define STRIPE(d,w) (1.-smoothstep((w)-px*.6,(w)+px*.6,abs(d)))
    float yarn=(sin(st.x*1500.)*sin(st.y*1500.)*.5+noise(st*330.)-.5)*close;
    if(pattern==1) {
        // A pale cotton check: grey-blue lines both ways, with a finer rust line between them.
        float2 f=(fract(st/.026)-.5)*.026,h=(fract(st/.026+.5)-.5)*.026;
        float2 broad=float2(STRIPE(f.x,.0034),STRIPE(f.y,.0034)),thin=float2(STRIPE(h.x,.0008),STRIPE(h.y,.0008));
        // Far off the lines melt into the tint they add up to.
        float far=smoothstep(.0045,.013,px);
        broad=mix(broad,float2(.26),far);thin=mix(thin,float2(.06),far);
        base*=mix(float3(1.),float3(.42,.53,.68),broad.x*.62)*mix(float3(1.),float3(.42,.53,.68),broad.y*.62);
        base*=mix(float3(1.),float3(.80,.52,.42),max(thin.x,thin.y)*.6);
        crease=.85;
    } else if(pattern==2) {
        float twill=sin((st.x+st.y*.62)*2300.)*close;
        float worn=noise(st*float2(9.,5.))*.6+noise(st*41.)*.4;
        base*=(.72+.56*worn)*(1.+.20*twill);
        yarn=twill*.6;crease=.55;
    } else if(pattern==3) {
        band=i.uv.w;
        base=mix(base,float3(.52,.55,.57),band);
        shine=mix(.7,2.2,band);rough=mix(.42,.30,band);crease=.6;fuzz=.4;
#ifdef DUSK
        base*=.62;
#endif
    } else if(pattern==4) {rough=.30;shine=1.1;fuzz=0.;crease=.15;yarn=(noise(st*420.)-.5)*close*.4;}
    else if(pattern==5) {rough=.36;shine=.75;fuzz=.4;crease=.22;yarn*=.4;}
    else if(pattern==6) {
        rough=.70;shine=.10;fuzz=2.1;crease=.4;
        base*=.80+.40*noise(st*float2(260.,70.));
        // Two woven stripes near the edge.
        base=mix(base,float3(.055,.065,.085),STRIPE(hem-.055,.010)*.8);
    } else if(pattern==7) {
        // Blue stripes on white, a broad one and a thin one.
        float f=(fract(st.x/.0145)-.5)*.0145,far=smoothstep(.0025,.0075,px);
        float broad=mix(STRIPE(f,.0030),.41,far),thin=mix(STRIPE(abs(f)-.0058,.0004),.11,far);
        base*=mix(float3(1.),float3(.14,.27,.52),saturate(broad+thin*.7)*.86);
        crease=.80;
    } else if(pattern==8) {
        // Brushed cotton, knitted in ribs at the cuffs and the waist.
        float rib=sin(st.x*1050.)*saturate(1.5-px*420.)*smoothstep(.064,.060,hem);
        base*=(1.+.17*rib)*(.90+.20*noise(st*float2(420.,150.)));
        yarn=yarn*.6+rib*1.6;rough=.70;shine=.12;fuzz=1.7;crease=.55;
    }
    if((pattern<4&&pattern!=3)||pattern==7)base*=1.-.32*STRIPE(hem-.012,.0007)*close;
    float2 broadly=q.xz*float2(17.,13.)+q.y*11.;
    base*=(.86+.28*(noise(broadly)*.6+noise(q.xz*float2(61.,49.)+q.y*30.)*.4))*(1.+.18*yarn);
    float wet=soaking(i,g);
    // Folds, smoother where the wet cloth clings.
    float2 u=float2(q.x+q.y*.8,q.z)*float2(30.,64.);float e=.24;
    float a=noise(u),b=noise(u+float2(e,0)),c=noise(u+float2(0,e));
    float3 across=normalize(cross(n,float3(.1,.05,1.)));
    n=normalize(n+(across*(a-b)+cross(across,n)*(a-c))*crease*mix(.75,.42,wet)+yarn*.035);
    base*=mix(1.,.40,wet);
    float ao=i.a.w*mix(.74,1.,smoothstep(0.,.006,hem));
    float nl=dot(n,sun());
    float3 l=base*(SUNLIGHT*saturate((nl+.10)/1.10)*cast+surround(n,i.pos)*ao);
    float edge=pow(1.-saturate(dot(n,v)),3.2);
    l+=(base*.9+.014)*edge*fuzz*(surround(n,i.pos)+SUNLIGHT*.35*cast*saturate(nl+.3))*ao*(1.-.6*wet);
    l+=SUNLIGHT*cast*ggx(n,sun(),v,mix(rough,.25,wet))*mix(shine,max(shine,1.5),wet);
    l+=mirrorSky(env,reflect(-v,n),5.4)*max(wet,pattern==4?.55:0.)*(.03+.30*edge)*ao;
    // Reflective tape throws the sky and the lamps straight back.
#ifdef DUSK
    if(band>.02)l+=band*(.04+.09*saturate(dot(n,v)))*float3(.80,.90,1.)*ao;
#else
    if(band>.02)l+=band*(.10+.22*saturate(dot(n,v)))*float3(.86,.93,1.)*ao;
#endif
    return l;
    #undef STRIPE
}
float3 gaze(Person i,constant Shot& s,float3 v,float cast,texture2d<float> iris,texture2d<float> env) {
    float2 u=i.uv.xy-(i.rest.x>0.?float2(.294,.707):float2(.707,.294));
    float r=length(u)/.125;
    float3 pattern=iris.sample(tex,i.uv.xy).rgb,n=normalize(i.n);
    float3 colour=mix(float3(.085,.110,.105),float3(.27,.36,.36),pattern.r)*i.b.xyz;
    colour=mix(float3(.004),colour*mix(1.,.22,smoothstep(.70,.98,r)),smoothstep(.37,.44,r));
    float3 base=mix(float3(.50,.455,.43),colour,1.-smoothstep(.92,1.05,r));
    float3 l=base*(SUNLIGHT*.5*saturate(dot(n,sun())+.3)*max(cast,.25)+surround(n,i.pos)*.8)*.72;
    return l+mirrorSky(env,reflect(-v,n),3.2)*.045;
}
Covered layered(float3 l,float cover,float shift,Person i,constant Shot& s) {
    int count=int(s.dimensions.z+.5);
    float threshold=dither(i.clip.xy+shift);
    uint mask=0;
    for(int k=0;k<count;k++)if(cover*count>k+threshold)mask|=1u<<k;
    if(mask==0)discard_fragment();
    return {record(develop(l),i.clip,s),mask};
}
#define COMPANY Person i [[stage_in]],constant Shot& s [[buffer(1)]],constant Guise& g [[buffer(5)]],\
    constant Stir& q [[buffer(6)]],texture2d<float> env [[texture(0)]],\
    depth2d<float> depth [[texture(4)]],depth2d<float> portrait [[texture(11)]]
float3 someone(Person i,constant Shot& s,constant Guise& g,constant Stir& q,texture2d<float> env,
               depth2d<float> depth,depth2d<float> portrait,texture2d<float> skin,texture2d<float> iris,bool clockwise) {
    float3 v=normalize(s.eye.xyz-i.pos),n=normalize(i.n);
    float3 flat=ironed(n,i.pos,v);
    bool out=outside(clockwise,s);
    if(i.kind==17&&out)i.n=n=flat;
    // The inside of a sleeve, a collar or a blanket.
    bool inside=i.kind==17&&!out&&dot(n,v)<-.12;
#ifdef DUSK
    // Wool is a single sheet with a hem. The crest of a fold seen from within must not catch the light.
    if(i.kind==17&&!out&&int(i.uv.z+.5)==6)inside=true;
#endif
    if(inside)i.n=-i.n;
    float cast=shadow(depth,portrait,i.pos,normalize(i.n),i.clip.xy,s);
    float3 l;
    if(i.kind==16) {
        l=bare(i,s,g,v,cast,skin,env);
#ifdef DUSK
        // In blue light the red of a cheek is much weaker than in the sun.
#ifdef WHITE
        l=mix(l,dot(l,float3(.219,.698,.083))*float3(1.12,.98,.90),.12);
#else
        l=mix(l,dot(l,float3(.219,.698,.083))*float3(1.12,.98,.90),.30);
#endif
#endif
    }
    else if(i.kind==19)l=gaze(i,s,v,cast,iris,env);
    else l=dressed(i,s,g,v,cast,env)*(inside?.42:1.);
    if(q.beacon.w>0.)l+=(i.kind==17?i.b.xyz:float3(.5))*1.6*flash(i.pos,n,q);
#ifdef DUSK
    l+=(i.kind==17?i.b.xyz:float3(.5,.36,.29))*torchlight(n,i.pos,s);
#endif
    return l;
}
// The same division as for Elin: this for all that is clear of the water, the next for the rest.
fragment float4 resident(COMPANY,texture2d<float> skin [[texture(1)]],texture2d<float> iris [[texture(9)]],
                         texture2d<float> display [[texture(18)]],bool clockwise [[front_facing]]) {
    if(i.kind==20) {
        // The playing photograph is lit from behind, with a little daylight on the glass.
        constexpr sampler film(filter::linear,address::clamp_to_edge);
        float3 eye=normalize(s.eye.xyz-i.pos);
        float incidence=saturate(dot(eye,normalize(i.n)));
        float3 colour=display.sample(film,i.uv.xy).rgb;
        if(abs(i.uv.x-.5)>.5)colour=.016;
        float3 sky=float3(.58,.68,.77);
        return record(mix(colour*.91,sky,.09+.49*pow(1.-incidence,4.)),i.clip,s);
    }
    return record(develop(someone(i,s,g,q,env,depth,portrait,skin,iris,clockwise)),i.clip,s);
}
fragment Covered wader(COMPANY,texture2d<float> skin [[texture(1)]],texture2d<float> iris [[texture(9)]],
                       bool clockwise [[front_facing]]) {
    if(i.pos.z<-1.)discard_fragment();
    float3 l=someone(i,s,g,q,env,depth,portrait,skin,iris,clockwise);
    float cover=standing(l,i.pos,s,q);
    return layered(l,cover,0.,i,s);
}
fragment Covered crown(COMPANY,texture2d<float> strands [[texture(17)]]) {
    if(i.pos.z<(s.take.w<1.5?0.:-.6))discard_fragment();
    float3 v=normalize(s.eye.xyz-i.pos);
    float4 t=strands.sample(tex,i.uv.xy);
    float cover=smoothstep(.16,.58,t.a);
    if(cover<.02)discard_fragment();
    float cast=shadow(depth,portrait,i.pos,normalize(i.n)*2.,i.clip.xy,s);
    float3 n=faceforward(normalize(i.n),-v,normalize(i.n));
    float wet=g.hair;
    // The strands run down the sheet. Their relief comes from the sheet itself, and finer hairs
    // between them appear as the lens comes closer.
    float px=max(fwidth(i.uv.x)*1024.,.05);
    float left=strands.sample(tex,i.uv.xy-float2(.0022,0)).r,right=strands.sample(tex,i.uv.xy+float2(.0022,0)).r;
    float hairs=(noise(float2(i.uv.x*1500.,i.uv.y*22.))-.5)*(1.-smoothstep(.35,1.6,px));
    float locks=noise(float2(i.uv.x*95.,i.uv.y*3.+i.rest.x*9.))-.5;
    float3 along=normalize(float3(.12,.10,1.)-n*dot(float3(.12,.10,1.),n)),side=cross(n,along);
    n=normalize(n+side*((left-right)*1.5+locks*.55+hairs*.35));
    float strand=saturate(.5+(t.r-.5)*1.5+hairs*.34+locks*.30);
    float3 pigment=i.b.xyz*(.22+1.45*strand*strand+.25*strand)*mix(.66,1.10,i.b.w)*mix(1.,.40,wet);
    float nl=dot(n,sun());
    float3 l=pigment*(SUNLIGHT*saturate((nl+.28)/1.28)*cast+surround(n,i.pos)*i.a.w*(.55+.6*strand));
    float3 h=normalize(v+sun());
    float a=dot(normalize(along+n*(.06+.16*(strand-.5))),h),b=dot(normalize(along-n*.16),h);
    float lit=saturate(nl+.25)*cast*(.35+1.1*strand);
    l+=SUNLIGHT*lit*((.030+.07*wet)*exp(-a*a*mix(110.,260.,wet))+pigment*1.2*exp(-b*b*40.));
    float rim=pow(1.-saturate(dot(normalize(i.n),v)),3.);
    l+=(pigment*2.+.008)*SUNLIGHT*rim*saturate(.45+dot(-v,sun())+.4*nl)*cast;
    // Thin at the ends and along the outline, so the head does not wear a cap.
    cover*=mix(1.,smoothstep(.0,.62,t.a+hairs*.5+(strand-.5)*.5),max(rim,smoothstep(.55,1.,i.b.w)));
    if(q.beacon.w>0.)l+=pigment*2.*flash(i.pos,n,q);
    cover*=standing(l,i.pos,s,q);
    return layered(l,cover,float(i.kind*7),i,s);
}
