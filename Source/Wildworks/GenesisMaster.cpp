// Starts the chess program that the analysis asks, and the robot at its strong level (Content/Genesis/Chess/caissa.exe, built by Tools/chess/caissa.sh) and ends it again. It is a program of its own,
// of lower priority than the game: whatever happens to it, the game goes on, and then our own head thinks instead (ChessBrain.cpp).
#include "GenesisMaster.h"
#include "ChessMaster.h"
#include "WWDiary.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformProcess.h"
#include "Misc/Paths.h"
#include <atomic>
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

namespace WWLesson
{
	struct FGXWire : WWChess::FWire
	{
		FProcHandle Its;
		void* Hears=nullptr;              // what it says
		void* Tells=nullptr;              // what it is told
		void* Job=nullptr;                // Windows ends what is in it when the game is gone, however it went
		uint32 Error1=0;
		bool Open(const FString& File)
		{
			void* ItsOut=nullptr;
			void* ItsIn=nullptr;
			if (!FPlatformProcess::CreatePipe(Hears,ItsOut)) return false;
			if (FPlatformProcess::CreatePipe(ItsIn,Tells,true)) Its=FPlatformProcess::CreateProc(*File,TEXT(""),false,true,true,nullptr,-1,nullptr,ItsOut,ItsIn);
			if (!Its.IsValid()) Error1=FPlatformMisc::GetLastError();
#if PLATFORM_WINDOWS
			if (Its.IsValid())
			{
				JOBOBJECT_EXTENDED_LIMIT_INFORMATION Bounds;
				FMemory::Memzero(Bounds);
				Bounds.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
				Job=::CreateJobObjectW(nullptr,nullptr);
				if (Job) {::SetInformationJobObject(Job,JobObjectExtendedLimitInformation,&Bounds,sizeof(Bounds));::AssignProcessToJobObject(Job,Its.Get());}
			}
#endif
			FPlatformProcess::ClosePipe(ItsIn,ItsOut); // its own ends: it has them now, and it sees the end of ours when the game is gone
			return Its.IsValid();
		}
		virtual ~FGXWire() override
		{
			if (Its.IsValid()) {FPlatformProcess::TerminateProc(Its);FPlatformProcess::CloseProc(Its);}
			FPlatformProcess::ClosePipe(Hears,Tells);
#if PLATFORM_WINDOWS
			if (Job) ::CloseHandle(Job);
#endif
		}
		virtual bool Send(const std::string& Words1) override
		{
			const std::string All=Words1+"\n";
			int32 Sent=0;
			return FPlatformProcess::WritePipe(Tells,reinterpret_cast<const uint8*>(All.data()),int32(All.size()),&Sent)&&Sent==int32(All.size());
		}
		virtual bool Read(std::string& More) override
		{
			const FString Got=FPlatformProcess::ReadPipe(Hears);
			if (Got.IsEmpty()) return FPlatformProcess::IsProcRunning(Its);
			More+=TCHAR_TO_UTF8(*Got);
			return true;
		}
		virtual void Rest() override {FPlatformProcess::Sleep(.002f);}
	};
	int32 Crew()
	{
		const int32 Cores=FPlatformMisc::NumberOfCores();
		return FMath::Clamp(Cores-2,1,Cores<8?3:6);
	}
	void Calm()
	{
#if PLATFORM_WINDOWS
		::SetThreadPriority(::GetCurrentThread(),THREAD_PRIORITY_BELOW_NORMAL);
#endif
	}
	static std::atomic<bool> bMasterFell{false};
	static FString MasterFile() {return FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir()/TEXT("Genesis/Chess/caissa.exe"));}
	bool HasMaster()
	{
#if PLATFORM_WINDOWS
		static const bool bCan=::IsProcessorFeaturePresent(40)&&FPaths::FileExists(MasterFile()); // PF_AVX2_INSTRUCTIONS_AVAILABLE: it was built for that
		return bCan&&!bMasterFell;
#else
		return false;
#endif
	}
	WWChess::FElder Master(bool bPlays)
	{
#if PLATFORM_WINDOWS
		if (!::IsProcessorFeaturePresent(40)) return nullptr;
		struct FKept
		{
			std::unique_ptr<WWChess::FMaster> Its;
			bool bAsked=false;
			bool bPlays1=false;
			double Took=0,Seen1=0;
			void Tell(const TCHAR* Why) const {if (Took>0) WWNote(TEXT("Chess: the engine %s, %.0f thousand positions a second"),Why,Seen1/Took/1000);}
			~FKept() {if (Its&&Its->Ready()) Tell(TEXT("is closed"));}
		};
		auto Kept=std::make_shared<FKept>();
		Kept->bPlays1=bPlays;
		return [Kept](const WWChess::FGame& G,int Nodes,const std::atomic<bool>* Stop,WWChess::FMove Not,WWChess::FStudy& Out)
		{
			if (!Kept->bAsked) // on the thread that thinks: it takes a moment to start
			{
				Kept->bAsked=true;
				const FString File=MasterFile();
				const int32 Threads=Kept->bPlays1?1:Crew(); // alone it is equally strong on every computer
				auto Wire=std::make_unique<FGXWire>();
				const bool bFile=FPaths::FileExists(File),bRuns=bFile&&Wire->Open(File);
				const uint32 Error1=Wire->Error1;
				if (bRuns) Kept->Its=std::make_unique<WWChess::FMaster>(std::move(Wire),Threads,Kept->bPlays1);
				const bool bThere=Kept->Its&&Kept->Its->Ready();
				if (bThere) WWNote(TEXT("Chess: the engine is open, %d threads%s"),Threads,Kept->bPlays1?TEXT(", it plays for the robot"):TEXT(""));
				else WWNote(TEXT("Chess: the engine %s (error %u), our own thinks"),!bFile?TEXT("is missing"):!bRuns?TEXT("does not start"):TEXT("does not answer"),Error1);
				if (!bThere) {bMasterFell=true;Kept->Its.reset();}
				else bMasterFell=false;
			}
			if (!Kept->Its) return false;
			const double From=FPlatformTime::Seconds();
			const int32 Its1=Kept->bPlays1?Nodes:Nodes/5*2; // it sees more in them than ours: docs/CHESS.md
			if (Kept->Its->Study(G,Its1,Stop,Not,Out)) {if (!Stop||!*Stop) {Kept->Took+=FPlatformTime::Seconds()-From;Kept->Seen1+=Its1;}return true;}
			Kept->Tell(TEXT("fell silent, our own goes on"));
			if (Kept->Took<=0) WWNote(TEXT("Chess: the engine fell silent, our own goes on"));
			bMasterFell=true;
			Kept->Its.reset();
			return false;
		};
#else
		return nullptr;
#endif
	}
}
