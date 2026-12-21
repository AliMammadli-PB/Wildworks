#pragma once

#include "CoreMinimal.h"
#include "WWRules.generated.h"

UENUM()
enum class EWWTool : uint8 { Axe, Pickaxe };

UENUM()
enum class EWWStationType : uint8 { Workbench, Market, Beacon };

struct FWWIngredient { FName Item; int32 Count; };
struct FWWRecipe { FName Output; TArray<FWWIngredient> Inputs; };
struct FWWObjective { FString Text; FString Radio; };

enum class EWWMachineKind : uint8 { Extract, Craft, Sell, Store };
/** A machine the player builds. Item is what an Extract machine harvests, or the recipe output a Craft machine makes. */
struct FWWMachineDef
{
	FName Id; const TCHAR* Name; const TCHAR* About; const TCHAR* Mesh; float Scale;
	EWWMachineKind Kind; FName Item; TArray<FWWIngredient> Cost; int32 Marks;
};
class UWWInventoryComponent;

/** All tuning numbers and story text of the demo chapter live here, in one place. */
namespace WWRules
{
	const TArray<FWWRecipe>& Recipes();
	const FWWRecipe* RecipeFor(FName Output);
	/** Server only: make recipe number Recipe once from this inventory. False if something is missing. */
	bool Craft(int32 Recipe, UWWInventoryComponent* Inventory);
	/** "Craft Plank:  2 Wood (have 3)" in the player's language. */
	FString RecipeLine(const FWWRecipe& Recipe, const UWWInventoryComponent* Inventory);
	/** "6 Plank, 10 marks" in the player's language. */
	FString CostLine(const FWWMachineDef& Machine);
	/** Machines in build-menu order. */
	const TArray<FWWMachineDef>& Machines();
	/** Items the market buys, in menu order. */
	const TArray<FName>& Sellable();
	int32 Price(FName Item);
	/** "IronOre" -> "Iron Ore", in the player's language. */
	FString Label(FName Item);
	const TArray<FWWObjective>& Objectives();

	inline const int32 BeaconCost = 60;
	inline const FName BeaconParts = "BeaconParts";
	// Machines: one unit of work every MachineSeconds, MachineCap items held per kind, harvest within
	// ExtractRange cm, and hand output to a machine that uses it within LinkRange cm.
	inline const int32 MachineSeconds = 3;
	inline const int32 MachineCap = 20;
	inline const int32 StoreCap = 200;
	inline const float ExtractRange = 2500.f;
	inline const float LinkRange = 900.f;
}
