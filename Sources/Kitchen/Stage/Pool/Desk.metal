// Patrik at the desk. He shares the camera, the grain and the developing of the hall.
// His light is baked in Cycles in the hall of the plate, in linear colours.
namespace front {
struct Point {
    packed_float3 p;
    uint n;
    uchar4 weight, joint;
    ushort2 uv;
    uchar4 colour;          // the square root of the albedo, and what it is
    uint a, b, l;           // light: towards the player, towards the queue, mouth open and lids closed
    ushort morph, extra;
};
struct Hair {
    packed_short3 p;
    ushort morph;
    uint a, b;
    uchar width, flags, seed, spare;
};
struct Moment {
    float4 look;            // eyes to his left and up, share of the glance, open mouth
    float4 more;            // closed lids, width of the picture in pixels
    float4 face[3];         // the weights of the eleven expressions
    float4 head;            // joint of the head in the first frame
    float4 eye[2], across, ahead, up;
};
enum Kind {skin, arm, cloth, tipped, button, plate, steel, eye, tooth, tongue, lash};
struct Lit {
    float4 clip [[position]];
    float2 ndc [[center_no_perspective]];
    float3 p, n, rest, light, albedo;
    float2 uv;
    float extra;
    uint kind [[flat]];
};
struct Strand {
    float4 clip [[position]];
    float2 ndc [[center_no_perspective]];
    float3 light;
    float cover;
};
float3 bright(uint c) {
    return float3(c&511u,(c>>9)&511u,(c>>18)&511u)*exp2(float(c>>27)-24.);
}
float3 moved(float3 p, uint m, constant Moment& now, device const packed_short3* morphs) {
    if(m==65535u)return p;
    for(uint i=0;i<11;i++) {
        float w=now.face[i>>2][i&3];
        if(abs(w)>.001)p+=float3(short3(morphs[m*11+i]))*(w*.06/32767.);
    }
    return p;
}
constexpr sampler around(filter::linear,s_address::repeat,t_address::clamp_to_edge);
constexpr sampler fine(filter::linear,mip_filter::linear,max_anisotropy(4));
// The hall from where he stands, from a mirror (0) to chalk (4).
float3 hall(texture2d<float> sheet, float3 d, float level) {
    float2 uv=float2(atan2(d.x,d.y)*.159155+.5,clamp(acos(clamp(d.z,-1.,1.))*.318310,.0105,.9895));
    float row=clamp(level,0.,4.), low=min(3.,floor(row));
    float3 a=sheet.sample(around,float2(uv.x,(uv.y+low)*.2)).rgb;
    float3 b=sheet.sample(around,float2(uv.x,(uv.y+low+1.)*.2)).rgb;
    return mix(a,b,row-low);
}
float grey(float3 c) { return dot(c,float3(.213,.715,.072)); }
// How much of it a surface returns, over a whole lobe.
float mirror(float f0, float rough, float nv) {
    float4 r=rough*float4(-1,-.0275,-.572,.022)+float4(1,.0425,1.04,-.04);
    float a=min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y;
    return f0*(-1.04*a+r.z)+1.04*a+r.w;
}
float3 bumped(float3 n, float3 p, float height) {
    float3 dx=dfdx(p), dy=dfdy(p), a=cross(dy,n), b=cross(n,dx);
    float d=dot(dx,a);
    return normalize(abs(d)*n-sign(d)*(dfdx(height)*a+dfdy(height)*b));
}
float stripe(float edge, float at, float wide, float soft) {
    return 1.-smoothstep(wide-soft*.5,wide+soft*.5,abs(edge-at));
}
float4 printed(float3 light, float2 ndc, float cover, constant Hall& h, texture2d<float> tone) {
    float2 uv=h.crop.xy+ndc*float2(.5,-.5)*h.crop.zw;
    float grain=hash(floor(uv*float2(2160,1080))+floor(h.forward.w*19.)*.37);
    return float4(graded(develop(light,tone),(uv-.5)*float2(1,-.5),grain),cover);
}
}

