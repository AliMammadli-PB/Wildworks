#include "WWCharacter.h"
#include "WWDiary.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif
#include "Algo/AnyOf.h"
#include "Containers/Ticker.h"
#include "GenesisSession.h"
#include "GenesisBuilder.h"
#include "GenesisFelt.h"
#include "GenesisLobby.h"
#include "GenesisCards.h"
#include "GenesisCoop.h"
#include "WWGameMode.h"
#include "WWGameState.h"
#include "WWMachine.h"
#include "WWText.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "TimerManager.h"
#include "Engine/Engine.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "WWPad.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "WWIsland.h"
#include "WWVersion.h"
#include "WWStation.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/AnimationAsset.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraTypes.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundMix.h"
#include "UObject/GCObject.h"
#include "Net/UnrealNetwork.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMeshActor.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "EngineUtils.h"
#include "Engine/TargetPoint.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Engine/GameViewportClient.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Serialization/JsonSerializer.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/App.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBox.h"

static const TCHAR* WWReportUrl = TEXT("https://playmint.tr/game/api/report");

// Tool pose in camera space: where the hand is, and how the tool rests in it.
static const FVector ToolRest(43, 20, -14);
static const FVector EyeHeight(0, 0, 64);

// The handle (mesh +Z) leans forward and a little inward. The axe's cutting edge is on the mesh's +Y side
// (measured: 2 cm thick there, 4 cm at the back) and faces ahead; the pickaxe's point is on its +X and faces ahead.
static FQuat ToolRotation(EWWTool Tool)
{
	const FVector Handle(0.48, -0.10, 0.87);
	return (Tool == EWWTool::Axe ? FRotationMatrix::MakeFromZY(Handle, FVector(1, -0.25, 0)) : FRotationMatrix::MakeFromZX(Handle, FVector(1, 1.1, 0))).ToQuat();
}

// What has been asked for once is kept: the call of a duck or a frog was held by nobody, the next clean-up threw it out, and the one after read it from the disk in the middle of play.
struct FWWKeptSounds : FGCObject
{
	TMap<FString, TArray<TObjectPtr<USoundBase>>> Sets;
	virtual void AddReferencedObjects(FReferenceCollector& Collector) override { for (auto& Set : Sets) Collector.AddReferencedObjects(Set.Value); }
	virtual FString GetReferencerName() const override { return TEXT("WWLoadSounds"); }
};
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count)
{
	static FWWKeptSounds& Kept = *new FWWKeptSounds; // goes with the process: a static one would outlive the objects it holds
	auto& Out = Kept.Sets.FindOrAdd(FString::Printf(TEXT("%s/%d"), Prefix, Count));
	if (!Out.IsEmpty()) return Out;
	for (int32 i = 0; i < Count; ++i) // some kinds have fewer than that
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Audio/%s_%03d.%s_%03d"), Prefix, i, Prefix, i), nullptr, LOAD_NoWarn | LOAD_Quiet))
			Out.Add(S);
	return Out;
}

void UWWMovement::HandleImpact(const FHitResult& Hit, float TimeSlice, const FVector& MoveDelta)
{
#if !UE_BUILD_SHIPPING
	if (Tell > 0) { Tell--; UE_LOG(LogTemp, Display, TEXT("GENESIS CLIMB touch: %s of %s, %.2f over the feet, face %s, time %.3f, inside %d, move %s"), *GetNameSafe(Hit.GetComponent()), *GetNameSafe(Hit.GetActor()), Hit.ImpactPoint.Z - (GetActorLocation().Z - CharacterOwner->GetSimpleCollisionHalfHeight()), *Hit.ImpactNormal.ToCompactString(), Hit.Time, int32(Hit.bStartPenetrating), *MoveDelta.ToCompactString()); }
#endif
	Super::HandleImpact(Hit, TimeSlice, MoveDelta);
}

void UWWMovement::MaybeUpdateBasedMovement(float DeltaSeconds)
{
	Super::MaybeUpdateBasedMovement(DeltaSeconds);
	const auto* Me = Cast<AWWCharacter>(CharacterOwner);
	if (DeltaSeconds <= 0.f || !Me || !Me->Genesis || !UpdatedComponent) return;
	if (!IsMovingOnGround()) { Grip = 0.f; bFlew = true; return; } // in the air what they had of it is in their own speed
	const FVector Shift = Me->Genesis->Carried(CurrentFloor.HitResult.GetComponent(), GetActorFeetLocation(), DeltaSeconds);
	const bool bOn = !Shift.IsZero();
	if (bOn) Borne = Shift / DeltaSeconds;
	else Borne.Z = 0.;
	if (bFlew && bOn) { Grip = 1.f; Velocity -= FVector(Borne.X, Borne.Y, 0.); } // come down on it: what is left is what they do on it
	bFlew = false;
	Grip = FMath::FInterpConstantTo(Grip, bOn ? 1.f : 0.f, DeltaSeconds, 5.f);
	if (Grip <= 0.f) return;
	const FVector Move = Borne * DeltaSeconds * Grip;
	FHitResult Hit;
	SafeMoveUpdatedComponent(Move, UpdatedComponent->GetComponentQuat(), true, Hit);
	if (Hit.IsValidBlockingHit()) SlideAlongSurface(Move, 1.f - Hit.Time, Hit.Normal, Hit, true);
}

FVector UWWMovement::GetImpartedMovementBaseVelocity() const
{
	return Super::GetImpartedMovementBaseVelocity() + FVector(Borne.X, Borne.Y, 0.) * Grip;
}

// Up a steep slope one goes slowly: at 37 degrees as on the flat, at 58, the steepest that is walked, at two fifths of it. Across it and down it, as before.
float UWWMovement::GetMaxSpeed() const
{
	const float Most = Super::GetMaxSpeed();
	if (MovementMode != MOVE_Walking || !CurrentFloor.IsWalkableFloor()) return Most;
	const FVector Out = CurrentFloor.HitResult.ImpactNormal;
	return Out.Z < .8 && (GetCurrentAcceleration() | Out) < 0. ? Most * FMath::GetMappedRangeValueClamped(FVector2f(.53f, .8f), FVector2f(.4f, 1.f), float(Out.Z)) : Most;
}

bool UWWMovement::StepUp(const FVector& GravDir, const FVector& Delta, const FHitResult& Riser, FStepDownResult* OutStepDownResult)
{
	const double Far = Delta.Size2D();
	const FVector Was = GetActorLocation();
	const bool bFirst = Super::StepUp(GravDir, Delta, Riser, OutStepDownResult);
	bool bUp = bFirst;
	float Tried = 0.f;
	auto Again = [&]
	{
		for (const float On : { 1.f, 3.f, 6.f, 10.f })
		{
			if (On <= Far) continue;
			Tried = On;
			if (Super::StepUp(GravDir, FVector(Delta.X / Far * On, Delta.Y / Far * On, Delta.Z), Riser, OutStepDownResult)) { bJustTeleported = true; return true; } // these centimetres are not his speed: read as such, ten in one frame would throw him up the stair
		}
		return false;
	};
	if (!bUp && Far > 1e-4 && Far < 10. && IsMovingOnGround() && !(bUp = Again()))
	{
		// A leaning rail beside him that hangs over his shoulder stops the lift: a little aside from it, and once more.
		FHitResult Rail; FCollisionQueryParams Ask(NAME_None, false, CharacterOwner);
		const bool bRail = GetWorld()->SweepSingleByChannel(Rail, Was, Was + FVector(0, 0, MaxStepHeight), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(CharacterOwner->GetSimpleCollisionRadius(), CharacterOwner->GetSimpleCollisionHalfHeight()), Ask);
		if (bRail && !Rail.bStartPenetrating && Rail.ImpactNormal.Size2D() > .3)
		{
			const FQuat Turn = UpdatedComponent->GetComponentQuat();
			MoveUpdatedComponent(Rail.ImpactNormal.GetSafeNormal2D() * 5., Turn, true);
			if (!(bUp = Again())) MoveUpdatedComponent(Was - UpdatedComponent->GetComponentLocation(), Turn, false);
		}
	}
#if !UE_BUILD_SHIPPING
	if (Tell > 0)
	{
		Tell--;
		FHitResult Roof; FCollisionQueryParams Q(NAME_None, false, CharacterOwner);
		const FVector Me = GetActorLocation();
		const bool bRoof = GetWorld()->SweepSingleByChannel(Roof, Me, Me + FVector(0, 0, MaxStepHeight), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(CharacterOwner->GetSimpleCollisionRadius(), CharacterOwner->GetSimpleCollisionHalfHeight()), Q);
		UE_LOG(LogTemp, Display, TEXT("GENESIS CLIMB step: %.3f cm on, first %d, then %.0f cm, up %d, moved %s, can %d, floor %.2f walkable %d line %d, over the head %s %.1f"), Far, int32(bFirst), Tried, int32(bUp), *(Me - Was).ToCompactString(), int32(CanStepUp(Riser)), CurrentFloor.GetDistanceToFloor(), int32(CurrentFloor.IsWalkableFloor()), int32(CurrentFloor.bLineTrace), bRoof ? *GetNameSafe(Roof.GetActor()) : TEXT("nothing"), Roof.Distance);
	}
#endif
	return bUp;
}

AWWCharacter::AWWCharacter(const FObjectInitializer& ObjectInitializer) : Super(ObjectInitializer.SetDefaultSubobjectClass<UWWMovement>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	Camera = CreateDefaultSubobject<UCameraComponent>("Camera");
	Camera->SetupAttachment(GetCapsuleComponent());
	Camera->SetRelativeLocation(EyeHeight);
	Camera->bUsePawnControlRotation = true;
	Camera->PostProcessSettings.bOverride_MotionBlurAmount = true;
	Camera->PostProcessSettings.MotionBlurAmount = 0.f;

	ToolMesh = CreateDefaultSubobject<UStaticMeshComponent>("Tool");
	ToolMesh->SetupAttachment(Camera);
	ToolMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ToolMesh->SetCastShadow(false);
	ToolMesh->SetOnlyOwnerSee(true); // ponytail: other players see no tool yet; add a third-person body in Faza 2

	// A separate first-person pose keeps the hand aligned with the camera and tool.
	GetMesh()->SetRelativeLocationAndRotation(FVector(0, 0, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()), FRotator(0, -90, 0));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Arms = CreateDefaultSubobject<USkeletalMeshComponent>("Arms");
	Arms->SetupAttachment(ToolMesh);
	Arms->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Arms->SetOnlyOwnerSee(true);
	Arms->SetCastShadow(false);
	Arms->SetForcedLOD(1);
	Arms->SetGenerateOverlapEvents(false);

	Inventory = CreateDefaultSubobject<UWWInventoryComponent>("Inventory");

	Ghost = CreateDefaultSubobject<UStaticMeshComponent>("Ghost");
	Ghost->SetupAttachment(GetCapsuleComponent());
	Ghost->SetUsingAbsoluteLocation(true);
	Ghost->SetUsingAbsoluteRotation(true);
	Ghost->SetUsingAbsoluteScale(true);
	Ghost->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ghost->SetOnlyOwnerSee(true);
	Ghost->SetVisibility(false);

	// A person on foot in rough ground: quick to start and stop, some control in the air, steps over roots.
	UCharacterMovementComponent* M = GetCharacterMovement();
	M->MaxWalkSpeed = WalkSpeed;
	M->MaxAcceleration = 2600.f;
	M->BrakingDecelerationWalking = 2400.f;
	M->GroundFriction = 9.f;
	M->AirControl = 0.28f;
	M->JumpZVelocity = 470.f;
	M->GravityScale = 1.25f;
	M->MaxStepHeight = 43.f;
	M->SetWalkableFloorAngle(58.f); // 46 until 0.9.3 b10: a river's bank threw him back into the water
	M->bEnablePhysicsInteraction = true; // loose props get shoved aside
	M->PushForceFactor = 42000.f;
}

void AWWCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(AWWCharacter, Health, COND_OwnerOnly);
}

