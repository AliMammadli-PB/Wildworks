#include "WWHUD.h"
#include "CanvasItem.h"
#include "Engine/Font.h"
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWGameState.h"
#include "WWInventoryComponent.h"
#include "WWMachine.h"
#include "WWText.h"
#include "EngineUtils.h"
#include "WWResourceNode.h"
#include "WWRules.h"
#include "WWSettings.h"
#include "WWVersion.h"
#include "WWStation.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"

static const FLinearColor Amber(1.f, 0.56f, 0.13f), Faded(0.59f, 0.70f, 0.73f), Good(0.21f, 0.93f, 0.69f), Bad(1.f, 0.45f, 0.35f);
static const float WWRowH = 26.f; // row height at 1080p

void AWWHUD::Text(const FString& S, float X, float Y, FLinearColor Color, float Size)
{
	const float K = Canvas->ClipY / 1080.f;
	// Rasterize each glyph at the viewport's native resolution.
 const float Points=FMath::Max(9.f,FMath::RoundToFloat(Size*K*14.f));
 const FSlateFontInfo Face(GEngine->GetLargeFont(),Points,Size>=1.04f?"Bold":"Regular");
 // The font has no capital of the Azerbaijani schwa and drew a box; its Cyrillic twin looks the same and is there.
 const FString Said=WWKeyed(S).Replace(TEXT("\x018F"),TEXT("\x04D8"),ESearchCase::CaseSensitive);
 FCanvasTextItem Item(FVector2D(FMath::RoundToFloat(X*K),FMath::RoundToFloat(Y*K)),FText::FromString(Said),Face,Color);
 Canvas->DrawItem(Item);
 WWWrote(Said);
}

void AWWHUD::Middle(const FString& S, float X, float Y, FLinearColor Color, float Size)
{
	const float K = Canvas->ClipY / 1080.f;
	const FSlateFontInfo Face(GEngine->GetLargeFont(), FMath::Max(9.f, FMath::RoundToFloat(Size * K * 14.f)), "Regular");
	FCanvasTextItem Item(FVector2D(FMath::RoundToFloat(X * K), FMath::RoundToFloat(Y * K)), FText::FromString(S.Replace(TEXT("\x018F"), TEXT("\x04D8"), ESearchCase::CaseSensitive)), Face, Color);
	Item.bCentreX = true;
	Item.EnableShadow(FLinearColor(0, 0, 0, .85f), FVector2D(2 * K, 2 * K));
	Canvas->DrawItem(Item);
	WWWrote(S);
}

void AWWHUD::Panel(float X, float Y, float W, float H)
{
	const float K = Canvas->ClipY / 1080.f;
	DrawRect(FLinearColor(0.009f, 0.021f, 0.029f, 0.92f), X * K, Y * K, W * K, H * K);
}

