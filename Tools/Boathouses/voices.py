"""Cast, record and finish the lines at the boathouses, offline, in the same way as those of the scenes before.

The steps and the measurements come from Tools/Shallows/voices.py and Tools/Evening/voices.py. Elin and
"you" keep their voices. Here are Nils, how he and Elin call in still air, and what the lake, the gap
and the shed do to a voice. The words are read from the table "Lines" in README.md. Change them there.

    python voices.py audition [n ...]   tries at Nils, seed by seed, in work/tmp/boathouses/voice/auditions
    python voices.py design             his reference, nils.wav and nils.json beside this file
    python voices.py takes [id ...]     styles and takes, in work/tmp/boathouses/voice
    python voices.py check [id ...]     what each take says and how it is said
    python voices.py stress [id ...]    which words of a take carry the weight
    python voices.py pack [id ...]      the chosen takes, to Stage/Boathouses with Lines.json
    python voices.py lips               Lips.json, sound by sound, with Tools/Near/lips.py
"""
from pathlib import Path
import importlib.util,json,os,re,shutil,subprocess,sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
work=root/'work/tmp/boathouses/voice';stage=root/'Sources/Kitchen/Stage/Boathouses'
(work/'tmp').mkdir(parents=True,exist_ok=True)
for name in ('TMPDIR','NUMBA_CACHE_DIR','MPLCONFIGDIR','XDG_CACHE_HOME'):os.environ[name]=str(work/'tmp')
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import numpy as np

def beside(name,path):
    spec=importlib.util.spec_from_file_location(name,root/path);it=importlib.util.module_from_spec(spec);spec.loader.exec_module(it);return it

NILS="A Swedish man in his mid sixties who has worked outdoors all his life. A low, warm, slightly hoarse bass voice with a little gravel in it, soft at the edges. He speaks natural British English with a light Swedish inflection. "
END=" Everyday and unpolished. Natural restrained film acting, not reading, not announcing. Close dry recording, no background."
ELIN="A woman of twenty eight with a light, slightly airy voice, natural British English with a light northern European inflection, "
YOU="A man in his early thirties with a warm low voice, natural British English with a light Scandinavian inflection, "
# Picked from 36 tries, three wordings with twelve seeds each: every word is there, the voice lies at 100 Hz, moves
# as talk does, is rougher than most and clearly somebody else than "you" and the people on the beach.
NEW=dict(nils=dict(seed=90306,
    reference_text="I've had this place since my father gave it up. The doors stick in the spring, and then they stick again in the autumn. You get used to it.",
    direction="A Swedish man in his mid sixties who has worked outdoors all his life. A low, warm, slightly hoarse bass voice with a little gravel in it, soft at the edges. He speaks natural British English with a light Swedish inflection, slowly and drily, as if there was plenty of time, to two young people outside his boathouse. Ordinary speaking volume."+END))

