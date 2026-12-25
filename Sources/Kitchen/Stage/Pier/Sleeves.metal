// Elin's sweatshirt in the player's hands. Compiled together with Lake.metal, whose light it uses.
// Sleeves.swift makes the mesh, Tools/Evening/sleeves.py the cloth.
// p.w is the kind of cloth, with the shade on its inside in the fraction: 0 body, 1 hood, 2 pocket,
// 3 cord, 4 sleeve. n.w is the shade on the outside. c is the place on the flat cloth in metres, the
// distance to the ribbing (negative within it) and to the next seam. For the hood and the pocket the
// third lane is the distance to their open edge.
struct ClothVertex {float4 p,n,c;};
// hung is where the cords begin and where each of them ends on the flat front, cords their way across.
// The same numbers as in Sleeves.swift.
struct Held {float4 moved,lens;float3 hung;float cords[2][8];};
struct Cloth {
    float4 clip [[position]];
    float3 pos [[centroid_perspective]],n [[centroid_perspective]];
    float4 c [[centroid_perspective]];
    float2 shade [[centroid_perspective]];
    int kind [[flat]];
};
// It hangs in front of the lens and turns with it. Its size in the picture is always the same, and it
// is a little smaller and closer than it looks, so that it never touches what is behind it.
constant float2 TILT=float2(.43837115,.89879405);
vertex Cloth held(uint id [[vertex_id]],device const ClothVertex* data [[buffer(0)]],
                  constant Shot& s [[buffer(1)]],constant Held& h [[buffer(8)]]) {
    ClothVertex v=data[id];
    float3 q=v.p.xyz-h.lens.xyz,n=v.n.xyz;
    q=float3(q.x,q.y*TILT.x+q.z*TILT.y,q.y*TILT.y-q.z*TILT.x);
    q+=h.moved.xyz;
    n=float3(n.x,n.y*TILT.x+n.z*TILT.y,n.y*TILT.y-n.z*TILT.x);
    q.xy*=h.lens.w;
    float3x3 axes=basis(s);
    Cloth o;
    o.pos=s.eye.xyz+axes*(q*h.moved.w);
    o.clip=project(o.pos,s);
    o.n=axes*n;o.c=v.c;
    o.kind=int(v.p.w);
    o.shade=float2(v.n.w,fract(v.p.w)/.9);
    return o;
}
fragment float4 fleece(Cloth i [[stage_in]],constant Shot& s [[buffer(1)]],texture2d<float> env [[texture(0)]],
                       constant Held& h [[buffer(8)]],bool outer [[front_facing]]) {
    float3 v=normalize(s.eye.xyz-i.pos),n=normalize(i.n);
    float3 px3=dfdx(i.pos),py3=dfdy(i.pos);
    bool inside=!outer;
    if(inside)n=-n;
    n=normalize(n+v*max(0.,.10-dot(n,v)));
    float ao=saturate((inside?i.shade.y:i.shade.x)*1.28);
    float2 st=i.c.xy;
    // The directions on the cloth in which its two coordinates grow.
    float2 sx=dfdx(st),sy=dfdy(st);
    float turn=sx.x*sy.y-sy.x*sx.y;turn=turn<0.?-1.:1.;
    float3 across=(px3*sy.y-py3*sx.y)*turn,along=(py3*sx.x-px3*sy.x)*turn;
    across=normalize(across-n*dot(across,n)+1e-7);along=normalize(along-n*dot(along,n)+1e-7);
    float px=max(max(length(sx),length(sy)),.00004);
    #define FINE(size) saturate(1.6-px*2.2/(size))
    #define LINE(d,w) (1.-smoothstep((w)-px*.5,(w)+px*.9,abs(d)))
    bool cord=i.kind==3,cut=i.kind==0||i.kind==4;
    float rib=cut?smoothstep(.0008,-.0012,i.c.z):0.;
    // Brushed grey yarn with a few lighter and darker threads in it.
    float mottle=noise(rot(st,.4)*190.)*.45+noise(rot(st,1.1)*88.+7.)*.35+noise(rot(st,.8)*470.+3.)*.2*FINE(.002);
    float flecks=noise(st*float2(1500.,420.)+11.)*FINE(.0007);
    float3 base=float3(.488,.480,.465)*(.86+.28*mottle)*(1.+.16*(flecks-.5));
    float3 bump=0.;
    if(cord) {
        // A flat braid.
        float a=st.y*2.*M_PI_F/.0052,b=st.x*2.*M_PI_F/.0085;
        float braid=sin(a+b)*sin(a-b)*FINE(.0026);
        base=float3(.522,.509,.487)*(.92+.16*braid);
        bump+=along*braid*.30;
    }
    // Wales of the jersey, soft from wear.
    if(!cord) {
        float knit=FINE(.0013);
        float wale=st.x*2.*M_PI_F/.00135;
        bump+=across*sin(wale+2.*noise(st*400.))*.10*knit*(1.-rib);
        // Pilling. Turned against the threads, and in two sizes, so that no grid shows.
        for(int k=0;k<2;k++) {
            float2 u=rot(st,.61+1.3*k)*(k==0?330.:710.)+17.*k;
            float here=noise(u);
            bump+=(across*(here-noise(u+rot(float2(.4,0),.61+1.3*k)))+along*(here-noise(u+rot(float2(0,.4),.61+1.3*k))))*(k==0?.20:.16)*FINE(k==0?.0024:.0012);
        }
    }
    // Ribbing: broad cords of knit with deep valleys between them.
    if(rib>.001) {
        float pitch=.0036,a=st.x*2.*M_PI_F/pitch,clear=FINE(pitch*.6);
        float ridge=cos(a);
        bump+=across*sin(a)*.62*rib*clear;
        base*=1.-rib*(.10+clear*.34*smoothstep(.1,-1.,ridge));
        ao*=1.-.25*rib*clear*smoothstep(-.2,-1.,ridge);
    }
    float stitch=0.,groove=0.;
    float path=(st.x*.8+st.y);
    float dash=smoothstep(-.35,.15,sin(path*2.*M_PI_F/.0033));
    dash=mix(.7,dash,FINE(.002));
    if(cut) {
        float seam=i.c.w;
        groove=max(LINE(seam,.0009)*.62,LINE(i.c.z,.0009)*.62);
        // Two rows of stitches beside every seam, on the body only.
        if(i.kind==0)stitch=max(LINE(seam-.0042,.0005),LINE(seam-.0092,.0005))*dash;
        stitch=max(stitch,LINE(i.c.z-.0040,.0005)*dash);
    } else if(i.kind==1) {
        // The hem of the hood, in which the cord runs.
        stitch=LINE(i.c.z-.0240,.0005)*dash;groove=max(LINE(i.c.w,.0009)*.6,.25*LINE(i.c.z-.0244,.0012));
        ao*=mix(.80,1.,smoothstep(.0,.0025,i.c.z));
    } else if(i.kind==2) {
        float open=i.c.z,sewn=i.c.w;
        stitch=max(LINE(open-.0225,.0005),max(LINE(sewn-.0022,.0005),LINE(sewn-.0080,.0005)))*dash;
        ao*=mix(.62,1.,smoothstep(0.,.0014,min(open,sewn)));
        groove=.3*LINE(open-.0229,.0012);
    }
    if(i.kind==0&&!inside) {
        // The shadow round the pocket, darkest under its open edges.
        float2 q=float2(abs(st.x),st.y);
        float2 a=float2(.102,-.338),b=float2(.158,-.452),d=b-a;
        float k=saturate(dot(q-a,d)/dot(d,d));
        float slant=length(q-a-d*k),side=(q.y<b.y&&q.y>-.54)?abs(q.x-b.x):1.,top=q.x<a.x?abs(q.y-a.y):1.;
        ao*=1.-.55*exp(-slant/.0045);
        ao*=1.-.30*exp(-min(side,top)/.0026);
        // And under the cords.
        for(int k=0;k<2;k++) {
            float t=(st.y-h.hung.x)/(h.hung[k+1]-h.hung.x);
            if(t<-.02||t>1.02)continue;
            float at=clamp(t,0.,.999)*7.;int a=int(at);
            float away=st.x-mix(h.cords[k][a],h.cords[k][a+1],at-a);
            ao*=1.-.42*exp(-away*away/.000022)*smoothstep(1.02,.99,t);
        }
    }
    if(inside) {
        // The wrong side is lighter and fluffier, and every seam has an allowance bound with thread. At
        // the neck only slivers of it show, and there the thread would look like a ragged edge.
        bool neck=i.kind==1||(i.kind==0&&st.y>-.045);
        base*=1.06;stitch=0.;
        float seam=i.kind==1?i.c.w:min(i.c.w,cut?abs(i.c.z):1.);
        float bound=neck?0.:1.-smoothstep(.0085-px,.0085+px,seam);
        float loops=sin(path*2.*M_PI_F/.0028+sin(seam*2.*M_PI_F/.0030)*1.6)*FINE(.0018);
        base=mix(base,float3(.565,.555,.530)*(.88+.42*loops),bound*.80);
        bump+=along*loops*.45*bound;
        groove=neck?0.:max(LINE(seam-.0088,.0008)*.6,LINE(seam,.0006)*.5);
    }
    base=mix(base,float3(.585,.575,.548),stitch*.70);
    base*=1.-.50*groove;ao*=1.-.45*groove-.12*stitch;
    n=normalize(n+bump);
    // Fold upon fold throws grey light back into the hollows, so they never turn black.
    float3 bounce=mix(base*1.25,float3(1.),smoothstep(0.,.85,ao));
    float nl=dot(n,sun());
    float open=smoothstep(.55,.95,ao);
    // Brushed cotton scatters what falls on it, so the lake on one side and the west on the other
    // reach round every fold and draw no bands down it.
    float3 round=surround(n,i.pos)*.24+surround(normalize(v+float3(0,0,.55)),i.pos)*.76;
    float3 l=base*(SUNLIGHT*saturate((nl+.45)/1.45)*open*.9+round*ao*bounce);
    // Loose fibres catch a little light along every outline.
    float edge=pow(1.-saturate(dot(n,v)),3.2);
    l+=(base*.85+.01)*edge*round*ao*(cord?.2:.45);
    return record(develop(l),i.clip,s);
    #undef FINE
    #undef LINE
}
