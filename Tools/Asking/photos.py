"""Maj's three pictures of the pier, one evening in June: writes Asking/Ladder.jpg, Board.jpg and Knot.jpg, and the place of the knot into Places.json.

    /usr/bin/python3 Tools/Asking/photos.py [Knot Ladder Board]

They are taken in the game's own world. This script makes a private copy of the stage in work/tmp/asking/photos, puts the pier there as it was in
June, lets the evening sun stand in the north-west, takes the pictures with KitchenPreview and develops them as a phone would. PREVIEW is the
folder with KitchenPreview and its bundle (work/tmp/kiosk/preview if nothing is said), BLENDER the program that builds the pieces. QUICK=1 takes them small.

What June has that today has not: the rope is new, pale and whole, one foot of the ladder has just come off its bolts, and one board has split.
"""
from pathlib import Path
import json, math, os, random, shutil, subprocess, sys
from math import sin, cos, pi
import numpy as np
root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent;stage=root/'Sources/Kitchen/Stage';work=root/'work/tmp/asking/photos';sys.dont_write_bytecode=True
quick=bool(os.environ.get('QUICK'))
# The sun of that evening: low, over the lake to the left of somebody who looks out along the pier.
SUN=(-.70,.50,.40)
# Which board has split, counted from the shore, and its middle.
SPLIT=17;SPLIT_Y=(SPLIT+.5)*.198-1
KNOT=np.array((-.975,5.832,.205));R=.0150
# From where, at what, how wide (the tangent of half the height), how crooked in degrees, and the middle of the sun map.
VIEWS=dict(
    Ladder=((-.62,6.02,1.92),(.74,7.20,.50),.46,-3.2,(.6,7.1,.4),(3.2,2.4)),
    Board=((.34,1.98,1.82),(.30,2.44,.44),.43,2.6,(.2,2.4,.4),(2.2,1.7)),
    Knot=((-1.415,5.400,.455),(-.968,5.826,.172),.43,-2.4,(-1.0,5.7,.2),(1.7,1.3)))
# --- In Blender: the pieces --------------------------------------------------------------------------------------
def build():
    sys.path[:0]=[str(root/'Tools/Opening')];sys.path+=[str(root/'Tools/Closing')]
    global mesh,PLAIN,LONG,METAL,TIMBER,vtx,tri
    import mesh;from mesh import PLAIN,LONG,METAL,TIMBER,vtx,tri
    P=stage/'Pier';J=json.loads((P/'Pier.json').read_text());n=J['vertices'];V=np.fromfile(P/'Pier.bin','<f4',count=12*n).reshape(-1,12);I=np.fromfile(P/'Pier.bin','<u4',offset=48*n).reshape(-1,3).copy()
    # Today's ladder and the board go. Triangles that have shrunk to a point are not drawn, and everything else keeps its place.
    q=V[I][:,:,:3];low,high=q.min(1),q.max(1);mid=q.mean(1);foot=np.minimum(np.hypot(mid[:,0]-.493,mid[:,1]-6.85),np.hypot(mid[:,0]-.493,mid[:,1]-7.452))<.075
    ladder=(low[:,1]>6.76)&(high[:,1]<7.56)&(high[:,0]<1.36)&(((low[:,0]>1.0)&(low[:,2]>-1.))|((low[:,0]>.40)&(low[:,2]>.4445))|(foot&(low[:,2]>.434)));board=(low[:,1]>SPLIT_Y-.0975)&(high[:,1]<SPLIT_Y+.0975)&(low[:,2]>.345)&(high[:,2]<.4448)&(np.abs(mid[:,0])<1.0);print('taken away:',ladder.sum(),'triangles of the ladder,',board.sum(),'of the board');tone=np.median(V[I[board][:,0]][np.floor(V[I[board][:,0],3]+.5)==LONG],0);I[ladder|board]=0
    ends(V,I);rng=random.Random(614);loose(rng);split(rng,tuple(tone[8:11]),float(tone[7]));shoe(rng);landing();rope(rng)
    own,faces=np.array(vtx,'<f4'),np.array(tri,'<u4')+n;low,high=own[:,:3].min(0)-.1,own[:,:3].max(0)+.1;ground=J['parts'][0];end=ground['first']+ground['count'];count=3*len(faces);I=np.concatenate([I.reshape(-1)[:end],faces.reshape(-1),I.reshape(-1)[end:]])
    ground['blocks'].append(dict(first=end,count=count,low=low.tolist(),high=high.tolist(),role=0,today=False));ground['count']+=count
    for p in J['parts'][1:]:
        p['first']+=count
        for b in p['blocks']:b['first']+=count
    J['vertices']=n+len(own);J['indices']=int(I.size);work.mkdir(parents=True,exist_ok=True);(work/'Pier.bin').write_bytes(V.tobytes()+own.tobytes()+I.astype('<u4').tobytes());(work/'Pier.json').write_text(json.dumps(J));print(len(own),'vertices,',len(faces),'triangles more')
