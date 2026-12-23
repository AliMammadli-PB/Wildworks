// Low mist where water is: over the lakes and along the rivers it stands to the knee or the chest round sunrise, comes back thinner in the evening and after
// rain, and is gone by noon. A few local fog volumes, handed from place to place as the player goes; the haze of the whole land is in WeatherTick and IsleAir.
// dev: -gxmist=0..1 keeps it at that strength; look at it with Tools/look.ps1 -More "-gxmist=1" -Hour 6.5
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWStream.h"
#include "Components/LocalFogVolumeComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

void UGenesisSession::Mists(float Dt,int32 GroundNow)
{
	constexpr int32 Most=14;               // volumes at once
	constexpr double Step=4200,Far=30000;  // cm: between two places for one; seen this far
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||Title||bFilm) return;
	static const float Ask=[]{float V=-1;FParse::Value(FCommandLine::Get(),TEXT("gxmist="),V);return V;}();
	if (MistAt.IsEmpty())
	{
		for (const auto& L:Isle->Lakes)
			for (double X=-L.W;X<=L.W;X+=Step) for (double Y=-L.W;Y<=L.W;Y+=Step)
			{
				double Level=0,Deep=0;
				if (X*X+Y*Y<=L.W*L.W&&Afloat(FVector(L.X+X,L.Y+Y,L.Z+50),Level,Deep)&&FMath::Abs(Level-L.Z)<200) MistAt.Add(FVector(L.X+X,L.Y+Y,Level));
			}
		for (TActorIterator<AWWStream> A(C->GetWorld());A;++A)
		{
			double Gone=Step;
			for (int32 I=1;I<A->Path.Num();I++)
			{
				Gone+=FVector::Dist2D(FVector(A->Path[I]),FVector(A->Path[I-1]));
				if (Gone<Step*.8) continue;
				Gone=0;MistAt.Add(A->GetActorTransform().TransformPosition(FVector(A->Path[I])));
			}
		}
		UE_LOG(LogTemp,Display,TEXT("GENESIS mist: %d places over water"),MistAt.Num());
		if (MistAt.IsEmpty()) MistAt.Add(FVector(1e9));
	}
	const float Clock=Hour(),Dawn=FMath::Max(1-FMath::Abs(Clock-6.2f)/3.2f,.45f-FMath::Abs(Clock-21.5f)/5);
	const float Want=Ask>=0?Ask:GroundNow==5?0.f:FMath::Clamp(FMath::Max(Dawn,0.f)*(1-.7f*Windy)+.35f*Damp*(Clock>5&&Clock<21?1.f:.5f),0.f,1.f);
	MistNow=FMath::FInterpTo(MistNow,Want,Dt,MistFog.IsEmpty()&&MistNow<=0?100.f:.08f);
	if (MistNow<.02f)
	{
		for (auto& M:MistFog) if (M.Fog.IsValid()) M.Fog->GetOwner()->Destroy();
		MistFog.Reset();
		return;
	}
	const FVector Me=C->GetActorLocation();
	if ((MistLook-=Dt)<=0)
	{
		MistLook=1;
		TArray<int32> Near;
		for (int32 I=0;I<MistAt.Num();I++) if (FVector::DistSquared2D(MistAt[I],Me)<Far*Far) Near.Add(I);
		Near.Sort([&](int32 A,int32 B){return FVector::DistSquared2D(MistAt[A],Me)<FVector::DistSquared2D(MistAt[B],Me);});
		if (Near.Num()>Most) Near.SetNum(Most);
		for (auto& M:MistFog) M.bStays=Near.Contains(M.At);
		for (int32 I:Near) if (!MistFog.ContainsByPredicate([&](const FGXMist& M){return M.At==I;}))
		{
			FGXMist* Own=MistFog.FindByPredicate([](const FGXMist& M){return !M.bStays&&M.Up<=0;});
			if (!Own)
			{
				if (MistFog.Num()>=Most+4) continue; // the ones that fade first make room
				auto* A=C->GetWorld()->SpawnActor<AActor>();
				auto* V=NewObject<ULocalFogVolumeComponent>(A);
				V->SetMobility(EComponentMobility::Movable);
				A->SetRootComponent(V);
				V->FogAlbedo=FLinearColor(.86f,.92f,1);V->FogPhaseG=.45f;
				V->RadialFogExtinction=0;V->HeightFogExtinction=0;V->HeightFogFalloff=2200;V->HeightFogOffset=0;
				V->RegisterComponent();
				Own=&MistFog.AddDefaulted_GetRef();
				Own->Fog=V;
			}
			Own->At=I;Own->bStays=true;Own->Up=0;
			const float Big=5.5f+1.5f*FMath::Frac(I*.618f);
			Own->Fog->SetWorldLocation(MistAt[I]);Own->Fog->SetWorldScale3D(FVector(Big));
		}
	}
	for (int32 I=0;I<MistFog.Num();I++)
	{
		auto& M=MistFog[I];
		if (!M.Fog.IsValid()) continue;
		M.Up=FMath::FInterpConstantTo(M.Up,M.bStays?1.f:0.f,Dt,.25f);
		const float Thick=.55f*MistNow*FMath::SmoothStep(0.f,1.f,M.Up)*(.75f+.25f*FMath::Sin(S->Time*.02f+I*1.7f));
		if (FMath::Abs(Thick-M.Shown)<.012f&&(Thick>0||M.Shown<=0)) continue;
		M.Shown=Thick;
		M.Fog->HeightFogExtinction=Thick;
		M.Fog->MarkRenderStateDirty();
	}
}
