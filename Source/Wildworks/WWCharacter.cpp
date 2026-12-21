#include "WWCharacter.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif
#include "Containers/Ticker.h"
#include "GenesisSession.h"
#include "WWGameMode.h"
#include "WWGameState.h"
#include "WWMachine.h"
#include "WWText.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWVersion.h"
#include "WWStation.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/AnimationAsset.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Net/UnrealNetwork.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/GameViewportClient.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Serialization/JsonSerializer.h"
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

TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count)
{
	TArray<TObjectPtr<USoundBase>> Out;
	for (int32 i = 0; i < Count; ++i)
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Audio/%s_%03d.%s_%03d"), Prefix, i, Prefix, i)))
			Out.Add(S);
	return Out;
}

AWWCharacter::AWWCharacter()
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
	M->SetWalkableFloorAngle(46.f);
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
	AxeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Props/wooden_axe_03/StaticMeshes/wooden_axe_03.wooden_axe_03"));
	PickaxeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Props/picke_dirty_01/StaticMeshes/picke_dirty_01.picke_dirty_01"));
	StepSounds = WWLoadSounds(TEXT("footstep_grass"), 5);
	RunSounds = WWLoadSounds(TEXT("run"), 10);
	SandSteps = WWLoadSounds(TEXT("footstep_sand"), 5);
	bSand = UGameplayStatics::GetCurrentLevelName(this) == TEXT("Desert");
	LandSounds = WWLoadSounds(TEXT("land"), 5);
	SlideSounds = WWLoadSounds(TEXT("slide"), 4);
	PickSounds = WWLoadSounds(TEXT("pickup"), 3);
	UiMove = WWLoadSounds(TEXT("ui_move"), 1);
	UiSelect = WWLoadSounds(TEXT("ui_select"), 1);
	UiBack = WWLoadSounds(TEXT("ui_back"), 1);
	SwishSounds = WWLoadSounds(TEXT("impact_generic_light"), 3);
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
	bMenu = FParse::Param(FCommandLine::Get(), TEXT("wwmenu")); // dev: start with the settings menu open
	bPack = FParse::Param(FCommandLine::Get(), TEXT("wwpack"));       // dev: start with the pack or the build menu open
	bBuild = FParse::Param(FCommandLine::Get(), TEXT("wwbuildmenu"));
	if (FParse::Param(FCommandLine::Get(), TEXT("wwpick"))) SwitchTool();
	FString Probe; // dev: -wwreport="text" sends a report at start, to test the whole path without typing
	if (IsLocallyControlled() && FParse::Value(FCommandLine::Get(), TEXT("wwreport="), Probe)) SendReport(Probe);
	Camera->SetFieldOfView(UWWUserSettings::Get()->FieldOfView);
	if (IsLocallyControlled() && FParse::Param(FCommandLine::Get(),TEXT("genesis")))
	{
		Genesis=NewObject<UGenesisSession>(this);
		Genesis->Begin(this);
	}
	FString Spot; // dev: -wwat=x,y,yaw,pitch stands the player there (cm, degrees), to look at a far corner of the map
	TArray<FString> P;
	if (HasAuthority() && FParse::Value(FCommandLine::Get(), TEXT("wwat="), Spot, false) && Spot.ParseIntoArray(P, TEXT(",")) >= 2)
	{
		FHitResult Ground;
		const FVector Over(FCString::Atof(*P[0]), FCString::Atof(*P[1]), 30000.f);
		if (GetWorld()->LineTraceSingleByChannel(Ground, Over, Over - FVector(0, 0, 60000), ECC_Visibility))
			SetActorLocation(Ground.ImpactPoint + FVector(0, 0, 120));
		if (GetController()) GetController()->SetControlRotation(FRotator(P.IsValidIndex(3) ? FCString::Atof(*P[3]) : 0.f, P.IsValidIndex(2) ? FCString::Atof(*P[2]) : 0.f, 0));
	}
}

void AWWCharacter::Sound(const TArray<TObjectPtr<USoundBase>>& From, float Volume)
{
	if (!From.IsEmpty())
		UGameplayStatics::PlaySoundAtLocation(this, From[FMath::RandHelper(From.Num())], GetActorLocation(), Volume, FMath::FRandRange(0.92f, 1.08f));
}

// A dark print pressed into the forest floor under the foot that just landed; it fades after half a minute.
// ponytail: only the walker sees their own prints; send them to everyone when co-op is on screen
void AWWCharacter::Footprint(bool bLeft)
{
	if (!FootprintMaterial) return;
	const FVector Feet = GetActorLocation() - FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) + GetActorRightVector() * (bLeft ? -13.f : 13.f);
	if (UDecalComponent* D = UGameplayStatics::SpawnDecalAtLocation(this, FootprintMaterial, FVector(10, 6, 13), Feet, FRotator(-90, GetActorRotation().Yaw, 0), 30.f))
	{
		D->SetFadeOut(20.f, 10.f);
		D->SetFadeScreenSize(0.f); // the engine hides decals this small on screen by default; these are meant to be small
	}
}

void AWWCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	// A drop of more than about four metres hurts; about eighteen is the end, and you wake up at camp.
	if (const float Fall = -GetVelocity().Z; HasAuthority() && Fall > 1000.f)
	{
		Health -= (Fall - 1000.f) * 0.09f;
		SinceHurt = 0.f;
		if (Health <= 0.f)
		{
			Health = 100.f;
			GetCharacterMovement()->StopMovementImmediately();
			TeleportTo(Camp, GetActorRotation());
		}
	}
	if (!IsLocallyControlled()) return;
	Dip = FMath::GetMappedRangeValueClamped(FVector2D(180, 1400), FVector2D(0, 16), -GetVelocity().Z);
	Sound(LandSounds, 1.1f);
	Footprint(true);
	Footprint(false);
	// Bunny hop: Space held on landing jumps again at once, and each hop in the chain is a little faster.
	OnGround = 0.f;
	if (bJumpHeld && !bMenu && !bPack)
	{
		Hops = FMath::Min(Hops + 1, 3);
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
	if (HasAuthority() && (SinceHurt += Dt) > 5.f) Health = FMath::Min(100.f, Health + 6.f * Dt);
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
	if (Hops && OnGround > 0.25f) { Hops = 0; ApplySpeed(); }
	// A slide ends when its time is up, when it has lost its speed, or when the ground is gone.
	if (Slide > 0.f && ((Slide -= Dt) <= 0.f || Speed < 260.f || !M->IsMovingOnGround()))
	{
		Slide = 0.f;
		GetCharacterMovement()->GroundFriction = 9.f;
		GetCharacterMovement()->BrakingDecelerationWalking = 2400.f;
	}
	Crouch = FMath::FInterpTo(Crouch, Slide > 0.f ? 62.f : bDuck ? 46.f : 0.f, Dt, 11.f);
	const bool bWalking = M->IsMovingOnGround() && Speed > 40.f && Slide <= 0.f;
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
			Sound(bSand ? SandSounds() : bRun ? RunSounds : StepSounds, bRun ? 0.9f : 0.55f);
			Footprint(Step % 2 == 0);
		}
		const float Amp = FMath::GetMappedRangeValueClamped(FVector2D(0, SprintSpeed), FVector2D(0.f, 3.4f), Speed);
		if (Set->bHeadBob) Bob = FVector(0, FMath::Cos(Stride) * Amp * 0.6f, -FMath::Abs(FMath::Sin(Stride)) * Amp);
	}
	Dip = FMath::FInterpTo(Dip, 0.f, Dt, 9.f);
	Camera->SetRelativeLocation(EyeHeight + Bob - FVector(0, 0, Dip + Crouch));
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, Set->FieldOfView + (Speed > WalkSpeed + 50.f ? 7.f : 0.f), Dt, 6.f));

	Sway = FMath::Vector2DInterpTo(Sway, FVector2D::ZeroVector, Dt, 7.f);
	// Shift and C are read straight from the keyboard: on a borrowed map another input mapping can swallow the key
	// before the sprint action sees it.
	// The OWUI pack draws the pause and settings menu. bMenu going true opens it; after that the pack owns the menu
	// (its own Esc, back and resume) and bMenu just follows whether one of its screens is up.
	if (auto* PC = Cast<APlayerController>(Controller))
	{
		if (!bOwuiTried)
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
		const bool bShift = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
		if (bShift != bSprint) Sprint(bShift);
		// C while running slides. C held through a jump slides on from the landing, with or without Shift.
		const bool bLanded = OnGround > 0.f && OnGround < 0.15f;
		if (((bSprint && PC->WasInputKeyJustPressed(EKeys::C)) || (bLanded && PC->IsInputKeyDown(EKeys::C))) && !bMenu && !bPack && !bBuild && !(Genesis && Genesis->IsModal())) StartSlide();
		// C held at a walk or standing still ducks: half speed, eyes lower. (Running, C slides.)
		const bool bDown = PC->IsInputKeyDown(EKeys::C) && Slide <= 0.f && !bSprint && M->IsMovingOnGround() && !bMenu && !bPack && !bBuild && !(Genesis && Genesis->IsModal());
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

	// Move is (X = right, Y = forward). Keys give +X, so W/S are swizzled onto Y and S/A negated.
	Mapping = NewObject<UInputMappingContext>(this, "IMC_Default");
	auto MapMove = [this](FKey Key, bool bSwizzle, bool bNegate)
	{
		FEnhancedActionKeyMapping& M = Mapping->MapKey(MoveAction, Key);
		if (bSwizzle) M.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Mapping));
		if (bNegate) M.Modifiers.Add(NewObject<UInputModifierNegate>(Mapping));
	};
	MapMove(EKeys::W, true, false);
	MapMove(EKeys::S, true, true);
	MapMove(EKeys::D, false, false);
	MapMove(EKeys::A, false, true);
	Mapping->MapKey(LookAction, EKeys::Mouse2D);
	Mapping->MapKey(JumpAction, EKeys::SpaceBar);
	Mapping->MapKey(UseAction, EKeys::LeftMouseButton);
	Mapping->MapKey(ToolAction, EKeys::Q);
	Mapping->MapKey(SprintAction, EKeys::LeftShift);

	UEnhancedInputComponent* EIC = CastChecked<UEnhancedInputComponent>(Input);
	static const FKey OptionKeys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight };
	for (int32 i = 0; i < UE_ARRAY_COUNT(OptionKeys); ++i)
	{
		UInputAction* A = MakeAction(*FString::Printf(TEXT("IA_Option%d"), i + 1), EInputActionValueType::Boolean);
		OptionActions.Add(A);
		Mapping->MapKey(A, OptionKeys[i]);
		EIC->BindAction(A, ETriggerEvent::Started, this, &AWWCharacter::Option, i);
	}

	// Settings menu: Esc (or F10) opens it, arrow keys move and change.
	auto Key = [&](FKey K, auto Fn, auto... Args)
	{
		UInputAction* A = MakeAction(*FString::Printf(TEXT("IA_%s"), *K.ToString()), EInputActionValueType::Boolean);
		OptionActions.Add(A);
		Mapping->MapKey(A, K);
		EIC->BindAction(A, ETriggerEvent::Started, this, Fn, Args...);
	};
	Key(EKeys::E, &AWWCharacter::FieldKey, 1);
	Key(EKeys::X, &AWWCharacter::FieldKey, 2);
	Key(EKeys::C, &AWWCharacter::FieldKey, 3);
	Key(EKeys::V, &AWWCharacter::FieldKey, 4);
	Key(EKeys::G, &AWWCharacter::FieldKey, 5);
	Key(EKeys::F, &AWWCharacter::FieldKey, 6);
	Key(EKeys::T, &AWWCharacter::FieldKey, 7);
	Key(EKeys::Y, &AWWCharacter::FieldKey, 8);
	Key(EKeys::Enter, &AWWCharacter::FieldKey, 9);
	Key(EKeys::RightMouseButton, &AWWCharacter::FieldKey, 10);
	Key(EKeys::MouseScrollUp, &AWWCharacter::FieldKey, 11);
	Key(EKeys::MouseScrollDown, &AWWCharacter::FieldKey, 12);
	Key(EKeys::F5, &AWWCharacter::FieldKey, 13);
	Key(EKeys::F6, &AWWCharacter::FieldKey, 14);
	Key(EKeys::Escape, &AWWCharacter::ToggleMenu);
	Key(EKeys::F10, &AWWCharacter::ToggleMenu);
	Key(EKeys::F8, &AWWCharacter::OpenReport);
	Key(EKeys::Tab, &AWWCharacter::TogglePack);
	Key(EKeys::B, &AWWCharacter::ToggleBuild);
	Key(EKeys::R, &AWWCharacter::TurnGhost);
	Key(EKeys::Up, &AWWCharacter::MenuNav, -1, 0);
	Key(EKeys::Down, &AWWCharacter::MenuNav, 1, 0);
	Key(EKeys::Left, &AWWCharacter::MenuNav, 0, -1);
	Key(EKeys::Right, &AWWCharacter::MenuNav, 0, 1);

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

