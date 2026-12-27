#include "WWAnimal.h"
#include "WWDiary.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "WWStream.h"
#include "WWBeastAnim.h"
#include "WWResourceNode.h"
#include "Animation/AnimationAsset.h"
#include "AnimationRuntime.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/ConstraintInstance.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Sound/SoundBase.h"

TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count);

// Per kind: asset name, size against the model's own units, flee distance, walking and fleeing speed (cm/s), the ground speed the run, the walk and
// the trot were made for at that size (0: it has none; Art/blender/gaits.py prints them for the deer and the goat, GAITS in moves.py has the others), what it does at rest; then how many blows it takes, where they meet it, what it leaves and what its own blow takes.
struct FWWAnimalDef { const TCHAR* Name; float Scale, Fear, Walk, Flee, Gait, Stride, Trot; const TCHAR* Rests[3]; int32 Wounds; float Middle, Girth; int32 Meat, Hide; float Blow, Push; };
static const FWWAnimalDef& Def(EWWAnimal Kind)
{
	static const FWWAnimalDef Defs[] = {
		{ TEXT("rabbit"), 0.029f, 450.f, 110.f, 620.f, 345.f, 80.f, 0.f, { TEXT("Idle"), TEXT("Look"), TEXT("Eat") }, 1, 14.f, 42.f, 1, 0, 0.f, 0.f },
		{ TEXT("stag"), 0.33f, 900.f, 110.f, 900.f, 909.f, 117.f, 336.f, { TEXT("Idle"), TEXT("Look"), TEXT("Eat") }, 3, 75.f, 68.f, 4, 2, 20.f, 620.f },
		{ TEXT("doe"), 0.30f, 900.f, 110.f, 900.f, 833.f, 107.f, 308.f, { TEXT("Idle"), TEXT("Look"), TEXT("Eat") }, 3, 75.f, 68.f, 3, 1, 0.f, 0.f },
		{ TEXT("wolf"), 1.f, 1500.f, 100.f, 780.f, 665.f, 100.f, 285.f, { TEXT("Idle"), TEXT("Look"), TEXT("Look") }, 3, 57.f, 72.f, 2, 1, 11.f, 260.f },
		{ TEXT("boar"), 1.f, 650.f, 74.f, 640.f, 560.f, 74.f, 210.f, { TEXT("Idle"), TEXT("Eat"), TEXT("Eat") }, 4, 45.f, 66.f, 5, 1, 17.f, 560.f },
		{ TEXT("goat"), 0.27f, 1100.f, 90.f, 760.f, 608.f, 78.f, 225.f, { TEXT("Eat"), TEXT("Look"), TEXT("Eat") }, 2, 60.f, 60.f, 3, 2, 0.f, 0.f },
	};
	return Defs[int32(Kind)];
}

float AWWAnimal::Middle() const { return Def(Kind).Middle; }
float AWWAnimal::Girth() const { return Def(Kind).Girth; }
int32 AWWAnimal::Meat() const { return bFawn ? 1 : Def(Kind).Meat; }
int32 AWWAnimal::Hide() const { return bFawn ? 0 : Def(Kind).Hide; }

void AWWAnimal::Wants(TArray<FSoftObjectPath>& Into)
{
	for (const TCHAR* Of : { TEXT("rabbit"), TEXT("hare"), TEXT("stag"), TEXT("doe"), TEXT("fawn"), TEXT("wolf"), TEXT("boar"), TEXT("goat") })
		for (const TCHAR* Clip : { TEXT(""), TEXT("Idle"), TEXT("Look"), TEXT("Eat"), TEXT("Run"), TEXT("Walk"), TEXT("Trot"), TEXT("Attack"), TEXT("Hurt"), TEXT("Die") })
			if (const FString In = FString::Printf(TEXT("/Game/Genesis/Animals/%s/%s%s"), Of, Of, Clip); FPackageName::DoesPackageExist(In)) Into.Add(FSoftObjectPath(In + TEXT(".") + Of + Clip));
}

void AWWAnimal::Fetch(TArray<TObjectPtr<UObject>>& Into)
{
	for (const TCHAR* Of : { TEXT("rabbit"), TEXT("hare"), TEXT("stag"), TEXT("doe"), TEXT("fawn"), TEXT("wolf"), TEXT("boar"), TEXT("goat") })
		for (const TCHAR* Clip : { TEXT(""), TEXT("Idle"), TEXT("Look"), TEXT("Eat"), TEXT("Run"), TEXT("Walk"), TEXT("Trot"), TEXT("Attack"), TEXT("Hurt"), TEXT("Die") })
			if (UObject* Found = LoadObject<UObject>(nullptr, *FString::Printf(TEXT("/Game/Genesis/Animals/%s/%s%s.%s%s"), Of, Of, Clip, Of, Clip), nullptr, LOAD_NoWarn | LOAD_Quiet)) Into.Add(Found);
}

AWWAnimal::AWWAnimal()
{
	bReplicates = true;
	SetReplicateMovement(true);
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Body = CreateDefaultSubobject<USkeletalMeshComponent>("Body");
	Body->SetupAttachment(RootComponent);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision); // the blade finds them by their middle (UGenesisSession::Prey)
	Bulk = CreateDefaultSubobject<UCapsuleComponent>("Bulk");
	Bulk->SetupAttachment(RootComponent);
	Bulk->InitCapsuleSize(30.f, 60.f);
	Bulk->SetRelativeLocation(FVector(0, 0, 62));
	Bulk->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Bulk->SetCollisionObjectType(ECC_WorldDynamic);
	Bulk->SetCollisionResponseToAllChannels(ECR_Ignore);
	Bulk->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
}

void AWWAnimal::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AWWAnimal, Kind);
}

