"""Two ordinary estate cars at the side of the forest road, cut from the shell of the ambulance as the vans are.

The siblings' is silver and some fifteen years old. Nils drives a square one from the early nineties with a tow bar.
"""
import math
from math import sin, cos, pi
import numpy as np
import mesh, ambulance, vans
from mesh import *
from ambulance import curve, panel, framed, seam, skin, pod, lathe, form
from vans import pane, handle, wipers, DOOR, SLIDE, SIDE, SCREENS, BACK, PLATES
from land import ground
BLACK=(.055,.057,.062);RUBBER=(.036,.037,.040);SILVER=(.60,.62,.63);AMBER=(.90,.42,.07);TAIL_=(.50,.050,.042);CLEAR=(.70,.72,.72)
ROUND=dict(
    WIDE=curve([(.19,.79),(.26,.845),(.40,.872),(.62,.886),(.80,.880),(.92,.864),(1.0,.838),(1.20,.765),(1.36,.695),(1.41,.645),(1.45,.55),(1.475,.38),(1.488,.19),(1.495,0)],.008),
    NOSE=curve([(.19,2.18),(.26,2.27),(.42,2.31),(.60,2.29),(.70,2.21),(.76,2.05),(.82,1.80),(.88,1.46),(.93,1.16),(.965,1.02),(1.0,.955),(1.36,.36),(1.42,.17),(1.455,-.03),(1.478,-.32),(1.495,-.80)],.009),
    TAIL=curve([(.19,-2.18),(.30,-2.27),(.55,-2.30),(.66,-2.27),(.92,-2.235),(1.02,-2.19),(1.34,-1.97),(1.42,-1.90),(1.455,-1.76),(1.478,-1.42),(1.495,-1.0)],.009),
    CORNER=curve([(.19,.34),(.62,.38),(.74,.40),(.90,.46),(1.0,.40),(1.495,.36)],.03),
    AXLES=(1.35,-1.30),WHEEL=.315,ARCH=.362,
    LEVELS=(.19,.23,.28,.36,.46,.56,.64,.70,.74,.78,.82,.86,.90,.93,.96,.985,1.01,1.05,1.13,1.24,1.34,1.385,1.415,1.44,1.458,1.472,1.483,1.491,1.495),
    STATIONS=(-2.17,-2.02,-1.85,-.88,-.6,-.3,0,.3,.6,.92))
SQUARE=dict(
    WIDE=curve([(.20,.80),(.28,.848),(.45,.872),(.70,.876),(.88,.868),(.95,.850),(1.20,.782),(1.34,.728),(1.385,.680),(1.415,.58),(1.435,.40),(1.446,.20),(1.452,0)],.007),
    NOSE=curve([(.20,2.24),(.28,2.33),(.38,2.36),(.55,2.35),(.72,2.31),(.79,2.22),(.83,2.02),(.87,1.66),(.905,1.30),(.935,1.12),(.965,1.05),(1.33,.47),(1.39,.29),(1.42,.09),(1.44,-.24),(1.452,-.75)],.007),
    TAIL=curve([(.20,-2.24),(.30,-2.36),(.55,-2.37),(.60,-2.33),(.92,-2.31),(1.32,-2.15),(1.385,-2.10),(1.42,-1.97),(1.44,-1.6),(1.452,-1.15)],.007),
    CORNER=curve([(.20,.26),(.70,.27),(.86,.30),(.98,.30),(1.452,.30)],.03),
    AXLES=(1.42,-1.35),WHEEL=.312,ARCH=.362,
    LEVELS=(.20,.24,.29,.37,.47,.56,.64,.70,.74,.77,.80,.83,.86,.89,.92,.945,.97,1.0,1.08,1.20,1.32,1.365,1.395,1.415,1.43,1.44,1.447,1.452),
    STATIONS=(-2.25,-2.1,-1.9,-.93,-.6,-.3,0,.3,.6,.98))
def bright(o,s):
    """A cast rim with seven spokes."""
    lathe(o,s,[(.086,.212),(.084,.202),(.046,.194),(.030,.186)],SILVER,METAL);lathe(o,s,[(.014,.186),(.016,.150),(.018,.060)],(.15,.15,.155),METAL,24)
    for k in range(7):t=k*2*pi/7+.2;e=lambda r,u:np.array([o[0],o[1]+r*cos(u),o[2]+r*sin(u)]);rod(e(.045,t)+[s*.068,0,0],e(.200,t)+[s*.076,0,0],.019,SILVER,METAL,6,.016)
    rod((o[0]+s*.050,*o[1:]),(o[0]+s*.082,*o[1:]),.052,SILVER,METAL,16,.046);rod((o[0]+s*.082,*o[1:]),(o[0]+s*.085,*o[1:]),.030,(.12,.13,.14),PLAIN,14)
