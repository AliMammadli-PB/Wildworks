// The island round Fir Vale: its beds and what stands on them, what people left there, which of it the player has seen, and how the
// plants that AWWIsland sets out become part of the game (felled, gathered, brushed through).
#include "GenesisSession.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "WWStream.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "WWSound.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count);
bool WWYoung(const FString& Mesh);
FName LooseKind(const FString& N,const FString& Path);

static constexpr int32 GXIsleClay=4100,GXIsleSoft=4400,GXIsleLeft=41000; // ids of what lies there to be picked up

FString UGenesisSession::PlaceName(FName K) const
{
	return K=="Wreck"?GX("Gəmi qalığı","Shipwreck","Gemi enkazı"):K=="Mast"?GX("Hava dirəyi","Weather mast","Hava direği"):K=="Rig"?GX("Şirkətin buruğu","Company rig","Şirket kulesi"):K=="IceStation"?GX("Buz stansiyası","Ice station","Buz istasyonu")
		:K=="Peak"?GX("Zirvə","The peak","Zirve"):K=="LakeHouse"?GX("Göl evi","Lake house","Göl evi"):K=="ReedHuts"?GX("Qamış daxmalar","Reed huts","Sazlık kulübeler"):K=="Shaft"?GX("Bağlı şaxta","Closed shaft","Kapalı maden")
		:K=="FirRing"?GX("Qoca küknarlar","Ring of old firs","Yaşlı köknarlar"):K=="LampRock"?GX("Mayak qayası","Lamp Rock","Fener kayası"):K=="StoneArch"?GX("Daş tağ","Stone arch","Taş kemer"):K=="FilterHouse"?GX("Filtr evi","Filter house","Filtre evi")
		:K=="Plane"?GX("Təyyarə","The plane","Uçak"):K=="ChuteBlue"?GX("Mavi paraşüt","Blue canopy","Mavi paraşüt"):K=="ChuteOrange"?GX("Narıncı paraşüt","Orange canopy","Turuncu paraşüt"):FString();
}
FString UGenesisSession::DepositName(FName K) const
{
	return K=="Stone"?GX("Daş karxanası","Stone quarry","Taş ocağı"):K=="Oil"?GX("Neft gölməçəsi","Oil seep","Petrol sızıntısı"):K=="Coal"?GX("Kömür yatağı","Coal deposit","Kömür yatağı"):K=="CopperOre"?GX("Mis yatağı","Copper deposit","Bakır yatağı")
		:K=="Quartz"?GX("Kvars yatağı","Quartz deposit","Kuvars yatağı"):K=="Titanium"?GX("Titan yatağı","Titanium deposit","Titanyum yatağı")
		:K=="Sulfur"?GX("Kükürd yatağı","Sulfur deposit","Kükürt yatağı"):K=="Salt"?GX("Duz yatağı","Salt pan","Tuz yatağı"):K=="Sand"?GX("Qum yatağı","Sand pit","Kum ocağı"):K=="Clay"?GX("Gil yatağı","Clay bank","Kil yatağı"):GX("Dəmir yatağı","Iron deposit","Demir yatağı");
}
// A bed keeps its name between versions, whatever its number in the list.
static FName BedKey(FName Item,FVector P) {return *FString::Printf(TEXT("%s_%d_%d"),*Item.ToString(),FMath::RoundToInt32(P.X/2000),FMath::RoundToInt32(P.Y/2000));}

int32 UGenesisSession::GroundAt(FVector P) const // 0 to 3 as the sides of the vale, then beach, dry land, mountain, snow; -1 the sea or the vale
{
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||AWWIsland::InVale(P)) return -1;
	switch (Isle->Biome(P))
	{
		case EWWBiome::Heath: return 0; case EWWBiome::OldWood: return 1; case EWWBiome::Fen: return 2; case EWWBiome::Meadow: return 3;
		case EWWBiome::Beach: return 4; case EWWBiome::Dry: return 5; case EWWBiome::Mountain: return 6; case EWWBiome::Snow: return 7;
		default: return -1;
	}
}

// How thick the haze is over each ground, in the order of GroundAt. The vale is seen a stone's throw at a time; the island across two kilometres.
float UGenesisSession::IsleHaze(int32 Ground1) {static const float Of[8]={.28f,.9f,.95f,.34f,.36f,.2f,.25f,.3f};return Of[Ground1];}

