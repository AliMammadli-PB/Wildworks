// On the water: a raft of logs, later a boat with a motor; and the lamp on the rock. Whoever lights it is seen from the sea, and Nigar and Rauf
// come in: the end of the trail that GenesisNotes.cpp lays. Going with them is an ending; the island is there again after it.
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSound.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundWave.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

struct FGXCraft
{
	FName Kind;
	double Deck;          // how high over the waterline one stands
	double Bow,Beam;      // from the middle to the front and to the side
	float Go,Fast,Turn;   // cm a second, in a hurry, degrees a second
};
static const FGXCraft* GXCraftOf(FName Kind)
{
	static const FGXCraft All[]={{"Raft",15,175,110,215,290,34},{"Rowboat",7,225,80,640,880,50}};
	for (const auto& X:All) if (X.Kind==Kind) return &X;
	return nullptr;
}
// Where the friends come in, from the lamp's place: the south side of the rock, the only one with a gentle way up (measured on Art/island/out/height.r16), and the shore beside it.
static const FVector GXBerth(2000,12800,0),GXLanding(1800,12200,0);
static const TArray<TPair<FName,int32>>& GXMend() {static const TArray<TPair<FName,int32>> Of={{"Motor",1},{"Cable",10},{"Fuel",10}};return Of;} // what the lamp needs to turn and burn again

