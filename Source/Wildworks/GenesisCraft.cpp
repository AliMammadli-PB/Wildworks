// The craft window (Tab): recipes on the left, the chosen one with its cost in the middle, the pack on the right.
// The items themselves are the icons: their models hang in front of the camera (GenesisPose.cpp), so no panel is
// drawn over the middle picture or the pack cells; a dark sheet behind the models is the window's background there.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"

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
	struct FRow { int32 Index; float Y; bool Head; };
	const float RowH = 52, HeadH = 34;
}

TArray<int32> UGenesisSession::CraftList()
{
	TArray<int32> Out;
	for (int32 I : Recipes) if (!OnlyCan || CanMake(S->Catalog->Entries[I])) Out.Add(I);
	// By where it is made: by hand first, then each workplace.
	Out.StableSort([&](int32 X, int32 Y) { const FName P = S->Catalog->Entries[X].Requires, Q = S->Catalog->Entries[Y].Requires; return P != Q && (P.IsNone() || (!Q.IsNone() && P.LexicalLess(Q))); });
	return Out;
}

int32 UGenesisSession::CraftTop(int32 Count) const { return FMath::Clamp(Craft - 6, 0, FMath::Max(0, Count - 11)); }

FVector2D UGenesisSession::SlotAt(int32 I) const
{
	const FLay P = Lay(ViewW);
	return FVector2D(P.B + 20 + P.Pitch * (I % 4 + .5f), P.T + 190 + 160 * (I / 4));
}
FVector2D UGenesisSession::ShowAt() const { const FLay P = Lay(ViewW); return FVector2D((P.A + P.B) / 2, P.T + 245); }

void UGenesisSession::Make(const FGenesisDef& D)
{
	if (Action > 0) return;
	if (!CanMake(D, true)) { Feedback(Cost(D)); C->Sound(C->UiBack, .5f); return; }
	C->Inventory->Add(D.Item, 1); S->Milestones.AddUnique(D.Item);
	if (D.Item == "Axe" || D.Item == "Pick") { S->Held = D.Item; Equip = .36f; }
	Feedback(TEXT("+1   ") + Name(D.Item));
	C->Sound(C->PickSounds, .8f);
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
	else if (Key == 3) { OnlyCan = !OnlyCan; Craft = 0; C->Sound(C->UiMove, .4f); }
	else if (Key == 9) { if (List.IsValidIndex(Craft)) Make(S->Catalog->Entries[List[Craft]]); }
	else return false;
	return true;
}

// The recipe rows on screen, top to bottom, with a heading wherever the workplace changes.
static TArray<FRow> Rows(const UGenesisSession& G, const TArray<int32>& List, const FLay& P, int32 Top)
{
	TArray<FRow> Out;
	float Y = P.T + 150;
	for (int32 I = Top; I < List.Num(); I++)
	{
		const bool Head = I == Top || G.S->Catalog->Entries[List[I]].Requires != G.S->Catalog->Entries[List[I - 1]].Requires;
		if (Head) Y += HeadH;
		if (Y + RowH > P.T + P.H - 14) break;
		Out.Add({ I, Y, Head });
		Y += RowH + 4;
	}
	return Out;
}

void UGenesisSession::CraftClick(float X, float Y, float W)
{
	const FLay P = Lay(W);
	const TArray<int32> List = CraftList();
	if (X < P.L || X > P.L + P.Wd || Y < P.T || Y > P.T + P.H) { Command(16); return; } // a click outside closes it
	if (X < P.A)
	{
		if (Y > P.T + 96 && Y < P.T + 136) { CraftKey(3); return; }
		for (const FRow& R : Rows(*this, List, P, CraftTop(List.Num())))
			if (Y >= R.Y && Y < R.Y + RowH) { Craft = R.Index; Selected = -1; C->Sound(C->UiMove, .4f); return; }
	}
	else if (X < P.B)
	{
		if (Y > P.T + P.H - 130 && Y < P.T + P.H - 50 && List.IsValidIndex(Craft) && Selected < 0) Make(S->Catalog->Entries[List[Craft]]);
	}
	else
	{
		const auto& Bag = C->Inventory->GetStacks();
		for (int32 I = 0; I < 12; I++)
		{
			const FVector2D At = SlotAt(I);
			if (FMath::Abs(X - At.X) < P.Pitch / 2 - 6 && FMath::Abs(Y - At.Y) < 70)
			{
				const int32 N = BagPage * 12 + I;
				Selected = Bag.IsValidIndex(N) && Selected != N ? N : -1; Spin = 0;
				return;
			}
		}
		Selected = -1;
	}
}

