// Your own body in first person: the ready-made Quaternius mannequin and its animations (Universal Animation Library
// 1 and 2, CC0, Art/third_party/quaternius), in place of the hands that were modelled here.
// The clips are third-person, full-body ones: seen from the eyes most of them keep the hands out of the picture. So the
// body, legs and fingers come from the clips, and the two arms are solved (two-bone IK) to the grips that GenesisPose
// already works out in front of the camera. -wwoldhands on the command line brings the old gloves back.
// ponytail: the states are blended here in code, not in an Animation Blueprint asset; an anim graph cannot be built
// without the editor open. Move it to a Blueprint if designers need to edit it.
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWSound.h"
#include "WWStream.h"
#include "TwoBoneIK.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "StaticMeshResources.h"
#if WITH_EDITOR
#include "Rendering/SkeletalMeshModel.h"
#include "Rendering/SkeletalMeshLODModel.h"
#endif

struct FGXClip
{
	UAnimSequence* Seq=nullptr;
	TArray<int32> From;  // body bone -> this clip's own skeleton bone
	TArray<FQuat> Rest;  // the clip's skeleton in its T pose, component space, inverted
	float Length=1;
};
struct FGXBody
{
	TMap<FName,FGXClip> Clips;
	TArray<int32> Parent;
	TArray<FTransform> RestLocal,RestCS,Pose,Next,Knuckles,Fist,WideGrip,Loose;
	TArray<bool> Upper;          // everything above the hips: what an action takes over
	TArray<int32> Digits[2];
	int32 Pelvis=-1,Neck=-1,Arm[2][3]={{-1,-1,-1},{-1,-1,-1}};
	FTransform HandInGrip[2];    // the hand bone in the frame of what it holds
	float Phase=0,Idle=0,Air=0,AirTime=0,Duck=0,Slide=0,SlideTime=0,Act=0,LandTime=9,Swim=0;
	double Turn[2]={0,0},Out[2]={0,0}; // how far each hand has slid round the shaft and its elbow has swung out, radians
	float Tall=1;                // the body's hip height over the clips' own
	FName Doing;
	bool Fell=false;
};
using FGXPose=TArray<FTransform>;

static void Walk(const UAnimSequence* Seq,float Time,TArray<FTransform>& World)
{
	const auto& Ref=Seq->GetSkeleton()->GetReferenceSkeleton();
	World.SetNum(Ref.GetNum());
	const FAnimExtractContext At{double(Time)};
	for(int I=0;I<Ref.GetNum();I++)
	{
		Seq->GetBoneTransform(World[I],FSkeletonPoseBoneIndex(I),At,false);
		if(const int Up=Ref.GetParentIndex(I);Up>=0)World[I]=World[I]*World[Up];
	}
}
// The two libraries were imported from FBX and glTF: the same rig, but each bone's own axes differ. A clip is read as
// turns away from the T pose in component space, which is the same in both, and laid on the body's own bones.
static void Sample(const FGXBody& B,const FGXClip& K,float Time,FGXPose& Out)
{
	TArray<FTransform> World,Mine;
	Walk(K.Seq,FMath::Clamp(Time,0.f,K.Length),World);
	const int N=B.Parent.Num();
	Mine.SetNum(N);Out.SetNum(N);
	for(int I=0;I<N;I++)
	{
		const int Up=B.Parent[I],S=K.From[I];
		FTransform T=Up<0?B.RestLocal[I]:B.RestLocal[I]*Mine[Up];
		if(S>=0&&Up>=0)
		{
			T.SetRotation((World[S].GetRotation()*K.Rest[S]*B.RestCS[I].GetRotation()).GetNormalized());
			if(I==B.Pelvis)T.SetTranslation(World[S].GetTranslation()*B.Tall);
		}
		Mine[I]=T;
		Out[I]=Up<0?T:T.GetRelativeTransform(Mine[Up]);
	}
}
static void Mix(FGXPose& A,const FGXPose& To,float W,const TArray<bool>* Only=nullptr)
{
	if(W<=0)return;
	for(int I=0;I<A.Num();I++)
	{
		if(Only&&!(*Only)[I])continue;
		A[I].SetRotation(FQuat::Slerp(A[I].GetRotation(),To[I].GetRotation(),W));
		A[I].SetTranslation(FMath::Lerp(A[I].GetTranslation(),To[I].GetTranslation(),W));
	}
}

// Closes four fingers round a handle: each joint bends about the handle's own line until its piece of the finger lies on
// the wood, then the next one does. Measured, not drawn, so it holds for any body put here. The thumb keeps the clip's place.
static void Wrap(const FGXBody& B,float Handle,FGXPose& To,FVector2D Centre)
{
	const float Clear=Handle+.85f; // half a gloved finger between bone and wood
	for(int Side=0;Side<2;Side++)
	{
		const FVector2D Axis(Centre.X,Side?-Centre.Y:Centre.Y);
		float Gap[4]={0,0,0,0};
		for(int F=0;F<4&&F*3+2<B.Digits[Side].Num();F++)
		{
			const int* J=&B.Digits[Side][F*3];
			FTransform Up=FTransform::Identity; // the finger's root in the frame of the handle
			for(int I=B.Parent[J[0]];I>=0;I=B.Parent[I])
			{
				if(I==B.Arm[Side][2]){Up=Up*B.HandInGrip[Side];break;}
				Up=Up*B.RestLocal[I];
			}
			for(int K=0;K<3;K++)
			{
				const FTransform Now=B.RestLocal[J[K]]*Up;
				const FVector Bone=K<2?B.RestLocal[J[K+1]].GetTranslation():B.RestLocal[J[2]].GetTranslation()*.85;
				static const int Most[]={95,110,85};
				FQuat Best=Now.GetRotation();
				for(int Bend=0;Bend<=Most[K];Bend++)
				{
					const FQuat Q=FQuat(FVector::UpVector,FMath::DegreesToRadians(Side?double(Bend):-double(Bend)))*Now.GetRotation();
					const FVector2D From(Now.GetTranslation()),End(Now.GetTranslation()+Q.RotateVector(Bone));
					const float Away=FVector2D::Distance(FMath::ClosestPointOnSegment2D(Axis,From,End),Axis);
					if(Bend&&Away<Clear)break;
					Best=Q;Gap[F]=Away-Clear;
				}
				const FTransform Set(Best,Now.GetTranslation(),Now.GetScale3D());
				To[J[K]]=Set.GetRelativeTransform(Up);
				Up=Set;
			}
		}
		UE_LOG(LogTemp,Display,TEXT("WW body: %s hand round a %.1f cm handle, the fingertips %.2f %.2f %.2f %.2f cm off it"),Side?TEXT("left"):TEXT("right"),Handle,Gap[0],Gap[1],Gap[2],Gap[3]);
	}
}

