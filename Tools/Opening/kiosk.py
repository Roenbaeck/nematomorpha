"""The kiosk, built the way such a hut is built: plinth, cladding, roof, hatch and shop."""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh
from mesh import *
from shore import ground, place
# In the kiosk's own axes: x to the south, y out through the hatch, z up from the yard.
W=2.17;DEPTH=3.42;PEAK=3.74;FALL=.47
RED=(.565,.150,.092);TRIM=(.90,.875,.79);IRON=(.09,.10,.10);ZINC=(.62,.65,.65);GREEN=(.10,.27,.21)
HOLE=(-1.27,1.27,1.02,2.36)
HINGE=(0,.118,2.372)
under=lambda x:PEAK-FALL*abs(x)
def cladding(o,t,n,length,top,rng,holes=(),z0=.20,pitch=.145):
    """Upright boards with a narrow batten over every joint."""
    o,t,n=[np.array([*q,0.]) for q in (o,t,n)]
    at=lambda u,w,z:o+t*u+n*w+[0,0,z]
    def strip(u0,u1,w,za,zb,zc,c,k,sides):
        """One board from za to a top that may slope from zb to zc."""
        cuts=[]
        for h0,h1,g0,g1 in holes:
            if u0>=h0-1e-4 and u1<=h1+1e-4:cuts.append((g0,g1))
        spans=[(za,None)]
        if cuts:spans=[(za,cuts[0][0]),(cuts[0][1],None)]
        for a,b in spans:
            lo,hi=(b if b is not None else zb),(b if b is not None else zc)
            if min(lo,hi)-a<.02:continue
            N=max(1,int(math.ceil((max(lo,hi)-a)/.34)))
            pts=np.array([[at(u0,w,a+(lo-a)*i/N),at(u1,w,a+(hi-a)*i/N)] for i in range(N+1)])
            grid(pts,np.broadcast_to(n,pts.shape).copy(),c,TIMBER,k)
            if sides:
                for u,s in ((u0,-1),(u1,1)):
                    end=lo if s<0 else hi
                    pts=np.array([[at(u,0,a+(end-a)*i/N),at(u,w,a+(end-a)*i/N)] for i in range(N+1)])
                    grid(pts,np.broadcast_to(t*s,pts.shape).copy(),c,TIMBER,k)
    count=round(length/pitch);p=length/count
    edges=sorted({0.,length,*[h for q in holes for h in q[:2]]})
    for i in range(count):
        a,b=i*p,(i+1)*p;c=shade(RED,rng.uniform(.80,1.12));k=rng.uniform(0,20)
        marks=[a]+[e for e in edges if a+1e-3<e<b-1e-3]+[b]
        for u0,u1 in zip(marks,marks[1:]):strip(u0,u1,.006+rng.uniform(0,.003),z0,top(u0),top(u1),c,k,False)
    for i in range(count+1):
        u=i*p;c=shade(RED,rng.uniform(.82,1.10));k=rng.uniform(0,20);a,b=max(0,u-.021),min(length,u+.021)
        marks=[a]+[e for e in edges if a+1e-3<e<b-1e-3]+[b]
        for u0,u1 in zip(marks,marks[1:]):strip(u0,u1,.027,z0-.012,top(u0),top(u1),c,k,True)
def plank(a,b,w,t,side,rng,c=TRIM,m=PLAIN):board(a,b,w,t,side,shade(c,rng.uniform(.95,1.03)),rng,m,max(1,int(np.linalg.norm(np.subtract(b,a))/.4)))
def body(rng):
    U=rng.uniform
    # Plinth of concrete blocks with a shadow gap above.
    for x0,y0,dx,dy,n in [(-W+.05,-.06,1,0,11),(-W+.05,-DEPTH+.06,1,0,11),(W-.06,-.05,0,-1,8),(-W+.06,-.05,0,-1,8)]:
        long=(2*W-.1) if dx else DEPTH-.1
        for i in range(n):
            q=(i+.5)*long/n
            box((x0+dx*q,y0+dy*q,.06),((long/n-.012) if dx else .15,(long/n-.012) if dy else .15,.24),shade((.50,.485,.45),U(.85,1.1)),GRANITE,U(0,20))
    box((0,-DEPTH/2,.14),(2*W-.16,DEPTH-.16,.06),(.10,.08,.07))
    x0,x1,z0,z1=HOLE
    cladding((W,0),(-1,0),(0,1),2*W,lambda u:under(W-u)-.01,rng,[(W-x1,W-x0,z0,z1)])
    cladding((-W,0),(0,-1),(-1,0),DEPTH,lambda u:under(W),rng,[(1.38,2.26,1.06,1.92)])
    cladding((W,-DEPTH),(0,1),(1,0),DEPTH,lambda u:under(W),rng,[(1.1,1.98,.2,2.12)])
    cladding((-W,-DEPTH),(1,0),(0,-1),2*W,lambda u:under(u-W)-.01,rng)
    # White corner boards, belt and base boards.
    for sx in (-1,1):
        for y,s in ((0,1),(-DEPTH,-1)):
            plank((sx*(W-.045),y+s*.036,.17),(sx*(W-.045),y+s*.036,under(W)-.02),.125,.024,(1,0,0),rng)
            plank((sx*(W+.036),y-s*.052,.17),(sx*(W+.036),y-s*.052,under(W)-.02),.125,.024,(0,1,0),rng)
    for s,y in ((1,.040),(-1,-DEPTH-.040)):
        plank((-W+.10,y,2.575),(W-.10,y,2.575),.13,.026,(0,0,1),rng)
        plank((-W+.10,y+s*.022,2.648),(W-.10,y+s*.022,2.648),.075,.018,(0,1,-.25),rng)
    for a,b in [((-W-.03,.034,.205),(W+.03,.034,.205)),((-W-.034,.03,.205),(-W-.034,-DEPTH-.03,.205)),((W+.034,.03,.205),(W+.034,-DEPTH-.03,.205))]:
        plank(a,b,.09,.022,(0,0,1),rng,shade(RED,.72),TIMBER)