void AWWAnimal::BeginPlay()
{
	Super::BeginPlay();
	const FWWAnimalDef& D = Def(Kind);
	bool bNew = true; // Tools/animals_import.py, with a coat of real hair; else the first models, whose names have no more than these clips
	const auto* Isle = AWWIsland::Of(this);
	const TCHAR* Of = Mother.IsValid() || bYoung ? TEXT("fawn") : Kind == EWWAnimal::Rabbit && Isle && Isle->Biome(GetActorLocation()) == EWWBiome::Snow ? TEXT("hare") : D.Name; // up in the snow it is the white one
	auto Asset = [&](const TCHAR* Suffix) { return bNew ? FString::Printf(TEXT("/Game/Genesis/Animals/%s/%s%s.%s%s"), Of, Of, Suffix, Of, Suffix)
		: FString::Printf(TEXT("/Game/Props/%s/SkeletalMeshes/%s%s.%s%s"), Of, Of, Suffix, Of, Suffix); };
	auto Clip = [&](const TCHAR* Suffix) { return LoadObject<UAnimationAsset>(nullptr, *Asset(Suffix), nullptr, LOAD_NoWarn | LOAD_Quiet); };
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *Asset(TEXT("")), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Mesh && Of != D.Name) { Of = D.Name; Mesh = LoadObject<USkeletalMesh>(nullptr, *Asset(TEXT("")), nullptr, LOAD_NoWarn | LOAD_Quiet); }
	if (!Mesh) { bNew = false; Mesh = LoadObject<USkeletalMesh>(nullptr, *Asset(TEXT(""))); }
	if (Mesh)
	{
		Body->SetSkeletalMesh(Mesh);
		Body->SetAnimInstanceClass(UWWBeastAnim::StaticClass());
		bFawn = Mother.IsValid() || bYoung;
		Body->SetRelativeScale3D(FVector(D.Scale * (bFawn ? .55f : 1.f)));
		// Whichever way the model was drawn, turn it so its head leads along the actor's +X.
		const int32 Head = Mesh->GetRefSkeleton().FindBoneIndex("Head");
		if (Head != INDEX_NONE) Drawn = -float(FAnimationRuntime::GetComponentSpaceTransformRefPose(Mesh->GetRefSkeleton(), Head).GetLocation().Rotation().Yaw);
		Body->SetRelativeRotation(FRotator(0, Drawn, 0));
	}
	Run = Clip(TEXT("Run"));
	Fall = Clip(TEXT("Die"));
	if (D.Stride > 0.f) { Walk = Clip(TEXT("Walk")); Strike = Clip(TEXT("Attack")); Ache = Clip(TEXT("Hurt")); }
	if (D.Trot > 0.f) Trot = Clip(TEXT("Trot"));
	for (const TCHAR* Rest : D.Rests) Rests.Add(Clip(Rest));
	Home = Goal = Last = GetActorLocation();
	Faced = GetActorRotation().Yaw;
	bBold = bWild && ((Kind == EWWAnimal::Stag && FMath::RandBool()) || Kind == EWWAnimal::Boar);
	if (Kind == EWWAnimal::Rabbit) Bulk->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	else if (Kind == EWWAnimal::Stag) Snorts = WWLoadSounds(TEXT("stag_snort"), 3);
	else if (Kind == EWWAnimal::Boar) Snorts = Yelps = WWLoadSounds(TEXT("boar"), 2);
	else if (Kind == EWWAnimal::Wolf) { Snorts = WWLoadSounds(TEXT("wolf_growl"), 3); Snaps = WWLoadSounds(TEXT("wolf_snap"), 3); Yelps = WWLoadSounds(TEXT("wolf_yelp"), 2); }
	if (Kind == EWWAnimal::Wolf || Kind == EWWAnimal::Boar || Kind == EWWAnimal::Goat) { const bool bBig = Kind == EWWAnimal::Wolf; Bulk->SetCapsuleSize(bBig ? 28.f : 24.f, bBig ? 45.f : 38.f); Bulk->SetRelativeLocation(FVector(0, 0, bBig ? 47 : 40)); }
	Veer = FMath::RandBool() ? 1.f : -1.f;
	Wait = FMath::FRandRange(0.f, 4.f);
}

// It blows through its nose before it comes, and the player is told once what that means.
void AWWAnimal::Snort(FName Why, APawn* To)
{
	Cry(Snorts);
	if (const auto* Man = Cast<AWWCharacter>(To); Man && Man->Genesis) Man->Genesis->Danger(Why, true);
}

// Whether beasts turn on people at all: a setting, and never in a calm or a creative game.
static bool GXAngry(const AActor* A)
{
	const APlayerController* PC = A->GetWorld()->GetFirstPlayerController();
	const auto* Man = PC ? Cast<AWWCharacter>(PC->GetPawn()) : nullptr;
	return UWWUserSettings::Get()->bAnimalsAttack && !(Man && Man->Genesis && Man->Genesis->S && (Man->Genesis->S->Mode == 1 || Man->Genesis->S->Ample() || Man->Genesis->S->bAway))
		&& !(FGXCoop::Get().Two() && Man && Man->Genesis && Man->Genesis->IsModal()); // with two the world does not stop for an open menu, so the beasts wait
}