def cover(o,s):
    """A steel wheel under a plastic cover, scratched and a little grey."""
    lathe(o,s,[(.086,.214),(.090,.205),(.082,.196),(.074,.150),(.080,.080),(.082,.004)],(.52,.535,.54),PLAIN)
    for k in range(12):t=k*pi/6;c=np.array([o[0]+s*.0785,o[1]+.158*cos(t),o[2]+.158*sin(t)]);rod(c,c+[s*.002,0,0],.017,(.07,.07,.075),PLAIN,10)
def wheels(track,rim,turn=.0,lip=BLACK):
    A=ambulance;R_,W=A.WHEEL,A.ARCH
    for y in A.AXLES:
        for s in (-1,1):
            q=np.linspace(-.18,pi+.18,17);r=W-.004;pts=np.array([[(s*x,y+r*cos(t),R_+r*sin(t)) for t in q] for x in (track+.13,.54)]);mesh.sheet(pts,(.035,.035,.036),PLAIN,0,flip=s<0);box((s*.535,y,.42),(.02,2*W-.03,.42),(.03,.03,.031))
            q=np.linspace(-.14,pi+.14,25);a=y+(W+.003)*np.cos(q);z=R_+(W+.003)*np.sin(q);pipe([(s*(float(A.flank(b,c))-.006),b,c) for b,c in zip(a,z)],.012,lip,PLAIN,7)
            first=len(vtx);o=(s*track,y,R_);lathe(o,s,[(-.09,.20),(-.098,.25),(-.09,.295),(-.068,R_),(.068,R_),(.090,.298),(.100,.265),(.096,.220),(.086,.212)],(.052,.052,.055))
            for h in (-.035,0,.035):lathe(o,s,[(h-.004,R_+.0012),(h+.004,R_+.0012)],(.02,.02,.02))
            rim(o,s)
            if y>0 and turn:mesh.spin(first,(o[0],y,R_),(0,0,1),turn)
def mirror(face,y,z,c):
    s=1 if face=='right' else -1;p,_=skin(face,y,z);pipe([p+[-s*.02,0,0],p+[s*.06,.01,.01]],.022,BLACK,PLAIN,7);pod(p+[s*.135,.030,.045],(.090,.055,.062),c,PLAIN,3.2,16,10);pod(p+[s*.135,-.012,.045],(.078,.018,.050),(.50,.56,.60),METAL,4.5,14,8)
def lamps(s,q,c=CLEAR,n=(8,4),off=.004,r=.03):panel('front',[q[1],q[0],q[3],q[2]] if s<0 else q,c,off=off,r=r,n=n)
def rails(y0,y1,x,z,c,feet=3):
    for s in (-1,1):
        pts=[(s*x,y0,z(y0)-.02),(s*x,y0+(.10 if y1>y0 else -.10),z(y0)+.030)]+[(s*x,y,z(y)+.034) for y in np.linspace(y0+.25,y1-.25,6)]+[(s*x,y1-.10,z(y1)+.030),(s*x,y1,z(y1)-.02)];pipe(pts,.0125,c,PLAIN,8)
        for y in np.linspace(y0+.6,y1-.6,max(1,feet-2)):pod((s*x,y,z(y)+.012),(.013,.045,.024),c,PLAIN,3,10,6)
def grime(first,low=.62,c=(.36,.33,.28)):
    """Dust from the gravel road along the lower edge."""
    z0=mesh.P[2]
    for i in range(first,len(vtx)):
        v=vtx[i];m=int(v[3]+.5)
        if m!=PLAIN or v[11]>0:continue
        h=v[2]-z0;t=.52*max(0.,1-h/low)**1.3*(.6+.8*float(noise(v[0]*4,v[1]*4,v[2]*5,77)))
        if t>.01:vtx[i]=(*v[:8],*(p*(1-t)+q*t for p,q in zip(v[8:11],c)),v[11])