void AWWCharacter::BeginPlay()
{
	Super::BeginPlay();
	Camp = GetActorLocation();
	if (!FParse::Param(FCommandLine::Get(), TEXT("gxoldaxe"))) AxeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Genesis/Found/GX_StoneAxe/StaticMeshes/GX_StoneAxe.GX_StoneAxe"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!AxeMesh) AxeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Props/wooden_axe_03/StaticMeshes/wooden_axe_03.wooden_axe_03")); // the same shaft, with an iron head
	PickaxeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Props/picke_dirty_01/StaticMeshes/picke_dirty_01.picke_dirty_01"));
	ForgeSounds=WWLoadSounds(TEXT("forge"),3);
 WaterSteps=WWLoadSounds(TEXT("water_step"),3);
 StoneSteps=WWLoadSounds(TEXT("rock_step"),3);
 StepSounds = WWLoadSounds(TEXT("footstep_grass"), 5);
	RunSounds = WWLoadSounds(TEXT("run"), 10);
	SandSteps = WWLoadSounds(TEXT("footstep_sand"), 5);
	bSand = UGameplayStatics::GetCurrentLevelName(this) == TEXT("Desert");
	LandSounds = WWLoadSounds(TEXT("land"), 5);
	PainSounds = WWLoadSounds(TEXT("hurt"), 6);
	// Nox Sound's footsteps (CC0, Tools/nox_import.py): a set per ground and gait, and the rustle of plants against the legs.
	for (const TCHAR* Ground : { TEXT("grass"), TEXT("leaves"), TEXT("mud"), TEXT("dirt"), TEXT("gravel"), TEXT("rock"), TEXT("water"), TEXT("wood"), TEXT("metal"), TEXT("sand") })
		for (const TCHAR* Gait : { TEXT("walk"), TEXT("run"), TEXT("jump") })
			Steps.Add(*FString::Printf(TEXT("%s_%s"), Ground, Gait)).List = WWLoadSounds(*FString::Printf(TEXT("nox_%s_%s"), Ground, Gait), 8);
	Steps.Add("brush").List = WWLoadSounds(TEXT("nox_brush"), 9);
	Steps.Add("carpet").List = WWLoadSounds(TEXT("carpet"), 8); // the rug in his house (GenesisHome.cpp asks for it)
	for (const FName Snow : { FName("snow_walk"), FName("snow_run") }) Steps.Add(Snow).List = WWLoadSounds(TEXT("snow_step"), 8);
	Steps.Add("snow_jump").List = WWLoadSounds(TEXT("snow_fall"), 3);
	SlideSounds = WWLoadSounds(TEXT("slide"), 4);
	PickSounds = WWLoadSounds(TEXT("pickup"), 3);
	UiMove = WWLoadSounds(TEXT("ui_move"), 1);
	UiSelect = WWLoadSounds(TEXT("ui_select"), 1);
	UiBack = WWLoadSounds(TEXT("ui_back"), 1);
	SwishSounds = WWLoadSounds(TEXT("chop_swing"), 4); // air parting round a tool (Tools/chop_audio.py)
	PrintDeep = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Genesis/M_PrintDeep.M_PrintDeep"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	PrintShade = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Genesis/M_PrintShade.M_PrintShade"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	FootprintMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_Footprint.M_Footprint"));
	ToolMesh->SetStaticMesh(AxeMesh);
	USkeletalMesh* Body = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	GetMesh()->SetSkeletalMesh(Body);
	GetMesh()->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	GetMesh()->SetAnimation(LoadObject<UAnimationAsset>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run.BS_Idle_Walk_Run")));
	GetMesh()->Play(true);
	Arms->SetSkeletalMesh(Body);
	Arms->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	Arms->SetAnimation(LoadObject<UAnimationAsset>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_01.MM_Attack_01")));
	Arms->SetPosition(0.37f, false);
	for (FName Bone : { FName("neck_01"), FName("clavicle_l"), FName("thigh_l"), FName("thigh_r") }) Arms->HideBoneByName(Bone, PBO_None);
	if (IsLocallyControlled())
	{
		GetMesh()->HideBoneByName("spine_01", PBO_None); // your own torso and head would fill the view
		GetMesh()->AddRelativeLocation(FVector(-18, 0, 0)); // hips a little behind the eyes, as on a person
	}
	if (!IsLocallyControlled()) Arms->SetComponentTickEnabled(false);
	else UWWUserSettings::Get()->Startup();
	bMenu = FParse::Param(FCommandLine::Get(), TEXT("wwmenu")); // dev: start with the settings menu open; -wwmenurow=Volume on that line
	if (FString Row; FParse::Value(FCommandLine::Get(), TEXT("wwmenurow="), Row)) MenuRow = FMath::Max(1, WWSettingRows().IndexOfByPredicate([&](const FWWSettingRow& R) { return R.Label == Row; }));
	bPack = FParse::Param(FCommandLine::Get(), TEXT("wwpack"));       // dev: start with the pack or the build menu open
	bBuild = FParse::Param(FCommandLine::Get(), TEXT("wwbuildmenu"));
	if (FParse::Param(FCommandLine::Get(), TEXT("wwpick"))) SwitchTool();
	FString Probe; // dev: -wwreport="text" sends a report at start, to test the whole path without typing
	if (IsLocallyControlled() && FParse::Value(FCommandLine::Get(), TEXT("wwreport="), Probe)) SendReport(Probe);
	Camera->SetFieldOfView(UWWUserSettings::Get()->FieldOfView);
	// Genesis is the game. The packaged game is started with no arguments at all, so there it needs no asking for:
	// 0.3.0 went out as the old chapter mode on the title map because only -genesis turned this on.
	if (IsLocallyControlled() && (UE_BUILD_SHIPPING || FParse::Param(FCommandLine::Get(),TEXT("genesis"))))
	{
		Genesis=NewObject<UGenesisSession>(this);
		Genesis->Begin(this);
	}
	FString Spot; // dev: -wwat=x,y,yaw,pitch stands the player there (cm, degrees), to look at a far corner of the map
	TArray<FString> P;
	if (HasAuthority() && FParse::Value(FCommandLine::Get(), TEXT("wwat="), Spot, false) && Spot.ParseIntoArray(P, TEXT(",")) >= 2)
	{
		// Now, and again once Genesis has put the player beside the camp, which would undo it.
		auto Stand = [this, P]
		{
			FHitResult Ground;
			const FVector Over(FCString::Atof(*P[0]), FCString::Atof(*P[1]), 30000.f);
			if (GetWorld()->LineTraceSingleByChannel(Ground, Over, Over - FVector(0, 0, 60000), ECC_WorldStatic))
				SetActorLocation(Ground.ImpactPoint + FVector(0, 0, 120), false, nullptr, ETeleportType::TeleportPhysics);
			if (GetController()) GetController()->SetControlRotation(FRotator(P.IsValidIndex(3) ? FCString::Atof(*P[3]) : 0.f, P.IsValidIndex(2) ? FCString::Atof(*P[2]) : 0.f, 0));
		};
		Stand();
		FTimerHandle Again;
		GetWorldTimerManager().SetTimer(Again, FTimerDelegate::CreateWeakLambda(this, Stand), 3.f, false);
	}
}

void AWWCharacter::Sound(const TArray<TObjectPtr<USoundBase>>& From, float Volume)
{
	if (From.IsEmpty()) return;
	static TWeakObjectPtr<USoundBase> Last; // never the same recording twice running, where there is another
	int32 I = FMath::RandHelper(From.Num());
	if (From.Num() > 1 && From[I] == Last.Get()) I = (I + 1 + FMath::RandHelper(From.Num() - 1)) % From.Num();
	Last = From[I];
	UGameplayStatics::PlaySoundAtLocation(this, From[I], GetActorLocation(), Volume * WWFx, FMath::FRandRange(0.92f, 1.08f));
}

// A footfall is heard at the foot, left and right in turn, never the same recording twice running.
void AWWCharacter::Foot(const TArray<TObjectPtr<USoundBase>>& From, FVector At, float Volume, float Pitch)
{
	if (From.IsEmpty()) return;
	static int32 Before = -1;
	int32 I = FMath::RandHelper(From.Num());
	if (From.Num() > 1 && I == Before) I = (I + 1 + FMath::RandHelper(From.Num() - 1)) % From.Num();
	Before = I;
	bLeftFoot = !bLeftFoot;
	WWSay(this, From[I], At + GetActorRightVector() * (bLeftFoot ? -16.f : 16.f), EWWReach::Step, Volume * FMath::FRandRange(.85f, 1.f), Pitch * FMath::FRandRange(.94f, 1.06f));
}

// A dark print pressed into the forest floor under the foot that just landed; it fades after half a minute.
// ponytail: only the walker sees their own prints; send them to everyone when co-op is on screen
void AWWCharacter::Footprint(bool bLeft)
{
	if (!FootprintMaterial) return;
	// Sand, snow and mud are pressed in: a sole with a rim round it, and its shade. They stay for a minute and a half; the faint print elsewhere goes sooner.
	if (const bool bDeepSand = Underfoot == "sand", bSnow = Underfoot == "snow"; PrintDeep && PrintShade && (bDeepSand || bSnow || Underfoot == "mud"))
	{
		const FVector Way = GetActorForwardVector().GetSafeNormal2D(), At = GetActorLocation() - FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) + GetActorRightVector() * (bLeft ? -11.f : 11.f) - GetActorForwardVector() * 24.f;
		for (UMaterialInterface* Look : { PrintDeep.Get(), PrintShade.Get() })
			if (UDecalComponent* D = UGameplayStatics::SpawnDecalAtLocation(this, Look, FVector(14, 12, 19), At, FRotator(-90, GetActorRotation().Yaw, 0), 90.f))
			{
				auto* Mine = D->CreateDynamicMaterialInstance();
				Mine->SetVectorParameterValue("At", FLinearColor(At.X, At.Y, At.Z));
				Mine->SetVectorParameterValue("Way", FLinearColor(Way.X, Way.Y, bLeft ? -1.f : 1.f));
				Mine->SetScalarParameterValue("Deep", bSnow ? 3.4f : bDeepSand ? 2.2f : 1.7f);
				Mine->SetScalarParameterValue("Shade", bSnow ? .3f : .45f);
				Mine->SetVectorParameterValue("Tone", bSnow ? FLinearColor(.36f, .46f, .62f) : bDeepSand ? FLinearColor(.2f, .125f, .064f) : FLinearColor(.028f, .021f, .014f));
				D->SetFadeScreenSize(0.f);
			}
		return;
	}
	// Under the body's own feet, which stand a little behind the eyes (GenesisArms).
	const FVector Feet = GetActorLocation() - FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) + GetActorRightVector() * (bLeft ? -11.f : 11.f) - GetActorForwardVector() * 24.f;
	if (UDecalComponent* D = UGameplayStatics::SpawnDecalAtLocation(this, FootprintMaterial, FVector(10, 7, 15), Feet, FRotator(-90, GetActorRotation().Yaw, 0), 30.f))
	{
		D->SetFadeOut(20.f, 10.f);
		D->SetFadeScreenSize(0.f); // the engine hides decals this small on screen by default; these are meant to be small
	}
}

