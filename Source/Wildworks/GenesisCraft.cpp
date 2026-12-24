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
	// A cell of the pack as it is drawn. The mouse uses the same borders.
	FBox2D PackCell(const FLay& P, int32 I)
	{
		const float X = P.B + 26 + P.Pitch * (I % 4), Y = P.T + 128 + 160 * (I / 4);
		return FBox2D(FVector2D(X, Y), FVector2D(X + P.Pitch - 12, Y + 148));
	}
	bool InCell(const FBox2D& B, float X, float Y, float Round = 0) { return X >= B.Min.X - Round && X < B.Max.X + Round && Y >= B.Min.Y - Round && Y < B.Max.Y + Round; }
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
			if (InCell(PackCell(P, I), X, Y))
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
		if (InCell(PackCell(P, I), X, Y, 6)) // let go between two cells it still lies down in one
		{
			MovePack(From, BagPage * 12 + I);
			C->Sound(C->UiSelect, .4f);
			return;
		}
}
void UGenesisSession::DrawCraft(AWWHUD& H, float W, float K)
{
	ViewW = W;
 float MouseX=-1,MouseY=-1;
 if(auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->GetMousePosition(MouseX,MouseY)){MouseX/=K;MouseY/=K;}
 int32 Hover=-1;
 auto Over=[&](float X,float Y,float Width,float Height,int Id){
  if(MouseX<X||MouseX>=X+Width||MouseY<Y||MouseY>=Y+Height)return false;
  Hover=Id;return true;
 };
 const float Clock=C->GetWorld()->GetRealTimeSeconds();
	using namespace GXC;
	auto Box = [&](float X, float Y, float Width, float Height, FLinearColor Color) { H.DrawRect(Color, X * K, Y * K, Width * K, Height * K); };
	auto Frame = [&](float X, float Y, float Width, float Height, FLinearColor Color) { Box(X, Y, Width, 2, Color); Box(X, Y + Height - 2, Width, 2, Color); Box(X, Y, 2, Height, Color); Box(X + Width - 2, Y, 2, Height, Color); };
	auto Print = [&](const FString& V, float X, float Y, FLinearColor Color, float Size = 1.f) { H.Text(V, X, Y, Color, Size); };
	const FLay P = Lay(W);
	FGXWare Ware(H, W, K);
	const TArray<int32> List = CraftList();
	Craft = FMath::Clamp(Craft, 0, FMath::Max(0, List.Num() - 1));
	bOnMake = false;
	const auto& Bag = C->Inventory->GetStacks();
	Box(P.L,P.T,P.Wd,P.H,Ink); Box(P.A+2,P.T+73,P.B-P.A-4,347,Soft);
	Box(P.L, P.T, P.Wd, 70, Ink); Box(P.L, P.T + 70, P.Wd, 3, Copper);
 auto Symbol=[&](int I,float X,float Y,float D){
  if(CraftActions)H.DrawTexture(CraftActions,(X-D/2)*K,(Y-D/2)*K,D*K,D*K,(I%4)*.25f,(I/4)*.25f,.25f,.25f);
 };
 Symbol(0,P.L+40,P.T+35,56);
 Print(CraftAt=="Bench"?GX("İş masası: hissələr","Workbench: parts","Tezgah: parçalar"):CraftAt=="Kiln"?GX("Odun sobası: əritmə","Kiln: smelting","Ocak: eritme"):GX("Əllə düzəlt","Made by hand","Elle yap"),P.L+80,P.T+22,Text,1.02f);
 Symbol(1,(P.A+P.B)/2,P.T+35,60);
 Symbol(2,(P.B+P.L+P.Wd)/2,P.T+35,60);
 Symbol(3,P.L+P.Wd-38,P.T+35,Over(P.L+P.Wd-74,P.T,74,70,105)?50:40);
	Box(P.L, P.T + 73, P.A - P.L, P.H - 73, Ink);
	Frame(P.L, P.T, P.Wd, P.H, Line); Box(P.A, P.T + 73, 2, P.H - 73, Line); Box(P.B, P.T + 73, 2, P.H - 73, Line);
 Box(P.L+20,P.T+90,P.A-P.L-47,56,OnlyCan?Hot:Soft);
 Symbol(4,P.L+50,P.T+118,48);
 Ware.P.Squeeze(GX("Yalnız indi düzələnlər","Only what can be made","Yalnız yapılabilenler"),P.L+84,P.T+118,19,P.A-P.L-170,OnlyCan?Green:Text);
 Symbol(12,P.A-54,P.T+118,OnlyCan?45:28);
 if(OnlyCan)Frame(P.L+20,P.T+90,P.A-P.L-47,56,Green);
	const int Top=CraftTop(List.Num());
 if(List.Num()>12)
 {
  const float Y=P.T+172+4*Cell(P);
  const bool Lit=Over(P.L+20,Y,P.A-P.L-47,52,106);
  Box(P.L+20,Y,P.A-P.L-47,52,Lit?Line:Soft);
  const int Leaves=(List.Num()+11)/12,Leaf1=Top/12;
  Print(TEXT("<"),P.L+38,Y+15,Leaf1>0?Text:Line,.96f);Print(TEXT(">"),P.A-52,Y+15,Leaf1<Leaves-1?Text:Line,.96f);
  Print(FString::Printf(TEXT("%d / %d"),Leaf1+1,Leaves),(P.L+P.A)/2-32,Y+15,Lit?Copper:Text,.96f);
 }
 for(int I=0;I+Top<List.Num()&&I<12;I++)
 {
  const auto& D=S->Catalog->Entries[List[I+Top]];
  const float Size=Cell(P), X=P.L+20+(I%3)*Size,Y=P.T+168+(I/3)*Size;
  const bool Active=I+Top==Craft&&Selected<0;
  const bool Focused=Over(X,Y,Size-7,Size-7,I);
  Box(X,Y,Size-7,Size-7,Active?Hot:Focused?Line:Soft);
  Frame(X,Y,Size-7,Size-7,Active||Focused?Copper:Line);
  Icon(H,D.Item,X+Size*.47f,Y+Size*.385f,Size*(Focused?.68f:.62f),K);
  if(CanMake(D))Box(X+8,Y+Size-15,Size-23,3,Green);
  else Box(X+2,Y+2,Size-11,Size-11,Hex(0x18242A,.5f)); // what cannot be made yet stands back
  Ware.P.Squeeze(Name(D.Item),X+(Size-7)/2,Y+Size-31,17,Size-19,Active?Copper:CanMake(D)?Text:Muted,nullptr,1);
 }
 if(List.IsEmpty())Symbol(11,(P.L+P.A)/2,P.T+290,98);
 if(List.IsEmpty()&&!OnlyCan)Print(CraftAt=="Kiln"?GX("Filiz tapanda burada əriyəcək","Ore will be smelted here","Cevher burada eritilecek"):GX("Hələ heç nə","Nothing yet","Henüz bir şey yok"),P.L+28,P.T+372,Muted,.86f);
 // Whoever looks for a plate in the pack finds out here where it is made.
 if(CraftAt.IsNone()&&List.Num()<=12)
 {
  float Y=P.T+764;
  for(const FName At:{FName("Bench"),FName("Kiln")})
   if(const FString What=MadeAt(At);!What.IsEmpty())
   {
    const bool bHas=S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind==At;});
    Print(bHas?Name(At)+TEXT("   E:"):GX("Əvvəl B ilə qur:   ","First build with B:   ","Önce B ile kur:   ")+Name(At),P.L+22,Y,bHas?Copper:Muted,.78f);
    Print(What,P.L+22,Y+19,Muted,.78f);
    Y+=46;
   }
 }
	// The middle: the chosen recipe, or the pack item that was clicked.
	const float MX = P.A + 34, MW = P.B - P.A - 68;
	Frame(P.A + 30, P.T + 100, P.B - P.A - 60, 300, Line);
	if (Bag.IsValidIndex(Selected))
	{
		Box(P.A + 2, P.T + 420, P.B - P.A - 2, P.H - 420, Ink);
		Icon(H,Bag[Selected].Item,(P.A+P.B)/2,P.T+250,FMath::Min(258.f,MW),K);
		const FName Item = Bag[Selected].Item;
		Print(Name(Item), MX, P.T + 432, Text, 1.04f);
		Print(FString::Printf(TEXT("%d / %d"), Bag[Selected].Count, ItemMost), MX, P.T + 464, Copper, 1.05f);
		if (Bag[Selected].Count >= ItemMost && !bEndless) Print(GX("dolu", "full", "dolu"), MX + 112, P.T + 464, Copper, 1.05f);
		// How many the two buttons below take.
		const FString Often[] = { TEXT("1"), TEXT("10"), GX("Yarısı", "Half", "Yarısı"), GX("Hamısı", "All", "Hepsi") };
		for (int32 I = 0; I < 4; I++)
		{
			const float X = MX + I * MW / 4;
			const bool Lit = Over(X, P.T + PackMuchY, MW / 4 - 6, 46, 110 + I);
			Box(X, P.T + PackMuchY, MW / 4 - 6, 46, PackMuch == I ? Hot : Lit ? Line : Soft);
			Frame(X, P.T + PackMuchY, MW / 4 - 6, 46, PackMuch == I ? Copper : Line);
			Print(Often[I], X + 12, P.T + PackMuchY + 13, PackMuch == I ? Copper : Text, .9f);
		}
		auto Part = [&](float X, float Wide, float Y, int32 Sign, const FString& Says, FLinearColor Color, int32 Id)
		{
			const bool Lit = Over(X, P.T + Y, Wide, PackRowH, Id);
			Box(X, P.T + Y, Wide, PackRowH, Lit ? Line : Soft); Frame(X, P.T + Y, Wide, PackRowH, Lit ? Color : Line);
			Symbol(Sign, X + 40, P.T + Y + PackRowH / 2, 54);
			Print(Says, X + 82, P.T + Y + 23, Color, .96f);
		};
		auto Row = [&](float Y, int32 Sign, const FString& Says, FLinearColor Color, int32 Id) { Part(MX, MW, Y, Sign, Says, Color, Id); };
		const FString Count = FString::Printf(TEXT("   ×%d"), bPackDrag ? Bag[Selected].Count : PackAmount());
		if (Item == "Axe" || Item == "Pick") Row(PackHoldY, 8, GX("Ələ götür", "Take in hand", "Eline al"), Text, 114);
		else if (const FGXMeal* Dish1 = MealOf(Item))
		{
			// What it does for him, and the buttons: eat it, or put it on the fire while it is raw.
			const bool bRaw = Dish1->Health < 0;
			Print(GX("Aclıq", "Hunger", "Açlık") + FString::Printf(TEXT("  +%.0f"), Dish1->Food) + (Dish1->Health == 0 ? FString() : TEXT("     ") + GX("Can", "Health", "Can") + FString::Printf(TEXT("  %+.0f"), Dish1->Health)), MX + 132, P.T + 466, bRaw ? Red : Green, .9f);
			if (!bRaw) Row(PackHoldY, 8, GX("Ye", "Eat", "Ye") + Count, Copper, 114);
			else
			{
				Part(MX, MW / 2 - 3, PackHoldY, 8, GX("Ye", "Eat", "Ye"), Text, 114);
				Part(MX + MW / 2 + 3, MW / 2 - 3, PackHoldY, 10, GX("Qızart", "Roast", "Kızart") + Count, FireHere() ? Copper : Muted, 117);
			}
		}
		Row(PackDropY, 14, GX("Yerə at", "Drop", "Yere bırak") + Count, Text, 115);
		const bool bAsked = PackTrash == Item;
		Row(PackTrashY, 3, (bAsked ? GX("Əminsən? Bir də bas", "Sure? Click again", "Emin misin? Tekrar bas") : GX("Sil", "Destroy", "Yok et")) + Count, bAsked ? Red : Text, 116);
	}
	else if (List.IsValidIndex(Craft))
	{
		const FGenesisDef& D = S->Catalog->Entries[List[Craft]];
		const bool OK = CanMake(D);
		Box(P.A + 2, P.T + 420, P.B - P.A - 2, P.H - 420, Ink);
		const bool Busy=Pending=="Craft"&&Action>0;
  const float Phase=Busy?1-Action/ActionLength:0;
  Icon(H,D.Item,(P.A+P.B)/2,P.T+250+4*FMath::Sin(Clock*2),FMath::Min(232.f+16*FMath::Sin(Phase*PI),MW),K);
  Symbol(D.Requires.IsNone()?8:D.Requires=="Kiln"?10:9,MX+30,P.T+446,54);
  Print(Name(D.Item),MX+68,P.T+434,Text,1.04f);
  Box(MX,P.T+475,MW,3,Line);
  if(Busy)Box(MX,P.T+475,MW*Phase,4,Copper);
  const float Pitch=FMath::Min(164.f,MW/FMath::Max(1,D.Cost.Num()));
  float X=MX+MW/2-Pitch*(D.Cost.Num()-1)*.5f;
		for (const FWWStack& T : D.Cost)
		{
   const int Have=Has(T.Item);
   Box(X-Pitch/2+5,P.T+505,Pitch-10,190,Soft);
   Box(X-Pitch/2+5,P.T+691,Pitch-10,4,Have>=T.Count?Green:Red);

   Icon(H,T.Item,X,P.T+561,FMath::Min(Pitch-28,100.f),K);
   Print(FString::Printf(TEXT("%d / %d"),Have,T.Count),X-32,P.T+617,Have>=T.Count?Green:Red,1.04f);
   Ware.P.Squeeze(Name(T.Item),X,P.T+668,17,Pitch-22,Text,nullptr,1);
   X+=Pitch;
		}
		Print(Sources(),MX,P.T+703,Muted,.84f);
		const float BY=P.T+P.H-130;
  const bool Lit=Over(MX,BY,MW,80,100);
  bOnMake=Lit;
  Box(MX,BY,MW,80,Busy?Hot:OK?(Lit?Hex(0xffbc68):Copper):Soft);
  if(Busy)Box(MX,BY,MW*Phase,80,Copper);
  Frame(MX,BY,MW,80,Lit||OK?Copper:Line);
  const FString Verb=GX("Düzəlt","Make","Yap");
  const float VerbLong=Ware.P.Long(Verb,25);
  Symbol(Busy?13:OK?1:11,MX+MW/2-VerbLong/2-8,BY+40,68);
  Print(Verb,MX+MW/2-VerbLong/2+32,BY+25,OK&&!Busy?OnEmber:OK||Busy?Text:Muted,1.3f);
  if(!OK&&!Busy)Print(WhyNot(D),MX,BY+90,Red,.9f); // the lock says in words what it waits for
  else if(OK)Print(GX("Çox düzəltmək üçün basılı saxla","Hold to make more","Çok yapmak için basılı tut"),MX,BY+90,Muted,.8f);
	}
	// The pack: a frame and a count for each model.
	Box(P.B + 2, P.T + 73, P.L + P.Wd - P.B - 2, 46, Ink);
	const int32 Pockets = FMath::Max(1, (Bag.Num() + 11) / 12);
 BagPage=FMath::Clamp(BagPage,0,Pockets-1);
 const float Button=(P.L+P.Wd-P.B-40)*.5f;
 Box(P.B+20,P.T+680,Button-3,64,Soft);
 Box(P.B+23+Button,P.T+680,Button-3,64,Soft);
 Symbol(5,P.B+20+Button/2-46,P.T+712,52);
 Ware.P.Write(GX("Sırala","Sort","Sırala"),P.B+20+Button/2-10,P.T+712,20,Text);
 // On with the right half, back with the left one, which is the same picture turned round. The one that leads nowhere is faint.
 Symbol(6,P.B+20+Button*1.78f,P.T+712,52);
 if(CraftActions)H.DrawTexture(CraftActions,(P.B+20+Button*1.22f-26)*K,(P.T+712-26)*K,52*K,52*K,.75f,.25f,-.25f,.25f);
 for(const bool bOn:{false,true})if(bOn?BagPage>=Pockets-1:BagPage<=0)Box(P.B+20+Button*(bOn?1.78f:1.22f)-28,P.T+684,56,56,Hex(0x18242A,.75f));
	Ware.P.Write(FString::Printf(TEXT("%d / %d"), BagPage + 1, Pockets), P.B + 20 + Button * 1.5f, P.T + 712, 20, Text, nullptr, 1);
	Print(FString::Printf(TEXT("%s   %d / %d"), *GX("Yer", "Room", "Yer"), Carried(), PackRoom()), P.B + 22, P.T + 84, bEndless || Carried() <= PackRoom() ? Text : Red, .92f);
	FString Said;
	for (int32 I = 0; I < 12; I++)
	{
		const FVector2D At = SlotAt(I);
		const int32 N = BagPage * 12 + I;
		const float CW = P.Pitch - 12;
		const bool Lit=Bag.IsValidIndex(N)&&Over(At.X-CW/2,At.Y-62,CW,148,30+I);
  Box(At.X-CW/2,At.Y-62,CW,148,N==Selected?Hot:Lit?Line:Soft);
		Frame(At.X - CW / 2, At.Y - 62, CW, 148, N == Selected ? Copper : Line);
		if (!Bag.IsValidIndex(N)) continue;
  Icon(H,Bag[N].Item,At.X,At.Y+15,FMath::Min(CW-14,108.f),K);
  Box(At.X+CW/2-50,At.Y-60,48,28,Bag[N].Count>=ItemMost&&!bEndless?Red:Copper);
  Print(FString::FromInt(Bag[N].Count),At.X+CW/2-44,At.Y-60,OnEmber,1.04f);
  if(Lit||(N==Selected&&(Hover<30||Hover>=42)))Said=Name(Bag[N].Item)+FString::Printf(TEXT("   ×%d"),Bag[N].Count);
 }
	if (!Said.IsEmpty()) Ware.P.Squeeze(Said, P.B + 26, P.T + 638, 20, P.L + P.Wd - P.B - 52, Copper); // what the mouse is on, in words
	Box(P.B + 2, P.T + P.H - 62, P.L + P.Wd - P.B - 2, 62, Ink);
 Symbol(7,(P.B+P.L+P.Wd)/2-52,P.T+P.H-31,56);
 Ware.P.Write(GX("Geyim","Outfit","Kıyafet"),(P.B+P.L+P.Wd)/2-14,P.T+P.H-31,20,Text);
	if (bPackDrag)
	{
		for (int32 I = 0; I < 12; I++)
			if (const FBox2D B = PackCell(P, I); InCell(B, MouseX, MouseY, 6)) Frame(B.Min.X, B.Min.Y, B.GetSize().X, B.GetSize().Y, Green);
		Icon(H, PackDrag, MouseX, MouseY, 96, K);
		if (MouseX < P.L || MouseX > P.L + P.Wd || MouseY < P.T || MouseY > P.T + P.H) Print(GX("Yerə at", "Drop", "Yere bırak"), MouseX + 44, MouseY + 20, Copper, 1.f);
	}
	if(Hover!=HoverCell&&Hover>=0)C->Sound(C->UiMove,.22f);
 HoverCell=Hover;
 DrawToast(H,K);
}
#undef GX
