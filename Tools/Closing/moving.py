"""The things the game moves, each in a frame of its own at the origin. README.md says where each frame lies."""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh
from mesh import *
from joinery import *
# --- The door -------------------------------------------------------------------------------------------
def door(rng):
    """Six green planks on three ledges and two braces, cream on the inside. The hinge line is at x 0, y 0, the outer face at x .035."""
    U=rng.uniform;w,h,t,back=.872,1.916,.035,.0135;edges=np.linspace(.004,w,7);pale=(.80,.775,.67)
    for i,(a,b) in enumerate(zip(edges,edges[1:])):
        k=U(0,20);c=shade(GREEN,U(.95,1.05));cream=shade(pale,U(.94,1.04));zs=np.linspace(.004,h,15);g=.0035
        for x,n,col,s in ((t,1,c,3),(back,-1,cream,5)):
            ys=np.array([a,a+g,a+g+.007,b-g-.007,b-g,b]);X=np.array([x-n*.003,x,x+n*.0004,x+n*.0004,x,x-n*.003]);Y,Z=np.meshgrid(ys,zs);pts=np.stack([np.broadcast_to(X,Y.shape),Y,Z],-1);nn=np.zeros(pts.shape);nn[...,0]=n;nn[:,:2]=unit([n,-.7,0]);nn[:,-2:]=unit([n,.7,0]);seams(len(vtx),len(zs),6)
            # Outside the rain has been at its foot, inside hands round the latch and boots below.
            bare=np.clip(.75*np.exp(-Z/.07)*(.5+.8*noise(Y*30,Z*8,0,s))+.8*smooth(.32,.55,fbm(Y*11+i,Z*2.2,0,s+20))*(.35+.65*np.exp(-((Z-.95)/.4)**2)*np.exp(-((Y-.80)/.2)**2)+(.4*np.exp(-((Z-.25)/.16)**2) if n<0 else 0)),0,.85)[...,None];wood=np.array(mix(BARE,GREYED,.7 if n>0 else .25));grime=(1-.16*np.exp(-((Y-.80)/.10)**2-((Z-1.0)/.22)**2))[...,None] if n<0 else 1.
            grid(pts,nn,(np.array(col)*(1-bare)+wood*bare)*grime*np.array([.5,.5,1,1,.5,.5])[None,:,None],TIMBER,k)
    for y,s in ((.004,-1),(w,1)):quad([(back,y,.004),(t,y,.004),(t,y,h),(back,y,h)][::s],shade(mix(pale,GREYED,.3),.86),TIMBER,3)
    for z,s in ((.004,-1),(h,1)):quad([(back,.004,z),(t,.004,z),(t,w,z),(back,w,z)][::s],shade(GREYED,.7 if s<0 else .95),PLAIN)
    tone=lambda *lows:paint(rng,pale,.24,lows=lows);m=back/2
    for z in (.20,1.02,1.74):bar((m,.020,z),(m,w-.016,z),.115,back,(0,0,1),tone((.88,.10,.4) if z>.9 and z<1.2 else (.5,.02,.1)),rng,TIMBER,.003,.11)
    for a,b in ((.265,.955),(1.085,1.675)):bar((m,.055,a),(m,w-.09,b),.095,back-.0015,(0,0,1),tone(),rng,TIMBER,.003,.12)
    for z in (.20,1.02,1.74):
        for y in edges[:-1]+.072:
            for e in (-.03,.03):screw((.0002,y,z+e),(-1,0,0),.0036,(.58,.55,.47),False)
    # Forged straps outside, their knuckles on the hinge line.
    for z in (.20,1.74):
        pts=np.array([[(t+.0042,y,z+e*q) for y,q in ((.004,.019),(.25,.015),(.33,.012),(.345,.021),(.372,.021),(.395,.003))] for e in (1,-1)]);grid(pts,np.broadcast_to([1.,0,0],pts.shape).copy(),(.085,.088,.088),PLAIN);
        for e in (1,-1):q=np.array([[(t+o,y,z+e*v) for y,v in ((.004,.019),(.25,.015),(.33,.012),(.345,.021),(.372,.021),(.395,.003))] for o in (.0042,0)]);grid(q,np.broadcast_to([0,0,float(e)],q.shape).copy(),(.06,.062,.062),PLAIN)
        for y in (.055,.14,.225,.356):turned((t+.004,y,z),(1,0,0),((0,.0065),(.002,.0055),(.0028,0)),(.10,.10,.10),PLAIN,8)
        turned((.012,-.001,z-.026),(0,0,1),((0,.0070),(.001,.0082),(.051,.0082),(.052,.0070),(.052,0)),(.10,.10,.10),PLAIN,12)
    # Lock and handles: a long plate and a lever on each side, a keyhole, and the bolt in the edge.
    y,z=w-.062,.915
    for x,n,c in ((t,1,(.60,.62,.62)),(back,-1,(.60,.62,.62))):
        slab((x+n*.0015,y,z-.035),(.003,.040,.205),c,METAL,0,.0012);turned((x+n*.003,y,z),(n,0,0),((0,.0125),(.004,.0125),(.006,.0095),(.034,.0090)),c,METAL,16);pipe(bent([(x+n*.030,y,z),(x+n*.046,y,z),(x+n*.047,y-.03,z),(x+n*.044,y-.112,z+.002)],6,.45),.0082,c,METAL,10);ball((x+n*.044,y-.113,z+.002),(.0085,.006,.0085),c,METAL,10,6)
        turned((x+n*.0031,y,z-.082),(n,0,0),((0,.0036),(.0004,0)),(.02,.02,.02),PLAIN,10);slab((x+n*.0033,y,z-.090),(.0006,.0034,.012),(.02,.02,.02),PLAIN,0,.0002)
        for zz in (z+.055,z-.125):screw((x+n*.0029,y,zz),(n,0,0),.0032)
    slab((.0242,w+.0004,z-.035),(.020,.0012,.165),(.55,.56,.55),METAL,0,.0004);slab((.0242,w+.004,z),(.012,.009,.022),(.58,.58,.55),METAL,0,.003)
    # A hook on the inside, for somebody's coat, and a bus timetable that has bleached.
    p=np.array((back-.0002,.30,1.50));slab(p+[-.002,0,0],(.004,.022,.060),BRASS,METAL,0,.001);pipe(bent([p+[-.003,0,-.012],p+[-.030,0,-.026],p+[-.046,0,-.010],p+[-.048,0,.006]],5,.4),.0034,BRASS,METAL,8);pipe(bent([p+[-.003,0,.014],p+[-.030,0,.030],p+[-.040,0,.044]],5,.4),.0034,BRASS,METAL,8)
