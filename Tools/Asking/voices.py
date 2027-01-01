"""Record and finish the lines of "Something to ask them", offline, in the same way as those of the scenes before.

Everybody here has spoken before, and their references in Tools/Audio/voices stay as they are. The steps and the
measurements come from Tools/Closing/voices.py and those it takes from. New are how brother and sister talk on the
wall, how Elin talks to a machine, how Sara and Johan sounded on an ordinary day, and what a phone's own
loudspeaker does to a voice. The words are read from the table "Lines" in README.md. Change them there.

    python voices.py audition style n   n tries at a way of speaking, in work/tmp/asking/voice/auditions
    python voices.py takes [id ...]     styles and takes, in work/tmp/asking/voice
    python voices.py check [id ...]     what each take says and how it is said
    python voices.py stress [id ...]    which words of a take carry the weight
    python voices.py pack [id ...]      the chosen takes, to Stage/Asking with Lines.json
    python voices.py lips               Lips.json for Elin and Maj, sound by sound, with Tools/Near/lips.py

`sara` and `blind` are never made again. They are the takes of Saturday, from work/morning/voice/takes.
"""
from pathlib import Path
import importlib.util,json,os,re,shutil,subprocess,sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
work=root/'work/tmp/asking/voice';stage=root/'Sources/Kitchen/Stage/Asking'
(work/'tmp').mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('shop',root/'Tools/Closing/voices.py');shop=importlib.util.module_from_spec(spec);spec.loader.exec_module(shop)
for name in ('TMPDIR','NUMBA_CACHE_DIR','MPLCONFIGDIR','XDG_CACHE_HOME'):os.environ[name]=str(work/'tmp')
import numpy as np
boats=shop.boats

ELIN,YOU,MAJ,END=shop.ELIN,shop.YOU,shop.MAJ,shop.END
SARA="A Scandinavian woman of thirty five with a deep, warm, slightly husky alto voice, low pitch, British English with a light Swedish inflection. "
JOHAN="A broad chested Scandinavian man of forty with a low, slightly rough baritone voice, British English with a light Swedish inflection. "
# How a line may be acted: (words, seed, temperature, direction) for the design model.
STYLES=dict(
    elinwall=("I keep looking at it. And then I put it away again.",120101,.75,ELIN+"sitting close beside her brother on a low wall by a lake on a grey, ordinary morning. They know each other well. She says it low, in passing, half to the water. Quiet, plain, level, close. Not sad, no drama."+END),
    elinstruck=("I never asked her where she lives, even.",120203,.75,ELIN+"sitting close beside her brother. Something small and plain has just struck her and surprises her a little. Quiet, close, thrown away. Not sad."+END),
    elinshow=("Where was I standing, then? Do it again.",120304,.75,ELIN+"sitting close beside her brother on a low wall. She turns to him with a practical question and really wants to know. Awake, curious, quiet, close."+END),
    majdry=("They sent the wrong lids again. I'll have to ring them. As usual.",120507,.75,MAJ+"She leans on the counter of her small kiosk on an ordinary morning and talks to two young people outside while she has other things to do. Dry, practical, matter of fact, brisk. Not sad. Ordinary volume."+END),
    majlight=("Well, drive carefully. And thank your mother for the jam.",120606,.75,MAJ+"She says goodbye to two young people she likes and already turns to her work again. Light, friendly, in passing, brisk. Ordinary volume."+END),
    sarabright=("Hello, this is Anna! I'm probably driving. Leave your name and I'll call you back. Bye!",120709,.8,SARA+"recording the greeting for her own voicemail on an ordinary, happy day, on her way out of the door. Bright, quick, friendly, a smile in the voice, a little hurried. Rested and healthy."+END),
    # A first direction, lively and bright, gave somebody else's voice, half an octave up. These are calm, and still hers.
    elinmachine=("Hi Anna, it's Eelin. From the course. I was going to ask you about the car. Could you call me when you have a moment?",120415,.7,ELIN+"low relaxed pitch. She leaves a message on the voicemail of somebody she hardly knows. Polite, clear, a little careful, with small stops. She tries to sound as if it was nothing, and loses heart a little at the end. Quiet, close, everyday."+END),
    elinmachine2=("Hi Anna, it's Eelin. From the course. I was going to ask you about the car. Could you call me when you have a moment?",120412,.7,ELIN+"low relaxed pitch. She leaves a message on the voicemail of somebody she hardly knows. Polite, clear, a little careful, with small stops. She tries to sound as if it was nothing, and loses heart a little at the end. Quiet, close, everyday."+END),
    sarabright2=("Hello, this is Anna! I'm probably driving. Leave your name and I'll call you back. Bye!",120710,.7,SARA+"She records the greeting for her own voicemail in one go, on her way out of the door. Quick, warm, friendly, relaxed, at ease, smiling a little. Low settled pitch."+END),
    sarabright3=("Hello, this is Anna! I'm probably driving. Leave your name and I'll call you back. Bye!",120717,.7,SARA+"She records the greeting for her own voicemail in one go, on her way out of the door. Quick, warm, friendly, relaxed, at ease, smiling a little. Low settled pitch."+END),
    johanjoke=("You've got hold of Peter. Unless you've got the wrong number. In that case, who are you?",120809,.8,JOHAN+"recording a joke greeting for his own voicemail on an ordinary, happy day. Relaxed, playful, very pleased with his own joke, close to laughing, a broad smile in the voice. Rested and in good spirits."+END),
    johanjoke2=("You've got hold of Peter. Unless you've got the wrong number. In that case, who are you?",120808,.8,JOHAN+"recording a joke greeting for his own voicemail on an ordinary, happy day. Relaxed, playful, very pleased with his own joke, close to laughing, a broad smile in the voice. Rested and in good spirits."+END),
    youwall=("You could leave it until tonight. See if they ring.",120905,.75,YOU+"sitting close beside his younger sister on a low wall by a lake on an ordinary morning. They know each other well. Quiet, plain, close, relaxed, low pitch."+END))