// What the air of the island carries: its colour, the fog that lies on the fen, the thin wind of the high ground, gulls along the shore, wolves far off at night.
void UGenesisSession::IsleAir(float Dt,int32 GroundNow,float Blow,float Daylight)
{
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||Title||bFilm) return;
	Cold=FMath::FInterpTo(Cold,GroundNow==7?1.f:GroundNow==6?.5f:0.f,Dt,.3f);
	if (Fog)
	{
		static const FLinearColor Tints[8]={{.94f,.98f,1.07f},{.95f,1.03f,.96f},{.97f,1.02f,.92f},{1,1,1},{1.07f,1,.92f},{1.18f,1.02f,.8f},{.9f,.98f,1.13f},{.93f,.99f,1.1f}};
		const bool Fresh=HazeTint.A==0;
		if (Fresh) HazeOwn=Fog->SkyAtmosphereAmbientContributionColorScale;
		const FLinearColor Want=GroundNow>=0?Tints[GroundNow]:FLinearColor::White;
		HazeTint=FMath::Lerp(HazeTint,Want,Fresh?1.f:FMath::Min(1.f,Dt*.15f));HazeTint.A=1;
		Fog->SetSkyAtmosphereAmbientContributionColorScale(HazeOwn*HazeTint);
		// Over the fen it lies to the knee, thickest round sunrise, and burns off by noon. Forty metres can always be read through it.
		const float Clock=FMath::Fmod(8+S->Time/180,24.f),Dawn=FMath::Max(1-FMath::Abs(Clock-6.5f)/3.5f,.6f-FMath::Abs(Clock-21)/4);
		Lying=FMath::FInterpTo(Lying,GroundNow==2?.05f+.2f*FMath::Clamp(Dawn,0.f,1.f):0.f,Dt,.12f);
		if (Lying>.001f)
		{
			const FVector Me=C->GetActorLocation();
			const FVector4* Lake=nullptr;
			for (const auto& L:Isle->Lakes) if (!Lake||FVector::DistSquared2D(FVector(L),Me)<FVector::DistSquared2D(FVector(*Lake),Me)) Lake=&L;
			if (Lake&&GroundNow==2) Fog->SetSecondFogHeightOffset(Lake->Z-Fog->GetComponentLocation().Z);
			Fog->SetSecondFogHeightFalloff(8);
		}
		Fog->SetSecondFogDensity(Lying>.001f?Lying:0.f);
	}
	if (!WinterLoop&&Cold>.02f)
		if (auto* Wave=LoadObject<USoundBase>(nullptr,TEXT("/Game/Audio/wind_winter.wind_winter"),nullptr,LOAD_NoWarn|LOAD_Quiet)) WinterLoop=UGameplayStatics::SpawnSound2D(C,Wave,.01f,1,0,nullptr,false,false);
	if (WinterLoop) WinterLoop->SetVolumeMultiplier(FMath::Max(.001f,WWDuck*(InMine(C->GetActorLocation())?.01f:Covered?.14f:.55f)*Cold*Blow));
	if ((CallIn-=Dt)>0) return;
	const FVector Me=C->GetActorLocation(),Way=FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector();
	if (const double Off=Isle->Shore();Daylight>.3f&&Off<14000)
	{
		if (Gulls.IsEmpty()) Gulls=WWLoadSounds(TEXT("gull"),3);
		const FVector Bird=(Off<3000?Me:FMath::Lerp(Me,Isle->ShorePoint(),.7))+Way*FMath::FRandRange(1500.f,5000.f);
		if (!Gulls.IsEmpty()) for (int32 I=0;I<FMath::RandRange(1,3);I++) WWSay(C,Gulls[FMath::RandHelper(Gulls.Num())],FVector(Bird.X+700*I,Bird.Y,Me.Z+FMath::FRandRange(1200.f,3000.f)),EWWReach::Tree,FMath::FRandRange(.25f,.5f),FMath::FRandRange(.9f,1.1f));
		CallIn=FMath::FRandRange(6.f,22.f);
	}
	else if (Night()&&(GroundNow==1||GroundNow>=6))
	{
		if (Howls.IsEmpty()) Howls=WWLoadSounds(TEXT("wolf_howl"),3);
		if (!Howls.IsEmpty()) WWSay(C,Howls[FMath::RandHelper(Howls.Num())],Me+Way*FMath::FRandRange(11000.f,22000.f)+FVector(0,0,800),EWWReach::Tree,.8f,FMath::FRandRange(.92f,1.06f));
		SelfHowl=C->GetWorld()->GetTimeSeconds();
		CallIn=FMath::FRandRange(50.f,160.f);
	}
	else CallIn=5;
}

