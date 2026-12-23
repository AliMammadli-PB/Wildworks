#include "WWIsland.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Landscape.h"
#include "LandscapeInfo.h"
#include "LandscapeProxy.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Sound/SoundWave.h"
#include "WWResourceNode.h"
#include "WWSound.h"
#include "WWStream.h"

// ---------------------------------------------------------------- what grows where
namespace
{
	enum : uint8 { Hard = 1, Shade = 2, Lies = 4, Clumps = 8, Old = 16, Tree = 32 };
	/** One sort of plant or stone. The land is ruled into squares of Pitch; each may hold one, by the chance its ground gives it. */
	struct FWWKind
	{
		TArray<const TCHAR*> Meshes;  // under /Game/Props: folder/mesh
		float Pitch;                  // cm
		float Want[int32(EWWBiome::Num)]; // sea, beach, vale, old wood, fen, meadow, heath, dry, mountain, snow
		float Small, Big;             // size: times the model's own; above 20 the height in cm
		float Cull;                   // seen this far, cm; 0: from everywhere, and there from the start
		float Slope;                  // the steepest ground it stands on (the Z of its normal)
		float Sink;                   // this far into the ground, cm for a model of its own size
		uint8 Ways;
	};
	const TArray<FWWKind>& Kinds()
	{
		static const TArray<FWWKind> List = {
			// trees
			{ { TEXT("fir_tree_01/SM_Fir_A"), TEXT("fir_tree_01/SM_Fir_B"), TEXT("fir_tree_01/SM_Fir_C") }, 560, { 0, 0, 0, .6f, .1f, .17f, .03f, 0, .05f, .06f }, 900, 2100, 0, .74f, 22, Tree | Shade | Clumps },
			{ { TEXT("fir_tree_01/SM_Fir_A"), TEXT("fir_tree_01/SM_Fir_B") }, 3100, { 0, 0, 0, .4f, 0, .03f, 0, 0, 0, 0 }, 3000, 4500, 0, .86f, 45, Tree | Shade | Old },
			{ { TEXT("quiver_tree_01/quiver_tree_01"), TEXT("quiver_tree_02/quiver_tree_02") }, 1500, { 0, 0, 0, 0, 0, 0, 0, .3f, 0, 0 }, .8f, 1.35f, 0, .8f, 8, Hard | Shade | Clumps },
			{ { TEXT("dead_quiver_trunk/dead_quiver_trunk") }, 3600, { 0, 0, 0, 0, 0, 0, 0, .3f, 0, 0 }, .8f, 1.2f, 40000, .85f, 4, Hard | Shade },
			// big stones
			{ { TEXT("namaqualand_boulder_02/namaqualand_boulder_02"), TEXT("namaqualand_boulder_04/namaqualand_boulder_04"), TEXT("namaqualand_boulder_05/namaqualand_boulder_05") }, 1700, { 0, 0, 0, 0, 0, 0, 0, .3f, 0, 0 }, .9f, 3.2f, 90000, .6f, 18, Hard | Shade | Lies | Clumps },
			{ { TEXT("boulder_01/boulder_01"), TEXT("rock_07/rock_07"), TEXT("rock_09/rock_09") }, 1500, { 0, .06f, 0, .05f, .02f, .03f, .24f, 0, .4f, .2f }, .8f, 2.8f, 90000, .5f, 20, Hard | Shade | Lies | Clumps },
			{ { TEXT("rock_face_01/rock_face_01"), TEXT("rock_face_02/rock_face_02") }, 5200, { 0, 0, 0, 0, 0, 0, .1f, 0, .3f, .16f }, .9f, 1.8f, 160000, .45f, 60, Hard | Shade },
			{ { TEXT("dead_tree_trunk/dead_tree_trunk"), TEXT("dead_tree_trunk_02/dead_tree_trunk_02") }, 2300, { 0, .2f, 0, .16f, .3f, .03f, .02f, 0, .02f, 0 }, .7f, 1.3f, 30000, .8f, 6, Hard | Shade | Lies },
			// what stands to the knee and the shoulder
			{ { TEXT("fir_sapling/SM_FirSapling_A"), TEXT("fir_sapling/SM_FirSapling_B"), TEXT("fir_sapling/SM_FirSapling_C") }, 620, { 0, 0, 0, .3f, .1f, .2f, .06f, 0, .1f, .05f }, 150, 480, 24000, .7f, 6, Shade | Clumps },
			{ { TEXT("rock_moss_set_01/SM_Rock_01"), TEXT("rock_moss_set_01/SM_Rock_03"), TEXT("rock_moss_set_01/SM_Rock_05"), TEXT("rock_moss_set_02/SM_Rock_08"), TEXT("rock_moss_set_02/SM_Rock_10"), TEXT("rock_moss_set_02/SM_Rock_13") }, 700, { 0, 0, 0, .12f, .08f, .05f, .22f, 0, .35f, .1f }, .5f, 1.9f, 22000, .5f, 18, Shade | Lies | Clumps },
			{ { TEXT("shrub_02/shrub_02_a"), TEXT("shrub_02/shrub_02_c"), TEXT("shrub_03/shrub_03_a"), TEXT("shrub_03/shrub_03_c"), TEXT("shrub_04/shrub_04") }, 520, { 0, .02f, 0, .1f, .2f, .16f, .34f, 0, .06f, 0 }, .8f, 1.7f, 9000, .68f, 2, Shade | Clumps },
			{ { TEXT("wild_rooibos_bush/wild_rooibos_bush_a"), TEXT("wild_rooibos_bush/wild_rooibos_bush_c"), TEXT("wild_rooibos_bush/wild_rooibos_bush_e") }, 480, { 0, 0, 0, 0, 0, 0, .03f, .26f, 0, 0 }, .8f, 1.6f, 10000, .7f, 2, Shade | Clumps },
			{ { TEXT("fern_02/SM_Fern_A"), TEXT("fern_02/SM_Fern_B"), TEXT("fern_02/SM_Fern_C"), TEXT("fern_02/SM_Fern_D") }, 190, { 0, 0, 0, .3f, .4f, .02f, 0, 0, 0, 0 }, .8f, 1.7f, 5000, .7f, 2, Clumps },
			{ { TEXT("nettle_plant/nettle_plant_tall_a"), TEXT("nettle_plant/nettle_plant_tall_b"), TEXT("nettle_plant/nettle_plant_medium_a") }, 210, { 0, 0, 0, .03f, .3f, .06f, 0, 0, 0, 0 }, 1.4f, 2.6f, 4200, .7f, 2, Clumps },
			{ { TEXT("dry_branches_medium_01/SM_Branch_A"), TEXT("dry_branches_medium_01/SM_Branch_B"), TEXT("dry_branches_medium_01/SM_Branch_C") }, 520, { 0, .16f, 0, .4f, .2f, .05f, .05f, .06f, .02f, 0 }, .7f, 1.4f, 4600, .7f, 1, Lies },
			{ { TEXT("single_root/single_root"), TEXT("root_cluster_01/root_cluster_01") }, 1300, { 0, .1f, 0, .3f, .25f, 0, 0, 0, 0, 0 }, .6f, 1.1f, 6500, .75f, 2, Lies },
			{ { TEXT("celandine_01/celandine_01_a"), TEXT("celandine_01/celandine_01_c"), TEXT("periwinkle_plant/periwinkle_plant_02"), TEXT("dandelion_01/dandelion_01_b"), TEXT("dandelion_01/dandelion_01_d") }, 130, { 0, 0, 0, .02f, 0, .22f, .02f, 0, 0, 0 }, .9f, 1.6f, 3300, .7f, 2, Clumps },
			{ { TEXT("namaqualand_rocks_01/namaqualand_rocks_02_a"), TEXT("namaqualand_rocks_01/namaqualand_rocks_02_c") }, 420, { 0, .12f, 0, 0, 0, 0, 0, .22f, .05f, 0 }, .7f, 1.6f, 6000, .6f, 3, Lies | Clumps },
			{ { TEXT("crystalline_iceplant/crystalline_iceplant_a"), TEXT("crystalline_iceplant/crystalline_iceplant_d"), TEXT("crystalline_iceplant/crystalline_iceplant_g") }, 260, { 0, .02f, 0, 0, 0, 0, 0, .14f, 0, 0 }, .8f, 1.6f, 4000, .7f, 1, Clumps },
		};
		return List;
	}
	double Wide(const FWWKind& K) { return K.Pitch * FMath::Max(1, FMath::RoundToInt32((K.Cull > 0 ? FMath::Clamp(K.Cull / 2.2f, 3200.f, 20000.f) : 25200.f) / K.Pitch)); } // of one handful

