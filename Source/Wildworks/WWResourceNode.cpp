#include "WWResourceNode.h"
#include "UObject/Package.h"
#include "EngineUtils.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMeshSocket.h"
#include "WWInventoryComponent.h"
#include "WWCharacter.h"
#include "GenesisSession.h"
#include "WWSound.h"
#include "WWIsland.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Components/DynamicMeshComponent.h"
#include "DynamicMesh/DynamicMesh3.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "DynamicMesh/MeshNormals.h"
#include "PhysicsEngine/BodyInstance.h"
#include "Components/StaticMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

static constexpr int32 GSides = 64; // rays round the trunk

TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count);

void WWNearMask(UStaticMeshComponent* C, bool bOnlyNear)
{
	const FString Of = C && C->GetStaticMesh() ? C->GetStaticMesh()->GetPathName() : FString();
	if (!Of.StartsWith(TEXT("/Game/Genesis/Found/GX_")) && !Of.StartsWith(TEXT("/Game/Genesis/Found/Limbs/"))) return;
	const auto* Near = FindFProperty<FFloatProperty>(C->GetClass(), TEXT("NanitePixelProgrammableDistance")); // by name: the engine has no setter for it
	if (!Near) return;
	Near->SetPropertyValue_InContainer(C, bOnlyNear ? 300.f : 0.f); // 0: no limit
	C->MarkRenderStateDirty();
}

AWWResourceNode::AWWResourceNode()
{
	bReplicates = true;
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false; // only ticks while shaking or falling
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Mesh->SetMobility(EComponentMobility::Movable); // it shudders, topples and swaps to a stump
	Trunk = CreateDefaultSubobject<UCapsuleComponent>("Trunk");
	Trunk->SetupAttachment(Mesh);
	Trunk->SetCollisionProfileName("BlockAll");
}

void AWWResourceNode::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	// A tree says how thick its trunk is and where it stands (the Trunk socket, Tools/tree_sockets.py); the blade and the
	// player meet that, not a guess.
	FVector Axis = FVector::ZeroVector;
	if (const UStaticMeshSocket* Told = TrunkRadius > 0.f && Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->FindSocket("Trunk") : nullptr)
	{
		TrunkRadius = Told->RelativeScale.X;
		Axis = FVector(Told->RelativeLocation.X, Told->RelativeLocation.Y, 0);
	}
	Trunk->SetCapsuleSize(FMath::Max(TrunkRadius, 1.f), 200.f);
	// Standing trunks are a kind of their own, so a falling one can pass them (Release): as thin posts four metres tall
	// they caught it across their tops and it lay rocking five metres up. Players, tools and builders meet them as before.
	Trunk->SetCollisionObjectType(ECC_Destructible);
	Trunk->SetRelativeLocation(Axis + FVector(0, 0, 200));
	Trunk->SetCollisionEnabled(TrunkRadius > 0.f ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	if (TrunkRadius > 0.f) Mesh->SetCollisionObjectType(ECC_Destructible); // the broad trees have posts of their own along the trunk and its limbs (Tools/tree_sockets.py)
}

void AWWResourceNode::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AWWResourceNode, bSpent);
	DOREPLIFETIME(AWWResourceNode, FallYaw);
}

// How the rocks come apart: written by Art/blender/rubble.py.
struct FWWBroken { const TCHAR* Of; const TCHAR* Kind; bool bSoft; uint32 Foot; TArray<uint32> Touch; };
static const TArray<FWWBroken>& WWBroken()
{
	static const TArray<FWWBroken> List = {
#include "WWRubble.inl"
	};
	return List;
}
static const FWWBroken* BrokenOf(const UStaticMesh* Look)
{
	return Look ? WWBroken().FindByPredicate([Look](const FWWBroken& B) { return Look->GetName() == B.Of; }) : nullptr;
}

void AWWResourceNode::BeginPlay()
{
	Super::BeginPlay();
	FullMesh = Mesh->GetStaticMesh();
	WWNearMask(Mesh, true);
	RestRotation = GetActorRotation();
	RestLocation = GetActorLocation(); RestScale = GetActorScale3D();
	// A trunk takes as many blows as it is thick: four for a thin one, six for a common fir, eight for a stout one, over twenty for an old giant of
	// two metres. The wood it gives goes with them (Hit). A cut from an older save keeps its blows and is as deep as they make it now (Wound).
	if (RequiredTool == EWWTool::Axe && TrunkRadius > 0.f)
		Hits = FMath::RoundToInt32(FMath::GetMappedRangeValueClamped(FVector2f(14.f, 40.f), FVector2f(4.f, 8.f), float(TrunkRadius * RestScale.X)));
	// What stands at the height of the chest counts: on a giant that is the flare of the model's foot, half as thick again.
	if (RequiredTool == EWWTool::Axe && !bSpent && TrunkRadius * RestScale.X > 40.f)
	{
		FWWCut Chest;
		Chest.At = FLinearColor(Trunk->GetRelativeLocation().X, Trunk->GetRelativeLocation().Y, 140.f / FMath::Max(float(RestScale.Z), .01f), TrunkRadius);
		MeasureCut(Chest);
		Hits = FMath::Max(Hits, FMath::Clamp(FMath::RoundToInt32(6.f * FMath::Pow(Chest.At.A * RestScale.X / 34.f, 1.25f)), 8, 26));
		Trunk->SetCapsuleRadius(FMath::Max(TrunkRadius, Chest.At.A * .92f)); // nobody walks into the wood
	}
	HitsLeft = Hits;
	// Made by Tools/chop_audio.py. A set that is missing is silent, not an error.
	HitSounds = RequiredTool == EWWTool::Axe ? WWLoadSounds(TEXT("chop_hit"), 20) : Item == "Clay" ? WWLoadSounds(TEXT("nox_mud_jump"), 5) : Item == "Sand" ? WWLoadSounds(TEXT("nox_sand_jump"), 8) : WWLoadSounds(TEXT("pick_stone"), 7);
	if (HitSounds.IsEmpty() && RequiredTool != EWWTool::Axe && Item != "Clay" && Item != "Sand") HitSounds = WWLoadSounds(TEXT("impact_mining"), 5);
	BarkSounds = WWLoadSounds(TEXT("chop_bark"), 4);
	CrackSounds = WWLoadSounds(TEXT("chop_crack"), 4);
	BranchSounds = WWLoadSounds(TEXT("chop_branch"), 6);
	FallSounds = WWLoadSounds(TEXT("chop_thud"), 5);
	LeafSounds = WWLoadSounds(TEXT("nox_brush"), 9);
	SplashSounds = WWLoadSounds(TEXT("splash_big"), 2);
	if (SplashSounds.IsEmpty()) SplashSounds = WWLoadSounds(TEXT("nox_water_jump"), 8);
	RushSounds = WWLoadSounds(TEXT("chop_rush"), 3);
	if (RequiredTool == EWWTool::Pickaxe) // now, not at the first blow, which would wait for them
	{
		const FWWBroken* Plan = BrokenOf(FullMesh);
		const FWWBroken* Any = Plan ? Plan : WWBroken().FindByPredicate([](const FWWBroken& B) { return FCString::Strcmp(B.Kind, TEXT("Stone")) == 0; });
		for (int32 K = 0; Any && K < Any->Touch.Num(); K++)
			if (auto* Shape = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Genesis/Rubble/GX_Rubble%s_%02d.GX_Rubble%s_%02d"), Any->Kind, K, Any->Kind, K), nullptr, LOAD_NoWarn | LOAD_Quiet)) Bits.Add(Shape);
		if (Any && Bits.Num() != Any->Touch.Num()) { Bits.Reset(); UE_LOG(LogTemp, Warning, TEXT("GENESIS %s: its pieces are not there, run Tools/rubble_import.py"), Any->Of); }
	}
	Root();
	if (bSpent) ShowSpent(); // felled before it began (StayFelled)
}

// A tree does not stand on the ground like a post. One of three feet of roots (Art/blender/roots.py), as wide as the trunk is
// felt to be a hand above the soil, in the trunk's own bark, laid on the slope.
void AWWResourceNode::Root()
{
	UStaticMesh* Tree = Mesh->GetStaticMesh();
	if (RequiredTool != EWWTool::Axe || TrunkRadius <= 0.f || !Tree || Feet) return;
	int32 Skin = INDEX_NONE;
	for (int32 I = 0; I < Mesh->GetNumMaterials(); I++)
		if (const UMaterialInterface* M = Mesh->GetMaterial(I); M && M->GetName().Contains(TEXT("trunk"))) { Skin = I; break; }
	if (Skin == INDEX_NONE) return; // another kind of tree, with a foot of its own
	const int32 Kind = FMath::Abs(FMath::RoundToInt32(RestLocation.X) + FMath::RoundToInt32(RestLocation.Y)) % 3;
	UStaticMesh* Shape = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Props/fir_roots/Roots_%d.Roots_%d"), Kind, Kind));
	if (!Shape) return;
	const FTransform Stands = GetActorTransform();
	FVector Base = Stands.TransformPosition(FVector(Trunk->GetRelativeLocation().X, Trunk->GetRelativeLocation().Y, 0));
	FHitResult Soil;
	if (!GetWorld()->LineTraceSingleByChannel(Soil, Base + FVector(0, 0, 220), Base - FVector(0, 0, 250), ECC_WorldStatic, FCollisionQueryParams(NAME_None, false, this))) return;
	Base.Z = Soil.ImpactPoint.Z;
	FWWCut Low;
	const float Up = float(Base.Z + 22. - RestLocation.Z) / FMath::Max(float(RestScale.Z), .01f);
	Low.At = FLinearColor(Trunk->GetRelativeLocation().X, Trunk->GetRelativeLocation().Y, Up, TrunkRadius);
	MeasureCut(Low);
	const FVector Middle = Stands.TransformPosition(FVector(Low.At.R, Low.At.G, Up));
	float Wide = FMath::Clamp(Low.At.A, TrunkRadius * .9f, TrunkRadius * 1.9f) * RestScale.X;
	// An old giant's scanned foot swells by itself. The common roots grown to its size stood round it like a sawn stump, so it has lower ones.
	bool bLow = false;
	if (Wide > 62.f)
		if (UStaticMesh* Old = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Props/fir_roots/Roots_%d.Roots_%d"), Kind + 3, Kind + 3))) { Shape = Old; bLow = true; }
	Feet = NewObject<UStaticMeshComponent>(this);
	Feet->SetStaticMesh(Shape);
	Feet->SetMaterial(0, Mesh->GetMaterial(Skin));
	Feet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Feet->SetUsingAbsoluteLocation(true); Feet->SetUsingAbsoluteRotation(true); Feet->SetUsingAbsoluteScale(true);
	Feet->SetupAttachment(Mesh);
	Feet->SetCullDistance(9000);
	Feet->RegisterComponent();
	// The lie of the ground as far as the roots reach, not only under the trunk: on a slope that falls away they hung in the air. What still
	// stands above it on the hollow side goes a little deeper.
	const double Reach = Wide * 3.4;
	double Ring[8], EastUp = 0, SouthUp = 0, Hang = 0;
	for (int32 I = 0; I < 8; I++)
	{
		const FVector Out = FRotator(0, 45.f * I, 0).Vector() * Reach, P(Middle.X + Out.X, Middle.Y + Out.Y, Base.Z);
		FHitResult There;
		const bool Found = GetWorld()->LineTraceSingleByChannel(There, P + FVector(0, 0, Reach), P - FVector(0, 0, Reach * 1.2), ECC_WorldStatic, FCollisionQueryParams(NAME_None, false, this)) && !There.bStartPenetrating;
		Ring[I] = Found ? There.ImpactPoint.Z - Base.Z : Out | FVector(-Soil.ImpactNormal.X, -Soil.ImpactNormal.Y, 0) / FMath::Max(double(Soil.ImpactNormal.Z), .3);
		EastUp += Ring[I] * Out.X; SouthUp += Ring[I] * Out.Y;
	}
	EastUp /= 4 * Reach * Reach; SouthUp /= 4 * Reach * Reach; // eight evenly round: the sum of the squares is four times the square of the reach
	for (int32 I = 0; I < 8; I++) {const FVector Out = FRotator(0, 45.f * I, 0).Vector() * Reach; Hang = FMath::Max(Hang, Out.X * EastUp + Out.Y * SouthUp - Ring[I]);}
	// The skirt of the common ones is one and a half times as high as the trunk is wide from its middle. On an old giant that was two metres: the
	// axe cut the trunk inside it and nothing was to be seen. It ends at the knee, 70 cm up, however thick the tree.
	const double High = bLow ? double(Wide) : FMath::Min(double(Wide), 45.);
	Base.Z -= FMath::Clamp(Hang - High * .3, 0., High * .6); // their underside reaches that far into the soil by itself
	const FVector Slope = FVector(-EastUp, -SouthUp, 1).GetSafeNormal();
	// The skirt has to come out of the bark at its top. Made to the width of the foot alone it stood off a trunk that tapers fast or leans,
	// like a collar with a black gap behind it: the trunk is felt at that height too, and the skirt made to fit inside it.
	if (!bLow)
	{
		const FVector Rim = FVector(Middle.X, Middle.Y, Base.Z) + Slope * (46.5 * High / 30.), In = Stands.InverseTransformPosition(Rim);
		FWWCut Top;
		Top.At = FLinearColor(In.X, In.Y, In.Z, Low.At.A);
		MeasureCut(Top);
		const double Off = FVector::Dist2D(Stands.TransformPosition(FVector(Top.At.R, Top.At.G, Top.At.B)), Rim);
		TArray<float> Thin(Top.Around.GetData() + GSides, GSides); // the trunk's outline there; its hollows count, not its bumps
		Thin.Sort();
		Wide = FMath::Clamp(float((Thin[GSides / 5] * RestScale.X - Off) * .96 / .84), Wide * .55f, Wide); // .84: the skirt's own top (Art/blender/roots.py, flare)
	}
	Feet->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZX(Slope, FRotator(0, RestRotation.Yaw + 40.f * Kind, 0).Vector()).ToQuat(), FVector(Middle.X, Middle.Y, Base.Z), FVector(Wide, Wide, High) / 30.));
}

bool AWWResourceNode::Hit(UWWInventoryComponent* Harvester, EWWTool Tool, FVector From, FVector At, FVector Flat)
{
	if (!HasAuthority() || !Harvester || bSpent || Tool != RequiredTool) return false;
	MulticastStruck(At, From, Flat);
	const int32 Before = HitsLeft;
	HitsLeft = Cuts.IsEmpty() ? HitsLeft - 1 : Left(); // it is not the count that fells it but the wood that is gone
	// A tree holds so much wood and no more, however the blows are spread, and it gives none of it before it is down: chopped here and there it
	// filled the pack and stood on.
	const int32 All = YieldPerHit * Hits;
	Gave = RequiredTool != EWWTool::Axe ? YieldPerHit : HitsLeft <= 0 ? FMath::Max(All - Paid, 0) : 0;
	Paid += Gave;
	if (Gave > 0) Harvester->Add(Item, Gave);
	if (RequiredTool == EWWTool::Pickaxe) Wear(At);
	// A thick trunk answers on the way: softly at half and at three quarters.
	if (RequiredTool == EWWTool::Axe && Hits > 10 && HitsLeft > 1)
		for (int32 Mark : { Hits / 2, Hits / 4 }) if (Before > Mark && HitsLeft <= Mark) { Say(CrackSounds, GetActorLocation() + FVector(0, 0, 150), .22f, .85f, true); break; }
	// The last blow may make another cut the deepest: then it is settled anew.
	if (HitsLeft <= 1 && FallSeconds > 0.f && (Lean <= 0.f || (!Cuts.IsEmpty() && Main() != Settled)))
	{
		// Which way it will go is settled when the cut is nearly through, by the wood that is gone: it goes over on the side
		// the mouth of the deepest cut is on, pulled a little by the other cuts and by the slope it stands on.
		// Whatever stands in the way is the physics' business.
		FVector Way = FVector::ZeroVector;
		Settled = Cuts.IsEmpty() ? INDEX_NONE : Main();
		for (int32 I = 0; I < Cuts.Num(); I++)
			Way += GetActorTransform().TransformVectorNoScale(FVector(Cuts[I].Way.R, Cuts[I].Way.G, 0)).GetSafeNormal2D()
				* (I == Settled ? 1.f : .3f * FMath::Square(Cuts[I].Way.B * Cuts[Settled].At.A / FMath::Max(Cuts[Settled].Way.B * Cuts[I].At.A, .01f)));
		Way = Way.IsNearlyZero(.05) ? (GetActorLocation() - From).GetSafeNormal2D() : Way.GetSafeNormal2D();
		FHitResult Floor;
		if (GetWorld()->LineTraceSingleByChannel(Floor, GetActorLocation() + FVector(0, 0, 150), GetActorLocation() - FVector(0, 0, 300), ECC_WorldStatic, FCollisionQueryParams(NAME_None, false, this)))
			Way += FVector(Floor.ImpactNormal.X, Floor.ImpactNormal.Y, 0) * .5f;
		Way += FRotator(0, FRandomStream(FMath::RoundToInt32(RestLocation.X * 7 + RestLocation.Y * 13)).FRandRange(0.f, 360.f), 0).Vector() * .06f; // chance, but the same on a friend's screen
		FallYaw = Way.GetSafeNormal2D().Rotation().Yaw;
		// A tree goes down where there is room for it: of the ways near the one it wants, the first with no trunk standing
		// in it. Sent into a neighbour it hung on that trunk and rocked there for half a minute.
		const float Tall = Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetBounds().BoxExtent.Z * 2.f * GetActorScale3D().Z : 0.f;
		auto Clear = [this, Tall](float Yaw)
		{
			const FVector2D Dir(FRotator(0, Yaw, 0).Vector()), Foot(GetActorLocation());
			for (TActorIterator<AWWResourceNode> N(GetWorld()); N; ++N)
			{
				if (*N == this || N->bSpent || N->TrunkRadius <= 0.f) continue;
				const FVector2D To = FVector2D(N->GetActorLocation()) - Foot;
				const float Along = To | Dir;
				if (Along > 0.f && Along < Tall && FMath::Abs(To ^ Dir) < 110.f) return false;
			}
			return true;
		};
		for (float Off : { 0.f, 12.f, -12.f, 24.f, -24.f, 36.f, -36.f }) // no further: it must go where it was cut to
		{
			if (!Clear(FallYaw + Off)) continue;
			if (Off != 0.f) UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree turns %.0f degrees to fall clear of its neighbours"), Off);
			FallYaw += Off;
			break;
		}
		if (Settled != INDEX_NONE) // whatever pulls at it, it goes where it was cut to
		{
			const float Mouth = GetActorTransform().TransformVectorNoScale(FVector(Cuts[Settled].Way.R, Cuts[Settled].Way.G, 0)).Rotation().Yaw;
			FallYaw = Mouth + FMath::Clamp(FRotator::NormalizeAxis(FallYaw - Mouth), -38.f, 38.f);
		}
		if (!Cuts.IsEmpty())
			UE_LOG(LogTemp, Display, TEXT("GENESIS tree will go %.0f, its deepest cut looks %.0f, %d cuts, %d blows"), FRotator::NormalizeAxis(FallYaw), GetActorTransform().TransformVectorNoScale(FVector(Cuts[Main()].Way.R, Cuts[Main()].Way.G, 0)).Rotation().Yaw, Cuts.Num(), Hits - HitsLeft);
		if (HitsLeft == 1)
		{
			Lean = 1.f; Say(CrackSounds, GetActorLocation() + FVector(0, 0, 150), .45f, 1.25f, true); // one blow from going: it hangs and creaks
			// It comes down on the side it was cut on, which is where the one with the axe stands.
			if (const auto* Man = Cast<AWWCharacter>(Harvester->GetOwner()); Man && Man->Genesis && FMath::Abs(FRotator::NormalizeAxis((From - GetActorLocation()).Rotation().Yaw - FallYaw)) < 40.f) Man->Genesis->Danger("Tree", true);
		}
	}
	if (HitsLeft <= 0)
	{
		bSpent = true;
		OnRep_Spent();
		if (FTimerHandle T; RegrowSeconds > 0.f) GetWorldTimerManager().SetTimer(T, this, &AWWResourceNode::Regrow, RegrowSeconds);
	}
	return true;
}

