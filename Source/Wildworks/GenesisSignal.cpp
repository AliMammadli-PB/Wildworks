// The radio, the cut at 23:16, the night that begins again, the fire, the water and the two knocks (GenesisSignal.h).
//
// The clock: a new game begins at 15:00. At 22:55 an old alarm is heard. At 23:16 three relays click, two quickly and one late, and for thirty seconds no
// generator gives anything (UGenesisSave::bCut). The radio lives those seconds on what it has in it: a line to a running generator has filled it, and the crank
// keeps it. Batteries on its line keep it by themselves. Whoever holds it to the end hears the whole sentence. Whoever loses it sits in the dark and hears one
// long tone, and then it is nine in the evening again: everything built and gathered is still there. The first time he says why; the second time what is missing
// is shown; from the third on 23:15 waits until it is there.
#include "GenesisSignal.h"
#include "GenesisScene.h"
#include "GenesisCoop.h"
#include "GenesisFuel.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Paths.h"
#include "Sound/SoundWave.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWSignal
{
	constexpr double Near=380,Fireside=360; // cm: from the radio to the hand on its crank; from the fire
	const FVector Held(42,-3,-21); // the radio on the palm of his left hand, before the eye: the middle of its foot
	constexpr double Small=.62;
	const FVector HeldBy(47,3.5,-22.5),GripAt(-3.05,16.55,9.15); // the one with a grip: where it hangs before the eye, and the middle of the grip in its own measure
	constexpr double SmallBy=.9;
	constexpr float Tap=.24f,Between=6; // a shorter press is a tap; hours from one talk to the next
}
// What Rauf and he talk about over the radio by day, one after the other. Tools/story_lines.py writes them; After, Until: steps of the story ("S.whole"); Era: the least one;
// Needs: what he must have built, done or seen; Sees: "day", "night", "clearnight", "rain" or "storm"; Late: how far on in the story After is; bShort: said once with what he answers, then,
// when nothing else is left, again and again without it (<Id>.r).
struct FGXChat {const TCHAR* Id;const TCHAR* After;const TCHAR* Until;const TCHAR* Needs;const TCHAR* Sees;int32 Era;int32 Late;bool bShort;};
static const FGXChat GXChats[]={
#include "GenesisChats.inl"
	{nullptr,nullptr,nullptr,nullptr,nullptr,0,0,false}
};

