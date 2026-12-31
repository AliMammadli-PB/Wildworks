// A factory at work: what it made in the last minute (the window with it, P, is in GenesisLedger.cpp), the
// sound of the nearest machines, the smoke over their chimneys, and a big test factory to measure the frame rate with.
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "WWDiary.h"
#include "WWCharacter.h"
#include "GenesisPaint.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "UObject/UnrealType.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count); // WWCharacter.cpp

// ---- the last minute, for the window
void UGenesisSession::Tally()
{
	if (++PastClock<5) return;
	PastClock=0;
	FlowPast.Add(MoveTemp(S->Flow));
	S->Flow.Reset();
	if (FlowPast.Num()>12) FlowPast.RemoveAt(0);
}
// ---- what a machine sounds like, and how far its chimney is from its foot
struct FGXTrade{FName Kind,Sound;float Loud;FVector Flue;float Puff;}; // Puff 0: no smoke
static const FGXTrade* GXTrade(FName Kind)
{
	static const FGXTrade List[]={
		{"Miner","LoopMiner",.55f,FVector::ZeroVector,0},{"Smelter","LoopSmelter",.6f,FVector(0,0,190),1.1f},{"Press","LoopPress",.6f,FVector::ZeroVector,0},
		{"Assembler","LoopAssembler",.45f,FVector::ZeroVector,0},{"Pump","LoopPump",.45f,FVector::ZeroVector,0},{"OilRig","LoopOilRig",.55f,FVector::ZeroVector,0},
		{"Refinery","LoopRefinery",.5f,FVector(-58,-46,722),1.2f},{"CoalGen","LoopCoalGen",.7f,FVector(-34,-8,220),1.7f},{"Bio","LoopCoalGen",.4f,FVector(-10,0,203),1.1f},{"Burner","LoopCoalGen",.26f,FVector(38,-20,250),1.15f},
		{"FuelGen","LoopFuelGen",.6f,FVector(14,0,176),1.2f},{"Windmill","LoopWindmill",.4f,FVector(0,0,700),0},{"Server","LoopServer",.45f,FVector::ZeroVector,0},
		{"Booster","LoopPump",.4f,FVector::ZeroVector,0},{"Greenhouse","LoopPump",.18f,FVector::ZeroVector,0},{"Synth","LoopAssembler",.5f,FVector::ZeroVector,0},{"Forester","LoopAssembler",.4f,FVector::ZeroVector,0},{"Fusion","LoopServer",.7f,FVector::ZeroVector,0}};
	for (const auto& T:List) if (T.Kind==Kind) return &T;
	return nullptr;
}
static float GXPitch(int64 Key) {return .94f+.12f*(GetTypeHash(Key)%97)/96.f;} // no two of a kind in step
static bool GXStarts() // has the big generator a voice of its own: five and a half seconds of starting, a loop, four seconds of running down?
{
	static const bool Has=!WWLoadSounds(TEXT("gen_start"),1).IsEmpty()&&!WWLoadSounds(TEXT("gen_stop"),1).IsEmpty();
	return Has;
}
void UGenesisSession::RunGen(const FGXUnit& U,FGXVisual& V,float Dt)
{
	const float Clock=C->GetWorld()->GetTimeSeconds();
	const double Off=FVector::DistSquared(U.Pos,C->Camera->GetComponentLocation());
	if (U.Live&&U.Busy) V.Newest=Clock;
	const bool Runs=Clock-V.Newest<1.5f,bDiesel=U.Kind=="FuelGen"; // what is asked of it comes and goes; it does not stop for a moment without
	V.Fresh+=Dt;
	if (Runs!=(V.Ride>0))
	{
		V.Ride=Runs;V.Fresh=0;
		if (Clock<15&&Runs) {V.Fresh=99;V.Pace=1;} // it was running when he came
		else if (bDiesel&&GXStarts()&&Off<9000.*9000) WWSay(C,WWLoadSounds(Runs?TEXT("gen_start"):TEXT("gen_stop"),1)[0],U.Pos+FVector(0,0,150),EWWReach::Machine,.6f,GXPitch(U.Id));
	}
	const bool Turning=Runs&&(!bDiesel||V.Fresh>1.6f); // first the starter
	V.Pace=FMath::FInterpConstantTo(V.Pace,Turning?1.f:0.f,Dt,bDiesel?(Turning?.3f:.25f):Turning?.16f:.1f); // a turbine takes its time
	if (Off>9000.*9000||V.Lumps.Num()<5) return;
	auto Dark=[](TWeakObjectPtr<UStaticMeshComponent>& M,float Out) // custom primitive data 1, as UpdateVisuals gives it to the whole machine
	{
		if (!M.IsValid()) return;
		const auto& Now=M->GetCustomPrimitiveData().Data;
		if (!Now.IsValidIndex(1)||FMath::Abs(Now[1]-Out)>.01f) M->SetCustomPrimitiveDataFloat(1,Out);
	};
	Dark(V.Lumps[2],U.Live?0:1);
	const float Blink=FMath::Frac(Clock*.8f+U.Id*.37f);
	Dark(V.Lumps[4],Runs?1-FMath::SmoothStep(0.f,.08f,Blink)*(1-FMath::SmoothStep(.3f,.45f,Blink)):1);
	const float Speed=FMath::SmoothStep(0.f,1.f,V.Pace);
	Dark(V.Lumps[3],bDiesel?(Turning?0:1):1-Speed); // a fire, or the plasma, comes and goes slowly
	if (V.Lumps[1].IsValid()) // the gas holds the lid of its stack open, and it trembles on it
		V.Lumps[1]->SetRelativeRotation(FQuat(FVector::YAxisVector,FMath::DegreesToRadians(Speed*(56+1.6f*FMath::Sin(Clock*23+U.Id)+1.1f*FMath::Sin(Clock*37)))));
	if (Speed<=0) return;
	for (auto* Fan:{&V.Turns,&V.Lumps[0]}) if (Fan->IsValid()) (*Fan)->AddLocalRotation(FQuat(FVector::ZAxisVector,Dt*Speed*8.4f));
	if (V.Wheel.IsValid()) V.Wheel->AddLocalRotation(FQuat(FVector::XAxisVector,Dt*Speed*(bDiesel?11.f:9.f)));
}
// The wood burner (Art/blender/burner.py): its wheel stands on the shaft behind it, its fire is seen through the slots of the door.
void UGenesisSession::DressBurner(const FGXUnit& U,FGXVisual& V)
{
	auto Put=[&](FName K,FVector At)->UStaticMeshComponent*
	{
		auto* Mesh=V.Body.IsValid()?Model(K):nullptr;
		if (!Mesh) return nullptr;
		auto* M=NewObject<UStaticMeshComponent>(V.Body.Get());
		M->SetMobility(EComponentMobility::Movable);
		M->SetupAttachment(V.Body->GetStaticMeshComponent());
		M->SetStaticMesh(Mesh);
		M->SetRelativeLocation(At);
		M->SetCollisionProfileName("NoCollision");
		M->RegisterComponent();
		V.Body->AddInstanceComponent(M);
		return M;
	};
	if (Model("Burner")==Model("Bio")) return; // not brought in yet: another machine stands for it
	V.Wheel=Put("BurnerWheel",FVector(-36,78,74));
	V.Lumps.Reset();V.Lumps.Add(Put("BurnerRun",FVector::ZeroVector));
	V.Pace=0;V.Newest=-99;
	if (V.Wheel.IsValid()) V.Wheel->SetRelativeRotation(FQuat(FVector::YAxisVector,FMath::Fmod(U.Id*1.7f,2*PI))); // no two in step
}
void UGenesisSession::RunBurner(const FGXUnit& U,FGXVisual& V,float Dt)
{
	const float Clock=C->GetWorld()->GetTimeSeconds();
	if (U.Live&&U.Busy) V.Newest=Clock;
	V.Pace=FMath::FInterpConstantTo(V.Pace,Clock-V.Newest<1.5f?1.f:0.f,Dt,.22f); // the wheel is heavy: it starts slowly and runs on
	if (FVector::DistSquared(U.Pos,C->Camera->GetComponentLocation())>9000.*9000) return;
	const float Speed=FMath::SmoothStep(0.f,1.f,V.Pace);
	if (V.Lumps.Num()&&V.Lumps[0].IsValid()) // its fire breathes
	{
		const float Out=1-Speed*(.86f+.14f*FMath::PerlinNoise1D(Clock*5+U.Id*3.7f));
		const auto& Now=V.Lumps[0]->GetCustomPrimitiveData().Data;
		if (!Now.IsValidIndex(1)||FMath::Abs(Now[1]-Out)>.02f) V.Lumps[0]->SetCustomPrimitiveDataFloat(1,Out);
	}
	if (Speed>0&&V.Wheel.IsValid()) V.Wheel->AddLocalRotation(FQuat(FVector::YAxisVector,Dt*Speed*13));
}
// The hands alone get a breath of light of their own: in the shade of the trees they were black against the ground.
UPointLightComponent* UGenesisSession::NearLight(AActor* On,USceneComponent* To)
{
	auto* L=NewObject<UPointLightComponent>(On);
	L->SetMobility(EComponentMobility::Movable);
	L->SetupAttachment(To);
	// Behind and above the eyes, so that the sleeves and the fingers get the same. At arm's length it was four times the sun
	// (which is 7 lux here) and burned gloves and sleeves out to white.
	L->SetRelativeLocation(FVector(-30,0,35));
	L->SetIntensityUnits(ELightUnits::Candelas);
	L->SetAttenuationRadius(260);
	L->SetSourceRadius(18);
	L->SetCastShadows(false);
	L->SetLightingChannels(false,true,false);
	if (auto* Mega=FindFProperty<FBoolProperty>(L->GetClass(),TEXT("bAllowMegaLights"))) Mega->SetPropertyValue_InContainer(L,false); // the hands' own light stays as it was (Shades)
	L->RegisterComponent();
	return L;
}
void UGenesisSession::LightHands(bool bNow)
{
	if (!HandLight) {HandLight=NearLight(C,C->Camera);bNow=true;}
	const float Clock=Hour(),Day=FMath::Clamp(Clock-5.5f,0.f,1.f)*FMath::Clamp(19.5f-Clock,0.f,1.f);
	static const float Asked=[]{float V=-1;FParse::Value(FCommandLine::Get(),TEXT("gxhandlight="),V);return V;}(); // dev: 0 turns it off
	HandLit=Asked>=0?Asked:FMath::Lerp(.3f,.5f,Day); // about half a lux at the hands
	if (bNow) HandLight->SetIntensity(HandLit*(Signal?Signal->Shine():1));
}
void UGenesisSession::Hum(float Dt)
{
	if (HandLight) HandLight->SetIntensity(FMath::FInterpTo(HandLight->Intensity,HandLit*(Signal?Signal->Shine():1),Dt,5.f)); // when he has taken the radio off the ground his hands went dark between two pictures
	const FWWStep Timed1(TEXT("the sound of machines"));
	if (!bPlaced||(HumClock+=Dt)<.5f) return;
	HumClock=0;
	LightHands(false);
	if (!bNearLit)
	{
		bNearLit=true;
		TArray<UPrimitiveComponent*> Near={C->ToolMesh.Get()};
		for (auto& Part:ViewParts) Near.Add(Part.Get());
		for (auto& Glove:Fingers) Near.Add(Glove.Get());
		if (Body)
		{
			Near.Add(Body.Get());
			for (const auto& Child:Body->GetAttachChildren()) Near.Add(Cast<UPrimitiveComponent>(Child.Get()));
		}
		for (auto* P:Near) if (P) P->SetLightingChannels(true,true,false);
	}
	Smoke();
	// The nearest machines at work, and the three nearest belts that carry something, each with a voice of its own.
	struct FHeard{double Far;int64 Key;FName Sound;float Loud;FVector At;};
	TArray<FHeard> List,Belts,Drills;
	const FVector Ear=C->Camera->GetComponentLocation();
	constexpr double Reach=2600.*2600;
	// A belt is empty for a moment between two things and a press waits for the next plate: the sound goes on for a while, and
	// one already heard gives way only to another clearly nearer. Without this they broke off and began again twice a second.
	const float Clock1=C->GetWorld()->GetTimeSeconds();
	auto Goes=[&](int64 Key,bool Now){if (Now) {LastRan.Add(Key,Clock1);return true;} const float* T=LastRan.Find(Key);return T&&Clock1-*T<4;};
	auto Rank=[&](int64 Key,double Far){return VoiceOf.Contains(Key)?Far*.6:Far;};
	static const bool bBlows=!WWLoadSounds(TEXT("press_hit"),3).IsEmpty();
	for (int32 I:S->Machines)
	{
		const auto& U=S->Units[I];
		const bool bOwn=U.Big&&U.Kind=="FuelGen"&&GXStarts()&&Sounds.Contains("LoopGenBig")&&Bodies.IsValidIndex(I); // its loop comes in where its start ends, and goes as its stop begins
		const auto* T=GXTrade(U.Kind)&&(bOwn?Bodies[I].Ride>0&&Bodies[I].Fresh>5:Goes(U.Id,U.Live&&U.Busy))?GXTrade(U.Kind):nullptr;
		if (const double D=FVector::DistSquared(U.Pos,Ear);T&&D<Reach)
		{
			if (U.Big&&U.Kind=="Press"&&bBlows) {List.Add({Rank(U.Id,D),U.Id,"LoopPump",.3f,U.Pos+FVector(0,0,300)});continue;} // its oil pump; its blows come with its ram (RunWorks)
			if (!U.Big||U.Kind!="Miner"||!Sounds.Contains("LoopDrill")) {List.Add({Rank(U.Id,D),U.Id,bOwn?FName("LoopGenBig"):T->Sound,T->Loud,U.Pos+FVector(0,0,T->Flue.Z>400?T->Flue.Z:U.Big?150:100)});continue;}
			// The big miner is heard twice: its auger in the rock, and the crusher that the stones fall into. No more than three of them.
			const FRotator Face(0,U.Yaw,0);
			Drills.Add({Rank(U.Id,D),U.Id,"LoopDrill",.75f,U.Pos+Face.RotateVector(FVector(-20,0,40))});
			Drills.Add({Rank(U.Id,D)+1,int64(U.Id)|(int64(1)<<62),"LoopCrusher",.6f,U.Pos+Face.RotateVector(FVector(103,0,110))});
		}
	}
	for (int32 I=0;I<Lines.Num()&&I<S->Links.Num();I++)
	{
		const auto& Link1=S->Links[I];
		const int64 Key=(int64(Link1.From)<<32)|int64(Link1.To);
		if (!UGenesisSave::IsBelt(Link1.Kind)||!Goes(Key,!Link1.Load.IsEmpty()&&UGenesisSave::Moves(Link1)&&S->Units[Link1.A].Live)) continue;
		double Best=1200.*1200;FVector At=FVector::ZeroVector;bool Close=false;
		for (int32 J=0;J<Lines[I].Path.Num();J+=4) if (const double D=FVector::DistSquared(Lines[I].Path[J],Ear);D<Best) {Best=D;At=Lines[I].Path[J];Close=true;}
		if (Close) Belts.Add({Rank(Key,Best),Key,"LoopBelt",.42f,At});
	}
	for (int32 I=0;I<Lines.Num()&&I<S->Links.Num();I++)
		if (const auto& Way=S->Links[I];UGenesisSave::Flies(Way.Kind)&&Lines[I].Part.IsValid())
		{
			const int64 Key=(int64(Way.From)<<32)|int64(Way.To);
			const FVector At=Lines[I].Part->GetActorLocation();
			if (const double D=FVector::DistSquared(At,Ear);D<Reach&&Way.Travel>0&&S->Units[Way.A].Live&&S->Units[Way.B].Live) List.Add({Rank(Key,D),Key,Way.Kind=="Air"?FName("LoopDrone"):FName("LoopWindmill"),Way.Kind=="Air"?.55f:.4f,At});
		}
	auto Nearer=[](const FHeard& A,const FHeard& B){return A.Far<B.Far;};
	List.Sort(Nearer);Belts.Sort(Nearer);Drills.Sort(Nearer);
	Drills.SetNum(FMath::Min(Drills.Num(),6));
	List.SetNum(FMath::Min(List.Num(),13-Drills.Num()));List.Append(Drills);Belts.SetNum(FMath::Min(Belts.Num(),3));
	List.Append(Belts);
	if (!Earshot) Earshot=WWReach(EWWReach::Machine);
	for (int32 I=0;I<Voices.Num();I++)
	{
		if (!VoiceOf[I]) continue;
		const auto* Still=List.FindByPredicate([&](const FHeard& Heard){return Heard.Key==VoiceOf[I];});
		if (Still&&Voices[I]->Sound==Sounds.FindRef(Still->Sound)) {if (Still->Sound=="LoopBelt"||Still->Sound=="LoopDrone") Voices[I]->SetWorldLocation(Still->At);continue;}
		Voices[I]->FadeOut(.7f,0);VoiceOf[I]=0;
	}
	for (const auto& V:Voices) V->SetVolumeMultiplier(FMath::Max(.001f,WWFx));
	for (const auto& Heard:List)
	{
		auto* Wave=Sounds.FindRef(Heard.Sound).Get();
		if (!Wave||VoiceOf.Contains(Heard.Key)) continue;
		int32 Free=INDEX_NONE;
		for (int32 I=0;I<Voices.Num();I++) if (!VoiceOf[I]&&!Voices[I]->IsPlaying()) {Free=I;break;}
		if (Free==INDEX_NONE)
		{
			if (Voices.Num()>=22) continue;
			auto* New=NewObject<UAudioComponent>(C);
			New->bAutoActivate=false;New->SetUsingAbsoluteLocation(true);
			New->AttenuationSettings=Earshot;
			New->SetupAttachment(C->GetRootComponent());
			New->RegisterComponent();
			Free=Voices.Add(New);VoiceOf.Add(0);
		}
		auto* Say=Voices[Free].Get();
		VoiceOf[Free]=Heard.Key;
		Say->SetSound(Wave);
		Say->SetWorldLocation(Heard.At);
		Say->SetPitchMultiplier(GXPitch(Heard.Key));
		Say->FadeIn(.6f,Heard.Loud,Wave->GetDuration()<100?FMath::FRandRange(0.f,Wave->GetDuration()*.9f):0.f);
	}
	if (UE_LOG_ACTIVE(LogTemp,VeryVerbose)) // dev: what is heard now
	{
		FString Now;
		for (int32 I=0;I<Voices.Num();I++) if (Voices[I]->IsPlaying()) Now+=FString::Printf(TEXT(" %s@%.0fm%s"),*GetNameSafe(Voices[I]->Sound),FVector::Dist(Voices[I]->GetComponentLocation(),Ear)/100,VoiceOf[I]?TEXT(""):TEXT("(fading)"));
		UE_LOG(LogTemp,VeryVerbose,TEXT("GENESIS hum:%s | music %s %d"),*Now,MusicLoop?*GetNameSafe(MusicLoop->Sound):TEXT("none"),MusicLoop&&MusicLoop->IsPlaying());
	}
}
void UGenesisSession::Smoke()
{
	const int32 Quality=UWWUserSettings::Get()->GetVisualEffectQuality();
	if (Quality<1) return;
	TArray<TPair<double,int32>> Lit;
	const FVector Eye=C->Camera->GetComponentLocation();
	for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
	{
		const auto& U=S->Units[I];
		const bool Fire=U.Kind=="Campfire"||U.Kind=="Kiln";
		if (!U.Live||!Bodies[I].Body.IsValid()||(!Fire&&!U.Busy)) continue;
		const auto* T=GXTrade(U.Kind);
		if (!Fire&&(!T||T->Puff<=0)) continue;
		if (const double D=FVector::DistSquared(U.Pos,Eye);D<FMath::Square(U.Kind=="Kiln"?15000.:6000.)) Lit.Emplace(D,I); // the smoke over his own roof is seen from far off
	}
	Lit.Sort([](const auto& A,const auto& B){return A.Key<B.Key;});
	for (int32 N=0;N<FMath::Min(Lit.Num(),3+3*Quality);N++)
	{
		const auto& U=S->Units[Lit[N].Value];
		const auto* T=GXTrade(U.Kind);
		const auto* Tall=U.Big?Large(U.Kind):nullptr;
		if (U.Kind=="Kiln") // wood smoke, pale but thick: the thin breath of an open fire was all it had, and nobody saw it (312)
		{
			const FVector Top=FlueOf(U);
			auto* Oven=Bodies[Lit[N].Value].Body.Get();
			const bool bOver=Top.Z>U.Pos.Z+220; // out of a chimney over the roof
			const bool bIn=!bOver&&S->Units.ContainsByPredicate([&](const FGXUnit& H){return InRoom(H,Top);});
			const float Low=U.Input.IsEmpty()?.6f:1.f; // it only burns down
			const float Up=bIn?22.f:95+12*Gust,Thick=bIn?.4f:bOver?1.5f:1.f;
			WWPuff(Oven,Top,FLinearColor(.38f,.39f,.41f,(bIn?.09f:.46f)*Low),Thick,1,Up);
			// A puff lives three seconds; where it ends a wider and thinner one goes on, so that the column stands twice as high.
			if (bOver) WWPuff(Oven,Top+WindWay()*FMath::Clamp(Gust,0.f,3.f)*75+FVector(0,0,Up*2.4f),FLinearColor(.4f,.41f,.43f,.24f*Low),Thick*1.5f,1,Up);
			continue;
		}
		FVector At=U.Pos+(T?FRotator(0,U.Yaw,0).RotateVector(Tall?Tall->Flue:T->Flue):FVector(0,0,85));
		if (U.Kind=="Burner") // logs burn in it: the smoke of a kiln, and from the cellar it goes up the chimney
		{
			const FVector Top=FlueOf(U);
			WWPuff(Bodies[Lit[N].Value].Body.Get(),Top.IsZero()?At:Top,FLinearColor(.36f,.37f,.39f,.44f),T->Puff,1,90+15*Gust);
			continue;
		}
		const FLinearColor Tint=!T?FLinearColor(.5f,.5f,.5f,.05f):U.Clean>0?FLinearColor(.7f,.74f,.8f,.14f):U.Kind=="CoalGen"?FLinearColor(.06f,.065f,.075f,.6f):U.Kind=="Refinery"?FLinearColor(.66f,.7f,.76f,.32f):FLinearColor(.2f,.22f,.25f,.42f); // a little blue: the low sun turned it red
		WWPuff(Bodies[Lit[N].Value].Body.Get(),At,Tint,T?T->Puff*(Tall?Tall->Thick:1):.8f,1,85+15*Gust);
		if (Lit[N].Key>2500.*2500) continue;
		if (U.Kind=="Campfire"&&FMath::FRand()<.6f) Shed(U.Pos+FVector(0,0,38),12,3,FLinearColor(1,.45f,.08f),3); // now and then a few embers go up with the smoke
		if (const auto& Pour=Bodies[Lit[N].Value].Turns;U.Big&&U.Kind=="Smelter"&&Pour.IsValid()&&Pour->GetVisibleFlag()) Shed(U.Pos+FRotator(0,U.Yaw,0).RotateVector(FVector(110,0,66)),5,12,FLinearColor(1,.62f,.22f),2); // iron spits where it runs into the mould
	}
}