// A blow takes the rock apart where it lands. It stays as large as it was: the pieces at that place come off and fall, those that nothing holds any more
// come after them, the ones beside them part a little, and the last blow lets the rest go. What lies about sinks away after a while.
void AWWResourceNode::Wear(FVector At)
{
	const FBoxSphereBounds Rock = Mesh->Bounds;
	const FVector Heart = Rock.Origin;
	const bool bLast = HitsLeft <= 0;
	if (auto* Game = Watcher()) Game->Unseat(Heart, float(Rock.BoxExtent.Size2D()) + 40.f, .3f);
	if (Bits.IsEmpty() || !FullMesh) return; // not brought in yet: it keeps its size and is gone at the last blow
	const FWWBroken* Plan = BrokenOf(FullMesh);
	const bool bSoft = Plan && Plan->bSoft;
	if (At.IsZero()) At = Heart + FVector(0, 0, Rock.BoxExtent.Z);
	const FVector Front = (At - Heart).GetSafeNormal2D(); // the side it is worked from
	const float Across = float(FMath::Min(Rock.BoxExtent.X, Rock.BoxExtent.Y));
	const int32 Count = Bits.Num();
	TArray<int32> Out;
	if (Plan)
	{
		if (Shards.IsEmpty())
		{
			for (UStaticMesh* Shape : Bits)
			{
				auto* Part = NewObject<UStaticMeshComponent>(this);
				Part->SetStaticMesh(Shape);
				Part->SetupAttachment(Mesh);
				Part->SetCollisionProfileName(TEXT("BlockAll"));
				Part->SetCollisionObjectType(ECC_Destructible); // so that a piece on its way out can pass the ones that stand (Loosen)
				Part->RegisterComponent();
				Shards.Add(Part);
			}
			Mesh->SetVisibility(false);
			Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		TArray<int32> Stand;
		for (int32 K = 0; K < Count; K++) if (Shards[K]) Stand.Add(K);
		auto Middle = [&](int32 K) { return Shards[K]->Bounds.Origin; };
		auto Meet = [&](int32 A, int32 B) { return ((Plan->Touch[A] >> B) & 1u) != 0; };
		if (bLast) Out = Stand;
		else if (Stand.Num() > HitsLeft)
		{
			int32 First = INDEX_NONE; double Nearest = 1e18;
			for (int32 K : Stand)
			{
				FVector There;
				const double Gap = Shards[K]->GetClosestPointOnCollision(At, There), Far = FVector::Dist(Middle(K), At), Off = (Gap < 0 ? Far : Gap) + .05 * Far;
				if (Off < Nearest) { Nearest = Off; First = K; }
			}
			Out.Add(First);
			// About two fifths are kept for the last blow, and there is always something left to strike.
			const int32 Kept = FMath::Max(1, FMath::RoundToInt32(.38f * Count));
			const int32 Want = FMath::Clamp(FMath::RoundToInt32(float(Stand.Num() - Kept) / HitsLeft), 1, Stand.Num() - HitsLeft);
			while (Out.Num() < Want)
			{
				int32 Next = INDEX_NONE; double Least = 1e18;
				for (int32 K : Stand)
				{
					if (Out.Contains(K) || !Out.ContainsByPredicate([&](int32 J) { return Meet(K, J); })) continue;
					const double Cost = FVector::Dist(Middle(K), At) - .3 * (Middle(K).Z - Heart.Z);
					if (Cost < Least) { Least = Cost; Next = K; }
				}
				if (Next == INDEX_NONE) break;
				Out.Add(Next);
			}
			// Nothing hangs in the air: what no longer reaches the ground through its neighbours comes down too.
			TArray<int32> Firm;
			for (int32 K : Stand) if (!Out.Contains(K) && ((Plan->Foot >> K) & 1u)) Firm.Add(K);
			for (int32 I = 0; I < Firm.Num(); I++) for (int32 K : Stand) if (!Out.Contains(K) && !Firm.Contains(K) && Meet(Firm[I], K)) Firm.Add(K);
			if (Firm.Num() >= HitsLeft) for (int32 K : Stand) if (!Firm.Contains(K)) Out.AddUnique(K);
		}
		for (int32 K : Out) Rouse(Shards[K]->Bounds.GetBox()); // what lies on it from an earlier blow
		for (int32 K : Out)
		{
			auto* Part = Shards[K].Get();
			Shards[K] = nullptr;
			const FVector Its = Part->Bounds.Origin, Size = Part->Bounds.BoxExtent;
			if (bSoft) // clay and sand do not split: they come away in lumps
			{
				Part->DestroyComponent();
				for (int32 I = 0; I < 2; I++)
					if (auto* Lump = Crumb(Its + FMath::VRand() * Size * .4, float(RestScale.X) * FMath::FRandRange(.34f, .55f), I == 0))
						Loosen(Lump, Front * FMath::FRandRange(15.f, 45.f), bLast ? 110.f : 45.f, true, false);
				continue;
			}
			const FVector Way = (Its - Heart).GetSafeNormal2D() * .7 + Front * .5;
			Loosen(Part, Way * FMath::FRandRange(.8f, 1.2f) * (bLast ? 30.f : 60.f), bLast ? 120.f : 60.f, false, true); // it slides out and falls by its weight: no pick throws a block of stone
		}
		// The rock is cracked round the place.
		for (UStaticMeshComponent* Part : Shards)
			if (Part)
				if (const float Close = 1.f - float(FVector::Dist(Part->Bounds.Origin, At)) / FMath::Max(Across * 1.3f, 1.f); Close > 0.f)
					Part->AddWorldOffset((Part->Bounds.Origin - Heart).GetSafeNormal() * (.8f * Close), false, nullptr, ETeleportType::TeleportPhysics); // as a push it kicked what leans on it
	}
	else if (bLast) // a boulder of the map, which was never cut: pieces of its size stand in for it
	{
		FBox Made(ForceInit);
		for (const UStaticMesh* Shape : Bits) Made += Shape->GetBoundingBox();
		const double Size = FMath::Min(Rock.BoxExtent.X / FMath::Max(Made.GetExtent().X, 1.), FMath::Min(Rock.BoxExtent.Y / FMath::Max(Made.GetExtent().Y, 1.), Rock.BoxExtent.Z / FMath::Max(Made.GetExtent().Z, 1.)));
		for (UStaticMesh* Shape : Bits)
		{
			const FVector Its = Heart + (Shape->GetBounds().Origin - Made.GetCenter()) * Size;
			if (auto* Part = Crumb(Its, float(Size), true, Shape)) Loosen(Part, (Its - Heart).GetSafeNormal2D() * FMath::FRandRange(20.f, 40.f), 120.f, false, true);
		}
	}
	// And the small stuff.
	if (!bSoft)
		for (int32 I = 0; I < (bLast ? 7 : 4); I++)
			if (auto* Chip = Crumb(At + Front * 6 + FMath::VRand() * 7, float(RestScale.X) * FMath::FRandRange(.13f, .32f), true))
				Loosen(Chip, (Front * FMath::FRandRange(.4f, 1.2f) + FMath::VRand() * .4f + FVector(0, 0, .5)) * 120, 40.f, false, false);
	if (bLast) WWPuff(this, Heart, FLinearColor(.2f, .185f, .165f, .2f), 1.f, 4);
	// A moment later it is heard on the ground.
	FTimerHandle T;
	GetWorldTimerManager().SetTimer(T, FTimerDelegate::CreateWeakLambda(this, [this, Heart, bLast] { Say(HitSounds, Heart, bLast ? .8f : .4f, bLast ? .55f : .7f); }), .38f, false);
}

// A piece of the rock's own stone, as small as is asked for, with its middle at At. bFresh: broken on every side.
UStaticMeshComponent* AWWResourceNode::Crumb(FVector At, float Size, bool bFresh, UStaticMesh* Shape)
{
	const FQuat Turn = Shape ? FQuat::Identity : FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), 0).Quaternion();
	if (!Shape && !Bits.IsEmpty()) Shape = Bits[FMath::RandHelper(Bits.Num())];
	if (!Shape) return nullptr;
	auto* Part = NewObject<UStaticMeshComponent>(this);
	Part->SetStaticMesh(Shape);
	if (bFresh)
		for (int32 I = 0; I < Part->GetNumMaterials(); I++)
			if (auto* Inside = Part->GetMaterial(I); Inside && Inside->GetName().StartsWith(TEXT("M_Break")))
			{
				for (int32 J = 0; J < Part->GetNumMaterials(); J++) Part->SetMaterial(J, Inside);
				break;
			}
	Part->SetWorldTransform(FTransform(Turn, At - Turn.RotateVector(Shape->GetBounds().Origin * Size), FVector(Size)));
	Part->SetCollisionProfileName(TEXT("BlockAll"));
	Part->RegisterComponent();
	return Part;
}

// It is a body of its own now: it falls by its weight, rolls and comes to rest. bPiece: a part of the rock as it stood, no chip that was not there before.
// The pieces fit into each other and their bodies are hulls round them, so the bodies of neighbours reach into one another: 11 cm on the average of
// the copper, up to 23 (measured on Art/genesis/rubble). Up to 0.9.8 b16 the engine pushed such a pair apart at 60 cm a second, and half a second
// after the blow the standing rock pushed everything out that still reached into it: that is what flew off by itself. Now none of them ever pushes
// (a depenetration speed of nought: what overlaps at the beginning is let be, and only goes no deeper), and the rock is not met before it is left.
void AWWResourceNode::Loosen(UStaticMeshComponent* Bit, const FVector& Flow, float Life, bool bSoft, bool bPiece)
{
	Bit->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
	const FBoxSphereBounds Box = Bit->Bounds;
	auto& One = Rubble.AddDefaulted_GetRef();
	One.Bit = Bit; One.Life = Life * FMath::FRandRange(.85f, 1.15f); One.Way = FVector(Flow.X, Flow.Y, 0); One.Tall = 2.f * Box.BoxExtent.Z;
	if (!GetWorldTimerManager().IsTimerActive(RubbleClock)) GetWorldTimerManager().SetTimer(RubbleClock, this, &AWWResourceNode::Settle, 1 / 30.f, true);
	FHitResult Soil;
	double Deep = 0;
	if (GetWorld()->LineTraceSingleByChannel(Soil, Box.Origin + FVector(0, 0, Box.BoxExtent.Z + 60), Box.Origin - FVector(0, 0, 300), ECC_WorldStatic, FCollisionQueryParams(NAME_None, false, this)) && !Soil.bStartPenetrating)
		Deep = Soil.ImpactPoint.Z + 1 - (Box.Origin.Z - Box.BoxExtent.Z);
	Bit->SetCollisionProfileName(TEXT("PhysicsActor"));
	for (ECollisionChannel Free : { ECC_Pawn, ECC_Camera, ECC_Visibility, ECC_Destructible }) Bit->SetCollisionResponseToChannel(Free, ECR_Ignore); // nobody trips over it, the pick goes for the rock behind it
	Bit->SetGenerateOverlapEvents(false);
	if (Deep > FMath::Max(4., .08 * One.Tall))
	{
		if (bPiece) // the foot of the rock stands in the ground. It was lifted out of it in one jump of up to a metre; it only leans out and sinks a little
		{
			const FVector Out = One.Way.IsNearlyZero() ? GetActorForwardVector() : One.Way.GetSafeNormal();
			One.Tilt = FVector::UpVector ^ Out; One.Way = Out; One.Stood = Bit->GetComponentTransform(); One.bOut = true;
			One.Foot = Box.Origin + Out * FMath::Min(Box.BoxExtent.X, Box.BoxExtent.Y) * .6 - FVector(0, 0, Box.BoxExtent.Z);
			return;
		}
		Bit->AddWorldOffset(FVector(0, 0, FMath::Min(Deep, 120.))); // a chip is new: nobody has seen it deeper
	}
	if (!bPiece) Bit->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore); // small stuff is not squeezed between the blocks (see Settle)
	Bit->SetUseCCD(Box.BoxExtent.GetMin() < 6.); // the ground is a skin, and a small one could be through it between two frames
	Bit->SetPhysMaterialOverride(WWDull(this, bSoft ? .95f : .75f, .03f));
	if (auto* Its = Bit->GetBodyInstance()) Its->SetMaxDepenetrationVelocity(0.f);
	Bit->SetSimulatePhysics(true);
	Bit->SetMassOverrideInKg(NAME_None, float(FMath::Clamp(Box.BoxExtent.X * Box.BoxExtent.Y * Box.BoxExtent.Z * 8 * .5 * .0025, 1., 400.)));
	Bit->SetLinearDamping(.15f); Bit->SetAngularDamping(bSoft ? 2.5f : 1.4f);
	Bit->SetPhysicsMaxAngularVelocityInRadians(bPiece ? 3.f : 9.f);
	if (auto* Its = Bit->GetBodyInstance()) Its->SetMaxDepenetrationVelocity(0.f); // the body may have been made anew
	Bit->SetPhysicsLinearVelocity(Flow);
	Bit->SetPhysicsAngularVelocityInRadians((FVector::UpVector ^ Flow.GetSafeNormal2D()) * (bPiece ? FMath::FRandRange(.2f, .6f) : FMath::FRandRange(1.f, 4.f)));
}

// Does nothing of the standing rock reach into it any more?
bool AWWResourceNode::Clear(const UStaticMeshComponent* Bit) const
{
	TArray<FOverlapResult> Met;
	FComponentQueryParams Ask;
	Ask.AddIgnoredComponent(Bit);
	GetWorld()->ComponentOverlapMulti(Met, Bit, Bit->GetComponentLocation(), Bit->GetComponentQuat(), Ask, FCollisionObjectQueryParams(ECC_Destructible));
	return !Met.ContainsByPredicate([this](const FOverlapResult& M) { return M.GetActor() == this; });
}

// What lies at rest is no moving body any more, so that nothing can throw it. When what it lies on goes, it falls again.
void AWWResourceNode::Rouse(const FBox& Round)
{
	for (auto& One : Rubble)
	{
		auto* Bit = One.Bit.Get();
		if (!Bit || One.Still >= 0.f || One.Sunk >= 0.f || !Bit->Bounds.GetBox().ExpandBy(4).Intersect(Round)) continue;
		One.Still = 0.f;
		Bit->SetSimulatePhysics(true);
	}
}

void AWWResourceNode::Settle() // runs only while something lies about
{
	constexpr float Step = 1 / 30.f;
	for (int32 I = Rubble.Num() - 1; I >= 0; I--)
	{
		auto& One = Rubble[I];
		auto* Bit = One.Bit.Get();
		if (!Bit) { Rubble.RemoveAtSwap(I); continue; }
		One.Age += Step;
		if (!One.Tilt.IsZero())
		{
			constexpr float Long = .8f;
			if (One.Age - Step < Long)
			{
				const float A = FMath::Square(FMath::Min(One.Age / Long, 1.f));
				const FQuat Over(One.Tilt, FMath::DegreesToRadians(7.f * A));
				const FVector To = One.Foot + Over.RotateVector(One.Stood.GetLocation() - One.Foot) + (One.Way * .07 - FVector(0, 0, .05)) * (One.Tall * A);
				Bit->SetWorldLocationAndRotation(To, Over * One.Stood.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
			}
		}
		else if (One.Still >= 0.f && One.Sunk < 0.f)
		{
			FVector Flow = Bit->GetPhysicsLinearVelocity();
			const double Push = One.Way.Size();
			if (!One.bOut)
			{
				// Out of the rock first, sideways and down at an even pace, and only then does it meet it.
				const bool bFree = Clear(Bit);
				if (bFree || One.Age > 1.3f)
				{
					One.bOut = true;
					Bit->SetCollisionResponseToChannel(ECC_Destructible, ECR_Block);
					Bit->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
				}
				else if (Push > 1.)
				{
					const FVector Way = One.Way / Push;
					if (const double Need = FMath::Max(Push, 55.) - (Flow | Way); Need > 0.) Flow += Way * Need;
					Flow.Z = FMath::Max(Flow.Z, -60.);
				}
			}
			// Nothing here goes faster than the blow sent it, but for falling.
			const double Fast = FMath::Max(Push * 1.3, 90.), Flat = Flow.Size2D();
			if (Flat > Fast) { Flow.X *= Fast / Flat; Flow.Y *= Fast / Flat; }
			Flow.Z = FMath::Min(Flow.Z, One.Age < .4f ? 110. : 25.); // chips hop at the blow, and nothing afterwards
			if (!Flow.Equals(Bit->GetPhysicsLinearVelocity(), .5)) Bit->SetPhysicsLinearVelocity(Flow);
			One.Still = One.bOut && Flow.Size() < 5. && Bit->GetPhysicsAngularVelocityInRadians().Size() < .2 ? One.Still + Step : 0.f;
			if (One.Still > .5f) { One.Still = -1.f; Bit->SetSimulatePhysics(false); }
		}
		if (One.Age < One.Life) continue;
		const FBoxSphereBounds Box = Bit->Bounds;
		bool bGone = !Bit->WasRecentlyRendered(1.f); // nobody looks
		if (!bGone && One.Sunk < 0)
		{
			if (One.Still >= 0.f && One.Tilt.IsZero() && One.Age < One.Life + 15) continue; // it still moves
			Bit->SetSimulatePhysics(false);
			Bit->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			One.Sunk = 0.f;
			Rouse(Box.GetBox());
		}
		if (!bGone)
		{
			Bit->AddWorldOffset(FVector(0, 0, -9 * Step)); One.Sunk += 9 * Step;
			bGone = One.Sunk > Box.BoxExtent.Z * 2 + 3;
		}
		if (!bGone) continue;
		if (One.Sunk < 0.f) { One.Sunk = 0.f; Rouse(Box.GetBox()); }
		if (auto* Game = Watcher(); Game && Box.BoxExtent.GetMax() > 12) Game->Unseat(Box.Origin, float(Box.BoxExtent.Size2D()) + 10.f, .1f); // something may lie on it
		Bit->DestroyComponent();
		Rubble.RemoveAtSwap(I);
	}
	if (Rubble.IsEmpty()) GetWorldTimerManager().ClearTimer(RubbleClock);
}

void AWWResourceNode::Mend() // whole again, or gone: none of its pieces stands any more. What has fallen lies on
{
	for (UStaticMeshComponent* Part : Shards) if (Part) Part->DestroyComponent();
	Shards.Reset();
}

// One of a set, never the one heard last, a little higher or lower and louder or softer each time.
// It comes from its place and carries as far as such a thing does: bFar for what a whole tree does. On: it stays on that part and moves with it.
void AWWResourceNode::Say(const TArray<TObjectPtr<USoundBase>>& Set, FVector At, float Volume, float Pitch, bool bFar, USceneComponent* On)
{
	if (Set.IsEmpty()) return;
	static int32 Before = -1;
	int32 I = FMath::RandHelper(Set.Num());
	if (Set.Num() > 1 && I == Before) I = (I + 1 + FMath::RandHelper(Set.Num() - 1)) % Set.Num();
	Before = I;
	WWSay(this, Set[I], At, bFar ? EWWReach::Tree : EWWReach::Blow, Volume * FMath::FRandRange(.88f, 1.f), Pitch * FMath::FRandRange(.94f, 1.06f), On);
}

// Dust: soft balls that swell, drift up and thin out by themselves (M_DustPuff, Tools/mud_dust_fx.py), each born now.
// What a pick knocks off a rock, an axe off dry bark, and a falling trunk throws up from the ground.
void WWPuff(AActor* Owner, FVector At, FLinearColor Color, float Size, int32 Count, float Rise)
{
	UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* Smoke = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_DustPuff.M_DustPuff"));
	if (!Owner || !Ball || !Smoke) return;
	// Smoke goes with the wind; dust and spray hang lower and feel a third of it.
	const auto* Man = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(Owner, 0));
	const UGenesisSession* Game = Man ? Man->Genesis.Get() : nullptr;
	const FVector Drift = Game && Game->S ? Game->WindWay() * FMath::Clamp(Game->Gust, 0.f, 3.f) * (Rise > 20.f ? 34.f : 11.f) : FVector::ZeroVector;
	for (int32 I = 0; I < Count; I++)
	{
		auto* P = NewObject<UStaticMeshComponent>(Owner);
		P->SetStaticMesh(Ball);
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P->SetCastShadow(false);
		P->SetUsingAbsoluteLocation(true); P->SetUsingAbsoluteRotation(true); P->SetUsingAbsoluteScale(true);
		P->SetupAttachment(Owner->GetRootComponent());
		// It swells and travels in the material, up to three seconds of its way: with bounds of four balls a column went out as soon as its chimney left the picture.
		const float Big = Size * FMath::FRandRange(.22f, .4f);
		P->SetBoundsScale(FMath::Max(4.f, (55.f * Size + 50.f * Big + float((Drift + FVector(0, 0, Rise > 0.f ? Rise : 24.f)).Size()) * 3.f) / FMath::Max(50.f * Big, 1.f)));
		P->RegisterComponent();
		P->SetWorldLocation(At + FMath::VRand() * Size * (Rise > 0.f ? 5.f : 22.f));
		P->SetWorldScale3D(FVector(Big));
		if (auto* Skin = P->CreateDynamicMaterialInstance(0, Smoke))
		{
			Skin->SetScalarParameterValue("Born", Owner->GetWorld()->GetTimeSeconds() + I * .03f);
			Skin->SetScalarParameterValue("Life", Rise > 0.f ? FMath::FRandRange(2.6f, 3.2f) : FMath::FRandRange(1.f, 1.5f) * (Size > 1.5f ? 2.f : 1.f));
			if (Rise > 0.f) Skin->SetScalarParameterValue("Rise", Rise);
			Skin->SetScalarParameterValue("Grow", 55.f * Size);
			Skin->SetVectorParameterValue("Drift", FLinearColor(float(Drift.X), float(Drift.Y), 0.f, 0.f));
			Skin->SetVectorParameterValue("Color", Color);
		}
		FTimerHandle Gone;
		Owner->GetWorldTimerManager().SetTimer(Gone, FTimerDelegate::CreateWeakLambda(P, [P] { P->DestroyComponent(); }), 3.4f, false);
	}
}