def says(words):
    """The words as an English reader has to see them to say the Swedish names as they are said."""
    for name,sound in {'Johan':'Yohan','Elin':'Eelin','Maj?':'Mai?','Maj ':'Mai ','Tomas':'Thomas'}.items():words=words.replace(name,sound)
    return words
# {style: number of takes}. '' is the reference itself.
WALL={'elinwall':4,'':4};SHOW={'elinshow':5,'':4};PLAINLY={'':4,'youwall':3};HATCH={'':5,'majdry':4};MACHINE={'elinmachine':7,'elinmachine2':4,'':4}
LINES=dict(
    tried=PLAINLY,both=WALL,atwork=PLAINLY,whatthey={'elinstruck':6,'elinwall':4,'':4},something=WALL,kept=WALL,sara={},blind={},
    wherelook=SHOW,yourhand=PLAINLY,soami=WALL,attomas=PLAINLY,shouldhave={'elinwall':8,'':8},showme=SHOW,likethat={'elinshow':6,'':6},yeah=PLAINLY,
    neither1=WALL,atme={'elinstruck':5,'elinwall':4,'':4},landing=PLAINLY,howfar=SHOW,rightby=PLAINLY,norope={'elinwall':8,'':8},side=WALL,thatrope=SHOW,
    majmight=PLAINLY,ropewhen=PLAINLY,spring=HATCH,pictures=HATCH,havealook={'':10,'majdry':4},ladderpic={'':12,'majdry':8},boardpic={'':10,'majdry':4},june=PLAINLY,comingapart=SHOW,
    seeend=HATCH,cantsee=WALL,neither2=HATCH,askjohan=WALL,onfriday=WALL,clearstuff=WALL,lineask=PLAINLY,allsummer=HATCH,mindhooks={'':10,'majdry':6},
    there={'elinshow':6,'':6},gone=WALL,whencut=PLAINLY,couldntsay=HATCH,otherside=WALL,wherexactly=WALL,onlyasked=PLAINLY,whyask=WALL,
    hello={'majlight':8,'':6},whofirst={'elinshow':8,'':8,'elinwall':8},sarabox={'sarabright2':8,'sarabright3':8,'sarabright':6},johanbox={'johanjoke':8,'johanjoke2':8},
    askside=MACHINE,askrope=MACHINE,askwhere=MACHINE,askwhy=MACHINE,plainsara=MACHINE,plainjohan=MACHINE,theyllring={'':8,'youwall':5},friday=WALL)
