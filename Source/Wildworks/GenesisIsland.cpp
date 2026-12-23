// The island round Fir Vale: its beds and what stands on them, what people left there, which of it the player has seen, and how the
// plants that AWWIsland sets out become part of the game (felled, gathered, brushed through).
#include "GenesisSession.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWStream.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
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

static constexpr int32 GXIsleClay=4100,GXIsleLeft=41000; // ids of what lies there to be picked up

FString UGenesisSession::PlaceName(FName K) const
{
	return K=="Wreck"?GX("Gəmi qalığı","Shipwreck","Gemi enkazı"):K=="Mast"?GX("Hava dirəyi","Weather mast","Hava direği"):K=="Rig"?GX("Şirkətin buruğu","Company rig","Şirket kulesi"):K=="IceStation"?GX("Buz stansiyası","Ice station","Buz istasyonu")
		:K=="Peak"?GX("Zirvə","The peak","Zirve"):K=="LakeHouse"?GX("Göl evi","Lake house","Göl evi"):K=="ReedHuts"?GX("Qamış daxmalar","Reed huts","Sazlık kulübeler"):K=="Shaft"?GX("Bağlı şaxta","Closed shaft","Kapalı maden")
		:K=="FirRing"?GX("Qoca küknarlar","Ring of old firs","Yaşlı köknarlar"):K=="LampRock"?GX("Mayak qayası","Lamp Rock","Fener kayası"):K=="StoneArch"?GX("Daş tağ","Stone arch","Taş kemer")
		:K=="Plane"?GX("Təyyarə","The plane","Uçak"):K=="ChuteBlue"?GX("Mavi paraşüt","Blue canopy","Mavi paraşüt"):K=="ChuteOrange"?GX("Narıncı paraşüt","Orange canopy","Turuncu paraşüt"):FString();
}
FString UGenesisSession::DepositName(FName K) const
{
	return K=="Stone"?GX("Daş karxanası","Stone quarry","Taş ocağı"):K=="Oil"?GX("Neft gölməçəsi","Oil seep","Petrol sızıntısı"):K=="Coal"?GX("Kömür yatağı","Coal deposit","Kömür yatağı"):K=="CopperOre"?GX("Mis yatağı","Copper deposit","Bakır yatağı")
		:K=="Clay"?GX("Gil yatağı","Clay bank","Kil yatağı"):GX("Dəmir yatağı","Iron deposit","Demir yatağı");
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

// What the air of the island carries: the thin wind of the high ground, gulls along the shore, wolves far off at night.
void UGenesisSession::IsleAir(float Dt,int32 GroundNow,float Blow,float Daylight)
{
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||Title||bFilm) return;
	Cold=FMath::FInterpTo(Cold,GroundNow==7?1.f:GroundNow==6?.5f:0.f,Dt,.3f);
	if (!WinterLoop&&Cold>.02f)
		if (auto* Wave=LoadObject<USoundBase>(nullptr,TEXT("/Game/Audio/wind_winter.wind_winter"),nullptr,LOAD_NoWarn|LOAD_Quiet)) WinterLoop=UGameplayStatics::SpawnSound2D(C,Wave,.01f,1,0,nullptr,false,false);
	if (WinterLoop) WinterLoop->SetVolumeMultiplier(FMath::Max(.001f,(Covered?.14f:.55f)*Cold*Blow));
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
	if (Has(TEXT("Branch"))||Has(TEXT("fern"))) Join(Forage);
	if (!Young1||S->Pruned.IsEmpty()) return;
	const FBox Box=T->Bounds.GetBox();
	for (const FVector& P:S->Pruned) if (Box.ComputeSquaredDistanceToPoint(P)<1)
		for (int32 I:T->GetInstancesOverlappingSphere(P,40,true))
			if (FTransform X;T->GetInstanceTransform(I,X,true)&&X.GetLocation().Equals(P,2)) {X.SetScale3D(FVector(.001));T->UpdateInstanceTransform(I,X,true,true,true);}
}