// dev: -gxbig=300 puts that many machines beside the camp, wired, belted and running, for Tools/bench and the frame rate.
void UGenesisSession::BigFactory(int32 N)
{
#if !UE_BUILD_SHIPPING
	const bool bLamps=FParse::Param(FCommandLine::Get(),TEXT("gxlamps")); // and a burning lamp in every aisle, for the price of light at night
	FName Chain[]={"FuelGen","Miner","Smelter","Press","Chest"};
	for (int32 I=0;I<N/5;I++)
	{
		const FVector At=Origin+FVector(900+520*(I%12),-1700+1500*(I/12),0);
		const int32 First=S->Units.Num();
		Chain[0]=I%2?"CoalGen":"FuelGen";
		for (int32 J=0;J<5;J++) AddUnit(Chain[J],Land(At+FVector(J?0:200,J?J*300:0,0)),90);
		S->Units[First].Fuel=1e7f;S->Units[First+1].Ore="IronOre";
		auto Id=[&](int32 J){return S->Units[First+J].Id;};
		AddLink(Id(1),Id(2),I%3==0?"Belt":I%3==1?"Belt2":"Belt3");AddLink(Id(2),Id(3),"Belt");AddLink(Id(3),Id(4),"Belt");
		AddLink(Id(0),Id(1),"Wire");AddLink(Id(1),Id(2),"Wire");AddLink(Id(2),Id(3),"Wire");
		if (bLamps) {AddUnit("Lamp",Land(At+FVector(260,450,0)),90);AddLink(Id(0),Id(5),"Wire");}
	}
	S->Connect();ShowFPS=true;
	UE_LOG(LogTemp,Display,TEXT("GENESIS big factory: %d machines, %d belts and wires"),S->Units.Num(),S->Links.Num());
#endif
}
#undef GX
