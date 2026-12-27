#include "WWGameMode.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "UObject/UObjectIterator.h"
#include "WWCharacter.h"
#include "WWGameState.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWAnimal.h"
#include "WWMachine.h"
#include "WWSettings.h"
#include "WWText.h"
#include "WWResourceNode.h"
#include "WWRules.h"
#include "WWSaveGame.h"
#include "WWStation.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "UnrealClient.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "Containers/Ticker.h"
#include "RenderTimer.h"
#include "RHI.h"
#include "RHIStats.h"
#include "ShaderCompiler.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"

static const TCHAR* SaveSlot = TEXT("Wildworks");

AWWGameMode::AWWGameMode()
{
	DefaultPawnClass = AWWCharacter::StaticClass();
	GameStateClass = AWWGameState::StaticClass();
	HUDClass = AWWHUD::StaticClass();
}

void AWWGameMode::InitGameState()
{
	Super::InitGameState();
#if WITH_EDITOR
	// Play in the editor has no command line of its own, and the game reads its mode from one. Saved/PieArgs.txt, when it
	// is there, is added to the editor's (one line, e.g. "-genesis -gxtest -gxskip -gxkit"): Genesis then plays in the
	// editor's own window. Read once; it stays until the editor is closed.
	if (static bool Read = false; GIsEditor && !Read)
		if (FString Extra; FFileHelper::LoadFileToString(Extra, *(FPaths::ProjectSavedDir() / TEXT("PieArgs.txt"))))
		{
			Read = true;
			FCommandLine::Append(*(TEXT(" ") + Extra.TrimStartAndEnd()));
			UE_LOG(LogTemp, Display, TEXT("WW play-in-editor arguments: %s"), *Extra.TrimStartAndEnd());
		}
#endif
	bNoSave = UE_BUILD_SHIPPING || FParse::Param(FCommandLine::Get(), TEXT("genesis")); // as in AWWCharacter::BeginPlay
	WWHand();
	Loaded = bNoSave ? nullptr : Cast<UWWSaveGame>(UGameplayStatics::LoadGameFromSlot(SaveSlot, 0));
	if (AWWGameState* GS = GetGameState<AWWGameState>(); GS && Loaded)
	{
		GS->Money = Loaded->Money;
		GS->Objective = Loaded->Objective;
		GS->bBeaconRepaired = Loaded->bBeaconRepaired;
	}
	FTimerHandle T, T2, T3;
	GetWorldTimerManager().SetTimer(T, this, &AWWGameMode::SaveNow, 60.f, true);

	// dev, in the packaged game too: -wwframes writes how long every frame of a whole play took to Saved/frames.csv (second, ms, where), once a minute. Tools/frames.py reads it.
	if (FParse::Param(FCommandLine::Get(), TEXT("wwframes")))
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this, From = FPlatformTime::Seconds(), Last = FPlatformTime::Seconds(), Told = FPlatformTime::Seconds(), Lines = FString::Printf(TEXT("# %s\n"), *GetWorld()->GetMapName())](float) mutable
		{
			const double Now = FPlatformTime::Seconds(), Took = 1000 * (Now - Last);
			Last = Now;
			Lines += FString::Printf(TEXT("%.2f,%.2f"), Now - From, Took);
			const APlayerController* PC = Took > 50 ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (PC && PC->GetPawn()) Lines += TEXT(",") + PC->GetPawn()->GetActorLocation().ToCompactString();
			Lines += TEXT("\n");
			if (Now - Told > 60)
			{
				FFileHelper::SaveStringToFile(Lines, *(FPaths::ProjectSavedDir() / TEXT("frames.csv")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
				Lines.Reset();
				Told = Last = FPlatformTime::Seconds(); // the writing is no frame of the game's
			}
			return true;
		}));

	float Seconds = 0.f;
	if (FParse::Param(FCommandLine::Get(), TEXT("wwselftest")))
	{
		bNoSave = true;
		Loaded = nullptr;
		if (AWWGameState* GS = GetGameState<AWWGameState>()) { GS->Money = 0; GS->Objective = 0; GS->bBeaconRepaired = false; }
		GetWorldTimerManager().SetTimer(T2, this, &AWWGameMode::SelfTest, 3.f);
	}
	if (int32 Film = 0; FParse::Value(FCommandLine::Get(), TEXT("wwfilm="), Film))
	{
		// dev: every frame from the fourth second of play goes to Saved/AnimQA/film as a picture, then the game closes.
		// Run with -UseFixedTimeStep -FPS=30 and the pictures are an even thirty a second of game time.
		bNoSave = true;
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this, Film](float)
		{
			static int32 Taken = 0;
			if (GetWorld()->GetTimeSeconds() < 4.f) return true;
			if (Taken >= Film) { FPlatformMisc::RequestExit(false); return false; }
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("AnimQA/film/%04d.png"), Taken++), true, false);
			return true;
		}));
	}
	else if (FParse::Value(FCommandLine::Get(), TEXT("wwshot="), Seconds))
	{
		bNoSave = true;
		FTimerHandle Warmup;
		float Sampled = 12.f;
		FParse::Value(FCommandLine::Get(), TEXT("wwsample="), Sampled); // dev: how many seconds are measured before the shot
		GetWorldTimerManager().SetTimer(Warmup, FTimerDelegate::CreateWeakLambda(this, [this]
		{
			SampleStart = FPlatformTime::Seconds();
			SampleFrame = GFrameCounter;
			// Every frame by itself: an average hides the one that stops. dev: -wwstroll walks straight on meanwhile and looks from side to side,
			// so that new ground is planted and new shadows are drawn, as they are for a player.
			const APlayerController* First = GetWorld()->GetFirstPlayerController();
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this, Last = SampleStart, Way = First ? First->GetControlRotation() : FRotator::ZeroRotator](float) mutable
			{
				const double Now = FPlatformTime::Seconds();
				SampleTook.Add(float(1000 * (Now - Last)));
				Last = Now;
				static const bool bStroll = FParse::Param(FCommandLine::Get(), TEXT("wwstroll"));
				APlayerController* PC = GetWorld()->GetFirstPlayerController();
				if (bStroll && PC && PC->GetPawn())
				{
					PC->GetPawn()->AddMovementInput(FRotator(0, Way.Yaw, 0).Vector());
					PC->SetControlRotation(FRotator(Way.Pitch, Way.Yaw + 50. * FMath::Sin((Now - SampleStart) * .8), 0));
				}
				return true;
			}));
		}), FMath::Max(Seconds * .5f, Seconds - Sampled), false); // the first seconds are loading, not the picture's cost
		// Real time, not a world timer: a pause menu stops the world's timers and the shot would never come.
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this](float) { Shot(); return false; }), Seconds);
		if (FParse::Param(FCommandLine::Get(), TEXT("wwgpu"))) // dev: a GPU pass breakdown in the log, just before the shot
		{
			FTimerHandle Profile;
			GetWorldTimerManager().SetTimer(Profile, FTimerDelegate::CreateWeakLambda(this, [this]
			{
				GEngine->Exec(GetWorld(), TEXT("r.ProfileGPU.ShowUI 0"));
				GEngine->Exec(GetWorld(), TEXT("ProfileGPU"));
			}), Seconds - 1.5f, false);
		}
	}
}

