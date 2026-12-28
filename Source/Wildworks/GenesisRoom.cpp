#include "GenesisRoom.h"
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Algo/Find.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimSequence.h"
#include "Animation/MorphTarget.h"
#include "AnimationRuntime.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"

TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix,int32 Count); // WWCharacter.cpp

// ---- two clips, one through the other
struct FGXActsProxy : public FAnimInstanceProxy
{
	explicit FGXActsProxy(UAnimInstance* Its):FAnimInstanceProxy(Its) {}
	virtual void PreUpdate(UAnimInstance* Its,float Dt) override
	{
		FAnimInstanceProxy::PreUpdate(Its,Dt);
		if (const auto* A=Cast<UGXActs>(Its)) {Now=A->Now;Was=A->Was;NowAt=A->NowAt;WasAt=A->WasAt;In=A->In;}
	}
	virtual bool Evaluate(FPoseContext& Out) override
	{
		if (!Now) {Out.ResetToRefPose();return true;}
		Take(*Now,NowAt,Out);
		if (Was&&In<1)
		{
			FPoseContext Old(Out),New(Out);
			New=Out;
			Take(*Was,WasAt,Old);
			const FAnimationPoseData From(Old),To(New);
			FAnimationPoseData Both(Out);
			FAnimationRuntime::BlendTwoPosesTogether(From,To,1-In,Both);
		}
		return true;
	}
private:
	static void Take(const UAnimSequence& Of,float At,FPoseContext& Out)
	{
		FAnimationPoseData Data(Out);
		Of.GetAnimationPose(Data,FAnimExtractContext(double(At),false));
	}
	const UAnimSequence *Now=nullptr,*Was=nullptr;
	float NowAt=0,WasAt=0,In=1;
};
FAnimInstanceProxy* UGXActs::CreateAnimInstanceProxy() {return new FGXActsProxy(this);}

// ---- what stands where, in metres and degrees as Blender has them: X to the door, Y to the window, Z up
namespace WWRoomKit
{
	struct FMouth {const TCHAR* Id;const char* Digits;};
	const FMouth Mouths[]={
#include "GenesisMouths.inl"
	};
	struct FPut {const TCHAR* Piece;float X,Y,Z,Yaw;};
	struct FCue {const TCHAR* Act;float At;const TCHAR* Sound;float Loud;const TCHAR* Bone;}; // Bone: of the things, or of a body (NigarHere.ball_l)
	struct FGlow {float X,Y,Z,Watt,Kelvin,Size,ToX,ToY,ToZ,Reach;bool bStays,bShines;}; // as the film's lamps: watts of Blender's point light, or of its square one, which looks somewhere; bShines: things mirror it; Reach: how many metres it lights
	struct FStage {const TCHAR* Name;TArrayView<const FPut> Puts;TArrayView<const FGlow> Glows;TArrayView<const FCue> Cues;float Ev,White,Lens;int32 Began;bool bNight;}; // Began: what the clock on its wall shows first, in minutes; bNight: the storm outside Coast 4, its rain, and its roof that leaks
#include "GenesisRoomSet.inl"
	const TCHAR* const Folder=TEXT("/Game/Genesis/Room/");
	const TCHAR* const Names[]={TEXT("NigarHere"),TEXT("EliHere"),TEXT("EliShade"),TEXT("RaufHere")};
	constexpr float Seat[3]={-.30f,-.08f,1.28f}; // his eyes at the table, as long as no clip says it
	constexpr float Bright=100,Through=.35f;     // candela for each of the pictures' watts per steradian; seconds from one act into the next
	FVector Ue(double X,double Y,double Z) {return FVector(X*100,-Y*100,Z*100);}
	template<class T> T* Get(const FString& Path) {return LoadObject<T>(nullptr,*FString::Printf(TEXT("%s.%s"),*Path,*FPackageName::GetShortName(Path)),nullptr,LOAD_NoWarn|LOAD_Quiet);}
	const FStage* Find(const FString& Name) {return Algo::FindByPredicate(Stages,[&](const FStage& One){return Name==One.Name;});}
	FString Own(const FString& Stage) {return Stage==Stages[0].Name?FString(Folder):FString(Folder)+Stage+TEXT("/");} // where its clips and its things are
	FString Props(const FString& Stage) {return Own(Stage)+(Stage==Stages[0].Name?TEXT("RoomProps"):TEXT("Props"));}
}

