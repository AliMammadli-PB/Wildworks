// Your own body in first person: the ready-made Quaternius mannequin and its animations (Universal Animation Library
// 1 and 2, CC0, Art/third_party/quaternius), in place of the hands that were modelled here.
// The clips are third-person, full-body ones: seen from the eyes most of them keep the hands out of the picture. So the
// body, legs and fingers come from the clips, and the two arms are solved (two-bone IK) to the grips that GenesisPose
// already works out in front of the camera. -wwoldhands on the command line brings the old gloves back.
// ponytail: the states are blended here in code, not in an Animation Blueprint asset; an anim graph cannot be built
// without the editor open. Move it to a Blueprint if designers need to edit it.
#include "GenesisSession.h"
#include "WWDiary.h"
#include "GenesisCoop.h"
#include "GenesisParty.h"
#include "GenesisTables.h"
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
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "StaticMeshResources.h"
#if WITH_EDITOR
#include "Rendering/SkeletalMeshModel.h"
#include "Rendering/SkeletalMeshLODModel.h"
#endif

// An arm as a real one is built. A bone's frame here has X along it towards the hand, Z where the thumb points with the
// arm held out sideways, palm down, and Y square to both. The elbow is a hinge, so where it stands says how upper arm and
// forearm are rolled; the forearm then turns the palm up or down, and the wrist folds. All three have an end.
namespace
{
	struct FGXWrist{double Turned=0,Back=0,Thumbward=0;}; // degrees. Turned: 0 is a handshake, above it the palm comes up
	FQuat LimbFrame(const FVector& Way,const FVector& ToElbow,const FVector& Reach)
	{
		return FRotationMatrix::MakeFromXY(Way,Reach.Cross(ToElbow)).ToQuat();
	}
	FGXWrist ReadWrist(const FQuat& Forearm,const FQuat& HandFrame,int Side)
	{
		const FQuat Off=(Forearm.Inverse()*HandFrame).GetNormalized();
		const double Size=FMath::Sqrt(Off.X*Off.X+Off.W*Off.W);
		FQuat Roll=Size>1e-6?FQuat(Off.X/Size,0,0,Off.W/Size):FQuat::Identity;
		if(Roll.W<0)Roll=FQuat(-Roll.X,0,0,-Roll.W);
		const FVector Tips=Roll.Inverse().RotateVector(Off.RotateVector(FVector::ForwardVector));
		return {FMath::RadiansToDegrees(2*FMath::Atan2(Roll.X,Roll.W))*(Side?1.:-1.),FMath::RadiansToDegrees(FMath::Atan2(Side?-Tips.Y:Tips.Y,Tips.X)),FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Tips.Z,-1.,1.)))};
	}
	FQuat MakeWrist(const FQuat& Forearm,const FGXWrist& W,int Side)
	{
		const double Back=FMath::DegreesToRadians(W.Back)*(Side?-1.:1.),Thumbward=FMath::DegreesToRadians(W.Thumbward);
		const FVector Tips(FMath::Cos(Thumbward)*FMath::Cos(Back),FMath::Cos(Thumbward)*FMath::Sin(Back),FMath::Sin(Thumbward));
		return Forearm*FQuat(FVector::ForwardVector,FMath::DegreesToRadians(W.Turned)*(Side?1.:-1.))*FQuat::FindBetweenNormals(FVector::ForwardVector,Tips);
	}
	// What a wrist does without strain while it works, and where it ends. (Passive ends measured on wrists: back 64, in 65,
	// to the thumb 21, to the little finger 42 degrees; PMC3016043.)
	double Strain(const FGXWrist& W)
	{
		auto Past=[](double V,double Least,double Most){return FMath::Square(FMath::Max(0.,FMath::Max(Least-V,V-Most)));};
		return (Past(W.Back,-40,42)+3*Past(W.Thumbward,-17,14)+.6*Past(W.Turned,-65,65))/300+.05*(FMath::Square(W.Back/45)+FMath::Square(W.Thumbward/25)+FMath::Square(W.Turned/70));
	}
	FGXWrist WristWithin(const FGXWrist& W)
	{
		return {FMath::Clamp(W.Turned,-85.,88.),FMath::Clamp(W.Back,-60.,58.),FMath::Clamp(W.Thumbward,-33.,19.)};
	}
}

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
	TArray<FQuat> AxeHand[2];    // the fingers closed round the axe's own shaft, by height and by how far the hand has slid round it (WrapAxe)
	int32 Feet[2]={-1,-1};
	float Standing=0;
	int32 Pelvis=-1,Neck=-1,Arm[2][3]={{-1,-1,-1},{-1,-1,-1}};
	FTransform HandInGrip[2];    // the hand bone in the frame of what it holds
	float Phase=0,Idle=0,Air=0,AirTime=0,Duck=0,Slide=0,SlideTime=0,Act=0,LandTime=9,Swim=0;
	double Turn[2]={0,0},Out[2]={0,0}; // how far each hand has slid round the shaft and its elbow has swung out, radians
	TArray<int32> Along[2];      // the bones that lie along a forearm and only turn with it
	TArray<float> Share[2];      // how much of the hand's turn each of them takes
	FVector Wrist[2]={FVector::ZeroVector,FVector::ZeroVector}; // what the last pose asked of each wrist, degrees: folded back, bent to the thumb, the forearm turned palm up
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
		// The thumb goes round the other way and lies over the first finger. It used to keep the clip's place and stood up beside the wood.
		if(B.Digits[Side].Num()>14)
		{
			const int* J=&B.Digits[Side][12];
			FTransform Up=FTransform::Identity;
			for(int I=B.Parent[J[0]];I>=0;I=B.Parent[I])
			{
				if(I==B.Arm[Side][2]){Up=Up*B.HandInGrip[Side];break;}
				Up=Up*B.RestLocal[I];
			}
			const double Sense=Side?-1.:1.,Ring=Clear+.55;
			float Off=0;
			for(int K=0;K<3;K++)
			{
				const FTransform Now=To[J[K]]*Up;
				const FVector Bone=Now.GetRotation().RotateVector(K<2?To[J[K+1]].GetTranslation():To[J[2]].GetTranslation()*.85),At=Now.GetTranslation();
				const FVector2D Rim=FVector2D(At)-Axis;
				const double Start=FMath::Atan2(Rim.Y,Rim.X),Long=Bone.Size();
				FVector Aim=Bone;
				for(int Step=1;Step<=100;Step++)
				{
					const double Ang=Start+Sense*FMath::DegreesToRadians(2.*Step);
					Aim=FVector(Axis.X+Ring*FMath::Cos(Ang),Axis.Y+Ring*FMath::Sin(Ang),At.Z+.12*Long)-At;
					if(Aim.Size()>=Long)break;
				}
				static const double Most1[]={35,50,60}; // no joint of it goes further than this from the clip's own fist
				const FQuat Whole=FQuat::FindBetweenVectors(Bone,Aim);
				const double Far=Whole.GetAngle(),Part=Far>1e-4?FMath::Min(1.,FMath::DegreesToRadians(Most1[K])/Far):1.;
				const FQuat Laid=FQuat::Slerp(FQuat::Identity,Whole,Part);
				const FTransform Set((Laid*Now.GetRotation()).GetNormalized(),At,Now.GetScale3D());
				To[J[K]]=Set.GetRelativeTransform(Up);
				Up=Set;
				Off=FVector2D::Distance(FVector2D(At+Laid.RotateVector(Bone)),Axis)-Clear;
			}
			UE_LOG(LogTemp,Display,TEXT("WW body: %s thumb, its tip %.2f cm off the handle"),Side?TEXT("left"):TEXT("right"),Off);
		}
		UE_LOG(LogTemp,Display,TEXT("WW body: %s hand round a %.1f cm handle, the fingertips %.2f %.2f %.2f %.2f cm off it"),Side?TEXT("left"):TEXT("right"),Handle,Gap[0],Gap[1],Gap[2],Gap[3]);
	}
}

