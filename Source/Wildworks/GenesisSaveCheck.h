#pragma once
#include "Commandlets/Commandlet.h"
#include "GenesisSaveCheck.generated.h"

// dev: opens the saves of older versions as the game does, without a game and without a map, writes them anew and looks whether anything is gone.
//     UnrealEditor-Cmd Wildworks.uproject -run=GenesisSaveCheck -saveddirsuffix=check -unattended -nullrhi
// Only on copies: it reads and writes every *.sav in Saved_check/SaveGames, and nothing happens without that suffix.
UCLASS()
class UGenesisSaveCheckCommandlet : public UCommandlet
{
	GENERATED_BODY()
public:
	virtual int32 Main(const FString& Params) override;
};
