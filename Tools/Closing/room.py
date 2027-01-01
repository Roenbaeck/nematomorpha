"""The room inside the kiosk: floor, walls, ceiling, the inner side of its three openings, and what is screwed to it.

In the kiosk's own axes, as place() in shore.py sets them: x to the south, y out through the hatch, z from the yard.
The floor lies at .20. goods.py fills the shelves and the counter."""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh
from mesh import *
from joinery import *
X0,X1,Y0,Y1,FLOOR,TOP=-2.08,2.08,-3.30,-.12,.20,2.60
HATCH=(-1.27,1.27,1.02,2.36);WINDOW=(-2.26,-1.38,1.06,1.92);DOOR=(-2.32,-1.44,.20,2.12)
FREEZER=(1.41,2.03,-1.405,-.155)     # where it stood for nineteen years
SHELVES=((-1.80,.50,(1.12,1.47,1.82,2.17),.26),)     # back wall: from, to, heights, depth
ABOVE=(-1.36,-.20,(1.40,1.77),.235)                  # above the freezer
def near(x,y,line):
    """How far each point is from a line of steps."""
    best=np.full(np.shape(x),9.)
    for a,b in zip(line,line[1:]):a,b=np.array(a),np.array(b);d=b-a;t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/(d@d),0,1);best=np.minimum(best,np.hypot(x-a[0]-t*d[0],y-a[1]-t*d[1]))
    return best
def dusty(x,y):
    """How thick the dust lies where the freezer stood: in the middle little, towards the wall and round its edges most."""
    x0,x1,y0,y1=FREEZER;inside=smooth(x0-.015,x0+.02,x)*smooth(y0-.015,y0+.02,y)*(1-smooth(y1-.02,y1+.03,y));edge=np.minimum(np.minimum(x-x0,x1-x),np.minimum(y-y0,y1-y));d=.38+.45*np.exp(-np.maximum(0,edge)/.075)+.35*smooth(x1-.22,x1,x)+.55*fbm(x*6,y*6,0,31)+.30*fbm(x*21,y*21,0,32)
    # Its feet and castors have left clean spots, and two tracks where it was lifted on to the trolley this morning.
    for a in (x0+.09,x1-.09):
        for b in (y0+.10,y1-.10):d=d*(1-.95*np.exp(-(np.hypot(x-a,y-b)/.032)**4))
    for a in (x0+.17,x1-.17):d=d*(1-.75*np.exp(-((x-a-.012*np.sin(y*5))/.014)**2)*smooth(-1.35,-1.2,y))
    return np.clip(d,0,1)*inside
def floor(rng):
    ways=[[(2.05,-1.88),(1.1,-1.95),(.35,-1.35),(.0,-.70)],[(.35,-1.35),(-.75,-1.45),(-1.18,-1.55)],[(-.9,-.62),(.75,-.60)],[(-1.2,-.8),(-1.2,-2.4)],[(.4,-1.6),(.35,-2.5)]]
    def colour(a,l,own):
        x,y=X0+a,Y0+l;r=np.minimum.reduce([near(x,y,w)*(1. if i<3 else 1.35) for i,w in enumerate(ways)]);worn=np.clip((1-smooth(.12,.62,r+.38*fbm(x*2.3,y*2.3,0,3)+.10*fbm(x*11,y*4,own,4)))*(.80+.35*fbm(x*17,y*3,0,6)),0,1)
        d=dusty(x,y);x0,x1,y0,y1=FREEZER;under=(x>x0)&(y>y0)&(y<y1);worn=np.where(under,.04,worn);tone=.92+.16*own
        painted_=np.array((.70,.83,.80))*tone;bare=np.array((1.10,.98,.83))*(.90+.22*own);c=painted_*(1-worn[...,None])+bare*worn[...,None]
        # Dirt along the walls, below the counter, and in a line where the mop has never got under the freezer.
        wall=np.minimum.reduce([x-X0,X1-x,y-Y0,Y1-y]);c=c*(1-.36*np.exp(-wall/.07))[...,None]*(1-.22*np.clip(fbm(x*1.7,y*1.7,0,12),0,1))[...,None]
        rim=np.where((y>y0-.07)&(y<y1+.05)&(x>x0-.06),np.exp(-(np.minimum(np.abs(x-x0),np.where(x>x0-.01,np.minimum(np.abs(y-y0),np.abs(y-y1)),9))/.012)**2),0);c=c*(1-.48*rim)[...,None]
        c=np.where(under[...,None],c*1.10,c);grey=np.array((1.22,1.26,1.30));return c*(1-.72*d[...,None])+grey*.72*d[...,None]
    boarding((X0,Y0,FLOOR),(1,0,0),(0,1,0),(0,0,1),X1-X0,Y1-Y0,rng,colour,.119,step=.060,groove=.0045,m=BOARD,marks=[(0,4.16,FREEZER[2]-Y0,FREEZER[3]-Y0,1.),(FREEZER[0]-X0,4.16,-1,9,1.)])
    U=rng.uniform
    for x in np.arange(X0+.05,X1,.119):
        for y in (-2.7,-1.95,-1.2,-.45):
            for e in (.02,.075):
                if x+e<X1-.02:turned((x+e+U(-.003,.003),y+U(-.006,.006),FLOOR-.0004),(0,0,1),((0,.0042),(.0012,.0030),(.0013,0)),(.20,.18,.16),PLAIN,7)
def plaster(kind,a0,sign,seed):
    """The colour of a wall. a0 and sign turn the distance along it into the kiosk's own axis."""
    def colour(a,z,own):
        at=a0+sign*a;low=smooth(.802,.798,z)[...,None];tone=(.95+.09*own);cream=np.array(CREAM)*tone;dado=np.array(DADO)*(.94+.12*own);c=cream*(1-low)+dado*low
        # Nicotine and frying fat towards the ceiling, splashes and shoe marks at the bottom, and paint knocked off where people pass.
        c=c*(1-np.array((.05,.10,.22))*smooth(1.5,2.4,z)[...,None])*(1-.30*np.exp(-z/.12))[...,None]*(1+.07*fbm(at*1.3,z*1.3,0,seed))[...,None]
        chip=np.clip(smooth(.30,.44,fbm(at*9+own*3,z*2.6,own,seed+1))*(1.1-.5*smooth(.4,1.3,z))+.8*smooth(.50,.62,fbm(at*14,z*14,0,seed+2))*np.exp(-z/.5),0,.85)[...,None];wood=np.array(mix(BARE,GREYED,.5*own+.2));return c*(1-chip)+wood*chip
    return colour