# --- The shelf behind it ----------------------------------------------------------------------------------
def shelf(rng):
    """A flap of painted pine on two hinges. A small hook strut at its end, towards the door, holds it up. Its upper side is at z 0, so that
    it can hang flat against the wall."""
    U=rng.uniform;w,d,t=.70,.30,.018;c=(.80,.775,.69)
    ys=np.linspace(-w/2,w/2,15);r=.012;xs=np.array([-.004,-.05,-.10,-.15,-.20,-.25,-d+r])
    for z,n in ((0,1),(-t,-1)):
        X,Y=np.meshgrid(xs,ys);bare=np.clip(.65*np.exp(-((X+d)/.035)**2)*(.4+noise(Y*17,X*9,0,3))+.7*smooth(.28,.5,fbm(Y*7,X*7,0,4)),0,.8)[...,None]*(1. if n>0 else .3);pts=np.stack([X,Y,np.full(X.shape,float(z))],-1);grid(pts,np.broadcast_to([0,0,float(n)],pts.shape).copy(),(np.array(c)*(1-bare)+np.array(BARE)*bare)*(1 if n>0 else .8),PLAIN)
    q=np.linspace(0,pi,7);edge=[(-d+r-r*sin(a)*(1. if r<=t/2 else t/2/r),-t/2+t/2*cos(a)) for a in q];mesh.sheet(np.array([[(x,y,z) for y in ys] for x,z in edge]),mix(c,BARE,.35),PLAIN,0,flip=True)
    for s in (-1,1):base=len(vtx);[push((x,s*w/2,z),(0,s,0),mix(c,BARE,.2),PLAIN,0) for x,z in [(-.004,0),*edge,(-.004,-t)]];n=len(vtx)-base;tri.extend([base,base+j,base+j+1] for j in range(1,n-1))
    for y in (-.24,.24):
        rod((0,y-.032,.0035),(0,y+.032,.0035),.0036,BRASS,METAL,10);slab((-.016,y,.0009),(.026,.062,.0016),BRASS,METAL,0,.0005)
        for e in (-.02,.02):screw((-.018,y+e,.0016),(0,0,1),.0032,BRASS)
    # The hook: an eye screwed into the end of the flap, and a bent iron that stands in an eye on the wall.
    e=np.array((-.098,w/2,-t/2));turned(e+[0,.0,0],(0,1,0),((0,.0065),(.0015,.0062),(.0020,0)),STEEL,METAL,10);a=np.linspace(0,2*pi,13);pipe([e+[.0055*cos(v),.0085,.0055*sin(v)] for v in a],.0016,STEEL,METAL,6);rod(e+[0,.001,0],e+[0,.004,0],.0018,STEEL,METAL,6)
    pipe(bent([e+[.004,.0085,.006],e+[-.004,.0085,.002],e+[-.002,.0085,-.010],e+[.086,.0085,-.084],e+[.094,.0085,-.090],e+[.0975,.0085,-.084],e+[.095,.0085,-.074]],5,.35),.0026,(.66,.67,.66),METAL,8)
# --- The freezer --------------------------------------------------------------------------------------------
def loft(rings,c,m=PLAIN,close=(True,True)):
    """A skin through rings of points, one above the other. Each ring runs the same way round."""
    pts=np.array(rings);first=len(vtx);mesh.sheet(pts,c(pts) if callable(c) else c,m,0,wrap=True)
    for i,s in ((0,-1),(-1,1)):
        if close[0 if i==0 else 1]:
            ring=pts[i];mid=ring.mean(0);base=len(vtx);col=c(ring[None])[0] if callable(c) else [c]*len(ring);push(mid,(0,0,s),tuple(np.mean(col,0)),m,0);[push(p,(0,0,s),tuple(k),m,0) for p,k in zip(ring,col)];n=len(ring);tri.extend([base,base+1+j,base+1+(j+1)%n] for j in range(n))
def rounded(x0,x1,y0,y1,z,r,n=5,along=(6,13)):
    """A rectangle with round corners at height z, from above counter-clockwise, with `along` points on its sides as well."""
    out=[];corners=((x1-r,y1-r,0),(x0+r,y1-r,pi/2),(x0+r,y0+r,pi),(x1-r,y0+r,3*pi/2))
    for i,(cx,cy,a) in enumerate(corners):
        out+=[(cx+r*cos(a+q),cy+r*sin(a+q),z) for q in np.linspace(0,pi/2,n)];bx,by,b=corners[(i+1)%4];p,q=np.array(out[-1][:2]),np.array((bx+r*cos(b),by+r*sin(b)));k=along[i%2];out+=[(*(p+(q-p)*f),z) for f in np.linspace(0,1,k+1)[1:-1]]
    return out