	/** Numbers that hang on the place alone. */
	struct FWWChance
	{
		uint32 S;
		FWWChance(int32 K, int32 I, int32 J) : S(uint32(K) * 0x9E3779B1u ^ uint32(I) * 0x85EBCA77u ^ uint32(J) * 0xC2B2AE3Du) { Next(); Next(); }
		uint32 Next() { S ^= S << 13; S ^= S >> 17; S ^= S << 5; S += 0x6D2B79F5u; return S; }
		float operator()() { uint32 V = Next(); V ^= V >> 15; V *= 0x2C1B3C6Du; V ^= V >> 12; return float(V & 0xFFFFFF) / float(0x1000000); }
		float In(float A, float B) { return A + (B - A) * (*this)(); }
	};

	// The waves: how long (cm), how high (cm), which way they run (degrees; the wind stands in from the west). The same numbers are in the
	// sea's material (Tools/island_build.py), or a swimmer would bob beside the water.
	constexpr double Waves[4][3] = { { 3400, 21, -8 }, { 2100, 12, 24 }, { 1300, 7, -37 }, { 760, 3.2, 11 } };
	constexpr double CX = 6000, CY = 12000, Half = 26000; // Fir Vale has its own wood
}

AWWIsland::AWWIsland()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

AWWIsland* AWWIsland::Of(const UObject* World)
{
	static TWeakObjectPtr<AWWIsland> Last;
	static TWeakObjectPtr<UWorld> Asked; // a map without one is not searched again
	UWorld* W = World ? World->GetWorld() : nullptr;
	if (!W) return nullptr;
	if (Last.IsValid() && Last->GetWorld() == W) return Last.Get();
	if (Asked == W) return nullptr;
	for (TActorIterator<AWWIsland> A(W); A; ++A) { Last = *A; return *A; }
	if (W->HasBegunPlay()) Asked = W;
	return nullptr;
}

