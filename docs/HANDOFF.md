# Wildworks: davam üçün xülasə (son yeniləmə 2026-12-26)

Bu faylı yeni Claude sessiyasına ver: "docs/HANDOFF.md oxu və davam et".
İstifadəçi Azərbaycan/Türk dilində yazır; Azərbaycanca cavab ver.

## 0.9.8 b16: kodun nöqsanları (`fix/source-review`, 26 dekabr, commit edilməyib)

- **Şahmat və domino** sessiyadan ayrıldı: `FGXTables` (`GenesisTables.h`). Sessiyadan nə lazımdırsa, `Home`-dan istəyir.
- **Gamepad** (`WWPad.*`): düymələr hərəkətin öz klavişini basır, ona görə klavişlər dəyişəndə də işləyir. Düymənin adı (`WWKeySays`) görünməz U+2060 işarəsi ilə bitir ki, başqa hərəkətin klavişi sanılmasın; ekrana çıxanda `WWDrawn` onu götürür. Sol çubuq yerimək, sağ çubuq baxmaq; pəncərə açıq olanda sol çubuq göstəricidir, A sol düymədir. LB saxlananda ikinci sıra.
- **Ayarlar → Oyun**: rəng görmə (üç növ), rəng düzəlişi, altyazı və mesajların ölçüsü, düyməni saxlamadan qaçış. **İdarəetmə**: çubuğun dönmə sürəti.
- **Birgə oyun**: gələn yerlər və ədədlər sonlu və xəritənin ölçüsündə olmalıdır, yoxsa xəbər götürülmür. Domino dostla paylaşılır; dostun oynadığı şahmat və domino masada da görünür (`ChessTick`/`DominoTick`: yaddaşdakı oyun dəyişibsə, yenidən oxunur), robot yalnız oturanın kompüterində gediş edir. `GXSpeech` 6: köhnə buraxılışla birləşmir.
- **Oyunçuların buraxılışında** `-gx` və `-ww` açarları işləmir (`WWPlainStart`), 31 redaktor plagini oyuna girmir (`TargetAllowList`).
- **Jurnal**: donma yalnız ardıcıl iki kadr arasında ölçülür.
- **Yoxlamalar**: `Tools/quick.py`, GitHub-da `check.yml`.
- **Oyunda yoxlanmayıb**: qayda sınaqları bu kodla axıra qədər işləməyib, gamepad əldə sınanmayıb.

## 0.9.7 (budaq `try/b15`, 26 dekabr 2026: birləşdirilib, Windows-da hələ yığılmayıb)
Saytda 0.9.6 (`98f40ccb`, main) var. Ali (26 dekabr): hər şey kompüterdə sınansın, problem qalmayanda sayta qoyulsun, ən sonda bütün mənbə main-ə göndərilsin.
İçində nə var, qısaca (oyunçuya görünən siyahı: `Tools/site/index.html`, NEWS):
- **Gündəlik (`WWDiary.*`)**: oyun nə vaxt, harada və niyə dayandı, çökmənin yeri, son hərəkət. Hər 0.5 s-dən uzun dayanma "STILL IN ONE FRAME" sətridir. `Tools/where.py <gündəlik> <exe və pdb qovluğu>` ünvanların adını deyir. Qeydlər yalnız F8 / "Problem bildir" ilə gedir.
- **Açılış (`GenesisReady.cpp`)**: dünya şəkli tam hazır olanda açılır, faiz 1-100. Bahalı qrafika qrupları (Effects, Foliage) yalnız yükləmə şəklinin arxasında dəyişir: oyun vaxtı dəyişəndə hər şeyi yenidən qurur və 0.5-1 s dayandırır.
- **Şahmat (`docs/CHESS.md`)**: analizi ayrıca proqram edir, `Content/Genesis/Chess/caissa.exe` (Caissa 2.0, MIT, özümüz yığmışıq: `Tools/chess/caissa.sh`). Susanda və ya açılmayanda öz mühərrikimiz davam edir. Güclü səviyyədə robotun əvəzinə də o oynayır (təxminən 3200 Elo).
- **Domino, 101 və Telefon (`docs/DOMINO.md`)**, **otaq və dostluq (`docs/COOP.md`)**: dəvəti qəbul etmək oyunu başlatmır, yalnız host başladır.
- **Sahil, qaya, kollar, taxtanın naxışı (`M_Timber`), qara platforma, yeni filiz qayaları, közlər, təkərlər.**

**İdxal.** Dəyişmiş `.glb` yenidən gətiriləndə köhnə şəkillərini saxlayır. Əvvəl adları ilə `python Tools/stale.py --drop <adlar>`, sonra `found_import.py`, `found_skins.py`, `lumen_cards.py`, `real_import.py`, `audio_import.py`, `works_import.py`, `island_ground.py`, `plains_ground.py -wwisland`, `detail_import.py`, `stone.py`, ən sonda `lighter.py`. Sonra `stale.py --lost`. `stale.py --drop` adsız işlədilsə, ağcaqayınlar və mədənin girişi də silinib yenidən gətirilir.

**Gizli sınaq.** Oyunu heç kim görmədən, siçana və klaviaturaya toxunmadan oynayır (Shipping-də yoxdur):
- `Tools/walks/*.txt` gəzintilərdir: hərəsinin başında sınadığı şeyin izahı və oyunu açan sətir var. Əmrlərin və sorğuların siyahısı `Source/Wildworks/GenesisHand.cpp`-nin başındadır.
- `powershell -File Tools\walks.ps1 -Exe <Wildworks.exe> [-Only walk,axe] [-Not domino]` hamısını növbə ilə oynadır, `result.txt`-də hər gəzinti üçün düz, səhv, çıxış kodu və uzun kadrlar yazılır.
- `t-*.txt` Testerin nömrələridir (`tekrar-siyahisi.md`): 247 nömrədən 82-si. Qalanına ya şəkil, ya qulaq, ya da insan lazımdır.
- Qaydaların sınağı əvvəlki kimidir: `Tools\check.ps1`, `Tools\coop.ps1 -Room [-Line]`.

**Yığmaq və yayım.** `Tools\release.ps1 <versiya> [-Cooked] [-Publish]`, geri qaytarmaq: `python -I Tools\publish.py --back windows 0.9.6`. Eyni cook ilə yeni versiya oyunçuya təxminən 190 MB-dır, yeni cook ilə 10 GB-a qədər: ona görə model və material dəyişiklikləri bir cook-a yığılır.

## Yeni qrafika (`feature/new-look`, 0.9.3-dən ayrılıb, yalnız kod, kompilyasiya olunmayıb, FPS ölçülməyib)
Ali (24 dekabr, 05:53 UTC): bitmiş bütün işlər son versiyaya yığılsın, sual verilməsin. Söndürmək: `-wwnomega -wwnostones`. Daşlar yalnız Küknar vadisinin kvadratından kənardadır (sahil, dağ).
Mühərrik onsuz da 5.9-dur (ən yeni). Hərəsi ayrıca söndürülə bilir. Dəyişənlər:
| Nə | Köhnə | Yeni | Müqayisə |
|---|---|---|---|
| `r.MegaLights.EnableForProject` (DefaultEngine.ini) | yox | 1 | `-wwnomega` |
| Lampaların kölgəsi (`Shades`) | ən yaxın 6 (Epic), 14 (ən yüksək); soba və mədəndə yox | gecə, mədəndə və ya 3-dən çox lampa yananda hamısı; kölgə ayarı Epic-dən aşağı olsa köhnə qayda | `-wwnomega` |
| Çınqıl (`IsleShingle`, `GX_Shingle1-7`) | yalnız yerin şəkli | relyefli daş, 100 m²-də 150 (64-ü yataq, 86-sı kənardakı tək daşlar), 18-30 m-də itir | `-wwnostones` |
| Dağ daşlığı (`IsleScree`, `GX_Scree1-5`) | yalnız yerin şəkli | sınıq daş, 100 m²-də 95 (57-si yataq, 38-i tək daşlar), 18-30 m-də itir | `-wwnostones` |

Sabit baza `36e8d20f` (0.9.3, build 1) bu budağa birləşdirilib; budaq 0.9.3-ə və 0.9.4-ə qoşulmur (inteqrator: B10). Ayrı nüsxə `Wildworks-look`-dur; `Content`-in çoxu Wildworks-canta ilə sərt bağlantıdadır, ona görə idxaldan ƏVVƏL `Content/Genesis` altında `Found`, `Island`, `Plains` və `UI` faylları (idxal bu dördünə yazır) öz surətinə çevrilir (`look/0.9.3/tools/pack93.ps1.txt`-də Plains və Island üçün edildiyi kimi). Plan: `/mnt/project-files/design/fps/fps-plani-0.9.3.md`, 10.
PC-də: `git lfs pull`, kompilyasiya, `found_import.py`, `found_skins.py`, sonra **`Tools/island_grass.py`** (materialı, ot növlərini və xəritədəki ot məlumatını yenidən yazır, `island_surfaces.py` və `island_ground.py` lazım deyil; onsuz daşlar oyunda HEÇ görünmür, `Island.umap` da öz surəti olmalıdır), sonra `look.ps1` (`dlss`, `nomega`, `nostones`). Yoxla: `r.MegaLights.EnableForProject`, `r.MegaLights.Allowed` və `bAllowMegaLights` adları 5.9-da varmı (sənəddə yalnız `Allowed` tapıldı); jurnalda "GENESIS light: MegaLights on"; daşlar kölgəsiz yaxşı otururmu; maili yerdə havada qalırmı. Daşların meşədə qiyməti ən çoxu .5 ms olmalıdır (4K DLSS Quality).
**Yarpaq və qabıq (build 3, `feature/leaf-look`):** `Tools/leaf_skins.py` tapılmış bitkiləri öz materiallarımıza keçirir (`M_FoundLeaf`, `M_FoundFern`, `M_FoundBark`). Sıra: `found_import`, `found_skins`, `leaf_skins`, sonra MÜTLƏQ `notch_fx`. Jurnalda `WWL BAD` olmamalıdır. Yazdığı yerlər: `Content/Genesis/Found`, `Content/Materials`; `notch_fx` həm də `Content/Props`. Maska yalnız 3 m-ə qədər işləyir (`WWNearMask`), kəsilən ağacda hər yerdə. Kodda düzəlib, oyunda yoxlanmayıb.
Dizayn yoxlaması ikisini də təsdiqlədi (0eaa489e, Blender şəkilləri). Oyunda bax: gəzəndə daşlar 30 m-də birdən peyda olurmu; kölgəsiz havada durmuş kimi görünürmü (görünürsə, toxunduqları yeri tündləşdir); FPS əvvəl və sonra.
Çınqıla növbəti dəfə toxunanda (yığmağı saxlamır): yataqlar (`GX_Shingle1-3`) yalnız yerin çınqıl qatında, ortada sıx olsun; qumda yalnız tək daşlar (`GX_Shingle4-7`) qalsın.
Götürülmədi: Nanite tessellation (hələ experimental, 5.8-də landşaftda səhv bildirilib), Mesh Terrain, Nanite Foliage (experimental).

## 0.9.3: 0.9.2-dən sonra (`feature/0.9.3`, 24 dekabr 07:55 Bakı-dan yığılır, sınaqlar gedir)
Ali (24 dekabr): bu budağa yalnız Kodlayan birləşdirir, bir faylı eyni vaxtda bir söhbət dəyişir (bölgü `/mnt/project-files/test/novbeti-versiya-siyahisi.md`). Çanta, düzəltmə, sandıq və soba fayllarını (GenesisCraft, GenesisWare.h, GenesisChest, GenesisKiln) yalnız inventar söhbəti dəyişir; ChatGPT-nin dizaynı götürülmür (Ali, 24 dekabr 09:30). `Wildworks-canta` qovluğuna toxunulmur.
İçində: 0.9.2, `feature/inventory` (yeni çanta), aşağıdakılar. `feature/fps` hazır olanda bura birləşir.
- **Oyunçunun öz evi** (`GenesisHouse.cpp`, Ali, 24 dekabr: ev bir neçə ip, daş və s. ilə tikilsin, yeni dövrə keçmək üçün əvvəl bu ev tamamlansın): `PlayerHouse`, 40 odun, 20 daş, 10 ip, 10 yarpaq, hamısı daş balta ilə yığılır. Neolitin birinci və məcburi hədəfidir; hissələrdən ev və ya üç tələ artıq onu əvəz etmir (`Home()` silinib). Köhnə yaddaş geri atılmır: `HouseAt` 0-dan böyükdürsə hədəf ödənilib, Mis dövründə və sonra olanlara heç toxunmur. Yaddaşın forması dəyişməyib. Goals siyahısında lazım olanlara planın içindəkilər də sayılır (`Needs`). Pilləkən platforma rəfinə keçib (rəfdə 8 yer var).
  Ev bir tikilidir: gövdə, şüşə (`Hang`), qapı (`V.Part`, 100° bayıra). Yeri `HouseSits` seçir (döşəmə ən hündür yerdən 14 sm yuxarı, daşlar 125 sm aşağı çatır), içindəki əşyanı `HouseSpot` divardan aralayır, soba ocağa oturur. `make_world.ps1 -Only found_import` (3 model və `Icon_PlayerHouse`) və `genesis_catalog.py` lazımdır, ONSUZ BURAXMA: model olmasa Neolit bitmir. Yoxlama: `check.ps1 -Only era`, jurnalda "GENESIS HOUSE" və "GENESIS NOTES". Unreal-da hələ yığılmayıb.
- **Konveyer, boru və xəttin yeri** (`GenesisPorts.cpp`, Alinin 24 dekabr qeydi): konveyer əldə olanda 15 m-də (xətt üçün 35 m) bütün giriş və çıxışlar hər şeyin içindən görünür. Çıxış dolu narıncı dairə, giriş mavi halqa, yuva sarı ildırımdır. Nişana ən yaxın yer özü seçilir (`AimPort`), birinci uc seçiləndən sonra yalnız uyğun gələnlər qalır və yol əvvəlcədən çəkilir. Hansı uca birinci basılsa da, konveyer çıxışdan girişə gedir (`Sends`); köhnə yaddaşda sandıqdan mədənə tərs çəkilmiş konveyeri `Mend` çevirir.
  Konveyerin ucu mədənin, presin, sobanın, yığıcının və metal anbarın ağzına 14 sm girir (`Tuck`). Üstündəkilərin hamısı növbədədirsə, rezin və səs dayanır (`Moves`).
- **Konveyer sistemi** (Ali, 24 dekabr; qaydalar və Satisfactory ilə müqayisə `/mnt/project-files/design/konveyer/conveyor-rules.md`): `FGXLay` = dirəklər (`Via`), hər dirəkdə istiqamət (`Turn`) və hər parçanın forması (`Forms`: 0 sərbəst əyri, 1 düz + 45°/90°, 2 yalnız 90°). Köhnə yaddaşda `Turn` və `Forms` boşdur və yol əvvəlki kimi çəkilir. Yolu `Corners`/`Angled` tapır (radius 1,5 m, sığmasa 1,1 və 0,75 m), yoxuş yalnız düz hissədədir. `Snap` növbəti dirəyi 45°/90° xəttinə çəkir; qaçış düyməsi + təkər formanı dəyişir (`BeltForm`). Dirəkdən dirəyə ən çoxu 25 m (`BeltMost`, yol boyu ölçülür); nə mane olursa `Unfit` sözlə deyir.
- **Açıq uc** `BeltEnd` (kataloqda, menyuda yoxdur; `genesis_catalog.py` işlədilməlidir): son dirəyə ikinci klik konveyeri orada bitirir (`EndOpen`), oradan davam edəndə iki xətt bir `FGXLink` olur (`Join`). Konveyeri itən uc özü silinir (`DropEnds`), ona görə `EraseLink`-dən sonra `Units` indeksləri dəyişə bilər.
- **Bölücü, birləşdirici, süzgəc konveyerin içinə** (`AimCut`, `PlaceCut`): düz yerdə konveyer ikiyə kəsilir, üstündəkilər yerində qalır, qiymətə bir konveyer parçası əlavə olunur (sökəndə o qaytarılır). `hologram.py` yenidən işlədilməlidir (`used_with_spline_meshes`).
- **Yolu dirəklərlə aparmaq** (Alinin Satisfactory şəkilləri, 24 dekabr): birinci uc seçiləndən sonra yerə klik dirək qoyur (`BeltPosts`, ən çoxu 8), təkər hündürlüyü dəyişir (6 m-ə qədər), R axırıncı dirəyi geri alır. Yol dirəklərin üstündən bir qövslə keçir (`Spans`), linkdə `Via` kimi saxlanır, hər dirək konveyerin qiyməti qədərdir, sökəndə qayıdır.
- **Konveyerin üstü**: əşyalar iki rels arasını doldurur (42 sm). `GX_BeltTray` modeli gələndə daş, filiz, kömür kimi şeylər onun içində gedir (`GXLoose`), model yoxdursa əvvəlki kimi.
- **Metal anbar** (`Container`, 1600 ədəd, 4-cü dövr): bir giriş (X -210), bir çıxış (X +210). `genesis_catalog.py` yenidən işlədilməlidir. Model (`GX_Container`, `Icon_Container`) binalar işindən gələcək, ONSUZ BURAXMA: o vaxta qədər yerində kiçik sandıq görünür. Taxta sandıq (400) olduğu kimi qalıb. Dolanda üstündə qırmızı "DOLU" yazılır, mədən 16 daş da yığıb gözləyir, heç nə itmir.
  Yoxlama: `check.ps1 era`, jurnalda "GENESIS PORTS" (18 sətir). Unreal-da hələ yığılmayıb.
- **Testerin 0.9.1 tapıntıları (71, 74, 78, 79, 82)**: tikilinin altında heç nə bitmir (`Tidy`, GenesisWild.cpp: landşaft otu `AddExclusionBox` ilə kəsilir, rənglənmiş bitkilər və adanın öz bitkiləri götürülür; tonqal və sobanın ətrafı 70 sm); külüng və ya
  balta çatmayanda yazı "Yaxınlaş" deyir (`TooFar`, alətin `Reach` ölçüsü); tonqal tapşırığı yalnız od yananda sayılır (`Seen` içində `FireLit`); düzəltmə düyməsinə tez kliklər itmir (`MakeLeft`); kompas geniş açılanda məqsəd lövhəsi gizlənir.