def freezer(rng):
    """A chest of white enamel, nineteen years old. Its front looks to -x, its back stood against the wall, and the grille of its
    compressor is at the +y end, the one that leaves the room last."""
    U=rng.uniform;x0,x1,y0,y1,z0,z1=-.310,.300,-.625,.625,.16,1.02;white=np.array((.875,.872,.835));seam_=.925
    def aged(p):
        """Yellow at the back and by the handle, rust along the foot and where the enamel has chipped, dust on the back."""
        x,y,z=p[...,0],p[...,1],p[...,2];c=white*(1-np.array((.02,.06,.15))*(.35+.65*smooth(.05,.30,x)+.25*fbm(y*3,z*3,x*2,5))[...,None])*(1+.035*fbm(y*2+7,z*2,x,6))[...,None];rust=np.clip(np.exp(-(z-z0)/.022)*(.2+1.1*smooth(.40,.65,noise(y*11,x*11,0,7)))+.9*smooth(.44,.52,fbm(y*8,z*8,x*8,8))*np.exp(-(z-z0)/.16),0,.85)[...,None];c=c*(1-rust)+np.array(RUST)*rust
        hand=np.exp(-(y/.13)**2-((z-.90)/.07)**2)*(x<-.28);c=c*(1-np.array((.10,.13,.18))*hand[...,None]);back=(smooth(.288,.298,x)*(.42+.30*fbm(y*5,z*3,0,9))+.22*smooth(.18,.30,x)*smooth(.80,1.02,z))[...,None];return c*(1-back)+np.array(DUST)*back
    # The body with a kink at its foot, the dark gap with the seal in it, then the lid with a soft top.
    foot=[(z0,.020),(z0+.003,.012),(z0+.012,.006),(z0+.030,.004),(z0+.034,.0)];up=[*foot,*[(q,0.) for q in np.linspace(z0+.045,seam_-.004,13)],(seam_-.001,.002),(seam_,.005)]
    loft([rounded(x0+.012+i,x1-i,y0+i,y1-i,z,.028) for z,i in up],aged,close=(False,True))
    mesh.sheet(np.array([rounded(x0+.012+i,x1-i,y0+i,y1-i,z,.024) for z,i in ((seam_-.002,.018),(seam_+.004,.010),(seam_+.008,.0075),(seam_+.012,.010),(seam_+.020,.018))]),(.30,.30,.295),PLAIN,0,wrap=True)
    lo=seam_+.013;up=[(lo,.012),(lo+.001,.004),(lo+.005,.0),*[(q,0.) for q in np.linspace(lo+.012,z1-.024,3)],(z1-.014,.0025),(z1-.007,.008),(z1-.002,.017),(z1-.0002,.032),(z1,.06),(z1+.001,.14),(z1+.0015,.24)]
    loft([rounded(x0-.004+i,x1-i,y0-.004+i,y1+.004-i,z,.034+.5*min(i,.05)) for z,i in up],aged)
    # A groove round the top, the handle with its lock, two hinges behind.
    slab((x0-.013,0,lo+.028),(.020,.26,.034),(.62,.63,.62),PLAIN,0,.007);slab((x0-.012,0,lo+.012),(.016,.22,.010),(.12,.12,.125),PLAIN,0,.003);turned((x0-.0228,.075,lo+.030),(-1,0,0),((0,.0095),(.002,.0095),(.003,.008),(.003,0)),STEEL,METAL,16);slab((x0-.0259,.075,lo+.030),(.0006,.002,.009),(.03,.03,.03),PLAIN,0,.0002)
    for y in (-.40,.40):
        slab((x1+.005,y,seam_-.055),(.010,.085,.090),(.60,.60,.575),PLAIN,0,.003);rod((x1+.010,y-.040,seam_+.004),(x1+.010,y+.040,seam_+.004),.0088,(.60,.60,.575),PLAIN,12);slab((x1+.004,y,seam_+.045),(.008,.075,.060),(.62,.62,.60),PLAIN,0,.003)
        for e in (-.026,.026):screw((x1+.0100,y+e,seam_-.080),(1,0,0),.0045,(.50,.46,.40))
    # The dusty back: two spacers, the type plate, the flex tied up in a hank with string.
    for y in (-.50,.50):slab((x1+.009,y,.46),(.018,.040,.060),(.16,.16,.165),PLAIN,0,.004)
    printed(flat([(x1+.0008,.24,.68),(x1+.0008,.38,.68),(x1+.0008,.38,.60),(x1+.0008,.24,.60)]),tile('plate'),(.86,.85,.80))
    p=np.array((x1+.012,-.10,.60));t=np.linspace(0,2*pi*5,130);k=t/t[-1];c=np.stack([p[0]+.004+.010*np.abs(np.sin(t*.5+.3))+.006*k,p[1]+(.030+.010*np.sin(t*.7))*np.sin(t),p[2]-.115*(1-np.cos(t))*(.88+.12*np.sin(t*.37))+.02],-1);pipe(c,.0040,(.80,.79,.74),PLAIN,6)
    for q in (0,.006,.012):a=np.linspace(0,2*pi,17);pipe([(p[0]+.012+.017*cos(v),p[1]+.022*sin(v),p[2]-.045-q) for v in a],.0016,(.66,.55,.36),PLAIN,5)
    q=cord([(x1-.006,.30,.245),(x1+.018,.27,.26),(x1+.020,.12,.36),(x1+.018,-.02,.50),tuple(c[0])],.0040,(.80,.79,.74),26);plug(c[-1],(.12,.2,-1));turned((x1-.002,.30,.245),(1,0,0),((0,.011),(.006,.010),(.010,.0065),(.010,0)),(.14,.14,.145),PLAIN,12)
    # Cobwebs in the corner under the lid, where nobody has wiped.
    for k in range(7):y=U(-.55,.55);l=U(.03,.10);pipe([(x1+.001,y,seam_-.004),(x1+.010,y+l*.4,seam_-.018-U(0,.02)),(x1+.001,y+l,seam_-.03-U(0,.05))],.0006,(.66,.65,.61),PLAIN,3)
    # The compressor end: louvres in a pressed frame, black behind them, furred with dust.
    y=y1;a,b,c0,c1=-.225,.215,.205,.430;slab(((a+b)/2,y+.0005,(c0+c1)/2),(b-a,.003,c1-c0),(.055,.055,.055),PLAIN,0,.001);frame_=(.80,.795,.755)
    for x in (a,b):bar((x,y+.003,c0-.008),(x,y+.003,c1+.008),.016,.008,(1,0,0),frame_,rng,PLAIN,.003,.12)
    for z in (c0,c1):bar((a,y+.003,z),(b,y+.003,z),.016,.008,(0,0,1),frame_,rng,PLAIN,.003,.12)
    for i in range(10):z=c0+.018+i*.0212;bar((a+.006,y+.0030,z),(b-.006,y+.0030,z),.0155,.0022,(0,.75,-1),lambda f,i=i:mix(frame_,DUST,.35+.35*float(noise(f*9,i*1.7,0,4))),rng,PLAIN,.0006,.05)
    bar(((a+b)/2,y+.0055,c0),((a+b)/2,y+.0055,c1),.012,.005,(1,0,0),frame_,rng,PLAIN,.002,.12)
    for _ in range(16):x,z=U(a+.02,b-.02),c0+.012+.0212*rng.randrange(10);ball((x,y+.007,z),(U(.006,.017),.0028,.0035),shade(DUST,U(.8,1.1)),PLAIN,7,4)
    # On the front a thermostat with a lamp that is out, the drain with its plug below, and the stickers.
    x=x0+.012;turned((x,-.45,.265),(-1,0,0),((0,.021),(.002,.021),(.004,.017),(.013,.0155),(.014,.012),(.014,0)),(.16,.16,.165),PLAIN,20);slab((x-.0145,-.45,.272),(.001,.0025,.011),(.86,.85,.80),PLAIN,0,.0003);turned((x,-.39,.265),(-1,0,0),((0,.007),(.002,.0065),(.004,.004),(.004,0)),(.16,.30,.17),PLAIN,12)
    turned((x,.40,.215),(-1,0,0),((0,.024),(.003,.023),(.004,.017),(.004,.0155),(.014,.0145),(.017,.012),(.017,0)),(.80,.79,.74),PLAIN,20);slab((x-.0185,.40,.215),(.004,.022,.005),(.76,.75,.70),PLAIN,0,.001)
    e=x-.0007;front=lambda ya,yb,za,zb:flat([(e,yb,zb),(e,ya,zb),(e,ya,za),(e,yb,za)],5,3)
    printed(front(-.145,.145,.735,.735+.0888),tile('lid'),(.96,.96,.95));printed(front(.30,.40,.70,.80),tile('cold'),(.97,.97,.96));printed(front(-.50,-.20,.50,.6525),tile('cones'),(.97,.96,.93))
    # Where another one has been scraped off: a ghost of glue.
    quad([(e,.355,.47),(e,.225,.475),(e,.22,.565),(e,.36,.56)],(.83,.80,.72))
    # What stands on it is long gone, but the rings have stayed.
    for x,y,r in ((-.05,.22,.041),(.06,.29,.041),(.02,-.33,.055)):ring(x,y,z1+.0022,r,.003,(.80,.76,.66))