// What grows around the feet: 0 open ground, 1 a tree overhead, 2 plants at leg height. Trees are the choppable nodes
// and anything painted with the editor's Foliage mode; which is which goes by the mesh's name.
int32 AWWCharacter::Greenery()
{
	const FVector Feet=GetActorLocation()-FVector(0,0,GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	static const TCHAR* Tall[]={TEXT("tree"),TEXT("fir"),TEXT("pine"),TEXT("oak"),TEXT("birch"),TEXT("palm")};
	static const TCHAR* Low[]={TEXT("bush"),TEXT("shrub"),TEXT("fern"),TEXT("grass"),TEXT("plant"),TEXT("leaf"),TEXT("sapling"),TEXT("flower"),TEXT("weed"),TEXT("reed"),TEXT("ivy")};
	if(!bPlantsFound||FVector::DistSquared2D(PlantsFrom,Feet)>FMath::Square(4000.f)) // what grows comes in with the land
	{
		bPlantsFound=true;PlantsFrom=Feet;Trees.Reset();Plants.Reset();
		// Each model's name is read once. Read for every one of its thousands of places, and each looked for among the trees
		// found so far, this stopped the first step of every game for a quarter of a second.
		TMap<const UStaticMesh*,int32> Sorts;
		for(TObjectIterator<UInstancedStaticMeshComponent> It;It;++It)
		{
			const UStaticMesh* Its=It->GetStaticMesh();
			if(!Its||It->GetWorld()!=GetWorld())continue;
			int32* Sort=Sorts.Find(Its);
			if(!Sort)
			{
				const FString Name=Its->GetName().ToLower();
				auto Has=[&](const TCHAR* Word){return Name.Contains(Word);};
				Sort=&Sorts.Add(Its,Algo::AnyOf(Tall,Has)?1:Algo::AnyOf(Low,Has)?2:0);
			}
			if(*Sort)(*Sort==1?Trees:Plants).Add(*It);
		}
	}
	auto Near=[](const UInstancedStaticMeshComponent* P,const FVector& At,float Far){return P&&P->Bounds.GetBox().ComputeSquaredDistanceToPoint(At)<Far*Far&&P->GetInstancesOverlappingSphere(At,Far).Num()>0;};
	for(auto& Weak:Plants)if(Near(Weak.Get(),Feet+FVector(0,0,60),80))return 2;
	for(TActorIterator<AWWResourceNode> It(GetWorld());It;++It)
		if(It->RequiredTool==EWWTool::Axe&&FVector::DistSquared2D(It->GetActorLocation(),Feet)<FMath::Square(380.f))return FVector::DistSquared2D(It->GetActorLocation(),Feet)<FMath::Square(170.f)?2:1;
	for(auto& Weak:Trees)if(Near(Weak.Get(),Feet+FVector(0,0,200),380))return 1;
	return 0;
}

// One footfall, by what is under the foot. Gait: 0 walk, 1 run, 2 landing. True on hard or wet ground, which takes no print.
bool AWWCharacter::SurfaceSound(const FHitResult& Floor,float Volume,int32 Gait)
{
	if (Genesis&&Genesis->Parlour->Step(Floor.ImpactPoint,Volume,Gait)) return true; // in his house the place says it: a rug, boards, the stones of the cellar
	const auto* Surface=Cast<UStaticMeshComponent>(Floor.GetComponent());
	const FString Label=Surface&&Surface->GetStaticMesh()?Surface->GetStaticMesh()->GetName():GetNameSafe(Floor.GetComponent());
	const auto* Node=Cast<AWWResourceNode>(Floor.GetActor());
	const bool Water=Label.Contains(TEXT("Water"))||(Genesis&&Genesis->InWater(Floor.ImpactPoint));
	const bool Stone=(Node&&Node->RequiredTool==EWWTool::Pickaxe)||Label.Contains(TEXT("Rock"))||Label.Contains(TEXT("Cliff"))||Label.Contains(TEXT("Boulder"))||Label.Contains(TEXT("Stone"))||Label.Contains(TEXT("Gravel"));
	const bool Metal=Label.Contains(TEXT("Metal"))||Label.Contains(TEXT("Steel"))||Label.Contains(TEXT("Machine"));
	// What the surface says it is comes first: the physical material under the foot (a landscape writes one per patch,
	// Tools/plains_ground.py; any mesh may carry one). Names are only the fallback, and a landscape is never wood, stone
	// or metal by its name: "forest floor" is soil, and standing beside a tree does not make the ground a plank.
	const bool Terrain=Floor.GetComponent()&&Floor.GetComponent()->GetClass()->GetName().Contains(TEXT("Landscape"));
	bool Wood=!Terrain&&(Label.Contains(TEXT("Wood"))||Label.Contains(TEXT("Plank"))||Label.Contains(TEXT("Log"))
		||(Label.Contains(TEXT("Floor"))&&!Label.Contains(TEXT("Forest"))&&!Label.Contains(TEXT("Ground"))));
	FName Soil;
	if(Floor.GetComponent())
	{
		FHitResult Under;
		FCollisionQueryParams Ask(NAME_None,false,this);
		Ask.bReturnPhysicalMaterial=true;
		if(GetWorld()->LineTraceSingleByChannel(Under,Floor.ImpactPoint+FVector(0,0,40),Floor.ImpactPoint-FVector(0,0,40),ECC_Visibility,Ask)&&Under.PhysMaterial.IsValid())Soil=Under.PhysMaterial->GetFName();
		if(Under.ImpactPoint.Z<-95&&(!AWWIsland::Of(this)||AWWIsland::InVale(Under.ImpactPoint))&&(Soil=="PM_Grass"||Soil=="PM_Dirt"))Soil="PM_Mud"; // the hollows, half way into the mud the ground shows there (`low` in plains_ground.py)
	}
	// A map marks its mud with target points tagged Mud, as wide as their scale in metres (a landscape painted by noise
	// cannot say it of one hollow).
	for(TActorIterator<ATargetPoint> A(GetWorld());A;++A)
		if(A->ActorHasTag("Mud")&&FVector::DistSquared2D(A->GetActorLocation(),Floor.ImpactPoint)<FMath::Square(A->GetActorScale3D().X*100.))Soil="PM_Mud";
	const auto* Isle=AWWIsland::Of(this);
	if(Terrain&&Isle&&!Soil.ToString().StartsWith(TEXT("PM_")))Soil=Isle->Walked(Floor.ImpactPoint,Floor.ImpactNormal); // the island's map was saved without its surfaces: all of it sounded like grass
	if(Terrain&&Isle&&Isle->Snow(Floor.ImpactPoint)>.5f&&Soil!="PM_Rock")Soil="PM_Snow";
	if(Terrain&&Genesis&&Soil=="PM_Sand"&&Genesis->Damp>.55f&&Genesis->GroundAt(Floor.ImpactPoint)==5)Soil="PM_Mud"; // rain turns the desert to mud; a beach stays sand
	const bool Named=Soil.ToString().StartsWith(TEXT("PM_"));
	if(Named)Wood=Soil=="PM_Wood";
	const bool Hard=Water||(Named?Soil=="PM_Rock"||Soil=="PM_Metal"||Soil=="PM_Wood":Stone||Metal||Wood);
	// Soft ground: mud in the rain and on a bank, fallen leaves under a tree, grass everywhere else.
	const TCHAR* Ground=Water?TEXT("water"):Soil=="PM_Rock"||(!Named&&Stone)?TEXT("rock"):Soil=="PM_Metal"||(!Named&&Metal)?TEXT("metal"):Wood?TEXT("wood"):Soil=="PM_Snow"?TEXT("snow"):Soil=="PM_Sand"||bSand?TEXT("sand"):Soil=="PM_Leaves"?TEXT("leaves")
		:Soil=="PM_Mud"||(Genesis&&(Genesis->Wet>.35f||Genesis->InWater(Floor.ImpactPoint-FVector(0,0,45))))?TEXT("mud"):Soil=="PM_Gravel"?TEXT("gravel"):Soil=="PM_Dirt"?TEXT("dirt"):Greenery()==1?TEXT("leaves"):TEXT("grass");
	Underfoot=Ground;
	static const TCHAR* Gaits[]={TEXT("walk"),TEXT("run"),TEXT("jump")};
	UE_LOG(LogTemp,VeryVerbose,TEXT("GENESIS step on %s (%s), recordings %d"),Ground,Gaits[FMath::Clamp(Gait,0,2)],Steps.Contains(*FString::Printf(TEXT("%s_%s"),Ground,Gaits[FMath::Clamp(Gait,0,2)]))?1:0);
	if(const auto* Set=Steps.Find(*FString::Printf(TEXT("%s_%s"),Ground,Gaits[FMath::Clamp(Gait,0,2)]));Set&&Set->List.Num())Foot(Set->List,Floor.ImpactPoint,Volume*(Water?FMath::GetMappedRangeValueClamped(FVector2f(4,45),FVector2f(.8f,1.25f),Wade):Underfoot=="sand"?1.7f:1.f),Water?FMath::GetMappedRangeValueClamped(FVector2f(4,45),FVector2f(1.12f,.82f),Wade):1.f); // deep water answers louder and lower
	else Foot(Water?WaterSteps:Stone?StoneSteps:Gait==2?LandSounds:bSand?SandSteps:Gait?RunSounds:StepSounds,Floor.ImpactPoint,Volume);
	if(const double Level=Water?AWWIsland::Over(this,Floor.ImpactPoint):AWWIsland::Nowhere;Level>AWWIsland::Nowhere)
	{
		FVector At=Floor.ImpactPoint+GetVelocity().GetSafeNormal2D()*18;At.Z=Level+4;
		AWWIsland::Splash(this,At,Gait==2?10:Gait?6:3,Gait==2?1.6f:Gait?1.f:.6f);
		if(Wade>16)if(const auto* Under=Steps.Find("gravel_walk"))Foot(Under->List,Floor.ImpactPoint,Volume*.22f,.7f); // the stones shift under it, dull through the water
	}
	return Hard;
}

void AWWCharacter::Cry(bool bHard)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (PainSounds.Num() < 6 || Now - Cried < .5) return;
	Cried = Now;
	UGameplayStatics::PlaySoundAtLocation(this, PainSounds[(bHard ? 3 : 0) + FMath::RandHelper(3)], Camera->GetComponentLocation(), (bHard ? 1.f : .8f) * UWWUserSettings::Get()->SelfVolume, FMath::FRandRange(.96f, 1.03f));
}

// A blow is felt, heard and explained: the view jolts, the player cries out, the side it came from goes red and a line says
// what it was. Hunger takes a little every frame and does none of that (UGenesisSession::WildTick has its own groans).
bool AWWCharacter::Hurt(float Points, FVector Push, FVector From, FName By)
{
	if (!HasAuthority() || (Genesis && (!Genesis->Alive() || Genesis->S->Ample() || Genesis->S->bAway || Genesis->bDreams))) return false; // nor while nobody is at the game
	if (Genesis && Points >= 2.f) Points *= Genesis->S->Pain(); // a blow, not hunger or cold: those have their own measure
	Health -= Points;
	SinceHurt = 0.f;
	if (Points >= 2.f)
	{
		HurtShow = 1.f; HurtFrom = From;
		Jolt(FMath::GetMappedRangeValueClamped(FVector2f(4.f, 40.f), FVector2f(3.f, 14.f), Points));
		// A word for it, where there is one; the bare cry otherwise.
		static const TMap<FName, FName> Words = { { "Fall", "hurt.fall" }, { "Tree", "hurt.tree" }, { "Boar", "hurt.boar" }, { "Stag", "hurt.deer" }, { "Wolf", "hurt.wolf" }, { "Goat", "hurt.goat" } };
		const FName* Word = Words.Find(By);
		const bool bSaid = Genesis && ((Word && Genesis->Self(*Word)) || Genesis->Self(Points >= 15.f ? "hurt.hard" : "hurt.light"));
		if (!bSaid || (!Genesis->SelfVoice && !Genesis->SelfWave)) Cry(Points >= 15.f);
		if (Genesis && !By.IsNone()) Genesis->Danger(By, false);
	}
	if (Health > 0.f)
	{
		if (!Push.IsNearlyZero()) LaunchCharacter(Push, true, true);
		return false;
	}
	GetCharacterMovement()->PendingLaunchVelocity = FVector::ZeroVector; // a push from the last frame must not throw them about
	GetCharacterMovement()->StopMovementImmediately();
	if (Genesis) { Health = 0.f; Genesis->Die(By); return true; } // the screen that follows is GenesisDeath.cpp
	Health = 100.f;
	TeleportTo(Camp, GetActorRotation());
	return true;
}

void AWWCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	// A drop of more than about four metres hurts; about eighteen is the end.
	if (const float Fall = -GetVelocity().Z; HasAuthority() && Fall > 1000.f)
	{
		Hurt((Fall - 1000.f) * 0.09f, FVector::ZeroVector, FVector::ZeroVector, "Fall");
	}
	if (!IsLocallyControlled()) return;
	Dip = FMath::GetMappedRangeValueClamped(FVector2D(180, 1400), FVector2D(0, 16), -GetVelocity().Z);
	// From three metres and more the knees give: half a second to one and a half at half the pace, and no hopping on.
	if (-GetVelocity().Z > 900.f)
	{
		Stumble = FMath::GetMappedRangeValueClamped(FVector2f(900.f, 1700.f), FVector2f(.55f, 1.5f), float(-GetVelocity().Z));
		Hops = 0;
		ApplySpeed();
	}
	if(!SurfaceSound(Hit,1.1f,2)){Footprint(true);Footprint(false);}
	// Bunny hop: Space held on landing jumps again at once, and each hop or slide in the chain is faster than the last.
	OnGround = 0.f;
	if (bJumpHeld && !bMenu && !bPack && Stumble <= 0.f)
	{
		Hops = FMath::Min(Hops + 1, MaxHops);
		ApplySpeed();
		Jump();
	}
}

// Check the same footprint for the local preview and the authoritative placement.
bool AWWCharacter::SupportedSite(UWorld* World, const FVector& Base, float Yaw, UStaticMesh* Model, float Scale)
{
	if (!Model || Base.ContainsNaN() || !FMath::IsFinite(Yaw)) return false;
	const FQuat Facing = FRotator(0, Yaw, 0).Quaternion();
	const auto Bounds = Model->GetBounds();
	const FVector Half = Bounds.BoxExtent * Scale;
	const FVector Center = Base + Facing.RotateVector(Bounds.Origin * Scale);
	FCollisionQueryParams Params;
	Params.bTraceComplex = true;
	for (int32 i = 0; i < 5; ++i)
	{
		const FVector P = i == 4 ? Base : Center + Facing.RotateVector(FVector(
			i & 1 ? Half.X : -Half.X, i & 2 ? Half.Y : -Half.Y, -Bounds.Origin.Z * Scale));
		FHitResult Floor;
		const FVector Margin(0, 0, i == 4 ? 3 : 12);
		if (!World->LineTraceSingleByChannel(Floor, P + Margin, P - Margin, ECC_Visibility, Params)
			|| !Floor.GetActor() || !Floor.GetActor()->ActorHasTag("Terrain") || Floor.ImpactNormal.Z < 0.93f) return false;
	}
	const FVector Box(Half.X + 3, Half.Y + 3, FMath::Max(1., Half.Z - 9.));
	return !World->OverlapBlockingTestByChannel(Center + FVector(0, 0, 9), Facing, ECC_Pawn, FCollisionShape::MakeBox(Box));
}

