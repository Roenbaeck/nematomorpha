"""Cast, record and finish the 34 lines of scene 2, offline, with the MLX tools of Unmake My Day.

Six new voices are designed from descriptions. Elin and "you" keep their approved references.
A cloned voice repeats the calm of its reference, so nobody would ever shout. The shouts are
therefore made in two steps: the design model acts a similar line at full strength, and the
base model goes on from that sound with the speaker print of the real reference.

    python voices.py design             the references in Tools/Audio/voices
    python voices.py takes [id ...]     styles and takes, in work/shallows/voice
    python voices.py check [id ...]     what each take says and how it is said
    python voices.py pack               the chosen takes, to Stage/Shallows with Lines.json
"""
from pathlib import Path
import hashlib,json,math,os,re,shutil,subprocess,sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
studio=Path(os.environ.get('UNMAKE',root.parent/'GitHub/unmakemyday')).resolve()
sys.path.insert(0,str(studio/'Tools/Audio'))
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
import numpy as np
import soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve,resample_poly
from generate_audition import synthesise,model_path,digest,save_json
from check_transcripts import word_errors
cast=root/'Tools/Audio/voices';work=root/'work/shallows/voice';stage=root/'Sources/Kitchen/Stage/Shallows'
models=json.loads((studio/'Tools/Audio/cast.json').read_text())['models']
hz=24000

NEW=dict(
    sara=dict(seed=54035,reference_text="I was standing over there, in the shallow part. I turned round and he was just gone. I kept thinking he would come up again.",
        direction="A Scandinavian woman of thirty five with a deep, warm, slightly husky alto voice, low pitch, speaking natural contemporary British English with a light Swedish inflection. Everyday and unpolished. She is standing wrapped in a blanket, cold, tired and shaken but holding together. Natural restrained film acting, ordinary speaking volume. Dry clean recording, no background."),
    johan=dict(seed=41040,reference_text="I ran in from the sand. It isn't deep there, it only comes up to here. We must have walked past him three or four times.",
        direction="A Scandinavian man of forty speaking natural contemporary British English with a light Swedish inflection. A broad chested, low, slightly rough baritone voice. Practical and direct, a man who works with his hands. He is out of breath, worn out and quiet after great effort. Natural restrained film acting, ordinary speaking volume. Dry clean recording, no background."),
    anders=dict(seed=43062,reference_text="I said something to him when he walked past me. He didn't turn his head. I thought he had dropped his keys or something.",
        direction="An older Scandinavian man of sixty two speaking natural contemporary British English with a light Swedish inflection. A heavy man with a warm, gravelly, slightly nasal bass voice, unhurried and friendly, a little hoarse from the sun. Everyday talk on a beach, natural film acting, ordinary speaking volume. Dry clean recording, no background."),
    nour=dict(seed=51019,reference_text="I was just unlocking my bike. Then somebody shouted, and everyone was running. I waved at them from the gate so they would find us.",
        direction="A nineteen year old woman with a relaxed, low, slightly husky alto voice, speaking natural contemporary British English with a very light Swedish inflection. An ordinary grown young woman, not a child and not a cartoon, slightly deadpan. She is a little out of breath and nervous, talking to a stranger on a road by the woods. Natural film acting, everyday and unpolished, ordinary speaking volume, low pitch. Dry clean recording, no background."),
    medic=dict(seed=44038,reference_text="All right, we'll take over here. You've done really well. Can you tell me how long he was under the water?",
        direction="A Scandinavian man of about thirty eight, an ambulance paramedic, speaking natural contemporary British English with a light Swedish inflection. A steady, clear, low mid-range male voice. Calm, focused, brief and kind, working with his hands while he talks. Natural film acting, no broadcast tone, ordinary speaking volume. Dry clean recording, no background."),
    operator=dict(seed=42045,reference_text="I'm sending an ambulance to you now. Stay where you are and keep talking to me. Is anybody in the water looking for him?",
        direction="A Swedish woman of forty five, an emergency call operator, speaking fluent contemporary British English with a very light Swedish inflection. A low, calm, warm, steady female voice. Professional and attentive, quick without hurrying, completely present. She has done this for twenty years. Natural, plain, no broadcast tone, no sales tone. Close headset microphone, dry clean recording, no background."))

