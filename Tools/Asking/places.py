"""Where the things from Maj's tin lie when she has tipped them out, and where the phone lies on the wall: writes Asking/Places.json.

    /usr/bin/python3 Tools/Asking/places.py

World metres and radians, z up, the lake at 0. SPOTS below are in the kiosk's own axes (yard), as in README.md, and world.py reads them too: the
cord has been let fall over the floats and the lid just as they lie here."""
from pathlib import Path
import json, math, os
from math import sin, cos, pi, hypot
root=Path(__file__).resolve().parents[2]
TURN=math.radians(-78);YARD=.62
def world(x,y,z):return (-9.2+.20791*x+.97815*y,-4.5-.97815*x+.20791*y,YARD+z)
# The outer boards of the counter. The strip inside y 0 lies 6 mm lower, and nothing may lie across that step.
COUNTER=1.0210
# The floor of the lid above the counter, for what lies in it at first.
TRAY=.0010
LID=(.100,.205,.07);SIZE=(.120,.088)
# x, y, turn, height above the counter, radius of its outline; then where a tap sends it, clear of the lid.
SPOTS=dict(
    lid=(*LID,0.,.074,None),
    float1=(.079,.219,.50,TRAY,.024,(-.040,.196)),
    float2=(.117,.184,-.33,TRAY,.036,(.206,.222)),
    float3=(.137,.221,1.15,TRAY,.016,(.190,.302)),
    cord=(.100,.203,0.,0.,.058,(-.078,.288)),
    tin=(.318,.118,.30,0.,.073,None),
    spoon=(.262,.262,-.55,0.,.030,None),
    swivels=(-.105,.125,.22,0.,.036,None))
# The phone lies on rough granite, clear of the joint at yard y -0.82. It rests on the three highest points under it, which tilts it by a degree and
# a half: turned as below, its middle is at this height, and it rises by PITCH towards its top and falls by ROLL towards its right side.
PHONE=(-3.40,-.70,.4379);LEAN=-.35;PITCH,ROLL=.005,.0275
def corners(x,y,a,w,d):return [(x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
def apart(p,x,y,a,w,d):
    """How far a point is from a rectangle."""
    u,v=cos(a)*(p[0]-x)+sin(a)*(p[1]-y),-sin(a)*(p[0]-x)+cos(a)*(p[1]-y);return hypot(max(0,abs(u)-w/2),max(0,abs(v)-d/2))
def check():
    """Nothing may touch anything else once it has been moved aside, nor the plates of the card reader, the bell and the small change."""
    at={n:(s[5] or s[:2],s[4]) for n,s in SPOTS.items() if n not in ('lid','tin')};names=list(at)
    for i,n in enumerate(names):
        p,r=at[n];x,y,a,*_=SPOTS['lid'];free=apart(p,x,y,a,*SIZE)-r;assert free>.004,(n,'lid',free)
        x,y,a,*_=SPOTS['tin'];free=apart(p,x,y,a,.118,.086)-r;assert free>.002,(n,'tin',free)
        assert p[1]-r>.030 and p[1]+r<.44,(n,'edge')
        for x in (-.48,.48):assert apart(p,x,.13,0,.124,.05)>r,(n,'plate')
        for m in names[i+1:]:q,s=at[m];free=math.dist(p,q)-r-s;assert free>.001,(n,m,free)
def main():
    check();things={}
    for n,(x,y,a,z,r,free) in SPOTS.items():
        things[n]=dict(at=[round(q,4) for q in world(x,y,COUNTER+z)],turn=round(a+TURN,4),radius=r)
        if free:things[n]['free']=[round(q,4) for q in world(*free,COUNTER)]
    x,y,z=PHONE;out=Path(os.environ.get('OUT') or root/'Sources/Kitchen/Stage/Asking');file=out/'Places.json';old=json.loads(file.read_text()) if file.exists() else {}
    # Its top points to the lake, world +y, and its foot a little towards the player, who sits to the left of it.
    d=dict(counter=round(YARD+COUNTER,4),between=[*[round(q,4) for q in world(x,y,z)],LEAN,PITCH,ROLL],things=things)
    if 'knot' in old:d['knot']=old['knot']
    file.write_text(json.dumps(d,indent=1)+'\n');print(json.dumps(d))
if __name__=='__main__':main()