# How a line may be acted: (words, seed, temperature, direction) for the design model. The first four
# belong to the evening and are taken from there, sound and all.
STYLES=dict(
    nilslow=("It's stuck, I think. I've got hold of this side.",90200,.75,NILS+"He stands alone in a quiet place by a still lake and says something to somebody he has heard nearby. He does not raise his voice, there is no need to. Low, calm, clear, close, unhurried."+END),
    nilsdry=("Well, I heard every word of that. You needn't have shouted.",90300,.75,NILS+"A little out of breath, he has just come out of his boathouse and finds two young people there. Dry, quietly amused, a smile in the voice that he does not make anything of. Ordinary volume."+END),
    nilsheavy=("Wait. Wait a bit. I've got hold of it, just move your foot.",90400,.75,NILS+"He is holding up the back of a heavy trailer with both arms while he speaks. Strained, short of breath, the voice pressed, but calm and practical. No shouting."+END),
    nilstells=("They were here until late, I heard. I only saw the tracks this morning.",90500,.75,NILS+"He looks at the ground while he tells two young people about something sad that happened here yesterday to somebody he did not know. Plain, sober, low, no drama."+END),
    elincalls=("I'm round the back! Come and have a look!",91100,.8,ELIN+"calling to her brother round the corner of a wooden shed on a still morning, twenty five metres away. Relaxed and friendly, a clear raised voice, not frightened, not screaming, outdoors, not theatrical. Dry recording, no background."),
    elincalls2=("I'm round the back! Come and have a look!",91204,.8,ELIN+"calling to her brother round the corner of a wooden shed on a still morning, twenty five metres away. Relaxed and friendly, a clear raised voice, not frightened, not screaming, outdoors, not theatrical. Dry recording, no background."),
    elinworks=("It won't come. Wait. Hold it there a second.",91300,.75,ELIN+"pulling at a heavy wooden door together with her brother on an ordinary morning. Practical, a little short of breath, concentrated on the door. Everyday talk, ordinary quiet volume."+END),
    elinguides=("Mind the post! Slowly. Slowly.",91400,.75,ELIN+"directing somebody who walks backwards with a trailer five metres away and is about to hit a doorpost. Quick and a little urgent, slightly raised voice, not shouting, practical, everyday. Dry recording, no background."),
    # Calling without becoming somebody else: in the styles above the voice climbs until it is not Elin's or "yours".
    # Picked from 28 tries by how much of the speaker is left.
    elinround=("I'm round the back. Come and have a look at this.",92000,.75,ELIN+"speaking up so that her brother hears her from the other side of a shed. Louder than talking but only just, unhurried, friendly, low pitch, not shrill. Everyday, not theatrical. Dry recording, no background."),
    elinround2=("I'm round the back. Come and have a look at this.",92003,.75,ELIN+"speaking up so that her brother hears her from the other side of a shed. Louder than talking but only just, unhurried, friendly, low pitch, not shrill. Everyday, not theatrical. Dry recording, no background."),
    youround=("Hello? I can't see you. Are you round the back?",92006,.75,YOU+"speaking up so that his sister hears him from the other side of a shed. Louder than talking but only just, low pitch, friendly. Everyday, not theatrical. Dry recording, no background."),
    youacross=("Hello? I can hear you. Which side are you on?",92000,.75,YOU+"calling out over a small still lake to a stranger he can hear but not see. A raised voice, not shouting, low pitch, calm, a little puzzled. Everyday, not theatrical. Dry recording, no background."))

# What the model reads if that differs, and {style: number of takes}. '' is the reference itself.
LINES=dict(
    bluedoors=(None,{'':6}),allred=(None,{'':8}),trailer=(None,{'':6}),
    hand=(None,{'nilslow':8,'':5}),where=(None,{'youround':8,'youacross':6,'youcall':6,'youcall2':4}),
    thisside=(None,{'nilslow':10,'':6}),thisside2=(None,{'nilslow':10,'':6}),
    callelin=("Eelin? Where are you?",{'youround':6,'youacross':6,'youcall':8,'youcall2':4}),bythedoors=(None,{'elinround':8,'elinround2':8,'elincalls':8,'elincalls2':6}),
    stuck=(None,{'elinworks':6,'':3}),other=(None,{'elinworks':6,'':3}),lift=(None,{'elinworks':6,'':3}),
    perfectly=(None,{'nilsdry':8,'':4}),lake=(None,{'':7}),carries=(None,{'nilsdry':8,'':4}),
    rightthere=(None,{'':6,'yougentle':4}),outsides=(None,{'nilsdry':6,'':4}),thatend=(None,{'nilsdry':4,'':6}),
    left=(None,{'elinguides':10,'elinworks':6,'':4}),
    oar=(None,{'nilsheavy':10,'':2}),thatsit=(None,{'nilsheavy':4,'nilsdry':6,'':4}),
    clear=(None,{'nilstells':8,'':4}),what=(None,{'':8}),wasnt=(None,{'nilstells':8,'':4}),
    sent=(None,{'':6,'elinkind':3}),lakeend=(None,{'':6,'nilsdry':4}),giveahand=(None,{'':6,'elinworks':3}),
    coming=(None,{'elinround':8,'elinround2':8,'elincalls':8,'elincalls2':6}),otherway=(None,{'elinround':8,'elinround2':8,'elincalls':8,'elincalls2':6}))