# How a line may be acted: (words, seed, temperature, direction) for the design model.
ACROSS="shouting across a lake as loud as {} can, frightened and urgent, voice strained and raw. Very loud, high effort, short. British English with a light Swedish inflection. Real fear, outdoors, not theatrical, no reading."
SARA="A Scandinavian woman of thirty five with a deep, husky alto voice, screaming for help across a lake. Terrified, panicking, voice cracking, very loud, raw and urgent. British English with a light Swedish inflection. Real panic, outdoors, not theatrical."
JOHAN="A Scandinavian man of forty with a low rough baritone voice, shouting across a lake, out of breath, straining under a heavy weight, desperate and urgent. Very loud, hoarse, raw. British English with a light Swedish inflection. Real, outdoors, not theatrical."
NOUR="A nineteen year old woman with a low husky alto voice, calling back across a lawn while she already runs, out of breath, loud, scared and eager to help. British English with a very light Swedish inflection. Real, outdoors, not theatrical, no reading."
PHONE="A man in his early thirties with a warm low voice, on the phone to the emergency services. Tense, quick, controlled, out of breath, frightened but making himself clear. Speaks up over the open air, low pitch. Natural British English with a light Scandinavian inflection. Real, not theatrical, no reading. Close dry recording."
PANT="{}, exhausted after swimming and lifting. {} does not speak. Only heavy open-mouthed breathing, panting in and out, close to the microphone. No words, no voice, only breath. Real, not theatrical. Dry recording, no background."
STYLES=dict(
    elinfar=("Here! He went down here, by the white board!",61400,.8,"A woman of twenty eight with a light, slightly airy voice, "+ACROSS.format('she')),
    elincall=("Hey! Are you okay?",63300,.8,"A woman of twenty eight with a light, slightly airy voice, "+ACROSS.format('she')),
    youfar=("You, by the bikes! Can you meet the ambulance at the gate?",63600,.8,"A man in his early thirties with a warm low voice, "+ACROSS.format('he')),
    youphone=("I need an ambulance. Somebody has gone under the water, he's not coming up. We're at the beach.",66100,.75,PHONE),
    youphone2=("I need an ambulance. Somebody has gone under the water, he's not coming up. We're at the beach.",67100,.75,PHONE),
    sarafar=("Help! Somebody help!",62100,.8,SARA),
    saranear=("He's not coming up!",64000,.8,SARA),
    saracold=("He just stood there. Then I looked again. I don't know how long.",66300,.75,"A Scandinavian woman of thirty five with a deep, husky alto voice, soaked and freezing, wrapped in a blanket, shivering, breath unsteady, teeth nearly chattering. In shock, flat and exhausted, answering a question. Low volume, low pitch. British English with a light Swedish inflection. Natural restrained film acting, close dry recording."),
    johanfar=("We've got him! We've got him! Where is she?",42540,.8,"A broad chested "+JOHAN[2:]),
    johanask=("Where is she? The girl who was with us?",61100,.8,"A broad chested "+JOHAN[2:]),
    johancount=("Twenty-one. Twenty-two. Twenty-three. Twenty-four. Twenty-five.",66500,.75,"A broad chested Scandinavian man of forty with a low rough baritone voice, counting aloud in a steady rhythm while he presses hard with both arms, one number for every push. Out of breath, strained, concentrated, exhausted, breathing between the numbers. British English with a light Swedish inflection. Real, not theatrical. Close dry recording."),
    # Six numbers in 3.5 s, the pace of the presses.
    johanquick=("twenty-one twenty-two twenty-three twenty-four twenty-five twenty-six",67200,.75,"A broad chested man of forty with a low rough baritone voice, counting under his breath very fast and evenly like a drum, three numbers a second, no pauses, low pitch, not shouting, out of breath from hard work. British English. Real, not theatrical. Close dry recording."),
    andersfar=("Hey! Over here! Tell them to come down by the gate!",64100,.8,"An older Scandinavian man of sixty two with a gravelly bass voice, bellowing across a beach as loud as he can, alarmed and urgent, trying to be heard by someone on the phone. Very loud, hoarse, raw. British English with a light Swedish inflection. Real, outdoors, not theatrical."),
    anderscall=("Hello there! Is it cold today?",66700,.75,"An older Scandinavian man of sixty two with a warm gravelly bass voice, sitting on a towel on a beach, calling out in a friendly way to a stranger who walks past ten metres away. Raised voice, relaxed, amused, curious. British English with a light Swedish inflection. Real, outdoors, not theatrical."),
    nourfar=("Yes! I'm going!",61800,.8,NOUR),
    nourfar2=("I'll go up to the gate and meet them!",63900,.8,NOUR),
    # Breath for sound.py. No words.
    breathman=("Hah... hah... hah... hah... hah...",70010,.8,PANT.format("A broad chested man of forty with a low voice","He")),
    breathwoman=("Huff... huff... huff... huff...",70021,.8,PANT.format("A woman of thirty five","She")),
    effortman=("Hhh... hhh... hhh... hhh... hhh...",70000,.8,PANT.format("A broad chested man of forty with a low voice","He")))

