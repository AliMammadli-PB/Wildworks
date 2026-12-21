#include "WWInventoryComponent.h"
#include "Net/UnrealNetwork.h"

UWWInventoryComponent::UWWInventoryComponent()
{
	SetIsReplicatedByDefault(true);
}

void UWWInventoryComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UWWInventoryComponent, Stacks, COND_OwnerOnly);
}

int32 WWStacks::Count(const TArray<FWWStack>& Stacks, FName Item)
{
	const FWWStack* S = Stacks.FindByPredicate([&](const FWWStack& X) { return X.Item == Item; });
	return S ? S->Count : 0;
}

int32 UWWInventoryComponent::CountOf(FName Item) const { return WWStacks::Count(Stacks, Item); }

bool UWWInventoryComponent::Add(FName Item, int32 Delta)
{
	return GetOwner()->HasAuthority() && WWStacks::Add(Stacks, Item, Delta);
}

bool WWStacks::Add(TArray<FWWStack>& Stacks, FName Item, int32 Delta)
{
	if (Item.IsNone() || Delta == 0) return false;

	const int32 Index = Stacks.IndexOfByPredicate([&](const FWWStack& X) { return X.Item == Item; });
	const int32 NewCount = (Index == INDEX_NONE ? 0 : Stacks[Index].Count) + Delta;
	if (NewCount < 0) return false;

	if (Index == INDEX_NONE) Stacks.Add({ Item, NewCount });
	else if (NewCount == 0) Stacks.RemoveAt(Index);
	else Stacks[Index].Count = NewCount;
	return true;
}
