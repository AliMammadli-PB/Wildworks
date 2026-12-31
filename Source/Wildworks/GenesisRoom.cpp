#include "GenesisRoom.h"
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "ContentStreaming.h"
#include "WWSound.h"
#include "Algo/Find.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/MorphTarget.h"
#include "Async/Async.h"
#include "BoneContainer.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/AssetManager.h"
#include "Engine/StaticMesh.h"
#include "Engine/StreamableManager.h"
#include "Engine/Texture.h"
#include "Engine/World.h"
#include "UnrealEngine.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "ReferenceSkeleton.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Scalability.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundWave.h"
#include "Kismet/GameplayStatics.h"

TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix,int32 Count); // WWCharacter.cpp

// ---- two clips, one through the other
void FGXReelClip::Take(float At,TArray<FTransform>& Out) const
{
	Out=First;
	const float X=FMath::Clamp(At*30.f,0.f,float(Pictures-1));
	const int32 A=FMath::Min(int32(X),Pictures-1),B=FMath::Min(A+1,Pictures-1);
	const float T=X-A;
	for (int32 I=0;I<Turns.Num();I++)
	{
		auto One=[&](int32 Picture){const int16* Q=&Turn[(Picture*Turns.Num()+I)*4];return FQuat(Q[0]/32767.,Q[1]/32767.,Q[2]/32767.,Q[3]/32767.);};
		FQuat Q=FQuat::FastLerp(One(A),One(B),T);
		Q.Normalize();
		Out[Turns[I]].SetRotation(Q);
	}
	for (int32 I=0;I<Goes.Num();I++) Out[Goes[I]].SetTranslation(FVector(FMath::Lerp(Go[A*Goes.Num()+I],Go[B*Goes.Num()+I],T)));
	for (int32 I=0;I<Grows.Num();I++) Out[Grows[I]].SetScale3D(FVector(FMath::Lerp(Grow[A*Grows.Num()+I],Grow[B*Grows.Num()+I],T)));
}
float FGXReelClip::Is(FName Which,float At) const
{
	const int32 I=Shapes.IndexOfByKey(Which);
	if (I==INDEX_NONE) return 0;
	const float X=FMath::Clamp(At*30.f,0.f,float(Pictures-1));
	const int32 A=FMath::Min(int32(X),Pictures-1),B=FMath::Min(A+1,Pictures-1);
	return FMath::Lerp(Shape[A*Shapes.Num()+I],Shape[B*Shapes.Num()+I],X-A);
}
float UGXActs::Is(FName Shape) const
{
	auto Of=[&](const TSharedPtr<const FGXReelClip>& Clip,const TSharedPtr<const FGXReelClip>& Side,float At)
	{
		const float Is1=Clip.IsValid()?Clip->Is(Shape,At):0;
		return Side.IsValid()&&Round>0?FMath::Lerp(Is1,Side->Is(Shape,At),Round):Is1;
	};
	const float New=Of(Now,NowSide,NowAt);
	return Was.IsValid()&&In<1?FMath::Lerp(Of(Was,WasSide,WasAt),New,In):New;
}
// Who looks down has let the lids down with it (lookD moves them 1.25 times as far as a blink): a blink on top drew them over the cheek, and a dark hollow stood where the eye was. So a blink only goes the rest of the way,
// and who only looks down keeps a slit open, through which one sees where to.
static float WWLid(float Blink,float Down)
{
	Down=FMath::Clamp(Down,0.f,1.f);
	const float Goes=1.25f*Down,Low=.75f*FMath::Tanh(Goes/.75f);
	return Low+(1+.2f*Down-Low)*Blink-Goes;
}
struct FGXActsProxy : public FAnimInstanceProxy
{
	explicit FGXActsProxy(UAnimInstance* Its):FAnimInstanceProxy(Its) {}
	virtual void PreUpdate(UAnimInstance* Its,float Dt) override
	{
		FAnimInstanceProxy::PreUpdate(Its,Dt);
		if (const auto* A=Cast<UGXActs>(Its)) {Now=A->Now;Was=A->Was;NowSide=A->NowSide;WasSide=A->WasSide;NowAt=A->NowAt;WasAt=A->WasAt;In=A->In;Round=A->Round;}
	}
	virtual bool Evaluate(FPoseContext& Out) override
	{
		Out.ResetToRefPose();
		if (!Now.IsValid()) return true;
		Take(Now,NowSide,NowAt,New);
		if (Was.IsValid()&&In<1&&Was->First.Num()==New.Num())
		{
			Take(Was,WasSide,WasAt,Old);
			for (int32 I=0;I<New.Num();I++) New[I].BlendWith(Old[I],1-In);
		}
		const FBoneContainer& Kept=Out.Pose.GetBoneContainer();
		for (int32 I=0;I<New.Num();I++)
		{
			const int32 Mesh=Kept.GetPoseBoneIndexForBoneName((*Now->Bones)[I]);
			if (Mesh==INDEX_NONE) continue;
			const FCompactPoseBoneIndex At=Kept.MakeCompactPoseIndex(FMeshPoseBoneIndex(Mesh));
			if (At.GetInt()!=INDEX_NONE) Out.Pose[At]=New[I];
		}
		return true;
	}
private:
	void Take(const TSharedPtr<const FGXReelClip>& Clip,const TSharedPtr<const FGXReelClip>& Side,float At,TArray<FTransform>& Out1)
	{
		Clip->Take(At,Out1);
		if (!Side.IsValid()||Round<=0||Side->First.Num()!=Out1.Num()) return;
		Side->Take(At,There);
		for (int32 I=0;I<Out1.Num();I++) Out1[I].BlendWith(There[I],Round);
	}
	TSharedPtr<const FGXReelClip> Now,Was,NowSide,WasSide;
	TArray<FTransform> New,Old,There;
	float NowAt=0,WasAt=0,In=1,Round=0;
};
FAnimInstanceProxy* UGXActs::CreateAnimInstanceProxy() {return new FGXActsProxy(this);}
FBoxSphereBounds UGXPlayedMesh::CalcBounds(const FTransform& LocalToWorld) const
{
	const TArray<FTransform>& Bones1=GetComponentSpaceTransforms();
	FBox Box(ForceInit);
	for (int32 I=1;I<Bones1.Num();I++) if (Bones1[I].GetScale3D().GetAbsMax()>.01) Box+=Bones1[I].GetTranslation(); // the first is the room's zero
	return Box.IsValid?FBoxSphereBounds(Box.ExpandBy(Round1)).TransformBy(LocalToWorld):Super::CalcBounds(LocalToWorld);
}

