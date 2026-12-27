#include "GenesisSession.h"
#include "GenesisBuilder.h"
#include "GenesisStove.h"
#include "GenesisWare.h"
#include "Engine/Texture2D.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "WWSettings.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
namespace
{
	// In 1080-high units. The recipes stand from A to A1, the chosen one from M to M1, the pack from B to B1: inside the frames of the window's picture.
	struct FLay { float L, T, Wd, H, A, A1, M, M1, B, B1, Pitch; };
	FLay Lay(float W)
	{
		FLay R; R.Wd = FMath::Min(1700.f, W - 60); R.L = (W - R.Wd) / 2; R.T = 110; R.H = 860;
		const float Of = R.Wd / 1700;
		R.A = R.L + 26 * Of; R.A1 = R.L + 470 * Of; R.M = R.L + 514 * Of; R.M1 = R.L + 1062 * Of; R.B = R.L + 1106 * Of; R.B1 = R.L + 1670 * Of;
		R.Pitch = (R.B1 - R.B + 8) / 5;
		return R;
	}
	// The recipes, three in a row and four rows to a page. From the window's top.
	constexpr float CraftY=164, CraftRow=146, CraftLeafY=752;
	float Cell(const FLay& P){return (P.A1-P.A+6)/3;}
	// The chosen thing of the pack: how many, take in hand, put down, destroy.
	constexpr float PackMuchY=522, PackHoldY=582, PackDropY=654, PackTrashY=726, PackRowH=64;
	// The pack: six rows of five cells, under them sort and the page, and at the foot the outfit and the bin.
	constexpr int32 PackPage=30;
	constexpr float PackY=136, PackRow=87, PackCellH=PackRow-8, PackSortY=662, PackSortH=58, PackFootY=728, PackFootH=106;
	FBox2D PackCell(const FLay& P,int32 I)
	{
		const float X=P.B+P.Pitch*(I%5),Y=P.T+PackY+PackRow*(I/5);
		return FBox2D(FVector2D(X,Y),FVector2D(X+P.Pitch-8,Y+PackCellH));
	}
	/** Which cell lies there; gaps are inert for clicks and drops. */
	int32 InCell(const FLay& P,float X,float Y)
	{
		for(int32 I=0; I<PackPage; ++I)
        {
            const FBox2D Q=PackCell(P,I);
            if(X>=Q.Min.X && X<Q.Max.X && Y>=Q.Min.Y && Y<Q.Max.Y) return I;
        }
        return -1;
	}
	FBox2D PackBin(const FLay& P){const float Wide=138*P.Wd/1700;return FBox2D(FVector2D(P.B1-Wide,P.T+PackFootY),FVector2D(P.B1,P.T+PackFootY+PackFootH));}
	bool PackInside(const FBox2D& Q,float X,float Y){return X>=Q.Min.X&&X<Q.Max.X&&Y>=Q.Min.Y&&Y<Q.Max.Y;}
	/** The button of the pages: its left edge. It ends at B1. */
	float PackLeafX(const FLay& P){return (P.B+P.B1)/2+4;}
}
TArray<int32> UGenesisSession::CraftList()
{
	TArray<int32> Out;
	// Each place has its own list, and every recipe stands in one of them.
	for (int32 I : Recipes) if (S->Catalog->Entries[I].Requires == CraftAt && !Shut(S->Catalog->Entries[I]) && (!OnlyCan || CanMake(S->Catalog->Entries[I]))) Out.Add(I);
	return Out;
}
FString UGenesisSession::MadeAt(FName Where) const
{
	FString Out;
	int32 N = 0;
	for (int32 I : Recipes) if (S->Catalog->Entries[I].Requires == Where && ++N <= 3) Out += (N > 1 ? TEXT(", ") : TEXT("")) + Name(S->Catalog->Entries[I].Item).ToLower();
	return N > 3 ? Out + TEXT(" ...") : Out;
}
FGXUnit* UGenesisSession::KilnHere() const
{
	FGXUnit* Out = nullptr;
	double Least = 440;
	for (auto& U : S->Units) if (const double Far = FVector::Dist(U.Pos, C->GetActorLocation()); U.Kind == "Kiln" && Far < Least) { Least = Far; Out = &U; }
	return Out;
}
int32 UGenesisSession::CraftTop(int32 Count) const { return Count <= 12 ? 0 : FMath::Clamp(Craft / 12, 0, (Count - 1) / 12) * 12; } // twelve cells to a page
FVector2D UGenesisSession::SlotAt(int32 I) const
{
	const FLay P = Lay(ViewW);
	const FBox2D Q = PackCell(P, I);
	return (Q.Min + Q.Max) / 2;
}
FVector2D UGenesisSession::ShowAt() const { const FLay P = Lay(ViewW); return FVector2D((P.M + P.M1) / 2, P.T + 267); }
void UGenesisSession::Make(const FGenesisDef& D)
{
	if (Action > 0)
	{
		if (Pending != "Craft") return;
		if (MakeNext != D.Item) MakeLeft = 0;
		MakeNext = D.Item; MakeLeft = FMath::Min(MakeLeft + 1, 50); // none of ten quick clicks is lost
		return;
	}
	if (CanMake(D) && !FitsMade(D)) { C->Sound(C->UiBack, .5f); return; }
	if (auto* Oven = D.Requires == "Kiln" ? KilnHere() : nullptr; Oven && CanMake(D)) // it takes its time, and burns on while he does something else
	{
		const auto Price = Stove->Price(D); // before it is paid
		CanMake(D, true);
		for (const FWWStack& T : Price) WWStacks::Add(Oven->Input, T.Item, T.Count);
		C->Sound(C->PickSounds, .7f);
		Action = ActionLength = .2f; Pending = "Craft";
		return;
	}
	if (!CanMake(D, true)) { SelfLacks(D); Feedback(WhyNot(D)); C->Sound(C->UiBack, .5f); return; }
	C->Inventory->Add(D.Item, 1); S->Milestones.AddUnique(D.Item); S->Did(D.Item);
	if (D.Item == "Lantern" && !bLantern) Lantern();
	if (D.Item == "Axe" || D.Item == "Pick") { S->Held = D.Item; Equip = .36f; }
	Feedback(TEXT("+1   ") + Name(D.Item));
	C->Sound(C->UiSelect,.8f);
	C->Sound(C->ForgeSounds,.86f);
	Action = ActionLength = .52f; Pending = "Craft";
}
bool UGenesisSession::CraftKey(int32 Key)
{
	const TArray<int32> List = CraftList();
	if (!PackMenu.IsNone() && (Key == 11 || Key == 12)) PackMenuN = FMath::Clamp(PackMenuN + (Key == 11 ? 1 : -1), 1, FMath::Max(1, PackMenuHas())); // the wheel moves the bar
	else if (Key == 11 || Key == 12)
	{
		if (List.Num()) Craft = (FMath::Clamp(Craft, 0, List.Num() - 1) + (Key == 12 ? 1 : List.Num() - 1)) % List.Num();
		Selected = -1; C->Sound(C->UiMove, .4f);
	}
	else if (Key == 3) { OnlyCan = !OnlyCan; Selected=-1; Craft = 0; C->Sound(C->UiMove, .4f); }
	else if (Key == 6) { BagPage = (BagPage + 1) % PackPages(PackPage); Selected = -1; }
	else if (Key == 9) { if (List.IsValidIndex(Craft)) Make(S->Catalog->Entries[List[Craft]]); }
	else return false;
	return true;
}
UTexture2D* UGenesisSession::Pictured(FName Item) // a picture made from its model, if there is one
{
 if(Item=="Torch")Item="WallTorch";else if(Item=="PlayerHouse")Item="BigHouse"; // named after the model they were made from
 if(!Icons.Contains(Item))Icons.Add(Item,LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/UI/Icon_%s.Icon_%s"),*Item.ToString(),*Item.ToString()),nullptr,LOAD_NoWarn|LOAD_Quiet));
 if(auto* Its=Icons.FindRef(Item).Get())return Its;
 // What the story brings, as long as it has no picture of its own.
 return Item=="Radio"||Item=="Reader"?Pictured("Receiver"):Item=="Antenna"?Pictured("Pole"):Item=="OldBox"?Pictured("Switch"):nullptr;
}
void UGenesisSession::Icon(AWWHUD& H,FName Item,float X,float Y,float Size,float K)
{
 if(Item=="Belt2"||Item=="Belt3"){Icon(H,"Belt",X,Y,Size,K);H.Text(Item=="Belt2"?TEXT("II"):TEXT("III"),X+Size*.22f,Y+FMath::Min(Size*.1f,Size*.5f-20),GXC::Copper,.9f);return;}
 if(Item=="Air")Item="Drone"; // the line two ports fly on is chosen by its drone
 if(auto* Own=Pictured(Item)){H.DrawTexture(Own,(X-Size/2)*K,(Y-Size/2)*K,Size*K,Size*K,0,0,1,1);return;} // its own picture, made from its model
 // These have no picture of their own, only a tile on the build sheets; without it their name was drawn over the text beside.
 if(const int32 Tile=Item=="Bench"?0:Item=="Chest"?1:Item=="Wire"?12:Item=="Belt"?16:Item=="Pipe"?21:-1;Tile>=0&&SiteKit[Tile/16])
 {
  H.DrawTexture(SiteKit[Tile/16],(X-Size/2)*K,(Y-Size/2)*K,Size*K,Size*K,(Tile%4)*.25f+.001f,(Tile%16/4)*.25f+.001f,.248f,.248f);
  return;
 }
 static const TArray<FName> Atlas={"Rope","Axe","Pick","Branch","Fiber","Biomass","Cable","Plate","Gear","Filter","Ingot","IronOre","Coal","Oil","Fuel","Water"};
 static const TArray<FName> Base={"Wood","Stone","Plank","Clay"};
 int I=Atlas.IndexOfByKey(Item), N=4;
 UTexture2D* Tex=Loot;
 if(I<0){I=Base.IndexOfByKey(Item);Tex=BuildSupplies;N=2;}
 if(Item=="Leaf"){I=3;Tex=Kit;}
 if(I<0||!Tex){H.Text(Name(Item),X,Y,GXC::Text,.7f);return;}
 const float U=1.f/N;
 H.DrawTexture(Tex,(X-Size/2)*K,(Y-Size/2)*K,Size*K,Size*K,(I%N)*U,(I/N)*U,U,U);
}
void UGenesisSession::CraftClick(float X, float Y, float W)
{
	ViewW = W;
	const FLay P = Lay(W);
	if (!PackMenu.IsNone()) { PackMenuClick(X, Y); return; }
	const TArray<int32> List = CraftList();
	if (X < P.L || X > P.L + P.Wd || Y < P.T || Y > P.T + P.H) { Command(16); return; } // a click outside closes it
	if (Y < P.T + 70) { if (X > P.L + P.Wd - 74) Command(16); return; }
	if (X < P.M - 20)
	{
		if (X < P.A || X >= P.A1) return;
        if ((X < P.A1 - 40 && Y >= P.T + 96 && Y < P.T + 152) ||
            (X >= P.A1 - 36 && Y >= P.T + 106 && Y < P.T + 142)) { CraftKey(3); return; }
		const float DX = X - P.A, DY = Y - P.T - CraftY, D = Cell(P);
		if (DX >= 0 && DX < 3 * D && DY >= 0 && DY < 4 * CraftRow)
		{
			if (DX - int32(DX / D) * D >= D - 6 || DY - int32(DY / CraftRow) * CraftRow >= CraftRow - 6) return;
			const int32 I = CraftTop(List.Num()) + int32(DY / CraftRow) * 3 + int32(DX / D);
			if (List.IsValidIndex(I)) { Craft = I; Selected = -1; C->Sound(C->UiMove, .4f); }
		}
		else if (Y >= P.T + CraftLeafY && Y < P.T + CraftLeafY + 52 && List.Num() > 12) { Craft = FGXWare::Turned(Craft / 12, (List.Num() + 11) / 12, X, P.A, P.A1 - P.A) * 12; Selected = -1; C->Sound(C->UiMove, .4f); }
	}
	else if (X < P.B - 20)
	{
		if (X < P.M || X >= P.M1) return;
		if (Selected >= 0)
		{
			const float DY = Y - P.T;
			if (DY >= PackMuchY && DY < PackMuchY + 46) { PackMuch = FMath::Clamp(int32((X - P.M) / ((P.M1 - P.M) / 4)), 0, 3); C->Sound(C->UiMove, .4f); }
			else if (DY >= PackHoldY && DY < PackHoldY + PackRowH) HoldRow((X - P.M) / (P.M1 - P.M));
			else if (DY >= PackDropY && DY < PackDropY + PackRowH) Command(5);
			else if (DY >= PackTrashY && DY < PackTrashY + PackRowH) TrashItem();
			return;
		}
		if (Y >= P.T + 736 && Y < P.T + 832 && List.IsValidIndex(Craft)) Make(S->Catalog->Entries[List[Craft]]);
	}
	else
	{
		const auto& Bag = C->Inventory->GetStacks();
		if (PackInside(PackBin(P), X, Y))
		{
			if (Selected >= 0) TrashItem();
			else Feedback(GX("Atmaq istədiyin əşyanı tutub zibil qabına burax", "Drag a thing here to throw it away", "Atmak istediğini tutup çöpe bırak"));
			return;
		}
		if (Y >= P.T + PackFootY && Y < P.T + PackFootY + PackFootH) { if (X >= P.B && X < PackBin(P).Min.X - 8) Command(4); return; }
		if (Y >= P.T + PackSortY && Y < P.T + PackSortY + PackSortH && X >= P.B && X < P.B1)
		{
			if (X >= PackLeafX(P) - 8 && X < PackLeafX(P)) return;
			if (X < PackLeafX(P))
			{
				if (!C->HasAuthority()) return;
				auto Sorted = Bag;
				Sorted.StableSort([](const FWWStack& A, const FWWStack& B) { return A.Count > B.Count; });
				C->Inventory->SetStacks(Sorted);
				Selected = -1; BagPage = 0; C->Sound(C->UiMove, .4f);
			}
			else { BagPage = FGXWare::Turned(BagPage, PackPages(PackPage), X, PackLeafX(P), P.B1 - PackLeafX(P)); Selected = -1; C->Sound(C->UiMove, .4f); }
			return;
		}
		Spin = 0; PackTrash = NAME_None;
		const int32 At = InCell(P, X, Y), N = BagPage * PackPage + At;
		if (At < 0) return;
		const auto Slots = PackSlots();
		if (!Slots.IsValidIndex(N)) { Selected = -1; return; }
		const int32 Its = Slots[N].Stack;
		bPackWas = Selected == Its; Selected = Its; PackLot = Slots[N].Count; // a click on the chosen one lets it go, once the button is up: PackTick
		if (auto* PC = Cast<APlayerController>(C->GetController()))
            PC->GetViewportSize(PackViewport.X, PackViewport.Y);
        PackDrag = Bag[Its].Item; PackFrom = FVector2D(X, Y); bPackDrag = false; PackFlip = 0;
	}
}
int32 UGenesisSession::PackAmount() const
{
	if (!PackMenu.IsNone()) return PackMenuN; // the bar of the menu says it
	const auto& Bag = C->Inventory->GetStacks();
	const int32 All = Bag.IsValidIndex(Selected) ? Bag[Selected].Count : 0;
	return PackMuch == 0 ? FMath::Min(1, All) : PackMuch == 1 ? FMath::Min(10, All) : PackMuch == 2 ? (All + 1) / 2 : All;
}
int32 UGenesisSession::PackPages(int32 Of) const { return FMath::Max(1, FMath::DivideAndRoundUp(FMath::Max(PackSlots().Num(), bEndless ? 0 : PackRoom()), Of)); }
int32 UGenesisSession::PackSlotRow(int32 At) const
{
	const auto Slots = PackSlots();
	return Slots.IsValidIndex(At) ? Slots[At].Stack : C->Inventory->GetStacks().Num();
}
void UGenesisSession::MovePack(int32 From, int32 To)
{
	auto Bag = C->Inventory->GetStacks();
	if (!C->HasAuthority() || !Bag.IsValidIndex(From) || From == To || To < 0) return;
	if (Bag.IsValidIndex(To)) Bag.Swap(From, To);
	else { const FWWStack One = Bag[From]; Bag.RemoveAt(From); To = Bag.Add(One); } // the cells are filled without gaps
	C->Inventory->SetStacks(Bag);
	Selected = To;
}
// What is destroyed does not come back: the first call only opens the menu, which asks. The second is the answer.
void UGenesisSession::TrashItem(int32 N)
{
	const auto& Bag = C->Inventory->GetStacks();
	if (!Bag.IsValidIndex(Selected)) return;
	const FName Item = Bag[Selected].Item;
	if (PackMenu == Item && PackTrash == Item) { PackMenuAnswer(); return; }
	const FBox2D Bin = PackBin(Lay(ViewW));
	OpenPackMenu(Item, false, FVector2D(Bin.Max.X - 20, Bin.Min.Y - 380), N > 0 ? N : PackAmount(), true); // just above the bin
}
// Every frame while the window is open: the button is still down, or it has just come up over something.
void UGenesisSession::PackTick(APlayerController* PC)
{
#if !UE_BUILD_SHIPPING
	// dev: -gxpack -gxpackmenu=Coal opens the menu a right click opens, for a picture of it.
	if (static FString Asked = [] { FString V; FParse::Value(FCommandLine::Get(), TEXT("gxpackmenu="), V); return V; }(); !Asked.IsEmpty() && C->bPack && !ChestOpen)
	{
		int32 Wide = 0, High = 0; PC->GetViewportSize(Wide, High);
		const auto& All = C->Inventory->GetStacks();
		const int32 Its = All.IndexOfByPredicate([&](const FWWStack& T) { return T.Item == FName(*Asked); });
		if (High > 0 && All.IsValidIndex(Its)) { const int32 Slot1 = PackSlots().IndexOfByPredicate([&](const FPackSlot& T) { return T.Stack == Its; }); BagPage = Slot1 / PackPage; Selected = Its; OpenPackMenu(All[Its].Item, false, PackCell(Lay(Wide * 1080.f / High), Slot1 % PackPage).Min, All[Its].Count); Asked.Reset(); }
	}
#endif
	if (ChestOpen) { ChestTick(PC); return; }
	if (PackMenuTick(PC) && !PC->WasInputKeyJustPressed(EKeys::RightMouseButton)) return;
	if (C->bPack && !ShowSuit && PC->WasInputKeyJustPressed(EKeys::RightMouseButton))
	{
		// The right button opens the menu of what it is pressed on, and closes it beside.
		float X = 0, Y = 0; int32 VW = 0, VH = 0; PC->GetViewportSize(VW, VH);
		if (!VH || !WWMouse(PC, X, Y)) return;
		X *= 1080.f / VH; Y *= 1080.f / VH;
		const FLay P = Lay(VW * 1080.f / VH);
		const auto& Bag = C->Inventory->GetStacks();
		const int32 At = InCell(P, X, Y), N = BagPage * PackPage + At;
		ClosePackMenu();
		const auto Slots = PackSlots();
		if (At < 0 || !Slots.IsValidIndex(N)) return;
		Selected = Slots[N].Stack;
		OpenPackMenu(Bag[Selected].Item, false, PackCell(P, At).Min, Slots[N].Count); // the bar goes on to all he has of it
		return;
	}
	if (PackDrag.IsNone()) return;
	const auto& Bag = C->Inventory->GetStacks();
	const int32 From = Bag.IndexOfByPredicate([&](const FWWStack& T) { return T.Item == PackDrag; });
	float X = 0, Y = 0; int32 VW = 0, VH = 0; PC->GetViewportSize(VW, VH);
	if (!C->bPack || ShowSuit || From < 0 || !VH || VW != PackViewport.X || VH != PackViewport.Y || !WWMouse(PC, X, Y)) { PackDrag = NAME_None; bPackDrag = false; return; }
	X *= 1080.f / VH; Y *= 1080.f / VH;
	const FLay P = Lay(VW * 1080.f / VH);
	const bool bPages = X >= PackLeafX(P) && X < P.B1 && Y >= P.T + PackSortY && Y < P.T + PackSortY + PackSortH;
	if (PC->IsInputKeyDown(EKeys::LeftMouseButton))
	{
		if (!bPackDrag && FVector2D::DistSquared(FVector2D(X, Y), PackFrom) > 14 * 14) bPackDrag = true;
		// Held over the page button it turns the page.
		const double Clock = C->GetWorld()->GetRealTimeSeconds();
		if (!bPackDrag || !bPages) PackFlip = 0;
		else if (PackFlip == 0) PackFlip = Clock;
		else if (Clock - PackFlip > .6) { PackFlip = Clock; BagPage = FGXWare::Turned(BagPage, PackPages(PackPage), X, PackLeafX(P), P.B1 - PackLeafX(P)); C->Sound(C->UiMove, .4f); }
		return;
	}
	const bool bMoved = bPackDrag;
	PackDrag = NAME_None; bPackDrag = false;
	if (!bMoved) { if (bPackWas) Selected = -1; return; }
	Selected = From;
	if (X < P.L || X > P.L + P.Wd || Y < P.T || Y > P.T + P.H) { DropItem(PackLot); return; } // what lay in that slot
	if (PackInside(PackBin(P), X, Y)) { TrashItem(PackLot); return; } // the bar can still be moved
	if (X >= P.M && X < P.M1)
	{
		const float DY = Y - P.T;
		if (DY >= PackHoldY && DY < PackHoldY + PackRowH) { if (MealOf(Bag[From].Item)) PackMuch = 3; HoldRow((X - P.M) / (P.M1 - P.M)); }
		else if (DY >= PackDropY && DY < PackDropY + PackRowH) DropItem(PackLot);
		else if (DY >= PackTrashY && DY < PackTrashY + PackRowH) TrashItem(PackLot);
		return;
	}
	if (const int32 I = InCell(P, X, Y); I >= 0) { MovePack(From, PackSlotRow(BagPage * PackPage + I)); C->Sound(C->UiSelect, .4f); }
}
void UGenesisSession::DrawCraft(AWWHUD& H, float W, float K)
{
	using namespace GXC;
	using ELook = FGXWare::ELook;
	ViewW = W;
	FGXWare Ware(H, W, K, [this](FName Of) { return Pictured(Of); });
	auto& Brush = Ware.P;
	const FLay P = Lay(W);
	const TArray<int32> List = CraftList();
	const auto& Bag = C->Inventory->GetStacks();
	const float Clock = C->GetWorld()->GetRealTimeSeconds();
	Craft = FMath::Clamp(Craft, 0, FMath::Max(0, List.Num() - 1));
	bOnMake = false;
	float MouseX = -1, MouseY = -1;
	if (auto* PC = Cast<APlayerController>(C->GetController()); PC && WWMouse(PC, MouseX, MouseY)) { MouseX /= K; MouseY /= K; }
	int32 Hover = -1;
	FString Pointed; // what the mouse is on, in words
	const bool bFree = PackMenu.IsNone(); // the menu lies over the rest
	auto Over = [&](float X, float Y, float Wide, float High, int32 Id)
	{
		if (!bFree || MouseX < X || MouseX >= X + Wide || MouseY < Y || MouseY >= Y + High) return false;
		Hover = Id; return true;
	};
	Ware.Window(P.L, P.T, P.Wd, P.H, false);
	Ware.Sign("PackSignBook", P.L + 42, P.T + 38, 48);
	Ware.Heading(CraftAt == "Bench" ? GX("İş masası: hissələr", "Workbench: parts", "Tezgah: parçalar") : CraftAt == "Kiln" ? GX("Odun sobası: əritmə", "Kiln: smelting", "Ocak: eritme") : GX("Əllə düzəlt", "Made by hand", "Elle yap"), P.L + 80, P.T + 38, P.M - P.L - 100);
	Ware.Sign("PackSignAnvil", (P.M + P.M1) / 2 - 6, P.T + 38, 48);
	Ware.Sign("PackSignPack", P.B + 20, P.T + 38, 47);
	Ware.Heading(GX("Çanta", "Pack", "Çanta"), P.B + 58, P.T + 38, P.B1 - P.B - 120);
	Ware.Sign("PackSignCross", P.L + P.Wd - 38, P.T + 38, Over(P.L + P.Wd - 74, P.T, 74, 70, 105) ? 46 : 38);

	// The recipes.
	const float AW = P.A1 - P.A, Size = Cell(P);
	Ware.Button("PackSignFunnel", GX("Yalnız indi düzələnlər", "Only what can be made", "Sadece yapılabilenler"), P.A, P.T + 96, AW - 40, 56, Over(P.A, P.T + 96, AW - 40, 56, 107), ELook::Plain, 19, 40, OnlyCan ? Copper : Text);
	Ware.Cell(P.A1 - 36, P.T + 106, 36, 36, Over(P.A1 - 36, P.T + 106, 36, 36, 107));
	if (OnlyCan) Ware.Sign("PackSignTick", P.A1 - 18, P.T + 124, 30);
	const int32 Top = CraftTop(List.Num());
	if (List.Num() > 12) Ware.Leaf(Top / 12 + 1, (List.Num() + 11) / 12, P.A, P.T + CraftLeafY, AW, 52, Over(P.A, P.T + CraftLeafY, AW, 52, 106));
	for (int32 I = 0; I + Top < List.Num() && I < 12; I++)
	{
		const auto& D = S->Catalog->Entries[List[I + Top]];
		const float X = P.A + (I % 3) * Size, Y = P.T + CraftY + (I / 3) * CraftRow, CW = Size - 6, CH = CraftRow - 6;
		const bool bNow = I + Top == Craft && Selected < 0, bLit = Over(X, Y, CW, CH, I), bCan = CanMake(D);
		Ware.Cell(X, Y, CW, CH, bLit, bNow);
		Icon(H, D.Item, X + CW / 2, Y + CH / 2 - 12, FMath::Min(CW, CH) * (bLit ? .74f : .68f), K);
		if (!bCan) Brush.Box(X + 6, Y + 6, CW - 12, CH - 12, Hex(0x0B1114, .5f)); // what cannot be made yet stands back
		Brush.Squeeze(Name(D.Item), X + CW / 2, Y + CH - 20, 20, CW - 14, bNow ? Copper : bCan ? Text : Muted, nullptr, 1);
		if (bCan) Brush.Box(X + 10, Y + CH - 9, CW - 20, 3, Green);
	}
	if (List.IsEmpty())
	{
		Ware.Sign("PackSignLock", (P.A + P.A1) / 2, P.T + 290, 98);
		if (!OnlyCan) Brush.Squeeze(CraftAt == "Kiln" ? GX("Filiz tapanda burada əriyəcək", "Ore will be smelted here", "Cevher burada eritilecek") : GX("Hələ heç nə", "Nothing yet", "Henüz bir şey yok"), (P.A + P.A1) / 2, P.T + 372, 18, AW, Muted, nullptr, 1);
	}
	// Whoever looks for a plate in the pack finds out here where it is made.
	if (CraftAt.IsNone() && List.Num() <= 12)
	{
		float Y = P.T + 764;
		for (const FName At : { FName("Bench"), FName("Kiln") })
			if (const FString What = MadeAt(At); !What.IsEmpty())
			{
				const bool bHas = S->Units.ContainsByPredicate([&](const FGXUnit& U) { return U.Kind == At; });
				const auto* Its = S->Def(At);
				Brush.Squeeze(bHas ? Name(At) + TEXT("   ") + WWKeySays("Take") + TEXT(":") : Its && Shut(*Its) ? Name(At) + TEXT(":   ") + Builder->WhyShut(At)
					: GX("Əvvəl {0} ilə qur:   ", "First build with {0}:   ", "Önce {0} ile kur:   ").Replace(TEXT("{0}"), *WWKeySays("Build")) + Name(At), P.A, Y, 16, AW, bHas ? Copper : Muted);
				Brush.Squeeze(What, P.A, Y + 19, 16, AW, Muted);
				Y += 42;
			}
	}

	// The middle: the chosen recipe, or the pack item that was clicked.
	const float MX = P.M, MW = P.M1 - P.M, Mid = (P.M + P.M1) / 2;
	Ware.Cell(MX, P.T + 98, MW, 338, false);
	if (Bag.IsValidIndex(Selected))
	{
		const FName Item = Bag[Selected].Item;
		const int32 Lies = Bag[Selected].Count;
		Icon(H, Item, Mid, P.T + 267, FMath::Min(286.f, MW), K);
		Brush.Squeeze(Name(Item), MX, P.T + 462, 24, MW - 150, Text);
		Brush.Write(FString::FromInt(Lies), P.M1, P.T + 462, 21, Copper, nullptr, 2);
		const FGXMeal* Dish1 = MealOf(Item);
		const bool bRaw = Dish1 && Dish1->Health < 0;
		if (Dish1) // what it does for him
			Brush.Squeeze(GX("Aclıq", "Hunger", "Açlık") + FString::Printf(TEXT("  %+.0f"), Dish1->Food) + (Dish1->Health == 0 ? FString() : TEXT("     ") + GX("Can", "Health", "Can") + FString::Printf(TEXT("  %+.0f"), Dish1->Health)), MX, P.T + 495, 18, MW, bRaw ? Red : Green);
		else if (Item == "Truck") Brush.Squeeze(GX("Yük maşını dayanacağının önündə E ilə yerə qoyulur", "Put it down with E in front of a truck stop", "Kamyon durağının önünde E ile indirilir"), MX, P.T + 495, 17, MW, Copper);
		else Brush.Squeeze(GX("Sağ klik: istədiyin qədərini at və ya sil", "Right click: drop or destroy as many as you like", "Sağ tık: istediğin kadarını at ya da yok et"), MX, P.T + 495, 17, MW, Muted);
		// How many the buttons below take.
		const FString Often[] = { TEXT("1"), TEXT("10"), GX("Yarısı", "Half", "Yarısı"), GX("Hamısı", "All", "Hepsi") };
		for (int32 I = 0; I < 4; I++)
		{
			const float BW = (MW + 6) / 4, X = MX + I * BW;
			Ware.Face(X, P.T + PackMuchY, BW - 6, 46, Over(X, P.T + PackMuchY, BW - 6, 46, 110 + I) || PackMuch == I);
			Brush.Squeeze(Often[I], X + BW / 2 - 3, P.T + PackMuchY + 23, 18, BW - 22, PackMuch == I ? Copper : Text, nullptr, 1);
		}
		const FString Many = FString::Printf(TEXT(": %d"), bPackDrag ? FMath::Min(PackLot, Lies) : PackAmount());
		auto Row = [&](FName Of, const FString& Says, float X, float Wide, float Y, int32 Id, ELook Look, const FLinearColor& Tint) { Ware.Button(Of, Says, X, P.T + Y, Wide, PackRowH, Over(X, P.T + Y, Wide, PackRowH, Id), Look, 20, 48, Tint); };
		if (Item == "Axe" || Item == "Pick") Row("PackSignHand", GX("Ələ götür", "Take in hand", "Eline al"), MX, MW, PackHoldY, 114, ELook::Main, Text);
		else if (Dish1 && !bRaw) Row("PackSignEat", GX("Ye", "Eat", "Ye") + Many, MX, MW, PackHoldY, 114, ELook::Main, Text);
		else if (Dish1)
		{
			Row("PackSignEat", GX("Ye", "Eat", "Ye"), MX, MW / 2 - 4, PackHoldY, 114, ELook::Plain, Text);
			Row(NAME_None, GX("Qızart", "Roast", "Kızart") + Many, MX + MW / 2 + 4, MW / 2 - 4, PackHoldY, 117, FireHere() ? ELook::Main : ELook::Plain, Muted);
		}
		Row("PackSignDown", GX("Yerə at", "Drop", "Yere bırak") + Many, MX, MW, PackDropY, 115, ELook::Plain, Text);
		Row("PackSignBin", GX("Zibil qabına", "To the bin", "Çöpe") + Many, MX, MW, PackTrashY, 116, ELook::Plain, Hex(0xFF9682));
	}
	else if (List.IsValidIndex(Craft))
	{
		const FGenesisDef& D = S->Catalog->Entries[List[Craft]];
		const bool bCan = CanMake(D), bBusy = Pending == "Craft" && Action > 0;
		const float Phase = bBusy ? 1 - Action / ActionLength : 0;
		Icon(H, D.Item, Mid, P.T + 267 + 4 * FMath::Sin(Clock * 2), FMath::Min(286.f + 16 * FMath::Sin(Phase * PI), MW), K);
		if (D.Requires == "Kiln") Icon(H, "KilnCold", MX + 28, P.T + 470, 54, K);
		else Ware.Sign(D.Requires.IsNone() ? "PackSignHand" : "PackSignBench", MX + 28, P.T + 470, 54);
		Brush.Squeeze(Name(D.Item), MX + 66, P.T + 470, 25, MW - 70, Text);
		Ware.Bar(MX, P.T + 502, MW, 4, Phase);
		const int32 Kinds = FMath::Max(1, D.Cost.Num());
		const float Pitch = FMath::Min(180.f, (MW + 8) / Kinds), CW = Pitch - 8;
		float X = Mid - Pitch * Kinds / 2 + 4;
		for (const FWWStack& T : D.Cost)
		{
			const int32 Have = Has(T.Item);
			const float Y = P.T + 520;
			Ware.Cell(X, Y, CW, 176, false);
            const int32 Missing = FMath::Max(0, T.Count - Have);
            Brush.Box(X + 8, Y + 6, CW - 16, 3, Missing ? Red : Green);
            if (Missing) Brush.Squeeze(FString::Printf(TEXT("-%d"), Missing), X + CW - 12, Y + 27, 26, CW - 20, Red, TEXT("Bold"), 2);
			Icon(H, T.Item, X + CW / 2, Y + 66, FMath::Min(CW - 24, 106.f), K);
			Brush.Squeeze(FString::Printf(TEXT("%d / %d"), Have, T.Count), X + CW / 2, Y + 131, 20, CW - 14, Have >= T.Count ? Green : Red, nullptr, 1);
			Brush.Squeeze(Name(T.Item), X + CW / 2, Y + 154, 19, CW - 14, Text, nullptr, 1);
			X += Pitch;
		}
		const FString From = Sources();
		const float Long1 = Brush.Squeeze(From, MX, P.T + 716, 17, MW * .5f, Muted), BY = P.T + 736;
		if (bCan) Brush.Squeeze(GX("Çox düzəltmək üçün basılı saxla", "Hold to make more", "Çok yapmak için basılı tut"), P.M1, P.T + 716, 17, MW - Long1 - 20, Muted, nullptr, 2);
		bOnMake = Over(MX, BY, MW, 96, 100);
		if (bBusy)
		{
			Ware.Button("PackSignGlass", GX("Düzəlir", "Making it", "Yapılıyor"), MX, BY, MW, 96, bOnMake, ELook::Plain, 26, 70);
			Ware.Bar(MX + 12, BY + 80, MW - 24, 6, Phase);
		}
		else if (bCan) Ware.Button("PackSignAnvil", GX("Düzəlt", "Make", "Yap"), MX, BY, MW, 96, bOnMake, ELook::Main, 30, 78);
		else Ware.Button("PackSignLock", WhyNot(D), MX, BY, MW, 96, bOnMake, ELook::Plain, 19, 60, Hex(0xFF9682)); // the lock says in words what it waits for
	}

	// The pack.
	const float BW = P.B1 - P.B;
	const auto Slots = PackSlots();
	const int32 Pockets = PackPages(PackPage);
	BagPage = FMath::Clamp(BagPage, 0, Pockets - 1);
	Ware.Room(GX("Yer", "Room", "Yer"), PackUsed(), PackRoom(), bEndless ? GX("limitsiz", "no limit", "sınırsız") : FString(), P.B + 4, P.T + 109, BW - 8);
	const int32 Under = bPackDrag ? InCell(P, MouseX, MouseY) : -1;
	Builder->PackHot = NAME_None;
	for (int32 I = 0; I < PackPage; I++)
	{
		const FBox2D Q = PackCell(P, I);
		const float X = Q.Min.X, Y = Q.Min.Y, CW = Q.GetSize().X;
		const int32 N = BagPage * PackPage + I;
		const bool bHeld = Slots.IsValidIndex(N), bLit = bHeld && Over(X, Y, CW, PackCellH, 30 + I);
		if (!bHeld && !bEndless && N >= PackRoom()) break; // there are no more slots than that
		Ware.Cell(X, Y, CW, PackCellH, bLit || I == Under, bHeld && Slots[N].Stack == Selected);
		if (!bHeld) continue;
		const FName Item = Bag[Slots[N].Stack].Item;
		if (bLit && !bPackDrag) { Pointed = Name(Item); Builder->PackHot = Item; }
		Icon(H, Item, X + CW / 2 - 9, Y + PackCellH / 2 + 5, FMath::Min(CW - 18, PackCellH - 16), K); // clear of the count in the corner
		if (bPackDrag && Item == PackDrag) Brush.Box(X + 6, Y + 6, CW - 12, PackCellH - 12, Hex(0x0B1114, .6f));
		Ware.Count(Slots[N].Count, X + CW, Y);
		if (const int32 Key = Builder->Bound(Item); Key >= 0) Brush.Cap(FString::FromInt(Key + 1), X + 6, Y + 19, false, 24);
	}
	const float SortW = PackLeafX(P) - P.B - 8, SY = P.T + PackSortY, FY = P.T + PackFootY;
	Ware.Button("PackSignSort", GX("Sırala", "Sort", "Sırala"), P.B, SY, SortW, PackSortH, Over(P.B, SY, SortW, PackSortH, 101), ELook::Plain, 19, 42);
	Ware.Leaf(BagPage + 1, Pockets, PackLeafX(P), SY, P.B1 - PackLeafX(P), PackSortH, Over(PackLeafX(P), SY, P.B1 - PackLeafX(P), PackSortH, 102));
	const FBox2D Bin = PackBin(P);
	const float SuitW = Bin.Min.X - P.B - 8;
	Ware.Button("PackSignCoat", GX("Geyim", "Outfit", "Giyim"), P.B, FY, SuitW, PackFootH, Over(P.B, FY, SuitW, PackFootH, 103), ELook::Plain, 21, 82);
	const bool bOnBin = Over(Bin.Min.X, FY, Bin.GetSize().X, PackFootH, 104), bThrows = bPackDrag && bOnBin;
	Ware.Face(Bin.Min.X, FY, Bin.GetSize().X, PackFootH, bOnBin, bThrows ? ELook::Red : ELook::Plain);
	Ware.Sign(bThrows || (!bFree && PackTrash == PackMenu) ? "PackSignBinOpen" : "PackSignBin", (Bin.Min.X + Bin.Max.X) / 2, FY + PackFootH / 2, 94);

	if (bPackDrag)
	{
		Icon(H, PackDrag, MouseX, MouseY, 96, K);
		const FString Many = FString::Printf(TEXT(": %d"), FMath::Min(PackLot, C->Inventory->CountOf(PackDrag)));
		if (bThrows) Ware.Tip(GX("Zibil qabına", "To the bin", "Çöpe") + Many, MouseX - 60, MouseY - 110);
		else if (MouseX < P.L || MouseX > P.L + P.Wd || MouseY < P.T || MouseY > P.T + P.H) Ware.Tip(GX("Yerə at", "Drop", "Yere bırak") + Many, MouseX, MouseY + 20);
	}
	else if (!Pointed.IsEmpty()) Ware.Tip(Pointed, MouseX, MouseY);
	else if (bOnBin) Ware.Tip(GX("Zibil qabı", "Bin", "Çöp kutusu"), MouseX, MouseY - 70);
	DrawPackMenu(Ware);
	if (Hover != HoverCell && Hover >= 0) C->Sound(C->UiMove, .22f);
	HoverCell = Hover;
	DrawToast(H, K);
}
#undef GX