void AWWAnimal::Cry(const TArray<TObjectPtr<USoundBase>>& From, float Pitch)
{
	if (!From.IsEmpty()) WWSay(this, From[FMath::RandHelper(From.Num())], GetActorLocation() + GetActorForwardVector() * 60 + FVector(0, 0, Def(Kind).Middle + 50.f), EWWReach::Step, 1.f, Pitch * FMath::FRandRange(.92f, 1.06f));
}
void AWWAnimal::Play(UAnimationAsset* What, bool bLoop, float Over)
{
	if (auto* Beast = Cast<UWWBeastAnim>(Body->GetAnimInstance())) Beast->Go(What, bLoop, Over);
	else Body->PlayAnimation(What, bLoop);
	Playing = What;
}
void AWWAnimal::Once(UAnimationAsset* What)
{
	if (!What) return;
	Play(What, false, .1f); // a blow and a wound come fast
	Body->SetPlayRate(1.f);
	Act = What->GetPlayLength();
}

// A pack at night. It goes round a lone walker at a distance, and one at a time comes in, bites and draws back. A fire or a lantern keeps it further off
// and stops the biting; losing one of theirs ends it (UGenesisSession::Hunt). By day a wolf runs from people like a deer.
bool AWWAnimal::Stalk(AWWCharacter* Man, float Gap)
{
	UGenesisSession* Game = Man ? Man->Genesis.Get() : nullptr;
	if (!Game || Shy > 0.f || Gap > 5500.f || !Game->Prowl() || !GXAngry(this)) return false;
	if (Rage > 0.f) return true;
	const bool bLit = Game->Lit();
	if (!bTold && Gap < 3200.f) { bTold = true; Snort("Wolf", Man); }
	const float Ring = bLit ? 1700.f : 850.f;
	const FVector Loc = GetActorLocation(), Him = Man->GetActorLocation();
	Goal = Him + FRotator(0, (Loc - Him).Rotation().Yaw + (Veer < 0.f ? -30.f : 30.f), 0).Vector() * Ring; // ahead on the circle
	bFleeing = Gap > Ring * 1.8f || Gap < Ring * .55f;
	Haste = 290.f;
	Wait = 0.f;
	static double Next = 0; // of the whole pack: they do not come together
	const double Now = GetWorld()->GetTimeSeconds();
	if (Next > Now + 30) Next = 0; // another world, its clock begins again
	if (!bLit && Gap < Ring * 1.5f && Now > Next)
	{
		Next = Now + FMath::FRandRange(5.f, 8.5f);
		Rage = 4.5f; bLunged = false;
		Cry(Snorts);
	}
	return true;
}

// The wind carries a smell far ahead of whoever walks with it, and nothing against it.
float AWWAnimal::Nose(const APawn* P) const
{
	const auto* Man = Cast<AWWCharacter>(P);
	if (!Man || !Man->Genesis || bBold || (Kind != EWWAnimal::Stag && Kind != EWWAnimal::Doe && Kind != EWWAnimal::Boar && Kind != EWWAnimal::Goat)) return 0.f;
	return Def(Kind).Fear * 1.5f * FMath::Max(0.f, float(Man->Genesis->WindWay() | (GetActorLocation() - P->GetActorLocation()).GetSafeNormal2D()) * 1.6f - .6f);
}
bool AWWAnimal::Waterside(FVector& Bank) const
{
	const auto* Isle = AWWIsland::Of(this);
	const FVector Loc = GetActorLocation();
	if (!Isle) return false;
	auto Wet = [&](FVector P) { double Z = 0; return Isle->Ground(P.X, P.Y, Z) && AWWIsland::Over(this, FVector(P.X, P.Y, Z)) > Z + 4; };
	for (double Off = 500; Off < 7000; Off += 500)
		for (int32 I = 0; I < 12; I++)
		{
			const FVector Dir = FRotator(0, 30.f * I + Off * .02f, 0).Vector();
			if (!Wet(Loc + Dir * Off)) continue;
			double Back = Off;
			while (Back > 60 && Wet(Loc + Dir * Back)) Back -= 40;
			Bank = Loc + Dir * (Back - 30);
			return true;
		}
	return false;
}

void AWWAnimal::Alarm(FVector From)
{
	auto Deer = [](EWWAnimal K) { return K == EWWAnimal::Stag || K == EWWAnimal::Doe; };
	const FVector Here = GetActorLocation();
	for (TActorIterator<AWWAnimal> A(GetWorld()); A; ++A)
	{
		if (*A == this || A->bDead || A->bTame || A->bEcho || A->bFleeing || A->Rage > 0.f || !(A->Kind == Kind || (Deer(A->Kind) && Deer(Kind))) || A->Kind == EWWAnimal::Wolf) continue;
		const FVector There = A->GetActorLocation();
		if (FVector::DistSquared2D(There, Here) > 2600.f * 2600.f) continue;
		// Away from the danger, and with the others rather than each its own way.
		A->Goal = There + ((There - From).GetSafeNormal2D() + (Here - From).GetSafeNormal2D()).GetSafeNormal2D() * FMath::FRandRange(1500.f, 2300.f);
		A->bFleeing = true;
		A->Wait = FMath::FRandRange(.1f, .55f);
	}
}

bool AWWAnimal::Struck(FVector From)
{
	if (bDead) return false;
	Cry(Yelps, Kind == EWWAnimal::Boar ? 1.15f : 1.f);
	if (++Wounds >= (bFawn ? 1 : Def(Kind).Wounds))
	{
		bDead = true;
		Bulk->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->Stop();
		Once(Fall);
		return true;
	}
	Once(Ache);
	Doing = uint8((Doing & ~3) + 4) | 2;
	if (bBold && GXAngry(this))
	{
		bLunged = false;
		Rage = 7.f; // one that stood its ground turns on the hunter; any other runs, like a doe
		Wait = 0.f;
		return false;
	}
	if (Kind == EWWAnimal::Wolf) Leave(18.f);
	Goal = GetActorLocation() + (GetActorLocation() - From).GetSafeNormal2D() * 1600.f;
	Alarm(From);
	bFleeing = true;
	Wait = 0.f;
	Pace = Def(Kind).Flee * .6f;
	Wind.Hit();
	return false;
}