- **Filiz yataqları və böyük qazma maşını** (`GenesisLodes.cpp`, `Art/blender/lodes.py`, `Art/blender/bigdrill.py`, Alinin 24 dekabr qeydi): hər yataqda 1-6 çatlı qaya var (`GX_Lode<Filiz>`, 10 növ, `LayLodes`), yeri yalnız xəritədən çıxır, üstündə köhnə tikili olan yer boş qalır. Əldə mədən olanda 12 m-dəki ən qarşıdakı boş qayanın üstünə özü oturur (`LodeAhead`), hara baxılsa da; fırlatma oyunçunundur. Material çatmayanda maşın plan kimi də yatağa qoyulur və yatağı tutur (`LodeTaken` planları da sayır). Külüngün qırmadığı böyük daşa baxanda ən yaxın boş yatağın filizi və məsafəsi yazılır (`LodeBy`).
  Vadidəki gil bankları `Deposits`-də yox idi, ona görə mədən gilə qoyulmurdu: indi hər bankın yanında gil yatağı var, siyahının sonuna düşür. Əllə qazılan parçalar yerindədir.
  Yeni maşın `FGXUnit::Big`-dir: ağzı x +150, z 62, yuvası (-62, 124, 112), hissələri `MinerHead` (150 sm enir), `MinerAuger`, `MinerWheel`. Köhnə yaddaşdakı kiçik mədənlər olduğu kimi qalır (`Big` = false). Səslər: `LoopDrill`, `LoopCrusher`, dolğun `LoopBelt` (`Tools/drill_audio.py`), eyni anda ən çoxu 3 maşın eşidilir.
  `make_world.ps1 -Only works_import,found_import,real_import` lazımdır; onsuz hər şey əvvəlki kimi işləyir. Yoxlama: `check.ps1 -Only era`, jurnalda "GENESIS LODE". Oyunda bax: maşının maildəki qayada durması, qayanın kənarının yerlə birləşməsi, 12 maşınlı bazada FPS. Unreal-da hələ yığılmayıb.
- **Yemək** (`GenesisMeal.cpp`, `Art/blender/meal.py`, Alinin 24 dekabr qeydi): çantada yeməyə klik edəndə "Ye" çıxır, çiy ət və balıqda yanında "Qızart" (yaxın tonqala odunu ilə birgə qoyur). Yeyəndə pəncərə bağlanır, sol əl yeməyi ağıza aparır, model hər dişləmdə dəyişir. Tonqalın ətrafında ət və balıq çubuqlarda bişir (`Spits`, ən çoxu 8, işıqsız və toqquşmasız). Yanan odda qalan bişmiş ət son tikə bişəndən 3 dəqiqə sonra yanmağa başlayır, sonra hər 10 saniyədə biri (`FGXUnit::Over`, `CharSeconds`, `CharNext`): `Burnt` +15, `FishBurnt` +12 aclıq, güc və can vermir. Odda çiy nəsə varsa və ya od sönübsə, heç nə yanmır. Kataloq yenidən işlədilməlidir (`Tools/genesis_catalog.py`), yoxsa bu iki əşyanın adı yoxdur.
  `make_world.ps1 -Only found_import` lazımdır (11 yeni GLB və yenilənmiş `GX_Campfire`, `GX_Embers`; onsuz əldə çantadakı model görünür). Yoxlama: `check.ps1 -Only era,camp`. Oyunda bax: sol əlin tutuşu və yeməyin ekrandakı yeri (`PoseMeal`: `Rest1`, `Lips`), çubuqların daşların arasında durması, balta əldə olanda yemək. Unreal-da hələ yığılmayıb.
- **Əvvəl ev, sonra axtarış** (Ali, 24 dekabr; `design/ssenari-yeni/ilk-saatlar.md`): `S->SearchAt` evdən (və ya üç tələdən) sonrakı ilk səhər, Mis dövründə və ya üçüncü səhər başlayır (`SearchTick`). Dostların səhifələri `MayLie` ilə bir-bir qoyulur. Yeni mətnlər (`hekaye-2.md`) Alinin razılığını gözləyir, ona görə başlanğıcdakı radio hələ köhnədir.
- **Soba ocaq kimi yanır**: 10 parçaya qədər, hərəsi 4 s (`SmeltSeconds`), haqqı qoyanda ödənilir, sökəndə qayıdır.

## 0.9.2: növbəti (`feature/0.9.2`, hələ yığılmayıb)
PC-də kompilyasiya olunub (editor və Shipping) və sınanıb: rules, era, camp, body, swim (42 yerdən 42-si) keçir, `-gxclimb` 13/13, budağa söykənən ağaca 6 zərbədən 6-sı dəyir, `EndTest` 163 düz, 0 səhv. Paket hələ oynanmayıb.
Yığmazdan əvvəl PC-də ardıcıllıqla: `git lfs pull`, `Art/island/ready` qovluğunu sil, `python Tools/island_surfaces.py`, sonra `make_world.ps1 -Only people_import,found_import,found_skins,works_import,tool_sockets,island_ground,stone`. `works_import` MÜTLƏQDİR: birinci maşın dəsti (`/Game/Genesis/Works`, `/Game/Genesis/Belts`) bu budaqdan silinib.
- **Köhnə rəng, yeni model** (Ali, 24 dekabr, 213): dəyişmiş `.glb` yenidən gətiriləndə Unreal modeli təzələyir, şəkil və materialları köhnə saxlayır, ona görə build 2-də balta ləkəli idi. `Tools/stale.py` belələrini başlıqdakı MD5 ilə tapır, `make_world.ps1` onları idxaldan əvvəl silir və yenidən gətirir. Sonra `found_skins`, `tool_sockets`, `tree_sockets`, `genesis_catalog`.
- **Daş balta** əldədir (`GX_StoneAxe`, müqayisə `-gxoldaxe`). Yoxlama: `-gxhands` + `Tools/check_hands.py`, əl sapı köhnə baltadakı kimi tutmalıdır (350 dərəcə).
- **Maşınların və konveyerlərin ikinci dəsti** (`assets/machines-2`): işıqlar bir materialdadır (`GX_Glow`, gücü `Art/blender/glow.py` `STRENGTH`). Yoxla: ekrandakı rəqəmlər düz və güzgüsüz görünsün, işıq bloom ilə çox güclü olmasın, dönən hissələr, tüstü və elektrik xətləri yerində olsun. Üçüncü baxış (62dcb64): 14 maşının altında yağ, kül, yonqar və nəm ləkəsi (`Furnish`, `M_Stain_*`): düz yatsın, konveyerin ayağına çıxmasın, çox maşında FPS-i yoxla.
- **Binaların ikinci dəsti** (`assets/buildings-2`): `GX_LakeHouse` 451 min üçbucaqdır, Nanite olmalıdır (`DENSE` siyahısındadır). Vaqonun və göl evinin içinə 78x20 bədənlə girmək olur, modeldə ölçülüb.
- **Əşyalar** (`assets/items-1`, sonra `items-2`, 5685a99e-yə qədər: 27 əşya yenidən düzəldilib; balığın pulcuqları `wings`-də qoşulub). `GX_Quartz`-ın kristalları şəffafdır (`GX_QuartzGlass`): bir-birinin arxasında düz görünməsini və konveyerdə çox olanda qiymətini yoxla, pisdirsə əşyalar işinə yaz, qeyri-şəffaf edəcək. Fənər (`GX_Lantern`), qayıqda Nigar və Rauf (`Tools/people_import.py`, `FriendsIn`/`FriendsAt` GenesisSea.cpp).
- **Sahildə seçim** (Testerin 0.9.1 qeydləri): qayığın yanında E pəncərə açır (`bShore`, `ShoreKey`): qayıt / qal / bir az gözlə, hamısı birlikdə görünür; seçilən tam yazılır və bir də soruşulur (yalnız E və Enter, .6 s sonra). Eyvandan (lampa otağının çölü) E içəri qaytarır (`Inside`), lent qutusu otağın içindədir (`Box`).
- Səhnədən sonra 60 s, sondan sonra 90 s gündəlik söz yoxdur (`SelfQuiet`); film və "İşığı söndürmə" üstündə bildiriş çıxmır; GENESIS şüası dirəyin üstündədir; stansiya əvvəl "Cihazları dinlə" deyir; qayıqdakıların adı qəbuledicisiz yazılır; mayakın içi dam altı sayılır (göz açılır).
- **FPS-i saxlamaq (DLSS)**: `Adapt` indi DLSS açıq olanda da işləyir: kart geridə qalanda (qalın meşə, 4K) bir rejim aşağı enir (DLAA → Quality → Balanced → 4K-da Performance), yer olanda 6 saniyədən sonra qayıdır. Hədəf: 4K-da 60, oyunçu bütün pikselləri istəyibsə (DLAA) 45; `DefaultsVersion` 8 bunu yalnız hədəfi olmayan 4K güclü kartda bir dəfə qoyur. Yoxlama: `look.ps1 -Sets dlss,hold,dlaa,holdall`, log `WW DLSS:`.
- **Nasos**: vadidə palçıq və gölməçə görünən hər yerdə qurulur (`PumpWater`: `PM_Mud` və ya Z<−95); yer uyğun deyilsə, kompas özü ən yaxın suya (palçıqlı çökəklik və ya dərə) qoyulur; `Water` və `Stream` halqadan heç vaxt atılmır.
- **Sonluqlar şəkillə** (0.9.1-də qara ekranda idi): `Art/film/cut/Still_<Light|End1..End4>_<n>.jpg` (Dizayner, `assets/models-1`) və `Sound_<ad>.flac` (`Tools/film/endings.py`), sonra `make_world.ps1 -Only film_import` (addım siyahıda yoxdursa, skripti ayrıca işlət). Vaxtlar `GXShots`-dadır; şəkil sayı uyğun gəlməsə, vaxtı bərabər bölürlər. Yoxlama: `-gxshow=end1..end4` və `-gxfilm`.
- **Giriş filminin sözləri** `Tools/opening_cut.json`-dan (film 0.9.3-dədir; onsuz heç nə dəyişmir).
- **Sınayanın 0.9.1-də tapdıqları** (hamısı koddadır, oyunda yoxlanmalıdır): balta yerdə/gövdədə duran quru budağın içindən keçir, ilk zərbə budağı yerə salır (`Strike`, `HangTick(Shaken)`), divara dəyən zərbə "boşa" sayılmır;
  adanın öz damı da damdır (`Overhead`: göl evi, buz vaqonu, gəminin göyərtəsi; qar yağmır, soyuq dörddə bir); gündüz dam altında göz daha geniş açılır və bir az göy işığı girir (`-gxeye=1.6`, `-gxleak=.05` ilə tənzimlənir, şaxtaya aid deyil);
  kökün ətəyi gövdənin yuxarıdakı eninə uyğunlaşır (`AWWResourceNode::Root`); oyun filmdəki kimi günəşli açılır; sahildəki kvadratlar `coast_sand_03` şəklinin öz tikişi idi, bütün torpaq şəkilləri hamarlandı, qardan ayaq izləri götürüldü (`island_surfaces.py`, `even`, `mended`);
  içində gəzilən Nanite modellərinin toqquşması santimetr dəqiqliyindədir (`found_import.py`). `-gxera=9`: GENESIS indicə cavab verib, sonu oynamaq üçün (`-wwat=-155600,133900` ilə mayakın yanında).
- **Qalın meşənin FPS-i** (`docs/perf/wood-4k.md`, RTX 5080, Epic, günorta, kadr generasiyası olmadan): 4K DLSS Quality 55, göl evi 78, düşərgə 65–67; Full HD native 89. `UWWUserSettings::Lean`: kart hədəfin 94 %-indən geridə qalanda `Adapt` əvvəl işığı bir pillə yüngülləşdirir (`sg.GlobalIlluminationQuality` 3→2, meşədə 55→57), sonra DLSS rejimini. Bu, oyunçunun seçimi deyil: `SaveSettings()` yazmazdan əvvəl öz dəyərini qaytarır, ini-də 3 qalmalıdır. Jurnal: `WW DLSS: the light a step coarser`.
- **Yer örtükləri** (`Art/blender/cover.py`): qaragilənin tünd günbəzi və süpürgəkolunun lövhəsi götürüldü, ikisi də yerdən çıxan yarpaq və zoğdur; on GLB yenidən düzəldilib.
- **Launcher**: heç nə quraşdırılmayıbsa "yeni versiya çıxıb" yox, "quraşdır" yazır (`T_FIRST`, launcher.c).
- Sonluqların şəkilləri: 26-dan 25-i oyundadır. `Still_End1_4` (fincan əlin yanında havada idi) götürülüb, ona görə `GXShots`-da End1-in dörd vaxtı var; düzgün şəkil gələndə 20-ci saniyə geri qoyulur.
- Qalan: sahil (qrafika planı, 6), böyük zavodun içində FPS ölçülməyib.
- **Ali 0.9.1-i oynayanda dedikləri (24 dekabr 01:58–02:15 UTC)**. Kod yazılıb; kompilyasiya və sınaq yuxarıdakı nəticələrdən sonradır, yenidən keçirilməlidir:
  - *Əli hər sözü öz vaxtında deyir* (`GenesisSelf.cpp`): 447 cümlənin hamısı qalır. Hadisə baş verən an deyilir, ya da növbəti dəfəyə qalır; növbə yoxdur (yalnız `GXRest`-də `Wait`-i olanlar qısa gözləyir). `GXRest`: hər növdən sonra nə qədər sakitlik. `SelfFits`: cümlənin öz şərti (gecə, fənər, canavar sayı). Götürdüyünün adı elə götürəndə, gördüyünün adı ekranda 0,9 s aydın görünəndə. 25 s düymə basılmayıbsa susur. Hər hadisənin vaxtı: `design/ilkin/ne-vaxt.md`.
  - *SƏS səhifəsi*: ümumi, oyun səsləri (`WWFx`), arxa plan (`WWNature`), musiqi, danışıq (`WWTalk`), Əlinin səsi (`WWSound.h`). Dövrə ilə çalan səs heç vaxt tam 0 olmur (.001/.002), yoxsa dayanır və qayıtmır.
  - *Üç siyahı* (`CraftAt`, `CraftList`): Tab yalnız əl ilə düzələnlər, iş masası və soba öz siyahısı; kataloqda `Requires` müəyyən edir, külüng indi iş masasındadır (`genesis_catalog` işlət). `WhyNot`: kilidli reseptin altında nəyin çatmadığı sözlə.
  - *Xəritədə hazır heç nə yoxdur*: köhnə düşərgə indi iki qutudur (`LayOldCamp`: kaset qutusu; əlcək və zərf). Yataqlar, tonqallar, qazanlar, odun yığınları, bir soba, şaxtadakı iş masası, yerdəki taxta və bişmiş ət götürülüb. Bişmiş xəritədəki iki odun yığınını `Ruins()` silir. `Ruins`-də sayı 0 olan sətirlər qalmalıdır: yaddaş onları nömrə ilə tanıyır. Bax: düşərgədə zərf və qutu E ilə açılır, fincan oradadır.
  - *Yeni oyun köhnəni silmir*: 0.9.2-də köhnə oyun `Genesis_FirVale_previous` adı ilə qalırdı, 0.9.3-də bunun yerinə 16 slot var (aşağıda).
  - *16 yaddaş yeri* (`GenesisSlots.cpp`, 0.9.3): 1-ci slot köhnə fayldır (`Genesis_FirVale`), qalanları `_02`…`_16` (`SlotFile`). `_previous` ilk açılışda 2-ci slotdan başlayaraq ilk boş yerə köçür (`HouseOld`). Köhnə versiyanın (0.9.1, 0.9.2) aça bilmədiyi üçün `_damaged` adı ilə kənara qoyduğu yaddaş da, oxunursa, eyni cür slota qayıdır; boş yer yoxdursa, yerində qalır. Daha yeni versiyanın yaddaşı olan slot açılmır, kartda "Oyunun yeni versiyası lazımdır" yazılır; üstünə yazmaq istəyəndə təsdiqdən sonra fayl `_newer` adı ilə kənara qoyulur, silinmir. Oyun `SlotNo`-ya yazılır (F5, avtomatik, çıxış), URL-də `?gxslot=N`. Fasilə menyusunda "Yadda saxla" seçilən slota surət yazır, oyun öz slotunda davam edir. Yeni oyun ilk boş slotu tutur, hamısı doludursa hansının silinəcəyini soruşur (Title 4). Hər slotun öz `_BeforeDeparture`-u var, kartdakı zolaq onu açır. Unreal-da yığılmayıb; bax: `-gxtitle=3`, `-gxtitle=4`, `-gxcamptest`-də "GENESIS DISK".
  - *Gil yatağı* (`SoftBank`): külünglə qazılır (6 zərbə, hərəsi 2 gil), əvvəl yalnız görüntü idi. `LieOf` yastı parçaları yamacın meylinə qoyur; duz, qum, kükürd və neft də belədir.
  - Yağışda gündüz göyün işığı 1.25 deyil 1.75 (`AWWGameState::Shine`).
- **Üzəndə yaxın su** (Tester, Şüşə göl): göz suyun 11–14 sm üstündə idi, 10 sm-dən yaxın olan isə çəkilmir (near clip), ona görə çənənin altındakı səth kəsilirdi. İndi göz 20 sm yuxarıdadır (`Swim`, `Level − 132`) və üzəndə `AWWCharacter::CalcCamera` yaxın həddi 2 sm edir. Müqayisə: `-gxnear=10` əvvəlki kimidir; editorda jurnalda `WW swim: eyes … cm over the water`. PC-də baxılıb: su ekranın aşağı kənarına qədər görünür.
- **Dəniz köpüyü** (`island_water.py`): uzaqdan boya kimi ağ və kəskin kənarlı idi; indi 20 m-dən o yana krujevanın orta sıxlığı çəkilir (`blur`). Dəyişəndən sonra `make_world.ps1 -Only island_water`.
- Göl evi və vaqon hələ tünd idi: `-gxeye` 2.1, `-gxleak` .08 oldu. Yanan mayak lampasının içi qara idi, indi közərir (`Mantle`, GenesisSea.cpp).
- Ölüm ekranı çantanın/son yerin hündürlük fərqini də yazır (10 m-dən çox olanda). Əli tikiləcək şeyi binaların 90 m-liyində düşünür, üzəndə hədəf cümlələri gözləyir (`SelfTick`, `bLater`).

