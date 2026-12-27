#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WWIsland.generated.h"

class ALandscapeProxy;
class UAudioComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;

/** The grounds of the island, numbered as in Tools/island_make.py. */
enum class EWWBiome : uint8 { Sea, Beach, Vale, OldWood, Fen, Meadow, Heath, Dry, Mountain, Snow, Num };

/** One thing in a group: Tools/island_build.py reads them from Art/island/groups.json. */
USTRUCT(BlueprintType)
struct FWWPiece
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, Category = Island) TObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, Category = Island) FVector At = FVector::ZeroVector; // from the middle, over the ground under it
	UPROPERTY(EditAnywhere, Category = Island) FRotator Turn = FRotator::ZeroRotator;
	UPROPERTY(EditAnywhere, Category = Island) float Size = 1.f;
	UPROPERTY(EditAnywhere, Category = Island) int32 Parent = -1; // goes when that one goes
	UPROPERTY(EditAnywhere, Category = Island) bool bUpright = false;
	UPROPERTY(EditAnywhere, Category = Island) bool bHard = false;
};
/** Things that lie together: a fallen trunk with what grows round it. Set out whole, each piece on its own ground. */
USTRUCT(BlueprintType)
struct FWWGroup
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, Category = Island) FName Name;
	UPROPERTY(EditAnywhere, Category = Island) TArray<float> Want; // to the hectare, by EWWBiome
	UPROPERTY(EditAnywhere, Category = Island) TArray<FWWPiece> Pieces;
};

/** The island round Fir Vale: its sea and its lakes, what kind of ground lies where, and what grows on it. Tools/island_build.py sets it
    into the map and fills it. The plants are not in the map: they are set out here, the same ones every time, the trees at the start and
    the small things round the player as they walk. */
UCLASS()
class WILDWORKS_API AWWIsland : public AActor
{
	GENERATED_BODY()

public:
	AWWIsland();

	static constexpr int32 Side = 1008;     // places each way in the maps
	static constexpr double Step = 400.;    // and how far from one to the next, cm
	static constexpr double Nowhere = -1e9; // the level of water where there is none

	UPROPERTY(EditAnywhere, Category = Island) double SeaLevel = -1400.;
	/** Lakes: the middle, the level, and how far the furthest shore is. */
	UPROPERTY(EditAnywhere, Category = Island) TArray<FVector4> Lakes;
	UPROPERTY(EditAnywhere, Category = Island) TArray<TObjectPtr<UStaticMesh>> LakeSheets;
	UPROPERTY(EditAnywhere, Category = Island) TObjectPtr<UMaterialInterface> LakeSkin;
	UPROPERTY(EditAnywhere, Category = Island) TObjectPtr<UStaticMesh> SeaSheet;
	UPROPERTY(EditAnywhere, Category = Island) TObjectPtr<UMaterialInterface> SeaSkin;
	/** What can be mined, where, and in W how wide it lies. */
	UPROPERTY(EditAnywhere, Category = Island) TArray<FName> BedItem;
	UPROPERTY(EditAnywhere, Category = Island) TArray<FVector4> BedAt;
	/** How many times faster a machine fills there. */
	UPROPERTY(EditAnywhere, Category = Island) TArray<float> BedRich;
	/** What stands on it: the wreck, the ruins, the peak. */
	UPROPERTY(EditAnywhere, Category = Island) TArray<FName> PlaceKind;
	UPROPERTY(EditAnywhere, Category = Island) TArray<FVector> PlaceAt;
	/** Level ground to build on, with few trees: X, Y, and in Z how wide. */
	UPROPERTY(EditAnywhere, Category = Island) TArray<FVector> Flats;
	UPROPERTY(EditAnywhere, Category = Island) TArray<FWWGroup> Groups;
	/** Four maps of Side x Side: the ground's number, snow, wet, and the lake (from 1). */
	UPROPERTY() TArray<uint8> Maps;

	/** The one in this world, or none. */
	static AWWIsland* Of(const UObject* World);
	EWWBiome Biome(FVector P) const { return EWWBiome(FMath::Min<int32>(Read(0, P), int32(EWWBiome::Num) - 1)); }
	float Snow(FVector P) const { return Read(1, P) / 255.f; }
	float Wet(FVector P) const { return Read(2, P) / 255.f; }
	/** What a foot stands on there, when the landscape itself cannot say it: the rule of the ground's own picture (Walk in Tools/island_ground.py). None is grass, or leaves under a tree. */
	FName Walked(FVector P, FVector Up) const;
	/** The level of the still water over a place, the sea's with its waves; Nowhere on dry land. */
	double Surface(FVector P) const;
	/** How far under it a point is, cm; 0 when it is dry. */
	float Depth(FVector P) const { return float(FMath::Max(0., Surface(P) - P.Z)); }
	/** The level of whatever water stands or runs over a point, streams too; Nowhere when it is dry. */
	static double Over(const UObject* World, FVector P);
	/** Water thrown up at a place on it. */
	static void Splash(AActor* Whose, FVector At, int32 Drops, float Size);
	/** Is it still water, or closer than Room to its shore, and no more than a step under this place? */
	bool ByLake(FVector P, double Room) const;
	/** Fir Vale's own square, whose ground, wood and rules are as they were before the island. */
	static bool InVale(FVector P) { return FMath::Max(FMath::Abs(P.X - 6000.), FMath::Abs(P.Y - 12000.)) < 26000.; }
	/** The land's own height, without anything on it. */
	bool Ground(double X, double Y, double& Z) const;
	/** How high the highest point of a scanned rock's lower edge is above the ground or the sea, cm; far below 0 for a model that has no open edge. */
	double Loose(const UStaticMesh* Mesh, const FTransform& At) const;
	/** How high the sea stands over its level at a place just now, cm (the same sum as in the sea's material). */
	double Wave(FVector P) const;