// ---- the plants. They come and go round the player; each handful tells what it is as it is set out.
void UGenesisSession::Sprout(UInstancedStaticMeshComponent* T)
{
	const UStaticMesh* M=T->GetStaticMesh();
	const FString Path=M->GetPathName();
	auto Has=[&](const TCHAR* Word){return Path.Contains(Word);};
	auto Join=[&](TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>>& List)
	{
		if (List.Num()>600) List.RemoveAll([](const TWeakObjectPtr<UInstancedStaticMeshComponent>& A){return !A.IsValid();});
		List.Add(T);
	};
	const bool Young1=WWYoung(Path);
	if (Young1||Has(TEXT("rock_moss"))) Join(Thicket);
	if (Young1||Has(TEXT("fern"))||Has(TEXT("shrub"))||Has(TEXT("bush"))||Has(TEXT("nettle"))||Has(TEXT("reed"))||Has(TEXT("tuft"))||Has(TEXT("tussock"))) Join(C->Plants);
	// Stones too: whoever sees a small one lie there wants to pick it up. How large it stands there is asked when it is looked at.
	if (const FName Kind=LooseKind(M->GetName(),FString());Has(TEXT("fern"))||((Kind=="Branch"||Kind=="Stone")&&M->GetBounds().BoxExtent.GetMax()<170)) {Join(Forage);Sweep(T);}
	if (!Young1||S->Pruned.IsEmpty()) return;
	const FBox Box=T->Bounds.GetBox();
	TArray<FVector> Cut1;
	for (const FVector& P:S->Pruned) if (Box.ComputeSquaredDistanceToPoint(P)<FMath::Square(130.)) Cut1.Add(P);
	if (!Cut1.IsEmpty()) for (int32 I=0;I<T->GetInstanceCount();I++)
		if (FTransform X;T->GetInstanceTransform(I,X,true)&&Cut1.ContainsByPredicate([&](const FVector& P){return UGenesisSave::SameTree(X.GetLocation(),P);})) {X.SetScale3D(FVector(.001));T->UpdateInstanceTransform(I,X,true,true,true);}
}