# A take that struck the right note can serve as the style of others.
AFTER=dict(elinmid='okay-elinfar-6',youtense='gone-youphone2-2')

# id: who, caption, what the model reads if that differs, {style: number of takes}. '' is the reference itself.
LINES=dict(
    lost=('anders',"Lost something?",None,{'anderscall':5,'':2}),
    looking=('elin',"What’s he looking at?",None,{'':6}),
    standing=('elin',"No, look at him. He’s just standing there.",None,{'':6}),
    still=('elin',"He’s just standing there.",None,{}),
    notnow=('elin',"Not now. Look.",None,{'':6}),
    went=('elin',"Where did he go?",None,{'':8,'elinmid':3}),
    okay=('elin',"Hey! Are you okay?",None,{'elincall':7,'elinfar':8}),
    other=('anders',"He’ll come up on the other side!",None,{'anderscall':8}),
    check=('elin',"Can you see him over there?",None,{'':8,'elinmid':4}),
    empty=('you',"No. There’s nobody here.",None,{'':8,'youphone2':2}),
    long=('elin',"How long has he been under?",None,{'':10,'elinmid':3}),
    up=('sara',"He’s not coming up!",None,{'saranear':4,'sarafar':4}),
    help=('sara',"Help! Somebody help!",None,{'sarafar':6}),
    what=('operator',"One one two. What’s happened?",None,{'':6}),
    gone=('you',"A man’s gone under, by the pier. He hasn’t come up.",None,{'youphone':4,'youphone2':4}),
    where=('operator',"Can you see where he went under?",None,{'':5}),
    there=('you',"There! By the white board!",None,{'youfar':6}),
    here=('elin',"Here! He went down here, by the white board!",None,{'elinfar':4,'elincall':5,'elinmid':18}),
    coming=('operator',"Help is on the way. Stay on the line with me.",None,{'':5}),
    place=('operator',"Where exactly are you?",None,{'':5}),
    address=('you',"Talluddsbadet, the beach. The access road is Talluddsvägen.",None,{'youphone':4,'youphone2':4,'':2,'youtense':8}),
    local=('anders',"Talluddsvägen! Tell them Talluddsvägen!",None,{'andersfar':8}),
    gate=('operator',"Good. Can somebody go up to the road and meet the ambulance?",None,{'':5}),
    ask=('you',"You, by the bikes! Can you meet the ambulance at the gate?",None,{'youfar':6}),
    going=('nour',"Yes! I’m going!",None,{'nourfar':5,'nourfar2':3}),
    offer=('nour',"I’ll go up to the gate and meet them!",None,{'nourfar':3,'nourfar2':5}),
    got=('johan',"We’ve got him!",None,{'johanfar':14}),
    keep=('operator',"Keep going. Hard and fast, in the middle of his chest.",None,{'':5}),
    count=('johan',"Eleven. Twelve. Thirteen. Fourteen.","eleven twelve thirteen fourteen",{'johanquick':10,'johancount':3}),
    near=('operator',"They’re with you any moment now. You’re doing everything right.",None,{'':5}),
    who=('medic',"Who was in the water with him?",None,{'':6}),
    me=('sara',"I was. And him. And a girl.",None,{'saracold':8,'':2}),
    whereis=('johan',"Where is she? The girl who was with us?",None,{'johanask':4,'johanfar':4}),
    elin=('you',"Elin?","Eelin?",{'':8}))
SHOUTS='okay other up help there here local going got whereis ask offer'.split()

def references():
    """The approved print of every voice, as wav and text."""
    out={}
    for who in ['elin','you',*NEW]:
        info=json.loads((cast/(who+'.json')).read_text())
        if digest(cast/(who+'.wav'))!=info['audio']['sha256']:raise ValueError('Changed reference: '+who)
        out[who]=info['text']
    return out
