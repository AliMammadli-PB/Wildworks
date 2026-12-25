// Ali talks to himself: he names what he picks up and makes, says what comes next, warns, swears when it hurts and when he has done
// something stupid. The game only tells that something happened (Self("full")); what he says, and whether he says anything, is decided here.
// The lines are Tools/ali.json, brought in by Tools/self_lines.py (GenesisSelf.inl); a recording of each, where there is one, is
// /Game/Genesis/Self/<id>_<AZ|EN|TR>. Without one the words are only read. The triggers are listed in design/ilkin/hadiseler.md.
#include "GenesisSession.h"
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
#include "Misc/Parse.h"
#include "Sound/SoundBase.h"

const TArray<UGenesisSession::FGXSelf>& UGenesisSession::SelfLines()
{
	static const TArray<FGXSelf> List={
#include "GenesisSelf.inl"
	};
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
// 0 pain, 1 danger and mistakes, 2 teaching (once in a world), 3 chatter
int32 UGenesisSession::SelfRank(FName On)
{
	const FString K=On.ToString();
	if (K.StartsWith(TEXT("hurt."))||K==TEXT("die")) return 0;
	if (K.StartsWith(TEXT("again."))) return 3;
	for (const TCHAR* Head:{TEXT("goal."),TEXT("era."),TEXT("take."),TEXT("make."),TEXT("build."),TEXT("see."),TEXT("first."),TEXT("story."),TEXT("start")}) if (K.StartsWith(Head)) return 2;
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
		if (Grave.Contains(On)||On=="starve") return {0,On=="starve"?300.f:120};
		if (On=="wrong") return {4,bMuch?12.f:240};
		return {bMuch?0.f:12,bMuch?25.f:300};
	}
	if (Rank==3)
	{
		static const TSet<FName> Rare={"idle","lonely","drive","sail","works"};
		return {On=="idle"?5:bMuch?25.f:90,Rare.Contains(On)?1800.f:bMuch?90.f:420};
	}
	static const TSet<FName> Great={"make.Axe","make.Computer","build.Campfire","build.Kiln","build.Windmill","build.Miner","take.Station","see.wreck","see.mine","see.lighthouse","see.mast","see.canopy","see.house","see.wolf","first.notch"};
	if (On=="start"||On=="see.note") return {0,0};
	if (K.StartsWith(TEXT("story."))) return {1,0,30};
	if (K.StartsWith(TEXT("era."))) return {bMuch?3.f:12,0,40};
	if (Great.Contains(On)) return {3,0};
	if (K.StartsWith(TEXT("first."))) return {3,0,8};
	if (K.StartsWith(TEXT("goal."))) return {bMuch?5.f:20,0};
	return {bMuch?4.f:12,0};
}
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
	if (Id==TEXT("dark_2")) return bByFire;
	if (Id==TEXT("wrong_9")) return SelfSlip=="missing";
	if (Id==TEXT("wrong_fist_1")) return C->Inventory->CountOf("Axe")>0;
	if (Id==TEXT("full_1")) return !Stands("Chest",0);
	if (Id==TEXT("no_fuel_1")) return false; // of a generator; only fires tell him so far
	if (Id==TEXT("overload_2")) return Night();
	if (Id==TEXT("swim_out_2")) return SelfSwam>30;
	if (Id==TEXT("bag_1")) return C->Inventory->CountOf("Axe")>0&&C->Inventory->CountOf("Rope")>0;
	if (Id==TEXT("woke_2")) return S->Drops.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="Bag";});
	if (Id==TEXT("build_fusion_2")) return Night();
	// Sky and hour
	if (Id==TEXT("rain_3")) return bByFire;
	if (Id==TEXT("wind_1")) return Stands("Windmill",4000);
	if (Id==TEXT("wind_2")) return GroundAt(Me)==4;
	if (Id==TEXT("night_2")) return !Covered&&Wet<.1f;
	if (Id==TEXT("night_3")||Id.StartsWith(TEXT("first_night"))) return bByFire;
	if (Id==TEXT("morning_2")) return S->Time/180+8>48;
	if (Id==TEXT("sail_1")) return Gust<1.1f;
	if (Id==TEXT("sail_2")) return Gust>1.4f;
	if (Id==TEXT("eat_1")||Id==TEXT("eat_3")) return SelfFood<35;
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
	if (!GXSelfOf(On)||!S||!bPlaced||Much<=0||(NoSave&&!bSelfTest)) return false;
	const int32 Rank=SelfRank(On);
	const double Now=C->GetWorld()->GetTimeSeconds();
	const FGXRest Rest=GXRest(On,Rank,Much);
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
	static const TSet<FName> Mistakes={"wrong.tool","wrong.fist","miss","missing","full","bed.day","eat.full","eat.none"};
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
	const bool bBusy=Now<SelfEnd;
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
	if (const double* Was=SelfAt.Find(On);Was&&Now-*Was<Rest.Again) return false;
	if (Rest.Quiet>0&&Now-SelfEnd<Rest.Quiet) return false;
	SelfSlip=Slip;
	if (!Utter(On,Rank)&&(Rank>0||On=="hurt.cry"||!GXSelfOf("hurt.cry")||!Utter("hurt.cry",0))) return false;
	if (!Slip.IsNone()) SelfErr[Slip].Key++;
	if (Faults.Contains(On)) SelfFault.Add(On,Built);
	if (Sky.Contains(On)) SelfSky=Today;
	return true;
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
	SelfVoice=nullptr;SelfEnd=FMath::Min(SelfEnd,Now);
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
	for (int32 Pass=0;Pass<2&&Open.IsEmpty();Pass++)
	{
		for (int32 I:*Of) if (May(List[I])&&!SelfUsed.Contains(I)&&SelfFits(List[I].Id)) Open.Add(I);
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
	if (Wave&&Loud>0) SelfVoice=UGameplayStatics::SpawnSound2D(C,Wave,Loud,1,0,nullptr,false,false);
	const float Long=Wave?Wave->GetDuration():FMath::Max(1.6f,.9f+.065f*Written(L.Az,L.En,L.Tr).Len());
	SelfEnd=Now+Long+.25;
	if (bSelfTest) UE_LOG(LogTemp,Display,TEXT("GENESIS SELF says %s (%s), %.1f s"),L.Id,*On.ToString(),Long);
	return true;
}
// What nobody tells him: the state of his body, the hour, the weather, what stands before him.
void UGenesisSession::SelfTick(float Dt)
{
	if (!bPlaced||!S||SelfLines().IsEmpty()||Title>0||(NoSave&&!bSelfTest)) return;
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (Voice>0&&bGrave) SelfQuiet=FMath::Max(SelfQuiet,Now+60);
	const bool bPage=bNote&&Voice<=0&&SelfLines().IsValidIndex(SelfLine)&&FCString::Strcmp(SelfLines()[SelfLine].On,TEXT("see.note"))==0; // his word over the page: who reads it aloud waits for him
	if (Hushed()&&Now<SelfEnd&&SelfNow>0&&!bPage) SelfBreak(.3f); // the radio, a note: he listens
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
	// The few that may wait for the end of a sentence.
	for (auto It=SelfWait.CreateIterator();It;++It) if (Now-It.Value()>GXRest(It.Key(),2,Much).Wait||S->Seen.Contains(*(TEXT("Self.")+It.Key().ToString()))) It.RemoveCurrent();
	if (!SelfWait.IsEmpty()&&!IsModal()&&!Planning()) {const FName Next=SelfWait.CreateConstIterator().Key();if (Self(Next)) SelfWait.Remove(Next);}
	// The beast is gone or down, and he finds his words. Too late is too late.
	if (!SelfSore.IsNone()&&Now-SelfBlow>4)
	{
		const bool bNear=Beasts.ContainsByPredicate([&](const auto& B){return B.IsValid()&&!B->bDead&&B->Kind!=EWWAnimal::Rabbit&&FVector::DistSquared(B->GetActorLocation(),Me)<1500.*1500;});
		if (Now-SelfBlow>15||C->Health<=0) SelfSore=NAME_None;
		else if (!bNear&&!Hushed()&&Now>SelfEnd+1) {bSelfOver=true;Utter(SelfSore,0);bSelfOver=false;SelfSore=NAME_None;}
	}

	auto Unsaid=[&](const TCHAR* K){return !S->Seen.Contains(*(FString(TEXT("Self."))+K))&&GXSelfOf(K);};
	// What was there when the world was opened is no news.
	const bool bOld=!S->Seen.Contains("Self.on")&&S->Time>30;
	S->Seen.AddUnique("Self.on");
	static const TArray<FName> Running={"Campfire","Smelter","Windmill","CoalGen","Bio","FuelGen","Fusion","Lamp","Miner","Press","Assembler","OilRig","Refinery","Server","Synth","Pump","Booster","Greenhouse","Forester",
		"Splitter","Merger","Sorter","DronePort","Chest","Wire","Belt","Belt2","Belt3","Pipe","Ropeway","Air"};
	if (!bSelfOpen)
	{
		bSelfOpen=true;
		if (S->Time>60)
		{
			for (const auto& T:S->Made) SelfKnown.Add(T.Item,T.Count);
			for (const auto& U:S->Units) if (Running.Contains(U.Kind)) S->Seen.AddUnique(*(TEXT("Self.build.")+U.Kind.ToString()));
			for (const auto& L:S->Links) if (Running.Contains(L.Kind)) S->Seen.AddUnique(*(TEXT("Self.build.")+L.Kind.ToString()));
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
		if (!D||Late.Contains(T.Item)||Running.Contains(T.Item)) continue;
		const bool bBuilt=D->Group=="Build"||D->Group=="Link",bMade=D->Group=="Craft";
		if (T.Count<=(bBuilt||bMade?6:24)) Self(*((bBuilt?TEXT("build."):bMade?TEXT("make."):TEXT("take."))+T.Item.ToString()));
	}
	if (S->Era!=SelfEra) {const bool bNew=SelfEra>=0;SelfEra=S->Era;if (bNew&&S->Era>0) Self(*FString::Printf(TEXT("era.%d"),S->Era));}
	if (S->Time<120) Self("start");
	// Something is on the screen: near the middle of it, near enough, nothing before it, and not only for the blink of an eye.
	const FVector Eye=C->Camera->GetComponentLocation(),Ahead=C->Camera->GetForwardVector();
	auto Sees=[&](FVector At,double Reach,double Cone,const AActor* Who)
	{
		const FVector Way=At-Eye;const double Off=Way.Size();
		if (Off>Reach||(Off>150&&(Way/Off|Ahead)<Cone)) return false;
		if (!Who) return true;
		FHitResult Hit;FCollisionQueryParams Ask(NAME_None,false,C);
		return !C->GetWorld()->LineTraceSingleByChannel(Hit,Eye,At,ECC_Visibility,Ask)||Hit.GetActor()==Who||FVector::DistSquared(Hit.ImpactPoint,At)<120.*120;
	};
	auto Sight=[&](const TCHAR* K,bool bThere,double Long=.9)
	{
		if (!bThere) {SelfSince.Remove(K);return;}
		const double* Since=SelfSince.Find(K);
		if (!Since) SelfSince.Add(K,Now);
		else if (Now-*Since>=Long) {if (bOld) S->Seen.AddUnique(*(FString(TEXT("Self."))+K));else Self(K);}
	};
	// Set up earlier, and now it runs for the first time.
	TSet<FName> Idle1;
	for (FName K:Running) if (Unsaid(*(TEXT("build.")+K.ToString()))) Idle1.Add(K);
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
			else if (L.Kind=="Wire"&&S->Units.IsValidIndex(L.A)&&S->Units.IsValidIndex(L.B)&&S->Units[L.A].Live&&S->Units[L.B].Live&&Sees(S->Units[L.B].Pos,1500,.6,nullptr)) Runs1.Add(L.Kind);
		for (int32 I=0;I<S->Units.Num();I++)
		{
			const auto& U=S->Units[I];
			if (!Idle1.Contains(U.Kind)||Runs1.Contains(U.Kind)||!Sees(U.Pos+FVector(0,0,90),1500,.75,nullptr)) continue;
			const auto* D=S->Def(U.Kind);
			if (UGenesisSave::Crate(U.Kind)?U.Input.Num()+U.Output.Num()>0:U.Kind=="Splitter"||U.Kind=="Merger"||U.Kind=="Sorter"?Loaded.Contains(I):U.Live&&(U.Busy||U.Kind=="Campfire"||U.Kind=="Lamp"||U.Kind=="DronePort"||(D&&D->Power>0))) Runs1.Add(U.Kind);
		}
		for (FName K:Idle1) if (Runs1.Contains(K)) Self(*(TEXT("build.")+K.ToString()));
	}
	// The next thing to do. The first two ages he thinks through aloud, step by step; later the page in the corner is enough, until the
	// player is stuck on it. And he thinks of it where it can be done.
	const auto* Want=NextGoal();
	const FString ThisGoal=Want&&!bEndless?TEXT("goal.")+(Want->Item=="PlayerHouse"?FString(TEXT("House")):Want->Item.ToString()):FString();
	if (ThisGoal!=SelfGoal) {SelfGoal=ThisGoal;SelfGoalAt=Now;}
	if (!ThisGoal.IsEmpty()&&!C->bSwim&&!IsModal()&&!Planning()&&(Much>2||S->Era<=1||Now-SelfGoalAt>300))
	{
		const FName Of1=Want->Item;
		const auto* About=S->Def(Of1);
		auto Bed1=[&](FName What,double Within){return Deposits.ContainsByPredicate([&](const FGXDeposit& D){return D.Item==What&&FVector::DistSquared2D(D.Pos,Me)<FMath::Square(Within+D.Radius);});};
		auto Unit1=[&](FName What,double Within){return S->Units.ContainsByPredicate([&](const FGXUnit& U){return (What.IsNone()||U.Kind==What)&&FVector::DistSquared(U.Pos,Me)<Within*Within;});};
		const bool bHere=Of1=="Wood"?S->Held=="Axe":Of1=="Copper"||Of1=="Miner"?Bed1("CopperOre",1000):Of1=="CopperOre"?Unit1("Miner",2000):Of1=="Coal"?Bed1("Coal",1000):Of1=="OilRig"?Bed1("Oil",1500):Of1=="Pump"?PumpWater(Me)
			:Of1=="Windmill"?!Covered&&!InMine(Me):!About||(About->Group!="Build"&&About->Group!="Link")||S->Units.Num()<=3||Unit1(NAME_None,9000);
		if (bHere) Self(*(Want->Auto&&S->Seen.Contains(*(TEXT("Self.")+ThisGoal))?ThisGoal+TEXT("Auto"):ThisGoal)); // the same thing once more, now by machines
	}
	// The first of its kind has words of its own; after that it is a remark.
	auto Turn=[&](const TCHAR* K){const FName F=*(FString(TEXT("first."))+K);Self(GXSelfOf(F)&&!S->Seen.Contains(*(TEXT("Self.")+F.ToString()))?F:FName(K));};

	// The body
	auto Falls=[](float& Was,float Is,float Under){const bool b=Was>=Under&&Is<Under;Was=Is;return b;};
	if (Falls(SelfHealth,C->Health,25)&&C->Health>0) Self("low.health");
	if (Falls(SelfFood,S->Food,25)) Self("low.food");
	if (S->Food<=0) Self("starve");
	const float Warm=S->Warmth;
	if (SelfWarm>=24&&Warm<24) Self("freeze");else if (SelfWarm>=62&&Warm<62) Self("cold");else if (bWasCold&&Warm>75&&bByFire) {bWasCold=false;Self("warm");}
	bWasCold|=Warm<45;SelfWarm=Warm;
	if (Falls(SelfDry,1-Soaked,.4f)&&!C->bSwim) Self("wet");
	if (C->bSwim!=bSelfSwim) {bSelfSwim=C->bSwim;if (bSelfSwim) SelfSwam=0;Self(bSelfSwim?FName("swim"):FName("swim.out"));}

	// The hour and the sky
	const int32 Part=Night()?2:Hour()<9?1:0;
	if (Part!=SelfPart)
	{
		if (SelfPart>=0&&Part==2) Turn(TEXT("night"));
		if (SelfPart>=0&&Part==1) Turn(TEXT("morning"));
		SelfPart=Part;
	}
	const int32 Ground1=GroundAt(Me);
	const bool bRain=Wet>.35f&&!InMine(Me);
	if (bRain!=bSelfRain) {bSelfRain=bRain;if (bRain) {if (Ground1==7) Self("snow");else Turn(TEXT("rain"));}}
	if (BoltAge<1.2f&&BoltNear>.4f) Turn(TEXT("thunder"));

	// Where he is, and what stands before him
	const bool bFoot=!Aboard&&Driving<0&&!C->bSwim&&!InMine(Me);
	Sight(TEXT("see.heath"),bFoot&&Ground1==0&&Gust>1.2f,5);
	Sight(TEXT("see.shore"),bFoot&&Ground1==4,5);
	Sight(TEXT("see.desert"),bFoot&&Ground1==5&&!Night(),5);
	Sight(TEXT("see.snow"),bFoot&&Ground1==7,5);
	if (Ground1==5&&Part==0&&!Covered) Self("heat");
	if (const auto* Isle=AWWIsland::Of(C))
	{
		auto Stands1=[&](const TCHAR* Say,TFunctionRef<bool(FName)> Is,double Within,double Cone)
		{
			if (!Unsaid(Say)) return;
			bool bThere=false;
			for (int32 I=0;I<Isle->PlaceAt.Num()&&!bThere;I++)
			{
				const FVector Way=(Isle->PlaceAt[I]-Eye)*FVector(1,1,0);
				bThere=Is(Isle->PlaceKind[I])&&Way.SizeSquared()<Within*Within&&(Way.SizeSquared()<600.*600||(Way.GetSafeNormal()|Ahead.GetSafeNormal2D())>Cone);
			}
			Sight(Say,bThere&&!InMine(Me));
		};
		Stands1(TEXT("see.mine"),[](FName K){return K=="Shaft";},1300,.8);
		Stands1(TEXT("see.wreck"),[](FName K){return K=="Wreck";},2600,.8); // the hull is long: its name is read from here
		Stands1(TEXT("see.lighthouse"),[&](FName K){return K=="LampRock"&&!S->Milestones.Contains("LampLit");},20000,.93);
		Stands1(TEXT("see.house"),[](FName K){return K=="LakeHouse";},900,.5);
		Stands1(TEXT("see.mast"),[](FName K){return K=="Mast";},2500,.8);
		Stands1(TEXT("see.canopy"),[](FName K){return K=="ChuteBlue"||K=="ChuteOrange";},1200,.8);
	}
	bool bOre=false,bOil=false,bClay=false,bSpring=false;
	for (const auto& D:Deposits)
		if (Sees(D.Pos,900+D.Radius,.8,nullptr)) (D.Item=="Oil"?bOil:D.Item=="Clay"?bClay:bOre)=true;
	Sight(TEXT("see.oil"),bOil);Sight(TEXT("see.clay"),bClay);Sight(TEXT("see.ore"),bOre);
	Sight(TEXT("take.Oil"),bOil&&S->Seen.Contains("Self.see.oil")&&S->Era>=5);
	Sight(TEXT("take.Station"),Station.IsValid()&&Sees(Station->GetActorLocation()+FVector(0,0,150),700,.8,nullptr));
	if (Gust>2.1f&&!Covered&&!InMine(Me)) Self("wind");
	if (Unsaid(TEXT("see.tree"))||Unsaid(TEXT("see.giant")))
	{
		bool bTree=false,bGiant=false;
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
			if (A->RequiredTool==EWWTool::Axe&&!A->bSpent&&FVector::DistSquared2D(A->GetActorLocation(),Me)<600.*600&&Sees(FVector(A->GetActorLocation().X,A->GetActorLocation().Y,Eye.Z),700,.85,nullptr)) (A->TrunkRadius*A->GetActorScale3D().X>40?bGiant:bTree)=true;
		Sight(TEXT("see.giant"),bGiant);Sight(TEXT("see.tree"),bTree&&C->Inventory->CountOf("Axe")<=0);
	}
	if (Unsaid(TEXT("see.lake"))||Unsaid(TEXT("see.sea"))||Unsaid(TEXT("take.Water")))
	{
		bool bLake=false,bSea=false;
		for (int32 I=-1;I<2;I++)
			for (double Off:{500.,1900.})
				if (double Level=0,Deep=0;Afloat(Me+FRotator(0,Eyes.Yaw+20*I,0).Vector()*Off,Level,Deep)&&Deep>60) {(Level<-1300?bSea:bLake)=true;bSpring|=Off<600&&Level>-1300;}
		Sight(TEXT("see.sea"),bSea&&!Aboard);Sight(TEXT("see.lake"),bLake&&!Aboard);
		Sight(TEXT("take.Water"),bSpring&&!C->bSwim&&S->Era>=4);
	}
	bool bGame=false,bKind[5]={};
	const double Far=Night()&&!bLantern?.4:1;
	for (const auto& B:Beasts)
		if (B.IsValid()&&!B->bDead&&FVector::DistSquared(B->GetActorLocation(),Me)<4000.*4000)
		{
			const auto K=B->Kind;
			const double Reach=K==EWWAnimal::Rabbit?2000:K==EWWAnimal::Goat?4000:K==EWWAnimal::Wolf?3500:2500;
			if (!Sees(B->GetActorLocation()+FVector(0,0,B->Middle()),Reach*Far,.9,B.Get())) continue;
			const bool bCalm=!B->Bolts()&&B->Rage<=0;
			bKind[K==EWWAnimal::Rabbit?0:K==EWWAnimal::Wolf?1:K==EWWAnimal::Boar?2:K==EWWAnimal::Goat?3:4]|=bCalm||K==EWWAnimal::Wolf;
			bGame|=bCalm&&K!=EWWAnimal::Wolf&&FVector::DistSquared(B->GetActorLocation(),Me)<2500.*2500;
		}
	Sight(TEXT("see.rabbit"),bKind[0]);Sight(TEXT("see.wolf"),bKind[1],.4);Sight(TEXT("see.boar"),bKind[2]);Sight(TEXT("see.goat"),bKind[3]);Sight(TEXT("see.deer"),bKind[4]);
	if (bGame&&!S->Held.IsNone()&&C->bDuck) Self("hunt.start"); // he stalks it
	if (Aboard&&FMath::Abs(BoatGo)>200) Self("sail");
	if (Aboard) Self(S->Milestones.Contains("Rowboat")?FName("make.Rowboat"):FName("make.Raft"));
	if (Driving>=0) Self("drive");
	if (bLantern&&Night()) Self("make.Lantern");

	// Only his own thoughts
	if (IsModal()||C->bBuild||!Building.IsNone()) return;
	if (bByFire&&Night()&&SelfStill>12) Self("fire");
	if ((SelfAlone+=.5f)>1800&&S->Time>3600&&(Night()||Hour()>18)&&bFoot&&Self("lonely")) SelfAlone=0;
	int32 Runs=0,Stops=0;
	for (int32 I:S->Machines)
		if (const auto& U=S->Units[I];FVector::DistSquared(U.Pos,Me)<1500.*1500&&S->Def(U.Kind)->Power<0&&Sees(U.Pos+FVector(0,0,90),1500,.7,nullptr)) (U.Busy?Runs:Stops)++;
	if (Runs>2&&SelfStill>4) Self("works");
	if (Runs>0) SelfRan=Now;
	else if (Stops>0&&Now-SelfRan<20) {if (Self("stopped")) SelfRan=-1000;} // it ran a moment ago
}
void UGenesisSession::DrawSelf(AWWHUD& H,float W)
{
	if (!SelfLines().IsValidIndex(SelfLine)||C->GetWorld()->GetTimeSeconds()>SelfEnd||Voice>0||bFilm||Title>0||!Alive()) return;
	const auto& L=SelfLines()[SelfLine];
	Subtitle(H,W,Written(L.Az,L.En,L.Tr));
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
	auto Calm=[&]{SelfEnd=SelfBlow=-1000;SelfAt.Reset();SelfErr.Reset();SelfFault.Reset();SelfSky=-1;SelfSore=NAME_None;SelfNow=9;SelfWait.Reset();SelfQuiet=-1000;SelfStill=0;};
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
		Calm();SelfEnd=Now1-5;Self("full");Self("goal.Axe");Self("era.1");Expect(SelfLine<0&&SelfWait.Num()==1&&SelfWait.Contains("era.1"),TEXT("a new age waits for its turn, a goal and a mistake do not"));
		Self("wolf.near");Expect(SelfLine>=0&&FName(List[SelfLine].On)=="wolf.near",TEXT("but of danger he warns at once"));
		Set->SelfTalk=0;Calm();SelfLine=-1;Self("full");Expect(SelfLine<0,TEXT("told to be silent, he is"));
		Set->SelfTalk=3;Set->bRude=false;int32 Bad=0;
		for (const auto& [On,N]:Many) for (int32 I=0;I<4;I++) {Calm();SelfLine=-1;Utter(On,SelfRank(On));Bad+=SelfLine>=0&&List[SelfLine].Rude;}
		Expect(Bad==0,TEXT("without swearing there is none"));
	}
	Set->SelfTalk=Much;Set->bRude=Rude;S->Seen=Seen0;Calm();SelfUsed.Reset();SelfLine=-1;bSelfTest=false;
	if (SelfVoice) SelfVoice->Stop();
	UE_LOG(LogTemp,Display,TEXT("GENESIS SELF %s"),Fail?TEXT("FAIL"):TEXT("PASS"));
}
