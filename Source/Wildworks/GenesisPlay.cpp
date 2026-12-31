#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "GenesisScene.h"
#include "GenesisTables.h"
#include "GenesisCards.h"
#include "GenesisBuilder.h"
#include "GenesisLearn.h"
#include "GenesisFelt.h"
#include "GenesisLobby.h"
#include "GenesisFuel.h"
#include "GenesisStove.h"
#include "WWDiary.h"
#include "GenesisCoop.h"
#include "WWAnimal.h"
#include "UnrealClient.h"
#include "Engine/GameViewportClient.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWPad.h"
#include "WWSound.h"
#include "WWResourceNode.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "DrawDebugHelpers.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "UObject/UObjectIterator.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count);

#define GXT(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
bool UGenesisSession::Seated() const {return Tables->bChess||Tables->bDomino||Parlour->bCards||Felt->Up();}
bool UGenesisSession::IsModal() const {return bLedger||Learning()||Seated()||Dead>0||Faint>0||Title>0||C->bMenu||C->bPack||(C->bBuild&&Building.IsNone());}
void UGenesisSession::CycleTool()
{
	const bool Axe=C->Inventory->CountOf("Axe")>0,Pick=C->Inventory->CountOf("Pick")>0;
	S->Held=S->Held.IsNone()&&Axe?FName("Axe"):
  (S->Held.IsNone()||S->Held=="Axe")&&Pick?FName("Pick"):NAME_None;
 if(Axe||Pick)Clatter(TEXT("tool_touch"),4,nullptr,0,C->GetActorLocation()+FVector(0,0,30),.4f,1.1f,false);
 Equip=.32f;
}
void UGenesisSession::Interact()
{
	if(S->Sites.IsValidIndex(Plot)){PlotHeld=PlotFeed(true)?.001f:0;return;}
 if(auto* Node=Cast<AWWResourceNode>(Focus.Get());Node&&!Node->bSpent&&Node->RequiredTool==EWWTool::Pickaxe)
 {
  if(C->Inventory->CountOf("Pick")==0){SelfLacks("Pick");Feedback(GXT("Külüng lazımdır: iş masasında düzəlt","It needs a pickaxe: make one at the workbench","Kazma gerekli: tezgahta yap"));return;}
  S->Held="Pick";
  if(TooFar(Node))return; // the line on the screen says to come nearer
  Command(20);
  return;
 }
	if (Items.IsValidIndex(Pickup)&&Items[Pickup].Model.IsValid())
	{
		Contact=Items[Pickup].Model.Get();
		GrabPoint=Items[Pickup].Model->GetStaticMeshComponent()->Bounds.Origin;
		Action=ActionLength=.48f;Pending="Grab";bContact=false;GrabLeft=!GrabLeft;
		return;
	}
	if (Station.IsValid()&&Focus.Get()==Station.Get())
	{
		if(Signal->AtStation())return;
		if(bCoreAsk()&&S->Seen.Contains("Confession")&&Voice<=0)FeedCore();
		else if(Voice<=0||OnAir<0)Confess(); // it is not begun again while it is being said
		return;
	}
	if(const int32 Site=PlaceOf(Focus.Get());Site>=0){Listen(Site);return;}
	if(const FName Page1=NoteOf(Focus.Get());!Page1.IsNone()){ReadNote(Page1);return;}
	auto* U=Target();
	if (!U){SeaUse();return;}
	if (Signal->Takes(*U)) return;
	if (U->Kind=="Bench")
	{
		const FName At=U->Kind;
		Command(16);
		CraftAt=At;Craft=0;
		if(const auto* Want=NextGoal()) Craft=FMath::Max(0,CraftList().IndexOfByPredicate([&](int32 I){return S->Catalog->Entries[I].Item==Want->Item;}));
		return;
	}
	if (UGenesisSave::Crate(U->Kind)||U->Kind=="Kiln"){OpenChest(U->Id);return;}
	if (U->Kind=="Bed"){S->HomeBed=U->Id;if(BedTime())LieDown();else Parlour->SitBed(*U);return;}
	if (U->Kind=="Campfire")
	{
		if(!U->Output.IsEmpty()){const FName Dish=U->Output[FMath::Max(0,U->Output.IndexOfByPredicate([](const FWWStack& T){return T.Item!="Burnt"&&T.Item!="FishBurnt";}))].Item;Unload(U->Output);Self(*(TEXT("take.")+Dish.ToString()));if(U->Output.IsEmpty()){Feedback(Name(Dish)+TEXT("     ")+WWKeySays("Eat")+GXT("   Ye","   Eat","   Ye"));ToastTime=5;}} // the meat is done
		else if(!Stove->Ready(*U))Stove->Tell(*U);
		else {if(C->Inventory->CountOf("Meat")+C->Inventory->CountOf("Fish")>0)Self("roast");Option(1);C->Sound(C->PickSounds,.6f);if(U->Live)Shed(U->Pos+FVector(0,0,45),16,10,FLinearColor(1,.38f,.06f),3);}
		return;
	}
	if (UGenesisSave::Lights(U->Kind)){UseLight(*U);return;}
	if (U->Kind=="SaltRack")
	{
		if(!U->Output.IsEmpty()){Unload(U->Output);Self("take.DriedMeat");}
		else if(C->Inventory->CountOf("Meat")+C->Inventory->CountOf("Fish")+C->Inventory->CountOf("Salt")<=0)Feedback(GXT("Çiy ət və ya balıq, bir də duz lazımdır. Duz cənubdakı laqunun kənarındadır","It needs raw meat or fish, and salt. Salt lies by the lagoon in the south","Çiğ et ya da balık ve tuz gerekir. Tuz güneydeki lagünün kıyısında")),SelfLacks("Meat");
		else {Option(1);C->Sound(C->PickSounds,.6f);}
		return;
	}
	if (U->Kind=="Door"){U->Open=!U->Open;if(!U->Open)Self("build.Door");Clatter(TEXT("door_creak"),2,TEXT("creak"),3,U->Pos+FVector(0,0,110),.5f,1.f,false);return;}
	if (U->Kind=="PlayerHouse") {HouseUse(*U);return;}
	if (U->Kind=="Switch"){U->Open=!U->Open;S->Connect();C->Sound(C->UiSelect,.7f);return;}
	if(U->Tripped)
	{
		// With the same load it would blow again at once, so it says what is missing instead.
		const auto G=S->Grids.IsValidIndex(U->Circuit)?S->Grids[U->Circuit]:UGenesisSave::FGrid();
		const float Spare=G.Cells&&G.Stored>0?G.Cells*UGenesisSave::BatteryRate:0.f,Lack=G.Demand-G.Supply-Spare;
		if(Lack>0){SelfLacks("Power");Feedback(FString::Printf(TEXT("%s   %d kW"),*GXT("Güc çatmır, yenə atacaq. Generator əlavə et və ya maşın söndür. Çatmayan:","Not enough power, it would blow again. Add a generator or switch a machine off. Missing:","Güç yetmiyor, yine atar. Jeneratör ekle veya makine kapat. Eksik:"),FMath::CeilToInt32(Lack)));ToastTime=6;C->Sound(C->UiBack,.5f);return;}
		for(auto& Peer:S->Units)if(Peer.Circuit==U->Circuit)Peer.Tripped=false;
		C->Sound(C->UiSelect,.7f);
		if(G.Supply>G.Firm&&G.Demand>G.Firm+Spare){Feedback(FString::Printf(TEXT("%s   %d kW"),*GXT("Şəbəkə işə düşür. Külək zəifləsə, yenə ata bilər. Küləksiz çatmayan:","The grid starts. It may blow again when the wind drops. Missing without wind:","Şebeke açılıyor. Rüzgâr düşerse yine atabilir. Rüzgârsız eksik:"),FMath::CeilToInt32(G.Demand-G.Firm-Spare)));ToastTime=6;}
		else if(G.Most>G.Supply+Spare+.5f){Feedback(FString::Printf(TEXT("%s   %d kW"),*GXT("Şəbəkə işə düşür. Maşınların hamısı birdən işləsə, yenə atar. O halda çatmayan:","The grid starts. It will blow again if every machine works at once. Missing then:","Şebeke açılıyor. Bütün makineler birden çalışırsa yine atar. O zaman eksik:"),FMath::CeilToInt32(G.Most-G.Supply-Spare)));ToastTime=6;}
		else Feedback(GXT("Şəbəkə işə düşür","The grid starts","Şebeke açılıyor"));
		return;
	}
	if (U->Kind=="Smelter"){OpenChest(U->Id);return;} // what it melts is chosen there
	if(const int32 N=GivesE(*U);N>=0)Option(N);
	else if(FGXStove::Feeds(U->Kind))Stove->Tell(*U);
	else if(S->Def(U->Kind)->Power!=0&&U->Kind!="Lamp"&&U->Kind!="Windmill"&&U->Kind!="Solar")
	{
		SelfLacksAt(*U);
		Feedback(GXT("Burada götürməyə heç nə yoxdur, çantanda da ona lazım olan yoxdur","There is nothing to take here, and nothing in your pack that it needs","Burada alacak bir şey yok, çantanda da ona gereken yok"));
	}
}
// What E does at a machine: 0 takes what it has made, 1 gives it what it needs from the pack, -1 when there is neither.
int32 UGenesisSession::GivesE(const FGXUnit& U) const
{
	const bool bStore=UGenesisSave::Store(U.Kind);
	const float Makes=S->Def(U.Kind)->Power;
	if(Makes<=0&&!(bStore?U.Input:U.Output).IsEmpty())return 0;
	if(bStore||UGenesisSave::Relay(U.Kind)||UGenesisSave::Valve(U.Kind))return -1; // these take anything: the whole pack is given only by its own key
	if(FGXStove::Feeds(U.Kind))return Stove->Ready(U)?1:-1; // planks and rope do not go on a fire by themselves
	return C->Inventory->GetStacks().ContainsByPredicate([&](const FWWStack& T){return T.Count>0&&S->Accepts(U,T.Item)&&!S->Full(U,T.Item);})?1:-1;
}
FString UGenesisSession::TakesE(const FGXUnit& U) const
{
	if(UGenesisSave::Crate(U.Kind)||U.Kind=="Smelter")return GXT("     E   Aç","     E   Open","     E   Aç");
	const int32 N=GivesE(U);
	return N==0?GXT("     E   Götür","     E   Take","     E   Al"):N==1?GXT("     E   Yüklə","     E   Load","     E   Yükle"):FString();
}
void UGenesisSession::Perform()
{
	if(Pending=="Grab")
	{
		const int32 I=Items.IndexOfByPredicate([&](auto& P){return P.Model.IsValid()&&P.Model.Get()==Contact.Get();});
		if(I<0 || FVector::Dist(Items[I].Model->GetStaticMeshComponent()->Bounds.Origin,C->GetActorLocation())>440)return;
		const auto P=Items[I];
		if (P.Kind=="Bag") // what was left where the player fell: all of it, or as much as there is room for
		{
			auto* Left=S->Drops.FindByPredicate([&](const FGXUnit& U){return U.Id==-P.Id;});
			if (!Left) return;
			if (auto& Co=FGXCoop::Get();Co.Two()&&!bGuest) Co.Buried.Add(P.Id,Left->Output);
			Unload(Left->Output);
			C->Sound(C->PickSounds,.9f);
			if (!Left->Output.IsEmpty()) return; // Unload has said why
			if (const FString Who=WhoseBag(*Left);!Who.IsEmpty()) Feedback(GXT("Əşyaları səndədir: ","You carry the things of ","Eşyaları sende: ")+Who);
			else if (Left->Light) Feedback(GXT("Yerdə qalan yükü götürdün","You took up what had not fitted","Yerde kalan yükü aldın"));
			else {Self("bag");Feedback(GXT("Hər şeyin geri qayıtdı","You have your things back","Eşyaların geri döndü"));}
			S->Drops.RemoveAll([&](const FGXUnit& U){return U.Id==-P.Id;});
			P.Model->Destroy();Items.RemoveAt(I);Pickup=-1;
			if (S->Seek=="Bag"&&!S->Drops.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="Bag"&&!U.Light;})) S->Seek=NAME_None;
			return;
		}
		if (const int32 Free=RoomFor(P.Kind);P.Id<0&&Free>0&&Free<P.Count) // of a heap he put down himself, as much as goes in
		{
			auto* Heap=S->Drops.FindByPredicate([&](const FGXUnit& U){return U.Id==-P.Id;});
			if (!Heap) return;
			C->Inventory->Add(P.Kind,Free);
			Items[I].Count-=Free;Heap->Output={{P.Kind,Items[I].Count}};
			Feedback(FString::Printf(TEXT("+%d   %s"),Free,*Name(P.Kind)));Toward(P.Kind);
			C->Sound(C->PickSounds,.8f);
			return;
		}
		if (!Fits(P.Count,P.Kind)||!C->Inventory->Add(P.Kind,P.Count))return;
		if (P.Id>0) S->Did(P.Kind,P.Count); // taking up again what one put down is not gathering
		if(UGenesisSave::IsLoose(P.Id)){S->Lifted.Add(P.Id);S->LiftedAt.Add(S->Time);}
		else if(P.Id>0)S->Collected.Add(P.Id);
		else
		{
			S->Drops.RemoveAll([&](const FGXUnit& U){return U.Id==-P.Id;});
			if (auto& Co=FGXCoop::Get();Co.Two()&&!bGuest) Co.Buried.Add(P.Id,TArray<FWWStack>{FWWStack{P.Kind,P.Count}});
		}
		// Leaves are stripped for fibre on the spot: fibre alone was too rare to make the first rope.
		const int32 Strands=P.Id>0&&P.Kind=="Leaf"&&RoomFor("Fiber")>=2&&C->Inventory->Add("Fiber",2)?2:0;
		Feedback(FString::Printf(TEXT("+%d   %s"),P.Count,*Name(P.Kind))+(Strands?FString::Printf(TEXT("      +%d   %s"),Strands,*Name("Fiber")):FString()));
		if (!Toward(P.Kind)&&Strands) Toward("Fiber");
		C->Sound(C->PickSounds,.8f);
		// One word for one thing: what it is, while it is new to him; a remark later.
		if(const FName Named=*(TEXT("take.")+P.Kind.ToString());WWStacks::Count(S->Made,P.Kind)>24||!Self(Named))
			if((S->Seen.Contains(*(TEXT("Self.")+Named.ToString()))||WWStacks::Count(S->Made,P.Kind)>24)&&!Self(*(TEXT("again.")+P.Kind.ToString())))Self("again.take");
		P.Model->SetActorEnableCollision(false);
		Flights.Add({P.Model,P.Model->GetActorLocation(),0,float(P.Model->GetActorScale3D().X)});
		Items.RemoveAt(I); Pickup=-1;
	}
	if(Pending=="Punch")
	{
		FHitResult H;
		const FVector Eye=C->Camera->GetComponentLocation(),Dir=C->Camera->GetForwardVector();
		if(C->GetWorld()->SweepSingleByChannel(H,Eye,Eye+Dir*92,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(7),FCollisionQueryParams(NAME_None,false,C)))
		{
			auto* Tree=Cast<AWWResourceNode>(H.GetActor());
			const bool bTrunk=Tree&&Tree->RequiredTool==EWWTool::Axe;
			if(bTrunk)Self("wrong.fist");
			Clatter(bTrunk?TEXT("impact_wood_medium"):TEXT("impact_generic_light"),bTrunk?5:3,nullptr,0,H.ImpactPoint,bTrunk?.45f:.35f,1.f,false);
			C->Jolt(.6f);
			if(auto* Part=H.GetComponent();Part&&Part->IsSimulatingPhysics())Part->AddImpulseAtLocation(Dir*1800,H.ImpactPoint);
		}
	}
}
// What each held tool is in the hand: how long a blow takes, the part of it in which the edge can bite, how thick the
// edge is, how far arm and tool reach from the eye, and how hard it stops. One row per tool; a new tool is a new row.
const UGenesisSession::FGXTool& UGenesisSession::Tool(FName Held)
{
	static const FGXTool Tools[]={
		{"Axe",   .90f,.44f,.68f,3.f,185.f,3.2f,.10f,.20f},
		{"Pick",  .92f,.44f,.74f,4.f,200.f,3.2f,.15f,.13f},
		{"Hammer",.68f,.44f,.70f,4.f,150.f,1.6f,.05f,.06f}};
	for(const FGXTool& T:Tools)if(T.Name==Held)return T;
	return Tools[0];
}
// What lies on the ground is struck with a bent back: looking down he comes as far again as a fifth of his reach. From a metre off a heap of clay it only ever said to come nearer.
static float GXStretch(double Down){return 1+.2f*float(FMath::Clamp(-Down/.6,0.,1.));}
bool UGenesisSession::TooFar(const AWWResourceNode* Node) const
{
	const FVector To=Aim-C->Camera->GetComponentLocation();
	return To.Size()>Tool(Node->RequiredTool==EWWTool::Pickaxe?FName("Pick"):FName("Axe")).Reach*GXStretch(To.GetSafeNormal().Z);
}
// The blow itself. The click only starts the swing; wood is given when the tool's edge, followed frame by frame, crosses
// something. The edge's three points (sockets Blade_Top/Center/Bottom, measured from the mesh by Tools/tool_sockets.py)
// are taken where the tool is drawn, and each is carried out along its own line of sight to arm's reach: first-person
// arms are drawn closer and narrower than the world, so the place on screen where the edge meets the trunk and the place
// the hit is counted are the same point. Between two frames the path is cut into steps of two degrees, so a low frame
// rate cannot carry the edge through a trunk unnoticed. The first thing in the way is what was hit: never a tree behind it.
// ponytail: runs on the swinging player's machine; for co-op send SwingId, point and tool to the server and let it
// repeat this one sweep before it gives anything.
void UGenesisSession::Strike()
{
	if(Pending!="Chop"||bStruck||S->Held.IsNone())return;
	const FGXTool& T=Tool(S->Held);
	const float Progress=1-Action/ActionLength;
	if(!bSwished&&Progress>=T.From-.05f){bSwished=true;C->Sound(C->SwishSounds,.28f);} // the air is cut when the tool speeds up, not at the click
	const FTransform View=C->Camera->GetComponentTransform();
	const float Wide=FMath::Tan(FMath::DegreesToRadians(C->Camera->FieldOfView*.5f)); // the arms are drawn with a 90 degree lens, the world with the player's
	static const FName Points[]={"Blade_Top","Blade_Center","Blade_Bottom"};
	TArray<FVector,TInlineAllocator<3>> Now;
	for(FName Point:Points)
	{
		const FVector V=View.InverseTransformPosition(C->ToolMesh->GetSocketLocation(Point));
		Now.Add(V.X>4?FVector(V.X,V.Y*Wide,V.Z*Wide).GetSafeNormal():FVector::ZeroVector); // behind the eyes during the wind-up: nothing to meet
	}
	// Followed from before it can bite, so that even at a few frames a second the first step starts on the near side of the trunk.
	if(Progress<T.From||Edge.Num()!=Now.Num()){Edge=Now;EdgeAt=Progress;return;}
	const FVector Eye0=View.GetLocation();
	double Turn=0;
	for(int32 I=0;I<Now.Num();I++)if(!Now[I].IsZero()&&!Edge[I].IsZero())Turn=FMath::Max(Turn,FMath::Acos(FMath::Clamp(Now[I]|Edge[I],-1.,1.)));
	if(!Now[1].IsZero()&&Prey(Eye0,View.TransformVectorNoScale(Now[1]),T.Reach))
	{
		bStruck=bContact=true;Edge.Reset();Bitten=0;Halt=T.Stop;
		return;
	}
	if(S->Held=="Axe"&&Prune(Eye0,View.GetUnitAxis(EAxis::X),T.Reach))
	{
		bStruck=bContact=true;Edge.Reset();Bitten=0;Halt=T.Stop*.5f;
		return;
	}
	const int32 Steps=FMath::Clamp(FMath::CeilToInt32(Turn/FMath::DegreesToRadians(2.)),1,32);
	const FVector Eye=Eye0;
	FCollisionQueryParams Ask(NAME_None,true,C);
	// What the dot is on, near enough and with nothing before it, is what he strikes: at the blade centre crossing. The name under the dot promised it, and beside a
	// small stone or a low heap of clay the pick's own path went by and gave nothing (372). Only without such a thing does the swept blade decide.
	const bool bPick=S->Held=="Pick";
    FHitResult Aimed;
    AWWResourceNode* TrunkTarget=nullptr;
    if((bPick || S->Held=="Axe") && EdgeAt<=.57f && !Now[1].IsZero())
    {
        const FVector Forward=View.GetUnitAxis(EAxis::X);
        auto Finds=[&](const FVector& To,double Far){return C->GetWorld()->LineTraceSingleByChannel(Aimed,Eye,Eye+To*Far,ECC_Visibility,Ask);};
        bool bFound=Finds(Forward,T.Reach*GXStretch(Forward.Z));
        // The dot is on a trunk, but higher than he reaches: the cut opens straight below it, as high as the axe comes, not where the blade passes a metre lower.
        if(!bFound && !bPick && Forward.Z>0 && Finds(Forward,T.Reach*2) && Cast<AWWResourceNode>(Aimed.GetActor()))
            for(FRotator Lower=Forward.Rotation();!bFound && Lower.Pitch>0;)
            {
                Lower.Pitch-=3;
                bFound=Finds(Lower.Vector(),T.Reach);
            }
        if(bFound)
        {
            auto* Node=Cast<AWWResourceNode>(Aimed.GetActor());
            if(Node && !Node->bSpent && Node->RequiredTool==(bPick?EWWTool::Pickaxe:EWWTool::Axe) && Aimed.Distance>=25)
                TrunkTarget=Node;
        }
    }
    const bool bShow=FParse::Param(FCommandLine::Get(),TEXT("gxblade"));
	for(int32 Step=1;Step<=Steps;Step++)
	{
		FHitResult Best; Best.Distance=1e9f; FVector Way=FVector::ZeroVector;
		for(int32 I=0;I<Now.Num();I++)
		{
			if(Now[I].IsZero()||Edge[I].IsZero())continue;
			const FVector Dir=View.TransformVectorNoScale(FMath::Lerp(Edge[I],Now[I],double(Step)/Steps).GetSafeNormal());
			FHitResult H;
			bool bMet=false;
			for(int32 Loose=0;Loose<6;Loose++) // what only lies or leans about does not stop an axe: a dead branch against the trunk took the blows
			{
				bMet=C->GetWorld()->SweepSingleByChannel(H,Eye+Dir*25,Eye+Dir*T.Reach*GXStretch(Dir.Z),FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(T.Radius),Ask);
				const AActor* In=bMet?H.GetActor():nullptr;
				if(!In||!Items.ContainsByPredicate([In](const FGXPickup& P1){return P1.Model.Get()==In;}))break;
				Ask.AddIgnoredActor(In);bMet=false;
			}
#if !UE_BUILD_SHIPPING
			if(bShow)DrawDebugLine(C->GetWorld(),Eye+Dir*25,bMet?H.ImpactPoint:Eye+Dir*T.Reach*GXStretch(Dir.Z),bMet?FColor::Red:FColor::Green,false,2.f,0,.4f);
#endif
			if(!bMet)continue;
			if(!Cast<AWWResourceNode>(H.GetActor())&&!(S->Held=="Pick"&&TooBig(H.GetActor()))){Barred=H.GetActor();continue;} // a wall, a stone
			if(TrunkTarget && (!bPick || H.GetActor()!=TrunkTarget))continue; // the point of the pick may meet it sooner
			// The swing goes far round. A tree beside him is not what he aims at: the nearest bark within twenty degrees of the dot is.
			if(const auto* Aside=Cast<AWWResourceNode>(H.GetActor());Aside&&Aside->RequiredTool==EWWTool::Axe&&(Dir|View.GetUnitAxis(EAxis::X))<.94){Barred=H.GetActor();continue;}
            if(H.Distance<Best.Distance){Best=H;Way=View.TransformVectorNoScale(Now[I]-Edge[I]).GetSafeNormal();}
		}
		if(TrunkTarget && FMath::Lerp(EdgeAt,Progress,float(Step)/Steps)>=.57f && !Best.GetActor())
        {
            bStruck=bContact=true;
            BiteAt=.57f;
            const FVector SwingWay=View.TransformVectorNoScale(Now[1]-Edge[1]).GetSafeNormal();
            Edge.Reset();
            Bite(Aimed,SwingWay,BiteAt);
            if(Bitten>=0)Action=ActionLength*(1-BiteAt);
            return;
        }
        if(Best.GetActor())
		{
#if !UE_BUILD_SHIPPING
			if(bShow){DrawDebugSphere(C->GetWorld(),Best.ImpactPoint,5,10,FColor::Yellow,false,4.f);DrawDebugLine(C->GetWorld(),Best.ImpactPoint,Best.ImpactPoint+Best.ImpactNormal*30,FColor::Cyan,false,4.f,0,.6f);}
#endif
			bStruck=bContact=true; Edge.Reset();
			// The tool stops where the edge met the wood, not where this frame would have carried it: a slow frame left it deep inside.
			BiteAt=FMath::Lerp(EdgeAt,Progress,float(Step)/Steps);
			Bite(Best,Way,BiteAt);
			if(Bitten>=0)Action=ActionLength*(1-BiteAt);
			return;
		}
	}
	Edge=Now;EdgeAt=Progress;
	if(Progress>=T.To)
	{
		bStruck=true; // through the air: no wood, no mark, no sound but the swing's own
		UE_LOG(LogTemp,Verbose,TEXT("GENESIS swing %d: %s met nothing%s%s"),SwingId,*S->Held.ToString(),Barred.IsValid()?TEXT(" but "):TEXT(""),Barred.IsValid()?*Barred->GetName():TEXT(""));
		if(Barred.IsValid())return; // something did stand there: he has not missed, and is not scolded
		if(Beasts.ContainsByPredicate([&](const auto& B){return B.IsValid()&&!B->bDead&&FVector::DistSquared(B->GetActorLocation(),C->GetActorLocation())<400.*400;}))Self("miss.beast");
		else if(++Missed>=3){Missed=0;Self("miss");}
	}
}
// The edge is on something that can be harvested. Everything a blow does happens here, once, at that point and moment:
// the node's count, the mark, the jolt, the stop of the tool. The node itself plays the sound and throws the chips there.
void UGenesisSession::Bite(const FHitResult& H,FVector Way,float Progress)
{
	auto* A=Cast<AWWResourceNode>(H.GetActor());
	const FGXTool& T=Tool(S->Held);
	if(!A) // a big stone on the rim of a bed: it only rings, low
	{
		auto Of=WWLoadSounds(TEXT("pick_stone"),7);if(Of.IsEmpty())Of=WWLoadSounds(TEXT("impact_mining"),5);
		if(!Of.IsEmpty())WWSay(C,Of[FMath::RandHelper(Of.Num())],H.ImpactPoint,EWWReach::Blow,.8f,FMath::FRandRange(.56f,.64f));
		C->Jolt(T.Jolt*.6f);
		Shed(H.ImpactPoint+H.ImpactNormal*3,2,9,FLinearColor(1,.62f,.22f),2);
		Halt=T.Stop; Bitten=0;
		Feedback(H.GetActor()->ActorHasTag("Small")?
			GXT("Külüng üçün çox böyükdür. Bu yatağı mədən maşını qazar, kiçik daşları özün sındıra bilərsən","Too big for a pickaxe. A miner can work this bed, the smaller stones you can break","Kazma için çok büyük. Bu yatağı maden makinesi kazar, küçük taşları kendin kırabilirsin"):
			GXT("Külüng üçün çox böyükdür. Bu yatağı mədən maşını qazar","Too big for a pickaxe. A miner can work this bed","Kazma için çok büyük. Bu yatağı maden makinesi kazar"));
		return;
	}
	UE_LOG(LogTemp,Verbose,TEXT("GENESIS swing %d: %s edge met %s at %.0f cm, %.0f%% through, %d blows left"),SwingId,*S->Held.ToString(),*A->GetName(),H.Distance+25,Progress*100,A->HitsRemaining());
	if(A->bSpent)return;
	A->RegrowSeconds=0; // the session's own clock brings it back (GrowBack), so that it holds through a save and a night's sleep
	auto Extra=[&](int32 Of){return S->Gift(0)==2&&Of>0?(Of+(SwingId&1))/2:0;}; // half as much again: every other blow where one gives one
	const bool bTree=A->RequiredTool==EWWTool::Axe;
	// Nothing is broken or felled that cannot be carried: it stands as it was, and he says that his pack is full. Of a tree the whole of it is
	// asked for at the first blow already, its crown too, so that nobody chops for nothing.
	const int32 Big=FMath::Max(1,A->Hits/6); // an old giant has a crown to match
	TArray<FWWStack> Gives={{A->Item,A->WholeYield()+Extra(A->WholeYield())}};
	if(bTree&&A->Item=="Wood")Gives.Append({{"Branch",2*Big},{"Leaf",3*Big},{"Fiber",2*Big}});
	if(bTree==(S->Held=="Axe")&&!FitsAll(Gives,"bag.full"))
	{
		Halt=T.Stop; Bitten=0;
		return;
	}
	if(!A->Hit(C->Inventory,S->Held=="Axe"?EWWTool::Axe:EWWTool::Pickaxe,C->GetActorLocation(),H.ImpactPoint,S->Held=="Axe"?BladeFlat():FVector::ZeroVector))
	{
		Self("wrong.tool");Feedback(GXT("Aləti dəyiş   Q","Switch tool   Q","Alet değiştir   Q"));
		Halt=T.Stop; Bitten=0; // the wrong tool glances off; it does not pass through
		return;
	}
	FGXCoop::Get().Blow(A->GetActorLocation(),H.ImpactPoint,C->GetActorLocation());
	const int32 More=Extra(A->Given()),Got=A->Given()+More; // all the wood of a tree comes at once, as it goes
	if(More>0)C->Inventory->Add(A->Item,More);
	if(Got>0)S->Did(A->Item,Got);
	C->Jolt(T.Jolt);
	Missed=0;
	HangTick(A);
	bSelfDown=A->bSpent;
	if(!bTree&&RoomFor(A->Item)<A->Owed())Self("bag.full"); // that was the last that went in
	else if(S->Held!="Axe") // what it is, while it is new to him; a remark later
	{
		const FName Named=*(TEXT("take.")+A->Item.ToString());
		if(!Self(Named)&&S->Seen.Contains(*(TEXT("Self.")+Named.ToString())))Self(A->Item=="Clay"?FName("again.Clay"):FName("again.ore"));
	}
	else if(!bSelfDown&&(C->Inventory->CountOf("Wood")<=0||!Self("take.Wood"))&&!Self("first.notch"))Self("chop"); // of wood he speaks when he has some
	Halt=T.Stop; Pull=T.Pull;Contact=A; Bitten=0; // the tool stops dead in the wood, then comes out against it
	FString Told1=Got>0?FString::Printf(TEXT("+%d   %s"),Got,*Name(A->Item)):FString();
	if(bTree)
	{
		if(A->bSpent)S->Seen.AddUnique("WoodLast");
		else if(!S->Seen.Contains("WoodLast"))Told1=GXT("Odun ağac yıxılanda gələcək. Eyni yerə vur","The wood comes when the tree falls. Strike the same place","Odun ağaç devrilince gelecek. Aynı yere vur"); // until he has felled one
		else if(A->Strayed())Told1=GXT("Eyni yerə vur","Strike the same place","Aynı yere vur");
	}
	if(!Told1.IsEmpty())Feedback(Told1);
	if(Got>0)Toward(A->Item);
	if(FParse::Param(FCommandLine::Get(),TEXT("gxgripqa")))UE_LOG(LogTemp,Display,TEXT("Grip QA %s remaining %d spent %d"),*A->Item.ToString(),A->HitsRemaining(),int(A->bSpent));
	if(A->RequiredTool==EWWTool::Axe)
	{
		const FVector Foot=A->GetActorLocation();
		const int32 Old=S->Wounds.IndexOfByPredicate([&](const FGXWound& W){return UGenesisSave::SameTree(W.Tree,Foot);});
		if(A->bSpent){if(Old>=0)S->Wounds.RemoveAtSwap(Old);}
		else if(A->Marked())
		{
			auto& W=Old>=0?S->Wounds[Old]:S->Wounds.AddDefaulted_GetRef();
			W.Tree=Foot;A->Wounds(W.Places,W.Blows,&W.Leans);
		}
	}
	if(A->bSpent)
	{
		if(A->RequiredTool==EWWTool::Axe&&!Self("tree.falls")&&S->Seen.Contains("Self.first.fell"))Self("again.wood");
		Fell(A->GetActorLocation(),A->CutPlace());
		if(A->Item=="Wood") // the crown comes with the trunk
		{
			Stow("Branch",2*Big);Stow("Leaf",3*Big);Stow("Fiber",2*Big);
			Feedback(FString::Printf(TEXT("+%d   %s      +%d   %s      +%d   %s"),Got,*Name(A->Item),2*Big,*Name("Branch"),3*Big,*Name("Leaf")));Toward(A->Item);
		}
	}
}
// A thing put down is thrown for real: a box as big as it is falls, meets the ground, a wall or a machine, and rolls to rest, and the thing is
// drawn where the box is. The box is a stand-in, because most things have no simple shape that could be moved. It aims at To, the free place
// that was looked for, so on level ground it comes down there.
static UBoxComponent* GXHurl(AActor* A,const FVector& From,const FVector& To)
{
	const auto* M=A->FindComponentByClass<UStaticMeshComponent>();
	if(!M||!M->GetStaticMesh())return nullptr;
	const FBoxSphereBounds Shape=M->GetStaticMesh()->GetBounds();
	const FVector Size=A->GetActorScale3D().GetAbs();
	auto* Box=NewObject<UBoxComponent>(A);
	Box->SetBoxExtent((Shape.BoxExtent*Size).ComponentMax(FVector(2.5))); // a sheet would slip through the ground
	Box->SetMobility(EComponentMobility::Movable);
	Box->SetCollisionProfileName(TEXT("PhysicsActor"));
	for(ECollisionChannel Free:{ECC_Pawn,ECC_Camera,ECC_Visibility})Box->SetCollisionResponseToChannel(Free,ECR_Ignore); // nobody trips over it, and the hand finds the thing itself
	Box->SetGenerateOverlapEvents(false);
	Box->SetWorldLocationAndRotation(From+A->GetActorQuat().RotateVector(Shape.Origin*Size),A->GetActorQuat());
	Box->RegisterComponent();
	Box->SetUseCCD(true);
	Box->SetPhysMaterialOverride(WWDull(A,.8f,.18f));
	Box->SetSimulatePhysics(true);
	Box->SetMassOverrideInKg(NAME_None,4);
	Box->SetLinearDamping(.05f);Box->SetAngularDamping(1.2f);
	const double Fly=.28+.0009*FVector::Dist(From,To);
	FVector Way=(To-From)/Fly;Way.Z=FMath::Min(Way.Z-.5*A->GetWorld()->GetGravityZ()*Fly,260.);
	Box->SetPhysicsLinearVelocity(Way);
	Box->SetPhysicsAngularVelocityInRadians(FQuat(FVector::UpVector,FMath::FRandRange(-.5f,.5f)).RotateVector(FVector::UpVector^(To-From).GetSafeNormal2D())*FMath::FRandRange(2.f,3.5f));
	return Box;
}
// The rock under them has come apart, or its rubble has sunk away: stones, branches and what was put down there do not stay in the air. Looked at
// twice, because a piece may lie under them for a moment longer.
void UGenesisSession::Unseat(FVector Middle,float Wide,float Wait)
{
	if(!C||!C->GetWorld())return;
	for(float More:{0.f,1.2f})
	{
		FTimerHandle Later;
		C->GetWorldTimerManager().SetTimer(Later,FTimerDelegate::CreateWeakLambda(this,[this,Middle,Wide]
		{
			for(const auto& Lies:Items)
			{
				auto* A=Lies.Model.Get();
				if(!A||Lies.Tree.IsValid()||A->IsHidden()||!A->GetActorEnableCollision()||FVector::DistSquared2D(A->GetActorLocation(),Middle)>FMath::Square(Wide)||FMath::Abs(A->GetActorLocation().Z-Middle.Z)>400)continue;
				if(Tosses.ContainsByPredicate([A](const FToss& T){return T.What.Get()==A;}))continue;
				const FBoxSphereBounds Box=A->GetStaticMeshComponent()->Bounds;
				FHitResult Under;FCollisionQueryParams Ask(NAME_None,true,C);Ask.AddIgnoredActor(A);SkipGround(Ask,Box.Origin);
				if(!C->GetWorld()->LineTraceSingleByChannel(Under,Box.Origin,Box.Origin-FVector(0,0,1000),ECC_WorldStatic,Ask)||Under.bStartPenetrating)continue;
				if(Box.Origin.Z-Box.BoxExtent.Z-Under.ImpactPoint.Z<7)continue; // it still lies on something
				const FVector From=A->GetActorLocation(),To=From-FVector(0,0,Box.Origin.Z-Box.BoxExtent.Z-Under.ImpactPoint.Z);
				A->GetRootComponent()->SetMobility(EComponentMobility::Movable);
				Tosses.Add({A,From,To,A->GetActorQuat()});
				GXHurl(A,From,To);
			}
		}),Wait+More,false);
	}
}
void UGenesisSession::DropItem(int32 N)
{
	auto& Bag=C->Inventory->GetStacks();
	if(!Bag.IsValidIndex(Selected))return;
	const FName K=Bag[Selected].Item;
	N=FMath::Min(N>0?N:PackAmount(),Bag[Selected].Count);
	FVector P=C->GetActorLocation()+C->GetActorForwardVector()*120;
	FHitResult Below; FCollisionQueryParams Q; Q.AddIgnoredActor(C); Q.bTraceComplex=true;
	bool bLies=false;
	// From the player's own height, so that indoors it lies on the floor and not on the roof; beside a trunk, standing or felled, and not in it.
	if(!Ground)for(float Turn:{0.f,35.f,-35.f,70.f,-70.f,180.f})
	{
		const FVector From=C->GetActorLocation()+C->GetActorForwardVector().RotateAngleAxis(Turn,FVector::UpVector)*120;
		FCollisionQueryParams Q1=Q;SkipGround(Q1,From);
		if(!C->GetWorld()->LineTraceSingleByChannel(Below,From,From-FVector(0,0,6000),ECC_WorldStatic,Q1))continue;
		if(const auto* Trunk=Cast<AWWResourceNode>(Below.GetActor());Trunk&&Trunk->RequiredTool==EWWTool::Axe)continue;
		P=Below.ImpactPoint;bLies=true;break;
	}
	if(!bLies)P=Land(P);
	if (P.Z<(Ground?-125.:-1000000.)||!C->Inventory->Add(K,-N))return;
	const bool bLast=C->Inventory->CountOf(K)<=0;
	if(S->Held==K&&bLast) S->Held=NAME_None;
	auto& Drop=S->Drops.AddDefaulted_GetRef();
	Drop.Id=S->NextId++; Drop.Kind=K; Drop.Pos=P; Drop.Output={{K,N}};
	auto* A=Spawn(K,P,0,false);
	auto* M=A->GetStaticMeshComponent();
	M->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	M->SetCollisionResponseToAllChannels(ECR_Ignore);
	M->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
	Items.Add({-Drop.Id,K,A,N}); PackTrash=NAME_None; if(bLast)Selected=-1;
	Feedback(FString::Printf(TEXT("-%d   %s"),N,*Name(K)));
	const FTransform Eye=C->Camera->GetComponentTransform();
	Tosses.Add({A,Eye.TransformPosition(FVector(45,18,-22)),A->GetActorLocation(),A->GetActorQuat()});
	A->GetRootComponent()->SetMobility(EComponentMobility::Movable);
	// Close to a wall the hand is not on the other side of it.
	if(FHitResult Wall;C->GetWorld()->LineTraceSingleByChannel(Wall,Eye.GetLocation(),Tosses.Last().From,ECC_WorldStatic,Q))Tosses.Last().From=FMath::Lerp(Eye.GetLocation(),Wall.ImpactPoint,.6);
	GXHurl(A,Tosses.Last().From,A->GetActorLocation());
}
void UGenesisSession::Option(int32 N)
{
	if (!bReady||bFilm||Intro>0||Sleep>0||Title||C->bMenu||Action>0||bPhoto||!Alive())return;
	if(bLedger){if(N<2&&S->OpenGift()>=0)TakeGift(N);else Speak(N);return;}
	if(Learning()){Lore->Pick(N);return;}
	if(bAsk){if(N<2)Choose(N);return;}
	if(IsModal())
	{
		if(Seated())return; // at a board or at the cards a number makes nothing
		if(C->bPack&&ChestOpen){if(N<2)ChestAll(N==1);else Stove->Key(N-2);return;}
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
		if (CanMake(D)&&!FitsMade(D)) return;
		if (!CanMake(D,true)){SelfLacks(D);Feedback(Cost(D));return;}
		C->Inventory->Add(D.Item,1); S->Milestones.AddUnique(D.Item);S->Did(D.Item);
		if(D.Item=="Axe"||D.Item=="Pick"){S->Held=D.Item;Equip=.36f;}
		Feedback(TEXT("+1   ")+Name(D.Item));
		C->Sound(C->PickSounds,.8f);
		Action=ActionLength=.52f; Pending="Craft";
		return;
	}
	if(C->bBuild)return;
	auto* U=Target();
	if(!U||U->Kind=="Kiln"||U->Kind=="Bench"||U->Kind=="Bed"||U->Kind=="PlayerHouse") // these have a window or a key of their own: 1 took the melt out of the kiln without a word
	{
		// No machine in front: the number keys are the tool belt. 1 bare hands, 2 crafted axe, 3 crafted pick.
		static const FName Belt[]={NAME_None,"Axe","Pick"};
		if(C->bSwim)return;
		if(N>=0&&N<UE_ARRAY_COUNT(Belt)&&(N==0||C->Inventory->CountOf(Belt[N])>0)&&S->Held!=Belt[N]){S->Held=Belt[N];Equip=.32f;Clatter(TEXT("tool_touch"),4,nullptr,0,C->GetActorLocation()+FVector(0,0,30),.4f,1.1f,false);}
		return;
	}
	if(N==0)
	{
		Unload(UGenesisSave::Store(U->Kind)?U->Input:U->Output);
	}
	else if(N==1)
	{
		const auto Copy=C->Inventory->GetStacks();
		const bool bFire=FGXStove::Feeds(U->Kind);
		if(bFire)Stove->Quick(*U);
		for(auto I:Copy)
		{
			if(!S->Accepts(*U,I.Item)||I.Item=="Axe"||I.Item=="Pick"||I.Item=="Lantern"||(bFire&&WWFuel::Burns(I.Item))) continue; // tools stay with their owner
			for(int32 J=0;J<(U->Kind=="Campfire"?5:20)&&!S->Full(*U,I.Item)&&C->Inventory->Add(I.Item,-1);J++)WWStacks::Add(U->Input,I.Item,1);
		}
	}
	else if(N==2)Unload(U->Input);
	else if(N==3 && S->Def(U->Kind)->Seconds>0&&!UGenesisSave::Relay(U->Kind)&&U->Mark<(S->Era>=7?3:2))
	{
		const bool Light=U->Mark==2&&Has("Titanium")>=4;
		FGenesisDef Next;Next.Cost=UGenesisSave::MarkCost(U->Mark+1,Light);
		if(CanMake(Next,true)){U->Mark++;U->Light=Light;C->Sound(C->ForgeSounds,.8f);}
		else Feedback(Cost(Next));
	}
	else if(N==4)Cycle();
}
// The menu has just opened or shut: whose the mouse is, and whether the world stands still.
void UGenesisSession::MenuHolds()
{
	const bool bUp=C->bMenu;
	if(auto* PC=Cast<APlayerController>(C->GetController()))
	{
		PC->bShowMouseCursor=bPointer=bUp;
		if(bUp)PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false));
		else PC->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false)); // the click that brings the window back is a blow too
	}
	UGameplayStatics::SetGamePaused(C,(bFilm&&!Story->Live())||(FGXCoop::Get().Two()?FGXCoop::Get().bBreak:bUp)); // with a friend in it the world goes on; behind the pictures of a scene it stands still all the while
	if(bUp)UWWUserSettings::Get()->Rise();
}
void UGenesisSession::Command(int32 Key)
{
	if(!bReady)return;
	static const TCHAR* Names[]={TEXT("?"),TEXT("Take"),TEXT("Undo"),TEXT("Page"),TEXT("Suit"),TEXT("Drop"),TEXT("Pocket"),TEXT("Weather"),TEXT("Hour"),TEXT("Enter"),TEXT("right button"),TEXT("up"),TEXT("down"),TEXT("Save"),TEXT("Rate"),TEXT("Escape"),
		TEXT("Pack"),TEXT("Build"),TEXT("Turn"),TEXT("Tool"),TEXT("Strike"),TEXT("Lamp"),TEXT("Ledger"),TEXT("Eat"),TEXT("Copy"),TEXT("Map"),TEXT("Photo"),TEXT("There"),TEXT("28"),TEXT("29"),TEXT("left"),TEXT("Knock")};
	WWDiary::Did(Names[Key>0&&Key<int32(UE_ARRAY_COUNT(Names))?Key:0]);
	if (bFilm) // an old film has its own way out: any key, held. A scene of the story has none, only the menu stands over it
	{
		if (!Story->Plays()||bOpens||(!C->bMenu&&Key!=15)) return;
		if (C->bMenu&&(Lobby->EdgeRoll(Key)||(bLobby&&Key!=20&&Lobby->Key(Key)))) return;
		if (bSlots&&Key!=20) {SlotKey(Key);return;}
		if (C->bMenu&&Key!=20&&MenuKey(Key)) return;
		if (Key==15||(Key==10&&C->bMenu))
		{
			C->bMenu=!C->bMenu;bSettings=bLobby=bUnsaved=false;PauseRow=0;
			C->Sound(C->bMenu?C->UiSelect:C->UiBack,.4f);
			MenuHolds();
			return;
		}
		if (Key!=20) return;
		float X,Y;int32 VW,VH;
		if (auto* PC=Cast<APlayerController>(C->GetController());PC&&WWMouse(PC,X,Y)) {PC->GetViewportSize(VW,VH);if (VH) Click(X*1080/VH,Y*1080/VH,VW*1080.f/VH);}
		return;
	}
	if (bOpens) return;
	if (Key==15&&!Title&&(!bPlaced||bGetsReady)) return; // there is no game yet to stand still behind the menu
	if ((Key==18||Key==23)&&WWPad::Used()&&!IsModal()&&Lobby->Answer(Key==23)) return; // the pad has no 1 and 2: its cross answers a friend
	if (Lobby->EdgeRoll(Key)) return;
	if (Felt->Key(Key)) return;
	if (Tables->ChessKey(Key)||Tables->DominoKey(Key)||Lore->Key(Key)||Parlour->Key(Key)) return;
	if (bLobby && Key!=20 && Lobby->Key(Key)) return;
	if (Title && !C->bMenu && Key!=20) { TitleKey(Key); return; }
	if (bSlots && Key!=20) { SlotKey(Key); return; }
	if (C->bMenu && Key!=20 && Intro<=0 && MenuKey(Key)) return;
	if (Intro>0) { if(Key==15||Key==9||Key==20)Intro=.001f;return; }
	if (bReturn) { if(Key==1||Key==9||Key==15||Key==20){bReturn=false;DarkFor=.5f;C->Sound(C->UiSelect,.6f);}return; }
	if (DarkFor>0) return;
	if (TrackKey(Key)||ShoreKey(Key)) return;
	if(Sleep>0||Waking>0||(bDreams&&Key!=15))return;
	if(Faint>0){if(Key==9){bLost=true;Faint=0;Die(FaintBy);}return;}
	if(Dead>0&&Key!=20){DeadKey(Key);return;}
	if(Key==1&&ByFallen())return; // the hands go to the friend first
	if(PhotoKey(Key))return;
	if(NoteKey(Key))return;
	if(MapKey(Key))return;
	if(Key==31){Signal->Knock();return;}
	if(Signal->InHand()&&!IsModal()&&(Key==20||Key==19||Key==17)){Signal->PutAway();C->Sound(C->PickSounds,.25f);if(Key==20)return;} // the hands are wanted for something else
	if((Aboard||Driving>=0)&&!IsModal()&&Key==1){SeaUse();return;}
	if(Key==1&&!IsModal()&&LadderUse())return;
	if(Climbing()&&!IsModal()&&(Key==2||Key==17||Key==19||Key==24||(Key==20&&!Title)))return; // both hands are on the rungs
	if((Aboard||Driving>=0)&&!IsModal()&&(Key==2||Key==17||Key==19||Key==24||(Key==20&&!Title)))return; // both hands are on the oar, or the wheel
	if(Key==20&&!C->bSwim&&EndKnock())return;
	if(C->bSwim&&!IsModal()&&(Key==17||Key==19||Key==24||(Key==20&&!Title))){Feedback(GXT("Üzərkən əllərin boş deyil","Your hands are busy swimming","Yüzerken ellerin dolu"));return;}
	if(bLedger&&Key!=20&&Key!=14&&Key!=13){bLedger=false;C->Sound(C->UiBack,.35f);if(Key!=16&&Key!=17)return;}
	if(bAsk&&Key!=20&&Key!=14){bAsk=false;if(Key==1||Key==10||Key==15)return;}
	if(Planning())
	{
		if(Key==18||Key==11||Key==12){PlanTurn+=Key==12?-90:90;PlanNext=0;C->Sound(C->UiMove,.3f);return;}
		if(Key==20){PlacePlan();return;}
		if(Key!=13&&Key!=14&&Key!=21&&Key!=23){DropPlan();C->Sound(C->UiBack,.35f);if(Key==24||Key==10||Key==15)return;}
	}
	if(WreckKey(Key))return;
	if(Key==24){if(!IsModal()&&!C->bBuild&&Action<=0)CopyAround();return;}
	if(Key==22){if(!IsModal()&&!C->bBuild&&!Title){bLedger=true;C->Sound(C->UiSelect,.55f);}return;}
	if(Key==21){if(!IsModal())Lantern();return;}
	if(Key==23)
	{
		if(C->bMenu||Title)return;
		if(const auto& Bag=C->Inventory->GetStacks();C->bPack&&!ShowSuit&&Bag.IsValidIndex(Selected)&&MealOf(Bag[Selected].Item))EatChosen();
		else if(!bEating)Eat();
		return;
	}
	if(Key==13 && !Title)
	{
		Self("first.save");
		const bool bKept=SavePoint();
		if(!Save(true)&&!NoSave)return; // it has said so
		Snap();
		Feedback(NoSave&&!bGuest?GXT("Sınaq rejimi","Test mode","Deneme modu"):!bKept?GXT("Saxlanıldı. Ölsən, əvvəl saxladığın yerdə doğulacaqsan","Saved. If you die, you come back to where you saved before","Kaydedildi. Ölürsen daha önce kaydettiğin yerde doğacaksın")
			:Aboard||C->bSwim?GXT("Saxlanıldı. Ölsən, axırıncı dəfə durduğun quruda doğulacaqsan","Saved. If you die, you come back to where you last stood on land","Kaydedildi. Ölürsen en son bastığın karada doğacaksın")
			:GXT("Saxlanıldı. Ölsən, bu yerdə doğulacaqsan","Saved. If you die, you come back here","Kaydedildi. Ölürsen burada doğacaksın"));
		return;
	}
	if(Key==14){ShowFPS=!ShowFPS;return;}
	if(Key==27)
	{
		if(!IsModal()&&FGXCoop::Get().Two())
		{
			const FVector Eye=C->Camera->GetComponentLocation(),Way=C->Camera->GetForwardVector();
			FHitResult Hit;FCollisionQueryParams Q(NAME_None,false,C);
			if(C->GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+Way*60000,ECC_Visibility,Q)){FGXCoop::Get().Point(Hit.ImpactPoint+FVector(0,0,20));C->Sound(C->UiMove,.6f);}
		}
		return;
	}
	if(Key==9&&!IsModal()&&!C->bBuild&&FGXCoop::Get().Two()){FGXCoop::Get().Write();return;}
	if(Key==7 && TestWeather) {Weather=(Weather+1)%5;return;}
	if(Key==20 && IsModal())
	{
		int32 W,H;auto* PC=Cast<APlayerController>(C->GetController());
		float X,Y;
		if(PC&&WWMouse(PC,X,Y)){PC->GetViewportSize(W,H);if(H)Click(X*1080/H,Y*1080/H,W*1080.f/H);}
		return;
	}
	if(Key==15||Key==10||Key==16||Key==17)
	{
		if(C->bMenu&&Key==10)Key=15;
		if(C->bMenu&&Key!=15)return;
		if(C->bPack&&!ShowSuit&&Key==10&&(ChestOpen||HoverCell>=0||!PackMenu.IsNone()))return; // the right button is for the thing under the pointer: PackTick, ChestTick
		if(C->bPack&&Key==10&&Selected>=0){Selected=-1;return;}
		const bool Back=Key==10;
		if (!IsModal()&&!C->bBuild && Key==10) return;
		const bool Menu=Key==15&&!C->bMenu&&!C->bPack&&!C->bBuild; // out of the pack, a chest, the kiln or the building list Escape leads back to the game
		const bool Pack=Key==16&&!C->bPack;
		const bool Build=(Key==17&&!C->bBuild)||((Key==17||Back)&&C->bBuild&&!Building.IsNone());
		if(Pack||C->bPack){HoverCell=-1;if(Pack)C->Sound(C->UiSelect,.55f);else C->Sound(C->UiBack,.35f);}
  C->bPack=Pack;C->bBuild=Build;C->bMenu=Menu;
		if(Pack&&!CraftAt.IsNone()){CraftAt=NAME_None;Craft=0;}
		if(Build)if(const int32 Now1=Signal->ShelfNow();Now1>=0)Shelf=Now1;
		C->BuildPick=-1; Building=NAME_None;StartId=0;
		if(Preview.IsValid())Preview->Destroy();
		Preview.Reset(); Page=0; Selected=-1;BagPage=0;ShowSuit=false;ChestOpen=0;
		if(Menu){Save();Snap();bSettings=bLobby=bUnsaved=false;PauseRow=0;}
		if(!Title&&Key==15)MenuHolds();
		return;
	}
	if(C->bMenu)return;
	if(IsModal())
	{
		if(C->bPack&&ChestOpen){ChestKey(Key);return;}
		if(C->bPack&&!ShowSuit&&CraftKey(Key))return;
		if(C->bBuild){
   if(Key==9)Builder->PutNext();
   else if((Key==11||Key==12||Key==3)&&!Builder->HouseOnly()){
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
			else if(MealOf(K))EatChosen();
		}
		else if(Key==1&&C->bPack)Command(16); // the key that opened the workbench closes it
		return;
	}
	if (Action>0)
	{
		if(Key==20&&Pending=="Chop")Queued=.28f; // one more click is remembered for a moment and swings when this blow is over
		return;
	}
	if(C->bBuild)
	{
		if(UGenesisSave::Laid(Building)&&StartId)
		{
			// The wheel lifts the post, with the key for running it changes how the belt turns.
			if(auto* Hand=Cast<APlayerController>(C->GetController());(Key==11||Key==12)&&Hand&&Hand->IsInputKeyDown(WWKey("Run"))){BeltForm=(BeltForm+(Key==11?1:2))%3;C->Sound(C->UiMove,.3f);return;}
			if(Key==11||Key==12){BeltUp=FMath::Clamp(BeltUp+(Key==11?50:-50),0,600);C->Sound(C->UiMove,.3f);return;}
			if(Key==18){if(!BeltPosts.IsEmpty()){BeltPosts.Pop();if(!BeltTurns.IsEmpty())BeltTurns.Pop();if(!BeltForms.IsEmpty())BeltForms.Pop();C->Sound(C->UiBack,.35f);}return;}
		}
		if(Key==18||Key==11||Key==12)
		{
			// One rule for all that is placed: the wheel turns it, with the key for running held it changes its height or its shape.
			auto* PC=Cast<APlayerController>(C->GetController());
			if(Key!=18&&PC&&PC->IsInputKeyDown(WWKey("Run")))
			{
				if(Building=="RoofSlope"||Building=="RoofPeak"){const float Was=Yaw;Select(Building=="RoofSlope"?"RoofPeak":"RoofSlope");Yaw=Was;}
				else if(Building=="Platform"){Raise=FMath::Clamp(Raise+(Key==11?100:-100),0,3000);C->Sound(C->UiMove,.3f);}
			}
			else Swivel(Key==18?0:Key==11?1:-1);
			return;
		}
		if(Key==20)
		{
			const FName What=Building;const int32 Stood=S->Units.Num()+S->Links.Num()+BeltPosts.Num();const bool bLed=bBend;
			Place();
			if(S->Units.Num()+S->Links.Num()+BeltPosts.Num()==Stood&&bLed==bBend)Jot(FString::Printf(TEXT("not placed,%s,%s"),*What.ToString(),*Toast.Replace(TEXT(","),TEXT(";"))));
		}
		return;
	}
	if((Key==11||Key==12)&&WWPad::Used()){Builder->Step(Key==11?-1:1);return;}
	if(Key==1)Interact();
	if(Key==2){Undoing=.001f;UndoUnit=Unit;UndoLink=Link;UndoPlot=Plot;} // a tap took down a full chest: it has to be held
	if(Key==19)CycleTool();
	if(Key==20&&bEating)return; // with food in the hand nobody strikes
	if(Key==20)
	{
		if(S->Sites.IsValidIndex(Plot)) // a click on a plan puts in all he carries for it
		{
			if(PlotFeed(false,true)){const int32 Now1=S->Sites.IsValidIndex(Plot)?S->Sites[Plot].U.Id:0;while(S->Sites.IsValidIndex(Plot)&&S->Sites[Plot].U.Id==Now1&&PlotFeed(false,true)) {}C->Sound(C->PickSounds,.6f);if(S->Sites.IsValidIndex(Plot)&&S->Sites[Plot].U.Id==Now1)PlotFeed(true);return;} // it says what is still missing, or that he stands in the way
			PlotFeed(true); // why not, and the blow is struck as ever
		}
		if(bEating)return; // the click that ate struck out as well: nobody hits with his mouth full
		if(S->Held.IsNone())
		{
			JabLeft=!JabLeft;
			// Alternate lead jab and rear cross. Contact stays at 57% of either clip.
            Blow1=0;
            Action=ActionLength=JabLeft?.46f:.52f;Pending="Punch";bContact=false;
			C->Sound(C->SwishSounds,.23f);
			return;
		}
		Action=ActionLength=Tool(S->Held).Length*(S->Strong>0?.82f:1.f)*(1+.33f*Numb);
		if(S->Held=="Axe")NextAxeWay();
		Pending="Chop";Contact=Focus;bContact=bStruck=bSwished=false;Bitten=-1;Pull=0;Queued=0;Edge.Reset();Barred=nullptr;Swung=S->Held;++SwingId;
	}
}
// What the menus need every frame. Called while the screen is drawn (Draw), not from Tick: the menu stops the world and the
// player's Tick with it, so a row that waited for a key there waited for ever, and a bar that was dragged stood still.
void UGenesisSession::Listen()
{
	auto* PC=Cast<APlayerController>(C->GetController());
	if(!PC)return;
	PackTick(PC);
#if !UE_BUILD_SHIPPING
	// dev: -gxkeytest opens the menu in the stopped game, waits on the crouch row and presses K, as a player does.
	static int32 Stage=FParse::Param(FCommandLine::Get(),TEXT("gxkeytest"))?0:9;
	static double Then=0;
	static TArray<FString> Mine;
	if(Stage<3&&bPlaced&&Intro<=0&&!Title&&FPlatformTime::Seconds()-Then>1)
	{
		Then=FPlatformTime::Seconds();
		if(Stage==0){Mine=UWWUserSettings::Get()->KeyBinds;Command(15);WWKeyWait="Crouch";}
		else if(Stage==1)PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::K,IE_Pressed,1.f));
		else
		{
			UE_LOG(LogTemp,Display,TEXT("GENESIS KEYS %s: paused %d, crouch is on %s"),WWKey("Crouch")==EKeys::K?TEXT("PASS"):TEXT("FAIL"),int32(C->GetWorld()->IsPaused()),*WWKey("Crouch").ToString());
			UWWUserSettings::Get()->KeyBinds=Mine;UWWUserSettings::Get()->KeysChanged=true;UWWUserSettings::Get()->SaveSettings();
			FPlatformMisc::RequestExit(false);
		}
		Stage++;
	}