	/** Is something built or lying here that no plant may stand in? Set by the game (UGenesisSession::FindWild). */
	TFunction<bool(FVector, float)> Taken;
	/** Which wood a spot of the vale belongs to; the second is a draw from 0 to 1, so that two of them mingle where they meet. Nothing is laid in the vale before it is set. */
	TFunction<EWWBiome(FVector, float)> SideOf;
	/** Told of every handful of plants that is set out while the player walks. */
	TFunction<void(UInstancedStaticMeshComponent*)> OnTile;
	/** Sets out everything round a place at once, however long it takes; or as much as so many seconds allow, and is true when that was all. */
	bool Settle(FVector At, double For = 1e9);
	/** The models its BeginPlay reads, to have them read from the disk before. */
	static void Wants(TArray<FSoftObjectPath>& Into);
	/** Something is built here: the low plants under it go, and with bTrees whatever stands in the way overhead too. */
	void Mow(const FBox& Under, bool bTrees = false);
	/** Sets out more of one tree, where the caller has found room. They stay as long as the map does. */
	UInstancedStaticMeshComponent* Sow(UStaticMesh* Mesh, const TArray<FTransform>& At) { FTile One; Set(Mesh, At, false, true, 0, One); return One.IsEmpty() ? nullptr : One[0].Get(); }
	/** How rough the sea is: 0 calm, 1 a storm. */
	float Rough = .35f;
	/** How hard it rains on the water, and how much sun falls on it, 0 to 1. */
	float Rain = 0.f, Sun = 1.f;

	/** Editor: reads the maps (Art/island/out/maps.bin). */
	UFUNCTION(BlueprintCallable, Category = Island) bool TakeMaps(const FString& File);
	/** Editor: puts the island's land in place of the map's own, heights from a file of Components * 126 + 1 rows, 16 bits each. */
	UFUNCTION(BlueprintCallable, Category = Island) static bool RaiseLand(AActor* Context, UMaterialInterface* Material, const FString& HeightFile, int32 Components);
	/** Editor: takes every painted plant away that stands further than Half from Middle, east-west or north-south. How many. */
	UFUNCTION(BlueprintCallable, Category = Island) static int32 ClearBeyond(AActor* Context, FVector2D Middle, double Half);

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	/** How far off the sea is, cm, and where: looked up twice a second. */
	double Shore() const { return Near; }
	FVector ShorePoint() const { return ShoreAt; }

private:
	uint8 Read(int32 Map, FVector P) const;
	void Lay();
	void KeepShape();
	void LandLog(FVector At) const;
	int32 ShapeLevel = -1;
	float LogClock = 12.f; // the first time when the start is over
	using FTile = TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>>;
	/** Sets out one tile, or as much of it as there is time for until that second; true when it stands whole. Asked again, it goes on where it stopped (Begun). */
	bool Plant(int32 Kind, FIntPoint Tile, double Until = 1e300);
	void Finish(); // the begun tile at once
	struct FBegun { int32 Kind = -1, Row = 0, Laid = 0; FIntPoint Tile = FIntPoint::ZeroValue; TArray<TArray<FTransform>> Mesh; } Begun;
	void PlantGroups(int32 Kind, FIntPoint Tile, FTile& Mine);
	void Set(UStaticMesh* Mesh, const TArray<FTransform>& At, bool bHard, bool bShade, float Cull, FTile& Mine);
	/** The way up from ground this wide, not from one step of it: a slab laid by one step hangs over the next. */
	FVector Tilt(FVector P, double Reach) const;
	/** How high the rim of something's foot is above the ground where it is highest, cm; 0 when all of it is in. bLevel: over a floor at 0. */
	double Hangs(const FBoxSphereBounds& B, const FTransform& At, bool bLevel = false) const;
	bool Open(FVector P, bool bBig) const; // may something stand here, as far as beds, places, flats and buildings go?
	void Look(FVector At);
	bool WaitsFor(int32 Kind, FIntPoint Tile, FVector At) const;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Sea;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Sheets;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Skins;
	UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> Voices;
	TWeakObjectPtr<ALandscapeProxy> Land;
	TArray<TMap<FIntPoint, FTile>> Tiles; // by kind
	TArray<TArray<UStaticMesh*>> Looks; // by kind; kept from the garbage collector by Held
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMesh>> Held;
	TArray<TPair<int32, FIntPoint>> Queue;
	float LookClock = 0.f, ShoreClock = 0.f, SeaClock = 0.f, Near = 1e6f;
	FVector ShoreAt = FVector::ZeroVector;
};
