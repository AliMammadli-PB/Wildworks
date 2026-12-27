// What may be built, and what has to be learned first: the board on the wall of the player's house (GenesisLearn.h).
#include "GenesisLearn.h"
#include "GenesisSignal.h"
#include "GenesisPaint.h"
#include "GenesisWare.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))
#define SAY(A,E,T) TEXT(A),TEXT(E),TEXT(T)

namespace WWLore
{
	// One topic to a line: Tools/learn_check.py reads them here. First: what is learned before it. Hand: what is handed in at the board. Opens: what may be built with it, each
	// thing of the catalog in one topic. Finds: the beds it makes known, which the ring and the compass show from then on. Every age but the last begins with one. Deed: what has to stand or to be made as well; with an exclamation mark by machines. "Age3": the great step into that age;
	// from the Copper Age on it is open only when all the topics of its age are learned.
	struct FRow {const char* Id;int32 Era;const char* First;const char* Hand;const char* Opens;const char* Finds;const char* Deed;const TCHAR *Az,*En,*Turk,*SaysAz,*SaysEn,*SaysTurk;};
	const FRow Rows[]={
		{"Camp",1,"","","Campfire Torch Bench Chest Bed","","",SAY("İlk axşam","The first evening","İlk akşam"),SAY("Başının üstündə dam var. Bunları onsuz da bilirsən.","You have a roof over your head. These you know already.","Başının üstünde bir çatı var. Bunları zaten biliyorsun.")},
		{"Hunt",1,"Camp","6*Rope 12*Branch","Trap FishTrap SaltRack","","",SAY("Tələ və qurutma","Traps and drying","Tuzak ve kurutma"),SAY("Ac qarınla heç nə öyrənilmir. İpi gətir, tələ qurmağı göstərim.","Nobody learns on an empty stomach. Bring the rope and I will show you a trap.","Aç karnına bir şey öğrenilmez. İpi getir, tuzak kurmayı göstereyim.")},
		{"Kiln",1,"Camp","15*Stone 5*Clay","Kiln ClayLamp","","Pick*1",SAY("Daş və gil","Stone and clay","Taş ve kil"),SAY("Od gili daşa, filizi metala çevirir. Külüngü düzəlt, gili dərədən qaz.","Fire turns clay to stone and ore to metal. Make the pickaxe, dig the clay by the stream.","Ateş kili taşa, cevheri metale çevirir. Kazmayı yap, kili dereden kaz.")},
		{"Walls",1,"Camp","20*Plank 10*Stone","Base Floor Wall Window Door","","",SAY("Divar və döşəmə","Walls and floors","Duvar ve zemin"),SAY("Anbar, emalatxana, qonaq otağı: hamısı bir neçə taxtadan başlayır.","A store, a workshop, a room for a guest: they all begin with a few planks.","Depo, atölye, misafir odası: hepsi birkaç tahtayla başlar.")},
		{"Roof",1,"Walls","16*Plank 4*Rope","Roof RoofSlope RoofPeak Stairs","","",SAY("Dam və pilləkən","Roofs and stairs","Çatı ve merdiven"),SAY("Divarın üstünü açıq qoyma. Burada yağış xəbər vermədən gəlir.","Do not leave the walls open above. The rain here comes without a word.","Duvarların üstünü açık bırakma. Burada yağmur haber vermeden gelir.")},
		{"Age2",1,"","40*Wood 40*Stone 10*Clay","","","",SAY("","",""),SAY("Daş dövrünü daşla bağlayırıq. Bundan sonra metal var.","We close the Stone Age with stone. After this there is metal.","Taş Devri'ni taşla kapatıyoruz. Bundan sonra metal var.")},
		{"CopperBed",2,"Kiln","6*Rope 10*Wood","","CopperOre","",SAY("Mis yatağı","The copper bed","Bakır yatağı"),SAY("Yaşıl daş misdir. Yerini göstərərəm: böyüklərə dəymə, kənardakı kiçik daşları külünglə sındır.","Green stone is copper. I will show you where: leave the big ones, break the small ones at the edge.","Yeşil taş bakırdır. Yerini gösteririm: büyükleri bırak, kenardaki küçük taşları kazmayla kır.")},
		{"Burner",2,"CopperBed","6*Copper 10*Stone 4*Clay","Burner Pole Wire","","",SAY("İlk elektrik","The first electricity","İlk elektrik"),SAY("Odun yanır, mis cərəyanı aparır. İlk işıq buradan başlayır.","Wood burns, copper carries the current. The first light begins here.","Odun yanar, bakır akımı taşır. İlk ışık burada başlar.")},
		{"Miner",2,"Burner","12*CopperOre 4*Copper 4*Rope","Miner","","Burner*1",SAY("Avtomatlaşdırma: mədən","Automation: the miner","Otomasyon: maden"),SAY("Külüng yorulur, mədən yorulmur. Əvvəl generatoru işə sal.","A pickaxe tires, a miner does not. Get the generator going first.","Kazma yorulur, maden yorulmaz. Önce jeneratörü çalıştır.")},
		{"Belt",2,"Miner","10*Plank 6*Rope","Belt","","Miner*1",SAY("Avtomatlaşdırma: konveyer","Automation: the belt","Otomasyon: bant"),SAY("Filizi belində daşıma. Qoy yol özü daşısın.","Do not carry the ore on your back. Let the road carry it.","Cevheri sırtında taşıma. Bırak yol kendisi taşısın.")},
		{"Solar",2,"Burner","10*Copper 6*Clay 2*Cable","Solar","","Burner*1",SAY("Günəş paneli","The solar panel","Güneş paneli"),SAY("Odda bişmiş mis işığı cərəyana çevirir. Gündüz işləyir, gecə yatır.","Copper baked in fire turns light into current. It works by day and sleeps at night.","Ateşte pişen bakır ışığı akıma çevirir. Gündüz çalışır, gece uyur.")},
		{"Wind",2,"Solar","12*Copper 4*Cable 20*Stone","Windmill","","",SAY("Külək generatoru","The wind turbine","Rüzgâr türbini"),SAY("Gün batanda da külək əsir. Pərlərə çox mis gedəcək.","The wind blows after sunset too. The blades will take a lot of copper.","Güneş batınca da rüzgâr eser. Kanatlara çok bakır gidecek.")},
		{"Age3",2,"","100*CopperOre 20*Copper 6*Cable","","","",SAY("","",""),SAY("Yüz filizi əllə qazma, qoy mədən qazsın. Bu dövrün dərsi budur.","Do not dig a hundred ores by hand, let the miner do it. That is the lesson of this age.","Yüz cevheri elle kazma, bırak maden kazsın. Bu çağın dersi budur.")},
		{"IronBed",3,"Miner","10*Copper 6*Rope","","IronOre","",SAY("Dəmir yatağı","The iron bed","Demir yatağı"),SAY("Paslı daş dəmirdir. Mis yumşaqdır, bu isə maşın saxlayar.","Rusty stone is iron. Copper is soft, this one holds a machine together.","Paslı taş demirdir. Bakır yumuşaktır, bu ise makine taşır.")},
		{"Smelt",3,"IronBed","8*Ingot 20*Stone 10*Clay","Smelter","","",SAY("Əritmə sobası","The smelter","Dökümcü"),SAY("Odun sobası bir külçə verənə qədər bu soba onunu tökür.","While the kiln makes one bar, this one pours ten.","Ocak bir külçe verene kadar bu, on tanesini döker.")},
		{"Press",3,"Smelt","8*Plate 1*Gear","Press","Salt","Smelter*1",SAY("Pres","The press","Pres"),SAY("Lövhəni çəkiclə döymək bəsdir. Ağırlıq özü döysün.","Enough of beating plates with a hammer. Let the weight do it.","Levhayı çekiçle dövmek yeter. Ağırlık kendisi dövsün.")},
		{"Cells",3,"Press","12*Salt 10*Copper 20*Plate","BatteryH Battery","","Press*1",SAY("Batareya","Batteries","Batarya"),SAY("Duzlu suda iki metal cərəyanı saxlayır. Gecə üçün lazım olacaq.","Two metals in salt water keep the current. You will want it at night.","Tuzlu suda iki metal akımı saklar. Gece lazım olacak.")},
		{"Age4",3,"","100*Plate 10*Gear 10*Cable","","","",SAY("","",""),SAY("Yüz lövhə bir fabrikdir. Zəncirin dayanmasın.","A hundred plates are a factory. Keep the chain running.","Yüz levha bir fabrikadır. Zincirin durmasın.")},
		{"CoalBed",4,"Press","10*Plate 6*Rope","","Coal","",SAY("Kömür yatağı","The coal bed","Kömür yatağı"),SAY("Qara daş yanır, odun daşımağa ehtiyac qalmır. Mədəni birbaşa üstünə qur.","Black stone burns, and there is no more wood to carry. Set the miner right on it.","Kara taş yanar, odun taşımaya gerek kalmaz. Madeni doğrudan üstüne kur.")},
		{"Water",4,"Press","10*Copper 20*Plate 3*Gear","Pump Pipe","","",SAY("Nasos və boru","Pumps and pipes","Pompa ve boru"),SAY("Buxar üçün su lazımdır, su isə yoxuşa özü qalxmır.","Steam wants water, and water does not climb a hill by itself.","Buhar için su gerek, su da yokuşu kendisi çıkmaz.")},
		{"Coal",4,"Water CoalBed","40*Coal 20*Plate","CoalGen","","Pump*1",SAY("Kömür generatoru","The coal plant","Kömür santrali"),SAY("Bir kömür generatoru on iki odun generatoru deməkdir. Suyunu əvvəldən hazırla.","One coal plant is worth twelve wood generators. Have its water ready.","Bir kömür santrali on iki odun jeneratörü demektir. Suyunu önceden hazırla.")},
		{"Bio",4,"Press","10*Biomass 20*Wood 10*Plate","Forester Bio","","",SAY("Meşə və biokütlə","Forest and biomass","Orman ve biyokütle"),SAY("Meşədən götürdüyünü meşəyə qaytarsan, o da işləyər, sən də.","Give back to the forest what you take, and it will work for you.","Ormandan aldığını ormana geri verirsen o da çalışır, sen de.")},
		{"Deck",4,"Walls","12*Concrete 6*Plate","Platform Ramp","","",SAY("Beton meydança","The concrete deck","Beton zemin"),SAY("Torpaq əyridir, maşın düz yer sevir. Daşdan beton hazırla.","The ground is crooked and machines like it level. Make concrete from stone.","Toprak eğri, makine düz yer sever. Taştan beton yap.")},
		{"Sort",4,"Belt","30*Plate 6*Gear","Belt2 Splitter Merger Container","","",SAY("Yükün bölünməsi","Sharing the load","Yükü bölüştürme"),SAY("Bir yol iki maşını doydurmur. Yolu böl, birləşdir, sürətləndir.","One road does not feed two machines. Split it, join it, make it faster.","Bir yol iki makineyi doyurmaz. Yolu böl, birleştir, hızlandır.")},
		{"Age5",4,"","100*Coal 100*Plate 20*Concrete","","","",SAY("","",""),SAY("Kömür, dəmir, beton. Bundan şəhər də tikilir, fabrik də.","Coal, iron, concrete. Cities are built of this, and factories.","Kömür, demir, beton. Şehir de bundan kurulur, fabrika da.")},
		{"Make",5,"Press","30*Plate 10*Gear 10*Cable","Assembler","","",SAY("Yığım maşını","The assembler","Montaj makinesi"),SAY("Əlin bir dişli yığana qədər o, beşini yığır və şikayət etmir.","While your hands make one gear it makes five, and does not complain.","Elin bir dişli yapana kadar o beş tane yapar, şikâyet de etmez.")},
		{"Light",5,"Burner","12*Cable 12*Plate","Lamp Socket Switch","","",SAY("İşıq və açar","Lights and switches","Işık ve anahtar"),SAY("Gecə də işləmək istəyirsənsə, qaranlığı söndürmək lazımdır.","If you want to work at night, the dark has to be switched off.","Gece de çalışmak istiyorsan karanlığı söndürmen gerek.")},
		{"Grid",5,"Light","30*Cable 20*Plate 10*Concrete","Tower","","Lamp*1",SAY("Yüksək gərginlik","High voltage","Yüksek gerilim"),SAY("Uzaq yatağa cərəyan uzaq yolla gedir. Dirəyi hündür olmalıdır.","A far bed needs a far line, and the line needs a high tower.","Uzak yatağa akım uzun yoldan gider. Direği yüksek olmalı.")},
		{"Sieve",5,"Sort","20*Plate 6*Gear 10*Cable","Sorter","","",SAY("Süzgəc","The filter splitter","Filtreli ayırıcı"),SAY("Hər şey bir yolla gəlsə də, hərəsi öz sandığına düşməlidir.","All things may come down one road, and each still has to find its own chest.","Her şey tek yoldan gelse de her biri kendi sandığına düşmeli.")},
		{"Tanks",5,"Water","30*Plate 4*Motor","Tank Booster","","",SAY("Çən və təzyiq","Tanks and pressure","Tank ve basınç"),SAY("Suyu yığ ki, nasos dayananda da axsın.","Store the water, so that it still runs when the pump stops.","Suyu biriktir ki pompa durunca da aksın.")},
		{"SandBed",5,"Water","10*Concrete 6*Cable","","Sand","",SAY("Qum yatağı","The sand pit","Kum ocağı"),SAY("Şüşə qumdan başlayır. Qum vadidə yoxdur, onu kənarda axtar.","Glass begins as sand. There is none in the vale, look for it outside.","Cam kumla başlar. Vadide kum yok, onu dışarıda ara.")},
		{"Glass",5,"SandBed","12*Glass 10*Berry","Greenhouse","","",SAY("İstixana","The greenhouse","Sera"),SAY("Şüşənin altında qış yoxdur. Toxum üçün giləmeyvə də gətir.","There is no winter under glass. Bring berries too, for the seeds.","Camın altında kış yoktur. Tohum için böğürtlen de getir.")},
		{"Ropes",5,"Make","6*Motor 40*Cable 20*Plate","CableTower Ropeway","","Motor*10!",SAY("Kanat yolu","The cable way","Teleferik"),SAY("Dərənin üstündən yol çəkmək olmur, kanat çəkmək olur.","There is no road over the gorge, but there can be a cable.","Vadinin üstünden yol geçmez, halat geçer.")},
		{"Trucks",5,"Make","6*Motor 40*Plank 20*Concrete","TruckStop","","Motor*10!",SAY("Yük maşını","Trucks","Kamyon"),SAY("Uzaq yatağın filizi gələndə qapını geniş aç.","When the ore of the far bed comes, open the gate wide.","Uzak yatağın cevheri gelince kapıyı geniş aç.")},
		{"Age6",5,"","100*Cable 50*Gear 30*Motor","","","",SAY("","",""),SAY("Yüz kabel, əlli dişli, otuz mühərrik. Bunu ancaq fabrik gətirə bilər.","A hundred cables, fifty gears, thirty motors. Only a factory can bring that.","Yüz kablo, elli dişli, otuz motor. Bunu ancak bir fabrika getirebilir.")},
		{"OilBed",6,"Make","20*Plate 4*Motor","","Oil Sulfur","",SAY("Neft və kükürd","Oil and sulfur","Petrol ve kükürt"),SAY("Neft yerin altından özü sızır, kükürd isə sarı daşın içindədir. İkisinin də yerini göstərərəm.","Oil seeps up by itself, and sulfur sits in yellow stone. I will show you where both are.","Petrol kendisi sızar, kükürt ise sarı taşın içindedir. İkisinin de yerini gösteririm.")},
		{"Oil",6,"OilBed","40*Plate 6*Motor","OilRig","","",SAY("Neft quyusu","The oil well","Petrol kuyusu"),SAY("Torpaq qara tər tökən yerdə qaz. Dərin qaz.","Dig where the ground sweats black. Dig deep.","Toprağın siyah terlediği yerde kaz. Derin kaz.")},
		{"Refine",6,"Make","40*Plate 6*Motor 10*Concrete","Refinery","","",SAY("Neft emalı","The refinery","Rafineri"),SAY("Neftdən plastik də çıxır, yanacaq da. Neftin yoxdursa, kömür də yarayır.","Oil gives plastic and fuel. Where there is no oil, coal will do.","Petrolden plastik de çıkar, yakıt da. Petrolün yoksa kömür de olur.")},
		{"Fuel",6,"Refine","40*Plastic 20*Gear","FuelGen","","Refinery*1",SAY("Yanacaq generatoru","The fuel plant","Yakıt jeneratörü"),SAY("Bir generator bütün vadini işıqlandırar. Ona emal olunmuş yanacaq ver.","One generator lights the whole valley. Feed it refined fuel.","Bir jeneratör bütün vadiyi aydınlatır. Ona işlenmiş yakıt ver.")},
		{"Sulfur",6,"Cells OilBed","20*Sulfur 4*Glass 20*Cable","BatteryS","","",SAY("Kükürdlü batareya","The sulfur battery","Kükürtlü batarya"),SAY("Kükürd pis iyli, amma yaddaşlıdır: cərəyanı uzun saxlayır.","Sulfur smells bad and has a long memory: it holds current well.","Kükürt kötü kokar ama hafızası iyidir: akımı uzun tutar.")},
		{"Age7",6,"","150*Plastic 100*Plate 30*Motor","","","",SAY("","",""),SAY("Plastik olmasa, düşünən maşın da olmaz. Yüz əlli ədəd say.","Without plastic no machine will ever think. Count out a hundred and fifty.","Plastik olmadan düşünen makine de olmaz. Yüz elli tane say.")},
		{"Rush",7,"Sort","40*Plastic 10*Motor 40*Plate","Belt3","","",SAY("Ekspres konveyer","The express belt","Ekspres bant"),SAY("Maşınlar gözləyirsə, günah yoldadır.","If the machines are waiting, the road is to blame.","Makineler bekliyorsa suç yoldadır.")},
		{"QuartzBed",7,"Make","20*Plastic 4*Motor","","Quartz Titanium","",SAY("Kvars və titan","Quartz and titanium","Kuvars ve titan"),SAY("Kvarsdan silisium çıxır, kömürsüz. Yol uzaqdır, isti geyin.","Quartz gives silicon without coal. The way is long, dress warmly.","Kuvars kömürsüz silisyum verir. Yol uzun, sıkı giyin.")},
		{"Drones",7,"Make QuartzBed","20*Circuit 10*Motor 40*Plastic","DronePort Air","","Circuit*50!",SAY("Dronlar","Drones","Dronlar"),SAY("Yol da, dirək də lazım deyil. Göy boşdur.","No road, no towers. The sky is empty.","Ne yol gerek ne direk. Gökyüzü boş.")},
		{"Age8",7,"","100*Silicon 50*Circuit 20*Computer","","","",SAY("","",""),SAY("İyirmi kompüter bir-birini eşidəndə bir şey oyanır.","When twenty computers listen to each other, something wakes.","Yirmi bilgisayar birbirini duyunca bir şey uyanır.")},
		{"Mind",8,"Make","10*Computer 20*NeuralChip","Server","","",SAY("Server","The server rack","Sunucu"),SAY("Mən ancaq lövhəyəm. O isə öyrənəcək.","I am only a board. That one will learn.","Ben sadece bir panoyum. O ise öğrenecek.")},
		{"Gift",8,"","","Fusion Synth","","",SAY("GENESIS-in cizgiləri","What GENESIS draws","GENESIS'in çizimleri"),SAY("Bunları mən çəkə bilmirəm. GENESIS oyananda özü çəkəcək.","These I cannot draw. GENESIS will, once it is awake.","Bunları ben çizemem. GENESIS uyanınca kendisi çizecek.")},
	};
	const UGenesisSession::FGXGoal Board={"learn.Board",1,false,SAY("Evindəki öyrənmə lövhəsinə get, E: aç. Yeni hər şey orada öyrənilir","Go to the learning board in your house, E: open it. All that is new is learned there","Evindeki öğrenme panosuna git, E: aç. Yeni olan her şey orada öğrenilir")};
	const UGenesisSession::FGXGoal House={"learn.House",1,false,SAY("B: evini yenidən tik. Öyrənmə lövhəsi onun divarındadır","B: build your house again. The learning board hangs on its wall","B: evini yeniden kur. Öğrenme panosu onun duvarında")};
	TArray<FWWStack> Stacks(const char* Of)
	{
		TArray<FWWStack> Out;
		TArray<FString> Each;
		FString(ANSI_TO_TCHAR(Of)).ParseIntoArrayWS(Each);
		for (const FString& One:Each) if (FString N,K;One.Split(TEXT("*"),&N,&K)) {auto& T=Out.AddDefaulted_GetRef();T.Item=FName(*K);T.Count=FCString::Atoi(*N);}
		return Out;
	}
	TArray<FName> Names(const char* Of)
	{
		TArray<FName> Out;
		TArray<FString> Each;
		FString(ANSI_TO_TCHAR(Of)).ParseIntoArrayWS(Each);
		for (const FString& One:Each) Out.Add(FName(*One));
		return Out;
	}
	// What is drawn and clicked. Cards stand from Cards on, rows of what is handed in from Rows on and, for the great step, from Steps on.
	enum : int32 {Tabs=10,Cards=100,Hands=200,GiveAll=210,PinIt=211,Steps=300,StepAll=310,StepCard=320,Shut=400};
	constexpr float Top=110,High=860;
	struct FSpan
	{
		float L,Wd,Of,A,A1,M,M1,B,B1;
		explicit FSpan(float W)
		{
			Wd=FMath::Min(1700.f,W-60);L=(W-Wd)/2;Of=Wd/1700; // the three columns of the window's picture, as in the pack (GenesisCraft.cpp)
			A=L+26*Of;A1=L+470*Of;M=L+514*Of;M1=L+1062*Of;B=L+1106*Of;B1=L+1670*Of;
		}
	};
	constexpr double Half=56,Up=42; // of the board on the wall, cm
}

