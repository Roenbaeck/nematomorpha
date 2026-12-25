"""The van of the police and the van of the rescue service, on the grass beside the bicycles.

Both are cut from the shell in ambulance.py, each with a shape of its own. The police came in a low
van with windows all round. The rescue service has a longer one with a crew cab, a roller shutter
along the load and a ladder on the roof. One of its back doors has been left open.
"""
import math
from math import sin, cos, pi
import numpy as np
import mesh, ambulance
from mesh import *
from ambulance import curve, panel, framed, seam, skin, pod, lathe, RUBBER, BLACK, SILVER, AMBER, LAMP
WHITE=(.90,.905,.90);NAVY=(.035,.135,.43);CLEAN=(.952,.953,.957);YOLK=(.97,.78,.07);RED=(.722,.098,.102);GREY=(.115,.118,.124);LINER=(.42,.43,.43)
# Places on the sheet that signs.swift paints.
POLIS=(4,2068,632,152);NAME=(644,2067,1016,78);BOARD_=(642,2154,252,60);NUMBER=(898,2154,156,60),(1060,2154,156,60);CALL=(1222,2154,156,60)
PLATES=(1665,2065,126,30),(1665,2099,126,30);BADGE=(1794,2066,124,124),(1922,2066,124,124);SCREENS=(2,2226,316,172),(322,2226,316,172)
DOOR,SLIDE,SIDE,CREW=[(642+256*k,2226,252,140) for k in range(4)];BACK=(1666,2226,252,124);INSIDE_=(2,2402,252,156);STRIPES=(738,2402,252,124);SLATS=(994,2402,124,124)
# Shapes, read as in ambulance.py: half the width, the nose, the tail and the depth of the front
# corners, each by height.
LOW=dict(
    WIDE=curve([(.24,.885),(.33,.925),(.55,.945),(.95,.950),(1.14,.940),(1.45,.905),(1.70,.866),(1.82,.835),(1.89,.785),(1.94,.695),(1.97,.55),(1.985,.32),(1.99,0)],.010),
    NOSE=curve([(.24,2.40),(.33,2.47),(.48,2.50),(.70,2.495),(.84,2.46),(.93,2.38),(.99,2.24),(1.05,2.04),(1.11,1.83),(1.155,1.70),(1.21,1.62),(1.80,.96),(1.88,.78),(1.94,.52),(1.975,.16),(1.99,-.35)]),
    TAIL=curve([(.24,-2.36),(.40,-2.42),(1.05,-2.42),(1.72,-2.33),(1.86,-2.27),(1.94,-2.15),(1.98,-1.85),(1.99,-1.5)]),
    CORNER=curve([(.24,.38),(.9,.42),(1.2,.42),(1.45,.38),(1.99,.36)],.03),
    AXLES=(1.55,-1.45),WHEEL=.340,ARCH=.402,
    LEVELS=(.24,.28,.33,.42,.55,.68,.79,.87,.92,.96,1.0,1.04,1.08,1.12,1.155,1.185,1.22,1.30,1.45,1.62,1.74,1.80,1.85,1.89,1.92,1.945,1.965,1.98,1.988,1.99),
    STATIONS=(-2.31,-2.15,-2.0,-.9,-.6,-.3,0,.3,.6,.9))
LONG=dict(
    WIDE=curve([(.26,.935),(.36,.970),(.60,.990),(1.10,.995),(1.45,.970),(1.80,.932),(1.98,.900),(2.07,.845),(2.13,.735),(2.16,.58),(2.175,.34),(2.18,0)],.010),
    NOSE=curve([(.26,2.62),(.36,2.70),(.50,2.74),(.86,2.735),(1.0,2.68),(1.07,2.55),(1.13,2.32),(1.19,2.06),(1.24,1.88),(1.30,1.80),(1.97,1.13),(2.06,.93),(2.12,.68),(2.155,.36),(2.175,-.05),(2.18,-.5)]),
    TAIL=curve([(.26,-2.70),(.42,-2.75),(1.85,-2.745),(2.02,-2.71),(2.11,-2.60),(2.16,-2.35),(2.18,-2.0)]),
    CORNER=curve([(.26,.42),(1.0,.44),(1.3,.44),(1.5,.40),(2.18,.38)],.03),
    AXLES=(1.78,-1.42),WHEEL=.350,ARCH=.420,
    LEVELS=(.26,.30,.36,.46,.60,.74,.85,.94,1.0,1.04,1.07,1.10,1.14,1.18,1.22,1.25,1.28,1.33,1.45,1.65,1.85,1.95,2.01,2.055,2.09,2.12,2.14,2.158,2.17,2.177,2.18),
    STATIONS=(-2.64,-2.45,-2.2,-1.98,-.85,-.5,-.2,.1,.4,.7,1.0,1.2))
