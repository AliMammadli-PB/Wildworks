// dev: -gxkit -gxbodytest walks into what must stop a walker, stands under falling trees, meets a stag and falls from a height,
// all with the real player, and says what came of it. -gxprune=1 takes one young tree and saves; -gxprune=2 looks whether it stayed gone.
#include "GenesisTables.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#if WITH_EDITOR
#include "StaticMeshCompiler.h"
#endif

// Uncooked, a model comes in while the game runs already, and whatever was set out with it before then stays without a body: the tests
// then walk through a trunk and find no floor in the mine. A packaged game loads them whole. The tests call this before they begin.
void GXSettle(UWorld* World)
{
#if WITH_EDITOR
	FStaticMeshCompilingManager::Get().FinishAllCompilation();
	for (TActorIterator<AActor> A(World);A;++A) A->ForEachComponent<UStaticMeshComponent>(false,[](UStaticMeshComponent* M)
	{
		if (M->IsRegistered()&&M->GetStaticMesh()&&M->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) M->RecreatePhysicsState();
	});
#endif
}
#if !UE_BUILD_SHIPPING
// Every kind that can be felled, by its model.
static const TCHAR* const GXTrees[]={TEXT("Tree_Acacia"),TEXT("Tree_AcaciaDead"),TEXT("Tree_AcaciaYoung"),TEXT("Tree_Alder"),TEXT("Tree_Apple"),TEXT("Tree_Ash"),TEXT("Tree_Aspen"),TEXT("Tree_AspenAutumn"),TEXT("Tree_Baobab"),TEXT("Tree_BareOld"),
	TEXT("Tree_Beech"),TEXT("Tree_BeechAutumn"),TEXT("Tree_BeechCopper"),TEXT("Tree_Birch"),TEXT("Tree_BirchAutumn"),TEXT("Tree_BirchSnow"),TEXT("Tree_BlackPine"),TEXT("Tree_Cedar"),TEXT("Tree_CherryBloom"),TEXT("Tree_Chestnut"),
	TEXT("Tree_CoconutPalm"),TEXT("Tree_Cypress"),TEXT("Tree_DatePalm"),TEXT("Tree_DoumPalm"),TEXT("Tree_DragonTree"),TEXT("Tree_Elm"),TEXT("Tree_FanPalm"),TEXT("Tree_Hawthorn"),TEXT("Tree_Hazel"),TEXT("Tree_Hornbeam"),
	TEXT("Tree_Ivied"),TEXT("Tree_Joshua"),TEXT("Tree_Juniper"),TEXT("Tree_Larch"),TEXT("Tree_LarchAutumn"),TEXT("Tree_LarchSnow"),TEXT("Tree_Linden"),TEXT("Tree_Magnolia"),TEXT("Tree_Maple"),TEXT("Tree_MapleAutumn"),TEXT("Tree_MapleRed"),
	TEXT("Tree_Mesquite"),TEXT("Tree_Oak"),TEXT("Tree_OakAutumn"),TEXT("Tree_OakSnow"),TEXT("Tree_Olive"),TEXT("Tree_PaloVerde"),TEXT("Tree_Plane"),TEXT("Tree_Poplar"),TEXT("Tree_RedOak"),TEXT("Tree_Rowan"),TEXT("Tree_RowanSnow"),
	TEXT("Tree_StonePine"),TEXT("Tree_SweetgumAutumn"),TEXT("Tree_Thuja"),TEXT("Tree_ThujaSnow"),TEXT("Tree_Walnut"),TEXT("Tree_WeepingWillow"),TEXT("Tree_Willow"),TEXT("Tree_Yew"),
	TEXT("PineA"),TEXT("PineB"),TEXT("PineC"),TEXT("SpruceA"),TEXT("SpruceB"),TEXT("SpruceC"),TEXT("SnowSpruceA")};
