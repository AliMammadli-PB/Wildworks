#include "WWSettings.h"
#include "WWSound.h"
#include "ShaderCompiler.h"
#include "WWText.h"
#include "GenesisCoop.h"
#include "WWTalk.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "UObject/UObjectIterator.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "Misc/ScopeExit.h"
#include "RHIGlobals.h"
#include "DynamicRHI.h"
#include "HAL/IConsoleManager.h"
#include "Engine/GameViewportClient.h"
#include "Widgets/SWindow.h"
#include "GenericPlatform/GenericWindow.h"
#include "Misc/CoreDelegates.h"
#include "RHIStats.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

UWWUserSettings* UWWUserSettings::Get() { return CastChecked<UWWUserSettings>(GEngine->GetGameUserSettings()); }

// How many lines are really drawn. A borderless window takes the desktop's size and leaves the chosen one as it was, so a
// 4K screen passed for Full HD here: it got every pixel, half as many again besides, and no DLSS (0.9.3 b5: 26 fps on an RTX 5080).
static int32 DrawnLines(const UGameUserSettings* Settings)
{
	const int32 Chosen = Settings->GetScreenResolution().Y;
	return Chosen > 0 && Settings->GetFullscreenMode() != EWindowMode::WindowedFullscreen ? Chosen : Settings->GetDesktopResolution().Y;
}

