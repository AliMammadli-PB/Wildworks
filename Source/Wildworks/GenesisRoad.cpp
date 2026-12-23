// Over land with a load: the cable way between two towers, for a mountain or a bog.
// The way of its cabins is worked out like a drone's (UGenesisSave::Fly); here is the rope they hang from.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"

static constexpr double GXRopeHigh=930,GXCabinDeep=345; // over the foot of a tower; how far a cabin's floor hangs under the rope

// Side: 170 for the rope on the right of whoever looks from P to Q, -170 for the other.
FVector UGenesisSession::RopeAt(FVector P,FVector Q,double T,double Side) const
{
	const FVector Up(0,0,GXRopeHigh),Aside=FRotator(0,(Q-P).Rotation().Yaw+90,0).Vector()*Side;
	const double Sag=FMath::Min(FVector::Dist2D(P,Q)*.02,900.);
	return FMath::Lerp(P,Q,T)+Up+Aside-FVector(0,0,4*Sag*T*(1-T));
}
double UGenesisSession::RopeRoom(FVector P,FVector Q) const
{
	const auto* Isle=AWWIsland::Of(C);
	const int32 N=FMath::Clamp(FMath::CeilToInt32(FVector::Dist2D(P,Q)/400),8,200);
	double Least=1e9;
	for (int32 I=1;I<N;I++) for (double Side:{-170.,170.})
	{
		const FVector At=RopeAt(P,Q,double(I)/N,Side);
		double Floor=0;
		if (!Isle||!Isle->Ground(At.X,At.Y,Floor)) Floor=Land(At).Z;
		Least=FMath::Min(Least,At.Z-GXCabinDeep-Floor);
	}
	return Least;
}
bool UGenesisSession::ByRope(FVector P,double Room) const
{
	for (const auto& L:S->Links)
	{
		if (L.Kind!="Ropeway"||!S->Units.IsValidIndex(L.A)||!S->Units.IsValidIndex(L.B)) continue;
		const FVector A=S->Units[L.A].Pos,B=S->Units[L.B].Pos,Flat(P.X,P.Y,0);
		if (FVector::DistSquared2D(Flat,FMath::ClosestPointOnSegment(Flat,FVector(A.X,A.Y,0),FVector(B.X,B.Y,0)))<Room*Room) return true;
	}
	return false;
}
// The trees between two towers are taken out before the rope goes up, as wide as two cabins need it. In the vale its own old firs stay: there the
// player looks for a gap or makes one with the axe.
void UGenesisSession::ClearAisle(FVector P,FVector Q)
{
	const int32 N=FMath::Max(1,FMath::CeilToInt32(FVector::Dist2D(P,Q)/300));
	if (auto* Isle=AWWIsland::Of(C))
		for (int32 I=0;I<=N;I++)
		{
			const FVector At=FMath::Lerp(P,Q,double(I)/N);
			Isle->Mow(FBox(At-FVector(260,260,3000),At+FVector(260,260,4500)),true);
		}
	const FVector A(P.X,P.Y,0),B(Q.X,Q.Y,0);
	for (TActorIterator<AWWResourceNode> Tree(C->GetWorld());Tree;++Tree)
	{
		const FVector At(Tree->GetActorLocation().X,Tree->GetActorLocation().Y,0);
		if (Tree->Item=="Wood"&&!AWWIsland::InVale(Tree->GetActorLocation())&&FVector::DistSquared(At,FMath::ClosestPointOnSegment(At,A,B))<480.*480) Tree->Destroy();
	}
}
void UGenesisSession::StringRopes(const FGXLink& L,AStaticMeshActor* A)
{
	const FVector P=S->Units[L.A].Pos,Q=S->Units[L.B].Pos,O=A->GetActorLocation();
	const int32 N=FMath::Clamp(FMath::CeilToInt32(FVector::Dist(P,Q)/1500),4,40);
	for (double Side:{-170.,170.}) for (int32 I=0;I<N;I++)
	{
		const double T0=double(I)/N,T1=double(I+1)/N,D=.25/N;
		auto Way=[&](double T){return (RopeAt(P,Q,FMath::Min(1.,T+D),Side)-RopeAt(P,Q,FMath::Max(0.,T-D),Side))/(FMath::Min(1.,T+D)-FMath::Max(0.,T-D))/N;};
		auto* M=NewObject<USplineMeshComponent>(A);
		M->SetMobility(EComponentMobility::Movable);
		M->SetStaticMesh(Model("WireSeg"));
		M->SetForwardAxis(ESplineMeshAxis::X,false);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetupAttachment(A->GetRootComponent());
		M->SetStartScale(FVector2D(1.8),false);M->SetEndScale(FVector2D(1.8),false);
		M->SetStartAndEnd(RopeAt(P,Q,T0,Side)-O,Way(T0),RopeAt(P,Q,T1,Side)-O,Way(T1),true);
		M->RegisterComponent();
	}
}
