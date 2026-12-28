// Photo mode (F7): the world all but stands still, the eye leaves the player and flies up to thirty metres away; the wheel is the lens and the
// left button takes the picture, without a word of the screen on it. The pictures lie in Documents/23-16 (no folder may hold a colon); those taken under the old name stay in Documents/Wildworks.
// Beside a drone port with current the same key sends up a drone with a camera instead: the world runs on, it has the inertia and the battery of a
// real one, draws the map under it, and comes home by itself; what it photographs is marked on the map.
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWHUD.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
static constexpr float GXStill=.0005f; // the world's clock while the camera is out
static constexpr double GXLeash=3000;
static constexpr double GXScoutFar=90000,GXScoutHigh=15000; // cm from its port and above it
static constexpr float GXScoutLast=150;                    // seconds of flight in a full battery
static constexpr float GXScoutFast=1800;

void UGenesisSession::Photo(bool bOn)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	if (!PC||bPhoto==bOn) return;
	if (bOn)
	{
		if (!bPlaced||Title||Intro>0||bFilm||Sleep>0||DarkFor>0||bReturn||!Alive()||IsModal()||C->bMenu||C->bBuild||Action>0) return;
		if (Launch()&&!bScout) return; // there is a port, and a reason why nothing flies now
		auto* Eye=C->GetWorld()->SpawnActor<ACameraActor>(bScout?ScoutAt:C->Camera->GetComponentLocation(),C->Camera->GetComponentRotation());
		if (!Eye) {bScoutHome=bScout;bScout=false;return;}
		auto* Lens=Eye->GetCameraComponent();
		Lens->SetConstraintAspectRatio(false);
		Lens->PostProcessSettings=C->Camera->PostProcessSettings;
		Lens->SetFieldOfView(PhotoLens=C->Camera->FieldOfView);
		PhotoEye=Eye;PhotoFrom=Eye->GetActorLocation();
		PC->SetViewTarget(Eye);
		C->SetActorHiddenInGame(true);
		if (!bScout&&!FGXCoop::Get().Two()) UGameplayStatics::SetGlobalTimeDilation(C,GXStill); // a friend's world does not wait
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
		if (bScout) {bScout=false;bScoutHome=true;if (auto* A=ScoutBody.Get()) A->SetActorHiddenInGame(false);} // it flies home on its own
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
	if (FGXCoop::Get().Two()&&UGameplayStatics::GetGlobalTimeDilation(C)<1) UGameplayStatics::SetGlobalTimeDilation(C,1); // they came in while it was on
	const float Real=FMath::Min(.1f,float(FApp::GetDeltaTime())); // the world's own seconds hardly pass
	PhotoHint=FMath::Max(0.f,PhotoHint-Real);
	if (PhotoShot>0&&++PhotoShot==4)
	{
		const FString Folder=FString(FPlatformProcess::UserDir())/TEXT("23-16");
		IFileManager::Get().MakeDirectory(*Folder,true);
		PhotoFile=Folder/FString::Printf(TEXT("23-16 %s.png"),*FDateTime::Now().ToString(TEXT("%Y-%m-%d %H.%M.%S")));
		FScreenshotRequest::RequestScreenshot(PhotoFile,false,false);
		WWDiary::Pictured();
		if (bScout)
		{
			if (S->Shots.Num()>=80) S->Shots.RemoveAt(0);
			S->Shots.Add(FVector(ScoutAt.X,ScoutAt.Y,FRotator::ClampAxis(Eye->GetActorRotation().Yaw)));
		}
	}
	if (PhotoShot>9) {PhotoShot=0;PhotoHint=3.5f;C->Sound(C->UiSelect,.7f);}
	float TurnX=0,TurnY=0;
	PC->GetInputMouseDelta(TurnX,TurnY);
	const float Slow=UWWUserSettings::Get()->MouseSensitivity*3*FMath::Min(1.f,PhotoLens/90);
	FRotator Look=Eye->GetActorRotation();
	Look.Yaw+=TurnX*Slow;Look.Pitch=FMath::Clamp(FRotator::NormalizeAxis(Look.Pitch)+TurnY*(UWWUserSettings::Get()->bInvertY?-Slow:Slow),-88.,88.);Look.Roll=0;
	if (bScout) {Eye->GetCameraComponent()->PostProcessSettings=C->Camera->PostProcessSettings;Eye->SetActorLocationAndRotation(ScoutAt,Look);return;} // ScoutTick flies it
	auto Held1=[&](FName Id){return PC->IsInputKeyDown(WWKey(Id))?1.:0.;};
	const FVector Go=Look.Vector()*(Held1("Forward")-Held1("Back"))+FRotationMatrix(Look).GetUnitAxis(EAxis::Y)*(Held1("Right")-Held1("Left"))+FVector(0,0,Held1("Jump")-Held1("Crouch"));
	PhotoGo=FMath::VInterpTo(PhotoGo,Go.GetClampedToMaxSize(1)*(Held1("Run")>0?900:260),Real,7);
	FVector At=Eye->GetActorLocation(),Next=At+PhotoGo*Real;
	Next=PhotoFrom+(Next-PhotoFrom).GetClampedToMaxSize(GXLeash);
	FHitResult Wall;
	FCollisionQueryParams Q(NAME_None,false,C);Q.AddIgnoredActor(Eye);SkipGround(Q,At); // the way to a cellar lies through the ground
	if (C->GetWorld()->SweepSingleByChannel(Wall,At,Next,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(14),Q))
	{
		// It comes to rest a centimetre off what it meets. Right against the ground the next step began within it, and what begins within a thing was let through: with Ctrl held the eye sank under the land.
		// So whoever stands in something is moved out of it, and may go any way but deeper.
		if (!Wall.bStartPenetrating) {Next=Wall.Location+Wall.ImpactNormal;PhotoGo=FVector::VectorPlaneProject(PhotoGo,Wall.ImpactNormal);}
		else if (FVector::DotProduct(Next-At,Wall.Normal)<=0) {Next=At+FVector::VectorPlaneProject(Next-At,Wall.Normal)+Wall.Normal*FMath::Min(Wall.PenetrationDepth+1,20.f);PhotoGo=FVector::VectorPlaneProject(PhotoGo,Wall.Normal);}
	}
	Eye->SetActorLocationAndRotation(Next,Look);
}
// ---- the drone
// True: a port is in reach, so F7 means the drone. It goes up, or the one that is on its way home is taken over again, or it is said why not.
bool UGenesisSession::Launch()
{
	const FVector Me=C->GetActorLocation();
	const FGXUnit* Port=nullptr;
	for (const auto& U:S->Units) if (U.Kind=="DronePort"&&FVector::DistSquared(U.Pos,Me)<700.*700&&(!Port||U.Live)) Port=&U;
	if (!Port) return false;
	if (!Port->Live&&!ScoutBody.IsValid()) {SelfLacks("Power");Feedback(GX("Dron meydançasında cərəyan yoxdur","The drone port has no current","Dron istasyonunda elektrik yok"));return true;}
	if (Wet>.3f) {Feedback(GX("Yağışda kameralı dron qalxmır","The camera drone does not fly in the rain","Kameralı dron yağmurda kalkmaz"));return true;}
	ScoutPad=Port->Pos+FVector(0,0,PadOf(*Port)+14);
	const bool bLarge=Port->Big&&Model("DroneBig")&&Model("BladesBig");
	const double Arm=bLarge?84:52;
	if (!ScoutBody.IsValid())
	{
		auto* A=Spawn(bLarge?"DroneBig":"Drone",ScoutPad,C->GetControlRotation().Yaw,false);
		if (!A) return true;
		A->GetStaticMeshComponent()->SetCastShadow(true);
		for (int32 I=0;I<4;I++)
		{
			auto* B=NewObject<UStaticMeshComponent>(A);
			B->SetMobility(EComponentMobility::Movable);
			B->SetStaticMesh(Model(bLarge?"BladesBig":"Blades"));
			B->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			B->SetupAttachment(A->GetRootComponent());
			B->SetRelativeLocationAndRotation(FVector(I&1?Arm:-Arm,I&2?Arm:-Arm,bLarge?54:31),FRotator(0,40*I,0));
			B->RegisterComponent();
		}
		ScoutBody=A;ScoutAt=ScoutPad;ScoutGo=FVector(0,0,420);ScoutPower=1;
		if (auto* Hum=Sounds.FindRef("LoopDrone").Get()) WWLoop(UGameplayStatics::SpawnSoundAttached(Hum,A->GetRootComponent(),NAME_None,FVector::ZeroVector,EAttachLocation::KeepRelativeOffset,true,.3f,1.25f,0,WWReach(EWWReach::Machine)));
	}
	else if (ScoutPower<.08f) {Feedback(GX("Batareya bitib, dron evə qayıdır","The battery is empty, the drone is coming home","Pil bitti, dron eve dönüyor"));return true;}
	ScoutBody->SetActorHiddenInGame(true); // the eye is in it
	bScout=true;bScoutHome=false;ScoutHealth=C->Health;
	return true;
}
void UGenesisSession::ScoutTick(float Dt)
{
	auto* A=ScoutBody.Get();
	if (!A) {if (bScout) Photo(false);return;}
	if (C->bMenu||Dt<=0) return;
	auto* PC=Cast<APlayerController>(C->GetController());
	const double Off=FVector::Dist2D(ScoutAt,ScoutPad);
	if (bScout)
	{
		if (!Alive()||C->Health<ScoutHealth-.5f||!PC) {Photo(false);return;} // whoever is hurt wants their own eyes back
		ScoutHealth=C->Health;
		if (!bScoutHome&&(ScoutPower*GXScoutLast<Off/GXScoutFast+16||Wet>.3f||Off>GXScoutFar)) {bScoutHome=true;PhotoHint=6;C->Sound(C->UiBack,.6f);}
	}
	FVector Want=FVector::ZeroVector;
	const auto* Isle=AWWIsland::Of(C);
	FHitResult Under;
	FCollisionQueryParams Q(NAME_None,false,C);Q.AddIgnoredActor(A);
	double Floor=C->GetWorld()->LineTraceSingleByChannel(Under,ScoutAt,ScoutAt-FVector(0,0,60000),ECC_Camera,Q)?Under.ImpactPoint.Z+130:-1e9;
	if (Isle) Floor=FMath::Max(Floor,Isle->Surface(FVector(ScoutAt.X,ScoutAt.Y,Floor-130))+180); // over a lake or the sea it stays over the water
	if (bScoutHome)
	{
		// Over the woods, then straight down on its port.
		if (Off>250)
		{
			const double High=FMath::Max3(ScoutPad.Z+2600,Floor+2400,FMath::Min(ScoutAt.Z,ScoutPad.Z+6000));
			Want=(ScoutPad-ScoutAt).GetSafeNormal2D()*FMath::Min(double(GXScoutFast),Off*.8)*(ScoutAt.Z<High-900?.15:1);
			Want.Z=FMath::Clamp((High-ScoutAt.Z)*.8,-600.,900.);
		}
		else {Want=(ScoutPad-ScoutAt)*.9;Want.Z=FMath::Clamp(Want.Z,-520.,520.);}
		if (Off<120&&FMath::Abs(ScoutAt.Z-ScoutPad.Z)<90)
		{
			if (bScout) Photo(false);
			A->Destroy();ScoutBody.Reset();bScoutHome=false;
			C->Sound(C->UiSelect,.3f);
			return;
		}
	}
	else if (bScout)
	{
		const FRotator Look(0,PhotoEye.IsValid()?PhotoEye->GetActorRotation().Yaw:0,0);
		auto Held1=[&](FName Id){return PC->IsInputKeyDown(WWKey(Id))?1.:0.;};
		const bool Fast=Held1("Run")>0;
		Want=(Look.Vector()*(Held1("Forward")-Held1("Back"))+FRotationMatrix(Look).GetUnitAxis(EAxis::Y)*(Held1("Right")-Held1("Left"))).GetClampedToMaxSize(1)*(Fast?double(GXScoutFast):950.);
		Want.Z=(Held1("Jump")-Held1("Crouch"))*(Fast?800:480);
		if (ScoutAt.Z>ScoutPad.Z+GXScoutHigh) Want.Z=FMath::Min(Want.Z,-60.);
	}
	ScoutPower=FMath::Max(0.f,ScoutPower-Dt/GXScoutLast*(bScoutHome?.5f:.75f+.5f*float(ScoutGo.Size()/GXScoutFast)));
	ScoutGo=FMath::VInterpTo(ScoutGo,Want,Dt,1.7f);
	const double Air1=C->GetWorld()->GetTimeSeconds();
	FVector Next=ScoutAt+(ScoutGo+FVector(FMath::Sin(Air1*.9),FMath::Sin(Air1*1.3+1),FMath::Sin(Air1*1.7+2)*.6)*(9+22*Gust))*Dt; // the air never holds it quite still
	if (!bScoutHome||Off>250) Next.Z=FMath::Max(Next.Z,FMath::Min(Floor,ScoutAt.Z+900*Dt));
	FHitResult Wall;
	if (C->GetWorld()->SweepSingleByChannel(Wall,ScoutAt,Next,FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(45),Q)&&!Wall.bStartPenetrating)
	{
		// It is pushed off; on its own it climbs over what is in its way.
		Next=Wall.Location+Wall.ImpactNormal*2;
		ScoutGo=FVector::VectorPlaneProject(ScoutGo,Wall.ImpactNormal)*.6+Wall.ImpactNormal*120;
		if (bScoutHome&&Off>250) {ScoutGo.Z=FMath::Max(ScoutGo.Z,700.);Next.Z+=700*Dt;}
	}
	ScoutAt=Next;
	const float Turn=ScoutGo.SizeSquared2D()>100?FMath::FixedTurn(A->GetActorRotation().Yaw,ScoutGo.Rotation().Yaw,120*Dt):A->GetActorRotation().Yaw;
	A->SetActorLocationAndRotation(ScoutAt+FVector(0,0,bScout?30:0),FRotator(-float(ScoutGo.Size2D())*.009f,Turn,0));
}
// dev: part of -gxeratest on the island.
void UGenesisSession::ScoutTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS SCOUT ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS SCOUT FAIL: %s"),What);}};
	const float Wet1=Wet;Wet=0;
	Expect(!Launch(),TEXT("without a port the key means the camera"));
	auto& Port=S->Units.AddDefaulted_GetRef();
	Port.Kind="DronePort";Port.Pos=C->GetActorLocation()+FVector(300,0,-90);
	Expect(Launch()&&!bScout,TEXT("a port without current sends up nothing"));
	S->Units.Last().Live=true;
	Expect(Launch()&&bScout&&ScoutBody.IsValid(),TEXT("a live port sends up the drone"));
	for (int32 I=0;I<60;I++) ScoutTick(.05f);
	Expect(ScoutAt.Z>ScoutPad.Z-50&&ScoutPower<1&&!bScoutHome,TEXT("it stays up and uses its battery"));
	ScoutAt+=FVector(12000,5000,4000);ScoutPower=.12f;ScoutTick(.05f);
	Expect(bScoutHome,TEXT("a low battery turns it home"));
	int32 Ticks=0;
	while (ScoutBody.IsValid()&&Ticks<3000) {ScoutTick(.05f);Ticks++;}
	Expect(!ScoutBody.IsValid(),*FString::Printf(TEXT("it lands by itself after %.0f s, %.0f m from its port"),Ticks*.05f,FVector::Dist(ScoutAt,ScoutPad)/100));
	if (ScoutBody.IsValid()) ScoutBody->Destroy();
	ScoutBody.Reset();bScout=bScoutHome=false;Wet=Wet1;ToastTime=0;
	S->Units.Pop();