// Thrown water: a thin sheet of spray, and drops that fly their own arcs and fall back in (GenesisRest.cpp, sort 5).
void WWSplash(AActor* Whose, FVector At, int32 Drops, float Size)
{
	WWPuff(Whose, At, FLinearColor(.78f, .85f, .88f, .16f), Size, FMath::Max(2, Drops * 2 / 3));
	const auto* Man = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(Whose, 0));
	if (Man && Man->Genesis) Man->Genesis->Shed(At, 9.f * Size, FMath::Min(Drops * 2, 36), FLinearColor(.62f, .72f, .76f, .6f), 5);
}

// Splinters: six shapes of split wood (Tools/chop_art.py), each thrown its own way, spinning, and gone in a moment.
// ponytail: thrown bodies, not a Niagara system: the project's effects are all made in code. 5.9 has an experimental editor library that
// builds systems (UNiagaraExternalEditUtilities); what of it a script can reach, Tools/niagara_probe.py tells. Swap in a system here once one is made.
void AWWResourceNode::Throw(FVector At, FVector Out, int32 Count, FLinearColor Color, float Small, float Big, float Speed, float Seconds)
{
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_Chip.M_Chip"));
	for (int32 i = 0; i < Count; ++i)
	{
		const int32 N = FMath::RandHelper(6);
		UStaticMesh* Shape = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Props/FX/Chip_%d.Chip_%d"), N, N));
		if (!Shape) continue;
		UStaticMeshComponent* Chip = NewObject<UStaticMeshComponent>(this);
		Chip->SetStaticMesh(Shape);
		if (Base)
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, Chip);
			M->SetVectorParameterValue("Color", Color * FMath::FRandRange(.75f, 1.15f));
			Chip->SetMaterial(0, M);
		}
		Chip->SetWorldLocationAndRotation(At + Out * 4 + FMath::VRand() * 5, FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f)));
		Chip->SetWorldScale3D(FVector(1, FMath::FRandRange(.6f, 1.2f), 1) * FMath::FRandRange(Small, Big));
		Chip->SetCollisionProfileName("PhysicsActor");
		Chip->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Chip->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
		Chip->SetCastShadow(false);
		Chip->RegisterComponent();
		Chip->SetSimulatePhysics(true);
		Chip->AddImpulse((Out * FMath::FRandRange(.5f, 1.3f) + FMath::VRand() * .6f + FVector(0, 0, FMath::FRandRange(.3f, 1.1f))) * Speed, NAME_None, true);
		Chip->AddAngularImpulseInDegrees(FMath::VRand() * FMath::FRandRange(300.f, 1500.f), NAME_None, true);
		FTimerHandle T;
		GetWorldTimerManager().SetTimer(T, FTimerDelegate::CreateWeakLambda(Chip, [Chip] { Chip->DestroyComponent(); }), Seconds * FMath::FRandRange(.7f, 1.f), false);
	}
}

static constexpr float ShakeLong = .8f; // seconds a struck thing rings
void AWWResourceNode::MulticastStruck_Implementation(FVector At, FVector From, FVector Flat)
{
	// The blow, the sound and the splinters are one moment, at the place the blade met the trunk.
	const bool bWood = RequiredTool == EWWTool::Axe;
	const FVector Where = At.IsZero() ? GetActorLocation() + FVector(0, 0, bWood ? 120.f : 60.f) : At;
	Strip(true);
	Carve(At, Flat);
	// Away from the wood that was struck: a palm that leans, or one stem of many, stands a metre from the tree's own middle.
	const bool bMarked = bWood && !At.IsZero() && Cuts.IsValidIndex(Last);
	FVector Out = (Where - (bMarked ? Mesh->GetComponentTransform().TransformPosition(FVector(Cuts[Last].At)) : GetActorLocation())).GetSafeNormal2D();
	if (Out.IsZero()) Out = FVector::UpVector;
	Say(HitSounds, Where, .85f, bWood ? FMath::GetMappedRangeValueClamped(FVector2f(18.f, 95.f), FVector2f(1.06f, .8f), float(TrunkRadius * RestScale.X)) : 1.f); // a thick trunk answers lower
	Shake = ShakeLong;
	ShakeWay = From.IsZero() ? -Out : (Where - From).GetSafeNormal2D();
	if (ShakeWay.SizeSquared2D() < .5) ShakeWay = FVector::ForwardVector; // struck from straight above
	SetActorTickEnabled(true);
	if (!bWood && (Item == "Clay" || Item == "Sand")) // it gives way: lumps, no dust of stone and no sparks
	{
		const FLinearColor Earth = Item == "Clay" ? FLinearColor(.3f, .13f, .06f) : FLinearColor(.55f, .42f, .26f);
		Throw(Where, Out, 6, Earth, .3f, .8f, 170.f, 2.f);
		Throw(Where, Out, 9, Earth * 1.2f, .08f, .2f, 130.f, 1.3f);
		return;
	}
	WWPuff(this, Where + Out * 6.f, bWood ? FLinearColor(.74f, .62f, .44f, .07f) : FLinearColor(.2f, .185f, .165f, .2f), bWood ? .35f : .45f, bWood ? 2 : 3); // of stone a little of its own dark dust at the point: a big pale cloud hid what he was striking (323)
	auto* Game = Watcher();
	if (!bWood)
	{
		Throw(Where, Out, 7, FLinearColor(.3f, .3f, .3f), .15f, .4f, 260.f, 1.6f);
		if (Game) Game->Shed(Where + Out * 3.f, 2.f, 7, FLinearColor(1, .62f, .22f), 2); // steel on stone
		return;
	}
	Rain(RestLocation + FVector(0, 0, FMath::Min(480., FullMesh ? FullMesh->GetBounds().BoxExtent.Z * RestScale.Z : 480.)), 130.f, 12, .4f); // the blow runs up the trunk and shakes the crown
	const bool bBark = Cuts.IsValidIndex(Last) ? Cuts[Last].Blows <= 1 + Hits / 6 : HitsLeft * 2 > Hits; // the first blows in a place are still going through bark
	if (bBark) Say(BarkSounds, Where, .55f);
	// Past him on his right and not into his face: two or three chips of a hand's breadth at most, the rest splinters.
	const FVector Aside = (Out * .6f + (FVector::UpVector ^ -Out) * .8f).GetSafeNormal();
	Throw(Where, Aside, bBark ? 2 : 3, FLinearColor(.72f, .54f, .31f), .45f, .75f, 260.f, 2.4f);  // split wood
	Throw(Where, Aside, bBark ? 5 : 11, FLinearColor(.76f, .59f, .36f), .16f, .4f, 310.f, 1.6f);  // splinters
	Throw(Where, Aside, bBark ? 5 : 2, FLinearColor(.12f, .075f, .045f), .3f, .7f, 200.f, 2.f);    // bark
	Throw(Where, Out, 9, FLinearColor(.8f, .64f, .42f), .05f, .14f, 150.f, 1.1f);                // dust and crumbs
}

// The game of the one who sits at this machine, for the small things in the air.
UGenesisSession* AWWResourceNode::Watcher() const
{
	const auto* Man = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	return Man ? Man->Genesis.Get() : nullptr;
}
// Needles or leaves, or snow, come loose round a place in the crown and drift down with the wind.
void AWWResourceNode::Rain(FVector At, float Wide, int32 Count, float Loud)
{
	UGenesisSession* Game = Watcher();
	FLinearColor Tint=FLinearColor::White; int32 Sort = 0;
	if (!Game || !FullMesh || !UGenesisSession::CrownOf(FullMesh->GetName(), Tint, Sort)) return;
	Game->Shed(At, Wide, Count, Tint, Sort);
	if (Loud > 0.f) Game->Clatter(TEXT("needle_fall"), 4, nullptr, 0, At, Loud, 1.f, true);
}

// dev: -gxloosetrunk leaves a felled trunk to roll as it did up to 0.9.3 b4, to measure one against the other.
static bool LooseTrunk()
{
#if UE_BUILD_SHIPPING
	return false;
#else
	static const bool bLoose = FParse::Param(FCommandLine::Get(), TEXT("gxloosetrunk"));
	return bLoose;
#endif
}

void AWWResourceNode::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Falling >= 0.f)
	{
		// The trunk parts at the cut and goes over on the last fibres, slowly at first; the stump under the cut never moves.
		// From there it is a body like any other: gravity takes it, it meets whatever stands in its way, bounces and rolls
		// to rest. It lies beside its stump for a while and only then sinks away.
		const float Lie = 75.f, Sink = 6.f;
		Falling += Dt;
		if (!Body)
		{
			Release();
			if (!Body) { Falling = -1.f; ShowSpent(); }
			return;
		}
		const FVector Up = Body->GetUpVector();
		const FVector Crown = Body->GetComponentLocation() + Up * Body->GetScaledCapsuleHalfHeight() * .5f;
		const float Deep = FMath::GetMappedRangeValueClamped(FVector2f(18.f, 95.f), FVector2f(1.08f, .7f), Body->GetScaledCapsuleRadius()); // a thick tree does all of it lower
		if (!bCracked && Up.Z < .64f) { bCracked = true; Say(BranchSounds, Crown, .8f, Deep, true, Body); } // past fifty degrees the branches start to go
		// The landing is read from the trunk itself: well over, its top moving fast, and then suddenly not.
		const float Speed = Body->GetPhysicsLinearVelocityAtPoint(Crown).Size();
		if (Spine.Num() > 0 && Spine.Num() < 10) Grow(); // one height a frame: all at once would be felt as a hitch
		if (Landed < 0.f && Up.Z < .5f && TopSpeed > 250.f && Speed < TopSpeed * .6f) Thud();
		TopSpeed = Speed;
		if (Landed < 1.5f) Strike(Up, Dt);
		// It is heard where it is. The fibres cry out at the hinge as it goes over, and the air is heard in the needles of the
		// crown, louder the faster it sweeps: a tree that falls away from the ear takes its sound with it.
		if (!bSwept && Up.Z < .95f) { bSwept = true; Say(RushSounds, Crown, .9f, Deep, true, Body); } // two or three seconds that swell to the landing
		if (Landed < 0.f && Up.Z > .5f && Up.Z < Groan - .2f) // each cry is a second or two of breaking fibres
		{
			Groan = Up.Z;
			Say(CrackSounds, Pivot + FVector(0, 0, 30), .5f, Deep * FMath::FRandRange(.8f, 1.3f), true);
		}
		if (Landed < 1.2f && Speed > 160.f && (Rush += Speed * Dt) > 260.f)
		{
			Rush = 0.f;
			Rain(Crown, 170.f, 5, 0.f); // the crown leaves a trail behind it
			Say(LeafSounds, Crown + FMath::VRand() * 150.f, FMath::GetMappedRangeValueClamped(FVector2f(160.f, 1700.f), FVector2f(.15f, .8f), Speed), Deep * FMath::GetMappedRangeValueClamped(FVector2f(160.f, 1700.f), FVector2f(.7f, 1.05f), Speed), true, Body);
		}
		// The last fibres are a hinge: until it is seventy degrees over, the butt stays on the stump and the trunk turns
		// about it under its own weight, so it comes down where it was sent. Left free from the start, a pole kicks its
		// foot five metres back, takes another lane than the one picked for it and hangs in a neighbour for half a minute.
		if (!bLoose && Up.Z > .34f && Landed < 0.f && Falling < 12.f)
		{
			// It turns on the wood left at the back of the cut until the mouth has shut, and from there on the lip of the stump.
			if (Closed > 0.f && Up.Z < FMath::Cos(Closed)) { Closed = 0.f; Pivot = Lip; ArmLocal = Body->GetComponentQuat().UnrotateVector(Body->GetComponentLocation() - Pivot); }
			const FVector Arm = Body->GetComponentQuat().RotateVector(ArmLocal);
			// .45: the crown is a sail, and the air under it slows a tree to about half of what a bare pole would do.
			FVector Turn = Body->GetPhysicsAngularVelocityInRadians() + (Up ^ FVector::DownVector) * (.45f * 1.5f * 980.f / (2.f * Body->GetScaledCapsuleHalfHeight())) * Dt;
			if (!LooseTrunk()) Turn -= Up * (Turn | Up); // and the fibres hold the butt: it does not twist on them, whatever brushes it on the way
			// Not as a teleport: that tells the renderer the thing has not moved, and the whole crown was smeared into long rags along its way.
			Body->SetWorldLocation(Pivot + Arm);
			Body->SetPhysicsAngularVelocityInRadians(Turn);
			Body->SetPhysicsLinearVelocity(Turn ^ Arm);
		}
		// Its branches prop it. The body is a smooth pole, and a pole on a slope rolls on and on and whirls the crown round like a drill.
		else if (!LooseTrunk() && Body->IsSimulatingPhysics())
		{
			const FVector Whirl = Body->GetPhysicsAngularVelocityInRadians();
			if (!bLoose)
			{
				// Off the hinge it is a tree again and no even pole: its weight is in the thick end, and over a hollow that end goes down first.
				bLoose = true;
				const float Low = Body->GetScaledCapsuleHalfHeight() * .3f;
				Body->SetCenterOfMass(FVector(0, 0, -Low));
				Body->SetPhysicsLinearVelocity(Body->GetPhysicsLinearVelocity() - (Whirl ^ Up) * Low);
			}
			if (const float Roll = Whirl | Up; FMath::Abs(Roll) > .02f) Body->SetPhysicsAngularVelocityInRadians(Whirl - Up * (Roll * (1.f - FMath::Exp(-8.f * Dt))));
			KickOff(Up);
			Cushion(Up, Dt);
			if (Landed > 3.f) Body->SetLinearDamping(Landed); // a heavy one that still creeps downhill digs itself in
			Surface();
		}
		if (UE_LOG_ACTIVE(LogTemp, VeryVerbose) && FMath::Fmod(Falling, .5f) < Dt)
			UE_LOG(LogTemp, VeryVerbose, TEXT("GENESIS tree falling %.1f s: up %.2f, crown speed %.0f, middle %.0f cm from the stump and %.0f high, landed %.1f, leans to %.0f"), Falling, Up.Z, Speed, FVector::Dist2D(Body->GetComponentLocation(), RestLocation), Body->GetComponentLocation().Z - RestLocation.Z, Landed, Up.Rotation().Yaw);
		if (Landed < 0.f && Falling > 20.f) Landed = 0.f; // hung up in something and never came down: it still has to end
		if (Landed >= 0.f)
		{
			Landed += Dt;
			auto Passes = [&](float When) { return Landed >= When && Landed - Dt < When; };
			while (Due > 0 && Landed >= NextSnap) { Snap(); NextSnap += FMath::FRandRange(.03f, .11f); }
			Sway();
			Tumble(Dt, Landed > Lie);
			if (Passes(.3f)) Roll(.75f);
			if (Passes(.85f)) Roll(1.15f);
			for (float When : { .7f, 1.5f }) if (Passes(When)) Say(LeafSounds, Crown, .8f - .35f * When, Deep, true); // the crown swings back and settles
			if (Landed < 4.5f && FMath::FloorToInt(Landed / .4f) != FMath::FloorToInt((Landed - Dt) / .4f)) // what was thrown up comes down for some seconds more
				Rain(Crown + Up * FMath::FRandRange(-.5f, .5f) * Body->GetScaledCapsuleHalfHeight() + FVector(0, 0, 210), 230.f, FMath::RoundToInt(9.f - 1.6f * Landed), 0.f);
			// Once it has lain still for half a second it stays there, also with the player beside it, and the player's weight does
			// not roll a tonne of wood. It is as solid as it looks as soon as nobody stands in it: something to climb over or go round.
			// (A short thick one creeps down a slope at ten centimetres a second for ever: that is still, too.)
			Still = Speed < 20.f && Body->GetPhysicsAngularVelocityInRadians().Size() < .5f ? Still + Dt : 0.f;
			if (Landed > 1.f && (Still > .5f || Landed > 9.f) && Landed < Lie)
			{
				if (Body->IsSimulatingPhysics()) Body->SetSimulatePhysics(false);
				Harden();
			}
			if (Landed > .6f && Landed < Lie) Tangle(Up, Dt);
			if (Landed > Lie)
			{
				if (Body->GetCollisionEnabled() != ECollisionEnabled::NoCollision)
				{
					Body->SetSimulatePhysics(false); Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					for (auto& P : Posts) if (P) P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				}
				Body->AddWorldOffset(FVector(0, 0, -420.f * Dt / Sink));
			}
			if (Landed > Lie + Sink) { Falling = -1.f; ShowSpent(); }
		}
		return;
	}
	const FQuat Hang(FRotator(0, FallYaw, 0).RotateVector(FVector::RightVector), FMath::DegreesToRadians(Lean));
	if (Shake > 0.f)
	{
		Shake -= Dt;
		// It gives the way it was pushed, swings back and rings out: a thin trunk far, a thick one hardly.
		const float Since = ShakeLong - FMath::Max(Shake, 0.f), Slim = FMath::Clamp(22.f / FMath::Max(1.f, float(TrunkRadius * RestScale.X)), .25f, 1.f);
		const float A = .6f * Slim * FMath::Exp(-5.f * Since) * FMath::Sin(36.f * Since) * FMath::Min(1.f, Shake * 5.f); // degrees
		SetActorRotation(Hang * FQuat(FVector::UpVector ^ ShakeWay, FMath::DegreesToRadians(A)) * RestRotation.Quaternion());
		return;
	}
	SetActorRotation(Hang * RestRotation.Quaternion());
	SetActorTickEnabled(false);
}

void AWWResourceNode::Regrow()
{
	HitsLeft = Hits;
	Paid = 0;
	bSpent = false;
	Falling = -1.f;
	SetActorEnableCollision(true); // off for one that was loaded as a stump
	SetActorHiddenInGame(false);   // and one that was grubbed up for a house
	OnRep_Spent();
}

void AWWResourceNode::OnRep_Spent()
{
	Trunk->SetCollisionEnabled(!bSpent && TrunkRadius > 0.f ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	if (bSpent && FallSeconds > 0.f && HasActorBegunPlay() && GetGameTimeSinceCreation() > 1.f)
	{
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); // a falling tree does not block or get chopped
		Shake = 0.f;
		Falling = 0.f; Landed = -1.f; bCracked = false; Rush = 0.f; Groan = 1.f; bSwept = false; bMetMan = false; bLoose = false;
		Say(CrackSounds, GetActorLocation() + FVector(0, 0, 110), 1.4f, FMath::GetMappedRangeValueClamped(FVector2f(18.f, 95.f), FVector2f(1.08f, .7f), float(TrunkRadius * RestScale.X)), true); // the trunk cracks as it starts to go
		SetActorTickEnabled(true);
		return;
	}
	ShowSpent();
}

