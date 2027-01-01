"""What is new outside the kiosk: the ramp and the step under it, the barrier on the pier, the council's notice and van, the
two cars on the road, and Saturday's flowers, which have wilted at the foot of the sign."""
import json, math, random
from math import sin, cos, pi
from pathlib import Path
import numpy as np
import mesh, ambulance, vans, cars, shore
from mesh import *
from shore import place, ground, yard
from ambulance import panel, framed, seam, skin, pod
from vans import pane, handle, mirror, bumper, lamp, wipers, spokes, BADGE, DOOR, SLIDE, SIDE, BACK, SCREENS, PLATES, GREY, SILVER
from joinery import *
cars.ground=ambulance.ground=ground
VAN=(6.40,-6.05,-.85);CARS=((-.75,-13.6),(1.45,-18.0));SIGN_=(-1.75,-2.30,pi+.10);PIER_=(0.,.35,.440);KNOT=(-1.75,-2.36,1.86)     # where the flowers hang from, as in Kiosk.swift
RAMP=(2.25,3.35,(-2.30,-1.46))
def soil(root,areas):
    """The ground of Pier.bin round the new things, to be laid under them once more with their shade on it. Returns its triangles, which world.py
    takes out again at the end."""
    stage=root/'Sources/Kitchen/Stage/Pier';layout=json.loads((stage/'Pier.json').read_text());n=layout['vertices'];V_=np.fromfile(stage/'Pier.bin','<f4',count=12*n).reshape(-1,12);I=np.fromfile(stage/'Pier.bin','<u4',offset=48*n).reshape(-1,3)
    t=np.concatenate([np.arange(b['first']//3,(b['first']+b['count'])//3) for b in layout['parts'][0]['blocks'] if b['role']==1 and not any(b.get(k) for k in ('prop','later','earlier','extra'))]);t=t[np.floor(V_[I[t,0],3]+.5)==GROUND];mid=V_[I[t]][:,:,:2].mean(1);t=t[np.any([(np.abs(mid-np.array(a[:2]))<a[2]).all(1) for a in areas],0)]
    used,back=np.unique(I[t],return_inverse=True);first,start=len(vtx),len(tri);vtx.extend(map(tuple,V_[used].astype(float).tolist()));tri.extend((back.reshape(-1,3)+first).tolist());return start,len(tri)
def under(soil_,first,reach,deep,parts,count,lift=.009):ambulance.footing(soil_,first,reach,deep,parts,count,lift)
def surface(x,y):a=place(0,0);p=V((x,y,0));return float(ground(p[0],p[1]))-shore.YARD
# --- At the back door ----------------------------------------------------------------------------------------
def ramp_height(x):
    """The upper side of the ramp in the kiosk's axes, from the threshold to the ground. places.py rolls the freezer down the same line."""
    x0,x1,_=RAMP;return .2025+(x-x0)/(x1-x0)*(surface(x1,-1.88)+.0305-.2025)
def ramp(rng):
    """Two scaffold boards from the threshold to the grass, a cleat under each end, a strip of roofing felt nailed to them for grip."""
    place(0,0);U=rng.uniform;x0,x1,(ya,yb)=RAMP;w=(yb-ya-.05)/2;z=ramp_height;t=.034
    for i,y in enumerate((ya+w/2,yb-w/2)):
        skew=U(-.008,.008);a=np.array((x0,y-skew,z(x0)-t/2));b=np.array((x1+.02*i,y+skew,z(x1)-t/2+.002*i));n=unit(np.cross(b-a,[0,1.,0]));n=n if n[2]>0 else -n
        for k in range(2):s=np.array([0,1.,0]);q=(k-.5)*w/2;bar(a+s*q,b+s*q,w/2-.0012,t,(0,1,0),lambda f,k=k:shade((1.06,.97,.86),.80+.22*float(noise(f*7,k*3+i*9,0,2))),rng,BOARD,.0035,.14)
        for f in (.06,.94):p=a+(b-a)*f;bar(p-[0,w/2-.02,0]-n*(t/2+.012),p+[0,w/2-.02,0]-n*(t/2+.012),.07,.022,(1,0,0),shade(OLD,.62),rng,BOARD,.003,.2) if f<.5 else None
        for f in (.055,.075,.93,.95):
            for e in (-.12,-.03,.07,.13):p=a+(b-a)*f+[0,e+U(-.01,.01),0]+n*(t/2-.0004);turned(p,n,((0,.0048),(.0012,.0038),(.0014,0)),(.36,.33,.30),PLAIN,7)
        # An iron band round the far end, as scaffold boards have.
        for f in (.972,):
            p=a+(b-a)*f;d=unit(b-a);ring=[p+[0,-w/2-.001,0]-n*(t/2+.001),p+[0,-w/2-.001,0]+n*(t/2+.001),p+[0,w/2+.001,0]+n*(t/2+.001),p+[0,w/2+.001,0]-n*(t/2+.001)]
            for u,v in zip(ring,ring[1:]):m=unit(np.cross(v-u,d));m=m if m@((u+v)/2-p)>0 else -m;q=np.array([[u+m*.0012-d*.018,v+m*.0012-d*.018],[u+m*.0012+d*.018,v+m*.0012+d*.018]]);grid(q,np.broadcast_to(m,q.shape).copy(),(.40,.30,.24),PLAIN)
def step(rng,colours):
    """The stone step, lower than it was, since the ramp has to pass over it, and what is left of the red board along the foot of the wall on
    either side of the door. `colours` are those of the board that beach.py takes away."""
    place(0,0);rock((2.405,-1.88,.040),(.205,.515,.082),rng,(.50,.485,.45),30,12,0.,.05,3,9)
    for a,b in ((-1.275,-1.400),(-2.360,-2.580)):
        c,k=colours[0 if a>-2 else 1];x=2.204;m=(a+b)/2;l=abs(a-b);pts=[((x,m,.205),(.022,l,.09))]
        for p,d in pts:
            q=np.array(p);h=np.array(d)/2
            for axis,s in ((0,1),(2,1),(2,-1),(1,1),(1,-1)):
                u,v=[i for i in range(3) if i!=axis];n=np.zeros(3);n[axis]=s;g=[]
                for e,f in ((-1,-1),(1,-1),(1,1),(-1,1)):w=q.copy();w[axis]+=s*h[axis];w[u]+=e*h[u];w[v]+=f*h[v];g.append(w)
                first=len(vtx);turned_=np.cross(g[1]-g[0],g[3]-g[0])@n<0;quad(g[::-1] if turned_ else g,c if axis==0 else shade(c,.8),TIMBER,k)
# --- The pier --------------------------------------------------------------------------------------------------
def barrier(rng):
    """A works barrier of red and white plastic, two boards on two uprights in rubber feet. It has a lamp, which is off by day, and a cable tie
    to the first bollard. It stands on the boards of the pier, across the whole of it."""
    U=rng.uniform;x0,y0,z0=PIER_;transform(x0,y0,z0,.035);red,white=(.66,.085,.060),(.86,.86,.83);w=1.86
    for s in (-1,1):
        x=s*.70;pod((x,0,.045),(.115,.300,.045),(.075,.075,.078),PLAIN,6,26,8);pod((x,0,.095),(.062,.075,.020),(.095,.095,.098),PLAIN,5,20,6)
        for e in (-.2,.2):pod((x,e,.092),(.030,.045,.004),(.12,.12,.122),PLAIN,5,12,4)
        bar((x,.0,.09),(x,.0,1.02),.042,.042,(1,0,0),(.80,.80,.77),rng,PLAIN,.006,.12);turned((x,0,1.018),(0,0,1),((0,.022),(.010,.021),(.014,.012),(.014,0)),(.10,.10,.105),PLAIN,14)
    for zc,h in ((.86,.20),(.46,.15)):
        # Each board is a hollow moulding with round edges, printed in slanting fields.
        e=np.linspace(0,2*pi,21);f=lambda q,k:np.sign(q)*np.abs(q)**(2/k);cross=[(.017*f(cos(q),3.4),h/2*f(sin(q),7.)) for q in e];n=12;lean=.55
        xs=np.unique(np.round(np.concatenate([np.linspace(-w/2,w/2,25)]),5));rows=[]
        for side in range(n):
            a,b=-w/2+w*side/n,-w/2+w*(side+1)/n;shift=lambda z,x:float(np.clip(x+lean*z*(1 if -w/2+.01<x<w/2-.01 else 0),-w/2,w/2))
            P_=np.array([[(shift(z,u),y-.036,zc+z) for u in (a,(a+b)/2,b)] for y,z in cross]);c=np.array(red if side%2==0 else white)*(1+.07*fbm(P_[...,0]*3,P_[...,2]*5,0,4))[...,None];c=c*(1-.22*np.exp(-(P_[...,2]-zc+h/2)/.02))[...,None];mesh.sheet(P_,c,PLAIN,0,flip=True)
        for s in (-1,1):base=len(vtx);[push((s*w/2,y-.036,zc+z),(s,0,0),shade(red if s<0 else white,.86),PLAIN,0) for y,z in cross[:-1]];tri.extend([base,base+j,base+j+1] for j in range(1,19))
        for s in (-1,1):
            for z in (-h*.26,h*.26):turned((s*.70,-.0535,zc+z),(0,-1,0),((0,.013),(.003,.012),(.007,.008),(.007,0)),(.50,.51,.50),METAL,10)
    # The lamp, amber, a little askew on its bracket.
    first=len(vtx);turned((.70,-.012,1.030),(0,0,1),((0,.045),(.085,.050),(.095,.044),(.095,.0)),(.86,.55,.05),PLAIN,20)
    for s in (-1,1):turned((.70,-.012+s*.050,1.175),(0,s,0),((-.052,.060),(-.010,.084),(.0,.086),(.006,.080),(.014,.050),(.017,.0)),(.88,.46,.06),PLAIN,26)
    turned((.70,-.062,1.175),(0,1,0),((0,.090),(.02,.092),(.08,.092),(.10,.090)),(.10,.10,.105),PLAIN,26);mesh.spin(first,(.70,0,1.03),(.3,1,0),.07)
    pipe(bent([(-.70,.02,.52),(-.80,.03,.50),(-.85,.03,.46),(-.80,.02,.44),(-.70,.022,.48)],5,.4),.003,(.08,.08,.085),PLAIN,5)
# --- The sign -------------------------------------------------------------------------------------------------
def notice(rng):
    """A3, laminated, upright, screwed to the notice board. New and straight. Its corners stand off a little. Above it, in the beam, is the nail
    that somebody has driven in for the flowers on the same morning."""
    x,y,a=SIGN_;z=float(ground(x,y));transform(x,y,z,a);w,h,zc=.297,.420,1.58-z;p=mesh.R.T@(np.array(KNOT)-mesh.P);b=.0235;turned((p[0],b,p[2]-.003),(0,1,.04),((0,.0019),(p[1]-b+.012,.0019),(p[1]-b+.012,.0044),(p[1]-b+.0135,.0040),(p[1]-b+.0138,0)),(.56,.57,.57),METAL,10);f=.0275;S_,T_=np.meshgrid(np.linspace(1,-1,11),np.linspace(1,-1,13));wave=.0010*np.sin(S_*3+T_*2)+.0022*np.clip(np.abs(S_)+np.abs(T_)-1.72,0,1)*3
    pts=lambda g,o:np.stack([S_*(w/2+g),f+o+wave,zc+T_*(h/2+g)],-1);grid(pts(.009,-.0006),np.broadcast_to([0,1.,0],(13,11,3)).copy(),(.80,.82,.82),PLAIN);printed(pts(0,.0006),tile('notice'),(.98,.985,.98),turn=True)
    for s in (-1,1):
        for t in (-1,1):turned((s*(w/2-.010),f+.0016,zc+t*(h/2-.010)),(0,1,0),((0,.0062),(.0014,.0058),(.0022,.0030),(.0022,0)),STEEL,METAL,12)
def wilted(rng):
    """Saturday's bunches at the foot of the post, two days on: heads down, brown at the edges, one candle burnt out beside them."""
    u=rng.uniform;x,y=-1.08,-2.22;transform(x,y,float(ground(x,y)),.10)
    for b in range(3):
        foot=np.array([-.18+b*.16,.21,.03]);tie=np.array([-.12+b*.12,.10,.20+b*.05]);paper=(.70,.64,.52)
        for j in range(11):
            up=tie+[u(-.10,.10),u(-.05,.05),u(.10,.22)];out_=unit([up[0]-tie[0]+u(-.05,.05),up[1]-tie[1]+u(-.05,.02),.0]);head=up+out_*u(.04,.09)+[0,0,u(-.12,-.03)];head[2]=max(head[2],.035);cord([foot+[u(-.05,.05),u(-.04,.04),0],tie,up,head],.0022,shade((.27,.28,.12),u(.8,1.15)),12,5)
            for s in (-1,1):
                q=tie+(up-tie)*u(.1,.8);d=unit([s*u(.4,1.),u(-.5,.5),-u(.6,1.4)]);w=unit(np.cross(d,[.1,1.,.2]));l=u(.05,.09);p=np.array([[q+d*l*f+w*e*.012*sin(pi*min(1,f+.12))+[0,0,.008*e*e] for e in (-1,0,1)] for f in np.linspace(0,1,4)]);mesh.sheet(p,shade((.34,.31,.13),u(.7,1.2)),PLAIN)
            c=rng.choice([(.84,.79,.66),(.80,.66,.42),(.66,.29,.26),(.50,.44,.62)]);f=unit(head-up+[0,0,-.02]);s=unit(np.cross(f,[.3,.2,1.]));t=np.cross(f,s)
            for k in range(11):a=k*2*pi/11;d=unit(s*cos(a)+t*sin(a)+f*u(.7,1.5));w=np.cross(d,f);l=u(.020,.032);p=np.array([[head+d*l*g+w*e*.0055*sin(pi*min(1,g+.15)) for e in (-1,0,1)] for g in (0,.5,1)]);mesh.sheet(p,np.array([[shade(c,k) for _ in range(3)] for k in (1.1,1.0,.72)]),PLAIN)
            ball(head,(.008,.008,.008),(.42,.28,.10),PLAIN,7,4)
        for k in range(3):q=np.linspace(0,2*pi,15);pipe([tie+[.018*cos(v),.018*sin(v),.008*k-.008] for v in q],.0028,(.78,.72,.60),PLAIN,5)
    x,y=.17,-.12;z=float(ground(*V((x,y,0))[:2]))-mesh.P[2];turned((x,y,z),(0,0,1),((0,.030),(.003,.032),(.075,.032),(.078,.030),(.076,.0275),(.012,.027),(.012,0)),(.62,.16,.13),PLAIN,20,[(.62,.16,.13)]*4+[(.42,.09,.07)]*3);turned((x,y,z+.013),(0,0,1),((0,.026),(.004,.020),(.004,0)),(.82,.80,.74),PLAIN,14);rod((x,y,z+.016),(x+.002,y,z+.026),.0008,(.05,.05,.05),PLAIN,4)
# --- On wheels -----------------------------------------------------------------------------------------------
def council(rng):
    """The van of the council: the shape of the police's, white, two blind windows, a small coat of arms and one word on its doors. A roof rack with
    two lengths of pipe, a dent, a summer of dust along its foot."""
    white=(.88,.885,.875);black=vans.BLACK;first=len(vtx);ambulance.shell(white,.92,((0,0,.30),(1.56,4.5,.10)));ambulance.wheels(.795)
    for face in ('left','right'):
        pane(face,[(.20,1.755),(.90,1.755),(1.53,1.170),(.20,1.170)],DOOR,n=(8,5))
        panel(face,framed(face,-2.14,-1.03,1.180,1.745),shade(white,.97),off=.003,r=.05,n=(6,4));q=[(-2.14,1.18),(-1.03,1.18),(-1.03,1.745),(-2.14,1.745),(-2.14,1.18)];seam(face,q,.012,shade(white,.66),.0032)
        panel(face,framed(face,-.93,.07,1.180,1.745),shade(white,.97),off=.003,r=.05,n=(6,4));seam(face,[(-.93,1.18),(.07,1.18),(.07,1.745),(-.93,1.745),(-.93,1.18)],.012,shade(white,.66),.0032)
        x=tile('kommunen');panel(face,framed(face,.30,.88,.835,.955),(.98,.98,.98),rect=x,off=.0034,n=(6,2));panel(face,framed(face,.50,.68,.60,.79),(.98,.98,.98),rect=BADGE[0],off=.0034,n=(3,3))
        seam(face,[(.145,.34),(.145,1.80),(.93,1.80)],.010);seam(face,[(.145,.34),(1.08,.34)],.010);seam(face,[(1.17,.80),(1.27,1.12)],.010)
        if face=='right':seam(face,[(.12,.34),(.12,1.80),(-.99,1.80),(-.99,.34),(.12,.34)],.010);seam(face,[(-1.02,1.142),(-2.22,1.142)],.022,(.12,.12,.12),.004);handle(face,-.86,1.10)
        else:seam(face,[(-.99,.34),(-.99,1.80)],.010);panel(face,framed(face,-2.12,-1.94,.52,.70),white,off=.004,r=.03,n=(2,2));seam(face,[(-2.12,.52),(-2.12,.70),(-1.94,.70),(-1.94,.52),(-2.12,.52)],.007)
        handle(face,.27,1.10);mirror(face,1.32,1.20,black);seam(face,[(-1.02,.285),(1.12,.285)],.075,GREY,.006);seam(face,[(-2.28,.545),(-1.90,.545)],.030,GREY,.006);seam(face,[(-1.0,.545),(1.13,.545)],.030,GREY,.006)
        for y in (-2.20,.95):p,n=skin(face,y,.545);pod(p+n*.004,(.008,.045,.014),vans.AMBER,PLAIN,3,10,6)
    pane('front',[(.74,1.815),(-.74,1.815),(-.885,1.175),(.885,1.175)],SCREENS[0],.036,.08,(22,8),.005);wipers(((-.60,1.215),(.06,1.255)),((.08,1.215),(.72,1.285)))
    bumper((.235,.25,.28,.36,.40,.41,.50,.60,.645,.665),(-.02,.010,.018,.022,.022,.024,.024,.020,.010,-.008),GREY,GREY);panel('front',framed('front',-.56,.56,.285,.385),(.025,.025,.027),off=.028,r=.03,n=(10,3));panel('front',framed('front',-.26,.26,.500,.612),(1,1,1),off=.030,rect=tile('ours'),n=(4,1))
    panel('front',((.50,.875),(-.50,.875),(-.46,.700),(.46,.700)),(.030,.031,.033),off=.004,r=.03,n=(10,3))
    for z in (.742,.832):seam('front',[(-.47-(z-.74)*.25,z),(.47+(z-.74)*.25,z)],.013,(.55,.57,.58),.010,METAL)
    p,n=skin('front',0,.787);rod(p+n*.012,p+n*.020,.058,SILVER,METAL,20);rod(p+n*.019,p+n*.022,.044,(.10,.11,.12),PLAIN,20)
    for s in (-1,1):
        q=[(s*.880,.905),(s*.525,.872),(s*.515,.695),(s*.885,.715)];panel('front',[q[1],q[0],q[3],q[2]] if s<0 else q,(.050,.052,.055),off=.004,r=.035,n=(10,5))
        for x,r in ((.625,.058),(.770,.054)):p,n=skin('front',s*x,.795);lamp(p,n,r)
        seam('front',[(s*.80,.93),(s*.79,1.02),(s*.82,1.13)],.008)
    seam('front',[(-.80,.925),(.80,.925)],.008);panel('front',((.87,1.172),(-.87,1.172),(-.86,1.140),(.86,1.140)),black,off=.008,n=(18,2));panel('front',framed('front',-.27,.27,.990,1.095),(.98,.98,.98),off=.003,rect=tile('kommunen'),n=(6,3))
    seam('rear',[(0,.50),(0,1.80)],.010);seam('rear',[(-.80,.50),(-.835,1.10),(-.775,1.80),(.775,1.80),(.835,1.10),(.80,.50),(-.80,.50)],.010)
    for s in (-1,1):q=[(-.70,1.745),(-.07,1.745),(-.07,1.215),(-.755,1.215)] if s<0 else [(.07,1.745),(.70,1.745),(.755,1.215),(.07,1.215)];pane('rear',q,BACK,.030,.05,(6,5))
    panel('rear',framed('rear',-.72,-.18,.900,1.012),(.98,.98,.98),off=.004,rect=tile('kommunen'),n=(6,3));panel('rear',framed('rear',-.26,.26,.60,.712),(1,1,1),off=.006,rect=tile('ours'),n=(4,1));pod((0,-2.42,.40),(.86,.065,.085),GREY,PLAIN,6);pod(skin('rear',.09,.86)[0]+[0,-.010,0],(.016,.016,.06),black,PLAIN,4,12,6)
    for s in (-1,1):
        # One tall glass in a black frame: brake, indicator, reversing lamp, fog lamp, with a fine joint between them.
        side='left' if s<0 else 'right';o=skin(side,-2.335,1.055)[0];pod(o+[-s*.018,.004,0],(.036,.060,.305),(.045,.045,.048),PLAIN,7,20,20);glass=len(vtx);pod(o+[-s*.013,-.005,0],(.036,.054,.290),(1,1,1),PLAIN,7,20,60)
        def bands(q,n):z=q[:,2];c=np.where((z>1.118)|(z<.890),np.array((.46,.045,.035))[:,None],np.where(z>1.004,np.array((.74,.33,.05))[:,None],np.array((.68,.68,.66))[:,None])).T;joint=np.min([np.abs(z-e) for e in (1.118,1.004,.890)],0)<.0045;return np.where(joint[:,None],.05,c*(1+.10*np.sin(z*2*pi/.018))[:,None]),1.
        tinted(glass,bands)
    # Dust from forest roads, thickest behind the wheels and along the foot.
    def dirt(p,n):k=np.clip(.75*np.exp(-np.maximum(0,p[:,2]-.24)/.16)*(.6+.8*noise(p[:,1]*3,p[:,2]*7,p[:,0],3))+.16*np.exp(-np.maximum(0,p[:,2]-.3)/.5)+.25*(n[:,1]<-.8)*np.exp(-np.maximum(0,p[:,2]-.5)/.6),0,.8);return (.50,.455,.375),k*(p[:,2]<1.7)
    tinted(first,dirt,(PLAIN,SIGN))
    # The rack, two pipes tied to it with orange flags at their ends, and a flashing lamp that is dark.
    for y in (-1.95,-.85,.10):
        rod((-.62,y,2.060),(.62,y,2.060),.017,(.55,.56,.56),METAL,10)
        for s in (-1,1):bar((s*.62,y,1.930),(s*.62,y,2.075),.040,.022,(0,1,0),black,rng,PLAIN,.004)
    for x,c in ((-.30,(.24,.25,.26)),(-.18,(.62,.33,.16))):turned((x,-2.55,2.112),(0,1,0),((0,.028),(0,.035),(3.0,.035),(3.0,.028),(2.9,.027),(2.9,0)),c,PLAIN,16)
    for y in (-1.95,.10):pipe([(-.36,y,2.06),(-.35,y,2.13),(-.30,y,2.152),(-.18,y,2.152),(-.13,y,2.13),(-.12,y,2.06)],.005,(.12,.22,.42),PLAIN,5)
    turned((.38,.42,1.980),(0,0,1),((0,.075),(.022,.075),(.026,.062),(.085,.058),(.105,.045),(.112,0)),(.85,.45,.05),PLAIN,20,[black]*3+[(.85,.45,.05)]*3)
def parked(rng):
    """The van on the grass, settled on its four wheels."""
    first=(len(tri),len(vtx));x,y,a=VAN;transform(x,y,float(ground(x,y)),a)
    with ambulance.form(**vans.LOW):
        council(rng);A=vans.LOW['AXLES'];feet=[(s*.80,b) for s in (-1,1) for b in A];ambulance.seat(first[1],feet,type('Nothing',(),{'ray_cast':staticmethod(lambda *a:(None,))}))
    return first
def road():
    """Both cars with their noses to the lake, each following the road where it stands."""
    out=[]
    for (x,y),(make,shape) in zip(CARS,((cars.silver,cars.ROUND),(cars.square,cars.SQUARE))):
        line=shore.ROAD;k=int(np.argmin(np.abs(line[:,1]-y)));a,b=line[max(0,k-1)],line[min(len(line)-1,k+1)] if k else line[1];d=a-b;d=d/np.linalg.norm(d);first=(len(tri),len(vtx));cars.park(make,shape,x,y,math.atan2(-d[0],d[1]));out.append(first)
    return out