GHOST=(1.09,1.115,1.19)
def walls(rng):
    H=TOP-FLOOR;line=lambda n:(0,n,-1,.80,1.);f=FREEZER
    south=[line(3.18),(f[2]-Y0,f[3]-Y0,.02,1.015,(1.12,1.12,1.14)),(f[2]-Y0-.01,f[3]-Y0+.01,1.015,1.034,(.66,.62,.56)),(2.02,2.30,1.62,1.92,GHOST)]
    boarding((X1,Y0,FLOOR),(0,1,0),(0,0,1),(-1,0,0),3.18,H,rng,plaster('s',Y0,1,41),holes=[(DOOR[0]-Y0,DOOR[1]-Y0,-1,DOOR[3]-FLOOR)],marks=south)
    boarding((X0,Y1,FLOOR),(0,-1,0),(0,0,1),(1,0,0),3.18,H,rng,plaster('n',Y1,-1,51),holes=[(Y1-WINDOW[1],Y1-WINDOW[0],WINDOW[2]-.032-FLOOR,WINDOW[3]-FLOOR)],marks=[line(3.18),(.42,.86,1.22,1.80,GHOST),(2.38,2.66,1.36,1.62,GHOST)])
    boarding((X0,Y0,FLOOR),(1,0,0),(0,0,1),(0,1,0),4.16,H,rng,plaster('b',X0,1,61),marks=[line(4.16),(3.50,3.95,1.15,1.62,GHOST)])
    boarding((X1,Y1,FLOOR),(-1,0,0),(0,0,1),(0,-1,0),4.16,H,rng,plaster('f',X1,-1,71),holes=[(X1-HATCH[1],X1-HATCH[0],HATCH[2]-FLOOR,HATCH[3]-FLOOR)],marks=[line(4.16),(.20,.62,1.02,1.30,GHOST)])
    def above(a,l,own):
        y,x=Y0+a,X0+l;c=np.array((.83,.80,.715))*(.95+.08*own);r=np.hypot(x+.95,y+2.35);fat=np.exp(-(r/.55)**2)*(.8+.6*fbm(x*3,y*3,0,81));stain=np.exp(-((r-.30-.10*fbm(x*2,y*2,0,83))/.022)**2);return c*(1-np.array((.16,.28,.46))*np.clip(fat,0,1)[...,None])*(1-np.array((.12,.20,.30))*stain[...,None])*(1+.05*fbm(x*1.1,y*1.1,0,82))[...,None]
    boarding((X0,Y0,TOP),(0,1,0),(1,0,0),(0,0,-1),3.18,4.16,rng,above,.135,step=.21,m=PLAIN)
    # Tarred paper behind the boards, so that no daylight comes through a joint or a corner.
    def behind(axis,at,a0,a1,z0,z1,hole=None):
        spans=[(a0,a1,z0,z1)] if hole is None else [(a0,hole[0],z0,z1),(hole[1],a1,z0,z1),(hole[0],hole[1],hole[3],z1),(hole[0],hole[1],z0,hole[2])]
        for a,b,c,d in spans:
            if b-a<.01 or d-c<.01:continue
            q=[(at,a,c),(at,b,c),(at,b,d),(at,a,d)] if axis==0 else [(a,at,c),(b,at,c),(b,at,d),(a,at,d)];n=np.zeros(3);n[axis]=-np.sign(at-(0 if axis==0 else -1.7));base=len(vtx);[push(p,n,(.10,.092,.082),PLAIN,0) for p in q];triangles([(0,1,2,3)],base)
    e=.013;behind(0,X1+e,Y0-e,Y1+e,FLOOR-.012,TOP+.012,(DOOR[0]-.018,DOOR[1]+.018,DOOR[2]-.012,DOOR[3]+.018));behind(0,X0-e,Y0-e,Y1+e,FLOOR-.012,TOP+.012,(WINDOW[0]-.016,WINDOW[1]+.016,WINDOW[2]-.02,WINDOW[3]+.016));behind(1,Y0-e,X0-e,X1+e,FLOOR-.012,TOP+.012);behind(1,Y1+e,X0-e,X1+e,FLOOR-.012,TOP+.012,(HATCH[0]-.01,HATCH[1]+.01,HATCH[2]-.045,HATCH[3]))
    quad([(X0-e,Y0-e,FLOOR-.011),(X1+e,Y0-e,FLOOR-.011),(X1+e,Y1+e,FLOOR-.011),(X0-e,Y1+e,FLOOR-.011)],(.10,.092,.082))
    # Skirting, and a quarter round under the ceiling.
    grey=(.52,.56,.52);S=.045
    for a,b,side in (((X1-.007,Y0,FLOOR+S),(X1-.007,DOOR[0]-.075,FLOOR+S),0),((X1-.007,DOOR[1]+.075,FLOOR+S),(X1-.007,Y1,FLOOR+S),0),((X0+.007,Y0,FLOOR+S),(X0+.007,Y1,FLOOR+S),0),((X0,Y0+.007,FLOOR+S),(X1,Y0+.007,FLOOR+S),0),((X0,Y1-.007,FLOOR+S),(X1,Y1-.007,FLOOR+S),0)):bar(a,b,.09,.014,(0,0,1),paint(rng,grey,.34,scale=2.),rng,TIMBER,.004,.16)
    for a,b in (((X1-.012,Y0,TOP-.012),(X1-.012,Y1,TOP-.012)),((X0+.012,Y0,TOP-.012),(X0+.012,Y1,TOP-.012)),((X0,Y0+.012,TOP-.012),(X1,Y0+.012,TOP-.012)),((X0,Y1-.012,TOP-.012),(X1,Y1-.012,TOP-.012))):bar(a,b,.024,.024,(0,0,1),paint(rng,(.80,.76,.65),.05),rng,PLAIN,.008,.3)
def casing(rng,a,b,side,n,c=(.80,.775,.69),w=.075,t=.017,wear=.22,lows=(),m=TIMBER):
    """Flat trim round an opening, screwed to the wall: from a to b on the wall's face, n towards the room."""
    a,b,n=[np.asarray(q,float) for q in (a,b,n)];bar(a+n*t/2,b+n*t/2,w,t,side,paint(rng,c,wear,lows=lows),rng,m,.004,.12);L=np.linalg.norm(b-a);d=(b-a)/L
    for f in ([.06,L/2,L-.06] if L>.7 else [.06,L-.06]):screw(a+d*f+n*(t-.0002),n,.0042,(.52,.50,.45))
