// What leads the player on beside the eras: how much the pack holds, the side goals that make it larger, the orders after
// the end, and when the messages the observatory's engineer left on the radio come, one for each era. What they say: GenesisTalk.cpp.
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
#define SAY(A,E,T) TEXT(A),TEXT(E),TEXT(T)

// ---- the pack
int32 UGenesisSession::PackRoom() const
{
	int32 N=30+5*S->Era+(S->Gift(0)==1?5:0); // a page of the window; later ages know more kinds of things, and each takes a slot
	for (const auto& Side:SideGoals()) N+=Reached(Side.Goal)>=Side.Goal.Count?1:0;
	return N;
}
int32 UGenesisSession::Carried() const
{
	int32 N=0;
	for (const auto& T:C->Inventory->GetStacks()) if (T.Item!="Axe"&&T.Item!="Pick"&&T.Item!="Lantern") N+=T.Count;
	return N;
}
int32 UGenesisSession::SlotsOf(const TArray<FWWStack>& What)
{
	int32 N=0;
	for (const auto& T:What) N+=SlotsFor(T.Count);
	return N;
}
int32 UGenesisSession::PackUsed() const {return SlotsOf(C->Inventory->GetStacks());}
// The pack itself keeps one count for each thing. What the windows show of it is cut into slots here, so that a save knows nothing of them
// and one from before the slots loses nothing: 52 leaves are two slots now.
TArray<UGenesisSession::FPackSlot> UGenesisSession::PackSlots() const
{
	TArray<FPackSlot> Out;
	const auto& Bag=C->Inventory->GetStacks();
	const int32 Most=bEndless?MAX_int32:SlotMost;
	for (int32 I=0;I<Bag.Num();I++) for (int32 Left=Bag[I].Count;Left>0;Left-=FMath::Min(Left,Most)) Out.Add({I,FMath::Min(Left,Most)});
	return Out;
}
// The creative game: nothing is gathered or crafted. All eras are open from the start, and whatever is built, given to a machine or thrown away
// is back in the pack at once, so that everything else in the game goes on by its own rules: wires, belts, beds of ore.
void UGenesisSession::Provide()
{
	if (!S->Ample()) return;
	if (!bEndless||S->Era<UGenesisSave::LastEra)
	{
		bEndless=true;
		S->Era=S->Chapter=UGenesisSave::LastEra;
		S->Heard=FMath::Max(S->Heard,1+UGenesisSave::LastEra); // the messages of the eras are for those who walk through them
		Sort();
	}
	static const TSet<FName> Single={"Axe","Pick","Lantern","Coat","Raft","Rowboat","Truck"},Never={"Station","Burnt","FishBurnt"};
	for (const auto& D:S->Catalog->Entries)
	{
		if ((D.Group!="Raw"&&D.Group!="Craft"&&D.Group!="Part")||Never.Contains(D.Item)) continue;
		if (const int32 Lack=(Single.Contains(D.Item)?1:EndlessMost)-C->Inventory->CountOf(D.Item);Lack>0) C->Inventory->Add(D.Item,Lack);
	}
}
int32 UGenesisSession::RoomFor(FName K) const
{
	if (bEndless) return MAX_int32;
	const int32 Has1=C->Inventory->CountOf(K);
	return FMath::Max(0,PackRoom()-PackUsed())*SlotMost+SlotsFor(Has1)*SlotMost-Has1; // the free slots, and what still goes into its own last one
}
bool UGenesisSession::Fits(int32 N,FName K,FName Says)
{
	if (N<=RoomFor(K)) return true;
	NoRoom(Says);
	return false;
}
// The first of all these that has no place any more once those before it are in; nothing if they all go in.
FWWStack UGenesisSession::TooMuch(const TArray<FWWStack>& What) const
{
	if (bEndless) return {};
	TArray<FWWStack> Of;
	for (const auto& T:What) if (T.Count>0) WWStacks::Add(Of,T.Item,T.Count);
	int32 Free=PackRoom()-PackUsed();
	for (const auto& T:Of)
	{
		const int32 Has1=C->Inventory->CountOf(T.Item),More=SlotsFor(Has1+T.Count)-SlotsFor(Has1);
		if (More>0&&(Free-=More)<0) return T;
	}
	return {};
}
bool UGenesisSession::FitsAll(const TArray<FWWStack>& What,FName Says)
{
	const FWWStack Over=TooMuch(What);
	if (Over.Item.IsNone()) return true;
	NoRoom(Says);
	return false;
}
// He says it and it is written. What did not fit stays where it is: nothing is ever laid at his feet.
void UGenesisSession::NoRoom(FName Says)
{
	Self(Says);
	if (S->Sites.ContainsByPredicate([](const FGXSite& P){return P.U.Kind=="PlayerHouse";}))
	{
		Feedback(GX("Çantada yer yoxdur. Yükü evin planına apar, sonra qayıt","There is no room in the pack. Take the load to the plan of the house, then come back","Çantada yer yok. Yükü evin planına götür, sonra dön"));
		return;
	}
	Feedback(GX("Çantada yer yoxdur. Sandıq qur və ya nəsə at","There is no room in the pack. Build a chest or drop something","Çantada yer yok. Sandık kur ya da bir şey bırak"));
}
bool UGenesisSession::FitsMade(const FGenesisDef& D)
{
	if (bEndless) return true;
	auto After=C->Inventory->GetStacks();
	const int32 Before=SlotsOf(After);
	for (const auto& T:D.Cost) WWStacks::Add(After,T.Item,-FMath::Min(T.Count,WWStacks::Count(After,T.Item))); // the rest comes out of chests
	WWStacks::Add(After,D.Item,1);
	if (SlotsOf(After)<=FMath::Max(PackRoom(),Before)) return true;
	NoRoom("full");
	return false;
}
FVector UGenesisSession::FeetSpot() const
{
	const FVector Here=(Aboard||C->bSwim)&&!C->Stood.IsZero()?C->Stood:C->GetActorLocation();
	FHitResult Below;FCollisionQueryParams Q(NAME_None,true,C);SkipGround(Q,Here);
	return C->GetWorld()->LineTraceSingleByChannel(Below,Here,Here-FVector(0,0,6000),ECC_WorldStatic,Q)?Below.ImpactPoint:Here-FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}
