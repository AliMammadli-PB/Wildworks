// Dying, and what comes after it. The player falls where it happened and a screen offers two ways: to start again where the game was last
// saved, or back to the menu. The world is not turned back: what was built stands, and all that was carried lies in a bag at the place of death.
// Who falls in his own house, or a few steps from where he wakes, keeps it (FGXNeeds::AtHome): nobody is to look for his things under his own feet.
// "Last saved" is a place the player knows of: the save key, a night slept through, the save every quarter of an hour, or where a loaded game
// began. The quiet writing of the file every 45 seconds (GenesisPlay.cpp) is only there for a crash and does not move it.
#include "GenesisSession.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "GenesisCoop.h"
#include "GenesisNeeds.h"
#include "WWCharacter.h"
#include "WWAnimal.h"
#include "WWDiary.h"
#include "GenesisPaint.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
static constexpr float GXAutoSave=900; // seconds played between two saves that the player is told of
static constexpr float GXDeadWait=1.1f; // before the screen takes an answer: the hand may still be striking

// The place to come back to is where the player stands now, or where the feet last had ground.
bool UGenesisSession::SavePoint()
{
	if (!bPlaced||Title||Intro>0||bFilm||!Alive()) return false;
	const bool Stands=!Aboard&&!C->bSwim&&C->GetCharacterMovement()->IsMovingOnGround();
	const FVector At=Stands?C->GetActorLocation()+FVector(0,0,C->Stoop):C->Stood;
	if (At.IsZero()) return false;
	S->SavedAt=Above(At);S->SavedView=FRotator(0,C->GetControlRotation().Yaw,0);S->SavedTime=S->Time;
	SinceAuto=0;
	return true;
}
// Where that is; a bed or the camp for a game that has never been saved by hand.
FVector UGenesisSession::SafePlace()
{
	return S->SavedAt.IsZero()?WakeAt(C->Camp):S->SavedAt;
}