// The screen the game stands on: how many pictures a second it shows now, and which rates it has at this size. The game may ask for another one while it is open (UseHz). Windows' own
// setting is never written: the change is a temporary one, and it is taken back when the game closes.
static int32 HzNow = 0; // 0: not asked yet
#if PLATFORM_WINDOWS
static FString HzScreen; // the screen that was changed; empty: none
static FString GameScreen()
{
	const TSharedPtr<SWindow> Window = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWindow() : nullptr;
	const HWND Handle = Window.IsValid() && Window->GetNativeWindow().IsValid() ? HWND(Window->GetNativeWindow()->GetOSWindowHandle()) : nullptr;
	MONITORINFOEXW Info = {};
	Info.cbSize = sizeof(Info);
	return ::GetMonitorInfoW(::MonitorFromWindow(Handle, MONITOR_DEFAULTTOPRIMARY), &Info) ? FString(Info.szDevice) : FString();
}
static bool ModeOf(const FString& Screen, DEVMODEW& Mode)
{
	Mode = {};
	Mode.dmSize = sizeof(Mode);
	return !Screen.IsEmpty() && ::EnumDisplaySettingsExW(*Screen, ENUM_CURRENT_SETTINGS, &Mode, 0);
}
static void GiveHzBack()
{
	if (HzScreen.IsEmpty()) return;
	::ChangeDisplaySettingsExW(*HzScreen, nullptr, nullptr, 0, nullptr); // back to what Windows itself has written down
	HzScreen.Reset(); HzNow = 0;
}
#endif
static int32 ScreenHz()
{
	if (HzNow) return HzNow;
	HzNow = 60;
#if PLATFORM_WINDOWS
	if (DEVMODEW Mode; ModeOf(GameScreen(), Mode) && Mode.dmDisplayFrequency > 1) HzNow = int32(Mode.dmDisplayFrequency); // 0 and 1 mean "the screen's own"
#endif
	return HzNow;
}
static TArray<int32> ScreenRates() // from the slowest to the fastest
{
	TArray<int32> Out;
#if PLATFORM_WINDOWS
	const FString Screen = GameScreen();
	if (DEVMODEW Now; ModeOf(Screen, Now))
	{
		DEVMODEW One = {};
		One.dmSize = sizeof(One);
		for (int32 I = 0; ::EnumDisplaySettingsExW(*Screen, I, &One, 0); ++I)
			if (One.dmPelsWidth == Now.dmPelsWidth && One.dmPelsHeight == Now.dmPelsHeight && One.dmBitsPerPel == Now.dmBitsPerPel && !(One.dmDisplayFlags & DM_INTERLACED) && One.dmDisplayFrequency >= 50) Out.AddUnique(int32(One.dmDisplayFrequency));
	}
	Out.Sort();
#endif
	return Out;
}
// Hz 0: the fastest the screen has at this size; -1: as Windows has it; else that one. Only borderless, where the game takes the whole desktop.
void UWWUserSettings::UseHz()
{
#if PLATFORM_WINDOWS
	static const bool bNever = GIsEditor || FApp::IsUnattended() || FParse::Param(FCommandLine::Get(), TEXT("RenderOffscreen")) || FParse::Param(FCommandLine::Get(), TEXT("wwnohz")); // a run nobody looks at leaves the screen alone
	if (bNever) return;
	const FString Screen = GameScreen();
	if (!HzScreen.IsEmpty() && HzScreen != Screen) GiveHzBack(); // moved to another screen
	const TArray<int32> Rates = ScreenRates();
	const int32 Want = Hz < 0 || GetFullscreenMode() != EWindowMode::WindowedFullscreen || Rates.IsEmpty() ? 0 : Rates.Contains(Hz) ? Hz : Rates.Last();
	if (!Want) { GiveHzBack(); HzNow = 0; return; }
	DEVMODEW Mode;
	if (!ModeOf(Screen, Mode)) return;
	HzNow = 0;
	if (int32(Mode.dmDisplayFrequency) == Want) return;
	const int32 Was = int32(Mode.dmDisplayFrequency);
	Mode.dmDisplayFrequency = Want;
	Mode.dmFields = DM_PELSWIDTH | DM_PELSHEIGHT | DM_BITSPERPEL | DM_DISPLAYFREQUENCY;
	const bool bCan = ::ChangeDisplaySettingsExW(*Screen, &Mode, nullptr, CDS_TEST, nullptr) == DISP_CHANGE_SUCCESSFUL && ::ChangeDisplaySettingsExW(*Screen, &Mode, nullptr, CDS_FULLSCREEN, nullptr) == DISP_CHANGE_SUCCESSFUL;
	if (bCan)
	{
		HzScreen = Screen;
		static bool bWatched = false;
		if (!bWatched) { bWatched = true; FCoreDelegates::OnPreExit.AddStatic(&GiveHzBack); }
	}
	UE_LOG(LogTemp, Display, TEXT("WW screen: %d Hz in Windows, %d asked for while the game is open, %s"), Was, Want, bCan ? TEXT("given") : TEXT("refused"));
#endif
}
// The frames to hold on such a screen, among those the menu offers. A strong card held 60 on a screen of 240 before.
static int32 HoldFor(int32 Most) { const int32 Hz = ScreenHz(); return FMath::Min(Most, Hz >= 119 ? 120 : Hz >= 85 ? 90 : 60); }
// A screen of 60 throws made-up frames away, and making them costs drawn ones: there they rest. The choice stays in the menu and the file.
static bool SlowScreen() { return ScreenHz() < 85; }
static bool HasDLSS() { return GRHIAdapterName.Contains(TEXT("RTX")) && IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")) != nullptr; }
// Made-up frames need an RTX 40 or 50; only these are given them unasked.
static bool MakesFrames() { return IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streamline.DLSSG.Enable")) && (GRHIAdapterName.Contains(TEXT("RTX 40")) || GRHIAdapterName.Contains(TEXT("RTX 50"))); }

static int32 PresetLevel(const UGameUserSettings* S);

static void GeometryDetail(const UWWUserSettings* Settings)
{
	const auto Drawn = [&](int32 Quality) { return Settings->Eased < 0 ? Quality : FMath::Min(Quality, Settings->Eased); };
	const int32 Textures = Drawn(Settings->GetTextureQuality());
	// Always on: Electric Dreams is built for Nanite, and without it the fallback meshes cost 280 ms a frame on an RTX 5080.
	if (auto* Nanite = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Nanite")))
		Nanite->Set(1, ECVF_SetByGameSetting);
	// The scalability groups give textures 400 to 1000 MB, and this map then shows blurred rock that sharpens late.
	if (auto* Pool = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streaming.PoolSize")))
		Pool->Set(Textures >= 3 ? 6000 : Textures == 2 ? 3000 : 1500, ECVF_SetByGameSetting);
	// Temporal super resolution costs about 11 ms a frame on an RTX 3050 even at its lowest quality (measured with
	// -wwgpu); below High the plain temporal anti-aliasing upscaler does the job for about a tenth of that.
	if (auto* Method = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod")))
		Method->Set(Drawn(Settings->GetAntiAliasingQuality()) >= 2 ? 4 : 2, ECVF_SetByGameSetting);
	// This Nanite variable is not a scalability ini key in UE 5.9.
	if (auto* Pixels = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Nanite.MaxPixelsPerEdge")))
	{
		const float Detail[] = { 4.f, 2.5f, 1.5f, 1.f };
		Pixels->Set(Detail[FMath::Clamp(Drawn(Settings->GetViewDistanceQuality()), 0, 3)], ECVF_SetByGameSetting);
	}
}

// Adaptive resolution, called about twice a second with the smoothed frame rate. The engine's own dynamic resolution
// does not run on Vulkan, so this moves the render scale itself: down 5 % when under the target, back up when well over.
// ponytail: steps on a timer, no GPU-time prediction; switch to r.DynamicRes if the Vulkan RHI ever supports it.
void UWWUserSettings::Lean(bool bOn)
{
	bLean = bOn;
	const int32 Mine = Eased < 0 ? GetGlobalIlluminationQuality() : FMath::Min(GetGlobalIlluminationQuality(), Eased), Want = bOn ? FMath::Min(Mine, 2) : Mine;
	if (auto* Light = IConsoleManager::Get().FindConsoleVariable(TEXT("sg.GlobalIlluminationQuality")); Light && Light->GetInt() != Want) Light->SetWithCurrentPriority(Want);
}
void UWWUserSettings::SaveSettings()
{
	const bool bWas = bLean;
	const int32 Held = Eased;
	if (Held >= 0) Ease(-1);
	if (bWas) Lean(false);
	Super::SaveSettings();
	if (Held >= 0) Ease(Held);
	if (bWas) Lean(true);
}
void UWWUserSettings::Ease(int32 To)
{
	using FQuality = int32 (UGameUserSettings::*)() const;
	static const TPair<const TCHAR*, FQuality> Groups[] = {
		{ TEXT("sg.ViewDistanceQuality"), &UGameUserSettings::GetViewDistanceQuality }, { TEXT("sg.ShadowQuality"), &UGameUserSettings::GetShadowQuality },
		{ TEXT("sg.GlobalIlluminationQuality"), &UGameUserSettings::GetGlobalIlluminationQuality }, { TEXT("sg.ReflectionQuality"), &UGameUserSettings::GetReflectionQuality },
		{ TEXT("sg.AntiAliasingQuality"), &UGameUserSettings::GetAntiAliasingQuality }, { TEXT("sg.TextureQuality"), &UGameUserSettings::GetTextureQuality },
		{ TEXT("sg.EffectsQuality"), &UGameUserSettings::GetVisualEffectQuality }, { TEXT("sg.PostProcessQuality"), &UGameUserSettings::GetPostProcessingQuality },
		{ TEXT("sg.FoliageQuality"), &UGameUserSettings::GetFoliageQuality }, { TEXT("sg.ShadingQuality"), &UGameUserSettings::GetShadingQuality } };
	Eased = To;
	for (const auto& Group : Groups)
		if (auto* Var = IConsoleManager::Get().FindConsoleVariable(Group.Key))
		{
			const int32 Mine = (this->*Group.Value)(), Want = To < 0 ? Mine : FMath::Min(Mine, To);
			if (Var->GetInt() != Want) Var->SetWithCurrentPriority(Want);
		}
	GeometryDetail(this);
}
void UWWUserSettings::Chose()
{
	Measured = -1; Roomy = Stood = 0; Patience = 40; bRose = false;
	Starved = -20; // ten seconds before slowness counts against it
	if (Eased >= 0) Ease(-1);
}
// The last thing to give way. bMore: there are still pixels to give back first; bFull: none are being given back now. True when the picture has just been made simpler.
bool UWWUserSettings::Strain(float FPS, float Could, bool bMore, bool bFull)
{
	++Stood;
	const bool bLimited = GetFrameRateLimit() > 0.f && FPS > GetFrameRateLimit() * .9f; // the player's own limit is not slowness
	Starved = Starved < 0 ? Starved + 1 : !bMore && !bLimited && FPS < FMath::Min(AdaptiveFPS * .7f, 40.f) ? Starved + 1 : 0;
	const int32 Mine = FMath::Max3(GetShadowQuality(), GetGlobalIlluminationQuality(), GetViewDistanceQuality()), Level = Eased < 0 ? Mine : FMath::Min(Mine, Eased);
	if (Starved >= (FPS < 12.f ? 3 : 6) && Level > 0)
	{
		if (bRose && Stood < 240) Patience = FMath::Min(Patience * 2, 1200); // it went up and could not stay there: the next try comes later
		Ease(FPS < 12.f && Level > 2 ? 2 : Level - 1);
		Starved = Roomy = Stood = 0; bRose = false;
		UE_LOG(LogTemp, Display, TEXT("WW adaptive: %.0f fps under the %d target, drawn at preset %d for now, %d is chosen"), FPS, AdaptiveFPS, Eased, Mine);
		return true;
	}
	if (Eased < 0) return false;
	// Up again: with half as many frames to spare after twenty seconds, with just enough after a minute.
	Roomy = bFull && (bLimited || FPS > FMath::Min(AdaptiveFPS * .9f, 50.f)) && Could > FMath::Min(AdaptiveFPS, 60) * .97f ? Roomy + (Could > FMath::Min(AdaptiveFPS, 60) * 1.5f ? 3 : 1) : 0; // 60 is room enough, also where 120 are asked for
	if (Roomy >= Patience * 3)
	{
		Ease(Eased + 1 >= Mine ? -1 : Eased + 1);
		Roomy = Stood = 0; bRose = true;
		UE_LOG(LogTemp, Display, TEXT("WW adaptive: %.0f fps, room again, drawn at preset %d, %d is chosen"), FPS, Eased < 0 ? Mine : Eased, Mine);
	}
	if (Eased != Measured && (Eased < 0 ? Measured >= 0 : Stood >= 600)) { Measured = Eased; SaveSettings(); } // five minutes are no passing slowness
	return false;
}
// Once a minute: what the game really ran at, and how it was drawn. Without it the log of an hour's play told the first five seconds.
void UWWUserSettings::Tally()
{
	static double Was = 0, Since = 0;
	static TArray<float> Took;
	const double Now = FPlatformTime::Seconds();
	if (Was > 0 && Now - Was < 5) Took.Add(float((Now - Was) * 1000)); else { Took.Reset(); Since = Now; } // the first frame, or back from the title
	Was = Now;
	if (Now - Since < 60 || Took.Num() < 100) return;
	Took.Sort();
	const int32 Slow = Took.Num() / 100;
	double All = 0, Worst = 0;
	for (int32 I = 0; I < Took.Num(); ++I) { All += Took[I]; if (I >= Took.Num() - Slow) Worst += Took[I]; }
	UE_LOG(LogTemp, Display, TEXT("WW minute: %.0f fps, 1%% low %.0f, longest %.0f ms, card %.1f ms now, %.0f %% of %d lines, preset %d, DLSS %d, made-up frames %d, holds %d, screen %d Hz"),
		1000 * Took.Num() / All, 1000 * Slow / Worst, Took.Last(), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), AdaptiveScale, DrawnLines(this), Eased < 0 ? PresetLevel(this) : Eased, DLSS, SlowScreen() ? 0 : FrameGen, AdaptiveFPS, ScreenHz());
	Took.Reset(); Since = Now;
}
void UWWUserSettings::Adapt(float FPS)
{
	auto* SP = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));
	if (!SP) return;
	float N, Mine, Lo, Hi; GetResolutionScaleInformationEx(N, Mine, Lo, Hi);
	Mine *= FMath::Clamp(Fine, 100, 200) / 100.f; // the upscaler gathers up to twice the screen's width and height
	if (auto* Gen = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streamline.DLSSG.Enable")))
	{
		const int32 Frames = SlowScreen() ? 0 : FMath::Clamp(FrameGen, 0, 3);
		if (Gen->GetInt() != (Frames > 0)) Gen->Set(Frames > 0 ? 1 : 0, ECVF_SetByGameSetting);
		if (auto* Count = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streamline.DLSSG.FramesToGenerate")); Count && Frames) Count->Set(Frames, ECVF_SetByGameSetting);
		if (auto* Reflex = IConsoleManager::Get().FindConsoleVariable(TEXT("t.Streamline.Reflex.Enable")); Reflex && Frames) Reflex->Set(1, ECVF_SetByGameSetting); // made-up frames add delay; Reflex takes it back
	}
	// DLSS draws fewer pixels and rebuilds the rest, so it owns the render scale; the adaptive steps below stand down. With a frame rate to hold,
	// it takes first a step of the thrown back light, then goes from the player's own mode to the next one down where the card falls behind (thick wood on a 4K screen), and back where there is room.
	if (auto* Enable = IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")))
	{
		static const float Scale[] = { 0, 100, 66.7f, 58, 50 };
		const int32 Mode = FMath::Clamp(DLSS, 0, 4);
		if (Enable->GetInt() != (Mode > 0)) Enable->Set(Mode > 0 ? 1 : 0, ECVF_SetByGameSetting);
		if (Mode)
		{
			static int32 Down = 0, Chosen = 0, Late = 0, Room = 0;
			if (Chosen != Mode || AdaptiveFPS <= 0) { Chosen = Mode; Down = Late = Room = 0; if (bLean) Lean(false); }
			if (AdaptiveFPS > 0 && !(GShaderCompilingManager && GShaderCompilingManager->IsCompiling()))
			{
				const int32 Lowest = FMath::Max(Mode, DrawnLines(this) > 1440 ? 4 : 3); // half the pixels' width is enough only on a 4K screen
				const float Took = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), Able = Took > .5f ? FMath::Max(FPS, 1000.f / Took) : FPS;
				// How much longer a frame would take one mode up: six tenths of its time go with the number of pixels.
				const float Dearer = Down ? 1 + .6f * (FMath::Square(Scale[Mode + Down - 1] / Scale[Mode + Down]) - 1) : 1.1f;
				const bool bLight = !bLean && GetGlobalIlluminationQuality() > 2;
				Late = Able < AdaptiveFPS * .97f ? Late + 1 : 0; // at .94 a thick wood stayed at 56 of 60 for good
				Room = (Down || bLean) && Able > AdaptiveFPS * 1.1f * Dearer ? Room + 1 : 0;
				if (Late >= 4 && (bLight || Mode + Down < Lowest))
				{
					if (bLight) { Lean(true); UE_LOG(LogTemp, Display, TEXT("WW DLSS: the light a step coarser, %.0f fps, %d to hold"), FPS, AdaptiveFPS); }
					else Down++;
					Late = Room = 0;
				}
				else if (Room >= 12)
				{
					if (Down) Down--;
					else { Lean(false); UE_LOG(LogTemp, Display, TEXT("WW DLSS: the light as chosen, %.0f fps, %d to hold"), FPS, AdaptiveFPS); }
					Late = Room = 0;
				}
				else if (bLean) Lean(true); // the menu may have set it anew
				Strain(FPS, Able, Able < AdaptiveFPS * .97f && (bLight || Mode + Down < Lowest), !Down && !bLean);
			}
			else if (AdaptiveFPS <= 0 && Eased >= 0) Ease(-1);
			if (const float Share = Scale[Mode + Down]; AdaptiveScale != Share)
			{
				SP->Set(AdaptiveScale = Share, ECVF_SetByGameSetting);
				UE_LOG(LogTemp, Display, TEXT("WW DLSS: %.0f %% of the screen's width, %.0f fps, %d to hold"), Share, FPS, AdaptiveFPS);
			}
			return;
		}
	}
	if (bLean) Lean(false);
	if (AdaptiveFPS <= 0 && Eased >= 0) Ease(-1);
	if (AdaptiveFPS <= 0) { if (AdaptiveScale != Mine) SP->Set(AdaptiveScale = Mine, ECVF_SetByGameSetting); return; }
	if (!AdaptiveScale) AdaptiveScale = Mine;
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
	S->SetOverallScalabilityLevel(3);
	S->SetResolutionScaleValueEx(100.f);
	const int32 High = DrawnLines(S);
	S->Fine = !StrongCard() || High > 1440 ? 100 : High > 1080 ? 125 : 150;
	// DLSS draws fewer pixels and this mode wants them all: only its native mode (DLAA) goes with it, and not over 100 %.
	S->DLSS = S->Fine == 100 && IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")) ? 1 : 0;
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
	FTextureMemoryStats Card;
	RHIGetTextureMemoryStats(Card);
	const double Room = Card.DedicatedVideoMemory > 0 ? double(Card.DedicatedVideoMemory) / (1024. * 1024 * 1024) : 8.; // GB; a card that does not say is taken for a middling one
	F.Level = Room >= 7.5 ? 2 : Room >= 5 ? 1 : 0;
	if (FPlatformMisc::NumberOfCores() < 6) F.Level = FMath::Min(F.Level, 1);
	F.DLSS = HasDLSS() ? F.Level > 0 ? 2 : 3 : 0;
	F.Hold = F.Level > 0 ? HoldFor(60) : 45;
	return F;
}
static void AutoPreset(UWWUserSettings* S)
{
	const FFit F = FitOf(S);
	if (F.Level == 0) LightPreset(S);
	else { S->SetOverallScalabilityLevel(F.Level); S->SetResolutionScaleValueEx(100.f); }
	S->Fine = 100;
	S->DLSS = F.DLSS; S->AdaptiveFPS = F.Hold; S->FrameGen = F.FrameGen;
}

static void PerformancePreset(UWWUserSettings* S)
{
	S->Fine = 100;
	S->SetOverallScalabilityLevel(1);
	S->SetTextureQuality(2);
	S->SetResolutionScaleValueEx(67.f);
	if (!StrongCard()) return;
	// As many frames as the screen can show: DLSS Balanced, and one made-up frame per drawn one where the card can.
	if (HasDLSS()) S->DLSS = 3;
	if (MakesFrames()) S->FrameGen = 1;
	S->AdaptiveFPS = HoldFor(120);
}

// For a weak card: no bounced light and plain shadows, but the grass stays, or the forest floor would be bare.
static void LightPreset(UWWUserSettings* S)
{
	S->Fine = 100;
	S->SetOverallScalabilityLevel(0);
	S->SetTextureQuality(1);
	S->SetFoliageQuality(1);
	S->SetResolutionScaleValueEx(67.f);
}

static int32 PresetLevel(const UGameUserSettings* S);

void UWWUserSettings::Startup()
{
	// A change of the grass's density makes the engine sow it all anew at once, round every camera; while the map loads there is none,
	// and then it sowed the whole island: 14 million tufts, a stop of over a second and a third of the frames in the wood.
	auto* Grass = IConsoleManager::Get().FindConsoleVariable(TEXT("grass.Enable"));
	const int32 GrassWas = Grass ? Grass->GetInt() : 1;
	if (Grass) Grass->Set(0, ECVF_SetByCode);
	ON_SCOPE_EXIT { if (Grass) Grass->Set(GrassWas, ECVF_SetByCode); };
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
			UE_LOG(LogTemp, Display, TEXT("WW picture: Cinematic with all the pixels was changed once to High, DLSS %d, made-up frames %d"), DLSS, FrameGen);
		}
		SaveSettings();
	}
	UE_LOG(LogTemp, Display, TEXT("WW picture: preset %d, drawn at %d %% of %d lines, holds %d fps, screen %d Hz, VSync %d, limit %.0f"), PresetLevel(this), Fine, DrawnLines(this), AdaptiveFPS, ScreenHz(), IsVSyncEnabled() ? 1 : 0, GetFrameRateLimit());
	UE_LOG(LogTemp, Display, TEXT("WW picture: %s, DLSS %s, set to %d, frame generation %s, set to %d"), *GRHIAdapterName, IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")) ? TEXT("here") : TEXT("not installed"), DLSS,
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
	Ease(AdaptiveFPS > 0 ? Measured : -1);
	Loud();
}

// A loop that hums on by itself with the loudness it was begun with: it is marked, so that the player's own measure reaches it too.
void WWLoop(UAudioComponent* Hum)
{
	if (!Hum) return;
	Hum->ComponentTags.AddUnique("WWFx");
	Hum->SetVolumeMultiplier(Hum->VolumeMultiplier * FMath::Max(.01f, WWFx));
}
void UWWUserSettings::Shine() { if (GEngine) GEngine->DisplayGamma = 2.2f * FMath::Pow(2.f, FMath::Clamp(Brightness, 0.f, 1.f) - .5f); }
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
bool WWBind(FName Id, const FKey& Key)
{
	// The menus themselves stand on these, so no action can take them.
	static const FKey Kept[] = { EKeys::Escape, EKeys::F10, EKeys::Enter, EKeys::Up, EKeys::Down, EKeys::Left, EKeys::Right, EKeys::RightMouseButton, EKeys::MiddleMouseButton, EKeys::MouseScrollUp, EKeys::MouseScrollDown,
		EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight };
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
	if (Line.Len() < 2 || UWWUserSettings::Get()->KeyBinds.IsEmpty()) return Line;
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
		Out += Row ? WWKeyName(WWKey(Row->Id)) : Word;
		I = End;
	}
	return Out;
}

static int32 Wrap(int32 V, int32 N) { return ((V % N) + N) % N; }
static FString OnOff(bool b) { return WWT(b ? TEXT("On") : TEXT("Off")); }

// What every row does and asks of the computer, how it goes back to its first value, and when it has no say.
static void Describe(TArray<FWWSettingRow>& Rows)
{
	struct FNote { const TCHAR* Label; const TCHAR* About; int32 Card, Memory, Cpu; };
	static const FNote Notes[] = {
		{ TEXT("Window mode"), TEXT("Fullscreen gives the game the whole screen. Borderless looks the same and lets you change windows at once."), 0, 0, 0 },
		{ TEXT("Resolution"), TEXT("How many pixels the picture has. Your screen's own size is the sharpest."), 5, 2, 0 },
		{ TEXT("Refresh rate"), TEXT("How many pictures a second your screen shows. It counts only while the game is open; Windows keeps its own."), 0, 0, 0 },
		{ TEXT("Resolution scale"), TEXT("Draws the world with fewer pixels and stretches it. The menus and letters stay sharp."), 5, 1, 0 },
		{ TEXT("Extra sharpness"), TEXT("Draws more pixels than the screen has, so that far leaves and needles stay clean. For strong cards only."), 5, 3, 0 },
		{ TEXT("FPS limit"), TEXT("The game never draws more frames than this. A lower number keeps the computer cooler and quieter."), 0, 0, 0 },
		{ TEXT("VSync (lock to monitor Hz)"), TEXT("Shows a frame only when the screen is ready for it, so the picture never tears. The mouse may feel a little later."), 0, 0, 0 },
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
		{ TEXT("Motion blur"), TEXT("Smears the picture a little when you turn fast."), 1, 0, 0 },
		{ TEXT("Language"), TEXT("The language of the menus and of every other text in the game."), 0, 0, 0 },
		{ TEXT("Voice language"), TEXT("The language Ali, his friends and the radio speak."), 0, 0, 0 },
		{ TEXT("Subtitle language"), TEXT("The language of the words below while somebody speaks. It need not be that of the voices."), 0, 0, 0 },
		{ TEXT("Field of view"), TEXT("How wide you see. A wide view helps against dizziness, but things look farther away."), 2, 0, 1 },
		{ TEXT("Head bob"), TEXT("The view sways with your steps. Turn it off if it makes you dizzy."), 0, 0, 0 },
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
	Mute(TEXT("Resolution"), [S]() -> const TCHAR* { return S()->GetFullscreenMode() == EWindowMode::WindowedFullscreen ? TEXT("Borderless always has the screen's own size. Choose fullscreen or windowed to change it.") : nullptr; });
	Mute(TEXT("Refresh rate"), [S]() -> const TCHAR* { return S()->GetFullscreenMode() != EWindowMode::WindowedFullscreen ? TEXT("The game can choose it only in the borderless window mode.") : nullptr; });
	Mute(TEXT("Resolution scale"), [S, Has]() -> const TCHAR* { return S()->DLSS && Has(TEXT("r.NGX.DLSS.Enable")) ? TEXT("DLSS sets it now. Turn DLSS off to set it yourself.") : nullptr; });
	Mute(TEXT("DLSS"), [Has]() -> const TCHAR* { return Has(TEXT("r.NGX.DLSS.Enable")) ? nullptr : TEXT("It needs an NVIDIA RTX card and its driver."); });
	Mute(TEXT("Frame generation"), [Has]() -> const TCHAR* { return !Has(TEXT("r.Streamline.DLSSG.Enable")) ? TEXT("It needs an NVIDIA RTX card and its driver.") : SlowScreen() ? TEXT("The screen shows only about 60 pictures a second now, so more could not be seen. Choose a higher refresh rate above, if the screen has one.") : nullptr; });
	Mute(TEXT("Voice language"), []() -> const TCHAR* { return UWWUserSettings::Recorded(0) || UWWUserSettings::Recorded(2) ? nullptr : TEXT("Only Azerbaijani has been recorded so far."); });
	Mute(TEXT("Motion blur"), [S]() -> const TCHAR* { return S()->GetPostProcessingQuality() < 1 ? TEXT("Post-processing at low leaves it out.") : nullptr; });
	Row(TEXT("Window mode"))->bAsk = Row(TEXT("Resolution"))->bAsk = true;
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
	auto Video = [S] { S()->Chose(); S()->ApplySettings(false); GeometryDetail(S()); };       // applies and saves
	auto Saved = [S] { S()->SaveSettings(); };

	auto Group = [](const TCHAR* L) { Rows.Add({ L, nullptr, nullptr }); Rows.Last().bGroup = true; };
	auto OnOffRow = [&](const TCHAR* L, bool UWWUserSettings::* Of)
	{
		Add(L, [S, Of] { return OnOff(S()->*Of); }, [S, Saved, Of](int32) { S()->*Of = !(S()->*Of); Saved(); });
		Rows.Last().Switch = [S, Of] { return S()->*Of; };
	};

	Head(TEXT("DISPLAY"));
	Add(TEXT("Window mode"),
		[S] { const EWindowMode::Type M = S()->GetFullscreenMode(); return WWT(M == EWindowMode::Fullscreen ? TEXT("Fullscreen") : M == EWindowMode::WindowedFullscreen ? TEXT("Borderless") : TEXT("Windowed")); },
		[S, Video](int32 D) { S()->SetFullscreenMode(EWindowMode::Type(Wrap(int32(S()->GetFullscreenMode()) + D, 3))); Video(); S()->UseHz(); });
	Add(TEXT("Resolution"),
		[S] { const FIntPoint R = S()->GetScreenResolution(); return FString::Printf(TEXT("%d x %d"), R.X, R.Y); },
		[S, Video](int32 D)
		{
			TArray<FIntPoint> List;
			if (!UKismetSystemLibrary::GetSupportedFullscreenResolutions(List) || List.IsEmpty())
				List = { {1280, 720}, {1366, 768}, {1600, 900}, {1920, 1080}, {2560, 1440}, {3840, 2160} };
			const FIntPoint Now = S()->GetScreenResolution();
			int32 At = 0; // the listed mode closest to the current one
			for (int32 i = 1; i < List.Num(); ++i)
				if ((List[i] - Now).SizeSquared() < (List[At] - Now).SizeSquared()) At = i;
			S()->SetScreenResolution(List[Wrap(At + D, List.Num())]);
			Video();
		});
	// By itself the fastest the screen has. The frames that are held go along, where they still stand as the game chose them.
	Add(TEXT("Refresh rate"),
		[S] { const TCHAR* How = S()->Hz == 0 ? TEXT("automatic") : S()->Hz < 0 ? TEXT("as in Windows") : nullptr; return How ? FString::Printf(TEXT("%s, %d Hz"), *WWT(How), ScreenHz()) : FString::Printf(TEXT("%d Hz"), S()->Hz); },
		[S, Saved](int32 D)
		{
			TArray<int32> Steps = ScreenRates();
			Steps.Insert(-1, 0); Steps.Insert(0, 0); // automatic, as in Windows, and then each rate
			const bool bFitted = ModeNow(S()) == 0;
			S()->Hz = Steps[Wrap(FMath::Max(0, Steps.Find(S()->Hz)) + D, Steps.Num())];
			S()->UseHz();
			if (bFitted) S()->AdaptiveFPS = FitOf(S()).Hold;
			S()->Adapt(1000); Saved();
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
			static const int32 Steps[] = { 30, 45, 60, 75, 90, 100, 120, 144, 165, 180, 240, 360, 0 }; // 0 = unlimited
			const int32 Now = FMath::RoundToInt(S()->GetFrameRateLimit());
			int32 At = UE_ARRAY_COUNT(Steps) - 1;
			for (int32 i = 0; i < UE_ARRAY_COUNT(Steps); ++i) if (Steps[i] == Now) At = i;
			S()->SetFrameRateLimit(Steps[Wrap(At + D, UE_ARRAY_COUNT(Steps))]);
			Video();
		});
	Add(TEXT("VSync (lock to monitor Hz)"), [S] { return OnOff(S()->IsVSyncEnabled()); }, [S, Video](int32) { S()->SetVSyncEnabled(!S()->IsVSyncEnabled()); Video(); });
	Rows.Last().Switch = [S] { return S()->IsVSyncEnabled(); };
	OnOffRow(TEXT("Show FPS"), &UWWUserSettings::bShowFPS);
	Add(TEXT("Brightness"), [S] { return FString::Printf(TEXT("%d"), FMath::RoundToInt(S()->Brightness * 100.f)); },
		[S, Saved](int32 D) { S()->Brightness = FMath::Clamp(S()->Brightness + D * .05f, 0.f, 1.f); S()->Shine(); Saved(); });

	Add(TEXT("DLSS"),
		[S] { static const TCHAR* Names[] = { TEXT("Off"), TEXT("DLAA (native)"), TEXT("Quality"), TEXT("Balanced"), TEXT("Performance") };
			return IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")) ? WWT(Names[FMath::Clamp(S()->DLSS, 0, 4)]) : WWT(TEXT("not installed")); },
		[S, Saved](int32 D) { S()->DLSS = Wrap(S()->DLSS + D, 5); if (S()->DLSS) S()->Fine = 100; S()->Adapt(1000); Saved(); });

	Add(TEXT("Frame generation"),
		[S] { return !IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streamline.DLSSG.Enable")) ? WWT(TEXT("not installed")) : S()->FrameGen ? FString::Printf(TEXT("x%d"), S()->FrameGen + 1) : OnOff(false); },
		[S, Saved](int32 D) { S()->FrameGen = Wrap(S()->FrameGen + D, 4); S()->Adapt(1000); Saved(); });

	Add(TEXT("Adaptive resolution"),
		[S] { return S()->AdaptiveFPS ? FString::Printf(TEXT("%d fps"), S()->AdaptiveFPS) : OnOff(false); },
		[S, Saved](int32 D) { static const int32 Steps[] = { 0, 30, 45, 60, 90, 120 }; int32 At = 0; for (int32 i = 0; i < 6; ++i) if (Steps[i] == S()->AdaptiveFPS) At = i; S()->AdaptiveFPS = Steps[Wrap(At + D, 6)]; S()->Adapt(1000); Saved(); });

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
	OnOffRow(TEXT("Motion blur"), &UWWUserSettings::bMotionBlur);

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
	Add(TEXT("Your jacket, as the friend sees it"), [S] { static const TCHAR* Names[] = { TEXT("green"), TEXT("red"), TEXT("yellow"), TEXT("grey"), TEXT("brown"), TEXT("purple") }; return WWT(Names[FMath::Clamp(S()->Jacket, 0, 5)]); },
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
		[S, Saved](int32 D) { S()->MouseSensitivity = FMath::Clamp(S()->MouseSensitivity + D * 0.005f, 0.01f, 0.3f); Saved(); });
	OnOffRow(TEXT("Mouse up is down"), &UWWUserSettings::bInvertY);
	Add(TEXT("Default keys"), [] { return WWT(TEXT("press right arrow")); }, [S, Saved](int32 D) { if (D > 0) { S()->KeyBinds.Reset(); S()->KeysChanged = true; Saved(); } });
	const struct FPart { const TCHAR* Title; TArray<FName> Ids; } Parts[] = {
		{ TEXT("Movement"), { "Forward", "Back", "Left", "Right", "Jump", "Run", "Crouch" } },
		{ TEXT("Tool and hand"), { "Strike", "Take", "Tool", "Lamp", "Drop", "Eat" } },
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
	}
	// Ranges: the menu draws these as a bar that the mouse drags. Set applies at once; the menu saves when the drag ends.
	auto Range = [](const TCHAR* L, TFunction<float()> G, TFunction<void(float)> P)
	{
		FWWSettingRow* Row = Rows.FindByPredicate([L](const FWWSettingRow& R) { return R.Label == L; });
		check(Row);
		Row->Get = MoveTemp(G); Row->Set = MoveTemp(P);
	};
	Range(TEXT("Resolution scale"), [S] { float N, V, Lo, Hi; S()->GetResolutionScaleInformationEx(N, V, Lo, Hi); return (V - 35.f) / 65.f; },
		[S](float F) { S()->SetResolutionScaleValueEx(FMath::RoundToFloat(35.f + 65.f * F)); S()->ApplyNonResolutionSettings(); });
	Range(TEXT("Mouse sensitivity"), [S] { return (S()->MouseSensitivity - 0.01f) / 0.29f; }, [S](float F) { S()->MouseSensitivity = 0.01f + 0.29f * F; });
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