def openings(rng):
    U=rng.uniform;pale=(.80,.775,.69)
    # The door: jambs and head line the thickness of the wall, outside the clear width. The leaf closes against a stop.
    y0,y1,z0,z1=DOOR
    for y,s in ((y0,-1),(y1,1)):
        bar((2.128,y+s*.009,FLOOR-.02),(2.128,y+s*.009,z1+.018),.105,.018,(1,0,0),paint(rng,pale,.30,lows=((.45,.10,.55),(.05,.05,.7))),rng,TIMBER,.003,.12);casing(rng,(X1,y+s*.0385,FLOOR),(X1,y+s*.0385,z1+.075),(0,1,0),(-1,0,0),t=.014 if s>0 else .0085,lows=((.48,.12,.6),(.03,.06,.7)))
        bar((2.150,y-s*.006,FLOOR+.002),(2.150,y-s*.006,z1),.022,.012,(1,0,0),paint(rng,pale,.20),rng,TIMBER,.002,.2) if s>0 else None
    bar((2.128,y0-.018,z1+.009),(2.128,y1+.018,z1+.009),.105,.018,(1,0,0),paint(rng,pale,.12),rng,PLAIN,.003,.2);casing(rng,(X1,y0,z1+.0385),(X1,y1,z1+.0385),(0,0,1),(-1,0,0),t=.014)
    # The batten outside ends flush with the jambs, so a lath covers both edges.
    for y,s in ((y0,-1),(y1,1)):slab((2.1835,y+s*.0035,(FLOOR-.02+z1)/2),(.031,.010,z1-FLOOR+.02),shade(pale,.93),TIMBER,U(0,9),.0015)
    # The strike plate, with the mark the latch has made beside it.
    slab((2.10,y1+.0005,1.115),(.022,.0012,.075),STEEL,METAL,0,.0004);slab((2.10,y1-.0004,1.118),(.012,.001,.026),(.03,.03,.03),PLAIN,0,.0003)
    for z in (1.088,1.142):screw((2.10,y1-.0001,z),(0,-1,0),.0035)
    # The threshold: oak, hollowed by feet, with a strip of brass that carts have dented. Its top is level with the floor.
    ys=np.linspace(y0,y1,13);dip=lambda y:-.0045*np.exp(-((y+1.88)/.24)**2);xs=[2.076,2.084,2.12,2.20,2.246,2.256,2.256];zs=[0,.001,.001,.0005,-.002,-.010,-.045];pts=np.array([[(x,y,FLOOR+z+(dip(y) if i<5 else 0)) for y in ys] for i,(x,z) in enumerate(zip(xs,zs))]);first=len(vtx);mesh.sheet(pts,(1.0,.88,.70),BOARD,0)
    for i in range(first,len(vtx)):j,k=divmod(i-first,13);v=vtx[i];vtx[i]=(*v[:3],uv(BOARD,.2+.45*k/12),*v[4:7],(3+.12+.76*j/6)*.0922,*(shade(v[8:11],1.12-.25*abs(k-6)/6)),v[11])
    turn=[(2.088,.0012),(2.092,.0034),(2.108,.0034),(2.112,.0012)];mesh.sheet(np.array([[(x,y,FLOOR+z+dip(y)+.0007*sin(y*91)) for y in ys] for x,z in turn]),BRASS,METAL)
    for y in np.linspace(y0+.08,y1-.08,5):screw((2.10,y,FLOOR+.0034+float(dip(y))),(0,0,1),.004,BRASS)
    for y in (y0,y1):slab((2.166,y+(.006 if y==y0 else -.006),FLOOR-.028),(.18,.012,.05),(.30,.26,.21),TIMBER)
    slab((2.165,(y0+y1)/2,FLOOR-.045),(.17,y1-y0-.02,.05),(.33,.28,.22),PLAIN,0,.006)
    # The window: deep reveals, a stop, two hinged casements' worth of putty and paint are outside already. The sill is one thick board.
    y0,y1,z0,z1=WINDOW
    for y,s in ((y0,-1),(y1,1)):bar((-2.125,y+s*.008,z0-.02),(-2.125,y+s*.008,z1),.10,.016,(1,0,0),paint(rng,pale,.24),rng,TIMBER,.003,.12);casing(rng,(X0,y+s*.0375,z0-.010),(X0,y+s*.0375,z1+.075),(0,1,0),(1,0,0))
    bar((-2.125,y0-.016,z1+.008),(-2.125,y1+.016,z1+.008),.10,.016,(1,0,0),paint(rng,pale,.10),rng,PLAIN,.003,.12);casing(rng,(X0,y0,z1+.0375),(X0,y1,z1+.0375),(0,0,1),(1,0,0))
    # Under the glass a rail, which hides where cladding and boards end.
    bar((-2.192,y0+.002,1.050),(-2.192,y1-.002,1.050),.088,.026,(1,0,0),paint(rng,pale,.35),rng,PLAIN,.005,.12)
    sun=paint(rng,(.84,.82,.75),.30,lows=((.45,.20,.35),(.78,.10,.45)));bar((-2.005,y0-.10,1.036),(-2.005,y1+.10,1.036),.29,.028,(1,0,0),sun,rng,PLAIN,.007,.09);bar((-2.05,y0-.07,1.010),(-2.05,y1+.07,1.010),.05,.022,(0,0,1),paint(rng,pale,.15),rng,TIMBER,.004,.2)
    # The hatch: lining, casing, and brackets under the inner counter, which is there already.
    x0,x1,z0,z1=HATCH
    for x,s in ((x0,-1),(x1,1)):bar((x-s*.005,-.045,z0-.005),(x-s*.005,-.045,z1-.002),.150,.010,(0,1,0),paint(rng,pale,.28,lows=((.06,.08,.6),)),rng,TIMBER,.002,.12);casing(rng,(x+s*.0335,Y1,z0-.045),(x+s*.0335,Y1,z1+.070),(1,0,0),(0,-1,0),lows=((.05,.1,.5),))
    bar((x0,-.045,z1-.005),(x1,-.045,z1-.005),.150,.010,(0,1,0),paint(rng,pale,.10),rng,PLAIN,.002,.2);casing(rng,(x0-.004,Y1,z1+.0355),(x1+.004,Y1,z1+.0355),(0,0,1),(0,-1,0))
    for x in (-1.14,-.10,1.10):bar((x,-.134,.70),(x,-.134,.972),.035,.024,(1,0,0),paint(rng,pale,.2),rng);bar((x,-.146,.958),(x,-.215,.958),.035,.026,(1,0,0),paint(rng,pale,.2),rng,PLAIN);bar((x,-.146,.74),(x,-.205,.94),.030,.020,(1,0,0),paint(rng,pale,.2),rng)
    # Along the front edge of the old counter boards runs a strip, worn bright by thirty years of elbows.
    bar((x0+.004,-.2275,.994),(x1-.075,-.2275,.994),.044,.011,(0,0,1),lambda f:shade((1.10,.95,.74),.9+.35*math.exp(-((f-.5)/.3)**2)),rng,BOARD,.004,.2)
    # And between the inner and the outer counter a fillet, where the hatch comes down.
    bar((x0+.006,.0085,1.0125),(x1-.006,.0085,1.0125),.030,.013,(0,1,0),lambda f:shade((.92,.82,.68),.85+.3*float(noise(f*19,1,0,3))),rng,BOARD,.003,.2)
    # The ledge that carries the box Maj packs, on two flap irons.
    bar((-.90,-.305,1.003),(-.34,-.305,1.003),.142,.018,(0,1,0),paint(rng,(.80,.78,.70),.25),rng,PLAIN,.004,.12)
    # Their arms pass under the counter, so there is a batten between them and the ledge.
    bar((-.885,-.300,.9835),(-.355,-.300,.9835),.055,.021,(0,1,0),paint(rng,pale,.2),rng,PLAIN,.003,.2)
    for x in (-.84,-.40):
        bar((x,-.1225,.735),(x,-.1225,.9705),.024,.005,(1,0,0),STEEL,rng,PLAIN,.001);bar((x,-.122,.9705),(x,-.366,.9705),.024,.005,(1,0,0),STEEL,rng,PLAIN,.001);bar((x,-.126,.765),(x,-.338,.966),.016,.006,(1,0,0),STEEL,rng,PLAIN,.001)
        for z in (.755,.80,.90):screw((x,-.125,z),(0,-1,0),.0045)
