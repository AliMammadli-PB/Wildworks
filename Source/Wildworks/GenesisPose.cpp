#include "GenesisSession.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "WWCharacter.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/AudioComponent.h"
#include "WWSettings.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMeshActor.h"

enum GXPart {RightHand,LeftHand,RightSleeve,LeftSleeve,Pack,Inspected,Helmet,Torso,LegR,LegL,ShinR,ShinL,BootR,BootL,ArmR,ArmL,Slot0,Sheet=Slot0+12,UpperR,UpperL};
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
	auto* Skin=FParse::Param(FCommandLine::Get(),TEXT("wwmannequin"))?nullptr:LoadObject<USkeletalMesh>(nullptr,GlovePath);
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
	// Upper arms, shoulder to elbow: the same sleeve as the forearm.
	for(int I:{UpperR,UpperL}){Part("Forearm");ViewParts[I]->SetMaterial(0,ViewParts[RightSleeve]->GetMaterial(0));}
	if(Fingers[0])
	{
		auto* Jacket=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/Field/Jacket/StaticMeshes/Jacket.Jacket"));
		auto* Fabric=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/Field/M_Field.M_Field"));
		auto* Canvas=Fabric?UMaterialInstanceDynamic::Create(Fabric,C):nullptr;
		if(Canvas)Canvas->SetVectorParameterValue("Tint",FLinearColor(.14f,.125f,.078f));
		if(Jacket&&Canvas)for(int I:{RightSleeve,LeftSleeve,UpperR,UpperL})
		{
			ViewParts[I]->SetStaticMesh(Jacket);
			ViewParts[I]->SetMaterial(0,Canvas);
			if(Jacket->GetStaticMaterials().Num()>1)ViewParts[I]->SetMaterial(1,ViewParts[RightHand]->GetMaterial(0));
		}
	}
	// Independent wrist space: grip, shaft and support hand all inherit the same pivot.
	C->ToolMesh->AttachToComponent(ViewParts[RightHand],FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	Rain=NewObject<UInstancedStaticMeshComponent>(C);
	Rain->SetupAttachment(C->GetRootComponent());
	Rain->SetUsingAbsoluteRotation(true);
	Rain->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rain->SetGenerateOverlapEvents(false);
	Rain->SetStaticMesh(Model("Cube"));
	Rain->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Drop.M_Drop")));
	Rain->SetCastShadow(false);
	Rain->RegisterComponent();
	for(int I=0;I<410;I++)
	{
		Drops.Emplace(Random.FRandRange(-550,550),Random.FRandRange(-550,550),Random.FRandRange(-160,600));
		Rain->AddInstance(FTransform(Drops.Last()));
	}
	Rain->SetVisibility(false);
}
void UGenesisSession::Anim(float Dt)
{
	const float T=S->Time;
	const float Speed=FMath::Clamp(float(C->GetVelocity().Size2D())/C->SprintSpeed,0.f,1.f);
	Run=FMath::FInterpTo(Run,FMath::GetMappedRangeValueClamped(FVector2D(C->WalkSpeed+40,C->SprintSpeed-60),FVector2D(0,1),float(C->GetVelocity().Size2D())),Dt,5);
	SwayLate=FMath::Vector2DInterpTo(SwayLate,C->Sway,Dt,9); // exponential easing: the same motion at 30, 60 or 120 frames a second
	const float Exert=1-C->Stamina/100.f;
	const float Breath=FMath::Sin(T*2.1f)*.48f+Exert*FMath::Sin(T*4.2f);
	if (BreathLoop){BreathLoop->SetVolumeMultiplier(.08f+.6f*Exert+.3f*Speed+(Intro>0?.55f:0));BreathLoop->SetPitchMultiplier(1+.6f*Exert);}
	if(Intro>0)
	{
		Intro=FMath::Max(0.f,Intro-Dt);
		const float Up=FMath::SmoothStep(1.3f,8.1f,10-Intro);
		C->Camera->SetRelativeLocation({12*FMath::Sin(Up*PI),0,-58+122*Up+Breath});
		C->Camera->SetRelativeRotation(FRotator(-25*(1-Up)-24*FMath::Sin(Up*PI),-20*(1-Up),-62*(1-Up)));
		if(Intro<=0)
		{
			S->Awakened=true;
			C->Camera->bUsePawnControlRotation=true;
			C->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
			C->Camera->SetRelativeRotation(FRotator::ZeroRotator);
			Save();
		}
	}
	else C->Camera->AddLocalOffset(FVector(0,0,Breath*.28f));
	OpenAmount=FMath::FInterpConstantTo(OpenAmount,C->bPack?1.f:0.f,Dt,3);
	const float Open=FMath::SmoothStep(0.f,1.f,OpenAmount);
	Equip=FMath::Max(0.f,Equip-Dt);
	const bool Hammer=S->Held=="Hammer", Pick=S->Held=="Pick", Carry=!S->Held.IsNone()&&Open<.1f&&!C->bBuild&&Intro<=0;
	// dev: -gxhold=0.57 holds a strike still at that point of it, for a picture of the pose.
	static const float Held=[]{float V=-1;FParse::Value(FCommandLine::Get(),TEXT("gxhold="),V);return V;}();
	if(Held>=0&&Intro<=0){Pending="Chop";ActionLength=1;Action=FMath::Max(.001f,1-Held);}
	const float Progress=Action>0?1-Action/ActionLength:0;
	const float Reach=FMath::Sin(Progress*PI);
	const float Arc=Pending!="Chop"?0:Progress<.29f?-.49f*FMath::SmoothStep(0.f,.29f,Progress):
		Progress<.57f?FMath::Lerp(-.49f,1.f,FMath::SmoothStep(.29f,.57f,Progress)):1-FMath::SmoothStep(.57f,1.f,Progress);
	// The axe is not brought down like a hammer: it comes round from the right at a standing trunk.
	const bool AxeGrip=Carry&&S->Held=="Axe";
	const bool Sweep=Pending=="Chop"&&AxeGrip;
	const float Through=(Arc+.49f)/1.49f, Round=Sweep?FMath::SmoothStep(0.f,.2f,Progress)*(1-FMath::SmoothStep(.72f,1.f,Progress)):0.f;
	// A blow that landed springs back out of the wood; one that met nothing carries on round.
	if(Bitten>=0)Bitten+=Dt;
	const float Kick=Bitten>=.07f?FMath::Sin(PI*FMath::Clamp((Bitten-.07f)/.26f,0.f,1.f)):0.f;
	const float Past=Sweep&&bContact&&Bitten<0?FMath::SmoothStep(.57f,.74f,Progress)*(1-FMath::SmoothStep(.8f,1.f,Progress)):0.f;
	const float Rise=Intro>0?FMath::Sin((10-Intro)*PI*.1f):0.f;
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
	if(!Carry) Hand+=FVector(-3,-2,-1+Rise*11); // empty hands rest in view, not below the screen
	if(Pending=="Build")Hand+=FVector(14,-21,22)*Reach;
	if(Hammer&&Carry)Hand+=FVector(10,1,-3);
	else if(Body&&Carry)Hand+=Pick?FVector(2,-11,1):FVector(0,-4,3);
	else if(Pick&&Carry)Hand+=FVector(6,0,-1);
	// The support hand is already 13 cm further along the pick. Shorten
	// the strike so reaching the head forward doesn't pull both elbows up.
	if(AxeGrip)
 {
  // The head lags the step. Keep the grip quiet through the contact window.
  const float Gait=Speed*(1-Round);
  Hand+=FVector(3,-7,-1)+FVector(-1,-2,5)*(1-Round)+FVector(-3*Pump,-1.65*Bob,2.6*FMath::Abs(Bob));
  Hand+=FVector(.65*FMath::Sin(C->Stride-.32),.55*FMath::Cos(C->Stride-.4),
                .88*FMath::Sin(2*C->Stride-.55))*Gait;
 }
	if(Sweep)Hand+=FMath::Lerp(FVector(-1,1,10),FVector(11,-11,9),Through)*Round+FVector(-4,5,1)*Kick+FVector(1,-8,-2)*Past;
	else Hand+=(Hammer?FVector(5,-11,3):Body&&Carry&&Pick?FVector(5,-7,-1):FVector(15,-16,4))*Arc;
	// Carried leaning forward and in across the view, as a hand holds a tool at rest: bolt upright it read as a torch.
	// At rest the axe lies across the body, head up to the right and the butt down by the left hip, both hands on it;
	// in the swing it comes back to the line the blow was tuned on.
	const FVector Shaft=AxeGrip?FMath::Lerp(FVector(.16,.56,.81),FVector(.08,.31,.95),Round):Hammer?FVector(.42,-.20,.89):Body&&Carry?(Pick?FVector(.17,-.42,.90):FVector(.36,-.26,.90)):
		Pick?FVector(.47,-.17,.87):FVector(.44,-.11,.89);
	const FQuat Turn=Sweep?Look*FRotator(-6*Round,FMath::Lerp(18.f,-32.f,Through)*Round+9*Kick-12*Past,12*Round).Quaternion(): // laid over to the right, then round
		Look*FRotator(-44*(Arc-.22f*Kick)-Pump*6-9*Run,-14*Arc+Lag.Y*3,(Pick?0:-18*Arc)-Lag.Y*6).Quaternion(); // the swing, before the grip
	const FQuat Inertia=AxeGrip?FRotator(3.6*Pump+1.6*Speed*FMath::Sin(C->Stride-.5),1.7*Bob,-1.3*Bob).Quaternion():FQuat::Identity;
 const FQuat Wrist=Turn*Inertia*FRotationMatrix::MakeFromZX(Carry?Shaft:FVector(0,0,1),FVector(1,0,0)).ToQuat();
	auto Show=[&](int I,bool Visible){
		if(ViewParts[I]->IsVisible()!=Visible)ViewParts[I]->SetVisibility(Visible);
		if(I<2&&Fingers[I]&&Fingers[I]->IsVisible()!=Visible)Fingers[I]->SetVisibility(Visible);
	};
	auto Pose=[&](int I,FVector P,FQuat Q,FVector Size){
		Show(I,true);
		ViewParts[I]->SetRelativeTransform(FTransform(Q,P,Size));
	};
	const bool Ready=Body!=nullptr;
	const bool BareRig=Ready&&!Fingers[0];
	const FQuat ModelYaw=FRotator(0,Hammer?24:Pick?42:-99,0).Quaternion();
	C->ToolMesh->SetVisibility(Carry&&!C->bMenu&&!C->bPack);
	if(Carry)
	{
		C->ToolMesh->SetStaticMesh(Model(S->Held));
		if(!Ready)C->ToolMesh->SetRelativeLocationAndRotation(FVector(0,0,Hammer?0:Pick?-82:-25),ModelYaw);
	}
	FTransform Grips[2];bool Reached[2]={false,false};
	for(int Side=0;Side<2;Side++)
	{
		const int Sign=Side?-1:1;
		const float Join=Pick||AxeGrip?1.f:0.f; // an axe is a two-handed tool: the left hand never leaves the shaft
		const bool Assist=Side&&Carry&&Join>.02f&&Pending!="Grab";
		const bool Visible=!C->bMenu&&!ShowSuit&&(Open<.99f||C->bPack); // the free hand stays in view beside an axe
		Show(Side,Visible);Show(RightSleeve+Side,Visible&&!BareRig);Show(UpperR+Side,Visible&&!BareRig);
		if (!Visible)continue;
		// The off hand is half a beat behind the leading one and breathes a little apart from it: two arms, not one bar.
		const float BobLeft=FMath::Cos(C->Stride+.7f)*Speed, BreathLeft=FMath::Sin(T*2.1f+.9f)*.48f+Exert*FMath::Sin(T*4.2f+.5f);
		auto P=Side?FVector(37-Pump*4.5f-2*Run,-19+BobLeft*2.6f-SwayLate.X*.6f-Run,-16.5f+BreathLeft-2.6f*FMath::Abs(BobLeft)+SwayLate.Y*.6f+11*Rise-(1.5f+Swing)*Run)+Weight:Hand;
		FQuat Q=Side?FRotator(Pump*6,15+Lag.Y*3,-Lag.Y*6).Quaternion():Wrist;
		if(!Carry&&Pending.IsNone()&&Intro<=0&&Open<=0)
  {
   const float Rest=1-FMath::Clamp(Speed,0.f,1.f);
   P+=FVector(.6*FMath::Sin(T*1.6+Side),Sign*(1+.55*FMath::Cos(T*1.5+Side)),-3.8+.5*FMath::Sin(T*2.1+Side))*Rest;
  }
  if(Side&&Sweep)P+=FVector(4,-2,4)*FMath::Sin(PI*Join);
  if (Assist){P=FMath::Lerp(P,Hand+Wrist.RotateVector((Pick?FVector(0,0,13):FVector(-.16,.02,-11.1))),Join);Q=FQuat::Slerp(Q,Wrist,Join);}
  if(Side&&AxeGrip&&UE_LOG_ACTIVE(LogTemp,Verbose)){static double Next=0;const double Now=FPlatformTime::Seconds();if(Now>Next){Next=Now+.5;UE_LOG(LogTemp,Verbose,TEXT("GENESIS grip: left hand %.1f cm from the right, on the shaft %d, swing %.2f"),FVector::Dist(P,Hand),Assist?1:0,Round);}}
		if (Open>0&&!(Ready&&Carry))
		{
			P=FMath::Lerp(P,FVector(40,Side?-39:6,-14+Reach*4),Open);
			Q=FRotator(0,Side?30:-38,0).Quaternion();
		}
		const bool Punch=Pending=="Punch"&&bool(Side)==JabLeft;
		if(Punch)
		{
			const float Strike=Progress<.57f?FMath::SmoothStep(.08f,.57f,Progress):1-FMath::SmoothStep(.57f,1.f,Progress);
			P=FMath::Lerp(P,FVector(64,Sign*3,-2),Strike);
  }
  const bool Grab=Pending=="Grab"&&bool(Side)==Carry; // a hand with a tool in it keeps it: the other one picks up
  const float Extend=Progress<.57f?FMath::SmoothStep(0.f,.57f,Progress):1-FMath::SmoothStep(.57f,1.f,Progress);
  if(Grab)
  {
   const FVector V=C->Camera->GetComponentTransform().InverseTransformPosition(GrabPoint);
   P=FMath::Lerp(P,FVector(3,Sign,-2)+V.GetSafeNormal()*58,Extend);
		}
		const bool Holds=Carry&&(!Side||Assist);
		const bool Skinned=Ready||Fingers[Side];
		// Fingers close round a tool, half close into a running fist, hang a little bent at rest and open to reach.
		const float TargetCurl=Grab?.88f*FMath::SmoothStep(.35f,.6f,Progress)*(1-FMath::SmoothStep(.8f,1.f,Progress)):(Punch||Holds)?1.f:FMath::Clamp(.25f+.47f*Run-.16f*Reach+.045f*FMath::Sin(T*1.9f+Side),0.f,1.f);
		Curl[Side]=Assist&&Sweep?FMath::Lerp(.23f,1.f,FMath::SmoothStep(.38f,.95f,Join)):Punch?FMath::SmoothStep(0.f,.18f,Progress):Ready&&Holds?1.f:FMath::FInterpTo(Curl[Side],TargetCurl,Dt,11);
		if(auto* F=Fingers[Side].Get())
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
   const float GripAlpha=AxeGrip?(Side?Join:1.f):0.f;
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
				const FQuat Hinge=N==4?FQuat(Above.UnrotateVector(FVector::RightVector),FMath::DegreesToRadians(FMath::Lerp(Across[K],AxeBend[Side][N][K],GripAlpha)*FMath::Clamp(Curl[Side]*2-1,0.f,1.f)))
					:FQuat(Above.UnrotateVector(FVector::UpVector),FMath::DegreesToRadians(FMath::Lerp(Punch?FistBend[K]:Bend[N][K],AxeBend[Side][N][K],GripAlpha)*Late*(Pick&&Holds?.97f:1.f)));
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
		else if(!Ready)ViewParts[Side]->SetStaticMesh(Model(Holds?"Grip":"Open"));
		// The arm is a chain: a shoulder that stays put beside the camera, an upper arm and a forearm of fixed lengths, and
		// an elbow that bends down and out. One stretched tube from a fixed elbow read as a stick when the hand went far.
		FVector Shoulder(-6,Sign*21,-25);
		auto Bend=[&](FVector Wrist){
			const float Upper=31,Lower=27;
			// A reach past the arm's length leans the shoulder in after the hand; the elbow never locks straight.
			const float Most=(Upper+Lower)*.93f;
			Shoulder=FVector(-6,Sign*21,-25);
			if(const float Over=float((Wrist-Shoulder).Size())-Most;Over>0)Shoulder+=(Wrist-Shoulder).GetSafeNormal()*Over;
			const FVector To=Wrist-Shoulder; const float Far=FMath::Clamp(float(To.Size()),6.f,Most);
			const FVector Dir=To.GetSafeNormal();
			const float Near=(Upper*Upper-Lower*Lower+Far*Far)/(2*Far);
			// The elbow hangs under the shoulder, a little out. Further out, the forearm came in from the side and the hand,
			// which lies along it, pointed across the view: a crooked wrist.
			const FVector Pole=FVector::VectorPlaneProject(FVector(-.2,Sign*.28,-1),Dir).GetSafeNormal();
			return Shoulder+Dir*Near+Pole*FMath::Sqrt(FMath::Max(0.f,Upper*Upper-Near*Near));
		};
		FVector Elbow=Bend(P-(P-Shoulder).GetSafeNormal()*12); // a first guess: the wrist is about 12 behind the hand's middle
		// An empty hand carries on the line of its forearm, palm turned a little down. Posed apart from the arm it sat
		// at an angle to it, and the wrist showed as an open crack.
		// The glove model is a left hand: it is the right side that is mirrored (Flip), so each palm faces inwards.
		// Empty hands are carried thumbs up, leaning a little towards each other.
		const int Flip=Ready?1:Fingers[Side]?-Sign:Sign;
		if(Open<=0&&!(Carry&&(!Side||Assist)))Q=(Side?LookLate:Look)*FRotationMatrix::MakeFromXZ(P-Elbow,Skinned?FVector(0,-.4*Sign,1):FVector(0,.6*Sign,1)).ToQuat();
		if(Punch||Grab)
  {
   const FVector Axis=Punch?FVector(1,-Sign*.34,.27):FVector(1,-Sign*.23,.12);
   Q=FQuat::Slerp(Q,FRotationMatrix::MakeFromXZ(Axis,FVector(0,-Sign,.1)).ToQuat(),Extend);
  }
		if(Holds&&(Open<=0||Ready)&&Skinned)
		{
			// The gloved hand is long: it turns about the shaft until it lies along its own forearm, or the wrist reads as
			// broken. The tool hangs on the right hand, so it is turned back by as much and keeps facing where it did.
			FQuat Along;
			if(Ready)
			{
				// Limit roll when the forearm points along the shaft at impact.
				const FVector LocalArm=Wrist.UnrotateVector(P-Elbow);
				const double Roll=FMath::Clamp(FMath::Atan2(LocalArm.Y,FMath::Max(9.,LocalArm.X))*.68+Sign*.07,-.85,.85);
				Along=Wrist*FQuat(FVector::UpVector,AxeGrip?(-1.07+.10*Roll-.12*Round):Roll);
    if(Assist&&Sweep)
    {
     // Stay in shaft space so the glove cannot flip as the cut crosses the view.
     const auto SupportRotation=Wrist*FQuat(FVector::UpVector,FMath::DegreesToRadians(56.+32.*Through))
      *FRotator(11,0,0).Quaternion();
     Along=FQuat::Slerp(FRotator(Pump*6,15+Lag.Y*3,-Lag.Y*6).Quaternion(),SupportRotation,Join);
    }
			}
			else Along=Turn*FRotationMatrix::MakeFromZX(Shaft,Turn.UnrotateVector(P-Elbow)).ToQuat();
			if(!Side)
			{
				const FQuat UndoRoll=Along.Inverse()*Wrist;
				const FQuat Back=UndoRoll*ModelYaw;
				if(Ready)
				{
					// Cross-section centres in cm after model yaw. Both handles are
					// off the mesh origin. Undo hand roll for the offset as well.
					const double Width=Hammer?.86:Pick?.59:1.02;
					const FVector Centre=Hammer?FVector::ZeroVector:Pick?FVector(-.59*Width,-1.30*Width,70):FVector(-4.40*Width,.59*Width,25);
					C->ToolMesh->SetRelativeTransform(FTransform(Back,UndoRoll.RotateVector(-Centre),FVector(Width,Width,1)));
				}
				else
				{
					// Mirror the tool back under the legacy mirrored right glove.
					C->ToolMesh->SetRelativeRotation(FQuat(-Back.X,Back.Y,-Back.Z,Back.W));
					C->ToolMesh->SetRelativeScale3D(FVector(1,-1,1));
				}
			}
			Q=Along;
		}
		Pose(Side,P,Q,FVector(1,Flip,1));
		Grips[Side]=FTransform(Q,P);Reached[Side]=BareRig;
		if(BareRig)continue;
		// The sleeve meets the rolled leather cuff in the glove frame.
		const FVector Joint=P+Q.RotateVector(Fingers[Side]?FVector(-16,1.3*Sign,.28):FVector(-7,3.5*Sign,0));
		Elbow=Bend(Joint);
		if(Fingers[Side]&&(Holds||Punch||Grab))
		{
			// Keep the forearm close to the wrist axis, sharing the reach with
			// the shoulder when the pick crosses the body.
			const FVector ReachDir=(Joint-Elbow).GetSafeNormal();
			const FVector Axis=Q.GetForwardVector();
			const float Follow=(Holds?.34f:.75f*Extend)*FMath::SmoothStep(-.4f,.8f,float(Axis.Dot(ReachDir)));
			// Let the elbow follow the cuff through the cut. Limit the
   // wrist angle even when the previous IK pole points across the shaft.
   FVector SleeveDir=FMath::Lerp(ReachDir,Axis,Follow).GetSafeNormal();
   if(AxeGrip&&!Side)
   {
    const FQuat BendFromCuff=FQuat::FindBetweenNormals(Axis,ReachDir);
    const double Limit=FMath::DegreesToRadians(12.+6.*Round);
    SleeveDir=FQuat::Slerp(FQuat::Identity,BendFromCuff,
        FMath::Min(1.,Limit/FMath::Max(.001,BendFromCuff.GetAngle()))).RotateVector(Axis);
   }
   if(Assist&&Sweep)
   {
    const FVector LeftAxis=(Axis+FVector(.10,.06,.49)).GetSafeNormal();
    SleeveDir=FMath::Lerp(SleeveDir,LeftAxis,Join).GetSafeNormal();
   }
   Elbow=Joint-SleeveDir*27;
		}
		const FVector Fore=Joint-Elbow; // longer than the forearm only when the hand is out of the arm's reach
		Pose(UpperR+Side,Shoulder,FRotationMatrix::MakeFromZ(Elbow-Shoulder).ToQuat(),FVector(1.14,1.14,(Elbow-Shoulder).Size()/33));
		const float Thin=.97f+.065f*(AxeGrip?(Side?Join:1.f):0.f); // the sleeve model is 35 long
		Pose(RightSleeve+Side,Elbow,FRotationMatrix::MakeFromZ(Fore).ToQuat(),FVector(Thin,Thin,(Fore.Size()+(Fingers[Side]?(AxeGrip?2.15:2.5):0.))/(Fingers[Side]?34:29)));
	}
	Show(Pack,false);
	Show(Sheet,false);
	if(C->bPack&&!ShowSuit)
	{
		// Exactly behind the window (1700 x 860 of a 1080-high screen, centred), so the world stays in view around it.
		Pose(Sheet,FVector(90,0,0),FQuat::Identity,FVector(.01,1.8*FMath::Min(1700.f,ViewW-60)/ViewW,1.8*860/ViewW));
		for(int I:{RightHand,LeftHand,RightSleeve,LeftSleeve,UpperR,UpperL})Show(I,false); // hands off the window
		Reached[0]=Reached[1]=false;
	}
	if(Ready)PoseBody(Dt,Grips,Reached,Intro<=0&&!ShowSuit);
	// A point of the craft window (1080-high units) as a place in front of the camera, Depth cm away.
	auto Hang=[&](FVector2D At,float Depth){return FVector(Depth,(At.X/ViewW-.5)*2*Depth,(540-At.Y)*2*Depth/ViewW-50*(1-Open));};
	const auto& Bag=C->Inventory->GetStacks();
	for(int I=0;I<12;I++)
	{
		const int N=BagPage*12+I;
		Show(Slot0+I,false);
		if(Loot||Open<=0||ShowSuit||!Bag.IsValidIndex(N))continue;
		auto* Mesh=Model(Bag[N].Item); if(!Mesh)continue;
		auto Bounds=Mesh->GetBounds();
		float Size=2.3f/FMath::Max(1.,Bounds.BoxExtent.GetMax());
		FQuat Q=FRotator(-9,11,56).Quaternion();
		FVector P=Hang(SlotAt(I),46);
		ViewParts[Slot0+I]->SetStaticMesh(Mesh);
		Pose(Slot0+I,P-Q.RotateVector(Bounds.Origin*Size),Q,FVector(Size));
	}
	Show(Inspected,false);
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
			Pose(Inspected,Hang(ShowAt(),32)-Q.RotateVector(B.Origin*Size),Q,FVector(Size));
		}
	}
	const bool Avatar=ShowSuit&&C->bPack;
	for(int I=Helmet;I<Slot0;I++)Show(I,Avatar);
	if(Avatar)
	{
		const FQuat Q=FRotator(0,168+Spin+FMath::Sin(T)*12,0).Quaternion();
		auto Gear=[&](int I,FVector Offset){Pose(I,FVector(65,-18,-30)+Q.RotateVector(Offset*.35),Q,FVector(.35));};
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
void UGenesisSession::WeatherTick(float Dt)
{
	const int Phase=Weather<0?int(S->Time/112)%5:Weather;
	Covered=false;
	for(const auto& U:S->Units)
		if ((U.Kind=="Roof"||U.Kind=="Floor")&&U.Pos.Z>C->Camera->GetComponentLocation().Z &&
			(U.Pos-C->GetActorLocation()).GetAbs().X<150 && FMath::Abs(U.Pos.Y-C->GetActorLocation().Y)<150){Covered=true;break;}
	Wet=FMath::FInterpTo(Wet,Map!=1&&(Phase==2||Intro>0)?1.f:0.f,Dt,.8f); // it does not rain in the desert
	Gust=(Phase==4?2.4f:1.f)*(.75f+.23f*FMath::Sin(.68f*S->Time));
	if(Fog)Fog->SetFogDensity(FMath::FInterpTo(Fog->FogDensity,Phase==3?.19f:.027f+Wet*.048f,Dt,.4f));
	if(Soil){Soil->SetScalarParameterValue("Dryness",1-Wet*.76f);Soil->SetScalarParameterValue("SoilTint",.91f-.45f*Wet);}
	if(Needle)Needle->SetScalarParameterValue("WindIntensity",Gust*4.8f);
	if(WindLoop) WindLoop->SetVolumeMultiplier((Covered?.08f:.32f)*Gust);
	if(RainLoop) RainLoop->SetVolumeMultiplier(Wet*(Covered?.1f:.52f));
	// Birds sing by day and fall silent in the rain; the canopy hisses with the gusts; the music sits far behind it all.
	const float Clock=FMath::Fmod(8+S->Time/180,24.f),Daylight=FMath::Clamp(Clock-5.5f,0.f,1.f)*FMath::Clamp(19.5f-Clock,0.f,1.f);
	if(BirdLoop) BirdLoop->SetVolumeMultiplier(FMath::Max(.001f,Daylight*(1-Wet)*(Covered?.12f:.34f)));
	if(LeafLoop) LeafLoop->SetVolumeMultiplier((Covered?.04f:.2f)*Gust);
	if(NightLoop) NightLoop->SetVolumeMultiplier(FMath::Max(.001f,(1-Daylight)*(1-Wet)*(Covered?.1f:.3f)));
	if(MusicLoop) MusicLoop->SetVolumeMultiplier(FMath::Max(.001f,.3f*UWWUserSettings::Get()->MusicVolume));
	const bool Show=Wet>.05f&&!Covered;
	if(Rain->IsVisible()!=Show)Rain->SetVisibility(Show);
	if(!Show)return;
	const float Angle=FMath::Sin(S->Time*.08f);
	for(int I=0;I<Drops.Num();I++)
	{
		FVector& D=Drops[I];
		D.Z-=Dt*(1010+I%210); D.X+=Gust*Dt*135; D.Y+=Angle*Dt*80;
		if (D.Z<-90 || D.X>600 || FMath::Abs(D.Y)>620)
			D=FVector(Random.FRandRange(-590,490),Random.FRandRange(-530,530),Random.FRandRange(410,610));
		Rain->UpdateInstanceTransform(I,FTransform(FRotator(7*Gust,0,Angle*5),D,FVector(.002,.002,.12*Wet)),false,I==Drops.Num()-1,true);
	}
}
