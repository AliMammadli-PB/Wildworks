#include "WWDiary.h"
#include "WWLoading.h"
#include "WWSettings.h"
#include "WWVersion.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/Runnable.h"
#include "HAL/RunnableThread.h"
#include "Misc/App.h"
#include "Misc/CoreDelegates.h"
#include "Misc/DelayedAutoRegister.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeLock.h"
#include "PipelineStateCache.h"
#include "RHI.h"
#include "RHIStats.h"
#include "RenderTimer.h"
#include "RenderingThread.h"
#include "UObject/UObjectGlobals.h"
#include <atomic>
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
THIRD_PARTY_INCLUDES_START
#include <dxgi1_4.h>
THIRD_PARTY_INCLUDES_END
#include "Windows/HideWindowsPlatformTypes.h"
#endif

namespace
{
	struct FDiaryStep { const TCHAR* Name; double Took; int32 Times, Deep; };

	FCriticalSection DiaryLock;            // over what the next lines hold
	TArray<FString> DiaryPending, DiaryAll; // not written yet; and all of it, for a report
	int32 DiaryHead = 0;                   // so many lines are the head
	bool bDiaryHeadDone = false;
	TArray<FString> DiaryLoads;            // files read while the frame waited
	FString DiaryLast;                     // the newest of them
	int32 DiaryFlushes = 0, DiaryLevels = 0;
	std::atomic<double> DiaryBeat{ 0 };    // when the running frame began
	std::atomic<const TCHAR*> DiaryNow{ nullptr }; // the step it is in
	std::atomic<uint32> DiaryDrawer{ 0 };  // the thread that draws
	std::atomic<int32> DiaryPicture{ 0 };  // so many frames more may stand for a picture that is being written
	std::atomic<bool> bDiaryEnds{ false }, bDiaryCrashed{ false };
	std::atomic<const TCHAR*> DiaryDid{ nullptr }; // the player's last deed,
	std::atomic<double> DiaryDidAt{ 0 };           // and when
	FString DiaryBefore;                   // the end of the start before this one, if it was cut off
	bool bDiaryCut = false;
	double DiaryStart = 0, DiaryEnteredAt = 0, DiaryGarbage = 0, DiaryGarbageBegan = 0;

	// Game thread only
	TArray<FDiaryStep> DiarySteps;
	int32 DiaryOpenStep = INDEX_NONE;
	struct FDiaryCost { const TCHAR* Name; double All, Worst; };
	TArray<FDiaryCost> DiaryCosts; // the steps of all frames since Costs was asked last
	int32 DiaryCostFrames = 0;
	double DiaryMean = 1. / 60;
	int32 DiaryLong = 0, DiaryTold = 0, DiaryFrames = 0, DiaryTasksWere = 0;
	FPSORuntimeCreationStats DiaryShaders; // as they stood at the last frame: how often a frame had to wait for a shader nobody had made ready
	double DiaryWorst = 0, DiaryLost = 0, DiarySince = 0;
	int32 DiaryMade = 0;
	double DiaryBusyAt = -10, DiaryMapAt = 0;
	TMap<FString, FVector2D> DiaryWhy;     // reason: how many, how many seconds

	FString DiaryMemory()
	{
		const FPlatformMemoryStats M = FPlatformMemory::GetStats();
		FTextureMemoryStats T;
		if (GDynamicRHI) RHIGetTextureMemoryStats(T);
		constexpr double MB = 1024. * 1024.;
		const double Over = double(GRHIGlobals.DemotedLocalMemorySize) / MB;
		double Used, May, Beside;
		const FString Card = WWDiary::CardMemory(Used, May, Beside) ? FString::Printf(TEXT("; the card's %.0f of %.0f MB, %.0f beside it"), Used, May, Beside) : FString();
		return FString::Printf(TEXT("memory %.0f MB of ours, %.0f of %.0f free%s; textures %.0f of %.0f MB%s"),
			M.UsedPhysical / MB, M.AvailablePhysical / MB, FPlatformMemory::GetConstants().TotalPhysical / MB, *Card, double(T.StreamingMemorySize) / MB, double(T.TexturePoolSize) / MB,
			Over > 0 ? *FString::Printf(TEXT(", THE CARD'S MEMORY IS OVER BY %.0f MB"), Over) : TEXT(""));
	}

