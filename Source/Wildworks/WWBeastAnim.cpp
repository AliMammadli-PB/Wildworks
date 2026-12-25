#include "WWBeastAnim.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSingleNodeInstanceProxy.h"

struct FWWBeastProxy : public FAnimSingleNodeInstanceProxy
{
	explicit FWWBeastProxy(UAnimInstance* Of) : FAnimSingleNodeInstanceProxy(Of) {}

	/** On the game thread, before the clip is changed: from the pose shown last. */
	void Part(float Over)
	{
		From = Shown;
		Whole = Left = Over;
	}

	virtual void PreUpdate(UAnimInstance* Of, float Dt) override
	{
		FAnimSingleNodeInstanceProxy::PreUpdate(Of, Dt);
		Left = FMath::Max(0.f, Left - Dt);
	}

	virtual bool Evaluate(FPoseContext& Output) override
	{
		const bool bDone = FAnimSingleNodeInstanceProxy::Evaluate(Output);
		const int32 Bones = Output.Pose.GetNumBones();
		// The lighter models further off have fewer bones: over such a change there is nothing to go on from.
		const bool bGoing = Left > 0.f && Whole > 0.f && From.Num() == Bones;
		const float Alpha = bGoing ? FMath::SmoothStep(0.f, 1.f, 1.f - Left / Whole) : 1.f;
		Shown.SetNum(Bones);
		for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
		{
			FTransform& Now = Output.Pose[Bone];
			if (bGoing)
			{
				const FTransform To = Now;
				Now.Blend(From[Bone.GetInt()], To, Alpha);
			}
			Shown[Bone.GetInt()] = Now;
		}
		return bDone;
	}

private:
	TArray<FTransform> From, Shown;
	float Left = 0.f, Whole = 0.f;
};

FAnimInstanceProxy* UWWBeastAnim::CreateAnimInstanceProxy()
{
	return new FWWBeastProxy(this);
}

void UWWBeastAnim::Go(UAnimationAsset* What, bool bLoop, float Over)
{
	GetProxyOnGameThread<FWWBeastProxy>().Part(Over); // waits for a picture still being worked out
	SetAnimationAsset(What, bLoop);
	PlayAnim(bLoop);
}
