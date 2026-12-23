// Ali talks to himself: he names what he picks up and makes, says what comes next, warns, swears when it hurts and when he has done
// something stupid. The game only tells that something happened (Self("full")); what he says, and whether he says anything, is decided here.
// The lines are Tools/ali.json, brought in by Tools/self_lines.py (GenesisSelf.inl); a recording of each, where there is one, is
// /Game/Genesis/Self/<id>_<AZ|EN|TR>. Without one the words are only read. The triggers are listed in design/ilkin/hadiseler.md.
#include "GenesisSession.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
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
	if (Rank==0&&On!="die")
	{
		// A sentence for the first blow; the next ones leave no time for more than a cry.
		const double Since=Now-SelfBlow;
		if (Since>=0&&Since<.3) return true; // the same blow, told twice
		SelfBlow=Now;
		static const TSet<FName> Beastly={"hurt.boar","hurt.deer","hurt.wolf","hurt.goat"};
		if (GXSelfOf("hurt.cry")&&Beastly.Contains(On)) {SelfSore=On;On="hurt.cry";} // what he thinks of the beast he says when it is over
		else if (Since>=0&&Since<6&&GXSelfOf("hurt.cry")) On="hurt.cry";
	}
	// A mistake: the first time he says why, the second time he scolds himself, after that there is nothing left to say.
	static const TSet<FName> Mistakes={"wrong.tool","wrong.fist","miss","missing","full","bed.day","eat.full","eat.none"};
	FName Slip;
	if (Mistakes.Contains(On))
	{
		auto& Err=SelfErr.FindOrAdd(On);
		const double Since=Now-Err.Value;
		Err.Value=Now;
		if (Since<0||Since>120) Err.Key=0;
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
	const FName Once=*(TEXT("Self.")+On.ToString());
	if (Rank==2)
	{
		if (S->Seen.Contains(Once)) return false;
		// It waits its turn, three at most: what was picked up a minute ago is no news.
		SelfWait.AddUnique(On);
		if (SelfWait.Num()>3) SelfWait.RemoveAt(0);
		return false;
	}
	if (Rank==3&&(Much<2||!SelfWait.IsEmpty())) return false; // what he has to teach goes before chatter
	const bool bBusy=Now<SelfEnd;
	if (Rank>0&&(Hushed()||(bBusy&&(Rank>=SelfNow||SelfNow==0)))) return false;
	if (Rank==0&&(Title>0||bFilm)) return false;
	static const float Pause[]={5,25,90}; // seconds between two of a kind
	static const TSet<FName> Seldom={"overload","no.fuel","boat.shallow","truck.steep","heavy"};
	if (const double* Was=SelfAt.Find(On);Was&&Now-*Was<(On=="hurt.cry"?.8:On=="wrong"?12.:Seldom.Contains(On)?120.:Pause[Rank==3?2:Rank])) return false;
	if (Rank==3&&Now-SelfEnd<(Much>2?25:60)) return false;
	if (!Utter(On,Rank)) return false;
	if (!Slip.IsNone()) SelfErr[Slip].Key++;
	if (Faults.Contains(On)) SelfFault.Add(On,Built);
	if (Sky.Contains(On)) SelfSky=Today;
	return true;
}
// He stops in the middle. A lesson that was cut short is given again from its beginning.
void UGenesisSession::SelfBreak(float Fade)
{
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (Now<SelfEnd-1&&SelfNow==2&&SelfLines().IsValidIndex(SelfLine))
	{
		const auto& L=SelfLines()[SelfLine];
		S->Seen.Remove(*(FString(TEXT("Self."))+L.On));S->Seen.Remove(*(FString(TEXT("Self."))+L.Id));
		SelfUsed.Remove(SelfLine);SelfWait.Insert(FName(L.On),0);
	}
	if (SelfVoice) SelfVoice->FadeOut(Fade,0);
	SelfVoice=nullptr;SelfEnd=FMath::Min(SelfEnd,Now);
}
bool UGenesisSession::Utter(FName On,int32 Rank)
{
	const auto* Of=GXSelfOf(On);
	if (!Of) return false;
	const auto& List=SelfLines();
	const bool Rude=UWWUserSettings::Get()->bRude,bNews=S->Milestones.Contains("Answered");
	// Of a strong line and its calm half only one is ever heard, and nobody mourns friends he has heard from.
	auto May=[&](const FGXSelf& Of1){return (Rude?Of1.Rude||!Of1.Half:!Of1.Rude)&&!(bNews&&Of1.Lost)&&!(Of1.Once&&S->Seen.Contains(*(FString(TEXT("Self."))+Of1.Id)));};
	// One of its lines, none a second time before all of them have been heard.
	TArray<int32> Open;
	for (int32 Pass=0;Pass<2&&Open.IsEmpty();Pass++)
	{
		for (int32 I:*Of) if (May(List[I])&&!SelfUsed.Contains(I)) Open.Add(I);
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
	const FString File=FString(L.Id)+TEXT("_")+Tr(TEXT("AZ"),TEXT("EN"),TEXT("TR"));
	auto* Wave=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Self/%s.%s"),*File,*File),nullptr,LOAD_NoWarn|LOAD_Quiet);
	const float Loud=UWWUserSettings::Get()->SelfVolume;
	if (Wave&&Loud>0) SelfVoice=UGameplayStatics::SpawnSound2D(C,Wave,Loud,1,0,nullptr,false,false);
	const float Long=Wave?Wave->GetDuration():FMath::Max(1.6f,.9f+.065f*Tr(L.Az,L.En,L.Tr).Len());
	SelfEnd=Now+Long+.25;
	if (bSelfTest) UE_LOG(LogTemp,Display,TEXT("GENESIS SELF says %s (%s), %.1f s"),L.Id,*On.ToString(),Long);
	return true;
}
// What nobody tells him: the state of his body, the hour, the weather, what stands before him.
void UGenesisSession::SelfTick(float Dt)
{
	if (!bPlaced||!S||SelfLines().IsEmpty()||Title>0||(NoSave&&!bSelfTest)) return;
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (Hushed()&&Now<SelfEnd&&SelfNow>0) SelfBreak(.3f); // the radio, a note: he listens
	const FVector Me=C->GetActorLocation();
	const FRotator Eyes=C->GetControlRotation();
	if (!Eyes.Equals(SelfEyes,.05f)||FVector::DistSquared(Me,SelfSpot)>400||Action>0) {SelfEyes=Eyes;SelfSpot=Me;SelfStill=0;}
	else SelfStill+=Dt;
	if ((SelfLook-=Dt)>0||Frozen()) return;
	SelfLook=.5f;
	const auto* Want=NextGoal();
	const FString ThisGoal=Want&&!bEndless?TEXT("goal.")+Want->Item.ToString():FString();
	if (!SelfWait.IsEmpty()&&!Hushed()&&!IsModal()&&!Planning()&&Now-SelfEnd>(SelfNow==2?2.5:1.))
	{
		const FName Next=SelfWait[0];SelfWait.RemoveAt(0);
		const FString Told=Next.ToString();
		const bool bPast=Told.StartsWith(TEXT("goal."))&&Told!=ThisGoal&&Told!=ThisGoal+TEXT("Auto"); // done before he came to it
		if (!bPast&&!S->Seen.Contains(*(TEXT("Self.")+Told))) Utter(Next,2);
	}
	// The beast is gone or down, and he finds his words. Too late is too late.
	if (!SelfSore.IsNone()&&Now-SelfBlow>6)
	{
		if (Now-SelfBlow<25&&C->Health>0&&!Hushed()) Utter(SelfSore,0);
		SelfSore=NAME_None;
	}

	// The first of each thing: taken, made or built. An older world has seen most of it.
	const bool bOld=!S->Seen.Contains("Self.on")&&S->Time>30;
	S->Seen.AddUnique("Self.on");
	auto First=[&](const FString& K){if (bOld) S->Seen.AddUnique(*(TEXT("Self.")+K));else Self(*K);};
	for (const auto& T:S->Made)
		if (const auto* D=S->Def(T.Item);D&&T.Count>0&&!SelfKnown.Contains(T.Item))
		{
			SelfKnown.Add(T.Item);
			First((D->Group=="Build"||D->Group=="Link"?TEXT("build."):D->Group=="Craft"?TEXT("make."):TEXT("take."))+T.Item.ToString());
		}
	if (S->Era!=SelfEra) {const bool bNew=SelfEra>=0;SelfEra=S->Era;if (bNew&&S->Era>0) Self(*FString::Printf(TEXT("era.%d"),S->Era));}
	if (SelfWait.IsEmpty())
	{
		if (S->Time<60) Self("start");
		if (!ThisGoal.IsEmpty())
		{
			Self(*(Want->Auto&&S->Seen.Contains(*(TEXT("Self.")+ThisGoal))?ThisGoal+TEXT("Auto"):ThisGoal)); // the same thing once more, now by machines
		}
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
	if (C->bSwim!=bSelfSwim) {bSelfSwim=C->bSwim;Self(bSelfSwim?FName("swim"):FName("swim.out"));}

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

	// Where he is, and what is close by
	static const TCHAR* const Grounds[]={TEXT("see.heath"),nullptr,nullptr,nullptr,TEXT("see.shore"),TEXT("see.desert"),nullptr,TEXT("see.snow")};
	if (Ground1>=0&&Ground1<8&&Grounds[Ground1]) First(Grounds[Ground1]);
	if (Ground1==5&&Part==0&&!Covered) Self("heat");
	if (const auto* Isle=AWWIsland::Of(C))
	{
		for (int32 I=0;I<Isle->PlaceAt.Num();I++)
		{
			const FName K=Isle->PlaceKind[I];
			const TCHAR* Say=K=="Shaft"?TEXT("see.mine"):K=="Wreck"||K=="Plane"?TEXT("see.wreck"):K=="LampRock"?TEXT("see.lighthouse"):K=="LakeHouse"||K=="ReedHuts"?TEXT("see.house"):K=="Mast"?TEXT("see.mast"):K.ToString().StartsWith(TEXT("Chute"))?TEXT("see.canopy"):nullptr;
			if (Say&&FVector::DistSquared2D(Isle->PlaceAt[I],Me)<FMath::Square(K=="LampRock"?30000.:4500.)) First(Say);
		}
	}
	for (const auto& D:Deposits) if (FVector::DistSquared2D(D.Pos,Me)<FMath::Square(1500.+D.Radius)) First(D.Item=="Oil"?TEXT("see.oil"):D.Item=="Clay"?TEXT("see.clay"):TEXT("see.ore"));
	if (Gust>2.1f&&!Covered&&!InMine(Me)) Self("wind");
	auto Unseen=[&](const TCHAR* K){return !S->Seen.Contains(*(FString(TEXT("Self."))+K))&&GXSelfOf(K);};
	if (Unseen(TEXT("see.tree"))||Unseen(TEXT("see.giant")))
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
			if (A->RequiredTool==EWWTool::Axe&&!A->bSpent&&FVector::DistSquared2D(A->GetActorLocation(),Me)<500.*500) First(A->TrunkRadius*A->GetActorScale3D().X>40?TEXT("see.giant"):TEXT("see.tree"));
	if (Unseen(TEXT("see.lake"))||Unseen(TEXT("see.sea")))
		for (int32 I=0;I<8;I++)
			if (double Level=0,Deep=0;Afloat(Me+FRotator(0,45*I,0).Vector()*1800,Level,Deep)&&Deep>100) First(Level<-1300?TEXT("see.sea"):TEXT("see.lake"));
	bool bGame=false;
	for (const auto& B:Beasts)
		if (B.IsValid()&&!B->bDead)
		{
			const double Off=FVector::DistSquared(B->GetActorLocation(),Me);
			if (Off<3500.*3500) First(B->Kind==EWWAnimal::Rabbit?TEXT("see.rabbit"):B->Kind==EWWAnimal::Wolf?TEXT("see.wolf"):B->Kind==EWWAnimal::Boar?TEXT("see.boar"):B->Kind==EWWAnimal::Goat?TEXT("see.goat"):TEXT("see.deer"));
			bGame|=Off<2500.*2500&&B->Kind!=EWWAnimal::Wolf;
		}
	if (bGame&&!S->Held.IsNone()&&(C->bDuck||C->bSprint)) Self("hunt.start");
	if (Aboard&&FMath::Abs(BoatGo)>200) Self("sail");
	if (Driving>=0&&C->GetWorld()->GetTimeSeconds()-SelfEnd>90) Self("drive");

	// Only his own thoughts
	if (IsModal()||C->bBuild||!Building.IsNone()) return;
	if (SelfStill>120) Self("idle");
	if (bByFire&&SelfStill>12) Self("fire");
	if ((SelfAlone+=.5f)>1800&&Self("lonely")) SelfAlone=0;
	if (SelfStill>6)
	{
		int32 Runs=0,Stops=0;
		for (int32 I:S->Machines)
			if (const auto& U=S->Units[I];FVector::DistSquared(U.Pos,Me)<1500.*1500&&S->Def(U.Kind)->Power<0) (U.Busy?Runs:Stops)++;
		if (Runs>2) Self("works");else if (Stops>0&&Runs<=0) Self("stopped");
	}
}
void UGenesisSession::DrawSelf(AWWHUD& H,float W)
{
	if (!SelfLines().IsValidIndex(SelfLine)||C->GetWorld()->GetTimeSeconds()>SelfEnd||Voice>0||bFilm||Title>0||!Alive()) return;
	const auto& L=SelfLines()[SelfLine];
	const FString Text=Tr(L.Az,L.En,L.Tr);
	// Two rows when it is long, broken at the space nearest its middle.
	int32 Cut=-1;
	if (Text.Len()>64) for (int32 I=0;I<Text.Len();I++) if (Text[I]==' '&&(Cut<0||FMath::Abs(I-Text.Len()/2)<FMath::Abs(Cut-Text.Len()/2))) Cut=I;
	const FLinearColor Tint(.93f,.9f,.83f);
	if (Cut<0) H.Middle(Text,W/2,884,Tint,1.25f);
	else {H.Middle(Text.Left(Cut),W/2,860,Tint,1.25f);H.Middle(Text.Mid(Cut+1),W/2,892,Tint,1.25f);}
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
	auto Calm=[&]{SelfEnd=SelfBlow=-1000;SelfAt.Reset();SelfErr.Reset();SelfFault.Reset();SelfSky=-1;SelfSore=NAME_None;SelfNow=9;SelfWait.Reset();};
	TMap<FName,int32> Many;
	for (const auto& L:List) Many.FindOrAdd(FName(L.On))++;
	int32 Sounds1=0,Twice=0,Mute=0;
	for (const auto& [On,N]:Many)
	{
		TSet<int32> Heard1;int32 Last=-1;
		for (int32 I=0;I<N*2;I++) {Calm();if (Utter(On,SelfRank(On))) {Twice+=N>1&&SelfLine==Last;Last=SelfLine;Heard1.Add(SelfLine);}}
		int32 Due=0; // the calm half of a pair stays unsaid while he may swear, and what is said of lost friends once they answer
		for (const auto& L:List) Due+=FName(L.On)==On&&(L.Rude||!L.Half)&&!(L.Lost&&S->Milestones.Contains("Answered"));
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
		Calm();Self("hurt.wolf");Expect(FName(List[SelfLine].On)=="hurt.cry"&&SelfSore=="hurt.wolf",TEXT("a bite is a cry, the words come after the fight"));
		auto Later=[&]{for (auto& [K,V]:SelfErr) V.Value-=40;for (auto& [K,V]:SelfAt) V-=40;SelfEnd=-1000;SelfNow=9;SelfLine=-1;};
		Calm();Self("wrong.tool");const bool bWhy=SelfLine>=0&&FName(List[SelfLine].On)=="wrong.tool";
		Later();Self("wrong.tool");const bool bScold=SelfLine>=0&&FName(List[SelfLine].On)=="wrong";
		Later();Self("wrong.tool");Expect(bWhy&&bScold&&SelfLine<0,TEXT("a mistake: why, then a scolding, then silence"));
		Calm();Self("take.Stone");SelfLook=0;SelfTick(.01f);
		Expect(S->Seen.Contains("Self.take.Stone"),TEXT("the first stone is named"));
		Self("hurt.fall");Expect(!S->Seen.Contains("Self.take.Stone")&&SelfWait.Contains("take.Stone"),TEXT("a lesson cut short waits to be given again"));
		S->Seen.AddUnique("Self.take.Stone");
		Calm();Self("take.Stone");Expect(SelfWait.IsEmpty(),TEXT("and only the first"));
		Set->SelfTalk=0;Calm();SelfLine=-1;Self("full");Expect(SelfLine<0,TEXT("told to be silent, he is"));
		Set->SelfTalk=3;Set->bRude=false;int32 Bad=0;
		for (const auto& [On,N]:Many) for (int32 I=0;I<4;I++) {Calm();SelfLine=-1;Utter(On,SelfRank(On));Bad+=SelfLine>=0&&List[SelfLine].Rude;}
		Expect(Bad==0,TEXT("without swearing there is none"));
	}
	Set->SelfTalk=Much;Set->bRude=Rude;S->Seen=Seen0;Calm();SelfUsed.Reset();SelfLine=-1;bSelfTest=false;
	if (SelfVoice) SelfVoice->Stop();
	UE_LOG(LogTemp,Display,TEXT("GENESIS SELF %s"),Fail?TEXT("FAIL"):TEXT("PASS"));
}
