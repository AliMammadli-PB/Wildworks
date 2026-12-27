// The small menu beside a thing in the pack, in a chest or in the kiln. The right button opens it: a bar for how many, and under it what
// can be done with so many. The bin asks through the same menu, because what is destroyed does not come back.
#include "GenesisSession.h"
#include "GenesisStove.h"
#include "GenesisWare.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
namespace
{
	enum EMenuRow : int32 { MenuHold, MenuEat, MenuRoast, MenuOver, MenuDrop, MenuBurn, MenuBin, MenuDestroy, MenuKeep };
}
/** What can be done with it, from the top down. */
TArray<int32> UGenesisSession::PackMenuRows() const
{
	if (PackTrash == PackMenu) return { MenuDestroy, MenuKeep };
	TArray<int32> Out;
	if (ChestOpen)
	{
		const auto* U = ChestHere();
		if (U && (bPackMenuChest || !Melting(U->Kind) || KilnUses(*U, PackMenu))) Out.Add(MenuOver);
	}
	else
	{
		if (PackMenu == "Axe" || PackMenu == "Pick") Out.Add(MenuHold);
		if (const auto* Dish1 = MealOf(PackMenu)) { Out.Add(MenuEat); if (Dish1->Health < 0) Out.Add(MenuRoast); }
	}
	if (!bPackMenuChest) Out.Add(MenuDrop);
	if (!ChestOpen && Stove->Near(PackMenu)) Out.Add(MenuBurn); // below the rest, so that nobody burns a thing by haste
	Out.Add(MenuBin);
	return Out;
}
int32 UGenesisSession::PackMenuHas() const
{
	if (PackMenu.IsNone()) return 0;
	if (!bPackMenuChest) return C->Inventory->CountOf(PackMenu);
	const auto* U = ChestHere();
	return !U ? 0 : WWStacks::Count(U->Output, PackMenu) > 0 ? WWStacks::Count(U->Output, PackMenu) : WWStacks::Count(U->Input, PackMenu);
}
void UGenesisSession::OpenPackMenu(FName Item, bool bChest, FVector2D At, int32 N, bool bAsks)
{
	PackMenu = Item; bPackMenuChest = bChest; PackMenuAt = At; bPackSlide = false;
	PackDrag = NAME_None; bPackDrag = false;
	PackTrash = bAsks ? Item : FName();
	const int32 Most = PackMenuHas();
	if (Most <= 0) { ClosePackMenu(); return; }
	PackMenuN = FMath::Clamp(N, 1, Most);
	C->Sound(C->UiMove, .5f);
}
void UGenesisSession::ClosePackMenu()
{
	PackMenu = NAME_None; PackTrash = NAME_None; bPackSlide = false; PackMenuN = 0;
	if (ChestOpen) Selected = -1; // there it only stood for the menu
}
void UGenesisSession::PackMenuDo(int32 Row1)
{
	const FName Item = PackMenu;
	const int32 N = FMath::Min(PackMenuN, PackMenuHas());
	if (Item.IsNone() || N <= 0) { ClosePackMenu(); return; }
	// What the pack does with a chosen thing asks PackAmount how many, and that is what the bar says while the menu is open.
	if (!bPackMenuChest) Selected = C->Inventory->GetStacks().IndexOfByPredicate([&](const FWWStack& T) { return T.Item == Item; });
	switch (Row1)
	{
	case MenuHold: Command(1); break;
	case MenuEat: EatChosen(); break;
	case MenuRoast: PutOn(); break;
	case MenuOver: C->Sound(ChestMove(Item, bPackMenuChest ? -N : N) ? C->PickSounds : C->UiBack, .6f); break;
	case MenuDrop: DropItem(N); break;
	case MenuBurn: Stove->Burn(Item, N); break;
	case MenuBin: PackTrash = Item; C->Sound(C->UiMove, .5f); return; // it asks first
	case MenuDestroy:
		if (!C->HasAuthority()) break;
		if (bPackMenuChest)
		{
			if (auto* U = ChestHere()) WWStacks::Add(WWStacks::Count(U->Output, Item) > 0 ? U->Output : U->Input, Item, -N);
		}
		else
		{
			if (!C->Inventory->Add(Item, -N)) break;
			if (C->Inventory->CountOf(Item) <= 0) { if (S->Held == Item) S->Held = NAME_None; Selected = -1; }
		}
		Feedback(FString::Printf(TEXT("-%d   %s"), N, *Name(Item)));
		C->Sound(C->UiBack, .6f);
		break;
	default: C->Sound(C->UiMove, .4f);
	}
	ClosePackMenu();
}
void UGenesisSession::PackMenuAnswer() { PackMenuDo(MenuDestroy); }
// Any click while it is open is for it; one beside it closes it and nothing else.
void UGenesisSession::PackMenuClick(float X, float Y)
{
	const TArray<int32> Rows = PackMenuRows();
	const FGXPackMenuLay M(PackMenuAt, Rows.Num(), ViewW);
	const int32 Most = PackMenuHas();
	if (!M.In(X, Y) || Most <= 0) { ClosePackMenu(); C->Sound(C->UiMove, .3f); return; }
	for (const bool bMore : { false, true }) if (M.On(M.Step(bMore), X, Y)) { PackMenuN = FMath::Clamp(PackMenuN + (bMore ? 1 : -1), 1, Most); C->Sound(C->UiMove, .3f); return; }
	if (X >= M.GrooveX() - 6 && X < M.GrooveX() + M.GrooveW() + 6 && Y >= M.Y + 98 && Y < M.Y + 152) { bPackSlide = true; PackMenuN = M.Many(X, Most); return; }
	const int32 Often[] = { 1, 10, (Most + 1) / 2, Most };
	for (int32 I = 0; I < 4; I++) if (M.On(M.Jump(I), X, Y)) { PackMenuN = FMath::Min(Often[I], Most); C->Sound(C->UiMove, .4f); return; }
	for (int32 I = 0; I < Rows.Num(); I++) if (M.On(M.Row(I), X, Y)) { PackMenuDo(Rows[I]); return; }
}
bool UGenesisSession::PackMenuTick(APlayerController* PC)
{
	if (PackMenu.IsNone()) return false;
	const int32 Most = PackMenuHas();
	if (!C->bPack || ShowSuit || Most <= 0 || (bPackMenuChest && !ChestOpen)) { ClosePackMenu(); return false; }
	PackMenuN = FMath::Clamp(PackMenuN, 1, Most);
	if (!bPackMenuChest) Selected = C->Inventory->GetStacks().IndexOfByPredicate([&](const FWWStack& T) { return T.Item == PackMenu; });
	if (!bPackSlide) return true;
	float X = 0, Y = 0; int32 VW = 0, VH = 0; PC->GetViewportSize(VW, VH);
	if (!PC->IsInputKeyDown(EKeys::LeftMouseButton) || !VH || !WWMouse(PC, X, Y)) { bPackSlide = false; return true; }
	PackMenuN = FGXPackMenuLay(PackMenuAt, 1, ViewW).Many(X * 1080.f / VH, Most); // the bar stands at the same X however many rows there are
	return true;
}
void UGenesisSession::DrawPackMenu(FGXWare& Ware)
{
	using namespace GXC;
	const int32 Most = PackMenuHas();
	if (PackMenu.IsNone() || Most <= 0) return;
	using ELook = FGXWare::ELook;
	auto& Brush = Ware.P;
	const TArray<int32> Rows = PackMenuRows();
	const FGXPackMenuLay M(PackMenuAt, Rows.Num(), ViewW);
	const bool bAsks = PackTrash == PackMenu;
	const int32 N = FMath::Clamp(PackMenuN, 1, Most);
	const FLinearColor Warn = Hex(0xFF9682);
	float MouseX = -1, MouseY = -1;
	if (auto* PC = Cast<APlayerController>(C->GetController()); PC && WWMouse(PC, MouseX, MouseY)) { MouseX /= Brush.K; MouseY /= Brush.K; }
	auto Over = [&](const FBox2D& B) { return !bPackSlide && M.On(B, MouseX, MouseY); };
	for (int32 I = 3; I > 0; I--) Brush.Box(M.X - 6 * I, M.Y - 6 * I + 6, M.Wide + 12 * I, M.High + 12 * I, FLinearColor(0, 0, 0, .16f)); // it lies above the window
	if (!Ware.Nine("PackMenu", M.X, M.Y, M.Wide, M.High, .1375f, .1375f, 22)) { Brush.Box(M.X, M.Y, M.Wide, M.High, Hex(0x0B1114)); Ware.Frame(M.X, M.Y, M.Wide, M.High, Copper); }
	// What it is, and how many of how many.
	Icon(Brush.H, PackMenu, M.X + 55, M.Y + 52, 72, Brush.K);
	const FString Many = FString::FromInt(N);
	const float Long1 = Brush.Write(Many, M.X + M.Wide - 24, M.Y + 48, 34, bAsks ? Warn : Copper, TEXT("SemiBold"), 2), Room1 = M.Wide - 136 - Long1;
	Brush.Squeeze(Name(PackMenu), M.X + 102, M.Y + 36, 22, Room1, Text);
	const FGXMeal* Dish1 = MealOf(PackMenu);
	const FString Under = bAsks ? GX("Silinsin? Geri qayıtmır", "Destroy it? It is gone for good", "Yok edilsin mi? Geri gelmez")
		: Dish1 ? GX("Aclıq", "Hunger", "Açlık") + FString::Printf(TEXT(" %+.0f"), Dish1->Food) + (Dish1->Health == 0 ? FString() : TEXT("   ") + GX("Can", "Health", "Can") + FString::Printf(TEXT(" %+.0f"), Dish1->Health))
		: (bPackMenuChest ? GX("Burada ", "In here: ", "Burada ") : GX("Çantada ", "In the pack: ", "Çantada ")) + FString::FromInt(Most);
	Brush.Squeeze(Under, M.X + 102, M.Y + 66, 17, Room1, bAsks || (Dish1 && Dish1->Health < 0) ? Warn : Muted);
	// The bar.
	for (const bool bMore : { false, true })
	{
		const FBox2D B = M.Step(bMore); const FVector2D Mid = (B.Min + B.Max) / 2;
		Ware.Face(B.Min.X, B.Min.Y, 46, 46, Over(B));
		Brush.Box(Mid.X - 9, Mid.Y - 2, 18, 4, Text); if (bMore) Brush.Box(Mid.X - 2, Mid.Y - 9, 4, 18, Text);
	}
	const float GX0 = M.GrooveX(), GW = M.GrooveW(), Along = (GW - 12) * (Most > 1 ? float(N - 1) / (Most - 1) : 1.f), BarY = M.Y + 125;
	if (!Ware.Nine("PackGroove", GX0, BarY - 12, GW, 24, .108f, .5f, 12)) Brush.Box(GX0, BarY - 6, GW, 12, Hex(0x05090B));
	if (Along > 13 && !Ware.Nine("PackFill", GX0 + 6, BarY - 6.5f, Along, 13, .1f, .5f, 6.5f)) Brush.Box(GX0 + 6, BarY - 5, Along, 10, Copper);
	if (Ware.Art("PackKnob")) Ware.Sign("PackKnob", GX0 + 6 + Along, BarY, bPackSlide ? 46 : 41); else Brush.Box(GX0 + Along, BarY - 14, 12, 28, Text);
	const FString Often[] = { TEXT("1"), TEXT("10"), GX("Yarısı", "Half", "Yarısı"), GX("Hamısı", "All", "Hepsi") };
	for (int32 I = 0; I < 4; I++)
	{
		const FBox2D B = M.Jump(I);
		Ware.Face(B.Min.X, B.Min.Y, B.GetSize().X, 44, Over(B));
		Brush.Squeeze(Often[I], (B.Min.X + B.Max.X) / 2, B.Min.Y + 22, 17, B.GetSize().X - 12, Text, nullptr, 1);
	}
	// What can be done.
	const bool bKiln = ChestHere() && Melting(ChestHere()->Kind);
	for (int32 I = 0; I < Rows.Num(); I++)
	{
		const FBox2D B = M.Row(I);
		const int32 Id = Rows[I];
		const FString Says = Id == MenuHold ? GX("Ələ götür", "Take in hand", "Eline al") : Id == MenuEat ? GX("Ye", "Eat", "Ye") : Id == MenuRoast ? GX("Qızart", "Roast", "Kızart")
			: Id == MenuOver ? (bPackMenuChest ? GX("Çantaya götür", "Take to the pack", "Çantaya al") : bKiln ? GX("Sobaya qoy", "Put in the kiln", "Ocağa koy") : GX("Sandığa qoy", "Put in the chest", "Sandığa koy"))
			: Id == MenuDrop ? GX("Yerə at", "Drop", "Yere at") : Id == MenuBurn ? GX("Oda at", "Put on the fire", "Ateşe at") : Id == MenuBin ? GX("Zibil qabına", "To the bin", "Çöpe") : Id == MenuDestroy ? GX("Sil", "Destroy", "Yok et") : GX("Saxla", "Keep", "Vazgeç");
		const FName Of = Id == MenuHold ? "PackSignHand" : Id == MenuEat ? "PackSignEat" : Id == MenuRoast ? "PackSignEat" : Id == MenuOver ? "PackSignPack" : Id == MenuDrop ? "PackSignDown" : Id == MenuBurn ? "Campfire" : Id == MenuKeep ? "PackSignTick" : Id == MenuDestroy ? "PackSignBinOpen" : "PackSignBin";
		const bool bCounts = Id != MenuHold && Id != MenuKeep;
		Ware.Button(Of, bCounts ? Says + TEXT(": ") + Many : Says, B.Min.X, B.Min.Y, B.GetSize().X, 58, Over(B), Id == MenuDestroy ? ELook::Red : I == 0 && !bAsks ? ELook::Main : ELook::Plain, 20, 46, Id == MenuBin ? Warn : Text);
	}
}
#undef GX
