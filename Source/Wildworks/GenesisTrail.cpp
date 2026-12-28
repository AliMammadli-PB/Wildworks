// What of the story of 23:16 stands on the island, and its steps from the first whole sentence to the way under the lighthouse (GenesisSignal.h).
//
// S.whole: the first night was held. S.dream: the dream inside the dream. S.beds: the seven beds and the tape. S.antenna, S.vest, S.trail: the antenna, his vest
// on a tree, her canopy and the tracks. S.cold, S.auto: a night's words, and the radio has lived through a cut by itself. S.ship, S.tea: the ship. S.reader,
// S.tape: the reader and the seventh tape. S.fire1, S.filter, S.breath: the well. S.rec, S.two: two recordings. S.genesis, S.reserve, S.lastfire: the great
// machine, four kWh, the last fire. S.tower: he has been inside. S.stayed, S.end: the two ways it ends. Every step looks at what is there, so a world from
// before this story goes through it in the same order.
#include "GenesisSignal.h"
#include "GenesisScene.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "Algo/AnyOf.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))
void WWPuff(AActor* Owner,FVector At,FLinearColor Color,float Size,int32 Count,float Rise); // WWResourceNode.cpp
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix,int32 Count); // WWCharacter.cpp

namespace WWTrail
{
	enum : int32 {Door=50,Beds,Vest,Canopy,Ship,Reader,Gate,Shore};
	struct FSpot {int32 What;const TCHAR *Name,*Needs,*Done;double Reach,Rise;}; // what has to have happened, and what ends it; how near, and how high over its foot he looks
	const FSpot All[]={
		{Door,TEXT("Door"),TEXT("S.crank"),TEXT("S.lastfire"),330,120},
		{Beds,TEXT("Tape"),TEXT("S.whole"),TEXT("S.beds"),300,20},
		{Vest,TEXT("Vest"),TEXT("S.antenna"),TEXT("S.vest"),330,-30},
		{Canopy,TEXT("Canopy"),TEXT("S.vest"),TEXT("S.trail"),520,30},
		{Ship,TEXT("Ship"),TEXT("S.trail"),TEXT("S.ship"),330,85},
		{Reader,TEXT("Reader"),TEXT("S.tea"),TEXT("S.reader"),300,30},
		{Gate,TEXT("Gate"),TEXT("S.lastfire"),TEXT("S.tower"),560,90},
		{Shore,TEXT("Shore"),TEXT("S.stayed"),TEXT("S.end"),420,60}};
	// The fire of the well: narrow where it comes out, a man's height wide over that, torn at the top. In the measure of the flame's model, 46 cm tall.
	struct FTongue {FVector At;float Wide,Tall,Strong;};
	const TArray<FTongue>& Tongues()
	{
		static const TArray<FTongue> Made=[]
		{
			struct FRow {int32 Many;float Up,Round,Wide,Tall,Strong;};
			TArray<FTongue> All1;
			for (const FRow& R:{FRow{3,0,8,1.3f,4.6f,.3f},FRow{5,52,28,1.8f,3.6f,.2f},FRow{6,132,54,2.f,3.8f,.16f},FRow{5,227,50,1.7f,3.6f,.14f},FRow{4,322,34,1.2f,3.f,.12f}})
				for (int32 I=0;I<R.Many;I++)
				{
					const int32 N=All1.Num();
					const float Turn=N*2.399963f,Out=R.Round*FMath::Sqrt((I+.5f)/R.Many);
					All1.Add({FVector(Out*FMath::Cos(Turn),Out*FMath::Sin(Turn),R.Up+18*FMath::Sin(Turn*3)),R.Wide*(.85f+.075f*((I*7)%5)),R.Tall*(.8f+.067f*((I*3)%7)),R.Strong});
				}
			return All1;
		}();
		return Made;
	}
}

