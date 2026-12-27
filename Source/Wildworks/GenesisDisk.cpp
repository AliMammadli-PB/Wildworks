// The saved game on the disk. It is written so that a power cut leaves the old file or the new one, never an empty one:
// into a file of its own, out of the memory of the system, read again, and only then under the name the game looks for.
#include "GenesisSession.h"
#include "WWDiary.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformFileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Crc.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

static FString GXFile(const FString& Name) {return FPaths::ProjectSavedDir()/TEXT("SaveGames")/Name+TEXT(".sav");}
static const TCHAR* GXCopies[]={TEXT(""),TEXT("_new"),TEXT("_backup")}; // in the order they are looked at
// A file that lost its power halfway is as long as it should be and holds zeros, to its end, from its start or in the
// middle. The last eight bytes tell: a mark and the sum of all before them. What reads a save stops before them.
static constexpr uint32 GXMark=0x4B4F5847;
static bool GXWhole(const FString& File)
{
	TArray<uint8> Data;
	if (!FFileHelper::LoadFileToArray(Data,*File,FILEREAD_Silent)||Data.Num()<64||FMemory::Memcmp(Data.GetData(),"GVAS",4)!=0) return false;
	uint32 End[2];
	FMemory::Memcpy(End,Data.GetData()+Data.Num()-sizeof(End),sizeof(End));
	if (End[0]==GXMark) return End[1]==FCrc::MemCrc32(Data.GetData(),Data.Num()-sizeof(End));
	// Written before there was a mark (0.8.0 and older).
	for (int32 I=Data.Num()-64;I<Data.Num();I++) if (Data[I]) return true;
	return false;
}
// Before the mark stands which game wrote the file, so that it is known without opening the world in it. An older game passes over it.
static constexpr uint32 GXStamp=0x56584F47;
static int32 GXFormat(const FString& File) // UGenesisSave::Version, 0: there is no file
{
	TUniquePtr<IFileHandle> In(FPlatformFileManager::Get().GetPlatformFile().OpenRead(*File));
	if (!In) return 0;
	uint32 End[4];
	if (In->Size()<int64(sizeof(End))||!In->SeekFromEnd(-int64(sizeof(End)))||!In->Read(reinterpret_cast<uint8*>(End),sizeof(End))) return 1;
	return End[0]==GXStamp&&End[2]==GXMark?int32(End[1]):1;
}
static bool GXOlder(const FString& File) {const int32 Of=GXFormat(File);return Of>0&&Of<UGenesisSave::Newest&&GXWhole(File);} // one that an older game would open
static bool GXPut(const FString& File,const TArray<uint8>& Data) // out of the memory of the system, and read again
{
	{
		TUniquePtr<IFileHandle> Out(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*File));
		if (!Out||!Out->Write(Data.GetData(),Data.Num())||!Out->Flush(true)) return false;
	}
	TArray<uint8> Seen;
	return FFileHelper::LoadFileToArray(Seen,*File)&&Seen==Data;
}
static FString GXFree(const FString& Name) // that name, or with the first number nothing lies under: what is put aside here is never written over
{
	FString Out=Name;
	for (int32 N=2;UGenesisSession::HasSave(Out);N++) Out=Name+FString::Printf(TEXT("_%d"),N);
	return Out;
}
// The game as the older version left it stays as <name>_v1, where no version looks: whoever goes back to that version can have it again.
static bool GXKeepOld(const FString& Name)
{
	for (const TCHAR* Copy:GXCopies)
	{
		const FString File=GXFile(Name+Copy);
		if (!GXOlder(File)) continue;
		TArray<uint8> Was,Kept;
		if (!FFileHelper::LoadFileToArray(Was,*File)) return false;
		const FString Aside=Name+FString::Printf(TEXT("_v%d"),GXFormat(File));
		for (int32 N=1;;N++) // the last try may have come this far and no further
		{
			const FString To=GXFile(N>1?Aside+FString::Printf(TEXT("_%d"),N):Aside);
			if (!IFileManager::Get().FileExists(*To))
			{
				if (GXPut(To,Was)) return true;
				IFileManager::Get().Delete(*To,false,true,true);
				return false;
			}
			if (FFileHelper::LoadFileToArray(Kept,*To)&&Kept==Was) return true;
		}
	}
	return true;
}
bool UGenesisSession::WriteSave(const FString& To,TArray<uint8> Data) // runs beside the game: nothing of the world may be touched here
{
	if (IsNewer(To)) {SaveStop=TEXT("a save of a newer game lies in its place");return false;}
	if (!GXKeepOld(To)) {SaveStop=TEXT("the save of the older game could not be put aside");return false;}
	SaveStop=TEXT("the disk did not take the file");
	const uint32 Stamp[]={GXStamp,uint32(UGenesisSave::Newest)};
	Data.Append(reinterpret_cast<const uint8*>(Stamp),sizeof(Stamp));
	const uint32 End[]={GXMark,FCrc::MemCrc32(Data.GetData(),Data.Num())};
	Data.Append(reinterpret_cast<const uint8*>(End),sizeof(End));
	const FString Main=GXFile(To),New=GXFile(To+TEXT("_new")),Back=GXFile(To+TEXT("_backup"));
	FPlatformFileManager::Get().GetPlatformFile().CreateDirectoryTree(*FPaths::GetPath(New));
	if (!GXPut(New,Data)) return false;
	auto& Files=IFileManager::Get();
	// An older game takes the second copy when it cannot read the first, and would then write over both. So none of its files stays here.
	if (GXOlder(Main)||GXOlder(Back)) {if (!GXPut(Back,Data)) return false;}
	// The second copy stays for five minutes, so that both are not of the same moment, and only a whole file takes its place.
	else if (GXWhole(Main)&&(Files.GetFileAgeSeconds(*Back)>300||!GXWhole(Back))) Files.Move(*Back,*Main);
	if (Files.Move(*Main,*New)) return true;
	SaveStop=TEXT("the new file could not take the place of the old one");
	return false;
}
UGenesisSave* UGenesisSession::ReadSave(const FString& From,UGenesisCatalog* Book,FString* Took,float* Latest)
{
	UGenesisSave* Best=nullptr;
	if (IsNewer(From)) return nullptr; // nor an older copy beside it: the next save would go over the newer one
	for (const TCHAR* Copy:GXCopies)
		if (GXWhole(GXFile(From+Copy)))
			if (auto* Old=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromSlot(From+Copy,0)))
			{
				Old->Catalog=Book;
				if (!Old->Validate()) continue;
				if (Latest) *Latest=FMath::Max(*Latest,Old->Time);
				if (Best&&Best->Lost<=Old->Lost) continue;
				Best=Old;
				if (Took) *Took=From+Copy;
				if (!Best->Lost) break;
			}
	return Best;
}
// The file as it lies there goes under a name of its own before anything is written over it. Five are kept, and none is written over; the same file is not kept twice.
static bool GXPutAside(const FString& Name,const FString& File)
{
	TArray<uint8> Was,Kept;
	if (!FFileHelper::LoadFileToArray(Was,*GXFile(File))||!Was.ContainsByPredicate([](uint8 One){return One!=0;})) return false; // nothing but zeros holds no game
	for (int32 N=1;N<=5;N++)
	{
		const FString To=Name+TEXT("_damaged")+(N>1?FString::Printf(TEXT("_%d"),N):FString());
		if (!UGenesisSession::HasSave(To))
		{
			if (GXPut(GXFile(To),Was)) return true;
			IFileManager::Get().Delete(*GXFile(To),false,true,true);
			return false;
		}
		if (FFileHelper::LoadFileToArray(Kept,*GXFile(To),FILEREAD_Silent)&&Kept==Was) return true;
	}
	return false;
}
UGenesisSave* UGenesisSession::OpenSave(const FString& Name,UGenesisCatalog* Book)
{
	FString Took;
	float Latest=0;
	auto* Its=ReadSave(Name,Book,&Took,&Latest);
	if (!Its) return nullptr;
	if (Its->Lost)
	{
		const bool bAside=GXPutAside(Name,Took);
		WWNote(TEXT("the save %s was damaged: %d things or lines made no sense and are left out; the file as it was %s"),*Took,Its->Lost,bAside?TEXT("is put aside as _damaged"):TEXT("COULD NOT BE PUT ASIDE, or five are kept already"));
	}
	for (int32 I=0;I<FMath::Min(Its->LeftOut.Num(),60);I++) WWNote(TEXT("left out of the save: %s"),*Its->LeftOut[I]);
	// A damaged file that was passed over for an older one: what was played between the two is gone, so it is kept too, and he is told.
	auto& Files=IFileManager::Get();
	for (const TCHAR* Copy:GXCopies)
	{
		const FString Over=Name+Copy;
		if (Over==Took) break;
		if (!Files.FileExists(*GXFile(Over))) continue;
		const bool bWhole=GXWhole(GXFile(Over));
		const double Gone=bWhole&&Latest>Its->Time?double(Latest)-Its->Time:(Files.GetTimeStamp(*GXFile(Over))-Files.GetTimeStamp(*GXFile(Took))).GetTotalSeconds();
		if (Gone<1) continue; // written before the one that was taken
		Its->Older=FMath::Max(Its->Older,FMath::CeilToInt32(Gone/60));
		const bool bAside=GXPutAside(Name,Over); // its sum may be wrong by one byte: the next save would go over the only copy that could be mended
		WWNote(TEXT("the save %s is damaged and was passed over for %s, which is %.0f s older; it %s"),*Over,*Took,Gone,bAside?TEXT("is put aside as _damaged"):TEXT("COULD NOT BE PUT ASIDE, holds nothing but zeros, or five are kept already"));
	}
	return Its;
}
bool UGenesisSession::HasSave(const FString& Name)
{
	for (const TCHAR* Copy:GXCopies) if (IFileManager::Get().FileExists(*GXFile(Name+Copy))) return true;
	return false;
}
bool UGenesisSession::IsNewer(const FString& Name)
{
	for (const TCHAR* Copy:GXCopies) if (GXFormat(GXFile(Name+Copy))>UGenesisSave::Newest) return true;
	return false;
}
bool UGenesisSession::RenewSave(const FString& Name,UGenesisCatalog* Book)
{
	bool bOld=false;
	for (const TCHAR* Copy:GXCopies) bOld|=GXOlder(GXFile(Name+Copy));
	auto* Old=bOld?ReadSave(Name,Book):nullptr;
	if (!Old) return true; // nothing to do, or nothing that any game can read
	if (Old->Lost) return true; // it stays as it is until it is played (OpenSave)
	Old->Version=UGenesisSave::Newest;
	TArray<uint8> Data;
	return UGameplayStatics::SaveGameToMemory(Old,Data)&&WriteSave(Name,MoveTemp(Data));
}
void UGenesisSession::WipeSave(const FString& Name,UGenesisCatalog* Book)
{
	auto& Files=IFileManager::Get();
	if (IsNewer(Name)) {MoveSave(Name,GXFree(Name+TEXT("_newer")));return;}
	const auto* Old=HasSave(Name)?ReadSave(Name,Book):nullptr;
	const bool Lost=HasSave(Name)&&(!Old||Old->Lost);
	const FString Aside=Lost?GXFree(Name+TEXT("_damaged")):FString();
	for (const TCHAR* Copy:GXCopies)
		if (const FString File=GXFile(Name+Copy);Files.FileExists(*File))
		{
			if (Lost) Files.Move(*GXFile(Aside+Copy),*File);
			else Files.Delete(*File,false,true,true);
		}
}
void UGenesisSession::MoveSave(const FString& From,const FString& To)
{
	if (IsNewer(To)) return;
	auto& Files=IFileManager::Get();
	for (const TCHAR* Copy:GXCopies)
	{
		Files.Delete(*GXFile(To+Copy),false,true,true);
		if (Files.FileExists(*GXFile(From+Copy))) Files.Move(*GXFile(To+Copy),*GXFile(From+Copy));
	}
}
void UGenesisSession::CopySave(const FString& From,const FString& To)
{
	if (IsNewer(To)) return;
	auto& Files=IFileManager::Get();
	for (const TCHAR* Copy:GXCopies)
	{
		Files.Delete(*GXFile(To+Copy),false,true,true);
		if (Files.FileExists(*GXFile(From+Copy))) Files.Copy(*GXFile(To+Copy),*GXFile(From+Copy));
	}
}
FGXKept UGenesisSession::PeekSave(const FString& Name,UGenesisCatalog* Book)
{
	static TMap<FString,FGXKept> Known; // a big world takes long to read, and there are thirty-two files to look at
	FGXKept Now;
	for (const TCHAR* Copy:GXCopies)
		if (const FString File=GXFile(Name+Copy);IFileManager::Get().FileExists(*File))
		{
			Now.bAny=true;
			Now.When=FMath::Max(Now.When,IFileManager::Get().GetTimeStamp(*File));
		}
	if (!Now.bAny) {Known.Remove(Name);return Now;}
	if (const auto* Was=Known.Find(Name);Was&&Was->When==Now.When) return *Was;
	if (const auto* Old=ReadSave(Name,Book)) {Now.bWhole=true;Now.Era=Old->Era;Now.Mode=Old->Mode;Now.Time=Old->Time;Now.Played=Old->Played<0?Old->Time:Old->Played;for (const auto& P:Old->Guests) Now.Mates.Add({P.Name,P.Seen,P.Together});}
	else Now.bNewer=IsNewer(Name);
	if ((FDateTime::UtcNow()-Now.When).GetTotalSeconds()<3) {Known.Remove(Name);return Now;} // the disk tells time in whole seconds: it may be written once more in this one
	return Known.Add(Name,Now);
}
// dev, part of -gxcamptest: a save that the power cut off, on a slot of its own.
int32 UGenesisSession::DiskTest()
{
	int32 Fail=0;
	auto Expect=[&](bool Good,const TCHAR* What){UE_LOG(LogTemp,Display,TEXT("GENESIS DISK %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),What);Fail+=!Good;};
	const FString Name=TEXT("Genesis_DiskTest");
	const FString Aside=Name+TEXT("_damaged"),Second=SlotFile(Name,2);
	auto Clean=[&]{for (const FString& Of:{Name,Aside,Second}) for (const TCHAR* Copy:GXCopies) IFileManager::Get().Delete(*GXFile(Of+Copy),false,true,true);};
	Clean();
	auto* Try=NewObject<UGenesisSave>(this);
	Try->Catalog=S->Catalog;
	Try->Version=UGenesisSave::Newest;
	TArray<uint8> Data;
	auto Put=[&](int32 Time){Try->Time=Time;return UGameplayStatics::SaveGameToMemory(Try,Data)&&WriteSave(Name,Data);};
	auto SeenOf=[&](const FString& Of){const auto* Old=ReadSave(Of,S->Catalog);return Old?FMath::RoundToInt32(Old->Time):-1;};
	auto Seen=[&]{return SeenOf(Name);};
	auto Cut=[&](const TCHAR* Copy){TArray<uint8> Zero;Zero.SetNumZeroed(Data.Num());FFileHelper::SaveArrayToFile(Zero,*GXFile(Name+Copy));};
	Expect(Put(100)&&Put(200)&&Put(300)&&Seen()==300,TEXT("the last of three saves is read"));
	Cut(TEXT(""));
	Expect(Seen()==100,TEXT("a main file of zeros: the older copy is read"));
	Expect(Put(400)&&Seen()==400,TEXT("and it saves again"));
	Cut(TEXT(""));
	Expect(Seen()==100,TEXT("the zeros did not take the place of the older copy"));
	FFileHelper::SaveArrayToFile(Data,*GXFile(Name+TEXT("_new")));
	Expect(Seen()==400,TEXT("cut off before the last step: the new file is read"));
	TArray<uint8> Torn;
	if (FFileHelper::LoadFileToArray(Torn,*GXFile(Name+TEXT("_backup")))) FMemory::Memzero(Torn.GetData()+Torn.Num()/2,64);
	FFileHelper::SaveArrayToFile(Torn,*GXFile(Name+TEXT("_backup")));
	Cut(TEXT("_new"));
	Expect(Seen()==-1,TEXT("zeros in the middle are found out"));
	Cut(TEXT("_backup"));
	Expect(Seen()==-1&&HasSave(Name),TEXT("all of them zeros: nothing is read, and the game knows that there was one"));
	WipeSave(Name,S->Catalog);
	Expect(!HasSave(Name)&&HasSave(Aside),TEXT("a new game puts the damaged files aside"));
	Cut(TEXT(""));WipeSave(Name,S->Catalog);
	Expect(HasSave(Aside)&&HasSave(Aside+TEXT("_2")),TEXT("and the next damaged ones beside them, not over them"));
	for (const TCHAR* Copy:GXCopies) IFileManager::Get().Delete(*GXFile(Aside+TEXT("_2")+Copy),false,true,true);
	Clean();
	Expect(Put(500)&&Seen()==500,TEXT("the new game saves"));
	WipeSave(Name,S->Catalog);
	Expect(!HasSave(Name)&&!HasSave(Aside),TEXT("a save that can be read is wiped"));
	Put(9000);MoveSave(Name,Second);
	Expect(!HasSave(Name)&&SeenOf(Second)==9000,TEXT("a game is moved into the second place"));
	Put(7000);
	Expect(Seen()==7000&&SeenOf(Second)==9000,TEXT("two places do not touch each other"));
	Expect(PeekSave(Second,S->Catalog).bWhole&&PeekSave(Second,S->Catalog).Time==9000,TEXT("the page shows what lies there"));
	CopySave(Name,Second);
	Expect(Seen()==7000&&SeenOf(Second)==7000,TEXT("a copy leaves the first where it is"));
	WipeSave(Second,S->Catalog);
	Expect(Seen()==7000&&!PeekSave(Second,S->Catalog).bAny,TEXT("an emptied place is empty, the other is not"));
	TSet<FString> Names;
	for (int32 N=1;N<=SlotCount;N++) Names.Add(SlotFile(Name,N));
	Expect(Names.Num()==SlotCount&&Names.Contains(Name),TEXT("sixteen places, and the first is the file of old"));
	Clean();
	// Files of an older game and of a newer one, as those would write them.
	const FString Kept1=Name+TEXT("_v1"),Later=Name+TEXT("_newer");
	auto CleanAll=[&]{Clean();for (const FString& Of:{Kept1,Kept1+TEXT("_2"),Later,Later+TEXT("_2")}) for (const TCHAR* Copy:GXCopies) IFileManager::Get().Delete(*GXFile(Of+Copy),false,true,true);};
	auto Lay=[&](const TCHAR* Copy,int32 Of,int32 Time)
	{
		Try->Version=Of;Try->Time=Time;
		TArray<uint8> Raw;
		UGameplayStatics::SaveGameToMemory(Try,Raw);
		if (const uint32 Stamp[]={GXStamp,uint32(Of)};Of>1) Raw.Append(reinterpret_cast<const uint8*>(Stamp),sizeof(Stamp));
		const uint32 End[]={GXMark,FCrc::MemCrc32(Raw.GetData(),Raw.Num())};
		Raw.Append(reinterpret_cast<const uint8*>(End),sizeof(End));
		FFileHelper::SaveArrayToFile(Raw,*GXFile(Name+Copy));
		Try->Version=UGenesisSave::Newest;
	};
	auto OldOpens=[&](const FString& Of) // what a game up to 0.9.2 does: the first whole copy that says 1
	{
		for (const TCHAR* Copy:GXCopies)
			if (GXWhole(GXFile(Of+Copy)))
				if (const auto* Old=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromSlot(Of+Copy,0));Old&&Old->Version==1) return true;
		return false;
	};
	CleanAll();
	Lay(TEXT(""),1,1200);Lay(TEXT("_backup"),1,1100);
	Expect(Seen()==1200&&OldOpens(Name)&&!HasSave(Kept1),TEXT("a save of the older game is read, and reading changes nothing"));
	Expect(Put(1300)&&Seen()==1300,TEXT("and it is saved in the new way"));
	Expect(!OldOpens(Name)&&HasSave(Name),TEXT("the older game finds a file there and none it can open, not even the second copy"));
	Expect(SeenOf(Kept1)==1200&&OldOpens(Kept1),TEXT("what the older game had written is kept, and it could open that"));
	Cut(TEXT(""));
	Expect(Seen()==1300,TEXT("there is a second copy from the first save on"));
	Expect(Put(1400)&&SeenOf(Kept1)==1200&&!HasSave(Kept1+TEXT("_2")),TEXT("the next save keeps nothing more"));
	CleanAll();
	Lay(TEXT(""),1,1200);
	Expect(RenewSave(Name,S->Catalog)&&Seen()==1200&&!OldOpens(Name)&&SeenOf(Kept1)==1200,TEXT("a save is made new without being played"));
	Lay(TEXT(""),1,300);IFileManager::Get().Delete(*GXFile(Name+TEXT("_backup")),false,true,true);
	Expect(Put(400)&&SeenOf(Kept1)==1200&&SeenOf(Kept1+TEXT("_2"))==300,TEXT("another game of the older version is kept beside the first"));
	CleanAll();
	Put(1500);Lay(TEXT(""),UGenesisSave::Newest+1,1600);
	Expect(Seen()==-1&&PeekSave(Name,S->Catalog).bNewer,TEXT("a save of a newer game is not read, nor the older copy beside it"));
	Expect(!Put(1700)&&IsNewer(Name),TEXT("and not written over"));
	Lay(TEXT("_new"),UGenesisSave::Newest+1,1600);
	MoveSave(Second,Name);CopySave(Second,Name);
	Expect(IsNewer(Name),TEXT("nor does another place take its file away"));
	WipeSave(Name,S->Catalog);
	Expect(!HasSave(Name)&&IsNewer(Later),TEXT("a new game in its place puts it aside"));
	Lay(TEXT(""),UGenesisSave::Newest+1,1800);WipeSave(Name,S->Catalog);
	Expect(IsNewer(Later)&&IsNewer(Later+TEXT("_2")),TEXT("and a second one does not take the place of the first"));
	CleanAll();
	// Files that are whole and hold something that makes no sense.
	{
		auto Asides=[&]{int32 N=HasSave(Aside);for (int32 I=2;I<12;I++) N+=HasSave(Aside+FString::Printf(TEXT("_%d"),I));return N;};
		auto CleanMore=[&]{CleanAll();for (int32 I=2;I<12;I++) for (const TCHAR* Copy:GXCopies) IFileManager::Get().Delete(*GXFile(Aside+FString::Printf(TEXT("_%d"),I)+Copy),false,true,true);};
		auto Fill=[&](const char* Kind,int32 Bad){Try->Units.Reset();for (int32 I=0;I<=Bad;I++){auto& U=Try->Units.AddDefaulted_GetRef();U.Kind=I?FName(Kind):FName("Pole");U.Id=I?1:7;if (I) U.Input.Add({"Wood",4});}if (Bad) Try->Units[1].Id=7;};
		CleanMore();
		Fill("Pole",1);Lay(TEXT(""),UGenesisSave::Newest,2000);
		Fill("Pole",0);Lay(TEXT("_backup"),UGenesisSave::Newest,1900);
		const auto* Got=OpenSave(Name,S->Catalog);
		Expect(Got&&Got->Time==1900&&!Got->Lost&&Got->Units.Num()==1&&Got->Older==2&&Asides()==1,TEXT("a second copy that is whole goes before a first one that has lost something, which is put aside, and it is known how much play was in it"));
		CleanMore();
		Fill("Pole",0);Lay(TEXT("_backup"),UGenesisSave::Newest,1900);Lay(TEXT(""),UGenesisSave::Newest,2000);
		IFileManager::Get().SetTimeStamp(*GXFile(Name+TEXT("_backup")),FDateTime::UtcNow()-FTimespan::FromMinutes(2));
		TArray<uint8> Bit;
		if (FFileHelper::LoadFileToArray(Bit,*GXFile(Name))) Bit[Bit.Num()/2]^=1;
		FFileHelper::SaveArrayToFile(Bit,*GXFile(Name));
		Got=OpenSave(Name,S->Catalog);
		Expect(Got&&Got->Time==1900&&Got->Older>=2&&Asides()==1,TEXT("a newer file whose sum is wrong is put aside too before anything is written over it"));
		CleanMore();
		Fill("Nothing",2);Lay(TEXT(""),UGenesisSave::Newest,2000);
		Fill("Pole",1);Lay(TEXT("_backup"),UGenesisSave::Newest,1900);
		TArray<uint8> Was,Twin1;
		FFileHelper::LoadFileToArray(Was,*GXFile(Name+TEXT("_backup")));
		Expect(PeekSave(Name,S->Catalog).bWhole&&!Asides(),TEXT("looking at a damaged game puts nothing aside"));
		Got=OpenSave(Name,S->Catalog);
		Expect(Got&&Got->Time==1900&&Got->Lost==1&&Got->Units.Num()==1&&WWStacks::Count(Got->Bag,"Wood")==4,TEXT("of two damaged ones the one that lost least is taken, and what was inside is in the pack"));
		Expect(Asides()==2&&FFileHelper::LoadFileToArray(Twin1,*GXFile(Aside))&&Twin1==Was,TEXT("and both are put aside as they were, the one that was taken first"));
		OpenSave(Name,S->Catalog);
		Expect(Asides()==2,TEXT("the same ones not twice"));
		IFileManager::Get().Delete(*GXFile(Name+TEXT("_backup")),false,true,true);
		Fill("Nothing",1);Lay(TEXT(""),UGenesisSave::Newest,2100);
		Got=OpenSave(Name,S->Catalog);
		Expect(Got&&Got->Time==2100&&Got->Lost==1&&Got->LeftOut.Num()==1&&Got->LeftOut[0].StartsWith(TEXT("Nothing"))&&WWStacks::Count(Got->Bag,"Wood")==4&&!Got->Older&&Asides()==3,TEXT("a thing the catalogue does not know is left out and named, and the file kept beside the first"));
		for (int32 I=0;I<5;I++) {Lay(TEXT(""),UGenesisSave::Newest,2200+I);OpenSave(Name,S->Catalog);}
		Expect(Asides()==5&&FFileHelper::LoadFileToArray(Twin1,*GXFile(Aside))&&Twin1==Was,TEXT("five are kept, and the first is still the first"));
		Try->Units.Reset();
		CleanMore();
	}
	// A disk that takes nothing: a folder lies where the new file should go. What the player reads must not say that it is saved.
	{
		const FString Was=Slot,Wall=GXFile(SlotFile(Name,SlotNo)+TEXT("_new")),Said=Toast;
		const bool Keeps=NoSave;const float Long=ToastTime;
		const FVector At=S->SavedAt;const FRotator View=S->SavedView;const float Time=S->SavedTime;
		Save(true); // whatever is still being written is not meant here
		Slot=Name;NoSave=false;
		IFileManager::Get().MakeDirectory(*(Wall/TEXT("in the way")),true);
		Toast.Reset();Command(13);
		Expect(Toast.Contains(Tr(TEXT("Saxlanılmadı"),TEXT("Not saved"),TEXT("Kaydedilemedi")))&&!HasSave(SlotFile(Name,SlotNo)),TEXT("a save by hand that fails is not called saved"));
		Toast.Reset();bTellSave=Save();for (int32 I=0;I<400&&bTellSave;I++) {FPlatformProcess::Sleep(.01f);SaveTick();}
		Expect(Toast.Contains(Tr(TEXT("Saxlanılmadı"),TEXT("Not saved"),TEXT("Kaydedilemedi"))),TEXT("nor is an automatic one"));
		Expect(bSaveBad,TEXT("the pause page says so"));
		Expect(Save(true,TEXT(""),SlotNo==16?1:SlotNo+1)&&bSaveBad,TEXT("the game written into another place does not make its own place good"));
		for (const TCHAR* Copy:GXCopies) IFileManager::Get().Delete(*GXFile(SlotFile(Name,SlotNo==16?1:SlotNo+1)+Copy),false,true,true);
		IFileManager::Get().DeleteDirectory(*Wall,false,true);
		Toast.Reset();bTellSave=Save();for (int32 I=0;I<400&&bTellSave;I++) {FPlatformProcess::Sleep(.01f);SaveTick();}
		Expect(Toast.Contains(Tr(TEXT("Avtomatik"),TEXT("Saved auto"),TEXT("Otomatik")))&&HasSave(SlotFile(Name,SlotNo)),TEXT("one that lies on the disk is"));
		Slot=Was;NoSave=Keeps;Toast=Said;ToastTime=Long;S->SavedAt=At;S->SavedView=View;S->SavedTime=Time;
		for (const TCHAR* Copy:GXCopies) IFileManager::Get().Delete(*GXFile(SlotFile(Name,SlotNo)+Copy),false,true,true);
	}
	return Fail;
}
