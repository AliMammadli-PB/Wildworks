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
#include "Components/CapsuleComponent.h"
#include "Blueprint/WidgetLayoutLibrary.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Components/WidgetComponent.h"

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
	if (Ground) return Ground->LineTraceComponent(Hit,P+D,P-D,Q)?Hit.ImpactPoint:FVector(P.X,P.Y,-20000);
	// No terrain mesh: whatever solid thing lies under the point, looked for from 15 m above the camp's height so that
	// a point under a cliff overhang still lands on the ground and not on the cliff top. A miss is far below any map.
	Q.AddIgnoredActor(C);
	return C->GetWorld()->LineTraceSingleByChannel(Hit,FVector(P.X,P.Y,Origin.Z+1500),FVector(P.X,P.Y,Origin.Z-6000),ECC_WorldStatic,Q)?Hit.ImpactPoint:FVector(P.X,P.Y,-2000000);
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
	const FString Level=UGameplayStatics::GetCurrentLevelName(C);
	Map=Level==TEXT("Desert")?1:0;
	Slot=Arg(TEXT("gxnew"))?TEXT("Genesis_Test"):Level==TEXT("ElectricDreams_Env")?TEXT("Genesis_Dreams"):Map?TEXT("Genesis_Desert"):TEXT("Genesis");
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
	if (Ground)
	{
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
	}
	else Origin=C->Camp+FVector(350,0,0); // the old maps put the player start 3.5 m west of their centre
	C->Inventory->SetStacks(S->Bag);
	bResumed=S->Awakened;
	if (S->Awakened)
	{
		C->TeleportTo(S->Location,S->View,true,true);
		C->SetActorLocation(S->Location,false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=C->GetController()) PC->SetControlRotation(S->View);
	}
	for (auto& U:S->Units) SpawnUnit(U);
	S->Connect();
	for (auto& L:S->Links) SpawnLink(L);
	bDemo=Factory;
	if (Ground) Populate();
	if (Arg(TEXT("gxtest"))) S->Test();
	if (Factory||TestWeather||Arg(TEXT("gxtest"))||Arg(TEXT("gxskip"))) S->Awakened=true;
	if (Title)
	{
		C->GetCharacterMovement()->DisableMovement();
		C->ToolMesh->SetVisibility(false);
		static const TCHAR* Slots[]={TEXT("Genesis_Dreams")}; // one per map on the title screen, same order as Maps in GenesisTitle.cpp
		static const TCHAR* Art[]={TEXT("/Game/Genesis/UI/Map_Dreams.Map_Dreams")};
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
	bPointer=!IsModal(); // the first Tick then sets the mouse mode: the viewport keeps the last map's "look only while a button is held"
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
	for (int32 I=-49;Ground&&I<50;I++)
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
		FVector P=Land(Origin+FVector(-350+Radius*FMath::Cos(Angle),Radius*FMath::Sin(Angle),0));
		FName K=Types[I<8?I%4:I%7];
		++Id; // before the height test: an id must not depend on which pieces of a streamed map happen to be loaded
		if (P.Z < (Ground?-115.:-1000000.) || S->Collected.Contains(Id)) continue;
		Add(K,P,K=="Fiber"?4:K=="Leaf"?6:3,Id);
	}
	for (const auto& Drop:S->Drops) Add(Drop.Kind,Drop.Pos,1,-Drop.Id);
}