def design():
    catalog=dict(models=models,language='English',speakers=NEW,lines=[])
    synthesise(catalog,work,'design',{w for w in NEW if not (cast/(w+'.wav')).exists()} or {'-'},None)
    for who in NEW:
        for kind in ('.wav','.json'):
            if not (cast/(who+kind)).exists():shutil.copyfile(work/'references'/(who+kind),cast/(who+kind))
def write(path,results,info):
    x=np.concatenate([np.asarray(r.audio).reshape(-1) for r in results])
    if len(x)<hz//10 or not np.isfinite(x).all():print('No sound from',path.name);return
    path.parent.mkdir(parents=True,exist_ok=True);sf.write(path,x,hz,subtype='FLOAT');save_json(path.with_suffix('.json'),{**info,'seconds':len(x)/hz,'sha256':digest(path)});print(path.name,round(len(x)/hz,2),flush=True)
def takes(only):
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    same=dict(top_p=.95,top_k=50,repetition_penalty=1.05)
    want={s for k,l in LINES.items() if not only or k in only for s in l[3] if s and s not in AFTER}|({s for s in STYLES if s[:6] in('breath','effort')} if not only else set())
    missing=[s for s in want if not (work/'styles'/(s+'.wav')).exists()]
    if missing:
        model=load_model(model_path(dict(models=models),'design'))
        for s in missing:
            text,seed,heat,direction=STYLES[s];mx.random.seed(seed)
            write(work/'styles'/(s+'.wav'),list(model.generate_voice_design(text=text,instruct=direction,language='English',temperature=heat,max_tokens=300,**same)),dict(text=text,seed=seed,temperature=heat,direction=direction))
        del model;mx.clear_cache()
    texts=references();model=load_model(model_path(dict(models=models),'lines'));print_of=model.extract_speaker_embedding;prints={}
    for key,(who,caption,read,styles) in LINES.items():
        if only and key not in only:continue
        for style,count in styles.items():
            for n in range(1,count+1):
                path=work/'takes'/f'{key}-{style or who}-{n}.wav';text=(read or caption).replace('’',"'")
                if path.exists() and json.loads(path.with_suffix('.json').read_text())['read']==text:continue
                if who not in prints:prints[who]=print_of(mx.array(sf.read(cast/(who+'.wav'),dtype='float32')[0]));mx.eval(prints[who])
                model.extract_speaker_embedding=lambda audio,sr=hz,p=prints[who]:p
                seed=int(hashlib.sha256(f'{key} {style} {n}'.encode()).hexdigest()[:7],16);heat=.8 if style else .75;mx.random.seed(seed)
                source=work/'takes'/(AFTER[style]+'.wav') if style in AFTER else work/'styles'/(style+'.wav') if style else cast/(who+'.wav')
                words=LINES[AFTER[style].split('-')[0]][1].replace('’',"'") if style in AFTER else STYLES[style][0] if style else texts[who]
                write(path,list(model.generate(text=text,lang_code='English',ref_audio=str(source),ref_text=words,temperature=heat,max_tokens=260,**same)),
                      dict(text=caption,read=text,voice=who,style=style or None,seed=seed,temperature=heat));mx.clear_cache()

def rows(x,size,hop):
    if len(x)<size:x=np.pad(x,(0,size-len(x)))
    return np.lib.stride_tricks.sliding_window_view(x,size)[::hop]
def level(x):
    """Loudness of every 10 ms in dB, and where there is speech."""
    l=10*np.log10(np.mean(rows(x,480,240)**2,1)+1e-12);return l,l>l.max()-32
def tone(x,lo=65,hi=800):
    """The pitch of every voiced 10 ms, after YIN."""
    size=1024;m=int(hz/lo)+2;out=[]
    for a in rows(x,size+m,240):
        if np.sqrt(np.mean(a*a))<.012:continue
        a=a-a.mean();c=np.fft.irfft(np.fft.rfft(a[:size],4096).conj()*np.fft.rfft(a,4096),4096)[:m];e=np.concatenate(([0],np.cumsum(a*a)));e=e[size:size+m]-e[:m]
        d=np.maximum(0,e[0]+e-2*c);q=np.ones(m);q[1:]=d[1:]*np.arange(1,m)/np.maximum(np.cumsum(d[1:]),1e-12);w=np.flatnonzero(q[int(hz/hi):-1]<.18)
        if len(w):
            k=int(w[0])+int(hz/hi)
            while k+1<m and q[k+1]<q[k]:k+=1
            out.append(hz/k)
    return np.array(out) if out else np.zeros(1)