def curtain(rng):
    """Short, faded by the sun, drawn to one side on a brass rail."""
    y0,y1,_,z1=WINDOW;z=z1+.115;x=-2.018;rod((x,y0-.12,z),(x,y1+.12,z),.0055,BRASS,METAL,9)
    for y in (y0-.12,y1+.12):ball((x,y,z),(.010,.012,.010),BRASS,METAL,10,6);rod((X0,y+(.03 if y<y0 else -.03),z),(x,y+(.03 if y<y0 else -.03),z),.004,BRASS,METAL,7)
    a,b=y0-.095,y0+.150;N=104;s=np.linspace(0,1,N);f=np.linspace(0,1,17);folds=9
    S_,F_=np.meshgrid(s,f);wide=1-.20*np.sin(pi*np.clip(F_/.9,0,1))**1.4+.10*F_;swing=np.sin(S_*folds*2*pi+.7*np.sin(F_*3+S_*7));Y=a+(b-a)*(.0+S_*wide)+.006*np.cos(S_*folds*2*pi)*F_;Xc=x+(.0085+.012*F_)*swing*(.75+.25*np.sin(S_*17))+.004*np.sin(F_*9+S_*20);Z=z+.012-(.80+.012*np.sin(S_*folds*2*pi)+.010*np.sin(S_*5))*F_
    pts=np.stack([Xc,Y,Z],-1);stripe=((s*folds*2.0*2)%1<.36)[None,:]*np.ones((17,1));c=np.array((.87,.83,.72))*(1-stripe[...,None])+np.array((.66,.33,.27))*stripe[...,None];c=c*(1+.10*F_[...,None]*np.array((1,1,.8)))*(.90+.13*swing[...,None]);hem=(np.abs(F_-.955)<.02)[...,None];mesh.sheet(pts,c*np.where(hem,.86,1.),PLAIN,0,flip=True)
    for i in range(folds):
        q=(i+.25)/folds;y=a+(b-a)*q;t=np.linspace(0,2*pi,11);pipe([(x+.0105*sin(e),y,z+.0105*cos(e)-.002) for e in t],.0011,BRASS,METAL,5)
def shelf(rng,a,b,depth,z,n,c=(.80,.775,.69),irons=True):
    """A shelf on irons against a wall. a and b are its ends on the wall, n points into the room."""
    a,b,n=[np.array([*q,0.]) for q in (a,b,n)];d=unit(b-a);L=np.linalg.norm(b-a);up=np.array([0,0,1.]);bar(a+n*depth/2+up*(z-.010),b+n*depth/2+up*(z-.010),depth-.004,.020,n,paint(rng,c,.22,lows=((rng.random(),.10,.3),)),rng,PLAIN,.004,.11)
    if not irons:return
    for f in np.linspace(.12,L-.12,max(2,round(L/.75)+1)):
        p=a+d*f+up*(z-.0215);bar(p+n*.003,p+n*.003-up*.20,.022,.005,d,(.70,.70,.66),rng,PLAIN,.001,.2);bar(p+n*.003,p+n*(depth-.03),.022,.004,d,(.70,.70,.66),rng,PLAIN,.001,.2);pipe([p+n*.007-up*.17,p+n*.075-up*.060,p+n*(depth-.055)-up*.004],.0045,(.70,.70,.66),PLAIN,7)
        for q in (.05,.17):screw(p+n*.0055-up*q,n)
def shelving(rng):
    x0,x1,zs,depth=SHELVES[0]
    for z in zs:shelf(rng,(x0,Y0),(x1,Y0),depth,z,(0,1))
    y0,y1,zs,depth=ABOVE
    for z in zs:shelf(rng,(X1,y0),(X1,y1),depth,z,(-1,0))
    # Strips with bare hooks, and one hook with a bottle opener on a string.
    rail=lambda a,b,n,count,bent_=():hooks(rng,a,b,n,count,bent_)
    rail((-2.08,-2.46,1.93),(-2.08,-3.20,1.93),(1,0,0),6,(2,));rail((1.36,-.12,1.86),(1.98,-.12,1.86),(0,-1,0),5,(3,));rail((-1.72,-3.30,1.02),(-.60,-3.30,1.02),(0,1,0),8,(1,6))