def shaded(first,t,reach,floor=.2,count=22,others=()):
    """Shade from close by, as in world.py."""
    tree=mesh.solid(((t,None),*others));fan=mesh.rays(count if not quick else 8);from mathutils import Vector
    for i in range(first,len(vtx)):
        v=vtx[i];n=np.array(v[4:7]);n=n/max(1e-9,np.linalg.norm(n));o=Vector(np.array(v[:3])+n*reach*.015);total=0.
        for d in fan@mesh.frame(n).T:hit=tree.ray_cast(o,Vector(d),reach);total+=1. if hit[0] is None else (hit[3]/reach)**1.2*.75
        s=math.sqrt(floor+(1-floor)*total/len(fan));vtx[i]=(*v[:8],v[8]*s,v[9]*s,v[10]*s,v[11])
def ends(V,I):
    """The sawn ends of the boards above the rope. From half a metre one sees every year in them, which the shader draws too large for that."""
    T=V[I];k=(np.abs(T[:,:,1]-5.75)<.95).all(1)&(T[:,:,0]<-.97).all(1)&(T[:,:,0]>-1.01).all(1)&(T[:,:,4]<-.7).all(1)&(T[:,:,2]>.34).all(1)&(T[:,:,2]<.46).all(1);q=T[k][:,:,:3].reshape(-1,3);n=np.floor((q[:,1]+1)/.198).astype(int);cell=.0007 if not quick else .002
    for j in np.unique(n):
        b=q[n==j];x=b[:,0].min()-.0005;(y0,z0),(y1,z1)=b[:,1:].min(0),b[:,1:].max(0);r=random.Random(int(j)*7+1);new=j==34;Y,Z=np.meshgrid(np.linspace(y0,y1,int((y1-y0)/cell)),np.linspace(z0,z1,int((z1-z0)/cell)))
        cy,cz=(y0+y1)/2+r.uniform(-.05,.05),z0-r.uniform(-.015,.07);u,v=Y-cy,Z-cz;d=np.hypot(u,v*1.05)*(1+.035*mesh.fbm(np.arctan2(u,v)*2.2,j*3.,0,41,3))+.0014*mesh.fbm(u*45,v*45,j,42,3);year=r.uniform(.0046,.0062);w=d/year+1.3*mesh.noise(d*120,j,0,43);late=(.5-.5*np.cos(2*pi*w))**2.2
        # The saw has left fine marks across it, the sun some cracks from the pith outwards.
        saw=mesh.noise(Y*1500+Z*260,Z*40,j,44);a=np.arctan2(u,v);crack=np.zeros(Y.shape)
        for _ in range(0 if new else 5):g=r.uniform(-1.3,1.3);far=r.uniform(.02,.09);crack=np.maximum(crack,np.exp(-((a-g-.05*np.sin(d*130))*d/.0011)**2)*(1-mesh.smooth(far*.7,far,d))*mesh.smooth(.0,.012,d))
        base=np.array((.80,.71,.545)) if new else np.array((.46,.385,.300))*r.uniform(.86,1.12);c=base*(1-(.17 if new else .27)*late-.10*saw+.10*mesh.fbm(Y*22,Z*22,j,45,3))[...,None]*(1-.80*crack)[...,None]
        rim=np.minimum(np.minimum(Y-y0,y1-Y),np.minimum(Z-z0,z1-Z));c=c*(.55+.45*mesh.smooth(0,.005,rim))[...,None]
        if not new:grey=mesh.smooth(.35,.75,.5+.6*mesh.fbm(Y*14,Z*30,j,46,3)+.25*(Z-z0)/(z1-z0))[...,None];c=c*(1-.35*grey)+np.array((.47,.45,.41))*.35*grey
        pts=np.stack([np.full(Y.shape,x),Y,Z],-1);mesh.grid(pts,np.broadcast_to([-1.,0,0],pts.shape).copy(),c,PLAIN)
