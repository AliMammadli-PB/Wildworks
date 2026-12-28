#include "WWSettings.h"
#include "WWDiary.h"
#include "WWVersion.h"
#include "WWSound.h"
#include "ShaderCompiler.h"
#include "WWPad.h"
#include "WWText.h"
#include "GenesisCoop.h"
#include "WWTalk.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "UObject/UObjectIterator.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/PackageName.h"
#include "Misc/ScopeExit.h"
#include "RHIGlobals.h"
#include "DynamicRHI.h"
#include "HAL/IConsoleManager.h"
#include "Engine/GameViewportClient.h"
#include "Widgets/SWindow.h"
#include "Framework/Application/SlateApplication.h"
#include "Containers/Ticker.h"
#include "GenericPlatform/GenericWindow.h"
#include "Misc/CoreDelegates.h"
#include "RHIStats.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

UWWUserSettings* UWWUserSettings::Get() { return CastChecked<UWWUserSettings>(GEngine->GetGameUserSettings()); }

// The screen the game stands on: its size and how many pictures a second it shows now, and every size and rate it has. In full screen the game may ask for another one while it is open (UseHz):
// a borderless window over the whole screen, and the screen itself set to that size, so that frame generation and changing windows work in every one. Windows' own setting is never written: the
// change is a temporary one, and it is taken back when the game closes, and where the size is another one also when the player goes to another window.
static int32 HzNow = 0; // 0: not asked yet
static double FrontAt = -10; // when the game's window came to the front or went from it last
static FIntPoint SizeNow = FIntPoint::ZeroValue;
#if PLATFORM_WINDOWS
static FString HzScreen; // the screen that was changed; empty: none
static bool bScreenLeft = false; // the game is closing
static TSharedPtr<SWindow> GameWindow() { return GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWindow() : nullptr; }
static bool ScreenInfo(MONITORINFOEXW& Info)
{
	const TSharedPtr<SWindow> Window = GameWindow();
	const HWND Handle = Window.IsValid() && Window->GetNativeWindow().IsValid() ? HWND(Window->GetNativeWindow()->GetOSWindowHandle()) : nullptr;
	Info = {};
	Info.cbSize = sizeof(Info);
	return ::GetMonitorInfoW(::MonitorFromWindow(Handle, MONITOR_DEFAULTTOPRIMARY), &Info) != 0;
}
static FString GameScreen() { MONITORINFOEXW Info; return ScreenInfo(Info) ? FString(Info.szDevice) : FString(); }
static bool ModeOf(const FString& Screen, DEVMODEW& Mode, DWORD Which = ENUM_CURRENT_SETTINGS) // ENUM_REGISTRY_SETTINGS: as Windows itself has it, whatever the game has asked for
{
	Mode = {};
	Mode.dmSize = sizeof(Mode);
	return !Screen.IsEmpty() && ::EnumDisplaySettingsExW(*Screen, Which, &Mode, 0);
}
static void GiveHzBack()
{
	if (HzScreen.IsEmpty()) return;
	::ChangeDisplaySettingsExW(*HzScreen, nullptr, nullptr, 0, nullptr); // back to what Windows itself has written down
	HzScreen.Reset(); HzNow = 0;
}
// The window goes along with the screen. A moment later, when Windows has told everyone of the new size.
static void FillScreen()
{
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float)
	{
		MONITORINFOEXW Info;
		const TSharedPtr<SWindow> Window = GameWindow();
		if (bScreenLeft || !Window.IsValid() || Window->IsWindowMinimized() || UWWUserSettings::Get()->GetFullscreenMode() == EWindowMode::Windowed || !ScreenInfo(Info)) return false;
		const FVector2D At(Info.rcMonitor.left, Info.rcMonitor.top), Size(Info.rcMonitor.right - Info.rcMonitor.left, Info.rcMonitor.bottom - Info.rcMonitor.top);
		const FVector2D Was(Window->GetSizeInScreen());
		if (!Was.Equals(Size, 1.) || !FVector2D(Window->GetPositionInScreen()).Equals(At, 1.)) Window->ReshapeWindow(At, Size);
		WWNote(TEXT("WW screen: the window was %.0f x %.0f, the screen is %.0f x %.0f"), Was.X, Was.Y, Size.X, Size.Y);
		return false;
	}), .3f);
}
static bool Fills() // the window covers its whole screen, or need not
{
	MONITORINFOEXW Info;
	const TSharedPtr<SWindow> Window = GameWindow();
	if (!Window.IsValid() || Window->IsWindowMinimized() || UWWUserSettings::Get()->GetFullscreenMode() == EWindowMode::Windowed || !ScreenInfo(Info)) return true;
	return FVector2D(Window->GetPositionInScreen()).Equals(FVector2D(Info.rcMonitor.left, Info.rcMonitor.top), 1.)
		&& FVector2D(Window->GetSizeInScreen()).Equals(FVector2D(Info.rcMonitor.right - Info.rcMonitor.left, Info.rcMonitor.bottom - Info.rcMonitor.top), 1.);
}
// Another window has come to the front, or the game again. It may last only a moment, so it is looked at a little later.
static void Fronted(bool)
{
	FrontAt = FPlatformTime::Seconds();
	static bool bWaits = false;
	if (bWaits || bScreenLeft) return;
	bWaits = true;
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float)
	{
		bWaits = false;
		if (bScreenLeft || !FSlateApplication::IsInitialized()) return false;
		if (FSlateApplication::Get().IsActive())
		{
			UWWUserSettings::Get()->UseHz();
			if (!Fills()) UWWUserSettings::Calm([] { FillScreen(); }); // the size was changed in Windows meanwhile
			return false;
		}
		DEVMODEW Now, Own;
		if (HzScreen.IsEmpty() || !ModeOf(HzScreen, Now) || !ModeOf(HzScreen, Own, ENUM_REGISTRY_SETTINGS) || (Now.dmPelsWidth == Own.dmPelsWidth && Now.dmPelsHeight == Own.dmPelsHeight)) return false; // another rate alone disturbs nobody
		UWWUserSettings::Calm([]
		{
			if (bScreenLeft || (FSlateApplication::IsInitialized() && FSlateApplication::Get().IsActive())) return; // back already
			if (const TSharedPtr<SWindow> Window = GameWindow()) Window->Minimize();
			GiveHzBack();
		});
		return false;
	}), .4f);
}
#endif
static int32 ScreenHz()
{
	if (HzNow) return HzNow;
	HzNow = 60;
	SizeNow = UWWUserSettings::Get()->GetDesktopResolution();
#if PLATFORM_WINDOWS
	if (DEVMODEW Mode; ModeOf(GameScreen(), Mode))
	{
		SizeNow = FIntPoint(Mode.dmPelsWidth, Mode.dmPelsHeight);
		if (Mode.dmDisplayFrequency > 1) HzNow = int32(Mode.dmDisplayFrequency); // 0 and 1 mean "the screen's own"
	}
#endif
	return HzNow;
}
// How many lines are really drawn. A borderless window takes the desktop's size and leaves the chosen one as it was, so a
// 4K screen passed for Full HD here: it got every pixel, half as many again besides, and no DLSS (0.9.3 b5: 26 fps on an RTX 5080).
// It is the screen the game stands on that counts: the engine only knows the size of the first one.
static int32 DrawnLines(const UGameUserSettings* Settings)
{
	const int32 Chosen = Settings->GetScreenResolution().Y;
	if (Chosen > 0 && Settings->GetFullscreenMode() != EWindowMode::WindowedFullscreen) return Chosen;
	ScreenHz();
	return SizeNow.Y > 0 ? SizeNow.Y : Settings->GetDesktopResolution().Y;
}
// Every size and rate the screen says it has, X x Y at Z Hz: the largest first, and of one size the fastest. The rate is asked for each size: many screens are faster at a smaller one.
static TArray<FIntVector> ScreenShows()
{
	TArray<FIntVector> Out;
#if PLATFORM_WINDOWS
	const FString Screen = GameScreen();
	if (DEVMODEW Own; ModeOf(Screen, Own, ENUM_REGISTRY_SETTINGS))
	{
		TSet<FIntVector> All;
		DEVMODEW One = {};
		One.dmSize = sizeof(One);
		for (int32 I = 0; ::EnumDisplaySettingsExW(*Screen, I, &One, 0); ++I)
		{
			const bool bOwn = One.dmPelsWidth == Own.dmPelsWidth && One.dmPelsHeight == Own.dmPelsHeight;
			if (One.dmBitsPerPel == Own.dmBitsPerPel && !(One.dmDisplayFlags & DM_INTERLACED) && One.dmDisplayFrequency >= 50 && (bOwn || (One.dmPelsWidth >= 1280 && One.dmPelsHeight >= 720)))
				All.Add(FIntVector(One.dmPelsWidth, One.dmPelsHeight, One.dmDisplayFrequency));
		}
		for (const FIntVector& V : All) if (!All.Contains(V + FIntVector(0, 0, 1))) Out.Add(V); // 59 beside 60 is the same rate, told twice
	}
	Out.Sort([](const FIntVector& A, const FIntVector& B) { return A.X * A.Y != B.X * B.Y ? A.X * A.Y > B.X * B.Y : A.X != B.X ? A.X > B.X : A.Z > B.Z; });
#endif
	return Out;
}
// Made-up frames and a window that changes its size do not go together: Unreal 5.6 was reported to crash in ResizeBuffers when the size was changed with them on
// (forums.developer.nvidia.com, topic 359208). So they are switched off, some frames go by until the card has let go of them, then the change is made, and two seconds later they are on again.
static bool SlowScreen();
static bool MakesFrames();
static bool CardQueue();
static int32 MostMade() { return GRHIAdapterName.Contains(TEXT("RTX 50")) ? 3 : 1; } // an RTX 40 makes one for each drawn one, no more
static int32 MadeHere(int32 Asked) { return SlowScreen() || !MakesFrames() || !CardQueue() ? 0 : FMath::Clamp(Asked, 0, MostMade()); }
static TArray<TFunction<void()>> Waiting; // changes that wait for it
static double QuietUntil = 0;
static uint64 OffAt = 0; // the frame in which they were switched off last
static bool bGenBack = false;
static bool bNoWorld = false; // it is not drawn, or will not be in a moment: there is nothing to make them from (GenRests)
static bool MakingUp();
static bool bMapOpens = false; // from the moment one map is left until the next one is there (WatchMaps)
static void MadeUp(const UWWUserSettings* S)
{
	auto* Gen = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streamline.DLSSG.Enable"));
	if (!Gen) return;
	const int32 Frames = bNoWorld || bMapOpens || !Waiting.IsEmpty() || FPlatformTime::Seconds() < QuietUntil ? 0 : MadeHere(S->FrameGen);
	// A card stood still for 21 s right after a change of windows, in which Windows hands the screen over anew (a log of build 16; the cause is not proven). So nothing is switched on then,
	// and VSync never changes in the same frame as they do: NVIDIA wants it off while they are made up. The player's choice of it stays, and holds again once they rest.
	const bool bBehind = !FApp::IsUnattended() && FSlateApplication::IsInitialized() && (!FSlateApplication::Get().IsActive() || FPlatformTime::Seconds() < FrontAt + 2);
	if (Frames && !Gen->GetInt() && bBehind) return;
	auto* Sync = IConsoleManager::Get().FindConsoleVariable(TEXT("r.VSync"));
	if (Frames && Sync && Sync->GetInt()) { Sync->Set(0, ECVF_SetByGameSetting); return; } // they follow half a second later (Adapt)
	if (!Frames && Sync && !MakingUp() && Sync->GetInt() != int32(S->IsVSyncEnabled())) Sync->Set(S->IsVSyncEnabled() ? 1 : 0, ECVF_SetByGameSetting);
	if (!Frames && Gen->GetInt()) OffAt = GFrameCounter;
	if (Gen->GetInt() != (Frames > 0)) Gen->Set(Frames > 0 ? 1 : 0, ECVF_SetByGameSetting);
	if (auto* Count = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streamline.DLSSG.FramesToGenerate")); Count && Frames) Count->Set(Frames, ECVF_SetByGameSetting);
	if (auto* Reflex = IConsoleManager::Get().FindConsoleVariable(TEXT("t.Streamline.Reflex.Enable")); Reflex && Frames) Reflex->Set(1, ECVF_SetByGameSetting); // made-up frames add delay; Reflex takes it back
}
static bool MakingUp()
{
	const auto* Gen = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streamline.DLSSG.Enable"));
	return Gen && (Gen->GetInt() || (OffAt && GFrameCounter < OffAt + 8));
}
static void Quiet() // none are made up for the next two seconds
{
	QuietUntil = FPlatformTime::Seconds() + 2;
	if (!bGenBack) return; // in play Adapt switches them on by itself
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float)
	{
		if (IsEngineExitRequested()) return false;
		if (FPlatformTime::Seconds() < QuietUntil || !Waiting.IsEmpty()) return false; // a later change has its own
		bGenBack = false;
		MadeUp(UWWUserSettings::Get());
		return false;
	}), 2.1f);
}
bool UWWUserSettings::GenRests(bool bRest)
{
	bNoWorld = bRest;
	if (bRest) MadeUp(this); // in play Adapt switches them on again by itself
	return !MakingUp();
}
void UWWUserSettings::Calm(TFunction<void()> Do)
{
	if (Waiting.IsEmpty() && !MakingUp()) { Quiet(); Do(); return; }
	Waiting.Add(MoveTemp(Do));
	if (Waiting.Num() > 1) return;
	bGenBack = true;
	MadeUp(Get());
	WWNote(TEXT("WW screen: made-up frames rest while the size or rate changes"));
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float)
	{
		if (IsEngineExitRequested()) return false;
		if (GFrameCounter < OffAt + 8) return true;
		const TArray<TFunction<void()>> Now = MoveTemp(Waiting);
		Waiting.Reset();
		Quiet();
		for (const TFunction<void()>& One : Now) One();
		return false;
	}));
}
// Hz 0: the fastest the screen has at that size; -1: the screen as Windows has it; else that one. Wide and High 0: the screen's own size. Only in full screen. False: the screen would not take it.
bool UWWUserSettings::UseHz()
{
#if PLATFORM_WINDOWS
	static const bool bNever = GIsEditor || FApp::IsUnattended(), bOnlySays = FParse::Param(FCommandLine::Get(), TEXT("RenderOffscreen")) || FParse::Param(FCommandLine::Get(), TEXT("wwnohz")); // a run nobody looks at leaves the screen alone
	if (bNever || bScreenLeft) return true;
	const FString Screen = GameScreen();
	if (!HzScreen.IsEmpty() && HzScreen != Screen) GiveHzBack(); // moved to another screen
	DEVMODEW Now, Own;
	if (!ModeOf(Screen, Now) || !ModeOf(Screen, Own, ENUM_REGISTRY_SETTINGS)) return true;
	FIntVector Want(Own.dmPelsWidth, Own.dmPelsHeight, Own.dmDisplayFrequency);
	if (Hz >= 0 && GetFullscreenMode() != EWindowMode::Windowed)
	{
		const TArray<FIntVector> All = ScreenShows();
		auto Has = [&](int32 X, int32 Y) { return All.FindByPredicate([=](const FIntVector& V) { return V.X == X && V.Y == Y; }); }; // the first of a size is its fastest
		const FIntVector* Best = Wide > 0 ? Has(Wide, High) : nullptr; // another screen may not have that size
		if (!Best) Best = Has(Want.X, Want.Y);
		if (Best) Want = Hz > 0 && All.Contains(FIntVector(Best->X, Best->Y, Hz)) ? FIntVector(Best->X, Best->Y, Hz) : *Best;
		static FString Told;
		if (Told != Screen)
		{
			Told = Screen;
			FString Has1;
			for (int32 I = 0; I < All.Num(); ++I) Has1 += (I && All[I].X == All[I - 1].X && All[I].Y == All[I - 1].Y) ? FString::Printf(TEXT("/%d"), All[I].Z) : FString::Printf(TEXT(" %dx%d@%d"), All[I].X, All[I].Y, All[I].Z);
			WWNote(TEXT("WW screen: Windows has it at %dx%d@%d; it can%s"), Own.dmPelsWidth, Own.dmPelsHeight, Own.dmDisplayFrequency, *Has1);
		}
	}
	if (bOnlySays)
	{
		DEVMODEW Mode = Now;
		Mode.dmPelsWidth = Want.X; Mode.dmPelsHeight = Want.Y; Mode.dmDisplayFrequency = Want.Z;
		Mode.dmFields = DM_PELSWIDTH | DM_PELSHEIGHT | DM_BITSPERPEL | DM_DISPLAYFREQUENCY;
		WWNote(TEXT("WW screen: a run without a window changes nothing; with one it would ask for %dx%d@%d, and the screen would %s"), Want.X, Want.Y, Want.Z, ::ChangeDisplaySettingsExW(*Screen, &Mode, nullptr, CDS_TEST, nullptr) == DISP_CHANGE_SUCCESSFUL ? TEXT("take it") : TEXT("REFUSE it"));
		return true;
	}
	HzNow = 0;
	// Watched from the first time on, also where nothing is changed now: the player may change the screen in Windows and come back.
	static bool bExits = false, bFronts = false;
	if (!bExits)
	{
		bExits = true;
		FCoreDelegates::OnPreExit.AddLambda([] { GiveHzBack(); bScreenLeft = true; });
		FCoreDelegates::OnHandleSystemError.AddStatic(&GiveHzBack); // a crash too
	}
	if (!bFronts && FSlateApplication::IsInitialized())
	{
		bFronts = true;
		FSlateApplication::Get().OnApplicationActivationStateChanged().AddStatic(&Fronted);
	}
	const FIntVector Was(Now.dmPelsWidth, Now.dmPelsHeight, Now.dmDisplayFrequency);
	if (Was == Want) return true;
	if (MakingUp()) { Calm([this] { UseHz(); }); return true; } // the first start, a new map, back from another window
	Quiet();
	bool bCan = true;
	if (Want == FIntVector(Own.dmPelsWidth, Own.dmPelsHeight, Own.dmDisplayFrequency) && !HzScreen.IsEmpty()) GiveHzBack();
	else
	{
		DEVMODEW Mode = Now;
		Mode.dmPelsWidth = Want.X; Mode.dmPelsHeight = Want.Y; Mode.dmDisplayFrequency = Want.Z;
		Mode.dmFields = DM_PELSWIDTH | DM_PELSHEIGHT | DM_BITSPERPEL | DM_DISPLAYFREQUENCY;
		bCan = ::ChangeDisplaySettingsExW(*Screen, &Mode, nullptr, CDS_TEST, nullptr) == DISP_CHANGE_SUCCESSFUL && ::ChangeDisplaySettingsExW(*Screen, &Mode, nullptr, CDS_FULLSCREEN, nullptr) == DISP_CHANGE_SUCCESSFUL;
	}
	if (bCan && Want != FIntVector(Own.dmPelsWidth, Own.dmPelsHeight, Own.dmDisplayFrequency)) HzScreen = Screen;
	WWNote(TEXT("WW screen: %d x %d at %d Hz until now, %d x %d at %d Hz asked for while the game is open, %s"), Was.X, Was.Y, Was.Z, Want.X, Want.Y, Want.Z, bCan ? TEXT("given") : TEXT("refused"));
	if (bCan && (Was.X != Want.X || Was.Y != Want.Y)) FillScreen();
	return bCan;
#else
	return true;
#endif
}
// The frames to hold on such a screen, among those the menu offers. A strong card held 60 on a screen of 240 before.
static int32 HoldFor(int32 Most) { const int32 Hz = ScreenHz(); return FMath::Min(Most, Hz >= 119 ? 120 : Hz >= 85 ? 90 : 60); }
// A screen of 60 throws made-up frames away, and making them costs drawn ones: there they rest. The choice stays in the menu and the file.
static bool SlowScreen() { return ScreenHz() < 85; }
static bool HasDLSS() { return GRHIAdapterName.Contains(TEXT("RTX")) && IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")) != nullptr; }
// Made-up frames need an RTX 40 or 50; only these are given them unasked.
static bool MakesFrames() { return IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streamline.DLSSG.Enable")) && (GRHIAdapterName.Contains(TEXT("RTX 40")) || GRHIAdapterName.Contains(TEXT("RTX 50"))); }
// Windows lets the card order its own work only where that is switched on, and without it no frames are made up. It is only read here, never written.
static bool CardQueue()
{
#if PLATFORM_WINDOWS
	static const bool bOn = []
	{
		DWORD Is = 0, Size = sizeof(Is);
		const bool bOff = ::RegGetValueW(HKEY_LOCAL_MACHINE, L"SYSTEM\\CurrentControlSet\\Control\\GraphicsDrivers", L"HwSchMode", RRF_RT_REG_DWORD, nullptr, &Is, &Size) == ERROR_SUCCESS && Is == 1;
		if (bOff) WWNote(TEXT("WW screen: hardware-accelerated GPU scheduling is off in Windows, so no frames are made up"));
		return !bOff;
	}();
	return bOn;
#else
	return true;
#endif
}

static int32 PresetLevel(const UGameUserSettings* S);
static int32 ModeNow(const UWWUserSettings* S);

// One thing of the picture set by hand over what its quality group says; bMine false: as the group has it again. A group that is applied anew writes over it, so this is called after each.
static void OwnVar(const TCHAR* Name, bool bMine, float To = 0)
{
	static TMap<FString, TPair<float, float>> Held; // what the group had, and what stands there instead
	IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name);
	if (!Var) return;
	auto Put = [Var](float V) { if (V == FMath::RoundToFloat(V)) Var->SetWithCurrentPriority(FMath::RoundToInt32(V)); else Var->SetWithCurrentPriority(V); };
	const float Now = Var->GetFloat();
	if (const auto* Had = Held.Find(Name); Had && !FMath::IsNearlyEqual(Now, Had->Value)) Held.Remove(Name); // set anew by its group
	const auto* Had = Held.Find(Name);
	const float Theirs = Had ? Had->Key : Now;
	if (bMine) { if (!FMath::IsNearlyEqual(Now, To)) Put(To); Held.Add(Name, TPair<float, float>(Theirs, To)); }
	else if (Had) { Held.Remove(Name); Put(Theirs); }
}
// Vignette and clarity are not here: they belong to the camera (UGenesisSession::BodySays).
static void OwnTouches(const UWWUserSettings* S)
{
	OwnVar(TEXT("r.RDG.ParallelExecute"), !S->bManyCores, 0);
	OwnVar(TEXT("r.ShadowQuality"), !S->bCastShadows, 0);
	OwnVar(TEXT("r.BloomQuality"), !S->bBloom, 0);
	OwnVar(TEXT("r.DisableDistortion"), !S->bDistortion, 1);
	OwnVar(TEXT("r.Tonemapper.Sharpen"), S->bSharpen, .7f);
	OwnVar(TEXT("r.MaxAnisotropy"), S->Slant > 0, S->Slant);
	OwnVar(TEXT("r.VT.MaxAnisotropy"), S->Slant > 0, S->Slant);
}
// All of them as the game comes: every one of the four ways of the graphics page begins so.
static void PlainTouches(UWWUserSettings* S)
{
	S->bManyCores = S->bCastShadows = S->bVignette = S->bBloom = S->bDistortion = true;
	S->bClarity = S->bSharpen = false;
	S->Smoothing = S->Slant = 0;
}

// The card's own memory in MB; 0: it does not say.
static double CardRoom()
{
	FTextureMemoryStats Card;
	RHIGetTextureMemoryStats(Card);
	return Card.DedicatedVideoMemory > 0 ? double(Card.DedicatedVideoMemory) / 1048576. : 0;
}
static void GeometryDetail(const UWWUserSettings* Settings)
{
	const auto Drawn = [&](int32 Quality) { return Settings->Eased < 0 ? Quality : FMath::Min(Quality, Settings->Eased); };
	const int32 Textures = Drawn(Settings->GetTextureQuality());
	// Always on: Electric Dreams is built for Nanite, and without it the fallback meshes cost 280 ms a frame on an RTX 5080.
	if (auto* Nanite = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Nanite")))
		Nanite->Set(1, ECVF_SetByGameSetting);
	// The scalability groups give textures 400 to 1000 MB, and this map then shows blurred rock that sharpens late.
	if (auto* Pool = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streaming.PoolSize")))
	{
		// Never more than two fifths of what the card has: 6000 MB were promised to the textures on a card of 8 GB, which holds the shadows, the light and the shapes besides.
		const double Room = CardRoom(), Asked = Textures >= 3 ? 6000 : Textures == 2 ? 3000 : 1500;
		// At the rank it has: below the project's own file or the quality group it was not heard ("ignored, stays 1500", b20), and the textures stayed blurred.
		Pool->SetWithCurrentPriority(FMath::RoundToInt32(FMath::Max(400., (Room > 0 ? FMath::Min(Asked, Room * .4) : Asked) * Settings->PoolShare)));
	}
	// Temporal super resolution costs about 11 ms a frame on an RTX 3050 even at its lowest quality (measured with
	// -wwgpu); below High the plain temporal anti-aliasing upscaler does the job for about a tenth of that.
	if (auto* Method = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod")))
	{
		static const int32 Ways[] = { 0, 1, 2, 4 }; // none, FXAA, TAA, TSR
		// The project's own file names a method too, and that stands above a game setting: only at its own rank is another one taken.
		Method->SetWithCurrentPriority(Settings->Smoothing > 0 ? Ways[FMath::Min(Settings->Smoothing, 4) - 1] : Drawn(Settings->GetAntiAliasingQuality()) >= 2 ? 4 : 2);
	}
	// At Medium and Low the light is a coarse field or none, and rays through the real shapes only cost there: the card's list of all shapes is built anew every frame for them. The merged
	// distance field is the cheapest way (Epic's Lumen performance guide). By the choice, not by the step it is drawn at now: a change in play would be seen. High and above keep the rays.
	if (auto* Rays = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.HardwareRayTracing")))
	{
		static const int32 Whole = Rays->GetInt();
		if (const int32 Want = Settings->GetGlobalIlluminationQuality() <= 1 && Settings->GetReflectionQuality() <= 1 ? 0 : Whole; Rays->GetInt() != Want) Rays->SetWithCurrentPriority(Want);
	}
	// This Nanite variable is not a scalability ini key in UE 5.9.
	if (auto* Pixels = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Nanite.MaxPixelsPerEdge")))
	{
		const float Detail[] = { 4.f, 2.5f, 1.5f, 1.5f }; // 1 stood here for High, but it was never heard: every picture so far was drawn at 1.5, and finer costs frames
		Pixels->SetWithCurrentPriority(Detail[FMath::Clamp(Drawn(Settings->GetViewDistanceQuality()), 0, 3)]);
	}
	OwnTouches(Settings);
}

// Adaptive resolution, called about twice a second with the smoothed frame rate. The engine's own dynamic resolution
// does not run on Vulkan, so this moves the render scale itself: down 5 % when under the target, back up when well over.
// ponytail: steps on a timer, no GPU-time prediction; switch to r.DynamicRes if the Vulkan RHI ever supports it.
// The light's group has one switch in it, whether there is bounced light at all, that makes the engine draw up everything in the world anew, even where it stays as it is: 400 ms (T170). That switch
// is the same from step 1 up, so the other variables of the step are set by themselves. Between there and step 0 the whole group goes: only that helps a card that is so far behind.
void UWWUserSettings::LightStep(int32 Level)
{
	auto* Whole = IConsoleManager::Get().FindConsoleVariable(TEXT("sg.GlobalIlluminationQuality"));
	if (!Whole || Level < 0) return;
	static int32 Loose = -1, LooseOf = -1; // the step its parts are at, and the group's own at that time
	const int32 Is = Whole->GetInt();
	if (LooseOf != Is) Loose = -1; // it was set as a whole since
	if (Loose < 0 && Is == Level) return;
	const FConfigSection* Parts = (Level > 0) == (Is > 0) ? GConfig->GetSection(*FString::Printf(TEXT("GlobalIlluminationQuality@%s"), Level > 3 ? TEXT("Cine") : *FString::FromInt(Level)), false, GScalabilityIni) : nullptr;
	if (!Parts)
	{
		Whole->SetWithCurrentPriority(Level);
		Loose = LooseOf = -1;
		return;
	}
	// The first two have it all drawn up anew, the third goes with the second, and another size of the light's store makes that anew.
	static const TSet<FString> Fixed = { TEXT("r.Lumen.DiffuseIndirect.Allow"), TEXT("r.MeshCardRepresentation.SkeletalMesh"), TEXT("r.RayTracing.Geometry.SkeletalMeshes"), TEXT("r.LumenScene.SurfaceCache.AtlasSize") };
	int32 Changed = 0;
	for (const auto& Part : *Parts)
	{
		const FString Name = Part.Key.ToString(), Want = Part.Value.GetValue();
		if (Fixed.Contains(Name)) continue;
		if (auto* One = IConsoleManager::Get().FindConsoleVariable(*Name); One && One->GetString() != Want) { One->Set(*Want, ECVF_SetByScalability); ++Changed; }
	}
	if (Loose != Level) WWNote(TEXT("WW picture: the light to %d by its parts, %d changed; the group stands at %d"), Level, Changed, Is);
	Loose = Level;
	LooseOf = Is;
}
void UWWUserSettings::Lean(bool bOn)
{
	bLean = bOn;
	const int32 Mine = Eased < 0 ? GetGlobalIlluminationQuality() : FMath::Min(GetGlobalIlluminationQuality(), Eased);
	LightStep(bOn ? FMath::Min(Mine, 2) : Mine);
}
using FGroupOf = int32 (UGameUserSettings::*)() const;
void UWWUserSettings::Told()
{
	// The diary has them all once and then every one that is changed; no words, for those are names and addresses.
	static TMap<FName, FString> Were;
	const bool bFirst = Were.IsEmpty();
	FString Changed;
	for (TFieldIterator<FProperty> One(GetClass()); One; ++One)
	{
		if (!One->HasAnyPropertyFlags(CPF_Config) || !(One->IsA<FNumericProperty>() || One->IsA<FBoolProperty>())) continue;
		FString Is;
		One->ExportTextItem_InContainer(Is, this, nullptr, nullptr, PPF_None);
		FString& Was = Were.FindOrAdd(One->GetFName());
		if (Was != Is) Changed += bFirst ? FString::Printf(TEXT(" %s %s"), *One->GetName(), *Is) : FString::Printf(TEXT(" %s %s, was %s;"), *One->GetName(), *Is, *Was);
		Was = Is;
	}
	for (int32 I = 0; I < 10; ++I) // the quality groups are no properties
	{
		static const FGroupOf Of[] = { &UGameUserSettings::GetViewDistanceQuality, &UGameUserSettings::GetShadowQuality, &UGameUserSettings::GetGlobalIlluminationQuality, &UGameUserSettings::GetReflectionQuality, &UGameUserSettings::GetAntiAliasingQuality,
			&UGameUserSettings::GetTextureQuality, &UGameUserSettings::GetVisualEffectQuality, &UGameUserSettings::GetPostProcessingQuality, &UGameUserSettings::GetFoliageQuality, &UGameUserSettings::GetShadingQuality };
		static const TCHAR* Called[] = { TEXT("distance"), TEXT("shadows"), TEXT("light"), TEXT("mirrors"), TEXT("edges"), TEXT("textures"), TEXT("effects"), TEXT("last touches"), TEXT("plants"), TEXT("shading") };
		const FString Is = FString::FromInt((this->*Of[I])());
		FString& Was = Were.FindOrAdd(Called[I]);
		if (Was != Is) Changed += bFirst ? FString::Printf(TEXT(" %s %s"), Called[I], *Is) : FString::Printf(TEXT(" %s %s, was %s;"), Called[I], *Is, *Was);
		Was = Is;
	}
	if (!Changed.IsEmpty()) WWNote(TEXT("WW settings%s:%s"), bFirst ? TEXT("") : TEXT(" changed"), *Changed);
}
using FQuality = int32 (UGameUserSettings::*)() const;
static const TPair<const TCHAR*, FQuality> QualityGroups[] = {
	{ TEXT("sg.ViewDistanceQuality"), &UGameUserSettings::GetViewDistanceQuality }, { TEXT("sg.ShadowQuality"), &UGameUserSettings::GetShadowQuality },
	{ TEXT("sg.GlobalIlluminationQuality"), &UGameUserSettings::GetGlobalIlluminationQuality }, { TEXT("sg.ReflectionQuality"), &UGameUserSettings::GetReflectionQuality },
	{ TEXT("sg.AntiAliasingQuality"), &UGameUserSettings::GetAntiAliasingQuality }, { TEXT("sg.TextureQuality"), &UGameUserSettings::GetTextureQuality },
	{ TEXT("sg.EffectsQuality"), &UGameUserSettings::GetVisualEffectQuality }, { TEXT("sg.PostProcessQuality"), &UGameUserSettings::GetPostProcessingQuality },
	{ TEXT("sg.FoliageQuality"), &UGameUserSettings::GetFoliageQuality }, { TEXT("sg.ShadingQuality"), &UGameUserSettings::GetShadingQuality } };
void UWWUserSettings::SaveSettings()
{
	Super::SaveSettings();
	Told();
	if (Eased < 0 && Thinned < 0 && !bLean) return;
	// The engine has written the step that is drawn now; what was chosen goes over it in the file. The picture used to be set to the choice and back for this, and each time the game stood for a
	// third of a second to a whole one: 1003 and 581 ms as the hint for taking down was counted (0.9.8 b20).
	for (const auto& Group : QualityGroups) GConfig->SetInt(TEXT("ScalabilityGroups"), Group.Key, (this->*Group.Value)(), GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}
void UWWUserSettings::Ease(int32 To, bool bUnseen)
{
	Eased = To;
	if (bUnseen) Thinned = To;
	for (const auto& Group : QualityGroups)
		if (auto* Var = IConsoleManager::Get().FindConsoleVariable(Group.Key))
		{
			const bool bStops = Group.Value == &UGameUserSettings::GetVisualEffectQuality || Group.Value == &UGameUserSettings::GetFoliageQuality;
			const int32 At = bStops ? Thinned : To >= 0 && Group.Value == &UGameUserSettings::GetTextureQuality ? FMath::Max(To, 2) : To; // below High all virtual textures are made anew; their room shrinks by itself (GeometryDetail)
			const int32 Mine = (this->*Group.Value)(), Want = At < 0 ? Mine : FMath::Min(Mine, At);
			const bool bLight = Group.Value == &UGameUserSettings::GetGlobalIlluminationQuality;
			if (!bLight && Var->GetInt() == Want) continue;
			const double Began = FPlatformTime::Seconds();
			// To where there is no bounced light at all only behind a picture: in play that stood the game for over a second. A card that needs it goes there with the next world.
			if (bLight) LightStep(!bUnseen && Want == 0 && Var->GetInt() > 0 ? 1 : bLean ? FMath::Min(Want, 2) : Want);
			else Var->SetWithCurrentPriority(Want);
			if (const double Took = (FPlatformTime::Seconds() - Began) * 1000; Took > 15) WWNote(TEXT("WW picture: %s to %d stood the game for %.0f ms"), Group.Key, Want, Took);
		}
	const double Last = FPlatformTime::Seconds();
	GeometryDetail(this);
	if (const double Took = (FPlatformTime::Seconds() - Last) * 1000; Took > 15) WWNote(TEXT("WW picture: the rest of the step to %d stood the game for %.0f ms"), To, Took);
}
void UWWUserSettings::Rise()
{
	// The room the textures gave way with is given back a step at a time once the card has it again: other programs that filled it may be closed by now.
	if (double Used, May, Beside; PoolShare < 1.f && WWDiary::CardMemory(Used, May, Beside) && Used < May * .8)
	{
		PoolShare = FMath::Min(1.f, PoolShare / .75f);
		GeometryDetail(this);
		WWNote(TEXT("WW picture: the card has room again, %.0f of %.0f MB; the textures get %.0f %% of theirs"), Used, May, PoolShare * 100);
	}
	if (AdaptiveFPS <= 0) return; // Adapt sets all as chosen
	if (bLightRises && bLean) { Lean(false); WWNote(TEXT("WW DLSS: the light as chosen")); }
	else if (bRises && Eased >= 0)
	{
		const int32 Mine = FMath::Max3(GetShadowQuality(), GetGlobalIlluminationQuality(), GetViewDistanceQuality());
		const int32 Up = Eased + (Spare > 2.2f ? 2 : 1), Next = Up >= Mine ? -1 : Up;
		Ease(Next, Thinned >= 0 && (Next < 0 || Thinned < Next)); // the effects and plants come along if they are behind: from a game begun at a lower level they stayed at 0 to its end (T168)
		Roomy = Stood = 0; Starved = -8; bRose = true;
		WWNote(TEXT("WW adaptive: drawn at preset %d again, %d is chosen"), Eased < 0 ? Mine : Eased, Mine);
	}
	else if (Eased >= 0) WWNote(TEXT("WW adaptive: hidden, but no room for a step up yet: %d of %d"), Roomy, Patience * 3);
	bRises = bLightRises = false;
}
bool UWWUserSettings::Simpler()
{
	const int32 Mine = FMath::Max3(GetShadowQuality(), GetGlobalIlluminationQuality(), GetViewDistanceQuality()), Level = Eased < 0 ? Mine : FMath::Min(Mine, Eased);
	if (AdaptiveFPS <= 0 || Level <= 0) return false;
	Ease(Level > 2 ? 2 : Level - 1, true);
	Starved = Roomy = Stood = 0; bRose = false;
	WWNote(TEXT("WW adaptive: too slow behind the loading picture already, drawn at preset %d for now, %d is chosen"), Eased, Mine);
	return true;
}
void UWWUserSettings::Chose()
{
	PoolShare = 1.f;
	Measured = -1; Roomy = Stood = 0; Patience = 40; bRose = false;
	Starved = -20; // ten seconds before slowness counts against it
	if (Eased >= 0 || Thinned >= 0) Ease(-1, true);
}
// The last thing to give way. bMore: there are still pixels to give back first; bFull: none are being given back now. True when the picture has just been made simpler.
bool UWWUserSettings::Strain(float FPS, float Could, bool bMore, bool bFull)
{
	++Stood;
	const bool bLimited = GetFrameRateLimit() > 0.f && FPS > GetFrameRateLimit() * .9f; // the player's own limit is not slowness
	Starved = Starved < 0 ? Starved + 1 : (!bMore || FPS < 12.f) && !bLimited && FPS < FMath::Min(AdaptiveFPS * .7f, 40.f) ? Starved + (FPS < 12.f ? 4 : FPS < 25.f ? 2 : 1) : 0;
	const int32 Mine = FMath::Max3(GetShadowQuality(), GetGlobalIlluminationQuality(), GetViewDistanceQuality()), Level = Eased < 0 ? Mine : FMath::Min(Mine, Eased);
	// The step itself stands the game for .9 s (b23, T170), and another program may only pass by: three seconds of a crawl, six of slow frames, twelve of ones that can still be played with.
	// Each half second counts for what it was itself: one long frame after three seconds of 38 was enough for the step.
	if (Starved >= 24 && Level > 0)
	{
		if (bRose && Stood < 240) Patience = FMath::Min(Patience * 2, 1200); // it went up and could not stay there: the next try comes later
		Ease(FPS < 12.f && Level > 2 ? 2 : Level - 1);
		Starved = -8; Roomy = Stood = 0; bRose = bRises = false; // the step itself costs some long frames: four seconds before it is judged. From Cinematic it went down to Medium in three
		WWNote(TEXT("WW adaptive: %.0f fps under the %d target, drawn at preset %d for now, %d is chosen"), FPS, AdaptiveFPS, Eased, Mine);
		return true;
	}
	if (Eased < 0)
	{
		if (Measured >= 0) { Measured = -1; SaveSettings(); } // it is drawn as chosen again, and so the next game begins
		return false;
	}
	// Up again: with half as many frames to spare after twenty seconds, with just enough after a minute.
	const float Times = Could / FMath::Max(1, FMath::Min(AdaptiveFPS, 60)); // 60 is room enough, also where 120 are asked for
	if (bFull && (bLimited || FPS > FMath::Min(AdaptiveFPS * .9f, 50.f)) && Times > .97f)
	{
		Spare = Roomy > 0 ? FMath::Min(Spare, Times) : Times;
		Roomy += Times > 1.5f ? 3 : 1;
	}
	else Roomy /= 2; // one long frame is not the end of it
	// Going up stands the game for a second (757 to 1513 ms in b20), so it waits until something hides it (Rise) or the next world is made ready (Fit).
	// Once seen, it stays until the card really falls behind: b23 had room eight times in an hour, and never in the half second in which the menu was opened (T171).
	const bool bWas = bRises;
	bRises = Roomy >= Patience * 3 || (bRises && Starved < 8);
	if (bRises && !bWas) WWNote(TEXT("WW adaptive: %.0f fps, room again; the picture goes up when it is hidden next"), FPS);
	if (Eased != Measured && Stood >= 600) { Measured = Eased; SaveSettings(); } // five minutes are no passing slowness
	return false;
}
// Once a minute: what the game really ran at, and how it was drawn; and the same for standing, walking, running and driving each, for a walk brings new land and standing still does not.
// Without it the log of an hour's play told the first five seconds. The first three come after twenty seconds each: a short try leaves its numbers too.
void UWWUserSettings::Tally(int32 Gait)
{
	struct FGait { TArray<float> Took; WWDiary::FTimes Sum; };
	static const TCHAR* Called[] = { TEXT("standing"), TEXT("walking"), TEXT("running"), TEXT("driving") };
	static FGait Gaits[UE_ARRAY_COUNT(Called)];
	static double Was = 0, Since = 0;
	static uint64 Last = 0;
	static int32 Lines = 0;
	const double Now = FPlatformTime::Seconds();
	auto Anew = [&] { for (FGait& One : Gaits) { One.Took.Reset(); One.Sum = WWDiary::FTimes(); } Since = Now; };
	// The menu holds the game, and this is not called then: the time until it is again is no frame. Four seconds in the menu once stood here as one of 4149 ms.
	if (Last && GFrameCounter == Last + 1 && Gait >= 0)
	{
		FGait& Own = Gaits[FMath::Clamp(Gait, 0, int32(UE_ARRAY_COUNT(Called)) - 1)];
		const WWDiary::FTimes T = WWDiary::Times();
		Own.Took.Add(float((Now - Was) * 1000));
		Own.Sum.Game += T.Game; Own.Sum.Draw += T.Draw; Own.Sum.Hand += T.Hand; Own.Sum.Card += T.Card;
	}
	else if (Last && Now - Was < 5) Since += Now - Was;
	else { Anew(); Lines = 0; WWDiary::Costs(0); } // the first frame, or back from the title
	Was = Now; Last = GFrameCounter;
	TArray<float> Took;
	if (Now - Since < (Lines < 3 ? 20 : 60)) return;
	for (const FGait& One : Gaits) Took.Append(One.Took);
	if (Took.Num() < 100) return;
	auto Say = [](TArray<float>& Of) // frames a second, those of the slowest hundredth, the longest frame and how many were felt
	{
		Of.Sort();
		const int32 Slow = FMath::Max(1, Of.Num() / 100);
		double All = 0, Worst = 0;
		int32 Felt = 0;
		for (int32 I = 0; I < Of.Num(); ++I) { All += Of[I]; Felt += Of[I] > 25; if (I >= Of.Num() - Slow) Worst += Of[I]; }
		return FString::Printf(TEXT("%.0f fps, 1%% low %.0f, longest %.0f ms, %d of %d frames over 25 ms"), 1000 * Of.Num() / All, 1000 * Slow / Worst, Of.Last(), Felt, Of.Num());
	};
	static const auto* Most = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS")); // what holds now: these are the game's own frames, the made-up ones are not among them
	WWNote(TEXT("WW minute: %s, card %.1f ms now, %.0f %% of %d lines, preset %d, DLSS %d, made-up frames %d, holds %d, limit %.0f, screen %d Hz%s"),
		*Say(Took), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), AdaptiveScale, DrawnLines(this), Eased < 0 ? PresetLevel(this) : Eased, DLSS, MadeHere(FrameGen), AdaptiveFPS, Most ? Most->GetFloat() : -1.f, ScreenHz(), WWDiary::Where ? *(TEXT(" | ") + WWDiary::Where()) : TEXT(""));
	for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Called)); ++I)
	{
		FGait& One = Gaits[I];
		if (One.Took.Num() < 100) continue; // a step to the side tells nothing
		const double N = One.Took.Num();
		const FString Its = Say(One.Took);
		WWNote(TEXT("WW minute, %s: %s | a frame took: game %.1f, drawing %.1f, handing over %.1f, card %.1f ms"), Called[I], *Its, One.Sum.Game / N, One.Sum.Draw / N, One.Sum.Hand / N, One.Sum.Card / N);
	}
	WWNote(TEXT("WW minute, our own steps, ms a frame: %s"), *WWDiary::Costs());
	++Lines;
	Anew();
}
static const float DLSSShare[] = { 0, 100, 66.7f, 58, 50 }; // of the screen's width, by the modes of DLSS
static int32 DLSSDown = 0, DLSSChosen = 0; // how many modes below the player's own it draws now, and which that was
bool UWWUserSettings::Fit(bool bFirst)
{
	const float Card = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), May = 1000.f / (FMath::Max(AdaptiveFPS, 1) * .97f);
	const int32 Mine = FMath::Max3(GetShadowQuality(), GetGlobalIlluminationQuality(), GetViewDistanceQuality()), Level = Eased < 0 ? Mine : FMath::Min(Mine, Eased);
	bool bChanged = false;
	if (AdaptiveFPS > 0 && Card > .5f)
	{
		const int32 Mode = HasDLSS() ? FMath::Clamp(DLSS, 0, 4) : 0;
		float Takes = Card;
		if (auto* SP = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")); SP && Mode && Card > May)
		{
			if (DLSSChosen != Mode) { DLSSChosen = Mode; DLSSDown = 0; }
			const int32 Lowest = FMath::Max(Mode, DrawnLines(this) > 1440 ? 4 : 3), Before = DLSSDown;
			// As Adapt has it: the light first, a tenth of the time; then the pixels, six tenths of it.
			const bool bLight = !bLean && GetGlobalIlluminationQuality() > 2;
			if (bLight) Lean(true);
			auto Then = [&] { return Card * (bLight ? .9f : 1.f) * (.4f + .6f * FMath::Square(DLSSShare[Mode + DLSSDown] / DLSSShare[Mode + Before])); };
			while (Mode + DLSSDown < Lowest && Then() > May) ++DLSSDown;
			Takes = Then();
			bChanged = bLight || DLSSDown != Before;
			if (bChanged)
			{
				SP->Set(AdaptiveScale = DLSSShare[Mode + DLSSDown], ECVF_SetByGameSetting);
				WWNote(TEXT("WW DLSS: fitted behind the loading picture, the card took %.1f ms and may take %.1f: %.0f %% of the screen's width%s"), Card, May, AdaptiveScale, bLean ? TEXT(", the light a step coarser") : TEXT(""));
			}
		}
		else if (SP && !Mode && Card > May)
		{
			// Without DLSS the pixels themselves give way, as in Adapt: down to two thirds, never below. Until b23 such a card was fitted under the player's hands, a step at a time.
			float Unused, Own, Lo, Hi;
			GetResolutionScaleInformationEx(Unused, Own, Lo, Hi);
			const float Whole = Own * FMath::Clamp(Fine, 100, 200) / 100.f, Least = Fine > 100 ? Own : FMath::Min(67.f, Own), From = AdaptiveScale > 0 ? AdaptiveScale : Whole;
			const float Next = FMath::Clamp(From * FMath::Sqrt(FMath::Max(.01f, (May / Card - .4f) / .6f)), Least, FMath::Max(Least, From));
			Takes = Card * (.4f + .6f * FMath::Square(Next / From));
			if (Next < From - 1)
			{
				bChanged = true;
				SP->Set(AdaptiveScale = Next, ECVF_SetByGameSetting);
				WWNote(TEXT("WW adaptive: fitted behind the loading picture, the card took %.1f ms and may take %.1f: %.0f %% of the screen's width"), Card, May, Next);
			}
		}
		// What would be too slow in play goes down here (Strain's own measure), and what has room goes up a step: either stands the game for a second.
		if (Level > 0 && Takes > 1000.f / FMath::Min(AdaptiveFPS * .7f, 40.f))
		{
			Ease(Level - 1, true);
			Starved = Roomy = Stood = 0; bRose = false; bChanged = true;
			WWNote(TEXT("WW adaptive: the card would take %.1f ms, drawn at preset %d for now, %d is chosen"), Takes, Eased, Mine);
		}
		else if (bFirst && Eased >= 0 && Eased < Mine && Card < May * .7f)
		{
			Ease(Eased + 1 >= Mine ? -1 : Eased + 1, true);
			Starved = Roomy = Stood = 0; bRose = bChanged = true;
			WWNote(TEXT("WW adaptive: the card takes %.1f ms, drawn at preset %d, %d is chosen"), Card, Eased < 0 ? Mine : Eased, Mine);
		}
	}
	// The first made-up frame stood the game for 1.2 s, twenty seconds into play (b20). Here nobody sees it.
	const bool bMade = MakingUp();
	MadeUp(this);
	return bChanged || MakingUp() != bMade;
}
// The scale as it is chosen now, at once. Adapt sees to it twice a second in play, but the menu holds the game, and there nothing was seen of a change.
// Adapt itself is not called for it: it would take the call for a measured frame rate.
void UWWUserSettings::Rescale()
{
	auto* SP = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));
	if (!SP) return;
	const int32 Mode = HasDLSS() ? FMath::Clamp(DLSS, 0, 4) : 0;
	if (auto* Enable = IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")); Enable && Enable->GetInt() != (Mode > 0)) Enable->Set(Mode > 0 ? 1 : 0, ECVF_SetByGameSetting);
	float Share, Mine, Lo, Hi;
	GetResolutionScaleInformationEx(Share, Mine, Lo, Hi);
	SP->Set(AdaptiveScale = Mode ? DLSSShare[Mode + (DLSSChosen == Mode && AdaptiveFPS > 0 ? DLSSDown : 0)] : Mine * FMath::Clamp(Fine, 100, 200) / 100.f, ECVF_SetByGameSetting);
	MadeUp(this);
}
void UWWUserSettings::Adapt(float FPS)
{
	const FWWStep Step1(TEXT("fitting the picture"));
	// More than the card can hold is carried to and fro over the bus in every frame, and each of them takes a third of a second. The textures give way, a quarter at a time.
	static int32 Full = 0;
	double Used, May, Beside;
	Full = WWDiary::CardMemory(Used, May, Beside) && Used > May * .97 ? Full + 1 : 0;
	if (Full >= 4 && PoolShare > .3f)
	{
		Full = 0;
		PoolShare *= .75f;
		GeometryDetail(this);
		WWNote(TEXT("WW picture: the card's memory is full, %.0f of %.0f MB and %.0f beside it; the textures get %.0f %% of their room"), Used, May, Beside, PoolShare * 100);
	}
	// With nothing to hold there was no way out of a crawl. Nobody plays at so few frames by choice.
	static int32 Crawls = 0;
	Crawls = AdaptiveFPS <= 0 && FPS < 12.f && !WWDiary::Settling() ? Crawls + 1 : 0;
	if (Crawls >= 6) { Crawls = 0; AdaptiveFPS = 30; WWNote(TEXT("WW adaptive: %.0f fps with nothing to hold; from now on 30 are held"), FPS); }
	auto* SP = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));
	if (!SP) return;
	float N, Mine, Lo, Hi; GetResolutionScaleInformationEx(N, Mine, Lo, Hi);
	Mine *= FMath::Clamp(Fine, 100, 200) / 100.f; // the upscaler gathers up to twice the screen's width and height
	MadeUp(this);
	// DLSS draws fewer pixels and rebuilds the rest, so it owns the render scale; the adaptive steps below stand down. With a frame rate to hold,
	// it takes first a step of the thrown back light, then goes from the player's own mode to the next one down where the card falls behind (thick wood on a 4K screen), and back where there is room.
	if (auto* Enable = IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")))
	{
		const float* Scale = DLSSShare;
		const int32 Mode = HasDLSS() ? FMath::Clamp(DLSS, 0, 4) : 0;
		if (Enable->GetInt() && !Mode) AdaptiveScale = 0; // the scale it had is not the player's
		if (Enable->GetInt() != (Mode > 0)) Enable->Set(Mode > 0 ? 1 : 0, ECVF_SetByGameSetting);
		if (Mode)
		{
			static int32 Late = 0, Room = 0;
			int32& Down = DLSSDown;
			int32& Chosen = DLSSChosen;
			if (Chosen != Mode || AdaptiveFPS <= 0) { Chosen = Mode; Down = Late = Room = 0; if (bLean) Lean(false); }
			if (AdaptiveFPS > 0 && !(GShaderCompilingManager && GShaderCompilingManager->IsCompiling()))
			{
				const int32 Lowest = FMath::Max(Mode, DrawnLines(this) > 1440 ? 4 : 3); // half the pixels' width is enough only on a 4K screen
				const float Took = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), Able = Took > .5f ? FMath::Max(FPS, 1000.f / Took) : FPS;
				// How much longer a frame would take one mode up: six tenths of its time go with the number of pixels.
				const float Dearer = Down ? 1 + .6f * (FMath::Square(Scale[Mode + Down - 1] / Scale[Mode + Down]) - 1) : 1.1f;
				// Another quality group stands the game for a third of a second and more (b16); other pixels do not. So in the first seconds only these give way.
				const bool bLight = !bLean && GetGlobalIlluminationQuality() > 2 && !WWDiary::Settling();
				if (Late >= 2) bLightRises = false; // not for a single long frame
				Late = Able < AdaptiveFPS * .97f ? Late + 1 : 0; // at .94 a thick wood stayed at 56 of 60 for good
				Room = (Down || bLean) && Able > AdaptiveFPS * 1.1f * Dearer ? Room + 1 : 0;
				if (Late >= 4 && (bLight || Mode + Down < Lowest))
				{
					if (bLight) { Lean(true); WWNote(TEXT("WW DLSS: the light a step coarser, %.0f fps, %d to hold"), FPS, AdaptiveFPS); }
					else Down++;
					Late = Room = 0;
				}
				else if (Room >= 12 && (Down || !WWDiary::Settling()))
				{
					if (Down) Down--;
					else bLightRises = true; // another quality group: when nobody sees it (Rise)
					Late = Room = 0;
				}
				else if (bLean) Lean(true); // the menu may have set it anew
				if (!WWDiary::Settling()) Strain(FPS, Able, Able < AdaptiveFPS * .97f && (bLight || Mode + Down < Lowest), !Down && !bLean);
			}
			else if (AdaptiveFPS <= 0 && Eased >= 0) Ease(-1);
			if (const float Share = Scale[Mode + Down]; AdaptiveScale != Share)
			{
				SP->Set(AdaptiveScale = Share, ECVF_SetByGameSetting);
				WWNote(TEXT("WW DLSS: %.0f %% of the screen's width, %.0f fps, %d to hold"), Share, FPS, AdaptiveFPS);
			}
			return;
		}
	}
	if (bLean) Lean(false);
	if (AdaptiveFPS <= 0 && Eased >= 0) Ease(-1);
	if (AdaptiveFPS <= 0) { if (AdaptiveScale != Mine) SP->Set(AdaptiveScale = Mine, ECVF_SetByGameSetting); return; }
	if (!AdaptiveScale) SP->Set(AdaptiveScale = Mine, ECVF_SetByGameSetting); // it was only noted: extra sharpness was not drawn until the first dip
	if (WWDiary::Settling()) return; // a saved world that began at 6 fps was drawn at Medium though Cinematic was chosen (0.9.8 b16)
	if (GShaderCompilingManager && GShaderCompilingManager->IsCompiling()) return; // slowness that passes by itself must not blur the picture
	const float Least = Fine > 100 ? Mine * 100.f / Fine : FMath::Min(67.f, Mine); // below two thirds the picture is visibly soft
	// What the card alone could do: where the monitor, the FPS limit or the processor holds the frames back, fewer pixels would give nothing.
	const float Card = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), Could = Card > .5f ? FMath::Max(FPS, 1000.f / Card) : FPS;
	// Drop excess pixels immediately when the GPU is far behind.
	const float Next = Could < 20.f && AdaptiveFPS >= 30 ? Least : FMath::Clamp(AdaptiveScale + (Could < AdaptiveFPS * .92f ? -5.f : Could > AdaptiveFPS * 1.2f ? 5.f : 0.f), Least, Mine);
	if (Next != AdaptiveScale) SP->Set(AdaptiveScale = Next, ECVF_SetByGameSetting);
	// Fewer pixels were not enough: after three seconds at the lowest scale and still far under the target every quality group goes down one step, for now.
	if (Strain(FPS, Could, Next > Least && Could < AdaptiveFPS * .92f, Next >= Mine)) SP->Set(AdaptiveScale = Mine, ECVF_SetByGameSetting);
}