def measure(x):
    """`effort` is the energy from 1 to 5 kHz over that below, in dB. It rises as people raise their voice."""
    l,on=level(x);i=np.flatnonzero(on);y=x[i[0]*240:(i[-1]+2)*240];p=tone(y);S=np.abs(np.fft.rfft(rows(y,1024,512)*np.hanning(1024),axis=1))**2;f=np.fft.rfftfreq(1024,1/hz)
    jumps=np.abs(np.diff(y));return dict(seconds=round(len(y)/hz,2),level=round(float(10*np.log10(np.mean(y*y))),1),pitch=round(float(np.median(p))),high=round(float(np.percentile(p,95))),
        effort=round(float(10*np.log10(S[:,(f>=1000)&(f<5000)].sum()/S[:,(f>=50)&(f<1000)].sum())),1),gap=round(float(np.diff(i).max()*.01) if len(i)>1 else 0,2),
        tail=round((len(x)-(i[-1]+2)*240)/hz,2),clip=round(float(abs(x).max()),2),click=round(float(jumps.max()/(np.sqrt(np.mean(y*y))+1e-9)),1))
def check(only):
    """Words by Whisper, likeness to the reference by speaker print, and the measurements above."""
    import mlx.core as mx
    from mlx_audio.stt import load
    from mlx_audio.tts.utils import load_model
    book=work/'check.json';seen=json.loads(book.read_text()) if book.exists() else {}
    files=[p for p in sorted((work/'takes').glob('*.wav')) if seen.get(p.stem,{}).get('sha256')!=digest(p)]
    if files:
        hub=studio/'.build/voice-audition/hf-cache/hub';ear=load(next((hub/'models--mlx-community--whisper-large-v3-turbo-asr-fp16/snapshots').iterdir()));model=load_model(model_path(dict(models=models),'lines'))
        prints=lambda p:np.array(model.extract_speaker_embedding(mx.array(sf.read(p,dtype='float32')[0]))).reshape(-1).astype(float)
        for p in files:
            info=json.loads(p.with_suffix('.json').read_text());said={l:ear.generate(str(p),language=l,temperature=0.,return_timestamps=False,verbose=False).text.strip() for l in (('en','sv') if re.search('Tallu|Eelin|Yohan',info['read']) else ('en',))}
            seen[p.stem]=dict(sha256=digest(p),said=said,wrong=word_errors(info['text'],said['en'])['word_edits'],**measure(sf.read(p)[0]),print=prints(p).round(4).tolist())
        for who in ['elin','you',*NEW]:seen['='+who]=dict(print=prints(cast/(who+'.wav')).round(4).tolist())
        save_json(book,seen)
    mean=np.mean([seen['='+w]['print'] for w in ['elin','you',*NEW]],0);like=lambda a,b:float((a-mean)@(b-mean)/np.linalg.norm(a-mean)/np.linalg.norm(b-mean))
    for p in sorted((work/'takes').glob('*.wav')):
        key,_,n=p.stem.split('-')
        if only and key not in only:continue
        r=seen[p.stem];who=LINES[key][0];own=like(np.array(r['print']),np.array(seen['='+who]['print']));print(f"{'*' if CHOSEN.get(key)==p.stem else ' '}{p.stem:22s} {r['seconds']:5.2f}s {r['level']:6.1f} dB pitch {r['pitch']:3d} to {r['high']:3d} effort {r['effort']:5.1f} gap {r['gap']:.2f} tail {r['tail']:.2f} click {r['click']:4.1f} like {own:+.2f} wrong {r['wrong']}",' | '.join(r['said'].values()))

# Metres from the player. Nought is the player's own voice, None comes out of the phone.
FAR=dict(lost=10,local=9,up=8,help=8,going=8,offer=6,got=7,other=9,okay=5,went=3,check=2.5,long=2.5,empty=0,here=5,whereis=4,standing=3,still=3,looking=3,notnow=2,count=3,me=2.5,who=2.5,gone=0,there=0,address=0,ask=0,elin=0)
# Loudness. Goggles.m4a and Approval.m4a in Stage/Pier lie at -12.9 and -12.6.
PLAIN,LOUD,LOW=-12.8,-10.2,-14.5
SOFT='count me elin notnow'.split()