def window(rng):
    """On the lake side, with a curtain and a flower box."""
    x=-W-.030;y0,y1,z0,z1=-2.26,-1.38,1.06,1.92
    picture([(x+.045,y1,z1),(x+.045,y0,z1),(x+.045,y0,z0),(x+.045,y1,z0)],(1536,736,512,480),(.95,.95,.95))
    for y in (y0,y1):
        plank((x-.012,y,z0-.02),(x-.012,y,z1+.05),.09,.034,(0,1,0),rng)
        plank((x+.014,y+(.045 if y==y0 else -.045),z0),(x+.014,y+(.045 if y==y0 else -.045),z1),.035,.05,(0,1,0),rng)
    plank((x-.014,y0-.07,z1+.05),(x-.014,y1+.07,z1+.05),.11,.040,(0,0,1),rng)
    plank((x-.034,y0-.09,z1+.112),(x-.034,y1+.09,z1+.112),.10,.018,(1,0,.25),rng)
    plank((x-.030,y0-.08,z0-.045),(x-.030,y1+.08,z0-.045),.12,.035,(1,0,0),rng)
    plank((x+.02,(y0+y1)/2,z0),(x+.02,(y0+y1)/2,z1),.034,.030,(0,1,0),rng)
    plank((x+.02,y0,z0+.54),(x+.02,y1,z0+.54),.028,.028,(0,0,1),rng)
    plank((x-.13,y0,z0-.13),(x-.13,y1,z0-.13),.16,.018,(0,0,1),rng,GREEN)
    plank((x-.075,y0,z0-.20),(x-.075,y1,z0-.20),.12,.018,(1,0,0),rng,GREEN)
    for k in range(46):
        y=rng.uniform(y0+.05,y1-.05);p=np.array([x-.075+rng.uniform(-.03,.03),y,z0-.07])
        q=p+[rng.uniform(-.11,.04),rng.uniform(-.06,.06),rng.uniform(.05,.21)]
        rod(p,q,.006,(.20,.36,.13),PLAIN,4,.003)
        ball(q,(.028,.028,.020),rng.choice([(.86,.16,.15),(.92,.33,.36),(.24,.42,.16),(.22,.38,.15)]),PLAIN,6,4)
    # The water temperature, by the corner where bathers pass.
    y=-.62;z=1.52
    box((-W-.044,y,z),(.026,.40,.40),TRIM)
    picture([(-W-.060,y+.17,z+.17),(-W-.060,y-.17,z+.17),(-W-.060,y-.17,z-.17),(-W-.060,y+.17,z-.17)],(1280,736,256,256))
def door(rng):
    y0,y1=-DEPTH+1.1,-DEPTH+1.98
    for k in range(6):
        a=y0+(y1-y0)*(k+.5)/6
        plank((W+.004,a,.22),(W+.004,a,2.10),(y1-y0)/6-.006,.03,(0,1,0),rng,GREEN,TIMBER)
    for y in (y0-.04,y1+.04):plank((W+.036,y,.17),(W+.036,y,2.2),.10,.03,(0,1,0),rng)
    plank((W+.038,y0-.11,2.17),(W+.038,y1+.11,2.17),.12,.034,(0,0,1),rng)
    box((W+.34,(y0+y1)/2,.075),(.62,1.05,.15),(.50,.485,.45),GRANITE,3)
    rod((W+.03,y1-.10,1.08),(W+.09,y1-.10,1.08),.012,ZINC,METAL,8);rod((W+.085,y1-.10,1.08),(W+.085,y1-.21,1.08),.010,ZINC,METAL,8)
