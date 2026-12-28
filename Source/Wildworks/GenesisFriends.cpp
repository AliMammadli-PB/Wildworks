// The two friends in the first half hour: Nigar's call in two halves, a word at the fire, over the pickaxe and when the house stands, and Rauf's voice
// once the first ore comes in by itself. While he hauls for the house and in the evening after it: what the receiver kept from before the flight, lines
// that were cut from the opening film, and his answer to each. When: GenesisFriends.h. Plan: design/ilk-30/plan.md, section 9. The answers were recorded for this, the rest was there already.
#include "GenesisFriends.h"
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#define GX(A,B,T) Tr(TEXT(A),TEXT(B),TEXT(T))
using WWFriends::ESay;

struct FGXWord{ESay Says;const TCHAR* Scene;const TCHAR* Key;}; // Key: what the save remembers it by
static const FGXWord GXWords[]={
	{ESay::Rest,TEXT("call.rest"),TEXT("Word.rest")},{ESay::Rauf,TEXT("call.Rauf"),TEXT("Call.Rauf")},{ESay::Smoke,TEXT("word.smoke"),TEXT("Word.smoke")},
	{ESay::Promise,TEXT("word.promise"),TEXT("Word.promise")},{ESay::Handle,TEXT("word.handle"),TEXT("Word.handle")},
	{ESay::Hangar,TEXT("tape.hangar"),TEXT("Tape.hangar")},{ESay::Glass,TEXT("tape.glass"),TEXT("Tape.glass")},{ESay::Table,TEXT("tape.table"),TEXT("Tape.table")},{ESay::Last,TEXT("tape.last"),TEXT("Tape.last")}};