# Picked from the measurements and transcripts of `check` and `stress`. A line without an entry gets the first
# take of its first style.
CHOSEN=dict(tried='you-2',both='elinwall-4',atwork='you-3',whatthey='elinstruck-3',something='elin-4',kept='elinwall-4',
    wherelook='elin-4',yourhand='you-4',soami='elin-3',attomas='you-1',shouldhave='elin-5',showme='elinshow-1',likethat='elin-5',yeah='you-3',
    neither1='elinwall-4',atme='elinstruck-2',landing='you-4',howfar='elin-4',rightby='you-4',norope='elin-4',side='elin-4',thatrope='elin-1',
    majmight='you-1',ropewhen='you-1',spring='maj-4',pictures='maj-5',havealook='maj-6',ladderpic='maj-12',boardpic='maj-9',june='you-4',
    comingapart='elinshow-3',seeend='majdry-2',cantsee='elin-3',neither2='maj-2',askjohan='elinwall-4',onfriday='elin-3',clearstuff='elin-1',
    lineask='you-1',allsummer='maj-4',mindhooks='majdry-5',there='elin-5',gone='elin-4',whencut='you-2',couldntsay='maj-2',otherside='elinwall-2',
    wherexactly='elin-2',onlyasked='you-4',whyask='elin-3',hello='majlight-6',whofirst='elinwall-3',
    # Sara the quickest of twenty-two, Johan the one who lifts his voice on "isn't".
    sarabox='sarabright2-7',johanbox='johanjoke-3',
    # Of the messages those that lose most on the way in level and pitch. SINKS below does the rest.
    askside='elinmachine-1',askrope='elinmachine-4',askwhere='elinmachine-6',askwhy='elinmachine2-2',plainsara='elinmachine-5',plainjohan='elin-3',
    theyllring='you-3',friday='elinwall-2')
SATURDAY=('sara','blind')

def script():
    """key: (who, words), in the order of the table."""
    lines={m[1]:(m[2],m[3]) for m in re.finditer(r'^\| `(\w+)` \| (you|elin|maj|sara|johan) \| (.+?) \| .*\|$',(here/'README.md').read_text(),re.M)}
    if list(lines)!=list(LINES):raise ValueError('The script has other lines: '+str(set(lines)^set(LINES)))
    return lines
CAST=('elin','you','maj','sara','johan')
def studio():
    """The recording tools of the scenes before, set to this one."""
    dusk,old=shop.STUDIO;said=script()
    old.work=dusk.work=work;old.stage=dusk.stage=stage;old.AFTER={};old.NEW={}
    old.LINES=dusk.LINES={k:(*said[k],says(said[k][1]),styles) for k,styles in LINES.items()}
    old.CHOSEN=dusk.CHOSEN={k:k+'-'+CHOSEN.get(k,(next(iter(LINES[k]),'') or said[k][0])+'-1') for k in LINES}
    old.STYLES={**dusk.STYLES,**boats.STYLES,**shop.STYLES,**STYLES}
    old.cast=work/'cast';old.cast.mkdir(exist_ok=True)
    for p in [*sorted((root/'Tools/Audio/voices').iterdir()),*sorted((root/'Tools/Boathouses').glob('nils.*'))]:
        if p.suffix in ('.wav','.json') and not (old.cast/p.name).exists():shutil.copyfile(p,old.cast/p.name)
    (work/'takes').mkdir(exist_ok=True)
    for key in SATURDAY:
        for kind in ('.wav','.json'):shutil.copyfile(root/f'work/morning/voice/takes/{key}-sara-1{kind}',work/'takes'/f'{key}-sara-1{kind}')
    return dusk,old
def references():
    """As old.references, for those who speak here."""
    out={}
    for who in CAST:
        info=json.loads((work/'cast'/(who+'.json')).read_text())
        if STUDIO[1].digest(work/'cast'/(who+'.wav'))!=info['audio']['sha256']:raise ValueError('Changed reference: '+who)
        out[who]=info['text']
    return out
STUDIO=studio();STUDIO[1].references=references
shop.STUDIO=STUDIO;boats.studio=lambda:STUDIO
for it in (boats,shop):it.work,it.stage,it.here,it.CHOSEN,it.LINES=work,stage,here,CHOSEN,{k:(says(script()[k][1]),s) for k,s in LINES.items()}
shop.script=boats.script=script