constexpr int32 GXTreeKinds=int32(UE_ARRAY_COUNT(GXTrees));
// One of them as it stands in the wood: two of wood a blow, felled once it cannot carry itself.
static AWWResourceNode* GXPlant(UWorld* World,UStaticMesh* Look,const FTransform& At)
{
	auto* N=World->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	N->Mesh->SetStaticMesh(Look);N->Item="Wood";N->RequiredTool=EWWTool::Axe;N->Hits=6;N->YieldPerHit=2;N->TrunkRadius=28;N->FallSeconds=2.6f;
	N->SpentMesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Props/tree_stump_01/StaticMeshes/tree_stump_01.tree_stump_01"));
	N->FinishSpawning(At);N->RegrowSeconds=0;
	GXSettle(World);
	return N;
}
#endif
// dev: -gxkit -gxtreetest fells one tree of every kind that can be felled, before the player's eyes, and says of each whether it was cut.
// Three blows at 110 cm, a picture of the notch, then the rest, and a picture of the stump: Saved/Screenshots/tree-<kind>-cut and -stump.
// With -wwmannequin when the pictures are shown to others. -gxtreeonly=Magnolia: that kind alone.
// -gxtreefall: steps aside before it goes over and takes fourteen pictures of the fall, tree-<kind>-fall0 to 13, half a second apart.
// Of the felled trunk it says how far it turned about its own axis, how fast at most and when it lay still; more than a third of a turn fails.
// -gxtreeslope: on a hillside that falls off to the side of the trunk, where a log would roll. -gxloosetrunk: as it was up to 0.9.3 b4.
void UGenesisSession::TreeTest(float Dt)
{
#if !UE_BUILD_SHIPPING
	constexpr int32 Many=GXTreeKinds;const auto& Kinds=GXTrees;
	static const FString Only=[]{FString V;FParse::Value(FCommandLine::Get(),TEXT("gxtreeonly="),V);return V;}();
	static const bool bFall=FParse::Param(FCommandLine::Get(),TEXT("gxtreefall"));
	static const bool bSlope=FParse::Param(FCommandLine::Get(),TEXT("gxtreeslope"));
	static float Rounds=0,Fastest=0,Twist=0,Moved=0;
	static int32 Kind=0,Stage=0,Bad=0,Blows=0,Chips=0,Seen=0,Falls=0;static float Wait=0;static FVector Spot,Meets;static TWeakObjectPtr<AWWResourceNode> Now;
	if (!bPlaced||Title||Intro>0||Kind>Many||C->GetWorld()->GetTimeSeconds()<6) return;
	if (Kind==Many) {Kind++;UE_LOG(LogTemp,Display,TEXT("GENESIS TREE TEST %s (%d of %d kinds failed)"),Bad||!Seen?TEXT("FAIL"):TEXT("PASS"),Bad,Seen);return;}
	if (!Only.IsEmpty()&&!FString(Kinds[Kind]).EndsWith(Only)) {Kind++;return;}
	const FString Full=FString(TEXT("GX_"))+Kinds[Kind];
	auto Picture=[&](const TCHAR* Of){FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("tree-%s-%s.png"),Kinds[Kind],Of),true,false);};
	auto Over=[&](const FString& Why){Bad+=!Why.IsEmpty();Seen++;UE_LOG(LogTemp,Display,TEXT("GENESIS TREE %s: %s%s"),Why.IsEmpty()?TEXT("ok"):TEXT("FAIL"),*Full,Why.IsEmpty()?TEXT(""):*(TEXT(", ")+Why));if (Now.IsValid()) Now->Destroy();Kind++;Stage=0;Wait=0;};
	Wait+=Dt;S->Food=90;C->Health=100;
	auto* Tree=Now.Get();
	// One blow as the axe deals it: along a level line at 110 cm, at the first of the tree that is in its way, a little to the side if the line passes it by.
	auto Blow=[&]
	{
		const FVector Axis=Tree->GetActorTransform().TransformPosition(FVector(Tree->Trunk->GetRelativeLocation().X,Tree->Trunk->GetRelativeLocation().Y,0)),From(C->GetActorLocation().X,C->GetActorLocation().Y,Spot.Z+110);
		const FVector Way=(FVector(Axis.X,Axis.Y,From.Z)-From).GetSafeNormal2D(),Aside(-Way.Y,Way.X,0);
		FCollisionQueryParams Ask(NAME_None,true);
		for (float Off:{0.f,6.f,-6.f,14.f,-14.f,28.f,-28.f,45.f,-45.f,70.f,-70.f})
		{
			FHitResult H;
			if (!Tree->Mesh->LineTraceComponent(H,From+Aside*Off,From+Aside*Off+Way*600,Ask)) continue;
			Meets=H.ImpactPoint;
			Tree->Hit(C->Inventory,EWWTool::Axe,C->GetActorLocation(),Meets);Blows++;
			for (UActorComponent* X:Tree->GetComponents()) if (auto* Part=Cast<UStaticMeshComponent>(X);Part&&Part->GetStaticMesh()&&Part->GetStaticMesh()->GetName().StartsWith(TEXT("Chip_"))) Chips++;
			return true;
		}
		return false;
	};
	if (Stage==0)
	{
		if (Wait<.3f) return;
		auto* Look=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"),*Full,*Full,*Full));
		if (!Look) {Over(TEXT("no model"));return;}
		if (Spot.IsZero())
		{
			Spot=Land(C->GetActorLocation()+FVector(900,0,0));
			auto Rise=[&](const FVector& P,const FVector& Way,double Far){return (Land(P+Way*Far).Z-Land(P-Way*Far).Z)/(2*Far);};
			if (bSlope) for (int32 I=0;I<500;I++)
			{
				const FVector P=Land(C->GetActorLocation()+FRotator(0,I*137.5,0).Vector()*(600+60*I));
				if (P.Z<-15000||FMath::Abs(Rise(P,FVector::XAxisVector,300))>.12) continue;
				const double Near=Rise(P,FVector::YAxisVector,200),Wide=Rise(P,FVector::YAxisVector,800);
				if (FMath::Abs(Near)<.25||FMath::Abs(Near)>.5||Near*Wide<0||FMath::Abs(Wide)<.2) continue;
				Spot=P;break;
			}
			UE_LOG(LogTemp,Display,TEXT("GENESIS TREE ground: %s, rises %.2f along the fall and %.2f across it"),*Spot.ToCompactString(),Rise(Spot,FVector::XAxisVector,300),Rise(Spot,FVector::YAxisVector,300));
			ClearWood(Spot,1500);
		}
		const FTransform At(Spot);
		auto* N=GXPlant(C->GetWorld(),Look,At);
		Now=N;Blows=Chips=0;Stage=1;Wait=0;
		const FVector Axis=At.TransformPosition(FVector(N->Trunk->GetRelativeLocation().X,N->Trunk->GetRelativeLocation().Y,0)),Stand=Land(Axis-FVector(N->TrunkRadius+170,0,0));
		C->GetCharacterMovement()->StopMovementImmediately();
		C->SetActorLocation(FVector(Stand.X,Stand.Y,Stand.Z+C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+5),false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=Cast<APlayerController>(C->GetController())) PC->SetControlRotation(FRotator(-18,0,0));
		return;
	}
	if (!Tree) {Over(TEXT("the tree is gone"));return;}
	if (Stage<4) // three blows
	{
		if (Wait<(Stage==1?1.5f:.5f)) return;
		Wait=0;
		if (!Blow()) {Over(TEXT("nothing of it stands at 110 cm"));return;}
		Stage++;return;
	}
	if (Stage==4)
	{
		if (Wait<.5f) return;
		Picture(TEXT("cut"));Stage=5;Wait=0;return;
	}
	if (Stage==5)
	{
		if (Wait<.5f) return;
		const FVector Axis=Tree->Trunk->GetComponentLocation();
		UE_LOG(LogTemp,Display,TEXT("GENESIS TREE %s: %d blows, %d cuts, %s, radius %.1f where it was cut, %.1f by its socket, struck %.0f cm from its axis, %d chips in the air"),*Full,Blows,Tree->CutCount(),Tree->Carved()?TEXT("a notch"):TEXT("PAINTED ONLY"),Tree->LastWide(),Tree->TrunkRadius,FVector::Dist2D(Meets,Axis),Chips);
		if (!Tree->Carved()||Chips<1||Tree->CutCount()!=1) {Over(FString::Printf(TEXT("%s, %d chips, %d cuts from three blows in one place"),Tree->Carved()?TEXT("a notch"):TEXT("no notch"),Chips,Tree->CutCount()));return;}
		// Struck at its own trunk, and yet the cut is a splinter's: the wrong wood was felt out. (A bush is struck at a side stem.)
		if (FVector::Dist2D(Meets,Axis)<Tree->TrunkRadius*1.5f&&Tree->LastWide()<Tree->TrunkRadius*.4f) {Over(FString::Printf(TEXT("the cut is %.1f cm thick in a trunk of %.1f"),Tree->LastWide(),Tree->TrunkRadius));return;}
		for (int32 I=0;I<60&&!Tree->bSpent;I++) if (!Blow()) break;
		if (!Tree->bSpent) {Over(FString::Printf(TEXT("still stands after %d blows"),Blows));return;}
		Stage=6;Wait=0;Falls=0;Rounds=Fastest=Twist=Moved=0;
		if (bFall)
		{
			const FVector Aside=Land(Spot+FVector(-300,1300,0));
			C->SetActorLocation(FVector(Aside.X,Aside.Y,Aside.Z+C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+5),false,nullptr,ETeleportType::TeleportPhysics);
			if (auto* PC=Cast<APlayerController>(C->GetController())) PC->SetControlRotation(FRotator(16,-90,0));
		}
		return;
	}
	if (const auto* Log=Tree->Fallen())
	{
		const FVector Whirl=Log->GetPhysicsAngularVelocityInRadians();
		const float Along=FMath::Abs(float(Whirl|Log->GetUpVector()));
		Rounds+=Along*Dt/(2.f*PI);Twist=FMath::Max(Twist,Along);Fastest=FMath::Max(Fastest,float(Whirl.Size()));
		if (Whirl.Size()>.1||Log->GetPhysicsLinearVelocity().Size()>10) Moved=Wait;
	}
	if (bFall&&Falls<14&&Wait>.4f+.5f*Falls) {Picture(*FString::Printf(TEXT("fall%d"),Falls));Falls++;return;}
	if (Wait<(bFall?7.5f:4.5f)) return;
	if (Stage==6) {Picture(TEXT("stump"));Stage=7;return;}
	if (Wait<(bFall?8.f:5.f)||(Wait<Moved+1.f&&Wait<22.f)) return;
	FString Lies;
	if (const auto* Log=Tree->Fallen())
	{
		double Gap=1e9; // how far its lower side stands off the ground where it is nearest to it
		for (float Far:{-.8f,-.4f,0.f,.4f,.8f}) {const FVector P=Log->GetComponentLocation()+Log->GetUpVector()*Far*Log->GetScaledCapsuleHalfHeight();Gap=FMath::Min(Gap,P.Z-Log->GetScaledCapsuleRadius()-Land(P).Z);}
		UE_LOG(LogTemp,Display,TEXT("GENESIS TREE %s: turned %.2f times about its own axis, at most %.1f rad/s so and %.1f in all, lay still after %.1f s, %.0f cm off the ground, up %.2f"),*Full,Rounds,Twist,Fastest,Moved,Gap,Log->GetUpVector().Z);
		if (Rounds>.34f) Lies=FString::Printf(TEXT("it whirled %.1f times about its own axis"),Rounds);
		else if (Wait>=22.f) Lies=TEXT("it did not come to rest in 22 seconds");
		else if (Gap>60) Lies=FString::Printf(TEXT("it hangs %.0f cm over the ground"),Gap);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS TREE %s: down after %d blows, %s"),*Full,Blows,Tree->OwnStump()?TEXT("its own stump"):TEXT("the stump MODEL"));
	Over(Tree->OwnStump()?Lies:FString(TEXT("it left the stump model")));
#endif
}
// dev: -gxkit -gxtreeqa fells every kind with the player's own axe blows, each in one of six manners, and takes pictures for whoever looks at them
// afterwards: Saved/Screenshots/qa-<kind>-<manner>-01whole, 02first, 03chips, 04half, 05last, 06fall to 09fall, 10trunk, 11stump, 12end.
// A at the ground, B at the knee, C at the waist, D as high as he reaches, E spread over four heights, F at the waist from four sides.
// -gxtreeonly=Birch,Baobab: these alone; -gxtreeall: all six manners on each; -gxtreefrom=10 -gxtreeto=20: a part of the list.
void UGenesisSession::TreeQA(float Dt)
{
#if !UE_BUILD_SHIPPING
	struct FManner {TCHAR Name;float Side,Turn;float High[4];}; // the side he stands on at first, how far on he goes after each blow, the heights he aims at in turn
	static const FManner Manners[]={{TEXT('A'),0,0,{15,15,15,15}},{TEXT('B'),90,0,{45,45,45,45}},{TEXT('C'),180,0,{100,100,100,100}},{TEXT('D'),270,0,{195,195,195,195}},{TEXT('E'),0,0,{20,65,110,160}},{TEXT('F'),0,90,{100,100,100,100}}};
	constexpr int32 Ways=int32(UE_ARRAY_COUNT(Manners));
	static const bool bEach=FParse::Param(FCommandLine::Get(),TEXT("gxtreeall"));
	static const TArray<FString> Only=[]{FString V;TArray<FString> L;if (FParse::Value(FCommandLine::Get(),TEXT("gxtreeonly="),V,false)) V.ParseIntoArray(L,TEXT(","));return L;}();
	static const int32 From=[]{int32 V=0;FParse::Value(FCommandLine::Get(),TEXT("gxtreefrom="),V);return V;}(),To=[]{int32 V=GXTreeKinds;FParse::Value(FCommandLine::Get(),TEXT("gxtreeto="),V);return FMath::Min(V,GXTreeKinds);}();
	static int32 Turn=0,Stage=0,Landed=0,Misses=0,Bad=0,Seen=0,Falls=0,Taken=0;
	static float Wait=0,QuietFor=0,FirstHit=0,LastHit=0,Rest=0;
	static bool bSwings=false,bHalf=false,bLast=false;
	static FVector Spot=FVector::ZeroVector,AimAt,Beside,End;static double High=0;
	static TWeakObjectPtr<AWWResourceNode> Now;
	static TArray<TPair<float,FString>> Due; // pictures still to be taken, and when: no blow before they are
	static TArray<FWWStack> Pack;
	const float Clock=C->GetWorld()->GetTimeSeconds();
	const int32 Last=To*(bEach?Ways:1);
	if (!bPlaced||Title||Intro>0||Turn>Last||Clock<8) return;
	const int32 Kind=bEach?Turn/Ways:Turn;
	const FManner& How=Manners[Turn%Ways];
	if (Turn==Last) {Turn++;UE_LOG(LogTemp,Display,TEXT("GENESIS TREE QA %s (%d of %d with a fault)"),Bad||!Seen?TEXT("FAIL"):TEXT("PASS"),Bad,Seen);return;}
	if (Kind<From||(!Only.IsEmpty()&&!Only.ContainsByPredicate([&](const FString& K){return FString(GXTrees[Kind]).EndsWith(K);}))) {Turn++;return;}
	const FString Name=GXTrees[Kind];
	auto Picture=[&](const FString& Of){FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("qa-%s-%c-%s.png"),*Name,How.Name,*Of),false,false);};
	auto Over=[&](const FString& Why)
	{
		Bad+=!Why.IsEmpty();Seen++;
		UE_LOG(LogTemp,Display,TEXT("GENESIS QA %s %c: %s"),*Name,How.Name,Why.IsEmpty()?TEXT("ok"):*(TEXT("FAULT, ")+Why));
		if (Now.IsValid()) Now->Destroy();
		C->Inventory->SetStacks(Pack);Due.Reset();Turn++;Stage=0;Wait=0;
	};
	auto Look=[&](const FVector& Point){if (auto* PC=Cast<APlayerController>(C->GetController())) PC->SetControlRotation((Point-C->Camera->GetComponentLocation()).Rotation());};
	auto Stand=[&](const FVector& P)
	{
		const FVector Foot=Land(P);
		C->GetCharacterMovement()->StopMovementImmediately();
		C->SetActorLocation(FVector(Foot.X,Foot.Y,Foot.Z+C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+5),false,nullptr,ETeleportType::TeleportPhysics);
	};
	Wait+=Dt;S->Food=90;C->Health=100;
	auto* Tree=Now.Get();
	if (Stage==0)
	{
		if (Wait<.3f) return;
		auto* Mesh1=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),*Name,*Name,*Name));
		if (Spot.IsZero()) {Spot=Land(C->GetActorLocation()+FVector(900,0,0));ClearWood(Spot,3500);Pack=C->Inventory->GetStacks();}
		if (!Mesh1) {Over(TEXT("no model"));return;}
		Tree=GXPlant(C->GetWorld(),Mesh1,FTransform(Spot));
		Now=Tree;High=Mesh1->GetBounds().BoxExtent.Z*2;
		Landed=Misses=Falls=Taken=0;bSwings=bHalf=bLast=false;FirstHit=LastHit=QuietFor=Rest=0;
		S->Held="Axe";
		Stand(Spot-FVector(High*.9+500,0,0));
		Stage=1;Wait=0;return;
	}
	if (!Tree) {Over(TEXT("the tree is gone"));return;}
	const FVector Axis=Stage<3?Tree->GetActorTransform().TransformPosition(FVector(Tree->Trunk->GetRelativeLocation().X,Tree->Trunk->GetRelativeLocation().Y,0)):End;
	if (!Due.IsEmpty()&&Clock>=Due[0].Key) {Picture(Due[0].Value);Due.RemoveAt(0);return;}
	if (Stage==1)
	{
		Look(Spot+FVector(0,0,High*.45));
		if (Wait>1.6f) {Picture(TEXT("01whole"));Stage=2;Wait=0;}
		return;
	}
	if (Stage==2) // the blows
	{
		if (Wait<.1f) return; // the first picture is taken from where he still stands
		TArray<FVector> Places;TArray<int32> Blows;int32 Sum=0;
		Tree->Wounds(Places,Blows);
		for (int32 N:Blows) Sum+=N;
		if (Sum>Landed||Tree->bSpent)
		{
			Landed=FMath::Max(Sum,Landed+1);bSwings=false;Misses=0;
			if (Landed==1) FirstHit=Clock;
			LastHit=Clock;
			if (Tree->bSpent)
			{
				const FVector Way=FRotator(0,Tree->FallYaw,0).Vector();
				Beside=Spot+Way*High*.3+FVector(-Way.Y,Way.X,0)*FMath::Max(750.,High*.8);
				AimAt=Spot+Way*High*.25+FVector(0,0,High*.25);End=Axis;
				Stand(Beside);Look(AimAt);
				Due.Reset();
				Stage=3;Wait=0;return;
			}
			if (Landed==1) Due.Emplace(Clock+.85f,FString(TEXT("02first")));
			else if (Landed==2) Due.Emplace(Clock+.17f,FString(TEXT("03chips")));
			else if (!bLast&&Tree->HitsRemaining()<=1) {bLast=true;Due.Emplace(Clock+.85f,FString(TEXT("05last")));}
			else if (!bHalf&&Tree->LastDeep()>=.45f) {bHalf=true;Due.Emplace(Clock+.85f,FString(TEXT("04half")));}
		}
		if (Action>0||!Due.IsEmpty()) return;
		if (bSwings) {bSwings=false;Misses++;} // that one met nothing
		if (Misses>16||Landed>90) {Over(Misses>16?FString::Printf(TEXT("after %d blows the axe meets it no more at %.0f cm"),Landed,How.High[Landed%4]):FString(TEXT("it stands after 90 blows")));return;}
		static const float Off[]={0,6,-6,14,-14,28,-28,45,-45}; // a bush is struck at one of its side stems
		const FVector Out=FRotator(0,180+How.Side+How.Turn*Landed,0).Vector();
		const FVector Foot=Axis+Out*(Tree->TrunkRadius+(Misses>8?70.:105.));
		if (FVector::Dist2D(C->GetActorLocation(),Foot)>25) {Stand(Foot);Wait=-.7f;return;} // and he comes to rest there first
		Look(FVector(Axis.X,Axis.Y,Spot.Z+How.High[Landed%4])+FVector(-Out.Y,Out.X,0)*Off[Misses%9]);
		if (!bSwings&&Wait>.25f) {S->Held="Axe";LookAt();Command(20);bSwings=Action>0;Wait=.1f;}
		return;
	}
	const auto* Log=Tree->Fallen();
	if (Stage==3) // the fall
	{
		Look(AimAt);
		const bool bMoves=Log&&(Log->GetPhysicsLinearVelocity().Size()>10||Log->GetPhysicsAngularVelocityInRadians().Size()>.1);
		if (bMoves) Rest=Wait;
		// Four of the fall, by how far over it is: a tall one takes twice as long as a small one.
		static const double Leans[]={10,35,60,84};
		const double Tilt=Log?FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(double(Log->GetUpVector().Z),-1.,1.))):0;
		if (Taken<4&&(Tilt>=Leans[Taken]||(Wait>4.f&&Wait>Rest+1.f))) {Picture(FString::Printf(TEXT("%02dfall"),6+Taken));Taken++;return;}
		if (!Due.IsEmpty()||(Wait<Rest+1.f&&Wait<25.f)||Wait<4.f) return;
		if (Falls==0) {Falls=1;AimAt=Log?Log->GetComponentLocation():Spot;Look(AimAt);QuietFor=Clock;return;}
		if (Clock<QuietFor+.6f) return;
		Picture(TEXT("10trunk"));Stage=4;Wait=0;return;
	}
	if (Stage==4) // the stump, from the side he struck it last
	{
		if (Wait<.1f) return;
		const double Cut1=Tree->GetActorTransform().TransformPosition(Tree->CutPlace()).Z;
		if (Falls==1) {Falls=2;Stand(End+FRotator(0,180+How.Side+How.Turn*(Landed-1)+25,0).Vector()*(Tree->TrunkRadius+130));Wait=.1f;}
		Look(FVector(End.X,End.Y,FMath::Max(Cut1-10,Spot.Z+10)));
		if (Wait<1.2f) return;
		Picture(TEXT("11stump"));Stage=5;Wait=0;return;
	}
	if (Stage==5) // the end of the trunk where it broke
	{
		if (Wait<.1f) return;
		if (!Log) {Stage=6;return;}
		const FVector Up=Log->GetUpVector(),Low=Log->GetComponentLocation()-Up*Log->GetScaledCapsuleHalfHeight();
		if (Falls==2) {Falls=3;Stand(Low-FRotator(0,35,0).RotateVector(Up.GetSafeNormal2D())*(Log->GetScaledCapsuleRadius()+170));Wait=.1f;}
		Look(Low);
		if (Wait<1.2f) return;
		Picture(TEXT("12end"));Stage=6;Wait=0;return;
	}
	if (Wait<.2f) return;
	if (Seen==0&&Log&&Wait<110) return; // with the first one he waits until the trunk is gone
	if (Seen==0) UE_LOG(LogTemp,Display,TEXT("GENESIS QA the first trunk %s"),Log?TEXT("lies there still after two minutes"):*FString::Printf(TEXT("was gone %.0f s after the last blow"),Clock-LastHit));
	FString Got;
	for (const auto& Row:C->Inventory->GetStacks()) if (const int32 More=Row.Count-WWStacks::Count(Pack,Row.Item);More>0) Got+=FString::Printf(TEXT(" %s +%d"),*Row.Item.ToString(),More);
	UE_LOG(LogTemp,Display,TEXT("GENESIS QA %s %c: %.1f m high, trunk %.0f cm, %d blows in %.1f s, %d cuts, broke at %.0f cm, fell towards %.0f after the last blow from %.0f, at rest after %.1f s,%s"),*Name,How.Name,High/100,Tree->TrunkRadius*2,Landed,LastHit-FirstHit,Tree->CutCount(),
		Tree->GetActorTransform().TransformPosition(Tree->CutPlace()).Z-Spot.Z,FRotator::NormalizeAxis(Tree->FallYaw),FRotator::NormalizeAxis(How.Side+How.Turn*(Landed-1)),Rest,Got.IsEmpty()?TEXT(" nothing gained"):*Got);
	// He must not walk through it: across every piece, from the side and at its own height, there is something in his way.
	int32 Open1=0;
	for (const auto& P:Tree->Lying())
	{
		const FVector At=P->GetComponentLocation(),Side=(FVector::UpVector^P->GetUpVector()).GetSafeNormal()*(P->GetScaledCapsuleRadius()+60);
		TArray<FHitResult> Met;
		FHitResult One;
		C->GetWorld()->LineTraceMultiByObjectType(Met,At+Side,At-Side,FCollisionObjectQueryParams(ECC_WorldDynamic),FCollisionQueryParams(NAME_None,false,C));
		// Two pieces that cover each other are one trunk: any of them in his way will do.
		const bool bWay=C->GetWorld()->SweepSingleByChannel(One,At+Side,At-Side,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(4),FCollisionQueryParams(NAME_None,false,C))&&One.GetComponent()&&Tree->Lying().ContainsByPredicate([&](const auto& Q){return Q.Get()==One.GetComponent();});
		if (bWay||Met.ContainsByPredicate([&](const FHitResult& H){return H.GetComponent()==P&&P->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block;})) continue;
		Open1++;
		FString Seen1;for (const auto& H:Met) Seen1+=TEXT(" ")+GetNameSafe(H.GetComponent());
		UE_LOG(LogTemp,Display,TEXT("GENESIS QA %s piece %d is open: %.0f cm thick, %.0f long, collision %d, slope %.2f, %.0f cm from him, %.0f over the ground, met%s"),*Name,Tree->Lying().IndexOfByKey(P),P->GetScaledCapsuleRadius()*2,P->GetScaledCapsuleHalfHeight()*2,
			int32(P->GetCollisionEnabled()),P->GetUpVector().Z,FVector::Dist(At,C->GetActorLocation()),At.Z-Land(At).Z,Met.IsEmpty()?TEXT(" nothing"):*Seen1);
	}
	Over(!Tree->OwnStump()?FString(TEXT("it left the stump model")):Rest>=24?FString(TEXT("the trunk did not come to rest")):Log&&(Open1||Tree->Lying().IsEmpty())?FString::Printf(TEXT("he can walk through %d of its %d pieces"),Open1,Tree->Lying().Num()):FString());
