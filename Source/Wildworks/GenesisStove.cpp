#include "GenesisStove.h"
#include "GenesisFuel.h"
#include "GenesisWare.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWPad.h"
#include "WWSettings.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))
static constexpr float GXStoveNone = .01f; // seconds: rounding, not fuel

// ---- the row in the window of the kiln
TArray<FName> FGXStove::Row(const FGXUnit& U) const
{
	TArray<FName> Out;
	if (U.Kind != "Kiln") return Out;
	for (FName K : WWFuel::Row())
		if (const auto* D = S->Def(K); D && (S->Knows(*D) || C->Inventory->CountOf(K) > 0 || WWStacks::Count(U.Input, K) > 0)) Out.Add(K);
	return Out;
}
int32 FGXStove::Fit(const FGXUnit& U, FName K) const
{
	const float Its = WWFuel::Kiln(K), Free = Room(U) - Usable(U) - GXStoveNone;
	return Its <= 0 || Free <= 0 ? 0 : FMath::CeilToInt32(Free / Its);
}
float FGXStove::Heat(const FGXUnit& U, const FGenesisDef& D) const
{
	float Out = U.Fuel + (U.Recipe == D.Item ? U.Progress / UGenesisSave::SmeltSeconds * UGenesisSave::KilnNeeds(D) : 0);
	for (const auto& T : U.Input) if (UGenesisSave::Fires(D, T.Item)) Out += WWFuel::Kiln(T.Item) * T.Count;
	return Out;
}
TArray<FWWStack> FGXStove::Lay(const FGenesisDef& D, float& Lack) const
{
	TArray<FWWStack> Out;
	auto Order = WWFuel::Quick(); Order.Add("Coal");
	for (FName K : Order)
	{
		if (Lack <= GXStoveNone || !UGenesisSave::Fires(D, K)) continue;
		if (const int32 N = FMath::Min(Home.Has(K), FMath::CeilToInt32((Lack - GXStoveNone) / WWFuel::Kiln(K))); N > 0) { Out.Add({ K, N }); Lack -= N * WWFuel::Kiln(K); }
	}
	return Out;
}
TArray<FWWStack> FGXStove::Price(const FGenesisDef& D) const
{
	if (D.Requires != "Kiln" || D.Cost.Num() != 2 || Home.Has(D.Cost[1].Item) >= D.Cost[1].Count) return D.Cost;
	float Lack = UGenesisSave::KilnNeeds(D);
	auto Out = Lay(D, Lack);
	if (Lack > GXStoveNone) return D.Cost;
	Out.Insert(D.Cost[0], 0);
	return Out;
}
int32 FGXStove::Put(FGXUnit& U, FName K, int32 N)
{
	if (!C->HasAuthority() || !WWFuel::Burns(K)) return 0;
	if (N < 0) return WWStacks::Count(U.Input, K) > 0 ? Home.KilnMove(U, K, N, true) : 0;
	const int32 Have = Home.Has(K);
	if (Have <= 0) { Home.SelfLacks(K); Home.Feedback(Home.Name(K) + GX(": səndə yoxdur", ": you have none", ": sende yok")); return 0; }
	if (!Home.KilnUses(U, K)) { Home.KilnMove(U, K, 1, true); return 0; } // it says which fuel this ore wants
	const int32 Goes = FMath::Min3(N, Have, Fit(U, K));
	if (Goes <= 0) { Home.Feedback(GX("Soba yanacaqla doludur", "The kiln is full of fuel", "Ocak yakıtla dolu")); return 0; }
	Home.Pay({ { K, Goes } });
	WWStacks::Add(U.Input, K, Goes);
	return Goes;
}
void FGXStove::Click(int32 I, bool bAll)
{
	auto* U = Home.ChestHere();
	if (!U) return;
	const auto All = Row(*U);
	if (All.IsValidIndex(I)) C->Sound(Put(*U, All[I], bAll ? MAX_int32 : 1) ? C->PickSounds : C->UiBack, .6f);
}
void FGXStove::Wheel(int32 I, bool bIn)
{
	auto* U = Home.ChestHere();
	if (!U) return;
	const auto All = Row(*U);
	if (!All.IsValidIndex(I) || (!bIn && WWStacks::Count(U->Input, All[I]) <= 0)) return;
	C->Sound(Put(*U, All[I], bIn ? 1 : -1) ? C->PickSounds : C->UiBack, .5f);
}
void FGXStove::Key(int32 I)
{
	const auto* PC = Cast<APlayerController>(C->GetController());
	Click(I, PC && PC->IsInputKeyDown(WWKey("Run")));
}
void FGXStove::TakeBack()
{
	auto* U = Home.ChestHere();
	if (!U || U->Kind != "Kiln" || !C->HasAuthority()) return;
	int32 Went = 0;
	const auto Lies = U->Input; // it changes on the way
	for (const auto& T : Lies) if (WWFuel::Burns(T.Item)) Went += Home.KilnMove(*U, T.Item, -T.Count, true);
	C->Sound(Went ? C->PickSounds : C->UiBack, .6f);
}
float FGXStove::Lasts(const FGXUnit& U) const
{
	const auto* D = Home.KilnChosen(U);
	const float Out = U.Fuel + Usable(U);
	return D ? Out * UGenesisSave::SmeltSeconds / FMath::Max(.1f, UGenesisSave::KilnNeeds(*D)) : Out;
}
float FGXStove::Usable(const FGXUnit& U) const
{
	const auto* D = Home.KilnChosen(U);
	float Out = 0;
	for (const auto& T : U.Input) if (!D || UGenesisSave::Fires(*D, T.Item)) Out += WWFuel::Kiln(T.Item) * T.Count;
	return Out;
}
float FGXStove::Room(const FGXUnit& U) const
{
	const auto* D = Home.KilnChosen(U);
	return UGenesisSave::SmeltMost * (D ? UGenesisSave::KilnNeeds(*D) : UGenesisSave::SmeltSeconds);
}
FString FGXStove::Bill(const FGenesisDef& D) const
{
	FString Out;
	for (int32 I = 0; I < D.Cost.Num(); I++)
		Out += (I ? TEXT(" + ") : TEXT("")) + (I == 1 && UGenesisSave::Fires(D, "Wood") ? GX("yanacaq", "fuel", "yakıt") : FString::Printf(TEXT("%d "), D.Cost[I].Count) + Home.Name(D.Cost[I].Item));
	return Out;
}
FString FGXStove::Secs(const UGenesisSession& Of, float T)
{
	if (T >= 59.5f) { const int32 N = FMath::RoundToInt32(T); return FString::Printf(TEXT("%d:%02d"), N / 60, N % 60); }
	FString Out = T < 9.95f && FMath::Abs(T - FMath::RoundToFloat(T)) > .04f ? FString::Printf(TEXT("%.1f"), T) : FString::FromInt(FMath::RoundToInt32(T));
	const FString Dot = Of.Tr(TEXT(","), TEXT("."), TEXT(","));
	return Out.Replace(TEXT("."), *Dot) + Of.Tr(TEXT(" san"), TEXT(" s"), TEXT(" sn"));
}
// How long one of it burns under what is melted now: glass wants twice the heat, so there a coal is gone in half the time.
static float GXStoveOne(const UGenesisSession& Of, const FGXUnit& U, FName K)
{
	const auto* D = Of.KilnChosen(U);
	return WWFuel::Kiln(K) * (D ? UGenesisSave::SmeltSeconds / FMath::Max(.1f, UGenesisSave::KilnNeeds(*D)) : 1.f);
}
FString FGXStove::Tip(const FGXUnit& U, int32 I) const
{
	const auto All = Row(U);
	if (!All.IsValidIndex(I)) return FString();
	const FName K = All[I];
	if (!Home.KilnUses(U, K)) return Home.Name(K) + GX(": bunu əritməyə istisi çatmır, kömür lazımdır", ": not hot enough for this, it takes coal", ": bunu eritmeye ısısı yetmez, kömür gerekir");
	const int32 In = WWStacks::Count(U.Input, K);
	return Home.Name(K) + GX(": biri yanır ", ": one burns for ", ": biri yanar ") + Secs(Home, GXStoveOne(Home, U, K)) + TEXT("     ") + GX("səndə ", "you have ", "sende ") + FString::FromInt(Home.Has(K))
		+ (In ? TEXT("     ") + GX("odda ", "in the fire ", "ateşte ") + FString::FromInt(In) : FString());
}
void FGXStove::Draw(FGXWare& Ware, const FChestLay& P, const FGXUnit& U, int32 Hover) const
{
	using namespace GXC;
	auto& Brush = Ware.P;
	const auto All = Row(U);
	const float X0 = P.Left(false), Head = X0 + Brush.Write(GX("Nə yansın?", "What shall burn?", "Ne yansın?"), X0, P.FuelY() - 17, 19, Text) + 22;
	const bool bPad = WWPad::Used();
	Brush.Squeeze(bPad ? GX("A bir dənə     X nə qədər sığır     D-Down geri al", "A one     X as many as fit     D-Down take back", "A bir tane     X sığdığı kadar     D-Down geri al")
		: GX("Sol düymə bir dənə     Sağ düymə nə qədər sığır     Təkər aşağı geri al", "Left button one     Right button as many as fit     Wheel down take back", "Sol tuş bir tane     Sağ tuş sığdığı kadar     Teker aşağı geri al"),
		X0 + P.Half, P.FuelY() - 17, 17, X0 + P.Half - Head, Muted, nullptr, 2);
	for (int32 I = 0; I < All.Num(); I++)
	{
		const FName K = All[I];
		const FBox2D B = P.FuelCell(I);
		const float X = B.Min.X, Y = B.Min.Y, Wide = B.GetSize().X, High = B.GetSize().Y, Mid = X + Wide / 2;
		const int32 Have = Home.Has(K), In = WWStacks::Count(U.Input, K);
		const bool bUse = Home.KilnUses(U, K);
		Ware.Cell(X, Y, Wide, High, Hover == First + I && bUse && Have > 0, In > 0);
		Home.Icon(Brush.H, K, Mid, Y + 45, FMath::Min(54.f, Wide - 18), Brush.K);
		if (!bUse || (Have <= 0 && In <= 0)) Brush.Box(X + 6, Y + 6, Wide - 12, High - 12, Hex(0x0B1114, bUse ? .55f : .74f));
		if (Have > 0) Ware.Count(Have, X + Wide, Y);
		if (!bPad && I < 7) Brush.Write(FString::FromInt(3 + I), X + 10, Y + 17, 15, Muted);
		Brush.Squeeze(Secs(Home, GXStoveOne(Home, U, K)), Mid, Y + (In ? 79 : 88), 17, Wide - 12, bUse ? Text : Muted, nullptr, 1);
		if (In) Brush.Squeeze(FString::FromInt(In) + GX(" odda", " in it", " ateşte"), Mid, Y + 97, 15, Wide - 12, Copper, nullptr, 1);
	}
}
void FGXStove::DrawFire(FGXWare& Ware, const FBox2D& B, const FGXUnit& U) const
{
	auto& Brush = Ware.P;
	TArray<FWWStack> Lies;
	for (FName K : WWFuel::Row()) if (const int32 N = WWStacks::Count(U.Input, K); N > 0) Lies.Add({ K, N });
	const float Size = B.GetSize().X;
	if (Lies.Num() == 1)
	{
		Home.Icon(Brush.H, Lies[0].Item, B.Min.X + Size / 2, B.Min.Y + Size / 2 + 8, Size - 46, Brush.K);
		Ware.Count(Lies[0].Count, B.Max.X, B.Min.Y);
		return;
	}
	const float Each = Size / 2 - 8;
	for (int32 I = 0; I < FMath::Min(4, Lies.Num()); I++) // a quarter for each kind; beyond four the last quarter says how many more there are
	{
		const float X = B.Min.X + 8 + Each * (I % 2) + Each / 2, Y = B.Min.Y + 8 + Each * (I / 2) + Each / 2;
		if (I == 3 && Lies.Num() > 4) { Brush.Write(FString::Printf(TEXT("+%d"), Lies.Num() - 3), X, Y, 22, GXC::Muted, nullptr, 1); break; }
		Home.Icon(Brush.H, Lies[I].Item, X - 5, Y - 5, Each - 18, Brush.K);
		Brush.Write(FString::FromInt(Lies[I].Count), X + Each / 2 - 7, Y + Each / 2 - 11, 17, GXC::Text, TEXT("SemiBold"), 2);
	}
}