def roof(rng):
    """Clay pantiles laid from the eaves up, each course lapping the one below."""
    U=rng.uniform;front,back=.50,-DEPTH-.32;reach=2.66;drop=FALL
    slope=math.hypot(1,drop);courses=9;cols=int(round((front-back)/.205));w=(front-back)/cols
    length=(reach*slope)/courses
    for s in (-1,1):
        d=np.array([s/slope,0,-drop/slope]);n=np.array([s*drop/slope,0,1/slope])
        for r in range(courses):
            for c in range(cols):
                tone=U(.80,1.12);clay=(.60*tone,.275*tone*U(.92,1.1),.175*tone*U(.9,1.12))
                if s<0:clay=tuple(np.array(clay)*(.84,.92,.92))
                lift=U(0,.006);skew=U(-.004,.004)
                rows=[]
                for e,h in ((0.,.012),(length+.045,.040)):
                    row=[]
                    for i in range(9):
                        q=i/8
                        # A broad pan and a narrow roll that covers the neighbour's edge.
                        wave=.030*sin(pi*min(1,max(0,(q-.62)/.38)))-.013*sin(pi*min(1,q/.62))
                        p=np.array([0,front-w*(c+q*1.05),PEAK+.055])+d*(r*length+e+skew*(q-.5))+n*(h+wave+lift)
                        row.append(p)
                    rows.append(row)
                base=len(vtx)
                mesh.sheet(np.array(rows),clay,TILE,U(0,20),flip=s<0)
                lip=[rows[1],[p-n*.020 for p in rows[1]]]
                pts=np.array(lip);grid(pts,np.broadcast_to(d,pts.shape).copy(),shade(clay,.8),TILE,U(0,20))
        # Battens and boards seen from below, rafter ends, gutter.
        a=np.array([0,0,PEAK]);b=a+d*reach*slope
        quad([(b[0],front-.03,b[2]+.02),(b[0],back+.03,b[2]+.02),(0,back+.03,PEAK+.02),(0,front-.03,PEAK+.02)],(.50,.46,.40),TIMBER)
        for k in range(8):
            y=.40-k*(DEPTH+.62)/7
            board((s*(W-.05),y,under(W)-.045),(s*(reach-.05),y,under(reach)-.045),.10,.045,(0,0,1),TRIM,rng,PLAIN)
        plank((s*(reach-.01),front-.05,under(reach)-.02),(s*(reach-.01),back+.05,under(reach)-.02),.15,.022,(0,0,1),rng)
        gx=s*(reach+.065);gz=under(reach)-.015
        arc=np.linspace(pi,2*pi,8);ys=np.linspace(front-.04,back+.04,9)
        pts=np.array([[(gx+.058*cos(q),y,gz+.058*sin(q)-.004*i) for q in arc] for i,y in enumerate(ys)])
        mesh.sheet(pts,(.66,.68,.67),METAL,0);mesh.sheet(pts+[0,0,.003],(.30,.31,.31),PLAIN,0,flip=True)
        for y in (front-.04,back+.04):rod((gx,y,gz-.022),(gx,y+.004,gz-.022),.046,(.60,.62,.61),METAL,12)
        for k in range(6):
            y=front-.25-k*.72;pipe([(gx+.062*cos(q),y,gz+.062*sin(q)) for q in np.linspace(pi*.98,2.02*pi,8)],.006,ZINC,METAL,5)
        y=back+.42
        pipe([(gx,y,gz-.05),(gx,y,gz-.13),(gx-s*.10,y,gz-.24),(s*(W+.13),y,gz-.40),(s*(W+.10),y,gz-.52),(s*(W+.10),y,.34),(s*(W+.13),y,.22),(s*(W+.24),y,.15)],.037,(.66,.68,.67),METAL,10)
        for z in (.8,1.9):rod((s*(W+.10),y-.05,z),(s*(W+.10),y+.05,z),.042,ZINC,METAL,10)
        # Bargeboards with a cover strip, front and back.
        for y,q in ((front,1),(back,-1)):
            e=np.array([0,y,PEAK+.03]);f=e+d*(reach+.03)*slope
            plank(e-n*.045,f-n*.045,.17,.026,(n[0],0,n[2]),rng)
            plank(e+n*.052+[0,-q*.03,0],f+n*.052+[0,-q*.03,0],.095,.020,(0,1,0),rng)
    for k in range(11):
        y=front-.02-k*(front-back)/11;t=(.57*U(.85,1.1),.265,.17)
        pts=np.array([[(r*cos(q),y-o,PEAK+.045+r*.92*sin(q)) for q in np.linspace(-.12,pi+.12,10)] for o,r in ((0.,.118),(.40,.104))])
        mesh.sheet(pts,t,TILE,U(0,20))
        ring=pts[0];inner=ring*[.82,1,1]+[0,0,-.012];cap=np.array([ring,inner]);grid(cap,np.broadcast_to([0,1.,0],cap.shape).copy(),shade(t,.75),TILE,0)
    # Vent from the cooker.
    x=-.95;y=-2.35;z=PEAK-.40
    rod((x,y,z-.1),(x,y,z+.52),.062,ZINC,METAL,14)
    rod((x,y,z-.02),(x,y,z+.05),.13,(.22,.23,.23),PLAIN,14,.066)
    rod((x,y,z+.56),(x,y,z+.63),.135,ZINC,METAL,14,.02)
    for k in range(3):rod((x+.055*cos(k*2.1),y+.055*sin(k*2.1),z+.5),(x+.055*cos(k*2.1),y+.055*sin(k*2.1),z+.58),.005,ZINC,METAL,4)