	void DiaryWrite(FArchive* To)
	{
		TArray<FString> Lines;
		{
			FScopeLock Hold(&DiaryLock);
			Swap(Lines, DiaryPending);
		}
		if (!To || Lines.IsEmpty()) return;
		for (const FString& One : Lines)
		{
			const FTCHARToUTF8 Raw(*(One + LINE_TERMINATOR));
			To->Serialize(const_cast<ANSICHAR*>(reinterpret_cast<const ANSICHAR*>(Raw.Get())), Raw.Length());
		}
		To->Flush();
	}

	FString DiaryDeed()
	{
		const TCHAR* Did = DiaryDid;
		return Did ? FString::Printf(TEXT("; last key %s, %.1f s ago"), Did, FPlatformTime::Seconds() - DiaryDidAt) : FString();
	}

}
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
namespace
{
	// Where the program was, as "file+number": the players' build has no names in it. No memory is asked for and no lock taken while a thread is held or has crashed.
	struct FDiaryFault { uint32 Code; uint64 At, Touched; uint64 Stack[40]; int32 Deep; };
	FDiaryFault DiaryFault = {};
	std::atomic<int32> DiaryFaults{ 0 };
	uint64 DiaryStack[16384]; // a copy of what the game thread had on its stack; the keeper's alone

	long __stdcall DiaryFaulted(EXCEPTION_POINTERS* Of)
	{
		const uint32 Code = Of->ExceptionRecord->ExceptionCode;
		const bool bOurs = Code == 0x4000 || Code == 0x8000 || Code == 0xC000; // the engine's own ends: a failed check, the card, no memory left
		if (!bOurs && Code != EXCEPTION_ACCESS_VIOLATION && Code != EXCEPTION_ILLEGAL_INSTRUCTION && Code != EXCEPTION_INT_DIVIDE_BY_ZERO && Code != EXCEPTION_STACK_OVERFLOW && Code != EXCEPTION_IN_PAGE_ERROR) return EXCEPTION_CONTINUE_SEARCH;
		if (++DiaryFaults > 200) return EXCEPTION_CONTINUE_SEARCH; // some program in ours makes them all the time and mends them itself
		DiaryFault.Code = Code;
		DiaryFault.At = Of->ContextRecord->Rip;
		DiaryFault.Touched = Of->ExceptionRecord->NumberParameters > 1 ? Of->ExceptionRecord->ExceptionInformation[1] : 0;
		DiaryFault.Deep = Code == EXCEPTION_STACK_OVERFLOW ? 0 : RtlCaptureStackBackTrace(0, 40, reinterpret_cast<void**>(DiaryFault.Stack), nullptr);
		return EXCEPTION_CONTINUE_SEARCH; // whoever deals with it goes on doing so
	}

