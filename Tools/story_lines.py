"""The story of 23:16 as the game tells it, from the script (project files, ssenari-2316/ssenari.md) to Source/Wildworks/GenesisStory2316.inl and
GenesisScenes.inl. Two kinds: AIR is said while he plays (GenesisTalk.cpp), SCENES are watched and answered with a key (GenesisScene.cpp).
A scene is a row of beats. A picture is a film Content/Movies/<id>.mp4 or a still /Game/Genesis/Film/<id>; while there is neither, the screen stays black
and the words carry it. What each picture shows is written beside it: python3 Tools/story_lines.py --shots <file.md> writes that list for whoever makes them.
Every row of words: Azerbaijani, English, Turkish. The Azerbaijani sentences are the script's own; those already recorded are not changed."""
import json, sys, zlib
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / 'Source/Wildworks'
A, N, R, I = 'Ali', 'Nigar', 'Rauf', 'Ilkin'
HERE = ('Əli, mən buradayam. Səsimə gəl.', 'Ali, I am here. Come to my voice.', 'Ali, buradayım. Sesime gel.')
STILL = ('...eşidirsənsə, biz hələ buradayıq.', '...if you can hear me, we are still here.', '...duyuyorsan, biz hâlâ buradayız.')

# ---------------------------------------------------------------- said while he plays
AIR = {
 's10.radio': [(N, 'Əli, mən bura...', 'Ali, I am he...', 'Ali, ben bur...')],
 's10.let': [(A, 'Bir əlim həmişə burda qalacaqsa, səni necə tapım?', 'If one hand has to stay here for good, how am I to find you?', 'Bir elim hep burada kalacaksa seni nasıl bulayım?')],
 's10.way': [(N, *HERE), (A, 'Səs mayakdan gəlir, o da sönüb. Güc olmasa, səsi itəcək. Tək əlimlə çatdıra bilmərəm, qoy maşınlar işləsin.',
   'The voice comes from the lighthouse, and that is dark. Without power her voice will be gone. One hand cannot do it. Let the machines work.',
   'Ses fenerden geliyor, o da sönmüş. Güç olmazsa sesi kaybolacak. Tek elimle yetişemem, makineler çalışsın.')],
 's10.door': [('Cap', '(içəridən: ikisi tez, biri gec)', '(from inside: two quick, one late)', '(içeriden: ikisi çabuk, biri geç)'), (A, 'Nigar, sənsən? Qapını aç!', 'Nigar, is that you? Open the door!', 'Nigar, sen misin? Aç kapıyı!')],
 's11.on': [(N, *HERE), ('Cap', '(xışıltı. İçində döyülmə: ikisi tez, biri gec)', '(static, and in it a knocking: two quick, one late)', '(hışırtı. İçinde vuruş: ikisi çabuk, biri geç)'),
   (A, 'Yanır, amma səs yoxdu. Cavidan 23:16-da danışır.', 'It is on, but there is no voice. Javidan speaks at 23:16.', 'Yanıyor ama ses yok. Cavidan 23:16\'da konuşuyor.')],
 's11.deaf': [(A, 'Eşitmir məni. Bu radio ancaq qəbul edir.', 'She can\'t hear me. This radio only receives.', 'Beni duymuyor. Bu radyo yalnızca alıyor.')],
 's13.wood': [(A, 'Köhnə qutudan bir xətt də meşəyə gedir. Görüm hara çıxır.', 'There\'s another line from the old box into the forest. Let\'s see where it goes.', 'Eski kutudan bir hat da ormana gidiyor. Bakayım nereye çıkıyor.')],
 's15.cloth': [(A, 'Narıncı parça sahilə düşüb. Bu, Nigarın paraşütüdür!', 'The orange cloth is down on the shore. That\'s Nigar\'s parachute!', 'Turuncu parça sahile düşmüş. Bu Nigar\'ın paraşütü!')],
 's15.wall': [(A, 'Divar hamardır. Yuxarıdan yol yoxdur.', 'The wall\'s smooth. No way in from above.', 'Duvar pürüzsüz. Yukarıdan yol yok.')],
 's11.word': [(R, '...Əli...', '...Ali...', '...Ali...')],
 's12.fire': [(R, 'Otur. Səhərə hələ çox var.', 'Sit down. It is a long time till morning.', 'Otur. Sabaha daha çok var.')],
 's13.warn': [('Cap', '(köhnə xəbərdarlıq siqnalı)', '(an old warning tone)', '(eski bir uyarı sesi)')],
 's13.call': [(R, *STILL)],
 's13.end': [(A, 'Eşitdim. Axıra qədər eşitdim.', 'I heard it. I heard it to the end.', 'Duydum. Sonuna kadar duydum.')],
 's13.beds': [(A, 'Yeddi çarpayı. Yeddi ad pozulub. Səkkizinci sətir boşdur.', 'Seven beds. Seven names struck out. The eighth line is empty.', 'Yedi yatak. Yedi isim silinmiş. Sekizinci satır boş.'),
   (A, 'Saxta olsa da, yoxlamadan getmərəm.', 'Even if it is false, I do not leave before I have looked.', 'Sahte de olsa bakmadan gitmem.')],
 's14.machine': [(A, 'Səsi əlimlə saxlaya bilmədim. Maşın lazımdı.', 'I could not hold the voice by hand. I needed a machine.', 'Sesi elimle tutamadım. Makine lazımdı.')],
 's14.fuel': [(A, 'Odun at, ay kütbeyin. Nəylə yansın?', 'Put wood in, blockhead. What is it to burn?', 'Odun at, a kalın kafa. Neyle yansın?')],
 's14.wire': [(A, 'Cərəyan yoxdur. Kabelə bax, Əli.', 'No current. Look at the cable, Ali.', 'Akım yok. Kabloya bak, Ali.')],
 's14.load': [(A, 'Hamısını birdən qoşdum. Bir generator da lazımdı.', 'I switched it all on at once. It needed one more generator.', 'Hepsini birden bağladım. Bir jeneratör daha lazımdı.')],
 's15.vest': [(A, 'Cavidanın jileti. Hələ yaşdır. Kəmərini kim belə sıxıb? Bu, ona dar olar.', 'Javidan\'s life vest. Still wet. Who pulled the straps this tight? It would not fit him.', 'Cavidan\'ın can yeleği. Hâlâ ıslak. Kayışını kim böyle sıkmış? Ona dar gelir.')],
 's15.trail': [(N, *HERE), (A, 'İzi suda bitir. Səsi isə hələ oradadır. Qapını içəridən kim bağlayıb?', 'Her tracks end in the water. Her voice is still in there. Who bolted the door from inside?', 'İzi suda bitiyor. Sesi ise hâlâ orada. Kapıyı içeriden kim kapattı?')],
 # On the long way back from the cloth, 350 m and 900 m from it. Kodlayan's own, taken into the script.
 's15.way1': [(A, 'Gələndə addımlarımı saymışdım. Qayıdanda biri artıq çıxır.', 'I counted my steps on the way here. Going back, there is one more.', 'Gelirken adımlarımı saymıştım. Dönerken bir fazla çıkıyor.')],
 's15.way2': [(A, 'Cavidan olsaydı, indi “çay qoy” deyərdi.', 'If Javidan were here, he would say: put the tea on.', 'Cavidan olsaydı şimdi "çay koy" derdi.')],
 's15.cold': [(R, 'Əlin yenə soyuqdu.', 'Your hand is cold again.', 'Elin yine soğuk.')],
 's16.ship': [('Cap', '(qutunun içində şüşə cingildəyir)', '(glass clinks in the box)', '(kutunun içinde cam şıngırdıyor)'), (A, 'Bu mənim yaşımdır.', 'That is my age.', 'Bu benim yaşım.')],
 's16.tea': [(R, 'Çayın soyuyub. Təzəsini qoyaram.', 'Your tea has gone cold. I will pour a fresh one.', 'Çayın soğumuş. Tazesini koyayım.')],
 's17.tape': [(R, 'Sahil dörd, çay qoy, ba...', 'Coast Four, put the tea on, we are si...', 'Sahil dört, çay koy, ba...'), ('Cap', '(çıqqıltı, uzun sükut)', '(a click, a long silence)', '(tık sesi, uzun sessizlik)'),
   ('Tape', 'Adım Əlidi. Bu, yeddinci dəfədir. Bunu dinləyirsənsə, sən səkkizincisən.', 'My name is Ali. This is the seventh time. If you are hearing this, you are the eighth.', 'Adım Ali. Bu yedinci sefer. Bunu dinliyorsan sen sekizincisin.'),
   (A, 'Bu mənəm. Qalanını mayakdakı bilir.', 'That is me. Whoever is in the lighthouse knows the rest.', 'Bu benim. Gerisini fenerdeki biliyor.'), (R, *STILL)],
 's17.hold': [(R, 'Bir az da döz. Az qalıb.', 'Hold on a little longer. Not much is left.', 'Biraz daha dayan. Az kaldı.')],
 's18.fire': [('Cap', '(quyunun klapanı dayanır, neft alışır)', '(the valve of the well stops, the oil catches fire)', '(kuyunun vanası duruyor, petrol tutuşuyor)'), (A, 'Klapan şəbəkəyə bağlıdır. Növbəti gecəyə filtr və ehtiyat lazımdır.', 'The valve hangs on the grid. By the next night I need filters, and a reserve.', 'Vana şebekeye bağlı. Gelecek geceye filtre ve yedek güç gerek.')],
 's18.air': [(I, 'Oksigen düşür! Tez!', 'Oxygen is dropping! Quick!', 'Oksijen düşüyor! Çabuk!'), ('Cap', '(dəniz susur. Yalnız nəfəs səsi)', '(the sea is silent. Only breathing)', '(deniz susuyor. Yalnızca nefes sesi)'),
   (N, 'Qayıtdı... Nəfəsi qayıtdı.', 'He is back... He is breathing again.', 'Geri geldi... Nefesi geri geldi.')],
 's19.rec': [(R, *STILL)],
 's20.fire': [(R, 'Getmə. Burada hamımız sağıq.', 'Do not go. Here we are all alive.', 'Gitme. Burada hepimiz sağız.')],
 's20.call': [(N, 'Səsimə gəl.', 'Come to my voice.', 'Sesime gel.')],
 's21.under': [(N, 'Mən burdayam. Tək deyilsən.', 'I am here. You are not alone.', 'Buradayım. Yalnız değilsin.')],
 'water.1': [('Cap', '(səslər boğulur, ağ lampa bir anlıq yanır)', '(all sounds are muffled, a white lamp flares for a moment)', '(sesler boğuluyor, beyaz bir lamba bir an yanıyor)')],
 'water.2': [(N, '...Tək deyilsən...', '...You are not alone...', '...Yalnız değilsin...')],
 'water.3': [('Cap', '(suda onun əksi çarpayıda yatır)', '(in the water his reflection lies in a bed)', '(suda yansıması bir yatakta yatıyor)')],
 'knock.first': [(A, 'Yenə gec gəldi. Demək, oyağam.', 'Late again. So I am awake.', 'Yine geç geldi. Demek ki uyanığım.')],
}