static constexpr float WWLaidDown = .67f; // the share of every Die clip after which the body lies on the ground (Art/blender/moves.py)

// How hard its joints are drawn to the pose of the clip. In acceleration, so it is the same for a fawn and for a stag.
void AWWAnimal::Stiffen(float Hold)
{
	for (FConstraintInstance* Joint : Body->Constraints) if (Joint) Joint->SetAngularDriveParams(Hold, 2.f * FMath::Sqrt(Hold), 0.f);
}

// The clip knows only level ground. From the moment the flank is down every part of the body is a weight of its own, held loosely to the clip's
// last pose: on a slope, over a stone or a step the back, the neck and the legs come down as far as the ground lets them.
bool AWWAnimal::Slump()
{
	const UPhysicsAsset* Parts = Body->GetPhysicsAsset();
	if (Kind == EWWAnimal::Rabbit || !Parts || Parts->SkeletalBodySetups.Num() < 6) return false; // a hare is too small for it to be seen
	Stood = Body->GetRelativeTransform();
	Body->SetCollisionProfileName(TEXT("Ragdoll"));
	Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Body->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore); // its own legs lie across each other in the clip, and must not burst apart
	Body->RecreatePhysicsState(); // the bodies begin where the clip has the bones now
	Body->bUpdateJointsFromAnimation = true;
	for (FConstraintInstance* Joint : Body->Constraints)
	{
		if (!Joint) continue;
		// The limits were guessed from the standing pose. A folded leg is far outside them and would be kicked straight.
		Joint->SetAngularSwing1Motion(ACM_Free); Joint->SetAngularSwing2Motion(ACM_Free); Joint->SetAngularTwistMotion(ACM_Free);
		Joint->SetAngularDriveMode(EAngularDriveMode::SLERP);
		Joint->SetAngularDriveAccelerationMode(true);
		Joint->SetOrientationDriveSLERP(true); Joint->SetAngularVelocityDriveSLERP(true);
	}
	Stiffen(300.f);
	UPhysicalMaterial* Flesh = WWDull(this, 1.f, 0.f);
	for (FBodyInstance* Part : Body->Bodies)
	{
		if (!Part) continue;
		Part->SetPhysMaterialOverride(Flesh);
		Part->LinearDamping = .3f; Part->AngularDamping = 2.f; Part->UpdateDampingProperties();
		Part->SetMaxDepenetrationVelocity(60.f); // a hoof that is in the ground comes out of it slowly
	}
	Body->SetSimulatePhysics(true);
	return Body->IsSimulatingPhysics();
}

