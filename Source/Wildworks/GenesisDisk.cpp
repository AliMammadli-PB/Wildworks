// The saved game on the disk. It is written so that a power cut leaves the old file or the new one, never an empty one:
// into a file of its own, out of the memory of the system, read again, and only then under the name the game looks for.
#include "GenesisSession.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformFileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

static FString GXFile(const FString& Name) {return FPaths::ProjectSavedDir()/TEXT("SaveGames")/Name+TEXT(".sav");}
static const TCHAR* GXCopies[]={TEXT(""),TEXT("_new"),TEXT("_backup")}; // in the order they are looked at
// A file that lost its power halfway is as long as it should be and holds zeros, to its end or from its start.
static bool GXWhole(const FString& File)
{
	TArray<uint8> Data;
	if (!FFileHelper::LoadFileToArray(Data,*File,FILEREAD_Silent)||Data.Num()<64||FMemory::Memcmp(Data.GetData(),"GVAS",4)!=0) return false;
	for (int32 I=Data.Num()-64;I<Data.Num();I++) if (Data[I]) return true;
	return false;
}
bool UGenesisSession::WriteSave(const FString& To,const TArray<uint8>& Data) // runs beside the game: nothing of the world may be touched here
{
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
// dev, part of -gxcamptest: a save that the power cut off, on a slot of its own.
int32 UGenesisSession::DiskTest()
{
	int32 Fail=0;
	auto Expect=[&](bool Good,const TCHAR* What){UE_LOG(LogTemp,Display,TEXT("GENESIS DISK %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),What);Fail+=!Good;};
	const FString Name=TEXT("Genesis_DiskTest");
	const FString Aside=Name+TEXT("_damaged");
	auto Clean=[&]{for (const FString& Of:{Name,Aside}) for (const TCHAR* Copy:GXCopies) IFileManager::Get().Delete(*GXFile(Of+Copy),false,true,true);};
	Clean();
	auto* Try=NewObject<UGenesisSave>(this);
	Try->Catalog=S->Catalog;
	TArray<uint8> Data;
	auto Put=[&](int32 Time){Try->Time=Time;return UGameplayStatics::SaveGameToMemory(Try,Data)&&WriteSave(Name,Data);};
	auto Seen=[&]{const auto* Old=ReadSave(Name,S->Catalog);return Old?FMath::RoundToInt32(Old->Time):-1;};
	auto Cut=[&](const TCHAR* Copy){TArray<uint8> Zero;Zero.SetNumZeroed(Data.Num());FFileHelper::SaveArrayToFile(Zero,*GXFile(Name+Copy));};
	Expect(Put(100)&&Put(200)&&Put(300)&&Seen()==300,TEXT("the last of three saves is read"));
	Cut(TEXT(""));
	Expect(Seen()==100,TEXT("a main file of zeros: the older copy is read"));
	Expect(Put(400)&&Seen()==400,TEXT("and it saves again"));
	Cut(TEXT(""));
	Expect(Seen()==100,TEXT("the zeros did not take the place of the older copy"));
	FFileHelper::SaveArrayToFile(Data,*GXFile(Name+TEXT("_new")));
	Expect(Seen()==400,TEXT("cut off before the last step: the new file is read"));
	Cut(TEXT("_new"));Cut(TEXT("_backup"));
	Expect(Seen()==-1&&HasSave(Name),TEXT("all of them zeros: nothing is read, and the game knows that there was one"));
	WipeSave(Name,S->Catalog);
	Expect(!HasSave(Name)&&HasSave(Aside),TEXT("a new game puts the damaged files aside"));
	Clean();
	Expect(Put(500)&&Seen()==500,TEXT("the new game saves"));
	WipeSave(Name,S->Catalog);
	Expect(!HasSave(Name)&&!HasSave(Aside),TEXT("a save that can be read is wiped"));
	return Fail;
}