extern FVector2D GXAxeSlants(); // GenesisPose.cpp
// The axe's shaft is no round stick: an oval that swells to the butt and to the head, and it crosses the palm aslant. Closed round a stick of 3 cm, the first
// fingers lay inside the wood. By the height from the butt: how far it reaches from its middle to the edge's side, to the back and to either cheek (cm, GX_StoneAxe.glb).
struct FGXCut{double At,Edge,Back,Cheek;};
static const FGXCut AxeCuts[]={{4,2.08,2.60,1.51},{8,1.77,2.20,1.23},{14,1.44,1.85,.95},{21,1.63,1.85,1.03},{32,2.01,1.86,1.16},{41,2.85,1.67,1.38},{45,2.96,1.92,1.44}};
struct FGXShaftIn // that shaft in the frame of a grip
{
	FQuat Lies=FQuat::Identity;FVector Middle=FVector(1.85,0,-.85);double Height=8;
	double Off(const FVector& Point) const // how far a point stands off the wood
	{
		const FVector Q=Lies.UnrotateVector(Point-Middle);
		const double H=Height+Q.Z;
		int K=0;
		while(K<int(UE_ARRAY_COUNT(AxeCuts))-2&&H>AxeCuts[K+1].At)K++;
		const FGXCut &A=AxeCuts[K],&Z=AxeCuts[K+1];
		const double T=FMath::Clamp((H-A.At)/(Z.At-A.At),0.,1.),Wide=Q.X>0?FMath::Lerp(A.Edge,Z.Edge,T):FMath::Lerp(A.Back,Z.Back,T),Thick=FMath::Lerp(A.Cheek,Z.Cheek,T);
		const double X=Q.X/Wide,Y=Q.Y/Thick,Out=FMath::Sqrt(X*X+Y*Y);
		return Out<1e-6?-Thick:Out*(Out-1)/FMath::Sqrt(FMath::Square(X/Wide)+FMath::Square(Y/Thick));
	}
};
static constexpr double AxeHeights[]={19,30,41},AxeStep=.2; // where the right hand is on it during a blow; radians between two turns
static constexpr int AxeTurns=9;
// Every finger bends as Wrap bends it, in the hand's own plane, until it lies on that shaft; the thumb goes round the other way, over the first finger. Slants: the hold's, right and left.
// Flesh: from a finger's bone to its skin, cm.
static void WrapAxe(FGXBody& B,FVector2D Slants,double Flesh)
{
	for(int Side=0;Side<2;Side++)
	{
		const TArray<int32>& All=B.Digits[Side];
		B.AxeHand[Side].Reset();
		if(All.Num()<15)continue;
		auto Base=[&](int First)
		{
			FTransform Up=FTransform::Identity;
			for(int I=B.Parent[First];I>=0;I=B.Parent[I])
			{
				if(I==B.Arm[Side][2])return Up*B.HandInGrip[Side];
				Up=Up*B.RestLocal[I];
			}
			return Up;
		};
		for(int At=0;At<(Side?1:3);At++)for(int N=0;N<AxeTurns;N++)
		{
			FGXShaftIn Wood;
			Wood.Height=Side?8:AxeHeights[At];
			Wood.Lies=FRotator(Side?Slants.Y:Slants.X,0,0).Quaternion().Inverse()*FQuat(FVector::UpVector,FMath::DegreesToRadians(Side?-20.:9.)); // each hand's turn about the shaft, as the holds have it
			const FVector Line=Wood.Lies.GetUpVector();
			Wood.Lies=FQuat(Line,-AxeStep*(N-AxeTurns/2))*Wood.Lies;
			for(int F=0;F<4;F++)
			{
				const int* J=&All[F*3];
				FTransform Up=Base(J[0]);
				for(int K=0;K<3;K++)
				{
					const FTransform Now=B.RestLocal[J[K]]*Up;
					const FVector Bone=K<2?B.RestLocal[J[K+1]].GetTranslation():B.RestLocal[J[2]].GetTranslation()*.85,From=Now.GetTranslation();
					static const int Most[]={95,110,85};
					FQuat Best=Now.GetRotation();
					double Was=1e9;
					for(int Bend=0;Bend<=Most[K];Bend++)
					{
						const FQuat Q=FQuat(FVector::UpVector,FMath::DegreesToRadians(Side?double(Bend):-double(Bend)))*Now.GetRotation();
						const FVector Way=Q.RotateVector(Bone);
						double Least=1e9;
						for(int I=1;I<5;I++)Least=FMath::Min(Least,Wood.Off(From+Way*(I*.25)));
						if(Bend&&Least<Flesh&&Least<Was)break;
						Best=Q;Was=Least;
					}
					const FTransform Set(Best,From,Now.GetScale3D());
					B.AxeHand[Side].Add(Set.GetRelativeTransform(Up).GetRotation());
					Up=Set;
				}
			}
			const int* J=&All[12];
			FTransform Up=Base(J[0]);
			for(int K=0;K<3;K++)
			{
				const FTransform Now=B.Fist[J[K]]*Up;
				const FVector From=Now.GetTranslation(),Bone=Now.GetRotation().RotateVector(K<2?B.Fist[J[K+1]].GetTranslation():B.Fist[J[2]].GetTranslation()*.85);
				const double Long=Bone.Size(),Over1=1.4+1.6*(Flesh-.6)+(K?.2:0); // over the wood and the fingers that lie on it
				const FVector Beside=Wood.Middle+Line*((From-Wood.Middle)|Line),East=(From-Beside).GetSafeNormal(),North=Line^East,Over=Beside+Line*(.12*Long);
				FVector Aim=Bone;
				for(int Step=1;Step<=100;Step++)
				{
					const double Ang=(Side?-1.:1.)*FMath::DegreesToRadians(2.*Step);
					const FVector Way=East*FMath::Cos(Ang)+North*FMath::Sin(Ang);
					double Far=1;
					for(int I=0;I<12;I++)Far+=Over1-Wood.Off(Over+Way*Far);
					Aim=Over+Way*Far-From;
					if(Aim.Size()>=Long)break;
				}
				static const double Most1[]={35,50,60};
				const FQuat Whole=FQuat::FindBetweenVectors(Bone,Aim);
				const double Much=Whole.GetAngle(),Part=Much>1e-4?FMath::Min(1.,FMath::DegreesToRadians(Most1[K])/Much):1.;
				const FTransform Set((FQuat::Slerp(FQuat::Identity,Whole,Part)*Now.GetRotation()).GetNormalized(),From,Now.GetScale3D());
				B.AxeHand[Side].Add(Set.GetRelativeTransform(Up).GetRotation());
				Up=Set;
			}
		}
	}
}
// How a finger's joint is turned on the axe: Height from the butt, Turn how far the hand has slid round it.
static FQuat OnAxe(const FGXBody& B,int Side,int Joint,double Height,double Turn)
{
	const double H=Side?0.:FMath::Clamp((Height-AxeHeights[0])/(AxeHeights[1]-AxeHeights[0]),0.,2.),T=FMath::Clamp(Turn/AxeStep+AxeTurns/2,0.,AxeTurns-1.);
	const int H0=FMath::Min(int(H),1),T0=FMath::Min(int(T),AxeTurns-2);
	auto Row=[&](int At){const FQuat* Of=&B.AxeHand[Side][At*AxeTurns*15+Joint];return FQuat::Slerp(Of[T0*15],Of[(T0+1)*15],T-T0);};
	return Side?Row(0):FQuat::Slerp(Row(H0),Row(H0+1),H-H0);
}