// ---- the topics
const TArray<FGXLearn::FTopic>& FGXLearn::Topics()
{
	using namespace WWLore;
	static const TArray<FTopic> All=[]
	{
		TArray<FTopic> Out;
		for (const auto& R:Rows)
		{
			auto& T=Out.AddDefaulted_GetRef();
			const FString Id1=ANSI_TO_TCHAR(R.Id);
			T.Id=FName(*Id1);T.Mark=FName(*(TEXT("learn.")+Id1));T.Era=R.Era;
			if (Id1.StartsWith(TEXT("Age"))) T.Next=R.Era+1;
			T.First=Names(R.First);T.Hand=Stacks(R.Hand);T.Opens=Names(R.Opens);T.Finds=Names(R.Finds);
			for (const auto& One:T.Hand) T.Lies.Add(FName(*(TEXT("learn.")+Id1+TEXT("/")+One.Item.ToString())));
			if (FString K,N;FString(ANSI_TO_TCHAR(R.Deed)).Split(TEXT("*"),&K,&N)) {T.Deed.Item=FName(*K);T.Deed.Count=FCString::Atoi(*N);T.bAuto=N.EndsWith(TEXT("!"));}
			T.Az=R.Az;T.En=R.En;T.Turk=R.Turk;T.SaysAz=R.SaysAz;T.SaysEn=R.SaysEn;T.SaysTurk=R.SaysTurk;
			T.Goal=T.Next?FGoal{T.Mark,1,false,SAY("Dövrün işləri bitdi. Bunları evindəki lövhəyə gətir (E): yeni dövr açılacaq","The work of this age is done. Bring these to the board in your house (E): the next age will open","Bu çağın işleri bitti. Bunları evindeki panoya getir (E): yeni çağ açılacak")}
				:FGoal{T.Mark,1,false,SAY("Bunları yığ və evindəki öyrənmə lövhəsinə gətir (E)","Gather these and bring them to the learning board in your house (E)","Bunları topla ve evindeki öğrenme panosuna getir (E)")};
		}
		return Out;
	}();
	return All;
}
const FGXLearn::FTopic* FGXLearn::Of(FName Id)
{
	static const TMap<FName,int32> At=[]{TMap<FName,int32> M;for (int32 I=0;I<Topics().Num();I++) {M.Add(Topics()[I].Id,I);M.Add(Topics()[I].Mark,I);}return M;}();
	const int32* I=At.Find(Id);
	return I?&Topics()[*I]:nullptr;
}
const FGXLearn::FTopic* FGXLearn::Opener(FName Kind)
{
	static const TMap<FName,int32> At=[]{TMap<FName,int32> M;for (int32 I=0;I<Topics().Num();I++) for (FName K:Topics()[I].Opens) M.Add(K,I);return M;}();
	const int32* I=At.Find(Kind);
	return I?&Topics()[*I]:nullptr;
}
const FGXLearn::FTopic* FGXLearn::Finder(FName Item)
{
	static const TMap<FName,int32> At=[]{TMap<FName,int32> M;for (int32 I=0;I<Topics().Num();I++) for (FName K:Topics()[I].Finds) M.Add(K,I);return M;}();
	const int32* I=At.Find(Item);
	return I?&Topics()[*I]:nullptr;
}
const FGXLearn::FTopic* FGXLearn::Step(int32 Era) {return Topics().FindByPredicate([Era](const FTopic& T){return T.Next==Era+1;});}

