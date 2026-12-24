// The window of a chest: what lies in it on the left, the pack on the right. A click sends over as many as the row below
// says, a drag all of it. Every change goes through ChestMove, so that one day a host can be asked instead.
#include "GenesisSession.h"
#include "GenesisWare.h"
#include "WWCharacter.h"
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
	return U.Id == ChestOpen && (UGenesisSave::Crate(U.Kind) || U.Kind == "Kiln") && FVector::Dist(U.Pos, C->GetActorLocation()) < 700 ? &U : nullptr;
}
// N of it into the open chest, or out of it when N is negative; how many went. What does not fit stays where it is.
int32 UGenesisSession::ChestMove(FName Item, int32 N, bool bTell)
{
	auto* U = ChestHere();
	if (!U || !N || Item.IsNone() || !C->HasAuthority()) return 0;
	if (U->Kind == "Kiln") return KilnMove(*U, Item, N, bTell);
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
	if (U->Kind == "Kiln") { if (bIn) KilnLoad(); else KilnTake(); return; }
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
}
void UGenesisSession::ChestClick(float X, float Y, float W)
{
	const auto* U = ChestHere();
	if (!U) return;
	const FChestLay P(W);
	const bool bKiln = U->Kind == "Kiln";
	const int32 Hit = bKiln ? P.HitKiln(X, Y) : P.Hit(X, Y);
	auto PageX = [&](bool bPack) { return P.Left(bPack) + P.Half - 158; };
	const auto& Bag = C->Inventory->GetStacks();
	if (Hit >= 400) { Command(16); return; }
	if (Hit == 310 || Hit == 311) { ChestAll(Hit == 311); return; }
	if (Hit >= 300) { ChestMuch = Hit - 300; C->Sound(C->UiMove, .4f); return; }
	if (Hit == 200) { ChestPage = FGXWare::Turned(ChestPage, (U->Input.Num() + 19) / 20, X, PageX(false), 150); C->Sound(C->UiMove, .35f); return; }
	if (Hit == 201) { BagPage = FGXWare::Turned(BagPage, (Bag.Num() + 19) / 20, X, PageX(true), 150); C->Sound(C->UiMove, .35f); return; }
	if (Hit < 0) return;
	bChestSide = Hit < 100;
	if (bKiln && bChestSide) { PackDrag = KilnLies(*U, Hit); PackFrom = FVector2D(X, Y); bPackDrag = false; return; }
	const auto& From = bChestSide ? U->Input : Bag;
	const int32 N = (bChestSide ? ChestPage : BagPage) * 20 + Hit % 100;
	if (!From.IsValidIndex(N)) return;
	PackDrag = From[N].Item; PackFrom = FVector2D(X, Y); bPackDrag = false; // what comes of it is seen when the button is up: ChestTick
}
void UGenesisSession::ChestTick(APlayerController* PC)
{
	if (!C->bPack) { ChestOpen = 0; PackDrag = NAME_None; bPackDrag = false; return; }
	const auto* U = ChestHere();
	if (!U) { Command(16); return; } // it is gone
	if (PackDrag.IsNone()) return;
	float X = 0, Y = 0; int32 VW = 0, VH = 0; PC->GetViewportSize(VW, VH);
	const int32 Have = bChestSide ? WWStacks::Count(U->Input, PackDrag) + WWStacks::Count(U->Output, PackDrag) : C->Inventory->CountOf(PackDrag);
	if (Have <= 0 || !VH || !PC->GetMousePosition(X, Y)) { PackDrag = NAME_None; bPackDrag = false; return; }
	X *= 1080.f / VH; Y *= 1080.f / VH;
	if (PC->IsInputKeyDown(EKeys::LeftMouseButton))
	{
		if (FVector2D::DistSquared(FVector2D(X, Y), PackFrom) > 14 * 14) bPackDrag = true;
		return;
	}
	const FName Item = PackDrag; const bool bMoved = bPackDrag;
	PackDrag = NAME_None; bPackDrag = false;
	int32 N = Have;
	if (!bMoved) N = ChestMuch == 0 ? 1 : ChestMuch == 1 ? FMath::Min(10, Have) : ChestMuch == 2 ? (Have + 1) / 2 : Have;
	else
	{
		const FChestLay P(VW * 1080.f / VH);
		const int32 Hit = P.Hit(X, Y);
		const int32 Own = C->Inventory->GetStacks().IndexOfByPredicate([&](const FWWStack& T) { return T.Item == Item; });
		if (Hit == 500) // out of the window: from the pack it falls to the ground
		{
			if (!bChestSide) { Selected = Own; DropItem(MAX_int32); Selected = -1; }
			return;
		}
		if ((X < P.L + P.Wd / 2) == bChestSide) // let go on its own side
		{
			if (!bChestSide && Hit >= 100 && Hit < 120) { MovePack(Own, BagPage * 20 + Hit - 100); Selected = -1; }
			return;
		}
	}
	C->Sound(ChestMove(Item, bChestSide ? -N : N) ? C->PickSounds : C->UiBack, .6f);
}
void UGenesisSession::DrawChest(AWWHUD& H, float W, float K)
{
	using namespace GXC;
	ViewW = W;
	const auto* U = ChestHere();
	if (!U) return;
	const FChestLay P(W);
	FGXWare Ware(H, W, K);
	auto& Brush = Ware.P;
	const auto& Bag = C->Inventory->GetStacks();
	float MouseX = -1, MouseY = -1;
	if (auto* PC = Cast<APlayerController>(C->GetController()); PC && PC->GetMousePosition(MouseX, MouseY)) { MouseX /= K; MouseY /= K; }
	const bool bKiln = U->Kind == "Kiln";
	const int32 Hover = bKiln ? P.HitKiln(MouseX, MouseY) : P.Hit(MouseX, MouseY);
	Ware.Window(P.L, P.T, P.Wd, P.H);
	Brush.Box(P.L + P.Wd / 2, P.T + 73, 2, 680, Line);
	if (CraftActions) { const float Size = Hover == 400 ? 50 : 40; H.DrawTexture(CraftActions, (P.L + P.Wd - 38 - Size / 2) * K, (P.T + 35 - Size / 2) * K, Size * K, Size * K, .75f, 0, .25f, .25f); } // the cross
	const bool bOver = bPackDrag && Hover != 500 && (MouseX < P.L + P.Wd / 2) != bChestSide; // let go here, it goes over
	for (int32 Side = 0; Side < 2; Side++)
	{
		const bool bOwn = Side == 1;
		const auto& All = bOwn ? Bag : U->Input;
		const float X0 = P.Left(bOwn), Right = X0 + P.Half - 8;
		const int32 Pages = FMath::Max(1, (All.Num() + 19) / 20);
		int32& Leaf1 = bOwn ? BagPage : ChestPage;
		Leaf1 = FMath::Clamp(Leaf1, 0, Pages - 1);
		const int32 Now1 = bOwn ? Carried() : ChestSum(All), Most1 = bOwn ? PackRoom() : UGenesisSave::Capacity(U->Kind);
		const bool bFull = Now1 >= Most1 && !(bOwn && bEndless);
		Ware.Heading(bOwn ? GX("Çanta", "Pack", "Çanta") : Name(U->Kind), X0, P.T + 36);
		if (bKiln && !bOwn) { DrawKiln(Ware, P, *U, bPackDrag ? -1 : Hover, bOver); continue; }
		Brush.Write(FString::Printf(TEXT("%d / %d"), Now1, Most1), X0, P.T + 100, 18, bFull ? Red : Muted);
		for (int32 I = 0; I < 20; I++)
		{
			const FVector2D At = P.Cell(I, bOwn);
			const int32 N = Leaf1 * 20 + I;
			const bool bHeld = All.IsValidIndex(N);
			Ware.Cell(At.X, At.Y, P.Pitch - 8, 132, bHeld && Hover == Side * 100 + I && !bPackDrag, bHeld && bPackDrag && bOwn != bChestSide && All[N].Item == PackDrag);
			if (!bHeld) continue;
			Icon(H, All[N].Item, At.X + (P.Pitch - 8) / 2, At.Y + 74, FMath::Min(P.Pitch - 22, 96.f), K);
			if (bKiln && !KilnUses(*U, All[N].Item)) Brush.Box(At.X + 2, At.Y + 2, P.Pitch - 12, 128, Hex(0x18242A, .6f)); // the kiln has no use for it
			Ware.Count(All[N].Count, At.X + P.Pitch - 8, At.Y, bOwn && !bEndless && All[N].Count >= ItemMost);
		}
		if (All.IsEmpty()) Brush.Write(GX("Boşdur", "Empty", "Boş"), X0 + 14, P.T + 196, 18, Muted);
		// What the mouse is on, in words.
		if (const int32 N = Leaf1 * 20 + Hover % 100; Hover >= Side * 100 && Hover < Side * 100 + 20 && All.IsValidIndex(N))
			Brush.Squeeze(Name(All[N].Item) + FString::Printf(TEXT("   ×%d"), All[N].Count), X0, P.T + 719, 18, P.Half - 180, Copper);
		if (Pages > 1) Ware.Leaf(Leaf1 + 1, Pages, Right - 150, P.T + 696, 150, 46, Hover == 200 + Side);
	}
	const FString Often[] = { TEXT("1"), TEXT("10"), GX("Yarısı", "Half", "Yarısı"), GX("Hamısı", "All", "Hepsi") };
	for (int32 I = 0; I < 4; I++)
	{
		const float X = P.L + 24 + 104 * I;
		Ware.Cell(X, P.T + 764, 98, 70, Hover == 300 + I, ChestMuch == I);
		Brush.Squeeze(Often[I], X + 14, P.T + 799, 18, 76, ChestMuch == I ? Copper : Text);
	}
	for (int32 I = 0; I < 2; I++)
		Ware.Button((I ? TEXT("2   ") : TEXT("1   ")) + (bKiln ? (I ? GX("Filiz və yanacaq qoy", "Put in ore and fuel", "Cevher ve yakıt koy") : GX("Hazır olanı götür", "Take what is done", "Hazır olanı al"))
			: I ? GX("Burada olanlardan hamısını qoy", "Lay in all of what is already here", "Burada olanların hepsini koy") : GX("Hamısını götür", "Take everything", "Hepsini al")),
			P.L + 460 + P.Wide() * I, P.T + 764, P.Wide() - 8, 70, Hover == 310 + I, bKiln && I == (U->Output.IsEmpty() ? 1 : 0));
	if (bPackDrag)
	{
		if (bOver) Ware.Frame(P.Left(bChestSide) - 8, P.T + 122, P.Half + 8, 566, Green);
		Icon(H, PackDrag, MouseX, MouseY, 96, K);
		if (Hover == 500 && !bChestSide) Brush.Write(GX("Yerə at", "Drop", "Yere bırak"), MouseX + 48, MouseY + 30, 18, Copper);
	}
	const int32 On = Hover >= 0 && Hover < 400 ? Hover : -1;
	if (On != HoverCell && On >= 0) C->Sound(C->UiMove, .2f);
	HoverCell = On;
	DrawToast(H, K);
}
void UGenesisSession::DrawToast(AWWHUD& H, float K)
{
	if (ToastTime <= 0) return;
	H.DrawRect(GXC::Ink, 36 * K, 52 * K, FMath::Max(460.f, Toast.Len() * 8.6f + 48) * K, 51 * K);
	H.DrawRect(GXC::Green, 36 * K, 52 * K, 4 * K, 51 * K);
	H.Text(Toast, 58, 64, GXC::Text, .84f);
}
// ---- dev: part of -gxeratest
void UGenesisSession::ChestTest()
{
#if !UE_BUILD_SHIPPING
	int32 Fail = 0;
	auto Expect = [&](bool bGood, const TCHAR* What) { Fail += !bGood; UE_LOG(LogTemp, Display, TEXT("GENESIS CHEST %s: %s"), bGood ? TEXT("ok") : TEXT("FAIL"), What); };
	const auto Bag = C->Inventory->GetStacks(); const bool bWas = bEndless; const int32 Aimed = Unit, Much1 = ChestMuch; const FName Hand = S->Held;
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
	C->Inventory->SetStacks({ { "Stone", ItemMost - 5 } });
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
				const FVector Eye = Mid + Way * (Brink + 280);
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
	Unit = Aimed; bEndless = bWas; ChestMuch = Much1; S->Held = Hand; C->Inventory->SetStacks(Bag); StoresAt = 0; ToastTime = 0;
	UE_LOG(LogTemp, Display, TEXT("GENESIS CHEST TEST %s"), Fail ? TEXT("FAIL") : TEXT("PASS"));
#endif
}
#undef GX