# ---------------------------------------------------------------- watched, and answered with a key
def shot(name, says, long=0): return ('Shot', name, '', long, (says, '', ''))      # what the picture shows; long: it stands at least so long
LAST = ['otaq', '']                                                                # the stage and the act that go on
def on(film):                                                                      # until the act is where this second of its film is: words and movement stay together, however long a voice is. The words before it end there
    f = Path(__file__).resolve().parents[1] / 'Art/genesis/stages' / LAST[0] / 'scene.json'; return ('Act', '', '@', round(film - (json.loads(f.read_text(encoding='utf-8'))['acts'][LAST[1]]['from'] if f.exists() else 0), 2), ('', '', ''))
def at(film): return ('Act', '', '@film', film, ('', '', ''))                         # until the film that runs (Content/Movies/<shot>.mp4) is at this second; without the film nothing
def act(name, then='', long=0):
    if name: LAST[:] = name.split('/') if '/' in name else ['otaq', name]
    return ('Act', name, then, long, ('', '', ''))         # what the people in the room do now, where the scene is played in its room (GenesisRoom.cpp; without it nothing): then: what goes round after it; long: the next beat waits so long, -1: until it is over; no name: they go on with what they do, only the next beat waits. A shot right before it is its picture for a game that has no room
def line(who, *w): return ('Line', '', who, 0, w)
def radio(who, *w): return ('Radio', '', who, 0, w)
def cap(*w): return ('Cap', '', '', 0, w)                                          # a sound, in brackets
def title(long, *w): return ('Title', '', '', long, w)                             # words in the middle of the screen
def read(long, *w): return ('Read', '', '', long, ('', *w))                         # what is written in the picture, for those who play in another language: English, Turkish. In Azerbaijani the picture says it itself
def press(key, late, *w): return ('Press', key, '', late, w)                       # late: he does it himself after so many seconds; 0: it waits
def hold(key, long, *w, does=''):                                                  # does: 'Push|Held_Loop', what his hand does from when he takes hold, and what goes round after it
    if does: LAST[1] = does.split('|')[0]
    return ('Hold', key, does, long, w)
def wait(long): return ('Wait', '', '', long, ('', '', ''))
def sound(name, loud=1.): return ('Sound', name, '', loud, ('', '', ''))                # under /Game/Genesis, or under /Game with its folder before it
def wake(how, long=0): return ('Wake', how, '', long, ('', '', ''))                  # he wakes on the island itself, where the game goes on from (GenesisScene.cpp, Awake)
def black(long=1.2): return ('Black', '', '', long, ('', '', ''))
def around(of, loud=.35): return ('Around', of, '', loud, ('', '', ''))                # what is heard all the while: a sound under /Game that runs round; '' ends it
def choose(a, b): return ('Choose', '', '', 0, tuple(f'{x}|{y}' for x, y in zip(a, b)))
CALLS = radio(R, 'Sahil dörd, oyan görək, çox yatırsan! Çay qoy, gəlirəm!', 'Coast Four, wake up, you sleep too much! Put the tea on, I am coming!', 'Sahil dört, uyan bakalım, çok uyuyorsun! Çay koy, geliyorum!')   # in the opening, and once more on the real night
CALL = ('Cavidan, eşidirsən məni?', 'Javidan, can you hear me?', 'Cavidan, beni duyuyor musun?')
LISTEN = press('Knock', 10, 'İki dəfə döy', 'Knock twice', 'İki kez vur')
NIGHTS = (0, 6.4, 13.8, 19.4, 26.8, 32.4, 40.0, 45.8)                                # seconds of scene 5's film at which each of the eight begins
def night(n, *more, hour='23:16', first=()): return [shot(f'H05b_d{n}', f'H05b, divarda {n} cızıq', 1.5), act(f's5/Night{n}', f'Waits{n}_Loop'), title(1.4, f'{n}-{dict(zip(range(1, 9), ("ci", "ci", "cü", "cü", "ci", "cı", "ci", "ci")))[n]} gün   {hour}', f'Day {n}   {hour}', f'{n}. gün   {hour}'), *first,
                             press('Take', 6, 'Radioya danış', 'Speak into the radio', 'Telsize konuş'), act(f's5/Calls{n}', f'Hears{n}_Loop' if n < 8 else 'Far_Loop', .4), line(A, *CALL), sound('Signal_hiss', .3), *([on(NIGHTS[n - 1] + 4.4), cap('(yalnız xışıltı)', '(only static)', '(yalnızca hışırtı)')] if n < 8 else []), *more]