# Picked from the measurements and transcripts of `check` and `stress`: all words, no click, an end that rings out,
# the stress where the sense wants it, and of those the one that is most like the reference. A line without an entry
# gets the first take of its first style.
CHOSEN=dict(bluedoors='you-6',allred='elin-6',trailer='elin-1',hand='nils-1',thisside='nils-5',thisside2='nils-5',
    stuck='elin-1',other='elin-1',lift='elin-3',perfectly='nils-4',lake='elin-1',carries='nilsdry-6',rightthere='you-3',
    outsides='nilsdry-4',thatend='nils-6',left='elinguides-3',oar='nilsheavy-5',thatsit='nilsdry-6',clear='nilstells-7',
    what='you-8',wasnt='nils-2',sent='elin-2',lakeend='nils-6',giveahand='elin-1',
    where='youcall2-2',callelin='youcall2-3',bythedoors='elinround-4',coming='elinround-3',otherway='elinround-2')

def script():
    """key: (who, words), in the order of the table."""
    lines={m[1]:(m[2],m[3]) for m in re.finditer(r'^\| `(\w+)` \| (you|elin|nils) \| (.+?) \| .*\|$',(here/'README.md').read_text(),re.M)}
    if list(lines)!=list(LINES):raise ValueError('The script has other lines: '+str(set(lines)^set(LINES)))
    return lines
def studio():
    """The recording tools of the scenes before, set to this one."""
    dusk=beside('dusk','Tools/Evening/voices.py');old=dusk.old;said=script()
    old.work=dusk.work=work;old.stage=dusk.stage=stage;old.AFTER={};old.NEW=NEW
    old.LINES=dusk.LINES={k:(*said[k],read,styles) for k,(read,styles) in LINES.items()}
    old.CHOSEN=dusk.CHOSEN={k:k+'-'+CHOSEN.get(k,next(iter(LINES[k][1])) or said[k][0])+('' if k in CHOSEN else '-1') for k in LINES}
    old.STYLES={**dusk.STYLES,**STYLES}
    # Everybody's print in one folder. Nils's lies beside this file.
    old.cast=work/'cast';old.cast.mkdir(exist_ok=True)
    for p in [*sorted((root/'Tools/Audio/voices').iterdir()),here/'nils.wav',here/'nils.json']:
        if p.exists() and p.suffix in ('.wav','.json'):shutil.copyfile(p,old.cast/p.name)
    (work/'styles').mkdir(exist_ok=True)
    for style in {s for _,styles in LINES.values() for s in styles if s}-set(STYLES):
        for kind in ('.wav','.json'):
            p=root/'work/evening/voice/styles'/(style+kind)
            if p.exists() and not (work/'styles'/p.name).exists():shutil.copyfile(p,work/'styles'/p.name)
    return dusk,old

def audition(*seeds):
    """Other seeds for Nils, to choose from."""
    _,old=studio()                                      # first, so that the models are looked for where they are
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    model=load_model(old.model_path(dict(models=old.models),'design'));v=NEW['nils']
    for seed in map(int,seeds):
        path=work/'auditions'/f'nils-{seed}.wav'
        if path.exists():continue
        mx.random.seed(seed);old.write(path,list(model.generate_voice_design(text=v['reference_text'],instruct=v['direction'],language='English',temperature=.7,top_p=.95,top_k=50,repetition_penalty=1.05,max_tokens=700)),
            dict(text=v['reference_text'],read=v['reference_text'],voice='nils',seed=seed,direction=v['direction']));mx.clear_cache()
def design():
    _,old=studio();old.design()
    for kind in ('.wav','.json'):
        if not (here/('nils'+kind)).exists():shutil.copyfile(old.cast/('nils'+kind),here/('nils'+kind))

def rough(x,old):
    """How much of the voiced sound repeats itself from one period to the next, in dB. A gravelly voice has less."""
    out=[]
    for a in old.rows(x,1920,480):
        if np.sqrt(np.mean(a*a))<.02:continue
        a=(a-a.mean())*np.hanning(len(a));w=np.hanning(len(a));c=np.fft.irfft(abs(np.fft.rfft(a,4096))**2);v=np.fft.irfft(abs(np.fft.rfft(w,4096))**2);r=(c/c[0])/(v/v[0]+1e-9);r=r[60:369].max()
        if r>.5:out.append(10*np.log10(min(r,.9999)/(1-min(r,.9999))))
    return round(float(np.median(out)),1) if out else 0.