def trolley(rng):
    """Plywood on four castors, strips of carpet nailed to it. Its top is at z .158, just under the freezer."""
    U=rng.uniform;w,l=.50,.86;top=.158;ply=(1.12,.98,.76)
    for i,(z,c) in enumerate(((.143,(.60,.46,.30)),(.1385,(.50,.37,.24)),(.134,(.62,.48,.31)))):slab((0,0,z),(w,l,.0045),c,PLAIN,0,.0012)
    A,B=np.meshgrid(np.linspace(-w/2+.001,w/2-.001,9),np.linspace(-l/2+.001,l/2-.001,17));pts=np.stack([A,B,np.full(A.shape,.1462)],-1);grid(pts,np.broadcast_to([0,0,1.],pts.shape).copy(),np.array(ply)*(.86+.24*noise(A*9,B*4,0,3))[...,None],uv(BOARD,.12+.35*(B/l+.5)),(1.12+.76*(A/w+.5))*.0922)
    for x in (-.19,.19):
        S_,T_=np.meshgrid(np.linspace(-.052,.052,6),np.linspace(-l/2-.0,l/2,26));z=.1468+.0105*(1-(np.abs(S_)/.052)**6)+.0010*noise(S_*190,T_*190,0,4);pts=np.stack([x+S_+.002*np.sin(T_*13),T_,z],-1);mesh.sheet(pts,np.array((.34,.20,.17))*(.72+.5*noise(S_*160,T_*160,0,5))[...,None],PLAIN,flip=False)
        for y in (-l/2,l/2):quad([(x-.052,y,.1468),(x+.052,y,.1468),(x+.050,y,.157),(x-.050,y,.157)][::(1 if y<0 else -1)],(.45,.38,.28))
    for x in (-.19,.19):
        for y in (-.355,.355):
            a=U(-.5,.5)+(0 if x>0 else .3);d=np.array([cos(a),sin(a),0]);s=np.array([-d[1],d[0],0]);o=np.array((x,y,0.));slab(o+[0,0,.1300],(.062,.062,.0030),(.52,.53,.52),METAL,0,.001);turned(o+[0,0,.129],(0,0,-1),((0,.021),(.004,.023),(.010,.021),(.012,.012),(.012,0)),(.50,.51,.50),METAL,16)
            for e in (-1,1):
                p=[o+s*e*.0155+d*u+[0,0,z] for u,z in ((-.017,.117),(.017,.117),(-.012,.040),(-.034,.040))];quad(p if e<0 else p[::-1],(.52,.53,.52),METAL);q=[v+s*e*.002 for v in p];quad(q[::-1] if e<0 else q,(.52,.53,.52),METAL)
            h=o-d*.022+[0,0,.0452];turned(h-s*.0115,s,((0,.012),(0,.034),(.003,.0425),(.0075,.0450),(.0155,.0450),(.020,.0425),(.023,.034),(.023,.012)),(.075,.076,.080),PLAIN,26);turned(h-s*.0135,s,((0,.0),(0,.012),(.027,.012),(.027,0)),(.50,.51,.50),METAL,12);rod(h-s*.020,h+s*.020,.0045,STEEL,METAL,8)
            for e in (-.022,.022):
                for f in (-.022,.022):screw(o+[e,f,.1284],(0,0,-1),.0042,STEEL,False)
    # A loop of rope to pull it by.
    pipe(bent([(-.10,-l/2+.03,.133),(-.10,-l/2-.012,.128),(-.085,-l/2-.055,.095),(0,-l/2-.075,.085),(.085,-l/2-.055,.095),(.10,-l/2-.012,.128),(.10,-l/2+.03,.133)],6,.4),.0052,(.66,.56,.38),PLAIN,7)
# --- Small things -------------------------------------------------------------------------------------------
def basket(rng,seed=None):
    """From an old freezer: white plastic on wire, worn through at the rim. It narrows downwards, so another fits into it."""
    U=rng.uniform;h=.24;a0,a1,b0,b1=.202,.227,.133,.157;c=(.80,.80,.765);at=lambda z:(a0+(a1-a0)*z/h,b0+(b1-b0)*z/h);tone=lambda:shade(c,U(.93,1.04))
    def hoop(z,r,col,grow=0.):a,b=at(z);a+=grow;b+=grow;q=np.array(rounded(-a,a,-b,b,z,.030,5,(1,1)));pipe(np.concatenate([q,q[:1]]),r,col,PLAIN,7)
    hoop(h-.003,.0036,mix(c,(.50,.40,.32),.25));hoop(.003,.0030,tone())
    for z in (.052,.104,.156,.205):hoop(z,.0019,tone(),.0014)
    for x in np.linspace(-.172,.172,12):f=x/.186;pipe(bent([(f*at(h)[0]*.93,-at(h)[1],h-.002),(f*at(0)[0]*.93,-at(0)[1],.0022),(f*at(0)[0]*.93,at(0)[1],.0022),(f*at(h)[0]*.93,at(h)[1],h-.002)],4,.05),.0017,tone(),PLAIN,6)
    for y in np.linspace(-.100,.100,7):f=y/.115;pipe(bent([(-at(h)[0],f*at(h)[1]*.88,h-.002),(-at(0)[0],f*at(0)[1]*.88,.0052),(at(0)[0],f*at(0)[1]*.88,.0052),(at(h)[0],f*at(h)[1]*.88,h-.002)],4,.05),.0017,tone(),PLAIN,6)
    # Handles at the ends, folded down along the outside.
    for s in (-1,1):x=s*(at(h)[0]+.0052);pipe(bent([(x,-.060,h-.004),(x+s*.0010,-.058,h-.040),(x+s*.0010,.058,h-.040),(x,.060,h-.004)],5,.25),.0030,(.56,.57,.56),METAL,8);rod((x+s*.0010,-.040,h-.040),(x+s*.0010,.040,h-.040),.0055,(.62,.17,.13),PLAIN,10)
    # Rust where the plastic has split.
    for _ in range(9):
        q=rng.choice((0,1));s=rng.choice((-1,1));f=U(-.8,.8);z=rng.choice((h-.003,h-.003,.104,.052));a,b=at(z);p=np.array((s*a,f*b,z)) if q else np.array((f*a,s*b,z));d=np.array((0,1.,0)) if q else np.array((1.,0,0));l=U(.004,.012);rod(p-d*l,p+d*l,.0041 if z>.2 else .0027,shade(RUST,U(.7,1.1)),PLAIN,7)