// ---- a campfire, the wood generator, the biomass burner
static TArray<FName> GXStoveQuick(FName Kind)
{
	auto Out = WWFuel::Quick();
	if (Kind == "Bio") Out.Insert("Biomass", 0); // it was pressed for this
	return Out;
}
bool FGXStove::Ready(const FGXUnit& U) const
{
	return (U.Kind == "Campfire" && C->Inventory->CountOf("Meat") + C->Inventory->CountOf("Fish") > 0) || GXStoveQuick(U.Kind).ContainsByPredicate([&](FName K) { return C->Inventory->CountOf(K) > 0 && S->Accepts(U, K) && !S->Full(U, K); });
}
int32 FGXStove::Quick(FGXUnit& U)
{
	const bool bPit = U.Kind == "Campfire"; // five pieces keep it for a while: the rest of the wood stays with him
	int32 Went = 0;
	for (FName K : GXStoveQuick(U.Kind))
		for (int32 N = 0; N < 20 && !(bPit && Went >= 5) && S->Accepts(U, K) && !S->Full(U, K) && C->Inventory->CountOf(K) > 0 && C->Inventory->Add(K, -1); N++) { WWStacks::Add(U.Input, K, 1); Went++; }
	return Went;
}
FGXUnit* FGXStove::Near(FName K) const
{
	FGXUnit* Out = nullptr;
	double Least = 440;
	if (WWFuel::Burns(K)) for (auto& U : S->Units) if (const double Far = FVector::Dist(U.Pos, C->GetActorLocation()); Far < Least && Feeds(U.Kind) && S->Accepts(U, K)) { Least = Far; Out = &U; }
	return Out;
}
void FGXStove::Burn(FName K, int32 N)
{
	auto* U = Near(K);
	if (!U || !C->HasAuthority()) return;
	int32 Went = 0;
	while (Went < N && !S->Full(*U, K) && C->Inventory->CountOf(K) > 0 && C->Inventory->Add(K, -1)) { WWStacks::Add(U->Input, K, 1); Went++; }
	C->Sound(Went ? C->PickSounds : C->UiBack, .6f);
	if (Went) Home.Feedback(FString::Printf(TEXT("%d   "), Went) + Home.Name(K) + TEXT("   ") + Home.Name(U->Kind) + GX(": odda", ": in the fire", ": ateşte"));
	else Home.Feedback(Home.Name(U->Kind) + GX(" doludur", " is full", " dolu"));
}