void UGenesisSession::LetGo()
{
	Action=0;Pending=NAME_None;Queued=0;bLedger=bAsk=bMap=bNote=false;
	if (Planning()) DropPlan();
	C->bPack=C->bBuild=false;Building=NAME_None;Selected=-1;
	if (Preview.IsValid()) Preview->Destroy();
	Preview.Reset();
	C->Sprint(false);C->bJumpHeld=false;
}
// Two in the world: whoever goes down lies for a minute, and the other can help them up. In the water, or when the other lies too, there is no help.
static constexpr float GXFaint=60;
bool UGenesisSession::Faints(FName By)
{
	const auto& Co=FGXCoop::Get();
	if (bLost||!Co.Two()||Co.TheyAt<=0||Aboard||C->bSwim||(Co.They.Bits&(FGXStand::Lies|FGXStand::Hurt))) return false;
	if (C->bMenu) C->ToggleMenu();
	Faint=GXFaint;FaintBy=By;Lifting=0;
	LetGo();Unfade();
	C->Cry(true);
	return true;
}
// The mine and its lift make the picture black and give it back at the other end. Who falls on the way never gets there.
void UGenesisSession::Unfade()
{
	if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->StopCameraFade();
}
void UGenesisSession::Raised()
{
	if (Faint<=0) return;
	Faint=0;
	if (auto* M=C->GetCharacterMovement();M->MovementMode==MOVE_None&&!Aboard&&Driving<0) {M->Velocity=FVector::ZeroVector;M->SetMovementMode(MOVE_Falling);} // it was a ladder or the lift that held him
	C->Health=30;C->Heal=1;S->Food=FMath::Max(S->Food,10.f);S->Warmth=FMath::Max(S->Warmth,30.f);
	C->Camera->bUsePawnControlRotation=true;C->Camera->SetRelativeRotation(FRotator::ZeroRotator);
	for (const auto& B:Beasts) if (B.IsValid()&&FVector::DistSquared2D(B->GetActorLocation(),C->GetActorLocation())<5000.*5000) B->Leave(25);
	Feedback(FString::Printf(TEXT("%s %s"),*FGXCoop::Get().Friend,*GX("səni ayağa qaldırdı","helped you up","seni ayağa kaldırdı")));ToastTime=5;
}
bool UGenesisSession::ByFallen() const
{
	const auto& Co=FGXCoop::Get();
	return Co.Two()&&(Co.They.Bits&FGXStand::Hurt)&&Alive()&&!IsModal()&&FVector::Dist(Co.They.At,C->GetActorLocation())<260;
}
void UGenesisSession::Die(FName By)
{
	if (!Alive()||Faints(By)) return;
	const bool bLay=bLost; // on the ground already
	bLost=false;
	// The bag lies on what is under the player: a floor if there is one. Off the shore it is washed to where the feet last had ground.
	Self("die");
	const FVector At=FeetSpot();
	Dropped=0;
	for (const auto& T:C->Inventory->GetStacks()) Dropped+=T.Count;
	Care->bKept=Dropped>0&&(Care->AtHome(C->GetActorLocation())||Care->AtHome(At));
	if (Dropped>0&&!Care->bKept)
	{
		auto& Drop=S->Drops.AddDefaulted_GetRef();
		Drop.Id=S->NextId++;Drop.Kind="Bag";Drop.Pos=At;Drop.Output=C->Inventory->GetStacks();
		if (FGXCoop::Get().Two()) Drop.Recipe=FName(*UWWUserSettings::Get()->Nick()); // whose it is; without a name it is the player's own
		AddPickup("Bag",At,1,-Drop.Id,C->GetActorRotation().Yaw+70);
		C->Inventory->SetStacks({});
		S->Seek="Bag"; // the compass points to it until he has it back
	}
	S->Held=NAME_None;C->HeldDry=NAME_None;
	S->Down=true;C->Cry(true);
	Dead=bLay?.9f:.001f;DeadRow=0;bUnsaved=false;DiedOf=By.IsNone()&&S->Food<=0?FName("Hunger"):By;
	Jot(TEXT("died,")+DiedOf.ToString());
	bLantern=false;
	LetGo();Unfade();
	Save();
	WWNote(TEXT("dead of %s at %s, %d things %s, the next life begins at %s"),*DiedOf.ToString(),*At.ToCompactString(),Dropped,Care->bKept?TEXT("stay with him"):TEXT("in the bag"),*SafePlace().ToCompactString());
}
// Strong enough to walk back for the bag.
void UGenesisSession::Restore()
{
	S->Down=false;
	S->Food=FMath::Max(S->Food,45.f);S->Warmth=FMath::Max(S->Warmth,80.f);Soaked=0;
	C->Health=100;C->Heal=1;
	Care->bKept|=Care->TakeBack()>0;
	bTellBag=true;
}
void UGenesisSession::Revive()
{
	const FVector At=SafePlace();
	const FRotator Look=S->SavedAt.IsZero()?C->GetActorRotation():S->SavedView;
	Dead=0;Waking=.001f;
	Aboard=bRides=false;Driving=-1;
	C->GetCharacterMovement()->StopMovementImmediately();
	C->GetCharacterMovement()->DisableMovement(); // held in the dark until the ground there has arrived
	C->SetActorLocation(At,false,nullptr,ETeleportType::TeleportPhysics);
	if (auto* PC=C->GetController()) PC->SetControlRotation(Look);
	C->Camera->bUsePawnControlRotation=true;C->Camera->SetRelativeRotation(FRotator::ZeroRotator);
	SolidWait=99;
	Restore();
}
void UGenesisSession::DeadTick(float Dt)
{
	if (Faint>0)
	{
		const auto& Co=FGXCoop::Get();
		Faint-=Dt;
		if (Faint<=0||!Co.Two()||(Co.They.Bits&(FGXStand::Lies|FGXStand::Hurt))) {Faint=0;bLost=true;Die(FaintBy);} // nobody is left to come
	}
	if (Dead>0||Faint>0)
	{
		const float Age=Dead>0?(Dead+=Dt):GXFaint-Faint;
		C->Health=0;C->Heal=0;
		// The knees give, the view goes down on its side and jolts once as the head meets the ground.
		const float Way=FMath::Min(1.f,Age/.85f),Fall=Way*Way,Hop=Age>.85f&&Age<1.15f?FMath::Sin((Age-.85f)/.3f*PI)*4:0;
		C->Camera->bUsePawnControlRotation=false;
		C->Camera->SetRelativeLocation({20*Fall,10*Fall,FMath::Lerp(64.f,26.f-C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),Fall)+Hop});
		C->Camera->SetRelativeRotation(FRotator(FMath::Lerp(FRotator::NormalizeAxis(C->GetControlRotation().Pitch),6.,double(Fall)),0,66*Fall-Hop));
		return;
	}
	if (Waking>0)
	{
		Waking+=Dt;
		auto* Streaming=C->GetWorld()->GetSubsystem<UWorldPartitionSubsystem>();
		if (Waking<.8f||(Waking<30&&Streaming&&!Streaming->IsAllStreamingCompleted())) return;
		Waking=0;FadeIn=1;Self("woke");
		MakeSolid();
		// Something may have been built there since, or the floor be gone.
		const float Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		FVector At=C->GetActorLocation();
		FHitResult Floor;FCollisionQueryParams Q(NAME_None,false,C);
		if (!C->GetWorld()->LineTraceSingleByChannel(Floor,At+FVector(0,0,40),At-FVector(0,0,Half+400),ECC_Pawn,Q))
			if (const FVector G=Land(At);G.Z>-19000) At=G+FVector(0,0,Half+6);
		C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		if (!C->TeleportTo(At,C->GetActorRotation())) C->SetActorLocation(At+FVector(0,0,120),false,nullptr,ETeleportType::TeleportPhysics);
		for (const auto& B:Beasts) if (B.IsValid()&&FVector::DistSquared2D(B->GetActorLocation(),At)<7000.*7000) B->Leave(60); // nothing waits there to do it again
		Save();
		return;
	}
	FadeIn=FMath::Max(0.f,FadeIn-Dt/1.1f);
	if (!bPlaced||Title||Intro>0||bFilm) return;
	if (TellOlder>0&&FadeIn<=0)
	{
		Feedback(GX("Son yaddaş faylı zədəli idi, ondan %d dəqiqə əvvəlki oyun açıldı","The last save was damaged, the game from %d min before it was opened","Son kayıt dosyası hasarlıydı, ondan %d dakika önceki oyun açıldı").Replace(TEXT("%d"),*FString::FromInt(TellOlder)));ToastTime=10;
		TellOlder=0;
	}
	else if (TellLost>0&&FadeIn<=0&&ToastTime<=0)
	{
		Feedback(GX("Yaddaşda zədə var idi. Oxunmayan %d şey çıxarıldı, içindəkilər çantana qoyuldu","The save was damaged. %d things could not be read and were taken out, what was in them is in your pack","Kayıtta hasar vardı. Okunamayan %d şey çıkarıldı, içindekiler çantana kondu").Replace(TEXT("%d"),*FString::FromInt(TellLost)));ToastTime=10;
		TellLost=0;
	}
	if (bTellBag&&FadeIn<=0)
	{
		bTellBag=false;
		Care->Tell();
	}
	// Every quarter of an hour, at the first quiet moment after it: with both feet on the ground and nothing biting.
	if ((SinceAuto+=Dt)>GXAutoSave&&C->SinceHurt>8&&!Aboard&&!C->bSwim&&C->GetCharacterMovement()->IsMovingOnGround()&&ToastTime<=0&&SavePoint())
	{
		if (NoSave) return;
		bTellSave=Save(); // SaveTick says it
	}
}