SCENES = {
 'giris': [
  # The first quarter of a minute is played, not shown (Ali, 30 December, 14:46): he sits at the radio, the player looks round the room as he likes, the door is heard behind him, Nigar comes in whether he looks or not, puts the kettle down;
  # the lamp shakes, the wall clock says 23:16, the radio hisses by itself, and at the key his hand goes to it. Then it is 22:09 again, and the evening goes on (Tools/live_acts.py)
  around('Audio/rain_roof', .3), shot('H01a', 'Sahil 4 radio məntəqəsinin içi, gecə, yağış. Masada köhnə radio, üstündə yaşıl lampa, açıq növbə dəftəri. Tavandan boş metal qaba damcı düşür. Pəncərədən uzaqda sönük mayak. Qapının üstündə 4. Divarda üç nəfərin qayıqda şəkli.', 8),
  act('Sit_Loop', '', 1.2), line(A, 'Salam. Mənim adım Əlidi. İllərdir burada, sahil dörd məntəqəsində işləyirəm. Dənizdən kim çağırsa, mən eşidirəm.', 'Hello. My name is Ali. I have worked here for years, at station Coast Four. Whoever calls from the sea, I hear them.', 'Merhaba. Benim adım Ali. Yıllardır burada, Sahil Dört istasyonunda çalışıyorum. Denizden kim çağırsa ben duyarım.'),
  act('Come', '', 2.0), line(A, 'Bu, Nigardı, mənim sevgilim.', 'This is Nigar, my love.', 'Bu, Nigar, benim sevgilim.'), on(8.97),   # she says nothing yet, and neither does he
  act('Hour', 'Calls_Loop', 1.5), press('Take', 0, 'Radionu aç', 'Switch the radio on', 'Telsizi aç'), act('Reach', '', 1.9), cap('(yalnız xışıltı)', '(only static)', '(yalnızca hışırtı)'), on(4.57),
  act('Back', 'Here_Loop', 1.7), act('Ask', 'Ask_Loop', 1.64), line(N, 'Çayın soyuyub. Təzəsini qoyaram.', 'Your tea has gone cold. I will pour a fresh one.', 'Çayın soğumuş. Tazesini koyayım.'),
  press('Take', 8, 'Stəkanı ver', 'Hand Nigar the glass', 'Bardağı ver'), act('Give', 'After_Loop', 13.04), sound('Signal_glass', .6), cap('(qaşıq stəkanın kənarına bir dəfə dəyir)', '(the spoon taps the rim of the glass once)', '(kaşık bardağın kenarına bir kez değiyor)'), act('', '', 5.9),   # she hands him the glass, her fingers on his; the radio calls when she lets go
  shot('H01b', 'Qapı açılıb, Nigar içəridədir: narıncı şərf, yağışdan islanmış saç. Əlində çaynik, Əliyə baxıb gülümsəyir. Çaydan buğ QALXMIR.', 5), act('s2/Call', 'Wait_Loop', 1.2), CALLS, on(6.4),
  press('Take', 8, 'Cavidana cavab ver', 'Answer Javidan', 'Cavidan\'a cevap ver'), act('s2/Answer', 'Door_Loop', .45), line(A, 'Yatmıram, Cavidan. Növbədəyəm.', 'I am not asleep, Javidan. I am on watch.', 'Uyumuyorum Cavidan. Nöbetteyim.'),
  on(13.95), line(A, 'Bu da Cavidandı, dostum. Zarafatsız danışa bilmir.', 'And that is Javidan, my friend. He cannot speak without a joke.', 'Bu da Cavidan, arkadaşım. Şakasız konuşamaz.'),
  on(17.9), sound('Signal_door', .8), cap('(qapı döyülür: ikisi tez, biri gec)', '(a knock at the door: two quick, one late)', '(kapı çalınıyor: ikisi çabuk, biri geç)'), on(24.1), press('Take', 8, 'Qapını aç', 'Open the door', 'Kapıyı aç'),
  shot('H02', 'Qapıda Cavidan: yun papaq, yağışdan islanıb, gülür. Arxasında qaranlıq və yağış.', 4), act('s2/Comes', 'Here_Loop'), wait(1.5), on(37.6),   # he takes his cap off and lays it by the radio
  black(.6), shot('H03', 'Eyni otaq, qaranlıqda: yalnız radionun yaşıl lampası yanır, Cavidanla Nigarın siluetləri. Küncdə kiçik odun generatoru, qapağı açıqdır.', 4), act('s3/Dark', 'Wood_Loop'), on(2.5), sound('Signal_relay', .9), cap('(işıq, radio və divar saatı birdən sönür)', '(the light, the radio and the wall clock go out at once)', '(ışık, telsiz ve duvar saati birden sönüyor)'), on(3.9),
  line(R, 'Radio susdu, Əli. Kimsə çağırsa, neyləyəcəksən? Tez ol, odun generatorunu qoş, brat!', 'The radio went silent, Ali. What if somebody calls? Quick, start the wood generator, brother!', 'Telsiz sustu, Ali. Biri çağırırsa ne yapacaksın? Çabuk ol, odun jeneratörünü çalıştır, kardeş!'),
  on(13.1), press('Take', 8, 'Generatora odun at', 'Put wood into the generator', 'Jeneratöre odun at'), act('s3/Burns', 'Lit_Loop', 1.2), sound('Signal_motor', .7), cap('(motor işə düşür, işıq qayıdır)', '(the engine starts, the light comes back)', '(motor çalışıyor, ışık geri geliyor)'),
  shot('H04', 'Üçü bir masada: Əlinin gözü ilə, qarşıda Nigar və Cavidan, ortada üç stəkan çay (buğsuz). Pəncərənin qara şüşəsində masa əks olunur, Cavidanın yerində yalnız lampanın parıltısı.', 6), on(21.55),
  line(A, 'Burada bir qayda var: radio susmamalıdı. Radio enerji ilə yaşayır.', 'There is one rule here: the radio must not fall silent. The radio lives on power.', 'Burada bir kural var: telsiz susmamalı. Telsiz enerjiyle yaşar.'),
  shot('H04', 'Üçü bir masada: Əlinin gözü ilə, qarşıda Nigar və Cavidan, ortada üç stəkan çay (buğsuz). Pəncərənin qara şüşəsində masa əks olunur, Cavidanın yerində yalnız lampanın parıltısı.', 6), act('s4/Table', 'Empty_Loop', 2.4),   # he drinks nothing, puts his cap on and goes; his glass stays full
  line(N, 'Az qalıb, iyirmi səkkiz olursan.', 'Not long now, you will be twenty-eight.', 'Az kaldı, yirmi sekiz oluyorsun.'), on(6.9),
  line(R, 'Tort mənim gəmimdə qalıb, yaddan çıxıb. Gətirirəm indi.', 'The cake is still on my boat, I forgot it. I will fetch it.', 'Pasta teknemde kalmış, unutmuşum. Getiriyorum şimdi.'), on(25.0),
  line(A, 'Mənim ailəm elə bu ikisidi.', 'These two are my family.', 'Benim ailem işte bu ikisi.'),
  shot('H05a', 'Pəncərədən gecə dənizi: Cavidanın kiçik qayığı fənərlə qaranlığa uzaqlaşır, bortunda turbin nişanı. Ön planda masada dolu qalan stəkan.', 5), act('s4/Boat', 'Sea_Loop', -1), wait(2),
  # he does not come back (Ali, 29 December, 18:55: "after Cavidan has gone, an hour later, where is that boy, call him over the radio two or three times, worry, look outside"; the movements: Tools/more_acts.py). It is 23:16 when he is first called and does not answer: from then on he calls him at that minute every night
  black(1.), shot('H04', 'Üçü bir masada: Əlinin gözü ilə, qarşıda Nigar və Cavidan, ortada üç stəkan çay (buğsuz). Pəncərənin qara şüşəsində masa əks olunur, Cavidanın yerində yalnız lampanın parıltısı.', 0), act('s4/Late', 'Late_Loop'), title(1.8, 'Qırx beş dəqiqə sonra   23:16', 'Forty-five minutes later   23:16', 'Kırk beş dakika sonra   23:16'),
  line(A, 'Harda qaldı bu uşaq? Gəmisi lap yaxındadı.', 'Where has that boy got to? His boat is quite near.', 'Nerede kaldı bu çocuk? Teknesi çok yakında.'),
  press('Take', 0, 'Cavidanı çağır', 'Call Javidan', 'Cavidan\'ı çağır'), act('s4/Rings1', 'Hears1_Loop', 1.15), line(A, 'Cavidan, Sahil dörddü. Harda qaldın?', 'Javidan, this is Coast Four. Where are you?', 'Cavidan, burası Sahil Dört. Nerede kaldın?'), cap('(yalnız xışıltı)', '(only static)', '(yalnızca hışırtı)'), wait(1.6),
  act('s4/Turns', 'Turns_Loop', .7), line(N, 'Bəlkə eşitmədi. Bir də çağır.', 'Perhaps he did not hear. Call him again.', 'Belki duymadı. Bir daha çağır.'),
  press('Take', 0, 'Bir də çağır', 'Call again', 'Bir daha çağır'), act('s4/Rings2', 'Hears2_Loop', .85), line(A, 'Cavidan, zarafat eləmə. Cavab ver.', 'Javidan, do not joke. Answer me.', 'Cavidan, şaka yapma. Cevap ver.'), cap('(yalnız xışıltı)', '(only static)', '(yalnızca hışırtı)'), wait(2.2),
  black(.8), shot('H04', 'Üçü bir masada: Əlinin gözü ilə, qarşıda Nigar və Cavidan, ortada üç stəkan çay (buğsuz). Pəncərənin qara şüşəsində masa əks olunur, Cavidanın yerində yalnız lampanın parıltısı.', 0), act('s4/Window', 'Window_Loop'), title(1.4, '00:40', '00:40', '00:40'), wait(.9), line(N, 'Fənəri görünür?', 'Can you see his lantern?', 'Feneri görünüyor mu?'), wait(.7), line(A, 'Yox. Heç nə görünmür.', 'No. There is nothing out there.', 'Hayır. Hiçbir şey görünmüyor.'), wait(.6),
  line(A, 'Cavidan həmişə gecikir. Amma heç vaxt susmur.', 'Javidan is always late. But he is never silent.', 'Cavidan hep geç kalır. Ama hiç susmaz.'), wait(1.2),
  black(.8), shot('H04', 'Üçü bir masada: Əlinin gözü ilə, qarşıda Nigar və Cavidan, ortada üç stəkan çay (buğsuz). Pəncərənin qara şüşəsində masa əks olunur, Cavidanın yerində yalnız lampanın parıltısı.', 0), act('s4/Last', 'Hears3_Loop'), title(1.4, '03:10', '03:10', '03:10'), press('Take', 0, 'Yenə çağır', 'Call once more', 'Yine çağır'), act('s4/Rings3', 'End_Loop', .65), line(A, *CALL), cap('(yalnız xışıltı)', '(only static)', '(yalnızca hışırtı)'), wait(3),
  black(1.2), around('Audio/rain_roof', .24), # the desk at 23:16, Rauf's glass where he left it; on the wall as many scratches as days (acilis.py of the opening film draws them)
  # alone at the desk for the first time: what the two knocks are for (it stood at the very beginning until that became a film)
  *night(1, first=[LISTEN, line(A, 'Uşaqlıqdan belədir. Tək olanda iki dəfə döyürəm. Sükutdursa, oyağam. Üçüncü gəlirsə, ya yuxudayam, ya da tək deyiləm.', 'It has been so since I was a child. When I am alone I knock twice. If it stays silent, I am awake. If a third one comes, I am dreaming, or I am not alone.', 'Çocukluğumdan beri böyle. Yalnızken iki kez vururum. Sessizlikse uyanığım. Üçüncü gelirse ya rüyadayım ya da yalnız değilim.')]), *night(2, on(11.1), line(N, 'Cavidan tapılacaq. Səbr et.', 'Javidan will be found. Be patient.', 'Cavidan bulunacak. Sabret.')), *night(3), *night(4, on(24.1), line(N, 'Mən burdayam. Tək deyilsən.', 'I am here. You are not alone.', 'Buradayım. Yalnız değilsin.')),
  *night(5), *night(6, on(37.1), line(N, 'Ümidini itirmə. Mən itirmirəm.', 'Do not lose hope. I am not losing mine.', 'Umudunu kaybetme. Ben kaybetmiyorum.')), *night(7),
  *night(8, on(50.5), hour='22:40'),
  radio(I, 'Sahil dörd, səkkiz gün oldu. Cavidanın axtarışını dayandırırıq.', 'Coast Four, it has been eight days. We are stopping the search for Javidan.', 'Sahil dört, sekiz gün oldu. Cavidan\'ın aranmasını durduruyoruz.'), on(54.75), act('s5/Pours', 'Hot_Loop'), on(63.9),   # she pours his cold tea away and gives him a fresh one
  line(N, 'Onlar dayandı. Biz dayanmırıq.', 'They have stopped. We have not.', 'Onlar durdu. Biz durmuyoruz.'), on(68.1), act('s5/Strikes', 'Struck_Loop', -1),   # he strikes the ban on flying out
  wait(1.2), shot('H05b_d8', 'H05b, divarda 8 cızıq', 1), act('s6/Voice', 'Asks_Loop'), title(1.4, '23:16', '23:16', '23:16'), on(2.3), radio(R, *STILL), on(6.), sound('Signal_door', .8), wait(2.2), shot('H02_bos', 'Qapı açıqdır, heç kim yoxdur: qaranlıq və yağış.', 4), on(13.), cap('(qapı: ikisi tez, biri gec. Açanda heç kim yoxdur)', '(the door: two quick, one late. Nobody is there)', '(kapı: ikisi çabuk, biri geç. Açınca kimse yok)'), on(14.),
  line(A, 'İkisi tez, biri gec. Cavidan qapımı belə döyür.', 'Two quick, one late. That is how Javidan knocks at my door.', 'İkisi çabuk, biri geç. Cavidan kapımı böyle çalar.'),
  shot('H06', 'Masada dəniz xəritəsi, Əlinin əlləri radionu fırladır. Xəritədə qələmlə dənizə uzanan ox. Yanında Nigar, baxışı narahatdır.', 5), on(23.9),
  hold('Take', 3, 'radionu səs gələn tərəfə çevir', 'turn the radio to where the voice comes from', 'telsizi sesin geldiği yöne çevir', does='Turns|Chart_Loop'), on(38.4),
  line(N, 'Mən eşitmədim, Əli. Amma sənə inanıram.', 'I did not hear it, Ali. But I believe you.', 'Ben duymadım, Ali. Ama sana inanıyorum.'), on(47.3),   # meanwhile he writes into the logbook: he told Ilkin, they heard nothing, they are not coming (s6-04)
  line(A, 'Səs dənizdən gəlir. Səhər uçuruq.', 'The voice comes from the sea. We fly in the morning.', 'Ses denizden geliyor. Sabah uçuyoruz.'), on(50.), line(N, 'Təyyarəni mən hazırlayaram.', 'I will get the plane ready.', 'Uçağı ben hazırlarım.'),
  around('Genesis/Birds', .3), shot('H07', 'Səhər 06:40, yağış kəsib. Məntəqənin qarşısında kiçik iki nəfərlik təyyarə, yeşiyin üstündə iki paraşüt çantası: yaşıl və narıncı. Nigar qanadın yanında.', 5),
  at(12.35), line(N, 'İki paraşüt var: biri sənin, biri mənim.', 'Two parachutes: one is yours, one is mine.', 'İki paraşüt var: biri senin, biri benim.'), at(21.), shot('H07_loop', 'H07: Nigar yeşiyin yanında gözləyir', 0), press('Take', 8, 'Radionu təyyarəyə qoy', 'Put the radio into the plane', 'Telsizi uçağa koy'), shot('H07x2', 'H07: kabin, yerdə: radio rəfə qoyulur, kəmər bağlanır', 0), at(3.15),
  line(A, 'Radio da bizimlə gedir. Yolu o göstərəcək.', 'The radio comes with us. It will show the way.', 'Telsiz de bizimle geliyor. Yolu o gösterecek.'), at(7.42), line(N, 'Kəmərini bağla. Gedək Cavidanı tapaq.', 'Fasten your belt. Let us go and find Javidan.', 'Kemerini bağla. Gidip Cavidan\'ı bulalım.'),
  at(14.), shot('H07x2_loop', 'H07: kabində sakit gözləmə', 0), hold('Take', 2, 'mühərriki işə sal', 'start the engine', 'motoru çalıştır'), shot('H07x3', 'H07: pər dönür, təyyarə qalxır, məntəqə aşağıda kiçilir', 0), at(9.8),
  # as a film in three: H08a the flight (H08a_loop while he waits), H08b from the turn to the open door, H08x3 the jump
  around('Genesis/LoopFuelGen', .35), shot('H08a', 'Kabinədən, dənizin üstü, buludlar. Əlinin əlləri sükanda, yanında Nigar. Buludların arxasından dağlı ada çıxır, ucunda sönük mayak.', 3), at(3.),
  line(N, 'Hardan bilirsən, hara uçmalıyıq?', 'How do you know where to fly?', 'Nereye uçacağımızı nereden biliyorsun?'), at(5.3), line(A, 'Səs gurlaşırsa, düz gedirik. Zəifləyirsə, azmışıq.', 'If the voice grows louder, we are right. If it grows weaker, we are lost.', 'Ses güçlenirse doğru gidiyoruz. Zayıflarsa kaybolduk.'),
  at(13.), shot('H08a_loop', 'H08: uçuş, düyməni gözləyir', 0), hold('Forward', 3, 'səsə tərəf uç', 'fly towards the voice', 'sese doğru uç'),
  shot('H08b', 'Eyni kabinə: qarşıdan ağ quş dəstəsi gəlir, ön şüşə çatlayır, motordan tüstü çıxır.', 4), at(8.2),
  line(N, 'Əli, ehtiyatlı ol! Quşlar!', 'Ali, look out! Birds!', 'Ali, dikkat et! Kuşlar!'), at(10.4), line(A, 'Bərk tut!', 'Hold on!', 'Sıkı tutun!'), sound('Signal_hit', .9), around('Genesis/Wind', .4), at(11.4), cap('(zərbə. Motor sönür)', '(a blow. The engine dies)', '(çarpma. Motor duruyor)'), at(14.5),
  line(A, 'Motor söndü! Tullan, Nigar, tullan!', 'The engine is out! Jump, Nigar, jump!', 'Motor durdu! Atla, Nigar, atla!'), at(17.1), line(N, 'Səni qoyub getmirəm!', 'I am not leaving you!', 'Seni bırakıp gitmem!'), at(18.9), line(A, 'Arxanca gəlirəm! Tullan!', 'I am right behind you! Jump!', 'Arkandan geliyorum! Atla!'),
  at(31.4), shot('H08b_loop', 'H08: qapı açıqdır, düyməni gözləyir', 0), press('Jump', 8, 'Tullan', 'Jump', 'Atla'), shot('H08x3', 'H08: Əli tullanır', 0), at(3.),
  around('Genesis/Wind', .6), shot('H09', 'Havada, Əlinin gözü ilə: yuxarıda yaşıl paraşüt, aşağıda ada və sahil, solda uzaqda narıncı paraşüt küləklə sönük mayaka tərəf gedir.', 6),
  # as a film in three: H09 falls until he pulls (H09_loop goes round while he waits), H09x2 from the pull to the trees. Without them the picture stands.
  # Then he lies where the game begins, under his canopy in the firs, and gets up from there: no film stands between it and the game (it was H09x3, on a shore)
  at(6.9), shot('H09_loop', 'H09: sərbəst düşmə, düyməni gözləyir', 0), hold('Jump', 1.5, 'paraşütü aç', 'open the parachute', 'paraşütü aç'), shot('H09x2', 'H09: dəstəyi çəkir, paraşüt açılır, Nigarı külək mayaka aparır, o sahilə düşür', 0), at(6.3), line(N, 'Əli!', 'Ali!', 'Ali!'), at(8.), line(A, 'Nigar!', 'Nigar!', 'Nigar!'), wait(1.5), at(25.7), black(1.), around('Genesis/Wind', .3),
  wake('Back', 8.4), cap('(külək, uzaqda dəniz)', '(wind, and the sea far off)', '(rüzgâr, uzakta deniz)'), wake('Side', 3.1),
  line(A, 'Nigar, eşidirsən məni?', 'Nigar, can you hear me?', 'Nigar, beni duyuyor musun?'), wait(.5), sound('Signal_hiss', .35), wait(.6), radio(N, *HERE), wait(.6), radio(R, '...eşidirsənsə, biz hələ...', '...if you can hear me, we are still...', '...duyuyorsan, biz hâlâ...'), wake('Dies'), sound('Signal_relay', .4), wait(.4),
  cap('(radio sönür. Yaşıl lampa zəif-zəif döyünür)', '(the radio dies. Its green lamp beats faintly)', '(telsiz sönüyor. Yeşil lambası hafif hafif atıyor)'),
  title(3.2, 'Nigar mayaka düşüb. Cavidan səkkiz gündür itib.', 'Nigar came down at the lighthouse. Javidan has been missing for eight days.', 'Nigar fenere düştü. Cavidan sekiz gündür kayıp.'),
  title(2.2, 'Radioya enerji ver.', 'Give the radio power.', 'Telsize enerji ver.'),
 ],
 'yuxu': [
  black(1.5), around('Audio/rain_roof', .16), shot('H13a', 'H04 ilə eyni otaq və eyni masa, amma hər şey bir az çox isti və işıqlıdır. Nigar çay süzür, qapıda Cavidan durub gülür. Divar saatı 23:16.', 6), act('s13/Dream', 'Table_Loop'), on(7.),
  line(R, 'Sahil dörd, oyan görək, çox yatırsan!', 'Coast Four, wake up, you sleep too much!', 'Sahil dört, uyan bakalım, çok uyuyorsun!'), wait(1.5), on(11.8), LISTEN, act('s13/Third'), wait(1.25), on(18.6),
  cap('(üçüncü zərbə masanın altından gəlir)', '(the third knock comes from under the table)', '(üçüncü vuruş masanın altından geliyor)'), sound('Signal_knock', .8),
  shot('H13b', 'Eyni otaq: döşəmədən qara su qalxır, masanın ayaqları suda. Cavidan hələ gülür, papağından su axır.', 5), on(24.), wait(2.5), on(26.9), black(1.2), shot('H13c', 'Ada evində öz çarpayısı, qaranlıq', 0), act('s13b/Bed', 'Bed_Loop'),   # H13c: only as film, the picture version stays black
  cap('(nəfəs. Öz çarpayısı)', '(breathing. His own bed)', '(nefes. Kendi yatağı)'), press('Knock', 10, 'Çarpayının taxtasını iki dəfə döy', 'Knock twice on the wood of the bed', 'Yatağın tahtasına iki kez vur'), act('s13b/Silent'), wait(5), on(39.5),
  line(A, 'Sükutdur. Oyağam.', 'Silence. I am awake.', 'Sessizlik. Uyanığım.'), wait(1.2), on(49.2), act('s13b/Empty', 'Drop_Loop'), on(50.7), sound('Signal_drop', .4), cap('(arxada, damdan bir damcı düşür)', '(behind him a drop falls from the roof)', '(arkasında çatıdan bir damla düşüyor)'),
 ],
 'yazi': [
  around('Audio/radio_shortwave', .3), shot('H19a', 'Kompüter evinin içi: köhnə ekranda iki dalğa xətti üst-üstə, qarşıda lent oxuducusu və kiçik radio.', 4), act('s19/Wait_Loop'),
  title(4, 'Yazı 1: yeddinci lent.   Yazı 2: bu gecənin 23:16-sı', 'Recording 1: the seventh tape.   Recording 2: tonight\'s 23:16', 'Kayıt 1: yedinci bant.   Kayıt 2: bu gecenin 23:16\'sı'),
  act('s19/Tape', 'Tape_Loop'), on(.9), radio(R, *STILL), # first his voice in the noise; with the noise it goes, and hers is what was under it
  hold('Take', 4, 'küyü sil', 'remove the noise', 'gürültüyü sil', does='Clean|Clean_Loop'), around('Genesis/LoopDrone', .2), cap('(küy silinir, Cavidanın səsi itir)', '(the noise goes, and Javidan\'s voice with it)', '(gürültü siliniyor, Cavidan\'ın sesi kayboluyor)'), on(8.),
  line(N, 'Əli, eşidirsənsə, biz hələ buradayıq.', 'Ali, if you can hear me, we are still here.', 'Ali, duyuyorsan, biz hâlâ buradayız.'), on(11.9),
  shot('H19b', 'Otağın o başında buzlu şüşə, üstündə “Müşahidə otağı”. Şüşəyə içəridən bir ovuc söykənib, üz görünmür. Kənarda sahil işığı və bir çay stəkanı.', 6), act('s19/Walk', 'Walk_Loop', 2.4),
  press('Take', 10, 'Əlini şüşəyə qoy', 'Lay your hand on the glass', 'Elini cama koy'), act('s19/Palm', 'Palm_Loop'), on(18.9), wait(2), on(21.), line(A, 'Nigar... Bəs Cavidan hanı?', 'Nigar... Then where is Javidan?', 'Nigar... Peki Cavidan nerede?'), on(24.2),
  act('s19/Genesis', 'Genesis_Loop'), on(24.9), line(A, '23:16-da danışan Nigar imiş. Cavab mayakdadır.', 'It was Nigar speaking at 23:16. The answer is in the lighthouse.', '23:16\'da konuşan Nigar\'mış. Cevap fenerde.'), on(29.3),
 ],
 'qulle': [
  around('Genesis/Wind', .3), shot('H22a', 'Mayakın idarəetmə otağı, gecə: köhnə panel, dəyirmi pəncərələr. Panelin yanında Cavidan durub, papaqsız, saçından su damır, ayağının altında su.', 6), act('s22/Come', 'Panel_Loop'), on(2.6),
  line(A, 'Cavidan. Tapdım səni.', 'Javidan. I found you.', 'Cavidan. Buldum seni.'), wait(1.2), on(13.6), radio(N, *HERE), on(17.5),
  line(A, 'Bəs qapını kim döyürdü?', 'Then who was knocking at the door?', 'Peki kapıyı kim çalıyordu?'), on(20.9), sound('Signal_metal', .8), cap('(Cavidan dəmiri döyür: iki tez, bir gec)', '(Javidan knocks on the metal: two quick, one late)', '(Cavidan demire vuruyor: ikisi çabuk, biri geç)'), on(24.6),
  line(R, 'Nigar çoxdan sahildədir. Səni gözləyir.', 'Nigar has been ashore for a long time. She is waiting for you.', 'Nigar çoktan sahilde. Seni bekliyor.'),
  shot('H22b', 'Divarda əl ilə yazı: “Mayakı elə işə sal ki, sən gedəndən sonra da yansın. İşıq olsa, dənizdəki evi tapar.” Yanında pəncərədən dənizin o üzündə bir işıqlı nöqtə. (Yazı oyunda altyazı kimi də verilir.)', 5), on(43.4),
  read(6, 'Start the lighthouse so that it burns on when you are gone. With a light, whoever is at sea finds home.', 'Feneri öyle çalıştır ki sen gittikten sonra da yansın. Işık olursa denizdeki evi bulur.'),
  on(59.4), shot('H23', 'Panel yaxından: dörd böyük qol/düymə, 23:15 göstərən mexaniki saat, sönük “Müstəqil qidalanma” lampası, Əlinin əli.', 5), act('s23/Clock_Loop'),
  title(1.6, '23:15', '23:15', '23:15'),
  press('Take', 0, '200 kW ilə şlüzü aç', 'Open the sluice with 200 kW', '200 kW ile savağı aç'), act('s23/First', 'First_Loop', 2.6), sound('Signal_relay'), press('Take', 0, 'Ehtiyatı başlanğıc mühərrikinə ver', 'Give the reserve to the starting motor', 'Yedek gücü marş motoruna ver'), act('s23/Second', 'Second_Loop', 2.1), sound('Signal_relay'),
  press('Take', 0, 'Zədələnmiş xətti ayır', 'Cut off the damaged line', 'Hasarlı hattı ayır'), act('s23/Third', 'Over_Loop', 3.8), sound('Signal_relay'), sound('Signal_motor', .8), cap('(turbin sürət yığır)', '(the turbine gathers speed)', '(türbin hızlanıyor)'),
  hold('Take', 6, 'düymə', 'the switch', 'düğme', does='Push|Held_Loop'), sound('Signal_relay'), wait(.35), sound('Signal_relay'), wait(1.3), sound('Signal_relay'), title(1.6, '23:16', '23:16', '23:16'),
  shot('H24', 'Eyni panel: “Müstəqil qidalanma” lampası yaşıl yanır, saat 23:16. Yanında Cavidan, sakit üz. Əlinin əli düymənin üstündə.', 5), on(22.6),
  line(R, 'Əli, əlini çək.', 'Ali, take your hand away.', 'Ali, elini çek.'), on(25.), line(A, 'Çəksəm, yenə sönəcək.', 'If I do, it will go dark again.', 'Çekersem yine sönecek.'), wait(1.5), on(29.6), line(R, 'Çək.', 'Let go.', 'Çek.'),
  press('Letgo', 0, 'Əlini çək', 'Let go', 'Elini çek'), act('s23/Open'), wait(5), title(3, '23:17', '23:17', '23:17'), on(44.),
  shot('H24b', 'Mayakın işığı gecə dənizini süpürüb uzaq sahildəki kiçik pəncərəyə düşür. Pəncərədə bir kölgə ovcunu şüşəyə qoyub.', 6), wait(3), at(7.9), black(2),
  around('Audio/rain_heavy', .35), shot('H25a', 'Sahil 4, gerçək gecə, fırtına. Eyni masa, üç stəkandan BUĞ QALXIR (oyunda ilk dəfə). Əli tək, radio masada, yanında kağız: “Tez qayıdıram. Çayı soyutma. 28!”', 5), act('s25/Tea', 'Tea_Loop', 1.2), CALLS, cap('(kağız: “Tez qayıdıram. Çayı soyutma. 28!”)', '(the note: “Back soon. Keep the tea warm. 28!”)', '(kâğıt: “Çabuk dönerim. Çayı soğutma. 28!”)'),
  on(11.5), radio(R, 'Çay qoy, gəlirəm!', 'Put the tea on, I am coming!', 'Çay koy, geliyorum!'), on(15.5),
  shot('H25b', 'Açıq növbə dəftəri yaxından, əl yazısı, üç sətir: “Cavidan: batırıq. Zarafat. Radionu 1 dəqiqə söndürdüm.”', 4), act('s25/Notes', 'Notes_Loop', .6), read(4, 'Three times in the log: “Cavidan: we are sinking. A joke. Switched the radio off for a minute.”', 'Defterde üç kez: “Cavidan: batıyoruz. Şaka. Telsizi 1 dakika kapattım.”'),
  shot('H25c', 'Fırtınada kiçik qayıqda Cavidan və Nigar, ayaqlarının altında su. Cavidan öz narıncı jiletini Nigara geyindirib kəmərini sıxır, gülümsəyir. Bortda turbin nişanı.', 6), wait(2.5), at(15.5),
  shot('H25d', 'Sahil 4: rəqəmli saat 23:16, radio, Əlinin üzü yan tərəfdən, gülür.', 3), act('s25/Laughs', 'Off_Loop'), on(20.7),
  radio(R, 'Sahil dörd, çay qoy, batırıq!', 'Coast Four, put the tea on, we are sinking!', 'Sahil dört, çay koy, batıyoruz!'), on(24.5), line(A, 'Cavidan, efiri zibilləmə.', 'Javidan, do not litter the air.', 'Cavidan, telsizi meşgul etme.'),
  on(27.9), press('Take', 15, 'Radionu söndür', 'Switch the radio off', 'Telsizi kapat'), act('s25/Off'), sound('Signal_relay'), wait(.5), on(34.9), black(1),
  shot('H25e', 'Qayıqda: radionun şkalası sönüb, Nigar əlini ona uzadıb, ağzı açıq. Cavidan ona gülümsəyib fənəri götürür. Dalğa.', 5), wait(2.5), at(12.3),
  around('Audio/rain_roof', .3), shot('H25f', 'Sahil 4: üstü örtülü üç stəkan, buğ yoxdur. Tort üçün boş yer. Saat 23:56.', 4), act('s25/Last'), on(38.4), act('s25/Cover', 'Table_Loop'), on(43.85), press('Knock', 6, 'İki dəfə döy', 'Knock twice', 'İki kez vur'), act('s25/Silent'), wait(6),   # no third knock comes, and no other sound
  cap('(sükut. Heç nə)', '(silence. Nothing)', '(sessizlik. Hiçbir şey)'), on(57.5), black(.6), title(2.4, 'Qırx dəqiqə sonra', 'Forty minutes later', 'Kırk dakika sonra'), shot('H25f', 'Sahil 4: üstü örtülü üç stəkan, buğ yoxdur. Tort üçün boş yer. Saat 23:56.', 4), act('s25/Wakes'), on(67.8), act('s25/Far'), on(70.6), cap('(uzaqda bir işıq: ikisi tez, biri gec)', '(far off a light: two quick, one late)', '(uzakta bir ışık: ikisi çabuk, biri geç)'), on(76.85),
  shot('H25g', 'Kağızın arxası yaxından: “Cavidanın qayığındayam. Tort sürprizdir.” Döşəmədə sınmış stəkan.', 4), act('s25/Back'), on(80.), read(3, '“I am on Cavidan\'s boat. The cake is a surprise.”', '“Cavidan\'ın teknesindeyim. Pasta sürpriz.”'), on(84.7), act('s25/Runs'), on(90.1), black(.6),
  around('Audio/rain_heavy', .4), shot('H25h', 'Gecə dənizi, fırtına: Əli kiçik qayıqdan əyilib suda jiletli Nigarın əlindən tutur. Uzaqda bir fənər sönür.', 6), at(1.4), cap('(ikisi tez... üçüncü gəlmir)', '(two quick... the third does not come)', '(ikisi çabuk... üçüncü gelmiyor)'), wait(2.5), at(16.6),
  around('Genesis/Wind', .14), shot('H25i', 'Səhər, sakit dəniz: suyun üstündə yalnız yun papaq və yaş hədiyyə qutusu üzür.', 5), wait(3), at(9.5), black(1.5),
  shot('H26', 'Mayakın içi: Cavidan qapının sürgüsündə, qapının arxasından ağ işıq gəlir.', 4), act('s26/Door_White', '', 1.4), line(A, 'Mən səni eşitmişdim.', 'I had heard you.', 'Ben seni duymuştum.'), on(5.), line(R, 'Bilirəm.', 'I know.', 'Biliyorum.'), wait(3), on(20.3),
  # What he sees now: each time the island first, then the white room, in the same frame. No new word is spoken; what is written on a sheet is read out below for those who play in another language.
  shot('H26p_1', 'Ağ quş dəstəsi, çatlayan təyyarə şüşəsi', 2.5), shot('H26p_2', 'Ağ köpük quşlar kimi qalxır, dalğa Əlinin qayığını aşırır', 5), sound('Signal_hit', .5),
  shot('H26q_1', 'Sahilə gələn dalğa', 2), shot('H26q_2', 'Üz maskasında nəfəs: buğlanır, açılır', 5),
  shot('H26c_1', 'Yaşıl lampa və köhnə ekranda GENESIS-in xətti', 2.5), shot('H26c_2', 'Ürək cihazı, üstündə GENESIS yazılıb', 5.5), sound('Signal_beep', .35),
  shot('H26a_1', 'Tavandan metal qaba düşən damcı', 2), shot('H26a_2', 'Dərman damcısı (sistem)', 2.5), sound('Signal_drop', .8),
  shot('H26b_1', 'Çarpayının ayağında paslı lövhəcik “4”', 2), shot('H26b_2', 'Təmiz lövhəcik “Otaq 4”', 3),
  shot('H26d_1', 'Yeddi paslı çarpayı, divarda yeddi cizgi', 3.5), shot('H26d_2', 'Çarpayıdan asılan həkim vərəqi: “Hər axşam 23:16”, yeddi dolu sətir, qadın əli səkkizincini yazır', 10),  read(4, '(the chart: “To wake him: familiar voices and things. Every evening, 23:16”)', '(çizelge: “Uyandırmak için: tanıdık sesler ve eşyalar. Her akşam 23:16”)'),
  shot('H26e_1', 'Radio və xışıltı', 2), shot('H26e_2', 'Ağ xalat, döş nişanı “Dr. İlkin”, telefonla danışır', 5.5), sound('Signal_alarm', .22),
  shot('H26f_1', 'Fırlanan yeddinci lent', 2), shot('H26f_2', 'Maskanın altında tərpənən dodaqlar', 4.5), sound('Signal_steps', .5),   # her steps in the corridor: seven, and one more (s15.way1); her hands come with the last
  shot('H26g_1', 'Budaqdan asılan yaş jilet, sıxılmış kəmər', 2), shot('H26g_2', 'Dizinin üstündə jilet saxlayan qadın əlləri, narıncı şərf', 6),
  shot('H26h_1', 'Buzlu şüşədəki ovuc', 2), shot('H26h_2', 'Otaq qapısının şüşəsinə söykənən əl, narıncı şərf', 4.5),
  shot('H26i_1', 'Dənizi süpürən işıq', 2.5), shot('H26i_2', 'Divarda qəzet parçası, pəncərədən uzaqda mayakın işığı keçir', 6),  cap('(qəzet: “Köhnə mayak qəzadan sonra yenidən yandırıldı”)', '(the paper: “Old lighthouse lit again after the accident”)', '(gazete: “Eski fener kazadan sonra yeniden yakıldı”)'),
  shot('H26j_1', 'Suda bitən ayaq izləri', 3), shot('H26j_2', 'Qəza gecəsi, bulanıq: Nigar yaş paltarda, ayaqyalın qapıda, arxasında dəhliz boyu yaş izlər', 7),
  shot('H26k_1', 'Jiletdəki turbin nişanı', 2), shot('H26k_2', 'Cavidanın papağının içində eyni nişan', 3), sound('Signal_relay', .4),
  shot('H26l_1', 'Dəstək fırladan əl', 2), shot('H26l_2', 'İki ovuc arasında saxlanan əl', 4),
  shot('H26m_1', 'Radio, şkala yanır', 2), at(.55), radio(R, 'Əlin yenə soyuqdu.', 'Your hand is cold again.', 'Elin yine soğuk.'), shot('H26m_2', 'Yaxından danışan qadın dodaqları', 4.5), at(.95), line(N, 'Əlin yenə soyuqdu.', 'Your hand is cold again.', 'Elin yine soğuk.'),   # the same words: first his, over the radio, then hers
  shot('H26n_1', 'Taxtanı iki dəfə döyən barmaq', 3), shot('H26n_2', 'Saat 23:16: çarpayının dəmirini döyən barmaq, qaşıq stəkana dəyir', 7), sound('Signal_knock', .6), wait(.34), sound('Signal_knock', .6), wait(2.2), sound('Signal_glass', .8),
  shot('H26r_1', 'Əlində radio, Cavidanın gündüz söhbətləri', 2), shot('H26r_2', 'Çarpayının yanında kiçik lent oxuducusu, üstündə “Cavidan, köhnə çağırışlar”; Nigarın barmağı düyməni basır', 3), sound('Signal_relay', .5), read(3, '(the label: “Javidan, old calls”)', '(etiket: “Cavidan, eski çağrılar”)'),
  shot('H26o_1', 'Ocağın o üzündə oturan Cavidan', 2.5), shot('H26o_2', 'Çarpayının o üzündə boş stul: papaq, açılmış qutu, üç stəkan', 8),
  wait(1), shot('H26', 'Mayakın içi: Cavidan qapının sürgüsündə, qapının arxasından ağ işıq gəlir.', 4), act('s26/White_Calm'),
  wait(2), on(29.), black(1.5),
 ],
 'secim': [
  around('Genesis/Fire', .3), shot('H27', 'Gecə sahili: ocaq, yanında Cavidan oturub stəkan tutur, yanı boşdur. Sağda kiçik qayıq. Arxada yanan mayak. Dənizin o üzündə bir işıqlı pəncərə.', 6), at(6.3),
  line(A, 'Sən gəlmirsən?', 'Are you not coming?', 'Sen gelmiyor musun?'), at(9.2), line(R, 'Mənim yerim burdadır. Get, çayını soyutma.', 'My place is here. Go, do not let your tea get cold.', 'Benim yerim burası. Git, çayını soğutma.'), at(24.4), shot('H27_loop', 'H27: Cavidan oda baxır, alov oynayır; seçim gözləyir', 0),
  choose(('Ocağın yanında otur. Cavidanla qal', 'Sit down by the fire. Stay with Javidan', 'Ateşin yanına otur. Cavidan\'la kal'), ('Qayığa min. Nigarın səsinə get', 'Get into the boat. Go to Nigar\'s voice', 'Kayığa bin. Nigar\'ın sesine git')),
 ],
 'ocaq': [
  around('Genesis/Fire', .3), shot('H28a', 'Ocağın yanında, Əlinin gözü ilə: Cavidan yanında oturub radioya baxır, stəkandan buğ qalxmır, uzaqda işıqlı pəncərə.', 6), at(4.6), radio(N, *HERE), wait(4), at(26.6), black(2.5),
  cap('(bir barmaq iki dəfə döyür)', '(a finger knocks twice)', '(bir parmak iki kez vuruyor)'), sound('Signal_knock', .8), wait(.3), sound('Signal_knock', .8), wait(2.4), cap('(stəkan cavab verir)', '(a glass answers)', '(bir bardak cevap veriyor)'), sound('Signal_glass', .7), wait(2),
  title(4, 'Çay soyudu', 'The tea went cold', 'Çay soğudu'), title(3, 'Sahilə qayıtmaq olar: hekayə orada gözləyir', 'You can go back to the shore: the story waits there', 'Sahile dönebilirsin: hikâye orada bekliyor'),
 ],
 'qayiq': [
  around('Audio/sea_surf', .25), sound('Audio/boat_push_000', .7), shot('H28b', 'Qayıqdan geriyə: sahildə ocağın yanında Cavidan əlini qaldırıb, kiçilir. Mayak yanır.', 6), sound('Audio/boat_oar_000', .6), wait(1.5), sound('Audio/boat_oar_001', .5), wait(1.5), at(24.6), black(3), around('Genesis/LoopDrone', .07),
  line(I, 'Eşidirsənsə, barmağımı sıx.', 'If you can hear me, squeeze my finger.', 'Beni duyuyorsan parmağımı sık.'), hold('Take', 2.5, 'barmağı sıx', 'squeeze the finger', 'parmağı sık'),
  shot('H29a', 'Xəstəxana otağı, Əlinin gözü ilə yataqdan: ağ tavan, yuvarlaq lampa, yanında Nigar, narıncı şərf, ağlayıb gülür. Divar saatı 23:1_ , axırıncı rəqəmi Nigarın çiyni örtür. Çarpayının ayağında “Otaq 4”. O biri tərəfdə boş stulda duz izli papaq. Masada üç stəkan. BUĞ GÖRÜNMÜR.', 7), act('s29/Wake', 'Wait_Loop'), on(10.3),
  line(A, 'Sahil dörd eşidir. Adım Əlidi.', 'Coast Four hears you. My name is Ali.', 'Sahil dört duyuyor. Adım Ali.'), wait(1.5), on(19.3), line(N, 'Sən gəldin. Mən ona görə sağam.', 'You came. That is why I am alive.', 'Sen geldin. Ben o yüzden sağım.'), wait(1.5), on(27.3),
  line(N, 'Əli, əlini çək. Çayını gətirim.', 'Ali, let go. I will bring your tea.', 'Ali, elini çek. Çayını getireyim.'), on(30.), press('Letgo', 15, '', '', ''),
  shot('H29b', 'Əlinin əli çarpayının dəmir kənarında, yaxından. Divardan nazik işıq zolağı keçir. Heç kim görünmür.', 7), act('s29/Part', 'Quiet_Loop'), on(41.1), sound('Audio/tea_pour_000', .8), cap('(çay süzülür)', '(tea is being poured)', '(çay dökülüyor)'), on(48.4),
  line(N, 'Hələ də yanır?', 'Is it still burning?', 'Hâlâ yanıyor mu?'), wait(2), on(51.), press('Knock', 10, '', '', ''), act('s29/End'), wait(3.4), on(58.6), black(1.2), wait(1.6), sound('Signal_glass', .9), wait(3.5), around('Audio/sea_surf', .3), cap('(dəniz)', '(the sea)', '(deniz)'), wait(2),
  title(4, 'İşıq sönmədi', 'The light did not go out', 'Işık sönmedi'), title(5, '23:16', '23:16', '23:16'),
 ],
}