def silver():
    P_=(.575,.600,.615);first=len(vtx);ambulance.shell(P_,.74,((0,0,.255),(1.42,4.1,.07)));wheels(.770,bright,-.12)
    for face in ('left','right'):
        # Glass from the mirror to the back, in one dark band with the pillars inside it.
        pane(face,[(-.155,1.360),(.345,1.352),(.930,1.000),(-.155,.985)],DOOR,.020,.035,(8,5),.004);pane(face,[(-1.02,1.360),(-.185,1.360),(-.185,.985),(-1.06,.995)],SLIDE,.020,.035,(8,5),.004);pane(face,[(-1.80,1.335),(-1.05,1.360),(-1.09,.998),(-1.93,1.030)],SIDE,.020,.045,(8,5),.004)
        panel(face,[(-.187,1.362),(-.153,1.362),(-.153,.984),(-.187,.984)],BLACK,off=.007,n=(2,4));panel(face,[(-1.055,1.362),(-1.018,1.362),(-1.055,.990),(-1.094,.990)],BLACK,off=.007,n=(2,4))
        seam(face,[(1.02,.955),(1.035,.70),(.965,.40),(.86,.33),(-.13,.33),(-.17,.60),(-.17,.98)],.008);seam(face,[(-.17,.60),(-.21,.33),(-.86,.33),(-.98,.56),(-1.07,.80),(-1.075,.985)],.008)
        seam(face,[(1.0,.792),(-2.05,.812)],.010,shade(P_,.80),.0015);seam(face,[(.96,.468),(-.92,.468)],.045,shade(P_,.93),.009);seam(face,[(.98,.240),(-.93,.240)],.070,(.10,.10,.105),.006)
        for y in (.06,-.80):handle(face,y,.862,P_)
        mirror(face,.80,.985,P_)
        p,n=skin(face,-1.72,.80);q=np.linspace(0,2*pi,25);
        if face=='right':seam(face,[(-1.62+.085*cos(t),.775+.085*sin(t)) for t in q],.006)
        p,n=skin(face,1.12,.80);pod(p+n*.003,(.006,.034,.013),AMBER,PLAIN,3,10,6)
        # Tail lamps reach round the corner and up beside the window.
        panel(face,[(-2.215,.985),(-2.00,.965),(-2.02,.700),(-2.27,.690)] if face=='right' else [(-2.00,.965),(-2.215,.985),(-2.27,.690),(-2.02,.700)],TAIL_,off=.005,r=.03,n=(5,5))
    pane('front',[(.640,1.372),(-.640,1.372),(-.790,1.000),(.790,1.000)],SCREENS[0],.026,.06,(20,8),.004);wipers(((-.58,1.012),(.04,1.040)),((.06,1.012),(.66,1.058)))
    seam('front',[(-.76,.945),(-.70,.80),(-.55,.735),(0,.722),(.55,.735),(.70,.80),(.76,.945)],.008)
    for s in (-1,1):
        q=[(s*.845,.795),(s*.500,.735),(s*.470,.610),(s*.850,.640)];lamps(s,q,(.15,.16,.17));lamps(s,[(s*.835,.785),(s*.51,.728),(s*.485,.620),(s*.840,.650)],(.30,.325,.34),off=.006)
        # Two reflectors behind dull plastic. Any lighter, and the car would have eyes.
        for x,r in ((.60,.045),(.745,.050)):p,n=skin('front',s*x,.692);rod(p+n*.004,p+n*.0065,r,(.36,.385,.40),PLAIN,20,r);rod(p+n*.0065,p+n*.0072,r*.86,(.50,.525,.54),PLAIN,20,r*.7)
        p,n=skin('front',s*.63,.345);rod(p+n*.006,p+n*.014,.040,(.70,.72,.72),PLAIN,16,.036)
    panel('front',((.455,.730),(-.455,.730),(-.405,.600),(.405,.600)),(.032,.033,.035),off=.005,r=.03,n=(10,3))
    for z in (.632,.665,.698):seam('front',[(-.42,z),(.42,z)],.010,(.30,.31,.32),.010)
    p,n=skin('front',0,.665);pod(p+n*.014,(.052,.010,.034),SILVER,METAL,2,18,8);seam('front',[(-.82,.565),(.82,.565)],.008);panel('front',framed('front',-.56,.56,.265,.395),(.035,.036,.038),off=.006,r=.03,n=(10,3));panel('front',framed('front',-.26,.26,.445,.557),(1,1,1),off=.012,rect=PLATES[1],n=(4,1))
    # Behind: the tailgate with its window, the plate above the bumper.
    pane('rear',[(-.570,1.345),(.570,1.345),(.680,1.030),(-.680,1.030)],BACK,.030,.06,(10,5),.004);seam('rear',[(-.60,1.395),(-.70,1.03),(-.665,.62),(.665,.62),(.70,1.03),(.60,1.395)],.008);seam('rear',[(-.80,.605),(.80,.605)],.010);panel('rear',framed('rear',-.26,.26,.735,.847),(1,1,1),off=.007,rect=PLATES[1],n=(4,1));seam('rear',[(-.34,.880),(.34,.880)],.030,shade(P_,.9),.014)
    panel('rear',framed('rear',-.70,.70,.250,.380),(.09,.09,.095),off=.006,r=.03,n=(8,3))
    for s in (-1,1):q=[(s*.835,.985),(s*.655,.975),(s*.640,.690),(s*.855,.695)];q=q if s<0 else [q[1],q[0],q[3],q[2]];panel('rear',q,TAIL_,off=.005,r=.03,n=(5,5));p,n=skin('rear',s*.735,.755);pod(p+n*.006,(.060,.006,.026),(.70,.68,.66),PLAIN,3.5,12,6);p,n=skin('rear',s*.60,.43);pod(p+n*.004,(.07,.006,.018),TAIL_,PLAIN,3.5,12,6)
    seam('rear',[(-.02,1.055),(-.40,1.075)],.012,BLACK,.016);rails(-1.72,.02,.585,lambda y:1.462-.012*max(0,-y-.9),(.12,.12,.125));rod((0,-1.62,1.48),(0,-1.80,1.60),.0035,BLACK,PLAIN,5);pod((0,-1.60,1.485),(.022,.05,.012),BLACK,PLAIN,3,10,6)
    rod((-.52,-2.18,.235),(-.52,-2.30,.230),.026,(.35,.35,.35),METAL,12);grime(first)