// ---- what stands where, in metres and degrees as Blender has them: X to the door, Y to the window, Z up
namespace WWRoomKit
{
	struct FMouth {const TCHAR* Id;const char* Digits;};
	const FMouth Mouths[]={
#include "GenesisMouths.inl"
	};
	struct FPut {FString Piece;float X=0,Y=0,Z=0,Yaw=0;};
	struct FCue {FString Act;float At=0;FString Sound;float Loud=0;FString Bone;}; // Bone: of the things, or of a body (NigarHere.ball_l)
	struct FHum {FString Sound;float Loud=0,X=0,Y=0,Z=0;TSet<FString> Acts;}; // goes round in these acts, from that place
	struct FGlow {float X=0,Y=0,Z=0,Watt=0,Kelvin=0,Size=0,ToX=0,ToY=0,ToZ=0,Reach=9;bool bStays=false,bShines=true;float Cone=0,Soft=0;FString Whom;FLinearColor Tint=FLinearColor::White;}; // as the film's lamps: watts of Blender's point light, or of its square one, which looks somewhere; bShines: things mirror it; Reach: how many metres it lights; Cone: degrees, of one that throws a cone; Whom: it lights this one alone; Tint: its colour, where Kelvin says none
	struct FActor1 {FString Name,Of;TArray<FString> In;TMap<FString,TSharedPtr<const FGXReelClip>> Clips;TSharedPtr<const TArray<FName>> Bones;TArray<FTransform> Rest;}; // Of: he wears it and it moves with him; In: the acts it is worn in, none: all; Rest: how his Bones rest
	struct FDraw {FString Act;float From=0,To=0;FString Bone;}; // where one looks who leaves the eyes alone: in this act, between these seconds, to this bone; none: where the clip looks
	struct FAsk {FString Bone;float X=0,Y=0,Z=0;}; // a thing in his reach: so far from this bone of the things, or in the room if there is none
	struct FStage // Began: what the clock on its wall shows first, in minutes; bNight: the storm outside Coast 4
	{
		FString Name;
		TArray<FPut> Puts;TArray<FGlow> Glows;TArray<FCue> Cues;TArray<FActor1> Whom;
		float Ev=0,White=6500,Lens=80;int32 Began=0;bool bNight=false;
		TArray<float> Chair; // where he sat in the film and which way he looked: for one who comes to the island (AGXGuest)
		TMap<FString,FVector2f> Times; // what the clock shows from an act on, and from which second of it; with it the clock does not go on by itself
		TMap<FString,FAsk> Asks;       // what his hand is asked for in an act: the word for the key stands beside it
		TSet<FString> Outside,Cuts; // acts looked at from beside him, where he has a head; acts that begin somewhere else, not where the last one left off
		TSet<FString> Free,Leads;   // acts in which the eyes are the player's; acts that take them back at once, for what his hand does
		TArray<FHum> Hums;
		TArray<FDraw> Draws;
	};
	const TCHAR* const Folder=TEXT("/Game/Genesis/Room/");
	constexpr float Seat[3]={-.30f,-.08f,1.28f}; // his eyes at the table, as long as no clip says it
	constexpr float Bright=100,Through=.35f;     // candela for each of the pictures' watts per steradian; seconds from one act into the next
	FVector Ue(double X,double Y,double Z) {return FVector(X*100,-Y*100,Z*100);}
	template<class T> T* Get(const FString& Path) {return LoadObject<T>(nullptr,*FString::Printf(TEXT("%s.%s"),*Path,*FPackageName::GetShortName(Path)),nullptr,LOAD_NoWarn|LOAD_Quiet);}
	FString Props(const FString& Stage) {return FString(Folder)+(Stage==TEXT("otaq")?FString(TEXT("RoomProps")):Stage+TEXT("/Props"));}
	FString Mesh1(const FString& Body,const FString& Stage) // a weaker computer has a fifth of the triangles of her hair, on the same bones (Tools/drape.py)
	{
		return Body==TEXT("Things")?Props(Stage):FString(Folder)+(Body==TEXT("NigarHair")&&Scalability::GetQualityLevels().FoliageQuality<2?FString(TEXT("NigarHairLight")):Body);
	}
	FString File(const FString& Stage,const TCHAR* Kind) {return FPaths::ProjectContentDir()/TEXT("Genesis/Stages")/Stage+Kind;}