void UGenesisSession::Stow(FName K,int32 N)
{
	if (N>0) C->Inventory->Add(K,N);
}
void UGenesisSession::Unload(TArray<FWWStack>& From)
{
	for (int32 I=From.Num()-1;I>=0;I--)
	{
		const int32 N=FMath::Min(RoomFor(From[I].Item),From[I].Count);
		if (N>0) C->Inventory->Add(From[I].Item,N);
		if ((From[I].Count-=N)<=0) From.RemoveAt(I);
	}
	if (!From.IsEmpty()) Fits(1,From.Last().Item); // the rest stays where it was
}

// ---- beside the road
const TArray<UGenesisSession::FGXSide>& UGenesisSession::SideGoals()
{
	static const TArray<FGXSide> List={
		{0,{"Trap",1,false,SAY("Tələ qur: sən işləyəndə ət özü gəlsin","Set a trap: meat comes by itself while you work","Tuzak kur: sen çalışırken et kendiliğinden gelsin")}},
		{0,{"Campfire",1,false,SAY("Evin yanında tonqal qur və yandır: ət orada bişir","Build a campfire beside the house and light it: meat is roasted there","Evin yanında kamp ateşi kur ve yak: et orada pişer")}},
		{0,{"Roast",1,false,SAY("Ov et, əti tonqalda qızart","Hunt, and roast the meat on a campfire","Avlan, eti kamp ateşinde kızart")}},
		{0,{"FishTrap",1,false,SAY("Balıq səbətini dayaz suya qoy","Set a fish basket in shallow water","Balık sepetini sığ suya koy")}},
		{1,{"Lantern",1,false,SAY("Fənər düzəlt: gecə yol görünsün","Make a lantern to see by at night","Fener yap: gece yolu göster")}},
		{1,{"Chest",3,false,SAY("Üç sandıq qur","Build three chests","Üç sandık kur")}},
		{1,{"DriedMeat",4,false,SAY("Laqunun duzu ilə ət qurut: uzun yolun yeməyi","Dry meat with salt from the lagoon: food for a long road","Lagünün tuzuyla et kurut: uzun yolun yemeği")}},
		{3,{"IronOre",400,true,SAY("Mədənlər 400 dəmir filizi çıxarsın","Let miners dig 400 iron ore","Madenler 400 demir cevheri çıkarsın")}},
		{4,{"Belt2",6,false,SAY("Altı sürətli konveyer çək","Lay six fast belts","Altı hızlı bant çek")}},
		{4,{"Forester",1,false,SAY("Ağaclığın içində meşə stansiyası qur: odun baltasız gəlsin","Build a forester among the firs: wood without the axe","Köknarların arasına orman istasyonu kur: baltasız odun")}},
		{4,{"Platform",12,false,SAY("Havada on iki meydança qur","Raise a deck of twelve platforms","On iki platform kur")}},
		{5,{"TruckStop",2,false,SAY("İki dayanacaq qur, yük maşınına yolu göstər: sonra özü daşıyacaq","Build two truck stops and show a truck the way: then it carries by itself","İki durak kur, kamyona yolu göster: sonra kendisi taşır")}},
		{5,{"Ropeway",1,false,SAY("Dağın üstündən kanat yolu çək","Run a cable way over the mountain","Dağın üzerinden teleferik hattı çek")}},
		{5,{"Greenhouse",1,false,SAY("İstixana qur, su borusu çək: lif və giləmeyvə özü gəlsin","Build a greenhouse and pipe water to it: fibre and berries by themselves","Sera kur, su borusu çek: lif ve böğürtlen kendiliğinden gelsin")}},
		{5,{"Lamp",6,false,SAY("Zavodu altı lampa ilə işıqlandır","Light the factory with six lamps","Fabrikayı altı lambayla aydınlat")}},
		{5,{"Battery",4,false,SAY("Külək zəifləyəndə güc versin: dörd batareya","Four batteries for when the wind drops","Rüzgâr düşünce için dört batarya")}},
		{5,{"Concrete",100,true,SAY("Yığım maşını 100 beton hazırlasın","Let an assembler make 100 concrete","Montaj makinesi 100 beton yapsın")}},
		{5,{"Sorter",2,false,SAY("İki süzgəcli bölücü ilə yükü çeşidlə","Sort a mixed belt with two filter splitters","Karışık bandı iki filtreli ayırıcıyla ayır")}},
		{5,{"Tank",2,false,SAY("İki maye çəni qur: su ehtiyatı","Build two tanks to keep water in reserve","İki sıvı tankı kur: su yedeği")}},
		{6,{"BatteryS",1,false,SAY("Quru torpağın kükürdündən böyük batareya yığ","Build a big battery from the sulfur of the dry land","Kurak toprağın kükürdünden büyük batarya yap")}},
		{6,{"Filter",40,true,SAY("Maşınlar 40 filtr yığsın","Let machines make 40 filters","Makineler 40 filtre yapsın")}},
		{7,{"Belt3",6,false,SAY("Altı ekspres konveyer çək","Lay six express belts","Altı ekspres bant çek")}},
		{7,{"Air",2,false,SAY("Uzaq yataqdan iki dronla yük daşı","Fly loads from a far bed with two drones","Uzak yataktan iki dronla yük taşı")}},
		{8,{"Circuit",600,true,SAY("Cəmi 600 mikrosxem yığ","Make 600 circuits in all","Toplam 600 mikroçip yap")}},
		{9,{"Fusion",1,false,SAY("Sintez reaktoru qur: sudan 600 kW","Build a fusion reactor: 600 kW out of water","Füzyon reaktörü kur: sudan 600 kW")}},
		{9,{"Seed",60,true,SAY("60 meşə kapsulu yığ: vadi yenidən əkilsin","Make 60 forest capsules to plant the valley again","60 orman kapsülü yap: vadi yeniden ekilsin")}}};
	return List;
}
const UGenesisSession::FGXGoal* UGenesisSession::NextSide() const
{
	for (const auto& Side:SideGoals()) if (Side.Era<=S->Age()&&!S->Kept(Side.Goal.Item)&&!(S->Def(Side.Goal.Item)&&Shut(*S->Def(Side.Goal.Item)))&&Reached(Side.Goal)<Side.Goal.Count) return &Side.Goal; // not what he may not build yet
	return nullptr;
}
// Metal, chemistry, electronics: each line asks for the next thing on it, and half as much again every time round.
UGenesisSession::FGXGoal UGenesisSession::Order(int32 Line) const
{
	static const FName What[3][4]={{"Plate","Gear","Cable","Motor"},{"Concrete","Plastic","Filter","Seed"},{"Silicon","Circuit","Computer","NeuralChip"}};
	static const int32 Many[3][4]={{300,200,300,120},{300,300,100,40},{300,250,60,100}};
	const int32 N=S->OrderDone[Line],At=N%4==3&&S->Kept(What[Line][3])?0:N%4; // what is not known yet is not asked for
	return {What[Line][At],Many[Line][At]*(2+N/4)/2,true,TEXT(""),TEXT(""),TEXT("")};
}
int32 UGenesisSession::Filled(int32 Line) const {return FMath::Max(0,WWStacks::Count(S->Auto,Order(Line).Item)-S->OrderFrom[Line]);}
void UGenesisSession::Orders()
{
	if (!S->Milestones.Contains("Genesis")) return;
	for (int32 I=0;I<3;I++)
	{
		const FGXGoal Open=Order(I);
		// A save whose open order asked for another thing (the fourth of the second line was fuel) counted from that thing's number.
		S->OrderFrom[I]=FMath::Min(S->OrderFrom[I],WWStacks::Count(S->Auto,Open.Item));
		if (Filled(I)<Open.Count) continue;
		S->OrderDone[I]++;
		S->OrderFrom[I]=WWStacks::Count(S->Auto,Order(I).Item);
		Feedback(FString::Printf(TEXT("%s   %d %s      %s   +%.0f %%"),*GX("Sifariş hazırdır","Order filled","Sipariş tamam"),Open.Count,*Name(Open.Item),*GX("Maşınlar","Machines","Makineler"),100*(S->Boost()-1)));
		ToastTime=6;
		C->Sound(C->UiSelect,1.f);C->Sound(C->ForgeSounds,.7f);
		Save();
	}
}