// ---- once, when the world is furnished
void UGenesisSession::FindIsland()
{
	auto* Isle=AWWIsland::Of(C);
	if (!Isle||Slot!=TEXT("Genesis_FirVale")) return;
	Isle->Taken=[this](FVector P,float Room)
	{
		for (int32 N=0;N<S->Units.Num();N++)
		{
			const double Off=FVector::DistSquaredXY(S->Units[N].Pos,P);
			if (Off<FMath::Square(double(Room+110))) return true; // and see ByRope below
			if (Off<FMath::Square(1600.)&&Bodies.IsValidIndex(N)&&Bodies[N].Body.IsValid()&&Bodies[N].Body->GetComponentsBoundingBox(true).ExpandBy(FVector(Room<100?85:Room*.5,Room<100?85:Room*.5,0)).IsInsideXY(P)) return true; // a wide machine; a patch of moss is a metre and a half across
		}
		if (Room<100&&AWWIsland::InVale(P)) // the moss of the vale leaves bare what the player looks for, and the ground that is trodden
		{
			const auto* Brook=AWWStream::Of(C,P);
			if ((Brook&&Brook->By(P,170))||InWater(P)||FVector::DistSquared2D(P,Origin)<FMath::Square(330+120*FMath::PerlinNoise2D(FVector2D(P)/260))
				||Deposits.ContainsByPredicate([&](const FGXDeposit& D){return FVector::DistSquared2D(D.Pos,P)<FMath::Square(D.Radius+60.);})
				||Lodes.ContainsByPredicate([&](const FGXLode& L){return FVector::DistSquared2D(L.Seat,P)<330.*330;})
				||Items.ContainsByPredicate([&](const FGXPickup& I){return I.Model.IsValid()&&FVector::DistSquared2D(I.Model->GetActorLocation(),P)<95*95;})
				||S->Places.ContainsByPredicate([&](const FGXBed& B){return B.Radius>0&&FVector::DistSquared2D(B.Pos,P)<FMath::Square(B.Radius*.6);})||OnTrail(P,75)) return true;
		}
		if (Lodes.ContainsByPredicate([&](const FGXLode& L){return FVector::DistSquared2D(L.Seat,P)<FMath::Square(Room<100?300.:Room+300.);})) return true;
		if (OffDrag(P)<(Room<100?95:Room+120)) return true;
		if (CanopyBox.IsValid&&CanopyBox.ExpandBy(FVector(Room<100?25:Room*.4,Room<100?25:Room*.4,0)).IsInsideXY(P)) return true;
		return Room>=200&&ByRope(P,520); // no tree grows into a cable way
	};
	Isle->OnTile=[this](UInstancedStaticMeshComponent* T){Sprout(T);};
	int32 Clay=0;
	for (int32 N=0;N<Isle->BedAt.Num();N++)
	{
		const FName Item=Isle->BedItem.IsValidIndex(N)?Isle->BedItem[N]:NAME_None;
		if (!S->Def(Item)) continue; // sand, sulfur, quartz and the rest lie there; nothing is made of them yet
		const FVector Mid=Land(FVector(Isle->BedAt[N]));
		const double Wide=Isle->BedAt[N].W;
		if (Mid.Z<-1000000) {UE_LOG(LogTemp,Error,TEXT("GENESIS island: no ground at the bed of %s"),*Item.ToString());continue;}
		FGXDeposit D{Item,Mid,float(Wide),Isle->BedRich.IsValidIndex(N)?Isle->BedRich[N]:1.f};
		D.Key=BedKey(Item,Mid);
		Deposits.Add(D);
		FRandomStream R(int32(Mid.X)^int32(Mid.Y*3));
		if (Item=="Oil") {Spawn("Seep",Mid,0,false)->SetActorTransform(LieOf(Mid,R.FRandRange(0.f,360.f),1.6f,170,0));continue;}
		const FName Look(*(TEXT("Outcrop")+Item.ToString()));
		const int32 Rim=FMath::Clamp(FMath::RoundToInt32(Wide/110),9,20);
		const bool bSoft=Item=="Clay"||Item=="Salt"||Item=="Sulfur"||Item=="Sand";
		for (int32 I=0;I<Rim;I++)
		{
			const float Size=R.FRandRange(.8f,1.8f),Turn=360.f*I/Rim+R.FRandRange(-9.f,9.f);
			const FVector P=Land(Mid+FRotator(0,Turn,0).Vector()*Wide*R.FRandRange(.94f,1.1f));
			if (P.Z<-1000000||InWater(P)) continue;
			const float Heading=Item=="Clay"?Turn+180:R.FRandRange(0.f,360.f);
			if (bSoft) {SoftBank(Item,LieOf(P,Heading,Size,150,Item=="Clay"?10:4));continue;}
			auto* Big=Spawn(Look,P-FVector(0,0,14*Size+Dip(P,85*Size)),Heading);
			Big->SetActorScale3D(FVector(Size));
			Big->Tags.Add("Rim");
		}
		if (!bSoft) continue; // these can be taken by hand too
		if (Item=="Clay") ClayAt.Add(Mid);
		for (int32 I=0;I<8;I++)
		{
			const int32 Id=Item=="Clay"?GXIsleClay+Clay*8+I:GXIsleSoft+(Item=="Salt"?0:Item=="Sulfur"?8:16)+I;
			const float Turn=R.FRandRange(0.f,360.f);
			const FVector P=Land(Mid+FRotator(0,45.f*I+R.FRandRange(-15.f,15.f),0).Vector()*R.FRandRange(90.f,420.f));
			if (P.Z>-1000000&&!S->Collected.Contains(Id)) AddPickup(Item,P+FVector(0,0,3),Item=="Clay"?3:6,Id,Turn);
		}
		Clay+=Item=="Clay";
	}
}
// What stands and lies there, a kind at each call; true when that was the last.
bool UGenesisSession::FillIsland(int32 Part)
{
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||Slot!=TEXT("Genesis_FirVale")) return true;
	switch (Part)
	{
	case 0: Ruins();return false;
	case 1: LayNotes();return false;
	case 2: LayMine();return false;
	case 3: LayTower();return false;
	case 4: LayThings();return false;
	case 5: LayAfter();return false;
	case 6: LayLodes();return false;
	default: AWWAnimal::Fetch(BeastModels);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS island: %d deposits in all, %d places, %d of them seen"),Deposits.Num(),Isle->PlaceAt.Num(),S->Seen.Num());
	return true;
}

