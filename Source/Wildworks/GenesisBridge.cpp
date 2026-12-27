// The bridge of the Sevil (M10). A gangway goes up from the sand, over the bulwark, across the deck and up two stairs to its wing. The door does not give: a chair stands
// under its handle, inside. The side window is broken; an arm goes through it and pulls the chair away, and as she lies on her side the door swings open by itself.
// The captain's log lies open on the chart table. S->Seen: ShipDoor (the chair is gone).
// The hull, the bridge and the gangway are part of the map (Tools/island_build.py) and share one transform: everything here is measured in it (Art/blender/bridge.py).
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWSound.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWShip
{
	const FVector Hinge(-1383.7,-362.1,830.7),Chair(-1331.7,-311.9,830.6),Lying(-1285.4,-295.8,855.6),Log(-1354.3,-173.8,948.4),Window(-1236.8,-383.6,945.7),Stand(-1348.3,-429.3,818.3);
	// The way up, foot by foot, from the sand to the door; for the tests.
	static const FVector Way[]={{-159,-501,-60},{-398,-497,-79},{-612,-530,135},{-827,-560,341},{-890,-530,371},{-884,-281,305},{-902,-52,342},{-933,10,389},{-995,-2,354},{-985,-290,545},{-1066,-459,551},{-1285,-501,779},{-1343,-463,806}};
	const FRotator Floor(-2.86,0,-8.59),Leans(-2.86,0,-25.78); // the house has sunk into its deck a little on one side
}

