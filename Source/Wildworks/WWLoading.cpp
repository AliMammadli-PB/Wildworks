#include "WWLoading.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GenericPlatform/GenericWindow.h"
#include "HAL/IConsoleManager.h"
#include "HAL/Runnable.h"
#include "HAL/RunnableThread.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/CoreDelegates.h"
#include "Templates/UnrealTemplate.h"
#include "Widgets/SWindow.h"
#include <atomic>
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

namespace WWLoading
{
static bool bShown = false;

#if PLATFORM_WINDOWS
// ---- the answer to Windows
// A window that has not looked for its messages for five seconds counts as hung. What the engine does while it waits (for shaders, for the card) is not such a look: it lets in only what others send
// (FWindowsPlatformMisc::PumpMessagesOutsideMainLoop), and for Windows the game was dead in every long wait, tried in a small program. So the light sends the game a word, and hearing it the game
// looks: for a message that means nothing, so that every click and key stays for the next frame.
static std::atomic<bool> bAsked{ false };
static UINT Ask()
{
	static const UINT Its = ::RegisterWindowMessageW(L"WildworksLives");
	return Its;
}
static void Look()
{
	TGuardValue<bool> Outside(GPumpingMessagesOutsideOfMainLoop, true); // the engine keeps what comes in here for later
	MSG Msg;
	::PeekMessageW(&Msg, nullptr, WM_NULL, WM_NULL, PM_NOREMOVE);
}
static LRESULT CALLBACK Hears(int Code, WPARAM W, LPARAM L)
{
	if (Code == HC_ACTION && reinterpret_cast<const CWPSTRUCT*>(L)->message == Ask())
	{
		bAsked = false;
		if (GPumpingMessagesOutsideOfMainLoop) Look(); // in a frame as any other the game looks by itself
	}
	return ::CallNextHookEx(nullptr, Code, W, L);
}
static void Listen(bool bNow) // the game thread, whose window it is
{
	static HHOOK Ear = nullptr;
	if (bNow && !Ear) Ear = ::SetWindowsHookExW(WH_CALLWNDPROC, &Hears, nullptr, ::GetCurrentThreadId());
	else if (!bNow && Ear) { ::UnhookWindowsHookEx(Ear); Ear = nullptr; }
	else return;
	bAsked = false;
}

// ---- the light on the bar
// A window as large as the light alone, over the game's and under whatever lies in front of that. It takes no click, no key and no place in the task bar, and belongs to nobody: owned by the game's
// window it would have to wait for the very thread it is there to hide. Its place is the bar of UGenesisSession::DrawLoading and of Wildworks.cpp, on their sheet 1080 high.
class FLight : public FRunnable
{
public:
	std::atomic<bool> bOn{ false }, bEnds{ false };
	std::atomic<HWND> Game{ nullptr };
	std::atomic<double> From{ 0 }; // seconds; not before
	FEvent* Wake = FPlatformProcess::GetSynchEventFromPool(false);

	virtual uint32 Run() override
	{
		while (!bEnds)
		{
			if (!bOn) { Gone(); Wake->Wait(); continue; } // no window without a loop for its messages: others would wait for an answer
			MSG Msg;
			while (::PeekMessageW(&Msg, nullptr, 0, 0, PM_REMOVE)) ::DispatchMessageW(&Msg);
			if (const double Now = FPlatformTime::Seconds(); Now - Asked > .4 && Game.load())
			{
				Asked = Now;
				if (!bAsked.exchange(true)) ::SendNotifyMessageW(Game, Ask(), 0, 0); // does not wait for the answer; never a second one before it
			}
			Step(Game);
			FPlatformProcess::Sleep(.008f);
		}
		Gone();
		return 0;
	}
	/** One row of dots is a line through the light: Along from -1 to 1. Off: from the middle of the bar, in dots; Bar: half as thick as the bar; Soft: how far it shines beyond. */
	static uint32 Dot(float Along, float Off, float Bar, float Soft)
	{
		const float Long = FMath::Square(1 - Along * Along);
		const float Core = FMath::Clamp(Bar - FMath::Abs(Off) + .5f, 0.f, 1.f), Halo = .42f * FMath::Exp(-FMath::Square(Off / Soft));
		const float A = Long * FMath::Max(Core * .95f, Halo), White = Core * Long * Long;
		const auto Part = [&](float Copper, float Bright) { return uint32(FMath::RoundToInt(A * FMath::Lerp(Copper, Bright, White))); }; // times its own cover, as Windows wants it
		return uint32(FMath::RoundToInt(A * 255)) << 24 | Part(242, 255) << 16 | Part(138, 236) << 8 | Part(60, 205);
	}

private:
	HWND Own = nullptr;
	HDC Sheet = nullptr;
	HBITMAP Picture = nullptr;
	HGDIOBJ Before = nullptr;
	int32 Wide = 0, High = 0;
	bool bSeen = false;
	double Asked = 0;