// ---- what is learned
// Whoever is past the second age had his house by an older rule, and is not sent back to it.
bool FGXLearn::Stands() const {return S->HouseAt>=0||S->Era>=2||S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="PlayerHouse";});}
bool FGXLearn::There(const FTopic& T) const {auto Known=[&](FName K){return S->Def(K)!=nullptr;};return T.Next||T.Opens.ContainsByPredicate(Known)||T.Finds.ContainsByPredicate(Known);}
bool FGXLearn::Learned(const FTopic& T) const
{
	if (S->Ample()) return true;
	if (T.Id=="Gift") return S->Age()>UGenesisSave::LastEra;
	if (!There(T)) return true; // a catalog from before it
	if (T.Hand.IsEmpty()) return Stands();
	if (S->Milestones.Contains(T.Mark)) return true;
	// A bed, in a save from before beds were learned: his age is past it, or he knows already what comes after it.
	return !T.Finds.IsEmpty()&&T.Opens.IsEmpty()&&(S->Age()>T.Era||Topics().ContainsByPredicate([&](const FTopic& O){return O.First.Contains(T.Id)&&S->Milestones.Contains(O.Mark);}));
}
const FGXLearn::FTopic* FGXLearn::Before(const FTopic& T) const
{
	for (FName Id:T.First) if (const auto* F=Of(Id);F&&!Learned(*F)) return F;
	if (T.Next&&T.Era>1) for (const auto& O:Topics()) if (O.Era==T.Era&&!O.Next&&!Learned(O)) return &O; // the first age leaves its walls and traps to him
	return nullptr;
}
bool FGXLearn::Finds(FName Item) const
{
	const auto* T=Finder(Item);
	return !T||Home.bEndless||(S->Age()>=T->Era&&Learned(*T));
}
bool FGXLearn::Open(const FTopic& T) const
{
	return Stands()&&T.Id!="Gift"&&S->Age()>=T.Era&&(!T.Next||S->Era==T.Era)&&!Before(T);
}
bool FGXLearn::MayBuild(FName Kind) const
{
	if (Kind=="PlayerHouse"||S->Ample()||Home.bEndless) return true;
	if (!Stands()) return false;
	const auto* T=Opener(Kind);
	return !T||Learned(*T);
}
bool UGenesisSession::MayBuild(FName Kind) const {return Lore->MayBuild(Kind)||Signal->Early(Kind);}
bool UGenesisSession::Learning() const {return Lore->bOpen;}
int32 FGXLearn::Given(const FTopic& T,int32 I) const {return FMath::Min(T.Hand[I].Count,WWStacks::Count(S->Core,T.Lies[I]));}
bool FGXLearn::HandedIn(const FTopic& T) const
{
	for (int32 I=0;I<T.Hand.Num();I++) if (Given(T,I)<T.Hand[I].Count) return false;
	return true;
}
int32 FGXLearn::Done(const FTopic& T) const
{
	if (T.Deed.Item.IsNone()||!S->Def(T.Deed.Item)) return T.Deed.Count;
	const FGoal G={T.Deed.Item,T.Deed.Count,T.bAuto,TEXT(""),TEXT(""),TEXT("")};
	return FMath::Min(T.Deed.Count,Home.Reached(G));
}
void FGXLearn::Begin()
{
	if (S->Taught||Home.Title) return;
	S->Taught=true;
	if (S->Era<1&&S->Units.IsEmpty()&&S->Made.IsEmpty()) return; // a new world
	TSet<FName> Has1;
	for (const auto& U:S->Units) Has1.Add(U.Kind);
	for (const auto& P:S->Sites) Has1.Add(P.U.Kind);
	for (const auto& L:S->Links) Has1.Add(L.Kind);
	for (const auto& T:S->Made) if (T.Count>0) Has1.Add(T.Item);
	const int32 Past=S->Milestones.Contains("Genesis")?UGenesisSave::LastEra+1:S->Era;
	int32 N=0;
	for (const auto& T:Topics())
		if (!T.Hand.IsEmpty()&&(T.Era<Past||T.Opens.ContainsByPredicate([&](FName K){return Has1.Contains(K);}))) {S->Milestones.AddUnique(T.Mark);N++;}
	UE_LOG(LogTemp,Display,TEXT("GENESIS an older save: %d topics are learned already"),N);
}
void FGXLearn::Pass(int32 Era)
{
	S->Taught=true;
	for (const auto& T:Topics()) if (T.Era==Era&&!T.Hand.IsEmpty()) S->Milestones.AddUnique(T.Mark);
}
void FGXLearn::Settle()
{
	bool bGrew=false;
	for (bool bAgain=true;bAgain;)
	{
		bAgain=false;
		for (const auto& T:Topics())
		{
			if (T.Hand.IsEmpty()||S->Milestones.Contains(T.Mark)||!There(T)||!HandedIn(T)||!Open(T)||Done(T)<T.Deed.Count) continue;
			S->Milestones.AddUnique(T.Mark);
			if (S->LearnPin==T.Id) S->LearnPin=NAME_None;
			Home.Jot(TEXT("learned,")+T.Id.ToString());
			if (T.Finds.Num()>0&&T.Opens.IsEmpty()&&S->Seek!="Bag") S->Seek=T.Finds[0]; // the compass leads there at once
			bGrew=bAgain=true;
		}
	}
	if (!bGrew) return;
	Home.Sort(); // the shelves hold it from now on
	Home.Save();
}
void FGXLearn::Give(const FTopic& T,int32 Which)
{
	const auto No=[&](const FString& Why){Home.Feedback(Why);C->Sound(C->UiBack,.5f);};
	if (Learned(T)) {No(T.Next?GX("Hamısı verilib","All of it has been handed in","Hepsi verildi"):GX("Bu artıq öyrənilib","This is learned already","Bu zaten öğrenildi"));return;}
	if (!Open(T)) {No(Tip1(T));return;}
	TArray<FWWStack> Pays;
	FString Said;
	for (int32 I=0;I<T.Hand.Num();I++)
	{
		if (Which>=0&&Which!=I) continue;
		const int32 N=FMath::Min(T.Hand[I].Count-Given(T,I),Home.Has(T.Hand[I].Item));
		if (N<=0) continue;
		auto& One=Pays.AddDefaulted_GetRef();One.Item=T.Hand[I].Item;One.Count=N;
		Said+=(Said.IsEmpty()?TEXT(""):TEXT(", "))+FString::Printf(TEXT("%d %s"),N,*Home.Name(One.Item).ToLower());
	}
	if (Pays.IsEmpty())
	{
		if (HandedIn(T)) No(T.Deed.Item.IsNone()?GX("Hamısı verilib","All of it has been handed in","Hepsi verildi"):GX("Hamısı verilib, bir iş qalıb: ","All of it is here, one thing is left to do: ","Hepsi verildi, bir iş kaldı: ")+Needs(T.Goal).Last().Says);
		else if (const int32 Lack=T.Hand.IndexOfByPredicate([&](const FWWStack& W){return W.Count>Given(T,int32(&W-T.Hand.GetData()));});Lack>=0) Home.SelfLacks(T.Hand[Lack].Item),No(GX("Çantanda və yaxın sandıqlarda bunlardan yoxdur","None of these is in your pack or in the chests near by","Çantanda ve yakın sandıklarda bunlardan yok"));
		return;
	}
	Home.Pay(Pays);
	for (int32 I=0;I<T.Hand.Num();I++) for (const auto& One:Pays) if (One.Item==T.Hand[I].Item) WWStacks::Add(S->Core,T.Lies[I],One.Count);
	Home.Feedback(GX("Lövhəyə verildi: ","Handed in: ","Panoya verildi: ")+Said);
	C->Sound(C->PickSounds,.7f);
	Settle();
}
void FGXLearn::Pin(const FTopic& T)
{
	if (T.Next||Learned(T)||T.Era>S->Age()) {C->Sound(C->UiBack,.4f);return;}
	S->LearnPin=S->LearnPin==T.Id?NAME_None:T.Id;
	C->Sound(C->UiSelect,.5f);
}