// What lies about the places the map names, and what can still be used of it. The larger things that stand there are in the map (Tools/island_build.py).
void UGenesisSession::Ruins()
{
	struct FBit{const TCHAR* What;FVector At;FRotator Turn;float Size;}; // as in Camps()
	struct FLeft{FName Item;int32 Count;FVector2D At;}; // none of it: no longer there. It keeps its line, because the save knows them by number
	struct FSite{FName Kind;TArray<FBit> Bits;TArray<FLeft> Lying;};
	static const TArray<FSite> Sites={
		{"Mast",{{TEXT("/power_box_01/power_box_01"),{180,-190,0},{0,60,0},1},{TEXT("/metal_toolbox/metal_toolbox"),{-210,190,0},{0,25,0},1},{TEXT("/wooden_crate_02/wooden_crate_02"),{-260,-240,0},{0,10,0},1}},
			{{"Copper",12,{140,-300}},{"Cable",6,{230,-90}},{"Rope",3,{-190,-160}}}},
		{"Rig",{{TEXT("OilRig"),{0,0,-30},{4,15,7},1},{TEXT("Refinery"),{620,-340,-40},{-5,40,8},1},{TEXT("Tank"),{-520,360,-30},{0,0,-11},1},{TEXT("/portable_generator/portable_generator"),{310,280,0},{0,140,0},1},{TEXT("/old_military_crate/old_military_crate"),{-300,-260,0},{0,75,0},1},{TEXT("PipeSeg"),{260,-190,8},{0,30,0},1},{TEXT("RigNet"),{-90,640,0},{0,4,0},1},{TEXT("WageTable"),{450,330,0},{0,0,0},1}},
			{{"Gear",6,{-230,-170}},{"Plate",10,{260,120}},{"Motor",1,{360,190}}}},
		{"IceStation",{{TEXT("/wooden_crate_02/wooden_crate_02"),{640,190,0},{0,12,0},1},{TEXT("/wooden_crate_02/wooden_crate_02"),{700,280,0},{0,55,0},1},{TEXT("Windmill"),{-820,-520,-20},{-82,40,0},1}},
			{{"Coal",20,{-240,300}},{"Rope",4,{660,-190}},{"Plank",0,{120,350}}}},
		{"LakeHouse",{{TEXT("/dead_tree_trunk/dead_tree_trunk"),{580,-160,0},{0,100,0},.7f}}, // the house itself is part of the map: GX_LakeHouse
			{{"Plank",0,{480,-300}},{"Roast",0,{470,190}},{"Rope",3,{490,340}}}},
		{"ReedHuts",{{TEXT("/wooden_crate_02/wooden_crate_02"),{-170,-330,0},{0,40,0},1},{TEXT("/dead_tree_trunk/dead_tree_trunk"),{60,330,0},{0,0,0},.7f}},
			{{"Fiber",20,{-120,160}},{"Clay",12,{190,190}},{"Rope",4,{120,-260}}}},
		{"Shaft",{{TEXT("Miner"),{-63,624,-50},{12,30,14},1},{TEXT("/Lantern_01/Lantern_01"),{262,-81,0},{0,0,84},1},{TEXT("/old_military_crate/old_military_crate"),{500,-131,0},{0,33,0},1}},
			{{"IronOre",20,{304,448}},{"Plank",0,{483,77}},{"Gear",4,{560,350}}}},
		{"Wreck",{},{{"Rope",5,{300,1500}},{"Plate",6,{900,1300}},{"Cable",4,{-500,1700}}}}};
	const auto* Isle=AWWIsland::Of(C);
	// Firewood somebody else has split: maps built before 24 December still have two stacks of it.
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
		if (const UStaticMesh* M=A->GetStaticMeshComponent()->GetStaticMesh();M&&M->GetName().StartsWith(TEXT("GX_WoodPile"))) A->Destroy();
	for (int32 N=0;N<Isle->PlaceAt.Num();N++)
	{
		const FSite* Site=Sites.FindByPredicate([&](const FSite& F){return F.Kind==Isle->PlaceKind[N];});
		if (!Site) continue;
		for (const auto& Bit:Site->Bits)
		{
			const FVector Foot=Land(Isle->PlaceAt[N]+FVector(Bit.At.X,Bit.At.Y,0));
			if (Foot.Z<-1000000) continue;
			// A house stands level: its pieces share the height of its middle.
			const bool Own=*Bit.What!='/',House=Bit.At.Z>=24;
			const double Z=House?FMath::Max(Foot.Z-60,Land(Isle->PlaceAt[N]).Z):Foot.Z;
			auto* A=Spawn(Own?FName(Bit.What):FName("Cube"),FVector(Foot.X,Foot.Y,Z+Bit.At.Z),0);
			FString Folder,Mesh;
			if (!Own&&FString(Bit.What+1).Split(TEXT("/"),&Folder,&Mesh)) A->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"),*Folder,*Mesh,*Mesh)));
			A->SetActorRotation(Bit.Turn);A->SetActorScale3D(FVector(Bit.Size));
		}
		for (int32 I=0;I<Site->Lying.Num();I++)
		{
			const auto& L=Site->Lying[I];
			if (L.Count<=0) continue;
			const int32 Id=GXIsleLeft+int32(Site-Sites.GetData())*10+I;
			const FVector P=Land(Isle->PlaceAt[N]+FVector(L.At,0));
			if (P.Z>-1000000&&!S->Collected.Contains(Id)&&Model(L.Item)) AddPickup(L.Item,P+FVector(0,0,3),L.Count,Id,37.f*I);
		}
	}
}