#endif
	// A key's row in the settings waits for the next key pressed. The click that opened it is over before it listens.
	if(UWWUserSettings::Get()->KeysChanged)C->ApplyKeys();
	static double Asked=0;
	static uint64 Listened=0;
	if(WWKeyWait.IsNone()||!C->bMenu){WWKeyWait=NAME_None;Asked=0;}
	else if(Asked==0)Asked=FPlatformTime::Seconds();
	else if(FPlatformTime::Seconds()-Asked>.15)
	{
		static const TArray<FKey> Every=[]{TArray<FKey> K;EKeys::GetAllKeys(K);return K;}();
		for(const FKey& K:Every)if(PC->WasInputKeyJustPressed(K)&&WWBind(WWKeyWait,K)){WWKeyWait=NAME_None;Listened=GFrameCounter;C->Sound(C->UiSelect,.6f);break;}
	}
	if(C->bMenu&&bSettings&&WWKeyWait.IsNone()&&Asked==0&&Listened!=GFrameCounter) // the two keys that turn the pages; a key that was just given to an action is not one of them
	{
		if(PC->WasInputKeyJustPressed(EKeys::Q))MenuKey(27);
		else if(PC->WasInputKeyJustPressed(EKeys::E))MenuKey(28);
		else if(PC->WasInputKeyJustPressed(EKeys::BackSpace))MenuKey(29);
	}
	if(Drag>=0)
	{
		const auto& Rows=WWSettingRows();
		float X,Y; int32 VW,VH; PC->GetViewportSize(VW,VH);
		if(!C->bMenu||!PC->IsInputKeyDown(EKeys::LeftMouseButton)||!Rows.IsValidIndex(Drag)){Drag=-1;UWWUserSettings::Get()->SaveSettings();}
		else if(VH&&WWMouse(PC,X,Y))DragBar(X*1080/VH,VW*1080.f/VH);
	}
}
void UGenesisSession::Checkpoint() {if(!Title&&!bGuest){Discover();Orders();}} // a guest hears of a new era from the host
static bool GXClicked=false; // once per run: a click that loads a map must not click again in the new map
// dev: -gxfell and the like, and what other start switches only look at
void UGenesisSession::DevFell()
{
	// dev: -gxfell=N stands at the nearest tree and strikes it N times, for pictures of the cut and of the fall.
	// -gxfellat=<cm> how far from the trunk (150), -gxfellside=<cm> how far the aim is off to its side (0).
	static int32 Fell=[]{int32 V=0;FParse::Value(FCommandLine::Get(),TEXT("gxfell="),V);return V;}();
	static const float FellAt=[]{float V=150;FParse::Value(FCommandLine::Get(),TEXT("gxfellat="),V);return V;}(), FellSide=[]{float V=0;FParse::Value(FCommandLine::Get(),TEXT("gxfellside="),V);return V;}();
	// dev: -gxnobody hides the player (arms, body, tool) so a test picture shows the world alone.
	if(static const bool Nobody=FParse::Param(FCommandLine::Get(),TEXT("gxnobody"));Nobody&&bPlaced&&!C->IsHidden())C->SetActorHiddenInGame(true);
	static const float FellPitch=[]{float V=-4;FParse::Value(FCommandLine::Get(),TEXT("gxfellpitch="),V);return V;}();
	static const bool FellPick=FParse::Param(FCommandLine::Get(),TEXT("gxfellpick")); // the same with the pickaxe at the nearest rock
	static const float FellRound=[]{float V=0;FParse::Value(FCommandLine::Get(),TEXT("gxfellround="),V);return V;}(); // each blow so many degrees further round the trunk
	static const bool FellBig=FParse::Param(FCommandLine::Get(),TEXT("gxfellbig")); // only a trunk over 40 cm in radius (stand near one with -wwat)
	static float FellTurn=[]{float V=0;FParse::Value(FCommandLine::Get(),TEXT("gxfellfrom="),V);return V;}(); // the side one stands on at first, degrees
	DevLook();
	static const float FellWait=[]{float V=0;FParse::Value(FCommandLine::Get(),TEXT("gxfellwait="),V);return V;}(); // not before this second: -wwat stands him there at three, and what hangs is hung after that
	if(bPlaced&&Fell>0&&Intro<=0&&!Title&&Action<=0&&C->GetWorld()->GetTimeSeconds()>FellWait)
	{
		AWWResourceNode* Near=nullptr;
		for(TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
			if(A->RequiredTool==(FellPick?EWWTool::Pickaxe:EWWTool::Axe)&&!A->bSpent&&(!FellBig||A->TrunkRadius*A->GetActorScale3D().X>40)&&(!Near||FVector::DistSquared(A->GetActorLocation(),C->GetActorLocation())<FVector::DistSquared(Near->GetActorLocation(),C->GetActorLocation())))Near=*A;
		if(!Near&&FellPick)
			if(UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Props/rock_moss_set_01/StaticMeshes/SM_Rock_03.SM_Rock_03")))
			{
				// the test map has no rock to mine: put one down, sitting on the ground, its middle 75 cm up
				const double Scale=75./Mesh->GetBounds().BoxExtent.GetMax();
				const FVector Middle=Land(C->GetActorLocation()+FVector(400,0,0))+FVector(0,0,Mesh->GetBounds().BoxExtent.Z*Scale);
				Near=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),FTransform(FQuat::Identity,Middle-Mesh->GetBounds().Origin*Scale,FVector(Scale)),nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
				Near->Item="Stone";Near->RequiredTool=EWWTool::Pickaxe;Near->TrunkRadius=0;Near->Hits=8;Near->YieldPerHit=2;
				Near->Mesh->SetStaticMesh(Mesh);Near->Mesh->SetCollisionProfileName(TEXT("BlockAll"));
				Near->FinishSpawning(Near->GetActorTransform());
			}
		if(Near)
		{
			const FVector From=FRotator(0,FellTurn,0).RotateVector(FVector(FellAt,0,0));
			if(FVector::Dist2D(C->GetActorLocation(),Near->GetActorLocation()+From)>20)C->SetActorLocation(Near->GetActorLocation()+From+FVector(0,0,130));
			if(auto* PC=Cast<APlayerController>(C->GetController()))PC->SetControlRotation(FRotator(FellPitch,FellTurn+180+FMath::RadiansToDegrees(FMath::Atan2(FellSide,FellAt)),0));
			S->Held=FellPick?"Pick":"Axe";LookAt();Command(20);Fell--;FellTurn+=FellRound;
		}
	}
}
// Nobody walks off the edge of the land.
void UGenesisSession::KeepIn()
{
	// Fir Vale alone is played on a square around ValeX, ValeY. Round the island there is the sea.
	if(Slot==TEXT("Genesis_FirVale"))
	{
		const bool Isle=AWWIsland::Of(C)!=nullptr;
		const FVector P=C->GetActorLocation(), In=Isle?FVector(FMath::Clamp(P.X,-200500.,200500.),FMath::Clamp(P.Y,-200500.,200500.),P.Z):FVector(FMath::Clamp(P.X,ValeX-ValeHalf,ValeX+ValeHalf),FMath::Clamp(P.Y,ValeY-ValeHalf,ValeY+ValeHalf),P.Z);
		if(!In.Equals(P,.5))C->SetActorLocation(In);
	}
	else if(const FVector P=C->GetActorLocation(); Ground&&P.Size2D()>(Map==2?96000:23800))
	{
		const FVector2D In=FVector2D(P).GetSafeNormal()*(Map==2?96000:23800);
		C->SetActorLocation(FVector(In.X,In.Y,P.Z));
	}
}
// The mouse pointer: there while a window is open, and else kept in the middle of the picture.
void UGenesisSession::PointerTick(APlayerController* PC)
{
	if (bPointer!=IsModal())
	{
		bPointer=IsModal(); PC->bShowMouseCursor=bPointer;
		if(bPointer) PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
		else PC->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false)); // the click that brings the window back is a blow too
	}
	// Unseen while playing, the pointer still goes with the hand and comes to stand on the frame of the window, where a click is no blow, or lands in another program.
	if(const auto* View=C->GetWorld()->GetGameViewport();!bPointer&&!C->bReporting&&View&&View->Viewport&&View->Viewport->IsForegroundWindow())
	{
		int32 Wide=0,High=0; float AtX=0,AtY=0; PC->GetViewportSize(Wide,High);
		if(Wide>0&&(!WWMouse(PC,AtX,AtY)||FMath::Abs(AtX-Wide/2)>Wide/4||FMath::Abs(AtY-High/2)>High/4)) PC->SetMouseLocation(Wide/2,High/2);
	}
}
// What was thrown or has come loose falls, and comes to rest.
void UGenesisSession::TossTick(float Dt)
{
	for(int32 I=Tosses.Num()-1;I>=0;I--)
	{
		auto& T=Tosses[I];
		if(auto* Box=T.What.IsValid()?T.What->FindComponentByClass<UBoxComponent>():nullptr) // it falls by its weight: see GXHurl
		{
			AActor* A=T.What.Get();
			const auto* M=A->FindComponentByClass<UStaticMeshComponent>();
			const FVector Middle=M->GetStaticMesh()->GetBounds().Origin*A->GetActorScale3D().GetAbs(),Flow=Box->GetPhysicsLinearVelocity();
			const FVector Whirl=Box->GetPhysicsAngularVelocityInRadians();
			T.Way+=Dt; // seconds here
			// It rights itself a little on the way, as a thing does that is let go of and not flung: a heap of stones does not end on its head.
			if(T.Way<1.2f)Box->SetPhysicsAngularVelocityInRadians(Whirl+(Box->GetUpVector()^FVector::UpVector)*FMath::Min(14*Dt,.5f));
			const FQuat Turn=Box->GetComponentQuat();
			FVector At=Box->GetComponentLocation();
			A->SetActorLocationAndRotation(At-Turn.RotateVector(Middle),Turn);
			const bool bAway=At.ContainsNaN()||At.Z<FMath::Min(T.To.Z,T.From.Z)-500||FVector::Dist2D(At,T.To)>700;
			if(!bAway&&T.Way<6&&(T.Way<.4f||(Box->RigidBodyIsAwake()&&(Flow.Size()>5||Whirl.Size()>.25))))continue;
			if(bAway){A->SetActorLocationAndRotation(T.To,T.Turn);At=T.To;}
			else
			{
				// The stand-in rests on the simple shape of what is under it; the eye sees the real one.
				const FVector Half=M->GetStaticMesh()->GetBounds().BoxExtent*A->GetActorScale3D().GetAbs();
				const double Foot=At.Z-(FMath::Abs(Turn.GetAxisX().Z)*Half.X+FMath::Abs(Turn.GetAxisY().Z)*Half.Y+FMath::Abs(Turn.GetAxisZ().Z)*Half.Z);
				FHitResult Under;FCollisionQueryParams Ask(NAME_None,true,C);Ask.AddIgnoredActor(A);
				double Low=0;
				if(C->GetWorld()->LineTraceSingleByChannel(Under,At,At-FVector(0,0,300),ECC_WorldStatic,Ask))
					if(const double Off=Under.ImpactPoint.Z-Foot;Turn.GetUpVector().Z>.97&&FMath::Abs(Off)>.5&&FMath::Abs(Off)<25)Low=Off;
				A->AddActorWorldOffset(FVector(0,0,Low));
				At.Z=Foot+Low;
			}
			Box->DestroyComponent();
			// Where it really lies is where it is found again after loading.
			if(const auto* Lies=Items.FindByPredicate([&](const auto& P){return P.Model.Get()==A;}))
				if(auto* Drop=S->Drops.FindByPredicate([&](const FGXUnit& U){return U.Id==-Lies->Id;}))Drop->Pos=At;
			Tosses.RemoveAtSwap(I);
			continue;
		}
		// Without a body it falls in an arc, tumbling, touches down, hops once and lies still.
		T.Way+=Dt/(.28f+.0009f*float(FVector::Dist(T.From,T.To)));
		auto* What=T.What.Get();
		if(!What){Tosses.RemoveAtSwap(I);continue;}
		const float Fly=FMath::Min(1.f,T.Way),Hop=FMath::Clamp((T.Way-1)/.45f,0.f,1.f);
		FVector At=FMath::Lerp(T.From,T.To,Fly);
		At.Z=FMath::Lerp(T.From.Z,T.To.Z,double(Fly*Fly))+30*Fly*(1-Fly)+14*4*Hop*(1-Hop);
		const float Spin360=(1-Fly)*290+Hop*(1-Hop)*50;
		What->SetActorLocationAndRotation(At,FQuat((T.To-T.From).GetSafeNormal2D()^FVector::DownVector,FMath::DegreesToRadians(Spin360))*T.Turn);
		if(T.Way>=1.45f){What->SetActorLocationAndRotation(T.To,T.Turn);Tosses.RemoveAtSwap(I);}
	}
}
// dev: -gxwhat, -gxescbuild and -gxclick
void UGenesisSession::DevWhat(APlayerController* PC)
{
	// dev: -gxwhat=<second> writes down every thing within eight metres of the player, to name what looks wrong at a place (stand there with -wwat).
	static float WhatAt=-1;
	if(WhatAt<0){WhatAt=0;FParse::Value(FCommandLine::Get(),TEXT("gxwhat="),WhatAt);}
	if(WhatAt>0&&C->GetWorld()->GetTimeSeconds()>WhatAt)
	{
		WhatAt=0;
		const FVector P=C->GetActorLocation();
		for(TObjectIterator<UPrimitiveComponent> It;It;++It)
		{
			if(It->GetWorld()!=C->GetWorld()||!It->IsRegistered()||It->GetOwner()==C||It->Bounds.GetBox().ComputeSquaredDistanceToPoint(P)>640000)continue;
			const auto* Shape=Cast<UStaticMeshComponent>(*It);
			const auto* Many=Cast<UInstancedStaticMeshComponent>(*It);
			const FString Is=Shape&&Shape->GetStaticMesh()?Shape->GetStaticMesh()->GetName():It->GetClass()->GetName();
			if(!Many){UE_LOG(LogTemp,Display,TEXT("GENESIS what: %s of %s at %s, %s big%s"),*Is,*GetNameSafe(It->GetOwner()),*It->GetComponentLocation().ToCompactString(),*(It->Bounds.BoxExtent*2).ToCompactString(),It->IsVisible()?TEXT(""):TEXT(", hidden"));continue;}
			for(int32 I=0;I<Many->GetInstanceCount();I++)
				if(FTransform T;Many->GetInstanceTransform(I,T,true)&&FVector::DistSquared(T.GetLocation(),P)<640000)UE_LOG(LogTemp,Display,TEXT("GENESIS what: one %s of %s at %s, size %.2f"),*Is,*GetNameSafe(It->GetOwner()),*T.GetLocation().ToCompactString(),T.GetScale3D().Z);
		}
	}
	// Automated regression check: Escape during construction leads back to the game, menu=0 build=0 (test worlds only).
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
}
// dev: -gxgripqa, the axe in the hand at a trunk, frame by frame
void UGenesisSession::DevGrip(APlayerController* PC)
{
#if !UE_BUILD_SHIPPING
 if(NoSave&&bPlaced&&FParse::Param(FCommandLine::Get(),TEXT("gxgripqa")))
 {
  static int32 Frame=0;
  static FVector Start=C->GetActorLocation();
  static FVector TargetBase=FVector::ZeroVector;
  static int TestBlows=0;
  if(Frame==0)S->Held="Axe";
  if(Frame>=90&&Frame<152)C->AddMovementInput(FVector::ForwardVector);
  if(Frame==162){
   UE_LOG(LogTemp,Display,TEXT("Grip QA walked %.1f cm"),FVector::Dist2D(Start,C->GetActorLocation()));
   // Pick a clear, walkable spot at a real trunk. Allow the camera to settle before striking.
   double Best=1.e12;
   FVector Stand=FVector::ZeroVector,Tree=FVector::ZeroVector;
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
    C->SetActorLocation(Stand,false,nullptr,ETeleportType::TeleportPhysics); TargetBase=Tree;
    PC->SetControlRotation((Tree+FVector(0,0,152)-Stand-FVector(0,0,60)).Rotation());
   }
  }
  if(Frame>=170 && !TargetBase.IsZero() && FParse::Param(FCommandLine::Get(),TEXT("wwaxetest")))
  {
    const double H=TestBlows==0?152.:TestBlows==1?105.:TestBlows==2?190.:152.;
    if(Action<=0)PC->SetControlRotation((TargetBase+FVector(0,0,H)-C->Camera->GetComponentLocation()).Rotation());
  }
  if(Frame>=180&&Action<=0){
   LookAt();
   if(auto* Node=Cast<AWWResourceNode>(Focus.Get());Node&&!Node->bSpent&&Node->RequiredTool==EWWTool::Axe){Command(20);if(Action>0)++TestBlows;}
  }
  const bool AxeTest=FParse::Param(FCommandLine::Get(),TEXT("wwaxetest"));
  if(Frame>=80 && (AxeTest ? (Frame<365 ? Frame%4==0 : Frame%12==0) : Frame<365))
   FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/FString::Printf(TEXT("AnimQA/Grip/%04d.png"),Frame-80),true,false);
  if(++Frame==(AxeTest?800:370))FPlatformMisc::RequestExit(false);
 }