## 0.9.1: Əli öz-özünə danışır (saytda, 23 dekabr 23:07 UTC, db3602b7, main-də)
Yoxlanıb: Sınayan paketi 20 dəqiqə oynadı (8 açılış, çökmə yox), `-gxclimb` 13/13, 0.9.0 qeydləri itkisiz açılır, saytdakı 51 fayl siyahı ilə eynidir. Yoxlanmayıb: sonun əl ilə oynanışı, launcher ilə təmiz quraşdırma, FPS. Geri qayıtmaq üçün 0.9.0-ın siyahısı, səhifəsi və Setup-ı serverdədir.
Ali 23 dekabrda (16:43 və 16:52 UTC) istədi: oynanan personaj **Əli**dir (İlkin yalnız radiodakı mühəndisdir), bütün oyun boyu öz-özünə danışır: götürdüyünün və düzəltdiyinin adını çəkir, növbəti işi deyir, ağrıyanda qışqırır və söyür, səhv edəndə özünü danlayır.
- Cümlələr `design/ilkin/sesler.json` (layihə qovluğu, Ssenarist yazır) -> `python3 Tools/self_lines.py <fayl>` -> `Tools/ali.json` və `GenesisSelf.inl`. Hadisələrin siyahısı `design/ilkin/hadiseler.md`.
- Kod `GenesisSelf.cpp`: oyun yalnız `Self("full")` deyir, nə deyiləcəyini bu fayl seçir. Ağrı hər şeyi kəsir, 6 saniyədə ikinci zərbə yalnız qışqırıqdır (`hurt.cry`), eyni səhv iki dəqiqədə təkrar olsa `wrong`, öyrədən cümlə dünyada bir dəfə deyilir, yarımçıq qalsa yenidən.
- Yazılar `Art/genesis/self/<id>_<AZ|EN|TR>.flac` -> `/Game/Genesis/Self`. Yazısı olmayan cümlə yalnız oxunur.
- **Hekayənin sonu** (`GenesisEnd.cpp`, qərarlar `design/ssenari-yeni/qerarlar.md`). Vəziyyət `S->Milestones`-dadır, bu sıra ilə: `LampMended` (4 şüşə, 1 mühərrik, 10 kabel), `TestFlash` (qaranlıqda sınaq, film Light), `RightTape`, `Genesis`, `ClearPass` (sarı lay açılır), `LampLit`, `Relay` (köhnə sınaq, əsas xətti oyunçu özü kəsir), `Tracks` (iki kanal), `Answered`, `Live`, `Friends` (qayıq), `Left`/`Stayed`, `End1`–`End4`.
  Sonu iki seçim müəyyən edir: `Path` (nüvədə) və sahildə getmək/qalmaq. Seçimdən əvvəlki yaddaş `<slotun faylı>_BeforeDeparture`, "Oyunu yüklə" ekranında öz slotunun içindəki zolaqdır. 0.9.0 yaddaşlarını `EndFix` uyğunlaşdırır. Sınaq: `-gxeratest` içində `EndTest`; şəkil: `-gxshow=board|tracks|lamp2|layer|end1..end4`.
- **Hekayə əşyaları** (`GenesisThings.cpp`): mavi fincan (düşərgə), Raufun çəkməsi (göl evi), Tofiqin nişanı və vaqon (şaxta). `Cup`, `CupLaid`, `Boot`, `Badge` sonluqlarda yada düşür. Model `GX_BlueCup`, `GX_Boot`, `GX_BadgeBoard`, `GX_Badge` gələnə qədər sadə forma durur.
- **Filtr evi** (`GenesisFilters.cpp`): vadidəki xarabalığın yanında daxma; açar sözü `filter_key` səhifəsindədir (`YellowKey`), qapı `FilterOpen`, lingi endirmək `FilterKey` = filtrlər iki qat. Modellər `GX_FilterBox`, `GX_FilterLever`.
- **Köhnə düşərgə** (`GenesisOldCamp.cpp`): yeddi yataq və doqquz pəncərəli lent qutusu (pəncərə hər eşidilən lentlə açılır, qapağa basmaq son lenti təkrar edir).
- **Sonrakı işlər** (`GenesisAfter.cpp`): FirRing-in şimalında müşahidə yeri, səhər 05-11 maral saymaq (sürünün sayı havaya görədir), ilk kötüyün yanında ting, qamış daxmalarının yanında yeni antena. Sondan sonra: `Job` (Sevda səhər zəng edir) -> `Census` -> `Capsule`; sonra nüvənin şəbəkəsi üç gecə (18:00-05:30) sönməsə `Reactor`. İki çertyoj yalnız `AfterStory` olan yaddaşda bağlıdır (`UGenesisSave::Kept`), köhnə yaddaşda qalır.
- **Kameralı dron** (`GenesisPhoto.cpp`, `Launch`/`ScoutTick`): işləyən dron meydançasının 7 metrliyində F7 dron qaldırır. Dünya dayanmır, batareya 150 s, 900 m, 150 m hündürlük, yağışda qalxmır;
  batareya evə çatacaq qədər qalanda, yağışda və ya Əli yaralananda özü qayıdır. Altındakı yer xəritəyə çəkilir, yataq və yerlər tapılır, hər şəkil xəritədə mavi yelpikdir (`S->Shots`). Yaxınlıqda meydança yoxdursa, F7 əvvəlki kimi donmuş foto rejimidir.
- **Sürünmə izi** (`LayDrag`): qamış daxmalarının arxasından gölə 145 m düz cızıq (`M_BoatDrag`, `python3 Art/blender/tracks.py Drag`), üstündə ot bitmir (`OffDrag`).
- **Küknarların quru alt budaqları** (`AWWResourceNode::Twigs`, `UGenesisSession::Dress`): üç ağacdan ikisində, 42 m-ə qədər, kölgəsiz; ilk zərbədə tökülür ki, kəsik görünsün. Qiyməti: `-gxnotwigs` (`look.ps1 -Sets dlss,notwigs`).
- **Konveyerlər** (`Tools/works_import.py`, `Art/blender/belts.py`): rezin yük getdikcə axır (custom primitive data 0), ayaq üç hündürlükdə, birinci hissədə mühərrik.
- **Gəminin körpüsü** (`GenesisBridge.cpp`, `Art/blender/bridge.py`): `GX_WreckStern`, `GX_ShipBridge`, `GX_ShipGangway` eyni transformla xəritədədir (`island_build.py`), qapı, stul və kapitanın dəftəri ona nisbətən qoyulur. Stul çəkilənə qədər qapı açılmır (`S->Seen` ShipDoor). Yoxlama `-gxeratest`: "GENESIS BRIDGE".
- **Binalar, ikinci dəst** (`island_build.py`, "what people had built here before"): `GX_LakeHouse` + `GX_LakeHousePanes` (döşəmə yerdən 60 sm yuxarı), `GX_LakeWinch`, içi boş `GX_IceCabin` + `GX_IceCabinDoor`, `GX_RigTower` (nasosun şimalında, pilləkən ona tərəf). `GX_Column` platformaların dayağıdır.
- **Əldəki alətlər**: balta `GX_StoneAxe`, çəkic `GX_HandHammer` (`Art/blender/tools.py`). Balta 0.9.2-dən əldədir: 0.9.1-də əl sapı tuta bilmirdi, çünki modelin sıfır nöqtəsi sapın ortasında idi, indi köhnə balta kimi sapın dibindədir (müqayisə üçün `-gxoldaxe`). Modeldən sonra mütləq `tool_sockets.py` (indi `make_world.ps1`-də `found_skins`-dən sonradır); çəkic yastı üzü ilə vurur (`STRIKES`).
- **Duman** (`GenesisMist.cpp`): su üstündə 14-ə qədər yerli duman, ən sıxı 06:12-də. Sınaq: `-gxmist=0..1`.
- **Səhifələr** `Tools/notes_art.py` (yeni növlər 'office', 'book'; hərflər Courier Prime, Oooh Baby, Square Peg).
- **Filmlər** (`GenesisFilm.cpp`): `Content/Movies/<Opening|Light|End1..End4>.mp4`, End1 üçün `_a`/`_b` (çirkli/təmiz hava), End4 üçün `_aa`, `_ab`, `_ba`, `_bb` (nişan, fincan); səs `/Game/Genesis/Film/Sound_<ad>`; sözlər və səslər `GenesisFilms.inl`. Şəkil yoxdursa sözlər `Still_<ad>` üzərində və ya qarada oxunur. 50 saniyədən qısa Opening köhnə (0.9.0) film sayılır; yeni film 1-2 dəqiqədir (Ali, 23 dekabr 20:02), sözlərin vaxtı `Tools/opening_cut.json`-dandır (Dizaynerin `design/kino/opening-vaxt.json` faylı; dəyişəndə üstünə köçür və `python3 Tools/talk_lines.py` işlət).
- **Sərbəst GENESIS** (`UGenesisSave::Rein`): hava 25-dən aşağı düşəndə dəqiqədə bir filtrsiz maşın dayandırır (`Held`), ən çoxu yarısını, şəbəkəni söndürmədən; 35-də və ya filtr qoyulanda qaytarır. Yalnız bu versiyada seçim edənlərdə (`Reins`).
- Tənzimləmələr: "Əli danışır" (0 yox, 1 yalnız lazım olan, 2 adi, 3 çox), "Əlinin səsi", "Söyüş". Sınaq: `-gxselftest`.
- **Cümlənin vaxtı** (`GenesisSelf.cpp`): Əli hadisədən əvvəl və onun səsinin üstünə danışmır. `GXLead` cümlədən əvvəlki saniyələrdir, `GXAfter` iş bitəndə deyilənlərdir (yemək, qızartma), ildırımın sözü `Rolls`-dakı gurultudan sonradır (`SelfThunder`), ağacınkı gövdə yerə dəyəndən sonradır (`SelfLanded`). Ağrı və hücum gözləmir.

## 0.9.0: bütün plan bir versiyada (`feature/0.9.0`)
**Yayımlanıb: 2026-12-23 19:18 UTC**, Windows, 7425f84-dən yığılıb (51 fayl, 7.15 GB); `main` buradadır. Linux hələ 0.4.0. Növbəti: 0.9.1 = yeni hekayə (`feature/0.9.1`), 0.10.0 = iki nəfər (`feature/coop`).
Ali 23 dekabrda (11:21 UTC) dedi: yol xəritəsinin hamısı (0.15.0-a qədər) 0.9.0-ın içində olsun, Tester A-dan Z-yə oynasın, kod xətası Kodlayana, görünüş Dizaynerə getsin,
növbəti versiya yalnız Testerin tapdıqlarının düzəlişi olsun. `feature/0.10.0`–`0.12.0` budaqları buraya birləşdirilib, onlarda artıq iş görülmür. Aşağıdakı bölmələr 0.9.0-ın hissələridir.

### Alinin 23 dekabr qeydləri (14:20-14:38), hamısı 0.9.0-da
- **Su.** `AWWCharacter::Swim/Ashore/Haul/Shore` (WWCharacter.cpp): sahilə, daşa, kənara söykənən qollarla çıxır; tutmağa yer yoxdursa, 6 saniyədən sonra ən yaxın sahilə qoyulur. Sahildən 60 m uzaqda axın ən yaxın sahilə çəkir, düymələr işləyir, 25 m qalanda buraxır. Sınaq: `check.ps1 -Only swim` (`-gxswimtest`).
- **İşıq.** Günəş 0.02 dərəcə addımla dönür (`ww.SunStep`), ay ayrıca işıqdır (WWGameState.cpp). **Hava** 7 dəqiqədən bir dəyişir, yavaş keçir; hər yağışın gücü başqadır (`Force`), yağış bütün adaya yağır, soyuq yerə doğru 100 m-dən çox məsafədə qara çevrilir (`WeatherTick`, GenesisPose.cpp).
- **Yağış.** `Tools/rain_fx.py`: M_Rain (7 dərinlik), M_WetSkin/M_WetRuns (yaş qaya, axan su), M_Bolt, M_PrintDeep/M_PrintShade (qumda, qarda, palçıqda ayaq izi). MPC_Weather: `Wet` yavaş quruyur, `Rain` indiki güc. Səslər: /Game/Audio/rain_light, rain, rain_heavy, rain_roof (dördü də varsa).
- **Göl.** `Tools/island_water.py`: şəffaf su, dibdə işıq naxışı, damcı halqaları.
- **Yamac.** `AWWIsland::Tilt/Hangs`: enli altlığı olan hər şey yamaca görə yatır və kənarına qədər torpağa girir, ya da qoyulmur.
- **Balaca ağaclar** yol kəsmir, əyilib düzəlir (`Bend`, GenesisWild.cpp). **66 ağac** (`Art/blender/species.py`) `Kinds()` siyahısında yerinə görədir; gövdəsi olanlar yol kəsir və kəsilir (`Woods`).
- **E basılı**: nişanın üstündən keçdiyi hər şey növbə ilə yığılır (`Gather`, `Swept`). Bəzi şeylər gövdədən asılır (`HangUp`, GX_HangFiber/Branch/Leaf/Berry; model yoxdursa yerdə qalır).
- **Boş dayananda və xırda effektlər**: `GenesisRest.cpp`. `RestTick`: 6 saniyədən sonra aləti gözdən keçirir (`Toy`, GenesisPose.cpp), 28-dən sonra əsnəyir və zümzümə edir, 50-dən sonra yerə çömbəlir; canavar və ya qaban yaxındadırsa qalxır. `Shed`: çətirdən tökülən iynə, yarpaq, qar, külüngdən qığılcım, ocaqdan köz (72 hissə, 35 m, ən aşağı effekt keyfiyyətində yoxdur). Səslər `Tools/fx_audio.py`; `yawn_*` və `hum_*` Ali dinləyəndən sonra (`fx_audio.py voice`), o vaxta qədər əsnəmə səssiz ötürülür. Yoxlamaq üçün `-gxafk=10` (səbri on dəfə qısa), log: `GENESIS REST`.
- **Əllər**: `Fidget` (yeddi hərəkət), `Blow1` (dörd zərbə), `Loll` (sallanma). Şəkil üçün `-gxhabit=0..6`, `-gxhold=0.45 -gxblow=0..3`.
- **Kompas və Alt halqası**: `GenesisSeek.cpp`, dizayn `design/axtaris-paneli/spec.md`. Seçim yaddaşda `Seek`. Şəkil üçün `-gxcompass`, `-gxseek`.
- **Səhra**: 11.8 m-ə qədər təpələr (`island_make.py`), qum, dənələr, yağışda palçıq (`island_ground.py`).
- **Ağac kəsmək (14:59).** 0.8.0-da yalnız vadinin küknarlarının qabığı kəsilə bilirdi (`_Cut` materialı), şam, ladin və qalan ağaclar zərbənin sayına görə yıxılırdı. İndi hər kəsiyin öz
  dərinliyi var, qabığın əkizi olmasa da (`Carve`, `Held`, `WWResourceNode.cpp`): başqa yerə vurmaq dərin kəsiyə heç nə əlavə etmir, yalnız eyni hündürlükdə iki dərin kəsik birləşir. Bir ağacda
  səkkiz yer (`GCuts`, `Tools/notch_fx.py` bütün tapılmış ağacların qabığına əkiz düzəldir). `check body` palıd, ladin və küknara əvvəl səkkiz yerdən, sonra bir yerdən vurur.
- **Vadinin yeri.** `Kinds()`-də `Vale` işarəli sıralar vadinin kvadratının içində əkilir: mox xalçası (`GX_FirCarpet1-3`), yamaqlar, cavan küknar, kol; hansı tərəfin nə istədiyini
  `SideOf` deyir (`ValeTrees`). Palçıq, çınqıl, yataq, əşya və düşərgə açıq qalır (`Taken`). `-gxoldvale` ağacları da, xalçanı da söndürür (FPS müqayisəsi üçün).
- **Axşam işığı.** Alçaq günəşin öz narıncı rəngi götürülüb (havanın qızartısı qalır), kölgəyə səmanın işığı əlavə olunub (`SkyFill`, `WWGameState.cpp`).

Tester üçün: `-gxskip -gxera=N` boş yaddaşda oyunu N-ci dövrdə başladır (`Grown`, `GenesisEra.cpp`), paketdə də işləyir; yerlər `/mnt/project-files/test/0.9.0-qisa-yollar.md`.

### Şəkil keyfiyyəti (əsas plan qrafikadır, Ali 23 dekabr 14:08 UTC)
- Güclü kart (`StrongCard`, adına görə: RTX 5070/5080/5090, 4070/4080/4090, 3080/3090, RX 9070/7800/7900/6900) ilk açılışda Epic keyfiyyətlə başlayır və Full HD ekranda ekrandan çox piksel çəkir
  (`Fine` 150 %, 1440p-də 125 %, 4K-da 100 %; menyuda "Əlavə kəskinlik"). 90 FPS-dən düşəndə yalnız bu əlavə pikselləri geri verir, 100 %-dən aşağı düşmür (`Adapt`).
- Əvvəl hər kart High ilə, DLSS olan RTX kartda isə 66.7 % miqyasla (Full HD-də 1280x720) başlayırdı. `DefaultsVersion` 7 bunu bir dəfə qaldırır, əgər oyunçu ayarı əl ilə dəyişməyibsə.
- Jurnalda `WW picture: preset N, drawn at M %, holds K fps`. Ölçü və şəkil üçün `-wwpreset=3 -wwscale=100` (özü dəyişmir); `-wwscale` 200-ə qədər gedir. Qapı: 1920x1080, Epic, 100 %: adi yerdə 90, heç yerdə 60-dan aşağı deyil.

