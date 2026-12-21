#include "Modules/ModuleManager.h"
#include "MoviePlayer.h"
#include "WWSettings.h"
#include "Engine/Engine.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Images/SThrobber.h"
#include "Widgets/Text/STextBlock.h"
#include "Widgets/SBoxPanel.h"

// A loading screen for every map load. Electric Dreams takes about two minutes when started from source, and a black
// window for that long looks like a hang.
class FWildworksModule : public FDefaultGameModuleImpl
{
	virtual void StartupModule() override
	{
		FCoreUObjectDelegates::PreLoadMap.AddLambda([](const FString&)
		{
			if (!IsMoviePlayerEnabled()) return;
			const auto* Settings = GEngine ? Cast<UWWUserSettings>(GEngine->GetGameUserSettings()) : nullptr;
			const int32 Language = Settings ? Settings->Language : 0;
			const TCHAR* Line[] = { TEXT("Loading the world. The first time takes a minute or two."), TEXT("Dünya yüklənir. İlk dəfə bir-iki dəqiqə çəkir."), TEXT("Dünya yükleniyor. İlk seferde bir iki dakika sürer.") };
			FLoadingScreenAttributes Screen;
			Screen.bAutoCompleteWhenLoadingCompletes = true;
			Screen.WidgetLoadingScreen = SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(FLinearColor::FromSRGBColor(FColor(0x0B, 0x11, 0x14)))
				.HAlign(HAlign_Center).VAlign(VAlign_Center)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SNew(STextBlock).Text(FText::FromString(TEXT("W I L D W O R K S"))).Font(FCoreStyle::GetDefaultFontStyle("Bold", 34)).ColorAndOpacity(FLinearColor::FromSRGBColor(FColor(0xF2, 0x8A, 0x3C)))]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 28)[SNew(SThrobber)]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SNew(STextBlock).Text(FText::FromString(Line[FMath::Clamp(Language, 0, 2)])).Font(FCoreStyle::GetDefaultFontStyle("Regular", 15)).ColorAndOpacity(FLinearColor::FromSRGBColor(FColor(0xE6, 0xEC, 0xE8)))]
				];
			GetMoviePlayer()->SetupLoadingScreen(Screen);
		});
	}
};

IMPLEMENT_PRIMARY_GAME_MODULE(FWildworksModule, Wildworks, "Wildworks");
