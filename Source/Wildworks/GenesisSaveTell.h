#pragma once
#include "Commandlets/Commandlet.h"
#include "GenesisSaveTell.generated.h"

// dev: writes down every field of every save, so that what two versions of the game read out of one file can be laid side by side (Tools/save_compare.py).
//     UnrealEditor-Cmd Wildworks.uproject -run=GenesisSaveTell -tag=091 [-make] -saveddirsuffix=check -unattended -nullrhi
// -make first writes saves of this version with one of everything in them. Only on copies: nothing happens without that suffix.
// The file is the same in every version it is put into.
UCLASS()
class UGenesisSaveTellCommandlet : public UCommandlet
{
	GENERATED_BODY()
public:
	virtual int32 Main(const FString& Params) override;
};