// ---- what stands there
void FGXSignal::Lay()
{
	bLaid=true;
	auto* Isle=AWWIsland::Of(C);
	if (!Isle) return;
	auto Place=[&](const TCHAR* Kind){const int32 N=Isle->PlaceKind.IndexOfByKey(FName(Kind));return N==INDEX_NONE?FVector::ZeroVector:Home.Land(Isle->PlaceAt[N]);};
	auto Good=[&](const FVector& P,double Room)
	{
		if (P.Z<-1000000||Home.InWater(P)) return false;
		for (const auto& U:S->Units) if (FVector::DistSquared2D(U.Pos,P)<FMath::Square(Room+260)) return false;
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) if (!A->bSpent&&FVector::DistSquared2D(A->GetActorLocation(),P)<FMath::Square(Room)) return false;
		return true;
	};
	// The nearest free ground round a point, from so far out.
	auto Free=[&](const FVector& About,double Out,double Room,double Stride=120)
	{
		for (double Far=Out;Far<Out+2400;Far+=Stride) for (int32 I=0;I<12;I++)
		{
			const FVector P=Home.Land(About+FRotator(0,30*I+Far*.3,0).Vector()*Far);
			if (FMath::Abs(P.Z-About.Z)<260&&Good(P,Room)) return P;
		}
		return Home.Land(About);
	};
	auto Mesh=[&](const TCHAR* Path){return LoadObject<UStaticMesh>(nullptr,Path,nullptr,LOAD_NoWarn|LOAD_Quiet);};
	auto Found=[&](const TCHAR* Name){return Mesh(*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),Name,Name,Name));};
	auto Put=[&](const TCHAR* Name,UStaticMesh* Its,const FVector& P,float Yaw,bool bSolid)
	{
		auto* A=Home.Spawn("Cube",P,Yaw,bSolid);
		if (Its) A->GetStaticMeshComponent()->SetStaticMesh(Its);else {A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);}
		A->GetStaticMeshComponent()->SetCastShadow(true);
		A->Tags.Add("GenesisThing");
		Props.Add(FName(Name),A);
		return A;
	};
	const FVector Start=Place(TEXT("Start")),Rock=Place(TEXT("LampRock"));

	// The parachutes of the story before this one are not there.
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
		if (const UStaticMesh* M=A->GetStaticMeshComponent()->GetStaticMesh();M&&(M->GetName()==TEXT("CanopySnow")||M->GetName()==TEXT("CanopyHeath"))&&!A->ActorHasTag("GenesisThing")) {A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);}
	for (FName& K:Isle->PlaceKind) if (K=="ChuteBlue"||K=="ChuteOrange") K=NAME_None;

	// The old box on the shore, a few steps from where he came down.
	if (!Stands("OldBox")&&!Start.IsZero()&&!Has(TEXT("S.tower")))
	{
		const FVector P=Free(Start,720,170);
		Home.AddUnit("OldBox",P,float((Start-P).Rotation().Yaw));
	}
	// The seven beds under the old firs, and the tape at the last of them.
	if (const FVector Mid=Place(TEXT("FirRing"));!Mid.IsZero())
	{
		UStaticMesh* const Frames[]={Found(TEXT("OldBedA")),Found(TEXT("OldBedB")),Found(TEXT("OldBedC"))};
		// What is left of a wall; the same mark is scratched into it seven times. The beds stand before it as the designer laid them out: right of its middle, out from its face, which model, which way.
		const FVector Face=Mid-FVector(0,300,0);
		if (auto* Wall=Found(TEXT("ScratchWall")))
		{
			const FVector P=Home.Land(Face-FVector(0,14,0))-FVector(0,0,6);
			Put(TEXT("Wall"),Wall,P,90,true);
			Put(TEXT("Rubble"),Found(TEXT("WallRubble")),P+FVector(0,0,5),90,false);
		}
		struct FBed {double Right,Out;int32 Which;float Yaw;};
		const FBed Beds1[]={{-172,235,0,-7},{178,282,1,174},{-188,384,2,9},{160,428,0,191},{-158,534,1,-18},{192,576,2,162},{97,108,0,-2}};
		for (int32 I=0;I<int32(UE_ARRAY_COUNT(Beds1));I++)
		{
			const FVector P=Home.Land(Face+FVector(Beds1[I].Right,Beds1[I].Out,0));
			auto* Frame=Frames[Beds1[I].Which];
			Put(*FString::Printf(TEXT("Bed%d"),I),Frame?Frame:Home.Model("Bed"),P,Beds1[I].Yaw,true);
			if (I<6) continue;
			// Under the seventh, by the wall, lies the tape.
			const FVector Lies1=Home.Land(P+FVector(45,64,0));
			Spots.Add("Tape",Lies1);Put(TEXT("Tape"),Found(TEXT("TapeBox")),Lies1,24,false);
		}
	}
	// The shore that looks to the lighthouse: from the rock towards the vale, over the water to the first dry land. The canopy lies there; the vest hangs on a tree on the way.
	if (!Rock.IsZero()&&!Start.IsZero())
	{
		const FVector Way=(Start-Rock).GetSafeNormal2D();
		const double Whole=FVector::Dist2D(Start,Rock);
		// A cloth of seven metres needs ground of one slope, and lies along it. Straight on the shore is all cliffs, and there it hung at thirty degrees: so it is looked for a little to both sides too, and the evenest place is taken.
		FVector Lies=Start,Up1=FVector::UpVector;
		double Least=1e18;
		const FVector Gear=FRotator(0,Way.Rotation().Yaw+35,0).Vector(); // its harness lies three metres before it, on this side
		for (const double Turn:{0.,-3.,3.,-6.,6.,-9.,9.,-12.,12.})
		{
			if (Least<12) break;
			const FVector Toward=Way.RotateAngleAxis(Turn,FVector::UpVector);
			FVector Beach=FVector::ZeroVector;
			bool bSea=false;
			for (double Far=2500;Far<FMath::Min(Whole,90000.);Far+=500)
			{
				const FVector P=Home.Land(Rock+Toward*Far);
				const bool bWet=P.Z<-1000000||Home.InWater(P);
				if (bWet) bSea=bSea||Far>6000;
				else if (bSea&&Far>30000&&!Home.InWater(Home.Land(Rock+Toward*(Far+900)))) {Beach=Home.Land(Rock+Toward*(Far+700));break;} // nearer than that it is one of the rocks round the light
			}
			if (Beach.IsZero()) continue;
			for (double Far=0;Far<3400&&Least>12;Far+=200) for (int32 I=0;I<12;I++)
			{
				const FVector Here=Home.Land(Beach+FRotator(0,30*I+Far*.3,0).Vector()*Far);
				if (FMath::Abs(Here.Z-Beach.Z)>260||!Good(Here,330)) continue;
				auto Side1=[&](double Turn1,double Out){return Home.Land(Here+FRotator(0,Turn1,0).Vector()*Out);};
				FVector Way1=((Side1(0,280)-Side1(180,280))^(Side1(90,280)-Side1(270,280))).GetSafeNormal();
				if (Way1.Z<0) Way1*=-1;
				double Rough=(1-Way1.Z)*300;
				for (int32 J=0;J<8;J++) Rough=FMath::Max(Rough,FMath::Abs((Side1(45*J,J%2?280:150)-Here)|Way1));
				const FVector Straps=Home.Land(Here+Gear*300);
				Rough=FMath::Max(Rough,1.5*FMath::Abs((Straps-Here)|Way1)); // that lies flat: there the ground counts most
				if (Rough<Least&&!Home.InWater(Straps)) {Least=Rough;Lies=Here;Up1=Way1;}
			}
		}
		UStaticMesh* Cloth=Found(TEXT("Canopy"));
		const FVector Harness=Home.Land(Lies+Gear*(Cloth?290:0));
		Spots.Add("Canopy",Harness);
		if (Cloth) Lies.Z+=FMath::Clamp((Harness-Lies)|Up1,-15.,15.)+2; // the straps on the ground, not in it
		if (!Cloth) Cloth=Mesh(TEXT("/Game/Genesis/Found/CanopyHeath/StaticMeshes/CanopyHeath.CanopyHeath"));
		auto* Sheet=Put(TEXT("Canopy"),Cloth,Lies,0,false);
		Sheet->SetActorRotation(FRotationMatrix::MakeFromZX(Up1,Gear).Rotator());
		Home.CanopyBox=Sheet->GetComponentsBoundingBox(true);
		Home.Tidy("Canopy",Sheet);
		Isle->Mow(Home.CanopyBox.ExpandBy(FVector(60,60,60)),true); // and the young firs
		UE_LOG(LogTemp,Display,TEXT("WW 2316: the canopy lies at %s, the ground under it is even to %.0f cm"),*Lies.ToCompactString(),Least);
		// Among the firs and the oaks, on dry ground: what grows in the fen on the way leans, and stands in water.
		auto Woody=[&](const FVector& P)
		{
			for (int32 I=0;I<8;I++) if (const auto Kind=Isle->Biome(P+FRotator(0,45*I,0).Vector()*1400);Kind!=EWWBiome::OldWood&&Kind!=EWWBiome::Vale) return false;
			for (int32 I=0;I<8;I++) if (Home.InWater(Home.Land(P+FRotator(0,45*I,0).Vector()*700))) return false;
			return !Home.InWater(Home.Land(P));
		};
		const FVector Mid=FMath::Lerp(Start,Lies,.45);
		FVector Half=Home.Land(Mid);
		bool bWood=Woody(Mid);
		for (double Far=500;Far<20000&&!bWood;Far+=500) for (int32 I=0;I<16&&!bWood;I++)
			if (const FVector P=Mid+FRotator(0,22.5*I,0).Vector()*Far;Woody(P)) {Half=Home.Land(P);bWood=true;}
		if (!bWood) UE_LOG(LogTemp,Display,TEXT("WW 2316: no dry wood for the jacket within 200 m of %s"),*Half.ToCompactString());
		VestAt=Half;bVestFell=false;bVestWide=false;VestTree=nullptr;VestTrunk=FVector::ZeroVector;
		Spots.Add("Vest",Half+FVector(0,0,8));
		Put(TEXT("Vest"),Found(TEXT("Vest")),Half+FVector(0,0,8),0,false)->SetActorRotation(FRotator(90,0,0)); // on the ground, until there are trees round it to hang on
	}
	// The ship: the table stands on the sand under its side, where it can be walked round.
	if (const FVector Wreck=Place(TEXT("Wreck"));!Wreck.IsZero())
	{
		const FVector P=Free(Home.Land(Home.bShip?Home.ShipAt.TransformPosition(FVector(-300,-900,0)):Wreck+FVector(-141,-1084,0)),0,150);
		Spots.Add("Ship",P);
		auto* Set=Found(TEXT("ShipTable"));
		Put(TEXT("Ship"),Set?Set:Home.Model("Bench"),P,float((P-Wreck).Rotation().Yaw),true);
	}
	if (const int32 N=Isle->PlaceKind.IndexOfByKey(FName("FilterHouse"));N!=INDEX_NONE)
	{
		const FVector P=Home.FilterAt.TransformPosition(FVector(60,-70,2));
		Spots.Add("Reader",P);
		auto* Its=Found(TEXT("Reader"));
		Put(TEXT("Reader"),Its?Its:Home.Model("Receiver"),P,float(Home.FilterAt.Rotator().Yaw),false);
	}
	// The way in under the water: the rock is thirty metres high and three hundred across, so it is looked for from there on out: two to seven metres down, where the ground behind it rises steepest.
	if (Home.bTower)
	{
		const FVector Foot=Home.TowerAt.GetLocation();
		Spots.Add("Door",Home.TowerAt.TransformPosition(FVector(360,0,15)));
		// To the right of the door an old drawing hangs on the wall: the rock, the bolt, the way in under the water. The wall is round and leans in as it goes up.
		if (auto* Sheet=Found(TEXT("Diagram")))
		{
			const FVector Out1=FRotator(0,24.2,0).Vector();
			Put(TEXT("Diagram"),Sheet,Home.TowerAt.TransformPosition(Out1*314+FVector(0,0,120)),0,false)->SetActorRotation(Home.TowerAt.GetRotation()*FRotator(6.5,24.2,0).Quaternion());
		}
		FVector Best=FVector::ZeroVector;
		double Steep=-1;
		for (int32 I=0;I<48;I++)
		{
			const FVector Way=FRotator(0,7.5*I,0).Vector();
			for (double Far=9000;Far<34000;Far+=300)
			{
				const FVector P=Home.Land(Foot+Way*Far);
				const double Deep=P.Z<-1000000?0:Isle->Depth(P);
				if (Deep<230||Deep>720) continue;
				const double Rise=Home.Land(P-Way*700).Z-P.Z-Far*.004; // of two alike the nearer one
				if (Rise>Steep) {Steep=Rise;Best=P;}
			}
		}
		const bool bGate=Steep>0;
		if (const FVector P=Best;bGate)
		{
			Spots.Add("Gate",P);
			auto* Grate=Mesh(TEXT("/Game/Genesis/Found/GX_MineGateDoor/StaticMeshes/GX_MineGateDoor.GX_MineGateDoor"));
			Put(TEXT("Gate"),Grate?Grate:Home.Model("Door"),P-FVector(0,0,25),float((P-Foot).Rotation().Yaw),false);
			Put(TEXT("Plank"),Home.Model("Plank"),P+(P-Foot).GetSafeNormal2D()*55+FVector(0,0,60),float((P-Foot).Rotation().Yaw+70),false)->SetActorScale3D(FVector(1.7));
			auto* Dim=NewObject<UPointLightComponent>(Props[FName("Gate")].Get());
			Dim->SetMobility(EComponentMobility::Movable);Dim->SetupAttachment(Props[FName("Gate")]->GetRootComponent());Dim->SetRelativeLocation(FVector(90,0,120));
			Dim->SetIntensityUnits(ELightUnits::Candelas);Dim->SetIntensity(9);Dim->SetAttenuationRadius(900);Dim->SetLightColor(FLinearColor(.45f,1,.6f));Dim->SetCastShadows(false);Dim->SetVisibility(false);
			Dim->RegisterComponent();
		}
		// The shore of the last choice, a fire and a boat with the burning lighthouse across the water. The rock has no dry sand at all, and he came to himself in the sea before a
		// cliff (T181): it is the bay in the west of the island, the sand nearest to the lighthouse that sees it (measured on Art/island/out/height.r16, 13 m from the water).
		{
			const double Sea=Isle->SeaLevel; // the still water, not the wave of this moment: the shore moved by five metres from one start to the next
			FVector Sand=FVector::ZeroVector;
			// Nothing of his own and no tree there; a campfire may be the story's own, from the last time the game was loaded.
			auto Bare=[&](const FVector& At1,double Room)
			{
				for (const auto& U:S->Units) if (U.Kind!="Campfire"&&FVector::DistSquared2D(U.Pos,At1)<FMath::Square(Room+260)) return false;
				for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) if (!A->bSpent&&FVector::DistSquared2D(A->GetActorLocation(),At1)<FMath::Square(Room)) return false;
				return true;
			};
			for (int32 Pass=0;Pass<2&&Sand.IsZero();Pass++) for (int32 I=0;I<13&&Sand.IsZero();I++)
			{
				const double Y=64400+(I%2?1:-1)*((I+1)/2)*400;
				for (double X=-99600;X<-95600;X+=100)
				{
					const FVector P=Home.Land(FVector(X,Y,0));
					if (P.Z<Sea+165) continue;
					if (P.Z<Sea+260&&(Pass||(Bare(P,420)&&Bare(P+FVector(-1000,300,0),280)))) Sand=P;
					break;
				}
			}
			if (Sand.IsZero()) {Sand=Home.Land(Home.TowerAt.TransformPosition(FVector(900,0,60)));UE_LOG(LogTemp,Error,TEXT("GENESIS STORY FAIL: no sand for the last shore"));}
			Spots.Add("Shore",Sand);
			// Whoever looks over the fire at the lighthouse has the stump on his left and the boat on his right.
			const FVector To=(Home.TowerAt.GetLocation()-Sand).GetSafeNormal2D(),Seat=Home.Land(Sand+FVector(To.Y,-To.X,0)*150);
			if (auto* Sits=Found(TEXT("SeatStump"))) Home.Tidy("ShoreStump",Put(TEXT("ShoreStump"),Sits,Seat,float((Sand-Seat).Rotation().Yaw-90),true));
			// The boat lies with its stern in the water, as steep as the sand is there.
			FVector Keel=Sand;
			for (double Far=300;Far<2600;Far+=50) {Keel=Home.Land(Sand+FVector(-Far,300,0));if (Keel.Z<Sea+22) break;}
			const FVector Bow1=Home.Land(Keel+FVector(190,0,0)),Tail=Home.Land(Keel-FVector(190,0,0));
			auto* Boat1=Put(TEXT("ShoreBoat"),Home.Model("Rowboat"),FVector(Keel.X,Keel.Y,(Bow1.Z+FMath::Max(Tail.Z,Sea-22))/2+18),0,true);
			Boat1->SetActorRotation(FRotator(FMath::RadiansToDegrees(FMath::Atan2(Bow1.Z-FMath::Max(Tail.Z,Sea-22),380.)),0,4));
			Home.Tidy("ShoreBoat",Boat1);
			UE_LOG(LogTemp,Display,TEXT("WW 2316: the last shore at %s, %.0f cm over the sea, its boat at %s"),*Sand.ToCompactString(),Sand.Z-Sea,*Keel.ToCompactString());
		}
		if (!bGate) UE_LOG(LogTemp,Error,TEXT("GENESIS STORY FAIL: no water to dive in round the lighthouse"));
	}
	for (const auto& One:WWTrail::All) if (!Spots.Contains(FName(One.Name))) UE_LOG(LogTemp,Error,TEXT("GENESIS STORY FAIL: no place for %s"),One.Name);
	for (const auto& One:Spots) UE_LOG(LogTemp,Display,TEXT("GENESIS story place %s at %s, %.0f m from where he landed"),*One.Key.ToString(),*One.Value.ToCompactString(),FVector::Dist2D(One.Value,Start)/100);
	Shape1();
	// b24 left him in the water before the rock of the lighthouse, seven hundred metres from the shore he should have come to (392).
	if (Has(TEXT("S.stayed"))&&!Home.Aboard&&FVector::DistSquared2D(C->GetActorLocation(),FVector(-144000,123200,0))<3000.*3000) Ashore();
	Home.Sort();
}
FString FGXSignal::Places() const
{
	FString All;
	for (const auto& One:Props) if (const auto* A=One.Value.Get())
	{
		const auto* M=A->GetStaticMeshComponent();
		const FBox Box=M->Bounds.GetBox();
		double Low=1e18,High=-1e18;
		for (int32 I=0;I<9;I++)
		{
			const FVector Below=Home.Land(FVector(FMath::Lerp(Box.Min.X,Box.Max.X,.15+.35*(I%3)),FMath::Lerp(Box.Min.Y,Box.Max.Y,.15+.35*(I/3)),Box.Max.Z));
			Low=FMath::Min(Low,Below.Z);High=FMath::Max(High,Below.Z);
		}
		const FVector Size=Box.GetSize();
		All+=FString::Printf(TEXT(" | %s %s%s %.0fx%.0fx%.0f cm, its foot %.0f to %.0f cm over the ground, %.0f m away%s"),*One.Key.ToString(),M->GetStaticMesh()?*M->GetStaticMesh()->GetName():TEXT("NO MESH"),A->IsHidden()||!M->IsVisible()?TEXT(" (not seen)"):TEXT(""),
			Size.X,Size.Y,Size.Z,Box.Min.Z-High,Box.Min.Z-Low,FVector::Dist2D(Box.GetCenter(),C->GetActorLocation())/100,Home.InWater(Box.GetCenter())?TEXT(", under water"):TEXT(""));
	}
	return All;
}
// Rauf's jacket hangs on the straight tree nearest to its place. The wide wood is only made of trees one can touch while he is near: so when he comes all of
// those round the place are made so first, and the one that is chosen stays the one, also when it has been a picture again in between.
void FGXSignal::HangVest()
{
	auto* Jacket=Props.FindRef("Vest").Get();
	if (!Jacket||bVestFell||VestAt.IsZero()) return;
	auto Unpeg=[&]{if (auto* Peg=Props.FindRef("Peg").Get()) Peg->Destroy();Props.Remove("Peg");};
	if (Has(TEXT("S.vest"))) {Unpeg();VestAt=FVector::ZeroVector;return;}
	if (VestTree.IsValid())
	{
		if (!VestTree->bSpent) return;
		// He has felled it: then it lies on the ground, on its back.
		const FVector Lies=Home.Land(Jacket->GetActorLocation())+FVector(0,0,8);
		Jacket->SetActorLocationAndRotation(Lies,FRotator(90,Jacket->GetActorRotation().Yaw,0));
		Spots.Add("Vest",Lies);bVestFell=true;
		Unpeg();
		return;
	}
	const double Now=FPlatformTime::Seconds(),Round1=bVestWide?2400:1400;
	if (Now<VestLook||FVector::DistSquared2D(C->GetActorLocation(),VestAt)>FMath::Square(6900-Round1)) return; // from 70 m on they are given back
	VestLook=Now+.25;
	if (VestTrunk.IsZero()&&Home.Lend(VestAt,Round1,2)>0) return;
	TArray<AWWResourceNode*> Trees;
	for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
	{
		if (A->RequiredTool!=EWWTool::Axe) continue;
		if (!VestTrunk.IsZero()) {if (FVector::DistSquared2D(A->GetActorLocation(),VestTrunk)<50*50) {VestTree=*A;return;}}
		else if (!A->bSpent&&A->TrunkRadius*A->GetActorScale3D().X>12&&FVector::DistSquared2D(A->GetActorLocation(),VestAt)<Round1*Round1) Trees.Add(*A);
	}
	auto* Isle=AWWIsland::Of(C);
	if (!VestTrunk.IsZero()||!Isle) return;
	Trees.Sort([this](const AWWResourceNode& A,const AWWResourceNode& B){return FVector::DistSquared2D(A.GetActorLocation(),VestAt)<FVector::DistSquared2D(B.GetActorLocation(),VestAt);});
	const int32 At=Isle->PlaceKind.IndexOfByKey(FName("Start"));
	const FVector Start=At==INDEX_NONE?FVector::ZeroVector:Home.Land(Isle->PlaceAt[At]);
	FVector Hangs,Side;
	AWWResourceNode* Tree=nullptr;
	for (auto* One:Trees)
	{
		// To the side he comes from if it can be, over dry ground he can stand on.
		const FVector Foot=One->Trunk->GetComponentLocation(),Way=(Start-Foot).GetSafeNormal2D();
		TArray<FVector> Nails;
		for (const double Turn:{0.,40.,-40.,80.,-80.,120.,-120.,180.})
		{
			const FVector Out=Way.RotateAngleAxis(Turn,FVector::UpVector),Bed1=Home.Land(Foot+Out*70);
			if (!Home.InWater(Bed1)&&!Home.InWater(Home.Land(Foot+Out*180))) Nails.Add(FVector(Foot.X,Foot.Y,Bed1.Z+168)+Out*170);
		}
		const int32 Which=One->Plumb(Nails,Hangs);
		if (Which==INDEX_NONE) continue;
		Tree=One;Side=(Nails[Which]-Foot).GetSafeNormal2D();
		break;
	}
	if (!Tree)
	{
		UE_LOG(LogTemp,Display,TEXT("WW 2316: none of %d trees within %.0f m holds the jacket"),Trees.Num(),Round1/100);
		bVestWide=true;VestLook=Now+5;
		return;
	}
	VestTree=Tree;VestTrunk=Tree->GetActorLocation();
	Hangs+=Side*7; // by its loop, on a peg in the bark
	const float Yaw=float(Side.Rotation().Yaw);
	Jacket->SetActorLocationAndRotation(Hangs,FRotator(0,Yaw,0));
	Spots.Add("Vest",Hangs);
	auto* Peg=Props.FindRef("Peg").Get();
	if (!Peg)
	{
		Peg=Home.Spawn("Cube",Hangs,Yaw,false);
		Peg->SetActorScale3D(FVector(.13,.012,.012));Peg->Tags.Add("GenesisThing");Props.Add("Peg",Peg);
		Home.Color(Peg->GetStaticMeshComponent(),FLinearColor(.05f,.035f,.025f));
	}
	Peg->SetActorLocationAndRotation(Hangs-FVector(0,0,1.5)-Side*3,FRotator(0,Yaw,0));
	UE_LOG(LogTemp,Display,TEXT("WW 2316: the jacket hangs at %s on %s, %.0f cm from its middle, %.0f m from its place"),*Hangs.ToCompactString(),Tree->Mesh->GetStaticMesh()?*Tree->Mesh->GetStaticMesh()->GetName():TEXT("?"),FVector::Dist2D(Hangs,Tree->Trunk->GetComponentLocation()),FVector::Dist2D(Hangs,VestAt)/100);
}

