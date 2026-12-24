"""Draws the wanted windows from the rendered pieces, as a picture to agree on: python Art/blender/pack_mock.py m1 out.jpg (m1 menu, m2 bin, m3 chest, m4 kiln)."""
import sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=str(__import__('pathlib').Path(__file__).resolve().parents[2])+'/';K=R+'Art/genesis/pack/Icon_Pack';Z=2
TXT=(230,236,232);DIM=(150,168,172);EMB=(245,142,62);INK=(20,10,4);GRN=(95,211,160);CRM=(236,222,196);REDT=(255,150,130)
_t={}
def tex(p):
    if p not in _t:_t[p]=Image.open(p).convert('RGBA')
    return _t[p]
def F(w,p): return _t.setdefault((w,p),ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf'%w,round(p*Z)))
class S:
    def __init__(s):
        b=Image.open(R+'Content/Genesis/Menu/Title.jpg').convert('RGB').resize((960,540)).filter(ImageFilter.GaussianBlur(5)).resize((1920*Z,1080*Z))
        s.im=Image.blend(b,Image.new('RGB',b.size,(6,10,12)),.35)
    def paste(s,t,x,y,al=1):
        a=t.getchannel('A'); a=a.point(lambda v:int(v*al)) if al<1 else a
        s.im.paste(t,(round(x*Z),round(y*Z)),a)
    def pic(s,p,x,y,w,h=None,al=1,sh=True):
        t=tex(p).resize((round(w*Z),round((h or w)*Z)),Image.LANCZOS)
        if sh:
            q=Image.new('RGBA',t.size,(0,0,0,0)); q.putalpha(t.getchannel('A').point(lambda v:v*6//10)); q=q.filter(ImageFilter.GaussianBlur(5)); s.paste(q,x+2,y+4,al)
        s.paste(t,x,y,al)
    def item(s,n,x,y,w,al=1): s.pic(R+f'Art/genesis/found/Icon_{n}.png',x,y,w,al=al)
    def sign(s,n,cx,cy,w,al=1): s.pic(K+f'Sign{n}.png',cx-w/2,cy-w/2,w,al=al)
    def flip(s,n,cx,cy,w,al=1):
        t=tex(K+f'Sign{n}.png').resize((w*Z,w*Z),Image.LANCZOS).transpose(0); s.paste(t,cx-w/2,cy-w/2,al)
    def nine(s,n,x,y,w,h,b=20,k=1.0,al=1):   # border b units in the picture, drawn k times as wide
        t=tex(K+n+'.png');W,H=t.size;B=round(b*2);d=round(b*k*Z);w,h=round(w*Z),round(h*Z);o=Image.new('RGBA',(w,h))
        X=[(0,B,0,d),(B,W-B,d,w-d),(W-B,W,w-d,w)];Y=[(0,B,0,d),(B,H-B,d,h-d),(H-B,H,h-d,h)]
        for a,b_,c,e in X:
            for a2,b2,c2,e2 in Y:
                if e>c and e2>c2:o.paste(t.crop((a,a2,b_,b2)).resize((e-c,e2-c2),Image.LANCZOS),(c,c2))
        s.paste(o,x,y,al)
    def shade(s,x,y,w,h,r=26,a=170):
        m=Image.new('L',(round((w+4*r)*Z/4),round((h+4*r)*Z/4)),0);ImageDraw.Draw(m).rounded_rectangle([r*Z/2,r*Z/2,(w+2*r)*Z/4,(h+2*r)*Z/4],8,fill=a);m=m.filter(ImageFilter.GaussianBlur(r*Z/8)).resize((round((w+4*r)*Z),round((h+4*r)*Z)));q=Image.new('RGBA',m.size,(0,0,0,255));q.putalpha(m);s.paste(q,x-2*r,y-2*r+8)
    def t(s,x,y,m,p=19,c=TXT,w='Regular',a='l'): ImageDraw.Draw(s.im).text((x*Z,y*Z),m,font=F(w,p),fill=c,anchor=a+'m')
    def rect(s,x,y,w,h,c,r=0): ImageDraw.Draw(s.im,'RGBA').rounded_rectangle([x*Z,y*Z,(x+w)*Z,(y+h)*Z],r*Z,fill=c)
    def key(s,x,y,w,h,m,sg=None,kind='Key',c=TXT,p=19,sw=None,wt='Medium'):
        s.nine(kind,x,y,w,h,20,.7); L=F(wt,p).getlength(m)/Z; q=sw or h*.72; g=x+(w-L-(q+8 if sg else 0))/2
        if sg: s.sign(sg,g+q/2,y+h/2,q); g+=q+8
        s.t(g,y+h/2,m,p,c,wt)
    def slot(s,x,y,w,h,n=None,q=None,kind='Slot',full=False,al=1,cap=None,cc=DIM,grow=.86):
        s.nine(kind,x,y,w,h,18,.8)
        if n: d=min(w,h-(26 if cap else 0))*grow; s.item(n,x+(w-d)/2,y+(h-(24 if cap else 0)-d)/2+(3 if not cap else 2),d,al)
        if cap: s.t(x+w/2,y+h-20,cap,16.5,cc,'Medium','m')
        if q is not None:
            m=str(q); tw=max(38,F('Bold',18).getlength(m)/Z+18); s.nine('Tag',x+w-tw-3,y+3,tw,27,9,.8); s.t(x+w-tw/2-3,y+17,m,18,INK,'Bold','m')
        if full: s.rect(x+6,y+h-27,50,21,(9,14,17,225),3); s.t(x+31,y+h-16,'dolu',15,EMB,'Medium','m')
    def arrow(s,x,y):
        P=[(0,0),(0,25),(6,20),(10,29),(15,27),(11,18),(18,18)];d=ImageDraw.Draw(s.im);q=[((x+a)*Z,(y+b)*Z) for a,b in P];d.polygon(q,fill=(255,255,255));d.line(q+q[:1],fill=(0,0,0),width=3)
    def window(s,n): s.shade(110,110,1700,860); s.pic(K+n+'.png',110,110,1700,860,sh=False)
    def save(s,p):
        s.rect(0,1040,1920,40,(0,0,0,150)); s.t(960,1060,'Rəsmdir, oyundan ekran şəkli deyil',18,(230,230,230),'Medium','m'); s.im.save(p,quality=90)
ITEMS=[('StoneAxe',1),('Wood',64),('Stone',250),('Fiber',38),('Rope',7),('Branch',22),('Clay',30),('Meat',4),('Roast',3),('Coal',41),('Hide',2),('Lantern',1),('IronOre',17),('Berry',12),None,None]
CX,CY,CP,CH=1216,246,143,130
def cell(i): return CX+i%4*CP,CY+i//4*CH
def pack(s,on=None,lit=None,gone=None,binopen=False):
    s.t(1222,218,'Yer',18,DIM); s.t(1262,218,'479 / 550',18,TXT,'Medium')
    s.rect(1384,213,392,10,(6,10,12,255),5); s.nine('Fill',1370,213,414*.87,10,8,.6)
    for i,it in enumerate(ITEMS):
        x,y=cell(i); s.slot(x,y,CP-8,CH-8,it and it[0],it and it[1],'SlotOn' if i==on else 'SlotLit' if i==lit else 'Slot',it and it[1]==250,.35 if i==gone else 1)
    s.key(1216,774,278,56,'Sırala','Sort'); s.nine('Key',1502,774,278,56,20,.7); s.flip('On',1536,802,36,.35); s.t(1641,802,'1 / 2',19,TXT,'Medium','m'); s.sign('On',1746,802,36)
    s.key(1216,840,418,104,'Geyim','Coat',p=21,sw=82)
    s.nine('KeyRed' if binopen else 'Key',1642,840,138,104,20,.7); s.sign('BinOpen' if binopen else 'Bin',1711,888,96)
def head(s,a,xa=None):
    s.sign('Book',152,148,48); s.t(190,148,a,21,TXT,'Medium'); s.sign('Anvil',898,148,48); s.sign('Pack',1236,148,47); s.t(1274,148,'Çanta',21,TXT,'Medium'); s.sign('Cross',1772,148,38)
def craft(s):
    head(s,'İş masası: hissələr'); s.t(932,148,'Düzəltmək',21,TXT,'Medium')
    s.key(136,206,444,56,'Yalnız indi düzələnlər','Funnel'); s.nine('Slot',540,219,30,30,10,.6)
    for i,(n,m,ok) in enumerate([('Plank','Taxta',1),('Plate','Lövhə',0),('Gear','Dişli çarx',0),('Cable','Kabel',0)]): s.slot(136+i%3*149,276+i//3*158,146,152,n,None,'SlotOn' if i==0 else 'Slot',al=1 if ok else .5,cap=m,cc=EMB if i==0 else DIM)
    s.nine('Slot',624,212,548,330,18,1.1); s.item('Plank',748,222,300)
    s.sign('Bench',654,580,60); s.t(694,580,'Taxta',25,TXT,'Bold'); s.rect(624,614,548,2,(60,84,92,255))
    s.slot(808,630,180,176); s.item('Wood',843,636,110); s.rect(812,752,172,52,(9,14,17,255),6); s.t(898,767,'64 / 1',19,GRN,'Bold','m'); s.t(898,790,'Odun',16.5,TXT,'Regular','m')
    s.t(626,826,'Çanta və 2 sandıq',16.5,DIM); s.t(1170,826,'Basılı saxla: çox düzəlt',16.5,DIM,a='r'); s.key(624,846,548,96,'Düzəlt','Anvil','KeyMain',INK,27,78,'Bold')
def amount(s,x,y,w,n,top,c='Fill'):
    s.nine('Key',x,y,46,46,20,.6); s.rect(x+14,y+21.5,18,4,TXT,2); s.nine('Key',x+w-46,y,46,46,20,.6); s.rect(x+w-32,y+21.5,18,4,TXT,2); s.rect(x+w-25,y+14.5,4,18,TXT,2)
    gx,gw=x+58,w-116; s.nine('Groove',gx,y+11,gw,24,12.5,.95); f=(gw-12)*(n-1)/max(1,top-1); s.nine('Fill',gx+6,y+16.5,max(16,f),13,7.5,.8); s.pic(K+'Knob.png',gx+6+f-20,y+3,40)
def menu(s,x,y,n,name,num,top,kind):
    w,h=372,374 if kind=='menu' else 316
    s.shade(x,y,w,h,30,220); s.nine('Menu',x,y,w,h,22,1)
    s.item(n,x+18,y+16,70); s.t(x+100,y+38,name,23,TXT,'Bold'); s.t(x+100,y+65,f'Çantada {top}' if kind=='menu' else 'Silinsin? Geri qayıtmır.',16.5,DIM if kind=='menu' else REDT)
    s.t(x+w-24,y+48,f'{num}',32,EMB if kind=='menu' else REDT,'Bold','r')
    amount(s,x+20,y+102,w-40,num,top); k=(w-40-16)/3
    for i,m in enumerate(('1','Yarısı','Hamısı')): s.key(x+20+i*(k+8),y+162,k,44,m,None,'KeyLit' if (m=='Yarısı' and num*2==top) or (m=='Hamısı' and num==top) else 'Key',p=17)
    if kind=='menu':
        s.key(x+20,y+220,w-40,62,f'Yerə at: {num}','Down','KeyMain',INK,21,48,'Bold'); s.key(x+20,y+292,w-40,58,f'Zibil qabına: {num}','Bin','Key',REDT,19,48)
    else: s.key(x+20,y+224,150,66,'Saxla',None,'Key',p=20); s.key(x+178,y+224,w-198,66,f'Sil: {num}','Bin','KeyRed',(255,244,238),21,48,'Bold')
def grid(s,x,items,on=None):
    for i in range(20): it=items[i] if i<len(items) else None; s.slot(x+i%5*161,250+i//5*142,153,134,it and it[0],it and it[1],'SlotOn' if i==on else 'Slot',it and it[1]==250,grow=.8)
def halves(s,a,sa,n):
    s.window('Halves'); s.item(sa,126,122,52); s.t(190,148,a,21,TXT,'Medium'); s.sign('Pack',1006,148,47); s.t(1038,148,'Çanta',21,TXT,'Medium'); s.sign('Cross',1772,148,38)
    s.t(988,222,'Yer',18,DIM); s.t(1028,222,'479 / 550',18,TXT,'Medium'); s.rect(1132,217,642,10,(6,10,12,255),5); s.nine('Fill',1132,217,642*.87,10,8,.6)
    grid(s,984,[i for i in ITEMS if i]); s.key(984,834,316,108,'Hamısını yığ','Down',p=19,sw=66); s.key(1308,834,320,108,'Sırala','Sort',p=19,sw=62); s.nine('Key',1636,834,145,108,20,.7); s.sign('Bin',1707,884,98)
def m1(): s=S(); s.window('Window'); craft(s); pack(s,on=2); menu(s,1122,262,'Stone','Daş',125,250,'menu'); s.arrow(1518,300); return s
def m2(): s=S(); s.window('Window'); craft(s); pack(s,gone=6,binopen=True); menu(s,1254,508,'Clay','Gil',30,30,'bin'); s.item('Clay',1650,806,92,.9); s.arrow(1722,872); return s
def m5(): s=S(); s.window('Window'); craft(s); pack(s,gone=6); s.item('Clay',1812,500,96); s.nine('Menu',1762,602,146,44,22,.5); s.t(1835,624,'Yerə at: 30',18,EMB,'Bold','m'); s.arrow(1862,560); return s
def m0():   # the look of now beside the new one
    s=S(); a=Image.open('/mnt/project-files/design/inventar/kohne-inventar-oyundan.png').convert('RGB').crop((90,90,1830,990)); b=m6().im.crop((90*Z,90*Z,1830*Z,990*Z)); s.im=Image.new('RGB',(1920*Z,580*Z),(8,13,16))
    for i,(m,t,c) in enumerate(((a,'Əvvəl (oyundan ekran şəkli)',TXT),(b,'Yeni (rəsmdir, oyundan deyil)',EMB))): s.im.paste(m.resize((940*Z,486*Z),Image.LANCZOS),((13+i*954)*Z,76*Z)); s.t(13+i*954+470,40,t,26,c,'Bold','m')
    s.save=lambda q: s.im.save(q,quality=90); return s
def m6(): s=S(); s.window('Window'); craft(s); pack(s); return s
def m3():
    s=S(); halves(s,'Sandıq','Chest',0); s.t(146,222,'Yer',18,DIM); s.t(186,222,'345 / 400',18,TXT,'Medium'); s.rect(296,217,640,10,(6,10,12,255),5); s.nine('Fill',296,217,640*.86,10,8,.6)
    grid(s,142,[('IronOre',120),('CopperOre',60),('Coal',90),('Stone',40),('Plank',35)]); s.key(142,834,394,108,'Hamısını götür','Pack',p=20,sw=74); s.key(544,834,395,108,'Sırala','Sort',p=20,sw=62); return s
def m4():
    s=S(); halves(s,'Odun sobası','KilnCold',0); s.t(142,222,'Yanır, əridir: Dəmir külçə',20,EMB,'Medium')
    s.t(140,268,'Əridiləcək',18,DIM); s.slot(140,286,190,176,'IronOre',12); s.t(140,484,'Dəmir filizi',18); s.t(140,556,'Yanacaq',18,DIM); s.slot(140,574,190,176,'Wood',8); s.t(140,772,'Odun',18)
    s.item('KilnLit',338,318,380); s.t(740,386,'Hazırdır',18,DIM); s.slot(740,404,196,186,'Ingot',3,'SlotOn'); s.t(740,612,'Dəmir külçə',18); s.sign('On',716,497,30)
    s.nine('Groove',380,716,296,24,12.5,.95); s.nine('Fill',386,721.5,150,13,7.5,.8); s.t(528,764,'6 ədəd qalıb, 0:22',19,TXT,'Regular','m')
    s.key(142,834,797,108,'Hazır olanı götür','Pack','KeyMain',INK,24,76,'Bold'); return s
if __name__=='__main__': n=sys.argv[1]; globals()[n]().save(sys.argv[2])