void UGenesisSession::LayBridge()
{
	bShip=false;ShipDoor.Reset();ShipChair.Reset();ShipLog.Reset();
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
		if (const UStaticMesh* M=A->GetStaticMeshComponent()->GetStaticMesh();M&&M->GetName()==TEXT("GX_ShipBridge")) {ShipAt=A->GetActorTransform();bShip=true;break;}
	if (!bShip) {UE_LOG(LogTemp,Error,TEXT("GENESIS BRIDGE FAIL: the ship on this map has no bridge, run island_build.py"));return;}
	auto Put=[&](const TCHAR* What)->AStaticMeshActor*
	{
		auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),What,What,What),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Mesh) {UE_LOG(LogTemp,Error,TEXT("GENESIS BRIDGE FAIL: no model %s, run Tools/found_import.py"),What);return nullptr;}
		auto* A=Spawn("Cube",ShipAt.GetLocation(),0);
		A->GetStaticMeshComponent()->SetStaticMesh(Mesh);
		A->GetStaticMeshComponent()->SetCastShadow(true);
		A->GetStaticMeshComponent()->SetCullDistance(6000);
		A->Tags.Add("GenesisThing");
		return A;
	};
	ShipDoor=Put(TEXT("BridgeDoor"));ShipChair=Put(TEXT("BridgeChair"));
	ShipSwing=ShipFall=S->Seen.Contains("ShipDoor")||!ShipDoor.IsValid()?1:0;
	LayNote("captain",ShipAt.TransformPosition(WWShip::Log),ShipAt.Rotator().Yaw);
	if (NotesLaid.Num()) ShipLog=NotesLaid.Last();
	if (ShipLog.IsValid()) ShipLog->GetStaticMeshComponent()->SetVisibility(false); // the book itself is part of the table
	BridgePose();
	UE_LOG(LogTemp,Display,TEXT("GENESIS bridge of the ship at %s"),*ShipAt.TransformPosition(WWShip::Stand).ToCompactString());
}
void UGenesisSession::BridgePose()
{
	const FQuat Ship=ShipAt.GetRotation(),Deck=WWShip::Floor.Quaternion();
	if (ShipDoor.IsValid())
	{
		const float T=FMath::SmoothStep(0.f,1.f,ShipSwing);
		ShipDoor->SetActorLocationAndRotation(ShipAt.TransformPosition(WWShip::Hinge),Ship*Deck*FQuat(FVector::UpVector,FMath::DegreesToRadians(86*T)));
		ShipDoor->GetStaticMeshComponent()->SetCollisionResponseToChannel(ECC_Pawn,ShipSwing>0?ECR_Ignore:ECR_Block); // nobody is pushed by it
	}
	if (ShipChair.IsValid())
	{
		const float T=ShipFall*ShipFall; // it falls, on its side, under the window
		const FQuat Turn=FQuat::Slerp(WWShip::Leans.Quaternion(),Deck*FRotator(-88,0,0).Quaternion(),T);
		ShipChair->SetActorLocationAndRotation(ShipAt.TransformPosition(FMath::Lerp(WWShip::Chair,WWShip::Lying,T)),Ship*Turn);
		ShipChair->GetStaticMeshComponent()->SetCollisionResponseToChannel(ECC_Pawn,ShipFall>0?ECR_Ignore:ECR_Block);
	}
	if (ShipLog.IsValid()) ShipLog->SetActorEnableCollision(ShipFall>0); // not to be read from the window
}
void UGenesisSession::BridgeTick(float Dt)
{
	// Between rails and in doorways that lean with the ship there are 30 cm to each side of a body, and the ordinary one is 34 wide. Where it is tight one turns a shoulder.
	{
		const FVector Me=C->GetActorLocation(),In=ShipAt.InverseTransformPosition(Me);
		const auto* Isle=AWWIsland::Of(C);
		auto Within=[&](FName Kind,double Far){const int32 N=Isle?Isle->PlaceKind.IndexOfByKey(Kind):INDEX_NONE;return N!=INDEX_NONE&&FVector::DistSquared2D(Me,Isle->PlaceAt[N])<Far*Far;};
		// Measured on the models: past the lake house's doorpost and into the wagon only a body of 20 gets, on the ship 24 is enough.
		const bool bNarrow=Within("LakeHouse",900)||Within("IceStation",900),bTight=bNarrow||(bShip&&In.X>-1700&&In.X<-250&&In.Y>-800&&In.Y<200)||Within("Rig",1700);
		auto* Bulk1=C->GetCapsuleComponent();
		const auto* Whole=GetDefault<AWWCharacter>(C->GetClass())->GetCapsuleComponent();
		const float Full=Whole->GetUnscaledCapsuleRadius(),Tall=Whole->GetUnscaledCapsuleHalfHeight(),Want=bTight?FMath::Min(bNarrow?20.f:24.f,Full):Full;
		// The ship's lintel hangs 168 over the sill and a body is 176: there one also takes the head in. Feet and eyes stay where they are.
		const float High=bTight?FMath::Min(78.f,Tall):Tall,Now=Bulk1->GetUnscaledCapsuleHalfHeight();
		FCollisionQueryParams Q;Q.AddIgnoredActor(C);
		if ((Bulk1->GetUnscaledCapsuleRadius()!=Want||Now!=High)&&(bTight||!C->GetWorld()->OverlapBlockingTestByChannel(Me+FVector(0,0,High-Now+8),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Full,FMath::Max(Full,High-4)),Q)))
		{
			if (High<Now) {Bulk1->SetCapsuleSize(Want,High);C->SetActorLocation(Me+FVector(0,0,High-Now),false,nullptr,ETeleportType::TeleportPhysics);}
			else {C->SetActorLocation(Me+FVector(0,0,High-Now),false,nullptr,ETeleportType::TeleportPhysics);Bulk1->SetCapsuleSize(Want,High);}
			C->Stoop=Tall-High;
		}
	}