def swap(face,q):return [q[1],q[0],q[3],q[2]] if face=='left' else q
def pane(face,q,rect,rim=.032,r=.055,n=(6,5),off=.004):
    """Glass in its black seal. The corners are those of the seal, as one sees them on the right side."""
    q=swap(face,q);p=[np.array(e,float) for e in q];small=[]
    for i in range(4):
        a,b=p[i-1]-p[i],p[(i+1)%4]-p[i];a/=np.linalg.norm(a);b/=np.linalg.norm(b);small.append(p[i]+rim*(a+b)/max(.3,abs(a[0]*b[1]-a[1]*b[0])))
    panel(face,p,RUBBER,off=off,r=r,n=n);panel(face,small,(1,1,1),off=off+.004,r=r*.75,n=n,rect=rect)
def handle(face,y,z,c=BLACK):
    p,n=skin(face,y,z);pod(p+n*.012,(.018,.090,.020),c,e=3,N=12,M=6)
def mirror(face,y,z,c,tall=.15):
    s=1 if face=='right' else -1;p,_=skin(face,y,z)
    pipe([p+[-s*.02,0,.0],p+[s*.08,.02,.02],p+[s*.14,.03,.05]],.022,BLACK,PLAIN,7)
    pod(p+[s*.20,.035,tall*.75],(.095,.055,tall),c,e=3.6,N=16,M=10);pod(p+[s*.20,-.005,tall*.78],(.078,.022,tall*.80),(.45,.52,.56),METAL,5,14,8)
def bumper(levels,out,c,lower=None):
    """Round the front from wheel to wheel."""
    A=ambulance;rows=[];tint=[]
    for a,o in zip(levels,out):
        w,yc,k=float(A.WIDE(a)),float(A.NOSE(a)-A.CORNER(a)),float(A.CORNER(a))
        half=[(float(A.flank(A.AXLES[0]+A.ARCH+.012,a))+o,A.AXLES[0]+A.ARCH+.012,a)]+[((w+o)*cos(q)**(2/A.Q) if q<pi/2-1e-6 else 0.,yc+(k+o)*sin(q)**(2/A.Q),a) for q in np.linspace(0,1,13)*pi/2]
        rows.append(half+[(-x,b,e) for x,b,e in half[-2::-1]]);tint.append([lower if lower and a<.40 else c]*len(rows[-1]))
    mesh.sheet(np.array(rows),np.array(tint),PLAIN,0)
def lamp(p,n,r,c=(.80,.82,.83)):
    rod(p+n*.002,p+n*.012,r,c,METAL,18,r*.92);ball(p+n*.008,(r*.60,.020,r*.60),(.62,.64,.62),PLAIN,12,6)
def spokes(o,s):
    """A cast rim with five double spokes and the brake behind them."""
    lathe(o,s,[(.094,.218),(.090,.206),(.050,.198),(.034,.190)],SILVER,METAL);lathe(o,s,[(.018,.190),(.020,.150),(.022,.060)],(.16,.16,.165),METAL,24)
    for k in range(5):
        for d in (-.13,.13):
            t=k*2*pi/5+.3;e=lambda r,u:np.array([o[0],o[1]+r*cos(u),o[2]+r*sin(u)]);rod(e(.045,t)+[s*.074,0,0],e(.204,t+d)+[s*.084,0,0],.018,SILVER,METAL,6,.014)
    rod((o[0]+s*.055,*o[1:]),(o[0]+s*.088,*o[1:]),.058,SILVER,METAL,16,.050);rod((o[0]+s*.088,*o[1:]),(o[0]+s*.091,*o[1:]),.032,(.10,.11,.12),PLAIN,14)