// What is there as far as the story is: a thing that was taken is gone.
void FGXSignal::Shape1()
{
	auto Show=[&](const TCHAR* Name,bool bThere)
	{
		if (auto* A=Props.FindRef(FName(Name)).Get();A&&A->GetStaticMeshComponent()->IsVisible()!=bThere) A->GetStaticMeshComponent()->SetVisibility(bThere,true);
	};
	Show(TEXT("Tape"),!Has(TEXT("S.beds")));
	Show(TEXT("Vest"),!Has(TEXT("S.vest")));
	HangVest();
	Show(TEXT("Reader"),!Has(TEXT("S.reader")));
	// From the night of the tape on, the bed he built himself has the plate of the old ones on the rail at its foot. Nobody put it there, and nobody says a word of it.
	const auto* Bed=Has(TEXT("S.tape"))?S->Units.FindByPredicate([&](const FGXUnit& U){return U.Id==S->HomeBed&&U.Kind=="Bed";}):nullptr;
	const FVector Foot=Bed?FTransform(FRotator(0,Bed->Yaw,0),Bed->Pos).TransformPosition(FVector(102.1,0,24.2)):FVector::ZeroVector;
	if (auto* A=Props.FindRef("Plate4").Get();A&&(!Bed||FVector::DistSquared(A->GetActorLocation(),Foot)>1)) {A->Destroy();Props.Remove("Plate4");}
	if (Bed&&!Props.Contains("Plate4"))
		if (auto* Sheet=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/Found/GX_Plate4/StaticMeshes/GX_Plate4.GX_Plate4"),nullptr,LOAD_NoWarn|LOAD_Quiet))
		{
			auto* A=Home.Spawn("Cube",Foot,Bed->Yaw,false);
			A->GetStaticMeshComponent()->SetStaticMesh(Sheet);A->Tags.Add("GenesisThing");
			Props.Add("Plate4",A);
		}
	Show(TEXT("Plank"),!Has(TEXT("S.tower")));
	// The last shore is there once he has been in the lighthouse; when he has gone, the boat is gone too.
	for (const TCHAR* One:{TEXT("ShoreStump"),TEXT("ShoreBoat")}) if (auto* A=Props.FindRef(FName(One)).Get())
	{
		const bool bThere=Has(TEXT("S.stayed"))&&(!Has(TEXT("S.end"))||FCString::Strcmp(One,TEXT("ShoreBoat"))!=0);
		A->SetActorHiddenInGame(!bThere);A->SetActorEnableCollision(bThere);
	}
	if (Has(TEXT("S.stayed"))&&!Has(TEXT("S.end"))&&Spots.Contains("Shore")&&!ShoreFire()) Home.AddUnit("Campfire",Spot(TEXT("Shore")),0);
	if (auto* A=Props.FindRef("Gate").Get()) if (auto* L=A->FindComponentByClass<UPointLightComponent>()) L->SetVisibility(Has(TEXT("S.lastfire"))&&!Has(TEXT("S.end")));
	// The well burns from the night its valve stood still until the filters are on it.
	const auto* Rig=S->Units.FindByPredicate([](const FGXUnit& U){return U.Kind=="OilRig";});
	const bool bBurns=Rig&&Burning();
	if (bBurns&&!Blaze.IsValid())
	{
		const float Size1=Rig->Big?1.f:.62f;
		auto* A=Home.Spawn("Flame",Rig->Pos+FRotator(0,Rig->Yaw,0).RotateVector(Rig->Big?FVector(116,0,118):FVector(58,0,66)),0,false); // out of the head of the well, where the rod goes in
		A->GetStaticMeshComponent()->SetVisibility(false);
		Props.Add("Blaze",A);
		Tongues.Reset();
		for (int32 I=0;I<WWTrail::Tongues().Num();I++)
		{
			const auto& One=WWTrail::Tongues()[I];
			auto* M=NewObject<UStaticMeshComponent>(A);
			M->SetMobility(EComponentMobility::Movable);M->SetStaticMesh(A->GetStaticMeshComponent()->GetStaticMesh());
			if (auto* Fiery=M->CreateDynamicMaterialInstance(0)) Fiery->SetScalarParameterValue("Seed",I*3.7f);
			M->SetCollisionProfileName("NoCollision");M->SetCastShadow(false);
			M->SetupAttachment(A->GetRootComponent());
			M->SetRelativeLocation(One.At*Size1);M->SetRelativeScale3D(FVector(One.Wide,One.Wide,One.Tall)*Size1);
			M->RegisterComponent();
			Tongues.Add(M);
		}
		auto* L=NewObject<UPointLightComponent>(A);
		L->SetMobility(EComponentMobility::Movable);L->SetupAttachment(A->GetRootComponent());L->SetRelativeLocation(FVector(0,0,190*Size1));
		L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(900);L->SetAttenuationRadius(3500);L->SetLightColor(FLinearColor(1,.48f,.13f));L->SetSourceRadius(60*Size1);L->SetCastShadows(false);
		L->RegisterComponent();
		Blaze=L;BlazeAt=0;
	}
	else if (!bBurns&&Blaze.IsValid())
	{
		if (auto* A=Blaze->GetOwner())
		{
			const FVector From=A->GetActorLocation();
			A->Destroy();
			if (const int32 N=S->Units.IndexOfByPredicate([](const FGXUnit& U){return U.Kind=="OilRig";});Home.Bodies.IsValidIndex(N)&&Home.Bodies[N].Body.IsValid())
				WWPuff(Home.Bodies[N].Body.Get(),From+FVector(0,0,70),FLinearColor(.42f,.43f,.45f,.4f),2.2f,7,110); // what is left of it goes up as steam
		}
		Blaze.Reset();Tongues.Reset();
	}
}
FGXUnit* FGXSignal::ShoreFire() const
{
	const FVector* At=Spots.Find("Shore");
	return At?S->Units.FindByPredicate([At](const FGXUnit& U){return U.Kind=="Campfire"&&FVector::DistSquared2D(U.Pos,*At)<250.*250;}):nullptr;
}
// The fire of the well: tongues that leap and lean with the wind, embers, and a black column over them. A single great flame hung in the mast as a white sheet (T180).
void FGXSignal::BlazeTick(float Dt)
{
	if (!Blaze.IsValid()) return;
	auto* A=Blaze->GetOwner();
	const auto* Rig=S->Units.FindByPredicate([](const FGXUnit& U){return U.Kind=="OilRig";});
	if (!A||!Rig||FVector::DistSquared2D(Rig->Pos,A->GetActorLocation())>200.*200) {if (A) A->Destroy();Blaze.Reset();Tongues.Reset();Shape1();return;} // it was taken down
	const float T=C->GetWorld()->GetTimeSeconds(),Size1=Rig->Big?1.f:.62f;
	Blaze->SetIntensity(900*(.8f+.2f*FMath::Sin(T*11)*FMath::Sin(T*7.3f)));
	const double Off=FVector::DistSquared(A->GetActorLocation(),C->GetActorLocation());
	if (Off>40000.*40000) return;
	const FVector Wind=Home.WindWay();
	const float Lean=.03f+.07f*FMath::Clamp(Home.Gust,0.f,3.f);
	const bool bPuffs=(BlazeAt-=Dt)<=0;
	if (bPuffs) BlazeAt=.36f;
	// It is made of light: the eye that is open for the night sees a fifteenth of this as well as that of the day sees all.
	const float Shine=.4f*FMath::Pow(20.f,S->Sun());
	for (int32 I=0;I<Tongues.Num()&&I<WWTrail::Tongues().Num();I++)
	{
		auto* M=Tongues[I].Get();
		if (!M) continue;
		const auto& One=WWTrail::Tongues()[I];
		const float W=T*(5.2f+.8f*(I%5))+I*1.9f,Sway=Lean+.06f*FMath::Sin(W*.37f);
		M->SetRelativeLocation((One.At+Wind*(Lean*One.At.Z)+FVector(0,0,10*FMath::Sin(W*.6f)))*Size1);
		M->SetRelativeRotation(FQuat(FVector(-Wind.Y,Wind.X,0),Sway)*FQuat(FVector::UpVector,I*2.1f));
		M->SetRelativeScale3D(FVector(One.Wide,One.Wide,One.Tall*(1+.15f*FMath::Sin(W)+.08f*FMath::Sin(W*2.3f)))*Size1);
		if (bPuffs) M->SetScalarParameterValueOnMaterials("Power",One.Strong*Shine);
	}
	if (!bPuffs||UWWUserSettings::Get()->GetVisualEffectQuality()<1) return;
	const FVector Top=A->GetActorLocation()+FVector(0,0,430*Size1)+Wind*(Lean*430*Size1);
	const float Up1=170+12*Home.Gust,Drift1=34*FMath::Clamp(Home.Gust,0.f,3.f);
	WWPuff(A,Top,FLinearColor(.035f,.035f,.04f,.62f),2.8f*Size1,1,Up1);
	WWPuff(A,Top+Wind*(Drift1*2.4f)+FVector(0,0,Up1*2.4f),FLinearColor(.05f,.05f,.055f,.5f),4.2f*Size1,1,Up1);
	WWPuff(A,Top+Wind*(Drift1*4.8f)+FVector(0,0,Up1*4.8f),FLinearColor(.07f,.07f,.075f,.32f),6.f*Size1,1,Up1);
	Home.Shed(A->GetActorLocation()+FVector(0,0,260*Size1),55*Size1,4,FLinearColor(1,.45f,.08f),3);
}

// ---- the power it asks for
float FGXSignal::Power(const TCHAR* Kind) const
{
	const auto* U=S->Units.FindByPredicate([K=FName(Kind)](const FGXUnit& One){return One.Kind==K;});
	return U&&S->Grids.IsValidIndex(U->Circuit)?S->Grids[U->Circuit].Supply:0;
}
float FGXSignal::Total() const {float Sum=0;for (const auto& G:S->Grids) Sum+=G.Supply;return Sum;}
float FGXSignal::Stored() const {float Most=0;for (const auto& G:S->Grids) Most=FMath::Max(Most,G.Stored);return Most;}
bool FGXSignal::Reads(bool bStation) const
{
	const auto* U=S->Units.FindByPredicate([](const FGXUnit& One){return One.Kind=="Reader";});
	if (!U||!U->Live||!S->Grids.IsValidIndex(U->Circuit)) return false;
	const auto& G=S->Grids[U->Circuit];
	return G.Cells>0&&G.Supply>=NeedReader&&(!bStation||(Home.Station.IsValid()&&FVector::DistSquared2D(U->Pos,Home.Station->GetActorLocation())<3000.*3000));
}

// ---- the nights
FName FGXSignal::Due() const
{
	if (!Has(TEXT("S.whole"))) return "s13.call";
	if (Has(TEXT("S.trail"))&&!Has(TEXT("S.cold"))) return "s15.cold";
	if (Has(TEXT("S.ship"))&&!Has(TEXT("S.tea"))) return "s16.tea";
	if (Has(TEXT("S.reader"))&&!Has(TEXT("S.tape"))) return Reads(false)?FName("s17.tape"):NAME_None;
	if (Has(TEXT("S.tape"))&&!Has(TEXT("S.fire1"))) return S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="OilRig"&&U.Live;})&&Total()>=NeedOil?FName("s18.fire"):NAME_None;
	if (Has(TEXT("S.filter"))&&!Has(TEXT("S.breath"))) return "s18.air";
	if (Has(TEXT("S.breath"))&&!Has(TEXT("S.rec"))) return Reads(true)?FName("s19.rec"):NAME_None;
	return NAME_None;
}
void FGXSignal::Heard1(FName Talk)
{
	auto Says=[&](const FString& What,float Long){Home.Feedback(What);Home.ToastTime=Long;};
	const bool bRead=ReadRan>CutLong*.8f;
	if (Talk=="s13.call") {Mark(TEXT("S.whole"));Home.Air(TEXT("s13.end"));}
	else if (Talk=="s15.cold") Mark(TEXT("S.cold"));
	else if (Talk=="s16.tea") {Mark(TEXT("S.tea"));S->Milestones.AddUnique("FilterOpen");S->Seen.AddUnique("FilterHouse");}
	else if (Talk=="s18.fire") {Mark(TEXT("S.fire1"));Says(GX("Quyu yanır. Növbəti 23:16-ya qədər quyuya 4 filtr tax","The well is on fire. Fit 4 filters to it before the next 23:16","Kuyu yanıyor. Bir sonraki 23:16'ya kadar kuyuya 4 filtre tak"),10);}
	else if (Talk=="s18.air") {Mark(TEXT("S.breath"));Says(GX("Növbətçi 8: hava qayıtdı","Watchman 8: the air is back","Nöbetçi 8: hava geri geldi"),8);}
	else if ((Talk=="s17.tape"||Talk=="s19.rec")&&!bRead) Says(GX("Oxuducu 23:16-da söndü. Onu batareyası olan xəttə qoş","The reader went out at 23:16. Put it on a line that has a battery","Okuyucu 23:16'da söndü. Onu bataryalı hatta bağla"),10);
	else if (Talk=="s17.tape") {Mark(TEXT("S.tape"));Home.Air(TEXT("s17.hold"));}
	else if (Talk=="s19.rec")
	{
		if (Home.Station.IsValid()&&FVector::DistSquared2D(C->GetActorLocation(),Home.Station->GetActorLocation())<4500.*4500) Mark(TEXT("S.rec"));
		else Says(GX("Yazı alınmadı: 23:16-da kompüter evində olmalısan","Nothing was recorded: at 23:16 you have to be at the computer house","Kayıt alınamadı: 23:16'da bilgisayar evinde olmalısın"),10);
	}
}

