"""Record and finish the lines of the last thing in the kiosk, offline, in the same way as those of the scenes before.

Everybody here has spoken before. Their references stay as they are: Elin, "you", Maj and Anders in
Tools/Audio/voices, Nils beside Tools/Boathouses/voices.py. That script also gives the steps and the measurements.
Here is how five people talk while they do something else, and what an open beach, a small wooden kiosk
and its door do to a voice. The words are read from the table "Lines" in README.md. Change them there.

    python voices.py takes [id ...]     styles and takes, in work/tmp/kiosk/voice
    python voices.py check [id ...]     what each take says and how it is said
    python voices.py stress [id ...]    which words of a take carry the weight
    python voices.py pack [id ...]      the chosen takes, to Stage/Closing with Lines.json
    python voices.py lips               Lips.json, sound by sound, with Tools/Near/lips.py
"""
from pathlib import Path
import importlib.util,json,os,re,shutil,subprocess,sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2];here=Path(__file__).resolve().parent
work=root/'work/tmp/kiosk/voice';stage=root/'Sources/Kitchen/Stage/Closing'
(work/'tmp').mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('boats',root/'Tools/Boathouses/voices.py');boats=importlib.util.module_from_spec(spec);spec.loader.exec_module(boats)
for name in ('TMPDIR','NUMBA_CACHE_DIR','MPLCONFIGDIR','XDG_CACHE_HOME'):os.environ[name]=str(work/'tmp')
import numpy as np

NILS,ELIN,YOU,END=boats.NILS,boats.ELIN,boats.YOU,boats.END
MAJ="An old Swedish woman of sixty eight with a deep, husky, hoarse contralto voice, low pitch for a woman, rough and grainy with age. She speaks good English with a noticeable Swedish accent and Swedish melody. "
ANDERS="An older Scandinavian man of sixty two, a heavy man with a warm, gravelly, slightly nasal bass voice, a little hoarse from the sun. He speaks natural contemporary British English with a light Swedish inflection. "
# How a line may be acted: (words, seed, temperature, direction) for the design model. Nobody performs here.
# They pack, push and look for things, and say something meanwhile.
STYLES=dict(
    majbusy=("Leave that where it is. We'll do the shelves when you've had your coffee.",110100,.75,MAJ+"She is packing up her small kiosk on an ordinary Monday morning and talks over her shoulder while her hands are busy. Dry, practical, matter of fact, no fuss, not sad. Ordinary low volume."+END),
    majask=("What have you got there? Was that behind it?",110200,.75,MAJ+"She leans forward a little to see what lies on the floor of her kiosk. Mildly curious, practical, dry. Ordinary low volume."+END),
    majsmall=("I always kept a few back for him. It was no trouble.",110300,.75,MAJ+"She has a small thing in her hand and looks at it while she says something, almost to herself. Small, flat and plain, as if it was nothing. Not sad, not meaningful, no sigh, no tremble. Very quiet, close, falling."+END),
    majsmall2=("I always kept a few back for him. It was no trouble.",110307,.75,MAJ+"She has a small thing in her hand and looks at it while she says something, almost to herself. Small, flat and plain, as if it was nothing. Not sad, not meaningful, no sigh, no tremble. Very quiet, close, falling."+END),
    majsmile=("He was never any bother. Not him.",110400,.75,MAJ+"She remembers something she liked, looks up at a young man she knows and says it with the smallest smile, dry and warm. She makes nothing of it. Quiet, close, thrown away."+END),
    andersback=("Little more. Little more. Stop there. That's it.",111100,.75,ANDERS+"He walks backwards over grass with both hands on the back of a trailer and says over his shoulder, to the man at the other end, how far it is. A little out of breath, practical, slightly raised voice, not shouting."+END),
    anderschat=("Did you see that thing in the paper? Somebody sent it to my wife. She thinks they'll close the whole lake.",111200,.75,ANDERS+"He leans on a trailer and chats with two young people he knows a little. Talkative and friendly, passing on something he has heard, without making much of it. Ordinary volume."+END),
    andersask=("When did she go in there? Do you know?",111300,.75,ANDERS+"He has just thought of something and wants to know the answer. A plain, interested question to a young woman beside him. No irony, no drama, not clever. Ordinary low volume."+END),
    anderslooks=("Is that by the road? That's not far from us.",111400,.75,ANDERS+"He leans in to look at a small picture on a phone that somebody holds out to him. Low, a little absent, half to himself."+END),
    anderspush=("There's room here. You're all right, keep going.",111500,.75,ANDERS+"He pushes a heavy freezer on a trolley through a narrow room and tells the man at the other end how it looks on his side. A little strained, low, practical."+END),
    nilsoutside=("Could one of you get that gate for us?",112100,.75,NILS+"He stands outside an open door and speaks in to the people in a small shop. Practical, unhurried, a little louder than talking so that they hear him, not shouting."+END),
    nilsmoves=("All right. Come on, then. Mind your feet.",112200,.75,NILS+"He walks slowly backwards and draws a heavy freezer on a trolley towards him. A little effort in the voice, low, calm and careful, in short pieces."+END),
    nilsasks=("Are we getting on with it, then?",112300,.75,NILS+"He has stood with his foot on a trailer and listened to people talk for long enough. Dry, friendly, in no hurry, ordinary volume."+END),
    elinnotes=("That one's new. Somebody put it up today.",113100,.75,ELIN+"standing by a sign on a beach beside her brother on a grey, ordinary morning. She says what she sees, in passing. Quiet, plain, level, no drama."+END),
    elinphone=("Do you think I should ring again? Or is that too much?",113200,.75,ELIN+"She has just taken a phone down from her ear and asks her brother a practical question. Quiet, low, level. She does not show that it worries her."+END),
    youreads=("It doesn't give a date. There's only a number to ring.",114100,.75,YOU+"telling others what a notice says, in passing, on an ordinary morning. Plain, low pitch, relaxed, quiet volume."+END))