- **Ölçmək və müqayisə etmək:** `Tools/look.ps1 -Name ad -Places wood,camp -Sets old,high,epic,epic150` hər yeri hər ayarla gizli açır, Full HD-də FPS, GPU ms və şəkil verir (`Saved/look/ad.csv`).
  Tək-tək sınaqlar `-Sets epic,px1,fog,shadow,gi,far,aniso,soft`; yerlər `qrafika-noqteleri.md` siyahısıdır.

### Duz, kükürd, qum, yamacda ev, od yanı
- Kükürd, duz və qum yataqları (adada onsuz da var idi, indi əşyaları var): `SaltRack` (et/balıq + duz, 60 s, 2 `DriedMeat`; yeyəndə 15 dəq aclıq iki dəfə yavaş, `Fed`), `Glass`, `Greenhouse` (su borusu ilə: giləmeyvə, lif, yarpaq), `BatteryS` (3 batareya, `UGenesisSave::Packs`).
- Yeni oyunda tikinti qiyməti və maşınların gücü x0.5 / x1 / x2 (`CostX`, `PowerX`; `UGenesisSession::Price` kataloqun surətini çıxarıb qiymətləri dəyişir).
- `Tools/genesis_catalog.py` və `Tools/found_import.py` işlədilməlidir.
- Yamacda ev: bünövrə 2,5 m-ə qədər enişdə durur, altında `Footing` daş divarı yerə qədər düşür (`GenesisBelt.cpp`; model `house.py -- Footing`). Şəkil: `-gxshow=footing`.
- Üşüyən və ya islanmış oyunçu əli boş halda odun qarşısında durursa, əllərini oda uzadır və iki dəfə tez isinir (`Warming`, `-gxshow=hearth`). 3 m-dən çox düşəndə dizlər bükülür (`Stumble`).
- Sudan çıxanda paltar tünd və parlaq olur (`Wet` parametri): personaj materialları `character_import.py -wwslots` ilə yenidən yaradılmalıdır.

### Yol: kanat və yük maşını
- Kanat yolu: `CableTower` iki dirək, `Ropeway` xətt (600 m-ə qədər, 200 əşya). Hesab `UGenesisSave::Fly` (dronla bir), kanat `GenesisRoad.cpp` (`RopeAt`, `RopeRoom`, `ClearAisle`).
- Yük maşını: `Truck` (əl işi) dayanacağın (`TruckStop`) yanında E ilə qoyulur, E ilə minilir, W baxılan yerə aparır, X çantaya yığır. Bir dayanacaqdan o birinə sürüb qayıtsan, yolu öyrənir (`LearnWay`), düşəndə özü işləyir (`UGenesisSave::Haul`). Dayanacaqda 5: doldur / boşalt.
- Dev: `-gxshow=truck|cab|rope`; sınaq `-gxeratest` içində `GENESIS ROAD`. Təkər izləri `M_TruckTrackMud/Snow` (`found_import.py`; iz eninə düşsə, `Along` parametri 1).
- Blender-də +Y Unreal-da −Y-dir: modellərin qeydlərindəki tərəflər Blender üzrədir.

### Canlı ada, şaxta, balıq səbəti
- Yıxılan ağac altındakı cavan ağacları əzir (`Crush`, `Topple`; sınaq `-gxkit -gxbodytest=1 -gxprune=1`). Əzilənlər `Pruned` siyahısındadır, bitmir.
- **Şaxta** (`GenesisMine.cpp`): bağlı şaxtanı külüng, 8 taxta və 4 ip açır, aşağıda fənər lazımdır. 19 parça girişdən 22 m aşağıda durur (dağ üstünü örtür), E ilə enilir və qalxılır.
  Nasos (`Pump`, 2 mühərrik, 6 kabel, 4 lövhə) və girişin 20 m-dən yaxınında dirəkdə 15 kW boş güc olanda su çəkilir (`MineDry`): bəndin qapısı açılır (`MineDoorTo`), lampalar yanır, lift işləyir (`MineRide`),
  üçüncü otaqda ən yaxşı filiz və filtr açarı (`FilterKey`, qeyd `filter_key`: filtr iki dəfə çox işləyir), girişin ətrafı isə titan yatağı olur (`ShaftBed`, x2). Modellər: `MineGate`, `MineGateDoor`, `FilterKey` (Dizayner).
  Orada titan, kvars, Tofiqin son yükü (`Tofig`). Yerin altında tikmək olmur, saxlanan yer həmişə girişdir (`Above`). Plan `Cells`: dəyişəndən sonra `python3 Tools/mine_check.py`. Sınaq: `-gxeratest`, `GENESIS MINE` sətirləri.
- Qarda dovşan ağdır (`hare`, `animals_import.py`).
- **Canlı ada** (`GenesisLife.cpp`): otdan qalxan quşlar, sahildə qağayılar, göldə ördəklər, dayazda balıqlar, gecə qurbağalar, quru torpaqda günəşə uzanan kərtənkələ (`GX_Lizard`, qaçanda `GX_LizardRun` və onun güzgüsü) və sisəylər. Modellər `GX_Grouse/Gull/Duck/DuckSwim/Fish`: qanad `wings()` materialında çırpılır (`found_import.py`), model yoxdursa quş da yoxdur. `-gxlife`: hər on addımdan bir quş qalxır.
  Bədən: ac mədə səslənir, tüstüdə öskürək; pəncərəsiz və qapısı bağlı evdə od yananda tüstü yığılır (`Fumes`). Külək (`WindWay`) insanın iyini marala aparır, pusula küləyi göstərir. Balalar anasının yanındadır (`Fawn.glb`, öz hərəkətləri ilə), maral səhər suya enir.
- **Balıq səbəti** (`FishTrap`): 22–115 sm suda durur, 200 saniyədə bir balıq, tonqalda qızarır.
- Yeni səslər `Art/audio/real` (cough, belly, duck, frog, bird_burst): `Tools/real_import.py`.
- Maşının iki yuvası var: kabel maşından maşına çəkilir, dirək yalnız uzaq üçün lazımdır (`Sockets`).

### Ölüm, çanta, saxlama, ilk saatın düzəlişləri

- `GenesisDeath.cpp`: can bitəndə `Die` hər şeyi öldüyün yerdə bir çantaya qoyur (`Drops`, `Kind=="Bag"`, pusulada «Çantan»), ekranda iki düymə olur: «Yenidən doğul» və «Menyuya qayıt». Dünya geri qaytarılmır.
- Doğulma yeri `S->SavedAt`: F5, yatmaq, 15 dəqiqədən bir avtomatik saxlama, ya da yüklənən oyunun başladığı yer. 45 saniyədən bir səssiz yazılma yalnız qəza üçündür, bu yeri dəyişmir.
- Yoxlama: `-gxeratest` içində `GENESIS DEATH` sətirləri.
- Yeni oyunda üç yol (`S->Mode`): normal, sakit (aclıq, soyuq, hücum yoxdur), çətin (1,5 dəfə). Köhnə yaddaşlar normaldır. Sınaq: `-gxmode=0..2`.
- Ada: `Tools/island_make.py` göllərə buxta və yumşaq sahil verir, dərələr artıq kanal kimi düz deyil. Bundan sonra `island_ground.py`, `island_water.py`, `island_build.py` yenidən işləməlidir.
- Yer örtüyü: `GX_MeadowPatch/HeathPatch/SedgePatch/WoodPatch` (`Tools/found_import.py`, material `M_GroundCover`), əkilmə `WWIsland.cpp`-də `Covers`. Zəif kompüterdə yarısı, ən aşağı keyfiyyətdə heç biri əkilmir.
- Yeni ağac və qar: `GX_Spruce*`, `GX_SnowSpruce*`, `GX_SnowDrift*`, yerdəki budaqlar `GX_WoodWild1..4`. İdxaldan sonra `tree_sockets.py` və `notch_fx.py` yenidən işləməlidir (balta gövdəni oradan tanıyır).
- Bütün `GX_` ağaclarının kəsiyi: `notch_fx.py` onların `_Cut` əkizini `M_Default_Notch` üstündə qurur. glTF-in Substrate materialının maskalı surətini UE 5.8 və 5.9 bütöv sayır (UE-423070), kəsik görünmür və yıxılandan sonra bütün gövdə dik qalır. Sınaq: `-gxkit -gxtreetest` (`check.ps1 -Only trees`), hər növ üçün `Saved/Screenshots/tree-<növ>-cut` və `-stump`; bir növ: `-gxtreeonly=Magnolia`.
- Testerin ilk saatından düzəlişlər: kök yerə görə əyilir (`AWWResourceNode::Root`, modellər `Art/blender/roots.py` → `Tools/roots_import.py`), damın arxası bağlıdır (`RoofBack`, `Trim`), xəritə və kağız gündüz günəş kölgəsi tutmur (`ByDay`), pusula zolağı həmişə yuxarıdadır, tikinti menyusu modelin öz şəklini göstərir (`Pictured`), siçan oxu pəncərənin kənarına getmir (`GenesisPlay.cpp`, `SetMouseLocation`).
- Bütün sınaqlar bir əmrlə: `powershell -ExecutionPolicy Bypass -File Tools\check.ps1` (yığır, `gxtest`, `gxeratest`, `gxcamptest`, `gxbodytest`; `-Shows ad,ad` şəkil çəkir).
- Bir yerdə nə durduğunu bilmək: `-wwat=x,y,yaw,pitch -gxwhat=20`, logda `GENESIS what` sətirləri. Dərənin köpüyü dəyişəndə yalnız `vale_stream.py -wwlook`.
- **Qayaların ayağı (230):** skan edilmiş qayanın alt kənarı düz deyil, ucları havada qalırdı. `Tools/rock_feet.py` hər modelin alt kənarını `RockFeet.inl`-ə yazır, `Stands` (WWIsland.cpp) qayanı bütün kənarı yerə girənə qədər endirir. GX_*Cliff, GX_Rubble, GX_ShoreRock yenidən hazırlansa, skripti yenidən işlət. `-gxgroundtest` qalan kənarı "one side" kimi sayır.
- **Qaya ayağında uzun boz zolaqlar (230 d):** yerin rəngi qayaya düz yuxarıdan salınır və dik üzdə 1/N.z dəfə dartılır (`GX_RockCliff`-in alt hissəsinin yarıya yaxınında 3 dəfədən çox). `Tools/stone.py` dik üzdə bu qatı 130 sm-dən ən çoxu 20 sm-ə endirir. Dəyişiklik `stone.py -wwstonelook` ilə `M_Stone`-a keçir; oyunda hələ yoxlanmayıb.
- Bütöv qayalar `GX_SeaRock*`, `GX_MountainRock*`, `GX_SeaStack` (`Whole`, `WWIsland.cpp`): skan qayanın açıq arxası görünən yerdə bunlar durur. Çay sahilləri `GX_StreamBank*`, `GX_GravelSpit`, `GX_WetStones*` `island_build.py`-də.
- **İri daşların aşağı kənarı (230 b, c):** `SM_Rock_*`, `boulder_01`, `namaqualand_boulder_*` altdan yumrudur; qutusu yamacda dururdu, aşağı kənarı isə havada qalırdı. `RockFeet.inl` indi onların da kənarını saxlayır (`Tools/rock_feet.py`, mənbə `Tools/fetch_polyhaven.py`). Daş kənarı yerdən ən çoxu 12 sm qalana qədər enir. Oyunda hələ yoxlanmayıb.

## Layihə
- Birinci şəxsdən, döyüşsüz, co-op fabrik oyunu. Unreal Engine 5.9, C++.
- Əvvəlcə `README.md`. Hazırkı rejim **Genesis**: ibtidai sağ qalma → fabrik → planetin bərpası.
- Tam plan: `docs/WILDWORKS_PLAN.md`. Hekayə: `STORY.md`. Yaddaş qeydləri: `docs/memory/`.
- Sayt: playmint.tr/game (canlı versiya: Windows 0.8.0, Linux 0.4.0, 2026-12-23). **İstifadəçi açıq deməyincə release etmə.**
- Əvvəlki kompüter: CachyOS, i5-12450H, RTX 3050 6 GB, 1080p@144.

## Yeni kompüterdə qurulum
1. `git lfs install`, sonra repo-nu klonla (aktivlər LFS-dədir, ~2 GB).
2. UE 5.9 lazımdır. Yığma (Linux):
   `<UE>/Engine/Build/BatchFiles/Linux/Build.sh WildworksEditor Linux Development -project="$PWD/Wildworks.uproject"`
   Windows-da `Build.bat WildworksEditor Win64 Development ...`.
3. Repoda **olmayanlar**: `Binaries/ Intermediate/ Saved/ DerivedDataCache/` (yenidən yaranır),
   `Art/polyhaven/` və `Art/export/` (`Tools/fetch_polyhaven.py` ilə yenidən yüklənir; yalnız
   aktivləri yenidən import etmək lazım olsa gərəkdir — `Content/` artıq hazırdır).
   Yaddaş (save) faylları və `Saved/MapBackup-2026-12-20/` köhnə kompüterdə qalıb.
4. Oyunu aç: `Tools/wild` (Linux; `/Game/Maps/Desert` açır). Yol sabitləri köhnə kompüterə
   görədir (`~/UnrealEngine/UE_5.9`), lazım olsa düzəlt.

5. AI alətləri (skill-lər, MCP serverləri, Playwright): `node Tools/ai/setup.mjs`, izahı `docs/AI_TOOLS.md`.

## Dövrlər və avtomatlaşdırma (2026-12-22)
- **Məqsəd**: 9 dövr, Mezolitdən süni intellektə. Cədvəl `GenesisEra.cpp` → `Eras()`. Dövrün məqsədləri bitəndə növbəti dövr və onun
  tikililəri, reseptləri açılır. Kataloq (əşya, bina, resept, dövr): `Tools/genesis_catalog.py`, dəyişəndən sonra yenidən işə sal.
- **Elektrik**: `GenesisWorld.cpp` → `Wires`, `Grid`. Dirək, qüllə, yuva, açar, batareya, qoruyucu; şəbəkə artıq yüklənəndə atır.
- **Konveyer, boru, naqil, platforma**: `GenesisBelt.cpp`. Hündürlük fərqi böyükdürsə konveyer özü qaldırıcı qurur. Platforma 8 × 8 m,
  siçan təkəri hündürlüyü, R rampanın istiqamətini dəyişir. 5 düyməsi maşının reseptini dəyişir.
- **Yataqlar**: `GenesisCamp.cpp` → `FindBeds`. FirVale 200 × 200 m oynanır; mis yaxınlıqda, geniş dəmir, mis, kömür və daş kənarda.
  Yerlər bir dəfə tapılıb yaddaşda saxlanır; `.umap` dəyişmir.
- **Modellər**: `Art/blender/factory.py` (`kit.py` ortaq hissələr) → `Tools/factory_import.py` → `Tools/genesis_catalog.py`.
  Tez baxış: `WW_QUICK=1 WW_OUT=/tmp/x python3 Art/blender/factory.py -- Miner Press`.
- **Sınaq**: `-gxtest`, `-gxcamptest` ("GENESIS ERA" sətirləri də buradadır), `-gxplaytest`.
- **Setup**: qovluq seçilir, boş yer yoxlanır, oyun açıqdırsa silmir. Windows olmadan sınaq: mingw ilə yığ, Wine-da aç,
  `WW_UPDATE_URL` ilə yerli serverə yönəlt. 2026-12-22: Windows-da sınandı, saytdadır.

## 0.4.1: Fir Vale meşəsi və kəsim (2026-12-22, Windows PC-də yığılıb, release olunub)
- **Xəritəni yenidən qurmaq**: `git checkout -- Content/Maps/FirVale.umap`, `Tools/plains_ground.py`, sonra `Tools/vale_forest.py`. İkisi də
  `UnrealEditor-Cmd ... -RenderOffscreen -AllowCommandletRendering` istəyir (`-nullrhi` yox). Logda "0 pieces left undone" olmalıdır.
- **Şəkilə baxmaq üçün** `plains_ground.py -wwground=cc0 -wwgroundonly`: Electric Dreams/Megascans və personaj "no AI"-dir, onlar açılmır,
  yalnız skriptlə ölçülür. Commit-ə həmişə ED variantı gedir.
- **Torpağın rəngi** `plains_ground.py` → `WANT`: hər səth öz orta rənginə gətirilir. Səthləri redaktorda yox, oyunda yoxla: redaktor izləməsi köhnədir.
- **Yataqlar** `vale_forest.py` → `FOUND`: oyunun özünün tapdığı yerlərdə ağac əkilmir (25/68/56/56/56 qalmalıdır).
- **Kərtik** `WWResourceNode.cpp` → `MeasureCut`, `Face`: gövdənin həqiqi konturu şüalarla ölçülür, üzlər o kontura görə qurulur.
- **FPS** (RTX 5080, redaktor yığması, `-gxkit -wwshot=45`, tək oyun): 1440p 92, 4K 52 (0.4.0: 102 / 58). Yük dumanda və yaxın ağaclardadır, uzaq halqada yox.
- **Yeni bayraqlar**: `-wwshotname=<ad>`, `-wwexec="<konsol əmri>"`; `-wwlang=0|1|2` (EN/AZ/TR).

## 0.4.2: balans, səs, statistika, radio (Windows üçün saytdadır, main = `a8ec337`)
- **Balans** `GenesisWorld.h`: külək 0,7-1 arası dəyişir (`Wind`), 12 m-dən yaxın turbinlər bir-birinə mane olur (`Calm`), `FGrid::Firm` küləksiz gücdür;
  nüvə 200 kW küləksiz güc istəyir. Konveyerlərin arası 110 sm: I 120, II 240, III 480 əşya/dəq (`Speed`). Borunun axını hündürlük və uzunluqla azalır.
  Maşının üç nişanı var (`Mark`, `MarkCost`); köhnə `Upgrade` yaddaşdan `Mark`-a keçir. Sandıq 400.