def ticks(x):
    """The hardest single jolt of the wave against the 10 ms around it. A click stands far above speech."""
    j=abs(np.diff(x,3));n=240;near=np.sqrt(np.convolve(j*j,np.ones(n)/n,'same'))+1e-5;i=int(np.argmax(j/near));return round(float(j[i]/near[i]),1),round(i/24000,2)
def check(*only):
    """As old.check, but with one model in memory at a time, and two more questions: is it the same voice
    from beginning to end, and is there a click?"""
    dusk,old=studio();import gc,soundfile as sf
    book=work/'check.json';seen=json.loads(book.read_text()) if book.exists() else {}
    files=[*sorted((work/'takes').glob('*.wav')),*sorted((work/'auditions').glob('*.wav')),*sorted((work/'styles').glob('*.wav'))]
    fresh=[p for p in files if seen.get(p.stem,{}).get('sha256')!=old.digest(p)];people=sorted(p.stem for p in old.cast.glob('*.wav'))
    if fresh:
        import mlx.core as mx
        from mlx_audio.stt import load
        from mlx_audio.tts.utils import load_model
        hub=old.studio/'.build/voice-audition/hf-cache/hub';ear=load(next((hub/'models--mlx-community--whisper-large-v3-turbo-asr-fp16/snapshots').iterdir()))
        for p in fresh:
            info=json.loads(p.with_suffix('.json').read_text());said=ear.generate(str(p),language='en',temperature=0.,return_timestamps=False,verbose=False).text.strip()
            seen[p.stem]=dict(sha256=old.digest(p),said=said,wrong=old.word_errors(info['text'],said)['word_edits'])
        del ear;gc.collect();mx.clear_cache();model=load_model(old.model_path(dict(models=old.models),'lines'))
        prints=lambda x:np.array(model.extract_speaker_embedding(mx.array(np.asarray(x,'float32')))).reshape(-1).astype(float).round(4).tolist()
        for p in fresh:
            x=sf.read(p)[0];l,on=old.level(x);i=np.flatnonzero(on)*240;mid=(i[0]+i[-1])//2;r=seen[p.stem]
            r.update(old.measure(x),print=prints(x),rough=rough(x,old),tick=ticks(x),ends=float(round(l[-3:].max()-l.max())))
            r['halves']=[prints(x[i[0]:mid]),prints(x[mid:i[-1]])] if i[-1]-i[0]>1.6*old.hz else None
        for who in people:seen['='+who]=dict(print=prints(sf.read(old.cast/(who+'.wav'))[0]))
        old.save_json(book,seen);del model;gc.collect();mx.clear_cache()
    mean=np.mean([seen['='+w]['print'] for w in people],0)
    def like(a,b):a,b=np.array(a)-mean,np.array(b)-mean;return float(a@b/np.linalg.norm(a)/np.linalg.norm(b))
    for p in files:
        key,*_=p.stem.split('-');r=seen[p.stem]
        if only and key not in only and p.parent.name not in only:continue
        if not only and p.parent.name!='takes':continue
        who=json.loads(p.with_suffix('.json').read_text()).get('voice');close=sorted(((like(r['print'],seen['='+w]['print']),w) for w in people),reverse=True)
        m=dusk.manner(sf.read(p)[0],json.loads(p.with_suffix('.json').read_text())['text']);own=next((c for c,w in close if w==who),0)
        same=' halves %+.2f'%like(*r['halves']) if r['halves'] else ''
        print(f"{'*' if old.CHOSEN.get(key)==p.stem else ' '}{p.stem:22s} {r['seconds']:5.2f}s {r['level']:6.1f}dB pitch {r['pitch']:3d}-{r['high']:3d} moves {m['moves']} pace {m['pace']:.1f} effort {r['effort']:5.1f} rough {r['rough']:4.1f} gap {r['gap']:.2f} tail {r['tail']:.2f} ends {r['ends']:.0f} floor {m['floor']} tick {r['tick'][0]}@{r['tick'][1]} like {own:+.2f} (next {[w+' %+.2f'%c for c,w in close if w!=who][0]}){same} WRONG {r['wrong']} {r['said']}",flush=True)

