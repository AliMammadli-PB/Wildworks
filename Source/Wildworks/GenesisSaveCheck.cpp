#include "GenesisSaveCheck.h"
#include "GenesisSession.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"

int32 UGenesisSaveCheckCommandlet::Main(const FString& Params)
{
	int32 Fail=0;
#if WITH_EDITOR
	const FString Dir=FPaths::ProjectSavedDir()/TEXT("SaveGames");
	if (!Dir.Contains(TEXT("Saved_check"))) {UE_LOG(LogTemp,Error,TEXT("GENESIS SAVES: only with -saveddirsuffix=check, on copies"));return 1;}
	auto* Book=LoadObject<UGenesisCatalog>(nullptr,TEXT("/Game/Genesis/Catalog.Catalog"));
	if (!Book) {UE_LOG(LogTemp,Error,TEXT("GENESIS SAVES: no catalogue"));return 1;}
	const auto Sum=[](const TArray<FWWStack>& Of){int32 N=0;for (const auto& T:Of) N+=T.Count;return N;};
	const auto Tell=[&](const UGenesisSave& S)
	{
		int32 Inside=0;
		for (const auto& U:S.Units) Inside+=Sum(U.Output)+Sum(U.Input);
		return FString::Printf(TEXT("era %d, mode %d, %.0f s, bag %d, %d units with %d things, %d links, %d plans, %d drops, %d felled, %d milestones, heard %d"),S.Era,S.Mode,S.Time,
			Sum(S.Bag),S.Units.Num(),Inside,S.Links.Num(),S.Sites.Num(),S.Drops.Num(),S.Cut.Num(),S.Milestones.Num(),S.Heard);
	};
	TArray<FString> Names;
	IFileManager::Get().FindFiles(Names,*(Dir/TEXT("*.sav")),true,false);
	Names.Sort();
	for (const FString& Name:Names)
	{
		const FString Of=FPaths::GetBaseFilename(Name);
		if (Of.EndsWith(TEXT("_new"))||Of.EndsWith(TEXT("_backup"))||Of.Contains(TEXT("_v1"))||Of.Contains(TEXT("_v2"))) continue;
		auto* Was=UGenesisSession::ReadSave(Of,Book);
		if (!Was) {Fail++;UE_LOG(LogTemp,Display,TEXT("GENESIS SAVES FAIL %s: cannot be read"),*Of);continue;}
		const int32 From=Was->Version;
		const FString Before=Tell(*Was);
		const bool bWritten=UGenesisSession::RenewSave(Of,Book);
		const auto* Now=UGenesisSession::ReadSave(Of,Book);
		const FString After=Now?Tell(*Now):FString(TEXT("gone"));
		const bool bKept=From>=UGenesisSave::Newest||UGenesisSession::HasSave(Of+FString::Printf(TEXT("_v%d"),From));
		const bool Good=bWritten&&Before==After&&bKept&&Now->Version==UGenesisSave::Newest;
		Fail+=!Good;
		UE_LOG(LogTemp,Display,TEXT("GENESIS SAVES %s %s: version %d, %s%s%s"),Good?TEXT("ok"):TEXT("FAIL"),*Of,From,*Before,Before==After?TEXT(""):*(TEXT("  AFTERWARDS  ")+After),
			bKept?TEXT(""):TEXT("  the older file was not kept"));
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS SAVES: %d files looked at, %d failed"),Names.Num(),Fail);
#endif
	return Fail;
}