void AWWResourceNode::ShowSpent()
{
	Strip(false);
	ClearLog();
	Lean = 0.f;
	if (HasActorBegunPlay()) SetActorLocation(RestLocation);
	SetActorRotation(RestRotation);
	if (bSpent && (bStump || Stump())) return; // its own foot stands on, cut where it was cut
	Heal();
	Mend();
	UStaticMesh* Show = bSpent ? SpentMesh.Get() : FullMesh.Get();
	if (Show) Mesh->SetStaticMesh(Show);
	Fit();
	Mesh->SetVisibility(Show != nullptr);
	Mesh->SetCollisionEnabled(Show ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
}

void AWWResourceNode::ClearLog()
{
	for (auto& F : LogFaces) if (F) F->DestroyComponent();
	LogFaces.Reset();
	Marks.RemoveAll([this](const TObjectPtr<UDecalComponent>& D) { const bool bGone = !D || (Log && D->GetAttachParent() == Log); if (bGone && D) D->DestroyComponent(); return bGone; });
	for (auto& P : Posts) if (P) P->DestroyComponent();
	Posts.Reset(); Spine.Reset();
	for (auto& L : Limbs) if (L) { TArray<USceneComponent*> On; L->GetChildrenComponents(true, On); for (auto* P : On) P->DestroyComponent(); L->DestroyComponent(); }
	Limbs.Reset(); Calm.Reset(); Boughs.Reset(); Due = 0; bSways = false;
	if (Log) { Log->DestroyComponent(); Log = nullptr; }
	if (Body) { Body->DestroyComponent(); Body = nullptr; }
}

// The next height of the spine. The capsule that falls is a straight pole on the cut, but a palm or an old oak bends away from
// it by more than its own thickness, and there he walked through the wood he saw. It is felt out on the tree's own mesh, which
// still stands undrawn over the stump.
void AWWResourceNode::Grow()
{
	const FVector4 Below = Spine.Last(), Before = Spine.Num() > 1 ? Spine[Spine.Num() - 2] : FVector4(Below.X, Below.Y, Below.Z - 1, Below.W);
	const FBoxSphereBounds Box = FullMesh->GetBounds();
	const double Rise = FMath::Max((Box.Origin.Z + Box.BoxExtent.Z - Spine[0].Z) * .09, 1.); // up to four fifths: beyond that it is twigs
	const FVector2D Slant = FVector2D(Below.X - Before.X, Below.Y - Before.Y) / FMath::Max(Below.Z - Before.Z, .01) * Rise;
	FVector4 Next(Below.X + Slant.X, Below.Y + Slant.Y, Below.Z + Rise, Below.W * .9); // not found: on the way it went
	if (Mesh->GetStaticMesh() == FullMesh && Below.W > 4)
	{
		FWWCut Here;
		Here.At = FLinearColor(Next.X, Next.Y, Next.Z, Below.W);
		if (MeasureCut(Here, FMath::Max(2.5, 1 + Rise * .35 / Below.W)) && Here.At.A < Below.W * 1.5 && FVector2D(Here.At.R - Next.X, Here.At.G - Next.Y).Size() < Rise * .45 + Below.W)
			Next = FVector4(Here.At.R, Here.At.G, Next.Z, FMath::Min(double(Here.At.A), Below.W * 1.1));
	}
	Spine.Add(Next);
}

// The wood of the broad trees: trunk and limbs as straight round pieces in the tree's own centimetres.
struct FWWWood { const TCHAR* Tree; double Low[3], High[3], Thick; };
static const FWWWood WWWoods[] = {
#include "WWLimbs.inl"
};
// It is as solid as it looks, all along the wood; each piece as soon as nobody stands in it.
void AWWResourceNode::Harden()
{
	const FTransform T = Lay * Body->GetComponentTransform(); // Log may still be swinging
	const double Wide = T.GetScale3D().X;
	if (Posts.IsEmpty())
	{
		if (Spine.IsEmpty()) return;
		auto Solid = [&](const FVector& A, const FVector& B, double R, bool bButt)
		{
			auto* P = NewObject<UCapsuleComponent>(this);
			P->SetCapsuleSize(R, FMath::Max(FVector::Dist(A, B) / 2 + (bButt ? 0 : R), R));
			P->SetMobility(EComponentMobility::Movable);
			P->SetupAttachment(Body);
			P->SetCollisionProfileName(TEXT("NoCollision"));
			P->RegisterComponent();
			P->SetWorldLocationAndRotation((A + B) / 2, FRotationMatrix::MakeFromZ(B - A).ToQuat());
			Posts.Add(P);
		};
		// Where the limbs of its kind are known, each has a body of its own: the spine is one pole, and above the fork of an apple or a beech it lay in the air
		// while one walked through the wood beside it (296).
		const FString Its = FullMesh->GetName();
		const double Sawn = Spine[0].Z;
		bool bKnown = false;
		for (const auto& W : WWWoods)
		{
			if (Its != W.Tree) continue;
			bKnown = true;
			FVector A(W.Low[0], W.Low[1], W.Low[2]), B(W.High[0], W.High[1], W.High[2]);
			if (A.Z > B.Z) Swap(A, B);
			if (B.Z < Sawn + 2 || W.Thick * Wide < 6) continue; // it stayed with the stump, or is brushed aside
			const bool bButt = A.Z <= Sawn;
			if (bButt) A = FMath::Lerp(A, B, (Sawn - A.Z) / (B.Z - A.Z));
			Solid(T.TransformPosition(A), T.TransformPosition(B), W.Thick * Wide, bButt);
		}
		if (Posts.IsEmpty())
		{
			while (Spine.Num() < 10) Grow();
			for (int32 I = 0; I + 1 < Spine.Num(); I++)
			{
				const double R = (Spine[I].W + Spine[I + 1].W) / 2 * Wide;
				if (R < 6) break; // the thin end is brushed aside
				Solid(T.TransformPosition(FVector(Spine[I])), T.TransformPosition(FVector(Spine[I + 1])), R, I == 0);
			}
		}
		UE_LOG(LogTemp, Display, TEXT("GENESIS trunk lies: %s, %d pieces %s, %.0f cm thick at the cut"), *Its, Posts.Num(), bKnown ? TEXT("with its limbs") : TEXT("along its spine"), Spine[0].W * Wide * 2);
	}
	const auto* Near = Cast<ACharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	const FVector Man = Near ? Near->GetActorLocation() : FVector::ZeroVector;
	const double Stout = Near ? Near->GetCapsuleComponent()->GetScaledCapsuleRadius() : 0, Tall = Near ? Near->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - Stout : 0;
	auto Room = [&](const UCapsuleComponent* P) // between him and the wood
	{
		if (!Near) return 1000.;
		const FVector Run = P->GetUpVector() * (P->GetScaledCapsuleHalfHeight() - P->GetScaledCapsuleRadius() + .1f);
		FVector X, Y;
		FMath::SegmentDistToSegmentSafe(P->GetComponentLocation() - Run, P->GetComponentLocation() + Run, Man - FVector(0, 0, Tall + .1), Man + FVector(0, 0, Tall + .1), X, Y);
		return FVector::Dist(X, Y) - P->GetScaledCapsuleRadius() - Stout;
	};
	// The limbs wait till he is out of the crown: grown solid round him one after the other they would be a cage.
	double Free = 1000;
	auto Limb = [&](const UCapsuleComponent* P) { return P->GetScaledCapsuleRadius() < Spine[0].W * Wide * .6; };
	for (const auto& P : Posts) if (P && P->GetCollisionEnabled() == ECollisionEnabled::NoCollision && Limb(P)) Free = FMath::Min(Free, Room(P));
	for (auto& P : Posts)
	{
		if (!P || P->GetCollisionEnabled() != ECollisionEnabled::NoCollision) continue;
		if (Room(P) < 3 || (Limb(P) && Free < 90)) continue;
		P->SetCollisionObjectType(ECC_WorldDynamic);
		P->SetCollisionResponseToAllChannels(ECR_Ignore);
		P->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
		P->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	}
}

// What is thinner than an arm has no body of its own, and through the crown of a felled tree one walked as through air (296).
// It holds whoever goes into it, the more the nearer he is to the wood, and it rustles as he works his way through.
void AWWResourceNode::Tangle(const FVector& Up, float Dt)
{
	auto* Man = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Man || !FullMesh) return;
	const float Half = Body->GetScaledCapsuleHalfHeight();
	const FVector From = Body->GetComponentLocation() - Up * Half, To = Man->GetActorLocation() - From, Size = FullMesh->GetBounds().BoxExtent * GetActorScale3D();
	const double Along = (To | Up) / (2. * Half), Reach = FMath::Clamp(FMath::Min(Size.X, Size.Y) * .55, 60., 260.), Off = (To - Up * (To | Up)).Size();
	if (Along < .34 || Along > .97 || Off > Reach) return; // beside the bare trunk, or past its end
	Man->Snag(1.f - .6f * float(Off / Reach));
	if ((Crackle += Man->GetVelocity().Size2D() * Dt) < 95.f) return;
	Crackle = 0.f;
	Say(LeafSounds, Man->GetActorLocation() + FMath::VRand() * 60.f, FMath::FRandRange(.25f, .45f), FMath::FRandRange(.85f, 1.1f));
	if (Off < Reach * .5 && FMath::RandRange(0, 2) == 0) Say(BranchSounds, Man->GetActorLocation() - FVector(0, 0, 60), .22f, 1.35f); // a twig goes under his foot
}

UPhysicalMaterial* WWDull(UObject* Of, float Friction, float Bounce)
{
	auto* Stuff = NewObject<UPhysicalMaterial>(Of);
	Stuff->Friction = Stuff->StaticFriction = Friction;
	Stuff->Restitution = Bounce;
	Stuff->bOverrideRestitutionCombineMode = true;
	Stuff->RestitutionCombineMode = EFrictionCombineMode::Min; // whatever it falls on
	return Stuff;
}

// The crown comes down before the wood does: its branches bend and break, and take speed out of the fall over the last half metre or so.
// They only slow it and never push it up, so the trunk still ends on the ground and does not hang over it.
void AWWResourceNode::Cushion(const FVector& Up, float Dt)
{
	const auto* Game = Watcher();
	if (!Game || !FullMesh || Up.Z > .5f || Landed > 1.5f) return;
	const FVector Wide = FullMesh->GetBounds().BoxExtent * RestScale;
	const float Deep = FMath::Min(float(FMath::Min(Wide.X, Wide.Y)) * .35f, 90.f); // of the crown, below the trunk
	if (Deep < 20.f) return; // a bare pole
	const float Fresh = 1.f - FMath::Max(Landed, 0.f) / 1.5f; // broken, they hold nothing any more
	for (const float Far : { .45f, .75f })
	{
		const FVector At = Body->GetComponentLocation() + Up * Far * Body->GetScaledCapsuleHalfHeight();
		const double Floor = Game->Land(At).Z, Gap = At.Z - Body->GetScaledCapsuleRadius() - Floor;
		if (Floor < -1000000. || Gap > Deep) continue;
		const float Press = FMath::Clamp(1.f - float(Gap) / Deep, 0.f, 1.f);
		const double Down = -Body->GetPhysicsLinearVelocityAtPoint(At).Z;
		if (Down <= 0.) continue;
		// Half way through the branches at speed: that is the landing, also where the trunk itself is now set down too softly to be heard.
		if (Landed < 0.f && Press > .5f && Down > 200.) Thud();
		// .3 of its weight at each of the two places: a push out here turns the trunk as well, and more than that could throw it back.
		Body->AddImpulseAtLocation(FVector(0, 0, Body->GetMass() * .3 * Down * (1. - FMath::Exp(-9.f * Press * Fresh * Dt))), At);
	}
}

// The end of the trunk goes clear of the stump it came off. Nothing holds the two apart (Release), and it lay down inside its own stump.
void AWWResourceNode::KickOff(const FVector& Up)
{
	if (!bStump || Cuts.IsEmpty()) return;
	const FWWCut& Cut = Cuts[Main()];
	const float Stout = Cut.At.A * GetActorScale3D().X;
	const FVector Way = Up.GetSafeNormal2D(), Off = Body->GetComponentLocation() - Up * Body->GetScaledCapsuleHalfHeight() - GetActorTransform().TransformPosition(FVector(Cut.At));
	const double Along = Off | Way, Short = Stout * 1.05 + 3. - Along;
	if (Short <= 0. || Along < -3. * Stout || FMath::Abs(Off.X * Way.Y - Off.Y * Way.X) > Stout + Body->GetScaledCapsuleRadius() || Off.Z > Body->GetScaledCapsuleRadius()) return;
	const FVector Flow = Body->GetPhysicsLinearVelocity();
	if (const double Need = FMath::Clamp(Short * 5., 30., 260.) - (Flow | Way); Need > 0.) Body->SetPhysicsLinearVelocity(Flow + Way * Need);
}

// On a slow computer a frame is long, and the thin trunk's end is through the ground between one and the next: the ground is a skin with
// nothing under it, and the whole tree was gone. With its middle under the land and nothing below it, it is laid on the land where it went in.
void AWWResourceNode::Surface()
{
	const auto* Game = Watcher();
	const FVector Middle = Body->GetComponentLocation();
	FHitResult Under;
	FCollisionQueryParams Ask(NAME_None, true, this);
	if (!Game || GetWorld()->LineTraceSingleByChannel(Under, Middle, Middle - FVector(0, 0, 20000), ECC_WorldStatic, Ask)) return;
	const FVector Over = Game->Land(Middle);
	if (Over.Z < Middle.Z || Over.Z > Middle.Z + 20000) return; // no land here at all
	FVector Along = Body->GetUpVector().GetSafeNormal2D();
	if (Along.IsZero()) Along = FRotator(0, FallYaw, 0).Vector();
	Along *= Body->GetScaledCapsuleHalfHeight() * .8f;
	const FVector Butt = Game->Land(Middle - Along), Top = Game->Land(Middle + Along);
	const FVector Rest(Middle.X, Middle.Y, FMath::Max(Over.Z, (Butt.Z + Top.Z) * .5) + Body->GetScaledCapsuleRadius());
	Body->SetWorldLocationAndRotation(Rest, FQuat::FindBetweenVectors(Body->GetUpVector(), (Top - Butt).GetSafeNormal()) * Body->GetComponentQuat(), false, nullptr, ETeleportType::TeleportPhysics);
	Body->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Body->SetPhysicsAngularVelocityInRadians(FVector::ZeroVector);
	UE_LOG(LogTemp, Display, TEXT("GENESIS tree went through the ground %.1f s into the fall and is laid on it, %.0f cm up"), Falling, Rest.Z - Middle.Z);
	Thud();
}

// The trunk parts from the stump at the cut. The actor stays where it always stood and goes on as its own foot, drawn up to
// the cut; what was above it is handed to a capsule as long and as thick as that part, which the physics engine owns.
// ponytail: each machine topples its own copy, so two players can see the trunk come to rest a little differently.
// For co-op replicate the body's resting transform once it sleeps.
void AWWResourceNode::Release()
{
	if (!FullMesh) return;
	SetActorRotation(RestRotation);
	const FTransform Root = GetActorTransform();
	const FVector Scale = Root.GetScale3D(), Fall = FRotator(0, FallYaw, 0).Vector(), Axis = FRotator(0, FallYaw, 0).RotateVector(FVector::RightVector);
	const TArray<TObjectPtr<UMaterialInterface>> Before = Whole.IsEmpty() || !Whole[0] ? TArray<TObjectPtr<UMaterialInterface>>() : Whole;
	const bool bCut = Stump(); // false for the few kinds whose bark cannot be cut: they still leave the stump model
	const float R = (bCut ? Cuts[Main()].At.A : TrunkRadius) * Scale.X, Tall = FullMesh->GetBounds().BoxExtent.Z * 2.f * Scale.Z;
	const FVector Heart = Root.TransformPosition(bCut ? FVector(Cuts[Main()].At) : FVector(0, 0, 10));
	const float Thick = FMath::Max(R * 1.05f, 12.f), Half = FMath::Max((Tall - float(Heart.Z - Root.GetLocation().Z)) * .5f, Thick + 1.f);
	const FVector Foot1 = Root.InverseTransformPosition(Heart);
	Spine = { FVector4(Foot1.X, Foot1.Y, Foot1.Z, R / Scale.X) };
	// It turns over the rim on the side it falls to, so no part of it goes through the stump on the way.
	Pivot = Heart + Fall * R * .8f;
	Closed = 0.f;
	if (bCut)
	{
		const FWWCut& Cut = Cuts[Main()];
		const FVector Mouth = Root.TransformVectorNoScale(FVector(Cut.Way.R, Cut.Way.G, 0)).GetSafeNormal2D();
		if ((Mouth | Fall) > .6f) // it goes over into its own cut: about the hinge at the back of the wedge, till the two faces meet
		{
			Lip = Heart + Fall * R * .8f - FVector(0, 0, Cut.Way.A * Scale.Z * .7f);
			Pivot = Heart + Mouth * (R - Cut.Way.B * Scale.X);
			Closed = 2.f * FMath::Atan2(Cut.Way.A * Scale.Z, Cut.Way.B * Scale.X);
		}
	}
	const FQuat Tip(Axis, FMath::DegreesToRadians(Lean));
	auto Tipped = [&](FTransform T) { T.SetLocation(Pivot + Tip.RotateVector(T.GetLocation() - Pivot)); T.SetRotation(Tip * T.GetRotation()); return T; };
	Log = NewObject<UStaticMeshComponent>(this);
	Log->SetStaticMesh(FullMesh);
	for (int32 I = 0; I < FullMesh->GetStaticMaterials().Num(); I++)
	{
		const int32 Skin = CutSlots.Find(I);
		if (bCut && Skin != INDEX_NONE)
		{
			auto* Above = Log->CreateDynamicMaterialInstance(I, CutSkins[Skin]->Parent);
			Above->CopyParameterOverrides(CutSkins[Skin]);
			Above->SetScalarParameterValue("Keep", 1.f);
		}
		else if (Before.IsValidIndex(I) && Before[I]) Log->SetMaterial(I, Before[I]);
		else if (!bCut) Log->SetMaterial(I, Mesh->GetMaterial(I));
	}
	Log->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Log->SetMobility(EComponentMobility::Movable);
	if (bCut) Log->bAffectDistanceFieldLighting = Log->bAffectDynamicIndirectLighting = Log->bVisibleInRayTracing = false; // its butt lies inside the whole trunk's body as well (137)
	Body = NewObject<UCapsuleComponent>(this);
	Body->SetCapsuleSize(Thick, Half);
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetUsingAbsoluteLocation(true); Body->SetUsingAbsoluteRotation(true); Body->SetUsingAbsoluteScale(true);
	Body->SetupAttachment(Mesh);
	Body->SetCollisionProfileName(TEXT("PhysicsActor"));
	Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);       // a tonne of tree does not shove or crush the player
	Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Body->SetCollisionResponseToChannel(ECC_Destructible, ECR_Ignore); // standing trunks: see OnConstruction
	Body->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore); // and is not something to chop or build on
	Body->RegisterComponent();
	Body->SetWorldTransform(Tipped(FTransform(Root.GetRotation(), Heart + Root.GetUnitAxis(EAxis::Z) * Half)));
	ArmLocal = Body->GetComponentQuat().UnrotateVector(Body->GetComponentLocation() - Pivot);
	Log->SetupAttachment(Body);
	Log->RegisterComponent();
	Log->SetWorldTransform(Tipped(Root));
	Log->AttachToComponent(Body, FAttachmentTransformRules::KeepWorldTransform);
	Lay = Log->GetRelativeTransform();
	for (int32 N = 0; N < 2; N++) // its boughs are there when it lands, two seconds and more from now
		if (const FString At = FString::Printf(TEXT("/Game/Genesis/Found/Limbs/GX_Limb_%s_%d"), *FullMesh->GetName(), N); FPackageName::DoesPackageExist(At))
			FSoftObjectPath(At + TEXT(".") + FPackageName::GetShortName(At)).LoadAsync(FLoadSoftObjectPathAsyncDelegate::CreateWeakLambda(this, [this](const FSoftObjectPath&, UObject* Got) { if (auto* M = Cast<UStaticMesh>(Got); M && Body) Boughs.AddUnique(M); }));
	// The painted marks go with the wood they are on: Log is the same tree in the same space.
	for (auto& D : Marks) if (D && (!bCut || D->GetRelativeLocation().Z > Cuts[Main()].At.B)) D->AttachToComponent(Log, FAttachmentTransformRules::KeepRelativeTransform);
	if (bCut)
	{
		LogFaces.Add(Cap(Log, true));
		for (int32 I = 0; I < Cuts.Num(); I++) if (I != Main()) for (bool bUpper : { true, false }) LogFaces.Add(Face(Log, I, bUpper, 1.f));
		LogFaces.Add(GashFaces(Log, 1.f));
	}
	else
	{
		if (SpentMesh) Mesh->SetStaticMesh(SpentMesh);
		Fit();
		Mesh->SetVisibility(SpentMesh != nullptr);
		Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	}
	Body->SetUseCCD(true); // it is thin and its end is fast: see Surface
	if (!LooseTrunk())
	{
		// The crown reaches far out from the trunk and is slow to turn about it: a third of the weight, half way out to its edge.
		const float Out = FMath::Min(FullMesh->GetBounds().BoxExtent.X, FullMesh->GetBounds().BoxExtent.Y) * Scale.X / Thick;
		// The engine takes the scale as a stretching of the body, squared: wider across, it is that much slower about its length and hardly slower to tip.
		const float Wider = FMath::Sqrt(FMath::Clamp(1.f + .15f * Out * Out, 1.f, 60.f));
		Body->BodyInstance.InertiaTensorScale = FVector(Wider, Wider, 1);
		// Nothing makes a falling trunk turn faster than its own weight does: at most by the root of 3 g / its length, and a little for a knock.
		Body->SetPhysicsMaxAngularVelocityInRadians(FMath::Max(2.f, 1.5f * FMath::Sqrt(3.f * 980.f / (2.f * Half))));
	}
	if (!LooseTrunk()) Body->SetPhysMaterialOverride(WWDull(this, .9f, .03f));
	Body->SetSimulatePhysics(true);
	// The weight of green softwood, about 0.8 g a cubic centimetre, for a cone as tall and as thick as this trunk.
	Body->SetMassOverrideInKg(NAME_None, FMath::Clamp(.0008f * PI * Thick * Thick * Half * 2.f / 3.f, 60.f, 9000.f));
	Body->SetAngularDamping(.45f);
	Body->SetLinearDamping(.05f);
	Body->SetNotifyRigidBodyCollision(true);
	Body->OnComponentHit.AddDynamic(this, &AWWResourceNode::LogHit);
	const FVector Spin = Axis * .16f; // already going over
	Body->SetPhysicsAngularVelocityInRadians(Spin);
	Body->SetPhysicsLinearVelocity(Spin ^ (Body->GetComponentLocation() - Pivot));
	UE_LOG(LogTemp, Display, TEXT("GENESIS tree parts: %s at %.0f cm of %.0f, radius %.1f, %s, %.0f kg"), *GetName(), Heart.Z - Root.GetLocation().Z, Tall, R, bCut ? TEXT("own stump") : TEXT("stump model"), Body->GetMass());
}