	FString DiaryPlace(uint64 Address)
	{
		HMODULE Of = nullptr;
		TCHAR File[512] = {};
		if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, reinterpret_cast<const wchar_t*>(Address), &Of) || !GetModuleFileNameW(Of, File, 511)) return FString::Printf(TEXT("?+0x%llx"), Address);
		return FString::Printf(TEXT("%s+0x%llx"), *FPaths::GetCleanFilename(File), Address - reinterpret_cast<uint64>(Of));
	}

	FString DiaryFaultText()
	{
		if (!DiaryFaults) return TEXT("no fault was seen");
		FString Out = FString::Printf(TEXT("fault 0x%x at %s, it touched 0x%llx; called from"), DiaryFault.Code, *DiaryPlace(DiaryFault.At), DiaryFault.Touched);
		bool bFrom = false; // what stands above the fault is Windows' own way to us
		for (int32 I = 0; I < DiaryFault.Deep; ++I)
		{
			if (bFrom) Out += TEXT(" ") + DiaryPlace(DiaryFault.Stack[I]);
			bFrom |= DiaryFault.Stack[I] == DiaryFault.At;
		}
		if (!bFrom) for (int32 I = 0; I < DiaryFault.Deep; ++I) Out += TEXT(" ") + DiaryPlace(DiaryFault.Stack[I]);
		return Out;
	}

	// A thread stands: it is held for a moment, its stack copied, and let go. What in the copy looks like a way back into a program, right behind a call, tells where it stands.
	FString DiaryStands(uint32 Which)
	{
		const HANDLE Game = Which ? OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT | THREAD_QUERY_INFORMATION, 0, Which) : nullptr;
		if (!Game) return FString();
		alignas(16) CONTEXT Now = {};
		Now.ContextFlags = CONTEXT_CONTROL;
		int32 Many = 0;
		if (SuspendThread(Game) != DWORD(-1))
		{
			MEMORY_BASIC_INFORMATION Piece;
			if (GetThreadContext(Game, &Now) && VirtualQuery(reinterpret_cast<const void*>(Now.Rsp), &Piece, sizeof(Piece)))
			{
				const uint64 End = reinterpret_cast<uint64>(Piece.BaseAddress) + Piece.RegionSize;
				Many = int32(FMath::Min<uint64>((End - Now.Rsp) / 8, UE_ARRAY_COUNT(DiaryStack)));
				FMemory::Memcpy(DiaryStack, reinterpret_cast<const void*>(Now.Rsp), Many * 8);
			}
			ResumeThread(Game);
		}
		CloseHandle(Game);
		if (!Many) return FString();
		FString Out = TEXT("; it stands at ") + DiaryPlace(Now.Rip) + TEXT(", called from");
		for (int32 I = 0, Told = 0; I < Many && Told < 16; ++I)
		{
			const uint64 To = DiaryStack[I];
			uint64 Base = 0;
			if (To < 0x10000 || To >> 47 || !RtlLookupFunctionEntry(To, &Base, nullptr) || To - Base < 16) continue;
			const uint8* Code = reinterpret_cast<const uint8*>(To);
			if (!(Code[-5] == 0xE8 || (Code[-2] == 0xFF && (Code[-1] & 0x38) == 0x10) || (Code[-3] == 0xFF && (Code[-2] & 0x38) == 0x10) || (Code[-6] == 0xFF && (Code[-5] & 0x38) == 0x10) || (Code[-7] == 0xFF && (Code[-6] & 0x38) == 0x10))) continue;
			Out += TEXT(" ") + DiaryPlace(To);
			++Told;
		}
		return Out;
	}
}
#include "Windows/HideWindowsPlatformTypes.h"
#else
namespace
{
	FString DiaryFaultText() { return FString(); }
	FString DiaryStands(uint32) { return FString(); }
}
#endif
namespace
{
	/** Writes the lines, four times a second, and looks, in play twenty times a second, whether the game still turns: who ends a frozen game by force leaves the reason behind. */
	class FDiaryKeeper : public FRunnable
	{
	public:
		FArchive* File = nullptr;
		virtual uint32 Run() override
		{
			double Told = 0, Of = 0;
			int32 Stands = 0, Short = 0, Turn = 0;
			while (!bDiaryEnds)
			{
				const bool bPlay = DiaryEnteredAt > 0;
				FPlatformProcess::Sleep(bPlay ? .05f : .25f);
				const double Beat = DiaryBeat, Stood = FPlatformTime::Seconds() - Beat;
				if (Beat != Of) { Of = Beat; Told = !bPlay ? 1 : Short < 40 ? .07 : .25; } // in play .14 s is a stop already (381 ms of b23 with every thread idle: only where they stood could have told why); after forty of them, half a second
				if (Beat > 0 && Stood > Told * 2 && (Stood > .5 || DiaryPicture <= 0))
				{
					Told = Stood;
					if (Stood < .5) ++Short;
					const TCHAR* In = DiaryNow;
					FString Read;
					{
						FScopeLock Hold(&DiaryLock);
						Read = DiaryLast;
					}
					WWDiary::Line(FString::Printf(TEXT("STILL IN ONE FRAME for %.2f s; in \"%s\", newest file \"%s\", packages on the way %d, shaders on the way %d%s%s"),
						Stood, In ? In : TEXT("the engine"), *Read, GetNumAsyncPackages(), WWDiary::Shaders(), *DiaryDeed(), Stands++ < 100 ? *(DiaryStands(GGameThreadId) + (bPlay ? TEXT("; the one that draws:") + DiaryStands(DiaryDrawer) : FString())) : TEXT("")));
				}
				if (bDiaryCrashed.exchange(false))
				{
					const TCHAR* In = DiaryNow;
					WWDiary::Line(FString::Printf(TEXT("CRASH in \"%s\"%s | %s | the engine says: %s"), In ? In : TEXT("the engine"), *DiaryDeed(), *DiaryFaultText(), GErrorHist[0] ? *FString(GErrorHist).Left(600).Replace(TEXT("\n"), TEXT(" / ")).Replace(TEXT("\r"), TEXT("")) : TEXT("nothing")));
				}
				if (!bPlay || ++Turn % 5 == 0) DiaryWrite(File);
			}
			DiaryWrite(File);
			return 0;
		}
	};
	FDiaryKeeper* DiaryKeeper = nullptr;
	FRunnableThread* DiaryThread = nullptr;