uint8 AWWIsland::Read(int32 Map, FVector P) const
{
	const int32 X = FMath::FloorToInt32(P.X / Step) + Side / 2, Y = FMath::FloorToInt32(P.Y / Step) + Side / 2;
	const int32 At = (Map * Side + Y) * Side + X;
	return X < 0 || Y < 0 || X >= Side || Y >= Side || !Maps.IsValidIndex(At) ? 0 : Maps[At];
}

double AWWIsland::Wave(FVector P) const
{
	double Up = 0;
	for (const auto& W : Waves)
	{
		const double K = 2 * PI / W[0], A = FMath::DegreesToRadians(W[2]);
		Up += W[1] * FMath::Sin((P.X * FMath::Cos(A) + P.Y * FMath::Sin(A)) * K - FMath::Sqrt(981. * K) * SeaClock);
	}
	double Floor;
	const double Room = Ground(P.X, P.Y, Floor) ? FMath::Clamp((SeaLevel - Floor) / 320., .12, 1.) : 1.; // the shallows take them down
	return Up * Room * (.5 + 1.5 * Rough);
}

double AWWIsland::Surface(FVector P) const
{
	if (const int32 Lake = Read(3, P); Lake > 0 && Lakes.IsValidIndex(Lake - 1)) return Lakes[Lake - 1].Z;
	return P.Z < SeaLevel + 90 ? SeaLevel + Wave(P) : Nowhere;
}

double AWWIsland::Over(const UObject* World, FVector P)
{
	double Level = Nowhere;
	if (const auto* Brook = AWWStream::Of(World, P)) if (const float Deep = Brook->Depth(P); Deep > 0.f) Level = P.Z + Deep;
	if (const auto* Isle = Of(World)) if (const double Still = Isle->Surface(P); Still > P.Z) Level = FMath::Max(Level, Still);
	return Level;
}

void AWWIsland::Splash(AActor* Whose, FVector At, int32 Drops, float Size)
{
	WWPuff(Whose, At, FLinearColor(.78f, .85f, .88f, .16f), Size, Drops);                // the sheet that is thrown up
	WWPuff(Whose, At, FLinearColor(.92f, .96f, 1.f, .5f), Size * .16f, Drops * 2, 1.f); // and the drops out of it
}

bool AWWIsland::ByLake(FVector P, double Room) const
{
	for (int32 I = 0; I < 9; I++)
	{
		const FVector Q = P + (I ? FRotator(0, 45. * I, 0).Vector() * Room : FVector::ZeroVector);
		if (const int32 Lake = Read(3, Q); Lake > 0 && Lakes.IsValidIndex(Lake - 1) && P.Z - Lakes[Lake - 1].Z < 150. && P.Z > Lakes[Lake - 1].Z - 60.) return true;
	}
	return false;
}