// ---- once a second: what comes into sight goes onto the compass for good
void UGenesisSession::IsleTick()
{
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle) return;
	const FVector Me=bScout?ScoutAt:C->GetActorLocation();
	for (const auto& D:Deposits)
		if (!D.Key.IsNone()&&!S->Seen.Contains(D.Key)&&FVector::DistSquared2D(D.Pos,Me)<FMath::Square(6000.+D.Radius))
		{
			S->Seen.Add(D.Key);
			Feedback(GX("Yeni yataq: ","New deposit: ","Yeni yatak: ")+DepositName(D.Item)+(D.Rich>1?TEXT("  x2"):TEXT("")));ToastTime=5;
			C->Sound(C->UiSelect,.4f);
			return;
		}
	for (int32 N=0;N<Isle->PlaceAt.Num();N++)
		if (const FName K=Isle->PlaceKind[N];!S->Seen.Contains(K)&&FVector::DistSquared2D(Isle->PlaceAt[N],Me)<FMath::Square(K=="LampRock"?60000.:K=="FilterHouse"?900.:7000.)&&!PlaceName(K).IsEmpty())
		{
			S->Seen.Add(K);
			Feedback(PlaceName(K));ToastTime=5;
			C->Sound(C->UiSelect,.4f);
			return;
		}
}

// What the wind brings to one place: how much of heath, old wood, fen and meadow there is in its air. For the light and the sounds.
void UGenesisSession::IsleShare(FVector P,float (&Share)[4]) const
{
	static const float As[8][4]={{1,0,0,0},{0,1,0,0},{0,0,1,0},{0,0,0,1},{.7f,0,0,.3f},{1,0,0,0},{1,0,0,0},{1,0,0,0}};
	const int32 G=GroundAt(P);
	for (int32 J=0;J<4;J++) Share[J]=G<0?(J==0?.6f:J==3?.4f:0.f):As[G][J];
}