// ---- the screen
static FBox2D GXDeadBox(int32 I,float W) {return FBox2D(FVector2D(W/2-230,640+76*I),FVector2D(W/2+230,700+76*I));}
// Out of the world only with the game on the disk, or when he has read that it is not and chooses it again.
bool UGenesisSession::MayLeave()
{
	if (!bReady||Save(true)||NoSave||bUnsaved) return true;
	bUnsaved=true;
	return false;
}
void UGenesisSession::DeadChoose(int32 Row)
{
	if (Dead<GXDeadWait) return;
	C->Sound(C->UiSelect,.6f);
	if (Row==0) {Revive();return;}
	if (MayLeave()) ToTitle();
}
void UGenesisSession::ToTitle() // no ?gxplay: the title screen. Made-up frames end before the map does
{
	KeepModels();
	UWWUserSettings::Calm([Who=TWeakObjectPtr<AWWCharacter>(C)] {if (Who.IsValid()) UGameplayStatics::OpenLevel(Who.Get(),FName(TEXT("/Game/Maps/AnimQA")),true,TEXT("game=/Script/Wildworks.WWGameMode"));});
}
void UGenesisSession::DeadKey(int32 Key)
{
	if (Key==3||Key==10||Key==11||Key==12) {DeadRow=1-DeadRow;C->Sound(C->UiMove,.5f);}
	else if (Key==9||Key==1) DeadChoose(DeadRow);
}
void UGenesisSession::DeadClick(float X,float Y,float W)
{
	for (int32 I=0;I<2;I++) if (GXDeadBox(I,W).IsInside(FVector2D(X,Y))) {DeadChoose(I);return;}
}
void UGenesisSession::DrawFaint(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	const auto& Co=FGXCoop::Get();
	H.DrawRect(FLinearColor(.05f,.004f,.002f,.5f*FMath::SmoothStep(.2f,1.6f,GXFaint-Faint)),0,0,W*K,1080*K);
	H.Middle(GX("YERƏ YIXILDIN","YOU ARE DOWN","YERE YIĞILDIN"),W/2,380,Red,2.4f);
	H.Middle(FString::Printf(TEXT("%s: %s   %d %s"),*Co.Friend,*GX("səni ayağa qaldıra bilər","can help you up","seni ayağa kaldırabilir"),int32(FVector::Dist2D(Co.They.At,C->GetActorLocation())/100),*GX("m uzaqda","m away","m uzakta")),W/2,476,Text,1.2f);
	H.DrawRect(Line,(W/2-230)*K,540*K,460*K,8*K);
	H.DrawRect(Copper,(W/2-230)*K,540*K,460*K*Faint/GXFaint,8*K);
	H.Middle(GX("Enter   Gözləmə","Enter   Do not wait","Enter   Bekleme"),W/2,570,Muted,1.f);
}
FString UGenesisSession::WhoseBag(const FGXUnit& D) const
{
	const FString Who=D.Recipe.IsNone()?FString():D.Recipe.ToString();
	if (D.Recipe=="PlaneBag") return Tr(TEXT("Təyyarənin çantası"),TEXT("The plane's bag"),TEXT("Uçağın çantası"));
	return Who==UWWUserSettings::Get()->Nick()?FString():UWWUserSettings::Shown(Who);
}
bool UGenesisSession::DrawDead(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	auto Box=[&](float X,float Y,float Width,float Height,FLinearColor Color){H.DrawRect(Color,X*K,Y*K,Width*K,Height*K);};
	if (Waking>0) {Box(0,0,W,1080,FLinearColor::Black);return true;}
	if (FadeIn>0) Box(0,0,W,1080,FLinearColor(0,0,0,FMath::SmoothStep(0.f,1.f,FadeIn))); // and the game is drawn over it as always
	if (Faint>0) {DrawFaint(H,W,K);return true;}
	if (Dead<=0) return false;
	Box(0,0,W,1080,Hex(0x0B1114,.8f*FMath::SmoothStep(.2f,1.6f,Dead)));
	const float Show=FMath::SmoothStep(.8f,GXDeadWait+.5f,Dead);
	if (Show<=0) return true;
	FGXPaint P(H,W,K);
	auto Middle=[&](const FString& V,float Y,FLinearColor Color,float Size){Color.A*=Show;P.Squeeze(V,W/2,Y+13*Size,20*Size,W-200,Color,nullptr,1);};
	{FLinearColor Tint=Red;Tint.A*=Show;P.Write(GX("Öldün","You died","Öldün"),W/2,372,110,Tint,TEXT("Bold"),1);}
	const FString How=DiedOf=="Fall"?GX("Hündürdən düşdün","You fell from too high","Yüksekten düştün")
		:DiedOf=="Wolf"?GX("Canavarlar səni yıxdı","The wolves brought you down","Kurtlar seni yere serdi")
		:DiedOf=="Boar"?GX("Qaban səni yıxdı","The boar brought you down","Yaban domuzu seni yere serdi")
		:DiedOf=="Stag"?GX("Maral səni buynuzu ilə vurdu","The stag gored you","Geyik boynuzuyla seni yere serdi")
		:DiedOf=="Tree"?GX("Ağac üstünə düşdü","The tree fell on you","Ağaç üstüne düştü")
		:DiedOf=="Hunger"?GX("Acından öldün","You starved","Açlıktan öldün"):FString();
	Middle(How,436,Text,1.25f);
	// Where his things are, first of all: nobody is to think that they are gone.
	const FVector Wakes=SafePlace();
	const bool bLeft=Dropped>0&&!Care->bKept;
	Middle(bLeft?FString::Printf(TEXT("%s   %d"),*GX("Heç nə itmədi. Əşyaların burada, çantada qalır:","Nothing is lost. Your things stay here in a bag:","Hiçbir şey kaybolmadı. Eşyaların burada, çantada kalıyor:"),Dropped)
		:Dropped>0?FString::Printf(TEXT("%s   %d"),*GX("Heç nə itmədi. Əşyaların üstündə qalır:","Nothing is lost. Your things stay with you:","Hiçbir şey kaybolmadı. Eşyaların üzerinde kalıyor:"),Dropped)
		:GX("Üstündə heç nə yox idi","You carried nothing","Üzerinde hiçbir şey yoktu"),492,Text,1.f);
	if (bLeft) Middle(FString::Printf(TEXT("%s   %s"),*GX("Pusula və xəritə yolu göstərəcək. Oyanacağın yerdən:","The compass and the map will show the way. From where you wake:","Pusula ve harita yolu gösterecek. Uyanacağın yerden:"),*Care->Way(Wakes,C->GetActorLocation())),524,Copper,1.f);
	const int32 Ago=FMath::Max(0,int32((S->Time-S->SavedTime)/60));
	Middle(S->SavedAt.IsZero()?GX("Hələ saxlamamısan: düşərgədə oyanacaqsan","Not saved yet: you wake at the camp","Henüz kaydetmedin: kampta uyanacaksın")
		:FString::Printf(TEXT("%s   %d %s"),*GX("Oyanacağın yer son saxladığın yerdir:","You wake where you last saved:","Uyanacağın yer son kaydettiğin yer:"),Ago,*GX("dəqiqə əvvəl","min ago","dakika önce")),bLeft?556:524,Muted,1.f);
	const FString Rows[]={GX("Yenidən doğul","Respawn","Yeniden doğ"),bUnsaved?GX("Saxlamadan menyuya qayıt","Return to the menu without saving","Kaydetmeden menüye dön"):GX("Menyuya qayıt","Return to the menu","Menüye dön")};
	if (bUnsaved) Middle(GX("Oyun saxlanılmadı, diskə yazmaq alınmadı. Yer aç və yenidən bas","The game was not saved, the disk could not be written to. Make room and press again","Oyun kaydedilemedi, diske yazılamadı. Yer aç ve tekrar bas"),800,Red,1.f);
	float MX=0,MY=0;
	const bool Mouse=UGameplayStatics::GetPlayerController(C,0)&&WWMouse(UGameplayStatics::GetPlayerController(C,0),MX,MY);
	for (int32 I=0;I<2;I++)
	{
		const FBox2D R=GXDeadBox(I,W);
		if (Mouse&&R.IsInside(FVector2D(MX/K,MY/K))) DeadRow=I;
		const bool On=I==DeadRow;
		FLinearColor Back=On?Copper:Dim,Word=On?OnEmber:Text;Back.A*=Show;Word.A*=Show;
		Box(R.Min.X,R.Min.Y,460,60,Back);
		P.Write(Rows[I],W/2,R.GetCenter().Y,30,Word,TEXT("SemiBold"),1);
	}
	return true;
}