bool AWWIsland::Ground(double X, double Y, double& Z) const
{
	if (!Land.IsValid()) return false;
	const TOptional<float> H = Land->GetHeightAtLocation(FVector(X, Y, 0));
	if (!H.IsSet()) return false;
	Z = H.GetValue();
	return true;
}

// ---------------------------------------------------------------- the water
void AWWIsland::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Lay();
}

void AWWIsland::Lay()
{
	for (auto& S : Sheets) if (S) S->DestroyComponent();
	Sheets.Reset(); Skins.Reset(); Sea = nullptr;
	auto Put = [&](UStaticMesh* M, UMaterialInterface* Mat, FVector At) -> UStaticMeshComponent*
	{
		if (!M || !Mat) return nullptr;
		auto* S = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		S->SetMobility(EComponentMobility::Movable);
		S->SetStaticMesh(M);
		S->SetCastShadow(false);
		S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		S->bReceivesDecals = false;
		S->bAffectDistanceFieldLighting = S->bAffectDynamicIndirectLighting = false;
		S->BoundsScale = 1.02f;
		S->SetupAttachment(RootComponent);
		S->RegisterComponent();
		S->SetWorldLocation(At);
		if (auto* Skin = S->CreateDynamicMaterialInstance(0, Mat)) Skins.Add(Skin);
		Sheets.Add(S);
		return S;
	};
	Sea = Put(SeaSheet, SeaSkin, FVector(0, 0, SeaLevel));
	for (int32 I = 0; I < LakeSheets.Num() && I < Lakes.Num(); I++) Put(LakeSheets[I], LakeSkin, FVector(Lakes[I].X, Lakes[I].Y, Lakes[I].Z));
}

void AWWIsland::BeginPlay()
{
	Super::BeginPlay();
	if (Sheets.IsEmpty()) Lay();
	for (TActorIterator<ALandscapeProxy> A(GetWorld()); A; ++A) if (A->GetLandscapeInfo()) { Land = *A; break; }
	Tiles.SetNum(Kinds().Num());
	const double From = FPlatformTime::Seconds();
	for (int32 K = 0; K < Kinds().Num(); K++)
	{
		if (Kinds()[K].Cull > 0) continue;
		const int32 Most = FMath::CeilToInt32(Side * Step / 2 / Wide(Kinds()[K]));
		for (int32 Y = -Most; Y < Most; Y++) for (int32 X = -Most; X < Most; X++) Plant(K, FIntPoint(X, Y));
	}
	int32 Trees = 0, Handfuls = 0;
	for (const auto& Kind : Tiles) for (const auto& T : Kind) for (const auto& C : T.Value) if (C.IsValid()) { Trees += C->GetInstanceCount(); Handfuls++; }
	UE_LOG(LogTemp, Display, TEXT("WW island: %d trees set out in %d handfuls, %.0f ms; %d beds, %d places, %d lakes, land %s, maps %d"), Trees, Handfuls, 1000 * (FPlatformTime::Seconds() - From), BedAt.Num(), PlaceAt.Num(), Lakes.Num(), Land.IsValid() ? TEXT("found") : TEXT("MISSING"), Maps.Num());
	// The sea is heard from its nearest shore: a slow wash, and the breaking waves over it.
	static const TCHAR* Heard[] = { TEXT("/Game/Audio/sea_wash.sea_wash"), TEXT("/Game/Audio/sea_break.sea_break") };
	for (const TCHAR* Path : Heard)
		if (auto* Wave1 = LoadObject<USoundWave>(nullptr, Path))
		{
			Wave1->bLooping = true;
			auto* V = NewObject<UAudioComponent>(this);
			V->bAutoActivate = false;
			V->SetSound(Wave1);
			V->AttenuationSettings = WWReach(EWWReach::Water);
			V->SetUsingAbsoluteLocation(true);
			V->SetVolumeMultiplier(.001f);
			V->RegisterComponent();
			V->Play();
			Voices.Add(V);
		}
}

