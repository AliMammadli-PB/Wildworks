// The last part of the way into the world: the land and the camp are there, the picture is not yet. Shaders are made the moment something is first seen, textures and shapes come from the disk
// when they are first drawn, shadows and the light thrown back from the ground build up over some seconds. All of it happens behind the loading picture: the eye is turned round twice and down to
// the ground, each look stays until nothing is on the way for it any more, and at last the player's own look stands still until light and shadow have settled. That may take a minute or two.
#include "GenesisSession.h"
#include "GenesisScene.h"
#include "GenesisSignal.h"
#include "WWCharacter.h"
#include "WWAnimal.h"
#include "WWDiary.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWLoading.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWVersion.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "Camera/CameraTypes.h"
#include "Components/PointLightComponent.h"
#include "ContentStreaming.h"
#include "Engine/AssetManager.h"
#include "Engine/ObjectLibrary.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StreamableManager.h"
#include "Engine/StreamableRenderAsset.h"
#include "EngineUtils.h"
#include "GameFramework/WorldSettings.h"
#include "Sound/SoundWave.h"
#include "LandscapeProxy.h"
#include "LandscapeSubsystem.h"
#include "PipelineStateCache.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectIterator.h"

namespace WWReady
{
	constexpr int32 Round=8, Looks=2*Round+2; // eight looks round, two down to the ground, eight round again to see that nothing new comes; then the player's own (Looks+1)
	constexpr double Longest=240,      // seconds; a slow processor with no shader made yet, a slow disk
		MayPass=90,                     // the way out of a start that hangs: from then on Enter goes in as it is
		TitleLongest=150, TitleIdle=25, TitlePass=20;
	/** Where the eye looks at step N, 1 to Looks. */
	FRotator Look(int32 N,double Yaw)
	{
		if (N==Round+1||N==Round+2) return FRotator(-50,Yaw+(N==Round+1?0:180),0);
		return FRotator(-6,Yaw+360./Round*(N>Round?N-Round-2:N-1),0);
	}
	/** The share of the whole way that is done when step N begins: the first look makes most of the shaders, the last waits for the light. */
	float Behind(int32 N) {return N<=1?0.f:N>Looks+1?1.f:.3f+.5f*float(N-2)/(Looks-1);}
	bool bRests=false;                  // the world does: the title's, and one that is being furnished
	int32 Peeks=0;                      // see Opening
	TSharedPtr<FStreamableHandle> Kept;  // the models and sounds of the world he leaves, until the title has its own hold of them
	TSharedPtr<FStreamableHandle> Stock; // what the next world will read, held from the title until it is played. The session cannot keep it: it goes with its map