// cm: half the height of a cut's mouth for its depth. A deep one in a thick trunk is flatter than a hand's cut in a thin one.
static float OpenTall(float Deep) { return 1.5f + (Deep < 30.f ? .4f * Deep : 12.f + .2f * (Deep - 30.f)); }

float FWWCut::Rim(const FVector2D& Q, float Up) const
{
	if (Around.Num() < 3 * GSides) return At.A;
	float A = FMath::Atan2(Q.Y, Q.X) / (2.f * PI); A = (A - FMath::FloorToFloat(A)) * GSides;
	const int32 I = FMath::FloorToInt32(A);
	auto Level = [&](int32 L) { return FMath::Lerp(Around[L * GSides + I % GSides], Around[L * GSides + (I + 1) % GSides], A - I); };
	const float T = FMath::Clamp((Up + Rise) / Step, -1.f, 1.f);
	return FMath::Lerp(Level(1), Level(T < 0.f ? 0 : 2), FMath::Abs(T));
}

bool FWWCut::Takes(const FVector& P) const
{
	const double Past = (P.X - At.R) * Way.R + (P.Y - At.G) * Way.G - (At.A - Way.B);
	return Past > 0. && FMath::Abs(P.Z - At.B - Slant(P.X, P.Y)) * Way.B < Way.A * Past;
}

// The trunk as it really is at the height of the cut: its middle, its thickness and its outline, felt out from all round
// against the mesh's own triangles. The collision's radius is one number for the whole tree; near a flared foot or on a
// leaning trunk it was half of what stood there, and a strip of bark was left hanging in the mouth of the notch.
// The outline is felt at the cut and where the cut's faces come out, a little below and above: a trunk that widens
// downwards left a black gap between the bark and the bared wood there.
bool AWWResourceNode::MeasureCut(FWWCut& Cut, float Reach)
{
	const FTransform T = Mesh->GetComponentTransform();
	// The true trunk where there is one (TrueTrunk) and as high as it goes; above that, and for every other kind, the tree itself.
	const bool bTrue = Exact && Exact->GetStaticMesh() && Mesh->GetStaticMesh() == FullMesh && Cut.At.B + 60.f < Exact->GetStaticMesh()->GetBounds().Origin.Z + Exact->GetStaticMesh()->GetBounds().BoxExtent.Z;
	UStaticMeshComponent* Bole = bTrue ? Exact.Get() : Mesh.Get();
	const auto Was = Bole->GetCollisionEnabled();
	const float Told = Cut.At.A;
	const FLinearColor Began = Cut.At;
	Bole->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	FCollisionQueryParams Ask; Ask.bTraceComplex = true;
	TArray<float> Felt;
	// One round of rays at a height, inwards from Far. Returns how many met wood and the middle one of the distances.
	auto Feel = [&](float Z, float Far, float& Mid)
	{
		const FVector Heart(Cut.At.R, Cut.At.G, Z);
		TArray<float> Met;
		Felt.Init(-1.f, GSides);
		for (int32 I = 0; I < GSides; I++)
		{
			const float A = 2.f * PI * I / GSides;
			const FVector Way(FMath::Cos(A), FMath::Sin(A), 0);
			FHitResult H;
			if (!Bole->LineTraceComponent(H, T.TransformPosition(Heart + Way * Far), T.TransformPosition(Heart), Ask)) continue;
			Felt[I] = FVector2D(T.InverseTransformPosition(H.ImpactPoint) - Heart).Size(); Met.Add(Felt[I]);
		}
		Met.Sort();
		Mid = Met.IsEmpty() ? 0.f : Met[Met.Num() / 2];
		return Met.Num();
	};
	float Mid = 0.f;
	bool bFelt = true;
	// The trunk may stand well to one side of the tree's own middle (it leans), so the middle is sought in a few steps, each
	// to the middle of what two opposite rays feel. An average of the rays stuck at the bark, where the far side looks like a twig.
	for (int32 Pass = 0; Pass < 6 && bFelt; Pass++)
	{
		if (Feel(Cut.At.B, Cut.At.A * Reach, Mid) < GSides / 2) { bFelt = false; break; }
		TArray<float> Across;
		for (int32 I = 0; I < GSides / 2; I++) if (Felt[I] >= 0 && Felt[I + GSides / 2] >= 0) Across.Add(Felt[I] + Felt[I + GSides / 2]);
		Across.Sort();
		const float Wide = Across.IsEmpty() ? Mid * 2.f : Across[Across.Num() / 2];
		FVector2D Sum(0, 0); int32 N = 0;
		for (int32 I = 0; I < GSides / 2; I++)
		{
			const float A = 2.f * PI * I / GSides, Here = Felt[I], There = Felt[I + GSides / 2];
			if ((Here < 0 && There < 0) || Here + There > Wide * 1.6f) continue;
			Sum += FVector2D(FMath::Cos(A), FMath::Sin(A)) * (Here < 0 ? -There : There < 0 ? Here : (Here - There) / 2); N++;
		}
		if (!N) break;
		Cut.At.R += Sum.X / N; Cut.At.G += Sum.Y / N; Cut.At.A = FMath::Max(Wide / 2, Mid) * 1.05f;
	}
	const FVector Scale = Mesh->GetComponentScale();
	Cut.Step = FMath::Max(OpenTall(1.6f * Cut.At.A * Scale.X) / FMath::Max(float(Scale.Z), .01f), .1f); // as tall as the cut can get
	Cut.Around.Init(Cut.At.A, 3 * GSides);
	for (int32 Level : { 1, 0, 2 })
	{
		if (!bFelt) break; // nothing to feel: the collision's own circle
		const bool bMet = Feel(Cut.At.B + (Level - 1) * Cut.Step, Cut.At.A * 2.f, Mid) >= GSides / 2;
		for (int32 I = 0; I < GSides; I++)
		{
			const float R = Felt[I];
			Cut.Around[Level * GSides + I] = !bMet ? Cut.Around[GSides + I] : R < Mid * .5f || R > Mid * 1.6f ? Mid : R; // a twig in the way of one ray does not count
		}
	}
	if (bFelt) { Cut.At.A = 0.f; for (int32 I = 0; I < GSides; I++) Cut.At.A = FMath::Max(Cut.At.A, Cut.Around[GSides + I] * 1.02f); }
	Cut.At.A = FMath::Max(Cut.At.A, 3.f);
	Bole->SetCollisionEnabled(Was);
	if (!bFelt && bTrue) // the rays found nothing there: then the tree itself, as for every other kind
	{
		const TObjectPtr<UStaticMeshComponent> Kept = Exact;
		Exact = nullptr; Cut.At = Began;
		const bool bAgain = MeasureCut(Cut, Reach);
		Exact = Kept;
		return bAgain;
	}
	UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree outline: %s%s, radius %.1f, the collision said %.1f"), bFelt ? TEXT("felt") : TEXT("not felt"), bTrue ? TEXT(" on the true trunk") : TEXT(""), Cut.At.A, Told);
	return bFelt;
}

// Rays do not feel the bark that is drawn but the coarse stand-in Nanite keeps for them. On a common fir the two are close; an old giant is the
// same scan six to nine times as thick, and there the bared wood stood out over the bark like a lid. Tools/trunk_twins.py keeps the lower
// trunk of such a tree as it was scanned: never drawn, only felt.
void AWWResourceNode::TrueTrunk()
{
	if (Exact || !FullMesh) return;
	const FString Name1 = FullMesh->GetOutermost()->GetName() + TEXT("_Trunk");
	UStaticMesh* Look = FPackageName::DoesPackageExist(Name1) ? LoadObject<UStaticMesh>(nullptr, *(Name1 + TEXT(".") + FPackageName::GetShortName(Name1))) : nullptr;
	if (!Look) return;
	Exact = NewObject<UStaticMeshComponent>(this);
	Exact->SetMobility(EComponentMobility::Movable);
	Exact->SetStaticMesh(Look);
	Exact->SetVisibility(false);
	Exact->SetCastShadow(false);
	Exact->SetCanEverAffectNavigation(false);
	Exact->SetGenerateOverlapEvents(false);
	Exact->SetCollisionResponseToAllChannels(ECR_Ignore);
	Exact->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Exact->SetupAttachment(Mesh);
	Exact->RegisterComponent();
}

int32 AWWResourceNode::Plumb(const TArray<FVector>& Nails, FVector& At)
{
	if (Nails.IsEmpty()) return INDEX_NONE;
	TrueTrunk();
	const FVector Foot = Trunk->GetComponentLocation();
	const float Wide = TrunkRadius * GetActorScale3D().X;
	const bool bTrue = Exact && Exact->GetStaticMesh() && Mesh->GetStaticMesh() == FullMesh && Mesh->GetComponentTransform().InverseTransformPosition(Nails[0]).Z + 60. < Exact->GetStaticMesh()->GetBounds().Origin.Z + Exact->GetStaticMesh()->GetBounds().BoxExtent.Z;
	UStaticMeshComponent* Bole = bTrue ? Exact.Get() : Mesh.Get();
	const auto Was = Bole->GetCollisionEnabled();
	Bole->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	FCollisionQueryParams Ask; Ask.bTraceComplex = true;
	int32 Fits = INDEX_NONE;
	for (int32 I = 0; I < Nails.Num() && Fits < 0; I++)
	{
		const FVector Side = (Nails[I] - Foot).GetSafeNormal2D();
		double Out[3] = {};
		bool bWood = true;
		for (int32 K = 0; K < 3 && bWood; K++)
		{
			const FVector From = Nails[I] - FVector(0, 0, K * 29), To(Foot.X, Foot.Y, From.Z);
			FHitResult H;
			bWood = Bole->LineTraceComponent(H, From, To, Ask);
			Out[K] = (H.ImpactPoint - To) | Side;
			bWood = bWood && Out[K] > Wide * .5 && Out[K] < Wide * 1.7 + 6;
		}
		if (!bWood || FMath::Max(Out[1], Out[2]) > Out[0] + 3 || FMath::Min(Out[1], Out[2]) < Out[0] - 8) continue;
		At = FVector(Foot.X, Foot.Y, Nails[I].Z) + Side * FMath::Max3(Out[0], Out[1], Out[2]);
		Fits = I;
	}
	Bole->SetCollisionEnabled(Was);
	return Fits;
}

// Whether the blow that made this cut landed on the bark that was felt out for it.
bool AWWResourceNode::Lies(const FWWCut& Cut) const
{
	const FVector2D Off(Cut.Place.X - Cut.At.R, Cut.Place.Y - Cut.At.G);
	return FMath::Abs(Off.Size() - Cut.Rim(Off, 0.f)) < FMath::Max(4.f / FMath::Max(float(Mesh->GetComponentScale().X), .01f), .45f * Cut.At.A);
}

// The stem behind the blow, for a tree that is not one straight trunk: a hazel is a dozen rods and a palm leans a metre out, and
// where the socket says the trunk is there may be no wood at that height. Felt from all round towards the blow itself: the way
// in which the most wood lies behind it goes through the middle of the stem.
bool AWWResourceNode::Seek(FWWCut& Cut) const
{
	const FTransform T = Mesh->GetComponentTransform();
	const float Size = FMath::Max(float(T.GetScale3D().X), .01f);
	const auto Was = Mesh->GetCollisionEnabled();
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	FCollisionQueryParams Ask; Ask.bTraceComplex = true;
	const FVector End = T.TransformPosition(Cut.Place);
	float Most = 0.f;
	FVector2D Way(1, 0);
	for (float Far : { 12.f, 24.f, 48.f, 90.f }) // near first, so that the next stem does not count as a part of this one
	{
		Most = 0.f;
		int32 Through = 0;
		float Thick[GSides] = {};
		for (int32 I = 0; I < GSides; I++)
		{
			const float A = 2.f * PI * I / GSides;
			const FVector2D Dir(FMath::Cos(A), FMath::Sin(A));
			FHitResult H;
			if (!Mesh->LineTraceComponent(H, T.TransformPosition(Cut.Place + FVector(Dir.X, Dir.Y, 0) * (Far / Size)), End, Ask)) continue;
			const float Here = FVector2D(T.InverseTransformPosition(H.ImpactPoint) - Cut.Place).Size();
			if (Here >= Far * .97f / Size) continue;
			Thick[I] = Here;
			if (Here > Most) { Most = Here; Way = Dir; Through = I; }
		}
		// A stem thicker than Far is only grazed: the ways into the middle of it begin inside the wood and feel nothing, and the
		// longest of the others lies beside such a one. That made a cut three cm wide on a Joshua tree of forty.
		const float Beside = FMath::Min(Thick[(Through + 1) % GSides], Thick[(Through + GSides - 1) % GSides]);
		if (Most * Size > 2.f && Beside > Most * .5f) break;
	}
	Mesh->SetCollisionEnabled(Was);
	if (Most * Size <= 2.f) return false; // a leaf, or nothing
	Cut.At = FLinearColor(Cut.Place.X + Way.X * Most * .5f, Cut.Place.Y + Way.Y * Most * .5f, Cut.Place.Z, Most * .5f);
	return true;
}

// What is left of a face of bared wood where other cuts have taken the trunk away, and only one side of the main cut
// (Side: 1 above it, -1 below it, 0 all). Each triangle is cut along the planes, so the edges stay clean. Of the triangles From up to To.
void AWWResourceNode::Trim(UE::Geometry::FDynamicMesh3& M, const FWWCut* Own, float Side, int32 From, int32 To) const
{
	using namespace UE::Geometry;
	struct FCorner { FVector3d P; FVector2f UV; };
	using FPoly = TArray<FCorner, TInlineAllocator<8>>;
	auto* UV = M.Attributes()->PrimaryUV();
	auto Clip = [](const FPoly& In, TFunctionRef<double(const FVector3d&)> F, double Sign) // the part where Sign * F >= 0
	{
		FPoly Out;
		for (int32 I = 0; I < In.Num(); I++)
		{
			const FCorner &A = In[I], &B = In[(I + 1) % In.Num()];
			const double Fa = F(A.P) * Sign, Fb = F(B.P) * Sign;
			if (Fa >= 0) Out.Add(A);
			if ((Fa > 0 && Fb < 0) || (Fa < 0 && Fb > 0)) { const double T = Fa / (Fa - Fb); Out.Add({ FMath::Lerp(A.P, B.P, T), FMath::Lerp(A.UV, B.UV, float(T)) }); }
		}
		return Out;
	};
	TArray<int32> Ids;
	double Under = 1e18, Over = -1e18;
	for (int32 Id : M.TriangleIndicesItr())
		if (Id >= From && Id < To)
		{
			Ids.Add(Id);
			const FIndex3i T = M.GetTriangle(Id);
			for (int32 K = 0; K < 3; K++) { const double Z = M.GetVertex(T[K]).Z; Under = FMath::Min(Under, Z); Over = FMath::Max(Over, Z); }
		}
	// Only those at this height can take something from it.
	TArray<const FWWCut*, TInlineAllocator<32>> Others;
	for (const TArray<FWWCut>* Of : { &Cuts, &Gashes })
		for (const FWWCut& Cut : *Of)
		{
			if (&Cut == Own || Cut.Way.B <= 0.f) continue;
			const double Tall = Cut.Way.A * (.4 * Cut.At.A + Cut.Way.B) / Cut.Way.B + FMath::Abs(Cut.Lean) * 1.4 * Cut.At.A;
			if (Cut.At.B + Tall > Under && Cut.At.B - Tall < Over) Others.Add(&Cut);
		}
	for (int32 Id : Ids)
	{
		const FIndex3i T = M.GetTriangle(Id);
		FPoly Whole3;
		for (int32 K = 0; K < 3; K++) Whole3.Add({ M.GetVertex(T[K]), UV->GetElement(T[K]) });
		TArray<FPoly> Left = { Whole3 };
		bool bCut = false;
		if (Side != 0.f)
		{
			const FWWCut& Mid = Cuts[Main()];
			auto Above = [&Mid](const FVector3d& P) { return P.Z - Mid.At.B - Mid.Slant(P.X, P.Y); };
			FPoly Kept = Clip(Whole3, Above, Side);
			if (Kept.Num() != 3 || Above(Whole3[0].P) * Side < 0 || Above(Whole3[1].P) * Side < 0 || Above(Whole3[2].P) * Side < 0) { bCut = true; Left = { Kept }; }
		}
		for (const FWWCut* Other : Others)
		{
			const FWWCut& Cut = *Other;
			// Its wedge is where both of these are above nothing.
			auto Open1 = [&Cut](const FVector3d& P) { return Cut.Way.A * ((P.X - Cut.At.R) * Cut.Way.R + (P.Y - Cut.At.G) * Cut.Way.G - (Cut.At.A - Cut.Way.B)) / Cut.Way.B; };
			auto Low = [&](const FVector3d& P) { return Open1(P) - (P.Z - Cut.At.B - Cut.Slant(P.X, P.Y)); };
			auto High = [&](const FVector3d& P) { return Open1(P) + (P.Z - Cut.At.B - Cut.Slant(P.X, P.Y)); };
			TArray<FPoly> Next;
			for (const FPoly& P : Left)
			{
				bool bLow = false, bHigh = false; // some of it on the open side of each plane?
				for (const FCorner& Q : P) { bLow |= Low(Q.P) > 0; bHigh |= High(Q.P) > 0; }
				if (!bLow || !bHigh) { Next.Add(P); continue; }
				bCut = true;
				if (FPoly A = Clip(P, Low, -1); A.Num() > 2) Next.Add(A);
				if (FPoly B = Clip(Clip(P, Low, 1), High, -1); B.Num() > 2) Next.Add(B);
			}
			Left = MoveTemp(Next);
		}
		if (!bCut) continue;
		M.RemoveTriangle(Id, false);
		for (const FPoly& P : Left)
		{
			if (P.Num() < 3) continue;
			TArray<int32, TInlineAllocator<8>> V, U;
			for (const FCorner& Q : P) { V.Add(M.AppendVertex(Q.P)); U.Add(UV->AppendElement(Q.UV)); }
			for (int32 K = 1; K + 1 < P.Num(); K++)
				if (const int32 New = M.AppendTriangle(FIndex3i(V[0], V[K], V[K + 1])); New >= 0) UV->SetTriangle(New, FIndex3i(U[0], U[K], U[K + 1]));
		}
	}
}

// The textures of something the player stands in front of, at full size for the next minutes. A mesh made in the game tells
// the texture streamer nothing about itself: its wood, and the bark round it, could stay a flat brown smear.
static void Sharp(UMaterialInterface* M) { if (M) M->SetForceMipLevelsToBeResident(false, false, 180.f); }

// Was: the part that showed it up to now. It takes the new shape in the same frame, so the wound is never without its wood.
UDynamicMeshComponent* AWWResourceNode::Wood(USceneComponent* On, UE::Geometry::FDynamicMesh3&& M, UDynamicMeshComponent* Was)
{
	UE::Geometry::FMeshNormals::InitializeOverlayToPerVertexNormals(M.Attributes()->PrimaryNormals());
	if (Was) { Was->SetMesh(MoveTemp(M)); return Was; }
	auto* F = NewObject<UDynamicMeshComponent>(this);
	F->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	F->SetCastShadow(false);
	F->bAffectDistanceFieldLighting = F->bAffectDynamicIndirectLighting = F->bVisibleInRayTracing = false;
	F->SetupAttachment(On);
	F->RegisterComponent();
	F->SetMesh(MoveTemp(M));
	F->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_CutWood.M_CutWood")));
	Sharp(F->GetMaterial(0));
	for (int32 I : CutSlots) Sharp(Mesh->GetMaterial(I));
	return F;
}