void AWWCharacter::Tick(float Dt)
{
	Super::Tick(Dt);
	HurtShow = FMath::Max(0.f, HurtShow - Dt / 1.1f);
	if (HasAuthority() && (SinceHurt += Dt) > HealAfter) Health = FMath::Min(100.f, Health + HealEach * Heal * Dt);
	if (UAnimSingleNodeInstance* Legs = GetMesh()->GetSingleNodeInstance())
		Legs->SetBlendSpacePosition(FVector(GetVelocity().Size2D(), 0, 0));
	if (!IsLocallyControlled()) return;

	if (static const bool bDevWalk = FParse::Param(FCommandLine::Get(), TEXT("wwwalk")); bDevWalk) // dev: walk, then look back at the ground
	{
		const bool bGo = GetWorld()->GetTimeSeconds() < 9.f; // walk north for a while, then turn and look back at the tracks
		if (bGo) AddMovementInput(FVector::ForwardVector);
		if (bGo != bSprint && FParse::Param(FCommandLine::Get(), TEXT("wwrun"))) Sprint(bGo); // dev: run instead
		if (Controller) Controller->SetControlRotation(FRotator(-40.f, bGo ? 0.f : 180.f, 0.f));
	}
	const UCharacterMovementComponent* M = GetCharacterMovement();
	const float Speed = GetVelocity().Size2D();
	// Feet on the ground for a moment ends a hop chain. Running spends breath; standing or walking brings it back.
	OnGround = M->IsMovingOnGround() ? OnGround + Dt : 0.f;
	if (Hops && OnGround > 0.25f && Slide <= 0.f) { Hops = 0; ApplySpeed(); } // a slide is part of the chain: jump out of it to keep going
	if (Stumble > 0.f && (Stumble -= Dt) <= 0.f) { Stumble = 0.f; ApplySpeed(); }
	// He pushes and does not get on, and it is no wall he leans on: something stands where he stands (a tree that grew back, a place from another version).
	Wedged = M->IsMovingOnGround() && Speed < 8.f && M->GetCurrentAcceleration().SizeSquared2D() > 1.f && HasAuthority() ? Wedged + Dt : 0.f;
	if (Wedged > 1.5f)
	{
		Wedged = 0.f;
		for (const double Over : { 0., 60., 140. })
		{
			FVector Free = GetActorLocation() + FVector(0, 0, Over);
			if (!GetWorld()->EncroachingBlockingGeometry(this, GetActorLocation(), GetActorRotation())) break;
			if (!GetWorld()->FindTeleportSpot(this, Free, GetActorRotation())) continue;
			UE_LOG(LogTemp, Display, TEXT("GENESIS he was stuck at %s and is put %.0f cm beside it"), *GetActorLocation().ToCompactString(), FVector::Dist(Free, GetActorLocation()));
			SetActorLocation(Free, false, nullptr, ETeleportType::TeleportPhysics);
			break;
		}
	}
	// A slide ends when its time is up, when it has lost its speed, or when the ground is gone.
	if (Slide > 0.f && ((Slide -= Dt) <= 0.f || Speed < 260.f || !M->IsMovingOnGround()))
	{
		Slide = 0.f;
		GetCharacterMovement()->GroundFriction = 9.f;
		GetCharacterMovement()->BrakingDecelerationWalking = 2400.f;
	}
	Swim(Dt);
	Drawn = FMath::FInterpTo(Drawn, DrawnTo, Dt, bSwim ? 5.f : 8.f);
	Crouch = FMath::FInterpTo(Crouch, Slide > 0.f ? 62.f : bDuck ? 46.f : Genesis && Genesis->Squats() ? 50.f : 0.f, Dt, Genesis && Genesis->Squats() ? 3.f : 11.f);
	const bool bWalking = M->IsMovingOnGround() && Speed > 40.f && Slide <= 0.f;
	// Pushing through plants: a rustle about every metre, louder the faster the body goes. Looked up five times a second.
	if (IsLocallyControlled() && Speed > 40.f && (BrushLook -= Dt) <= 0.f)
	{
		BrushLook = .2f;
		bInPlants = Greenery() == 2;
	}
	if (bInPlants && Speed > 40.f && (BrushRun += Speed * Dt) > 110.f)
	{
		BrushRun = 0.f;
		if (const auto* Set = Steps.Find("brush")) Foot(Set->List, GetActorLocation() - FVector(0, 0, 40), FMath::GetMappedRangeValueClamped(FVector2D(100, SprintSpeed), FVector2D(.35f, .8f), Speed));
	}
	const UWWUserSettings* Set = UWWUserSettings::Get();

	// Walk cycle: the head bobs, and every half cycle a foot lands.
	FVector Bob = FVector::ZeroVector;
	if (bWalking)
	{
		const float Before = Stride;
		Stride += Dt * Speed / 62.f; // one full cycle (two steps) per ~3.9 m
		if (const int32 Step = FMath::FloorToInt(Stride / PI); Step != FMath::FloorToInt(Before / PI))
		{
			const bool bRun = Speed > WalkSpeed + 50.f;
			const auto& Floor=M->CurrentFloor.HitResult;
			if(!SurfaceSound(Floor,bRun?.9f:.62f,bRun))Footprint(Step%2==0);
		}
		const float Amp = FMath::GetMappedRangeValueClamped(FVector2D(0, SprintSpeed), FVector2D(0.f, 3.4f), Speed);
		if (Set->bHeadBob) Bob = FVector(0, FMath::Cos(Stride) * Amp * 0.6f, -FMath::Abs(FMath::Sin(Stride)) * Amp);
	}
	Dip = FMath::FInterpTo(Dip, 0.f, Dt, 9.f);
	if (const float Weak = FMath::Min(1.f, Stumble); Weak > 0.f) Bob += FVector(0, Set->bHeadBob ? 6.f * Weak * FMath::Sin(Stumble * 7.f) : 0.f, -8.f * Weak); // down on the knees and up again, a step to the side
	Camera->SetRelativeLocation(EyeHeight + Bob + FVector(BodyDrop.X + (Genesis ? .29f*Crouch*FMath::SmoothStep(.4f,.9f,float(-Camera->GetForwardVector().Z)) : 0.f), 0, Stoop - Dip - Drawn - FMath::Max(Crouch, float(BodyDrop.Z))));
	Camera->PostProcessSettings.MotionBlurAmount = Set->bMotionBlur ? .35f : 0.f;
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, Set->FieldOfView + (Slide > 0.f ? 14.f : Speed > WalkSpeed + 50.f ? 7.f : 0.f), Dt, Slide > 0.f ? 10.f : 6.f)); // a slide opens the view wide: speed

	Sway = FMath::Vector2DInterpTo(Sway, FVector2D::ZeroVector, Dt, 7.f);
	// Run and crouch are read straight from the keyboard: on a borrowed map another input mapping can swallow the key
	// before the sprint action sees it.
	// The OWUI pack draws the pause and settings menu. bMenu going true opens it; after that the pack owns the menu
	// (its own Esc, back and resume) and bMenu just follows whether one of its screens is up.
	if (auto* PC = Cast<APlayerController>(Controller))
	{
		if (!Genesis && !bOwuiTried)
		{
			bOwuiTried = true;
			if (UClass* K = LoadClass<UActorComponent>(nullptr, TEXT("/Game/OWUI/Core/AC_OWUI_Manager.AC_OWUI_Manager_C")))
			{
				Owui = NewObject<UActorComponent>(PC, K);
				Owui->RegisterComponent();
				// The pack pauses the game and this Tick stops with it, so the open menu is watched in real time.
				FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this](float Dt) { OwuiWatch(Dt); return true; }));
			}
		}
		if (Owui && bMenu && !bOwuiOpen)
		{
			const bool bTitle = Genesis && Genesis->AtTitle();
			UObject* Screen = LoadObject<UObject>(nullptr, bTitle ? TEXT("/Game/OWUI/Content/Screens/DA_OWUI_Screen_Settings.DA_OWUI_Screen_Settings") : TEXT("/Game/OWUI/Content/Screens/DA_OWUI_Screen_Pause.DA_OWUI_Screen_Pause"));
			bOwuiOpen = Screen && OwuiCall(TEXT("OpenScreen"), TEXT("Open Screen"), Screen);
			OwuiTime = 0;
			UE_LOG(LogTemp, Display, TEXT("WW OWUI menu %s"), bOwuiOpen ? TEXT("opened") : TEXT("did not open; the built-in menu is used"));
			if (!bOwuiOpen) Owui = nullptr;
		}
	}
	static const bool bDevKeys = FParse::Param(FCommandLine::Get(), TEXT("wwwalk"));
	if (auto* PC = Cast<APlayerController>(Controller); PC && !bDevKeys)
	{
		const FKey Low = WWKey("Crouch");
		bool bShift = PC->IsInputKeyDown(WWKey("Run"));
		if (UWWUserSettings::Get()->bRunStays)
		{
			if (PC->WasInputKeyJustPressed(WWKey("Run"))) bRunOn = !bRunOn;
			else if (GetVelocity().Size2D() < 20.f && !bShift) bRunOn = false;
			bShift = bRunOn;
		}
		if (bShift != bSprint) Sprint(bShift);
		// Crouch while running slides. Held through a jump slides on from the landing, with or without Shift.
		const bool bLanded = OnGround > 0.f && OnGround < 0.15f;
		if (((bSprint && PC->WasInputKeyJustPressed(Low)) || (bLanded && PC->IsInputKeyDown(Low))) && !bMenu && !bPack && !bBuild && !(Genesis && Genesis->IsModal())) StartSlide();
		// Held at a walk or standing still it ducks: half speed, eyes lower.
		const bool bDown = PC->IsInputKeyDown(Low) && Slide <= 0.f && !bSprint && M->IsMovingOnGround() && !bMenu && !bPack && !bBuild && !(Genesis && Genesis->IsModal());
		if (bDown != bDuck) { bDuck = bDown; ApplySpeed(); }
	}
	if (Genesis) { Genesis->Tick(Dt); return; }
	// The tool trails the view a little, rides the walk cycle, and swings.
	const bool bAxe = Tool == EWWTool::Axe;
	const FVector Grip(0, 0, bAxe ? 26 : 84);
	FVector Hand = ToolRest + FVector(0, -Sway.X, Sway.Y) - Bob * 0.65f;
	// Leave room for the long pick head and compensate for narrow camera angles.
	if (!bAxe) Hand += FVector(6, 1, -2);
	Hand.X /= FMath::Min(1.f, FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView * 0.5f)));
	Hand.Z += FMath::Sin(GetWorld()->GetTimeSeconds() * 1.9f) * 0.35f;
	FQuat Rot = ToolRotation(Tool);
	if (Swing > 0.f)
	{
		Swing = FMath::Max(0.f, Swing - Dt);
		const float T = 1.f - Swing / SwingSeconds;
		const float Arc = T < 0.25f ? -0.35f * FMath::SmoothStep(0.f, 0.25f, T)
			: T < 0.55f ? FMath::Lerp(-0.35f, 1.f, FMath::SmoothStep(0.25f, 0.55f, T))
			: 1.f - FMath::SmoothStep(0.55f, 1.f, T);
		Rot = FRotator(-54.f * Arc, -12.f * Arc, bAxe ? -18.f * Arc : 0.f).Quaternion() * Rot;
		Hand += FVector(19, -13, 5) * Arc;
		if (!bStruck && T >= 0.55f) Strike();
	}
	// Pivot at the palm. The tool origin is the butt of the handle.
	ToolMesh->SetRelativeLocationAndRotation(Hand - Rot.RotateVector(Grip), Rot);
	const auto Bone = [this](FName Name) { return Arms->GetSocketTransform(Name, RTS_Component).GetLocation(); };
	// The line through the curled fingers is the shaft axis. Keep it fixed during the swing.
	const FVector Palm = (Bone("middle_01_r") + Bone("middle_03_r") + Bone("middle_02_r")) / 3.;
	const FVector Axis = Bone("index_01_r") - Bone("pinky_01_r");
	const FVector Elbow = ToolRotation(Tool).UnrotateVector(FVector(-0.72, 0.50, -0.45));
	const FQuat Pose = FRotationMatrix::MakeFromZX(Axis, Bone("lowerarm_r") - Palm).ToQuat();
	const FQuat Aligned = FRotationMatrix::MakeFromZX(FVector::UpVector, Elbow).ToQuat() * Pose.Inverse();
	const FVector Forearm = Aligned.RotateVector(Bone("lowerarm_r") - Palm).GetSafeNormal();
	const FQuat Fit = FQuat::FindBetweenNormals(Forearm, Elbow.GetSafeNormal()) * Aligned;
	Arms->SetRelativeLocationAndRotation(Grip - Fit.RotateVector(Palm), Fit);
	const bool bShowTool = !bBuild && !bPack && !bMenu;
	if (ToolMesh->IsVisible() != bShowTool) ToolMesh->SetVisibility(bShowTool, true);

	FHitResult Hit;
	const FVector Start = Camera->GetComponentLocation();
	FCollisionQueryParams Params;
	Params.AddIgnoredActor(this);
	Params.bTraceComplex = true; // trees have no simple collision; aim at what you see
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Start, Start + Camera->GetForwardVector() * Reach, ECC_Visibility, Params);
	TargetNode = bHit ? Cast<AWWResourceNode>(Hit.GetActor()) : nullptr;
	TargetStation = bHit ? Cast<AWWStation>(Hit.GetActor()) : nullptr;
	TargetMachine = bHit ? Cast<AWWMachine>(Hit.GetActor()) : nullptr;

	// Placing a machine: it stands where the crosshair meets open, fairly level ground.
	FHitResult Spot;
	bCanPlace = bBuild && BuildPick >= 0
		&& GetWorld()->LineTraceSingleByChannel(Spot, Start, Start + Camera->GetForwardVector() * 900.f, ECC_Visibility, Params)
		&& SupportedSite(GetWorld(), Spot.ImpactPoint, GhostYaw, Ghost->GetStaticMesh(), Ghost->GetComponentScale().X);
	Ghost->SetVisibility(bCanPlace);
	if (bCanPlace) Ghost->SetWorldLocationAndRotation(Spot.ImpactPoint, FRotator(0, GhostYaw, 0));
}

