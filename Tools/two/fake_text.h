#pragma once
#include "ue.h"
inline FString WWT(const TCHAR* English) {return English;}
template<typename... A> FString WWF(const TCHAR* English,A&&... Args) {return FString::Format(*WWT(English),FStringFormatOrderedArguments{FStringFormatArg(Args)...});}
