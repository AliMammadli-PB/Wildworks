#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "WWResourceNode.h"
#include "Engine/StaticMeshActor.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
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
	S->Held=S->Held.IsNone() && Axe?FName("Axe"):S->Held!="Pick"&&Pick?FName("Pick"):NAME_None;
	Equip=.32f;
}
void UGenesisSession::Interact()
{
	if (Pickup>=0)
	{
		Contact=Items[Pickup].Model.Get();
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
		if(I<0 || FVector::Dist(Items[I].Model->GetActorLocation(),C->GetActorLocation())>440)return;
		const auto P=Items[I];
		if (!C->Inventory->Add(P.Kind,P.Count))return;
		if(P.Id>0)S->Collected.Add(P.Id);
		else S->Drops.RemoveAll([&](const FGXUnit& U){return U.Id==-P.Id;});
		Feedback(FString::Printf(TEXT("+%d   %s"),P.Count,*Name(P.Kind)));
		C->Sound(C->PickSounds,.8f);
		P.Model->Destroy(); Items.RemoveAt(I); Pickup=-1;
	}
	if(Pending=="Chop")
	{
		LookAt();
		auto* A=Cast<AWWResourceNode>(Focus.Get());
		if (!A || A!=Contact.Get() || S->Held.IsNone())return;
		if (A->Hit(C->Inventory,S->Held=="Axe"?EWWTool::Axe:EWWTool::Pickaxe,C->GetActorLocation()))
		{
			C->Jolt(1.8f);
			Feedback(FString::Printf(TEXT("+%d   %s"),A->YieldPerHit,*Name(A->Item)));
			if(A->bSpent)S->Cut.AddUnique(A->GetActorLocation());
		}
		else Feedback(GXT("Aləti dəyiş   Q","Switch tool   Q","Alet değiştir   Q"));
	}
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
		const auto& List=C->bBuild?Plans:Recipes;
		if(!List.IsValidIndex(Page*8+N))return;
		const FGenesisDef& D=S->Catalog->Entries[List[Page*8+N]];
		if(C->bBuild){Select(D.Item);return;}
		if (!CanMake(D,true)){Feedback(Cost(D));return;}
		C->Inventory->Add(D.Item,1); S->Milestones.AddUnique(D.Item);
		if(D.Item=="Axe"||D.Item=="Pick"){S->Held=D.Item;Equip=.36f;}
		Feedback(TEXT("+1   ")+Name(D.Item));
		C->Sound(C->PickSounds,.8f);
		Action=ActionLength=.52f; Pending="Craft";
		return;
	}
	if(C->bBuild)return;
	auto* U=Target();if(!U)return;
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
	else if(N==4 && U->Kind=="Miner" && U->Output.IsEmpty()&&S->Routes[Unit].IsEmpty())U->Open=!U->Open;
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
		if(C->bMenu && Key!=15 && Key!=10)return;
		if(C->bPack&&Key==10&&Selected>=0){Selected=-1;return;}
		const bool Back=Key==10||Key==15;
		if (!IsModal()&&!C->bBuild && Key==10) return;
		const bool Menu=Key==15&&!C->bPack&&!C->bBuild&&!C->bMenu;
		const bool Pack=Key==16&&!C->bPack;
		const bool Build=(Key==17&&!C->bBuild)||((Key==17||Back)&&C->bBuild&&!Building.IsNone());
		C->bPack=Pack;C->bBuild=Build;C->bMenu=Menu;
		C->BuildPick=-1; Building=NAME_None;StartId=0;
		if(Preview.IsValid())Preview->Destroy();
		Preview.Reset(); Page=0; Selected=-1;BagPage=0;ShowSuit=false;
		if(Menu)Save();
		return;
	}
	if(C->bMenu)return;
	if(IsModal())
	{
		if(C->bPack&&!ShowSuit&&CraftKey(Key))return;
		int32 Pages=((C->bPack?Recipes.Num():Plans.Num())+7)/8;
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
		if (S->Held.IsNone()) {Interact();return;}
		Action=ActionLength=S->Held=="Axe"?.77f:.92f;
		Pending="Chop";Contact=Focus;bContact=false;C->Sound(C->SwishSounds,.28f);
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
	if(bPlaced&&!Ground&&(SolidWait+=Dt)>2){ SolidWait=0; MakeSolid(); } // more of the map streams in as the player walks
	if(const FVector P=C->GetActorLocation(); Ground&&P.Size2D()>23800)
	{
		const FVector2D In=FVector2D(P).GetSafeNormal()*23800;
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
	// dev: -wwfilm=frames plays a fixed scene for the camera (WWGameMode saves the frames): two axe swings, the pick,
	// a swing, empty hands, a walk and a run. Tools/anim_film.ps1 makes a video of it.
	if(static int32 Frames=0;Frames||FParse::Value(FCommandLine::Get(),TEXT("wwfilm="),Frames))
	{
		static float Clock=-2; static int Step=0; // two seconds to settle first
		static const struct{float At;int Key;} Script[]={{1,20},{2.4f,20},{3.8f,19},{5,20},{6.6f,19}}; // 20 uses the tool, 19 takes the next one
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
	if(!IsModal())LookAt();
	if (Action>0)
	{
		Action=FMath::Max(0.f,Action-Dt);
		if(!bContact&&Action<=ActionLength*.43f){bContact=true;Perform();}
		if(Action<=0)Pending=NAME_None;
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
