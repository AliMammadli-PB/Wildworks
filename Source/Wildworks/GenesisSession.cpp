#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWResourceNode.h"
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
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/CharacterMovementComponent.h"

FString UGenesisSession::Tr(const TCHAR* Az,const TCHAR* En,const TCHAR* Turkish) const
{
	const int32 L=UWWUserSettings::Get()->Language;
	return L==1?Az:L==2?Turkish:En;
}
FString UGenesisSession::Name(FName K) const
{
	const auto* D=S->Def(K);
	return D?Tr(*D->Title,*D->English,*D->Turkish):K.ToString();
}
FString UGenesisSession::Cost(const FGenesisDef& D) const
{
	FString Result;
	for (auto I:D.Cost)
		Result+=FString::Printf(TEXT("%s %d/%d    "),*Name(I.Item),C->Inventory->CountOf(I.Item),I.Count);
	if (!D.Requires.IsNone()) Result+=TEXT(" / ")+Name(D.Requires);
	return Result;
}

UStaticMesh* UGenesisSession::Model(FName K)
{
	if (K.IsNone()) return nullptr;
	if (auto* M=Models.Find(K)) return M->Get();
	FString Path=TEXT("/Game/Genesis/FieldKit/StaticMeshes/GX_")+K.ToString();
	if (K=="Open"||K=="Grip"||K=="Forearm") Path=TEXT("/Game/Genesis/Hands/StaticMeshes/GX_")+K.ToString(); // real hands, see Art/blender/hands.py
	if (K=="Cube"||K=="Cylinder") Path=TEXT("/Engine/BasicShapes/")+K.ToString();
	if (K=="Bench") Path=TEXT("/Game/Props/WoodenTable_03/StaticMeshes/WoodenTable_03");
	if (K=="Chest") Path=TEXT("/Game/Props/old_military_crate/StaticMeshes/old_military_crate");
	if (K=="Axe") return C->AxeMesh;
	if (K=="Pick") return C->PickaxeMesh;
	if (K=="Belt"||K=="Wire") return Model("Cable");
	UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*(Path+TEXT(".")+FPaths::GetCleanFilename(Path)));
	if (!Mesh) UE_LOG(LogTemp, Error,TEXT("Genesis missing mesh %s"),*Path);
	Models.Add(K,Mesh);
	return Mesh;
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
	// A machine keeps its plain kit mesh for size, collision and placement. A model from Epic's Factory Environment
	// Collection (Content/Meshes) is shown in its place, turned and scaled to stand on the same footprint.
	static const TMap<FName,const TCHAR*> Looks={
		{"Bio",TEXT("SM_EngineWithContainer")},{"CoalGen",TEXT("SM_TrainEngine01")},{"Smelter",TEXT("SM_Boiler_01")},
		{"Press",TEXT("SM_IndustrialRobot01_01")},{"Pump",TEXT("SM_WaterContainer02")},
		{"Refinery",TEXT("SM_AirConditioning_01")}}; // not the pole: wires attach at its top, and the pack has no mast
	const TCHAR* const* Look=Looks.Find(K);
	UStaticMesh* Skin=Look?LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Meshes/%s.%s"),*Look,*Look)):nullptr;
	if (Skin && M->GetStaticMesh())
	{
		const FBoxSphereBounds B=M->GetStaticMesh()->GetBounds(), F=Skin->GetBounds();
		const double Straight=FMath::Min(B.BoxExtent.X/F.BoxExtent.X,B.BoxExtent.Y/F.BoxExtent.Y), Turned=FMath::Min(B.BoxExtent.X/F.BoxExtent.Y,B.BoxExtent.Y/F.BoxExtent.X);
		const FRotator Turn(0,Turned>Straight?90:0,0);
		const double Scale=FMath::Max(Straight,Turned);
		auto* V=NewObject<UStaticMeshComponent>(A);
		V->SetMobility(EComponentMobility::Movable);
		V->SetStaticMesh(Skin);
		V->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		V->SetGenerateOverlapEvents(false);
		V->SetCastShadow(Solid);
		V->SetupAttachment(M);
		V->RegisterComponent();
		// Bottom centre on bottom centre.
		V->SetRelativeTransform(FTransform(Turn,B.Origin-FVector(0,0,B.BoxExtent.Z)-Turn.RotateVector(F.Origin-FVector(0,0,F.BoxExtent.Z))*Scale,FVector(Scale)));
		M->SetVisibility(false,false);
	}
	return A;
}
void UGenesisSession::Color(UStaticMeshComponent* M,FLinearColor Tint)
{
	auto* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	auto* MID=UMaterialInstanceDynamic::Create(Mat,M);
	MID->SetVectorParameterValue("Color",Tint);
	M->SetMaterial(0,MID);
}
FVector UGenesisSession::Land(FVector P) const
{
	FHitResult Hit;
	FCollisionQueryParams Q; Q.bTraceComplex=true;
	FVector D(0,0,18000);
	return Ground && Ground->LineTraceComponent(Hit,P+D,P-D,Q)?Hit.ImpactPoint:FVector(P.X,P.Y,-20000);
}
void UGenesisSession::Save()
{
	if (!bReady||NoSave||Title||!S||!IsValid(C->Inventory)) return;
	S->Bag=C->Inventory->GetStacks();
	S->Location=C->GetActorLocation();
	S->View=C->GetControlRotation();
	TArray<uint8> Out;
	if (!UGameplayStatics::SaveGameToMemory(S,Out)) return;
	TArray<uint8> Previous;
	if (UGameplayStatics::LoadDataFromSlot(Previous,Slot,0))
		UGameplayStatics::SaveDataToSlot(Previous,Slot+TEXT("_backup"),0);
	if (!UGameplayStatics::SaveDataToSlot(Out,Slot,0))
		Feedback(Tr(TEXT("Yaddaş xətası"),TEXT("Save failed"),TEXT("Kayıt hatası")));
	SinceSave=0;
}
void UGenesisSession::Begin(AWWCharacter* Owner)
{
	C=Owner;
	const TCHAR* Cmd=FCommandLine::Get();
	auto Arg=[&](const TCHAR* Key){return FParse::Param(Cmd,Key);};
	TestWeather=Arg(TEXT("gxweather"));
	ShowFPS=Arg(TEXT("gxfps"));
	const bool Factory=Arg(TEXT("gxfactory"));
	NoSave=Factory||TestWeather||Arg(TEXT("gxtest"))||FCString::Strifind(Cmd,TEXT("-wwshot="));
	Map=UGameplayStatics::GetCurrentLevelName(C)==TEXT("Desert")?1:0;
	Slot=Arg(TEXT("gxnew"))?TEXT("Genesis_Test"):Map?TEXT("Genesis_Desert"):TEXT("Genesis");
	// The game opens on the title screen; choosing there reloads the map with ?gxplay (and ?gxfresh for a new game).
	const FURL& URL=C->GetWorld()->URL;
	if (!URL.HasOption(TEXT("gxplay")) && !Factory && !TestWeather && !Arg(TEXT("gxtest")) && !Arg(TEXT("gxnew")) && !Arg(TEXT("gxkit")) && !Arg(TEXT("gxskip"))) Title=1;
	FParse::Value(Cmd,TEXT("gxtitle="),Title); // dev: open on a given title screen
	if (URL.HasOption(TEXT("gxfresh")) && !NoSave)
		for (const FString& Path:{Slot,Slot+TEXT("_backup")}) UGameplayStatics::DeleteGameInSlot(Path,0);
	auto* Book=LoadObject<UGenesisCatalog>(nullptr,TEXT("/Game/Genesis/Catalog.Catalog"));
	if (!Book) { UE_LOG(LogTemp,Error,TEXT("Genesis catalog missing")); return; }
	if (!Factory && !TestWeather && !Arg(TEXT("gxnew")) && !Arg(TEXT("gxtest")))
	{
		for (const FString& Path:{Slot,Slot+TEXT("_backup")})
		{
			auto* Loaded=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromSlot(Path,0));
			if (Loaded) { Loaded->Catalog=Book; if (Loaded->Validate()) { S=Loaded;break; } }
		}
		if (!S && UGameplayStatics::DoesSaveGameExist(Slot,0)) NoSave=true;
	}
	if (!S) { S=NewObject<UGenesisSave>(this); S->Catalog=Book; if(!S->Validate())return; }
	for (int32 I=0;I<Book->Entries.Num();I++)
	{
		const auto& D=Book->Entries[I];
		if (D.Group=="Craft") Recipes.Add(I);
		if (D.Group=="Build"||D.Group=="Link") Plans.Add(I);
		Model(D.Item);
	}
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
		if (A->ActorHasTag("Terrain")) {Ground=A->GetStaticMeshComponent(); break;}
	if (!Ground) {UE_LOG(LogTemp,Error,TEXT("Genesis terrain unavailable"));return;}
	Ground->SetMobility(EComponentMobility::Movable);
	// Wind sway must not throw away the cached shadow maps: with the default behaviour every swaying tree within 60 m
	// redrew its shadow pages every frame (the costliest pass of the frame, measured with -wwgpu). The shadows of the
	// swaying tips now stand still; anything that really moves (a falling tree) still updates its shadow.
	for (TObjectIterator<UStaticMeshComponent> M; M; ++M)
		if (M->GetWorld()==C->GetWorld() && M->ShadowCacheInvalidationBehavior==EShadowCacheInvalidationBehavior::Auto)
		{ M->ShadowCacheInvalidationBehavior=EShadowCacheInvalidationBehavior::Rigid; M->MarkRenderStateDirty(); }
	auto* Mat=LoadObject<UMaterialInterface>(nullptr,Map?TEXT("/Game/Genesis/M_Sand.M_Sand"):TEXT("/Game/Genesis/M_Soil.M_Soil"));
	if (Mat) Soil=Ground->CreateDynamicMaterialInstance(0,Mat);
	if (TActorIterator<AExponentialHeightFog> A(C->GetWorld()); A)
	{
		Fog=A->GetComponent(); Fog->SetMobility(EComponentMobility::Movable);
	}
	for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
	{
		if (A->Item=="Wood")
		{
			for (int32 I=0;I<A->Mesh->GetNumMaterials();I++)
			{
				auto* Material=A->Mesh->GetMaterial(I);
				if (Material && Material->GetName().Contains(TEXT("twig")))
				{
					if (!Needle) Needle=UMaterialInstanceDynamic::Create(Material,this);
					A->Mesh->SetMaterial(I,Needle);
				}
			}
		}
		if (S->Cut.ContainsByPredicate([&](FVector P){return P.Equals(A->GetActorLocation(),1);}))
		{
			A->bSpent=true;
			A->SetActorEnableCollision(false);
			if (A->SpentMesh) A->Mesh->SetStaticMesh(A->SpentMesh);
			else A->SetActorHiddenInGame(true);
		}
	}
	C->Inventory->SetStacks(S->Bag);
	if (S->Awakened)
	{
		C->TeleportTo(S->Location,S->View,true,true);
		C->SetActorLocation(S->Location,false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=C->GetController()) PC->SetControlRotation(S->View);
	}
	for (auto& U:S->Units) SpawnUnit(U);
	S->Connect();
	for (auto& L:S->Links) SpawnLink(L);
	Station=Spawn("Station",Land({1360,420,0}));
	SpawnPickups();
	if (Factory) Demo();
	if (Arg(TEXT("gxtest"))) S->Test();
	if (Factory||TestWeather||Arg(TEXT("gxtest"))||Arg(TEXT("gxskip"))) S->Awakened=true;
	if (Title)
	{
		C->GetCharacterMovement()->DisableMovement();
		C->ToolMesh->SetVisibility(false);
		static const TCHAR* Slots[]={TEXT("Genesis_Desert"),TEXT("Genesis")}; // one per map on the title screen, same order as Maps in GenesisTitle.cpp
		static const TCHAR* Art[]={TEXT("/Game/Genesis/UI/Map_Desert.Map_Desert"),TEXT("/Game/Genesis/UI/Map_Genesis.Map_Genesis")};
		for (int32 I=0;I<UE_ARRAY_COUNT(Slots);I++)
		{
			const auto* Old=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromSlot(Slots[I],0));
			SaveInfo.Add(Old?FString::Printf(TEXT("%s %02d     %d:%02d"),*Tr(TEXT("Mərhələ"),TEXT("Stage"),TEXT("Aşama")),Old->Chapter+1,int32(Old->Time)/3600,int32(Old->Time)/60%60):FString());
			MapArt.Add(LoadObject<UTexture2D>(nullptr,Art[I]));
		}
	}
	else if (!S->Awakened)
	{
		Intro=10.f;
		C->GetCharacterMovement()->DisableMovement();
		C->Camera->bUsePawnControlRotation=false;
	}
	if (TestWeather) Weather=2;
	for (FName Sound:{FName("Wind"),FName("Rain"),FName("Breath"),FName("StationAZ")})
	{
		FString Path=TEXT("/Game/Genesis/")+Sound.ToString()+TEXT(".")+Sound.ToString();
		auto* Wave=LoadObject<USoundWave>(nullptr,*Path);
		if (Wave) {Wave->bLooping=Sound!="StationAZ";Sounds.Add(Sound,Wave);}
	}
	auto Loop=[&](FName Sound){return UGameplayStatics::SpawnSound2D(C,Sounds.FindRef(Sound),.01f,1,0,nullptr,false,false);};
	WindLoop=Loop("Wind"); RainLoop=Loop("Rain"); BreathLoop=Loop("Breath");
	MakeRig();
	// Water follows the actual river channel, never a plane over the rest of the valley.
	auto* Water=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_River.M_River"));
	for (int32 I=-49;I<50;I++)
	{
		double X=I*500,Y=3400+600*FMath::Sin(X/2000);
		auto* A=Spawn("Cube",FVector(X,Y,-130),FMath::RadiansToDegrees(FMath::Atan(.3*FMath::Cos(X/2000))),false);
		A->SetActorScale3D({5.6,9,.025});
		A->GetStaticMeshComponent()->SetMaterial(0,Water);
	}
	if (Arg(TEXT("gxkit")))
	{
		NoSave=true;
		for (const auto& D: Book->Entries)
			if (D.Group=="Craft" || D.Group=="Raw") C->Inventory->Add(D.Item,60);
		S->Recording=true; S->Milestones.Add("CoalGen"); S->Milestones.Add("Automatic");
		S->Held=Arg(TEXT("gxpick"))?FName("Pick"):FName("Axe");
	}
	if (Arg(TEXT("gxpack"))) { C->bPack=true; FParse::Value(Cmd,TEXT("gxcraft="),Craft); } // dev: open on the craft window
	bReady=true;
	UE_LOG(LogTemp,Display,TEXT("GENESIS ready. %d definitions, %d collectibles, %d buildings"),Book->Entries.Num(),Items.Num(),Bodies.Num());
}

