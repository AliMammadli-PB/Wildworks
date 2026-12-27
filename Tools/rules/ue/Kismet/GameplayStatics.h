#include "CoreMinimal.h"
// A save here is a copy of the object, with what is no UPROPERTY forgotten, as the real one forgets it (Forget in rules_test.cpp).
USaveGame* WWCopy(USaveGame* From);
struct UGameplayStatics
{
	static std::vector<USaveGame*>& Kept() {static std::vector<USaveGame*> V;return V;}
	static bool SaveGameToMemory(USaveGame* From,TArray<uint8>& Out) {Kept().push_back(WWCopy(From));Out.Reset();const uint32 N=uint32(Kept().size())-1;for (int I=0;I<4;I++) Out.Add(uint8(N>>(8*I)));return true;}
	static USaveGame* LoadGameFromMemory(const TArray<uint8>& In) {uint32 N=0;for (int I=0;I<4;I++) N|=uint32(In[I])<<(8*I);return WWCopy(Kept()[N]);}
};