- **Çanta** `GenesisStory.cpp` → `PackRoom`: 200 + 50 × dövr + 25 × əlavə məqsəd. Artığı ilə qaçmaq olmur.
- **Hekayə** (0.9.1-dən): `dialoq.json` → `Tools/talk_lines.py` (`GenesisTalk.inl`, `GenesisFilms.inl`, `GenesisTales.inl`); səslər `Tools/talk_voices.py` → `Tools/audio_import.py`.
- **Zavod pəncərəsi** (P) və maşın səsləri, tüstü: `GenesisFactory.cpp`. Səslər `Tools/machine_audio.py`.
- **Sonluqdan sonra** üç sifariş xətti (`Order`): hər sifariş maşınları 5 % sürətləndirir, 50 %-ə qədər.
- **PC-də yoxlanıb (2026-12-22)**: bütün testlər hər iki bədənlə keçir; 48 səs idxal olunub. FPS (RTX 5080, tam keyfiyyət, redaktor yığması, tək oyun):
  adi səhnə 1440p 89, 1600x900 142; `-gxbig=300` 85 və 135, maşınların qarşısında 76 və 125; `-wwlight` 1440p 220, zavodla 197.
  Üç oyunu birdən işlətmək `-gxplaytest`-i yalançı zəif göstərir. `-wwlight` ayarı faylda saxlayır: sonra `GameUserSettings.ini`-ni bərpa et.
- **2026-12-22-də Windows üçün dərc olunub** (paket `..\Build\Wildworks-Windows`, 49 fayl, 2612 MB; 1440p-də 109 FPS). Kənardan yoxlanıb: manifest = lokal,
  başladıcı ilə təmiz quraşdırma və 0.4.1-dən yeniləmə (49 faylın hash-i düzdür), hər iki nüsxə açılır. Linux 0.4.0-dır, Setup və index.html dəyişməyib.
  Geri qayıtmaq: serverdə `/root/wildworks-backup-0.4.1-2026-12-22/windows-manifest-0.4.1.txt` → `builds/windows/manifest.txt`. PC-də 0.4.1: `..\Build\Wildworks-Windows-0.4.1-2026-12-22`.
- **Bilinən nöqsan (0.5.0-da düzəlib)**: landşaft otu yerin dörddə üçündə torpaqdan metrlərlə yuxarıda və ya altında idi (aşağıya bax).
- **Sınaq üçün**: `-gxtale=N` (radio mesajı), `-gxended` (sonluqdan sonra), `-gxkit -gxtale=8 -gxtalesheet` (bütün radio yazıları bir şəkildə), `LogTemp VeryVerbose` → `GENESIS hum:` (indi eşidilən səslər).
- **Yeni bayraqlar**: `-gxbig=300` (böyük zavod, FPS üçün), `-gxledger` (zavod pəncərəsi açıq), `-wwlight` (yüngül rejim).

## 0.5.0: geniş vadi, ov, kəşf, dron (feature/0.5.0, PC-də yığılıb və yoxlanıb, paketlənməyib)
- **Xəritə** `ValeHalf` 26000: 520 m-lik kvadrat (əvvəl 200 m, `ValeNear`). Köhnə yataqlar öz yerindədir. Uzaq küknarlar foliage-dır: oyunçuya 35 m-dən yaxın
  olanı oyun əsl ağaca çevirir (`Lend`), 70 m-dən uzaqda geri qaytarır. Uzaq hissənin otu və kolu: `Tools/vale_wide.py` (umap dəyişir, LFS).
- **Yeni yerlər** `GenesisWild.cpp`: 4 zəngin yataq (`Outer`, mədən iki dəfə tez), 4 düşərgə (`Places`, `Camps`). Hər birində Sevda Quliyevanın səs qeydi və
  alternativ resept var (`FGenesisDef::Gives`, `Page`; `Knows`). Bir dəfə tapılır, yaddaşda qalır.
- **Heyvan, yemək**: `AWWAnimal` (Ctrl ilə yaxınlaşanda gec hiss edir), balta və külüng ilə ov, tələ, tonqalda qızartma, giləmeyvə hər gün təzədən çıxır.
  `Food` 50 dəqiqəyə bitir, öldürmür: yaralar sağalmır, sağlamlıq 34-ə düşür. H: ye.
- **Avtomatlaşdırma**: `Sorter` (5: süzgəc; seçilən önə, qalanı yanlara), `DronePort` və `Air` (`Fly`: 100 əşya, 20 m/s, 1 km-ə qədər).
- **Modellər**: `blender -b -P Art/blender/factory.py -- Sorter DronePort Drone Blades Trap Meat Roast Berry` → `Tools/factory_import.py ... -wwfield` → `Tools/genesis_catalog.py`.
- **Sınaq**: `-gxtest`, `-gxeratest` (sonunda `GENESIS WILD`), `-gxcampview=10` (süzgəc, dron, tələ), 11-14 (düşərgələr), 15-18 (zəngin yataqlar).
- **Landşaft otu** `Tools/vale_grass.py`: UE 5.9 otun hündürlüyünü 2x2 alt hissəli parçanın yalnız birinci dörddəbirində düz oxuyur. `BakeLandscape` indi
  hündürlüyü torpağın özündən yazır, `CheckGrass` fərqi sayır (əvvəl 256 parçadan 256-sı, indi 0). Landşaft və ya material dəyişəndən sonra yenidən işlət.
  Çuxurlarda (səviyyədən 60-130 sm aşağı) ot yoxdur, xəzəl yarıya qədərdir: bunu material yox, `BakeLandscape` əsl hündürlüklə hesablayır. Ayaq səsi də
  oranı palçıq sayır (`WWCharacter.cpp`), əvvəl çox vaxt ot səsi çıxırdı.
- **PC-də yoxlanıb (2026-12-22)**: `-gxtest`, `-gxeratest`, `-gxcamptest`, `-gxplaytest`, `check_text.py` keçir; 0.4.0, 0.4.1 və 0.4.2 yaddaşlarının surətləri açılır və yenidən saxlanır.
  FPS (RTX 5080, redaktor yığması, tək oyun; mötərizədə 0.4.2): 1440p 91 (89), 1600x900 147 (142); `-gxbig=300` 88 (85) və 138 (135); `-wwlight` 215 (220) və 307 (321);
  geniş hissənin kənarında, dəmir yatağının yanında, 1440p-də xaricə 101, meşəyə 85.
- **PC-də düzələnlər**: `Left[Site]` yığma səhvi; zəngin yataqdan mamırlı qayalar da təmizlənir; kompasın yazıları üst-üstə düşmür və tapşırıq pəncərəsinə minmir;
  `-gxeratest` təkbaşına da işləyir (əvvəl yalnız `-gxcamptest`-in içində işləyirdi).
- **Balans** `python Tools/balance.py` (reseptlərdən təxmini hesab, ölçü deyil; yolu bilən oyunçu), dəqiqə: Mezolit 4, Neolit 8, Mis 8, Dəmir 13, Sənaye 12, Elektrik 16, Neft 11,
  Kompüter 15, Süni intellekt 14, cəmi 100-ə yaxın.
- **Yeni sınaq bayrağı**: `-gxcompass` (kompas açıq). `-gxcampview` jurnala bitkilərin yerdən hündürlüyünü də yazır (`GENESIS VIEW plants`).
- **Windows paketi yığılıb, dərc olunmayıb** (`..\Build\Wildworks-Windows-0.5.0-2026-12-22`, 2636 MB, commit `c0e82b3`). Yoxlanıb: yeni oyun və ilk radio mesajı, 0.4.0, 0.4.1, 0.4.2 və
  0.5.0 yaddaşları açılıb yenidən saxlanır, 15-dən çox işə salmada çökmə yoxdur, kompas düşərgələri göstərir. FPS 1440p 109, 1600x900 181, geniş hissədə 1440p 103; yaddaş 2 GB, kartda 5 GB-a yaxın.
  **Əllər ağ görünür** (0.4.2-dəki kimi): 0.6.0-da düzəldilir.
- **Yoxlanmayıb**: paketdə düşərgə qeydini götürmək, Linux, yeni səslərin qulaqla dinlənməsi, əl ilə başdan-sona oyun.

## 0.10.0: iki nəfər (feature/coop)
- Qaydalar layihənin `design/coop.md` faylındadır; kod `GenesisCoop.*` (söhbət, xəbərlər), `WWWire.*` (xətt), `WWLine.*` (serverdə kod, ad, dostlar).
- Dostun bədəni: `Tools/people_import.py` (`make_world.ps1 -Only people_import`, render lazımdır) `GX_Mate`-i gətirir; olmasa, oyunçunun öz bədəni görünür. `UGenesisSession::BonesOf` istənilən bədəni kliplərə bağlayır. Gödəkçənin rəngi: ayarlarda "Gödəkçən", `GXJackets`; narıncı və göy yoxdur (Nigar, Rauf).
- İki nəfərlə ölənin çantası adını daşıyır (`FGXUnit::Recipe`, `WhoseBag`).
- Danışan sözlər dəyişəndə `GXSpeech` artır: köhnə versiya qoşulmur, "yenilə" yazısı çıxır.
- Edilməyib (dizaynın "kəsilə bilər" siyahısından): qoyulan planın solğun kölgəsi, "yalnız öz tikdikləri". Firewall üçün Windows özü soruşur, quraşdırıcı admin istəmir.
- Yoxlama: `check.ps1 -Only coop`, `Tools/coop.ps1` (bir kompüterdə iki nüsxə), `coop.ps1 -Line` (server üzərindən).

## 0.8.0: ada (feature/0.8.0; 0.7.0 və 0.10.0-ın işləri də buradadır)
Ali 23 dekabrda dedi: deyilənlərin hamısı 0.8.0-dadır, tapılan problemlər 0.9.0-da düzəlir. 0.7.0 ayrıca dərc olunmur.
**0.8.0 23 dekabrda sayta qoyuldu** (197e067-dən yığılıb), açılış filmi olmadan: film sonrakı buildə girir. Yeni Setup və launcher də onunla çıxdı. Saytdakı köhnə Windows faylları silindi; 0.6.0-ın paketi kompüterdə `Build\Wildworks-Windows-0.6.0-2026-12-22`, səhifəsi, Setup-ı və manifesti serverdə `/root/wildworks-backup-0.6.0-2026-12-23` qovluğundadır. Launcher ilə quraşdırma bu dəfə sınanmadı (Ali özü yoxlayır).
- **Xəritə** `/Game/Maps/Island` (4 × 4 km, quru 3 km-ə yaxın; Fir Vale içində öz yerindədir, köhnə yaddaş eyni yerdə açılır). Forma `Tools/island_shape.py` → `Art/island/plan.xz`;
  rəqəmlər `Tools/island_make.py` (Unreal-sız, çayları da qazır) → `Art/island/out` (repoda yox); səthlər `island_surfaces.py`, `island_ground.py`, su `island_water.py`, hamısı bir yerdə `island_build.py`.
  **Sıfırdan yığmaq**: `Tools/make_world.ps1` (18 addım, `-From ad`, `-Only a,b`, jurnallar `Saved/make_world`). Yer, biom, göl, su səviyyəsi oyunda `AWWIsland` (`WWIsland.h`).
- **Üzmək** `AWWCharacter::Swim`: 60 m-dən sonra yorulur və sahilə aparılır. **Su** `GenesisSea.cpp`: sal (I dövr) və motorlu qayıq (V dövr); E suya qoyur, mindirir, düşürür. Yaddaşda bir gəmi qalır (`Boat`, `BoatAt`, `BoatYaw`).
- **Hekayə**: film (`GenesisFilm.cpp`, `Content/Movies/Opening.mp4`; `-gxnofilm`, `-gxfilm`), Rauf və Nigarın yeddi vərəqi (`GenesisNotes.cpp`, `Tools/notes.json`, `notes_art.py`), sonra mayak (`LampTick`): motor, 10 naqil, 10 yanacaq.
  12 saniyəyə cavab gəlir, 85 saniyəyə qayıq. Getmək sonluqdur (`Leaving`), ada qalır. Mərhələlər `Milestones`: `LampLit`, `Answered`, `Friends`, `Left`, `Stayed`.
- **Kağız xəritə** (M) `GenesisMap.cpp`, `map_import.py`: gəzdikcə çəkilir. **Soyuq** `GenesisCold.cpp`: qar, islaqlıq, kürk, tonqal; öldürmür.
- **Heyvanlar** `WWAnimal`: dovşan, maral, maral anası, çöldonuzu, canavar (`Tools/animals_import.py`, yoxdursa köhnə modellər). Canavar yalnız dağda, qarda və qoca meşədə, düşərgədən 600 m uzaqda; odlu fənərdən çəkinir. Ayar: "Heyvanlar hücum edir".
- **Hava** `Tools/rain_fx.py`: `MPC_Weather.Wet` yer materiallarını isladır, `M_Rain` yağış və qar, `M_Splash` damcı halqaları, `M_Beam` mayakın şüası. `Overcast` göyü bozardır.
- **Modellər**: `Art/genesis/found`, `machines`, `animals` (Dizaynerin, hamısı AI-siz qadağası olan paketlərdən kənar). `Model()` əvvəl `Painted` (maşınlar), sonra `Scanned` (tapılanlar), sonra köhnələri götürür.
- **Sınaq**: `-gxeratest` ada xəritəsində `GENESIS WILD / COLD / ISLE / NOTES / SEA / PLAN` sətirlərini verir; bədən `-gxkit -gxbodytest` (canavarlar 9), `-gxshow=beasts`. Mühərriksiz yoxlama: `Tools/check_text.py`, `Tools/balance.py`.

## 0.8.0: balans, yaxın sandıqlar (feature/0.8.0)
Plan: oyun dizaynerinin yazısı `design/spec-after-0.7.0.md` (layihə qovluğunda, repoda yox). Hissələr 1-6 buradadır.
- **Balans** (`Charge`, `Eras`): kömür generatoru tam yükdə dəqiqədə 6 kömür və 6 su yandırır (əvvəl 2), yəni bir mədən və bir nasos beş generator saxlayır; yanacaq generatoru 6 yanacaq.
  Dövrlərin say məqsədləri iki dəfəyə yaxın artıb, soba 12 daşdır. `Tools/balance.py` eyni saylarla: təcrübəli oyunçu üçün cəmi təxminən 122 dəqiqə.
- **Dövrlərin müddəti** yaddaşda saxlanır (`EraAt`) və zavod pəncərəsinin altında dəqiqə ilə görünür: balansı həqiqi oyundan düzəltmək üçün.
- **Yaxın sandıqlar** (`Has`, `Pay`, `ChestReach` 30 m): tikmək, köçürmək, nişan artırmaq və əl ilə hazırlamaq əvvəl çantadan, sonra ən yaxın sandıqdan götürür. Dron meydançasından və maşından götürmür.
- **Siqnallar** (`SignalFrom`): səkkiz naməlum yer pusulada öz dövründə görünür, radio mesajından sonra bir sətir deyilir. Gəzib tapılan yer əvvəlki kimi sayılır.
- **Dövrlərin hədiyyələri** (`Gifts`, `GiftText`, `TakeGift`): Mis, Sənaye, Neft və Süni intellekt dövründə ikisindən biri seçilir (zavod pəncərəsi, 1 və ya 2, yaxud klik). Köhnə yaddaşdan keçilmiş dövrlər üçün də soruşulur. Rəqəmlər `Pace`, `Gale`, `Thrift`, `PackRoom`, `Bite`, `NearChests` içindədir.
- **Dörd tərəf** (`Tools/vale_wide.py` yenidən yazılıb, `SideShare`, `WeatherTick`): şərq daşlı çöl (dik daşların dairəsi), cənub qoca meşə (üç nəhəng yan-yana), qərb bataqlıq (dərənin dönməsində qurumuş gövdələr), şimal çəmən
  (tək nəhəng, gül ləkələri). Uzaq küknarlar da çöldə və çəməndə seyrəlir. Duman, rəng, quş, yarpaq və külək hər tərəfdə başqadır, 90 m-dən 130 m-ə qədər yavaş-yavaş dəyişir. İlk girişdə ad yazılır, sonra pusulada görünür (`Sides`).
  - Xəritə: 0.7.0-ın dərəli `FirVale.umap`-ı üstündə, əvvəl `-gxplaces` (yeni oyun), sonra `vale_wide.py`. Dərəyə toxunmur; yenidən işə salmaq olar. Logda dörd "landmark at" sətri olmalıdır.
  - `MakeWay`: yeni xəritə oyunçunun tikdiyi şeyin içində ağac əkibsə, ağac yox olur.
- **Baltasız odun** (`Forester`, IV dövr, 8 kW, dəqiqədə 15 odun): 20 m içində 6 dayanan küknar istəyir (`Grove`), heç birini kəsmir, ikisi 20 m-dən yaxın durmur. Pres odundan taxta da düzəldir
  (`PressPlank`, kataloqda lövhədən **sonra** yazılmalıdır: köhnə preslər siyahının birincisini düzəldir). Konveyer indi 1 taxtadır, lifsiz. Neft quyusu tikinti rəfində nasosun yanına keçib (rəfdə səkkiz yer var).
  - Model yalnız `factory.py`-dədir, `Field.glb` və ikonlar **yenidən yazılmalıdır**: `factory.py -- Sorter DronePort Drone Blades Trap Meat Roast Berry Tank Booster Fusion Synth Seed Forester Grab Wood` → `factory_import.py ... -wwfield` → `genesis_catalog.py`.
- **Skan modellər** (`assets/models-1`-dən): `Art/genesis/found/GX_*.glb` → `Tools/found_import.py` (`/Game/Genesis/Found`, ikonlar da), sonra `genesis_catalog.py`. `Model()` bunları hamısından əvvəl götürür. Çəkic və köklər gətirilmir: çəkicin tutacağı başqadır, köklər `roots_import.py`-dəndir.
- **Gil**: hər gil yerində `OutcropClay` (yamacı suya baxır), kompasda öz rəngi; "Kiln" hədəfi açıqdırsa, ən yaxın gil yatağı C basmadan da ekranda göstərilir.
  - `kit.py`: qabıq (`bark_of`, uzun lövhələr və çatlar) və kəsilmiş ucun illik halqaları (`rings`) odunun öz istiqaməti ilə gedir (`grain`). Köhnə modellər yenidən yığılanda onlar da bunu alır.
