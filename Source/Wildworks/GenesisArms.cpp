// Your own body in first person: the ready-made Quaternius mannequin and its animations (Universal Animation Library
// 1 and 2, CC0, Art/third_party/quaternius), in place of the hands that were modelled here.
// The clips are third-person, full-body ones: seen from the eyes most of them keep the hands out of the picture. So the
// body, legs and fingers come from the clips, and the two arms are solved (two-bone IK) to the grips that GenesisPose
// already works out in front of the camera. -wwoldhands on the command line brings the old gloves back.
// ponytail: the states are blended here in code, not in an Animation Blueprint asset; an anim graph cannot be built
// without the editor open. Move it to a Blueprint if designers need to edit it.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "TwoBoneIK.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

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
	TArray<FTransform> RestLocal,RestCS,Pose,Next,Fist,Loose;
	TArray<bool> Upper;          // everything above the hips: what an action takes over
	TArray<int32> Digits[2];
	int32 Pelvis=-1,Neck=-1,Arm[2][3]={{-1,-1,-1},{-1,-1,-1}};
	FTransform HandInGrip[2];    // the hand bone in the frame of what it holds
	float Phase=0,Idle=0,Air=0,AirTime=0,Duck=0,Slide=0,SlideTime=0,Act=0,LandTime=9;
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
			if(I==B.Pelvis)T.SetTranslation(World[S].GetTranslation());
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

void UGenesisSession::MakeBody()
{
	if(FParse::Param(FCommandLine::Get(),TEXT("wwoldhands")))return;
	auto* Skin=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Genesis/Arms/UAL2/UAL2/SkeletalMeshes/UAL2.UAL2"));
	if(!Skin)return;
	Rig=MakeShared<FGXBody>();
	auto& B=*Rig;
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
				// The body is the second library's mesh: its T pose is the rest everything is laid on.
				const auto& Theirs=T->Seq->GetSkeleton()->GetReferenceSkeleton();
				for(int I=0;I<N;I++)
				{
					B.Parent.Add(Ref.GetParentIndex(I));
					const int Src=T->From[I];
					FTransform Local=Ref.GetRefBonePose()[I];
					if(Src>=0)T->Seq->GetBoneTransform(Local,FSkeletonPoseBoneIndex(Src),FAnimExtractContext{0.},false);
					B.RestLocal.Add(Local);
					B.RestCS.Add(B.Parent[I]<0?Local:Local*B.RestCS[B.Parent[I]]);
				}
			}
		}
	if(B.RestCS.Num()!=N){Rig.Reset();return;}
	static const TCHAR* First[]={TEXT("Idle_Loop"),TEXT("Walk_Loop"),TEXT("Jog_Fwd_Loop"),TEXT("Sprint_Loop"),TEXT("Jump_Start"),TEXT("Jump_Loop"),TEXT("Jump_Land"),
		TEXT("Crouch_Idle_Loop"),TEXT("Crouch_Fwd_Loop"),TEXT("PickUp_Table"),TEXT("Interact"),TEXT("Punch_Jab"),TEXT("Punch_Cross"),TEXT("Sword_Idle")};
	static const TCHAR* Second[]={TEXT("Slide_Start"),TEXT("Slide_Loop"),TEXT("TreeChopping_Loop"),TEXT("Farm_Harvest")};
	for(auto* Name:First)Load(1,Name);
	for(auto* Name:Second)Load(2,Name);
	for(auto& [Name,K]:B.Clips)if(auto* R=Rests.Find(K.Seq->GetSkeleton()))K.Rest=*R;
	for(auto It=B.Clips.CreateIterator();It;++It)if(!It.Value().Rest.Num())It.RemoveCurrent();
	if(!B.Clips.Contains("Idle_Loop")){Rig.Reset();return;}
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
		if(Hand<0||Knuckle<0||B.Arm[Side][0]<0||B.Arm[Side][1]<0){Rig.Reset();return;}
		// What a hand holds, in the T pose: X along the fingers, Z out of the fist on the first finger's side, the
		// middle of the palm 3 cm under the knuckles' line. GenesisPose gives each grip in this same frame.
		const FVector At=B.RestCS[Hand].GetLocation(),Along=B.RestCS[Knuckle].GetLocation()-At;
		const FTransform Grip(FRotationMatrix::MakeFromXZ(Along,FVector(0,1,0)).ToQuat(),At+Along*.7f-FVector(0,0,3));
		B.HandInGrip[Side]=B.RestCS[Hand].GetRelativeTransform(Grip);
	}
	// A closed and a loose hand, taken from the clips: the tightest fist either library holds, and the idle's fingers.
	Sample(B,B.Clips["Idle_Loop"],0,B.Loose);
	B.Fist=B.Loose;
	for(int Side=0;Side<2;Side++)
	{
		float Best=1e9f;
		const int Tip=Bone(Side?TEXT("middle_03_l"):TEXT("middle_03_r")),Hand=B.Arm[Side][2];
		for(const TCHAR* Name:{TEXT("Punch_Jab"),TEXT("Punch_Cross"),TEXT("Sword_Idle"),TEXT("TreeChopping_Loop")})
			if(auto* K=B.Clips.Find(Name))for(int Step=0;Step<5;Step++)
			{
				FGXPose P;Sample(B,*K,K->Length*Step/5,P);
				FTransform T=P[Tip];
				for(int Up=B.Parent[Tip];Up!=Hand&&Up>=0;Up=B.Parent[Up])T=T*P[Up];
				if(const float Far=T.GetLocation().Size();Far<Best){Best=Far;for(int I:B.Digits[Side])B.Fist[I]=P[I];}
			}
		UE_LOG(LogTemp,Display,TEXT("WW body: %s fist, fingertip %.1f cm from the wrist"),Side?TEXT("left"):TEXT("right"),Best);
	}
	Body=NewObject<UPoseableMeshComponent>(C);
	Body->SetupAttachment(C->GetCapsuleComponent());
	Body->SetSkinnedAssetAndUpdate(Skin);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetGenerateOverlapEvents(false);
	Body->SetOnlyOwnerSee(true);
	Body->SetCastShadow(false);
	Body->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	// The mannequin faces +Y and stands on its origin; the hips sit a little behind the eyes, or the chest fills the view.
	Body->SetRelativeLocationAndRotation(FVector(-24,0,-C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),FRotator(0,-90,0));
	Body->SetVisibility(false);
	Body->RegisterComponent();
	// The mannequin comes in training yellow and pink. It wears the work suit's dark hide instead, the joints a shade lighter.
	if(auto* Hide=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/Hands/Materials/M_Glove.M_Glove")))
		for(int I=0;I<Body->GetNumMaterials();I++)
		{
			auto* Suit=UMaterialInstanceDynamic::Create(Hide,C);
			Suit->SetVectorParameterValue("Tint",I?FLinearColor(.1f,.1f,.11f):FLinearColor(.06f,.065f,.07f));
			Body->SetMaterial(I,Suit);
		}
	B.Pose=B.RestLocal;
	UE_LOG(LogTemp,Display,TEXT("WW body: ready, %d bones, %d clips"),N,B.Clips.Num());
}

