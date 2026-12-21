#include "WWStation.h"
#include "WWGameState.h"
#include "WWInventoryComponent.h"
#include "WWText.h"
#include "Components/StaticMeshComponent.h"

AWWStation::AWWStation()
{
	bReplicates = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
}

FString AWWStation::Title() const
{
	switch (Type)
	{
	case EWWStationType::Workbench: return WWT(TEXT("Workbench"));
	case EWWStationType::Market: return WWT(TEXT("Lowmark supply crate"));
	default: return WWT(TEXT("Relay beacon"));
	}
}

TArray<FString> AWWStation::Options(const UWWInventoryComponent* Inv) const
{
	TArray<FString> Out;
	const AWWGameState* GS = GetWorld()->GetGameState<AWWGameState>();
	if (!Inv || !GS) return Out;

	if (Type == EWWStationType::Workbench)
	{
		for (const FWWRecipe& R : WWRules::Recipes()) Out.Add(WWRules::RecipeLine(R, Inv));
	}
	else if (Type == EWWStationType::Market)
	{
		for (FName Item : WWRules::Sellable())
		{
			const int32 N = Inv->CountOf(Item);
			Out.Add(WWF(TEXT("Sell all {0}:  {1} x {2} = {3} marks"), WWRules::Label(Item), N, WWRules::Price(Item), N * WWRules::Price(Item)));
		}
	}
	else
	{
		Out.Add(GS->bBeaconRepaired
			? WWT(TEXT("The beacon is online."))
			: WWF(TEXT("Repair:  1 Beacon Parts (have {0}), {1} marks (have {2})"), Inv->CountOf(WWRules::BeaconParts), int32(WWRules::BeaconCost), GS->Money));
	}
	return Out;
}

void AWWStation::Use(int32 Index, UWWInventoryComponent* Inv)
{
	AWWGameState* GS = GetWorld()->GetGameState<AWWGameState>();
	if (!HasAuthority() || !Inv || !GS) return;

	if (Type == EWWStationType::Workbench) WWRules::Craft(Index, Inv);
	else if (Type == EWWStationType::Market && WWRules::Sellable().IsValidIndex(Index))
	{
		const FName Item = WWRules::Sellable()[Index];
		const int32 N = Inv->CountOf(Item);
		if (N > 0 && Inv->Add(Item, -N)) GS->Money += N * WWRules::Price(Item);
	}
	else if (Type == EWWStationType::Beacon && Index == 0 && !GS->bBeaconRepaired
		&& GS->Money >= WWRules::BeaconCost && Inv->Add(WWRules::BeaconParts, -1))
	{
		GS->Money -= WWRules::BeaconCost;
		GS->bBeaconRepaired = true;
	}
	GS->Evaluate(Inv);
}
