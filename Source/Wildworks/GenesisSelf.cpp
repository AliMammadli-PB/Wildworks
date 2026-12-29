// Ali talks to himself: he names what he picks up and makes, says what comes next, warns, swears when it hurts and when he has done
// something stupid. The game only tells that something happened (Self("full")); what he says, and whether he says anything, is decided here.
// The lines are Tools/ali.json, brought in by Tools/self_lines.py (GenesisSelf.inl); a recording of each, where there is one, is
// /Game/Genesis/Self/<id>_<AZ|EN|TR>. Without one the words are only read. The triggers are listed in design/ilkin/hadiseler.md.
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "WWDiary.h"
#include "Camera/CameraComponent.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Sound/SoundBase.h"

const TArray<UGenesisSession::FGXSelf>& UGenesisSession::SelfLines()
{
	static const TArray<FGXSelf> List=[]
	{
		TArray<FGXSelf> All={
#include "GenesisSelf.inl"
		};
		// What he said to the story before this one.
		if (!FGXSignal::Old()) All.RemoveAll([](const FGXSelf& L){return FCString::Strncmp(L.Id,TEXT("story_"),6)==0||FCString::Strcmp(L.Id,TEXT("see_canopy_1"))==0;});
		return All;
	}();
	return List;
}
static const TArray<int32>* GXSelfOf(FName On)
{
	static const TMap<FName,TArray<int32>> Of=[]
	{
		TMap<FName,TArray<int32>> M;
		const auto& List=UGenesisSession::SelfLines();
		for (int32 I=0;I<List.Num();I++) M.FindOrAdd(FName(List[I].On)).Add(I);
		return M;
	}();
	return Of.Find(On);
}
// Is there a recording of this line? In any language: where there is none of the player's own, the Azerbaijani one is heard (Spoken).
static bool GXAloud(const TCHAR* Id)
{
	static TMap<FString,bool> Known;
	if (const bool* Is=Known.Find(Id)) return *Is;
	return Known.Add(Id,FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Genesis/Self/%s_AZ"),Id)));
}
// What stops him in his work: no room in the pack, something wanting. Of this he speaks every time it stops him, not only now and then.
static bool GXStops(FName On) {return On=="full"||On=="missing"||On.ToString().StartsWith(TEXT("lack."));}
// 0 pain, 1 danger and mistakes, 2 teaching (once in a world), 3 chatter
int32 UGenesisSession::SelfRank(FName On)
{
	const FString K=On.ToString();
	if (K.StartsWith(TEXT("hurt."))||K==TEXT("die")) return 0;
	if (K.StartsWith(TEXT("again."))) return 3;
	for (const TCHAR* Head:{TEXT("goal."),TEXT("era."),TEXT("take."),TEXT("make."),TEXT("build."),TEXT("see."),TEXT("first."),TEXT("story."),TEXT("house."),TEXT("start")}) if (K.StartsWith(Head)) return 2;
	static const TSet<FString> Talk={TEXT("chop"),TEXT("fell"),TEXT("hunt.start"),TEXT("hunt.hit"),TEXT("hunt.kill"),TEXT("roast"),TEXT("eat"),
		TEXT("rain"),TEXT("thunder"),TEXT("snow"),TEXT("heat"),TEXT("wind"),TEXT("night"),TEXT("morning"),TEXT("fire"),TEXT("idle"),TEXT("lonely"),TEXT("works"),TEXT("stopped"),TEXT("drive"),TEXT("sail")};
	return Talk.Contains(K)?3:1;
}
// Every line belongs to a moment. It is said within a breath of the deed or not at all: nothing stands in a row behind it, so he never
// speaks of a deer when the player has long run past, nor of three things one after the other. A lesson that found no room stays unsaid
// and comes with the next deed of its kind. Quiet: seconds he must have been silent; Again: before he says a thing of this kind once
// more; Wait: how long the few that happen only once (an age, the first night) may wait for the end of the sentence before.
struct FGXRest{float Quiet,Again,Wait=0;};
static FGXRest GXRest(FName On,int32 Rank,int32 Much)
{
	const FString K=On.ToString();
	const bool bMuch=Much>2; // "much": shorter silences, and a word over every blow
	if (Rank==0) return {0,On=="hurt.cry"?.8f:5};
	if (Rank==1)
	{
		static const TSet<FName> Now1={"tree.falls.here","boar.charges","boar.warns","swim.tired","woke","bag","friend.in","friend.out","friend.down"};
		static const TSet<FName> Grave={"low.health","freeze","smoke","dark","dark.mine","wolf.near"};
		if (Now1.Contains(On)) return {0,25};
		if (Grave.Contains(On)||On=="starve") return {0,On=="starve"?55.f:120}; // it takes nine minutes to die of it, and he is to hear of it all the while
		if (On=="low.food") return {2,60};
		if (On=="bag.full") return {.5f,Much<2?120.f:45}; // not over every blow: one goes on striking
		if (GXStops(On)) return Much<2?FGXRest{4,45}:FGXRest{1.5f,9};
		if (On=="wrong") return {4,bMuch?12.f:240};
		if (K.StartsWith(TEXT("chess."))) // GenesisChess.cpp, ChessMood: he sits there for a long time, and talks a good deal
		{
			static const TMap<FName,FGXRest> At={{"chess.sit",{0,0}},{"chess.win",{0,0}},{"chess.lose",{0,0}},{"chess.resign",{0,0}},{"chess.draw",{0,0}},
				{"chess.blunder",{4,15}},{"chess.lost",{5,20}},{"chess.took",{12,45}},{"chess.gift",{10,60}},{"chess.good",{15,60}},{"chess.slip",{15,50}},
				{"chess.pressed",{22,70}},{"chess.losing",{22,120}},{"chess.winning",{22,120}},{"chess.long",{25,80}}};
			const FGXRest* Its=At.Find(On);
			const float Slow=Much<2?2.f:bMuch?.6f:1.f;
			return Its?FGXRest{Its->Quiet*Slow,Its->Again*Slow}:FGXRest{20,60};
		}
		return {bMuch?0.f:12,bMuch?25.f:300};
	}
	if (Rank==3)
	{
		static const TSet<FName> Rare={"idle","lonely","drive","sail","works"};
		return {On=="idle"?5:bMuch?25.f:90,Rare.Contains(On)?1800.f:bMuch?90.f:420};
	}
	static const TSet<FName> Great={"make.Axe","make.Computer","build.Campfire","build.Kiln","build.Windmill","build.Miner","take.Station","see.wreck","see.mine","see.lighthouse","see.mast","see.canopy","see.house","see.wolf","first.notch"};
	if (On=="start"||On=="see.note") return {0,0};
	if (On=="first.thunder") return {3,0,2}; // startled ten seconds late is not startled
	if (K.StartsWith(TEXT("story."))||On=="build.PlayerHouse") return {1,0,30}; // the house stands: he waits for whoever speaks, and is before the word to his friends (WWFriends, Still>=4)
	if (K.StartsWith(TEXT("house."))) return {2,0,6};
	if (K.StartsWith(TEXT("era."))) return {bMuch?3.f:12,0,40};
	if (Great.Contains(On)) return {3,0};
	if (K.StartsWith(TEXT("first."))) return {3,0,8};
	if (K.StartsWith(TEXT("goal."))) return {bMuch?5.f:20,0};
	return {bMuch?4.f:12,0};
}
// He speaks of what has been seen and heard, not over it: so long the thing itself is heard before he begins. The line is chosen at once
// and holds its place; if something worse happens meanwhile, it is never begun. Pain and a beast that charges wait for nothing.
static float GXLead(FName On)
{
	static const TMap<FName,float> Of={{"thunder",2.6f},{"first.thunder",2.6f}, // the clap is loudest for its first three seconds
		{"fell",1.2f},{"first.fell",1.2f},                                     // the trunk has come down, and the branches after it
		{"wolf.near",.9f},{"boar.warns",1.3f},{"dark",.4f},                    // it growls, it snorts
		{"hunt.hit",.35f},{"hunt.kill",1.3f},{"first.kill",1.6f},{"hurt.raw",2.9f}, // the beast goes down; the raw meat has to be swallowed first
		{"chess.blunder",.5f},{"chess.slip",.5f},{"chess.lost",.6f},{"chess.took",.4f},{"chess.good",.5f},{"chess.gift",.7f},{"chess.win",.5f},{"chess.lose",.6f}, // the piece is put down first
		{"no.fuel",1.2f},{"overload",.6f},{"build.Door",.9f},{"build.PlayerHouse",1.f},{"house.plan",.5f},                  // the crackle dies, the hum stops, the hinge creaks
		{"chop",.4f},{"bag.full",.3f},{"again.wood",.4f},{"first.notch",.4f},{"take.Wood",.4f},{"again.ore",.4f},{"wrong.tool",.3f},{"wrong.fist",.3f}}; // the blow rings out
	const float* Lead=Of.Find(On);
	return Lead?*Lead:0;
}
// dev: -gxselftimes. When a thing is seen and heard, when he begins, and when the words stand below: seconds of the world's clock.
static void GXTime(double At,const FString& What)
{
	static const bool bTell=FParse::Param(FCommandLine::Get(),TEXT("gxselftimes"));
	if (bTell) UE_LOG(LogTemp,Display,TEXT("GENESIS SELF TIME %.2f %s"),At,*What);
}
// What is said when a thing is done, not when it is begun: seconds until it is looked at again.
static float GXAfter(FName On) {return On=="roast"?5.f:On=="eat"?.5f:0.f;}
// Is this very line true just now? What it names has to be there: a fire, a second wolf, a windmill. Another of its kind is taken otherwise.
bool UGenesisSession::SelfFits(const FString& Id)
{
	if (bSelfTest) return true;
	const FVector Me=C->GetActorLocation();
	auto Stands=[&](FName Kind,double Within){return S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind==Kind&&(Within<=0||FVector::DistSquared(U.Pos,Me)<Within*Within);});};
	auto Pack=[&](double Within){int32 N=0;for (const auto& B:Beasts) N+=B.IsValid()&&!B->bDead&&B->Kind==EWWAnimal::Wolf&&FVector::DistSquared(B->GetActorLocation(),Me)<Within*Within;return N;};
	// In the fight, and when it is over
	static const TSet<FString> Fight={TEXT("hurt_boar_2"),TEXT("hurt_boar_3"),TEXT("hurt_boar_4"),TEXT("hurt_deer_3"),TEXT("hurt_wolf_1"),TEXT("hurt_wolf_2"),TEXT("hurt_wolf_3")};
	static const TSet<FString> Over={TEXT("hurt_boar_1"),TEXT("hurt_deer_1"),TEXT("hurt_deer_2"),TEXT("hurt_goat_1"),TEXT("hurt_goat_2")};
	if (Fight.Contains(Id)&&bSelfOver) return false;
	if (Over.Contains(Id)) return bSelfOver;
	if (Id==TEXT("hurt_wolf_2")) return !bLantern;
	if (Id==TEXT("hurt_wolf_3")) return Pack(1500)>1;
	if (Id==TEXT("wolf_near_1")) return Pack(4000)>2;
	if (Id==TEXT("wolf_near_2")) return bByFire;
	if (Id==TEXT("wolf_near_3")) return Pack(4000)>1;
	if (Id==TEXT("see_wolf_1")) return !bLantern;
	if (Id==TEXT("miss_beast_3")) return !C->bDuck;
	if (Id==TEXT("low_health_2")) return Beasts.ContainsByPredicate([&](const auto& B){return B.IsValid()&&!B->bDead&&FVector::DistSquared(B->GetActorLocation(),Me)<2000.*2000;});
	// What he has, and what stands near by
	if (Id==TEXT("lonely_3")&&S->Seen.Contains("Word.promise")) return false; // said when the house stood
	if (Id==TEXT("lonely_1")||Id==TEXT("lonely_3")||Id==TEXT("hurt_hard_9")||Id==TEXT("see_canopy_1")) return SearchOn(); // of the friends, once he looks for them
	if (Id==TEXT("again_leaf_2")) return Wet>.2f||Soaked>.2f;
	if (Id==TEXT("again_stone_1")||Id==TEXT("again_branch_1")) return Stands("Campfire",0);
	if (Id==TEXT("again_wood_4")) return bSelfDown;
	if (Id==TEXT("again_take_5")) {int32 N=0;for (const auto& P:Items) N+=P.Model.IsValid()&&FVector::DistSquared(P.Model->GetActorLocation(),Me)<300.*300;return N<2;}
	if (Id==TEXT("cold_2")) return C->Inventory->CountOf("Coat")<=0&&S->Seen.Contains("Self.take.Hide")&&C->Inventory->CountOf("Hide")<=0;
	if (Id==TEXT("freeze_2")) return bByLamp;
	if (Id==TEXT("dark_1")) return C->Inventory->CountOf("Lantern")>0&&!bLantern;
	if (Id==TEXT("dark_2")) return bByFire&&C->GetWorld()->GetTimeSeconds()-SelfHowl<20; // "that sound is coming closer": there has to have been one
	if (Id==TEXT("wrong_9")) return SelfSlip=="wrong.tool"||SelfSlip=="miss";
	if (Id==TEXT("wrong_fist_1")) return C->Inventory->CountOf("Axe")>0;
	if (Id==TEXT("bag_full_2")||Id==TEXT("bag_full_3")) return SelfAt.Contains("bag.full"); // the plain word first
	if (Id==TEXT("full_1")) return !Stands("Chest",0);
	if (Id==TEXT("no_fuel_1")) return false; // of a generator; only fires tell him so far
	if (Id==TEXT("overload_2")) return Night();
	if (Id==TEXT("swim_out_2")) return SelfSwam>30;
	if (Id==TEXT("bag_1")) return C->Inventory->CountOf("Axe")>0&&C->Inventory->CountOf("Rope")>0;
	if (Id==TEXT("woke_2")) return S->Drops.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="Bag"&&!U.Light;});
	if (Id==TEXT("build_fusion_2")) return Night();
	// The house: "the first night" only until it has come
	if (Id==TEXT("goal_house_1")||Id==TEXT("goal_house_2")) return (S->Time/180+8<19)==(Id==TEXT("goal_house_2"));
	// Sky and hour
	if (Id==TEXT("rain_3")) return bByFire;
	if (Id==TEXT("thunder_1")) return SelfClapOff<1000; // "no time to count": three seconds at most
	if (Id==TEXT("thunder_2")) return !Covered;         // away from the trees
	if (Id==TEXT("first_thunder_1")) return !Covered&&SelfClapOff<1500;
	if (Id==TEXT("wind_1")) return Stands("Windmill",4000);
	if (Id==TEXT("wind_2")) return GroundAt(Me)==4;
	if (Id==TEXT("night_2")) return !Covered&&Wet<.1f;
	if (Id==TEXT("night_3")||Id.StartsWith(TEXT("first_night"))) return bByFire;
	if (Id==TEXT("morning_2")) return S->Time/180+8>48;
	if (Id==TEXT("sail_1")) return Gust<1.1f;
	if (Id==TEXT("sail_2")) return Gust>1.4f;
	if (Id==TEXT("eat_1")||Id==TEXT("eat_3")) return SelfHunger<35;
	return true;
}
bool UGenesisSession::Hushed() const // somebody else has the word, or nobody has
{
	return Title>0||bFilm||Intro>0||Sleep>0||Finale>0||Voice>0||bNote||C->bMenu||(Radio&&Radio->IsPlaying())||(NoteVoice&&NoteVoice->IsPlaying());
}
// What happened. True: he has begun to say something about it.
bool UGenesisSession::Self(FName On)
{
	const int32 Much=UWWUserSettings::Get()->SelfTalk;
	if (!GXSelfOf(On)||!S||!bPlaced||Much<=0||(NoSave&&!bGuest&&!bSelfTest)) return false; // with a friend's world he speaks as in his own
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (On=="tree.falls") // his way, and he still stands there
	{
		if (!SelfUnder.IsZero()&&FVector::DistSquared2D(SelfUnder,C->GetActorLocation())<250.*250) On="tree.falls.here";
		SelfUnder=FVector::ZeroVector;
	}
	if (On=="again.wood"&&bSelfDown&&!bSelfLanded) return false; // of the wood he speaks when the trunk lies (SelfLanded)
	if (const float After=GXAfter(On);After>0&&!bSelfDue)
	{
		if (On=="eat"&&!SelfDue.Contains(On)) SelfHunger=SelfFood; // looked at twice a second: still what it was before the meal
		SelfDue.Add(On,Now+After);
		return false;
	}
	const int32 Rank=SelfRank(On);
	FGXRest Rest=GXRest(On,Rank,Much);
	// Whoever goes on knocking at the same door hears it more and more seldom; after a minute without it, as at first.
	const bool bStops=GXStops(On);
	const FName Kin=!bStops||On=="full"?On:FName("missing"); // whatever is wanting, it is one kind of thing to say
	if (bStops)
	{
		auto& Err=SelfErr.FindOrAdd(Kin,TPair<int32,double>(0,-1000));
		if (Now-Err.Value>60) Err.Key=0;
		Err.Value=Now;
		Rest.Again+=6*FMath::Min(Err.Key,4);
	}
	const bool bAway=SelfStill>25; // nobody has touched the keys for a while: he starts nothing
	if (Rank==0&&On!="die")
	{
		// A sentence for the first blow; the next ones leave no time for more than a cry.
		const double Since=Now-SelfBlow;
		if (Since>=0&&Since<.3) return true; // the same blow, told twice
		SelfBlow=Now;
		static const TSet<FName> Beastly={"hurt.boar","hurt.deer","hurt.wolf","hurt.goat"};
		if (Beastly.Contains(On)) SelfSore=On; // what else he thinks of the beast he says when it is over
		if (Since>=0&&Since<(Much>2?6:60)&&GXSelfOf("hurt.cry")) On="hurt.cry";
		bSelfOver=false;
	}
	// A mistake: the first time he says why, the second time he scolds himself, after that there is nothing left to say.
	static const TSet<FName> Mistakes={"wrong.tool","wrong.fist","miss","bed.day","eat.full","eat.none"};
	FName Slip;
	if (Mistakes.Contains(On))
	{
		auto& Err=SelfErr.FindOrAdd(On,TPair<int32,double>(0,-1000)); // never yet, not at the first second of the game
		const double Since=Now-Err.Value;
		Err.Value=Now;
		if (Since<0||Since>(Much>2?120:600)) Err.Key=0;
		else if (Since<4) return false; // still the same one
		if (Err.Key>1) return false;
		Slip=On;
		if (Err.Key==1&&GXSelfOf("wrong")) On="wrong";
	}
	// Something that will not go together is said once, until something does.
	static const TSet<FName> Faults={"cannot.build","too.far","no.port"};
	const int32 Built=S->Units.Num()+S->Links.Num();
	if (const int32* Was=SelfFault.Find(On);Was&&*Was==Built) return false;
	// One word about the sky in a day.
	static const TSet<FName> Sky={"rain","thunder","snow","heat","wind"};
	const int32 Today=int32((S->Time/180+8)/24);
	if (Sky.Contains(On)&&SelfSky==Today) return false;
	// A warning that has not begun yet gives way to the next, and "it stands and looks at me" to "it is coming".
	const bool bGivesWay=Rank==1&&SelfNow>0&&(Now<SelfStart||(On=="boar.charges"&&SelfLines().IsValidIndex(SelfLine)&&FName(SelfLines()[SelfLine].On)=="boar.warns"));
	const bool bBusy=Now<SelfEnd&&!bGivesWay;
	if (Rank==2)
	{
		if (S->Seen.Contains(*(TEXT("Self.")+On.ToString()))) return false;
		if (!bAway&&!bBusy&&!Hushed()&&Now>=SelfQuiet&&Now-SelfEnd>=Rest.Quiet) return Utter(On,2);
		if (Rest.Wait>0&&!SelfWait.Contains(On)) SelfWait.Add(On,Now);
		return false;
	}
	if (Rank==3)
	{
		if (Much<2||(bAway&&On!="idle")||!SelfWait.IsEmpty()||Now<SelfQuiet) return false; // what he has to teach goes before a remark
		if (On=="idle"&&Much<3&&SelfStill>1) return false; // not while he stands there: when he goes on
	}
	if (Rank>0&&(Hushed()||(bBusy&&(Rank>=SelfNow||SelfNow==0)))) return false;
	if (Rank==0&&(Title>0||bFilm)) return false;
	if (const double* Was=SelfAt.Find(Kin);Was&&Now-*Was<Rest.Again) return false;
	if (Rest.Quiet>0&&Now-SelfEnd<Rest.Quiet) return false;
	SelfSlip=Slip;
	if (On!="full"&&On!="missing"&&bStops&&!bSelfTest&&!GXSelfOf(On)->ContainsByPredicate([](int32 I){return GXAloud(SelfLines()[I].Id);})) On=On=="lack.Power"?FName("stopped"):On=="lack.Burn"?FName("no.fuel"):Kin; // not recorded yet: the nearest there is to hear, and the words on the screen name the thing
	if (!Utter(On,Rank)&&(Rank>0||On=="hurt.cry"||!GXSelfOf("hurt.cry")||!Utter("hurt.cry",0))) return false;
	if (!Slip.IsNone()) SelfErr[Slip].Key++;
	if (bStops) {SelfErr[Kin].Key++;SelfAt.Add(Kin,Now);}
	if (Faults.Contains(On)) SelfFault.Add(On,Built);
	if (Sky.Contains(On)) SelfSky=Today;
	return true;
}
// Something is wanting. He names it where there is a line for it.
bool UGenesisSession::SelfLacks(FName K)
{
	const FName On=*(TEXT("lack.")+K.ToString());
	return Self(GXSelfOf(On)?On:FName("missing"));
}
bool UGenesisSession::SelfLacks(const FGenesisDef& D) // in the order of WhyNot, which writes it
{
	if (Shut(D)||((D.Item=="Pick"||D.Item=="Axe"||D.Item=="Lantern")&&C->Inventory->CountOf(D.Item)>0)) return false; // not open to him yet, or he has it already: nothing is wanting
	if ((D.Requires=="Bench"||D.Requires=="Kiln")&&!S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind==D.Requires&&FVector::Dist(U.Pos,C->GetActorLocation())<440;})) return SelfLacks(D.Requires);
	for (const auto& T:D.Cost) if (Has(T.Item)<T.Count) return SelfLacks(T.Item);
	return false;
}
bool UGenesisSession::SelfLacksAt(const FGXUnit& U)
{
	const auto* D=S->Def(U.Kind);
	if (!D||UGenesisSave::Store(U.Kind)) return false;
	auto Holds=[&](FName K){return WWStacks::Count(U.Input,K)>0;};
	if (D->Power>0) // it makes power out of something
	{
		static const TMap<FName,TArray<FName>> Burns={{"CoalGen",{"Coal","Water"}},{"FuelGen",{"Fuel"}},{"Bio",{"Biomass"}},{"Fusion",{"Water"}}};
		if (U.Kind=="Burner") return U.Input.IsEmpty()&&SelfLacks("Burn"); // it burns anything
		if (const auto* Its=Burns.Find(U.Kind)) for (FName K:*Its) if (!Holds(K)) return SelfLacks(K);
		return false;
	}
	if (const auto* R=S->Recipe(U)) for (const auto& F:R->Feed) if (WWStacks::Count(U.Input,F.Item)<F.Count) return SelfLacks(F.Item);
	return D->Power<0&&!U.Live&&!U.Held&&SelfLacks("Power");
}
// He stops in the middle. A lesson that was cut short counts as not given: it comes with the next deed of its kind.
void UGenesisSession::SelfBreak(float Fade)
{
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (Now<SelfEnd-1&&SelfNow==2&&SelfLines().IsValidIndex(SelfLine))
	{
		const auto& L=SelfLines()[SelfLine];
		S->Seen.Remove(*(FString(TEXT("Self."))+L.On));S->Seen.Remove(*(FString(TEXT("Self."))+L.Id));
		SelfUsed.Remove(SelfLine);
		if (GXRest(L.On,2,2).Wait>0) SelfWait.Add(L.On,Now);
	}
	if (SelfVoice) SelfVoice->FadeOut(Fade,0);
	SelfVoice=nullptr;SelfWave=nullptr;SelfEnd=FMath::Min(SelfEnd,Now);SelfStart=FMath::Min(SelfStart,Now);
}
bool UGenesisSession::Utter(FName On,int32 Rank)
{
	const auto* Of=GXSelfOf(On);
	if (!Of) return false;
	const auto& List=SelfLines();
	const bool Rude=UWWUserSettings::Get()->bRude,bNews=News();
	// Of a strong line and its calm half only one is ever heard, and nobody mourns friends he has heard from.
	auto May=[&](const FGXSelf& Of1){return (Rude?Of1.Rude||!Of1.Half:!Of1.Rude)&&!(bNews&&Of1.Lost)&&!(Of1.Once&&S->Seen.Contains(*(FString(TEXT("Self."))+Of1.Id)));};
	// One of its lines, none a second time before all of them have been heard.
	TArray<int32> Open;
	for (int32 Pass=bSelfTest?2:0;Pass<4&&Open.IsEmpty();Pass++) // first among those that have a recording: what can only be read stands back while there is something to be heard
	{
		const bool bHeard=Pass<2;
		for (int32 I:*Of) if (May(List[I])&&!SelfUsed.Contains(I)&&(!bHeard||GXAloud(List[I].Id))&&SelfFits(List[I].Id)) Open.Add(I);
		if (Open.IsEmpty()) for (int32 I:*Of) if (I!=SelfLine) SelfUsed.Remove(I);
	}
	if (Open.IsEmpty()) return false;
	const int32 N=Open[FMath::RandHelper(Open.Num())];
	const auto& L=List[N];
	SelfBreak(.06f);
	SelfUsed.Add(N);SelfLine=N;SelfNow=Rank;
	if (Rank==2) S->Seen.AddUnique(*(TEXT("Self.")+On.ToString()));
	if (L.Once) S->Seen.AddUnique(*(FString(TEXT("Self."))+L.Id));
	const double Now=C->GetWorld()->GetTimeSeconds();
	SelfAt.Add(On,Now);
	auto* Wave=Spoken(TEXT("Self"),L.Id);
	const float Loud=UWWUserSettings::Get()->SelfVolume;
	const float Lead1=GXLead(On);
	SelfStart=Now+Lead1;
	if (Lead1>0) SelfWave=Wave; // SelfTick begins it
	else if (Wave&&Loud>0) SelfVoice=UGameplayStatics::SpawnSound2D(C,Wave,Loud,1,0,nullptr,false,false);
	const float Long=Wave?Wave->GetDuration():FMath::Max(1.6f,.9f+.065f*Written(L.Az,L.En,L.Tr).Len());
	SelfEnd=Now+Lead1+Long+.25;
	GXTime(Now,FString::Printf(TEXT("event %s: takes %s, to begin at %.2f, %s"),*On.ToString(),L.Id,SelfStart,Wave?TEXT("recorded"):TEXT("words only")));
	if (Lead1<=0&&SelfVoice) GXTime(Now,FString::Printf(TEXT("voice %s"),L.Id));
	if (bSelfTest) UE_LOG(LogTemp,Display,TEXT("GENESIS SELF says %s (%s), %.1f s"),L.Id,*On.ToString(),Long);
	return true;
}
// The last blow: the trunk begins to go over, and has yet to come down.
void UGenesisSession::SelfFell(FVector Foot)
{
	SelfTrunk=C->GetWorld()->GetTimeSeconds();SelfTrunkAt=Foot;
	GXTime(SelfTrunk,TEXT("tree: the last blow"));
}
void UGenesisSession::SelfLanded(FVector Near)
{
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (SelfTrunk<0||FVector::DistSquared2D(Near,SelfTrunkAt)>5000.*5000) return; // another's
	const bool bLate=Now-SelfTrunk>20,bHit1=SelfBlow>SelfTrunk; // it came down on him: he has other things to say
	SelfTrunk=-1;
	GXTime(Now,TEXT("tree: it lies"));
	if (bLate||bHit1) return;
	bSelfLanded=true;
	if (!Self("first.fell")&&S->Seen.Contains("Self.first.fell")&&!Self("fell")) Self("again.wood");
	bSelfLanded=false;
}
// The light is there at once, the sound comes at 343 m a second (WeatherTick, Rolls). He says nothing of a far rumble, nor under the mountain.
void UGenesisSession::SelfThunder()
{
	const double Now=C->GetWorld()->GetTimeSeconds();
	for (const auto& R:Rolls)
	{
		const float Off=float(R.Value.Size());
		if (Off<2500&&(SelfClap<0||Now+R.Key<SelfClap-.05))
		{
			SelfClap=Now+R.Key;SelfClapOff=Off;
			GXTime(SelfClap-Off/343,FString::Printf(TEXT("flash, %.0f m off, to be heard at %.2f"),Off,SelfClap));
		}
	}
	if (SelfClap<0||Now<SelfClap) return;
	const bool bHeard=Now-SelfClap<1.5&&!InMine(C->GetActorLocation());
	SelfClap=-1;
	if (bHeard) Self(GXSelfOf("first.thunder")&&!S->Seen.Contains("Self.first.thunder")?FName("first.thunder"):FName("thunder"));
}
// His house takes more than one pack: he looks at the plan when it is set, and has a word when a load is in and he turns to go for the next.
void UGenesisSession::SelfHouse()
{
	const double Now=C->GetWorld()->GetTimeSeconds();
	const auto* P=S->Sites.FindByPredicate([](const FGXSite& X){return X.U.Kind=="PlayerHouse";});
	const auto* D=S->Def("PlayerHouse");
	int32 All=0,Lack=0;
	bool bMore=false; // he still has something that goes in
	if (P&&D) for (const auto& T:D->Cost) {const int32 N=S->Lacks(*P,T.Item);All+=T.Count;Lack+=N;bMore|=N>0&&Has(T.Item)>0;}
	const int32 In=P&&D?All-Lack:-1;
	if (SelfLaid==-2) SelfLaid=In; // it was there when the world was opened
	if (In>SelfLaid)
	{
		if (SelfLaid<0) Self("house.plan");
		if (In>0) SelfLaidAt=Now;
	}
	SelfLaid=In;
	if (In<=0) SelfLaidAt=-1;
	if (SelfLaidAt<0||Now-SelfLaidAt<1.5||(bMore&&FVector::DistSquared2D(HouseMiddle(P->U),C->GetActorLocation())<1200.*1200)) return;
	SelfLaidAt=-1;
	const float Part=float(In)/FMath::Max(1,All);
	if (Part>=.8f) Self("house.near");
	else if (Part>=.45f) Self("house.half");
	else Self("house.more");
}
// What nobody tells him: the state of his body, the hour, the weather, what stands before him.
static const TArray<FName>& GXSelfRuns() // what he speaks of when it runs, not when it is set up
{
	static const TArray<FName> All={"Campfire","Smelter","Burner","Windmill","CoalGen","Bio","FuelGen","Fusion","Lamp","Miner","Press","Assembler","OilRig","Refinery","Server","Synth","Pump","Booster","Greenhouse","Forester",
		"Splitter","Merger","Sorter","DronePort","Chest","Wire","Belt","Belt2","Belt3","Pipe","Ropeway","Air"};
	return All;
}
// He has never said it, and there are words for it.
bool UGenesisSession::SelfUnsaid(const TCHAR* K) const {return !S->Seen.Contains(*(FString(TEXT("Self."))+K))&&GXSelfOf(K);}
// Something is on the screen: near the middle of it, near enough, and nothing before it.
bool UGenesisSession::SelfSees(FVector At,double Reach,double Cone,const AActor* Who) const
{
	const FVector Eye=C->Camera->GetComponentLocation(),Ahead=C->Camera->GetForwardVector();
	const FVector Way=At-Eye;const double Off=Way.Size();
	if (Off>Reach||(Off>150&&(Way/Off|Ahead)<Cone)) return false;
	if (!Who) return true;
	FHitResult Hit;FCollisionQueryParams Ask(NAME_None,false,C);
	return !C->GetWorld()->LineTraceSingleByChannel(Hit,Eye,At,ECC_Visibility,Ask)||Hit.GetActor()==Who||FVector::DistSquared(Hit.ImpactPoint,At)<120.*120;
}
// It is there, and not only for the blink of an eye.
void UGenesisSession::SelfSight(const TCHAR* K,bool bThere,double Long)
{
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (!bThere) {SelfSince.Remove(K);return;}
	const double* Since=SelfSince.Find(K);
	if (!Since) SelfSince.Add(K,Now);
	else if (Now-*Since>=Long) {if (bSelfOld) S->Seen.AddUnique(*(FString(TEXT("Self."))+K));else Self(K);}
}
// What had to wait: for the end of a sentence, of a meal, of a fight.
void UGenesisSession::SelfWaits(double Now,const FVector& Me,int32 Much)
{
	// The few that may wait for the end of a sentence.
	for (auto It=SelfWait.CreateIterator();It;++It) if (Now-It.Value()>GXRest(It.Key(),2,Much).Wait||S->Seen.Contains(*(TEXT("Self.")+It.Key().ToString()))) It.RemoveCurrent();
	if (!SelfWait.IsEmpty()&&!IsModal()&&!Planning()) {const FName Next=SelfWait.CreateConstIterator().Key();if (Self(Next)) SelfWait.Remove(Next);}
	// The meal is eaten, the meat has begun to smell.
	for (auto It=SelfDue.CreateIterator();It;++It)
	{
		if (Now<It.Value()||(It.Key()=="eat"&&bEating)) continue;
		const FName On=It.Key();
		const bool bLate=Now-It.Value()>6,bGone=On=="roast"&&!S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind=="Campfire"&&U.Live&&FVector::DistSquared(U.Pos,Me)<600.*600&&WWStacks::Count(U.Input,"Meat")+WWStacks::Count(U.Input,"Fish")>0;});
		It.RemoveCurrent();
		if (bLate||bGone||C->Health<=0) continue;
		bSelfDue=true;Self(On);bSelfDue=false;
	}
	// The beast is gone or down, and he finds his words. Too late is too late.
	if (!SelfSore.IsNone()&&Now-SelfBlow>4)
	{
		const bool bNear=Beasts.ContainsByPredicate([&](const auto& B){return B.IsValid()&&!B->bDead&&B->Kind!=EWWAnimal::Rabbit&&FVector::DistSquared(B->GetActorLocation(),Me)<1500.*1500;});
		if (Now-SelfBlow>15||C->Health<=0) SelfSore=NAME_None;
		else if (!bNear&&!Hushed()&&Now>SelfEnd+1) {bSelfOver=true;Utter(SelfSore,0);bSelfOver=false;SelfSore=NAME_None;}
	}
}
// What his own hands have taken, made or set up.
void UGenesisSession::SelfMakes()
{
	// What was there when the world was opened is no news.
	bSelfOld=!S->Seen.Contains("Self.on")&&S->Time>30;
	S->Seen.AddUnique("Self.on");
	if (!bSelfOpen)
	{
		bSelfOpen=true;
		if (S->Time>60)
		{
			for (const auto& T:S->Made) SelfKnown.Add(T.Item,T.Count);
			for (const auto& U:S->Units) if (GXSelfRuns().Contains(U.Kind)) S->Seen.AddUnique(*(TEXT("Self.build.")+U.Kind.ToString()));
			for (const auto& L:S->Links) if (GXSelfRuns().Contains(L.Kind)) S->Seen.AddUnique(*(TEXT("Self.build.")+L.Kind.ToString()));
		}
	}
	// What his own hands have just taken, made or set up, while it is still new to him. What a fire or a machine finishes by itself is
	// none of his doing, and what has to run is spoken of when it runs.
	for (const auto& T:S->Made)
	{
		int32& Was=SelfKnown.FindOrAdd(T.Item,0);
		if (T.Count<=Was) {Was=T.Count;continue;}
		Was=T.Count;
		const auto* D=S->Def(T.Item);
		static const TSet<FName> Late={"Roast","FishRoast","DriedMeat","Ingot","Copper","Glass","Silicon","Water","Oil","Station","Lantern","Raft","Rowboat","Door"};
		if (!D||Late.Contains(T.Item)||GXSelfRuns().Contains(T.Item)) continue;
		const bool bBuilt=D->Group=="Build"||D->Group=="Link",bMade=D->Group=="Craft";
		if (T.Count<=(bBuilt||bMade?6:24)) Self(*((bBuilt?TEXT("build."):bMade?TEXT("make."):TEXT("take."))+(T.Item=="BatteryH"?FString(TEXT("Battery")):T.Item.ToString())));
	}
}
// What runs for the first time.
void UGenesisSession::SelfRuns(const FVector& Me)
{
	// Set up earlier, and now it runs for the first time.
	TSet<FName> Idle1;
	for (FName K:GXSelfRuns()) if (SelfUnsaid(*(TEXT("build.")+K.ToString()))) Idle1.Add(K);
	if (!Idle1.IsEmpty())
	{
		TSet<FName> Runs1;
		TSet<int32> Loaded;
		for (const auto& L:S->Links)
			if ((L.Load.Num()>0||L.Fill>0)&&S->Units.IsValidIndex(L.A)&&S->Units.IsValidIndex(L.B)&&S->Units[L.A].Live&&FVector::DistSquared((S->Units[L.A].Pos+S->Units[L.B].Pos)/2,Me)<2500.*2500)
			{
				Loaded.Add(L.A);
				if (L.Kind!="Belt"||UGenesisSave::Crate(S->Units[L.B].Kind)) Runs1.Add(L.Kind); // "straight into the chest"
			}
			else if (L.Kind=="Wire"&&S->Units.IsValidIndex(L.A)&&S->Units.IsValidIndex(L.B)&&S->Units[L.A].Live&&S->Units[L.B].Live&&SelfSees(S->Units[L.B].Pos,1500,.6,nullptr)) Runs1.Add(L.Kind);
		for (int32 I=0;I<S->Units.Num();I++)
		{
			const auto& U=S->Units[I];
			if (!Idle1.Contains(U.Kind)||Runs1.Contains(U.Kind)||!SelfSees(U.Pos+FVector(0,0,90),1500,.75,nullptr)) continue;
			const auto* D=S->Def(U.Kind);
			if (UGenesisSave::Crate(U.Kind)?U.Input.Num()+U.Output.Num()>0:U.Kind=="Splitter"||U.Kind=="Merger"||U.Kind=="Sorter"?Loaded.Contains(I):U.Live&&(U.Busy||U.Kind=="Campfire"||U.Kind=="Lamp"||U.Kind=="DronePort"||(D&&D->Power>0))) Runs1.Add(U.Kind);
		}
		for (FName K:Idle1) if (Runs1.Contains(K)) Self(*(TEXT("build.")+K.ToString()));
	}
	if (!S->Seen.Contains("FireLit")&&S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind=="Campfire"&&FVector::DistSquared(U.Pos,Me)<600.*600;})) Self("goal.Campfire"); // laid, and not lit yet
}
// What he is to do next.
void UGenesisSession::SelfGoals(double Now,const FVector& Me,int32 Much)
{
	// The next thing to do. The first two ages he thinks through aloud, step by step; later the page in the corner is enough, until the
	// player is stuck on it. And he thinks of it where it can be done.
	const auto* Want=NextGoal();
	const FString ThisGoal=Want&&!bEndless?TEXT("goal.")+(Want->Item=="PlayerHouse"?FString(TEXT("House")):Want->Item=="CopperOre"&&!Want->Auto?FString(TEXT("Copper")):Want->Item.ToString()):FString(); // the ore he digs with his own hands: "this is copper"; that he is tired of carrying it he says at the belt
	if (ThisGoal!=SelfGoal) {SelfGoal=ThisGoal;SelfGoalAt=Now;}
	if (!ThisGoal.IsEmpty()&&!C->bSwim&&!IsModal()&&!Planning()&&(Much>2||S->Era<=1||Now-SelfGoalAt>300))
	{
		const FName Of1=Want->Item;
		const auto* About=S->Def(Of1);
		auto Bed1=[&](FName What,double Within){return Deposits.ContainsByPredicate([&](const FGXDeposit& D){return D.Item==What&&FVector::DistSquared2D(D.Pos,Me)<FMath::Square(Within+D.Radius);});};
		auto Unit1=[&](FName What,double Within){return S->Units.ContainsByPredicate([&](const FGXUnit& U){return (What.IsNone()||U.Kind==What)&&FVector::DistSquared(U.Pos,Me)<Within*Within;});};
		const bool bHere=Of1=="Wood"?S->Held=="Axe":Of1=="Copper"||Of1=="Miner"||(Of1=="CopperOre"&&!Want->Auto)?Bed1("CopperOre",1000):Of1=="CopperOre"?Unit1("Miner",2000):Of1=="Coal"?Bed1("Coal",1000):Of1=="OilRig"?Bed1("Oil",1500):Of1=="Pump"?PumpWater(Me)
			:Of1=="Windmill"?!Covered&&!InMine(Me):!About||(About->Group!="Build"&&About->Group!="Link")||S->Units.Num()<=3||Unit1(NAME_None,9000);
		if (bHere) Self(*(Want->Auto&&S->Seen.Contains(*(TEXT("Self.")+ThisGoal))?ThisGoal+TEXT("Auto"):ThisGoal)); // the same thing once more, now by machines
	}
}
// How he feels.
void UGenesisSession::SelfBody(double Now)
{
	// The body
	auto Falls=[](float& Was,float Is,float Under){const bool b=Was>=Under&&Is<Under;Was=Is;return b;};
	// Mostly it is a blow that brings him so low, and he is still crying out over that: he says it when he has done.
	if (Falls(SelfHealth,C->Health,25)) SelfFaint=Now;
	if (SelfFaint>=0&&(C->Health<=0||C->Health>=25||Now-SelfFaint>10||Self("low.health"))) SelfFaint=-1;
	if (Falls(SelfFood,S->Food,25)) Self("low.food");
	if (S->Food<=0&&S->Need()>0) Self("starve"); // not while nobody is there
	const float Warm=S->Warmth;
	if (SelfWarm>=24&&Warm<24) Self("freeze");else if (SelfWarm>=62&&Warm<62) Self("cold");else if (bWasCold&&Warm>75&&bByFire) {bWasCold=false;Self("warm");}
	bWasCold|=Warm<45;SelfWarm=Warm;
	if (Falls(SelfDry,1-Soaked,.4f)&&!C->bSwim) Self("wet");
	if (C->bSwim!=bSelfSwim) {bSelfSwim=C->bSwim;if (bSelfSwim) SelfSwam=0;Self(bSelfSwim?FName("swim"):FName("swim.out"));}
}
// The hour and the sky.
void UGenesisSession::SelfWeather(double Now,const FVector& Me,int32 Part,int32 Ground1)
{
	// The hour and the sky
	// The first of its kind has words of its own; after that it is a remark.
	auto Turn=[&](const TCHAR* K){const FName F=*(FString(TEXT("first."))+K);Self(GXSelfOf(F)&&!S->Seen.Contains(*(TEXT("Self.")+F.ToString()))?F:FName(K));};
	if (Part!=SelfPart)
	{
		if (SelfPart>=0&&Part==2) Turn(TEXT("night"));
		if (SelfPart>=0&&Part==1) Turn(TEXT("morning"));
		SelfPart=Part;
	}
	// Rain is heard from .02 on: with the first drops he speaks of it, not when it has been pouring for half a minute. Snow is Flurry; Wet is nought where it falls.
	const bool bRain=Wet>(bSelfRain?.05f:.15f)&&!InMine(Me),bSnow=Ground1==7&&Flurry>(bSelfSnow?.1f:.3f)&&!Covered&&!InMine(Me);
	if (bRain!=bSelfRain) {bSelfRain=bRain;if (bRain&&Ground1!=7) Turn(TEXT("rain"));}
	if (bSnow!=bSelfSnow) {bSelfSnow=bSnow;if (bSnow) Self("snow");}
	SelfThunder();
	// A wolf far off, while he sits by the fire at night: once it has been heard to the end, and once in a day.
	if (const int32 Day=int32((S->Time/180+8)/24);Now-SelfHowl>5.5&&Now-SelfHowl<9&&Day!=SelfHowlDay&&bByFire&&Night()&&Self("dark")) SelfHowlDay=Day;
}
// Where he is, and what stands before him.
void UGenesisSession::SelfPlace(const FVector& Me,const FVector& Eye,const FVector& Ahead,int32 Part,int32 Ground1,bool bFoot)
{
	// Where he is, and what stands before him
	SelfSight(TEXT("see.heath"),bFoot&&Ground1==0&&Gust>1.2f,5);
	SelfSight(TEXT("see.shore"),bFoot&&Ground1==4,5);
	SelfSight(TEXT("see.desert"),bFoot&&Ground1==5&&!Night(),5);
	SelfSight(TEXT("see.snow"),bFoot&&Ground1==7,5);
	if (Ground1==5&&Part==0&&!Covered) Self("heat");
	if (const auto* Isle=AWWIsland::Of(C))
	{
		auto Stands1=[&](const TCHAR* Say,TFunctionRef<bool(FName)> Is,double Within,double Cone)
		{
			if (!SelfUnsaid(Say)) return;
			bool bThere=false;
			for (int32 I=0;I<Isle->PlaceAt.Num()&&!bThere;I++)
			{
				const FVector Way=(Isle->PlaceAt[I]-Eye)*FVector(1,1,0);
				bThere=Is(Isle->PlaceKind[I])&&Way.SizeSquared()<Within*Within&&(Way.SizeSquared()<600.*600||(Way.GetSafeNormal()|Ahead.GetSafeNormal2D())>Cone);
			}
			SelfSight(Say,bThere&&!InMine(Me));
		};
		Stands1(TEXT("see.mine"),[](FName K){return K=="Shaft";},1300,.8);
		Stands1(TEXT("see.wreck"),[](FName K){return K=="Wreck";},2600,.8); // the hull is long: its name is read from here
		Stands1(TEXT("see.lighthouse"),[&](FName K){return K=="LampRock"&&!S->Milestones.Contains("LampLit");},20000,.93);
		Stands1(TEXT("see.house"),[](FName K){return K=="LakeHouse";},900,.5);
		Stands1(TEXT("see.mast"),[](FName K){return K=="Mast";},2500,.8);
		Stands1(TEXT("see.canopy"),[](FName K){return K=="ChuteBlue"||K=="ChuteOrange";},1200,.8);
	}
}
// Ore and oil, trees and water.
void UGenesisSession::SelfFinds(const FVector& Me,const FVector& Eye,const FRotator& Eyes)
{
	bool bOre=false,bOil=false,bClay=false,bSpring=false;
	for (const auto& D:Deposits)
		if (SelfSees(D.Pos,900+D.Radius,.8,nullptr)) (D.Item=="Oil"?bOil:D.Item=="Clay"?bClay:bOre)=true;
	SelfSight(TEXT("see.oil"),bOil);SelfSight(TEXT("see.clay"),bClay);SelfSight(TEXT("see.ore"),bOre);
	SelfSight(TEXT("take.Oil"),bOil&&S->Seen.Contains("Self.see.oil")&&S->Era>=5);
	SelfSight(TEXT("take.Station"),Station.IsValid()&&SelfSees(Station->GetActorLocation()+FVector(0,0,150),700,.8,nullptr));
	if (Gust>2.1f&&!Covered&&!InMine(Me)) Self("wind");
	if (SelfUnsaid(TEXT("see.tree"))||SelfUnsaid(TEXT("see.giant")))
	{
		bool bTree=false,bGiant=false;
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
			if (A->RequiredTool==EWWTool::Axe&&!A->bSpent&&FVector::DistSquared2D(A->GetActorLocation(),Me)<600.*600&&SelfSees(FVector(A->GetActorLocation().X,A->GetActorLocation().Y,Eye.Z),700,.85,nullptr)) (A->TrunkRadius*A->GetActorScale3D().X>40?bGiant:bTree)=true;
		SelfSight(TEXT("see.giant"),bGiant);SelfSight(TEXT("see.tree"),bTree&&C->Inventory->CountOf("Axe")<=0);
	}
	if (SelfUnsaid(TEXT("see.lake"))||SelfUnsaid(TEXT("see.sea"))||SelfUnsaid(TEXT("take.Water")))
	{
		bool bLake=false,bSea=false;
		for (int32 I=-1;I<2;I++)
			for (double Off:{500.,1900.})
				if (double Level=0,Deep=0;Afloat(Me+FRotator(0,Eyes.Yaw+20*I,0).Vector()*Off,Level,Deep)&&Deep>60) {(Level<-1300?bSea:bLake)=true;bSpring|=Off<600&&Level>-1300;}
		SelfSight(TEXT("see.sea"),bSea&&!Aboard);SelfSight(TEXT("see.lake"),bLake&&!Aboard);
		SelfSight(TEXT("take.Water"),bSpring&&!C->bSwim&&S->Era>=4);
	}
}
// The animals.
void UGenesisSession::SelfBeasts(const FVector& Me)
{
	bool bGame=false,bKind[5]={};
	const double Far=Night()&&!bLantern?.4:1;
	for (const auto& B:Beasts)
		if (B.IsValid()&&!B->bDead&&FVector::DistSquared(B->GetActorLocation(),Me)<4000.*4000)
		{
			const auto K=B->Kind;
			const double Reach=K==EWWAnimal::Rabbit?2000:K==EWWAnimal::Goat?4000:K==EWWAnimal::Wolf?3500:2500;
			if (!SelfSees(B->GetActorLocation()+FVector(0,0,B->Middle()),Reach*Far,.9,B.Get())) continue;
			const bool bCalm=!B->Bolts()&&B->Rage<=0;
			bKind[K==EWWAnimal::Rabbit?0:K==EWWAnimal::Wolf?1:K==EWWAnimal::Boar?2:K==EWWAnimal::Goat?3:4]|=bCalm||K==EWWAnimal::Wolf;
			bGame|=bCalm&&K!=EWWAnimal::Wolf&&FVector::DistSquared(B->GetActorLocation(),Me)<2500.*2500;
		}
	SelfSight(TEXT("see.rabbit"),bKind[0]);SelfSight(TEXT("see.wolf"),bKind[1],.4);SelfSight(TEXT("see.boar"),bKind[2]);SelfSight(TEXT("see.goat"),bKind[3]);SelfSight(TEXT("see.deer"),bKind[4]);
	if (bGame&&!S->Held.IsNone()&&C->bDuck) Self("hunt.start"); // he stalks it
}
// What comes to mind when nothing happens.
void UGenesisSession::SelfThoughts(double Now,const FVector& Me,bool bFoot)
{
	// Only his own thoughts
	if (IsModal()||C->bBuild||!Building.IsNone()) return;
	if (bByFire&&Night()&&SelfStill>12) Self("fire");
	if ((SelfAlone+=.5f)>1800&&S->Time>3600&&(Night()||Hour()>18)&&bFoot&&Self("lonely")) SelfAlone=0;
	int32 Runs=0,Stops=0;
	for (int32 I:S->Machines)
		if (const auto& U=S->Units[I];FVector::DistSquared(U.Pos,Me)<1500.*1500&&S->Def(U.Kind)->Power<0&&SelfSees(U.Pos+FVector(0,0,90),1500,.7,nullptr)) (U.Busy?Runs:Stops)++;
	if (Runs>2&&SelfStill>4) Self("works");
	if (Runs>0) SelfRan=Now;
	else if (Stops>0&&Now-SelfRan<20) {if (Self("stopped")) SelfRan=-1000;} // it ran a moment ago
}
void UGenesisSession::SelfTick(float Dt)
{
	const FWWStep Timed1(TEXT("what the player says"));
	if (!bPlaced||!S||SelfLines().IsEmpty()||Title>0||(NoSave&&!bGuest&&!bSelfTest)) return;
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (Voice>0&&bGrave) SelfQuiet=FMath::Max(SelfQuiet,Now+60);
	const bool bPage=bNote&&Voice<=0&&SelfLines().IsValidIndex(SelfLine)&&FCString::Strcmp(SelfLines()[SelfLine].On,TEXT("see.note"))==0; // his word over the page: who reads it aloud waits for him
	if (Hushed()&&Now<SelfEnd&&SelfNow>0&&!bPage) SelfBreak(.3f); // the radio, a note: he listens
	if (SelfWave&&Now>=SelfStart)
	{
		if (const float Loud=UWWUserSettings::Get()->SelfVolume;Loud>0) SelfVoice=UGameplayStatics::SpawnSound2D(C,SelfWave,Loud,1,0,nullptr,false,false);
		if (SelfVoice&&SelfLines().IsValidIndex(SelfLine)) GXTime(Now,FString::Printf(TEXT("voice %s"),SelfLines()[SelfLine].Id));
		SelfWave=nullptr;
	}
	const FVector Me=C->GetActorLocation();
	const FRotator Eyes=C->GetControlRotation();
	if (!Eyes.Equals(SelfEyes,.05f)||FVector::DistSquared(Me,SelfSpot)>400||Action>0)
	{
		const bool bBack=SelfStill>120;
		SelfEyes=Eyes;SelfSpot=Me;SelfStill=0;
		if (bBack&&!Frozen()&&!IsModal()) Self("idle"); // where was I?
	}
	else SelfStill+=Dt;
	if (C->bSwim) SelfSwam+=Dt;
	if ((SelfLook-=Dt)>0||Frozen()) return;
	SelfLook=.5f;
	const int32 Much=UWWUserSettings::Get()->SelfTalk;
	SelfWaits(Now,Me,Much);

	SelfMakes();
	SelfHouse();
	if (S->Era!=SelfEra) {const bool bNew=SelfEra>=0;SelfEra=S->Era;if (bNew&&S->Era>0) Self(*FString::Printf(TEXT("era.%d"),S->Era));}
	if (S->Time<120) Self("start");
	SelfRuns(Me);
	SelfGoals(Now,Me,Much);
	const FVector Eye=C->Camera->GetComponentLocation(),Ahead=C->Camera->GetForwardVector();
	const int32 Part=Night()?2:Hour()<9?1:0;
	const int32 Ground1=GroundAt(Me);
	const bool bFoot=!Aboard&&Driving<0&&!C->bSwim&&!InMine(Me);
	SelfBody(Now);

	SelfWeather(Now,Me,Part,Ground1);

	SelfPlace(Me,Eye,Ahead,Part,Ground1,bFoot);
	SelfFinds(Me,Eye,Eyes);
	SelfBeasts(Me);
	if (Aboard&&FMath::Abs(BoatGo)>200) Self("sail");
	if (Aboard) Self(S->Milestones.Contains("Rowboat")?FName("make.Rowboat"):FName("make.Raft"));
	if (Driving>=0) Self("drive");
	if (bLantern&&Night()) Self("make.Lantern");

	SelfThoughts(Now,Me,bFoot);
}
FString UGenesisSession::SelfWords() const
{
	if (!SelfLines().IsValidIndex(SelfLine)||C->GetWorld()->GetTimeSeconds()>SelfEnd||C->GetWorld()->GetTimeSeconds()<SelfStart||Voice>0||bFilm||Title>0||!Alive()) return FString();
	const auto& L=SelfLines()[SelfLine];
	return Written(L.Az,L.En,L.Tr);
}
void UGenesisSession::DrawSelf(AWWHUD& H,float W,float K)
{
	const FString Says=SelfWords();
	if (Says.IsEmpty()) return;
	const auto& L=SelfLines()[SelfLine];
	if (static double Shown1=-1;Shown1!=SelfStart) {Shown1=SelfStart;GXTime(C->GetWorld()->GetTimeSeconds(),FString::Printf(TEXT("words %s"),L.Id));}
	Subtitle(H,W,K,Says);
}
// dev: -gxselftest. Every line can be chosen, none twice running, pain cuts in, teaching comes once and waits its turn, the switches hold.
void UGenesisSession::SelfTest()
{
	int32 Fail=0;
	auto Expect=[&](bool bGood,const FString& What){Fail+=!bGood;UE_LOG(LogTemp,Display,TEXT("GENESIS SELF %s: %s"),bGood?TEXT("ok"):TEXT("FAIL"),*What);};
	const auto& List=SelfLines();
	auto* Set=UWWUserSettings::Get();
	const int32 Much=Set->SelfTalk;const bool Rude=Set->bRude;const TArray<FName> Seen0=S->Seen;
	bSelfTest=true;Set->SelfTalk=3;Set->bRude=true;
	auto Calm=[&]{SelfEnd=SelfBlow=-1000;SelfAt.Reset();SelfErr.Reset();SelfFault.Reset();SelfSky=-1;SelfSore=NAME_None;SelfNow=9;SelfWait.Reset();SelfQuiet=-1000;SelfStill=0;SelfStart=-1000;SelfWave=nullptr;SelfDue.Reset();SelfClap=SelfTrunk=-1;SelfUnder=FVector::ZeroVector;bSelfDown=false;};
	TMap<FName,int32> Many;
	for (const auto& L:List) Many.FindOrAdd(FName(L.On))++;
	int32 Sounds1=0,Twice=0,Mute=0;
	for (const auto& [On,N]:Many)
	{
		TSet<int32> Heard1;int32 Last=-1;
		for (int32 I=0;I<N*2;I++) {Calm();if (Utter(On,SelfRank(On))) {Twice+=N>1&&SelfLine==Last;Last=SelfLine;Heard1.Add(SelfLine);}}
		int32 Due=0; // the calm half of a pair stays unsaid while he may swear, and what is said of lost friends once they answer
		for (const auto& L:List) Due+=FName(L.On)==On&&(L.Rude||!L.Half)&&!(L.Lost&&News());
		if (Heard1.Num()<Due) {Mute++;UE_LOG(LogTemp,Display,TEXT("GENESIS SELF %s: %d of %d lines heard"),*On.ToString(),Heard1.Num(),Due);}
	}
	for (const auto& L:List) for (const TCHAR* Of:{TEXT("AZ"),TEXT("EN"),TEXT("TR")}) {const FString File=FString(L.Id)+TEXT("_")+Of;Sounds1+=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Self/%s.%s"),*File,*File),nullptr,LOAD_NoWarn|LOAD_Quiet)!=nullptr;}
	UE_LOG(LogTemp,Display,TEXT("GENESIS SELF: %d lines, %d triggers, %d of %d recordings"),List.Num(),Many.Num(),Sounds1,3*List.Num());
	Expect(Mute==0,TEXT("every line has its turn"));
	Expect(Twice==0,TEXT("none is said twice running"));
	if (Many.Contains("full")&&Many.Contains("hurt.fall")&&Many.Contains("hurt.cry")&&Many.Contains("wrong")&&Many.Contains("take.Stone"))
	{
		S->Seen.Reset();
		Calm();Self("full");const int32 A=SelfLine;Self("full");
		Expect(FName(List[A].On)=="full"&&SelfLine==A,TEXT("a warning is not said twice in a breath"));
		Self("hurt.fall");Expect(FName(List[SelfLine].On)=="hurt.fall",TEXT("pain cuts in"));
		Self("heavy");Expect(FName(List[SelfLine].On)=="hurt.fall",TEXT("and nothing cuts pain off"));
		SelfBlow-=3;Self("hurt.fall");Expect(FName(List[SelfLine].On)=="hurt.cry",TEXT("a second blow is only a cry"));
		Calm();Self("hurt.wolf");const bool bWord=FName(List[SelfLine].On)=="hurt.wolf";SelfBlow-=2;SelfAt.Reset();Self("hurt.wolf");
		Expect(bWord&&FName(List[SelfLine].On)=="hurt.cry"&&SelfSore=="hurt.wolf",TEXT("a word for the first bite, a cry for the next, the rest after the fight"));
		auto Later=[&]{for (auto& [K,V]:SelfErr) V.Value-=40;for (auto& [K,V]:SelfAt) V-=40;SelfEnd=-1000;SelfNow=9;SelfLine=-1;};
		Calm();Self("full");const int32 Full1=SelfLine;Later();const bool bFull2=Self("full")&&SelfLine!=Full1;
		Expect(bFull2||Many["full"]<2,TEXT("the pack is still full: he says so again, in other words"));
		Calm();Self("missing");const bool bMiss=SelfLine>=0&&FName(List[SelfLine].On)=="missing";const int32 Lack1=SelfLine;Self("lack.Stone");
		Expect(bMiss&&SelfLine==Lack1,TEXT("one thing that is wanting at a time"));
		Calm();Self("wrong.tool");const bool bWhy=SelfLine>=0&&FName(List[SelfLine].On)=="wrong.tool";
		Later();Self("wrong.tool");const bool bScold=SelfLine>=0&&FName(List[SelfLine].On)=="wrong";
		Later();Self("wrong.tool");Expect(bWhy&&bScold&&SelfLine<0,TEXT("a mistake: why, then a scolding, then silence"));
		Calm();Expect(Self("take.Stone")&&FName(List[SelfLine].On)=="take.Stone",TEXT("the stone is named as it is taken up"));
		Self("hurt.fall");Expect(!S->Seen.Contains("Self.take.Stone"),TEXT("a lesson cut short is given again with the next stone"));
		Calm();Self("take.Stone");Calm();Expect(!Self("take.Stone"),TEXT("and then never again"));
		// As he comes out of the box: every word at its moment, one at a time, and none to fill the air.
		Set->SelfTalk=2;S->Seen.Reset();SelfUsed.Reset();SelfLine=-1; // nor does he remember what the tests before had him say
		const double Now1=C->GetWorld()->GetTimeSeconds();
		Calm();Self("take.Stone");const int32 First1=SelfLine;Self("take.Branch");Self("take.Leaf");Self("see.deer");Self("goal.Axe");
		Expect(FName(List[First1].On)=="take.Stone"&&SelfLine==First1&&SelfWait.IsEmpty(),TEXT("stone, branch and leaf in one breath: only the stone, and nothing waits behind it"));
		Expect(!S->Seen.Contains("Self.take.Branch"),TEXT("the branch is named another time"));
		Calm();SelfLine=-1;Self("take.Branch");Expect(SelfLine>=0&&FName(List[SelfLine].On)=="take.Branch",TEXT("when the next one is taken up"));
		Calm();SelfEnd=Now1-60;SelfLine=-1;for (const TCHAR* K:{TEXT("again.take"),TEXT("again.wood"),TEXT("chop"),TEXT("fell"),TEXT("works"),TEXT("drive"),TEXT("eat")}) Self(K);
		Expect(SelfLine<0,TEXT("he has no word for every branch and every blow"));
		Calm();SelfStill=60;Self("eat");Self("lonely");Self("take.Leaf");Self("idle");Expect(SelfLine<0&&SelfWait.IsEmpty(),TEXT("left alone he is silent"));
		Calm();SelfEnd=Now1-5;Self("miss");Self("goal.Axe");Self("era.1");Expect(SelfLine<0&&SelfWait.Num()==1&&SelfWait.Contains("era.1"),TEXT("a new age waits for its turn, a goal and a mistake do not"));
		Self("wolf.near");Expect(SelfLine>=0&&FName(List[SelfLine].On)=="wolf.near",TEXT("but of danger he warns at once"));
		// He speaks after the thing, not before it and not over it.
		const auto Rolls0=Rolls;const FVector Here1=C->GetActorLocation();
		auto Says=[&](const TCHAR* K){return SelfLine>=0&&FName(List[SelfLine].On)==K;};
		if (Many.Contains("thunder")&&Many.Contains("first.fell")&&Many.Contains("tree.falls.here")&&Many.Contains("boar.charges"))
		{
			S->Seen.AddUnique("Self.first.thunder");
			Calm();SelfLine=-1;Rolls.Reset();Rolls.Add({2.f,FVector(686,0,0)});SelfThunder();
			Expect(SelfLine<0&&FMath::IsNearlyEqual(SelfClap,Now1+2,.01),TEXT("lightning: he counts, and says nothing yet"));
			Rolls.Reset();SelfClap=Now1-.1;SelfThunder();
			Expect(Says(TEXT("thunder"))&&SelfStart>Now1+2&&!SelfVoice,TEXT("the clap has sounded: now he has a word, and lets it ring out first"));
			Calm();SelfLine=-1;Rolls.Add({12.f,FVector(4100,0,0)});SelfThunder();Expect(SelfClap<0,TEXT("of a far rumble he says nothing"));
			Rolls.Reset();
			S->Seen.Remove("Self.first.fell");Calm();SelfLine=-1;bSelfDown=true;SelfFell(Here1);Self("again.wood");
			Expect(SelfLine<0,TEXT("the trunk still falls: not a word of the wood"));
			SelfLanded(Here1);Expect(Says(TEXT("first.fell"))&&SelfTrunk<0,TEXT("it lies: he felled it"));
			Calm();SelfLine=-1;SelfUnder=Here1;Self("tree.falls");Expect(Says(TEXT("tree.falls.here")),TEXT("it comes his way: he shouts when it comes, not a blow before"));
			Calm();SelfLine=-1;Self("boar.warns");const bool bWarns=Says(TEXT("boar.warns"));Self("boar.charges");
			Expect(bWarns&&Says(TEXT("boar.charges"))&&SelfStart<=Now1,TEXT("it charges: the warning gives way at once"));
			Calm();SelfLine=-1;Self("eat");Expect(SelfLine<0&&SelfDue.Contains("eat"),TEXT("he does not speak with his mouth full"));
		}
		Rolls=Rolls0;
		if (const auto* D1=S->Def("PlayerHouse");D1&&Many.Contains("house.plan")&&Many.Contains("house.more")&&Many.Contains("house.near"))
		{
			const auto Sites0=S->Sites;const int32 Laid0=SelfLaid;
			for (FName K:{FName("Self.house.plan"),FName("Self.house.more"),FName("Self.house.near")}) S->Seen.Remove(K);
			S->Sites.Reset();SelfLaid=-1;SelfLaidAt=-1;
			auto& Plan1=S->Sites.AddDefaulted_GetRef();Plan1.U.Kind="PlayerHouse";Plan1.U.Pos=Here1+FVector(9000,0,0);
			Calm();SelfLine=-1;SelfHouse();Expect(Says(TEXT("house.plan")),TEXT("the plan of the house is set: he looks at it"));
			WWStacks::Add(Plan1.Given,"Wood",5);Calm();SelfLine=-1;SelfHouse();Expect(SelfLine<0&&SelfLaidAt>0,TEXT("while he puts things in he says nothing"));
			SelfLaidAt-=2;SelfHouse();Expect(Says(TEXT("house.more")),TEXT("a load is in: he goes for the next"));
			Plan1.Given=D1->Cost;WWStacks::Add(Plan1.Given,"Wood",-1);Calm();SelfLine=-1;SelfHouse();SelfLaidAt-=2;SelfHouse();Expect(Says(TEXT("house.near")),TEXT("little is missing: he says so"));
			S->Sites=Sites0;SelfLaid=Laid0;SelfLaidAt=-1;
		}
		Set->SelfTalk=0;Calm();SelfLine=-1;Self("full");Expect(SelfLine<0,TEXT("told to be silent, he is"));
		Set->SelfTalk=3;Set->bRude=false;int32 Bad=0;
		for (const auto& [On,N]:Many) for (int32 I=0;I<4;I++) {Calm();SelfLine=-1;Utter(On,SelfRank(On));Bad+=SelfLine>=0&&List[SelfLine].Rude;}
		Expect(Bad==0,TEXT("without swearing there is none"));
	}
	Set->SelfTalk=Much;Set->bRude=Rude;S->Seen=Seen0;Calm();SelfUsed.Reset();SelfLine=-1;bSelfTest=false;
	if (SelfVoice) SelfVoice->Stop();
	UE_LOG(LogTemp,Display,TEXT("GENESIS SELF %s"),Fail?TEXT("FAIL"):TEXT("PASS"));
}