void AWWAnimal::Lie(float Dt)
{
	const float Was = Lying, Long = Fall->GetPlayLength();
	Lying += Dt;
	if (Was < WWLaidDown * Long && Lying >= WWLaidDown * Long)
	{
		SetActorTickInterval(0.f);
		if (Slump()) Limp = 1;
		UE_LOG(LogTemp, Display, TEXT("GENESIS %s lies down %s, %d parts"), Def(Kind).Name, Limp ? TEXT("by its weight") : TEXT("by its clip"), Body->Bodies.Num());
	}
	if (Limp == 1)
	{
		const float Laid = Lying - WWLaidDown * Long;
		if (Laid < 1.5f) Stiffen(FMath::GetMappedRangeValueClamped(FVector2f(.3f, 1.3f), FVector2f(300.f, 70.f), Laid)); // the last of its strength goes
		float Most = 0.f;
		for (const FBodyInstance* Part : Body->Bodies) if (Part && Part->IsValidBodyInstance()) Most = FMath::Max(Most, float(Part->GetUnrealWorldVelocity().Size()));
		const FVector Centre = Body->Bounds.Origin;
		FHitResult Over;
		const FCollisionQueryParams Ask(NAME_None, false, this);
		// Under the land, or flung away: the clip takes it back, and it lies where it fell.
		if (Centre.ContainsNaN() || Most > 2500.f || FVector::Dist2D(Centre, GetActorLocation()) > 900.f
			|| (GetWorld()->LineTraceSingleByChannel(Over, Centre + FVector(0, 0, 400), Centre, ECC_WorldStatic, Ask) && Over.GetActor() && Over.GetActor()->GetClass()->GetName().Contains(TEXT("Landscape")) && Over.ImpactPoint.Z > Centre.Z + 40.))
		{
			UE_LOG(LogTemp, Warning, TEXT("GENESIS %s did not lie down: %.0f cm/s, %.0f cm from where it fell"), Def(Kind).Name, Most, FVector::Dist2D(Centre, GetActorLocation()));
			Limp = 2;
			Body->SetSimulatePhysics(false);
			Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Body->AttachToComponent(RootComponent, FAttachmentTransformRules::KeepWorldTransform);
			Body->SetRelativeTransform(Stood);
		}
		else
		{
			Quiet = Most < 6.f ? Quiet + Dt : 0.f;
			if (Quiet > .6f || Laid > 8.f) // a chain of bodies seldom goes to sleep by itself
			{
				Limp = 2;
				Body->bUpdateJointsFromAnimation = false; // it would be woken by every picture
				Body->PutAllRigidBodiesToSleep();
				UE_LOG(LogTemp, Display, TEXT("GENESIS %s lies still after %.1f s, %.0f cm from where it fell"), Def(Kind).Name, Laid, FVector::Dist2D(Centre, GetActorLocation()));
			}
		}
	}
	// It is not taken away before somebody's eyes, unless he stays to watch.
	if (Lying > 90.f || (Lying > 25.f && !Body->WasRecentlyRendered(.5f))) Destroy();
}
// ---- two in one world
void AWWAnimal::Lead(bool bOurs)
{
	if (bEcho != bOurs) return;
	bEcho = !bOurs;
	if (bOurs)
	{
		Since = FPlatformTime::Seconds();
		Home = Goal = Last = GetActorLocation();
		Wait = .3f; Pace = float(EchoGo.Size2D()); bFleeing = false; Rage = 0.f;
		if (Pace > Def(Kind).Walk * 1.8f) { bFleeing = true; Wait = 0.f; Goal += EchoGo.GetSafeNormal2D() * 1200.f; } // it goes on running
	}
	else { EchoAt = GetActorLocation(); EchoLook = GetActorRotation(); EchoGo = FVector::ZeroVector; EchoTime = FPlatformTime::Seconds(); Shown = Doing; }
}
void AWWAnimal::Talk(FArchive& Ar)
{
	FVector3f At(GetActorLocation());
	FRotator3f Look(GetActorRotation());
	uint8 What = uint8(Kind), Bits = (bFawn ? 1 : 0) | (bBold ? 2 : 0) | (bDead ? 4 : 0), Hurts = uint8(Wounds);
	int8 Nod = int8(FMath::Clamp(Look.Pitch, -90.f, 90.f)), Roll = int8(FMath::Clamp(Look.Roll, -90.f, 90.f));
	Ar << What << Bits << Hurts << Doing << At << Look.Yaw << Nod << Roll;
}
AWWAnimal* AWWAnimal::Hear(UGenesisSession& G, FArchive& Ar, int32 Tag)
{
	FVector3f At;
	float Yaw = 0;
	uint8 What = 0, Bits = 0, Hurts = 0, Does = 0;
	int8 Lean = 0, Roll = 0;
	Ar << What << Bits << Hurts << Does << At << Yaw << Lean << Roll;
	if (Ar.IsError() || What > uint8(EWWAnimal::Goat) || At.ContainsNaN() || !FMath::IsFinite(Yaw)) return nullptr;
	const FVector Place(At);
	const FRotator Look(Lean, Yaw, Roll);
	AWWAnimal* A = nullptr;
	for (const auto& B : G.Beasts) if (B.IsValid() && B->Tag == Tag) A = B.Get();
	if (!A)
	{
		if (Bits & 4) return nullptr; // it fell before this player came near
		A = G.Breed(EWWAnimal(What), Place, Yaw, nullptr, (Bits & 1) != 0);
		if (!A) return nullptr;
		A->Tag = Tag; A->bEcho = true; A->EchoAt = Place; A->Shown = Does;
	}
	if (!A->bEcho)
	{
		// Both lead it: they struck it in the same moment. The host's word counts, once it cannot be an old one any more.
		if (!FGXCoop::Get().Guest() || FPlatformTime::Seconds() - A->Since < 2.5) return A;
		A->Lead(false);
	}
	const double Now = FPlatformTime::Seconds(), Gap = Now - A->EchoTime;
	A->EchoGo = Gap > .02 && Gap < 1 ? ((Place - A->EchoAt) / Gap).GetClampedToMaxSize(1500) : FVector::ZeroVector;
	A->EchoAt = Place; A->EchoLook = Look; A->EchoTime = Now;
	A->bBold = (Bits & 2) != 0; A->Wounds = Hurts; A->Doing = Does;
	if (A->bDead) return A;
	if (Bits & 4)
	{
		A->bDead = true;
		A->Bulk->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		A->Cry(A->Yelps);
		A->Body->Stop();
		A->Once(A->Fall);
	}
	else if (Does != A->Shown)
	{
		A->Shown = Does;
		if ((Does & 3) == 1) { A->Once(A->Strike); A->Cry(A->Snaps); }
		else { A->Once(A->Ache); A->Cry(A->Yelps); }
	}
	return A;
}

