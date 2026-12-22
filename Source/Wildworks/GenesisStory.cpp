// What leads the player on beside the eras: how much the pack holds, the side goals that make it larger, the orders after
// the end, and the messages the observatory's engineer left on the radio, one for each era. The voices are made by
// Tools/tale_voice.py from the same words; it says how long the slot of each message has to be.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
#define SAY(A,E,T) TEXT(A),TEXT(E),TEXT(T)

// ---- the pack
int32 UGenesisSession::PackRoom() const
{
	int32 N=200+50*S->Era;
	for (const auto& Side:SideGoals()) N+=Reached(Side.Goal)>=Side.Goal.Count?25:0;
	return N;
}
int32 UGenesisSession::Carried() const
{
	int32 N=0;
	for (const auto& T:C->Inventory->GetStacks()) if (T.Item!="Axe"&&T.Item!="Pick"&&T.Item!="Lantern") N+=T.Count;
	return N;
}
bool UGenesisSession::Fits(int32 N)
{
	if (bEndless||Carried()+N<=PackRoom()) return true;
	Feedback(GX("Çanta doludur. Sandıq qur və ya nəsə at","The pack is full. Build a chest or drop something","Çanta dolu. Sandık kur ya da bir şey bırak"));
	return false;
}
void UGenesisSession::Unload(TArray<FWWStack>& From)
{
	int32 Free=bEndless?MAX_int32:PackRoom()-Carried();
	if (!From.IsEmpty()&&Free<=0) {Fits(1);return;}
	for (int32 I=From.Num()-1;I>=0&&Free>0;I--)
	{
		const int32 N=FMath::Min(Free,From[I].Count);
		C->Inventory->Add(From[I].Item,N);
		Free-=N;
		if ((From[I].Count-=N)<=0) From.RemoveAt(I);
	}
}

// ---- beside the road
const TArray<UGenesisSession::FGXSide>& UGenesisSession::SideGoals()
{
	static const TArray<FGXSide> List={
		{0,{"Roast",1,false,SAY("Ov et, əti tonqalda qızart","Hunt, and roast the meat on a campfire","Avlan, eti kamp ateşinde kızart")}},
		{1,{"Lantern",1,false,SAY("Fənər düzəlt: gecə yol görünsün","Make a lantern to see by at night","Fener yap: gece yolu göster")}},
		{1,{"Chest",3,false,SAY("Üç sandıq qur","Build three chests","Üç sandık kur")}},
		{3,{"IronOre",400,true,SAY("Mədənlər 400 dəmir filizi çıxarsın","Let miners dig 400 iron ore","Madenler 400 demir cevheri çıkarsın")}},
		{4,{"Belt2",6,false,SAY("Altı sürətli konveyer çək","Lay six fast belts","Altı hızlı bant çek")}},
		{4,{"Platform",12,false,SAY("Havada on iki meydança qur","Raise a deck of twelve platforms","On iki platform kur")}},
		{5,{"Lamp",6,false,SAY("Zavodu altı lampa ilə işıqlandır","Light the factory with six lamps","Fabrikayı altı lambayla aydınlat")}},
		{5,{"Battery",4,false,SAY("Külək zəifləyəndə güc versin: dörd batareya","Four batteries for when the wind drops","Rüzgâr düşünce için dört batarya")}},
		{5,{"Concrete",100,true,SAY("Yığım maşını 100 beton hazırlasın","Let an assembler make 100 concrete","Montaj makinesi 100 beton yapsın")}},
		{5,{"Sorter",2,false,SAY("İki süzgəcli bölücü ilə yükü çeşidlə","Sort a mixed belt with two filter splitters","Karışık bandı iki filtreli ayırıcıyla ayır")}},
		{5,{"Tank",2,false,SAY("İki maye çəni qur: su ehtiyatı","Build two tanks to keep water in reserve","İki sıvı tankı kur: su yedeği")}},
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
	for (const auto& Side:SideGoals()) if (Side.Era<=S->Age()&&Reached(Side.Goal)<Side.Goal.Count) return &Side.Goal;
	return nullptr;
}
// Metal, chemistry, electronics: each line asks for the next thing on it, and half as much again every time round.
UGenesisSession::FGXGoal UGenesisSession::Order(int32 Line) const
{
	static const FName What[3][4]={{"Plate","Gear","Cable","Motor"},{"Concrete","Plastic","Filter","Seed"},{"Silicon","Circuit","Computer","NeuralChip"}};
	static const int32 Many[3][4]={{300,200,300,120},{300,300,100,40},{300,250,60,100}};
	const int32 N=S->OrderDone[Line];
	return {What[Line][N%4],Many[Line][N%4]*(2+N/4)/2,true,TEXT(""),TEXT(""),TEXT("")};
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
void UGenesisSession::Speak(int32 N)
{
	if (!TaleList().IsValidIndex(N)||!Told(N)) return;
	N=TaleOf(N);
	Speech=N;Voice=3*TaleList()[N].Slot;
	if (Radio) Radio->Stop();
	Radio=nullptr;
	const FString Sound=FString::Printf(TEXT("Tale%s%d"),*Tr(TEXT("AZ"),TEXT("EN"),TEXT("TR")),N);
	if (auto* Wave=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Tale/%s.%s"),*Sound,*Sound),nullptr,LOAD_NoWarn|LOAD_Quiet))
		Radio=UGameplayStatics::SpawnSound2D(C,Wave,.9f,1,0,nullptr,false,false);
}
void UGenesisSession::Tales(float Dt)
{
	if (const bool Now=!bEndless&&Carried()>PackRoom();Now!=bHeavy)
	{
		bHeavy=Now;C->ApplySpeed();
		if (bHeavy) {Feedback(GX("Çanta çox ağırdır: qaçmaq olmur","The pack is too heavy to run with","Çanta çok ağır: koşamazsın"));ToastTime=5;}
	}
	// The next message comes a few seconds after its era has begun, once nothing else is being said or shown.
	const bool Due=S->Heard<=S->Era||(S->Heard==UGenesisSave::LastEra+1&&S->Milestones.Contains("Genesis"));
	if (!Due||NoSave||Intro>0||Voice>0||Finale>0||EraShow>3||IsModal()||C->bMenu) {TaleWait=0;return;}
	if ((TaleWait+=Dt)<5) return;
	TaleWait=0;S->Heard++;
	Speak(S->Heard-1);
}
#undef SAY
#undef GX