// Part of -gxeratest: a long branch and a group of stones are taken, stay taken, come back after half a day; a boulder is no pickup.
void UGenesisSession::LooseTest()
{
#if !UE_BUILD_SHIPPING
	auto* Isle=AWWIsland::Of(C);
	if (!Isle) return;
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS LOOSE ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS LOOSE FAIL: %s"),What);}};
	auto Mesh=[](const TCHAR* Path){return LoadObject<UStaticMesh>(nullptr,Path);};
	UStaticMesh* Long=Mesh(TEXT("/Game/Props/dry_branches_medium_01/StaticMeshes/SM_Branch_A.SM_Branch_A"));
	UStaticMesh* Group=Mesh(TEXT("/Game/Genesis/Found/GX_StoneGroup1/StaticMeshes/GX_StoneGroup1.GX_StoneGroup1"));
	UStaticMesh* Rock=Mesh(TEXT("/Game/Props/rock_moss_set_02/StaticMeshes/SM_Rock_08.SM_Rock_08"));
	Expect(Long&&Group&&Rock,TEXT("the models are there"));
	if (!Long||!Group||!Rock) return;
	const auto Bag=C->Inventory->GetStacks();const auto Lifted0=S->Lifted;const auto LiftedAt0=S->LiftedAt;const auto Made0=S->Made;const auto Seen0=S->Seen;
	const float Time0=S->Time;const bool Was=bEndless;
	const auto Units0=S->Units;const auto Sites0=S->Sites;S->Units.Reset();S->Sites.Reset(); // the camp of the other tests stands here
	bEndless=false;S->Lifted.Reset();S->LiftedAt.Reset();
	const FVector Me=C->GetActorLocation();
	auto Lie=[&](UStaticMesh* M,FVector Off,double Size){return Isle->Sow(M,{FTransform(FRotator(0,30,0),Land(Me+Off)+FVector(0,0,2),FVector(Size))});};
	auto Look1=[&](UInstancedStaticMeshComponent* T){FHitResult H;H.Component=T;H.Item=0;const int32 Before=Items.Num();Claim(H);return Items.Num()>Before;};
	auto Hidden=[](UInstancedStaticMeshComponent* T){FTransform At;return T->GetInstanceTransform(0,At,true)&&At.GetScale3D().GetAbsMax()<.005;};
	auto Take=[&]{Contact=Items.Last().Model.Get();Pending="Grab";Perform();Pending=NAME_None;Contact.Reset();};
	auto* A=Lie(Long,FVector(150,0,0),1.4);
	auto* B=Lie(Group,FVector(0,150,0),1.4);
	auto* D=Lie(Rock,FVector(0,-220,0),1.);
	Expect(Forage.Contains(A)&&Forage.Contains(B),TEXT("branches and stones that are set out are looked for"));
	Expect(Look1(A)&&Items.Last().Kind=="Branch"&&Hidden(A),TEXT("a branch of a metre and eighty can be picked up"));
	C->Inventory->SetStacks({{"Branch",SlotMost*PackRoom()}});
	Take();Expect(S->Lifted.IsEmpty()&&Items.Last().Kind=="Branch"&&C->Inventory->CountOf("Branch")==SlotMost*PackRoom(),TEXT("a full pack leaves it on the ground"));
	C->Inventory->SetStacks({});
	Take();Expect(C->Inventory->CountOf("Branch")==2&&S->Lifted.Num()==1&&S->LiftedAt.Num()==1,TEXT("it is taken, and the save knows it"));
	Expect(Look1(B)&&Items.Last().Kind=="Stone",TEXT("a group of small stones too"));
	LayBack(Me+FVector(5000,0,0));
	Expect(!Hidden(B)&&S->Lifted.Num()==1&&Hidden(A),TEXT("what was only looked at lies in the map again, what was taken does not"));
	Expect(Look1(B)&&!Hidden(D),TEXT("and can be looked at again"));
	Take();Expect(C->Inventory->CountOf("Stone")==3&&S->Lifted.Num()==2,TEXT("three stones from a group"));
	auto* A1=Lie(Long,FVector(150,0,0),1.4);
	Expect(Hidden(A1),TEXT("set out anew, as after loading, it is still gone"));
	Expect(!Look1(D),TEXT("a rock of more than a metre is no pickup"));
	S->Time+=10000;
	LayBack(Me);Expect(S->Lifted.Num()==2,TEXT("nothing comes back before his eyes"));
	LayBack(Me+FVector(5000,0,0));
	Expect(S->Lifted.IsEmpty()&&S->LiftedAt.IsEmpty()&&!Hidden(A1)&&!Hidden(B),TEXT("after a time it lies there again, and the save forgets it"));
	for (auto* T:{A,B,D,A1}) if (T) T->DestroyComponent();
	for (TActorIterator<AWWResourceNode> N(C->GetWorld());N;++N) if (N->Mesh->GetStaticMesh()==Rock&&FVector::DistSquared2D(N->GetActorLocation(),Me+FVector(0,-220,0))<10*10) N->Destroy(); // the rock has become one to mine
	S->Units=Units0;S->Sites=Sites0;S->Lifted=Lifted0;S->LiftedAt=LiftedAt0;S->Made=Made0;S->Seen=Seen0;S->Time=Time0;bEndless=Was;C->Inventory->SetStacks(Bag);Hush();
#endif
}