bool AWWCharacter::Ashore(FVector Way, double Level, FVector& To) const
{
	const float Wide = GetCapsuleComponent()->GetScaledCapsuleRadius(), Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Here = GetActorLocation();
	const FCollisionQueryParams Ask(NAME_None, false, this);
	const auto Body = FCollisionShape::MakeCapsule(Wide * .9f, Half * .97f), Slim = FCollisionShape::MakeCapsule(Wide * .55f, Half * .6f);
	for (const float Aside : { 0.f, -28.f, 28.f, -56.f, 56.f }) for (const float Far : { 55.f, 85.f, 120.f, 160.f })
	{
		const FVector P = Here + Way.RotateAngleAxis(Aside, FVector::UpVector) * Far;
		FHitResult Top;
		if (!GetWorld()->LineTraceSingleByChannel(Top, FVector(P.X, P.Y, Level + 215.), FVector(P.X, P.Y, Level - 95.), ECC_Pawn, Ask) || Top.bStartPenetrating) continue;
		if (Top.ImpactNormal.Z < GetCharacterMovement()->GetWalkableFloorZ() + .02 || Top.ImpactPoint.Z > Level + 150.) continue; // too steep to stand on, or out of reach
		const FVector Stand = Top.ImpactPoint + FVector(0, 0, Half + 4. + Wide * (1. / Top.ImpactNormal.Z - 1.)), Over(Here.X, Here.Y, FMath::Max(Here.Z, Stand.Z + 8.));
		if (GetWorld()->OverlapBlockingTestByChannel(Stand, FQuat::Identity, ECC_Pawn, Body, Ask)) continue;
		if (GetWorld()->SweepTestByChannel(Here, Over, FQuat::Identity, ECC_Pawn, Slim, Ask) || GetWorld()->SweepTestByChannel(Over, Stand + FVector(0, 0, 8), FQuat::Identity, ECC_Pawn, Slim, Ask)) continue; // up beside the bank, then over its edge
		To = Stand;
		return true;
	}
	return false;
}

bool AWWCharacter::Shore(double Level, float From, float To, FVector& At) const
{
	const float Wide = GetCapsuleComponent()->GetScaledCapsuleRadius(), Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Here = GetActorLocation();
	const FCollisionQueryParams Ask(NAME_None, false, this);
	for (float R = From; R < To; R += FMath::Max(100.f, R * .12f)) for (int32 I = 0; I < 24; I++)
	{
		const FVector P = Here + FRotator(0, 15.f * I, 0).Vector() * R;
		FHitResult Top;
		if (!GetWorld()->LineTraceSingleByChannel(Top, FVector(P.X, P.Y, Level + 260.), FVector(P.X, P.Y, Level - 70.), ECC_Pawn, Ask) || Top.bStartPenetrating || Top.ImpactNormal.Z < .8) continue;
		At = Top.ImpactPoint + FVector(0, 0, Half + 12);
		if (!GetWorld()->OverlapBlockingTestByChannel(At, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Wide * .9f, Half * .95f), Ask)) return true;
	}
	return false;
}

void AWWCharacter::CalcCamera(float Dt, FMinimalViewInfo& Out)
{
	Super::CalcCamera(Dt, Out);
	if (Genesis) Genesis->ReadyLook(Out);
	// The eyes are a hand over the water, and what is nearer than ten centimetres is not drawn: the surface under the chin was cut off there, and the bed lay dry below a straight line.
	static const float Near1 = [] { float V = 2.f; FParse::Value(FCommandLine::Get(), TEXT("gxnear="), V); return V; }(); // dev: 10 as it was
	if (bSwim || bNearWater) Out.PerspectiveNearClipPlane = Near1; // also when he drops into a shallow river and his knees give
	else if (Genesis && Genesis->S && Genesis->S->Held.IsNone())
	{
		// Keep the upper sleeve visible when the shoulder rolls into a bare-hand strike.
		Out.PerspectiveNearClipPlane = 3.f;
	}
}

// ---------------------------------------------------------------- climbing with the hands
// Earth and rock that is too steep to walk on (over 58 degrees) and not quite a wall. Buildings, machines and trees are not climbed so.
bool AWWCharacter::Face(FVector Way, FHitResult& Wall) const
{
	const float Wide = GetCapsuleComponent()->GetScaledCapsuleRadius(), Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Here = GetActorLocation();
	if (!GetWorld()->SweepSingleByChannel(Wall, Here, Here + Way * 38., FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Wide * .94f, Half * .94f), FCollisionQueryParams(NAME_None, false, this)) || Wall.bStartPenetrating) return false;
	if (Wall.ImpactNormal.Z >= GetCharacterMovement()->GetWalkableFloorZ() || Wall.ImpactNormal.Z < .1 || (Wall.ImpactNormal | Way) > -.35) return false;
	const UPrimitiveComponent* What = Wall.GetComponent();
	if (!What) return false;
	if (What->GetClass()->GetName().Contains(TEXT("Landscape")) || Cast<AWWIsland>(Wall.GetActor())) return true;
	const auto* Block = Cast<UStaticMeshComponent>(What);
	const FString Is = Block && Block->GetStaticMesh() ? Block->GetStaticMesh()->GetName() : FString();
	for (const TCHAR* Stone : { TEXT("Rock"), TEXT("rock"), TEXT("Cliff"), TEXT("cliff"), TEXT("Boulder"), TEXT("boulder"), TEXT("Bank"), TEXT("Stone"), TEXT("stone") }) if (Is.Contains(Stone, ESearchCase::CaseSensitive)) return true;
	return false;
}
void AWWCharacter::Hold(const FHitResult& Wall)
{
	auto* M = GetCharacterMovement();
	if (Genesis) { HeldDry = Genesis->S->Held; Genesis->S->Held = NAME_None; } // both hands on the rock
	Scaling = .001f; ScaleBeat = Losing = Pushed = 0.f; Hops = 0; Grasp = Wall.ImpactNormal;
	M->SetMovementMode(MOVE_Flying);
	M->Velocity = FVector::ZeroVector;
}
// The tool that was put away for the climb or the swim comes back into the hand, once, and only if it is still his.
void AWWCharacter::TakeBack()
{
	if (Genesis && !HeldDry.IsNone() && Genesis->S->Held.IsNone() && !Genesis->Aboard && Inventory->CountOf(HeldDry) > 0) Genesis->S->Held = HeldDry;
	HeldDry = NAME_None;
}
void AWWCharacter::LetGo()
{
	auto* M = GetCharacterMovement();
	Scaling = Losing = Pushed = 0.f;
	M->MaxAcceleration = 2600.f;
	if (M->MovementMode == MOVE_Flying) M->SetMovementMode(MOVE_Falling);
	TakeBack();
}
void AWWCharacter::PullUp(FVector To)
{
	HaulFrom = GetActorLocation(); HaulTo = To; Haul = .001f; HaulLong = .75f + float(FMath::Max(0., To.Z - HaulFrom.Z)) / 260.f;
	if (bSwim) return;
	if (Genesis) { HeldDry = Genesis->S->Held; Genesis->S->Held = NAME_None; }
	GetCharacterMovement()->SetMovementMode(MOVE_Flying);
}
// On dry land. True while the hands carry him.
bool AWWCharacter::Climb(float Dt, const FVector& Feet)
{
	auto* M = GetCharacterMovement();
	const FVector Push = GetLastMovementInputVector();
	const bool bPush = Push.SizeSquared2D() > .05 && !bMenu && !bPack && !bBuild && Slide <= 0.f && !(Genesis && (Genesis->Frozen() || Genesis->IsModal()));
	const FVector Way = bPush ? Push.GetSafeNormal2D() : FVector::ZeroVector;
	FHitResult Wall;
	if (Scaling > 0.f)
	{
		if (M->MovementMode != MOVE_Flying) { LetGo(); return false; } // something else has taken him
		Losing = bPush && Face(Way, Wall) ? 0.f : Losing + Dt;
		if (Losing <= 0.f) Grasp = Wall.ImpactNormal;
		if (!bPush || Losing > .12f)
		{
			LetGo();
			M->Velocity = bPush ? Way * 190. + FVector(0, 0, 170) : FVector::ZeroVector; // the wall has ended: over its edge
			return false;
		}
		Scaling += Dt;
		// One pull after the other, the hands by turns; along the wall as far as he pushes that way.
		const FVector Up = (FVector::UpVector - Grasp * Grasp.Z).GetSafeNormal(), Flat = Grasp.GetSafeNormal2D();
		const float Was = ScaleBeat;
		ScaleBeat += Dt * (bSprint ? 1.05f : .8f);
		const double Pull = .45 + .75 * FMath::Abs(FMath::Sin(2 * PI * ScaleBeat));
		M->MaxFlySpeed = 60.f; M->MaxAcceleration = 60.f; // the hands move him, not the legs
		M->Velocity = Up * (bSprint ? 165. : 125.) * Pull - Grasp * 25. + (Way - Flat * (Way | Flat)) * 70.;
		if (FMath::FloorToInt(Was * 2.f) != FMath::FloorToInt(ScaleBeat * 2.f))
		{
			const auto* Grip = Steps.Find(Grasp.Z < .35 ? "rock_walk" : "dirt_walk");
			if (Grip) Foot(Grip->List, GetActorLocation() + Way * 40. + FVector(0, 0, 40), .55f, FMath::FRandRange(.85f, 1.f));
			Dip += 1.2f;
		}
		return true;
	}
	if (!bPush || Stumble > 0.f || M->Velocity.Z < -520. || !(M->IsFalling() || M->IsMovingOnGround())) { Pushed = 0.f; return false; }
	Pushed = M->IsFalling() || GetVelocity().Size2D() < 60.f ? Pushed + Dt : 0.f;
	// Beside an edge, in the jump with its key held: up onto it by the arms.
	if (M->IsFalling() && bJumpHeld && M->Velocity.Z < 330. && Pushed > .06f && GetVelocity().Size2D() < 120.)
		if (FVector To; Ashore(Way, Feet.Z - 20., To) && To.Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight() > Feet.Z + 38.)
		{
			PullUp(To);
			if (const auto* Grip = Steps.Find("dirt_jump")) Foot(Grip->List, GetActorLocation() + Way * 40., .5f, .9f);
			return true;
		}
	if (Pushed > .14f && Face(Way, Wall)) { Hold(Wall); return true; }
	return false;
}

// ---------------------------------------------------------------- in the water
void AWWCharacter::LeaveWater()
{
	UCharacterMovementComponent* M = GetCharacterMovement();
	bSwim = bWorn = bUnder = bGasp = false; Dive = Haul = Stuck = DrawnTo = 0.f;
	M->MaxAcceleration = 2600.f;
	M->Velocity.Z = FMath::Min(0., M->Velocity.Z);
	if (M->MovementMode == MOVE_Flying) M->SetMovementMode(MOVE_Falling);
	TakeBack();
	ApplySpeed();
}