void AWWAnimal::Tick(float Dt)
{
	const FWWStep Timed1(TEXT("the animals"));
	Super::Tick(Dt);
	if (bDead)
	{
		// It goes down on its side, and is gone after a while.
		if (Fall)
		{
			Lie(Dt);
			return;
		}
		const float Was = FMath::Min(1.f, Lying / .45f);
		Lying += Dt;
		const float Now = FMath::Min(1.f, Lying / .45f);
		AddActorLocalRotation(FRotator(0, 0, 86.f * (Now * Now - Was * Was)));
		if (Lying > 25.f) Destroy();
		return;
	}
	const FWWAnimalDef& D = Def(Kind);
	FVector Loc = GetActorLocation();

	if (bEcho)
	{
		// It goes on the way it went until the next word of it, a tenth of a second later.
		const FVector To = EchoAt + EchoGo * FMath::Min(FPlatformTime::Seconds() - EchoTime, .25);
		Loc = FVector::DistSquared(Loc, To) > 900.f * 900.f ? To : FMath::VInterpTo(Loc, To, Dt, 9.f);
		SetActorLocationAndRotation(Loc, FMath::RInterpTo(GetActorRotation(), EchoLook, Dt, 8.f));
	}
	else if (HasAuthority() && !bTame)
	{
		APawn* Foe = GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr;
		const float Gap = Foe ? FVector::Dist2D(Foe->GetActorLocation(), Loc) : 1.e6f;
		Shy = FMath::Max(0.f, Shy - Dt);
		Swerve = FMath::FInterpTo(Swerve, 0.f, Dt, .35f);
		Haste = 0.f;
		const bool bStalk = Kind == EWWAnimal::Wolf && Stalk(Cast<AWWCharacter>(Foe), Gap);
		const bool bStand = bBold && Shy <= 0.f && Rage <= 0.f && Gap < (Kind == EWWAnimal::Boar ? 800.f : 1000.f) && GXAngry(this);
		if (bStand)
		{
			// The warning: it stops and turns its antlers to the one who comes. Come nearer and it charges.
			Goal = Loc; Wait = .5f; bFleeing = false; Pace = 0.f;
			SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), FRotator(0, (Foe->GetActorLocation() - Loc).Rotation().Yaw, 0), Dt, 160.f));
			if (!bTold) { bTold = true; Snort(D.Name, Foe); }
			if (Gap < (Kind == EWWAnimal::Boar ? 400.f : 440.f)) { Rage = 5.f; bLunged = false; Snort(NAME_None, nullptr); if (auto* Man = Cast<AWWCharacter>(Foe); Man && Man->Genesis) Man->Genesis->Self("boar.charges"); }
		}
		else if (Gap > (Kind == EWWAnimal::Wolf ? 7000.f : 1600.f)) bTold = false;
		if (Rage > 0.f && Foe)
		{
			Rage -= Dt;
			Goal = Foe->GetActorLocation() + (Foe->GetActorLocation() - Loc).GetSafeNormal2D() * 300.f; // through, not up to
			bFleeing = true;
			Wait = 0.f;
			AWWCharacter* Man = Cast<AWWCharacter>(Foe);
			// The jaws and the tusks come up as it arrives: the blow of the clip lands .45 s after its start.
			if (!bLunged && Strike && Gap < 150.f + Pace * .4f) { bLunged = true; Once(Strike); Cry(Snaps); Doing = uint8((Doing & ~3) + 4) | 1; }
			FCollisionQueryParams Way(NAME_None, false, this);
			if (Man) Way.AddIgnoredActor(Man);
			const bool bMet = Man && Gap < 150.f && Pace > 250.f && FMath::Abs(Man->GetActorLocation().Z - Loc.Z) < 220.f
				&& !GetWorld()->LineTraceTestByChannel(Loc + FVector(0, 0, 80), Man->GetActorLocation(), ECC_WorldStatic, Way); // antlers do not go through a wall
			if (bMet && GXAngry(this)) Man->Hurt(D.Blow, (Man->GetActorLocation() - Loc).GetSafeNormal2D() * D.Push + FVector(0, 0, D.Push * .42f), Loc, D.Name);
			if (bMet || Rage <= 0.f)
			{
				Rage = 0.f; Shy = Kind == EWWAnimal::Wolf ? 7.f : 25.f;
				Goal = Loc + GetActorForwardVector().GetSafeNormal2D() * 1800.f;
			}
		}
		// Bolt straight away from the nearest player who gets close.
		else if (!bStand && !bStalk) for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
			if (const APawn* P = It->Get() ? It->Get()->GetPawn() : nullptr; P && FVector::DistSquared2D(P->GetActorLocation(), Loc) < FMath::Square(D.Fear * 1.6f))
			{
				const auto* Man = Cast<AWWCharacter>(P);
				const double Off = FVector::Dist2D(P->GetActorLocation(), Loc);
				const float Seen = D.Fear * (Man && Man->Low() ? .2f : 1.f), Smelt = Nose(P);
				if (Off >= FMath::Max(Seen, Smelt)) continue;
				if (Off >= Seen && !bFleeing) Man->Genesis->Scented();
				Goal = Loc + (Loc - P->GetActorLocation()).GetSafeNormal2D().RotateAngleAxis(Swerve, FVector::UpVector) * 1100.f; // aside where straight away is no way out
				if (!bFleeing) Alarm(P->GetActorLocation());
				bFleeing = true;
				Wait = 0.f;
			}
		if (const auto* Dam = bFleeing || Rage > 0.f ? nullptr : Mother.Get(); Dam && !Dam->bDead && FVector::DistSquared2D(Dam->GetActorLocation(), Loc) > 700.f * 700.f)
		{
			Goal = Dam->GetActorLocation(); Haste = D.Walk * 2.4f; Wait = 0.f; // it has been left behind
		}
		const bool bPrey = Kind == EWWAnimal::Stag || Kind == EWWAnimal::Doe; // the others are slower than a running man as it is
		Wind.Tick(Dt, bFleeing && Rage <= 0.f && Pace > D.Flee * .4f);
		const float Flee = D.Flee * (bPrey && Rage <= 0.f ? Wind.Share(Wounds) : 1.f);
		const FVector To = (Goal - Loc) * FVector(1, 1, 0);
		if ((Wait -= Dt) > 0.f) {}
		else if (To.Size() < 70.f)
		{
			bFleeing = false;
			Pace = Spin = 0.f;
			Guide.Drop();
			Wait = FMath::FRandRange(1.f, 6.f);
			Goal = Home + FVector(FMath::FRandRange(-1200.f, 1200.f), FMath::FRandRange(-1200.f, 1200.f), 0);
			if (const auto* Dam = Mother.Get(); Dam && !Dam->bDead)
			{
				Goal = Dam->GetActorLocation() + FRotator(0, FMath::FRandRange(0.f, 360.f), 0).Vector() * FMath::FRandRange(170.f, 420.f);
				Wait = FMath::FRandRange(.2f, 3.f);
			}
			else if (bThirst)
			{
				bThirst = false;
				Wait = FMath::FRandRange(10.f, 22.f); // head down
				if (Rests[2]) { Play(Rests[2], true, .4f); Still = 1.f; }
			}
			else if (Kind == EWWAnimal::Stag || Kind == EWWAnimal::Doe)
				if (const auto* Man = Cast<AWWCharacter>(Foe); Man && Man->Genesis && Man->Genesis->S) // at first light the deer go down to the water
				{
					const int32 Today = int32((Man->Genesis->S->Time / 180 + 8) / 24);
					const float Clock = Man->Genesis->Hour();
					if (Clock > 5.2f && Clock < 8.f && Drank != Today)
					{
						Drank = Today;
						if (FVector Bank; Waterside(Bank)) { Goal = Bank; Wait = .5f; bThirst = true; }
					}
				}
		}
		else
		{
			// It gathers speed and loses it, turns in an arc, and goes the way it faces: no sliding sideways to the goal.
			// A deer that is no longer followed comes down from the gallop through the trot to the walk, and does not stop dead.
			const bool bDeer = Kind == EWWAnimal::Stag || Kind == EWWAnimal::Doe || Kind == EWWAnimal::Goat;
			const float Bolt = bDeer && Trot && Rage <= 0.f ? FMath::Min(Flee, (To.Size() - 70.f) * 2.f + D.Walk) : Flee;
			// A trunk, a stone, a machine, a belt or a bank in the way: it sees them ahead, passes them on the nearer free side, and looks for a way
			// round where there is none (WWWay.h). Asked as something that walks: a stick that can only be picked up is no obstacle.
			FCollisionQueryParams Params;
			Params.AddIgnoredActor(this);
			if (Foe) Params.AddIgnoredActor(Foe);
			const float Steep = Rage > 0.f ? .45f : .6f;
			auto Open = [&](const FVector& At, FHitResult& Hit)
			{
				return (GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 130), At - FVector(0, 0, 800), ECC_Pawn, Params)
						|| GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0, 0, 400), At - FVector(0, 0, 800), ECC_Pawn, Params))
					&& Hit.GetActor() && (bWild ? Hit.GetActor()->GetClass()->GetName().Contains(TEXT("Landscape")) : Hit.GetActor()->IsA<AStaticMeshActor>())
					&& Hit.ImpactNormal.Z > Steep && AWWIsland::Over(this, Hit.ImpactPoint) - Hit.ImpactPoint.Z < 35.; // and it does not go into deep water, be it sea, lake or stream
			};
			const bool bDriven = bStalk || bFleeing || Rage > 0.f;
			const FVector Was = Loc;
			const float Room = Kind == EWWAnimal::Rabbit ? 14.f : bFawn ? 24.f : bDeer ? 38.f : 34.f, High = Kind == EWWAnimal::Rabbit ? 34.f : bFawn ? 95.f : bDeer ? 150.f : 100.f;
			auto Free = [&](const FVector& From, const FVector2D& P, double& Z, bool bWay) // the whole of it, not only its feet
			{
				FHitResult Hit;
				const float Shin = Kind == EWWAnimal::Rabbit ? 12.f : 24.f; // what lies low across the way: a belt, a pipe, a sill
				auto Crossed = [&] { return GetWorld()->LineTraceSingleByChannel(Hit, From + FVector(0, 0, Shin), FVector(P.X, P.Y, Z + Shin), ECC_Pawn, Params) && Hit.GetActor() && !Hit.GetActor()->GetClass()->GetName().Contains(TEXT("Landscape")); };
				if (bWay) return !Crossed();
				if (!Open(FVector(P.X, P.Y, Z), Hit)) return false;
				Z = Hit.ImpactPoint.Z;
				const FVector Foot = Hit.ImpactPoint;
				if (Crossed()) return false;
				const float Lift = Room * (Rage > 0.f ? 1.3f : 1.f), // a slope does not touch its flanks
					 Half = FMath::Max(Room, (High - Lift) * .5f);
				return !GetWorld()->OverlapBlockingTestByChannel(Foot + FVector(0, 0, Lift + Half), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Room, Half), Params);
			};
			static uint64 Frame = 0; static int32 Asks = 0; // all of them together: so many places in a frame
			if (Frame != GFrameCounter) { Frame = GFrameCounter; Asks = 48; }
			int32 Mine = FMath::Clamp(Asks, 0, 24);
			const int32 Had = Mine;
			const float Wish = Guide.Lead(Loc, float(GetActorRotation().Yaw), Rage > 0.f && Foe ? Foe->GetActorLocation() : Goal /* what stands behind the man is no obstacle on the way to him */, Pace, Dt, bDriven, Kind == EWWAnimal::Rabbit ? 60.f : 100.f, Mine, Free);
			Asks -= Had - Mine;
			if (Guide.bLost)
			{
				if (!bDriven) { Goal = Loc; bThirst = false; Guide.Drop(); return Settle(Dt, D); } // it thinks of another place
				Swerve = FMath::Abs(Swerve) < 20.f ? Veer * 80.f : FMath::Clamp(Swerve * -1.4f, -160.f, 160.f); // a cliff, water or a wall behind it: off to a side, then to the other
				if (bStalk) Veer = -Veer; // round him the other way
				else if (Rage <= 0.f) Goal = Loc + (Goal - Loc).GetSafeNormal2D().RotateAngleAxis(Swerve, FVector::UpVector) * 1100.f;
			}
			// It turns as something with weight, and slows for a bend. A charge keeps its own measure: it can be sidestepped.
			const float Aside = FMath::FindDeltaAngleDegrees(float(GetActorRotation().Yaw), Wish);
			const float Gain = bFleeing ? D.Flee * 2.2f : FMath::Max(Haste, D.Walk) * 1.6f;
			const float Pull = Guide.bHold ? 0.f : Guide.Safe(bFleeing ? Bolt : FMath::Min(FMath::Max(Haste, D.Walk), To.Size() + 40.f), Gain);
			FWWGuide::Turn(Aside, Dt, Pull, Gain, Kind == EWWAnimal::Rabbit ? 2600.f : Kind == EWWAnimal::Wolf ? 1700.f : Kind == EWWAnimal::Boar ? 1300.f : 1500.f,
				Rage > 0.f ? 105.f : !bFleeing ? 120.f : Kind == EWWAnimal::Rabbit ? 400.f : Kind == EWWAnimal::Wolf ? 260.f : 230.f, Spin, Pace);
			const float Yaw = GetActorRotation().Yaw + Spin * Dt;
			const float Stride = Pace * Dt;
			float Course = Yaw;
			bool bFree = false;
			FHitResult Ground; // keeps its feet on the terrain
			for (const float Off : { 0.f, 40.f, -40.f, 80.f, -80.f })
			{
				Course = Yaw + Off * Veer;
				const FVector Dir = FRotator(0, Course, 0).Vector();
				FHitResult Ahead;
				if (!Open(Was + Dir * FMath::Max(Stride, 60.f), Ahead)) continue;
				Loc = Was + Dir * Stride;
				if (!Open(Loc, Ground)) Ground = Ahead; // it stood in the thing already: out of it
				if (Off < 0.f) Veer = -Veer;             // and on round it on that side
				bFree = true;
				break;
			}
			if (bFree)
			{
				Loc.Z = Ground.ImpactPoint.Z;
				// The body lies along the slope it stands on.
				float Head = Yaw + FMath::FindDeltaAngleDegrees(Yaw, Course) * FMath::Min(1.f, 7.f * Dt);
				FRotator Lie = FMath::RInterpTo(GetActorRotation(), FRotationMatrix::MakeFromZX(Ground.ImpactNormal, FRotator(0, Head, 0).Vector()).Rotator(), Dt, 5.f);
				Lie.Yaw = Head;
				SetActorLocationAndRotation(Loc, Lie);
			}
			else
			{
				Loc = Was;
				Pace *= FMath::Max(0.f, 1.f - 4.f * Dt); // held fast for this moment: it goes on turning, and the guide looks for the way
				SetActorRotation(FRotator(0, Yaw, 0));
			}
		}
	}
	Settle(Dt, D);
}