AWWMachine* AWWGameMode::Build(int32 Def, FVector Location, float Yaw, UWWInventoryComponent* Payer)
{
	AWWGameState* GS = GetGameState<AWWGameState>();
	if (!GS || !WWRules::Machines().IsValidIndex(Def)) return nullptr;
	const FWWMachineDef& D = WWRules::Machines()[Def];
	if (Payer)
	{
		if (GS->Money < D.Marks) return nullptr;
		for (const FWWIngredient& I : D.Cost) if (Payer->CountOf(I.Item) < I.Count) return nullptr;
		for (const FWWIngredient& I : D.Cost) Payer->Add(I.Item, -I.Count);
		GS->Money -= D.Marks;
	}
	const FTransform At(FRotator(0, Yaw, 0), Location);
	AWWMachine* M = GetWorld()->SpawnActorDeferred<AWWMachine>(AWWMachine::StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	M->Def = Def;
	M->FinishSpawning(At);
	return M;
}

void AWWGameMode::StartPlay()
{
	Super::StartPlay();
	// Wildlife: rabbits and deer scattered through the valley, the same ones every run.
	// Not on Electric Dreams: the animals walk only on the old maps' terrain mesh, and their models do not belong in that forest.
	FRandomStream Rng(2087);
	const FString Here = UGameplayStatics::GetCurrentLevelName(this);
	for (int32 i = 0; i < 36 && Here != TEXT("ElectricDreams_Env") && Here != TEXT("Plains") && Here != TEXT("FirVale") && Here != TEXT("Island"); ++i) // nor on the plain: no animals for now
	{
		const float R = Rng.FRandRange(2500.f, 16000.f), A = Rng.FRandRange(0.f, 2 * PI);
		const FVector Over(R * FMath::Cos(A), R * FMath::Sin(A), 20000.f);
		FHitResult Ground;
		if (!GetWorld()->LineTraceSingleByChannel(Ground, Over, Over - FVector(0, 0, 30000), ECC_Visibility)) continue;
		const FTransform At(FRotator(0, Rng.FRandRange(0.f, 360.f), 0), Ground.ImpactPoint);
		AWWAnimal* Animal = GetWorld()->SpawnActorDeferred<AWWAnimal>(AWWAnimal::StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		Animal->Kind = i % 3 ? EWWAnimal::Rabbit : i % 2 ? EWWAnimal::Stag : EWWAnimal::Doe;
		Animal->FinishSpawning(At);
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("wwbuild"))) // dev: the starter chain in front of the spawn point, for screenshots
	{
		bNoSave = true;
		for (int32 i = 0; i < 3; ++i)
		{
			FHitResult Ground;
			const FVector Over(-350.f + 420.f, -350.f + 350.f * i, 2000.f);
			if (GetWorld()->LineTraceSingleByChannel(Ground, Over, Over - FVector(0, 0, 6000), ECC_Visibility)) Build(i, Ground.ImpactPoint, 180.f, nullptr);
			if (i < 3)
			{
				const FTransform At(FRotator(0, 90, 0), Ground.ImpactPoint + FVector(350, 150, 0));
				AWWAnimal* Animal = GetWorld()->SpawnActorDeferred<AWWAnimal>(AWWAnimal::StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
				Animal->Kind = EWWAnimal(i);
				Animal->FinishSpawning(At);
			}
		}
	}
	if (!Loaded) return;
	for (const FWWSavedMachine& S : Loaded->Machines)
		if (AWWMachine* M = Build(WWRules::Machines().IndexOfByPredicate([&](const FWWMachineDef& D) { return D.Id == S.Def; }), S.Location, S.Yaw, nullptr))
		{
			M->In = S.In;
			M->Out = S.Out;
			M->bUpgraded = S.bUpgraded;
		}
}

void AWWGameMode::Shot()
{
	const double Elapsed = FPlatformTime::Seconds() - SampleStart;
	if (SampleStart && Elapsed > 0)
	{
		UE_LOG(LogTemp, Display, TEXT("WW average FPS %.1f in %.2f seconds"), (GFrameCounter - SampleFrame) / Elapsed, Elapsed);
		if (SampleTook.Num() > 100)
		{
			// The slowest hundredth of the frames as a frame rate, the one slowest frame, and how many took over twice the usual time.
			SampleTook.Sort();
			const int32 Slow = SampleTook.Num() / 100;
			const float Usual = SampleTook[SampleTook.Num() / 2];
			float Sum = 0;
			for (int32 I = SampleTook.Num() - Slow; I < SampleTook.Num(); I++) Sum += SampleTook[I];
			int32 Stops = 0;
			for (const float Took : SampleTook) Stops += Took > 2 * Usual;
			UE_LOG(LogTemp, Display, TEXT("WW slowest frames: low %.1f worst %.1f usual %.1f stops %d of %d"), 1000 * Slow / FMath::Max(Sum, .001f), SampleTook.Last(), Usual, Stops, SampleTook.Num());
		}
		// Where the last frame went: game thread, render thread, GPU.
		UE_LOG(LogTemp, Display, TEXT("WW frame ms: game %.1f render %.1f gpu %.1f"), FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
	}
	{
		const auto Now = [](const TCHAR* Name) { const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Name); return V ? V->GetFloat() : 0.f; };
		const FIntPoint Size = GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport ? GEngine->GameViewport->Viewport->GetSizeXY() : FIntPoint::ZeroValue;
		UE_LOG(LogTemp, Display, TEXT("WW drawn %dx%d at %.0f %%, shadows %.0f, light %.0f, %d shaders still compiling"), Size.X, Size.Y, Now(TEXT("r.ScreenPercentage")),
			Now(TEXT("sg.ShadowQuality")), Now(TEXT("sg.GlobalIlluminationQuality")), GShaderCompilingManager ? GShaderCompilingManager->GetNumRemainingJobs() : 0);
	}
	FTextureMemoryStats Mem; RHIGetTextureMemoryStats(Mem);
	UE_LOG(LogTemp, Display, TEXT("WW draws %d triangles %d  streaming textures %lld MB of pool %lld MB"), GNumDrawCallsRHI[0], GNumPrimitivesDrawnRHI[0], Mem.StreamingMemorySize >> 20, Mem.TexturePoolSize >> 20);
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC && PC->GetPawn())
		UE_LOG(LogTemp, Display, TEXT("WW player at %s"), *PC->GetPawn()->GetActorLocation().ToCompactString());
	int32 Tufts = 0, Beds = 0;
	for (TObjectIterator<UHierarchicalInstancedStaticMeshComponent> G; G; ++G) if (G->GetWorld() == GetWorld() && G->GetClass()->GetName().Contains(TEXT("Grass"))) { ++Beds; Tufts += G->NumBuiltRenderInstances; UE_LOG(LogTemp, Verbose, TEXT("WW grass patch %s: %d, cull %d-%d, seen %d, registered %d, at %s size %.0f"), *GetNameSafe(G->GetStaticMesh()), G->NumBuiltRenderInstances, G->InstanceStartCullDistance, G->InstanceEndCullDistance, G->IsVisible(), G->IsRegistered(), *G->Bounds.Origin.ToCompactString(), G->Bounds.SphereRadius); }
	UE_LOG(LogTemp, Display, TEXT("WW grass: %d tufts in %d patches"), Tufts, Beds);
	if (FString Line; FParse::Value(FCommandLine::Get(), TEXT("wwexec="), Line)) GetWorld()->GetFirstPlayerController()->ConsoleCommand(Line); // dev: a console command just before the shot
	// dev: -wwshotname=<name> says what the picture is called, so several runs at once do not take each other's number
	if (FString Name; FParse::Value(FCommandLine::Get(), TEXT("wwshotname="), Name)) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots") / Name + TEXT(".png"), true, false);
	else FScreenshotRequest::RequestScreenshot(true);
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float) { FPlatformMisc::RequestExit(false); return false; }), 2.f);
}