# What the model reads if that differs, and {style: number of takes}. '' is the reference itself.
LINES=dict(
    fresh=(None,{'elinnotes':8,'':5}),whatfilm=(None,{'elinnotes':8,'':5}),notsaid=(None,{'youreads':6,'':6}),
    bitmore=(None,{'andersback':10,'':4}),
    photo=("Have you seen that picture that's going round? Something yellow, off the pier. My neighbour reckons that's what's killing people.",{'anderschat':10,'':5}),
    rightplace=(None,{'anderschat':8,'':5}),inapool=(None,{'elinnotes':8,'':6}),lastweek=(None,{'andersask':12,'':6,'anderschat':4}),
    samples=(None,{'youreads':6,'':6}),results=(None,{'andersask':8,'':5}),doesntsay=(None,{'youreads':6,'':6}),
    thispool=(None,{'youreads':6,'':6}),knowher=(None,{'andersask':8,'anderslooks':5,'':4}),no=(None,{'elinnotes':6,'elinphone':5,'':6}),
    lomtjarn=("There was a man as well. At Lomshairn.",{'youreads':8,'':6}),nilsshed=(None,{'anderslooks':10,'':5}),itis=(None,{'nilsdry':8,'nilsasks':5,'':5}),
    shifting=(None,{'nilsasks':8,'nilsdry':5,'':4}),
    mind=(None,{'majbusy':10,'':5}),stackthem=(None,{'majbusy':8,'':5}),itstheshelf=(None,{'majbusy':8,'':5}),
    thedoor=(None,{'nilsoutside':8,'':5}),tome=(None,{'nilsmoves':10,'nilsheavy':5,'':3}),clearside=(None,{'anderspush':8,'':5}),gently=(None,{'nilsmoves':10,'':5}),
    years=(None,{'majsmall':8,'majbusy':5,'':5}),whatsthat=(None,{'majask':8,'':5}),thatsmine=(None,{'majask':8,'majsmile':5,'':5}),thetin=(None,{'majbusy':8,'':5}),
    broken=(None,{'majsmall':10,'majsmall2':8,'':8}),tomas=('Thomas?',{'yougentle':8,'youreads':5,'':6}),
    hisdog=(None,{'majsmall':10,'majsmall2':8,'':8}),forthedog=(None,{'yougentle':8,'youreads':5,'':6}),fussy=(None,{'majsmile':12,'majsmall':8,'':6}),
    howlong=(None,{'elinphone':10,'elinroad':5,'':6}))
