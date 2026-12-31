#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "GenesisScene.h"
#include "GenesisTables.h"
#include "GenesisCards.h"
#include "GenesisBuilder.h"
#include "GenesisNeeds.h"
#include "GenesisLearn.h"
#include "GenesisFelt.h"
#include "GenesisLobby.h"
#include "GenesisStove.h"
#include "WWDiary.h"
#include "WWLoading.h"
#include "PipelineStateCache.h"
#include "GenesisCoop.h"
#include "WWText.h"
#include "Async/Async.h"
#include "HAL/FileManager.h"
#include "ImageUtils.h"
#include "Misc/Paths.h"
#include "Engine/Texture2D.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "WWSound.h"
#include "Sound/SoundBase.h"
#include "WWSettings.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundWave.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "Engine/TargetPoint.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Blueprint/WidgetLayoutLibrary.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Components/WidgetComponent.h"

TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count);

UGenesisSession::UGenesisSession():Builder(MakeShared<FGXBuilder>(*this)),Tables(MakeShared<FGXTables>(*this)),Care(MakeShared<FGXNeeds>(*this)),Parlour(MakeShared<FGXParlour>(*this)),Stove(MakeShared<FGXStove>(*this)),Lobby(MakeShared<FGXLobby>(*this)),Felt(MakeShared<FGXFelt>(*this)),Lore(MakeShared<FGXLearn>(*this)),Story(MakeShared<FGXScene>(*this)),Signal(MakeShared<FGXSignal>(*this)) {}
FString UGenesisSession::Tr(const TCHAR* Az,const TCHAR* En,const TCHAR* Turkish) const
{
	const int32 L=UWWUserSettings::Get()->Language;
	return L==1?Az:L==2?Turkish:En;
}
FString UGenesisSession::Name(FName K) const
{
	const auto* D=S->Def(K);
	return D?Tr(*D->Title,*D->English,*D->Turkish):Lore->Called(K);
}
FString UGenesisSession::Cost(const FGenesisDef& D) const
{
	FString Result;
	for (auto I:D.Cost)
		Result+=FString::Printf(TEXT("%s %d/%d    "),*Name(I.Item),Has(I.Item),I.Count);
	if (!D.Requires.IsNone()) Result+=TEXT(" / ")+Name(D.Requires);
	return Result;
}