# Where the script gives the sentence in all three languages (Tools/story.json, its lines.json), its own words stand.
GIVEN = {r['az']: (r['az'], r['en'], r['tr']) for r in json.loads((Path(__file__).parent / 'story.json').read_text(encoding='utf-8'))}
used = set()
def own(w):
    if w[0] in GIVEN: used.add(w[0])
    return GIVEN.get(w[0], w)
# The voice of a sentence is a file named after who says it and what: /Game/Genesis/Tale/N_<who>_<crc of the Azerbaijani>_AZ (Art/genesis/tale/*.flac). A sentence that is changed
# has no voice until it is said anew, and is only written; one said in two places is recorded once. Three of Əli's are older than this story. --voices <file.json> writes the list for whoever records them.
SAID = {'Odun at, ay kütbeyin. Nəylə yansın?': 'Self/no_fuel_2', 'Cərəyan yoxdur. Kabelə bax, Əli.': 'Self/lack_power_2', 'Hamısını birdən qoşdum. Bir generator da lazımdı.': 'Self/overload_1', 'Sahil dörd eşidir. Adım Əlidi.': 'Self/story_answer_1'}
VOICES = {}
def voice(who, w, where):
    if who in ('', 'Cap', 'Knock'): return ''
    name = SAID.get(w[0]) if who == 'Ali' else None
    name = name or f'Tale/N_{who}_{zlib.crc32(w[0].encode("utf-8")):08x}'
    VOICES.setdefault(name, {'file': name.split('/')[1] + '_AZ', 'folder': name.split('/')[0].lower(), 'who': who, 'az': w[0], 'en': w[1], 'tr': w[2], 'where': []})['where'].append(where)
    return name