def front(rng):
    x0,x1,z0,z1=HOLE;U=rng.uniform
    # Jambs, lintel and a deep sill of worn pine.
    for x,s in ((x0,-1),(x1,1)):
        plank((x+s*.055,.046,z0-.05),(x+s*.055,.046,z1+.10),.12,.030,(1,0,0),rng)
        quad([(x,.05,z0),(x,-.12,z0),(x,-.12,z1),(x,.05,z1)][::s],TRIM)
    quad([(x0,-.12,z1),(x1,-.12,z1),(x1,.05,z1),(x0,.05,z1)][::-1],shade(TRIM,.9))
    for k in range(4):board((-1.52,.075+k*.108,1.0),(1.52,.075+k*.108,1.0),.102,.042,(0,1,0),shade((1.42,1.32,1.16),U(.93,1.07)),rng,seg=6)
    board((-1.52,.466,.988),(1.52,.466,.988),.075,.022,(0,0,1),TRIM,rng,PLAIN,6)
    for k in range(2):board((-1.27,-.06-k*.11,.995),(1.27,-.06-k*.11,.995),.105,.04,(0,1,0),(1.3,1.2,1.05),rng,seg=4)
    for x in (-1.3,-.45,.45,1.3):
        plank((x,.052,.58),(x,.052,.97),.055,.045,(1,0,0),rng);plank((x,.06,.945),(x,.42,.945),.05,.055,(1,0,0),rng);plank((x,.07,.62),(x,.36,.92),.045,.04,(1,0,0),rng)
    # The board with the name, two enamel lamps and the painted cone.
    w,h,z=1.94,.303,2.865
    box((0,.062,z),(w+.05,.045,h+.05),GREEN)
    picture([(w/2,.092,z+h/2),(-w/2,.092,z+h/2),(-w/2,.092,z-h/2),(w/2,.092,z-h/2)],(0,0,1024,160),split=(6,1))
    # Short arms, so that their shadows stay off the lettering.
    for x in (-.70,.70):
        pipe([(x,.02,3.27),(x,.06,3.33),(x,.12,3.35),(x,.17,3.33),(x,.19,3.28)],.010,IRON,PLAIN,7)
        rod((x,.19,3.285),(x,.197,3.225),.024,GREEN,PLAIN,14,.092);rod((x,.1965,3.228),(x,.197,3.22),.078,(.95,.90,.74),PLAIN,14)
    unit=.60/576;origin=np.array([160*unit,0,3.655])
    def edge(a):
        # The outline follows the scoops and wafer painted in signs.swift.
        d=np.array([cos(a),sin(a)]);o=np.array([160,215.]);far=0
        for cx,cy,r in ((160,100,92),(98,196,94),(222,196,94)):
            q=o-(cx,cy);b=q@d;k=b*b-q@q+r*r
            if k>0:far=max(far,-b+math.sqrt(k))
        for t in np.linspace(0,380,191):
            p=o+d*t
            if 246<=p[1]<=575 and abs(p[0]-160)<=114*(575-p[1])/329:far=max(far,t)
        return o+d*far
    ring=[edge(a) for a in np.linspace(0,2*pi,72,endpoint=False)]
    where=lambda p,y:(origin[0]-p[0]*unit,y,origin[2]-p[1]*unit)
    base=len(vtx);atlas=lambda p:(uv(SIGN,p[0]/2048),(1216+p[1])/2048)
    m,k=atlas((160,215));push(where((160,215),.128),(0,1,0),(1,1,1),m,k)
    for p in ring:m,k=atlas(p);push(where(p,.128),(0,1,0),(1,1,1),m,k)
    for i in range(72):tri.append([base,base+1+i,base+1+(i+1)%72])
    pts=np.array([[where(p,y) for p in ring] for y in (.098,.128)]);mesh.sheet(pts,(.60,.42,.24),PLAIN,0,wrap=True,flip=True)
    # Prices on both sides of the hatch.
    for x,rect in ((1.72,(1024,0,512,736)),(-1.72,(1536,0,512,736))):
        w,h,z=.46,.66,1.72
        box((x,.045,z),(w+.05,.03,h+.05),TRIM if x>0 else (.36,.24,.15))
        picture([(x+w/2,.064,z+h/2),(x-w/2,.064,z+h/2),(x-w/2,.064,z-h/2),(x+w/2,.064,z-h/2)],rect)
    # Things on the counter.
    for x,c in ((-.98,(.78,.10,.07)),(-.89,(.93,.68,.07)),(-.80,(.42,.22,.12))):
        rod((x,.36,1.022),(x,.36,1.16),.032,c,PLAIN,12);rod((x,.36,1.16),(x,.36,1.215),.027,c,PLAIN,12,.006)
    box((-.62,.35,1.075),(.15,.12,.11),(.70,.72,.71),METAL);box((-.62,.35,1.134),(.12,.09,.02),(.95,.93,.88))
    rod((1.18,.30,1.022),(1.18,.30,1.13),.052,(.62,.30,.19),TILE,14,.072)
    for k in range(34):
        a=U(0,2*pi);r=U(.02,.13);p=np.array([1.18,.30,1.12]);q=p+[r*cos(a),r*sin(a),U(.06,.24)]
        rod(p+(q-p)*.2,q,.005,(.22,.36,.14),PLAIN,4,.003)
        ball(q,(.034,.034,.018),rng.choice([(.24,.40,.16),(.20,.35,.13),(.24,.40,.16),(.88,.18,.16)]),PLAIN,6,4)