def loose(rng):
    """The ladder. Its nearer foot still sits on its two bolts. The other has come off them and stands up from the boards, so that the whole ladder leans."""
    from joinery import turned,screw,unit
    rail=(.70,.73,.708);dark=(.08,.105,.104);first,t=len(vtx),len(tri)
    for j in range(2):
        y=6.85+j*.602;sweep=[(.494,y,.452),(.500,y,.62),(.505,y,.807)]+[(.851-.346*cos(q),y,.807+.43*sin(q)) for q in np.linspace(0,pi,40)]+[(1.21,y,.2),(1.222,y,-.82)];mesh.pipe(sweep,.0225,rail,METAL,22)
        # A round foot with a collar, welded on.
        turned((.4935,y,.4405),(0,0,1),((0,.000),(0,.0660),(.0012,.0680),(.0068,.0680),(.0085,.0660),(.0085,.0330),(.0120,.0290),(.0260,.0262),(.0280,.0235)),(.60,.63,.61),METAL,40)
        for a in (.6,2.7,4.8):turned((.4935+.050*cos(a),y+.050*sin(a),.4491),(0,0,1),((0,.0068),(.0003,.0068),(.0003,0)),(.035,.032,.030),PLAIN,14)
        for i in range(4):turned((1.214,y,.336-.238*i),(0,0,1),((0,.024),(.001,.031),(.046,.031),(.047,.024)),dark,PLAIN,20)
    for i in range(4):
        z=.378-.238*i;c=(.66*(1-.1*i),.54*(1-.1*i),.41*(1-.1*i));mesh.box((1.214,7.151,z),(.150,.640,.045),c,LONG,i*3.1)
        for e in (-1,1):
            for d in (-.03,.03):screw((1.214+d,7.151+e*.285,z+.0225),(0,0,1),.006,(.55,.56,.55),False)
    # It has turned about its good foot: up at the far one, and outwards.
    mesh.spin(first,(.4935,6.85,.4405),(1,0,0),math.radians(7.0));mesh.spin(first,(.4935,6.85,.4405),(0,1,0),math.radians(5.0));shaded(first,t,.05,.35,14)
    def bolt(x,y,up,lean,rust):
        o=np.array((x,y,.4405));d=unit([lean[0],lean[1],1.]);c=(.30,.17,.095) if rust else (.55,.56,.54);turned(o-d*.004,d,((0,.0040),(up,.0040)),(.27,.17,.11),PLAIN,12);h=o+d*up;turned(h,d,((0,.0095),(.0012,.0105),(.0026,.0105)),(.42,.36,.30),PLAIN,18);turned(h+d*.0026,d,((0,.0066),(.0052,.0066),(.0060,.0058),(.0060,0)),c,PLAIN,6)
    for a in (.6,2.7,4.8):bolt(.4935+.050*cos(a),6.85+.050*sin(a),.0092,(0,0),False)
    for a,up,lean in ((.6,.030,(.20,-.10)),(4.8,.024,(-.12,-.22))):bolt(.4935+.050*cos(a),7.452+.050*sin(a),up,lean,True)
    # The third has come out and rolled a little way.
    f=len(vtx);turned((.330,7.335,.4450),unit((.8,.55,.02)),((0,0),(0,.0040),(.045,.0040),(.045,.0066),(.0512,.0066),(.0512,0)),(.29,.17,.10),PLAIN,12)
    # A dark ring and a pale round where the foot has stood for years.
    q=np.linspace(0,2*pi,49)
    for a,b,c in ((.0,.060,(.60,.50,.38)),(.060,.0705,(.17,.115,.075)),(.0705,.084,(.40,.29,.19))):
        pts=np.array([[(.4935+r*cos(v)*(1+.02*sin(5*v)),7.452+r*sin(v),.4412+.0002*(b<.07)) for v in q] for r in (a,b)]);mesh.grid(pts,np.broadcast_to([0,0,1.],pts.shape).copy(),c,PLAIN)
    for a in (.6,2.7,4.8):turned((.4935+.050*cos(a),7.452+.050*sin(a),.4412),(0,0,1),((0,.0062),(.0004,.0058),(.0004,0)),(.05,.035,.025),PLAIN,14)