// Shift + C: drop and slide the way you are running. Friction is nearly off for its second, so a slope carries you.
// ponytail: the capsule keeps its height (no sliding under things), and the push is local; replicate it when co-op is back.
void AWWCharacter::StartSlide()
{
	UCharacterMovementComponent* M = GetCharacterMovement();
	if (Slide > 0.f || !M->IsMovingOnGround() || GetVelocity().Size2D() < WalkSpeed * .75f) return; // a walking jump lands a little under walking speed
	Slide = 1.0f;
	M->GroundFriction = 0.35f;
	M->BrakingDecelerationWalking = 380.f;
	M->Velocity = GetVelocity().GetSafeNormal2D() * FMath::Max(GetVelocity().Size2D(), SprintSpeed) * 1.3f;
	Sound(SlideSounds, 1.2f);
}

void AWWCharacter::Move(const FInputActionValue& V)
{
	if (Slide > 0.f) return; // a slide goes where it was started
	if (Genesis && Genesis->Frozen()) return;
	if (bMenu || bPack || (bBuild && BuildPick < 0)) return;
	const FVector2D A = V.Get<FVector2D>();
	AddMovementInput(GetActorForwardVector(), A.Y);
	AddMovementInput(GetActorRightVector(), A.X);
}

void AWWCharacter::Look(const FInputActionValue& V)
{
	if (Genesis && Genesis->Frozen()) return;
	if (bMenu || bPack || (bBuild && BuildPick < 0)) return;
	const FVector2D A = V.Get<FVector2D>() * UWWUserSettings::Get()->MouseSensitivity * 3.f; // three times the old speed at every slider position
	AddControllerYawInput(A.X);
	AddControllerPitchInput(A.Y); // mouse forward looks up (legacy input scales are off, so positive pitch is up)
	Sway = (Sway + A * 0.6f).ClampAxes(-5.f, 5.f);
}

