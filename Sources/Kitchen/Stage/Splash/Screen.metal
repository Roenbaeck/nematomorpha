#include <metal_stdlib>
using namespace metal;

struct Glass { float4 full, left, right, lens; };
struct Pixel { float4 clip [[position]]; float2 uv; };

vertex Pixel glass(uint id [[vertex_id]]) {
    float2 xy=float2(id==1 ? 3:-1,id==2?3:-1);
    return {float4(xy,0,1),xy*float2(.5,-.5)+.5};
}

fragment float4 film(Pixel i [[stage_in]],constant Glass& s [[buffer(0)]],
                     texture2d<float> picture [[texture(0)]]) {
    constexpr sampler image(filter::linear,address::clamp_to_edge);
    float2 p=i.uv;
    float2 uv=(p-s.full.xy)/s.full.zw;
    if(s.lens.w>.5) {
        // The only attachment in our outgoing message is the approved still.
        float2 size=float2(.406*s.lens.x,.406*s.lens.x*9./16.);
        float2 q=(p-float2(.704,.528))*float2(s.lens.x,1.);
        uv=q/size+.5;
        float2 edge=abs(q)-size*.5+.036;
        float mask=1.-smoothstep(.035,.037,length(max(0.,edge)));
        float3 coal=mix(float3(.061,.091,.102),float3(.025,.046,.054),p.y);
        return float4(mix(coal,picture.sample(image,uv).rgb,mask),1.);
    }
    if(s.lens.z>.5) {
        float4 crop=p.x<.5?s.left:s.right;
        uv=crop.xy+float2(fract(2.*p.x),p.y)*crop.zw;
        if(abs(p.x-.5)*s.lens.x*s.lens.y<1.6)return float4(.04,.05,.06,1.);
    } else if(any(uv<0.)||any(uv>1.)) {
        // A dim reflection beyond the print leaves both edges of the original in view.
        float3 light=0.;
        for(int k=0;k<12;k++) {
            float a=2.39996*k;
            light+=picture.sample(image,p+float2(cos(a),sin(a))*.013*sqrt(float(k))).rgb;
        }
        return float4(light*(.16/12.)+float3(.008,.015,.017),1.);
    }
    return float4(picture.sample(image,uv).rgb,1.);
}