def hooks(rng,a,b,n,count,odd=()):
    a,b,n=[np.asarray(q,float) for q in (a,b,n)];d=unit(b-a);L=np.linalg.norm(b-a);up=np.array([0,0,1.]);bar(a+n*.008,b+n*.008,.065,.016,up,paint(rng,(.77,.74,.65),.3),rng,TIMBER,.005,.15)
    for i,f in enumerate(np.linspace(.06,L-.06,count)):
        p=a+d*f+n*.016;tilt=.5 if i in odd else 0.;s=unit(d*tilt+n);pipe(bent([p+up*.010,p+s*.020+up*.008,p+s*.030-up*.012,p+s*.042-up*.018,p+s*.052+up*.004],5),.0021,BRASS if i%3 else STEEL,METAL,7);turned(p,n,((0,.0085),(.0015,.0080),(.0022,.004),(.0022,0)),BRASS if i%3 else STEEL,PLAIN,10)
    for f in (.02,L-.02):screw(a+d*f+n*.0158,n)
def electric(rng):
    """Grey pipe along the ceiling, a switch by the door, the fuse box, three sockets, and a strip lamp that is off."""
    grey=(.72,.71,.66);z=TOP-.045
    wire(bent([(1.985,-.128,2.33),(1.985,-.128,z),(1.985,-1.02,z),(1.985,-1.40,z)],6,.10),.0065,grey);wire(bent([(1.985,-1.40,z),(1.985,-1.70,z),(.62,-1.70,z)],6,.05),.0065,grey);wire(bent([(2.0735,-1.335,1.40),(2.0735,-1.335,z),(1.985,-1.335,z)],6,.4),.0065,grey);wire([(2.0735,-1.13,.86),(2.0735,-1.13,1.38)],.0065,grey);wire(bent([(1.985,-.128,z),(-1.95,-.128,z),(-2.0735,-.128,z),(-2.0735,-.62,z),(-2.0735,-.62,1.36)],6,.03),.0065,grey)
    for p,n in (((2.0735,-1.335,1.9),(-1,0,0)),((-2.0735,-.62,2.1),(1,0,0)),((.9,-.128,z),(0,-1,0)),((-.9,-.128,z),(0,-1,0)),((1.985,-1.02,z),(0,0,-1))):
        p,n=np.array(p),np.array(n,float);s=np.array([0,0,1.]) if n[2]==0 else np.array([0,1.,0]);w=np.cross(s,n);slab(p,np.abs(w)*.030+np.abs(s)*.012+np.abs(n)*.016,(.80,.79,.74),PLAIN,0,.003)
    # The switch: a rocker, with a dark smear round it.
    slab((2.074,-1.335,1.36),(.026,.074,.078),(.85,.83,.75),PLAIN,0,.006);slab((2.060,-1.335,1.362),(.006,.030,.044),(.88,.86,.79),PLAIN,0,.002);socket((2.08,-1.13,.80),(-1,0,0));socket((1.46,-3.30,.55),(0,1,0));socket((-2.08,-.62,1.32),(1,0,0),two=True)
    # Fuses: a cream box with six porcelain caps under a flap that has lost its lid.
    slab((1.80,-.165,2.20),(.30,.09,.24),(.80,.78,.70),PLAIN,0,.008);slab((1.80,-.212,2.20),(.26,.004,.20),(.10,.10,.10),PLAIN,0,.001)
    for i in range(3):
        for k,zz in enumerate((2.245,2.155)):turned((1.715+i*.085,-.213,zz),(0,-1,0),((0,.028),(.012,.027),(.024,.021),(.026,.015),(.023,.013),(.023,0)),(.90,.89,.85),PLAIN,16);turned((1.715+i*.085,-.2362,zz),(0,-1,0),((0,.009),(.001,0)),((.72,.20,.16),(.25,.42,.62),(.72,.62,.20))[(i+k)%3],PLAIN,10)
    # The lamp: a white tray under the ceiling with two dead tubes, grey with flies.
    x0,x1,y=-.64,.64,-1.70;pts=np.array([[(x,y+e,TOP-h) for x in np.linspace(x0,x1,9)] for e,h in ((-.085,.0),(-.078,.022),(-.040,.040),(.040,.040),(.078,.022),(.085,.0))]);mesh.sheet(pts,(.80,.79,.73),PLAIN,0,flip=True)
    for x,s in ((x0,-1),(x1,1)):q=[(x,y+e,TOP-h) for e,h in ((-.085,.0),(-.078,.022),(-.040,.040),(.040,.040),(.078,.022),(.085,.0))];base=len(vtx);[push(v,(s,0,0),(.76,.75,.69),PLAIN,0) for v in q];tri.extend([base,base+j,base+j+1] for j in range(1,5))
    for e in (-.042,.042):
        turned((x0+.045,y+e,TOP-.062),(1,0,0),((0,.0),(0,.0125),(.012,.0130),(.012,.0128),(.014,.0128),(.05,.0128),(1.14,.0128),(1.178,.0128),(1.178,.0130),(1.19,.0125),(1.19,0)),(.87,.88,.86),PLAIN,14,[STEEL,STEEL,STEEL,(.34,.33,.31),(.38,.37,.35),(.87,.88,.86),(.87,.88,.86),(.38,.37,.35),STEEL,STEEL,STEEL])
        for x in (x0+.030,x1-.030):slab((x,y+e,TOP-.052),(.018,.026,.050),(.84,.83,.78),PLAIN,0,.003)