def shelf(x,f,db,q=.7071752,high=True):
    k=np.tan(np.pi*f/hz);v=10**(db/20);w=v**.4996667741545416;a=1+k/q+k*k
    b=[(v+w*k/q+k*k)/a,2*(k*k-v)/a,(v-w*k/q+k*k)/a] if high else [1,-2,1]
    return sosfilt([[*b,1,2*(k*k-1)/a,(1-k/q+k*k)/a]],x)
def loudness(x):
    """After ITU BS.1770 for two equal channels, also for calls too short for the usual meter."""
    y=shelf(shelf(x,1681.97445,3.99984385),38.1354709,0,.5003270373,False);n=min(int(.4*hz),len(y));p=np.mean(rows(y,n,max(1,n//4))**2,1)*2;l=-.691+10*np.log10(p+1e-12)
    keep=l>-70;keep&=l>-.691+10*np.log10(p[keep].mean())-10;return float(-.691+10*np.log10(p[keep].mean()))
def limit(x,top=.86):
    """Hold the peaks back over a few milliseconds, without clipping. Both ears alike."""
    n=int(.004*hz);g=np.minimum(1,top/np.maximum(abs(x).max(1),1e-9));g=np.lib.stride_tricks.sliding_window_view(np.pad(g,(n,n),constant_values=1),2*n+1).min(1)
    return x*np.convolve(np.pad(g,(n//2,n//2),mode='edge'),np.ones(n//2*2+1)/(n//2*2+1),'valid')[:,None]
def trim(x):
    x=sosfilt(butter(2,75,fs=hz,output='sos',btype='highpass'),x);l,_=level(x);i=np.flatnonzero(l>l.max()-38);a=int(i[0]*240-.04*hz);b=int((i[-1]+2)*240+.12*hz)
    x=np.pad(x,(max(0,-a),max(0,b-len(x))))[max(0,a):max(0,a)+b-a];n=int(.012*hz);m=int(.09*hz);x[:n]*=np.linspace(0,1,n);x[-m:]*=np.linspace(1,0,m)**1.5;return x
def bell(x,frequency,q,db):
    """Peaking EQ for the phone's speaker and enclosure."""
    w=2*np.pi*frequency/hz
    a=10**(db/40)
    alpha=np.sin(w)/(2*q)
    b=-2*np.cos(w)
    d=1+alpha/a
    return sosfilt([[(1+alpha*a)/d,b/d,(1-alpha*a)/d,1,b/d,(1-alpha/a)/d]],x)

def telephone(x,seed):
    """112 only. A narrowband call played on speakerphone, heard above the water."""
    # Level the headset signal before transmission. Leave breaths and pauses quiet.
    x=sosfilt(butter(4,295,fs=hz,output='sos',btype='highpass'),x)
    power=sosfilt(butter(1,11,fs=hz,output='sos'),x*x)
    x=x*(np.maximum(power,.009**2)/.10**2)**-.26
    x=sosfilt(butter(6,3330,fs=hz,output='sos'),x)

    # An 8 kHz round trip with mu-law quantization. Return exactly as many
    # samples as we received so the caller, captions and tap windows stay in sync.
    phone=resample_poly(x,1,3)
    phone=np.tanh(.235*phone/max(1e-8,np.sqrt(np.mean(phone**2))))
    code=np.rint(127*np.sign(phone)*np.log1p(255*abs(phone))/np.log(256))
    decoded=np.sign(code)*np.expm1(abs(code)*np.log(256)/127)/255
    x=resample_poly(decoded,3,1)[:len(x)]

    # Keep consonants clear on a second small speaker when the game runs on a phone.
    x+=np.random.default_rng(seed).normal(0,.003,len(x))
    x=sosfilt(butter(4,[490,3020],fs=hz,output='sos',btype='bandpass'),x)
    x=bell(x,850,1.35,-3.5)
    x=bell(x,1710,1.25,4.8)
    x=bell(x,2460,2.1,5.1)
    x=np.tanh(.275*x/max(1e-8,np.sqrt(np.mean(x*x))))
    return sosfilt(butter(6,[455,3180],fs=hz,output='sos',btype='bandpass'),x)
def outdoors(x,metres,seed=0):
    """One bounce off the water and the faint, late answer of the trees. Further away means duller and wetter."""
    if metres>=4:
        x=sosfilt(butter(1,130,fs=hz,output='sos',btype='highpass'),x);k=max(1,int(2*1*1.6/metres/343*hz));x=x+np.concatenate((np.zeros(k),x[:-k]))*-.12
    if metres:x=shelf(x,4200,-.28*metres)
    out=np.stack((x,x),1);size=.010+.0085*metres;n=int(.42*hz);t=np.arange(n)/hz;near=.055+.004*metres
    for ch in (0,1):
        r=np.random.default_rng(7*ch+3).normal(size=n)*np.where(t>near,np.exp(-(t-near)/.075),0);r=sosfilt(butter(2,[350,2400],fs=hz,output='sos',btype='bandpass'),r);out[:,ch]+=fftconvolve(x,r/np.sqrt(np.sum(r*r)))[:len(x)]*size*3
    return out
def lips(x):
    """As lips() in Tools/Opening/sound.py: 30 values a second, 0 to 1."""
    r=[np.sqrt(np.mean(c**2)) for c in np.array_split(x,round(len(x)*30/hz))];return np.clip(np.array(r)*5.3-.073,0,.92).round(3).tolist()
def pack():
    """Finish the chosen takes, in the order of the script."""
    script={m[1]:(m[2],m[3]) for m in re.finditer(r'^\| `(\w+)` \| (\w+) \| (.+?) \|$',(root/'Tools/Shallows/README.md').read_text(),re.M)}
    out={};stage.mkdir(parents=True,exist_ok=True);(work/'lines').mkdir(parents=True,exist_ok=True)
    for key,(who,caption,*_) in LINES.items():
        if script.get(key)!=(who,caption):raise ValueError(f'The script says otherwise: {key} {script.get(key)}')
        x=sf.read(work/'takes'/(CHOSEN[key]+'.wav'))[0]
        if key in FROM:x=x[int(FROM[key]*hz):]
        x=trim(x);want=LOUD if key in SHOUTS else LOW if key in SOFT else PLAIN
        if who=='operator':x=telephone(x,sum(map(ord,key)));want-=1
        y=outdoors(x,FAR[key]) if who!='operator' else np.stack((x,x),1);y[-int(.07*hz):]*=np.linspace(1,0,int(.07*hz))[:,None];full=y*10**((want-loudness(y.mean(1)))/20)
        for _ in range(5):y=limit(y*10**((want-loudness(y.mean(1)))/20))
        held=20*np.log10(abs(full).max()/abs(y).max())
        wav=work/'lines'/(key+'.wav');sf.write(wav,y,hz,subtype='FLOAT')
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(wav),'-c:a','alac','-sample_fmt','s16p','-map_metadata','-1',str(stage/(key+'.m4a'))],check=True)
        out[key]=dict(who=who,text=caption,seconds=round(len(y)/hz,3),mouth=lips(y.mean(1)))
        print(f"{key:9s} {CHOSEN[key]:22s} {len(y)/hz:5.2f} s  {loudness(y.mean(1)):6.1f} LUFS  peak {20*np.log10(abs(y).max()):5.1f} dBFS  peaks held {held:3.1f} dB",flush=True)
    (stage/'Lines.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')

# Picked from the measurements and transcripts of `check`.
CHOSEN=dict(lost='lost-anders-2',looking='looking-elin-5',standing='standing-elin-2',still='standing-elin-2',notnow='notnow-elin-5',went='went-elin-8',okay='okay-elinfar-6',other='other-anderscall-8',check='check-elin-2',empty='empty-you-5',long='long-elin-6',
    up='up-sarafar-2',help='help-sarafar-3',what='what-operator-2',gone='gone-youphone2-2',where='where-operator-2',there='there-youfar-6',here='here-elinmid-4',
    coming='coming-operator-2',place='place-operator-1',address='address-youtense-6',local='local-andersfar-4',gate='gate-operator-4',ask='ask-youfar-6',
    going='going-nourfar2-2',offer='offer-nourfar2-5',got='got-johanfar-6',keep='keep-operator-4',count='count-johanquick-3',near='near-operator-3',
    who='who-medic-1',me='me-saracold-5',whereis='whereis-johanfar-2',elin='elin-you-6')

# The second half of a take, from the middle of the pause before it.
FROM=dict(still=1.53)

if __name__=='__main__':
    step=sys.argv[1] if len(sys.argv)>1 else '';only=set(sys.argv[2:])
    dict(design=design,takes=lambda:takes(only),check=lambda:check(only),pack=pack)[step]()