def q(s): return 'TEXT("' + s.replace('\\', '\\\\').replace('"', '\\"') + '")'
# What Rauf (Cavidan is his name for whoever plays; the keys and the files keep the old one) and he talk about over the radio by day (GenesisSignal.cpp, NextChat), and the dreams in which he
# sits down beside him (GenesisDream.cpp): Tools/radio_talks.json, the script's own file, [{"id", "after", "until", "needs", "sees", "era", "short", "lines": [[who, az, en, tr, tone]]}].
# In a dream a line may also be ["?", "az|en|tr", "az|en|tr"], what he can say, with ["1", who, ...] and ["2", who, ...], the answers to it; and ["*", "wake"], ["*", "knock2"], ["*", "knock2+1"].
STEPS = ['', *('S.' + x for x in 'crank way power whole dream beds antenna vest trail reader tape fire1 filter breath rec two genesis reserve lastfire tower'.split())]
THEN = {'rg.30': 'rg.29', 'rg.31': 'rg.30'}                                         # these three only one after the other
LATER = {'rg.38': 'S.genesis', 'yuxu.r6': 'S.two'}; BEFORE = {'yuxu.r3': 'S.two'}   # the last talk; the dream of the night in which the two recordings were laid over each other; and one that has to come before it
chats, dreams, TONE = [], [], {}
def told(key, lines):
    assert key not in AIR and lines and all({'Əli': A}.get(l[0], l[0]) in (A, N, R, 'Cap') for l in lines), key
    AIR[key] = [({'Əli': A}.get(l[0], l[0]), *l[1:4]) for l in lines]
    for l in lines: TONE[l[1]] = l[4] if len(l) > 4 else ''