def fridge(rng):
    """Tall, white, for bottles. It has been pulled out of its socket and stands ajar so that it will not go mouldy."""
    cx,cy,w,d,z0,z1=.93,-3.015,.74,.52,FLOOR,2.03;x0,x1,y0,y1=cx-w/2,cx+w/2,cy-d/2,cy+d/2-.045;t=.045;white=ENAMEL;U=rng.uniform
    def aged(q):s=float(.05*fbm(q[0]*3,q[1]*3+q[2]*2,0,7));k=math.exp(-(q[2]-z0)/.05);return mix(shade(white,1+s),(.52,.40,.29),.55*k*float(noise(q[0]*30,q[1]*30,q[2]*9,3)))
    for x,s in ((x0+t/2,-1),(x1-t/2,1)):slab((x,(y0+y1)/2,(z0+.09+z1)/2),(t,y1-y0,z1-z0-.09),aged,PLAIN,0,.010)
    slab((cx,y0+.02,(z0+.09+z1)/2),(w-.02,.04,z1-z0-.09),aged,PLAIN,0,.006);slab((cx,(y0+y1)/2,z1-.075),(w-2*t+.004,y1-y0,.15),aged,PLAIN,0,.008);slab((cx,(y0+y1)/2,z0+.20),(w-2*t+.004,y1-y0,.22),aged,PLAIN,0,.006)
    # The panel over the door, with a faded picture of four ices, and the grille below it.
    printed(flat([(cx+.27,y1+.0012,z1-.022),(cx-.27,y1+.0012,z1-.022),(cx-.27,y1+.0012,z1-.130),(cx+.27,y1+.0012,z1-.130)],4,2),tile('cones'),(.94,.95,.97))
    for k in range(7):bar((cx-.27,y1+.004,z0+.125+k*.022),(cx+.27,y1+.004,z0+.125+k*.022),.013,.009,(0,.5,1),(.24,.25,.25),rng,PLAIN,.002,.2)
    slab((cx,y1-.03,z0+.045),(w-.06,.02,.09),(.10,.10,.10),PLAIN)
    for x in (x0+.05,x1-.05):
        for y in (y0+.05,y1-.05):turned((x,y,z0),(0,0,1),((0,.018),(.015,.018),(.015,.009),(.09,.009)),(.12,.12,.12),PLAIN,10)
    # Inside: five wire shelves, two of them pushed together, and a drain with a brown trail under it.
    inn=(.80,.81,.79);a,b,c_,e=x0+t,x1-t,y0+.04,y1;lo,hi=z0+.31,z1-.15
    for zz in (lo+.10,lo+.42,lo+.74,lo+.82,lo+1.12):
        for y in (c_+.02,(c_+e)/2,e-.03):rod((a+.004,y,zz),(b-.004,y,zz),.0032,(.84,.84,.80),PLAIN,6)
        for x in np.linspace(a+.03,b-.03,17):rod((x,c_+.012,zz+.0045),(x,e-.022,zz+.0045),.0016,(.84,.84,.80),PLAIN,5)
        for x in (a+.004,b-.004):slab((x,(c_+e)/2,zz-.008),(.010,e-c_-.06,.010),(.72,.72,.68),PLAIN,0,.002)
    for x in np.linspace(a+.12,b-.12,2):slab((x,c_+.004,(lo+hi)/2),(.016,.008,hi-lo-.04),(.70,.71,.69),METAL,0,.001)
    turned((cx,c_+.02,lo),(0,0,1),((0,.012),(.002,.011),(.002,0)),(.15,.14,.13),PLAIN,10)
    # The door frame stands open by a hand's breadth. Its glass shows only where labels and dirt are on it.
    first=len(vtx);hx,hy=x0+.004,y1+.006;turn_=x1-.004;W_=w-.008;f=.052;zb,zt=z0+.315,z1-.165;fr=(.79,.80,.79)
    for x in (hx+f/2,hx+W_-f/2):slab((x,hy+.020,(zb+zt)/2),(f,.036,zt-zb),fr,PLAIN,0,.007)
    for z in (zb+f/2,zt-f/2):slab((hx+W_/2,hy+.020,z),(W_-2*f+.004,.034,f),fr,PLAIN,0,.006)
    seal=[(hx+.018,zb+.018),(hx+W_-.018,zb+.018),(hx+W_-.018,zt-.018),(hx+.018,zt-.018)]
    for (p,q),(r,s) in zip(seal,seal[1:]+seal[:1]):bar((p,hy-.003,q),(r,hy-.003,s),.016,.008,(1,0,0) if p==r else (0,0,1),(.50,.50,.48),rng,PLAIN,.003,.3)
    bar((hx+.030,hy+.052,zb+.42),(hx+.030,hy+.052,zb+.98),.020,.016,(1,0,0),(.13,.13,.135),rng,PLAIN,.005,.2)
    for z in (zb+.46,zb+.94):slab((hx+.030,hy+.041,z),(.018,.014,.03),(.13,.13,.135),PLAIN,0,.003)
    g=hy+.020;printed(flat([(hx+.215,g+.001,zt-.10),(hx+.10,g+.001,zt-.10),(hx+.10,g+.001,zt-.215),(hx+.215,g+.001,zt-.215)]),tile('cold'),(.95,.96,.97),back=(.70,.71,.70))
    for k,(u,v) in enumerate(((.55,.62),(.57,.60),(.30,.35))):
        q=[(hx+W_*u+.028*k,g,zt-(zt-zb)*v),(hx+W_*u+.028*k-.075,g,zt-(zt-zb)*v+.004*k)];quad([(*q[0][:2],q[0][2]),(*q[1][:2],q[1][2]),(q[1][0],g,q[1][2]-.016),(q[0][0]-.01,g,q[0][2]-.019)],(.74,.71,.62))
    # Its hinges are on the side of the back door, so that it opens away from whoever stands in the corner there.
    mesh.spin(first,(turn_,hy,0),(0,0,1),-.19)
    # Its flex, drawn out of the wall and wound round nothing: it lies where it fell.
    q=cord([(1.31,-3.245,.42),(1.375,-3.24,.30),(1.40,-3.15,.212),(1.45,-3.02,.2045),(1.40,-2.92,.2045),(1.455,-2.84,.2045),(1.52,-2.93,.2045),(1.50,-3.05,.206)],.0038,(.82,.81,.77),56);plug(q[-1],(-.25,-1,.02))
    # On top: a flattened carton and a tin that nobody can reach.
    slab((cx-.04,-3.03,z1+.014),(.58,.40,.026),(.60,.47,.33),PLAIN,0,.002);bar((cx-.33,-2.829,z1+.014),(cx+.25,-2.829,z1+.014),.018,.002,(0,0,1),(.42,.32,.21),rng,PLAIN,.0005,.2)
