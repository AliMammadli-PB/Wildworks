#include "WWPad.h"
#include "WWSettings.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CoreDelegates.h"

struct FWWButton {FKey Its;const TCHAR* Says;FName Plain,Held;}; // Held: while LB is held down
static const TArray<FWWButton>& WWButtons()
{
	static const TArray<FWWButton> All={
		{EKeys::Gamepad_FaceButton_Bottom,TEXT("A"),"Jump","Build"},{EKeys::Gamepad_FaceButton_Right,TEXT("B"),"Crouch","Undo"},
		{EKeys::Gamepad_FaceButton_Left,TEXT("X"),"Take","Drop"},{EKeys::Gamepad_FaceButton_Top,TEXT("Y"),"Tool","Suit"},
		{EKeys::Gamepad_RightShoulder,TEXT("RB"),"Pack","Ledger"},{EKeys::Gamepad_RightTrigger,TEXT("RT"),"Strike","Pocket"},
		{EKeys::Gamepad_LeftTrigger,TEXT("LT"),NAME_None,"Copy"},{EKeys::Gamepad_LeftThumbstick,TEXT("L3"),"Run","Talk"},{EKeys::Gamepad_RightThumbstick,TEXT("R3"),"Seek","Page"},
		{EKeys::Gamepad_DPad_Up,TEXT("D-Up"),"Turn","Lamp"},{EKeys::Gamepad_DPad_Down,TEXT("D-Down"),"Eat","Save"},
		{EKeys::Gamepad_DPad_Left,TEXT("D-Left"),NAME_None,"Photo"},{EKeys::Gamepad_DPad_Right,TEXT("D-Right"),NAME_None,"Knock"},
		{EKeys::Gamepad_Special_Left,TEXT("Back"),"Map","Radio"}};
	return All;
}

class FWWPad : public IInputProcessor
{
public:
	FVector2D Left=FVector2D::ZeroVector,Right=FVector2D::ZeroVector,Spare=FVector2D::ZeroVector; // Spare: parts of a pixel the pointer has still to go
	bool bUsed=false,bHeld=false,bRuns=false;
	double Rolled=0,Moved=0; // of the wheel, in notches; when the pointer was last moved from here
	TMap<FKey,FKey> Down;    // which key each button that is down has pressed: it lets go of that one, whatever has opened or closed since
	FKey Ways[4];            // the keys the left stick holds: forward, back, right, left

