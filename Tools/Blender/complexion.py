"""Generate material data in the unposed face's XZ plane, in millimetres.

The maps encode pore slopes and pigmentation, vascularity, brow density,
crease occlusion, fine roots, hair density and lip relief.
"""
import numpy as np
from pathlib import Path
import math
import struct
import zlib
from groom import hairline

N = 1024
pitch = 200 / N
rng = np.random.default_rng(312059)
x, z = np.meshgrid((np.arange(N) + .5) * pitch - 100, 1635 - (np.arange(N) + .5) * pitch)
ax = np.abs(x)

def noise(period):
    # Value noise at a specified physical scale.
    f = np.arange(N) * pitch / period
    k = np.floor(f).astype(int)
    t = f - k
    t = t * t * (3 - 2 * t)
    grid = rng.normal(size=(k[-1]+2, k[-1]+2))
    partial = grid[k] * (1-t[:,None]) + grid[k+1] * t[:,None]
    return partial[:,k] * (1-t) + partial[:,k+1] * t

def gaussian(x, y):
    return np.exp(-x*x-y*y)

def blob(target, u, v, radius, height, aspect=1):
    cx, cy = (u + 100) / pitch - .5, (1635 - v) / pitch - .5
    scale = radius / pitch
    x0 = max(0, int(cx - 2.8*scale))
    x1 = min(N, int(cx + 2.8*scale) + 1)
    y0 = max(0, int(cy - 2.8*scale*aspect))
    y1 = min(N, int(cy + 2.8*scale*aspect) + 1)
    if x0 >= x1 or y0 >= y1:
        return
    target[y0:y1,x0:x1] += height * gaussian(
        (np.arange(x0,x1)-cx) / scale, (np.arange(y0,y1)[:,None]-cy) / (scale*aspect))

def save(name, *channels):
    # Store untagged linear data. Metal loads with sRGB conversion disabled.
    rgb = np.clip(np.stack(channels, axis=-1)*255+.5, 0, 255).astype('u1')
    def chunk(tag, payload):
        return struct.pack('>I',len(payload))+tag+payload+struct.pack('>I',zlib.crc32(tag+payload))
    scanlines = b''.join(b'\0'+row.tobytes() for row in rgb)
    path = Path(__file__).resolve().parents[2] / 'Sources/Kitchen/Stage' / name
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',N,N,8,2,0,0,0))+
                     chunk(b'IDAT',zlib.compress(scanlines,8))+chunk(b'IEND',b''))

