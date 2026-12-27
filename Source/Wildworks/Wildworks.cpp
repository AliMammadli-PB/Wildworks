#include "Modules/ModuleManager.h"
#include "MoviePlayer.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Misc/ConfigCacheIni.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Layout/SBox.h"
#include "WWSettings.h"
#include "WWDiary.h"
#include "WWPad.h"
#include "WWLoading.h"
#include "Algo/AnyOf.h"
#include "Misc/CommandLine.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Text/STextBlock.h"
#include "Widgets/SBoxPanel.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/Paths.h"
#include <atomic>

// How far the map load has come. The stage is real: the engine reports each one as it starts. The share inside a stage
// is the clock against how long the last load took on this computer, since the engine gives no count while it works.
// The load ends at half the bar: the other half is the game furnishing the world and making its picture ready, drawn by the HUD (GenesisHUD.cpp). Only the way back to the title has nothing after it.
static std::atomic<int32> WWStage{0};
static double WWStart=0;
static float WWUsual=120, WWEnd=.5f;
static float WWLoadShare()
{
	static const float Floor[]={.01f,.03f,.14f,.96f,1};
	const int32 Stage=FMath::Clamp(WWStage.load(),0,3);
	return WWEnd*FMath::Clamp(float(FPlatformTime::Seconds()-WWStart)/FMath::Max(WWUsual,5.f),Floor[Stage],Floor[Stage+1]);
}

// Launchers up to 0.9.4 cannot renew themselves. The new one comes with the game's files, in Launcher/, and is put in the
// old one's place here; from then on it does this itself (Renew in Tools/launcher/launcher.c). A running program can be renamed.
static void WWRenewLauncher()
{
#if PLATFORM_WINDOWS && UE_BUILD_SHIPPING
	const FString Root=FPaths::ConvertRelativePathToFull(FPaths::RootDir());
	const FString New=Root/TEXT("Launcher/WildworksLauncher.exe"),Now=Root/TEXT("WildworksLauncher.exe"),Old=Root/TEXT("WildworksLauncher.old");
	IFileManager& Files=IFileManager::Get();
	if (!Files.FileExists(*New)||!Files.FileExists(*Now)) return;
	if (FPlatformMisc::GetFileVersion(Now)!=uint64(1)<<48) return;   // every launcher before the first that renews itself says 1.0.0.0
	if (!Files.Move(*Old,*Now,true)) return;
	if (Files.Copy(*Now,*New)!=COPY_OK) Files.Move(*Now,*Old,true);
#endif
}

// The switches our tests are played with (-gx..., -ww...) do nothing in the game that players get; only these few of the settings can be asked for, when a picture will not come.
static void WWPlainStart()
{
#if UE_BUILD_SHIPPING
	static const TCHAR* Kept[]={TEXT("-wwlang="),TEXT("-wwpreset="),TEXT("-wwscale="),TEXT("-wwnohz")};
	const FString Was=FCommandLine::Get();
	FString Now,Word;
	bool bQuoted=false;
	auto Take=[&]
	{
		const bool bOurs=Word.StartsWith(TEXT("-gx"))||Word.StartsWith(TEXT("-ww"));
		if (!bOurs||Algo::AnyOf(Kept,[&](const TCHAR* K){return Word.StartsWith(K);})) Now+=Word+TEXT(" ");
		Word.Reset();
	};
	for (const TCHAR One:Was)
	{
		if (One==TEXT('"')) bQuoted=!bQuoted;
		if (FChar::IsWhitespace(One)&&!bQuoted) Take(); else Word+=One;
	}
	Take();
	Now.TrimEndInline();
	FCommandLine::Set(*Now);
#endif
}

