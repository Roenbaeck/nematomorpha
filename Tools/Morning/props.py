"""Blender export of the additional meshes for the Saturday walk."""
from pathlib import Path
import json
import sys
sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'Tools/Opening'))
from mesh import *
from shore import ground, place

out = root / 'Sources/Kitchen/Stage/Morning'
rng = random.Random(1601)
u = rng.uniform
blocks = []
start = 0


def group():
    global start
    pts = np.array(vtx[start:])[:, :3]
    first = sum(block['count'] for block in blocks)
    blocks.append(dict(first=first, count=3*len(tri)-first,
                       low=(pts.min(0)-.12).tolist(), high=(pts.max(0)+.12).tolist(), role=0))
    start = len(vtx)


# The first bunch was tied to the post with a shoelace. The rest were left against it.
x, y = -1.08, -2.22
transform(x, y, float(ground(x,y)), .10)
for b in range(3):
    foot = np.array([-.18 + b*.16, .21, .03])
    tie = np.array([-.12 + b*.12, .10, .25 + b*.08])
    for j in range(11):
        flower = tie + [u(-.16,.16),u(-.04,.10),u(.13,.41)]
        pipe([foot + [u(-.05,.05),u(-.04,.04),0],tie,flower], .0024,(.18,.34,.086),PLAIN,5)
        for side in (-1,1):
            leaf = tie + (flower-tie)*u(.06,.68)
            tip = leaf + [side*u(.025,.092),u(.01,.061),u(.02,.105)]
            h = (tip+leaf)*.5
            quad([leaf,h+[.005,0,-.018],tip,h+[-.005,0,.018]],(.18,u(.27,.47),.098))
        shade_ = rng.choice([(.99,.97,.9),(.98,.86,.61),(.89,.36,.33),(.66,.62,.97)])
        for k in range(10):
            a = k*pi*.2
            d = np.array([cos(a),-.46*sin(a),.88*sin(a)])
            n = np.array([sin(a),.46*cos(a),-.88*cos(a)])
            l = u(.023,.036)
            quad([flower, flower+d*l*.66+n*.007, flower+d*l+[0,.006,.003],
                  flower+d*l*.64-n*.007],shade(shade_,u(.78,1.18)))
        ball(flower,(.009,.008,.009),(.91,.52,.06),PLAIN,7,4)
    rod(tie-[0,0,.014],tie+[0,0,.014],.019,(.92,.81,.65),PLAIN,9)
group()

# A step lower than the boards. The landing is shoreward of the white board.
transform(0,0,0)
for i in range(6):
    y = 4.25 + .18*i
    box((-1.445,y,.153),(.913,.172,.07),(.76,.64,.48),LONG,u(0,10))
    for x in [-1.79,-1.10]:
        rod((x,y,.185),(x,y,.191),.007,(.44,.42,.40),METAL,7)
for x in [-1.79,-1.10]:
    box((x,4.7,.062),(.10,1.057,.128),(.27,.218,.14),TIMBER)
    for y in (4.28,5.1):
        rod((x,y,-1.0),(x,y,.108),.069,(.27,.20,.14),TIMBER,12)
group()

# Bread returns, wrapped in brown paper in a blue dairy crate.
place(0,0)
box((.79,.215,1.067),(.61,.38,.085),(.12,.27,.39))
for x in [.495,1.085]:
    for y in (.04,.39):
        box((x,y,1.136),(.026,.026,.22),(.19,.37,.45))
    for z in [1.124,1.17,1.23]:
        box((x,.212,z),(.023,.375,.026),(.15,.31,.43))
for y in (.04,.39):
    for z in [1.124,1.17,1.23]:
        box((.79,y,z),(.61,.017,.024),(.13,.29,.41))
    for x in np.linspace(.55,1.04,9):
        box((x,y,1.164),(.014,.014,.134),(.15,.32,.46))
for i in range(5):
    x = .573+i*.109
    h = u(1.33,1.41)
    box((x,.216,1.189),(.104,.272,.16),(.60,.383,.18))
    ball((x,.221,1.246),(.055,.126,h-1.27),(.81,u(.47,.59),.21),PLAIN,20,12)
    for y in (.16,.215,.27):
        t = np.linspace(-1,1,16)
        scar = np.stack([x+.038*t,y+.016*t,1.246+(h-1.27)*np.sqrt(
            np.maximum(.02,1-(.038*t/.055)**2-((y+.016*t-.221)/.126)**2))],1)
        pipe(scar,.004,(.94,.72,.44),PLAIN,6)
    box((x,.358,1.221),(.062,.005,.041),(.86,.81,.63))
group()

# The very same folded chairs, now behind the counter. Only the frame and fabric,
# without the shadow and footprints originally baked into the sand outside.
pier = out.parent/'Pier'
layout = json.loads((pier/'Pier.json').read_text())
folded = next(b for b in layout['parts'][0]['blocks'] if b.get('prop') == 'folded' and b['role'] == 0)
faces = np.fromfile(pier/'Pier.bin', '<u4', count=folded['count'],
                    offset=48*layout['vertices']+4*folded['first']).reshape(-1, 3)
used, local = np.unique(faces.ravel(), return_inverse=True)
vertices = np.memmap(pier/'Pier.bin', '<f4', mode='r', shape=(layout['vertices'], 12))[used].copy()
vertices[:, :3] += [-1.40, -.27, .14]
tri.extend((len(vtx) + local.reshape(-1, 3)).tolist())
vtx.extend(vertices.tolist())
group()
blocks[-1].update(prop='stored', extra=True)

# Three twisted plies wind over the beam. The last half metre comes apart.
transform(0,0,0)
for j in range(3):
    a = np.linspace(0,2*pi,48)
    pipe(np.stack([-.824+.119*np.cos(a),5.79+j*.032+.006*np.sin(a*2),
                   .223+.172*np.sin(a)],1),.018,(.43,.30,.15),TIMBER,9)
end = np.array([-.976,5.83,-.016])
for j in range(3):
    t = np.linspace(0,1,86)
    a = 38*t+j*2*pi/3
    rope = np.stack([-.927-.049*t+.009*np.sin(a),5.83+.009*np.cos(a),.20-.216*t],1)
    pipe(rope,.009,shade((.56,.375,.18),1-j*.12),TIMBER,7)
for j in range(23):
    length = u(.31,.77)
    t = np.linspace(0,1,61)
    q = j*1.76
    strand = end + np.stack([-length*t+.033*t*np.sin(t*12+q),
        t*(.09*np.sin(q)+.025*np.sin(21*t+q))+.043*np.sin(t*6),
        -.016*t+.010*np.sin(17*t+q)],1)
    pipe(strand,u(.0014,.0038),shade((.50,.285,.113),u(.49,1.36)),17,5)
group()

vertices = np.asarray(vtx,'<f4')
indices = np.asarray(tri,'<u4')
layout = dict(vertices=len(vertices),indices=indices.size,
              parts=[dict(name='shore',first=0,count=blocks[-1]['first'],blocks=blocks[:-1]),
                     dict(name='rope',**{k:blocks[-1][k] for k in ['first','count']},blocks=blocks[-1:])])
(out/'Objects.bin').write_bytes(vertices.tobytes()+indices.tobytes())
(out/'Objects.json').write_text(json.dumps(layout)+'\n')
print(len(vertices),len(indices),blocks)