for t in json.loads(Path(__file__).with_name('radio_talks.json').read_text(encoding='utf-8')):
    k, lines = t['id'], t['lines']; after, until = LATER.get(k, t.get('after') or ''), BEFORE.get(k, t.get('until') or ''); assert {after, until} <= set(STEPS), k
    if not k.startswith('yuxu.'):
        told(k, lines); chats.append((k, after, until, '' if k in LATER else THEN.get(k, t.get('needs') or ''), t.get('sees') or '', int(t.get('era') or 0), STEPS.index(after), bool(t.get('short'))))
        if t.get('short'): told(k + '.r', [l for l in lines if l[0] == R])          # said again it is only the recording: he has answered it once
        continue
    ask = [l for l in lines if l[0] == '?']; wake = lines.index(['*', 'wake']); at = lines.index(ask[0]) if ask else wake; assert len(ask) < 2, k
    said = lambda part: [l for l in part if l[0] not in ('*', '?', '1', '2')]
    told(k, said(lines[:at])); told(k + '.w', said(lines[wake:]))
    if ask:
        for n in (1, 2): told(f'{k}.{n}', [[A, *ask[0][n].split('|')], *(l[1:] for l in lines if l[0] == str(n))])
        if said(lines[at:wake]): told(k + '.b', said(lines[at:wake]))
    dreams.append((k, after, until, k in LATER, ['*', 'knock2+1'] in lines[:at], ['*', 'knock2'] in lines[wake:], k + '.b' in AIR, [ask[0][n].split('|') for n in (1, 2)] if ask else [[''] * 3] * 2))
