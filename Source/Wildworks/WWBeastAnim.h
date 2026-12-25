#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "WWBeastAnim.generated.h"

/** Plays one clip after another as the engine's own single-node instance does, but a new clip grows out of the pose the animal was in:
 *  the engine jumps to its first picture. The editor's preview (FAnimPreviewInstanceProxy) hangs on the same two classes. */
UCLASS(Transient, NotBlueprintable)
class WILDWORKS_API UWWBeastAnim : public UAnimSingleNodeInstance
{
	GENERATED_BODY()

public:
	/** Goes over to this clip within so many seconds. */
	void Go(UAnimationAsset* What, bool bLoop, float Over);

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};
