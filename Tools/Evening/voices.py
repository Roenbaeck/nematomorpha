"""Cast, record and finish the lines of scene 3, offline, in the same way as those of scene 2.

The steps, the measurements and the sound of the open air come from Tools/Shallows/voices.py.
Here are two new voices, how everybody speaks forty minutes later, and the words. A cloned voice
repeats the mood of the sound it goes on from. The design model therefore first says something
else in the mood of the scene, and the base model goes on from there with the speaker print of
the real reference.

    python voices.py design             the references in Tools/Audio/voices
    python voices.py audition who n     n other tries at a new voice, in work/evening/voice/auditions
    python voices.py takes [id ...]     styles and takes, in work/evening/voice
    python voices.py check [id ...]     what each take says and how it is said
    python voices.py pack               the chosen takes, to Stage/Evening with Lines.json
"""
from pathlib import Path
import importlib.util,json,re,subprocess,sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('shallows',root/'Tools/Shallows/voices.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
import numpy as np
import soundfile as sf
hz=old.hz;cast=old.cast;work=root/'work/evening/voice';stage=root/'Sources/Kitchen/Stage/Evening'

MAJ="An old Swedish woman of sixty eight with a deep, husky, hoarse contralto voice, low pitch for a woman, rough and grainy with age. She speaks good English with a noticeable Swedish accent and Swedish melody. "
POLICE="A middle aged Scandinavian man with a gentle, husky, light baritone voice, not deep, a little sand in it. He speaks slowly and quietly with a Swedish accent, like a kind country doctor. "
DRY=" Everyday and unpolished. Natural restrained film acting. Dry clean recording, no background."
NEW=dict(
    maj=dict(seed=71306,reference_text="I was just wiping down the counter, and he came up to the hatch. I've had this kiosk for thirty years, and I know most of them by name.",
        direction=MAJ+"She runs a small kiosk on a beach. Warm, kind, practical, tired and a little shaken, talking to somebody across the counter in an ordinary low voice."+DRY),
    police=dict(seed=72206,reference_text="There's no hurry. Start wherever you like, and I'll write down a few things while you talk. If there's something you're not sure of, just say so.",
        direction=POLICE+"He leaves small pauses and never raises his voice."+DRY))

# How a line may be acted: (words, seed, temperature, direction) for the design model.
END=" Natural restrained film acting, not reading, not announcing. Close dry recording, no background."
ELIN="A woman of twenty eight with a light, slightly airy voice, natural British English with a light northern European inflection, "
SARA="A Scandinavian woman of thirty five with a deep, husky alto voice, British English with a light Swedish inflection, "
JOHAN="A broad chested Scandinavian man of forty with a low, slightly rough baritone voice, British English with a light Swedish inflection, "
YOU="A man in his early thirties with a warm low voice, natural British English with a light Scandinavian inflection, "
STYLES=dict(
    elinflat=("I just sat down here. And then it got cold.",81000,.75,ELIN+"sitting wrapped in a blanket beside her brother, forty minutes after a terrible fright. Numb, tired and far away. She speaks only when she must. Very quiet, low pitch, short falling sentences."+END),
    elinkind=("Wait, I'll write it down. Then we have it.",81104,.75,ELIN+"tired and shaken, sitting with a phone in her hand. She makes herself be practical for two strangers she has been through something with. Quiet, kind, a little hoarse."+END),
    elinroad=("I was thinking about before. I don't know. It's probably nothing.",81205,.75,ELIN+"walking home on a dark road beside her brother. She talks nearly to herself and does not look at him. Very quiet and slow, with small gaps, a thought that will not leave her."+END),
    sarashy=("I'm so sorry to bother you. It's just ... it's my fingers. They're so cold.",82000,.75,SARA+"standing wrapped in a blanket, cold, shivering a little, close to tears but polite. She asks a stranger for help with a small thing and is ashamed of it. Breath unsteady, low volume, low pitch."+END),
    saraworried=("I didn't want to leave her on her own. She's been sitting there ever since.",82101,.75,SARA+"standing wrapped in a blanket, cold and worn out, worried about a younger woman she hardly knows. She speaks low so that nobody else will hear. Gentle, unsure, a small tremble."+END),
    saracold=old.STYLES['saracold'],
    johanshy=("I just wanted to come over. Before we all go. I'm not very good at this.",83004,.75,JOHAN+"tired and awkward, standing before two people he hardly knows, not sure what to do with his hands. He means well and searches for the words. Quiet, low, halting, with small gaps."+END),
    yougentle=("Are you cold? I brought your things up. Everything's here.",84000,.75,YOU+"talking to his younger sister, who has had a terrible fright. He has just sat down on his heels in front of her. Gentle, tired, close, very quiet, low pitch."+END),
    yousober=("We were at the far end, the two of us. I was holding my phone. It was a little before seven.",84100,.75,YOU+"telling a police officer what happened, tired and careful to get it right. Plain, sober, low pitch, ordinary quiet volume. He stops to remember."+END),
    youroad=("It's all right. We'll be home soon. Are you warm enough?",84204,.75,YOU+"walking home on a dark road beside his younger sister. Tired, ordinary, mild, a little absent. Quiet, low pitch."+END),
    youcall=("Good night! Take care of yourself! See you tomorrow!",84306,.8,YOU+"calling back across a yard to an old lady he likes, eight metres away, as he leaves in the evening. Friendly and grateful but very tired. Raised voice, not shouting, relaxed, outdoors, not theatrical. Dry recording, no background."),
    majtell=("I told him I hadn't seen anybody. And then he just went, straight down to the lake.",85003,.75,MAJ+"She is telling a police officer something she cannot get out of her head. Shaken, plain, low voice, she stops herself between the sentences. No drama."+END),
    majcome=("Excuse me. I'm Maj, from the kiosk. I don't want to disturb you.",85101,.75,MAJ+"She is coming up to two young people who sit on a wall in the evening after something terrible has happened. Kind, careful, warm, quiet, a little out of breath."+END),
    majcall=("Don't you worry about that, I'll see to it! Go home and get warm!",85203,.8,MAJ+"She is calling across the yard of her kiosk to two young people who are leaving, eight metres away. Friendly, motherly and tired after a terrible day. Raised voice, not shouting, relaxed, outdoors, not theatrical. Dry recording, no background."),
    policeask=("All right. We'll go through it together, one thing at a time.",86000,.75,POLICE+"He is a police officer, talking to a tired young man who has just seen something terrible. He stands close by with a notebook. Calm, low, kind, unhurried, plain. No authority in the voice."+END))

# A second way of saying the same.
for style,seed in dict(elinroad=81201,youcall=84303,majcall=85201).items():STYLES[style+'2']=(STYLES[style][0],seed,*STYLES[style][2:])

# id: who, caption, what the model reads if that differs, {style: number of takes}. '' is the reference itself.
LINES=dict(
    ours=('you',"That’s our speaker.",None,{'':6,'yougentle':4}),
    sorry=('sara',"Sorry. Could you … I can’t get it to close.","Sorry. Could you... I can't get it to close.",{'sarashy':8,'':4,'saracold':4}),
    closed=('sara',"Thank you. My hands won’t stop.",None,{'sarashy':8,'':3,'saracold':3}),
    sister=('sara',"You’re with her, aren’t you? Could you go and sit with her?",None,{'saraworried':6,'sarashy':3,'':2}),
    gotit=('sara',"She keeps asking me if I’ve still got it. I don’t know what she means.",None,{'saraworried':6,'sarashy':3,'':2}),
    words=('police',"Take your time. What were his words?",None,{'policeask':4,'':4}),
    asked=('maj',"He asked me, “How long has she been under?”","He asked me, \"How long has she been under?\"",{'majtell':9,'':7}),
    whom=('you',"Who?",None,{'yousober':6,'yougentle':8,'':4}),
    hoping=('maj',"I was hoping one of you could tell me.",None,{'majtell':6,'':4}),
    lookout=('police',"That’s why they’re searching the water again. Just to be sure.",None,{'policeask':4,'':4}),
    account=('police',"You made the call. Tell me what you saw.",None,{'policeask':4,'':4}),
    saw=('you',"He bent down and went in under the pier. He never came up.",None,{'yousober':6,'':3}),
    heard=('you',"My sister called out. She asked him if he was okay.",None,{'yousober':6,'':3}),
    andown=('police',"And what did you see?",None,{'policeask':4,'':4}),
    andheard=('police',"Did anybody say anything?",None,{'policeask':4,'':4}),
    heardshort=('you',"My sister called to him. He didn’t answer.",None,{'yousober':6,'':3}),
    film=('you',"I was filming her jump, just before. It ends before he went in.",None,{'yousober':6,'':3}),
    original=('police',"Keep the original. Don’t cut anything. We’ll want to see all of it.",None,{'policeask':4,'':4}),
    hey=('you',"Hey.",None,{'yougentle':7,'':3}),
    ishe=('elin',"Is he alive?",None,{'elinflat':6,'':4}),
    dontknow=('you',"I don’t know. They were still working on him when they left.",None,{'yougentle':6,'':3}),
    askedher=('you',"He’d asked at the kiosk how long she’d been under. Nobody knows who he meant.","He'd asked at the kiosk, how long she'd been under. Nobody knows who he meant.",{'yougentle':8,'yousober':4,'':3}),
    jumper=('you',"I’ve got your sweatshirt.",None,{'yougentle':5,'':3}),
    sleeves=('elin',"The sleeves are inside out.",None,{'elinflat':6,'':4}),
    thanks=('elin',"Thanks.",None,{'elinflat':7,'elinkind':3,'':3}),
    comeover=('maj',"You two were on the pier, weren’t you?",None,{'majcome':6,'':4}),
    yes=('you',"Yes. That was us.",None,{'yougentle':6,'yousober':5,'':3}),
    johan=('johan',"I’m Johan. I don’t think I said.","I'm Yohan. I don't think I said.",{'johanshy':7,'':3}),
    sara=('sara',"Sara.","Sahra.",{'saraworried':5,'sarashy':4,'':3}),
    elinname=('elin',"Elin.","Eelin.",{'elinflat':5,'elinkind':5,'':3}),
    tomorrow=('johan',"I’d like to know you’re all right. Tomorrow, I mean. Both of you.",None,{'johanshy':7,'':3}),
    group=('elin',"I’ll make a group. Put your numbers in.",None,{'elinkind':6,'elinflat':2,'':3}),
    chairs=('maj',"I’ll take your chairs in for the night!",None,{'majcall':12,'majcall2':6}),
    thankyou=('you',"Thank you, Maj! We’ll come by in the morning!","Thank you, Mai! We'll come by in the morning!",{'youcall':16,'youcall2':8}),
    under=('elin',"How long was I under?",None,{'elinroad':5,'elinroad2':5,'':3}),
    when=('you',"When?",None,{'youroad':14,'yougentle':3,'':4}),
    jumped=('elin',"When I jumped. Before I came up.",None,{'elinroad':5,'elinroad2':5,'':3}),
    second=('you',"A second or two. Why?",None,{'youroad':6,'':3}),
    onfilm=('you',"I don’t know. It’s on the film.",None,{'youroad':6,'':3}),
    homefirst=('elin',"Can we look at the film at home?",None,{'elinroad':5,'elinroad2':5,'':3}))

# Metres from the player, after the places in README.md. Nought is the player's own voice.
FAR=dict(sorry=1.1,closed=1.1,sister=1.1,gotit=1.1,words=2,asked=2,hoping=2,lookout=2,account=1.8,andown=1.8,andheard=1.8,original=1.8,ishe=1.4,sleeves=.7,thanks=.7,comeover=2.2,
    johan=2,sara=2.2,elinname=.7,tomorrow=2,group=.7,chairs=6,under=.8,jumped=.8,homefirst=.8)
# Loudness. The scene is quieter than the one before. The two calls across the yard are raised voices, not shouts.
PLAIN,CALL,LOW=old.PLAIN,-11.6,old.LOW
CALLS='chairs thankyou'.split()
SOFT='gotit ishe sleeves thanks elinname sara hey when under jumped homefirst'.split()

# Picked from the measurements and transcripts of `check`.
CHOSEN={key:key+'-'+take for key,take in dict(ours='yougentle-4',sorry='sarashy-6',closed='sarashy-2',sister='saraworried-1',gotit='saraworried-2',words='police-2',asked='majtell-8',whom='yougentle-2',hoping='majtell-6',
    lookout='police-3',account='police-1',saw='you-2',heard='you-1',andown='police-4',andheard='police-4',heardshort='you-2',film='you-2',
    original='police-1',hey='yougentle-1',ishe='elinflat-6',dontknow='yougentle-4',askedher='yougentle-3',yes='you-1',jumper='yougentle-1',sleeves='elin-2',thanks='elin-1',comeover='maj-1',johan='johan-3',
    sara='sara-1',elinname='elinflat-2',tomorrow='johan-3',group='elinkind-2',chairs='majcall-6',thankyou='youcall-3',under='elinroad2-4',when='you-2',jumped='elinroad-5',
    second='youroad-1',onfilm='youroad-5',homefirst='elinroad-4').items()}

old.work=work;old.stage=stage;old.STYLES=STYLES;old.LINES=LINES;old.CHOSEN=CHOSEN;old.AFTER={};old.NEW={**old.NEW,**NEW}

def audition(who,count):
    """Other seeds for a new voice, to choose from."""
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    model=load_model(old.model_path(dict(models=old.models),'design'));v=NEW[who]
    for n in range(int(count)):
        seed=v['seed']//100*100+n;path=work/'auditions'/f'{who}-{seed}.wav'
        if path.exists():continue
        mx.random.seed(seed);old.write(path,list(model.generate_voice_design(text=v['reference_text'],instruct=v['direction'],language='English',temperature=.7,top_p=.95,top_k=50,repetition_penalty=1.05,max_tokens=700)),
            dict(text=v['reference_text'],seed=seed,direction=v['direction']));mx.clear_cache()

def manner(x,text):
    """Beyond old.measure: words a second, how far the pitch moves in semitones, where the pauses are,
    how quiet it is between the words, and how far the voice has died away when the take ends."""
    l,on=old.level(x);i=np.flatnonzero(on);p=old.tone(x[i[0]*240:(i[-1]+2)*240]);s=12*np.log2(p/np.median(p));s=s[abs(s)<11]
    holes=[(round(a*.01,2),round(b*.01,2)) for a,b in zip(i[:-1],i[1:]) if b-a>18];rest=sum(b-a for a,b in holes)
    return dict(pace=round(len(text.split())/max(.1,(i[-1]-i[0])*.01-rest),2),moves=round(float(s.std()),1),pauses=holes,floor=round(float(np.percentile(l,4)-l.max())),end=round(float(l[-4:].max()-l.max())))
def check(only):
    """What old.check finds, and the manner of every take beside it."""
    old.check(only)
    for p in sorted((work/'takes').glob('*.wav')):
        key=p.stem.split('-')[0]
        if not only or key in only:print(f"{'*' if CHOSEN.get(key)==p.stem else ' '}{p.stem:24s}",manner(sf.read(p)[0],LINES[key][1]))

def spread(x):
    """Turn the phases with all-pass filters and keep the turn with the lowest peak. It sounds the same,
    but the pulses of a low, creaky voice no longer stand so high above its level, so less is held back."""
    out=[x]
    for turn in [(120,250,500,900),(80,160,320,640,1280),(100,200),(150,150,150),(200,400,800)]:
        y=x
        for f in turn:
            k=np.tan(np.pi*f/hz);c=(k-1)/(k+1);y=old.sosfilt([[c,1,0,1,c,0]]*2,y)
        out.append(y)
    return min(out,key=lambda y:abs(y).max())
def enter(x):
    """Some takes begin in the middle of a breath. Let it swell up to the first word, over a tenth of a second at most."""
    l,_=old.level(x);n=min(int(np.flatnonzero(l>l.max()-18)[0]*240),hz//10);x[:n]*=np.linspace(0,1,n)**2;return x
def pack():
    """Finish the chosen takes, in the order of the script."""
    script={m[1]:(m[2],m[3]) for m in re.finditer(r'^\| `(\w+)` \| (\w+) \| (.+?) \|$',(root/'Tools/Evening/README.md').read_text(),re.M) if m[2] in {l[0] for l in LINES.values()}}
    if {k:l[:2] for k,l in LINES.items()}!=script:raise ValueError('The script says otherwise: '+str({k for k in {*script,*LINES} if script.get(k)!=LINES.get(k,())[:2]}))
    out={};stage.mkdir(parents=True,exist_ok=True);(work/'lines').mkdir(parents=True,exist_ok=True)
    for key,(who,caption,*_) in LINES.items():
        x=sf.read(work/'takes'/(CHOSEN[key]+'.wav'))[0]
        x=enter(old.trim(spread(x)));want=CALL if key in CALLS else LOW if key in SOFT else PLAIN
        y=old.outdoors(x,FAR.get(key,0));n=int(.07*hz);y[-n:]*=np.linspace(1,0,n)[:,None];full=y*10**((want-old.loudness(y.mean(1)))/20)
        for _ in range(5):y=old.limit(y*10**((want-old.loudness(y.mean(1)))/20))
        held=20*np.log10(abs(full).max()/abs(y).max())
        wav=work/'lines'/(key+'.wav');sf.write(wav,y,hz,subtype='FLOAT');old.save_json(wav.with_suffix('.json'),dict(text=caption,take=CHOSEN[key]))
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(wav),'-c:a','alac','-sample_fmt','s16p','-map_metadata','-1',str(stage/(key+'.m4a'))],check=True)
        out[key]=dict(who=who,text=caption,seconds=round(len(y)/hz,3),mouth=old.lips(y.mean(1)))
        print(f"{key:10s} {CHOSEN[key]:24s} {len(y)/hz:5.2f} s  {old.loudness(y.mean(1)):6.1f} LUFS  peak {20*np.log10(abs(y).max()):5.1f} dBFS  peaks held {held:3.1f} dB",flush=True)
    (stage/'Lines.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')

if __name__=='__main__':
    step=sys.argv[1] if len(sys.argv)>1 else '';rest=sys.argv[2:];only=set(rest)
    dict(design=old.design,audition=lambda:audition(*rest),takes=lambda:old.takes(only),check=lambda:check(only),pack=pack)[step]()
