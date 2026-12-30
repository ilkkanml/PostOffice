# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the million-letter archive be explored and processed at full scale?
# Date: 2026-12-29
"""Independent envelope paper material. Only executed by the editor build."""
import NightMaterials as finish

PAPER = """
float3 p=(float3)Position;
float3 norm=abs(cross(ddx(p),ddy(p)));
float3 c=Tint.rgb;
float v=p.z*3.1;
float hash=frac(sin(floor(v)*42.31)*12132.92);
float contrast=1.-smoothstep(.12,1.9,fwidth(v));
float grain=frac(sin(dot(floor(p*5.),float3(13.4,7.7,56.1)))*753.4);
float shade=.76+.14*grain;
if (norm.z<max(norm.x,norm.y)){
    float leaf=smoothstep(.05,.21,frac(v));
    shade*=.82+contrast*(leaf*(.4+.43*hash)-.38);
    float band=frac(p.z/12.);
    shade*=.87+.13*smoothstep(0.,.16,band);
    shade*=1.-.34*step(.94,frac(p.z/18.));
}
return float4(c*shade,.81);
"""


def supply(mats):
    u=finish.u
    original=(finish.ROOT,finish.SWATCH,finish.CODE)
    try:
        finish.ROOT='/Game/Night/Stationery'
        finish.CODE=PAPER
        finish.SWATCH={'sheet'+str(i):(c,1,.81,0,.015) for i,c in
                       enumerate(('#E9DABA','#CCB298','#D6CCB9','#F1E6C9','#B2BAB6'))}
        if not finish.A.does_asset_exist(finish.ROOT+'/M_Patina'):
            finish.palette()
        for k in finish.SWATCH:
            mats[k]=u.load_asset(finish.ROOT+'/MI_'+k)
            if not mats[k]:
                raise RuntimeError('Paper asset missing: '+k)
    finally:
        finish.ROOT,finish.SWATCH,finish.CODE=original