// ---- the goal of the moment
const FGXLearn::FGoal* FGXLearn::Own() const
{
	for (const auto& G:UGenesisSession::Eras()[S->Era].Goals) if (Home.Reached(G)<G.Count) return &G;
	return nullptr;
}
bool FGXLearn::AgeDone() const
{
	const auto* T=Step(S->Era);
	return !Own()&&(!T||S->Milestones.Contains(T->Mark));
}
const FGXLearn::FTopic* FGXLearn::Pinned() const
{
	const auto* T=S->LearnPin.IsNone()?nullptr:Of(S->LearnPin);
	return T&&!T->Next&&!Learned(*T)&&T->Era<=S->Age()?T:nullptr;
}
const FGXLearn::FTopic& FGXLearn::Leading(const FTopic& T) const
{
	const auto* F=Before(T);
	return F?Leading(*F):T;
}
// First the house, then the board, then what he has pinned; without that the goals of the age one after the other, and before each what has to be learned for it. Last the great step.
const FGXLearn::FGoal* FGXLearn::Leads(const FGoal* Its) const
{
	using namespace WWLore;
	if (S->Era<1||S->Age()>UGenesisSave::LastEra||!Stands()||(Its&&Its->Item=="PlayerHouse")) return Its;
	const bool bBoard=S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="PlayerHouse";});
	if (bBoard&&!S->Seen.Contains("learn.Board")) return &Board;
	const FTopic* Way=nullptr;
	if (const auto* P=Pinned()) Way=&Leading(*P);
	else if (!Its)
	{
		Way=Step(S->Era);
		if (Way) Way=S->Milestones.Contains(Way->Mark)?nullptr:&Leading(*Way);
	}
	else
	{
		TArray<FName,TInlineAllocator<3>> Wants;
		Wants.Add(Its->Item);
		if (Its->Auto) // the machine that makes it, and what carries it away
		{
			const auto* D=S->Def(Its->Item);
			Wants[0]=D&&!D->Machine.IsNone()?D->Machine:FName("Miner");
			Wants.Add("Belt");
		}
		for (FName K:Wants) if (const auto* T=Opener(K);T&&!Way&&!Learned(*T)) Way=&Leading(*T);
		TArray<FName,TInlineAllocator<16>> Of1; // the thing and all that goes into it: the bed one of them lies in comes first
		Of1.Add(Its->Item);
		for (int32 I=0;I<Of1.Num()&&!Way;I++)
		{
			if (const auto* T=Finder(Of1[I]);T&&T->Era<=S->Age()&&!Learned(*T)) Way=&Leading(*T);
			else if (const auto* D=S->Def(Of1[I])) for (const auto& One:D->Cost) Of1.AddUnique(One.Item);
		}
	}
	if (!Way) return Its;
	return bBoard?&Way->Goal:&House;
}
bool FGXLearn::Owns(const FGoal& G) const
{
	using namespace WWLore;
	if (&G==&Board||&G==&House) return true;
	for (const auto& T:Topics()) if (&T.Goal==&G) return true;
	return false;
}
int32 FGXLearn::Reached(const FGoal& G) const
{
	using namespace WWLore;
	if (&G==&Board) return S->Seen.Contains("learn.Board");
	if (&G==&House) return S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="PlayerHouse";});
	const auto* T=Of(G.Item);
	return T&&(T->Next?S->Milestones.Contains(T->Mark):Learned(*T));
}
TArray<UGenesisSession::FGXNeed> FGXLearn::Needs(const FGoal& G) const
{
	using namespace WWLore;
	TArray<UGenesisSession::FGXNeed> Out;
	if (&G==&House)
	{
		if (const auto* D=S->Def("PlayerHouse")) for (const auto& One:D->Cost) Out.Add({Home.Name(One.Item),Home.Has(One.Item),One.Count,One.Item});
		return Out;
	}
	const auto* T=Of(G.Item);
	if (!T||Reached(G)) return Out;
	for (int32 I=0;I<T->Hand.Num();I++) Out.Add({Home.Name(T->Hand[I].Item),Given(*T,I)+Home.Has(T->Hand[I].Item),T->Hand[I].Count,T->Hand[I].Item});
	if (!T->Deed.Item.IsNone()) if (const auto* D=S->Def(T->Deed.Item))
		Out.Add({(D->Group=="Build"||D->Group=="Link"?GX("Qur: ","Build: ","Kur: "):T->bAuto?GX("Maşınla düzəlt: ","Made by machines: ","Makineyle yap: "):GX("Düzəlt: ","Make: ","Yap: "))+Home.Name(T->Deed.Item),Done(*T),T->Deed.Count,T->Deed.Item});
	return Out;
}
FString FGXLearn::Called(FName Item) const
{
	if (Item=="learn.Board") return GX("Öyrənmə lövhəsi","Learning board","Öğrenme panosu");
	if (Item=="learn.House") return Home.Name("PlayerHouse");
	const auto* T=Of(Item);
	if (!T||T->Mark!=Item) return Item.ToString();
	if (T->Next) {const auto& E=UGenesisSession::Eras()[T->Next];return Home.Tr(E.Az,E.En,E.Turk);}
	return Home.Tr(T->Az,T->En,T->Turk);
}
FString FGXLearn::Titled(const FGoal& G) const
{
	const auto* T=Of(G.Item);
	return (!T?FString():T->Next?GX("Növbəti dövr: ","The next age: ","Sonraki çağ: "):GX("Öyrən: ","Learn: ","Öğren: "))+Called(G.Item);
}
FName FGXLearn::Pic(FName Item) const
{
	if (Item=="learn.Board") return Home.Pictured("LearnBoard")?FName("LearnBoard"):FName("Note");
	if (Item=="learn.House") return "PlayerHouse";
	const auto* T=Of(Item);
	if (!T||T->Mark!=Item) return Item;
	for (FName K:T->Opens) if (S->Def(K)) return K;
	for (FName K:T->Finds) if (S->Def(K)) return K;
	return T->Hand.IsEmpty()?FName("Note"):T->Hand[0].Item;
}
bool FGXLearn::Shows(const FGoal* G,FVector& At) const
{
	using namespace WWLore;
	if (!G||G==&House||!Owns(*G)) return false;
	for (const auto& N:Needs(*G)) if (N.Have<N.Need) return false;
	const FVector Me=C->GetActorLocation();
	double Least=1e18;
	for (const auto& X:Sets) if (X.Root.IsValid()) if (const double D=FVector::DistSquared(X.Root->GetComponentLocation(),Me);D<Least) {Least=D;At=X.Root->GetComponentLocation();}
	return Least<1e17&&Least>500.*500;
}