def split(rng,tone,grain):
    """A board that has given way along the grain, from its right end to past the middle. One half has sunk, splinters stand in the gap."""
    y0,w,top,deep=SPLIT_Y,.1915,.4405,.088;x=np.unique(np.concatenate([np.linspace(-.986,.986,190)]));U=rng.uniform;f=mesh.smooth(-.42,.30,x);k=mesh.fbm(x*3.2,0.,0,6,4);k2=mesh.fbm(x*24,2.,0,7,3)
    crack=y0+.012+.030*k+.012*k2+.030*(x-.2);gap=.0225*f**1.25*(1+.5*mesh.fbm(x*17,5.,0,8,3))+.0002;sink=.0230*mesh.smooth(-.1,.98,x)**1.4;roll=.012*mesh.smooth(-.2,.9,x)
    raw=np.array((.86,.62,.36));c=np.array(tone)
    for side in (-1,1):
        edge=np.full(len(x),y0+side*w/2);inner=crack+side*gap/2;v=np.array([0,.03,.25,.5,.75,.93,1.]);Y=edge[:,None]*(1-v)+inner[:,None]*v;Z=np.full(Y.shape,top)
        if side<0:Z=Z-sink[:,None]*(.35+.65*v)-roll[:,None]*(v-.5)*.3
        else:Z=Z+.0035*f[:,None]*v
        Z=Z-.0014*((v<.01)|(v>.99));X=np.repeat(x[:,None],7,1);fresh=np.clip(1.4*(v-.80)*f[:,None]*(.6+.8*mesh.noise(X*31,Y*90,0,9)),0,.6)[...,None]*(v>.8)[None,:,None];pts=np.stack([X,Y,Z],-1);n=np.broadcast_to([0,0,1.],pts.shape).copy();mesh.grid(pts,n,c*(1-fresh)+raw*fresh,LONG,grain)
        # Down into the gap: torn wood, pale at first and dark below.
        d=np.array([0,.008,.022,.05,deep]);jag=.0045*mesh.fbm(x[:,None]*60,d[None]*90,0,11+side,3)*f[:,None]*(d>0);Y=inner[:,None]-side*jag-side*d[None]*.05;Zs=Z[:,-1:]-d[None];tones=np.array([raw*1.0,raw*.86,raw*.60,raw*.32,raw*.14]);cc=tones[None]*(.75+.5*mesh.noise(x[:,None]*70,d[None]*160,0,13))[...,None]*(.25+.75*f[:,None,None]);pts=np.stack([np.repeat(x[:,None],5,1),Y,Zs],-1);mesh.grid(pts,np.broadcast_to([0,-side*.95,.3],pts.shape).copy(),cc,PLAIN)
        # The long outer side and the end.
        pts=np.array([[(a,y0+side*w/2,b) for b in (z,z-deep)] for a,z in zip(x,Z[:,0])]);mesh.grid(pts,np.broadcast_to([0,float(side),0],pts.shape).copy(),c*.8,LONG,grain)
        for s,i in ((-1,0),(1,-1)):a=[(x[i],edge[i],Z[i,0]),(x[i],inner[i],Z[i,-1]),(x[i],inner[i],Z[i,-1]-deep),(x[i],edge[i],Z[i,0]-deep)];b=len(vtx);[mesh.push(p,(s,0,0),tuple(c*.9),LONG,grain) for p in a];tri.extend([[b,b+1,b+2],[b,b+2,b+3]])
    # Splinters, most of them still held at one end, and a second crack that has only begun.
    for _ in range(34):
        g=U(-.12,.95);i=int(np.argmin(abs(x-g)));l=U(.03,.15);side=rng.choice((-1,1));o=np.array((g,crack[i]+side*gap[i]*.45,top-(sink[i] if side<0 else 0)-U(.001,.010)));e=np.array((-l,-side*U(.0,.7)*gap[i],U(-.006,.010)));s=np.array((0,1.,0))*U(.0009,.0032);tint=raw*U(.65,1.12);p=np.array([[o+e*q+s*h*(1-q*.92)+[0,0,.0016*(h==0)] for h in (-1,0,1)] for q in np.linspace(0,1,6)]);mesh.sheet(p,tint,PLAIN,0,flip=True);mesh.sheet(p-[0,0,.0012],tint*.5,PLAIN)
    xs=np.linspace(-.72,.10,60);line=y0-.052+.010*mesh.fbm(xs*4,9.,0,15,3);h=.0011*np.sin(np.linspace(0,pi,60));pts=np.stack([np.stack([xs,line-h,np.full(60,top+.0003)],-1),np.stack([xs,line+h,np.full(60,top+.0003)],-1)],1);mesh.grid(pts,np.broadcast_to([0,0,1.],pts.shape).copy(),(.10,.07,.05),PLAIN)
    for sx in (-.842,.842):
        for dy in (-.051,.051):z=top-(np.interp(sx,x,sink)*.7 if dy<0 else 0);mesh.rod((sx,y0+dy,z-.003),(sx,y0+dy,z+.003),.0062,(.15,.12,.10),METAL,12)
