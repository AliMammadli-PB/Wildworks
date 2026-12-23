#include "WWStream.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundWave.h"
#include "WWResourceNode.h"
#include "WWSound.h"

AWWStream::AWWStream()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

const TArray<TWeakObjectPtr<AWWStream>>& AWWStream::All(const UObject* World)
{
	static TArray<TWeakObjectPtr<AWWStream>> List;
	static TWeakObjectPtr<UWorld> Asked; // a map in play is searched once
	UWorld* W = World ? World->GetWorld() : nullptr;
	if (!W || Asked != W)
	{
		List.Reset();
		Asked = W && W->HasBegunPlay() ? W : nullptr;
		if (W) for (TActorIterator<AWWStream> A(W); A; ++A) if (A->Path.Num()) List.Add(*A);
	}
	return List;
}

AWWStream* AWWStream::Of(const UObject* World, FVector P)
{
	const auto& List = All(World);
	AWWStream* Best = nullptr;
	double Least = TNumericLimits<double>::Max(), Across;
	for (const auto& Weak : List)
	{
		auto* S = Weak.Get();
		if (!S) continue;
		if (List.Num() == 1) return S;
		if (!S->Reach.bIsValid) for (const FVector4& Q : S->Path) S->Reach += FVector2D(Q.X, Q.Y);
		if (S->Reach.ComputeSquaredDistanceToPoint(FVector2D(P)) >= Least) continue;
		S->Near(P, Across);
		if (Across * Across < Least) { Least = Across * Across; Best = S; }
	}
	return Best;
}

int32 AWWStream::Near(FVector P, double& Across) const
{
	int32 Best = INDEX_NONE;
	double Least = TNumericLimits<double>::Max();
	for (int32 I = 0; I < Path.Num(); I++)
		if (const double D = FMath::Square(Path[I].X - P.X) + FMath::Square(Path[I].Y - P.Y); D < Least) { Least = D; Best = I; }
	Across = FMath::Sqrt(Least);
	return Best;
}

double AWWStream::Bank(int32 Row, FVector P) const
{
	if (!Banks.IsValidIndex(Row)) return 0.;
	const FVector2D Way(Path[FMath::Min(Row + 1, Path.Num() - 1)] - Path[FMath::Max(Row - 1, 0)]), To(P.X - Path[Row].X, P.Y - Path[Row].Y);
	return Way.X * To.Y - Way.Y * To.X > 0. ? Banks[Row].Y : Banks[Row].X;
}

float AWWStream::Depth(FVector P) const
{
	double Across;
	const int32 I = Near(P, Across);
	if (I < 0 || Across > Path[I].W + 25.) return 0.f;
	const double Under = Path[I].Z - P.Z;
	return Under > 0. && Under < 130. + (Flow.IsValidIndex(I) ? Flow[I].X : 30.) ? float(Under) : 0.f; // further down is another place: the foot of a fall
}

bool AWWStream::By(FVector P, double Room) const
{
	double Across;
	const int32 I = Near(P, Across);
	return I >= 0 && Across < Path[I].W + Room;
}

void AWWStream::Splash(AActor* Whose, FVector At, int32 Drops, float Size) const
{
	double Across;
	const int32 I = Near(At, Across);
	if (I < 0) return;
	At.Z = Path[I].Z + 4.;
	WWPuff(Whose, At, FLinearColor(.78f, .85f, .88f, .16f), Size, Drops);                // the sheet that is thrown up
	WWPuff(Whose, At, FLinearColor(.92f, .96f, 1.f, .5f), Size * .16f, Drops * 2, 1.f); // and the drops out of it
}

void AWWStream::Rain(float Wet)
{
	if (FMath::Abs(Wet - Wetness) < .02f) return;
	Wetness = Wet;
	for (auto& S : Skins) if (S) S->SetScalarParameterValue("Rain", Wet);
}

void AWWStream::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Lay();
}