// ---- the board on the wall
// In the house's own measure, the middle of the board and the way it looks. The big house: in the hall between the east window and the stairs. The small one of older saves:
// opposite the door, and beside a window if something high stands there already.
FTransform FGXLearn::Place(const FGXUnit& U) const
{
	using namespace WWLore;
	if (U.Big) return FTransform(FRotator(0,180,0),FVector(400,366,152));
	const FTransform Walls[]={FTransform(FRotator(0,0,0),FVector(-230,29,150)),FTransform(FRotator(0,-90,0),FVector(145,310,150)),FTransform(FRotator(0,-90,0),FVector(-145,310,150)),FTransform(FRotator(0,90,0),FVector(150,-310,150))};
	for (const auto& W:Walls)
	{
		bool bTaken=false;
		for (const auto& Other:S->Units)
		{
			if (Other.Id==U.Id||!UGenesisSession::InHouse(U,Other.Pos+FVector(0,0,5))) continue;
			const auto* Mesh=Home.Model(Other.Kind);
			if (!Mesh||Mesh->GetBoundingBox().Max.Z<104) continue; // a bed, a chest or a bench goes under it
			const FVector In=W.InverseTransformPosition(FRotator(0,U.Yaw,0).UnrotateVector(Other.Pos-U.Pos));
			bTaken|=In.X<90&&FMath::Abs(In.Y)<Half+45;
		}
		if (!bTaken) return W;
	}
	return Walls[0];
}
void FGXLearn::Dress(const FGXUnit& U,FGXVisual& V)
{
	using namespace WWLore;
	auto* House1=V.Body.Get();
	if (!House1||!S) return;
	auto Its=[&](const TCHAR* Word)->UStaticMesh*
	{
		const FName K(Word);
		if (const auto* M=Home.Models.Find(K)) return M->Get();
		return Home.Models.Add(K,LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),Word,Word,Word),nullptr,LOAD_NoWarn|LOAD_Quiet)).Get();
	};
	auto* Mesh=Its(TEXT("LearnBoard")); // Art/blender/learnboard.py: its back at X 0, its middle at the origin
	FTransform At=Place(U);
	if (!Mesh&&(Mesh=Its(TEXT("BadgeBoard")))!=nullptr) // not brought in yet: the board of the mine, drawn to the same width
	{
		const FBox B=Mesh->GetBoundingBox();
		const double Size=2*Half/FMath::Max(1.,B.GetSize().Y);
		At=FTransform(At.GetRotation(),At.GetLocation()-At.GetRotation().RotateVector(FVector(B.Min.X,B.GetCenter().Y,B.GetCenter().Z)*Size),FVector(Size));
	}
	auto* M=NewObject<UStaticMeshComponent>(House1);
	M->SetMobility(EComponentMobility::Movable);
	M->SetupAttachment(House1->GetStaticMeshComponent());
	M->SetStaticMesh(Mesh);
	M->SetRelativeTransform(At);
	M->SetGenerateOverlapEvents(false);
	M->SetCollisionProfileName("NoCollision"); // flat on the wall, which stops both the look and the feet
	M->SetCullDistance(4000);
	M->RegisterComponent();
	House1->AddInstanceComponent(M);
	Sets.RemoveAll([&](const FSet& X){return X.Unit==U.Id||!X.Root.IsValid();});
	Sets.Add({U.Id,M});
}
const FGXLearn::FSet* FGXLearn::SetOf(int32 Unit) const {return Sets.FindByPredicate([Unit](const FSet& X){return X.Unit==Unit&&X.Root.IsValid();});}
// Takes: in the house's own measure. Only the board itself and a hand's breadth before it: a chest or a bed goes under it.
bool FGXLearn::Blocks(const FGXUnit& U,const FBox& Takes) const
{
	using namespace WWLore;
	return FBox(FVector(0,-Half-2,-Up-4),FVector(24,Half+2,Up+4)).TransformBy(Place(U)).Intersect(Takes);
}
FString FGXLearn::Says(const FGXUnit& U) const
{
	using namespace WWLore;
	const auto* X=SetOf(U.Id);
	if (!X||S->Ample()) return FString();
	const FTransform At=X->Root->GetComponentTransform();
	const FVector In=FTransform(At.GetRotation(),At.GetLocation()).InverseTransformPosition(Home.Aim);
	if (In.X<-30||In.X>45||FMath::Abs(In.Y)>Half+8||FMath::Abs(In.Z)>Up+12||FVector::DistSquared(At.GetLocation(),C->GetActorLocation())>330.*330) return FString();
	return GX("Öyrənmə lövhəsi     E   Aç","Learning board     E   Open","Öğrenme panosu     E   Aç");
}
void FGXLearn::Use(const FGXUnit& U)
{
	if (bOpen||Home.IsModal()||Home.Frozen()||C->bBuild||Home.Action>0) return;
	bOpen=true;AgeWas=S->Era;From=C->GetActorLocation();Spots.Reset();
	S->Seen.AddUnique("learn.Board");
	Turn(FMath::Clamp(S->Era,1,UGenesisSave::LastEra));
	const auto* G=Home.NextGoal();
	const auto* T=G&&Owns(*G)?Of(G->Item):nullptr;
	if (T)
	{
		if (T->Era!=Age1) Turn(T->Era);
		const auto List=Shown(Age1);
		Row1=T->Next?List.Num():FMath::Max(0,List.IndexOfByKey(T));
		if (!T->Next) Last=Row1;
	}
	C->Sound(C->UiSelect,.55f);
}
void FGXLearn::Close()
{
	if (!bOpen) return;
	bOpen=false;Spots.Reset();
	C->Sound(C->UiBack,.35f);
}
void FGXLearn::Tick(float Dt)
{
	if (Home.Title||Home.bFilm||!S) return;
	Flash-=Dt;
	if (bOpen&&(!Home.Alive()||C->bMenu||S->Era!=AgeWas||FVector::DistSquared(From,C->GetActorLocation())>300.*300)) Close(); // a new age has a banner of its own
	if ((Clock+=Dt)<.25f) return;
	Clock=0;
	if (!S->Ample()&&!Home.bEndless) Settle(); // a deed may be done far from the board, or by the friend
	TArray<const FTopic*> New;
	for (const auto& T:Topics()) if (!T.Next&&T.Id!="Gift"&&There(T)&&!Told.Contains(T.Id)&&Learned(T)) {Told.Add(T.Id);New.Add(&T);}
	if (!bRead) {bRead=true;return;} // what the save came with is no news
	if (New.IsEmpty()||S->Ample()) return;
	Flash=2.6f;FlashOf=New.Last()->Id;
	if (New[0]->Id=="Camp") Home.Feedback(GX("Evin hazırdır. Öyrənmə lövhəsi divardadır","Your house stands. The learning board is on the wall","Evin hazır. Öğrenme panosu duvarda"));
	else
	{
		FString Names1;
		for (int32 I=0;I<FMath::Min(3,New.Num());I++) Names1+=(I?TEXT(", "):TEXT(""))+Called(New[I]->Mark);
		Home.Feedback(GX("Öyrənildi: ","Learned: ","Öğrenildi: ")+Names1);
		C->Sound(C->ForgeSounds,.9f);
	}
	Home.ToastTime=6;
}