- **Vadinin havası** (`Air`, 15-100, 60-dan başlayır, `Fume`): özü dəqiqədə 0,3 qalxır; tam işləyən kömür generatoru 0,3, yanacaq generatoru və neft emalı 0,2 aparır. Bacaya qoyulan `Filter` 5 dəqiqə tüstünü tamam saxlayır (8 yer; konveyerlə ayrıca üçüncü girişdən, `FreeGate`, və ya əllə).
  Sonluqdan sonra hər meşə kapsulu 0,5 verir. Heç bir maşın yavaşımır: duman, rəng, quş səsi, heyvanların sayı (`Herd`, 14-48) və tüstünün rəngi dəyişir; say zavod pəncərəsindədir. 80-dən yuxarı və 35-dən aşağı bir dəfə Sevdanın sətri çıxır.

## 0.7.0: səsin fizikası, dərə, DLSS (feature/0.7.0, hələ yığılmayıb)
- **Səs öz yerindən gəlir** (`WWSound.h/.cpp`): `WWSay(dünya, səs, yer, WWReach, həcm, ton, üstündə olduğu hissə)`. Məsafə ilə zəifləyir, yüksək notları itir, əks-sədası artır
  və 343 m/s ilə gecikir. Növlər: `Step` 35 m, `Blow` 140 m, `Tree` 320 m, `Water`, `Machine`. `WWRoom` meşənin və dam altının əks-sədasını dəyişir.
  Yıxılan ağac: liflərin çatırtısı kəsikdə, iynələrin xışıltısı tacla birlikdə gedir, zərbə gövdənin düşdüyü yerdə eşidilir (`WWResourceNode.cpp`, `Tick`, `Thud`).
  Ayaq səsi ayağın yerindən, sol-sağ növbə ilə (`AWWCharacter::Foot`). Güclü küləkdə yaxın gövdələr cırıldayır (`WeatherTick`).
  - Yoxlama: `-wwlisten=30,8,ad` qulağın eşitdiyini `Saved/BouncedWavFiles/ad.wav`-a yazır, `python Tools/listen.py` səsin tərəfini, gücünü, tonunu ölçür.
- **Dərə** (`AWWStream`, `Tools/vale_stream.py`, forması `Tools/stream_shape.py`: Unreal-sız işləyir, `python3 Tools/stream_shape.py`): cənub-şərq təpəsindən pillələrlə enir,
  start yerinin 35 m yanından keçib qərbə gedir. Bir dəfə qazılır; yenidən qazmaq üçün əvvəl `FirVale.umap` git-dən qaytarılmalıdır. Əvvəl `-gxplaces` ilə yeni oyun
  (yaddaşdakı yerlərin siyahısı), `Tools/stream_textures.py`, `Tools/fetch_polyhaven.py ganges_river_pebbles`. `-wwlook` yalnız materialları qurur.
  Su: Single Layer Water, axın toxumanın öz koordinatları ilə gedir (hər yerdə öz sürəti), köpük, yağış halqaları (`Rain`). Suda sürət azalır (`Wade`), addım səsi və sıçrantı var,
  nasos dərənin kənarında da işləyir (`Wetland`), C pusulasında «Dərə» görünür. Sınaq: `-gxcamptest` ("the stream runs in its bed").
- **DLSS**: RTX kartda ilk açılışda «Quality» özü seçilir (`DefaultsVersion` 6). Logda "WW picture: …" plaginin olub-olmadığını yazır.
- **İşıq** (`WWGameState.cpp`): günəş başın üstünə yox, 60 dərəcəyə qalxır və cənubdan dolanır; yaxın kölgələr, rəng və kontrast yalnız Fir Vale-də. `-wwplain` köhnə işığı verir (müqayisə üçün).
- **Yemək** (`GenesisWild.cpp`, `Eat`): qızardılmış ət 8 dəqiqə güc verir (`Strong`: alət 18 % cəld, yara iki dəfə tez sağalır); aclıq 45 dəqiqəyə gəlir (əvvəl 33).
- **Testerin oxuyub tapdıqları** (0.6.0 kodu, d11a2cb), burada düzəlib:
  - Köçürmə (`PlanFine`, `PricePlan`): yerində dura bilməyən hissə (yataqsız miner, quru yerdə nasos) buraxılır, qalanı qurulur və yalnız onun qiyməti ödənir; baxılan maşın durmalıdır. 40-dan çoxdursa deyilir.
  - Ağac zərbə sayına görə yox, qalan oduna görə yıxılır (`Held`, `Left`): bir yerə 6 zərbə bəs edir, dövrə boyu paylananda təxminən yarım dəfə çox lazımdır.
  - Huşunu itirəndə çanta (alətlərdən başqa) yıxıldığın yerdə qalır (`Faint`, `Drops`-da `Bag`), pusula göstərir; maral divardan vurmur; son zərbənin itələməsi düşərgəyə keçmir.
  - Sökülən şey tapşırıqda sayılmır (`Did(…,-1)`), yerə qoyub götürmək yığmaq sayılmır; köhnə yaddaşdakı «yanacaq» sifarişinin sayı kapsula keçmir (`Orders`).
- **Kəsik**: oduncağın və qabığın toxuması ilk zərbədən tam ölçüdə saxlanır (`Sharp`).
- **Səslər**: dərənin iki səsi Nox Sound yazısıdır (CC0; bütöv yazılar `assets/real-sounds` budağında, `Tools/real_audio.py` kəsir). Freesound yazıları buraxılışdan əvvəl çıxarılıb:
  o sayt avtomatik yükləməyə icazə vermir. Balta, ağac və maşın səsləri 0.6.0-dakı kimidir; çatışmayan dəst səssiz qalır və ya köhnəsinə keçir (`creak`, `nox_water_jump`).
- **0.6.0-ı oynayanda Əlinin tapdıqları** (23 dekabr):
  - Zərbə (`AWWCharacter::Hurt`): oyunçu qışqırır (`Cry`, `Tools/voice_audio.py` → `hurt_000-005`), zərbənin gəldiyi tərəf qızarır (`HurtShow`, `HurtFrom`), səbəbi yazılır (`UGenesisSession::Danger`). Aclıq hər 9 saniyədə bir inildədir.
  - Maral: yalnız cəsarətlisi (`bBold`) hücum edir və əvvəl fınxırıb xəbərdarlıq edir; qalanları vurulanda da qaçır. Maral və dişi maralın gövdəsi var (`Bulk`).
  - Yıxılan ağac (`AWWResourceNode::Strike`): kötüyün yanında kənara itələyir, uzaqda 12-100 can alır. Bir zərbə qalanda «sənə tərəf düşəcək» yazılır.
  - Cavan ağac və mamırlı daş (`Stand`): 15 m içində hər birinə kapsul verilir, 200-ə qədər. Balta cavan ağacı bir zərbəyə kəsir (`Prune`, yaddaşda `Pruned`).
  - Kök (`AWWResourceNode::Root`): `Art/blender/roots.py` → `Tools/roots_import.py` → `/Game/Props/fir_roots`. Bu skript yıxılmış gövdələrə və kök yığınlarına da toqquşma verir.
  - Gil (`FindClay`): dərənin düşərgə tərəfində altı yer və palçıq çalaları, hərəsində 12 gil; pusula ən yaxınını göstərir. Yığım nömrələri 4000-dən.
- **Lisenziya bildirişləri**: `Content/Genesis/Licenses/THIRD_PARTY.txt` paketə açıq fayl kimi düşür (BSD səsləri bunu tələb edir). Paketdə olduğunu yoxla.
- **Bitkilər**: `MakeSolid` Fir Vale-də qıjı, kol və otun 85 %-ni silirdi (Electric Dreams xəritəsi üçün yazılmışdı); indi yalnız o biri xəritədə silir. FPS yenidən ölçülməlidir.
- **Kömür generatoru** (`Full`): kömür və su hərəsi öz yerini tutur (16+16). Əvvəl kömür konveyeri borudan qabaq çəkiləndə 32 yerin hamısını kömür tuturdu, su girə bilmirdi və generator heç işə düşmürdü.

## 0.6.0: maye axını, köçürmə, seçimli sonluq (feature/0.6.0, 22 dekabrda PC-də yığılıb və yoxlanıb)
- **0.4.2 videosundakı 7 qeyd** (22 dekabr) bu versiyada düzəlib:
  - Ağ əllər: `HandLight` (GenesisFactory.cpp) əllərdə günəşdən dörd dəfə güclü idi, indi təxminən yarım lüks. `-gxhandlight=0` söndürür.
  - Ayarlarda düymə: menyu oyunu dayandırır, `Tick` işləmir; dinləmə indi `Listen()`-dədir, ekran çəkiləndə. Sınaq: `-gxkeytest` ("GENESIS KEYS PASS").
  - Kəsik (`WWResourceNode.cpp`, `FWWCut`): hər zərbə dəydiyi yerdə iz açır, bir ağacda dördə qədər; `Tools/notch_fx.py` materialı yenidən qurur
    (`CutAt0-3`, `CutWay0-3`, `KeepAt`). Ağac ən dərin kəsiyin tərəfinə düşür. Yarımçıq kəsiklər yaddaşda qalır (`Wounds`).
  - Səs: `Tools/chop_audio.py` balta, külüng, düşmə, götürmə səslərini `.flac` kimi düzəldir, `Tools/chop_import.py` gətirir.
  - Nəhəng küknarlar: `giants` (`Tools/vale_wide.py`), 30-45 m, zərbə sayı gövdənin qalınlığına görə (`BeginPlay`), 26-ya qədər.
  - Sınaq: `-gxfell=N -gxfellround=90` (hər zərbə 90 dərəcə yandan), `-gxfellbig` (yalnız qalın ağac).
- **Borular** `GenesisWorld.cpp` → `Pour`, `Head`: boruda `Fluid` və `Fill` var; dolu boru tez verir, yavaş alır. Maşın mayeni 20 m, təzyiq nasosu (`Booster`)
  40 m qaldırır, çən (`Tank`, 400) öz səviyyəsi qədər; iki çən arasında axın hər iki tərəfə gedir. Köhnə yaddaşda borunun yükü `Fill`-ə keçir.
- **Köçürmə** `GenesisPlan.cpp`: maşına bax, Z: 12 m ətrafı (40 hissəyə qədər) xətləri ilə birlikdə surət olur; sol düymə qurur, təkər və ya R döndərir. Dəmir dövründən.
- **Tikinti planı** `GenesisSite.cpp`: material çatmayanda klik şəffaf plan qoyur (`S->Sites`, `Units`-dən ayrı), E bir-bir, klik hamısını əlavə edir, X qaytarır; dolanda eyni Id ilə əsl bina olur. Görünüşü `M_Hologram` (`Tools/hologram.py`, PC-də bir dəfə işlədilməlidir, yoxsa köhnə `M_Preview` görünür), aşağıdakı panel `DrawBuildBar` (menyuların `GenesisPaint.h` köməkçisi ilə). Təkər hər şeyi döndərir (15°, ev hissələri 90°), Shift+təkər platformanın hündürlüyü və damın növüdür. Sınaq: `PlotTest` (`GENESIS SITES`).
- **Sonluq**: nüvə hazır olanda `bAsk`, 1 və ya 2 (`Choose`): `Path` 1 maşınlar +25 % sürət, 2 elektrik -30 %. Sonuncu mesaj da fərqlidir (`TaleOf`).
- **Sonluqdan sonra** (`Age()` = 9): `Fusion` (600 kW, su), `Synth` (kapsul, mühərrik, kompüter), `Seed`.
- **Dövrlərdə ikinci yol**: `FGXGoal::Or`, `OrCount`.
- **Vadi**: 8 kəşf yeri (köhnə yaddaşa 4-ü əlavə olunur), dörd fərqli meşə (`Tools/vale_wide.py`, `WANT`). Marallar: yaralı erkək hücum edir, bəziləri özü də
  (`Rage`, `bBold`). Aclıq: 33 dəqiqə, sonra sağlamlığı aparır, 0.9.0-dan ölüm ekranı açılır (`GenesisDeath.cpp`).
- **Modellər**: `factory.py -- Sorter DronePort Drone Blades Trap Meat Roast Berry Tank Booster Fusion Synth Seed` (hamısı birlikdə, `Field.glb` bütöv yazılır).
- **PC-də tapılıb düzələnlər**:
  - Ağ əllərin əsas səbəbi: `Survivor`-un 12 slotunda FBX-in boş materialları qalmışdı. `Tools/character_import.py -wwslots` bağlayır. Personajın faylları git-də
    deyil, ona görə hər kompüterdə ayrıca işlədilməlidir (Linux noutbukunda da).
  - Naxışsız qabıq: küknar modelinin UV-si pozuq idi. `Tools/fir_bark.py` gövdəni təmiz qabığa düzür; üçüncü küknar birincinin qabığını geyinir.
  - Nəhənglər 2.1-2.6 dəfə enlidir (yalnız A və B modeli), zərbə sayı sinə hündürlüyündəki əsl qalınlıqdan hesablanır (15-26).
  - `vale_wide.py`-dan sonra mütləq `vale_grass.py` işlədilir (256 parçadan 0-ı səhv olmalıdır).
- **Ölçü** (redaktor yığması): FPS 86 / 142 (1440p / 1600x900), 300 binada 83 / 134, xəritənin kənarında sıx meşə 72. 0.4.0-0.5.0 yaddaşları itkisiz açılır.
- **Zəif yerlər**: dörd meşə hələ bir-birinə oxşayır; yeni yerlər uzaqdan az görünür; səsləri qulaqla yoxlayan olmayıb.
- **Sınaq**: `-gxtest` (su), `-gxeratest` (sonunda `GENESIS PLAN`), `-gxcamptest` (seçim), `-gxcampview=19..22` (yeni yerlər), `23` (su və yeni maşınlar).

## Buraxılış 0.4.1 (2026-12-22, yalnız Windows)
- **Vəziyyət:** **0.4.1 Windows üçün saytdadır** (paket: `..\Build\Wildworks-Windows`, commit `33ae76e`). Linux 0.4.0-dır, 0.4.1 noutbukda
  paketlənməlidir. Setup dəyişməyib. Kənardan yoxlanıb: manifest = lokal, başladıcı ilə təmiz quraşdırma və 0.4.0-dan yeniləmə (4 fayl, 2,4 GB)
  saytdan endi, 49 faylın hash-i düzdür, hər iki nüsxə açılıb 0 kodu ilə bağlandı.
- **Ehtiyat nüsxə:** serverdə `/root/wildworks-backup-0.4.0-2026-12-22/` (`windows-manifest-0.4.0.txt`, `Wildworks-Setup-0.4.0.exe`); geri qayıtmaq:
  bu manifesti `builds/windows/manifest.txt`-ə köçür. PC-də `..\Build\Wildworks-Windows-0.4.0-2026-12-22`.
- **Personaj faylları heç vaxt git-ə düşmür** (`Content/Genesis/Character/`, `Art/user/survival_character/`): onlarsız yığılan paketdə maneken olur.
- **Əllər rəqəmlə:** `-gxkit -gxhands -wwshot=55` 27 duruşu `Saved/Hands`-ə yazır, `python Tools/check_hands.py` ölçür (barmaq/sap, yaxın müstəvi, gövdə).
- **Axşam:** `WWGameState.cpp`: ay günəş 4 dərəcədə olanda əvəz edir və 35 dərəcədən aşağı enmir; əvvəl saat 18:00-da ekran tam qara idi.
- **Paketi oyunçunun yaddaşına toxunmadan sınamaq:** `-saveddirsuffix=ad` ayrıca `Saved_ad` qovluğu verir. Tiresiz `wwshot=100` şəkil çəkib bağlayır,
  amma yaddaşı söndürmür; `-gxstart` yeni oyun, `-gxclick` davam. Paketdə FPS: 1440p 112, 4K 59.

## Faydalı əmrlər
- Şəkil sınağı: `UnrealEditor Wildworks.uproject /Game/Maps/<Desert|Genesis> -genesis -gxtest -gxskip -game -windowed -ResX=1600 -ResY=900 -wwlang=1 -wwshot=12`
  → `Saved/Screenshots/`, logda "GENESIS TEST PASS" olmalıdır.
- Dev bayraqları: `-gxtest -gxskip -gxkit -gxpick -gxpack -gxcraft=N -gxtitle=N -gxnew -gxfactory
  -gxclick=x,y -wwpreset=N -wwscale= -wwshot= -wwmenu -wwat=x,y,yaw,pitch -wwwalk -wwrun`.
  `-gxtest`/`-wwshot` save yazmır; `-gxnew` `Genesis_Test` slotundan istifadə edir.
- Relyef: `blender -b --python Art/blender/valley.py [-- Desert]` → `Tools/valley_import.py`
  (`GENESIS_MAP_NAME=Desert`) → köhnə .umap-ı kənara çək → `GENESIS_MAP=Desert|1 Tools/build_level.py`.
- Mətn yoxlaması: `python3 Tools/check_text.py`. Ölçmə: `MAP=Desert Tools/bench.sh <ad> <preset> <w> <h>`.

## Son sessiyada edilənlər (20–21 dekabr)
- **Yeni xəritə Səhra** (`Content/Maps/Desert.umap`): qum təpələri, hamar dağlar, 42 seyrək ağac.
  Menyuda birinci xəritədir (slot `Genesis_Desert`); meşə vadisi ikincidir (slot `Genesis`).
- **Dağlar**: hər iki xəritədə yamac 31°-dən dik deyil (`valley.py` slope limiter, assert ilə);
  qaya divarları kiçik daşlarla əvəz olundu; dünya kənarı 238 m radiusda məhdudlaşır.
- **Əllər** (`GenesisPose.cpp`): qırmızı dəri əlcək (`Tools/glove_import.py`, M_Glove), hər iki əl
  dayananda görünür, qaçanda yellənmə/gecikmə, boş əl qolun xətti üzrə, tünd dəri qol.