// ---- the steps
void FGXSignal::StepTick()
{
	Shape1();
	const double Of=Hours()-24.*Night();
	auto Says=[&](const FString& What,float Long){Home.Feedback(What);Home.ToastTime=Long;};
	auto See=[&](const TCHAR* Kind){S->Seen.AddUnique(FName(Kind));};
	bEvening=!(Of>=29.5||S->CallNight<Night());
	if (!Has(TEXT("S.beds"))) {if (!bEvening) {See(TEXT("FirRing"));if (Has(TEXT("S.dream"))&&Quiet()) Once(TEXT("S.wood"),TEXT("s13.wood"));}return;}
	if (!Has(TEXT("S.antenna")))
	{
		const auto* A=S->Units.FindByPredicate([](const FGXUnit& U){return U.Kind=="Antenna";});
		if (A&&A->Live&&Power(TEXT("Antenna"))>=NeedAntenna&&Quiet())
		{
			Mark(TEXT("S.antenna"));Beep(TEXT("Signal_relay"),.6f);
			Says(GX("Antena Cavidanın səsini tutdu: meşədən gəlir","The antenna has caught Javidan's voice: it comes from the forest","Anten Cavidan'ın sesini yakaladı: ormandan geliyor"),9);
		}
		return;
	}
	if (Has(TEXT("S.trail"))) {See(TEXT("Wreck"));See(TEXT("LampRock"));}
	if (Has(TEXT("S.two"))&&S->Milestones.Contains("Genesis")&&!Has(TEXT("S.genesis"))) Mark(TEXT("S.genesis"));
	if (Has(TEXT("S.genesis"))&&!Has(TEXT("S.reserve"))&&Stored()>=NeedStored&&Quiet())
	{
		Mark(TEXT("S.reserve"));Says(GX("4 kWh ehtiyat var. Mayaka getməzdən əvvəl gecə ocağın yanında otur","4 kWh are stored. Before the lighthouse, sit by the fire tonight","4 kWh birikti. Fenere gitmeden önce gece ateşin yanında otur"),10);
	}
	if (Has(TEXT("S.vest"))&&!Has(TEXT("S.trail"))&&Quiet()) Once(TEXT("S.cloth"),TEXT("s15.cloth"));
	if (Has(TEXT("S.vest"))&&!Has(TEXT("S.lastfire"))&&S->Seen.Contains("S.cloth")&&Quiet()&&Spots.Contains("Gate")&&FVector::DistSquared2D(Spot(TEXT("Gate")),C->GetActorLocation())<9000.*9000) Once(TEXT("S.wall"),TEXT("s15.wall"));
	// The way back from the cloth is long, and he is alone on it.
	if (Has(TEXT("S.trail"))&&!Has(TEXT("S.cold"))&&Quiet()&&Spots.Contains("Canopy"))
	{
		const double Gone=FVector::Dist2D(Spot(TEXT("Canopy")),C->GetActorLocation());
		if (Gone>90000) Once(TEXT("S.way2"),TEXT("s15.way2"));
		else if (Gone>35000) Once(TEXT("S.way1"),TEXT("s15.way1"));
	}
	if (Has(TEXT("S.lastfire"))&&!Has(TEXT("S.tower"))&&C->bSwim&&!C->bUnder&&Home.ToastTime<=0&&Spots.Contains("Gate")&&FVector::DistSquared2D(Spot(TEXT("Gate")),C->GetActorLocation())<900.*900)
		{Home.Feedback(FString::Printf(TEXT("%s   %s"),*WWKeySays("Crouch"),*GX("Basılı saxla: dal. Giriş aşağıdadır","Hold: dive. The way in is down there","Basılı tut: dal. Giriş aşağıda")));Home.ToastTime=4;}
	if (Has(TEXT("S.lastfire"))&&!Has(TEXT("S.tower"))&&C->bUnder&&Spots.Contains("Gate")&&FVector::DistSquared(Spot(TEXT("Gate")),C->GetActorLocation())<1600.*1600) Once(TEXT("S.under"),TEXT("s21.under"));
}
bool FGXSignal::Hides(FName Kind) const
{
	if (!Single(Kind)) return false;
	if (!Tells()) return true;
	return Kind=="Antenna"?!Has(TEXT("S.beds")):Kind=="Reader"?!Has(TEXT("S.reader")):false;
}
bool FGXSignal::Target(FVector& At,FString& What) const
{
	auto To=[&](const TCHAR* Name,const FString& Says){if (!Spots.Contains(FName(Name))) return false;At=Spot(Name);What=Says;return true;};
	auto Unit=[&](const TCHAR* Kind){const auto* U=S->Units.FindByPredicate([K=FName(Kind)](const FGXUnit& One){return One.Kind==K;});if (!U) return false;At=U->Pos;What=Home.Name(U->Kind);return true;};
	auto Comp=[&]{if (!Home.Station.IsValid()) return false;At=Home.Station->GetActorLocation();What=GX("Kompüter evi","The computer house","Bilgisayar evi");return true;};
	if (Has(TEXT("S.end"))) return false;
	if (Has(TEXT("S.stayed"))) return To(TEXT("Shore"),GX("Sahil","The shore","Sahil"));
	if (Has(TEXT("S.lastfire"))) return To(TEXT("Gate"),GX("Sualtı giriş","The way under the water","Su altı girişi"));
	if (Has(TEXT("S.reserve"))) return Unit(TEXT("Campfire"));
	if (Has(TEXT("S.breath"))) return Comp();
	if (Has(TEXT("S.fire1"))) return Unit(TEXT("OilRig"));
	if (Has(TEXT("S.reader"))) return false;
	if (Has(TEXT("S.tea"))) return To(TEXT("Reader"),GX("Filtr evi","The filter house","Filtre evi"));
	if (Has(TEXT("S.auto"))&&Has(TEXT("S.cold"))) return !Has(TEXT("S.ship"))&&To(TEXT("Ship"),GX("Paslı gəmi","The rusty ship","Paslı gemi"));
	if (Has(TEXT("S.trail"))) return false;
	if (Has(TEXT("S.vest"))) return To(TEXT("Canopy"),GX("Narıncı parça","The orange cloth","Turuncu kumaş"));
	if (Has(TEXT("S.antenna"))) return To(TEXT("Vest"),GX("Cavidanın səsi","Javidan's voice","Cavidan'ın sesi"));
	if (Has(TEXT("S.beds"))||bEvening) return false;
	return To(TEXT("Tape"),GX("Meşədəki xətt","The line into the forest","Ormandaki hat"));
}
FString FGXSignal::NextStep() const
{
	if (Has(TEXT("S.end"))) return FString();
	FVector To;FString Its;
	const FString Far=Target(To,Its)?FString::Printf(TEXT(".   %d m"),FMath::RoundToInt32(float(FVector::Dist2D(To,C->GetActorLocation())/100))):FString();
	auto Of=[](float Now,float Need,const TCHAR* Unit){return FString::Printf(TEXT(".   %.0f / %.0f %s"),Now,Need,Unit);};
	const FString Night1=Has(TEXT("S.auto"))?GX("23:16-nı gözlə. Radio özü işləyəcək","Wait for 23:16. The radio will run by itself","23:16'yı bekle. Radyo kendi çalışacak")
		:GX("23:16-da radionun yanında ol, dəstəyi fırlat","At 23:16 be at the radio and turn its crank","23:16'da radyonun yanında ol, kolu çevir");
	auto Waits=[this](const TCHAR* Kind) // the age this can first be built in, while it lies ahead
	{
		const auto* D=S->Def(Kind);
		if (!D||D->Era<=S->Age()||D->Era>UGenesisSave::LastEra) return FString();
		const auto& One=UGenesisSession::Eras()[D->Era];
		return GX("Əvvəl bu dövrə çat: ","First reach this age: ","Önce şu çağa ulaş: ")+Home.Tr(One.Az,One.En,One.Turk);
	};
	if (Has(TEXT("S.stayed"))) return GX("Sahilə qayıt: hekayə orada gözləyir","Go back to the shore: the story waits there","Sahile dön: hikâye orada bekliyor")+Far;
	if (Has(TEXT("S.lastfire")))
	{
		const double H=Hours()-24.*Night();
		return H>=WarnAt&&H<24.6?GX("Mayakın altından gir: suya dal, girişi tap","Go in under the lighthouse: dive and find the way","Fenerin altından gir: suya dal, girişi bul")+Far
			:GX("Mayakın sualtı girişi 22:55-də açılır. Qayıqla qayaya get","The way under the lighthouse opens at 22:55. Take the boat to the rock","Fenerin su altı girişi 22:55'te açılır. Kayaya tekneyle git")+Far;
	}
	if (Has(TEXT("S.reserve"))) return GX("Gecə ocağın yanında otur (19:30-dan sonra)","Sit by the campfire at night (after 19:30)","Gece ateşin yanında otur (19:30'dan sonra)");
	if (Has(TEXT("S.genesis"))) return GX("Batareyalara 4 kWh ehtiyat yığ","Store 4 kWh in batteries","Bataryalarda 4 kWh biriktir")+FString::Printf(TEXT(".   %.1f / 4 kWh"),Stored()/3600);
	if (Has(TEXT("S.two"))) return Home.bCoreAsk()?GX("Kompüter evində böyük maşını işə sal: 200 kW","Start the great machine at the computer house: 200 kW","Bilgisayar evinde büyük makineyi çalıştır: 200 kW")+Far
		:GX("Mayaka 200 kW lazımdır. Onu verən maşına çatmaq üçün dövrləri keç","The lighthouse needs 200 kW. Go on through the ages to the machine that can give it","Fenere 200 kW gerek. Onu veren makineye ulaşmak için çağları geç");
	if (Has(TEXT("S.rec"))) return GX("Kompüter evində iki yazını üst-üstə qoy (E)","Lay the two recordings over each other at the computer house (E)","Bilgisayar evinde iki kaydı üst üste koy (E)")+Far;
	if (Has(TEXT("S.breath")))
	{
		if (Reads(true)) return GX("23:16-da kompüter evində ol: oxuducu səsi yazacaq","Be at the computer house at 23:16: the reader will record it","23:16'da bilgisayar evinde ol: okuyucu sesi kaydedecek")+Far;
		return GX("Oxuducunu kompüter evinin yanına qoy, batareyalı xəttə qoş","Set the reader beside the computer house, on a line with a battery","Okuyucuyu bilgisayar evinin yanına koy, bataryalı hatta bağla")+Of(Power(TEXT("Reader")),NeedReader,TEXT("kW"));
	}
	if (Has(TEXT("S.filter"))) return GX("Bu gecə 23:16: radio batareyadan işləsin ki, hava çatsın","Tonight at 23:16 the radio must run on a battery, or the air gives out","Bu gece 23:16: hava yetsin diye radyo bataryadan çalışsın");
	if (Has(TEXT("S.fire1"))) return FString::Printf(TEXT("%s   %d / %d"),*GX("Quyuya filtr tax (E):","Fit filters to the well (E):","Kuyuya filtre tak (E):"),FMath::Min(NeedFilters,C->Inventory->CountOf("Filter")),NeedFilters)+Far;
	if (Has(TEXT("S.tape")))
	{
		if (!Due().IsNone()) return GX("Neft quyusu işləyir. 23:16-nı gözlə","The oil well runs. Wait for 23:16","Petrol kuyusu çalışıyor. 23:16'yı bekle");
		if (const FString Age=Waits(TEXT("OilRig"));!Age.IsEmpty()) return GX("Mayaka 200 kW lazımdır. ","The lighthouse needs 200 kW. ","Fenere 200 kW gerek. ")+Age;
		if (Stands("OilRig")&&Total()>=NeedOil) return GX("Neft quyusuna elektrik ver: gücü çatan xəttə qoş","Give the oil well electricity: put it on a line that has enough","Petrol kuyusuna elektrik ver: gücü yeten bir hatta bağla");
		return GX("Mayaka 200 kW lazımdır. Əvvəl neft quyusunu işə sal","The lighthouse needs 200 kW. First start an oil well","Fenere 200 kW gerek. Önce petrol kuyusunu çalıştır")+Of(Total(),NeedOil,TEXT("kW"));
	}
	if (Has(TEXT("S.reader")))
	{
		if (!Stands("Reader")) return GX("B: lent oxuducusunu qoy","B: set the tape reader down","B: bant okuyucuyu koy");
		if (Reads(false)) return GX("Lent hazırdır. 23:16-nı gözlə","The tape is ready. Wait for 23:16","Bant hazır. 23:16'yı bekle");
		return GX("Oxuducunu batareyası olan xəttə qoş","Put the reader on a line that has a battery","Okuyucuyu bataryalı hatta bağla")+Of(Power(TEXT("Reader")),NeedReader,TEXT("kW"));
	}
	if (Has(TEXT("S.tea"))) return GX("Filtr evindəki lent oxuducusunu götür","Take the tape reader from the filter house","Filtre evindeki bant okuyucuyu al")+Far;
	if (Has(TEXT("S.ship"))||(Has(TEXT("S.trail"))&&!Has(TEXT("S.cold")))) return Night1;
	if (Has(TEXT("S.trail")))
	{
		if (const FString Age=Waits(TEXT("Battery"));!Age.IsEmpty()&&!Has(TEXT("S.auto"))) return GX("Radioya batareya lazımdır. ","The radio needs a battery. ","Radyoya batarya gerek. ")+Age;
		if (!Has(TEXT("S.auto"))) return GX("Radionun xəttinə batareya qoş ki, 23:16-da özü işləsin","Put a battery on the radio's line, so that it runs by itself at 23:16","Radyonun hattına batarya bağla, 23:16'da kendi çalışsın");
		return GX("Antenanın göstərdiyi paslı gəmiyə get","Go to the rusty ship the antenna points to","Antenin gösterdiği paslı gemiye git")+Far;
	}
	if (Has(TEXT("S.vest"))) return GX("Sahilə düş, narıncı parçaya bax","Go down to the orange cloth on the shore","Sahile in, turuncu parçaya bak")+Far;
	if (Has(TEXT("S.antenna"))) return GX("Cavidanın səsi gələn yerə get","Go to where Javidan's voice comes from","Cavidan'ın sesinin geldiği yere git")+Far;
	if (Has(TEXT("S.beds")))
	{
		if (const FString Age=Waits(TEXT("Antenna"));!Age.IsEmpty()&&!Stands("Antenna")) return GX("Cavidanı tapmağa antena lazımdır. ","Finding Javidan takes an antenna. ","Cavidan'ı bulmak için anten gerek. ")+Age;
		if (!Stands("Antenna")) return GX("B: antena qur və onu 12 kW-lıq xəttə qoş","B: build an antenna and put it on a line of 12 kW","B: anten kur ve onu 12 kW'lık hatta bağla");
		return GX("Antenaya 12 kW ver: külək generatoru qur","Give the antenna 12 kW: build a wind turbine","Antene 12 kW ver: rüzgâr türbini kur")+Of(Power(TEXT("Antenna")),NeedAntenna,TEXT("kW"));
	}
	if (bEvening&&!S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="Campfire"&&U.Live;})) return Stands("Campfire")
		?GX("Səs axıra qədər eşidildi. Ocaq sönüb: odun at, yanında otur, səhərə qədər dincəl","The voice was heard to the end. The campfire is out: put wood on it and rest beside it until morning","Ses sonuna kadar duyuldu. Ateş söndü: odun at, yanında otur, sabaha kadar dinlen")
		:GX("Səs axıra qədər eşidildi. Ocaq qur, yanında otur, səhərə qədər dincəl","The voice was heard to the end. Build a campfire and rest beside it until morning","Ses sonuna kadar duyuldu. Ateş yak, yanında otur, sabaha kadar dinlen");
	if (bEvening) return GX("Səs axıra qədər eşidildi. Yanan ocağın yanında otur, səhərə qədər dincəl","The voice was heard to the end. Sit by a burning campfire and rest until morning","Ses sonuna kadar duyuldu. Yanan ateşin yanında otur, sabaha kadar dinlen");
	return GX("Meşəyə gedən xəttin dalınca get","Follow the line into the forest","Ormana giden hattı takip et")+Far;
}

