#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WWStream.generated.h"

class UAudioComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;

/** The stream of a map: where its water runs, how it looks and how it sounds. Tools/vale_stream.py lays it out in the editor. */
UCLASS()
class WILDWORKS_API AWWStream : public AActor
{
	GENERATED_BODY()

public:
	AWWStream();

	/** Every half metre downstream: the middle of the water's surface, and in W half its width, in cm. */
	UPROPERTY(EditAnywhere, Category = Stream) TArray<FVector4> Path;
	/** The same places: X depth in the middle (cm), Y how white it runs (0 to 1), Z speed (cm/s). */
	UPROPERTY(EditAnywhere, Category = Stream) TArray<FVector> Flow;
	/** And how far past the water the ground is cut, on the left and on the right of the flow (cm). */
	UPROPERTY(EditAnywhere, Category = Stream) TArray<FVector2D> Banks;
	UPROPERTY(EditAnywhere, Category = Stream) TArray<TObjectPtr<UStaticMesh>> Water;
	UPROPERTY(EditAnywhere, Category = Stream) TArray<TObjectPtr<UStaticMesh>> Bed;

	/** The one that runs nearest to a place, or none. */
	static AWWStream* Of(const UObject* World, FVector P);
	/** Every one in this world. */
	static const TArray<TWeakObjectPtr<AWWStream>>& All(const UObject* World);
	/** The place on the path nearest to a point, and how far from the middle of the water that is. */
	int32 Near(FVector P, double& Across) const;
	/** How far under the water's surface a point is, in cm; 0 when it is dry. */
	float Depth(FVector P) const;
	/** Is it in the water, or closer than this to its edge? */
	UFUNCTION(BlueprintCallable, Category = Stream) bool By(FVector P, double Room) const;
	/** How far the cut bank reaches past the water, on the side of the stream this point is on. */
	double Bank(int32 Row, FVector P) const;
	/** Water thrown up at a place, and carried off as it falls back. */
	void Splash(AActor* Owner, FVector At, int32 Drops, float Size) const;
	/** Rain on it, 0 to 1. */
	void Rain(float Wet);

	/** Editor: digs the bed out of the map's landscape. Once only: the ground it was is not kept. */
	UFUNCTION(BlueprintCallable, Category = Stream) bool Carve();
	/** Editor: takes the painted plants out of the water and off its edge. How many. */
	UFUNCTION(BlueprintCallable, Category = Stream) int32 ClearPlants();
	/** Editor: a sheet of triangles as a mesh asset, its face up. Map: metres across and downstream. */
	UFUNCTION(BlueprintCallable, Category = Stream) static UStaticMesh* MakeSheet(const FString& Asset, const TArray<FVector>& Points, const TArray<FVector2D>& Map, const TArray<FLinearColor>& Colors, const TArray<int32>& Corners, UMaterialInterface* Skin, bool bSolid);

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

private:
	void Lay();
	FBox2D Reach = FBox2D(ForceInit); // round the whole of it, made when it is first asked for
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Sheets;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Skins;
	/** A line of water is heard from all along it: at its nearest place, some way up and down from there, and at the nearest white water. */
	UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> Voices;
	int32 White = -1;
	float WhiteLoud = 0.f, Wetness = -1.f;
};