#endif
}
void UGenesisSession::DrawScout(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	const bool Low=ScoutPower<.25f;
	const FString Labels[]={GX("Batareya","Battery","Pil"),GX("Hündürlük","Height","Yükseklik"),GX("Evə","Home","Eve")};
	const FString Values[]={FString::Printf(TEXT("%d %%"),FMath::CeilToInt32(ScoutPower*100)),FString::Printf(TEXT("%d m"),FMath::RoundToInt32((ScoutAt.Z-ScoutPad.Z)/100)),FString::Printf(TEXT("%d m"),FMath::RoundToInt32(FVector::Dist2D(ScoutAt,ScoutPad)/100))};
	const float Left=W/2-330;
	P.Box(Left,36,660,56,Panel);
	for (int32 I=0;I<3;I++)
	{
		const float X=Left+20+214*I;
		P.Write(Values[I],X+P.Write(Labels[I],X,63,18,Smoky)+10,63,24,!I&&Low?Red:Text,TEXT("SemiBold"));
	}
	P.Box(Left,88,660,4,Dim);P.Box(Left,88,660*ScoutPower,4,Low?Red:Copper);
	if (const FVector On=H.Project(ScoutPad);On.Z>0&&FVector::DistSquared(ScoutAt,ScoutPad)>1500.*1500)
	{
		// Home: a small mark over the port, so one finds the way back.
		const float X=FMath::Clamp(float(On.X)/K,40.f,W-40),Y=FMath::Clamp(float(On.Y)/K,120.f,930.f);
		P.Box(X-1,Y-16,2,16,Text);P.Box(X-6,Y-22,12,6,Text);
	}
	const FString Said=bScoutHome?GX("Dron evə qayıdır","The drone is flying home","Dron eve dönüyor"):ToastTime>0?Toast:FString();
	if (!Said.IsEmpty()) {const float Wide=P.Long(Said,18)+32;P.Box(W/2-Wide/2,100,Wide,36,Panel);P.Write(Said,W/2,118,18,bScoutHome?Copper:Text,nullptr,1);}
}
void UGenesisSession::DrawPhoto(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	if (bScout&&PhotoShot<=0) DrawScout(H,W,K);
	if (PhotoShot>0||PhotoHint<=0) return;
	FGXPaint P(H,W,K);
	if (!PhotoFile.IsEmpty()&&PhotoHint<=3.5f)
	{
		const FString Said=GX("Şəkil saxlanıldı:   ","Picture saved:   ","Resim kaydedildi:   ")+PhotoFile;
		const float Wide=FMath::Min(P.Long(Said,18)+48,W-80);
		P.Box(W/2-Wide/2,980,Wide,40,Panel);P.Box(W/2-Wide/2,980,4,40,Copper);P.Squeeze(Said,W/2,1000,18,Wide-40,Text,nullptr,1);
		return;
	}
	P.Hints(GX("Sol düymə  çək      Təkər  yaxınlaşdır      Space / Ctrl  yuxarı, aşağı      Shift  sürətli      Esc  ","Left button  take it      Wheel  zoom      Space / Ctrl  up, down      Shift  faster      Esc  ",
		"Sol tuş  çek      Teker  yakınlaş      Space / Ctrl  yukarı, aşağı      Shift  hızlı      Esc  ")+(bScout?GX("evə göndər","send it home","eve gönder"):GX("çıx","leave","çık")),W/2,1000);
}
#undef GX