vertex front::Lit attendant(uint id [[vertex_id]],device const front::Point* data [[buffer(0)]],
                            constant Hall& h [[buffer(1)]],constant float4x4* joints [[buffer(2)]],
                            constant front::Moment& now [[buffer(3)]],
                            device const packed_short3* morphs [[buffer(4)]]) {
    device const front::Point& v=data[id];
    float3 rest=front::moved(float3(v.p),v.morph,now,morphs);
    float3 n=float3(int3(int(v.n<<22)>>22,int(v.n<<12)>>22,int(v.n<<2)>>22))/511.;
    float3 p=0, m=0;
    for(uint i=0;i<4;i++) {
        float w=v.weight[i]/255.;
        if(w<=0.)continue;
        float4x4 j=joints[v.joint[i]];
        p+=w*(j*float4(rest,1)).xyz;
        m+=w*(j*float4(n,0)).xyz;
    }
    uint kind=v.colour.w;
    float extra=v.extra/65535.;
    float3 light=mix(front::bright(v.a),front::bright(v.b),now.look.z);
    float third=kind==front::skin?(extra>.5?now.more.x:now.look.w):
                kind==front::tooth||kind==front::tongue?1.:0.;
    light=mix(light,front::bright(v.l),third);
    float3 c=float3(v.colour.xyz)/255.;
    float4 clip=project(p,h);
    return {clip,clip.xy/clip.w,p,m,float3(v.p),light,c*c,float2(v.uv)/65535.,extra,kind};
}