// ---- dev: part of -gxeratest
void UGenesisSession::DeathTest()
{
#if !UE_BUILD_SHIPPING
	int32 Fail=0;
	auto Expect=[&](bool Good,const TCHAR* What){Fail+=!Good;UE_LOG(LogTemp,Display,TEXT("GENESIS DEATH %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),What);};
	const FVector Here=C->GetActorLocation();
	const auto Bag=C->Inventory->GetStacks();
	const auto Drops=S->Drops;
	const FVector WasAt=S->SavedAt;const FRotator WasView=S->SavedView;const float WasTime=S->SavedTime,Food=S->Food,Warm=S->Warmth,Health=C->Health;
	S->SavedAt=Here;S->SavedView=FRotator::ZeroRotator;S->SavedTime=S->Time;
	C->Inventory->SetStacks({});C->Inventory->Add("Axe",1);C->Inventory->Add("Wood",7);S->Held="Axe";
	const FVector Far=Land(Here+FVector(1900,600,0))+FVector(0,0,110); // farther than FGXNeeds::Keeps
	C->SetActorLocation(Far,false,nullptr,ETeleportType::TeleportPhysics);
	const int32 Things=Items.Num();
	Expect(C->Hurt(500,FVector::ZeroVector,FVector::ZeroVector,"Fall")&&!Alive()&&C->Health==0,TEXT("a deadly fall is the end"));
	Expect(C->Inventory->GetStacks().IsEmpty()&&S->Held.IsNone()&&Dropped==8,TEXT("nothing is left in the hands"));
	Expect(S->Drops.Num()==Drops.Num()+1&&S->Drops.Last().Kind=="Bag"&&S->Drops.Last().Output.Num()==2&&FVector::Dist2D(S->Drops.Last().Pos,Far)<60&&Items.Num()==Things+1,TEXT("all of it lies in a bag at that place"));
	Expect(!C->Hurt(50)&&S->Drops.Num()==Drops.Num()+1&&IsModal()&&Frozen()&&!Prowl(),TEXT("one dies once, and is left alone"));
	Expect(S->Down&&SafePlace().Equals(Here,1),TEXT("a game left on this screen goes on at the last save"));
	DeadChoose(0);Expect(Dead>0,TEXT("a click at once is not taken"));
	{
		const FString WasSlot=Slot,Wall=FPaths::ProjectSavedDir()/TEXT("SaveGames")/SlotFile(TEXT("Genesis_DeathTest"),SlotNo)+TEXT("_new.sav");const bool Keeps=NoSave;
		Save(true);Slot=TEXT("Genesis_DeathTest");NoSave=false;
		IFileManager::Get().MakeDirectory(*(Wall/TEXT("in the way")),true);
		Dead=5;DeadChoose(1);
		Expect(Dead>0&&bUnsaved&&!HasSave(SlotFile(Slot,SlotNo)),TEXT("a game that could not be saved is not left at the first press"));
		Expect(MayLeave(),TEXT("but at the second"));
		IFileManager::Get().DeleteDirectory(*Wall,false,true);
		bUnsaved=false;
		Expect(MayLeave()&&!bUnsaved&&HasSave(SlotFile(Slot,SlotNo)),TEXT("one that lies on the disk at the first"));
		for (const TCHAR* Copy:{TEXT(""),TEXT("_new"),TEXT("_backup")}) IFileManager::Get().Delete(*(FPaths::ProjectSavedDir()/TEXT("SaveGames")/SlotFile(Slot,SlotNo)+Copy+TEXT(".sav")),false,true,true);
		Slot=WasSlot;NoSave=Keeps;ToastTime=0;
	}
	Dead=5;DeadTick(.1f);DeadKey(12);Expect(DeadRow==1,TEXT("the arrows choose"));DeadKey(11);
	DeadKey(9);Expect(Dead<=0&&Waking>0&&C->Health==100&&S->Food>=45&&!S->Down,TEXT("respawn"));
	for (int32 I=0;I<400&&Waking>0;I++) DeadTick(.1f);
	Expect(Alive()&&FVector::Dist2D(C->GetActorLocation(),Here)<200&&C->GetCharacterMovement()->MovementMode!=MOVE_None,TEXT("at the place of the last save, and free to walk"));
	if (Items.Num()==Things+1)
	{
		C->SetActorLocation(Far,false,nullptr,ETeleportType::TeleportPhysics);
		Contact=Items.Last().Model.Get();Pending="Grab";Perform();Pending=NAME_None;Contact.Reset();
		Expect(C->Inventory->CountOf("Axe")==1&&C->Inventory->CountOf("Wood")==7&&S->Drops.Num()==Drops.Num()&&Items.Num()==Things,TEXT("the bag gives everything back and is gone"));
	}
	C->Inventory->SetStacks({});
	auto* Eyes=Cast<APlayerController>(C->GetController())?Cast<APlayerController>(C->GetController())->PlayerCameraManager.Get():nullptr;
	if (Eyes) Eyes->StartCameraFade(0,1,.45f,FLinearColor::Black,false,true); // on the way into the mine
	C->Hurt(500);
	Expect(!Alive()&&S->Drops.Num()==Drops.Num(),TEXT("no bag for empty hands"));
	Expect(Eyes&&!Eyes->bEnableFading,TEXT("the picture does not stay black for one who dies on the way"));
	Faint=1;C->GetCharacterMovement()->DisableMovement();Raised();
	Expect(C->GetCharacterMovement()->MovementMode==MOVE_Falling,TEXT("who fell from a ladder can walk again when helped up"));
	Revive();for (int32 I=0;I<400&&Waking>0;I++) DeadTick(.1f);
	C->SetActorLocation(Here,false,nullptr,ETeleportType::TeleportPhysics);
	C->Inventory->SetStacks({});C->Inventory->Add("Wood",7);C->Hurt(500);
	Expect(!Alive()&&Care->bKept&&S->Drops.Num()==Drops.Num()&&C->Inventory->CountOf("Wood")==7,TEXT("where he would wake his things stay with him"));
	Revive();for (int32 I=0;I<400&&Waking>0;I++) DeadTick(.1f);
	Expect(C->Inventory->CountOf("Wood")==7,TEXT("and he has them when he wakes"));
	Care->bKept=false;Care->Test();
	FadeIn=0;bTellBag=false;ToastTime=0;
	S->SavedAt=FVector::ZeroVector;Expect(!SafePlace().IsZero(),TEXT("a game never saved has a place too"));
	S->SavedAt=WasAt;S->SavedView=WasView;S->SavedTime=WasTime;S->Food=Food;S->Warmth=Warm;S->Drops=Drops;S->Down=false;C->Health=Health;C->Heal=1;
	C->Inventory->SetStacks(Bag);C->SetActorLocation(Here,false,nullptr,ETeleportType::TeleportPhysics);
	UE_LOG(LogTemp,Display,TEXT("GENESIS DEATH TEST %s"),Fail?TEXT("FAIL"):TEXT("PASS"));
#endif
}
#undef GX