// ---- what E does
int32 FGXSignal::Reach() const
{
	if (!On()||!bLaid||Fell>0||CutFor>=0) return 0;
	const FVector Eye=C->Camera->GetComponentLocation(),Look=C->GetControlRotation().Vector(),Me=C->GetActorLocation();
	for (const auto& One:WWTrail::All)
	{
		if (!Has(One.Needs)||Has(One.Done)||!Spots.Contains(FName(One.Name))) continue;
		const FVector P=Spot(One.Name)+FVector(0,0,One.Rise);
		if (FVector::DistSquared(P,Eye)>One.Reach*One.Reach) continue;
		if (One.What==WWTrail::Gate&&(!C->bUnder||Home.Voice>0)) continue; // it is down there: from the surface the plank came away by itself, and her words under the water were never heard
		// Close to it nobody has to aim.
		if (((P-Eye).GetSafeNormal()|Look)>.62||FVector::DistSquared2D(P,Me)<130.*130) return One.What;
	}
	// The boat on the last shore asks the same as the fire.
	if (const auto* A=Props.FindRef("ShoreBoat").Get();A&&!A->IsHidden()&&!Has(TEXT("S.end"))&&FVector::DistSquared2D(A->GetActorLocation(),Me)<330.*330) return WWTrail::Shore;
	return 0;
}
FString FGXSignal::ReachSays(int32 What) const
{
	switch (What)
	{
		case WWTrail::Door: return GX("    /    Qapını döy: ikisi tez, biri gec","    /    Knock at the door: two quick, one late","    /    Kapıyı çal: ikisi çabuk, biri geç");
		case WWTrail::Beds: return GX("    /    Lenti götür","    /    Take the tape","    /    Bandı al");
		case WWTrail::Vest: return GX("    /    Jileti götür","    /    Take the vest","    /    Yeleği al");
		case WWTrail::Canopy: return GX("    /    Kəmərə bax","    /    Look at the harness","    /    Kayışa bak");
		case WWTrail::Ship: return GX("    /    Qutuya toxun","    /    Touch the box","    /    Kutuya dokun");
		case WWTrail::Reader: return GX("    /    Lent oxuducusunu götür","    /    Take the tape reader","    /    Bant okuyucuyu al");
		case WWTrail::Gate: return GX("    /    Qayıq taxtasını çək","    /    Pull the boat's plank away","    /    Tekne tahtasını çek");
		case WWTrail::Shore: return GX("    /    Ocağın yanına, sahilə","    /    To the fire on the shore","    /    Sahildeki ateşe");
		default: return FString();
	}
}
void FGXSignal::ReachUse(int32 What)
{
	auto Says=[&](const FString& Words,float Long){Home.Feedback(Words);Home.ToastTime=Long;};
	auto Done=[&](const TCHAR* Step1){Mark(Step1);Shape1();Home.Checkpoint();Home.Save();};
	switch (What)
	{
		case WWTrail::Door:
			for (const float T:{0.f,.3f,1.1f}) Home.Clatter(TEXT("impact_wood_medium"),5,nullptr,0,Spot(TEXT("Door"))+FVector(0,0,120),.8f-.2f*T,T>1?.86f:1.f,false);
			if (!Has(TEXT("S.door"))) {Mark(TEXT("S.door"));Home.Air(TEXT("s10.door"));}
			Says(GX("Qapı içəridən bağlıdır. İkinci giriş suyun altındadır, tək bir mənbədən 200 kW istəyir","The door is bolted from inside. The other way in is under the water, and it asks 200 kW of a single source","Kapı içeriden sürgülü. İkinci giriş su altında, tek kaynaktan 200 kW istiyor"),11);
			break;
		case WWTrail::Beds:
			C->Sound(C->PickSounds,.6f);Done(TEXT("S.beds"));Home.Air(TEXT("s13.beds"));Home.Sort();
			Says(GX("Lent səndədir, üstündə 7 yazılıb. Onu oxuyan maşın 75 kW istəyir","You have the tape, a 7 is written on it. The machine that reads it asks 75 kW","Bant sende, üstünde 7 yazıyor. Onu okuyan makine 75 kW istiyor"),10);
			break;
		case WWTrail::Vest: C->Sound(C->PickSounds,.6f);Done(TEXT("S.vest"));Home.Air(TEXT("s15.vest"));break;
		case WWTrail::Canopy:
			if (const auto Cuts=WWLoadSounds(TEXT("cut_cloth"),3);Cuts.Num()) C->Sound(Cuts,.8f); else C->Sound(C->PickSounds,.5f);Done(TEXT("S.trail"));Home.Air(TEXT("s15.trail"));
			Says(GX("Mayakdakı kimdir? Mayakın altını aç: 200 kW","Who is in the lighthouse? Open the way under it: 200 kW","Fenerdeki kim? Fenerin altını aç: 200 kW"),10);
			break;
		case WWTrail::Ship: C->Sound(C->PickSounds,.5f);Beep(TEXT("Signal_glass"),.35f);Done(TEXT("S.ship"));Home.Air(TEXT("s16.ship"));break;
		case WWTrail::Reader:
			C->Sound(C->PickSounds,.7f);Done(TEXT("S.reader"));Home.Sort();
			Says(GX("Lent oxuducusu səndədir. B menyusundan qoy","You have the tape reader. Set it down from the B menu","Bant okuyucu sende. B menüsünden koy"),9);
			break;
		case WWTrail::Gate:
		{
			const double H=Hours()-24.*Night();
			if (H<WarnAt||H>24.6) {Beep(TEXT("Signal_relay"),.4f);Says(GX("Barmaqlıqda yazılıb: 22:55-də açılır","It is written on the grating: opens at 22:55","Parmaklıkta yazıyor: 22:55'te açılır"),7);break;}
			if (const auto Slides=WWLoadSounds(TEXT("gate_open"),1);Slides.Num()) C->Sound(Slides,.9f); else C->Sound(C->ForgeSounds,.6f);
			C->Jolt(1.5f);
			Home.SavePoint();Home.Checkpoint();Home.Save();
			Home.Story->Play(TEXT("qulle"));
			break;
		}
		case WWTrail::Shore: Home.Story->Play(TEXT("secim"));break;
		default: break;
	}
}
bool FGXSignal::Takes(FGXUnit& U)
{
	if (!On()) return false;
	if (U.Kind=="OldBox")
	{
		C->Sound(C->PickSounds,.4f);
		Home.Feedback(GX("Sxem: generator, köhnə qutu, radio. Qapı içəridən bağlıdır, sualtı giriş 200 kW istəyir","The diagram: generator, old box, radio. The door is bolted from inside, the way under the water asks 200 kW","Şema: jeneratör, eski kutu, radyo. Kapı içeriden sürgülü, su altı girişi 200 kW istiyor"));Home.ToastTime=10;
		return true;
	}
	if (U.Kind=="Radio"&&Has(TEXT("S.power")))
	{
		C->Sound(C->UiMove,.4f);
		if (Home.Voice<=0) Home.Air(TEXT("s11.deaf"));
		return true;
	}
	if (U.Kind=="OilRig"&&Burning())
	{
		if (C->Inventory->CountOf("Filter")<NeedFilters) {Home.Feedback(FString::Printf(TEXT("%s   %d / %d"),*GX("Quyuya filtr lazımdır:","The well needs filters:","Kuyuya filtre gerek:"),C->Inventory->CountOf("Filter"),NeedFilters));Home.ToastTime=6;return true;}
		C->Inventory->Add("Filter",-NeedFilters);
		C->Sound(C->ForgeSounds,.8f);
		Mark(TEXT("S.filter"));Shape1();Home.Checkpoint();Home.Save();
		return true;
	}
	return false;
}
// The computer house: its lock is a clean voice.
bool FGXSignal::AtStation()
{
	if (Old()) return false;
	S->Recording=true; // he has been there: a goal of the electric age
	if (Tells()&&Has(TEXT("S.rec"))&&!Has(TEXT("S.two"))) {Home.Story->Play(TEXT("yazi"));return true;}
	if (!Tells()||Has(TEXT("S.two"))||S->Milestones.Contains("Genesis")) {if (Home.bCoreAsk()||S->Milestones.Contains("Genesis")) Home.FeedCore();return true;}
	C->Sound(C->UiMove,.4f);
	Home.Feedback(GX("Kompüter bağlıdır. Qıfılı təmiz səsdir","The computer is locked. Its lock is a clean voice","Bilgisayar kilitli. Kilidi temiz bir ses"));Home.ToastTime=6;
	return true;
}
FString FGXSignal::StationSays() const
{
	if (Tells()&&Has(TEXT("S.rec"))&&!Has(TEXT("S.two"))) return GX("İki yazını üst-üstə qoy","Lay the two recordings over each other","İki kaydı üst üste koy");
	if (Home.bCoreAsk()&&!S->Milestones.Contains("Genesis")&&(!Tells()||Has(TEXT("S.two"))))
	{
		if (Home.CoreFull()) return GX("GENESIS-i işə sal","Start GENESIS","GENESIS'i çalıştır");
		FString Parts;
		for (const auto& N:UGenesisSession::CoreNeeds()) Parts+=FString::Printf(TEXT("    %s %d/%d"),*Home.Name(N.Item),WWStacks::Count(S->Core,N.Item),N.Count);
		return GX("Nüvəyə hissələri ver","Give parts to the core","Çekirdeğe parça ver")+Parts;
	}
	return GX("Kompüter evi","The computer house","Bilgisayar evi");
}

