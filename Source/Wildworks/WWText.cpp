#include "WWText.h"
#include "WWSettings.h"

struct FWWTextRow { const TCHAR* En; const TCHAR* Az; const TCHAR* Tr; };

// Tools/check_text.py fails if a WWT/WWF literal in the code is missing here.
// Keys are matched without regard to case, so "Axe" and "axe" cannot both be rows.
static const FWWTextRow Rows[] = {
	{ TEXT("[4]  Upgrade for {0} marks"), TEXT("[4]  {0} markaya təkmilləşdir"), TEXT("[4]  {0} mark karşılığı yükselt") },
	{ TEXT("Main menu"), TEXT("Baş menyu"), TEXT("Ana menü") },
	{ TEXT("Performance mode"), TEXT("Performans rejimi"), TEXT("Performans modu") },
	{ TEXT("Reality mode"), TEXT("Reallıq rejimi (ən yüksək)"), TEXT("Gerçeklik modu (en yüksek)") },
	// HUD
	{ TEXT("WILDWORKS  /  Chapter 0: Bare Hands"), TEXT("WILDWORKS  /  Fəsil 0: Yalın əllər"), TEXT("WILDWORKS  /  Bölüm 0: Çıplak Eller") },
	{ TEXT("{0} marks"), TEXT("{0} marka"), TEXT("{0} mark") },
	{ TEXT("PACK      [Q] {0}"), TEXT("ÇANTA      [Q] {0}"), TEXT("ÇANTA      [Q] {0}") },
	{ TEXT("Axe"), TEXT("Balta"), TEXT("Balta") },
	{ TEXT("Pickaxe"), TEXT("Külüng"), TEXT("Kazma") },
	{ TEXT("empty"), TEXT("boş"), TEXT("boş") },
	{ TEXT("[Tab] pack and crafting"), TEXT("[Tab] çanta və hazırlama"), TEXT("[Tab] çanta ve üretim") },
	{ TEXT("[B] build machines"), TEXT("[B] maşın tik"), TEXT("[B] makine kur") },
	{ TEXT("{0}  [left mouse]"), TEXT("{0}  [sol düymə]"), TEXT("{0}  [sol tık]") },
	{ TEXT("{0}  needs the {1}  [Q]"), TEXT("{0}  üçün {1} lazımdır  [Q]"), TEXT("{0}  için {1} gerekli  [Q]") },
	{ TEXT("WASD move   Shift run   Space jump   Left mouse use tool   Q switch tool   Tab pack and crafting   B build   Esc settings   F8 report a bug"),
	  TEXT("WASD hərəkət   Shift qaç   Space tullan   Sol düymə alət   Q aləti dəyiş   Tab çanta və hazırlama   B tikinti   Esc ayarlar   F8 xəta bildir"),
	  TEXT("WASD hareket   Shift koş   Space zıpla   Sol tık alet   Q alet değiştir   Tab çanta ve üretim   B inşa   Esc ayarlar   F8 hata bildir") },
	{ TEXT("BUG REPORT      Enter send      Esc cancel"), TEXT("Xəta hesabatı      Enter göndər      Esc ləğv et"), TEXT("HATA RAPORU      Enter gönder      Esc iptal") },
	{ TEXT("What went wrong? Type it here and press Enter"), TEXT("Nə səhv getdi? Bura yaz və Enter bas"), TEXT("Ne ters gitti? Buraya yaz ve Enter'a bas") },
	{ TEXT("Report sent. Thank you!"), TEXT("Hesabat göndərildi. Sağ ol!"), TEXT("Rapor gönderildi. Teşekkürler!") },
	{ TEXT("Report could not be sent (no connection?)"), TEXT("Hesabat göndərilmədi (internet yoxdur?)"), TEXT("Rapor gönderilemedi (bağlantı yok mu?)") },
	{ TEXT("Sending report..."), TEXT("Hesabat göndərilir..."), TEXT("Rapor gönderiliyor...") },
	// Pack and crafting
	{ TEXT("PACK"), TEXT("ÇANTA"), TEXT("ÇANTA") },
	{ TEXT("CRAFT BY HAND"), TEXT("HAZIRLAMA"), TEXT("ELLE ÜRETİM") },
	{ TEXT("1-4 craft     Tab close"), TEXT("1-4 hazırla     Tab bağla"), TEXT("1-4 üret     Tab kapat") },
	{ TEXT("Craft {0}:  {1}"), TEXT("{0} hazırla:  {1}"), TEXT("{0} üret:  {1}") },
	{ TEXT("{0} {1} (have {2})"), TEXT("{0} {1} (var: {2})"), TEXT("{0} {1} (var: {2})") },
	{ TEXT("Wood"), TEXT("Odun"), TEXT("Odun") },
	{ TEXT("Stone"), TEXT("Daş"), TEXT("Taş") },
	{ TEXT("Iron Ore"), TEXT("Dəmir filizi"), TEXT("Demir cevheri") },
	{ TEXT("Plank"), TEXT("Taxta"), TEXT("Tahta") },
	{ TEXT("Stone Brick"), TEXT("Daş kərpic"), TEXT("Taş tuğla") },
	{ TEXT("Iron Fitting"), TEXT("Dəmir bərkidici"), TEXT("Demir bağlantı") },
	{ TEXT("Beacon Parts"), TEXT("Mayak hissələri"), TEXT("Fener parçaları") },
	// Stations
	{ TEXT("Workbench"), TEXT("Dəzgah"), TEXT("Tezgah") },
	{ TEXT("Lowmark supply crate"), TEXT("Lowmark təchizat yeşiyi"), TEXT("Lowmark ikmal sandığı") },
	{ TEXT("Relay beacon"), TEXT("Rele mayakı"), TEXT("Röle feneri") },
	{ TEXT("Sell all {0}:  {1} x {2} = {3} marks"), TEXT("Bütün {0} sat:  {1} x {2} = {3} marka"), TEXT("Tüm {0} sat:  {1} x {2} = {3} mark") },
	{ TEXT("The beacon is online."), TEXT("Mayak işləyir."), TEXT("Fener çalışıyor.") },
	{ TEXT("Repair:  1 Beacon Parts (have {0}), {1} marks (have {2})"), TEXT("Təmir:  1 Mayak hissələri (var: {0}), {1} marka (var: {2})"), TEXT("Onar:  1 Fener parçaları (var: {0}), {1} mark (var: {2})") },
	// Building and machines
	{ TEXT("BUILD"), TEXT("TİKİNTİ"), TEXT("İNŞA") },
	{ TEXT("Cost: {0}"), TEXT("Qiymət: {0}"), TEXT("Maliyet: {0}") },
	{ TEXT("1-8 choose     B close"), TEXT("1-8 seç     B bağla"), TEXT("1-8 seç     B kapat") },
	{ TEXT("Left mouse: place {0}     R: turn     B: cancel"), TEXT("Sol düymə: {0} qoy     R: çevir     B: ləğv et"), TEXT("Sol tık: {0} yerleştir     R: çevir     B: iptal") },
	{ TEXT("Aim at open ground nearby"), TEXT("Yaxındakı boş yerə nişan al"), TEXT("Yakındaki boş zemine nişan al") },
	{ TEXT("Not enough materials"), TEXT("Material çatmır"), TEXT("Malzeme yetersiz") },
	{ TEXT("Logger"), TEXT("Odunçu maşını"), TEXT("Oduncu makinesi") },
	{ TEXT("Cuts Wood from firs within 25 m."), TEXT("25 m məsafədəki küknarlardan Odun kəsir."), TEXT("25 m içindeki köknarlardan Odun keser.") },
	{ TEXT("Sawmill"), TEXT("Mişar dəzgahı"), TEXT("Hızar") },
	{ TEXT("Turns 2 Wood into 1 Plank."), TEXT("2 Odundan 1 Taxta düzəldir."), TEXT("2 Odundan 1 Tahta yapar.") },
	{ TEXT("Courier depot"), TEXT("Kuryer anbarı"), TEXT("Kurye deposu") },
	{ TEXT("Sells everything it receives."), TEXT("Ona gələn hər şeyi satır."), TEXT("Kendisine gelen her şeyi satar.") },
	{ TEXT("Quarry rig"), TEXT("Daş qazma qurğusu"), TEXT("Taş ocağı makinesi") },
	{ TEXT("Breaks Stone from grey rocks within 25 m."), TEXT("25 m məsafədəki boz qayalardan Daş çıxarır."), TEXT("25 m içindeki gri kayalardan Taş çıkarır.") },
	{ TEXT("Ore rig"), TEXT("Filiz qurğusu"), TEXT("Cevher makinesi") },
	{ TEXT("Digs Iron Ore from red boulders within 25 m."), TEXT("25 m məsafədəki qırmızı qayalardan Dəmir filizi çıxarır."), TEXT("25 m içindeki kızıl kayalardan Demir cevheri çıkarır.") },
	{ TEXT("Stone cutter"), TEXT("Daş kəsən"), TEXT("Taş kesici") },
	{ TEXT("Turns 2 Stone into 1 Stone Brick."), TEXT("2 Daşdan 1 Daş kərpic düzəldir."), TEXT("2 Taştan 1 Taş tuğla yapar.") },
	{ TEXT("Forge"), TEXT("Dəmirçi ocağı"), TEXT("Demirci ocağı") },
	{ TEXT("Turns 2 Iron Ore and 1 Wood into 1 Iron Fitting."), TEXT("2 Dəmir filizi və 1 Odundan 1 Dəmir bərkidici düzəldir."), TEXT("2 Demir cevheri ve 1 Odundan 1 Demir bağlantı yapar.") },
	{ TEXT("Storage crate"), TEXT("Anbar yeşiyi"), TEXT("Depolama sandığı") },
	{ TEXT("Keeps up to 200 of each item that machines send it."), TEXT("Maşınların göndərdiyi hər maldan 200-ə qədər saxlayır."), TEXT("Makinelerin gönderdiği her maldan 200 adede kadar saklar.") },
	{ TEXT("Working"), TEXT("İşləyir"), TEXT("Çalışıyor") },
	{ TEXT("Nothing to harvest in range: build it closer"), TEXT("Yaxında yığılası heç nə yoxdur: daha yaxına tik"), TEXT("Menzilde toplanacak bir şey yok: daha yakına kur") },
	{ TEXT("Waiting for materials"), TEXT("Material gözləyir"), TEXT("Malzeme bekliyor") },
	{ TEXT("Output full: take it, or build a machine that uses it within 9 m"), TEXT("Çıxış doludur: götür və ya 9 m yaxınına onu işlədən maşın tik"), TEXT("Çıkış dolu: al ya da 9 m içine onu kullanan bir makine kur") },
	{ TEXT("Sold so far: {0} marks"), TEXT("İndiyədək satılıb: {0} marka"), TEXT("Şimdiye kadar satılan: {0} mark") },
	{ TEXT("Sends to: {0}"), TEXT("Göndərir: {0}"), TEXT("Gönderiyor: {0}") },
	{ TEXT("Inside: {0}"), TEXT("İçində: {0}"), TEXT("İçinde: {0}") },
	{ TEXT("Output: {0}"), TEXT("Çıxış: {0}"), TEXT("Çıkış: {0}") },
	{ TEXT("[1]  Take the output"), TEXT("[1]  Çıxışı götür"), TEXT("[1]  Çıkışı al") },
	{ TEXT("[2]  Put in materials from the pack"), TEXT("[2]  Çantadan material qoy"), TEXT("[2]  Çantadan malzeme koy") },
	{ TEXT("[3]  Dismantle (gives the cost back)"), TEXT("[3]  Sök (qiyməti geri qaytarır)"), TEXT("[3]  Sök (maliyeti geri verir)") },
	// Settings
	{ TEXT("SETTINGS"), TEXT("AYARLAR"), TEXT("AYARLAR") },
	{ TEXT("Up / Down select     Left / Right change     Esc close"), TEXT("Yuxarı / Aşağı seç     Sol / Sağ dəyiş     Esc bağla"), TEXT("Yukarı / Aşağı seç     Sol / Sağ değiştir     Esc kapat") },
	{ TEXT("DISPLAY"), TEXT("EKRAN"), TEXT("EKRAN") },
	{ TEXT("Window mode"), TEXT("Pəncərə rejimi"), TEXT("Pencere modu") },
	{ TEXT("Fullscreen"), TEXT("Tam ekran"), TEXT("Tam ekran") },
	{ TEXT("Borderless"), TEXT("Çərçivəsiz"), TEXT("Çerçevesiz") },
	{ TEXT("Windowed"), TEXT("Pəncərədə"), TEXT("Pencereli") },
	{ TEXT("Resolution"), TEXT("Ölçü"), TEXT("Çözünürlük") },
	{ TEXT("Resolution scale"), TEXT("Render miqyası"), TEXT("Çözünürlük ölçeği") },
	{ TEXT("FPS limit"), TEXT("FPS limiti"), TEXT("FPS sınırı") },
	{ TEXT("Unlimited"), TEXT("Limitsiz"), TEXT("Sınırsız") },
	{ TEXT("VSync (lock to monitor Hz)"), TEXT("VSync (monitorun Hz-inə bağla)"), TEXT("VSync (monitör Hz'ine kilitle)") },
	{ TEXT("Show FPS"), TEXT("FPS göstər"), TEXT("FPS göster") },
	{ TEXT("On"), TEXT("Açıq"), TEXT("Açık") },
	{ TEXT("Off"), TEXT("Bağlı"), TEXT("Kapalı") },
	{ TEXT("GRAPHICS"), TEXT("QRAFİKA"), TEXT("GRAFİK") },
	{ TEXT("Preset"), TEXT("Hazır ayar"), TEXT("Hazır ayar") },
	{ TEXT("Low"), TEXT("Aşağı"), TEXT("Düşük") },
	{ TEXT("Medium"), TEXT("Orta"), TEXT("Orta") },
	{ TEXT("High"), TEXT("Yüksək"), TEXT("Yüksek") },
	{ TEXT("Epic"), TEXT("Epik"), TEXT("Epik") },
	{ TEXT("Cinematic"), TEXT("Kino"), TEXT("Sinematik") },
	{ TEXT("Adaptive resolution"), TEXT("Uyğunlaşan dəqiqlik"), TEXT("Uyarlanan çözünürlük") },
	{ TEXT("Fit to this computer"), TEXT("Bu kompüterə uyğunlaşdır"), TEXT("Bu bilgisayara uyarla") },
	{ TEXT("Custom"), TEXT("Fərdi"), TEXT("Özel") },
	{ TEXT("View distance"), TEXT("Görmə məsafəsi"), TEXT("Görüş mesafesi") },
	{ TEXT("Shadows"), TEXT("Kölgələr"), TEXT("Gölgeler") },
	{ TEXT("Global illumination"), TEXT("Qlobal işıqlandırma"), TEXT("Global aydınlatma") },
	{ TEXT("Reflections"), TEXT("Səth əksləri"), TEXT("Yansımalar") },
	{ TEXT("Anti-aliasing"), TEXT("Hamarlama"), TEXT("Kenar yumuşatma") },
	{ TEXT("Textures"), TEXT("Teksturlar"), TEXT("Dokular") },
	{ TEXT("Effects"), TEXT("Effektlər"), TEXT("Efektler") },
	{ TEXT("Post-processing"), TEXT("Son emal"), TEXT("Son işleme") },
	{ TEXT("Foliage"), TEXT("Bitki örtüyü"), TEXT("Bitki örtüsü") },
	{ TEXT("Shading"), TEXT("Kölgələndirmə"), TEXT("Gölgelendirme") },
	{ TEXT("GAME"), TEXT("OYUN"), TEXT("OYUN") },
	{ TEXT("Language"), TEXT("Dil"), TEXT("Dil") },
	{ TEXT("Mouse sensitivity"), TEXT("Siçan həssaslığı"), TEXT("Fare hassasiyeti") },
	{ TEXT("Field of view"), TEXT("Baxış bucağı"), TEXT("Görüş açısı") },
	{ TEXT("Head bob"), TEXT("Baş yırğalanması"), TEXT("Kafa sallanması") },
	{ TEXT("Volume"), TEXT("Səs"), TEXT("Ses") },
	{ TEXT("Quit to desktop"), TEXT("Oyundan çıx"), TEXT("Oyundan çık") },
	{ TEXT("press right arrow"), TEXT("sağ oxu bas"), TEXT("sağ oka bas") },
	// Story: objectives and the notes that come with them
	{ TEXT("Chop 10 Wood (left mouse, axe)"), TEXT("10 Odun kəs (sol düymə, balta)"), TEXT("10 Odun kes (sol tık, balta)") },
	{ TEXT("Craft 4 Planks (Tab: craft by hand, or use the workbench)"), TEXT("4 Taxta hazırla (Tab: əl ilə kraft, ya da dəzgahda)"), TEXT("4 Tahta üret (Tab: elle üretim, ya da tezgahta)") },
	{ TEXT("Sell goods at the supply crate: reach 30 marks"), TEXT("Təchizat yeşiyində mal sat: 30 markaya çat"), TEXT("İkmal sandığında mal sat: 30 marka ulaş") },
	{ TEXT("Mine 8 Stone and 6 Iron Ore (Q switches to the pickaxe)"), TEXT("8 Daş və 6 Dəmir filizi çıxar (Q külüngə keçir)"), TEXT("8 Taş ve 6 Demir cevheri çıkar (Q kazmaya geçer)") },
	{ TEXT("Craft Beacon Parts (Tab, or the workbench)"), TEXT("Mayak hissələri hazırla (Tab, ya da dəzgah)"), TEXT("Fener parçaları üret (Tab, ya da tezgah)") },
	{ TEXT("Repair the beacon (Beacon Parts + 60 marks for a power cell)"), TEXT("Mayakı təmir et (Mayak hissələri + enerji elementi üçün 60 marka)"), TEXT("Feneri onar (Fener parçaları + güç hücresi için 60 mark)") },
	{ TEXT("Chapter 0 complete. Automate: build (B) a Logger, a Sawmill and a Depot close together."), TEXT("Fəsil 0 bitdi. Avtomatlaşdır: Odunçu, Mişar və Anbarı bir-birinə yaxın tik (B)."), TEXT("Bölüm 0 bitti. Otomatikleştir: Oduncu, Hızar ve Depoyu birbirine yakın kur (B).") },
	{ TEXT("[Dead radio. Static.]\nNote to self: the relay beacon at camp is dead and Lowmark is three days' walk.\nNo one is coming. Start with what the forest gives. Wood first."),
	  TEXT("[Ölü radio. Xışıltı.]\nÖzümə qeyd: düşərgədəki rele mayakı sönüb, Lowmark isə üç günlük yoldur.\nHeç kim gəlmir. Meşənin verdiyi ilə başla. İlk iş odun toplamaqdır."),
	  TEXT("[Ölü telsiz. Parazit.]\nKendime not: kamptaki röle feneri ölü ve Lowmark üç günlük yürüyüş.\nKimse gelmiyor. Ormanın verdiğiyle başla. Önce odun.") },
	{ TEXT("Note to self: the old Wildworks crew left a workbench under the firs.\nForty years of rain and it still stands. Cut the logs into planks."),
	  TEXT("Özümə qeyd: köhnə Wildworks briqadası küknarların altında bir dəzgah qoyub gedib.\nQırx ilin yağışından sonra hələ də ayaqdadır. Kötükləri taxtaya çevir."),
	  TEXT("Kendime not: eski Wildworks ekibi köknarların altında bir tezgah bırakmış.\nKırk yıllık yağmurdan sonra hâlâ ayakta. Kütükleri tahtaya çevir.") },
	{ TEXT("Note to self: Lowmark's courier drone still checks this crate at dusk.\nWhat I leave in it, they pay for in marks. Raw logs are worth almost nothing. Planks are better."),
	  TEXT("Özümə qeyd: Lowmarkın kuryer dronu hələ də axşamüstü bu yeşiyi yoxlayır.\nİçinə nə qoysam, pulunu marka ilə ödəyirlər. Xam odun demək olar heç nədir. Taxta daha yaxşıdır."),
	  TEXT("Kendime not: Lowmark'ın kurye dronu hâlâ akşamüstü bu sandığı kontrol ediyor.\nİçine ne bırakırsam, karşılığını mark olarak ödüyorlar. Ham odun neredeyse hiçbir şey etmez. Tahta daha iyi.") },
	{ TEXT("Note to self: the beacon housing is cracked and its fittings are rust.\nGrey rock for the base. The red boulders up the slope carry iron."),
	  TEXT("Özümə qeyd: mayakın gövdəsi çatlayıb, bərkidiciləri paslanıb.\nÖzül üçün boz daş. Yamacdakı qırmızı qayalarda dəmir var."),
	  TEXT("Kendime not: fenerin gövdesi çatlamış, bağlantıları pas tutmuş.\nTemel için gri kaya. Yamaçtaki kızıl kayalarda demir var.") },
	{ TEXT("Note to self: bricks for the base, fittings for the mast, planks to brace it.\nAll by hand. There has to be a better way than this."),
	  TEXT("Özümə qeyd: özül üçün kərpic, dirək üçün bərkidici, dayaq üçün taxta.\nHamısı əl ilə. Bundan yaxşı bir yol olmalıdır."),
	  TEXT("Kendime not: temel için tuğla, direk için bağlantı, destek için tahta.\nHepsi elle. Bundan daha iyi bir yol olmalı.") },
	{ TEXT("Note to self: parts are ready. Lowmark sells power cells: 60 marks.\nFit it, switch it on, and find out if anyone still listens on the Wildworks band."),
	  TEXT("Özümə qeyd: hissələr hazırdır. Lowmark enerji elementi satır: 60 marka.\nYerinə tax, yandır və gör Wildworks dalğasında hələ dinləyən varmı."),
	  TEXT("Kendime not: parçalar hazır. Lowmark güç hücresi satıyor: 60 mark.\nTak, çalıştır ve Wildworks bandını hâlâ dinleyen var mı öğren.") },
	{ TEXT("ADA (Lowmark dispatch): ...is that the forest beacon? That band has been silent for forty years.\nWhoever you are: there are machines sleeping under that hill. Tenders. The old crew built them to work.\nWake one, and you will never swing that axe alone again."),
	  TEXT("ADA (Lowmark dispetçeri): ...bu meşə mayakıdır? O dalğa qırx ildir susurdu.\nKim olursan ol: o təpənin altında maşınlar yatır. Tenderlər. Köhnə briqada onları işləmək üçün düzəldib.\nBirini oyat, və o baltanı bir daha tək yelləməyəcəksən."),
	  TEXT("ADA (Lowmark merkezi): ...bu orman feneri mi? O bant kırk yıldır sessizdi.\nKim olursan ol: o tepenin altında uyuyan makineler var. Tender'lar. Eski ekip onları çalışsınlar diye yaptı.\nBirini uyandır, o baltayı bir daha tek başına sallamazsın.") },
};

static const FWWTextRow* Find(const TCHAR* English)
{
	static const TMap<FString, const FWWTextRow*> Map = []
	{
		TMap<FString, const FWWTextRow*> M;
		for (const FWWTextRow& R : Rows) M.Add(R.En, &R);
		return M;
	}();
	const FWWTextRow* const* R = Map.Find(English);
	return R ? *R : nullptr;
}

bool WWHasText(const TCHAR* English) { return Find(English) != nullptr; }

FString WWT(const TCHAR* English)
{
	const int32 Language = UWWUserSettings::Get()->Language;
	const FWWTextRow* R = Language ? Find(English) : nullptr;
	return R ? (Language == 1 ? R->Az : R->Tr) : English;
}