def bake():
    cheek = gaussian((ax-39)/27, (z-1524+3*np.sign(x))/14)
    nose = gaussian(ax/15, (z-1516)/11)
    eye = gaussian((ax-29)/21, (z-1547)/11)
    lip = gaussian(x/17, (z-1486)/6)
    flush = .12 + .37*cheek + .48*nose + .23*eye + .22*lip
    flush += noise(7)*.043 + noise(2)*.039 + noise(.6)*.027
    pigment = .72 + .023*noise(13) + .022*noise(3) + .023*noise(.95) + .017*noise(.36)
    relief = noise(.21)*.012 + noise(.49)*.013 + noise(.95)*.011 + noise(2.6)*.009
    # Sparse small depressions, densest on the sides of the nose.
    for _ in range(16500):
        u,v = rng.uniform(-66,66),rng.uniform(1450,1600)
        blob(relief,u,v,rng.uniform(.115,.25),-rng.uniform(.027,.064),rng.uniform(.85,1.6))
    relief *= (.67 + .24*cheek + .44*nose - .28*eye)
    # Slightly clustered freckles across the bridge and outer cheeks.
    for _ in range(510):
        u = rng.normal(36, 16)*rng.choice([-1,1])
        v = rng.normal(1527, 6.7) + .10*abs(u)
        if abs(u)>66 or v>1540: continue
        r = rng.lognormal(-.83,.48)
        blob(pigment,u,v,r,-rng.uniform(.047,.26),rng.uniform(.63,1.37))
    for u,v,r in [(-45,1507,.66),(27,1510,.46),(44,1557,.4),(-16,1573,.48),(48,1528,.56)]:
        blob(pigment,u,v,r,-.34)
        blob(flush,u,v,1.7*r,.10)
    # Crease shadows in skin space. The surface moves with the expression.
    folds = np.zeros_like(x)
    w = noise(.86) * .065
    u = (ax-29.2)/14.8
    for level, slope, width, gain in [(1554.4,-5.7,.58,.52),(1541.3,4.,.42,.25),
                                     (1539.0,3.8,.58,.22),(1536.8,3.1,.56,.11)]:
        crease = z-level-slope*u*u-.65*u-.2*np.sign(x)+w
        mask = np.exp(-(u/1.04)**6)
        folds += gain*gaussian(crease/width,0)*mask
        relief -= gain*.59*gaussian(crease/(1.3*width),0)*mask
    # Faint crow's feet and the fold from the corner of each nostril.
    for slope in [-.48,-.17,.23]:
        crease = z-1546.5-(ax-44)*slope+w
        folds += .18*gaussian((ax-46.5)/4,crease/.4)
    d = ax-14.4-.54*(1509-z)+.007*(1509-z)**2
    folds += .11*gaussian(d/1.5,(z-1504)/8.3)
    relief -= .23*gaussian(d/1.65,(z-1504)/8.3)
    for h in [1579.,1585.]:
        folds += .13*gaussian((z-h-.84*np.sin(x*.13)+w)/.44,x/27)
    # Vertical lip grooves follow the curved vermilion border.
    grooves = x*7.9+noise(1.57)*1.7+.9*np.sin(z*.84)-.023*x*(z-1485)
    relief += lip*(.029*np.sin(grooves)+.026*np.sin(grooves*.55))
    # A softly interrupted vermilion border, with a shallower Cupid's bow.
    along = np.clip(ax/22.4,0,1)
    top=1494.2-6.94*along**1.62-1.42*np.exp(-(ax/3.3)**2)
    bottom=1477.1+8.15*along**1.94
    edge=np.minimum(top-z,z-bottom)+noise(1.4)*.24
    vermilion=(.5+.5*np.tanh(edge/1.3))*np.clip((23.-ax)*.53,0,1)
    pigment += vermilion*(.012*np.sin(grooves)-.043)
    # Two independent brows. Submillimetre strokes start upright at the
    # glabella, then sweep out and down to tapered tails over the temples.
    brows = np.zeros_like(x)
    for sign in (-1,1):
        for j in range(410):
            t = rng.uniform(0,1)
            u = 11 + 37*t + rng.normal(0,.52)
            v = (1559.25 + 3.3*math.sin(3*t) - 2.45*t**3 + sign*.44
                 + rng.normal(0,1.23-.67*t) - rng.uniform(0,1.65))
            sweep = 5.3*math.sin(t*2.7+.15) + 2.3*t + rng.normal(0,.58)
            rise = 3.25-6.1*t + rng.normal(0,.76)
            width = rng.uniform(.071,.17)
            strength = rng.uniform(.23,.66)*(1-.62*t**4)
            for s in np.linspace(0,1,39):
                blob(brows,sign*(u+s*sweep),v+s*rise+2.17*s*(1-s),width,
                     strength*(.92-s*.67))
    gy,gx = np.gradient(relief,pitch)
    save('Complexion.png', .5+gx*1.72, .5+gy*1.72, pigment)
    save('Features.png',flush,1-np.exp(-brows),folds)
    # Shadow, then individual fine hair stubs below the three-dimensional
    # groom. Work in the same millimetre coordinates as the root generator.
    edge=z-hairline(x)+.58*noise(1.1)+.26*noise(.51)
    density=.5+.5*np.tanh((edge-4.1)/3.2)
    stubble=np.zeros_like(x)
    for _ in range(1350):
        u=rng.uniform(-61.,61.)
        v=hairline(u)+rng.normal(1.75,1.8)
        direction=-1 if u<11+rng.normal(0,2.4) else 1
        length=rng.uniform(1.5,6.1)*direction
        rise=rng.uniform(1.1,5.5)-3.4*(u/60.)**6
        slope=rng.uniform(-.6,.6)
        for t in np.linspace(0,1,28):
            blob(stubble,u+length*t*t+slope*t,v+t*rise+1.6*t*(1-t),.13,.22*(1-.66*t))
    save('SkinDetails.png',1-np.exp(-stubble),density,vermilion)