void AWWCharacter::Sprint(bool bOn)
{
	bSprint = bOn;
	ApplySpeed();
}

void AWWCharacter::JumpKey(bool bDown)
{
	bJumpHeld = bDown;
	if (Genesis && (Genesis->Frozen() || Genesis->IsModal())) { bJumpHeld=false; StopJumping(); return; }
	if (bDown && !bMenu && !bPack) Jump();
	if (!bDown) StopJumping();
}

// Top speed: walking or running, plus 3.5 % for every hop in the current chain.
void AWWCharacter::ApplySpeed()
{
	const float Max = (bSprint ? SprintSpeed : WalkSpeed) * (1.f + 0.035f * Hops) * (bDuck ? .5f : 1.f);
	GetCharacterMovement()->MaxWalkSpeed = Max; // predicted locally
	ServerSpeed(Max);
}

void AWWCharacter::ServerSpeed_Implementation(float MaxSpeed)
{
	GetCharacterMovement()->MaxWalkSpeed = FMath::Clamp(MaxSpeed, WalkSpeed * .5f, SprintSpeed * 1.105f);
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

// Esc backs out of the pack or build mode first; with neither open it is the settings menu.
void AWWCharacter::ToggleMenu()
{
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
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (bReporting || !PC || !GEngine->GameViewport) return;
	TSharedPtr<SEditableTextBox> Box;
	ReportWidget = SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
	[
		SNew(SBox).WidthOverride(1000.f)
		[
			SAssignNew(Box, SEditableTextBox)
			.HintText(FText::FromString(WWT(TEXT("What went wrong? Type it here and press Enter"))))
			.OnTextCommitted_Lambda([this](const FText& T, ETextCommit::Type How)
			{
				if (How == ETextCommit::OnEnter && !T.ToString().TrimStartAndEnd().IsEmpty()) SendReport(T.ToString());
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
	if (APlayerController* PC = Cast<APlayerController>(GetController())) PC->SetInputMode(FInputModeGameOnly());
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
	Info->SetStringField(TEXT("fps"), FString::Printf(TEXT("%.0f"), 1.f / FMath::Max(GetWorld()->GetDeltaSeconds(), 0.0001f)));
	Info->SetStringField(TEXT("position"), GetActorLocation().ToCompactString());
	Info->SetStringField(TEXT("objective"), FString::FromInt(GS ? GS->Objective : -1));
	Info->SetStringField(TEXT("role"), HasAuthority() ? TEXT("host") : TEXT("client"));
	Info->SetStringField(TEXT("played_s"), FString::Printf(TEXT("%.0f"), GetWorld()->GetTimeSeconds()));
	FJsonObject Body;
	Body.SetStringField(TEXT("text"), Text);
	Body.SetObjectField(TEXT("info"), Info);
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
		ReportStatus = WWT(bSent ? TEXT("Report sent. Thank you!") : TEXT("Report could not be sent (no connection?)"));
		ReportStatusUntil = GetWorld()->GetTimeSeconds() + 5.f;
	});
	Req->ProcessRequest();
	ReportStatus = WWT(TEXT("Sending report..."));
	ReportStatusUntil = GetWorld()->GetTimeSeconds() + 15.f;
}

void AWWCharacter::MenuNav(int32 Rows, int32 Dir)
{
	if (Genesis && !bMenu) { Genesis->Command(Rows ? (Rows>0 ? 12:11) : (Dir>0 ? 3:10)); return; }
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
	if (Genesis) { Genesis->Option(Index); return; }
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
	if (Value == 3 && bSprint && !bMenu && !bPack && !bBuild && !(Genesis && Genesis->IsModal())) { StartSlide(); return; } // C with Shift held
	if (Genesis) Genesis->Command(Value);
}

void AWWCharacter::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Genesis) Genesis->Save();
	Super::EndPlay(Reason);
}
