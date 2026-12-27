#pragma once
#include "ue.h"
struct FWWStack {FName Item;int32 Count=0;};
namespace WWStacks {int32 Count(const TArray<FWWStack>& Stacks,FName Item);bool Add(TArray<FWWStack>& Stacks,FName Item,int32 Delta);}