// ---- its page
TArray<const FGXLearn::FTopic*> FGXLearn::Shown(int32 Era) const
{
	TArray<const FTopic*> Out;
	for (const auto& T:Topics()) if (T.Era==Era&&!T.Next&&There(T)) Out.Add(&T);
	return Out;
}
void FGXLearn::Turn(int32 Era)
{
	Age1=FMath::Clamp(Era,1,UGenesisSave::LastEra);
	const auto List=Shown(Age1);
	Row1=FMath::Max(0,List.IndexOfByPredicate([&](const FTopic* T){return !Learned(*T);}));
	if (!List.ContainsByPredicate([&](const FTopic* T){return !Learned(*T);})&&Step(Age1)) Row1=List.Num();
	Last=FMath::Min(Row1,FMath::Max(0,List.Num()-1));
}
bool FGXLearn::Key(int32 K)
{
	using namespace WWLore;
	if (!bOpen) return false;
	if (K==13||K==14||K==20) return false; // saving and the frame counter are the game's own; the click comes back by way of Click
	if (K==11||K==12)
	{
		const int32 Many=Shown(Age1).Num()+(Step(Age1)?1:0);
		Row1=(Row1+(K==12?1:Many-1))%FMath::Max(1,Many);
		if (Row1<Shown(Age1).Num()) Last=Row1;
		C->Sound(C->UiMove,.35f);
	}
	else if (K==3||K==30) {Turn(Age1+(K==3?1:-1));C->Sound(C->UiMove,.35f);}
	else if (K==9) Do(Row1<Shown(Age1).Num()?GiveAll:StepAll);
	else if (K==6) Do(PinIt);
	else if (K==1||K==10||K==15||K==16||K==17||K==22||K==25) Close();
	return true;
}
void FGXLearn::Pick(int32 N) {using namespace WWLore;Do((Row1<Shown(Age1).Num()?Hands:Steps)+N);}
void FGXLearn::Click(float X,float Y)
{
	using namespace WWLore;
	for (int32 I=Spots.Num()-1;I>=0;I--) if (Spots[I].Key.IsInside(FVector2D(X,Y))) {const int32 Which=Spots[I].Value;Do(Which);return;} // what is drawn last lies on top
	const FSpan P(Home.ViewW);
	if (X<P.L||X>P.L+P.Wd||Y>Top+High||Y<30) Close(); // beside the window
}
void FGXLearn::Do(int32 Which)
{
	using namespace WWLore;
	const auto List=Shown(Age1);
	const auto* Big=Step(Age1);
	if (Which==Shut) Close();
	else if (Which>=Tabs&&Which<Cards) {Turn(Which-Tabs);C->Sound(C->UiSelect,.4f);}
	else if (Which>=Cards&&Which<Hands) {if (List.IsValidIndex(Which-Cards)) {Row1=Last=Which-Cards;C->Sound(C->UiMove,.4f);}}
	else if (Which==StepCard) {if (Big) {Row1=List.Num();C->Sound(C->UiMove,.4f);}}
	else if (Which>=Steps&&Which<=StepAll)
	{
		if (!Big||(Which<StepAll&&!Big->Hand.IsValidIndex(Which-Steps))) return;
		Row1=List.Num();
		Give(*Big,Which==StepAll?-1:Which-Steps);
	}
	else if (List.IsValidIndex(Last)&&Which>=Hands&&Which<=PinIt)
	{
		const auto& T=*List[Last];
		if (Which<GiveAll&&!T.Hand.IsValidIndex(Which-Hands)) return;
		Row1=Last;
		if (Which==PinIt) Pin(T);
		else Give(T,Which==GiveAll?-1:Which-Hands);
	}
}
FString FGXLearn::Tip1(const FTopic& T) const
{
	if (T.Id=="Gift") return GX("GENESIS oyananda açılacaq","Opens when GENESIS wakes","GENESIS uyanınca açılacak");
	if (S->Age()<T.Era||(T.Next&&S->Era!=T.Era)) {const auto& E=UGenesisSession::Eras()[T.Era];return GX("Vaxtı gələcək: ","Its time will come: ","Zamanı gelecek: ")+Home.Tr(E.Az,E.En,E.Turk);}
	if (const auto* F=Before(T)) return GX("Əvvəl öyrən: ","Learn first: ","Önce öğren: ")+Called(F->Mark);
	return FString();
}
bool FGXLearn::Over(double X,double Y,double Wide,double Tall,int32 Id,bool bCan)
{
	const FBox2D B(FVector2D(X,Y),FVector2D(X+Wide,Y+Tall));
	if (bCan) Spots.Emplace(B,Id);
	if (!B.IsInside(Mouse)) return false;
	if (bCan) On=Id;
	return true;
}
// The list of what is handed in, one row for each thing: what it is, how much has been given, how much of the rest is at hand. Below it the deed.
void FGXLearn::DrawHand(FGXWare& Ware,const FTopic& T,float X,float Y,float Wide,float Tall,int32 Id)
{
	using namespace GXC;
	auto& P=Ware.P;
	const bool bCan=Open(T)&&!Learned(T),bAll=T.Next?S->Milestones.Contains(T.Mark):Learned(T);
	const float Size=Tall-16,Key1=FMath::Min(104.f,Wide*.2f);
	for (int32 I=0;I<T.Hand.Num();I++,Y+=Tall)
	{
		const FName Item=T.Hand[I].Item;
		const int32 Need=T.Hand[I].Count,Lies1=bAll?Need:Given(T,I),Here=bCan?Home.Has(Item):0,Goes=FMath::Min(Need-Lies1,Here);
		const bool bLit=Over(X,Y,Wide,Tall-6,Id+I,bCan&&Goes>0);
		Ware.Cell(X,Y,Wide,Tall-6,bLit&&Goes>0);
		Home.Icon(P.H,Item,X+8+Size/2,Y+(Tall-6)/2,Size,P.K);
		const float In=X+Size+18,End=X+Wide-Key1-18;
		const FString Count=FString::Printf(TEXT("%d / %d"),Lies1,Need);
		const float Long1=P.Write(Count,End,Y+Tall*.34f,20,Lies1>=Need?Green:Text,TEXT("SemiBold"),2);
		P.Squeeze(Home.Name(Item),In,Y+Tall*.34f,20,End-In-Long1-12,Text);
		Ware.Bar(In,Y+Tall*.62f,End-In,7,float(Lies1)/Need,Lies1>=Need?Green:Copper);
		if (Goes>0) P.Box(In+(End-In)*Lies1/Need,Y+Tall*.62f,(End-In)*Goes/Need,7,FGXPen::Faint(Copper,.38f)); // what is at hand
		const float KX=X+Wide-Key1-8,KY=Y+7,KH=Tall-20;
		if (Lies1>=Need) Ware.Sign("PackSignTick",KX+Key1/2,KY+KH/2,FMath::Min(40.f,KH));
		else if (Goes>0) Ware.Button(NAME_None,FString::Printf(TEXT("+%d"),Goes),KX,KY,Key1,KH,bLit,FGXWare::ELook::Plain,22,0,Green);
		else P.Squeeze(bCan?GX("yoxdur","none","yok"):FString(),KX+Key1/2,KY+KH/2,17,Key1,Muted,nullptr,1);
	}
	if (T.Deed.Item.IsNone()||!S->Def(T.Deed.Item)) return;
	const int32 Have=bAll?T.Deed.Count:Done(T);
	Ware.Cell(X,Y,Wide,Tall-6,false);
	Home.Icon(P.H,T.Deed.Item,X+8+Size/2,Y+(Tall-6)/2,Size,P.K);
	const auto* D=S->Def(T.Deed.Item);
	const FString Says1=(D->Group=="Build"||D->Group=="Link"?GX("Qur: ","Build: ","Kur: "):T.bAuto?GX("Maşınla düzəlt: ","Made by machines: ","Makineyle yap: "):GX("Düzəlt: ","Make: ","Yap: "))+Home.Name(T.Deed.Item);
	P.Squeeze(Says1,X+Size+18,Y+(Tall-6)/2,20,Wide-Size-Key1-40,Text);
	if (Have>=T.Deed.Count) Ware.Sign("PackSignTick",X+Wide-Key1/2-8,Y+(Tall-6)/2,FMath::Min(40.f,Tall-20));
	else P.Write(FString::Printf(TEXT("%d / %d"),Have,T.Deed.Count),X+Wide-Key1/2-8,Y+(Tall-6)/2,20,Copper,TEXT("SemiBold"),1);
}
void FGXLearn::Draw(AWWHUD& H)
{
	using namespace WWLore;
	using namespace GXC;
	using ELook=FGXWare::ELook;
	if (!bOpen||!H.Canvas) return;
	const float K=H.Canvas->SizeY/1080.f,W=H.Canvas->SizeX/K;
	Home.ViewW=W;
	FGXWare Ware(H,W,K,[this](FName Its){return Home.Pictured(Its);});
	auto& P=Ware.P;
	const FSpan L(W);
	const TCHAR* const Bold=TEXT("SemiBold");
	Spots.Reset();On=0;Hint.Reset();Mouse=FVector2D(-1,-1);
	if (float MX=0,MY=0;const auto* PC=Cast<APlayerController>(C->GetController())) if (WWMouse(PC,MX,MY)) Mouse=FVector2D(MX/K,MY/K);
	const auto List=Shown(Age1);
	const auto* Big=Step(Age1);
	const auto* Pinned1=Pinned();
	Last=FMath::Clamp(Last,0,FMath::Max(0,List.Num()-1));
	Row1=FMath::Clamp(Row1,0,FMath::Max(0,List.Num()-(Big?0:1)));
	const bool bBig=Row1>=List.Num();
	P.Box(0,0,W,1080,FLinearColor(0,0,0,.38f));

	// The ages.
	static const TCHAR* const Short[3][UGenesisSave::LastEra]={
		{TEXT("Neolithic"),TEXT("Copper"),TEXT("Iron"),TEXT("Industry"),TEXT("Electric"),TEXT("Oil"),TEXT("Computer"),TEXT("AI")},
		{TEXT("Neolit"),TEXT("Mis"),TEXT("Dəmir"),TEXT("Sənaye"),TEXT("Elektrik"),TEXT("Neft"),TEXT("Kompüter"),TEXT("Süni intellekt")},
		{TEXT("Neolitik"),TEXT("Bakır"),TEXT("Demir"),TEXT("Sanayi"),TEXT("Elektrik"),TEXT("Petrol"),TEXT("Bilgisayar"),TEXT("Yapay zekâ")}};
	const int32 Tongue=FMath::Clamp(UWWUserSettings::Get()->Language,0,2);
	const float Tab=(L.Wd+6)/UGenesisSave::LastEra;
	for (int32 I=1;I<=UGenesisSave::LastEra;I++)
	{
		const float X=L.L+(I-1)*Tab,Y=34;
		const bool bLit=Over(X,Y,Tab-6,68,Tabs+I),bShut=I>S->Age();
		Ware.Face(X,Y,Tab-6,68,bLit||I==Age1);
		const auto Its=Shown(I);
		int32 Known=0;
		for (const auto* T:Its) Known+=Learned(*T);
		P.Squeeze(Short[Tongue][I-1],X+(Tab-6)/2,Y+24,20,Tab-26,I==Age1?Copper:bShut?Muted:Text,Bold,1);
		if (bShut) Ware.Sign("PackSignLock",X+(Tab-6)/2,Y+49,24,.8f);
		else P.Write(FString::Printf(TEXT("%d / %d"),Known,Its.Num()),X+(Tab-6)/2,Y+49,17,Known>=Its.Num()?Green:Muted,nullptr,1);
		if (I==Age1) P.Box(X+8,Y+62,Tab-22,3,Copper);
	}

	Ware.Window(L.L,Top,L.Wd,High,false);
	Ware.Sign("PackSignBook",L.L+42,Top+38,48);
	Ware.Heading(GX("Öyrənmə lövhəsi","Learning board","Öğrenme panosu"),L.L+80,Top+38,L.M-L.L-100);
	Ware.Sign("PackSignCross",L.L+L.Wd-38,Top+38,Over(L.L+L.Wd-74,Top,74,70,Shut)?46:38);

	// The topics of the age that is shown, and under them its great step.
	{
		const int32 Many=List.Num()+(Big?1:0);
		const float AW=L.A1-L.A,Each=FMath::Min(92.f,736.f/FMath::Max(1,Many));
		for (int32 I=0;I<Many;I++)
		{
			const auto& T=I<List.Num()?*List[I]:*Big;
			const float X=L.A,Y=Top+98+I*Each,Tall=Each-6,Size=FMath::Min(66.f,Tall-10);
			const bool bLit=Over(X,Y,AW,Tall,I<List.Num()?Cards+I:StepCard),bKnown=T.Next?S->Milestones.Contains(T.Mark):Learned(T),bWay=Open(T);
			Ware.Cell(X,Y,AW,Tall,bLit,I==Row1);
			if (Flash>0&&FlashOf==T.Id) P.Box(X+4,Y+4,AW-8,Tall-8,FGXPen::Faint(Green,.35f*FMath::Min(1.f,Flash)));
			if (Pinned1==&T) P.Box(X+3,Y+6,5,Tall-12,Copper);
			if (T.Next) Ware.Sign("PackSignOn",X+14+Size/2,Y+Tall/2,Size*.8f);else Home.Icon(H,Pic(T.Mark),X+14+Size/2,Y+Tall/2,Size,K);
			if (!bKnown&&!bWay) P.Box(X+6,Y+6,AW-12,Tall-12,Hex(0x0B1114,.5f));
			const float In=X+26+Size,Room1=AW-Size-26-(bKnown||!bWay?56:18);
			P.Squeeze((T.Next?GX("Böyük addım: ","The great step: ","Büyük adım: "):FString())+Called(T.Mark),In,Y+Tall*.34f,20,Room1,bKnown?Muted:I==Row1?Copper:Text);
			int32 Have=0,Need=0;
			for (int32 J=0;J<T.Hand.Num();J++) {Have+=Given(T,J);Need+=T.Hand[J].Count;}
			if (bKnown) P.Write(T.Next?GX("Verilib","Handed in","Verildi"):GX("Öyrənilib","Learned","Öğrenildi"),In,Y+Tall*.7f,17,Green);
			else if (!bWay) P.Squeeze(Tip1(T),In,Y+Tall*.7f,17,Room1,Muted);
			else
			{
				const FString Count=FString::Printf(TEXT("%d / %d"),Have,Need);
				const float Long1=P.Long(Count,17);
				Ware.Bar(In,Y+Tall*.7f-3,Room1-Long1-12,6,float(Have)/FMath::Max(1,Need));
				P.Write(Count,In+Room1,Y+Tall*.7f,17,Muted,nullptr,2);
			}
			if (bKnown) Ware.Sign("PackSignTick",X+AW-30,Y+Tall/2,32);
			else if (!bWay) Ware.Sign("PackSignLock",X+AW-30,Y+Tall/2,32,.8f);
		}
	}

	// The chosen topic.
	if (List.IsValidIndex(Last))
	{
		const auto& T=*List[Last];
		const float X=L.M,MW=L.M1-L.M;
		const bool bKnown=Learned(T),bWay=Open(T);
		Ware.Heading(Called(T.Mark),X+4,Top+38,MW-20);
		double Y=Top+116;
		for (const FString& One:P.Lines(Home.Tr(T.SaysAz,T.SaysEn,T.SaysTurk),19,MW-26)) {P.Write(One,X+16,Y,19,Hex(0xD8CDB4));Y+=27;}
		P.Box(X,Top+98,4,Y-Top-108,Copper); // the board's own voice
		Y+=8;
		P.Write(GX("Açır","Opens","Açar"),X,Y,18,Muted);
		Y+=16;
		{
			TArray<FName> New;
			for (FName One:T.Opens) if (S->Def(One)) New.Add(One);
			const int32 Built=New.Num(); // after these the beds
			for (FName One:T.Finds) if (S->Def(One)) New.Add(One);
			auto Its=[&](int32 I){return I<Built?Home.Name(New[I]):Home.DepositName(New[I]);};
			const float Each=FMath::Min(98.f,(MW+6)/FMath::Max(1,New.Num()));
			for (int32 I=0;I<New.Num();I++)
			{
				const float CX=X+I*Each;
				const bool bHere=Over(CX,Y,Each-6,86,0,false);
				Ware.Cell(CX,Y,Each-6,86,bHere);
				Home.Icon(H,New[I],CX+(Each-6)/2,Y+43,FMath::Min(Each-18,70.f),K);
				if (bHere) Hint=Its(I);
			}
			if (New.Num()==1) P.Squeeze(Its(0),X+Each+12,Y+43,24,MW-Each-16,Text);
		}
		Y+=112;
		if (T.Hand.IsEmpty())
		{
			Ware.Sign(bKnown?"PackSignTick":"PackSignLock",X+MW/2,Y+90,90);
			P.Squeeze(bKnown?GX("Bunları qura bilərsən","You can build these","Bunları kurabilirsin"):Tip1(T),X+MW/2,Y+160,20,MW-20,bKnown?Green:Muted,nullptr,1);
		}
		else
		{
			P.Write(GX("Lövhəyə gətir","Bring to the board","Panoya getir"),X,Y,18,Muted);
			if (bWay&&!bKnown) P.Squeeze(Home.Sources(),X+MW,Y,17,MW*.55f,Muted,nullptr,2);
			Y+=18;
			const int32 Lines1=T.Hand.Num()+(T.Deed.Item.IsNone()||!S->Def(T.Deed.Item)?0:1);
			DrawHand(Ware,T,X,Y,MW,FMath::Min(80.,(Top+738-Y)/Lines1),Hands);
			const float BY=Top+748,PW=FMath::Min(178.f,MW*.33f);
			if (bKnown) Ware.Button("PackSignTick",GX("Öyrənilib","Learned","Öğrenildi"),X,BY,MW,84,false,ELook::Plain,24,60,Green);
			else
			{
				bool bAny=false;
				for (int32 I=0;I<T.Hand.Num();I++) bAny|=Given(T,I)<T.Hand[I].Count&&Home.Has(T.Hand[I].Item)>0;
				if (!bWay) Ware.Button("PackSignLock",Tip1(T),X,BY,MW-PW-8,84,Over(X,BY,MW-PW-8,84,GiveAll),ELook::Plain,19,54,Hex(0xFF9682));
				else if (HandedIn(T)) Ware.Button("PackSignGlass",Needs(T.Goal).Last().Says,X,BY,MW-PW-8,84,Over(X,BY,MW-PW-8,84,GiveAll),ELook::Plain,19,54,Copper);
				else Ware.Button("PackSignDown",GX("Nə varsa ver","Hand in what I have","Ne varsa ver"),X,BY,MW-PW-8,84,Over(X,BY,MW-PW-8,84,GiveAll),bAny?ELook::Main:ELook::Plain,22,58,bAny?Text:Muted);
				const bool bPin=Pinned1==&T,bMay=T.Era<=S->Age();
				Ware.Button(bPin?FName("PackSignTick"):NAME_None,bPin?GX("Məqsəddir","Is the goal","Hedefte"):GX("Məqsəd et","Make it the goal","Hedef yap"),X+MW-PW,BY,PW,84,Over(X+MW-PW,BY,PW,84,PinIt,bMay),ELook::Plain,18,34,bPin?Copper:bMay?Text:Muted);
			}
		}
	}

	// The age itself: its goals and the great step.
	{
		const float X=L.B,BW=L.B1-L.B;
		const auto& E=UGenesisSession::Eras()[Age1];
		Ware.Heading(Home.Tr(E.Az,E.En,E.Turk),X+4,Top+38,BW-90);
		double Y=Top+110;
		P.Write(GX("Bu dövrün işləri","The work of this age","Bu çağın işleri"),X,Y,18,Muted);
		Y+=18;
		const bool bPast=S->Age()>Age1,bNow=S->Era==Age1&&!bPast;
		const float Row=E.Goals.Num()>6?40:46;
		const auto* Next=bNow?Own():nullptr;
		for (const auto& G:E.Goals)
		{
			const int32 Have=bPast?G.Count:bNow?FMath::Min(G.Count,Home.Reached(G)):0;
			const bool bDone=Have>=G.Count;
			P.Box(X,Y,BW,Row-4,&G==Next?Soft:Hex(0x0B1114,.45f));
			Home.Icon(H,G.Item=="Genesis"?FName("Station"):G.Item,X+26,Y+Row/2-2,Row-8,K);
			const float Long1=bDone?30:P.Write(FString::Printf(TEXT("%d / %d"),Have,G.Count),X+BW-12,Y+Row/2-2,18,&G==Next?Copper:Muted,nullptr,2);
			if (bDone) Ware.Sign("PackSignTick",X+BW-24,Y+Row/2-2,28);
			P.Squeeze((G.Item=="Genesis"?FString(TEXT("GENESIS")):Home.Name(G.Item))+(G.Auto?GX(", maşınla",", by machines",", makineyle"):FString()),X+54,Y+Row/2-2,18,BW-76-Long1,bDone?Muted:Text);
			Y+=Row;
		}
		Y+=12;
		if (!Big)
		{
			P.Box(X,Y,4,64,Copper);
			double Z=Y+18;
			for (const FString& One:P.Lines(GX("Son addım burada deyil: hissələri kompüter evinə apar və GENESIS-i oyat.","The last step is not taken here: bring the parts to the computer house and wake GENESIS.","Son adım burada değil: parçaları bilgisayar evine götür ve GENESIS'i uyandır."),19,BW-26)) {P.Write(One,X+16,Z,19,Hex(0xD8CDB4));Z+=27;}
		}
		else
		{
			const bool bGiven=S->Milestones.Contains(Big->Mark),bWay=Open(*Big);
			const double Y0=Y;
			P.Squeeze(GX("Böyük addım: ","The great step: ","Büyük adım: ")+Called(Big->Mark),X+12,Y+16,23,BW-24,bBig?Copper:Text,Bold);
			Y+=42;
			for (const FString& One:P.Lines(Home.Tr(Big->SaysAz,Big->SaysEn,Big->SaysTurk),17,BW-26)) {P.Write(One,X+12,Y,17,Hex(0xD8CDB4));Y+=23;}
			Y+=2;
			DrawHand(Ware,*Big,X,Y,BW,FMath::Min(66.,(Top+762-Y)/Big->Hand.Num()),Steps);
			const float BY=Top+766;
			const bool bLit=Over(X,BY,BW,68,StepAll);
			bool bAny=false;
			for (int32 I=0;I<Big->Hand.Num();I++) bAny|=Given(*Big,I)<Big->Hand[I].Count&&Home.Has(Big->Hand[I].Item)>0;
			if (bPast) Ware.Button("PackSignTick",GX("Bu dövr arxada qaldı","This age is behind you","Bu çağ geride kaldı"),X,BY,BW,68,false,ELook::Plain,20,48,Green);
			else if (bGiven) Ware.Button("PackSignGlass",GX("Verilib. Dövrün işləri qalıb","Handed in. The work of the age is left","Verildi. Çağın işleri kaldı"),X,BY,BW,68,false,ELook::Plain,19,48,Copper);
			else if (!bWay) Ware.Button("PackSignLock",Tip1(*Big),X,BY,BW,68,bLit,ELook::Plain,19,48,Hex(0xFF9682));
			else Ware.Button("PackSignDown",GX("Yeni dövr üçün ver","Hand in for the next age","Yeni çağ için ver"),X,BY,BW,68,bLit,bAny?ELook::Main:ELook::Plain,21,50,bAny?Text:Muted);
			if (bBig) P.Rim(FBox2D(FVector2D(X-8,Y0-4),FVector2D(X+BW+8,Top+High-18)),2,Copper);
		}
	}
	P.Hints(FString::Printf(TEXT("Up  %s      Right  %s      Enter  %s      %s  %s      Esc  %s"),*GX("mövzu","topic","konu"),*GX("dövr","age","çağ"),*GX("ver","hand in","ver"),*WWKeySays("Pocket"),*GX("məqsəd et","make it the goal","hedef yap"),*GX("bağla","close","kapat")),W/2,1022);
	if (!Hint.IsEmpty()) Ware.Tip(Hint,Mouse.X,Mouse.Y);
	if (On!=OnWas&&On>0) C->Sound(C->UiMove,.2f);
	OnWas=On;
	Home.DrawToast(H,K);
}