def audition(style,count):
    """Other seeds for a way of speaking, and how much of the speaker is left in each."""
    _,old=STUDIO;import mlx.core as mx,soundfile as sf
    from mlx_audio.tts.utils import load_model
    text,first,heat,direction=STYLES[style];who=next(w for w in CAST if style.startswith(w));files=[work/'auditions'/f'{style}-{first+n}.wav' for n in range(int(count))]
    if [p for p in files if not p.exists()]:
        model=load_model(old.model_path(dict(models=old.models),'design'))
        for n,p in enumerate(files):
            if p.exists():continue
            mx.random.seed(first+n);old.write(p,list(model.generate_voice_design(text=text,instruct=direction,language='English',temperature=heat,max_tokens=300,top_p=.95,top_k=50,repetition_penalty=1.05)),dict(text=text,seed=first+n,temperature=heat,direction=direction));mx.clear_cache()
        del model;mx.clear_cache()
    model=load_model(old.model_path(dict(models=old.models),'lines'));ear=lambda p:np.array(model.extract_speaker_embedding(mx.array(sf.read(p,dtype='float32')[0]))).reshape(-1).astype(float)
    known={p.stem:ear(p) for p in sorted((work/'cast').glob('*.wav'))};mean=np.mean(list(known.values()),0);like=lambda a,b:float((a-mean)@(b-mean)/np.linalg.norm(a-mean)/np.linalg.norm(b-mean))
    for p in files:
        q=ear(p);r=old.measure(sf.read(p)[0]);m=STUDIO[0].manner(sf.read(p)[0],text);near=sorted(((like(q,v),w) for w,v in known.items() if w!=who),reverse=True)[0]
        print(f"{p.stem:22s} like {like(q,known[who]):+.2f} (next {near[1]} {near[0]:+.2f}) {r['seconds']:5.2f}s pitch {r['pitch']:3d}-{r['high']:3d} moves {m['moves']} pace {m['pace']:.1f} level {r['level']} effort {r['effort']} pauses {m['pauses']}",flush=True)

# The places. The wall and the grass outside the hatch are the open beach of the last scene. Maj stands in her
# hatch: what is behind her answers a little, and we are outside.
EAR=(.10,.74,1.525)
def hatch(mouth=(.10,-.45,1.62),wet=.22):return lambda x,old:shop.kiosk(x,mouth,EAR,wet,old)
def bends(x,old,at,over=.45):
    """From `at` seconds on she goes down behind the counter, and boards are between her mouth and us."""
    n=len(x);w=np.clip((np.arange(n)/old.hz-at)/over,0,1);w=(w*w*(3-2*w))[:,None];up=hatch()(x,old);low=hatch((.05,-.62,.62),.75)(old.shelf(old.shelf(x,900,-4),2600,-6),old);return up*(1-w)+low*w*.80
def codec(x,old,seed=1):
    """What is left of a greeting that was spoken into a phone once, kept by an operator and sent down a line:
    300 to 3400 Hz, evened out, in the small steps of eight bits."""
    s=lambda n,f,k:old.butter(n,f,fs=old.hz,output='sos',btype=k)
    x=old.sosfilt(s(4,290,'highpass'),x);p=old.sosfilt(s(1,9,'lowpass'),x*x);x=x*(np.maximum(p,.006**2)/.10**2)**-.30
    x=old.sosfilt(s(8,3350,'lowpass'),x);y=old.resample_poly(x,1,3);y=np.tanh(.30*y/np.sqrt(np.mean(y*y))+1e-9)
    c=np.rint(127*np.sign(y)*np.log1p(255*abs(y))/np.log(256));y=np.sign(c)*np.expm1(abs(c)*np.log(256)/127)/255
    return old.resample_poly(y,3,1)[:len(x)]
def speaker(x,old,stone=False):
    """The loudspeaker in the bottom edge of a phone, outdoors, .7 m away. Nothing under 400 Hz comes out of it, the
    box rings a little, and it is pushed as far as it goes. On stone its lower notes gain a little from the surface."""
    s=lambda n,f,k:old.butter(n,f,fs=old.hz,output='sos',btype=k)
    p=old.sosfilt(s(1,14,'lowpass'),x*x);x=x*(np.maximum(p,.02**2*np.mean(x*x)/.01)/np.mean(x*x))**-.18      # the amplifier looks after its small membrane
    x=old.sosfilt(s(3,430 if stone else 480,'highpass'),x);x=old.sosfilt(s(3,9800,'lowpass'),x)
    for f,q,db in ((920,1.6,3.2),(1700,1.4,-2.2),(2850,1.8,4.4),(4700,2.2,-3.),(6900,2.5,2.6)):x=old.bell(x,f,q,db)
    x=np.tanh(.42*x/np.sqrt(np.mean(x*x)));x=old.sosfilt(s(2,[400,10200],'bandpass'),x)
    if stone:                                                      # granite, a hand's breadth of it before it reaches the edge
        k=int(.00017*old.hz);y=x.copy();y[k:]+=.45*x[:-k];x=y
        x=old.shelf(x,700,1.2,high=False)
    return x
