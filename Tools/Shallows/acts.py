"""Everybody's performances in scenes 2 and 3, for the game: Stage/Pier/Acts.bin and Acts.json.

    blender --background --python Tools/Shallows/acts.py -- [name ...] [--dry] [--out folder]

Without names every act of both scenes is made anew. A name makes that act alone and keeps the others as they
are in the files: 'elin.climb', or 'elin' or 'johan.*' for several. --dry only prints the numbers.

The acts of scene 2 are in acts_elin.py, acts_tomas.py and acts_others.py beside this file, those of
scene 3 in evening_family.py and evening_others.py in Tools/Evening. Each has

    ACTS = {'elin.climb': (False, climb), 'elin.watch': (True, watch)}

name, whether it loops, and a function without arguments that returns acting.Frames, or the skin
matrices of every frame, 27 of 4 by 4. The guide to making them is at the top of Tools/Cast/acting.py.
"""
import sys;sys.dont_write_bytecode=True
from fnmatch import fnmatch
from importlib import import_module
from pathlib import Path
import time, traceback
here=Path(__file__).resolve().parent
evening=here.parent/'Evening'
sys.path[:0]=[str(here),str(evening),str(here.parent/'Cast')]
import numpy as np
import acting

def frames(who,made,loop):
    """An act as Frames, whichever way it was made."""
    if isinstance(made,acting.Frames):
        if made.who!=who:raise ValueError('made for %s'%made.who)
        if bool(made.loop)!=bool(loop):raise ValueError('settled with wrap=%s, but listed as %s'%(made.loop,'a loop' if loop else 'no loop'))
        return made
    m=np.asarray(made,float);rest=acting.Actor(who).rest
    return acting.Frames(who,m[:,:,:3,:3],np.einsum('fjab,jb->fja',m[:,:,:3,:3],rest)+m[:,:,:3,3],loop,ground=acting.stage())

def main(names,out,dry):
    listed={};broken=[];missing=False
    for part in('acts_elin','acts_tomas','acts_others','evening_family','evening_others'):
        if not any((where/(part+'.py')).exists() for where in(here,evening)):print('no %s.py yet'%part);missing=True;continue
        try:listed.update(import_module(part).ACTS)
        except Exception:traceback.print_exc();broken.append(part)
    wanted=[k for k in listed if not names or any(k==n or k.split('.')[0]==n or fnmatch(k,n) for n in names)]
    if names and not wanted:raise SystemExit('no act is called '+' or '.join(names))
    made={};poor=[];start=time.time()
    for name in wanted:
        loop,act=listed[name]
        try:made[name]=frames(name.split('.')[0],act(),loop)
        except Exception:traceback.print_exc();broken.append(name);continue
        if acting.judge(name,made[name])['notes']:poor.append(name)
    # Acts that nobody makes any more disappear from the files, once everybody's are here.
    if made and not dry:acting.save(made,out,keep=True if missing or broken else set(listed))
    print('%d acts, %.0f s of performance in %.0f s%s'%(len(made),sum(map(len,made.values()))/acting.RATE,time.time()-start,'' if dry else ', saved in %s'%out))
    if poor:print('look at: '+', '.join(poor))
    if broken:raise SystemExit('failed: '+', '.join(broken))

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];out=acting.folder
    if '--out' in args:i=args.index('--out');out=Path(args[i+1]);del args[i:i+2]
    main([a for a in args if a!='--dry'],out,'--dry' in args)