void AWWAnimal::Settle(float Dt, const FWWAnimalDef& D)
{
	const FVector Loc = GetActorLocation();
	// Animation follows what the animal is seen to do, on every machine: walk, trot and run keep pace with the ground
	// covered, and after a stop it stands, looks around or grazes.
	if (bWild) // far ones think five times a second
	{
		const APawn* Near = GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr;
		SetActorTickInterval(Near && FVector::DistSquared2D(Near->GetActorLocation(), Loc) > 9000.f * 9000.f ? .2f : 0.f);
	}
	const float Speed = Dt > 0.f ? FVector::Dist2D(GetActorLocation(), Last) / Dt : 0.f;
	Last = GetActorLocation();
	// One that turns on the spot steps round, as far as its feet are from its middle; and one that runs through a bend leans into it.
	const float Facing = GetActorRotation().Yaw, Round = Dt > 0.f ? FMath::FindDeltaAngleDegrees(Faced, Facing) / Dt : 0.f;
	Faced = Facing;
	const float Step = FMath::Max(Speed, FMath::Abs(Round) > 12.f ? FMath::DegreesToRadians(FMath::Min(FMath::Abs(Round), 260.f)) * D.Girth * .6f : 0.f);
	Still = Step > 15.f ? 0.f : Still + Dt;
	Going = FMath::FInterpTo(Going, Step, Dt, 10.f);
	Lean = FMath::FInterpTo(Lean, FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan(Speed * FMath::DegreesToRadians(Round) / 980.f)) * .4f, -11.f, 11.f), Dt, 6.f);
	Body->SetRelativeRotation((FRotator(0, 0, Lean).Quaternion() * FRotator(0, Drawn, 0).Quaternion()).Rotator());
	if ((Act -= Dt) > 0.f) return;
	const float Size = bFawn ? .60f : 1.f; // short legs: the same step covers less ground. Its own clips go at 64, 185 and 501 cm/s
	const float Amble = D.Stride * Size, Jog = D.Trot * Size, Dash = D.Gait * Size;
	UAnimationAsset* Move = Run;
	if (Trot) // the one it is in is kept a little beyond its bounds, or it would change to and fro. One that bolts gallops from the first leap
	{
		const bool bBolt = bFleeing && FVector::DistSquared2D(Goal, GetActorLocation()) > 450.f * 450.f;
		if (!bBolt && Going < Jog * (Playing == Run ? 1.3f : 1.6f)) Move = Walk && Going < Amble * (Playing == Walk ? 1.9f : 1.5f) ? Walk : Trot;
	}
	else if (Walk && Going < Amble * (Playing == Walk ? 2.3f : 1.9f)) Move = Walk;
	UAnimationAsset* Want = Still < 0.25f ? Move : Rests.Contains(Playing) ? Playing.Get() : Rests[FMath::RandHelper(Rests.Num())].Get();
	if (Want && Want != Playing)
	{
		// From one gait to another it goes on with the same foot: every one of them begins as the left hind foot comes down.
		const bool bOn = Playing && (Playing == Walk || Playing == Trot || Playing == Run) && Want == Move;
		const float Part = bOn && Playing->GetPlayLength() > 0.f ? Body->GetPosition() / Playing->GetPlayLength() : 0.f;
		Play(Want, true, bOn ? .22f : Want == Move ? (bFleeing ? .14f : .25f) : .4f);
		if (bOn) Body->SetPosition(Part * Want->GetPlayLength(), false);
	}
	const float Own = Playing == Walk ? Amble : Playing == Trot ? Jog : Playing == Run ? Dash : 0.f;
	Body->SetPlayRate(!Playing || Own <= 0.f ? 1.f : FMath::Clamp(Going / Own, Playing == Run ? .45f : .5f, Playing == Walk ? 2.3f : 1.8f));
}