// ---- dev, with the test of the ages: the board through the lines the keys use. How much went wrong.
#if !UE_BUILD_SHIPPING
int32 FGXLearn::Test()
{
	int32 Fail=0;
	auto Expect=[&](bool Good,const TCHAR* What){UE_LOG(LogTemp,Display,TEXT("GENESIS LEARN %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),What);Fail+=!Good;};
	const auto Bag=C->Inventory->GetStacks(),Core1=S->Core,Made1=S->Made,Auto1=S->Auto;
	const auto Miles=S->Milestones,Seen1=S->Seen;
	const auto Told1=Told;
	const int32 Era1=S->Era,Mode1=S->Mode;const float Stood=S->HouseAt;const bool Endless=Home.bEndless,Taught1=S->Taught,Keeps=Home.NoSave;const FName Pin1=S->LearnPin;
	Home.NoSave=true;Home.bEndless=false;S->Mode=FMath::Min(S->Mode,2);
	for (const auto& T:Topics())
	{
		for (FName Id:T.First) Expect(Of(Id)&&Of(Id)->Era<=T.Era,*FString::Printf(TEXT("%s comes after %s"),*T.Id.ToString(),*Id.ToString()));
		for (const auto& One:T.Hand) if (const auto* D=S->Def(One.Item);!D||D->Era>T.Era||UGenesisSave::Liquid(One.Item)) Expect(false,*FString::Printf(TEXT("%s of %s can be handed in"),*One.Item.ToString(),*T.Id.ToString()));
	}
	for (const auto& D:S->Catalog->Entries) if ((D.Group=="Build"||D.Group=="Link")&&D.Item!="PlayerHouse"&&!FGXSignal::Single(D.Item)&&!Opener(D.Item)) Expect(false,*FString::Printf(TEXT("%s belongs to a topic"),*D.Item.ToString()));
	// Every age from its first day: only what is handed in opens anything, and the great step alone ends it.
	S->Milestones.RemoveAll([](FName K){return K=="Genesis"||K.ToString().StartsWith(TEXT("learn."));});S->Core.Reset();S->Made.Reset();S->Auto.Reset();S->LearnPin=NAME_None;S->Taught=true;S->Seen.AddUnique("learn.Board");
	S->Era=1;S->HouseAt=1;
	const FName Sought=S->Seek;
	for (int32 E=2;E<UGenesisSave::LastEra;E++) Expect(Topics().ContainsByPredicate([E](const FTopic& T){return T.Era==E&&T.Finds.Num()>0;}),*FString::Printf(TEXT("age %d has a bed to learn"),E));
	Expect(MayBuild("Bench")&&MayBuild("Torch")&&!MayBuild("Kiln")&&!MayBuild("Windmill"),TEXT("on the first evening the simplest things are open and no others"));
	for (int32 E=1;E<=UGenesisSave::LastEra;E++)
	{
		S->Era=E;
		if (const auto* T=Step(E);T&&E>1) Expect(!Open(*T)&&!Tip1(*T).IsEmpty()&&!Leading(*T).Next,*FString::Printf(TEXT("the great step out of age %d waits for its topics"),E));
		if (E==2)
		{
			const auto& First1=UGenesisSession::Eras()[2].Goals[0];
			const auto* Bed1=Of("CopperBed");
			Expect(Bed1&&!Finds("CopperOre")&&Leads(&First1)==&(S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="PlayerHouse";})?Bed1->Goal:WWLore::House),TEXT("the Copper Age begins with its bed"));
			S->Milestones.Add("learn.Burner");Expect(Learned(*Bed1)&&Finds("CopperOre"),TEXT("whoever knew the generator before knows the copper bed"));
			S->Milestones.Remove("learn.Burner");
		}
		for (bool bAgain=true;bAgain;)
		{
			bAgain=false;
			for (const auto* T:Shown(E))
			{
				if (Learned(*T)||!Open(*T)) continue;
				if (const auto& Deed=T->Deed;!Deed.Item.IsNone()) WWStacks::Add(T->bAuto?S->Auto:S->Made,Deed.Item,Deed.Count);
				C->Inventory->SetStacks(T->Hand);Home.StoresAt=0;
				Give(*T,0);
				if (T->Hand.Num()>1&&Learned(*T)) Expect(false,*FString::Printf(TEXT("a part of what %s asks for is not all"),*T->Id.ToString()));
				Give(*T);
				if (!Learned(*T)) {Expect(false,*FString::Printf(TEXT("%s is learned"),*T->Id.ToString()));continue;}
				for (FName K:T->Opens) if (S->Def(K)&&!MayBuild(K)) Expect(false,*FString::Printf(TEXT("%s may be built"),*K.ToString()));
				for (FName K:T->Finds) if (!Finds(K)) Expect(false,*FString::Printf(TEXT("the bed of %s is known"),*K.ToString()));
				bAgain=true;
			}
		}
		if (Shown(E).ContainsByPredicate([&](const FTopic* T){return !Learned(*T)&&T->Id!="Gift";})) Expect(false,*FString::Printf(TEXT("all topics of age %d can be reached in it"),E));
		if (const auto* T=Step(E))
		{
			Expect(!AgeDone(),*FString::Printf(TEXT("age %d does not end by itself"),E));
			C->Inventory->SetStacks(T->Hand);Home.StoresAt=0;Give(*T);
			Expect(Reached(T->Goal)==1,*FString::Printf(TEXT("the great step out of age %d"),E));
		}
	}
	S->Milestones=Miles;S->Seen=Seen1;S->Core=Core1;S->Made=Made1;S->Auto=Auto1;S->Era=Era1;S->Mode=Mode1;S->HouseAt=Stood;S->Taught=Taught1;S->LearnPin=Pin1;S->Seek=Sought;
	Home.bEndless=Endless;Home.NoSave=Keeps;Home.StoresAt=0;Told=Told1;C->Inventory->SetStacks(Bag);Home.Sort();
	return Fail;
}
#endif
#undef SAY
#undef GX
