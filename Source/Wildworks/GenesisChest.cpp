// The window of a chest: what lies in it on the left, the pack on the right. A click or a drag sends all of it over; for fewer
// the right button opens a menu with a bar (GenesisPackMenu.cpp). Every change goes through ChestMove, so that one day a host can be asked instead.
#include "GenesisSession.h"
#include "GenesisStove.h"
#include "GenesisWare.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
namespace
{
	bool ChestKeeps(FName K) { return K != "Axe" && K != "Pick" && K != "Lantern"; } // tools go over only when they are meant
	int32 ChestSum(const TArray<FWWStack>& In) { int32 N = 0; for (const auto& T : In) N += T.Count; return N; }
}
FGXUnit* UGenesisSession::ChestHere() const
{
	const int32* At = ChestOpen ? S->Index.Find(ChestOpen) : nullptr;
	if (!At || !S->Units.IsValidIndex(*At)) return nullptr;
	auto& U = S->Units[*At];
	return U.Id == ChestOpen && (UGenesisSave::Crate(U.Kind) || Melting(U.Kind)) && FVector::Dist(U.Pos, C->GetActorLocation()) < 700 ? &U : nullptr;
}
// N of it into the open chest, or out of it when N is negative; how many went. What does not fit stays where it is.
int32 UGenesisSession::ChestMove(FName Item, int32 N, bool bTell)
{
	auto* U = ChestHere();
	if (!U || !N || Item.IsNone() || !C->HasAuthority()) return 0;
	if (Melting(U->Kind)) return KilnMove(*U, Item, N, bTell);
	if (N < 0)
	{
		const int32 Want = FMath::Min(-FMath::Max(N, -MAX_int32), WWStacks::Count(U->Input, Item)), Goes = FMath::Min(Want, RoomFor(Item));
		if (Goes > 0) { WWStacks::Add(U->Input, Item, -Goes); C->Inventory->Add(Item, Goes); }
		if (bTell && Goes < Want) Fits(1, Item);
		return FMath::Max(0, Goes);
	}
	const int32 Want = FMath::Min(N, C->Inventory->CountOf(Item)), Goes = FMath::Min(Want, UGenesisSave::Capacity(U->Kind) - ChestSum(U->Input));
	if (Goes > 0)
	{
		C->Inventory->Add(Item, -Goes); WWStacks::Add(U->Input, Item, Goes);
		if (S->Held == Item && C->Inventory->CountOf(Item) <= 0) S->Held = NAME_None;
	}
	if (bTell && Goes < Want) Feedback(GX("Yer qalmayıb", "There is no room left in it", "Yer kalmadı"));
	return FMath::Max(0, Goes);
}
void UGenesisSession::ChestAll(bool bIn)
{
	auto* U = ChestHere();
	if (!U) return;
	if (Melting(U->Kind)) { if (bIn) KilnLoad(); else KilnTake(); return; }
	const auto Lies = U->Input; // it changes on the way
	int32 Gone = 0; FName Stuck;
	for (const auto& T : Lies)
	{
		if (bIn && !ChestKeeps(T.Item)) continue;
		const int32 Want = bIn ? C->Inventory->CountOf(T.Item) : T.Count;
		const int32 Went = ChestMove(T.Item, bIn ? Want : -Want, false);
		Gone += Went;
		if (Went < Want) Stuck = T.Item;
	}
	C->Sound(Gone ? C->PickSounds : C->UiBack, .6f);
	if (Stuck.IsNone()) return;
	if (bIn) Feedback(GX("Yer qalmayıb", "There is no room left in it", "Yer kalmadı"));
	else Fits(1, Stuck);
}
void UGenesisSession::OpenChest(int32 Id)
{
	Command(16);
	if (!C->bPack) return;
	ChestOpen = Id; ChestPage = 0; PackDrag = NAME_None; bPackDrag = false;
}
void UGenesisSession::ChestKey(int32 Key)
{
	if (Key == 1) Command(16); // the key that opened it closes it
	else if (PackMenu.IsNone() && (Key == 11 || Key == 12)) Stove->Wheel(HoverCell - FGXStove::First, Key == 11); // over a fuel of the kiln: one in, one out
	else if (!PackMenu.IsNone() && (Key == 11 || Key == 12)) PackMenuN = FMath::Clamp(PackMenuN + (Key == 11 ? 1 : -1), 1, FMath::Max(1, PackMenuHas())); // the wheel moves the bar
}
void UGenesisSession::ChestClick(float X, float Y, float W)
{
	auto* U = ChestHere();
	if (!U) return;
	if (!PackMenu.IsNone()) { PackMenuClick(X, Y); return; }
	const FChestLay P(W, Stove->Count(*U));
	const bool bKiln = Melting(U->Kind);
	const TArray<int32> Choices = bKiln ? KilnChoices(*U) : TArray<int32>();
	const int32 Hit = P.Hit(X, Y, bKiln, Choices.Num());
	const auto& Bag = C->Inventory->GetStacks();
	if (bKiln && Hit >= 30 && Choices.IsValidIndex(Hit - 30)) { KilnPick(Choices[Hit - 30]); return; }
	if (P.Fuels && Hit == 1) { Stove->TakeBack(); return; } // the fire itself: what has not burnt yet comes back
	if (P.Fuels && Hit >= FGXStove::First && Hit < 30) { Stove->Click(Hit - FGXStove::First, false); return; }
	if (Hit >= 400) { Command(16); return; }
	if (Hit == 310 || Hit == 311) { ChestAll(Hit == 311); return; }
	if (Hit == 312 || Hit == 313)
	{
		if (!C->HasAuthority()) return;
		auto Most1 = [](const FWWStack& A, const FWWStack& B) { return A.Count > B.Count; };
		if (Hit == 312) { U->Input.StableSort(Most1); ChestPage = 0; }
		else { auto Sorted = Bag; Sorted.StableSort(Most1); C->Inventory->SetStacks(Sorted); BagPage = 0; }
		C->Sound(C->UiMove, .4f);
		return;
	}
	if (Hit == 320) { Feedback(GX("Atmaq istədiyin əşyanı tutub zibil qabına burax", "Drag a thing here to throw it away", "Atmak istediğini tutup çöpe bırak")); return; }
	if (Hit == 200) { ChestPage = FGXWare::Turned(ChestPage, (U->Input.Num() + 19) / 20, X, P.Page(false), 150); C->Sound(C->UiMove, .35f); return; }
	if (Hit == 201) { BagPage = FGXWare::Turned(BagPage, PackPages(20), X, P.Page(true), 150); C->Sound(C->UiMove, .35f); return; }
	if (Hit < 0) return;
	const FName Item = ChestLies(Hit);
	if (Item.IsNone()) return;
	bChestSide = Hit < 100;
	PackDrag = Item; PackFrom = FVector2D(X, Y); bPackDrag = false; // what comes of it is seen when the button is up: ChestTick
	const auto Slots = PackSlots(); // of the pack it takes what lies in that slot, of a chest all there is
	PackLot = !bChestSide && Slots.IsValidIndex(BagPage * 20 + Hit - 100) ? Slots[BagPage * 20 + Hit - 100].Count : MAX_int32;
}
// What lies in that cell of the window (FChestLay::Hit), if anything.
FName UGenesisSession::ChestLies(int32 Hit) const
{
	const auto* U = ChestHere();
	if (!U || Hit < 0 || Hit >= 120) return NAME_None;
	if (Melting(U->Kind) && Hit < 100)
	{
		if (Hit > 2 || (Hit == 1 && U->Kind == "Kiln")) return NAME_None; // many fuels may lie in its fire: FGXStove has them
		const FName Item = KilnLies(*U, Hit);
		return !Item.IsNone() && WWStacks::Count(Hit == 2 ? U->Output : U->Input, Item) > 0 ? Item : FName();
	}
	const int32 N = (Hit < 100 ? ChestPage : BagPage) * 20 + Hit % 100;
	if (Hit < 100) return U->Input.IsValidIndex(N) ? U->Input[N].Item : FName();
	const auto Slots = PackSlots();
	return Slots.IsValidIndex(N) ? C->Inventory->GetStacks()[Slots[N].Stack].Item : FName();
}
void UGenesisSession::ChestTick(APlayerController* PC)
{
	if (!C->bPack) { ChestOpen = 0; PackDrag = NAME_None; bPackDrag = false; return; }
	const auto* U = ChestHere();
	if (!U) { Command(16); return; } // it is gone
	const bool bKiln = Melting(U->Kind), bRight = PC->WasInputKeyJustPressed(EKeys::RightMouseButton);
	if (!bRight && (PackMenuTick(PC) || PackDrag.IsNone())) return;
	float X = 0, Y = 0; int32 VW = 0, VH = 0; PC->GetViewportSize(VW, VH);
	if (!VH || !WWMouse(PC, X, Y)) { PackDrag = NAME_None; bPackDrag = false; return; }
	X *= 1080.f / VH; Y *= 1080.f / VH;
	const FChestLay P(VW * 1080.f / VH, Stove->Count(*U));
	const int32 Hit = P.Hit(X, Y, bKiln);
	if (bRight) // the menu of what it is pressed on; beside, it only closes
	{
		ClosePackMenu();
		if (P.Fuels && Hit >= FGXStove::First && Hit < 30) Stove->Click(Hit - FGXStove::First, true); // as many as fit
		else if (const FName Item = ChestLies(Hit); !Item.IsNone())
		{
			const auto Slots = PackSlots();
			OpenPackMenu(Item, Hit < 100, bKiln && Hit < 3 ? P.Place(Hit).Min : P.Cell(Hit % 100, Hit >= 100), Hit < 100 ? MAX_int32 : Slots[BagPage * 20 + Hit - 100].Count);
		}
		return;
	}
	const int32 Have = bChestSide ? WWStacks::Count(U->Input, PackDrag) + WWStacks::Count(U->Output, PackDrag) : FMath::Min(PackLot, C->Inventory->CountOf(PackDrag));
	if (Have <= 0) { PackDrag = NAME_None; bPackDrag = false; return; }
	if (PC->IsInputKeyDown(EKeys::LeftMouseButton))
	{
		if (FVector2D::DistSquared(FVector2D(X, Y), PackFrom) > 14 * 14) bPackDrag = true;
		return;
	}
	const FName Item = PackDrag; const bool bMoved = bPackDrag;
	PackDrag = NAME_None; bPackDrag = false;
	if (bMoved)
	{
		const int32 Own = C->Inventory->GetStacks().IndexOfByPredicate([&](const FWWStack& T) { return T.Item == Item; });
		if (Hit == 500) // out of the window: from the pack it falls to the ground
		{
			if (!bChestSide) { Selected = Own; DropItem(Have); Selected = -1; }
			return;
		}
		if (Hit == 320) { OpenPackMenu(Item, bChestSide, FVector2D(P.Bin().Max.X - 20, P.Bin().Min.Y - 380), Have, true); return; } // the bin asks first
		if ((X < P.L + P.Wd / 2) == bChestSide) // let go on its own side
		{
			if (!bChestSide && Hit >= 100 && Hit < 120) { MovePack(Own, PackSlotRow(BagPage * 20 + Hit - 100)); Selected = -1; }
			return;
		}
	}
	C->Sound(ChestMove(Item, bChestSide ? -Have : Have) ? C->PickSounds : C->UiBack, .6f);
}
void UGenesisSession::DrawChest(AWWHUD& H, float W, float K)
{
	using namespace GXC;
	using ELook = FGXWare::ELook;
	ViewW = W;
	const auto* U = ChestHere();
	if (!U) return;
	const FChestLay P(W, Stove->Count(*U));
	FGXWare Ware(H, W, K, [this](FName Of) { return Pictured(Of); });
	auto& Brush = Ware.P;
	const auto& Bag = C->Inventory->GetStacks();
	float MouseX = -1, MouseY = -1;
	if (auto* PC = Cast<APlayerController>(C->GetController()); PC && WWMouse(PC, MouseX, MouseY)) { MouseX /= K; MouseY /= K; }
	const bool bKiln = Melting(U->Kind);
	const TArray<int32> Choices = bKiln ? KilnChoices(*U) : TArray<int32>();
	const int32 Hover = PackMenu.IsNone() ? P.Hit(MouseX, MouseY, bKiln, Choices.Num()) : -1; // the menu lies over the rest
	Ware.Window(P.L, P.T, P.Wd, P.H, true);
	Icon(H, U->Kind == "Kiln" ? FName("KilnCold") : U->Kind, P.L + 42, P.T + 37, 52, K);
	Ware.Heading(Name(U->Kind), P.L + 80, P.T + 38, P.Half - 80);
	Ware.Sign("PackSignPack", P.Left(true) + 22, P.T + 38, 47);
	Ware.Heading(GX("Çanta", "Pack", "Çanta"), P.Left(true) + 58, P.T + 38, P.Half - 140);
	Ware.Sign("PackSignCross", P.L + P.Wd - 38, P.T + 38, Hover == 400 ? 46 : 38);
	const bool bBin = bPackDrag && Hover == 320;
	const bool bOver = bPackDrag && !bBin && Hover != 500 && (MouseX < P.L + P.Wd / 2) != bChestSide; // let go here, it goes over
	for (int32 Side = 0; Side < 2; Side++)
	{
		const bool bOwn = Side == 1;
		const auto& All = bOwn ? Bag : U->Input;
		const float X0 = P.Left(bOwn), CW = P.Pitch - 8 * P.S;
		if (bKiln && !bOwn) { DrawKiln(Ware, P, *U, bPackDrag ? -1 : Hover, bOver); continue; }
		const auto Slots = bOwn ? PackSlots() : TArray<FPackSlot>();
		const int32 Laid = bOwn ? Slots.Num() : All.Num(), Pages = bOwn ? PackPages(20) : FMath::Max(1, (All.Num() + 19) / 20);
		int32& Leaf1 = bOwn ? BagPage : ChestPage;
		Leaf1 = FMath::Clamp(Leaf1, 0, Pages - 1);
		Ware.Room(GX("Yer", "Room", "Yer"), bOwn ? PackUsed() : ChestSum(All), bOwn ? PackRoom() : UGenesisSave::Capacity(U->Kind), bOwn && bEndless ? GX("limitsiz", "no limit", "sınırsız") : FString(), X0 + 4, P.T + 112, P.Half - 8 - (Pages > 1 ? 164 : 0));
		if (Pages > 1) Ware.Leaf(Leaf1 + 1, Pages, P.Page(bOwn), P.T + 94, 150, 36, Hover == 200 + Side);
		for (int32 I = 0; I < 20; I++)
		{
			const FVector2D At = P.Cell(I, bOwn);
			const int32 N = Leaf1 * 20 + I;
			const bool bHeld = N < Laid;
			if (bOwn && !bHeld && !bEndless && N >= PackRoom()) break; // there are no more slots than that
			const FWWStack Its = !bHeld ? FWWStack() : bOwn ? FWWStack{ All[Slots[N].Stack].Item, Slots[N].Count } : All[N];
			Ware.Cell(At.X, At.Y, CW, P.CellHigh, bHeld && Hover == Side * 100 + I && !bPackDrag, bHeld && bPackDrag && bOwn != bChestSide && Its.Item == PackDrag);
			if (!bHeld) continue;
			Icon(H, Its.Item, At.X + CW / 2, At.Y + P.CellHigh / 2 + 5, FMath::Min(CW - 14, 108.f), K);
			if (bKiln && !KilnUses(*U, Its.Item)) Brush.Box(At.X + 6, At.Y + 6, CW - 12, P.CellHigh - 12, Hex(0x0B1114, .6f)); // the kiln has no use for it
			Ware.Count(Its.Count, At.X + CW, At.Y);
		}
		if (All.IsEmpty()) Brush.Write(GX("Boşdur", "Empty", "Boş"), X0 + CW / 2, P.T + 140 + P.CellHigh / 2, 18, Muted, nullptr, 1);
	}
	// The buttons below, and the bin.
	const int32 Ids[] = { 310, 312, 311, 313 };
	const FName Signs[] = { "PackSignPack", "PackSignSort", "PackSignDown", "PackSignSort" };
	const FString Sort1 = GX("Sırala", "Sort", "Sırala"), Says[] = { bKiln ? GX("Hazır olanı götür", "Take what is done", "Hazır olanı al") : GX("Hamısını götür", "Take everything", "Hepsini al"), Sort1,
		U->Kind == "Smelter" ? GX("Filizi qoy", "Put in the ore", "Cevheri koy") : bKiln ? GX("Filiz və yanacaq qoy", "Put in ore and fuel", "Cevher ve yakıt koy") : GX("Oxşarları yığ", "Lay in the same kinds", "Aynılarını koy"), Sort1 };
	for (int32 I = 0; I < 4; I++)
	{
		if (bKiln && I == 1) continue;
		const FBox2D B = P.Foot(I, bKiln);
		const bool bMain = bKiln && I == (U->Output.IsEmpty() ? 2 : 0);
		Ware.Button(Signs[I], Says[I], B.Min.X, B.Min.Y, B.GetSize().X, B.GetSize().Y, Hover == Ids[I], bMain ? ELook::Main : ELook::Plain, bMain && I == 0 ? 24 : 19, 66);
	}
	const FBox2D Bin = P.Bin();
	Ware.Face(Bin.Min.X, Bin.Min.Y, Bin.GetSize().X, Bin.GetSize().Y, Hover == 320, bBin ? ELook::Red : ELook::Plain);
	Ware.Sign(bBin || (!PackMenu.IsNone() && PackTrash == PackMenu) ? "PackSignBinOpen" : "PackSignBin", (Bin.Min.X + Bin.Max.X) / 2, (Bin.Min.Y + Bin.Max.Y) / 2, 94);
	if (bPackDrag)
	{
		if (bOver) Ware.Frame(P.Left(bChestSide) - 7, P.T + 133, P.Half + 14, 574, Green);
		Icon(H, PackDrag, MouseX, MouseY, 96, K);
		if (bBin) Ware.Tip(GX("Zibil qabına", "To the bin", "Çöpe"), MouseX - 60, MouseY - 110);
		else if (Hover == 500 && !bChestSide) Ware.Tip(GX("Yerə at", "Drop", "Yere bırak") + FString::Printf(TEXT(": %d"), FMath::Min(PackLot, C->Inventory->CountOf(PackDrag))), MouseX, MouseY + 20);
	}
	else if (Choices.IsValidIndex(Hover - 30)) // what goes into it, for one
	{
		const auto& D = S->Catalog->Entries[Choices[Hover - 30]];
		FString Says1 = U->Kind == "Kiln" ? Stove->Bill(D) : FString();
		if (Says1.IsEmpty()) for (const auto& One : D.Feed) Says1 += (Says1.IsEmpty() ? TEXT("") : TEXT(" + ")) + FString::Printf(TEXT("%d "), One.Count) + Name(One.Item);
		Ware.Tip(Name(D.Item) + TEXT(": ") + Says1, MouseX, MouseY);
	}
	else if (P.Fuels && Hover >= FGXStove::First && Hover < 30) Ware.Tip(Stove->Tip(*U, Hover - FGXStove::First), MouseX, MouseY);
	else if (P.Fuels && Hover == 1 && Stove->Usable(*U) > 0) Ware.Tip(GX("Yanmamış yanacağı geri götür", "Take back what has not burnt yet", "Yanmamış yakıtı geri al"), MouseX, MouseY);
	else if (const FName Lies = ChestLies(Hover); !Lies.IsNone() && !(bKiln && Hover < 3)) Ware.Tip(Name(Lies), MouseX, MouseY);
	else if (Hover == 320) Ware.Tip(GX("Zibil qabı", "Bin", "Çöp kutusu"), MouseX, MouseY - 70);
	DrawPackMenu(Ware);
	const int32 On = Hover >= 0 && Hover < 400 ? Hover : -1;
	if (On != HoverCell && On >= 0) C->Sound(C->UiMove, .2f);
	HoverCell = On;
	DrawToast(H, K);
}
// ---- dev: part of -gxeratest
void UGenesisSession::ChestTest()
{
#if !UE_BUILD_SHIPPING
	int32 Fail = 0;
	auto Expect = [&](bool bGood, const TCHAR* What) { Fail += !bGood; UE_LOG(LogTemp, Display, TEXT("GENESIS CHEST %s: %s"), bGood ? TEXT("ok") : TEXT("FAIL"), What); };
	const auto Bag = C->Inventory->GetStacks(); const bool bWas = bEndless; const int32 Aimed = Unit; const FName Hand = S->Held;
	AddUnit("Chest", C->GetActorLocation() + FVector(200, 0, 0), 0); S->Connect();
	const int32 Id = S->Units.Last().Id;
	bEndless = false; ChestOpen = Id;
	auto In = [&](FName K) { const auto* U = ChestHere(); return U ? WWStacks::Count(U->Input, K) : -1; };
	Expect(ChestHere() != nullptr, TEXT("it is open"));
	C->Inventory->SetStacks({ { "Stone", 90 }, { "Axe", 1 }, { "Clay", 30 } }); S->Held = "Axe";
	Expect(ChestMove("Stone", 40) == 40 && In("Stone") == 40 && C->Inventory->CountOf("Stone") == 50, TEXT("so many go in"));
	ChestAll(true); Expect(In("Stone") == 90 && In("Clay") == 0 && C->Inventory->CountOf("Axe") == 1, TEXT("only what is there already is laid in"));
	Expect(ChestMove("Axe", 1) == 1 && S->Held.IsNone(), TEXT("an axe laid in is no longer in the hand"));
	if (auto* U = ChestHere()) U->Input = { { "Stone", UGenesisSave::ChestRoom - 10 } };
	Expect(ChestMove("Clay", 30) == 10 && C->Inventory->CountOf("Clay") == 20, TEXT("a full chest takes no more, the rest stays"));
	C->Inventory->SetStacks({ { "Stone", SlotMost * PackRoom() - 5 } });
	const int32 Free = RoomFor("Stone");
	Expect(ChestMove("Stone", -100) == Free && In("Stone") == UGenesisSave::ChestRoom - 10 - Free, TEXT("no more comes out than the pack holds"));
	C->Inventory->SetStacks({}); ChestAll(false);
	Expect(C->Inventory->CountOf("Clay") == 10 && C->Inventory->CountOf("Stone") + In("Stone") == UGenesisSave::ChestRoom - 10 - Free, TEXT("everything is taken as far as it goes, nothing is lost"));
	if (auto* U = ChestHere()) U->Input.Reset();
	ChestOpen = 0; C->Inventory->SetStacks({});
	Unit = S->Units.IndexOfByPredicate([&](const FGXUnit& U) { return U.Id == Id; });
	if (Unit >= 0) { S->Did("Chest"); Remove(); }
	Fail += KilnTest();
	// The container: the eye meets it from every side, and what a belt brings while the window is open lies in it at once.
	AddUnit("Container", C->GetActorLocation() + FVector(300, 0, 0), 0);
	AddUnit("Chest", C->GetActorLocation() + FVector(-600, 0, 0), 0);
	{
		const int32 Big = S->Units.Num() - 2, Most1 = UGenesisSave::Capacity("Container");
		auto* Shell = Cast<AStaticMeshActor>(Bodies[Big].Body.Get());
		int32 Met = 0;
		if (Shell)
		{
			const FBox Hull = Shell->GetStaticMeshComponent()->Bounds.GetBox();
			const FVector Mid = Hull.GetCenter(), Ext = Hull.GetExtent();
			for (int32 A = 0; A < 360; A += 15)
			{
				const FVector Way = FRotator(0, A, 0).Vector();
				const double Brink = FMath::Min(Ext.X / FMath::Max(1e-3, FMath::Abs(Way.X)), Ext.Y / FMath::Max(1e-3, FMath::Abs(Way.Y)));
				const FVector Eye = FVector(Mid.X, Mid.Y, Hull.Min.Z + 160) + Way * (Brink + 280); // where the eyes of one who stands there are: at half its height he looks into the belt's mouth
				FHitResult Struck; FCollisionQueryParams Ask; Ask.bTraceComplex = true;
				Met += Shell->GetStaticMeshComponent()->LineTraceComponent(Struck, Eye, Eye - Way * 350, Ask) && FVector::Dist(Eye, S->Units[Big].Pos) < 700;
			}
		}
		Expect(Met == 24, TEXT("the container is met from every side, near enough to be opened"));
		FGXLink L; L.From = S->Units[Big + 1].Id; L.To = S->Units[Big].Id; L.Kind = "Belt"; L.Length = 100;
		S->Links.Add(L); S->Units[Big + 1].Input = { { "Stone", 40 } }; S->Units[Big].Input = { { "Clay", Most1 - 5 } }; S->Connect();
		ChestOpen = S->Units[Big].Id; C->Inventory->SetStacks({});
		for (int32 I = 0; I < 200; I++) S->Simulate(.1f);
		Expect(In("Stone") == 5, TEXT("a belt fills it to the last place while it is open"));
		Expect(ChestMove("Clay", -50) == 50 && C->Inventory->CountOf("Clay") == 50, TEXT("things come out of it"));
		for (int32 I = 0; I < 200; I++) S->Simulate(.1f);
		Expect(In("Stone") > 5 && In("Stone") + In("Clay") <= Most1, TEXT("and the belt goes on into the room they left"));
		ChestOpen = 0; S->Links.Pop();
		for (int32 I = Big + 1; I >= Big; I--) { S->Units[I].Input.Reset(); C->Inventory->SetStacks({}); S->Did(S->Units[I].Kind); Unit = I; Remove(); }
	}
	Unit = Aimed; bEndless = bWas; S->Held = Hand; C->Inventory->SetStacks(Bag); StoresAt = 0; ToastTime = 0;
	UE_LOG(LogTemp, Display, TEXT("GENESIS CHEST TEST %s"), Fail ? TEXT("FAIL") : TEXT("PASS"));
#endif
}
#undef GX