def drawing(rng):
    """A4, by somebody of five. It has lain face up behind a freezer for years: a fold across it, two corners that rise."""
    w,h=.297,.210;s,t=np.meshgrid(np.linspace(-1,1,31),np.linspace(1,-1,23));curl=.021*np.clip((s+t)/2-.42,0,1)**1.7*2.6+.013*np.clip((-s-t)/2-.50,0,1)**1.6*2.6+.006*np.clip((s-t)/2-.55,0,1)**1.5;z=.0030+curl+.0022*np.exp(-((s-.005)/.035)**2)+.0016*fbm(s*1.7+3,t*1.7,0,6)+.0012*np.abs(s)**2;pull=.010*np.clip(np.abs(s*.5+t*.5)-.5,0,1);x=s*w/2*(1-pull);y=t*h/2*(1-pull);printed(np.stack([x,y,z],-1),tile('drawing'),(1,1,1),back=(.80,.775,.70))
def coin(o,r,t,c,rng,a):
    """Milled edge, raised rim, and something in the middle that thumbs have worn down."""
    # Nineteen years on a floor: the faces are dull and only the rim still shines, so they are not metal to the shader.
    o=np.asarray(o,float);dull=mix(c,(.36,.33,.28),.45);turned(o,(0,0,1),((0,0),(0,r-.0008),(.0003,r),(t-.0003,r),(t,r-.0004),(t,r-.0012),(t-.00025,r-.0015),(t-.00025,r*.80),(t-.00025,0)),c,PLAIN,30,[shade(c,.5)]*2+[shade(c,.8),shade(c,.95),shade(c,1.12),shade(c,1.05),shade(dull,.62),dull,shade(dull,1.06)])
    for k in range(26):v=k*2*pi/26;p=o+[r*.82*cos(v),r*.82*sin(v),t-.0002];ball(p,(.00042,.00042,.00012),shade(c,1.0),PLAIN,4,3)
    # A head in profile, or what is left of it.
    head=np.array([(-.10,-.52),(.22,-.50),(.16,-.30),(.30,-.22),(.33,-.08),(.46,.02),(.35,.14),(.37,.30),(.26,.47),(.02,.56),(-.25,.50),(-.41,.28),(-.38,.02),(-.24,-.18),(-.22,-.36)])*r;s_,c_=sin(a),cos(a);base=len(vtx);push(o+[0,0,t+.00012],(0,0,1),shade(c,1.10),PLAIN,0);[push(o+[x*c_-y*s_,x*s_+y*c_,t-.00018],unit([(x*c_-y*s_)*.6/r,(x*s_+y*c_)*.6/r,1.]),shade(c,.90),PLAIN,0) for x,y in head];tri.extend([base,base+1+j,base+1+(j+1)%15] for j in range(15))
def coins(rng):
    """Three that rolled behind the freezer: two crowns and a big old five. One of them lies half on a crumb."""
    silver=(.62,.62,.60);coin((-.14,.07,.0002),.0125,.0019,silver,rng,.6);first=len(vtx);coin((-.07,.15,.0002),.0125,.0019,shade(silver,.90),rng,2.4);mesh.spin(first,(-.07+.012,.15,0),(0,1,0),.10);coin((.21,-.23,.0002),.01425,.0021,(.60,.585,.55),rng,4.)
LETTERS=dict(L=[[(0,1),(0,0),(.82,0)]],A=[[(0,0),(.5,1),(1,0)],[(.2,.36),(.8,.36)]],G=[[(.5+.5*cos(q),.5+.5*sin(q)) for q in np.linspace(.75,2*pi-.35,15)]+[(.99,.50),(.58,.50)]],
    S=[[(.5+.46*cos(q),.745+.255*sin(q)) for q in np.linspace(.45,1.5*pi,10)]+[(.5+.46*cos(q),.245+.245*sin(q)) for q in np.linspace(.5*pi-.25,-pi+.45,10)]])