UStaticMesh* UGenesisSession::Model(FName K)
{
	if (K.IsNone()) return nullptr;
	if (auto* M=Models.Find(K)) return M->Get();
	const FWWStep Step1(TEXT("a model read"));
	if (const FString Word=K.ToString();Word.StartsWith(TEXT("TrailBranch"))&&Word.Len()==12) // four of them, broken off and grown over with moss
	{
		const FString Wild=TEXT("GX_WoodWild")+Word.Right(1);
		auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"),*Wild,*Wild,*Wild),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Mesh) return Model("TrailBranch"); // not brought in yet
		Models.Add(K,Mesh);
		return Mesh;
	}
	if (K=="Torch"||K=="ClayLamp"||K=="FluePipe"||K=="FlueCollar"||K=="FlueCap") // light for the house and the pipe of its kiln (Art/blender/lights.py)
	{
		const FString Its=K=="Torch"?FString(TEXT("WallTorch")):K.ToString();
		auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),*Its,*Its,*Its),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Mesh&&(K=="Torch"||K=="ClayLamp")) Mesh=Model("Lantern"); // not brought in yet
		return Models.Add(K,Mesh).Get();
	}
	if (K=="Receiver"||K=="Radio"||K=="RadioCrank"||K=="OldBox"||K=="Antenna"||K.ToString().StartsWith(TEXT("Reader"))) // what the story brings (Art/blender/story.py)
	{
		const FString Its=K.ToString();
		auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),*Its,*Its,*Its),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Mesh&&(K=="Radio"||K=="Reader")) Mesh=Model("Receiver"); // not brought in yet
		if (!Mesh&&K=="Antenna") Mesh=Model("Pole");
		if (!Mesh&&K=="OldBox") Mesh=Model("Switch");
		return Models.Add(K,Mesh).Get();
	}
	if (const FString Word=K.ToString();Word.StartsWith(TEXT("BigHouse"))||K=="HouseInnerDoor"||K=="ClockHour"||K=="ClockMinute") // his house as it is built now (Art/blender/homestead.py); the small one stays in older saves
		return Models.Add(K,LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),*Word,*Word,*Word),nullptr,LOAD_NoWarn|LOAD_Quiet)).Get();
	if (const FString Word=K.ToString();Word.StartsWith(TEXT("Hang"))||Word.StartsWith(TEXT("Skewer"))||Word.StartsWith(TEXT("FishStick"))||K=="JerkyHand"||K=="JerkyBite"||K=="MeatHand") // what hangs on the trunks, and food on a stick (Art/blender/meal.py); none of them is a must
		return Models.Add(K,LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),*Word,*Word,*Word),nullptr,LOAD_NoWarn|LOAD_Quiet)).Get();
	if (K=="PressBig"||K=="PressRam"||K=="PressGuard") // the big press as it was built anew (Art/blender/modern.py), once all three of its pieces are there
	{
		auto Piece=[](const TCHAR* Of){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Works/GX_PressNew%s/StaticMeshes/GX_PressNew%s.GX_PressNew%s"),Of,Of,Of),nullptr,LOAD_NoWarn|LOAD_Quiet);};
		UStaticMesh* const Anew[]={Piece(TEXT("")),Piece(TEXT("Ram")),Piece(TEXT("Guard"))};
		if (Anew[0]&&Anew[1]&&Anew[2]) return Models.Add(K,Anew[K=="PressBig"?0:K=="PressRam"?1:2]).Get();
	}
	if (const FString Word=K.ToString();Word.StartsWith(TEXT("Lode"))||Word.EndsWith(TEXT("Big"))||Word.StartsWith(TEXT("Big"))||K=="AssemblerBigCell"||K=="MinerHead"||K=="MinerAuger"||K=="MinerWheel"||K=="PressRam"||K=="PressGuard"||K=="SmelterStream"||K=="SmelterBars"||K=="SmelterGate"||(Word.StartsWith(TEXT("FuelGen"))&&K!="FuelGen")||(Word.StartsWith(TEXT("CoalGen"))&&K!="CoalGen")||Word.StartsWith(TEXT("BioGen"))||K=="BurnerWheel"||K=="BurnerRun"||(Word.StartsWith(TEXT("Fusion"))&&K!="Fusion")||(Word.StartsWith(TEXT("Battery"))&&K!="Battery"&&K!="BatteryS"&&K!="BatteryH")||K=="OilCrank"||K=="OilArms"||K=="OilRod"||K=="LiftFoot"||K=="LiftHead"||K=="ColumnHead"||K=="ColumnFoot"||Pieces().ContainsByPredicate([&](const FGXPiece& P){return P.Look==K;})) // beds of rock and the miner on them, the large machines and what moves the beam of the oil well (GenesisLodes.cpp), the ends of a lift and of the column of a deck; none of them is a must
		return Models.Add(K,LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/%s/GX_%s/StaticMeshes/GX_%s.GX_%s"),Word.StartsWith(TEXT("Lode"))?TEXT("Found"):TEXT("Works"),*Word,*Word,*Word),nullptr,LOAD_NoWarn|LOAD_Quiet)).Get();
	static const bool Free=FParse::Param(FCommandLine::Get(),TEXT("wwmannequin")); // dev: pictures anyone may look at show none of the bought models
	if (Free&&K.ToString().StartsWith(TEXT("Trail"))) return Model(K=="TrailStone"?FName("Stone"):K=="TrailLeaf"?FName("Leaf"):FName("Wood"));
	FString Path=TEXT("/Game/Genesis/FieldKit/StaticMeshes/GX_")+K.ToString();
	if (K=="Open"||K=="Grip"||K=="Forearm") // the first pair of hands (Art/blender/hands.py), from before there was a body: the public game goes without (docs/ASSET_LICENSES.md)
		return Models.Add(K,LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Hands/StaticMeshes/GX_%s.GX_%s"),*K.ToString(),*K.ToString()),nullptr,LOAD_NoWarn|LOAD_Quiet)).Get();
	if (K=="Cube"||K=="Cylinder"||K=="Sphere") Path=TEXT("/Engine/BasicShapes/")+K.ToString();
	if(K=="TrailStone")Path=TEXT("/Game/Megascans/3D_Assets/SmallStonesPack/SM_SmallStonesPack_03");
 if(K=="TrailLeaf")Path=TEXT("/Game/Megascans/3D_Plants/DeadLeaves/SM_DeadLeaves_02");
 if(K=="TrailBranch")Path=TEXT("/Game/Megascans/3D_Assets/WoodenSticksAndTwigs/SM_WoodenSticksAndTwigs_04");
 if(K=="Campfire"||K=="Bed"||K=="Lamp"||K=="Flame"||K=="Seep")Path=TEXT("/Game/Genesis/CampKit/StaticMeshes/GX_")+K.ToString();
	// The factory kit (Art/blender/factory.py) takes the place of the old plain models, one by one as it grows.
	static const TSet<FName> Factory={"Platform","Ramp","Column","BeltSeg","BeltLeg","LiftSeg","PipeSeg","PipeLeg","PipeRise","WireSeg","Plug","Windmill","Rotor","Miner","Drill","OilRig","Beam",
		"FuelGen","CoalGen","Bio","Smelter","Press","Pump","Refinery","Pole","Tower","Socket","Switch","Battery","Assembler","Server","Splitter","Merger","Kiln","Stone","Clay","IronOre","CopperOre","Coal","Copper","Ingot","Plate","Gear",
		"Cable","Motor","Filter","Concrete","Plastic","Silicon","Circuit","Computer","NeuralChip","Model","Biomass","Plank","Wood","Rope","Fuel","Oil","Water","Base","Wall","Window","Door","DoorFrame","OutcropStone","OutcropIronOre","OutcropCopperOre","OutcropCoal","Floor","Roof","Stairs","Station"};
	if(Factory.Contains(K))Path=TEXT("/Game/Genesis/Factory/StaticMeshes/GX_")+K.ToString();
	static const TSet<FName> Fields={"Sorter","DronePort","Drone","Blades","Trap","Meat","Roast","Berry","Tank","Booster","Fusion","Synth","Seed","Forester","Grab","Wood"}; // the newest pieces of that kit, brought in by themselves
	if(Fields.Contains(K))Path=TEXT("/Game/Genesis/Field/StaticMeshes/GX_")+K.ToString();
	// Put together from scans and photographs (Art/blender/found.py): they go before all of these.
	static const TSet<FName> Scanned={"Branch","Leaf","Fiber","Stone","Clay","IronOre","CopperOre","Coal","Rope","Berry","Meat","Roast","Burnt","Fish","FishRoast","FishBurnt","FishTrap","CableTower","CableCabin","TruckStop","Truck","TruckWheel","OutcropSulfur","OutcropSalt","OutcropSand","Sulfur","Salt","Sand","Glass","DriedMeat","SaltRack","SaltRackFull","Greenhouse","GreenhouseCrop1","GreenhouseCrop2","GreenhouseCrop3","BatteryS","TruckCrate1","TruckCrate2","TruckCrate3","TruckOre","TruckOreFull","Concrete","Biomass","Water","Oil","Fuel","Computer","Kiln","Trap","Campfire","Bed","CookPot","Embers","Bottle","Blanket","BlanketRoll","DryRack","Raft","Rowboat","Wood","Plank","Copper","Ingot","Cable","Plastic","Silicon","Circuit","NeuralChip","Model","Seed","Platform","Ramp","Station",
		"OutcropStone","OutcropIronOre","OutcropCopperOre","OutcropCoal","OutcropClay","OutcropQuartz","OutcropTitanium","Quartz","Titanium","Bench","Chest","Solar","Hide","Coat","Bag","Note","NoteOrange","RigNet","WageTable","Plate","Gear","Motor","Filter","Column","Lantern",
		"Base","Wall","Window","Door","DoorFrame","Floor","Roof","RoofSlope","RoofPeak","RoofRidge","RoofBack","Footing","GableSlope","GablePeak","Stairs","Pole","Socket","Battery","LiftSeg","PipeSeg","PipeLeg","PipeRise","Splitter","Merger","PlayerHouse","PlayerHouseDoor","PlayerHousePanes"};
	// The belts (Tools/works_import.py). Where they have not been brought in, the old piece does it all: legs of one height, no drive.
	if (K=="BeltTray"||K=="Container"||K=="HandRadio"||K.ToString().StartsWith(TEXT("Heap"))||K.ToString().StartsWith(TEXT("RadioDigit"))) // a crate stands for the container until it has been brought in; without the tray, ore lies on the belt itself
	{
		auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),*K.ToString(),*K.ToString(),*K.ToString()),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Mesh&&K=="Container") Mesh=Model("Chest");
		Models.Add(K,Mesh);
		return Mesh;
	}
	static const TSet<FName> Belts={"BeltSeg","BeltLeg","BeltLegS","BeltLegL","BeltDrive"};
	if (Belts.Contains(K))
	{
		auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Belts/StaticMeshes/GX_%s.GX_%s"),*K.ToString(),*K.ToString()),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (Mesh||(K!="BeltSeg"&&K!="BeltLeg")) {Models.Add(K,Mesh);return Mesh;}
	}
	if (K=="Battery"||K=="BatteryS"||K=="BatteryH") if (auto* Mesh=Model("BatteryHBig")) {Models.Add(K,Mesh);return Mesh;} // the small blue one from before there were large machines, in an old save: the steel case of the house battery fits its place
	// The machines and joints of rolled steel (Art/blender/works.py, the same script), as far as they have been made.
	static const TSet<FName> Works={"Miner","Drill","Press","Smelter","Assembler","Splitter","Merger","Sorter","LiftSeg","FuelGen","CoalGen","Bio","Pump","Booster","Tank","OilRig","Beam","Switch","Server","Refinery","Windmill","Rotor","Tower","Forester","Grab","DronePort","Drone","Blades","Synth","Fusion","Battery","BatteryS","Burner","Platform","Ramp","Column"};
	if (Works.Contains(K))
		if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Works/GX_%s/StaticMeshes/GX_%s.GX_%s"),*K.ToString(),*K.ToString(),*K.ToString()),nullptr,LOAD_NoWarn|LOAD_Quiet)) {if (K=="Tower") TowerWire=2140;Models.Add(K,Mesh);return Mesh;}
	// The machines with real paint and rust (Tools/machines_import.py), where they have been brought in.
	static const TSet<FName> Painted={"Assembler","Beam","BeltLeg","BeltSeg","Bio","Blades","Booster","CoalGen","Drill","Drone","DronePort","Forester","FuelGen","Fusion","Grab","Miner",
		"OilRig","Plug","Press","Pump","Refinery","Rotor","Server","Smelter","Sorter","Switch","Synth","Tank","Tower","Windmill"};
	if (Painted.Contains(K))
		if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Machines/StaticMeshes/GX_%s.GX_%s"),*K.ToString(),*K.ToString()),nullptr,LOAD_NoWarn|LOAD_Quiet))
		{
			if (K=="Tower") TowerWire=2140; // that one is twenty-two metres high
			Models.Add(K,Mesh);
			return Mesh;
		}
	if (Scanned.Contains(K))
		if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),*K.ToString(),*K.ToString(),*K.ToString()))) {Models.Add(K,Mesh);return Mesh;}
	if (K=="Burner"||K=="Solar") return Model("Bio"); // until its own body has been brought in
	if (K=="Bench") Path=TEXT("/Game/Props/WoodenTable_03/StaticMeshes/WoodenTable_03");
	if (K=="Chest") Path=TEXT("/Game/Props/old_military_crate/StaticMeshes/old_military_crate");
	if(K=="Hammer")Path=TEXT("/Game/Genesis/Found/GX_HandHammer/StaticMeshes/GX_HandHammer");
 if (K=="Axe") return C->AxeMesh;
	if (K=="Pick") return C->PickaxeMesh;
	if (UGenesisSave::IsBelt(K)||K=="Wire") return Model("Cable");
	if (K=="BeltEnd") return Model(Model("BeltLegS")?"BeltLegS":"BeltLeg");
	if (K=="Air") return Model("Drone");
	if (K=="Ropeway") return Model("CableCabin");
	UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*(Path+TEXT(".")+FPaths::GetCleanFilename(Path)));
	if (!Mesh&&Factory.Contains(K)) Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/FieldKit/StaticMeshes/GX_%s.GX_%s"),*K.ToString(),*K.ToString())); // the older plain one
	if (!Mesh) UE_LOG(LogTemp, Error,TEXT("Genesis missing mesh %s"),*Path);
	Models.Add(K,Mesh);
	return Mesh;
}
// Where the crank of the radio turns, in the radio's own measure: on its right side.
FVector UGenesisSession::CrankPin()
{
	if (const auto* Own=Model("Radio");Own&&Own->GetName()==TEXT("GX_Radio")) return FVector(-1.4,-12.6,8.5);
	const auto* Mesh=Model("Radio");
	if (!Mesh) return FVector::ZeroVector;
	const FBox Its=Mesh->GetBoundingBox();
	return FVector(Its.GetCenter().X,Its.Max.Y,Its.GetCenter().Z);
}
AStaticMeshActor* UGenesisSession::Spawn(FName K,FVector P,float Heading,bool Solid)
{
	AStaticMeshActor* A=C->GetWorld()->SpawnActor<AStaticMeshActor>(P,FRotator(0,Heading,0));
	auto* M=A->GetStaticMeshComponent();
	M->SetMobility(EComponentMobility::Movable);
	M->SetStaticMesh(Model(K));
	M->SetGenerateOverlapEvents(false);
	M->SetCollisionProfileName(Solid?"BlockAll":"NoCollision");
	if (!Solid) M->SetCastShadow(false);
	return A;
}
void UGenesisSession::Color(UStaticMeshComponent* M,FLinearColor Tint,int32 Index)
{
	auto* Mat=LoadObject<UMaterialInterface>(nullptr,Index>0?TEXT("/Game/Genesis/M_Signal.M_Signal"):TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")); // a lamp shines
	auto* MID=UMaterialInstanceDynamic::Create(Mat,M);
	MID->SetVectorParameterValue("Color",Tint);
	M->SetMaterial(Index,MID);
}
void UGenesisSession::SkipUnits(FCollisionQueryParams& Q) const
{
	for (const auto& V:Bodies) for (const auto& A:{V.Body,V.Part,V.Light}) if (A.IsValid()) Q.AddIgnoredActor(A.Get());
}
FVector UGenesisSession::Land(FVector P) const
{
	FHitResult Hit;
	FCollisionQueryParams Q; Q.bTraceComplex=true;
	FVector D(0,0,18000);
	if (Ground) return Ground->LineTraceComponent(Hit,P+D,P-D,Q)?Hit.ImpactPoint:FVector(P.X,P.Y,-20000);
	// No terrain mesh: whatever solid thing lies under the point, looked for from 15 m above the camp's height so that
	// a point under a cliff overhang still lands on the ground and not on the cliff top. A miss is far below any map.
	// What the player built is left out, or after a reload the things under a house would lie on its roof.
	Q.AddIgnoredActor(C); SkipUnits(Q);
	// The hills of Fir Vale stand higher than that, and nothing hangs over its ground.
	auto Down=[&]{return C->GetWorld()->LineTraceSingleByChannel(Hit,FVector(P.X,P.Y,Origin.Z+(AWWIsland::Of(C)?32000:Slot==TEXT("Genesis_FirVale")?9000:1500)),FVector(P.X,P.Y,Origin.Z-(AWWIsland::Of(C)?12000:6000)),ECC_WorldStatic,Q);};
	bool bLand=Down();
	for (int32 N=0;N<4&&bLand;N++) // a trunk stops this ray as it stops a man, and what is laid out there would stand on its top
	{
		const auto* Tree=Cast<AWWResourceNode>(Hit.GetActor());
		if (!Tree||Tree->Item!="Wood") break;
		Q.AddIgnoredActor(Tree);bLand=Down();
	}
	return bLand?Hit.ImpactPoint:FVector(P.X,P.Y,-2000000);
}
double UGenesisSession::Dip(FVector P, double Reach) const
{
	double Low=0;
	for (int32 I=0;I<6;I++)
		if (const double Z=Land(P+FRotator(0,60.f*I,0).Vector()*Reach).Z;Z>P.Z-Reach*2) Low=FMath::Max(Low,P.Z-Z);
	return FMath::Min(Low,Reach*.6);
}
FTransform UGenesisSession::LieOf(FVector P, float Heading, float Size, float Reach, float Sink) const
{
	const double Far=Reach*Size;
	double Ring[16],East=0,South=0,Hang=0;
	for (int32 I=0;I<16;I++) // the edge, and halfway to it
	{
		const FVector Out=FRotator(0,45.f*(I%8),0).Vector()*(I<8?Far:Far*.5);
		Ring[I]=Land(P+Out).Z-P.Z;
		if (FMath::Abs(Ring[I])>Far*1.5) Ring[I]=0; // off a cliff, or up on something
		if (I<8) {East+=Out.X*Ring[I]/(4*Far*Far);South+=Out.Y*Ring[I]/(4*Far*Far);}
	}
	const FVector Up=FVector(-East,-South,1).GetSafeNormal();
	for (int32 I=0;I<16;I++)
	{
		const FVector Out=FRotator(0,45.f*(I%8),0).Vector()*(I<8?Far:Far*.5);
		Hang=FMath::Max(Hang,East*Out.X+South*Out.Y-Ring[I]);
	}
	return FTransform(FQuat::FindBetweenNormals(FVector::UpVector,Up)*FRotator(0,Heading,0).Quaternion(),P-Up*(Sink*Size+FMath::Min(Hang,Far*.35)),FVector(Size));
}
// Clay, sand and the like give way to a pickaxe whatever their size; a rock of that size is work for a miner.
AWWResourceNode* UGenesisSession::SoftBank(FName Item, const FTransform& At)
{
	auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	N->Mesh->SetStaticMesh(Model(*(TEXT("Outcrop")+Item.ToString())));
	N->Item=Item; N->RequiredTool=EWWTool::Pickaxe; N->Hits=6; N->YieldPerHit=2;
	N->FinishSpawning(At);
	if (Item=="Clay") ClayBanks.Add(N);
	return N;
}
// The files are written aside, one save after the other: a big world takes long enough to be felt.
static TFuture<bool>& GXWriting=*new TFuture<bool>; // never taken apart, as GXPictured
static bool GXWritten() // waits for the one under way; did it go well?
{
	if (!GXWriting.IsValid()) return true;
	const bool Good=GXWriting.Get();
	GXWriting=TFuture<bool>();
	return Good;
}
bool UGenesisSession::Save(bool Wait,const TCHAR* Aside,int32 To)
{
	if (bGuest) {FGXCoop::Get().Me();return true;} // the friend's PC keeps it
	if (!bReady||NoSave||Title||!S||!IsValid(C->Inventory)) return false;
	const FWWStep Step1(TEXT("saving"));
	if (!To) To=SlotNo;
	const bool Own=!*Aside&&To==SlotNo;
	S->Bag=C->Inventory->GetStacks();
	S->Location=S->Down?SafePlace():C->bSwim&&!C->Stood.IsZero()?C->Stood:Above(C->GetActorLocation()+FVector(0,0,C->Stoop)); // nobody wakes in deep water, nor ankle-deep in a deck
	S->View=S->Down?S->SavedView:bGetsReady&&ReadyFrom>0?ReadyView:C->Controller?C->GetControlRotation():C->Camera->bUsePawnControlRotation?C->Camera->GetComponentRotation():C->GetActorRotation(); // when the window is closed the controller is gone first, and the look it kept with it; the body knows only the way it faces, the camera also how high it looked
	S->View.Roll=0;
	S->Version=UGenesisSave::Newest;
	TArray<uint8> Out;
	if (!UGameplayStatics::SaveGameToMemory(S,Out)) {SaveFails(TEXT("the world could not be put into one piece"),Own);return false;}
	bool Good=GXWritten(); // the one before: only the game that is played, in its own place, is not waited for
	bSaveBad|=!Good;
	// An older game could still open the one from before the choice, and would then write over this one.
	for (const int32 N:{SlotNo,To})
		if (!RenewSave(SlotFile(Slot,N)+TEXT("_BeforeDeparture"),S->Catalog))
		{
			SaveFails(TEXT("the copy from before the departure could not be made new"),Own);
			return false;
		}
	if (Wait||*Aside||!Good) WWNote(TEXT("saved%s: place %d, %d kB, the one before it %s"),*Aside?TEXT(" aside"):TEXT(""),To,Out.Num()/1024,Good?TEXT("is written"):TEXT("COULD NOT BE WRITTEN"));
	GXWriting=Async(EAsyncExecution::ThreadPool,[Out=MoveTemp(Out),File=SlotFile(Slot,To)+Aside]()
	{
		return WriteSave(File,Out);
	});
	if (Wait)
	{
		const bool There=GXWritten();
		Good=There&&(Good||Own); // the same game in the same place: what the one before missed is in this one
		if (Own&&There) bSaveBad=bUnsaved=false;
	}
	if (!Good) SaveFails(SaveStop,Own);
	if (Own) SinceSave=0;
	return Good;
}
void UGenesisSession::SaveFails(const TCHAR* Why,bool Own)
{
	bTellSave=false;
	bSaveBad|=Own;
	WWNote(TEXT("SAVING FAILED: %s"),Why);
	Feedback(Tr(TEXT("Saxlanılmadı. Diskə yazmaq alınmadı, orada yer olub-olmadığına bax"),TEXT("Not saved. The disk could not be written to, see whether there is room on it"),TEXT("Kaydedilemedi. Diske yazılamadı, yer olup olmadığına bak")));ToastTime=8;
}
void UGenesisSession::SaveTick()
{
	if (!GXWriting.IsValid()||!GXWriting.IsReady()) return;
	const bool Told=bTellSave;
	bTellSave=false;
	if (!GXWritten()) {SaveFails(SaveStop,true);return;}
	bSaveBad=bUnsaved=false;
	if (Told) Feedback(Tr(TEXT("Avtomatik saxlanıldı"),TEXT("Saved automatically"),TEXT("Otomatik kaydedildi")));
}
void UGenesisSession::Begin(AWWCharacter* Owner)
{
	const FWWStep Step1(TEXT("the world's beginning"));
	GXWritten(); // the map before this one may still be writing
	C=Owner;
	Stillness(false); // it may have been left in the four seconds without a sound
	const TCHAR* Cmd=FCommandLine::Get();
	auto Arg=[&](const TCHAR* Key){return FParse::Param(Cmd,Key);};
	TestWeather=Arg(TEXT("gxweather"));
	ShowFPS=Arg(TEXT("gxfps"));
	const bool Factory=Arg(TEXT("gxfactory"));
	NoSave=Factory||TestWeather||Arg(TEXT("gxtest"))||FCString::Strifind(Cmd,TEXT("-wwshot="));
	const FString Level=UGameplayStatics::GetCurrentLevelName(C);
	Map=Level==TEXT("Desert")?1:(Level==TEXT("Plains")||Level==TEXT("FirVale")||Level==TEXT("Island"))?2:0; // 2: the flat landscape of Tools/build_plains.py, laid out by hand in the editor
	bSettings=FCString::Strifind(Cmd,TEXT("-wwmenurow="))!=nullptr; // dev: that row is one of the settings
	Slot=Arg(TEXT("gxnew"))?TEXT("Genesis_Test"):Level==TEXT("ElectricDreams_Env")?TEXT("Genesis_Dreams"):Level==TEXT("FirVale")||Level==TEXT("Island")?TEXT("Genesis_FirVale"):Map==2?TEXT("Genesis_Plains"):Map?TEXT("Genesis_Desert"):TEXT("Genesis");
	// The game opens on the title screen; choosing there reloads the map with ?gxplay (and ?gxfresh for a new game).
	const FURL& URL=C->GetWorld()->URL;
	if (!URL.HasOption(TEXT("gxplay")) && !Factory && !TestWeather && !Arg(TEXT("gxtest")) && !Arg(TEXT("gxnew")) && !Arg(TEXT("gxkit")) && !Arg(TEXT("gxskip"))) Title=1;
	FParse::Value(Cmd,TEXT("gxtitle="),Title); // dev: open on a given title screen
	Wolf=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/Wolf.Wolf"));
	HealthBar=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/Vitals.Vitals"));
	SiteKit[0]=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/SiteKit0.SiteKit0"));
 SiteKit[1]=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/SiteKit1.SiteKit1"));
 CraftActions=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/CraftActions.CraftActions"));
	Loot=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/Loot.Loot"));
	Kit=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/Kit.Kit"));
	Forest=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/Rainforest.Rainforest"));
	BuildSupplies=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/Field/BuildSupplies.BuildSupplies"));
	auto* Book=LoadObject<UGenesisCatalog>(nullptr,TEXT("/Game/Genesis/Catalog.Catalog"));
	if (!Book) { UE_LOG(LogTemp,Error,TEXT("Genesis catalog missing")); return; }
	SlotNo=FMath::Clamp(FCString::Atoi(URL.GetOption(TEXT("gxslot="),TEXT("1"))),1,SlotCount);
	const FString File=SlotFile(Slot,SlotNo);
	if (URL.HasOption(TEXT("gxfresh")) && !NoSave) {WipeSave(File,Book);WipeSave(File+TEXT("_BeforeDeparture"),Book);IFileManager::Get().Delete(*PictureFile(SlotNo),false,true,true);} // the place is empty, or was given up on the page
	auto& Co=FGXCoop::Get();
	Co.Here=this;
	if ((Title||!NoSave)&&!FApp::IsUnattended()) Co.Watch();
	if (URL.HasOption(TEXT("gxguest")))
	{
		bGuest=NoSave=true;
		S=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromMemory(Co.World));
		if (S) S->Catalog=Book;
		if (!S||!S->Validate()) {S=nullptr;UE_LOG(LogTemp,Error,TEXT("GENESIS co-op: the friend's world cannot be read"));Co.Leave(WWT(TEXT("The friend's world could not be read")));return;}
		for (int32 I=0;I<FMath::Min(S->LeftOut.Num(),20);I++) WWNote(TEXT("left out of the friend's world: %s"),*S->LeftOut[I]);
	}
	else if (!Factory && !TestWeather && !Arg(TEXT("gxnew")) && !Arg(TEXT("gxtest")))
	{
		const FString Its=URL.HasOption(TEXT("gxbefore"))?File+TEXT("_BeforeDeparture"):File;
		S=Title||NoSave?ReadSave(Its,Book):OpenSave(Its,Book);
		TellLost=S&&!Title?S->Lost:0;
		TellOlder=S&&!Title?S->Older:0;
		if (!S && HasSave(File)) NoSave=true;
		bFromFile=S||HasSave(File);
	}
	if (!S)
	{
		S=NewObject<UGenesisSave>(this); S->Catalog=Book; if(!S->Validate())return;
		S->Mode=FCString::Atoi(URL.GetOption(TEXT("gxmode="),TEXT("0")));
		FParse::Value(Cmd,TEXT("gxmode="),S->Mode); // dev
		S->Mode=FMath::Clamp(S->Mode,0,3);
		S->CostX=GXTimes(FCString::Atoi(URL.GetOption(TEXT("gxcost="),TEXT("1"))));
		S->PowerX=GXTimes(FCString::Atoi(URL.GetOption(TEXT("gxpower="),TEXT("1"))));
	}
	Price();
	Book=S->Catalog;
	for (int32 I=0;I<Book->Entries.Num();I++)
	{
		const auto& D=Book->Entries[I];
		if (D.Gives.IsNone()) Model(D.Item);
	}
	Sort();
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
		if (A->ActorHasTag("Terrain")) {Ground=A->GetStaticMeshComponent(); break;}
	if (Ground)
	{
		Ground->SetMobility(EComponentMobility::Movable);
		// Wind sway must not throw away the cached shadow maps: with the default behaviour every swaying tree within 60 m
		// redrew its shadow pages every frame (the costliest pass of the frame, measured with -wwgpu). The shadows of the
		// swaying tips now stand still; anything that really moves (a falling tree) still updates its shadow.
		for (TObjectIterator<UStaticMeshComponent> M; M; ++M)
			if (M->GetWorld()==C->GetWorld() && M->ShadowCacheInvalidationBehavior==EShadowCacheInvalidationBehavior::Auto)
			{ M->ShadowCacheInvalidationBehavior=EShadowCacheInvalidationBehavior::Rigid; M->MarkRenderStateDirty(); }
		auto* Mat=LoadObject<UMaterialInterface>(nullptr,Map==1?TEXT("/Game/Genesis/M_Sand.M_Sand"):TEXT("/Game/Genesis/M_Soil.M_Soil"));
		if (Mat) Soil=Ground->CreateDynamicMaterialInstance(0,Mat);
		if (TActorIterator<AExponentialHeightFog> A(C->GetWorld()); A)
		{
			Fog=A->GetComponent(); Fog->SetMobility(EComponentMobility::Movable);
		}
	}
	else Origin=C->Camp+FVector(350,0,0); // the old maps put the player start 3.5 m west of their centre
	C->Inventory->SetStacks(S->Bag);
	Provide();
	HouseMend();
	bResumed=S->Awakened;
 if(C->Inventory->CountOf(S->Held)<=0)S->Held=NAME_None; // the tool that was in the hand is in it again
	if (S->Awakened)
	{
		C->TeleportTo(S->Location,FRotator(0,S->View.Yaw,0),true,true); // the body stands upright, only the look goes up and down
		C->SetActorLocation(S->Location,false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=C->GetController()) PC->SetControlRotation(S->View);
		if (S->Down) Restore(); // left on the screen that dying brings
		S->SavedAt=S->Location;S->SavedView=S->View;S->SavedTime=S->Time;
	}
	for (auto& U:S->Units) SpawnUnit(U);
	for (const auto& P:S->Sites) SpawnSite(P);
	S->Connect();
	for (auto& L:S->Links) SpawnLink(L);
	if (!bGuest) Lore->Begin();
	bDemo=Factory;
	if (Ground) Populate();
	if (Arg(TEXT("gxtest"))) S->Test();
	if (Factory||TestWeather||Arg(TEXT("gxtest"))||Arg(TEXT("gxskip"))||(S->Ample()&&!Title)) S->Awakened=true; // the creative game begins on its feet, without the film
	if (!Title&&!bResumed&&FParse::Value(Cmd,TEXT("gxera="),BeginEra)) S->Awakened=true;
	if (Title)
	{
		C->GetCharacterMovement()->DisableMovement();
		C->ToolMesh->SetVisibility(false);
		static const TCHAR* Art[]={TEXT("/Game/Genesis/UI/Map_Island.Map_Island")}; // one per map on the title screen, same order as Maps in GenesisTitle.cpp
		for (const TCHAR* Path:Art) MapArt.Add(LoadObject<UTexture2D>(nullptr,Path));
		if (const FString Seen=FPaths::ProjectContentDir()/TEXT("Genesis/Menu/Title.jpg");FPaths::FileExists(Seen)) Front=FImageUtils::ImportFileAsTexture2D(Seen);
		HouseOld();
		LookAtSlots();
	}
	else if (!S->Awakened)
	{
		Intro=10.f; bFilm=FilmDue();
		C->GetCharacterMovement()->DisableMovement();
		C->Camera->bUsePawnControlRotation=false;
	}
	if (TestWeather) Weather=2;
	bPointer=!IsModal(); // the first Tick then sets the mouse mode: the viewport keeps the last map's "look only while a button is held"
	for (FName Sound:{FName("Wind"),FName("Rain"),FName("Breath"),FName("Birds"),FName("Leaves"),FName("Night"),FName("Music"),FName("Music2"),FName("Music3"),FName("Fire"),FName("LoopMiner"),FName("LoopDrill"),FName("LoopCrusher"),FName("LoopSmelter"),FName("LoopPress"),FName("LoopAssembler"),FName("LoopPump"),FName("LoopOilRig"),FName("LoopRefinery"),FName("LoopCoalGen"),FName("LoopFuelGen"),FName("LoopGenBig"),FName("LoopWindmill"),FName("LoopServer"),FName("LoopBelt"),FName("LoopDrone")})
	{
		FString Path=TEXT("/Game/Genesis/")+Sound.ToString()+TEXT(".")+Sound.ToString();
		auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
		if (Wave&&FParse::Param(FCommandLine::Get(),TEXT("gxhush"))) continue; // dev: no wind, birds or music, to measure one sound with -wwlisten
		if (Wave) {Wave->bLooping=!Sound.ToString().StartsWith(TEXT("Station"))&&!Sound.ToString().StartsWith(TEXT("Music"));Sounds.Add(Sound,Wave);}
	}
	auto Loop=[&](FName Sound){return UGameplayStatics::SpawnSound2D(C,Sounds.FindRef(Sound),.01f,1,0,nullptr,false,false);};
	Trunks=WWLoadSounds(TEXT("tree_creak"),8);
	if(Trunks.IsEmpty())Trunks=WWLoadSounds(TEXT("creak"),3);
	WWListen(C);
	WindLoop=Loop("Wind"); RainLoop=Loop("Rain"); BreathLoop=Loop("Breath"); BirdLoop=Loop("Birds"); LeafLoop=Loop("Leaves"); NightLoop=Loop("Night"); MusicLoop=WWLoading::Tune(C,Sounds.FindRef("Music")); if(!MusicLoop)MusicLoop=Loop("Music");
	if(!FParse::Param(FCommandLine::Get(),TEXT("gxhush")))for(const TCHAR* Sound:{TEXT("rain_light"),TEXT("rain"),TEXT("rain_heavy"),TEXT("rain_roof")})
		if(auto* Wave=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/Audio/%s.%s"),Sound,Sound),nullptr,LOAD_NoWarn|LOAD_Quiet)){Wave->bLooping=true;Rains.Add(UGameplayStatics::SpawnSound2D(C,Wave,.01f,1,Rains.Num()*3.7f,nullptr,false,false));}
	MakeRig();
	// Water follows the actual river channel, never a plane over the rest of the valley.
	auto* Water=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_River.M_River"));
	// The plain's river is the same curve drawn large (Art/blender/valley.py): four times as long, 430 m from the camp.
	const int32 RiverReach=Map==2?199:49; const double RiverAway=Map==2?43000:3400,RiverSwing=Map==2?4000:600,RiverWave=Map==2?16000:2000;
	for (int32 I=-RiverReach;Ground&&I<=RiverReach;I++)
	{
		double X=I*500,Y=RiverAway+RiverSwing*FMath::Sin(X/RiverWave);
		auto* A=Spawn("Cube",FVector(X,Y,-130),FMath::RadiansToDegrees(FMath::Atan(RiverSwing/RiverWave*FMath::Cos(X/RiverWave))),false);
		A->SetActorScale3D({5.6,Map==2?30.:9.,.025});
		A->GetStaticMeshComponent()->SetMaterial(0,Water);
		WaterPlanes.Add(A->GetStaticMeshComponent());
	}
	if (Arg(TEXT("gxkit")))
	{
		NoSave=bEndless=true;S->Heard=1+UGenesisSave::LastEra;
		for (const auto& D: Book->Entries)
			if (D.Group=="Craft" || D.Group=="Raw") C->Inventory->Add(D.Item,60);
		S->Recording=true; S->Milestones.Add("CoalGen"); S->Milestones.Add("Automatic"); S->Era=UGenesisSave::LastEra; Sort();
		S->Held=Arg(TEXT("gxpick"))?FName("Pick"):Arg(TEXT("gxhammer"))?FName("Hammer"):FName("Axe");
	}
	if(Arg(TEXT("gxtest"))&&FParse::Value(Cmd,TEXT("gxsite="),Shelf)){
  Shelf=FMath::Clamp(Shelf,0,ShelfCount-1); C->bBuild=true;
 }
 bLedger=Arg(TEXT("gxledger")); // dev: open on the factory window
 if (Arg(TEXT("gxpack"))) { C->bPack=true; FParse::Value(Cmd,TEXT("gxcraft="),Craft); if (FString At;FParse::Value(Cmd,TEXT("gxcraftat="),At)) CraftAt=*At; } // dev: open on the craft window; -gxcraftat=Bench|Kiln on that list
	if (Arg(TEXT("gxended"))) S->Milestones.AddUnique("Genesis"); // dev: after the end, with the orders
	if (int32 Tale=0;FParse::Value(Cmd,TEXT("gxtale="),Tale)) Speak(Tale); // dev: that radio message at once
	bReady=true;
	PipelineStateCache::PrecachePSOsBoostToHighestPriority(!Title); // until the loading picture goes (GenesisReady.cpp)
	if (Title) TitleRests(true); // before its first picture, not after it: that one alone waited five seconds for its shaders
	WWDiary::Where=[Me=TWeakObjectPtr<UGenesisSession>(this)] {const auto* G=Me.Get();return G&&IsValid(G->C)?G->Whereabouts():FString();};
	WWNote(TEXT("%s: era %d, %d buildings, %d links"),Title?TEXT("the title"):bGuest?TEXT("a friend's world"):bResumed?TEXT("a saved world"):TEXT("a new world"),S->Era,S->Units.Num(),S->Links.Num());
	UE_LOG(LogTemp,Display,TEXT("GENESIS ready. %d definitions, %d collectibles, %d buildings"),Book->Entries.Num(),Items.Num(),Bodies.Num());
}

static FVector2D GXTrailSpot(FRandomStream& R,int X,int Y) // where in its cell of 320 cm a thing of the trail lies
{
 const double East=X*320+R.FRandRange(30,290);
 return {East,Y*320+R.FRandRange(30,290)};
}
// Trail cells use a separate save ID range and do not consume the camp RNG.
void UGenesisSession::RefreshTrail()
{
 const FWWStep Step1(TEXT("things on the way"));
 const FVector Here=C->GetActorLocation();
 constexpr int32 First=1100000000;
 TSet<int32> Active;
 for(int I=Items.Num()-1;I>=0;--I)
 {
  auto& Item=Items[I];
  if(Item.Id<First)continue;
  if(Item.Model.IsValid()&&FVector::DistSquared(Here,Item.Model->GetActorLocation())<2800*2800)
  {
   Active.Add(Item.Id);
   continue;
  }
  if(Item.Model.IsValid())Item.Model->Destroy();
  Items.RemoveAtSwap(I);
 }
 constexpr int Cell=320;
 const int32 G=GroundAt(Here);
 const int CX=FMath::FloorToInt(Here.X/Cell),CY=FMath::FloorToInt(Here.Y/Cell);
 TrailCells.Reset();
 for(int X=CX-5;X<=CX+5;++X)for(int Y=CY-5;Y<=CY+5;++Y)
 {
  if(X<-16000||X>=16000||Y<-16000||Y>=16000)continue;
  const int Key=First+(X+16000)*32000+Y+16000;
  if((G<0?Key%3==0:Key%4!=1)||Active.Contains(Key)||S->Collected.Contains(Key))continue; // outside the vale far fewer: the wild is no wood yard
  TrailCells.Add({X,Y});
 }
}
// The places RefreshTrail has found, laid out over the next frames. All in one, some eighty looks at the ground and twenty things set down, was a jerk every two seconds of a walk.
void UGenesisSession::LayTrail()
{
 const FWWStep Timed1(TEXT("things on the way"));
 const double Until=FPlatformTime::Seconds()+.0005;
 const FVector Here=C->GetActorLocation();
 constexpr int32 First=1100000000;
 FCollisionQueryParams Q;
 Q.AddIgnoredActor(C); SkipUnits(Q);
 Q.bTraceComplex=true;
 // What lies about: the first row where the wood grows, then the shore, dry land, and the bare high ground and snow.
 const FName Types[][4]={{"Stone","Branch","Leaf","Stone"},{"Branch","Stone","Branch","Stone"},{"Stone","Stone","Branch","Stone"},{"Stone","Stone","Stone","Stone"}};
 const int32 G=GroundAt(Here),Row=G==4?1:G==5?2:G>=6?3:0;
 do
 {
  const FIntPoint At=TrailCells.Pop(EAllowShrinking::No);
  const int X=At.X,Y=At.Y,Key=First+(X+16000)*32000+Y+16000;
  if(S->Collected.Contains(Key))continue;
  FRandomStream R(Key);
  const FVector Point(GXTrailSpot(R,X,Y),Here.Z);
  if(FVector::DistSquared2D(Point,C->Camp)<4400*4400)continue;
  FHitResult Hit;
  if(C->GetWorld()->LineTraceSingleByChannel(Hit,Point+FVector(0,0,350),Point-FVector(0,0,850),ECC_WorldStatic,Q)
   &&!Hit.bStartPenetrating&&Hit.ImpactNormal.Z>.72&&!InWater(Hit.ImpactPoint)&&!Built(Hit.ImpactPoint,20))
  {
   const FName Kind=Types[Row][R.RandRange(0,3)];
   AddPickup(Kind,Hit.ImpactPoint,Kind=="Branch"?2:3,Key,R.FRandRange(0,360));if(Key%5<2)HangUp(Items.Last(),Key); // a handful, not one at a time: twelve stones for a kiln were five minutes of stooping
  }
 }
 while(!TrailCells.IsEmpty()&&FPlatformTime::Seconds()<Until);
}

// Where RefreshTrail will lay something once the player comes near, known beforehand: the moss of the vale is laid from further off.
bool UGenesisSession::OnTrail(FVector P,double Room) const
{
 constexpr int Cell=320;
 for(int X=FMath::FloorToInt((P.X-Room)/Cell);X<=FMath::FloorToInt((P.X+Room)/Cell);++X)for(int Y=FMath::FloorToInt((P.Y-Room)/Cell);Y<=FMath::FloorToInt((P.Y+Room)/Cell);++Y)
 {
  const int Key=1100000000+(X+16000)*32000+Y+16000;
  if(Key%3==0)continue;
  FRandomStream R(Key);
  if(FVector2D::DistSquared(GXTrailSpot(R,X,Y),FVector2D(P))<Room*Room)return true;
 }
 return false;
}

void UGenesisSession::AddPickup(FName K,FVector P,int32 N,int32 Key,float Heading)
{
  const bool Sack=K=="Bag"&&Model("Bag"); // where it has not been brought in yet, a small chest stands for it
  auto* A=Spawn(K=="Bag"&&!Sack?FName("Chest"):K,P,Heading,false);
  auto* M=A->GetStaticMeshComponent();
  const FName Skin=K=="Stone"?FName("TrailStone"):K=="Leaf"?FName("TrailLeaf"):K=="Branch"?FName(*FString::Printf(TEXT("TrailBranch%d"),1+int32(FMath::Abs(int64(P.X*7+P.Y*13))%4))):NAME_None;
  UStaticMesh* Detail=Ground||Skin.IsNone()?nullptr:Model(Skin);
  if(Detail)
  {
   M->SetStaticMesh(Detail);
   const auto Bounds=Detail->GetBounds();
   const double Scale=(K=="Branch"?36.:K=="Leaf"?16.:12.)/FMath::Max(1.,Bounds.BoxExtent.GetMax());
   A->SetActorScale3D(FVector(Scale));
   // Megascans pivots vary. Put the bottom of the rotated bounds at the trace hit.
   FVector Offset=Bounds.Origin;
   Offset.Z-=Bounds.BoxExtent.Z;
   A->SetActorLocation(P-A->GetActorQuat().RotateVector(Offset*Scale));
   M->SetCastShadow(true);
  }
  else A->SetActorScale3D(FVector(Sack?1.:K=="Bag"?.5:K=="Branch"?2.4:1.7));
		M->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		M->SetCollisionResponseToAllChannels(ECR_Ignore);
		M->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
		M->SetCullDistance(K=="Bag"?20000:K=="Berry"?6000:3200); // it is looked for from afar
		if (Sack) M->SetCastShadow(true);
		Items.Add({Key,K,A,N});
}
void UGenesisSession::SpawnPickups()
{
 int32 Id=0;
 // Its own stream, and a heading drawn for every id, taken or not: where a thing lies must not depend on the weather
 // effects (they draw from Random before a streamed map is furnished) or on what was already picked up.
 FRandomStream Lay(8523);
	const FName Types[]={"Stone","Branch","Leaf","Fiber","Clay","Coal","IronOre"};
	for (int32 I=0;I<252;I++)
	{
		float Radius=I<8?165.f+I*15.f:Lay.FRandRange(520,5100);
		float Angle=I<8?-.81f+.22f*I:Lay.FRandRange(-PI,PI), Heading=Lay.FRandRange(0,360);
		FVector P=Land(Origin+FVector(-350+Radius*FMath::Cos(Angle),Radius*FMath::Sin(Angle),0));
		FName K=Types[I<8?I%4:I%7];
		++Id; // before the height test: an id must not depend on which pieces of a streamed map happen to be loaded
		if (P.Z < (Ground?-115.:-1000000.) || S->Collected.Contains(Id)) continue;
		AddPickup(K,P,K=="Fiber"?4:K=="Leaf"?6:3,Id,Heading);
		if (I>=8&&(K=="Fiber"||Id%5<2)) HangUp(Items.Last(),Id); // nearly all the bast hangs, some of the rest
	}
	// Separate random stream and IDs preserve existing saves and original spawns.
 if(!Ground)
 {
  FRandomStream Scatter(7819);
  for(int I=0;I<230;++I)
  {
   const float R=I<9?128.f+8*I:Scatter.FRandRange(260,6200);
   const float A=I*2.399963f;
   const FVector P=Land(Origin+FVector(-350+R*FMath::Cos(A),R*FMath::Sin(A),0));
   const float Heading=Lay.FRandRange(0,360);
   if(FMath::Abs(P.Z-Origin.Z)>1350||S->Collected.Contains(5000+I))continue;
   AddPickup(Types[I%3],P,I%3==1?2:3,5000+I,Heading);
   if(I>=9&&I%5<2)HangUp(Items.Last(),5000+I);
  }
 }
 if(const auto* Bed=Deposits.FindByPredicate([](const FGXDeposit& D){return D.Item=="CopperOre";})) // green stones lying about the first copper bed
  for(int32 I=0;I<16;I++)if(!S->Collected.Contains(5300+I))
  {
   const FVector P=Land(Bed->Pos+FRotator(0,137.5f*I,0).Vector()*Bed->Radius*(.25f+.045f*I));
   if(P.Z>-1000000)AddPickup("CopperOre",P,1,5300+I,53.f*I);
  }
 for (const auto& Drop:S->Drops) AddPickup(Drop.Kind,Drop.Pos,Drop.Kind!="Bag"&&Drop.Output.Num()?Drop.Output[0].Count:1,-Drop.Id,Lay.FRandRange(0,360));
}

void UGenesisSession::Demo()
{
	S->Recording=true;
	S->Era=UGenesisSave::LastEra; Sort();
	const FName Keys[]={"Bio","Miner","Smelter","Press","Chest","Pole"};
	for (int32 I=0;I<6;I++) AddUnit(Keys[I],Land(Origin+FVector(I==0?220:500,I==0?-420:I==5?-660:-600+I*220,0)),90);
	S->Units[0].Input.Add({"Biomass",24});
	for (int32 I=1;I<=4;I++) AddLink(6,I,"Wire");
	for (int32 I=2;I<=4;I++) AddLink(I,I+1,"Belt");
	S->Connect();
}

// Everything that stands on the ground. On the old maps this runs inside Begin; on a streamed map Tick calls it once the
// ground around the player has loaded.
void UGenesisSession::Populate()
{
	const FWWStep Step1(TEXT("placing the camp"));
	// Keep streamed worlds behind the loading screen while each stage runs.
	bPlaced=Ground != nullptr || PlacementStage==2;
	GAreScreenMessagesEnabled=false; // the engine's red development warnings (Lumen and ray tracing budgets) are not for the player
	if (!Ground && PlacementStage==0)
	{
		MakeSolid(); // first, so neither the player nor the camp is put inside a rock
		if (PlacePart++==0) return; // a frame of its own; the second time it takes only what has come since
		// The player start of a borrowed map may hang in the air or sit inside a rock: stand the player on what is below.
		// A saved place is a good one: from above it, a player who saved indoors would be put on the roof.
		FHitResult Hit; FCollisionQueryParams Q; Q.AddIgnoredActor(C);
		const FVector P=C->GetActorLocation();
		const double Tall1=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		if ((bResumed&&C->GetWorld()->LineTraceSingleByChannel(Hit,P,P-FVector(0,0,Tall1+25),ECC_Pawn,Q)&&Hit.GetComponent()&&Hit.GetComponent()->ComponentHasTag("Belt")) // saved on a belt, or in one from when they could be walked through
			|| C->GetWorld()->LineTraceSingleByChannel(Hit,P+FVector(0,0,bResumed?0:300),P-FVector(0,0,8000),ECC_WorldStatic,Q)
			|| C->GetWorld()->LineTraceSingleByChannel(Hit,P+FVector(0,0,200000),P-FVector(0,0,200000),ECC_WorldStatic,Q))
			C->SetActorLocation(Hit.ImpactPoint+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),false,nullptr,ETeleportType::TeleportPhysics);
		else UE_LOG(LogTemp,Error,TEXT("Genesis: no ground under the player at %s"),*P.ToCompactString());
		if (!bResumed)
		{
			// The map's own player start is in a gorge. Camp on the flattest ground within 112 m of it: least height
			// difference across a 10 m circle, nearer spots winning a tie.
			auto Height=[&](double X,double Y,double& Z){ if(!C->GetWorld()->LineTraceSingleByChannel(Hit,FVector(X,Y,C->Camp.Z+3000),FVector(X,Y,C->Camp.Z-8000),ECC_WorldStatic,Q)) return false; Z=Hit.ImpactPoint.Z; return !Hit.bStartPenetrating&&Hit.ImpactNormal.Z>.78; };
			double Best=1e12; FVector Spot=C->Camp; int BestExits=0;
			for (int32 I=-14;I<=14;I++) for (int32 J=-14;J<=14;J++)
			{
				const double X=C->Camp.X+I*800, Y=C->Camp.Y+J*800; double Z0;
				if(!Height(X,Y,Z0))continue;
				double Lo=Z0,Hi=Z0;
				bool bOk=true;
				for(int32 K=0;K<16;K++)
				{
					double Z;
					const double R=K<8?275.:660.;
     if(!Height(X+R*FMath::Cos(K*PI/4),Y+R*FMath::Sin(K*PI/4),Z)){bOk=false;break;}
					Lo=FMath::Min(Lo,Z); Hi=FMath::Max(Hi,Z);
				}
				double Score=Hi-Lo+FMath::Sqrt(double(I*I+J*J))*4;
    if(!bOk||Score>=Best)continue;
    // Prefer a playable clearing over a flat pocket facing a cliff.
    const FVector Eye(X,Y,Z0+148);
    for(int Ray=-3;Ray<=3;++Ray){
     const FVector End=Eye+FRotator(0,Ray*20,0).Vector()*2400;
     if(C->GetWorld()->LineTraceSingleByChannel(Hit,Eye,End,ECC_WorldStatic,Q))
      Score+=(1.-Hit.Time)*(Ray==0?220.:80.);
    }
				if(!bOk||Score>=Best)continue;
				const auto* Capsule=C->GetCapsuleComponent();
				const FVector Candidate(X,Y,Z0+Capsule->GetScaledCapsuleHalfHeight()+6);
				if(C->GetWorld()->OverlapBlockingTestByChannel(Candidate,FQuat::Identity,ECC_Pawn,Capsule->GetCollisionShape(),Q))continue;
				// A level patch can still be trapped at the bottom of a ravine.
    // Check ground continuity and body clearance on twelve routes out.
    int Exits=0;
    for(int Ray=0;Ray<12;++Ray)
    {
     const FVector Dir=FRotator(0,30*Ray,0).Vector();
     FVector Previous(X,Y,Z0);
     int Step=1;
     for(;Step<=32;++Step)
     {
      FVector Next=FVector(X,Y,Z0)+Dir*(Step*100.);
      if(!Height(Next.X,Next.Y,Next.Z)||FMath::Abs(Next.Z-Previous.Z)>68.)break;
      const FVector Lift(0,0,98);
      if(C->GetWorld()->SweepTestByChannel(Previous+Lift,Next+Lift,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(32,70),Q))break;
      Previous=Next;
     }
     if(Step>32)++Exits;
    }
    Score+=FMath::Max(0,5-Exits)*85.+(Exits<2?900.:0.);
    if(Score>=Best)continue;
    Best=Score; Spot=Candidate; BestExits=Exits;
			}
			UE_LOG(LogTemp,Display,TEXT("GENESIS camp moved %.0f m to clearing (score %.0f, exits %d)"),FVector::Dist2D(Spot,C->Camp)/100,Best,BestExits);
			if(Best==1e12)Spot=C->GetActorLocation();
			C->Camp=S->Camp=Spot; Origin=Spot+FVector(350,0,0);
			C->SetActorLocation(Spot,false,nullptr,ETeleportType::TeleportPhysics);
		}
		else if (!S->Camp.IsZero()) { C->Camp=S->Camp; Origin=S->Camp+FVector(350,0,0); }
		// The camp's height is the ground under the player start, which itself may hang high in the air.
		if (C->GetWorld()->LineTraceSingleByChannel(Hit,C->Camp+FVector(0,0,S->Camp.IsZero()?300:0),C->Camp-FVector(0,0,8000),ECC_WorldStatic,Q)) Origin.Z=Hit.ImpactPoint.Z;
		// The borrowed map shows its own help ("drone controls") on the screen and in the world; this game draws no widgets.
		UWidgetLayoutLibrary::RemoveAllWidgets(C);
		// The map's showpiece (a ball with the engine's logo) is not part of this game's world.
		for (TObjectIterator<UStaticMeshComponent> T; T; ++T)
			if (T->GetWorld()==C->GetWorld() && T->GetStaticMesh())
			{
				if(T->GetStaticMesh()->GetName().Contains(TEXT("WaterPlane")))WaterPlanes.AddUnique(*T);
    if (!T->GetStaticMesh()->GetName().Contains(TEXT("MatPreviewMesh"))) continue;
				T->SetVisibility(false,true); T->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				UE_LOG(LogTemp,Display,TEXT("GENESIS showpiece hidden on %s"),*GetNameSafe(T->GetOwner()));
			}
		// Its blueprints also listen to the keyboard (Shift + C flew a drone camera over the forest): keys belong to the player only.
		if (auto* PC=Cast<APlayerController>(C->GetController()))
			for (TActorIterator<AActor> A(C->GetWorld());A;++A)
				if (*A!=C && *A!=PC && A->InputComponent) A->DisableInput(PC);
		for (TObjectIterator<UPrimitiveComponent> T; T; ++T)
			if (T->GetWorld()==C->GetWorld() && (T->IsA<UTextRenderComponent>() || T->IsA<UWidgetComponent>())) T->SetVisibility(false);
		// Clear a short walking approach without removing trees, terrain or inventory pickups.
  int Cleared=0;
  for(auto Weak:SolidDone)
  {
   auto* Inst=Weak.Get();
   if(!Inst||!Inst->GetStaticMesh()||Inst->Bounds.GetBox().ComputeSquaredDistanceToPoint(C->Camp)>1300*1300)continue;
   const UStaticMesh* Plant=Inst->GetStaticMesh();
   if(!Plant->GetPathName().Contains(TEXT("/3D_Plants/"))||Plant->GetName().Contains(TEXT("Moss")))continue;
   TArray<int32> Indices;
   for(int Index:Inst->GetInstancesOverlappingSphere(C->Camp,1300,true))
   {
    FTransform Transform;
    if(!Inst->GetInstanceTransform(Index,Transform,true))continue;
    const auto Bounds=Plant->GetBounds().TransformBy(Transform);
    if(Bounds.BoxExtent.Z>185)continue;
    const FVector D=Bounds.Origin-C->Camp;
    if(D.Size2D()<680||(D.X>0&&D.X<1200&&FMath::Abs(D.Y)<360))Indices.Add(Index);
   }
   if(!Indices.IsEmpty()){Cleared+=Indices.Num();Inst->RemoveInstances(Indices);}
  }
  UE_LOG(LogTemp,Display,TEXT("GENESIS cleared %d low plants at camp"),Cleared);
  // On the plain these twenty trees and few rocks by the camp are all that grows; the rest is the owner's, in the editor (Tools/editor.bat).
  PlacementStage=1;PlacePart=0;
  return;
	}
	if (!Ground && PlacementStage==1)
	{
		// A part in every frame, so that the loading picture and the window go on (GenesisReady.cpp). It was one frame of more than two seconds.
		if (!Stocked()||!Furnish()) return;
		if (!NoSave||bFilm) LandHere();
		PlacementStage=2;PlacePart=0;
		return;
	}
	while (!Arrange()) if (!Ground) {bPlaced=false;return;} // the old maps are small and are furnished at once
	if (bDemo) Demo();
	if (int32 Big=0;FParse::Value(FCommandLine::Get(),TEXT("gxbig="),Big)) BigFactory(Big);
	if (!Ground&&FParse::Param(FCommandLine::Get(),TEXT("gxclaim"))) // dev: claim what a ring of looks around the camp hits, to test without a player
	{
		const int32 Was=Items.Num(); int32 Trees=0;
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) Trees--;
		for (int32 I=0;I<720;I++)
		{
			FHitResult H; FCollisionQueryParams Q; Q.AddIgnoredActor(C); Q.bTraceComplex=true;
			const FVector From=C->GetActorLocation()+FVector(0,0,60), To=From+FRotator(-25+(I%5)*10,I*7.3f,0).Vector()*3000;
			if (C->GetWorld()->LineTraceSingleByChannel(H,From,To,ECC_Visibility,Q)) Claim(H);
		}
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) Trees++;
		UE_LOG(LogTemp,Display,TEXT("GENESIS claim test: %d trees, %d stones"),Trees,Items.Num()-Was);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS placed. %d collectibles, station at %s"),Items.Num(),Station.IsValid()?*Station->GetActorLocation().ToCompactString():TEXT("none"));
	bGetsReady=!Title;bSetDown=true;
	int32 Standing=0,Things=0;
	for (const auto& B:Bodies) Standing+=B.Body.IsValid();
	for (const auto& T:C->Inventory->GetStacks()) Things+=T.Count;
	UE_LOG(LogTemp,Display,TEXT("GENESIS save: era %d, %d buildings (%d standing), %d links, %d things in the pack, %d beds, %d trees cut, %.0f s"),S->Era,S->Units.Num(),Standing,S->Links.Num(),Things,S->Beds.Num(),S->Cut.Num(),S->Time);
}