	void DiaryClose(const TCHAR* Why)
	{
		if (bDiaryEnds.exchange(true)) return;
		WWDiary::Line(Why);
		if (DiaryThread) DiaryThread->WaitForCompletion();
		if (DiaryKeeper && DiaryKeeper->File) { DiaryKeeper->File->Close(); delete DiaryKeeper->File; DiaryKeeper->File = nullptr; }
	}

	// What the frame that just ended was spent on, as far as it can be told.
	FString DiaryReason(double Took, double Ours, const TCHAR* Step, int32 Read, double Card, int32 Tasks, int32 Made)
	{
		if (DiaryPicture > 0) return TEXT("a picture was written"); // all 23 stops of 170 to 233 ms in b23 were the tester's own
		if (DiaryGarbage > Took * .4) return TEXT("tidying memory up");
		if (Read > 0 && Ours < Took * .3) return TEXT("reading files");
		if (Ours > Took * .4) return FString::Printf(TEXT("our step %s"), Step);
		if (Made > 0) return TEXT("waiting for shaders");
		if (Tasks > 0 || DiaryTasksWere > 0) return TEXT("shaders being made ready beside it");
		if (DiaryLevels > 0) return TEXT("land arriving");
		if (Card > Took * .7) return TEXT("the card");
		if (Read > 0) return TEXT("reading files");
		return TEXT("not known: the driver or another program");
	}