// The eyes go under: the water's colour, its light and its surface from below (Tools/under_fx.py), and the world grows dull to the ear.
void AWWCharacter::Submerge(double Level)
{
	const bool bIn = Dive > 0.f && Camera && IsLocallyControlled();
	if (bIn && !Murk)
		if (auto* Look = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Genesis/Island/M_Under.M_Under"), nullptr, LOAD_NoWarn | LOAD_Quiet)) Murk = UMaterialInstanceDynamic::Create(Look, this);
	if (bIn && !Muffle)
	{
		Muffle = NewObject<USoundMix>(this);
		Muffle->bApplyEQ = true; Muffle->EQPriority = 10.f;
		auto& Q = Muffle->EQSettings;
		Q.FrequencyCenter0 = 250.f; Q.Gain0 = 1.1f; Q.Bandwidth0 = 1.f;
		Q.FrequencyCenter1 = 1100.f; Q.Gain1 = .35f; Q.Bandwidth1 = 1.6f;
		Q.FrequencyCenter2 = 3200.f; Q.Gain2 = .1f; Q.Bandwidth2 = 2.f;
		Q.FrequencyCenter3 = 8000.f; Q.Gain3 = .03f; Q.Bandwidth3 = 2.f;
		Muffle->FadeInTime = .15f; Muffle->FadeOutTime = .3f; Muffle->Duration = -1.f;
	}
	if (bIn != bMurk)
	{
		bMurk = bIn;
		if (bIn) UGameplayStatics::PushSoundMixModifier(this, Muffle);
		else if (Muffle) UGameplayStatics::PopSoundMixModifier(this, Muffle);
		if (Murk && bIn) Camera->AddOrUpdateBlendable(Murk.Get(), 1.f);
		else if (Murk) Camera->RemoveBlendable(Murk.Get());
	}
	if (!bIn || !Murk) return;
	const float Hour = Genesis ? Genesis->Hour() : 12.f, High = FMath::Sin((Hour - 6.f) / 12.f * PI);
	Murk->SetScalarParameterValue("Level", float(Level));
	Murk->SetScalarParameterValue("Day", FMath::SmoothStep(-.12f, .45f, High));
	Murk->SetScalarParameterValue("Clock", float(FMath::Fmod(GetWorld()->GetTimeSeconds(), 3600.)));
}

// Under the surface. Move has already pushed him where he looks; the keys push straight down and up, and without either he rises slowly.
void AWWCharacter::DiveTick(float Dt, double Level, const FVector& Feet, double Bed)
{
	UCharacterMovementComponent* M = GetCharacterMovement();
	const auto* PC = Cast<APlayerController>(Controller);
	const bool bKeys = PC && !bMenu && !bPack && !(Genesis && (Genesis->Frozen() || Genesis->IsModal()));
	const bool bDown = bKeys && PC->IsInputKeyDown(WWKey("Crouch")), bUp = bKeys && bJumpHeld;
	const auto* Waves = Steps.Find("water_walk");
	NoDive = FMath::Max(0.f, NoDive - Dt);
	if (!bUnder)
	{
		Breath = FMath::Min(1.f, Breath + Dt / 5.f);
		const bool bHead = Camera->GetForwardVector().Z < -.62 && (GetLastMovementInputVector() | GetActorForwardVector()) > .5; // on, with the eyes on the bottom
		if (bWorn || NoDive > 0.f || Breath < .2f || !(bDown || bHead) || !bKeys) return;
		FHitResult Low;
		if (GetWorld()->LineTraceSingleByChannel(Low, GetActorLocation(), FVector(Feet.X, Feet.Y, Level - 205.), ECC_Pawn, FCollisionQueryParams(NAME_None, false, this))) return; // no deeper than a man is long
		bUnder = true; bGasp = false; UnderFor = 0.f; Stroke = 0.f;
		M->Velocity.Z = -210.;
		AWWIsland::Splash(this, FVector(Feet.X, Feet.Y, Level + 4.), 10, 1.4f);
		if (Waves) Foot(Waves->List, FVector(Feet.X, Feet.Y, Level), 1.f, .7f);
		if (Genesis && !Genesis->S->Seen.Contains("DiveUp"))
		{
			Genesis->S->Seen.Add("DiveUp");
			Genesis->Feedback(WWKeySays("Jump") + Genesis->Tr(TEXT(": yuxarı.   "), TEXT(": up.   "), TEXT(": yukarı.   ")) + WWKeySays("Crouch") + Genesis->Tr(TEXT(": aşağı.   W baxdığın yerə aparır"), TEXT(": down.   W takes you where you look"), TEXT(": aşağı.   W baktığın yere götürür")));
			Genesis->ToastTime = 6.f;
		}
		return;
	}
	UnderFor += Dt;
	if (!(Genesis && Genesis->S->Ample())) Breath = FMath::Max(0.f, Breath - Dt / (bSprint ? 32.f : 45.f));
	if (Breath <= 0.f || bWorn) bGasp = true;
	const double Top = Level - 132.;
	if (UnderFor > .6f && Feet.Z >= Top - 3. && M->Velocity.Z > -40.) // the head is out
	{
		bUnder = false;
		if (bGasp || Breath < .3f)
		{
			NoDive = 4.f;
			if (Genesis) Genesis->Self("swim.tired");
		}
		bGasp = false;
		AWWIsland::Splash(this, FVector(Feet.X, Feet.Y, Level + 4.), 8, 1.2f);
		if (Waves) Foot(Waves->List, FVector(Feet.X, Feet.Y, Level), 1.f, 1.05f);
		return;
	}
	M->MaxFlySpeed = bSprint ? 270.f : 190.f;
	if (bGasp) M->Velocity.Z = FMath::FInterpTo(M->Velocity.Z, 240., Dt, 4.f);
	else if (bDown != bUp) AddMovementInput(FVector::UpVector, bUp ? 1.f : -1.f);
	else if (GetLastMovementInputVector().IsNearlyZero()) M->Velocity.Z = FMath::FInterpTo(M->Velocity.Z, UnderFor < .5f ? -120. : 14., Dt, 1.6f);
	M->Velocity.Z = FMath::Min(M->Velocity.Z, FMath::Max(0., Top - Feet.Z) * 5. + 12.); // not out of it like a cork
	DrawnTo = 105.f * (1.f - FMath::SmoothStep(15.f, 170.f, float(Feet.Z - Bed))); // he lies along the bottom, his eyes half a metre over it
	if ((Stroke += GetVelocity().Size() * Dt) > 170.f)
	{
		Stroke = 0.f;
		if (Waves) Foot(Waves->List, Camera->GetComponentLocation(), .4f, .5f);
	}
}

void AWWCharacter::Swim(float Dt)
{
	if (Haul > 0.f) // the arms take the weight: straight up along the bank first, then over its edge
	{
		Haul += Dt / HaulLong;
		const float Up = FMath::SmoothStep(0.f, .68f, Haul), In = FMath::SmoothStep(.42f, 1.f, Haul);
		SetActorLocation(FVector(FMath::Lerp(HaulFrom.X, HaulTo.X, In), FMath::Lerp(HaulFrom.Y, HaulTo.Y, In), FMath::Lerp(HaulFrom.Z, HaulTo.Z + 6., Up)));
		GetCharacterMovement()->Velocity = FVector::ZeroVector;
		if (Haul < 1.f && GetCharacterMovement()->MovementMode == MOVE_Flying) return;
		Stood = GetActorLocation();
		LeaveWater();
		return;
	}
	UCharacterMovementComponent* M = GetCharacterMovement();
	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Feet = GetActorLocation() - FVector(0, 0, Half);
	const double Level = AWWIsland::Over(this, Feet);
	const float Deep = float(FMath::Max(0., Level - Feet.Z));
	const double Eyes = Camera->GetComponentLocation().Z;
	Dive = Level > AWWIsland::Nowhere ? float(FMath::Max(0., Level - Eyes)) : 0.f;
	bNearWater = Level > AWWIsland::Nowhere && Eyes - Level < 90.;
	Submerge(Level);
	if (Tangled != Caught) { Tangled = FMath::Abs(Tangled - Caught) < .04f ? Caught : FMath::Lerp(Tangled, Caught, .2f); ApplySpeed(); } // into the crown of a felled tree, and out of it
	Caught = 0.f;
	// Water holds the legs: knee deep, a run is a slow walk.
	if (const float Now = bSwim ? 0.f : Deep; FMath::Abs(Now - Wade) > 3.f || (Now <= 0.f) != (Wade <= 0.f)) { Wade = Now; ApplySpeed(); }
	if (M->IsMovingOnGround() && Deep < 100.f) Stood = GetActorLocation();
	// Chest deep he lets himself onto the water, and gets up where it reaches his hips. It was 142 and 126 cm: off a flat beach he waded upright far out, his
	// eyes two hands over the sea, and seemed to walk on it.
	constexpr float Floats = 112.f, Stands = 88.f;
	const auto* Waves = Steps.Find("water_walk");
	if (!bSwim)
	{
		Breath = FMath::Min(1.f, Breath + Dt / 5.f);
		if (Climb(Dt, Feet)) return;
		if (Deep < Floats || M->MovementMode == MOVE_None || (Genesis && (Genesis->Frozen() || !Genesis->bPlaced))) return;
		if (Stood.IsZero()) Stood = Camp;
		if (const float Fall = -GetVelocity().Z; Fall > 250.f) // in with a splash, and not far under
		{
			AWWIsland::Splash(this, FVector(Feet.X, Feet.Y, Level + 4.), 18, 2.4f);
			if (const auto* Plunge = Steps.Find("water_jump")) Foot(Plunge->List, FVector(Feet.X, Feet.Y, Level), 1.3f, .8f);
		}
		bSwim = true; bWorn = bUnder = bGasp = false; Afloat = Stroke = Stuck = 0.f; Hops = 0; bDuck = false;
		if (Slide > 0.f) { Slide = 0.f; M->GroundFriction = 9.f; M->BrakingDecelerationWalking = 2400.f; }
		if (Genesis) { HeldDry = Genesis->S->Held; Genesis->S->Held = NAME_None; } // both hands are needed
		M->SetMovementMode(MOVE_Flying);
		M->MaxAcceleration = 520.f;
		M->BrakingDecelerationFlying = 170.f;
		M->Velocity *= FVector(.5, .5, .2);
	}
	FHitResult Floor;
	FCollisionQueryParams Ask(NAME_None, false, this);
	const bool bFloor = GetWorld()->LineTraceSingleByChannel(Floor, GetActorLocation(), GetActorLocation() - FVector(0, 0, Half + 220), ECC_Pawn, Ask);
	if (Level <= AWWIsland::Nowhere || M->MovementMode != MOVE_Flying || (bFloor && Level - Floor.ImpactPoint.Z < Stands && Floor.ImpactNormal.Z > M->GetWalkableFloorZ()))
	{
		LeaveWater();
		return;
	}
	DiveTick(Dt, Level, Feet, bFloor ? Floor.ImpactPoint.Z : Feet.Z - 220.);
	// A bank too steep to wade up: whoever swims against it, or holds the jump key beside it, is pulled out by the arms.
	const FVector Push = GetLastMovementInputVector();
	const bool bPush = Push.SizeSquared2D() > .05 || bWorn;
	Stuck = bPush && !bUnder && GetVelocity().Size2D() < 60.f ? Stuck + Dt : FMath::Max(0.f, Stuck - 2.f * Dt);
	if (!bUnder && (Stuck > .3f || (bJumpHeld && !bMenu && !bPack)))
	{
		const FVector Way = Push.SizeSquared2D() > .05 ? Push.GetSafeNormal2D() : GetActorForwardVector();
		if (FVector To; Ashore(Way, Level, To) || (Stuck > 1.5f && (Ashore(Way.RotateAngleAxis(105, FVector::UpVector), Level, To) || Ashore(Way.RotateAngleAxis(-105, FVector::UpVector), Level, To))))
		{
			PullUp(To);
			AWWIsland::Splash(this, FVector(Feet.X, Feet.Y, Level + 4.), 10, 1.5f);
			if (Waves) Foot(Waves->List, FVector(Feet.X, Feet.Y, Level), 1.f, .85f);
			return;
		}
		if (FHitResult Wall; Stuck > .3f && Face(Way, Wall)) // no ledge within reach, but earth or rock the hands can hold
		{
			LeaveWater();
			Hold(Wall);
			AWWIsland::Splash(this, FVector(Feet.X, Feet.Y, Level + 4.), 10, 1.5f);
			return;
		}
		if (Stuck > 6.f) // nothing to hold on to anywhere here: the water carries them to the nearest place one can stand
		{
			FVector Best;
			if (!Shore(Level, 150.f, 4100.f, Best)) Best = Stood + FVector(0, 0, 10);
			UE_LOG(LogTemp, Display, TEXT("WW swim: no way out at %s, set down at %s"), *GetActorLocation().ToCompactString(), *Best.ToCompactString());
			TeleportTo(Best, GetActorRotation(), false, true);
			LeaveWater();
			return;
		}
	}
	// The eyes a hand over the water (20 cm), up and down with the waves. Over a shallow bed the legs are drawn up: where it lay a little deeper than 126 cm
	// (too deep to stand, too shallow to hang) the feet were pressed onto it and the swimmer crept along at a tenth of the speed, metres from the shore.
	if (!bUnder)
	{
		const double Bed = bFloor ? Floor.ImpactPoint.Z + 8. + GetCapsuleComponent()->GetScaledCapsuleRadius() * (1. / FMath::Max(.5, Floor.ImpactNormal.Z) - 1.) : Level - 132.;
		M->Velocity.Z = FMath::Clamp((FMath::Max(Level - 132., Bed) - Feet.Z) * 4., -160., 260.);
		DrawnTo = FMath::Clamp(float(Feet.Z - (Level - 132.)), 0.f, 60.f); // and the eyes come down to the water all the same
	}
	// How far the nearest shore is, whichever it is: across a lake that is the other bank, not the one the player came from. A hundred and forty metres are his
	// own, far enough out for ten metres of water under him; it was sixty.
	if ((ShoreIn -= Dt) <= 0.f)
	{
		ShoreIn = 1.f;
		const bool bNear = Shore(Level, 200.f, bWorn ? 11000.f : 14000.f, ShoreAt);
		if (bWorn && bNear) bWorn = false; // close enough: the rest is the player's own
		else if (!bWorn && !bNear && FVector::Dist2D(Stood, Feet) > 3000.) {bWorn = true; Afloat = 0.f;}
		if (bWorn)
		{
			if (!Shore(Level, 10000.f, 60000.f, ShoreAt)) ShoreAt = Stood;
			if (Genesis) Genesis->Danger("Water", false); // it stays up as long as the current draws
		}
	}
	if (Genesis && !bUnder && !bWorn && !Genesis->S->Seen.Contains("DiveHint") && !bFloor && Genesis->ToastTime <= 0.f) // over two metres and a half
	{
		Genesis->S->Seen.Add("DiveHint");
		Genesis->Feedback(WWKeySays("Crouch") + Genesis->Tr(TEXT(" basılı saxla: suya baş vur"), TEXT(" held: dive"), TEXT(" basılı tut: dal")));
		Genesis->ToastTime = 6.f;
	}
#if !UE_BUILD_SHIPPING
	if (static float Told = 0; (Told -= Dt) <= 0.f) { Told = 3.f; UE_LOG(LogTemp, Display, TEXT("WW swim: eyes %.1f cm over the water at %.0f, bed %.0f under it, dives %d, breath %.2f, eyes drawn %.0f"), Camera->GetComponentLocation().Z - Level, Level, bFloor ? Level - Floor.ImpactPoint.Z : -1., int32(bUnder), Breath, Drawn); }
#endif
	if (!bUnder) M->MaxFlySpeed = bWorn ? 330.f : bSprint ? 235.f : 165.f;
	if (bWorn)
	{
		AddMovementInput((ShoreAt - GetActorLocation()).GetSafeNormal2D(), 1.f);
		if ((Afloat = GetVelocity().Size2D() < 60. ? Afloat + Dt : 0.f) > 12.f) TeleportTo(ShoreAt + FVector(0, 0, 10), GetActorRotation()); // something stands in the way
	}
	if (!bUnder && (Stroke += GetVelocity().Size2D() * Dt) > 125.f)
	{
		Stroke = 0.f;
		const FVector At = FVector(Feet.X, Feet.Y, Level) + GetActorForwardVector() * 45.;
		if (Waves) Foot(Waves->List, At, .55f, .8f);
		AWWIsland::Splash(this, At + GetActorRightVector() * (bLeftFoot ? -38. : 38.), 3, .8f);
	}
}

void AWWCharacter::SetupPlayerInputComponent(UInputComponent* Input)
{
	Super::SetupPlayerInputComponent(Input);

	auto MakeAction = [this](FName Name, EInputActionValueType Type)
	{
		UInputAction* A = NewObject<UInputAction>(this, Name);
		A->ValueType = Type;
		return A;
	};
	MoveAction = MakeAction("IA_Move", EInputActionValueType::Axis2D);
	LookAction = MakeAction("IA_Look", EInputActionValueType::Axis2D);
	JumpAction = MakeAction("IA_Jump", EInputActionValueType::Boolean);
	UseAction = MakeAction("IA_Use", EInputActionValueType::Boolean);
	ToolAction = MakeAction("IA_Tool", EInputActionValueType::Boolean);
	SprintAction = MakeAction("IA_Sprint", EInputActionValueType::Boolean);

	Mapping = NewObject<UInputMappingContext>(this, "IMC_Default");
	UEnhancedInputComponent* EIC = CastChecked<UEnhancedInputComponent>(Input);
	UseAction->bTriggerWhenPaused = true;
	OptionActions.Reset(); FixedKeys.Reset(); OwnKeys.Reset();
	OwnKeys = { { "Jump", JumpAction }, { "Strike", UseAction }, { "Tool", ToolAction }, { "Run", SprintAction } };
	static const FKey OptionKeys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
	for (int32 i = 0; i < UE_ARRAY_COUNT(OptionKeys); ++i)
	{
		UInputAction* A = MakeAction(*FString::Printf(TEXT("IA_Option%d"), i + 1), EInputActionValueType::Boolean);
		OptionActions.Add(A);
		A->bTriggerWhenPaused = i < 2; // these two answer a friend, also over the open menu
		FixedKeys.Emplace(OptionKeys[i], A);
		EIC->BindAction(A, ETriggerEvent::Started, this, &AWWCharacter::Option, i);
	}

	// Keys the menus stand on stay where they are; Esc (or F10) opens the settings, arrow keys move and change.
	auto Key = [&](FKey K, auto Fn, auto... Args)
	{
		UInputAction* A = MakeAction(*FString::Printf(TEXT("IA_%s"), *K.ToString()), EInputActionValueType::Boolean);
		OptionActions.Add(A);
		A->bTriggerWhenPaused=K==EKeys::Escape||K==EKeys::F10||K==EKeys::Enter||K.IsMouseButton()||K==EKeys::Left||K==EKeys::Right||K==EKeys::Up||K==EKeys::Down;
		FixedKeys.Emplace(K, A);
		EIC->BindAction(A, ETriggerEvent::Started, this, Fn, Args...);
	};
	// The rest are the player's to move (WWKeys, the settings menu).
	auto Own = [&](FName Id, auto Fn, auto... Args)
	{
		UInputAction* A = MakeAction(*(TEXT("IA_Own") + Id.ToString()), EInputActionValueType::Boolean);
		OptionActions.Add(A);
		OwnKeys.Emplace(Id, A);
		EIC->BindAction(A, ETriggerEvent::Started, this, Fn, Args...);
	};
	Own("Take", &AWWCharacter::FieldKey, 1);
	Own("Undo", &AWWCharacter::FieldKey, 2);
	Own("Page", &AWWCharacter::FieldKey, 3);
	Own("Suit", &AWWCharacter::FieldKey, 4);
	Own("Drop", &AWWCharacter::FieldKey, 5);
	Own("Pocket", &AWWCharacter::FieldKey, 6);
	Own("Lamp", &AWWCharacter::FieldKey, 21);
	Own("Ledger", &AWWCharacter::FieldKey, 22);
	Own("Eat", &AWWCharacter::FieldKey, 23);
	Own("Copy", &AWWCharacter::FieldKey, 24);
	Own("Map", &AWWCharacter::FieldKey, 25);
	Own("Save", &AWWCharacter::FieldKey, 13);
	Own("Rate", &AWWCharacter::FieldKey, 14);
	Own("Photo", &AWWCharacter::FieldKey, 26);
	Own("Knock", &AWWCharacter::FieldKey, 31);
	Own("Report", &AWWCharacter::OpenReport);
	Own("Pack", &AWWCharacter::TogglePack);
	Own("Build", &AWWCharacter::ToggleBuild);
	Own("Turn", &AWWCharacter::TurnGhost);
	Key(EKeys::T, &AWWCharacter::FieldKey, 7); // test worlds only: the next weather
	Key(EKeys::Y, &AWWCharacter::FieldKey, 8);
	Key(EKeys::Enter, &AWWCharacter::FieldKey, 9);
	Key(EKeys::RightMouseButton, &AWWCharacter::FieldKey, 10);
	Key(EKeys::MiddleMouseButton, &AWWCharacter::FieldKey, 27); // two in one world: "there"
	Key(EKeys::MouseScrollUp, &AWWCharacter::FieldKey, 11);
	Key(EKeys::MouseScrollDown, &AWWCharacter::FieldKey, 12);
	Key(EKeys::Escape, &AWWCharacter::ToggleMenu);
	Key(EKeys::F10, &AWWCharacter::ToggleMenu);
	Key(EKeys::Up, &AWWCharacter::MenuNav, -1, 0);
	Key(EKeys::Down, &AWWCharacter::MenuNav, 1, 0);
	Key(EKeys::Left, &AWWCharacter::MenuNav, 0, -1);
	Key(EKeys::Right, &AWWCharacter::MenuNav, 0, 1);
	ApplyKeys();

	if (const APlayerController* PC = Cast<APlayerController>(GetController()))
		if (auto* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
			Sub->AddMappingContext(Mapping, 0);

	EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AWWCharacter::Move);
	EIC->BindAction(LookAction, ETriggerEvent::Triggered, this, &AWWCharacter::Look);
	EIC->BindAction(JumpAction, ETriggerEvent::Started, this, &AWWCharacter::JumpKey, true);
	EIC->BindAction(JumpAction, ETriggerEvent::Completed, this, &AWWCharacter::JumpKey, false);
	EIC->BindAction(UseAction, ETriggerEvent::Started, this, &AWWCharacter::Use);
	EIC->BindAction(ToolAction, ETriggerEvent::Started, this, &AWWCharacter::SwitchTool);
	EIC->BindAction(SprintAction, ETriggerEvent::Started, this, &AWWCharacter::Sprint, true);
	EIC->BindAction(SprintAction, ETriggerEvent::Completed, this, &AWWCharacter::Sprint, false);
}

// Lays every action on the key it has now. Called at the start and whenever a key is moved in the settings.
void AWWCharacter::ApplyKeys()
{
	UWWUserSettings::Get()->KeysChanged = false;
	Mapping->UnmapAll();
	// Move is (X = right, Y = forward). Keys give +X, so forward and back are swizzled onto Y and back and left negated.
	auto MapMove = [this](FName Id, bool bSwizzle, bool bNegate)
	{
		FEnhancedActionKeyMapping& M = Mapping->MapKey(MoveAction, WWKey(Id));
		if (bSwizzle) M.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Mapping));
		if (bNegate) M.Modifiers.Add(NewObject<UInputModifierNegate>(Mapping));
	};
	MapMove("Forward", true, false);
	MapMove("Back", true, true);
	MapMove("Right", false, false);
	MapMove("Left", false, true);
	Mapping->MapKey(LookAction, EKeys::Mouse2D);
	TSet<FKey> Taken;
	for (const FWWKey& K : WWKeys()) Taken.Add(WWKey(K.Id));
	for (const auto& [Key, Action] : FixedKeys) if (!Taken.Contains(Key)) Mapping->MapKey(Action, Key);
	for (const auto& [Id, Action] : OwnKeys) Mapping->MapKey(Action, WWKey(Id));
	if (!Taken.Contains(EKeys::LeftMouseButton)) Mapping->MapKey(UseAction, EKeys::LeftMouseButton); // the menus are clicked with it whatever the tool is on
	if (const APlayerController* PC = Cast<APlayerController>(GetController()))
		if (auto* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
			Sub->RequestRebuildControlMappings();
}