void AWWGameMode::SelfTest()
{
	AWWGameState* GS = GetGameState<AWWGameState>();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AWWCharacter* C = PC ? Cast<AWWCharacter>(PC->GetPawn()) : nullptr;
	AWWStation* Bench = nullptr; AWWStation* Market = nullptr; AWWStation* Beacon = nullptr;
	for (TActorIterator<AWWStation> It(GetWorld()); It; ++It)
		(It->Type == EWWStationType::Workbench ? Bench : It->Type == EWWStationType::Market ? Market : Beacon) = *It;
	AWWResourceNode* Tree = nullptr;
	for (TActorIterator<AWWResourceNode> It(GetWorld()); It && !Tree; ++It) if (It->Item == "Wood") Tree = *It;

	int32 Fails = 0;
	auto Expect = [&Fails](bool bOk, const TCHAR* What) { if (!bOk) { ++Fails; UE_LOG(LogTemp, Error, TEXT("WW SELFTEST FAIL: %s"), What); } };
	Expect(GS && C && Bench && Market && Beacon && Tree, TEXT("level has a player, three stations and a tree"));
	if (Fails) return;
	int32 Trees = 0, Floating = 0;
	for (TActorIterator<AStaticMeshActor> Ground(GetWorld()); Ground; ++Ground)
	{
		if (!Ground->ActorHasTag("Terrain")) continue;
		FCollisionQueryParams Query;
		Query.bTraceComplex = true;
		for (TActorIterator<AWWResourceNode> It(GetWorld()); It; ++It)
		{
			if (It->TrunkRadius <= 0.f) continue;
			++Trees;
			const FVector Base = It->GetActorLocation();
			const FVector Up(0, 0, 15000);
			FHitResult Hit;
			if (!Ground->GetStaticMeshComponent()->LineTraceComponent(Hit, Base + Up, Base - Up, Query)
				|| Base.Z > Hit.ImpactPoint.Z + 1) ++Floating;
		}
	}
	UE_LOG(LogTemp, Display, TEXT("WW ground check: %d trees, %d unsupported"), Trees, Floating);
	Expect(Trees > 0 && !Floating, TEXT("tree roots intersect the terrain"));
	UWWInventoryComponent* Inv = C->Inventory;
	Inv->SetStacks({});
	auto Craft = [&](FName Item, int32 Times) { const int32 I = WWRules::Recipes().IndexOfByPredicate([&](const FWWRecipe& R) { return R.Output == Item; }); while (Times-- > 0) Bench->Use(I, Inv); };

	Expect(!Tree->Hit(Inv, EWWTool::Pickaxe) && Inv->CountOf("Wood") == 0, TEXT("a pickaxe does not cut a tree"));
	Expect(Tree->Hit(Inv, EWWTool::Axe) && Inv->CountOf("Wood") == 0, TEXT("a tree that stands gives no wood"));
	for (int32 i = 1; i < Tree->Hits; ++i) Tree->Hit(Inv, EWWTool::Axe);
	Expect(Inv->CountOf("Wood") == Tree->YieldPerHit * Tree->Hits, TEXT("a felled tree gives all of it at once"));
	Expect(Tree->bSpent && !Tree->Hit(Inv, EWWTool::Axe), TEXT("a felled tree gives nothing more"));

	Inv->SetStacks({ { "Wood", 10 } });
	GS->Evaluate(Inv);
	Expect(GS->Objective == 1, TEXT("10 wood completes objective 0"));
	Craft("Plank", 5);
	Expect(Inv->CountOf("Plank") == 5 && Inv->CountOf("Wood") == 0, TEXT("5 planks from 10 wood"));
	Craft("Plank", 1);
	Expect(Inv->CountOf("Plank") == 5, TEXT("no plank without wood"));
	Expect(GS->Objective == 2, TEXT("4 planks complete objective 1"));
	Inv->Add("Plank", 3);
	Market->Use(WWRules::Sellable().IndexOfByKey(FName("Plank")), Inv);
	Expect(GS->Money == 32 && Inv->CountOf("Plank") == 0 && GS->Objective == 3, TEXT("8 planks sell for 32 marks and complete objective 2"));
	Inv->SetStacks({ { "Stone", 8 }, { "IronOre", 8 }, { "Wood", 16 } });
	GS->Evaluate(Inv);
	Expect(GS->Objective == 4, TEXT("stone and ore complete objective 3"));
	Craft("Plank", 6); Craft("IronFitting", 4); Craft("StoneBrick", 4); Craft(WWRules::BeaconParts, 1);
	Expect(Inv->CountOf(WWRules::BeaconParts) == 1 && Inv->GetStacks().Num() == 1 && GS->Objective == 5, TEXT("beacon parts use up exactly their ingredients"));
	Beacon->Use(0, Inv);
	Expect(!GS->bBeaconRepaired && Inv->CountOf(WWRules::BeaconParts) == 1, TEXT("32 marks do not buy the repair"));
	GS->Money = 75;
	Beacon->Use(0, Inv);
	Expect(GS->bBeaconRepaired && GS->Money == 15 && Inv->GetStacks().IsEmpty() && GS->Objective == 6, TEXT("repair costs parts and 60 marks and ends the chapter"));

	// Automation: three machines side by side turn a standing tree into marks with nobody touching them.
	Inv->SetStacks({ { "Plank", 20 }, { "Stone", 4 } });
	GS->Money = 0;
	const FVector At = Tree->GetActorLocation() + FVector(300, 0, 0);
	AWWMachine* Logger = Build(0, At, 0, Inv);
	AWWMachine* Saw = Build(1, At + FVector(400, 0, 0), 0, Inv);
	AWWMachine* Depot = Build(2, At + FVector(800, 0, 0), 0, Inv);
	Expect(Logger && Saw && Depot && Inv->GetStacks().IsEmpty(), TEXT("logger, sawmill and depot cost exactly 20 planks and 4 stone"));
	Expect(!Build(0, At, 0, Inv), TEXT("nothing is built without materials"));
	if (Logger && Saw && Depot)
	{
		for (int32 i = 0; i < 60; ++i) { Logger->Work(); Saw->Work(); Depot->Work(); }
		Expect(Logger->Target == Saw && Saw->Target == Depot, TEXT("each machine links to the nearest one that uses its output"));
		Expect(GS->Money >= 20 && Depot->Earned == GS->Money, TEXT("the chain earns marks by itself"));
		const int32 Before = GS->Money;
		UStaticMesh* Model = Saw->Mesh->GetStaticMesh();
		const float Size = Saw->Info().Scale;
		Expect(AWWCharacter::SupportedSite(GetWorld(), FVector(-900, 0, 0), 45.f, Model, Size), TEXT("open flat ground accepts rotated saw"));
		Expect(!AWWCharacter::SupportedSite(GetWorld(), FVector(-900, 0, 100), 45.f, Model, Size), TEXT("no suspended machine"));
		Expect(!AWWCharacter::SupportedSite(GetWorld(), Saw->GetActorLocation(), 0, Model, Size), TEXT("no machine overlap"));
		GS->Money = 0;
		Saw->Use(3, Inv);
		Expect(!Saw->bUpgraded, TEXT("no upgrade without funds"));
		GS->Money = Before;
		Saw->Use(3, Inv);
		Saw->Use(3, Inv);
		Expect(Saw->CycleSeconds() == 2 && GS->Money == Before - AWWMachine::UpgradeCost, TEXT("upgrade charges once"));
		Saw->Use(2, Inv);
		Expect(Inv->CountOf("Plank") >= 8 && Inv->CountOf("Stone") == 4 && GS->Money == Before, TEXT("dismantling gives the cost and the contents back"));
		Logger->Destroy();
		Depot->Destroy();
	}

	// Every line the game can show has a translation.
	TArray<FString> Lines;
	for (const FWWObjective& O : WWRules::Objectives()) { Lines.Add(O.Text); Lines.Add(O.Radio); }
	for (const FWWMachineDef& D : WWRules::Machines()) { Lines.Add(D.Name); Lines.Add(D.About); }
	for (const FWWRecipe& R : WWRules::Recipes()) Lines.Add(FName::NameToDisplayString(R.Output.ToString(), false));
	for (FName Item : WWRules::Sellable()) Lines.Add(FName::NameToDisplayString(Item.ToString(), false));
	for (const FWWSettingRow& R : WWSettingRows()) { Lines.Add(R.Label); if (R.About) Lines.Add(R.About); }
	for (const FString& L : Lines) Expect(WWHasText(*L), *FString::Printf(TEXT("no translation for: %s"), *L.Left(60)));

	UE_LOG(LogTemp, Display, TEXT("WW SELFTEST %s"), Fails ? TEXT("FAILED") : TEXT("PASS"));
}