// How high the water stands at a place, and how deep it is there; false on land.
bool UGenesisSession::Afloat(FVector P,double& Level,double& Deep) const
{
	const auto* Isle=AWWIsland::Of(C);
	double Floor=0;
	if (!Isle||!Isle->Ground(P.X,P.Y,Floor)) return false;
	Level=Isle->Surface(FVector(P.X,P.Y,Floor));Deep=Level-Floor;
	return Level>AWWIsland::Nowhere&&Deep>0;
}
void UGenesisSession::Moor() // the one the save knows, where it was left
{
	const auto* X=S->Boat.IsNone()?nullptr:GXCraftOf(S->Boat);
	if (Vessel.IsValid()) Vessel->Destroy();
	Vessel.Reset();
	if (X) Vessel=Spawn(S->Boat,S->BoatAt,S->BoatYaw);
	if (Vessel.IsValid()) {Vessel->GetStaticMeshComponent()->SetCastShadow(true);Vessel->Tags.Reset();Vessel->Tags.Add("GenesisBoat");}
}
// What E means here, if anything: 1 launch, 2 board, 3 step off, 4 mend the lamp, 5 go with them. The HUD asks the same.
int32 UGenesisSession::SeaKey() const
{
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||Title||bFilm||IsModal()||C->bBuild) return 0;
	const FVector Me=C->GetActorLocation(),Ahead=FRotator(0,C->GetControlRotation().Yaw,0).Vector();
	if (Aboard) return 3;
	if (const int32 Way=RoadKey();Way) return Way;
	if (const int32 Way=MineKey();Way||InMine(Me)) return Way;
	if (Friends.IsValid()&&Coming>=1&&FVector::DistSquared2D(Friends->GetActorLocation(),Me)<700.*700) return 5;
	if (Vessel.IsValid()&&FVector::DistSquared2D(Vessel->GetActorLocation(),Me)<340.*340&&FMath::Abs(Vessel->GetActorLocation().Z-Me.Z)<260) return 2;
	const int32 Rock=Isle->PlaceKind.IndexOfByKey(FName("LampRock"));
	if (Rock>=0&&!S->Milestones.Contains("LampLit")&&FVector::DistSquared2D(Isle->PlaceAt[Rock],Me)<800.*800) return 4;
	double Level=0,Deep=0;
	if (!Pocket().IsNone()&&Afloat(Me+Ahead*330,Level,Deep)&&Deep>55&&Me.Z-Level<420) return 1;
	return 0;
}
FName UGenesisSession::Pocket() const {for (FName K:{FName("Rowboat"),FName("Raft")}) if (C->Inventory->CountOf(K)>0) return K;return NAME_None;}
FString UGenesisSession::SeaSays() const
{
	switch (SeaKey())
	{
		case 1: return GX("    /    Suya at:   ","    /    Put on the water:   ","    /    Suya indir:   ")+Name(Pocket());
		case 2: return GX("    /    Min:   ","    /    Get on:   ","    /    Bin:   ")+Name(S->Boat);
		case 4:
		{
			FString Need;
			for (const auto& N:GXMend()) Need+=FString::Printf(TEXT("    %s %d/%d"),*Name(N.Key),FMath::Min(C->Inventory->CountOf(N.Key),N.Value),N.Value);
			return GX("    /    Mayakı işə sal","    /    Mend the lighthouse","    /    Feneri çalıştır")+Need;
		}
		case 6: case 7: case 11: return MineSays(SeaKey());
		case 8: case 9: case 10: return RoadSays(SeaKey());
		case 5: return GX("    /    Onlarla get","    /    Leave with them","    /    Onlarla git");
		default: return FString();
	}
}
bool UGenesisSession::SeaUse()
{
	const int32 What=SeaKey();
	const FVector Me=C->GetActorLocation(),Ahead=FRotator(0,C->GetControlRotation().Yaw,0).Vector();
	if (What==1)
	{
		const FName K=Pocket();
		double Level=0,Deep=0;
		if (!Afloat(Me+Ahead*330,Level,Deep)) return true;
		C->Inventory->Add(K,-1);
		if (!S->Boat.IsNone()) C->Inventory->Add(S->Boat,1); // the other one comes back: there is one on the water at a time
		S->Boat=K;S->BoatAt=FVector(Me.X+Ahead.X*360,Me.Y+Ahead.Y*360,Level);S->BoatYaw=C->GetControlRotation().Yaw;
		Moor();
		AWWIsland::Splash(C,S->BoatAt,26,2.6f);
		if (const auto* Plunge=C->Steps.Find("water_jump")) C->Foot(Plunge->List,S->BoatAt,1.2f,.7f);
		Save();
	}
	else if (What==2)
	{
		Aboard=true;BoatGo=0;OarRun=0;bRides=MateDrives(S->BoatAt);
		S->Held=NAME_None;Equip=.32f;
		C->GetCharacterMovement()->StopMovementImmediately();
		C->GetCharacterMovement()->SetMovementMode(MOVE_None);
		C->Sound(C->PickSounds,.4f);
		if (!bRides&&!S->Milestones.Contains("Boat")) {S->Milestones.Add("Boat");Feedback(GX("W baxdığın yerə aparır.   Shift: sürətli.   E: sahilə çıx","W takes you where you look.   Shift: faster.   E: step ashore","W baktığın yere götürür.   Shift: hızlı.   E: kıyıya çık"));ToastTime=8;}
	}
	else if (What==3) Ashore();
	else if (What==4)
	{
		for (const auto& N:GXMend()) if (C->Inventory->CountOf(N.Key)<N.Value) {Feedback(GX("Mayakı işə salmaq üçün:","To mend the lighthouse:","Feneri çalıştırmak için:")+SeaSays().RightChop(GX("    /    Mayakı işə sal","    /    Mend the lighthouse","    /    Feneri çalıştır").Len()));ToastTime=5;return true;}
		for (const auto& N:GXMend()) C->Inventory->Add(N.Key,-N.Value);
		S->Milestones.Add("LampLit");S->Notes.AddUnique("last_call");
		LampFor=0;C->Jolt(2);C->Sound(C->ForgeSounds,1.f);
		Feedback(GX("Mayak işıq saçır","The lamp is lit","Fener yanıyor"));ToastTime=6;
		Checkpoint();Save();
	}
	else if (What==6||What==7||What==11) MineUse(What);
	else if (What>=8) RoadUse(What);
	else if (What==5) {if (FGXCoop::Get().Agree("Boat",0)) GoWithThem();}
	return What>0;
}
// Off the deck and onto the nearest land, first the way the player looks. In the middle of the sea there is nowhere to go.
void UGenesisSession::Ashore()
{
	const float Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),Facing=C->GetControlRotation().Yaw;
	for (double Out=230;Out<620;Out+=70) for (int32 K=0;K<15;K++)
	{
		const float Side=(K%2?1:-1)*((K+1)/2)*24.f;
		const FVector P=Land(Vessel->GetActorLocation()+FRotator(0,Facing+Side,0).Vector()*Out);
		double Level=0,Deep=0;
		if (P.Z<-1000000||P.Z-Vessel->GetActorLocation().Z>190||(Afloat(P,Level,Deep)&&Level-P.Z>95)) continue;
		FCollisionQueryParams Q(NAME_None,false,C);
		if (C->GetWorld()->OverlapBlockingTestByChannel(P+FVector(0,0,Half+12),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(C->GetCapsuleComponent()->GetScaledCapsuleRadius(),Half),Q)) continue;
		Aboard=bRides=false;
		C->SetActorLocation(P+FVector(0,0,Half+6),false,nullptr,ETeleportType::TeleportPhysics);
		C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		C->Sound(C->PickSounds,.3f);
		Save();
		return;
	}
	Feedback(GX("Burada düşmək olmaz, sahilə yaxınlaş","No land here, come closer to the shore","Burada inilmez, kıyıya yaklaş"));
}
void UGenesisSession::SeaTick(float Dt)
{
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||!bPlaced||Title||bFilm) return;
	if (!Vessel.IsValid()&&!S->Boat.IsNone()) Moor();
	const auto* X=GXCraftOf(S->Boat);
	if (Aboard&&(!Vessel.IsValid()||!X||FVector::DistSquared2D(Vessel->GetActorLocation(),C->GetActorLocation())>600.*600)) // carried off some other way: fainted, moved by a test
	{
		Aboard=bRides=false;
		if (C->GetCharacterMovement()->MovementMode==MOVE_None) C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	}
	if (bRides&&Aboard&&!MateDrives(S->BoatAt)) {bRides=false;BoatGo=0;} // they stepped ashore, or are gone: the oar is mine
	if (Vessel.IsValid()&&X&&(Aboard||FVector::DistSquared2D(Vessel->GetActorLocation(),C->GetActorLocation())<15000.*15000))
	{
		FVector At=S->BoatAt;
		float Course=S->BoatYaw;
		const bool bTheirs=FGXCoop::Get().Two()&&!(Aboard&&!bRides);
		if (bTheirs&&FVector::DistSquared2D(Vessel->GetActorLocation(),At)<1200.*1200) // moved by the friend, ten times a second: shown without the steps between
		{
			At=FMath::VInterpTo(Vessel->GetActorLocation(),At,Dt,8.f);
			Course=float(Vessel->GetActorRotation().Yaw)+FMath::FindDeltaAngleDegrees(float(Vessel->GetActorRotation().Yaw),Course)*FMath::Min(1.f,8*Dt);
		}
		if (Aboard&&!bRides)
		{
			const FVector Push=IsModal()||Frozen()?FVector::ZeroVector:C->GetLastMovementInputVector().GetClampedToMaxSize2D(1);
			const FVector Bow=FRotator(0,Course,0).Vector();
			const bool Back=(Push|FRotator(0,C->GetControlRotation().Yaw,0).Vector())<-.5; // S: astern, without turning
			const float Along=float(Push|Bow),Want=Push.IsNearlyZero(.05)?0.f:Back?-.35f*X->Go:(C->bSprint?X->Fast:X->Go)*FMath::Clamp(.35f+Along,.15f,1.f);
			BoatGo=FMath::FInterpConstantTo(BoatGo,Want,Dt,X->Go*(Want>BoatGo?.55f:.4f));
			if (Want>0) Course=FMath::FixedTurn(Course,float(Push.Rotation().Yaw),X->Turn*Dt);
			const FVector Way=FRotator(0,Course,0).Vector()*(BoatGo<0?-1:1),Next=At+Way*FMath::Abs(BoatGo)*Dt;
			double Level=0,Deep=0;
			bool Clear=true;
			for (double Off:{0.,-.8,.8}) Clear&=Afloat(Next+Way*X->Bow+FVector(-Way.Y,Way.X,0)*X->Beam*Off,Level,Deep)&&Deep>38;
			if (Clear) At=Next;
			else {if (FMath::Abs(BoatGo)>150) {C->Jolt(1.5f);C->Sound(C->PickSounds,.5f);if (ToastTime<=0) Feedback(GX("Dayazdır: dərin sudan keç","Too shallow here: keep to the deep water","Burası sığ: derin sudan geç"));}BoatGo=0;}
			// The paddle, or the water at the bow.
			if ((OarRun+=FMath::Abs(BoatGo)*Dt)>(X->Go>400?420.f:250.f))
			{
				OarRun=0;OarSide=-OarSide;
				const FVector Oar=At+Way*(X->Go>400?X->Bow*.8:20)+FVector(-Way.Y,Way.X,0)*(X->Beam+25)*OarSide;
				if (const auto* Wash=C->Steps.Find("water_walk")) C->Foot(Wash->List,FVector(Oar.X,Oar.Y,At.Z),.6f,X->Go>400?1.1f:.75f);
				AWWIsland::Splash(C,FVector(Oar.X,Oar.Y,At.Z+4),X->Go>400?9:4,X->Go>400?1.5f:.9f);
			}
		}
		// It lies on the waves: its height and its tilt from the water under its four sides.
		double L[4]={},Deep=0;
		const FVector F=FRotator(0,Course,0).Vector()*X->Bow*.8,R=FRotator(0,Course+90,0).Vector()*X->Beam*.8;
		bool Wet1=true;
		const FVector Under[4]={At+F,At-F,At+R,At-R};
		for (int32 I=0;I<4;I++) Wet1&=Afloat(Under[I],L[I],Deep);
		if (Wet1)
		{
			At.Z=FMath::FInterpTo(At.Z,(L[0]+L[1]+L[2]+L[3])/4,Dt,5.);
			const FRotator Lie(FMath::RadiansToDegrees(FMath::Atan2(L[0]-L[1],X->Bow*1.6)),Course,FMath::RadiansToDegrees(FMath::Atan2(L[3]-L[2],X->Beam*1.6))*.7);
			Vessel->SetActorLocationAndRotation(At,FMath::RInterpTo(FRotator(Vessel->GetActorRotation().Pitch,Course,Vessel->GetActorRotation().Roll),Lie,Dt,3.f),false,nullptr,ETeleportType::TeleportPhysics);
		}
		if (!bTheirs) {S->BoatAt=At;S->BoatYaw=Course;}
		else if (!Wet1) Vessel->SetActorLocationAndRotation(At,FRotator(0,Course,0),false,nullptr,ETeleportType::TeleportPhysics);
		if (Aboard)
		{
			C->SetActorLocation(Vessel->GetActorTransform().TransformPosition(FVector(X->Go>400?(bRides?70:-60):bRides?75:0,0,X->Deck))+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()),false,nullptr,ETeleportType::TeleportPhysics);
			if (C->GetCharacterMovement()->MovementMode!=MOVE_None) C->GetCharacterMovement()->SetMovementMode(MOVE_None);
		}
		if (X->Go>400&&Aboard&&!BoatHum) if (auto* Hum=Sounds.FindRef("LoopFuelGen").Get()) BoatHum=UGameplayStatics::SpawnSound2D(C,Hum,.001f,1.5f,0,nullptr,false,false);
		if (BoatHum) {const float Pace=X->Fast>0?FMath::Abs(BoatGo)/X->Fast:0;if (Aboard) BoatHum->SetVolumeMultiplier(.16f+.3f*Pace);else {BoatHum->FadeOut(.5f,0);BoatHum=nullptr;}if (BoatHum) BoatHum->SetPitchMultiplier(1.15f+.9f*Pace);}
	}
	LampTick(Dt);
}
void UGenesisSession::GoWithThem()
{
	if (Leaving>0||S->Milestones.Contains("Left")) return;
	Leaving=11;bBothLeave=FGXCoop::Get().Two();C->Sound(C->PickSounds,.4f);
}
void UGenesisSession::StayHere()
{
	if (S->Milestones.Contains("Stayed")) return;
	S->Milestones.Add("Stayed");
	Feedback(FGXCoop::Get().Two()?GX("Onda işığı söndürməyin. Yenə gələcəyik.","Then keep the light on. We will come again.","O zaman ışığı söndürmeyin. Yine geleceğiz.")
		:GX("Onda işığı söndürmə. Yenə gələcəyik.","Then keep the light on. We will come again.","O zaman ışığı söndürme. Yine geleceğiz."));
	ToastTime=8;
}
// The lens turns and throws its two beams while the lamp burns; twelve seconds after it was lit somebody answers, and then a boat comes in.
void UGenesisSession::LampTick(float Dt)
{
	const auto* Isle=AWWIsland::Of(C);
	if (Leaving>0)
	{
		const float Was=Leaving;
		Leaving=FMath::Max(0.f,Leaving-Dt);
		if (Was>5&&Leaving<=5) // behind the dark: they have gone, and the island has the player again, by the bed or at the camp
		{
			S->Milestones.AddUnique("Left");
			if (Friends.IsValid()) Friends->Destroy();
			Friends.Reset();Coming=0;Aboard=false;
			if (C->GetCharacterMovement()->MovementMode==MOVE_None) C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
			C->SetActorLocation(WakeAt(Land(Origin)+FVector(0,0,120)),false,nullptr,ETeleportType::TeleportPhysics);
			S->Time+=FMath::Fmod(8.f-Hour()+24.f,24.f)*180.f;
			Save();
		}
	}
	if (!S->Milestones.Contains("LampLit")) return;
	const int32 Rock=Isle->PlaceKind.IndexOfByKey(FName("LampRock"));
	if (Rock<0) return;
	const FVector Foot=Isle->PlaceAt[Rock];
	if (!LampLens.IsValid())
	{
		if (LensLook<0) return;
		for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A) if (const UStaticMesh* M=A->GetStaticMeshComponent()->GetStaticMesh();M&&M->GetName()=="GX_LighthouseLens") {LampLens=*A;break;}
		if (!LampLens.IsValid()) {LensLook=-1;return;} // this map has none
		auto* Root=LampLens->GetStaticMeshComponent();
		auto* Shine=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Beam.M_Beam"),nullptr,LOAD_NoWarn|LOAD_Quiet);
		for (int32 K=0;K<2;K++)
		{
			auto* L=NewObject<USpotLightComponent>(LampLens.Get());
			L->SetMobility(EComponentMobility::Movable);L->SetupAttachment(Root);
			L->SetRelativeLocationAndRotation(FVector(K?-60:60,0,1682),FRotator(-2.2f,K?180:0,0));
			L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(90000);L->SetAttenuationRadius(26000);
			L->SetInnerConeAngle(1.5f);L->SetOuterConeAngle(4.f);L->SetLightColor(FLinearColor(1,.9f,.7f));L->SetCastShadows(false);
			L->RegisterComponent();
			auto* Ray=NewObject<UStaticMeshComponent>(LampLens.Get());
			Ray->SetMobility(EComponentMobility::Movable);Ray->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cone.Cone")));
			Ray->SetCollisionEnabled(ECollisionEnabled::NoCollision);Ray->SetCastShadow(false);Ray->bVisibleInRayTracing=false;Ray->SetupAttachment(Root);
			// The engine's cone stands on its foot, a metre high: its tip in the lens, its foot a hundred and eighty metres out.
			Ray->SetRelativeLocationAndRotation(FVector((K?-1:1)*(60+9000.),0,1682-9000*FMath::Sin(FMath::DegreesToRadians(2.2))),FRotator(K?-90+2.2:90-2.2,0,0));
			Ray->SetRelativeScale3D(FVector(14,14,180));
			if (Shine) Ray->SetMaterial(0,Shine);
			Ray->RegisterComponent();
			Ray->SetVisibility(Shine!=nullptr);
			Ray->ComponentTags.Add("Ray");
		}
		auto* Bulb=NewObject<UPointLightComponent>(LampLens.Get());
		Bulb->SetMobility(EComponentMobility::Movable);Bulb->SetupAttachment(Root);Bulb->SetRelativeLocation(FVector(0,0,1682));
		Bulb->SetIntensityUnits(ELightUnits::Candelas);Bulb->SetIntensity(120);Bulb->SetAttenuationRadius(2600);Bulb->SetLightColor(FLinearColor(1,.85f,.6f));Bulb->SetCastShadows(false);
		Bulb->RegisterComponent();
	}
	LampLens->AddActorWorldRotation(FRotator(0,24*Dt,0));
	const float H=Hour(),Dark=FMath::Clamp(FMath::Max(H-17.5f,6.5f-H),0.f,1.f);
	if (FMath::Abs(Dark-RayDark)>.02f)
	{
		RayDark=Dark;
		for (auto* Part:LampLens->GetComponentsByTag(UStaticMeshComponent::StaticClass(),"Ray")) if (auto* Skin=Cast<UStaticMeshComponent>(Part)->CreateDynamicMaterialInstance(0)) {Skin->SetScalarParameterValue("Glow",.02f+.98f*Dark);Skin->SetVectorParameterValue("From",FLinearColor(FVector3f(LampLens->GetActorLocation()+FVector(0,0,1682))));}
	}
	// ---- the answer
	if (!S->Milestones.Contains("Answered"))
	{
		if ((LampFor+=Dt)<12||Voice>0||IsModal()||EraShow>0) return;
		S->Milestones.Add("Answered");
		Call(TEXT("Lighthouse"),"lighthouse",11.5f);
		LampFor=0;Save();
		return;
	}
	if (S->Milestones.Contains("Left")) return;
	// ---- the boat: out of the haze in the west, a minute and a half, to the one gentle shore of the rock. Seen again whenever the player comes back.
	if (FVector::DistSquared2D(C->GetActorLocation(),Foot)>90000.*90000) {if (Friends.IsValid()) {Friends->Destroy();Friends.Reset();}return;}
	if (!Friends.IsValid())
	{
		const FVector Berth=Foot+GXBerth;
		double Level=0,Deep=0;
		if (!Afloat(Berth,Level,Deep)) return;
		BerthAt=FVector(Berth.X,Berth.Y,Level);BerthFrom=FRotator(0,150,0).Vector();
		auto* Shape=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/Found/GX_Friends/StaticMeshes/GX_Friends.GX_Friends"),nullptr,LOAD_NoWarn|LOAD_Quiet);
		Friends=Spawn("Rowboat",BerthAt,0);
		if (!Friends.IsValid()) return;
		if (Shape) Friends->GetStaticMeshComponent()->SetStaticMesh(Shape);
		Friends->GetStaticMeshComponent()->SetCastShadow(true);
		auto* Lamp=NewObject<UPointLightComponent>(Friends.Get()); // a lantern at the bow: that is what is seen first
		Lamp->SetMobility(EComponentMobility::Movable);Lamp->SetupAttachment(Friends->GetRootComponent());Lamp->SetRelativeLocation(FVector(190,0,120));
		Lamp->SetIntensityUnits(ELightUnits::Candelas);Lamp->SetIntensity(14);Lamp->SetAttenuationRadius(1500);Lamp->SetLightColor(FLinearColor(1,.72f,.42f));Lamp->SetCastShadows(false);Lamp->RegisterComponent();
		Coming=S->Milestones.Contains("Friends")?1:0;
	}
	const float Was=Coming;
	Coming=FMath::Min(1.f,Coming+Dt/85);
	const float Ease=1-FMath::Square(1-Coming);
	FVector At=BerthAt+BerthFrom*(52000*(1-Ease));
	double Level=0,Deep=0;
	if (Afloat(At,Level,Deep)) At.Z=Level;
	const double Ahead1=Afloat(At-BerthFrom*180,Level,Deep)?Level:At.Z,Behind=Afloat(At+BerthFrom*180,Level,Deep)?Level:At.Z;
	Friends->SetActorLocationAndRotation(At,FRotator(FMath::RadiansToDegrees(FMath::Atan2(Ahead1-Behind,360.)),(-BerthFrom).Rotation().Yaw-70*FMath::SmoothStep(.8f,1.f,Coming),1.5f*FMath::Sin(S->Time*.9f)),false,nullptr,ETeleportType::TeleportPhysics);
	if (Was<1&&Coming>=1&&!S->Milestones.Contains("Friends"))
	{
		S->Milestones.Add("Friends");
		Feedback(FGXCoop::Get().Two()?GX("Nigar və Rauf gəliblər. Ya birlikdə gedin, ya birlikdə qalın","Nigar and Rauf are here. Leave together, or stay together","Nigar ile Rauf geldi. Ya birlikte gidin ya birlikte kalın"):GX("Nigar və Rauf gəliblər. Onlarla gedə də bilərsən, qala da","Nigar and Rauf are here. Leave with them, or stay","Nigar ile Rauf geldi. Onlarla gidebilirsin ya da kalabilirsin"));ToastTime=10;
		S->Seen.AddUnique("LampRock");Save();
	}
	// Walks away from them: stays.
	const double Off=FVector::DistSquared2D(C->GetActorLocation(),Friends->GetActorLocation());
	if (Coming>=1&&Off<900.*900) ByFriends=true;
	else if (ByFriends&&Off>2500.*2500)
	{
		ByFriends=false;
		if (!S->Milestones.Contains("Stayed")&&FGXCoop::Get().Agree("Boat",1)) StayHere();
	}
	if (const auto& Co=FGXCoop::Get();Coming>=1&&Co.Two()&&Off<900.*900&&ToastTime<=0&&!S->Seen.Contains("RaufTwo")&&FVector::DistSquared2D(Co.They.At,Friends->GetActorLocation())<900.*900)
	{
		S->Seen.Add("RaufTwo");
		Feedback(TEXT("Rauf:   ")+GX("Sənə deməmişdik ki, radionun yanında qal?","Were you not told to stay by the radio?","Sana telsizin başında kal dememiş miydik?"));ToastTime=8;
	}
}
// The ending on the dark screen; the HUD draws it over everything.
bool UGenesisSession::LeaveWords(float& Dark,FString& Line) const
{
	if (Leaving<=0) return false;
	Dark=FMath::Clamp(FMath::Min((11-Leaving)/2.f,Leaving/2.f),0.f,1.f);
	if (bBothLeave) Line=Leaving>5?GX("Üç nəfər uçmuşdu. Dörd nəfər qayıtdı.","Three flew out. Four came home.","Üç kişi havalanmıştı. Dört kişi döndü."):GX("Mayak hələ yanır. Yolu bilirsiniz.","The lamp is still lit. You know the way.","Fener hâlâ yanıyor. Yolu biliyorsunuz.");
	else Line=Leaving>5?GX("Üç nəfər uçmuşdu. Üç nəfər qayıtdı.","Three flew out. Three came home.","Üç kişi havalanmıştı. Üç kişi döndü."):GX("Mayak hələ yanır. Yolu bilirsən.","The lamp is still lit. You know the way.","Fener hâlâ yanıyor. Yolu biliyorsun.");
	return true;
}
// dev: -gxshow=raft|boat puts the player on one, sixty metres off the rock; =lamp on the rock with the lamp lit (with -wwhour=22), =friends at their boat.
void UGenesisSession::SeaShow(const FString& What)
{
#if !UE_BUILD_SHIPPING
	const auto* Isle=AWWIsland::Of(C);
	const int32 Rock=Isle?Isle->PlaceKind.IndexOfByKey(FName("LampRock")):INDEX_NONE;
	if (Rock<0) return;
	const FVector Foot=Isle->PlaceAt[Rock],Home=(-Foot).GetSafeNormal2D();
	const float Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	auto Go=[&](FVector P,FVector Look){C->GetCharacterMovement()->StopMovementImmediately();C->SetActorLocation(P+FVector(0,0,Half+6),false,nullptr,ETeleportType::TeleportPhysics);if (C->Controller) C->Controller->SetControlRotation((Look-P-FVector(0,0,165)).Rotation());};
	if (What==TEXT("raft")||What==TEXT("boat"))
	{
		double Level=0,Deep=0,Out=2000;
		while (Out<30000&&!(Afloat(Foot+Home*Out,Level,Deep)&&Deep>120)) Out+=100;
		const FVector P=Foot+Home*(Out+4500);
		if (!Afloat(P,Level,Deep)) return;
		S->Boat=What==TEXT("raft")?"Raft":"Rowboat";S->BoatAt=FVector(P.X,P.Y,Level);S->BoatYaw=(-Home).Rotation().Yaw;
		Moor();Go(S->BoatAt,Foot+FVector(0,0,900));Aboard=true;C->GetCharacterMovement()->SetMovementMode(MOVE_None);
	}
	else
	{
		for (FName K:{FName("LampLit"),FName("Answered")}) S->Milestones.AddUnique(K);
		if (What==TEXT("friends")) S->Milestones.AddUnique("Friends");
		const FVector P=Land(Foot+Home*2600);
		Go(P,Foot+FVector(0,0,1300));
		LampTick(.1f);
		if (What==TEXT("friends")&&Friends.IsValid()) Go(Land(Foot+GXLanding),BerthAt+FVector(0,0,90));
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS SEA show %s at %s"),*What,*C->GetActorLocation().ToCompactString());
#endif
}
// dev: part of -gxeratest on the island.
void UGenesisSession::SeaTest()
{
#if !UE_BUILD_SHIPPING
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle) return;
	auto Expect=[&](bool Good,const FString& What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS SEA ok: %s"),*What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS SEA FAIL: %s"),*What);}};
	const FVector Here=C->GetActorLocation();
	const auto Bag=C->Inventory->GetStacks();const TArray<FName> Miles=S->Milestones,Read=S->Notes;
	const FName Boat=S->Boat;const FVector Lay=S->BoatAt;const float Course=S->BoatYaw,Clock=S->Time;
	Expect(S->Def("Raft")&&S->Def("Rowboat")&&Model("Raft")&&Model("Rowboat"),TEXT("a raft and a boat can be made"));
	const int32 Rock=Isle->PlaceKind.IndexOfByKey(FName("LampRock"));
	Expect(Rock>=0,TEXT("the rock is there"));
	if (Rock>=0)
	{
		const FVector Foot=Isle->PlaceAt[Rock],Home=(FVector(0,0,0)-Foot).GetSafeNormal2D();
		FVector Shore=Foot;double Level=0,Deep=0;
		// Off the shelf that lies round the rock: a sandbar stands there on the side of the island. Seventy metres of open water ahead.
		for (double Out=1000,Open=0;Out<60000&&Open<7000;Out+=100) if (Afloat(Foot+Home*Out,Level,Deep)&&Deep>90) {if (Open<=0) Shore=Foot+Home*Out;Open+=100;} else Open=0;
		Afloat(Shore,Level,Deep);
		S->Boat="Raft";S->BoatAt=FVector(Shore.X,Shore.Y,Level);S->BoatYaw=Home.Rotation().Yaw;Moor();
		C->SetActorLocation(S->BoatAt+FVector(0,0,120),false,nullptr,ETeleportType::TeleportPhysics);
		Expect(SeaKey()==2,TEXT("E gets on the raft"));SeaUse();
		Expect(Aboard,TEXT("and one is on it"));
		if (C->Controller) C->Controller->SetControlRotation(Home.Rotation());
		const FVector From=S->BoatAt;
		for (int32 I=0;I<600;I++) {C->AddMovementInput(Home,1,true);C->ConsumeMovementInputVector();SeaTick(1/30.f);}
		UE_LOG(LogTemp,Display,TEXT("GENESIS SEA the raft went %.0f m in 20 s, %.0f m still to the island's shore"),FVector::Dist2D(From,S->BoatAt)/100,FVector::Dist2D(S->BoatAt,FVector::ZeroVector)/100);
		Expect(FVector::Dist2D(From,S->BoatAt)>2500,TEXT("it goes where one looks"));
		Aboard=false;C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		C->SetActorLocation(Foot+FVector(0,0,150)-Home*500,false,nullptr,ETeleportType::TeleportPhysics);
		S->Milestones.Remove("LampLit");S->Milestones.Remove("Answered");S->Milestones.Remove("Friends");S->Milestones.Remove("Left");
		C->Inventory->SetStacks({});
		Expect(SeaKey()==4,TEXT("the lamp can be mended"));SeaUse();
		Expect(!S->Milestones.Contains("LampLit"),TEXT("not for nothing"));
		for (const auto& N:GXMend()) C->Inventory->Add(N.Key,N.Value);
		SeaUse();Expect(S->Milestones.Contains("LampLit")&&C->Inventory->CountOf("Motor")==0,TEXT("it burns, and took its parts"));
		Voice=0;EraShow=0;for (int32 I=0;I<200;I++) LampTick(.1f);
		Expect(LampLens.IsValid()&&S->Milestones.Contains("Answered"),TEXT("the lens turns and somebody answers"));
		Voice=0;for (int32 I=0;I<1000;I++) LampTick(.1f);
		Expect(Friends.IsValid()&&Coming>=1&&S->Milestones.Contains("Friends"),TEXT("the boat comes in"));
		if (Friends.IsValid())
		{
			UE_LOG(LogTemp,Display,TEXT("GENESIS SEA the friends lie %.0f m from the lighthouse"),FVector::Dist2D(Friends->GetActorLocation(),Foot)/100);
			C->SetActorLocation(Friends->GetActorLocation()-BerthFrom*300+FVector(0,0,120),false,nullptr,ETeleportType::TeleportPhysics);
			Expect(SeaKey()==5,TEXT("one can go with them"));SeaUse();for (int32 I=0;I<130;I++) LampTick(.1f);
			Expect(S->Milestones.Contains("Left")&&Leaving<=0&&FVector::Dist2D(C->GetActorLocation(),Foot)>10000,TEXT("and the island goes on after it"));
		}
	}
	if (Radio) Radio->Stop();
	Voice=0;Speech=-1;Leaving=0;Coming=0;if (Friends.IsValid()) Friends->Destroy();
	S->Milestones=Miles;S->Notes=Read;S->Boat=Boat;S->BoatAt=Lay;S->BoatYaw=Course;S->Time=Clock;Aboard=false;Moor();
	C->Inventory->SetStacks(Bag);C->SetActorLocation(Here,false,nullptr,ETeleportType::TeleportPhysics);