def stress(*only):
    """Where the weight lies: for every word of every take how long it is, how far below the loudest word in dB,
    and how many semitones above the middle of the take. A finger that points at the wrong word shows here."""
    dusk,old=studio();import soundfile as sf
    tool=beside('lips_tool','Tools/Near/lips.py');ear=tool.EAR.replace('[(p.start, p.name) for word in ear.get_alignment() for p in word if p.duration]','[(w.name, w.start, w.duration) for w in ear.get_alignment()]')
    for p in sorted((work/'takes').glob('*.wav')):
        key=p.stem.split('-')[0]
        if only and key not in only and p.stem not in only:continue
        x=sf.read(p)[0];words=re.sub(r"[^a-z' ]",' ',LINES[key][0].lower().replace('’',"'") if LINES[key][0] else old.LINES[key][1].lower().replace('’',"'")).replace('eelin','ellen').split()
        low=(np.clip(old.resample_poly(x,2,3),-1,1)*24000).astype('<i2').tobytes();got=subprocess.run([tool.PYTHON,'-c',ear,str(root/'work/alignment'),' '.join(words)],input=low,capture_output=True)
        if got.returncode:print(p.stem,'could not be aligned');continue
        l,_=old.level(x);mid=np.median(old.tone(x));row=[]
        for name,start,length in json.loads(got.stdout):
            if name.startswith('<') or name=='<sil>' or length<2:continue
            y=x[int(start*240):int((start+length)*240)+1024];t=old.tone(y) if len(y)>3000 else np.array([mid]);row.append((name.split('(')[0],length*10,l[start:start+length].max(),12*np.log2(np.median(t)/mid) if len(t) and np.median(t)>1 else 0))
        top=max(r[2] for r in row) if row else 0;print(f"{p.stem:22s} "+'  '.join(f'{n} {d}/{v-top:.0f}/{q:+.0f}' for n,d,v,q in row),flush=True)

# The place. The air stands still, so a voice keeps its edges a long way. There is little to send it back:
# the shore on the other side, the walls of a gap 1.6 m wide, a shed with two open ends.
SHORE,SPEED=120,343
def tail(length,rise,fall,lo,hi,seed,old):
    """A diffuse answer, another in each ear, with the strength of one."""
    n=int(length*old.hz);t=np.arange(n)/old.hz;out=[]
    for ch in (0,1):
        r=np.random.default_rng(seed+ch).normal(size=n)*np.minimum(1,t/rise)*np.exp(-t/fall);r=old.sosfilt(old.butter(2,[lo,hi],fs=old.hz,output='sos',btype='bandpass'),r);out.append(r/np.sqrt(np.sum(r*r)))
    return np.stack(out,1)
def answer(x,h,late,gain,pan,old):
    """`x` sent back by `h` after `late` seconds, from the side `pan`."""
    y=np.stack([old.fftconvolve(x,h[:,c]) for c in (0,1)],1)[:max(0,len(x)-int(late*old.hz))];out=np.zeros((len(x),2));out[len(x)-len(y):]=y*gain*np.sqrt([1-pan,1+pan]);return out