/** The bones of a body as the clips move them: how it stands in the T pose, where its hands and fingers are, and how they close. Own: the clips' own mannequin.
Lift: how much lower its neck is than the mannequin's, which the view was set up on. */
TSharedPtr<FGXBody> UGenesisSession::BonesOf(USkeletalMesh* Skin,bool Own,float& Lift,FVector2D Slants,float Flesh)
{
	auto Made=MakeShared<FGXBody>();
	auto& B=*Made;
	const auto& Ref=Skin->GetRefSkeleton();
	const int N=Ref.GetNum();
    B.Feet[0]=Ref.FindBoneIndex(TEXT("foot_r"));
    B.Feet[1]=Ref.FindBoneIndex(TEXT("foot_l"));
	TMap<const USkeleton*,TArray<FQuat>> Rests; // one T pose per library
	auto Load=[&](int Library,const TCHAR* Name)->FGXClip*
	{
		const FString Path=Library==1?FString::Printf(TEXT("/Game/Genesis/Arms/UAL1/UAL1Rig_%s.UAL1Rig_%s"),Name,Name):FString::Printf(TEXT("/Game/Genesis/Arms/UAL%d/UAL%d/SkeletalMeshes/UAL%d%s.UAL%d%s"),Library,Library,Library,Name,Library,Name);
		auto* Seq=LoadObject<UAnimSequence>(nullptr,*Path,nullptr,Library==3?LOAD_NoWarn|LOAD_Quiet:LOAD_None);
		if(Library==3&&(!Seq||!Seq->GetSkeleton()))return nullptr; // not brought in yet: the older clip of that name does
		if(!Seq||!Seq->GetSkeleton()){UE_LOG(LogTemp,Warning,TEXT("WW body: clip %s is missing"),Name);return nullptr;}
		BodyClips.Add(Seq);
		FGXClip& K=B.Clips.Add(Name);
		K.Seq=Seq;K.Length=Seq->GetPlayLength();
		const auto& Theirs=Seq->GetSkeleton()->GetReferenceSkeleton();
		for(int I=0;I<N;I++)K.From.Add(Theirs.FindBoneIndex(Ref.GetBoneName(I)));
		return &K;
	};
	for(int Library:{1,3,2})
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
	// The third library is the first two with the arms, wrists and fingers put right (UAL3_License.txt). In the old clips both hands are
	// clenched as for a blow, whatever they do: the hand at rest was taken from there too, and an empty hand never opened.
	int Mended=0;
	for(auto* Name:First)if(Rests.Num()==3&&Load(3,Name))Mended++;else Load(1,Name);
	UE_LOG(LogTemp,Display,TEXT("WW body: %d clips with mended arms"),Mended);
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
		// Bones of the forearm that carry its skin round with the hand, by where they lie between elbow and wrist. One that no
		// skin hangs on is no use: then the whole forearm has to turn.
		const int Fore=B.Arm[Side][1];
		TSet<int32> Worn;
		if(const auto* Drawn=Skin->GetResourceForRendering();Drawn&&Drawn->LODRenderData.Num())
			for(const auto& Part:Drawn->LODRenderData[0].RenderSections)for(const auto Bone1:Part.BoneMap)Worn.Add(int32(Bone1));
		const FVector From=B.RestCS[Fore].GetLocation(),Whole=At-From;
		FString Told;
		for(int I=0;I<N;I++)
		{
			if(B.Parent[I]!=Fore||!Worn.Contains(I)||!Ref.GetBoneName(I).ToString().Contains(TEXT("twist")))continue;
			const double Lies=(B.RestCS[I].GetLocation()-From).Dot(Whole)/FMath::Max(1.,Whole.SizeSquared());
			if(Lies<.1||Lies>1.05)continue;
			B.Along[Side].Add(I);B.Share[Side].Add(float(FMath::Min(1.,Lies*1.2)));
			Told+=FString::Printf(TEXT(" %s %.2f"),*Ref.GetBoneName(I).ToString(),B.Share[Side].Last());
		}
		UE_LOG(LogTemp,Display,TEXT("WW body: %s forearm turns by%s"),Side?TEXT("left"):TEXT("right"),Told.IsEmpty()?TEXT(" itself"):*Told);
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
        // Use the clenched fingers of the striking hand from each clip.
        for(int Side=0;Side<2;Side++)
        {
            const FGXClip* StrikeClip=B.Clips.Find(Side?"Punch_Jab":"Punch_Cross");
            if(!StrikeClip)continue;
            FGXPose ContactPose;
            Sample(B,*StrikeClip,StrikeClip->Length*.48f,ContactPose);
            for(int I:B.Digits[Side])B.Knuckles[I]=ContactPose[I];
        }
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
	WrapAxe(B,Slants,Flesh); // before Wrap: the thumb is taken from the clip's fist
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
	Rig=BonesOf(Skin,Own,Lift,GXAxeSlants(),.85f); // in gloves
	if(!Rig)return;
	auto& B=*Rig;
	const int N=B.Parent.Num();
	Body=NewObject<UPoseableMeshComponent>(C);
	Body->AddTickPrerequisiteActor(C); // C's tick sets the pose and puts the tool in place; drawn before it the hands hung a frame behind the axe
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
	if(Shade)Shade->AddTickPrerequisiteActor(C);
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

// Both feet under a man who stands, or who crouches with one knee forward.
void UGenesisSession::PlantFeet(float Plant,const TArray<FTransform>& World)
{
	auto& B=*Rig;FGXPose& P=B.Pose;
        for(int Foot:B.Feet)
        {
            if(Foot<0)continue;
            const int Knee=B.Parent[Foot],Hip=Knee>=0?B.Parent[Knee]:-1;
            if(Hip<0 || B.Parent[Hip]!=B.Pelvis || B.Pelvis<0)continue;
            FTransform Upper=World[Hip],Lower=World[Knee],Ankle=World[Foot];
            FVector Goal=Ankle.GetLocation();
            // In the crouch clip the rear foot is balanced on the toes. Bring it
            // under the knee and roll the heel down as the leg comes forward.
            const bool Rear=Foot==B.Feet[0];
            const double DuckWeight=double(Plant)*B.Duck;
            Goal.Y=FMath::Lerp(Goal.Y,Rear?-1.-3.*B.Duck:2.+12.*B.Duck,double(Plant));
            if(Rear)Goal.Z-=5.5*DuckWeight;
            const FVector Pole=Upper.GetLocation()+FVector(0,100,-35);
            AnimationCore::SolveTwoBoneIK(Upper,Lower,Ankle,Pole,Goal,false,1.,1.);
            Ankle.SetRotation(FQuat(FVector::ForwardVector,Rear?.72*DuckWeight:0.)*World[Foot].GetRotation());
            P[Hip]=Upper.GetRelativeTransform(World[B.Pelvis]);
            P[Knee]=Lower.GetRelativeTransform(Upper);
            P[Foot]=Ankle.GetRelativeTransform(Lower);
        }
}
// The feet of a man on a ladder.
void UGenesisSession::FeetOnRungs(float Rungs,const TArray<FTransform>& World,const FTransform& Faces,const FVector* Ankles)
{
	auto& B=*Rig;FGXPose& P=B.Pose;
	for(int Side=0;Side<2&&Rungs>.001f;Side++)
	{
		const int Foot=B.Feet[Side],Knee=Foot>=0?B.Parent[Foot]:-1,Hip=Knee>=0?B.Parent[Knee]:-1;
		if(Hip<0||B.Parent[Hip]!=B.Pelvis||B.Pelvis<0)continue;
		const double On=RungUp[2+Side];
		FTransform Upper=P[Hip]*World[B.Pelvis],Lower=P[Knee]*Upper,Ankle=P[Foot]*Lower;
		const FQuat Flat=FQuat::Slerp(Ankle.GetRotation(),Faces.GetRotation()*B.RestCS[Foot].GetRotation(),On);
		const FVector Goal=FMath::Lerp(Ankle.GetLocation(),Faces.TransformPosition(Ankles[Side]),On),Pole=Upper.GetLocation()+Faces.TransformVectorNoScale(FVector(Side?22:-22,100,20));
		AnimationCore::SolveTwoBoneIK(Upper,Lower,Ankle,Pole,Goal,false,1.,1.);
		Ankle.SetRotation(Flat);
		P[Hip]=Upper.GetRelativeTransform(World[B.Pelvis]);
		P[Knee]=Lower.GetRelativeTransform(Upper);
		P[Foot]=Ankle.GetRelativeTransform(Lower);
	}
}
// One arm: shoulder, elbow and wrist for the place its hand has, no joint further than a man's goes.
void UGenesisSession::PoseArm(float Dt,int32 Side,const FTransform* Grip,const bool* OnShaft,const TArray<FTransform>& World,const FTransform& Faces,const FTransform& View,bool UsePick)
{
	auto& B=*Rig;FGXPose& P=B.Pose;
	const int *J=B.Arm[Side],Clavicle=B.Parent[J[0]];
	P[J[0]].SetScale3D(FVector(1));
	// The centre of the curled fingers sits forward of the relaxed palm.
	FTransform Palm=B.HandInGrip[Side];
	const FVector Centre=UsePick?FVector(1.65,Side?-.30:.30,-.85):FVector(1.85,0,-.85);
	Palm.AddToTranslation(-Centre*Curl[Side]);
	const FVector Hold=(Grip[Side]*View).GetLocation(),Shaft=View.TransformVectorNoScale(Side&&EatUp>.01f?EatAlong:RungUp[Side]>.5f?Grip[Side].GetRotation().GetUpVector():C->ToolMesh->GetRelativeRotation().Quaternion().GetUpVector());
	// Eyes turned up leave the shoulders behind them, and the hands stay before the eyes: the arms went past the face and their cut upper
	// ends stood in the picture. Raised arms follow the eyes up, as shoulders lean back with the head; nothing but the arms is seen there.
	const double UpBy=FMath::Asin(FMath::Clamp(double(View.TransformVectorNoScale(FVector::ForwardVector).Z),-1.,1.));
	const FQuat LeanBack(View.TransformVectorNoScale(FVector::RightVector),-UpBy*FMath::SmoothStep(.05f,.45f,float(UpBy))*(1-Hanging[Side])*(1-RungUp[Side]));
	const FVector Beside=World[J[0]].GetLocation()-View.GetLocation(),Follows=LeanBack.RotateVector(Beside)-Beside;
	FVector Pole=View.TransformPosition(FVector(0,Side?-20:20,-70)); // under the shoulder: out at 47 the forearms came in sideways
	// A hanging arm goes straight through that point: its elbow is behind the back, whichever way the eyes look.
	if(Hanging[Side]>.001f)
	{
		const FTransform Trunk(FRotator(0,C->GetActorRotation().Yaw,0),C->Camera->GetComponentLocation());
		Pole=FMath::Lerp(Pole,Trunk.GetRelativeTransform(Body->GetComponentTransform()).TransformPosition(FVector(-70,Side?-45:45,-70)),double(FMath::SmoothStep(0.f,.6f,Hanging[Side])));
	}
	if(RungUp[Side]>.001f)Pole=FMath::Lerp(Pole,World[J[0]].GetLocation()+Faces.TransformVectorNoScale(FVector(Side?25:-25,-20,-80)),double(RungUp[Side]));
	FTransform Hand,Root,Joint,End;
	FQuat Forearm;     // the forearm with its thumb side where the elbow's hinge puts it
	FGXWrist Asked;    // what the hand's place asks of forearm and wrist
	// How the bones lie in the T pose, and how the hand bone lies in the frame of its grip.
	const float GuardBlend=FMath::SmoothStep(0.f,.22f,FistsUp);
        const bool Bare=!OnShaft[Side] && (GuardBlend>0 || Hanging[Side]>.98f);
        if(Bare && GuardBlend>0)
        {
            // Outward pole in the body's frame, independent of camera pitch.
            Pole=FMath::Lerp(Pole,World[J[0]].GetLocation()+Follows+FVector(Side?20:-20,-23,-80),double(GuardBlend));
        }
        const FVector Forward1(0,1,0);
	auto RestIn=[&](int I,int Next)
	{
		const FVector Way=B.RestCS[Next].GetLocation()-B.RestCS[I].GetLocation();
		return FRotationMatrix::MakeFromXZ(Way,Forward1).ToQuat().Inverse()*B.RestCS[I].GetRotation();
	};
	const FQuat UpperIn=RestIn(J[0],J[1]),ForeIn=RestIn(J[1],J[2]),HandIn=B.HandInGrip[Side].GetRotation();
	// The arm for a hand turned by Turn round the shaft and an elbow swung by Out about the line from shoulder to hand.
	auto Solve=[&](double Turn1,double Out1,const FQuat& Give)
	{
		Hand=Palm*(Grip[Side]*View);
		const FQuat Slid=Give*FQuat(Shaft,Turn1);
		Hand=FTransform(Slid*Hand.GetRotation(),Hold+Slid.RotateVector(Hand.GetLocation()-Hold));
		Root=World[J[0]];Joint=World[J[1]];End=World[J[2]];
		Root.AddToTranslation(Follows);Joint.AddToTranslation(Follows);End.AddToTranslation(Follows);
		// Follow long reaches with the shoulder before the elbow locks. Stretching the arm used to leave the wrist behind
		// the tool at the end of a strike. With a tool the elbow stays bent, as anyone's is who works, and opens as the blow lands.
		const FVector ToHand=Hand.GetLocation()-Root.GetLocation();
		const double ReachLimit=(OnShaft[Side]?.9+.08*FMath::Max(ArmsOpen,RungUp[Side]):.96-.05*GuardBlend)*((Joint.GetLocation()-Root.GetLocation()).Size()+
			(End.GetLocation()-Joint.GetLocation()).Size());
		if(ToHand.Size()>ReachLimit)
		{
			FVector Follow=ToHand-ToHand.GetSafeNormal()*ReachLimit;
                if(Bare)
                {
                    const FVector Allowed=Follow.GetClampedToMaxSize(3.+2.*GuardBlend);
                    Hand.AddToTranslation(Allowed-Follow);
                    Follow=Allowed;
                }
			Root.AddToTranslation(Follow);
			Joint.AddToTranslation(Follow);
			End.AddToTranslation(Follow);
		}
		// The elbow pole follows the camera so pitching down keeps the elbows out of view.
		const FVector Reach1=(Hand.GetLocation()-Root.GetLocation()).GetSafeNormal();
		const FVector Bend=FQuat(Reach1,Out1).RotateVector(Pole-Root.GetLocation());
		AnimationCore::SolveTwoBoneIK(Root,Joint,End,Root.GetLocation()+Bend,Hand.GetLocation(),false,1.,1.);
		// The solver turns each bone the shortest way and keeps the roll it had in the clip, so the crook of the elbow
		// looked anywhere and the forearm was wrung by up to a half turn. The hinge says how they are rolled.
		const FVector ToElbow=(Bend-Reach1*Bend.Dot(Reach1)).GetSafeNormal();
		Root.SetRotation((LimbFrame(Joint.GetLocation()-Root.GetLocation(),ToElbow,Reach1)*UpperIn).GetNormalized());
		Forearm=LimbFrame(End.GetLocation()-Joint.GetLocation(),ToElbow,Reach1);
		Joint.SetRotation((Forearm*ForeIn).GetNormalized());
		End.SetRotation(Hand.GetRotation());
		Asked=ReadWrist(Forearm,Hand.GetRotation()*HandIn.Inverse(),Side);
	};
	// A closed hand is free to slide a little round the shaft, and any elbow to swing out or in: both look for the place
	// where forearm and wrist are asked for what they can do.
	double &Turn=B.Turn[Side],&Out=B.Out[Side];
	{
		const bool Round=OnShaft[Side];
		auto Cost=[&](double T,double O)
		{
			Solve(T,O,FQuat::Identity);
			return Strain(Asked)+.4*T*T+.12*O*O+(FMath::Abs(T)>.8?9:0)+(FMath::Abs(O)>1.1?9:0);
		};
		// The whole range is looked over each time, or after a blow the hand would stay where the nearest good place was;
		// a place near the present one wins a tie. Then the hand goes there, no faster than a hand does.
		double T=0,O=0,Best=1e9;const double Began=FPlatformTime::Seconds();
		auto Try=[&](double T2,double O2){const double Now=Cost(T2,O2)+.05*(FMath::Square(T2-Turn)+FMath::Square(O2-Out));if(Now<Best){Best=Now;T=T2;O=O2;}};
		const int Wide=Round?3:0;
		for(int I=-Wide;I<=Wide;I++)for(int K=-4;K<=4;K++)Try(I*.26,K*.26);
		for(double Step:{.13,.065,.03,.015}){const double T1=T,O1=O;if(Round){Try(T1+Step,O1);Try(T1-Step,O1);}Try(T1,O1+Step);Try(T1,O1-Step);}
		const float Soft=FMath::Min(Dt,.025f),Rate=Round?22.f:12.f;Turn=FMath::FInterpTo(Turn,T,Soft,Rate);Out=FMath::FInterpTo(Out,O,Soft,Rate); // a slow frame must not snap the hand round
		UE_LOG(LogTemp,VeryVerbose,TEXT("GENESIS slide %d blow %.2f turn %.0f to %.0f, elbow %.0f to %.0f, %.0f us"),Side,Action>0?1-Action/ActionLength:0.f,FMath::RadiansToDegrees(Turn),FMath::RadiansToDegrees(T),FMath::RadiansToDegrees(Out),FMath::RadiansToDegrees(O),(FPlatformTime::Seconds()-Began)*1e6);
	}
	if(Bare)Out=FMath::Clamp(Out,-.24,.24);
        Solve(OnShaft[Side]?Turn:0,Out,FQuat::Identity);
	if(!OnShaft[Side]&&InLine1[Side]>.001f)
	{
		// A hand that hangs goes on along its forearm, a little bent, whatever the swing of the arm does. A fist is held straighter still.
		const double Held1=Pending=="Punch"?.85:.6;
		Asked.Back*=1-Held1*InLine1[Side];Asked.Thumbward*=1-FMath::Max(.75,Held1)*InLine1[Side];
		End.SetRotation((MakeWrist(Forearm,Asked,Side)*HandIn).GetNormalized());
	}
	if(const FGXWrist Can=WristWithin(Asked);Can.Turned!=Asked.Turned||Can.Back!=Asked.Back||Can.Thumbward!=Asked.Thumbward)
	{
		// What is still too much: on a shaft the grip gives, about the point of the shaft in the palm and not about the wrist,
		// and by no more than a hand can lie aslant. An empty hand simply stops there.
		const FQuat Stopped=(MakeWrist(Forearm,Can,Side)*HandIn).GetNormalized();
		if(OnShaft[Side])
		{
			const FQuat Give=Stopped*End.GetRotation().Inverse();
			const double Much=Give.GetAngle();
			Solve(Turn,Out,FQuat::Slerp(FQuat::Identity,Give,Much>1e-4?FMath::Min(1.,.35/Much):1.));
		}
		else{End.SetRotation(Stopped);Asked=Can;}
	}
	B.Wrist[Side]=FVector(Asked.Back,Asked.Thumbward,Asked.Turned);
	// The skin of a forearm turns with the hand, more and more towards the wrist and hardly at the elbow.
	const FVector Axis1=Forearm.GetAxisX();
	const double Roll1=FMath::DegreesToRadians(Asked.Turned)*(Side?1.:-1.);
	if(!B.Along[Side].Num())Joint.SetRotation(FQuat(Axis1,.8*Roll1)*Joint.GetRotation());
	for(int I=0;I<B.Along[Side].Num();I++)
	{
		const FTransform& Lies=B.RestLocal[B.Along[Side][I]];
		P[B.Along[Side][I]]=FTransform((Joint.GetRotation().Inverse()*FQuat(Axis1,B.Share[Side][I]*Roll1)*Joint.GetRotation()*Lies.GetRotation()).GetNormalized(),Lies.GetTranslation(),Lies.GetScale3D());
	}
	P[J[0]]=Root.GetRelativeTransform(World[Clavicle]);
	P[J[1]]=Joint.GetRelativeTransform(Root);
	P[J[2]]=End.GetRelativeTransform(Joint);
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
	if(Ease(B.Duck,C->bDuck||Squats(),Squats()?3.f:9.f)>0)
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
		if(auto* K=Clip("Swim_Fwd_Loop"))Lay("Swim_Fwd_Loop",FMath::Fmod(B.Idle,K->Length),B.Swim*.92f*FMath::SmoothStep(20.f,105.f,C->bUnder?float(C->GetVelocity().Size()):V)); // half of it left the legs treading before him, as if he walked on the sea
		if(const int Hips=Body->GetSkinnedAsset()->GetRefSkeleton().FindBoneIndex("pelvis");Hips>0&&B.Neck>=0&&P.IsValidIndex(Hips))
		{
			FTransform At=P[B.Neck];
			for(int Up=B.Parent[B.Neck];Up>=0;Up=B.Parent[Up])At=At*P[Up];
			FTransform Above=FTransform::Identity;
			for(int Up=B.Parent[Hips];Up>=0;Up=B.Parent[Up])Above=Above*P[Up];
			P[Hips].AddToTranslation(Above.InverseTransformVector(B.RestCS[B.Neck].GetLocation()-FVector(0,0,C->Drawn)-At.GetLocation())*B.Swim);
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
			// Avoid bringing the collar through the eyes on downward strikes.
            const float Down=FMath::SmoothStep(.32f,.86f,float(-C->Camera->GetForwardVector().Z));
            const float Chest=FMath::SmoothStep(0.f,.34f,Done)*(1-FMath::SmoothStep(.60f,1.f,Done));
            if(auto* K=Clip(Hit))Lay(Hit,Done*K->Length,B.Act*Chest*(.54f-.50f*Down),true);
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
	// Running, the clip carries the chest a foot ahead of the hips, and the eyes stay where they are: whoever looked down then looked into
	// his own collar. The further down he looks, the more the back comes up straight over the hips, as it is when he stands.
	auto InBody=[&](int I){FTransform At=P[I];for(int Up=B.Parent[I];Up>=0;Up=B.Parent[Up])At=At*P[Up];return At;};
	const FTransform View=C->Camera->GetComponentTransform().GetRelativeTransform(Body->GetComponentTransform());
	// On a ladder the body faces it wherever he looks: all of it is turned about the eyes (Faces). The hips go as far towards the rungs as
	// the legs need to stand on them, and the back leans out over them, below, so that the neck stays behind the eyes.
	const float Rungs=FMath::Max(RungUp[2],RungUp[3]);
	FTransform Faces=FTransform::Identity;
	FVector Ankles[2]={FVector::ZeroVector,FVector::ZeroVector};
	if(Rungs>.001f&&B.Pelvis>0)
	{
		const FVector Way=Body->GetComponentTransform().InverseTransformVectorNoScale(RungAhead),About(View.GetLocation().X,View.GetLocation().Y,0);
		const FQuat Round(FVector::UpVector,FMath::Atan2(-Way.X,Way.Y)*Rungs);
		Faces=FTransform(Round,About-Round.RotateVector(About));
		double Nearer=0,Lower1=0;
		for(int Side=0;Side<2;Side++)
		{
			const int Foot=B.Feet[Side],Knee=Foot>=0?B.Parent[Foot]:-1,Hip=Knee>=0?B.Parent[Knee]:-1;
			if(Hip<0)continue;
			// The ball of the foot on the rung, the ankle behind and above it.
			Ankles[Side]=Faces.InverseTransformPosition(View.TransformPosition(RungAt[2+Side]))+FVector(0,-11,B.RestCS[Foot].GetLocation().Z+1.5);
			const FVector To=Ankles[Side]-InBody(Hip).GetLocation();
			const double Leg=.97*(FVector::Dist(B.RestCS[Hip].GetLocation(),B.RestCS[Knee].GetLocation())+FVector::Dist(B.RestCS[Knee].GetLocation(),B.RestCS[Foot].GetLocation()));
			const double Sinks=FMath::Clamp(-To.Z-.95*Leg,0.,20.);
			Lower1=FMath::Max(Lower1,Sinks);
			Nearer=FMath::Max(Nearer,To.Y-FMath::Sqrt(FMath::Max(0.,Leg*Leg-To.X*To.X-FMath::Square(To.Z+Sinks))));
		}
		P[B.Pelvis].AddToTranslation(InBody(B.Parent[B.Pelvis]).InverseTransformVector(FVector(0,FMath::Clamp(Nearer,20.,34.),-Lower1))*Rungs);
	}
	const float Peers=FMath::Max(Rungs,FMath::SmoothStep(.10f,.32f,float(-C->Camera->GetForwardVector().Z))*(1-B.Air)*(1-B.Swim)*(1-B.Slide)*(1-B.Duck));
	if(const int Back=Body->GetSkinnedAsset()->GetRefSkeleton().FindBoneIndex("spine_01");Peers>.001f&&Back>0&&B.Neck>=0)
	{
		const FTransform Hinge=InBody(Back);
		const FVector Up1=InBody(B.Neck).GetLocation()-Hinge.GetLocation(); // the body faces +Y
		const double Ahead=Hinge.GetLocation().Y+Up1.Y-B.RestCS[B.Neck].GetLocation().Y-1-8*Rungs,Long=FVector2D(Up1.Y,Up1.Z).Size();
		if(Ahead>0&&Long>1)
		{
			const double By=FMath::Min(FMath::Atan2(Up1.Y,Up1.Z)-FMath::Asin(FMath::Clamp((Up1.Y-Ahead)/Long,-1.,1.)),.9);
			const FTransform Hips=InBody(B.Parent[Back]);
			P[Back].SetRotation((Hips.GetRotation().Inverse()*FQuat(FVector::ForwardVector,By*Peers)*Hinge.GetRotation()).GetNormalized());
		}
	}
	if(Rungs>.001f)P[0]=P[0]*Faces;
	// Fingers: loose at rest, closed round a tool or into a running fist.
	const bool UsePick=S->Held=="Pick"&&C->ToolMesh->IsVisible();
	const FGXPose& Closed=(Pending=="Punch" || (FistsUp>.01f && S->Held.IsNone() && RungUp[0]<=0))?B.Knuckles:UsePick?B.WideGrip:B.Fist;
	for(int Side=0;Side<2;Side++)
	{
		const bool Axe=S->Held=="Axe"&&OnShaft[Side]&&C->ToolMesh->IsVisible()&&B.AxeHand[Side].Num();
		const double Height=Axe?C->ToolMesh->GetRelativeTransform().InverseTransformPosition(Grip[Side].GetLocation()).Z:0;
		for(int N=0;N<B.Digits[Side].Num();N++)
		{
			const int I=B.Digits[Side][N];
			P[I].SetRotation(FQuat::Slerp(B.Loose[I].GetRotation(),Axe&&N<15?OnAxe(B,Side,N,Height,B.Turn[Side]):Closed[I].GetRotation(),Curl[Side]));
		}
	}
	// The arms: shoulder, elbow and wrist solved to the grip in front of the camera.
	TArray<FTransform> World;World.SetNum(P.Num());
	for(int I=0;I<P.Num();I++)World[I]=B.Parent[I]<0?P[I]:P[I]*World[B.Parent[I]];
	// Neutralise the idle clip's stagger with a planted ankle.
    const float Plant=Ease(B.Standing,Landed && !C->bSwim && !Squats() && C->Slide<=0 && V<8,10)*(1-Rungs);
    if(Plant>.001f && Landed && !C->bSwim)
    {
	PlantFeet(Plant,World);
    }
	// The feet on their rungs.
	FeetOnRungs(Rungs,World,Faces,Ankles);
	for(int Side=0;Side<2;Side++)
	{
		const int *J=B.Arm[Side];
		if(!Shown[Side]){P[J[0]].SetScale3D(FVector(.001));continue;} // an arm out of use is not drawn
		PoseArm(Dt,Side,Grip,OnShaft,World,Faces,View,UsePick);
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
extern FTransform GXOnShaft(FName Tool,float Upper); // GenesisPose.cpp
extern UPointLightComponent* GXLight(AActor* On,USceneComponent* To,FVector At,float Candela,float Reach,FLinearColor Tint);
struct FGXMate
{
	FVector At=FVector::ZeroVector;
	float Yaw=0,Phase=0,Idle=0,Duck=0,Swim=0,Air=0,Act=0,Lie=0,Pitch=0,Climb=0,Tilt=0;
	float Grips[2]={0,0};       // how far each arm is on the tool: 0 the clip has it, 1 it holds
	double Turn[2]={0,0},Out[2]={0,0}; // as the player's: round the shaft, and the elbow out, radians
	FName Doing,Tool;
	FGXPose Pose,Next;
	TSharedPtr<FGXBody> Bones; // their own; none while they wear the player's body
};
// The jackets (UWWUserSettings::Jacket). Orange and blue are not among them: those are Nigar's and Rauf's.
// The first is the jacket as its own picture has it, a dark grey of (.033, .029, .024) on the mean; each other is the colour wanted over that.
static const FLinearColor GXJackets[]={{1,1,1},{9.1f,1.22f,1.23f},{11.1f,7.5f,1.15f},{6,6.9f,8.6f},{3.9f,2.44f,1.44f},{3.9f,1.56f,8.2f}};
// How a friend carries and swings a tool, seen from between the shoulders: X ahead, Y right, Z up, in cm. The player's own table
// (GenesisPose.cpp) is made for the eyes that look along those arms; from outside, arms held so far out look lame, and the clip swings
// an axe with one hand. These were searched for on GX_Mate's own bones, in every gait and through the whole blow, until no wrist,
// forearm or elbow left what a person's can do, and were drawn and looked at from three sides.
struct FGXCarry
{
	FVector Low;         // the lower hand, or the only one
	FVector Shaft,Edge;  // where the shaft points, butt to head, and where the edge looks
	float Upper;         // the right hand's place on the shaft, from the butt
};
struct FGXMateHold
{
	FName Tool;
	bool Two;            // both hands hold it
	float Lower;         // the left hand's place on the shaft, from the butt
	float Slant,RollR,RollL;
	FVector Centre;      // the middle of the closed fingers from that of the palm; Y is the right hand's
	FVector Round;       // how far the blow swings out half way down, so as not to pass through his face
	FGXCarry Keys[3];    // carried, drawn back, at the bite
};
static const FGXMateHold& MateHoldOf(FName Tool)
{
	static const FGXMateHold Table[]={
		{"Axe",true,8,8,-8,20,{1.85,0,-.85},{8.4,4,-3.9},{
			{{26,-17,-44},      {.04,.88,.47}, {.94,.13,-.32}, 38},
			{{40.9,11,-20.3},   {-.39,.35,.85},{.91,.03,.41},  40},
			{{34.3,-18.4,-31.3},{.46,.87,.15}, {.87,-.41,-.29},19}}},
		{"Pick",true,-4,6,-20,0,{1.65,.30,-.85},{7.9,3.9,-2.8},{
			{{27,-19,-45.5},    {.11,.80,.59}, {.94,.12,-.33}, 36},
			{{44,10.8,-19.6},   {-.48,.48,.73},{.87,.28,.39},  30},
			{{29.6,-11.3,-43.5},{.71,.66,.24}, {.53,-.28,-.80},16}}},
		{"Hammer",false,0,6,27,0,{1.85,0,-.85},{11.3,8.3,-1.9},{
			{{26,21,-36},       {.34,-.11,.93},{.93,-.09,-.35},0},
			{{20.5,36.5,.4},    {-.58,-.07,.81},{.76,-.41,.50},0},
			{{42.5,8.3,-24.5},  {.35,-.37,.86},{.90,-.13,-.42},0}}}};
	for(const FGXMateHold& H:Table)if(H.Tool==Tool)return H;
	return Table[0];
}
// Lays both arms of a friend on the tool they carry and says where the tool is, in the body's own space. The clip keeps the legs, the back
// and the shoulders; Blow is the part of a blow that is over, 0 at rest.
static FTransform MateHolds(const FGXBody& B,FGXMate& M,FName Tool,float Blow,float Dt)
{
	FGXPose& P=M.Pose;
	const FGXMateHold& H=MateHoldOf(Tool);
	TArray<FTransform> World;World.SetNum(P.Num());
	for(int I=0;I<P.Num();I++)World[I]=B.Parent[I]<0?P[I]:P[I]*World[B.Parent[I]];
	// Between the shoulders, looking where the chest looks, but always upright: a bent back does not push the hands into the belly.
	const int Clavicle1=B.Parent[B.Arm[0][0]],Chest=B.Parent[Clavicle1];
	FVector Ahead=(World[Chest].GetRotation()*B.RestCS[Chest].GetRotation().Inverse()).RotateVector(FVector(0,1,0));
	const double Bent=FMath::Max(0.,-Ahead.Z-.3);
	Ahead=FVector(Ahead.X,Ahead.Y,0).GetSafeNormal(1e-4,FVector(0,1,0));
	FTransform View(FRotationMatrix::MakeFromXZ(Ahead,FVector::UpVector).ToQuat(),(World[B.Arm[0][0]].GetLocation()+World[B.Arm[1][0]].GetLocation())*.5);
	// Where the tool is: drawn back by .36 of the blow, in the wood at .57, let rest there, and back to where it is carried.
	const int From=Blow<.36f?0:Blow<.57f?1:2,To1=(From+1)%3;
	const float Went=From==0?FMath::SmoothStep(0.f,.36f,Blow):From==1?FMath::Pow((Blow-.36f)/.21f,2.3f):FMath::SmoothStep(.70f,1.f,Blow);
	auto Of=[](const FGXCarry& Key){return FRotationMatrix::MakeFromZX(Key.Shaft,Key.Edge).ToQuat();};
	FVector Low=FMath::Lerp(H.Keys[From].Low,H.Keys[To1].Low,double(Went));
	if(From==1)Low+=H.Round*(4.*Went*(1-Went));
	Low.X+=25*Bent*(From==0?1-Went:From==2?Went:0.f); // carried bent over, or the head of a pick is in his face
	const FQuat Frame=FQuat::Slerp(Of(H.Keys[From]),Of(H.Keys[To1]),Went);
	const float Upper=FMath::Lerp(H.Keys[From].Upper,H.Keys[To1].Upper,Went);
	const FVector High=H.Two?Low+Frame.GetUpVector()*(Upper-H.Lower):Low,Shaft=View.TransformVectorNoScale(Frame.GetUpVector());
	const double Long[2]={FVector::Dist(B.RestCS[B.Arm[0][0]].GetLocation(),B.RestCS[B.Arm[0][1]].GetLocation()),FVector::Dist(B.RestCS[B.Arm[0][1]].GetLocation(),B.RestCS[B.Arm[0][2]].GetLocation())};
	FTransform Grip[2],Palm[2];
	for(int Side=0;Side<2;Side++)
	{
		Grip[Side]=FTransform(Frame*FQuat(FVector::UpVector,FMath::DegreesToRadians(Side?H.RollL:H.RollR))*FRotator(H.Slant,0,0).Quaternion(),Side?Low:High);
		Palm[Side]=B.HandInGrip[Side];
		Palm[Side].AddToTranslation(-H.Centre*FVector(1,Side?-1:1,1));
	}
	// An arm is as long as it is. What is too far away comes nearer, tool and all; no shoulder is pulled out for it.
	for(int Try=0;Try<4;Try++)for(int Side=0;Side<(H.Two?2:1);Side++)
	{
		const FVector To=(Palm[Side]*(Grip[Side]*View)).GetLocation()-World[B.Arm[Side][0]].GetLocation();
		if(const double Over=To.Size()-.95*(Long[0]+Long[1]);Over>0)View.AddToTranslation(-To.GetSafeNormal()*Over);
	}
	for(int Side=0;Side<2;Side++)
	{
		if(M.Grips[Side]<.001f||(Side&&!H.Two))continue;
		const int *J=B.Arm[Side],Clavicle=B.Parent[J[0]];
		auto RestIn=[&](int I,int Next){return FRotationMatrix::MakeFromXZ(B.RestCS[Next].GetLocation()-B.RestCS[I].GetLocation(),FVector(0,1,0)).ToQuat().Inverse()*B.RestCS[I].GetRotation();};
		const FQuat UpperIn=RestIn(J[0],J[1]),ForeIn=RestIn(J[1],J[2]),HandIn=B.HandInGrip[Side].GetRotation();
		const FTransform Holds=Grip[Side]*View,Asks=Palm[Side]*Holds;
		const FVector Shoulder=World[J[0]].GetLocation(),Low1=View.TransformVectorNoScale(FVector(-15,Side?-22:22,-60)); // the elbow hangs down beside the ribs
		FQuat Turned,UpperArm,Forearm;FVector Elbow,Wrist;FGXWrist Asked;
		auto Solve=[&](double Turn1,double Out1,const FQuat& Give)
		{
			const FQuat Slid=Give*FQuat(Shaft,Turn1);
			Turned=Slid*Asks.GetRotation();
			const FVector To=Holds.GetLocation()+Slid.RotateVector(Asks.GetLocation()-Holds.GetLocation())-Shoulder,Reach1=To.GetSafeNormal();
			const double Far=FMath::Clamp(To.Size(),FMath::Abs(Long[0]-Long[1])+1,.985*(Long[0]+Long[1])),Near=(Long[0]*Long[0]+Far*Far-Long[1]*Long[1])/(2*Far);
			const FVector Bend=FQuat(Reach1,Out1).RotateVector(Low1),ToElbow=(Bend-Reach1*Bend.Dot(Reach1)).GetSafeNormal();
			Elbow=Shoulder+Reach1*Near+ToElbow*FMath::Sqrt(FMath::Max(0.,Long[0]*Long[0]-Near*Near));
			Wrist=Shoulder+Reach1*Far;
			UpperArm=LimbFrame(Elbow-Shoulder,ToElbow,Reach1);
			Forearm=LimbFrame(Wrist-Elbow,ToElbow,Reach1);
			Asked=ReadWrist(Forearm,Turned*HandIn.Inverse(),Side);
		};
		// The hand slides a little round the shaft and the elbow swings, to where forearm and wrist are asked for what they can do.
		double T=0,O=0,Best=1e9;
		auto Try1=[&](double T2,double O2)
		{
			Solve(T2,O2,FQuat::Identity);
			const double Now=Strain(Asked)+.4*T2*T2+.12*O2*O2+(FMath::Abs(T2)>.8?9:0)+(FMath::Abs(O2)>1.1?9:0)+.05*(FMath::Square(T2-M.Turn[Side])+FMath::Square(O2-M.Out[Side]));
			if(Now<Best){Best=Now;T=T2;O=O2;}
		};
		for(int I=-3;I<=3;I++)for(int K=-4;K<=4;K++)Try1(I*.26,K*.26);
		for(double Step:{.13,.065,.03,.015}){const double T1=T,O1=O;Try1(T1+Step,O1);Try1(T1-Step,O1);Try1(T1,O1+Step);Try1(T1,O1-Step);}
		const float Soft=FMath::Min(Dt,.025f);
		M.Turn[Side]=FMath::FInterpTo(M.Turn[Side],T,Soft,22.f);M.Out[Side]=FMath::FInterpTo(M.Out[Side],O,Soft,22.f);
		Solve(M.Turn[Side],M.Out[Side],FQuat::Identity);
		if(const FGXWrist Can=WristWithin(Asked);Can.Turned!=Asked.Turned||Can.Back!=Asked.Back||Can.Thumbward!=Asked.Thumbward)
		{
			FQuat Give=(MakeWrist(Forearm,Can,Side)*HandIn).GetNormalized()*Turned.Inverse();
			Give.EnforceShortestArcWith(FQuat::Identity);
			const double Much=Give.GetAngle();
			Solve(M.Turn[Side],M.Out[Side],FQuat::Slerp(FQuat::Identity,Give,Much>1e-4?FMath::Min(1.,.35/Much):1.));
		}
		// This body has no bones that only turn the forearm's skin: elbow and wrist share that turn between them.
		const FQuat Half(Forearm.GetAxisX(),.5*FMath::DegreesToRadians(Asked.Turned)*(Side?1.:-1.));
		const FTransform Root((UpperArm*UpperIn).GetNormalized(),Shoulder),Joint((Half*Forearm*ForeIn).GetNormalized(),Elbow),End(Turned.GetNormalized(),Wrist);
		const FTransform Laid[3]={Root.GetRelativeTransform(World[Clavicle]),Joint.GetRelativeTransform(Root),End.GetRelativeTransform(Joint)};
		const float On=M.Grips[Side];
		for(int I=0;I<3;I++)P[J[I]]=FTransform(FQuat::Slerp(P[J[I]].GetRotation(),Laid[I].GetRotation(),On).GetNormalized(),FMath::Lerp(P[J[I]].GetLocation(),Laid[I].GetLocation(),double(On)),P[J[I]].GetScale3D());
		const FGXPose& Closed=Tool=="Pick"?B.WideGrip:B.Fist;
		const bool Axe=Tool=="Axe"&&B.AxeHand[Side].Num();
		for(int N=0;N<B.Digits[Side].Num();N++)
		{
			const int I=B.Digits[Side][N];
			P[I].SetRotation(FQuat::Slerp(P[I].GetRotation(),Axe&&N<15?OnAxe(B,Side,N,Upper,M.Turn[Side]):Closed[I].GetRotation(),On));
		}
	}
	return GXOnShaft(Tool,Upper)*FTransform(Frame,High)*View;
}
void UGenesisSession::MateTick(float Dt)
{
	const FWWStep Timed1(TEXT("the friend's body"));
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
		if (Look) Bones=BonesOf(Look,false,Lower,FVector2D(MateHoldOf("Axe").Slant),.6f); // bare hands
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
		if (Look) for (int32 I=0;I<Look->GetLODNum();I++) if (const auto* Step=Look->GetLODInfo(I)) UE_LOG(LogTemp,Display,TEXT("GENESIS friend's body, step %d: up to %.2f of the screen"),I,Step->ScreenSize.Default);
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
	auto Is=[&](uint16 Bit){return (They.Bits&Bit)!=0;};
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
	if (const auto& Pair=FGXParty::Get().Pair;Mate->IsHidden()!=(Tables->bChess&&Pair.On()&&!Pair.bAway)) Mate->SetActorHiddenInGame(!Mate->IsHidden()); // both sit on the one stool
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
	Ease(M.Climb,Is(FGXStand::Climbs),9);
	const bool bDeep=Is(FGXStand::Under);
	Round(V>40||M.Climb>.5f?"Crouch_Fwd_Loop":"Crouch_Idle_Loop",FMath::Max(Ease(M.Duck,Is(FGXStand::Duck),9),M.Climb*.6f)); // on a bank the legs push after the hands
	Round("Jump_Loop",Ease(M.Air,Is(FGXStand::Air)&&!Is(FGXStand::Climbs),11));
	Round("Swim_Idle_Loop",Ease(M.Swim,Is(FGXStand::Swim)&&!Is(FGXStand::Climbs),6));
	Round("Swim_Fwd_Loop",M.Swim*.92f*FMath::SmoothStep(20.f,105.f,bDeep?float(They.Go.Size()):V));
	auto Swivel=[&](int32 Bone,const FQuat& By){FQuat Above=FQuat::Identity;for (int32 Up=B.Parent[Bone];Up>=0;Up=B.Parent[Up]) Above=P[Up].GetRotation()*Above;P[Bone].SetRotation((Above.Inverse()*By*Above*P[Bone].GetRotation()).GetNormalized());};
	M.Tilt=FMath::FInterpTo(M.Tilt,bDeep&&They.Go.Size()>30?FMath::Asin(float(They.Go.GetSafeNormal().Z)):0.f,Dt,4); // down to the bottom head first
	if (M.Swim>.001f&&B.Neck>=0) // the clip lies lower than the swimmer's eyes are: the neck is put where it is when he stands
		if (const int32 Hips=B.Pelvis;Hips>0&&P.IsValidIndex(Hips))
		{
			Swivel(Hips,FQuat(FVector::ForwardVector,M.Tilt*M.Swim));
			FTransform Neck=P[B.Neck];
			for (int32 Up=B.Parent[B.Neck];Up>=0;Up=B.Parent[Up]) Neck=Neck*P[Up];
			FTransform Above=FTransform::Identity;
			for (int32 Up=B.Parent[Hips];Up>=0;Up=B.Parent[Up]) Above=Above*P[Up];
			P[Hips].AddToTranslation(Above.InverseTransformVector(B.RestCS[B.Neck].GetLocation()-Neck.GetLocation())*M.Swim);
		}
	if (M.Climb>.001f) for (int32 Side=0;Side<2;Side++) // one hand after the other over the head, and down to the ribs
	{
		const float Beat1=FMath::Frac(M.Idle*.85f+Side*.5f),Down1=Beat1<.6f?FMath::SmoothStep(0.f,.6f,Beat1):1-FMath::SmoothStep(.6f,1.f,Beat1);
		Swivel(B.Arm[Side][0],FQuat(FVector::ForwardVector,FMath::DegreesToRadians(FMath::Lerp(150.f,55.f,Down1)*M.Climb)));
		Swivel(B.Arm[Side][1],FQuat(FVector::ForwardVector,FMath::DegreesToRadians(70*Down1*M.Climb)));
	}
	const bool Works=They.Long>0&&!They.Doing.IsNone();
	if (Works) M.Doing=They.Doing;
	const float Part=Works?FMath::Clamp(float(They.Done+FPlatformTime::Seconds()-Co.TheyAt)/They.Long,0.f,1.f):1;
	const bool Chops=M.Doing=="Chop";
	const bool Tool1=They.Held=="Axe"||They.Held=="Pick"||They.Held=="Hammer",Holds=Tool1&&!Is(FGXStand::Swim)&&!Is(FGXStand::Lies)&&!Is(FGXStand::Climbs);
	if (Holds&&M.Tool!=They.Held) {M.Tool=They.Held;MateTool->SetStaticMesh(Model(M.Tool));}
	const bool bTwo=MateHoldOf(M.Tool).Two;
	if (Ease(M.Act,Works,12)>0)
	{
		const bool bSpare=Chops&&Tool1&&!bTwo; // the hand that holds nothing swings as he walks, not as if it had an axe
		FGXPose Walked;if (bSpare) Walked=P;
		const FName Name1=Chops?"TreeChopping_Loop":M.Doing=="Punch"?"Punch_Jab":M.Doing=="Grab"?"PickUp_Table":"Interact";
		if (const auto* K=Clip(Name1)) // the clip strikes at a quarter of its loop, the tool at 57 % of the blow
			Lay(Name1,(Chops?FMath::Frac(Part<.57f?FMath::Lerp(.7f,1.27f,Part/.57f):FMath::Lerp(.27f,.7f,(Part-.57f)/.43f)):Part)*K->Length,M.Act,true);
		if (bSpare)
		{
			for (int32 I:B.Arm[1]) P[I]=Walked[I];
			for (int32 I:B.Digits[1]) P[I]=Walked[I];
		}
	}
	// The head follows the eyes.
	if (B.Neck>=0&&M.Lie<.1f)
	{
		FQuat Above=FQuat::Identity;
		for (int32 Up=B.Parent[B.Neck];Up>=0;Up=B.Parent[Up]) Above=P[Up].GetRotation()*Above;
		const FQuat Nod(FVector::ForwardVector,FMath::DegreesToRadians(M.Pitch*.7f)); // the body faces +Y: its left and right lie along X
		P[B.Neck].SetRotation((Above.Inverse()*Nod*Above*P[B.Neck].GetRotation()).GetNormalized());
	}
	// Both hands on the tool, except that the left one lets go to reach for something. An empty hand has the clip's.
	Ease(M.Grips[0],Holds,12);
	Ease(M.Grips[1],Holds&&bTwo&&(!Works||Chops),10);
	const bool bShown=Holds&&M.Grips[0]>.5f; // the hands come up first, then what they hold is there
	if (M.Grips[0]>.001f&&!M.Tool.IsNone())
	{
		const FTransform Lies1=MateHolds(B,M,M.Tool,Chops?Part:0.f,Dt);
		if (bShown) MateTool->SetRelativeTransform(Lies1);
	}
	if (MateTool->IsVisible()!=bShown) MateTool->SetVisibility(bShown);
	for (int32 I=0;I<P.Num()&&I<MateBody->BoneSpaceTransforms.Num();I++) MateBody->BoneSpaceTransforms[I]=P[I];
	MateBody->MarkRefreshTransformDirty();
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
	struct FStance{const TCHAR* Name;const TCHAR* Tool;float At;bool Duck;float Pitch;int32 Way=0;};
	static const FStance All[]={{TEXT("empty_idle"),TEXT(""),-1,false,0},{TEXT("empty_duck"),TEXT(""),-1,true,0},{TEXT("empty_down"),TEXT(""),-1,false,-60},{TEXT("empty_up"),TEXT(""),-1,false,50},
		{TEXT("axe_idle"),TEXT("Axe"),-1,false,0},{TEXT("axe_back"),TEXT("Axe"),.36f,false,0},{TEXT("axe_bite"),TEXT("Axe"),.57f,false,0},{TEXT("axe_past"),TEXT("Axe"),.74f,false,0},{TEXT("axe_t20"),TEXT("Axe"),.20f,false,0},{TEXT("axe_t45"),TEXT("Axe"),.45f,false,0},{TEXT("axe_t52"),TEXT("Axe"),.52f,false,0},{TEXT("axe_t85"),TEXT("Axe"),.85f,false,0},{TEXT("axe_duck"),TEXT("Axe"),-1,true,0},{TEXT("axe_down"),TEXT("Axe"),-1,false,-60},{TEXT("axe_up"),TEXT("Axe"),-1,false,60},{TEXT("axe_bite_up"),TEXT("Axe"),.57f,false,40},
		{TEXT("axedown_back"),TEXT("Axe"),.36f,false,0,1},{TEXT("axedown_t45"),TEXT("Axe"),.45f,false,0,1},{TEXT("axedown_t52"),TEXT("Axe"),.52f,false,0,1},{TEXT("axedown_bite"),TEXT("Axe"),.57f,false,0,1},{TEXT("axedown_past"),TEXT("Axe"),.74f,false,0,1},
		{TEXT("axelevel_back"),TEXT("Axe"),.36f,false,0,2},{TEXT("axelevel_t45"),TEXT("Axe"),.45f,false,0,2},{TEXT("axelevel_t52"),TEXT("Axe"),.52f,false,0,2},{TEXT("axelevel_bite"),TEXT("Axe"),.57f,false,0,2},{TEXT("axelevel_past"),TEXT("Axe"),.74f,false,0,2},
		{TEXT("axeup_back"),TEXT("Axe"),.36f,false,0,3},{TEXT("axeup_t45"),TEXT("Axe"),.45f,false,0,3},{TEXT("axeup_t52"),TEXT("Axe"),.52f,false,0,3},{TEXT("axeup_bite"),TEXT("Axe"),.57f,false,0,3},{TEXT("axeup_past"),TEXT("Axe"),.74f,false,0,3},
		{TEXT("pick_idle"),TEXT("Pick"),-1,false,0},{TEXT("pick_back"),TEXT("Pick"),.34f,false,0},{TEXT("pick_bite"),TEXT("Pick"),.57f,false,0},{TEXT("pick_past"),TEXT("Pick"),.70f,false,0},{TEXT("pick_t20"),TEXT("Pick"),.20f,false,0},{TEXT("pick_t45"),TEXT("Pick"),.45f,false,0},{TEXT("pick_t52"),TEXT("Pick"),.52f,false,0},{TEXT("pick_t85"),TEXT("Pick"),.85f,false,0},{TEXT("pick_duck"),TEXT("Pick"),-1,true,0},{TEXT("pick_down"),TEXT("Pick"),-1,false,-60},
		{TEXT("hammer_idle"),TEXT("Hammer"),-1,false,0},{TEXT("hammer_back"),TEXT("Hammer"),.34f,false,0},{TEXT("hammer_bite"),TEXT("Hammer"),.57f,false,0},{TEXT("hammer_down"),TEXT("Hammer"),-1,false,-60},{TEXT("hammer_t40"),TEXT("Hammer"),-1,false,-40},{TEXT("pick_t40"),TEXT("Pick"),-1,false,-40}};
	static int32 N=0;static double Since=0;
	const double Now=C->GetWorld()->GetTimeSeconds();
	if(N>=UE_ARRAY_COUNT(All))return;
	if(Since<=0)Since=Now;
	const FStance& Q=All[N];
	S->Held=FName(Q.Tool);Held=Q.At;AxeWay=Q.Way;C->bDuck=Q.Duck;Bitten=-1;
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
	Out+=TEXT("],\"faces\":[")+Faces+FString::Printf(TEXT("],\"grip\":[[%.3f,%.3f,%.3f],[%.3f,%.3f,%.3f]],\"shaft\":[%.4f,%.4f,%.4f],\"wrist\":[[%.1f,%.1f,%.1f],[%.1f,%.1f,%.1f]]}"),A.X,A.Y,A.Z,L.X,L.Y,L.Z,Up.X,Up.Y,Up.Z,Rig->Wrist[0].X,Rig->Wrist[0].Y,Rig->Wrist[0].Z,Rig->Wrist[1].X,Rig->Wrist[1].Y,Rig->Wrist[1].Z);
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