// The sheets are made each time, in the editor and in the game, and never saved: a cooked map does not run construction for what stands in it.
void AWWStream::Lay()
{
	for (auto& S : Sheets) if (S) S->DestroyComponent();
	Sheets.Reset();
	auto Put = [&](const TArray<TObjectPtr<UStaticMesh>>& From, bool bWater)
	{
		for (UStaticMesh* M : From)
		{
			if (!M) continue;
			auto* S = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
			S->SetMobility(EComponentMobility::Static);
			S->SetStaticMesh(M);
			S->SetCastShadow(false);
			S->SetCollisionProfileName(bWater ? TEXT("NoCollision") : TEXT("BlockAll"));
			S->bReceivesDecals = !bWater;
			S->ComponentTags.Add(bWater ? "StreamWater" : "StreamBed");
			S->SetupAttachment(RootComponent);
			S->RegisterComponent();
			Sheets.Add(S);
		}
	};
	Put(Bed, false);
	Put(Water, true);
}

void AWWStream::BeginPlay()
{
	Super::BeginPlay();
	if (Sheets.IsEmpty()) Lay();
	for (auto& S : Sheets)
		if (S && S->ComponentHasTag("StreamWater"))
			if (auto* Skin = S->CreateDynamicMaterialInstance(0)) Skins.Add(Skin);
	auto* Calm = LoadObject<USoundWave>(nullptr, TEXT("/Game/Audio/stream_calm.stream_calm"));
	auto* Fast = LoadObject<USoundWave>(nullptr, TEXT("/Game/Audio/stream_fast.stream_fast"));
	if (!Path.Num() || Flow.Num() != Path.Num() || !Calm || !Fast)
	{
		UE_LOG(LogTemp, Warning, TEXT("WW stream: %d places, calm sound %d, fast sound %d: it stays silent"), Path.Num(), int32(Calm != nullptr), int32(Fast != nullptr));
		return;
	}
	Calm->bLooping = Fast->bLooping = true;
	for (int32 I = 0; I < 4; I++)
	{
		auto* V = NewObject<UAudioComponent>(this);
		V->bAutoActivate = false;
		V->SetSound(I < 3 ? Calm : Fast);
		V->AttenuationSettings = WWReach(EWWReach::Water);
		V->SetUsingAbsoluteLocation(true);
		V->SetVolumeMultiplier(.001f);
		V->SetPitchMultiplier(I == 1 ? .94f : I == 2 ? 1.05f : 1.f); // three of the same must not beat against each other
		V->RegisterComponent();
		V->Play((I < 3 ? Calm : Fast)->Duration * .29f * I);
		Voices.Add(V);
	}
}

void AWWStream::Tick(float Dt)
{
	Super::Tick(Dt);
	const APlayerCameraManager* Ear = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (Voices.Num() < 4 || !Ear) return;
	const FVector E = Ear->GetCameraLocation();
	double Across;
	const int32 Here = Near(E, Across);
	// Eight metres up and down from the nearest place: standing beside it the water is on both sides, and from afar one murmur.
	for (int32 V = 0; V < 3; V++)
	{
		const int32 I = FMath::Clamp(Here + (V == 0 ? 0 : V == 1 ? -16 : 16), 0, Path.Num() - 1);
		const float Quick = FMath::GetMappedRangeValueClamped(FVector2D(15., 90.), FVector2D(.34, 1.), Flow[I].Z);
		Voices[V]->SetWorldLocation(FMath::VInterpTo(Voices[V]->GetComponentLocation(), FVector(Path[I]), Across > 9000. ? 0.f : Dt, 6.f));
		Voices[V]->SetVolumeMultiplier(Across > 9000. ? .001f : WWDuck * Quick * (V == 0 ? .7f : .5f));
	}
	// The white water that is loudest from here. It has one place: it fades, moves, and comes back.
	int32 Best = White;
	double Most = 0.;
	for (int32 I = 0; I < Path.Num(); I += 2)
		if (Flow[I].Y > .3)
			if (const double Loud = Flow[I].Y / FMath::Max(300., FVector::Dist(FVector(Path[I]), E)) * (FMath::Abs(I - White) < 6 ? 1.25 : 1.); Loud > Most) { Most = Loud; Best = I; }
	if (Best != White && WhiteLoud < .01f) { White = Best; Voices[3]->SetWorldLocation(FVector(Path[White])); }
	WhiteLoud = FMath::FInterpConstantTo(WhiteLoud, Best == White && White >= 0 ? float(Flow[White].Y) : 0.f, Dt, 1.6f);
	Voices[3]->SetVolumeMultiplier(FMath::Max(.001f, WWDuck * WhiteLoud * 1.1f));
}