def square():
    P_=(.150,.255,.215);first=len(vtx);ambulance.shell(P_,.74,((0,0,.255),(1.42,4.2,.07)));wheels(.765,cover,.10,shade(P_,.8));trim_=(.075,.077,.080)
    for face in ('left','right'):
        pane(face,[(-.13,1.338),(.435,1.330),(.985,.965),(-.13,.950)],DOOR,.026,.025,(8,5),.004);pane(face,[(-1.00,1.338),(-.19,1.338),(-.19,.950),(-1.00,.955)],SLIDE,.026,.025,(8,5),.004);pane(face,[(-2.02,1.322),(-1.07,1.338),(-1.07,.958),(-2.16,.965)],SIDE,.026,.030,(8,5),.004)
        seam(face,[(1.02,.925),(1.05,.62),(1.0,.36),(.92,.305),(-.12,.305),(-.16,.56),(-.16,1.355)],.009);seam(face,[(-.16,.56),(-.20,.305),(-.90,.305),(-1.02,.52),(-1.035,.80),(-1.035,1.355)],.009)
        # A broad black strip along the doors and a crease above it.
        for a,b in ((1.04,-.955),(-1.755,-2.28),(1.82,2.02)):seam(face,[(a,.505),(b,.505)],.072,trim_,.010)
        seam(face,[(1.98,.800),(-2.27,.815)],.008,shade(P_,.75),.0015);seam(face,[(1.02,.245),(-.95,.245)],.085,shade(trim_,1.2),.005);seam(face,[(.99,.935),(-2.20,.940)],.018,trim_,.004)
        for y in (.02,-.84):handle(face,y,.862,trim_)
        mirror(face,.90,.955,trim_);p,n=skin(face,1.90,.655);pod(p+n*.003,(.006,.040,.022),AMBER,PLAIN,3.5,10,6)
        if face=='right':seam(face,[(-1.82,.66),(-1.82,.80),(-1.98,.80),(-1.98,.66),(-1.82,.66)],.007)
        for z0,z1,c in ((.60,.755,TAIL_),(.755,.845,(.72,.33,.06)),(.845,.93,TAIL_)):q=[(-2.245,z1),(-2.085,z1),(-2.085,z0),(-2.245,z0)];panel(face,q if face=='right' else [q[1],q[0],q[3],q[2]],c,off=.005,n=(3,2))
    pane('front',[(.665,1.350),(-.665,1.350),(-.800,.975),(.800,.975)],SCREENS[0],.030,.04,(20,8),.004);wipers(((-.60,.985),(.03,1.010)),((.05,.985),(.66,1.022)));seam('front',[(-.83,.80),(.83,.80)],.010);seam('front',[(-.80,.80),(-.775,.93)],.008);seam('front',[(.80,.80),(.775,.93)],.008)
    panel('front',((.375,.775),(-.375,.775),(-.375,.590),(.375,.590)),(.035,.036,.038),off=.006,r=.012,n=(8,3))
    for x in np.linspace(-.33,.33,12):seam('front',[(x,.60),(x,.765)],.012,(.38,.39,.40),.011)
    seam('front',[(-.385,.775),(.385,.775),(.385,.588),(-.385,.588),(-.385,.775)],.018,(.56,.58,.585),.010,METAL);seam('front',[(-.30,.745),(.30,.620)],.016,(.56,.58,.585),.014,METAL)
    for s in (-1,1):
        q=[(s*.715,.772),(s*.400,.772),(s*.400,.592),(s*.715,.592)];lamps(s,q,(.12,.125,.13),r=.015);q=[(s*.700,.762),(s*.412,.762),(s*.412,.602),(s*.700,.602)];lamps(s,q,(.60,.63,.64),off=.008,r=.015)
        for x in np.linspace(.43,.68,9):seam('front',[(s*x,.608),(s*x,.756)],.006,(.74,.77,.78),.010)
        q=[(s*.842,.770),(s*.725,.772),(s*.725,.592),(s*.850,.594)];lamps(s,q,AMBER,off=.006,r=.012,n=(4,3))
    for z,w,c,o in ((.480,.165,trim_,.030),(.565,.016,(.50,.52,.525),.036)):seam('front',[(-.84,z),(.84,z)],w,c,o)
    panel('front',framed('front',-.26,.26,.425,.537),(1,1,1),off=.038,rect=PLATES[0],n=(4,1));panel('front',framed('front',-.60,.60,.245,.350),(.030,.031,.033),off=.006,r=.02,n=(8,2))
    pane('rear',[(-.615,1.318),(.615,1.318),(.715,.985),(-.715,.985)],BACK,.030,.04,(10,5),.004);seam('rear',[(-.70,1.375),(-.735,.98),(-.735,.60),(.735,.60),(.735,.98),(.70,1.375)],.009);panel('rear',framed('rear',-.26,.26,.690,.802),(1,1,1),off=.007,rect=PLATES[0],n=(4,1));seam('rear',[(-.46,.850),(.46,.850)],.045,trim_,.012);seam('rear',[(-.86,.480),(.86,.480)],.165,trim_,.026)
    for s in (-1,1):
        for z0,z1,c in ((.60,.70,TAIL_),(.70,.765,(.72,.70,.68)),(.765,.845,(.72,.33,.06)),(.845,.955,TAIL_)):q=[(s*.805,z1),(s*.640,z1),(s*.640,z0),(s*.805,z0)];panel('rear',q if s<0 else [q[1],q[0],q[3],q[2]],c,off=.006,n=(4,2))
    seam('rear',[(.05,1.010),(-.36,1.035)],.012,BLACK,.016);rails(-1.92,.10,.60,lambda y:1.418-.010*max(0,-y-1.2),(.10,.10,.105));rod((-.60,1.05,.93),(-.66,.86,1.52),.0032,(.4,.41,.41),METAL,5)
    # The tow bar under the bumper, with its ball and the socket beside it. A sticker has faded on the tailgate.
    pipe([(0,-2.20,.30),(0,-2.44,.30),(0,-2.50,.33),(0,-2.51,.385)],.021,BLACK,PLAIN,10);ball((0,-2.51,.405),(.026,.026,.026),(.45,.45,.45),METAL,12,8);box((.16,-2.40,.335),(.075,.05,.075),BLACK);rod((.16,-2.425,.335),(.16,-2.445,.335),.030,(.10,.10,.11),PLAIN,14);rod((.45,-2.30,.255),(.45,-2.41,.245),.024,(.32,.31,.30),METAL,12);grime(first,.70)
def park(make,shape,x,y,turn):
    """Stands a car on the road with all four wheels down."""
    first=len(vtx)
    with form(**shape):
        feet=[(s*.77,a) for s in (-1,1) for a in shape['AXLES']];mesh.transform(x,y,0,turn);h=[ground(*V((*q,0))[:2]) for q in feet];mesh.transform(x,y,sum(h)/4,turn);make();front=(h[0]+h[2])/2;back=(h[1]+h[3])/2
        # Nose up or down first, then to the side, both by very little.
        mesh.spin(first,(0,0,0),(1,0,0),math.atan2(front-back,shape['AXLES'][0]-shape['AXLES'][1]));mesh.spin(first,(0,0,0),(0,1,0),-math.atan2((h[2]+h[3]-h[0]-h[1])/2,1.54))
    mesh.transform(0,0,0);return first,len(vtx)
def build():park(silver,ROUND,-14.6,-18.2,-pi/2+.02);park(square,SQUARE,12.6,-18.2,-pi/2-.015)