// ---- the radio
const TArray<UGenesisSession::FGXTale>& UGenesisSession::TaleList()
{
	static const TArray<FGXTale> List={
#include "GenesisTales.inl"
	};
	return List;
}
void UGenesisSession::Speak(int32 N,bool bFirst)
{
	if (!TaleList().IsValidIndex(N)||!Told(N)) return;
	N=TaleOf(N);
	if (Air(FString::Printf(TEXT("tale.%d"),N),bFirst)) Speech=N;
}
void UGenesisSession::Tales(float Dt)
{
	if (const bool Now=!bEndless&&PackUsed()>PackRoom();Now!=bHeavy)
	{
		bHeavy=Now;C->ApplySpeed();
		if (bHeavy) {Self("heavy");Feedback(GX("Çanta çox ağırdır: qaçmaq olmur","The pack is too heavy to run with","Çanta çok ağır: koşamazsın"));ToastTime=5;}
	}
	// What a free GENESIS does about the smoke, in its own words.
	if (S->JustHeld&&!NoSave&&ToastTime<=0)
	{
		if (const int32* At=S->Index.Find(S->JustHeld);At&&S->Units.IsValidIndex(*At))
		{
			const FString Which=Name(S->Units[*At].Kind),Now1=FString::FromInt(FMath::RoundToInt32(S->Air));
			Feedback(GX("Dayandırdım: {machine}. Hava {n}. Filtr qoy, dərhal işə salım.","I stopped: {machine}. Air {n}. Fit a filter and I will start it at once.","Durdurdum: {machine}. Hava {n}. Filtre tak, hemen çalıştırayım.").Replace(TEXT("{machine}"),*Which).Replace(TEXT("{n}"),*Now1));ToastTime=9;
		}
		S->JustHeld=0;
	}
	if (S->Helpless&&!(S->AirSaid&4)&&!NoSave&&ToastTime<=0)
	{
		S->AirSaid|=4;
		Feedback(GX("Hava təhlükəlidir. Bu maşınları dayandırsam, şəbəkə sönəcək. Dayandırmıram. Filtr qoy.","The air is dangerous. If I stop these machines, the grid goes down. I am not stopping them. Fit filters.","Hava tehlikeli. Bu makineleri durdurursam şebeke çöker. Durdurmuyorum. Filtre tak."));ToastTime=10;
	}
	// What the valley's air has come to is said once each way.
	if (const int32 Bit=S->Air>80&&S->Milestones.Contains("ClearPass")?1:S->Air<35?2:0;Bit&&!(S->AirSaid&Bit)&&(!NoSave||bGuest)&&Intro<=0&&Voice<=0&&ToastTime<=0&&!IsModal())
	{
		S->AirSaid|=Bit;
		Feedback(Bit==1?GX("Hava təmizlənib, quşlar qayıdıb","The air is clean and the birds are back","Hava temizlendi, kuşlar döndü")
			:GX("Tüstü vadidən çıxmır. Sevdanın vaxtında da belə başlamışdı. Bacalara filtr qoy","The smoke no longer leaves the valley. In Sevda's time it began like this too. Put filters in the chimneys","Duman vadiden çıkmıyor. Sevda'nın zamanında da böyle başlamıştı. Bacalara filtre koy"));
		ToastTime=10;
	}
	// The next message comes a few seconds after its era has begun, once nothing else is being said or shown.
	const bool Due=S->Heard<=S->Era||(S->Heard==UGenesisSave::LastEra+1&&S->Milestones.Contains("Genesis"));
	if (!Due||(NoSave&&!bGuest)||Intro>0||Voice>0||Finale>0||EraShow>3||IsModal()||C->bMenu) {TaleWait=0;return;}
	if ((TaleWait+=Dt)<5) return;
	TaleWait=0;S->Heard++;
	Speak(S->Heard-1,true);
	for (int32 N=0;N<S->Places.Num();N++)
		if (S->Places[N].Radius>0&&!S->Found.Contains(N)&&S->SignalFrom[N]==S->Heard-1)
		{
			Feedback(GX("Yeni siqnal var. Yerini pusula göstərir:   ","A new signal. The compass shows where:   ","Yeni bir sinyal var. Yerini pusula gösterir:   ")+WWKeySays("Page"));ToastTime=9;
			break;
		}
}
// ---- the gifts of four ages: one of two, taken in the factory window
const TCHAR* const (&UGenesisSession::GiftText(int32 I,int32 Way))[3]
{
	static const TCHAR* const Text[4][2][3]={
		{{SAY("Çantada 5 slot artıq olur","The pack has 5 more slots","Çantada 5 slot fazla olur")},{SAY("Balta və külüng 50 % çox verir","Axe and pick give 50 % more","Balta ve kazma %50 fazla verir")}},
		{{SAY("Mədənlər 20 % sürətli işləyir","Miners work 20 % faster","Madenler %20 hızlı çalışır")},{SAY("Külək generatorları 25 % çox güc verir","Wind turbines give 25 % more power","Rüzgâr türbinleri %25 fazla güç verir")}},
		{{SAY("Maşınlar 15 % az elektrik işlədir","Machines draw 15 % less power","Makineler %15 az elektrik harcar")},{SAY("Generatorlar 25 % az yandırır","Generators burn 25 % less","Jeneratörler %25 az yakıt yakar")}},
		{{SAY("Yığım maşınları 20 % sürətli işləyir","Assemblers work 20 % faster","Montaj makineleri %20 hızlı çalışır")},{SAY("Tikinti 60 m uzaqdakı sandıqlardan da götürür","Building takes from chests up to 60 m away","İnşaat 60 m uzaktaki sandıklardan da alır")}}};
	return Text[I][Way];
}
void UGenesisSession::TakeGift(int32 Way)
{
	const int32 I=S->OpenGift();
	if (I<0||Way<0||Way>1||!FGXCoop::Get().Agree(FName("Gift",I+1),Way)) return;
	S->Gifts.SetNumZeroed(4);S->Gifts[I]=Way+1;
	StoresAt=0;
	const auto& Line=GiftText(I,Way);
	Feedback(Tr(Line[0],Line[1],Line[2]));C->Sound(C->UiSelect,.9f);
	Save();
}
#undef SAY
#undef GX