void UGenesisSession::PoseBody(float Dt,const FTransform* Grip,const bool* Shown,bool Seen)
{
	auto& B=*Rig;
	if(Body->IsVisible()!=Seen)Body->SetVisibility(Seen);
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
	// Ducked (C held at a walk or standing).
	if(Ease(B.Duck,C->bDuck,9)>0)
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
	B.AirTime=Landed?0:B.AirTime+Dt;
	if(B.AirTime>.2f)B.Fell=true;
	if(Ease(B.Air,!Landed,11)>0)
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
	// Work: the body above the hips swings with the axe, bends to what is picked up, reaches to what is built.
	const bool Working=Action>0&&ActionLength>0&&!Pending.IsNone();
	if(Working)B.Doing=Pending;
	if(Ease(B.Act,Working,12)>0)
	{
		const float Done=Working?1-Action/ActionLength:1;
		if(B.Doing=="Chop")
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
	for(int Side=0;Side<2;Side++)for(int I:B.Digits[Side])P[I].SetRotation(FQuat::Slerp(B.Loose[I].GetRotation(),B.Fist[I].GetRotation(),Curl[Side]));
	// The arms: shoulder, elbow and wrist solved to the grip in front of the camera.
	TArray<FTransform> World;World.SetNum(P.Num());
	for(int I=0;I<P.Num();I++)World[I]=B.Parent[I]<0?P[I]:P[I]*World[B.Parent[I]];
	const FTransform View=C->Camera->GetComponentTransform().GetRelativeTransform(Body->GetComponentTransform());
	for(int Side=0;Side<2;Side++)
	{
		const int *J=B.Arm[Side],Clavicle=B.Parent[J[0]];
		if(!Shown[Side]){P[J[0]].SetScale3D(FVector(.001));continue;} // an arm out of use is not drawn
		P[J[0]].SetScale3D(FVector(1));
		const FTransform Hand=B.HandInGrip[Side]*(Grip[Side]*View);
		FTransform Root=World[J[0]],Joint=World[J[1]],End=World[J[2]];
		// The elbow bends down, out and a little back. (The body faces +Y; its right is -X.)
		const FVector Pole=Root.GetLocation()+FVector(Side?32:-32,-12,-42);
		AnimationCore::SolveTwoBoneIK(Root,Joint,End,Pole,Hand.GetLocation(),true,1.,1.3);
		End.SetRotation(Hand.GetRotation());
		// A hand turned far round its forearm wrung the wrist flat. The forearm takes most of that turn, as a real one does.
		FQuat Swing,Twist;
		(End.GetRotation()*(B.RestCS[J[2]].GetRotation()*B.RestCS[J[1]].GetRotation().Inverse()*Joint.GetRotation()).Inverse()).ToSwingTwist((End.GetLocation()-Joint.GetLocation()).GetSafeNormal(),Swing,Twist);
		Joint.SetRotation(FQuat::Slerp(FQuat::Identity,Twist,.65f)*Joint.GetRotation());
		P[J[0]]=Root.GetRelativeTransform(World[Clavicle]);
		P[J[1]]=Joint.GetRelativeTransform(Root);
		P[J[2]]=End.GetRelativeTransform(Joint);
	}
	if(B.Neck>=0)P[B.Neck].SetScale3D(FVector(.001)); // the camera is the head
	for(int I=0;I<P.Num()&&I<Body->BoneSpaceTransforms.Num();I++)Body->BoneSpaceTransforms[I]=P[I];
	Body->MarkRefreshTransformDirty();
}