#if WITH_EDITOR
#include "AssetRegistry/AssetRegistryModule.h"
#include "FoliageType.h"
#include "InstancedFoliageActor.h"
#include "Landscape.h"
#include "LandscapeDataAccess.h"
#include "LandscapeEdit.h"
#include "LandscapeEditLayer.h"
#include "LandscapeInfo.h"
#include "Materials/MaterialInterface.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshAttributes.h"
#endif

bool AWWStream::Carve()
{
#if WITH_EDITOR
	ALandscape* Land = nullptr;
	for (TActorIterator<ALandscape> A(GetWorld()); A; ++A) Land = *A;
	ULandscapeInfo* Info = Land ? Land->GetLandscapeInfo() : nullptr;
	if (!Info || Path.IsEmpty() || Flow.Num() != Path.Num() || Banks.Num() != Path.Num()) return false;
	Modify(); Land->Modify();
	const FTransform T = Land->GetActorTransform();
	FBox2D Box(ForceInit);
	for (int32 I = 0; I < Path.Num(); I++)
	{
		const FVector P = T.InverseTransformPosition(FVector(Path[I]));
		Box += FVector2D(P.X, P.Y);
	}
	const int32 X1 = FMath::FloorToInt(Box.Min.X) - 8, Y1 = FMath::FloorToInt(Box.Min.Y) - 8, X2 = FMath::CeilToInt(Box.Max.X) + 8, Y2 = FMath::CeilToInt(Box.Max.Y) + 8;
	int32 Dug = 0;
	auto Dig = [&]
	{
		FLandscapeEditDataInterface Edit(Info);
		const int32 Wide = X2 - X1 + 1;
		TArray<uint16> H;
		H.SetNumZeroed(Wide * (Y2 - Y1 + 1));
		int32 A1 = X1, B1 = Y1, A2 = X2, B2 = Y2;
		Edit.GetHeightData(A1, B1, A2, B2, H.GetData(), Wide);
		for (int32 Y = Y1; Y <= Y2; Y++) for (int32 X = X1; X <= X2; X++)
		{
			uint16& Kept = H[(Y - Y1) * Wide + X - X1];
			const FVector P = T.TransformPosition(FVector(X, Y, LandscapeDataAccess::GetLocalHeight(Kept)));
			double Across;
			const int32 I = Near(P, Across);
			const double Half = Path[I].W, Reach = Bank(I, P);
			if (Across >= Half + Reach) continue;
			// The bed as it will be seen (`bed` in vale_stream.py), and 22 cm under it, so that the coarse ground never comes through.
			const double Out = FMath::Clamp((Across - Half) / Reach, 0., 1.), Rise = Out * Out * (3. - 2. * Out);
			const double Seen = Across < Half ? Path[I].Z - Flow[I].X * (1. - FMath::Pow(Across / Half, 2.2)) : FMath::Lerp(double(Path[I].Z), P.Z, Rise);
			const double Down = FMath::Min(P.Z, Seen - 22. * (1. - Out));
			if (P.Z - Down < .5) continue;
			Kept = LandscapeDataAccess::GetTexHeight(float(T.InverseTransformPosition(FVector(P.X, P.Y, Down)).Z));
			Dug++;
		}
		Edit.SetHeightData(X1, Y1, X2, Y2, H.GetData(), Wide, true);
		Edit.Flush();
	};
	if (const auto EditSheets = Land->GetEditLayersConst(); EditSheets.Num())
	{
		FScopedSetLandscapeEditingLayer Scope(Land, EditSheets[0]->GetGuid(), [Land] { Land->RequestLayersContentUpdateForceAll(); });
		Dig();
	}
	else Dig();
	Land->ForceUpdateLayersContent();
	Land->MarkPackageDirty();
	UE_LOG(LogTemp, Warning, TEXT("WW stream: %d places of the ground dug out, %d x %d looked at"), Dug, X2 - X1 + 1, Y2 - Y1 + 1);
	return Dug > 0;
#else
	return false;
#endif
}

