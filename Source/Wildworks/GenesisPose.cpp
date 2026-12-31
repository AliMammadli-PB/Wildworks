#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "WWDiary.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "WWCharacter.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/AudioComponent.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "WWIsland.h"
#include "WWStream.h"
#include "WWTalk.h"
#include "WWGameState.h"
#include "WWResourceNode.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DecalComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMeshActor.h"
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count); // WWCharacter.cpp

enum GXPart {RightHand,LeftHand,RightSleeve,LeftSleeve,Pack,Inspected,Helmet,Torso,LegR,LegL,ShinR,ShinL,BootR,BootL,ArmR,ArmL,Slot0,Sheet=Slot0+12};
// How a tool is held and swung, seen from the eyes: X ahead, Y right, Z up, in cm. Drawn frame by frame outside the engine
// from the glove's own mesh and weights until the grip, the wrists and the edge looked right.
// A hand keeps its hold: its turn about the shaft (RollR, RollL) hardly changes through a blow. It used to go round by up to 145
// degrees, and the forearms were wrung to 170. These were searched for so that no wrist or forearm leaves what a person's can do.
struct FGXKey
{
	float At;            // the part of the blow this stance belongs to; the first and the last are the tool at rest
	float Ease;          // how the stance is reached: 0 smoothly, above 1 speeding up, below 1 slowing down; below 0: goes on at the speed it had and dies away
	FVector Low;         // the lower hand, or the only one
	FVector Shaft,Edge;  // where the shaft points, butt to head, and where the edge or face looks
	float Upper;         // the right hand's place on the shaft, from the butt: it slides up for the wind-up and down with the blow
	float RollR,RollL;   // each hand's turn about the shaft, degrees from the edge's side
};
struct FGXHold
{
	FName Name;
	float Yaw;           // turns the mesh so that its edge looks along the frame's X
	FVector2D Centre;    // the shaft's centre line after that turn
	float Width;         // the shaft's thickness is fitted to the hand
	float Lower;         // the left hand's place on the shaft, from the butt; below zero: a one-handed tool
	float Slant,SlantL;  // the shaft crosses each palm a little aslant, degrees: with too little of it the wrist bends to the little finger to make up for it
	FGXKey Keys[5];
};
struct FGXStance{FVector Low=FVector::ZeroVector;FQuat Frame=FQuat::Identity;float Upper=0,RollR=0,RollL=0;};
namespace
{
	const FGXHold& HoldOf(FName Tool)
	{
		static const FGXHold Table[]={
			// Swung as a woodsman swings (US Forest Service, An Ax to Grind): the left hand stays by the butt, the right one goes up to the
			// head for the wind-up over the right shoulder and slides down to the left with the blow, which comes from above to the left.
            {"Axe",-90,{-4.41,-.036},1.02f,8,10,15,{
				{0,   0,    {48,-17,-21},{.14,.97,.17}, {.66,-.22,.71}, 36,-8,20},
				{.36f,0,    {49,9,-25},  {-.25,.38,.88},{.91,.31,.27},  41,-10,19},
				{.57f,2.3f, {49,-22,-24},{.60,.57,.57}, {.74,-.66,-.11},19,-9,21},
				{.74f,-2,   {41,-51,-29},{.75,.63,.20}, {.66,-.74,-.12},19,-11,18},
				{1,   0,    {48,-17,-21},{.14,.97,.17}, {.66,-.22,.71}, 36,-8,20}}},
			// Steeply down, to the upper lip of the cut: the head goes up over the brow first.
            {"AxeDown",-90,{-4.41,-.036},1.02f,8,10,15,{
				{0,   0,    {48,-17,-21},{.14,.97,.17}, {.66,-.22,.71}, 36,-8,20},
				{.36f,0,   {57,-13,2},{-.50,.70,.51},{.59,-.16,.79},41,-10,21},
				{.57f,2.3f,{55,-22,-33},{.39,.57,.72},{.85,-.52,-.06},19,-7,20},
				{.74f,-2,  {39,-44,-25},{.68,.66,-.31},{.68,-.73,-.05},19,-9,21},
				{1,   0,    {48,-17,-21},{.14,.97,.17}, {.66,-.22,.71}, 36,-8,20}}},
			// Level from the right, as a trunk is cut from the side.
            {"AxeLevel",-90,{-4.41,-.036},1.02f,8,10,15,{
				{0,   0,    {48,-17,-21},{.14,.97,.17}, {.66,-.22,.71}, 36,-8,20},
				{.36f,0,   {49,3,-9},{-.55,.78,.31},{.83,.47,.31},41,-11,17},
				{.57f,2.3f,{47,-24,-16},{.57,.77,.29},{.73,-.64,.24},19,-11,22},
				{.74f,-2,  {41,-42,-37},{.45,-.29,.84},{.43,-.76,-.49},19,-11,18},
				{1,   0,    {48,-17,-21},{.14,.97,.17}, {.66,-.22,.71}, 36,-8,20}}},
			// Drawn back low by the right hip and up to the left, to the lower lip.
            {"AxeUp",-90,{-4.41,-.036},1.02f,8,10,15,{
				{0,   0,    {48,-17,-21},{.14,.97,.17}, {.66,-.22,.71}, 36,-8,20},
				{.36f,0,   {42,-6,-24},{-.12,.99,.05},{.99,.11,.07},41,-7,19},
				{.57f,2.3f,{44,-28,-6},{.62,.78,.02},{.68,-.55,.48},19,-8,19},
				{.74f,-2,  {41,-42,-35},{.18,-.20,.96},{.37,-.89,-.26},19,-9,18},
				{1,   0,    {48,-17,-21},{.14,.97,.17}, {.66,-.22,.71}, 36,-8,20}}},
            // Met by nothing at eye level the pick goes on down, to a low rock before the feet.
			{"Pick",0,{-1.177,-.88},.50f,-1,12,12,{
				{0,   0,    {40,21,-18}, {.12,.10,.99}, {.72,-.69,-.02},66,26,0},
				{.44f,0,    {31,29,5},   {-.55,.30,.78},{.80,-.10,.60}, 66,25,0},
				{.57f,2.2f, {57,16,-24}, {.50,-.30,.82},{.77,-.29,-.57},66,20,0},
				{.72f,.7f,  {44,27,-64}, {.65,-.74,.16},{.29,.05,-.96}, 66,29,0},
				{1,   0,    {40,21,-18}, {.12,.10,.99}, {.72,-.69,-.02},66,26,0}}},
			{"Hammer",-90,{.8,.35},1,-1,8,8,{
				{0,   0,    {43,19,-16}, {.12,-.36,.92},{.99,-.03,-.14},0,27,0},
				{.34f,0,    {37,23,-11}, {-.44,-.02,.90},{.88,-.19,.43},0,27,0},
				{.57f,1.7f, {50,24,-19}, {.30,-.79,.54},{.68,-.21,-.70},0,35,0},
				{.70f,.5f,  {51,22,-21}, {.18,-.82,.54},{.74,-.25,-.62},0,29,0},
				{1,   0,    {43,19,-16}, {.12,-.36,.92},{.99,-.03,-.14},0,27,0}}}};
		for(const FGXHold& H:Table)if(H.Name==Tool)return H;
		return Table[0];
	}
	// The axe is not swung twice running the same way. All of them begin and end at the same rest and meet the wood at the same moment.
	const FName AxeWays[]={"Axe","AxeDown","AxeLevel","AxeUp"};
	FGXStance GXBlend(const FGXStance& A,const FGXStance& B,float W)
	{
		return {FMath::Lerp(A.Low,B.Low,double(W)),FQuat::Slerp(A.Frame,B.Frame,W),FMath::Lerp(A.Upper,B.Upper,W),FMath::Lerp(A.RollR,B.RollR,W),FMath::Lerp(A.RollL,B.RollL,W)};
	}
	FGXStance StanceAt(const FGXHold& H,float Progress)
	{
		auto Of=[](const FGXKey& K){return FGXStance{K.Low,FRotationMatrix::MakeFromZX(K.Shaft,K.Edge).ToQuat(),K.Upper,K.RollR,K.RollL};};
		int I=1;while(I<4&&Progress>H.Keys[I].At)I++;
		const FGXKey &From=H.Keys[I-1],&To=H.Keys[I];
		const float T=FMath::Clamp((Progress-From.At)/(To.At-From.At),0.f,1.f);
		const float Go=To.Ease<0?1-FMath::Pow(1-T,-To.Ease):To.Ease>0?FMath::Pow(T,To.Ease):FMath::SmoothStep(0.f,1.f,T);
		FGXStance Now=GXBlend(Of(From),Of(To),Go);
		// A long tool with its weight at the far end: the hands go first, and the head comes after them like a whip.
		if(H.Lower>=0&&I<3)Now.Frame=GXBlend(Of(From),Of(To),I==1?FMath::SmoothStep(0.f,1.f,FMath::Pow(T,1.25f)):FMath::Pow(T,To.Ease+.7f)).Frame;
		return Now;
	}
	// The body behind a blow of the axe, as the eyes feel it: it winds up back to the right, drives forward and down to the left,
	// and the stop in the wood goes through it. Turn is pitch, yaw and roll in degrees, Move is cm in the view.
	void BodyBehind(int32 Way,float Progress,float Since,FVector& Turn,FVector& Move)
	{
		static const FVector Turns[]={{1,1,1},{2,.45,.6},{.2,1.4,.9},{-.9,1.2,-.7}},Moves[]={{1,1,1},{1,.5,1.7},{1,1.4,.2},{1,1.2,-1}}; // each of AxeWays leans its own way
		const float Wind=FMath::SmoothStep(.02f,.34f,Progress)*(1-FMath::SmoothStep(.38f,.55f,Progress));
		const float Drive=FMath::SmoothStep(.40f,.57f,Progress)*(1-FMath::SmoothStep(.62f,1.f,Progress));
		Turn=(FVector(1.,1.8,1.2)*Wind-FVector(1.6,2.,1.8)*Drive)*Turns[Way];
		Move=(FVector(-3,1.5,1)*Wind+FVector(4,-2,-2)*Drive)*Moves[Way];
		if(Since<0)return;
		const float Rings=1.6f*FMath::Exp(-16*Since)*FMath::Sin(26*Since); // one short jolt, and still again
		Turn+=FVector(-.7,.5,1.1)*Rings;
		Move+=FVector(-1.6,0,-.6)*Rings;
	}
}
void UGenesisSession::NextAxeWay()
{
	static const int32 Asked=[]{int32 V=-1;FParse::Value(FCommandLine::Get(),TEXT("gxaxeway="),V);return V;}(); // dev: always that one
	if(Asked>=0){AxeWay=Asked%4;return;}
	if(!SwingId){AxeWay=0;return;} // the first is the one everybody expects
	const double Up=C->Camera->GetForwardVector().Z;
	int32 Next=AxeWay;
	for(int32 Try=0;Try<12&&(Next==AxeWay||(Next==1&&Up>.35)||(Next==3&&Up<-.55));Try++)Next=FMath::RandHelper(4); // nobody strikes down over his head or up at his own feet
	AxeWay=Next;
}
FVector UGenesisSession::BladeFlat() const
{
	const FQuat Frame=StanceAt(HoldOf(AxeWays[AxeWay]),.57f).Frame;
	return C->Camera->GetComponentQuat().RotateVector(Frame.GetAxisY());
}
// A tool's model in the frame of its own shaft, where Upper is the place on it that the frame stands at: X where the edge looks, Z to the head.
FVector2D GXAxeSlants(){const FGXHold& Hold=HoldOf("Axe");return FVector2D(Hold.Slant,Hold.SlantL);}
FTransform GXOnShaft(FName Tool,float Upper)
{
	const FGXHold& Hold=HoldOf(Tool);
	return FTransform(FRotator(0,Hold.Yaw,0).Quaternion(),-FVector(Hold.Centre.X*Hold.Width,Hold.Centre.Y*Hold.Width,Upper),FVector(Hold.Width,Hold.Width,1));
}
void UGenesisSession::MakeRig()
{
	C->Camera->SetEnableFirstPersonFieldOfView(true);
	C->Camera->SetFirstPersonFieldOfView(90);
	C->Camera->SetEnableFirstPersonScale(true);
	C->Camera->SetFirstPersonScale(.75f); // keep the elbows ahead of the near clip plane
	C->Arms->SetVisibility(false); C->Arms->SetComponentTickEnabled(false);
	C->GetMesh()->SetOwnerNoSee(true); // the robot mannequin is gone from your own view; the hands are real ones now
	C->GetMesh()->SetCastShadow(false); // unseen, it still threw its arms' shadow on the real hands: jagged black patches on the skin
	C->ToolMesh->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	// First-person parts are drawn scaled towards the camera, but shadows use their unscaled place in the world, so the
	// tool's shadow landed on the hand and forearm as jagged black patches. Nothing held in the hands casts a shadow.
	C->ToolMesh->SetCastShadow(false);
	auto Part=[&](FName K){
		auto* M=NewObject<UStaticMeshComponent>(C);
		M->SetupAttachment(C->Camera);
		M->SetStaticMesh(Model(K));
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetOnlyOwnerSee(true);
		M->SetCastShadow(false);
		M->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		M->SetVisibility(false);
		M->RegisterComponent();
		ViewParts.Add(M);
	};
	for(const char* K:{"Open","Open","Forearm","Forearm","Pack","Stone","Helmet","Suit","Leg","Leg","Shin","Shin","Boot","Boot","Sleeve","Sleeve"})Part(FName(K));
	for(int I=0;I<12;I++)Part("Stone");
	// Sleeves of the same hide as the gloves, darker: bare forearms ended in a hard line at the glove's edge.
	if(auto* Hide=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/Field/M_Hide.M_Hide")))
	{
		auto* Sleeve=UMaterialInstanceDynamic::Create(Hide,C);
		Sleeve->SetVectorParameterValue("Tint",FLinearColor(.06f,.065f,.07f)); // a dark work jacket's cuff
		for(int I:{RightSleeve,LeftSleeve})ViewParts[I]->SetMaterial(0,Sleeve);
		// Black leather work gloves: the same hide as before, tinted. (The red pair read as boxing gloves.)
		auto* Glove=UMaterialInstanceDynamic::Create(Hide,C);
		Glove->SetVectorParameterValue("Tint",FLinearColor(.21f,.19f,.16f));
		for(int I:{RightHand,LeftHand})ViewParts[I]->SetMaterial(0,Glove);
	}
	// The gloves are one skinned mesh each, with three bones a finger (Art/blender/gloves.py), drawn in place of the
	// static hand. Without the asset the two static poses stay.
	MakeBody();
	if(Body)for(int Side=0;Side<2;Side++)ViewParts[Side]->SetStaticMesh(nullptr); // the grips stay, as what the arms reach for and the tool hangs on
	const TCHAR* GlovePath=Body?TEXT("/Game/Genesis/Field/Rig/FieldHand.FieldHand"):TEXT("/Game/Genesis/Hands/Rig/GX_Hand.GX_Hand");
	auto* Skin=bOwnHands||FParse::Param(FCommandLine::Get(),TEXT("wwmannequin"))?nullptr:LoadObject<USkeletalMesh>(nullptr,GlovePath);
	if(Skin)
		for(int Side=0;Side<2;Side++)
		{
			auto* F=NewObject<UPoseableMeshComponent>(C);
			F->SetupAttachment(ViewParts[Side]);
			// Keep the tool pivot right-handed. Mirror only the glove mesh.
			if(Body)F->SetRelativeScale3D(FVector(1,Side?1:-1,1));
			F->SetSkinnedAssetAndUpdate(Skin);
			F->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			F->SetOnlyOwnerSee(true);
			F->SetCastShadow(false);
			F->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			F->SetVisibility(false);
			F->RegisterComponent();
			F->SetMaterial(0,ViewParts[Side]->GetMaterial(0));
			ViewParts[Side]->SetStaticMesh(nullptr);
			Fingers[Side]=F;
		}
	Part("Cube"); // the craft window's dark background, behind the item models; unlit, or daylight turns it beige
	ViewParts[Sheet]->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineDebugMaterials/BlackUnlitMaterial.BlackUnlitMaterial")));
	// The tool is placed in the view itself, and the hands on its shaft, so no hand's turn can carry the tool with it.
	C->ToolMesh->AttachToComponent(C->Camera,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	// Rain and snow are drawn on a small ball round the eye (Tools/rain_fx.py); where drops meet the ground they leave a ring.
	Veil=NewObject<UStaticMeshComponent>(C);
	Veil->SetupAttachment(C->Camera);
	Veil->SetUsingAbsoluteRotation(true);
	Veil->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Veil->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	Veil->SetRelativeScale3D(FVector(.6));
	Veil->SetCastShadow(false);
	Veil->bVisibleInRayTracing=false;
	Veil->TranslucencySortPriority=50;
	if(auto* Look=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Rain.M_Rain")))Veil->SetMaterial(0,VeilLook=UMaterialInstanceDynamic::Create(Look,C));
	Veil->RegisterComponent();
	Veil->SetVisibility(false);
	Rings=NewObject<UInstancedStaticMeshComponent>(C->GetWorld()->SpawnActor<AActor>());
	Rings->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rings->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));
	Rings->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Splash.M_Splash")));
	Rings->SetCastShadow(false);
	Rings->bVisibleInRayTracing=false;
	Rings->NumCustomDataFloats=1;
	Rings->RegisterComponent();
	RingAge.Init(9,190);
	for(int32 I=0;I<RingAge.Num();I++)Rings->AddInstance(FTransform(FQuat::Identity,FVector::ZeroVector,FVector::ZeroVector),true);
	Rings->SetVisibility(false);
	// and throw up a few drops, on a card that stands on its edge and faces the eye
	auto* Card=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/SM_RainCard.SM_RainCard"));
	Crowns=NewObject<UInstancedStaticMeshComponent>(Rings->GetOwner());
	Crowns->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Crowns->SetStaticMesh(Card);
	Crowns->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_SplashDrops.M_SplashDrops")));
	Crowns->SetCastShadow(false);
	Crowns->bVisibleInRayTracing=false;
	Crowns->NumCustomDataFloats=2;
	Crowns->RegisterComponent();
	for(int32 I=0;I<RingAge.Num();I++){Crowns->AddInstance(FTransform(FQuat::Identity,FVector::ZeroVector,FVector::ZeroVector),true);Crowns->SetCustomDataValue(I,1,Random.FRand(),false);}
	Crowns->SetVisibility(false);
	// What stands in the rain is wet: one decal darkens it and makes it shine, one has the drops on it and the threads that run down.
	for(int32 I=0;I<2;I++)
	{
		auto* Look=LoadObject<UMaterialInterface>(nullptr,I?TEXT("/Game/Genesis/M_WetRuns.M_WetRuns"):TEXT("/Game/Genesis/M_WetSkin.M_WetSkin"));
		if(!Look)continue;
		auto* Over=NewObject<UDecalComponent>(C);
		Over->SetupAttachment(C->GetRootComponent());
		Over->SetUsingAbsoluteRotation(true);
		Over->SetRelativeRotation(FRotator(-90,0,0));
		Over->DecalSize=FVector(1800,4000,4000);
		Over->SortOrder=I;
		Soaks[I]=UMaterialInstanceDynamic::Create(Look,C);
		Over->SetDecalMaterial(Soaks[I]);
		Over->RegisterComponent();
		Over->SetVisibility(false);
		SoakOver[I]=Over;
	}
	if(auto* Look=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Bolt.M_Bolt"));Look&&Card)
	{
		Stroke=NewObject<UStaticMeshComponent>(Rings->GetOwner());
		Stroke->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Stroke->SetStaticMesh(Card);
		Stroke->SetMaterial(0,StrokeLook=UMaterialInstanceDynamic::Create(Look,C));
		Stroke->SetCastShadow(false);
		Stroke->bVisibleInRayTracing=false;
		Stroke->RegisterComponent();
		Stroke->SetVisibility(false);
	}
	Skies=LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Genesis/MPC_Weather.MPC_Weather"));
}
// Where the ladder wants hands and feet (GenesisLadder.cpp), as the eyes have it. Whoever lets go keeps the last place for a moment, so that nothing jumps.
void UGenesisSession::RungTick(float Dt)
{
	FVector At=FVector::ZeroVector,Along=FVector::UpVector;float Off1=0;
	const bool bOn=Climbing();
	if(bOn&&LadderLimb(2,At,Along,Off1)>0)RungAhead=(Along^FVector::UpVector).GetSafeNormal();
	const FTransform Eyes=C->Camera->GetComponentTransform();
	for(int Limb=0;Limb<4;Limb++)
	{
		const float On=bOn?LadderLimb(Limb,At,Along,Off1):0.f;
		if(On<=0){RungUp[Limb]=bOn?0.f:FMath::Max(0.f,RungUp[Limb]-Dt/.22f);continue;}
		const bool bNew=RungUp[Limb]<=0;
		RungUp[Limb]=On;RungLift[Limb]=Off1;RungAt[Limb]=LadderEye(At);
		if(Limb>1)continue;
		// Over a rung the palm looks down and away and the thumb inwards; round a stile the thumb stands up.
		const bool bStile=FMath::Abs(Along.Z)>.5;
		const FVector Thumb=bStile?FVector::UpVector:Along*(Limb?1:-1);
		RungThumb[Limb]=bNew?Thumb:FMath::VInterpTo(RungThumb[Limb],Thumb,Dt,14).GetSafeNormal();
		const FVector Fingers1=RungAhead+FVector(0,0,(bStile?.25:.6)+.25*Off1);
		RungTurn[Limb]=FRotationMatrix::MakeFromZX(Eyes.InverseTransformVectorNoScale(RungThumb[Limb]),Eyes.InverseTransformVectorNoScale(Fingers1)).ToQuat();
	}
}

void UGenesisSession::ShowPart(int32 I,bool Visible)
{
	if(ViewParts[I]->IsVisible()!=Visible)ViewParts[I]->SetVisibility(Visible);
	if(I<2&&Fingers[I]&&Fingers[I]->IsVisible()!=Visible)Fingers[I]->SetVisibility(Visible);
}
void UGenesisSession::PosePart(int32 I,FVector P,FQuat Q,FVector Size)
{
	ShowPart(I,true);
	ViewParts[I]->SetRelativeTransform(FTransform(Q,P,Size));
}
// He comes to: up from the ground in ten seconds, or out of a bed. Afterwards the eye only breathes.
void UGenesisSession::IntroTick(float Dt,float Breath)
{
	if(Intro>0)
	{
		Intro=FMath::Max(0.f,Intro-Dt);
		const float Up=FMath::SmoothStep(1.3f,8.1f,10-Intro);
		if(bLying)
		{
			const float Was=StandUp-Intro-Dt,Now=StandUp-Intro;
			Lie(Now);
			if(Was<4.95f&&Now>=4.95f&&Signal->Fallen())C->Sound(C->PickSounds,.7f); // the eyes have left it by then: his hand has it
			if(Now>5.3f)Signal->LieBy(false);else if(Signal->Fallen())Signal->LieBy(true,.22f); // its lamp goes on beating
		}
		else {
		C->Camera->SetRelativeLocation({12*FMath::Sin(Up*PI),0,-58+122*Up+Breath});
		C->Camera->SetRelativeRotation(FRotator(-25*(1-Up)-24*FMath::Sin(Up*PI),-20*(1-Up),-62*(1-Up)));
		}
		if(Intro<=0)
		{
			bLying=false;
			S->Awakened=true;
			C->Camera->bUsePawnControlRotation=true;
			C->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
			C->Camera->SetRelativeRotation(FRotator::ZeroRotator);
			Save();
		}
	}
	else C->Camera->AddLocalOffset(FVector(0,0,Breath*.28f));
}
// A hand in the water, at the edge of a bank, or on a wall that he climbs.
void UGenesisSession::PaddleHand(int32 Side,FVector& P,FVector& Way1,FVector& Thumb,float T,float Going)
{
	static const FVector At[]={{26,7,-17},{45,6,-12},{60,10,-10},{52,32,-14},{35,44,-20},{21,27,-26}},Fingers1[]={{1,-.15,.1},{1,0,0},{1,.2,-.05},{.7,.6,-.4},{.3,.5,-.8},{.6,-.15,-.6}};
	const float X=SwimBeat*6;const int I=int(X)%6;const float F=FMath::Frac(X);
	auto Bend=[&](const FVector* K){return FMath::CubicInterp(K[I],(K[(I+1)%6]-K[(I+5)%6])*.5,K[(I+1)%6],(K[(I+2)%6]-K[I])*.5,F);};
	const FVector Still(37+4*FMath::Cos(T*2.1f),27+8*FMath::Sin(T*2.1f),-18+1.5*FMath::Sin(T*4.2f));
	P=FMath::Lerp(Still,Bend(At),Going);Way1=FMath::Lerp(FVector(.9,.35*FMath::Cos(T*2.1f),-.25),Bend(Fingers1),Going);Thumb=FVector(.1,-1,.25*FMath::Cos(T*2.1f)*(1-Going));
	if(C->Haul>0)
	{
		const float On=FMath::SmoothStep(0.f,.18f,C->Haul),Push=FMath::SmoothStep(.15f,.8f,C->Haul);
		P=FMath::Lerp(P,FVector(40-12*Push,18+4*Push,-9-38*Push),On);Way1=FMath::Lerp(Way1,FVector(1,-.25,-.1),On);Thumb=FVector(0,-1,0);
	}
	else if(C->Scaling>0) // up earth or rock, one hand after the other: it takes hold over his head, draws down to the ribs, and goes up again a little off the wall
	{
		const float Beat1=FMath::Frac(C->ScaleBeat+(Side?.5f:0.f)),Down1=Beat1<.6f?FMath::SmoothStep(0.f,.6f,Beat1):1-FMath::SmoothStep(.6f,1.f,Beat1);
		P=FMath::Lerp(FVector(47,16,12),FVector(35,19,-25),Down1);
		if(Beat1>.6f)P.X-=8*FMath::Sin(PI*(Beat1-.6f)/.4f);
		Way1=FMath::Lerp(FVector(.45,-.12,.88),FVector(.88,-.12,.45),Down1);Thumb=FVector(0,-1,0);
	}
	if(Side){P.Y=-P.Y;Way1.Y=-Way1.Y;Thumb.Y=-Thumb.Y;}
}
// How empty hands hang, and what they find to do.
void UGenesisSession::HabitTick(float Dt,bool Idle1)
{
	if((LollIn-=Dt)<=0)
	{
		LollIn=FMath::FRandRange(3.5f,7.f);
		for(int I=0;I<2;I++){LollTo[I]=FVector(FMath::FRandRange(-4.f,3.f),FMath::FRandRange(-2.5f,3.f),FMath::FRandRange(-6.5f,2.f));LollTurn[I].X=FMath::FRandRange(-.35f,.6f);LollTurn[I].Y=FMath::FRandRange(-.17f,.3f);} // where, how far the palm turns down, how far the fingers close
	}
	for(int I=0;I<2;I++){Loll[I]=FMath::VInterpTo(Loll[I],LollTo[I],Dt,1.6f);LollNow[I]=FMath::Vector2DInterpTo(LollNow[I],LollTurn[I],Dt,1.6f);}
	static const int32 Shown1=[]{int32 V=-1;FParse::Value(FCommandLine::Get(),TEXT("gxhabit="),V);return V;}(); // dev: that one over and over
	if(Habit<0)
	{
		HabitIn=Idle1?HabitIn-Dt:FMath::Max(HabitIn,FMath::FRandRange(12.f,20.f));
		if(Shown1>=0&&Idle1)HabitIn=FMath::Min(HabitIn,.6f);
		if(HabitIn<=0)
		{
			// Wet hands are shaken, cold ones breathed on; else they are rubbed, looked at, a fist is pressed into the palm, or the fingers are stretched.
			int32 Next=Shown1>=0?FMath::Min(Shown1,6):Soaked>.25f&&HabitWas!=3?3:(Cold>.25f||S->Warmth<70)&&HabitWas!=4?4:FMath::RandHelper(4);
			if(Shown1<0&&Next==HabitWas)Next=(Next+1)%3; // never the same twice running
			else if(Shown1<0&&Next==3&&Soaked<=.25f)Next=5;
			Habit=HabitWas=Next;HabitAt=0;HabitIn=FMath::FRandRange(22.f,45.f);
			if(Next==0||Next==2||Next==5)Clatter(TEXT("hands_rub"),3,nullptr,0,C->Camera->GetComponentLocation()+C->Camera->GetForwardVector()*35-FVector(0,0,15),Next?.14f:.3f,Next?.85f:1.f,false);
		}
	}
	static const float HabitLong[]={3.f,3.8f,2.4f,1.5f,3.4f,2.8f,3.2f};
	if(Habit>=0){HabitAt+=Dt;if(HabitAt>HabitLong[Habit]||!Idle1)HabitOut=Habit,Habit=-1;}
	HabitUp=FMath::FInterpTo(HabitUp,Habit>=0?1.f:0.f,Dt,Habit>=0?4.5f:Idle1?4.f:12.f);
}
// A hand that hangs beside the body.
void UGenesisSession::DangleHand(int32 Side,FVector& P,FQuat& Q,float T,float Exert,const FQuat& Eye1)
{
	const float Sign=Side?-1.f:1.f,Fore=FMath::Sin(C->Stride+(Side?PI:0.f)),Calm1=FMath::Sin(T*2.1f+.9f*Side),Going1=Stride1*(1-Run);
	// The upper arm from straight down, and how far the elbow is bent, in degrees.
	const float Upper1=FMath::DegreesToRadians(-5+Calm1+(1+12*Fore)*Going1+(6+25*Fore)*Run+3*Squat);
	const float Whole1=Upper1+FMath::DegreesToRadians(14+1.6f*Calm1+(5+6*Fore)*Going1+(76+10*Fore)*Run+16*Squat);
	// Match the body root offset (-24 cm) at rest. Leave room for the knees when crouched.
        const FVector Joint1=FVector(-26+10*Run-3*Squat,Sign*(32+2*Run+6*Squat),-22)+29*FVector(FMath::Sin(Upper1),0,-FMath::Cos(Upper1));
	const FVector Down1=FVector(FMath::Sin(Whole1),-Sign*(.05f+(.24f+.08f*Fore)*Run+.1f*Squat),-FMath::Cos(Whole1)).GetSafeNormal();
	const FVector Front1(FMath::Cos(Whole1),-Sign*(.45f-.15f*Run+.4f*LollNow[Side].X),FMath::Sin(Whole1)); // the thumb forward, the palm to the thigh
	const FVector At1=Joint1+34*Down1+FVector(.4f*Loll[Side].X,.4f*Sign*Loll[Side].Y,.35f*Calm1+Exert*FMath::Sin(T*4.2f+Side))+FVector(0,-Lag.Y*3.2f,-Lag.Z*5.5f);
	P=Eye1.UnrotateVector(At1);
	Q=Eye1.Inverse()*FRotationMatrix::MakeFromXZ(Down1,Front1).ToQuat();
}
// What an idle hand does just now: which way the fingers and the thumb point, and how far it is closed.
void UGenesisSession::FidgetHand(int32 Side,FVector& P,FVector& Way1,FVector& Thumb,float& Close,int32 Doing1)
{
	const float A=HabitAt;const int Sign=Side?-1:1;
	auto Beat=[&](float From,float To){return FMath::SmoothStep(From,To,A);};
	if(Doing1==0) // rubbed against each other, first long, then short
	{
		const float Go=FMath::Sin(A*(A<1.6f?9.f:15.f))*(A<1.6f?3.2f:1.6f);
		P={34+Go*Sign,Sign*2.4,-14+.6*FMath::Abs(Go)};Way1={.86,-Sign*.12,.42};Thumb={-.35,-Sign*.15,.9};Close=.1f;
	}
	else if(Doing1==1) // one hand is held up, opened and closed, and turned over; the other hangs
	{
		const float Over=PI*Beat(1.7f,2.4f);
		P={33,7,-9.5};Way1={.32,-.3,.88};Thumb={-.35*FMath::Sin(Over),FMath::Cos(Over),.1};Close=.12f+.6f*FMath::Square(FMath::Sin(FMath::Clamp(A-.4f,0.f,1.3f)/1.3f*2*PI))*(A<1.7f?1:0);
	}
	else if(Doing1==2) // a fist pressed into the palm, twice
	{
		const float Press=FMath::Square(FMath::Sin(FMath::Clamp(A-.3f,0.f,1.7f)/1.7f*2*PI));
		if(Side){P=FVector(35,-3.5+1.2*Press,-13);Way1={.45,.72,.5};Thumb={-.5,-.2,.85};Close=.22f+.25f*Press;}
		else{P=FVector(33.5,7.5-3.2*Press,-13);Way1={.5,-.85,.12};Thumb={-.2,0,1};Close=1;}
	}
	else if(Doing1==3) // shaken dry
	{
		const float Flick=FMath::Sin(A*22+Side*.7f)*FMath::Max(0.f,1-A/1.4f);
		P=FVector(38+1.5*Flick,Sign*16,-15+4.2*Flick);Way1=FVector(.85,-Sign*.1,-.35-.75*Flick);Thumb={.1,-Sign*.8,.5};Close=.22f+.12f*Flick;
	}
	else if(Doing1==4) // breathed into
	{
		const float Puff=.5f+.5f*FMath::Sin(A*2.6f);
		P=FVector(22-1.5*Puff,Sign*(4.6-.5*Puff),-10.5+Puff);Way1={.5,-Sign*.42,.75};Thumb={-.85,-Sign*.1,.45};Close=.42f+.1f*Puff;
	}
	else if(Doing1==6) // a yawn: the back of the right hand before the mouth
	{
		P=FVector(23,5,-10.5+.6*FMath::Sin(A*2));Way1={.15,-.8,.55};Thumb={-.6,.1,.75};Close=.3f;
	}
	else // the fingers are locked and stretched out in front, palms away
	{
		const float Out1=Beat(.3f,1.2f)*(1-Beat(1.9f,2.6f));
		P=FVector(31+17*Out1,Sign*(5.5-1.5*Out1),-13+5*Out1);Way1=FVector(.42-.3*Out1,-Sign*.75,.4+.2*Out1);Thumb=FMath::Lerp(FVector(-.4,-Sign*.2,.9),FVector(.1,-Sign*.6,-.75),Out1);Close=.3f-.25f*Out1;
	}
}
// Whoever stands about with a tool.
void UGenesisSession::ToyTick(float Dt,FGXStance& Stance)
{
	// Whoever stands about with a tool looks it over, weighs it, or lets it sink (RestTick). The hands are on its shaft and go with it.
	const bool bIdle2=Pending.IsNone()&&AfkFor>6;
	static const float ToyLong[]={5.f,2.2f,7.f};
	if(bToy){ToyAt+=Dt;if(!bIdle2||ToyAt>ToyLong[Toy]){bToy=false;ToyIn=FMath::FRandRange(4.f,10.f);}}
	else if(bIdle2&&ToyUp<.02f&&(ToyIn-=Dt)<=0)
	{
		bToy=true;ToyAt=0;Toy=(Toy+1+FMath::RandHelper(2))%3;
		if(Toy<2)Clatter(TEXT("tool_touch"),4,nullptr,0,C->Camera->GetComponentLocation()+C->Camera->GetForwardVector()*35-FVector(0,0,15),.3f,1.f,false);
	}
	ToyUp=FMath::FInterpTo(ToyUp,bToy?1.f:0.f,Dt,bToy?2.6f:Pending.IsNone()&&AfkFor>0?3.f:18.f); // gone at once when he has something to do
	if(ToyUp>.001f)
	{
		if(Toy==0){Stance.Low+=FVector(-1.5,-1,3.5)*ToyUp;Stance.Frame=Stance.Frame*FQuat(FVector::UpVector,FMath::DegreesToRadians(26*ToyUp*FMath::Sin(ToyAt*1.7f)));}
		else if(Toy==1)Stance.Low.Z+=4.2f*ToyUp*FMath::Max(0.f,FMath::Sin(ToyAt*5.6f));
		else{Stance.Low+=FVector(-1.5,0,-6.5)*ToyUp;Stance.Frame=FRotator(-9*ToyUp,0,0).Quaternion()*Stance.Frame;}
	}
}
// The weight of the axe.
void UGenesisSession::HeftTick(float Dt,float T,bool bAxe,float Progress,const FGXHold& Hold,FGXStance& Stance)
{
	// The head is the heavy end. It trails whatever the hands and the eyes do, swings a little past and settles, and is never quite still.
	const FQuat Eyes1=C->Camera->GetComponentQuat();
	if(bAxe&&Drawn1>.05f&&Dt<.2f)
	{
		auto Turned=[](const FQuat& Now,const FQuat& Was){FQuat By=Now*Was.Inverse();if(By.W<0)By=FQuat(-By.X,-By.Y,-By.Z,-By.W);return FVector(By.X,By.Y,By.Z)*114.6;}; // degrees
		const double Step1=FMath::Max(.001,double(Dt));
		const FVector ByEyes=Eyes1.UnrotateVector(Turned(Eyes1,HeftSeen))/Step1,ByHands=Turned(Stance.Frame,HeftHeld)/Step1;
		HeftHeld=Stance.Frame;
		FVector Trail=(ByEyes*-.035-ByHands*.010).GetClampedToMaxSize(7.);
		Trail+=FVector(.5*FMath::Sin(T*.83f),1.1*FMath::Sin(T*1.27f)+Lag.Z*4,1.2*FMath::Sin(T*.71f+1)); // the weight wanders in the hands; a fall lifts it, a landing drops it
		for(double Left1=FMath::Min(double(Dt),.1);Left1>0;Left1-=.008)
		{
			const double By=FMath::Min(Left1,.008);
			HeftSpeed+=((Trail-Heft)*170.-HeftSpeed*12.)*By;
			Heft+=HeftSpeed*By;
		}
		const float Free=Pending=="Chop"&&Action>0?1-FMath::SmoothStep(.30f,.48f,Progress)*(1-FMath::SmoothStep(.74f,.96f,Progress)):1.f; // the edge itself goes where it is aimed
		const double Angle1=Heft.Size();
		if(Angle1>1e-3)
		{
			const FQuat Sag(Heft/Angle1,FMath::DegreesToRadians(FMath::Min(Angle1,9.))*Free);
			const FVector Between=Stance.Low+Stance.Frame.GetUpVector()*(.5*(Stance.Upper-Hold.Lower)); // it turns between the two fists, which stay on it
			Stance.Low=Between+Sag.RotateVector(Stance.Low-Between);Stance.Frame=Sag*Stance.Frame;
		}
	}
	else{Heft=HeftSpeed=FVector::ZeroVector;HeftHeld=Stance.Frame;}
	HeftSeen=Eyes1;
}
// The axe on its way into the wood, fast in it, and out again.
void UGenesisSession::AimEdge(bool Carry,const FGXHold& Hold,float Progress,float Back1,float Away,FGXStance& Stance)
{
	// The cutting edge is at the middle of the view, at eye height, at the moment of the hit.
    // Move both grips with the mesh, including the paused frame and recoil.
    if(Carry && S->Held=="Axe" && Pending=="Chop" && C->ToolMesh->DoesSocketExist(TEXT("Blade_Center")))
    {
        const FVector Blade=C->ToolMesh->GetSocketTransform(TEXT("Blade_Center"),RTS_Component).GetLocation();
        const FVector Rotated=FRotator(0,Hold.Yaw,0).RotateVector(Blade);
        const FVector Offset((Rotated.X-Hold.Centre.X)*Hold.Width,(Rotated.Y-Hold.Centre.Y)*Hold.Width,Rotated.Z-Hold.Lower);
        const FVector Tip=Stance.Low+Stance.Frame.RotateVector(Offset);
        const float Pass=Bitten>=0?FMath::Min(BiteAt,Progress):Progress;
        // Only what the edge is off its own way is put right, steps and breath and all. Drawn to the middle itself, it was there before
        // its time and crawled through the very moment of the hit.
        auto EdgeOf=[&](float When){const FGXStance Drawn2=StanceAt(Hold,When);return Drawn2.Low+Drawn2.Frame.RotateVector(Offset);};
        const FVector OffWay=Tip-EdgeOf(Pass)+EdgeOf(.57f);
        const float Center=FMath::SmoothStep(.42f,.57f,Pass)*(1-FMath::SmoothStep(.57f,.74f,Pass))*(Bitten>=0?1-Back1:1.f);
        Stance.Low.Z-=FMath::Clamp(OffWay.Z,-14.,14.)*Center;
        Stance.Low.Y-=FMath::Clamp(OffWay.Y,-12.,12.)*Center;
        if(Bitten>=0)
        {
            // The edge is fast in the wood and the rest of the axe is not: the hands run on a little, the shaft quivers, and then it is
            // worked down to come free. All of it turns about the edge, so both fists go with the shaft.
            const FVector Edge1=Stance.Low+Stance.Frame.RotateVector(Offset);
            const FGXTool& Kind=Tool(S->Held);
            const float Since=Bitten,Loose=1-FMath::SmoothStep(.0f,.45f,Away);
            const float RunOn=7.f*FMath::SmoothStep(0.f,.07f,Since)*(1-FMath::SmoothStep(Kind.Stop,Kind.Stop+.12f,Since));
            const float Quiver=2.4f*FMath::Exp(-11*Since)*FMath::Sin(70*Since);
            const float Work=8.f*FMath::SmoothStep(Kind.Stop,Kind.Stop+Kind.Pull*.85f,Since)*Loose; // the handle is a lever: it is pressed down to break the edge loose
            const FQuat Give1=FQuat(FVector::UpVector,FMath::DegreesToRadians(RunOn+Quiver))*FQuat(FVector::RightVector,FMath::DegreesToRadians(.7f*Quiver-Work));
            Stance.Low=Edge1+Give1.RotateVector(Stance.Low-Edge1);Stance.Frame=Give1*Stance.Frame;
            Stance.Low.X-=5*FMath::Sin(PI*FMath::Clamp(Away*1.6f,0.f,1.f)); // and comes out with a jerk, towards him
        }
    }
}
// Where a blow of the bare hand carries it.
void UGenesisSession::BlowHand(int32 Side,int32 Sign,float Progress,float LookDown,bool Struck,bool Punch,FVector& P,FVector& Palm1,FVector& Thumb1)
{
	if(Struck&&Blow1)
	{
		const float On=FMath::SmoothStep(0.f,.16f,Progress)*(1-FMath::SmoothStep(.62f,1.f,Progress)),Go=FMath::SmoothStep(.1f,.57f,Progress);
		P=FMath::Lerp(P,Blow1==1?FMath::Lerp(FVector(36,Sign*31,-7),FVector(55,-Sign*3,-3+LookDown*6),Go):Blow1==2?FMath::Lerp(FVector(28,Sign*11,-12),FVector(55,Sign*11,-4+LookDown*6),Go):FMath::Lerp(FVector(42,Sign*32,-2),FVector(54,-Sign*15,-6),Go),On);
		Palm1=Blow1==1?FVector(.55+.3*Go,-Sign*.8,.12):Blow1==2?FVector(.3,Sign*.06,.95):FVector(.92,-Sign*.55*Go,.12);Thumb1=Blow1==2?FVector(.1,-Sign,.1):FVector(-.1,0,1);
	}
	else if(Punch)
	{
		// Raise, drive, reach at the gameplay contact, then recover.
            const float Drive=FMath::SmoothStep(.19f,.57f,Progress);
            const float Recover=FMath::SmoothStep(.57f,1.f,Progress);
            const float Strike=Drive*(1-Recover);
            const float Load=FMath::SmoothStep(0.f,.17f,Progress)*(1-FMath::SmoothStep(.17f,.37f,Progress));
            P+=FVector(-4,Sign*1.5,2)*Load;
            P=FMath::Lerp(P,FVector((Side?45:47)-4*LookDown,Sign*(3+3*LookDown),-2-4*LookDown),Strike);
            P+=FVector(0,Sign*2,-3)*(4*Recover*(1-Recover));
        }
}
// Every joint of a glove, as far as the hand is closed.
void UGenesisSession::BendFingers(class UPoseableMeshComponent* F,int32 Side,bool OnShaft,bool Punch)
{
	const auto& Ref=F->GetSkinnedAsset()->GetRefSkeleton();
	static const TCHAR* Finger[]={TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky"),TEXT("thumb")};
	static const float FistBend[]={81,89,55};
	static const float Across[]={14,30,36}; // the thumb closes across the fingers, about the hand's Y (THUMB_BEND in gloves.py)
	// Fit each weighted finger to the 1.5 cm handle. The open glove
	// already curves, so a uniform fist cuts through the wood.
	static const float Bend[][3]={{41,84,24},{49,53,32},{45,40,35},{41,42,50}};
	// Two oval sections measured at 25 and 13.6 cm from the butt.
   // Keep the middle joint clear of the wood, curl the end around the far face.
   static const float AxeBend[2][5][3]={
    {{47,85,31},{52,57,39},{48,46,43},{44,45,51},{16,34,39}},
    {{47,86,32},{53,58,40},{49,47,44},{43,45,51},{19,37,40}}};
   // The pick's and the hammer's round handles, 1.5 cm in radius: each joint closed until its own part of the finger touches.
   static const float RoundBend[5][3]={{18,90,22},{40,58,20},{32,50,28},{32,52,40},{16,34,39}};
   const auto& Close=S->Held=="Axe"?AxeBend[Side]:RoundBend;
   const float GripAlpha=OnShaft?1.f:0.f;
   // The FBX root carries the unit conversion. Apply palm offsets in centimetres.
   const float RootScale=FMath::Max(.01f,float(Ref.GetRefBonePose()[0].GetScale3D().X));
   for(int N=0;N<5;N++)for(int K=0;K<3;K++)
	{
		const int B=F->GetBoneIndex(FName(*FString::Printf(TEXT("%s_%d"),Finger[N],K+1)));
		if(B<0||!F->BoneSpaceTransforms.IsValidIndex(B))continue;
		FQuat Above=FQuat::Identity; // the parent's turn in the hand's frame: each joint is a hinge about the hand's Z
		for(int Up=Ref.GetParentIndex(B);Up>=0;Up=Ref.GetParentIndex(Up))Above=Ref.GetRefBonePose()[Up].GetRotation()*Above;
		const float Late=FMath::Clamp(Curl[Side]*1.25f-.06f*N,0.f,1.f); // the little finger closes last
		// The thumb only closes on a tool: on an empty or running hand it rests along the first finger.
		const FQuat Hinge=N==4?FQuat(Above.UnrotateVector(FVector::RightVector),FMath::DegreesToRadians(FMath::Lerp(Across[K],Close[N][K],GripAlpha)*FMath::Clamp(Curl[Side]*2-1,0.f,1.f)))
			:FQuat(Above.UnrotateVector(FVector::UpVector),FMath::DegreesToRadians(FMath::Lerp(Punch?FistBend[K]:Bend[N][K],Close[N][K],GripAlpha)*Late));
		FTransform LocalBone=Ref.GetRefBonePose()[B];
    // Close the spread at the metacarpals without scaling the cuff.
    if(K==0&&N<4){
     static const float Inward[]={-.54f,-.19f,.76f,1.25f};
     LocalBone.AddToTranslation(Above.UnrotateVector(FVector(0,0,Inward[N]*GripAlpha/RootScale)));
    }
    LocalBone.SetRotation(Hinge*LocalBone.GetRotation());
    F->BoneSpaceTransforms[B]=LocalBone;
	}
	F->MarkRefreshTransformDirty();
}
// The models of the things in the craft window.
void UGenesisSession::BagParts(float T,float Open,bool bDine)
{
	// A point of the craft window (1080-high units) as a place in front of the camera, Depth cm away.
	auto Hang=[&](FVector2D At,float Depth){return FVector(Depth,(At.X/ViewW-.5)*2*Depth,(540-At.Y)*2*Depth/ViewW-50*(1-Open));};
	const auto& Bag=C->Inventory->GetStacks();
	for(int I=0;I<12;I++)
	{
		const int N=BagPage*12+I;
		ShowPart(Slot0+I,false);
		if(Loot||Open<=0||ShowSuit||!Bag.IsValidIndex(N))continue;
		auto* Mesh=Model(Bag[N].Item); if(!Mesh)continue;
		auto Bounds=Mesh->GetBounds();
		float Size=2.3f/FMath::Max(1.,Bounds.BoxExtent.GetMax());
		FQuat Q=FRotator(-9,11,56).Quaternion();
		FVector P=Hang(SlotAt(I),46);
		ViewParts[Slot0+I]->SetStaticMesh(Mesh);
		PosePart(Slot0+I,P-Q.RotateVector(Bounds.Origin*Size),Q,FVector(Size));
	}
	if(!bDine||!bEating||EatFor<=0)ShowPart(Inspected,false); // else it is the food in the hand
	if(!Loot && Open>0 && !ShowSuit)
	{
		// The middle of the craft window: the pack item that was clicked, else what the chosen recipe makes.
		const TArray<int32> Shown=CraftList();
		const FName Item=Bag.IsValidIndex(Selected)?Bag[Selected].Item:Shown.IsValidIndex(Craft)?S->Catalog->Entries[Shown[Craft]].Item:NAME_None;
		if(auto* M=Model(Item))
		{
			auto B=M->GetBounds(); const float Size=4.6f/FMath::Max(1.,B.BoxExtent.GetMax());
			FQuat Q=FRotator(-15,T*32+Spin,16).Quaternion();
			ViewParts[Inspected]->SetStaticMesh(M);
			PosePart(Inspected,Hang(ShowAt(),32)-Q.RotateVector(B.Origin*Size),Q,FVector(Size));
		}
	}
}
// He himself in that window, with what he wears.
void UGenesisSession::GearParts(float T,float Breath)
{
	const bool Avatar=ShowSuit&&C->bPack;
	if(Figure)
	{
		if(Figure->IsVisible()!=Avatar)Figure->SetVisibility(Avatar);
		if(Avatar)PoseFigure(FRotator(0,78+Spin+FMath::Sin(T)*12,0).Quaternion());
	}
	for(int I=Helmet;I<Slot0;I++)ShowPart(I,Avatar&&!Figure);
	if(Avatar&&!Figure)
	{
		const FQuat Q=FRotator(0,168+Spin+FMath::Sin(T)*12,0).Quaternion();
		auto Gear=[&](int I,FVector Offset){PosePart(I,FVector(65,-18,-30)+Q.RotateVector(Offset*.35),Q,FVector(.35));};
		Gear(Torso,{0,0,91+Breath}); Gear(Helmet,{0,0,161+Breath});
		for(int J=0;J<2;J++)
		{
			const double Sign=J?1:-1;
			Gear(LegR+J,{0,Sign*11,49});Gear(ShinR+J,{0,Sign*11,10});
			Gear(BootR+J,{0,Sign*11,0});Gear(ArmR+J,{0,Sign*27,105});
			Gear(J,{0,Sign*26,77});Gear(RightSleeve+J,{0,Sign*28,80});
		}
	}
}
void UGenesisSession::Anim(float Dt)
{
	const FWWStep Timed1(TEXT("hands and body"));
	// The camera takes the player's pitch only when the picture is made, after this, and carries the tool with it; the arms were solved to where it looked a frame ago.
	if(C->Camera->bUsePawnControlRotation)C->Camera->SetWorldRotation(C->GetViewRotation());
	const float T=S->Time;
	const float Speed=FMath::Clamp(float(C->GetVelocity().Size2D())/C->SprintSpeed,0.f,1.f);
	Run=FMath::FInterpTo(Run,FMath::GetMappedRangeValueClamped(FVector2D(C->WalkSpeed+40,C->SprintSpeed-60),FVector2D(0,1),float(C->GetVelocity().Size2D())),Dt,5);
	SwayLate=FMath::Vector2DInterpTo(SwayLate,C->Sway,Dt,9); // exponential easing: the same motion at 30, 60 or 120 frames a second
	const float Exert=1-C->Stamina/100.f;
	const float Breath=FMath::Sin(T*2.1f)*.48f+Exert*FMath::Sin(T*4.2f)+Numb*.13f*FMath::Sin(T*46)*FMath::Max(0.f,FMath::Sin(T*1.7f)); // and the cold shivers in it
	if (BreathLoop){BreathLoop->SetVolumeMultiplier(FMath::Max(.001f,WWFx*(.08f+.6f*Exert+.3f*Speed+(Intro>0?.55f:0))));BreathLoop->SetPitchMultiplier(1+.6f*Exert);}
	IntroTick(Dt,Breath);
	OpenAmount=FMath::FInterpConstantTo(OpenAmount,C->bPack?1.f:0.f,Dt,3);
	const float Open=FMath::SmoothStep(0.f,1.f,OpenAmount);
	Equip=FMath::Max(0.f,Equip-Dt);
	MapTick(Dt);
	NoteTick(Dt);
	SeaTick(Dt);
	RoadTick(Dt);
	MineTick(Dt);
	HouseTick(Dt);
	const float Paper=FMath::SmoothStep(0.f,1.f,MapUp); // both hands hold the map
	const float Leaf=FMath::SmoothStep(0.f,1.f,NoteUp); // or a page
	const float Dial=FMath::SmoothStep(0.f,1.f,Signal->HandUp()),DialR=FMath::SmoothStep(0.f,1.f,Signal->Cranks()); // the radio on the left hand, the right one on its crank
	const bool Carry=!S->Held.IsNone()&&Open<.1f&&!C->bBuild&&Intro<=0&&MapUp<.12f&&NoteUp<.12f&&Dial<.12f&&!bDreams;
	// dev: -gxhold=0.57 holds a strike still at that point of it, for a picture of the pose.
	static float Held=[]{float V=-1;FParse::Value(FCommandLine::Get(),TEXT("gxhold="),V);return V;}();
	MeasureHands(Held);
	static const int32 HeldBlow=[]{int32 V=-1;FParse::Value(FCommandLine::Get(),TEXT("gxblow="),V);return V;}(); // dev: with -gxhold, that blow of the bare hand (Blow1) instead
	static const int32 HeldWay=[]{int32 V=-1;FParse::Value(FCommandLine::Get(),TEXT("gxaxeway="),V);return FMath::Min(V,3);}();
	if(Held>=0&&Intro<=0){if(HeldWay>=0)AxeWay=HeldWay;Pending=HeldBlow<0?"Chop":"Punch";if(HeldBlow>=0){Blow1=HeldBlow;S->Held=NAME_None;}ActionLength=1;Action=FMath::Max(.001f,1-Held);}
	const float Progress=Action>0?1-Action/ActionLength:0;
	const float Reach=FMath::Sin(Progress*PI);
	if(Bitten>=0)Bitten+=Dt;
	const float Rise=Intro>0?FMath::Sin((10-Intro)*PI*.1f):0.f;
	// Cold or wet, standing before a fire with nothing in the hands: they go out to it, and both warm up twice as fast.
	const float LookDown = FMath::SmoothStep(.42f,.88f,float(-C->Camera->GetForwardVector().Z));
	const bool Cosy=LookDown<.25f&&bHearth&&!Carry&&!bEating&&Pending.IsNone()&&Speed<.08f&&Open<=0&&Paper<=0&&Leaf<=0&&Dial<=0&&Intro<=0&&!C->bBuild&&!C->bSwim&&(S->Warmth<92||Soaked>.04f||Cold>.25f||Night())
		&&(C->Camera->GetForwardVector().GetSafeNormal2D()|(HearthAt-C->GetActorLocation()).GetSafeNormal2D())>.7;
	CosyFor=Cosy?CosyFor+Dt:0;
	Warming=FMath::FInterpTo(Warming,CosyFor>1.2f?1.f:0.f,Dt,CosyFor>1.2f?2.6f:8.f);
	// Swimming: the breast stroke, a cycle every two and a half metres; standing in the water they only scull; at a bank they press down on its edge.
	const float Pace1=float(C->bUnder?C->GetVelocity().Size():C->GetVelocity().Size2D()),Going=FMath::Clamp(Pace1/120,0.f,1.f);
	const bool bArms=C->bSwim||C->Haul>0||C->Scaling>0; // also when they pull him up on dry land
	Swum=FMath::FInterpTo(Swum,bArms?1.f:0.f,Dt,C->bSwim?5.f:bArms?11.f:7.f);
	SwimBeat=C->bSwim?FMath::Frac(SwimBeat+Dt*Pace1/250):0;
	auto Paddle=[&](int Side,FVector& P,FVector& Way1,FVector& Thumb){PaddleHand(Side,P,Way1,Thumb,T,Going);};
	// Empty hands are never quite the same twice: how they hang changes every few seconds, and whoever stands still for a while finds something to do with them.
	EatTick(Dt);
	const bool Idle1=LookDown<.25f&&!Carry&&EatUp<.01f&&Pending.IsNone()&&Speed<.12f&&Open<=0&&Paper<=0&&Leaf<=0&&Dial<=0&&Intro<=0&&!C->bBuild&&!C->bSwim&&Warming<.01f&&C->Slide<=0&&C->OnGround>.3f;
	HabitTick(Dt,Idle1);
	const int32 Doing1=Habit>=0?Habit:HabitOut;
	// Nobody carries empty hands before the chest. They hang beside the body, loose and mostly out of view, swing against
	// the legs at a walk, pump at a run, and come up only for something to do; then they sink again.
	FistsUp=Pending=="Punch"?.55f:FMath::Max(0.f,FistsUp-Dt); // between two blows they stay up
	Stride1=FMath::FInterpTo(Stride1,FMath::Clamp(float(C->GetVelocity().Size2D())/C->WalkSpeed,0.f,1.f),Dt,7);
	Squat=FMath::FInterpTo(Squat,C->bDuck||Squats()||C->Slide>0?1.f:0.f,Dt,7);
	const FQuat Eye1=FRotator(C->Camera->GetComponentRotation().Pitch,0,0).Quaternion(); // they hang from the shoulders and do not nod with the head
	auto Dangle=[&](int Side,FVector& P,FQuat& Q){DangleHand(Side,P,Q,T,Exert,Eye1);};
	auto Fidget=[&](int Side,FVector& P,FVector& Way1,FVector& Thumb,float& Close){FidgetHand(Side,P,Way1,Thumb,Close,Doing1);};
	const float Bob=FMath::Cos(C->Stride)*Speed;
	// Arms have weight. They trail the body when it strafes, jumps or lands, and pump with the stride at a run.
	const FVector Local=C->GetActorRotation().UnrotateVector(C->GetVelocity());
	Lag=FMath::VInterpTo(Lag,FVector(0,FMath::Clamp(Local.Y/420,-1.,1.),FMath::Clamp(Local.Z/520,-1.,1.)),Dt,6);
	const float Pump=FMath::Sin(C->Stride)*Speed*Speed;
	const FVector Weight(0,-Lag.Y*3.2f,-Lag.Z*5.5f-3*Speed);
	FVector Hand(41+Reach*6+Pump*4.5f,21+Bob*2.6f-C->Sway.X,-16+Breath-2.6f*FMath::Abs(Bob)+C->Sway.Y);
	Hand+=Weight;
	// At a sprint the arms tuck in a little and pump up and down in turn. (A 4.5 cm drop took the empty hands out of view.)
	const float Swing=FMath::Sin(C->Stride)*2.5f*Run;
	Hand+=FVector(-2,1,-1.5f+Swing)*Run;
	// Turning the head: the hands follow late and lean into the turn, the leading hand first and more.
	const FQuat Look=FRotator(C->Sway.Y*1.3f,-C->Sway.X*1.7f,-C->Sway.X*1.2f).Quaternion();
	const FQuat LookLate=FRotator(SwayLate.Y*.9f,-SwayLate.X*1.2f,-SwayLate.X*.8f).Quaternion();
	Hand.Z-=FMath::Sin(PI*Equip/.32f)*21;
	Hand+=FVector(-3,-2,-1+Rise*11); // empty hands rest in view, not below the screen
	if(Pending=="Build")Hand+=FVector(14,-21,22)*Reach;
	// The tool: at rest across the body, or somewhere along its blow. One that bit goes back out the way it came in,
	// from the very place where it stopped; one that met nothing carries on round.
	const FGXHold& Hold=HoldOf(S->Held=="Axe"?AxeWays[AxeWay]:S->Held);
	Drawn1=Carry?FMath::Min(1.f,Drawn1+Dt/.3f):0.f; // a tool taken into empty hands comes up from below with them
	const bool Two=Hold.Lower>=0;
	FGXStance Stance;
	ArmsOpen=0;
	const bool bAxe=Carry&&S->Held=="Axe";
	// How far a tool that bit is on its way back. The axe stays till it is pulled free and then leaves at once: it used to creep away from
	// a standstill, and for a third of a second nothing moved.
	const float Away=FMath::Clamp((Progress-BiteAt-.05f)/FMath::Max(.05f,.95f-BiteAt),0.f,1.f);
	const float Back1=bAxe?FMath::Lerp(FMath::SmoothStep(0.f,1.f,Away),Away*(2-Away),.5f):FMath::SmoothStep(BiteAt,1.f,Progress);
	if(Carry)
	{
		const bool Blow=Pending=="Chop"&&Action>0;
		Stance=StanceAt(Hold,Blow?Progress:0.f);
		if(Blow)ArmsOpen=FMath::SmoothStep(.46f,.56f,Progress)*(1-FMath::SmoothStep(.72f,.92f,Progress)); // the arms open into the blow
		if(Blow&&Bitten>=0)Stance=GXBlend(StanceAt(Hold,BiteAt),StanceAt(Hold,0),Back1);
		// Steps, breath and turns of the head move the tool as a whole, and hardly at all while it strikes.
		const float Calm=Blow?1-.8f*FMath::SmoothStep(0.f,.2f,Progress)*(1-FMath::SmoothStep(.75f,1.f,Progress)):1.f;
		const FVector Move=Weight+FVector(Pump*3-2*Run,Bob*2-C->Sway.X,Breath-2*FMath::Abs(Bob)+C->Sway.Y+(Swing-1.5f)*Run);
		Stance.Low+=Move*Calm-FVector(0,0,FMath::Sin(PI*Equip/.32f)*21)-FVector(0,0,55*(1-FMath::SmoothStep(0.f,1.f,Drawn1)))+FVector(-2,9,-10)*EatUp; // out of the way while the other hand eats
		const FQuat Gait=FRotator(3.6f*Pump+1.6f*Speed*FMath::Sin(C->Stride-.5f)-6*Run,1.7f*Bob+Lag.Y*3,-1.3f*Bob-Lag.Y*4).Quaternion();
		Stance.Frame=FQuat::Slerp(FQuat::Identity,Look*Gait,Calm)*Stance.Frame;
		// Looking down brings the shoulder up to the hand, and the wrist of the one hand had to bend 26 degrees aside to stay on the handle: it goes out from him and lower instead (measured, Tools/check_hands.py).
		if(!Two&&LookDown>0&&(S->Held=="Pick"||S->Held=="Hammer")){Stance.Low+=FVector(10,2,-6)*LookDown*Calm;Stance.Frame=FRotator(10*LookDown*Calm,0,0).Quaternion()*Stance.Frame;}
		ToyTick(Dt,Stance);
	}
	HeftTick(Dt,T,bAxe,Progress,Hold,Stance);
	AimEdge(Carry,Hold,Progress,Back1,Away,Stance);
    const FVector Along=Stance.Frame.GetUpVector();
	const FVector High=Two?Stance.Low+Along*(Stance.Upper-Hold.Lower):Stance.Low; // the right hand
	// Only the picture moves with the body: the aim, and what the edge meets, are read from the camera itself.
	if(bLeans){C->Camera->ClearAdditiveOffset();bLeans=false;}
	if(bAxe&&Pending=="Chop"&&Action>0&&UWWUserSettings::Get()->bHeadBob)
	{
		FVector Turn1,Move1;BodyBehind(AxeWay,Progress,Bitten,Turn1,Move1);
		C->Camera->AddAdditiveOffset(FTransform(FRotator(Turn1.X,Turn1.Y,Turn1.Z),Move1),0);
		bLeans=true;
	}
	const bool Ready=Body!=nullptr;
	const bool BareRig=Ready&&!Fingers[0];
	C->ToolMesh->SetVisibility(Carry&&!C->bMenu&&!C->bPack&&(!Body||(Intro<=0&&Alive()&&!Body->IsPSOPrecaching()))); // not before the hand that holds it: right after loading the body is not drawn yet
	if(Carry)
	{
		C->ToolMesh->SetStaticMesh(Model(S->Held));
		const FVector Gripped(Hold.Centre.X*Hold.Width,Hold.Centre.Y*Hold.Width,Stance.Upper); // the point of the shaft in the right hand
		C->ToolMesh->SetRelativeTransform(FTransform(Stance.Frame*FRotator(0,Hold.Yaw,0).Quaternion(),High-Stance.Frame.RotateVector(Gripped),FVector(Hold.Width,Hold.Width,1)));
	}
	FTransform Dine;
	const bool bDine=EatUp>.001f&&!C->bPack&&!C->bMenu&&Open<.5f&&PoseMeal(Dine,nullptr); // the left hand eats, whatever the right one holds
	const bool bOneHand=Doing1==1||Doing1==6; // a habit of the right hand alone
	RungTick(Dt);
	FTransform Grips[2];bool Reaching[2]={false,false},Shafted[2]={false,false};
	for(int Side=0;Side<2;Side++)
	{
		const int Sign=Side?-1:1;
		const bool Grab=Pending=="Grab"&&bool(Side)==(Carry||GrabLeft); // a hand with a tool in it keeps it: the other one picks up. Empty ones take turns
		const bool OnShaft=Carry&&(!Side||Two), Holding=OnShaft&&!Grab;
		const bool Visible=!C->bMenu&&Alive()&&!ShowSuit&&!bLying&&(Open<.99f||C->bPack); // the free hand stays in view beside a hammer
		// Only the gloves are drawn, to the end of their cuffs at the wrist: no forearm, no upper arm.
		ShowPart(Side,Visible);ShowPart(RightSleeve+Side,false);
		if (!Visible)continue;
		// The off hand is half a beat behind the leading one and breathes a little apart from it: two arms, not one bar.
		const float BobLeft=FMath::Cos(C->Stride+.7f)*Speed, BreathLeft=FMath::Sin(T*2.1f+.9f)*.48f+Exert*FMath::Sin(T*4.2f+.5f);
		auto P=Side?FVector(37-Pump*4.5f-2*Run,-19+BobLeft*2.6f-SwayLate.X*.6f-Run,-16.5f+BreathLeft-2.6f*FMath::Abs(BobLeft)+SwayLate.Y*.6f+11*Rise-(1.5f+Swing)*Run)+Weight:Hand;
		FQuat Q=FQuat::Identity;
		// How far this hand is up from where it hangs.
		const bool bWanted=Grab||FistsUp>.22f||Intro>0||(Pending=="Build"&&!Side);
		Hoist[Side]=OnShaft?1.f:FMath::FInterpTo(Hoist[Side],bWanted?1.f:0.f,Dt,bWanted?13.f:6.f);
		const float Hoisted=FMath::SmoothStep(0.f,1.f,Hoist[Side]);
		if(!Carry&&Pending.IsNone()&&Intro<=0&&Open<=0)
  {
   const float Rest=1-FMath::Clamp(Speed,0.f,1.f);
   P+=FVector(.6*FMath::Sin(T*1.6+Side),Sign*(1+.55*FMath::Cos(T*1.5+Side)),-3.8+.5*FMath::Sin(T*2.1+Side))*Rest;
   P+=FVector(Loll[Side].X,Sign*Loll[Side].Y,Loll[Side].Z)*(1-.6f*Run);
  }
		FQuat Limp=FQuat::Identity;
		if(!OnShaft)
        {
            FVector Low1;
            Dangle(Side,Low1,Limp);
            // Lower through the same guard used on entry.
            if(!Carry && !Grab && Intro<=0 && (FistsUp>0 || Pending.IsNone()))
            {
                const float Protect=Pending=="Punch" && bool(Side)!=JabLeft ? Reach*Reach:0.f;
                P=FVector((Side?33:28)+Breath*.5-3*Protect,Sign*(18+4*LookDown-2*Protect),
                          -15+Breath+2*Protect+6*LookDown);
            }
            P=FMath::Lerp(Low1,P,Hoisted);
        }
        if(OnShaft)
		{
			P=Side?Stance.Low:High;
			Q=Stance.Frame*FQuat(FVector::UpVector,FMath::DegreesToRadians(Side?Stance.RollL:Stance.RollR))*FRotator(Side?Hold.SlantL:Hold.Slant,0,0).Quaternion();
			if(Side&&UE_LOG_ACTIVE(LogTemp,Verbose)){static double Next=0;const double Now=FPlatformTime::Seconds();if(Now>Next){Next=Now+.5;UE_LOG(LogTemp,Verbose,TEXT("GENESIS grip: left hand %.1f cm from the right, on the shaft %d, blow %.2f"),FVector::Dist(P,High),Holding?1:0,Progress);}}
		}
		if (Open>0&&!OnShaft)
		{
			P=FMath::Lerp(P,FVector(40,Side?-39:6,-14+Reach*4),Open);
			Q=FRotator(0,Side?30:-38,0).Quaternion();
		}
		if (Paper>0&&!OnShaft) P=FMath::Lerp(P,FVector(34,Sign*29.5f,-20.5f)+FVector(0,-C->Sway.X*.35f,C->Sway.Y*.35f+Breath*.7f),Paper*(1-MapNear));
		if (Leaf>0&&!OnShaft) P=FMath::Lerp(P,(NoteId=="chart"?FVector(31,Sign*29.5f,-21.5f):FVector(20.5f,Sign*12.5f,-12.5f))+FVector(0,-C->Sway.X*.35f,C->Sway.Y*.35f+Breath*.7f),Leaf);
		if (Paper>0&&!OnShaft&&MapNear>0) P=FMath::Lerp(P,FVector(26,Sign*34.f,-30),Paper*MapNear); // held near, it hides them
		if (Warming>.001f&&!OnShaft) P=FMath::Lerp(P,FVector(45+.8f*FMath::Sin(T*1.1f+Side),Sign*(11.5f+1.3f*FMath::Sin(T*.8f+2*Side)),-13+.8f*FMath::Sin(T*1.3f+Side)+Breath*.5f),Warming);
		FVector Stretch,Thumb;if (Swum>.001f&&!OnShaft) {FVector In1;Paddle(Side,In1,Stretch,Thumb);P=FMath::Lerp(P,In1+FVector(0,-C->Sway.X*.4f,C->Sway.Y*.4f),Swum);}
		// A blow of the bare hand is not always the same: straight, from the side, an open palm across, or both palms pushing.
		const bool Struck=Pending=="Punch"&&(Blow1==2||bool(Side)==JabLeft),Punch=Struck&&Blow1<2;
		FVector Palm1(0),Thumb1(0);
		BlowHand(Side,Sign,Progress,LookDown,Struck,Punch,P,Palm1,Thumb1);
        const float Extend=Progress<.57f?FMath::SmoothStep(0.f,.57f,Progress):1-FMath::SmoothStep(.57f,1.f,Progress);
  if(Grab)
  {
   const FVector V=C->Camera->GetComponentTransform().InverseTransformPosition(GrabPoint);
   P=FMath::Lerp(P,FVector(3,Sign,-2)+V.GetSafeNormal()*58,Extend);
		}
		const bool Skinned=Ready||Fingers[Side];
		// Fingers close round a tool, half close into a running fist, hang a little bent at rest and open to reach.
		FVector Way2,Thumb2;float Close2=0;const float Busy=OnShaft||Struck||Grab||RungUp[Side]>0||(Side&&bOneHand)?0.f:HabitUp;
		if(Busy>.001f){FVector In2;Fidget(Side,In2,Way2,Thumb2,Close2);P=FMath::Lerp(P,In2+FVector(0,-C->Sway.X*.4f,C->Sway.Y*.4f+Breath*.5f),Busy);}
		const bool Dines=Side&&bDine;
		const bool OnRung=RungUp[Side]>.5f&&!OnShaft;
		const float Tuned=OnShaft||Dines?0.f:Side?Dial:DialR; // this hand is at the radio
		const float TargetCurl=Dines&&EatUp>.3f?1.f:Tuned>.4f?Signal->Closes(Side):OnRung?1-.8f*RungLift[Side]:Busy>.3f?Close2:Struck&&!Punch?.1f:Grab?.88f*FMath::SmoothStep(.35f,.6f,Progress)*(1-FMath::SmoothStep(.8f,1.f,Progress)):(Punch||Holding)?1.f:FMath::Clamp(.27f+.2f*Run+.4f*FMath::Min(1.f,FistsUp)-.16f*Reach*Hoisted-.13f*Warming-.17f*Swum+(.045f*FMath::Sin(T*1.9f+Side)+LollNow[Side].Y*(1-Warming))*(1-Swum),0.f,1.f);
		Curl[Side]=Punch?FMath::Max(Curl[Side],FMath::SmoothStep(0.f,.24f,Progress)):FMath::FInterpTo(Curl[Side],TargetCurl,Dt,Holding||OnRung?20:11);
		if(auto* F=Fingers[Side].Get())
		{
			BendFingers(F,Side,OnShaft,Punch);
		}
		else if(!Ready)ViewParts[Side]->SetStaticMesh(Model(Holding?"Grip":"Open"));
		// An empty hand carries on the line of the forearm that would hold it, from an elbow low beside the body.
		const FVector Elbow(3,Sign*23,-42);
		// The glove model is a left hand: it is the right side that is mirrored (Flip), so each palm faces inwards.
		// Empty hands are carried thumbs up, leaning a little towards each other.
		const int Flip=Ready?1:Fingers[Side]?-Sign:Sign;
		if(Open<=0&&!OnShaft)Q=(Side?LookLate:Look)*FRotationMatrix::MakeFromXZ(P-Elbow,Skinned?FVector(0,(-.4-LollNow[Side].X)*Sign,1):FVector(0,.6*Sign,1)).ToQuat();
		const float Slack=OnShaft?0.f:(1-Hoisted)*(1-Open)*(1-Paper)*(1-Leaf)*(1-Tuned); // 1: it hangs
		if(Slack>.001f)Q=FQuat::Slerp(Q,Limp,Slack);
		Hanging[Side]=Slack*(1-Warming)*(1-Swum)*(1-Busy)*(1-(Dines?EatUp:0.f))*(1-(Grab||Punch?Extend:0.f))*(1-RungUp[Side]);
		// A fist and a hand that holds nothing go on in one line with the forearm (PoseBody); the hook used to land on a wrist folded by fifty degrees.
		InLine1[Side]=OnShaft?0.f:(1-RungUp[Side])*(1-Open)*(1-Paper)*(1-Leaf)*(1-Tuned)*(1-Warming)*(1-Swum)*(1-Busy)*(1-(Dines?EatUp:0.f))*(1-(Grab?Extend:0.f))
			*(1-(Struck&&!Punch?FMath::SmoothStep(0.f,.2f,Progress)*(1-FMath::SmoothStep(.62f,1.f,Progress)):0.f));
		// Palms to the fire, fingers up, the thumbs next to each other.
		if (Warming>.001f&&!OnShaft) Q=FQuat::Slerp(Q,FRotationMatrix::MakeFromXZ(FVector(.55,Sign*(.1+.05*FMath::Sin(T*.8+2*Side)),.83),FVector(0,-Sign,.12)).ToQuat(),Warming);
		if (Swum>.001f&&!OnShaft) Q=FQuat::Slerp(Q,FRotationMatrix::MakeFromXZ(Stretch,Thumb).ToQuat(),Swum);
		if (Busy>.001f) Q=FQuat::Slerp(Q,FRotationMatrix::MakeFromXZ(Way2,Thumb2).ToQuat(),Busy);
		if(Struck&&Blow1) Q=FQuat::Slerp(Q,FRotationMatrix::MakeFromXZ(Palm1,Thumb1).ToQuat(),FMath::SmoothStep(0.f,.2f,Progress)*(1-FMath::SmoothStep(.62f,1.f,Progress)));
		else if(Punch||Grab)
  {
   const FVector Axis=Punch?FVector(1,-Sign*.14,.04):FVector(1,-Sign*.23,.12);
   Q=FQuat::Slerp(Q,FRotationMatrix::MakeFromXZ(Axis,FVector(0,-Sign,Punch?.48:.1)).ToQuat(),Extend);
  }
		if(FTransform Set1;Tuned>.001f&&Signal->Grip(Side,Set1)){P=FMath::Lerp(P,Set1.GetLocation(),Tuned);Q=FQuat::Slerp(Q,Set1.GetRotation(),Tuned);}
		if(Dines){P=FMath::Lerp(P,Dine.GetLocation(),EatUp);Q=FQuat::Slerp(Q,Dine.GetRotation(),EatUp);}
		if(RungUp[Side]>.001f&&!OnShaft)
		{
			const float Rung1=RungUp[Side]*(1-(Dines?EatUp:0.f)); // a hand that eats lets go
			P=FMath::Lerp(P,RungAt[Side],Rung1);Q=FQuat::Slerp(Q,RungTurn[Side],Rung1);
		}
		// A tool put away: the hands leave the place where its shaft was, they do not jump from it.
		if(OnShaft){ShaftP[Side]=P;ShaftQ[Side]=Q;Parted[Side]=1;}
		else if(Parted[Side]>0)
		{
			Parted[Side]=FMath::Max(0.f,Parted[Side]-Dt/.28f);
			const float From1=FMath::SmoothStep(0.f,1.f,Parted[Side]);
			P=FMath::Lerp(P,ShaftP[Side],From1);Q=FQuat::Slerp(Q,ShaftQ[Side],From1);
		}
		PosePart(Side,P,Q,FVector(1,Flip,1));
		Grips[Side]=FTransform(Q,P);Reaching[Side]=BareRig;Shafted[Side]=Holding||OnRung||(Dines&&EatUp>.5f);
	}
	ShowPart(Pack,false);
	ShowPart(Sheet,false);
	if(C->bPack&&!ShowSuit)
	{
		// Exactly behind the window (1700 x 860 of a 1080-high screen, centred), so the world stays in view around it.
		PosePart(Sheet,FVector(90,0,0),FQuat::Identity,FVector(.01,1.8*FMath::Min(1700.f,ViewW-60)/ViewW,1.8*860/ViewW));
		for(int I:{RightHand,LeftHand})ShowPart(I,false); // hands off the window
		Reaching[0]=Reaching[1]=false;
	}
	if(Ready)PoseBody(Dt,Grips,Reaching,Shafted,Intro<=0&&Alive()&&!ShowSuit);
	BagParts(T,Open,bDine);
	if(bDine&&bEating&&EatFor>0)PoseMeal(Dine,ViewParts[Inspected]);
	GearParts(T,Breath);
}
// A roof that nobody built with this game: looked for with five threads straight up, of which three must meet something that is no tree.
bool UGenesisSession::Overhead() const
{
	const FVector Eye=C->Camera->GetComponentLocation();
	if(bTower)if(const FVector In=TowerAt.InverseTransformPosition(Eye);In.Size2D()<300&&In.Z>0&&In.Z<1470)return true; // the lighthouse is open up to the lamp
	FCollisionQueryParams Q(NAME_None,false,C);
	int32 Met=0;
	for(int32 I=0;I<5;I++)
	{
		const FVector From=Eye+(I?FRotator(0,45+90.f*I,0).Vector()*70:FVector::ZeroVector);
		FHitResult H;
		if(I&&C->GetWorld()->LineTraceTestByChannel(Eye,From,ECC_Visibility,Q)){Met++;continue;} // a wall, a bunk: as good as covered on that side
		if(C->GetWorld()->LineTraceSingleByChannel(H,From,From+FVector(0,0,450),ECC_Visibility,Q)&&!Cast<AWWResourceNode>(H.GetActor())&&!Cast<UInstancedStaticMeshComponent>(H.GetComponent()))Met++; // boughs of the planted wood let the rain through
		else if(!I)return false; // open sky over his own head
	}
	return Met>=3;
}
// Hard rain on an open fire: anything solid within four and a half metres over it keeps it off.
void UGenesisSession::RainOnFires(float Dt)
{
	if((FireLook-=Dt)<=0) // hard rain on an open fire: anything solid within four and a half metres over it keeps it off, boughs do not
	{
		FireLook=2;
		for(int32 I=0;I<S->Units.Num();I++)
		{
			auto& U=S->Units[I];
			if(U.Kind!="Campfire")continue;
			FHitResult H;FCollisionQueryParams Q(NAME_None,false,C);
			if(Bodies.IsValidIndex(I))for(const auto& Own:{Bodies[I].Body,Bodies[I].Part,Bodies[I].Light})if(Own.IsValid())Q.AddIgnoredActor(Own.Get());
			const FVector Over1=U.Pos+FVector(0,0,70);
			const bool bRoofed=C->GetWorld()->LineTraceSingleByChannel(H,Over1,Over1+FVector(0,0,380),ECC_Visibility,Q)&&!Cast<AWWResourceNode>(H.GetActor())&&!Cast<UInstancedStaticMeshComponent>(H.GetComponent());
			U.Rained=U.Live&&Wet>.7f&&!bRoofed;
			if(U.Rained&&!S->Seen.Contains("FireRain")&&ToastTime<=0&&FVector::DistSquared(U.Pos,C->GetActorLocation())<1200.*1200){S->Seen.Add("FireRain");Feedback(Tr(TEXT("Güclü yağışda od iki dəfə tez yanır. Üstünü ört"),TEXT("In hard rain a fire burns twice as fast. Put a roof over it"),TEXT("Şiddetli yağmurda ateş iki kat hızlı yanar. Üstünü ört")));}
		}
	}
}
// The name of a ground when he comes to it for the first time.
void UGenesisSession::NewGround(float Dt,int32 GroundNow,float Out,const float* Share)
{
	if(!Title&&Intro<=0)
	{
		// Come to a new ground: its name is shown the first time, once the player has been on it for a moment.
		int32 On=GroundNow;
		if(On<0)for(int32 I=0;I<4;I++)if(Out>.9f&&Share[I]>.75f&&(!AWWIsland::Of(C)||AWWIsland::InVale(C->GetActorLocation())))On=I;
		GroundFor=On==GroundWas?GroundFor+Dt:0;GroundWas=On;
		if(On>=0&&On!=SideAt&&GroundFor>1.5f){SideAt=On;if(!(S->Sides&(1<<On))){S->Sides|=1<<On;SideShow=6;C->Sound(C->UiSelect,.35f);}}
		SideShow-=Dt;
	}
}
// Lightning, and the thunder after it.
void UGenesisSession::LightningTick(float Dt,bool Below1)
{
	// Every rain has its lightning, and every other one is a thunderstorm. The light is there at once, the sound comes at 343 m a second: count, and you know how far.
	if(Cloud>.8f&&!Title&&!bFilm&&(Bolt-=Dt)<=0)
	{
		Bolt=FMath::FRandRange(9.f,32.f)*(Weather==2||(Spell()/5)%2==1?1.f:2.6f);BoltAge=0;
		const float Off=FMath::Lerp(500.f,6000.f,FMath::Pow(FMath::FRand(),.8f)); // metres
		BoltNear=FMath::GetMappedRangeValueClamped(FVector2f(500,6000),FVector2f(1,.16f),Off);
		const float Side=FMath::FRand()<.6f?C->GetControlRotation().Yaw+FMath::FRandRange(-38.f,38.f):FMath::FRandRange(0.f,360.f); // most of them where they can be seen
		const FVector Toward=FRotator(0,Side,0).Vector();
		Rolls.Add({Off/343,Toward*Off});
		if(Stroke) // the stroke itself: eleven hundred metres from the cloud to the ground, unless it stays up in the cloud
		{
			const float Stands=FMath::Min(Off,1800.f)*100,Tall=1100.f*Stands/(Off*100);
			const FVector Eye=C->Camera->GetComponentLocation();
			Stroke->SetWorldTransform(FTransform(FRotator(0,Side+90,0),FVector(Eye.X+Toward.X*Stands,Eye.Y+Toward.Y*Stands,FMath::Min(Eye.Z-.02f*Stands,double(Eye.Z)-400)),FVector(Tall)));
			StrokeLook->SetScalarParameterValue("Seed",FMath::FRandRange(0.f,40.f));
			bStroke=FMath::FRand()<.75f;
		}
	}
	if(BoltAge<.7f)
	{
		BoltAge+=Dt;
		const float Now=BoltAge>=.7f?0.f:BoltAge<.07f?1.f:BoltAge<.13f?.2f:.75f*FMath::Exp(-8*(BoltAge-.13f));
		if(auto* Sky=C->GetWorld()->GetGameState<AWWGameState>())Sky->Flash(BoltNear*Now);
		if(Stroke)
		{
			const bool Lit=bStroke&&Now>.12f&&!Below1;
			if(Stroke->IsVisible()!=Lit)Stroke->SetVisibility(Lit);
			if(Lit)StrokeLook->SetScalarParameterValue("Bright",30*Now);
		}
	}
	for(int32 I=Rolls.Num()-1;I>=0;I--)if((Rolls[I].Key-=Dt)<=0)
	{
		if(Claps.IsEmpty()){Claps=WWLoadSounds(TEXT("thunder_near"),2);Rumbles=WWLoadSounds(TEXT("thunder_far"),3);}
		const float Off=float(Rolls[I].Value.Size());
		const auto& From=Off<1500?Claps:Rumbles;
		if(!From.IsEmpty())WWSay(C,From[FMath::RandHelper(From.Num())],C->GetActorLocation()+Rolls[I].Value.GetSafeNormal()*7000+FVector(0,0,5000),EWWReach::Tree,(Covered?.6f:1.f)*FMath::GetMappedRangeValueClamped(FVector2f(500,6000),FVector2f(1.9f,.7f),Off),FMath::FRandRange(.88f,1.04f));
		Rolls.RemoveAt(I);
	}
}
// How wide the eye opens under a roof, under rain clouds, and before the drawing of a house.
void UGenesisSession::EyeTick(bool Below1)
{
	// By day the eye opens wider under a roof, and a little of the sky is let in through the walls: a room with three windows was
	// black at eleven in the morning. The mine stays dark, and so does the night.
	static const float Wider=[]{float V=2.1f;FParse::Value(FCommandLine::Get(),TEXT("gxeye="),V);return V;}(),Leak=[]{float V=.08f;FParse::Value(FCommandLine::Get(),TEXT("gxleak="),V);return V;}(); // dev: how much of each
	const auto* Sky=C->GetWorld()->GetGameState<AWWGameState>();
	const float Day1=Below1||!Sky?0:Roofed*Sky->Daylight();
	auto& View=C->Camera->PostProcessSettings;
	C->EyeWide=FMath::Max(Wider*Day1,Sky&&!Below1?1.2f*Cloud*Sky->Daylight():0.f); // under rain clouds too: at one in the afternoon a pouring rain was as dark as night
	if(C->EyeFloor>-90)View.AutoExposureMinBrightness=C->EyeFloor-C->EyeWide;
	View.bOverride_LumenSkylightLeaking=Day1>.01f;
	View.LumenSkylightLeaking=Leak*Day1;
	// The look of the day (ww.Look 0 takes it back). Shade can be looked into and leans to the sky's blue, grass is less yellow, and a rainy noon is
	// not as dark as an evening. Night and the mine keep what they had. All of it is in the colour table and the local exposure that are drawn anyway.
	if(View.bOverride_ColorContrast) // WWGameState has set the wood's own picture
	{
		const float Sunlit=Below1||!Sky?0.f:AWWGameState::Look()*Sky->Daylight();
		View.LocalExposureShadowContrastScale=FMath::Lerp(.85f,.74f,Sunlit); // Epic: good values lie between .6 and 1
		View.bOverride_ColorContrastShadows=View.bOverride_ColorGainShadows=View.bOverride_ColorGain=true;
		View.ColorContrastShadows=FVector4(1,1,1,FMath::Lerp(1.f,.94f,Sunlit)); // times the 1.06 of the whole
		View.ColorGainShadows=FVector4(FMath::Lerp(1.f,.97f,Sunlit),1,FMath::Lerp(1.f,1.06f,Sunlit),1);
		View.ColorGain=FVector4(1,1,1,1+.2f*Cloud*Sunlit); // a quarter of a stop
		View.ColorSaturation.Z=FMath::Lerp(1.f,.88f,Sunlit);
	}
	// The drawing of a whole house is as bright as the eye makes it. When it fills the view the eye shuts itself against it, further and further, until the
	// day is black: as long as one stands that near, the eye stays as it was.
	bool bDrawn=false;
	auto Fills=[&](const AActor* A)
	{
		if(bDrawn||!A||A->IsHidden())return;
		const FBox Room=A->GetComponentsBoundingBox(true);
		const double Half=Room.GetExtent().GetMax();
		bDrawn=Half>250&&Room.ComputeSquaredDistanceToPoint(C->Camera->GetComponentLocation())<FMath::Square(Half*1.6);
	};
	Fills(Preview.Get());
	for(const auto& A:SiteBodies)Fills(A.Get());
	View.bOverride_AutoExposureSpeedUp=View.bOverride_AutoExposureSpeedDown=bDrawn;
	View.AutoExposureSpeedUp=View.AutoExposureSpeedDown=.03f;
}
// The wet film over the ground.
void UGenesisSession::SoakTick(bool Below1)
{
	for(int32 I=0;I<2;I++)if(auto* Over=SoakOver[I].Get())
	{
		const bool On=Damp>.02f&&!Below1&&Map!=1;
		if(Over->IsVisible()!=On)
		{
			Over->SetVisibility(On);
			if(On)C->ForEachComponent<UPrimitiveComponent>(false,[](UPrimitiveComponent* Own){Own->SetReceivesDecals(false);}); // the player's own hands have a wetness of their own (Soaked)
		}
		if(!On)continue;
		Soaks[I]->SetScalarParameterValue("Wet",Damp);
		Soaks[I]->SetScalarParameterValue("Roof",Roofed);
		if(I)Soaks[I]->SetScalarParameterValue("Rain",Wet);
	}
}
// What falls: the veil of rain or snow before the eye, and the rings and crowns of drops on the ground.
void UGenesisSession::DropTick(float Dt,float Falls)
{
	const bool Show=Falls>.04f;
	if(Veil->IsVisible()!=(Show&&VeilLook))Veil->SetVisibility(Show&&VeilLook);
	if(Rings->IsVisible()!=(Wet>.2f)){Rings->SetVisibility(Wet>.2f);Crowns->SetVisibility(Wet>.2f);}
	if(!Show)return;
	const FVector Going=C->GetVelocity();
	if(VeilLook)
	{
		const float Angle=FMath::Sin(S->Time*.08f);
		const float Flakes=Flurry/FMath::Max(Flurry+Wet,.01f);
		VeilLook->SetScalarParameterValue("Amount",Falls);
		VeilLook->SetScalarParameterValue("Near",Covered?0:1); // from under a roof only the rain outside is seen
		VeilLook->SetScalarParameterValue("Snow",Flakes);
		const float Fall=FMath::Lerp(950.f,260.f,Flakes); // the wind and the walker's own way lean it
		VeilLook->SetVectorParameterValue("Lean",FLinearColor((Going.X-Gust*135)/Fall,(Going.Y-Angle*80)/Fall,0));
	}
	if(Wet<=.2f)return;
	int32 Looks=12; // of the ground, in one frame
	const FVector Eye=C->Camera->GetComponentLocation();
	for(int32 I=0;I<RingAge.Num();I++)
	{
		RingAge[I]+=Dt/.3f;
		if(RingAge[I]>=1&&Looks-->0)
		{
			const FVector P=C->GetActorLocation()+FRotator(0,C->GetControlRotation().Yaw+Random.FRandRange(-75.f,75.f),0).Vector()*(70+750*FMath::Square(Random.FRand()));
			FHitResult Hit;FCollisionQueryParams Q(NAME_None,true,C);
			const bool Open=!Covered&&C->GetWorld()->LineTraceSingleByChannel(Hit,P+FVector(0,0,420),P-FVector(0,0,350),ECC_Visibility,Q)&&Hit.ImpactNormal.Z>.3f;
			FVector At=Hit.ImpactPoint;
			const double Level=Open?AWWIsland::Over(C,At):AWWIsland::Nowhere; // on water its own skin draws the ring
			const bool Afloat1=Level>At.Z+1;
			if(Afloat1)At.Z=Level;
			Rings->UpdateInstanceTransform(I,FTransform(FRotationMatrix::MakeFromZ(Hit.ImpactNormal).ToQuat(),At+FVector(0,0,.6),FVector(Open&&!Afloat1&&Hit.ImpactNormal.Z>.6f?Random.FRandRange(.05f,.09f)*Wet:0)),true,false,true);
			Crowns->UpdateInstanceTransform(I,FTransform(FRotator(0,(Eye-At).Rotation().Yaw+90,0),At,FVector(Open?Random.FRandRange(.05f,.12f)*Wet:0)),true,false,true);
			RingAge[I]=0;
		}
		Rings->SetCustomDataValue(I,0,FMath::Min(RingAge[I],1.f),false);
		Crowns->SetCustomDataValue(I,0,FMath::Min(RingAge[I],1.f),false);
	}
	Rings->MarkRenderStateDirty();
	Crowns->MarkRenderStateDirty();
}
void UGenesisSession::WeatherTick(float Dt)
{
	const FWWStep Timed1(TEXT("the weather"));
	const int32 Phase=Weather<0?ClearFor>0?0:Spell()%5:Weather; // 0 clear, 1 clear with a breeze in the hills' snow, 2 rain, 3 fog, 4 wind
	Covered=false;
	for(const auto& U:S->Units)
		if ((U.Kind=="Roof"||U.Kind=="Floor"||U.Kind=="RoofSlope"||U.Kind=="RoofPeak")&&U.Pos.Z+(U.Kind=="Roof"||U.Kind=="Floor"?0:150)>C->Camera->GetComponentLocation().Z &&
			(U.Pos-C->GetActorLocation()).GetAbs().X<150 && FMath::Abs(U.Pos.Y-C->GetActorLocation().Y)<150){Covered=true;break;}
		else if (InRoom(U,C->Camera->GetComponentLocation())) {Covered=true;break;}
	const bool Below1=InMine(C->GetActorLocation());
	if((RoofLook-=Dt)<=0){RoofLook=.25f;bOverhead=!Below1&&Overhead();}
	RainOnFires(Dt);
	Covered|=Below1||bOverhead;
	const float Hush=Below1?.06f:1.f; // the mountain keeps the weather out
	// Each side of the valley has its own air: these are how much more or less of a thing there is where the player stands.
	float Share[4];const float Out=SideShare(C->GetActorLocation(),Share);
	const int32 GroundNow=GroundAt(C->GetActorLocation()); // the island's, else -1
	const bool First=Winds[0]+Winds[1]+Winds[2]+Winds[3]<=0;
	for(int32 I=0;I<4;I++)Winds[I]=First?Share[I]:FMath::FInterpTo(Winds[I],Share[I],Dt,.5f);
	auto Here=[&](float Heath,float Old,float Fen,float Meadow){return FMath::Lerp(1.f,Winds[0]*Heath+Winds[1]*Old+Winds[2]*Fen+Winds[3]*Meadow,Out);};
	NewGround(Dt,GroundNow,Out,Share);
	// Weather comes and goes over most of a minute. The cloud is there before the first drop, and the rain has stopped before the sun is back.
	const float Turning=First?1.f:Dt/(TestWeather?4.f:45.f);
	auto Ease=[&](float& V,bool On){V=FMath::FInterpConstantTo(V,On?1.f:0.f,1,Turning);};
	Ease(Cloud,Map!=1&&Phase==2);Ease(Mist,Phase==3);Ease(Windy,Phase==4);Ease(SnowSpell,Phase!=0&&Phase!=3);
	// Rain turns to snow along the way into the cold land, over a hundred metres and more: it is one sky over all of the island.
	float High=0;
	if(const auto* Isle=AWWIsland::Of(C))
		for(int32 I=0;I<17;I++)High+=float(Isle->Biome(C->GetActorLocation()+FRotator(0,45.f*I,0).Vector()*(I<16?4500.*(1+I/8):0.))==EWWBiome::Snow)/17.f;
	Icy=First?High:FMath::FInterpTo(Icy,High,Dt,.5f);
	const float Snows=FMath::SmoothStep(.15f,.85f,Icy);
	// No two rains are alike: every other one is a thunderstorm that pours, the ones between are steady or hardly more than a drizzle. Each swells and slackens.
	if(Phase==2)
	{
		const int32 Which=Spell()/5;
		const float Strength=Weather==2?1.f:Which%2?FMath::Lerp(.85f,1.f,FMath::Frac(Which*.618f)):FMath::Lerp(.42f,.78f,FMath::Frac(Which*.618f));
		Force=First?Strength:FMath::FInterpTo(Force,Strength*(1+.12f*FMath::Sin(S->Time*.11f)),Dt,.25f);
	}
	Wet=FMath::Min(1.f,FMath::SmoothStep(.45f,1.f,Cloud)*(1-Snows)*Force);
	for(const auto& Brook:AWWStream::All(C))if(Brook.IsValid())Brook->Rain(Wet);
	if(auto* Shores=AWWIsland::Of(C))
	{
		Shores->Rain=Wet;
		if(const auto* Sky=C->GetWorld()->GetGameState<AWWGameState>())Shores->Sun=Sky->Sunny();
		Shores->Rough=FMath::FInterpTo(Shores->Rough,FMath::Max(.75f*Windy,.3f+.4f*Wet),Dt,.05f); // the sea rises with the weather, and is slow to lie down again
	}
	if(const int32 Now=Covered?1:0;Indoors!=Now){Indoors=Now;WWRoom(C,Covered);} // under a roof every sound has walls round it
	Gust=FMath::Lerp(1.f,2.4f,Windy)*(.75f+.23f*FMath::Sin(.68f*S->Time));
	const float Blow=Gust*Here(1.7f,.5f,.6f,1);
	const float Murk=FMath::Clamp((60-S->Air)/45,-1.f,1.f); // 1: smoke lies over the valley; below 0 it is cleaner than it was found
	const float Haze=GroundNow>=0?IsleHaze(GroundNow):Here(.5f,1.4f,2.6f,.6f);
	if(Fog)Fog->SetFogDensity(FMath::FInterpTo(Fog->FogDensity,(1+(Murk>0?.9f:.2f)*Murk)*(FMath::Lerp(.027f*Haze,.19f*FMath::Clamp(Haze,.7f,1.2f),Mist)+Wet*(GroundNow>=0?.02f:.048f)),Dt,First?0.f:.4f));
	if(auto& View=C->Camera->PostProcessSettings;Slot==TEXT("Genesis_FirVale")&&View.bOverride_ColorSaturation)View.ColorSaturation=FVector4(1,1,1,.92f*Here(.85f,.9f,.8f,1.08f)*(1-(Murk>0?.18f:.05f)*Murk)); // WWGameState sets the .92 and leaves it
	if(Soil){Soil->SetScalarParameterValue("Dryness",1-Wet*.76f);Soil->SetScalarParameterValue("SoilTint",.91f-.45f*Wet);}
	if(Needle)Needle->SetScalarParameterValue("WindIntensity",Blow*4.8f);
	WWHush=FMath::FInterpTo(WWHush,(Radio&&Radio->IsPlaying())||(NoteVoice&&NoteVoice->IsPlaying())||FWWTalk::Get().Heard()?.35f:SelfVoice&&SelfVoice->IsPlaying()?.6f:1.f,Dt,4.f); // his own thought asks for less room than another's words, but in a downpour it was lost (Tools/level_audio.py measures)
	WWDuck=WWHush*FMath::Max(.002f,WWNature); // never nought: a loop at nought ends
	if(WindLoop) WindLoop->SetVolumeMultiplier(WWDuck*(Covered?Hush*.1f:.42f)*Blow);
	if(Rains.Num()==4) // a drizzle, rain, a downpour, and all of it on the roof overhead
	{
		const float Under=1-(Below1?.96f:.8f)*Roofed,Low=FMath::SmoothStep(.02f,.3f,Wet),Mid=FMath::SmoothStep(.32f,.62f,Wet),Hard1=FMath::SmoothStep(.68f,.97f,Wet);
		const float Loud[]={FMath::Sqrt(Low*(1-Mid)),FMath::Sqrt(Mid*(1-Hard1)),FMath::Sqrt(Hard1),Below1?0.f:Roofed*Low};
		static const float Level1[]={.45f,.62f,.8f,.75f};
		for(int32 I=0;I<4;I++)if(Rains[I])Rains[I]->SetVolumeMultiplier(FMath::Max(.001f,WWDuck*Loud[I]*Level1[I]*(I<3?Under:.5f+.5f*Wet)));
	}
	else if(RainLoop) RainLoop->SetVolumeMultiplier(WWDuck*Wet*(Covered?Hush*.1f:.52f));
	// Birds sing by day and fall silent in the rain; the canopy hisses with the gusts; the music sits far behind it all.
	const float Clock=FMath::Fmod(8+S->Time/180,24.f),Daylight=FMath::Clamp(Clock-5.5f,0.f,1.f)*FMath::Clamp(19.5f-Clock,0.f,1.f);
	if(BirdLoop) BirdLoop->SetVolumeMultiplier(FMath::Max(.001f,WWDuck*Daylight*(1-Wet)*(Covered?Hush*.15f:.55f)*Here(.5f,.35f,.6f,1.4f)*(1-(Murk>0?.8f:.3f)*Murk)*(1-Cold)));
	if(LeafLoop) LeafLoop->SetVolumeMultiplier(WWDuck*(Covered?Hush*.07f:.36f)*Gust*Here(.3f,1.3f,.6f,.3f)*(1-.9f*Cold));
	IsleAir(Dt,GroundNow,Blow,Daylight*(1-Wet));
	Mists(Dt,GroundNow);
	// When the wind leans on the wood, a trunk somewhere near groans, now to one side, now behind.
	if((Groan-=Dt*FMath::Max(0.f,Gust-.7f)*(1-Cold))<=0&&!Title)
	{
		const FVector Side=FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(1400.f,4200.f);
		if(Groan>-1&&!Trunks.IsEmpty())WWSay(C,Trunks[FMath::RandHelper(Trunks.Num())],C->GetActorLocation()+Side+FVector(0,0,350),EWWReach::Tree,FMath::FRandRange(.16f,.34f),FMath::FRandRange(.6f,.95f));
		Groan=FMath::FRandRange(6.f,22.f);
	}
	if(NightLoop) NightLoop->SetVolumeMultiplier(FMath::Max(.001f,WWDuck*(1-Daylight)*(1-Wet)*(Covered?Hush*.15f:.45f)));
	if(MusicLoop)
	{
		MusicLoop->SetVolumeMultiplier(FMath::Max(.001f,(Voice>0?.12f:.4f*WWHush)*UWWUserSettings::Get()->MusicVolume)); // it steps back while someone speaks
		if(!MusicLoop->IsPlaying()&&(Quiet+=Dt)>50) // a piece, a quiet minute, the next
		{
			static const FName Pieces[]={"Music","Music2","Music3"};
			Quiet=0;Track=(Track+1)%3;
			if(auto* Next=Sounds.FindRef(Pieces[Track]).Get()){MusicLoop->SetSound(Next);MusicLoop->Play();}
		}
	}
	Flurry=SnowSpell*Snows; // snow falls where it lies, whenever the vale has a grey or a windy spell
	const float Falls=FMath::Max(Wet,Flurry);
	if(auto* Sky=C->GetWorld()->GetGameState<AWWGameState>())Sky->Overcast(FMath::Max(FMath::SmoothStep(0.f,.8f,Cloud),Flurry*.55f));
	// The ground is wet within a minute and takes three to dry.
	const float Was=Damp;
	Damp=FMath::Clamp(Damp+Dt*(Wet>.3f?Wet/40:-1/180.f),0.f,1.f);
	if(Skies&&(int32(Was*250)!=int32(Damp*250)||First))UKismetMaterialLibrary::SetScalarParameterValue(C,Skies,"Wet",Damp);
	if(Skies&&(FMath::Abs(Pours-Wet)>.01f||First)){Pours=Wet;UKismetMaterialLibrary::SetScalarParameterValue(C,Skies,"Rain",Wet);} // how hard it falls now: the rings in the puddles
	LightningTick(Dt,Below1);
	Roofed=FMath::FInterpTo(Roofed,Covered?1.f:0.f,Dt,3);
	EyeTick(Below1);
	SoakTick(Below1);
	DropTick(Dt,Falls);
}
