// The closed shaft on the island. The pick opens it, planks and rope make the way down, and a lantern is wanted below. The tunnels stand twenty-two
// metres under the entrance, where the mountain covers them; one goes down and up in the dark of a blink. Tofig, whom the tales in the vale speak of,
// went down here for one more load.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSound.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWMine
{
	constexpr double Deep=2200,Cell=400;      // cm: how far under the entrance, and one piece of tunnel
	constexpr int32 Left=41500;               // ids of what lies there to be picked up, after those of GenesisIsland.cpp
	enum : int32 { Props=1, Rails=2 };
	struct FCell{const TCHAR* Model;int32 X,Y,Turn,With;}; // Turn: quarter turns, X to Y. The pieces and the sides they open to are in Art/genesis/found/models.json
	// Two rooms and a round way between them, so that nobody has to walk back the way they came. Tools/mine_check.py looks that no opening leads into the bare rock.
	const FCell Cells[]={
		{TEXT("MineShaft"),0,0,0,0},{TEXT("MineEnd"),-1,0,2,0},{TEXT("MineStraight"),1,0,0,Props|Rails},{TEXT("MineJunction"),2,0,0,Rails},{TEXT("MineStraight2"),3,0,0,Props|Rails},
		{TEXT("MineRoom"),5,0,0,0},{TEXT("MineEnd"),7,0,0,0},{TEXT("MineEnd"),5,-2,3,0},
		{TEXT("MineStraight"),5,2,1,Props},{TEXT("MineStraight2"),5,3,1,Props},
		{TEXT("MineRoom"),5,5,0,0},{TEXT("MineEnd"),7,5,0,0},{TEXT("MineEnd"),5,7,1,0},{TEXT("MineStraight"),3,5,0,Props},
		{TEXT("MineStraight2"),2,1,1,Props},{TEXT("MineStraight"),2,2,1,0},{TEXT("MineStraight2"),2,3,1,Props},{TEXT("MineStraight"),2,4,1,Props},{TEXT("MineBend"),2,5,2,0}};
	struct FThing{const TCHAR* Model;FVector At;float Yaw,Size;bool Solid;}; // in the mine's own measure, cm
	const FThing Things[]={
		{TEXT("MineLift"),{0,0,0},0,1,true},
		// The room by the shaft: where they ate.
		{TEXT("Bench"),{1830,-330,0},4,1,true},{TEXT("CookPot"),{1700,-120,0},30,1,false},{TEXT("BlanketRoll"),{2400,-420,0},70,1,false},{TEXT("Blanket"),{2380,-260,0},84,1,false},
		{TEXT("CrateAshore"),{2420,330,0},12,.8f,true},{TEXT("MinePump"),{1650,400,0},90,1,true},
		// The far room, under the best of the ore: his cart, and what he had filled it with.
		{TEXT("MineCart"),{2130,2160,0},24,1,true},{TEXT("MineCartLoad"),{2130,2160,0},24,1,false},{TEXT("OutcropTitanium"),{2440,1700,-20},0,1.5f,true},{TEXT("OutcropTitanium"),{2450,1980,-30},130,1.2f,true},
		{TEXT("OutcropQuartz"),{1600,1640,-20},40,1.4f,true},{TEXT("OutcropQuartz"),{1590,2380,-20},210,1.7f,true},{TEXT("OutcropTitanium"),{2380,2420,-25},300,1.6f,true},{TEXT("Rubble3"),{1890,2470,-20},75,.35f,true}};
	struct FFind{FName Item;int32 Count;FVector2D At;};
	const FFind Finds[]={{"Titanium",40,{2010,2080}},{"Titanium",12,{2300,1800}},{"Titanium",12,{2290,2330}},{"Quartz",20,{1730,1700}},{"Quartz",20,{1720,2290}},{"Coal",24,{850,1010}},{"Gear",6,{2290,300}},{"Cable",10,{1790,340}},{"Rope",4,{1010,120}}};
	const TPair<FName,int32> Way[]={{"Plank",8},{"Rope",4}};
	const FVector Foot(400,0,0),Load(2130,2160,0); // where one comes down; his cart
}