bool FGXRoom::Built(const FString& Stage)
{
	static const bool bStills=FParse::Param(FCommandLine::Get(),TEXT("gxstills"));
	return !bStills&&WWRoomKit::Find(Stage)&&FPackageName::DoesPackageExist(WWRoomKit::Props(Stage));
}
bool FGXRoom::IsOn(const FString& Stage) const {return IsOpen()&&On&&Stage==On->Name;}
const FGXRoom::FBody* FGXRoom::Things() const {return Bodies.FindByPredicate([](const FBody& One){return One.Name==TEXT("Things")&&One.Mesh.IsValid();});}
bool FGXRoom::Has(const FString& Name)
{
	for (FBody& B:Bodies) if (Clip(B,Name)) return true;
	return false;
}
UAnimSequence* FGXRoom::Clip(FBody& B,const FString& Name) const
{
	if (const auto* Has=B.Clips.Find(Name)) return Has->Get();
	if (!On) return nullptr;
	auto* Its=WWRoomKit::Get<UAnimSequence>((B.Name==TEXT("Things")?WWRoomKit::Props(On->Name):WWRoomKit::Own(On->Name)+B.Name)+TEXT("_")+Name);
	B.Clips.Add(Name,Its);
	return Its;
}
bool FGXRoom::Open(const FString& Stage)
{
	using namespace WWRoomKit;
	if (IsOn(Stage)) return true;
	auto* PC=Cast<APlayerController>(Home.C->GetController());
	if (!PC||!Built(Stage)) return false;
	Shut();
	On=Find(Stage);
	auto* World=Home.C->GetWorld();
	// Over the island and not beside it: what is streamed in goes by where the eye is, seen from above, and has to be there when he lands.
	const FVector Zero=FVector(Home.C->GetActorLocation().X,Home.C->GetActorLocation().Y,2000000);
	auto* A=World->SpawnActor<AActor>();
	if (!A) return false;
	auto* Root=NewObject<USceneComponent>(A);
	A->SetRootComponent(Root);Root->RegisterComponent();
	A->SetActorLocation(Zero);
	Set=A;
	auto Put=[&](const FPut& P)->UStaticMeshComponent*
	{
		auto* Mesh=Get<UStaticMesh>(P.Piece[0]=='/'?FString(P.Piece):FString(Folder)+TEXT("Set/")+P.Piece); // the radio is the one of the island
		if (!Mesh) {UE_LOG(LogTemp,Warning,TEXT("GENESIS room: no %s"),P.Piece);return nullptr;}
		auto* M=NewObject<UStaticMeshComponent>(A);
		M->SetStaticMesh(Mesh);
		M->SetMobility(EComponentMobility::Movable);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetupAttachment(Root);
		M->SetRelativeLocationAndRotation(Ue(P.X,P.Y,P.Z),FRotator(0,-P.Yaw,0));
		M->RegisterComponent();
		// What shines by itself goes out with the current too: the bulbs, the bars of the clock, the lamp of the radio.
		for (int32 I=0;I<M->GetNumMaterials();I++)
		{
			const auto* Skin=M->GetMaterial(I);
			FString Of=Skin?Skin->GetName():FString();
			if (Of.StartsWith(TEXT("MI_GX_Room"))) Of.Split(TEXT("_"),nullptr,&Of,ESearchCase::CaseSensitive,ESearchDir::FromEnd);
			if (Of==TEXT("Water")) {Water=M->CreateDynamicMaterialInstance(I);continue;}
			const bool bBar=Of.Len()==3&&Of[0]=='D'&&FChar::IsDigit(Of[1]),bRadio=M->GetMaterialIndex("GX_FieldRadio_Lamp")==I;
			if (!bBar&&!bRadio&&Of!=TEXT("Dots")&&Of!=TEXT("Bulb")) continue;
			FShine& G=Shines.AddDefaulted_GetRef();
			G.Skin=M->CreateDynamicMaterialInstance(I);G.Bar=bBar?Of.Mid(1):bRadio?FString(TEXT("radio")):FString();
			TArray<FMaterialParameterInfo> Params;TArray<FGuid> Ids;
			if (G.Skin.IsValid()) G.Skin->GetAllScalarParameterInfo(Params,Ids);
			for (const auto& N:Params) if (N.Name==TEXT("Glow")||N.Name.ToString().Contains(TEXT("EmissiveStrength"))) {G.By=N;G.Skin->GetScalarParameterValue(N,G.Full);}
			if (bRadio) G.Full=1050;
		}
		return M;
	};
	for (const FPut& P:On->Puts) if (P.Piece[0]) Put(P);
	// Outside: the night with the sea in it, a ball that lets neither the sun nor the moon of the island in, and the rain before the window and before the door, two storeys of each.
	if (auto* Night=On->bNight?Put({TEXT("GX_RoomNight"),0,0,0,0}):nullptr) Night->SetCastShadow(true);
	for (int32 I=0;I<(On->bNight?4:0);I++) {auto* Rain=Put({I%2?TEXT("GX_RoomRainB"):TEXT("GX_RoomRainA"),0,0,0,0});if (Rain) Rain->SetCastShadow(false);Rains.Add(Rain);}
	if (On->bNight) Drop=Put({TEXT("GX_RoomDrop"),0,0,0,0});
	if (Drop.IsValid()) Drop->SetCastShadow(false);
	for (const FGlow& G:On->Glows)
	{
		const FVector Way(G.ToX,-G.ToY,G.ToZ);
		const bool bFlat=!Way.IsNearlyZero();
		ULocalLightComponent* L=nullptr;
		if (bFlat)
		{
			auto* R=NewObject<URectLightComponent>(A);
			R->SetSourceWidth(G.Size*100);R->SetSourceHeight(G.Size*100);R->SetBarnDoorLength(0);
			R->SetRelativeRotation(Way.Rotation());
			L=R;
		}
		else {auto* Bulb=NewObject<UPointLightComponent>(A);Bulb->SetSourceRadius(G.Size*100);L=Bulb;}
		L->SetMobility(EComponentMobility::Movable);
		L->SetupAttachment(Root);
		L->SetRelativeLocation(Ue(G.X,G.Y,G.Z));
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetAttenuationRadius(G.Reach*100);
		L->SetUseTemperature(G.Kelvin>0);L->SetTemperature(G.Kelvin>0?G.Kelvin:6500);
		if (G.Kelvin<=0) L->SetLightColor(G.Kelvin<-1?FLinearColor(1,.05f,.02f):FLinearColor(.12f,1,.25f)); // -2: the red of the clock; -1: the green of the radio
		L->SetSpecularScale(G.bShines?1:0);
		L->SetCastShadows(G.Watt>.2f);
		L->RegisterComponent();
		FLamp& Lamp=Lamps.AddDefaulted_GetRef();
		Lamp.Light=L;Lamp.Full=G.Watt/(bFlat?PI:4*PI)*Bright;Lamp.bStays=G.bStays; // a flat one sends it all to one side, most of it straight ahead
		L->SetIntensity(Lamp.Full);
		if (G.Kelvin==-1) Green=L;
	}
	TArray<FString> Whom={TEXT("Things")};
	for (const TCHAR* Name:Names) Whom.Add(Name);
	for (const FString& Name:Whom)
	{
		auto* Look1=Get<USkeletalMesh>(Name==TEXT("Things")?Props(Stage):FString(Folder)+Name);
		if (!Look1) continue;
		auto* M=NewObject<USkeletalMeshComponent>(A);
		M->SetSkeletalMesh(Look1);
		M->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		M->SetAnimInstanceClass(UGXActs::StaticClass());
		M->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetGenerateOverlapEvents(false);
		M->SetBoundsScale(3); // the clip walks away from where the bones rest
		M->SetupAttachment(Root); // the clips are in the room's own measures: nobody is turned or moved here
		if (Name.EndsWith(TEXT("Shade"))) {M->bCastHiddenShadow=true;M->SetHiddenInGame(true);} // he does not see his own head, and the wall does
		M->RegisterComponent();
		M->SetVisibility(false,true);
		FBody& B=Bodies.AddDefaulted_GetRef();
		B.Mesh=M;B.Name=Name;
		for (const auto& Shape:Look1->GetMorphTargets()) if (Shape) B.Shapes.Add(Shape->GetFName());
	}
	auto* E=World->SpawnActor<ACameraActor>(Zero+Ue(Seat[0],Seat[1],Seat[2]),FRotator(-14,-90,0));
	if (!E) {Shut();return false;}
	Eye=E;
	auto* Lens=E->GetCameraComponent();
	Lens->SetConstraintAspectRatio(false);
	Lens->SetFieldOfView(On->Lens); // the film's: his hands were moved for this one
	auto& View=Lens->PostProcessSettings;
	float Ev=On->Ev,White=On->White;
	FParse::Value(FCommandLine::Get(),TEXT("gxroomev="),Ev);FParse::Value(FCommandLine::Get(),TEXT("gxroomwhite="),White); // dev: how bright, and which lamp is white
	View.bOverride_AutoExposureMethod=true;View.AutoExposureMethod=AEM_Manual;
	View.bOverride_AutoExposureApplyPhysicalCameraExposure=true;View.AutoExposureApplyPhysicalCameraExposure=false;
	View.bOverride_AutoExposureBias=true;View.AutoExposureBias=Ev;
	View.bOverride_WhiteTemp=true;View.WhiteTemp=White;
	View.bOverride_LumenSkylightLeaking=true;View.LumenSkylightLeaking=0;
	View.bOverride_BloomIntensity=true;View.BloomIntensity=.5f;
	View.bOverride_VignetteIntensity=true;View.VignetteIntensity=.35f;
	View.bOverride_DepthOfFieldFstop=true;View.DepthOfFieldFstop=22; // the eye has no soft background here: he looks where he likes
	PC->SetViewTarget(E);
	Home.C->SetActorHiddenInGame(true);
	Look=FVector2D::ZeroVector;Rests=0;Clock=0;Lit=0;LitTo=1;Rise=.4f;Name1.Reset();Then1.Reset();ActAt=ActLong=0;Mix=1;Mouth.Reset();Jaw=Lips=0;
	UE_LOG(LogTemp,Display,TEXT("GENESIS room %s: %d pieces, %d lamps, %d bodies"),On->Name,On->Puts.Num(),Lamps.Num(),Bodies.Num());
	return true;
}
void FGXRoom::Shut()
{
	if (!Set.IsValid()&&!Eye.IsValid()) return;
	if (auto* PC=Home.C?Cast<APlayerController>(Home.C->GetController()):nullptr) PC->SetViewTarget(Home.C);
	if (Home.C) Home.C->SetActorHiddenInGame(false);
	if (Eye.IsValid()) Eye->Destroy();
	if (Set.IsValid()) Set->Destroy();
	Eye.Reset();Set.Reset();Bodies.Reset();Lamps.Reset();Shines.Reset();Rains.Reset();Drop.Reset();Water.Reset();Green.Reset();On=nullptr;
}
float FGXRoom::Act(const FString& Name,const FString& Then)
{
	float Long1=0;
	if (!Has(Name)) {UE_LOG(LogTemp,Warning,TEXT("GENESIS room: nobody plays %s"),*Name);return 0;}
	for (FBody& B:Bodies)
	{
		auto* M=B.Mesh.Get();
		auto* Its=M?Cast<UGXActs>(M->GetAnimInstance()):nullptr;
		if (!Its) continue;
		auto* Next=Clip(B,Name);
		if (Next) Long1=FMath::Max(Long1,Next->GetPlayLength());
		// Whoever has no clip in this act is not in the room.
		const bool bWasThere=M->GetVisibleFlag();
		M->SetVisibility(Next!=nullptr,true);
		Its->Was=bWasThere&&Next?Its->Now.Get():nullptr;Its->WasAt=Its->NowAt;
		Its->Now=Next;Its->NowAt=0;Its->In=Its->Was?0:1;
	}
	Name1=Name;Then1=Then;ActAt=0;ActLong=Long1;Mix=0;Loops=Then.IsEmpty()&&Name.EndsWith(TEXT("_Loop"));
	return Long1;
}
void FGXRoom::Say(const FString& Id,const FString& Who)
{
	Mouth.Reset();Speaks=Who;SaidFor=0;
	const FString File=FPaths::GetCleanFilename(Id);
	for (const auto& M:WWRoomKit::Mouths) if (File==M.Id) Mouth=ANSI_TO_TCHAR(M.Digits);
}
void FGXRoom::Dark(bool bOut) {LitTo=bOut?0:1;Rise=1.6f;if (bOut) Lit=0;} // out at once, back with the engine
void FGXRoom::Hear(float From,float To)
{
	if (!On) return;
	for (const auto& Q:On->Cues)
	{
		if (Q.Loud<=0||Name1!=Q.Act||Q.At<From||Q.At>=To) continue;
		FString Whose,Bone=Q.Bone;
		if (!FString(Bone).Split(TEXT("."),&Whose,&Bone)) Whose=TEXT("Things");
		const FBody* B=Bodies.FindByPredicate([&](const FBody& One){return One.Name==Whose;});
		const FVector At=B&&B->Mesh.IsValid()?B->Mesh->GetSocketLocation(FName(Bone)):Eye.IsValid()?Eye->GetActorLocation():FVector::ZeroVector;
		const auto Any=WWLoadSounds(Q.Sound,6);
		if (Any.Num()) WWSay(Home.C,Any[FMath::RandHelper(Any.Num())],At,EWWReach::Step,Q.Loud);
		else UE_LOG(LogTemp,Warning,TEXT("GENESIS room: no sound %s"),Q.Sound);
	}
}
void FGXRoom::Pose(FBody& B,float Dt)
{
	auto* M=B.Mesh.Get();
	auto* Its=M?Cast<UGXActs>(M->GetAnimInstance()):nullptr;
	if (!Its||!M->GetVisibleFlag()) return; // IsVisible would say no of the one that is only a shadow
	Its->NowAt=Its->Now?FMath::Min(ActAt,Its->Now->GetPlayLength()):0;
	Its->In=FMath::SmoothStep(0.f,1.f,Mix);
	if (Mix>=1) Its->Was=nullptr;
	const bool bHis=!Speaks.IsEmpty()&&B.Name.StartsWith(Speaks)&&Name1!=TEXT("Ask")&&!Name1.EndsWith(TEXT("_Said"));
	const float Open=bHis?FMath::Min(1.f,Jaw*3):0;
	for (const FName Shape:B.Shapes)
	{
		float Is=Its->GetCurveValue(Shape);
		if (Shape=="jaw") Is=FMath::Max(Is,bHis?Jaw*.42f:0.f);
		else if (Shape=="ee") Is=FMath::Max(Is,FMath::Max(0.f,Lips)*.55f*Open);
		else if (Shape=="oh") Is=FMath::Max(Is,FMath::Max(0.f,-Lips)*.6f*Open);
		M->SetMorphTarget(Shape,Is);
	}
}
void FGXRoom::Tick(float Dt,APlayerController* PC,bool bLook)
{
	auto* E=Eye.Get();
	if (!IsOpen()||!On||!E||!PC) return;
	Clock+=Dt;Mix=FMath::Min(1.f,Mix+Dt/WWRoomKit::Through);
	const float From=ActAt;
	ActAt+=Dt;
	Hear(From,ActAt);
	if (ActLong>0&&ActAt>=ActLong)
	{
		if (Loops) ActAt=FMath::Fmod(ActAt,ActLong);
		else if (!Then1.IsEmpty()) {const FString Next=Then1;const float Over=ActAt-ActLong;Act(Next,FString());ActAt=Over;Loops=true;}
		else ActAt=ActLong;
	}

	// The mouth, by the 25th of a second.
	SaidFor+=Dt;
	const int32 At=int32(SaidFor*25)*2;
	const bool bSays=Mouth.IsValidIndex(At+1);
	Jaw=FMath::FInterpTo(Jaw,bSays?(Mouth[At]-'0')/9.f:0.f,Dt,26);
	Lips=FMath::FInterpTo(Lips,bSays?(Mouth[At+1]-'4')/(Mouth[At+1]>'4'?5.f:4.f):0.f,Dt,16);
	for (FBody& B:Bodies) Pose(B,Dt);
	const FBody* Touched=Things();
	if (Water.IsValid()&&Touched)
		if (const auto* Its=Touched->Mesh->GetAnimInstance()) Water->SetScalarParameterValue("Stain",Its->GetCurveValue("_water"));

	// The lamps. The bulb on a line that a small generator feeds is never quite still; the green one beats evenly, and it stays when all else is out.
	Lit=FMath::FInterpConstantTo(Lit,LitTo,Dt,Rise);
	const float Line1=1+.012f*FMath::Sin(Clock*7.3f)+.018f*FMath::PerlinNoise1D(Clock*2.1f);
	const float Beat=.35f+.65f*FMath::SmoothStep(-.2f,.5f,FMath::Sin(Clock*2*PI/1.6f));
	for (FLamp& L:Lamps) if (L.Light.IsValid()) L.Light->SetIntensity(L.Full*(L.Light==Green?Beat:L.bStays?1.f:Lit*Line1));
	// The clock goes on while he sits there.
	static const TCHAR* const Bars[]={TEXT("abcdef"),TEXT("bc"),TEXT("abged"),TEXT("abgcd"),TEXT("fgbc"),TEXT("afgcd"),TEXT("afgedc"),TEXT("abc"),TEXT("abcdefg"),TEXT("abcdfg")};
	const int32 Min=On->Began+int32(Clock/60),Digits[]={Min/600%10,Min/60%10,Min%60/10,Min%10};
	for (FShine& G:Shines)
	{
		if (!G.Skin.IsValid()) continue;
		const bool bBar=G.Bar.Len()==2;
		const int32 Which=bBar?FMath::Clamp(G.Bar[0]-'0',0,3):0;
		int32 Found=0;
		const bool bOff=bBar&&!FString(Bars[Digits[Which]]).FindChar(G.Bar[1],Found);
		G.Skin->SetScalarParameterValueByInfo(G.By,G.Full*(bOff?0:G.Bar==TEXT("radio")?Beat:Lit*Line1));
	}
	for (int32 I=0;I<Rains.Num();I++) if (Rains[I].IsValid()) // 9 m a second, blown the way its streaks lean: along the wall
	{
		const float Down=FMath::Fmod(Clock*9+I/2*3.5f,7.f),Blown=.3f*(Down-3.5f);
		Rains[I]->SetRelativeLocation(WWRoomKit::Ue(I%2?0:Blown,I%2?Blown:0,3.2f-Down));
	}
	const WWRoomKit::FPut* const Bowl=Algo::FindByPredicate(On->Puts,[](const WWRoomKit::FPut& P){return !FCString::Strcmp(P.Piece,TEXT("GX_RoomBasin"));});
	if (Drop.IsValid()&&Bowl) // the roof leaks
	{
		const float Falls=FMath::Fmod(Clock,5.3f),High=2.44f-4.905f*Falls*Falls;
		const bool bAir=High>.012f;
		Drop->SetRelativeLocation(WWRoomKit::Ue(Bowl->X,Bowl->Y,FMath::Max(High,.012f)));
		if (Drop->GetVisibleFlag()&&!bAir)
		{
			const auto Any=WWLoadSounds(TEXT("bowl_drop"),4);
			if (Any.Num()) WWSay(Home.C,Any[FMath::RandHelper(Any.Num())],Drop->GetComponentLocation(),EWWReach::Step,.35f);
		}
		Drop->SetVisibility(bAir);
	}

	// The eye goes where it went in the film. His hand on the mouse turns it from there; when that has rested a while, it finds its way back.
	FVector2D By=FVector2D::ZeroVector;
	if (bLook&&PC->PlayerInput)
	{
		By=FVector2D(PC->PlayerInput->GetRawKeyValue(EKeys::MouseX),PC->PlayerInput->GetRawKeyValue(EKeys::MouseY))*UWWUserSettings::Get()->MouseSensitivity*3;
		By+=FVector2D(PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX),PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY))*Dt*110;
		if (UWWUserSettings::Get()->bInvertY) By.Y=-By.Y;
	}
	if (By.SizeSquared()>.0004) Rests=0; else Rests+=Dt;
	FVector Here=Set->GetActorLocation()+WWRoomKit::Ue(WWRoomKit::Seat[0],WWRoomKit::Seat[1],WWRoomKit::Seat[2]);
	FRotator Way(-4,-11,0);
	if (Touched&&Touched->Mesh->IsVisible()&&Touched->Mesh->DoesSocketExist("eyeup"))
	{
		const auto* M=Touched->Mesh.Get();
		Here=M->GetSocketLocation("eye");
		Way=FRotationMatrix::MakeFromXZ(M->GetSocketLocation("eyeto")-Here,M->GetSocketLocation("eyeup")-Here).Rotator();
	}
	Look.X=FMath::Clamp(Look.X+By.X,-100.,100.);
	Look.Y=FMath::Clamp(Look.Y+By.Y,-70.-Way.Pitch,60.-Way.Pitch);
	if (Rests>6) Look=FMath::Vector2DInterpTo(Look,FVector2D::ZeroVector,Dt,1.4f);
	E->SetActorLocationAndRotation(Here,FRotator(Way.Pitch+Look.Y,Way.Yaw+Look.X,Way.Roll*FMath::Max(0.,1-Look.Size()/30)));
}
FString FGXRoom::Where() const {return IsOpen()?FString::Printf(TEXT("room %s: %s at %.1f of %.1f s, looks %.0f %.0f"),On?On->Name:TEXT(""),*Name1,ActAt,ActLong,Look.X,Look.Y):FString();}