def cupboards(rng):
    """The counter along the lake wall: a carcass with four painted doors and a worktop that has seen thirty summers."""
    x0,x1,y0,y1,top=-2.03,-1.38,-2.70,-.50,.98;U=rng.uniform;blue=(.43,.53,.545);t=.036
    # The worktop: three wide planks glued up, oiled, dark round where cups and pans have stood, with a rounded nose.
    def stained(x,y):
        k=.30*np.clip(fbm(x*5,y*5,0,91),0,1)
        for a,b,r in ((-1.70,-2.42,.115),(-1.62,-2.05,.041),(-1.74,-1.18,.043),(-1.53,-1.33,.040),(-1.60,-2.13,.042)):k=k+.34*np.exp(-((np.hypot(x-a,y-b)-r)/.006)**2)
        return np.clip(k+.40*np.exp(-((x-x1)/.05)**2)*(.6+.8*noise(y*9,x*3,0,5)),0,.75)
    n=5;w=(x1-x0)/n
    for i in range(n):
        ys=np.linspace(y0,y1,45);xs=np.linspace(x0+i*w+.0004,x0+(i+1)*w-.0004,4)
        if i==n-1:xs=np.append(xs[:-1],[x1-.010])
        A,B=np.meshgrid(xs,ys);k=stained(A,B)[...,None];c=np.array((1.24,1.08,.84))*U(.90,1.08)*(1-k)+np.array((.62,.50,.38))*k;row=rng.randrange(5);st=U(0,1);pts=np.stack([A,B,np.full(A.shape,top)],-1);grid(pts,np.broadcast_to([0,0,1.],pts.shape).copy(),c,uv(BOARD,1-np.abs((st+.41*(B-y0))%2-1)),(row+.10+.78*(A-x0-i*w)/w)*.0922)
    ys=np.linspace(y0,y1,30);nose=[(x1-.010,top),(x1-.0045,top-.0018),(x1-.0012,top-.0060),(x1,top-.012),(x1,top-t+.006),(x1-.004,top-t),(x1-.05,top-t)];first=len(vtx);pts=np.array([[(x,y,z) for y in ys] for x,z in nose]);mesh.sheet(pts,(1.22,1.05,.80),BOARD)
    for i in range(first,len(vtx)):j,k=divmod(i-first,30);v=vtx[i];q=.8+.45*float(noise(ys[k]*4,j*.2,0,14));vtx[i]=(*v[:3],uv(BOARD,1-abs((.3+.41*(ys[k]-y0))%2-1)),*v[4:7],(1.15+.6*j/6)*.0922,*shade(v[8:11],q),v[11])
    for y,s in ((y0,-1),(y1,1)):base=len(vtx);[push(q,(0,s,0),(1.0,.86,.66),uv(BOARD,.4+.1*(q[0]-x0)),(2.2+.5*(q[2]-top+t)/t)*.0922) for q in ((x0,y,top-t),(x1-.004,y,top-t),(x1,y,top-.012),(x1-.010,y,top),(x0,y,top))];tri.extend([base,base+j,base+j+1] for j in range(1,4))
    # A splashback of the same board as the walls, then the carcass.
    bar((X0+.007,y0,top+.018),(X0+.007,y1,top+.018),.036,.014,(0,0,1),paint(rng,(.80,.775,.69),.2),rng)
    face=x1-.045;z0,z1=FLOOR+.095,top-t
    for y in (y0+.012,y1-.012):slab(((x0+face)/2,y,(FLOOR+z1)/2),(face-x0,.020,z1-FLOOR),lambda q:mix(shade(blue,.98),BARE,.5*math.exp(-(q[2]-FLOOR)/.06)),TIMBER,U(0,9),.003)
    slab((face-.055,(y0+y1)/2,FLOOR+.047),(.016,y1-y0-.03,.094),(.21,.215,.21),PLAIN);slab(((x0+face)/2-.01,(y0+y1)/2,z0+.009),(face-x0-.03,y1-y0-.05,.016),(.52,.47,.39),PLAIN);slab((x0+.02,(y0+y1)/2,(z0+z1)/2),(.01,y1-y0-.05,z1-z0-.01),(.42,.39,.33),PLAIN)
    for i in range(5):y=y0+.022+(y1-y0-.044)*i/4;bar((face-.010,y,z0),(face-.010,y,z1),.044 if 0<i<4 else .034,.020,(0,1,0),paint(rng,blue,.22),rng,TIMBER,.003,.14)
    for z in (z0+.016,z1-.018):bar((face-.010,y0+.02,z),(face-.010,y1-.02,z),.036,.019,(0,0,1),paint(rng,blue,.18),rng,TIMBER,.003,.2)
    for i in range(4):
        a,b=[y0+.022+(y1-y0-.044)*q/4 for q in (i,i+1)];a,b=a+.012,b-.012;s=1 if i%2==0 else -1;hinge,free=(a,b) if s>0 else (b,a);first=len(vtx);lo,hi=z0+.024,z1-.028;f=face+.012;hand=((.62,.10,.62),)
        for y in (a+.030,b-.030):bar((f,y,lo),(f,y,hi),.060,.020,(0,1,0),paint(rng,blue,.26,lows=hand if y==(free-s*.030) else ()),rng,TIMBER,.004,.08)
        for z in (lo+.030,hi-.030):bar((f,a+.060,z),(f,b-.060,z),.060,.0195,(0,0,1),paint(rng,blue,.24),rng,TIMBER,.004,.12)
        slab((f-.003,(a+b)/2,(lo+hi)/2),(.008,b-a-.112,hi-lo-.112),lambda q:shade(blue,1.04+.10*float(fbm(q[1]*4,q[2]*4,i,15))),PLAIN,0,.002);turned((f+.010,free-s*.030,lo+(hi-lo)*.62),(1,0,0),((0,.007),(.010,.007),(.016,.014),(.024,.0155),(.029,.011),(.030,0)),(.74,.70,.60),PLAIN,16)
        for z in (lo+.07,hi-.07):rod((f+.011,hinge,z-.022),(f+.011,hinge,z+.022),.0045,(.56,.53,.45),METAL,8)
        # The third one does not close any more.
        if i==2:mesh.spin(first,(f,hinge,0),(0,0,1),-s*.21)
    # Behind the door that stands open: a pipe, and a shelf.
    slab(((x0+face)/2,(y0+y1)/2,(z0+z1)/2-.03),(face-x0-.06,y1-y0-.05,.016),(.56,.51,.42),PLAIN)