	// Tools/reel.py wrote it, in this order.
	struct FReel
	{
		TArray<uint8> Data;int64 At=4;bool bGood=false;
		explicit FReel(const FString& From) {bGood=FFileHelper::LoadFileToArray(Data,*From)&&Data.Num()>8&&!FMemory::Memcmp(Data.GetData(),"GXR2",4);}
		bool Next(void* To,int64 Size)
		{
			bGood&=Size>=0&&At+Size<=Data.Num();
			if (!bGood) return false;
			if (Size>0) FMemory::Memcpy(To,Data.GetData()+At,Size);
			At+=Size;return true;
		}
		int32 Num() {uint32 N=0;Next(&N,4);if (N>50000000) bGood=false;return bGood?int32(N):0;}
		template<class T> void Many(TArray<T>& To,int64 Count) {bGood&=Count>=0&&At+Count*int64(sizeof(T))<=Data.Num();if (!bGood) return;To.SetNumUninitialized(int32(Count));Next(To.GetData(),Count*sizeof(T));}
		FString Word() {TArray<ANSICHAR> W;Many(W,Num());W.Add(0);return bGood?FString(UTF8_TO_TCHAR(W.GetData())):FString();}
	};
	bool Moves(const FString& From,FStage& Out)
	{
		FReel R(From);
		auto Bone=[](const float* F){FQuat Q(F[3],F[4],F[5],F[6]);Q.Normalize();return FTransform(Q,FVector(F[0],F[1],F[2]));};
		for (int32 Left=R.Num();Left>0&&R.bGood;Left--)
		{
			FActor1& One=Out.Whom.AddDefaulted_GetRef();
			One.Name=R.Word();
			auto Names=MakeShared<TArray<FName>>();
			TArray<float> Its;
			for (int32 N=R.Num();N>0&&R.bGood;N--) {Names->Add(FName(*R.Word()));R.Many(Its,7);if (R.bGood) One.Rest.Add(Bone(Its.GetData()));}
			One.Bones=Names;
			for (int32 N=R.Num();N>0&&R.bGood;N--)
			{
				const FString Act=R.Word();
				auto C=MakeShared<FGXReelClip>();
				C->Bones=Names;C->Pictures=R.Num();
				R.Many(Its,int64(Names->Num())*8);
				for (int32 B=0;B<Names->Num()&&R.bGood;B++) {FTransform& T=C->First.Add_GetRef(Bone(&Its[B*8]));T.SetScale3D(FVector(Its[B*8+7]));}
				for (auto* List:{&C->Turns,&C->Goes,&C->Grows}) {R.Many(*List,R.Num());for (const int32 I:*List) R.bGood&=Names->IsValidIndex(I);}
				for (int32 S=R.Num();S>0&&R.bGood;S--) C->Shapes.Add(FName(*R.Word()));
				const int64 P=C->Pictures;
				R.Many(C->Turn,P*C->Turns.Num()*4);R.Many(C->Go,P*C->Goes.Num());R.Many(C->Grow,P*C->Grows.Num());R.Many(C->Shape,P*C->Shapes.Num());
				R.bGood&=P>1;
				if (R.bGood) One.Clips.Add(Act,C);
			}
		}
		if (!R.bGood||R.At!=R.Data.Num()) {UE_LOG(LogTemp,Warning,TEXT("GENESIS reel %s cannot be read"),*From);return false;}
		return true;
	}
	// The bones of the body it is for have to rest as those did that were moved: told once, for a turn too many here is a broken arm there.
	void Check(const FStage& Of)
	{
		for (const FActor1& One:Of.Whom)
		{
			const auto* Mesh=One.Bones.IsValid()?Get<USkeletalMesh>(Mesh1(One.Name,Of.Name)):nullptr;
			if (!Mesh) continue;
			const FReferenceSkeleton& Its1=Mesh->GetRefSkeleton();
			int32 Off=0,Gone=0;float Far=0,Bent=0;FName Worst;
			for (int32 B=0;B<One.Rest.Num();B++)
			{
				const int32 I=Its1.FindBoneIndex((*One.Bones)[B]);
				if (I==INDEX_NONE) {Gone++;continue;}
				const FTransform Is=Its1.GetRefBonePose()[I],Was=One.Rest[B];
				const float D=float(FVector::Dist(Is.GetTranslation(),Was.GetTranslation())),W=float(FMath::RadiansToDegrees(Is.GetRotation().AngularDistance(Was.GetRotation())));
				if (D>.05f||W>.3f) Off++;
				if (D+W>Far+Bent) {Far=D;Bent=W;Worst=(*One.Bones)[B];}
			}
			TSet<FName> Has,Lacks;
			for (const auto& Shape:Mesh->GetMorphTargets()) if (Shape) Has.Add(Shape->GetFName());
			for (const auto& C:One.Clips) for (const FName Shape:C.Value->Shapes) if (!Has.Contains(Shape)&&!Shape.ToString().StartsWith(TEXT("_"))) Lacks.Add(Shape);
			if (Lacks.Num()) UE_LOG(LogTemp,Warning,TEXT("GENESIS reel %s: %s has no %s and %d shapes more"),*Of.Name,*One.Name,*Lacks.Array()[0].ToString(),Lacks.Num()-1);
			UE_LOG(LogTemp,Display,TEXT("GENESIS reel %s: %s, %d acts, %d bones, %d missing, %d rest elsewhere; the furthest %s by %.3f cm and %.2f degrees"),*Of.Name,*One.Name,One.Clips.Num(),One.Rest.Num(),Gone,Off,*Worst.ToString(),Far,Bent);
		}
	}
	bool Read(FStage& Out) // <Stage>.json, then its reel
	{
		FString Text;TSharedPtr<FJsonObject> J;
		if (!FFileHelper::LoadFileToString(Text,*File(Out.Name,TEXT(".json")))||!FJsonSerializer::Deserialize(TJsonReaderFactory<TCHAR>::Create(Text),J)||!J.IsValid()||!Moves(File(Out.Name,TEXT(".reel")),Out)) return false;
		using FRow=TArray<TSharedPtr<FJsonValue>>;
		auto Rows=[&](const TCHAR* Name1,int32 Wide,TFunctionRef<void(const FRow&)> Each)
		{
			const FRow* List=nullptr;
			if (J->TryGetArrayField(Name1,List)) for (const auto& V:*List) if (V->AsArray().Num()>=Wide) Each(V->AsArray());
		};
		auto Is=[](const FRow& R,int32 I){return float(R[I]->AsNumber());};
		Rows(TEXT("puts"),5,[&](const FRow& R){Out.Puts.Add({R[0]->AsString(),Is(R,1),Is(R,2),Is(R,3),Is(R,4)});});
		Rows(TEXT("cues"),5,[&](const FRow& R){Out.Cues.Add({R[0]->AsString(),Is(R,1),R[2]->AsString(),Is(R,3),R[4]->AsString()});});
		Rows(TEXT("lamps"),12,[&](const FRow& R){Out.Glows.Add({Is(R,0),Is(R,1),Is(R,2),Is(R,3),Is(R,4),Is(R,5),Is(R,6),Is(R,7),Is(R,8),Is(R,9),R[10]->AsBool(),R[11]->AsBool(),R.Num()>13?Is(R,12):0.f,R.Num()>13?Is(R,13):0.f,R.Num()>14?R[14]->AsString():FString(),R.Num()>17?FLinearColor(Is(R,15),Is(R,16),Is(R,17)):FLinearColor::White});});
		Rows(TEXT("worn"),2,[&](const FRow& R) // [what, whose, the acts it is worn in]
		{
			FActor1 One;One.Name=R[0]->AsString();One.Of=R[1]->AsString();
			if (R.Num()>2) for (const auto& V:R[2]->AsArray()) One.In.Add(V->AsString());
			Out.Whom.Add(MoveTemp(One));
		});
		auto Set=[&](const TCHAR* Name1,float& To){double V=To;J->TryGetNumberField(Name1,V);To=float(V);};
		Set(TEXT("ev"),Out.Ev);Set(TEXT("white"),Out.White);Set(TEXT("lens"),Out.Lens);
		float Began=0;Set(TEXT("clock"),Began);Out.Began=int32(Began);
		if (const TSharedPtr<FJsonObject>* At=nullptr;J->TryGetObjectField(TEXT("clocks"),At)) for (const auto& V:(*At)->Values)
		{
			const FRow* Two=nullptr;
			if (V.Value->TryGetArray(Two)&&Two->Num()>1) Out.Times.Add(FString(V.Key),FVector2f(Is(*Two,0),Is(*Two,1)));
			else Out.Times.Add(FString(V.Key),FVector2f(float(V.Value->AsNumber()),0));
		}
		Rows(TEXT("asks"),5,[&](const FRow& R){Out.Asks.Add(R[0]->AsString(),{R[1]->AsString(),Is(R,2),Is(R,3),Is(R,4)});});
		J->TryGetBoolField(TEXT("night"),Out.bNight);
		if (const FRow* Sat=nullptr;J->TryGetArrayField(TEXT("seat"),Sat)) for (const auto& V:*Sat) Out.Chair.Add(float(V->AsNumber()));
		auto Named=[&](const TCHAR* Field,TSet<FString>& To){const FRow* List=nullptr;if (J->TryGetArrayField(Field,List)) for (const auto& V:*List) To.Add(V->AsString());};
		Named(TEXT("outside"),Out.Outside);Named(TEXT("cuts"),Out.Cuts);Named(TEXT("free"),Out.Free);Named(TEXT("leads"),Out.Leads);
		Rows(TEXT("draws"),4,[&](const FRow& R){Out.Draws.Add({R[0]->AsString(),Is(R,1),Is(R,2),R[3]->AsString()});});
		Rows(TEXT("hums"),6,[&](const FRow& R)
		{
			auto& H=Out.Hums.Add_GetRef({R[0]->AsString(),Is(R,1),Is(R,2),Is(R,3),Is(R,4),{}});
			for (const auto& V:R[5]->AsArray()) H.Acts.Add(V->AsString());
		});
		for (FActor1& One:Out.Whom)
		{
			if (One.Of.IsEmpty()) continue;
			const auto* Of=Out.Whom.FindByPredicate([&](const FActor1& Who){return Who.Name==One.Of&&Who.Of.IsEmpty();});
			if (Of) for (const auto& C:Of->Clips) if (One.In.IsEmpty()||One.In.Contains(C.Key)) One.Clips.Add(C.Key,C.Value);
		}
		return true;
	}
}