// The wood the cut lays bare, on the stump or on the butt of the trunk: the axe's slope on the side it worked from, and
// torn fibres where the last of the trunk gave way. As wide as the bark is there, all the way round.
UDynamicMeshComponent* AWWResourceNode::Cap(UStaticMeshComponent* On, bool bLog)
{
	using namespace UE::Geometry;
	const int32 Rings = 14;
	const FWWCut& Cut = Cuts[Main()];
	const float R = Cut.At.A, Size = FMath::Max(float(Mesh->GetComponentScale().X), .01f);
	const FVector2D Side(Cut.Way.R, Cut.Way.G);
	auto Height = [&](const FVector2D& Q, float Rho)
	{
		const float Past = float(Q | Side) - (R - Cut.Way.B);
		const float Rough = FMath::PerlinNoise2D(Q * Size * .55) + .6f * FMath::PerlinNoise2D(Q * Size * 1.7);
		if (Past > 0.f) return (bLog ? 1.f : -1.f) * Cut.Way.A * Past / Cut.Way.B + Rough * .35f / Size * (1.f - Rho);
		return (FMath::Max(Rough + .15f, 0.f) * 7.f - 1.f) / Size * (1.f - FMath::Pow(Rho, 6.f)); // splinters, level at the bark
	};
	FDynamicMesh3 M;
	M.EnableAttributes();
	auto* UV = M.Attributes()->PrimaryUV();
	auto Point = [&](float Rho, int32 I)
	{
		const float A = 2.f * PI * I / GSides;
		const FVector2D Dir(FMath::Cos(A), FMath::Sin(A));
		const double Tilt = Cut.Slant(Cut.At.R + Dir.X, Cut.At.G + Dir.Y); // for each cm outwards
		const float Level = Cut.Rim(Dir, 0.f), Out = Cut.Rim(Dir, Height(Dir * Level, 1.f) + Tilt * Level); // as wide as the bark is where the slope comes out
		const FVector2D Q = Dir * Out * Rho * .998f;
		M.AppendVertex(FVector3d(Cut.At.R + Q.X, Cut.At.G + Q.Y, Cut.At.B + Height(Q, Rho) + Tilt * Out * Rho));
		UV->AppendElement(FVector2f(.5f + .5f * Rho * FMath::Cos(A), .5f + .5f * Rho * FMath::Sin(A)));
	};
	Point(0, 0);
	for (int32 K = 1; K <= Rings; K++) for (int32 I = 0; I < GSides; I++) Point(float(K) / Rings, I);
	auto Tri = [&](int32 A, int32 B, int32 C)
	{
		const FIndex3i T = bLog ? FIndex3i(A, B, C) : FIndex3i(A, C, B); // seen from below on the log, from above on the stump
		const int32 Id = M.AppendTriangle(T);
		if (Id >= 0) UV->SetTriangle(Id, T);
	};
	auto At = [&](int32 K, int32 I) { return K == 0 ? 0 : 1 + (K - 1) * GSides + I % GSides; };
	for (int32 I = 0; I < GSides; I++)
	{
		Tri(0, At(1, I), At(1, I + 1));
		for (int32 K = 1; K < Rings; K++) { Tri(At(K, I), At(K + 1, I), At(K + 1, I + 1)); Tri(At(K, I), At(K + 1, I + 1), At(K, I + 1)); }
	}
	Trim(M, &Cut, 0.f);
	return Wood(On, MoveTemp(M));
}

// Turns the standing (or just loaded) tree into its own stump. False when its bark has no twin that can be cut.
bool AWWResourceNode::Stump()
{
	if (!HasActorBegunPlay() || RequiredTool != EWWTool::Axe || TrunkRadius <= 0.f || !FullMesh) return false;
	if (Whole.IsEmpty())
	{
		if (Blow.IsZero()) // felled in a save older than the place of the cut: at the hip, from the south
		{
			const float Up = 85.f / FMath::Max(float(GetActorScale3D().Z), .01f);
			Blow = FVector(Trunk->GetRelativeLocation().X - TrunkRadius, Trunk->GetRelativeLocation().Y, Up);
		}
		if (Mesh->GetStaticMesh() != FullMesh) Mesh->SetStaticMesh(FullMesh);
		if (!Open()) return false;
	}
	if (CutSkins.IsEmpty()) return false;
	if (Cuts.IsEmpty()) NewCut(Blow).Blows = Hits;
	auto* Gone = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_Gone.M_Gone"));
	if (!Gone) return false;
	HitsLeft = 0;
	Deepen();
	for (auto& F : Faces) if (F) F->DestroyComponent();
	Faces.Reset();
	if (Nicks) Nicks->DestroyComponent();
	const FWWCut& Cut = Cuts[Main()];
	for (auto& Skin : CutSkins) Skin->SetScalarParameterValue("Keep", -1.f);
	for (int32 I = 0; I < Cuts.Num(); I++) if (I != Main()) for (bool bUpper : { true, false }) Faces.Add(Face(Mesh, I, bUpper, -1.f)); // the marks lower down stay on the stump
	Nicks = GashFaces(Mesh, -1.f);
	for (int32 I = 0; I < Mesh->GetNumMaterials(); I++) if (!CutSlots.Contains(I)) Mesh->SetMaterial(I, Gone); // needles and twigs went with the crown
	StumpTop = Cap(Mesh, false);
	Mesh->SetVisibility(true);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// It is in the way up to the cut, and no further.
	const float Tall = FMath::Max(Cut.At.B * .5f, Cut.At.A);
	Trunk->SetCapsuleSize(Cut.At.A, Tall);
	Trunk->SetRelativeLocation(FVector(Cut.At.R, Cut.At.G, Cut.At.B - Tall));
	Trunk->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	bStump = true;
	return true;
}

// The trunk meets the ground, another tree, a rock, a wall. The first hard meeting once it is well over is the landing:
// its weight is heard and felt, bark and twigs jump along it.
void AWWResourceNode::LogHit(UPrimitiveComponent* Self, AActor* Other, UPrimitiveComponent* OtherPart, FVector Impulse, const FHitResult& Hit)
{
	if (Body && Body->IsSimulatingPhysics() && Body->GetUpVector().Z < .55f && Impulse.Size() > Body->GetMass() * 120.f) Thud();
}

void AWWResourceNode::Thud()
{
	if (Landed >= 0.f || !Body) return;
	Landed = 0.f;
	if (!LooseTrunk()) { Body->SetAngularDamping(1.5f); Body->SetLinearDamping(.3f); } // the branches dig in
	const FVector Up = Body->GetUpVector(), Middle = Body->GetComponentLocation();
	const float Half = Body->GetScaledCapsuleHalfHeight();
	const FVector Crown = Middle + Up * Half * .5f;
	// The weight is heard where the trunk lies, the needles and the branches out where the crown came down.
	const float Deep = FMath::GetMappedRangeValueClamped(FVector2f(18.f, 95.f), FVector2f(1.05f, .72f), Body->GetScaledCapsuleRadius());
	Say(FallSounds, Middle, 1.3f, Deep, true);
	Say(LeafSounds, Crown, 1.3f, .8f, true);
	Say(BranchSounds, Crown, .9f, Deep, true);
	Say(BranchSounds, Middle + Up * Half * .8f, .6f, Deep * 1.2f, true);
	for (float Far : { -.5f, 0.f, .5f })
		{
			const FVector At = Middle + Up * Far * Half;
			const double Level = AWWIsland::Over(this, FVector(At.X, At.Y, At.Z - Body->GetScaledCapsuleRadius() - 40.));
			if (Level <= AWWIsland::Nowhere) continue;
			Say(SplashSounds, At, 1.4f, .85f, true);
			AWWIsland::Splash(this, FVector(At.X, At.Y, Level + 4.), 14, 2.2f);
			break;
		}
	for (float Far : { -.8f, -.5f, -.2f, .1f, .4f, .7f })
	{
		const FVector At = Middle + Up * Far * Half + FVector(0, 0, 30);
		Throw(At, FVector::UpVector, 5, FLinearColor(.12f, .075f, .045f), .5f, 1.4f, 260.f, 2.6f);
		Throw(At, FVector::UpVector, 8, FLinearColor(.2f, .27f, .1f), .08f, .25f, 320.f, 1.8f);
	}
	Throw(Crown, FVector::UpVector, 7, FLinearColor(.16f, .11f, .07f), .5f, 1.3f, 560.f, 3.f); // twigs, high over the crown
	Rain(Crown + FVector(0, 0, 230), 260.f, 26, .8f);
	Roll(.3f);
	Shatter();
	if (auto* Game = Watcher()) Game->Startle(Crown);
	UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree landed %.1f s after the last blow, its middle %.0f cm from the stump"), Falling, FVector::Dist2D(Middle, RestLocation));
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
		if (AWWCharacter* C = Cast<AWWCharacter>(PC->GetPawn()))
		{
			if (FVector::Dist(C->GetActorLocation(), Middle) < 2500.f) C->Jolt(9.f);
			if (C->Genesis) C->Genesis->Crush(Middle - Up * Half, Middle + Up * Half, Body->GetScaledCapsuleRadius());
		}
}

// The ground answers: a low wide roll of dust goes out from under the tree to both sides and hangs there for some seconds. Of snow, where it lies in snow.
void AWWResourceNode::Roll(float Out)
{
	const auto* Game = Watcher();
	if (!Game || !Body || !FullMesh) return;
	const FVector Up = Body->GetUpVector(), Side = (FVector::UpVector ^ Up).GetSafeNormal2D();
	const float Half = Body->GetScaledCapsuleHalfHeight(), Stout = Body->GetScaledCapsuleRadius();
	const float Wide = FMath::Clamp(float(FMath::Min(FullMesh->GetBounds().BoxExtent.X, FullMesh->GetBounds().BoxExtent.Y) * RestScale.X), Stout + 50.f, 420.f);
	for (float Far : { -.55f, -.05f, .4f, .8f })
		for (float Hand : { -1.f, 1.f })
		{
			FVector At = Body->GetComponentLocation() + Up * (Far + FMath::FRandRange(-.12f, .12f)) * Half + Side * Hand * Wide * Out * (Far > 0.f ? 1.f : .5f);
			const double Floor = Game->Land(At).Z;
			if (Floor < -1000000. || FMath::Abs(At.Z - Floor) > 600. || AWWIsland::Over(this, FVector(At.X, At.Y, Floor)) > AWWIsland::Nowhere) continue;
			At.Z = Floor + 22.;
			WWPuff(this, At, Game->GroundAt(At) == 7 ? FLinearColor(.86f, .89f, .93f, .15f) : FLinearColor(.45f, .39f, .3f, .1f), FMath::GetMappedRangeValueClamped(FVector2f(18.f, 95.f), FVector2f(2.f, 3.2f), Stout), 2);
		}
}

// How many boughs it will lose. A thick tree more than a thin one, a palm and a dead one none; and where many trees lie already, few.
void AWWResourceNode::Shatter()
{
	FLinearColor Tint; int32 Sort = 0;
	Due = Snaps = 0; NextSnap = 0.f; bSways = true;
	if (!Log || !FullMesh || !Watcher() || !UGenesisSession::CrownOf(FullMesh->GetName(), Tint, Sort)) return;
	int32 About = 0;
	for (TActorIterator<AWWResourceNode> T(GetWorld()); T; ++T) About += T->Limbs.Num();
	Due = Snaps = FMath::Min(FMath::RoundToInt(FMath::GetMappedRangeValueClamped(FVector2f(14.f, 70.f), FVector2f(5.f, 9.f), Body->GetScaledCapsuleRadius())), FMath::Max(45 - About, 2));
}

// One bough goes, from the top of the crown down to its foot and now on this side, now on that: a crack, splinters, and it is thrown out and tumbles.
void AWWResourceNode::Snap()
{
	const int32 N = Snaps - Due--;
	const auto* Game = Watcher();
	if (!Game || !Body || !Log) return;
	const FVector Up = Body->GetUpVector(), Side = (FVector::UpVector ^ Up).GetSafeNormal2D() * (N % 2 ? 1. : -1.);
	const float Stout = Body->GetScaledCapsuleRadius(), Big = FMath::GetMappedRangeValueClamped(FVector2f(18.f, 95.f), FVector2f(.8f, 1.35f), Stout);
	const float Far = FMath::Lerp(.9f, -.25f, Snaps > 1 ? float(N) / (Snaps - 1) : 0.f) + FMath::FRandRange(-.06f, .06f); // of the half length, from the middle
	const FVector Size = FullMesh->GetBounds().BoxExtent;
	const double Wide = FMath::Min(Size.X, Size.Y) * RestScale.X * (.85 - .4 * Far);
	FVector At = Body->GetComponentLocation() + Up * Far * Body->GetScaledCapsuleHalfHeight() + Side * FMath::Min(Wide * FMath::FRandRange(.3f, .6f), 260.);
	const double Floor = Game->Land(At).Z;
	if (Floor < -1000000. || AWWIsland::Over(this, FVector(At.X, At.Y, Floor + 50.)) > AWWIsland::Nowhere) return; // over water: the splash is enough
	At.Z = FMath::Max(At.Z, Floor) + FMath::FRandRange(40.f, 100.f);
	const float Deep = FMath::GetMappedRangeValueClamped(FVector2f(18.f, 95.f), FVector2f(1.25f, .85f), Stout);
	Say(BranchSounds, At, FMath::FRandRange(.35f, .7f), Deep * FMath::FRandRange(.9f, 1.3f), true);
	Throw(At, FVector::UpVector, 3, FLinearColor(.72f, .54f, .31f), .25f, .6f, 300.f, 2.2f);
	Rain(At, 90.f, 4, 0.f);
	// Its own bough, tip along X. Without one (Tools/limb_import.py has not run) the whole tree made as small as a bough: the same wood and the same leaves.
	UStaticMesh* Shape = Boughs.IsEmpty() ? FullMesh.Get() : Boughs[FMath::RandHelper(Boughs.Num())].Get();
	const bool bOwn = Shape != FullMesh;
	const FBoxSphereBounds Box = Shape->GetBounds();
	const double Scale = bOwn ? RestScale.X * FMath::FRandRange(.8f, 1.05f) : 125. * Big / FMath::Max(Box.BoxExtent.Z, 1.);
	const FVector Reach = Box.BoxExtent * Scale;
	const FVector Way = (Side + Up * FMath::FRandRange(.3f, 1.2f) + FVector(0, 0, FMath::FRandRange(-.1f, .4f))).GetSafeNormal();
	const FQuat Face = (bOwn ? FRotationMatrix::MakeFromXZ(Way, FVector::UpVector) : FRotationMatrix::MakeFromZX(Way, FVector::UpVector)).ToQuat() * FQuat(bOwn ? FVector::ForwardVector : FVector::UpVector, FMath::FRandRange(-1.f, 1.f));
	// The body is the wood and not the leaves: flat, so that it lies and does not roll, and the leaves are pressed into the grass under it.
	auto* Wood1 = NewObject<UBoxComponent>(this);
	Wood1->SetBoxExtent(bOwn ? FVector(Reach.X * .85, FMath::Max(Reach.Y * .4, 6.), FMath::Max(Reach.Z * .25, 5.)) : FVector(FMath::Max(Reach.X * .25, 5.), FMath::Max(Reach.Y * .4, 6.), Reach.Z * .85));
	Wood1->SetMobility(EComponentMobility::Movable);
	Wood1->SetUsingAbsoluteLocation(true); Wood1->SetUsingAbsoluteRotation(true); Wood1->SetUsingAbsoluteScale(true);
	Wood1->SetupAttachment(Mesh);
	Wood1->SetCollisionProfileName(TEXT("PhysicsActor"));
	for (ECollisionChannel Free : { ECC_Pawn, ECC_Camera, ECC_Visibility, ECC_Destructible, ECC_PhysicsBody, ECC_Vehicle }) Wood1->SetCollisionResponseToChannel(Free, ECR_Ignore); // the ground and what is built, nothing else
	Wood1->SetGenerateOverlapEvents(false);
	Wood1->SetCanEverAffectNavigation(false);
	Wood1->RegisterComponent();
	Wood1->SetWorldLocationAndRotation(At + Way * Reach.GetMax() * .5, Face);
	auto* Bough = NewObject<UStaticMeshComponent>(this);
	Bough->SetStaticMesh(Shape);
	for (int32 K = 0; K < Shape->GetStaticMaterials().Num(); K++) // what this very tree wears, by the material both have
		for (int32 J = 0; J < FullMesh->GetStaticMaterials().Num(); J++)
			if (bOwn ? Shape->GetMaterial(K) == FullMesh->GetMaterial(J) : K == J) { if (auto* Worn = Whole.IsValidIndex(J) && Whole[J] ? Whole[J].Get() : CutSlots.Contains(J) ? nullptr : Log->GetMaterial(J)) Bough->SetMaterial(K, Worn); break; }
	Bough->SetMobility(EComponentMobility::Movable);
	Bough->SetCollisionProfileName(TEXT("NoCollision"));
	Bough->SetupAttachment(Wood1);
	Bough->SetRelativeScale3D(FVector(Scale));
	Bough->SetRelativeLocation(-Box.Origin * Scale);
	Bough->RegisterComponent();
	WWNearMask(Bough, true);
	Wood1->SetUseCCD(true); // the ground is a skin
	Wood1->SetPhysMaterialOverride(WWDull(this, .85f, .06f));
	Wood1->SetSimulatePhysics(true);
	Wood1->SetMassOverrideInKg(NAME_None, FMath::Clamp(float(Reach.GetMax()) * .12f, 6.f, 60.f));
	Wood1->SetLinearDamping(.35f); Wood1->SetAngularDamping(1.1f); // the leaves are a sail
	Wood1->SetPhysicsMaxAngularVelocityInRadians(6.f);
	if (auto* Its = Wood1->GetBodyInstance()) Its->SetMaxDepenetrationVelocity(120.f); // begun in a bank it comes out of it, it is not shot out
	Wood1->SetPhysicsLinearVelocity(Side * FMath::FRandRange(110.f, 290.f) + Up * FMath::FRandRange(40.f, 200.f) + FVector(0, 0, FMath::FRandRange(170.f, 380.f)));
	Wood1->SetPhysicsAngularVelocityInRadians(Up * (N % 2 ? 1.f : -1.f) * FMath::FRandRange(.8f, 2.8f) + FMath::VRand() * FMath::FRandRange(.5f, 2.f));
	Limbs.Add(Wood1); Calm.Add(0.f);
}

// They tumble, slide and lie still; then they are no bodies any more and cost nothing. They go when the trunk goes.
void AWWResourceNode::Tumble(float Dt, bool bSinks)
{
	const auto* Game = Watcher();
	for (int32 I = 0; I < Limbs.Num(); I++)
	{
		auto* L = Limbs[I].Get();
		if (!L) continue;
		if (L->IsSimulatingPhysics())
		{
			const FVector At = L->GetComponentLocation();
			Calm[I] = L->GetPhysicsLinearVelocity().Size() < 12. && L->GetPhysicsAngularVelocityInRadians().Size() < .35 ? Calm[I] + Dt : 0.f;
			bool bRests = bSinks || Calm[I] > .4f || Landed > 9.f;
			// A long frame, and it is through the ground: laid on it, as the trunk is (Surface).
			if (Game && (bRests || L->GetPhysicsLinearVelocity().Z < -900.))
				if (const FVector Over = Game->Land(At); Over.Z > -1000000. && At.Z < Over.Z - 25.) { L->SetWorldLocation(FVector(At.X, At.Y, Over.Z + 6.), false, nullptr, ETeleportType::TeleportPhysics); bRests = true; }
			if (bRests) { L->SetSimulatePhysics(false); L->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
		}
		if (bSinks) L->AddWorldOffset(FVector(0, 0, -30.f * Dt));
	}
}

// The crown gives as it meets the ground and swings back: it dips and rises, rolls a little about the trunk and is pressed flat, and all of it rings out.
// Only what is drawn moves, the body lies as it fell. A thick one swings less and slower.
void AWWResourceNode::Sway()
{
	constexpr float Long = 2.8f;
	if (!bSways || !Log) return;
	if (Landed >= Long) { bSways = false; Log->SetRelativeTransform(Lay); return; }
	const FVector2f Girth(18.f, 95.f);
	const float Stout = Body->GetScaledCapsuleRadius(), Slim = FMath::GetMappedRangeValueClamped(Girth, FVector2f(1.f, .4f), Stout), Often = FMath::GetMappedRangeValueClamped(Girth, FVector2f(9.f, 5.f), Stout);
	const float Rings = FMath::Exp(-1.8f * Landed) * FMath::Min(1.f, (Long - Landed) / .6f) * Slim, Press = Rings * FMath::Sin(Often * Landed), Turn = Rings * FMath::Sin(Often * .73f * Landed);
	const FQuat Lies = Body->GetComponentQuat();
	const FVector Axis = (FVector::UpVector ^ Lies.UnrotateVector(FVector::DownVector)).GetSafeNormal(), Butt(0, 0, Body->GetScaledCapsuleHalfHeight());
	const FQuat Q = FQuat(Axis.IsZero() ? FVector::RightVector : Axis, FMath::DegreesToRadians(.7f * Press)) * FQuat(FVector::UpVector, FMath::DegreesToRadians(2.4f * Turn));
	const FVector High = (Lies * Lay.GetRotation()).UnrotateVector(FVector::UpVector); // which of the tree's own two sides is up
	const bool bX = FMath::Abs(High.X) > FMath::Abs(High.Y);
	const double Flat = 1. - .13 * Press, Broad = 1. + .05 * Press;
	Log->SetRelativeTransform(FTransform(Q * Lay.GetRotation(), Q.RotateVector(Lay.GetLocation() + Butt) - Butt, Lay.GetScale3D() * FVector(bX ? Flat : Broad, bX ? Broad : Flat, 1.)));
}

// A trunk that comes down on someone. What counts is how fast the wood comes towards him and how heavy it is: a common tree is slow by
// its stump and only shoves him out from under it, further out it falls faster than anyone runs, and a giant hurts wherever it meets him.
// Nobody is left inside the wood: as long as it moves over him he is carried out to the side he is on.
void AWWResourceNode::Strike(const FVector& Up, float Dt)
{
	auto* Man = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Man || !HasAuthority() || Up.Z > .97f) return; // it has hardly begun
	const FVector Middle = Body->GetComponentLocation(), End = Up * Body->GetScaledCapsuleHalfHeight(), Stood = Man->GetActorLocation(), Tall(0, 0, 60);
	FVector OnTree, OnMan;
	FMath::SegmentDistToSegmentSafe(Middle - End, Middle + End, Stood - Tall, Stood + Tall, OnTree, OnMan);
	const double Gap = FVector::Dist(OnTree, OnMan), Room = Body->GetScaledCapsuleRadius() + 40.;
	if (Gap > Room) return;
	FVector Aside = (FVector::UpVector ^ Up).GetSafeNormal2D();
	if (((Stood - OnTree) | Aside) < 0.) Aside = -Aside;
	const FVector Out = Aside * FMath::Min(Room - Gap, 450. * Dt);
	FHitResult Met;
	Man->AddActorWorldOffset(Out, true, &Met);
	if (Met.bBlockingHit) Man->AddActorWorldOffset(FVector::VectorPlaneProject(Out, Met.ImpactNormal) * (1.f - Met.Time), true); // along the slope, or along the wall
	if (bMetMan || Landed > .5f) return;
	const FVector Flow = Body->GetPhysicsLinearVelocityAtPoint(OnTree), To = (OnMan - OnTree).GetSafeNormal();
	const float Fast = To.IsZero() ? Flow.Size() : Flow | To, Force = Fast * FMath::Clamp(Body->GetScaledCapsuleRadius() / 20.f, .7f, 4.f);
	if (Force < 220.f) return;
	bMetMan = true;
	// A common tree must not kill a man in full health, also in hard mode (half as much again): the most it can do goes by its thickness.
	const float Most = FMath::GetMappedRangeValueClamped(FVector2f(30.f, 60.f), FVector2f(45.f, 80.f), Body->GetScaledCapsuleRadius());
	const float Points = FMath::GetMappedRangeValueClamped(FVector2f(220.f, 1500.f), FVector2f(10.f, Most), Force);
	Man->Hurt(Points, Aside * 420.f + FVector(0, 0, 120), OnTree, "Tree");
	UE_LOG(LogTemp, Display, TEXT("GENESIS tree struck the player %.0f cm from its stump at %.0f cm/s, %.0f kg, %.1f s into the fall, up %.2f: %.0f points"), FVector::Dist2D(OnTree, RestLocation), Fast, Body->GetMass(), Falling, Up.Z, Points);
}