bool UGenesisSession::ShortCall() const {return S->Seen.Contains("Call.half");}
bool UGenesisSession::KnowsOf(bool bHurt) const
{
	if (S->Seen.Contains("Call.Rauf")) return true;
	for (FName K:{FName("blue_canopy"),FName("camp"),FName("lake_house"),FName("davits"),FName("last_call")}) if (S->Notes.Contains(K)) return true;
	return !bHurt&&S->Notes.Contains("orange_canopy");
}
// The line under the goals until the search begins: why he builds first, and when he goes. The house comes before the fire (GenesisLearn.cpp, MayBuild).
FString UGenesisSession::FriendsGoal() const
{
	if (!FGXSignal::Old()) return FString();
	if (!ShortCall()||SearchOn()||KnowsOf(false)||S->Seen.Contains("Word.rest")) return FString();
	return S->HouseAt<0?GX("Nigar sağdır, Cavidandan xəbər yoxdur. Əvvəl ev, sonra axtarış","Nigar is alive, no word from Javidan. The house first, then the search","Nigar yaşıyor, Cavidan'dan haber yok. Önce ev, sonra arama")
		:GX("Nigar sağdır, Cavidandan xəbər yoxdur. Axtarış səhər başlayır","Nigar is alive, no word from Javidan. The search begins in the morning","Nigar yaşıyor, Cavidan'dan haber yok. Arama sabah başlıyor");
}
// Once a second, before the calls. A word counts as said when it has been heard to its end: cut off by a page, by death or by leaving the game it comes again.
void UGenesisSession::FriendsTick()
{
	if (!FGXSignal::Old()) return;
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (FriendSays<0&&Voice>0) OtherAt=Now;
	if (const auto* W=FriendSays<0?nullptr:&GXWords[FriendSays])
	{
		const bool bOn=!Speakers.IsEmpty()&&AiredNow==W->Scene;
		if (bOn) return;
		FriendAt=Now;
		if (AiredLast==W->Scene)
		{
			S->Seen.AddUnique(W->Key);Jot(FString(TEXT("friends,"))+W->Scene);
			if (W->Says==ESay::Rest||W->Says==ESay::Rauf) Save();
		}
		FriendSays=-1;AiredLast.Reset();
		return;
	}
	if (!ShortCall()||S->Ample()) return;
	auto Said=[&](const TCHAR* K){return S->Seen.Contains(FName(K));};
	WWFriends::FNow N;
	N.bShort=true;
	N.bQuiet=!NoSave&&!Hushed()&&ToastTime<=0&&EraShow<=3&&!IsModal();
	if (!N.bQuiet) return;
	N.Alone=Now-FriendAt;N.Still=Now-SelfEnd;N.Other=Now-OtherAt;N.Age=S->Age();N.bSearch=SearchOn();
	const FVector Me=C->GetActorLocation();
	for (const auto& U:S->Units) if (U.Live)
	{
		N.bFire|=U.Kind=="Campfire"&&FVector::DistSquared2D(U.Pos,Me)<700.*700;
		if (const auto* D=S->Def(U.Kind)) N.bPower|=D->Power>0;
	}
	N.bTalks=UWWUserSettings::Get()->SelfTalk>0;
	N.bFire&=!N.bTalks||Said(TEXT("Self.build.Campfire")); // first what he shouts as it catches
	N.bPick=S->Held=="Pick";
	N.House=S->HouseAt<0?-1:S->Time-S->HouseAt;
	const auto* Site=S->Sites.FindByPredicate([](const FGXSite& X){return X.U.Kind=="PlayerHouse";});
	const auto* Plan=S->Def("PlayerHouse");
	if (N.House>=0) N.Laid=1;
	else if (Site&&Plan)
	{
		int32 All=0,Lack=0;
		for (const auto& T:Plan->Cost) {All+=T.Count;Lack+=S->Lacks(*Site,T.Item);}
		N.Laid=float(All-Lack)/FMath::Max(1,All);
	}
	N.bDusk=Hour()>=18||Hour()<6;
	N.bHaul=Said(TEXT("Word.free"));
	N.bTower=Station.IsValid()&&FVector::DistSquared2D(Station->GetActorLocation(),Me)<1500.*1500;
	N.bAnyPage=TrailRead()>0;N.bSnow=KnowsOf(false);N.bHurt=KnowsOf(true);
	N.bRest=Said(TEXT("Word.rest"));N.bRauf=Said(TEXT("Call.Rauf"));N.bSmoke=Said(TEXT("Word.smoke"));N.bPromise=Said(TEXT("Word.promise"));N.bHandle=Said(TEXT("Word.handle"));N.bMeet=Said(TEXT("Word.meet"));
	N.bHangar=Said(TEXT("Tape.hangar"));N.bGlass=Said(TEXT("Tape.glass"));N.bTable=Said(TEXT("Tape.table"));N.bLast=Said(TEXT("Tape.last"));
	const ESay Says=WWFriends::Next(N);
	if (Says==ESay::None) return;
	if (Says==ESay::Meet)
	{
		S->Seen.AddUnique("Word.meet");Jot(TEXT("friends,meet"));FriendAt=Now;
		Feedback(GX("Cavidan görüş yeri kimi bura demişdi. Hələ heç kim yoxdur","Javidan said to meet here. Nobody has come yet","Cavidan burada buluşalım demişti. Henüz kimse yok"));ToastTime=8;
		return;
	}
	for (int32 I=0;I<UE_ARRAY_COUNT(GXWords);I++) if (GXWords[I].Says==Says&&Air(GXWords[I].Scene)) {FriendSays=I;AiredLast.Reset();}
	if (Says==ESay::Rest&&FriendSays>=0) {Feedback(GX("Qəbuledici cərəyan aldı. Nigarın yazısının qalanı:","The receiver has power. The rest of Nigar's recording:","Alıcıya elektrik geldi. Nigar'ın kaydının devamı:"));ToastTime=8;}
	if (FriendSays<0||Says<ESay::Hangar) return;
	PartLeft=2.2f;Voice=PartLeft+1; // the line on the screen is read first
	// Where each piece is from: without it a voice out of nowhere would be taken for a call.
	if (Says==ESay::Hangar) {Feedback(GX("Qəbuledicidə köhnə yazı var. Uçuş səhəri, anqarda:","The receiver holds an old recording. The hangar, the morning of the flight:","Alıcıda eski bir kayıt var. Uçuş sabahı, hangarda:"));ToastTime=8;}
	if (Says==ESay::Glass) {Feedback(GX("Köhnə yazının davamı. Təyyarədə:","More of the old recording. In the plane:","Eski kaydın devamı. Uçakta:"));ToastTime=8;}
	if (Says==ESay::Table) {Feedback(GX("Köhnə yazı. Uçuşdan əvvəl, xəritənin başında:","The old recording. Before the flight, over the map:","Eski kayıt. Uçuştan önce, haritanın başında:"));ToastTime=8;}
	if (Says==ESay::Last) {Feedback(GX("Yazının son saniyələri. Cavidan təyyarədən atılanda:","The last seconds of the recording. Javidan, as he jumps:","Kaydın son saniyeleri. Cavidan uçaktan atlarken:"));ToastTime=8;}
}
// The first ore that came in by itself: now there is time to look for them, and the search is on from here if no morning has opened it yet. False: this world knows better.
bool UGenesisSession::FriendsHaul()
{
	if (!ShortCall()||S->Notes.Contains("davits")||S->Notes.Contains("last_call")) return false;
	S->Seen.AddUnique("Word.free");S->Seen.AddUnique("SearchSaid");
	if (!SearchOn()) S->SearchAt=S->Time;
	FriendAt=C->GetWorld()->GetTimeSeconds()-12; // Rauf eight seconds after the line on the screen
	Feedback(GX("Filiz özü yığılır. İndi Nigarla Cavidanı axtarmağa vaxtın var","The ore gathers by itself. Now you have time to look for Nigar and Javidan","Cevher kendi birikiyor. Artık Nigar ile Cavidan'ı aramaya vaktin var"));ToastTime=8;
	return true;
}
// Part of -gxeratest: the recordings are there, the words are kept by a save, a world from before hears none of this.
void UGenesisSession::FriendsTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS FRIENDS ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS FRIENDS FAIL: %s"),What);}};
	for (const TCHAR* Id:{TEXT("D030a"),TEXT("D030b"),TEXT("D012"),TEXT("D013"),TEXT("D014"),TEXT("D015"),TEXT("D016"),TEXT("D018"),TEXT("D028"),TEXT("D038"),TEXT("D041"),TEXT("D056"),TEXT("D057")}) Expect(Spoken(TEXT("Tale"),Id)!=nullptr,*FString::Printf(TEXT("%s is recorded"),Id));
	for (const TCHAR* Id:{TEXT("lonely_1"),TEXT("lonely_3"),TEXT("story_tape_hangar"),TEXT("story_tape_glass"),TEXT("story_tape_table"),TEXT("story_tape_last")}) Expect(Spoken(TEXT("Self"),Id)!=nullptr,*FString::Printf(TEXT("%s is recorded"),Id));
	const auto Seen1=S->Seen;const auto Notes1=S->Notes;const float Began=S->SearchAt,Alone1=FriendAt,Toast1=ToastTime;
	S->Seen.Reset();S->Notes.Reset();S->SearchAt=-1;
	Expect(FriendsGoal().IsEmpty()&&!FriendsHaul()&&!SearchOn(),TEXT("a world from before hears none of it"));
	S->Seen.Add("Call.half");
	Expect(!FriendsGoal().IsEmpty(),TEXT("a new one says why he builds first"));
	Expect(FriendsHaul()&&SearchOn()&&MayLie("orange_canopy")&&FriendsGoal().IsEmpty(),TEXT("the first ore opens the search, and the pages lie there"));
	TArray<uint8> Bytes;
	UGameplayStatics::SaveGameToMemory(S,Bytes);
	const auto* Read=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromMemory(Bytes));
	Expect(Read&&Read->Seen.Contains("Call.half")&&Read->Seen.Contains("Word.free")&&Read->SearchAt>=0,TEXT("a save keeps it"));
	S->Notes.Add("orange_canopy");Expect(KnowsOf(false)&&!KnowsOf(true),TEXT("her page tells of the snow, not of the leg"));
	S->Notes.Add("davits");Expect(!FriendsHaul(),TEXT("whoever knows that they got away is not sent to look for them"));
	for (const auto& W:GXWords) {const bool bAired=Air(W.Scene);Hush();Expect(bAired,*FString::Printf(TEXT("%s is a scene"),W.Scene));}
	S->Seen=Seen1;S->Notes=Notes1;S->SearchAt=Began;FriendAt=Alone1;ToastTime=Toast1;
#endif
}
#undef GX