def shoe(rng):
    """The tip of the shoe of whoever took the picture: canvas, with a rubber toe that has seen a few summers."""
    o=np.array((.345,1.905,.4425));a=.16;N,M=52,30;u=np.linspace(0,2*pi,N,endpoint=False);f=lambda q,k:np.sign(q)*np.abs(q)**(2/k)
    def shell(w,l,z0,z1,c,k=2.3,power=2.2,m=PLAIN):
        rows=[]
        for t in np.linspace(0,1,M):r=(1-t**power)**(1/power);rows.append([(w*r*f(cos(q),k),l*r*f(sin(q),k)*(1. if sin(q)>0 else 2.6),z0+(z1-z0)*t+(.016*max(0,-sin(q))*t)) for q in u])
        p=np.array(rows);first=len(vtx);mesh.sheet(p@np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])+o,c(p) if callable(c) else c,m,0,wrap=True);return first
    first,t=len(vtx),len(tri)
    def upper(p):
        X,Y,Z=p[...,0],p[...,1],p[...,2];cap=mesh.smooth(.030,.034,Y+.25*np.abs(X)-.004);weave=1+.10*np.sin(X*3400)*np.sin(Y*3400);c=np.array((.115,.165,.225))*weave[...,None]*(1+.15*mesh.fbm(X*30,Y*30,Z*30,21,3))[...,None];r=np.array((.80,.775,.70))*(1+.10*mesh.fbm(X*60,Y*60,Z*60,22,3))[...,None]*(1-.35*mesh.smooth(.1,.5,mesh.fbm(X*18,Y*18,0,23,3)))[...,None];seam=np.exp(-((Y+.25*np.abs(X)-.004-.030)/.0018)**2)[...,None];return (c*(1-cap[...,None])+r*cap[...,None])*(1-.45*seam)
    def sole(p):Z=p[...,2];return np.where((np.abs(Z-.013)<.0022)[...,None],(.12,.17,.23),(.78,.755,.68))*(1-.4*np.exp(-Z/.004))[...,None]
    rows=np.array([[( (.0500+d)*f(cos(q),2.4),(.0600+d)*f(sin(q),2.4)*(1. if sin(q)>0 else 2.6),z) for q in u] for z,d in ((0,-.003),(.002,0),(.010,.0005),(.0125,.0008),(.0135,.0008),(.020,0),(.0225,-.0015),(.0225,-.006))]);mesh.sheet(rows@np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])+o,sole(rows),PLAIN,0,wrap=True);shell(.0470,.0575,.0215,.066,upper);shaded(first,t,.03,.3,12)
def landing():
    """The lower landing as it is on the Saturday, taken over from there."""
    M=stage/'Morning';J=json.loads((M/'Objects.json').read_text());n=J['vertices'];V=np.fromfile(M/'Objects.bin','<f4',count=12*n).reshape(-1,12);I=np.fromfile(M/'Objects.bin','<u4',offset=48*n);b=J['parts'][0]['blocks'][1];used,back=np.unique(I[b['first']:b['first']+b['count']],return_inverse=True);first=len(vtx);vtx.extend(map(tuple,V[used].astype(float).tolist()));tri.extend((back.reshape(-1,3)+first).tolist());print('landing',V[used,:3].min(0),V[used,:3].max(0))
# --- The rope ----------------------------------------------------------------------------------------------------
def overhand(steps=2600):
    """A knot drawn tight by its two ends. It is worked out like the tangle on the counter: a stiff line that may not run through itself."""
    n=150;s=np.linspace(0,1,n);a=s*2*pi;L=.62;step=L/(n-1)
    # An open overhand knot to begin with: a trefoil, cut open and with its ends led up and down.
    t=np.linspace(.55,2*pi-.55,90);loop=np.column_stack([np.sin(t)+2*np.sin(2*t),np.cos(t)-2*np.cos(2*t),-1.15*np.sin(3*t)])*.021;up=loop[0]+(loop[0]-loop[1])/np.linalg.norm(loop[0]-loop[1])*np.linspace(.17,0,30,endpoint=False)[:,None];down=loop[-1]+(loop[-1]-loop[-2])/np.linalg.norm(loop[-1]-loop[-2])*np.linspace(0,.17,31)[1:,None];p=np.vstack([up,loop,down]);d=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]);u=np.linspace(0,d[-1],n);p=np.column_stack([np.interp(u,d,p[:,k]) for k in range(3)]);step=d[-1]/(n-1);way=p[0]-p[-1];way/=np.linalg.norm(way);old=p.copy();i,j=np.triu_indices(n,int(2.6*R/step)+1);r0=R*.96
    for k in range(steps):
        v=(p-old)*.90;old=p.copy();p=p+np.clip(v,-.001,.001);p[0]+=way*.00016;p[-1]-=way*.00016
        for _ in range(8):
            for q in (0,1):
                e=np.arange(q,n-1,2);m=p[e+1]-p[e];l=np.linalg.norm(m,axis=1)[:,None];m=m*(1-step/l)*.5;p[e]+=m;p[e+1]-=m
            for g,least in ((2,1.975),(4,3.80)):m=p[g:]-p[:-g];l=np.linalg.norm(m,axis=1)[:,None];m=m*np.minimum(0,1-least*step/l)*.25;p[:-g]+=m;p[g:]-=m
            m=p[i]-p[j];l=np.linalg.norm(m,axis=1);w=l<2*r0
            if w.any():m=m[w]/l[w,None]*((2*r0-l[w])*.45)[:,None];np.add.at(p,i[w],m);np.add.at(p,j[w],-m)
    l=np.linalg.norm(p[i]-p[j],axis=1);print('   knot: ends',round(float(np.linalg.norm(p[0]-p[-1])),3),'of',round(step*(n-1),3),'closest',round(float(l.min()/(2*r0)),3));return p,way