def traces(rng):
    """What thirty years leave on walls: nails, tape, the corner of a poster, a flypaper that was forgotten."""
    U=rng.uniform
    for p,n in (((2.0795,-1.27,1.85),(-1,0,0)),((2.0795,-1.03,1.85),(-1,0,0)),((-2.0795,-.60,2.02),(1,0,0)),((-2.0795,-.92,2.02),(1,0,0)),((1.44,-3.2995,1.80),(0,1,0)),((1.85,-3.2995,1.80),(0,1,0)),((1.30,-3.2995,2.30),(0,1,0)),((-1.90,-.1205,2.05),(0,-1,0))):p,n=np.array(p),np.array(n,float);rod(p,p+n*.016+[0,0,.004],.0013,(.40,.38,.35),PLAIN,6);turned(p+n*.016+[0,0,.004],n,((0,.0030),(.001,.0026),(.001,0)),(.50,.48,.44),PLAIN,8)
    def tape(p,n,a,l=.055,w=.019,c=(.83,.74,.53)):
        p,n=np.asarray(p,float),np.asarray(n,float);s=np.cross([0,0,1.],n);e=s*cos(a)+np.array([0,0,1.])*sin(a);h=np.cross(n,e);pts=np.array([[p+n*(.0008+.0012*abs(q)**3)+e*q*l/2+h*v*w/2 for q in np.linspace(-1,1,5)] for v in (1,-1)]);mesh.sheet(pts,c,PLAIN,0,flip=np.cross(e,-h)@n<0)
    for y,z in ((-1.28,2.115),(-1.015,2.125),(-1.27,1.825)):tape((X1,y,z),(-1,0,0),U(.4,1.2))
    for x,z in ((1.445,1.80),(1.86,1.35)):tape((x,Y0,z),(0,1,0),U(-1,1))
    # A torn corner, still under its tape.
    p=np.array((X1-.0012,-1.02,2.11));q=np.array([[p+[-.001*i*j,0,0]+[0,-.045*j/3,-.05*i/3*(1-.75*j/3)] for j in range(4)] for i in range(4)]);mesh.sheet(q,(.86,.83,.74),PLAIN,0)
    # The flypaper: an amber spiral on a string.
    x,y=-1.30,-2.62;rod((x,y,TOP),(x,y,2.42),.0008,(.75,.70,.6),PLAIN,4);t=np.linspace(0,1,44);pts=np.array([[(x+e*.021*cos(q*13),y+e*.021*sin(q*13),2.42-.52*q) for e in (-1,1)] for q in t]);mesh.sheet(pts,(.66,.47,.20),PLAIN);rod((x,y,1.862),(x,y,1.905),.014,(.62,.20,.15),PLAIN,12)
    for _ in range(13):q=U(.05,.95);e=U(-.8,.8);ball((x+e*.021*cos(q*13)+.002,y+e*.021*sin(q*13),2.42-.52*q),(.0032,.0022,.0026),(.04,.04,.045),PLAIN,6,4)
    # A wasps' nest was never here, but spiders are: threads across two corners.
    for a,b,c_ in (((2.079,-.121,2.45),(2.079,-.30,2.59),(1.93,-.121,2.59)),((-2.079,-3.299,2.44),(-2.079,-3.10,2.59),(-1.90,-3.299,2.59))):
        a,b,c_=[np.array(q) for q in (a,b,c_)]
        for k in range(5):f=(k+1)/6;pipe([a+(b-a)*f,(a+b+c_)/3*.35+(a*(1-f)+(b+c_)/2*f)*.65-[0,0,.004],a+(c_-a)*f],.0005,(.62,.61,.58),PLAIN,3)
def fluff(rng):
    """What lies where the freezer stood: rolls of dust, crumbs of cone, a bottle top, a clothes peg, a pen."""
    U=rng.uniform;x0,x1,y0,y1=FREEZER
    def clump(x,y,r):
        # Hair and lint, wound round itself: a felt that hardly rises from the floor, and threads all over it.
        for _ in range(int(7+r*260)):
            q,s,k=U(0,2*pi),r*U(.35,1.15),U(1.6,3.6)*rng.choice((-1,1));e=np.linspace(0,1,6);w=s*(1-.45*e);h=r*.34*U(.2,1.)*np.sin(pi*(.12+.76*e));ox,oy=r*U(-.35,.35),r*U(-.25,.25);pipe(np.stack([x+ox+1.25*w*np.cos(q+k*e),y+oy+.8*w*np.sin(q+k*e),FLOOR+.0007+h],-1),U(.00022,.00042),shade(DUST,U(.95,1.55)),PLAIN,3)
        r*=.50;first=len(vtx);seed=rng.randrange(999);a=np.linspace(-pi/2,pi/2,5)[:,None];b=np.linspace(0,2*pi,9,endpoint=False)[None];n=np.stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)*np.ones_like(b)],-1);k=1+.9*fbm(n[...,0]*1.9+seed,n[...,1]*1.9,n[...,2]*1.9,seed);mesh.sheet(n*k[...,None]*np.array((r*U(.9,1.8),r*U(.7,1.1),r*.20))+[x,y,FLOOR+r*.10],shade(DUST,U(.95,1.25)),PLAIN,0,wrap=True);outward(first);mesh.spin(first,(x,y,0),(0,0,1),U(0,6))
    keep=((1.66,-1.02,.17),(1.55,-.50,.03),(1.62,-.42,.03),(1.90,-.80,.035),(1.86,-.55,.10))
    count=0
    while count<30:
        x=x1-.02-abs(rng.gauss(0,.13)) if rng.random()<.62 else U(x0+.02,x1);y=U(y0,y1)
        if x<x0 or any(math.hypot(x-a,y-b)<r for a,b,r in keep):continue
        clump(x,y,U(.005,.017) if rng.random()<.8 else U(.016,.026));count+=1
    for _ in range(26):x,y=U(x0+.03,x1-.03),U(y0+.03,y1-.03);r=U(.0015,.0045);ball((x,y,FLOOR+r*.6),(r,r*U(.6,1.),r*.7),shade((.70,.52,.32),U(.7,1.1)),PLAIN,6,4)
    turned((1.50,-.93,FLOOR),(0,0,1),((0,.0150),(.0015,.0162),(.0055,.0135),(.0060,.0125),(.0062,0)),(.50,.085,.065),PLAIN,21,[(.40,.36,.32),(.40,.36,.32),(.50,.085,.065),(.56,.10,.08),(.60,.12,.095)]);turned((1.72,-.265,FLOOR+.0002),(0,0,1),((0,.0125),(.0006,.0118),(.0006,.0158),(.0062,.0162)),(.50,.47,.40),METAL,21)
    first=len(vtx);[bar((1.965,-1.225,FLOOR+.006+e*.0085),(2.012,-1.165,FLOOR+.006+e*.0085),.010,.0055,(1,-1,0),(1.1,.95,.72),rng,BOARD,.001,.05) for e in (0,1)];turned((1.988,-1.195,FLOOR+.0145),(1,-1,0),((-.007,.0042),(.007,.0042)),STEEL,METAL,9)
    a,b=np.array((1.965,-.36,FLOOR+.005)),np.array((1.89,-.245,FLOOR+.005));d=unit(b-a);turned(a,d,((0,0),(0,.0042),(.085,.0045),(.088,.0048),(.128,.0044),(.136,0)),(.12,.26,.50),PLAIN,10);rod(a+d*.09+[0,0,.0052],a+d*.128+[0,0,.0052],.0011,STEEL,METAL,5)
def build(rng):
    floor(random.Random(101));walls(random.Random(102));openings(random.Random(103));curtain(random.Random(104));shelving(random.Random(105));electric(random.Random(106));fridge(random.Random(107));cupboards(random.Random(108));traces(random.Random(109));fluff(random.Random(110))
