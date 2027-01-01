"""Geraniums that nobody has watered since Friday, for the hatch, the window sill and the box outside the window. Those of the
opening are balls on sticks, which was enough as long as nobody came nearer than three metres."""
import math, random
from math import sin, cos, pi
import numpy as np
import mesh
from mesh import *
from joinery import *
def leaf(rng,o,face,to,r,c,dry=0.,parts=18):
    """A round leaf with nine scallops, notched where its stalk comes in, with the dark horseshoe that geraniums have. `dry` curls it up
    and turns it brown."""
    face=unit(face);to=unit(np.asarray(to,float)-face*np.dot(to,face));side=np.cross(face,to);t=np.linspace(-pi,pi,parts+1);f=np.array([.0,.34,.55,.66,.88,1.]);T,F=np.meshgrid(t,f);wave=rng.uniform(0,6)
    edge=(1+.055*np.cos(9*T))*(1-.62*np.exp(-((np.abs(T)-pi)/.24)**2));q=r*F*edge;lift=r*((.10+.62*dry)*F**2.2+(.055+.10*dry)*F*np.sin(3*T+wave)+.030*F*np.cos(9*T));pts=np.asarray(o,float)+to*(q*np.cos(T)*(1-.30*dry*F))[...,None]+side*(q*np.sin(T)*(1-.38*dry*F))[...,None]+face*lift[...,None]
    k=np.array([1.02,1.06,.98,.60,1.0,1.10])[:,None,None];brown=np.array((.40,.27,.13))*rng.uniform(.8,1.25);rim=np.clip(dry*1.3+(.55*smooth(.80,1.,F) if dry>.12 else 0),0,1)*np.ones(F.shape);rim=rim[...,None];col=np.array(c)*k*(1+.08*np.cos(9*T)*F)[...,None];mesh.sheet(pts,col*(1-rim)+brown*rim*(.85+.3*F[...,None]),PLAIN,0,flip=True)
def umbel(rng,o,up,r,c,old,count=11):
    """A ball of small flowers with five petals each, some of them over."""
    up=unit(up);s=unit(np.cross(up,[.3,.1,1.]) if abs(up[2])<.9 else np.cross(up,[1.,.2,0]));u=np.cross(up,s);o=np.asarray(o,float)
    for k in range(count):
        h=1-1.25*(k+.5)/count;a=k*2.399+rng.uniform(-.2,.2);w=math.sqrt(max(0,1-h*h));d=unit(up*h+s*w*cos(a)+u*w*sin(a)-[0,0,.10+.25*old]);e=o+d*r*rng.uniform(.82,1.08);gone=rng.random()<old;pipe([o,(o+e)/2+[0,0,.002],e],.0007,(.42,.40,.17),PLAIN,3)
        if gone and rng.random()<.35:ball(e,(.0022,.0022,.0045),(.34,.22,.11),PLAIN,5,4);continue
        p=unit(np.cross(d,[.2,.3,1.]));v=np.cross(d,p);cc=shade(c,rng.uniform(.80,1.15)) if not gone else mix(shade(c,.50),(.30,.17,.09),rng.uniform(.3,.8));l=r*rng.uniform(.52,.62)*(.72 if gone else 1.)
        for m in range(5):
            b=m*2*pi/5+k;g=unit(p*cos(b)+v*sin(b)+d*(.22 if not gone else 1.4));z=np.cross(g,d);q=np.array([[e+g*l*f+z*j*l*wide_+d*(.10*l*f*f+.05*l*j*j) for j in (-1,0,1)] for f,wide_ in ((.04,.05),(.66,.38),(1.05,.20))]);mesh.sheet(q,np.array([shade(cc,f) for f in (.70,1.0,1.05)])[:,None,:]*np.ones((1,3,1)),PLAIN,0,flip=True)
        ball(e+d*.0008,(.0016,.0016,.0016),(.80,.62,.40) if not gone else (.25,.15,.08),PLAIN,5,3)