def strands(line,rng,wet=None,colour=(.86,.755,.575),lay=.088,phase=0.):
    """Three-strand rope with the yarns in each strand, new and pale. The strands touch each other in the middle."""
    d=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]);t=np.arange(0,d[-1],.0016 if not quick else .004);q=np.column_stack([np.interp(t,d,line[:,k]) for k in range(3)])
    for _ in range(4):q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4
    T=np.gradient(q,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];u=np.cross(T[0],[.3,.9,.2]);side=[]
    for a in T:u=u-a*(a@u);u=u/np.linalg.norm(u);side.append(u)
    side=np.array(side);up=np.cross(T,side);N=30 if not quick else 12;b=np.linspace(0,2*pi,N,endpoint=False);c=np.array(colour)
    for k in range(3):
        a=2*pi*(t/lay+k/3)+phase;out_=side*np.cos(a)[:,None]+up*np.sin(a)[:,None];mid=q+out_*R*.52;D=np.gradient(mid,axis=0);D/=np.linalg.norm(D,axis=1)[:,None];e=out_-D*np.einsum('ij,ij->i',out_,D)[:,None];e/=np.linalg.norm(e,axis=1)[:,None];g=np.cross(D,e)
        # Nine yarns run round each strand the other way, so that they lie nearly along the rope.
        turn=b[None]-0.*t[:,None];y=9*(b[None]+2*pi*t[:,None]/.052*-1);groove=np.abs(np.sin(y/2));r=R*.505*(1-.085*(1-groove)**2);P_=mid[:,None]+r[...,None]*(e[:,None]*np.cos(b)[None,:,None]+g[:,None]*np.sin(b)[None,:,None]);X=P_
        tone=(.80+.20*groove**.6)*(1+.10*mesh.fbm(t[:,None]*160,y/9*.9,k,31,3))*(.93+.14*mesh.noise(np.floor(y/(2*pi))+k*17,0*t[:,None]+3.,0,32));cc=c*tone[...,None]*(1,.97,.93)[k]
        if wet is not None:
            # The lake has climbed a hand's breadth into it.
            f=1-mesh.smooth(wet,wet+.035,X[...,2]+.010*mesh.fbm(X[...,0]*60,X[...,1]*60,0,33,3));cc=cc*(1-f[...,None]*np.array((.50,.55,.62)))
        mesh.sheet(P_,cc,PLAIN,0,wrap=True)
    # A few hairs, as every new rope has.
    for _ in range(int(d[-1]*230)):
        i=rng.randrange(2,len(q)-2);a=rng.uniform(0,2*pi);o=q[i]+(side[i]*cos(a)+up[i]*sin(a))*R*.93;w=(side[i]*cos(a)+up[i]*sin(a))*rng.uniform(.15,.8)+T[i]*rng.uniform(-1,1);w/=np.linalg.norm(w);l=rng.uniform(.004,.013);b_=np.array([rng.gauss(0,.4) for _ in range(3)]);mesh.pipe([o,o+w*l*.5+b_*l*.10,o+w*l+b_*l*.3],.00013,tuple(c*rng.uniform(.85,1.05)),PLAIN,3)
def rope(rng):
    first,t=len(vtx),len(tri);beam=(-.824,.240);hx,hz=.0805+R,.115+R
    def round_(a,y):f=lambda q:np.sign(q)*np.abs(q)**(2/5.5);return (beam[0]-hx*f(cos(a)),y,beam[1]+hz*f(sin(a)))
    # Three turns round the beam, side by side where they are today. They begin and end on its top, under the boards.
    a=np.linspace(pi/2,pi/2+2*pi*3,420);turns=np.array([round_(q,5.792+.0322*(q-pi/2)/(2*pi)+.0012*sin(q*1.7)) for q in a]);strands(turns,rng,phase=.6)
    # The knot hangs before them. Its upper end goes over the top as well, the lower one straight down into the lake.
    k,way=overhand();y=way;z=np.array((0,0,1.));ax=np.cross(y,z);s,c=np.linalg.norm(ax),y@z;ax/=s;K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);M=np.eye(3)+s*K+(1-c)*K@K;k=k@M.T;k-=k[(np.abs(k[:,2]-np.median(k[:,2]))<.04)].mean(0);best=None
    # Turned so that its broad side looks at whoever stands on the landing.
    for q in np.linspace(0,2*pi,72,endpoint=False):
        v=k@np.array([[cos(q),sin(q),0],[-sin(q),cos(q),0],[0,0,1]]);m=np.abs(v[:,2])<.05;deep=np.ptp(v[m][:,0]);best=min(best or (9,),(deep,q))
    q=best[1];k=k@np.array([[cos(q),sin(q),0],[-sin(q),cos(q),0],[0,0,1]]);k=k-[k[np.abs(k[:,2])<.05][:,0].max()+R*2.05-.0,0,0]+np.array((-.9045-R*.0,KNOT[1],KNOT[2]))
    top,bottom=k[0],k[-1];i=int(np.argmax(k[:,2]<KNOT[2]+.062));j=len(k)-int(np.argmax(k[::-1,2]>KNOT[2]-.058));k=k[i:j]
    lead=np.array([(-.855,k[0][1]-.002,beam[1]+hz+.004),(-.900,k[0][1]-.002,beam[1]+hz-.002),(-.921,k[0][1]-.001,beam[1]+hz-.022)]);tail=np.array([k[-1]+[-.001,.0,-.03],k[-1]+[.0,.002,-.10],k[-1]+[.004,.004,-.22]]);line=np.vstack([lead,k,tail]);n=len(line);d=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]);u=np.linspace(0,d[-1],400);line=np.column_stack([np.interp(u,d,line[:,e]) for e in range(3)])
    for _ in range(14):line[1:-1]=(line[:-2]+2*line[1:-1]+line[2:])/4
    strands(line,rng,wet=.012,phase=1.9);shaded(first,t,.045,.16,20);m=np.abs(line[:,2]-KNOT[2])<.055;(work/'knot.json').write_text(json.dumps(dict(enters=line[np.argmin(np.abs(line[:,2]))].tolist(),middle=line[m].mean(0).tolist(),points=line[m].tolist())));print('rope',len(vtx)-first,'vertices; the knot at',line[m].mean(0).round(3))