// The cut is real: the trunk's material stops drawing a wedge of it (M_Default_Notch, Tools/notch_fx.py) and two faces of
// pale fresh wood close the wound, so it has depth, a silhouette and shadow from any side. A blow marks the tree where the
// edge met it, on whatever side and at whatever height: into a cut that is there already it goes deeper, anywhere else it
// opens its own (sixteen on a tree; after that the nearest takes it). What was struck stays to be seen as long as the tree stands, and on the
// trunk when it comes down: up to 0.9.8 b16 the ninth place took the mark of the weakest away. Every cut has a depth of its own
// and blows in another place add nothing to it: also on a tree whose bark has no twin and shows only a painted mark. Those went by the number
// of blows alone up to 0.8.0, wherever they landed.
// ponytail: blows left are not replicated, so a co-op client would see the depth lag; replicate HitsLeft when co-op is done.
void AWWResourceNode::Carve(FVector At, FVector Flat)
{
	if (RequiredTool != EWWTool::Axe || bSpent || At.IsZero() || !Mesh->GetStaticMesh()) return;
	const FVector P = Mesh->GetComponentTransform().InverseTransformPosition(At), Scale = Mesh->GetComponentScale();
	if (Whole.IsEmpty()) { Blow = P; Open(); }
	int32 Into = Meets(P, false);
	if (Into == INDEX_NONE && Cuts.Num() >= Slots) Into = Meets(P, true);
	Cleave(P, Into, [&](const FWWCut& Cut) { return LeanOf(Cut, Flat); });
	if (FParse::Param(FCommandLine::Get(), TEXT("wwaxetest")))
		UE_LOG(LogTemp, Display, TEXT("AxeQA hit %s slot %d count %d height %.2f local %.2f"), *At.ToString(), Last, Cuts.Num(), P.Z, Cuts[Last].At.B);
	Deepen(Last);
}

// The cut that a blow at P goes into, or INDEX_NONE where it opens one of its own. bNearest: the one next to it, however far off.
int32 AWWResourceNode::Meets(const FVector& P, bool bNearest) const
{
	const FVector Scale = Mesh->GetComponentScale();
	// A giant is more than a metre thick: a hand up, down or aside is still the same notch, or nobody who keeps the button down would ever get through it.
	const bool bGiant = Hits > 10;
	int32 Best = INDEX_NONE;
	double Least = 1.e12;
	for (int32 I = 0; I < Cuts.Num(); I++)
	{
		const FWWCut& Cut = Cuts[I];
		const double Angle = FMath::Acos(FMath::Clamp(MouthWay(Cut, P) | FVector2D(Cut.Way.R, Cut.Way.G), -1., 1.));
		const double Tall = FMath::Abs((P.Z - Cut.At.B - Cut.Slant(P.X, P.Y)) * Scale.Z), Arc = Angle * Cut.At.A * FMath::Abs(Scale.X);
		// What meets the open mouth, or its lip, goes into that notch: the bark that is felt there is gone already.
		const double Agape = .7 * FMath::Acos(FMath::Clamp(1. - Cut.Way.B / FMath::Max(double(Cut.At.A), .01), -1., 1.));
		const bool bHere = Tall <= FMath::Max(Cut.Way.A * FMath::Abs(Scale.Z), 4.) + (bGiant ? 20. : 3.) && (Angle < Agape || (Angle < .65 && Arc <= (bGiant ? 25. : 10.)));
		if ((bHere || bNearest) && Tall * Tall + Arc * Arc < Least) { Least = Tall * Tall + Arc * Arc; Best = I; }
	}
	return Best;
}

// What one blow at P does to the trunk, now or in a tree that is loaded. Into: the cut it goes into, or INDEX_NONE for one of its own.
// Slant says how much its blade rises there.
void AWWResourceNode::Cleave(const FVector& P, int32 Into, TFunctionRef<float(const FWWCut&)> Slant)
{
	const bool bNew = Into == INDEX_NONE, bAstray = !bNew && Meets(P, false) != Into; // there was no room for a cut where it struck
	if (bNew) { NewCut(P); Into = Cuts.Num() - 1; }
	Last = Into;
	FWWCut& Cut = Cuts[Into];
	FWWCut Here = Cut; // this blow by itself
	const FVector2D To = MouthWay(Cut, P);
	if (!bNew) { Here.Way.R = To.X; Here.Way.G = To.Y; }
	const float Own = Slant(Here);
	if (Struck.Num() < 64) Struck.Add({ P, Own, Into });
	if (bNew) Cut.Lean = bSlants ? Own : 0.f; // the first blow in a place leaves the slant of its blade
	if (bNew || bAstray)
	{
		Cut.Blows++;
		Grown(Cut);
		if (CutSkins.IsEmpty() || bAstray) Paint(bNew ? Into : INDEX_NONE, P, Own);
		return;
	}
	// Every blow in the same cut pulls its mouth a little to where that blow came in, and the mouth takes the middle of the slants that made it,
	// as a woodsman's does. Each blow's own is left beside it, and so is what the mouth was before, where the new one does not cover it.
	FWWCut Before = Cut;
	const FVector2D Was(Cut.Way.R, Cut.Way.G);
	if (const FVector2D Now = (Was * Cut.Blows + To).GetSafeNormal(); (Was | To) > 0.f && !Now.IsZero()) { Cut.Way.R = Now.X; Cut.Way.G = Now.Y; }
	if (bSlants) Cut.Lean = (Cut.Lean * Cut.Blows + Own) / (Cut.Blows + 1);
	Cut.Blows++;
	Grown(Cut);
	if (CutSkins.IsEmpty()) { Paint(Into, P, Own); return; }
	if (!bSlants) return;
	if (!Swallowed(Before) && !Keep(FWWCut(Before))) { Cut.Way.R = Before.Way.R; Cut.Way.G = Before.Way.G; Cut.Lean = Before.Lean; } // it grows where it is: that covers what was there
	Here.At = Cut.At; Here.Way.B = Cut.Way.B; Here.Way.A = Cut.Way.A;
	Gash(Here, P, Own);
}

// Has a mark gone into the open cuts, so that there is no bark left with it on? Felt along both its lips, near the edge.
bool AWWResourceNode::Swallowed(const FWWCut& Mark) const
{
	const FVector2D Side(Mark.Way.R, Mark.Way.G), Wing(-Side.Y, Side.X);
	const float Wide = FMath::Acos(FMath::Clamp(1.f - Mark.Way.B / FMath::Max(Mark.At.A, .01f), -1.f, 1.f)) * .92f;
	int32 Bare1 = 0;
	for (int32 I = -6; I <= 6; I++) for (const float Lip1 : { -.85f, .85f })
	{
		const float A = Wide * I / 6.f;
		const FVector2D Dir = Side * FMath::Cos(A) + Wing * FMath::Sin(A), Q = Dir * Mark.Rim(Dir, 0.f);
		const double Past = (Q | Side) - (Mark.At.A - Mark.Way.B);
		if (Past <= 0.) continue; // the trunk is hollow there, and the edge has met no bark
		FVector P(Mark.At.R + Q.X, Mark.At.G + Q.Y, 0);
		P.Z = Mark.At.B + Mark.Slant(P.X, P.Y) + Lip1 * Mark.Way.A * Past / Mark.Way.B;
		Bare1 += !Cuts.ContainsByPredicate([&](const FWWCut& Cut) { return Cut.Takes(P); });
	}
	return Bare1 <= 1;
}

// One mark more in the bark. False when every place for one is taken by a mark that can still be seen.
bool AWWResourceNode::Keep(FWWCut&& Mark)
{
	if (Gashes.Num() >= Slots) Gashes.RemoveAll([this](const FWWCut& G) { return Swallowed(G); });
	if (Gashes.Num() >= Slots) return false;
	Gashes.Add(MoveTemp(Mark));
	return true;
}

// A mark that is only painted: on a tree whose bark has no twin that can be cut open, and for a blow the bark has no place left for.
// Which: the cut it belongs to and grows with.
void AWWResourceNode::Paint(int32 Which, const FVector& P, float Rises)
{
	if (GetNetMode() == NM_DedicatedServer) return;
	const FWWCut& Cut = Cuts[Last];
	const FTransform T = Mesh->GetComponentTransform();
	const float Girth = Cut.At.A * float(T.GetScale3D().X), Deep = Which == INDEX_NONE ? .05f : LastDeep();
	const int32 Stage = FMath::Clamp(int32((Deep - .01f) * 3), 0, 2);
	auto* Look = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Props/FX/M_Cut_%d.M_Cut_%d"), Stage, Stage));
	if (!Look) return;
	const FName Whose("Cut", Which + 2);
	UDecalComponent* Mark = nullptr;
	if (Which != INDEX_NONE) for (const auto& D : Marks) if (D && D->ComponentHasTag(Whose)) Mark = D;
	if (!Mark)
	{
		Mark = NewObject<UDecalComponent>(this);
		Mark->SetupAttachment(Mesh);
		Mark->SetUsingAbsoluteScale(true);
		Mark->SetFadeScreenSize(0);
		Mark->ComponentTags.Add(Whose);
		Mark->RegisterComponent();
		// It lies as the blade did.
		const FVector2D Side = FVector2D(P.X - Cut.At.R, P.Y - Cut.At.G).GetSafeNormal();
		const FVector In = T.TransformVectorNoScale(FVector(-Side.X, -Side.Y, 0)), Square = T.TransformVectorNoScale(FVector(Rises * Side.Y, -Rises * Side.X, 1));
		Mark->SetWorldLocationAndRotation(T.TransformPosition(P), FRotationMatrix::MakeFromXY(In, In ^ Square).ToQuat());
		Marks.Add(Mark);
	}
	Mark->SetDecalMaterial(Look);
	Mark->DecalSize = FVector(FMath::Max(Girth * .9f, 6.f), 11 + 9 * Deep, 6 + 7 * Deep);
	Mark->MarkRenderStateDirty();
}

// Which way the mouth of a cut looks that was struck at P. The edge comes from the striker's right and stops at P, so the wood is open from
// there to the right, where the head of the axe is: a mouth right round P lay for half of it where the blade had never been.
FVector2D AWWResourceNode::MouthWay(const FWWCut& Cut, const FVector& P) const
{
	const FVector2D Out = FVector2D(P.X - Cut.At.R, P.Y - Cut.At.G).GetSafeNormal(), Right(Out.Y, -Out.X);
	const double Turn = FMath::Min(.35, 7. / FMath::Max(double(Cut.At.A) * Mesh->GetComponentScale().X, 1.));
	return Out * FMath::Cos(Turn) + Right * FMath::Sin(Turn);
}

// The slant of a cut whose mouth looks Cut.Way, made by a blade that goes in square to Flat (in the world).
float AWWResourceNode::LeanOf(const FWWCut& Cut, const FVector& Flat) const
{
	if (Flat.IsNearlyZero()) return 0.f;
	const FTransform T = Mesh->GetComponentTransform();
	FVector N = T.InverseTransformVectorNoScale(Flat);
	if (N.Z < 0.) N = -N;
	const FVector Size1 = T.GetScale3D();
	return float(FMath::Clamp(-(N.Y * Cut.Way.R - N.X * Cut.Way.G) / FMath::Max(N.Z, .1), -.8, .8) * Size1.X / FMath::Max(Size1.Z, .01));
}

// One blow into a cut that is open already: a short gash where the blade went in. In the mouth itself there is no bark left to mark, so
// there it takes the lip: a blow from above the upper one, a level or a rising one the lower.
void AWWResourceNode::Gash(const FWWCut& In, const FVector& P, float Rises)
{
	const FVector Scale = Mesh->GetComponentScale();
	const float Wide = FMath::Max(float(Scale.X), .01f), Tall = FMath::Max(float(Scale.Z), .01f);
	double Over = P.Z - In.At.B; // from the middle of the mouth
	const float Edge1 = In.Way.A * .95f + 2.5f / Tall * FMath::Frac(In.Blows * .618f);
	if (FMath::Abs(Over) < Edge1) Over = Rises < -.3f ? Edge1 : -Edge1; // it falls to the striker's left: struck from above
	FWWCut G = In;
	G.Place = P; G.Lean = Rises; G.Rise = Over; G.At.B = In.At.B + Over;
	const FVector2D Side(G.Way.R, G.Way.G);
	G.At.A = G.Rim(Side, 0.f);
	const float Half = FMath::Min(8.f / Wide, .7f * G.At.A); // the blade is a hand and a half long
	G.Way.B = G.At.A - FMath::Sqrt(FMath::Square(G.At.A) - FMath::Square(Half)) + .5f / Wide;
	G.Way.A = 1.1f / Tall;
	if (!Keep(MoveTemp(G))) Paint(INDEX_NONE, FVector(P.X, P.Y, In.At.B + Over), Rises);
}

// Takes a mesh out of what Lumen's rays can meet. It is drawn and casts its shadow as before.
static void WWOffRays(UStaticMeshComponent* M)
{
	if (!M) return;
	M->bAffectDistanceFieldLighting = M->bAffectDynamicIndirectLighting = M->bVisibleInRayTracing = false;
	M->MarkRenderStateDirty();
}

// The first blow: the bark goes over to its twin that can be cut.
bool AWWResourceNode::Open()
{
	bool Any = false;
	for (int32 I = 0; I < Mesh->GetNumMaterials(); I++)
	{
		UMaterialInterface* Was = Mesh->GetMaterial(I);
		Whole.Add(Was);
		const FString Twin = Was ? Was->GetOutermost()->GetName() + TEXT("_Cut") : FString();
		UMaterialInterface* Cut = !Twin.IsEmpty() && FPackageName::DoesPackageExist(Twin) ? LoadObject<UMaterialInterface>(nullptr, *(Twin + TEXT(".") + FPackageName::GetShortName(Twin))) : nullptr;
		if (!Cut) continue;
		// UE 5.8 and 5.9 can take a masked material for a solid one (Tools/notch_fx.py). Then nothing is cut out of the bark: the bared wood stuck
		// out of it in white shards and the whole pole stood on after the crown had fallen. Better the painted mark and the common stump.
		if (Cut->GetBlendMode() != BLEND_Masked) { UE_LOG(LogTemp, Warning, TEXT("GENESIS tree: %s cannot be cut open, its material is not masked"), *Twin); continue; }
		CutSkins.Add(Mesh->CreateDynamicMaterialInstance(I, Cut)); CutSlots.Add(I);
		Any = true;
	}
	if (!Any) { Heal(); Whole.Add(nullptr); return false; } // this kind of tree has no twin: the old painted mark stays in charge
	// Lumen knows a trunk as one closed body: neither its distance field nor its ray tracing shape has the notch in it. The bared wood lies inside
	// that body, so no light of the sky reached it, and on the side away from the sun the wound was black (137). A tree that is cut is left out of both.
	WWOffRays(Mesh);
	// Keep the original bark on screen while the renderer creates the masked
    // proxy. This temporary visual has no collision, navigation or gameplay role.
    if(!bSpent && HitsLeft>0 && GetNetMode()!=NM_DedicatedServer && Mesh->GetStaticMesh())
    {
        UStaticMeshComponent* Bark=NewObject<UStaticMeshComponent>(this);
        Bark->SetMobility(EComponentMobility::Movable);
        Bark->SetCanEverAffectNavigation(false);
        Bark->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Bark->SetGenerateOverlapEvents(false);
        Bark->SetStaticMesh(Mesh->GetStaticMesh());
        Bark->SetupAttachment(Mesh);
        for(int32 I=0;I<Whole.Num();++I)if(Whole[I])Bark->SetMaterial(I,Whole[I]);
        WWOffRays(Bark);
        Bark->RegisterComponent();
        FTimerHandle Timer;
        auto Ready=FTimerDelegate::CreateWeakLambda(Bark,[this,Bark,Start=GFrameCounter]()
        {
            if(bSpent || !Mesh || Mesh->GetStaticMesh()!=Bark->GetStaticMesh() ||
               GFrameCounter>Start+120 || (GFrameCounter>Start+1 && Mesh->GetSceneProxy() && !Mesh->IsPSOPrecaching()))
            {
                // DestroyComponent invalidates this weak timer. Clearing it here would free its own captures mid-call.
                Bark->DestroyComponent();
            }
        });
        GetWorldTimerManager().SetTimer(Timer,Ready,.016f,true);
    }
    WWNearMask(Mesh, false); // the notch and the stump are cut out by a mask, and have to be seen from afar
	float Known = 0.f; bSlants = CutSkins[0]->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Slants")), Known) && Known > .5f;
	Slots = Known > 15.5f ? 16 : 8; // the material says how many it takes; one made before 0.9.8 b17 takes eight
	return true;
}

// A cut with no depth yet, its mouth where the edge met the bark.
FWWCut& AWWResourceNode::NewCut(FVector Place)
{
	TrueTrunk();
	FWWCut& Cut = Cuts.AddDefaulted_GetRef();
	Cut.Place = Place;
	// The trunk's axis and thickness are the collision's, which were measured from the mesh.
	Cut.At = FLinearColor(Trunk->GetRelativeLocation().X, Trunk->GetRelativeLocation().Y, Place.Z, FMath::Max(TrunkRadius, 6.f));
	const FLinearColor Told = Cut.At;
	if (const bool bFelt = MeasureCut(Cut); !bFelt || !Lies(Cut))
	{
		// Not the wood that was struck: look for that from the blow.
		const FWWCut First = Cut;
		if (Seek(Cut))
		{
			const FLinearColor Rough = Cut.At;
			if (!MeasureCut(Cut, 1.7f) || !Lies(Cut))
			{
				if (bFelt) Cut = First;
				else // too knotty to be felt out: a round stem behind the blow
				{
					Cut.At = Rough; Cut.At.A = FMath::Max(Cut.At.A, 3.f);
					Cut.Around.Init(Cut.At.A, 3 * GSides);
				}
			}
		}
		else if (!bFelt) { Cut.At = Told; Cut.Around.Init(Told.A, 3 * GSides); }
	}
	FVector2D Side = MouthWay(Cut, Place);
	if (Side.IsZero()) Side = FVector2D(1, 0);
	Cut.Way = FLinearColor(Side.X, Side.Y, 0, 0);
	Bare(Cut);
	return Cut;
}