void UGenesisSession::SpawnPickups()
{
	int32 Id=0;
	auto Add=[&](FName K,FVector P,int32 N,int32 Key)
	{
		auto* A=Spawn(K,P,Random.FRandRange(0,360),false);
		A->SetActorScale3D(FVector(K=="Branch"?2.4:1.7));
		auto* M=A->GetStaticMeshComponent();
		M->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		M->SetCollisionResponseToAllChannels(ECR_Ignore);
		M->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
		M->SetCullDistance(3200);
		Items.Add({Key,K,A,N});
	};
	const FName Types[]={"Stone","Branch","Leaf","Fiber","Clay","Coal","IronOre"};
	for (int32 I=0;I<252;I++)
	{
		float Radius=I<8?165.f+I*15.f:Random.FRandRange(520,5100);
		float Angle=I<8?-.81f+.22f*I:Random.FRandRange(-PI,PI);
		FVector P=Land(FVector(-350+Radius*FMath::Cos(Angle),Radius*FMath::Sin(Angle),0));
		FName K=Types[I<8?I%4:I%7];
		if (P.Z < -115 || S->Collected.Contains(++Id)) continue;
		Add(K,P,K=="Fiber"?4:K=="Leaf"?6:3,Id);
	}
	for (const auto& Drop:S->Drops) Add(Drop.Kind,Drop.Pos,1,-Drop.Id);
}

void UGenesisSession::Demo()
{
	S->Recording=true;
	S->Milestones.Add("CoalGen");
	const FName Keys[]={"Bio","Miner","Smelter","Press","Chest","Pole"};
	for (int32 I=0;I<6;I++) AddUnit(Keys[I],Land(FVector(I==0?220:500,I==0?-420:I==5?-660:-600+I*220,0)),90);
	S->Units[0].Input.Add({"Biomass",24});
	for (int32 I=1;I<=4;I++) AddLink(6,I,"Wire");
	for (int32 I=2;I<=4;I++) AddLink(I,I+1,"Belt");
	S->Connect();
}