bool FGXSignal::Old() {static const bool bOld=FParse::Param(FCommandLine::Get(),TEXT("gxoldtale"));return bOld;}
// Not in the creative game, not for a guest (it is the story of whose world it is), and in a test only where it is asked for.
bool FGXSignal::Tells() const
{
	static const bool bAsked=FParse::Param(FCommandLine::Get(),TEXT("gxstory"));
	return !Old()&&S&&!S->Ample()&&!Home.bGuest&&!Home.Title&&(!Home.NoSave||bAsked)&&AWWIsland::Of(C)!=nullptr;
}
bool FGXSignal::On() const {return Home.bPlaced&&Tells();}
void FGXSignal::Mark(const TCHAR* Step)
{
	if (Has(Step)) return;
	S->Milestones.Add(FName(Step));
	Home.Jot(FString::Printf(TEXT("story,%s,%.2f"),Step,Hours()));
	UE_LOG(LogTemp,Display,TEXT("GENESIS story %s at %.2f h"),Step,Hours());
}
bool FGXSignal::Once(const TCHAR* Step,const TCHAR* Scene)
{
	const FName Key(Step);
	if (S->Seen.Contains(Key)) return false;
	S->Seen.Add(Key);
	Home.Air(Scene);
	return true;
}
bool FGXSignal::Quiet() const {return Home.Voice<=0&&Home.ToastTime<=0&&Home.EraShow<=0&&!Home.IsModal()&&!Home.Frozen()&&CutFor<0&&Fell<=0;}
void FGXSignal::Beep(const TCHAR* Name,float Loud,float High)
{
	const FString Of=Name,File=FPaths::GetCleanFilename(Of);
	if (auto* Wave=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/%s%s.%s"),Of.Contains(TEXT("/"))?TEXT(""):TEXT("Genesis/"),Name,*File),nullptr,LOAD_NoWarn|LOAD_Quiet)) UGameplayStatics::PlaySound2D(C,Wave,Loud*WWFx,High);
	else UE_LOG(LogTemp,Warning,TEXT("GENESIS story: no sound %s, run Tools/audio_import.py"),Name);
}
UAudioComponent* FGXSignal::Loop(const TCHAR* Name)
{
	auto* Wave=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/Genesis/%s.%s"),Name,Name),nullptr,LOAD_NoWarn|LOAD_Quiet);
	if (!Wave) return nullptr;
	Wave->bLooping=true;
	return UGameplayStatics::SpawnSound2D(C,Wave,.001f,1,0,nullptr,false,false);
}

// ---- the beginning
// He has come down by the shore: three in the afternoon, and the tool bag of the plane lies where the water left it, with the copper and the cable for a first generator.
void FGXSignal::Land()
{
	if (!Tells()||Has(TEXT("S.land"))) return;
	SetClock(LandAt);
	S->CallNight=-1;S->Missed=0;
	const FVector Me=C->GetActorLocation(),Way=C->GetActorForwardVector().GetSafeNormal2D();
	for (double Turn:{24.,-24.,50.,-50.,0.,90.,-90.})
	{
		const FVector P=Home.Land(Me+Way.RotateAngleAxis(Turn,FVector::UpVector)*430);
		if (P.Z<-1000000||FMath::Abs(P.Z-Me.Z)>330||Home.InWater(P)) continue;
		auto& Bag=S->Drops.AddDefaulted_GetRef();
		Bag.Id=S->NextId++;Bag.Kind="Bag";Bag.Pos=P;Bag.Recipe="PlaneBag";
		Bag.Output={{"Copper",4},{"Cable",4},{"Rope",1}};
		Home.AddPickup("Bag",P,1,-Bag.Id,200);
		break;
	}
	Mark(TEXT("S.land"));
}
// The radio is his from the first minute; the first generator, its line and a fire come before the house. The second generator is learned at the board like everything else.
bool FGXSignal::Early(FName Kind) const
{
	if (!On()) return false;
	if (Kind=="Burner") return !Stands(Kind)&&S->Era<2;
	return Kind=="Wire"||Single(Kind)||(Kind=="Campfire"&&Has(TEXT("S.power")));
}

// ---- the radio
const FGXUnit* FGXSignal::Radio() const {return S->Units.FindByPredicate([](const FGXUnit& U){return U.Kind=="Radio";});}
FGXSignal::EWhy FGXSignal::Lacks() const
{
	const auto* R=Radio();
	bool bAny=false;
	for (const auto& U:S->Units) if (const auto* D=S->Def(U.Kind);D&&(D->Power>0||UGenesisSave::Packs(U.Kind)>0)) {bAny=true;break;}
	if (!bAny) return EWhy::Machine;
	if (!R||!S->Grids.IsValidIndex(R->Circuit)) return EWhy::Wire;
	const auto& G=S->Grids[R->Circuit];
	if (G.Makers<=0&&G.Cells<=0) return EWhy::Wire;
	// The whole sentence comes only through the old box on the shore.
	if (const auto* Box=S->Units.FindByPredicate([](const FGXUnit& U){return U.Kind=="OldBox";});Box&&Box->Circuit!=R->Circuit) return EWhy::Box;
	if (R->Live) return EWhy::None;
	if (G.Tripped||R->Tripped||(G.Supply>0&&G.Demand>G.Supply)) return EWhy::Load;
	return EWhy::Fuel;
}
double FGXSignal::WoodLasts() const
{
	const auto* R=Radio();
	if (!R) return 0;
	double Has1=0,Asks=0,Makes=0;
	bool bEver=false;
	for (const auto& U:S->Units) if (U.Circuit==R->Circuit)
	{
		const float KW=S->Def(U.Kind)->Power;
		if (KW<=0) continue;
		if (U.Kind=="Windmill"||U.Kind=="Solar") {bEver=true;continue;}
		Has1+=U.Fuel;Makes+=KW;
		for (const auto& T:U.Input) Has1+=T.Count*(U.Kind=="Burner"?WWFuel::Burner(T.Item):U.Kind=="Bio"?WWFuel::Bio(T.Item):U.Kind=="CoalGen"&&T.Item=="Coal"?750.f:U.Kind=="FuelGen"&&T.Item=="Fuel"?1450.f:U.Kind=="Fusion"&&T.Item=="Water"?1200.f:0.f); // as Charge has it, GenesisWorld.cpp
	}
	Asks=FMath::Clamp(double(R->Demand),1.,FMath::Max(1.,Makes));
	return bEver?Hours()+1000:Hours()+Has1/Asks/180;
}
bool FGXSignal::MayHold() const {return On()&&!Home.IsModal()&&!Home.Frozen()&&!C->bBuild&&!C->bSwim&&!Home.bNote&&!Home.bMap&&Home.Action<=0;} // while he builds, the key turns what he builds
bool FGXSignal::MayCrank() const
{
	const auto* R=Radio();
	return MayHold()&&(bOpen||!R||FVector::DistSquared(R->Pos,C->GetActorLocation())<FMath::Square(WWSignal::Near));
}
const FGXChat* FGXSignal::NextChat() const
{
	const double Of=Hours()-24.*Night();
	if (!Has(TEXT("S.crank"))||CutFor>=0||Fell>0||Hours()-S->ChatAt<WWSignal::Between||(Of>22.5&&Of<23.5)) return nullptr; // not when 23:16 is near
	auto May=[&](const FGXChat& One)
	{
		if (!One.Id||S->Era<One.Era||(*One.After&&!Has(One.After))||(*One.Until&&Has(One.Until))) return false;
		if (*One.Needs) if (const FName What(One.Needs);!S->Milestones.Contains(What)&&!S->Seen.Contains(What)&&!Stands(What)&&C->Inventory->CountOf(What)<=0) return false;
		const FString Sees1=One.Sees;
		return Sees1.IsEmpty()||(Sees1==TEXT("day")?!Home.Night():Sees1==TEXT("night")?Home.Night():Sees1==TEXT("clearnight")?Home.Night()&&Home.Wet<.03f:Home.Wet>(Sees1==TEXT("storm")?.6f:.25f));
	};
	// What belongs to where the story is now goes before what was left over; between two of them, now and then, one of the short ones, and all of those before the tape is known (rg.29).
	const FGXChat* Best=nullptr;const FGXChat* Short=nullptr;const FGXChat* Again=nullptr;
	int32 Told=0,Shorts=0;
	for (const FGXChat& One:GXChats)
	{
		if (!One.Id) continue;
		const bool bSaid=S->Seen.Contains(FName(One.Id));
		if (bSaid) {Told++;if (!One.bShort&&FCString::Strcmp(One.Id,TEXT("rg.38"))==0) return nullptr;} // after his last word there is no other
		if (!May(One)) continue;
		if (One.bShort) {Shorts++;if (!bSaid&&!Short) Short=&One;}
		else if (!bSaid&&(!Best||One.Late>Best->Late)) Best=&One;
	}
	if (Best) return Short&&Best->Late<17&&(Told%4==3||FCString::Strcmp(Best->Id,TEXT("rg.29"))==0)?Short:Best;
	if (Short||!Shorts) return Short;
	int32 Nth=int32(Hours()/WWSignal::Between)%Shorts;
	for (const FGXChat& One:GXChats) if (One.Id&&One.bShort&&May(One)&&Nth--==0) Again=&One;
	return Again;
}
// He takes it out: a moment of hiss, and Rauf speaks, if he has something to say. While it is in the pocket it crackles now and then, so that he knows.
void FGXSignal::ChatTick(float Dt)
{
	const FGXChat* Next1=NextChat();
	if (!Next1||!Quiet()) {OpenFor=bOpen?OpenFor:0;return;}
	OpenFor=bOpen?OpenFor+Dt:0;
	if (OpenFor>1.5f)
	{
		const bool bAgain1=S->Seen.Contains(FName(Next1->Id));
		S->Seen.AddUnique(FName(Next1->Id));S->ChatAt=float(Hours());OpenFor=0;Calls=0;
		UE_LOG(LogTemp,Display,TEXT("GENESIS radio talk %s%s"),Next1->Id,bAgain1?TEXT(" again"):TEXT(""));
		Home.Air(bAgain1?FString(Next1->Id)+TEXT(".r"):FString(Next1->Id));
		return;
	}
	if (bOpen||bWaits||Home.Action>0) return;
	Calls-=Dt;
	if (Calls>0) return;
	Calls=150;
	Beep(TEXT("Signal_relay"),.35f,1.2f);
	Heard=FString::Printf(TEXT("%s   %s"),*WWKeySays("Radio"),*GX("Radio xışıldayır","The radio crackles","Telsiz hışırdıyor"));HeardFor=6;
}
bool FGXSignal::Grip(int32 Side,FTransform& Out) const
{
	if (!Body.IsValid()||Up<=0) return false;
	const FTransform Its=Body->GetRelativeTransform();
	if (Side&&bGrip) // a fist round the grip, the thumb up
	{
		Out=FTransform(FRotationMatrix::MakeFromXZ(FVector(.93,.25,.25),Its.TransformVectorNoScale(FVector::UpVector)).ToQuat(),Its.TransformPosition(WWSignal::GripAt));
		return true;
	}
	if (Side) // it stands on his palm, the fingers forward under it, the thumb outside
	{
		Out=FTransform(FRotationMatrix::MakeFromXZ(FVector(1,.22,.10),FVector(-.10,-1,.12)).ToQuat(),Its.GetLocation()+FVector(-1.2,-.6,-.4));
		return true;
	}
	// The other one round the knob of the crank, palm down, wherever that is in its turn.
	const FVector Knob=Its.TransformPosition(Home.CrankPin()+FRotator(Spin,0,0).RotateVector(FVector(0,-3.6,-5.8)));
	Out=FTransform(FRotationMatrix::MakeFromXZ(FVector(.9,-.42,.05),Its.TransformVectorNoScale(FVector(.12,1,.10))).ToQuat(),Knob);
	return true;
}
double FGXSignal::Sees() const
{
	const auto* Isle=AWWIsland::Of(C);
	const int32 N=Isle?Isle->PlaceKind.IndexOfByKey(FName("LampRock")):INDEX_NONE;
	const FVector From=Has(TEXT("S.antenna"))&&!Has(TEXT("S.vest"))&&Spots.Contains("Vest")?Spot(TEXT("Vest")):N<0?C->GetActorLocation()+C->GetActorForwardVector()*1000:Isle->PlaceAt[N];
	return (From-C->GetActorLocation()).GetSafeNormal2D()|C->GetControlRotation().Vector().GetSafeNormal2D();
}
// How bright a slot shines that came with a light of its own.
static void SlotLight(UStaticMeshComponent* M,int32 Slot,float To)
{
	auto* Bulb=M->CreateDynamicMaterialInstance(Slot);
	if (!Bulb) return;
	TArray<FMaterialParameterInfo> Names;TArray<FGuid> Ids;
	Bulb->GetAllScalarParameterInfo(Names,Ids);
	for (const auto& N:Names) if (N.Name.ToString().Contains(TEXT("EmissiveStrength"))) Bulb->SetScalarParameterValueByInfo(N,To);
}
// At 23:16 every clock stops, and goes on at 23:26: nobody has ever seen 23:17 on one.
bool FGXSignal::Stuck() const
{
	const double Of=FMath::Fmod(Hours(),24.);
	return S->bCut||(Of>=CallAt&&Of<CallAt+CutLong/180&&Tells()&&!Has(TEXT("S.tower")));
}
float UGenesisSession::ClockHour() const {return Signal.IsValid()&&Signal->Stuck()?float(FGXSignal::CallAt)+.002f:Hour();}
// The hour, on the four digits over its scale.
void FGXSignal::ClockFace()
{
	const int32 Now=Stuck()?23*60+16:FMath::FloorToInt32(FMath::Fmod(Hours(),24.)*60);
	const int32 Wants[]={Now/600,Now/60%10,Now%60/10,Now%10};
	static const double At[]={3.18,1.42,-1.42,-3.18}; // its face looks to +X, so the first stands at +Y
	for (int32 I=0;I<4;I++)
	{
		if (Digit[I].IsValid()&&Digit[I]->GetAttachParent()==Body.Get()&&DigitNow[I]==Wants[I]) continue;
		auto* Its=Home.Model(FName(*FString::Printf(TEXT("RadioDigit%d"),Wants[I])));
		if (!Its) return;
		if (!Digit[I].IsValid()||Digit[I]->GetAttachParent()!=Body.Get())
		{
			auto* M=NewObject<UStaticMeshComponent>(Body->GetOwner());
			M->SetMobility(EComponentMobility::Movable);M->SetupAttachment(Body.Get());
			M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCastShadow(false);
			M->SetRelativeLocation(FVector(4.72,At[I],20.33));
			M->RegisterComponent();
			Digit[I]=M;
		}
		Digit[I]->EmptyOverrideMaterials();
		Digit[I]->SetStaticMesh(Its);DigitNow[I]=Wants[I];
		SlotLight(Digit[I].Get(),0,4);
	}
}
// Its lamp beats evenly while there is current in it.
void FGXSignal::Glow(UStaticMeshComponent* M,bool bLit,float Of)
{
	const int32 I=M?M->GetMaterialIndex("GX_FieldRadio_Lamp"):INDEX_NONE;
	if (I>=0) SlotLight(M,I,bLit?Of*(1.5f+9*FMath::Square(.5f+.5f*FMath::Sin(C->GetWorld()->GetTimeSeconds()*(Of<1?2.6f:5.2f)))):0.f);
}
void FGXSignal::LieBy(bool bThere,float Of)
{
	if (!bThere)
	{
		if (auto* A=Fell1.Get()) A->Destroy();
		Fell1.Reset();
		return;
	}
	if (!Fell1.IsValid())
	{
		auto* Its=Home.Model("HandRadio");
		if (!Its) return;
		const FRotator Faces(0,C->GetActorRotation().Yaw,0);
		const FVector Feet=C->GetActorLocation()-FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		FVector P=Home.Land(Feet+Faces.RotateVector(RadioBy()));
		if (FMath::Abs(P.Z-Feet.Z)>30) P.Z=Feet.Z; // over a stone or a root
		Home.RadioLies=P.Z-Feet.Z;
		// It leans back a little and looks past his face, as something that was dropped does.
		auto* A=C->GetWorld()->SpawnActor<AStaticMeshActor>(P-FVector(0,0,1.5),FRotator(9,Faces.Yaw+70+180-17,6));
		if (!A) return;
		A->SetMobility(EComponentMobility::Movable);
		A->GetStaticMeshComponent()->SetStaticMesh(Its);
		A->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		A->GetStaticMeshComponent()->SetLightingChannels(true,true,false);
		Fell1=A;
		// He has pressed down what grew between his face and it: blades stood over a third of the radio. They are his own (C) and stay down when the radio is taken up, or they would shoot up before his eyes.
		FBox Pressed(ForceInit);
		for (const FVector& One:{FVector(4,9,16),RadioBy()}) Pressed+=Feet+Faces.RotateVector(One);
		Home.Weed(C,Pressed.ExpandBy(FVector(55,55,60)));
	}
	Glow(Fell1->GetStaticMeshComponent(),true,Of);
}
// In the hand while the key is held, or on the crank of the one that stands there.
void FGXSignal::Hand(float Dt)
{
	const auto* R=bOpen||Up>0?nullptr:Radio(); // the one that stands there, unless he has it in his hand
	const bool bHand=bOpen||(bKey&&!R); // it comes up with the key already, whether that will be a tap or a pull
	Up=FMath::FInterpConstantTo(Up,bHand?1.f:0.f,Dt,3.6f);
	// Held up against the sky it was a black block: a little more of the hands' own light, about a quarter of the sun by day.
	if (Home.HandLight&&Up>0) Home.HandLight->SetIntensity(Home.HandLit*(1+3*FMath::SmoothStep(0.f,1.f,Up)));
	Crank1=FMath::FInterpConstantTo(Crank1,bCranks&&bHand?1.f:0.f,Dt,4.5f);
	if (bCranks&&(!bHand||Crank1>=1)) Spin=FMath::Fmod(Spin+Dt*430,360.f);
	AActor* On1=nullptr;
	if (R) if (const int32* I=S->Index.Find(R->Id);I&&Home.Bodies.IsValidIndex(*I)) On1=Home.Bodies[*I].Body.Get();
	USceneComponent* Wants=R?(On1?On1->GetRootComponent():nullptr):Up>0?static_cast<USceneComponent*>(C->Camera):nullptr;
	auto* Case=Home.Model("HandRadio");
	bGrip=Case!=nullptr;
	if (!Case) Case=Home.Model("Radio");
	auto* Turns=Home.Model("RadioCrank");
	auto Drop=[](TWeakObjectPtr<UStaticMeshComponent>& M){if (M.IsValid()) M->DestroyComponent();M.Reset();};
	if (Lever.IsValid()&&Lever->GetAttachParent()!=Wants&&(!Body.IsValid()||Lever->GetAttachParent()!=Body.Get())) Drop(Lever);
	if (Body.IsValid()&&(R||Up<=0)) {Drop(Lever);Drop(Body);}
	if (!Wants) return;
	auto Make=[&](UStaticMesh* Mesh,USceneComponent* To,bool bView)
	{
		auto* M=NewObject<UStaticMeshComponent>(To->GetOwner());
		M->SetMobility(EComponentMobility::Movable);
		M->SetupAttachment(To);M->SetStaticMesh(Mesh);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (bView) {M->SetCastShadow(false);M->SetLightingChannels(true,true,false);} // the hands' own light falls on it too
		M->RegisterComponent();
		return M;
	};
	if (!R&&!Body.IsValid()&&Case) Body=Make(Case,C->Camera,true);
	USceneComponent* Holds=R?Wants:Body.Get();
	if (!Lever.IsValid()&&Turns&&Holds) Lever=Make(Turns,Holds,!R);
	if (Body.IsValid())
	{
		const float T=FMath::SmoothStep(0.f,1.f,Up);
		const float Shakes=Crank1*FMath::Sin(FMath::DegreesToRadians(Spin)),Still=float(C->GetWorld()->GetTimeSeconds());
		Body->SetRelativeLocationAndRotation((bGrip?WWSignal::HeldBy:WWSignal::Held)+FVector(0,-C->Sway.X*.35f,C->Sway.Y*.3f-30*(1-T)+.25f*Shakes+.35f*FMath::Sin(Still*1.7f)),FRotator(6-14*(1-T),170+.8f*FMath::Sin(Still*.9f),2*Shakes+.7f*FMath::Sin(Still*1.3f)));
		Body->SetRelativeScale3D(FVector(bGrip?WWSignal::SmallBy:WWSignal::Small));
		if (bGrip) ClockFace();
	}
	if (Lever.IsValid()) Lever->SetRelativeLocationAndRotation(Home.CrankPin(),FRotator(Spin,0,0));
	if (!R) Glow(Body.Get(),bCranks||bOpen);
	else if (On1&&FVector::DistSquared(R->Pos,C->GetActorLocation())<FMath::Square(2000.)) Glow(Cast<UStaticMeshComponent>(On1->GetRootComponent()),On()&&(CutFor>=0?Left>0:R->Live||bCranks));
}
// The reels of the tape reader: both and the tape on the one he has set down, the empty one alone on the one in the filter house. They turn while it reads.
void FGXSignal::Reels(float Dt)
{
	const auto* U=S->Units.FindByPredicate([](const FGXUnit& One){return One.Kind=="Reader";});
	AActor* His=nullptr;
	if (U) if (const int32* I=S->Index.Find(U->Id);I&&Home.Bodies.IsValidIndex(*I)) His=Home.Bodies[*I].Body.Get();
	AActor* There=Props.FindRef("Reader").Get();
	if (U&&U->Live&&(CutFor>=0||Home.Voice>0)) Wound=FMath::Fmod(Wound+Dt*70,360.f);
	static const TCHAR* Of[]={TEXT("ReaderReelL"),TEXT("ReaderReelR"),TEXT("ReaderTape"),TEXT("ReaderReelR")};
	for (int32 I=0;I<4;I++)
	{
		USceneComponent* Wants=I<3?(His?His->GetRootComponent():nullptr):There?There->GetRootComponent():nullptr;
		if (Reel[I].IsValid()&&Reel[I]->GetAttachParent()!=Wants) {Reel[I]->DestroyComponent();Reel[I].Reset();}
		if (!Wants) continue;
		if (!Reel[I].IsValid())
		{
			auto* Its=Home.Model(Of[I]);
			if (!Its) return; // the stand-in has none
			auto* M=NewObject<UStaticMeshComponent>(Wants->GetOwner());
			M->SetMobility(EComponentMobility::Movable);M->SetupAttachment(Wants);M->SetStaticMesh(Its);
			M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->RegisterComponent();
			Reel[I]=M;
		}
		if (I!=2) Reel[I]->SetRelativeLocationAndRotation(FVector(11.2,I?-9.2:9.2,22.5),FRotator(0,0,I<3?Wound:0));
		else Reel[I]->SetRelativeLocation(FVector::ZeroVector);
		if (I==3) Reel[I]->SetVisibility(!Has(TEXT("S.reader")));
	}
}
void FGXSignal::CrankTick(float Dt)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	const bool bWas=bCranks;
	const bool bWasKey=bKey;
	const bool bDown=PC&&PC->IsInputKeyDown(WWKey("Radio"));
	bTurned=bDown&&(bTurned||C->bBuild); // set down with the key still held: it does not take the radio out or pull its crank as well
	bKey=bDown&&!bTurned&&MayHold();
	KeyFor=bKey?KeyFor+Dt:bWasKey?KeyFor:0;
	const bool bTapped=bWasKey&&!bKey&&KeyFor<WWSignal::Tap&&MayHold();
	if (bTapped) {bOpen=!bOpen;C->Sound(C->PickSounds,.3f);if (bOpen) Beep(TEXT("Signal_relay"),.3f,1.3f);}
	if (bOpen&&(C->bBuild||C->bSwim||Home.Dead>0)) bOpen=false;
	bCranks=bKey&&KeyFor>=WWSignal::Tap&&MayCrank();
	Cranked=bCranks?Cranked+Dt:0;
	if (bCranks&&!bWas) C->Sound(C->PickSounds,.25f);
	Hand(Dt);
	Reels(Dt);
	const auto* R=Radio();
	const bool bLive=R&&R->Live;
	if (CutFor<0)
	{
		// Between the nights it fills from its line, and the crank gives it what a hand can.
		Left=bLive?FMath::Min(Reserve,Left+Dt):bCranks?FMath::Min(Reserve*.5f,Left+Dt*1.2f):FMath::Max(0.f,Left-Dt*2);
	}
	// What is heard of it: a hiss, clearer towards the lighthouse, and under it the ratchet of the crank.
	const double Off=R?FVector::Dist(R->Pos,C->GetActorLocation()):0;
	const float Loud=!On()||Fell>0?0.f:(bCranks||bOpen||CutFor>=0||(bLive&&Off<900))?(bCranks?.3f:bOpen?.13f:.16f)*(R&&!bCranks&&!bOpen?FMath::Clamp(1-float(Off)/900,0.f,1.f):1.f):0.f;
	const float Clear=FMath::Clamp(float(Sees()),0.f,1.f);
	if (Loud>0&&!Hiss.IsValid()) Hiss=Loop(TEXT("Signal_hiss"));
	if (Hiss.IsValid()) {Hiss->SetVolumeMultiplier(FMath::Max(.001f,Loud*(1-.45f*Clear*(R?0:1))*(Home.Voice>0?.5f:1.f)*WWFx));Hiss->SetPitchMultiplier(1+.12f*Clear);if (Loud<=0) {Hiss->Stop();Hiss.Reset();}}
	if (bCranks&&!Ratchet.IsValid()) Ratchet=Loop(TEXT("Signal_crank"));
	if (Ratchet.IsValid()) {Ratchet->SetVolumeMultiplier(.4f*WWFx);if (!bCranks) {Ratchet->Stop();Ratchet.Reset();}}
}

