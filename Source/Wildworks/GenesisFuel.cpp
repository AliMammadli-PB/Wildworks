#include "GenesisFuel.h"
#include "FuelRules.h"
#include "GenesisWorld.h"
static_assert(WWBurn::KilnLog == UGenesisSave::SmeltSeconds, "one log melts one piece");
namespace
{
	TArray<FName> FuelNames(TFunctionRef<bool(const WWBurn::FFuel&)> Which)
	{
		TArray<FName> Out;
		for (const auto& F : WWBurn::All) if (Which(F)) Out.Add(FName(F.Item));
		return Out;
	}
}
const WWBurn::FFuel* WWFuel::Of(FName K)
{
	static const TMap<FName, const WWBurn::FFuel*> All = [] { TMap<FName, const WWBurn::FFuel*> Out; for (const auto& F : WWBurn::All) Out.Add(FName(F.Item), &F); return Out; }();
	return All.FindRef(K);
}
bool WWFuel::Burns(FName K) { return Of(K) != nullptr; }
bool WWFuel::Dear(FName K) { const auto* F = Of(K); return F && F->bDear; }
float WWFuel::Open(FName K) { const auto* F = Of(K); return F ? F->Open : 0; }
float WWFuel::Kiln(FName K) { const auto* F = Of(K); return F ? WWBurn::InKiln(*F) : 0; }
float WWFuel::Burner(FName K) { const auto* F = Of(K); return F ? WWBurn::InBurner(*F) : 0; }
float WWFuel::Bio(FName K) { const auto* F = Of(K); return F ? F->Bio : 0; }
float WWFuel::Lies(const TArray<FWWStack>& In) { float Out = 0; for (const auto& T : In) Out += Open(T.Item) * T.Count; return Out; }
const TArray<FName>& WWFuel::Row() { static const TArray<FName> Out = FuelNames([](const WWBurn::FFuel&) { return true; }); return Out; }
const TArray<FName>& WWFuel::Quick() { static const TArray<FName> Out = FuelNames([](const WWBurn::FFuel& F) { return F.bQuick; }); return Out; }
const TArray<FName>& WWFuel::Order()
{
	static const TArray<FName> Out = [] { auto All = Row(); All.StableSort([](FName A, FName B) { return Open(A) < Open(B); }); return All; }();
	return Out;
}

// ---- fires of the world
static bool FuelOven(const FGenesisDef& D) { return D.Requires == "Kiln" && D.Group == "Craft" && D.Cost.Num() == 2; }
// Whatever burns melts what a log melts. Sand and stone want the heat of coal.
bool UGenesisSave::Fires(const FGenesisDef& D, FName Fuel) { return D.Cost.Num() == 2 && (Fuel == D.Cost[1].Item || (D.Cost[1].Item == "Wood" && WWFuel::Burns(Fuel))); }
float UGenesisSave::KilnNeeds(const FGenesisDef& D) { return D.Cost.Num() == 2 ? WWFuel::Kiln(D.Cost[1].Item) * D.Cost[1].Count : 0; }
float UGenesisSave::BurnSeconds(FName K) { return WWFuel::Open(K); }
float UGenesisSave::Burning(const FGXUnit& U) { return U.Fuel + WWFuel::Lies(U.Input); }
const FGenesisDef* UGenesisSave::Smelts(const FGXUnit& U) const
{
	const FGenesisDef* Out = nullptr;
	for (const auto& D : Catalog->Entries)
	{
		if (!FuelOven(D) || (Out && D.Item != U.Recipe) || WWStacks::Count(U.Input, D.Cost[0].Item) < D.Cost[0].Count) continue;
		// What is left of a log does not melt what wants coal. Under a thing it is making already the heat is of the right kind.
		if ((U.Fuel > WWBurn::Least && (Fires(D, "Wood") || D.Item == U.Recipe)) || U.Input.ContainsByPredicate([&](const FWWStack& T) { return T.Count > 0 && Fires(D, T.Item); })) Out = &D;
	}
	return Out;
}
bool UGenesisSave::Starved(const FGXUnit& U) const
{
	return U.Kind == "Kiln" && !Smelts(U) && Catalog->Entries.ContainsByPredicate([&](const FGenesisDef& D) { return FuelOven(D) && WWStacks::Count(U.Input, D.Cost[0].Item) >= D.Cost[0].Count; });
}
int32 UGenesisSave::InKiln(const FGXUnit& U) const
{
	const auto* Now = Def(U.Recipe);
	float Rest = U.Fuel + (Now && FuelOven(*Now) ? U.Progress / SmeltSeconds * KilnNeeds(*Now) : 0), Weak = 0, Hot = 0; // coal is counted apart: some things melt over nothing else
	for (const auto& T : U.Input) (T.Item == "Coal" ? Hot : Weak) += WWFuel::Kiln(T.Item) * T.Count;
	int32 Out = 0;
	for (const auto& D : Catalog->Entries)
	{
		const int32 Ores = FuelOven(D) ? WWStacks::Count(U.Input, D.Cost[0].Item) / FMath::Max(1, D.Cost[0].Count) : 0;
		if (Ores <= 0) continue;
		const bool bAny = Fires(D, "Wood"), bRest = bAny || D.Item == U.Recipe;
		const float Needs = FMath::Max(KilnNeeds(D), .1f);
		const int32 Its = FMath::Min(Ores, int32(((bRest ? Rest : 0) + Hot + (bAny ? Weak : 0) + .01f) / Needs));
		float Goes = Its * Needs;
		for (float* From : { &Rest, &Weak, &Hot })
			if ((From != &Weak || bAny) && (From != &Rest || bRest)) { const float N = FMath::Min(Goes, *From); *From -= N; Goes -= N; }
		Out += Its;
	}
	return Out;
}
// The ore is paid when the piece is done, the fuel as it burns. Without fuel a piece waits half melted; without ore the fire goes out and keeps what is left in it.
void UGenesisSave::TendKiln(FGXUnit& U, float Step)
{
	const auto* D = Smelts(U);
	U.Live = U.Busy = D != nullptr;
	if (!D)
	{
		const auto* Was = Def(U.Recipe);
		if (!Was || !FuelOven(*Was) || WWStacks::Count(U.Input, Was->Cost[0].Item) < Was->Cost[0].Count) U.Progress = 0;
		return;
	}
	if (U.Recipe != D->Item)
	{
		if (!U.Recipe.IsNone()) U.Progress = 0;
		U.Recipe = D->Item; // cold, it remembers what was chosen
	}
	auto Next = [&]
	{
		for (FName K : WWFuel::Order()) if (Fires(*D, K) && WWStacks::Count(U.Input, K) > 0 && WWStacks::Add(U.Input, K, -1)) return WWFuel::Kiln(K);
		return 0.f;
	};
	if (WWBurn::Kiln(U.Fuel, U.Progress, Step, SmeltSeconds, FMath::Max(KilnNeeds(*D), .1f) / SmeltSeconds, Next) != WWBurn::EKiln::Done) return;
	WWStacks::Add(U.Input, D->Cost[0].Item, -D->Cost[0].Count);
	WWStacks::Add(U.Output, D->Item, 1); Did(D->Item); Milestones.AddUnique(D->Item);
}
// Out of a chest full of everything, or a line that carries anything, no belt burns planks and rope. A press that makes planks and a sorter set to them were pointed there on purpose.
bool UGenesisSave::Burnt(const FGXUnit& From, const FGXUnit& To, FName K)
{
	return To.Kind != "Bio" || !WWFuel::Dear(K) || !(Store(From.Kind) || Relay(From.Kind)) || (From.Kind == "Sorter" && From.Recipe == K);
}