	/** What play would read from the disk at its first need, a file at a time: sounds, icons, skins, small models. */
	void Small(TArray<FSoftObjectPath>& Want)
	{
		auto* Library=UObjectLibrary::CreateLibrary(UObject::StaticClass(),false,true);
		Library->LoadAssetDataFromPaths({TEXT("/Game/Audio"),TEXT("/Game/Genesis"),TEXT("/Game/Props/FX")});
		TArray<FAssetData> All;
		Library->GetAssetDataList(All);
		for (const FAssetData& One:All)
		{
			const FString Its=One.AssetName.ToString(),In=One.PackagePath.ToString();
			if (In==TEXT("/Game/Audio")||(In==TEXT("/Game/Genesis")&&Its.StartsWith(TEXT("M_")))||(In==TEXT("/Game/Genesis/Room")&&(Its==TEXT("RaufHere")||Its==TEXT("RaufHair")||Its==TEXT("RaufNape")))||In==TEXT("/Game/Genesis/Room/guest")||(In==TEXT("/Game/Genesis/UI")&&(Its.StartsWith(TEXT("Icon_"))||Its.StartsWith(TEXT("Glyph_"))))) Want.Add(One.GetSoftObjectPath());
			// The machines and his house were read as the building menu was first opened and the house first set down: 371 and 345 ms (b20); the chess table and the lamps of its cellar still were, 278 ms (b23). And the chips of the first blow.
			else if ((In.StartsWith(TEXT("/Game/Genesis/Works/"))||In.StartsWith(TEXT("/Game/Genesis/Found/GX_BigHouse"))||In.StartsWith(TEXT("/Game/Genesis/Found/GX_LearnBoard"))||In.StartsWith(TEXT("/Game/Genesis/Found/GX_Chess"))||In.StartsWith(TEXT("/Game/Genesis/Found/GX_Domino"))||In.StartsWith(TEXT("/Game/Genesis/Found/GX_HangLamp"))||In==TEXT("/Game/Props/FX"))&&One.AssetClassPath==UStaticMesh::StaticClass()->GetClassPathName()) Want.Add(One.GetSoftObjectPath());
			// What the story of 23:16 sets down as play begins (GenesisTrail.cpp, Lay).
			else if (One.AssetClassPath==UStaticMesh::StaticClass()->GetClassPathName()) for (const TCHAR* Of:{TEXT("OldB"),TEXT("Radio"),TEXT("ScratchWall"),TEXT("WallRubble"),TEXT("TapeBox"),TEXT("Vest"),TEXT("Canopy"),TEXT("ShipTable"),TEXT("Reader"),TEXT("Antenna"),TEXT("Diagram"),TEXT("Plate4"),TEXT("SeatStump")})
				if (In.StartsWith(FString::Printf(TEXT("/Game/Genesis/Found/GX_%s"),Of))||Its==TEXT("GX_Plug")||Its==TEXT("GX_WireSeg")) {Want.Add(One.GetSoftObjectPath());break;} // and what joins his first machine
		}
		for (const TCHAR* Its:{TEXT("FluePipe"),TEXT("FlueCap"),TEXT("FlueCollar"),TEXT("Torch"),TEXT("Grouse"),TEXT("Gull"),TEXT("Duck"),TEXT("DuckSwim"),TEXT("Lizard"),TEXT("LizardRun"),TEXT("BadgeBoard"),TEXT("Badge")})
			Want.Add(FSoftObjectPath(FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),Its,Its,Its)));
	}
	/** What furnishing the island reads: its plants and stones, the animals, the trunks and rocks, the mine and the filter house. */
	void Large(TArray<FSoftObjectPath>& Want)
	{
		AWWIsland::Wants(Want);
		AWWAnimal::Wants(Want);
		auto* Library=UObjectLibrary::CreateLibrary(UStaticMesh::StaticClass(),false,true);
		Library->LoadAssetDataFromPath(TEXT("/Game/Genesis/Found"));
		TArray<FAssetData> All;
		Library->GetAssetDataList(All);
		for (const FAssetData& One:All)
			for (const TCHAR* Word:{TEXT("GX_Mine"),TEXT("GX_Filter"),TEXT("GX_Relay"),TEXT("GX_Lode"),TEXT("GX_TrunkTwigs"),TEXT("GX_WoodWild"),TEXT("GX_Hang")})
				if (One.AssetName.ToString().StartsWith(Word)) {Want.AddUnique(One.GetSoftObjectPath());break;}
		for (const TCHAR* Its:{TEXT("fir_tree_01/StaticMeshes/SM_Fir_A.SM_Fir_A"),TEXT("fir_tree_01/StaticMeshes/SM_Fir_B.SM_Fir_B"),TEXT("fir_tree_01/StaticMeshes/SM_Fir_C.SM_Fir_C"),TEXT("tree_stump_01/StaticMeshes/tree_stump_01.tree_stump_01"),
			TEXT("rock_moss_set_01/StaticMeshes/SM_Rock_01.SM_Rock_01"),TEXT("rock_moss_set_01/StaticMeshes/SM_Rock_03.SM_Rock_03"),TEXT("rock_moss_set_01/StaticMeshes/SM_Rock_05.SM_Rock_05"),TEXT("namaqualand_boulder_04/StaticMeshes/namaqualand_boulder_04.namaqualand_boulder_04")})
			Want.AddUnique(FSoftObjectPath(FString(TEXT("/Game/Props/"))+Its));
	}

	void Rest(bool bNow)
	{
		bRests=bNow;
		if (GEngine&&GEngine->GameViewport) GEngine->GameViewport->bDisableWorldRendering=bNow;
	}
	// A standing picture needs no thousand frames a second. The player's own limit comes back with the world.
	void Limit(bool bNow)
	{
		static IConsoleVariable* Most=IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS")); // asked every frame of the title
		const float Own=UWWUserSettings::Get()->GetFrameRateLimit(),Want=!bNow?Own:Own>0?FMath::Min(Own,120.f):120.f;
		if (Most&&!FMath::IsNearlyEqual(Most->GetFloat(),Want)) Most->SetWithCurrentPriority(Want);
	}
}