int32 AWWStream::ClearPlants()
{
	int32 All = 0;
#if WITH_EDITOR
	for (TActorIterator<AInstancedFoliageActor> A(GetWorld()); A; ++A)
		A->ForEachFoliageInfo([&](UFoliageType* Type, FFoliageInfo& Info)
		{
			if (!Type || Type->GetName().Contains(TEXT("Stream"))) return true;
			const bool Tree = Type->GetName().Contains(TEXT("Fir")) || Type->GetName().Contains(TEXT("Giant"));
			TArray<int32> Gone;
			for (int32 I = 0; I < Info.Instances.Num(); I++)
				if (By(FVector(Info.Instances[I].Location), Tree ? 170. : 30.)) Gone.Add(I);
			if (Gone.Num()) { A->Modify(); Info.RemoveInstances(Gone, true); All += Gone.Num(); }
			return true;
		});
#endif
	return All;
}

UStaticMesh* AWWStream::MakeSheet(const FString& Asset, const TArray<FVector>& Points, const TArray<FVector2D>& Map, const TArray<FLinearColor>& Colors, const TArray<int32>& Corners, UMaterialInterface* Skin, bool bSolid)
{
#if WITH_EDITOR
	if (Points.IsEmpty() || Map.Num() != Points.Num() || Colors.Num() != Points.Num() || Corners.Num() % 3) return nullptr;
	FMeshDescription Shape;
	FStaticMeshAttributes Has(Shape);
	Has.Register();
	const FPolygonGroupID Group = Shape.CreatePolygonGroup();
	Has.GetPolygonGroupMaterialSlotNames()[Group] = "Skin";
	TArray<FVertexInstanceID> At;
	for (int32 I = 0; I < Points.Num(); I++)
	{
		const FVertexID V = Shape.CreateVertex();
		Has.GetVertexPositions()[V] = FVector3f(Points[I]);
		const FVertexInstanceID N = Shape.CreateVertexInstance(V);
		Has.GetVertexInstanceUVs().Set(N, 0, FVector2f(Map[I]));
		Has.GetVertexInstanceColors()[N] = FVector4f(Colors[I].R, Colors[I].G, Colors[I].B, Colors[I].A);
		At.Add(N);
	}
	for (int32 I = 0; I < Corners.Num(); I += 3)
	{
		int32 A = Corners[I], B = Corners[I + 1], D = Corners[I + 2];
		if (((Points[D] - Points[A]) ^ (Points[B] - Points[A])).Z < 0.) Swap(B, D); // the engine's front face
		Shape.CreateTriangle(Group, { At[A], At[B], At[D] });
	}
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Asset, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!M)
	{
		UPackage* Pack = CreatePackage(*Asset);
		M = NewObject<UStaticMesh>(Pack, *FPackageName::GetShortName(Asset), RF_Public | RF_Standalone);
		FAssetRegistryModule::AssetCreated(M);
	}
	M->PreEditChange(nullptr);
	M->SetNumSourceModels(1);
	auto& How = M->GetSourceModel(0).BuildSettings;
	How.bRecomputeNormals = How.bRecomputeTangents = How.bUseMikkTSpace = true;
	How.bGenerateLightmapUVs = false;
	How.bUseFullPrecisionUVs = true; // hundreds of metres downstream
	M->GetStaticMaterials() = { FStaticMaterial(Skin, "Skin", "Skin") };
	M->CreateMeshDescription(0, MoveTemp(Shape));
	M->CommitMeshDescription(0);
	M->CreateBodySetup();
	M->GetBodySetup()->Modify();
	M->GetBodySetup()->CollisionTraceFlag = bSolid ? CTF_UseComplexAsSimple : CTF_UseDefault;
	M->Build(true);
	M->PostEditChange();
	M->MarkPackageDirty();
	return M;
#else
	return nullptr;
#endif
}
