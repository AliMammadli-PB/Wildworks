#include "GenesisSession.h"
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
	// In 1080-high units. Left column ends at A, the middle one at B.
	struct FLay { float L, T, Wd, H, A, B, Pitch; };
	FLay Lay(float W)
	{
		FLay R; R.Wd = FMath::Min(1700.f, W - 60); R.L = (W - R.Wd) / 2; R.T = 110; R.H = 860;
		R.A = R.L + R.Wd * .28f; R.B = R.L + R.Wd * .64f; R.Pitch = (R.L + R.Wd - R.B - 40) / 4;
		return R;
	}
	float Cell(const FLay& P){return (P.A-P.L-40)/3;}
	// The chosen thing of the pack: how many, take in hand, put down, destroy. From the window's top.
	constexpr float PackMuchY=506, PackHoldY=566, PackDropY=644, PackTrashY=752, PackRowH=68;
}
TArray<int32> UGenesisSession::CraftList()
{
	TArray<int32> Out;
	// Each place has its own list, and every recipe stands in one of them.
	for (int32 I : Recipes) if (S->Catalog->Entries[I].Requires == CraftAt && (!OnlyCan || CanMake(S->Catalog->Entries[I]))) Out.Add(I);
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
// While he stands before the open list, what is done comes straight into his hands.
void UGenesisSession::KilnTick()
{
	if (!C->bPack || CraftAt != "Kiln") return;
	auto* Oven = KilnHere();
	if (!Oven || Oven->Output.IsEmpty() || RoomFor(Oven->Output[0].Item) <= 0) return;
	const FName Done = Oven->Output[0].Item;
	Unload(Oven->Output);
	Self(*(TEXT("make.") + Done.ToString()));
	Feedback(TEXT("+   ") + Name(Done));
	C->Sound(C->ForgeSounds, .8f);
}
int32 UGenesisSession::CraftTop(int32 Count) const { return Count <= 12 ? 0 : FMath::Clamp(Craft / 12, 0, (Count - 1) / 12) * 12; } // twelve cells to a page
FVector2D UGenesisSession::SlotAt(int32 I) const
{
	const FLay P = Lay(ViewW);
	return FVector2D(P.B + 20 + P.Pitch * (I % 4 + .5f), P.T + 190 + 160 * (I / 4));
}
FVector2D UGenesisSession::ShowAt() const { const FLay P = Lay(ViewW); return FVector2D((P.A + P.B) / 2, P.T + 245); }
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
		CanMake(D, true);
		for (const FWWStack& T : D.Cost) WWStacks::Add(Oven->Input, T.Item, T.Count);
		C->Sound(C->PickSounds, .7f);
		Action = ActionLength = .2f; Pending = "Craft";
		return;
	}
	if (!CanMake(D, true)) { Self("missing"); Feedback(WhyNot(D)); C->Sound(C->UiBack, .5f); return; }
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
	if (Key == 11 || Key == 12)
	{
		if (List.Num()) Craft = (FMath::Clamp(Craft, 0, List.Num() - 1) + (Key == 12 ? 1 : List.Num() - 1)) % List.Num();
		Selected = -1; C->Sound(C->UiMove, .4f);
	}
	else if (Key == 3) { OnlyCan = !OnlyCan; Selected=-1; Craft = 0; C->Sound(C->UiMove, .4f); }
	else if (Key == 9) { if (List.IsValidIndex(Craft)) Make(S->Catalog->Entries[List[Craft]]); }
	else return false;
	return true;
}
UTexture2D* UGenesisSession::Pictured(FName Item) // a picture made from its model, if there is one
{
 if(!Icons.Contains(Item))Icons.Add(Item,LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/UI/Icon_%s.Icon_%s"),*Item.ToString(),*Item.ToString()),nullptr,LOAD_NoWarn|LOAD_Quiet));
 return Icons.FindRef(Item).Get();
}
void UGenesisSession::Icon(AWWHUD& H,FName Item,float X,float Y,float Size,float K)
{
 if(Item=="Belt2"||Item=="Belt3"){Icon(H,"Belt",X,Y,Size,K);H.Text(Item=="Belt2"?TEXT("II"):TEXT("III"),X+Size*.22f,Y+FMath::Min(Size*.1f,Size*.5f-20),GXC::Copper,.9f);return;}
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
	const FLay P = Lay(W);
	const TArray<int32> List = CraftList();
	if (X < P.L || X > P.L + P.Wd || Y < P.T || Y > P.T + P.H) { Command(16); return; } // a click outside closes it
	if(Y<P.T+70&&X>P.L+P.Wd-74){Command(16);return;}
 if(X>P.B&&Y>P.T+P.H-62){Command(4);return;}
 if (X < P.A)
	{
		if (Y > P.T + 90 && Y < P.T + 146) { CraftKey(3); return; }
		const float DX=X-P.L-20,DY=Y-P.T-168,D=Cell(P);
  if(DX>=0&&DX<3*D&&DY>=0&&DY<4*D){
   const int I=CraftTop(List.Num())+int(DY/D)*3+int(DX/D);
   if(List.IsValidIndex(I)){Craft=I;Selected=-1;C->Sound(C->UiMove,.4f);}
  }
  else if(DY>=4*D+4&&DY<4*D+60&&List.Num()>12){Craft=FGXWare::Turned(Craft/12,(List.Num()+11)/12,X,P.L+20,P.A-P.L-47)*12;Selected=-1;C->Sound(C->UiMove,.4f);}
 }
	else if (X < P.B)
	{
		if(Selected>=0&&X>P.A+34&&X<P.B-34){
   if(Y>P.T+PackMuchY&&Y<P.T+PackMuchY+46){PackMuch=FMath::Clamp(int32((X-P.A-34)/((P.B-P.A-68)/4)),0,3);PackTrash=NAME_None;C->Sound(C->UiMove,.4f);}
   else if(Y>P.T+PackHoldY&&Y<P.T+PackHoldY+PackRowH){PackTrash=NAME_None;HoldRow((X-P.A-34)/(P.B-P.A-68));}
   else if(Y>P.T+PackDropY&&Y<P.T+PackDropY+PackRowH)Command(5);
   else if(Y>P.T+PackTrashY&&Y<P.T+PackTrashY+PackRowH)TrashItem();
   else PackTrash=NAME_None;
   return;
  }
  if (Y > P.T + P.H - 130 && Y < P.T + P.H - 50 && List.IsValidIndex(Craft) && Selected < 0) Make(S->Catalog->Entries[List[Craft]]);
	}
	else
	{
		const auto& Bag = C->Inventory->GetStacks();
  if(Y>=P.T+680&&Y<P.T+744&&X>P.B+20&&X<P.L+P.Wd-20)
  {
   if(X<(P.B+P.L+P.Wd)/2)
   {
    if(!C->HasAuthority())return;
    auto Sorted=Bag;
    Sorted.StableSort([](const FWWStack& A,const FWWStack& B){return A.Count>B.Count;});
    C->Inventory->SetStacks(Sorted);
    Selected=-1; BagPage=0;
   }
   else {BagPage=FGXWare::Turned(BagPage,(Bag.Num()+11)/12,X,(P.B+P.L+P.Wd)/2,(P.L+P.Wd-P.B)/2-20);Selected=-1;C->Sound(C->UiMove,.4f);}
   return;
  }
  for (int32 I = 0; I < 12; I++)
		{
			const FVector2D At = SlotAt(I);
			if (FMath::Abs(X - At.X) < P.Pitch / 2 - 6 && FMath::Abs(Y - At.Y) < 70)
			{
				const int32 N = BagPage * 12 + I;
				Spin = 0; PackTrash = NAME_None;
				if (!Bag.IsValidIndex(N)) { Selected = -1; return; }
				bPackWas = Selected == N; Selected = N; // a click on the chosen one lets it go, once the button is up: PackTick
				PackDrag = Bag[N].Item; PackFrom = FVector2D(X, Y); bPackDrag = false; PackFlip = 0;
				return;
			}
		}
		Selected = -1;
	}
}
int32 UGenesisSession::PackAmount() const
{
	const auto& Bag = C->Inventory->GetStacks();
	const int32 All = Bag.IsValidIndex(Selected) ? Bag[Selected].Count : 0;
	return PackMuch == 0 ? FMath::Min(1, All) : PackMuch == 1 ? FMath::Min(10, All) : PackMuch == 2 ? (All + 1) / 2 : All;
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
// What is destroyed does not come back: the first click only asks.
void UGenesisSession::TrashItem()
{
	const auto& Bag = C->Inventory->GetStacks();
	if (!Bag.IsValidIndex(Selected)) return;
	const FName Item = Bag[Selected].Item;
	if (PackTrash != Item) { PackTrash = Item; C->Sound(C->UiMove, .5f); return; }
	const int32 N = PackAmount();
	PackTrash = NAME_None;
	if (N <= 0 || !C->Inventory->Add(Item, -N)) return;
	if (C->Inventory->CountOf(Item) <= 0) { if (S->Held == Item) S->Held = NAME_None; Selected = -1; }
	Feedback(FString::Printf(TEXT("-%d   %s"), N, *Name(Item)));
	C->Sound(C->UiBack, .6f);
}
// Every frame while the window is open: the button is still down, or it has just come up over something.
void UGenesisSession::PackTick(APlayerController* PC)
{
	if (ChestOpen) { ChestTick(PC); return; }
	if (PackDrag.IsNone()) return;
	const auto& Bag = C->Inventory->GetStacks();
	const int32 From = Bag.IndexOfByPredicate([&](const FWWStack& T) { return T.Item == PackDrag; });
	float X = 0, Y = 0; int32 VW = 0, VH = 0; PC->GetViewportSize(VW, VH);
	if (!C->bPack || ShowSuit || From < 0 || !VH || !PC->GetMousePosition(X, Y)) { PackDrag = NAME_None; bPackDrag = false; return; }
	X *= 1080.f / VH; Y *= 1080.f / VH;
	const FLay P = Lay(VW * 1080.f / VH);
	const bool bPages = X > (P.B + P.L + P.Wd) / 2 && X < P.L + P.Wd - 20 && Y >= P.T + 680 && Y < P.T + 744;
	if (PC->IsInputKeyDown(EKeys::LeftMouseButton))
	{
		if (!bPackDrag && FVector2D::DistSquared(FVector2D(X, Y), PackFrom) > 14 * 14) bPackDrag = true;
		// Held over the page button it turns the page.
		const double Clock = C->GetWorld()->GetRealTimeSeconds();
		if (!bPackDrag || !bPages) PackFlip = 0;
		else if (PackFlip == 0) PackFlip = Clock;
		else if (Clock - PackFlip > .6) { PackFlip = Clock; BagPage = FGXWare::Turned(BagPage, (Bag.Num() + 11) / 12, X, (P.B + P.L + P.Wd) / 2, (P.L + P.Wd - P.B) / 2 - 20); C->Sound(C->UiMove, .4f); }
		return;
	}
	const bool bMoved = bPackDrag;
	PackDrag = NAME_None; bPackDrag = false;
	if (!bMoved) { if (bPackWas) Selected = -1; return; }
	Selected = From;
	if (X < P.L || X > P.L + P.Wd || Y < P.T || Y > P.T + P.H) { DropItem(MAX_int32); return; }
	if (X > P.A + 34 && X < P.B - 34)
	{
		if (Y > P.T + PackHoldY && Y < P.T + PackHoldY + PackRowH) { if (MealOf(Bag[From].Item)) PackMuch = 3; PackTrash = NAME_None; HoldRow((X - P.A - 34) / (P.B - P.A - 68)); }
		else if (Y > P.T + PackDropY && Y < P.T + PackDropY + PackRowH) DropItem(MAX_int32);
		else if (Y > P.T + PackTrashY && Y < P.T + PackTrashY + PackRowH) { PackMuch = 3; PackTrash = NAME_None; TrashItem(); }
		return;
	}
	for (int32 I = 0; I < 12; I++)
		if (const FVector2D At = SlotAt(I); FMath::Abs(X - At.X) < P.Pitch / 2 && FMath::Abs(Y - At.Y) < 80)
		{
			MovePack(From, BagPage * 12 + I);
			C->Sound(C->UiSelect, .4f);
			return;
		}
}
void UGenesisSession::DrawCraft(AWWHUD& H, float W, float K)
{
	using namespace GXC;
	ViewW = W;
	float MouseX = -1, MouseY = -1;
	if (auto* PC = Cast<APlayerController>(C->GetController()); PC && PC->GetMousePosition(MouseX, MouseY)) { MouseX /= K; MouseY /= K; }
	int32 Hover = -1;
	auto Over = [&](float X, float Y, float Width, float Height, int32 Id)
	{
		if (MouseX < X || MouseX >= X + Width || MouseY < Y || MouseY >= Y + Height) return false;
		Hover = Id; return true;
	};
	const float Clock = C->GetWorld()->GetRealTimeSeconds();
	const FLay P = Lay(W);
	FGXWare Ware(H, W, K);
	auto& Brush = Ware.P;
	const TArray<int32> List = CraftList();
	Craft = FMath::Clamp(Craft, 0, FMath::Max(0, List.Num() - 1));
	bOnMake = false;
	const auto& Bag = C->Inventory->GetStacks();
	const float End = P.L + P.Wd, LX = P.L + 20, LW = P.A - P.L - 47, MX = P.A + 34, MW = P.B - P.A - 68, RX = P.B + 26, RW = End - P.B - 52;
	Brush.Box(P.L, P.T, P.Wd, P.H, Panel);
	Brush.Box(P.L + 20, P.T + 70, P.Wd - 40, 1, Dim);
	for (const float X : { P.A, P.B }) Brush.Box(X, P.T + 90, 1, P.H - 110, Dim);
	Ware.Cross(End - 38, P.T + 36, Over(End - 74, P.T, 74, 70, 105));
	// On the left what can be made here.
	Ware.Heading(CraftAt == "Bench" ? GX("İş masası", "Workbench", "Tezgah") : CraftAt == "Kiln" ? GX("Odun sobası", "Kiln", "Ocak") : GX("Əllə düzəlt", "Made by hand", "Elle yap"), LX, P.T + 36, LW);
	Ware.Cell(LX, P.T + 90, LW, 56, Over(LX, P.T + 90, LW, 56, 107), OnlyCan);
	Brush.Squeeze(GX("Yalnız düzəldə bildiklərim", "Only what I can make", "Yalnız yapabildiklerim"), LX + 18, P.T + 118, 20, LW - 70, OnlyCan ? Text : Mist);
	Ware.Tick(LX + LW - 16, P.T + 118, OnlyCan);
	const int32 Top = CraftTop(List.Num());
	const float Each = Cell(P);
	if (List.Num() > 12) { const float Y = P.T + 172 + 4 * Each; Ware.Leaf(Top / 12 + 1, (List.Num() + 11) / 12, LX, Y, LW, 52, Over(LX, Y, LW, 52, 106)); }
	for (int32 I = 0; I + Top < List.Num() && I < 12; I++)
	{
		const auto& D = S->Catalog->Entries[List[I + Top]];
		const float X = LX + (I % 3) * Each, Y = P.T + 168 + (I / 3) * Each;
		const bool Focused = Over(X, Y, Each - 7, Each - 7, I);
		Ware.Cell(X, Y, Each - 7, Each - 7, Focused, I + Top == Craft && Selected < 0);
		Icon(H, D.Item, X + Each * .48f, Y + Each * .46f, Each * (Focused ? .77f : .71f), K);
		if (CanMake(D)) Brush.Box(X + 12, Y + Each - 14, Each - 31, 3, Green);
		else Brush.Box(X + 4, Y, Each - 11, Each - 7, Hex(0x0B1114, .5f)); // what cannot be made yet stands back
	}
	if (List.IsEmpty())
	{
		const FString Says = OnlyCan ? GX("Hələlik heç nəyə material çatmır", "There is not enough for anything yet", "Şimdilik hiçbir şeye malzeme yetmiyor")
			: CraftAt == "Kiln" ? GX("Filiz tapanda burada əriyəcək", "Ore will be smelted here", "Cevher burada eritilecek") : GX("Hələ heç nə", "Nothing yet", "Henüz bir şey yok");
		float Y = P.T + 196;
		for (const FString& One : Brush.Lines(Says, 20, LW - 20)) { Brush.Write(One, LX, Y, 20, Mist); Y += 28; }
	}
	if (const auto* Oven = CraftAt == "Kiln" ? KilnHere() : nullptr; Oven && List.Num() <= 12)
	{
		const int32 In = S->InKiln(*Oven);
		Brush.Write(GX("Sobada:", "In the kiln:", "Ocakta:"), LX, P.T + 772, 18, Mist);
		Brush.Write(FString::Printf(TEXT("%d / %d"), In, UGenesisSave::SmeltMost), LX + LW, P.T + 772, 18, In ? Text : Mist, nullptr, 2);
		if (In)
		{
			Brush.Squeeze(Name(Oven->Recipe), LX, P.T + 798, 18, LW, Mist);
			Brush.Box(LX, P.T + 818, LW, 4, Dim); Brush.Box(LX, P.T + 818, LW * FMath::Min(1.f, Oven->Progress / UGenesisSave::SmeltSeconds), 4, Copper);
		}
	}
	// Whoever looks for a plate in the pack finds out here where it is made.
	if (CraftAt.IsNone() && List.Num() <= 12)
	{
		float Y = P.T + 772;
		for (const FName At : { FName("Bench"), FName("Kiln") })
			if (const FString What = MadeAt(At); !What.IsEmpty())
			{
				const bool bHas = S->Units.ContainsByPredicate([&](const FGXUnit& U) { return U.Kind == At; });
				const float Used = Brush.Cap(WWKeyName(WWKey(bHas ? "Take" : "Build")), LX, Y + 10, false, 28) + 12;
				Brush.Squeeze(bHas ? Name(At) : GX("Əvvəl qur:   ", "First build:   ", "Önce kur:   ") + Name(At), LX + Used, Y, 18, LW - Used, Text);
				Brush.Squeeze(What, LX + Used, Y + 22, 18, LW - Used, Mist);
				Y += 50;
			}
	}
	// The middle: the chosen recipe, or the pack item that was clicked.
	if (Bag.IsValidIndex(Selected))
	{
		const FName Item = Bag[Selected].Item;
		Ware.Heading(Name(Item), MX, P.T + 36, MW);
		Icon(H, Item, (P.A + P.B) / 2, P.T + 250, FMath::Min(290.f, MW), K);
		Brush.Write(FString::Printf(TEXT("%d / %d"), Bag[Selected].Count, ItemMost), MX, P.T + 474, 20, Text);
		if (Bag[Selected].Count >= ItemMost && !bEndless) Brush.Write(GX("dolu", "full", "dolu"), MX + Brush.Long(FString::Printf(TEXT("%d / %d"), Bag[Selected].Count, ItemMost), 20) + 14, P.T + 474, 20, Copper);
		// How many the two buttons below take.
		const FString Often[] = { TEXT("1"), TEXT("10"), GX("Yarısı", "Half", "Yarısı"), GX("Hamısı", "All", "Hepsi") };
		for (int32 I = 0; I < 4; I++)
		{
			const float X = MX + I * MW / 4;
			Ware.Cell(X, P.T + PackMuchY, MW / 4 - 6, 46, Over(X, P.T + PackMuchY, MW / 4 - 6, 46, 110 + I), PackMuch == I);
			Brush.Squeeze(Often[I], X + MW / 8 - 1, P.T + PackMuchY + 23, 20, MW / 4 - 24, PackMuch == I ? Text : Mist, nullptr, 1);
		}
		const FString Count = FString::Printf(TEXT("   ×%d"), bPackDrag ? Bag[Selected].Count : PackAmount());
		auto Part = [&](float X, float Wide, float Y, const FString& Says, int32 Id, bool bMain = false, const FLinearColor& Tint = GXC::Text)
		{
			Ware.Button(Says, X, P.T + Y, Wide, PackRowH, Over(X, P.T + Y, Wide, PackRowH, Id), bMain, FString(), Tint);
		};
		if (Item == "Axe" || Item == "Pick") Part(MX, MW, PackHoldY, GX("Ələ götür", "Take in hand", "Eline al"), 114, true);
		else if (const FGXMeal* Dish1 = MealOf(Item))
		{
			// What it does for him, and the buttons: eat it, or put it on the fire while it is raw.
			const bool bRaw = Dish1->Health < 0;
			Brush.Write(GX("Aclıq", "Hunger", "Açlık") + FString::Printf(TEXT("  +%.0f"), Dish1->Food) + (Dish1->Health == 0 ? FString() : TEXT("     ") + GX("Can", "Health", "Can") + FString::Printf(TEXT("  %+.0f"), Dish1->Health)), MX + MW, P.T + 474, 20, bRaw ? Red : Green, nullptr, 2);
			if (!bRaw) Part(MX, MW, PackHoldY, GX("Ye", "Eat", "Ye") + Count, 114, true);
			else
			{
				const bool bFire = FireHere() != nullptr;
				Part(MX, MW / 2 - 3, PackHoldY, GX("Ye", "Eat", "Ye"), 114);
				Part(MX + MW / 2 + 3, MW / 2 - 3, PackHoldY, GX("Qızart", "Roast", "Kızart") + Count, 117, bFire, Mist);
			}
		}
		Part(MX, MW, PackDropY, GX("Yerə at", "Drop", "Yere bırak") + Count, 115);
		const bool bAsked = PackTrash == Item;
		Part(MX, MW, PackTrashY, (bAsked ? GX("Əminsən? Bir də bas", "Sure? Click again", "Emin misin? Tekrar bas") : GX("Sil", "Destroy", "Yok et")) + Count, 116, false, Red);
	}
	else if (List.IsValidIndex(Craft))
	{
		const FGenesisDef& D = S->Catalog->Entries[List[Craft]];
		const bool OK = CanMake(D), Busy = Pending == "Craft" && Action > 0;
		const float Phase = Busy ? 1 - Action / ActionLength : 0;
		Ware.Heading(Name(D.Item), MX, P.T + 36, MW);
		Icon(H, D.Item, (P.A + P.B) / 2, P.T + 270 + 4 * FMath::Sin(Clock * 2), FMath::Min(280.f + 16 * FMath::Sin(Phase * PI), MW), K);
		const float Pitch = FMath::Min(164.f, MW / FMath::Max(1, D.Cost.Num()));
		float X = MX + MW / 2 - Pitch * (D.Cost.Num() - 1) * .5f;
		for (const FWWStack& T : D.Cost)
		{
			const int32 Have = Has(T.Item);
			const FLinearColor& Tint = Have >= T.Count ? Green : Red;
			Brush.Box(X - Pitch / 2 + 5, P.T + 505, Pitch - 10, 190, Hair);
			Brush.Box(X - Pitch / 2 + 5, P.T + 692, Pitch - 10, 3, Tint);
			Icon(H, T.Item, X, P.T + 570, FMath::Min(Pitch - 28, 106.f), K);
			Brush.Squeeze(Name(T.Item), X, P.T + 640, 18, Pitch - 22, Mist, nullptr, 1);
			Brush.Write(FString::Printf(TEXT("%d / %d"), Have, T.Count), X, P.T + 668, 22, Tint, TEXT("SemiBold"), 1);
			X += Pitch;
		}
		Brush.Squeeze(Sources(), MX, P.T + 713, 18, MW, Mist);
		const float BY = P.T + P.H - 130;
		bOnMake = Over(MX, BY, MW, 80, 100);
		if (Busy) { Brush.Box(MX, BY, MW, 80, Dim); Brush.Box(MX, BY, MW * Phase, 80, Copper); Brush.Write(MakeLeft > 0 ? FString::Printf(TEXT("+%d"), MakeLeft) : FString(), MX + MW / 2, BY + 40, 26, Text, TEXT("SemiBold"), 1); }
		else
		{
			Brush.Box(MX, BY, MW, 80, OK ? (bOnMake ? Hex(0xFFA25E) : Copper) : Dim);
			Brush.Write(GX("Düzəlt", "Make", "Yap"), MX + MW / 2, BY + 40, 28, OK ? OnEmber : Mist, TEXT("SemiBold"), 1);
		}
		if (!OK && !Busy) Brush.Squeeze(WhyNot(D), MX, BY + 100, 18, MW, Red); // it says in words what it waits for
		else if (OK) Brush.Squeeze(GX("Çox düzəltmək üçün basılı saxla", "Hold to make more", "Çok yapmak için basılı tut"), MX, BY + 100, 18, MW, Mist);
	}
	// The pack: a cell and a count for each thing.
	const int32 Pockets = FMath::Max(1, (Bag.Num() + 11) / 12);
	BagPage = FMath::Clamp(BagPage, 0, Pockets - 1);
	Ware.Heading(GX("Çanta", "Pack", "Çanta"), RX, P.T + 36, RW - 80);
	Brush.Write(FString::Printf(TEXT("%d / %d"), Carried(), PackRoom()), RX, P.T + 102, 20, bEndless || Carried() < PackRoom() ? Mist : Red);
	for (int32 I = 0; I < 12; I++)
	{
		const FVector2D At = SlotAt(I);
		const int32 N = BagPage * 12 + I;
		const float CW = P.Pitch - 12, X = At.X - CW / 2, Y = At.Y - 62;
		const bool bHeld = Bag.IsValidIndex(N), bHere = bPackDrag && FMath::Abs(MouseX - At.X) < P.Pitch / 2 && FMath::Abs(MouseY - At.Y) < 80;
		Ware.Cell(X, Y, CW, 148, (bHeld && Over(X, Y, CW, 132, 30 + I)) || bHere, N == Selected);
		if (!bHeld) continue;
		Icon(H, Bag[N].Item, At.X, At.Y + 4, FMath::Min(CW - 14, 112.f), K);
		Ware.Count(FString::FromInt(Bag[N].Count), X + CW, Y + 148, Bag[N].Count >= ItemMost && !bEndless ? Copper : Text);
	}
	const float Half1 = RW / 2;
	Ware.Button(GX("Sırala", "Sort", "Sırala"), RX, P.T + 680, Half1 - 3, 64, Over(RX, P.T + 680, Half1 - 3, 64, 118));
	Ware.Leaf(BagPage + 1, Pockets, RX + Half1 + 3, P.T + 680, Half1 - 3, 64, Over(RX + Half1 + 3, P.T + 680, Half1 - 3, 64, 119));
	Ware.Button(GX("Geyim", "Suit", "Giysi"), RX, P.T + P.H - 62, RW, 46, Over(RX, P.T + P.H - 62, RW, 46, 120));
	if (bPackDrag)
	{
		Icon(H, PackDrag, MouseX, MouseY, 96, K);
		if (MouseX < P.L || MouseX > End || MouseY < P.T || MouseY > P.T + P.H) Brush.Write(GX("Yerə at", "Drop", "Yere bırak"), MouseX + 52, MouseY + 30, 20, Text);
	}
	if (Hover != HoverCell && Hover >= 0) C->Sound(C->UiMove, .22f);
	HoverCell = Hover;
	DrawToast(H, K);
}
#undef GX