def flap(rng):
    """The hatch: ten boards on two ledges, a painted sun, strap hinges and catches."""
    x0,x1,z0,z1=HOLE;U=rng.uniform
    x0-=.035;x1+=.035;z0+=.012;z1-=.004;y=.118;n=10;w=(x1-x0)/n
    moving(True)
    for k in range(n):
        a=x1-k*w-.002;b=a-w+.004;front=y+.022+U(-.0015,.0015)
        picture([(a,front,z1),(b,front,z1),(b,front,z0),(a,front,z0)],(k*102.4+1,160,100.4,544),split=(1,5))
        board(((a+b)/2,y-.001,z0),((a+b)/2,y-.001,z1),w-.005,.040,(1,0,0),shade((1.04,.76,.20),U(.94,1.05)),rng,TIMBER,5)
    gold=(.90,.56,.07)
    for z in (z0+.03,z1-.03):plank((x0,y+.032,z),(x1,y+.032,z),.062,.020,(0,0,1),rng,gold)
    for x in (x0+.03,x1-.03):plank((x,y+.032,z0),(x,y+.032,z1),.062,.020,(1,0,0),rng,gold)
    for z in (1.22,2.14):plank((x0+.05,y-.034,z),(x1-.05,y-.034,z),.12,.028,(0,0,1),rng,(1.0,.74,.20),TIMBER)
    for s in (-1,1):plank((s*.12,y-.034,2.09),(s*1.1,y-.034,1.27),.10,.026,(0,0,1),rng,(.97,.71,.18),TIMBER)
    for x in (-.86,.86):
        plank((x,y+.046,z1+.005),(x,y+.046,z1-.40),.045,.006,(1,0,0),rng,IRON);rod((x,y+.048,z1-.40),(x,y+.050,z1-.40),.030,IRON,PLAIN,10)
    for x in (-.48,.48):
        box((x,y+.058,z0+.075),(.17,.034,.040),(.40,.42,.42),METAL);rod((x-.05,y+.075,z0+.075),(x+.05,y+.075,z0+.075),.012,ZINC,METAL,8)
    pipe([(-.10,y+.04,z0+.24),(-.10,y+.085,z0+.24),(.10,y+.085,z0+.24),(.10,y+.04,z0+.24)],.011,IRON,PLAIN,7)
    moving(False)
    for x in (-.86,.86):
        rod((x-.04,HINGE[1]+.02,HINGE[2]),(x+.04,HINGE[1]+.02,HINGE[2]),.016,IRON,PLAIN,8);plank((x,.062,2.40),(x,.062,2.52),.05,.008,(1,0,0),rng,IRON)
    for x in (-.48,.48):box((x,.13,1.028),(.12,.05,.016),ZINC,METAL)
    # Two catches drop over the raised hatch, one just after the other.
    for x in (-.86,.86):
        plank((x+.05,.050,2.575),(x+.05,.400,2.480),.045,.008,(1,0,0),rng,IRON)
        box((x+.05,.418,2.452),(.050,.040,.062),ZINC,METAL);rod((x+.02,.405,2.482),(x+.08,.405,2.482),.010,IRON,PLAIN,8)
    # Stays: one end on the frame, the other on the hatch, so they lengthen as it rises.
    for x in (-1.235,1.235):
        base=len(vtx);rod((x,.035,1.36),(x,.085,1.86),.011,(.30,.31,.31),METAL,8,caps=False)
        for i in range(base+1,len(vtx),2):vtx[i]=(*vtx[i][:11],1.)