#endif
}
void UGenesisSession::BodyTest(float Dt)
{
#if !UE_BUILD_SHIPPING
	if (static const bool bTrees=FParse::Param(FCommandLine::Get(),TEXT("gxtreetest"));bTrees) {TreeTest(Dt);return;}
	if (static const bool bAsked=FParse::Param(FCommandLine::Get(),TEXT("gxtreeqa"));bAsked) {TreeQA(Dt);return;}
	// -gxwalk: once the player stands and is free, W goes down for five seconds. With -gxstart, from the title through the film to the first steps.
	if (static int32 Walk=FParse::Param(FCommandLine::Get(),TEXT("gxwalk"));Walk&&bPlaced&&!Title&&Intro<=0&&!bFilm)
	{
		static float Gone=0;static FVector From;
		auto* Me=Cast<APlayerController>(C->GetController());
		if (Walk==1) {Walk=2;From=C->GetActorLocation();UE_LOG(LogTemp,Display,TEXT("GENESIS walk: free at %s, standing %d, health %.0f"),*From.ToCompactString(),C->GetCharacterMovement()->IsMovingOnGround(),C->Health);if (Me) Me->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::W,IE_Pressed,1.f));}
		else if ((Gone+=Dt)>5) {Walk=0;UE_LOG(LogTemp,Display,TEXT("GENESIS walk: %.0f cm in five seconds, at %s, standing %d"),FVector::Dist2D(From,C->GetActorLocation()),*C->GetActorLocation().ToCompactString(),C->GetCharacterMovement()->IsMovingOnGround());if (Me) Me->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::W,IE_Released,0.f));}
	}
	static const bool bBody=FParse::Param(FCommandLine::Get(),TEXT("gxbodytest"));
	static const int32 Cut=[]{int32 V=0;FParse::Value(FCommandLine::Get(),TEXT("gxprune="),V);return V;}();
	static const FString Show=[]{FString V;FParse::Value(FCommandLine::Get(),TEXT("gxshow="),V);return V;}();
	if ((!bBody&&!Cut&&Show.IsEmpty())||!bPlaced||Title||Intro>0) return;
	static const int32 Last=[]{int32 V=8;FParse::Value(FCommandLine::Get(),TEXT("gxbodylast="),V);return V;}(); // -gxbodyfirst=4 -gxbodylast=5: only the trees
	static float Clock=0,Over=0;static int32 Case=[]{int32 V=0;FParse::Value(FCommandLine::Get(),TEXT("gxbodyfirst="),V);return V;}(),Try=0,Fail=0;static bool bBegun=false;
	static FVector Mark,Way;static float Close=0,Before=0,Red=0,Low=0;static FString Told;static FName What;static FVector Trod;static bool bThrough=false;
	static int32 MostRound=0,MostBent=0;static FString Planted; // a sapling: the most that were known round him and bent on the way, and how it is set out
	static TWeakObjectPtr<AWWResourceNode> Tree;static TArray<TWeakObjectPtr<AWWResourceNode>> Used;
	const float Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),Wide=C->GetCapsuleComponent()->GetScaledCapsuleRadius();
	auto* PC=Cast<APlayerController>(C->GetController());
	auto Expect=[&](bool Good,const FString& Text){UE_LOG(LogTemp,Display,TEXT("GENESIS BODY %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),*Text);Fail+=!Good;};
	// The soil itself: Land() may answer with the top of the tree or the trunk that stands there.
	auto Bare=[&](FVector P)->double {TArray<FHitResult> Hits;C->GetWorld()->LineTraceMultiByObjectType(Hits,FVector(P.X,P.Y,P.Z+18000),FVector(P.X,P.Y,P.Z-18000),FCollisionObjectQueryParams(ECC_WorldStatic),FCollisionQueryParams(NAME_None,false,C));for (const auto& H:Hits) if (H.GetActor()&&H.GetActor()->GetClass()->GetName().Contains(TEXT("Landscape"))) return H.ImpactPoint.Z;return Land(P).Z;};
	auto Put=[&](FVector P,FVector Look,float Up=5){C->GetCharacterMovement()->StopMovementImmediately();C->SetActorLocation(FVector(P.X,P.Y,Bare(P)+Half+Up),false,nullptr,ETeleportType::TeleportPhysics);if(PC)PC->SetControlRotation(FRotator(-6,(Look-P).Rotation().Yaw,0));};
	auto Saplings=[&](TFunctionRef<void(const UStaticMesh*,const FTransform&)> Do)
	{
		for (const auto& Weak:Thicket) if (auto* P=Weak.Get();P&&P->GetStaticMesh()) for (int32 I=0;I<P->GetInstanceCount();I++) if (FTransform T;P->GetInstanceTransform(I,T,true)&&T.GetScale3D().GetAbsMax()>.005) Do(P->GetStaticMesh(),T);
		for (const auto& Weak:Young) if (auto* A=Weak.Get()) Do(A->GetStaticMeshComponent()->GetStaticMesh(),A->GetActorTransform());
	};
	// -gxshow=thin|giant|stump|cut|sapling|pruned|clay|hurt|beasts|raft|boat|lamp|friends|deer|glass|mine|domino|chess stands the player before one of those, for -wwshot. -gxshowside=degrees picks the side.
	if (!Show.IsEmpty())
	{
		static bool bShown=false;
		if (Show==TEXT("hurt")) {if (bShown||C->GetWorld()->GetTimeSeconds()>10) {if (!bShown) C->Health=45;bShown=true;C->HurtShow=1;C->HurtFrom=C->GetActorLocation()+C->GetActorRightVector()*300;}return;}
		if (bShown||C->GetWorld()->GetTimeSeconds()<4) return;
		bShown=true;
		auto Face=[&](FVector P,FVector Look){Put(P,Look);if (PC) PC->SetControlRotation((FVector(Look.X,Look.Y,Bare(Look)+(Show==TEXT("cut")?95:35))-FVector(P.X,P.Y,Bare(P)+165)).Rotation());};
		float Turn=0;FParse::Value(FCommandLine::Get(),TEXT("gxshowside="),Turn);
		const FVector Side=FRotator(0,Turn,0).Vector();
		if (Show==TEXT("beasts"))
		{
			const FVector At=C->GetActorLocation()+Side*560,Across=FRotator(0,Turn+90,0).Vector();
			static const EWWAnimal All[]={EWWAnimal::Stag,EWWAnimal::Doe,EWWAnimal::Wolf,EWWAnimal::Boar,EWWAnimal::Goat,EWWAnimal::Rabbit};
			for (int32 I=0;I<6;I++) if (auto* A=Breed(All[I],Land(At+Across*(I*170-425)),Turn+110+15*I)) A->bTame=true;
			Face(C->GetActorLocation(),At);return;
		}
		if (Show==TEXT("deer")) // a doe and her fawn
		{
			const FVector Here=C->GetActorLocation(),At=Here+Side*430;
			auto* Doe=Breed(EWWAnimal::Doe,Land(At),Turn+100);
			if (Doe) {Doe->bTame=true;if (auto* A=Breed(EWWAnimal::Doe,Land(At+FRotator(0,Turn+90,0).Vector()*150-Side*50),Turn+140,Doe)) A->bTame=true;}
			Face(Here,At);return;
		}
		if (Show==TEXT("glass")) // a greenhouse with its crop
		{
			const FVector Here=C->GetActorLocation(),At=Land(Here+Side*820);
			ClearWood(At,700);
			AddUnit("Greenhouse",At,Turn+130);S->Units.Last().Output.Add({"Berry",12});
			Face(Here,At);return;
		}
		if (Show==TEXT("mine")&&bMine) // the room by the shaft with its lamps lit
		{
			for (const TCHAR* K:{TEXT("MineOpen"),TEXT("PumpMended"),TEXT("MineDry")}) S->Milestones.AddUnique(K);
			const int32 First=S->Units.Num();
			AddUnit("FuelGen",Land(MineMouth+FVector(-900,900,0)),0);S->Units.Last().Input.Add({"Fuel",20});
			AddUnit("Pole",Land(MineMouth+FVector(-300,900,0)),0);
			AddLink(S->Units[First].Id,S->Units[First+1].Id,"Wire");
			MineBed();MineDoorTo(MineDoorAt=1);MineLook=0;
			const FVector P=MineFoot.TransformPosition(FVector(1330,30,Half+6)),To=MineFoot.TransformPosition(FVector(2300,120,90));
			C->GetCharacterMovement()->StopMovementImmediately();
			C->SetActorLocation(P,false,nullptr,ETeleportType::TeleportPhysics);
			if (PC) PC->SetControlRotation((To-P-FVector(0,0,64)).Rotation());
			return;
		}
		if (Show==TEXT("raft")||Show==TEXT("boat")||Show==TEXT("lamp")||Show==TEXT("friends")) {SeaShow(Show);return;}
		if (Show==TEXT("board")||Show==TEXT("tracks")||Show==TEXT("lamp2")||Show==TEXT("layer")||(Show.Len()==4&&Show.StartsWith(TEXT("end")))) {EndShow(Show);return;}
		if (Show==TEXT("hearth")||Show==TEXT("footing")) {ColdShow(Show);return;}
		if (Show==TEXT("truck")||Show==TEXT("cab")||Show==TEXT("rope")) {RoadShow(Show);return;}
		if (Show==TEXT("domino")||Show==TEXT("chess")) {Tables->DominoStand(Show==TEXT("chess"));return;}
		if (Show==TEXT("clay")) {if (ClayAt.Num()) Face(ClayAt[0]+Side*420,ClayAt[0]);return;}
		if (Show==TEXT("sapling")||Show==TEXT("pruned"))
		{
			FVector Best=FVector::ZeroVector;
			Saplings([&](const UStaticMesh* M,const FTransform& T){if (M->GetPathName().Contains(TEXT("sapling"))&&FMath::IsWithin(M->GetBounds().BoxExtent.Z*2*T.GetScale3D().Z,130.,260.)&&FVector::DistSquared2D(T.GetLocation(),Origin)<FVector::DistSquared2D(Best,Origin)+(Best.IsZero()?1e14:0)) Best=T.GetLocation();});
			bool Done=false;
			if (Show==TEXT("pruned")) for (int32 A=0;A<8&&!Done;A++) {const FVector P=Land(Best+FRotator(0,45.f*A,0).Vector()*120)+FVector(0,0,150);Done=Prune(P,(Best+FVector(0,0,60)-P).GetSafeNormal(),185);}
			UE_LOG(LogTemp,Display,TEXT("GENESIS BODY show %s at %s, cut %d"),*Show,*Best.ToCompactString(),Done);
			Face(Best+Side*230,Best);return;
		}
		const float Least=Show==TEXT("giant")?30.f:Show==TEXT("thin")?8.f:12.f,Most=Show==TEXT("giant")?400.f:Show==TEXT("thin")?16.f:32.f; // firs are things of their own only near the player: go near one with -wwat
		AWWResourceNode* Best=nullptr;
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
			if (A->Item=="Wood"&&!A->bSpent&&FMath::IsWithin(A->TrunkRadius*A->GetActorScale3D().X,Least,Most)&&(!Best||FVector::DistSquared2D(A->GetActorLocation(),C->GetActorLocation())<FVector::DistSquared2D(Best->GetActorLocation(),C->GetActorLocation()))) Best=*A;
		if (!Best) return;
		const FVector At=Best->GetActorLocation();const float R=Best->TrunkRadius*Best->GetActorScale3D().X;
		const int32 Blows=Show==TEXT("stump")?60:Show==TEXT("cut")?5:0;
		Best->RegrowSeconds=0;
		for (int32 I=0;I<Blows&&!Best->bSpent;I++) Best->Hit(C->Inventory,EWWTool::Axe,At+Side*150,FVector(At.X,At.Y,Bare(At)+(Show==TEXT("stump")?60:105))+Side*R*.95);
		UE_LOG(LogTemp,Display,TEXT("GENESIS BODY show %s: %.0f cm in radius at %s"),*Show,R,*At.ToCompactString());
		Face(At+Side*(R+(Show==TEXT("cut")?130:210)),At);
		return;
	}
	Clock+=Dt;
	if (bBody&&Case>Last&&Case<100) {Case=100;UE_LOG(LogTemp,Display,TEXT("GENESIS BODY TEST %s (%d failed)"),Fail?TEXT("FAIL"):TEXT("PASS"),Fail);}
	if (Case>=100) return;
	if (Cut)
	{
		if (Case||Clock<4) return;
		Case=1;
		if (Cut==1)
		{
			TArray<FVector> Near;
			Saplings([&](const UStaticMesh* M,const FTransform& T){if (M->GetPathName().Contains(TEXT("sapling"))&&M->GetBounds().BoxExtent.Z*2*T.GetScale3D().Z>110) Near.Add(T.GetLocation());});
			const FVector Here=C->GetActorLocation();
			Near.Sort([&](const FVector& A,const FVector& B){return FVector::DistSquared2D(A,Here)<FVector::DistSquared2D(B,Here);});
			const int32 Had=C->Inventory->CountOf("Branch");
			bool Done=false;
			for (int32 I=0;I<FMath::Min(20,Near.Num())&&!Done;I++) for (int32 A=0;A<8&&!Done;A++)
			{
				const FVector P=Land(Near[I]+FRotator(0,45.f*A,0).Vector()*120)+FVector(0,0,150);
				if (Prune(P,(Near[I]+FVector(0,0,60)-P).GetSafeNormal(),185)) {Done=true;Put(Near[I]+FRotator(0,45.f*A,0).Vector()*260,Near[I]);}
			}
			Expect(Done&&S->Pruned.Num()>0&&C->Inventory->CountOf("Branch")==Had+2,FString::Printf(TEXT("a young tree cut: %d on the list, first at %s, %d branches more"),S->Pruned.Num(),S->Pruned.Num()?*S->Pruned.Last().ToCompactString():TEXT("-"),C->Inventory->CountOf("Branch")-Had));
			if (Near.Num()>1)
			{
				const FVector Under=Near.Last();const int32 Listed=S->Pruned.Num(),Broke=Crush(Under-FVector(900,20,0),Under+FVector(900,-20,0),30);
				Expect(Broke>0&&S->Pruned.Num()==Listed+Broke,FString::Printf(TEXT("a trunk that comes down breaks %d young trees under it"),Broke));
			}
			Save();
		}
		else
		{
			int32 Stands=0,All=0;
			Saplings([&](const UStaticMesh* M,const FTransform& T){if (!M->GetPathName().Contains(TEXT("sapling"))) return;All++;for (const FVector& P:S->Pruned) Stands+=T.GetLocation().Equals(P,2);});
			Expect(S->Pruned.Num()>0&&!Stands,FString::Printf(TEXT("after loading: %d cut, %d of them stand again, %d young trees in all"),S->Pruned.Num(),Stands,All));
		}
		return;
	}
	if (!bBegun&&!Try&&C->GetWorld()->GetTimeSeconds()<6) return; // trees made this second do not fall, they are felled
	C->Inventory->Add("Axe",C->Inventory->CountOf("Axe")?0:1);
	S->Food=90;
	if (static int32 Settled=-1;Settled!=Case) {Settled=Case;GXSettle(C->GetWorld());} // each case may set out models of its own
	auto Next=[&]{Case++;Try=0;Clock=0;bBegun=false;};
	// 0-3: a sapling, which bends and lets one through; a stone, a fallen trunk, a fir, which do not. Up to four of each, from the first side that is free.
	if (Case<4)
	{
		static const TCHAR* Kinds[]={TEXT("sapling"),TEXT("rock"),TEXT("dead_tree_trunk"),TEXT("fir")};
		if (!bBegun)
		{
			struct FSpot{FVector At;FString Name;};
			TArray<FSpot> Spots;
			if (Case<2) Saplings([&](const UStaticMesh* M,const FTransform& T){const FVector Size=M->GetBounds().BoxExtent*T.GetScale3D().GetAbs();
				if (M->GetPathName().Contains(Kinds[Case])&&Size.Z*2>(Case?110:130)) Spots.Add({Case?T.TransformPosition(M->GetBounds().Origin):T.GetLocation(),FString::Printf(TEXT("%s, %.0f cm high"),*M->GetName(),Size.Z*2)});});
			else if (Case==2) {for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A) if (const UStaticMesh* M=A->GetStaticMeshComponent()->GetStaticMesh();M&&M->GetName().Contains(Kinds[2])&&A->GetComponentsBoundingBox().GetExtent().Z>30) Spots.Add({A->GetComponentsBoundingBox().GetCenter(),FString::Printf(TEXT("%s of %s at %s, size %.2f, solid %d, box %s"),*M->GetName(),A->Tags.Num()?*A->Tags[0].ToString():TEXT("-"),*A->GetActorLocation().ToCompactString(),A->GetActorScale3D().X,int32(A->GetStaticMeshComponent()->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block&&A->GetActorEnableCollision()),*A->GetComponentsBoundingBox().GetExtent().ToCompactString())});}
			else for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) if (A->Item=="Wood"&&!A->bSpent&&A->TrunkRadius>0) Spots.Add({A->GetActorLocation(),FString::Printf(TEXT("fir, %.0f cm in radius"),A->TrunkRadius*A->GetActorScale3D().X)});
			Spots.Sort([&](const FSpot& A,const FSpot& B){return FVector::DistSquared2D(A.At,Origin)<FVector::DistSquared2D(B.At,Origin);});
			int32 Skip=Try;
			for (const FSpot& X:Spots)
			{
				bool Clear=false;
				for (int32 A=0;A<12&&!Clear;A++)
				{
					Way=FRotator(0,30.f*A,0).Vector();
					const FVector From=Land(X.At-Way*330),To=Land(X.At-Way*(Case==2?190:130)),Past=Land(X.At+Way*150);
					if (From.Z<-1000000||FMath::Abs(From.Z-To.Z)>45||FMath::Abs(Past.Z-From.Z)>70) continue;
					Stand(X.At);
					FCollisionQueryParams Q(NAME_None,false,C);
					Clear=!C->GetWorld()->SweepTestByChannel(From+FVector(0,0,Half+20),To+FVector(0,0,Half+20),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Wide,Half),Q);
				}
				if (!Clear||Skip-->0) continue;
				MostRound=MostBent=0;Planted=TEXT("set down by itself");
				if (!Case) for (const auto& Weak:Thicket) if (const auto* Handful=Weak.Get()) for (int32 J=0;J<Handful->GetInstanceCount();J++)
					if (FTransform T;Handful->GetInstanceTransform(J,T,true)&&T.GetLocation().Equals(X.At,1)) Planted=Handful->Bounds.GetBox().ExpandBy(1).IsInsideXY(X.At)?TEXT("painted"):TEXT("painted, OUTSIDE the engine's box of its handful");
				Mark=X.At;Told=X.Name;Close=1e6f;Red=0;bBegun=true;Clock=0;Trod=FVector::ZeroVector;bThrough=false;
				Put(Mark-Way*330,Mark);break;
			}
			if (!bBegun) {Expect(false,FString::Printf(TEXT("%s number %d: none to walk into (%d on the map)"),Kinds[Case],Try,Spots.Num()));Next();}
			return;
		}
		if (Clock<1) return;
		C->AddMovementInput(Way);
		const FVector P=C->GetActorLocation();
		// A lying trunk is long and bent: he may slide along it and round its end, and the middle of its box may be thin air. What
		// counts is that the line he walked, at the knee and at the hip, never goes through the wood.
		if (Case==2&&!Trod.IsZero()) for (float Up:{46.f,Half})
		{
			FHitResult Wood;const FVector Foot1(0,0,Up-Half);
			bThrough|=C->GetWorld()->LineTraceSingleByChannel(Wood,Trod+Foot1,P+Foot1,ECC_Pawn,FCollisionQueryParams(NAME_None,true,C))&&Wood.GetActor()&&Told.Contains(Wood.GetActor()->GetActorLocation().ToCompactString());
		}
		Trod=P;
		const double Along=(P-Mark)|Way,Off=FMath::Abs((P-Mark)|FVector(-Way.Y,Way.X,0));
		MostRound=FMath::Max(MostRound,Sprigs.Num());MostBent=FMath::Max(MostBent,Bends.Num());
		for (const auto& X:Bends) if (!Case&&X.Was.GetLocation().Equals(Mark,30)) Red=FMath::Max(Red,float(X.At.Size()));
		if (Case==2?(Off<60&&FMath::Abs(Along)<Close):FVector::Dist2D(P,Mark)<Close) {Close=Case==2?FMath::Abs(Along):FVector::Dist2D(P,Mark);Over=P.Z-Half-Bare(P);}
		if (Clock<3.6f) return;
		const float Feet=P.Z-Half-Bare(P);
		// Past the middle in a straight line and never held off is walked through; round it or over it is not.
		if (!Case) Expect(Along>40&&Red>8,FString::Printf(TEXT("%s bends and lets a walker through: ends %.0f cm past it, bent %.0f cm at the chest (at most %d painted ones round him, %d loose, he came as near as %.0f cm, %s)"),*Told,Along,Red,MostRound,MostBent,Close,*Planted));
		else Expect(Case==2?!bThrough:Close>Wide*.9f||Over>25,FString::Printf(TEXT("%s stops a walker: never nearer than %.0f cm (body %.0f), ends %.0f cm along, %.0f aside, feet %.0f over the ground when nearest, %.0f at the end"),*Told,Close,Wide,Along,Off,Over,Feet));
		bBegun=false;Clock=0;if (++Try>=4) Next();
		return;
	}
	// 4: a tree comes down on the player 6 m out in its lane; 5: 1.5 m from the stump.
	if (Case<6)
	{
		const float Out=Case==4?600:150;
		if (!bBegun&&Case==4&&Try==0) // blows in different places do not add up, on any kind of tree; in one place they do
			for (const TCHAR* Kind:{TEXT("/Game/Genesis/Found/GX_Tree_Oak/StaticMeshes/GX_Tree_Oak.GX_Tree_Oak"),TEXT("/Game/Genesis/Found/GX_SpruceA/StaticMeshes/GX_SpruceA.GX_SpruceA"),TEXT("/Game/Props/fir_tree_01/StaticMeshes/SM_Fir_A.SM_Fir_A")})
			{
				auto* Look=LoadObject<UStaticMesh>(nullptr,Kind);
				if (!Look) {Expect(false,FString::Printf(TEXT("no model %s"),Kind));continue;}
				const FTransform Spot(Land(Origin+FVector(900,-700,0)));
				auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),Spot,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
				N->Mesh->SetStaticMesh(Look);N->Item="Wood";N->RequiredTool=EWWTool::Axe;N->Hits=6;N->YieldPerHit=2;N->TrunkRadius=28;N->FallSeconds=2.6f;
				N->FinishSpawning(Spot);
				const float R=N->TrunkRadius;
				auto Swing=[&](float Turn,float Up){const FVector Side=FRotator(0,Turn,0).Vector();N->Hit(C->Inventory,EWWTool::Axe,Spot.GetLocation()+Side*150,N->Trunk->GetComponentLocation()*FVector(1,1,0)+FVector(0,0,Spot.GetLocation().Z+Up)+Side*R);};
				const int32 Had=C->Inventory->CountOf("Wood");
				for (int32 I=0;I<8;I++) Swing(I*137.f,80.f+I%4*28.f);
				const bool bStands=!N->bSpent;const int32 Most=N->Hits,Then=N->HitsRemaining();
				// Saved half cut and loaded again: the same marks, as deep as they were.
				{
					TArray<FVector> Cut1;TArray<int32> Times1;TArray<float> Lean1;N->Wounds(Cut1,Times1,&Lean1);
					auto* Twin=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),Spot,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
					Twin->Mesh->SetStaticMesh(Look);Twin->Item="Wood";Twin->RequiredTool=EWWTool::Axe;Twin->Hits=6;Twin->YieldPerHit=2;Twin->TrunkRadius=28;Twin->FallSeconds=2.6f;
					Twin->FinishSpawning(Spot);Twin->Wound(Cut1,Times1,Lean1);
					Expect(N->CutCount()>1&&Twin->CutCount()==N->CutCount()&&Twin->HitsRemaining()==Then,FString::Printf(TEXT("%s: half cut, saved and loaded: %d cuts and %d blows left, before it %d and %d"),*Look->GetName(),Twin->CutCount(),Twin->HitsRemaining(),N->CutCount(),Then));
					Twin->Destroy();
				}
				int32 Same=0;
				for (;Same<60&&!N->bSpent;Same++) Swing(0,80);
				Expect(C->Inventory->CountOf("Wood")-Had==N->YieldPerHit*N->Hits,FString::Printf(TEXT("%s: %d wood for %d blows, however they were spread"),*Look->GetName(),C->Inventory->CountOf("Wood")-Had,8+Same));
				Expect(bStands&&Then>=Most-2&&Same==Then&&N->OwnStump(),FString::Printf(TEXT("%s: eight blows in eight places and it stands (%d of %d left), %d more in one place fell it, %s"),*Look->GetName(),Then,Most,Same,N->Carved()||N->OwnStump()?TEXT("cut for real"):TEXT("PAINTED ONLY")));
				N->Destroy();
			}
		// Under a low crown one walks in as far as the wood: its leaves stop neither him nor the axe.
		if (!bBegun&&Case==4&&Try==0)
			for (const TCHAR* Kind:{TEXT("Rowan"),TEXT("Apple"),TEXT("Hawthorn"),TEXT("Yew"),TEXT("DatePalm"),TEXT("CoconutPalm")})
			{
				auto* Look=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_Tree_%s/StaticMeshes/GX_Tree_%s.GX_Tree_%s"),Kind,Kind,Kind));
				if (!Look) {Expect(false,FString::Printf(TEXT("no model %s"),Kind));continue;}
				const FTransform Spot(Land(Origin+FVector(900,-700,0)));
				auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),Spot,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
				N->Mesh->SetStaticMesh(Look);N->Item="Wood";N->RequiredTool=EWWTool::Axe;N->Hits=6;N->YieldPerHit=2;N->TrunkRadius=28;N->FallSeconds=2.6f;
				N->FinishSpawning(Spot);
				const FVector Stem=N->Trunk->GetComponentLocation()*FVector(1,1,0)+FVector(0,0,Spot.GetLocation().Z);
				int32 Held=0,Open=0,Leaves=0;
				for (int32 A=0;A<12;A++)
				{
					const FVector Side=FRotator(0,30.f*A,0).Vector(),High(0,0,Half+25);
					FHitResult H;FCollisionQueryParams Q(NAME_None,false,C);
					if (!C->GetWorld()->SweepSingleByChannel(H,Stem+Side*260+High,Stem+High,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Wide,Half),Q)) Open++;
					else if (H.GetActor()==N&&FVector::Dist2D(H.Location,Stem)>Wide+N->TrunkRadius+70) Held++;
					FCollisionQueryParams Fine(NAME_None,true,C);
					if (FHitResult W;N->Mesh->LineTraceComponent(W,Stem+Side*260+FVector(0,0,150),Stem+FVector(0,0,150),Fine)&&FVector::Dist2D(W.ImpactPoint,Stem)>N->TrunkRadius+90) Leaves++;
				}
				Expect(!Open&&Held<=4&&Leaves<=4,FString::Printf(TEXT("%s: a walker comes up to the trunk (held off on %d of 12 sides, through it on %d), the axe's way is free of leaves (%d of 12 not)"),Kind,Held,Open,Leaves));
				N->Destroy();
			}
		// An old giant, and one who keeps the button down: the aim wanders a hand up and down, and it goes all the same.
		if (Case==4&&Try==0&&!bBegun)
		{
			AWWResourceNode* Old=nullptr;
			// The giants of the vale are part of the wood until somebody comes near: the nearest of them that is out of the way is fetched.
			FVector Giant=FVector::ZeroVector;double Least=1e12;
			for (const auto& Weak:Woods)
				if (const auto* Wood=Weak.Get();Wood&&Wood->GetStaticMesh())
					for (int32 I=0;I<Wood->GetInstanceCount();I++)
						if (FTransform Was;Wood->GetInstanceTransform(I,Was,true)&&Was.GetScale3D().X>6)
							if (const double Off=FVector::Dist2D(Was.GetLocation(),C->GetActorLocation());Off>7100&&Off<Least) {Least=Off;Giant=Was.GetLocation();}
			if (Least<1e12) Lend(Giant,60,1);
			for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
				if (A->Item=="Wood"&&!A->bSpent&&A->HitsRemaining()==A->Hits&&A->TrunkRadius*A->GetActorScale3D().X>60&&FVector::Dist2D(A->GetActorLocation(),C->GetActorLocation())>7000&&(!Old||A->Hits>Old->Hits)) Old=*A;
			if (Old)
			{
				const FVector Foot=Old->GetActorLocation();
				int32 Blows=0,Roots=0;
				for (;Blows<60&&!Old->bSpent;Blows++) Old->Hit(C->Inventory,EWWTool::Axe,Foot+FVector(300,0,0),FVector(Foot.X,Foot.Y,Bare(Foot)+130+FMath::Sin(Blows*2.4)*12)+FVector(Old->TrunkRadius*Old->GetActorScale3D().X*.95,0,0));
				for (UActorComponent* X:Old->GetComponents()) if (auto* Part=Cast<UStaticMeshComponent>(X);Part&&Part->GetStaticMesh()&&Part->GetStaticMesh()->GetName().StartsWith(TEXT("Roots_"))&&Part->GetStaticMesh()->GetName()<TEXT("Roots_3")) Roots=FMath::RoundToInt32(46.5*Part->GetComponentScale().Z);
				Expect(Old->bSpent&&Blows<=Old->Hits+1&&Roots<80,FString::Printf(TEXT("a giant %.0f cm in radius falls after %d blows of %d, its roots reach %d cm up the trunk"),Old->TrunkRadius*Old->GetActorScale3D().X,Blows,Old->Hits,Roots));
			}
			else UE_LOG(LogTemp,Display,TEXT("GENESIS BODY: no giant stands further than 70 m from here (the nearest %.0f m)"),Least/100);
		}
		if (!bBegun)
		{
			AWWResourceNode* Best=nullptr;
			for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
				if (A->Item=="Wood"&&!A->bSpent&&A->HitsRemaining()==A->Hits&&!Used.Contains(*A)&&FMath::IsWithin(A->TrunkRadius*A->GetActorScale3D().X,10.,60.)&&(!Best||FVector::DistSquared2D(A->GetActorLocation(),Origin)<FVector::DistSquared2D(Best->GetActorLocation(),Origin))) Best=*A;
			if (!Best) {Expect(false,TEXT("no tree to fell"));Next();return;}
			Tree=Best;Used.Add(Best);
			const FVector At=Best->GetActorLocation(),Side=FRotator(0,37.f*Used.Num(),0).Vector();
			const float R=Best->TrunkRadius*Best->GetActorScale3D().X;
			Best->RegrowSeconds=0;C->Health=100;
			int32 Blows=0;
			for (;Blows<60&&!Best->bSpent;Blows++) Best->Hit(C->Inventory,EWWTool::Axe,At+Side*150,FVector(At.X,At.Y,Bare(At)+105)+Side*R*.95);
			const FVector Lane=FRotator(0,Best->FallYaw,0).Vector();
			Put(At+Lane*Out,At);
			Told=FString::Printf(TEXT("fir %.0f cm in radius, %d blows from its side at %.0f, falls to %.0f, player %.0f cm out in the lane"),R,Blows,Side.Rotation().Yaw,Best->FallYaw,Out);
			Mark=C->GetActorLocation();Before=100;Low=100;Red=0;Toast.Reset();bBegun=true;Clock=0;
			return;
		}
		// The trunk may come down up to ten degrees beside the way that was picked for it: stand where it really comes.
		if (Clock<8) for (UActorComponent* X:Tree->GetComponents()) if (auto* Log=Cast<UCapsuleComponent>(X);Log&&Log->IsSimulatingPhysics()&&Log->GetUpVector().Z>.5f&&Log->GetUpVector().Z<.95f)
		{
			const FVector At=Tree->GetActorLocation();
			Put(At+Log->GetUpVector().GetSafeNormal2D()*Out,At,2);Mark=C->GetActorLocation();
		}
		Low=FMath::Min(Low,C->Health);Red=FMath::Max(Red,C->HurtShow);
		if (Clock<12) return;
		const float Moved=FVector::Dist2D(C->GetActorLocation(),Mark);
		if (const auto* Log=Tree.IsValid()?Tree->Fallen():nullptr)
		{
			const FVector Span=Log->GetUpVector()*Log->GetScaledCapsuleHalfHeight(),Tall(0,0,60),Me=C->GetActorLocation();
			FVector X,Y;FMath::SegmentDistToSegmentSafe(Log->GetComponentLocation()-Span,Log->GetComponentLocation()+Span,Me-Tall,Me+Tall,X,Y);
			Expect(FVector::Dist(X,Y)>Log->GetScaledCapsuleRadius()+15,FString::Printf(TEXT("he is not left inside the trunk that came down on him: %.0f cm from its middle, it is %.0f thick"),FVector::Dist(X,Y),Log->GetScaledCapsuleRadius()));
		}
		const bool bThick=Tree.IsValid()&&Tree->TrunkRadius*Tree->GetActorScale3D().X>25; // such a one hurts by its stump too
		UE_LOG(LogTemp,Display,TEXT("GENESIS BODY tree: %s. Health %.0f, red %.2f, moved %.0f cm, line \"%s\""),*Told,Low,Red,Moved,*Toast);
		bBegun=false;Clock=0;Try++;
		if (Case==4&&(Low<95||Try>=5)) {Expect(Low<95&&Red>.5f,TEXT("a tree that comes down on the player hurts"));Next();}
		else if (Case==5&&Try>=2) {Expect(Low>95||bThick,TEXT("by the stump a common tree only shoves"));Next();}
		return;
	}
	// 6: a stag that stands its ground. 7: nine metres down.
	if (Case==6)
	{
		static TWeakObjectPtr<AWWAnimal> Stag;
		if (!bBegun)
		{
			// One may come up against a trunk or a bank on its way and give up: the next one is asked then.
			int32 Skip=Try;
			Stag=nullptr;
			for (const auto& Weak:Beasts) if (auto* B=Weak.Get();B&&B->Bold()&&Skip--<=0) {Stag=B;break;}
			if (!Stag.IsValid()) {Expect(false,FString::Printf(TEXT("a bold stag warns, then hurts: none of the %d in the valley did"),Try));Next();return;}
			const FVector At=Stag->GetActorLocation();
			C->Health=100;Low=100;Red=0;Toast.Reset();Told.Reset();Put(At+Stag->GetActorForwardVector()*800,At);bBegun=true;Clock=0;return;
		}
		if (Told.IsEmpty()&&Clock>2) {Told=Toast.IsEmpty()?TEXT("-"):Toast;if (Stag.IsValid()) Put(Stag->GetActorLocation()+Stag->GetActorForwardVector()*380,Stag->GetActorLocation());}
		Low=FMath::Min(Low,C->Health);Red=FMath::Max(Red,C->HurtShow);
		if (Clock<9&&Low>99) return;
		if (Clock<9&&Red<.01f) return;
		UE_LOG(LogTemp,Display,TEXT("GENESIS BODY stag: warned \"%s\"; health %.0f, red %.2f, line \"%s\""),*Told,Low,Red,*Toast);
		if (Low>=95&&Try<3) {Try++;bBegun=false;Clock=0;return;}
		Expect(Low<95&&Red>.5f&&Told!=TEXT("-"),TEXT("a bold stag warns, then hurts"));Next();return;
	}
	if (Case==7)
	{
		if (!bBegun) {if (Clock<2) return;C->Health=100;Low=100;Red=0;Toast.Reset();Put(Origin,Origin+FVector(100,0,0),900);bBegun=true;Clock=0;return;}
		Low=FMath::Min(Low,C->Health);Red=FMath::Max(Red,C->HurtShow);
		if (Clock<4) return;
		UE_LOG(LogTemp,Display,TEXT("GENESIS BODY fall of 9 m: health %.0f, red %.2f, line \"%s\""),Low,Red,*Toast);
		Expect(Low<90&&Red>.5f&&!Toast.IsEmpty(),TEXT("a fall hurts and is explained"));
		Next();
	}
	// 8: a running belt with a bend in it takes along whoever stands on it, as fast as it runs, and up to the chest at its end.
	if (Case==8)
	{
		static int32 Had=0;static float Began=0;
		auto On=[&](FVector P,double& Beside)->double
		{
			const auto& V=Lines.Last();double Best=1e18,Far=0;
			for (int32 I=0;I+1<V.Path.Num();I++) {const FVector Q=FMath::ClosestPointOnSegment(P,V.Path[I],V.Path[I+1]);if (const double D=FVector::DistSquared(P,Q);D<Best) {Best=D;Far=V.Along[I]+FVector::Dist(V.Path[I],Q);}}
			Beside=FMath::Sqrt(Best);return Far;
		};
		if (!bBegun)
		{
			if (Clock<1) return;
			Had=S->Units.Num();
			FVector At=Origin+FVector(900,-1500,0);
			double Top=-1e9;
			for (int32 X=-1;X<=11;X+=3) for (int32 Y=-1;Y<=11;Y+=3) Top=FMath::Max(Top,Land(At+FVector(X*100,Y*100,0)).Z);
			At.Z=Top+60;
			AddUnit("Chest",At,0);AddUnit("Chest",At+FVector(1000,1000,0),90);
			AddLink(S->Units[Had].Id,S->Units[Had+1].Id,"Belt");
			const auto& V=Lines.Last();
			int32 I=0;while (I+1<V.Path.Num()&&V.Along[I]<120) I++;
			Began=V.Along[I];Low=0;Red=0;
			C->GetCharacterMovement()->StopMovementImmediately();
			C->SetActorLocation(V.Path[I]+FVector(0,0,Half+3),false,nullptr,ETeleportType::TeleportPhysics);
			bBegun=true;Clock=0;return;
		}
		double Beside=0;
		const double Far=On(C->GetActorLocation()-FVector(0,0,Half),Beside);
		if (Clock<4) {Low=FMath::Max(Low,float(Beside));Red=FMath::Max(Red,float(C->GetVelocity().Size2D()));Close=float(Far);Over=Clock;return;}
		if (Clock<9) return;
		Expect(FMath::Abs((Close-Began)/Over-220)<25&&Low<25,FString::Printf(TEXT("a belt carries who stands on it: %.0f cm in %.1f s round a bend, never more than %.0f cm off its middle, own speed %.0f"),Close-Began,Over,Low,Red));
		Expect(Beside<60&&Lines.Last().Along.Last()-Far<160&&C->GetCharacterMovement()->IsMovingOnGround(),FString::Printf(TEXT("and leaves them standing at its end: %.0f cm before it, %.0f cm beside"),Lines.Last().Along.Last()-Far,Beside));
		while (S->Units.Num()>Had) {Unit=S->Units.Num()-1;Remove();}
		Unit=-1;Put(Origin,Origin+FVector(100,0,0));
		Next();return;
	}
	// 9: three wolves at night. Without a light they bite, a lantern stops it, and the death of one sends the others off.
	if (Case==9)
	{
		static float Was=0;static bool Lamp=false;static TArray<TWeakObjectPtr<AWWAnimal>> Pack;
		if (!bBegun)
		{
			if (C->GetWorld()->GetTimeSeconds()<8) return;
			Was=S->Time;S->Time=FMath::FloorToFloat(S->Time/4320)*4320+2700;Lamp=C->Inventory->CountOf("Lantern")>0;
			if (bLantern) Lantern();
			FVector At=Land(Origin+FVector(11000,0,0));
			for (int32 A=0;A<24&&(At.Z<-1000000||InWater(At));A++) At=Land(Origin+FRotator(0,15.f*A,0).Vector()*11000);
			Put(At,Origin);C->Health=100;Low=100;Toast.Reset();Told.Reset();Pack.Reset();Try=0;Clock=0;bBegun=true;
			for (int32 I=0;I<3;I++) Pack.Add(Breed(EWWAnimal::Wolf,Land(At+FRotator(0,120.f*I,0).Vector()*1500),120.f*I));
			return;
		}
		if (Told.IsEmpty()&&!Toast.IsEmpty()) Told=Toast;
		Low=FMath::Min(Low,C->Health);
		auto Near=[&]{double D=1e9;for (const auto& W:Pack) if (W.IsValid()&&!W->bDead) D=FMath::Min(D,FVector::Dist2D(W->GetActorLocation(),C->GetActorLocation()));return D;};
		if (Try==0&&(Low<95||Clock>45))
		{
			UE_LOG(LogTemp,Display,TEXT("GENESIS BODY wolves: first bite after %.0f s, health %.0f, line \"%s\", then \"%s\", nearest %.0f cm"),Clock,Low,*Told,*Toast,Near());
			Expect(Low<95&&!Told.IsEmpty(),TEXT("wolves warn, then bite who walks at night without a light"));
			if (!Lamp) C->Inventory->Add("Lantern",1);
			if (!bLantern) Lantern();
			C->Health=100;Try=1;Clock=0;return;
		}
		if (Try==1)
		{
			if (Clock<6) {Low=100;C->Health=100;return;} // one may be on its way already
			if (Clock<26) return;
			UE_LOG(LogTemp,Display,TEXT("GENESIS BODY wolves: twenty seconds with a lantern, health %.0f, nearest %.0f cm"),Low,Near());
			Expect(Low>99&&Near()>600,TEXT("a lantern keeps them off"));
			if (auto* W=Pack[0].Get()) {const FVector Mid=W->GetActorLocation()+FVector(0,0,W->Middle());for (int32 I=0;I<4&&!W->bDead;I++) Prey(Mid+FVector(90,0,80),FVector(-90,0,-80).GetSafeNormal(),185);Expect(W->bDead,TEXT("three blows end a wolf"));}
			Lantern();Try=2;Clock=0;return;
		}
		if (Try==2&&Clock>14)
		{
			UE_LOG(LogTemp,Display,TEXT("GENESIS BODY wolves: one dead, the nearest of the others %.0f cm away"),Near());
			Expect(Near()>1200,TEXT("the pack leaves when one is lost"));
			for (const auto& W:Pack) if (W.IsValid()) W->Destroy();
			if (!Lamp) C->Inventory->Add("Lantern",-1);
			S->Time=Was;C->Health=100;Next();
		}
		return;
	}
	// 8: for the ear (-wwlisten): a tree seven metres ahead goes over to the right.
	if (Case==8)
	{
		if (bBegun) {if (Clock>14) Next();return;}
		if (C->GetWorld()->GetTimeSeconds()<12) return;
		// -gxbodytree=N: not the nearest that fits but the one after N others, when the first hangs in a neighbour.
		int32 Skip=0;FParse::Value(FCommandLine::Get(),TEXT("gxbodytree="),Skip);
		TArray<AWWResourceNode*> Fit;
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) if (A->Item=="Wood"&&!A->bSpent&&FMath::IsWithin(A->TrunkRadius*A->GetActorScale3D().X,12.,60.)) Fit.Add(*A);
		Fit.Sort([&](const AWWResourceNode& A,const AWWResourceNode& B){return FVector::DistSquared2D(A.GetActorLocation(),Origin)<FVector::DistSquared2D(B.GetActorLocation(),Origin);});
		AWWResourceNode* Best=Fit.IsValidIndex(Skip)?Fit[Skip]:nullptr;
		bBegun=true;Clock=0;
		if (!Best) {Expect(false,TEXT("no tree to fell"));return;}
		const FVector At=Best->GetActorLocation(),Side=FVector(0,1,0); // the player looks along +X: +Y is the right
		Put(At-FVector(700,0,0),At);Best->RegrowSeconds=0;
		for (int32 I=0;I<60&&!Best->bSpent;I++) Best->Hit(C->Inventory,EWWTool::Axe,At+Side*150,FVector(At.X,At.Y,Bare(At)+105)+Side*Best->TrunkRadius*Best->GetActorScale3D().X*.95);
		UE_LOG(LogTemp,Display,TEXT("GENESIS BODY heard: felled at %.1f s, goes to %.0f, the right is 90"),C->GetWorld()->GetTimeSeconds(),Best->FallYaw);
	}
#endif
}
