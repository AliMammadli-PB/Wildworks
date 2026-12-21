#pragma once

#include "CoreMinimal.h"

/** UI text in the player's language (Settings > Language). The English text is the key; an unknown key comes back as is. */
FString WWT(const TCHAR* English);
/** True if the text has a translation; the self-test uses it to catch untranslated lines. */
bool WWHasText(const TCHAR* English);
/** WWT with {0} {1} ... filled in. */
template <typename... A>
FString WWF(const TCHAR* English, A&&... Args)
{
	return FString::Format(*WWT(English), FStringFormatOrderedArguments{ FStringFormatArg(Forward<A>(Args))... });
}