void AWWIsland::Tick(float Dt)
{
	Super::Tick(Dt);
	SeaClock += Dt;
	for (auto& S : Skins) if (S) { S->SetScalarParameterValue("Clock", SeaClock); S->SetScalarParameterValue("Rough", Rough); }
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Eye) return;
	const FVector At = Eye->GetCameraLocation();
	// The sheet is fine under the eye and coarse far out, so it goes along. In steps, or its corners would crawl over the waves.
	if (Sea) Sea->SetWorldLocation(FVector(FMath::GridSnap(At.X, 200.), FMath::GridSnap(At.Y, 200.), SeaLevel));
	if ((LookClock -= Dt) <= 0) { LookClock = .3f; Look(At); }
	for (const double Until = FPlatformTime::Seconds() + .0012; !Queue.IsEmpty() && FPlatformTime::Seconds() < Until;)
	{
		const auto Next = Queue.Pop(EAllowShrinking::No);
		if (!Tiles[Next.Key].Contains(Next.Value)) Plant(Next.Key, Next.Value);
	}
	if (Voices.IsEmpty()) return;
	if ((ShoreClock -= Dt) <= 0)
	{
		ShoreClock = .5f; Near = 1e6f;
		for (int32 A = 0; A < 24; A++) for (float Far = 0; Far < FMath::Min(Near, 30000.f); Far += 500 + Far * .06f)
			if (const FVector P = At + FRotator(0, 15.f * A, 0).Vector() * Far; Biome(P) == EWWBiome::Sea) { Near = Far; ShoreAt = FVector(P.X, P.Y, SeaLevel); break; }
	}
	for (int32 I = 0; I < Voices.Num(); I++)
	{
		const float Loud = (I ? .5f + Rough : .8f) * FMath::GetMappedRangeValueClamped(FVector2f(1500.f, I ? 12000.f : 26000.f), FVector2f(1.f, 0.f), Near + .5f * float(FMath::Abs(At.Z - SeaLevel)));
		Voices[I]->SetWorldLocation(FMath::VInterpTo(Voices[I]->GetComponentLocation(), ShoreAt, Dt, 2.f));
		Voices[I]->SetVolumeMultiplier(FMath::Max(.001f, Loud));
	}
}

// ---------------------------------------------------------------- planting
bool AWWIsland::WaitsFor(int32 Kind, FIntPoint Tile, FVector At) const // is the player near enough to see it?
{
	const double W = Wide(Kinds()[Kind]);
	const FBox2D Box(FVector2D(Tile.X, Tile.Y) * W, FVector2D(Tile.X + 1, Tile.Y + 1) * W);
	return Box.ComputeSquaredDistanceToPoint(FVector2D(At)) < FMath::Square(double(Kinds()[Kind].Cull));
}

void AWWIsland::Look(FVector At)
{
	Queue.Reset();
	for (int32 K = 0; K < Kinds().Num(); K++)
	{
		const double Cull = Kinds()[K].Cull, W = Wide(Kinds()[K]);
		if (Cull <= 0) continue;
		for (auto It = Tiles[K].CreateIterator(); It; ++It) // what has been left well behind goes
		{
			const FVector2D Mid = FVector2D(It.Key().X + .5, It.Key().Y + .5) * W;
			if (FVector2D::Distance(Mid, FVector2D(At)) < Cull * 1.2 + W * 1.2) continue;
			for (const auto& C : It.Value()) if (C.IsValid()) C->DestroyComponent();
			It.RemoveCurrent();
		}
		const FIntPoint A(FMath::FloorToInt32((At.X - Cull) / W), FMath::FloorToInt32((At.Y - Cull) / W)), B(FMath::FloorToInt32((At.X + Cull) / W), FMath::FloorToInt32((At.Y + Cull) / W));
		for (int32 Y = A.Y; Y <= B.Y; Y++) for (int32 X = A.X; X <= B.X; X++)
			if (const FIntPoint T(X, Y); !Tiles[K].Contains(T) && WaitsFor(K, T, At)) Queue.Add({ K, T });
	}
	auto Far = [&](const TPair<int32, FIntPoint>& T) { return FVector2D::DistSquared(FVector2D(T.Value.X + .5, T.Value.Y + .5) * Wide(Kinds()[T.Key]), FVector2D(At)); };
	Queue.Sort([&](const TPair<int32, FIntPoint>& A, const TPair<int32, FIntPoint>& B) { return Far(A) > Far(B); }); // the nearest is taken from the end
}