def two(x,pan=0):return x[:,None]*np.sqrt([1-pan,1+pan])
def nowhere(x,old,turn=1.25,seed=11):
    """The same in both ears, but never quite in step, so that nothing tells where it is. The two are at most
    `turn` radians apart. Added together in the loudspeaker of a phone they are still one voice."""
    n=len(x);f=np.fft.rfftfreq(2*n,1/old.hz);r=np.random.default_rng(seed);at=np.concatenate(([0],np.cumsum(r.uniform(140,330,70))));p=np.interp(f,at,r.uniform(-1,1,len(at)));k=max(3,int(80/f[1]))|1
    p=np.convolve(np.pad(p,k//2,'edge'),np.hanning(k)/np.hanning(k).sum(),'valid');p*=turn/2/np.percentile(abs(p),98);X=np.fft.rfft(x,2*n);return np.stack([np.fft.irfft(X*np.exp(s*1j*p),2*n)[:n] for s in (1,-1)],1)
def still(x,metres,old):
    """Outdoors without wind. Less comes back than on the beach, where trees stood close around."""
    if metres:x=old.shelf(x,4200,-.22*metres)
    return two(x)+answer(x,tail(.3,.004,.05,350,2600,3,old),.047,.010+.004*metres,0,old)
def water(x,old):
    """Over the lake. Clear, thin and close, and .7 s later a short bright answer from the wood on the other side."""
    x=old.sosfilt(old.butter(2,185,fs=old.hz,output='sos',btype='highpass'),x);x=old.bell(old.shelf(x,3000,1.8),420,.8,-1.5)
    back=answer(x,tail(.26,.022,.045,1100,5200,21,old),2*SHORE/SPEED,.13,-.45,old)
    return nowhere(x,old)+back
def gap(x,old):
    """The same between two walls of boards, to the right. A few answers, each from the other wall."""
    x=old.sosfilt(old.butter(2,150,fs=old.hz,output='sos',btype='highpass'),x);x=old.shelf(x,3000,.8);y=nowhere(x,old,.8)*np.sqrt([1-.42,1+.42]);wall=old.sosfilt(old.butter(1,[320,3600],fs=old.hz,output='sos',btype='bandpass'),x)
    for k,g in enumerate((.34,.25,.18,.12,.08),1):y+=answer(wall,np.ones((1,2)),k*1.6/SPEED*(1+.03*k),g,.42+.4*(-1)**k,old)
    return y+answer(x,tail(.26,.022,.045,1100,5200,21,old),2*SHORE/SPEED-.02,.075,-.45,old)
def roofs(x,old):
    """From behind the sheds. What bends over the roofs has lost its top, and the wood by the road answers."""
    x=old.sosfilt(old.butter(1,170,fs=old.hz,output='sos',btype='highpass'),x);low=old.sosfilt(old.butter(1,2500,fs=old.hz,output='sos'),x);y=.75*low+.25*old.shelf(x,3000,-7)
    return two(y,.30)+answer(low,tail(.07,.006,.016,250,2400,31,old),.011,.17,.30,old)+answer(low,tail(.5,.03,.09,300,2200,41,old),.13,.105,.1,old)
def shed(x,wet,old):
    """Boards on three sides, close by."""
    h=tail(.26,.002,.042,220,3600,51,old)*.8
    for at,g in [(.0047,.42),(.0079,-.30),(.0113,.27),(.0171,-.20),(.0236,.14)]:
        for c in (0,1):h[int((at+.0009*c)*old.hz),c]+=g
    return two(x)+answer(x,h,.002,.30*wet,0,old)
def both(x,old):
    """From inside the shed, whose doors stand open on both sides: a little boxed in from the right, and a
    moment later clear from the lake."""
    box=old.sosfilt(old.butter(1,3400,fs=old.hz,output='sos'),x);box=shed(box,1.25,old)*np.sqrt([1-.38,1+.38]);out=water(x,old)*np.sqrt([1+.3,1-.3]);k=int(.062*old.hz);late=np.zeros_like(out);late[k:]=out[:-k]
    return box*.80+late*.50
# Where each line is said: metres in the open, how much of the shed is heard, or one of the places above.
PLACE=dict(bluedoors=0,allred=1.6,trailer=2,hand=water,where=0,thisside=water,thisside2=gap,callelin=0,bythedoors=roofs,stuck=1.3,other=1.3,lift=1.3,
    perfectly=('shed',.35),lake=('shed',.12),carries=('shed',.35),rightthere=('shed',.8),outsides=('shed',.9),thatend=('shed',1),left=5,oar=('shed',1),thatsit=('shed',.6),
    clear=1.6,what=0,wasnt=1.6,sent=1.6,lakeend=1.8,giveahand=2,coming=both,otherway=both)
# Loudness, between the evening (-12.8, quiet lines -14.5, calls -11.6) and the pool (-14.7 and -16).
PLAIN,CALL,LOW,AWAY=-13.8,-12.8,-15.3,-15
LEVEL=dict(where=CALL,callelin=CALL,hand=-14.6,thisside=-14.6,thisside2=-14,bythedoors=AWAY,coming=AWAY,otherway=AWAY,rightthere=LOW,sent=LOW,giveahand=LOW,bluedoors=-14.4)

def pack(*only):
    """Finish the chosen takes, in the order of the script."""
    dusk,old=studio();import soundfile as sf
    book=stage/'Lines.json';out=json.loads(book.read_text()) if only and book.exists() else {};stage.mkdir(parents=True,exist_ok=True);(work/'lines').mkdir(exist_ok=True)
    for key,(who,words) in script().items():
        if only and key not in only:continue
        # The disk of a Mac takes `Oar` and `oar` as one file, an iPhone does not.
        for p in stage.glob('*.m4a'):
            if p.stem!=key and p.stem.lower()==key.lower():raise ValueError(f'{p.name} is in the way of {key}.m4a')
        take=old.CHOSEN[key];x=dusk.enter(old.trim(dusk.spread(sf.read(work/'takes'/(take+'.wav'))[0])));place=PLACE[key];want=LEVEL.get(key,PLAIN)
        # Room at the end for what comes back.
        ring=.95 if place in (water,gap,both) else .42 if place is roofs else .10 if isinstance(place,tuple) else 0;x=np.concatenate((x,np.zeros(int(ring*old.hz))))
        y=place(x,old) if callable(place) else shed(x,place[1],old) if isinstance(place,tuple) else still(x,place,old)
        n=int(.07*old.hz);y[-n:]*=np.linspace(1,0,n)[:,None];full=y*10**((want-old.loudness(y.mean(1)))/20)
        for _ in range(5):y=old.limit(y*10**((want-old.loudness(y.mean(1)))/20))
        held=20*np.log10(abs(full).max()/abs(y).max());wav=work/'lines'/(key+'.wav');sf.write(wav,y,old.hz,subtype='FLOAT');old.save_json(wav.with_suffix('.json'),dict(text=words,take=take))
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(wav),'-c:a','alac','-sample_fmt','s16p','-map_metadata','-1',str(stage/(key+'.m4a'))],check=True)
        # The mouth follows the voice, not its answer.
        x=x*10**((want-old.loudness(x))/20);sf.write(work/'lines'/(key+'-voice.wav'),x,old.hz,subtype='FLOAT')
        out[key]=dict(who=who,text=words,seconds=round(len(y)/old.hz,3),mouth=old.lips(x))
        print(f"{key:10s} {take:24s} {len(y)/old.hz:5.2f} s  {old.loudness(y.mean(1)):6.1f} LUFS  peak {20*np.log10(abs(y).max()):5.1f} dBFS  peaks held {held:3.1f} dB",flush=True)
    book.write_text(json.dumps({k:out[k] for k in LINES if k in out},ensure_ascii=False,separators=(',',':'))+'\n')