// ---- in words
void FGXStove::Tell(const FGXUnit& U) const
{
	const bool bKiln = U.Kind == "Kiln";
	const auto Quick1 = GXStoveQuick(U.Kind);
	auto Much = [&](FName K) { return bKiln ? Home.Has(K) : C->Inventory->CountOf(K); };
	auto Goes = [&](FName K) { return Much(K) > 0 && (bKiln ? Home.KilnUses(U, K) : S->Accepts(U, K)); };
	const auto* Dear = WWFuel::Row().FindByPredicate([&](FName K) { return Goes(K) && !Quick1.Contains(K); });
	const auto* D = bKiln ? Home.KilnChosen(U) : nullptr;
	C->Sound(C->UiBack, .5f);
	if (!bKiln && Quick1.ContainsByPredicate(Goes)) Home.Feedback(Home.Name(U.Kind) + GX(" doludur", " is full", " dolu"));
	else if (Dear) Home.Feedback(Home.Name(*Dear) + (bKiln ? GX(" özü oda getmir, yandırmaq istəsən aşağıdan seç", " never goes on the fire by itself, choose it below to burn it", " kendiliğinden ateşe gitmez, yakmak istersen aşağıdan seç")
		: GX(" özü oda getmir. Yandırmaq üçün: ", " never goes on the fire by itself. To burn it: ", " kendiliğinden ateşe gitmez. Yakmak için: ") + WWKeySays("Pack") + (WWPad::Used() ? GX(" çanta, üstündə X, sonra Oda at", " pack, X on it, then Put on the fire", " çanta, üstünde X, sonra Ateşe at") : GX(" çanta, üstündə sağ düymə, sonra Oda at", " pack, right button on it, then Put on the fire", " çanta, üstünde sağ tuş, sonra Ateşe at"))));
	else
	{
		Home.SelfLacks(D && !UGenesisSave::Fires(*D, "Wood") ? D->Cost[1].Item : FName("Burn"));
		const FWWStack* Most = nullptr; // a fire he comes to with his arms full of stones
		const bool bWaits = WWStacks::Count(U.Input, "Meat") + WWStacks::Count(U.Input, "Fish") > 0; // meat lies on it already: he wants the fire, and is not asking what else would burn
		if (!bKiln && !bWaits) for (const auto& T : C->Inventory->GetStacks()) if (T.Count > 0 && !S->Accepts(U, T.Item) && !WWFuel::Burns(T.Item) && T.Item != "Axe" && T.Item != "Pick" && T.Item != "Lantern" && (!Most || T.Count > Most->Count)) Most = &T;
		Home.Feedback(Most ? Refuses(Most->Item) : D && !UGenesisSave::Fires(*D, "Wood") ? Home.Name(D->Cost[0].Item) + GX(" üçün yanacaq: ", " needs this fuel: ", " için yakıt: ") + Home.Name(D->Cost[1].Item)
			: GX("Yanacaq lazımdır: odun, budaq, yarpaq, lif və ya kömür", "It needs fuel: wood, branches, leaves, fibre or coal", "Yakıt gerekli: odun, dal, yaprak, lif ya da kömür"));
	}
	Home.ToastTime = 6;
}
FString FGXStove::Refuses(FName K) const
{
	static const TSet<FName> Ores = { "IronOre", "CopperOre", "Titanium" }, Metals = { "Ingot", "Copper", "Plate", "Gear", "Cable", "Motor" }, Raw = { "Meat", "Fish" },
		Foods = { "Berry", "Roast", "FishRoast", "Burnt", "FishBurnt", "DriedMeat" }, Tools = { "Axe", "Pick", "Lantern", "Raft", "Rowboat", "Truck" }, Fumes = { "Plastic", "Circuit", "Computer", "NeuralChip", "Model", "Filter", "Sulfur" };
	const FString Its = Home.Name(K);
	FString Out = Ores.Contains(K) ? Its + GX(" yanmır, odun sobasında əriyir", " does not burn, it melts in the kiln", " yanmaz, ocakta erir")
		: Metals.Contains(K) ? Its + GX(": metaldır, yanmır", ": that is metal, it does not burn", ": metal bu, yanmaz")
		: Raw.Contains(K) ? Its + GX(": yandırma, tonqalda qızart", ": do not burn it, roast it on a campfire", ": yakma, kamp ateşinde kızart")
		: Foods.Contains(K) ? Its + GX(": yeməkdir, yandırma", ": that is food, do not burn it", ": yemek bu, yakma")
		: Tools.Contains(K) ? Its + GX(": sənə lazım olacaq, oda atma", ": you will need it, keep it out of the fire", ": sana lazım olacak, ateşe atma")
		: Fumes.Contains(K) ? Its + GX(": tüstüsü zəhərlidir, yandırma", ": its smoke is poison, do not burn it", ": dumanı zehirli, yakma")
		: K == "Coat" ? Its + GX(": səni isidir, yandırma", ": it keeps you warm, do not burn it", ": seni ısıtıyor, yakma")
		: K == "Water" ? Its + GX(": odu söndürər", ": it would put the fire out", ": ateşi söndürür")
		: Its + GX(" yanmır", " does not burn", " yanmaz");
	// Better than a list of what burns: what he has of it.
	FString Has1;
	int32 N = 0;
	for (FName F : WWFuel::Row()) if (const int32 Much = N < 3 ? Home.Has(F) : 0; Much > 0) { Has1 += (N++ ? TEXT(", ") : TEXT("")) + Home.Name(F) + FString::Printf(TEXT(" %d"), Much); }
	return Out + TEXT(". ") + (N ? GX("Səndə yanan var: ", "You have something that does: ", "Sende yanan var: ") + Has1 : GX("Yanan şeylər: odun, budaq, yarpaq, lif, kömür", "What burns: wood, branches, leaves, fibre, coal", "Yananlar: odun, dal, yaprak, lif, kömür"));
}
#undef GX