// ---- 23:16
float FGXSignal::Clock() const {return Fell>0||bWaits||Dreaming()?0.f:Shade&&CutFor<0&&Hours()<HourAt(WarnAt)?2.f:1.f;}
float FGXSignal::Wakes(float Morning) const
{
	// To be up when something is waited for; otherwise he sleeps through it.
	if (!On()||Has(TEXT("S.tower"))||!Has(TEXT("S.crank"))||Due().IsNone()||S->CallNight>=Night()||Hours()>HourAt(CallAt)-.05) return Morning;
	return 23.2f;
}
void FGXSignal::Slept()
{
	const float Now=Home.Hour();
	if (On()&&Has(TEXT("S.whole"))&&!Has(TEXT("S.dream"))&&Now>5&&Now<12) bDream=true;
}
int32 FGXSignal::ShelfNow()
{
	if (!On()||!Has(TEXT("S.crank"))) return -1;
	int32 For=0,On1=-1;
	if (!Has(TEXT("S.power")))
	{
		const EWhy Now=Lacks();
		if (Now==EWhy::Machine) {For=1;On1=3;}
		else if (!Stands("Radio")) {For=2;On1=4;}
		else if (Now==EWhy::Wire||Now==EWhy::Box) {For=3;On1=4;}
	}
	else if (!Has(TEXT("S.whole"))) {if (!Stands("Campfire")) {For=4;On1=0;}}
	else if (Has(TEXT("S.beds"))&&!Has(TEXT("S.antenna"))) {if (!Stands("Antenna")) {For=5;On1=4;}}
	else if (Has(TEXT("S.reader"))&&!Has(TEXT("S.tape"))&&!Stands("Reader")) {For=6;On1=4;}
	if (For==Shelved) return -1;
	Shelved=For;
	return On1;
}
void FGXSignal::Begin()
{
	Why=Lacks();bFed=Why==EWhy::None;
	Tonight=Due();
	SetClock(HourAt(CallAt)); // one that was broken off (a saved game opened again, a fall) has its whole half minute, and ends at 23:26 like every other
	CutFor=0;Clicks=0;SelfRan=ReadRan=0;Think=0;
	if (!bFed) Left=Reserve*.5f;
	S->bCut=true;
	Home.Hush();
	UE_LOG(LogTemp,Display,TEXT("GENESIS story 23:16, night %d, lacks %d"),Night(),int32(Why));
}
void FGXSignal::Lose(EWhy Of)
{
	S->bCut=false;CutFor=-1;Fell=DarkLong;bFell=false;Why=Of;Home.bAgain=true;
	S->Missed++;
	Home.Hush();
	Beep(TEXT("Signal_beep"),.7f);
	Home.Jot(FString::Printf(TEXT("lost2316,%d,%d"),int32(Of),S->Missed));
}
void FGXSignal::Keep()
{
	S->bCut=false;CutFor=-1;
	S->CallNight=Night();S->Missed=0;S->Kept2316++;
	if (SelfRan>CutLong*.8f) Mark(TEXT("S.auto"));
	Beep(TEXT("Signal_relay"),.8f,.9f);
	Heard1(Tonight);
	Home.SavePoint();Home.Checkpoint();Home.Save();
}
void FGXSignal::CallTick(float Dt)
{
	const double Now=Hours();
	const int32 N=Night();
	const auto* R=Radio();
	bWaits=false;
	if (Fell>0)
	{
		Fell=FMath::Max(0.f,Fell-Dt);
		Home.bAgain=Fell>0;
		if (!bFell&&Fell<DarkLong-1.2f)
		{
			// The same evening, from its preparation on. Nothing that was built or gathered is touched.
			bFell=true;SetClock(HourAt(AgainAt));Left=0;WarnNight=N-1;bWarned=false;
			for (int32 I=0;I<5;I++) S->Simulate(.1f); // the lines are whole again: without it the radio stood as dead until the dark was over, and the page asked for wood
			UWWUserSettings::Get()->Rise(); // nobody sees the world now
			if (Why==EWhy::Machine) Home.Air(TEXT("s14.machine"));
			else if (Why==EWhy::Fuel) Home.Air(TEXT("s14.fuel"));
			else if (Why==EWhy::Wire) Home.Air(TEXT("s14.wire"));
			else if (Why==EWhy::Load) Home.Air(TEXT("s14.load"));
			else
			{
				Home.Feedback(Why==EWhy::Box?GX("Köhnə qutu ayrılıb. 23:16-dakı söz yalnız qutudan gəlir","The old box is disconnected. The 23:16 words come only through the box","Eski kutu ayrılmış. 23:16'daki söz yalnızca kutudan gelir")
					:Why==EWhy::Air?GX("Hava çatmadı. Radio və filtr 23:16-da batareyadan işləməlidir","The air gave out. At 23:16 the radio and the filters must run on batteries","Hava yetmedi. Radyo ve filtre 23:16'da bataryadan çalışmalı")
					:GX("Radionun yanında ol, dəstəyi 30 saniyə fırlat","Be at the radio and turn its crank for 30 seconds","Radyonun yanında ol, kolu 30 saniye çevir"));
				Home.ToastTime=9;
			}
			Home.Checkpoint();Home.Save();
		}
		return;
	}
	if (!Has(TEXT("S.crank"))||Has(TEXT("S.tower"))) return;
	if (CutFor<0)
	{
		if (S->CallNight>=N) return;
		if (Now>=HourAt(WarnAt)&&Now<HourAt(CallAt)&&WarnNight!=N) {WarnNight=N;bWarned=true;Beep(TEXT("Signal_alarm"),.6f);if (!Due().IsNone()) {Once(TEXT("S.warned"),TEXT("s13.warn"));Home.Feedback(!Has(TEXT("S.auto"))?GX("22:55. 23:16-da şəbəkə 30 saniyəlik kəsilir, radio öz ehtiyatı ilə qalır. Onun yanında ol","22:55. At 23:16 the grid is cut for 30 seconds, and the radio is left with its own reserve. Be there","22:55. 23:16'da şebeke 30 saniye kesilir, radyo kendi yedeğiyle kalır. Yanında ol")
			:GX("22:55. 23:16-da yalnız batareyadakı güc qalır","22:55. At 23:16 only what is in the batteries is left","22:55. 23:16'da yalnızca bataryadaki güç kalır"));Home.ToastTime=9;}}
		if (Now>HourAt(CallAt)+CutLong/180+.002) {S->CallNight=N;return;} // the hour went by while the clock was turned on
		if (S->Missed>=2&&!Has(TEXT("S.whole"))&&Now>=HourAt(WaitAt)&&Lacks()!=EWhy::None) {SetClock(HourAt(WaitAt)+.0005);bWaits=true;return;}
		// By the last fire the night does not end: 23:16 comes, and it is evening again, until he gets up.
		if (Now>=HourAt(CallAt)&&Shade&&Has(TEXT("S.reserve"))&&!Has(TEXT("S.lastfire")))
		{
			SetClock(HourAt(AgainAt));WarnNight=N-1;Home.DarkFor=.5f;Beep(TEXT("Signal_beep"),.3f);
			if (++Rounds==1) Home.Air(TEXT("s20.call"));
			Home.Feedback(GX("Ocaqdan qalx","Get up from the fire","Ateşin yanından kalk"));Home.ToastTime=8;
			return;
		}
		// At the gate under the lighthouse 23:15 waits for him.
		if (Now<HourAt(WaitAt)) Waited=0;
		// On the way there too, for half an hour: from his fire it took longer than the night lasts, and whoever had not known the way lost a day (T181).
		if (Has(TEXT("S.lastfire"))&&Now>=HourAt(WaitAt)&&Spots.Contains("Gate")&&(Waited<1800||FVector::DistSquared2D(Spot(TEXT("Gate")),C->GetActorLocation())<9000.*9000)) {Waited+=Dt;SetClock(HourAt(WaitAt)+.0005);bWaits=true;return;}
		if (Now>=HourAt(CallAt)) Begin();
		return;
	}
	const float Was=CutFor;
	CutFor+=Dt;
	for (const float T:{.05f,.42f,1.75f}) if (Was<T&&CutFor>=T) {Beep(TEXT("Signal_relay"),1.f,T>1?.86f:1.f);C->Jolt(.5f);Clicks++;}
	if (R&&R->Live) {SelfRan+=Dt;Left=Reserve;}
	else if (bCranks) Left=FMath::Min(Reserve,Left+Dt*(bFed?1.5f:-.35f)); // a hand alone cannot hold it
	else Left-=Dt;
	if (Tonight=="s17.tape"||Tonight=="s19.rec") if (S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="Reader"&&U.Live;})) ReadRan+=Dt;
	const float Says=Tonight=="s17.tape"?2.5f:5.f; // the tape is long
	if (!Tonight.IsNone()&&Was<Says&&CutFor>=Says&&(Left>0||Tonight=="s18.fire")) Home.Air(Tonight.ToString());
	if (Left<=0&&Tonight!="s18.fire")
	{
		// Before the first whole sentence the night begins again, and when the air gives out. Any other lost night is only a silent one.
		if (!Has(TEXT("S.whole"))) {Lose(bFed?EWhy::Hand:Why);return;}
		if (Tonight=="s18.air") {Lose(EWhy::Air);return;}
		Left=0;
		if (Was<10&&CutFor>=10&&!Tonight.IsNone())
		{
			Home.Hush();
			Home.Feedback(GX("Radio söndü, söz eşidilmədi. Sabah gecə batareya ilə, ya da dəstəyi fırladaraq yenidən","The radio went out and the words were lost. Tomorrow night again, on a battery or with the crank","Radyo söndü, söz duyulmadı. Yarın gece batarya ile ya da kolu çevirerek yeniden"));Home.ToastTime=9;
		}
		if (CutFor>=CutLong) {S->bCut=false;CutFor=-1;S->CallNight=N;}
		return;
	}
	if (CutFor>=CutLong) Keep();
}

