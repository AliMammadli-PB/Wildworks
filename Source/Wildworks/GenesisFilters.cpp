// The filter house of the crew, behind what stands of their hall in the vale (the third of S->Places). The page in the mine leads to it; the yellow key that lay
// beside that page opens its door, and inside there is the lever somebody lifted once. Pulled down, every filter lasts twice as long.
// S->Milestones: YellowKey (he has it), FilterOpen (the door), FilterKey (the lever is down; the name is from when the page itself did it, and those saves keep it).
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWHut // in its own measure: the middle of its floor, the door to +X
{
	const FVector Door(150,0,0),Pivot(-128,-34,64),Letter(-135.6,44,142);
	constexpr float Raised=8,Lowered=112; // how far the lever leans into the room, degrees
	constexpr double Behind=314;          // from the middle of the hall to the middle of the hut
}

void UGenesisSession::LayFilters()
{
	auto* Isle=AWWIsland::Of(C);
	FilterDoor.Reset();FilterArm.Reset();
	if (!Isle||S->Places.Num()<3||S->Places[2].Radius<=0) return;
	const FVector Mid=S->Places[2].Pos+FVector(0,WWHut::Behind,0);
	// Level, over the highest ground under it, and with its door to the side where there is the least to climb.
	double High=-1e9,Low=1e9,Step[2]={0,0};
	for (double X:{-140.,0.,140.}) for (double Y:{-140.,0.,140.}) {const double Z=Land(Mid+FVector(X,Y,0)).Z;High=FMath::Max(High,Z);Low=FMath::Min(Low,Z);}
	if (Low<-1000000) return;
	const double Floor=High+16;
	for (int32 I=0;I<2;I++) for (double Y:{-60.,0.,60.}) Step[I]=FMath::Max(Step[I],FMath::Abs(Floor-Land(Mid+FVector(I?-250:250,Y,0)).Z));
	// Behind it stand its two drums, 304 from the middle: a trunk, a rock or a bank there counts against that side.
	double Back[2]={0,0};
	FCollisionQueryParams Q(NAME_None,false,C);
	for (int32 I=0;I<2;I++)
	{
		for (double X:{190.,250.,310.}) for (double Y:{-90.,0.,90.}) Back[I]=FMath::Max(Back[I],Land(Mid+FVector(I?X:-X,Y,0)).Z-Floor);
		if (C->GetWorld()->OverlapAnyTestByObjectType(FVector(Mid.X+(I?232:-232),Mid.Y,Floor+150),FQuat::Identity,FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllStaticObjects),FCollisionShape::MakeBox(FVector(72,95,110)),Q)) Back[I]+=150;
	}
	const bool bWest=Step[1]+Back[1]<Step[0]+Back[0]-10;
	FilterAt=FTransform(FRotator(0,bWest?180:0,0),FVector(Mid.X,Mid.Y,Floor));
	auto Set=[&](FName What,FVector At,float Turn,bool bSolid=true)
	{
		auto* A=Spawn(What,FilterAt.TransformPosition(At),FilterAt.Rotator().Yaw+Turn,bSolid);
		A->GetStaticMeshComponent()->SetCastShadow(true);
		A->Tags.Add("GenesisThing");
		return A;
	};
	// One model for the whole hut, or as long as there is none the pieces the player builds with.
	auto* Whole=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/Found/GX_FilterHouse/StaticMeshes/GX_FilterHouse.GX_FilterHouse"),nullptr,LOAD_NoWarn|LOAD_Quiet);
	if (Whole) Set("Cube",FVector::ZeroVector,0)->GetStaticMeshComponent()->SetStaticMesh(Whole);
	else
	{
	Set("Base",FVector::ZeroVector,0);
	if (Floor-Low>70) Set("Footing",FVector::ZeroVector,0);
	Set("Wall",FVector(-150,0,0),0);Set("Wall",FVector(0,bWest?-150:150,0),90);
	Set("Window",FVector(0,bWest?150:-150,0),90); // to the hall: whoever has no key can see the lever through it
	Set("DoorFrame",WWHut::Door,0);Set("Roof",FVector(0,0,300),0);
	}
	const double Climb=Step[bWest?1:0]; // a step of the same stones before the door; the model has two of its own
	if (Climb>(Whole?82:38)) Set("Base",FVector(Whole?400:300,0,-(Whole?FMath::Min(76.,Climb*.7):FMath::Min(34.,Climb*.5))),0);
	const auto& M=S->Milestones;
	FilterSwing=M.Contains("FilterOpen")||M.Contains("FilterKey")?1:0;
	FilterDown=M.Contains("FilterKey")?1:0;
	FilterDoor=Set("Door",WWHut::Door,0);
	if (auto* Leaf=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/Found/GX_FilterHouseDoor/StaticMeshes/GX_FilterHouseDoor.GX_FilterHouseDoor"),nullptr,LOAD_NoWarn|LOAD_Quiet)) FilterDoor->GetStaticMeshComponent()->SetStaticMesh(Leaf);
	// The box on the wall and its arm: the models, or plain iron as long as there are none.
	const FLinearColor Iron(.05f,.055f,.05f),Red(.38f,.05f,.03f);
	auto Own=[&](const TCHAR* What,const TCHAR* Shape,FVector Size,FVector Shift,FLinearColor Tint)
	{
		auto* A=Set(Shape,WWHut::Pivot,0,false);
		if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),What,What,What),nullptr,LOAD_NoWarn|LOAD_Quiet)) {A->GetStaticMeshComponent()->SetStaticMesh(Mesh);return A;}
		A->SetActorScale3D(Size);Color(A->GetStaticMeshComponent(),Tint);
		A->GetStaticMeshComponent()->SetVisibility(true);
		A->AddActorWorldOffset(FilterAt.TransformVector(Shift));
		return A;
	};
	Own(TEXT("FilterBox"),TEXT("Cube"),FVector(.2,.34,.62),FVector(-10,0,0),Iron);
	auto* Hub=Set("Cube",WWHut::Pivot,0,false); // turns; the arm hangs on it, so that a plain shape and a model lean about the same point
	Hub->GetStaticMeshComponent()->SetStaticMesh(nullptr);
	auto* Arm=Own(TEXT("FilterLever"),TEXT("Cylinder"),FVector(.045,.045,.84),FVector(6,0,42),Red);
	Arm->AttachToActor(Hub,FAttachmentTransformRules::KeepWorldTransform);
	FilterArm=Hub;
	LayNote("accounts",FilterAt.TransformPosition(WWHut::Letter),FilterAt.Rotator().Yaw+180);
	if (NotesLaid.Num()&&NotesLaid.Last().IsValid()) NotesLaid.Last()->SetActorRotation(FilterAt.GetRotation()*FRotationMatrix::MakeFromXZ(FVector(0,0,1),FVector(1,0,0)).ToQuat()); // pinned to its board: X is up the page, Z looks into the room
	FilterPose();
	if (!Isle->PlaceKind.Contains("FilterHouse")) {Isle->PlaceKind.Add("FilterHouse");Isle->PlaceAt.Add(FVector(Mid.X,Mid.Y,Floor));}
	UE_LOG(LogTemp,Display,TEXT("GENESIS filter house at %s, door to the %s, %.0f to climb, ground %.0f lower at one corner"),*FilterAt.GetLocation().ToCompactString(),bWest?TEXT("west"):TEXT("east"),Step[bWest?1:0],Floor-Low);
	UE_LOG(LogTemp,Display,TEXT("GENESIS filter drums: %.0f in their way (the other side %.0f)"),Back[bWest?1:0],Back[bWest?0:1]);
}
void UGenesisSession::FilterPose()
{
	if (FilterDoor.IsValid())
	{
		const FRotator Shut=FilterAt.Rotator(),Now(0,Shut.Yaw+95*FMath::SmoothStep(0.f,1.f,FilterSwing),0);
		const FVector Hinge(0,65,0);
		FilterDoor->SetActorLocationAndRotation(FilterAt.TransformPosition(WWHut::Door)-Shut.RotateVector(Hinge)+Now.RotateVector(Hinge),Now);
		FilterDoor->GetStaticMeshComponent()->SetCollisionResponseToChannel(ECC_Pawn,FilterSwing>0?ECR_Ignore:ECR_Block); // nobody is pushed by it
	}
	if (FilterArm.IsValid())
	{
		// It is heavy: slow to start, then it falls into its place.
		const float T=FilterDown,Lean=FMath::Lerp(WWHut::Raised,WWHut::Lowered,T*T*(1.9f-.9f*T));
		FilterArm->SetActorRotation(FRotator(0,FilterAt.Rotator().Yaw,0)+FRotator(-Lean,0,0));
	}
}
void UGenesisSession::FilterTick(float Dt)
{
	if (!FilterDoor.IsValid()) return;
	const float Open1=S->Milestones.Contains("FilterOpen")||S->Milestones.Contains("FilterKey")?1:0,Down1=S->Milestones.Contains("FilterKey")?1:0;
	if (Open1==FilterSwing&&Down1==FilterDown) return;
	const float Was=FilterDown;
	FilterSwing=FMath::FInterpConstantTo(FilterSwing,Open1,Dt,.9f);
	FilterDown=FMath::FInterpConstantTo(FilterDown,Down1,Dt,.62f);
	FilterPose();
	if (Was<1&&FilterDown>=1)
	{
		C->Jolt(2);C->Sound(C->ForgeSounds,1.f);
		Feedback(GX("Filtrlər iki dəfə çox işləyir","Filters last twice as long","Filtreler iki kat uzun dayanır"));ToastTime=8;
	}
}
// 26 the door, 27 the lever.
int32 UGenesisSession::FilterKey1() const
{
	if (!FilterDoor.IsValid()||S->Milestones.Contains("FilterKey")||!NoteOf(Focus.Get()).IsNone()) return 0; // the letter hangs beside the lever
	const FVector Eye=C->Camera->GetComponentLocation(),Look=C->GetControlRotation().Vector();
	auto Seen1=[&](FVector P,double Reach,double Near){return FVector::DistSquared(P,Eye)<Reach*Reach&&((P-Eye).GetSafeNormal()|Look)>Near;};
	if (!S->Milestones.Contains("FilterOpen")) return Seen1(FilterAt.TransformPosition(WWHut::Door+FVector(0,0,130)),250,.7)?26:0;
	return FilterSwing>=1&&Seen1(FilterAt.TransformPosition(WWHut::Pivot+FVector(10,0,50)),260,.8)?27:0;
}
FString UGenesisSession::FilterSays(int32 What) const
{
	if (What==27) return GX("    /    Qolu iki əllə endir","    /    Pull the lever down with both hands","    /    Kolu iki elle indir");
	return S->Milestones.Contains("YellowKey")?GX("    /    Sarı açarla aç","    /    Open with the yellow key","    /    Sarı anahtarla aç"):GX("    /    Bağlıdır. Kilidin üstündə sarı boya var","    /    Locked. There is yellow paint on the lock","    /    Kilitli. Kilidin üstünde sarı boya var");
}
void UGenesisSession::FilterUse(int32 What)
{
	if (What==26&&!S->Milestones.Contains("YellowKey")) {C->Sound(C->PickSounds,.5f);return;}
	S->Milestones.AddUnique(What==26?FName("FilterOpen"):FName("FilterKey"));
	C->Sound(C->ForgeSounds,What==26?.45f:.6f);
	Save();
}
// dev: part of -gxeratest on the island.
void UGenesisSession::FilterTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS FILTERS ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS FILTERS FAIL: %s"),What);}};
	Expect(FilterDoor.IsValid()&&FilterArm.IsValid(),TEXT("the filter house stands"));
	if (!FilterDoor.IsValid()) return;
	const TArray<FName> Miles=S->Milestones,Read1=S->Notes,Seen2=S->Seen;
	auto& M=S->Milestones;
	auto Pass2=[&]{for (int32 I=0;I<40;I++) FilterTick(.1f);};
	M.Remove("FilterKey");M.Remove("FilterOpen");M.Remove("YellowKey");FilterSwing=FilterDown=0;FilterPose();
	Expect(NotesLaid.ContainsByPredicate([](const TWeakObjectPtr<AStaticMeshActor>& W){return W.IsValid()&&W->Tags.Num()>1&&W->Tags[1]=="accounts";}),TEXT("its letter hangs there"));
	FilterUse(26);Pass2();Expect(FilterSwing<=0,TEXT("shut without the key"));
	S->Notes.Remove("filter_key");ReadNote("filter_key");bNote=false;Hush();
	Expect(M.Contains("YellowKey")&&!M.Contains("FilterKey")&&S->Seen.Contains("FilterHouse"),TEXT("the page in the mine gives the key and the way"));
	FilterUse(26);Pass2();Expect(FilterSwing>=1&&FilterDown<=0,TEXT("the key opens it"));
	FHitResult Hit;
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);
	const FVector In=FilterAt.TransformPosition(FVector(40,0,110)),Out=FilterAt.TransformPosition(FVector(330,0,110));
	Expect(!C->GetWorld()->SweepSingleByChannel(Hit,Out,In,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,70),Q),TEXT("one can walk in"));
	if (Hit.GetActor()) UE_LOG(LogTemp,Display,TEXT("GENESIS FILTERS in the way: %s"),*Hit.GetActor()->GetName());
	FilterUse(27);Pass2();Expect(FilterDown>=1&&M.Contains("FilterKey"),TEXT("the lever comes down"));
	S->Milestones=Miles;S->Notes=Read1;S->Seen=Seen2;
	FilterSwing=M.Contains("FilterOpen")||M.Contains("FilterKey")?1:0;FilterDown=M.Contains("FilterKey")?1:0;FilterPose();
#endif
}
#undef GX