def lips():
    """The shape of the lips for those we see up close. The tool looks for the sounds in the clips of the game.
    Here it hears the voice alone, on the same clock, without what the place adds."""
    import soundfile as sf
    tool=beside('lips_tool','Tools/Near/lips.py');tool.scenes=('Boathouses',)
    def alone(clip,rate):
        x,hz=sf.read(work/'lines'/(Path(clip).stem+'-voice.wav'));from scipy.signal import resample_poly
        # The tool cannot do with the long quiet end of the lines over water. It fills up what is missing.
        x=x[:int(np.flatnonzero(abs(x)>.01*abs(x).max())[-1])+int(.4*hz)];return resample_poly(x,rate//8000,hz//8000)
    class Here:                                             # one after another, in this process
        def __init__(s,n):pass
        def __enter__(s):return s
        def __exit__(s,*e):pass
        map=staticmethod(map)
    tool.sound=alone;tool.ProcessPoolExecutor=Here
    for who in ('nils','elin'):tool.main(who)

if __name__=='__main__':
    step,rest=(sys.argv[1],sys.argv[2:]) if len(sys.argv)>1 else ('',[])
    dict(audition=audition,design=design,takes=lambda *k:studio()[1].takes(set(k)),check=check,stress=stress,pack=pack,lips=lips)[step](*rest)
