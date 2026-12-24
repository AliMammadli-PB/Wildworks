// The kiln in the window of a chest (GenesisChest.cpp): ore and fuel on the left, the fire in the middle, what is done on the right.
// It holds one kind of ore and one kind of fuel at a time, and burns only while it has both.
#include "GenesisSession.h"
#include "GenesisWare.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "Engine/World.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
// Whoever has a kiln and ore melts it, whatever the age: in the Copper Age it sent iron ore back as something that neither melts nor burns (bug 225).
// What is made of the metal still waits for its age.
bool UGenesisSession::KilnKnows(const FGenesisDef& D) const
{
	return D.Requires == "Kiln" && D.Group == "Craft" && D.Cost.Num() == 2 && (S->Knows(D) || D.Cost[1].Item == "Wood");
}
const FGenesisDef* UGenesisSession::KilnMakes(FName Raw) const
{
	return S->Catalog->Entries.FindByPredicate([&](const FGenesisDef& D) { return KilnKnows(D) && D.Cost[0].Item == Raw; });
}
int32 UGenesisSession::KilnRole(FName Item) const
{
	if (KilnMakes(Item)) return 0;
	return S->Catalog->Entries.ContainsByPredicate([&](const FGenesisDef& D) { return KilnKnows(D) && UGenesisSave::Fires(D, Item); }) ? 1 : -1;
}
FString UGenesisSession::KilnRefuses(FName Item) const
{
	const auto* Later = S->Catalog->Entries.FindByPredicate([&](const FGenesisDef& D) { return D.Requires == "Kiln" && D.Group == "Craft" && D.Cost.Num() == 2 && D.Cost[0].Item == Item; });
	if (Later && Eras().IsValidIndex(Later->Era))
	{
		const auto& E = Eras()[Later->Era];
		return Name(Item) + GX("   sonra əriyəcək: ", "   will melt later: ", "   sonra eriyecek: ") + Tr(E.Az, E.En, E.Turk);
	}
	return Name(Item) + GX("   sobaya girmir. Filiz, odun və ya kömür qoy", "   does not go into the kiln. Put in ore, wood or coal", "   ocağa girmez. Cevher, odun ya da kömür koy");
}
void UGenesisSession::KilnLater(FName Done)
{
	int32 From = MAX_int32;
	for (const auto& D : S->Catalog->Entries) if (WWStacks::Count(D.Cost, Done) > 0) From = FMath::Min(From, D.Era);
	if (From <= S->Age() || !Eras().IsValidIndex(From)) return;
	const auto& E = Eras()[From];
	Feedback(Name(Done) + GX("   saxla, bu dövrdə lazım olacaq: ", "   keep it, it is needed in this age: ", "   sakla, bu çağda gerekecek: ") + Tr(E.Az, E.En, E.Turk));
}
// With an ore in it, only that ore and what melts it are of use: iron and copper take wood or coal, sand takes coal.
bool UGenesisSession::KilnUses(const FGXUnit& U, FName Item) const
{
	const FName Ore = KilnLies(U, 0);
	const auto* Out = Ore.IsNone() ? nullptr : KilnMakes(Ore);
	return Out ? Item == Out->Cost[0].Item || UGenesisSave::Fires(*Out, Item) : KilnRole(Item) >= 0;
}
FName UGenesisSession::KilnLies(const FGXUnit& U, int32 Place) const
{
	if (Place == 2) return U.Output.IsEmpty() ? FName() : U.Output[0].Item;
	if (const auto* Now = Place == 0 && !U.Recipe.IsNone() ? S->Def(U.Recipe) : nullptr; Now && Now->Cost.Num() == 2) return Now->Cost[0].Item; // an older save may hold two ores: the one that burns now
	for (const auto& T : U.Input) if (KilnRole(T.Item) == Place) return T.Item;
	return NAME_None;
}
int32 UGenesisSession::KilnMove(FGXUnit& U, FName Item, int32 N, bool bTell)
{
	if (N < 0)
	{
		const bool bDone = WWStacks::Count(U.Output, Item) > 0;
		auto& From = bDone ? U.Output : U.Input;
		const int32 Want = FMath::Min(-FMath::Max(N, -MAX_int32), WWStacks::Count(From, Item)), Goes = FMath::Min(Want, RoomFor(Item));
		if (Goes > 0)
		{
			WWStacks::Add(From, Item, -Goes); C->Inventory->Add(Item, Goes);
			if (bDone) Self(*(TEXT("make.") + Item.ToString()));
		}
		if (bTell && Goes < Want) Fits(1, Item);
		else if (bTell && bDone && Goes > 0) KilnLater(Item);
		return FMath::Max(0, Goes);
	}
	const int32 Role = KilnRole(Item);
	if (Role < 0)
	{
		if (bTell) Feedback(KilnRefuses(Item));
		return 0;
	}
	if (const FName Lies = KilnLies(U, Role); !Lies.IsNone() && Lies != Item)
	{
		if (bTell) Feedback(GX("Əvvəlcə sobadan çıxar: ", "Take this out of the kiln first: ", "Önce ocaktan çıkar: ") + Name(Lies));
		return 0;
	}
	if (const FName Ore = KilnLies(U, 0); Role == 1 && !KilnUses(U, Item))
	{
		if (bTell) if (const auto* Makes1 = KilnMakes(Ore)) Feedback(Name(Ore) + GX(" üçün yanacaq: ", " needs this fuel: ", " için yakıt: ") + Name(Makes1->Cost[1].Item));
		return 0;
	}
	const auto* Out = Role == 0 ? KilnMakes(Item) : nullptr;
	const int32 Want = FMath::Min(N, C->Inventory->CountOf(Item));
	const int32 Goes = FMath::Min(Want, UGenesisSave::SmeltMost * (Out ? Out->Cost[0].Count : 1) - WWStacks::Count(U.Input, Item));
	if (Goes > 0) { C->Inventory->Add(Item, -Goes); WWStacks::Add(U.Input, Item, Goes); }
	if (bTell && Goes < Want) Feedback(GX("Yer qalmayıb", "There is no room left in it", "Yer kalmadı"));
	return FMath::Max(0, Goes);
}
void UGenesisSession::KilnLoad()
{
	auto* U = ChestHere();
	if (!U || !C->HasAuthority()) return;
	const FName Ore = KilnLies(*U, 0), Burns = KilnLies(*U, 1);
	const FGenesisDef* Best = nullptr;
	int32 Most = 0;
	TArray<FWWStack> Bill; // of the best, with the fuel it would burn
	auto Sets = [&](const TArray<FWWStack>& Of) // how many pieces it could hold then
	{
		int32 Out = UGenesisSave::SmeltMost;
		for (const auto& T : Of) Out = FMath::Min(Out, (WWStacks::Count(U->Input, T.Item) + Has(T.Item)) / FMath::Max(1, T.Count));
		return Out;
	};
	const auto* Goal = NextGoal();
	const FGenesisDef* Few = nullptr; // an ore that is there, but not enough of it for one piece
	bool bOre = false;
	for (const auto& D : S->Catalog->Entries)
	{
		if (D.Cost.Num() != 2 || KilnMakes(D.Cost[0].Item) != &D || (!Ore.IsNone() && D.Cost[0].Item != Ore)) continue;
		const int32 Ores = WWStacks::Count(U->Input, D.Cost[0].Item) + Has(D.Cost[0].Item);
		if (Ores >= D.Cost[0].Count) bOre = true; else if (Ores > 0) Few = &D;
		const bool bGoal = Goal && Goal->Item == D.Item;
		const FGenesisDef* Was = Best;
		int32 Its = 0;
		for (const FName Fuel : { D.Cost[1].Item, FName("Coal") })
		{
			if (!UGenesisSave::Fires(D, Fuel) || (!Burns.IsNone() && Fuel != Burns)) continue;
			auto Of = D.Cost; Of[1].Item = Fuel;
			if (const int32 Would = Sets(Of); Would > Its && (Would > Most || bGoal)) { Its = Most = Would; Best = &D; Bill = MoveTemp(Of); }
		}
		if (bGoal && Best != Was) break;
	}
	TArray<FWWStack> Short;
	if (Best) for (const auto& T : Bill) if (const int32 Lack = Most * T.Count - WWStacks::Count(U->Input, T.Item); Lack > 0) Short.Add({ T.Item, Lack });
	if (Short.IsEmpty())
	{
		const auto* Out = Ore.IsNone() ? nullptr : KilnMakes(Ore);
		if (Best && Most >= UGenesisSave::SmeltMost) Feedback(GX("Soba doludur", "The kiln is full", "Ocak dolu"));
		else if (Out && !Burns.IsNone() && !UGenesisSave::Fires(*Out, Burns)) Feedback(GX("Əvvəlcə sobadan çıxar: ", "Take this out of the kiln first: ", "Önce ocaktan çıkar: ") + Name(Burns));
		else if (!bOre && Few) Feedback(Name(Few->Cost[0].Item) + FString::Printf(TEXT("   %d / %d   "), WWStacks::Count(U->Input, Few->Cost[0].Item) + Has(Few->Cost[0].Item), Few->Cost[0].Count) + GX("bir külçəyə çatmır", "not enough for one ingot", "bir külçeye yetmiyor"));
		else if (!bOre) Feedback(GX("Filiz yoxdur. Mis və ya dəmir filizini külünglə qaz", "There is no ore. Dig copper or iron ore with the pickaxe", "Cevher yok. Kazmayla bakır ya da demir cevheri kaz"));
		else if (Best) Feedback(GX("Filiz və ya yanacaq çatmır", "There is not enough ore or fuel", "Cevher ya da yakıt yetmiyor")); // what lies in it is all there is
		else Feedback(GX("Yanacaq çatmır: ", "It needs fuel: ", "Yakıt eksik: ") + (Out ? Name(Out->Cost[1].Item) : GX("odun və ya kömür", "wood or coal", "odun ya da kömür")));
		C->Sound(C->UiBack, .5f);
		return;
	}
	Pay(Short);
	for (const auto& T : Short) WWStacks::Add(U->Input, T.Item, T.Count);
	C->Sound(C->PickSounds, .7f);
}
void UGenesisSession::KilnTake()
{
	auto* U = ChestHere();
	if (!U || U->Output.IsEmpty()) { C->Sound(C->UiBack, .5f); return; }
	const FName Done = U->Output[0].Item;
	const int32 Had = C->Inventory->CountOf(Done);
	Unload(U->Output); // what does not fit stays in it, and it says so
	if (C->Inventory->CountOf(Done) == Had) { C->Sound(C->UiBack, .5f); return; }
	Self(*(TEXT("make.") + Done.ToString()));
	C->Sound(C->ForgeSounds, .8f);
	const auto* Left = ChestHere();
	if (Left && Left->Output.IsEmpty()) KilnLater(Done); // else it has just said that the pack is full
}
void UGenesisSession::DrawKiln(FGXWare& Ware, const FChestLay& P, const FGXUnit& U, int32 Hover, bool bOver)
{
	using namespace GXC;
	auto& Brush = Ware.P;
	const float X0 = P.Left(false), Clock = C->GetWorld()->GetRealTimeSeconds();
	const FName Ore = KilnLies(U, 0), Burns = KilnLies(U, 1), Done = KilnLies(U, 2);
	const auto* Makes1 = Ore.IsNone() ? nullptr : KilnMakes(Ore);
	const int32 Pieces = S->InKiln(U), Each = Makes1 ? Makes1->Cost[0].Count : 1;
	const FName Needs = Makes1 ? Makes1->Cost[1].Item : FName();
	// In words: what it does now, or what it waits for.
	const bool bNoOre = Ore.IsNone() || WWStacks::Count(U.Input, Ore) < Each;
	const FString Says = U.Live && Makes1 ? GX("Yanır, əridir: ", "Burning, smelting: ", "Yanıyor, eritiyor: ") + Name(Makes1->Item)
		: bNoOre ? GX("Sönüb. Filiz qoy: 2 filiz və 1 odun 1 külçə verir", "Out. Put ore in: 2 ore and 1 wood give 1 ingot", "Sönük. Cevher koy: 2 cevher ve 1 odun 1 külçe verir") : GX("Sönüb. Yanacaq qoy: ", "Out. Put fuel in: ", "Sönük. Yakıt koy: ") + Name(Needs);
	Brush.Squeeze(Says, X0, P.T + 112, 20, P.Half - 20, U.Live ? Copper : Muted);
	// The three places.
	const FString Heads[] = { GX("Əridiləcək", "To smelt", "Eritilecek"), GX("Yanacaq", "Fuel", "Yakıt"), GX("Hazırdır", "Done", "Hazır") };
	const FName Lies1[] = { Ore, Burns, Done };
	for (int32 I = 0; I < 3; I++)
	{
		const FBox2D B = P.Place(I);
		const float Size = B.GetSize().X;
		const int32 Much = Lies1[I].IsNone() ? 0 : WWStacks::Count(I == 2 ? U.Output : U.Input, Lies1[I]);
		const bool bTakes = bOver && I < 2 && KilnRole(PackDrag) == I && KilnUses(U, PackDrag);
		Brush.Write(Heads[I], B.Min.X, B.Min.Y - 18, 18, Muted);
		Ware.Cell(B.Min.X, B.Min.Y, Size, Size, Hover == I && Much > 0, bTakes || (I == 2 && Much > 0));
		const FName Shown = Much > 0 ? Lies1[I] : I == 1 ? Needs : I == 2 && Makes1 ? Makes1->Item : FName();
		if (!Shown.IsNone())
		{
			Icon(Brush.H, Shown, B.Min.X + Size / 2, B.Min.Y + Size / 2 + 8, Size - 46, Brush.K);
			if (Much <= 0) Brush.Box(B.Min.X + 6, B.Min.Y + 6, Size - 12, Size - 12, Hex(0x0B1114, .74f)); // only what will come here
		}
		if (Much > 0) Ware.Count(Much, B.Max.X, B.Min.Y);
		const FString Under = Much > 0 ? Name(Lies1[I]) : FString();
		Brush.Squeeze(Under, B.Min.X, B.Max.Y + 18, 18, Size + 10, Text);
	}
	// How far it is filled, and how long that burns.
	const int32 Logs = Burns.IsNone() ? 0 : WWStacks::Count(U.Input, Burns);
	const FBox2D Fire = P.Place(1);
	Ware.Bar(Fire.Min.X, Fire.Max.Y + 36, 170, 6, float(Logs) / UGenesisSave::SmeltMost);
	// The kiln itself between them, with its fire.
	const float Left1 = P.Place(0).Max.X, Mid = (Left1 + P.Place(2).Min.X) / 2, Wide = FMath::Min(380.f, float(P.Place(2).Min.X - Left1) - 40), Foot = P.T + 390 + Wide * .42f;
	// Two pictures of the same view (Art/blender/kiln_icons.py): the mouth dark, and over it the mouth aglow, as strong as the fire is just now.
	auto* Out1 = Pictured("KilnCold"); auto* Lit1 = Pictured("KilnLit");
	const float PicX = (Mid - Wide / 2) * Brush.K, PicY = (P.T + 390 - Wide / 2) * Brush.K, PicW = Wide * Brush.K;
	if (Out1 && Lit1)
	{
		Brush.H.DrawTexture(Out1, PicX, PicY, PicW, PicW, 0, 0, 1, 1);
		const float Glow1 = .84f + .09f * FMath::Sin(Clock * 7.3f) + .07f * FMath::Sin(Clock * 12.1f + 1);
		if (U.Live) Brush.H.DrawTexture(Lit1, PicX, PicY, PicW, PicW, 0, 0, 1, 1, FLinearColor(1, 1, 1, Glow1));
	}
	else Icon(Brush.H, "Kiln", Mid, P.T + 390, Wide, Brush.K); // they have not been brought in yet
	// The piece that melts now, and when the last one is done.
	const float BarY = Foot + 34, BarX = Mid - Wide * .4f, BarW = Wide * .8f, Part = FMath::Min(1.f, U.Progress / UGenesisSave::SmeltSeconds);
	if (!Ware.Nine("PackGroove", BarX, BarY - 9, BarW, 24, .108f, .5f, 12)) Ware.Bar(BarX, BarY, BarW, 6, 0);
	if (const float Done1 = (BarW - 12) * Part; Done1 > 13 && Ware.Art("PackFill")) Ware.Nine("PackFill", BarX + 6, BarY - 3.5f, Done1, 13, .1f, .5f, 6.5f);
	else if (Done1 > 0) Brush.Box(BarX + 6, BarY, Done1, 6, Copper);
	if (Pieces > 0)
	{
		const int32 Secs = FMath::CeilToInt32(Pieces * UGenesisSave::SmeltSeconds - U.Progress);
		Brush.Squeeze(FString::Printf(TEXT("%d"), Pieces) + GX(" ədəd qalıb,   ", " to go,   ", " adet kaldı,   ") + FString::Printf(TEXT("%d:%02d"), Secs / 60, Secs % 60), Mid, BarY + 34, 20, Wide, Text, nullptr, 1);
	}
	const float Way = P.Place(2).Min.X - 26, WayY = P.T + 390;
	Ware.Sign("PackSignOn", Way, WayY, 34, U.Live ? 1 : .4f);
}
// ---- dev: part of ChestTest
int32 UGenesisSession::KilnTest()
{
	int32 Fail = 0;
#if !UE_BUILD_SHIPPING
	auto Expect = [&](bool bGood, const TCHAR* What) { Fail += !bGood; UE_LOG(LogTemp, Display, TEXT("GENESIS KILN %s: %s"), bGood ? TEXT("ok") : TEXT("FAIL"), What); };
	const int32 EraWas = S->Era;
	S->Era = FMath::Max(S->Era, 3);
	AddUnit("Kiln", C->GetActorLocation() + FVector(0, 300, 0), 0); S->Connect();
	const int32 Id = S->Units.Last().Id;
	ChestOpen = Id;
	auto In = [&](FName K) { const auto* U = ChestHere(); return U ? WWStacks::Count(U->Input, K) : -1; };
	auto Out = [&](FName K) { const auto* U = ChestHere(); return U ? WWStacks::Count(U->Output, K) : -1; };
	C->Inventory->SetStacks({ { "IronOre", 60 }, { "CopperOre", 10 }, { "Wood", 30 }, { "Rope", 2 } });
	Expect(KilnRole("IronOre") == 0 && KilnRole("Wood") == 1 && KilnRole("Rope") == -1, TEXT("it knows ore, fuel and neither"));
	Expect(ChestMove("Rope", 1) == 0 && ChestMove("IronOre", 4) == 4 && ChestMove("CopperOre", 2) == 0, TEXT("one ore at a time, and no rope"));
	S->Simulate(.1f);
	Expect(ChestHere() && !ChestHere()->Live, TEXT("without wood it stays out"));
	C->Inventory->Add("Coal", 5);
	Expect(KilnUses(*ChestHere(), "Coal") && ChestMove("Coal", 1) == 1 && ChestMove("Wood", 1) == 0, TEXT("coal burns under iron too, one fuel at a time"));
	Expect(ChestMove("Coal", -1) == 1 && In("Coal") == 0, TEXT("fuel can be taken back"));
	Expect(ChestMove("Wood", 1) == 1, TEXT("wood goes to the fuel"));
	for (int32 I = 0; I < int32(UGenesisSave::SmeltSeconds * 10) + 2; I++) S->Simulate(.1f);
	Expect(Out("Ingot") == 1 && In("IronOre") == 2 && In("Wood") == 0 && ChestHere() && !ChestHere()->Live, TEXT("one ingot of two ores and one wood, then it is out"));
	Expect(ChestMove("Ingot", -1) == 1 && C->Inventory->CountOf("Ingot") == 1 && Out("Ingot") == 0, TEXT("the ingot is taken out"));
	Expect(ChestMove("IronOre", -2) == 2 && In("IronOre") == 0, TEXT("ore can be taken back"));
	const int32 Ores = Has("IronOre"), Woods1 = Has("Wood");
	ChestAll(true);
	Expect(In("IronOre") + In("CopperOre") > 0 && In("Wood") > 0 && In("IronOre") + Has("IronOre") == Ores && In("Wood") + Has("Wood") == Woods1, TEXT("ore and fuel are laid in together, nothing is lost"));
	{
		// Bug 225, as Ali met it in 0.9.3 build 3: the Copper Age, ten logs in the kiln, six pieces of iron ore and three of coal in the pack.
		// And the same in the age before, for the kiln can be built there.
		for (int32 E : { 1, 2 })
		{
			S->Era = E;
			if (auto* U = ChestHere()) { U->Input = { { "Wood", 10 } }; U->Output.Reset(); U->Recipe = NAME_None; U->Progress = 0; }
			C->Inventory->SetStacks({ { "IronOre", 6 }, { "Coal", 3 } });
			const bool bIn = ChestMove("IronOre", 6) == 6;
			S->Simulate(.1f);
			const bool bBurns = ChestHere() && ChestHere()->Live;
			for (int32 I = 0; I < int32(UGenesisSave::SmeltSeconds * 30) + 6; I++) S->Simulate(.1f);
			Expect(bIn && bBurns && Out("Ingot") == 3 && In("IronOre") == 0 && In("Wood") == 7, *FString::Printf(TEXT("era %d: iron ore and wood in, it burns, three ingots"), E));
			if (auto* U = ChestHere()) { U->Input.Reset(); U->Output.Reset(); }
			C->Inventory->SetStacks({ { "CopperOre", 6 }, { "Coal", 3 } });
			ChestMove("CopperOre", 6); ChestMove("Coal", 3);
			for (int32 I = 0; I < int32(UGenesisSave::SmeltSeconds * 30) + 6; I++) S->Simulate(.1f);
			Expect(Out("Copper") == 3 && In("Coal") == 0 && In("CopperOre") == 0, *FString::Printf(TEXT("era %d: copper on coal alone"), E));
			if (auto* U = ChestHere()) { U->Input.Reset(); U->Output.Reset(); }
			C->Inventory->SetStacks({ { "Sand", 4 } });
			Expect(ChestMove("Sand", 4) == 0 && !KilnRefuses("Sand").IsEmpty() && KilnRefuses("Sand") != KilnRefuses("Rope"), *FString::Printf(TEXT("era %d: sand waits for its age, and it says so"), E));
		}
		S->Era = FMath::Max(EraWas, 3);
	}
	if (auto* U = ChestHere()) { U->Input.Reset(); U->Output.Reset(); }
	ChestOpen = 0; C->Inventory->SetStacks({});
	Unit = S->Units.IndexOfByPredicate([&](const FGXUnit& U) { return U.Id == Id; });
	if (Unit >= 0) { S->Did("Kiln"); Remove(); }
	C->Inventory->SetStacks({});
	S->Era = EraWas;
#endif
	return Fail;
}
#undef GX