#if !UE_BUILD_SHIPPING
	// -gxclimb: the player's own body walks that way, by the keys' own means, opens the door and goes in; bending down where it has to.
	if (static int32 Climb=FParse::Param(FCommandLine::Get(),TEXT("gxclimb"))?1:0;Climb&&bShip&&bPlaced&&!Title&&Intro<=0)
	{
		constexpr int32 N=UE_ARRAY_COUNT(WWShip::Way);
		static float Clock=0,Low=0;static int32 To=0,Shut=0;static bool bDucked=false;
		const double Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		if (Climb==1) {Climb=2;To=1;C->SetActorLocation(ShipAt.TransformPosition(WWShip::Way[0])+FVector(0,0,Half+30),false,nullptr,ETeleportType::TeleportPhysics);C->GetCharacterMovement()->StopMovementImmediately();return;}
		if (Climb==2&&(Low+=Dt)<2) return;
		Climb=3;Clock+=Dt;
		const FVector Goal=ShipAt.TransformPosition(To<N?WWShip::Way[To]:FVector(-1347,-262,838)),Feet=C->GetActorLocation()-FVector(0,0,Half);
		const FVector Go=(Goal-Feet).GetSafeNormal2D();
		static const float Push=[]{float V=.5f;FParse::Value(FCommandLine::Get(),TEXT("gxpush="),V);return V;}();
		C->AddMovementInput(Go,Push);
		static double Fastest=0;static int32 FastAt=0;
		if (const double V=C->GetVelocity().Size2D();V>Fastest) {Fastest=V;FastAt=To;}
		if (static int32 Told=0;Clock>1.5f&&Told<To) {Told=To;if (auto* Mo=Cast<UWWMovement>(C->GetCharacterMovement())) Mo->Tell=12;}
		const bool bThere=FVector::Dist2D(Goal,Feet)<22&&FMath::Abs(Goal.Z-Feet.Z)<60;
		if (!bThere&&Clock>3&&!bDucked) {bDucked=true;C->ACharacter::Crouch();}
		if (bThere||Clock>7)
		{
			Shut+=!bThere;
			UE_LOG(LogTemp,Display,TEXT("GENESIS CLIMB %d (%.0f FPS): %s in %.1f s%s, feet at %s"),To,1/FMath::Max(Dt,.0001f),bThere?TEXT("reached"):TEXT("NOT REACHED"),Clock,bDucked?TEXT(", bent down"):TEXT(""),*ShipAt.InverseTransformPosition(Feet).ToCompactString());
			if (!bThere)
			{
				const auto* Mo=C->GetCharacterMovement();
				UE_LOG(LogTemp,Display,TEXT("GENESIS CLIMB how it goes: mode %d, step %.0f, speed %.0f of %.0f, frame %.1f ms, heavy %d, ducks %d, runs %d, holds %s, on %s"),int32(Mo->MovementMode),Mo->MaxStepHeight,Mo->Velocity.Size(),Mo->GetMaxSpeed(),Dt*1000,int32(bHeavy),int32(C->bDuck),int32(C->bSprint),*S->Held.ToString(),*GetNameSafe(C->GetMovementBaseObject()));
				TArray<USceneComponent*> Parts;C->GetComponents(Parts);
				for (const auto* X:Parts) if (const auto* B=Cast<UPrimitiveComponent>(X);B&&B->IsCollisionEnabled()) UE_LOG(LogTemp,Display,TEXT("GENESIS CLIMB how: %s collides, to the world %d, to a body %d"),*B->GetName(),int32(B->GetCollisionResponseToChannel(ECC_WorldStatic)),int32(B->GetCollisionResponseToChannel(ECC_Pawn)));
				TArray<FOverlapResult> Round;C->GetWorld()->OverlapMultiByChannel(Round,C->GetActorLocation(),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(60,120),FCollisionQueryParams(NAME_None,false,C));
				for (const auto& X:Round) if (X.bBlockingHit) UE_LOG(LogTemp,Display,TEXT("GENESIS CLIMB how: near is %s of %s"),*GetNameSafe(X.GetComponent()),*GetNameSafe(X.GetActor()));
				// What holds it: the body as it is now, pushed on at four heights.
				auto* Bulk2=C->GetCapsuleComponent();FCollisionQueryParams Q;Q.AddIgnoredActor(C);
				for (float Up:{2.f,20.f,44.f,60.f})
				{
					FHitResult H;const FVector A=C->GetActorLocation()+FVector(0,0,Up);
					const bool bHit=C->GetWorld()->SweepSingleByChannel(H,A,A+Go*60,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Bulk2->GetScaledCapsuleRadius(),Half),Q);
					const auto* M=Cast<UStaticMeshComponent>(H.GetComponent());
					UE_LOG(LogTemp,Display,TEXT("GENESIS CLIMB held, %.0f up (body %.0f x %.0f): %s after %.0f cm at %s, face %s%s"),Up,Bulk2->GetScaledCapsuleRadius(),Half,bHit?(M?*GetNameSafe(M->GetStaticMesh()):*GetNameSafe(H.GetActor())):TEXT("nothing"),H.Distance,*ShipAt.InverseTransformPosition(H.ImpactPoint).ToCompactString(),*H.ImpactNormal.ToCompactString(),H.bStartPenetrating?TEXT(", from inside it"):TEXT(""));
				}
			}
			if (bDucked) {bDucked=false;C->ACharacter::UnCrouch();}
			if (!bThere) {C->SetActorLocation(Goal+FVector(0,0,Half+12),false,nullptr,ETeleportType::TeleportPhysics);C->GetCharacterMovement()->StopMovementImmediately();}
			Clock=0;To++;
			if (To==N) {ShipFall=ShipSwing=1;BridgePose();}
			if (To>N) {Climb=0;Save(true);UE_LOG(LogTemp,Display,TEXT("GENESIS CLIMB saved in the bridge: feet at %s, body %.0f, eyes kept up %.0f, kept as %s"),*(C->GetActorLocation()-FVector(0,0,Half)).ToCompactString(),Half*2,C->Stoop,*S->Location.ToCompactString());UE_LOG(LogTemp,Display,TEXT("GENESIS CLIMB fastest: %.0f cm/s on the way to %d, frame %.1f ms, a walk is %.0f"),Fastest,FastAt,Dt*1000,C->GetCharacterMovement()->MaxWalkSpeed);UE_LOG(LogTemp,Display,TEXT("GENESIS CLIMB done: %d of %d not reached"),Shut,N);}
		}
	}