// ---- the fire and the water
UStaticMesh* FGXSignal::Stump() {return LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/Found/GX_SeatStump/StaticMeshes/GX_SeatStump.GX_SeatStump"),nullptr,LOAD_NoWarn|LOAD_Quiet);}
AActor* FGXSignal::SitDown(const FVector& Over,const FVector& Faces)
{
	if (auto* He=C->GetWorld()->SpawnActor<AGXGuest>()) // as he was moved for the last fire: he breathes, looks up and speaks
	{
		He->SetActorLocationAndRotation(Over,FRotator(0,(Faces-Over).Rotation().Yaw,0));
		if (He->Sit(TEXT("guest"))) return He;
		He->Destroy();
	}
	auto* Look=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Genesis/People/GX_RaufSits.GX_RaufSits"),nullptr,LOAD_NoWarn|LOAD_Quiet);
	auto* Clip=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Genesis/People/GX_RaufSitsClip.GX_RaufSitsClip"),nullptr,LOAD_NoWarn|LOAD_Quiet);
	if (!Look) return nullptr;
	auto* A=C->GetWorld()->SpawnActor<AActor>();
	auto* M=NewObject<USkeletalMeshComponent>(A);
	A->SetRootComponent(M);
	M->SetSkeletalMesh(Look);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetGenerateOverlapEvents(false);
	M->RegisterComponent();
	A->SetActorLocationAndRotation(Over,FRotator(0,(Faces-Over).Rotation().Yaw-90,0));
	if (Clip) M->PlayAnimation(Clip,true);
	return A;
}
// The first night, when he sits still by a fire that burns: over the flames there is somebody. The hours go twice as fast as long as he stays.
void FGXSignal::FireTick(float Dt)
{
	const FVector Me=C->GetActorLocation();
	const double Of=Hours()-24.*Night();
	const bool bHour=Of>=19.5&&Of<WarnAt&&S->CallNight<Night();
	const FGXUnit* Fire=nullptr;
	const bool bLast=Has(TEXT("S.reserve"))&&!Has(TEXT("S.lastfire")),bFirst=!Has(TEXT("S.whole"))&&Of<19.9;
	// When the words have been heard and there is no bed, he falls asleep where he sits. The first time he dreams.
	// On the last shore he sits by the fire every night, until the boat has gone.
	const auto* Last1=Has(TEXT("S.stayed"))&&!Has(TEXT("S.end"))?ShoreFire():nullptr;
	const bool bShore=Last1&&FVector::DistSquared2D(Last1->Pos,Me)<600.*600;
	const bool bRests=!bShore&&Has(TEXT("S.whole"))&&S->CallNight>=Night()&&Of>=CallAt&&Of<29.4&&!bLast&&(!Has(TEXT("S.dream"))||!Stands("Bed"));
	if (((bHour&&!Has(TEXT("S.auto")))||bRests||(bLast&&Of>=19.5&&Of<CallAt+.1)||bFirst||(bShore&&Of>=19&&Of<30))&&Has(TEXT("S.power"))&&CutFor<0&&Fell<=0&&!Home.Frozen())
		for (const auto& U:S->Units) if (U.Kind=="Campfire"&&U.Live&&FVector::DistSquared2D(U.Pos,Me)<FMath::Square(WWSignal::Fireside+(Shade?140:0))) {Fire=&U;break;}
	const bool bStill=Fire&&C->GetVelocity().Size2D()<30&&!Home.IsModal();
	Sat=bStill?Sat+Dt:0;
	if (Shade&&(!Fire||C->GetVelocity().Size2D()>120))
	{
		Shade=0;if (Rauf.IsValid()) Rauf->Destroy();Rauf.Reset();
		if (bLast&&S->Seen.Contains("S.shade20")) {Mark(TEXT("S.lastfire"));Home.Checkpoint();Home.Save();}
		return;
	}
	if (Shade||Sat<4||!Fire) return;
	if (bRests)
	{
		if (FGXCoop::Get().Two()||Home.Voice>0) return;
		Sat=0;
		if (Dream(false)) return;
		Home.PassTo(6.5f);Home.DarkFor=.5f;Slept();Home.Checkpoint();Home.Save();
		return;
	}
	if (bFirst)
	{
		// He waits for the evening here: it comes at once, so that the first 23:16 is not half an hour away.
		if (FGXCoop::Get().Two()) return;
		const int32 Warm=Fire->Id;
		Sat=0;Home.PassTo(20.f);Home.DarkFor=.5f;
		// He has fed it while he waited: it burns past the call, so that the one across the fire stays until then and the morning can be waited for here too.
		if (auto* Burns=S->Units.FindByPredicate([Warm](const FGXUnit& U){return U.Id==Warm;})) {Burns->Fuel=FMath::Max(Burns->Fuel,UGenesisSave::LightFirst);Burns->Live=true;}
		Home.Checkpoint();Home.Save();
		return;
	}
	Shade=Fire->Id;
	const auto* Seat=bShore?Props.FindRef("ShoreStump").Get():nullptr;
	const FVector Over=Seat?Seat->GetActorLocation():Home.Land(Fire->Pos+(Fire->Pos-Me).GetSafeNormal2D()*145); // his eyes are on the fire from there
	if (auto* A=Over.Z>-1000000?SitDown(Over,Fire->Pos):nullptr)
	{
		Rauf=A;
		// What he sits on stays there when he is gone.
		if (auto* Wood=Seat?nullptr:Stump())
		{
			if (auto* Old=Props.FindRef("Stump").Get()) Old->Destroy();
			auto* Under1=Home.Spawn("Cube",Over,float(A->GetActorRotation().Yaw),true);
			Under1->GetStaticMeshComponent()->SetStaticMesh(Wood);Under1->Tags.Add("GenesisThing");
			Props.Add("Stump",Under1);
		}
	}
	if (bLast) Once(TEXT("S.shade20"),TEXT("s20.fire"));
	else Once(TEXT("S.shade"),TEXT("s12.fire"));
}
// Ten seconds with his head under water: what he hears down there comes to its end.
void FGXSignal::WaterTick(float Dt)
{
	Flash=FMath::Max(0.f,Flash-Dt*1.4f);
	const float Was=Under;
	Under=C->bUnder?Under+Dt:0;
	if (!Has(TEXT("S.crank"))||Was>=10||Under<10) return;
	const TCHAR* const Stage=Has(TEXT("S.tape"))?TEXT("S.water3"):Has(TEXT("S.auto"))?TEXT("S.water2"):TEXT("S.water1");
	const TCHAR* const Says1=Has(TEXT("S.tape"))?TEXT("water.3"):Has(TEXT("S.auto"))?TEXT("water.2"):TEXT("water.1");
	if (S->Seen.Contains(FName(Stage))) return;
	Flash=1;Beep(TEXT("Signal_beep"),.12f,.5f);
	Once(Stage,Says1);
}

// ---- the two knocks
// He taps twice and listens. On the island a third one always comes, late, and always from something that stands there and could have made it.
void FGXSignal::Knock()
{
	if (Home.Frozen()||Home.IsModal()||C->bMenu||C->bSwim||Knocks>=0||Third>=0||Fell>0) return;
	Knocks=0;Hits=0;
}
void FGXSignal::KnockTick(float Dt)
{
	HeardFor=FMath::Max(0.f,HeardFor-Dt);
	const FVector Me=C->GetActorLocation();
	if (Knocks>=0)
	{
		const float Was=Knocks;
		Knocks+=Dt;
		for (const float T:{.02f,.34f}) if (Was<T&&Knocks>=T)
		{
			Hits++;Beep(TEXT("Signal_knock"),.8f,T>.1f?1.03f:1.f);
			if (Hits==2) {Heard=GX("(iki zərbə)","(two knocks)","(iki vuruş)");HeardFor=2.2f;}
		}
		// It is heard the first time, and near the end, clear as glass; otherwise only now and then.
		if (Knocks>.8f) {Knocks=-1;Third=On()&&(!S->Seen.Contains("S.knocked")||Has(TEXT("S.genesis"))||FMath::FRand()<.4f)?FMath::FRandRange(5.f,9.f):-1;}
	}
	if (Third<0) return;
	if ((Third-=Dt)>0) return;
	Third=-1;
	if (Has(TEXT("S.genesis"))) {Beep(TEXT("Signal_glass"),.5f);Heard=GX("(şüşə, aydın)","(glass, quite clear)","(cam, çok net)");HeardFor=3.4f;return;} // and he says nothing to it
	// Whatever is nearest of what can make one knock.
	struct FSource {const TCHAR* Sound;int32 Count;FVector At;double Off;FString Said;float High;};
	TArray<FSource> All;
	auto Add=[&](const TCHAR* Sound,int32 Count,const FVector& From,double Weigh,const FString& Said,float High=1){All.Add({Sound,Count,From,FVector::Dist(From,Me)*Weigh,Said,High});};
	for (const auto& U:S->Units)
	{
		if (FVector::DistSquared(U.Pos,Me)>1800.*1800) continue;
		if (U.Kind=="Burner") Add(TEXT("tool_touch"),4,U.Pos+FVector(0,0,90),.7,GX("(generatorun dəmiri soyuyur, bir dəfə tıqqıldayır)","(the metal of the generator cools, and knocks once)","(jeneratörün demiri soğuyor, bir kez tıklıyor)"),.7f);
		if (U.Kind=="Campfire"&&U.Live) Add(TEXT("chop_branch"),4,U.Pos+FVector(0,0,20),1,GX("(ocaqda budaq çatlayır)","(a branch cracks in the fire)","(ateşte bir dal çatlıyor)"),1.2f);
		if (U.Kind=="PlayerHouse") Add(TEXT("impact_wood_medium"),5,U.Pos+FVector(0,0,280),.9,GX("(damdan bir taxta tıqqıldayır)","(a board knocks in the roof)","(çatıdan bir tahta tıklıyor)"));
	}
	const FString Drop=GX("(harasa bir damcı düşür)","(somewhere a drop falls)","(bir yere damla düşüyor)");
	for (int32 I=0;I<8;I++) {const FVector P=Home.Land(Me+FRotator(0,45*I,0).Vector()*900);if (P.Z>-1000000&&Home.InWater(P)) {Add(TEXT("water_step"),3,P,1.1,GX("(dalğa daşa dəyir)","(a wave knocks on a stone)","(dalga taşa çarpıyor)"),.8f);break;}}
	const AWWResourceNode* Tree=nullptr;
	for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) if (A->RequiredTool==EWWTool::Axe&&!A->bSpent&&FVector::DistSquared2D(A->GetActorLocation(),Me)<2500.*2500&&(!Tree||FVector::DistSquared2D(A->GetActorLocation(),Me)<FVector::DistSquared2D(Tree->GetActorLocation(),Me))) Tree=*A;
	if (Tree) Add(TEXT("impact_wood_heavy"),5,Tree->GetActorLocation()+FVector(0,0,520),1,GX("(yuxarıda iki budaq bir-birinə dəyir)","(two branches knock together up there)","(yukarıda iki dal birbirine çarpıyor)"),1.3f);
	if (All.IsEmpty()) Add(TEXT("water_step"),3,Me-C->GetActorForwardVector()*600,1,Drop,1.4f);
	All.Sort([](const FSource& A,const FSource& B){return A.Off<B.Off;});
	Home.Clatter(All[0].Sound,All[0].Count,nullptr,0,All[0].At,.8f,All[0].High,true);
	Heard=All[0].Said;HeardFor=3.4f;
	Once(TEXT("S.knocked"),TEXT("knock.first"));
}