// The skirt of the roots stands round the foot of the trunk and is not cut by the notch: struck there, the stump was a tube in a loose ring.
// It goes down to under the lip of the cut.
void AWWResourceNode::Bare(const FWWCut& Cut)
{
	if (!Feet || !Feet->GetStaticMesh()) return;
	FVector Size = Feet->GetComponentScale();
	const FBoxSphereBounds Box = Feet->GetStaticMesh()->GetBounds();
	const double High = Box.Origin.Z + Box.BoxExtent.Z, Under = Mesh->GetComponentTransform().TransformPosition(FVector(Cut.At.R, Cut.At.G, Cut.At.B)).Z - 14. - Feet->GetComponentLocation().Z;
	if (High <= 0. || Under >= High * Size.Z) return;
	if (Skirt <= 0.f) Skirt = Size.Z;
	Size.Z = FMath::Max(Under / High, Skirt * .3);
	Feet->SetWorldScale3D(Size);
}

// The deepest: where it will break.
int32 AWWResourceNode::Main() const
{
	int32 Best = 0;
	for (int32 I = 1; I < Cuts.Num(); I++) if (Cuts[I].Way.B * Cuts[Best].At.A > Cuts[Best].Way.B * Cuts[I].At.A) Best = I;
	return Best;
}

void AWWResourceNode::Tell(UMaterialInstanceDynamic* Skin) const
{
	for (int32 I = 0; I < Slots; I++)
	{
		Skin->SetVectorParameterValue(*FString::Printf(TEXT("CutAt%d"), I), Cuts.IsValidIndex(I) ? Cuts[I].At : FLinearColor(0, 0, 0, 0));
		Skin->SetVectorParameterValue(*FString::Printf(TEXT("CutWay%d"), I), Cuts.IsValidIndex(I) ? Cuts[I].Way : FLinearColor(0, 0, 0, 0));
	}
	if (!Cuts.IsEmpty()) Skin->SetScalarParameterValue("KeepAt", Cuts[Main()].At.B);
	if (!bSlants) return;
	auto Slope = [](const FWWCut& Cut) { return FVector2D(-Cut.Lean * Cut.Way.G, Cut.Lean * Cut.Way.R); }; // how much it rises along x and y
	for (int32 I = 0; I < Slots; I++)
	{
		Skin->SetVectorParameterValue(*FString::Printf(TEXT("GashAt%d"), I), Gashes.IsValidIndex(I) ? Gashes[I].At : FLinearColor(0, 0, 0, 0));
		Skin->SetVectorParameterValue(*FString::Printf(TEXT("GashWay%d"), I), Gashes.IsValidIndex(I) ? Gashes[I].Way : FLinearColor(0, 0, 0, 0));
	}
	for (int32 I = 0; I < Slots; I += 2) for (const auto& [Name, Of] : { TPair<const TCHAR*, const TArray<FWWCut>*>(TEXT("CutLean"), &Cuts), TPair<const TCHAR*, const TArray<FWWCut>*>(TEXT("GashLean"), &Gashes) })
	{
		const FVector2D A = Of->IsValidIndex(I) ? Slope((*Of)[I]) : FVector2D::ZeroVector, B = Of->IsValidIndex(I + 1) ? Slope((*Of)[I + 1]) : FVector2D::ZeroVector;
		Skin->SetVectorParameterValue(*FString::Printf(TEXT("%s%d"), Name, I / 2), FLinearColor(A.X, A.Y, B.X, B.Y));
	}
	if (Cuts.IsEmpty()) return;
	const FVector2D Main1 = Slope(Cuts[Main()]); // the trunk parts along the slant of its deepest cut
	Skin->SetVectorParameterValue("KeepLean", FLinearColor(Main1.X, Main1.Y, Cuts[Main()].At.R, Cuts[Main()].At.G));
}

// The wounds as deep as the blows so far have made them: the first goes in a hand's breadth, and all of a tree's blows in
// one place leave a fifth of the trunk holding.
float AWWResourceNode::DepthOf(const FWWCut& Cut, int32 Blows) const
{
	const float Size = FMath::Max(float(Mesh->GetComponentScale().X), .01f);
	const float First = FMath::Min(.4f * Cut.At.A, 9.f / Size), Full = 1.6f * Cut.At.A;
	return FMath::Min(Full, First + (Full - First) * FMath::Max(Blows - 1, 0) / FMath::Max(Hits - 1, 1));
}

// What still holds at the deepest cut. Every other one at that height takes its own wood from it too, from whatever side it came; marks higher
// or lower take nothing, however many there are.
float AWWResourceNode::Held(int32 More) const
{
	const int32 M = Main(), N = 24;
	int32 All = 0, Wood = 0;
	for (int32 X = -N; X <= N; X++) for (int32 Y = -N; Y <= N; Y++)
	{
		const FVector2f P(float(X) / N, float(Y) / N);
		if (P.SizeSquared() > 1.f) continue;
		All++;
		bool bGone = false;
		for (int32 I = 0; I < Cuts.Num() && !bGone; I++)
		{
			const FWWCut& Cut = Cuts[I];
			if (I != M && FMath::Abs(Cut.At.B - Cuts[M].At.B) > Cut.Way.A + Cuts[M].Way.A) continue;
			bGone = P.X * Cut.Way.R + P.Y * Cut.Way.G > 1.f - (I == M ? DepthOf(Cut, Cut.Blows + More) : Cut.Way.B) / Cut.At.A;
		}
		Wood += !bGone;
	}
	return float(Wood) / All;
}

int32 AWWResourceNode::Left() const
{
	// One cut worked four fifths through leaves a seventh of the trunk, and that much does not carry it.
	int32 More = 0;
	while (More < Hits && Held(More) > .155f) More++;
	return More;
}

void AWWResourceNode::Grown(FWWCut& Cut) const
{
	const FVector Scale = Mesh->GetComponentScale();
	Cut.Way.B = DepthOf(Cut, Cut.Blows);
	Cut.Way.A = OpenTall(Cut.Way.B * FMath::Max(float(Scale.X), .01f)) / FMath::Max(float(Scale.Z), .01f);
}

// Only: the cut the last blow went into. The faces of those it does not reach stay as they are.
void AWWResourceNode::Deepen(int32 Only)
{
	for (FWWCut& Cut : Cuts)
	{
		Grown(Cut);
		UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree cut on %s: at %.1f, radius %.1f, from %.2f %.2f, %d blows, deep %.1f tall %.1f"), *GetName(), Cut.At.B, Cut.At.A, Cut.Way.R, Cut.Way.G, Cut.Blows, Cut.Way.B, Cut.Way.A);
	}
	for (auto& Skin : CutSkins) if (Skin) Tell(Skin);
	if (HitsLeft <= 0 || CutSkins.IsEmpty()) return; // Stump makes its own
	Faces.SetNum(2 * Cuts.Num());
	auto Reach = [](const FWWCut& Cut) { return Cut.Way.A + FMath::Abs(Cut.Lean) * Cut.At.A; };
	for (int32 I = 0; I < Cuts.Num(); I++)
	{
		if (Cuts.IsValidIndex(Only) && I != Only && Faces[2 * I] && FMath::Abs(Cuts[I].At.B - Cuts[Only].At.B) > 1.5f * (Reach(Cuts[I]) + Reach(Cuts[Only])) + 12.f) continue;
		for (int32 Half1 : { 0, 1 }) Faces[2 * I + Half1] = Face(Mesh, I, Half1 == 1, 0.f, Faces[2 * I + Half1]);
	}
	Nicks = GashFaces(Mesh, 0.f, Nicks);
}

// One of the two faces of a wound: from the back of the wedge out to the bark, and no further. Its edge is the outline
// that was felt out (MeasureCut), so nothing stands out past a trunk that is not round.
UDynamicMeshComponent* AWWResourceNode::Face(USceneComponent* On, int32 Which, bool bUpper, float Part, UDynamicMeshComponent* Was)
{
	if (!On || Cuts[Which].Way.B <= 0.f) return Was;
	UE::Geometry::FDynamicMesh3 M;
	M.EnableAttributes();
	if (!Wedge(M, Cuts[Which], bUpper, 24, 6, 40)) return Was;
	Trim(M, &Cuts[Which], Part);
	return Wood(On, MoveTemp(M), Was);
}

// Both sides of all the gashes in one piece, without what the big cuts have taken since.
UDynamicMeshComponent* AWWResourceNode::GashFaces(USceneComponent* On, float Part, UDynamicMeshComponent* Was)
{
	if (!On || (Gashes.IsEmpty() && !Was)) return nullptr;
	UE::Geometry::FDynamicMesh3 M;
	M.EnableAttributes();
	TArray<int32, TInlineAllocator<17>> Starts;
	const float Size = float(Mesh->GetComponentScale().X);
	for (const FWWCut& G : Gashes)
	{
		Starts.Add(M.MaxTriangleID());
		const bool bMouth = G.Way.B * Size > 3.f; // what a whole mouth was before it turned
		for (bool bUpper : { true, false }) Wedge(M, G, bUpper, bMouth ? 16 : 8, bMouth ? 4 : 2, bMouth ? 28 : 12);
	}
	Starts.Add(M.MaxTriangleID());
	for (int32 I = 0; I < Gashes.Num(); I++) Trim(M, &Gashes[I], Part, Starts[I], Starts[I + 1]);
	return M.TriangleCount() || Was ? Wood(On, MoveTemp(M), Was) : nullptr;
}

bool AWWResourceNode::Wedge(UE::Geometry::FDynamicMesh3& M, const FWWCut& Cut, bool bUpper, int32 Across, int32 Rows, int32 Fine) const
{
	using namespace UE::Geometry;
	const int32 First1 = M.MaxVertexID(), FirstUV = M.Attributes()->PrimaryUV()->MaxElementID();
	if (Cut.Way.B <= 0.f) return false;
	const FVector2D Side(Cut.Way.R, Cut.Way.G), Wing(-Side.Y, Side.X);
	const float R = Cut.At.A, Back = R - Cut.Way.B, Out = R * 1.4f, Size = FMath::Max(float(Mesh->GetComponentScale().X), .01f);
	auto Up = [&](float S) { return (bUpper ? 1.f : -1.f) * Cut.Way.A * (S - Back) / Cut.Way.B; };
	auto In = [&](float V, float S) { const FVector2D Q = Wing * V + Side * S; return Q.Size() <= Cut.Rim(Q, Up(S) + Cut.Lean * V); };
	// Along one line towards the mouth: the first and the last place that is wood.
	auto Span = [&](float V, float& From, float& To)
	{
		const int32 N = Fine; int32 First = -1, End = -1;
		auto S = [&](int32 I) { return FMath::Lerp(Back, Out, float(I) / N); };
		for (int32 I = 0; I <= N; I++) if (In(V, S(I))) { if (First < 0) First = I; End = I; }
		if (First < 0) return false;
		auto Edge = [&](float Inside, float Outside) { for (int32 I = 0; I < 8; I++) { const float M = (Inside + Outside) * .5f; (In(V, M) ? Inside : Outside) = M; } return Inside; };
		From = First ? Edge(S(First), S(First - 1)) : Back;
		To = End < N ? Edge(S(End), S(End + 1)) : Out;
		return true;
	};
	float Ends[2] = { 0, 0 }, A, B;
	for (int32 E = 0; E < 2; E++)
	{
		const float Way = E ? 1.f : -1.f;
		const int32 Finest = Fine + 30;
		for (int32 I = Finest; I > 0; I--) if (Span(Way * Out * I / Finest, A, B)) { Ends[E] = Way * Out * I / Finest; break; }
	}
	auto* UV = M.Attributes()->PrimaryUV();
	for (int32 I = 0; I <= Across; I++)
	{
		const float V = FMath::Lerp(Ends[0], Ends[1], .5f - .5f * FMath::Cos(PI * I / Across));
		if (!Span(V, A, B)) A = B = Back;
		for (int32 K = 0; K <= Rows; K++)
		{
			const float S = FMath::Lerp(A, B, float(K) / Rows);
			const FVector2D Q = Wing * V + Side * S;
			const float Rho = Q.Size() / FMath::Max(Cut.Rim(Q, Up(S) + Cut.Lean * V), .01f);
			const float Rough = K && K < Rows ? (FMath::PerlinNoise2D(Q * Size * .55) + .6f * FMath::PerlinNoise2D(Q * Size * 1.7)) * .3f / Size : 0.f;
			M.AppendVertex(FVector3d(Cut.At.R + Q.X, Cut.At.G + Q.Y, Cut.At.B + Up(S) + Cut.Lean * V + Rough * FMath::Min(1.f, (S - Back) * Size / 3.f)));
			const FVector2D To = Q.GetSafeNormal() * Rho * .5;
			UV->AppendElement(FVector2f(.5f + To.X, .5f + To.Y));
		}
	}
	auto Tri = [&](int32 P, int32 Q, int32 S)
	{
		const FIndex3i T = bUpper ? FIndex3i(P, Q, S) : FIndex3i(P, S, Q); // the upper one looks down, the lower one up
		const int32 Id = M.AppendTriangle(FIndex3i(First1 + T.A, First1 + T.B, First1 + T.C));
		if (Id >= 0) UV->SetTriangle(Id, FIndex3i(FirstUV + T.A, FirstUV + T.B, FirstUV + T.C));
	};
	for (int32 I = 0; I < Across; I++)
		for (int32 K = 0; K < Rows; K++)
		{
			const int32 P = I * (Rows + 1) + K, Q = P + Rows + 1;
			Tri(P, P + 1, Q + 1); Tri(P, Q + 1, Q);
		}
	return true;
}

void AWWResourceNode::Wounds(TArray<FVector>& Places, TArray<int32>& Blows, TArray<float>* Leans) const
{
	Places.Reset(); Blows.Reset();
	if (Leans) Leans->Reset();
	for (const FWWCut& Cut : Cuts) { Places.Add(Cut.Place); Blows.Add(Cut.Blows); if (Leans) Leans->Add(Cut.Lean); }
	if (!Leans || Cuts.IsEmpty()) return;
	for (const FWWBlow& B : Struck) { Places.Add(B.Place); Blows.Add(-1 - B.Cut); Leans->Add(B.Rises); }
	if (Paid > 0) { Places.Add(Cuts[0].Place); Blows.Add(0); Leans->Add(float(Paid)); }
}

// A grown fir carries its dead lower branches for years. They stand where the axe goes in, so they would hide the cut.
void AWWResourceNode::Twigs(UStaticMesh* Look, float Turn)
{
	if (Dead || bSpent || !Look || !Cuts.IsEmpty()) return;
	const float Wide = TrunkRadius * GetActorScale3D().X;
	if (Wide < 9.f || Wide > 26.f) return;
	Dead = NewObject<UStaticMeshComponent>(this);
	Dead->SetupAttachment(Mesh);
	Dead->SetMobility(EComponentMobility::Movable);
	Dead->SetStaticMesh(Look);
	Dead->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Dead->SetGenerateOverlapEvents(false);
	Dead->SetCastShadow(false);
	Dead->SetReceivesDecals(false);
	Dead->bVisibleInRayTracing = false;
	Dead->SetCullDistance(4200.f);
	const FVector Own = GetActorScale3D();
	Dead->SetRelativeTransform(FTransform(FRotator(0, Turn, 0), FVector(Trunk->GetRelativeLocation().X, Trunk->GetRelativeLocation().Y, 0), FVector(Wide / 15.f, Wide / 15.f, 1.f) / Own));
	Dead->RegisterComponent();
}
void AWWResourceNode::Strip(bool bLoud)
{
	if (!Dead) return;
	if (bLoud)
	{
		Say(BranchSounds, GetActorLocation() + FVector(0, 0, 150), .4f, 1.25f);
		const FVector Out = GetActorRotation().Vector();
		for (int32 I = 0; I < 3; I++) Throw(GetActorLocation() + FVector(0, 0, 90 + 55 * I), Out.RotateAngleAxis(120.f * I, FVector::UpVector), 5, FLinearColor(.2f, .17f, .13f), .12f, .3f, 160.f, 1.8f);
	}
	Dead->DestroyComponent(); Dead = nullptr;
}

void AWWResourceNode::Wound(const TArray<FVector>& Places, const TArray<int32>& Blows, const TArray<float>& Leans)
{
	if (bSpent || Places.IsEmpty() || !Cuts.IsEmpty() || RequiredTool != EWWTool::Axe) return;
	Strip(false);
	Blow = Places[0];
	Open();
	// The blows are struck once more, each where it was, so every mark is there again and not only the cuts.
	TArray<FWWBlow> Told;
	int32 Given1 = 0;
	bool bEach = false;
	const int32 Count = FMath::Min(Places.Num(), Blows.Num());
	auto Rises = [&](int32 I) { return Leans.IsValidIndex(I) && FMath::IsFinite(Leans[I]) ? FMath::Clamp(Leans[I], -2.f, 2.f) : 0.f; };
	for (int32 I = 0; I < Count; I++)
	{
		if (Blows[I] < 0) { Told.Add({ Places[I], Rises(I), -1 - Blows[I] }); bEach = true; }
		else if (Blows[I] == 0 && Leans.IsValidIndex(I)) Given1 = FMath::Clamp(FMath::RoundToInt32(Leans[I]), 0, YieldPerHit * Hits);
	}
	if (!bEach) // saved before 0.9.8 b17: only how many went into each cut
		for (int32 I = 0; I < Count; I++)
		{
			for (int32 K = 0; K < FMath::Min(Blows[I], 64); K++) Told.Add({ Places[I], Rises(I), I });
			Given1 += YieldPerHit * FMath::Clamp(Blows[I], 0, Hits); // and each had given its wood at once
		}
	for (const FWWBlow& B : Told)
	{
		int32 Into = Cuts.IsValidIndex(B.Cut) ? B.Cut : INDEX_NONE;
		if (Into == INDEX_NONE && Cuts.Num() >= Slots) Into = Meets(B.Place, true);
		Cleave(B.Place, Into, [&B](const FWWCut&) { return B.Rises; });
	}
	for (int32 I = 0; I < Count && I < Cuts.Num(); I++) Cuts[I].Blows = FMath::Clamp(Blows[I], Cuts[I].Blows, 999); // more than are told one by one
	Deepen();
	HitsLeft = FMath::Max(Left(), 1);
	Paid = bEach ? Given1 : FMath::Min(Given1, YieldPerHit * (Hits - 1));
}

// The tree is whole again (or is a stump now): its own materials back, the wound forgotten.
void AWWResourceNode::Heal()
{
	for (int32 I = 0; I < Whole.Num() && I < Mesh->GetNumMaterials(); I++) if (Whole[I]) Mesh->SetMaterial(I, Whole[I]);
	if (const auto* Born = CutSkins.Num() ? Cast<UStaticMeshComponent>(Mesh->GetArchetype()) : nullptr) // whole again: Lumen may meet it as before (WWOffRays)
	{
		Mesh->bAffectDistanceFieldLighting = Born->bAffectDistanceFieldLighting; Mesh->bAffectDynamicIndirectLighting = Born->bAffectDynamicIndirectLighting; Mesh->bVisibleInRayTracing = Born->bVisibleInRayTracing;
		Mesh->MarkRenderStateDirty();
	}
	Whole.Reset(); CutSkins.Reset(); CutSlots.Reset();
	if (StumpTop) { StumpTop->DestroyComponent(); StumpTop = nullptr; }
	if (bStump) // the trunk stands at its full height again
	{
		bStump = false;
		OnConstruction(GetActorTransform());
	}
	if (!bSpent) Blow = FVector::ZeroVector;
	for (auto& F : Faces) if (F) F->DestroyComponent();
	Faces.Reset();
	if (Nicks) { Nicks->DestroyComponent(); Nicks = nullptr; }
	for (auto& D : Marks) if (D) D->DestroyComponent();
	Marks.Reset();
	Cuts.Reset(); Gashes.Reset(); Struck.Reset(); Last = 0;
	if (Feet && Skirt > 0.f)
	{
		const FVector Size = Feet->GetComponentScale();
		Feet->SetWorldScale3D(FVector(Size.X, Size.Y, Skirt));
		Skirt = 0.f;
	}
}

void AWWResourceNode::Released()
{
	if (RequiredTool == EWWTool::Axe && !bSpent) Say(BarkSounds, GetActorLocation() + FVector(0, 0, 130), .45f, 1.25f);
}

// A stump is as wide as the trunk that stood on it, flare and all, whatever size the stump model was made.
void AWWResourceNode::Fit()
{
	if (!HasActorBegunPlay()) return;
	float Part = 1.f;
	if (bSpent && TrunkRadius > 0.f && Mesh->GetStaticMesh() == SpentMesh && SpentMesh)
		Part = FMath::Clamp(TrunkRadius * 1.9f / FMath::Max(1.f, float(FMath::Max(SpentMesh->GetBounds().BoxExtent.X, SpentMesh->GetBounds().BoxExtent.Y))), .05f, 1.f);
	SetActorScale3D(RestScale * Part);
	UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree stump fit: part %.2f of scale %.2f, trunk %.1f, stump extent %s"), Part, RestScale.X, TrunkRadius, SpentMesh ? *SpentMesh->GetBounds().BoxExtent.ToString() : TEXT("-"));
}