def shop(rng):
    """What the open hatch shows, see light()."""
    U=rng.uniform;wall=(.80,.74,.60);G=GLOW
    # Tongue and groove inside, floor and ceiling.
    for i in range(30):
        x=-2.08+i*.1387
        quad([(x+.134,-3.30,.2),(x,-3.30,.2),(x,-3.30,2.62),(x+.134,-3.30,2.62)],shade(wall,U(.93,1.03)),G)
    for s in (-1,1):
        for i in range(12):
            for j in range(6):
                y=-3.3+i*.265;z=.2+j*.41;q=[(s*2.10,y,z),(s*2.10,y+.26,z),(s*2.10,y+.26,z+.41),(s*2.10,y,z+.41)]
                quad(q if s<0 else q[::-1],shade(wall,U(.95,1.02)),G)
    for i in range(10):
        for j in range(8):
            x=-2.1+i*.42;y=-3.3+j*.41
            quad([(x,y,2.60),(x,y+.41,2.60),(x+.42,y+.41,2.60),(x+.42,y,2.60)],(.86,.82,.72),G);quad([(x,y,.2),(x+.42,y,.2),(x+.42,y+.41,.2),(x,y+.41,.2)],(.36,.27,.20),G)
    # The inside of the front wall, seen edge on through the opening.
    def crate(p,d,c):
        """A box standing with its label towards the hatch."""
        box(p,d,c,G)
    # From the beach one looks in towards the south wall and the far corner, so the goods stand there.
    def shelf(p,d,along,out_,z):
        """One shelf of goods. `along` runs from left to right for whoever reads the labels."""
        p,along,out_=[np.array([*q,0.]) for q in (p,along,out_)]
        q=p+along*d/2;box((*(q-out_*.13)[:2],z-.014),tuple(np.abs(along*d+out_*.28)+[0,0,.028]),(.56,.40,.25),G)
        u=.05
        while u<d-.10:
            w=rng.choice([.10,.13,.17,.21]);h=min(.29,rng.choice([.16,.20,.24,.28]));kind=rng.randrange(28)
            for i in range(rng.choice([1,2,2,3])):
                if u+w>d-.03:break
                a=p+along*u-out_*U(.0,.03)+[0,0,z];e=along*w*.95;t=np.array([0,0,h]);back=-out_*.12
                rect=(640+kind%7*128+1,1216+kind//7*144+1,126,142)
                picture([a+t,a+e+t,a+e,a],rect,m=INSIDE)
                c=(.45,.40,.34)
                quad([a+back,a,a+t,a+back+t],c,G);quad([a+e,a+e+back,a+e+back+t,a+e+t],c,G);quad([a+t,a+e+t,a+e+t+back,a+t+back],c,G)
                u+=w*1.02
            u+=U(.01,.05)
    for z in (1.06,1.40,1.74,2.08):
        shelf((1.80,-.35),2.35,(0,-1),(-1,0),z);shelf((.52,-2.98),2.3,(-1,0),(0,1),z)
    for y in (-.33,-1.52,-2.72):crate((1.94,y,1.62),(.28,.03,1.98),(.56,.40,.25))
    for x in (.54,-.62,-1.80):crate((x,-3.12,1.62),(.03,.28,1.98),(.56,.40,.25))
    # Tall fridge, freezer with sliding lids, coffee machine and paper cups.
    crate((.98,-3.0,1.10),(.74,.52,1.86),(.86,.87,.85))
    picture([(1.29,-2.735,1.96),(.67,-2.735,1.96),(.67,-2.735,.36),(1.29,-2.735,.36)],(320,1216,320,576),(1.25,1.3,1.35),m=INSIDE)
    crate((1.74,-1.55,.60),(.60,1.75,.72),(.90,.91,.90));crate((1.74,-1.55,.975),(.62,1.79,.03),(.70,.76,.80))
    crate((-1.72,-1.6,.56),(.62,2.2,.80),(.58,.43,.28));crate((-1.72,-1.6,.985),(.68,2.26,.04),(.72,.60,.44))
    crate((-1.74,-2.0,1.24),(.36,.40,.46),(.62,.64,.64));crate((-1.56,-2.0,1.08),(.06,.30,.10),(.10,.10,.10));crate((-1.56,-2.0,1.36),(.02,.30,.16),(.14,.14,.15))
    for j in range(4):rod((-1.76,-1.45+j*.10,1.005),(-1.76,-1.45+j*.10,1.12+.10*(j%3)),.038,(.93,.90,.82),G,10,.044)
    # Jars of sweets along the inside of the counter.
    for i in range(7):
        x=1.10-i*.155;c=rng.choice([(.80,.16,.14),(.92,.62,.14),(.24,.50,.26),(.88,.44,.55),(.18,.16,.18),(.93,.88,.76)])
        rod((x,-.20,1.018),(x,-.20,1.018+U(.11,.16)),.058,c,G,12)
        rod((x,-.20,1.20),(x,-.20,1.225),.046,(.75,.60,.36),G,12)
        for a in range(12):
            q=a*pi/6;rod((x+.060*cos(q),-.20+.060*sin(q),1.018),(x+.060*cos(q),-.20+.060*sin(q),1.20),.0022,(.95,.95,.92),G,3)
    # Pendant lamps.
    for x,y,z in LAMPS:
        rod((x,y,2.6),(x,y,z+.10),.006,(.1,.1,.1),G,5);rod((x,y,z+.12),(x,y,z),.03,(.10,.27,.21),G,16,.15)
        rod((x,y,z+.012),(x,y,z),.10,(.90,.88,.80),G,14)
        ball((x,y,z-.01),(.042,.042,.05),(.92,.90,.82),G,10,6)
LAMPS=[(-.62,-1.15,2.18),(.78,-1.45,2.18)]
# Maj is closing. Her lamps are off, and only the fridge still shines at the back.
FRIDGE=(.98,-2.36,1.30)
def light(first,last,tree):
    """Bakes the fridge and the daylight from the hatch into everything inside."""
    fan=rays(14);seen={}
    place(0,0)
    lamp=V(FRIDGE);mouth=V((0,0,1.7));out_=mesh.R@np.array([0,1.,0])
    cold=np.array([.80,.93,1.]);day=np.array([.62,.72,.86])
    for i in range(first,last):
        v=vtx[i];m=int(v[3]+.5)
        if m not in (INSIDE,GLOW) or v[8]>1.3:continue
        key=tuple(round(q,2) for q in v[:3])+tuple(round(q,1) for q in v[4:7])
        e=seen.get(key)
        if e is None:
            p=np.array(v[:3]);n=np.array(v[4:7]);o=Vector(p+n*.012);e=np.array([.020,.022,.026])
            d=lamp-p;r=np.linalg.norm(d);d/=r;f=max(0,.12+.88*(n@d))
            if f>0 and tree.ray_cast(o,Vector(d),max(.01,r-.05))[0] is not None:f*=.10
            e=e+cold*f*.20/(r*r+.16)
            free=sum(tree.ray_cast(o,Vector(d),.5)[0] is None for d in fan@frame(n).T)/14
            e=e*(.35+.65*free)
            d=mouth-p;r=np.linalg.norm(d);d/=max(.05,r)
            e=e+day*max(0,n@d)*max(0,.2+.8*(d@out_))*.50/(r*r*.8+.8)*(.4+.6*free)
            seen[key]=e
        c=np.array(v[8:11])*np.sqrt(e)
        vtx[i]=(*v[:8],*c.tolist(),v[11])
def surroundings(rng):
    """Paving under the hatch, crates, bin, a sandwich board and the low wall towards the beach."""
    U=rng.uniform
    for i in range(9):
        for j in range(5):
            if (i,j) in ((0,4),(8,4),(8,3)):continue
            place((i-4)*.502+U(-.006,.006),.33+j*.502+U(-.006,.006),U(-.004,.006),U(-.012,.012))
            box((0,0,-.012),(.490,.490,.055),shade((.565,.550,.51),U(.84,1.10)),GRANITE,U(0,20))
    for x,y,z,a in ((-1.90,.34,.020,.08),(-1.91,.33,.292,-.05),(-1.88,.35,.564,.12)):
        place(x,y,z,a);w,d,h=.40,.30,.27
        rect=(1536,1728,256,160);red=z<.1 or z>.5;tint=(.78,.74,.72) if red else (.33,1.15,1.05)
        picture([(w/2,d/2,h),(-w/2,d/2,h),(-w/2,d/2,0),(w/2,d/2,0)],rect,tint)
        # Stacking rims stand proud of the sides.
        for q in (.012,h-.012):
            for s in (-1,1):
                for p,e in (((0,s*(d/2+.004),q),(w+.016,.010,.022)),((s*(w/2+.004),0,q),(.010,d+.006,.022))):box(p,e,(.60,.145,.105) if red else (.25,.29,.17))
        picture([(-w/2,d/2,h),(-w/2,-d/2,h),(-w/2,-d/2,0),(-w/2,d/2,0)],rect,tint);picture([(w/2,-d/2,h),(w/2,d/2,h),(w/2,d/2,0),(w/2,-d/2,0)],rect,tint)
        box((0,0,h*.80),(w-.02,d-.02,.01),(.20,.10,.09))
        if z>.5:
            for k in range(12):
                p=(-.14+.093*(k%4),-.09+.09*(k//4),h*.62);rod(p,(p[0],p[1],h+.03),.028,(.20,.30,.16),PLAIN,8);rod((p[0],p[1],h+.03),(p[0],p[1],h+.075),.013,(.72,.66,.40),METAL,7)
    # A sandwich board. It stands where people come up from the beach, clear of the way to the hatch.
    transform(-5.5,-2.1,float(ground(-5.5,-2.1))+.004,-1.0)
    for s in (-1,1):
        w,h=.62,.98
        at=lambda x,z,o=0.:(x,s*(.20-.18*z/h)+s*o,z)
        for x in (-w/2,w/2):plank(at(x,0),at(x,h+.03),.05,.026,(1,0,0),rng,(.42,.28,.17),TIMBER)
        for z in (.16,h):plank(at(-w/2,z),at(w/2,z),.05,.026,(0,0,1),rng,(.42,.28,.17),TIMBER)
        q=[at(s*w/2-.02*s,h-.02,.004),at(-s*w/2+.02*s,h-.02,.004),at(-s*w/2+.02*s,.18,.004),at(s*w/2-.02*s,.18,.004)]
        picture(q,(1024,0,512,736) if s>0 else (1536,0,512,736))
    # Litter bin with a lid, on a post.
    place(2.72,.62,.0,.1);bin(rng)
    # Dry stone wall that holds the yard up towards the beach. Elin sits here later.
    begin,end=-4.9,2.05
    # The lower course is a footing and stands a little proud.
    for z,h,w in ((-.29,.42,.235),(.115,.36,.215)):
        y=begin+U(0,.12)
        while y<end-.12:
            long=U(.24,.66);long=long if y+long<end-.16 else end-y
            place(-3.44+U(-.02,.02),y+long/2,0,pi/2+U(-.04,.04))
            rock((0,0,z+U(-.012,.012)),(long*.53,w,h*.545),rng,shade((.46,.445,.42),U(.70,1.18)),22,11,U(-.03,.03),.15,5,rng.choice([5,7,9]))
            y+=long
    y=begin-.04
    while y<end:
        long=U(.60,1.05);long=long if y+long<end-.3 else end+.05-y
        place(-3.44+U(-.015,.015),y+long/2,0,pi/2+U(-.018,.018))
        slab(rng,long-.018,.52+U(-.02,.03),.105,.335+U(-.006,.006))
        y+=long
def slab(rng,l,w,h,z):
    """A split granite slab: flat on top, rough along the edges."""
    c=shade((.52,.505,.475),rng.uniform(.84,1.10));seed=rng.randrange(999);k=rng.uniform(0,20)
    n=[14,5];x=np.linspace(-l/2,l/2,n[0]*2+1);q=np.linspace(-w/2,w/2,9)
    X,Y=np.meshgrid(x,q);top=h+.010*fbm(X*4,Y*4,0,seed)
    ex=l/2-np.abs(X);ey=w/2-np.abs(Y);round_=np.exp(-np.minimum(ex,ey)/.012)*.014
    mesh.sheet(np.stack([X,Y,z+top-round_],-1),c,GRANITE,k)
    ring=[(a,-w/2) for a in x]+[(l/2,b) for b in q[1:]]+[(a,w/2) for a in x[::-1][1:]]+[(-l/2,b) for b in q[::-1][1:-1]]
    ring=np.array(ring);rows=[]
    for t in (1.,.80,.5,.2,0.):
        o=.016*fbm(ring[:,0]*7,ring[:,1]*7,t*3,seed+5)+(.008 if 0<t<1 else 0)
        d=ring/np.maximum(1e-6,np.linalg.norm(ring/[l/2,w/2],axis=1,keepdims=True))
        rows.append(np.concatenate([ring+np.sign(ring)*(np.abs(ring)>=[l/2-1e-6,w/2-1e-6])*o[:,None],np.full((len(ring),1),z+t*(h-.012))],1))
    mesh.sheet(np.array(rows),c,GRANITE,k,wrap=True,flip=True)
def bin(rng):
    for k in range(16):
        a=k*pi/8;p=(.20*cos(a),.20*sin(a));t=(-sin(a),cos(a),0)
        plank((*p,.18),(*p,.80),.068,.016,t,rng,(.20,.30,.24),TIMBER)
    for z in (.24,.74):pipe([(.212*cos(q),.212*sin(q),z) for q in np.linspace(0,2*pi,25)],.008,ZINC,METAL,5)
    rod((0,0,.2),(0,0,.78),.185,(.05,.05,.05),PLAIN,16)
    rod((0,0,-.05),(0,0,.2),.03,IRON,PLAIN,8);rod((0,0,.92),(0,0,.97),.235,(.16,.24,.20),PLAIN,20,.05);rod((0,0,.90),(0,0,.922),.238,(.16,.24,.20),PLAIN,20)
    for k in range(3):a=k*2.1;rod((.19*cos(a),.19*sin(a),.78),(.19*cos(a),.19*sin(a),.91),.008,IRON,PLAIN,5)
def build(rng):
    place(0,0)
    body(rng);window(rng);door(rng);roof(rng);front(rng);shop(rng);flap(rng)
    first=len(vtx)
    surroundings(rng)
    place(0,0)
    return first