void AWWGameMode::PostLogin(APlayerController* NewPlayer)
{
	Super::PostLogin(NewPlayer);
	if (Loaded && NewPlayer->IsLocalController())
		if (const AWWCharacter* C = Cast<AWWCharacter>(NewPlayer->GetPawn()))
			C->Inventory->SetStacks(Loaded->HostStacks);
}

void AWWGameMode::SaveNow()
{
	const AWWGameState* GS = GetGameState<AWWGameState>();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const AWWCharacter* C = PC ? Cast<AWWCharacter>(PC->GetPawn()) : nullptr;
	if (bNoSave || !GS || !C) return; // never overwrite a good save with an empty one during shutdown

	UWWSaveGame* S = NewObject<UWWSaveGame>();
	S->Money = GS->Money;
	S->Objective = GS->Objective;
	S->bBeaconRepaired = GS->bBeaconRepaired;
	S->HostStacks = C->Inventory->GetStacks();
	for (TActorIterator<AWWMachine> It(GetWorld()); It; ++It)
		if (WWRules::Machines().IsValidIndex(It->Def))
			S->Machines.Add({ It->Info().Id, It->GetActorLocation(), float(It->GetActorRotation().Yaw), It->In, It->Out, It->bUpgraded });
	UGameplayStatics::SaveGameToSlot(S, SaveSlot, 0);
}

void AWWGameMode::EndPlay(const EEndPlayReason::Type Reason)
{
	SaveNow();
	Super::EndPlay(Reason);
}