// The program has just begun. The engine makes the shaders ready that every picture needs, some thousands on a computer that sees the game for the first time or has a new driver, and until then
// the title waits behind the loading picture. Once for each start; on later ones the driver has them and it is over in a moment.
void UGenesisSession::Opening()
{
	static bool bOver=false;
	if (bOver||Title!=1) {bOpens=false;return;}
	auto* PC=Cast<APlayerController>(C->GetController());
	const double Now1=FPlatformTime::Seconds();
	const int32 Left=WWDiary::Shaders();
	if (!bOpens)
	{
		bOpens=true;
		ReadyFrom=ReadyLast=ReadyMoved=Now1;ReadyMean=.05;ReadyCalm=ReadyMost=0;
		PipelineStateCache::PrecachePSOsBoostToHighestPriority(true);
	}
	const double Took=Now1-ReadyLast,Been=Now1-ReadyFrom;
	ReadyLast=Now1;
	if (Left!=ReadyLeft) ReadyMoved=Now1;
	ReadyLeft=Left;ReadyMost=FMath::Max(ReadyMost,Left);
	ReadyCalm=bPlaced&&Left==0&&GetNumAsyncPackages()==0&&Took<ReadyMean*1.7+.012?ReadyCalm+1:0;
	ReadyMean=FMath::Lerp(ReadyMean,FMath::Min(Took,.3),.12);
	const bool bPass=Been>WWReady::TitlePass&&PC&&PC->WasInputKeyJustPressed(EKeys::Enter);
	if (WWReady::Peeks>0&&WWReady::Peeks<3) {WWReady::Rest(++WWReady::Peeks==3);return;}
	if (ReadyEnd<=0&&(ReadyCalm<12||Been<1.5)&&!bPass&&Been<WWReady::TitleLongest&&(Been<WWReady::TitleIdle||Now1-ReadyMoved<WWReady::TitleIdle/2))
	{
		ReadyShare=.96f*(ReadyMost>0?1.f-float(Left)/ReadyMost:FMath::Min(ReadyCalm/12.f,1.f));
		return;
	}
	// The title's world is drawn twice now and then never again. What the engine foresaw is made by now; what it could not foresee is made here, behind the picture, and not in the first look at the
	// island. Drawn at the very beginning, as it was, that one picture stood still for five seconds.
	if (!bPass&&!WWReady::Peeks&&WWReady::bRests) {WWReady::Peeks=1;WWReady::Rest(false);return;} // and what it asks for is waited for as before
	if (!BarFull(Now1)&&!bPass) return;
	WWReady::Peeks=3;
	PipelineStateCache::PrecachePSOsBoostToHighestPriority(false);
	bOver=true;bOpens=false;ReadyFrom=ReadyEnd=0;
	WWNote(TEXT("the title is open after %.1f s behind the loading picture%s; at most %d shaders on the way at once, a frame takes %.0f ms"),Been,bPass?TEXT(", the player did not want to wait"):TEXT(""),ReadyMost,ReadyMean*1000);
}

// On the title a painted picture covers the whole screen, and the world behind it was drawn all the same: with everything at Cinematic an RTX 5060 Ti with 8 GB gave three frames a second there
// (a player's log, 0.9.5), and the menu hardly answered.
// A world that is being furnished rests as well (Furnish, Arrange): its frames are then a few thousandths of a second long, and it can be done in many of them without taking longer.
void UGenesisSession::TitleRests(bool bFirst)
{
	const bool bPage=Title>0&&Title!=9&&!C->bOwuiOpen&&!C->GetWorld()->GetMapName().EndsWith(TEXT("ElectricDreams_Env")),bNow=bPage||(!Title&&!bPlaced&&PlacementStage>0);
	Opening();
	const bool bPeeks=bPage&&bOpens&&WWReady::Peeks>0&&WWReady::Peeks<3;
	static bool bHeard=false;
	if (bNow&&!bHeard) FCoreUObjectDelegates::PreLoadMapWithContext.AddLambda([](const FWorldContext&,const FString&) {UWWUserSettings::Get()->GenRests(false);WWReady::Rest(false);WWReady::Limit(false);}); // whatever comes next is drawn
	bHeard|=bNow;
	if (!bPeeks&&bNow!=WWReady::bRests&&(UWWUserSettings::Get()->GenRests(bNow)||!bNow)) // back from play it takes some frames
	{
		WWReady::Rest(bNow);
		if (!bNow) WWReady::Limit(false);
		WWNote(TEXT("the world behind the %s %s"),Title?TEXT("title"):TEXT("loading picture"),bNow?TEXT("is not drawn"):TEXT("is drawn again"));
	}
	if (bPage) WWReady::Limit(true); // every frame: the settings page writes its own
	if (bFirst) return;
	if (bPage&&!bOpens&&!WWReady::Stock.IsValid()) // the title is open: while the player chooses, the island's things come from the disk
	{
		TArray<FSoftObjectPath> Want;
		WWReady::Large(Want);WWReady::Small(Want);
		for (const auto& M:Models) if (M.Value) Want.AddUnique(FSoftObjectPath(M.Value.Get())); // the title has these: they stay for the island instead of being thrown out and read again
		for (const auto& W:Sounds) if (W.Value) Want.AddUnique(FSoftObjectPath(W.Value.Get()));
		WWNote(TEXT("read beside the title: %d models, sounds and pictures"),Want.Num());
		WWReady::Stock=UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Want));
		WWReady::Kept.Reset();
	}
	if (bPage) // with Reflex on, the limit is left to the card, and a card that draws nothing does not keep it: 860 frames a second behind the loading picture, while shaders wait for the processor
	{
		static double Last=0;
		if (const double Early=Last+(bOpens?1/60.:1/125.)-FPlatformTime::Seconds();Early>.001) FPlatformProcess::Sleep(float(Early));
		Last=FPlatformTime::Seconds();
	}
	if (Title==1&&UWWUserSettings::Get()->bRefitted)
	{
		UWWUserSettings::Get()->bRefitted=false;
		Feedback(Tr(TEXT("Qrafika videokartına uyğunlaşdırıldı. İstəsən, Ayarlar, Qrafika-dan dəyiş"),TEXT("The graphics now fit your card. You can change them in Settings, Graphics"),TEXT("Grafik ekran kartına uyarlandı. İstersen Ayarlar, Grafik'ten değiştir")));
		ToastTime=15;
	}
	static bool bTold=false;
	if (Title==1&&!bOpens&&!bTold&&ToastTime<=0)
	{
		bTold=true;
		if (WWDiary::Cut())
		{
			Feedback(Tr(TEXT("Keçən dəfə oyun yarımçıq bağlandı. Problemi bildirsən, oyunun qeydləri də göndərilir"),TEXT("Last time the game did not close by itself. If you report the problem, the game's notes are sent with it"),TEXT("Geçen sefer oyun yarıda kapandı. Sorunu bildirirsen oyunun kayıtları da gönderilir")));
			ToastTime=12;
		}
	}
}