#endif
}
// dev: -gxswimtest sets the player afloat off every lake's shore and the sea's, on eight sides each, and has them swim straight at it as a player would who
// only holds the forward key: whoever is not on dry ground in fifteen seconds is stuck. Two start ninety metres out.
void UGenesisSession::SwimTest(float Dt)
{
#if !UE_BUILD_SHIPPING
	static const bool bSwimTest=FParse::Param(FCommandLine::Get(),TEXT("gxswimtest"));
	if (!bSwimTest) return;
	if (static float Told=0;(Told+=Dt)>10) {Told=0;UE_LOG(LogTemp,Verbose,TEXT("GENESIS SWIM alive: placed %d, title %d, intro %.1f, menu %d, frozen %d, health %.0f, at %s"),bPlaced,int32(Title),Intro,C->bMenu,Frozen(),C->Health,*C->GetActorLocation().ToCompactString());}
	if (!bPlaced||Title||Intro>0) return;
	struct FTry{FVector From,Way;FString Where;float Long=15;};
	static TArray<FTry> Tries;static int32 Now=-1,Bad=0,Pulled=0;static float Clock=0,Idle=0;static double Got=0;static bool bPulled=false;
	const auto* Isle=AWWIsland::Of(C);if (!Isle||Now>=1000) return;
	const float Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	auto Deep=[&](FVector P){double Level=0,Under=0;return Afloat(P,Level,Under)?Under:0.;};
	if (Now<0)
	{
		if (C->GetWorld()->GetTimeSeconds()<6) return;
		for (int32 L=0;L<Isle->Lakes.Num();L++) for (int32 A=0;A<8;A++)
		{
			const FVector Mid(Isle->Lakes[L].X,Isle->Lakes[L].Y,0),Way=FRotator(0,45.f*A+11,0).Vector();double Last1=-1;
			for (double R=0;R<Isle->Lakes[L].W+4000;R+=50) {if (Deep(Mid+Way*R)>150) Last1=R;else if (Last1>=0) break;}
			if (Last1>=0) Tries.Add({Mid+Way*FMath::Max(0.,Last1-300),Way,FString::Printf(TEXT("lake %d, heading %.0f"),L,Way.Rotation().Yaw)});
		}
		for (int32 A=0;A<16;A++)
		{
			const FVector Way=FRotator(0,22.5f*A+5,0).Vector();double Out=0;
			bool bSea=false;for (double R=195000;R>30000&&Out<=0;R-=100) {if (Deep(Way*R)>=150) bSea=true;else if (bSea) Out=R;} // beyond the map there is no water to start from
			if (Out>0) Tries.Add({Way*(Out+400),-Way,FString::Printf(TEXT("the sea, from %.0f"),Way.Rotation().Yaw)});
			if (Out>0&&A%8==0) Tries.Add({Way*(Out+9000),-Way,FString::Printf(TEXT("far out at sea, from %.0f"),Way.Rotation().Yaw),75}); // the current has to help
		}
		Now=0;FParse::Value(FCommandLine::Get(),TEXT("gxswimfirst="),Now);Clock=0;UGameplayStatics::SetGlobalTimeDilation(C,3); // -gxswimfirst=31: only the last onesUE_LOG(LogTemp,Display,TEXT("GENESIS SWIM %d places to try"),Tries.Num());
	}
	if (!Tries.IsValidIndex(Now)) {Now=1000;UGameplayStatics::SetGlobalTimeDilation(C,1);UE_LOG(LogTemp,Display,TEXT("GENESIS SWIM TEST %s (%d of %d stuck, %d pulled out by the arms)"),Bad||!Tries.Num()?TEXT("FAIL"):TEXT("PASS"),Bad,Tries.Num(),Pulled);return;}
	const FTry& X=Tries[Now];
	if (Clock<=0)
	{
		double Level=0,Under=0;Afloat(X.From,Level,Under);C->GetCharacterMovement()->StopMovementImmediately();C->bSwim=C->bWorn=false;C->Haul=0;C->Health=100;bPulled=false;C->Stood=X.From+X.Way*(X.Long>15?9000:400);
		C->SetActorLocation(FVector(X.From.X,X.From.Y,Level-150+Half),false,nullptr,ETeleportType::TeleportPhysics);C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		if (auto* PC=C->GetController()) PC->SetControlRotation(X.Way.Rotation());
	}
	if ((Clock+=Dt)<.5f) {Got=Idle=0;return;}
	Idle+=Dt;if (const double On=(C->GetActorLocation()-X.From)|X.Way;On>Got+100) {Got=On;Idle=0;} // a shelf can be thirty metres wide: who still gets on is not stuck
	bPulled|=C->Haul>0;
	C->AddMovementInput(X.Way);
	if (int32(Clock)!=int32(Clock-Dt)) // -LogCmds="LogTemp Verbose": where a stuck one spent the seconds
	{
		double Level=0,Under=0;const FVector At=C->GetActorLocation();Afloat(At,Level,Under);FHitResult Bed;FCollisionQueryParams Ask(NAME_None,false,C);
		const bool bBed=C->GetWorld()->LineTraceSingleByChannel(Bed,At,At-FVector(0,0,Half+300),ECC_Pawn,Ask);
		UE_LOG(LogTemp,Verbose,TEXT("GENESIS SWIM at %.0f s: %.0f cm on, swims %d worn %d mode %d, speed %.0f of %.0f, feet %.0f under, water %.0f deep, bed %.0f under of %s slope %.2f, stuck %.1f"),Clock,(At-X.From)|X.Way,C->bSwim,C->bWorn,
			int32(C->GetCharacterMovement()->MovementMode.GetValue()),C->GetVelocity().Size2D(),C->GetCharacterMovement()->GetMaxSpeed(),Level-(At.Z-Half),Under,bBed?Level-Bed.ImpactPoint.Z:-1.,*GetNameSafe(Bed.GetActor()),Bed.ImpactNormal.Z,C->Stuck);
	}
	const bool Out=!C->bSwim&&C->GetCharacterMovement()->IsMovingOnGround()&&Deep(C->GetActorLocation())<100;
	if (!Out&&(Clock<X.Long||(Idle<3&&Clock<90))) return;
	UE_LOG(LogTemp,Display,TEXT("GENESIS SWIM %s: %s, %.1f s%s, at %s"),Out?TEXT("ok"):TEXT("FAIL"),*X.Where,Clock,bPulled?TEXT(", pulled out"):TEXT(""),*C->GetActorLocation().ToCompactString());
	Bad+=!Out;Pulled+=bPulled;Now++;Clock=0;
#endif
}
#undef GX
