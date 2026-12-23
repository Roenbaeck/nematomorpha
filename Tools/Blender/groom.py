"""Sweep a parted, damp chestnut groom over the scalp. Guide coordinates in mm."""
import numpy as np


def unit(a):
    return a / np.maximum(1e-10,np.linalg.norm(a,axis=-1,keepdims=True))


def curve(points,t):
    # Uniform Catmull-Rom. End tangents extrapolate from the first/last segment.
    p = np.asarray(points,dtype=float)
    u = t*(len(p)-1)
    i = np.clip(u.astype(int),0,len(p)-2)
    s = (u-i).reshape((-1,)+(1,)*(p.ndim-1))
    controls = np.concatenate([(2*p[0]-p[1])[None],p,(2*p[-1]-p[-2])[None]])
    a,b,c,d = [controls[i+j] for j in range(4)]
    return b+.5*s*(c-a+s*(2*a-5*b+4*c-d+s*(3*(b-c)+d-a)))


def hairline(x):
    """Front edge of the follicles, shared by the skin map and 3D roots."""
    heights = np.interp(x, [-72,-63,-57,-54,-49,-44,-38,-33,-25,-17,-10,-6,0,6,
                           12,17,22,32,39,44,49,53,56,60,64,72],
                        [1530,1550,1565,1575,1583,1587,1592,1595,1598,1599,1599,1598,
                         1598,1597,1598,1598,1599,1598,1595,1592,1586,1582,1576,1563,1550,1530])
    return heights+.63*np.sin(x*.45)+.29*np.cos(x*1.52)