// On the way to the title the engine threw out 132 models and read them again in the same second: a third of the 1.0 to 1.3 s it stood after the finale (352).
void UGenesisSession::KeepModels()
{
	TArray<FSoftObjectPath> Want;
	for (const auto& M:Models) if (M.Value) Want.AddUnique(FSoftObjectPath(M.Value.Get()));
	for (const auto& W:Sounds) if (W.Value) Want.AddUnique(FSoftObjectPath(W.Value.Get()));
	if (!Want.IsEmpty()) WWReady::Kept=UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Want));
}

// Sounds, icons and small models were read from the disk in the very frame that first asked for them: a bird, a stove pipe, all the pictures of the pack when it is opened. They are some
// tens of megabytes together, and are fetched while the loading picture is there.
void UGenesisSession::Fetch()
{
	if (Soon.IsValid()) return;
	TArray<FSoftObjectPath> Want;
	WWReady::Small(Want);
	WWNote(TEXT("fetched before play: %d sounds, icons, skins and small models"),Want.Num());
	Soon=UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Want));
}

// ---- the furnishing of a streamed map. It read four hundred files and set out some thousand things in one frame of 2.2 seconds and one of .7 (an RTX 5080, a Ryzen 9800X3D): the picture stood,
// Windows had no answer. Now the files come beside the picture, and each part has a frame of its own. The order is the old one: what a part finds must not depend on how it was cut.
bool UGenesisSession::Stocked()
{
	WWReady::Kept.Reset();
	if (!WWReady::Stock.IsValid()) // begun without the title, or faster than it could read
	{
		TArray<FSoftObjectPath> Want;
		WWReady::Large(Want);WWReady::Small(Want);
		WWReady::Stock=UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Want));
	}
	const bool bAll=!WWReady::Stock.IsValid()||WWReady::Stock->HasLoadCompletedOrStalled()||WWReady::Stock->WasCanceled()||PlaceWait>90; // what has not come by then each part reads for itself
	if (auto* Set=C->GetWorld()->GetWorldSettings()) Set->bHighPriorityLoadingLocal=!bAll; // more of each frame for it: nothing else is on the screen
	return bAll;
}
bool UGenesisSession::Furnish()
{
	const FWWStep Step1(TEXT("furnishing the land"));
	const double Until=FPlatformTime::Seconds()+.025;
	switch (PlacePart++)
	{
	case 0: Seams();return false;
	case 1: if (!OwnTrees(Until)) PlacePart=1;return false; // again in the next frame
	case 2: SpawnNodes();return false;
	case 3: FindOil();return false;
	case 4: FindBeds();return false;
	case 5: FindWild();return false;
	default: break;
	}
	const bool bVale=Slot==TEXT("Genesis_FirVale"); // the camps, the island and the animals are that map's alone
	if (!bVale) return true;
	switch (PlacePart-1)
	{
	case 6: Camps();return false;
	case 7: MakeWay();return false;
	case 8: FindClay();return false;
	case 9: FindIsland();return false;
	default: break;
	}
	constexpr int32 Isle1=10,Parts=8;
	if (const int32 Part=PlacePart-1-Isle1;Part<Parts) {if (FillIsland(Part)) PlacePart=Isle1+Parts;return false;}
	if (PlacePart-1==Isle1+Parts)
	{
		if (auto* Isle=AWWIsland::Of(C);Isle&&!Isle->Settle(C->GetActorLocation(),.025)) PlacePart--;
		return false;
	}
	if (PlacePart-1==Isle1+Parts+1) {ValeTrees();return false;}
	SeedWild();
	return true;
}
bool UGenesisSession::Arrange()
{
	const FWWStep Step1(TEXT("furnishing the land"));
	const double Until=FPlatformTime::Seconds()+.025;
	switch (PlacePart++)
	{
	case 0:
		PlaceNodes.Reset();
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) PlaceNodes.Add(*A);
		return false;
	case 1:
		for (int32 N=0;N<PlaceNodes.Num();N++)
		{
			auto* A=PlaceNodes[N].Get();
			if (!A) continue;
			if (A->Item=="Wood") Dress(A);
			if (const int32 I=S->Cut.IndexOfByPredicate([&](FVector P){return UGenesisSave::SameTree(P,A->GetActorLocation());});I>=0)
			{
				A->StayFelled(S->CutWhere.IsValidIndex(I)?S->CutWhere[I]:FVector::ZeroVector);
				if (!A->OwnStump()) A->SetActorEnableCollision(false);
			}
			else Scar(A);
			if (FPlatformTime::Seconds()>Until&&!Ground) {PlaceNodes.RemoveAt(0,N+1);PlacePart=1;return false;}
		}
		PlaceNodes.Reset();
		Unhang();
		return false;
	case 2:
	{
		FVector At(0,0,-2000000);
		for (int32 I=0;I<8&&At.Z<-1000000;I++) At=Land(Origin+FVector(1360,420,0).RotateAngleAxis(45*I,FVector::UpVector)); // the next spot round the camp if this one has no ground
		Station=Spawn("Station",At,197); // its door to the camp
		// The hut is wider than the one of the first versions: where an older save has built close to it, that one stays.
		if (S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind!="Pole"&&FVector::DistSquared2D(U.Pos,At)<330.*330;}))
			if (auto* Old=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/FieldKit/StaticMeshes/GX_Station.GX_Station"),nullptr,LOAD_NoWarn|LOAD_Quiet)) Station->GetStaticMeshComponent()->SetStaticMesh(Old);
		if (S->Milestones.Contains("Genesis")) Awaken(false);
		return false;
	}
	case 3: SpawnPickups();return false;
	case 4: if (BeginEra>0) Grown(BeginEra);return false;
	case 5:
		for (const FVector& P:TArray<FVector>(S->Cut)) Lend(P,60,1); // felled out there: its stump stands from the start
		return false;
	case 6: Lend(C->GetActorLocation(),3500,999);return false;
	case 7: Berries();return false;
	default: break;
	}
	if (!ValeFloor()) {PlacePart=8;return false;} // after everything that lies about: it leaves room for it
	return true;
}

