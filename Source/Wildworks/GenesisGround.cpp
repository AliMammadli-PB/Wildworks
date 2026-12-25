// dev: -gxgroundtest measures every tree, rock and plant that is set out against the land under it, and everything that lies about against whatever is
// under that: what hangs in the air, what stands in deep water. The whole wood at once, the small cover round every place and bed. No picture is needed.
// It also names every stone within 15 m of what the player has built, and with -gxrocks=x,y,r (metres) every one round that place.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "WWStream.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "UObject/UObjectIterator.h"

void UGenesisSession::GroundTest()
{
#if !UE_BUILD_SHIPPING
	static const bool bAsked=FParse::Param(FCommandLine::Get(),TEXT("gxgroundtest"));
	static int32 Now=0;
	if (!bAsked||Now<0||!bPlaced||Title||Intro>0||C->GetWorld()->GetTimeSeconds()<6) return;
	auto* Isle=AWWIsland::Of(C);
	if (!Isle) return;
	struct FSum{int32 All=0,Up=0,Side=0,Drowned=0;double Worst=0,Low=0;FVector At=FVector::ZeroVector;};
	static TMap<FString,FSum> Sums;
	static TSet<TWeakObjectPtr<UInstancedStaticMeshComponent>> Done;
	TArray<FVector> Where=Isle->PlaceAt;
	for (const FVector4& B:Isle->BedAt) Where.Add(FVector(B));
	for (const FVector& F:Isle->Flats) Where.Add(FVector(F.X,F.Y,0));
	TArray<FVector> Asked; // x, y, reach
	for (const auto& U:S->Units) Asked.Add(FVector(U.Pos.X,U.Pos.Y,1500));
	if (FString Text;FParse::Value(FCommandLine::Get(),TEXT("gxrocks="),Text,false))
	{
		TArray<FString> N;
		if (Text.ParseIntoArray(N,TEXT(","))==3) Asked.Add(FVector(FCString::Atod(*N[0]),FCString::Atod(*N[1]),FCString::Atod(*N[2]))*100);
	}
	for (const FVector& A:Asked) Where.Add(FVector(A.X,A.Y,0));
	if (Now>=Where.Num())
	{
		Now=-1;
		int32 All=0,Up=0;
		Sums.ValueSort([](const FSum& X,const FSum& Y){return X.Up>Y.Up;});
		for (const auto& X:Sums)
		{
			All+=X.Value.All;Up+=X.Value.Up;
			if (X.Value.Up||X.Value.Side||X.Value.Drowned)
				UE_LOG(LogTemp,Display,TEXT("GENESIS GROUND %s: %d, in the air %d, one side %d, in water %d, worst %.0f cm at %.0f,%.0f,%.0f, its own box begins at %.1f"),*X.Key,X.Value.All,X.Value.Up,X.Value.Side,X.Value.Drowned,X.Value.Worst,X.Value.At.X,X.Value.At.Y,X.Value.At.Z,X.Value.Low);
		}
		UE_LOG(LogTemp,Display,TEXT("GENESIS GROUND TEST %s (%d measured, %d in the air)"),Up?TEXT("FAIL"):TEXT("PASS"),All,Up);
		return;
	}
	auto Note=[&](const FString& What,double Least,double Most1,bool bDrowned,const FVector& At)
	{
		FSum& X=Sums.FindOrAdd(What);
		const double Rest=What.StartsWith(TEXT("SM_Branch"))?10:4; // in a heap one twig lies across another
		X.All++;X.Up+=Least>Rest;X.Side+=Least<=Rest&&Most1>45;X.Drowned+=bDrowned;
		if (Least>X.Worst) {X.Worst=Least;X.At=At;}
	};
	// The land is dug metre-wide and too deep along the vale's brook; what one sees and walks on there is the bed laid over it.
	TArray<UStaticMeshComponent*> Beds;
	TInlineComponentArray<UStaticMeshComponent*> Sheets1;
	for (const auto& Weak:AWWStream::All(C)) if (const auto* Brook=Weak.Get()) {Brook->GetComponents(Sheets1);for (auto* One:Sheets1) if (One->ComponentHasTag("StreamBed")) Beds.Add(One);}
	auto Under=[&](double X,double Y,double& Z)
	{
		if (!Isle->Ground(X,Y,Z)) return false;
		for (auto* One:Beds) if (const FBox Of=One->Bounds.GetBox();X>Of.Min.X&&X<Of.Max.X&&Y>Of.Min.Y&&Y<Of.Max.Y)
			if (FHitResult Hit;One->LineTraceComponent(Hit,FVector(X,Y,Of.Max.Z+100),FVector(X,Y,Of.Min.Z-100),FCollisionQueryParams(NAME_None,true))) Z=FMath::Max(Z,Hit.ImpactPoint.Z);
		return true;
	};
	Isle->Settle(FVector(Where[Now].X,Where[Now].Y,Land(Where[Now]).Z+170));
	for (TObjectIterator<UInstancedStaticMeshComponent> M;M;++M)
	{
		const UStaticMesh* Mesh=M->GetStaticMesh();
		if (M->GetWorld()!=C->GetWorld()||!Mesh||!M->IsRegistered()||M->GetClass()->GetName().Contains(TEXT("Grass"))||Done.Contains(*M)) continue;
		Done.Add(*M);
		const FString Its=Mesh->GetName();
		const FBox Box=Mesh->GetBoundingBox();
		const FVector Mid=Box.GetCenter(),Half1=Box.GetExtent();
		const bool bStone=Its.Contains(TEXT("Rock"))||Its.Contains(TEXT("Stone"))||Its.Contains(TEXT("Cliff"))||Its.Contains(TEXT("Boulder"))||Its.Contains(TEXT("Stack"));
		const bool bTrunk=!bStone&&Half1.Z>75&&Box.Min.Z>-Half1.Z*.5; // it stands on its own origin; its branches may hang lower
		if (M->GetInstanceCount()) Sums.FindOrAdd(Its).Low=Box.Min.Z; // over its origin, which is what is set on the land
		for (int32 I=0;I<M->GetInstanceCount();I++)
		{
			FTransform At;double Floor=0;
			if (!M->GetInstanceTransform(I,At,true)||At.GetScale3D().GetAbsMax()<.005) continue;
			double Least=1e9,Most1=-1e9;
			for (const FVector2D& Rim:{FVector2D(0,0),FVector2D(1,0),FVector2D(-1,0),FVector2D(0,1),FVector2D(0,-1)})
			{
				const FVector P=bTrunk?At.GetLocation()+FVector(Rim.X,Rim.Y,0)*35:At.TransformPosition(FVector(Mid.X+Rim.X*Half1.X*.5,Mid.Y+Rim.Y*Half1.Y*.5,Box.Min.Z));
				if (!Under(P.X,P.Y,Floor)) continue;
				if (!bTrunk||Rim.IsZero()) Least=FMath::Min(Least,P.Z-Floor);
				Most1=FMath::Max(Most1,P.Z-Floor);
			}
			if (Least>1e8) continue;
			if (bStone&&Asked.ContainsByPredicate([&](const FVector& A){return FVector::DistSquared2D(A,At.GetLocation())<A.Z*A.Z;}))
				UE_LOG(LogTemp,Display,TEXT("GENESIS ROCK %s at %.0f,%.0f,%.0f, %.0f cm across, %.0f high, its foot %.0f over the land, its rim %.0f"),*Its,At.GetLocation().X,At.GetLocation().Y,At.GetLocation().Z,2*Half1.GetMax()*At.GetScale3D().X,2*Half1.Z*At.GetScale3D().Z,Least,Isle->Loose(Mesh,At));
			if (const double Rim=Isle->Loose(Mesh,At);Rim>15) Most1=FMath::Max(Most1,45+Rim); // its open edge shows: counted as "one side"
			Note(Its,Least,Most1,bTrunk&&!Its.Contains(TEXT("Reed"))&&Isle->Depth(At.GetLocation())>45,At.GetLocation());
		}
	}
	if (Now==0) for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A) // what lies about: over the land, a floor or a table
	{
		const auto* M=A->GetStaticMeshComponent();
		if (!M||!M->GetStaticMesh()||!M->IsVisible()||A->IsHidden()) continue;
		const FBox Box=M->Bounds.GetBox();
		const FVector Mid=Box.GetCenter(),Half1=Box.GetExtent();
		if (Half1.GetMax()>20000) continue; // the land itself, the sky
		FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(*A);Q.AddIgnoredActor(C);
		double Least=1e9;
		for (const FVector2D& Rim:{FVector2D(0,0),FVector2D(1,0),FVector2D(-1,0),FVector2D(0,1),FVector2D(0,-1)})
		{
			FHitResult Hit;
			const FVector P(Mid.X+Rim.X*Half1.X*.6,Mid.Y+Rim.Y*Half1.Y*.6,Box.Min.Z+FMath::Min(40.,Half1.Z));
			if (C->GetWorld()->LineTraceSingleByChannel(Hit,P,P-FVector(0,0,3000),ECC_Visibility,Q)) Least=FMath::Min(Least,Box.Min.Z-Hit.ImpactPoint.Z);
		}
		if (Least<1e8) Note(TEXT("actor ")+M->GetStaticMesh()->GetName(),Least,0,false,Mid);
	}
	if (Now==0) for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) // the trees that can be felled: the map's own, and those lent out near him
	{
		double Floor=0;
		const FVector P=A->GetActorLocation();
		if (A->bSpent||A->Item!="Wood"||!A->Mesh->GetStaticMesh()||!Under(P.X,P.Y,Floor)) continue;
		Note(TEXT("tree ")+A->Mesh->GetStaticMesh()->GetName(),P.Z-Floor,P.Z-Floor,Isle->Depth(P)>45,P);
	}
	Now++;
#endif
}
