// Photo mode (F7): the world all but stands still, the eye leaves the player and flies up to thirty metres away; the wheel is the lens and the
// left button takes the picture, without a word of the screen on it. The pictures lie in Documents/Wildworks.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWSettings.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
static constexpr float GXStill=.0005f; // the world's clock while the camera is out
static constexpr double GXLeash=3000;

void UGenesisSession::Photo(bool bOn)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	if (!PC||bPhoto==bOn) return;
	if (bOn)
	{
		if (!bPlaced||Title||Intro>0||bFilm||Sleep>0||DarkFor>0||bReturn||!Alive()||IsModal()||C->bMenu||C->bBuild||Action>0) return;
		auto* Eye=C->GetWorld()->SpawnActor<ACameraActor>(C->Camera->GetComponentLocation(),C->Camera->GetComponentRotation());
		if (!Eye) return;
		auto* Lens=Eye->GetCameraComponent();
		Lens->SetConstraintAspectRatio(false);
		Lens->PostProcessSettings=C->Camera->PostProcessSettings;
		Lens->SetFieldOfView(PhotoLens=C->Camera->FieldOfView);
		PhotoEye=Eye;PhotoFrom=Eye->GetActorLocation();
		PC->SetViewTarget(Eye);
		C->SetActorHiddenInGame(true);
		UGameplayStatics::SetGlobalTimeDilation(C,GXStill);
		PhotoHint=6;PhotoShot=0;
		C->Sound(C->UiSelect,.5f);
	}
	else
	{
		UGameplayStatics::SetGlobalTimeDilation(C,1);
		C->SetActorHiddenInGame(false);
		PC->SetViewTarget(C);
		if (PhotoEye.IsValid()) PhotoEye->Destroy();
		PhotoEye.Reset();
		C->Sound(C->UiBack,.4f);
	}
	bPhoto=bOn;
}
// Every key while it is on; true: it was meant for the camera.
bool UGenesisSession::PhotoKey(int32 Key)
{
	if (Key==26) {Photo(!bPhoto);return true;}
	if (!bPhoto) return false;
	if (Key==15||Key==10) Photo(false);
	else if (Key==11||Key==12) {PhotoLens=FMath::Clamp(PhotoLens*(Key==11?.92f:1.087f),12.f,110.f);if (PhotoEye.IsValid()) PhotoEye->GetCameraComponent()->SetFieldOfView(PhotoLens);}
	else if (Key==20&&PhotoShot<=0) {PhotoShot=1;PhotoHint=0;} // the words go first, then the picture is taken
	return true;
}
void UGenesisSession::PhotoTick()
{
	if (!bPhoto) return;
	auto* PC=Cast<APlayerController>(C->GetController());
	auto* Eye=PhotoEye.Get();
	if (!PC||!Eye) {Photo(false);return;}
	const float Real=FMath::Min(.1f,float(FApp::GetDeltaTime())); // the world's own seconds hardly pass
	PhotoHint=FMath::Max(0.f,PhotoHint-Real);
	if (PhotoShot>0&&++PhotoShot==4)
	{
		const FString Folder=FString(FPlatformProcess::UserDir())/TEXT("Wildworks");
		IFileManager::Get().MakeDirectory(*Folder,true);
		PhotoFile=Folder/FString::Printf(TEXT("Wildworks %s.png"),*FDateTime::Now().ToString(TEXT("%Y-%m-%d %H.%M.%S")));
		FScreenshotRequest::RequestScreenshot(PhotoFile,false,false);
	}
	if (PhotoShot>9) {PhotoShot=0;PhotoHint=3.5f;C->Sound(C->UiSelect,.7f);}
	float TurnX=0,TurnY=0;
	PC->GetInputMouseDelta(TurnX,TurnY);
	const float Slow=UWWUserSettings::Get()->MouseSensitivity*3*FMath::Min(1.f,PhotoLens/90);
	FRotator Look=Eye->GetActorRotation();
	Look.Yaw+=TurnX*Slow;Look.Pitch=FMath::Clamp(FRotator::NormalizeAxis(Look.Pitch)+TurnY*Slow,-88.,88.);Look.Roll=0;
	auto Held1=[&](FName Id){return PC->IsInputKeyDown(WWKey(Id))?1.:0.;};
	const FVector Go=Look.Vector()*(Held1("Forward")-Held1("Back"))+FRotationMatrix(Look).GetUnitAxis(EAxis::Y)*(Held1("Right")-Held1("Left"))+FVector(0,0,Held1("Jump")-Held1("Crouch"));
	PhotoGo=FMath::VInterpTo(PhotoGo,Go.GetClampedToMaxSize(1)*(Held1("Run")>0?900:260),Real,7);
	FVector At=Eye->GetActorLocation(),Next=At+PhotoGo*Real;
	Next=PhotoFrom+(Next-PhotoFrom).GetClampedToMaxSize(GXLeash);
	FHitResult Wall;
	FCollisionQueryParams Q(NAME_None,false,C);Q.AddIgnoredActor(Eye);
	if (C->GetWorld()->SweepSingleByChannel(Wall,At,Next,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(14),Q)&&!Wall.bStartPenetrating) {Next=Wall.Location;PhotoGo=FVector::VectorPlaneProject(PhotoGo,Wall.ImpactNormal);}
	Eye->SetActorLocationAndRotation(Next,Look);
}
void UGenesisSession::DrawPhoto(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	if (PhotoShot>0||PhotoHint<=0) return;
	const float Show=FMath::Min(1.f,PhotoHint);
	auto Fade=[&](FLinearColor Color){Color.A*=Show;return Color;};
	H.DrawRect(Fade(Ink),(W/2-470)*K,968*K,940*K,64*K);
	if (!PhotoFile.IsEmpty()&&PhotoHint<=3.5f) {H.Middle(GX("Şəkil saxlanıldı:   ","Picture saved:   ","Resim kaydedildi:   ")+PhotoFile,W/2,990,Fade(Text),.86f);return;}
	H.Middle(GX("Sol düymə  çək      Təkər  yaxınlaşdır      Space / Ctrl  yuxarı, aşağı      Shift  sürətli      Esc  çıx",
		"Left button  take it      Wheel  zoom      Space / Ctrl  up, down      Shift  faster      Esc  leave",
		"Sol tuş  çek      Teker  yakınlaş      Space / Ctrl  yukarı, aşağı      Shift  hızlı      Esc  çık"),W/2,990,Fade(Text),.86f);
}
#undef GX
