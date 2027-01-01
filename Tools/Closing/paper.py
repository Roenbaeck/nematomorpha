"""The picture in the paper as the player's phone shows it at the kiosk: Closing/Paper.jpg.

swift build -c release --product KitchenPreview
/usr/bin/python3 Tools/Closing/paper.py work/tmp/paper

At the boathouses the game draws it when the scene is loaded (BoathouseSequence.photograph). This beach has no
boathouses, so here it is a file. The first argument is a folder for what is needed on the way."""
from pathlib import Path
import json,os,subprocess,sys
from PIL import Image
root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
# Place.roadside in Boathouses.swift. The height is that of Boathouse.eye(-6.80, -17.20).
eye=[-6.80,-17.20,2.490]
(out/'paper.json').write_text(json.dumps(dict(hour='still',eye=eye,aim=[1.0,-8.0,1.9],reach=.30,bare=True)))
subprocess.run([root/'.build/release/KitchenPreview','--stage',out/'paper.json','--still',out/'paper%d.png','3,3.01'],
  env=dict(os.environ,WIDTH='900',HEIGHT='600'),check=True,stdout=subprocess.DEVNULL)
Image.open(out/'paper0.png').convert('RGB').resize((510,340),Image.LANCZOS).save(
  root/'Sources/Kitchen/Stage/Closing/Paper.jpg',quality=86,optimize=True)