# Picked from the measurements and transcripts of `check` and `stress`: all words, no click, an end that rings out,
# the weight on the right word, one voice from beginning to end that is nearest to its own reference, and of those
# the plainest. A line without an entry gets the first take of its first style.
#   broken, hisdog, fussy   the narrowest and lowest of the takes that stay in Maj's voice. The styles made for them
#                           (`majsmall`) came out higher, slower and nearer to somebody else, so it is the bare voice.
#   lastweek                rises on `swim` and comes down over `last week`, as a question does that wants an answer.
#   lomtjarn                a Swedish transcript hears Lomshärn, which is how it is said.
#   bitmore                 the one with a pause after each `more`, in which the trailer moves.
CHOSEN=dict(fresh='elinnotes-7',shifting='nilsasks-2',bitmore='anders-1',photo='anders-2',results='anders-1',lastweek='anders-5',
    knowher='anders-4',no='elinnotes-6',whatfilm='elin-1',inapool='elinnotes-1',howlong='elinphone-7',rightplace='anders-3',
    samples='you-6',notsaid='you-2',doesntsay='you-2',thispool='you-5',lomtjarn='you-5',nilsshed='anderslooks-2',itis='nilsasks-1',
    mind='maj-5',stackthem='maj-3',itstheshelf='maj-2',thetin='maj-4',whatsthat='maj-2',thatsmine='maj-5',years='maj-1',
    broken='maj-7',tomas='you-4',hisdog='maj-7',fussy='maj-5',forthedog='you-1',
    thedoor='nilsoutside-7',tome='nilsmoves-6',clearside='anders-4',gently='nilsmoves-5')

def script():
    """key: (who, words), in the order of the table."""
    lines={m[1]:(m[2],m[3]) for m in re.finditer(r'^\| `(\w+)` \| (you|elin|nils|anders|maj) \| (.+?) \| .*\|$',(here/'README.md').read_text(),re.M)}
    if list(lines)!=list(LINES):raise ValueError('The script has other lines: '+str(set(lines)^set(LINES)))
    return lines
def studio():
    """The recording tools of the scenes before, set to this one."""
    dusk=boats.beside('dusk','Tools/Evening/voices.py');old=dusk.old;said=script()
    old.work=dusk.work=work;old.stage=dusk.stage=stage;old.AFTER={};old.NEW={}
    old.LINES=dusk.LINES={k:(*said[k],read,styles) for k,(read,styles) in LINES.items()}
    old.CHOSEN=dusk.CHOSEN={k:k+'-'+CHOSEN.get(k,next(iter(LINES[k][1])) or said[k][0])+('' if k in CHOSEN else '-1') for k in LINES}
    old.STYLES={**dusk.STYLES,**boats.STYLES,**STYLES}
    # Everybody's print in one folder, as it was.
    old.cast=work/'cast';old.cast.mkdir(exist_ok=True)
    for p in [*sorted((root/'Tools/Audio/voices').iterdir()),*sorted((root/'Tools/Boathouses').glob('nils.*'))]:
        if p.suffix in ('.wav','.json') and not (old.cast/p.name).exists():shutil.copyfile(p,old.cast/p.name)
    (work/'styles').mkdir(exist_ok=True)
    for style in {s for _,styles in LINES.values() for s in styles if s}-set(STYLES):
        for kind in ('.wav','.json'):
            for home in ('work/evening/voice/styles','work/tmp/boathouses/voice/styles'):
                p=root/home/(style+kind)
                if p.exists() and not (work/'styles'/p.name).exists():shutil.copyfile(p,work/'styles'/p.name)
    return dusk,old
def references():
    """As old.references, for those who speak here."""
    out={}
    for who in ('elin','you','maj','anders','nils'):
        info=json.loads((work/'cast'/(who+'.json')).read_text())
        if STUDIO[1].digest(work/'cast'/(who+'.wav'))!=info['audio']['sha256']:raise ValueError('Changed reference: '+who)
        out[who]=info['text']
    return out
STUDIO=studio();STUDIO[1].references=references
boats.studio=lambda:STUDIO
boats.work,boats.stage,boats.here,boats.LINES,boats.CHOSEN=work,stage,here,LINES,CHOSEN

# The places.
def beach(x,metres,old):
    """An open beach under a low sky, with nobody else on it. Nothing sends anything back. Only the air
    takes a little of the top, and the ground a little of the bottom."""
    if metres>=4:x=old.sosfilt(old.butter(1,120,fs=old.hz,output='sos',btype='highpass'),x)
    return boats.two(old.shelf(x,4200,-.22*metres) if metres else x)
def away(x,metres,old):
    """The same from somebody who has turned his back. Consonants go forwards, only the chest is heard behind."""
    return beach(old.shelf(old.shelf(x,1300,-3.5),3200,-3.5),metres,old)