// He stands behind the fire on the last shore and looks over it at the lighthouse.
void FGXSignal::Ashore()
{
	if (!Spots.Contains("Shore")) return;
	C->GetCharacterMovement()->StopMovementImmediately();
	const FVector Fire=Spot(TEXT("Shore")),To=(Home.TowerAt.GetLocation()-Fire).GetSafeNormal2D();
	C->SetActorLocation(Home.Land(Fire-To*250)+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+6),false,nullptr,ETeleportType::TeleportPhysics);
	C->bSwim=C->bUnder=false;C->Dive=0;
	C->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	if (auto* PC=C->GetController()) PC->SetControlRotation(FRotator(-6,To.Rotation().Yaw,0)); // over the fire, at the light that burns again
	// His own boat has come with him: it lies in the shallow water beside.
	if (!S->Boat.IsNone()&&!Home.Aboard)
		for (double Far=600;Far<3600;Far+=50)
		{
			const FVector P=Fire+FVector(-Far,-1500,0);
			double Level=0,Deep=0;
			if (!Home.Afloat(P,Level,Deep)||Deep<75) continue;
			S->BoatAt=FVector(P.X,P.Y,Level);S->BoatYaw=90;Home.Moor();
			break;
		}
}

// ---- after a scene
void FGXSignal::SceneOver(const FString& Name,int32 Pick)
{
	Hits=0;Knocks=Third=-1;
	if (Name==TEXT("yuxu")) {Mark(TEXT("S.dream"));Home.Save();}
	else if (Name==TEXT("yazi")) {Mark(TEXT("S.two"));Home.Checkpoint();Home.Save();}
	else if (Name==TEXT("qulle"))
	{
		// The lighthouse burns from now on, and he stands before its door again.
		for (FName K:{FName("LampMended"),FName("LampLit")}) S->Milestones.AddUnique(K);
		Mark(TEXT("S.tower"));Shape1();
		Ashore();
		S->CallNight=Night();
		Mark(TEXT("S.stayed")); // until he has chosen: whoever leaves the game here finds the choice again on the shore
		S->Food=FMath::Max(S->Food,60.f);Shape1();
		Home.SavePoint();Home.Checkpoint();Home.Save();
		Home.Story->Play(TEXT("secim"));
	}
	else if (Name==TEXT("secim")) Home.Story->Play(Pick?TEXT("qayiq"):TEXT("ocaq"));
	else if (Name==TEXT("ocaq")) {Home.PassTo(7);S->Food=FMath::Max(S->Food,55.f);Home.Checkpoint();Home.Save();}
	else if (Name==TEXT("qayiq"))
	{
		Mark(TEXT("S.end"));Shape1();Home.PassTo(7);S->Food=FMath::Max(S->Food,55.f);
		Home.SavePoint();
		if (Home.MayLeave()) Home.ToTitle();
	}
}
void FGXSignal::Jump(const FString& Step1)
{
	static const TCHAR* const Steps[]={TEXT("S.land"),TEXT("S.crank"),TEXT("S.way"),TEXT("S.power"),TEXT("S.whole"),TEXT("S.dream"),TEXT("S.beds"),TEXT("S.antenna"),TEXT("S.vest"),TEXT("S.trail"),TEXT("S.cold"),TEXT("S.auto"),TEXT("S.ship"),TEXT("S.tea"),
		TEXT("S.reader"),TEXT("S.tape"),TEXT("S.fire1"),TEXT("S.filter"),TEXT("S.breath"),TEXT("S.rec"),TEXT("S.two"),TEXT("S.genesis"),TEXT("S.reserve"),TEXT("S.lastfire"),TEXT("S.tower"),TEXT("S.stayed"),TEXT("S.end")};
	const FString Want=Step1.StartsWith(TEXT("S."))?Step1:TEXT("S.")+Step1;
	if (!Algo::AnyOf(Steps,[&](const TCHAR* One){return Want==One;})) {UE_LOG(LogTemp,Warning,TEXT("GENESIS story: no step %s"),*Want);return;}
	bool bDone=true;
	for (const TCHAR* One:Steps)
	{
		if (bDone) Mark(One);else S->Milestones.Remove(FName(One));
		if (Want==One) bDone=false;
		if (bDone&&FCString::Strcmp(One,TEXT("S.tea"))==0) S->Milestones.AddUnique("FilterOpen");
	}
	S->CallNight=FMath::Min(S->CallNight,Night()-1);CutFor=-1;Fell=0;Home.bAgain=false;S->bCut=false;
	Shape1();Home.Sort();
}
#undef GX
