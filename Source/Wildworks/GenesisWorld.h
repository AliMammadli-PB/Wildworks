#pragma once
#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameFramework/SaveGame.h"
#include "WWInventoryComponent.h"
#include "GenesisWorld.generated.h"

UCLASS()
class AGenesisGrove : public AActor
{
	GENERATED_BODY()
public:
	AGenesisGrove();
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UHierarchicalInstancedStaticMeshComponent> Plants;
};

USTRUCT(BlueprintType)
struct FGenesisDef
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) FName Item;
	UPROPERTY(EditAnywhere) FString Title;
	UPROPERTY(EditAnywhere) FString English;
	UPROPERTY(EditAnywhere) FString Turkish;
	UPROPERTY(EditAnywhere) FName Group;
	UPROPERTY(EditAnywhere) FName Requires;
	UPROPERTY(EditAnywhere) TArray<FWWStack> Cost;
	UPROPERTY(EditAnywhere) float Power = 0;
	UPROPERTY(EditAnywhere) float Seconds = 0;
};

UCLASS(BlueprintType)
class UGenesisCatalog : public UDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere) TArray<FGenesisDef> Entries;
};

USTRUCT()
struct FGXUnit
{
	GENERATED_BODY()
	UPROPERTY() int32 Id = 0;
	UPROPERTY() FName Kind;
	UPROPERTY() FVector Pos = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0;
	UPROPERTY() TArray<FWWStack> Input;
	UPROPERTY() TArray<FWWStack> Output;
	UPROPERTY() int32 Parent = 0;
	UPROPERTY() float Fuel = 0;
	UPROPERTY() float Progress = 0;
	UPROPERTY() bool Open = false;
	UPROPERTY() FName Ore; // a Miner: what the bed under it holds
	FName Mined() const {return !Ore.IsNone()?Ore:Open?FName("Coal"):FName("IronOre");} // a Miner from before the beds keeps its old switch
	UPROPERTY() bool Tripped = false;
	UPROPERTY() bool Upgrade = false;
	UPROPERTY() int32 Route = 0;
	bool Live = false;
	float Demand = 0, Supply = 0;
	int32 Circuit = -1;
};

USTRUCT()
struct FGXLink
{
	GENERATED_BODY()
	UPROPERTY() int32 From = 0;
	UPROPERTY() int32 To = 0;
	UPROPERTY() FName Kind;
	UPROPERTY() FName Cargo;
	UPROPERTY() float Travel = 0;
	UPROPERTY() float Length = 0;
	int32 A = -1, B = -1;
};

UCLASS()
class UGenesisSave : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() int32 Version = 1;
	UPROPERTY() int32 NextId = 1;
	UPROPERTY() int32 Chapter = 0;
	UPROPERTY() bool Recording = false;
	UPROPERTY() bool Awakened = false;
	UPROPERTY() float Time = 0;
	UPROPERTY() FVector Location = FVector::ZeroVector;
	UPROPERTY() FVector Camp = FVector::ZeroVector; // the clearing a landscape map was furnished around; zero in older saves
	UPROPERTY() FRotator View = FRotator::ZeroRotator;
	UPROPERTY() TArray<FWWStack> Bag;
	UPROPERTY() FName Held;
	UPROPERTY() TArray<FGXUnit> Units;
	UPROPERTY() TArray<FGXLink> Links;
	UPROPERTY() TArray<FVector> Cut;
	UPROPERTY() TArray<float> CutAt; // when each of Cut was felled or mined out, in Time; it grows back from there
	UPROPERTY() FVector Oil = FVector::ZeroVector; // where the oil seeps out, once found (GenesisCamp.cpp)
	UPROPERTY() TArray<FWWStack> Core; // what the observatory has been given for the GENESIS core
	UPROPERTY() TArray<int32> Collected;
	UPROPERTY() TArray<FGXUnit> Drops;
	UPROPERTY() TArray<FName> Milestones;
	UPROPERTY(Transient) TObjectPtr<UGenesisCatalog> Catalog;
	TMap<FName,int32> Lookup;
	TMap<int32,int32> Index;
	TArray<TArray<int32>> Routes;
	TArray<int32> Machines;
	struct FGrid {float Supply=0, Demand=0; bool Tripped=false;};
	TArray<FGrid> Grids;
	const FGenesisDef* Def(FName Key) const;
	void Connect();
	bool Accepts(const FGXUnit& U,FName K) const;
	void Simulate(float Step);
	static float BurnSeconds(FName K) {return K=="Wood"?300.f:120.f;} // one log or one branch on a campfire
	bool Validate();
	void Test();
};