// A card that holds the full detail with pixels to spare. By its name: the engine's own benchmark cannot be trusted (below).
static bool StrongCard()
{
	static const TCHAR* Names[] = { TEXT("RTX 5070"), TEXT("RTX 5080"), TEXT("RTX 5090"), TEXT("RTX 4070"), TEXT("RTX 4080"), TEXT("RTX 4090"), TEXT("RTX 3080"), TEXT("RTX 3090"), TEXT("RX 9070"), TEXT("RX 7800"), TEXT("RX 7900"), TEXT("RX 6900"), TEXT("RX 6950") };
	for (const TCHAR* Name : Names) if (GRHIAdapterName.Contains(Name)) return !GRHIAdapterName.Contains(TEXT("Laptop")) || GRHIAdapterName.Contains(TEXT("90"));
	return false;
}

// Everything at its highest. On a screen of few pixels a strong card draws more than the screen has: leaves and needles
// far off are thinner than one pixel of Full HD, and only this keeps them from breaking up.
static void RealityPreset(UWWUserSettings* S)
{
	PlainTouches(S);
	S->SetOverallScalabilityLevel(3);
	S->SetResolutionScaleValueEx(100.f);
	const int32 High = DrawnLines(S);
	S->Fine = !StrongCard() || High > 1440 ? 100 : High > 1080 ? 125 : 150;
	// DLSS draws fewer pixels and this mode wants them all: only its native mode (DLAA) goes with it, and not over 100 %.
	S->DLSS = S->Fine == 100 && HasDLSS() ? 1 : 0;
	S->FrameGen = 0;
	S->AdaptiveFPS = S->Fine > 100 ? 90 : S->DLSS ? 45 : 0; // only the pixels beyond the screen's own are given back for speed; with DLSS all of them are drawn as long as that is no crawl (Adapt)
}