	void DiaryFrame()
	{
		const double Now = FPlatformTime::Seconds(), Was = DiaryBeat;
		DiaryBeat = Now;
		if (!bDiaryHeadDone && GDynamicRHI && GEngine && GEngine->GetGameUserSettings())
		{
			FTextureMemoryStats T;
			RHIGetTextureMemoryStats(T);
			uint64 Whole = 0, Free = 0;
			FPlatformMisc::GetDiskTotalAndFreeSpace(FPaths::ProjectSavedDir(), Whole, Free);
			const FPlatformMemoryConstants& M = FPlatformMemory::GetConstants();
			WWNote(TEXT("processor %s, %d cores, %d threads%s"), *FPlatformMisc::GetCPUBrand().TrimStartAndEnd(), FPlatformMisc::NumberOfCores(), FPlatformMisc::NumberOfCoresIncludingHyperthreads(),
				FPlatformMisc::IsRunningOnBattery() ? TEXT(", ON BATTERY") : TEXT(""));
			WWNote(TEXT("card %s, driver %s of %s, %.0f MB of its own, %s, laid out by %s"), *GRHIAdapterName, *GRHIAdapterUserDriverVersion, *GRHIAdapterDriverDate, double(T.DedicatedVideoMemory) / 1048576.,
				GRHISupportsRayTracing ? TEXT("ray tracing") : TEXT("no ray tracing"), GDynamicRHI->GetName());
			WWNote(TEXT("memory %.1f GB, free on the disk of the saves %.0f GB"), double(M.TotalPhysical) / 1073741824., double(Free) / 1073741824.);
			WWNote(TEXT("the first picture, shaders on the way %d; a card's time of 0 below means that it is not told"), WWDiary::Shaders());
			bDiaryHeadDone = true;
			FScopeLock Hold(&DiaryLock);
			DiaryHead = DiaryAll.Num();
		}
		const double Took = Was > 0 ? Now - Was : 0;
		const int32 Tasks = WWDiary::Shaders();
		double Ours = 0;
		const TCHAR* Most = TEXT("");
		double Best = 0;
		for (const FDiaryStep& One : DiarySteps)
		{
			if (!One.Deep) Ours += One.Took;
			if (One.Took >= Best) { Best = One.Took; Most = One.Name; } // the innermost of those that took all of it
		}
		TArray<FString> Read;
		int32 Waits, Lands;
		{
			FScopeLock Hold(&DiaryLock);
			Swap(Read, DiaryLoads);
			Waits = DiaryFlushes; DiaryFlushes = 0;
			Lands = DiaryLevels;
		}
		const FPSORuntimeCreationStats Shaders = PipelineStateCache::GetPSORuntimeCreationStats();
		const int32 Compute = int32(Shaders.ComputePSOHitches - DiaryShaders.ComputePSOHitches), Graphics = int32(Shaders.GraphicsPSOHitches - DiaryShaders.GraphicsPSOHitches);
		const int32 New = int32(Shaders.TotalPSOCreations - DiaryShaders.TotalPSOCreations);
		DiaryShaders = Shaders;
		DiaryMade += Compute + Graphics;
		if (Tasks > 0 || (Compute + Graphics > 0 && Took > .03)) DiaryBusyAt = Now;
		++DiaryFrames;
		if (Took > .05 && Took > DiaryMean * 2.2)
		{
			const double Card = FPlatformTime::ToSeconds(RHIGetGPUFrameCycles());
			const FString Why = DiaryReason(Took, Ours, Most, Read.Num(), Card, Tasks, Compute + Graphics > 0 || New > 25 ? 1 : 0);
			++DiaryLong; DiaryLost += Took; DiaryWorst = FMath::Max(DiaryWorst, Took);
			FVector2D& Sum = DiaryWhy.FindOrAdd(Why);
			Sum.X += 1; Sum.Y += Took;
			if (DiaryTold < 300 || (Took > .25 && DiaryTold < 3000)) // enough is enough: after that only the bad ones, and in the end none; the sums below count all
			{
				++DiaryTold;
				FString Steps, Files;
				for (const FDiaryStep& One : DiarySteps)
					if (One.Took > .004) Steps += FString::Printf(TEXT("%s%s%s %.0f%s"), Steps.IsEmpty() ? TEXT("") : TEXT(", "), *FString::ChrN(One.Deep, TEXT('>')), One.Name, One.Took * 1000, One.Times > 1 ? *FString::Printf(TEXT(" (%d times)"), One.Times) : TEXT(""));
				for (int32 I = 0; I < FMath::Min(4, Read.Num()); ++I) Files += (I ? TEXT(", ") : TEXT(" ")) + Read[I];
				WWNote(TEXT("LONG %.0f ms (usual %.0f)%s: %s | game %.0f, drawing %.0f, handing over %.0f, card %.0f | our steps: %s | files read %d, waits for them %d%s%s | shaders waited for %d (%d compute) of %d made in the frame, on the way %d, before %d | land %d | tidying %.0f ms | packages %d | %s%s"),
					Took * 1000, DiaryMean * 1000, DiaryEnteredAt > 0 ? *FString::Printf(TEXT(" %.1f s in play"), Now - DiaryEnteredAt) : TEXT(""), *Why,
					FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(GRHIThreadTime), Card * 1000,
					Steps.IsEmpty() ? TEXT("none") : *Steps, Read.Num(), Waits, Files.IsEmpty() ? TEXT("") : TEXT(":"), *Files, Compute + Graphics, Compute, New, Tasks, DiaryTasksWere, Lands, DiaryGarbage * 1000, GetNumAsyncPackages(), *DiaryMemory(), *DiaryDeed());
			}
		}
		// What is usual follows the slow frames too, only later: a computer that draws three a second all the time wrote 129 of them down as if each were a stop.
		if (Took > 0) DiaryMean = FMath::Lerp(DiaryMean, FMath::Min(Took, .5), Took > DiaryMean * 2.2 ? .03 : .05);
		++DiaryCostFrames;
		for (const FDiaryStep& One : DiarySteps)
		{
			FDiaryCost* Sum = DiaryCosts.FindByPredicate([&](const FDiaryCost& C) { return C.Name == One.Name; });
			if (!Sum) Sum = &DiaryCosts.Add_GetRef({ One.Name, 0, 0 });
			Sum->All += One.Took; Sum->Worst = FMath::Max(Sum->Worst, One.Took);
		}
		DiarySteps.Reset(); DiaryOpenStep = INDEX_NONE;
		DiaryGarbage = 0; DiaryLevels = 0; DiaryTasksWere = Tasks;
		if (DiaryPicture > 0) --DiaryPicture;
		// How it goes: every ten seconds in the first two minutes of the title and of play, then every minute.
		const double Each = Now - FMath::Max(DiaryEnteredAt, DiaryMapAt) < 125 ? 10 : 60;
		if (Now - DiarySince > Each)
		{
			FString Whys;
			DiaryWhy.ValueSort([](const FVector2D& A, const FVector2D& B) { return A.Y > B.Y; });
			for (const auto& One : DiaryWhy) Whys += FString::Printf(TEXT("; %s %.0f times, %.1f s"), *One.Key, One.Value.X, One.Value.Y);
			WWNote(TEXT("%.0f s: %.0f fps, %d long frames, %.1f s in them, the longest %.0f ms%s | shaders waited for %d, on the way %d%s, packages %d | card %.1f ms, %s%s | %s%s"),
				Now - DiarySince, DiaryFrames / (Now - DiarySince), DiaryLong, DiaryLost, DiaryWorst * 1000, *Whys, DiaryMade, Tasks, Shaders.bDriverCacheSuspectedUnhealthy ? TEXT(" (THE DRIVER'S OWN STORE SEEMS BROKEN)") : TEXT(""), GetNumAsyncPackages(), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), *WWPicture(), FApp::HasFocus() ? TEXT("") : TEXT(", ANOTHER WINDOW IS IN FRONT"), *DiaryMemory(), WWDiary::Where ? *(TEXT(" | ") + WWDiary::Where()) : TEXT(""));
			DiarySince = Now; DiaryFrames = DiaryLong = DiaryMade = 0; DiaryLost = DiaryWorst = 0; DiaryWhy.Reset();
		}
	}
}