def wipers(a,b,z=0.):
    for a,b in (a,b):
        q=np.linspace(0,1,7);p,n=skin('front',a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q);pipe(p+n*.020,.008,BLACK,PLAIN,5)
def police(rng):
    ambulance.shell(WHITE,.92,((0,0,.30),(1.56,4.5,.10)));ambulance.wheels(.795,spokes)
    # Two rows of blue and yellow, broken off in the middle for the word.
    for face in ('left','right'):
        for a,b,n in ((-2.33,-1.02,6),(.15,1.69,7)):
            w=(b-a)/n
            for r in range(2):
                for k in range(n):z=.782+r*.165;panel(face,framed(face,a+k*w,a+(k+1)*w,z,z+.165),(NAVY,YOLK)[(k+r)%2],off=.003,n=(3,1))
        panel(face,framed(face,-.985,.115,.809,1.084),CLEAN,rect=POLIS,off=.0032,n=(8,3))
        panel(face,framed(face,.52,.74,.47,.70),CLEAN,rect=BADGE[0],off=.003,n=(3,3));panel(face,framed(face,-.90,-.52,.56,.68),CLEAN,rect=NUMBER[0],off=.003,n=(3,1))
        # Glass from the front door to the back, darker behind.
        pane(face,[(.20,1.755),(.90,1.755),(1.53,1.170),(.20,1.170)],DOOR,n=(8,5));pane(face,[(-.95,1.755),(.09,1.755),(.09,1.170),(-.95,1.170)],SLIDE);pane(face,[(-2.16,1.745),(-1.03,1.745),(-1.03,1.170),(-2.20,1.170)],SIDE)
        seam(face,[(.145,.34),(.145,1.80),(.93,1.80)],.010);seam(face,[(.145,.34),(1.08,.34)],.010);seam(face,[(1.17,.80),(1.27,1.12)],.010)
        if face=='right':seam(face,[(.12,.34),(.12,1.80),(-.99,1.80),(-.99,.34),(.12,.34)],.010);seam(face,[(-1.02,1.142),(-2.22,1.142)],.022,(.12,.12,.12),.004);handle(face,-.86,1.10)
        else:
            seam(face,[(-.99,.34),(-.99,1.80)],.010);panel(face,framed(face,-2.12,-1.94,.52,.70),WHITE,off=.004,r=.03,n=(2,2));seam(face,[(-2.12,.52),(-2.12,.70),(-1.94,.70),(-1.94,.52),(-2.12,.52)],.007)
        handle(face,.27,1.10);mirror(face,1.32,1.20,WHITE)
        seam(face,[(-1.02,.285),(1.12,.285)],.075,GREY,.006);seam(face,[(-2.28,.545),(-1.90,.545)],.030,GREY,.006);seam(face,[(-1.0,.545),(1.13,.545)],.030,GREY,.006)
        for y in (-2.20,.95):p,n=skin(face,y,.545);pod(p+n*.004,(.008,.045,.014),AMBER,PLAIN,3,10,6)
        pipe([skin(face,y,1.90)[0]+[0,0,.030*min(1,4*abs(y-e))] for e in (.55,) for y in np.linspace(-2.02,.55,12)],.014,BLACK,PLAIN,6)
    # In front.
    pane('front',[(.74,1.815),(-.74,1.815),(-.885,1.175),(.885,1.175)],SCREENS[0],.036,.08,(22,8),.005)
    wipers(((-.60,1.215),(.06,1.255)),((.08,1.215),(.72,1.285)))
    bumper((.235,.25,.28,.36,.40,.41,.50,.60,.645,.665),(-.02,.010,.018,.022,.022,.024,.024,.020,.010,-.008),WHITE,GREY)
    panel('front',framed('front',-.56,.56,.285,.385),(.025,.025,.027),off=.028,r=.03,n=(10,3));panel('front',framed('front',-.26,.26,.500,.612),(1,1,1),off=.030,rect=PLATES[0],n=(4,1))
    for x in (-.60,.60):p,n=skin('front',x,.335);lamp(p+n*.022,n,.042)
    panel('front',((.50,.875),(-.50,.875),(-.46,.700),(.46,.700)),(.030,.031,.033),off=.004,r=.03,n=(10,3))
    for z in (.742,.832):seam('front',[(-.47-(z-.74)*.25,z),(.47+(z-.74)*.25,z)],.013,(.55,.57,.58),.010,METAL)
    p,n=skin('front',0,.787);rod(p+n*.012,p+n*.020,.058,SILVER,METAL,20);rod(p+n*.019,p+n*.022,.044,(.10,.11,.12),PLAIN,20)
    for s in (-1,1):
        q=[(s*.880,.905),(s*.525,.872),(s*.515,.695),(s*.885,.715)];panel('front',[q[1],q[0],q[3],q[2]] if s<0 else q,(.050,.052,.055),off=.004,r=.035,n=(10,5))
        for x,r in ((.625,.058),(.770,.054)):p,n=skin('front',s*x,.795);lamp(p,n,r)
        seam('front',[(s*x,.728+.02*(x-.54)) for x in np.linspace(.54,.86,8)],.014,(.74,.76,.76),.012)
        seam('front',[(s*.80,.93),(s*.79,1.02),(s*.82,1.13)],.008)
    seam('front',[(-.80,.925),(.80,.925)],.008);panel('front',framed('front',-.40,.40,.985,1.085),CLEAN,off=.003,rect=POLIS,n=(10,5))
    panel('front',((.87,1.172),(-.87,1.172),(-.86,1.140),(.86,1.140)),BLACK,off=.008,n=(18,2))
    # Behind: one large door.
    pane('rear',[(-.70,1.745),(.70,1.745),(.755,1.215),(-.755,1.215)],BACK,.034,.07,(10,5))
    seam('rear',[(-.80,.50),(-.835,1.10),(-.775,1.80),(.775,1.80),(.835,1.10),(.80,.50),(-.80,.50)],.010)
    for a,b in ((-.795,-.425),(.425,.795)):
        for r in range(2):
            for k in range(2):w=(b-a)/2;z=.782+r*.165;panel('rear',framed('rear',a+k*w,a+(k+1)*w,z,z+.165),(NAVY,YOLK)[(k+r+(a>0))%2],off=.0045,n=(3,3))
    panel('rear',framed('rear',-.41,.41,.842,1.050),CLEAN,off=.004,rect=POLIS,n=(6,3));panel('rear',framed('rear',-.26,.26,.60,.712),(1,1,1),off=.006,rect=PLATES[0],n=(4,1))
    pod((0,-2.42,.40),(.86,.065,.085),GREY,PLAIN,6);pod(skin('rear',0,.745)[0]+[0,-.010,0],(.16,.016,.016),BLACK,PLAIN,4,12,6)
    for s in (-1,1):
        for z0,z1,c in ((1.10,1.34,(.46,.045,.035)),(1.00,1.09,(.72,.34,.06)),(.90,.99,(.70,.70,.68)),(.78,.89,(.46,.045,.035))):p,_=skin('left' if s<0 else 'right',-2.335,(z0+z1)/2);pod(p+[-s*.012,0,0],(.036,.050,(z1-z0)/2),c,PLAIN,4,12,8)
    # A slim bar on the roof, its lamps dark, with the word between them.
    y=.18
    for s in (-1,1):pod((s*.52,y,1.965),(.035,.07,.045),BLACK,PLAIN,4,10,6);pod((s*.475,y,2.052),(.225,.130,.036),LAMP,PLAIN,5,22,8)
    pod((0,y,2.018),(.70,.135,.014),BLACK,PLAIN,6,26,6);pod((0,y,2.066),(.235,.105,.054),(.065,.075,.085),PLAIN,7,22,8)
    for s in (-1,1):picture([(s*.20,y+s*.1065,2.106),(-s*.20,y+s*.1065,2.106),(-s*.20,y+s*.1065,2.024),(s*.20,y+s*.1065,2.024)],BOARD_)
    for x,h in ((-.18,.36),(.22,.20)):pipe([(x,-1.55,1.985),(x,-1.57,2.06),(x,-1.60-.2*h,2.0+h)],.0045,BLACK,PLAIN,5);rod((x,-1.55,1.98),(x,-1.55,2.01),.024,BLACK,PLAIN,10,.014)