// A loading screen for every map load. Electric Dreams takes about two minutes when started from source, and a black
// window for that long looks like a hang.
class FWildworksModule : public FDefaultGameModuleImpl
{
	// Slate brushes alone do not keep textures alive across map garbage collection.
	TStrongObjectPtr<UTexture2D> Landscape,Emblem;
	FSlateBrush Back,Mark;
	virtual void StartupModule() override
	{
		WWPlainStart();
		WWDiary::Open();
		WWLoading::Open();
		WWPad::Plug();
		WWRenewLauncher();
		FWorldDelegates::OnPreWorldInitialization.AddLambda([](UWorld*,const UWorld::InitializationValues){ if(WWStage.load()<1)WWStage=1; });
		FWorldDelegates::OnPostWorldInitialization.AddLambda([](UWorld*,const UWorld::InitializationValues){ if(WWStage.load()<2)WWStage=2; });
		FWorldDelegates::OnWorldInitializedActors.AddLambda([](const UWorld::FActorsInitializedParams&){ if(WWStage.load()<3)WWStage=3; });
		FCoreUObjectDelegates::PostLoadMapWithWorld.AddLambda([](UWorld*)
		{
			const float Took=float(FPlatformTime::Seconds()-WWStart);
			if(Took>20&&GConfig){GConfig->SetFloat(TEXT("Wildworks"),TEXT("LoadSeconds"),Took,GGameUserSettingsIni);GConfig->Flush(false,GGameUserSettingsIni);} // the small title map is not the measure
		});
		// This delegate runs before the movie player's PreLoadMap handler, even on first travel.
		FCoreUObjectDelegates::PreLoadMapWithContext.AddLambda([this](const FWorldContext&,const FString& Level)
		{
			static bool bAgain=false; // the first load of the program is followed by the title's own wait (UGenesisSession::Opening)
			WWEnd=bAgain&&Level.Contains(TEXT("AnimQA"))?1.f:.5f;bAgain=true;
			WWStage=0; WWStart=FPlatformTime::Seconds();
			if(GConfig)GConfig->GetFloat(TEXT("Wildworks"),TEXT("LoadSeconds"),WWUsual,GGameUserSettingsIni);
			if (!IsMoviePlayerEnabled()) return;
			const auto* Settings = GEngine ? Cast<UWWUserSettings>(GEngine->GetGameUserSettings()) : nullptr;
			const int32 Language = FMath::Clamp(Settings ? Settings->Language : 0, 0, 2);
			static const TCHAR* Says[] = { TEXT("Loading"), TEXT("Yüklənir"), TEXT("Yükleniyor") };
			FLoadingScreenAttributes Screen;
			Screen.bAutoCompleteWhenLoadingCompletes = true;
			if(!Landscape.IsValid())Landscape.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/Rainforest.Rainforest")));
			if(!Emblem.IsValid())Emblem.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/Wolf.Wolf")));
			Back.SetResourceObject(Landscape.Get());
			Mark.SetResourceObject(Emblem.Get());
			Back.DrawAs=Mark.DrawAs=ESlateBrushDrawType::Image;
			Back.ImageSize=FVector2f(1672,941); // the picture's own size: it fills the screen without being pulled out of shape
			const FSlateBrush* White=FCoreStyle::Get().GetBrush("WhiteBrush");
			const FLinearColor Bone=FLinearColor::FromSRGBColor(FColor(0xE6,0xEC,0xE8)),Ember=FLinearColor::FromSRGBColor(FColor(0xF2,0x8A,0x3C));
			// Drawn on a sheet 1080 high that is stretched to the screen, whatever its size and the scale of Windows: UGenesisSession::DrawLoading goes on with the same picture, line for line.
			const FIntPoint Size=GEngine&&GEngine->GameViewport&&GEngine->GameViewport->Viewport?GEngine->GameViewport->Viewport->GetSizeXY():FIntPoint::ZeroValue;
			const float Wide=Size.X>0&&Size.Y>0?1080.f*Size.X/Size.Y:1920.f,Long=Wide-192;
			const TSharedRef<SVerticalBox> Shade=SNew(SVerticalBox); // darker towards the foot
			for (int32 N=1;N<=60;N++) Shade->AddSlot().FillHeight(1)[SNew(SBorder).BorderImage(White).BorderBackgroundColor(FLinearColor(.0018f,.0033f,.0052f,.88f*N/60))];
			Screen.WidgetLoadingScreen = SNew(SOverlay)
				+SOverlay::Slot()[SNew(SScaleBox).Stretch(EStretch::ScaleToFill)[SNew(SImage).Image(&Back)]]
				+SOverlay::Slot()
				[
					SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
					[
						SNew(SBox).WidthOverride(Wide).HeightOverride(1080)
						[
							SNew(SOverlay)
							+SOverlay::Slot().VAlign(VAlign_Bottom)[SNew(SBox).HeightOverride(420)[Shade]]
							+SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(96,892,0,0)[SNew(SBox).WidthOverride(84).HeightOverride(84)[SNew(SImage).Image(&Mark)]]
							+SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(204,916,0,0)[SNew(SBox).HeightOverride(36).VAlign(VAlign_Center)[SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Regular",18)).ColorAndOpacity(Bone).Text(FText::FromString(Says[Language]))]]
							+SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0,916,96,0)[SNew(SBox).HeightOverride(36).VAlign(VAlign_Center)[SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Regular",18)).ColorAndOpacity(Bone).Text_Lambda([]()
							{
								return FText::FromString(FString::Printf(TEXT("%d %%"),FMath::RoundToInt(100*WWLoadShare())));
							})]]
							+SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(96,1000,0,0)[SNew(SBox).WidthOverride(Long).HeightOverride(4)[SNew(SBorder).BorderImage(White).BorderBackgroundColor(FLinearColor(1,1,1,.14f))]]
							+SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(96,1000,0,0)[SNew(SBox).WidthOverride_Lambda([Long](){ return FOptionalSize(Long*WWLoadShare()); }).HeightOverride(4)[SNew(SBorder).BorderImage(White).BorderBackgroundColor(Ember)]]
						]
					]
				];
			GetMoviePlayer()->SetupLoadingScreen(Screen);
			WWLoading::Show(true); // its light and its music; the HUD ends it (UGenesisSession::Draw)
		});
	}
};

IMPLEMENT_PRIMARY_GAME_MODULE(FWildworksModule, Wildworks, "Wildworks");