def cone(rng):
    """A plain wafer cone, a piece broken off its rim, in a printed paper sleeve. The open end is at +y. One holds it up and looks at it, so
    the print is cut out of the paper's own surface instead of painted, and stays sharp."""
    L=.14;R_=.0262;N=96;ends=np.linspace(0,2*pi,N+1);wide=.055;tx,ty,tw,th=np.array(tile('wafer'))/2048
    # Where it is broken: a wide bite and two nicks, with the grid of the waffle deciding where it gave way.
    off=lambda a,m:(a-m+pi)%(2*pi)-pi
    bite=lambda a:.150*np.exp(-(off(a,1.35)/.44)**4)+.045*np.exp(-(off(a,3.9)/.15)**4)+.026*np.exp(-(off(a,5.2)/.10)**2)
    edges={}
    def skin(F,inner):
        """Rows from below upwards, four quarters side by side, each with the whole tile across."""
        for k in range(4):
            q=ends[k*N//4:(k+1)*N//4+1];Q,F_=np.meshgrid(q,F);rim=1-bite(q)-.010*noise((q%(2*pi-1e-6))*7,0*q,0,9);G=np.where(F_<=.7,F_,.7+(F_-.7)/.3*(rim[None]-.7));rad=.0030+(R_-.0030)*G**.96;down=(1-G)*L/wide;a,b=Q/(2*pi)*16,down*4;line=lambda t:np.exp(-(((t%1)-.5)/.13)**2);ridge=np.maximum(line(a+b),line(a-b));r=rad+.00075*ridge if not inner else np.maximum(.0004,rad-.0021-.0003*ridge)
            P_=np.stack([r*np.cos(Q),-L/2+L*G-(.0004 if inner else 0),r*np.sin(Q)],-1);du,dv=np.gradient(P_,axis=1),np.gradient(P_,axis=0);n=np.cross(dv,du);n/=np.maximum(1e-9,np.linalg.norm(n,axis=2,keepdims=True));out_=np.stack([np.cos(Q),0*Q,np.sin(Q)],-1)*(-1 if inner else 1);n=np.where((n*out_).sum(-1,keepdims=True)<0,-n,n)
            tint=(.40+.55*smooth(.30,1.,G) if inner else .92+.10*G)[...,None]*np.array((1.,.985,.96));grid(P_,n,tint,uv(SIGN,tx+tw*(.004+.992*np.linspace(0,1,len(q))))[None]*np.ones((len(F),1)),ty+th*(.004+.992*(1-np.abs(1-down%2))));edges.setdefault(k,{})[inner]=P_[-1]
    skin(np.concatenate([[.56],np.linspace(.60,.7,4),np.linspace(.73,1,14)]),False);skin(np.concatenate([[.06,.13],np.linspace(.20,1-wide/L,6),np.linspace(.63,.7,3),np.linspace(.74,1,10)]),True)
    for k in range(4):mesh.sheet(np.stack([edges[k][False],edges[k][True]]),(.86,.60,.33),PLAIN,0,flip=True)
    # The sleeve reaches two thirds up and is folded to a point below. It has been squeezed, and its seam has come a little loose.
    top=.655;tall=L*top+.0045
    def paper(a,g,lift=0.):
        """A place on the paper: the angle round, how far up from 0 to 1, how far above it."""
        a,g=np.broadcast_arrays(np.asarray(a,float),np.asarray(g,float));fit=(-.0045+tall*g)/L;t=a%(2*pi*1.03);r=.0030+(R_-.0030)*np.clip(fit,0,1)**.96+.0017+.0022*g**3*(.5+.5*np.sin(a*2+.8))+.0009*np.sin(a*5+g*4)*g+.0010*np.where(a>2*pi*1.0301,0,t/(2*pi*1.03))**12*(.3+g);r=np.where(g<.055,np.minimum(r,.0007+.0042*np.sqrt(np.clip(g/.055,0,1))),r)+lift;return np.stack([r*np.cos(a),-L/2-.0045+tall*g+.0012*np.sin(a*3)*g,r*np.sin(a)],-1)
    def lay(A,G,c,lift=0.):
        P_=paper(A,G,lift);du,dv=np.gradient(P_,axis=1),np.gradient(P_,axis=0);n=np.cross(dv,du);n/=np.maximum(1e-9,np.linalg.norm(n,axis=2,keepdims=True));out_=np.stack([np.cos(A),0*A,np.sin(A)],-1);n=np.where((n*out_).sum(-1,keepdims=True)<0,-n,n);grid(P_,n,np.array(c)*(1+.05*fbm(A*2.3,G*5,0,5))[...,None],PLAIN)
    cream,red,blue=(.945,.915,.835),(.70,.125,.115),(.105,.285,.52);round_=np.linspace(0,2*pi*1.03,73)
    for rows,c in ((np.concatenate([[0,.004,.012,.026,.042],np.linspace(.060,.580,11)]),cream),((.580,.605,.632),blue),(np.linspace(.632,.925,7),cream),((.925,.945,.965),blue),((.965,1.),cream)):lay(*np.meshgrid(round_,np.array(rows)),c)
    A,G=np.meshgrid(round_,(.80,.9,1.));P_=paper(A,G,-.0004);grid(P_,-np.stack([np.cos(A),0*A,np.sin(A)],-1),(.80,.76,.68),PLAIN)
    for k in range(9):f=np.concatenate([[.0005,.004,.012,.026,.042],np.linspace(.060,.578,11)]);lay(np.stack([k*2*pi/9+e*pi/9+1.9*f for e in (0,.5,1)],1),np.stack([f]*3,1),red,.00022)
    # The word twice, seen from outside with the open end up, and a star between.
    at=lambda u,v,mid,g0:(mid-u/np.interp(g0,(0,1),(.0045,.0187)),g0+v/tall)
    def ribbon(line,w,mid,g0,c):
        q=np.array(line,float);d=np.gradient(q,axis=0);d/=np.maximum(1e-9,np.linalg.norm(d,axis=1,keepdims=True));n=np.stack([-d[:,1],d[:,0]],-1);A,G=at(*np.moveaxis(np.stack([q-n*w/2,q,q+n*w/2],1),-1,0),mid,g0);lay(A,G,c,.00024)
    for mid in (pi/2,3*pi/2):
        w,h,gap=.0066,.0094,.0019
        for i,l in enumerate('GLASS'):
            for s in LETTERS[l]:q=[(-2.5*w-2*gap+i*(w+gap)+u*w,(v-.5)*h) for u,v in s];q=[p for a,b in zip(q,q[1:]) for p in ((a,tuple(np.add(np.multiply(a,.9),np.multiply(b,.1))),tuple(np.add(np.multiply(a,.1),np.multiply(b,.9)))) if math.dist(a,b)>.003 else (a,))]+[q[-1]];ribbon(q,.0020,mid,.775,red)
        o=mid+pi/2;A,G=at(*np.array([(0,0),*[((.0030 if j%2==0 else .0013)*sin(j*pi/5),(.0030 if j%2==0 else .0013)*cos(j*pi/5)) for j in range(10)]]).T,o,.775);p=paper(A,G,.00024);base=len(vtx);[push(v,(cos(o),0,sin(o)),blue,PLAIN,0) for v in p];tri.extend([base,base+1+j,base+1+(j+1)%10] for j in range(10))
def strap(rng):
    """A ratchet strap, taut over the lid and down past the side boards of the trailer to hooks under them. In the freezer's frame."""
    U=rng.uniform;y,w=.06,.040;c=(.80,.36,.09);top=1.0275
    line=[(-.700,.110),(-.702,.392),(-.690,.404),(-.330,1.000),(-.318,1.0155),(-.300,1.0225),(-.24,top-.002),(0,top),(.24,top-.002),(.290,1.0225),(.308,1.0155),(.320,1.000),(.690,.404),(.702,.392),(.700,.110)]
    pts=[]
    for (a,b),(d,e) in zip(line,line[1:]):n=max(1,int(math.hypot(d-a,e-b)/.09));pts+=[(a+(d-a)*k/n,b+(e-b)*k/n) for k in range(n)]
    pts=np.array(pts+[line[-1]])
    for off,k in ((0,1.),(-.0016,.8)):
        d=np.gradient(pts,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);n=np.stack([-d[:,1],d[:,0]],-1);q=pts+n*off;v=np.linspace(-1,1,5);P_=np.array([[(a,y+e*w/2,b) for a,b in q] for e in v]);col=np.array(c)*np.where(np.abs(v)>.8,.8,np.where(np.abs(v)<.2,.62,1.))[:,None,None]*k*(.92+.12*noise(np.arange(len(q))*.9,0*q[:,0],0,3))[None,:,None];nn=np.broadcast_to(np.stack([n[:,0],0*n[:,0],n[:,1]],-1)*(1 if off==0 else -1),P_.shape).copy();grid(P_,nn,col,PLAIN)
    for s in (-1,1):
        x=s*.700;pipe(bent([(x,y-.020,.112),(x,y+.020,.112),(x-s*.010,y+.012,.090),(x-s*.034,y+.006,.078),(x-s*.044,y+.006,.094)],4,.3),.0036,(.55,.55,.52),METAL,7);pipe(bent([(x,y+.020,.112),(x,y-.020,.112),(x-s*.010,y-.012,.090),(x-s*.034,y-.006,.078),(x-s*.044,y-.006,.094)],4,.3),.0036,(.55,.55,.52),METAL,7)
    # The ratchet, half way up the slope on the -x side, its handle folded down, the loose end hanging.
    a,b=np.array((-.690,.404)),np.array((-.330,1.000));d=(b-a)/np.linalg.norm(b-a);n=np.array([-d[1],d[0]]);o=a+(b-a)*.36+n*.010;P3=lambda u,v,e:np.array([o[0]+d[0]*u+n[0]*v,y+e,o[1]+d[1]*u+n[1]*v]);steel=(.56,.57,.56)
    for e in (-.027,.027):
        q=[P3(-.055,-.006,e),P3(.060,-.006,e),P3(.060,.012,e),P3(.020,.030,e),P3(-.030,.024,e),P3(-.055,.010,e)]
        for off,s in ((-.0012,-1),(.0012,1)):base=len(vtx);[push(v+[0,off,0],(0,s,0),steel,METAL,0) for v in q];tri.extend([base,base+j,base+j+1] for j in range(1,5))
        pipe([*q,q[0]],.0013,steel,METAL,5);turned(P3(.018,.012,e+(.001 if e>0 else -.001)),(0,1. if e>0 else -1.,0),((0,.0165),(.0020,.0160),(.0030,.012),(.0030,0)),steel,METAL,20)
    rod(P3(.018,.012,-.030),P3(.018,.012,.030),.0070,steel,METAL,12);turned(P3(.018,.012,-.022),(0,1,0),((0,.011),(.0,.0158),(.044,.0158),(.044,.011)),shade(c,.9),PLAIN,18);rod(P3(-.046,.002,-.028),P3(-.046,.002,.028),.0045,steel,METAL,9);rod(P3(-.060,.028,-.032),P3(-.060,.028,.032),.0075,(.10,.10,.105),PLAIN,12)
    for e in (-.030,.030):bar(P3(.018,.026,e),P3(-.062,.029,e),.018,.0024,(n[0],0,n[1]),steel,rng,METAL,.0008,.2)
    e=[P3(.012,.028,0),P3(-.03,.040,0),P3(-.10,.030,0),P3(-.15,.012,0)]+[np.array([P3(-.15,.012,0)[0]-.012-.004*k,y+.004*k,P3(-.15,.012,0)[2]-.055*(k+1)]) for k in range(5)];L_=np.array(e);g=np.array([[p+[.0008*s,s*w/2,0] for p in L_] for s in (-1,0,1)]);mesh.sheet(g,shade(c,.92),PLAIN,0,flip=True);mesh.sheet(g+[.0012,0,0],shade(c,.74),PLAIN,0)
# --- The flowers --------------------------------------------------------------------------------------------
def flowers(rng):
    """A bunch from somebody's garden, bought paper round it, tied to the beam under the big sign with string and hanging head down.
    Its flat side is towards the board. The frame has world axes, so it is built facing south and turned by the ten hundredths the sign stands askew."""
    U=rng.uniform;first=len(vtx);green=[(.20,.33,.11),(.26,.40,.14),(.17,.29,.12)]
    # In its own axes: x to the right as one looks at it from the front, y towards the board, z up. The board's face is at y +.033, the front of the beam at +.035.
    board_=.031;wall=lambda p:np.array([p[0],min(p[1],board_-.012),p[2]])
    heads=[];spots=[]
    while len(spots)<34:
        x,z=U(-.165,.165),U(-.555,-.275)
        if (x/.180)**2+((z+.415)/.150)**2>1 or any(math.hypot(x-a,(z-b)*1.05)<.044 for a,b in spots):continue
        spots.append((x,z))
    spots.sort(key=lambda q:-math.hypot(q[0],q[1]+.415))
    for i,(x,z) in enumerate(spots):
        mid=1-min(1,math.hypot(x/.19,(z+.415)/.17));y=-.030-.072*mid**.7+U(-.010,.010);p=np.array((x,y,z));face=unit([x*3.2,-1.,(z+.40)*2.6-.15]);heads.append((p,face,i));stem=[np.array((x*.05,.012+U(-.006,.006),-.015)),np.array((x*.30,.006,-.13)),np.array((x*.80,(y+.02)*.55,z*.72-.02)),p-face*.012];cord([wall(q) for q in stem],.0021,rng.choice(green),12,5)
    def petal(o,a,out_,l,w,curl,c,tip,n=4,cup=.25):
        """One petal from o along a, bending towards or away from out_."""
        side=np.cross(a,out_);t=np.linspace(0,1,n+1);prof=np.sin(pi*np.clip(t*.86+.10,0,1))**.75;pts=np.array([[wall(o+a*l*f+out_*(curl*f*f*l)+side*e*w/2*g+out_*abs(e)*cup*w*.3*g) for e in (-1,0,1)] for f,g in zip(t,prof)]);col=np.array([[mix(c,tip,f**1.5)]*3 for f in t]);col[:,1]*=.93;mesh.sheet(pts,col,PLAIN,0)
    for p,f,i in heads:
        s=unit(np.cross(f,[.2,.1,1.]));u=np.cross(f,s);kind=(0,1,0,2,1,0,3)[i%7];spin_=U(0,6)
        if kind==0:     # Oxeye daisies
            for k in range(17):a=spin_+k*2*pi/17+U(-.06,.06);petal(p,s*cos(a)+u*sin(a),f,U(.022,.027),.0092,U(-.35,.15),(.90,.90,.84),(.95,.95,.92),3)
            r=.0095;turned(p,f,((-.002,r*.8),(.001,r),(.0045,r*.8),(.0062,r*.4),(.0058,0)),(.86,.62,.10),PLAIN,12)
        elif kind==1:   # Asters, two rings of narrow petals
            c=rng.choice(((.60,.34,.62),(.72,.42,.60),(.52,.36,.66)))
            for ring,(n,l,q) in enumerate(((22,.027,-.10),(16,.019,.45))):
                for k in range(n):a=spin_+ring*.1+k*2*pi/n;petal(p+f*.0015*ring,s*cos(a)+u*sin(a),f,l*U(.9,1.06),.0052,q,shade(c,.86),shade(c,1.12),2)
            turned(p,f,((-.002,.005),(.002,.0065),(.0045,.004),(.0045,0)),(.80,.66,.22),PLAIN,10)
        elif kind==2:   # A dahlia, dark red
            c=(.46,.055,.085)
            for ring,(n,l,q) in enumerate(((13,.036,-.20),(12,.030,.20),(10,.022,.65),(7,.014,1.3))):
                for k in range(n):a=spin_+ring*.26+k*2*pi/n;petal(p+f*(.002+.0035*ring),s*cos(a)+u*sin(a),f,l,.015-.002*ring,q,shade(c,.70),shade(c,1.18),3,.8)
        else:           # Phlox: a cluster of small pale flowers
            for k in range(15):
                a=k*2.4;r=.0072*math.sqrt(k);o=p+(s*cos(a)+u*sin(a))*r+f*(.012-.20*r)
                for m in range(5):b=m*2*pi/5+k;petal(o,unit(s*cos(b)+u*sin(b)+f*.15),f,.0095,.0098,0.,(.90,.74,.80),(.94,.82,.86),2,0.)
                turned(o,f,((0,.0016),(.0014,.0010),(.0014,0)),(.62,.24,.42),PLAIN,6)
        # The green cup behind each head.
        turned(p-f*.012,f,((0,.0025),(.006,.0068),(.0112,.0088)),rng.choice(green),PLAIN,9)
    # Leaves and some gypsophila between them.
    for _ in range(40):
        x,z=U(-.165,.165),U(-.53,-.30)
        if (x/.19)**2+((z+.415)/.150)**2>1:continue
        o=np.array((x*.8,U(-.040,.005),z+.03));a=unit([x*2+U(-.3,.3),U(-.7,.1),-.7+U(-.4,.4)]);petal(o,a,unit(np.cross(a,np.cross([0,-1.,0],a))),U(.055,.085),U(.016,.026),U(-.3,.3),shade(rng.choice(green),.8),shade(rng.choice(green),1.15),4,.5)
    for _ in range(9):
        x,z=U(-.17,.17),U(-.52,-.28);o=np.array((x*.4,-.01,-.16));e=np.array((x,U(-.085,-.035),z));cord([o,(o+e)/2+[0,-.006,0],e],.0009,(.40,.48,.26),6,4)
        for _ in range(8):q=e+[U(-.026,.026),U(-.016,.010),U(-.030,.022)];rod(e*.6+q*.4+[0,0,.008],q,.0006,(.42,.50,.28),PLAIN,3);ball(q,(.0034,.0034,.0030),(.94,.94,.91),PLAIN,6,4)
    # The paper: one sheet rolled to a cone with its edge turned over in front, open at the bottom, tied where the stems come out.
    plants=len(vtx);n,m=121,19;a=np.linspace(-.55,2*pi+.60,n);g=np.linspace(0,1,m);A,G=np.meshgrid(a,g);crease=lambda q:2*np.abs(q/pi%2-1)-1;sway=.034*np.sin(A*1+.6)+.016*crease(A*4+1.)-.045*smooth(5.9,6.9,A);L_=.262+sway;z=-.030-L_*G;rx=.022+.130*G**.72;ry=.017+.060*G**.80;r=1+(.075*crease(A*6+.4)+.040*crease(A*13+1.7*G))*G**.8+.10*fbm(A*2.2,G*4,0,7)*G+.060*(A+.55)/(2*pi+1.15)*(.3+.7*G)
    x=rx*r*np.sin(A);y=-.012-ry*r*np.cos(A)-.018*G;y=np.minimum(y,board_-.004-.004*np.cos(A*5)*G);pts=np.stack([x,y,z],-1);c=np.array((.80,.70,.53))*(1+.13*fbm(A*2,G*5,0,8)+.10*fbm(A*9,G*3,0,9)+.05*crease(A*6+.4)*G)[...,None];c=np.where((G>.955)[...,None],c*1.06,c)
    du,dv=np.gradient(pts,axis=1),np.gradient(pts,axis=0);nn=np.cross(du,dv);nn/=np.maximum(1e-9,np.linalg.norm(nn,axis=2,keepdims=True));mid=np.stack([0*A,-.012-.018*G,z],-1);out_=pts-mid;flip=(nn*out_).sum(-1,keepdims=True)<0;nn=np.where(flip,-nn,nn);grid(pts,nn,c,PLAIN);grid(pts-nn*.0009,-nn,c*.84,PLAIN)
    # Nothing may stick out through the paper: what would, is drawn in towards the middle until it lies inside.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    skin_=pts.reshape(-1,3);cells=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(m-1) for j in range(n-1)];round_=BVHTree.FromPolygons([Vector(q) for q in skin_],cells)
    for i in range(first,plants):
        v=vtx[i];z_=v[2]
        if z_<-.335:continue
        g=min(1,max(0,(-.030-z_)/.262));o=np.array((0,-.012-.018*g,z_));d=np.array(v[:3])-o;l=np.linalg.norm(d)
        if l<1e-6:continue
        hit=round_.ray_cast(Vector(o),Vector(d/l),l+.004)
        if hit[0] is not None:p=o+d/l*max(.001,hit[3]-.005);vtx[i]=(*p.tolist(),*v[3:])
    # The stems' cut ends, the string round them and up over the beam. The knot is the origin.
    for _ in range(22):q=U(0,6.3);r=.013*math.sqrt(U(0,1));p=np.array((r*cos(q),-.012+r*sin(q)*.8,-.05));side=.007*(1 if p[0]>0 else -1);e=p+[r*cos(q)*.9+side,r*sin(q)*.5,U(.055,.092)];rod(p,wall(e),.0023,rng.choice(green),PLAIN,6);rod(wall(e),wall(e)+[0,0,.0006],.0022,(.62,.68,.42),PLAIN,6)
    twine=(.70,.60,.42)
    for k in range(5):t=np.linspace(0,2*pi,21);pipe([(.0205*cos(v),-.012+.0185*sin(v),-.031-.0032*k+.002*sin(v+k)) for v in t],.0015,twine,PLAIN,5)
    ball((0,-.031,-.034),(.006,.005,.006),twine,PLAIN,8,5);pipe(bent([(0,-.033,-.034),(.012,-.036,-.030),(.030,-.036,-.050),(.034,-.034,-.085)],5,.4),.0013,twine,PLAIN,5);pipe(bent([(0,-.033,-.034),(-.010,-.037,-.040),(-.020,-.036,-.075),(-.016,-.035,-.105)],5,.4),.0013,twine,PLAIN,5)
    # Up from the neck and twice over the nail, which outside.py has driven in where the knot is.
    for e in (.003,.010):pipe(bent([(-.011,-.026,-.034),(-.0065,e,-.012),(-.0046,e,.0010),(0,e,.0052),(.0046,e,.0010),(.0065,e,-.012),(.011,-.026,-.034)],5,.35),.0013,twine,PLAIN,5)
    ball((.0015,.004,.0062),(.0045,.0060,.0040),twine,PLAIN,8,5)
    mesh.spin(first,(0,0,0),(0,0,1),.10)
