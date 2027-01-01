"""How high the beach lies where the player and the trailer go, for the game.

Blender -b --factory-startup -P Tools/Closing/land.py

The ground of the beach has bumps of its own, so the game reads a table of it, a quarter of a metre apart."""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True;sys.path.insert(0,str(root/'Tools/Opening'))
from shore import ground
WEST,SOUTH,STEP,ACROSS,UP=-14.,-16.,.25,73,73
rows=[[round(ground(WEST+i*STEP,SOUTH+j*STEP),3) for i in range(ACROSS)] for j in range(UP)]
(root/'Sources/Kitchen/Stage/Closing/Land.json').write_text(json.dumps({'west':WEST,'south':SOUTH,'step':STEP,'across':ACROSS,'heights':[h for r in rows for h in r]},separators=(',',':')))