void UGenesisSession::DrawCraft(AWWHUD& H, float W, float K)
{
	ViewW = W;
	using namespace GXC;
	auto Box = [&](float X, float Y, float Width, float Height, FLinearColor Color) { H.DrawRect(Color, X * K, Y * K, Width * K, Height * K); };
	auto Frame = [&](float X, float Y, float Width, float Height, FLinearColor Color) { Box(X, Y, Width, 2, Color); Box(X, Y + Height - 2, Width, 2, Color); Box(X, Y, 2, Height, Color); Box(X + Width - 2, Y, 2, Height, Color); };
	auto Print = [&](const FString& V, float X, float Y, FLinearColor Color, float Size = 1.f) { H.Text(V, X, Y, Color, Size); };
	const FLay P = Lay(W);
	const TArray<int32> List = CraftList();
	Craft = FMath::Clamp(Craft, 0, FMath::Max(0, List.Num() - 1));
	const auto& Bag = C->Inventory->GetStacks();

	// Title bar, and the left column. The middle picture and the pack cells stay clear for the models.
	Box(P.L, P.T, P.Wd, 70, Ink); Box(P.L, P.T + 70, P.Wd, 3, Copper);
	Print(GX("Hazırlama masası", "Craft bench", "Üretim masası"), P.L + 28, P.T + 16, Text, 1.35f);
	Print(GX("Tab   Bağla", "Tab   Close", "Tab   Kapat"), P.L + P.Wd - 190, P.T + 24, Muted, .82f);
	Box(P.L, P.T + 73, P.A - P.L, P.H - 73, Ink);
	Frame(P.L, P.T, P.Wd, P.H, Line); Box(P.A, P.T + 73, 2, P.H - 73, Line); Box(P.B, P.T + 73, 2, P.H - 73, Line);

	Box(P.L + 22, P.T + 100, 26, 26, Soft); Frame(P.L + 22, P.T + 100, 26, 26, OnlyCan ? Green : Muted);
	if (OnlyCan) Box(P.L + 28, P.T + 106, 14, 14, Green);
	Print(GX("Yalnız hazırlaya bildiklərim   C", "Only what I can make   C", "Yalnız yapabildiklerim   C"), P.L + 60, P.T + 101, OnlyCan ? Text : Muted, .8f);
	for (const FRow& R : Rows(*this, List, P, CraftTop(List.Num())))
	{
		const FGenesisDef& D = S->Catalog->Entries[List[R.Index]];
		const bool On = R.Index == Craft && Selected < 0, OK = CanMake(D);
		if (R.Head)
		{
			Box(P.L + 14, R.Y - HeadH + 4, P.A - P.L - 28, HeadH - 8, Soft);
			Print(D.Requires.IsNone() ? GX("Dəzgahsız", "By hand", "Elle") : Name(D.Requires), P.L + 26, R.Y - HeadH + 6, Muted, .74f);
		}
		Box(P.L + 14, R.Y, P.A - P.L - 28, RowH, On ? Hot : Soft);
		Box(P.L + 14, R.Y, 4, RowH, On ? Copper : OK ? Green : Line);
		Print(Name(D.Item), P.L + 36, R.Y + 12, On || OK ? Text : Muted, .98f);
		const int32 Have = C->Inventory->CountOf(D.Item);
		if (Have) Print(FString::Printf(TEXT("[ %d ]"), Have), P.A - 104, R.Y + 15, Muted, .76f);
	}
	if (List.IsEmpty()) Print(GX("Hələ heç nə hazırlamaq olmur", "Nothing can be made yet", "Henüz bir şey yapılamıyor"), P.L + 26, P.T + 200, Muted, .86f);

	// The middle: the chosen recipe, or the pack item that was clicked.
	const float MX = P.A + 34, MW = P.B - P.A - 68;
	Frame(P.A + 30, P.T + 100, P.B - P.A - 60, 300, Line);
	if (Bag.IsValidIndex(Selected))
	{
		Box(P.A + 2, P.T + 420, P.B - P.A - 2, P.H - 420, Ink);
		Print(Name(Bag[Selected].Item), MX, P.T + 440, Text, 1.5f);
		Print(FString::Printf(TEXT("× %d"), Bag[Selected].Count), MX, P.T + 496, Copper, 1.05f);
		Print(GX("E   Götür", "E   Equip", "E   Kuşan"), MX, P.T + 580, Text, .9f);
		Print(GX("G   Yerə at", "G   Drop", "G   Bırak"), MX, P.T + 620, Text, .9f);
		Print(GX("R   Fırlat", "R   Rotate", "R   Döndür"), MX, P.T + 660, Text, .9f);
	}
	else if (List.IsValidIndex(Craft))
	{
		const FGenesisDef& D = S->Catalog->Entries[List[Craft]];
		const bool OK = CanMake(D);
		Box(P.A + 2, P.T + 420, P.B - P.A - 2, P.H - 420, Ink);
		Print(Name(D.Item), MX, P.T + 436, Text, 1.5f);
		Print((D.Requires.IsNone() ? GX("Dəzgahsız, öz əlinlə hazırlanır", "Made by hand", "Elle yapılır") : GX("Lazımdır:  ", "Needs:  ", "Gerekli:  ") + Name(D.Requires))
			+ (D.Power ? FString::Printf(TEXT("        %+.0f kW"), D.Power) : FString()), MX, P.T + 492, Muted, .8f);
		Print(GX("LAZIM OLAN", "COST", "MALİYET"), MX, P.T + 546, Green, .74f);
		float Y = P.T + 578;
		bool Short = false;
		for (const FWWStack& T : D.Cost)
		{
			const int32 Have = C->Inventory->CountOf(T.Item);
			Short |= Have < T.Count;
			Box(MX, Y, MW, 42, Soft); Box(MX, Y, 4, 42, Have >= T.Count ? Green : Red);
			Print(Name(T.Item), MX + 20, Y + 9, Text, .88f);
			Print(FString::Printf(TEXT("%d / %d"), Have, T.Count), MX + MW - 110, Y + 9, Have >= T.Count ? Green : Red, .88f);
			Y += 48;
		}
		Box(MX, P.T + P.H - 130, MW, 80, OK ? Copper : Soft);
		Print(GX("HAZIRLA", "CRAFT", "ÜRET"), MX + MW / 2 - 62, P.T + P.H - 110, OK ? OnEmber : Muted, 1.3f);
		Print(OK ? GX("Enter və ya klik", "Enter or click", "Enter veya tıkla") : Short ? GX("Material çatmır", "Not enough materials", "Malzeme yetersiz")
			: D.Requires.IsNone() ? GX("Səndə artıq var", "You already have one", "Sende zaten var") : GX("Yaxında lazımi dəzgah yoxdur", "The workplace it needs is not nearby", "Gerekli tezgah yakında değil"), MX, P.T + P.H - 42, OK ? Muted : Red, .76f);
	}

	// The pack: a frame and a count for each model.
	Box(P.B + 2, P.T + 73, P.L + P.Wd - P.B - 2, 46, Ink);
	Print(GX("ÇANTA", "PACK", "ÇANTA"), P.B + 24, P.T + 84, Green, .78f);
	const int32 Pockets = FMath::Max(1, (Bag.Num() + 11) / 12);
	Print(FString::Printf(TEXT("%d / %d"), BagPage + 1, Pockets), P.L + P.Wd - 92, P.T + 84, Muted, .78f);
	for (int32 I = 0; I < 12; I++)
	{
		const FVector2D At = SlotAt(I);
		const int32 N = BagPage * 12 + I;
		const float CW = P.Pitch - 12;
		Frame(At.X - CW / 2, At.Y - 62, CW, 148, N == Selected ? Copper : Line);
		if (!Bag.IsValidIndex(N)) continue;
		Box(At.X - CW / 2 + 2, At.Y + 52, CW - 4, 32, Ink);
		Print(Name(Bag[N].Item).Left(int32(CW / 11)), At.X - CW / 2 + 8, At.Y + 57, N == Selected ? Copper : Text, .66f);
		Box(At.X + CW / 2 - 50, At.Y - 60, 48, 26, Soft);
		Print(FString::FromInt(Bag[N].Count), At.X + CW / 2 - 44, At.Y - 59, Text, .8f);
	}
	Box(P.B + 2, P.T + P.H - 62, P.L + P.Wd - P.B - 2, 62, Ink);
	Print(GX("F   Növbəti cib        V   Geyim", "F   Next pocket        V   Suit", "F   Sonraki cep        V   Giysi"), P.B + 24, P.T + P.H - 46, Muted, .8f);
	if (ToastTime > 0) { Box(W / 2 - 360, P.T + P.H + 14, 720, 50, Ink); Print(Toast, W / 2 - 336, P.T + P.H + 26, Text, .9f); }
}
#undef GX