# --- Outside Blender: the camera and the darkroom -----------------------------------------------------------------
def private(centre,size,breeze):
    """A stage of links in which only the pier and the shader are others."""
    preview=Path(os.environ.get('PREVIEW') or root/'work/tmp/kiosk/preview');C=work/'Nematomorpha_Kitchen.bundle/Contents';(C/'Resources/Stage/Pier').mkdir(parents=True,exist_ok=True);shutil.copy2(preview/'KitchenPreview',work);shutil.copy2(preview/'Nematomorpha_Kitchen.bundle/Contents/Info.plist',C)
    def link(a,b):
        if b.is_symlink() or b.is_file():b.unlink()
        b.symlink_to(a)
    for f in stage.iterdir():
        if f.name!='Pier':link(f,C/'Resources/Stage'/f.name)
    for f in (stage/'Pier').iterdir():link(work/f.name if f.name in ('Pier.bin','Pier.json') else f,C/'Resources/Stage/Pier'/f.name)
    m=(stage/'Pier/Lake.metal').read_text()
    def swap(a,b):
        nonlocal m;assert m.count(a)==1,('Lake.metal has changed:',a,m.count(a));m=m.replace(a,b)
    swap('float3 sun() {return normalize(float3(.81,-.33,.60));}','float3 sun() {return normalize(float3(%g,%g,%g));}'%SUN);swap('constant float2 SUNMAP=float2(13.6,9.2);','constant float2 SUNMAP=float2(%g,%g);'%size);swap('float3 q=p-float3(-3.7,3.0,1);','float3 q=p-float3(%g,%g,%g);'%centre)
    # A phone is sharp from here to the far shore, and nothing shows below this surface: it carries the sky and little else.
    swap('    circle=max(circle,2.6*s.performance.w*smoothstep(.75,2.6,d));','    circle=0.;');swap('float fres=.174+.76*pow(1.-saturate(dot(-ray,n)),3.82);','float fres=.50+.48*pow(1.-saturate(dot(-ray,n)),2.4);')
    if breeze:
        # A little air from the lake. Ripples draw the mirror image out and turn most of the surface to the sky, so that nobody takes the
        # reflection of the rope for something down there. Only close to the rope the mirror stays, with small rings round it: it goes into
        # the lake there and does not end above it.
        x,y,_=json.loads((work/'knot.json').read_text())['enters']
        swap('float4 local=mirror.sample(tex,uv+float2(.14*warp.x,.43*warp.y));','''float4 local=0.;
    for(int k=0;k<24;k++) {float a=k*2.39996,r=sqrt((k+.5)/24.);local+=mirror.sample(tex,uv+float2(.14*warp.x,.43*warp.y)+float2(cos(a)*.006,sin(a)*.014)*r)/24.;}''');swap('reflection=local.rgb+reflection*(1.-local.a);','''float2 off=p-float2(%g,%g);off+=.004*(noise(p*60.)-.5);float d=length(off),by=1.-smoothstep(.02,.135,d);
    float2 viewer=normalize(float2(%g,%g));float along=dot(off,viewer),across=abs(dot(off,float2(-viewer.y,viewer.x))+.004*sin(along*95.));
    float hang=(1.-smoothstep(.013,.022,across))*(1.-smoothstep(.03,.19,along))*smoothstep(-.01,.01,along);
    float ring=cos((d-.0165)*6.2832/.0165)*exp(-max(0.,d-.0165)/.034)*smoothstep(.010,.017,d);
    reflection=mix(local.rgb+reflection*(1.-local.a),reflection*(.80+.34*noise(p*float2(21.,34.)+3.*noise(p*9.))),%g*(1.-max(.46*by,.80*hang)));reflection*=1.+.24*ring*(.55+.9*noise(p*38.));'''%(x,y,VIEWS['Knot'][0][0]-x,VIEWS['Knot'][0][1]-y,breeze))
    (C/'Resources/Stage/Pier/Lake.metal').unlink();(C/'Resources/Stage/Pier/Lake.metal').write_text(m)