def rescue(rng):
    ambulance.shell(RED,1.0,((0,0,.32),(1.62,5.1,.10)));ambulance.wheels(.830)
    for face in ('left','right'):
        # White and yellow along the side.
        for z,w,c in ((.845,.090,WHITE),(.932,.075,YOLK)):seam(face,[(-2.63,z),(2.10,z)],w,c,.003)
        panel(face,framed(face,-2.56,-.47,1.056,1.222),(1,1,1),rect=NAME,off=.003,n=(10,2))
        panel(face,framed(face,.62,.88,.50,.76),(1,1,1),rect=BADGE[1],off=.003,n=(3,3));panel(face,framed(face,-.52,-.12,.55,.70),(1,1,1),rect=NUMBER[1],off=.003,n=(3,1))
        pane(face,[(.42,1.955),(1.03,1.955),(1.68,1.275),(.42,1.275)],DOOR,n=(8,5));pane(face,[(-.38,1.955),(.32,1.955),(.32,1.275),(-.38,1.275)],CREW)
        # The roller shutter, in a frame with a bar along the bottom.
        panel(face,framed(face,-2.54,-.52,1.275,1.955),(.33,.34,.345),off=.004,r=.02,n=(10,6));panel(face,framed(face,-2.49,-.57,1.325,1.915),(.92,.95,.98),off=.010,n=(10,6),rect=SLATS);seam(face,[(-2.49,1.318),(-.57,1.318)],.034,(.62,.64,.65),.016,METAL)
        p,n=skin(face,-1.53,1.318);pod(p+n*.026,(.014,.12,.012),BLACK,PLAIN,4,10,6)
        for y in (.37,-.43):seam(face,[(y,.42),(y,2.0)],.010)
        seam(face,[(.37,2.0),(1.05,2.0)],.010);seam(face,[(-.43,2.0),(.37,2.0)],.010);seam(face,[(-.43,.42),(1.32,.42)],.010);seam(face,[(1.98,1.17),(1.98,.82)],.010)
        for y in (.50,-.30):handle(face,y,1.175)
        mirror(face,1.44,1.31,BLACK,.18)
        seam(face,[(-.96,.31),(1.32,.31)],.085,BLACK,.010)
        for y in (-2.45,-.75,.95):p,n=skin(face,y,.60);pod(p,(.008,.045,.016),AMBER,PLAIN,3,10,6)
        p,n=skin(face,-.10,2.045);pod(p+n*.012,(.030,.10,.026),(.16,.17,.18),PLAIN,4,12,6);pod(p+n*.032,(.018,.085,.018),(.70,.71,.68),PLAIN,4,12,6)
    pane('front',[(.775,1.985),(-.775,1.985),(-.925,1.290),(.925,1.290)],SCREENS[1],.038,.085,(22,8),.005);wipers(((-.62,1.33),(.06,1.375)),((.09,1.33),(.76,1.405)))
    bumper((.255,.27,.30,.40,.54,.64,.665,.672),(-.02,.014,.024,.028,.028,.024,.012,-.01),(.86,.865,.85),(.86,.865,.85))
    panel('front',framed('front',-.62,.62,.315,.415),(.025,.025,.027),off=.034,r=.03,n=(10,3));panel('front',framed('front',-.26,.26,.500,.612),(1,1,1),off=.036,rect=PLATES[1],n=(4,1))
    for x in (-.74,.74):p,n=skin('front',x,.365);lamp(p+n*.026,n,.046)
    panel('front',((.545,.955),(-.545,.955),(-.500,.715),(.500,.715)),(.030,.031,.033),off=.004,r=.035,n=(10,4))
    for k in range(3):seam('front',[(-.50,.765+k*.070),(.50,.765+k*.070)],.026,(.44,.46,.47),.011,METAL)
    p,n=skin('front',0,.835);pod(p+n*.016,(.10,.012,.045),SILVER,METAL,2,18,8)
    for s in (-1,1):
        q=[(s*.925,1.000),(s*.580,.965),(s*.570,.705),(s*.930,.735)];panel('front',[q[1],q[0],q[3],q[2]] if s<0 else q,(.050,.052,.055),off=.004,r=.04,n=(10,5))
        p,n=skin('front',s*.70,.865);lamp(p,n,.080);p,n=skin('front',s*.85,.915);lamp(p,n,.044);p,n=skin('front',s*.862,.800);pod(p+n*.004,(.050,.022,.030),AMBER,PLAIN,3,10,6)
        seam('front',[(s*.86,1.02),(s*.83,1.12),(s*.80,1.25)],.010)
    seam('front',[(-.86,1.02),(.86,1.02)],.010);panel('front',framed('front',-.62,.62,1.075,1.165),(1,1,1),off=.003,rect=NAME,mirror=True,n=(12,5))
    panel('front',((.91,1.290),(-.91,1.290),(-.89,1.250),(.89,1.250)),BLACK,off=.008,n=(18,2))
    # Behind: the right door is closed. The left one stands open on the shelves.
    seam('rear',[(0,.52),(0,2.0)],.010);seam('rear',[(-.86,.52),(-.86,1.90),(-.80,2.0),(.80,2.0),(.86,1.90),(.86,.52),(-.86,.52)],.010)
    panel('rear',framed('rear',.02,.85,.56,1.24),(1,1,1),off=.003,rect=STRIPES,n=(4,3));pane('rear',[(.09,1.90),(.76,1.90),(.80,1.32),(.09,1.32)],BACK,.03,.06)
    panel('rear',framed('rear',-.85,-.015,.53,1.98),RUBBER,off=.004,n=(4,3));panel('rear',framed('rear',-.80,-.06,.60,1.92),(.62,.62,.62),off=.008,rect=INSIDE_,n=(4,3))
    first=len(vtx);hinge=(-.865,-2.765);t=.045
    for y,n,c in ((-t,-1,RED),(0,1,LINER)):
        q=[(hinge[0],hinge[1]+y,.53),(hinge[0]+.84,hinge[1]+y,.53),(hinge[0]+.84,hinge[1]+y,1.98),(hinge[0],hinge[1]+y,1.98)];quad(q if n<0 else q[::-1],c)
    for a,b in ((0,.84),):
        for x,d in ((a,-1),(b,1)):q=[(hinge[0]+x,hinge[1]-t,.53),(hinge[0]+x,hinge[1],.53),(hinge[0]+x,hinge[1],1.98),(hinge[0]+x,hinge[1]-t,1.98)];quad(q if d>0 else q[::-1],RED)
        for z,d in ((.53,-1),(1.98,1)):q=[(hinge[0],hinge[1]-t,z),(hinge[0]+.84,hinge[1]-t,z),(hinge[0]+.84,hinge[1],z),(hinge[0],hinge[1],z)];quad(q if d>0 else q[::-1],RED)
    h=lambda x,z,o=.003:(hinge[0]+x,hinge[1]-t-o,z)
    picture([h(.015,1.24),h(.825,1.24),h(.825,.56),h(.015,.56)],STRIPES);picture([h(.05,1.92,.002),h(.75,1.92,.002),h(.75,1.30,.002),h(.05,1.30,.002)],(700,2068,4,4),(.12,.12,.12));picture([h(.08,1.89,.005),h(.72,1.89,.005),h(.72,1.33,.005),h(.08,1.33,.005)],BACK)
    # A pocket on its inside, with a rolled cone and a torch.
    box((hinge[0]+.42,hinge[1]+.045,.92),(.62,.09,.34),(.10,.105,.11));rod((hinge[0]+.24,hinge[1]+.05,1.0),(hinge[0]+.24,hinge[1]+.05,1.34),.060,(.86,.30,.06),PLAIN,12,.022);rod((hinge[0]+.52,hinge[1]+.05,1.0),(hinge[0]+.52,hinge[1]+.05,1.20),.026,BLACK,PLAIN,10)
    for z in (.72,1.76):rod((hinge[0],hinge[1]-.02,z-.05),(hinge[0],hinge[1]-.02,z+.05),.018,BLACK,PLAIN,8)
    mesh.spin(first,(hinge[0],hinge[1],0),(0,0,1),-math.radians(118))
    pod((0,-2.80,.43),(.93,.115,.055),GREY,PLAIN,6);panel('rear',framed('rear',.18,.70,.40,.51),(1,1,1),off=.12,rect=PLATES[1],n=(4,1))
    pipe([(0,-2.86,.36),(0,-2.98,.36),(0,-3.0,.42)],.022,BLACK,PLAIN,8);ball((0,-3.0,.445),(.027,.027,.027),SILVER,METAL,10,6)
    for s in (-1,1):
        for z0,z1,c in ((1.30,1.52,(.46,.045,.035)),(1.18,1.28,(.72,.34,.06)),(1.10,1.16,(.70,.70,.68))):p,_=skin('left' if s<0 else 'right',-2.685,(z0+z1)/2);pod(p,(.036,.046,(z1-z0)/2),c,PLAIN,4,12,8)
    # On the roof: two round blue lamps, a rack with a ladder, and a rescue board strapped down.
    for s in (-1,1):rod((s*.56,.36,2.10),(s*.56,.36,2.20),.085,BLACK,PLAIN,18,.078);rod((s*.56,.36,2.20),(s*.56,.36,2.30),.078,LAMP,PLAIN,20,.066);ball((s*.56,.36,2.30),(.066,.066,.022),LAMP,PLAIN,18,6)
    alu=(.62,.64,.65)
    for y in (-.25,-1.25,-2.25):
        pipe([(-.80,y,2.10),(-.80,y,2.255),(.80,y,2.255),(.80,y,2.10)],.020,alu,METAL,7)
        for s in (-1,1):pod((s*.80,y,2.095),(.035,.05,.02),BLACK,PLAIN,4,10,6)
    for x in (-.74,-.30):
        box((x,-1.15,2.310),(.032,3.10,.075),alu,METAL)
        for q in (.42,-2.72):pod((x,q,2.310),(.020,.024,.042),BLACK,PLAIN,4,10,6)
    for k in range(11):rod((-.74,.25-k*.28,2.310),(-.30,.25-k*.28,2.310),.015,alu,METAL,7)
    # The board: a long hull, blunt in front, with a rope along its sides.
    q=np.linspace(0,2*pi,40,endpoint=False);f=lambda v,e:np.sign(v)*np.abs(v)**(2/e);o=np.stack([.265*f(np.cos(q),2.6),1.18*f(np.sin(q),3.4)],-1)
    rows=[np.stack([.26+o[:,0]*g,-1.18+o[:,1]*(1-(1-g)*.24),np.full(40,2.285+z)+.045*np.maximum(0,np.sin(q))**6],-1) for g,z in ((.02,0),(.90,0),(1.,.035),(1.,.085),(.90,.115),(.74,.120),(.70,.100),(.02,.100))]
    mesh.sheet(np.array(rows),(.88,.27,.045),PLAIN,0,wrap=True);pipe([(.26+a*1.02,-1.18+b*1.005,2.345+.045*max(0,sin(t))**6+.012*cos(9*t)) for (a,b),t in zip([*o,o[0]],[*q,2*pi])],.008,(.80,.78,.70),PLAIN,5)
    for y in (-.55,-1.85):
        band=np.array([[(x,y+e,z) for x,z in ((-.03,2.275),(-.015,2.385),(.05,2.410),(.26,2.412),(.47,2.410),(.535,2.385),(.55,2.275))] for e in (-.022,.022)]);mesh.sheet(band,(.07,.07,.075),PLAIN,0)
    pipe([(.62,.05,2.21),(.62,.02,2.36),(.62,-.05,2.72)],.0045,BLACK,PLAIN,5)