void WWDiary::Line(const FString& What)
{
	const FString Out = FString::Printf(TEXT("%8.2f  %s"), FPlatformTime::Seconds() - DiaryStart, *What);
#if !UE_BUILD_SHIPPING
	UE_LOG(LogTemp, Display, TEXT("WW diary: %s"), *What);
#endif
	FScopeLock Hold(&DiaryLock);
	DiaryPending.Add(Out);
	DiaryAll.Add(Out);
	if (DiaryAll.Num() > 4000) DiaryAll.RemoveAt(DiaryHead, 1000); // the file has them
}

TFunction<FString()> WWDiary::Where;
bool WWDiary::Cut() { return bDiaryCut; }
static int32 DiaryRested = 0; // two frames: whoever asks may come before or after the one that stood
void WWDiary::Rest() { DiaryBeat = 0; DiaryRested = 2; }
bool WWDiary::Rested() { const bool bIt = DiaryRested > 0 || DiaryPicture > 0; DiaryRested = FMath::Max(0, DiaryRested - 1); return bIt; }
void WWDiary::Pictured() { DiaryPicture = 4; }
void WWDiary::Did(const TCHAR* What) { DiaryDid = What; DiaryDidAt = FPlatformTime::Seconds(); }

void WWDiary::Entered()
{
	DiaryEnteredAt = DiarySince = FPlatformTime::Seconds();
	DiaryFrames = DiaryLong = DiaryTold = DiaryMade = 0; DiaryLost = DiaryWorst = 0; DiaryWhy.Reset();
	Line(TEXT("IN PLAY: the loading picture is gone"));
	ENQUEUE_RENDER_COMMAND(WWDiaryDrawer)([](FRHICommandListImmediate&) { DiaryDrawer = FPlatformTLS::GetCurrentThreadId(); }); // the keeper looks where it stands
}

int32 WWDiary::Shaders()
{
	return FMath::Max(int32(PipelineStateCache::GetNumActivePipelinePrecompileTasks()), int32(PipelineStateCache::NumActivePrecacheRequests()));
}

bool WWDiary::Preparing()
{
	const double Now = FPlatformTime::Seconds();
	return Now - DiaryBusyAt < 2 && (DiaryEnteredAt <= 0 || Now - DiaryEnteredAt < 90);
}

bool WWDiary::Settling() { return DiaryEnteredAt > 0 && FPlatformTime::Seconds() - DiaryEnteredAt < 20; }

bool WWDiary::CardMemory(double& Used, double& May, double& Beside)
{
#if PLATFORM_WINDOWS
	// Windows counts for the whole program, whichever hand asks: a second look at the same card tells what the renderer's own would.
	static IDXGIAdapter3* Card = nullptr; // for as long as the game runs
	static bool bLooked = false;
	if (!bLooked && GDynamicRHI && GRHIDeviceId)
	{
		bLooked = true;
		TRefCountPtr<IDXGIFactory4> Factory;
		if (SUCCEEDED(::CreateDXGIFactory1(__uuidof(IDXGIFactory4), reinterpret_cast<void**>(Factory.GetInitReference()))))
			for (uint32 I = 0; !Card; ++I)
			{
				TRefCountPtr<IDXGIAdapter1> One;
				if (Factory->EnumAdapters1(I, One.GetInitReference()) != S_OK) break;
				DXGI_ADAPTER_DESC1 Is;
				if (SUCCEEDED(One->GetDesc1(&Is)) && Is.VendorId == uint32(GRHIVendorId) && Is.DeviceId == uint32(GRHIDeviceId)) One->QueryInterface(__uuidof(IDXGIAdapter3), reinterpret_cast<void**>(&Card));
			}
	}
	DXGI_QUERY_VIDEO_MEMORY_INFO Own, Shared;
	if (!Card || FAILED(Card->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &Own)) || FAILED(Card->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_NON_LOCAL, &Shared))) return false;
	Used = double(Own.CurrentUsage) / 1048576.; May = double(Own.Budget) / 1048576.; Beside = double(Shared.CurrentUsage) / 1048576.;
	return May > 0;