#endif
	if (!bShip||!S->Seen.Contains("ShipDoor")||(ShipFall>=1&&ShipSwing>=1)) return;
	const float Fell=ShipFall,Swung1=ShipSwing;
	ShipFall=FMath::FInterpConstantTo(ShipFall,1.f,Dt,1.5f);
	if (ShipFall>=1) ShipSwing=FMath::FInterpConstantTo(ShipSwing,1.f,Dt,.42f);
	BridgePose();
	auto Loud=[&](const TArray<TObjectPtr<USoundBase>>& From,FVector At,float Volume,float Pitch){if (!From.IsEmpty()) WWSay(C,From[FMath::RandHelper(From.Num())],ShipAt.TransformPosition(At),EWWReach::Step,Volume,Pitch);};
	if (Fell<1&&ShipFall>=1) Loud(C->LandSounds,WWShip::Lying,1.f,1.25f);
	if (Swung1<=0&&ShipSwing>0) Loud(Trunks,WWShip::Hinge+FVector(0,0,90),.9f,1.5f);
	if (Swung1<1&&ShipSwing>=1) Loud(C->ForgeSounds,WWShip::Hinge+FVector(0,60,90),.3f,.8f);
}
// 34 the window, 35 the door.
int32 UGenesisSession::BridgeKey() const
{
	if (!bShip||S->Seen.Contains("ShipDoor")) return 0;
	const FVector Eye=C->Camera->GetComponentLocation(),Look=C->GetControlRotation().Vector();
	if (ShipAt.InverseTransformPosition(Eye).Y>-375) return 0;
	auto At=[&](FVector P,double Reach,double Near){P=ShipAt.TransformPosition(P);return FVector::DistSquared(P,Eye)<Reach*Reach&&((P-Eye).GetSafeNormal()|Look)>Near;};
	return At(WWShip::Window,190,.8)?34:At(WWShip::Hinge+FVector(35,0,100),200,.75)?35:0;
}
FString UGenesisSession::BridgeSays(int32 What) const
{
	return What==34?GX("    /    Əlini pəncərədən sal, stulu çək","    /    Reach in through the window and pull the chair away","    /    Elini pencereden uzat, sandalyeyi çek")
		:GX("    /    Qapını aç","    /    Open the door","    /    Kapıyı aç");
}
void UGenesisSession::BridgeUse(int32 What)
{
	if (What==35)
	{
		C->Sound(C->ForgeSounds,.35f);C->Jolt(1);
		Feedback(GX("Qapını içəridən nə isə saxlayır. Yan pəncərə sınıqdır","Something holds the door from inside. The side window is broken","Kapıyı içeriden bir şey tutuyor. Yan pencere kırık"));ToastTime=6;
		return;
	}
	S->Seen.AddUnique("ShipDoor");
	C->Sound(C->PickSounds,.7f);C->Jolt(2);
	Save();
}
// dev: part of -gxeratest on the island.
void UGenesisSession::BridgeTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS BRIDGE ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS BRIDGE FAIL: %s"),What);}};
	Expect(bShip&&ShipDoor.IsValid()&&ShipChair.IsValid()&&ShipLog.IsValid(),TEXT("the bridge stands on the ship, with its door, its chair and its log"));
	if (!bShip||!ShipDoor.IsValid()||!ShipChair.IsValid()) return;
	const TArray<FName> Seen1=S->Seen;
	S->Seen.Remove("ShipDoor");ShipFall=ShipSwing=0;BridgePose();
	// The way up as somebody goes it, foot by foot, in the ship's own measure: from the sand to the door.
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);
	FHitResult Hit;
	auto Named=[](const FHitResult& H){const auto* M=Cast<UStaticMeshComponent>(H.GetComponent());return M?GetNameSafe(M->GetStaticMesh()):GetNameSafe(H.GetActor());};
	int32 Bad=0;
	FVector Last=FVector::ZeroVector;
	for (int32 I=0;I<int32(UE_ARRAY_COUNT(WWShip::Way));I++)
	{
		const FVector P=ShipAt.TransformPosition(WWShip::Way[I]);
		const bool bFoot=C->GetWorld()->SweepSingleByChannel(Hit,P+FVector(0,0,70),P-FVector(0,0,70),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(12),Q);
		if (!bFoot) {Bad++;UE_LOG(LogTemp,Display,TEXT("GENESIS BRIDGE nothing to stand on at step %d"),I);}
		const FVector Now=(bFoot?Hit.ImpactPoint:P)+FVector(0,0,114); // clear over a step
		if (I>0&&C->GetWorld()->SweepSingleByChannel(Hit,Last,Now,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(24,62),Q)) {Bad++;UE_LOG(LogTemp,Display,TEXT("GENESIS BRIDGE step %d is barred by %s at %s%s"),I,*Named(Hit),*ShipAt.InverseTransformPosition(Hit.ImpactPoint).ToCompactString(),Hit.bStartPenetrating?TEXT(", from inside it"):TEXT(""));}
		Last=Now;
	}
	Expect(!Bad,TEXT("one can walk up from the sand"));
	const FVector In=ShipAt.TransformPosition(FVector(-1340,-300,829))+FVector(0,0,114);
	Expect(C->GetWorld()->SweepSingleByChannel(Hit,Last,In,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(24,62),Q),TEXT("the door is held"));
	BridgeUse(35);for (int32 I=0;I<60;I++) BridgeTick(.1f);
	Expect(ShipSwing<=0&&ShipFall<=0,TEXT("pushing does not open it"));
	BridgeUse(34);for (int32 I=0;I<60;I++) BridgeTick(.1f);
	Expect(ShipSwing>=1&&ShipFall>=1&&ShipLog.IsValid()&&ShipLog->GetActorEnableCollision(),TEXT("without the chair it opens"));
	const bool bBarred=C->GetWorld()->SweepSingleByChannel(Hit,Last,In,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(24,62),Q);
	if (bBarred&&Hit.GetActor()) UE_LOG(LogTemp,Display,TEXT("GENESIS BRIDGE in the doorway: %s at %s%s"),*Named(Hit),*ShipAt.InverseTransformPosition(Hit.ImpactPoint).ToCompactString(),Hit.bStartPenetrating?TEXT(", from inside it"):TEXT(""));
	Expect(!bBarred,TEXT("one can walk in"));
	if (ShipLog.IsValid())
	{
		FCollisionQueryParams See;See.bTraceComplex=true;See.AddIgnoredActor(C);
		const FVector Eye=ShipAt.TransformPosition(FVector(-1300,-190,845))+FVector(0,0,165);
		Expect(C->GetWorld()->LineTraceSingleByChannel(Hit,Eye,ShipLog->GetActorLocation()+FVector(0,0,3),ECC_Visibility,See)&&Hit.GetActor()==ShipLog.Get(),TEXT("the log can be read"));
	}
	S->Seen=Seen1;ShipFall=ShipSwing=S->Seen.Contains("ShipDoor")?1:0;BridgePose();
#endif
}
#undef GX