// ---- the order of things
void FGXSignal::Tell(float Dt)
{
	if ((Think+=Dt)<.25f) return;
	const float Passed=Think;Think=0;
	if (const int32 Now=int32(Stands("Radio"))+2*int32(Stands("Antenna"))+4*int32(Stands("Reader"));Now!=Stood) {Stood=Now;Home.Sort();} // what stands is not on the shelf any more
	const auto* R=Radio();
	const double Of=Hours()-24.*Night();
	// Whoever sets the radio on a line before he has turned its crank, or before he has looked where the voice comes from, is that far already: it speaks by itself now.
	const bool bSpeaks=R&&R->Live&&!Has(TEXT("S.power"))&&FVector::DistSquared(R->Pos,C->GetActorLocation())<1500.*1500;
	if (bSpeaks&&!Has(TEXT("S.crank"))) Mark(TEXT("S.crank"));
	if (!Has(TEXT("S.crank")))
	{
		// He pulls the crank for the first time: her voice comes, and goes with his hand.
		if (Cranked>1.2f) Once(TEXT("S.first"),TEXT("s10.radio"));
		if (S->Seen.Contains("S.first")&&!bCranks&&Home.Voice<=0) {Mark(TEXT("S.crank"));Home.Air(TEXT("s10.let"));}
		return;
	}
	if (!Has(TEXT("S.way")))
	{
		Round=bCranks&&Sees()>.86?Round+Passed:FMath::Max(0.f,Round-Passed);
		if ((Round>1.4f||bSpeaks)&&Home.Voice<=0) {Mark(TEXT("S.way"));S->Seen.AddUnique("LampRock");Home.Air(TEXT("s10.way"));}
		return;
	}
	if (!Has(TEXT("S.power")))
	{
		if (bSpeaks&&Home.Voice<=0) {Mark(TEXT("S.power"));Home.Air(TEXT("s11.on"));Home.Save();}
		return;
	}
	if (!Has(TEXT("S.whole"))) {if (Of>=18&&Of<21&&R&&R->Live&&Quiet()) Once(TEXT("S.word"),TEXT("s11.word"));return;}
	StepTick();
}
void FGXSignal::Tick(float Dt)
{
	KnockTick(Dt);
	if (!On()) {if (!Home.bGuest) S->bCut=false;return;}
	if (Home.bFilm||Home.Intro>0) return;
	if (!bLaid) Lay();
	if (Home.Dead>0||Home.Sleep>0) {if (CutFor>=0) {CutFor=-1;S->bCut=false;}return;}
	DreamTick(Dt);
	if (Dreaming()) return;
	BlazeTick(Dt);
	if (Has(TEXT("S.stayed"))&&!Has(TEXT("S.end"))) if (auto* Burns=ShoreFire()) {Burns->Fuel=FMath::Max(Burns->Fuel,300.f);Burns->Live=true;}
	if (bDream) {if (Home.Waking<=0&&Home.Voice<=0) {bDream=false;S->DreamNight=Night();Home.Story->Play(TEXT("yuxu"));}return;}
	CrankTick(Dt);
	ChatTick(Dt);
	CallTick(Dt);
	if (Fell>0) return;
	FireTick(Dt);
	WaterTick(Dt);
	Tell(Dt);
}

