"""The far shore of the beach on a white, windless morning: Closing/Shore.png.

/usr/bin/python3 Tools/Closing/sky.py

The shore of the evening, tree by tree, in other light. Its sky was blue and its trees hold almost no blue, which
tells them apart, as in surroundings() in Lake.metal. The new sky is the one that was made for the forest lake,
turned halfway round so that nobody meets the same cloud twice."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,minimum_filter
stage=Path(__file__).resolve().parents[2]/'Sources/Kitchen/Stage'
LINE=1308           # the row of the waterline
def smooth(a,b,x):q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def load(p):return np.asarray(Image.open(stage/p).convert('RGB')).astype(np.float32)/255
c=load('Pier/Panorama.png');w=load('Boathouses/Shore.png')
h,n=c.shape[:2];up=(LINE-np.arange(h))/832.6;up=up[:,None]
# Leaves hold less blue than any piece of that sky. Far ridges are blue as well, but dark and low down.
light=c@np.array([.30,.55,.15],np.float32)
ridge=smooth(.235,.205,up)*smooth(.66,.58,gaussian_filter(light,1.2))
open_=smooth(.34,.52,c[...,2])*(1-ridge)
open_=np.where(up>.52,1.,np.where(up<0,0.,open_))
# The sky of the lake begins above its own trees. Below that its lowest row is drawn down.
clear=int(LINE-832.6*.50)
sky=np.roll(w,n//2,1).copy()
low=gaussian_filter(sky[clear-24:clear].mean(0),(60,0),mode=('wrap','nearest'))
part=smooth(clear-90,clear,np.arange(h))[:,None,None]
sky=sky*(1-part)+low[None]*part
sky=sky*(1+.025*np.clip(up,0,.35)[...,None]/.35-.025)
# Trees in even light: less yellow, softer shade, and the further off the paler.
grey=light[...,None]
tree=(grey+(c-grey)*.62)*np.array([.86,.95,1.02],np.float32)
tree=np.clip(tree,0,1)**.86*.80+np.array([.060,.074,.078],np.float32)
haze=np.array([.735,.765,.775],np.float32)
blue=gaussian_filter(ridge*smooth(-.05,.03,c[...,2]-c[...,1])*(up>.055),2.)
far=.15+.42*blue[...,None]
tree=tree*(1-far)+haze*far
a=open_[...,None]
out=tree*(1-a)+sky*a
# The shore stands on its own reflection. What lies below the line stays as it was painted.
Image.fromarray((np.clip(out,0,1)*255+.5).astype(np.uint8)).save(stage/'Closing/Shore.png',optimize=True)
