#include "GenesisSession.h"
#include "UnrealClient.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "WWResourceNode.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/DecalComponent.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

#define GXT(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
bool UGenesisSession::IsModal() const {return Title>0||C->bMenu||C->bPack||(C->bBuild&&Building.IsNone());}
void UGenesisSession::CycleTool()
{
	const bool Axe=C->Inventory->CountOf("Axe")>0,Pick=C->Inventory->CountOf("Pick")>0;
	S->Held=S->Held.IsNone()&&Axe?FName("Axe"):
  (S->Held.IsNone()||S->Held=="Axe")&&Pick?FName("Pick"):NAME_None;
 Equip=.32f;
}
void UGenesisSession::Interact()
{
 if(auto* Node=Cast<AWWResourceNode>(Focus.Get());Node&&!Node->bSpent&&Node->RequiredTool==EWWTool::Pickaxe)
 {
  if(C->Inventory->CountOf("Pick")==0)return;
  S->Held="Pick";
  Command(20);
  return;
 }
	if (Items.IsValidIndex(Pickup)&&Items[Pickup].Model.IsValid())
	{
		Contact=Items[Pickup].Model.Get();
		GrabPoint=Items[Pickup].Model->GetStaticMeshComponent()->Bounds.Origin;
		Action=ActionLength=.48f;Pending="Grab";bContact=false;
		return;
	}
	if (Station.IsValid()&&Focus.Get()==Station.Get())
	{
		S->Recording=true;
		Voice=16.67f;
		if(Radio)Radio->Stop();
		Radio=UGameplayStatics::SpawnSound2D(C,Sounds.FindRef("StationAZ"),1,1,0,nullptr,false,false);
		Save();
		return;
	}
	auto* U=Target();
	if (!U)return;
	if (U->Kind=="Bench"||U->Kind=="Kiln"){Command(16);Page=U->Kind=="Bench"?0:0;return;}
	if (U->Kind=="Door"){U->Open=!U->Open;return;}
	if(U->Tripped)
	{
		for(auto& Peer:S->Units)if(Peer.Circuit==U->Circuit)Peer.Tripped=false;
		Feedback(GXT("Şəbəkə yoxlanılır","Restarting circuit","Şebeke deneniyor"));return;
	}
	if(S->Def(U->Kind)->Power>0){Option(1);return;}
	Option(0);
}
void UGenesisSession::Perform()
{
	if(Pending=="Grab")
	{
		const int32 I=Items.IndexOfByPredicate([&](auto& P){return P.Model.IsValid()&&P.Model.Get()==Contact.Get();});
		if(I<0 || FVector::Dist(Items[I].Model->GetStaticMeshComponent()->Bounds.Origin,C->GetActorLocation())>440)return;
		const auto P=Items[I];
		if (!C->Inventory->Add(P.Kind,P.Count))return;
		if(P.Id>0)S->Collected.Add(P.Id);
		else S->Drops.RemoveAll([&](const FGXUnit& U){return U.Id==-P.Id;});
		// Leaves are stripped for fibre on the spot: fibre alone was too rare to make the first rope.
		const int32 Strands=P.Kind=="Leaf"&&C->Inventory->Add("Fiber",2)?2:0;
		Feedback(FString::Printf(TEXT("+%d   %s"),P.Count,*Name(P.Kind))+(Strands?FString::Printf(TEXT("      +%d   %s"),Strands,*Name("Fiber")):FString()));
		C->Sound(C->PickSounds,.8f);
		P.Model->Destroy(); Items.RemoveAt(I); Pickup=-1;
	}
	if(Pending=="Punch")
	{
		FHitResult H;
		const FVector Eye=C->Camera->GetComponentLocation(),Dir=C->Camera->GetForwardVector();
		if(C->GetWorld()->SweepSingleByChannel(H,Eye,Eye+Dir*92,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(7),FCollisionQueryParams(NAME_None,false,C)))
			if(auto* Part=H.GetComponent();Part&&Part->IsSimulatingPhysics())Part->AddImpulseAtLocation(Dir*1800,H.ImpactPoint);
	}
	if(Pending=="Chop")
	{
		LookAt();
		auto* A=Cast<AWWResourceNode>(Focus.Get());
		if (!A || A!=Contact.Get() || S->Held.IsNone()){UE_LOG(LogTemp,Verbose,TEXT("GENESIS chop: nothing in front (%s, was %s)"),*GetNameSafe(Focus.Get()),*GetNameSafe(Contact.Get()));return;}
		// The blade has to reach it: a ball swept out along the blow, as far as an arm and a tool go. Short of the trunk
		// it is a swing through air: no wood, no sound but the swing's own.
		FHitResult Bite;
		const FVector Eye=C->Camera->GetComponentLocation(),Dir=C->Camera->GetForwardVector();
		bool Met=C->GetWorld()->SweepSingleByChannel(Bite,Eye,Eye+Dir*240,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(12),FCollisionQueryParams(NAME_None,true,C))&&Bite.GetActor()==A;
		// A trunk is thin and its mesh is all it has to hit: where the ball slips past, the line the eyes look along decides.
		if(!Met&&FVector::Dist(Eye,Aim)<=240){Met=true;Bite.ImpactPoint=Aim;Bite.ImpactNormal=-Dir;Bite.Distance=FVector::Dist(Eye,Aim);}
		UE_LOG(LogTemp,Verbose,TEXT("GENESIS chop: %s, blade met %s at %.0f cm"),*A->GetName(),*GetNameSafe(Bite.GetActor()),Bite.Distance);
		if(!Met)return;
		if (A->Hit(C->Inventory,S->Held=="Axe"?EWWTool::Axe:EWWTool::Pickaxe,C->GetActorLocation(),Bite.ImpactPoint))
		{
			C->Jolt(2.6f);
			Halt=.07f;Bitten=0;
			Feedback(FString::Printf(TEXT("+%d   %s"),A->YieldPerHit,*Name(A->Item)));
			if(FParse::Param(FCommandLine::Get(),TEXT("gxgripqa")))UE_LOG(LogTemp,Display,TEXT("Grip QA %s remaining %d spent %d"),*A->Item.ToString(),A->HitsRemaining(),int(A->bSpent));
   if(A->bSpent)S->Cut.AddUnique(A->GetActorLocation());
			if(A->RequiredTool==EWWTool::Axe)Notch(A,Bite.ImpactPoint,Bite.ImpactNormal);
		}
		else Feedback(GXT("Aləti dəyiş   Q","Switch tool   Q","Alet değiştir   Q"));
	}
}
// The axe leaves its mark where it bit: bark scuffed, then bark off, then a notch down into the pale wood, wider and
// taller with every blow.
void UGenesisSession::Notch(AWWResourceNode* Tree, FVector At, FVector Normal)
{
	TArray<USceneComponent*> Kids;
	Tree->Mesh->GetChildrenComponents(false,Kids);
	UDecalComponent* Mark=nullptr;
	for(auto* K:Kids)if(auto* D=Cast<UDecalComponent>(K))Mark=D;
	if(Tree->bSpent){if(Mark)Mark->DestroyComponent();return;}
	const float Girth=Tree->TrunkRadius*Tree->GetActorScale3D().X, Deep=1-float(Tree->HitsRemaining())/FMath::Max(1,Tree->Hits);
	const int32 Stage=FMath::Clamp(int32((Deep-.01f)*3),0,2);
	auto* Wood=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Props/FX/M_Cut_%d.M_Cut_%d"),Stage,Stage));
	if(!Wood)return;
	if(!Mark)
	{
		Mark=UGameplayStatics::SpawnDecalAttached(Wood,FVector(Girth,10,5),Tree->Mesh,NAME_None,At,(-Normal.GetSafeNormal2D()).Rotation(),EAttachLocation::KeepWorldPosition);
		if(!Mark)return;
		Mark->SetFadeScreenSize(0);
	}
	Mark->SetDecalMaterial(Wood);
	Mark->DecalSize=FVector(Girth*.9f,11+9*Deep,6+7*Deep);
	Mark->MarkRenderStateDirty();
}
void UGenesisSession::DropItem()
{
	auto& Bag=C->Inventory->GetStacks();
	if(!Bag.IsValidIndex(Selected))return;
	FName K=Bag[Selected].Item;
	const FVector P=Land(C->GetActorLocation()+C->GetActorForwardVector()*120);
	if (P.Z<-125||!C->Inventory->Add(K,-1))return;
	if(S->Held==K) S->Held=NAME_None;
	auto& Drop=S->Drops.AddDefaulted_GetRef();
	Drop.Id=S->NextId++; Drop.Kind=K; Drop.Pos=P;
	auto* A=Spawn(K,P,0,false);
	auto* M=A->GetStaticMeshComponent();
	M->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	M->SetCollisionResponseToAllChannels(ECR_Ignore);
	M->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
	Items.Add({-Drop.Id,K,A,1}); Selected=-1;
}
void UGenesisSession::Option(int32 N)
{
	if (!bReady||Intro>0||Title||C->bMenu||Action>0)return;
	if(IsModal())
	{
		if(C->bPack&&!ShowSuit)
		{
			const TArray<int32> Shown=CraftList();
			const int32 I=CraftTop(Shown.Num())+N;
			if(Shown.IsValidIndex(I)){Craft=I;Selected=-1;Make(S->Catalog->Entries[Shown[I]]);}
			return;
		}
		if(C->bBuild){
   if(Shelves[Shelf].IsValidIndex(N)){
    C->Sound(C->UiSelect,.45f);
    Select(S->Catalog->Entries[Shelves[Shelf][N]].Item);
   }
   return;
  }
  if(!Recipes.IsValidIndex(Page*8+N))return;
  const FGenesisDef& D=S->Catalog->Entries[Recipes[Page*8+N]];
		if (!CanMake(D,true)){Feedback(Cost(D));return;}
		C->Inventory->Add(D.Item,1); S->Milestones.AddUnique(D.Item);
		if(D.Item=="Axe"||D.Item=="Pick"){S->Held=D.Item;Equip=.36f;}
		Feedback(TEXT("+1   ")+Name(D.Item));
		C->Sound(C->PickSounds,.8f);
		Action=ActionLength=.52f; Pending="Craft";
		return;
	}
	if(C->bBuild)return;
	auto* U=Target();
	if(!U)
	{
		// No machine in front: the number keys are the tool belt. 1 bare hands, 2 crafted axe, 3 crafted pick.
		static const FName Belt[]={NAME_None,"Axe","Pick"};
		if(N>=0&&N<UE_ARRAY_COUNT(Belt)&&(N==0||C->Inventory->CountOf(Belt[N])>0)&&S->Held!=Belt[N]){S->Held=Belt[N];Equip=.32f;}
		return;
	}
	if(N==0)
	{
		auto& Source=U->Kind=="Chest"?U->Input:U->Output;
		for(auto I:Source) C->Inventory->Add(I.Item,I.Count);
		Source.Reset();
	}
	else if(N==1)
	{
		const auto Copy=C->Inventory->GetStacks();
		int32 Room=U->Kind=="Chest"?200:32;
		for(auto I:U->Input)Room-=I.Count;
		for(auto I:Copy)
		{
			if(!S->Accepts(*U,I.Item)) continue;
			int32 Amount=FMath::Min3(Room,I.Count,5);
			if(Amount>0 && C->Inventory->Add(I.Item,-Amount)){WWStacks::Add(U->Input,I.Item,Amount);Room-=Amount;}
		}
	}
	else if(N==2){for(auto I:U->Input)C->Inventory->Add(I.Item,I.Count); U->Input.Reset();}
	else if(N==3 && S->Def(U->Kind)->Seconds>0&&!U->Upgrade && C->Inventory->Add("Gear",-1))U->Upgrade=true;
}
void UGenesisSession::Command(int32 Key)
{
	if(!bReady)return;
	if (Title && !C->bMenu && Key!=20) { TitleKey(Key); return; }
	if (Intro>0) { if(Key==15||Key==9||Key==20)Intro=.001f;return; }
	if(Key==13 && !Title) {Save();Feedback(NoSave?GXT("Sınaq rejimi","Test mode","Deneme modu"):GXT("Saxlanıldı","Saved","Kaydedildi"));return;}
	if(Key==14){ShowFPS=!ShowFPS;return;}
	if(Key==7 && TestWeather) {Weather=(Weather+1)%5;return;}
	if(Key==20 && IsModal())
	{
		int32 W,H;auto* PC=Cast<APlayerController>(C->GetController());
		float X,Y;
		if(PC&&PC->GetMousePosition(X,Y)){PC->GetViewportSize(W,H);if(H)Click(X*1080/H,Y*1080/H,W*1080.f/H);}
		return;
	}
	if(Key==15||Key==10||Key==16||Key==17)
	{
		if(C->bMenu&&Key==10)Key=15;
		if(C->bMenu&&Key!=15)return;
		if(C->bPack&&Key==10&&Selected>=0){Selected=-1;return;}
		const bool Back=Key==10;
		if (!IsModal()&&!C->bBuild && Key==10) return;
		const bool Menu=Key==15&&!C->bMenu;
		const bool Pack=Key==16&&!C->bPack;
		const bool Build=(Key==17&&!C->bBuild)||((Key==17||Back)&&C->bBuild&&!Building.IsNone());
		if(Pack||C->bPack){HoverCell=-1;if(Pack)C->Sound(C->UiSelect,.55f);else C->Sound(C->UiBack,.35f);}
  C->bPack=Pack;C->bBuild=Build;C->bMenu=Menu;
		C->BuildPick=-1; Building=NAME_None;StartId=0;
		if(Preview.IsValid())Preview->Destroy();
		Preview.Reset(); Page=0; Selected=-1;BagPage=0;ShowSuit=false;
		if(Menu)Save();
		if(!Title&&Key==15)
		{
			if(auto* PC=Cast<APlayerController>(C->GetController()))
			{
				PC->bShowMouseCursor=bPointer=Menu;
				if(Menu)PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false));
				else PC->SetInputMode(FInputModeGameOnly());
			}
			UGameplayStatics::SetGamePaused(C,Menu);
		}
		return;
	}
	if(C->bMenu)return;
	if(IsModal())
	{
		if(C->bPack&&!ShowSuit&&CraftKey(Key))return;
		if(C->bBuild){
   if(Key==11||Key==12||Key==3){
    Shelf=(Shelf+(Key==11?ShelfCount-1:1))%ShelfCount;
    C->Sound(C->UiMove,.35f);
   }
   return;
  }
  int32 Pages=(Recipes.Num()+7)/8;
		if(Pages<=0)return;
		if(Key==3||Key==12)Page=(Page+1)%Pages;
		if(Key==11)Page=(Page+Pages-1)%Pages;
		if(Key==4&&C->bPack)ShowSuit=!ShowSuit;
		if(Key==5&&C->bPack)DropItem();
		if(Key==18)Spin+=45;
		if(Key==6) {BagPage=(BagPage+1)%FMath::Max(1,(C->Inventory->GetStacks().Num()+11)/12);Selected=-1;}
		if (Key==1&&C->Inventory->GetStacks().IsValidIndex(Selected))
		{
			auto K=C->Inventory->GetStacks()[Selected].Item;
			if(K=="Axe"||K=="Pick"){S->Held=K;Command(16);}
		}
		return;
	}
	if (Action>0)return;
	if(C->bBuild)
	{
		if(Key==18)Yaw+=90;
		if(Key==20)Place();
		return;
	}
	if(Key==1)Interact();
	if(Key==2)Remove();
	if(Key==19)CycleTool();
	if(Key==20)
	{
		if(S->Held.IsNone())
		{
			JabLeft=!JabLeft;
			Action=ActionLength=.38f;Pending="Punch";bContact=false;
			C->Sound(C->SwishSounds,.23f);
			return;
		}
		Action=ActionLength=S->Held=="Hammer"?.68f:S->Held=="Axe"?.77f:.92f;
		Pending="Chop";Contact=Focus;bContact=false;Bitten=-1;C->Sound(C->SwishSounds,.28f);
	}
}
void UGenesisSession::Checkpoint()
{
	int32& I=S->Chapter;
	const auto Has=[&](FName K){return S->Milestones.Contains(K);};
	const bool Met[]={
		C->Inventory->CountOf("Fiber")>=3||Has("Rope"),Has("Rope"),Has("Axe"),C->Inventory->CountOf("Wood")>=8||Has("Bench"),
		Has("Bench")&&Has("Pick"),Has("Base")&&Has("Roof")&&Has("Door"),S->Recording,Has("Kiln"),Has("Ingot"),
		Has("Bio"),Has("Delivered"),Has("CoalGen"),Has("FuelGen"),false};
	while(I<UE_ARRAY_COUNT(Met)-1 && Met[I])I++;
}
static bool GXClicked=false; // once per run: a click that loads a map must not click again in the new map
void UGenesisSession::Tick(float Dt)
{
	if(!bReady)return;
	// dev: -gxfell=N stands at the nearest tree and strikes it N times, for pictures of the cut and of the fall.
	static int32 Fell=[]{int32 V=0;FParse::Value(FCommandLine::Get(),TEXT("gxfell="),V);return V;}();
	if(bPlaced&&Fell>0&&Intro<=0&&!Title&&Action<=0)
	{
		AWWResourceNode* Near=nullptr;
		for(TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
			if(A->RequiredTool==EWWTool::Axe&&!A->bSpent&&(!Near||FVector::DistSquared(A->GetActorLocation(),C->GetActorLocation())<FVector::DistSquared(Near->GetActorLocation(),C->GetActorLocation())))Near=*A;
		if(Near)
		{
			if(FVector::Dist2D(C->GetActorLocation(),Near->GetActorLocation()+FVector(150,0,0))>20)C->SetActorLocation(Near->GetActorLocation()+FVector(150,0,130));
			if(auto* PC=Cast<APlayerController>(C->GetController()))PC->SetControlRotation(FRotator(-4,180,0));
			S->Held="Axe";LookAt();Command(20);Fell--;
		}
	}
	auto* PC=Cast<APlayerController>(C->GetController()); if(!PC)return;
	// The ground ends 250 m out. Now that every mountain can be climbed, the walk stops at 238 m instead of at a fall.
	if(!bPlaced)
	{
		// A streamed map: hold the player in the air until the ground has arrived (or a minute has passed), then furnish it.
		auto* M=C->GetCharacterMovement(); M->GravityScale=0; M->Velocity=FVector::ZeroVector;
		auto* Streaming=C->GetWorld()->GetSubsystem<UWorldPartitionSubsystem>();
		PlaceWait+=Dt;
		if((PlaceWait>1.5f&&(!Streaming||Streaming->IsAllStreamingCompleted()))||PlaceWait>60){ M->GravityScale=1; Populate(); }
	}
	if(bPlaced&&!Ground&&(SolidWait+=Dt)>2){ SolidWait=0; MakeSolid(); RefreshTrail(); Pickup=-1; } // more of the map streams in as the player walks
	if(const FVector P=C->GetActorLocation(); Ground&&P.Size2D()>(Map==2?96000:23800))
	{
		const FVector2D In=FVector2D(P).GetSafeNormal()*(Map==2?96000:23800);
		C->SetActorLocation(FVector(In.X,In.Y,P.Z));
	}
	if (bPointer!=IsModal())
	{
		bPointer=IsModal(); PC->bShowMouseCursor=bPointer;
		if(bPointer) PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
		else PC->SetInputMode(FInputModeGameOnly());
	}
	if(Drag>=0)
	{
		const auto& Rows=WWSettingRows();
		float X,Y; int32 VW,VH; PC->GetViewportSize(VW,VH);
		if(!C->bMenu||!PC->IsInputKeyDown(EKeys::LeftMouseButton)||!Rows.IsValidIndex(Drag)){Drag=-1;UWWUserSettings::Get()->SaveSettings();}
		else if(VH&&PC->GetMousePosition(X,Y))Rows[Drag].Set(FMath::Clamp((X*1080/VH-(VW*540.f/VH-272+540))/240,0.f,1.f)); // the bar of GenesisHUD.cpp: 240 wide from the row's +540
	}
	// Automated regression check for Escape during construction (test worlds only).
	if(DevClick==0&&C->GetWorld()->GetTimeSeconds()>2&&FParse::Param(FCommandLine::Get(),TEXT("gxtest"))&&FParse::Param(FCommandLine::Get(),TEXT("gxescbuild")))
	{
		DevClick=1;
		if(!C->bBuild)Command(17);
		Command(15);
		UE_LOG(LogTemp,Display,TEXT("GENESIS Escape: menu=%d build=%d pack=%d"),int(C->bMenu),int(C->bBuild),int(C->bPack));
	}
	// dev: -gxclick=x,y (1080-high units) clicks there three seconds in, to test a menu button without a hand on the mouse
	if(static FString At; DevClick==0&&!GXClicked&&FParse::Value(FCommandLine::Get(),TEXT("gxclick="),At,false)&&C->GetWorld()->GetTimeSeconds()>3)
	{
		DevClick=1; GXClicked=true; int32 VW,VH; PC->GetViewportSize(VW,VH); FString A,B;
		if(At.Split(TEXT(","),&A,&B)&&VH){UE_LOG(LogTemp,Display,TEXT("GENESIS click %s"),*At);Click(FCString::Atof(*A),FCString::Atof(*B),VW*1080.f/VH);}
	}
	if (C->bPack && PC->IsInputKeyDown(EKeys::LeftMouseButton))
	{
		float X,Y;PC->GetInputMouseDelta(X,Y);Spin+=X*1.5f;
	}
	if (Title)
	{
		// The world turns slowly behind the menu.
		PC->SetControlRotation(FRotator(-3,PC->GetControlRotation().Yaw+Dt*2.2f,0));
		ToastTime-=Dt; S->Time+=Dt*.2f; WeatherTick(Dt);
		if (bPlaced&&Title&&FParse::Param(FCommandLine::Get(),TEXT("gxclick"))) Play(0,SaveInfo[0].IsEmpty()); // dev: as if Continue (or New game, with no save) was clicked
		return;
	}
	Average=FMath::Lerp(Average,Dt,FMath::Min(.2f,Dt*3));
#if !UE_BUILD_SHIPPING
 if(NoSave&&bPlaced&&FParse::Param(FCommandLine::Get(),TEXT("gxgripqa")))
 {
  static int32 Frame=0;
  static FVector Start=C->GetActorLocation();
  if(Frame==0)S->Held="Axe";
  if(Frame>=90&&Frame<152)C->AddMovementInput(FVector::ForwardVector);
  if(Frame==162){
   UE_LOG(LogTemp,Display,TEXT("Grip QA walked %.1f cm"),FVector::Dist2D(Start,C->GetActorLocation()));
   // Pick a clear, walkable spot at a real trunk. Allow the camera to settle before striking.
   double Best=1.e12;
   FVector Stand,Tree;
   FCollisionQueryParams Query(NAME_None,false,C);
   for(TActorIterator<AWWResourceNode> It(C->GetWorld());It;++It)
   {
    if(It->RequiredTool!=EWWTool::Axe||It->bSpent)continue;
    const FVector Base=It->GetActorLocation();
    for(int Angle=0;Angle<360;Angle+=30)
    {
     const FVector At=Base+FRotator(0,Angle,0).Vector()*108;
     const double Dist=FVector::DistSquared(At,C->GetActorLocation())+FVector::DistSquared(At,C->Camp)*.3;
     if(Dist>=Best||Angle>90)continue;
     FHitResult Floor,Ray;
     if(!C->GetWorld()->LineTraceSingleByChannel(Floor,At+FVector(0,0,110),At-FVector(0,0,80),ECC_WorldStatic,Query)||Floor.ImpactNormal.Z<.93)continue;
     const FVector Pos=Floor.ImpactPoint+FVector(0,0,101);
     if(C->GetWorld()->OverlapBlockingTestByChannel(Pos,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(44,97),Query))continue;
     if(!C->GetWorld()->LineTraceSingleByChannel(Ray,Pos+FVector(0,0,60),Base+FVector(0,0,152),ECC_Visibility,Query)||Ray.GetActor()!=*It)continue;
     Best=Dist; Stand=Pos; Tree=Base;
    }
   }
   if(Best<1.e12){
    C->GetCharacterMovement()->StopMovementImmediately();
    C->SetActorLocation(Stand,false,nullptr,ETeleportType::TeleportPhysics);
    PC->SetControlRotation((Tree+FVector(0,0,152)-Stand-FVector(0,0,60)).Rotation());
   }
  }
  if(Frame>=180&&Action<=0){
   LookAt();
   if(auto* Node=Cast<AWWResourceNode>(Focus.Get());Node&&!Node->bSpent&&Node->RequiredTool==EWWTool::Axe)Command(20);
  }
  if(Frame>=80&&Frame<365)
   FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/FString::Printf(TEXT("AnimQA/Grip/%04d.png"),Frame-80),true,false);
  if(++Frame==370)FPlatformMisc::RequestExit(false);
 }
#endif
	// dev: -wwfilm=frames plays a fixed scene for the camera (WWGameMode saves the frames): two axe swings, the pick,
	// a swing, empty hands, a walk and a run. Tools/anim_film.ps1 makes a video of it.
	if(static int32 Frames=0;!FParse::Param(FCommandLine::Get(),TEXT("gxminetest"))&&!FParse::Param(FCommandLine::Get(),TEXT("gxforagetest"))&&(Frames||FParse::Value(FCommandLine::Get(),TEXT("wwfilm="),Frames)))
	{
		static float Clock=-2; static int Step=0; // two seconds to settle first
		static const struct{float At;int Key;} Script[]={{1,20},{2.4f,20},{3.8f,19},{5,20},{6.6f,19},{7.1f,20},{7.6f,20}}; // 20 uses the tool, 19 takes the next one
		Clock+=Dt;
		if(Step<UE_ARRAY_COUNT(Script)&&Clock>Script[Step].At)Command(Script[Step++].Key);
		const bool Walk=Clock>8&&Clock<14, Fast=Clock>11&&Clock<14;
		if(Walk)C->AddMovementInput(FVector::ForwardVector);
		if(Fast!=C->bSprint)C->Sprint(Fast);
		PC->SetControlRotation(FRotator(-6,0,0));
	}
	if((AdaptClock+=Dt)>.5f&&!Title){AdaptClock=0;UWWUserSettings::Get()->Adapt(1/FMath::Max(Average,.001f));}
	ToastTime-=Dt;Voice-=Dt;
	if(!C->bMenu)
	{
		S->Time+=Dt;
		Acc+=Dt;
		while (Acc>=.1f){Acc-=.1f; S->Simulate(.1f);UpdateVisuals();Checkpoint();}
	}
	for(int32 I=0;I<S->Units.Num();I++)
	{
		auto& U=S->Units[I];if(U.Kind!="Door")continue;
		const float Old=U.Progress;
		U.Progress=FMath::FInterpConstantTo(U.Progress,U.Open?1.f:0.f,Dt,2.2f);
		if(Old!=U.Progress||U.Open)
		{
			const FRotator R(0,U.Yaw+U.Progress*95,0);
			const FVector Pivot(0,65,0);
			Bodies[I].Body->SetActorLocationAndRotation(U.Pos-FRotator(0,U.Yaw,0).RotateVector(Pivot)+R.RotateVector(Pivot),R);
		}
	}
	bool HoldMine=PC->IsInputKeyDown(EKeys::E);
	// Space held in the pack keeps making the chosen recipe, one hammer blow each, for as long as the materials last.
	if(C->bPack&&!C->bMenu&&!ShowSuit&&!Title&&Action<=0&&PC->IsInputKeyDown(EKeys::SpaceBar))
		if(const TArray<int32> List=CraftList();List.IsValidIndex(Craft)&&CanMake(S->Catalog->Entries[List[Craft]]))Make(S->Catalog->Entries[List[Craft]]);
#if !UE_BUILD_SHIPPING
 if(bPlaced&&NoSave&&FParse::Param(FCommandLine::Get(),TEXT("gxminetest")))
 {
  static TWeakObjectPtr<AWWResourceNode> Rock;
  static float Clock=0;
  Clock+=Dt;
  if(!Rock.IsValid()){
   UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Props/rock_moss_set_01/StaticMeshes/SM_Rock_03.SM_Rock_03"));
   if(Mesh){
    const auto Bounds=Mesh->GetBounds();
    const double Scale=75./Bounds.BoxExtent.GetMax();
    FVector Centre=Land(C->GetActorLocation()+FVector(185,0,0));
    Centre.Z+=Bounds.BoxExtent.Z*Scale;
    FTransform At(FQuat::Identity,Centre-Bounds.Origin*Scale,FVector(Scale));
    auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
    N->Item="Stone";N->RequiredTool=EWWTool::Pickaxe;N->TrunkRadius=0;N->Hits=4;N->YieldPerHit=2;
    N->Mesh->SetStaticMesh(Mesh);N->Mesh->SetCollisionProfileName(TEXT("BlockAll"));
    N->FinishSpawning(At);Rock=N;
   }
  }
  if(Rock.IsValid()&&Clock>=2&&Clock-Dt<2){
   FHitResult TestFloor;
   TestFloor.Component=Rock->Mesh;
   TestFloor.ImpactPoint=Rock->Mesh->Bounds.Origin;
   const bool Hard=C->SurfaceSound(TestFloor,.7f);
   bool Splash=false;
   if(Ground&&!WaterPlanes.IsEmpty()&&WaterPlanes[0].IsValid()){
    TestFloor.Component=nullptr;
    TestFloor.ImpactPoint=WaterPlanes[0]->Bounds.Origin;
    Splash=C->SurfaceSound(TestFloor,.7f);
   }
   UE_LOG(LogTemp,Display,TEXT("Mining QA rock surface=%d water surface=%d"),int(Hard),int(Splash));
  }
  if(Rock.IsValid()&&!Rock->bSpent){
   PC->SetControlRotation((Rock->Mesh->Bounds.Origin-C->Camera->GetComponentLocation()).Rotation());
   HoldMine=Clock>5;
  }
  if(Rock.IsValid()&&Rock->bSpent&&Clock>8&&Clock<9){
   UE_LOG(LogTemp,Display,TEXT("Mining QA broken, stone=%d"),C->Inventory->CountOf("Stone"));
   Clock=10;
   C->Inventory->Add("Fiber",3);
   Command(16);C->JumpKey(true);C->JumpKey(false);
   UE_LOG(LogTemp,Display,TEXT("Mining QA Space rope=%d forge=%d water=%d stone=%d"),C->Inventory->CountOf("Rope"),C->ForgeSounds.Num(),C->WaterSteps.Num(),C->StoneSteps.Num());
  }
 }
#endif
 if(!IsModal())LookAt();
 if(!IsModal()&&!C->bBuild&&Action<=0&&HoldMine)
 {
  auto* Node=Cast<AWWResourceNode>(Focus.Get());
  if(Node&&!Node->bSpent&&Node->RequiredTool==EWWTool::Pickaxe)Interact();
  else if(Unit<0&&Focus.Get()!=Station.Get()&&!C->bPack&&!C->bMenu&&!Frozen())Gather(); // E held: keeps picking up whatever lies in reach
 }
#if !UE_BUILD_SHIPPING
 if(bPlaced&&!IsModal()&&Action<=0&&C->GetWorld()->GetTimeSeconds()>=4&&FParse::Param(FCommandLine::Get(),TEXT("gxtest"))&&FParse::Param(FCommandLine::Get(),TEXT("gxforagetest")))
 {
  static int Step=0;
  static float Delay=0;
  const FName Goals[]={"Stone","Leaf","Branch","Stone"};
  if(Step<4)
  {
   const FVector Eye=C->Camera->GetComponentLocation();
   double Best=335;
   FVector Dir=FVector::ZeroVector;
   for(auto& I:Items)if(I.Kind==Goals[Step]&&I.Model.IsValid())
   {
    const FVector V=I.Model->GetStaticMeshComponent()->Bounds.Origin-Eye;
    if(V.Size()<Best){Best=V.Size();Dir=V;}
   }
   if(!Dir.IsNearlyZero())PC->SetControlRotation(Dir.Rotation());
   if(Delay<=.65f&&Delay+Dt>.65f&&FParse::Param(FCommandLine::Get(),TEXT("gxforageshots")))
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/FString::Printf(TEXT("AnimQA/Trail%d.png"),Step),true,false);
   Delay+=Dt;
   if(Delay>.8f&&Items.IsValidIndex(Pickup)&&Items[Pickup].Kind==Goals[Step])
   {
    UE_LOG(LogTemp,Warning,TEXT("ForageQA step %d target %s bag %d %d %d"),Step,*Goals[Step].ToString(),C->Inventory->CountOf("Stone"),C->Inventory->CountOf("Leaf"),C->Inventory->CountOf("Branch"));

    if(Step<3)Command(1);
    ++Step;Delay=0;
   }
  }
 }
#endif
	if (Action>0)
	{
		if(Halt>0)Halt-=Dt;else Action=FMath::Max(0.f,Action-Dt);
		if(!bContact&&Action<=ActionLength*.43f){bContact=true;Perform();}
		if(Action<=0){
   if(Pending=="Craft")C->Sound(C->ForgeSounds,.42f);
   Pending=NAME_None;
  }
	}
	Anim(Dt); WeatherTick(Dt);
	if((SinceSave+=Dt)>45.f && !NoSave)Save();
	if(ShowFPS)
	{
		Benchmark+=Dt;
		if(Benchmark>3) Samples.Add(Dt*1000);
		if(Benchmark>=18 && Samples.Num())
		{
			Samples.Sort();
			double Total=0;for(float V:Samples)Total+=V;
			UE_LOG(LogTemp,Display,TEXT("GENESIS sample %d frames, %.1f fps, p99 %.1f ms"),Samples.Num(),1000.*Samples.Num()/Total,Samples[FMath::FloorToInt(.99*Samples.Num())]);
			Samples.Reset();Benchmark=0;
		}
	}
}
#undef GXT