#endif
}
// dev: -wwfilm and -wwhandqa
void UGenesisSession::DevFilm(float Dt,APlayerController* PC)
{
	// dev: -wwfilm=frames plays a fixed scene for the camera (WWGameMode saves the frames): two axe swings, the pick,
	// a swing, empty hands, a walk and a run. Tools/anim_film.ps1 makes a video of it.
	if(static int32 Frames=0;!FParse::Param(FCommandLine::Get(),TEXT("gxminetest"))&&!FParse::Param(FCommandLine::Get(),TEXT("gxforagetest"))&&(Frames||FParse::Value(FCommandLine::Get(),TEXT("wwfilm="),Frames)))
	{
		static float Clock=-2; static int Step=0; // two seconds to settle first
		static const struct{float At;int Key;} Script[]={{1,20},{2.4f,20},{3.8f,19},{5,20},{6.6f,19},{7.1f,20},{7.6f,20}}; // 20 uses the tool, 19 takes the next one
		static const float Pan=[]{float V=0;FParse::Value(FCommandLine::Get(),TEXT("gxpan="),V);return V;}(); // dev: -gxpan=degrees a second only turns the view, over a -gxcampview scene
		Clock+=Dt;
		if(Pan==0&&Step<UE_ARRAY_COUNT(Script)&&Clock>Script[Step].At)Command(Script[Step++].Key);
		const bool Walk=Pan==0&&Clock>8&&Clock<14, Fast=Walk&&Clock>11&&Clock<14;
		if(Walk)C->AddMovementInput(FVector::ForwardVector);
		if(Fast!=C->bSprint)C->Sprint(Fast);
		PC->SetControlRotation(Pan==0?FRotator(-6,0,0):PC->GetControlRotation()+FRotator(0,Pan*Dt,0));
	}
	#if !UE_BUILD_SHIPPING
    // Isolated no-save regression run, sampled after the pose has settled.
    static const bool CheckHands=FParse::Param(FCommandLine::Get(),TEXT("wwhandqa")) &&
        FParse::Param(FCommandLine::Get(),TEXT("gxnew")) && FParse::Param(FCommandLine::Get(),TEXT("gxskip")) &&
        FCString::Strifind(FCommandLine::Get(),TEXT("-wwshot="));
    if(CheckHands && bPlaced && Intro<=0 && !Title)
    {
        static int Frame=0;
        ++Frame;
        PC->SetControlRotation(FRotator(Frame<120 || Frame>=245?-87:-15,0,0));
        if(Frame==50 || Frame==130 || Frame==172 || Frame==295)Command(20);
        if(Frame>=245 && Frame<340)C->bDuck=true;
        if(Frame==40 || Frame==110 || Frame==285 || Frame==310 || Frame==320 || Frame==330 || (Frame>=50 && Frame<85 && Frame%3==0) ||
            (Frame>=130 && Frame<210 && Frame%3==0))
        {
            UE_LOG(LogTemp,Display,TEXT("HandQA %d %s %.3f"),Frame,*Pending.ToString(),ActionLength>0?1-Action/ActionLength:0);
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/FString::Printf(TEXT("HandsQA/%03d.png"),Frame),true,false);
        }
    }
    #endif
}
// Twice a second the picture is fitted to what the computer can do.
void UGenesisSession::FitTick(float Dt)
{
	// An evening that comes in seconds, or a night slept through: all light and shade are made anew, and that says nothing of what the computer can do.
	static float SunWas=0;
	if (S&&FMath::Abs(S->Time-SunWas)>.2f+8*Dt) AdaptClock=FMath::Min(AdaptClock,-4.f);
	if (S) SunWas=S->Time;
    // Map placement and decoder startup are not sustained rendering load.
	if (!bPlaced || bFilm || PlacementStage==2 || WWDiary::Preparing()) // nor is a frame that waited for a shader: a simpler picture would need others again
	{
		Average=.02f; AdaptClock=-1.f;
		if (bPlaced) PlacementStage=3;
	}
	else if((AdaptClock+=Dt)>.5f&&!Title)
	{
		auto* Set=UWWUserSettings::Get();
		const int32 Drawn=Set->Eased;
		AdaptClock=0;Set->Adapt(1/FMath::Max(Average,.001f));
		if(Set->Eased>=0&&(Drawn<0||Set->Eased<Drawn))Feedback(GXT("Kompüter çatdırmır: görüntü indilik sadələşdi, yük azalandan sonra menyunu açanda qayıdacaq","The computer falls behind: the picture is simpler for now and comes back when you open the menu after the load has eased","Bilgisayar yetişemiyor: görüntü şimdilik sadeleşti, yük azaldıktan sonra menüyü açınca geri döner"));
		else if(Set->Eased<0&&Drawn>=0)Feedback(GXT("Görüntü yenə seçdiyin kimidir","The picture is as you chose it again","Görüntü yine seçtiğin gibi"));
	}
}
// The factory works on in steps of a tenth of a second, however fast the picture runs.
void UGenesisSession::WorkTick(float Dt)
{
	if(!C->bMenu||FGXCoop::Get().Two())
	{
		if (S->Played<0) S->Played=S->Time>1200?S->Time:0; // a new game begins at two in the afternoon, 1080 s into its clock
		S->Played+=Dt;
		// In a float the hours of a long game are coarse: from the second month on the time of one frame was rounded to nothing (90 frames a second and more) or to twice as much, and 23:16
		// never came. What does not go in is kept for the next frame.
		const double Whole=double(S->Time)+TimeRest+double(Dt)*Signal->Clock();
		S->Time=float(Whole);TimeRest=Whole-S->Time;
		Acc+=Dt*Signal->Works();
		auto& Co=FGXCoop::Get();
		while (Acc>=.1f){Acc-=.1f;Co.Gather();S->Simulate(.1f);Co.Settle();UpdateVisuals();Checkpoint();}
		Ride(Dt);
		EraShow-=Dt;
		if((MeterClock+=Dt)>=1)
		{
			MeterClock=0;
			Tally();
			TSet<int32> Seen;
			for(int32 I:S->Machines)
			{
				const int32 Net=S->Units[I].Circuit;
				bool Old=false;Seen.Add(Net,&Old);if(Old)continue;
				auto& Past=Meter.FindOrAdd(Net);
				Past.Add(FVector2f(S->Grids[Net].Demand,S->Grids[Net].Supply));
				if(Past.Num()>60)Past.RemoveAt(0);
			}
		}
	}
}
// Doors that are on their way.
void UGenesisSession::DoorTick(float Dt)
{
	for(int32 I=0;I<S->Units.Num();I++)
	{
		auto& U=S->Units[I];if(U.Kind!="Door"&&U.Kind!="PlayerHouse")continue;
		const float Old=U.Progress;
		U.Progress=FMath::FInterpConstantTo(U.Progress,U.Open?1.f:0.f,Dt,2.2f);
		if(Old>0&&U.Progress<=0)Clatter(TEXT("door_shut"),3,TEXT("impact_wood_heavy"),5,U.Pos+FVector(0,0,110),.55f,1.f,false);
		if(U.Kind=="PlayerHouse"){if(Old!=U.Progress)SwingDoor(U,Bodies[I]);}
		else if(Old!=U.Progress||U.Open)
		{
			const FRotator R(0,U.Yaw+U.Progress*95,0);
			const FVector Pivot(0,65,0);
			Bodies[I].Body->SetActorLocationAndRotation(U.Pos-FRotator(0,U.Yaw,0).RotateVector(Pivot)+R.RotateVector(Pivot),R);
		}
	}
}
// dev: -gxplaytest
void UGenesisSession::DevPlay(float Dt,APlayerController* PC,bool& HoldMine,bool& HoldUse)
{
#if !UE_BUILD_SHIPPING
	// dev: -gxplaytest plays the three hold-and-chain features through the same lines the keys go through, and writes what
	// happened to the log: E held over loose things, the left button held at a tree, then a run of slides and jumps.
	if(static const bool Play=FParse::Param(FCommandLine::Get(),TEXT("gxplaytest"));Play&&bPlaced&&Intro<=0&&!Title)
	{
		static float Clock=0, Top=0; static int32 Had=-1, Wood=0, Swings=0, Most=0, Stage=0; static bool Slid=false;
		if(Had<0)Had=Items.Num();
		Clock+=Dt;
		if(Clock<5)HoldMine=true;
		else if(Clock<10)
		{
			if(Stage==0)
			{
				Stage=1;
				UE_LOG(LogTemp,Display,TEXT("GENESIS PLAYTEST gather: E held 5 s, %d loose things before, %d after"),Had,Items.Num());
				AWWResourceNode* Near=nullptr;
				for(TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
					if(A->RequiredTool==EWWTool::Axe&&!A->bSpent&&(!Near||FVector::DistSquared(A->GetActorLocation(),C->GetActorLocation())<FVector::DistSquared(Near->GetActorLocation(),C->GetActorLocation())))Near=*A;
				if(Near){C->SetActorLocation(Near->GetActorLocation()+FVector(110,0,130));PC->SetControlRotation(FRotator(-4,180,0));}
				S->Held="Axe";Swings=SwingId;Wood=C->Inventory->CountOf("Wood");
			}
			HoldUse=true;
		}
		else if(Clock<20)
		{
			if(Stage==1)
			{
				Stage=2;
				UE_LOG(LogTemp,Display,TEXT("GENESIS PLAYTEST hold: left button held 5 s, %d swings, %d wood"),SwingId-Swings,C->Inventory->CountOf("Wood")-Wood);
				S->Held=NAME_None;C->SetActorLocation(C->GetActorLocation()+FVector(600,0,0));PC->SetControlRotation(FRotator(0,0,0));C->Sprint(true);
			}
			C->AddMovementInput(FVector::ForwardVector);
			if(C->GetCharacterMovement()->IsMovingOnGround()){if(!Slid)C->StartSlide();else C->Jump();Slid=!Slid;}
			Top=FMath::Max(Top,float(C->GetVelocity().Size2D()));Most=FMath::Max(Most,C->Hops);
		}
		else if(Stage==2)
		{
			Stage=3;C->Sprint(false);
			UE_LOG(LogTemp,Display,TEXT("GENESIS PLAYTEST chain: 10 s of slide and jump, top speed %.0f cm/s (sprint %.0f), longest chain %d of %d"),Top,C->SprintSpeed,Most,AWWCharacter::MaxHops);
		}
	}
#endif
}
// What goes on for as long as a key is held: taking down, and making one thing after another.
void UGenesisSession::HeldKeys(float Dt,APlayerController* PC)
{
	if(Undoing>0)
	{
		const bool bHeld=PC->IsInputKeyDown(WWKey("Undo"));
		if(C->bBuild||IsModal()||Unit!=UndoUnit||Link!=UndoLink||Plot!=UndoPlot)Undoing=0;
		else if(!bHeld){Undoing=0;if(Unit>=0||Link>=0||Plot>=0||SeaKey()==2)Feedback(FString::Printf(TEXT("%s   %s"),*WWKeySays("Undo"),*GXT("Sökmək üçün basılı saxla","Hold it to take this down","Sökmek için basılı tut")));}
		else if((Undoing+=Dt)>=UndoHold){Undoing=0;if(TakesBack())Remove();}
	}
	if(!C->bPack)bOnMake=false;
	// Space, or the mouse on its button, held in the pack keeps making the chosen recipe, one hammer blow each, for as long as the materials last.
	if(C->bPack&&!ChestOpen&&!C->bMenu&&!ShowSuit&&!Title&&Action<=0&&(PC->IsInputKeyDown(WWKey("Jump"))||(bOnMake&&PC->IsInputKeyDown(EKeys::LeftMouseButton))))
		if(const TArray<int32> List=CraftList();List.IsValidIndex(Craft)&&CanMake(S->Catalog->Entries[List[Craft]]))Make(S->Catalog->Entries[List[Craft]]);
	if(MakeLeft>0&&!C->bPack)MakeLeft=0;
	if(MakeLeft>0&&Action<=0)
	{
		const auto* More=S->Def(MakeNext);
		if(More&&CanMake(*More)&&FitsMade(*More)){MakeLeft--;Make(*More);}
		else MakeLeft=0;
	}
}
// dev: -gxminetest
void UGenesisSession::DevMine(float Dt,APlayerController* PC,bool& HoldMine)
{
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
}
// dev: -gxforagetest
void UGenesisSession::DevForage(float Dt,APlayerController* PC)
{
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
}
// What the hands are at just now: a blow, a reach, a piece of work.
void UGenesisSession::ActionTick(float Dt)
{
	if (Action>0)
	{
		// A tool is put away mid-blow: the blow is over, with nothing of it left to land.
		if(Pending=="Chop"&&S->Held!=Swung){Action=0;Halt=Pull=Queued=0;bStruck=true;}
		if(Halt>0)Halt-=Dt;
		else
		{
			Action=FMath::Max(0.f,Action-Dt*(Pull>0?.45f:1.f));
			if(Pull>0&&Pull<=Dt)if(auto* Bit=Cast<AWWResourceNode>(Contact.Get()))Bit->Released(); // the blade comes free of the wood
			Pull-=Dt;
		}
		if(!bContact&&Action<=ActionLength*.43f){bContact=true;Perform();}
		if(Action<=0){
   if(Pending=="Craft")C->Sound(C->ForgeSounds,.42f);
   Pending=NAME_None;
  }
	}
}
// The next blow of a button that is held, or was pressed during the last one.
void UGenesisSession::AgainTick(float Dt,bool HoldUse)
{
	// The button held swings again as each blow ends; a click during a blow is kept for a quarter second. Neither
	// survives a menu, the pack, building or a change of tool.
	if(Queued>0)Queued-=Dt;
	if(IsModal()||C->bMenu||C->bPack||C->bBuild||Frozen()||S->Held!=Swung)Queued=0; // a click meant for another tool or another moment is forgotten
	const bool bWindow=IsModal()||C->bMenu||C->bPack;
	if(!HoldUse)bHoldSpent=false;
	else if(bWindow||bWasWindow||bEating)bHoldSpent=true; // "Eat" is clicked, the pack closes, and the button is still down: that was no blow
	bWasWindow=bWindow;
	if(Action<=0&&!S->Held.IsNone()&&(Queued>0||(HoldUse&&!bHoldSpent))&&!bMap&&!bNote&&!IsModal()&&!C->bMenu&&!C->bPack&&!C->bBuild&&!Frozen()){Queued=0;Command(20);}
}
// dev: -gxfps writes down every quarter of a minute how fast it ran.
void UGenesisSession::BenchTick(float Dt)
{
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
void UGenesisSession::Tick(float Dt)
{
	if(!bReady)return;
	const FWWStep Step1(TEXT("the game's turn"));
	TitleRests();
	DevFell();
	auto* PC=Cast<APlayerController>(C->GetController()); if(!PC)return;
	// The ground ends 250 m out. Now that every mountain can be climbed, the walk stops at 238 m instead of at a fall.
	if(!bPlaced)
	{
		// A streamed map: hold the player in the air until the ground has arrived (or a minute has passed), then furnish it.
		auto* M=C->GetCharacterMovement(); M->GravityScale=0; M->Velocity=FVector::ZeroVector;
		auto* Streaming=C->GetWorld()->GetSubsystem<UWorldPartitionSubsystem>();
		PlaceWait+=Dt;
		if(PlacementStage || (PlaceWait>1.5f&&(!Streaming||Streaming->IsAllStreamingCompleted())) || PlaceWait>(PlaceWait>60&&[&]{FHitResult Floor;FCollisionQueryParams Q(NAME_None,false,C);const FVector P=C->GetActorLocation();return C->GetWorld()->LineTraceSingleByChannel(Floor,P+FVector(0,0,3000),P-FVector(0,0,30000),ECC_WorldStatic,Q);}()?60:300)) // after a minute with what there is, but not over a hole
		{
			Populate();
			if (!bPlaced) return;
			M->GravityScale=1;
		}
	}
	if(bPlaced)Trim();
	if(bPlaced&&!Ground&&(SolidWait+=Dt)>2){ SolidWait=0; MakeSolid(); RefreshTrail(); Pickup=-1; } // more of the map streams in as the player walks
	if(bPlaced&&!TrailCells.IsEmpty())LayTrail();
	if(bGetsReady&&!Ready(Dt))return;
	KeepIn();
	PointerTick(PC);
	if(bFilm&&Story->Live())return; // a scene is played in its room: the world is only there, no hour goes by in it
	TossTick(Dt);
	DevWhat(PC);
	if (C->bPack && PackDrag.IsNone() && PC->IsInputKeyDown(EKeys::LeftMouseButton))
	{
		float X,Y;PC->GetInputMouseDelta(X,Y);Spin+=X*1.5f;
	}
	if (Title)
	{
		// The world turns slowly behind the menu.
		PC->SetControlRotation(FRotator(-3,PC->GetControlRotation().Yaw+Dt*2.2f,0));
		ToastTime-=Dt; S->Time+=Dt*.2f; WeatherTick(Dt);
		if (static FString Where;Where.IsEmpty()&&FParse::Value(FCommandLine::Get(),TEXT("gxcoopjoin="),Where)) FGXCoop::Get().Call(Where); // dev: joins that friend at once, as if the address had been typed
		FGXCoop::Get().DevRoom();
		if (bPlaced&&Title&&FParse::Param(FCommandLine::Get(),TEXT("gxclick"))) Play(0,!LastSlot(),LastSlot()?LastSlot():FMath::Max(1,FreeSlot())); // dev: as if Continue (or New game, with no save) was clicked
		return;
	}
	// While it waits for the tester's next order the game stands: read as 9 to 25 frames a second where one took 6 to 17 ms, that made the picture simpler eleven times in b24 and b25.
	const bool bStood=WWDiary::Rested();
	if(!bStood)Average=FMath::Lerp(Average,Dt,FMath::Min(.2f,Dt*3));
	if(!Title)UWWUserSettings::Get()->Tally(bStood?-1:Driving>=0||Aboard?3:C->GetVelocity().Size2D()<40?0:C->bSprint?2:1);
	DevGrip(PC);
	DevFilm(Dt,PC);
	FitTick(Dt);
	if(!bFilm&&!bReturn&&DarkFor<=0)ToastTime-=Dt;
	Voice-=Dt;TalkTick(Dt);
	Tables->ChessTick(Dt);
	Tables->DominoTick(Dt);
	Parlour->Tick(Dt);
	Lore->Tick(Dt);
	Signal->Tick(Dt);
	WorkTick(Dt);
	DoorTick(Dt);
	bool HoldMine=PC->IsInputKeyDown(WWKey("Take")), HoldUse=PC->IsInputKeyDown(WWKey("Strike"));
	if(ByFallen())
	{
		Lifting=HoldMine?Lifting+Dt:0;HoldMine=false;
		if(Lifting>=4){Lifting=0;FGXCoop::Get().Raise();}
	}
	else Lifting=0;
	DevPlay(Dt,PC,HoldMine,HoldUse);
	HeldKeys(Dt,PC);
	DevMine(Dt,PC,HoldMine);
 if(!IsModal())LookAt();
 WreckTick(Dt);
 PlotTick(Dt,HoldMine);
 if(!HoldMine){Swept.Reset();Tried.Reset();}
 if(!IsModal()&&!C->bBuild&&Action<=0&&HoldMine)
 {
  auto* Node=Cast<AWWResourceNode>(Focus.Get());
  if(Node&&!Node->bSpent&&Node->RequiredTool==EWWTool::Pickaxe)Interact();
  else if(Unit<0&&Plot<0&&PlotHeld<=0&&Focus.Get()!=Station.Get()&&!C->bPack&&!C->bMenu&&!Frozen())Gather(); // E held: takes whatever the crosshair passes over
 }
 else if(!IsModal()&&!C->bBuild&&HoldMine&&Pending=="Grab"&&Items.IsValidIndex(Pickup))Swept.AddUnique(Items[Pickup].Model); // the hand is busy: it is next
	DevForage(Dt,PC);
	ActionTick(Dt);
	CampTick(Dt);
	WildTick(Dt);
	SelfTick(Dt);
	BodyTest(Dt);
	SwimTest(Dt);
	GroundTest();
	Tales(Dt);
	Hum(Dt);
	RestTick(Dt);
	Anim(Dt); MateTick(Dt); CoopPlay(Dt); WeatherTick(Dt);
	if (bScout||ScoutBody.IsValid()) ScoutTick(Dt);
	PhotoTick();
	SaveTick();
	if(!C->bMenu||FGXCoop::Get().Two())DeadTick(Dt); // after the pose: it moves the eye
	Strike(); // after the pose: the edge is where it was just drawn
	AgainTick(Dt,HoldUse);
	if((SinceSave+=Dt)>45.f && !NoSave)Save();
	BenchTick(Dt);
}
#undef GXT