void UGenesisSession::Demo()
{
	S->Recording=true;
	S->Milestones.Add("CoalGen");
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
	bPlaced=true;
	GAreScreenMessagesEnabled=false; // the engine's red development warnings (Lumen and ray tracing budgets) are not for the player
	if (!Ground)
	{
		MakeSolid(); // first, so neither the player nor the camp is put inside a rock
		// The player start of a borrowed map may hang in the air or sit inside a rock: stand the player on what is below.
		FHitResult Hit; FCollisionQueryParams Q; Q.AddIgnoredActor(C);
		const FVector P=C->GetActorLocation();
		if (C->GetWorld()->LineTraceSingleByChannel(Hit,P+FVector(0,0,300),P-FVector(0,0,8000),ECC_WorldStatic,Q)
			|| C->GetWorld()->LineTraceSingleByChannel(Hit,P+FVector(0,0,200000),P-FVector(0,0,200000),ECC_WorldStatic,Q))
			C->SetActorLocation(Hit.ImpactPoint+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),false,nullptr,ETeleportType::TeleportPhysics);
		else UE_LOG(LogTemp,Error,TEXT("Genesis: no ground under the player at %s"),*P.ToCompactString());
		if (!bResumed)
		{
			// The map's own player start is in a gorge. Camp on the flattest ground within 80 m of it: least height
			// difference across a 10 m circle, nearer spots winning a tie.
			auto Height=[&](double X,double Y,double& Z){ if(!C->GetWorld()->LineTraceSingleByChannel(Hit,FVector(X,Y,C->Camp.Z+3000),FVector(X,Y,C->Camp.Z-8000),ECC_WorldStatic,Q)) return false; Z=Hit.ImpactPoint.Z; return true; };
			double Best=1e12; FVector Spot=C->Camp;
			for (int32 I=-10;I<=10;I++) for (int32 J=-10;J<=10;J++)
			{
				const double X=C->Camp.X+I*800, Y=C->Camp.Y+J*800; double Z0,Z,Lo,Hi; bool bOk=Height(X,Y,Z0); Lo=Hi=Z0;
				for (int32 K=0;bOk&&K<8;K++) { bOk=Height(X+500*FMath::Cos(K*PI/4),Y+500*FMath::Sin(K*PI/4),Z); Lo=FMath::Min(Lo,Z); Hi=FMath::Max(Hi,Z); }
				const double Score=Hi-Lo+FMath::Sqrt(double(I*I+J*J))*4;
				if (bOk&&Score<Best) { Best=Score; Spot=FVector(X,Y,Z0+120); }
			}
			UE_LOG(LogTemp,Display,TEXT("GENESIS camp moved %.0f m to flatter ground (%.0f cm across 10 m)"),FVector::Dist2D(Spot,C->Camp)/100,Best);
			C->Camp=Spot; Origin=Spot+FVector(350,0,0);
			C->SetActorLocation(Spot,false,nullptr,ETeleportType::TeleportPhysics);
		}
		// The camp's height is the ground under the player start, which itself may hang high in the air.
		if (C->GetWorld()->LineTraceSingleByChannel(Hit,C->Camp+FVector(0,0,300),C->Camp-FVector(0,0,8000),ECC_WorldStatic,Q)) Origin.Z=Hit.ImpactPoint.Z;
		// The borrowed map shows its own help ("drone controls") on the screen and in the world; this game draws no widgets.
		UWidgetLayoutLibrary::RemoveAllWidgets(C);
		// The map's showpiece (a ball with the engine's logo) is not part of this game's world.
		for (TObjectIterator<UStaticMeshComponent> T; T; ++T)
			if (T->GetWorld()==C->GetWorld() && T->GetStaticMesh())
			{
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
		SpawnNodes();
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
	FVector At(0,0,-2000000);
	for (int32 I=0;I<8&&At.Z<-1000000;I++) At=Land(Origin+FVector(1360,420,0).RotateAngleAxis(45*I,FVector::UpVector)); // the next spot round the camp if this one has no ground
	Station=Spawn("Station",At);
	SpawnPickups();
	if (bDemo) Demo();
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
	UE_LOG(LogTemp,Display,TEXT("GENESIS placed. %d collectibles, station at %s"),Items.Num(),*At.ToCompactString());
}

// ponytail: on Electric Dreams the map's own trees and rocks are scenery. These stand-in firs and boulders are what the
// axe and the pick work on; make the map's own trees fellable when the look matters more than getting the game running.
// A save loaded far from the camp finds no ground there (those pieces are not streamed in) and so no nodes, until the next start near the camp.
void UGenesisSession::SpawnNodes()
{
	auto Mesh=[](const TCHAR* Folder,const TCHAR* Name){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"),Folder,Name,Name));};
	struct FKind{FName Item;EWWTool Tool;int32 Hits,Yield,Count;float Near,Far,Trunk,Sink,Small,Big;TArray<UStaticMesh*> Meshes;UStaticMesh* Spent;};
	const FKind Kinds[]={
		{"Wood",EWWTool::Axe,6,2,70,1000,12000,28,18,.85f,1.15f,{Mesh(TEXT("fir_tree_01"),TEXT("SM_Fir_A")),Mesh(TEXT("fir_tree_01"),TEXT("SM_Fir_B")),Mesh(TEXT("fir_tree_01"),TEXT("SM_Fir_C"))},Mesh(TEXT("tree_stump_01"),TEXT("tree_stump_01"))},
		{"Stone",EWWTool::Pickaxe,5,2,36,900,10000,0,12,.7f,1.2f,{Mesh(TEXT("rock_moss_set_01"),TEXT("SM_Rock_01")),Mesh(TEXT("rock_moss_set_01"),TEXT("SM_Rock_03")),Mesh(TEXT("rock_moss_set_01"),TEXT("SM_Rock_05"))},nullptr},
		{"IronOre",EWWTool::Pickaxe,6,1,14,2500,11000,0,20,.5f,.8f,{Mesh(TEXT("namaqualand_boulder_04"),TEXT("namaqualand_boulder_04"))},nullptr}};
	FRandomStream R(4107);
	int32 Made=0;
	for (const FKind& K:Kinds)
		for (int32 I=0;I<K.Count;I++)
		{
			const float Radius=R.FRandRange(K.Near,K.Far), Angle=R.FRandRange(-PI,PI), Size=R.FRandRange(K.Small,K.Big), Heading=R.FRandRange(0.f,360.f);
			UStaticMesh* Look=K.Meshes[R.RandHelper(K.Meshes.Num())];
			const FVector P=Land(Origin+FVector(Radius*FMath::Cos(Angle),Radius*FMath::Sin(Angle),0));
			if (P.Z<-1000000||!Look) continue;
			const FTransform At(FRotator(0,Heading,0),P-FVector(0,0,K.Sink*Size),FVector(Size));
			auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			N->Mesh->SetStaticMesh(Look);
			N->Item=K.Item; N->RequiredTool=K.Tool; N->Hits=K.Hits; N->YieldPerHit=K.Yield; N->TrunkRadius=K.Trunk;
			N->SpentMesh=K.Spent; N->FallSeconds=K.Spent?2.6f:0.f;
			N->FinishSpawning(At);
			Made++;
		}
	UE_LOG(LogTemp,Display,TEXT("GENESIS nodes: %d"),Made);
}