// ---- what he reads
FString FGXSignal::Goal() const
{
	if (!On()) return FString();
	const FString Key=WWKeySays("Radio");
	const auto* R=Radio();
	if (C->bBuild&&!(Has(TEXT("S.crank"))&&Has(TEXT("S.way")))) return FString(); // the key turns what he sets down, not the crank
	if (!Has(TEXT("S.crank"))) return FString::Printf(TEXT("%s   %s"),*Key,*GX("Basılı saxla: radionun dəstəyini fırlat","Hold: turn the crank of the radio","Basılı tut: radyonun kolunu çevir"));
	if (!Has(TEXT("S.way"))) return FString::Printf(TEXT("%s   %s"),*Key,*GX("Basılı saxla və ətrafına dön: səs haradan gəlir","Hold it and turn round: where does the voice come from","Basılı tut ve etrafına dön: ses nereden geliyor"));
	const FString Hold=FString::Printf(TEXT("%s   %s"),*Key,*GX("Dəstəyi buraxma","Do not let go of the crank","Kolu bırakma"));
	if (CutFor>=0) // the cut itself takes the power away: nothing is missing, and what he has done is not asked for again
	{
		if (!Has(TEXT("S.whole"))) return Hold;
		if (!Tonight.IsNone()&&Left>0) return (R&&R->Live)||Tonight=="s18.fire"?GX("23:16. Radioya qulaq as","23:16. Listen to the radio","23:16. Radyoyu dinle"):Hold;
		return GX("23:16. Şəbəkə 30 saniyəlik kəsilib","23:16. The lines are dead for 30 seconds","23:16. Şebeke 30 saniyeliğine kesildi");
	}
	if (Has(TEXT("S.whole"))) return NextStep();
	const EWhy Now=Lacks();
	if (Now==EWhy::Machine) return C->Inventory->CountOf("Cable")+C->Inventory->CountOf("Copper")<=0&&S->Drops.ContainsByPredicate([](const FGXUnit& D){return D.Recipe=="PlaneBag";})
		?GX("Təyyarənin çantası sahildədir: mis və kabel oradadır","The plane's bag lies on the shore, with copper and cable in it","Uçağın çantası kıyıda: bakır ve kablo onda")
		:GX("B: odun generatoru qur. Daşı sahildən yığ","B: build a wood generator. Gather the stone from the shore","B: odun jeneratörü kur. Taşı kıyıdan topla");
	if (!R) return GX("B: radionu generatorun yanına qoy","B: set the radio down beside the generator","B: radyoyu jeneratörün yanına koy");
	if (Now==EWhy::Wire||Now==EWhy::Box) return Stands("OldBox")?GX("B: elektrik xəttini generatordan köhnə qutuya, qutudan radioya çək","B: run the power line from the generator to the old box, and from the box to the radio","B: elektrik hattını jeneratörden eski kutuya, kutudan radyoya çek")
		:GX("B: generatordan radioya elektrik xətti çək","B: run a power line from the generator to the radio","B: jeneratörden radyoya elektrik hattı çek");
	if (Now==EWhy::Fuel) return GX("Generatora odun at (E)","Put wood into the generator (E)","Jeneratöre odun at (E)");
	if (Now==EWhy::Load) return GX("Şəbəkəyə çox şey qoşulub. Radioya güc çatmır","Too much hangs on the line. The radio gets no power","Hatta çok şey bağlı. Radyoya güç yetmiyor");
	if (bWaits) return Hold;
	const double Ends=WoodLasts(),Of=Hours()-24.*Night();
	const int32 M=FMath::FloorToInt32(FMath::Fmod(Ends,24.)*60);
	if (Of<19.9) return GX("Gecəyə hazırlaş: odun yığ. Ocaq qurub yanında otursan, axşam tez gələr","Get ready for the night: gather wood. Build a campfire and rest by it, and the evening comes sooner","Geceye hazırlan: odun topla. Ateş yakıp yanında oturursan akşam çabuk gelir")
		+(Ends<HourAt(CallAt)+.2?FString::Printf(TEXT(".   %s %02d:%02d"),*GX("Generatorun odunu bu saata qədər çatır:","The generator's wood lasts until","Jeneratörün odunu şu saate kadar yeter:"),M/60,M%60):FString());
	return GX("23:16-da radionun yanında ol və dəstəyi 30 saniyə fırlat","At 23:16 be at the radio and turn its crank for 30 seconds","23:16'da radyonun yanında ol ve kolu 30 saniye çevir")
		+(Ends<HourAt(CallAt)+.2?FString::Printf(TEXT(".   %s %02d:%02d"),*GX("Odun bu saata qədər çatır:","The wood lasts until","Odun şu saate kadar yeter:"),M/60,M%60):FString());
}
bool FGXSignal::Presses() const
{
	if (!On()) return false;
	if ((!S->Era&&(!Has(TEXT("S.crank"))||!Has(TEXT("S.way"))))||CutFor>=0||bWaits) return true; // the first two things he does, the cut itself, and 23:15
	const double Of=Hours()-24.*Night();
	return !Due().IsNone()&&S->CallNight<Night()&&Of>=(Has(TEXT("S.whole"))?WarnAt:19.9)&&Of<CallAt+.1; // the evening before the first call, later its last twenty minutes
}
bool FGXSignal::Cuts() const
{
	const auto* R=Radio();
	return On()&&CutFor>=0&&!Tonight.IsNone()&&Tonight!="s18.fire"&&!(R&&R->Live)&&Left>0;
}
bool FGXSignal::Shows(FVector& Spot1,FString& What) const
{
	if (!On()||Fell>0||CutFor>=0) return false;
	if (Has(TEXT("S.whole")))
	{
		if (!Target(Spot1,What)) return false;
		// The way under the lighthouse is on the far side of its rock: the mark leads round it, not through it.
		if (Has(TEXT("S.lastfire"))&&!Has(TEXT("S.tower")))
		{
			const FVector Mid=Home.TowerAt.GetLocation(),Mine=C->GetActorLocation()-Mid;
			const float Turn=FMath::FindDeltaAngleDegrees(float(Mine.Rotation().Yaw),float((Spot1-Mid).Rotation().Yaw));
			if (FMath::Abs(Turn)>40)
			{
				const FVector Past=FRotator(0,Mine.Rotation().Yaw+FMath::Sign(Turn)*FMath::Min(50.f,FMath::Abs(Turn)-15),0).Vector()*27000;
				Spot1=FVector(Mid.X+Past.X,Mid.Y+Past.Y,Spot1.Z+300);
				What=GX("Qayanın arxasına dolan","Go round the rock","Kayanın arkasına dolan");
			}
		}
		return true;
	}
	if (S->Missed<2)
	{
		if (!Has(TEXT("S.way"))||Has(TEXT("S.power"))) return false;
		if (const auto* D=S->Drops.FindByPredicate([](const FGXUnit& U){return U.Recipe=="PlaneBag";})) {Spot1=D->Pos;What=GX("Təyyarənin çantası","The plane's bag","Uçağın çantası");return true;}
		if (const auto* Box=S->Units.FindByPredicate([](const FGXUnit& U){return U.Kind=="OldBox";});Box&&S->Wires(Box->Id)==0) {Spot1=Box->Pos;What=Home.Name("OldBox");return true;}
		return false;
	}
	const EWhy Now=Lacks();
	const auto* R=Radio();
	const FGXUnit* Gen=S->Units.FindByPredicate([&](const FGXUnit& U){return S->Def(U.Kind)->Power>0;});
	if ((Now==EWhy::Wire||Now==EWhy::Box)&&(R||Gen)) {Spot1=(R?R:Gen)->Pos;What=R?GX("Radio: xətt yoxdur","The radio: no line","Radyo: hat yok"):GX("Generator","The generator","Jeneratör");return true;}
	if ((Now==EWhy::Fuel||Now==EWhy::Load)&&Gen) {Spot1=Gen->Pos;What=Now==EWhy::Fuel?GX("Odun yoxdur","No wood","Odun yok"):GX("Güc çatmır","Not enough power","Güç yetmiyor");return true;}
	if (Now==EWhy::None&&R&&FVector::DistSquared(R->Pos,C->GetActorLocation())>600.*600) {Spot1=R->Pos;What=GX("Radio","The radio","Radyo");return true;}
	return false;
}
FString FGXSignal::Keeps(const FGXUnit& R) const
{
	if (!On()||!Has(TEXT("S.power"))||CutFor>=0||!S->Grids.IsValidIndex(R.Circuit)) return FString();
	const auto& G=S->Grids[R.Circuit];
	if (G.Cells<=0) return FString();
	const float Asks=FMath::Max(1.f,G.Demand),Gives=G.Cells*UGenesisSave::BatteryRate; // as Simulate has it when no generator gives anything
	if (Asks>Gives) return FString::Printf(TEXT("   %s %.0f / %.0f kW"),*GX("23:16: batareyaya yük çoxdur","23:16: too much for the battery","23:16: bataryaya yük fazla"),Asks,Gives);
	return FString::Printf(TEXT("   %s %d / %.0f %s"),*GX("23:16: batareya","23:16: battery","23:16: batarya"),FMath::FloorToInt32(FMath::Min(CutLong,G.Stored/Asks)),CutLong,*GX("san","s","sn"));
}
FString FGXSignal::UnitSays(const FGXUnit& U) const
{
	const FString Runs=U.Live?GX("   işləyir","   running","   çalışıyor"):GX("   cərəyan yoxdur","   no power","   akım yok");
	if (U.Kind=="OldBox") return Home.Name(U.Kind)+TEXT("     ")+WWKeySays("Take")+GX("   Sxemə bax","   Look at the diagram","   Şemaya bak");
	if (U.Kind=="OilRig") return Burning()?Home.Name(U.Kind)+TEXT("     ")+WWKeySays("Take")+GX("   Filtrləri tax: ","   Fit the filters: ","   Filtreleri tak: ")+FString::Printf(TEXT("%d/%d"),FMath::Min(NeedFilters,C->Inventory->CountOf("Filter")),NeedFilters):FString();
	if (U.Kind=="Radio") return Home.Name(U.Kind)+Runs+Keeps(U)+TEXT("     ")+WWKeySays("Radio")+GX("   Dəstəyi fırlat","   Turn the crank","   Kolu çevir")+TEXT("     ")+WWKeySays("Undo")+GX("   Götür","   Take it","   Al");
	if (U.Kind=="Antenna"||U.Kind=="Reader") return Home.Name(U.Kind)+Runs+TEXT("     ")+WWKeySays("Undo")+GX("   Götür","   Take it","   Al");
	return FString();
}
void FGXSignal::Draw(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	if (Fell>0)
	{
		const float Since=DarkLong-Fell,Dark=FMath::Min(FMath::Clamp(Since/.25f,0.f,1.f),FMath::Clamp(Fell/.9f,0.f,1.f));
		P.Box(0,0,W,1080,FLinearColor(0,0,0,Dark));
		if (Since>1.6f&&Fell>1.2f) P.Write(TEXT("21:00"),W/2,470,64,FLinearColor(Text.R,Text.G,Text.B,FMath::Clamp((Since-1.6f)/.8f,0.f,1.f)),TEXT("SemiBold"),1);
		return;
	}
	if (Flash>0) P.Box(0,0,W,1080,FLinearColor(1,1,1,.85f*Flash*Flash));
	if (HeardFor>0&&Home.Voice<=0) {P.Ground(W/2,P.Long(Heard,22)/2,853-Home.Lift(),891-Home.Lift(),FMath::Min(1.f,HeardFor));P.Write(Heard,W/2,872-Home.Lift(),22,FLinearColor(Smoky.R,Smoky.G,Smoky.B,FMath::Min(1.f,HeardFor)),nullptr,1);}
	if (Home.IsModal()||!On()) return;
	if (bWaits)
	{
		P.Write(TEXT("23:15"),W/2,150,Has(TEXT("S.lastfire"))?30:44,Copper,TEXT("SemiBold"),1); // smaller on the long way to the lighthouse
		P.Write(GX("Saat səni gözləyir","The clock is waiting for you","Saat seni bekliyor"),W/2,190,20,Text,nullptr,1);
	}
	if (Cuts())
	{
		// How much is left in the radio, and how long the cut goes on.
		const float X=W/2-190,Y=700;
		P.Box(X-24,Y-54,428,112,Panel);P.Box(X-24,Y-54,4,112,Copper);
		P.Write(TEXT("23:16"),X,Y-30,26,Text,TEXT("SemiBold"));
		P.Write(FString::Printf(TEXT("%d"),FMath::CeilToInt(FMath::Max(0.f,CutLong-CutFor))),X+380,Y-30,26,Smoky,TEXT("SemiBold"),2);
		P.Box(X,Y-6,380,10,Hex(0x05090B,.7f));P.Box(X,Y-6,380*FMath::Clamp(Left/Reserve,0.f,1.f),10,Left<2.5f?Red:Green);
		if (!bCranks) {const float Wide=P.Cap(WWKeySays("Radio"),X,Y+32);P.Write(GX("Basılı saxla: dəstəyi fırlat","Hold: turn the crank","Basılı tut: kolu çevir"),X+Wide+12,Y+32,19,Text);}
		else P.Write(GX("Buraxma","Do not let go","Bırakma"),X,Y+32,19,Text);
	}
	else if (bCranks&&!Has(TEXT("S.way")))
	{
		// Which way the voice is clearer: nine marks, lit from the left.
		const int32 Lit=FMath::RoundToInt32(9*FMath::Clamp((float(Sees())+.35f)/1.35f,0.f,1.f));
		for (int32 I=0;I<9;I++) P.Box(W/2-94+21*I,846-3*I,14,12+3*I,I<Lit?(Lit>7?Green:Copper):Hex(0x05090B,.6f));
	}
}
FString FGXSignal::Where() const
{
	FString All;
	for (FName M:S->Milestones) if (M.ToString().StartsWith(TEXT("S."))) All+=M.ToString()+TEXT(" ");
	FVector Next1;FString What;
	const bool bShows=Shows(Next1,What);
	return FString::Printf(TEXT("%s| %05.2f h, night %d, lacks %d, missed %d, kept %d%s%s | due %s | %s%s"),*All,FMath::Fmod(Hours(),24.),Night(),int32(Lacks()),S->Missed,S->Kept2316,CutFor>=0?*FString::Printf(TEXT(", cut %.0f s, left %.1f"),CutFor,Left):TEXT(""),bWaits?TEXT(", 23:15 waits"):TEXT(""),*Due().ToString(),*Goal(),bShows?*FString::Printf(TEXT(" -> %s, %.0f m"),*What,FVector::Dist2D(Next1,C->GetActorLocation())/100):TEXT(""));
}
#undef GX