def note(x,old):
    """Sara's message, as it was sent: the whole voice of a good microphone, a little squeezed by the program."""
    return boats.two(speaker(old.sosfilt(old.butter(4,[110,8200],fs=old.hz,output='sos',btype='bandpass'),x),old,True))
def box(x,old):
    """A greeting out of the phone in Elin's hand, with the hiss that a voicemail has under it."""
    y=codec(x,old);h=np.random.default_rng(5).normal(size=len(y));h=old.sosfilt(old.butter(3,[330,3200],fs=old.hz,output='sos',btype='bandpass'),h);y=y+h/np.sqrt(np.mean(h*h))*np.sqrt(np.mean(y*y))*10**(-41/20)
    return boats.two(speaker(y,old))
# Where each line is said: metres in the open, or one of the places above.
WALLSIDE,OUTSIDE=.75,.9
PLACE=dict(sara=note,blind=note,sarabox=box,johanbox=box,ropewhen=0,comingapart=OUTSIDE,cantsee=OUTSIDE,askjohan=OUTSIDE,there=OUTSIDE,gone=OUTSIDE,otherside=OUTSIDE,wherexactly=OUTSIDE,whyask=OUTSIDE)
# Loudness, as in the last scenes: -13.8, and -15.3 for what is said low and for what comes from a phone.
PLAIN,LOW,PHONE=-13.8,-15.3,-15.3
LEVEL=dict(shouldhave=LOW,theyllring=LOW,whatthey=-14.4,soami=-14.4,cantsee=-14.6,neither1=-14.4,yeah=-14.4,sara=PHONE,blind=PHONE,sarabox=PHONE,johanbox=PHONE)

# No take loses heart by itself: "ring me" comes out loudest of all. So her last sentence sinks by this many dB, as
# from somebody who already takes the phone away from her mouth.
SINKS=dict(askside=4.5,askrope=3,askwhere=3,askwhy=3,plainsara=4.5,plainjohan=2.5)
def sinking(x,much,old):
    l,on=old.level(x);i=np.flatnonzero(on);gaps=np.flatnonzero(np.diff(i)>25);a=(i[gaps[-1]]+1)*.01;t=np.arange(len(x))/old.hz;u=np.clip((t-a)/(len(x)/old.hz-a-.15),0,1)
    down=.35*np.clip((t-a)/.25,0,1)+.65*u;return (x*(1-down)+old.shelf(x,2500,-2.5)*down)*10**(-much*down/20)
def second(x,old):
    """Where the next sentence begins, a moment before the voice: after the longest quiet."""
    l,on=old.level(x);i=np.flatnonzero(on);k=int(np.argmax(np.diff(i)));return (i[k]+1)*.01,i[k+1]*.01
def words(key,x,old):
    """[(word, start)] of a finished voice, from the aligner of Tools/Near/lips.py."""
    tool=boats.beside('lips_tool','Tools/Near/lips.py');ear=tool.EAR.replace('[(p.start, p.name) for word in ear.get_alignment() for p in word if p.duration]','[(w.name, w.start, w.duration) for w in ear.get_alignment()]')
    said=' '.join(shop.HEARD.get(w.strip('.,?'),w) for w in re.sub(r"[^a-z'?., ]",' ',script()[key][1].lower().replace('’',"'")).split());said=re.sub(r"[^a-z' ]",' ',said)
    for room in (.3,.2,.4,.5,.1,0):
        n=int(room*old.hz);y=np.concatenate((np.zeros(n),x,np.zeros(n)))+np.random.default_rng(1).normal(size=len(x)+2*n)*1e-4
        got=subprocess.run([tool.PYTHON,'-c',ear,str(root/'work/alignment'),said],input=(np.clip(old.resample_poly(y,2,3),-1,1)*24000).astype('<i2').tobytes(),capture_output=True)
        if not got.returncode:return [(w.split('(')[0],a*.01-room) for w,a,_ in json.loads(got.stdout) if w[0]!='<']
    raise ValueError('The aligner cannot follow '+key)