// The first lamp that throws a shadow needs shaders of its own, and so does the way of drawing many lamps at night (Shades): made in play, each stopped the game, .7 s on an RTX 5080. A small lamp
// stands in every look but the player's own, in the first round with the plain way, after it with the other.
extern UPointLightComponent* GXLight(AActor* On,USceneComponent* To,FVector At,float Candela,float Reach,FLinearColor Tint);
void UGenesisSession::TryLamp()
{
	const int32 Quality=UWWUserSettings::Get()->GetShadowQuality();
	const bool bLast=ReadyWay>WWReady::Looks;
	if (!bLast&&!ReadyLamp.IsValid()&&Quality>=2)
	{
		ReadyLamp=GXLight(C,C->GetRootComponent(),FVector::ZeroVector,11,900,FLinearColor(1,.7f,.4f));
		ReadyLamp->SetAbsolute(true,true,true);
		ReadyLamp->SetCastShadows(true);
	}
	if (bLast&&ReadyLamp.IsValid()) {ReadyLamp->DestroyComponent();ReadyLamp.Reset();Shades();HouseLight();} // as the world itself wants it
	if (bLast||!ReadyLamp.IsValid()) return;
	ReadyLamp->SetWorldLocation(C->GetActorLocation()+FVector(0,0,64)+WWReady::Look(ReadyWay,ReadyView.Yaw).Vector()*260+FVector(0,0,-30));
	static IConsoleVariable* const Many=IConsoleManager::Get().FindConsoleVariable(TEXT("r.MegaLights.Allowed"));
	const int32 Want=Quality>=3&&ReadyWay>WWReady::Round+2&&!FParse::Param(FCommandLine::Get(),TEXT("wwnomega"))?1:0;
	if (Many&&Many->GetInt()!=Want) Many->Set(Want,ECVF_SetByGameSetting);
}