void AWWHUD::DrawHUD()
{
	Super::DrawHUD();
	const AWWCharacter* C = Cast<AWWCharacter>(GetOwningPawn());
	const AWWGameState* GS = GetWorld()->GetGameState<AWWGameState>();
	if (!C || !GS || !Canvas) return;

	const float Now = GetWorld()->GetTimeSeconds();
	const float W = Canvas->ClipX * 1080.f / Canvas->ClipY, H = 1080.f; // layout in 1080p units
	if (C->Genesis)
	{
		C->Genesis->Draw(*this,W,Canvas->ClipY/1080.f);
		C->Genesis->DrawReport(*this,W,Canvas->ClipY/1080.f);
		return;
	}
	const auto& Objectives = WWRules::Objectives();
	const int32 Obj = FMath::Clamp(GS->Objective, 0, Objectives.Num() - 1);

	const float K = Canvas->ClipY / 1080.f;
	auto Rect = [this, K](float X, float Y, float Width, float Height, FLinearColor Color)
	{
		DrawRect(Color, X*K, Y*K, Width*K, Height*K);
	};
	const FLinearColor Tile(0.035f, 0.065f, 0.084f, 0.95f);
	const bool bModal = C->bPack || C->bMenu || (C->bBuild && C->BuildPick < 0);
	const TArray<FWWStack>& Stacks = C->Inventory->GetStacks();
	if (!bModal)
	{
		const FLinearColor Reticle = C->bBuild ? (C->bCanPlace ? Good : Bad) : FLinearColor::White;
		for (int32 Side : {-1, 1})
		{
			Rect(W/2 + Side*8 - 3, H/2 - 1, 6, 2, Reticle);
			Rect(W/2 - 1, H/2 + Side*8 - 3, 2, 6, Reticle);
		}
		Panel(30, 30, 858, 86);
		Rect(30, 30, 5, 86, Amber);
		Text(WWT(TEXT("WILDWORKS  /  Chapter 0: Bare Hands")), 54, 41, Amber, 0.84f);
		Text(WWT(*Objectives[Obj].Text), 54, 73, FLinearColor::White, 0.94f);
		for (int32 i = 0; i < Objectives.Num(); ++i)
			Rect(640 + i * 32, 50, 27, 4, i <= Obj ? Amber : Tile);
		Panel(W - 275, 30, 245, 55);
		Text(WWF(TEXT("{0} marks"), GS->Money), W - 257, 42, Amber, 1.1f);
		Text(FString::Printf(TEXT("%02d:%02d"), int32(GS->Hour()), int32(FMath::Frac(GS->Hour()) * 60.f)), W - 105, 46, Faded, 0.85f);
	}

	// "+1 Wood" popups: compare with last frame
	TMap<FName, int32> Current;
	for (const FWWStack& S : Stacks) Current.Add(S.Item, S.Count);
	if (bSeenValid)
		for (const auto& P : Current)
			if (const int32 Gain = P.Value - Seen.FindRef(P.Key); Gain > 0)
				Popups.Add({ FString::Printf(TEXT("+%d %s"), Gain, *WWRules::Label(P.Key)), Now + 1.6f });
	Seen = MoveTemp(Current);
	bSeenValid = true;
	Popups.RemoveAll([Now](const FPopup& P) { return P.Until < Now; });
	for (int32 i = 0; i < Popups.Num(); ++i)
		Text(Popups[i].Text, W / 2 + 40, H / 2 - 20 - WWRowH * (Popups.Num() - 1 - i), Good);

	// Where the camp's stations are, so nobody has to hunt for the workbench
	for (TActorIterator<AWWStation> It(GetWorld()); It; ++It)
	{
		const FVector At = It->GetActorLocation() + FVector(0, 0, 170);
		const FVector P = Project(At);
		const int32 Metres = FMath::RoundToInt(FVector::Dist(At, C->GetActorLocation()) / 100.f);
		if (!bModal && Metres > 5 && P.Z > 0.f && !C->bPack && !C->bBuild) Text(FString::Printf(TEXT("%s  %d m"), *It->Title(), Metres), P.X * 1080.f / Canvas->ClipY - 70, P.Y * 1080.f / Canvas->ClipY, Amber, 0.85f);
	}

	auto List = [](const TArray<FWWStack>& In)
	{
		FString Out;
		for (const FWWStack& S : In) Out += FString::Printf(TEXT("%s%d %s"), Out.IsEmpty() ? TEXT("") : TEXT(", "), S.Count, *WWRules::Label(S.Item));
		return Out.IsEmpty() ? FString(TEXT("-")) : Out;
	};

	if (C->bPack)
	{
		const auto& Recipes = WWRules::Recipes();
		const float X = W/2 - 634, Y = 225;
		Rect(0, 0, W, H, FLinearColor(0, 0.006f, 0.012f, 0.58f));
		Panel(X, Y, 1268, 630);
		Rect(X, Y, 1268, 5, Amber);
		Text(WWT(TEXT("PACK")), X+32, Y+30, Amber, 1.3f);
		Text(WWT(TEXT("CRAFT BY HAND")), X+580, Y+30, Amber, 1.3f);
		Text(WWF(TEXT("{0} marks"), GS->Money), X+1050, Y+36, Good);
		for (int32 i = 0; i < FMath::Max(8, Stacks.Num()); ++i)
		{
			const float SX = X + 32 + (i % 2)*254, SY = Y + 96 + (i/2)*112;
			Rect(SX, SY, 244, 102, i < Stacks.Num() ? Tile : FLinearColor(0.02f,0.036f,0.046f));
			if (!Stacks.IsValidIndex(i)) continue;
			Text(WWRules::Label(Stacks[i].Item), SX+16, SY+12, Faded, 0.9f);
			Text(FString::FromInt(Stacks[i].Count), SX+16, SY+43, FLinearColor::White, 1.55f);
		}
		if (Stacks.IsEmpty()) Text(WWT(TEXT("empty")), X+46, Y+110, Faded);
		for (int32 i = 0; i < Recipes.Num(); ++i)
		{
			const float RX = X+580, RY = Y+96+i*112;
			const auto& R = Recipes[i];
			const bool bCan = !R.Inputs.ContainsByPredicate([&](const FWWIngredient& I) { return C->Inventory->CountOf(I.Item) < I.Count; });
			Rect(RX, RY, 656, 102, Tile);
			Rect(RX, RY, 4, 102, bCan ? Good : Faded);
			Text(FString::Printf(TEXT("[%d]    %s"), i+1, *WWRules::Label(R.Output)), RX+20, RY+12, bCan ? Good : FLinearColor::White, 1.05f);
			for (int32 j = 0; j < R.Inputs.Num(); ++j)
			{
				const auto& I = R.Inputs[j];
				const int32 Have = C->Inventory->CountOf(I.Item);
				Text(FString::Printf(TEXT("%s  %d/%d"), *WWRules::Label(I.Item), Have, I.Count), RX+20+j*208, RY+58, Have >= I.Count ? Good : Bad, 0.78f);
			}
		}
		Text(WWT(TEXT("1-4 craft     Tab close")), X+32, Y+566, Faded, 0.95f);
	}
	else if (C->bBuild && C->BuildPick < 0)
	{
		const TArray<FWWMachineDef>& Machines = WWRules::Machines();
		const float LineH = 84.f, PH = 132 + LineH * Machines.Num(), X = W / 2 - 520, Y = H / 2 - PH / 2;
		Rect(0, 0, W, H, FLinearColor(0,0,0,0.5f));
		Panel(X, Y, 1040, PH);
		Rect(X, Y, 1040, 5, Amber);
		Text(WWT(TEXT("BUILD")), X + 24, Y + 16, Amber, 0.95f);
		for (int32 i = 0; i < Machines.Num(); ++i)
		{
			const FWWMachineDef& D = Machines[i];
			Rect(X+16, Y+52+LineH*i, 1008, LineH-6, Tile);
			const bool bCan = GS->Money >= D.Marks && !D.Cost.ContainsByPredicate([&](const FWWIngredient& I) { return C->Inventory->CountOf(I.Item) < I.Count; });
			Text(FString::Printf(TEXT("[%d]  %s:  %s"), i + 1, *WWT(D.Name), *WWT(D.About)), X + 24, Y + 61 + LineH * i, bCan ? FLinearColor::White : Faded);
			Text(WWF(TEXT("Cost: {0}"), WWRules::CostLine(D)), X + 74, Y + 61 + LineH * i + 25, bCan ? Good : Bad, 0.8f);
		}
		Text(WWT(TEXT("1-8 choose     B close")), X + 24, Y + PH - 36, Faded, 0.75f);
	}
	else if (C->bBuild)
	{
		const FWWMachineDef& D = WWRules::Machines()[C->BuildPick];
		const bool bCan = GS->Money >= D.Marks && !D.Cost.ContainsByPredicate([&](const FWWIngredient& I) { return C->Inventory->CountOf(I.Item) < I.Count; });
		Panel(W / 2 - 420, H - 190, 840, 84);
		Text(WWF(TEXT("Left mouse: place {0}     R: turn     B: cancel"), WWT(D.Name)), W / 2 - 404, H - 182);
		Text(!bCan ? WWT(TEXT("Not enough materials")) + TEXT("  (") + WWRules::CostLine(D) + TEXT(")") : C->bCanPlace ? WWF(TEXT("Cost: {0}"), WWRules::CostLine(D)) : WWT(TEXT("Aim at open ground nearby")),
			W / 2 - 404, H - 150, bCan && C->bCanPlace ? Good : Bad, 0.85f);
	}
	// What the crosshair is on
	else if (C->bMenu) { /* Settings cover interaction prompts. */ }
	else if (const AWWResourceNode* N = C->TargetNode.Get(); N && !N->bSpent)
	{
		const bool bRight = N->RequiredTool == C->Tool;
		Text(bRight ? WWF(TEXT("{0}  [left mouse]"), WWRules::Label(N->Item))
		            : WWF(TEXT("{0}  needs the {1}  [Q]"), WWRules::Label(N->Item), WWT(N->RequiredTool == EWWTool::Axe ? TEXT("Axe") : TEXT("Pickaxe")).ToLower()),
			W / 2 + 40, H / 2 + 16, bRight ? FLinearColor::White : Bad);
	}
	else if (const AWWStation* S = C->TargetStation.Get())
	{
		const TArray<FString> Options = S->Options(C->Inventory);
		Panel(W / 2 - 380, H / 2 + 60, 760, 46 + WWRowH * Options.Num());
		Text(S->Title(), W / 2 - 364, H / 2 + 68, Amber, 0.85f);
		for (int32 i = 0; i < Options.Num(); ++i)
			Text(FString::Printf(TEXT("[%d]  %s"), i + 1, *Options[i]), W / 2 - 364, H / 2 + 98 + WWRowH * i);
	}
	else if (const AWWMachine* M = C->TargetMachine.Get(); M && WWRules::Machines().IsValidIndex(M->Def))
	{
		const FWWMachineDef& D = M->Info();
		const FString Status = D.Kind == EWWMachineKind::Store ? WWT(TEXT("Working")) : D.Kind == EWWMachineKind::Sell ? WWF(TEXT("Sold so far: {0} marks"), M->Earned)
			: WWT(M->State == EWWMachineState::Working ? TEXT("Working") : M->State == EWWMachineState::NoResource ? TEXT("Nothing to harvest in range: build it closer")
				: M->State == EWWMachineState::Waiting ? TEXT("Waiting for materials") : TEXT("Output full: take it, or build a machine that uses it within 9 m"));
		TArray<FString> Lines = { WWT(D.About), Status };
		if (D.Kind != EWWMachineKind::Extract) Lines.Add(WWF(TEXT("Inside: {0}"), List(M->In)));
		if (D.Kind == EWWMachineKind::Extract || D.Kind == EWWMachineKind::Craft) Lines.Add(WWF(TEXT("Output: {0}"), List(M->Out)));
		if (M->Target && WWRules::Machines().IsValidIndex(M->Target->Def)) Lines.Add(WWF(TEXT("Sends to: {0}"), WWT(M->Target->Info().Name)));
		Lines.Add(WWT(TEXT("[1]  Take the output")));
		Lines.Add(WWT(TEXT("[2]  Put in materials from the pack")));
		Lines.Add(WWT(TEXT("[3]  Dismantle (gives the cost back)")));
		if (D.Kind != EWWMachineKind::Store && !M->bUpgraded)
			Lines.Add(WWF(TEXT("[4]  Upgrade for {0} marks"), AWWMachine::UpgradeCost));
		Panel(W / 2 - 380, H / 2 + 60, 760, 46 + WWRowH * Lines.Num());
		if (D.Kind != EWWMachineKind::Store)
			Text(FString::Printf(TEXT("Mk %d    /    %d s"), M->bUpgraded ? 2 : 1, M->CycleSeconds()), W/2+195, H/2+68, Good, 0.85f);
		Text(WWT(D.Name), W / 2 - 364, H / 2 + 68, Amber, 0.85f);
		for (int32 i = 0; i < Lines.Num(); ++i)
			Text(Lines[i], W / 2 - 364, H / 2 + 98 + WWRowH * i, i == 1 ? (M->State == EWWMachineState::Working || D.Kind == EWWMachineKind::Sell || D.Kind == EWWMachineKind::Store ? Good : Bad) : FLinearColor::White);
	}

	// Radio / journal line whenever the objective changes (and once at the start)
	if (ShownObjective != Obj)
	{
		ShownObjective = Obj;
		RadioUntil = Now + 16.f;
	}
	if (!bModal && !C->bBuild && !C->TargetMachine.IsValid() && !C->TargetStation.IsValid() && Now < RadioUntil)
	{
		TArray<FString> Lines;
		WWT(*Objectives[Obj].Radio).ParseIntoArrayLines(Lines);
		Panel(W / 2 - 520, H - 70 - WWRowH * Lines.Num() - 20, 875, WWRowH * Lines.Num() + 24);
		for (int32 i = 0; i < Lines.Num(); ++i)
			Text(Lines[i], W / 2 - 500, H - 70 - WWRowH * (Lines.Num() - i) - 8, i == 0 ? Amber : FLinearColor::White, 0.9f);
	}

	if (!bModal)
	{
		Panel(30, H-130, 306, 100);
		Text(WWF(TEXT("PACK      [Q] {0}"), WWT(C->Tool == EWWTool::Axe ? TEXT("Axe") : TEXT("Pickaxe"))), 46, H-118, Amber, 0.88f);
		Rect(46, H-78, 274, 12, Tile);
		Rect(46, H-78, 2.74f*C->Health, 12, Bad);
		if (Now < 20.f) Text(WWT(TEXT("WASD move   Shift run   Space jump   Left mouse use tool   Q switch tool   Tab pack and crafting   B build   Esc settings   F8 report a bug")), 354, H-44, Faded, 0.73f);
	}

	if (UWWUserSettings::Get()->bShowFPS)
	{
		SmoothedFrame = FMath::Lerp(SmoothedFrame, GetWorld()->GetDeltaSeconds(), 0.05f);
		Text(FString::Printf(TEXT("%d fps"), FMath::RoundToInt(1.f / FMath::Max(SmoothedFrame, 0.0001f))), W - 130, 84, Good, 0.85f);
	}

	if (C->bReporting)
	{
		Panel(W / 2 - 520, H / 2 - 74, 1040, 44);
		Text(WWT(TEXT("BUG REPORT      Enter send      Esc cancel")), W / 2 - 504, H / 2 - 66, Amber, 0.85f);
	}
	if (FPlatformTime::Seconds() < C->ReportStatusUntil) Text(C->ReportStatus, W / 2 - 160, H / 2 + 60, Good);

	if (C->bMenu && !C->bOwuiOpen)
	{
		const TArray<FWWSettingRow>& Rows = WWSettingRows();
		const float PW = 1350, PH = 880, X = (W-PW)/2, Y = (H-PH)/2;
		Rect(0, 0, W, H, FLinearColor(0,0,0,0.6f));
		Panel(X, Y, PW, PH);
		Rect(X, Y, PW, 5, Amber);
		Text(WWT(TEXT("SETTINGS")), X+28, Y+24, Amber, 1.4f);
		Text(TEXT("Wildworks ") WW_VERSION, X+PW-190, Y+34, Faded, 0.8f);
		float Left = X+24, Top = Y+90, Right = Y+90;
		bool bGraphics = false;
		for (int32 i = 0; i < Rows.Num(); ++i)
		{
			const auto& Row = Rows[i];
			if (!Row.Change) bGraphics = Row.Label == TEXT("GRAPHICS");
			Left = X+24+(bGraphics ? 662 : 0);
			float& Cursor = bGraphics ? Right : Top;
			const float RY = Cursor;
			Cursor += 45;
			if (!Row.Change)
			{
				Text(WWT(*Row.Label), Left+12, RY+10, Amber, 0.9f);
				continue;
			}
			const bool bOn = i == C->MenuRow;
			Rect(Left, RY, 640, 42, bOn ? FLinearColor(0.16f,0.098f,0.035f) : Tile);
			if (bOn) Rect(Left, RY, 5, 42, Amber);
			Text(WWT(*Row.Label), Left+16, RY+9, bOn ? FLinearColor::White : Faded, 0.88f);
			Text(bOn ? FString::Printf(TEXT("<  %s  >"), *Row.Value()) : Row.Value(), Left+386, RY+9, bOn ? Amber : FLinearColor::White, 0.87f);
		}
		Text(WWT(TEXT("Up / Down select     Left / Right change     Esc close")), X + 28, Y + PH - 38, Faded, 0.75f);
	}
}