def pack(*only):
    """Finish the chosen takes, in the order of the script."""
    dusk,old=STUDIO;import soundfile as sf
    book=stage/'Lines.json';out=json.loads(book.read_text()) if only and book.exists() else {};stage.mkdir(parents=True,exist_ok=True);(work/'lines').mkdir(exist_ok=True)
    for key,(who,text) in script().items():
        if only and key not in only:continue
        # The disk of a Mac takes `Lid` and `lid` as one file, an iPhone does not.
        for p in stage.glob('*.m4a'):
            if p.stem!=key and p.stem.lower()==key.lower():raise ValueError(f'{p.name} is in the way of {key}.m4a')
        take=old.CHOSEN[key];x=dusk.enter(old.trim(dusk.spread(sf.read(work/'takes'/(take+'.wav'))[0])));place=PLACE.get(key,dict(elin=WALLSIDE,maj=hatch(),you=0)[who] if who in ('elin','maj','you') else 0);want=LEVEL.get(key,PLAIN)
        if key in SINKS:x=sinking(x,SINKS[key],old)
        if key=='allsummer':at=next(a for w,a in reversed(words(key,x,old)) if w=='hang');place=lambda x,old:bends(x,old,at-.10)
        if callable(place):x=np.concatenate((x,np.zeros(int(.08*old.hz))))      # for what the room says afterwards
        y=place(x,old) if callable(place) else shop.beach(x,place,old)
        n=int(.07*old.hz);y[-n:]*=np.linspace(1,0,n)[:,None];full=y*10**((want-old.loudness(y.mean(1)))/20)
        for _ in range(5):y=old.limit(y*10**((want-old.loudness(y.mean(1)))/20))
        held=20*np.log10(abs(full).max()/abs(y).max());wav=work/'lines'/(key+'.wav');sf.write(wav,y,old.hz,subtype='FLOAT');old.save_json(wav.with_suffix('.json'),dict(text=text,take=take))
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(wav),'-c:a','alac','-sample_fmt','s16p','-map_metadata','-1',str(stage/(key+'.m4a'))],check=True)
        # The mouth follows the voice, not the room.
        x=x*10**((want-old.loudness(x))/20);sf.write(work/'lines'/(key+'-voice.wav'),x,old.hz,subtype='FLOAT')
        out[key]=dict(who=who,text=text,seconds=round(len(y)/old.hz,3),mouth=old.lips(x))
        if key in SATURDAY:end,begins=second(x,old);out[key]['sentences']=[0,round(float(begins)-.06,3)]
        print(f"{key:11s} {take:24s} {len(y)/old.hz:5.2f} s  {old.loudness(y.mean(1)):6.1f} LUFS  peak {20*np.log10(abs(y).max()):5.1f} dBFS  peaks held {held:3.1f} dB"+(f"  sentences at {out[key]['sentences']}, quiet for {begins-end:.2f} s" if key in SATURDAY else ''),flush=True)
    book.write_text(json.dumps({k:out[k] for k in LINES if k in out},ensure_ascii=False,separators=(',',':'))+'\n')

# What the ear of Tools/Near/lips.py does not find in its dictionary, in words that it knows.
shop.HEARD.update({'elin':'ellen','eelin':'ellen','johan':'johann','yohan':'johann','maj':'my','mai':'my'})
def lips():
    """The shape of the lips of those we see up close, from the voice alone, without the place."""
    import soundfile as sf
    from scipy.signal import resample_poly
    tool=boats.beside('lips_tool','Tools/Near/lips.py');tool.HEARD.update(shop.HEARD);book=json.loads((stage/'Lines.json').read_text());out={}
    def alone(clip,rate):
        x,hz=sf.read(work/'lines'/(Path(clip).stem+'-voice.wav'));x=resample_poly(x,rate//8000,hz//8000);n=room*rate//30;x=np.concatenate((np.zeros(n),x,np.zeros(n)));return x+np.random.default_rng(1).normal(size=len(x))*1e-4
    tool.sound=alone
    for key,(who,text) in script().items():
        if who not in ('elin','maj'):continue
        count=len(book[key]['mouth'])
        for room in (9,6,12,15,3,0):                                # in pictures, thirty a second
            try:*_,rows,sounds=tool.shapes(('Asking',key,text,count+2*room));break
            except subprocess.CalledProcessError:continue
        else:raise ValueError('The aligner cannot follow '+key)
        out[key]=rows[room:room+count];print(f'{key:11s} {who:6s} {count:3d} pictures, most',np.max(out[key],0),sounds,flush=True)
    (stage/'Lips.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')

if __name__=='__main__':
    step,rest=(sys.argv[1],sys.argv[2:]) if len(sys.argv)>1 else ('',[])
    dict(audition=audition,takes=lambda *k:STUDIO[1].takes(set(k)),check=boats.check,stress=shop.stress,pack=pack,lips=lips)[step](*rest)