# The kiosk: 4.16 by 3.18 m and 2.40 m high, of thin boards, half full of cardboard. A third of the front is open.
ROOM=np.array([[-2.08,2.08],[-3.30,-.12],[.20,2.60]])
WALLS=np.array([[.62,.62],[.55,.36],[.55,.66]])                # what each sends back: by the lake and the door, back and front, floor and ceiling
def kiosk(x,mouth,ear,wet,old):
    """The first answers of the six sides, where they would come from between these two places in the room, and
    what is left between the boxes after that. Wood and cardboard keep the top for themselves."""
    mouth,ear=np.array(mouth,float),np.array(ear,float);near=np.linalg.norm(mouth-ear);n=int(.30*old.hz);h=np.zeros((n,2));t=np.arange(n)/old.hz
    for i in range(-1,2):
        for j in range(-1,2):
            for k in range(-1,2):
                turns=abs(i)+abs(j)+abs(k)
                if not 0<turns<3:continue
                at=mouth.copy();g=1.
                for axis,m in enumerate((i,j,k)):
                    if m:at[axis]=2*ROOM[axis,int(m>0)]-at[axis];g*=WALLS[axis,int(m>0)]
                d=np.linalg.norm(at-ear);pan=.35*(at-ear)[0]/d
                h[int((d-near)/boats.SPEED*old.hz)]+=g*near/d*np.sqrt([1-pan,1+pan])*(-1 if turns==1 and k else 1)
    h=old.sosfilt(old.butter(1,2300,fs=old.hz,output='sos'),h,axis=0)
    late=boats.tail(.30,.012,.034,230,2600,71,old)*.30;y=np.stack([old.fftconvolve(x,(h+late)[:,c])[:len(x)] for c in (0,1)],1)
    return boats.two(old.shelf(x,4200,-.22*near))+y*wet
IN,NICHE,FLOOR,GIVE=(-.75,-2.05,1.725),(1.66,-2.86,1.725),(.75,-1.15,1.15),(.80,-1.55,1.725)
AT_BOX,COMES,WINDOW=(-.55,-.62,1.62),(-.20,-.95,1.60),(-1.15,-1.75,1.60)
OWN=(.80,-1.52,1.45)
def inside(mouth,ear,wet=.55):return lambda x,old:kiosk(x,mouth,ear,wet,old)
def door(metres,wet=.22,ear=NICHE):
    """In the opening, or on the ramp outside. Half of the voice stays out there."""
    return lambda x,old:kiosk(old.shelf(x,3000,-.5*metres),(1.95,-1.88,1.55),ear,wet,old)
# Where each line is said: metres on the beach, or one of the places above.
PLACE=dict(fresh=1.3,whatfilm=1.4,notsaid=0,bitmore=lambda x,old:away(x,6,old),photo=1.4,rightplace=1.4,inapool=1.4,lastweek=1.4,samples=0,results=1.4,doesntsay=0,thispool=0,knowher=1.1,no=1.4,
    lomtjarn=0,nilsshed=1.1,itis=2.2,shifting=2.2,mind=inside(AT_BOX,IN),stackthem=inside(AT_BOX,IN),itstheshelf=inside(AT_BOX,IN),thedoor=door(2.2,.22,IN),tome=door(0),
    clearside=inside((1.10,-.55,1.60),NICHE,.34),gently=door(1.2,.16),years=inside(AT_BOX,FLOOR),whatsthat=inside(AT_BOX,FLOOR),thatsmine=inside(COMES,GIVE),thetin=inside(COMES,GIVE),
    broken=inside(COMES,GIVE,.50),tomas=inside(OWN,GIVE,.30),hisdog=inside(COMES,GIVE,.50),forthedog=inside(OWN,GIVE,.30),fussy=inside(COMES,GIVE,.50),howlong=1.2)
# Loudness, as at the boathouses: -13.8, and -15.3 for what is said low.
PLAIN,LOW,AWAY=-13.8,-15.3,-15.6
LEVEL=dict(bitmore=AWAY,no=LOW,itis=-14.4,years=LOW,broken=LOW,hisdog=LOW,fussy=LOW,tomas=LOW,forthedog=LOW,howlong=-14.6,fresh=-14.4)