#else
	return false;
#endif
}

WWDiary::FTimes WWDiary::Times()
{
	FTimes T;
	T.Game = FPlatformTime::ToMilliseconds(GGameThreadTime); T.Draw = FPlatformTime::ToMilliseconds(GRenderThreadTime);
	T.Hand = FPlatformTime::ToMilliseconds(GRHIThreadTime); T.Card = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
	return T;
}

FString WWDiary::Costs(int32 Most)
{
	DiaryCosts.Sort([](const FDiaryCost& A, const FDiaryCost& B) { return A.All > B.All; });
	FString Out;
	for (int32 I = 0; I < FMath::Min(Most, DiaryCosts.Num()); ++I)
		Out += FString::Printf(TEXT("%s%s %.2f (worst %.1f)"), I ? TEXT(", ") : TEXT(""), DiaryCosts[I].Name, DiaryCosts[I].All * 1000 / FMath::Max(1, DiaryCostFrames), DiaryCosts[I].Worst * 1000);
	DiaryCosts.Reset(); DiaryCostFrames = 0;
	return Out;
}

FString WWDiary::Newest(int32 Most)
{
	FScopeLock Hold(&DiaryLock);
	FString Head, End;
	for (int32 I = 0; I < DiaryHead && I < DiaryAll.Num(); ++I) Head += DiaryAll[I] + TEXT("\n");
	if (bDiaryCut) Head = TEXT("THE START BEFORE THIS ONE, ITS END:\n") + DiaryBefore + TEXT("\nTHIS START:\n") + Head;
	int32 From = DiaryAll.Num(), Room = Most - Head.Len() - 8;
	while (From > DiaryHead && Room > DiaryAll[From - 1].Len()) Room -= DiaryAll[--From].Len() + 1;
	if (From > DiaryHead) End = TEXT("[...]\n");
	for (int32 I = From; I < DiaryAll.Num(); ++I) End += DiaryAll[I] + TEXT("\n");
	return Head + End;
}

