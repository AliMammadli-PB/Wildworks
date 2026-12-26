"""All that the robot can say when it goes through a game with the player (Source/Wildworks/ChessCoach.cpp chooses, GenesisChess.cpp speaks and writes it).
A sentence is recorded whole, only a move is put together: what it introduces, a piece, a square. Rows: id | Azerbaijani | English | Turkish.
What is read otherwise than it is written stands in SAY. Read by Tools/coach_lines.py."""
ROWS = '''
p0|piyada|pawn|piyon
p1|at|knight|at
p2|fil|bishop|fil
p3|top|rook|kale
p4|vəzir|queen|vezir
p5|şah|king|şah
x0|piyada vurur|pawn takes|piyon alır
x1|at vurur|knight takes|at alır
x2|fil vurur|bishop takes|fil alır
x3|top vurur|rook takes|kale alır
x4|vəzir vurur|queen takes|vezir alır
x5|şah vurur|king takes|şah alır
short|qısa rokirovka|castling short|kısa rok
long|uzun rokirovka|castling long|uzun rok
better1|Doğru gediş belə idi:|The right move was:|Doğru hamle şuydu:
better2|Daha yaxşısı var idi:|There was a better one:|Daha iyisi vardı:
better3|Belə oynamaq lazım idi:|This was the move to play:|Şöyle oynamak gerekirdi:
answers|Rəqibin cavabı budur:|The answer to it is:|Rakibin cevabı şu:
best1|Ən yaxşı gediş budur. Afərin.|That is the best move. Well done.|En iyi hamle bu. Aferin.
best2|Dəqiq oynadın. Mən də belə oynayardım.|Exact. I would have played the same.|Tam isabet. Ben de böyle oynardım.
best3|Əla gediş.|An excellent move.|Harika hamle.
fine1|Yaxşı gedişdir.|A good move.|İyi hamle.
fine2|Pis deyil, amma bir az yaxşısı var idi.|Not bad, but there was a slightly better one.|Fena değil ama biraz daha iyisi vardı.
great|Afərin. Burada yeganə doğru gedişi tapdın.|Well done. You found the only right move here.|Aferin. Buradaki tek doğru hamleyi buldun.
brilliant|Parlaq gediş. Fiquru qurban verdin, əvəzində hücum aldın.|Brilliant. You gave up a piece and got the attack for it.|Muhteşem hamle. Taşı feda edip hücumu aldın.
book1|Bu, açılış nəzəriyyəsindən məlum gedişdir.|This move is known from opening theory.|Bu, açılış teorisinden bilinen bir hamle.
forced|Burada başqa gediş yox idi.|There was no other move.|Burada başka hamle yoktu.
slip1|Bu gediş dəqiq deyil.|This move is not exact.|Bu hamle tam isabetli değil.
slip2|Burada bir az zəif oynadın.|You played a little weakly here.|Burada biraz zayıf oynadın.
error1|Bu, səhv gedişdir.|This move is a mistake.|Bu hamle bir hata.
error2|Burada səhv etdin.|Here you made a mistake.|Burada hata yaptın.
blunder1|Bu, kobud səhvdir.|This is a blunder.|Bu, ağır bir hata.
blunder2|Dayan, bura diqqətlə bax. Oyunun taleyi burada dəyişdi.|Stop and look closely. This is where the game turned.|Dur, buraya dikkatle bak. Oyunun kaderi burada değişti.
missed|Rəqib səhv etmişdi, amma sən bundan istifadə etmədin.|Your opponent had made a mistake, but you did not use it.|Rakip hata yapmıştı ama sen bundan yararlanmadın.
hisbest|Rəqib burada dəqiq oynadı.|Your opponent played exactly here.|Rakip burada isabetli oynadı.
hisslip|Rəqib dəqiq oynamadı.|Your opponent was not exact.|Rakip tam isabetli oynamadı.
hiserror|Rəqib burada səhv etdi. Bundan istifadə etmək olar.|Your opponent made a mistake here. It can be used.|Rakip burada hata yaptı. Bundan yararlanılabilir.
hisblunder|Rəqib kobud səhv etdi. Belə fürsəti buraxma.|Your opponent blundered. Do not let such a chance go.|Rakip ağır hata yaptı. Böyle bir fırsatı kaçırma.
mybest|Burada mən dəqiq oynadım.|Here I played exactly.|Burada ben isabetli oynadım.
myerror|Burada mən səhv etdim. Bundan istifadə etmək olar.|Here I made a mistake. It can be used.|Burada ben hata yaptım. Bundan yararlanılabilir.
myblunder|Burada mən kobud səhv etdim. Belə fürsəti buraxma.|Here I blundered. Do not let such a chance go.|Burada ben ağır hata yaptım. Böyle bir fırsatı kaçırma.
put1|Atını rəqibin zərbəsi altına qoydun.|You put your knight where it can be taken.|Atını rakibin alabileceği yere koydun.
put2|Filini rəqibin zərbəsi altına qoydun.|You put your bishop where it can be taken.|Filini rakibin alabileceği yere koydun.
put3|Topunu rəqibin zərbəsi altına qoydun.|You put your rook where it can be taken.|Kaleni rakibin alabileceği yere koydun.
put4|Vəzirini rəqibin zərbəsi altına qoydun.|You put your queen where it can be taken.|Vezirini rakibin alabileceği yere koydun.
left0|Piyadanı müdafiəsiz qoydun.|You left your pawn without protection.|Piyonunu savunmasız bıraktın.
left1|Atını müdafiəsiz qoydun.|You left your knight without protection.|Atını savunmasız bıraktın.
left2|Filini müdafiəsiz qoydun.|You left your bishop without protection.|Filini savunmasız bıraktın.
left3|Topunu müdafiəsiz qoydun.|You left your rook without protection.|Kaleni savunmasız bıraktın.
left4|Vəzirini müdafiəsiz qoydun.|You left your queen without protection.|Vezirini savunmasız bıraktın.
save1|Atın hücum altında idi, onu xilas etmədin.|Your knight was under attack and you did not save it.|Atın saldırı altındaydı, onu kurtarmadın.
save2|Filin hücum altında idi, onu xilas etmədin.|Your bishop was under attack and you did not save it.|Filin saldırı altındaydı, onu kurtarmadın.
save3|Topun hücum altında idi, onu xilas etmədin.|Your rook was under attack and you did not save it.|Kalen saldırı altındaydı, onu kurtarmadın.
save4|Vəzirin hücum altında idi, onu xilas etmədin.|Your queen was under attack and you did not save it.|Vezirin saldırı altındaydı, onu kurtarmadın.
free0|Rəqibin piyadasını pulsuz götürə bilərdin.|You could have taken a pawn for nothing.|Rakibin piyonunu bedavaya alabilirdin.
free1|Rəqibin atını pulsuz götürə bilərdin.|You could have taken the knight for nothing.|Rakibin atını bedavaya alabilirdin.
free2|Rəqibin filini pulsuz götürə bilərdin.|You could have taken the bishop for nothing.|Rakibin filini bedavaya alabilirdin.
free3|Rəqibin topunu pulsuz götürə bilərdin.|You could have taken the rook for nothing.|Rakibin kalesini bedavaya alabilirdin.
free4|Rəqibin vəzirini pulsuz götürə bilərdin.|You could have taken the queen for nothing.|Rakibin vezirini bedavaya alabilirdin.
nomate|Burada mat var idi, onu görmədin.|There was a mate here and you did not see it.|Burada mat vardı, onu görmedin.
mated|Bundan sonra rəqib sənə mat edir.|After this your opponent mates you.|Bundan sonra rakip seni mat ediyor.
backrank|Şahın arxa sırada qapalı qaldı, qaçmağa yeri yoxdur.|Your king is shut in on the back rank with no way out.|Şahın arka sırada sıkıştı, kaçacak yeri yok.
forked|Rəqib bir gedişlə iki fiquruna birdən hücum edir. Buna çəngəl deyilir.|One move attacks two of your pieces at once. That is called a fork.|Rakip tek hamleyle iki taşına birden saldırıyor. Buna çatal denir.
nofork|Bir gedişlə iki fiqura birdən hücum edə bilərdin.|You could have attacked two pieces with one move.|Tek hamleyle iki taşa birden saldırabilirdin.
pinned|Fiqurun şahına bağlanır, yerindən tərpənə bilmir.|Your piece is pinned to the king and cannot move.|Taşın şahına bağlanıyor, yerinden oynayamıyor.
opened|Rəqib fiqurunu çəkir və arxadakı fiqurun yolunu açır.|Your opponent moves a piece away and opens the line behind it.|Rakip taşını çekip arkadakinin yolunu açıyor.
later|Bir neçə gedişdən sonra fiqur itirirsən.|A few moves later you lose material.|Birkaç hamle sonra taş kaybediyorsun.
bare|Şahının önündəki piyadaları tərpətdin, indi onu qorumaq çətindir.|You moved the pawns before your king, and now it is hard to protect.|Şahının önündeki piyonları oynattın, artık onu korumak zor.
norook|Rokirovka hüququnu itirdin, şahın mərkəzdə qaldı.|You lost the right to castle, and your king stays in the centre.|Rok hakkını kaybettin, şahın merkezde kaldı.
early|Vəziri tez çıxardın. Rəqib onu qova-qova fiqurlarını oyuna çıxarır.|You brought the queen out early. It will be chased while the other pieces come out.|Veziri erken çıkardın. Rakip onu kovalarken taşlarını geliştirir.
twice|Açılışda eyni fiqurla iki dəfə oynadın. Əvvəlcə o birilərini çıxart.|You moved the same piece twice in the opening. Bring out the others first.|Açılışta aynı taşı iki kez oynadın. Önce diğerlerini çıkar.
rim|At lövhənin kənarında zəif olur.|A knight is weak at the edge of the board.|At tahtanın kenarında zayıf kalır.
runs|Rəqibin piyadası sona qədər açıq yol tapdı.|Your opponent's pawn has a free way to the end.|Rakibin piyonunun önü sonuna kadar açıldı.
swaps|Geridə olanda fiqurları dəyişmək rəqibin xeyrinədir.|When you are behind, trading pieces helps your opponent.|Gerideyken taş değişmek rakibin işine yarar.
drift|Bu gedişlə təşəbbüsü rəqibə verdin.|With this move you gave the initiative away.|Bu hamleyle inisiyatifi rakibe verdin.
gmate|Bu gediş mata aparır.|This move leads to mate.|Bu hamle mata götürür.
gtake|Bununla material qazanırsan.|This wins material.|Bununla taş kazanırsın.
gfork|Bu gediş iki fiqura birdən hücum edir.|This move attacks two pieces at once.|Bu hamle iki taşa birden saldırır.
gpin|Bu gediş rəqibin fiqurunu bağlayır.|This move pins a piece.|Bu hamle rakibin taşını bağlar.
gsave|Bu gediş hücum altındakı fiquru xilas edir.|This move saves the piece under attack.|Bu hamle saldırı altındaki taşı kurtarır.
gstop|Bu gediş rəqibin təhdidini dəf edir.|This move stops the threat.|Bu hamle rakibin tehdidini önler.
gback|Götürülən fiqurun əvəzini alırsan.|You take back what was taken.|Alınan taşın karşılığını alırsın.
gcheck|Şah verib rəqibi cavab verməyə məcbur edirsən.|A check forces an answer.|Şah çekip rakibi cevap vermeye zorlarsın.
gcastle|Rokirovka şahı gizlədir və topu oyuna qoşur.|Castling hides the king and brings the rook into play.|Rok şahı gizler ve kaleyi oyuna sokar.
gout|Bu gediş yeni fiquru oyuna çıxarır.|This move brings a new piece into play.|Bu hamle yeni bir taşı oyuna sokar.
gcentre|Bu gediş mərkəzi tutur.|This move takes the centre.|Bu hamle merkezi tutar.
gline|Top açıq sütuna çıxır.|The rook comes to an open file.|Kale açık sütuna çıkar.
grun|Piyada irəliləyir, onun qarşısını almaq çətindir.|The pawn runs, and it is hard to stop.|Piyon ilerliyor, onu durdurmak zor.
gchase|Bu gediş rəqibin fiqurunu qovur.|This move drives a piece away.|Bu hamle rakibin taşını kovar.
gswap|Üstün olanda fiqurları dəyişmək sənin xeyrinədir.|When you are ahead, trading pieces helps you.|Üstünken taş değişmek senin işine yarar.
gactive|Fiqur daha fəal yerə keçir.|The piece goes to a more active place.|Taş daha etkin bir yere geçer.
gking|Oyunun sonunda şahı mərkəzə gətir, o da döyüşməlidir.|In the endgame bring the king to the centre, it has to fight too.|Oyun sonunda şahı merkeze getir, o da savaşmalı.
even|Vəziyyət bərabərdir.|The position is even.|Konum eşit.
up1|Sən bir az üstünsən.|You are a little better.|Biraz üstünsün.
up2|Sən aydın üstünsən.|You are clearly better.|Açıkça üstünsün.
up3|Bu vəziyyət qalibiyyətə aparır.|This position is winning.|Bu konum kazanca götürür.
down1|Rəqib bir az üstündür.|Your opponent is a little better.|Rakip biraz üstün.
down2|Rəqib aydın üstündür.|Your opponent is clearly better.|Rakip açıkça üstün.
down3|Vəziyyətin çox ağırdır.|Your position is very bad.|Konumun çok kötü.
ready|Oyunun analizi hazırdır. Gəl, birlikdə baxaq.|The game is analysed. Let us look at it together.|Oyunun analizi hazır. Gel, birlikte bakalım.
high|Çox dəqiq oynamısan. Əla oyundur.|You played very exactly. A fine game.|Çok isabetli oynamışsın. Harika bir oyun.
middle|Oyunun pis deyil, amma bir neçə yerdə daha yaxşı oynamaq olardı.|Not a bad game, but in a few places you could have done better.|Oyunun fena değil ama birkaç yerde daha iyi oynanabilirdi.
low|Bu oyunda səhvlər çox oldu. Onlardan öyrənmək olar.|There were many mistakes in this game. One can learn from them.|Bu oyunda çok hata oldu. Onlardan öğrenmek mümkün.
clean|Bu oyunda ciddi səhvin yoxdur.|You made no serious mistake in this game.|Bu oyunda ciddi bir hatan yok.
most_open|Ən çox açılışda səhv etmisən.|Most of your mistakes were in the opening.|En çok açılışta hata yapmışsın.
most_mid|Ən çox oyunun ortasında səhv etmisən.|Most of your mistakes were in the middle of the game.|En çok oyun ortasında hata yapmışsın.
most_end|Ən çox oyunun sonunda səhv etmisən.|Most of your mistakes were in the endgame.|En çok oyun sonunda hata yapmışsın.
tip_loose|Məsləhətim budur: hər gedişdən əvvəl bax, hansı fiqurun müdafiəsizdir.|My advice: before each move look which of your pieces is unprotected.|Tavsiyem şu: her hamleden önce hangi taşının savunmasız olduğuna bak.
tip_threat|Məsləhətim budur: hər gedişdən əvvəl özündən soruş, rəqib indi nə etmək istəyir.|My advice: before each move ask yourself what your opponent wants to do now.|Tavsiyem şu: her hamleden önce kendine sor, rakip şimdi ne yapmak istiyor.
tip_look|Məsləhətim budur: əvvəlcə şahlara, sonra götürmələrə, sonra hücumlara bax.|My advice: look at the checks first, then at the captures, then at the attacks.|Tavsiyem şu: önce şahlara, sonra alışlara, sonra saldırılara bak.
tip_open|Məsləhətim budur: açılışda atları və filləri çıxart, sonra rokirovka et.|My advice: in the opening bring out knights and bishops, then castle.|Tavsiyem şu: açılışta atları ve filleri çıkar, sonra rok at.
tip_king|Məsləhətim budur: şahının önündəki piyadalara səbəbsiz toxunma.|My advice: do not touch the pawns before your king without a reason.|Tavsiyem şu: şahının önündeki piyonlara sebepsiz dokunma.
tip_end|Məsləhətim budur: oyunun sonunda şahı işlət və piyadanı irəli apar.|My advice: in the endgame use the king and push the pawn.|Tavsiyem şu: oyun sonunda şahı kullan ve piyonu ilerlet.
opening|Bu açılışın adı belədir:|This opening is called:|Bu açılışın adı:
left_book|Burada məlum nəzəriyyə bitir.|Here the known theory ends.|Bilinen teori burada bitiyor.
try|İndi özün daha yaxşı gedişi tap.|Now find the better move yourself.|Şimdi daha iyi hamleyi kendin bul.
found|Düzdür, tapdın.|Right, you found it.|Doğru, buldun.
notyet|Yox, bir də fikirləş.|No, think again.|Hayır, bir daha düşün.
matenow|Bu, matdır.|That is mate.|Bu, mat.
done|Vəssalam. Gələn oyunda bunları yadda saxla.|That is all. Remember these in the next game.|Hepsi bu. Gelecek oyunda bunları aklında tut.
reply|Rəqib belə cavab verir:|Your opponent answers:|Rakip şöyle cevap verir:
use|Davamına bax.|Look how it goes on.|Devamına bak.
won0|Nəticədə bir piyada qazanırsan.|In the end you win a pawn.|Sonunda bir piyon kazanırsın.
won1|Nəticədə bir fiqur qazanırsan.|In the end you win a piece.|Sonunda bir taş kazanırsın.
won3|Nəticədə top qazanırsan.|In the end you win a rook.|Sonunda bir kale kazanırsın.
won4|Nəticədə vəzir qazanırsan.|In the end you win a queen.|Sonunda vezir kazanırsın.
lost0|Nəticədə bir piyada itirirsən.|In the end you lose a pawn.|Sonunda bir piyon kaybedersin.
lost1|Nəticədə bir fiqur itirirsən.|In the end you lose a piece.|Sonunda bir taş kaybedersin.
lost3|Nəticədə top itirirsən.|In the end you lose a rook.|Sonunda bir kale kaybedersin.
lost4|Nəticədə vəzirini itirirsən.|In the end you lose your queen.|Sonunda vezirini kaybedersin.
wat1|Diqqət et, atın hücum altındadır.|Careful, your knight is under attack.|Dikkat et, atın saldırı altında.
wat2|Diqqət et, filin hücum altındadır.|Careful, your bishop is under attack.|Dikkat et, filin saldırı altında.
wat3|Diqqət et, topun hücum altındadır.|Careful, your rook is under attack.|Dikkat et, kalen saldırı altında.
wat4|Diqqət et, vəzirin hücum altındadır.|Careful, your queen is under attack.|Dikkat et, vezirin saldırı altında.
thr1|İndi rəqibin atına hücum edirsən.|Now you attack the knight.|Şimdi rakibin atına saldırıyorsun.
thr2|İndi rəqibin filinə hücum edirsən.|Now you attack the bishop.|Şimdi rakibin filine saldırıyorsun.
thr3|İndi rəqibin topuna hücum edirsən.|Now you attack the rook.|Şimdi rakibin kalesine saldırıyorsun.
thr4|İndi rəqibin vəzirinə hücum edirsən.|Now you attack the queen.|Şimdi rakibin vezirine saldırıyorsun.
plan_out|Planın budur: atları və filləri oyuna çıxart, sonra rokirovka et.|Your plan: bring out knights and bishops, then castle.|Planın şu: atları ve filleri oyuna çıkar, sonra rok at.
plan_castle|Planın budur: rokirovka et, şahı gizlət, sonra mərkəzdə oyna.|Your plan: castle, hide the king, then play in the centre.|Planın şu: rok at, şahı gizle, sonra merkezde oyna.
plan_storm|Şahlar ayrı cinahlardadır. Planın budur: piyadaları rəqibin şahına tərəf sür və birinci hücum et.|The kings stand on opposite sides. Your plan: push the pawns at the enemy king and attack first.|Şahlar ayrı kanatlarda. Planın şu: piyonları rakibin şahına sür ve önce sen saldır.
plan_attack|Rəqibin şahı açıqdır. Planın budur: vəziri və topu ora yönəlt, hücuma keç.|The enemy king is open. Your plan: turn queen and rook there and attack.|Rakibin şahı açıkta. Planın şu: veziri ve kaleyi oraya yönelt, saldırıya geç.
plan_guard|Şahın açıq qalıb. Planın budur: əvvəlcə onu qoru, sonra vəzirləri dəyişməyə çalış.|Your king is open. Your plan: guard it first, then try to trade queens.|Şahın açıkta kaldı. Planın şu: önce onu koru, sonra vezirleri değişmeye çalış.
plan_pass|Planın budur: açıq yolu olan piyadanı irəli apar, fiqurlarla ona dayaq ol.|Your plan: push the passed pawn and support it with the pieces.|Planın şu: önü açık piyonu ilerlet, taşlarla onu destekle.
plan_rookpass|Planın budur: topu piyadanın arxasına qoy və onu irəli apar.|Your plan: put the rook behind the pawn and push it.|Planın şu: kaleyi piyonun arkasına koy ve onu ilerlet.
plan_stop|Planın budur: əvvəlcə rəqibin qaçan piyadasını saxla.|Your plan: first stop the running pawn.|Planın şu: önce rakibin kaçan piyonunu durdur.
plan_weak|Rəqibin tək qalmış piyadası zəifdir. Planın budur: onun qabağını kəs, sonra hamılıqla ona hücum et.|Your opponent has a pawn that stands alone. Your plan: block it, then attack it with everything.|Rakibin yalnız kalan piyonu zayıf. Planın şu: önünü kes, sonra hep birlikte ona saldır.
plan_file|Planın budur: topu açıq sütuna keçir, orada ağa sən ol.|Your plan: bring a rook to the open file and rule it.|Planın şu: kaleyi açık sütuna geçir, orada hâkim ol.
plan_seventh|Topun açıq sütundadır. Planın budur: onunla rəqibin düşərgəsinə gir.|Your rook has the open file. Your plan: enter the enemy camp with it.|Kalen açık sütunda. Planın şu: onunla rakibin kampına gir.
plan_bishops|İki filin var. Planın budur: oyunu aç ki, fillər uzağa vursun.|You have both bishops. Your plan: open the game, so that they strike far.|İki filin var. Planın şu: oyunu aç ki filler uzağa vursun.
plan_wing|Vəzir cinahında piyadaların çoxdur. Planın budur: onları birlikdə irəli sür.|You have more pawns on the queen's side. Your plan: push them together.|Vezir kanadında piyonların fazla. Planın şu: onları birlikte ilerlet.
plan_centre|Planın budur: mərkəzi möhkəm saxla və ən zəif duran fiqurunu yaxşı xanaya keçir.|Your plan: hold the centre and improve your worst piece.|Planın şu: merkezi sağlam tut ve en kötü duran taşını iyi bir kareye geçir.
plan_trade|Üstünsən. Planın budur: fiqurları dəyiş, oyunu sadələşdir və tələsmə.|You are ahead. Your plan: trade pieces, keep it simple and take your time.|Üstünsün. Planın şu: taşları değiş, oyunu sadeleştir ve acele etme.
plan_hold|Geridəsən. Planın budur: fiqurları dəyişmə, oyunu çətinləşdir və fürsət gözlə.|You are behind. Your plan: do not trade, make it hard and wait for a chance.|Geridesin. Planın şu: taş değişme, oyunu zorlaştır ve fırsat bekle.
plan_king|Planın budur: şahı mərkəzə gətir və piyadalara kömək et.|Your plan: bring the king to the centre and help the pawns.|Planın şu: şahı merkeze getir ve piyonlara yardım et.
'''
for f in 'abcdefgh':
    for r in '12345678': ROWS += f'{f}{r}|{f}{r}|{f}{r}|{f}{r}\n'