def hair(forehead):
    rng = np.random.default_rng(552)
    strips,faces = [],[]
    first = 0

    def ribbon(path,width,tint,layer=1,cap=False,phase=0,edge=1):
        nonlocal first
        rows,cols,_=path.shape
        tangent=unit(np.gradient(path,axis=0))
        side=unit(np.gradient(path,axis=1))
        normal=unit(np.cross(tangent,side))
        outward=unit((path-[0,-42,1550])/[69,100,123])
        normal *= np.where(np.sum(normal*outward,axis=2,keepdims=True)>0,1,-1)
        if cap:
            normal=unit(normal*.5+outward*.5)
        else:
            normal=unit(normal*.39+outward*.41+[0,-.51,0])
        u=np.linspace(0,1,cols)[None,:]
        v=np.linspace(0,1,rows)[:,None]
        normal=unit(normal + side*((u-.5)*(.13 if cap else .51))[:,:,None])
        data=np.zeros((rows,cols,48))
        data[:,:,:3]=path*.001
        data[:,:,3]=1
        data[:,:,4:7]=normal
        # The hair draw uses the unused facial channels for groom coordinates.
        data[:,:,8]=u*width+phase
        data[:,:,9]=v
        data[:,:,10]=8
        data[:,:,11]=tint
        data[:,:,12:15]=tangent
        data[:,:,16]=u
        data[:,:,17]=layer
        data[:,:,18]=1 if cap else 0
        data[:,:,19]=phase
        data[:,:,20]=edge
        strips.append(data.reshape(-1,48))
        a=np.arange(rows*cols).reshape(rows,cols)[:-1,:-1].ravel()+first
        faces.append(np.column_stack([a,a+1,a+cols,a+1,a+cols+1,a+cols]))
        first+=rows*cols

    def lock(center,radius,tint,phase,layer=1,twist=.26,edge=1):
        t=np.linspace(0,1,len(center))[:,None]
        tangent=unit(np.gradient(center,axis=0))
        # Face-on pieces twist around the guide, fading to fine ends.
        cross=unit(np.cross(tangent,[0,-1.,0]))
        axis=unit(np.cross(cross,tangent))
        phi=twist*np.sin(phase+t*6.7)
        cross=np.cos(phi)*cross+np.sin(phi)*axis
        taper=(.05+.95*np.clip(t*6+.34,0,1))*(1-.98*t**2.5)
        u=np.linspace(-1,1,2 if radius<.7 else 5)[None,:,None]
        sheet=center[:,None,:]+radius*taper[:,None,:]*(cross[:,None,:]*u+.23*(1-u*u)*axis[:,None,:])
        ribbon(sheet,2*radius,tint,layer,False,phase,edge)

    for sign in (-1,1):
        # Guide rows run from the off-centre part over the skull to the nape.
        # The front sections sweep behind the ears. A few have slipped free.
        guides=np.array([
            [[0,-129,1603],[21,-134,1603],[39,-130,1599],[54,-117,1583],[65,-96,1557],[69,-68,1531],[71,-26,1517],[57,16,1504],[28,48,1501]],
            [[0,-127,1616],[21,-132,1615],[45,-123,1607],[59,-111,1590],[71,-87,1564],[75,-51,1545],[69,-7,1523],[54,25,1511],[26,53,1500]],
            [[0,-106,1640],[24,-111,1641],[49,-107,1626],[68,-93,1600],[77,-67,1574],[79,-32,1554],[69,5,1532],[50,37,1513],[24,56,1505]],
            [[0,-67,1661],[26,-76,1658],[52,-77,1639],[72,-62,1611],[81,-39,1582],[78,-8,1562],[62,29,1533],[43,51,1517],[20,60,1507]],
            [[0,-31,1664],[27,-38,1659],[54,-39,1639],[69,-27,1617],[79,-9,1587],[71,17,1560],[55,42,1540],[37,55,1526],[15,63,1513]],
            [[0,8,1650],[28,5,1644],[47,0,1631],[62,9,1613],[64,27,1593],[52,44,1567],[40,55,1548],[30,61,1534],[12,64,1517]],
            [[0,37,1621],[14,38,1613],[23,40,1608],[34,44,1596],[40,49,1577],[37,53,1562],[28,60,1547],[20,61,1535],[8,60,1519]]
        ],dtype=float)
        guides[:,:,0]*=sign
        guides[:,:,0]+=np.array([12,11,8,4,0,-2,-1])[:,None]*[1,.76,.43,.15,0,0,0,0,0]
        if sign==-1:
            guides[0:2,1:5,1]-=[4,5,4,3]
            guides[:3,1:4,2]+=[4,4,-1]
            guides[1:4,1:4,0]-=[2,5,4]
            guides[1:4,1:4,2]+=[3,4,3]
        else:
            guides[0:2,1:4,0]+=[-3,1,1]
            guides[:3,1:4,2]+=[1,4,2]
        guides[:,0,2]-=[1,1,3,3,3,3,1]
        def surface(q,t):
            path=curve(curve(guides,q).swapaxes(0,1),t)
            # The part wanders along the skull. Tuck both banks down
            # together so they don't end in two square corners.
            part=np.exp(-(t[:,None]/.091)**2)
            path[:,:,0]+=part*(.94*np.sin(q*24)+.52*np.cos(q*59)-sign*.58)
            path[:,:,2]+=part*(2.95*np.exp(-(q/.14)**2))
            return path
        def lift(points,h):
            return points + unit(points-[0,-49,1550])*h
        # The base and narrow overlapping sections share strand directions.
        t=np.linspace(0,1,41)
        q=np.linspace(0,1,45)
        ribbon(surface(q,t),195,.73,.6,True,edge=q)
        for k in range(46):
            mid=k/46+rng.uniform(-.007,.007)
            width=rng.uniform(.012,.029)
            q=np.linspace(mid-width,mid+width,6)
            roll=np.sin(np.linspace(0,np.pi,len(q)))[None,:,None]
            phase=rng.uniform(.1,98)
            bulge=(1.1+roll*rng.uniform(.4,2.4))*(.62+.38*np.sin(t*np.pi))[:,None,None]
            h=bulge + .8*np.sin(phase+t[:,None,None]*12)
            patch=lift(surface(q,t),h)
            wave=phase+t[:,None]*11.
            patch[:,:,0]+=sign*1.63*np.cos(wave)
            patch[:,:,1]-=1.36*np.sin(wave)
            patch[:,:,2]+=2.14*np.sin(phase+t[:,None]*13.5)
            patch[:6,:,0]+=np.linspace(1.,0.,6)[:,None]*rng.uniform(-1.6,2.1)*sign
            patch[:3,:,2]-=np.array([3.,1.4,.4])[:,None]
            ribbon(patch,2*width*198,rng.uniform(.72,1.3),1,True,phase,q)
        # Fine flyaways from unevenly distributed roots, parallel to the flow.
        for j in range(164):
            q=rng.uniform(-.024,.71) if j>=34 else rng.uniform(-.027,.023)
            t=np.linspace(rng.uniform(.003,.051),rng.uniform(.34,.85),21)
            phase=rng.uniform(0,70)
            centers=surface(np.array([q]),t)[:,0]
            h=rng.uniform(3.2,9.)*np.sin(np.linspace(-.15,3.54,len(t)))
            centers=lift(centers,h[:,None])
            centers[:,0]+=1.7*np.sin(t*7.+phase)
            lock(centers,rng.uniform(.084,.24),rng.uniform(.68,1.75),phase,.79)
        for j in range(66):
            # Crossing fibres fill in the part and keep both banks unequal.
            q=rng.uniform(-.016,.58)
            t=np.linspace(-.006,rng.uniform(.17,.43),16)
            phase=rng.uniform(0,20)
            centers=surface(np.array([q]),t)[:,0]
            centers[:,0]+=sign*rng.uniform(-3.,2.8)
            h=rng.uniform(3.5,10.)*np.sin(np.linspace(0,4.3,len(t)))
            path=lift(centers,h[:,None])
            lock(path,rng.uniform(.08,.27),rng.uniform(.52,1.65),phase,.88)
        # Short sideburns, ear wisps and tied-back hair in shadow at the neck.
        groups=[
            ([[50,-108,1598],[65,-109,1574],[68,-89,1545],[66,-80,1514],[70,-62,1496]],3.8,5),
            ([[60,-72,1585],[76,-68,1558],[78,-57,1525],[74,-52,1498],[78,-41,1470]],2.1,5),
            ([[49,26,1573],[69,7,1527],[59,15,1490],[51,42,1466],[32,54,1436]],6.,6),
            ([[60,-66,1592],[79,-49,1558],[83,-19,1531],[71,1,1506],[64,-1,1480],[71,7,1450],[59,32,1421]],1.6,4),
            ([[63,-53,1581],[78,-29,1536],[73,-6,1501],[65,11,1472],[70,-8,1438],[62,19,1413]],.51,2),
            ([[57,-104,1592],[69,-117,1574],[69,-104,1547],[62,-102,1517],[68,-91,1485]],1.25,4)]
        if sign==-1:
            groups+=[([[-12,-118,1609],[10,-141,1600],[38,-143,1591],[55,-134,1579],[63,-118,1556],[56,-114,1534]],.85,3),
                     ([[47,-118,1604],[62,-139,1571],[57,-137,1541],[65,-122,1509],[61,-104,1488],[49,-119,1462]],1.14,3),
                     ([[-12,-125,1612],[11,-149,1606],[42,-151,1593],[61,-135,1574],[67,-116,1552],[61,-108,1520]],1.94,3),
                     ([[-1,-122,1611],[30,-157,1591],[56,-143,1572],[57,-139,1549],[69,-114,1520]],.28,1)]
        else:
            groups+=[([[51,-117,1596],[61,-123,1574],[58,-122,1547],[67,-110,1515],[77,-81,1484]],1.83,4),
                     ([[11,-115,1612],[29,-139,1605],[51,-134,1587],[64,-114,1560],[60,-117,1532]],.56,2),
                     ([[60,-105,1584],[74,-112,1550],[65,-122,1523],[60,-109,1496],[74,-94,1468],[65,-70,1442]],.5,2)]
        for guide,r,count in groups:
            knots=np.array(guide,dtype=float)*[sign,1,1]
            for j in range(count+9):
                loose=j>=count
                jitter=rng.normal(size=knots.shape)*(2.3 if loose else 1.0)
                offset=rng.normal(size=3)*[max(.8,.41*r),max(.77,.4*r),4]
                jitter[-1,2]*=3.1
                path=curve(knots+offset+jitter,np.linspace(0,1,24))
                lock(path,rng.uniform(.08,.2) if loose else r*rng.uniform(.45,1.07),
                     rng.uniform(.53,1.12),rng.uniform(0,73),.52 if loose else .86,.58)
    # Comb small groups up and away from individual follicles. The first
    # point is *inside* the actual forehead. Fine short hairs turn back
    # towards the skin, longer hairs disappear amongst the larger locks.
    roots=np.random.default_rng(5913)
    for cluster in range(168):
        x0=roots.uniform(-58,59)
        z0=hairline(x0)+roots.normal(1.05,1.08)
        direction=-1 if x0<11+roots.normal(0,2.4) else 1
        at_side=abs(x0)/57
        length=roots.uniform(8,21)*(1-.36*at_side)
        for j in range(roots.integers(3,8)):
            u=x0+roots.normal(0,.71)
            z=z0+roots.normal(0,.93)
            fine=roots.random()<.24
            if fine: z-=roots.uniform(.6,3.)
            y=forehead(u,z)
            if y is None: continue
            span=direction*length*roots.uniform(.62,1.32)
            h=roots.uniform(6,13)
            rise=(1.-at_side)*5.-at_side**6*9.
            if fine:
                span*=.61
                h*=.54
                rise-=roots.uniform(1.,5.)
            start=np.array([u,y+.33,z])
            guide=np.array([[0,0,0],[.12*span,-1.86,h*.31],
                            [.49*span,-4.-5.*at_side,h*.65+rise*.45],
                            [span,-3.-8.*at_side,rise+h*.76]])
            guide[:,0]+=roots.normal(0,.82)*np.array([0,1,.6,0])
            guide[:,1]*=.53 if fine else roots.uniform(1.1,2.15)
            strand=curve(guide+start,np.linspace(0,1,10))
            lock(strand,roots.uniform(.066,.128) if fine else roots.uniform(.083,.203),
                 roots.uniform(.78,1.86),roots.uniform(0,71),.92,.17,-1 if fine else -.5)
    # Wisps along the transition from the fringe to the temples. The
    # control points keep a curl in silhouette on a downward glance.
    for points in [
        [[2,-119,1600],[-13,-137,1603],[-32,-141,1597],[-52,-132,1582],[-61,-121,1564]],
        [[-14,-120,1599],[-30,-131,1596],[-46,-126,1591],[-57,-120,1574],[-60,-106,1551]],
        [[-38,-111,1590],[-49,-126,1585],[-58,-126,1573],[-61,-123,1556],[-58,-110,1536]],
        [[13,-119,1599],[22,-135,1602],[38,-139,1596],[53,-125,1587],[61,-112,1564]],
        [[37,-111,1598],[48,-126,1591],[56,-128,1575],[54,-114,1555],[62,-104,1534]],
        [[48,-104,1586],[57,-115,1579],[64,-119,1556],[60,-123,1539],[67,-106,1513]],
    ]:
        for j in range(24):
            guides=np.array(points)+roots.normal(size=(5,3))*[1.9,1.4,1.7]
            guides[:,2]+=roots.normal(0,2.)
            if j<3: guides[1:4,2]-=roots.uniform(3,6)
            path=curve(guides,np.linspace(0,1,18))
            lock(path,roots.uniform(.072,.18),roots.uniform(.74,1.6),roots.uniform(0,68),.98,.61,-.58)
    return np.vstack(strips),np.vstack(faces).ravel()