// Sets it all out, once, when the world is furnished. Without the models (Tools/found_import.py) the shaft stays closed.
void UGenesisSession::LayMine()
{
	using namespace WWMine;
	const auto* Isle=AWWIsland::Of(C);
	const int32 Place1=Isle?Isle->PlaceKind.IndexOfByKey(FName("Shaft")):-1;
	bMine=false;
	if (Place1<0) return;
	MineMouth=Land(Isle->PlaceAt[Place1]);
	MineFoot=FTransform(FRotator(0,40,0),MineMouth+FRotator(0,40,0).RotateVector(FVector(-400,0,-Deep))); // 40: as MineEntrance stands in Tools/island_build.py
	int32 Missing=0;
	auto Put=[&](const TCHAR* What,FVector At,float Yaw1,float Size,bool Solid)
	{
		auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),What,What,What),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Mesh) {Missing++;return;}
		auto* A=Spawn("Cube",MineFoot.TransformPosition(At),40+Yaw1,Solid);
		A->GetStaticMeshComponent()->SetStaticMesh(Mesh);
		A->SetActorScale3D(FVector(Size));
		A->Tags.Add("GenesisMine");
	};
	Put(TEXT("MineShaft"),FVector::ZeroVector,0,1,true);
	if (Missing) return;
	for (const auto& P:Cells)
	{
		const FVector Mid(P.X*Cell,P.Y*Cell,0);
		const FRotator Quarter(0,90.f*P.Turn,0);
		if (P.X||P.Y) Put(P.Model,Mid,90.f*P.Turn,1,true);
		if (P.With&Props) for (double Along:{-100.,100.}) Put(TEXT("MineTimber"),Mid+Quarter.RotateVector(FVector(Along,0,0)),90.f*P.Turn,1,true);
		if (P.With&Rails) Put(TEXT("MineRails"),Mid,90.f*P.Turn,1,false);
	}
	for (int32 I=1;I<5;I++) Put(TEXT("MineShaftUp"),FVector(0,0,I*Cell),0,1,true);
	auto* Lid=Spawn("Cube",MineFoot.TransformPosition(FVector(0,0,5*Cell+45)),40,true); // no daylight falls in from above
	Lid->SetActorScale3D(FVector(5,5,.8));
	for (const auto& T:Things) Put(T.Model,T.At,T.Yaw,T.Size,T.Solid);
	for (double Along:{-38.,38.}) Put(TEXT("MineCartAxle"),Load+FRotator(0,24,0).RotateVector(FVector(Along,0,32.5)),24,1,false);
	for (int32 I=0;I<UE_ARRAY_COUNT(Finds);I++)
		if (!S->Collected.Contains(Left+I)&&Model(Finds[I].Item)) AddPickup(Finds[I].Item,MineFoot.TransformPosition(FVector(Finds[I].At,8)),Finds[I].Count,Left+I,37.f*I);
	bMine=true;
	UE_LOG(LogTemp,Display,TEXT("GENESIS mine: %d pieces at %s, %d models missing"),int32(UE_ARRAY_COUNT(Cells)),*MineFoot.GetLocation().ToCompactString(),Missing);
}
bool UGenesisSession::InMine(FVector P) const // in the tunnels, or fallen out of them
{
	if (!bMine) return false;
	const FVector In=MineFoot.InverseTransformPosition(P);
	return In.X>-1000&&In.X<3400&&In.Y>-1400&&In.Y<3400&&In.Z>-6000&&In.Z<WWMine::Deep-120;
}
FVector UGenesisSession::Above(FVector P) const
{
	return InMine(P)?Land(MineMouth+FRotator(0,40,0).Vector()*330)+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+6):P;
}
// What E means at the shaft: 6 the way in, 7 the way out.
int32 UGenesisSession::MineKey() const
{
	if (!bMine||MineGo!=0) return 0;
	const FVector Me=C->GetActorLocation();
	if (InMine(Me)) return MineFoot.InverseTransformPosition(Me).Size2D()<560?7:0;
	return FVector::DistSquared2D(Me,MineMouth)<420.*420&&FMath::Abs(Me.Z-MineMouth.Z)<320?6:0;
}
FString UGenesisSession::MineSays(int32 What) const
{
	if (What==7) return GX("    /    Yuxarı qalx","    /    Climb up","    /    Yukarı çık");
	if (S->Milestones.Contains("MineOpen")) return GX("    /    Şaxtaya en","    /    Go down the shaft","    /    Madene in");
	FString Need=FString::Printf(TEXT("    %s %d/1"),*Name("Pick"),FMath::Min(1,C->Inventory->CountOf("Pick")));
	for (const auto& N:WWMine::Way) Need+=FString::Printf(TEXT("    %s %d/%d"),*Name(N.Key),FMath::Min(C->Inventory->CountOf(N.Key),N.Value),N.Value);
	return GX("    /    Şaxtanı aç","    /    Open the shaft","    /    Madeni aç")+Need;
}
void UGenesisSession::MineUse(int32 What)
{
	if (What==6&&!S->Milestones.Contains("MineOpen"))
	{
		bool Enough=C->Inventory->CountOf("Pick")>0;
		for (const auto& N:WWMine::Way) Enough&=C->Inventory->CountOf(N.Key)>=N.Value;
		if (!Enough) {Feedback(GX("Külüng qapını açar, taxta və ip aşağı yol olar","The pick opens the door; planks and rope make a way down","Kazma kapıyı açar, tahta ve ip aşağı yol olur"));return;}
		for (const auto& N:WWMine::Way) C->Inventory->Add(N.Key,-N.Value);
		S->Milestones.Add("MineOpen");
		C->Jolt(3);C->Sound(C->ForgeSounds,1.f);
		Save();
	}
	if (What==6&&C->Inventory->CountOf("Lantern")<=0) {Feedback(GX("Aşağı zülmətdir. Fənər lazımdır","It is pitch dark down there. A lantern is needed","Aşağısı zifiri karanlık. Fener gerek"));return;}
	MineGo=What==6?1:-1;MineFade=0;
	C->GetCharacterMovement()->StopMovementImmediately();
	if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(0,1,.55f,FLinearColor::Black,false,true);
	if (const auto* Steps1=C->Steps.Find("wood_walk")) C->Foot(Steps1->List,C->GetActorLocation()-FVector(0,0,80),.8f,.9f);
}
void UGenesisSession::MineTick(float Dt)
{
	if (!bMine||!Alive()) {MineGo=0;return;}
	using namespace WWMine;
	const float Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	auto Stand1=[&](FVector P,float Yaw1)
	{
		C->GetCharacterMovement()->StopMovementImmediately();
		C->SetActorLocation(P+FVector(0,0,Half+6),false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=Cast<APlayerController>(C->GetController())) PC->SetControlRotation(FRotator(0,Yaw1,0));
	};
	if (MineGo!=0&&(MineFade+=Dt)>.7f)
	{
		if (MineGo>0) {Stand1(MineFoot.TransformPosition(Foot),40);if (!bLantern) Lantern();}
		else Stand1(Land(MineMouth+FRotator(0,40,0).Vector()*330),40);
		if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1,0,.9f,FLinearColor::Black,false,false);
		if (const auto* Steps1=C->Steps.Find("rock_walk")) C->Foot(Steps1->List,C->GetActorLocation()-FVector(0,0,80),.8f,1);
		MineGo=0;
		Save();
		return;
	}
	const FVector Me=C->GetActorLocation();
	if (!InMine(Me)) return;
	const FVector In=MineFoot.InverseTransformPosition(Me);
	if (In.Z<-200) {Stand1(MineFoot.TransformPosition(Foot),40);UE_LOG(LogTemp,Warning,TEXT("GENESIS mine: fell out of it at %s"),*In.ToCompactString());return;} // nobody is lost down here
	if (!S->Milestones.Contains("Tofig")&&FVector::DistSquared2D(In,Load)<330.*330)
	{
		S->Milestones.Add("Tofig");
		Feedback(GX("Tofiqin son yükü. Qırx nəfərin maaşı","Tofig's last load. The pay of forty people","Tofig'in son yükü. Kırk kişinin maaşı"));ToastTime=8;
		C->Sound(C->UiSelect,.35f);
	}
}
// -gxeratest: the way through it is free, from piece to piece, for someone of the player's size.
void UGenesisSession::MineTest()
{
#if !UE_BUILD_SHIPPING
	using namespace WWMine;
	auto Expect=[&](bool Good,const FString& What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS MINE ok: %s"),*What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS MINE FAIL: %s"),*What);}};
	if (!AWWIsland::Of(C)) return;
	Expect(bMine,TEXT("the tunnels stand"));
	if (!bMine) return;
	const float Wide=C->GetCapsuleComponent()->GetScaledCapsuleRadius(),Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector2D Path[]={{1,0},{2,0},{3,0},{4.1,0},{5,.9},{5,2},{5,3},{5,4.1},{4.1,5},{3,5},{2,5},{2,4},{2,3},{2,2},{2,1},{2,0}};
	FCollisionQueryParams Q(NAME_None,false,C);
	int32 Shut=0,Bare=0;
	for (int32 I=0;I<UE_ARRAY_COUNT(Path);I++)
	{
		const FVector A=MineFoot.TransformPosition(FVector(Path[I]*Cell,Half+32)),B=MineFoot.TransformPosition(FVector(Path[(I+1)%UE_ARRAY_COUNT(Path)]*Cell,Half+32)); // 32: loose stones and rails are stepped over
		FHitResult H;
		if (I+1<UE_ARRAY_COUNT(Path)&&C->GetWorld()->SweepSingleByChannel(H,A,B,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Wide,Half),Q))
		{Shut++;UE_LOG(LogTemp,Display,TEXT("GENESIS MINE from %d to %d: %s in the way at %s"),I,I+1,H.GetComponent()&&Cast<UStaticMeshComponent>(H.GetComponent())?*GetNameSafe(Cast<UStaticMeshComponent>(H.GetComponent())->GetStaticMesh()):TEXT("something"),*MineFoot.InverseTransformPosition(H.ImpactPoint).ToCompactString());}
		Bare+=!C->GetWorld()->LineTraceTestByChannel(A,A-FVector(0,0,400),ECC_Visibility,Q);
	}
	Expect(!Shut,FString::Printf(TEXT("the way round is free: %d of %d stretches shut"),Shut,int32(UE_ARRAY_COUNT(Path))-1));
	Expect(!Bare,FString::Printf(TEXT("there is a floor everywhere: %d places without"),Bare));
	double Least=1e9;
	for (double X=-1000;X<=3400;X+=200) for (double Y=-1400;Y<=3400;Y+=200) {const FVector P=MineFoot.TransformPosition(FVector(X,Y,0));Least=FMath::Min(Least,Land(P).Z-P.Z);}
	Expect(Least>700,FString::Printf(TEXT("the mountain covers it by %.0f m at the least"),Least/100));
	Expect(InMine(MineFoot.TransformPosition(Foot))&&!InMine(MineMouth)&&!InMine(MineMouth-FVector(0,0,50)),TEXT("below is below, and the entrance is not"));
#endif
}