- **Menyu** (`GenesisHUD.cpp`, `GenesisTitle.cpp`, `WWSettings.*`): ayarlar yenidən çəkildi —
  bölmə tabları, siçanla sürüşən barlar (həssaslıq, FOV, səs, görüntü miqyası), "Oyuna qayıt /
  Baş menyu / Oyundan çıx"; xəritə kartına klik oyunu başladır.
- **Heyvanlar** (`WWAnimal.cpp`): sürət yumşaq dəyişir, dönmə məhduddur, bədən yerə uyğun əyilir.
- FPS limiti 90, AdaptiveFPS 45 (köhnə kompüterin `GameUserSettings.ini`-sində; repoda yoxdur).

## Windows kompüterinə köçüd (2026-12-20/21, ikinci sessiya)
- İş indi Windows-dadır (Ryzen 7 9800X3D, RTX 5080). UE 5.9: `C:\Users\Cavidan\Epic Games\UE_5.9`, kompilyator: VS 2022 Build Tools
  (+ .NET Framework 4.8.1 Developer Pack, onsuz UBT "SwarmInterface" xətası verir).
- **Xəritə: yalnız Electric Dreams** (`/Game/Levels/ElectricDreams_Env`, slot `Genesis_Dreams`). Köhnə meşə və Səhra menyudan çıxarılıb.
  Epic-in "Electric Dreams Env" nümunəsi (Fab, 56 GB) repoda **yoxdur**: onu Fab-dan UE 5.9 üçün endir, sonra
  `powershell -ExecutionPolicy Bypass -File Tools\link_electric_dreams.ps1` işə sal (məzmunu junction/hard link ilə bağlayır, modulunu və
  3 plaginini kopyalayır). Bunsuz layihə yığılmır.
- Xəritənin öz oyun rejimi var; bizimki URL seçimi ilə qalib gəlir (`?game=/Script/Wildworks.WWGameMode`, `LocalMapOptions`).
- Kodda "Terrain" meşi olmayan xəritə yolu: `UGenesisSession::Ground == nullptr` → `Origin`, `Populate()` (axın bitəndən sonra),
  `SpawnNodes()` (müvəqqəti küknar/daş/filiz), `IsGround()`. Heyvanlar və yağış bu xəritədə söndürülüb.
- Başlatma: `Tools\wild.bat` (yığır, sonra açır). Pəncərəsiz sınaq: `UnrealEditor.exe Wildworks.uproject -genesis -gxtest -gxskip -game
  -RenderOffscreen -nosound -wwshot=150 -abslog=...`.
- **Quraşdırıcı yenidən yazılıb** (`Tools/launcher/launcher.c`, `build.bat`): pəncərəli, ikonlu, fayl yoxlaması, davam edən yükləmə,
  "yeni versiya çıxıb → Yenilə" soruşması, silmə. Köhnə 0.2.1 setup-ı eyni anda bir neçə dəfə açılanda boş siyahı yadda saxlayıb
  "Wildworks.exe is missing" verirdi. Yeni setup hələ **sayta qoyulmayıb** (istifadəçi əvvəl görmək istəyir).
- `Tools/release.sh`, `publish.sh`, `wild`, `bench.sh` hələ Linux üçündür; Windows-da release skripti yazılmayıb.

## Yoxlanılıb / yoxlanılmayıb
- Yoxlanılıb: yığma uğurlu, "GENESIS TEST PASS" hər iki xəritədə, şəkillərlə əllər/menyu/xəritələr.
- Yoxlanılmayıb: dağa əllə çıxmaq, heyvan hərəkəti vizual, siçanla fiziki sürüşdürmə.
- **Meşə xəritəsi ağırdır**: yamacdan çəkilən sınaqda 16 FPS (səhra 46). Uzaq ağaclar kobuddur.