// Running + crouch: drop and slide the way you are running. Friction is nearly off for its second, so a slope carries you.
// ponytail: the capsule keeps its height (no sliding under things), and the push is local; replicate it when co-op is back.
void AWWCharacter::StartSlide()
{
	UCharacterMovementComponent* M = GetCharacterMovement();
	if (Slide > 0.f || !M->IsMovingOnGround() || GetVelocity().Size2D() < WalkSpeed * .75f) return; // a walking jump lands a little under walking speed
	Slide = 1.0f;
	M->GroundFriction = 0.35f;
	M->BrakingDecelerationWalking = 380.f;
	// Run, slide, jump, land, slide again: every link adds to the chain, up to MaxHops.
	if (Hops || OnGround < 0.25f) { Hops = FMath::Min(Hops + 1, MaxHops); ApplySpeed(); }
	M->Velocity = GetVelocity().GetSafeNormal2D() * FMath::Min(FMath::Max(GetVelocity().Size2D() * 1.08f, SprintSpeed * 1.3f), SprintSpeed * 2.1f);
	Sound(SlideSounds, 1.2f);
	Dip += 10.f; // the drop into it jolts the view
}

void AWWCharacter::Move(const FInputActionValue& V)
{
	if (Slide > 0.f || Haul > 0.f) return; // a slide goes where it was started
	if (Genesis && Genesis->Frozen()) return;
	if (bMenu || bPack || (bBuild && BuildPick < 0)) return;
	const FVector2D Stick = WWPad::Walk(); // a stick knows more ways than four keys, and slower ones
	const FVector2D A = (Stick.IsNearlyZero() ? V.Get<FVector2D>() : Stick) * (bWorn ? .5 : 1.); // against the current the arms are the weaker
	AddMovementInput(bUnder ? Camera->GetForwardVector() : GetActorForwardVector(), A.Y); // under water he goes where he looks
	AddMovementInput(GetActorRightVector(), A.X);
}

void AWWCharacter::Look(const FInputActionValue& V)
{
	if (Genesis && Genesis->Frozen() && !Genesis->bDreams) return;
	if (bMenu || bPack || (bBuild && BuildPick < 0)) return;
	const FVector2D A = V.Get<FVector2D>() * UWWUserSettings::Get()->MouseSensitivity * 3.f; // three times the old speed at every slider position
	if (Genesis && Genesis->Seeking()) { Genesis->SeekPoint(A); return; } // the ring is open: the mouse points in it, the view holds still
	AddControllerYawInput(A.X);
	AddControllerPitchInput(UWWUserSettings::Get()->bInvertY ? -A.Y : A.Y); // mouse forward looks up (legacy input scales are off, so positive pitch is up)
	Sway = (Sway + A * 0.6f).ClampAxes(-5.f, 5.f);
}

void AWWCharacter::Sprint(bool bOn)
{
	bSprint = bOn;
	ApplySpeed();
}

void AWWCharacter::JumpKey(bool bDown)
{
	if(bDown&&Genesis&&bPack&&!bMenu&&!Genesis->ShowSuit){Genesis->Command(9);bJumpHeld=false;return;}
 bJumpHeld = bDown;
	if (Genesis && (Genesis->Frozen() || Genesis->IsModal())) { bJumpHeld=false; StopJumping(); return; }
	if (bDown && !bMenu && !bPack)
	{
		if (Slide > 0.f) { Hops = FMath::Min(Hops + 1, MaxHops); ApplySpeed(); } // out of a slide: the chain goes on
		Jump();
	}
	if (!bDown) StopJumping();
}

// Top speed: walking or running, plus 6 % for every hop or slide in the current chain (twelve at most: +72 %).
void AWWCharacter::ApplySpeed()
{
	const float Max = (Genesis && Genesis->bHeavy ? WalkSpeed * .6f : (bSprint ? SprintSpeed * (Genesis ? 1.f - .25f * Genesis->Numb : 1.f) : WalkSpeed) * (1.f + 0.06f * Hops)) * (bDuck ? .5f : 1.f) * (Stumble > 0.f ? .45f : 1.f) * FMath::GetMappedRangeValueClamped(FVector2f(8.f, 60.f), FVector2f(1.f, .5f), Wade) * (1.f - .55f * Tangled); // a pack too full to run with; water round the legs; the branches of a felled tree
	GetCharacterMovement()->MaxWalkSpeed = Max; // predicted locally
	ServerSpeed(Max);
}

void AWWCharacter::ServerSpeed_Implementation(float MaxSpeed)
{
	GetCharacterMovement()->MaxWalkSpeed = FMath::Clamp(MaxSpeed, WalkSpeed * .15f, SprintSpeed * (1.f + 0.06f * MaxHops) + 1.f);
}

UObject* AWWCharacter::OwuiCall(const TCHAR* Name, const TCHAR* Spaced, UObject* Arg)
{
	UFunction* F = Owui->FindFunction(Name); if (!F) F = Owui->FindFunction(Spaced); if (!F) return nullptr;
	TArray<uint8> P; P.SetNumZeroed(F->ParmsSize);
	if (Arg) *(UObject**)P.GetData() = Arg;
	Owui->ProcessEvent(F, P.GetData());
	for (TFieldIterator<FObjectProperty> It(F); It; ++It)
		if (It->HasAnyPropertyFlags(CPF_OutParm | CPF_ReturnParm)) return It->GetObjectPropertyValue_InContainer(P.GetData());
	return nullptr;
}