bool FGXRoom::Built(const FString& Stage)
{
	static const bool bStills=FParse::Param(FCommandLine::Get(),TEXT("gxstills"));
	return !bStills&&IFileManager::Get().FileExists(*WWRoomKit::File(Stage,TEXT(".json")))&&IFileManager::Get().FileExists(*WWRoomKit::File(Stage,TEXT(".reel")))&&(Stage==TEXT("boat")||FPackageName::DoesPackageExist(WWRoomKit::Props(Stage))); // in the boat there are only the two of them
}
bool FGXRoom::IsOn(const FString& Stage) const {return IsOpen()&&On.IsValid()&&Stage==On->Name;}
const FGXRoom::FBody* FGXRoom::Things() const {return Bodies.FindByPredicate([](const FBody& One){return One.Name==TEXT("Things")&&One.Mesh.IsValid();});}
bool FGXRoom::Settled()
{
	if (!Set.IsValid()) return true;
	TInlineComponentArray<UPrimitiveComponent*> All;
	Set->GetComponents(All);
	for (const auto* One:All) if (One->IsPSOPrecaching()) return false;
	// Their clothes: the engine brings them by itself behind the dark (PrestreamTextures), and here it is only asked whether they are there. Told to bring them at once
	// (StreamAllResources) it first waited for the card and then went over every texture of the game: .1 to .3 s at every cut.
	if (Wears.IsEmpty()) for (auto* One:All)
	{
		TArray<UTexture*> Its;
		One->GetUsedTextures(Its,GetCachedScalabilityCVars().MaterialQualityLevel); // not Num: the engine wrote a report of an error for that, .4 s
		for (auto* T:Its) if (T) Wears.AddUnique(T);
	}
	Asks++;
	for (const auto& Weak:Wears)
	{
		// Not IsFullyStreamedIn: a picture whose finest sizes are not in the package never is, and the engine wrote a report of an error for asking, .18 s.
		auto* T=Weak.Get();
		if (!T) continue;
		const auto& Its=T->GetStreamableResourceState();
		if (!Its.IsValid()||!Its.bSupportsStreaming||Its.NumResidentLODs>=FMath::Min<int32>(Its.NumNonOptionalLODs,Its.MaxNumLODs-T->NumCinematicMipLevels)) continue;
		if (Asks<30||T->HasPendingInitOrStreaming()) return false; // what the card has no room for never comes whole
	}
	return true;
}
bool FGXRoom::Has(const FString& Name)
{
	for (const FBody& B:Bodies) if (B.Clips.Contains(Name)) return true;
	return false;
}
bool FGXRoom::Fetch(const FString& Stage,const TArray<FSoftObjectPath>& More)
{
	using namespace WWRoomKit;
	if (Stage.IsEmpty()||IsOn(Stage)) return true;
	if (Wants!=Stage)
	{
		if (Reads.IsValid()) Reads.Wait();
		Reads=TFuture<TSharedPtr<const FStage>>();Near.Reset();Comes.Reset();
		Wants=Stage;
		if (Built(Stage)) Reads=Async(EAsyncExecution::ThreadPool,[Stage]()->TSharedPtr<const FStage>
		{
			auto Its=MakeShared<FStage>();
			Its->Name=Stage;
			if (!Read(*Its)) return nullptr;
			return Its;
		});
	}
	if (Reads.IsValid())
	{
		if (!Reads.IsReady()) return false;
		Near=Reads.Consume();
		if (!Near.IsValid()) return true;
		TArray<FSoftObjectPath> All;
		auto Want=[&All](const FString& Path) {if (FPackageName::DoesPackageExist(Path)) All.AddUnique(FSoftObjectPath(Path+TEXT(".")+FPackageName::GetShortName(Path)));};
		for (const FActor1& One:Near->Whom) Want(Mesh1(One.Name,Stage));
		for (const FPut& P:Near->Puts) Want(P.Piece.StartsWith(TEXT("/"))?P.Piece:FString(Folder)+TEXT("Set/")+P.Piece);
		if (Near->bNight) for (const TCHAR* Piece:{TEXT("GX_RoomNight"),TEXT("GX_RoomRainA"),TEXT("GX_RoomRainB"),TEXT("GX_RoomDrop")}) Want(FString(Folder)+TEXT("Set/")+Piece);
		for (const FHum& Hum:Near->Hums) Want(TEXT("/Game/")+Hum.Sound);
		for (const FCue& Q:Near->Cues) {Want(TEXT("/Game/Genesis/")+Q.Sound);for (int32 I=0;I<6;I++) Want(FString::Printf(TEXT("/Game/Audio/%s_%03d"),*Q.Sound,I));}
		for (const auto& One:More) All.AddUnique(One);
		UE_LOG(LogTemp,Display,TEXT("GENESIS room %s: %d things are fetched before it opens"),*Stage,All.Num());
		if (All.Num()) Comes=UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(All));
	}
	return !Comes.IsValid()||Comes->HasLoadCompletedOrStalled();
}
bool FGXRoom::Asked(FVector& There) const
{
	const auto* Its=On.IsValid()&&Set.IsValid()?On->Asks.Find(Name1):nullptr;
	if (!Its) return false;
	const FBody* Touched=Its->Bone.IsEmpty()?nullptr:Things();
	There=(Touched?Touched->Mesh->GetSocketLocation(FName(Its->Bone)):Set->GetActorLocation())+WWRoomKit::Ue(Its->X,Its->Y,Its->Z);
	return true;
}
void FGXRoom::Around(TArray<FVector>& Out) const
{
	for (const FBody& B:Bodies) if (B.Mesh.IsValid()&&B.Mesh->IsVisible()&&B.Name.EndsWith(TEXT("Here"))&&!B.Name.StartsWith(TEXT("Eli")))
		for (const TCHAR* Bone:{TEXT("Head"),TEXT("neck_01"),TEXT("spine_03"),TEXT("spine_02"),TEXT("pelvis"),TEXT("upperarm_l"),TEXT("upperarm_r"),TEXT("lowerarm_l"),TEXT("lowerarm_r"),TEXT("hand_l"),TEXT("hand_r")}) Out.Add(B.Mesh->GetSocketLocation(Bone));
}
bool FGXRoom::Open(const FString& Stage)
{
	using namespace WWRoomKit;
	if (IsOn(Stage)) return true;
	auto* PC=Cast<APlayerController>(Home.C->GetController());
	if (!PC||!Built(Stage)) return false;
	const double Began=FPlatformTime::Seconds();
	if (Wants==Stage&&!Near.IsValid()&&Reads.IsValid()) Near=Reads.Consume(); // it waits for the file, which has begun to come
	TSharedPtr<const FStage> Its0=Wants==Stage?Near:nullptr;
	const bool bHere=Its0.IsValid()&&(!Comes.IsValid()||Comes->HasLoadCompletedOrStalled());
	if (!Its0.IsValid())
	{
		auto Its1=MakeShared<FStage>();
		Its1->Name=Stage;
		if (!Read(*Its1)) return false;
		Its0=Its1;
	}
	Shut();
	On=Its0;
	Check(*On);
	auto* World=Home.C->GetWorld();
	// Over the island and not beside it: what is streamed in goes by where the eye is, seen from above, and has to be there when he lands.
	const FVector Zero=FVector(Home.C->GetActorLocation().X,Home.C->GetActorLocation().Y,2000000);
	auto* A=World->SpawnActor<AActor>();
	if (!A) return false;
	auto* Root=NewObject<USceneComponent>(A);
	A->SetRootComponent(Root);Root->RegisterComponent();
	A->SetActorLocation(Zero);
	Set=A;
	// On the other stages whatever shines goes out with the current, but not the night outside; and what the film made brighter and darker goes by its name (_glow_<name>).
	auto Shining=[this](UPrimitiveComponent* M,int32 I)
	{
		const auto* Skin=M->GetMaterial(I);
		float Is=0;
		const FMaterialParameterInfo Glow(TEXT("Glow"));
		if (!Skin||!Skin->GetScalarParameterValue(Glow,Is)||Is<=0||Skin->GetName().EndsWith(TEXT("_Night"))) return;
		FShine& G=Shines.AddDefaulted_GetRef();
		G.Skin=M->CreateDynamicMaterialInstance(I);G.By=Glow;G.Full=Is;G.Name=Skin->GetName();
		static const float Wet=[]{float By=1;FParse::Value(FCommandLine::Get(),TEXT("gxroomrain="),By);return By;}(); // dev: how bright the rain is
		if (G.Name.EndsWith(TEXT("_Rain"))) {G.Full*=Wet;G.Name=TEXT("_bulb");} // it is seen by the light that falls out of the room, and goes with the bulb
	};
	auto Put=[&](const FPut& P)->UStaticMeshComponent*
	{
		auto* Mesh=Get<UStaticMesh>(P.Piece.StartsWith(TEXT("/"))?P.Piece:FString(Folder)+TEXT("Set/")+P.Piece); // the radio is the one of the island
		if (!Mesh) {UE_LOG(LogTemp,Warning,TEXT("GENESIS room: no %s"),*P.Piece);return nullptr;}
		auto* M=NewObject<UStaticMeshComponent>(A);
		M->SetStaticMesh(Mesh);
		M->SetMobility(EComponentMobility::Movable);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetupAttachment(Root);
		M->SetRelativeLocationAndRotation(Ue(P.X,P.Y,P.Z),FRotator(0,-P.Yaw,0));
		if (P.Piece==TEXT("GX_RoomPanes")) M->SetLightingChannels(false,false,true); // no lamp's own light on the window: it stood in the pane as a white disc in the night sky. The lamp itself is still mirrored there, behind its shade
		if (P.Piece==TEXT("GX_s19_Clear")) M->SetTranslucentSortPriority(50); // the frosted pane comes after all that is thin behind it: her lashes' shade lay sharp upon the blur
		M->RegisterComponent();
		// What shines by itself goes out with the current too: the bulbs, the bars of the clock, the lamp of the radio.
		for (int32 I=0;I<M->GetNumMaterials();I++)
		{
			const auto* Skin=M->GetMaterial(I);
			FString Of=Skin?Skin->GetName():FString();
			if (Of.StartsWith(TEXT("MI_GX_Room"))) Of.Split(TEXT("_"),nullptr,&Of,ESearchCase::CaseSensitive,ESearchDir::FromEnd);
			if (Of==TEXT("Water")) {Water=M->CreateDynamicMaterialInstance(I);continue;}
			const bool bBar=Of.Len()==3&&Of[0]=='D'&&FChar::IsDigit(Of[1]),bRadio=M->GetMaterialIndex("GX_FieldRadio_Lamp")==I;
			if (!bBar&&!bRadio&&Of!=TEXT("Dots")&&Of!=TEXT("Bulb")) {if (Stage!=TEXT("otaq")||Of==TEXT("Rain")) Shining(M,I);continue;}
			FShine& G=Shines.AddDefaulted_GetRef();
			G.Skin=M->CreateDynamicMaterialInstance(I);G.Bar=bBar?Of.Mid(1):bRadio?FString(TEXT("radio")):FString();G.Name=bRadio?TEXT("_rlamp"):Of==TEXT("Bulb")?TEXT("_bulb"):TEXT("_led"); // as the films call them
			TArray<FMaterialParameterInfo> Params;TArray<FGuid> Ids;
			if (G.Skin.IsValid()) G.Skin->GetAllScalarParameterInfo(Params,Ids);
			for (const auto& N:Params) if (N.Name==TEXT("Glow")||N.Name.ToString().Contains(TEXT("EmissiveStrength"))) {G.By=N;G.Skin->GetScalarParameterValue(N,G.Full);}
			if (bRadio) G.Full=1050;
		}
		return M;
	};
	for (const FPut& P:On->Puts) Put(P);
	// Outside: the night with the sea in it, a ball that lets neither the sun nor the moon of the island in, and the rain before the window and before the door, two storeys of each.
	if (auto* Night=On->bNight?Put({TEXT("GX_RoomNight"),0,0,0,0}):nullptr) Night->SetCastShadow(true);
	for (int32 I=0;I<(On->bNight?4:0);I++) {auto* Rain=Put({I%2?TEXT("GX_RoomRainB"):TEXT("GX_RoomRainA"),0,0,0,0});if (Rain) Rain->SetCastShadow(false);Rains.Add(Rain);}
	if (On->bNight) Drop=Put({TEXT("GX_RoomDrop"),0,0,0,0});
	if (Drop.IsValid()) Drop->SetCastShadow(false);
	for (const FGlow& G:On->Glows)
	{
		const FVector Way(G.ToX,-G.ToY,G.ToZ);
		const bool bCone=G.Cone>0,bFlat=!bCone&&!Way.IsNearlyZero();
		ULocalLightComponent* L=nullptr;
		if (bCone)
		{
			auto* Cone1=NewObject<USpotLightComponent>(A);
			Cone1->SetSourceRadius(G.Size*100);Cone1->SetOuterConeAngle(FMath::Clamp(G.Cone/2,1.f,80.f));Cone1->SetInnerConeAngle(FMath::Clamp(G.Cone/2*(1-G.Soft),0.f,80.f));
			Cone1->SetRelativeRotation(Way.Rotation());
			L=Cone1;
		}
		else if (bFlat)
		{
			auto* R=NewObject<URectLightComponent>(A);
			R->SetSourceWidth(G.Size*100);R->SetSourceHeight(G.Size*100);R->SetBarnDoorLength(0);
			R->SetRelativeRotation(Way.Rotation());
			L=R;
		}
		else {auto* Bulb=NewObject<UPointLightComponent>(A);Bulb->SetSourceRadius(G.Size*100);L=Bulb;}
		if (G.Whom.Len()) {L->SetLightingChannels(false,true,false);L->SetAffectGlobalIllumination(false);L->SetAffectReflection(false);} // on the second channel stand only those it is for
		L->SetMobility(EComponentMobility::Movable);
		L->SetupAttachment(Root);
		L->SetRelativeLocation(Ue(G.X,G.Y,G.Z));
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetAttenuationRadius(G.Reach*100);
		L->SetUseTemperature(G.Kelvin>0);L->SetTemperature(G.Kelvin>0?G.Kelvin:6500);
		if (G.Kelvin<=0) L->SetLightColor(G.Kelvin<-1?FLinearColor(1,.05f,.02f):G.Kelvin<0?FLinearColor(.12f,1,.25f):G.Tint); // -2: the red of the clock; -1: the green of the radio
		L->SetSpecularScale(G.bShines?1:0);
		L->SetCastShadows(G.Watt>.2f&&(!bFlat||G.bShines||(G.Watt>4.2f&&G.ToZ<.5f))); // the weak lamps that only stand for light thrown back by walls and table: half a millisecond of shadow each at 4K, and nobody sees it
		L->RegisterComponent();
		FLamp& Lamp=Lamps.AddDefaulted_GetRef();
		Lamp.Light=L;Lamp.Full=G.Watt/(bFlat?PI:4*PI)*Bright;Lamp.bStays=G.bStays; // a flat one sends it all to one side, most of it straight ahead
		L->SetIntensity(Lamp.Full);
		if (G.Kelvin==-1) Green=L;
	}
	for (const FActor1& One:On->Whom)
	{
		const FString& Name=One.Name;
		auto* Look1=Get<USkeletalMesh>(Mesh1(Name,Stage));
		if (!Look1) Look1=Get<USkeletalMesh>(FString(Folder)+Name);
		if (!Look1) {UE_LOG(LogTemp,Warning,TEXT("GENESIS room: no body %s"),*Name);continue;}
		auto* M=NewObject<UGXPlayedMesh>(A);
		M->SetSkeletalMesh(Look1);
		M->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		M->SetAnimInstanceClass(UGXActs::StaticClass());
		M->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetGenerateOverlapEvents(false);
		if (Name==TEXT("Things")) M->Round1=160; // a door is long, and hangs on one bone
		M->SetupAttachment(Root); // the clips are in the room's own measures: nobody is turned or moved here
		if (Name.EndsWith(TEXT("Hair"))) {M->SetCastShadow(false);M->bVisibleInRayTracing=false;} // a hundred thousand cards drawn into every lamp's shadow took 2.9 ms of 19.8 at 4K, and the head under them throws the same shadow
		if (Name.EndsWith(TEXT("Shade"))) {M->bCastHiddenShadow=true;M->SetHiddenInGame(true);} // he does not see his own head, and the wall does
		for (const FGlow& G:On->Glows) if (G.Whom.Len()&&Name.StartsWith(G.Whom)) M->SetLightingChannels(true,true,false);
		M->RegisterComponent();
		if (Stage!=TEXT("otaq")&&Name==TEXT("Things")) for (int32 I=0;I<M->GetNumMaterials();I++) Shining(M,I);
		M->SetVisibility(false,true);
		FBody& B=Bodies.AddDefaulted_GetRef();
		B.Mesh=M;B.Name=Name;B.Clips=One.Clips;
		for (const auto& Shape:Look1->GetMorphTargets()) if (Shape) B.Shapes.Add(Shape->GetFName());
	}
	if (const FBody* Moved=Things()) for (int32 I=0;I<Lamps.Num();I++) Lamps[I].bTurns=Moved->Mesh->GetBoneIndex(FName(*FString::Printf(TEXT("lamp%d"),I)))!=INDEX_NONE;
	A->PrestreamTextures(120,true); // they come behind the dark: Settled waits for them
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
	View.bOverride_LumenFrontLayerTranslucencyReflections=true;View.LumenFrontLayerTranslucencyReflections=true; // a tea glass is seen by what it mirrors
	// The film's own curve (Blender's AgX, medium high contrast) within a thousandth or two from black to white: the engine's crushes a glove in the dark and burns a face by the lamp.
	View.bOverride_FilmSlope=true;View.FilmSlope=.672f;View.bOverride_FilmToe=true;View.FilmToe=.615f;View.bOverride_FilmShoulder=true;View.FilmShoulder=.199f;
	View.bOverride_FilmBlackClip=true;View.FilmBlackClip=0;View.bOverride_FilmWhiteClip=true;View.FilmWhiteClip=.239f;
	View.bOverride_BloomIntensity=true;View.BloomIntensity=.5f;
	View.bOverride_VignetteIntensity=true;View.VignetteIntensity=.35f;
	View.bOverride_DepthOfFieldFstop=true;View.DepthOfFieldFstop=22; // the eye has no soft background here: he looks where he likes
	PC->SetViewTarget(E);
	Home.C->SetActorHiddenInGame(true);
	Look=Drift=FVector2D::ZeroVector;Rests=0;Turned=0;Hums.Reset();Clock=0;Lit=0;LitTo=1;Rise=.4f;Name1.Reset();Then1.Reset();Shown=On.IsValid()?On->Began:0;ActAt=ActLong=0;Mix=1;Mouth.Reset();Jaw=Lips=0;
	ClockTo=FVector2f(-1,0);
	Wears.Reset();Asks=0;
	Wants.Reset();Near.Reset();Keeps=MoveTemp(Comes);Comes.Reset(); // what is said later is wanted too: it stays as long as the room
	UE_LOG(LogTemp,Display,TEXT("GENESIS room %s: %d pieces, %d lamps, %d bodies, set up in %.0f ms%s"),*On->Name,On->Puts.Num(),Lamps.Num(),Bodies.Num(),(FPlatformTime::Seconds()-Began)*1000,bHere?TEXT(""):TEXT("; not all of it was there before"));
	return true;
}
void FGXRoom::Shut()
{
	if (!Set.IsValid()&&!Eye.IsValid()) return;
	if (auto* PC=Home.C?Cast<APlayerController>(Home.C->GetController()):nullptr) PC->SetViewTarget(Home.C);
	if (Home.C) Home.C->SetActorHiddenInGame(false);
	if (Eye.IsValid()) Eye->Destroy();
	if (Set.IsValid()) Set->Destroy();
	Wears.Reset();Keeps.Reset();Eye.Reset();Set.Reset();Bodies.Reset();Lamps.Reset();Shines.Reset();Rains.Reset();Drop.Reset();Water.Reset();Green.Reset();On.Reset();
}
float FGXRoom::Act(const FString& Name,const FString& Then)
{
	float Long1=0;
	if (!Has(Name)) {UE_LOG(LogTemp,Warning,TEXT("GENESIS room: nobody plays %s"),*Name);return 0;}
	const bool bAside=On.IsValid()&&On->Outside.Contains(Name),bJumps=On.IsValid()&&(On->Cuts.Contains(Name)||bAside!=On->Outside.Contains(Name1));
	if (bJumps) {bCuts=true;Look=FVector2D::ZeroVector;Turned=0;}
	const FString Side1=Name+TEXT("_Side");
	for (FBody& B:Bodies)
	{
		auto* M=B.Mesh.Get();
		auto* Its=M?Cast<UGXActs>(M->GetAnimInstance()):nullptr;
		if (!Its) continue;
		const TSharedPtr<const FGXReelClip> Next=B.Clips.FindRef(Name);
		if (Next.IsValid()) Long1=FMath::Max(Long1,Next->Long());
		// Whoever has no clip in this act is not in the room.
		const bool bWasThere=M->GetVisibleFlag();
		M->SetVisibility(Next.IsValid(),true);
		if (B.Name.EndsWith(TEXT("Shade"))) M->SetCastHiddenShadow(!bAside); // seen from beside he has his face on (EliFace), and that throws its own
		Its->Was=bWasThere&&Next.IsValid()&&!bJumps?Its->Now:nullptr;Its->WasSide=Its->Was.IsValid()?Its->NowSide:nullptr;Its->WasAt=Its->NowAt;
		Its->Now=Next;Its->NowSide=B.Clips.FindRef(Side1);Its->NowAt=0;Its->In=Its->Was.IsValid()?0:1;
	}
	if (const FVector2f* At=On.IsValid()?On->Times.Find(Name):nullptr) ClockTo=*At; // Tick turns it, in the dark the act has for it
	if (On.IsValid()&&Set.IsValid()&&On->Hums.Num())
	{
		Hums.SetNum(On->Hums.Num());
		for (int32 I=0;I<Hums.Num();I++)
		{
			const auto& H=On->Hums[I];
			auto* Its=Hums[I].Get();
			const bool bOn=H.Acts.Contains(Name);
			if (!bOn) {if (Its) Its->FadeOut(.25f,0);Hums[I].Reset();continue;}
			if (Its) continue;
			auto* Wave=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/%s.%s"),*H.Sound,*FPaths::GetCleanFilename(H.Sound)),nullptr,LOAD_NoWarn|LOAD_Quiet);
			if (!Wave) {UE_LOG(LogTemp,Warning,TEXT("GENESIS room: no sound %s"),*H.Sound);continue;}
			Wave->bLooping=true;
			Its=UGameplayStatics::SpawnSoundAttached(Wave,Set->GetRootComponent(),NAME_None,Set->GetActorLocation()+WWRoomKit::Ue(H.X,H.Y,H.Z),EAttachLocation::KeepWorldPosition,true,H.Loud*WWFx,1,0,WWReach(EWWReach::Step));
			if (Its) {Its->FadeIn(.2f,1);Hums[I]=Its;}
		}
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
FVector FGXRoom::Place(const FString& Of) const // a bone of the things, or of a body (NigarHere.ball_l)
{
	FString Whose,Bone=Of;
	if (!Of.Split(TEXT("."),&Whose,&Bone)) Whose=TEXT("Things");
	const FBody* B=Bodies.FindByPredicate([&](const FBody& One){return One.Name==Whose;});
	return B&&B->Mesh.IsValid()?B->Mesh->GetSocketLocation(FName(Bone)):Eye.IsValid()?Eye->GetActorLocation():FVector::ZeroVector;
}
void FGXRoom::Hear(float From,float To)
{
	if (!On.IsValid()) return;
	for (const auto& Q:On->Cues)
	{
		if (Q.Loud<=0||Name1!=Q.Act||Q.At<From||Q.At>=To) continue;
		const FVector At=Place(Q.Bone);
		const auto Any=WWLoadSounds(*Q.Sound,6);
		USoundBase* One=Any.Num()?Any[FMath::RandHelper(Any.Num())].Get():LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/%s.%s"),*Q.Sound,*Q.Sound),nullptr,LOAD_NoWarn|LOAD_Quiet); // or one of the machines' own
		if (One) WWSay(Home.C,One,At,EWWReach::Step,Q.Loud);
		else UE_LOG(LogTemp,Warning,TEXT("GENESIS room: no sound %s"),*Q.Sound);
	}
}
void FGXRoom::Pose(FBody& B,float Dt)
{
	auto* M=B.Mesh.Get();
	auto* Its=M?Cast<UGXActs>(M->GetAnimInstance()):nullptr;
	if (!Its||!M->GetVisibleFlag()) return; // IsVisible would say no of the one that is only a shadow
	Its->NowAt=Its->Now.IsValid()?FMath::Min(ActAt,Its->Now->Long()):0;
	Its->In=FMath::SmoothStep(0.f,1.f,Mix);Its->Round=FMath::SmoothStep(0.f,1.f,Turned);
	if (Mix>=1) {Its->Was.Reset();Its->WasSide.Reset();}
	const bool bHis=!Speaks.IsEmpty()&&B.Name.StartsWith(Speaks)&&Name1!=TEXT("Ask")&&!Name1.EndsWith(TEXT("_Said"));
	const float Open=bHis?FMath::Min(1.f,Jaw*3):0;
	for (const FName Shape:B.Shapes)
	{
		float Is=Its->Is(Shape);
		if (Shape=="jaw") Is=FMath::Max(Is,bHis?Jaw*.42f:0.f);
		else if (Shape=="blinkL"||Shape=="blinkR") Is=WWLid(Is,Its->Is("lookD"));
		else if (Shape=="ee") Is=FMath::Max(Is,FMath::Max(0.f,Lips)*.55f*Open);
		else if (Shape=="oh") Is=FMath::Max(Is,FMath::Max(0.f,-Lips)*.6f*Open);
		M->SetMorphTarget(Shape,Is);
	}
}
void FGXRoom::Tick(float Dt,APlayerController* PC,bool bLook)
{
	auto* E=Eye.Get();
	if (!IsOpen()||!On.IsValid()||!E||!PC) return;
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
	// What is no shape of theirs, but of the scene (Tools/stage_acts.py): the tea in the basin, the width of the picture, how bright it is and each of its lamps, and where a lamp that turns looks.
	for (FLamp& L:Lamps) L.By=1;
	for (FShine& G:Shines) G.Is=1;
	if (const auto* Its=Touched?Cast<UGXActs>(Touched->Mesh->GetAnimInstance()):nullptr)
	{
		if (Its->Now.IsValid()) for (const FName Shape:Its->Now->Shapes)
		{
			FString Which=Shape.ToString();
			if (Which.RemoveFromStart(TEXT("_lamp"))) {const int32 I=FCString::Atoi(*Which);if (Lamps.IsValidIndex(I)) Lamps[I].By=Its->Is(Shape);}
			else if (Which.RemoveFromStart(TEXT("_glow"))) {const float Is=Its->Is(Shape);for (FShine& G:Shines) if (G.Name.EndsWith(Which)) G.Is=Is;} // with the line before its name: "_lampon"
		}
		for (int32 I=0;I<Lamps.Num();I++)
		{
			const FName At1(*FString::Printf(TEXT("lamp%d"),I)),To1(*FString::Printf(TEXT("lampto%d"),I));
			if (!Lamps[I].bTurns||!Lamps[I].Light.IsValid()) continue;
			const FVector Is=Touched->Mesh->GetSocketLocation(At1),To=Touched->Mesh->GetSocketLocation(To1);
			Lamps[I].Light->SetWorldLocationAndRotation(Is,(To-Is).Rotation());
		}
		if (Water.IsValid()) Water->SetScalarParameterValue("Stain",Its->Is("_water"));
		if (const float Wide=Its->Is("_lens");Wide>1) E->GetCameraComponent()->SetFieldOfView(Wide);
		if (Its->Now.IsValid()&&Its->Now->Shapes.Contains("_ev")) E->GetCameraComponent()->PostProcessSettings.AutoExposureBias=Its->Is("_ev");
	}

	// The lamps. The bulb on a line that a small generator feeds is never quite still; the green one beats evenly, and it stays when all else is out.
	Lit=FMath::FInterpConstantTo(Lit,LitTo,Dt,Rise);
	const float Line1=1+.012f*FMath::Sin(Clock*7.3f)+.018f*FMath::PerlinNoise1D(Clock*2.1f);
	const float Beat=.35f+.65f*FMath::SmoothStep(-.2f,.5f,FMath::Sin(Clock*2*PI/1.6f));
	for (FLamp& L:Lamps) if (L.Light.IsValid()) L.Light->SetIntensity(L.Full*L.By*(L.Light==Green?Beat:L.bStays?1.f:Lit*Line1));
	// The clock goes on while he sits there.
	static const TCHAR* const Bars[]={TEXT("abcdef"),TEXT("bc"),TEXT("abged"),TEXT("abgcd"),TEXT("fgbc"),TEXT("afgcd"),TEXT("afgedc"),TEXT("abc"),TEXT("abcdefg"),TEXT("abcdfg")};
	if (ClockTo.X>=0&&ActAt>=ClockTo.Y) {Shown=int32(ClockTo.X);ClockTo.X=-1;}
	const int32 Min=On->Times.IsEmpty()?On->Began+int32(Clock/60):Shown,Digits[]={Min/600%10,Min/60%10,Min%60/10,Min%10};
	for (FShine& G:Shines)
	{
		if (!G.Skin.IsValid()) continue;
		const bool bBar=G.Bar.Len()==2;
		const int32 Which=bBar?FMath::Clamp(G.Bar[0]-'0',0,3):0;
		int32 Found=0;
		const bool bOff=bBar&&!FString(Bars[Digits[Which]]).FindChar(G.Bar[1],Found);
		G.Skin->SetScalarParameterValueByInfo(G.By,G.Full*G.Is*(bOff?0:G.Bar==TEXT("radio")?Beat:Lit*Line1));
	}
	for (int32 I=0;I<Rains.Num();I++) if (Rains[I].IsValid()) // 9 m a second, blown the way its streaks lean: along the wall
	{
		const float Down=FMath::Fmod(Clock*9+I/2*3.5f,7.f),Blown=.3f*(Down-3.5f);
		Rains[I]->SetRelativeLocation(WWRoomKit::Ue(I%2?0:Blown,I%2?Blown:0,3.2f-Down));
	}
	const auto* const Bowl=Algo::FindByPredicate(On->Puts,[](const WWRoomKit::FPut& P){return P.Piece==TEXT("GX_RoomBasin");});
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
	const bool bFree=On->Free.Contains(Name1);
	Look.X=FMath::Clamp(Look.X+By.X,-100.,bFree?118.:FMath::Clamp(Look.X,100.,118.));
	Look.Y=FMath::Clamp(Look.Y+By.Y,-70.-Way.Pitch,60.-Way.Pitch);
	Turned=FMath::FInterpTo(Turned,FMath::Clamp((float(Look.X)-10)/40,0.f,1.f),Dt,7);
	if (On->Leads.Contains(Name1)) Look=FMath::Vector2DInterpTo(Look,FVector2D::ZeroVector,Dt,3.2f);
	else if (Rests>6&&!bFree) Look=FMath::Vector2DInterpTo(Look,FVector2D::ZeroVector,Dt,1.4f);
	else if (Rests>2.5f&&bFree) // he waits and lets it come: the eyes go where any would, no quicker than a head turns
	{
		const auto* Drawn=On->Draws.FindByPredicate([&](const auto& One){return One.Act==Name1&&ActAt>=One.From&&ActAt<One.To;});
		if (Drawn)
		{
			FVector2D Goal=FVector2D::ZeroVector;
			if (!Drawn->Bone.IsEmpty())
			{
				const FRotator To=(Place(Drawn->Bone)-Here).Rotation();
				Goal=FVector2D(FMath::Clamp(FMath::FindDeltaAngleDegrees(Way.Yaw,To.Yaw),-100.,118.),FMath::Clamp(To.Pitch-Way.Pitch,-40.,30.));
			}
			const FVector2D Step=(Goal-Look)*FMath::Min(1.f,Dt*2.2f);
			Drift=FMath::Vector2DInterpTo(Drift,Step.GetClampedToMaxSize(70*Dt)/FMath::Max(Dt,.001f),Dt,5);
			Look+=Drift*Dt;
		}
	}
	if (Rests<=0||!bFree) Drift=FVector2D::ZeroVector;
	if (On->Outside.Contains(Name1)) Look=Look.ClampAxes(-14.,14.); // a picture of him, not his own eyes
	if (bCuts&&PC->PlayerCameraManager) PC->PlayerCameraManager->SetGameCameraCutThisFrame(); // nothing of the last picture is drawn into this one
	bCuts=false;
	if (Aside.Num()>4) {E->SetActorLocationAndRotation(Set->GetActorLocation()+WWRoomKit::Ue(Aside[0],Aside[1],Aside[2]),FRotator(Aside[4],-Aside[3],0));return;}
	E->SetActorLocationAndRotation(Here,FRotator(Way.Pitch+Look.Y,Way.Yaw+Look.X,Way.Roll*FMath::Max(0.,1-Look.Size()/30)));
}
FString FGXRoom::Where() const {return IsOpen()?FString::Printf(TEXT("room %s: %s at %.1f of %.1f s, looks %.0f %.0f"),On.IsValid()?*On->Name:TEXT(""),*Name1,ActAt,ActLong,Look.X,Look.Y):FString();}

// ---- on the island
AGXGuest::AGXGuest()
{
	PrimaryActorTick.bCanEverTick=true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}
bool AGXGuest::Sit(const FString& Stage,const TCHAR* First)
{
	using namespace WWRoomKit;
	FStage Its;
	Its.Name=Stage;
	if (!FGXRoom::Built(Stage)||!Read(Its)||Its.Chair.Num()<4) return false;
	const FTransform There=FTransform(FRotator(0,-Its.Chair[3],0),Ue(Its.Chair[0],Its.Chair[1],Its.Chair[2])).Inverse();
	for (const FActor1& One:Its.Whom)
	{
		auto* Look1=Get<USkeletalMesh>(One.Name==TEXT("Things")?Props(Stage):FString(Folder)+One.Name);
		if (!Look1) continue;
		auto* M=NewObject<UGXPlayedMesh>(this);
		M->SetSkeletalMesh(Look1);
		M->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		M->SetAnimInstanceClass(UGXActs::StaticClass());
		M->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetGenerateOverlapEvents(false);
		if (One.Name==TEXT("Things")) M->Round1=160;
		if (One.Name.EndsWith(TEXT("Hair"))) M->SetCastShadow(false); // as in the rooms
		if (One.Name==TEXT("NigarHair")) for (int32 I=0;I<M->GetNumMaterials();I++) if (auto* Lock=M->CreateDynamicMaterialInstance(I)) {Lock->SetScalarParameterValue("Mirrors",.15f);Lock->SetScalarParameterValue("Scatter",.1f);} // under the open sky every hair mirrored it, and she was grey
		M->SetupAttachment(GetRootComponent());
		M->SetRelativeTransform(There);
		M->RegisterComponent();
		FPart& P=Parts.AddDefaulted_GetRef();
		P.Mesh=M;P.Clips=One.Clips;
		for (const auto& Shape:Look1->GetMorphTargets()) if (Shape) P.Shapes.Add(Shape->GetFName());
	}
	Under=There.GetLocation();
	for (const FCue& Q:Its.Cues) Steps.Add({Q.Act,Q.Sound,Q.Bone,Q.At,Q.Loud});
	Calm=First;Play(First);
	UE_LOG(LogTemp,Display,TEXT("GENESIS guest: %s, %d bodies"),*Stage,Parts.Num());
	return Parts.Num()>0;
}
void AGXGuest::Play(const TCHAR* Act)
{
	if (Doing==Act) return;
	Doing=Act;Mix=0;
	for (FPart& P:Parts)
	{
		auto* A=P.Mesh.IsValid()?Cast<UGXActs>(P.Mesh->GetAnimInstance()):nullptr;
		const TSharedPtr<const FGXReelClip> Next=P.Clips.FindRef(Doing);
		if (!A||!Next.IsValid()) continue;
		A->Was=A->Now;A->WasAt=A->NowAt;A->Now=Next;A->NowAt=0;A->In=A->Was.IsValid()?0:1;
	}
}
void AGXGuest::Hear(const FString& Id)
{
	Mouth.Reset();SaidFor=0;Still=0;
	const FString File1=FPaths::GetCleanFilename(Id);
	for (const auto& M:WWRoomKit::Mouths) if (File1==M.Id) Mouth=ANSI_TO_TCHAR(M.Digits);
	Play(TEXT("Looks_Loop"));
}
bool AGXGuest::Way(const TCHAR* Act,TArray<FVector>& Out) const
{
	for (const FPart& P:Parts)
	{
		const TSharedPtr<const FGXReelClip> Its=P.Clips.FindRef(Act);
		const int32 Hip=Its.IsValid()&&Its->Bones.IsValid()?Its->Bones->IndexOfByKey(FName("pelvis")):INDEX_NONE;
		if (Hip<1||!P.Mesh.IsValid()) continue;
		TArray<FTransform> Now1;
		for (float T=0;T<=Its->Long();T+=.5f) {Its->Take(T,Now1);Out.Add(P.Mesh->GetComponentTransform().TransformPosition((Now1[Hip]*Now1[0]).GetLocation()));}
		return true;
	}
	return false;
}
void AGXGuest::Come(const TCHAR* Act)
{
	Play(Act);
	bComes=true;Mix=1;
	for (FPart& P:Parts) if (auto* A=P.Mesh.IsValid()?Cast<UGXActs>(P.Mesh->GetAnimInstance()):nullptr) {A->Was.Reset();A->In=1;}
}
FVector AGXGuest::Hips() const
{
	for (const FPart& P:Parts) if (P.Mesh.IsValid()&&P.Mesh->DoesSocketExist("pelvis")) return P.Mesh->GetSocketLocation("pelvis");
	return GetActorLocation();
}
void AGXGuest::Raise(float By) {for (FPart& P:Parts) if (P.Mesh.IsValid()) P.Mesh->SetRelativeLocation(Under+FVector(0,0,By));}
void AGXGuest::Tick(float Dt)
{
	Super::Tick(Dt);
	if (GetAttachParentActor()) bHeld=true;
	else if (bHeld) {Destroy();return;}
	SaidFor+=Dt;Mix=FMath::Min(1.f,Mix+Dt/1.3f);
	const int32 At=int32(SaidFor*25)*2;
	const bool bSays=Mouth.IsValidIndex(At+1);
	Still=bSays?0:Still+Dt;
	if (Still>5&&!bComes&&Calm==TEXT("Fire_Loop")) Play(*Calm);
	Jaw=FMath::FInterpTo(Jaw,bSays?(Mouth[At]-'0')/9.f:0.f,Dt,26);
	Lips=FMath::FInterpTo(Lips,bSays?(Mouth[At+1]-'4')/(Mouth[At+1]>'4'?5.f:4.f):0.f,Dt,16);
	float Till=0;bool bOver=false;
	const float Open=FMath::Min(1.f,Jaw*3);
	for (FPart& P:Parts)
	{
		auto* A=P.Mesh.IsValid()?Cast<UGXActs>(P.Mesh->GetAnimInstance()):nullptr;
		if (!A||!A->Now.IsValid()) continue;
		const float Whole=FMath::Max(.1f,A->Now->Long());
		A->NowAt=Doing.EndsWith(TEXT("_Loop"))?FMath::Fmod(A->NowAt+Dt,Whole):FMath::Min(A->NowAt+Dt,Whole);A->In=FMath::SmoothStep(0.f,1.f,Mix);
		if (bComes) {Till=FMath::Max(Till,A->NowAt);bOver|=A->NowAt>=Whole;}
		if (Mix>=1) A->Was.Reset();
		for (const FName Shape:P.Shapes)
		{
			float Is=A->Is(Shape);
			if (Shape=="jaw") Is=FMath::Max(Is,Jaw*.42f);
			else if (Shape=="blinkL"||Shape=="blinkR") Is=WWLid(Is,A->Is("lookD"));
			else if (Shape=="ee") Is=FMath::Max(Is,FMath::Max(0.f,Lips)*.55f*Open);
			else if (Shape=="oh") Is=FMath::Max(Is,FMath::Max(0.f,-Lips)*.6f*Open);
			P.Mesh->SetMorphTarget(Shape,Is);
		}
	}
	if (!bComes) return;
	for (const FStep& Q:Steps)
	{
		if (Q.Act!=Doing||Q.At>=Till||Q.At<Till-Dt) continue;
		FString Whose,Bone;
		Q.Bone.Split(TEXT("."),&Whose,&Bone);
		const auto* Its=Parts.FindByPredicate([&](const FPart& P){return P.Mesh.IsValid()&&P.Mesh->DoesSocketExist(FName(Bone));});
		const auto Any=WWLoadSounds(Q.Sound==TEXT("step")?TEXT("footstep_grass"):*Q.Sound,6);
		if (Any.Num()) WWSay(this,Any[FMath::RandHelper(Any.Num())],Its?Its->Mesh->GetSocketLocation(FName(Bone)):GetActorLocation(),EWWReach::Step,Q.Loud);
	}
	if (bOver) {bComes=false;Still=0;Raise(0);Play(*Calm);}
}
