// Places to look from, for the pictures and measurements of a version. Nothing of this is in the game that is given out.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWResourceNode.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "StaticMeshResources.h"
#include "UObject/UObjectIterator.h"

#if !UE_BUILD_SHIPPING
// The top ring of the skirt against the bark: from outside to the middle of the trunk at each point's own height.
bool AWWResourceNode::SkirtGap(float& Most, float& Mean) const
{
	const UStaticMesh* Shape = Feet ? Feet->GetStaticMesh() : nullptr;
	if (!Shape || !Shape->GetRenderData() || !Shape->GetRenderData()->LODResources.Num()) return false;
	const auto& Points = Shape->GetRenderData()->LODResources[0].VertexBuffers.PositionVertexBuffer;
	const FTransform Stands = Feet->GetComponentTransform();
	constexpr int32 Sides = 32;
	FVector Rim[Sides]; bool bHas[Sides] = {}; double Top = 0;
	for (uint32 V = 0; V < Points.GetNumVertices(); V++)
	{
		const FVector P(Points.VertexPosition(V));
		const int32 I = FMath::FloorToInt32((FMath::Atan2(P.Y, P.X) / (2 * PI) + 1) * Sides) % Sides;
		if (!bHas[I] || P.Z > Rim[I].Z) { bHas[I] = true; Rim[I] = P; Top = FMath::Max(Top, P.Z); }
	}
	Most = -1e9f; Mean = 0; int32 Met = 0;
	for (int32 I = 0; I < Sides; I++)
	{
		if (!bHas[I] || Rim[I].Z < Top * .8) continue; // no point of the ring lies that way, only a root lower down
		const FVector P = Stands.TransformPosition(Rim[I]), Middle = Stands.TransformPosition(FVector(0, 0, Rim[I].Z)), Out = (P - Middle).GetSafeNormal2D();
		FHitResult H; FCollisionQueryParams Q(NAME_None, true);
		if (!Mesh->LineTraceComponent(H, Middle + Out * (FVector::Dist2D(P, Middle) + 60), Middle, Q)) continue;
		const float Gap = float(FVector::Dist2D(P, Middle) - FVector::Dist2D(H.ImpactPoint, Middle));
		Most = FMath::Max(Most, Gap); Mean += Gap; Met++;
	}
	if (Met < Sides / 4) return false;
	Mean /= Met;
	return true;
}
#endif

void UGenesisSession::DevLook()
{
#if !UE_BUILD_SHIPPING
	if (!bPlaced) return;
	const float Now = C->GetWorld()->GetTimeSeconds();
	// -gxby=<part of a model's name>,x,y,z,yaw,pitch[,1]: the eye is held at that point of the nearest such model, in its own frame (cm); the seventh: the yaw is the world's.
	static TArray<FString> By = []{ FString V; TArray<FString> P; if (FParse::Value(FCommandLine::Get(), TEXT("gxby="), V, false)) V.ParseIntoArray(P, TEXT(",")); return P; }();
	static bool bFound = false; static FTransform Of;
	if (By.Num() >= 6 && Now > 9)
	{
		if (!bFound)
		{
			double Best = 1e18;
			for (TObjectIterator<UStaticMeshComponent> It; It; ++It)
			{
				const UStaticMesh* M = It->GetStaticMesh();
				if (It->GetWorld() != C->GetWorld() || !It->IsRegistered() || !M || !M->GetName().Contains(By[0])) continue;
				FTransform T = It->GetComponentTransform();
				if (const auto* Many = Cast<UInstancedStaticMeshComponent>(*It); Many && !(Many->GetInstanceCount() && Many->GetInstanceTransform(0, T, true))) continue;
				if (const double Far = FVector::DistSquared(T.GetLocation(), C->GetActorLocation()); Far < Best) { Best = Far; Of = T; bFound = true; }
			}
			static float Said = 0;
			if (bFound || Now > Said + 10) { Said = Now; UE_LOG(LogTemp, Display, TEXT("GENESIS LOOK %s %s"), *By[0], bFound ? *Of.ToHumanReadableString() : TEXT("is not here")); }
		}
		if (bFound)
		{
			C->GetCharacterMovement()->DisableMovement();
			C->SetActorEnableCollision(false);
			const FVector Eye = Of.TransformPosition(FVector(FCString::Atod(*By[1]), FCString::Atod(*By[2]), FCString::Atod(*By[3])));
			C->SetActorLocation(C->GetActorLocation() + Eye - C->Camera->GetComponentLocation(), false, nullptr, ETeleportType::TeleportPhysics);
			const double Turn = FCString::Atod(*By[4]) + (By.Num() > 6 ? 0. : Of.Rotator().Yaw);
			if (auto* PC = C->GetController()) PC->SetControlRotation(FRotator(FCString::Atod(*By[5]), Turn, 0));
		}
	}
	// -gxlay=<Model>: two of it on the ground before the player, one behind the other.
	static FString Lay = []{ FString V; FParse::Value(FCommandLine::Get(), TEXT("gxlay="), V); return V; }();
	if (!Lay.IsEmpty() && Now > 11)
	{
		if (UStaticMesh* M = Model(*Lay))
			for (int32 I = 0; I < 2; I++)
				if (auto* A = Spawn("Cube", Land(C->GetActorLocation() + C->GetActorForwardVector() * (105 + 38 * I)), 0))
				{
					A->SetActorScale3D(FVector(1)); A->GetStaticMeshComponent()->SetStaticMesh(M); A->GetStaticMeshComponent()->EmptyOverrideMaterials();
				}
		Lay.Empty();
	}
	// -gxroots=<second>: the skirts of all the trees that stand as things of their own.
	static float Roots = []{ float V = 0; FParse::Value(FCommandLine::Get(), TEXT("gxroots="), V); return V; }();
	if (Roots > 0 && Now > Roots)
	{
		Roots = 0; int32 Bare1 = 0;
		for (TActorIterator<AWWResourceNode> A(C->GetWorld()); A; ++A)
		{
			if (A->RequiredTool != EWWTool::Axe) continue;
			float Most = 0, Mean = 0;
			if (!A->SkirtGap(Most, Mean)) { Bare1++; continue; }
			UE_LOG(LogTemp, Display, TEXT("GENESIS ROOTS %s at %.0f %.0f, trunk %.0f cm: the skirt's top off the bark at most %.1f cm, mean %.1f"), *GetNameSafe(A->Mesh->GetStaticMesh()),
				A->GetActorLocation().X, A->GetActorLocation().Y, A->TrunkRadius * A->GetActorScale3D().X, Most, Mean);
		}
		UE_LOG(LogTemp, Display, TEXT("GENESIS ROOTS done, %d without a skirt"), Bare1);
	}
#endif
}