// Runs every real frame, paused or not. While a screen of the pack is up it owns the menu: bMenu follows it and
// nothing else of ours can open under it. When its last screen closes the game is handed back whole: unpaused, mouse
// captured, no cursor. Esc is read from the keyboard itself: if the pack has not closed its screen a moment after the
// key, the screen is closed here, so the menu can never trap the player.
void AWWCharacter::OwuiWatch(float Dt)
{
	if (!bOwuiOpen || !Owui) return;
	auto* PC = Cast<APlayerController>(Controller); if (!PC) return;
	OwuiTime += Dt;
	bMenu = true; bPack = bBuild = false;
#if PLATFORM_WINDOWS
	const bool bEsc = (::GetAsyncKeyState(VK_ESCAPE) & 0x8000) != 0;
	if (bEsc && !bOwuiEsc && OwuiTime > .3f) OwuiEscAt = OwuiTime;
	bOwuiEsc = bEsc;
	if (OwuiEscAt > 0 && OwuiTime - OwuiEscAt > .25f)
	{
		OwuiEscAt = 0;
		if (OwuiCall(TEXT("GetTopScreen"), TEXT("Get Top Screen"), nullptr)) OwuiCall(TEXT("CloseTopScreen"), TEXT("Close Top Screen"), nullptr);
	}
#endif
	if (OwuiCall(TEXT("GetTopScreen"), TEXT("Get Top Screen"), nullptr)) return;
	bOwuiOpen = bMenu = false; OwuiEscAt = 0;
	UGameplayStatics::SetGamePaused(this, false);
	PC->SetInputMode(FInputModeGameOnly()); PC->bShowMouseCursor = false;
	UE_LOG(LogTemp, Display, TEXT("WW OWUI menu closed"));
}

// Escape closes what is open (the pack, a chest, the building list, a ghost); with nothing open it is the pause menu.
void AWWCharacter::ToggleMenu()
{
	if (!WWKeyWait.IsNone()) { WWKeyWait = NAME_None; return; } // Esc: the row keeps the key it had
	if (Genesis) { Genesis->Command(15); return; }
	if (bPack || bBuild) bPack = bBuild = false;
	else bMenu = !bMenu;
}

void AWWCharacter::TogglePack()
{
	if (Genesis) { Genesis->Command(16); return; }
	if (bMenu) return;
	bPack = !bPack;
	bBuild = false;
}

// B opens the build menu, steps back from placing to the menu, and closes the menu.
void AWWCharacter::ToggleBuild()
{
	if (Genesis) { Genesis->Command(17); return; }
	if (bMenu) return;
	if (bBuild && BuildPick >= 0) { BuildPick = -1; return; }
	bBuild = !bBuild;
	bPack = false;
	BuildPick = -1;
}

void AWWCharacter::TurnGhost() { if (Genesis) { Genesis->Command(18); return; } GhostYaw += 45.f; }

// A one-line text box in the middle of the screen: Enter sends, Esc cancels.
void AWWCharacter::OpenReport()
{
	if (bReporting) return;
	OpenBox(WWT(TEXT("What went wrong? Type it here and press Enter")), ReportDraft, [this](const FString& Text) { SendReport(Text); });
	BoxTitle.Reset();
}

void AWWCharacter::OpenBox(const FString& Hint, const FString& Was, TFunction<void(const FString&)> Done)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (bReporting || !PC || !GEngine->GameViewport) return;
	BoxTitle = Hint;
	TSharedPtr<SEditableTextBox> Box;
	ReportWidget = SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
	[
		SNew(SBox).WidthOverride(1000.f)
		[
			SAssignNew(Box, SEditableTextBox)
			.Font(FCoreStyle::GetDefaultFontStyle("Regular", 16))
			.HintText(FText::FromString(Hint)).Text(FText::FromString(Was)).SelectAllTextWhenFocused(true)
			.OnTextCommitted_Lambda([this, Done](const FText& T, ETextCommit::Type How)
			{
				if (How == ETextCommit::OnEnter && !T.ToString().TrimStartAndEnd().IsEmpty()) Done(T.ToString().TrimStartAndEnd());
				if (How == ETextCommit::OnEnter || How == ETextCommit::OnCleared) CloseReport();
			})
		]
	];
	GEngine->GameViewport->AddViewportWidgetContent(ReportWidget.ToSharedRef(), 100);
	PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Box));
	bReporting = true;
}

void AWWCharacter::CloseReport()
{
	if (!bReporting) return;
	bReporting = false;
	if (GEngine->GameViewport && ReportWidget.IsValid()) GEngine->GameViewport->RemoveViewportWidgetContent(ReportWidget.ToSharedRef());
	ReportWidget.Reset();
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return;
	// Opened from a menu, it gives the mouse back to the menu, and the keys to the game's window.
	const bool bMenus = Genesis && Genesis->IsModal();
	if (bMenus) PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
	else PC->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
	PC->bShowMouseCursor = bMenus;
	FSlateApplication::Get().SetAllUserFocusToGameViewport();
}

// The text plus what is needed to reproduce it: build, machine, where the player stood.
void AWWCharacter::SendReport(const FString& Text)
{
	const AWWGameState* GS = GetWorld()->GetGameState<AWWGameState>();
	const FIntPoint Res = UWWUserSettings::Get()->GetScreenResolution();
	TSharedRef<FJsonObject> Info = MakeShared<FJsonObject>();
	Info->SetStringField(TEXT("version"), WW_VERSION);
	Info->SetStringField(TEXT("os"), FPlatformMisc::GetOSVersion());
	Info->SetStringField(TEXT("platform"), FPlatformProperties::IniPlatformName());
	Info->SetStringField(TEXT("cpu"), FPlatformMisc::GetCPUBrand());
	Info->SetStringField(TEXT("gpu"), GRHIAdapterName);
	Info->SetStringField(TEXT("resolution"), FString::Printf(TEXT("%dx%d"), Res.X, Res.Y));
	Info->SetStringField(TEXT("fps"), FString::Printf(TEXT("%.0f"), 1.f / FMath::Max(float(FApp::GetDeltaTime()), 0.0001f)));
	Info->SetStringField(TEXT("position"), GetActorLocation().ToCompactString());
	Info->SetStringField(TEXT("objective"), FString::FromInt(GS ? GS->Objective : -1));
	Info->SetStringField(TEXT("role"), HasAuthority() ? TEXT("host") : TEXT("client"));
	Info->SetStringField(TEXT("played_s"), FString::Printf(TEXT("%.0f"), GetWorld()->GetTimeSeconds()));
	FJsonObject Body;
	Body.SetStringField(TEXT("text"), Text);
	Body.SetObjectField(TEXT("info"), Info);
	Body.SetStringField(TEXT("log"), WWDiary::Newest(60000)); // this computer, the way into the world and the newest long frames (WWDiary.h)
	FString Json;
	FJsonSerializer::Serialize(MakeShared<FJsonObject>(Body), TJsonWriterFactory<>::Create(&Json));

	const TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Req = FHttpModule::Get().CreateRequest();
	Req->SetURL(WWReportUrl);
	Req->SetVerb(TEXT("POST"));
	Req->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
	Req->SetContentAsString(Json);
	Req->OnProcessRequestComplete().BindWeakLambda(this, [this](FHttpRequestPtr, FHttpResponsePtr Res, bool bOk)
	{
		const bool bSent = bOk && Res.IsValid() && Res->GetResponseCode() == 200;
		UE_LOG(LogTemp, Display, TEXT("WW report %s (%d)"), bSent ? TEXT("sent") : TEXT("FAILED"), Res.IsValid() ? Res->GetResponseCode() : 0);
		if (bSent) ReportDraft.Reset();
		ReportStatus = WWT(bSent ? TEXT("Report sent. Thank you") : TEXT("Report could not be sent (no connection?). Your words are kept."));
		ReportStatusUntil = FPlatformTime::Seconds() + 5;
	});
	ReportDraft = Text;
	Req->ProcessRequest();
	ReportStatus = WWT(TEXT("Sending report..."));
	ReportStatusUntil = FPlatformTime::Seconds() + 15;
}

void AWWCharacter::MenuNav(int32 Rows, int32 Dir)
{
	if (!WWKeyWait.IsNone()) return;
	if (Genesis) { Genesis->Command(Rows ? (Rows>0 ? 12:11) : (Dir>0 ? 3 : ((bMenu || Genesis->bLobby || Genesis->Felt->Up()) && !Genesis->bSlots) || Genesis->Learning() ? 30 : 10)); return; } // 10 is the right mouse button too, and that goes back in a menu
	if (!bMenu) return;
	const TArray<FWWSettingRow>& All = WWSettingRows();
	for (int32 i = 0; Rows && i < All.Num(); ++i) // step over section headings
	{
		MenuRow = (MenuRow + Rows + All.Num()) % All.Num();
		if (All[MenuRow].Change) break;
	}
	if (Dir && All[MenuRow].Change) All[MenuRow].Change(Dir);
}

void AWWCharacter::SwitchTool()
{
	if (Genesis) { Genesis->Command(19); return; }
	if (bMenu || bPack || bBuild || Swing > 0.f) return;
	Tool = Tool == EWWTool::Axe ? EWWTool::Pickaxe : EWWTool::Axe;
	ToolMesh->SetStaticMesh(Tool == EWWTool::Axe ? AxeMesh : PickaxeMesh);
}

void AWWCharacter::Use()
{
	if (Genesis) { Genesis->Command(20); return; }
	if (bMenu || bPack || Swing > 0.f) return;
	if (bBuild)
	{
		if (bCanPlace) ServerBuild(BuildPick, Ghost->GetComponentLocation(), GhostYaw);
		return;
	}
	Swing = SwingSeconds;
	bStruck = false;
	Sound(SwishSounds, 0.25f);
}

// The blade lands halfway through the swing, on whatever is under the crosshair then.
void AWWCharacter::Strike()
{
	bStruck = true;
	if (TargetNode.IsValid() && !TargetNode->bSpent)
	{
		ServerHit(TargetNode.Get(), Tool);
		if (TargetNode->RequiredTool == Tool) Dip += 2.5f; // the hit jolts the view
	}
}

void AWWCharacter::Option(int32 Index)
{
	if (Genesis) { if (!Genesis->Lobby->Answer(Index) && !Genesis->Builder->Number(Index)) Genesis->Option(Index); return; } // the key may have been given to something
	if (bMenu) return;
	if (bBuild)
	{
		if (!WWRules::Machines().IsValidIndex(Index)) return;
		const FWWMachineDef& D = WWRules::Machines()[Index];
		BuildPick = Index;
		GhostYaw = GetControlRotation().Yaw + 180.f; // facing the builder
		Ghost->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"), D.Mesh, D.Mesh, D.Mesh)));
		Ghost->SetWorldScale3D(FVector(D.Scale));
	}
	else if (bPack) ServerCraft(Index);
	else if (TargetMachine.IsValid()) ServerUseMachine(TargetMachine.Get(), Index);
	else if (TargetStation.IsValid()) ServerUseStation(TargetStation.Get(), Index);
}

void AWWCharacter::ServerCraft_Implementation(int32 Recipe)
{
	if (WWRules::Craft(Recipe, Inventory))
		if (AWWGameState* GS = GetWorld()->GetGameState<AWWGameState>())
			GS->Evaluate(Inventory);
}

void AWWCharacter::ServerBuild_Implementation(int32 Def, FVector Location, float Yaw)
{
	if (!WWRules::Machines().IsValidIndex(Def) || FVector::Dist(Location, GetPawnViewLocation()) > 950.f) return;
	const FWWMachineDef& D = WWRules::Machines()[Def];
	UStaticMesh* Model = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"), D.Mesh, D.Mesh, D.Mesh));
	if (!SupportedSite(GetWorld(), Location, Yaw, Model, D.Scale)) return;
	if (AWWGameMode* GM = GetWorld()->GetAuthGameMode<AWWGameMode>()) GM->Build(Def, Location, Yaw, Inventory);
}

// The client says what it aimed at; the server only checks that it is really within reach.
static bool InReach(const AActor* Target, const AWWCharacter* C)
{
	return Target && FVector::Dist(Target->GetActorLocation(), C->GetActorLocation()) <= C->Reach * 2.5f;
}

void AWWCharacter::ServerHit_Implementation(AWWResourceNode* Node, EWWTool WithTool)
{
	// ponytail: the tool is taken on the client's word; make it replicated state once tools are owned items
	if (InReach(Node, this) && Node->Hit(Inventory, WithTool, GetActorLocation()))
		if (AWWGameState* GS = GetWorld()->GetGameState<AWWGameState>())
			GS->Evaluate(Inventory);
}

void AWWCharacter::ServerUseStation_Implementation(AWWStation* Station, int32 Index)
{
	if (InReach(Station, this)) Station->Use(Index, Inventory);
}

void AWWCharacter::ServerUseMachine_Implementation(AWWMachine* Machine, int32 Index)
{
	if (InReach(Machine, this)) Machine->Use(Index, Inventory);
}

void AWWCharacter::FieldKey(int32 Value)
{
	if (Genesis) Genesis->Command(Value);
}

void AWWCharacter::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Genesis) { Genesis->Save(true); FGXCoop::Get().Closing(Genesis); }
	Super::EndPlay(Reason);
}
