// Ladders on what the player has built. E at the foot takes hold, W and S climb, at the top one steps through between the stiles onto the deck; Space, Ctrl or E
// lets go. A ladder is one line of WWLadder::List: any machine whose model has rungs can be given one.
// The body goes by the character's own movement, swept, so that whatever hangs over the ladder stops it; only the machine it climbs is let through, for the
// cage and the gap in the rail are as narrow as real ones. Where hands and feet are comes out of the height alone (LadderLimb): up, down and at rest they are
// always on a rung, one hand moving with the opposite foot. The pose itself is drawn by GenesisPose.cpp and GenesisArms.cpp.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWLadder
{
	enum : int32 { Off=0, Take=1, On=2, Over=3, Back=4 }; // LadderStage: taking hold at the foot, on the rungs, over the edge onto the deck, from the deck back onto the rungs
	// All of it as the machine has it, cm: X to its front, Y to its right. (Art/blender/bigdrill.py has the same numbers with Y the other way round.)
	struct FLadder
	{
		FName Look;        // the model that has it
		FVector2D Foot;    // the middle between the stiles
		FVector2D Deck;    // where one stands once one is up
		double Top;        // the deck's height
		double First,Step; // the lowest rung, and from one to the next
		int32 Rungs;
		double Wide;       // from the middle to a stile
		double Rail;       // so far the stiles go on above the deck
		float Face;        // which way one looks on it, degrees from the machine's front
	};
	static const FLadder List[]={{"MinerBig",{-189,6},{-131,6},262,38,25,10,26,104,0}};
	constexpr double Clear=40;            // from the rungs to the middle of the body: the cage of 80 leaves room for both
	constexpr float Taking=.55f,Going=.95f,Turning=1.3f; // seconds of the three ways between ladder and ground
	constexpr double Slow=95,Quick=150;   // cm a second
	const FLadder* Of(FName Look) {for (const auto& L:List) if (L.Look==Look) return &L;return nullptr;}
	FVector2D Out(const FLadder& L,double Far) {return L.Foot-FVector2D(FRotator(0,L.Face,0).Vector())*Far;}
}
// Which ladder is within reach, and from where: 1 at its foot, 2 on its deck, 3 the player is on one.
int32 UGenesisSession::LadderKey(int32* Which) const
{
	using namespace WWLadder;
	if (LadderStage) return 3;
	if (Title||bFilm||Aboard||Driving>=0||C->bSwim||C->bBuild||Planning()||IsModal()||Frozen()) return 0;
	const double Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Me=C->GetActorLocation(),Looks=FRotator(0,C->GetControlRotation().Yaw,0).Vector();
	for (int32 I:S->Machines)
	{
		if (!S->Units.IsValidIndex(I)||!Bodies.IsValidIndex(I)||!Bodies[I].Body.IsValid()) continue;
		const auto& U=S->Units[I];
		if (FVector::DistSquared(U.Pos,Me)>1200.*1200) continue;
		const auto* L=Of(LadderLook(U));
		if (!L) continue;
		const FRotator Face(0,U.Yaw,0);
		const FVector P=Face.UnrotateVector(Me-U.Pos)-FVector(0,0,Half),Way=FRotator(0,L->Face,0).Vector();
		const double Toward=Way|Face.UnrotateVector(Looks);
		const FVector2D From=FVector2D(P)-L->Foot;
		const double Far=-(From|FVector2D(Way)),Aside=FMath::Abs(From^FVector2D(Way));
		if (Which) *Which=I;
		if (Far>5&&Far<135&&Aside<62&&P.Z>-130&&P.Z<L->First+90&&Toward>.55) return 1;
		if (FMath::Abs(P.Z-L->Top)<40&&FVector2D::Distance(FVector2D(P),L->Deck)<75&&Toward<-.35) return 2; // looking out over the ladder; whoever looks at the machine uses that
	}
	return 0;
}
FName UGenesisSession::LadderLook(const FGXUnit& U) const
{
	// What it really wears: an older save has the small body, and that has no rungs.
	return U.Kind!="Miner"?NAME_None:U.Big&&Models.FindRef("MinerBig")&&Models.FindRef("MinerHead")&&Models.FindRef("MinerAuger")?FName("MinerBig"):NAME_None;
}
FString UGenesisSession::LadderSays() const
{
	const int32 Way=LadderKey();
	const FString Use=WWKeyName(WWKey("Take"));
	if (Way==1) return Use+GX("    /    Dırmaş","    /    Climb","    /    Tırman");
	if (Way==2) return Use+GX("    /    Nərdivanla aşağı en","    /    Climb down","    /    Merdivenden in");
	if (Way==3&&LadderStage==WWLadder::On) return WWKeyName(WWKey("Jump"))+GX("    /    Burax","    /    Let go","    /    Bırak");
	return FString();
}
bool UGenesisSession::LadderUse()
{
	using namespace WWLadder;
	int32 Which=-1;
	const int32 Way=LadderKey(&Which);
	if (Way==3) {if (LadderStage==On) LadderOff();return true;}
	if (!Way||!S->Units.IsValidIndex(Which)||Action>0||!Pending.IsNone()) return false;
	const auto& U=S->Units[Which];
	const auto* L=Of(LadderLook(U));
	if (!L) return false;
	LadderOn=U.Id;LadderFor=0;LadderStage=Way==1?Take:Back;LadderAt=Way==1?L->First:L->Top;LadderBeat=-1;
	LadderFrom=LadderWas=C->GetActorLocation();
	LadderYaw=C->GetControlRotation().Yaw;
	LadderHeld=S->Held;S->Held=NAME_None;Equip=.32f; // both hands are wanted
	C->bJumpHeld=false;C->StopJumping();
	C->GetCharacterMovement()->StopMovementImmediately();
	C->GetCharacterMovement()->SetMovementMode(MOVE_None);
	C->GetCapsuleComponent()->IgnoreActorWhenMoving(Bodies[Which].Body.Get(),true);
	LadderBody=Bodies[Which].Body;
	LadderStep(.55f);
	if (!S->Seen.Contains("LadderHint"))
	{
		S->Seen.Add("LadderHint");
		Feedback(GX("W yuxarı, S aşağı.   Shift: sürətli","W climbs up, S down.   Shift: faster","W yukarı, S aşağı.   Shift: hızlı"));ToastTime=5;
	}
	return true;
}
// Lets go wherever that is: from the deck one stands, from the rungs one drops.
void UGenesisSession::LadderOff()
{
	if (!LadderStage) return;
	LadderStage=WWLadder::Off;LadderOn=0;
	if (LadderBody.IsValid()) C->GetCapsuleComponent()->IgnoreActorWhenMoving(LadderBody.Get(),false);
	LadderBody.Reset();
	C->bJumpHeld=false;C->StopJumping();
	if (auto* M=C->GetCharacterMovement();M->MovementMode==MOVE_None&&Alive()&&!Aboard&&Driving<0) {M->Velocity=FVector::ZeroVector;M->SetMovementMode(MOVE_Falling);}
	if (S->Held.IsNone()&&!LadderHeld.IsNone()&&C->Inventory->CountOf(LadderHeld)>0) {S->Held=LadderHeld;Equip=.32f;}
	LadderHeld=NAME_None;
}
void UGenesisSession::LadderStep(float Loud)
{
	if (const auto* Ring=C->Steps.Find("metal_walk")) C->Foot(Ring->List,C->GetActorLocation()-FVector(0,0,70),Loud,FMath::FRandRange(.92f,1.08f));
}
void UGenesisSession::LadderTick(float Dt)
{
	using namespace WWLadder;
	if (!LadderStage) return;
	const int32 I=S->Units.IndexOfByPredicate([&](const FGXUnit& X){return X.Id==LadderOn;});
	const auto* L=I>=0?Of(LadderLook(S->Units[I])):nullptr;
	// Taken down under one, fainted, or carried off some other way.
	if (!L||!LadderBody.IsValid()||!Alive()||Aboard||Driving>=0||C->bSwim||FVector::DistSquared(C->GetActorLocation(),LadderWas)>150.*150) {LadderOff();return;}
	auto* Moves=C->GetCharacterMovement();
	if (Moves->MovementMode!=MOVE_None) Moves->SetMovementMode(MOVE_None);
	auto* PC=Cast<APlayerController>(C->GetController());
	const auto& U=S->Units[I];
	const FRotator Face(0,U.Yaw,0);
	const double Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	auto Place=[&](FVector2D At,double Feet){return U.Pos+Face.RotateVector(FVector(At.X,At.Y,Feet+Half+2));};
	const FVector2D Climbs=Out(*L,Clear);
	const float Ahead=U.Yaw+L->Face;
	const bool bFree=!IsModal()&&!Frozen();
	FVector To=C->GetActorLocation();
	bool bDown=false;
	LadderFor+=Dt;
	if (LadderStage==Take)
	{
		const float T=FMath::Min(1.f,LadderFor/Taking);
		To=FMath::Lerp(LadderFrom,Place(Climbs,LadderAt),double(FMath::SmoothStep(0.f,1.f,T)));
		if (PC) PC->SetControlRotation(FRotator(PC->GetControlRotation().Pitch,LadderYaw+FMath::FindDeltaAngleDegrees(LadderYaw,Ahead)*FMath::SmoothStep(0.f,.8f,T),0));
		if (T>=1) {LadderStage=On;LadderStep(.7f);}
	}
	else if (LadderStage==Back)
	{
		// He turns round first, then goes out backwards and finds the rung with his foot.
		const float T=FMath::Min(1.f,LadderFor/Turning),Go=FMath::SmoothStep(.38f,1.f,T);
		To=FMath::Lerp(LadderFrom,Place(Climbs,LadderAt),double(Go))+FVector(0,0,5*FMath::Sin(Go*PI));
		if (PC) PC->SetControlRotation(FRotator(FMath::Lerp(PC->GetControlRotation().Pitch,-12.,double(FMath::Min(1.f,Dt*4))),LadderYaw+FMath::FindDeltaAngleDegrees(LadderYaw,Ahead)*FMath::SmoothStep(0.f,.55f,T),0));
		if (T>=1) {LadderStage=On;LadderStep(.7f);}
	}
	else if (LadderStage==Over)
	{
		const float T=FMath::Min(1.f,LadderFor/Going);
		To=FMath::Lerp(Place(Climbs,L->Top),Place(L->Deck,L->Top),double(FMath::SmoothStep(.08f,1.f,T)))+FVector(0,0,7*FMath::Sin(T*PI)); // over the edge, not through it
	}
	else
	{
		// One pull after the other, not a lift: quickest in the middle of a reach.
		const float Push=bFree?float(C->GetLastMovementInputVector().GetClampedToMaxSize(1)|C->GetActorForwardVector()):0.f;
		const double Up=LadderAt-L->First;
		if (FMath::Abs(Push)>.2f)
		{
			const double Pull=.62+.62*FMath::Square(FMath::Sin(PI*(FMath::Frac(Up/L->Step+.04)))); // never quite still
			LadderAt+=(C->bSprint?Quick:Slow)*Pull*FMath::Sign(Push)*Dt;
		}
		else // let go of the key, the hand that is under way still finds its rung
			LadderAt=FMath::FInterpConstantTo(LadderAt,L->First+L->Step*FMath::RoundToDouble(Up/L->Step),double(Dt),55.);
		bDown=Push<-.2f;
		if (LadderAt>=L->Top) {LadderAt=L->Top;LadderStage=Over;LadderFor=0;}
		if (bDown&&LadderAt<L->First-2) {LadderStep(.6f);LadderOff();return;}
		LadderAt=FMath::Max(LadderAt,L->First-2);
		To=Place(Climbs,LadderAt);
		if (const int32 Beat=FMath::FloorToInt((LadderAt-L->First)/L->Step+.5);Beat!=LadderBeat) {if (LadderBeat>=0) LadderStep(C->bSprint?.85f:.62f);LadderBeat=Beat;}
		if (PC)
		{
			// He may look about, but the hands stay where they are: no further than over the shoulder.
			const FRotator Now=PC->GetControlRotation();
			const double Off1=FMath::FindDeltaAngleDegrees(double(Ahead),Now.Yaw);
			if (FMath::Abs(Off1)>80) PC->SetControlRotation(FRotator(Now.Pitch,Ahead+FMath::Clamp(Off1,-80.,80.),0));
			if (bFree&&(C->bJumpHeld||PC->IsInputKeyDown(WWKey("Crouch")))) {LadderOff();return;}
		}
	}
	FHitResult Hit;
	Moves->SafeMoveUpdatedComponent(To-C->GetActorLocation(),C->GetActorQuat(),true,Hit);
	LadderWas=C->GetActorLocation();
	if (Hit.IsValidBlockingHit())
	{
		if (LadderStage==On)
		{
			if (bDown&&Hit.ImpactNormal.Z>.5) {LadderOff();return;} // the ground came first
			LadderAt=FMath::Clamp(Face.UnrotateVector(LadderWas-U.Pos).Z-Half-2,L->First-2,L->Top); // something hangs over it
		}
		else if (LadderFor>2) {LadderOff();return;} // something stands in the way for good
	}
	if (LadderStage==Over&&LadderFor>=Going) {LadderStep(.8f);LadderOff();}
}
// Where a hand or a foot is: 0 the right hand, 1 the left one, 2 the right foot, 3 the left one. At: in the world, the middle of the rung (or of the stile) under it.
// Along: the way that runs. Lift: 0 while it holds, up to 1 in the middle of its way to the next. Returns how far it is on the ladder at all, 0 to 1.
float UGenesisSession::LadderLimb(int32 Limb,FVector& At,FVector& Along,float& Lift) const
{
	using namespace WWLadder;
	Lift=0;
	const auto* U=LadderStage?S->Units.FindByPredicate([&](const FGXUnit& X){return X.Id==LadderOn;}):nullptr;
	const auto* L=U?Of(LadderLook(*U)):nullptr;
	if (!L) return 0;
	const bool bHand=Limb<2,bFirst=Limb==0||Limb==3; // the right hand goes with the left foot
	const double Side=Limb%2?-1:1;
	// The body rises by two rungs while each of them reaches once, over two rungs, in one half of that.
	const double Turn=(LadderAt-L->First)/(2*L->Step)+(bFirst?0:.5),Whole=FMath::FloorToDouble(Turn+1e-4),Part=FMath::Clamp((Turn-Whole)*2,0.,1.),Gone=Part*Part*(3-2*Part);
	const int32 Rung=int32(Whole)*2-(bFirst?0:1)+(bHand?5:0);
	const FQuat Way=FRotator(0,L->Face,0).Quaternion();
	auto Spot=[&](int32 N,bool& bStile)
	{
		bStile=bHand&&N>=L->Rungs;
		const double High=bStile?FMath::Min(L->First+L->Step*N,L->Top+L->Rail-22):L->First+L->Step*FMath::Clamp(N,0,L->Rungs-1);
		return FVector(L->Foot,High)+Way.RotateVector(FVector(0,Side*(bStile?L->Wide:bHand?15:10),0));
	};
	bool bFrom=false,bTo=false;
	const FVector A=Spot(Rung,bFrom),B=Spot(Rung+2,bTo);
	Lift=FMath::Sin(Part*PI);
	const FRotator Face(0,U->Yaw,0);
	At=U->Pos+Face.RotateVector(FMath::Lerp(A,B,Gone)-Way.GetForwardVector()*((bHand?8:7)*Lift));
	Along=Face.RotateVector((Gone<.5?bFrom:bTo)?FVector::UpVector:Way.GetRightVector());
	return LadderStage==On?1.f:LadderStage==Take?FMath::SmoothStep(.15f,.8f,LadderFor/Taking):LadderStage==Back?FMath::SmoothStep(.6f,1.f,LadderFor/Turning):1-FMath::SmoothStep(bHand?.45f:.1f,bHand?.85f:.4f,LadderFor/Going);
}
// The same place as the first-person parts have to have it: seen from the eyes, and set so that a hand drawn with their own lens (90 degrees, MakeRig) still lies on the rung.
FVector UGenesisSession::LadderEye(const FVector& At) const
{
	FVector P=C->Camera->GetComponentTransform().InverseTransformPosition(At);
	const double Fit=1/FMath::Tan(FMath::DegreesToRadians(C->Camera->FieldOfView/2.));
	P.Y*=Fit;P.Z*=Fit;
	return P;
}
#undef GX