// A computer on which the picture crawls tells in its diary what takes the time: behind the loading picture each part of it is made coarse for some frames, one after the other, and the frames are
// timed. Once for each version. True while it goes on.
bool UGenesisSession::Weighs(double Took)
{
	static const TCHAR* Parts[]={TEXT("nothing"),TEXT("r.ScreenPercentage"),TEXT("sg.ShadowQuality"),TEXT("sg.GlobalIlluminationQuality"),TEXT("sg.ReflectionQuality"),TEXT("sg.ShadingQuality"),TEXT("sg.PostProcessQuality"),TEXT("sg.ViewDistanceQuality")};
	constexpr int32 Settle=5,Count=5,Most=UE_ARRAY_COUNT(Parts);
	if (WeighAt>=Most) return false;
	if (WeighAt<0)
	{
		FString Had;
		if (GConfig) GConfig->GetString(TEXT("Wildworks"),TEXT("Weighed"),Had,GGameUserSettingsIni);
		if (Had==WW_VERSION) {WeighAt=Most;return false;}
		if (GConfig) {GConfig->SetString(TEXT("Wildworks"),TEXT("Weighed"),WW_VERSION,GGameUserSettingsIni);GConfig->Flush(false,GGameUserSettingsIni);}
		WeighAt=WeighFrame=0;WeighSum=0;WeighTold.Reset();
	}
	auto* Part=IConsoleManager::Get().FindConsoleVariable(Parts[WeighAt]);
	if (WeighFrame==0&&Part) {WeighWas=Part->GetFloat();Part->SetWithCurrentPriority(WeighAt==1?FMath::Max(25.f,WeighWas*.5f):0.f);}
	if (++WeighFrame>Settle) WeighSum+=Took;
	if (WeighFrame<Settle+Count) return true;
	if (Part) Part->SetWithCurrentPriority(WeighWas);
	WeighTold+=FString::Printf(TEXT("%s %s %.0f ms"),WeighAt?TEXT(","):TEXT(""),WeighAt==0?TEXT("as it is"):WeighAt==1?TEXT("half the pixels"):*FString(Parts[WeighAt]).Mid(3).Replace(TEXT("Quality"),TEXT(" lowest")),WeighSum/Count*1000);
	WeighFrame=0;WeighSum=0;
	if (++WeighAt<Most) return true;
	double Used=0,May=0,Beside=0;
	WWDiary::CardMemory(Used,May,Beside);
	WWNote(TEXT("WHAT TAKES THE TIME, a frame with:%s | the card's memory %.0f of %.0f MB, %.0f beside it | %s"),*WeighTold,Used,May,Beside,*WWPicture());
	return false;
}

// The bar is seen to reach its end before the picture goes.
bool UGenesisSession::BarFull(double Now1)
{
	ReadyShare=1;
	if (ReadyEnd<=0) ReadyEnd=Now1;
	return LoadShown>=.995f||Now1-ReadyEnd>1.5;
}

// While the picture is made ready the camera looks where Ready wants it, whatever the film, the waking or the player's body do with it.
void UGenesisSession::ReadyLook(FMinimalViewInfo& Out) const
{
	if (!bGetsReady||ReadyFrom<=0||ReadyWay<1||ReadyWay>WWReady::Looks) return;
	Out.Location=C->GetActorLocation()+FVector(0,0,64);
	Out.Rotation=WWReady::Look(ReadyWay,ReadyView.Yaw);
}