yes = lambda b: str(bool(b)).lower(); q3 = lambda w: '{' + ','.join(map(q, w)) + '}'; HEAD = '// Written by Tools/story_lines.py out of Tools/radio_talks.json. Do not edit.\n'
(SRC / 'GenesisChats.inl').write_text(HEAD + ''.join(f'\t{{{",".join(map(q, c[:5]))},{c[5]},{c[6]},{yes(c[7])}}},\n' for c in chats), encoding='utf-8')
(SRC / 'GenesisDreams.inl').write_text(HEAD + ''.join(f'\t{{{",".join(map(q, d[:3]))},{",".join(map(yes, d[3:7]))},{{{q3(d[7][0])},{q3(d[7][1])}}}}},\n' for d in dreams), encoding='utf-8')
out = ['// Written by Tools/story_lines.py. Azerbaijani, English, Turkish. Do not edit.']
for scene, parts in AIR.items():
    for n, (who, *w) in enumerate(parts):
        w = own(w)
        assert len(w) == 3, (scene, w)
        out.append(f'\t{{{q(scene)},{q(voice(who, w, scene) or f"{scene}.{n}")},{q(who)},false,0,{{{",".join(map(q, w))}}}}},')
(SRC / 'GenesisStory2316.inl').write_text('\n'.join(out) + '\n', encoding='utf-8')
out, shots = ['// Written by Tools/story_lines.py. A scene is a row of beats: scene, kind, of (picture, sound or key), who, seconds, words. Do not edit.'], []
sys.path.insert(0, str(Path(__file__).with_name('grips'))); from saxla import later   # where the look was made to stay longer, the words after it come later
for scene, beats in SCENES.items():
    stage, act_ = 'otaq', ''
    for kind, of, who, long, w in beats:
        assert len(w) == 3, (scene, kind, w)
        if kind == 'Act' and of: *stage_, act_ = of.split('/'); stage = (stage_ or ['otaq'])[0]
        elif kind == 'Hold' and '|' in who: act_ = who.split('|')[0]
        elif kind == 'Act' and who == '@' and long > 0: long = later(stage, act_, long)
        w = own(w)
        if kind == 'Shot': shots.append((scene, of, long, w[0])); w = ('', '', '')
        if kind in ('Line', 'Radio'): of = voice(who, w, scene + (', radio' if kind == 'Radio' else ''))
        out.append(f'\t{{{q(scene)},{q(kind)},{q(of)},{q(who)},{float(long)}f,{{{",".join(map(q, w))}}}}},')
(SRC / 'GenesisScenes.inl').write_text('\n'.join(out) + '\n', encoding='utf-8')
print(f'{sum(map(len, AIR.values()))} lines in {len(AIR)} talks, {sum(map(len, SCENES.values()))} beats in {len(SCENES)} scenes, {len(shots)} pictures')
if '--shots' in sys.argv:
    t = ['# Şəkillər və filmlər: oyunun gözlədiyi adlar', '', '| Ad | Səhnə | Ən azı, san | Nə görünür |', '| --- | --- | --- | --- |'] + [f'| {n} | {s} | {l:g} | {d} |' for s, n, l, d in shots]
    Path(sys.argv[sys.argv.index('--shots') + 1]).write_text('\n'.join(t) + '\n', encoding='utf-8')
if '--left' in sys.argv: print('\n'.join(a for a in GIVEN if a not in used))
if '--voices' in sys.argv:
    Path(sys.argv[sys.argv.index('--voices') + 1]).write_text(json.dumps(list(VOICES.values()), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