## Açıq qalan işlər
1. Real heyvan paketi (Fab/Sketchfab — istifadəçinin hesabı və lisenziya qəbulu lazımdır; "AI ilə
   istifadə: Xeyr" yazılan paketlərə toxunma).
2. Real əşya modelləri; işıq/kölgə/addım effektləri ("90% reallıq" tələbi).
3. Meşə performansı; PSO donmaları (hər açılışda 100–150); DLSS quraşdırılmayıb.
4. Balta tutanda sağ biləkdə kiçik keçid xətti; yumruq modeli hələ bucaqlıdır.
5. Səhra kartının şəkli köhnədir; `~/Desktop/Wildworks-Test.sh` köhnə Forest rejimini açır.

## İstifadəçinin daimi qaydaları
- Əvvəl lokal test, release yalnız xahişlə. İstifadəçinin açıq oyununu bağlama, o oynayarkən yığma.
- Parol/token daxil etmə, hesabda lisenziya qəbul etmə. Admin panel parolu çatda yazılmır.
- Minimal kod ("ponytail" rejimi), HUD 1080 vahidində, mətnlər `GX("az","en","tr")` / `WWT()`.

## Alətin real təması, kərtik, fiziki aşma (2026-12-21, commit edilməyib)
- **Klik artıq zərər vermir.** `UGenesisSession::Strike()` (GenesisPlay.cpp) hər kadr alətin `Blade_Top/Center/Bottom` soketlərini
  (Tools/tool_sockets.py mesh-dən ölçüb yazır) izləyir, əvvəlki→indiki mövqe arasını ≤2° addımlarla süpürür; ilk toxunduğu
  `AWWResourceNode` üçün `Bite()` bir dəfə işləyir (zərbə, səs, yonqar, kərtik, dayanma, geri çəkmə eyni anda). Toxunmasa — heç nə.
  Alət profilləri `Tool()` cədvəlindədir (uzunluq, təmas pəncərəsi, radius, çatma, silkələnmə).
- **Giriş:** klik = bir zərbə; yellənmə zamanı klik 0.28 s yadda qalır; sol düymə basılı = ardıcıl zərbə; menyu/çanta/tikinti/alət dəyişəndə silinir.
- **Gövdə ölçüsü:** Tools/tree_sockets.py hər ağac mesh-inə `Trunk` soketi yazır (ox + radius). Toqquşma kapsulu və kərtik bundan götürülür
  (əvvəl sabit 28 sm idi, real gövdə 9–11 sm).
- **Kərtik həqiqi həndəsədir:** Tools/notch_fx.py `M_Default_Notch` (gövdədən paz kəsən maska, ağacın lokal fəzasında) + hər gövdə/qabıq
  materialının `_Cut` əkizi + `M_NotchWood` (təzə odun üzləri) yaradır. `AWWResourceNode::Carve()` hər zərbədə dərinləşdirir; aşan gövdə ilə gedir.
  Əkizi olmayan ağacda köhnə dekal qalır. Yeni ağac növü əlavə edəndə hər iki skripti yenidən işlət.
- **Aşma fizikadır:** son zərbədən sonra 0.75 s əyilir, sonra `Release()` gövdəni kapsul cisim kimi buraxır (istiqamət: kəsəndən əks + yamac + təsadüf;
  maneələrə dəyir). Yerə dəymə hərəkətdən tanınır (`Thud()`): səs, yarpaq, toz, kamera silkələnməsi. 24 s yatır, sonra batır. Kötük gövdə enində.
  ponytail: hər maşın öz nüsxəsini aşırır; co-op üçün dayanma transformunu replikasiya et.
- **Addım səsi:** əvvəl fiziki material (PM_*), ad yalnız ehtiyat; landşaft adına görə heç vaxt taxta/daş/metal sayılmır.
- **Menyu:** yalnız FirVale. Electric Dreams və Plains diskdə qalır, menyuda yoxdur.
- **Testlər:** `Tools\swing_test.ps1 -Name x -Flags "-gxfell=6 -gxfellat=110"` (əlavə: `-gxfellside`, `-gxfellpitch`, `-gxfellpick`, `-gxnobody`,
  `-gxblade`, `-Fps 30`); `-gxplaytest` = E basılı toplama + basılı zərbə + sürüşmə/tullanma zənciri. Nəticələr logda `GENESIS swing/tree/PLAYTEST`.
- **Toxunulmayıb:** GenesisPose.cpp, GenesisArms.cpp (Codex). Yellənmə variasiyaları, çəkic zərbəsi, Niagara tozu, geri çəkmə səsi, FirVale mühiti,
  paketləmə (MapsToCook hələ yalnız ElectricDreams_Env) — görülməyib.

## Fir Vale 100×100 m, iki əlli balta, toz/palçıq, redaktorda oyun (2026-12-21 gecə, commit edilməyib)
- **Oynanan sahə:** FirVale-də mərkəzi (6000, 12000) olan 100×100 m kvadrat (`GXVale`, GenesisPlay.cpp; divar kimi saxlayır).
  Qərb yarısı düz tikinti yeri, cənub-şərqdə 1.9 m çökəklik (palçıq), şərqdə təpə ətəyi. `Tools/vale_square.py` (açıq redaktorda
  `exec(open(...).read())`) küknar dəstələri, pöhrələr, yıxılmış gövdələr, kötüklər, köklər, budaqlar, kollar, qıjılar, çiçəklər,
  daşlar yerləşdirir (hamısı `ValeSquare` teqi ilə; təkrar işlədəndə əvvəlkiləri silir), PlayerStart və 3 yatağı kvadrata gətirir.
- **Xəritənin öz ağacları kəsilir:** `SpawnNodes()` `Trunk` soketi olan hər StaticMeshActor-u `AWWResourceNode`-a çevirir.
- **Palçıq:** `Mud` teqli TargetPoint (miqyas = radius, metr) → addım səsi palçıq; görünüş `M_MudPatch` dekalı (Poly Haven brown_mud_02, CC0).
- **Toz:** `WWPuff()` (WWResourceNode.cpp) + `M_DustPuff` — külüng qayaya dəyəndə, balta qabığa dəyəndə, ağac yerə düşəndə. `Tools/mud_dust_fx.py`.
- **İki əlli balta:** GenesisPose.cpp — sol əl həmişə sapdadır (`Join=1`), dayanarkən balta bədənin qarşısında çəp tutulur, zərbədə əvvəlki xəttə qayıdır.
- **Redaktorda oyun:** `Saved/PieArgs.txt` (bir sətir, məs. `-genesis -gxtest -gxskip -gxkit`) varsa, Play düyməsi Genesis-i redaktorun
  pəncərəsində açır (WWGameMode::InitGameState). Redaktor bağlanana qədər qüvvədə qalır; faylı silsən növbəti açılışda adi rejimdir.
- **DİQQƏT:** bu dəyişikliklər redaktorda Live Coding ilə yığılıb; diskdəki DLL köhnədir. Redaktoru bağlayandan sonra bir dəfə tam yığ
  (HANDOFF-un əvvəlindəki Build.bat əmri), yoxsa oyun köhnə kodla açılacaq.
- **Aşma (FirVale-də tapılıb düzəldilən):** (1) ağaclar torpağa basdırıldığı üçün gövdə yerin içindən buraxılır, fizika onu atırdı
  (18 m hündürlüyə) — indi dib yer səthindən götürülür (`WWFoot`); (2) sərbəst dirək dibini 5 m geri atıb qonşuya ilişirdi — 70°-yə
  qədər dib kötükdə menteşə kimi qalır (Tick-də əl ilə hesab, `.45` hava müqaviməti), sonra sərbəst cisimdir; (3) dik gövdələrin
  kapsulu `ECC_Destructible` tipindədir, düşən gövdə onlardan keçir; (4) istiqamət qonşu gövdələrə görə seçilir (`Clear`).
- **Redaktorda sınaq (MCP, PIE, FirVale):** 197 xəritə ağacı node oldu; balta 6/6 dəydi (3 ağac), kötük qaldı; düşmə 3.3–3.9 s,
  gövdə kötükdən 8.5–9.8 m aralıda sakit yatır; sol əl sapda (sağdan 11.1 sm, dayananda və zərbədə); külüng filizə 6/6; toz
  topaları yaranır (`M_DustPuff`); palçıqda addım "mud"; sərhəd (12500,18500)→(11000,17000). ~3 kadr/s-də də zərbə dəyir.
  Jurnal: `Log LogTemp VeryVerbose` → `GENESIS grip|swing|tree|step`. Arxa planda redaktor 3 kadr/s-ə düşür:
  `EditorPerformanceSettings.bThrottleCPUWhenNotForeground` (Python-da bu adla) söndürülməlidir, yoxsa fizika sınağı yalandır.
- **Baxılmayıb:** toz və palçığın oyundakı görünüşü (FirVale yerinin şəklinə baxmaq olmaz; AnimQA-da ayrıca oyunla baxılmalı),
  çəkic, iki əlli tutuşun görünüşü (yalnız rəqəmlə), yaddaş/yükləmə, çox oyunçu.

## Buraxılış 0.3.0 (2026-12-21, yalnız Windows)
- `Tools\release.ps1 0.3.0` yığır və `..\Build\Wildworks-Windows`-a paketləyir (redaktor bağlı olmalıdır); lokal sınaqdan sonra
  `Tools\release.ps1 0.3.0 -Publish` göndərir (`Tools/publish.py`: rsync-siz, faylları serverdə sha256 ilə yoxlayır, manifesti sonda qoyur).
- Paketdə xəritə: yalnız FirVale (`MapsToCook`); Electric Dreams çıxarılıb. Ölçü 1.9 GB.
- Yoxlanılıb: paketlənmiş oyun FirVale-də pəncərəsiz 25 s işləyib 0 kodu ilə bağlandı, kadr boş deyil; saytda manifest = lokal, 49 faylın hamısı tam ölçüdə.
- Linux 0.2.1-də qalıb (bu kompüterdə yığılmır). Yeni Setup.exe sayta qoyulmayıb. Commit/push edilməyib.

## Buraxılış 0.3.1 (2026-12-21) — 0.3.0-ın səhvi
- 0.3.0 oyunçuya köhnə fəsil rejimini AnimQA sınaq xəritəsində göstərdi: Genesis yalnız `-genesis` ilə açılırdı, başladıcı isə oyunu
  arqumentsiz açır. İndi Shipping yığmasında Genesis susmaya görə açıqdır (WWCharacter.cpp).
- **Paket sınağının qaydası:** Shipping əmr sətrindən xəritə QƏBUL ETMİR və jurnal yazmır. Oyunçu kimi sına: arqumentsiz (yalnız
  `-wwshot=N -RenderOffscreen -nosound`), menyudan xəritəyə keçid üçün `-gxstart` (menyunun öz `Play(0,true)` çağırışı; `-wwshot` ilə yaddaş yazılmır).
  Kadr `%LOCALAPPDATA%\Wildworks\Saved\Screenshots`-a düşür; sınaqdan sonra `GameUserSettings.ini`-ni geri qaytar.
- Yoxlanılıb: arqumentsiz → Genesis menyusu (v0.3.1); `-gxstart` → Küknar dərəsi açıldı, 0 kodu; saytda manifest = lokal, 49 fayl tam.

## Yeni başladıcı (2026-12-21)
- `Tools/launcher/launcher.c`: 880×500 pəncərə, arxada çəkilən animasiya (küknarlar, qığılcımlar), bir böyük düymə — OYNA, fayllar
  saytdakı versiya deyilsə GÜNCƏLLƏ (özü heç vaxt yükləmir). Ayarlar (`launcher.ini`, oyun qovluğunda): dil, ekran
  (oyundakı kimi / `-fullscreen` / `-windowed`), oyun açılanda pəncərəni bağla/saxla, faylları yoxla, qovluğu aç.
- Yığma: `Tools\launcher\build.bat`. Sayta: `scp Tools/launcher/WildworksLauncher.exe pos:/var/www/playmint-game/downloads/Wildworks-Setup.exe`
  (köhnəsi serverdə `/root/Wildworks-Setup-before-launcher2.exe`). **Başladıcı özünü yeniləmir**: köhnə quraşdırma yeni pəncərəni
  yalnız Setup-u yenidən işə salanda alır.
- Sınaq: saxta yerli serverlə (`WW_UPDATE_URL`, `WW_NO_RUN=1`) quraşdır → Oyna → ayarlar → yeni versiya → Güncəllə; `-windowed` əsl paketdə
  yoxlanıb, `-fullscreen` yoxlanmayıb. Setup-un "QURAŞDIR" düyməsi sınaqda basılmayıb (qısayol və reyestr yazır).
- Saytdakı `index.html` repodakı `Tools/site/index.html`-dən fərqlidir — üstünə yazma, əvvəl müqayisə et.

## Əllər, tutuş və zərbə yenidən (2026-12-21, fix/hands-axe)
- **Yalnız bilək:** birinci şəxsdə qolçaq manşeti ilə birgə çəkilir; bazu və qolun qolçağı (Jacket) artıq çəkilmir. Çanta avatarı dəyişməyib.
- **Tutuş və yellənmə bir cədvəldədir:** `HoldOf()` (GenesisPose.cpp) — hər alət üçün 5 duruş (dayanma, geri çəkmə `.34`, təmas `.57`, keçib getmə
  `.70`, dayanma): alt əl, sapın istiqaməti, ağzın istiqaməti, sağ əlin sapdakı yeri, hər əlin sap ətrafında dönməsi. Dəyişmək üçün yalnız rəqəmlər.
  Balta sağ çiyindən üfüqi gəlir, külüng yuxarıdan aşağı, çəkic bir əllə. Sağ əl sapda sürüşür.
- **Alət kameraya bağlıdır**, ələ yox; əllər sapın üstünə qoyulur, ona görə əl dönəndə balta tərpənmir.
- **Zərbə:** alət dəydiyi yerdə dayanır (`BiteAt`, yavaş kadrda da) və gəldiyi yolla geri çıxır; dəyməsə, keçib gedir. Səhv alət sıçrayır,
  içindən keçmir. Təmas pəncərəsi `Tool()`-da `.44`-dən başlayır (geri çəkəndə qonşu ağaca dəyməsin deyə).
- Sınaq: `-gxhold=0.57` duruşu dondurur (`-gxkit`, `-gxkit -gxpick`, `-gxkit -gxhammer`).
- Külüng düz baxanda heç nəyə dəyməsə, aşağı, ayaq qabağındakı alçaq daşa qədər enir (pəncərə `.74`-ə qədər). Külüng və çəkicin yumru sapı üçün
  barmaq bucaqları ayrıca ölçülüb (`RoundBend`). Manşetin ucu yelləmənin bəzi anlarında ekranda görünür: yalnız bilək çəkildiyi üçündür.

## Çanta yenidən (feature/inventory, 0.9.2-dən sonrakı versiya) — YIĞILMAYIB, OYUNDA BAXILMAYIB
- **Slotlar (b22, Əlinin sözü):** hər slota bir əşyadan `SlotMost`=40 dənə sığır, 250 həddi yoxdur. `PackRoom()` slotların sayıdır: 30, hər dövr üçün +5,
  Mis dövrünün hədiyyəsi +5, hər əlavə məqsəd +1. Çanta yalnız boş slot qalmayanda doludur (`PackUsed()`); balta, külüng və fənər də bir slot tutur.
  Yaddaş dəyişməyib: hər əşya üçün bir say saxlanır, slotlara yalnız `PackSlots()` bölür, ona görə köhnə yaddaşda heç nə itmir. Sandığın həddi əvvəlkidir.
- **Planların cəmi:** `PlansLack()` bütün planlarda çatmayanı toplayır. Birdən çox plan olanda aşağıdakı zolaq uzaqda cəmi, yaxında hər materialın yanında "cəmi N" yazır.
  `RoomFor(K)` neçə dənə sığdığını deyir, `Fits(N,K)` sığmayanda səbəbini yazır. Sığmayanı yerdən götürmək, kəsmək, qazmaq olmur.
- **Verilən şey itmir:** oyunçuya nə verilirsə (söküntü, yük maşını, qeydin payı, ov, ağacın tacı) `Stow()` ilə verilir; hamısı çantaya girir, yerə
  heç nə düşmür (b21, Əlinin sözü; `Spill()` götürülüb). Gözləyə bilən hər şey əvvəlcə `FitsAll()` soruşur və yer yoxdursa yerində qalır: ağac (tacı ilə
  birgə, ilk zərbədə), daş, kol, bina, xətt, plan, yük maşını, qayıq, sobanın seçimi.
  Gözləyə bilməyən (ov, qeydin payı, dostun qaytardığı) çantanı
  bir az həddən artıq doldurur və `bHeavy` işə düşür. Dolu çanta ilə vuranda "bag.full" deyilir: `Bite()`, `Prune()`, 45 saniyədə bir. Yeni kodda birbaşa `Inventory->Add` işlətmə. Köhnə yaddaşda artıq olan qalır.
- **Pəncərə (GenesisCraft.cpp):** `PackTick()` sürükləməni aparır: xanaya, "Yerə at"/"Sil" düyməsinə, pəncərədən çölə (hamısı yerə), səhifə düyməsinin üstündə saxla.
  Miqdar 1/10/yarısı/hamısı (`PackMuch`). Silmək iki klikdir. Yerə atılan yığın bir əşyadır, sayı `Drop.Output[0].Count`-dadır.
- **Sandıq (GenesisChest.cpp):** E sandığın pəncərəsini açır: solda sandıq (400), sağda çanta. Klik seçilən miqdarı, sürükləmək hamısını keçirir; `1` hamısını
  götürür, `2` burada olanlardan hamısını qoyur. Əl ilə hər dəyişiklik bir `ChestMove()`-dan keçir (co-op üçün). Pəncərə `bPack` + `ChestOpen`-dir. Sınaq: `ChestTest`.
- **Soba (GenesisKiln.cpp):** E sobanı sandıq pəncərəsində açır (`ChestOpen` sobanın Id-si ola bilər): solda filiz, yanacaq, od və hazır olan, sağda çanta. Bir filiz, bir yanacaq növü. `1` hazır olanı götürür,
  `2` çantadan və yaxın sandıqlardan filizlə yanacaq qoyur. Hazır olan özü çantaya keçmir. Sınaq: `KilnTest`, `ChestTest`-in içində.
  Dəmir və mis filizi hər dövrdə əriyir (`KilnKnows`; baq 225: Mis dövründə dəmir filizi geri qaytarılırdı), kömür odunun yerinə yanır (`Fires`, `KilnPays`). Şüşə və silisium öz dövrünü gözləyir, soba bunu sözlə deyir (`KilnRefuses`).
- **Pəncərələrin görünüşü:** Ali çantanın və düzəltmənin köhnə görünüşünü seçdi (2026-12-24): çərçivəli xanalar, narıncı say nişanı, çəkilmiş işarələr, başlığın altında narıncı xətt. Yeni menyu görünüşünə keçirmə.
  Çanta və dəzgah `DrawCraft`-da, sandıq və soba eyni görünüşdə `FGXWare` (GenesisWare.h) ilə çəkilir. Klikin yeri (`FLay`, `FChestLay`) çəkilişdən ayrıdır: ikisi birlikdə dəyişməlidir.
- **Sınaq:** `Tools\check.ps1 -Only era,body,camp`; çanta yoxlamaları EraTest-in içindədir. `-gxkit` çantanın həddini söndürür. Siçanla sürükləməyə əl ilə baxılmalıdır.
- **Yerin forması uzaqda (231):** `AWWIsland::KeepShape` (WWIsland.cpp) yerin öz formasını nə qədər uzağa saxladığını oyun başlayanda qoyur, xəritə yenidən yığılmır. Dörd sətir görünüş məsafəsi ayarına görədir. `-wwoldland` köhnə hal, `-wwlandlog` hündürlük şəkillərinin tam yüklənib-yüklənmədiyini 3 saniyədən bir yazır.

## Bilək və qol insanınkı kimi (2026-12-24, fix/wrist, 229 nömrəli nöqsan)
- **Səbəb:** `PoseBody` sümükləri ən qısa yolla çevirirdi, dirsəyin hara baxdığını bilmirdi; alətin duruşlarında isə hər əl zərbə vaxtı sapın ətrafında 145 dərəcəyə qədər fırlanırdı. Qol 176 dərəcəyə qədər burulurdu (insanda təxminən 85), bilək 39 dərəcə hər yana qatlanırdı.
- **İndi:** dirsək həncamadır, yuxarı qolun və qolun çevrilməsini o verir (`LimbFrame`). Biləyin üç bucağı ayrıca oxunur (`ReadWrist`) və hər birinin öz həddi var (`WristWithin`); `Strain` ən rahat yeri axtarır. Boş əl və yumruq qolun davamıdır (`InLine1`): yandan vurulan yumruqda bilək 50 dərəcə içəri qatlanırdı, indi ən çox 8.
- **Dəri:** qolun çevrilməsi `lowerarm_twist_*` sümüklərinə paylanır (biləyə yaxın olan daha çox). Belə sümük yoxdursa, qolun özü 80 % çevrilir.
- **Baş barmaq** sapın o biri tərəfindən dolanır (`Wrap`), əvvəl sapın yanında dik dururdu.
- **Duruşlar** (`HoldOf`) yenidən tapılıb: əlin sapdakı yeri zərbə boyu dəyişmir, ağızın baxış xətti (nəyə dəydiyi) əvvəlki yolu gedir.
- **Yoxlama:** `Tools/check_hands.py` hər duruşda biləyin bucaqlarını yazır, insanın bacarmadığına `NO WRIST DOES THIS` deyir.
- **Mənbələr:** biləyin hədləri PMC3016043; baltanın tutuluşu USDA Forest Service "An Ax to Grind" (sol əl sapın ucunda qalır, sağ əl sürüşür); qolun əllə birgə tədricən burulması 80.lv "Studying Realistic FPS Animation"; hazır zərbə təsvirləri MoCap Online (Rust, The Forest, Green Hell, Valheim).
- **7 Days to Die üslubu (Alinin xahişi, 2026-12-24):** balta və külüng indi bir əllə tutulur (`HoldOf`-da `Lower`=-1): yumruq sağda aşağıda, alətin başı yuxarıda. Geri çəkiləndə
  ekrandan çıxır (`.44`), nişanın üstünə düşür (`.57`), orada bir az çox qalır (`Stop` .13 və .15) və ən qısa yolla qayıdır. Zərbədə qollar açılır (`ArmsOpen`).
  Yuxarıda yazılan "iki əlli" tutuş artıq yoxdur; geri qaytarmaq üçün `HoldOf`-un əvvəlki cədvəli 638be951-dədir. Oyunda hələ baxılmayıb.
- **Nərdivanda poza (fix/b10-climb-pose, 2026-12-25, Alinin 25 dekabr siyahısı 8):** `RungTick` (GenesisPose.cpp) hər kadr `LadderLimb`-dən əllərin və ayaqların yerini alır: ovuc pillənin üstündən tutur, növbəti pilləyə keçəndə açılır, yuxarıda yan dirəyi tutur. `PoseBody` (GenesisArms.cpp): bədən həmişə nərdivana baxır (`Faces`), çanaq ayaqların çatdığı qədər pilləyə yaxınlaşır, bel geri əyilir, ayaq pəncəsi pillədə durur. Kodda var, oyunda yoxlanmayıb; yalnız CC0 maneken ilə Blenderdə hesablanıb.
- **Dörd zərbə, maili kəsik, düz bel (fix/b10-axe, 2026-12-25, Alinin 25 dekabr siyahısı 1, 2, 3; baq 306, 307, 308):** balta dörd cür vurur (`AxeWays`, GenesisPose.cpp: maili, yuxarıdan, üfüqi, aşağıdan), ikisi dalbadal eyni olmur, sınaq üçün `-gxaxeway=0..3`. Kəsik ağızın yastısına görə maili açılır (`BladeFlat` -> `Hit(..., Flat)` -> `FWWCut::Lean`), ağzı baltanın başı olan tərəfə, sağa baxır (`MouthWay`); eyni yerə hər növbəti zərbə öz qısa çapığını qoyur (`Gash`, ağacda səkkizə qədər). Bunun üçün **`Tools/notch_fx.py` yenidən işləməlidir**: material köhnədirsə, `bSlants` yalandır və kəsik əvvəlki kimi düz qalır. Aşağı baxanda bel düzəlir (`Peers`, GenesisArms.cpp): qaçış klipi sinəni 27 sm qabağa aparır, kamera isə yerində qalırdı. Ağız dolu olanda (`bEating`) zərbə vurulmur. Əllərin yeni duruşları `-gxhands`-də: `axedown_*`, `axelevel_*`, `axeup_*`.
- **Balta zərbəsi yenidən (fix/axe-swing, 2026-12-25, Alinin 5/10 rəyindən sonra):** əsl odunçu zərbəsi (US Forest Service, An Ax to Grind): sol əl sapın dibində qalır, sağ əl qaldıranda başa qalxır, vuranda sol əlin yanına sürüşür. Zərbə sağ çiyin üstündən maili gəlir, əllər qabaqda, balta başı arxadan (`StanceAt`). Görüntü bədənlə birlikdə əyilir (`BodyBehind`, "Head bob" sönülüdürsə yox), nişan və kəsik əvvəlki kimi kameranın özündən oxunur. Zərbə 0.77 yox, 0.90 saniyədir, ağacda 0.10 + 0.20 saniyə qalır və qolla çıxarılır. Ağac vurulan tərəfə əyilib qayıdır, yonqar çoxdur (`WWResourceNode.cpp`). Aşağıdakı bənddəki duruş və ağızın yolu artıq keçərli deyil.
- **Baltanın əldə oturması (fix/axe-grip, 2026-12-25):** ChatGPT-nin iki əlli baltası qalır, ağızın yolu da eynidir. Düzələn: yumruqlar zərbə vaxtı sapın ətrafında 76 və 145 dərəcə fırlanırdı
  (`HoldOf`, `RollR`/`RollL`), balta əldən çıxan kimi görünürdü; indi bir neçə dərəcədir. Alətin başı ağırdır (`Heft`): baxış dönəndə geridə qalır, bir az o yana keçib sakitləşir, dayananda da tam donmur.
  Ağaca dəyəndə ağız yerində qalır, sap titrəyir və əllər onu çıxarır (`RunOn`, `Quiver`, `Work`, hamısı ağızın ətrafında); əvvəl dörddə bir saniyə heç nə tərpənmirdi. `Stop` yenə .07-dir.
  Yalnız balta dəyişib. Oyunun kodu ayrıca proqramda işlədilib ölçülüb; Unreal-da yığılmayıb, oyunda baxılmayıb.
- **Effektlər (effects/build-9, 2026-12-25):** toz, tüstü və buxar (`WWPuff`, M_DustPuff) hamar kürə idi; indi qıvrımlıdır, yaşlandıqca dağılır və küləklə gedir (`Drift`). Sərhədi (`SetBoundsScale`) yoluna görə hesablanır: əvvəl baca kadrdan çıxanda sütun itirdi.
  Tonqalın alovu (M_Flame) dillərə ayrılır, hər tonqal öz vaxtında (`Seed`). Su sıçrayışı (`WWSplash`) nazik çiləntidir, damcılar qövslə uçub suya düşür (`Shed`, 5-ci növ, M_Drop). Qığılcım yerdən sıçrayır və ağdan qırmızıya soyuyur; tonqaldan arabir köz qalxır, iri əritmə sobası tökəndə qığılcım atır.
  Materialları `Tools/air_fx.py` düzəldir (mud_dust_fx və camp_import artıq onları ona buraxır). Yığılmayıb, oyunda baxılmayıb; materialların kodu brauzerdə köhnəsi ilə yanaşı çəkilib. `Tools/niagara_probe.py` yalnız oxuyur: skriptin Niagara-nı qura bilib-bilmədiyini deyir.
- **Sökmə, tikmə və soba tüstüsü (feature/b10-vanish, 2026-12-25):** `Vanish(Which)` / `VanishLink(Which)` (GenesisVanish.cpp) sökülənin aktyorlarını götürür: qaralır, yuxarıdan aşağı mis rəngli közlə yeyilir, qığılcım, toz, səs, .6 s. Eyni vaxtda ən çox 12, onlardan 5-i qığılcım və səslə, qalanı sadəcə yox olur.
  `Appear(Which)` tikilənin üstündən bir dəfə işıq xətti keçirir (overlay). Çağıran GenesisBuild-dir: `Remove`, `EraseLink`, `AfterBuilt`. Materiallar M_Undone, M_Made (`Tools/air_fx.py`); skript işləməyibsə, əşya əvvəlki kimi birdən yox olur.
  Soba `FlueOf(U)`-dan (GenesisTorch.cpp) tüstülənir: bacadan çıxanda sütun iki qat hündürdür və 150 m-dən çəkilir. Yığılmayıb, oyunda baxılmayıb.
- **Uzaqdan sökmə və kabelin çatdığı yer (feature/b10-reach, 2026-12-25):** F (çanta bağlı olanda) sökmə rejimini açır: `GenesisWreck.cpp`, 100 m, klik basılı saxlanır, Shift+klik 50-yə qədər şeyi seçir. Hər şey `Remove()`, `EraseLink()` və `PlotDrop()` ilə gedir, ona görə yeni bina növü üçün burada heç nə yazılmır.
  Üstündə başqa şey duran (`Bears`) gözləyir, seçilənlərin hamısı gedənə qədər dövr təkrarlanır. Elektrikli şey əldə olanda `FindReach` (GenesisPorts) 30 m, qüllə ilə qüllə arasında 100 m daxilində nəyə kabel çatdığını deyir; hədd bir yerdədir: `WireMost`. Yığılmayıb, oyunda baxılmayıb.
- **Zirzəmidə robotla şahmat (feature/b10-chess, 2026-12-25):** `GenesisChess.cpp` (göstərmək, oturmaq, siçan, panel, səs, save), `ChessTable.*` (fiqurlar və iki əl), `ChessArm.h` (qollar), `ChessBrain.*` (qaydalar və öz mühərrikimiz). Səviyyələr, ölçü və koordinatlar: `docs/CHESS.md`.
  Çağırışlar: `ChessDress` (evin `Hang`-ı, `At` = (-340, 80, -450), yaw 180), `ChessSays`, `ChessUse`, `ChessTick`, `ChessKey` (Command-ın başında), `ChessDraw`. `Frozen()` və `IsModal()` `bChess`-i bilir. Save: `UGenesisSave::Chess`.
- **Şahmat analizi (feature/b10-chess, 2026-12-25):** `ChessCoach.*` (düşünür), `GenesisCoach.cpp` (göstərir, danışır), `GenesisChess.h` (ikisinin ortaq hissəsi). Robotun səsi `Art/genesis/coach` qovluğundadır və `Tools/audio_import.py` ilə `/Game/Genesis/Coach`-a gətirilməlidir. Oyun vaxtı yalnız Əli danışır. Oyunda yoxlanmayıb.
  **b15 (feature/b15-chess, 2026-12-26):** variant lövhədə axıra kimi oynanır, plan deyilir, hər addımda və özü oynadığı gedişdən sonra robot danışır, analiz 4 dəfə çox mövqeyə baxır (bir neçə axında). 54 yeni səs faylı var, `Tools/audio_import.py` yenidən işləməlidir. Yığılmayıb, oyunda baxılmayıb.
- **Zirzəmidə domino, "101" və "Telefon" (feature/b15-domino, 2026-12-26):** `GenesisDomino.cpp` (göstərmək, oturmaq, siçan, panel, səs, save), `DominoTable.*` (daşlar və robotun əlləri), `DominoGame.*` (qaydalar, düzülüş, robotun ağlı). Qaydalar və mənbələr: `docs/DOMINO.md`. Mühərriksiz yoxlama: `Tools/domino`.
  Çağırışlar: `DominoDress` (evin `Hang`-ı, (75, 80, -450), yaw 0; köhnə save-də orada əşya varsa (-135, -300, -450)), `DominoSays`, `DominoUse`, `DominoTick`, `DominoKey`, `DominoDraw`. Save: `UGenesisSave::Domino` (co-op-da ötürülmür). İdxal: `found_import.py`, `real_import.py`. Modellər: `Art/blender/dominoset.py`.
  PC-də: `git lfs pull`, `Tools/found_import.py`, `Tools/real_import.py`. Yığılmayıb, oyunda baxılmayıb; qaydalar, 120 tam oyun və mühərrikin gücü oyundan kənarda yoxlanıb.