// ---- once, when the world is furnished
void UGenesisSession::FindIsland()
{
	auto* Isle=AWWIsland::Of(C);
	if (!Isle||Slot!=TEXT("Genesis_FirVale")) return;
	Isle->Taken=[this](FVector P,float Room)
	{
		for (const auto& U:S->Units) if (FMath::Square(U.Pos.X-P.X)+FMath::Square(U.Pos.Y-P.Y)<FMath::Square(double(Room+110))) return true;
		return false;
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
		if (Item=="Oil") {Spawn("Seep",Mid,R.FRandRange(0.f,360.f),false)->SetActorScale3D(FVector(1.6));continue;}
		const FName Look(*(TEXT("Outcrop")+Item.ToString()));
		const int32 Rim=FMath::Clamp(FMath::RoundToInt32(Wide/110),9,20);
		for (int32 I=0;I<Rim;I++)
		{
			const float Size=R.FRandRange(.8f,1.8f),Turn=360.f*I/Rim+R.FRandRange(-9.f,9.f);
			const FVector P=Land(Mid+FRotator(0,Turn,0).Vector()*Wide*R.FRandRange(.94f,1.1f));
			if (P.Z>-1000000&&!InWater(P)) Spawn(Look,P-FVector(0,0,14*Size),Item=="Clay"?Turn+180:R.FRandRange(0.f,360.f))->SetActorScale3D(FVector(Size));
		}
		if (Item!="Clay") continue;
		ClayAt.Add(Mid);
		for (int32 I=0;I<8;I++)
		{
			const int32 Id=GXIsleClay+Clay*8+I;
			const float Turn=R.FRandRange(0.f,360.f);
			const FVector P=Land(Mid+FRotator(0,45.f*I+R.FRandRange(-15.f,15.f),0).Vector()*R.FRandRange(90.f,420.f));
			if (P.Z>-1000000&&!S->Collected.Contains(Id)) AddPickup("Clay",P+FVector(0,0,3),3,Id,Turn);
		}
		Clay++;
	}
	Ruins();
	Isle->Settle(C->GetActorLocation());
	UE_LOG(LogTemp,Display,TEXT("GENESIS island: %d deposits in all, %d places, %d of them seen"),Deposits.Num(),Isle->PlaceAt.Num(),S->Seen.Num());
}

