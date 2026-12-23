"""Use the retained synthetic Elin reference and the offline MLX pipeline."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/Audio'))
from perform import source,cast
sys.path.insert(0,str(source/'Tools/Audio'))
from generate_audition import synthesise
catalog=cast()
lines = {
    'prescription': "They're prescription now.",
    'runup': "Wait, wait. I need a proper run-up!",
    'approval': "Hey! Let me see it before you send it.",
}
catalog['lines'] = [dict(id=k,speaker='elin',text=t,source="Both feet off the ground")
                    for k,t in lines.items()]
out=root/'work/opening/voice'
synthesise(catalog,out,"design",{"elin"},None)
synthesise(catalog,out,"lines",set(sys.argv[1:]),None)