fragment float4 attendantLight(front::Lit i [[stage_in]],constant Hall& h [[buffer(1)]],
                               constant float4x4& joint [[buffer(2)]],
                               constant front::Moment& now [[buffer(3)]],
                               texture2d<float> atlas [[texture(0)]],texture2d<float> sheet [[texture(1)]],
                               texture2d<float> tone [[texture(2)]]) {
    using namespace front;
    float3 n=normalize(i.n), v=normalize(h.eye.xyz-i.p), light=max(i.light,0.), albedo=i.albedo;
    float3 facet=normalize(cross(dfdx(i.p),dfdy(i.p)));
    facet*=dot(facet,v)<0.?-1.:1.;
    if(dot(n,facet)<-.05) {
        // The inside of the collar and the sleeves.
        n=-n;
        light=hall(sheet,n,4.)*.26;
    }
    float open=saturate(1.15*grey(light)/max(.02,grey(hall(sheet,n,4.))));
    float nv=saturate(dot(n,v));
    float3 c;
    if(i.kind==skin||i.kind==arm) {
        float3 m=n;
        float rough=1.75;
        if(i.kind==skin) {
            // The sheet covers head and throat. The neck below it has its colour from the points.
            float2 on=i.uv*2.-.5, rim=min(on,1.-on);
            float inside=smoothstep(.004,.05,min(rim.x,rim.y));
            on=clamp(on,.002,.998);
            float2 uv=float2(on.x*.5,on.y*.78125);
            albedo=mix(albedo,pow(atlas.sample(fine,uv).rgb,float3(2.2)),inside);
            float relief=mix(.62,atlas.sample(fine,uv+float2(.5,0)).g,inside);
            m=bumped(n,i.p,relief*.00125);
            rough=mix(1.9,1.45,smoothstep(.45,.75,relief));
        } else {
            m=bumped(n,i.p,.00016*cloud(i.rest.xy*620.)+.0005*cloud(i.rest.xy*90.));
            albedo*=.94+.12*cloud(i.rest.xy*float2(75.,58.));
        }
        // Red light has gone farther under the skin, and knows less of its small folds.
        float3 bend=clamp(hall(sheet,m,4.)/max(hall(sheet,n,4.),.01),.6,1.5);
        light*=mix(float3(1),bend,float3(.55,.85,1.));
        nv=saturate(dot(m,v));
        float3 r=reflect(-v,m);
        float3 shine=hall(sheet,r,rough)*mirror(.028,.46,nv)*.72+hall(sheet,r,2.9)*mirror(.028,.68,nv)*.45;
        c=albedo*light+shine*open*open;
    } else if(i.kind==cloth||i.kind==tipped) {
        float3 q=i.rest;
        float far=length(fwidth(q))*1000.;
        // Piqué: small cells in rows, no more than a grain from here.
        float cell=sin(q.x*3700.)*sin(q.z*3300.+1.57*floor(q.x*1178.));
        float weave=cell*saturate(1.3-far*.9);
        float worn=cloud(q.xz*float2(410.,370.))*.6+cloud(q.xz*float2(150.,170.))*.4;
        albedo*=.95+.10*worn+.10*weave;
        float3 m=bumped(n,i.p,.00010*weave+.00003*worn);
        float edge=i.extra*.05, soft=max(fwidth(edge),.0002);
        if(i.kind==tipped) {
            albedo=mix(albedo,float3(.60,.60,.57),.92*stripe(edge,.0044,.0010,soft));
            albedo=mix(albedo,float3(.030,.19,.21),.90*stripe(edge,.0078,.0010,soft));
            albedo*=1.-.45*stripe(edge,.0195,.0006,soft);
        } else {
            albedo*=1.-.35*stripe(edge,.0030,.0004,soft);
        }
        nv=saturate(dot(m,v));
        c=albedo*light*clamp(hall(sheet,m,4.)/max(hall(sheet,n,4.),.01),.6,1.5);
        c+=light*float3(.050,.060,.075)*pow(1.-nv,3.);
        c+=hall(sheet,reflect(-v,m),3.)*mirror(.022,.8,nv)*open*.55;
    } else if(i.kind==eye) {
        int side=i.extra>.5;
        float turn=now.look.x+(side?-.014:.014);
        float3 gaze=(now.across.xyz*sin(turn)+now.ahead.xyz*cos(turn))*cos(now.look.y)+now.up.xyz*sin(now.look.y);
        float3 d=normalize(i.rest-now.eye[side].xyz);
        float along=dot(d,gaze);
        float3 off=(d-gaze*along)/.475;
        float r=along>0.?length(off):9., soft=clamp(fwidth(r),.02,.3);
        float a=atan2(dot(off,now.up.xyz),dot(off,now.across.xyz));
        float fibre=cloud(float2(a*9.+side*7.,r*2.))*.6+cloud(float2(a*23.,r*3.+4.))*.4;
        float3 iris=mix(float3(.150,.140,.105),float3(.105,.135,.150),smoothstep(.42,.70,r+.12*fibre));
        iris*=.55+.95*fibre;
        iris*=1.-.72*smoothstep(.74,1.,r);
        // Light from above gathers at the bottom of the iris.
        iris*=1.+.55*smoothstep(.1,-.8,dot(off,now.up.xyz));
        iris=mix(float3(.004),iris,smoothstep(.36-soft,.36+soft,r));
        float3 white=albedo*mix(float3(1.),float3(1.02,.86,.82),smoothstep(1.3,2.0,r));
        float3 ball=mix(iris,white,smoothstep(.98-soft,1.05+soft,r));
        // The cornea stands out from the ball, and shows the hall smaller.
        float3 m=r<1.15?normalize(n+.30*(joint*float4(off,0)).xyz):n;
        nv=saturate(dot(m,v));
        c=ball*light+hall(sheet,reflect(-v,m),0.)*mirror(.032,.08,nv)*smoothstep(.10,.55,open)*(r<1.1?1.:.55);
    } else if(i.kind==tooth||i.kind==tongue) {
        c=albedo*light*.78+hall(sheet,reflect(-v,n),1.)*mirror(.04,.3,nv)*open*open*.6;
    } else if(i.kind==plate) {
        float2 uv=float2(i.uv.x*.5,(1200.+(1.-i.uv.y)*336.)/1536.);
        albedo=pow(atlas.sample(fine,uv).rgb,float3(2.2))*.86;
        c=albedo*light+hall(sheet,reflect(-v,n),.8)*mirror(.042,.2,nv)*open*.8;
    } else {
        float3 r=reflect(-v,n);
        c=i.kind==steel?hall(sheet,r,1.3)*albedo*1.3*open+albedo*light*.2
                       :albedo*light+hall(sheet,r,.9)*mirror(.045,.25,nv)*open;
    }
    return printed(c,i.ndc,1.,h,tone);
}

fragment float4 attendantLash(front::Lit i [[stage_in]],constant Hall& h [[buffer(1)]],
                              texture2d<float> card [[texture(0)]],texture2d<float> tone [[texture(2)]]) {
    // The lower ones are short and fair.
    float cover=card.sample(front::fine,i.uv).a*mix(.38,.80,i.extra);
    if(cover<.04)discard_fragment();
    return front::printed(i.albedo*i.light,i.ndc,cover,h,tone);
}

