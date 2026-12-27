// The closed shaft on the island. The pick opens it, planks and rope make the way down, and a lantern is wanted below. The tunnels stand twenty-two
// metres under the entrance, where the mountain covers them; one goes down and up in the dark of a blink. Tofig, whom the tales in the vale speak of,
// went down here for one more load. Behind a dam of planks stands the water: with the pump mended and power at the entrance it goes, the lamps burn,
// the lift runs again, and the last room is open.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSound.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundWave.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWMine
{
	constexpr double Deep=2200,Cell=400;      // cm: how far under the entrance, and one piece of tunnel
	constexpr int32 Left=41500;               // ids of what lies there to be picked up, after those of GenesisIsland.cpp
	enum : int32 { Props=1, Rails=2 };
	struct FCell{const TCHAR* Model;int32 X,Y,Turn,With;}; // Turn: quarter turns, X to Y. The pieces and the sides they open to are in Art/genesis/found/models.json, in Blender's axes: +Y there is -Y here
	// Two rooms and a round way between them, so that nobody has to walk back the way they came, and one more behind the dam. Tools/mine_check.py looks that no opening leads into the bare rock.
	const FCell Cells[]={
		{TEXT("MineShaft"),0,0,0,0},{TEXT("MineEnd"),-1,0,2,0},{TEXT("MineStraight"),1,0,0,Props|Rails},{TEXT("MineJunction"),2,0,2,Rails},{TEXT("MineStraight2"),3,0,0,Props|Rails},
		{TEXT("MineRoom"),5,0,1,0},{TEXT("MineEnd"),7,0,0,0},{TEXT("MineStraight2"),5,-2,1,0},
		{TEXT("MineRoom"),5,-4,1,0},{TEXT("MineEnd"),7,-4,0,0},{TEXT("MineEnd"),5,-6,3,0},{TEXT("MineEnd"),3,-4,2,0},
		{TEXT("MineStraight"),5,2,1,Props},{TEXT("MineStraight2"),5,3,1,Props},
		{TEXT("MineRoom"),5,5,1,0},{TEXT("MineEnd"),7,5,0,0},{TEXT("MineEnd"),5,7,1,0},{TEXT("MineStraight"),3,5,0,Props},
		{TEXT("MineStraight2"),2,1,1,Props},{TEXT("MineStraight"),2,2,1,0},{TEXT("MineStraight2"),2,3,1,Props},{TEXT("MineStraight"),2,4,1,Props},{TEXT("MineBend"),2,5,1,0}};
	struct FThing{const TCHAR* Model;FVector At;float Yaw,Size;bool Solid;}; // in the mine's own measure, cm
	const FThing Things[]={
		{TEXT("MineLift"),{0,0,0},0,1,true},
		// The room by the shaft.
		{TEXT("CrateAshore"),{2420,330,0},12,.8f,true},{TEXT("MinePump"),{1650,400,0},90,1,true},
		// The far room, under the best of the ore: his cart, and what he had filled it with.
		{TEXT("MineCart"),{2130,2160,0},24,1,true},{TEXT("MineCartLoad"),{2130,2160,0},24,1,false},{TEXT("OutcropTitanium"),{2440,1700,-20},0,1.5f,true},{TEXT("OutcropTitanium"),{2450,1980,-30},130,1.2f,true},
		{TEXT("OutcropQuartz"),{1600,1640,-20},40,1.4f,true},{TEXT("OutcropQuartz"),{1590,2380,-20},210,1.7f,true},{TEXT("OutcropTitanium"),{2380,2420,-25},300,1.6f,true},{TEXT("Rubble3"),{1890,2470,-20},75,.35f,true},
		// Behind the dam: the ore they never brought up, and a crate.
		{TEXT("OutcropTitanium"),{2440,-1960,-20},15,1.8f,true},{TEXT("OutcropTitanium"),{1570,-1930,-25},140,1.6f,true},{TEXT("OutcropTitanium"),{2460,-1330,-25},260,1.4f,true},{TEXT("OutcropQuartz"),{1560,-1290,-20},80,1.6f,true},
		{TEXT("OutcropQuartz"),{2150,-2050,-20},200,1.3f,true},{TEXT("CrateAshore"),{1840,-2010,18},35,.8f,true}};
	struct FFind{FName Item;int32 Count;FVector2D At;};
	const FFind Finds[]={{"Titanium",40,{2010,2080}},{"Titanium",12,{2345,1815}},{"Titanium",12,{2290,2330}},{"Quartz",20,{1730,1700}},{"Quartz",20,{1680,2340}},{"Coal",24,{850,1010}},{"Gear",6,{2290,300}},{"Cable",10,{1845,395}},{"Rope",4,{1010,82}},
		{"Titanium",60,{2335,-1795}},{"Titanium",40,{1720,-1780}},{"Quartz",40,{1640,-1445}},{"Sulfur",20,{2300,-1500}},{"Filter",10,{1960,-1960}}}; // only added to: the save knows them by number
	const TPair<FName,int32> Way[]={{"Plank",8},{"Rope",4}};
	const FVector Foot(400,0,0),Load(2130,2160,0),Pump(1650,400,0),Dam(2000,-800,0),Crate(1840,-2010,0); // where one comes down; his cart
	const TPair<FName,int32> Mend[]={{"Gear",4},{"Cable",6},{"Concrete",4}}; // what the pump needs
	constexpr float Needs=15;                 // kW to spare on a pole by the entrance
	constexpr double Top=1600;                // the lift: how far up it goes before the dark
	const FVector Hinge(9.5,54,0);constexpr float Swing=96; // of the door in the dam, which opens towards the water (Art/genesis/found/models.json, MineGateDoor; Blender's Y the other way round)
	const FVector Lamps[]={{520,120,215},{1210,-110,215},{1760,-420,235},{2400,380,235},{1650,2300,235},{2350,1720,235},{800,1400,205},{1640,-1290,235},{2300,-1900,235}};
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
		if (!Mesh) {Missing++;return (AStaticMeshActor*)nullptr;}
		auto* A=Spawn("Cube",MineFoot.TransformPosition(At),40+Yaw1,Solid);
		A->GetStaticMeshComponent()->SetStaticMesh(Mesh);
		A->SetActorScale3D(FVector(Size));
		A->Tags.Add("GenesisMine");
		return A;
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
	for (const auto& T:Things)
	{
		auto* A=Put(T.Model,T.At,T.Yaw,T.Size,T.Solid);
		if (T.At.IsZero()) MineCage=A;
	}
	Put(TEXT("MineGate"),Dam,-90,1,true); // its struts on the dry side
	MineDoor=Put(TEXT("MineGateDoor"),Dam+FRotator(0,-90,0).RotateVector(Hinge),-90,1,true);
	// Dark until there is power (MineTick). The one in the lift rides with it.
	MineLamps.Reset();
	auto Hang=[&](AActor* On,FVector At,float Candela,float Reach)
	{
		auto* L=NewObject<UPointLightComponent>(On);
		L->SetMobility(EComponentMobility::Movable);
		L->SetupAttachment(On->GetRootComponent());
		L->SetRelativeLocation(At);
		L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(Candela);L->SetAttenuationRadius(Reach);
		L->SetLightColor(FLinearColor(1,.72f,.42f));L->SetCastShadows(false);L->SetVisibility(false);
		L->RegisterComponent();
		MineLamps.Add(L);
	};
	if (MineCage.IsValid()) Hang(MineCage.Get(),FVector(0,0,250),9,900);
	for (const FVector& P:Lamps)
	{
		auto* Bulb=Spawn("Sphere",MineFoot.TransformPosition(P),0,false);
		Bulb->SetActorScale3D(FVector(.07f));
		if (auto* Glow=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Signal.M_Signal"))) if (auto* Skin=Bulb->GetStaticMeshComponent()->CreateDynamicMaterialInstance(0,Glow)) Skin->SetVectorParameterValue("Color",FLinearColor(1,.72f,.42f));
		Bulb->SetActorHiddenInGame(true);
		Hang(Bulb,FVector::ZeroVector,16,1300);
	}
	FHitResult Lid1;
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
	const FVector Over=MineFoot.TransformPosition(Crate);
	const FVector On1=C->GetWorld()->LineTraceSingleByChannel(Lid1,Over+FVector(0,0,130),Over-FVector(0,0,20),ECC_Visibility,Q)?Lid1.ImpactPoint:Over;
	LayNote("filter_key",On1+FVector(0,0,.5),75);
	if (auto* Key1=Put(TEXT("FilterKey"),FVector::ZeroVector,0,1,false)) {Key1->SetActorLocationAndRotation(On1+FRotator(0,75,0).RotateVector(FVector(0,24,0)),FRotator(0,20,0));MineRelic=Key1;Key1->SetActorHiddenInGame(S->Milestones.Contains("FilterKey")||S->Milestones.Contains("YellowKey"));}
	MineDoorAt=S->Milestones.Contains("MineDry")?1:0;
	MineBed();MineDoorTo(MineDoorAt);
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
	return In.X>-1000&&In.X<3400&&In.Y>-3000&&In.Y<3400&&In.Z>-6000&&In.Z<WWMine::Deep-120;
}
FVector UGenesisSession::Above(FVector P) const
{
	return InMine(P)?Land(MineMouth+FRotator(0,40,0).Vector()*330)+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+6):P;
}
// With the water gone the lift reaches the good ore: a miner by the entrance draws titanium up through it.
void UGenesisSession::MineBed()
{
	if (!S->Milestones.Contains("MineDry")||Deposits.ContainsByPredicate([](const FGXDeposit& D){return D.Key=="ShaftBed";})) return;
	Deposits.Add({"Titanium",MineMouth,1500,2,"ShaftBed"});
	S->Seen.AddUnique("ShaftBed");
}
void UGenesisSession::MineDoorTo(float Open)
{
	if (MineDoor.IsValid()) MineDoor->SetActorRotation(FRotator(0,40-90+WWMine::Swing*FMath::SmoothStep(0.f,1.f,Open),0));
}
// What E means at the shaft: 6 the way in, 7 the way out, 11 the pump.
int32 UGenesisSession::MineKey() const
{
	if (!bMine||MineGo!=0) return 0;
	const FVector Me=C->GetActorLocation();
	if (InMine(Me))
	{
		const FVector In=MineFoot.InverseTransformPosition(Me);
		if (!S->Milestones.Contains("MineDry")&&MineDrain<=0&&FVector::DistSquared2D(In,WWMine::Pump)<260.*260) return 11;
		return In.Size2D()<(bMineLit?120:560)?7:0;
	}
	return FVector::DistSquared2D(Me,MineMouth)<420.*420&&FMath::Abs(Me.Z-MineMouth.Z)<320?6:0;
}
FString UGenesisSession::MineSays(int32 What) const
{
	if (What==11)
	{
		if (S->Milestones.Contains("PumpMended")) return GX("    /    Nasosu işə sal","    /    Start the pump","    /    Pompayı çalıştır");
		FString Lack;
		for (const auto& N:WWMine::Mend) Lack+=FString::Printf(TEXT("    %s %d/%d"),*Name(N.Key),FMath::Min(C->Inventory->CountOf(N.Key),N.Value),N.Value);
		return GX("    /    Nasosu təmir et","    /    Mend the pump","    /    Pompayı onar")+Lack;
	}
	if (bMineLit) return What==7?GX("    /    Liftlə qalx","    /    Take the lift up","    /    Asansörle çık"):GX("    /    Liftlə en","    /    Take the lift down","    /    Asansörle in");
	if (What==7) return GX("    /    Yuxarı qalx","    /    Climb up","    /    Yukarı çık");
	if (S->Milestones.Contains("MineOpen")) return GX("    /    Şaxtaya en","    /    Go down the shaft","    /    Madene in");
	FString Need=FString::Printf(TEXT("    %s %d/1"),*Name("Pick"),FMath::Min(1,C->Inventory->CountOf("Pick")));
	for (const auto& N:WWMine::Way) Need+=FString::Printf(TEXT("    %s %d/%d"),*Name(N.Key),FMath::Min(C->Inventory->CountOf(N.Key),N.Value),N.Value);
	return GX("    /    Şaxtanı aç","    /    Open the shaft","    /    Madeni aç")+Need;
}
void UGenesisSession::MineUse(int32 What)
{
	if (What==11)
	{
		if (!S->Milestones.Contains("PumpMended"))
		{
			for (const auto& N:WWMine::Mend) if (C->Inventory->CountOf(N.Key)<N.Value) {SelfLacks(N.Key);Feedback(GX("Nasos paslanıb. Dişli, kabel və beton lazımdır","The pump has rusted fast. It needs gears, cable and concrete","Pompa paslanmış. Dişli, kablo ve beton gerek"));return;}
			for (const auto& N:WWMine::Mend) C->Inventory->Add(N.Key,-N.Value);
			S->Milestones.Add("PumpMended");
			C->Sound(C->ForgeSounds,.9f);Save();
		}
		const float Spare=SpareAt(MineMouth,false);
		if (Spare<WWMine::Needs)
		{
			SelfLacks("Power");
			Feedback(Spare<0?GX("Nasos hazırdır, güc yoxdur. Yuxarıda, şaxtanın girişinə 20 m-dən yaxın elektrik dirəyi qoy və şəbəkəyə bağla","The pump is ready but has no power. Up at the entrance, put a power pole within 20 m and wire it","Pompa hazır ama güç yok. Yukarıda, girişe 20 m içinde bir elektrik direği koy ve bağla")
				:FString::Printf(TEXT("%s   %.0f / %.0f kW"),*GX("Boş güc çatmır","Not enough spare power","Boş güç yetersiz"),Spare,WWMine::Needs));
			ToastTime=8;return;
		}
		MineDrain=9;C->Sound(C->ForgeSounds,.6f);
		Feedback(GX("Nasos işləyir. Bəndin arxasında su enir","The pump runs. Behind the dam the water goes down","Pompa çalışıyor. Bendin arkasında su iniyor"));ToastTime=6;
		return;
	}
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
	if (What==6&&!bMineLit&&C->Inventory->CountOf("Lantern")<=0) {Self("dark.mine");Feedback(GX("Aşağı zülmətdir. Fənər lazımdır","It is pitch dark down there. A lantern is needed","Aşağısı zifiri karanlık. Fener gerek"));return;}
	C->GetCharacterMovement()->StopMovementImmediately();
	if (What==7&&bMineLit&&MineCage.IsValid()) {MineRide(-2);return;}
	MineGo=What==6?1:-1;MineFade=0;
	if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(0,1,.55f,FLinearColor::Black,false,true);
	if (const auto* Steps1=C->Steps.Find("wood_walk")) C->Foot(Steps1->List,C->GetActorLocation()-FVector(0,0,80),.8f,.9f);
}
// In the cage: 2 down from the dark at the top, -2 up into it. The player rides along with both feet on its floor.
void UGenesisSession::MineRide(int32 Way)
{
	MineGo=Way;MineFade=0;MineLift=Way>0?WWMine::Top:0;
	C->GetCharacterMovement()->SetMovementMode(MOVE_None);
	C->Sound(C->ForgeSounds,.5f);
	if (auto* Hum=Sounds.FindRef("LoopAssembler").Get()) WWLoop(MineHum=UGameplayStatics::SpawnSound2D(C,Hum,.22f,.8f));
}
void UGenesisSession::MineTick(float Dt)
{
	if (!bMine||!Alive())
	{
		if (FMath::Abs(MineGo)==2) {if (MineHum) MineHum->Stop();MineHum=nullptr;if (MineCage.IsValid()) MineCage->SetActorLocation(MineFoot.GetLocation());
			if (bMine&&Faint>0) C->SetActorLocation(MineFoot.TransformPosition(FVector(0,0,10))+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2),false,nullptr,ETeleportType::TeleportPhysics);} // the cage takes him along, he does not fall down the shaft
		MineGo=0;return;
	}
	HangBadge();
	using namespace WWMine;
	const float Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	auto Stand1=[&](FVector P,float Yaw1)
	{
		C->GetCharacterMovement()->StopMovementImmediately();
		C->SetActorLocation(P+FVector(0,0,Half+6),false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=Cast<APlayerController>(C->GetController())) PC->SetControlRotation(FRotator(0,Yaw1,0));
	};
	// Power at the entrance lights the lamps and drives the lift and the pump.
	if ((MineLook-=Dt)<=0)
	{
		MineLook=.5f;
		const bool Lit=S->Milestones.Contains("MineDry")&&SpareAt(MineMouth,false)>0;
		if (Lit!=bMineLit) for (const auto& L:MineLamps) if (L.IsValid()) {L->SetVisibility(Lit);if (L->GetOwner()!=MineCage.Get()) L->GetOwner()->SetActorHiddenInGame(!Lit);}
		bMineLit=Lit;
		const bool Runs=(Lit||MineDrain>0)&&InMine(C->GetActorLocation());
		if (Runs&&!MinePumps) {if (auto* Hum=Sounds.FindRef("LoopPump").Get()) WWLoop(MinePumps=UGameplayStatics::SpawnSoundAtLocation(C,Hum,MineFoot.TransformPosition(Pump+FVector(0,0,60)),FRotator::ZeroRotator,.6f,1,0,Earshot,nullptr,false));}
		if (!Runs&&MinePumps) {MinePumps->FadeOut(1.2f,0);MinePumps=nullptr;}
	}
	if (MineDrain>0&&(MineDrain-=Dt)<=0)
	{
		S->Milestones.AddUnique("MineDry");
		MineBed();MineLook=0;
		C->Jolt(1.5f);C->Sound(C->ForgeSounds,1.f);
		Feedback(GX("Su çəkildi. Bəndin qapısı açıldı, lift işləyir. Girişin yanında mədən titan çıxara bilər","The water is gone. The door in the dam is open and the lift runs. A miner by the entrance can draw titanium","Su çekildi. Bendin kapısı açıldı, asansör çalışıyor. Girişin yanındaki maden titanyum çıkarabilir"));ToastTime=10;
		Save();
	}
	if (MineDoorAt<1&&S->Milestones.Contains("MineDry")) MineDoorTo(MineDoorAt=FMath::Min(1.f,MineDoorAt+Dt/2.6f));
	auto Dark=[&](float From,float To,float Time,bool Hold){if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(From,To,Time,FLinearColor::Black,false,Hold);};
	if (FMath::Abs(MineGo)==2)
	{
		if (!MineCage.IsValid()) {MineGo=0;return;}
		const double Was=MineLift,Far=FMath::Min(MineLift,Top-MineLift);
		MineLift=FMath::Clamp(MineLift-FMath::Sign(MineGo)*Dt*FMath::Min(300.,60+Far*1.6),0.,Top); // slow at both ends
		MineCage->SetActorLocation(MineFoot.TransformPosition(FVector(0,0,MineLift)));
		C->SetActorLocation(MineFoot.TransformPosition(FVector(0,0,MineLift+10))+FVector(0,0,Half+2),false,nullptr,ETeleportType::TeleportPhysics);
		if (MineGo<0&&Was<Top-190&&MineLift>=Top-190) Dark(0,1,.55f,true);
		if (MineGo>0?MineLift>0:MineLift<Top) return;
		if (MineHum) {MineHum->FadeOut(.7f,0);MineHum=nullptr;}
		C->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		C->Sound(C->ForgeSounds,.4f);
		if (MineGo<0)
		{
			Stand1(Land(MineMouth+FRotator(0,40,0).Vector()*330),40);
			MineCage->SetActorLocation(MineFoot.GetLocation());
			Dark(1,0,.9f,false);
		}
		MineGo=0;
		Save();
		return;
	}
	if (MineGo!=0&&(MineFade+=Dt)>.7f)
	{
		if (MineGo>0&&bMineLit&&MineCage.IsValid())
		{
			MineRide(2);
			C->SetActorLocation(MineFoot.TransformPosition(FVector(0,0,Top+10))+FVector(0,0,Half+2),false,nullptr,ETeleportType::TeleportPhysics);
			if (auto* PC=C->GetController()) PC->SetControlRotation(FRotator(0,40,0));
			Dark(1,0,.9f,false);
			return;
		}
		if (MineGo>0) {Stand1(MineFoot.TransformPosition(Foot),40);if (!bLantern) Lantern();}
		else Stand1(Land(MineMouth+FRotator(0,40,0).Vector()*330),40);
		Dark(1,0,.9f,false);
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
		Feedback(GX("Son yük. Onu bura kimin gətirdiyi yazılmayıb","The last load. Nobody wrote down who brought it here","Son yük. Onu buraya kimin getirdiği yazmıyor"));ToastTime=8;
		C->Sound(C->UiSelect,.35f);
	}
}
// -gxeratest: the way through it is free, from piece to piece, for someone of the player's size.
void GXSettle(UWorld* World); // GenesisBody.cpp
void UGenesisSession::MineTest()
{
#if !UE_BUILD_SHIPPING
	using namespace WWMine;
	auto Expect=[&](bool Good,const FString& What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS MINE ok: %s"),*What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS MINE FAIL: %s"),*What);}};
	if (!AWWIsland::Of(C)) return;
	GXSettle(C->GetWorld());
	Expect(bMine,TEXT("the tunnels stand"));
	if (!bMine) return;
	const float Wide=C->GetCapsuleComponent()->GetScaledCapsuleRadius(),Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector2D Path[]={{1,0},{2,0},{3,0},{4,0},{5,0},{5,2},{5,3},{5,5},{4,5},{3,5},{2.5,5},{2.15,4.85},{2,4.5},{2,4},{2,3},{2,2},{2,1},{2,0}};
	FCollisionQueryParams Q(NAME_None,false,C);
	int32 Shut=0,Bare=0;
	for (int32 I=0;I<UE_ARRAY_COUNT(Path);I++)
	{
		const FVector A=MineFoot.TransformPosition(FVector(Path[I]*Cell,Half+32)),B=MineFoot.TransformPosition(FVector(Path[(I+1)%UE_ARRAY_COUNT(Path)]*Cell,Half+32)); // 32: loose stones and rails are stepped over
		FHitResult H;
		if (I+1<UE_ARRAY_COUNT(Path)&&C->GetWorld()->SweepSingleByChannel(H,A,B,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Wide,Half),Q))
		{Shut++;UE_LOG(LogTemp,Display,TEXT("GENESIS MINE from %d to %d: %s in the way at %s"),I,I+1,H.GetComponent()&&Cast<UStaticMeshComponent>(H.GetComponent())?*GetNameSafe(Cast<UStaticMeshComponent>(H.GetComponent())->GetStaticMesh()):TEXT("something"),*MineFoot.InverseTransformPosition(H.ImpactPoint).ToCompactString());}
		// A body, not a thread: a thread falls between two pieces where they meet.
		FHitResult F;
		if (!C->GetWorld()->SweepSingleByChannel(F,A,A-FVector(0,0,400),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(Wide),Q)||FMath::Abs(MineFoot.InverseTransformPosition(F.ImpactPoint).Z)>45)
		{Bare++;UE_LOG(LogTemp,Display,TEXT("GENESIS MINE no floor under point %d (%.2f, %.2f)"),I,Path[I].X,Path[I].Y);}
	}
	Expect(!Shut,FString::Printf(TEXT("the way round is free: %d of %d stretches shut"),Shut,int32(UE_ARRAY_COUNT(Path))-1));
	Expect(!Bare,FString::Printf(TEXT("there is a floor everywhere: %d places without"),Bare));
	double Least=1e9;
	for (double X=-1000;X<=3400;X+=200) for (double Y=-2800;Y<=3400;Y+=200) {const FVector P=MineFoot.TransformPosition(FVector(X,Y,0));Least=FMath::Min(Least,Land(P).Z-P.Z);}
	Expect(Least>700,FString::Printf(TEXT("the mountain covers it by %.0f m at the least"),Least/100));
	Expect(InMine(MineFoot.TransformPosition(Foot))&&!InMine(MineMouth)&&!InMine(MineMouth-FVector(0,0,50)),TEXT("below is below, and the entrance is not"));
	// The dam: shut, the pump asks for its parts and for power, and then the way is open and the lift runs.
	{
		const auto Miles=S->Milestones;const auto Beds=Deposits;const auto Saw=S->Seen;const auto Bag=C->Inventory->GetStacks();
		const float Door=MineDoorAt;const int32 First=S->Units.Num(),Aimed=Unit;const FVector Here=C->GetActorLocation();
		auto Passes=[&]{
			for (double Y=0;Y>-1200;Y-=400) // 8: the open leaf hangs at 203
				if (FHitResult H;C->GetWorld()->SweepSingleByChannel(H,MineFoot.TransformPosition(FVector(2000,Y,Half+8)),MineFoot.TransformPosition(FVector(2000,Y-400,Half+8)),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Wide,Half),Q))
				{UE_LOG(LogTemp,Display,TEXT("GENESIS MINE dam: %s at %s"),*GetNameSafe(H.GetActor()),*MineFoot.InverseTransformPosition(H.ImpactPoint).ToCompactString());return false;}
			return true;};
		for (FName K:{FName("MineDry"),FName("PumpMended")}) S->Milestones.Remove(K);
		MineDoorTo(MineDoorAt=0);MineDrain=0;MineLook=0;
		Expect(MineDoor.IsValid()&&!Passes(),TEXT("the dam is shut"));
		C->Inventory->SetStacks({});MineUse(11);
		Expect(!S->Milestones.Contains("PumpMended"),TEXT("the pump asks for its parts"));
		for (const auto& N:Mend) C->Inventory->Add(N.Key,N.Value);
		MineUse(11);
		Expect(S->Milestones.Contains("PumpMended")&&C->Inventory->CountOf("Gear")==0&&MineDrain<=0,TEXT("mended, it waits for power"));
		AddUnit("FuelGen",Land(MineMouth+FVector(-900,900,0)),0);S->Units.Last().Input.Add({"Fuel",20});
		AddUnit("Pole",Land(MineMouth+FVector(-300,900,0)),0);
		AddLink(S->Units[First].Id,S->Units[First+1].Id,"Wire");
		for (int32 I=0;I<30;I++) S->Simulate(.1f);
		MineUse(11);
		Expect(MineDrain>0,FString::Printf(TEXT("with %.0f kW to spare it runs"),SpareAt(MineMouth,false)));
		for (int32 I=0;I<140;I++) MineTick(.1f);
		Expect(S->Milestones.Contains("MineDry")&&bMineLit&&Passes(),TEXT("the water goes, the lamps burn, the door is open"));
		Expect(DepositAt(MineMouth)&&DepositAt(MineMouth)->Item=="Titanium",TEXT("a miner by the entrance finds titanium"));
		// Down and up again in the lift.
		S->Milestones.AddUnique("MineOpen");
		MineUse(6);for (int32 I=0;I<120&&MineGo!=0;I++) MineTick(.1f);
		const double Down=MineFoot.InverseTransformPosition(C->GetActorLocation()).Size();
		MineUse(7);for (int32 I=0;I<120&&MineGo!=0;I++) MineTick(.1f);
		Expect(MineGo==0&&Down<260&&!InMine(C->GetActorLocation())&&FVector::Dist2D(C->GetActorLocation(),MineMouth)<600,FString::Printf(TEXT("the lift goes down and up (%.0f cm from its floor)"),Down));
		while (S->Units.Num()>First) {Unit=S->Units.Num()-1;Remove();}
		Unit=Aimed;C->Inventory->SetStacks(Bag);S->Milestones=Miles;Deposits=Beds;S->Seen=Saw;
		MineDoorTo(MineDoorAt=Door);MineDrain=0;MineLook=0;
		C->SetActorLocation(Here,false,nullptr,ETeleportType::TeleportPhysics);
	}
#endif
}
#undef GX
