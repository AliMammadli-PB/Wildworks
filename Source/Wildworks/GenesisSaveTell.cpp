#include "GenesisSaveTell.h"
#include "GenesisSession.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UObject/UnrealType.h"

#if WITH_EDITOR
static bool GXTellPlain(const FStructProperty* P) {const FName N=P->Struct->GetFName();return N=="Vector"||N=="Rotator"||N=="Vector4";}
static void GXTellField(const FProperty* P,const void* At,const FString& Path,TArray<FString>& Out)
{
	if (const auto* Row=CastField<FArrayProperty>(P))
	{
		FScriptArrayHelper All(Row,At);
		Out.Add(FString::Printf(TEXT("%s.Num=%d"),*Path,All.Num()));
		for (int32 I=0;I<All.Num();I++) GXTellField(Row->Inner,All.GetRawPtr(I),FString::Printf(TEXT("%s[%d]"),*Path,I),Out);
		return;
	}
	if (const auto* Part=CastField<FStructProperty>(P);Part&&!GXTellPlain(Part))
	{
		for (TFieldIterator<FProperty> It(Part->Struct);It;++It)
			if (!It->HasAnyPropertyFlags(CPF_Transient)) GXTellField(*It,It->ContainerPtrToValuePtr<void>(At),Path+TEXT(".")+It->GetName(),Out);
		return;
	}
	FString Text;
	P->ExportTextItem_Direct(Text,At,nullptr,nullptr,PPF_None);
	Out.Add(Path+TEXT("=")+Text);
}
// Something else than nothing in every field, and not the same twice.
static void GXTellFill(const FProperty* P,void* At,const TArray<FName>& Names,int32& N)
{
	N++;
	if (const auto* Row=CastField<FArrayProperty>(P))
	{
		FScriptArrayHelper All(Row,At);
		All.EmptyAndAddValues(3);
		for (int32 I=0;I<3;I++) GXTellFill(Row->Inner,All.GetRawPtr(I),Names,N);
	}
	else if (const auto* Part=CastField<FStructProperty>(P))
	{
		if (Part->Struct->GetFName()=="Vector") *static_cast<FVector*>(At)=FVector(N*10+1,N*7+2,N+3);
		else if (Part->Struct->GetFName()=="Rotator") *static_cast<FRotator*>(At)=FRotator(N%60+.5,N%170+.25,0);
		else if (Part->Struct->GetFName()=="Vector4") *static_cast<FVector4*>(At)=FVector4(N*10+1,N*7+2,N+3,N%170);
		else for (TFieldIterator<FProperty> It(Part->Struct);It;++It)
			if (!It->HasAnyPropertyFlags(CPF_Transient)) GXTellFill(*It,It->ContainerPtrToValuePtr<void>(At),Names,N);
	}
	else if (const auto* Yes=CastField<FBoolProperty>(P)) Yes->SetPropertyValue(At,true);
	else if (const auto* Name=CastField<FNameProperty>(P)) Name->SetPropertyValue(At,Names[N%Names.Num()]);
	else if (const auto* Number=CastField<FNumericProperty>(P))
	{
		if (Number->IsFloatingPoint()) Number->SetFloatingPointPropertyValue(At,N%400+.5);
		else Number->SetIntPropertyValue(At,int64(1+N%100));
	}
}
static bool GXTellMake(UGenesisCatalog* Book,int32 Age)
{
	auto* S=NewObject<UGenesisSave>();
	S->Catalog=Book;
	TArray<FName> Names;
	for (const auto& D:Book->Entries) Names.Add(D.Item);
	int32 N=Age*1000;
	for (TFieldIterator<FProperty> It(UGenesisSave::StaticClass(),EFieldIteratorFlags::ExcludeSuper);It;++It)
		if (!It->HasAnyPropertyFlags(CPF_Transient)) GXTellFill(*It,It->ContainerPtrToValuePtr<void>(S),Names,N);
	// What has to hang together, as the game itself would have it.
	S->Version=1;S->Era=Age;S->NextId=100000;S->Mode=Age%3;S->CostX=2;S->PowerX=3;S->Path=Age==8?2:0;S->Heard=Age+1;
	S->Milestones.Add("Genesis");
	S->EraAt.Reset();for (int32 I=0;I<10;I++) S->EraAt.Add(I<=Age?float(I*500):0.f);
	S->Gifts={1,2,1,2};
	S->Bag.Reset();for (int32 I=0;I<Names.Num();I++) {auto& T=S->Bag.AddDefaulted_GetRef();T.Item=Names[I];T.Count=1+I;}
	for (int32 I=0;I<S->Drops.Num();I++) {auto& D=S->Drops[I];D.Id=90000+I;D.Parent=0;D.Mark=1;D.Upgrade=false;}
	const FProperty* One=FindFProperty<FArrayProperty>(UGenesisSave::StaticClass(),TEXT("Units"))->Inner;
	const FProperty* Tie=FindFProperty<FArrayProperty>(UGenesisSave::StaticClass(),TEXT("Links"))->Inner;
	S->Units.Reset();S->Links.Reset();
	for (int32 I=0;I<Names.Num();I++)
	{
		auto& U=S->Units.AddDefaulted_GetRef();
		GXTellFill(One,&U,Names,N);
		U.Id=I+1;U.Kind=Names[I];U.Parent=I%4?0:I;U.Mark=1+I%3;U.Upgrade=false;U.Route=I%3;U.Rich=1;U.Progress=.5f;
		U.Ore=FName("IronOre");U.Recipe=NAME_None;U.Tripped=I%2==0;U.Held=I%5==0;U.Open=I%3==0;U.Light=I%7==0;
		for (const auto& D:Book->Entries) if (D.Machine==U.Kind) {U.Recipe=D.Item;break;}
	}
	const FName Ways[]={"Belt","Belt2","Belt3","Pipe","Wire","Air","Ropeway"};
	for (int32 I=1;I<Names.Num();I++)
	{
		const FName K=Ways[I%7];
		if (!Names.Contains(K)) continue;
		auto& L=S->Links.AddDefaulted_GetRef();
		GXTellFill(Tie,&L,Names,N);
		L.From=I;L.To=I+1;L.Kind=K;L.Cargo=NAME_None;L.Length=600;L.Out=I%3;L.In=I%2;L.Travel=float(I%5);
		L.Fluid=K=="Pipe"?FName("Water"):NAME_None;L.Fill=K=="Pipe"?5.5f:0;L.Draw=K=="Pipe"?.25f:0;L.Drip=K=="Pipe"?.75f:0;
		if (K=="Pipe"||K=="Wire") L.Load.Reset();
		for (int32 J=0;J<L.Load.Num();J++) L.Load[J].At=float(500-J*150);
	}
	TArray<uint8> Data;
	return UGameplayStatics::SaveGameToMemory(S,Data)&&UGenesisSession::WriteSave(FString::Printf(TEXT("Made_era%d"),Age),MoveTemp(Data));
}
#endif
int32 UGenesisSaveTellCommandlet::Main(const FString& Params)
{
	int32 Fail=0;
#if WITH_EDITOR
	const FString Dir=FPaths::ProjectSavedDir()/TEXT("SaveGames");
	if (!Dir.Contains(TEXT("Saved_check"))) {UE_LOG(LogTemp,Error,TEXT("GENESIS TELL: only with -saveddirsuffix=check, on copies"));return 1;}
	auto* Book=LoadObject<UGenesisCatalog>(nullptr,TEXT("/Game/Genesis/Catalog.Catalog"));
	if (!Book) {UE_LOG(LogTemp,Error,TEXT("GENESIS TELL: no catalogue"));return 1;}
	FString Tag=TEXT("tell");
	FParse::Value(*Params,TEXT("tag="),Tag);
	if (FParse::Param(*Params,TEXT("make")))
		for (int32 I=0;I<=UGenesisSave::LastEra;I++)
			if (!GXTellMake(Book,I)) {Fail++;UE_LOG(LogTemp,Display,TEXT("GENESIS TELL FAIL: the save of era %d cannot be made"),I);}
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files,*(Dir/TEXT("*.sav")),true,false);
	Files.Sort();
	TArray<TPair<FString,UGenesisSave*>> All; // nothing is collected while a commandlet runs
	for (const FString& File:Files)
	{
		const FString Of=FPaths::GetBaseFilename(File);
		if (Of.EndsWith(TEXT("_new"))||Of.EndsWith(TEXT("_backup"))||Of.Contains(TEXT("_v1"))||Of.Contains(TEXT("_v2"))) continue;
		auto* S=UGenesisSession::ReadSave(Of,Book);
		if (!S) {Fail++;UE_LOG(LogTemp,Display,TEXT("GENESIS TELL FAIL %s: cannot be read"),*Of);continue;}
		TArray<FString> Out;
		for (TFieldIterator<FProperty> It(UGenesisSave::StaticClass(),EFieldIteratorFlags::ExcludeSuper);It;++It)
			if (!It->HasAnyPropertyFlags(CPF_Transient)) GXTellField(*It,It->ContainerPtrToValuePtr<void>(S),It->GetName(),Out);
		const bool bWrote=FFileHelper::SaveStringArrayToFile(Out,*(Dir/Of+TEXT(".")+Tag+TEXT(".txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		Fail+=!bWrote;
		UE_LOG(LogTemp,Display,TEXT("GENESIS TELL ok %s: %d fields"),*Of,Out.Num());
		All.Emplace(Of,S);
	}
	for (const auto& One:All) // its factory runs for two minutes, as it would after the game is opened
	{
		One.Value->Connect();
		for (int32 I=0;I<1200;I++) One.Value->Simulate(.1f);
		UE_LOG(LogTemp,Display,TEXT("GENESIS TELL ran %s: %d units, %d links"),*One.Key,One.Value->Units.Num(),One.Value->Links.Num());
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS TELL: %d saves written down, %d failed"),All.Num(),Fail);
#endif
	return Fail;
}