	static APlayerController* Player()
	{
		UWorld* World=GEngine&&GEngine->GameViewport?GEngine->GameViewport->GetWorld():nullptr;
		return World?World->GetFirstPlayerController():nullptr;
	}
	static void Press(APlayerController* PC,const FKey& K,bool bOn) {PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,bOn?IE_Pressed:IE_Released,bOn?1.f:0.f));}
	static void Tap(APlayerController* PC,const FKey& K) {Press(PC,K,true);Press(PC,K,false);}
	FKey KeyFor(const FKey& B,bool bPointer) const
	{
		if (B==EKeys::Gamepad_Special_Right) return EKeys::Escape;
		if (bPointer)
		{
			static const TMap<FKey,FKey> On={{EKeys::Gamepad_FaceButton_Bottom,EKeys::LeftMouseButton},{EKeys::Gamepad_FaceButton_Right,EKeys::Escape},{EKeys::Gamepad_FaceButton_Left,EKeys::RightMouseButton},
				{EKeys::Gamepad_LeftShoulder,EKeys::Q},{EKeys::Gamepad_RightShoulder,EKeys::E},{EKeys::Gamepad_LeftTrigger,EKeys::MouseScrollUp},{EKeys::Gamepad_RightTrigger,EKeys::MouseScrollDown},
				{EKeys::Gamepad_DPad_Up,EKeys::Up},{EKeys::Gamepad_DPad_Down,EKeys::Down},{EKeys::Gamepad_DPad_Left,EKeys::Left},{EKeys::Gamepad_DPad_Right,EKeys::Right},{EKeys::Gamepad_RightThumbstick,EKeys::Enter}};
			if (const FKey* K=On.Find(B)) return *K;
			return B==EKeys::Gamepad_FaceButton_Top?WWKey("Jump"):B==EKeys::Gamepad_Special_Left?WWKey("Map"):EKeys::Invalid;
		}
		if (!bHeld)
		{
			if (B==EKeys::Gamepad_LeftTrigger) return EKeys::RightMouseButton;
			if (B==EKeys::Gamepad_DPad_Left) return EKeys::MouseScrollUp;
			if (B==EKeys::Gamepad_DPad_Right) return EKeys::MouseScrollDown;
		}
		const FWWButton* Row=WWButtons().FindByPredicate([&](const FWWButton& X){return X.Its==B;});
		return Row?WWKey(bHeld?Row->Held:Row->Plain):EKeys::Invalid;
	}
	virtual const TCHAR* GetDebugName() const override {return TEXT("Wildworks gamepad");}
	virtual bool HandleKeyDownEvent(FSlateApplication&,const FKeyEvent& E) override
	{
		const FKey B=E.GetKey();
		if (!B.IsGamepadKey()) {bUsed=false;return false;}
		bUsed=true;
		auto* PC=Player();
		if (!PC||E.IsRepeat()||Down.Contains(B)) return true;
		const bool bPointer=PC->bShowMouseCursor;
		if (B==EKeys::Gamepad_LeftShoulder&&!bPointer) {bHeld=true;return true;}
		if (B==EKeys::Gamepad_LeftThumbstick&&!bPointer&&!bHeld) {bRuns=!bRuns;Press(PC,WWKey("Run"),bRuns);return true;} // pressed once it runs until the stick is let go
		if (const FKey K=KeyFor(B,bPointer);K.IsValid())
		{
			if (K==EKeys::MouseScrollUp||K==EKeys::MouseScrollDown) Tap(PC,K);
			else {Down.Add(B,K);Press(PC,K,true);}
		}
		return true;
	}
	virtual bool HandleKeyUpEvent(FSlateApplication&,const FKeyEvent& E) override
	{
		const FKey B=E.GetKey();
		if (!B.IsGamepadKey()) return false;
		if (B==EKeys::Gamepad_LeftShoulder) bHeld=false;
		FKey K;
		if (Down.RemoveAndCopyValue(B,K)) if (auto* PC=Player()) Press(PC,K,false);
		return true;
	}
	virtual bool HandleAnalogInputEvent(FSlateApplication&,const FAnalogInputEvent& E) override
	{
		const FKey B=E.GetKey();
		if (!B.IsGamepadKey()) return false;
		const double V=E.GetAnalogValue();
		if (B==EKeys::Gamepad_LeftX) Left.X=V;
		else if (B==EKeys::Gamepad_LeftY) Left.Y=V;
		else if (B==EKeys::Gamepad_RightX) Right.X=V;
		else if (B==EKeys::Gamepad_RightY) Right.Y=V;
		if (FMath::Abs(V)>.35) bUsed=true;
		return true;
	}
	virtual bool HandleMouseButtonDownEvent(FSlateApplication&,const FPointerEvent&) override {bUsed=false;return false;}
	virtual bool HandleMouseMoveEvent(FSlateApplication&,const FPointerEvent& E) override
	{
		if (E.GetCursorDelta().SizeSquared()>9&&FPlatformTime::Seconds()-Moved>.25) bUsed=false; // what the pointer does because of the stick is not the mouse
		return false;
	}
	/** What the stick says once its slack round the middle is taken off, from nought to one. */
	static FVector2D Clean(const FVector2D& V)
	{
		const double Long=V.Size();
		return Long<=.2?FVector2D::ZeroVector:V/Long*FMath::Min(1.,(Long-.2)/.75);
	}
	virtual void Tick(const float DeltaTime,FSlateApplication&,TSharedRef<ICursor>) override
	{
		auto* PC=Player();
		if (!PC) {Down.Reset();bRuns=bHeld=false;for (FKey& K:Ways) K=FKey();return;} // between two maps: the keys went with the old one
		const float Dt=FMath::Min(DeltaTime,.1f);
		const bool bPointer=PC->bShowMouseCursor;
		const FVector2D L=Clean(Left),R=Clean(Right);
		// Walking: the keys are held as well, for all that asks for them; how fast and exactly which way, AWWCharacter::Move takes from Walk().
		static const FName Ids[]={"Forward","Back","Right","Left"};
		const double Part[]={L.Y,-L.Y,L.X,-L.X};
		for (int32 I=0;I<4;I++)
		{
			const bool bWants=!bPointer&&Part[I]>.38*L.Size()&&Part[I]>0;
			if (bWants&&!Ways[I].IsValid()) {Ways[I]=WWKey(Ids[I]);Press(PC,Ways[I],true);}
			else if (!bWants&&Ways[I].IsValid()) {Press(PC,Ways[I],false);Ways[I]=FKey();}
		}
		if (bRuns&&(bPointer||L.IsNearlyZero())) {bRuns=false;Press(PC,WWKey("Run"),false);}
		if (!bPointer)
		{
			Spare=FVector2D::ZeroVector;Rolled=0;
			if (R.IsNearlyZero()) return;
			const auto* S=UWWUserSettings::Get();
			const FVector2D Turn=R*R.Size()*FMath::Clamp(S->PadSpeed,30.f,400.f)*Dt/(FMath::Max(.001f,S->MouseSensitivity)*3); // degrees, in counts of the mouse as AWWCharacter::Look reads them
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX,IE_Axis,float(Turn.X),1));
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY,IE_Axis,float(Turn.Y*.65),1));
			return;
		}
		if (!L.IsNearlyZero())
		{
			int32 Wide=0,High=0;PC->GetViewportSize(Wide,High);
			float X=0,Y=0;
			if (!PC->GetMousePosition(X,Y)) {X=Wide*.5f;Y=High*.5f;}
			Spare+=FVector2D(L.X,-L.Y)*L.Size()*High*.95*Dt;
			const FIntPoint Go(FMath::TruncToInt32(Spare.X),FMath::TruncToInt32(Spare.Y));
			Spare-=FVector2D(Go);
			if (Go!=FIntPoint::ZeroValue) {PC->SetMouseLocation(FMath::Clamp(int32(X)+Go.X,0,FMath::Max(0,Wide-1)),FMath::Clamp(int32(Y)+Go.Y,0,FMath::Max(0,High-1)));Moved=FPlatformTime::Seconds();}
		}
		if (R.Y==0) Rolled=0;
		for (Rolled+=R.Y*Dt*12;FMath::Abs(Rolled)>=1;Rolled-=FMath::Sign(Rolled)) Tap(PC,Rolled>0?EKeys::MouseScrollUp:EKeys::MouseScrollDown);
	}
};
static TSharedPtr<FWWPad> GPad;

void WWPad::Plug()
{
	if (GIsEditor||IsRunningCommandlet()) return; // the editor flies about with it
	FCoreDelegates::GetOnPostEngineInit().AddLambda([]
	{
		if (GPad||!FSlateApplication::IsInitialized()) return;
		GPad=MakeShared<FWWPad>();
		FSlateApplication::Get().RegisterInputPreProcessor(GPad);
	});
	FCoreDelegates::OnEnginePreExit.AddLambda([]
	{
		if (GPad&&FSlateApplication::IsInitialized()) FSlateApplication::Get().UnregisterInputPreProcessor(GPad);
		GPad.Reset();
	});
}
bool WWPad::Used() {return GPad&&GPad->bUsed;}
FVector2D WWPad::Walk() {return Used()?FWWPad::Clean(GPad->Left):FVector2D::ZeroVector;}
FString WWPad::Name(FName Action)
{
	for (const FWWButton& B:WWButtons()) if (B.Plain==Action) return B.Says;
	for (const FWWButton& B:WWButtons()) if (B.Held==Action) return FString(TEXT("LB+"))+B.Says;
	return FString();
}