def pack(*only):
    """Finish the chosen takes, in the order of the script."""
    dusk,old=STUDIO;import soundfile as sf
    book=stage/'Lines.json';out=json.loads(book.read_text()) if only and book.exists() else {};stage.mkdir(parents=True,exist_ok=True);(work/'lines').mkdir(exist_ok=True)
    for key,(who,words) in script().items():
        if only and key not in only:continue
        # The disk of a Mac takes `Tin` and `tin` as one file, an iPhone does not.
        for p in stage.glob('*.m4a'):
            if p.stem!=key and p.stem.lower()==key.lower():raise ValueError(f'{p.name} is in the way of {key}.m4a')
        take=old.CHOSEN[key];x=dusk.enter(old.trim(dusk.spread(sf.read(work/'takes'/(take+'.wav'))[0])));place=PLACE[key];want=LEVEL.get(key,PLAIN)
        if callable(place):x=np.concatenate((x,np.zeros(int(.08*old.hz))))      # for what the room says afterwards
        y=place(x,old) if callable(place) else beach(x,place,old)
        n=int(.07*old.hz);y[-n:]*=np.linspace(1,0,n)[:,None];full=y*10**((want-old.loudness(y.mean(1)))/20)
        for _ in range(5):y=old.limit(y*10**((want-old.loudness(y.mean(1)))/20))
        held=20*np.log10(abs(full).max()/abs(y).max());wav=work/'lines'/(key+'.wav');sf.write(wav,y,old.hz,subtype='FLOAT');old.save_json(wav.with_suffix('.json'),dict(text=words,take=take))
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(wav),'-c:a','alac','-sample_fmt','s16p','-map_metadata','-1',str(stage/(key+'.m4a'))],check=True)
        # The mouth follows the voice, not the room.
        x=x*10**((want-old.loudness(x))/20);sf.write(work/'lines'/(key+'-voice.wav'),x,old.hz,subtype='FLOAT')
        out[key]=dict(who=who,text=words,seconds=round(len(y)/old.hz,3),mouth=old.lips(x))
        print(f"{key:11s} {take:24s} {len(y)/old.hz:5.2f} s  {old.loudness(y.mean(1)):6.1f} LUFS  peak {20*np.log10(abs(y).max()):5.1f} dBFS  peaks held {held:3.1f} dB",flush=True)
    book.write_text(json.dumps({k:out[k] for k in LINES if k in out},ensure_ascii=False,separators=(',',':'))+'\n')

# What the ear of Tools/Near/lips.py does not find in its dictionary, in words that it knows.
HEARD={"nils's":'nils is','lomtjärn':'loom chairn','lomtjärn.':'loom chairn','tomas':'thomas','nils':'nils'}
def stress(*only):
    """As boats.stress, in words that the aligner knows."""
    boats.LINES={k:(' '.join(HEARD.get(w.strip('.,?'),w) for w in STUDIO[1].LINES[k][1].lower().replace('’',"'").split()),styles) for k,(_,styles) in LINES.items()};boats.stress(*only)
def lips():
    """The shape of the lips for everybody but the player, from the voice alone, without the room. The aligner
    gives up on some lines for no better reason than how much quiet there is around them. Then it gets another amount."""
    import soundfile as sf
    from scipy.signal import resample_poly
    tool=boats.beside('lips_tool','Tools/Near/lips.py');tool.HEARD.update(HEARD);book=json.loads((stage/'Lines.json').read_text());out={}
    def alone(clip,rate):
        x,hz=sf.read(work/'lines'/(Path(clip).stem+'-voice.wav'));x=resample_poly(x,rate//8000,hz//8000);n=room*rate//30;x=np.concatenate((np.zeros(n),x,np.zeros(n)));return x+np.random.default_rng(1).normal(size=len(x))*1e-4
    tool.sound=alone
    for key,(who,words) in script().items():
        if who=='you':continue
        count=len(book[key]['mouth'])
        for room in (9,6,12,15,3,0):                                # in pictures, thirty a second
            try:*_,rows,sounds=tool.shapes(('Closing',key,words,count+2*room));break
            except subprocess.CalledProcessError:continue
        else:raise ValueError('The aligner cannot follow '+key)
        out[key]=rows[room:room+count];print(f'{key:11s} {who:6s} {count:3d} pictures, most',np.max(out[key],0),sounds,flush=True)
    (stage/'Lips.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n')

if __name__=='__main__':
    step,rest=(sys.argv[1],sys.argv[2:]) if len(sys.argv)>1 else ('',[])
    dict(takes=lambda *k:STUDIO[1].takes(set(k)),check=boats.check,stress=stress,pack=pack,lips=lips)[step](*rest)