def expose(name):
    eye,aim,reach,tilt,centre,size=VIEWS[name];private(centre,size,.80 if name=='Knot' else 0);k=.5 if quick else 1.;W=int(3300*k);H=W*2//3;grow=1.13;sheet=work/f'view-{name}.json';sheet.write_text(json.dumps(dict(hour='evening',bare=True,eye=eye,aim=aim,reach=reach*grow)));subprocess.run([str(work/'KitchenPreview'),'--stage',str(sheet),'--still',str(work/f'{name}-%d.png'),'2'],env={**os.environ,'WIDTH':str(W),'HEIGHT':str(H)},check=True,stdout=subprocess.DEVNULL);return work/f'{name}-0.png',grow
def spot(name,point,W,H,grow):
    """Where a place in the world is in the finished picture, in parts of its width and height."""
    eye,aim,reach,tilt,*_=VIEWS[name];e,f=np.array(eye),np.array(aim)-np.array(eye);f/=np.linalg.norm(f);r=np.cross(f,[0,0,1.]);r/=np.linalg.norm(r);u=np.cross(r,f);d=np.array(point)-e;x,y=d@r/(d@f)/reach,d@u/(d@f)/reach;a=math.radians(tilt);x,y=x*cos(a)-y*sin(a),x*sin(a)+y*cos(a);return .5+x/2*H/W,.5-y/2
def develop(name,file,grow):
    """Turned a little, sharpened, a bit of noise and the marks of being saved: what a phone makes of it."""
    from PIL import Image,ImageFilter
    p=Image.open(file).convert('RGB');W,H=p.size;p=p.rotate(VIEWS[name][3],Image.BICUBIC);w,h=W/grow,H/grow;p=p.crop((int((W-w)/2),int((H-h)/2),int((W+w)/2),int((H+h)/2)));size=(1200,800) if quick else (2400,1600);p=p.resize(size,Image.LANCZOS);a=np.asarray(p,float)/255;rng=np.random.default_rng(len(name)*7+ord(name[0]))
    # Its own idea of the light: shadows lifted, the highlights warm.
    l=a@np.array((.25,.65,.10));a=a**.90;a=a*(1+np.array((.050,.012,-.055))*(.4+.9*l[...,None]));a=np.where(a>.86,.86+(1-np.exp(-(a-.86)/.13))*.13,a)
    n=rng.normal(0,1,(*a.shape[:2],1))*.0085+np.dstack([np.asarray(Image.fromarray((rng.normal(0,1,(a.shape[0]//3+1,a.shape[1]//3+1))*40+128).clip(0,255).astype('uint8')).resize(size,Image.BICUBIC),float)/255-.5 for _ in range(3)])*.030;a=a+n*(1.25-.75*l[...,None]);p=Image.fromarray((a.clip(0,1)*255+.5).astype('uint8')).filter(ImageFilter.GaussianBlur(.55)).filter(ImageFilter.UnsharpMask(1.6,85,2));out=Path(os.environ.get('OUT') or stage/'Asking');out.mkdir(parents=True,exist_ok=True);p.save(out/f'{name}.jpg',quality=84,subsampling=2,optimize=True);print(name,p.size,(out/f'{name}.jpg').stat().st_size//1024,'KB');return out,size
def main():
    names=[a for a in sys.argv[1:] if a in VIEWS] or list(VIEWS);work.mkdir(parents=True,exist_ok=True)
    if not os.environ.get('KEEP'):subprocess.run([os.environ.get('BLENDER','/Applications/Blender.app/Contents/MacOS/Blender'),'-b','-t','4','--factory-startup','--python-exit-code','1','--python',__file__],check=True)
    for name in names:
        file,grow=expose(name);out,(W,H)=develop(name,file,grow)
        if name=='Knot':
            k=json.loads((work/'knot.json').read_text());x,y=spot(name,k['middle'],W,H,grow);q=np.array([spot(name,p,W,H,grow) for p in k['points']]);r=float(np.hypot(q[:,0]-x,(q[:,1]-y)*H/W).max())+.022;print('knot',round(x,4),round(y,4),round(r,4));f=out/'Places.json'
            if f.exists():d=json.loads(f.read_text());d['knot']=[round(x,4),round(y,4),round(r,4)];f.write_text(json.dumps(d,indent=1)+'\n')
if __name__=='__main__':
    if 'bpy' in sys.modules:build()
    else:main()