// Fits the settings to this computer: the start goes by the card, its memory, the processor and the screen, and from there Adapt goes by the frame rate.
struct FFit { int32 Level = 2, DLSS = 0, Hold = 60, FrameGen = 0; };
static void LightPreset(UWWUserSettings* S);
static FFit FitOf(const UWWUserSettings* S)
{
	FFit F;
	// Never start a cold map at 125-150% supersampling. Reality remains opt-in.
	if (StrongCard())
	{
		// Above Full HD all the pixels are more than the thick wood can pay for: DLSS draws them from fewer. The menu still offers them all.
		// 2560x1440 had none until build 11.
		F.DLSS = DrawnLines(S) > 1080 && HasDLSS() ? 2 : 0;
		F.Hold = HoldFor(90);
		F.FrameGen = MakesFrames() ? 1 : 0;
		return F;
	}
	// Not the engine's RunHardwareBenchmark; on a Vulkan laptop it scored an RTX 3050 at 13000 (about 50x too high) and chose Epic.
	// The card's own memory tells a middling card from a weak one, and Adapt() steps on from there by the frame rate the real scene gives.
	const double Has = CardRoom(), Room = Has > 0 ? Has / 1024 : 8.; // GB; a card that does not say is taken for a middling one
	F.Level = Room >= 7.5 ? 2 : Room >= 5 ? 1 : 0;
	// Epic names RTX 20, RX 6000 and Arc as the least for Lumen (hardware and software specifications). An older card may have 8 GB as well, a GTX 1080 or an RX 580, and was given High.
	if (!GRHISupportsRayTracing || GRHIAdapterName.Contains(TEXT("GTX"))) F.Level = FMath::Min(F.Level, 1);
	if (FPlatformMisc::NumberOfCores() < 6) F.Level = FMath::Min(F.Level, 1);
	F.DLSS = HasDLSS() ? F.Level > 0 ? 2 : 3 : 0;
	F.Hold = F.Level > 0 ? HoldFor(60) : 45;
	return F;
}
static void AutoPreset(UWWUserSettings* S)
{
	PlainTouches(S);
	const FFit F = FitOf(S);
	if (F.Level == 0) LightPreset(S);
	else { S->SetOverallScalabilityLevel(F.Level); S->SetResolutionScaleValueEx(100.f); }
	S->Fine = 100;
	S->DLSS = F.DLSS; S->AdaptiveFPS = F.Hold; S->FrameGen = F.FrameGen;
}