// A hair is much thinner than a pixel. It is drawn one pixel wide and covers as much of it
// as it should, so that it neither breaks up nor crawls.
vertex front::Strand attendantHair(uint id [[vertex_id]],device const front::Hair* data [[buffer(0)]],
                                   constant Hall& h [[buffer(1)]],constant float4x4* joints [[buffer(2)]],
                                   constant front::Moment& now [[buffer(3)]],
                                   device const packed_short3* morphs [[buffer(4)]]) {
    uint k=id/2;
    device const front::Hair& a=data[k];
    device const front::Hair& before=data[a.flags&4?k:k-1];
    device const front::Hair& after=data[a.flags&8?k:k+1];
    constexpr float span=.25/32767.;
    float3 p=float3(short3(a.p))*span, d=(float3(short3(after.p))-float3(short3(before.p)))*span;
    p=front::moved(p+now.head.xyz,a.morph,now,morphs);
    p=(joints[4]*float4(p,1)).xyz;
    d=(joints[4]*float4(d,0)).xyz;
    float4 clip=project(p,h), on=project(p+d*.2,h);
    float2 picture=float2(now.more.y,now.more.y/h.right.w)*.5;
    float2 way=(on.xy/on.w-clip.xy/clip.w)*picture;
    way=length(way)>1e-4?normalize(way):float2(0,1);
    float wide=a.width/255.*.001*h.eye.w/h.crop.z*now.more.y/clip.w;
    float drawn=max(wide,1.05);
    clip.xy+=float2(-way.y,way.x)*(id&1?.5:-.5)*drawn/picture*clip.w;
    // Four samples can show five shades. Hairs next to each other take turns.
    float cover=min(1.,floor(saturate(wide/drawn*1.25)*4.+a.seed/255.)/4.+.02);
    return {clip,clip.xy/clip.w,mix(front::bright(a.a),front::bright(a.b),now.look.z),cover};
}
fragment float4 attendantStrand(front::Strand i [[stage_in]],constant Hall& h [[buffer(1)]],
                                texture2d<float> tone [[texture(2)]]) {
    if(i.cover<.1)discard_fragment();
    return front::printed(i.light,i.ndc,i.cover,h,tone);
}

// The counter, the screen with its foot, and the card reader stand in front of him.
// They are in the plate. Only their depth is drawn. Their edges are as round as in hall.py:
// sharp ones would cut him off before the picture of them begins.
// The screen is half a pixel smaller, because its edge in the plate is soft.
constant float3 deskMiddle[4]={{8.45,-4.353,1.344},{7.936,-4.35,1.727},{7.936,-4.35,1.569},{8.892,-4.214,1.421}};
constant float4 deskSize[4]={{4.113,.62,.107,.017},{.5905,.08,.3725,.014},{.114,.23,.36,.014},{.09,.13,.045,.006}};
constant uchar2 deskCell[6]={{0,0},{1,0},{0,1},{0,1},{1,0},{1,1}};
vertex float4 attendantCounter(uint id [[vertex_id]],uint box [[instance_id]],constant Hall& h [[buffer(1)]]) {
    // Six sides of seven by seven cells, three of them on each side for the rounding.
    uint side=id/294, cell=id/6%49, axis=side/2;
    uint2 g=uint2(cell%7,cell/7)+uint2(deskCell[id%6]);
    float3 whole=deskSize[box].xyz*.5, flat=whole-deskSize[box].w, p;
    float2 along=select(float2(g)-4.,3.-float2(g),g<4u);
    along=tan(along*(M_PI_F/12.))*deskSize[box].w;
    p[axis]=side&1?whole[axis]:-whole[axis];
    for(uint i=0;i<2;i++) {
        uint a=(axis+1+i)%3;
        p[a]=(flat[a]+along[i])*(g[i]<4?-1.:1.);
    }
    float3 inside=clamp(p,-flat,flat);
    p=inside+normalize(p-inside)*deskSize[box].w;
    if(box==1)p.yz=rotate(p.yz,-.174);
    return project(deskMiddle[box]+p,h);
}
