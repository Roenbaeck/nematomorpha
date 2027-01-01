"""The painted sheet once more, with what the closed kiosk needs: writes Closing/Signs.jpg.

    /usr/bin/python3 Tools/Closing/signs.py

signs.swift in Tools/Opening paints the sheet for the whole beach and leaves some brown places free. Here they get the
council's notice, a child's drawing, the skin of a wafer cone, a calendar, stickers, and tape somebody
has written on. Everything else stays as it is. Where they lie is in tiles.py.
"""
from pathlib import Path
import math, random, sys
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from tiles import TILES, TURNED
root=Path(__file__).resolve().parents[2];FREE=(138,129,114);S=4
PAPER=(246,246,243);INK=(28,31,34);BLUE=(18,52,112)
def font(name,size,index=0):
    for f in (f'/System/Library/Fonts/Supplemental/{name}',f'/System/Library/Fonts/{name}'):
        if Path(f).exists():return ImageFont.truetype(f,size,index=index)
    raise SystemExit('No font '+name)
def noise(rng,w,h,cell):
    """Soft blotches between 0 and 1."""
    g=rng.random((max(2,h//cell+2),max(2,w//cell+2)));return np.asarray(Image.fromarray((g*255).astype('uint8')).resize((w,h),Image.BICUBIC)).astype(float)/255
def centred(d,x,y,text,f,c):b=d.textbbox((0,0),text,font=f);d.text((x-(b[0]+b[2])/2,y),text,font=f,fill=c)
def wrapped(d,x,y,width,text,f,c,step):
    line=''
    for word in text.split():
        if d.textlength((line+' '+word).strip(),font=f)>width:d.text((x,y),line,font=f,fill=c);y+=step;line=word
        else:line=(line+' '+word).strip()
    d.text((x,y),line,font=f,fill=c);return y+step
def notice(sheet):
    """A3, upright, laminated. The words are those of README.md."""
    w,h=1188,1680;im=Image.new('RGB',(w,h),PAPER);d=ImageDraw.Draw(im)
    arms=sheet.crop((1794,2066,1918,2190)).resize((250,250),Image.LANCZOS);im.paste(arms,(80,64))
    d.text((352,112),'KOMMUNEN',font=font('GillSans.ttc',92,1),fill=INK);d.text((354,214),'Miljökontoret',font=font('GillSans.ttc',66),fill=(70,74,78))
    d.rectangle((0,350,w,574),fill=(186,30,34));centred(d,w/2,376,'BADFÖRBUD',font('Arial Bold.ttf',168),(252,250,246))
    bold,plain=font('Arial Bold.ttf',84),font('Arial.ttf',74);y=628
    y=wrapped(d,80,y,1040,'Badplatsen är tills vidare stängd för bad.',bold,INK,98)+34
    y=wrapped(d,80,y,1040,'Kommunen undersöker uppgifter om en hinna på vattnet. Prover har tagits.',plain,INK,88)+34
    y=wrapped(d,80,y,1040,'Bryggan är avstängd. Stranden är öppen.',bold,INK,98)
    d.rectangle((80,1486,w-80,1490),fill=(150,154,158));small=font('Arial.ttf',58);d.text((80,1512),'Måndag 31 augusti',font=small,fill=INK);d.text((80,1582),'Miljökontoret 0980-319 212',font=small,fill=INK)
    assert y<1480,y;return im
def crayon(im,rng,points,width,c,strong=.92,seed=0):
    """A stroke of a wax crayon: it skips the hollows of the paper, and the hand is not steady."""
    pts=np.asarray(points,float);step=np.linalg.norm(np.diff(pts,axis=0),axis=1);s=np.concatenate([[0],np.cumsum(step)]);n=max(4,int(s[-1]/5));t=np.linspace(0,s[-1],n)
    q=np.stack([np.interp(t,s,pts[:,k]) for k in (0,1)],-1);sway=np.cumsum(rng.normal(0,.35,(n,2)),0);sway-=np.linspace(0,1,n)[:,None]*sway[-1];q+=sway
    mask=Image.new('L',im.size,0);d=ImageDraw.Draw(mask);press=1+.22*np.sin(np.linspace(0,rng.uniform(4,11),n)+rng.uniform(0,6))
    for (x,y),k in zip(q,press):r=width*k/2;d.ellipse((x-r,y-r,x+r,y+r),fill=255)
    m=np.asarray(mask.filter(ImageFilter.GaussianBlur(1.2))).astype(float)/255*strong*np.clip((GRAIN-.30)*4.2,0,1);a=np.asarray(im).astype(float);im.paste(Image.fromarray((a*(1-m[...,None])+np.array(c)*m[...,None]).astype('uint8')))
def scribble(im,rng,poly,c,width=15,gap=17,angle=.5,strong=.80):
    """Colours in the way a child does it: back and forth in one go, over the line here and there."""
    p=np.asarray(poly,float);u=np.array([math.cos(angle),math.sin(angle)]);v=np.array([-u[1],u[0]]);a,b=p@u,p@v;path=[];side=0
    for y in np.arange(b.min()+gap*.4,b.max(),gap):
        cross=[]
        for i in range(len(p)):
            b0,b1=b[i-1],b[i]
            if (b0<=y)!=(b1<=y):cross.append(a[i-1]+(a[i]-a[i-1])*(y-b0)/(b1-b0))
        if len(cross)<2:continue
        lo,hi=min(cross)-rng.uniform(-10,9),max(cross)+rng.uniform(-10,9);ends=[lo,hi] if side%2==0 else [hi,lo];side+=1
        path+=[u*ends[0]+v*(y+rng.uniform(-3,3)),u*ends[1]+v*(y+rng.uniform(-3,3)+gap*.4)]
    if len(path)>1:crayon(im,rng,path,width,c,strong)
def ring(x,y,rx,ry,rng,a=0.,n=26,over=.35):q=np.linspace(a,a+2*math.pi+over,n);k=1+.05*np.sin(q*2+rng.uniform(0,6))+.03*np.sin(q*3+rng.uniform(0,6));return np.stack([x+rx*k*np.cos(q),y+ry*k*np.sin(q)],-1)
def drawing():
    """By somebody of five: the kiosk with the lady in it, the sun, a dog, two people, and an ice cream as big as they are."""
    global GRAIN
    rng=np.random.default_rng(5);w,h=1188,840;im=Image.new('RGB',(w,h),(248,245,236));GRAIN=np.clip(.62*noise(rng,w,h,3)+.38*noise(rng,w,h,9)+.10,0,1)
    red,green,blue,yellow,brown,black,pink,orange,grey=(203,44,38),(62,140,62),(58,120,196),(246,194,34),(128,80,42),(46,44,48),(236,122,152),(238,132,44),(140,140,146)
    pen=lambda p,c,k=11,s=.95:crayon(im,rng,p,k,c,s)
    # Sky along the top and grass along the bottom, as the sky is above and the ground below.
    scribble(im,rng,[(8,10),(900,6),(880,70),(10,84)],blue,18,20,.04,.62);scribble(im,rng,[(6,742),(1182,728),(1182,832),(6,834)],green,20,19,-.05,.78)
    for x in np.linspace(24,1160,38):pen([(x,770+rng.uniform(-14,14)),(x+rng.uniform(-12,12),716+rng.uniform(-16,12))],green,9)
    # The sun, in the corner where it always is.
    scribble(im,rng,ring(1090,92,86,80,rng),yellow,20,17,.7,.95);pen(ring(1090,92,92,86,rng),orange,10)
    for a in np.linspace(1.5,3.5,8):pen([(1090+116*math.cos(a),92+110*math.sin(a)),(1090+(180+rng.uniform(-18,26))*math.cos(a+.05),92+(176+rng.uniform(-18,26))*math.sin(a+.05))],yellow,14)
    pen([(1062,78),(1064,84)],black,10);pen([(1108,74),(1110,80)],black,10);pen([(1052,108),(1074,128),(1102,130),(1124,106)],red,8)
    # The kiosk leans a little. Its roof is a triangle and its hatch a hole with somebody in it.
    house=[(70,742),(88,330),(520,318),(536,738)];scribble(im,rng,house,red,18,20,1.35,.80);pen([*house,(70,742)],red,14)
    roof=[(28,338),(300,128),(576,322)];scribble(im,rng,roof,brown,17,20,.25,.82);pen([*roof,(28,338)],black,11)
    hatch=np.array([(170,420),(436,412),(442,590),(166,598)]);ImageDraw.Draw(im).polygon([tuple(q) for q in hatch],fill=(248,243,226));pen([*hatch,hatch[0]],black,10)
    scribble(im,rng,[(150,592),(462,582),(464,622),(150,630)],orange,15,14,.03,.92)
    pen(ring(300,488,44,46,rng),black,8);scribble(im,rng,ring(300,492,34,34,rng),(248,204,172),14,15,.4,.7);scribble(im,rng,[(250,470),(262,430),(338,428),(352,470),(300,446)],grey,12,12,.2,.9)
    pen([(284,484),(285,489)],black,9);pen([(316,482),(317,487)],black,9);pen([(280,506),(294,520),(312,520),(324,504)],red,7);scribble(im,rng,[(262,540),(344,538),(352,586),(254,588)],blue,14,14,.8,.85);pen([(258,552),(212,520)],(236,176,140),9);pen([(346,548),(396,516)],(236,176,140),9)
    for k,c in enumerate((pink,yellow,green)):x=398;pen([(x-200+k*3,0),(x-200+k*3,0)],c,1,.0)
    # A flag, since there is one on every house.
    pen([(300,130),(302,36)],black,8);scribble(im,rng,[(304,38),(392,44),(390,96),(304,94)],blue,13,13,.05,.9);pen([(306,68),(390,70)],yellow,11);pen([(334,42),(334,94)],yellow,11)
    # Two people, the big one and the small one, hand in hand. The small one has the ice cream.
    skin=(244,190,152)
    scribble(im,rng,ring(668,372,46,48,rng),skin,14,15,.4,.75);pen(ring(668,372,50,52,rng),black,8);scribble(im,rng,[(620,356),(634,316),(706,314),(718,352),(668,336)],brown,12,11,.1,.95)
    pen([(652,366),(653,372)],black,9);pen([(686,364),(687,370)],black,9);pen([(646,392),(662,406),(682,404),(694,388)],red,7);coat=[(632,430),(706,428),(738,600),(604,604)];scribble(im,rng,coat,green,15,16,1.1,.85);pen([*coat,coat[0]],green,10)
    pen([(648,604),(644,748),(618,752)],blue,17);pen([(696,602),(702,744),(732,750)],blue,17);pen([(630,452),(566,540)],skin,12);pen([(708,452),(774,566)],skin,12)
    for a in (-.5,0,.5):pen([(566,540),(566-22*math.cos(a+.9),540+22*math.sin(a+.9))],skin,6)
    scribble(im,rng,ring(836,498,40,42,rng),skin,13,14,.5,.75);pen(ring(836,498,44,46,rng),black,8);pen([(800,478),(790,440),(776,452)],yellow,13);pen([(870,476),(884,438),(898,452)],yellow,13);scribble(im,rng,[(796,484),(806,452),(866,450),(876,482),(836,466)],yellow,12,11,.1,.95)
    pen([(822,494),(823,499)],black,8);pen([(850,492),(851,497)],black,8);pen([(814,512),(828,528),(846,528),(860,510)],red,7);dress=[(810,548),(864,546),(898,664),(778,668)];scribble(im,rng,dress,pink,15,15,.9,.9);pen([*dress,dress[0]],red,9)
    pen([(818,668),(814,748),(796,752)],skin,13);pen([(858,666),(862,746),(884,750)],skin,13);pen([(808,566),(774,568)],skin,11);pen([(866,566),(926,532)],skin,11)
    cone=[(904,532),(984,526),(950,690)];scribble(im,rng,cone,orange,13,14,.9,.88);pen([*cone,cone[0]],brown,8)
    for a,b in (((920,560),(966,620)),((968,556),(932,622))):pen([a,b],brown,5)
    for x,y,c in ((944,496,pink),(914,470,(150,92,54)),(974,466,(250,228,150)),(944,428,(150,214,160))):scribble(im,rng,ring(x,y,36,34,rng),c,14,13,.6,.95);pen(ring(x,y,38,36,rng),c,7)
    # The dog: a brown sausage with a leg at every corner, and a tail that is pleased.
    body=ring(1062,650,74,34,rng);scribble(im,rng,body,brown,14,13,.15,.95);pen(body,brown,10);scribble(im,rng,ring(1136,604,32,28,rng),brown,13,12,.4,.95)
    for x in (1006,1034,1092,1118):pen([(x,672),(x+rng.uniform(-5,5),748)],brown,13)
    pen([(990,640),(966,600),(972,566)],brown,12);pen([(1118,588),(1106,622)],black,12);pen([(1144,598),(1145,603)],black,9);pen([(1164,608),(1168,611)],black,13);pen([(1148,622),(1154,644)],red,9)
    # Years behind a freezer: yellow, a fold across it, dust along one edge.
    a=np.asarray(im).astype(float);old=.93+.07*noise(rng,w,h,160);y,x=np.mgrid[0:h,0:w];fold=1-.10*np.exp(-((x-596-6*np.sin(y*.01))/4.)**2)+.05*np.exp(-((x-604-6*np.sin(y*.01))/5.)**2);edge=1-.12*np.exp(-(h-y)/46.)*(.5+.8*noise(rng,w,h,40));spots=np.ones((h,w))
    for _ in range(3):u,v,r=rng.uniform(0,w),rng.uniform(0,h),rng.uniform(18,50);spots-=.05*np.exp(-((np.hypot(x-u,y-v)-r)/5)**2)
    return Image.fromarray(np.clip(a*(old*fold*edge*spots)[...,None]*np.array((1.0,.985,.93)),0,255).astype('uint8'))
def wafer():
    """The skin of a wafer cone, a quarter of the way round, four squares of the waffle across. It meets itself at every edge."""
    w,h=126*S,142*S;rng=np.random.default_rng(31);y,x=np.mgrid[0:h,0:w];a,b=x/w*4,y/h*4
    def round_(n):
        """Blotches that go on over the edges."""
        g=np.asarray(Image.fromarray((np.pad(rng.random((n,n)),2,mode='wrap')*255).astype('uint8')).resize((w*(n+4)//n,h*(n+4)//n),Image.BICUBIC)).astype(float)/255;u,v=2*w//n,2*h//n;return g[v:v+h,u:u+w]
    line=lambda q:np.exp(-(((q%1)-.5)/.105)**2);ridge=np.maximum(line(a+b),line(a-b));side=np.gradient(ridge,axis=0)*22;big,mid,fine=round_(4),round_(13),round_(70);pores=np.clip((fine-.70)*4,0,1)*(1-ridge)
    c=np.array((206,146,80))[None,None]*(.80+.26*ridge+.20*(big-.5)+.22*(mid-.5)-.10*side)[...,None];toast=np.clip((mid*.6+big*.4-.52)*4,0,1)*(.35+.65*ridge);c=c*(1-toast[...,None]*np.array((.16,.27,.40)))*(1-.22*pores[...,None])
    return Image.fromarray(np.clip(c,0,255).astype('uint8'))
def month():
    """The lower half of a wall calendar: August, weeks from Monday, the first a Saturday. Days are crossed out up to the 28th."""
    w,h=254*S,109*S;im=Image.new('RGB',(w,h),(247,244,235));d=ImageDraw.Draw(im);rng=random.Random(8);d.rectangle((0,0,w,19*S),fill=(38,74,104));d.text((6*S,1*S),'AUGUSTI',font=font('GillSans.ttc',15*S,1),fill=(250,248,240))
    f,g=font('GillSans.ttc',13*S,1),font('GillSans.ttc',8*S);cell=w/7;row=(h-29*S)/6
    for k,n in enumerate(('MÅ','TI','ON','TO','FR','LÖ','SÖ')):centred(d,cell*(k+.5),20*S,n,g,(176,40,38) if k==6 else (92,96,98))
    for day in range(1,32):
        k=day+4;x,y=cell*(k%7+.5),29*S+row*(k//7);centred(d,x,y-1*S,str(day),f,(176,40,38) if k%7==6 else INK)
        if day<=28:a=rng.uniform(-3,3);d.line((x-9*S+a,y+11*S+a,x+9*S,y+2*S-a),fill=(40,62,140),width=5)
        if day==29:d.ellipse((x-12*S,y-1*S,x+12*S,y+13*S),outline=(40,62,140),width=5)
    for k in range(7):d.line((0,29*S+row*k,w,29*S+row*k),fill=(206,202,190),width=2)
    return im
def lake():
    """The picture above it: a rowing boat on a quiet lake in the evening."""
    w,h=1280,800;im=Image.new('RGB',(w,h));d=ImageDraw.Draw(im);rng=np.random.default_rng(3)
    for y in range(h):q=min(1,y/430);c=np.array((112,142,176))*(1-q)+np.array((240,196,142))*q if y<430 else np.array((214,172,132))*(1-(y-430)/370)+np.array((58,84,110))*(y-430)/370;d.line((0,y,w,y),fill=tuple(int(v) for v in c))
    for base,c,k in ((430,(86,104,118),40),(436,(44,64,62),70)):
        x=np.arange(0,w+16,16);top=base-20-k*(.5+.5*np.sin(x*.004+k))-rng.uniform(0,22,len(x));d.polygon([(0,base+6),*zip(x.tolist(),top.tolist()),(w,base+6)],fill=c);d.polygon([(0,base+6),*zip(x.tolist(),(base+12+(base-top)*.7).tolist()),(w,base+6)],fill=tuple(int(v*.8+30) for v in c))
    for _ in range(70):x,y=rng.uniform(0,w),rng.uniform(470,790);d.line((x,y,x+rng.uniform(40,180),y),fill=(228,186,146) if rng.random()<.5 else (70,92,112),width=3)
    d.polygon([(520,590),(880,574),(842,640),(570,648)],fill=(70,34,24));d.polygon([(520,590),(880,574),(860,590),(546,606)],fill=(150,104,66));d.line((640,600,520,680),fill=(196,160,112),width=9);return im.filter(ImageFilter.GaussianBlur(2))
def plain(tile,c):return Image.new('RGB',(TILES[tile][2]*S,TILES[tile][3]*S),c)
def kommunen():im=plain('kommunen',(244,244,241));d=ImageDraw.Draw(im);f=font('GillSans.ttc',38*S,1);b=d.textbbox((0,0),'KOMMUNEN',font=f);k=(im.width-8*S)/(b[2]-b[0]);f=font('GillSans.ttc',int(38*S*min(1,k)),1);b=d.textbbox((0,0),'KOMMUNEN',font=f);d.text(((im.width-b[0]-b[2])/2,(im.height-b[1]-b[3])/2),'KOMMUNEN',font=f,fill=(20,44,92));return im
def worn(im,rng,much=.5,under=(222,220,212)):
    """Rubbed off at the edges and scratched, down to the white enamel."""
    w,h=im.size;n=.55*noise(rng,w,h,14)+.45*noise(rng,w,h,48);y,x=np.mgrid[0:h,0:w];edge=np.minimum(np.minimum(x,w-x)/w*1.6,np.minimum(y,h-y)/h);m=np.clip((n-(.50+.35*(1-much))-edge*.55+.10)*9,0,1);a=np.asarray(im).astype(float);im=Image.fromarray((a*(1-m[...,None])+np.array(under)*m[...,None]).astype('uint8'));d=ImageDraw.Draw(im)
    for _ in range(int(9*much)):p,q=rng.uniform(0,w),rng.uniform(0,h);d.line((p,q,p+rng.uniform(-90,90),q+rng.uniform(-30,30)),fill=under,width=int(rng.integers(2,5)))
    return im
def lid():im=plain('lid',(28,92,142));d=ImageDraw.Draw(im);d.rectangle((3*S,3*S,193*S,57*S),outline=(240,242,240),width=2*S);centred(d,98*S,7*S,'STÄNG LOCKET!',font('Arial Bold.ttf',21*S),(246,247,244));centred(d,98*S,34*S,'Kylan smiter ut',font('Arial.ttf',15*S),(246,247,244));return worn(im,np.random.default_rng(4),.55)
def cold():
    im=plain('cold',(222,220,212));d=ImageDraw.Draw(im);d.ellipse((2*S,2*S,58*S,58*S),fill=(236,240,242),outline=(30,96,158),width=3*S)
    for k in range(3):a=k*math.pi/3+.52;x,y=22*S*math.cos(a),22*S*math.sin(a);d.line((30*S-x,30*S-y,30*S+x,30*S+y),fill=(30,96,158),width=3*S)
    for k in range(6):
        a=k*math.pi/3+.52
        for e in (-.42,.42):x,y=30*S+13*S*math.cos(a),30*S+13*S*math.sin(a);d.line((x,y,x+7*S*math.cos(a+e),y+7*S*math.sin(a+e)),fill=(30,96,158),width=2*S)
    return worn(im,np.random.default_rng(6),.35)
def plate():
    im=plain('plate',(196,198,196));d=ImageDraw.Draw(im);f=font('Arial.ttf',7*S)
    for k,(a,b) in enumerate((('MODELL','FB 340'),('NR','71 04432'),('VOLYM','336 L'),('220–240 V','50 Hz'),('KYLMEDEL','R 134a'),('ÅR','2007'))):d.text((4*S,(3+9*k)*S),a,font=f,fill=INK);d.text((52*S,(3+9*k)*S),b,font=f,fill=INK)
    return worn(im,np.random.default_rng(9),.25,(168,168,164))
def ours():
    """The number plate of the council's van."""
    im=plain('ours',(238,239,236));d=ImageDraw.Draw(im);w,h=im.size;d.rectangle((0,0,w-1,h-1),outline=(24,24,26),width=S);d.rectangle((S,S,12*S,h-S-1),fill=(24,62,150));centred(d,6.5*S,17*S,'S',font('Arial Bold.ttf',9*S),(240,240,236));f=font('DIN Alternate Bold.ttf',26*S);d.text((22*S,-1*S),'KTB',font=f,fill=INK);d.text((74*S,-1*S),'308',font=f,fill=INK);return im
def cones():
    """What it had in it: four ices in a row, on a sticker that has bleached."""
    im=plain('cones',(236,226,178));d=ImageDraw.Draw(im)
    for k,c in enumerate(((214,128,132),(120,86,66),(238,214,140),(148,184,166))):
        x=(16+28*k)*S;d.polygon([(x-9*S,26*S),(x+9*S,26*S),(x,54*S)],fill=(204,158,98));d.ellipse((x-11*S,8*S,x+11*S,30*S),fill=c);d.arc((x-7*S,11*S,x+5*S,23*S),180,270,fill=(250,248,240),width=2*S)
    return worn(im,np.random.default_rng(12),.6)
def tape(tile,text,seed):
    """A strip of masking tape with a word in felt pen on it."""
    rng=np.random.default_rng(seed);im=plain(tile,(224,206,160));w,h=im.size;a=np.asarray(im).astype(float)*(.93+.09*noise(rng,w,h,10))[...,None]*(.96+.06*noise(rng,w,h,60))[...,None];im=Image.fromarray(np.clip(a,0,255).astype('uint8'));d=ImageDraw.Draw(im);f=font('MarkerFelt.ttc',21*S);x=10*S
    for c in text:g=Image.new('L',(30*S,34*S),0);ImageDraw.Draw(g).text((4*S,1*S),c,font=f,fill=235);g=g.rotate(float(rng.uniform(-5,5)),Image.BICUBIC);im.paste((30,32,44),(int(x-4*S),int(rng.uniform(-3,0)*S)),g);x+=d.textlength(c,font=f)+1.2*S
    assert x<w,(text,x/S,w/S);return im
MAKE=dict(notice=None,drawing=drawing,wafer=wafer,month=month,lake=lake,kommunen=kommunen,lid=lid,cold=cold,plate=plate,cones=cones,ours=ours,cups=lambda:tape('cups','MUGGAR',21),wafers=lambda:tape('wafers','STRUTAR',22),napkins=lambda:tape('napkins','SERVETTER',23),bin=lambda:tape('bin','KASTAS',24),keep=lambda:tape('keep','MAJ',25),till=lambda:tape('till','PORSLIN',26))
def main():
    stage=root/'Sources/Kitchen/Stage';source=Image.open(stage/'Pier/Signs.jpg');sheet=source.convert('RGB');old=np.asarray(sheet).astype(int);touched=np.zeros(old.shape[:2],bool);assert sheet.size==(2048,2560)
    new=sheet.copy()
    for name,(x,y,w,h) in TILES.items():
        # Nothing may be painted over. The places have to be brown still, and no two may overlap.
        assert (np.abs(old[y:y+h,x:x+w]-FREE).max(2)<=16).all(),name+' lies on something';assert not touched[y:y+h,x:x+w].any(),name;touched[y:y+h,x:x+w]=True
        im=notice(sheet) if name=='notice' else MAKE[name]()
        if name in TURNED:im=im.transpose(Image.ROTATE_90)
        new.paste(im.resize((w,h),Image.LANCZOS),(x,y))
    # With the tables it was packed with, the rest comes out as it went in.
    out=stage/'Closing/Signs.jpg';out.parent.mkdir(exist_ok=True);new.save(out,qtables=source.quantization,subsampling=2);back=np.asarray(Image.open(out)).astype(int);near=np.asarray(Image.fromarray((touched*255).astype('uint8')).filter(ImageFilter.MaxFilter(35)))>0
    print('the old tiles differ by',round(float(np.abs(back-old)[~near].mean()),3),'on average,',int(np.abs(back-old)[~near].max()),'at most;',len(TILES),'new ones;',out.stat().st_size,'bytes')
if __name__=='__main__':main()