void AWWIsland::Settle(FVector At)
{
	if (Tiles.IsEmpty()) return;
	Look(At);
	while (!Queue.IsEmpty()) { const auto Next = Queue.Pop(EAllowShrinking::No); Plant(Next.Key, Next.Value); }
}

void AWWIsland::Plant(int32 Kind, FIntPoint Tile)
{
	const FWWKind& K = Kinds()[Kind];
	auto& Mine = Tiles[Kind].Add(Tile);
	const int32 N = FMath::RoundToInt32(Wide(K) / K.Pitch);
	TArray<UStaticMesh*, TInlineAllocator<8>> Models;
	for (const TCHAR* Path : K.Meshes)
	{
		FString Folder, Name; FString(Path).Split(TEXT("/"), &Folder, &Name);
		if (auto* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"), *Folder, *Name, *Name))) Models.Add(M);
	}
	if (Models.IsEmpty()) { UE_LOG(LogTemp, Error, TEXT("WW island: no model for plant %d"), Kind); return; }
	TArray<TArray<FTransform>, TInlineAllocator<8>> Set;
	Set.SetNum(Models.Num());
	for (int32 J = Tile.Y * N; J < (Tile.Y + 1) * N; J++) for (int32 I = Tile.X * N; I < (Tile.X + 1) * N; I++)
	{
		FWWChance R(Kind + 1, I, J);
		const double X = (I + .5 + .74 * (R() - .5f)) * K.Pitch, Y = (J + .5 + .74 * (R() - .5f)) * K.Pitch;
		if (FMath::Max(FMath::Abs(X - CX), FMath::Abs(Y - CY)) < Half + 60) continue;
		FVector P(X, Y, 0);
		const EWWBiome Here = Biome(P);
		float Chance = K.Want[int32(Here)];
		if (Chance <= 0) continue;
		if (K.Ways & Clumps) Chance *= FMath::SmoothStep(-.42f, .38f, FMath::PerlinNoise2D(FVector2D(X + 777. * Kind, Y) / 3300.) + .35f * FMath::PerlinNoise2D(FVector2D(X, Y + 991. * Kind) / 900.)) * 1.5f; // in stands, with glades between
		if (K.Ways & (Tree | Hard)) for (const FVector& F : Flats) if (FMath::Square(X - F.X) + FMath::Square(Y - F.Y) < FMath::Square(F.Z * .85)) { Chance *= .22f; break; } // room to build
		if (R() >= Chance) continue;
		double Z, Zx, Zy;
		if (!Ground(X, Y, Z) || !Ground(X + 90, Y, Zx) || !Ground(X, Y + 90, Zy)) continue;
		const FVector Up = FVector(Z - Zx, Z - Zy, 90).GetSafeNormal();
		P.Z = Z;
		if (Up.Z < K.Slope || Z < SeaLevel + 40 || Read(3, P) || Wet(P) > (K.Ways & (Tree | Hard) ? .55f : .93f)) continue; // on dry land, and no trunk in a river
		bool bFree = true;
		if (K.Ways & (Tree | Hard))
		{
			for (int32 B = 0; B < BedAt.Num() && bFree; B++) bFree = FMath::Square(X - BedAt[B].X) + FMath::Square(Y - BedAt[B].Y) > FMath::Square(BedAt[B].W + 350);
			for (const FVector& Q : PlaceAt) bFree &= FMath::Square(X - Q.X) + FMath::Square(Y - Q.Y) > FMath::Square(1700.);
		}
		if (!bFree || (Taken && Taken(P, K.Ways & (Tree | Hard) ? 200.f : 70.f))) continue;
		const int32 Which = FMath::Min(Models.Num() - 1, int32(R() * Models.Num()));
		const FBoxSphereBounds Box = Models[Which]->GetBounds();
		const float High = Here == EWWBiome::Snow || Here == EWWBiome::Mountain ? .55f : 1.f; // the cold keeps trees low
		float Size = K.Small + (K.Big - K.Small) * .5f * (R() + R());
		if (K.Small > 20) Size *= (K.Ways & Tree ? High : 1.f) / float(2 * Box.BoxExtent.Z);
		const float Thick = K.Ways & Old ? Size * R.In(2.1f, 2.6f) : Size;
		const float Yaw = R.In(0, 360);
		FQuat Turn = FQuat(FVector::UpVector, FMath::DegreesToRadians(Yaw));
		if (K.Ways & Lies) Turn = FQuat::FindBetweenNormals(FVector::UpVector, Up) * Turn;
		else Turn = FRotator(R.In(-2.5f, 2.5f), 0, R.In(-2.5f, 2.5f)).Quaternion() * Turn;
		const double Foot = (Box.Origin.Z - Box.BoxExtent.Z) * Size;
		Set[Which].Add(FTransform(Turn, P - Turn.GetUpVector() * Foot - FVector(0, 0, K.Sink * (K.Small > 20 ? 1.f : Size) + (1 - Up.Z) * (K.Ways & Tree ? 60 : 0)), FVector(Thick, Thick, Size)));
	}
	for (int32 I = 0; I < Models.Num(); I++)
	{
		if (Set[I].IsEmpty()) continue;
		auto* C = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
		C->SetMobility(EComponentMobility::Static);
		C->SetStaticMesh(Models[I]);
		C->SetCollisionProfileName(K.Ways & Hard ? TEXT("BlockAll") : TEXT("NoCollision"));
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow((K.Ways & Shade) != 0);
		C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid; // as MakeSolid does with every plant
		C->bReceivesDecals = (K.Ways & Hard) != 0;
		if (K.Cull > 0) C->SetCullDistances(int32(K.Cull * .75f), int32(K.Cull));
		C->SetupAttachment(RootComponent);
		C->AddInstances(Set[I], false, true);
		C->RegisterComponent();
		Mine.Add(C);
		if (OnTile) OnTile(C);
	}
}

// ---------------------------------------------------------------- the editor's part
bool AWWIsland::Take(const FString& File)
{
	Modify();
	return FFileHelper::LoadFileToArray(Maps, *File) && Maps.Num() == 4 * Side * Side;
}

#if WITH_EDITOR
#include "Editor.h"
#include "FoliageType.h"
#include "InstancedFoliageActor.h"
#endif

bool AWWIsland::Raise(AActor* Context, UMaterialInterface* Material, const FString& HeightFile, int32 Components)
{
#if WITH_EDITOR
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	const int32 Quads = Components * 126, Size = Quads + 1;
	TArray<uint8> Raw;
	if (!World || !FFileHelper::LoadFileToArray(Raw, *HeightFile) || Raw.Num() != Size * Size * 2) return false;
	TMap<FGuid, TArray<uint16>> Heights;
	TArray<uint16>& H = Heights.Add(FGuid());
	H.SetNumUninitialized(Size * Size);
	FMemory::Memcpy(H.GetData(), Raw.GetData(), Raw.Num());
	Raw.Empty();
	TArray<ALandscapeProxy*> Was;
	for (TActorIterator<ALandscapeProxy> A(World); A; ++A) Was.Add(*A);
	for (ALandscapeProxy* A : Was) World->EditorDestroyActor(A, true);
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> Paint;
	Paint.Add(FGuid());
	ALandscape* New = World->SpawnActor<ALandscape>(FVector(-50. * Quads, -50. * Quads, 0), FRotator::ZeroRotator);
	if (!New) return false;
	New->LandscapeMaterial = Material;
	New->SetActorRelativeScale3D(FVector(100, 100, 100));
	New->Import(FGuid::NewGuid(), 0, 0, Size - 1, Size - 1, 2, 63, Heights, nullptr, Paint, ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());
	if (ULandscapeInfo* Info = New->GetLandscapeInfo()) Info->UpdateLayerInfoMap(New);
	New->SetActorLabel(TEXT("Landscape"));
	UE_LOG(LogTemp, Warning, TEXT("WW island: land of %d x %d pieces in place of %d old"), Components, Components, Was.Num());
	return true;
#else
	return false;
#endif
}

int32 AWWIsland::ClearBeyond(AActor* Context, FVector2D Middle, double Reach)
{
	int32 All = 0;
#if WITH_EDITOR
	for (TActorIterator<AInstancedFoliageActor> A(Context->GetWorld()); A; ++A)
		A->ForEachFoliageInfo([&](UFoliageType* Type, FFoliageInfo& Info)
		{
			TArray<int32> Gone;
			for (int32 I = 0; I < Info.Instances.Num(); I++)
				if (const FVector P(Info.Instances[I].Location); FMath::Max(FMath::Abs(P.X - Middle.X), FMath::Abs(P.Y - Middle.Y)) > Reach) Gone.Add(I);
			if (Gone.Num()) { A->Modify(); Info.RemoveInstances(Gone, true); All += Gone.Num(); }
			return true;
		});
#endif
	return All;
}
