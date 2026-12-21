#include "WWRules.h"
#include "WWInventoryComponent.h"
#include "WWText.h"

const TArray<FWWRecipe>& WWRules::Recipes()
{
	static const TArray<FWWRecipe> R = {
		{ "Plank", { { "Wood", 2 } } },
		{ "StoneBrick", { { "Stone", 2 } } },
		{ "IronFitting", { { "IronOre", 2 }, { "Wood", 1 } } },
		{ BeaconParts, { { "Plank", 6 }, { "IronFitting", 4 }, { "StoneBrick", 4 } } },
	};
	return R;
}

const FWWRecipe* WWRules::RecipeFor(FName Output)
{
	return Recipes().FindByPredicate([&](const FWWRecipe& R) { return R.Output == Output; });
}

bool WWRules::Craft(int32 Recipe, UWWInventoryComponent* Inv)
{
	if (!Inv || !Recipes().IsValidIndex(Recipe)) return false;
	const FWWRecipe& R = Recipes()[Recipe];
	for (const FWWIngredient& I : R.Inputs) if (Inv->CountOf(I.Item) < I.Count) return false;
	for (const FWWIngredient& I : R.Inputs) Inv->Add(I.Item, -I.Count);
	return Inv->Add(R.Output, 1);
}

FString WWRules::RecipeLine(const FWWRecipe& R, const UWWInventoryComponent* Inv)
{
	FString Needs;
	for (const FWWIngredient& I : R.Inputs)
		Needs += (Needs.IsEmpty() ? TEXT("") : TEXT(", ")) + WWF(TEXT("{0} {1} (have {2})"), I.Count, Label(I.Item), Inv->CountOf(I.Item));
	return WWF(TEXT("Craft {0}:  {1}"), Label(R.Output), Needs);
}

FString WWRules::CostLine(const FWWMachineDef& M)
{
	FString Out;
	for (const FWWIngredient& I : M.Cost) Out += FString::Printf(TEXT("%s%d %s"), Out.IsEmpty() ? TEXT("") : TEXT(", "), I.Count, *Label(I.Item));
	if (M.Marks) Out += (Out.IsEmpty() ? TEXT("") : TEXT(", ")) + WWF(TEXT("{0} marks"), M.Marks);
	return Out;
}

// The first three are the starter chain: Logger -> Sawmill -> Depot turns standing trees into marks unattended.
const TArray<FWWMachineDef>& WWRules::Machines()
{
	using K = EWWMachineKind;
	static const TArray<FWWMachineDef> M = {
		{ "Logger", TEXT("Logger"), TEXT("Cuts Wood from firs within 25 m."), TEXT("portable_generator"), 1.6f, K::Extract, "Wood", { { "Plank", 6 } }, 0 },
		{ "Sawmill", TEXT("Sawmill"), TEXT("Turns 2 Wood into 1 Plank."), TEXT("WoodenTable_03"), 1.2f, K::Craft, "Plank", { { "Plank", 8 }, { "Stone", 4 } }, 0 },
		{ "Depot", TEXT("Courier depot"), TEXT("Sells everything it receives."), TEXT("wooden_crate_02"), 1.5f, K::Sell, NAME_None, { { "Plank", 6 } }, 0 },
		{ "Quarry", TEXT("Quarry rig"), TEXT("Breaks Stone from grey rocks within 25 m."), TEXT("power_box_01"), 2.2f, K::Extract, "Stone", { { "Plank", 8 } }, 20 },
		{ "OreRig", TEXT("Ore rig"), TEXT("Digs Iron Ore from red boulders within 25 m."), TEXT("power_box_01"), 2.6f, K::Extract, "IronOre", { { "Plank", 8 }, { "StoneBrick", 4 } }, 30 },
		{ "StoneCutter", TEXT("Stone cutter"), TEXT("Turns 2 Stone into 1 Stone Brick."), TEXT("metal_toolbox"), 3.f, K::Craft, "StoneBrick", { { "Plank", 6 }, { "Stone", 6 } }, 0 },
		{ "Forge", TEXT("Forge"), TEXT("Turns 2 Iron Ore and 1 Wood into 1 Iron Fitting."), TEXT("old_military_crate"), 2.f, K::Craft, "IronFitting", { { "StoneBrick", 8 }, { "Plank", 6 } }, 40 },
		{ "Storage", TEXT("Storage crate"), TEXT("Keeps up to 200 of each item that machines send it."), TEXT("old_military_crate"), 1.4f, K::Store, NAME_None, { { "Plank", 10 } }, 0 },
	};
	return M;
}

// Raw goods pay almost nothing; worked goods pay. That gap is the reason to automate later.
static const TArray<TPair<FName, int32>>& Prices()
{
	static const TArray<TPair<FName, int32>> P = {
		{ "Wood", 1 }, { "Stone", 1 }, { "IronOre", 2 }, { "Plank", 4 }, { "StoneBrick", 4 }, { "IronFitting", 9 },
	};
	return P;
}

const TArray<FName>& WWRules::Sellable()
{
	static const TArray<FName> S = [] { TArray<FName> A; for (const auto& P : Prices()) A.Add(P.Key); return A; }();
	return S;
}

int32 WWRules::Price(FName Item)
{
	for (const auto& P : Prices()) if (P.Key == Item) return P.Value;
	return 0;
}

FString WWRules::Label(FName Item)
{
	return WWT(*FName::NameToDisplayString(Item.ToString(), false));
}

const TArray<FWWObjective>& WWRules::Objectives()
{
	static const TArray<FWWObjective> O = {
		{ TEXT("Chop 10 Wood (left mouse, axe)"),
		  TEXT("[Dead radio. Static.]\nNote to self: the relay beacon at camp is dead and Lowmark is three days' walk.\nNo one is coming. Start with what the forest gives. Wood first.") },
		{ TEXT("Craft 4 Planks (Tab: craft by hand, or use the workbench)"),
		  TEXT("Note to self: the old Wildworks crew left a workbench under the firs.\nForty years of rain and it still stands. Cut the logs into planks.") },
		{ TEXT("Sell goods at the supply crate: reach 30 marks"),
		  TEXT("Note to self: Lowmark's courier drone still checks this crate at dusk.\nWhat I leave in it, they pay for in marks. Raw logs are worth almost nothing. Planks are better.") },
		{ TEXT("Mine 8 Stone and 6 Iron Ore (Q switches to the pickaxe)"),
		  TEXT("Note to self: the beacon housing is cracked and its fittings are rust.\nGrey rock for the base. The red boulders up the slope carry iron.") },
		{ TEXT("Craft Beacon Parts (Tab, or the workbench)"),
		  TEXT("Note to self: bricks for the base, fittings for the mast, planks to brace it.\nAll by hand. There has to be a better way than this.") },
		{ TEXT("Repair the beacon (Beacon Parts + 60 marks for a power cell)"),
		  TEXT("Note to self: parts are ready. Lowmark sells power cells: 60 marks.\nFit it, switch it on, and find out if anyone still listens on the Wildworks band.") },
		{ TEXT("Chapter 0 complete. Automate: build (B) a Logger, a Sawmill and a Depot close together."),
		  TEXT("ADA (Lowmark dispatch): ...is that the forest beacon? That band has been silent for forty years.\nWhoever you are: there are machines sleeping under that hill. Tenders. The old crew built them to work.\nWake one, and you will never swing that axe alone again.") },
	};
	return O;
}