// Part of -gxeratest: the land has no holes, the beds have room, the water is where it should be and an animal finds a place to live.
void UGenesisSession::IsleTest()
{
#if !UE_BUILD_SHIPPING
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle) return;
	auto Expect=[&](bool Good,const FString& What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS ISLE ok: %s"),*What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS ISLE FAIL: %s"),*What);}};
	// Along the edge of the vale, a metre at a time: ground everywhere, and no step in it.
	int32 Gaps=0,Steps=0;double Was=0,Most=0;
	for (int32 Side=0;Side<4;Side++) for (int32 I=0;I<=520;I++)
	{
		const double Along=-ValeHalf+I*100;
		for (double Out:{-150.,150.})
		{
			const double A=ValeHalf+Out;
			const FVector P=Land(FVector(ValeX+(Side==0?A:Side==1?-A:Along),ValeY+(Side==2?A:Side==3?-A:Along),0));
			if (P.Z<-1000000) {Gaps++;continue;}
			if (Out>0&&I) {const double Step=FMath::Abs(P.Z-Was);Most=FMath::Max(Most,Step);Steps+=Step>260;}
			Was=P.Z;
		}
	}
	Expect(!Gaps&&Steps<8,FString::Printf(TEXT("the vale meets the island: %d holes, %d steps, the highest %.0f cm"),Gaps,Steps,Most));
	for (const auto& D:Deposits)
	{
		if (D.Key.IsNone()) continue;
		int32 Room=0;
		for (double X=-D.Radius;X<=D.Radius;X+=300) for (double Y=-D.Radius;Y<=D.Radius;Y+=300)
			if (X*X+Y*Y<D.Radius*D.Radius) {const FVector P=Land(D.Pos+FVector(X,Y,0));Room+=!InWater(P)&&Level(P,0,D.Item=="Oil"?Shape("OilRig"):FName("Miner"),D.Item=="Oil"?20:13);}
		Expect(Room>=8,FString::Printf(TEXT("bed %s has room for %d machines"),*D.Key.ToString(),Room));
	}
	FVector Sea=FVector(-190000,-190000,0);
	Expect(Isle->Biome(Sea)==EWWBiome::Sea&&FMath::Abs(Isle->Surface(FVector(Sea.X,Sea.Y,-3000))-Isle->SeaLevel)<120,TEXT("the corner of the map is sea"));
	for (int32 I=0;I<Isle->Lakes.Num();I++)
	{
		const FVector Mid=Land(FVector(Isle->Lakes[I]));
		Expect(Isle->Depth(Mid)>60&&InWater(Mid),FString::Printf(TEXT("lake %d is %.0f cm deep in its middle"),I,Isle->Depth(Mid)));
	}
	for (const auto& Weak:AWWStream::All(C))
	{
		const auto* Brook=Weak.Get();
		if (!Brook||AWWIsland::InVale(FVector(Brook->Path[0]))) continue;
		int32 Rows=0,Wetter=0;
		for (int32 I=10;I<Brook->Path.Num()-10;I+=25,Rows++) Wetter+=InWater(Land(FVector(Brook->Path[I])));
		Expect(Wetter>=Rows*.93,FString::Printf(TEXT("a river of %d m is wet at %d of %d places"),Brook->Path.Num(),Wetter,Rows));
	}
#endif
}
#undef GX