void WWDiary::Open()
{
	if (IsRunningCommandlet() || GIsEditor) return;
	if (DiaryKeeper) // begun early, see below: this is the game's own module, and the engine stands
	{
		WWNote(TEXT("the engine stands, drawing through %s on %s"), GDynamicRHI ? GDynamicRHI->GetName() : TEXT("nothing"), *GRHIAdapterName);
		return;
	}
	DiaryStart = DiarySince = FPlatformTime::Seconds();
	IFileManager& Files = IFileManager::Get();
	const FString Folder = FPaths::ProjectSavedDir() / TEXT("Logs");
	TArray<FString> Old;
	Files.FindFiles(Old, *(Folder / TEXT("Wildworks-*.txt")), true, false);
	Old.Sort(); // the names tell the time
	if (Old.Num())
	{
		FString Last;
		bDiaryCut = FFileHelper::LoadFileToString(Last, *(Folder / Old.Last()), FFileHelper::EHashOptions::None, FILEREAD_AllowWrite) && !Last.Contains(TEXT("THE END"));
		if (bDiaryCut) DiaryBefore = Last.Right(14000);
		TArray<FString> Told; // the launcher sees how the game's first minutes end (Watch in Tools/launcher/launcher.c); of its log only that line, the others name folders
		if (bDiaryCut && FFileHelper::LoadFileToStringArray(Told, *(FPaths::RootDir() / TEXT("launcher.log"))))
			for (int32 I = Told.Num() - 1; I >= 0; --I)
				if (Told[I].Contains(TEXT("the game ended"))) { DiaryBefore += TEXT("\nthe launcher, last of all: ") + Told[I]; break; }
	}
	for (int32 I = 0; I < Old.Num() - 9; ++I) Files.Delete(*(Folder / Old[I]), false, true, true);
	DiaryKeeper = new FDiaryKeeper;
	DiaryKeeper->File = Files.CreateFileWriter(*(Folder / FString::Printf(TEXT("Wildworks-%s.txt"), *FDateTime::Now().ToString(TEXT("%Y%m%d-%H%M%S")))), FILEWRITE_AllowRead | FILEWRITE_Silent);
	WWNote(TEXT("Wildworks %s, %s build, %s, %s"), WW_VERSION, LexToString(FApp::GetBuildConfiguration()), *FPlatformMisc::GetOSVersion(), *FDateTime::Now().ToString(TEXT("%Y-%m-%d %H:%M")));
	if (bDiaryCut) Line(TEXT("the last start did not end by itself: it crashed, was ended by force, the computer went off, or it is still open"));
	FCoreDelegates::OnBeginFrame.AddStatic(&DiaryFrame);
	FCoreDelegates::OnSyncLoadPackage.AddLambda([](const FString& What)
	{
		FScopeLock Hold(&DiaryLock);
		DiaryLast = What;
		DiaryLoads.Add(What);
	});
	FCoreDelegates::OnAsyncLoadingFlush.AddLambda([]
	{
		FScopeLock Hold(&DiaryLock);
		++DiaryFlushes;
	});
	FCoreUObjectDelegates::GetPreGarbageCollectDelegate().AddLambda([] { DiaryGarbageBegan = FPlatformTime::Seconds(); });
	FCoreUObjectDelegates::GetPostGarbageCollect().AddLambda([] { DiaryGarbage += FPlatformTime::Seconds() - DiaryGarbageBegan; });
	FWorldDelegates::LevelAddedToWorld.AddLambda([](ULevel*, UWorld*) { ++DiaryLevels; });
	FCoreUObjectDelegates::PreLoadMapWithContext.AddLambda([](const FWorldContext&, const FString& Map)
	{
		DiaryEnteredAt = 0;
		WWNote(TEXT("MAP %s begins, shaders on the way %d"), *FPaths::GetBaseFilename(Map), Shaders());
	});
	FCoreUObjectDelegates::PostLoadMapWithWorld.AddLambda([](UWorld* World) { DiaryMapAt = FPlatformTime::Seconds(); WWNote(TEXT("MAP %s is there, shaders on the way %d | %s"), World ? *World->GetMapName() : TEXT("none"), Shaders(), *DiaryMemory()); });
	FCoreDelegates::OnEnginePreExit.AddLambda([] { DiaryClose(TEXT("THE END: closed as it should be")); });
	FCoreDelegates::OnHandleSystemError.AddLambda([] { bDiaryCrashed = true; FPlatformProcess::Sleep(.7f); }); // the keeper writes it: no lock and no memory may be asked for here, the thread that crashed can hold either
#if PLATFORM_WINDOWS
	AddVectoredExceptionHandler(0, &DiaryFaulted);
#endif
	DiaryThread = FRunnableThread::Create(DiaryKeeper, TEXT("WWDiary"), 128 * 1024, TPri_BelowNormal);
}

// The engine's own beginning, the graphics card's included, went unwritten: where the game closed before its module started, nothing was left but an empty folder. Only in the packaged game,
// where the module is a part of the program: as a library of its own it would start a thread while Windows still loads it, and both would wait for ever.
#if IS_MONOLITHIC
static FDelayedAutoRegisterHelper DiaryEarly(EDelayedRegisterRunPhase::IniSystemReady, [] { WWDiary::Open(); });
#endif

FWWStep::FWWStep(const TCHAR* Name)
{
	if (!IsInGameThread()) return;
	WWLoading::Breathe();
	Began = FPlatformTime::Seconds();
	Above = DiaryOpenStep;
	const int32 Deep = DiarySteps.IsValidIndex(Above) ? DiarySteps[Above].Deep + 1 : 0;
	Mine = DiarySteps.IndexOfByPredicate([&](const FDiaryStep& One) { return One.Name == Name && One.Deep == Deep; });
	if (Mine == INDEX_NONE) Mine = DiarySteps.Add({ Name, 0, 0, Deep });
	DiaryOpenStep = Mine;
	DiaryNow = Name;
}

FWWStep::~FWWStep()
{
	if (!DiarySteps.IsValidIndex(Mine)) return;
	DiarySteps[Mine].Took += FPlatformTime::Seconds() - Began;
	++DiarySteps[Mine].Times;
	DiaryOpenStep = Above;
	DiaryNow = DiarySteps.IsValidIndex(Above) ? DiarySteps[Above].Name : nullptr;
	WWLoading::Breathe();
}