// What is on the way and can be counted: shaders, packages, pieces of land, grass that is being sown (a few pieces a frame) and what textures and shapes have been asked for and not come yet.
// The engine has no number for Nanite's pages, for shadows and for the light that Lumen gathers: for these every look is drawn for a while after all else is there.
bool UGenesisSession::Ready(float Dt)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	const double Now1=FPlatformTime::Seconds();
	auto* World=C->GetWorld();
	auto* Cells=World->GetSubsystem<UWorldPartitionSubsystem>();
	auto* Lands=World->GetSubsystem<ULandscapeSubsystem>();
	const int32 Left=WWDiary::Shaders(),Packs=GetNumAsyncPackages();
	const bool bLand=!Cells||Cells->IsAllStreamingCompleted();
	if (auto* Set=World->GetWorldSettings()) Set->bHighPriorityLoadingLocal=Packs>0;
	int32 Grass=0; // pieces sown. Its tasks are over within the frame while it is hurried, so only the growing number tells that more is to come; those left behind are dropped again
	for (TActorIterator<ALandscapeProxy> A(World);A;++A) Grass+=A->FoliageCache.CachedGrassComps.Num();
	auto Next=[&]
	{
		// The second round only asks whether anything new still comes. Three of its looks in a row at which nothing was on the way have answered that.
		ReadyQuiet=ReadyWay>WWReady::Round+2&&!bReadyLate?ReadyQuiet+1:0;bReadyLate=false;
		if (ReadyQuiet>=3&&ReadyWay<WWReady::Looks) {ReadyWay=WWReady::Looks;ReadyQuiet=0;}
		ReadyWay++;ReadyCalm=ReadySeen=0;ReadyLookAt=ReadyMoved=ReadyBusy=Now1;ReadyLeast=MAX_int32;
	};
	if (ReadyFrom<=0)
	{
		ReadyFrom=ReadyLast=Now1;ReadyEnd=ReadyCount=0;ReadyGrass=0;ReadyGrew=Now1;
		ReadyView=PC?PC->GetControlRotation():FRotator::ZeroRotator;
		ReadyMean=.05;ReadyWay=ReadyMost=ReadySlow=ReadyPoor=ReadyLeft=ReadyRest=ReadyStuck=ReadyQuiet=ReadyFits=0;ReadyLate=TEXT("nothing");
		if (!bGuest) {S->Simulate(.1f);UpdateVisuals();} // the machines wear what they wear at work
		Fetch();Shades();HouseLight();
		if (auto* Set=UWWUserSettings::Get();Set->Thinned!=Set->Eased) Set->Ease(Set->Eased,true); // what would stop the game in play is done now
		PipelineStateCache::PrecachePSOsBoostToHighestPriority(true);
		if (Lands) Lands->PrioritizeGrassCreation(true); // four times as many at once
		Next();
	}
	if (Now1-ReadyCount>.2)
	{
		ReadyCount=Now1;ReadyWants=0;
		for (TObjectIterator<UStreamableRenderAsset> A;A;++A) ReadyWants+=A->HasPendingInitOrStreaming();
		if (ReadyMost==0&&ReadyWay==1&&ReadySeen==0) WWNote(TEXT("the land is there; the picture is made ready: shaders on the way %d, packages %d, pieces of grass %d, textures and shapes %d"),Left,Packs,Grass,ReadyWants);
	}
	const double Took=Now1-ReadyLast,Been=Now1-ReadyFrom,Here=Now1-ReadyLookAt;
	ReadyLast=Now1;ReadySeen++;
	if (Grass>ReadyGrass) ReadyGrew=Now1;
	ReadyGrass=Grass;
	const bool bSows=Now1-ReadyGrew<.5;
	const bool bStory=!bFilm||FilmName!="Opening"||!Signal->Tells()||Story->Fetch(TEXT("giris")); // the first scene begins the moment this picture goes
	const TCHAR* Late=Left>0?TEXT("shaders"):!bStory?TEXT("the first scene"):Packs>0?TEXT("packages"):!bLand?TEXT("land"):bSows?TEXT("grass"):ReadyWants>ReadyRest?TEXT("textures and shapes"):nullptr;
	if (Late) {ReadyBusy=Now1;ReadyLate=Late;bReadyLate=true;}
	if (Left!=ReadyLeft||ReadyWants<ReadyLeast||Packs>0||bSows||!bLand) ReadyMoved=Now1;
	ReadyLeft=Left;ReadyLeast=FMath::Min(ReadyLeast,ReadyWants);ReadyMost=FMath::Max(ReadyMost,Left);
	const bool bOwn=ReadyWay>WWReady::Looks,bFirst=ReadyWay<=WWReady::Round+2;
	// Even: no frame much longer than the ones before it. A slow computer has long frames all the time and is ready all the same.
	const bool bEven=!Late&&Took<ReadyMean*1.7+.012;
	ReadyMean=FMath::Lerp(ReadyMean,FMath::Min(Took,.3),.12);
	ReadyCalm=bEven?ReadyCalm+1:0;
	// Where the picture crawls though nothing is on the way, it is made simpler here already, not under the player's hands.
	ReadySlow=!Late&&ReadyMean>.09?ReadySlow+1:0;
	if ((ReadySlow>=20||WeighFrame>0)&&Weighs(Took)) return false;
	if (ReadySlow>=20&&UWWUserSettings::Get()->Simpler())
	{
		WWNote(TEXT("the picture crawls, %.0f ms a frame: it is made simpler and looked at anew"),ReadyMean*1000);
		ReadySlow=ReadyWay=0;Next();
		return false;
	}
	// The player's own look is what play begins with: DLSS, the pixels and the quality step are fitted to it here, and it is looked at again; a weak card needs two or three rounds.
	if (bOwn&&ReadyEnd<=0&&ReadyFits<4&&ReadySeen>=30&&ReadyCalm>=8)
	{
		if (UWWUserSettings::Get()->Fit(ReadyFits++==0)) {ReadySeen=ReadyCalm=0;return false;}
		ReadyFits=4;
	}
	TryLamp();
	WeatherTick(Dt); // the hour's light and the weather, not the ones the map was saved with
	// A look has been seen when all was there for half a second of even frames and it has been drawn often enough for its shapes, shadows and light; the player's own look stands some seconds.
	// Where the store of textures is full something is always wanted, and some cards never have even frames: there the look goes on when for three seconds nothing has changed.
	const double Least=bOwn?4:bFirst?.8:.4; // of seconds; on a slow card the frames below decide
	const bool bDone=Here>=Least&&ReadySeen>=(bOwn?60:bFirst?20:10)&&ReadyCalm>=8&&Now1-ReadyBusy>=.5,
		bNoMore=Here>=Least+3&&ReadySeen>=20&&Left==0&&Packs==0&&!bSows&&bLand&&Now1-ReadyMoved>3,bStuck=Here>(ReadyWay==1?120:15);
	if (!bDone&&(bNoMore||bStuck)&&ReadyEnd<=0) {ReadyPoor++;ReadyRest=FMath::Max(ReadyRest,ReadyWants);} // what does not come is not waited for at every look anew
	const float Part=bDone?1.f:ReadyWay==1&&Left>0?.9f*(1.f-float(Left)/FMath::Max(1,ReadyMost)):float(FMath::Min(Here/(Least+1),.95));
	if (ReadyEnd<=0) ReadyShare=FMath::Lerp(WWReady::Behind(ReadyWay),WWReady::Behind(ReadyWay+1),Part);
	if ((bDone||bNoMore||bStuck)&&!bOwn)
	{
		if (!bDone&&bStuck&&++ReadyStuck>=4) ReadyWay=WWReady::Looks; // something is always on the way here: the other looks would each wait for it in vain
		Next();
	}
	const bool bPass=Been>WWReady::MayPass&&PC&&PC->WasInputKeyJustPressed(EKeys::Enter);
	const TCHAR* Why=bOwn&&bDone?TEXT("all of it is there"):bOwn&&(bNoMore||bStuck)?TEXT("nothing more came"):bPass?TEXT("the player did not want to wait"):Been>WWReady::Longest?TEXT("it took too long"):nullptr;
	if (ReadyEnd<=0&&!Why) return false;
	if (ReadyEnd<=0)
	{
		auto& Store=IStreamingManager::Get().GetRenderAssetStreamingManager();
		WWNote(TEXT("ready after %.1f s behind the loading picture: %s; last on the way were %s, %.1f s ago; at most %d shaders at once, %d of %d looks not seen to the end; still wanted: shaders %d, packages %d, textures and shapes %d%s; pieces of grass %d; the textures ask for %.0f of %.0f MB; a frame takes %.0f ms"),
			Been,Why,ReadyLate,Now1-ReadyBusy,ReadyMost,ReadyPoor,WWReady::Looks+1,Left,Packs,ReadyWants,bLand?TEXT(""):TEXT(", land"),Grass,double(Store.GetRequiredPoolSize())/1048576,double(Store.GetPoolSize())/1048576,ReadyMean*1000);
	}
	if (!BarFull(Now1)) return false;
	PipelineStateCache::PrecachePSOsBoostToHighestPriority(false);
	if (Lands) Lands->PrioritizeGrassCreation(false);
	if (auto* Set=World->GetWorldSettings()) Set->bHighPriorityLoadingLocal=false;
	WWReady::Stock.Reset(); // the world has what it needs of it, and Soon the rest
	WWLoading::Show(false);
	bGetsReady=false;ReadyFrom=ReadyEnd=0;
	Average=.02f;AdaptClock=-3.f;
	WWDiary::Entered();
	return true;
}