// ponytail: on Electric Dreams the map's own trees and rocks are scenery. These stand-in firs and boulders are what the
// axe and the pick work on; make the map's own trees fellable when the look matters more than getting the game running.
// A save loaded far from the camp finds no ground there (those pieces are not streamed in) and so no nodes, until the next start near the camp.
static UStaticMesh* GXProp(const TCHAR* Folder,const TCHAR* Name) {return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"),Folder,Name,Name));}
void UGenesisSession::Seams()
{
	const FWWStep Step1(TEXT("beds and banks"));
	// The beds a Miner can stand on: target points the map carries, tagged Deposit and what they hold, as wide as their scale in metres.
	Deposits.Reset();
	for(TActorIterator<ATargetPoint> A(C->GetWorld());A;++A)
		if(A->Tags.Num()>1&&A->Tags[0]=="Deposit")Deposits.Add({A->Tags[1],A->GetActorLocation(),float(A->GetActorScale3D().X)*100});
	for(TActorIterator<ATargetPoint> A(C->GetWorld());A;++A)
	{
		if(A->ActorHasTag("Mud"))Mud.Add(FVector4(A->GetActorLocation(),A->GetActorScale3D().X*100));
		if(A->Tags.Num()>1&&A->Tags[0]=="Side")if(const int32 I=FCString::Atoi(*A->Tags[1].ToString());I>=0&&I<4)Marks[I]=A->GetActorLocation();
	}
	PlaceOwn=0;
	SitDown(); // before the map's own trees are made into ones to fell
}
// As many as there is time for; true when none is left.
bool UGenesisSession::OwnTrees(double Until)
{
	const FWWStep Step1(TEXT("trees and rocks"));
	// Trees the map itself carries, placed by hand in the editor, are trees like any other: each becomes a node to fell.
	// A tree is a mesh that says where its trunk is (the Trunk socket, Tools/tree_sockets.py).
	TArray<AStaticMeshActor*> Standing;
	for(TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
		if(UStaticMesh* M=A->GetStaticMeshComponent()->GetStaticMesh();M&&M->FindSocket("Trunk"))Standing.Add(*A);
	for(AStaticMeshActor* A:Standing)
	{
		auto* Was=A->GetStaticMeshComponent();
		auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),A->GetActorTransform(),nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		N->Mesh->SetStaticMesh(Was->GetStaticMesh());
		N->Item="Wood"; N->RequiredTool=EWWTool::Axe; N->Hits=6; N->YieldPerHit=2; N->TrunkRadius=28;
		N->SpentMesh=GXProp(TEXT("tree_stump_01"),TEXT("tree_stump_01")); N->FallSeconds=2.6f;
		N->FinishSpawning(A->GetActorTransform());
		A->Destroy();
		PlaceOwn++;
		if(FPlatformTime::Seconds()>Until)return false; // those that are done are not found again
	}
	return true;
}
void UGenesisSession::SpawnNodes()
{
	const FWWStep Step1(TEXT("trees and rocks"));
	struct FKind{FName Item;EWWTool Tool;int32 Hits,Yield,Count;float Near,Far,Trunk,Sink,Small,Big;TArray<UStaticMesh*> Meshes;UStaticMesh* Spent;};
	const FKind Kinds[]={
		{"Wood",EWWTool::Axe,6,2,70,1000,12000,28,26,.85f,1.15f,{GXProp(TEXT("fir_tree_01"),TEXT("SM_Fir_A")),GXProp(TEXT("fir_tree_01"),TEXT("SM_Fir_B")),GXProp(TEXT("fir_tree_01"),TEXT("SM_Fir_C"))},GXProp(TEXT("tree_stump_01"),TEXT("tree_stump_01"))},
		{"Stone",EWWTool::Pickaxe,5,2,36,900,10000,0,12,.7f,1.2f,{GXProp(TEXT("rock_moss_set_01"),TEXT("SM_Rock_01")),GXProp(TEXT("rock_moss_set_01"),TEXT("SM_Rock_03")),GXProp(TEXT("rock_moss_set_01"),TEXT("SM_Rock_05"))},nullptr},
		{"IronOre",EWWTool::Pickaxe,6,1,14,2500,11000,0,20,.5f,.8f,{GXProp(TEXT("namaqualand_boulder_04"),TEXT("namaqualand_boulder_04"))},nullptr}};
	const FGXDeposit* Seam=Deposits.FindByPredicate([](const FGXDeposit& D){return D.Item=="IronOre";});
	FRandomStream R(4107);
	int32 Made=0;
	for (const FKind& K:Kinds)
		for (int32 I=0;I<K.Count;I++)
		{
			const float Radius=R.FRandRange(K.Near,K.Far), Angle=R.FRandRange(-PI,PI), Size=R.FRandRange(K.Small,K.Big), Heading=R.FRandRange(0.f,360.f);
			UStaticMesh* Look=K.Meshes[R.RandHelper(K.Meshes.Num())];
			// Ore to start on by hand lies on the iron bed, where the map has one.
			const FVector Way(FMath::Cos(Angle),FMath::Sin(Angle),0);
			const FVector P=Land(K.Item=="IronOre"&&Seam?Seam->Pos+Way*(Radius/K.Far*Seam->Radius*.8f):Origin+Way*Radius);
			if(K.Item=="Stone")continue; // stone is quarried by machine: no rock gives it up to a hammer any more
			// Keep the original stream sequence so saved node positions stay stable.
   if(K.Item=="Wood"&&PlaceOwn)continue; // the map has its own forest
   if((K.Item=="Wood"&&I>=20)||(K.Item=="Stone"&&I>=12)||(K.Item=="IronOre"&&I>=8))continue;
   if (P.Z<-1000000||!Look) continue;
			// The scanned boulder is open below and showed it on a slope; the ore of the beds is whole.
			if (UStaticMesh* Ore=K.Item=="IronOre"?Model("OutcropIronOre"):nullptr) Look=Ore;
			const FTransform At(FRotator(0,Heading,0),P-FVector(0,0,K.Sink*Size+(K.Item=="IronOre"?Dip(P,85*Size):0)),FVector(Size));
			auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			N->Mesh->SetStaticMesh(Look);
			N->Item=K.Item; N->RequiredTool=K.Tool; N->Hits=K.Hits; N->YieldPerHit=K.Yield; N->TrunkRadius=K.Trunk;
			N->SpentMesh=K.Spent; N->FallSeconds=K.Spent?2.6f:0.f;
			N->FinishSpawning(At);
			Made++;
		}
	UE_LOG(LogTemp,Display,TEXT("GENESIS nodes: %d, and %d of the map's own trees"),Made,PlaceOwn);
}