/** The bones of a body as the clips move them: how it stands in the T pose, where its hands and fingers are, and how they close. Own: the clips' own mannequin.
Lift: how much lower its neck is than the mannequin's, which the view was set up on. */
TSharedPtr<FGXBody> UGenesisSession::BonesOf(USkeletalMesh* Skin,bool Own,float& Lift)
{
	auto Made=MakeShared<FGXBody>();
	auto& B=*Made;
	const auto& Ref=Skin->GetRefSkeleton();
	const int N=Ref.GetNum();
	TMap<const USkeleton*,TArray<FQuat>> Rests; // one T pose per library
	auto Load=[&](int Library,const TCHAR* Name)->FGXClip*
	{
		const FString Path=Library==1?FString::Printf(TEXT("/Game/Genesis/Arms/UAL1/UAL1Rig_%s.UAL1Rig_%s"),Name,Name):FString::Printf(TEXT("/Game/Genesis/Arms/UAL2/UAL2/SkeletalMeshes/UAL2%s.UAL2%s"),Name,Name);
		auto* Seq=LoadObject<UAnimSequence>(nullptr,*Path);
		if(!Seq||!Seq->GetSkeleton()){UE_LOG(LogTemp,Warning,TEXT("WW body: clip %s is missing"),Name);return nullptr;}
		BodyClips.Add(Seq);
		FGXClip& K=B.Clips.Add(Name);
		K.Seq=Seq;K.Length=Seq->GetPlayLength();
		const auto& Theirs=Seq->GetSkeleton()->GetReferenceSkeleton();
		for(int I=0;I<N;I++)K.From.Add(Theirs.FindBoneIndex(Ref.GetBoneName(I)));
		return &K;
	};
	for(int Library:{1,2})
		if(auto* T=Load(Library,TEXT("A_TPose")))
		{
			TArray<FTransform> World;Walk(T->Seq,0,World);
			auto& R=Rests.Add(T->Seq->GetSkeleton());
			for(auto& W:World)R.Add(W.GetRotation().Inverse());
			if(Library==2)
			{
				// The second library's T pose is the rest everything is laid on. The mannequin takes it bone for bone.
				// Another body (a MetaHuman stands with its arms down) keeps its own bones and is bent into it: each
				// limb bone is turned until it points at its next joint the way the mannequin's does.
				const auto& Theirs=T->Seq->GetSkeleton()->GetReferenceSkeleton();
				for(int I=0;I<N;I++)
				{
					B.Parent.Add(Ref.GetParentIndex(I));
					const int Src=T->From[I];
					FTransform Local=Ref.GetRefBonePose()[I];
					if(Src>=0&&Own)T->Seq->GetBoneTransform(Local,FSkeletonPoseBoneIndex(Src),FAnimExtractContext{0.},false);
					B.RestLocal.Add(Local);
					B.RestCS.Add(B.Parent[I]<0?Local:Local*B.RestCS[B.Parent[I]]);
					const FString Name=Ref.GetBoneName(I).ToString();
					if(Own||Src<0||B.Parent[I]<0||Name=="pelvis"||Name.StartsWith("spine"))continue;
					// The next joint: a bone both rigs have, hanging from this one in both. A hand points along its middle finger.
					int Next=-1;
					for(int J=I+1;J<N&&(Next<0||!Ref.GetBoneName(Next).ToString().StartsWith("middle"));J++)
					{
						const int Kin=T->From[J];
						if(Kin<0||Theirs.GetParentIndex(Kin)!=Src)continue;
						int Up=Ref.GetParentIndex(J);
						while(Up>=0&&T->From[Up]<0)Up=Ref.GetParentIndex(Up);
						if(Up==I&&(Next<0||Ref.GetBoneName(J).ToString().StartsWith("middle")))Next=J;
					}
					if(Next<0)continue;
					FTransform Reach=Ref.GetRefBonePose()[Next];
					for(int Up=Ref.GetParentIndex(Next);Up!=I;Up=Ref.GetParentIndex(Up))Reach=Reach*Ref.GetRefBonePose()[Up];
					const FVector Mine=(Reach*B.RestCS[I]).GetLocation()-B.RestCS[I].GetLocation(),Want=World[T->From[Next]].GetLocation()-World[Src].GetLocation();
					if(Mine.IsNearlyZero(.01)||Want.IsNearlyZero(.01))continue;
					B.RestCS[I].SetRotation((FQuat::FindBetweenVectors(Mine,Want)*B.RestCS[I].GetRotation()).GetNormalized());
					B.RestLocal[I]=B.RestCS[I].GetRelativeTransform(B.RestCS[B.Parent[I]]);
				}
				if(const int Hips=Ref.FindBoneIndex("pelvis"),Nape=Ref.FindBoneIndex("neck_01");!Own&&Hips>=0&&Nape>=0&&T->From[Hips]>=0&&T->From[Nape]>=0)
				{
					B.Tall=B.RestCS[Hips].GetLocation().Z/FMath::Max(1.,World[T->From[Hips]].GetLocation().Z);
					Lift=World[T->From[Nape]].GetLocation().Z-B.RestCS[Nape].GetLocation().Z;
				}
			}
		}
	if(B.RestCS.Num()!=N)return nullptr;
	static const TCHAR* First[]={TEXT("Idle_Loop"),TEXT("Walk_Loop"),TEXT("Jog_Fwd_Loop"),TEXT("Sprint_Loop"),TEXT("Jump_Start"),TEXT("Jump_Loop"),TEXT("Jump_Land"),
		TEXT("Crouch_Idle_Loop"),TEXT("Crouch_Fwd_Loop"),TEXT("PickUp_Table"),TEXT("Interact"),TEXT("Punch_Jab"),TEXT("Punch_Cross"),TEXT("Sword_Idle"),TEXT("Swim_Idle_Loop"),TEXT("Swim_Fwd_Loop")};
	static const TCHAR* Second[]={TEXT("Slide_Start"),TEXT("Slide_Loop"),TEXT("TreeChopping_Loop"),TEXT("Farm_Harvest")};
	for(auto* Name:First)Load(1,Name);
	for(auto* Name:Second)Load(2,Name);
	for(auto& [Name,K]:B.Clips)if(auto* R=Rests.Find(K.Seq->GetSkeleton()))K.Rest=*R;
	for(auto It=B.Clips.CreateIterator();It;++It)if(!It.Value().Rest.Num())It.RemoveCurrent();
	if(!B.Clips.Contains("Idle_Loop"))return nullptr;
	auto Bone=[&](const TCHAR* Name){return Ref.FindBoneIndex(Name);};
	B.Pelvis=Bone(TEXT("pelvis"));B.Neck=Bone(TEXT("neck_01"));
	const int Spine=Bone(TEXT("spine_01"));
	for(int I=0;I<N;I++)B.Upper.Add(I==Spine||(B.Parent[I]>=0&&B.Upper[B.Parent[I]]));
	for(int Side=0;Side<2;Side++)
	{
		const TCHAR* E=Side?TEXT("l"):TEXT("r");
		int J=0;
		for(auto* Name:{TEXT("upperarm"),TEXT("lowerarm"),TEXT("hand")})B.Arm[Side][J++]=Bone(*FString::Printf(TEXT("%s_%s"),Name,E));
		for(auto* Name:{TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky"),TEXT("thumb")})
			for(int K=1;K<4;K++)if(const int I=Bone(*FString::Printf(TEXT("%s_%02d_%s"),Name,K,E));I>=0)B.Digits[Side].Add(I);
		const int Hand=B.Arm[Side][2],Knuckle=Bone(*FString::Printf(TEXT("middle_01_%s"),E));
		if(Hand<0||Knuckle<0||B.Arm[Side][0]<0||B.Arm[Side][1]<0)return nullptr;
		// What a hand holds, in the T pose: X along the fingers, Z out of the fist on the first finger's side, the
		// middle of the palm 3 cm under the knuckles' line. GenesisPose gives each grip in this same frame.
		const FVector At=B.RestCS[Hand].GetLocation(),Along=B.RestCS[Knuckle].GetLocation()-At;
		const FTransform Grip(FRotationMatrix::MakeFromXZ(Along,FVector(0,1,0)).ToQuat(),At+Along*.7f-FVector(0,0,3));
		B.HandInGrip[Side]=B.RestCS[Hand].GetRelativeTransform(Grip);
	}
	// The chopping clip has the same tight curl as a punch. Open the base joints
	// around the handle, especially the shorter little finger. All angles are
	// about the shaft in hand space, converted to each joint's parent frame.
	Sample(B,B.Clips["Idle_Loop"],0,B.Loose);
	B.Knuckles=B.Fist=B.Loose;
	const FGXClip* Hold=B.Clips.Find("Punch_Jab");
	if(!Hold)Hold=B.Clips.Find("Sword_Idle");
	if(!Hold)Hold=B.Clips.Find("TreeChopping_Loop");
	if(Hold)
	{
		FGXPose Closed;
		Sample(B,*Hold,0,Closed);
		B.Knuckles=Closed;
		for(int Side=0;Side<2;Side++)
		{
			for(int I:B.Digits[Side])B.Fist[I]=Closed[I];
			const FVector Axis=B.HandInGrip[Side].InverseTransformVectorNoScale(FVector::UpVector);
			const int Hand=B.Arm[Side][2];
			auto OpenJoint=[&](const TCHAR* Finger,double Angle)
			{
				const int I=Bone(*FString::Printf(TEXT("%s_01_%s"),Finger,Side?TEXT("l"):TEXT("r")));
				if(I<0)return;
				// A MetaHuman finger hangs from a bone in the palm, not from the hand itself.
				const bool Palm=B.Parent[I]!=Hand;
				if(Palm&&B.Parent[B.Parent[I]]!=Hand)return;
				const FQuat Turn(Palm?B.RestLocal[B.Parent[I]].GetRotation().UnrotateVector(Axis):Axis,FMath::DegreesToRadians(Side?-Angle:Angle));
				B.Fist[I].SetRotation((Turn*Closed[I].GetRotation()).GetNormalized());
			};
			OpenJoint(TEXT("index"),8);
			OpenJoint(TEXT("middle"),7);
			OpenJoint(TEXT("ring"),12);
			OpenJoint(TEXT("pinky"),23);
		}
	}
	// The wider pick handle needs extra clearance at the second knuckle.
	B.WideGrip=B.Fist;
	for(int Side=0;Side<2;Side++)
	{
		const FVector Axis=B.HandInGrip[Side].InverseTransformVectorNoScale(FVector::UpVector);
		for(const TCHAR* Finger:{TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")})
		{
			const int I=Bone(*FString::Printf(TEXT("%s_02_%s"),Finger,Side?TEXT("l"):TEXT("r")));
			if(I<0||B.Parent[I]<0)continue;
			const FQuat Base=B.Fist[B.Parent[I]].GetRotation();
			const FQuat Turn(Base.UnrotateVector(Axis),FMath::DegreesToRadians(Side?-14.:14.));
			B.WideGrip[I].SetRotation((Turn*B.Fist[I].GetRotation()).GetNormalized());
		}
	}
	Wrap(B,1.5f,B.Fist,FVector2D(1.85,0));
	Wrap(B,1.5f,B.WideGrip,FVector2D(1.65,.30));
	return Made;
}

void UGenesisSession::MakeBody()
{
	if(FParse::Param(FCommandLine::Get(),TEXT("wwoldhands")))return;
	// The player's character (Tools/character_import.py; its licence keeps it out of the repository) brings its own clothes,
	// gloves and hands. Without it, the owner's MetaHuman body and its techwear outfit (Content/Outfits, not in the repository; Tools/outfit_import.py
	// makes the outfit's mesh). Without them, or with -wwmannequin, the library's own mannequin.
	const bool Plain=FParse::Param(FCommandLine::Get(),TEXT("wwmannequin"));
	auto* Skin=Plain?nullptr:LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Genesis/Character/Survivor.Survivor"),nullptr,LOAD_NoWarn|LOAD_Quiet);
	bOwnHands=Skin!=nullptr;
	if(!Skin&&!Plain)Skin=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Outfits/techwearOutfit/techwearOutfit/Meshes/bodyShapeG_CombinedSkelMesh.bodyShapeG_CombinedSkelMesh"));
	auto* Wear=Skin&&!bOwnHands?LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Genesis/Outfit/Techwear.Techwear")):nullptr;
	const bool Own=!Skin; // the mannequin is the clips' own rig
	if(!Skin)Skin=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Genesis/Arms/UAL2/UAL2/SkeletalMeshes/UAL2.UAL2"));
	if(!Skin)return;
	float Lift=0;
	Rig=BonesOf(Skin,Own,Lift);
	if(!Rig)return;
	auto& B=*Rig;
	const int N=B.Parent.Num();
	Body=NewObject<UPoseableMeshComponent>(C);
	Body->SetupAttachment(C->GetCapsuleComponent());
	Body->SetSkinnedAssetAndUpdate(Skin);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetGenerateOverlapEvents(false);
	Body->SetOnlyOwnerSee(true);
	Body->SetCastShadow(false);
	Body->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	// The mannequin faces +Y and stands on its origin; the hips sit a little behind the eyes, or the chest fills the view.
	Body->SetRelativeLocationAndRotation(FVector(-24,0,Lift-C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),FRotator(0,-90,0));
	Body->SetVisibility(false);
	Body->RegisterComponent();
	// The mannequin comes in training yellow and pink. It wears the work suit's dark hide instead, the joints a shade lighter.
	if(auto* Hide=bOwnHands?nullptr:LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/Hands/Materials/M_Glove.M_Glove")))
		for(int I=0;I<Body->GetNumMaterials();I++)
		{
			auto* Suit=UMaterialInstanceDynamic::Create(Hide,C);
			Suit->SetVectorParameterValue("Tint",I?FLinearColor(.1f,.1f,.11f):FLinearColor(.06f,.065f,.07f));
			Body->SetMaterial(I,Suit);
		}
	if(!Own)Body->HideBoneByName("head",PBO_None); // the eyes are inside it
	if(Wear)
	{
		// The clothes follow the body bone for bone, by name.
		auto* Suit=NewObject<USkeletalMeshComponent>(C);
		Suit->SetupAttachment(Body);
		Suit->SetSkeletalMeshAsset(Wear);
		Suit->SetLeaderPoseComponent(Body);
		Suit->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Suit->SetGenerateOverlapEvents(false);
		Suit->SetOnlyOwnerSee(true);
		Suit->SetCastShadow(false);
		Suit->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		Suit->SetVisibility(false);
		Suit->RegisterComponent();
	}
	// Two more of the same body, both whole: one nobody sees throws the player's shadow on the ground, the other stands in
	// the suit window.
	auto Copy=[&]
	{
		auto* K=NewObject<UPoseableMeshComponent>(C);
		K->SetSkinnedAssetAndUpdate(Skin);
		K->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		K->SetGenerateOverlapEvents(false);
		for(int I=0;I<Body->GetNumMaterials();I++)K->SetMaterial(I,Body->GetMaterial(I));
		return K;
	};
	Shade=Copy();
	Shade->SetupAttachment(C->GetCapsuleComponent());
	Shade->SetRelativeTransform(Body->GetRelativeTransform());
	Shade->SetOwnerNoSee(true);
	Shade->SetCastShadow(true);
	Shade->bCastHiddenShadow=true;
	Shade->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::WorldSpaceRepresentation);
	Shade->RegisterComponent();
	if(bOwnHands)
	{
		Figure=Copy();
		Figure->SetupAttachment(C->Camera);
		Figure->SetOnlyOwnerSee(true);
		Figure->SetCastShadow(false);
		Figure->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		Figure->SetVisibility(false);
		Figure->RegisterComponent();
	}
	B.Pose=B.RestLocal;
	int Bound=0;
	for(int I=0;I<N;I++)Bound+=B.Clips["Idle_Loop"].From[I]>=0;
	const FVector HandR=B.RestCS[B.Arm[0][2]].GetLocation(),HandL=B.RestCS[B.Arm[1][2]].GetLocation();
	UE_LOG(LogTemp,Display,TEXT("WW body: ready, %s%s, %d bones (%d driven), %d clips, hips x%.2f, lift %.1f, T pose hands %s | %s"),*Skin->GetName(),Wear?TEXT(" + outfit"):TEXT(""),N,Bound,B.Clips.Num(),B.Tall,Lift,*HandR.ToCompactString(),*HandL.ToCompactString());
}

// The suit window: the character at ease, as tall as the window, turned by the mouse.
void UGenesisSession::PoseFigure(const FQuat& Turn)
{
	auto& B=*Rig;
	const FGXClip& K=B.Clips["Idle_Loop"];
	Sample(B,K,FMath::Fmod(S->Time,K.Length),B.Next);
	for(int I=0;I<B.Next.Num()&&I<Figure->BoneSpaceTransforms.Num();I++)Figure->BoneSpaceTransforms[I]=B.Next[I];
	Figure->MarkRefreshTransformDirty();
	Figure->SetRelativeTransform(FTransform(Turn,FVector(65,-18,-30),FVector(.35)));
}

void UGenesisSession::PoseBody(float Dt,const FTransform* Grip,const bool* Shown,const bool* OnShaft,bool Seen)
{
	auto& B=*Rig;
	if(Body->IsVisible()!=Seen)Body->SetVisibility(Seen,true);
	if(!Seen)return;
	auto* M=C->GetCharacterMovement();
	const float V=C->GetVelocity().Size2D();
	auto Clip=[&](FName Name){return B.Clips.Find(Name);};
	// On the ground: stand, walk, jog and sprint by speed. The three gaits share one stride so they blend foot on foot.
	const float Stops[]={0,.45f*C->WalkSpeed,C->WalkSpeed,C->SprintSpeed};
	static const FName Gait[]={"Idle_Loop","Walk_Loop","Jog_Fwd_Loop","Sprint_Loop"};
	int G=0;while(G<2&&V>Stops[G+1])G++;
	const float W=FMath::Clamp((V-Stops[G])/(Stops[G+1]-Stops[G]),0.f,1.f);
	const FGXClip *A=Clip(Gait[G]),*Z=Clip(Gait[G+1]);
	B.Idle+=Dt;
	B.Phase=FMath::Frac(B.Phase+Dt*(Z?FMath::Lerp(G&&A?1/A->Length:1/Z->Length,1/Z->Length,W):1));
	auto Looped=[&](const FGXClip& K){return &K==Clip(Gait[0])?FMath::Fmod(B.Idle,K.Length):B.Phase*K.Length;};
	FGXPose& P=B.Pose;
	if(A)Sample(B,*A,Looped(*A),P);
	if(Z&&W>0){Sample(B,*Z,Looped(*Z),B.Next);Mix(P,B.Next,W);}
	auto Lay=[&](FName Name,float Time,float Weight,bool Top=false)
	{
		if(Weight<=.001f)return;
		if(auto* K=Clip(Name)){Sample(B,*K,Time,B.Next);Mix(P,B.Next,Weight,Top?&B.Upper:nullptr);}
	};
	auto Ease=[&](float& Now,bool On,float Rate){Now=FMath::FInterpTo(Now,On?1.f:0.f,Dt,Rate);return Now;};
	// Ducked (crouch held at a walk or standing).
	if(Ease(B.Duck,C->bDuck||bResting,bResting?3.f:9.f)>0)
		{
		const FName Name=V>40?"Crouch_Fwd_Loop":"Crouch_Idle_Loop";
		if(auto* K=Clip(Name))Lay(Name,FMath::Fmod(B.Idle,K->Length),B.Duck);
	}
	// Sliding: the drop, then the held slide.
	B.SlideTime=C->Slide>0?B.SlideTime+Dt:0;
	if(Ease(B.Slide,C->Slide>0,12)>0)
	{
		const FGXClip *In=Clip("Slide_Start"),*Hold=Clip("Slide_Loop");
		if(In&&B.SlideTime<In->Length&&C->Slide>0)Lay("Slide_Start",B.SlideTime,B.Slide);
		else if(Hold)Lay("Slide_Loop",FMath::Fmod(B.Idle,Hold->Length),B.Slide);
	}
	// Off the ground: the push-off, the fall, and the landing after a real fall.
	const bool Landed=M->IsMovingOnGround()||M->MovementMode==MOVE_None;
	B.AirTime=Landed||C->bSwim?0:B.AirTime+Dt;
	if(C->bSwim)B.Fell=false;
	if(B.AirTime>.2f)B.Fell=true;
	if(Ease(B.Air,!Landed&&!C->bSwim,11)>0)
	{
		const FGXClip *Off=Clip("Jump_Start"),*Fall=Clip("Jump_Loop");
		if(Off&&B.AirTime<Off->Length&&!Landed)Lay("Jump_Start",B.AirTime,B.Air);
		else if(Fall)Lay("Jump_Loop",FMath::Fmod(B.Idle,Fall->Length),B.Air);
	}
	if(Landed&&B.Fell)
	{
		if(auto* K=Clip("Jump_Land");K&&C->OnGround<K->Length&&C->Slide<=0)Lay("Jump_Land",C->OnGround,1-FMath::SmoothStep(.5f*K->Length,K->Length,C->OnGround));
		else B.Fell=false;
	}
	// In the water: the legs tread, and stretch out behind the further the faster it goes. The neck stays where the eyes are.
	if(Ease(B.Swim,C->bSwim,6)>.001f)
	{
		if(auto* K=Clip("Swim_Idle_Loop"))Lay("Swim_Idle_Loop",FMath::Fmod(B.Idle,K->Length),B.Swim);
		if(auto* K=Clip("Swim_Fwd_Loop"))Lay("Swim_Fwd_Loop",FMath::Fmod(B.Idle,K->Length),B.Swim*.55f*FMath::Clamp(V/150,0.f,1.f));
		if(const int Hips=Body->GetSkinnedAsset()->GetRefSkeleton().FindBoneIndex("pelvis");Hips>0&&B.Neck>=0&&P.IsValidIndex(Hips))
		{
			FTransform At=P[B.Neck];
			for(int Up=B.Parent[B.Neck];Up>=0;Up=B.Parent[Up])At=At*P[Up];
			FTransform Above=FTransform::Identity;
			for(int Up=B.Parent[Hips];Up>=0;Up=B.Parent[Up])Above=Above*P[Up];
			P[Hips].AddToTranslation(Above.InverseTransformVector(B.RestCS[B.Neck].GetLocation()-At.GetLocation())*B.Swim);
		}
	}
	// Work: the body above the hips swings with the axe, bends to what is picked up, reaches to what is built.
	const bool Working=Action>0&&ActionLength>0&&!Pending.IsNone();
	if(Working)B.Doing=Pending;
	if(Ease(B.Act,Working,12)>0)
	{
		const float Done=Working?1-Action/ActionLength:1;
		if(B.Doing=="Punch")
		{
			const FName Hit=JabLeft?"Punch_Jab":"Punch_Cross";
			if(auto* K=Clip(Hit))Lay(Hit,Done*K->Length,B.Act,true);
		}
		else if(B.Doing=="Chop")
		{
			// The clip strikes at about a quarter of its loop; the tool here strikes at 57 % of the action.
			if(auto* K=Clip("TreeChopping_Loop"))Lay("TreeChopping_Loop",FMath::Frac(Done<.57f?FMath::Lerp(.7f,1.27f,Done/.57f):FMath::Lerp(.27f,.7f,(Done-.57f)/.43f))*K->Length,B.Act,true);
		}
		else
		{
			const FName Name=B.Doing=="Grab"?"PickUp_Table":"Interact";
			if(auto* K=Clip(Name))Lay(Name,Done*K->Length,B.Act,true);
		}
	}
	// Fingers: loose at rest, closed round a tool or into a running fist.
	const bool UsePick=S->Held=="Pick"&&C->ToolMesh->IsVisible();
	const FGXPose& Closed=Pending=="Punch"?B.Knuckles:UsePick?B.WideGrip:B.Fist;
	for(int Side=0;Side<2;Side++)for(int I:B.Digits[Side])
		P[I].SetRotation(FQuat::Slerp(B.Loose[I].GetRotation(),Closed[I].GetRotation(),Curl[Side]));
	// The arms: shoulder, elbow and wrist solved to the grip in front of the camera.
	TArray<FTransform> World;World.SetNum(P.Num());
	for(int I=0;I<P.Num();I++)World[I]=B.Parent[I]<0?P[I]:P[I]*World[B.Parent[I]];
	const FTransform View=C->Camera->GetComponentTransform().GetRelativeTransform(Body->GetComponentTransform());
	for(int Side=0;Side<2;Side++)
	{
		const int *J=B.Arm[Side],Clavicle=B.Parent[J[0]];
		if(!Shown[Side]){P[J[0]].SetScale3D(FVector(.001));continue;} // an arm out of use is not drawn
		P[J[0]].SetScale3D(FVector(1));
		// The centre of the curled fingers sits forward of the relaxed palm.
		FTransform Palm=B.HandInGrip[Side];
		const FVector Centre=UsePick?FVector(1.65,Side?-.30:.30,-.85):FVector(1.85,0,-.85);
		Palm.AddToTranslation(-Centre*Curl[Side]);
		const FVector Hold=(Grip[Side]*View).GetLocation(),Shaft=View.TransformVectorNoScale(C->ToolMesh->GetRelativeRotation().Quaternion().GetUpVector());
		const FVector Pole=View.TransformPosition(FVector(0,Side?-20:20,-70)); // under the shoulder: out at 47 the forearms came in sideways
		FTransform Hand,Root,Joint,End;
		FQuat Swing,Twist,Straight;
		// The arm for a hand turned by Turn round the shaft and an elbow swung by Out about the line from shoulder to hand.
		auto Solve=[&](double Turn,double Out,const FQuat& Give)
		{
			Hand=Palm*(Grip[Side]*View);
			const FQuat Slid=Give*FQuat(Shaft,Turn);
			Hand=FTransform(Slid*Hand.GetRotation(),Hold+Slid.RotateVector(Hand.GetLocation()-Hold));
			Root=World[J[0]];Joint=World[J[1]];End=World[J[2]];
		// The elbow pole follows the camera so pitching down keeps the elbows out of view.
		// Follow long reaches with the shoulder before the elbow locks. Stretching
		// the arm used to leave the wrist behind the tool at the end of a strike.
		const FVector ToHand=Hand.GetLocation()-Root.GetLocation();
		const double ReachLimit=.96*((Joint.GetLocation()-Root.GetLocation()).Size()+
			(End.GetLocation()-Joint.GetLocation()).Size());
		if(ToHand.Size()>ReachLimit)
		{
			const FVector Follow=ToHand-ToHand.GetSafeNormal()*ReachLimit;
			Root.AddToTranslation(Follow);
			Joint.AddToTranslation(Follow);
			End.AddToTranslation(Follow);
		}
		const FQuat Aside((Hand.GetLocation()-Root.GetLocation()).GetSafeNormal(),Out);
		AnimationCore::SolveTwoBoneIK(Root,Joint,End,Root.GetLocation()+Aside.RotateVector(Pole-Root.GetLocation()),Hand.GetLocation(),false,1.,1.);
		End.SetRotation(Hand.GetRotation());
		// A hand turned far round its forearm wrung the wrist flat. The forearm takes most of that turn, as a real one does.
		Straight=Joint.GetRotation()*B.RestLocal[J[2]].GetRotation(); // the hand in line with the forearm
		(End.GetRotation()*Straight.Inverse()).ToSwingTwist((End.GetLocation()-Joint.GetLocation()).GetSafeNormal(),Swing,Twist);
		if(Swing.W<0)Swing=FQuat(-Swing.X,-Swing.Y,-Swing.Z,-Swing.W);
		if(Twist.W<0)Twist=FQuat(-Twist.X,-Twist.Y,-Twist.Z,-Twist.W);
		};
		// A wrist folds about forty degrees before it looks broken. The hand used to stop there and leave the shaft: at the
		// bite the fingers stood centimetres off it. A closed hand is free to slide round the shaft, and the elbow to swing
		// out, so both look for the place where the wrist need not fold that far.
		static constexpr double Fold=.68;
		double &Turn=B.Turn[Side],&Out=B.Out[Side];
		if(OnShaft[Side])
		{
			auto Cost=[&](double T,double O)
			{
				Solve(T,O,FQuat::Identity);
				const double Over=FMath::Max(0.,Swing.GetAngle()-Fold+.06),Wrung=FMath::Max(0.,Twist.GetAngle()-1.6);
				return 40*Over*Over+4*Wrung*Wrung+.25*T*T+.5*O*O+(FMath::Abs(T)>1.6?9:0)+(FMath::Abs(O)>1.1?9:0);
			};
			// The whole range is looked over each time, or after a blow the hand would stay where the nearest good place was;
			// a place near the present one wins a tie. Then the hand goes there, no faster than a hand does.
			double T=0,O=0,Best=1e9;const double Began=FPlatformTime::Seconds();
			auto Try=[&](double T2,double O2){const double Now=Cost(T2,O2)+.05*(FMath::Square(T2-Turn)+FMath::Square(O2-Out));if(Now<Best){Best=Now;T=T2;O=O2;}};
			for(int I=-6;I<=6;I++)for(int K=-4;K<=4;K++)Try(I*.26,K*.26);
			for(double Step:{.13,.065,.03,.015}){const double T1=T,O1=O;Try(T1+Step,O1);Try(T1-Step,O1);Try(T1,O1+Step);Try(T1,O1-Step);}
			const float Soft=FMath::Min(Dt,.025f);Turn=FMath::FInterpTo(Turn,T,Soft,22);Out=FMath::FInterpTo(Out,O,Soft,22); // a slow frame must not snap the hand round
			UE_LOG(LogTemp,VeryVerbose,TEXT("GENESIS slide %d blow %.2f turn %.0f to %.0f, elbow %.0f to %.0f, %.0f us"),Side,Action>0?1-Action/ActionLength:0.f,FMath::RadiansToDegrees(Turn),FMath::RadiansToDegrees(T),FMath::RadiansToDegrees(Out),FMath::RadiansToDegrees(O),(FPlatformTime::Seconds()-Began)*1e6);
		}
		else{Turn=FMath::FInterpTo(Turn,0.,Dt,12);Out=FMath::FInterpTo(Out,0.,Dt,12);}
		Solve(OnShaft[Side]?Turn:0,Out,FQuat::Identity);
		if(Swing.GetAngle()>Fold)
		{
			// What is still too much: the grip gives, about the point of the shaft in the palm and not about the wrist.
			const FQuat Stopped=FQuat(Swing.GetRotationAxis(),Fold)*Twist*Straight;
			if(OnShaft[Side])Solve(Turn,Out,Stopped*End.GetRotation().Inverse());
			else End.SetRotation(Stopped);
		}
		Joint.SetRotation(FQuat::Slerp(FQuat::Identity,Twist,.65f)*Joint.GetRotation());
		P[J[0]]=Root.GetRelativeTransform(World[Clavicle]);
		P[J[1]]=Joint.GetRelativeTransform(Root);
		P[J[2]]=End.GetRelativeTransform(Joint);
	}
	// A jump tucks the body, a landing folds it forward and down. The eyes go with the neck, or the chest swallows the view.
	FVector Sunk=FVector::ZeroVector;
	if(B.Neck>=0&&B.Swim<.01f&&(!Landed||B.Fell))
	{
		FTransform At=P[B.Neck];
		for(int Up=B.Parent[B.Neck];Up>=0;Up=B.Parent[Up])At=At*P[Up];
		const FVector Off=At.GetLocation()-B.RestCS[B.Neck].GetLocation(); // the body faces +Y
		Sunk=FVector(FMath::Clamp(Off.Y*1.25,0.,60.),0,FMath::Clamp(-Off.Z,0.,80.)); // a little ahead of the neck: the collar stays behind the eyes
	}
	C->BodyDrop=FMath::VInterpTo(C->BodyDrop,Sunk,Dt,14);
	if(Shade)
	{
		for(int I=0;I<P.Num()&&I<Shade->BoneSpaceTransforms.Num();I++)Shade->BoneSpaceTransforms[I]=P[I];
		for(int Side=0;Side<2;Side++)Shade->BoneSpaceTransforms[B.Arm[Side][0]].SetScale3D(FVector(1)); // an arm out of view still has a shadow
		Shade->MarkRefreshTransformDirty();
	}
	if(B.Neck>=0)P[B.Neck].SetScale3D(FVector(.001)); // the camera is the head
	for(int I=0;I<P.Num()&&I<Body->BoneSpaceTransforms.Num();I++)Body->BoneSpaceTransforms[I]=P[I];
	Body->MarkRefreshTransformDirty();
}

// ---- the friend (GenesisCoop.cpp): the same body and the same clips, moved by what their PC tells twenty times a second
extern FTransform GXInHand(FName Tool);
extern UPointLightComponent* GXLight(AActor* On,USceneComponent* To,FVector At,float Candela,float Reach,FLinearColor Tint);
struct FGXMate
{
	FVector At=FVector::ZeroVector;
	float Yaw=0,Phase=0,Idle=0,Duck=0,Swim=0,Air=0,Act=0,Lie=0,Pitch=0;
	FName Doing,Tool;
	FGXPose Pose,Next;
	TSharedPtr<FGXBody> Bones; // their own; none while they wear the player's body
};
// The jackets (UWWUserSettings::Jacket). Orange and blue are not among them: those are Nigar's and Rauf's.
// The cloth in the picture is grey, .28 on the mean: each is the colour wanted over that.
static const FLinearColor GXJackets[]={{.36f,.61f,.18f},{1.07f,.125f,.107f},{1.64f,.96f,.125f},{.71f,.71f,.75f},{.46f,.25f,.125f},{.46f,.16f,.71f}};
void UGenesisSession::MateTick(float Dt)
{
	const auto& Co=FGXCoop::Get();
	if (!Co.Two()||Co.TheyAt<=0||!Rig||!Shade)
	{
		if (Mate.IsValid()) Mate->Destroy();
		bFellThere=false;Mate.Reset();MateRig.Reset();MateBody=nullptr;MateTool=nullptr;MateLamp=nullptr;
		return;
	}
	const auto& They=Co.They;
	if (!Mate.IsValid())
	{
		// A person of their own (Tools/people_import.py), in the jacket they chose. Without it: the player's body once more.
		auto* Look=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Genesis/People/GX_Mate.GX_Mate"),nullptr,LOAD_NoWarn|LOAD_Quiet);
		float Lower=0;
		TSharedPtr<FGXBody> Bones;
		if (Look) Bones=BonesOf(Look,false,Lower);
		USkinnedAsset* Wears=Shade->GetSkinnedAsset();
		if (Bones) Wears=Look;
		auto* A=C->GetWorld()->SpawnActor<AActor>();
		if (!A) return;
		auto* Root=NewObject<USceneComponent>(A);
		A->SetRootComponent(Root);Root->RegisterComponent();
		MateBody=NewObject<UPoseableMeshComponent>(A);
		MateBody->SetSkinnedAssetAndUpdate(Wears);
		if (!Bones) for (int32 I=0;I<Shade->GetNumMaterials();I++) MateBody->SetMaterial(I,Shade->GetMaterial(I));
		else for (int32 I=0;I<MateBody->GetNumMaterials();I++)
			if (auto* Cloth=MateBody->GetMaterial(I);Cloth&&Cloth->GetName().Contains(TEXT("Jacket")))
			{
				auto* Dyed=UMaterialInstanceDynamic::Create(Cloth,A);
				Dyed->SetVectorParameterValue("Tint",GXJackets[FMath::Clamp(Co.Jacket,0,int32(UE_ARRAY_COUNT(GXJackets))-1)]);
				MateBody->SetMaterial(I,Dyed);
			}
		MateBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		MateBody->SetGenerateOverlapEvents(false);
		MateBody->SetupAttachment(Root);
		MateBody->SetRelativeRotation(FRotator(0,-90,0)); // it faces +Y and stands on its origin
		MateBody->RegisterComponent();
		MateTool=NewObject<UStaticMeshComponent>(A);
		MateTool->SetMobility(EComponentMobility::Movable);
		MateTool->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		MateTool->SetupAttachment(MateBody);
		MateTool->RegisterComponent();
		MateLamp=GXLight(A,Root,FVector(34,30,95),11,1600,FLinearColor(1,.66f,.34f));
		Mate=A;
		MateRig=MakeShared<FGXMate>();
		MateRig->At=They.At;MateRig->Yaw=They.Yaw;MateRig->Bones=Bones;
		UE_LOG(LogTemp,Display,TEXT("GENESIS friend's body: %s, %d bones, jacket %d"),*Wears->GetName(),Bones?Bones->Parent.Num():Rig->Parent.Num(),Co.Jacket);
	}
	auto& M=*MateRig;
	const auto& B=M.Bones?*M.Bones:*Rig;
	// Where they are by now, from where they were and how they went; what is still off is made good over a few frames.
	const double Old=FMath::Min(FPlatformTime::Seconds()-Co.TheyAt,.25);
	const FVector Want=They.At+They.Go*Old;
	M.At=FVector::DistSquared(M.At,Want)>600.*600?Want:FMath::VInterpTo(M.At,Want,Dt,14);
	if (They.Bits&FGXStand::Drives) // held by what carries them, not a step behind it
	{
		const float Tall=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		if (Vessel.IsValid()&&FVector::DistSquared2D(Vessel->GetActorLocation(),They.At)<500.*500) M.At+=(Vessel->GetActorLocation()-S->BoatAt)*FVector(1,1,0)*FMath::Min(1.f,Dt*8);
		for (const auto& R:Rigs) if (R.Body.IsValid()&&FVector::DistSquared2D(R.At,They.At)<500.*500) M.At=R.Body->GetActorTransform().TransformPosition(FVector(-26,-34,84))-FVector(0,0,Tall);
	}
	M.Yaw+=FMath::FindDeltaAngleDegrees(M.Yaw,They.Yaw)*FMath::Min(1.f,Dt*12);
	M.Pitch=FMath::FInterpTo(M.Pitch,FMath::Clamp(They.Pitch,-60.f,55.f),Dt,12);
	auto Is=[&](uint8 Bit){return (They.Bits&Bit)!=0;};
	auto Ease=[&](float& Now,bool On,float Rate){Now=FMath::FInterpTo(Now,On?1.f:0.f,Dt,Rate);return Now;};
	Ease(M.Lie,Is(FGXStand::Lies)||Is(FGXStand::Hurt),4);
	if (const bool bNow=Is(FGXStand::Hurt);bNow!=bFellThere)
	{
		bFellThere=bNow;
		if (bNow&&Alive())
		{
			Self("friend.down");
			Feedback(FString::Printf(TEXT("%s %s"),*Co.Friend,*Tr(TEXT("yerə yıxıldı. Yanına çat və E düyməsini basılı saxla"),TEXT("is down. Get there and hold E"),TEXT("yere yığıldı. Yanına git ve E tuşunu basılı tut"))));ToastTime=8;
			C->Sound(C->UiSelect,1.f);
		}
	}
	Mate->SetActorLocationAndRotation(M.At+FVector(0,0,14*M.Lie),FRotator(88*M.Lie,M.Yaw,0));
	if (MateLamp->IsVisible()!=Is(FGXStand::Lamp)) MateLamp->SetVisibility(Is(FGXStand::Lamp));
	if (FVector::DistSquared(M.At,C->GetActorLocation())>25000.*25000) return; // a dot on a hillside: it stands as it stood

	const float V=float(They.Go.Size2D());
	auto Clip=[&](FName Name){return B.Clips.Find(Name);};
	const float Stops[]={0,.45f*C->WalkSpeed,C->WalkSpeed,C->SprintSpeed};
	static const FName Gait[]={"Idle_Loop","Walk_Loop","Jog_Fwd_Loop","Sprint_Loop"};
	int32 G=0;while (G<2&&V>Stops[G+1]) G++;
	const float W=FMath::Clamp((V-Stops[G])/(Stops[G+1]-Stops[G]),0.f,1.f);
	const FGXClip *A=Clip(Gait[G]),*Z=Clip(Gait[G+1]);
	M.Idle+=Dt;
	const float Before=M.Phase;
	M.Phase=FMath::Frac(M.Phase+Dt*(Z?FMath::Lerp(G&&A?1/A->Length:1/Z->Length,1/Z->Length,W):1));
	auto Looped=[&](const FGXClip& K){return &K==Clip(Gait[0])?FMath::Fmod(M.Idle,K.Length):M.Phase*K.Length;};
	auto& P=M.Pose;
	P=B.RestLocal;
	if (A) Sample(B,*A,Looped(*A),P);
	if (Z&&W>0) {Sample(B,*Z,Looped(*Z),M.Next);Mix(P,M.Next,W);}
	auto Lay=[&](FName Name,float Time,float Weight,bool Top=false)
	{
		if (Weight<=.001f) return;
		if (const auto* K=Clip(Name)) {Sample(B,*K,Time,M.Next);Mix(P,M.Next,Weight,Top?&B.Upper:nullptr);}
	};
	auto Round=[&](FName Name,float Weight){if (const auto* K=Clip(Name)) Lay(Name,FMath::Fmod(M.Idle,K->Length),Weight);};
	Round(V>40?"Crouch_Fwd_Loop":"Crouch_Idle_Loop",Ease(M.Duck,Is(FGXStand::Duck),9));
	Round("Jump_Loop",Ease(M.Air,Is(FGXStand::Air),11));
	Round(V>40?"Swim_Fwd_Loop":"Swim_Idle_Loop",Ease(M.Swim,Is(FGXStand::Swim),6));
	const bool Works=They.Long>0&&!They.Doing.IsNone();
	if (Works) M.Doing=They.Doing;
	if (Ease(M.Act,Works,12)>0)
	{
		const float Part=Works?FMath::Clamp(float(They.Done+FPlatformTime::Seconds()-Co.TheyAt)/They.Long,0.f,1.f):1;
		const bool Chops=M.Doing=="Chop";
		const FName Name1=Chops?"TreeChopping_Loop":M.Doing=="Punch"?"Punch_Jab":M.Doing=="Grab"?"PickUp_Table":"Interact";
		if (const auto* K=Clip(Name1)) // the clip strikes at a quarter of its loop, the tool at 57 % of the blow
			Lay(Name1,(Chops?FMath::Frac(Part<.57f?FMath::Lerp(.7f,1.27f,Part/.57f):FMath::Lerp(.27f,.7f,(Part-.57f)/.43f)):Part)*K->Length,M.Act,true);
	}
	// The head follows the eyes, and the fingers close round what is held.
	if (B.Neck>=0&&M.Lie<.1f)
	{
		FQuat Above=FQuat::Identity;
		for (int32 Up=B.Parent[B.Neck];Up>=0;Up=B.Parent[Up]) Above=P[Up].GetRotation()*Above;
		const FQuat Nod(FVector::ForwardVector,FMath::DegreesToRadians(M.Pitch*.7f)); // the body faces +Y: its left and right lie along X
		P[B.Neck].SetRotation((Above.Inverse()*Nod*Above*P[B.Neck].GetRotation()).GetNormalized());
	}
	const bool Tool1=They.Held=="Axe"||They.Held=="Pick"||They.Held=="Hammer",Holds=Tool1&&!Is(FGXStand::Swim)&&!Is(FGXStand::Lies);
	if (Holds) for (int32 I:B.Digits[0]) P[I].SetRotation((They.Held=="Pick"?B.WideGrip:B.Fist)[I].GetRotation());
	for (int32 I=0;I<P.Num()&&I<MateBody->BoneSpaceTransforms.Num();I++) MateBody->BoneSpaceTransforms[I]=P[I];
	MateBody->MarkRefreshTransformDirty();
	if (MateTool->IsVisible()!=Holds) MateTool->SetVisibility(Holds);
	if (Holds)
	{
		if (M.Tool!=They.Held) {M.Tool=They.Held;MateTool->SetStaticMesh(Model(M.Tool));}
		FTransform Hand=P[B.Arm[0][2]];
		for (int32 Up=B.Parent[B.Arm[0][2]];Up>=0;Up=B.Parent[Up]) Hand=Hand*P[Up];
		FTransform Palm=B.HandInGrip[0];
		Palm.AddToTranslation(-FVector(1.85,0,-.85));
		MateTool->SetRelativeTransform(GXInHand(M.Tool)*(Palm.Inverse()*Hand));
	}
	if (V>60&&!Is(FGXStand::Air)&&!Is(FGXStand::Swim)&&((Before<.5f)!=(M.Phase<.5f)))
		if (const auto& Set=V>C->WalkSpeed*1.1f?C->RunSounds:C->StepSounds;!Set.IsEmpty()) WWSay(C,Set[FMath::RandHelper(Set.Num())],M.At,EWWReach::Step,Is(FGXStand::Duck)?.25f:.6f,FMath::FRandRange(.94f,1.06f));
}

// dev: -gxhands goes through the stances (empty, axe, pick; at rest, drawn back, at the bite, past it, ducked, looking
// down and up) and writes each one's body and tool, vertex by vertex as the camera has them, to Saved/Hands for
// Tools/check_hands.py. The supplied character may not be looked at by an AI, so its grip is judged by numbers.
void UGenesisSession::MeasureHands(float& Held)
{
#if WITH_EDITOR
	static const bool bOn=FParse::Param(FCommandLine::Get(),TEXT("gxhands"));
	if(!bOn||!Body||!bPlaced||Intro>0||C->GetWorld()->GetTimeSeconds()<6)return;
	struct FStance{const TCHAR* Name;const TCHAR* Tool;float At;bool Duck;float Pitch;};
	static const FStance All[]={{TEXT("empty_idle"),TEXT(""),-1,false,0},{TEXT("empty_duck"),TEXT(""),-1,true,0},{TEXT("empty_down"),TEXT(""),-1,false,-60},{TEXT("empty_up"),TEXT(""),-1,false,50},
		{TEXT("axe_idle"),TEXT("Axe"),-1,false,0},{TEXT("axe_back"),TEXT("Axe"),.34f,false,0},{TEXT("axe_bite"),TEXT("Axe"),.57f,false,0},{TEXT("axe_past"),TEXT("Axe"),.70f,false,0},{TEXT("axe_t20"),TEXT("Axe"),.20f,false,0},{TEXT("axe_t45"),TEXT("Axe"),.45f,false,0},{TEXT("axe_t52"),TEXT("Axe"),.52f,false,0},{TEXT("axe_t85"),TEXT("Axe"),.85f,false,0},{TEXT("axe_duck"),TEXT("Axe"),-1,true,0},{TEXT("axe_down"),TEXT("Axe"),-1,false,-60},
		{TEXT("pick_idle"),TEXT("Pick"),-1,false,0},{TEXT("pick_back"),TEXT("Pick"),.34f,false,0},{TEXT("pick_bite"),TEXT("Pick"),.57f,false,0},{TEXT("pick_past"),TEXT("Pick"),.70f,false,0},{TEXT("pick_t20"),TEXT("Pick"),.20f,false,0},{TEXT("pick_t45"),TEXT("Pick"),.45f,false,0},{TEXT("pick_t52"),TEXT("Pick"),.52f,false,0},{TEXT("pick_t85"),TEXT("Pick"),.85f,false,0},{TEXT("pick_duck"),TEXT("Pick"),-1,true,0},{TEXT("pick_down"),TEXT("Pick"),-1,false,-60}};
	static int32 N=0;static double Since=0;
	const double Now=C->GetWorld()->GetTimeSeconds();
	if(N>=UE_ARRAY_COUNT(All))return;
	if(Since<=0)Since=Now;
	const FStance& Q=All[N];
	S->Held=FName(Q.Tool);Held=Q.At;C->bDuck=Q.Duck;Bitten=-1;
	if(Q.At<0&&Pending=="Chop"){Action=0;Pending=NAME_None;}
	if(C->Controller)C->Controller->SetControlRotation(FRotator(Q.Pitch,C->Controller->GetControlRotation().Yaw,0));
	if(Now-Since<1.3)return;
	Body->RefreshBoneTransforms();
	const FTransform Eye=C->Camera->GetComponentTransform();
	FString Out=TEXT("{\"slots\":[");
	auto* Skin=CastChecked<USkeletalMesh>(Body->GetSkinnedAsset());
	for(int I=0;I<Body->GetNumMaterials();I++)Out+=FString::Printf(TEXT("%s[\"%s\",\"%s\"]"),I?TEXT(","):TEXT(""),*Skin->GetMaterials()[I].MaterialSlotName.ToString(),*GetNameSafe(Body->GetMaterial(I)));
	Out+=TEXT("],\"bones\":[");
	const auto& Ref=Skin->GetRefSkeleton();
	for(int I=0;I<Ref.GetNum();I++)
	{
		const FVector P=Eye.InverseTransformPosition((Body->GetComponentSpaceTransforms()[I]*Body->GetComponentTransform()).GetLocation());
		Out+=FString::Printf(TEXT("%s[\"%s\",%.3f,%.3f,%.3f]"),I?TEXT(","):TEXT(""),*Ref.GetBoneName(I).ToString(),P.X,P.Y,P.Z);
	}
	Out+=TEXT("],\"verts\":[");
	TArray<FMatrix44f> To;Body->CacheRefToLocalMatrices(To);
	const auto& Lod=Skin->GetImportedModel()->LODModels[0];
	bool bFirst=true;
	for(const auto& Part:Lod.Sections)for(const auto& V:Part.SoftVertices)
	{
		FVector3f P(0);int Most=0;double Sum=0;
		for(int K=0;K<MAX_TOTAL_INFLUENCES;K++)
		{
			if(!V.InfluenceWeights[K])continue;
			P+=FVector3f(To[Part.BoneMap[V.InfluenceBones[K]]].TransformPosition(V.Position))*float(V.InfluenceWeights[K]);
			Sum+=V.InfluenceWeights[K];
			if(V.InfluenceWeights[K]>V.InfluenceWeights[Most])Most=K;
		}
		const FVector E=Eye.InverseTransformPosition(Body->GetComponentTransform().TransformPosition(FVector(P/float(FMath::Max(1.,Sum)))));
		Out+=FString::Printf(TEXT("%s%.2f,%.2f,%.2f,%d,%d"),bFirst?TEXT(""):TEXT(","),E.X,E.Y,E.Z,int(Part.BoneMap[V.InfluenceBones[Most]]),int(Part.MaterialIndex));
		bFirst=false;
	}
	Out+=TEXT("],\"tris\":[");
	for(int I=0;I<Lod.IndexBuffer.Num();I++)Out+=FString::Printf(TEXT("%s%d"),I?TEXT(","):TEXT(""),Lod.IndexBuffer[I]);
	Out+=TEXT("],\"tool\":[");
	FString Faces;
	if(UStaticMesh* T=C->ToolMesh->IsVisible()?C->ToolMesh->GetStaticMesh():nullptr)
	{
		const auto& R=T->GetRenderData()->LODResources[0];
		for(uint32 I=0;I<R.VertexBuffers.PositionVertexBuffer.GetNumVertices();I++)
		{
			const FVector E=Eye.InverseTransformPosition(C->ToolMesh->GetComponentTransform().TransformPosition(FVector(R.VertexBuffers.PositionVertexBuffer.VertexPosition(I))));
			Out+=FString::Printf(TEXT("%s%.3f,%.3f,%.3f"),I?TEXT(","):TEXT(""),E.X,E.Y,E.Z);
		}
		for(int I=0;I<R.IndexBuffer.GetNumIndices();I++)Faces+=FString::Printf(TEXT("%s%d"),I?TEXT(","):TEXT(""),R.IndexBuffer.GetIndex(I));
	}
	const FVector A=Eye.InverseTransformPosition(ViewParts[0]->GetComponentLocation()),L=Eye.InverseTransformPosition(ViewParts[1]->GetComponentLocation());
	const FVector Up=C->Camera->GetComponentQuat().UnrotateVector(C->ToolMesh->GetUpVector());
	Out+=TEXT("],\"faces\":[")+Faces+FString::Printf(TEXT("],\"grip\":[[%.3f,%.3f,%.3f],[%.3f,%.3f,%.3f]],\"shaft\":[%.4f,%.4f,%.4f]}"),A.X,A.Y,A.Z,L.X,L.Y,L.Z,Up.X,Up.Y,Up.Z);
	FFileHelper::SaveStringToFile(Out,*(FPaths::ProjectSavedDir()/TEXT("Hands")/FString(Q.Name)+TEXT(".json")));
	UE_LOG(LogTemp,Display,TEXT("GENESIS hands: %s written, slid %.0f | %.0f, elbows out %.0f | %.0f deg"),Q.Name,FMath::RadiansToDegrees(Rig->Turn[0]),FMath::RadiansToDegrees(Rig->Turn[1]),FMath::RadiansToDegrees(Rig->Out[0]),FMath::RadiansToDegrees(Rig->Out[1]));
	N++;Since=Now;
#endif
}

#if WITH_EDITOR
#include "ChaosClothAsset/ClothAssetBase.h"
#include "Landscape.h"
#include "LandscapeInfo.h"
#include "LandscapeComponent.h"
#include "LandscapeDataAccess.h"
#include "LandscapeSubsystem.h"
#include "LandscapeEditTypes.h"
#include "ShaderCompiler.h"
#include "RenderingThread.h"
#include "EngineUtils.h"
#endif
bool UGenesisSession::ExportOutfit(UObject* Outfit, USkeletalMesh* Mesh, USkeleton* Skeleton)
{
#if WITH_EDITOR
	const auto* Cloth = Cast<UChaosClothAssetBase>(Outfit);
	if (!Mesh || (!Mesh->GetRefSkeleton().GetNum() && !(Cloth && Cloth->ExportToSkeletalMesh(*Mesh)))) return false;
	if (Skeleton) Mesh->SetSkeleton(Skeleton);
	return true;
#else
	return false;
#endif
}
bool UGenesisSession::MakeLandscape(AActor* Context, UMaterialInterface* Material, int32 Components, float Rough, float Hills, const TArray<FVector4>& Shapes)
{
#if WITH_EDITOR
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World || Components < 1) return false;
	// As the editor's own New Landscape does it: two sections of 63 quads a side per piece, one metre a quad. A height
	// of 32768 is the actor's own, and 128 steps make a metre. The ground rolls a little: a swell every sixty metres,
	// a lesser one every fourteen, a ripple every three, together never more than Rough cm from level. Past 150 m from
	// the middle, where the camp is, it also rises and falls by up to Hills cm over a few hundred metres. Shapes are
	// hand-set rises and pits: X, Y of the middle and Z the reach in cm, W the height in cm (a pit below zero); flat
	// across the inner six tenths, then eased out to the rim.
	const int32 Quads = Components * 126, Size = Quads + 1;
	TMap<FGuid, TArray<uint16>> Heights;
	TArray<uint16>& H = Heights.Add(FGuid());
	H.SetNumUninitialized(Size * Size);
	for (int32 Y = 0; Y < Size; Y++)
		for (int32 X = 0; X < Size; X++)
		{
			const FVector2D P(X + 31.7, Y + 12.3);
			const float Lay = .7f * FMath::PerlinNoise2D(P / 60.) + .23f * FMath::PerlinNoise2D(P / 14.) + .07f * FMath::PerlinNoise2D(P / 3.);
			const FVector2D At((X - Quads / 2) * 100., (Y - Quads / 2) * 100.);
			float Up = Lay * Rough + Hills * (.75f * FMath::PerlinNoise2D(P / 230.) + .25f * FMath::PerlinNoise2D(P / 90.)) * FMath::SmoothStep(15000., 38000., At.Size());
			for (const FVector4& S : Shapes)
				Up += float(S.W) * (1 - FMath::SmoothStep(.6, 1., FVector2D::Distance(At, FVector2D(S.X, S.Y)) / FMath::Max(1., S.Z)));
			H[Y * Size + X] = uint16(FMath::Clamp(32768 + FMath::RoundToInt(Up * 1.28f), 0, 65535));
		}
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> Paint;
	Paint.Add(FGuid());
	ALandscape* Land = World->SpawnActor<ALandscape>(FVector(-50. * Quads, -50. * Quads, 0), FRotator::ZeroRotator);
	if (!Land) return false;
	Land->LandscapeMaterial = Material;
	Land->SetActorRelativeScale3D(FVector(100, 100, 100));
	Land->Import(FGuid::NewGuid(), 0, 0, Size - 1, Size - 1, 2, 63, Heights, nullptr, Paint, ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());
	if (ULandscapeInfo* Info = Land->GetLandscapeInfo()) Info->UpdateLayerInfoMap(Land);
	Land->SetActorLabel(TEXT("Landscape"));
	return true;
#else
	return false;
#endif
}
int32 UGenesisSession::CheckGrass(AActor* Context)
{
	int32 Bad = 0;
#if WITH_EDITOR
	int32 All = 0;
	TMap<FName, FVector4> Kinds; // how thick each kind stands in the hollows and elsewhere
	TMap<FString, int32> Under; // what a foot finds in the hollows
	for (TActorIterator<ALandscapeProxy> A(Context->GetWorld()); A; ++A)
		for (ULandscapeComponent* Piece : A->LandscapeComponents)
		{
			if (!Piece) continue;
			All++;
			const auto& Grass = Piece->GrassData.Get();
			const int32 Side = Piece->ComponentSizeQuads + 1;
			if (Grass.NumElements != Side * Side || Grass.HeightWeightData.Num() < Side * Side * 2) { if (Grass.NumElements) UE_LOG(LogTemp, Warning, TEXT("WW grass: piece %s has %d of %d heights"), *Piece->GetSectionBase().ToString(), Grass.NumElements, Side * Side); continue; }
			const uint16* Kept = reinterpret_cast<const uint16*>(Grass.HeightWeightData.GetData());
			FLandscapeComponentDataInterface Data(Piece);
			double Sum = 0, Most = 0;
			for (int32 Y = 0; Y < Side; Y++) for (int32 X = 0; X < Side; X++)
			{
				const double Off = (LandscapeDataAccess::GetLocalHeight(Kept[Y * Side + X]) - Data.GetLocalHeight(X, Y)) * A->GetActorScale3D().Z;
				Sum += Off; Most = FMath::Max(Most, FMath::Abs(Off));
			}
			for (int32 I = 0; I < Side * Side; I++)
			{
				const FVector P = Piece->GetComponentTransform().TransformPosition(FVector(I % Side, I / Side, Data.GetLocalHeight(I % Side, I / Side)));
				if (P.Z > -130 && P.Z < -60) continue;
				for (const auto& Kind : Grass.WeightOffsets)
				{
					auto& K = Kinds.FindOrAdd(Kind.Key);
					(P.Z < -100 ? K.X : K.Z) += Grass.HeightWeightData[Kind.Value + I]; (P.Z < -100 ? K.Y : K.W)++;
				}
				FHitResult H; FCollisionQueryParams Q; Q.bReturnPhysicalMaterial = true;
				if (P.Z < -100 && I % 97 == 0 && Context->GetWorld()->LineTraceSingleByObjectType(H, P + FVector(0, 0, 50), P - FVector(0, 0, 50), FCollisionObjectQueryParams(ECC_WorldStatic), Q) && Cast<ALandscapeProxy>(H.GetActor()))
					Under.FindOrAdd(GetNameSafe(H.PhysMaterial.Get()))++;
			}
			if (Most < 5) continue;
			Bad++;
			UE_LOG(LogTemp, Warning, TEXT("WW grass: piece at %s stands %.0f cm off, %.0f at most"), *Piece->GetComponentLocation().ToCompactString(), Sum / (Side * Side), Most);
		}
	for (const auto& K : Kinds) UE_LOG(LogTemp, Warning, TEXT("WW grass: %s stands %.1f thick in the hollows, %.1f elsewhere"), *K.Key.ToString(), K.Value.X / FMath::Max(1., K.Value.Y), K.Value.Z / FMath::Max(1., K.Value.W));
	for (const auto& K : Under) UE_LOG(LogTemp, Warning, TEXT("WW grass: a foot in the hollows finds %s %d times"), *K.Key, K.Value);
	UE_LOG(LogTemp, Warning, TEXT("WW grass: %d of %d pieces off their ground"), Bad, All);
#endif
	return Bad;
}
bool UGenesisSession::BakeLandscape(AActor* Context)
{
#if WITH_EDITOR
	auto* Lands = Context && Context->GetWorld() ? Context->GetWorld()->GetSubsystem<ULandscapeSubsystem>() : nullptr;
	if (!Lands) return false;
	// Both are drawn by the ground's own shaders, and the engine only asks for those when it first draws with them. Straight
	// after the material was made they were not there: the map was saved with old footstep surfaces and no grass. So ask,
	// wait until they are compiled, and ask again.
	// A changed material alone does not make a surface count as old, so once all is drawn, it is drawn again by force.
	for (TActorIterator<ALandscapeProxy> A(Context->GetWorld()); A; ++A) A->FlushGrassComponents(nullptr, true); // drawn anew: what is written below must not be written twice
	int32 Left = 0;
	bool bForced = false;
	for (int32 Try = 0; Try < 40; Try++)
	{
		Lands->BuildGrassMaps(UE::Landscape::EBuildFlags::None);
		Lands->BuildPhysicalMaterial(UE::Landscape::EBuildFlags::None);
		if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
		FlushRenderingCommands();
		Left = 0;
		for (TActorIterator<ALandscapeProxy> A(Context->GetWorld()); A; ++A) Left += A->GetOudatedPhysicalMaterialComponentsCount() + A->GetOutdatedGrassMapCount();
		if (!Left && Try > 1)
		{
			if (bForced) break;
			bForced = true;
			Lands->BuildPhysicalMaterial(UE::Landscape::EBuildFlags::ForceRebuild);
			FlushRenderingCommands();
		}
		FPlatformProcess::Sleep(.1f);
	}
	UE_LOG(LogTemp, Warning, TEXT("WW landscape bake: %d pieces left undone"), Left);
	const auto& Brooks = AWWStream::All(Context);
	const auto* Isle = AWWIsland::Of(Context);
	// UE 5.9 reads the ground's height for the grass right in the first quarter of a piece only (2 x 2 subsections): in the
	// other three the grass stood metres over the ground or under it. So the heights are written from the ground itself.
	for (TActorIterator<ALandscapeProxy> A(Context->GetWorld()); A; ++A)
		for (ULandscapeComponent* Piece : A->LandscapeComponents)
		{
			if (!Piece) continue;
			auto& Grass = Piece->GrassData.Get();
			const int32 Side = Piece->ComponentSizeQuads + 1;
			if (Grass.NumElements != Side * Side || Grass.HeightWeightData.Num() < Side * Side * 2) continue; // a piece without grass
			uint16* Kept = reinterpret_cast<uint16*>(Grass.HeightWeightData.GetData());
			FLandscapeComponentDataInterface Data(Piece);
			for (int32 Y = 0; Y < Side; Y++) for (int32 X = 0; X < Side; X++) Kept[Y * Side + X] = Data.GetHeight(X, Y);
			// Only the water that comes near this piece is asked about at each of its sixteen thousand places.
			TArray<TPair<const AWWStream*, int32>> Close;
			const FVector Mid = Piece->Bounds.Origin;
			for (const auto& B : Brooks) for (int32 I = 0; B.IsValid() && I < B->Path.Num(); I++)
				if (FMath::Max(FMath::Abs(B->Path[I].X - Mid.X), FMath::Abs(B->Path[I].Y - Mid.Y)) < Piece->Bounds.BoxExtent.X + 1500) Close.Emplace(B.Get(), I);
			// The hollows are mud (`low` in plains_ground.py: from 60 cm under level, wholly at 130). That too was read from
			// the wrong height: grass in the mud and bald dry ground. No grass there, and half the litter.
			for (const auto& Kind : Grass.WeightOffsets) for (int32 I = 0; I < Side * Side; I++)
			{
				const FVector There = Piece->GetComponentTransform().TransformPosition(FVector(I % Side, I / Side, LandscapeDataAccess::GetLocalHeight(Kept[I])));
				const double Low = Isle && !AWWIsland::InVale(There) ? 0. : FMath::Clamp((-There.Z - 60) / 70, 0., 1.);
				uint8& Much = Grass.HeightWeightData[Kind.Value + I];
				if (!Much) continue;
				double Least = 1e12; const TPair<const AWWStream*, int32>* Row = nullptr;
				for (const auto& R : Close) if (const double D = FMath::Square(R.Key->Path[R.Value].X - There.X) + FMath::Square(R.Key->Path[R.Value].Y - There.Y); D < Least) { Least = D; Row = &R; }
				if (Row && FMath::Sqrt(Least) < Row->Key->Path[Row->Value].W + Row->Key->Bank(Row->Value, There) * .7) { Much = 0; continue; } // none in a stream, nor on its bare bank
				if (Isle && !AWWIsland::InVale(There) && (There.Z < Isle->SeaLevel + 70 || Isle->Surface(There) > There.Z - 15)) { Much = 0; continue; } // nor in the sea or a lake
				Much = uint8(Much * (1 - Low * (Kind.Key == "Litter" ? .5 : 1.)));
			}
			Piece->MarkPackageDirty();
		}
	return Left == 0 && CheckGrass(Context) == 0;
#else
	return false;
#endif
}
