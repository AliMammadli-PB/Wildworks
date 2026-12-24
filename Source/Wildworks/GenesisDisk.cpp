// The saved game on the disk. It is written so that a power cut leaves the old file or the new one, never an empty one:
// into a file of its own, out of the memory of the system, read again, and only then under the name the game looks for.
#include "GenesisSession.h"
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
bool UGenesisSession::WriteSave(const FString& To,TArray<uint8> Data) // runs beside the game: nothing of the world may be touched here
{
	const uint32 End[]={GXMark,FCrc::MemCrc32(Data.GetData(),Data.Num())};
	Data.Append(reinterpret_cast<const uint8*>(End),sizeof(End));
	const FString Main=GXFile(To),New=GXFile(To+TEXT("_new")),Back=GXFile(To+TEXT("_backup"));
	auto& Disk=FPlatformFileManager::Get().GetPlatformFile();
	Disk.CreateDirectoryTree(*FPaths::GetPath(New));
	{
		TUniquePtr<IFileHandle> Out(Disk.OpenWrite(*New));
		if (!Out||!Out->Write(Data.GetData(),Data.Num())||!Out->Flush(true)) return false;
	}
	TArray<uint8> Seen;
	if (!FFileHelper::LoadFileToArray(Seen,*New)||Seen!=Data) return false;
	auto& Files=IFileManager::Get();
	// The second copy stays for five minutes, so that both are not of the same moment, and only a whole file takes its place.
	if (GXWhole(Main)&&(Files.GetFileAgeSeconds(*Back)>300||!GXWhole(Back))) Files.Move(*Back,*Main);
	return Files.Move(*Main,*New);
}
UGenesisSave* UGenesisSession::ReadSave(const FString& From,UGenesisCatalog* Book)
{
	for (const TCHAR* Copy:GXCopies)
		if (GXWhole(GXFile(From+Copy)))
			if (auto* Old=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromSlot(From+Copy,0)))
			{
				Old->Catalog=Book;
				if (Old->Validate()) return Old;
			}
	return nullptr;
}
bool UGenesisSession::HasSave(const FString& Name)
{
	for (const TCHAR* Copy:GXCopies) if (IFileManager::Get().FileExists(*GXFile(Name+Copy))) return true;
	return false;
}
void UGenesisSession::WipeSave(const FString& Name,UGenesisCatalog* Book)
{
	auto& Files=IFileManager::Get();
	const bool Lost=HasSave(Name)&&!ReadSave(Name,Book);
	for (const TCHAR* Copy:GXCopies)
		if (const FString File=GXFile(Name+Copy);Files.FileExists(*File))
		{
			if (Lost) Files.Move(*GXFile(Name+TEXT("_damaged")+Copy),*File);
			else Files.Delete(*File,false,true,true);
		}
}
// One game is laid aside whenever a new one begins, so that no press of a button takes away hours of play.
void UGenesisSession::MoveSave(const FString& From,const FString& To)
{
	auto& Files=IFileManager::Get();
	for (const TCHAR* Copy:GXCopies)
	{
		Files.Delete(*GXFile(To+Copy),false,true,true);
		if (Files.FileExists(*GXFile(From+Copy))) Files.Move(*GXFile(To+Copy),*GXFile(From+Copy));
	}
}
void UGenesisSession::PutAside(const FString& Name,UGenesisCatalog* Book)
{
	const FString Aside=Name+TEXT("_previous");
	const auto* Old=ReadSave(Name,Book);
	const bool bDrop=!Old||(Old->Time<GXBarelyPlayed&&ReadSave(Aside,Book)); // begun and left again: the longer one before it stays
	for (const TCHAR* Of:{TEXT(""),TEXT("_BeforeDeparture")})
		if (bDrop) WipeSave(Name+Of,Book);
		else MoveSave(Name+Of,Aside+Of);
}
void UGenesisSession::SwapSave(const FString& Name) // the one laid aside and the present one change places
{
	for (const TCHAR* Of:{TEXT(""),TEXT("_BeforeDeparture")})
	{
		MoveSave(Name+Of,Name+TEXT("_swap")+Of);
		MoveSave(Name+TEXT("_previous")+Of,Name+Of);
		MoveSave(Name+TEXT("_swap")+Of,Name+TEXT("_previous")+Of);
	}
}
// dev, part of -gxcamptest: a save that the power cut off, on a slot of its own.
int32 UGenesisSession::DiskTest()
{
	int32 Fail=0;
	auto Expect=[&](bool Good,const TCHAR* What){UE_LOG(LogTemp,Display,TEXT("GENESIS DISK %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),What);Fail+=!Good;};
	const FString Name=TEXT("Genesis_DiskTest");
	const FString Aside=Name+TEXT("_damaged"),Before=Name+TEXT("_previous");
	auto Clean=[&]{for (const FString& Of:{Name,Aside,Before}) for (const TCHAR* Copy:GXCopies) IFileManager::Get().Delete(*GXFile(Of+Copy),false,true,true);};
	Clean();
	auto* Try=NewObject<UGenesisSave>(this);
	Try->Catalog=S->Catalog;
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
	Clean();
	Expect(Put(500)&&Seen()==500,TEXT("the new game saves"));
	WipeSave(Name,S->Catalog);
	Expect(!HasSave(Name)&&!HasSave(Aside),TEXT("a save that can be read is wiped"));
	Put(9000);PutAside(Name,S->Catalog);
	Expect(!HasSave(Name)&&SeenOf(Before)==9000,TEXT("a new game lays the old one aside"));
	Put(60);PutAside(Name,S->Catalog);
	Expect(!HasSave(Name)&&SeenOf(Before)==9000,TEXT("a minute of play does not take its place"));
	Put(7000);SwapSave(Name);
	Expect(Seen()==9000&&SeenOf(Before)==7000,TEXT("the two change places"));
	PutAside(Name,S->Catalog);
	Expect(!HasSave(Name)&&SeenOf(Before)==9000,TEXT("the one played last is the one kept"));
	Clean();
	return Fail;
}
