#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "WWHUD.generated.h"

/** dev: whatever is written on the screen is told here, so that a hidden test can read it (GenesisHand.cpp). */
#if UE_BUILD_SHIPPING
inline void WWWrote(const FString&, FVector2D = FVector2D::ZeroVector, FVector2D = FVector2D::ZeroVector) {}
#else
void WWWrote(const FString& Words, FVector2D From = FVector2D::ZeroVector, FVector2D Size = FVector2D::ZeroVector); // where, in dots of the picture; without a size nobody asks
#endif

/** Everything on screen, drawn straight to the canvas: objective, money, inventory, prompts, radio. */
UCLASS()
class WILDWORKS_API AWWHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	friend class UGenesisSession;
	friend class FGXTables;
	friend class FGXParlour;
	friend class FGXLearn;
	friend class FGXSignal;
	friend class FGXScene;
	friend class FGXFelt;
	friend struct FGXPaint; friend struct FGXWare; friend struct FGXHudPen; friend struct FGXFinder; friend struct FGXPortSigns; // they draw on the same canvas
	void Text(const FString& S, float X, float Y, FLinearColor Color = FLinearColor::White, float Size = 1.f);
	void Middle(const FString& S, float X, float Y, FLinearColor Color, float Size); // centred on X, shadowed: for words over a picture
	void Panel(float X, float Y, float W, float H);

	struct FPopup { FString Text; float Until; };
	TArray<FPopup> Popups;
	TMap<FName, int32> Seen; // inventory as of last frame, to spot what was gained
	bool bSeenValid = false;
	int32 ShownObjective = -1;
	float RadioUntil = 0.f;
	float SmoothedFrame = 1.f / 60.f;
};