def geranium(rng,p,high=.20,wide=.13,leaves=26,heads=4,red=(.80,.085,.075),dead=.12,parts=18,flat=1.):
    """One plant from the soil at p. Its stems are woody below and bend outwards. Leaves hang a little, two or three are brown. `flat` makes
    it narrow across, for a box."""
    U=rng.uniform;p=np.asarray(p,float);stems=[];green=((.225,.375,.135),(.255,.415,.150),(.195,.335,.125))
    for k in range(max(4,leaves//5)):
        a=k*2.4+U(-.3,.3);q=U(.35,.85);e=p+[wide*q*cos(a)*flat,wide*q*sin(a),high*U(.50,.86)];m=p+[(e-p)[0]*.30,(e-p)[1]*.30,(e-p)[2]*.55];b=p+[.012*cos(a),.012*sin(a),-.004];line=cord([b,m,e],.0034,(.36,.36,.17),9,6);stems.append((line,a))
        for i in range(4,9,2):rod(line[i]-(line[i]-line[i-1])*.12,line[i]+(line[i]-line[i-1])*.12,.0045,(.40,.36,.19),PLAIN,6)
    for k in range(leaves):
        line,a=stems[k%len(stems)];i=min(8,2+int(7*((k//len(stems)+U(0,.9))/max(1,leaves/len(stems)))));o=line[i];b=a+U(-1.7,1.7);l=U(.030,.060)*(high/.2)**.5;t=o+[l*cos(b)*flat,l*sin(b),l*U(.05,.75)];pipe([o,(o+t)/2+[0,0,.006],t],.0013,(.38,.42,.18),PLAIN,4);out=np.array([cos(b)*flat,sin(b),0.]);dry=1. if k==3 or rng.random()<dead else (U(.14,.30) if rng.random()<.25 else 0.);sag=U(.15,.55)+.9*dry
        r=U(.021,.037)*(high/.2)**.4*(.80 if dry>.5 else 1.);leaf(rng,t,unit([out[0]*.45+U(-.2,.2),out[1]*.45+U(-.2,.2),1.-.35*dry]),unit(out+[0,0,-sag]),r,shade(rng.choice(green),U(.85,1.15)),dry,parts)
    for k in range(heads):
        a=k*2.1+U(-.4,.4);line=stems[(k*2)%len(stems)][0];o=line[7];e=p+[wide*U(.15,.75)*cos(a)*flat,wide*U(.15,.75)*sin(a),high*U(1.0,1.28)];pipe([o,(o+e)/2+[.006*cos(a),.006*sin(a),.008],e],.0017,(.38,.40,.18),PLAIN,5);umbel(rng,e,[.25*cos(a),.25*sin(a),1.],U(.020,.026)*(high/.2)**.3,red,(.25,.75,.40,.55)[k%4])
def pot(rng,p,r=.072,h=.108):
    """An earthenware pot with a rolled rim, white with lime where it has dried, on its saucer."""
    clay=(.60,.315,.205);x,y,z=p;turned((x,y,z),(0,0,1),((0,r*.80),(.004,r*.98),(.016,r*1.08),(.020,r*1.08),(.019,r*1.03),(.006,r*.92),(.006,0)),shade(clay,.86),PLAIN,30,[shade(clay,.8)]*4+[shade(clay,.62)]*3);first=len(vtx)
    turned((x,y,z+.006),(0,0,1),((0,r*.66),(.003,r*.70),(h*.74,r*.93),(h*.745,r*1.02),(h*.76,r*1.05),(h*.97,r*1.07),(h,r*1.045),(h*.985,r*.98),(h*.86,r*.94),(h*.855,0)),clay,PLAIN,34,[clay]*8+[(.13,.105,.085)]*2)
    def lime(q,n):k=.55*smooth(.35,.62,fbm(q[:,0]*14+x*9,q[:,1]*14,q[:,2]*20,5))*np.exp(-((q[:,2]-z-.045)/.035)**2)+.25*smooth(.5,.7,noise(q[:,0]*60,q[:,1]*60,q[:,2]*60,6));return (.80,.72,.62),k*(q[:,2]<z+h*.98)
    tinted(first,lime);return np.array((x,y,z+.006+h*.86))
def build(rng):
    """In the kiosk's axes: by the hatch, dead on the sill, and five in the box outside, where there was dew at least. Maj stands at that window
    for a while, so those are as fine as the others."""
    r=random.Random(301);top=pot(r,(1.18,.30,1.0212));geranium(r,top,.205,.135,34,5,dead=.10);U=r.uniform
    # What has dropped.
    for _ in range(11):
        a,d=U(0,6.3),U(.09,.19);x,y=1.18+d*cos(a),.30+d*sin(a)
        if y>.44:continue
        q=np.array([[(x+.0045*i*cos(a)-.004*j*sin(a),y+.0045*i*sin(a)+.004*j*cos(a),1.0222+.0010*i*i) for i in (-1,0,1)] for j in (-1,1)]);mesh.sheet(q,shade((.62,.09,.07),U(.5,1.1)),PLAIN,0,flip=np.cross(q[0,2]-q[0,0],q[1,0]-q[0,0])[2]<0)
    r=random.Random(302);top=pot(r,(-1.985,-2.165,1.050),.052,.084);geranium(r,top,.150,.075,15,1,(.42,.09,.07),dead=.80,parts=14)
    # The box: soil with a crust, then the plants, narrow across so that they stay off the glass.
    X,Y=np.meshgrid(np.linspace(-2.345,-2.218,6),np.linspace(-2.255,-1.385,34));grid(np.stack([X,Y,.972+.010*fbm(X*16,Y*16,0,7)],-1),np.broadcast_to([0,0,1.],(34,6,3)).copy(),np.array((.17,.135,.105))*(.8+.5*noise(X*70,Y*70,0,8))[...,None],PLAIN)
    r=random.Random(303)
    for i,(y,red) in enumerate(((-2.13,(.80,.085,.075)),(-1.95,(.84,.25,.30)),(-1.76,(.80,.085,.075)),(-1.59,(.80,.10,.085)),(-1.46,(.84,.25,.30)))):geranium(r,(-2.285+r.uniform(-.008,.008),y,.975),r.uniform(.165,.215),.115,18,3,red,dead=.17,parts=18,flat=.48)