static void PerformancePreset(UWWUserSettings* S)
{
	PlainTouches(S);
	S->Fine = 100;
	S->SetOverallScalabilityLevel(1);
	S->SetTextureQuality(2);
	S->SetResolutionScaleValueEx(67.f);
	S->DLSS = HasDLSS() ? 3 : 0; S->AdaptiveFPS = HoldFor(60); S->FrameGen = 0; // nothing stays of the mode before
	if (!StrongCard()) return;
	// As many frames as the screen can show: DLSS Balanced, and one made-up frame per drawn one where the card can.
	if (MakesFrames()) S->FrameGen = 1;
	S->AdaptiveFPS = HoldFor(120);
}

// For a weak card: no bounced light and plain shadows, but the grass stays, or the forest floor would be bare.
static void LightPreset(UWWUserSettings* S)
{
	PlainTouches(S);
	S->Fine = 100;
	S->SetOverallScalabilityLevel(0);
	S->SetTextureQuality(1);
	S->SetFoliageQuality(1);
	S->SetResolutionScaleValueEx(67.f);
	S->DLSS = HasDLSS() ? 3 : 0; S->AdaptiveFPS = HoldFor(60); S->FrameGen = 0;
}

static int32 PresetLevel(const UGameUserSettings* S);

// In a log of build 16 the card stopped answering inside NVIDIA's part for made-up frames, and going back to the title gave two errors of it. The cause is not proven; but a map that ends and one that
// opens have nothing to make frames from, so they are off for that time. In play Adapt switches them on again, three seconds after the map is there at the earliest.
static void WatchMaps()
{
	static bool bWatched = false;
	if (bWatched) return;
	bWatched = true;
	FCoreUObjectDelegates::PreLoadMapWithContext.AddLambda([](const FWorldContext&, const FString&) { bMapOpens = true; MadeUp(UWWUserSettings::Get()); });
	FCoreUObjectDelegates::PostLoadMapWithWorld.AddLambda([](UWorld*) { bMapOpens = false; QuietUntil = FPlatformTime::Seconds() + 3; });
}
// The start before this one ended because the card stopped answering: the diary has the engine's own words for it.
static bool CardFell()
{
	if (!WWDiary::Cut()) return false;
	FString Before = WWDiary::Newest(1);
	const int32 Here = Before.Find(TEXT("\nTHIS START:"));
	const int32 Fell = Before.Find(TEXT("CRASH in "), ESearchCase::CaseSensitive);
	if (Fell < 0 || Here < Fell) return false;
	Before = Before.Mid(Fell, Here - Fell);
	for (const TCHAR* Says : { TEXT("GPU timeout"), TEXT("GPU crash"), TEXT("GPU has crashed"), TEXT("DXGI_ERROR_DEVICE"), TEXT("device removed"), TEXT("device lost") }) if (Before.Contains(Says)) return true;
	return false;
}
void UWWUserSettings::Startup()
{
	const FWWStep Step1(TEXT("the settings at the start"));
	WatchMaps();
	if (FrameGen > 0 && MakesFrames() && CardFell())
	{
		const int32 Had = FrameGen;
		FrameGen = Had > 1 ? 1 : 0;
		WWNote(TEXT("WW picture: the card stopped answering in the start before this one; made-up frames %d, were %d"), FrameGen, Had);
		SaveSettings();
	}
	// A change of the grass's density makes the engine sow it all anew at once, round every camera; while the map loads there is none,
	// and then it sowed the whole island: 14 million tufts, a stop of over a second and a third of the frames in the wood.
	auto* Grass = IConsoleManager::Get().FindConsoleVariable(TEXT("grass.Enable"));
	const int32 GrassWas = Grass ? Grass->GetInt() : 1;
	if (Grass) Grass->Set(0, ECVF_SetByCode);
	ON_SCOPE_EXIT { if (Grass) Grass->Set(GrassWas, ECVF_SetByCode); };
	// The engine's own full screen knows no rate and does not go well with changing windows: ours takes its place, at the size that was chosen there.
	if (GetFullscreenMode() == EWindowMode::Fullscreen && !FApp::IsUnattended())
	{
		const FIntPoint Had = GetScreenResolution(), Own = GetDesktopResolution();
		if (Had.X > 0 && Had != Own) { Wide = Had.X; High = Had.Y; }
		SetFullscreenMode(EWindowMode::WindowedFullscreen);
		Calm([this] { ApplyResolutionSettings(false); });
		SaveSettings();
	}
	// The game opens in full screen. Once for those who have it in a window: there the screen keeps Windows' own rate, and the settings showed none (a player's report, 0.9.5).
	if (DefaultsVersion < 13 && GetFullscreenMode() == EWindowMode::Windowed && !FApp::IsUnattended() && !FParse::Param(FCommandLine::Get(), TEXT("windowed")))
	{
		SetFullscreenMode(EWindowMode::WindowedFullscreen);
		SetScreenResolution(GetDesktopResolution());
		Calm([this] { ApplyResolutionSettings(false); });
		SaveSettings();
	}
	UseHz(); // first: how many frames are worth holding goes by it
	if (DefaultsVersion < 1)
	{
		// Keep expensive lighting below High on first launch. Preserve existing preferences.
		DefaultsVersion = 1;
		AutoPreset(this);
		SetFrameRateLimit(0.f);
		SetVSyncEnabled(false);
		ApplyNonResolutionSettings();
		SaveSettings();
	}
	if (DefaultsVersion < 4)
	{
		// Once, for everyone: measure this computer and pick settings it can run (Epic on a 6 GB laptop card gave 3 FPS).
		// Every row can still be raised by hand afterwards.
		DefaultsVersion = 4;
		AutoPreset(this);
		ApplyNonResolutionSettings();
		SaveSettings();
	}
	if (DefaultsVersion < 5)
	{
		// The game speaks English until the player picks another language, whatever the computer's own is. Once, for everyone.
		DefaultsVersion = 5;
		Language = 0;
		SaveSettings();
	}
	if (DefaultsVersion < 6)
	{
		// An RTX card has DLSS, and with it the same picture costs a good third less. Once, and only where it was never touched;
		// a strong card has just been given all its pixels (AutoPreset) and keeps them.
		DefaultsVersion = 6;
		if (!DLSS && !StrongCard() && GRHIAdapterName.Contains(TEXT("RTX")) && IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable"))) DLSS = 2;
		SaveSettings();
	}
	if (DefaultsVersion < 7)
	{
		// The first start gave every card the picture of a middling one, and an RTX card two thirds of the pixels besides.
		// Once, and only where nobody has changed it since.
		DefaultsVersion = 7;
		float N, Mine, Lo, Hi; GetResolutionScaleInformationEx(N, Mine, Lo, Hi);
		if (StrongCard() && PresetLevel(this) == 2 && Mine >= 99.f && AdaptiveFPS == 45 && (DLSS == 0 || DLSS == 2))
		{
			AutoPreset(this);
			ApplyNonResolutionSettings();
		}
		SaveSettings();
	}
	if (DefaultsVersion < 8)
	{
		// A 4K screen drew the thick wood at thirty frames, and nothing gave way: DLSS had no frame rate to hold. Once, and only where none was chosen.
		DefaultsVersion = 8;
		if (StrongCard() && DLSS && !AdaptiveFPS && GetDesktopResolution().Y > 1440) AdaptiveFPS = DLSS == 1 ? 45 : 60; // who asked for every pixel keeps them wherever that is no crawl
		SaveSettings();
	}
	if (DefaultsVersion < 9)
	{
		DefaultsVersion = 9;
		// Only migrate the previous automatic oversampling profile.
		if (StrongCard() && PresetLevel(this) == 3 && !DLSS && AdaptiveFPS == 90 && (Fine == 125 || Fine == 150))
		{
			AutoPreset(this);
			ApplyNonResolutionSettings();
		}
		SaveSettings();
	}
	if (DefaultsVersion < 10)
	{
		// 90 frames without DLSS is what a borderless 4K window was given when it passed for Full HD. Once; the chosen quality stays.
		DefaultsVersion = 10;
		if (StrongCard() && !DLSS && AdaptiveFPS == 90 && DrawnLines(this) > 1440 && IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable"))) { DLSS = 2; Fine = 100; AdaptiveFPS = 60; }
		SaveSettings();
	}
	if (DefaultsVersion < 11)
	{
		// Slowness that passed by was written over the chosen quality (Strain). Once: a strong card found at Low or Medium gets back what it had at first.
		DefaultsVersion = 11;
		if (StrongCard() && !DLSS && AdaptiveFPS > 0 && PresetLevel(this) >= 0 && PresetLevel(this) < 2)
		{
			AutoPreset(this);
			ApplyNonResolutionSettings();
		}
		SaveSettings();
	}
	if (DefaultsVersion < 12)
	{
		// A screen of 2560x1440 was given no DLSS, 60 frames were held whatever the screen shows, and every card but a strong one began alike. Once, and only where the settings stand as the
		// game itself left them.
		DefaultsVersion = 12;
		float N, Mine, Lo, Hi; GetResolutionScaleInformationEx(N, Mine, Lo, Hi);
		if (PresetLevel(this) == 2 && Mine >= 99.f && Fine == 100 && !FrameGen && (StrongCard() ? AdaptiveFPS == 60 && DLSS == (DrawnLines(this) > 1440 && HasDLSS() ? 2 : 0) : AdaptiveFPS == 45 && DLSS == (HasDLSS() ? 2 : 0)))
		{
			AutoPreset(this);
			ApplyNonResolutionSettings();
		}
		// Everything at Cinematic with all the pixels, or more, is for taking pictures: it began at 27 frames on an RTX 5080. Played with, it is changed once too, though it was set by hand;
		// it can be set again, and then it stays.
		else if (StrongCard() && HasDLSS() && PresetLevel(this) == 4 && DLSS <= 1)
		{
			AutoPreset(this);
			Measured = -1;
			ApplyNonResolutionSettings();
			WWNote(TEXT("WW picture: Cinematic with all the pixels was changed once to High, DLSS %d, made-up frames %d"), DLSS, FrameGen);
		}
		SaveSettings();
	}
	if (DefaultsVersion < 13)
	{
		// The title stood at three frames a second on an RTX 5060 Ti with 8 GB: everything was at Cinematic (a player's log, 0.9.5), and what such a picture needs that card's memory does not hold.
		// Once, for every card but a strong one, though it was set by hand; it can be set again, and then it stays.
		DefaultsVersion = 13;
		if (!StrongCard() && FMath::Max3(GetShadowQuality(), GetGlobalIlluminationQuality(), FMath::Max(GetReflectionQuality(), GetTextureQuality())) > 3)
		{
			WWNote(TEXT("WW picture: Cinematic is more than this card can hold; fitted to it once"));
			AutoPreset(this);
			Measured = -1;
			bRefitted = true;
			ApplyNonResolutionSettings();
		}
		SaveSettings();
	}
	WWNote(TEXT("WW picture: preset %d, drawn at %d %% of %d lines, holds %d fps, screen %d Hz, VSync %d, limit %.0f"), PresetLevel(this), Fine, DrawnLines(this), AdaptiveFPS, ScreenHz(), IsVSyncEnabled() ? 1 : 0, GetFrameRateLimit());
	WWNote(TEXT("WW picture: %s, DLSS %s, set to %d, frame generation %s, set to %d"), *GRHIAdapterName, IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")) ? TEXT("here") : TEXT("not installed"), DLSS,
		IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streamline.DLSSG.Enable")) ? TEXT("here") : TEXT("not installed"), FrameGen);
	FParse::Value(FCommandLine::Get(), TEXT("wwlang="), Language); // dev: force a language for one run
	if (FParse::Param(FCommandLine::Get(), TEXT("wwperf")))
	{
		PerformancePreset(this);
		ApplyNonResolutionSettings();
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("wwlight"))) { LightPreset(this); ApplyNonResolutionSettings(); } // dev: the light mode for this run
	int32 Preset = -1; float Scale = 0;
	if (FParse::Value(FCommandLine::Get(), TEXT("wwpreset="), Preset) && Preset >= 0) // dev: measure one preset for this run only; nothing is saved
	{
		SetOverallScalabilityLevel(Preset);
		AdaptiveFPS = 0; DLSS = 0; Fine = 100;
		FParse::Value(FCommandLine::Get(), TEXT("wwdlss="), DLSS); // 1 the screen's own pixels, 2 to 4 fewer and fewer
		FParse::Value(FCommandLine::Get(), TEXT("wwhold="), AdaptiveFPS); // the frames DLSS holds by going down (Adapt)
		if (FParse::Value(FCommandLine::Get(), TEXT("wwscale="), Scale)) { SetResolutionScaleValueEx(FMath::Min(Scale, 100.f)); Fine = FMath::Clamp(FMath::RoundToInt(Scale), 100, 200); }
		ApplyNonResolutionSettings();
	}
	// A step that was measured holds for that build, card, driver and size alone: one of an old, slow evening left an RTX 5080 at Low for two minutes of b20.
	if (const FString Here = FString::Printf(TEXT("%s, %s, %s, %d"), WW_VERSION, *GRHIAdapterName, *GRHIAdapterUserDriverVersion, DrawnLines(this)); MeasuredOn != Here)
	{
		if (Measured >= 0) WWNote(TEXT("WW picture: preset %d was measured on \"%s\", now it is \"%s\": measured anew"), Measured, *MeasuredOn, *Here);
		MeasuredOn = Here;
		Measured = -1;
		SaveSettings();
	}
	bRises = bLightRises = false;
	Ease(AdaptiveFPS > 0 ? Measured : -1, true);
	// DLSS holds from the first picture on, not from half a second into play: what is made ready behind the loading picture is then what play needs.
	if (auto* Enable = IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")))
	{
		const int32 Mode = HasDLSS() ? FMath::Clamp(DLSS, 0, 4) : 0;
		Enable->Set(Mode > 0 ? 1 : 0, ECVF_SetByGameSetting);
		if (auto* SP = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")); SP && Mode)
		{
			// What was found out in the last world holds in the next: it was made ready with all the pixels, and both were changed two seconds into play.
			if (DLSSChosen != Mode || AdaptiveFPS <= 0) DLSSDown = 0;
			DLSSChosen = Mode;
			SP->Set(AdaptiveScale = DLSSShare[Mode + DLSSDown], ECVF_SetByGameSetting);
			if (bLean) Lean(AdaptiveFPS > 0);
		}
	}
	WWNote(TEXT("WW picture: %s"), *WWPicture());
	Told();
	Loud();
}

FString WWPicture()
{
	auto Of = [](const FString& Name) { const auto* Var = IConsoleManager::Get().FindConsoleVariable(*Name); return Var ? Var->GetFloat() : -1.f; };
	static const TCHAR* Groups[] = { TEXT("ViewDistance"), TEXT("Shadow"), TEXT("GlobalIllumination"), TEXT("Reflection"), TEXT("AntiAliasing"), TEXT("Texture"), TEXT("Effects"), TEXT("PostProcess"), TEXT("Foliage"), TEXT("Shading") };
	FString Steps;
	for (const TCHAR* One : Groups) Steps += FString::FromInt(FMath::RoundToInt32(Of(FString::Printf(TEXT("sg.%sQuality"), One))));
	const auto* S = UWWUserSettings::Get();
	return FString::Printf(TEXT("drawn at %s (distance, shadow, light, mirrors, edges, textures, effects, last touches, plants, shading), %.0f %% of %d lines, DLSS %.0f, made-up frames %.0f, holds %d, limit %.0f, VSync %d, screen %d Hz, %s"),
		*Steps, Of(TEXT("r.ScreenPercentage")), DrawnLines(S), Of(TEXT("r.NGX.DLSS.Enable")), Of(TEXT("r.Streamline.DLSSG.Enable")), S->AdaptiveFPS, Of(TEXT("t.MaxFPS")), S->IsVSyncEnabled() ? 1 : 0, ScreenHz(),
		GEngine && GEngine->GameViewport && GEngine->GameViewport->bDisableWorldRendering ? TEXT("no world is drawn") : TEXT("the world is drawn"));
}

// A loop that hums on by itself with the loudness it was begun with: it is marked, so that the player's own measure reaches it too.
void WWLoop(UAudioComponent* Hum)
{
	if (!Hum) return;
	Hum->ComponentTags.AddUnique("WWFx");
	Hum->SetVolumeMultiplier(Hum->VolumeMultiplier * FMath::Max(.01f, WWFx));
}
void UWWUserSettings::Shine()
{
	if (GEngine) GEngine->DisplayGamma = 2.2f * FMath::Pow(2.f, FMath::Clamp(Brightness, 0.f, 1.f) - .5f);
	static const EColorVisionDeficiency Kinds[] = { EColorVisionDeficiency::NormalVision, EColorVisionDeficiency::Deuteranope, EColorVisionDeficiency::Protanope, EColorVisionDeficiency::Tritanope };
	if (!GIsEditor && FSlateApplication::IsInitialized() && FSlateApplication::Get().GetRenderer())
		FSlateApplication::Get().GetRenderer()->SetColorVisionDeficiencyType(Kinds[FMath::Clamp(ColourSight, 0, 3)], FMath::RoundToInt(10 * FMath::Clamp(ColourHelp, 0.f, 1.f)), true, false);
}
void UWWUserSettings::Loud()
{
	const float Was = FMath::Max(.01f, WWFx);
	FApp::SetVolumeMultiplier(MasterVolume);
	Shine();
	WWFx = EffectVolume; WWNature = NatureVolume; WWTalk = VoiceVolume;
	if (const float Now = FMath::Max(.01f, WWFx); Now != Was)
		for (TObjectIterator<UAudioComponent> Hum; Hum; ++Hum) if (Hum->ComponentHasTag("WWFx")) Hum->SetVolumeMultiplier(Hum->VolumeMultiplier * Now / Was);
}

// The detail level all ten graphics groups share, or -1 when they differ. The engine's own
// GetOverallScalabilityLevel also counts the render scale, so it calls every setup of ours "custom".
static int32 PresetLevel(const UGameUserSettings* S)
{
	const int32 L[] = { S->GetViewDistanceQuality(), S->GetShadowQuality(), S->GetGlobalIlluminationQuality(), S->GetReflectionQuality(), S->GetAntiAliasingQuality(),
		S->GetTextureQuality(), S->GetVisualEffectQuality(), S->GetPostProcessingQuality(), S->GetFoliageQuality(), S->GetShadingQuality() };
	for (int32 V : L) if (V != L[0]) return -1;
	return FMath::Clamp(L[0], 0, 4);
}

// Another size or rate for full screen; the settings that the game itself has fitted go along with it. A screen that refuses it stays as it was.
void UWWUserSettings::ShowAt(FIntVector To)
{
	const bool bFitted = ModeNow(this) == 0;
	const FIntVector Was = Shown();
	Wide = To.X; High = To.Y; Hz = To.Z;
	Calm([this, bFitted, Was]
	{
		if (!UseHz()) { Wide = Was.X; High = Was.Y; Hz = Was.Z; UseHz(); }
		if (bFitted) { const FFit F = FitOf(this); DLSS = F.DLSS; AdaptiveFPS = F.Hold; }
		Adapt(1000);
		SaveSettings();
	});
}

// Which of the four ways of the graphics page the settings stand at now, as those ways leave them: 0 fitted to this computer, 1 light, 2 fast, 3 real, -1 none.
static int32 ModeNow(const UWWUserSettings* S)
{
	float N, Scale, Lo, Hi;
	S->GetResolutionScaleInformationEx(N, Scale, Lo, Hi);
	const int32 Level = PresetLevel(S), Shade = S->GetShadowQuality(), Skins = S->GetTextureQuality(), Green = S->GetFoliageQuality();
	if (const FFit F = FitOf(S); S->Fine == 100 && S->DLSS == F.DLSS && S->AdaptiveFPS == F.Hold && S->FrameGen == F.FrameGen
		&& (F.Level ? Scale > 99.f && Level == F.Level : Shade == 0 && Skins == 1 && Green == 1 && Scale > 66.f && Scale < 68.f)) return 0;
	if (Scale > 99.f && Level == 3 && S->AdaptiveFPS == (S->Fine > 100 ? 90 : S->DLSS ? 45 : 0)) return 3;
	if (Scale < 66.f || Scale > 68.f || S->Fine != 100) return -1;
	return Shade == 0 && Skins == 1 && Green == 1 ? 1 : Shade == 1 && Skins == 2 && Green == 1 ? 2 : -1;
}

const TArray<FWWKey>& WWKeys()
{
	static const TArray<FWWKey> Keys = {
		{ "Forward", TEXT("Walk forward"), EKeys::W }, { "Back", TEXT("Walk back"), EKeys::S }, { "Left", TEXT("Walk left"), EKeys::A }, { "Right", TEXT("Walk right"), EKeys::D },
		{ "Jump", TEXT("Jump"), EKeys::SpaceBar }, { "Run", TEXT("Run"), EKeys::LeftShift }, { "Crouch", TEXT("Crouch and slide"), EKeys::LeftControl },
		{ "Strike", TEXT("Use the tool"), EKeys::LeftMouseButton }, { "Take", TEXT("Take and use"), EKeys::E }, { "Tool", TEXT("Change tool"), EKeys::Q }, { "Lamp", TEXT("Lantern"), EKeys::L },
		{ "Pack", TEXT("Pack and crafting"), EKeys::Tab }, { "Build", TEXT("Build menu"), EKeys::B }, { "Turn", TEXT("Turn what you build"), EKeys::R }, { "Undo", TEXT("Take down"), EKeys::X },
		{ "Drop", TEXT("Drop"), EKeys::G }, { "Suit", TEXT("Suit"), EKeys::V }, { "Pocket", TEXT("Take down from afar, next pocket"), EKeys::F }, { "Page", TEXT("Next page and compass"), EKeys::C }, { "Seek", TEXT("Choose what to seek"), EKeys::LeftAlt },
		{ "Radio", TEXT("Radio: tap to take it out, hold for the crank"), EKeys::R }, { "Knock", TEXT("Knock twice and listen"), EKeys::K },
		{ "Eat", TEXT("Eat"), EKeys::H }, { "Copy", TEXT("Copy part of the factory"), EKeys::Z }, { "Ledger", TEXT("Factory window"), EKeys::P }, { "Map", TEXT("Paper map"), EKeys::M }, { "Save", TEXT("Save the game"), EKeys::F5 }, { "Rate", TEXT("Show FPS"), EKeys::F6 }, { "Photo", TEXT("Photo mode"), EKeys::F7 }, { "Talk", TEXT("Talk to the friend"), EKeys::T }, { "Report", TEXT("Report a bug"), EKeys::F8 } };
	return Keys;
}
FName WWKeyWait;
FKey WWKey(FName Id)
{
	for (const FString& Line : UWWUserSettings::Get()->KeyBinds)
		if (FString Name, Key; Line.Split(TEXT("="), &Name, &Key) && Id == *Name)
			if (const FKey Mine(*Key); Mine.IsValid()) return Mine;
	const FWWKey* Row = WWKeys().FindByPredicate([Id](const FWWKey& K) { return K.Id == Id; });
	return Row ? Row->Default : EKeys::Invalid;
}
FString WWKeyName(const FKey& Key)
{
	static const TMap<FKey, const TCHAR*> Short = {
		{ EKeys::LeftMouseButton, TEXT("LMB") }, { EKeys::RightMouseButton, TEXT("RMB") }, { EKeys::MiddleMouseButton, TEXT("MMB") }, { EKeys::ThumbMouseButton, TEXT("M4") }, { EKeys::ThumbMouseButton2, TEXT("M5") },
		{ EKeys::LeftControl, TEXT("Ctrl") }, { EKeys::RightControl, TEXT("R Ctrl") }, { EKeys::LeftShift, TEXT("Shift") }, { EKeys::RightShift, TEXT("R Shift") }, { EKeys::LeftAlt, TEXT("Alt") }, { EKeys::RightAlt, TEXT("R Alt") },
		{ EKeys::SpaceBar, TEXT("Space") }, { EKeys::CapsLock, TEXT("Caps") } };
	if (const TCHAR* const* Name = Short.Find(Key)) return *Name;
	return Key.GetDisplayName(false).ToString();
}
FString WWKeySays(FName Id)
{
	const FKey Its = WWKey(Id);
	const FWWKey* Row = WWKeys().FindByPredicate([Id](const FWWKey& K) { return K.Id == Id; });
	if (WWPad::Used()) if (const FString Button = WWPad::Name(Id); !Button.IsEmpty()) return Button + TEXT("\x2060");
	return WWKeyName(Its) + (Row && Row->Default == Its ? TEXT("") : TEXT("\x2060"));
}
FString WWDrawn(const FString& Line)
{
	// The font has no capital of the Azerbaijani schwa and drew a box; its Cyrillic twin looks the same and is there.
	return Line.Replace(TEXT("\x2060"), TEXT(""), ESearchCase::CaseSensitive).Replace(TEXT("\x018F"), TEXT("\x04D8"), ESearchCase::CaseSensitive);
}
bool WWBind(FName Id, const FKey& Key)
{
	// The menus themselves stand on these, so no action can take them.
	static const FKey Kept[] = { EKeys::Escape, EKeys::F10, EKeys::Enter, EKeys::Up, EKeys::Down, EKeys::Left, EKeys::Right, EKeys::RightMouseButton, EKeys::MiddleMouseButton, EKeys::MouseScrollUp, EKeys::MouseScrollDown,
		EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine };
	if (!Key.IsValid() || Key.IsAnalog() || Key.IsGamepadKey() || Key.IsTouch() || Key == EKeys::AnyKey) return false;
	for (const FKey& K : Kept) if (K == Key) return false;
	TMap<FName, FKey> Now;
	for (const FWWKey& K : WWKeys()) Now.Add(K.Id, WWKey(K.Id));
	if (!Now.Contains(Id)) return false;
	for (auto& [Other, Its] : Now) if (Other != Id && Its == Key) Its = Now[Id]; // the two change places, so nothing is ever left without a key
	Now[Id] = Key;
	UWWUserSettings* S = UWWUserSettings::Get();
	S->KeyBinds.Reset();
	for (const FWWKey& K : WWKeys()) if (Now[K.Id] != K.Default) S->KeyBinds.Add(K.Id.ToString() + TEXT("=") + Now[K.Id].ToString());
	S->KeysChanged = true;
	S->SaveSettings();
	return true;
}
FString WWKeyed(const FString& Line)
{
	if (Line.Len() < 2 || (UWWUserSettings::Get()->KeyBinds.IsEmpty() && !WWPad::Used())) return Line;
	// A key stands apart in our lines: at an end or between wide gaps ("X   Take down"), or beside the word for holding it.
	FString Out;
	int32 I = 0;
	while (I < Line.Len())
	{
		int32 End = I;
		while (End < Line.Len() && !FChar::IsWhitespace(Line[End])) End++;
		if (End == I) { Out += Line[I++]; continue; }
		const FString Word = Line.Mid(I, End - I), Before = Line.Left(I), After = Line.Mid(End);
		const bool bHeld = Before.EndsWith(TEXT("Hold ")) || After.TrimStart().StartsWith(TEXT("basılı"));
		const bool bApart = (Before.IsEmpty() || Before.EndsWith(TEXT("  "))) && (After.IsEmpty() || After.StartsWith(TEXT("  ")));
		const FWWKey* Row = bHeld || bApart ? WWKeys().FindByPredicate([&](const FWWKey& K) { return WWKeyName(K.Default) == Word; }) : nullptr;
		Out += Row ? WWKeySays(Row->Id) : Word;
		I = End;
	}
	return Out;
}

static int32 Wrap(int32 V, int32 N) { return ((V % N) + N) % N; }
static FString SizeName(int32 X, int32 Y) { return FString::Printf(TEXT("%d x %d"), X, Y); }
// "16:9", or a plain number where the shape has no name.
static FString ShapeName(int32 X, int32 Y)
{
	static const struct { double Is; const TCHAR* Name; } Shapes[] = { { 16 / 9., TEXT("16:9") }, { 16 / 10., TEXT("16:10") }, { 4 / 3., TEXT("4:3") }, { 5 / 4., TEXT("5:4") }, { 3 / 2., TEXT("3:2") }, { 64 / 27., TEXT("21:9") }, { 43 / 18., TEXT("21:9") }, { 32 / 9., TEXT("32:9") } };
	const double Is = double(X) / FMath::Max(1, Y);
	for (const auto& Shape : Shapes) if (FMath::Abs(Is / Shape.Is - 1) < .01) return Shape.Name;
	return FString::Printf(TEXT("%.2f"), Is);
}
static TArray<FIntPoint> FullSizes() // that the screen has, the largest first
{
	TArray<FIntPoint> Out;
	for (const FIntVector& V : ScreenShows()) Out.AddUnique(FIntPoint(V.X, V.Y));
	return Out;
}
static TArray<int32> Rates() // that it has at the size it shows now, the fastest first
{
	ScreenHz();
	TArray<int32> Out;
	for (const FIntVector& V : ScreenShows()) if (V.X == SizeNow.X && V.Y == SizeNow.Y) Out.Add(V.Z);
	return Out;
}
static bool Windowed() { return UWWUserSettings::Get()->GetFullscreenMode() == EWindowMode::Windowed; }
static TArray<FIntPoint> WindowSizes() // that fit on the screen, the largest first
{
	TArray<FIntPoint> All;
	if (!UKismetSystemLibrary::GetSupportedFullscreenResolutions(All) || All.IsEmpty()) All = { {1280, 720}, {1366, 768}, {1600, 900}, {1920, 1080}, {2560, 1440}, {3840, 2160} };
	ScreenHz();
	const FIntPoint Most = SizeNow; // of the screen the game stands on
	All.RemoveAll([&](const FIntPoint& V) { return V.X > Most.X || V.Y > Most.Y; });
	if (All.IsEmpty()) All.Add(FIntPoint(1280, 720));
	All.Sort([](const FIntPoint& A, const FIntPoint& B) { return A.X * A.Y != B.X * B.Y ? A.X * A.Y > B.X * B.Y : A.X > B.X; });
	return All;
}
static FString OnOff(bool b) { return WWT(b ? TEXT("On") : TEXT("Off")); }

// What every row does and asks of the computer, how it goes back to its first value, and when it has no say.
static void Describe(TArray<FWWSettingRow>& Rows)
{
	struct FNote { const TCHAR* Label; const TCHAR* About; int32 Card, Memory, Cpu; };
	static const FNote Notes[] = {
		{ TEXT("Window mode"), TEXT("Fullscreen gives the game the whole screen, and you can still change windows at once."), 0, 0, 0 },
		{ TEXT("Screen size"), TEXT("How many pixels the picture has. Automatic takes the screen's own size. Windows keeps its own setting."), 5, 2, 0 },
		{ TEXT("Refresh rate (Hz)"), TEXT("How many pictures a second the screen shows. Automatic takes the highest it has at this size. Windows keeps its own setting."), 0, 0, 0 },
		{ TEXT("Resolution scale"), TEXT("Draws the world with fewer pixels and stretches it. The menus and letters stay sharp."), 5, 1, 0 },
		{ TEXT("Extra sharpness"), TEXT("Draws more pixels than the screen has, so that far leaves and needles stay clean. For strong cards only."), 5, 3, 0 },
		{ TEXT("FPS limit"), TEXT("The game never draws more frames than this. A lower number keeps the computer cooler and quieter."), 0, 0, 0 },
		{ TEXT("VSync (lock to monitor Hz)"), TEXT("Shows a frame only when the screen is ready for it, so the picture never tears. The mouse may feel a little later."), 0, 0, 0 },
		{ TEXT("Advanced settings"), TEXT("Shows the rows that the game sets by itself: resolution scale, extra sharpness and adaptive resolution."), 0, 0, 0 },
		{ TEXT("Show FPS"), TEXT("Writes the frames per second at the upper right while you play."), 0, 0, 0 },
		{ TEXT("Brightness"), TEXT("Lighter or darker for the whole picture. 50 is as the game was made."), 0, 0, 0 },
		{ TEXT("DLSS"), TEXT("The card draws fewer pixels and rebuilds the rest. Quality looks almost the same and gives far more FPS."), 2, 2, 0 },
		{ TEXT("Frame generation"), TEXT("The card adds frames of its own between the drawn ones. Motion is smoother, the mouse is not faster."), 2, 3, 1 },
		{ TEXT("Adaptive resolution"), TEXT("Holds this many FPS by drawing fewer pixels, and a simpler picture if that is not enough. Both come back by themselves."), 0, 0, 0 },
		{ TEXT("Fit to this computer"), TEXT("Looks at your graphics card and sets every row below for it."), 0, 0, 0 },
		{ TEXT("Light mode (weak PC)"), TEXT("For a weak computer: plain shadows and light, thin grass, fewer pixels."), 1, 1, 1 },
		{ TEXT("Performance mode"), TEXT("More FPS first: medium detail and fewer pixels. An RTX 40 or 50 also adds frames of its own."), 2, 2, 2 },
		{ TEXT("Reality mode"), TEXT("Everything at its finest. For a strong graphics card."), 5, 4, 3 },
		{ TEXT("Preset"), TEXT("Moves all the rows below together, one step at a time."), 0, 0, 0 },
		{ TEXT("View distance"), TEXT("How far trees, rocks and houses keep their fine shape."), 2, 2, 3 },
		{ TEXT("Shadows"), TEXT("How far and how sharply the shadows of trees and houses are drawn. Too few FPS: lower this first."), 4, 2, 2 },
		{ TEXT("Global illumination"), TEXT("Light that bounces from the ground and walls and fills the shade."), 5, 2, 1 },
		{ TEXT("Reflections"), TEXT("The sky and the shore in water, glass and wet metal."), 4, 2, 1 },
		{ TEXT("Anti-aliasing"), TEXT("Smooths the edges of branches and wires. From high on it is much cleaner and costs more."), 3, 1, 0 },
		{ TEXT("Textures"), TEXT("How fine bark, stone and skin look up close. Needs graphics memory, hardly any FPS."), 1, 5, 0 },
		{ TEXT("Effects"), TEXT("Smoke, fire, sparks and splashes."), 2, 1, 2 },
		{ TEXT("Post-processing"), TEXT("The last touches: glow round lamps, soft depth, shaded corners."), 2, 1, 0 },
		{ TEXT("Foliage"), TEXT("How thick the grass and small plants stand."), 3, 2, 2 },
		{ TEXT("Shading"), TEXT("How finely the light is worked out on every surface."), 2, 1, 0 },
		{ TEXT("Cast shadows"), TEXT("Off: trees, houses and people throw no shadow at all. It gives many FPS, but the picture turns flat."), 4, 2, 2 },
		{ TEXT("Smoothing method"), TEXT("What smooths jagged edges. Automatic takes DLSS where the card has it. FXAA is the lightest, TSR the cleanest without DLSS, DLAA the finest."), 3, 1, 0 },
		{ TEXT("Anisotropic filtering"), TEXT("How sharp ground, roads and floors stay when you see them at a slant. 16x is the sharpest."), 1, 0, 0 },
		{ TEXT("Vignette"), TEXT("The corners of the picture a little darker, as in a photograph."), 0, 0, 0 },
		{ TEXT("Bloom"), TEXT("The glow round fire, lamps and the sun."), 1, 0, 0 },
		{ TEXT("Distortion"), TEXT("Water and glass bend what is seen through them."), 1, 1, 0 },
		{ TEXT("Clearer picture"), TEXT("Brings out the small differences of light on bark, stone and grass."), 1, 0, 0 },
		{ TEXT("Sharpening"), TEXT("Draws every edge harder. It helps with DLSS Balanced and Performance; too much of it on fine leaves may flicker."), 0, 0, 0 },
		{ TEXT("Drawing on many cores"), TEXT("Several cores of the processor prepare the picture together. Turn it off only if the game stutters or crashes."), 0, 0, 3 },
		{ TEXT("Motion blur"), TEXT("Smears the picture a little when you turn fast."), 1, 0, 0 },
		{ TEXT("Language"), TEXT("The language of the menus and of every other text in the game."), 0, 0, 0 },
		{ TEXT("Voice language"), TEXT("The language Ali, his friends and the radio speak."), 0, 0, 0 },
		{ TEXT("Subtitle language"), TEXT("The language of the words below while somebody speaks. It need not be that of the voices."), 0, 0, 0 },
		{ TEXT("Field of view"), TEXT("How wide you see. A wide view helps against dizziness, but things look farther away."), 2, 0, 1 },
		{ TEXT("Head bob"), TEXT("The view sways with your steps. Turn it off if it makes you dizzy."), 0, 0, 0 },
		{ TEXT("Colour vision"), TEXT("For eyes that tell some colours badly: moves the colours that look alike apart, in the whole picture."), 0, 0, 0 },
		{ TEXT("Colour correction"), TEXT("How strongly the colours are moved. Does nothing while colour vision is normal."), 0, 0, 0 },
		{ TEXT("Size of subtitles and messages"), TEXT("The words while somebody speaks, and what has just happened at the upper left."), 0, 0, 0 },
		{ TEXT("Run without holding the key"), TEXT("Pressed once you run until you stop or press it again."), 0, 0, 0 },
		{ TEXT("Turning speed of the stick"), TEXT("How fast you turn with the right stick pushed all the way."), 0, 0, 0 },
		{ TEXT("Animals attack"), TEXT("Off: boars and stags run away and wolves keep their distance."), 0, 0, 0 },
		{ TEXT("Volume"), TEXT("Everything you hear, together."), 0, 0, 0 },
		{ TEXT("Game sounds"), TEXT("Steps, blows, machines, animals and buttons."), 0, 0, 0 },
		{ TEXT("Background: nature"), TEXT("Wind, rain, birds and water."), 0, 0, 0 },
		{ TEXT("Music"), TEXT("It steps back by itself when somebody speaks."), 0, 0, 0 },
		{ TEXT("Voices: radio, friends"), TEXT("The radio, your friends and the pages read aloud."), 0, 0, 0 },
		{ TEXT("Ali's voice"), TEXT("How loudly Ali, the one you play, talks."), 0, 0, 0 },
		{ TEXT("Ali talks"), TEXT("How often Ali talks to himself. Only what helps: hints and warnings."), 0, 0, 0 },
		{ TEXT("Swearing"), TEXT("Off: Ali says it without swearing."), 0, 0, 0 },
		{ TEXT("Mouse sensitivity"), TEXT("How far you turn when the mouse moves."), 0, 0, 0 },
		{ TEXT("Mouse up is down"), TEXT("The mouse pushed away looks down, as in an aeroplane."), 0, 0, 0 },
		{ TEXT("Quick keys 1 to 9"), TEXT("Point at a thing in the building list or in the pack and press a number. In play that number brings it to hand, pressed again it puts it away."), 0, 0, 0 },
		{ TEXT("Default keys"), TEXT("Every key goes back to where it was at first."), 0, 0, 0 },
		{ TEXT("Crouch and slide"), TEXT("Hold it while walking to crouch. Press it while running to slide."), 0, 0, 0 },
	};
	for (const FNote& N : Notes)
		for (FWWSettingRow& R : Rows)
			if (R.Label == N.Label) { R.About = N.About; R.Load[0] = N.Card; R.Load[1] = N.Memory; R.Load[2] = N.Cpu; }
	auto S = [] { return UWWUserSettings::Get(); };
	auto Row = [&Rows](const TCHAR* L) { FWWSettingRow* R = Rows.FindByPredicate([L](const FWWSettingRow& One) { return One.Label == L; }); check(R); return R; };
	auto Back = [&](const TCHAR* L, TFunction<void(UWWUserSettings*)> Do) { Row(L)->Reset = [S, Do] { Do(S()); S()->Loud(); S()->SaveSettings(); }; };
	Back(TEXT("Show FPS"), [](UWWUserSettings* U) { U->bShowFPS = false; });
	Back(TEXT("Brightness"), [](UWWUserSettings* U) { U->Brightness = .5f; });
	Back(TEXT("Motion blur"), [](UWWUserSettings* U) { U->bMotionBlur = false; });
	Back(TEXT("Voice language"), [](UWWUserSettings* U) { U->VoiceLanguage = -1; });
	Back(TEXT("Subtitle language"), [](UWWUserSettings* U) { U->SubtitleLanguage = -1; });
	Back(TEXT("Field of view"), [](UWWUserSettings* U) { U->FieldOfView = 90.f; });
	Back(TEXT("Colour vision"), [](UWWUserSettings* U) { U->ColourSight = 0; });
	Back(TEXT("Colour correction"), [](UWWUserSettings* U) { U->ColourHelp = 1.f; });
	Back(TEXT("Size of subtitles and messages"), [](UWWUserSettings* U) { U->TextSize = 1.f; });
	Back(TEXT("Run without holding the key"), [](UWWUserSettings* U) { U->bRunStays = false; });
	Back(TEXT("Turning speed of the stick"), [](UWWUserSettings* U) { U->PadSpeed = 150.f; });
	Back(TEXT("Head bob"), [](UWWUserSettings* U) { U->bHeadBob = true; });
	Back(TEXT("Animals attack"), [](UWWUserSettings* U) { U->bAnimalsAttack = true; });
	Back(TEXT("Volume"), [](UWWUserSettings* U) { U->MasterVolume = 1.f; });
	Back(TEXT("Game sounds"), [](UWWUserSettings* U) { U->EffectVolume = 1.f; });
	Back(TEXT("Background: nature"), [](UWWUserSettings* U) { U->NatureVolume = 1.f; });
	Back(TEXT("Music"), [](UWWUserSettings* U) { U->MusicVolume = .5f; });
	Back(TEXT("Voices: radio, friends"), [](UWWUserSettings* U) { U->VoiceVolume = 1.f; });
	Back(TEXT("Ali's voice"), [](UWWUserSettings* U) { U->SelfVolume = 1.f; });
	Back(TEXT("Ali talks"), [](UWWUserSettings* U) { U->SelfTalk = 2; });
	Back(TEXT("Swearing"), [](UWWUserSettings* U) { U->bRude = true; });
	Back(TEXT("Mouse sensitivity"), [](UWWUserSettings* U) { U->MouseSensitivity = .07f; });
	Back(TEXT("Mouse up is down"), [](UWWUserSettings* U) { U->bInvertY = false; });
	auto Has = [](const TCHAR* Var) { return IConsoleManager::Get().FindConsoleVariable(Var) != nullptr; };
	auto Mute = [&](const TCHAR* L, TFunction<const TCHAR*()> Why) { Row(L)->Idle = MoveTemp(Why); };
	Mute(TEXT("Resolution scale"), [S]() -> const TCHAR* { return S()->DLSS && HasDLSS() ? TEXT("DLSS sets it now. Turn DLSS off to set it yourself.") : nullptr; });
	Mute(TEXT("DLSS"), []() -> const TCHAR* { return HasDLSS() ? nullptr : TEXT("It needs an NVIDIA RTX card and its driver."); });
	Mute(TEXT("VSync (lock to monitor Hz)"), [S]() -> const TCHAR* { return MadeHere(S()->FrameGen) ? TEXT("While frame generation is on, VSync rests. Turn frame generation off to use it.") : nullptr; });
	Mute(TEXT("Frame generation"), []() -> const TCHAR* { return !MakesFrames() ? TEXT("It needs an RTX 40 or RTX 50 card and its driver.") : !CardQueue() ? TEXT("Windows has it switched off. Turn on hardware-accelerated GPU scheduling in the graphics settings of Windows, then restart the computer.") : SlowScreen() ? TEXT("The screen shows only about 60 pictures a second now, so more could not be seen. Choose a higher refresh rate above, if the screen has one.") : nullptr; });
	Mute(TEXT("Voice language"), []() -> const TCHAR* { return UWWUserSettings::Recorded(0) || UWWUserSettings::Recorded(2) ? nullptr : TEXT("Only Azerbaijani has been recorded so far."); });
	Mute(TEXT("Motion blur"), [S]() -> const TCHAR* { return S()->GetPostProcessingQuality() < 1 ? TEXT("Post-processing at low leaves it out.") : nullptr; });
	Mute(TEXT("Cast shadows"), [S]() -> const TCHAR* { const auto* Var = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ShadowQuality")); return S()->bCastShadows && Var && !Var->GetInt() ? TEXT("Shadows at low draws none. Raise it first.") : nullptr; });
	Mute(TEXT("Drawing on many cores"), [Has]() -> const TCHAR* { return Has(TEXT("r.RDG.ParallelExecute")) ? nullptr : TEXT("This version of the game cannot change it."); });
	Mute(TEXT("Refresh rate (Hz)"), []() -> const TCHAR* { return Windowed() ? TEXT("In a window the screen keeps the rate that Windows has set. Choose fullscreen first.") : nullptr; });
	Row(TEXT("Window mode"))->bAsk = Row(TEXT("Screen size"))->bAsk = Row(TEXT("Refresh rate (Hz)"))->bAsk = true;
	Row(TEXT("Screen size"))->Reset = [S] { if (!Windowed()) S()->ShowAt(FIntVector(0, 0, S()->Hz)); };
	Row(TEXT("Refresh rate (Hz)"))->Reset = [S] { if (!Windowed()) S()->ShowAt(FIntVector(S()->Wide, S()->High, 0)); };
}

// A language counts as recorded when Ali's first words are there in it; a line it lacks is heard in Azerbaijani (UGenesisSession::Spoken).
bool UWWUserSettings::Recorded(int32 Tongue)
{
	static const TArray<bool> Has = []
	{
		TArray<bool> Out;
		for (const TCHAR* End : { TEXT("EN"), TEXT("AZ"), TEXT("TR") }) Out.Add(FPackageName::DoesPackageExist(FString(TEXT("/Game/Genesis/Self/start_1_")) + End));
		Out[1] = true;
		return Out;
	}();
	return Has.IsValidIndex(Tongue) && Has[Tongue];
}
int32 UWWUserSettings::SpokenIn() const { return Recorded(VoiceLanguage) ? VoiceLanguage : VoiceLanguage < 0 && Recorded(Language) ? Language : 1; }
FString UWWUserSettings::Clean(const FString& Name)
{
	FString Out;
	for (const TCHAR T : Name) if (FChar::IsAlnum(T) || T > 160 || T == ' ' || T == '-' || T == '_') Out += T;
	Out = Out.TrimStartAndEnd().Left(16);
	return Out.IsEmpty() ? WWT(TEXT("Player")) : Out;
}
FString UWWUserSettings::Nick() const { return Clean(Nickname); }
bool UWWUserSettings::Tagged(const FString& Name, FString* Bare, FString* Tag)
{
	const int32 At = Name.Len() - 5;
	if (At < 1 || Name[At] != '-') return false;
	for (int32 I = At + 1; I < Name.Len(); ++I) if (Name[I] < '0' || Name[I] > '9') return false;
	if (Bare) *Bare = Name.Left(At);
	if (Tag) *Tag = Name.Mid(At + 1);
	return true;
}
FString UWWUserSettings::Shown(const FString& Name)
{
	FString Bare, Tag;
	return Tagged(Name, &Bare, &Tag) ? Bare + TEXT("#") + Tag : Name;
}
FString UWWUserSettings::Typed(const FString& Text) { return Text.TrimStartAndEnd().Replace(TEXT(" #"), TEXT("-")).Replace(TEXT("#"), TEXT("-")); }
FString UWWUserSettings::NewTag() { return FString::Printf(TEXT("%04d"), FMath::RandRange(1, 9999)); }
const FString& UWWUserSettings::PersonKey()
{
	if (CoopKey.IsEmpty()) { CoopKey = FGuid::NewGuid().ToString(); SaveSettings(); }
	return CoopKey;
}

const TArray<FWWSettingRow>& WWSettingRows()
{
	static TArray<FWWSettingRow> Rows;
	if (!Rows.IsEmpty()) return Rows;
	auto S = [] { return UWWUserSettings::Get(); };
	auto Head = [](const TCHAR* L) { Rows.Add({ L, nullptr, nullptr }); };
	auto Add = [](const TCHAR* L, TFunction<FString()> V, TFunction<void(int32)> C) { Rows.Add({ L, MoveTemp(V), MoveTemp(C) }); };
	auto Video = [S] { S()->Chose(); S()->ApplySettings(false); GeometryDetail(S()); S()->Rescale(); }; // applies and saves
	auto Saved = [S] { S()->SaveSettings(); };

	auto Group = [](const TCHAR* L) { Rows.Add({ L, nullptr, nullptr }); Rows.Last().bGroup = true; };
	auto OnOffRow = [&](const TCHAR* L, bool UWWUserSettings::* Of)
	{
		Add(L, [S, Of] { return OnOff(S()->*Of); }, [S, Saved, Of](int32) { S()->*Of = !(S()->*Of); Saved(); });
		Rows.Last().Switch = [S, Of] { return S()->*Of; };
	};

	Head(TEXT("DISPLAY"));
	// A row of which one is picked from a list that rolls down; the arrows of the old keys still go through it one by one.
	auto List = [&](const TCHAR* L, TFunction<FString()> V, TFunction<TArray<FString>()> Names, TFunction<int32()> At, TFunction<void(int32)> Pick)
	{
		Add(L, MoveTemp(V), [Names, At, Pick](int32 D) { if (const int32 N = Names().Num()) Pick(Wrap(At() + D, N)); });
		Rows.Last().Names = MoveTemp(Names); Rows.Last().At = MoveTemp(At); Rows.Last().Pick = MoveTemp(Pick);
	};
	List(TEXT("Window mode"),
		[] { return WWT(Windowed() ? TEXT("Windowed") : TEXT("Fullscreen")); },
		[] { return TArray<FString>{ WWT(TEXT("Fullscreen")), WWT(TEXT("Windowed")) }; },
		[] { return Windowed() ? 1 : 0; },
		[S, Video](int32 I)
		{
			S()->SetFullscreenMode(I ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen);
			UWWUserSettings::Calm([S, Video, I]
			{
				if (I)
				{
					S()->UseHz(); // the screen's own size first, then the window on it
					ScreenHz();
					// As large as the screen, its title bar would lie outside, and it could be neither moved nor closed.
					const FIntPoint Is = S()->GetScreenResolution(), Most = SizeNow;
					auto Fits = [&](const FIntPoint& V) { return V.X * 10 <= Most.X * 9 && V.Y * 10 <= Most.Y * 9; };
					if (!Fits(Is))
					{
						const TArray<FIntPoint> All = WindowSizes(); // the largest first
						const FIntPoint* Best = All.FindByPredicate([&](const FIntPoint& V) { return Fits(V) && FMath::Abs(double(V.X) * Most.Y / (double(V.Y) * Most.X) - 1) < .02; }); // of the screen's own shape
						S()->SetScreenResolution(Best ? *Best : FIntPoint(Most.X * 3 / 4, Most.Y * 3 / 4));
					}
				}
				Video();
				if (!I)
				{
					S()->UseHz();
#if PLATFORM_WINDOWS
					FillScreen(); // on the screen it stands on, which need not be the first
#endif
				}
			});
		});
	// Size and rate each in a row of their own: in one row nobody found the Hz (a player's word, 0.9.5). In a window the size is the window's.
	List(TEXT("Screen size"),
		[S]
		{
			if (Windowed()) { const FIntPoint R = S()->GetScreenResolution(); return SizeName(R.X, R.Y); }
			ScreenHz();
			const FString Is = SizeName(SizeNow.X, SizeNow.Y);
			return S()->Hz < 0 || !S()->Wide ? WWT(TEXT("automatic")) + TEXT(", ") + Is : Is;
		},
		[]
		{
			TArray<FString> Out;
			if (!Windowed()) Out.Add(WWT(TEXT("automatic")));
			for (const FIntPoint& V : Windowed() ? WindowSizes() : FullSizes()) Out.Add(SizeName(V.X, V.Y) + TEXT("   ") + ShapeName(V.X, V.Y));
			return Out;
		},
		[S]
		{
			if (Windowed())
			{
				const TArray<FIntPoint> All = WindowSizes();
				const FIntPoint Now = S()->GetScreenResolution();
				int32 At = 0; // the listed one closest to the present one
				for (int32 I = 1; I < All.Num(); ++I) if ((All[I] - Now).SizeSquared() < (All[At] - Now).SizeSquared()) At = I;
				return At;
			}
			return S()->Hz < 0 || !S()->Wide ? 0 : FullSizes().Find(FIntPoint(S()->Wide, S()->High)) + 1; // not found: the first
		},
		[S, Video](int32 I)
		{
			if (Windowed())
			{
				if (const TArray<FIntPoint> All = WindowSizes(); All.IsValidIndex(I)) { S()->SetScreenResolution(All[I]); UWWUserSettings::Calm(Video); }
				return;
			}
			const TArray<FIntPoint> All = FullSizes();
			if (I == 0) S()->ShowAt(FIntVector(0, 0, S()->Hz));
			else if (All.IsValidIndex(I - 1)) S()->ShowAt(FIntVector(All[I - 1].X, All[I - 1].Y, FMath::Max(S()->Hz, 0)));
		});
	List(TEXT("Refresh rate (Hz)"),
		[S]
		{
			const FString Is = FString::Printf(TEXT("%d Hz"), ScreenHz());
			return Windowed() || S()->Hz < 0 ? WWT(TEXT("as in Windows")) + TEXT(", ") + Is : !S()->Hz ? WWT(TEXT("automatic")) + TEXT(", ") + Is : Is;
		},
		[]
		{
			TArray<FString> Out = { WWT(TEXT("automatic")), WWT(TEXT("as in Windows")) };
			for (const int32 V : Rates()) Out.Add(FString::Printf(TEXT("%d Hz"), V));
			return Out;
		},
		[S]
		{
			const int32 At = S()->Hz > 0 ? Rates().Find(ScreenHz()) : INDEX_NONE;
			return S()->Hz < 0 || Windowed() ? 1 : At == INDEX_NONE ? 0 : At + 2;
		},
		[S](int32 I)
		{
			if (Windowed()) return;
			const TArray<int32> All = Rates();
			if (I == 0) S()->ShowAt(FIntVector(S()->Wide, S()->High, 0));
			else if (I == 1) S()->ShowAt(FIntVector(0, 0, -1));
			else if (All.IsValidIndex(I - 2)) S()->ShowAt(FIntVector(S()->Wide, S()->High, All[I - 2]));
		});
	Add(TEXT("Resolution scale"),
		[S] { float N, V, Lo, Hi; S()->GetResolutionScaleInformationEx(N, V, Lo, Hi); return FString::Printf(TEXT("%d %%"), FMath::RoundToInt(V)); },
		[S, Video](int32 D) { float N, V, Lo, Hi; S()->GetResolutionScaleInformationEx(N, V, Lo, Hi); S()->SetResolutionScaleValueEx(FMath::Clamp(FMath::RoundToFloat(V / 5.f) * 5.f + D * 5.f, 35.f, 100.f)); Video(); });
	Add(TEXT("Extra sharpness"),
		[S] { return S()->Fine > 100 ? FString::Printf(TEXT("%d %%"), S()->Fine) : OnOff(false); },
		[S, Saved](int32 D) { S()->Fine = 100 + 25 * Wrap(FMath::RoundToInt((S()->Fine - 100) / 25.f) + D, 5); if (S()->Fine > 100) S()->DLSS = 0; S()->Adapt(1000); Saved(); });
	Add(TEXT("FPS limit"),
		[S] { const int32 L = FMath::RoundToInt(S()->GetFrameRateLimit()); return L > 0 ? FString::Printf(TEXT("%d fps"), L) : WWT(TEXT("Unlimited")); },
		[S, Video](int32 D)
		{
			TArray<int32> Steps = { 30, 45, 60, 75, 90, 100, 120, 144, 165, 180, 240, 360, 480 };
			Steps.AddUnique(ScreenHz()); // the screen's own, however high
			Steps.Sort(); Steps.Add(0); // 0 = unlimited
			const int32 Now = FMath::RoundToInt(S()->GetFrameRateLimit());
			const int32 At = Steps.Find(Now);
			S()->SetFrameRateLimit(Steps[Wrap((At < 0 ? Steps.Num() - 1 : At) + D, Steps.Num())]);
			Video();
		});
	Add(TEXT("VSync (lock to monitor Hz)"), [S] { return OnOff(S()->IsVSyncEnabled()); }, [S, Video](int32) { S()->SetVSyncEnabled(!S()->IsVSyncEnabled()); Video(); });
	Rows.Last().Switch = [S] { return S()->IsVSyncEnabled(); };
	OnOffRow(TEXT("Show FPS"), &UWWUserSettings::bShowFPS);
	Add(TEXT("Brightness"), [S] { return FString::Printf(TEXT("%d"), FMath::RoundToInt(S()->Brightness * 100.f)); },
		[S, Saved](int32 D) { S()->Brightness = FMath::Clamp(S()->Brightness + D * .05f, 0.f, 1.f); S()->Shine(); Saved(); });

	Add(TEXT("DLSS"),
		[S] { static const TCHAR* Names[] = { TEXT("Off"), TEXT("DLAA (native)"), TEXT("Quality"), TEXT("Balanced"), TEXT("Performance") };
			return HasDLSS() ? WWT(Names[FMath::Clamp(S()->DLSS, 0, 4)]) : WWT(TEXT("not installed")); },
		[S, Saved](int32 D) { S()->DLSS = Wrap(S()->DLSS + D, 5); if (S()->DLSS) { S()->Fine = 100; S()->Smoothing = 0; } S()->Adapt(1000); GeometryDetail(S()); Saved(); });

	Add(TEXT("Frame generation"),
		[S] { return !MakesFrames() ? WWT(TEXT("not installed")) : S()->FrameGen ? FString::Printf(TEXT("x%d"), FMath::Min(S()->FrameGen, MostMade()) + 1) : OnOff(false); },
		[S, Saved](int32 D) { S()->FrameGen = Wrap(FMath::Min(S()->FrameGen, MostMade()) + D, MostMade() + 1); S()->Adapt(1000); Saved(); });

	Add(TEXT("Adaptive resolution"),
		[S] { return S()->AdaptiveFPS ? FString::Printf(TEXT("%d fps"), S()->AdaptiveFPS) : OnOff(false); },
		[S, Saved](int32 D) { static const int32 Steps[] = { 0, 30, 45, 60, 90, 120 }; int32 At = 0; for (int32 i = 0; i < 6; ++i) if (Steps[i] == S()->AdaptiveFPS) At = i; S()->AdaptiveFPS = Steps[Wrap(At + D, 6)]; S()->Adapt(1000); Saved(); });

	OnOffRow(TEXT("Advanced settings"), &UWWUserSettings::bAllRows);
	for (FWWSettingRow& R : Rows) R.bFine = R.Label == TEXT("Resolution scale") || R.Label == TEXT("Extra sharpness") || R.Label == TEXT("Adaptive resolution");

	Head(TEXT("GRAPHICS"));
	Add(TEXT("Fit to this computer"), [] { return WWT(TEXT("press right arrow")); },
		[S, Video](int32 D) { if (D < 0) return; AutoPreset(S()); Video(); });
	Rows.Last().Switch = [S] { return ModeNow(S()) == 0; };
	Add(TEXT("Light mode (weak PC)"), [] { return WWT(TEXT("press right arrow")); },
		[S, Video](int32 D)
		{
			if (D < 0) return;
			LightPreset(S());
			Video();
		});
	Rows.Last().Switch = [S] { return ModeNow(S()) == 1; };
	Add(TEXT("Performance mode"), [] { return WWT(TEXT("press right arrow")); },
		[S, Video](int32 D)
		{
			if (D < 0) return;
			PerformancePreset(S());
			Video();
		});
	Rows.Last().Switch = [S] { return ModeNow(S()) == 2; };
	Add(TEXT("Reality mode"), [] { return WWT(TEXT("press right arrow")); },
		[S, Video](int32 D)
		{
			if (D < 0) return;
			RealityPreset(S());
			Video();
		});
	Rows.Last().Switch = [S] { return ModeNow(S()) == 3; };
	for (FWWSettingRow& R : Rows) if (R.Change && R.Value() == WWT(TEXT("press right arrow"))) R.bCard = true;
	static const TCHAR* Levels[] = { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Epic"), TEXT("Cinematic") };
	Group(TEXT("Quality of the picture"));
	Add(TEXT("Preset"),
		[S] { const int32 L = PresetLevel(S()), Now = S()->Eased; const FString Mine = WWT(L >= 0 ? Levels[L] : TEXT("Custom")); return Now >= 0 && (L < 0 || Now < L) ? Mine + TEXT(", ") + WWT(TEXT("for now")) + TEXT(" ") + WWT(Levels[Now]) : Mine; },
		[S, Video](int32 D)
		{
			float N, Scale, Lo, Hi; S()->GetResolutionScaleInformationEx(N, Scale, Lo, Hi);
			const int32 Now = PresetLevel(S()); // from a custom mix, step from where the shadows are
			S()->SetOverallScalabilityLevel(FMath::Clamp((Now < 0 ? FMath::Clamp(S()->GetShadowQuality(), 0, 4) : Now) + D, 0, 4));
			S()->SetResolutionScaleValueEx(Scale); // the preset is about detail; the render scale stays the player's
			Video();
		});
	Rows.Last().Level = [S] { const int32 L = PresetLevel(S()); return L < 0 ? FMath::Clamp(S()->GetShadowQuality(), 0, 4) : L; };
	using FGet = int32 (UGameUserSettings::*)() const;
	using FSet = void (UGameUserSettings::*)(int32);
	auto Quality = [&](const TCHAR* L, FGet G, FSet Set)
	{
		Add(L, [S, G] { return WWT(Levels[FMath::Clamp((S()->*G)(), 0, 4)]); },
			[S, G, Set, Video](int32 D) { (S()->*Set)(FMath::Clamp((S()->*G)() + D, 0, 4)); Video(); });
		Rows.Last().Level = [S, G] { return FMath::Clamp((S()->*G)(), 0, 4); };
		Rows.Last().Reset = [S, Set, Video] { (S()->*Set)(StrongCard() ? 3 : 2); Video(); };
	};
	Quality(TEXT("View distance"), &UGameUserSettings::GetViewDistanceQuality, &UGameUserSettings::SetViewDistanceQuality);
	Quality(TEXT("Shadows"), &UGameUserSettings::GetShadowQuality, &UGameUserSettings::SetShadowQuality);
	Quality(TEXT("Global illumination"), &UGameUserSettings::GetGlobalIlluminationQuality, &UGameUserSettings::SetGlobalIlluminationQuality);
	Quality(TEXT("Reflections"), &UGameUserSettings::GetReflectionQuality, &UGameUserSettings::SetReflectionQuality);
	Quality(TEXT("Anti-aliasing"), &UGameUserSettings::GetAntiAliasingQuality, &UGameUserSettings::SetAntiAliasingQuality);
	Quality(TEXT("Textures"), &UGameUserSettings::GetTextureQuality, &UGameUserSettings::SetTextureQuality);
	Quality(TEXT("Effects"), &UGameUserSettings::GetVisualEffectQuality, &UGameUserSettings::SetVisualEffectQuality);
	Quality(TEXT("Post-processing"), &UGameUserSettings::GetPostProcessingQuality, &UGameUserSettings::SetPostProcessingQuality);
	Quality(TEXT("Foliage"), &UGameUserSettings::GetFoliageQuality, &UGameUserSettings::SetFoliageQuality);
	Quality(TEXT("Shading"), &UGameUserSettings::GetShadingQuality, &UGameUserSettings::SetShadingQuality);
	Group(TEXT("Single touches"));
	auto Touch = [&](const TCHAR* L, bool UWWUserSettings::* Of, bool bFirst)
	{
		auto Put = [S, Saved, Of](bool b) { S()->*Of = b; OwnTouches(S()); Saved(); };
		Add(L, [S, Of] { return OnOff(S()->*Of); }, [S, Of, Put](int32) { Put(!(S()->*Of)); });
		Rows.Last().Switch = [S, Of] { return S()->*Of; };
		Rows.Last().Reset = [Put, bFirst] { Put(bFirst); };
	};
	Touch(TEXT("Cast shadows"), &UWWUserSettings::bCastShadows, true);
	// Smoothing of edges. DLSS smooths them itself, so one of the plain ways turns it off, and DLAA or automatic turns it on again.
	auto DLSSHere = [] { return HasDLSS(); };
	static const TCHAR* Ways[] = { TEXT("automatic"), TEXT("Off"), TEXT("FXAA"), TEXT("TAA"), TEXT("TSR") };
	auto Smooth = [S, Video, DLSSHere](int32 I)
	{
		const bool bBack = I == 0 && S()->Smoothing > 0;
		S()->Smoothing = I > 4 ? 0 : FMath::Max(I, 0);
		if (I > 4) { S()->DLSS = 1; S()->Fine = 100; }
		else if (I > 0) S()->DLSS = 0;
		else if (bBack || S()->DLSS == 1) S()->DLSS = DLSSHere() && S()->Fine == 100 ? FitOf(S()).DLSS : 0;
		Video();
		S()->Adapt(1000);
	};
	List(TEXT("Smoothing method"),
		[S, DLSSHere]
		{
			if (S()->Smoothing > 0) return WWT(Ways[FMath::Min(S()->Smoothing, 4)]);
			if (S()->DLSS && DLSSHere()) return S()->DLSS == 1 ? FString(TEXT("DLAA")) : WWT(TEXT("automatic")) + TEXT(", DLSS");
			return WWT(TEXT("automatic")) + (S()->GetAntiAliasingQuality() >= 2 ? TEXT(", TSR") : TEXT(", TAA"));
		},
		[DLSSHere] { TArray<FString> Out; for (const TCHAR* Way : Ways) Out.Add(WWT(Way)); if (DLSSHere()) Out.Add(TEXT("DLAA")); return Out; },
		[S, DLSSHere] { return S()->Smoothing > 0 ? FMath::Min(S()->Smoothing, 4) : S()->DLSS == 1 && DLSSHere() ? 5 : 0; },
		Smooth);
	Rows.Last().Reset = [Smooth] { Smooth(0); };
	static const int32 Slants[] = { 0, 1, 2, 4, 8, 16 };
	auto Slope = [S, Saved](int32 I) { S()->Slant = Slants[FMath::Clamp(I, 0, 5)]; OwnTouches(S()); Saved(); };
	List(TEXT("Anisotropic filtering"),
		[S]
		{
			if (S()->Slant > 0) return FString::Printf(TEXT("%dx"), S()->Slant);
			const auto* Var = IConsoleManager::Get().FindConsoleVariable(TEXT("r.MaxAnisotropy"));
			return WWT(TEXT("automatic")) + (Var ? FString::Printf(TEXT(", %dx"), FMath::Max(1, Var->GetInt())) : FString());
		},
		[] { TArray<FString> Out; for (int32 N : Slants) Out.Add(N ? FString::Printf(TEXT("%dx"), N) : WWT(TEXT("automatic"))); return Out; },
		[S] { for (int32 I = 5; I > 0; --I) if (S()->Slant >= Slants[I]) return I; return 0; },
		Slope);
	Rows.Last().Reset = [Slope] { Slope(0); };
	Touch(TEXT("Vignette"), &UWWUserSettings::bVignette, true);
	Touch(TEXT("Bloom"), &UWWUserSettings::bBloom, true);
	Touch(TEXT("Distortion"), &UWWUserSettings::bDistortion, true);
	OnOffRow(TEXT("Motion blur"), &UWWUserSettings::bMotionBlur);
	Touch(TEXT("Clearer picture"), &UWWUserSettings::bClarity, false);
	Touch(TEXT("Sharpening"), &UWWUserSettings::bSharpen, false);
	Touch(TEXT("Drawing on many cores"), &UWWUserSettings::bManyCores, true);

	Head(TEXT("GAME"));
	static const TCHAR* Languages[] = { TEXT("English"), TEXT("Azərbaycanca"), TEXT("Türkçe") };
	Add(TEXT("Language"), [S] { return FString(Languages[FMath::Clamp(S()->Language, 0, 2)]); },
		[S, Saved](int32 D) { S()->Language = Wrap(S()->Language + D, 3); Saved(); });
	Add(TEXT("Voice language"), [S] { return FString(Languages[S()->SpokenIn()]); },
		[S, Saved](int32 D) { int32 To = S()->SpokenIn(); do To = Wrap(To + D, 3); while (!UWWUserSettings::Recorded(To)); S()->VoiceLanguage = To; Saved(); });
	Add(TEXT("Subtitle language"), [S] { return S()->SubtitleLanguage < 0 ? WWT(TEXT("as the game")) : FString(Languages[S()->WrittenIn()]); },
		[S, Saved](int32 D) { S()->SubtitleLanguage = Wrap(FMath::Clamp(S()->SubtitleLanguage, -1, 2) + 1 + D, 4) - 1; Saved(); });
	Add(TEXT("Field of view"), [S] { return FString::Printf(TEXT("%.0f"), S()->FieldOfView); },
		[S, Saved](int32 D) { S()->FieldOfView = FMath::Clamp(S()->FieldOfView + D * 5.f, 60.f, 120.f); Saved(); });
	OnOffRow(TEXT("Head bob"), &UWWUserSettings::bHeadBob);
	OnOffRow(TEXT("Animals attack"), &UWWUserSettings::bAnimalsAttack);
	Group(TEXT("Easier to see and to play"));
	Add(TEXT("Colour vision"), [S] { static const TCHAR* Kinds[] = { TEXT("normal"), TEXT("green is weak"), TEXT("red is weak"), TEXT("blue is weak") }; return WWT(Kinds[FMath::Clamp(S()->ColourSight, 0, 3)]); },
		[S, Saved](int32 D) { S()->ColourSight = Wrap(FMath::Clamp(S()->ColourSight, 0, 3) + D, 4); S()->Shine(); Saved(); });
	Add(TEXT("Colour correction"), [S] { return FString::Printf(TEXT("%d %%"), FMath::RoundToInt(S()->ColourHelp * 100.f)); },
		[S, Saved](int32 D) { S()->ColourHelp = FMath::Clamp(S()->ColourHelp + D * .1f, 0.f, 1.f); S()->Shine(); Saved(); });
	Add(TEXT("Size of subtitles and messages"), [S] { return FString::Printf(TEXT("%d %%"), FMath::RoundToInt(S()->Letters() * 100.f)); },
		[S, Saved](int32 D) { S()->TextSize = FMath::Clamp(S()->TextSize + D * .1f, 1.f, 1.6f); Saved(); });
	OnOffRow(TEXT("Run without holding the key"), &UWWUserSettings::bRunStays);
	Head(TEXT("SOUND"));
	auto Loudness = [&](const TCHAR* L, float UWWUserSettings::* Of)
	{
		Add(L, [S, Of] { return FString::Printf(TEXT("%d %%"), FMath::RoundToInt(S()->*Of * 100.f)); },
			[S, Saved, Of](int32 D) { S()->*Of = FMath::Clamp(S()->*Of + D * 0.1f, 0.f, 1.f); S()->Loud(); Saved(); });
	};
	Loudness(TEXT("Volume"), &UWWUserSettings::MasterVolume);
	Loudness(TEXT("Game sounds"), &UWWUserSettings::EffectVolume);
	Loudness(TEXT("Background: nature"), &UWWUserSettings::NatureVolume);
	Loudness(TEXT("Music"), &UWWUserSettings::MusicVolume);
	Loudness(TEXT("Voices: radio, friends"), &UWWUserSettings::VoiceVolume);
	Loudness(TEXT("Ali's voice"), &UWWUserSettings::SelfVolume);
	Add(TEXT("Ali talks"), [S] { static const TCHAR* Much[] = { TEXT("Off"), TEXT("only what helps"), TEXT("normal"), TEXT("much") }; return WWT(Much[FMath::Clamp(S()->SelfTalk, 0, 3)]); },
		[S, Saved](int32 D) { S()->SelfTalk = Wrap(S()->SelfTalk + D, 4); Saved(); });
	OnOffRow(TEXT("Swearing"), &UWWUserSettings::bRude);
	// Who plays together is on a page of its own (GenesisLobby.cpp); here is only how one is heard and seen.
	Head(TEXT("CO-OP"));
	Add(TEXT("Your jacket, as the friend sees it"), [S] { static const TCHAR* Names[] = { TEXT("dark grey"), TEXT("red"), TEXT("yellow"), TEXT("grey"), TEXT("brown"), TEXT("purple") }; return WWT(Names[FMath::Clamp(S()->Jacket, 0, 5)]); },
		[S, Saved](int32 D) { S()->Jacket = (FMath::Clamp(S()->Jacket, 0, 5) + (D < 0 ? 5 : 1)) % 6; Saved(); }); // seen from the next time the two come together
	Add(TEXT("Talking"), [S] { static const TCHAR* Names[] = { TEXT("while the key is held"), TEXT("microphone always open"), TEXT("Off") }; return WWT(Names[FMath::Clamp(S()->TalkMode, 0, 2)]); },
		[S, Saved](int32 D) { S()->TalkMode = Wrap(S()->TalkMode + D, 3); Saved(); });
	Add(TEXT("Your microphone"), [S] { return FString::Printf(TEXT("%d %%"), FMath::RoundToInt(S()->TalkVolume * 200)); }, [S, Saved](int32 D) { S()->TalkVolume = FMath::Clamp(S()->TalkVolume + D * .05f, .05f, 1.f); Saved(); });
	Add(TEXT("The friend's voice"), [S] { return FString::Printf(TEXT("%d %%"), FMath::RoundToInt(S()->FriendVolume * 100)); }, [S, Saved](int32 D) { S()->FriendVolume = FMath::Clamp(S()->FriendVolume + D * .05f, 0.f, 1.f); Saved(); });
	Add(TEXT("Hear yourself"), [] { return FWWTalk::Get().bTest && FWWTalk::Get().bDeaf ? WWT(TEXT("no microphone found")) : OnOff(FWWTalk::Get().bTest); }, [](int32) { FWWTalk::Get().bTest = !FWWTalk::Get().bTest; FGXCoop::Get().Watch(); });
	Rows.Last().Switch = [] { return FWWTalk::Get().bTest && !FWWTalk::Get().bDeaf; };
	// One page for the mouse and every key. A key that is in none of the lists comes under the last heading.
	Head(TEXT("CONTROLS"));
	Group(TEXT("Mouse"));
	Add(TEXT("Mouse sensitivity"), [S] { return FString::Printf(TEXT("%.0f"), S()->MouseSensitivity * 1000.f); },
		[S, Saved](int32 D)
		{
			// Finer steps at the slow end, where one of 5 was half as fast again.
			const int32 Is = FMath::RoundToInt(S()->MouseSensitivity * 1000), From = Is - (D < 0);
			S()->MouseSensitivity = FMath::Clamp(Is + D * (From < 30 ? 1 : From < 80 ? 2 : 5), 5, 300) * .001f;
			Saved();
		});
	OnOffRow(TEXT("Mouse up is down"), &UWWUserSettings::bInvertY);
	Add(TEXT("Default keys"), [] { return WWT(TEXT("press right arrow")); }, [S, Saved](int32 D) { if (D > 0) { S()->KeyBinds.Reset(); S()->KeysChanged = true; Saved(); } });
	Group(TEXT("Gamepad"));
	Add(TEXT("Turning speed of the stick"), [S] { return FString::Printf(TEXT("%.0f"), S()->PadSpeed); },
		[S, Saved](int32 D) { S()->PadSpeed = FMath::Clamp(S()->PadSpeed + D * 10.f, 40.f, 300.f); Saved(); });
	const struct FPart { const TCHAR* Title; TArray<FName> Ids; } Parts[] = {
		{ TEXT("Movement"), { "Forward", "Back", "Left", "Right", "Jump", "Run", "Crouch" } },
		{ TEXT("Tool and hand"), { "Strike", "Take", "Tool", "Lamp", "Drop", "Eat", "Radio", "Knock" } },
		{ TEXT("Building"), { "Build", "Turn", "Undo", "Copy", "Ledger" } },
		{ TEXT("Windows"), {} } };
	TSet<FName> Placed;
	for (const FPart& Part : Parts) for (FName Id : Part.Ids) Placed.Add(Id);
	for (const FPart& Part : Parts)
	{
		Group(Part.Title);
		for (const FWWKey& K : WWKeys())
		{
			if (Part.Ids.IsEmpty() ? Placed.Contains(K.Id) : !Part.Ids.Contains(K.Id)) continue;
			Add(K.Label, [Id = K.Id] { return WWKeyWait == Id ? WWT(TEXT("press a key")) : WWKeyName(WWKey(Id)); }, [Id = K.Id](int32) { WWKeyWait = Id; });
			Rows.Last().Key = K.Id;
			Rows.Last().Reset = [Id = K.Id, Key = K.Default] { WWBind(Id, Key); };
		}
		// The number keys are given to things in the building list and the pack (GenesisBuilder.h); here they are only told of, and can be emptied.
		if (Part.Ids.Contains("Build")) Add(TEXT("Quick keys 1 to 9"), [S] {
				int32 On = 0; for (const FName& K : S()->QuickKeys) On += !K.IsNone();
				return On ? FString::Printf(TEXT("%d / 9"), On) + TEXT("    ") + WWT(TEXT("left arrow empties them")) : WWT(TEXT("none yet")); },
			[S, Saved](int32 D) { if (D < 0) { S()->QuickKeys.Reset(); Saved(); } });
	}
	// Ranges: the menu draws these as a bar that the mouse drags. Set applies at once; the menu saves when the drag ends.
	auto Range = [](const TCHAR* L, TFunction<float()> G, TFunction<void(float)> P)
	{
		FWWSettingRow* Row = Rows.FindByPredicate([L](const FWWSettingRow& R) { return R.Label == L; });
		check(Row);
		Row->Get = MoveTemp(G); Row->Set = MoveTemp(P);
	};
	Range(TEXT("Resolution scale"), [S] { float N, V, Lo, Hi; S()->GetResolutionScaleInformationEx(N, V, Lo, Hi); return (V - 35.f) / 65.f; },
		[S](float F) { S()->SetResolutionScaleValueEx(FMath::RoundToFloat(35.f + 65.f * F)); S()->ApplyNonResolutionSettings(); GeometryDetail(S()); S()->Rescale(); });
	Range(TEXT("Mouse sensitivity"), [S] { return FMath::Sqrt(FMath::Max(0.f, S()->MouseSensitivity - .005f) / .295f); }, [S](float F) { S()->MouseSensitivity = FMath::RoundToFloat(5.f + 295.f * F * F) * .001f; }); // more room on the bar for the slow end
	Range(TEXT("Turning speed of the stick"), [S] { return (S()->PadSpeed - 40.f) / 260.f; }, [S](float F) { S()->PadSpeed = FMath::RoundToFloat(40.f + 260.f * F); });
	Range(TEXT("Colour correction"), [S] { return S()->ColourHelp; }, [S](float F) { S()->ColourHelp = F; S()->Shine(); });
	Range(TEXT("Size of subtitles and messages"), [S] { return (S()->Letters() - 1.f) / .6f; }, [S](float F) { S()->TextSize = 1.f + .6f * F; });
	Range(TEXT("Field of view"), [S] { return (S()->FieldOfView - 60.f) / 60.f; }, [S](float F) { S()->FieldOfView = FMath::RoundToFloat(60.f + 60.f * F); });
	const struct FBar { const TCHAR* Label; float UWWUserSettings::* Of; } Bars[] = { { TEXT("Volume"), &UWWUserSettings::MasterVolume }, { TEXT("Game sounds"), &UWWUserSettings::EffectVolume }, { TEXT("Background: nature"), &UWWUserSettings::NatureVolume },
		{ TEXT("Music"), &UWWUserSettings::MusicVolume }, { TEXT("Voices: radio, friends"), &UWWUserSettings::VoiceVolume }, { TEXT("Ali's voice"), &UWWUserSettings::SelfVolume } };
	for (const auto& Bar : Bars) Range(Bar.Label, [S, Of = Bar.Of] { return S()->*Of; }, [S, Of = Bar.Of](float F) { S()->*Of = FMath::RoundToFloat(F * 20.f) / 20.f; S()->Loud(); });
	Range(TEXT("Your microphone"), [S] { return S()->TalkVolume; }, [S](float F) { S()->TalkVolume = FMath::Max(.05f, FMath::RoundToFloat(F * 20.f) / 20.f); });
	Range(TEXT("The friend's voice"), [S] { return S()->FriendVolume; }, [S](float F) { S()->FriendVolume = FMath::RoundToFloat(F * 20.f) / 20.f; });
	Range(TEXT("Brightness"), [S] { return S()->Brightness; }, [S](float F) { S()->Brightness = FMath::RoundToFloat(F * 20.f) / 20.f; S()->Shine(); });
	Describe(Rows);
	return Rows;
}