	void Wipe()
	{
		if (Sheet && Before) ::SelectObject(Sheet, Before);
		if (Picture) ::DeleteObject(Picture);
		if (Sheet) ::DeleteDC(Sheet);
		Sheet = nullptr; Picture = nullptr; Before = nullptr; Wide = High = 0;
	}
	void Gone()
	{
		if (Own) ::DestroyWindow(Own);
		Own = nullptr; bSeen = false;
		Wipe();
	}
	void Hide() { if (bSeen) ::ShowWindow(Own, SW_HIDE); bSeen = false; }
	bool Paint(int32 W, int32 H, float K)
	{
		if (W == Wide && H == High) return true;
		Wipe();
		BITMAPINFO About = {};
		About.bmiHeader.biSize = sizeof(About.bmiHeader);
		About.bmiHeader.biWidth = W; About.bmiHeader.biHeight = -H;
		About.bmiHeader.biPlanes = 1; About.bmiHeader.biBitCount = 32; About.bmiHeader.biCompression = BI_RGB;
		void* Dots = nullptr;
		Sheet = ::CreateCompatibleDC(nullptr);
		Picture = Sheet ? ::CreateDIBSection(Sheet, &About, DIB_RGB_COLORS, &Dots, nullptr, 0) : nullptr;
		if (!Picture || !Dots) { Wipe(); return false; }
		Before = ::SelectObject(Sheet, Picture);
		for (int32 Y = 0; Y < H; Y++) for (int32 X = 0; X < W; X++)
			static_cast<uint32*>(Dots)[Y * W + X] = Dot((X + .5f) / W * 2 - 1, Y + .5f - H * .5f, 2 * K, 5.5f * K);
		Wide = W; High = H;
		return true;
	}
	void Step(HWND On)
	{
		RECT Area = {};
		POINT Corner = { 0, 0 };
		const double Now = FPlatformTime::Seconds();
		if (!On || Now < From || !::IsWindowVisible(On) || ::IsIconic(On) || !::GetClientRect(On, &Area) || Area.bottom < 200 || Area.right < 200 || !::ClientToScreen(On, &Corner)) { Hide(); return; }
		const double K = Area.bottom / 1080., Bar = Area.right - 192 * K;
		const int32 W = FMath::RoundToInt32(320 * K), H = 2 * FMath::RoundToInt32(14 * K);
		if (Bar < W || !Paint(W, H, float(K))) { Hide(); return; }
		if (!Own)
		{
			static const wchar_t* const Kind = L"WildworksLight";
			WNDCLASSEXW About = { sizeof(WNDCLASSEXW) };
			About.lpfnWndProc = ::DefWindowProcW; About.hInstance = ::GetModuleHandleW(nullptr); About.lpszClassName = Kind;
			::RegisterClassExW(&About); // the second time it is there already
			Own = ::CreateWindowExW(WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW, Kind, L"", WS_POPUP, 0, 0, 1, 1, nullptr, nullptr, About.hInstance, nullptr);
			if (!Own) return;
		}
		constexpr double Round = 2.4; // seconds from one end to the other; it comes up and dies away at them
		const double Way = FMath::Fmod(Now, Round) / Round, Share = FMath::Min3(1., Way * 6, (1 - Way) * 6);
		POINT At = { Corner.x + LONG(96 * K + (Bar - W) * Way), Corner.y + LONG(FMath::RoundToInt32(1002 * K) - H / 2) }, Zero = { 0, 0 };
		SIZE Size = { W, H };
		BLENDFUNCTION Blend = { AC_SRC_OVER, 0, BYTE(FMath::RoundToInt32(255 * Share)), AC_SRC_ALPHA };
		if (!::UpdateLayeredWindow(Own, nullptr, &At, &Size, Sheet, &Zero, 0, &Blend, ULW_ALPHA)) return;
		if (HWND Above = ::GetWindow(On, GW_HWNDPREV); !bSeen || Above != Own)
		{
			if (Above == Own) Above = ::GetWindow(Own, GW_HWNDPREV);
			if (!Above) Above = ::GetWindowLongPtrW(On, GWL_EXSTYLE) & WS_EX_TOPMOST ? HWND_TOPMOST : HWND_TOP;
			::SetWindowPos(Own, Above, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_NOOWNERZORDER | SWP_NOSENDCHANGING | SWP_SHOWWINDOW);
			bSeen = true;
		}
	}
};
static FLight* Light = nullptr;
static FRunnableThread* LightThread = nullptr;
static void PutOut()
{
	if (!Light) return;
	Light->bEnds = true;
	Light->Wake->Trigger();
	if (LightThread) { LightThread->WaitForCompletion(); delete LightThread; }
	FPlatformProcess::ReturnSynchEventToPool(Light->Wake);
	delete Light;
	Light = nullptr; LightThread = nullptr;
}
static void Shine(bool bNow)
{
	if (!bNow) { Listen(false); if (Light) Light->bOn = false; return; }
	if (GIsEditor || FApp::IsUnattended() || !FApp::CanEverRender() || IsEngineExitRequested()) return;
	const TSharedPtr<SWindow> Window = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWindow() : nullptr;
	const TSharedPtr<FGenericWindow> Native = Window.IsValid() ? Window->GetNativeWindow() : nullptr;
	if (!Native.IsValid()) return;
	if (!Light) { Light = new FLight(); LightThread = FRunnableThread::Create(Light, TEXT("WWLoadingLight"), 0, TPri_AboveNormal); }
	Light->Game = static_cast<HWND>(Native->GetOSWindowHandle());
	Listen(true);
	if (Light->bOn) return;
	Light->From = FPlatformTime::Seconds() + .25; // the picture itself comes a moment later
	Light->bOn = true;
	Light->Wake->Trigger();
}
#else
static void PutOut() {}
static void Shine(bool) {}
static void Look() {}
#endif

// ---- the sound on the way in
// Music and wind are unpacked a piece at a time by the threads that all of the program shares, and on the way in these are full. For so long the sound's own thread unpacks them.
// And with another window in front the game is silent: a player who looked at something else while it loads took the silence for a stop. The music goes on, softer.
static void Heard(bool bNow)
{
	if (auto* Own = IConsoleManager::Get().FindConsoleVariable(TEXT("au.ForceSyncAudioDecodes"))) Own->SetWithCurrentPriority(bNow ? 1 : 0);
	static bool bSoft = false;
	if (bNow && !bSoft && FApp::GetUnfocusedVolumeMultiplier() < .99f) FApp::SetUnfocusedVolumeMultiplier(.6f * UWWUserSettings::Get()->MasterVolume); // 1: a recording for tests (WWSound.cpp)
	else if (!bNow && bSoft) FApp::SetUnfocusedVolumeMultiplier(0.f);
	else return;
	bSoft = bNow;
	if (!FApp::HasFocus()) FApp::SetVolumeMultiplier(FApp::GetUnfocusedVolumeMultiplier()); // else it is heard only when the window changes the next time
}

void Show(bool bNow)
{
	if (bNow || bShown) Shine(bNow); // every frame: the window may be another by now
	if (bNow == bShown) return;
	bShown = bNow;
	Heard(bNow);
}
bool Shown() { return bShown; }

void Breathe()
{
	if (!bShown || !IsInGameThread()) return;
	static double Last = 0;
	const double Now = FPlatformTime::Seconds();
	if (Now - Last < .05) return;
	Last = Now;
	FPlatformMisc::PumpMessagesOutsideMainLoop();
	Look();
}

void Open()
{
	FCoreDelegates::OnAsyncLoadingFlushUpdate.AddStatic(&Breathe); // the engine reads a map from the disk in one go
	FCoreDelegates::OnEnginePreExit.AddLambda([] { Show(false); PutOut(); });
}

UAudioComponent* Tune(const UObject* On, USoundBase* First)
{
	static UAudioComponent* One = nullptr;
	if (!First || GIsEditor) return nullptr;
	if (!One)
	{
		One = UGameplayStatics::SpawnSound2D(On, First, .001f, 1, 0, nullptr, true, false); // true: a new map does not stop it
		if (One) One->AddToRoot();
		return One;
	}
	One->SetPaused(false); // a film that was left may have hushed it
	if (!One->IsPlaying()) { One->SetSound(First); One->Play(); }
	return One;
}
}