LETTER = dict(a='a', b='be', c='se', d='de', e='e', f='ef', g='je', h='haş')
FIGURE = {'1': 'bir', '2': 'iki', '3': 'üç', '4': 'dörd', '5': 'beş', '6': 'altı', '7': 'yeddi', '8': 'səkkiz'}
SAY = {f + r: f'{LETTER[f]} {FIGURE[r]}' for f in LETTER for r in FIGURE}
# What each opening is about, in a sentence or two: by family of the book.
IDEAS = '''
Sicilian Defense|Qara mərkəz üçün yan tərəfdən mübarizə aparır və kəskin oyun istəyir.|Black fights for the centre from the side and wants a sharp game.|Siyah merkez için yandan savaşır ve keskin bir oyun ister.
Ruy Lopez|Ağ fil mərkəzi qoruyan ata təzyiq göstərir.|The white bishop presses on the knight that guards the centre.|Beyaz fil merkezi koruyan ata baskı yapar.
Italian Game|Ağ fil f yeddi xanasına baxır, orada qaranı yalnız şah qoruyur.|The white bishop looks at f7, which only the king protects.|Beyaz fil yalnızca şahın koruduğu f7 karesine bakar.
French Defense|Qara möhkəm durur, amma ağ xanalı fili uzun müddət qapalı qalır.|Black stands firm, but its light-squared bishop stays shut in for long.|Siyah sağlam durur ama beyaz karelerin fili uzun süre kapalı kalır.
Caro-Kann Defense|Qara mərkəzə möhkəm dayaq qurur və filini azad saxlayır.|Black builds a firm support for the centre and keeps its bishop free.|Siyah merkeze sağlam bir destek kurar ve filini serbest tutar.
Scandinavian Defense|Qara dərhal mərkəzə zərbə vurur, amma vəziri tez çıxmalı olur.|Black strikes at the centre at once, but its queen has to come out early.|Siyah hemen merkeze vurur ama veziri erken çıkmak zorunda kalır.
Queen's Gambit Declined|Qara mərkəzi möhkəm saxlayır, ağ isə yavaş-yavaş təzyiqi artırır.|Black holds the centre firmly, and White slowly adds pressure.|Siyah merkezi sıkı tutar, beyaz ise baskıyı yavaş yavaş artırır.
Queen's Gambit Accepted|Qara piyadanı götürür, ağ isə əvəzində mərkəzi alır.|Black takes the pawn, and White gets the centre for it.|Siyah piyonu alır, beyaz ise karşılığında merkezi alır.
Slav Defense|Qara mərkəzini piyada ilə qoruyur və filinin yolunu bağlamır.|Black guards its centre with a pawn and does not shut its bishop in.|Siyah merkezini piyonla korur ve filinin yolunu kapatmaz.
King's Indian Defense|Qara mərkəzi rəqibə verir, sonra ona hücum edir.|Black gives up the centre at first and then attacks it.|Siyah önce merkezi rakibe bırakır, sonra ona saldırır.
Nimzo-Indian Defense|Qara atı bağlayır və mərkəzə fiqurlarla nəzarət edir.|Black pins the knight and controls the centre with pieces.|Siyah atı bağlar ve merkezi taşlarla denetler.
English Opening|Ağ mərkəzə yan tərəfdən nəzarət edir.|White controls the centre from the side.|Beyaz merkezi yandan denetler.
King's Gambit Accepted|Ağ sürətli hücum üçün piyada qurban verir.|White gives a pawn for a fast attack.|Beyaz hızlı bir hücum için piyon feda eder.
London System|Ağ möhkəm qala qurur, filini isə qabaqcadan çıxarır.|White builds a firm wall, with the bishop outside it.|Beyaz sağlam bir duvar kurar, filini de önceden dışarı çıkarır.
Queen's Pawn Game|Ağ mərkəzi tutur və sakit, möhkəm oyun qurur.|White takes the centre and builds a calm, solid game.|Beyaz merkezi tutar ve sakin, sağlam bir oyun kurar.
Petrov's Defense|Qara simmetrik cavab verir və bərabərlik axtarır.|Black answers in kind and seeks equality.|Siyah simetrik cevap verir ve eşitlik arar.
Scotch Game|Ağ mərkəzi dərhal açır və fiqurlarına yer qazanır.|White opens the centre at once and gains room for its pieces.|Beyaz merkezi hemen açar ve taşlarına yer kazanır.
Four Knights Game|Hər iki tərəf atları çıxarır, oyun sakit və bərabərdir.|Both sides bring out the knights; the game is calm and even.|İki taraf da atlarını çıkarır, oyun sakin ve dengelidir.
Vienna Game|Ağ əvvəl atı çıxarır, sonra f piyadası ilə hücuma hazırlaşır.|White brings out the knight first and prepares an attack with the f-pawn.|Beyaz önce atı çıkarır, sonra f piyonuyla saldırıya hazırlanır.
Philidor Defense|Qara mərkəzi möhkəm tutur, amma yeri dardır.|Black holds the centre firmly, but has little room.|Siyah merkezi sağlam tutar ama yeri dardır.
Pirc Defense|Qara mərkəzi verir, sonra onu uzaqdan fil ilə vurur.|Black gives up the centre and strikes it from afar with the bishop.|Siyah merkezi verir, sonra onu uzaktan filiyle vurur.
Modern Defense|Qara fili uzun diaqonala qoyur və mərkəzi sonra dağıdır.|Black puts the bishop on the long diagonal and breaks the centre later.|Siyah fili uzun çapraza koyar ve merkezi sonra yıkar.
Dutch Defense|Qara şah cinahında yer tutur və hücum istəyir.|Black takes room on the king's side and wants to attack.|Siyah şah kanadında yer tutar ve saldırmak ister.
Grünfeld Defense|Qara ağa böyük mərkəz verir, sonra onu fiqurlarla dağıdır.|Black lets White have a big centre and then breaks it with pieces.|Siyah beyaza büyük bir merkez verir, sonra onu taşlarla yıkar.
Benoni Defense|Qara vəzir cinahında piyadalarla oynayır, ağ isə mərkəzdə.|Black plays with pawns on the queen's side, White in the centre.|Siyah vezir kanadında piyonlarla, beyaz ise merkezde oynar.
Catalan Opening|Ağ fil uzun diaqonaldan vəzir cinahına təzyiq edir.|The white bishop presses on the queen's side from the long diagonal.|Beyaz fil uzun çaprazdan vezir kanadına baskı yapar.
Réti Opening|Ağ mərkəzə piyada ilə yox, fiqurlarla nəzarət edir.|White controls the centre with pieces, not with pawns.|Beyaz merkezi piyonla değil, taşlarla denetler.
Alekhine Defense|Qara ağın piyadalarını irəli çəkir ki, sonra onlara hücum etsin.|Black lures the white pawns forward to attack them later.|Siyah beyazın piyonlarını öne çeker, sonra onlara saldırır.
Queen's Indian Defense|Qara fil ilə e dörd xanasına nəzarət edir.|Black controls e4 with the bishop.|Siyah filiyle e4 karesini denetler.
Semi-Slav Defense|Qara möhkəm üçbucaq qurur və zərbə üçün vaxt gözləyir.|Black builds a firm triangle and waits for the moment to strike.|Siyah sağlam bir üçgen kurar ve vurmak için vakit bekler.
Indian Defense|Qara atı çıxarır və hələ planını gizli saxlayır.|Black brings out a knight and keeps its plan hidden for now.|Siyah atını çıkarır ve planını henüz gizli tutar.
Queen's Gambit|Ağ yan piyadanı verir ki, mərkəzi alsın.|White offers a side pawn to win the centre.|Beyaz merkezi almak için yan piyonunu verir.
King's Pawn Game|Ağ mərkəzi tutur, filə və vəzirə yol açır.|White takes the centre and opens the way for bishop and queen.|Beyaz merkezi tutar, file ve vezire yol açar.
Zukertort Opening|Ağ atı çıxarır və mərkəz planını hələ gizlədir.|White brings out a knight and does not show yet what it plans in the centre.|Beyaz atını çıkarır ve merkez planını henüz gizler.
'''