// What was left standing at the places the map names, and what can still be used of it. The wreck, its containers and the driftwood are in the map.
void UGenesisSession::Ruins()
{
	struct FBit{const TCHAR* What;FVector At;FRotator Turn;float Size;}; // as in Camps()
	struct FLeft{FName Item;int32 Count;FVector2D At;};
	struct FSite{FName Kind;TArray<FBit> Bits;TArray<FLeft> Lying;};
	static const TArray<FSite> Sites={
		{"Mast",{{TEXT("Tower"),{0,0,-20},{0,20,2},1.3f},{TEXT("Windmill"),{520,300,-20},{0,70,3},1},{TEXT("/power_box_01/power_box_01"),{180,-150,0},{0,60,0},1},{TEXT("/metal_toolbox/metal_toolbox"),{-210,120,0},{0,25,0},1},{TEXT("/wooden_crate_02/wooden_crate_02"),{-260,-140,0},{0,10,0},1}},
			{{"Copper",12,{140,-240}},{"Cable",6,{230,-60}},{"Rope",3,{-190,-60}}}},
		{"Rig",{{TEXT("OilRig"),{0,0,-30},{4,15,7},1},{TEXT("Refinery"),{620,-340,-40},{-5,40,8},1},{TEXT("Tank"),{-520,360,-30},{0,0,-11},1},{TEXT("/portable_generator/portable_generator"),{310,280,0},{0,140,0},1},{TEXT("/old_military_crate/old_military_crate"),{-300,-260,0},{0,75,0},1},{TEXT("PipeSeg"),{260,-190,8},{0,30,0},1}},
			{{"Gear",6,{-230,-170}},{"Plate",10,{260,120}},{"Motor",1,{360,190}}}},
		{"IceStation",{{TEXT("Base"),{0,0,24},{0,0,0},1},{TEXT("Base"),{300,0,24},{0,0,0},1},{TEXT("Wall"),{-150,0,24},{0,0,0},1},{TEXT("Wall"),{450,0,24},{0,0,0},1},{TEXT("Wall"),{0,-150,24},{0,90,0},1},{TEXT("Window"),{300,-150,24},{0,90,0},1},{TEXT("DoorFrame"),{0,150,24},{0,90,0},1},{TEXT("Wall"),{300,150,24},{0,90,0},1},
			{TEXT("Roof"),{0,0,324},{0,0,0},1},{TEXT("Roof"),{300,0,324},{0,0,0},1},{TEXT("Bed"),{340,60,24},{0,90,0},1},{TEXT("/Lantern_01/Lantern_01"),{60,-90,24},{0,0,0},1},{TEXT("/wooden_crate_02/wooden_crate_02"),{390,-90,24},{0,12,0},1},{TEXT("Windmill"),{-620,380,-20},{-82,40,0},1}},
			{{"Coal",20,{-240,260}},{"Rope",4,{-260,80}},{"Plank",10,{120,320}}}},
		{"LakeHouse",{{TEXT("Base"),{0,0,24},{0,0,0},1},{TEXT("Base"),{0,300,24},{0,0,0},1},{TEXT("Wall"),{-150,0,24},{0,0,0},1},{TEXT("Window"),{-150,300,24},{0,0,0},1},{TEXT("DoorFrame"),{150,0,24},{0,0,0},1},{TEXT("Window"),{150,300,24},{0,0,0},1},{TEXT("Wall"),{0,-150,24},{0,90,0},1},{TEXT("Wall"),{0,450,24},{0,90,0},1},
			{TEXT("Roof"),{0,0,324},{0,0,0},1},{TEXT("Bench"),{-60,320,24},{0,0,0},1},{TEXT("Campfire"),{520,120,0},{0,0,0},1},{TEXT("/dead_tree_trunk/dead_tree_trunk"),{560,-160,0},{0,100,0},.7f}},
			{{"Plank",14,{330,-120}},{"Roast",3,{420,40}},{"Rope",3,{300,240}}}},
		{"ReedHuts",{{TEXT("Bed"),{240,-160,0},{0,115,0},1},{TEXT("Bed"),{-220,260,0},{0,20,0},1},{TEXT("Campfire"),{0,0,0},{0,0,0},1},{TEXT("/wooden_crate_02/wooden_crate_02"),{-310,-120,0},{0,40,0},1},{TEXT("/dead_tree_trunk/dead_tree_trunk"),{60,320,0},{0,0,0},.7f}},
			{{"Fiber",20,{-240,-40}},{"Clay",12,{160,160}},{"Rope",4,{120,-260}}}},
		{"Shaft",{{TEXT("Miner"),{260,120,-50},{12,30,14},1},{TEXT("Beam"),{-120,40,-10},{0,0,0},1},{TEXT("OutcropStone"),{-260,120,-20},{0,20,0},2.2f},{TEXT("OutcropStone"),{-330,-160,-20},{0,130,0},2.6f},{TEXT("OutcropIronOre"),{-160,-320,-20},{0,60,0},1.6f},{TEXT("/Lantern_01/Lantern_01"),{40,-90,0},{0,0,84},1},{TEXT("/old_military_crate/old_military_crate"),{190,-230,0},{0,33,0},1}},
			{{"IronOre",20,{60,-250}},{"Plank",8,{260,-90}},{"Gear",4,{140,-140}}}},
		{"Wreck",{},{{"Rope",5,{300,1500}},{"Plate",6,{900,1300}},{"Cable",4,{-500,1700}}}}};
	const auto* Isle=AWWIsland::Of(C);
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
	const FVector Me=C->GetActorLocation();
	for (const auto& D:Deposits)
		if (!D.Key.IsNone()&&!S->Seen.Contains(D.Key)&&FVector::DistSquared2D(D.Pos,Me)<FMath::Square(6000.+D.Radius))
		{
			S->Seen.Add(D.Key);
			Feedback(GX("Yeni yataq: ","New deposit: ","Yeni yatak: ")+DepositName(D.Item)+(D.Rich>1?TEXT("  x2"):TEXT("")));ToastTime=5;
			C->Sound(C->UiSelect,.4f);
			return;
		}
	for (int32 N=0;N<Isle->PlaceAt.Num();N++)
		if (const FName K=Isle->PlaceKind[N];!S->Seen.Contains(K)&&FVector::DistSquared2D(Isle->PlaceAt[N],Me)<FMath::Square(K=="LampRock"?60000.:7000.)&&!PlaceName(K).IsEmpty())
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

// Part of -gxeratest: the land has no holes, the beds have room, the water is where it should be and an animal finds a place to live.
void UGenesisSession::IsleTest()
{
#if !UE_BUILD_SHIPPING
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle) return;
	auto Expect=[&](bool Good,const FString& What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS ISLE ok: %s"),*What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS ISLE FAIL: %s"),*What);}};
	// Along the edge of the vale, a metre at a time: ground everywhere, and no step in it.
	int32 Holes=0,Steps=0;double Was=0,Most=0;
	for (int32 Side=0;Side<4;Side++) for (int32 I=0;I<=520;I++)
	{
		const double Along=-ValeHalf+I*100;
		for (double Out:{-150.,150.})
		{
			const double A=ValeHalf+Out;
			const FVector P=Land(FVector(ValeX+(Side==0?A:Side==1?-A:Along),ValeY+(Side==2?A:Side==3?-A:Along),0));
			if (P.Z<-1000000) {Holes++;continue;}
			if (Out>0&&I) {const double Step=FMath::Abs(P.Z-Was);Most=FMath::Max(Most,Step);Steps+=Step>260;}
			Was=P.Z;
		}
	}
	Expect(!Holes&&Steps<8,FString::Printf(TEXT("the vale meets the island: %d holes, %d steps, the highest %.0f cm"),Holes,Steps,Most));
	for (const auto& D:Deposits)
	{
		if (D.Key.IsNone()) continue;
		int32 Room=0;
		for (double X=-D.Radius;X<=D.Radius;X+=300) for (double Y=-D.Radius;Y<=D.Radius;Y+=300)
			if (X*X+Y*Y<D.Radius*D.Radius) {const FVector P=Land(D.Pos+FVector(X,Y,0));Room+=!InWater(P)&&Level(P,0,D.Item=="Oil"?"OilRig":"Miner",D.Item=="Oil"?20:13);}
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
