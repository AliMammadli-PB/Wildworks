// Night and camp (lantern, campfire, lamp, bed), what grows back, where water and oil are, and the end of the story:
// the GENESIS core in the observatory.
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "WWDiary.h"
#include "GenesisCoop.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "UObject/UObjectIterator.h"
#include "WWCharacter.h"
#include "WWGameState.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWStream.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

// One full day takes 72 minutes and the game starts at eight in the morning.
float UGenesisSession::Hour() const
{
	static const float Skip=[]{float V=8;FParse::Value(FCommandLine::Get(),TEXT("wwhour="),V);return V;}(); // dev: -wwhour=21 starts at nine in the evening
	return FMath::Fmod(Skip+S->Time/180.f,24.f);
}

// ---- light
UPointLightComponent* GXLight(AActor* On,USceneComponent* To,FVector At,float Candela,float Reach,FLinearColor Tint)
{
	auto* L=NewObject<UPointLightComponent>(On);
	L->SetMobility(EComponentMobility::Movable);
	L->SetupAttachment(To);
	L->SetRelativeLocation(At);
	L->SetIntensityUnits(ELightUnits::Candelas);
	L->SetIntensity(Candela);
	L->SetAttenuationRadius(Reach);
	L->SetLightColor(Tint);
	L->SetSourceRadius(6);
	L->SetCastShadows(false); // the nearest ones get theirs in Shades
	L->RegisterComponent();
	return L;
}
static constexpr float GXFire=8,GXOven=2.5f,GXLampLight=11;
// The live coals among the ash: they glow while the fire burns.
static void GXEmber(UStaticMeshComponent* M,bool Live)
{
	const bool bKiln=M->GetMaterialIndex("GX_Ember")==INDEX_NONE;
	const int32 I=M->GetMaterialIndex(bKiln?"GX_Fire":"GX_Ember");
	auto* Coal=I<0?nullptr:M->CreateDynamicMaterialInstance(I);
	if(!Coal)return;
	TArray<FMaterialParameterInfo> Names;TArray<FGuid> Ids;
	Coal->GetAllScalarParameterInfo(Names,Ids);
	for(const auto& N:Names)if(N.Name.ToString().Contains(TEXT("EmissiveStrength")))Coal->SetScalarParameterValueByInfo(N,Live?(bKiln?14.f:5.f):0.f);
}
void UGenesisSession::Furnish(const FGXUnit& U,FGXVisual& V)
{
	// What a machine leaves on the ground round it: oil, ash, sawdust, rusty water (Art/blender/stains.py). Turned with the machine, so that neighbours differ; gone from afar.
	static const TMap<FName,const TCHAR*> Leaves={{"Miner",TEXT("Oil")},{"Press",TEXT("Oil")},{"FuelGen",TEXT("Oil")},{"OilRig",TEXT("Oil")},{"Refinery",TEXT("Oil")},{"Booster",TEXT("Oil")},{"Assembler",TEXT("Oil")},{"Smelter",TEXT("Ash")},{"CoalGen",TEXT("Ash")},{"Bio",TEXT("Ash")},{"Forester",TEXT("Sawdust")},{"Pump",TEXT("Damp")},{"Tank",TEXT("Damp")},{"Fusion",TEXT("Damp")}};
	if(const TCHAR* const* Kind=Leaves.Find(U.Kind))
	{
		if(!V.Body.IsValid())return;
		auto* Skin=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Works/M_Stain_%s.M_Stain_%s"),*Kind,*Kind),nullptr,LOAD_NoWarn|LOAD_Quiet);
		auto* Mesh=V.Body->GetStaticMeshComponent();
		if(!Skin||!Mesh->GetStaticMesh())return;
		const FVector Half=Mesh->GetStaticMesh()->GetBounds().BoxExtent;
		const double Wide=FMath::Clamp((Half.X+Half.Y)*1.45,100.,250.); // the picture has a machine of half its width in the middle; what shows is a good step wide all round
		Mesh->bReceivesDecals=false;Mesh->MarkRenderStateDirty(); // it lies on the ground, not on the machine
		UE_LOG(LogTemp,Verbose,TEXT("GENESIS stain: %s under %s, %.0f cm each way"),*Kind,*U.Kind.ToString(),Wide);
		if(auto* Mark=UGameplayStatics::SpawnDecalAttached(Skin,FVector(24,Wide,Wide),Mesh,NAME_None,V.Body->GetActorLocation(),FRotator(-90,V.Body->GetActorRotation().Yaw+90.f*(U.Id%4),0),EAttachLocation::KeepWorldPosition))Mark->SetFadeScreenSize(.012f);
		return;
	}
	if(UGenesisSave::Lights(U.Kind)){DressTorch(U,V);return;}
	const bool Oven=U.Kind=="Kiln",Fire=U.Kind=="Campfire"||Oven;
	if((!Fire&&U.Kind!="Lamp")||!V.Body.IsValid())return;
	AStaticMeshActor* A=V.Body.Get();
	auto* Root=A->GetStaticMeshComponent();
	GXLight(A,Root,Oven?FVector(46,0,16):Fire?FVector(0,0,48):FVector(44,0,190),Oven?GXOven:Fire?GXFire:GXLampLight,Oven?700:Fire?1300:1500,Fire?FLinearColor(1,.46f,.16f):FLinearColor(1,.72f,.42f))->SetVisibility(false);
	if(!Fire)return;
	GXEmber(Root,false);
	if(!Oven)if(auto* Soot=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/Found/M_SootGround.M_SootGround"),nullptr,LOAD_NoWarn|LOAD_Quiet))
		if(auto* Mark=UGameplayStatics::SpawnDecalAttached(Soot,FVector(24,92,92),Root,NAME_None,A->GetActorLocation(),FRotator(-90,U.Id*57.f,0),EAttachLocation::KeepWorldPosition))Mark->SetFadeScreenSize(.004f);
	if(!Oven)
	{
	auto* Flame=NewObject<UStaticMeshComponent>(A);
	Flame->SetMobility(EComponentMobility::Movable);
	Flame->SetStaticMesh(Model("Flame"));
	if(auto* Fiery=Flame->CreateDynamicMaterialInstance(0))Fiery->SetScalarParameterValue("Seed",FMath::Frac(U.Id*.37f)*40); // no two fires in step
	Flame->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Flame->SetCastShadow(false);
	Flame->SetupAttachment(Root);
	Flame->SetRelativeLocation(FVector(0,0,8));
	Flame->ComponentTags.Add("Flame");
	Flame->RegisterComponent();
	Flame->SetVisibility(false);
	}
	if(auto* Wave=Sounds.FindRef("Fire").Get())
	{
		auto* Near=NewObject<USoundAttenuation>(A);
		Near->Attenuation.AttenuationShapeExtents=FVector(120);
		Near->Attenuation.FalloffDistance=1400;
		auto* Crackle=NewObject<UAudioComponent>(A);
		Crackle->SetupAttachment(Root);
		Crackle->bAutoActivate=false;
		Crackle->SetSound(Wave);
		Crackle->AttenuationSettings=Near;
		Crackle->SetVolumeMultiplier(Oven?.4f:.7f);
		Crackle->RegisterComponent();
		WWLoop(Crackle);
	}
}
void UGenesisSession::Lantern()
{
	if(!bLantern&&C->Inventory->CountOf("Lantern")<=0)return;
	bLantern=!bLantern;
	if(!LanternLight)LanternLight=GXLight(C,C->Camera,FVector(24,26,-34),11,1600,FLinearColor(1,.66f,.34f));
	LanternLight->SetVisibility(bLantern);
	C->Sound(C->UiSelect,.35f);
}

// Each shadowed lamp costs the card six faces of shadow map, so only the lit ones nearest to the eye throw shadows: as many
// as the shadow setting pays for. With MegaLights (r.MegaLights in DefaultEngine.ini) the card follows a fixed number of rays a pixel however many lamps
// there are, and every one of them throws a shadow, soft as its flame is wide. That fixed price is only paid where it shows: at night, in the mine, or
// among more than three burning lamps. -wwnomega: never, to compare.
void UGenesisSession::Shades()
{
	const int32 Quality=UWWUserSettings::Get()->GetShadowQuality();
	const FVector Eye=C->GetActorLocation();
	TArray<UPointLightComponent*,TInlineAllocator<32>> Lamps; // all that may throw one; the headlights and the lighthouse stand inside their own glass and are left out
	for(int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
	{
		if((S->Units[I].Kind!="Campfire"&&S->Units[I].Kind!="Lamp"&&S->Units[I].Kind!="Kiln"&&!UGenesisSave::Lights(S->Units[I].Kind))||!Bodies[I].Body.IsValid())continue;
		if(auto* L=Bodies[I].Body->FindComponentByClass<UPointLightComponent>())Lamps.Add(L);
	}
	TArray<UPointLightComponent*,TInlineAllocator<16>> Own; // those of his house: without a shadow they would shine through its walls
	for(int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)if(S->Units[I].Kind=="PlayerHouse"&&S->Units[I].Big&&Bodies[I].Body.IsValid())
		for(FName Which:{FName("Cellar"),FName("Hatch"),FName("Below"),FName("Rooms"),FName("Lit")})for(auto* Part:Bodies[I].Body->GetComponentsByTag(UPointLightComponent::StaticClass(),Which))Own.Add(Cast<UPointLightComponent>(Part));
	Lamps.Append(Own);
	bool bDown=false;
	for(const auto& L:MineLamps)if(L.IsValid()){Lamps.Add(L.Get());bDown|=L->IsVisible()&&FVector::DistSquared(L->GetComponentLocation(),Eye)<4500.*4500;}
	if(LanternLight)Lamps.Add(LanternLight.Get());
	int32 Burning=0;
	const double Far=bMega?6000:4500; // not on and off at one line
	for(const auto* L:Lamps)Burning+=L->IsVisible()&&FVector::DistSquared(L->GetComponentLocation(),Eye)<Far*Far;
	static const bool bNever=FParse::Param(FCommandLine::Get(),TEXT("wwnomega"));
	static IConsoleVariable* const Project=IConsoleManager::Get().FindConsoleVariable(TEXT("r.MegaLights.EnableForProject"));
	static IConsoleVariable* const Allowed=IConsoleManager::Get().FindConsoleVariable(TEXT("r.MegaLights.Allowed"));
	const float Now=Hour();
	const bool bWant=!bNever&&Allowed&&Project&&Project->GetInt()&&Quality>=3&&Burning&&(bDown||Burning>3||Now<6.5f||Now>18.5f);
	if(Allowed&&Allowed->GetInt()!=int32(bWant))Allowed->Set(bWant?1:0,ECVF_SetByGameSetting);
	if(bMega!=bWant){bMega=bWant;UE_LOG(LogTemp,Display,TEXT("GENESIS light: MegaLights %s, %d lamps burning near"),bMega?TEXT("on"):TEXT("off"),Burning);}
	if(bMega)
	{
		for(auto* L:Lamps)if(!L->CastShadows)L->SetCastShadows(true);
		return;
	}
	for(const auto& L:MineLamps)if(L.IsValid()&&L->CastShadows)L->SetCastShadows(false);
	for(int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)if(S->Units[I].Kind=="Kiln"&&Bodies[I].Body.IsValid())
		if(auto* L=Bodies[I].Body->FindComponentByClass<UPointLightComponent>();L&&L->CastShadows)L->SetCastShadows(false);
	const int32 Most=Quality>=4?14:Quality==3?6:Quality==2?2:0;
	TArray<TPair<double,UPointLightComponent*>> Lit;
	for(int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
	{
		if((S->Units[I].Kind!="Campfire"&&S->Units[I].Kind!="Lamp"&&!UGenesisSave::Lights(S->Units[I].Kind))||!Bodies[I].Body.IsValid())continue;
		if(auto* L=Bodies[I].Body->FindComponentByClass<UPointLightComponent>())
			Lit.Emplace(S->Units[I].Live?FVector::DistSquared(L->GetComponentLocation(),C->GetActorLocation()):MAX_dbl,L);
	}
	for(auto* L:Own)Lit.Emplace(L->IsVisible()?FVector::DistSquared(L->GetComponentLocation(),C->GetActorLocation()):MAX_dbl,L);
	Lit.Sort([](const auto& X,const auto& Y){return X.Key<Y.Key;});
	for(int32 I=0;I<Lit.Num();I++)
	{
		const bool Throws=I<Most&&Lit[I].Key<3500.*3500;
		if(bool(Lit[I].Value->CastShadows)!=Throws)Lit[I].Value->SetCastShadows(Throws);
	}
	if(LanternLight&&bool(LanternLight->CastShadows)!=(Quality>=3))LanternLight->SetCastShadows(Quality>=3);
}

// ---- every frame
// Fires and lamps: lit or out, the flicker, the crackle.
void UGenesisSession::FireTick(float Clock)
{
	for(int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
	{
		const auto& U=S->Units[I];
		const bool Oven=U.Kind=="Kiln",Fire=U.Kind=="Campfire"||Oven;
		if((!Fire&&U.Kind!="Lamp")||!Bodies[I].Body.IsValid())continue;
		if(Fire&&!Oven)Spits(I);
		auto* L=Bodies[I].Body->FindComponentByClass<UPointLightComponent>();
		if(!L)continue;
		if(L->IsVisible()!=U.Live)
		{
			L->SetVisibility(U.Live);
			if(Fire&&!Oven&&!U.Live&&FVector::DistSquared(U.Pos,C->GetActorLocation())<1200.*1200)Self("no.fuel");
			GXEmber(Bodies[I].Body->GetStaticMeshComponent(),U.Live);
			if(auto* Crackle=Bodies[I].Body->FindComponentByClass<UAudioComponent>()){if(U.Live)Crackle->Play(FMath::FRandRange(0.f,5.f));else Crackle->FadeOut(1.2f,0);}
			for(auto* Part:Bodies[I].Body->GetComponentsByTag(UStaticMeshComponent::StaticClass(),"Flame"))Cast<UStaticMeshComponent>(Part)->SetVisibility(U.Live);
		}
		if(!Fire||!U.Live)continue;
		// A fire breathes: two slow swells and a quick flutter. It sinks in its last half minute, when nothing is left to add.
		const float Low=U.Input.IsEmpty()?FMath::Clamp(U.Fuel/30.f,.3f,1.f):1.f;
		const float Flick=(1+.13f*FMath::PerlinNoise1D(Clock*7+I*9.7f)+.1f*FMath::PerlinNoise1D(Clock*2.3f+I*3.1f))*Low;
		L->SetIntensity((Oven?GXOven:GXFire)*Flick);
		for(auto* Part:Bodies[I].Body->GetComponentsByTag(UStaticMeshComponent::StaticClass(),"Flame"))Cast<UStaticMeshComponent>(Part)->SetRelativeScale3D(FVector(.75f+.25f*Low,.75f+.25f*Low,Flick));
	}
}
// dev: -gxcamptest, -gxcampview
void UGenesisSession::DevCamp()
{
#if !UE_BUILD_SHIPPING
	if(static bool bTested=false;!bTested&&NoSave){bTested=true;if(FParse::Param(FCommandLine::Get(),TEXT("gxcamptest")))CampTest();else if(FParse::Param(FCommandLine::Get(),TEXT("gxeratest")))EraTest();else if(FParse::Param(FCommandLine::Get(),TEXT("gxselftest")))SelfTest();else if(FParse::Param(FCommandLine::Get(),TEXT("gxcooptest")))CoopTest();} // the camp test ends with the era test
	DevClayAndSound();
	// dev: after a -gxcampview, how high each kind of plant round the player stands over the ground.
	static double Afloat=0;
	if(Afloat>0&&C->GetWorld()->GetTimeSeconds()>Afloat)
	{
		Afloat=0;
		TMap<FString,FVector4> Kinds;
		for(TObjectIterator<UInstancedStaticMeshComponent> T;T;++T)
			if(T->GetWorld()==C->GetWorld()&&T->GetStaticMesh())
				for(int32 I:T->GetInstancesOverlappingSphere(C->GetActorLocation(),3000,true))
				{
					FTransform At;
					if(!T->GetInstanceTransform(I,At,true)||At.GetScale3D().GetAbsMax()<.01)continue;
					const double Up=At.GetLocation().Z-Land(At.GetLocation()).Z;
					auto& K1=Kinds.FindOrAdd(T->GetClass()->GetName()+TEXT(" ")+T->GetStaticMesh()->GetName(),FVector4(0,0,1e9,-1e9));
					K1.X++;K1.Y+=Up;K1.Z=FMath::Min(K1.Z,Up);K1.W=FMath::Max(K1.W,Up);
				}
		for(const auto& K1:Kinds)UE_LOG(LogTemp,Display,TEXT("GENESIS VIEW plants %s: %.0f, over the ground %.0f (%.0f to %.0f) cm"),*K1.Key,K1.Value.X,K1.Value.Y/K1.Value.X,K1.Value.Z,K1.Value.W);
	}
	// dev: -gxcampview=N sets a scene for -wwshot: 1 the camp things in front of the player, 2 the oil seep, 3 the running observatory,
	// 4 a line from ore to plates, 5 a deck with its ramp and a lifted belt, 6 pumps, pipes and plants, 7 the other machines, 8 a house and the grid, 9 a belt that needs a lift, 10 a sorter, drones, a trap and a roast, 11-14 the places, 15-18 the rich beds, 19-22 the four farther places, 23 water on two levels and what comes after the end,
	// 24 the line from ore to plates with the big machines, on the flattest bed of iron, 25 there the large generator, fed by a pipe. -gxcut=seconds takes its wire from the wind to the pole away so long after.
	static double WireAt=0;static int32 CutFrom=0,CutTo=0;
	if(WireAt>0&&C->GetWorld()->GetTimeSeconds()>WireAt)
	{
		WireAt=0;
		if(const int32 At=S->Links.IndexOfByPredicate([&](const FGXLink& L){return L.From==CutFrom&&L.To==CutTo;});At!=INDEX_NONE)DropLink(At);
		UE_LOG(LogTemp,Display,TEXT("GENESIS VIEW the wire is taken away"));
	}
	if(static int32 View=[]{int32 V=0;FParse::Value(FCommandLine::Get(),TEXT("gxcampview="),V);return V;}();View&&NoSave&&C->GetWorld()->GetTimeSeconds()>6) // after -wwat has stood him in his place
	{
		auto Stand=[&](FVector At,FVector To){At=Land(At);C->SetActorLocation(At+FVector(0,0,105));if(auto* PC=C->GetController())PC->SetControlRotation((To-At-FVector(0,0,165)).Rotation());};
		const FVector Here=C->GetActorLocation();
		if(View==1)
		{
			const int32 N=S->Units.Num();
			AddUnit("Campfire",Land(Here+FVector(330,-60,0)),0);AddUnit("Bed",Land(Here+FVector(430,170,0)),70);AddUnit("Lamp",Land(Here+FVector(560,-230,0)),120);AddUnit("Bio",Land(Here+FVector(1100,-500,0)),0);
			S->Units[N].Input.Add({"Wood",5});S->Units[N+3].Input.Add({"Wood",20});AddLink(S->Units[N+3].Id,S->Units[N+2].Id,"Wire");
			Stand(Here,Land(Here+FVector(430,0,0))+FVector(0,0,50));
		}
		if(View==2)Stand(S->Oil+FVector(-420,0,0),S->Oil);
		if(View==3&&Station.IsValid()){Awaken(true);Stand(Station->GetActorLocation()+FVector(-1100,250,0),Station->GetActorLocation()+FVector(0,0,520));}
		if(View>3)
		{
			const int32 N=S->Units.Num();
			FVector From0=Here;float Along=0; // where the scene begins and which way it runs
			auto Lay=[&](const FVector& Off){return From0+FRotator(0,Along,0).RotateVector(Off);};
			auto Put=[&](const char* K,double X,double Y,double Up=0,float Turn=0,bool bBig=false){const FVector P=Land(Lay(FVector(X,Y,0)));AddUnit(K,FVector(P.X,P.Y,P.Z+Up),Turn+Along,0,0,bBig);return S->Units.Last().Id;};
			auto Tie=[&](int32 A,int32 B,const char* K="Wire"){AddLink(A,B,K);};
			auto Give=[&](int32 Id,const char* K,int32 Count){S->Units[S->Index[Id]].Input.Add({K,Count});};
			FVector Eye(700,-1000,0),To(700,0,60);
			if(View==4)
			{
				const int32 Gen=Put("Bio",-350,300),Pole=Put("Pole",450,260),Mine=Put("Miner",0,0),Melt=Put(FCString::Strifind(FCommandLine::Get(),TEXT("-gxore="))?"Chest":"Smelter",470,0),Press=Put("Press",940,0),Box=Put("Chest",1410,0);
				FString Ore="IronOre";FParse::Value(FCommandLine::Get(),TEXT("gxore="),Ore);S->Units[S->Index[Mine]].Ore=*Ore;Give(Gen,"Wood",30);
				Tie(Gen,Pole);Tie(Pole,Mine);Tie(Pole,Melt);Tie(Pole,Press);Tie(Mine,Melt,"Belt");Tie(Melt,Press,"Belt");Tie(Press,Box,"Belt");
			}
			if(View==5)
			{
				const double Deck=Land(Here+FVector(1700,0,0)).Z-Land(Here).Z+456;
				const int32 Wind=Put("Windmill",-500,900),Pole=Put("Pole",-100,500),Mine=Put("Miner",300,700);
				Put("Ramp",900,0,56);AddUnit("Platform",S->Units.Last().Pos+FVector(800,0,400),0);AddUnit("Platform",S->Units.Last().Pos+FVector(0,800,0),0);
				AddUnit("Chest",S->Units.Last().Pos+FVector(-150,-150,0),0);
				const int32 Box=S->Units.Last().Id;S->Units[S->Index[Mine]].Ore="CopperOre";
				Tie(Wind,Pole);Tie(Pole,Mine);Tie(Mine,Box,"Belt");
				Eye=FVector(300,-1300,0);To=FVector(1300,300,Deck*.6);
			}
			if(View==6)
			{
				const int32 Pump=Put("Pump",0,0),Coal=Put("CoalGen",600,0),Well=Put("OilRig",0,600),Still=Put("Refinery",600,600),Fuel=Put("FuelGen",1200,600),Pole=Put("Pole",300,330),Wind=Put("Windmill",1500,1500);
				Give(Coal,"Coal",30);Give(Coal,"Water",8);Give(Fuel,"Fuel",8);
				Tie(Coal,Pole);Tie(Pole,Pump);Tie(Pole,Well);Tie(Pole,Still);Tie(Wind,Fuel);Tie(Pump,Coal,"Pipe");Tie(Well,Still,"Pipe");Tie(Still,Fuel,"Pipe");
				Eye=FVector(500,-900,0);To=FVector(600,300,80);
			}
			if(View==7)
			{
				const char* Kinds[]={"Assembler","Server","Splitter","Merger","Kiln","Battery","Switch","Bench"};
				for(int32 I=0;I<8;I++)Put(Kinds[I],(I%4)*400,(I/4)*450);
				Eye=FVector(600,-800,0);To=FVector(600,200,60);
			}
			if(View==8)
			{
				const FVector At=Land(Here+FVector(500,0,0))+FVector(0,0,30);
				AddUnit("Base",At,0);
				AddUnit("Door",At+FVector(-150,0,0),0);AddUnit("Window",At+FVector(0,-150,0),90);AddUnit("Wall",At+FVector(150,0,0),0);AddUnit("Wall",At+FVector(0,150,0),90);
				const int32 T0=Put("Tower",1300,-200),T1=Put("Tower",1500,2200),Pole=Put("Pole",900,-300),Wind=Put("Windmill",1900,500),Lamp=Put("Lamp",250,-420);
				Tie(Wind,T0);Tie(T0,T1);Tie(T0,Pole);Tie(Pole,Lamp);
				Eye=FVector(-300,-800,0);To=FVector(700,0,180);
			}
			if(View==9)
			{
				const int32 Wind=Put("Windmill",-700,600),Mine=Put("Miner",0,0);
				Put("Platform",900,0,456);AddUnit("Chest",S->Units.Last().Pos+FVector(-250,0,0),0);
				const int32 Box=S->Units.Last().Id;S->Units[S->Index[Mine]].Ore="IronOre";
				Tie(Wind,Mine);Tie(Mine,Box,"Belt");
				Eye=FVector(250,-1000,0);To=FVector(450,0,220);
			}
			if(View==10)
			{
				// A mixed chest sorted, one half flown away by a drone; a trap and a fire with meat on it beside them.
				const int32 Gen=Put("FuelGen",-300,500),Box=Put("Chest",0,0),Sort1=Put("Sorter",420,0),Far1=Put("Chest",420,520),Port=Put("DronePort",880,0),End=Put("DronePort",880,2600);
				Give(Gen,"Fuel",20);Give(Box,"IronOre",80);Give(Box,"CopperOre",80);S->Units[S->Index[Sort1]].Recipe="CopperOre";
				Tie(Gen,Sort1);Tie(Sort1,Port);Tie(Box,Sort1,"Belt2");Tie(Sort1,Port,"Belt2");Tie(Sort1,Far1,"Belt");Tie(End,Gen);Tie(Port,End,"Air");
				Put("Trap",150,-420);Put("Campfire",500,-420);S->Units.Last().Input={{"Wood",4},{"Meat",3}};
				Eye=FVector(300,-1100,0);To=FVector(550,0,150);
			}
			if(View==23)
			{
				// Water pushed up to a tank on a deck by a booster, and the machines GENESIS gives.
				S->Milestones.AddUnique("Genesis");
				const int32 Fus=Put("Fusion",900,700),Pump=Put("Pump",-400,0),Boost1=Put("Booster",0,0),Low=Put("Tank",0,500),Syn=Put("Synth",1300,0);
				Put("Platform",700,0,556);AddUnit("Tank",S->Units.Last().Pos,0);
				const int32 High=S->Units.Last().Id;
				Give(Fus,"Water",20);S->Units[S->Index[Low]].Input={{"Water",250}};
				Tie(Fus,Pump);Tie(Fus,Boost1);Tie(Fus,Syn);Tie(Pump,Boost1,"Pipe");Tie(Boost1,High,"Pipe");Tie(Low,Fus,"Pipe");
				Eye=FVector(300,-1500,0);To=FVector(700,200,250);
			}
			if(View==24||View==25) // the flattest bed of iron and the way the line runs from it
			{
				const bool bFree=FParse::Param(FCommandLine::Get(),TEXT("wwmannequin")); // pictures anyone may look at: not on the ground of the vale, nor where it runs out
				double Flat=1e9;
				for(const auto& L:Lodes)if(L.Item=="IronOre"&&!LodeTaken(L))for(int32 Way=0;Way<24;Way++)
				{
					const FQuat Q=FRotator(0,15.f*Way,0).Quaternion();
					double Low=L.Seat.Z,High=Low;
					for(double X=0;X<=2800;X+=350)for(double Y:{-900.,0.,900.})
					{
						const FVector P=Land(L.Seat+Q.RotateVector(FVector(X,Y,0)));
						Low=FMath::Min(Low,InWater(P)?-1e9:P.Z);High=FMath::Max(High,P.Z);
					}
					if(bFree&&FMath::Max(FMath::Abs(L.Seat.X-6000),FMath::Abs(L.Seat.Y-12000))<34500)High+=1e6;
					if(High-Low<Flat){Flat=High-Low;From0=L.Seat;Along=15.f*Way;}
				}
				UE_LOG(LogTemp,Display,TEXT("GENESIS VIEW the line begins at %s, runs to %.0f degrees, the ground under it differs by %.0f cm"),*From0.ToCompactString(),Along,Flat);
			}
			if(View==25)
			{
				// Fuel out of a tank into the generator at its real size, and what it drives.
				// -gxplant=CoalGen, Bio or Fusion puts another plant in its place.
				FString Which=TEXT("FuelGen");FParse::Value(FCommandLine::Get(),TEXT("gxplant="),Which);
				const bool bCoal=Which==TEXT("CoalGen"),bBio=Which==TEXT("Bio"),bCore=Which==TEXT("Fusion"),bWet=!bCoal&&!bBio;
				const char *Its=bCoal?"CoalGen":bBio?"Bio":bCore?"Fusion":"FuelGen",*Eats=bCoal?"Coal":bBio?"Biomass":bCore?"Water":"Fuel";
				const int32 Box=Put(bWet?"Tank":"Chest",500,0),Gen=Put(Its,1500,0,0,0,true),Pole=Put("Pole",1500,480),Melt=Put("Smelter",2400,0,0,0,true),Lamp=Put("Lamp",1950,420);
				Give(Box,Eats,200);Give(Gen,Eats,16);Give(Melt,"IronOre",40);
				if(bCoal){const int32 Butt=Put("Tank",500,-420);Give(Butt,"Water",200);Give(Gen,"Water",16);Tie(Butt,Gen,"Pipe");}
				Tie(Box,Gen,bWet?"Pipe":"Belt");Tie(Gen,Pole);Tie(Pole,Melt);Tie(Pole,Lamp);
				Eye=FVector(900,-1300,0);To=FVector(1500,0,170);
			}
			if(View==24)
			{
				const int32 Mine=Put("Miner",0,0,0,0,true),Melt=Put("Smelter",1000,0,0,0,true),Press=Put("Press",1700,0,0,0,true),Box=Put("Container",2500,0),Pole=Put("Pole",1350,420);
				const int32 Wind1=Put("Windmill",100,1500),Wind2=Put("Windmill",1350,1700),Wind3=Put("Windmill",2600,1500);
				S->Units[S->Index[Mine]].Ore="IronOre";
				Tie(Wind1,Wind2);Tie(Wind3,Wind2);Tie(Wind2,Pole);Tie(Pole,Mine);Tie(Pole,Melt);Tie(Pole,Press);
				Tie(Mine,Melt,"Belt");Tie(Melt,Press,"Belt");Tie(Press,Box,"Belt");
				if(double After=0;FParse::Value(FCommandLine::Get(),TEXT("gxcut="),After)){WireAt=C->GetWorld()->GetTimeSeconds()+After;CutFrom=Wind2;CutTo=Pole;}
				Eye=FVector(1250,-1900,0);To=FVector(1250,0,150);
			}
			if(View==26)
			{
				// Things lying as they are dropped, six in a row, a bed behind them and a fire beside them. -gxitem=Gear,Copper only those; -gxshade a deck over them.
				// One of them close by: -gxby=GX_Gear,-60,0,40,0,-30.
				FString Which=TEXT("Copper,Ingot,Plate,Gear,Motor,Filter,IronOre,CopperOre,Titanium,Quartz,Sulfur,Sand,Fiber,Rope,Coat,Model");FParse::Value(FCommandLine::Get(),TEXT("gxitem="),Which,false);
				TArray<FString> Kinds;Which.ParseIntoArray(Kinds,TEXT(","));
				for(int32 I=0;I<Kinds.Num();I++)
				{
					const FName K(*Kinds[I]);
					if(!Model(K)){UE_LOG(LogTemp,Error,TEXT("GENESIS VIEW no model for %s"),*Kinds[I]);continue;}
					AddPickup(K,Land(Lay(FVector(150+75*(I/6),(I%6-(FMath::Min(Kinds.Num(),6)-1)*.5)*75,0))),1,-900000-I,Along+15);
				}
				Put("Bed",150+75*(Kinds.Num()/6+1)+90,0,0,90);
				Put("Campfire",230,320);S->Units.Last().Input={{"Wood",5}};
				if(FParse::Param(FCommandLine::Get(),TEXT("gxshade")))Put("Platform",250,0,300);
				Eye=FVector(-40,0,0);To=FVector(260,0,10);
			}
			if(View==27)
			{
				// The large machines that came last: pump, tank, synthesiser, servers, oil well and refinery in a line, two wind turbines behind them.
				const int32 Pump1=Put("Pump",0,0,0,0,true),Butt=Put("Tank",800,0,0,0,true),Synth=Put("Synth",1600,0,0,0,true),Box=Put("Container",2300,0),Rack=Put("Server",3200,0,0,0,true),Well=Put("OilRig",4200,0,0,0,true),Still=Put("Refinery",5000,0,0,0,true);
				const int32 Wind1=Put("Windmill",1000,1500,0,0,true),Wind2=Put("Windmill",3000,1500,0,0,true),Core=Put("Fusion",-1600,300,0,0,true),Low=Put("Pole",1200,480),High=Put("Pole",3600,480);
				S->Units[S->Index[Core]].Fuel=1e7f;Give(Core,"Water",16);Give(Butt,"Water",250);Give(Synth,"Filter",8);Give(Synth,"Circuit",8);Give(Rack,"NeuralChip",16);
				Tie(Pump1,Butt,"Pipe");Tie(Butt,Synth,"Pipe");Tie(Synth,Box,"Belt");
				Tie(Core,Low);Tie(Low,High);Tie(Wind1,Low);Tie(Wind2,High);Tie(Low,Pump1);Tie(Low,Synth);Tie(High,Rack);Tie(High,Well);Tie(High,Still);Tie(Well,Still,"Pipe");
				Eye=FVector(1500,-2300,0);To=FVector(1900,0,350);
			}
			// 11 to 14: the crew's places. 15 to 18: the rich beds.
			const auto& Spots=View>14&&View<19?S->Outer:S->Places;
			if(const int32 At1=View>18?View-15:View>14?View-15:View-11;View>10&&View<23&&Spots.IsValidIndex(At1)){const FVector D=Spots[At1].Pos-Here;const double Off=View>14?2600:950;Eye=FVector(D.X-Off,D.Y-Off*.5,0);To=FVector(D.X,D.Y,120);}
			for(int32 I=0;I<450;I++)S->Simulate(.1f);
			for(int32 I=N;I<S->Units.Num();I++)UE_LOG(LogTemp,Display,TEXT("GENESIS VIEW %s live %d, in %d kinds, out %d kinds"),*S->Units[I].Kind.ToString(),S->Units[I].Live,S->Units[I].Input.Num(),S->Units[I].Output.Num());
			for(const auto& L:S->Links)UE_LOG(LogTemp,Display,TEXT("GENESIS VIEW %s %.0f cm carries %d"),*L.Kind.ToString(),L.Length,L.Load.Num());
			// -gxviewfrom=x,y,z,tox,toy,toz: another place to look from, in cm from where the scene was laid out, x along the line of scene 24; z over the eyes.
			FString From;TArray<FString> V;
			double Lift=0;
			if(FParse::Value(FCommandLine::Get(),TEXT("gxviewfrom="),From,false)&&From.ParseIntoArray(V,TEXT(","))==6)
			{Eye=FVector(FCString::Atod(*V[0]),FCString::Atod(*V[1]),0);Lift=FCString::Atod(*V[2]);To=FVector(FCString::Atod(*V[3]),FCString::Atod(*V[4]),FCString::Atod(*V[5]));}
			const FVector Foot=Land(Lay(Eye)),Aim3=Land(Lay(FVector(To.X,To.Y,0)))+FVector(0,0,To.Z);
			if(Lift>0)C->GetCharacterMovement()->DisableMovement(); // held up there for the picture
			C->SetActorLocation(Foot+FVector(0,0,105+Lift));
			if(auto* PC=C->GetController())PC->SetControlRotation((Aim3-Foot-FVector(0,0,165+Lift)).Rotation());
		}
		Afloat=C->GetWorld()->GetTimeSeconds()+4; // once the grass has grown there
		S->Held=NAME_None;View=0;
	}
#endif
}
void UGenesisSession::CampTick(float Dt)
{
	const FWWStep Timed1(TEXT("the camp"));
	if(!bPlaced)return;
	if((ShadeClock+=Dt)>.5f){ShadeClock=0;Shades();HouseLight();}
	TorchTick(Dt);
	const float Clock=C->GetWorld()->GetTimeSeconds();
	FireTick(Clock);
	if(bLantern)
	{
		if(C->Inventory->CountOf("Lantern")<=0)Lantern(); // dropped
		else LanternLight->SetIntensity(11*(1+.05f*FMath::PerlinNoise1D(Clock*5)));
	}
	if(Sleep>0)
	{
		Sleep-=Dt;
		if(!bSlept&&Sleep<1.6f){bSlept=true;if(!Signal->Dream(true)){PassNight();UWWUserSettings::Get()->Rise();}}
	}
	if(Finale>0)Finale-=Dt;
	if((GrowClock+=Dt)>3){GrowClock=0;GrowBack();}
	// The first dusk says what helps against it, while there is still light to do it by.
	if(const float H=Hour();H>17&&H<19.5f&&!S->Milestones.Contains("Dusk"))
	{
		S->Milestones.Add("Dusk");
		Self("dark");
		const bool bBed=S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="Bed";});
		if(!MayBuild("Campfire")){Feedback(GX("Bir saata qaranlıq düşür. Evi bitir: tonqal və çarpayı ondan sonra açılır","Dark in an hour. Finish the house: the campfire and the bed open after it","Bir saate karanlık çöker. Evi bitir: kamp ateşi ve yatak ondan sonra açılır"));ToastTime=8;}
		else if(!bBed){Feedback(GX("Bir saata qaranlıq düşür. Çarpayı, tonqal və ya fənər hazırla","Dark in an hour. Make a bed, a campfire or a lantern","Bir saate karanlık çöker. Yatak, kamp ateşi veya fener yap"));ToastTime=8;}
		else if(C->Inventory->CountOf("Lantern")<=0){Feedback(GX("Bir saata qaranlıq düşür. Çarpayıda səhərə qədər yatmaq olar","Dark in an hour. The bed takes you to the morning","Bir saate karanlık çöker. Yatakta sabaha kadar uyunur"));ToastTime=8;}
	}
	bool Trip=false;
	for(int32 I:S->Machines)Trip|=S->Units[I].Tripped;
	if(Trip&&!bTripped){Self("overload");Feedback(GX("Şəbəkə yükləndi və söndü. Generator əlavə et","Grid overloaded and off. Add a generator","Şebeke aşırı yüklendi. Jeneratör ekle"));ToastTime=6;C->Sound(C->UiBack,.6f);}
	bTripped=Trip;
	// With the core running, two rains out of three no longer come.
	if(!TestWeather&&S->Milestones.Contains("Genesis"))Weather=Spell()%5==2&&Spell()%15!=2?0:-1;
	DevCamp();
}

// ---- sleep
void UGenesisSession::LieDown()
{
	if(Sleep>0)return;
	if(!BedTime()){Self("bed.day");Feedback(GX("Yalnız gecə yatmaq olar.   18:00 – 05:30","You can sleep only at night.   18:00 – 05:30","Yalnızca gece uyunur.   18:00 – 05:30"));return;}
	Sleep=3.2f;bSlept=false;
	C->GetCharacterMovement()->StopMovementImmediately();
}
// To half past six. The factory works through the night (PassTo, GenesisEnd.cpp), fires burn down and trees grow, as if it had been waited out.
void UGenesisSession::PassNight()
{
	const float Fed1=S->Food;
	Jot(TEXT("slept"));
	const bool Morning=FGXCoop::Get().Night(); // with two, it passes when both have lain down
	if(Morning)SkipNight();
	C->Health=100;S->Food=FMath::Max(0.f,Fed1-22*S->Need());
	SavePoint();Checkpoint();Save();
	Feedback(Morning?GX("Sabahın xeyir","Good morning","Günaydın"):GX("Dincəldin. Dostun da uzananda gecə keçəcək","You have rested. The night passes once your friend lies down too","Dinlendin. Arkadaşın da uzanınca gece geçecek"));
}
void UGenesisSession::SkipNight()
{
	auto& Co=FGXCoop::Get();
	Co.Gather();
	PassTo(Signal->Wakes(6.5f));
	Signal->Slept();
	Co.Settle();
	GrowBack();
}

// ---- what grows back
static constexpr float GXTreeSeconds=2160,GXOreSeconds=900; // half a day, and a fifth of one
void UGenesisSession::Fell(FVector At,FVector Where)
{
	if(S->Cut.ContainsByPredicate([&](const FVector& P){return UGenesisSave::SameTree(P,At);}))return;
	S->Cut.Add(At);S->CutAt.Add(S->Time);
	if(S->FirstCut.IsZero())S->FirstCut=S->Cut[0];
	SelfFell(At); // what he says of it he says when it lies (Startle)
	S->CutWhere.SetNum(S->Cut.Num());S->CutWhere.Last()=Where;
}
bool UGenesisSession::BuiltOn(FVector At)
{
	bool bBuilt=false;
	EachPiece([&](const FGXUnit& U)
	{
		if(FVector::DistSquared2D(U.Pos,At)>2000*2000)return;
		FVector Mid1;const FVector Room1=RoomOf(U.Kind,U.Pos,FRotator(0,U.Yaw,0).Quaternion(),Mid1);
		bBuilt|=FVector::Dist2D(U.Pos,At)<330||FVector::Dist2D(Mid1,At)<Room1.Size2D()+60; // a large thing reaches further than its middle
	});
	return bBuilt;
}
void UGenesisSession::PutBack(int32 Id)
{
	FGXLain X;
	if(!LooseWas.RemoveAndCopyValue(Id,X)||!X.From.IsValid())return;
	FTransform Now;
	if(X.From->GetInstanceTransform(X.At,Now,true)&&Now.GetScale3D().GetAbsMax()<.005&&Now.GetLocation().Equals(X.Was.GetLocation(),4)&&!BuiltOn(X.Was.GetLocation()))
		X.From->UpdateInstanceTransform(X.At,X.Was,true,true,true);
}
void UGenesisSession::LayBack(FVector Here)
{
	for(int32 I=Items.Num()-1;I>=0;I--)
	{
		if(!UGenesisSave::IsLoose(Items[I].Id)||(Items[I].Model.IsValid()&&FVector::DistSquared2D(Items[I].Model->GetActorLocation(),Here)<1500*1500))continue;
		PutBack(Items[I].Id);
		if(Items[I].Model.IsValid())Items[I].Model->Destroy();
		Items.RemoveAt(I);Pickup=-1;
	}
	if(bGuest)return; // what comes back is told by the friend's PC
	const auto& Co=FGXCoop::Get();
	for(int32 I=S->Lifted.Num()-1;I>=0;I--)
	{
		if(!S->LiftedAt.IsValidIndex(I)||S->Time-S->LiftedAt[I]<GXTreeSeconds)continue;
		if(const FGXLain* X=LooseWas.Find(S->Lifted[I]);X&&X->From.IsValid()&&(FVector::DistSquared2D(X->Was.GetLocation(),Here)<1500*1500||(Co.Two()&&FVector::DistSquared2D(X->Was.GetLocation(),Co.They.At)<1500*1500)||BuiltOn(X->Was.GetLocation())))continue;
		PutBack(S->Lifted[I]);
		S->Lifted.RemoveAt(I);S->LiftedAt.RemoveAt(I);
	}
}
// A tree or an ore boulder is back when its time has come, nobody is near enough to see it appear, and nothing was
// built where it stood.
void UGenesisSession::Grub()
{
	for(const auto& U:S->Units)
	{
		if(!U.Big||FVector::DistSquared2D(U.Pos,C->GetActorLocation())>8000.*8000)continue;
		const FQuat R=FRotator(0,U.Yaw,0).Quaternion();
		FVector Mid1;const FVector Half1=RoomOf(U.Kind,U.Pos,R,Mid1);
		for(TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
		{
			if(!A->bSpent||A->Item!="Wood"||A->Fallen()||A->IsHidden())continue;
			const FVector Off=R.UnrotateVector(A->GetActorLocation()-Mid1).GetAbs();
			if(Off.X>Half1.X+15||Off.Y>Half1.Y+15||Off.Z>Half1.Z+400)continue;
			A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false); // Regrow shows it again, once the thing over it is gone
		}
	}
}
void UGenesisSession::GrowBack()
{
	Grub();
	LayBack(C->GetActorLocation());
	if(bGuest||S->Cut.IsEmpty()||S->CutAt.Num()!=S->Cut.Num())return;
	const auto& Co=FGXCoop::Get();
	for(TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
	{
		if(!A->bSpent)continue;
		const FVector At=A->GetActorLocation();
		const int32 I=S->Cut.IndexOfByPredicate([&](const FVector& P){return UGenesisSave::SameTree(P,At);});
		if(I<0||S->Time-S->CutAt[I]<(A->Item=="Wood"?GXTreeSeconds:GXOreSeconds))continue;
		if(FVector::DistSquared2D(At,C->GetActorLocation())<1500*1500||(Co.Two()&&FVector::DistSquared2D(At,Co.They.At)<1500*1500))continue;
		if(BuiltOn(At))continue;
		A->Regrow();
		S->Cut.RemoveAt(I);S->CutAt.RemoveAt(I);if(S->CutWhere.IsValidIndex(I))S->CutWhere.RemoveAt(I);
	}
}

// ---- oil
// The maps mark beds of stone, coal and iron, but no oil. One seep is found on level ground away from the camp and the
// beds, once, and kept in the save: what stands around must not move it.
void UGenesisSession::FindOil()
{
	if(Deposits.IsEmpty()||Slot!=TEXT("Genesis_FirVale")||Deposits.ContainsByPredicate([](const FGXDeposit& D){return D.Item=="Oil";}))return;
	FRandomStream R(9021);
	for(int32 Try=0;Try<900&&S->Oil.IsZero();Try++)
	{
		const FVector P=Land(FVector(ValeX+R.FRandRange(-4300,4300),ValeY+R.FRandRange(-4300,4300),Origin.Z));
		if(P.Z<-1000000||FVector::Dist2D(P,Origin)<1800||(!Mud.IsEmpty()&&Wetland(P)))continue;
		if(Deposits.ContainsByPredicate([&](const FGXDeposit& D){return FVector::Dist2D(D.Pos,P)<D.Radius+900;}))continue;
		if(S->Units.ContainsByPredicate([&](const FGXUnit& U){return FVector::Dist2D(U.Pos,P)<700;}))continue;
		// Room for the well on at least three sides of the pool.
		int32 Sides=0;
		for(int32 I=0;I<8;I++)
		{
			const FVector At=Land(P+FRotator(0,45*I,0).Vector()*330);
			Sides+=FMath::Abs(At.Z-P.Z)<60&&Level(At,0,"OilRig",20);
		}
		if(Sides>=3&&Level(P,0,"OilRig",14))S->Oil=P;
	}
	if(S->Oil.IsZero()){UE_LOG(LogTemp,Warning,TEXT("GENESIS no place for the oil seep; wells may stand anywhere"));return;}
	Deposits.Add({"Oil",S->Oil,600});
	Spawn("Seep",S->Oil,float(int32(S->Oil.X)%360),false);
	UE_LOG(LogTemp,Display,TEXT("GENESIS oil seep at %s"),*S->Oil.ToCompactString());
}

// The map marks no copper, and its beds hold a machine or two. The game finds the rest itself: copper near the camp, and
// wide level beds further out with room for a row of miners. Found once and kept in the save, like the oil.
void UGenesisSession::FindBeds()
{
	if(Deposits.IsEmpty()||Slot!=TEXT("Genesis_FirVale"))return;
	struct FWant{FName Item;float Radius;bool Far;};
	const FWant Wants[]={{"CopperOre",900,false},{"IronOre",1400,true},{"CopperOre",1300,true},{"Coal",1300,true},{"Stone",1300,true}};
	if(S->Beds.IsEmpty())
	{
		FRandomStream R(6143);
		for(const auto& Want:Wants)
		{
			FGXBed Best; int32 Most=3;
			const double Reach=Want.Far?ValeNear-1600:4300;
			for(int32 Try=0;Try<260&&Most<13;Try++)
			{
				const FVector Flat(ValeX+R.FRandRange(-Reach,Reach),ValeY+R.FRandRange(-Reach,Reach),Origin.Z);
				if(Want.Far&&FMath::Max(FMath::Abs(Flat.X-ValeX),FMath::Abs(Flat.Y-ValeY))<5000+Want.Radius)continue;
				if(FVector::Dist2D(Flat,Origin)<1800||(!Mud.IsEmpty()&&Wetland(Flat)))continue;
				if(Deposits.ContainsByPredicate([&](const FGXDeposit& D){return FVector::Dist2D(D.Pos,Flat)<D.Radius+Want.Radius+300;}))continue;
				if(S->Beds.ContainsByPredicate([&](const FGXBed& B){return FVector::Dist2D(B.Pos,Flat)<B.Radius+Want.Radius+300;}))continue;
				if(S->Units.ContainsByPredicate([&](const FGXUnit& U){return FVector::Dist2D(U.Pos,Flat)<Want.Radius+300;}))continue;
				const FVector P=Land(Flat);
				if(P.Z<-1000000)continue;
				int32 Room=Level(P,0,"Miner",13);
				for(int32 I=0;I<12;I++)Room+=Level(Land(P+FRotator(0,30*I,0).Vector()*Want.Radius*(I%2?.35f:.7f)),0,"Miner",13);
				if(Room>Most){Most=Room;Best.Item=Want.Item;Best.Pos=P;Best.Radius=Want.Radius;}
			}
			if(Most>3)S->Beds.Add(Best);
			else UE_LOG(LogTemp,Warning,TEXT("GENESIS no level place for a bed of %s"),*Want.Item.ToString());
		}
	}
	for(const auto& B:S->Beds)
	{
		Deposits.Add({B.Item,B.Pos,B.Radius});
		UE_LOG(LogTemp,Display,TEXT("GENESIS bed of %s at %s, %.0f m"),*B.Item.ToString(),*B.Pos.ToCompactString(),B.Radius/100);
	}
	// What stands on them: outcrops along the rim, the ones nearer the middle small enough to break up by hand; and a wood
	// between the beds. Every place is looked up before anything is put down, or one stone would lie on another.
	struct FStand{FName Look;FName Item;FTransform At;UStaticMesh* Mesh;};
	TArray<FStand> Stands;
	FRandomStream R(3371);
	auto Put=[&](FName Look,FName Item,FVector P,float Size,float Sink,UStaticMesh* Mesh)
	{
		const float Heading=R.FRandRange(0.f,360.f);
		P=Land(P);
		if(P.Z>-1000000&&Mesh)Stands.Add({Look,Item,FTransform(FRotator(0,Heading,0),P-FVector(0,0,Sink*Size+(Item=="Wood"?0:Dip(P,85*Size))),FVector(Size)),Mesh});
	};
	for(const auto& B:S->Beds)
	{
		const FName Look(*(TEXT("Outcrop")+B.Item.ToString()));
		const bool ByHand=B.Item=="CopperOre"||B.Item=="IronOre";
		const int32 Rim=B.Radius>1000?11:7;
		for(int32 I=0;I<Rim;I++)Put(Look,NAME_None,B.Pos+FRotator(0,360.f*I/Rim+R.FRandRange(-12.f,12.f),0).Vector()*B.Radius*R.FRandRange(.94f,1.1f),R.FRandRange(.7f,1.35f),14,Model(Look));
		for(int32 I=0;I<(ByHand?6:0);I++)Put(Look,B.Item,B.Pos+FRotator(0,60.f*I+R.FRandRange(-20.f,20.f),0).Vector()*B.Radius*R.FRandRange(.72f,.84f),R.FRandRange(.42f,.6f),14,Model(Look));
	}
	auto Prop=[](const TCHAR* Folder,const TCHAR* Mesh){return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"),Folder,Mesh,Mesh));};
	UStaticMesh* Firs[]={Prop(TEXT("fir_tree_01"),TEXT("SM_Fir_A")),Prop(TEXT("fir_tree_01"),TEXT("SM_Fir_B")),Prop(TEXT("fir_tree_01"),TEXT("SM_Fir_C"))};
	for(int32 I=0;I<260;I++)
	{
		const FVector P(ValeX+R.FRandRange(-ValeNear-1500,ValeNear+1500),ValeY+R.FRandRange(-ValeNear-1500,ValeNear+1500),Origin.Z);
		const float Size=R.FRandRange(.8f,1.25f);
		if(FMath::Max(FMath::Abs(P.X-ValeX),FMath::Abs(P.Y-ValeY))<5200)continue; // the middle has its own wood
		if(FMath::PerlinNoise2D(FVector2D(P)/3400.)<-.08)continue; // in stands, with clearings between to build in
		if(S->Beds.ContainsByPredicate([&](const FGXBed& B){return FVector::Dist2D(B.Pos,P)<B.Radius+500;}))continue;
		Put(NAME_None,"Wood",P,Size,26,Firs[I%3]);
	}
	int32 Trees=0;
	for(const auto& T:Stands)
	{
		const auto* Brook=AWWStream::Of(C,T.At.GetLocation());
		if(Brook&&Brook->By(T.At.GetLocation(),170))continue; // none in the stream; the rest stand where every save knows them
		if(T.Item.IsNone())
		{
			auto* Big=Spawn(T.Look,T.At.GetLocation(),T.At.Rotator().Yaw);
			Big->SetActorScale3D(T.At.GetScale3D());
			Big->Tags.Add("Rim");
			if(T.Look=="OutcropCopperOre"||T.Look=="OutcropIronOre")Big->Tags.Add("Small"); // there are small ones beside it
			continue;
		}
		const bool Tree=T.Item=="Wood"; Trees+=Tree;
		auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),T.At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		N->Mesh->SetStaticMesh(T.Mesh);
		N->Item=T.Item; N->RequiredTool=Tree?EWWTool::Axe:EWWTool::Pickaxe; N->Hits=6; N->YieldPerHit=Tree?2:1; N->TrunkRadius=Tree?28:0;
		if(Tree)N->SpentMesh=Prop(TEXT("tree_stump_01"),TEXT("tree_stump_01"));
		N->FallSeconds=Tree?2.6f:0.f;
		N->FinishSpawning(T.At);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS %d beds found, %d stones and %d trees set out"),S->Beds.Num(),Stands.Num()-Trees,Trees);
}

// ---- the core
const TArray<FWWStack>& UGenesisSession::CoreNeeds()
{
	static const TArray<FWWStack> List={{"NeuralChip",25},{"Model",10},{"Computer",10},{"Filter",10}};
	return List;
}
bool UGenesisSession::CoreFull() const
{
	for(const auto& N:CoreNeeds())if(WWStacks::Count(S->Core,N.Item)<N.Count)return false;
	return true;
}
float UGenesisSession::SpareAt(FVector At,bool Firm) const
{
	float Best=-1;
	for(const auto& U:S->Units)
		if(U.Kind=="Pole"&&S->Grids.IsValidIndex(U.Circuit)&&FVector::Dist2D(U.Pos,At)<2000)
		{
			const auto& G=S->Grids[U.Circuit];
			Best=FMath::Max(Best,G.Tripped?0.f:FMath::Max(0.f,Firm?FMath::Min(G.Supply-G.Most,G.Firm):G.Supply-G.Most)); // spare even when all of the machines work
		}
	return Best;
}
// The core must not stop when the wind drops: turbines may carry the rest of the grid, but not it.
float UGenesisSession::CorePower() const {return Station.IsValid()?SpareAt(Station->GetActorLocation(),true):-1;}
void UGenesisSession::FeedCore()
{
	if(S->Milestones.Contains("Genesis")){Feedback(GX("GENESIS işləyir. Hava təmizlənir","GENESIS is running. The air clears","GENESIS çalışıyor. Hava temizleniyor"));return;}
	if(!CoreFull())
	{
		FString Given,Short;
		for(const auto& N:CoreNeeds())
		{
			const int32 Want=N.Count-WWStacks::Count(S->Core,N.Item),Give=FMath::Min(Want,C->Inventory->CountOf(N.Item));
			if(Give>0){C->Inventory->Add(N.Item,-Give);WWStacks::Add(S->Core,N.Item,Give);Given+=FString::Printf(TEXT("+%d %s   "),Give,*Name(N.Item));}
			if(Want>Give)Short+=FString::Printf(TEXT("%s %d/%d   "),*Name(N.Item),N.Count-Want+Give,N.Count);
		}
		if(!Given.IsEmpty())C->Sound(C->ForgeSounds,.8f);
		Feedback(Given.IsEmpty()?Short:Given);ToastTime=5;
		if(CoreFull())S->Milestones.AddUnique("CoreFilled");
		Save();
		return;
	}
	const float Spare=CorePower();
	if(Spare<CorePowerNeed)
	{
		Feedback(Spare<0?GX("Kompüter evinə 20 m-dən yaxın elektrik dirəyi qoy və şəbəkəyə bağla","Put a power pole within 20 m of the computer house and wire it","Bilgisayar evine 20 m içinde bir elektrik direği koy ve bağla")
			:FString::Printf(TEXT("%s   %.0f / %.0f kW"),*GX("Küləkdən asılı olmayan boş güc çatmır","Not enough spare power that does not hang on the wind","Rüzgâra bağlı olmayan boş güç yetersiz"),Spare,CorePowerNeed));
		ToastTime=6;return;
	}
	if(!FGXSignal::Old()){if(FGXCoop::Get().Agree("Core",2)){S->Path=1;Awaken(true);Sort();}return;} // it asks nothing
	bAsk=true;C->Sound(C->UiSelect,.8f); // 1 or 2 answers it (Option)
}
void UGenesisSession::Choose(int32 Way)
{
	bAsk=false;
	if(S->Milestones.Contains("Genesis")||!CoreFull()||!FGXCoop::Get().Agree("Core",Way))return;
	S->Path=Way==1?2:1;
	S->Milestones.AddUnique("AfterStory");S->Milestones.AddUnique("Reins"); // what the question says about dirty machines was agreed to: UGenesisSave::Rein
	Awaken(true);
	Sort();
}
// bNow: the player has just started it. Otherwise a loaded game, where it has long been running.
void UGenesisSession::Awaken(bool bNow)
{
	if(bNow)
	{
		for(int32 I=0;I<3;I++)S->OrderFrom[I]=WWStacks::Count(S->Auto,Order(I).Item); // the orders count from here
		S->EraAt.Last()=S->Time;
	}
	S->Milestones.AddUnique("Genesis");
	if(!Beam&&Station.IsValid())
	{
		auto* Root=Station->GetStaticMeshComponent();
		Beam=NewObject<UStaticMeshComponent>(Station.Get());
		Beam->SetMobility(EComponentMobility::Movable);
		Beam->SetStaticMesh(Model("Cylinder"));
		Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Beam->SetCastShadow(false);
		Beam->SetupAttachment(Root);
		const bool bTall=Root->GetStaticMesh()&&Root->GetStaticMesh()->GetBoundingBox().Max.Z>1000; // the hut with the lattice mast on a corner of its roof (Art/blender/items.py); the old one had it in the middle
		Beam->SetRelativeLocation(bTall?FVector(-80,-60,21740):FVector(0,0,20500));
		Beam->SetRelativeScale3D(FVector(.16,.16,400)); // from the mast 400 m up
		Beam->RegisterComponent();
		if(auto* Glow=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Preview.M_Preview")))
			if(auto* Skin=Beam->CreateDynamicMaterialInstance(0,Glow))Skin->SetVectorParameterValue("Color",FLinearColor(.25f,2.6f,1.7f));
		GXLight(Station.Get(),Root,FVector(0,0,520),60,2600,FLinearColor(.35f,1,.8f));
	}
	if(!bNow)return;
	Finale=18;Hush();
	C->Jolt(5);C->Sound(C->ForgeSounds,1.f);
	Checkpoint();Save();
}

// dev: -genesis -gxtest -gxskip -gxkit -gxcamptest plays every rule of this file through the lines the keys go through.
void UGenesisSession::CampTest()
{
#if !UE_BUILD_SHIPPING
	int32 Fail=0;
	auto Expect=[&](bool Good,const TCHAR* What){UE_LOG(LogTemp,Display,TEXT("GENESIS CAMP %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),What);Fail+=!Good;};
	auto Work=[&](float Seconds){for(int32 I=0;I<int32(Seconds*10);I++)S->Simulate(.1f);};
	auto SetHour=[&](float H){S->Time+=FMath::Fmod(H-Hour()+24.f,24.f)*180.f;};
	const FVector Home=C->GetActorLocation();
	Fail+=DiskTest();
	for(FName K:{FName("Lantern"),FName("Campfire"),FName("Bed"),FName("Lamp"),FName("Flame"),FName("Seep")})Expect(Model(K)!=nullptr,*FString::Printf(TEXT("model %s"),*K.ToString()));
	for(FName K:{FName("Lantern"),FName("Campfire"),FName("Bed"),FName("Lamp")})Expect(S->Def(K)!=nullptr,*FString::Printf(TEXT("recipe %s"),*K.ToString()));
	if(!S->Def("Lamp")||!S->Def("Campfire")||!S->Def("Bed")){UE_LOG(LogTemp,Error,TEXT("GENESIS CAMP TEST FAIL: catalog is old, run Tools/genesis_catalog.py"));return;}

	SetHour(21);
	const auto* State=C->GetWorld()->GetGameState<AWWGameState>();
	Expect(State&&FMath::Abs(State->Hour()-Hour())<.01f,TEXT("sun and clock agree"));
	Expect(bLantern||C->Inventory->CountOf("Lantern")>0,TEXT("lantern owned"));
	const bool Was=bLantern;Lantern();Expect(bLantern!=Was&&LanternLight,TEXT("lantern switches"));

	const int32 First=S->Units.Num();
	AddUnit("Bio",Home+FVector(900,-900,0),0);AddUnit("Lamp",Home+FVector(900,-600,0),0);AddUnit("Campfire",Home+FVector(900,-300,0),0);AddUnit("Bed",Home+FVector(900,0,0),0);
	const int32 Gen=S->Units[First].Id,Lamp=S->Units[First+1].Id;
	S->Units[First].Input.Add({"Wood",30});S->Units[First+2].Input.Add({"Branch",2});
	Work(1);Expect(!S->Units[First+1].Live,TEXT("lamp dark without a wire"));
	AddLink(Gen,Lamp,"Wire");Work(1);
	Expect(S->Units[First+1].Live,TEXT("lamp lit by the grid"));
	Expect(S->Units[First+2].Live,TEXT("campfire burns"));
	LieDown();Expect(Sleep>0&&Frozen(),TEXT("bed takes a sleeper at night"));
	PassNight();Sleep=0;
	Expect(FMath::Abs(Hour()-6.5f)<.05f,TEXT("awake at half past six"));
	Expect(!S->Units[First+2].Live,TEXT("campfire burnt out overnight"));
	SetHour(18.2f);LieDown();Expect(Sleep>0,TEXT("bed is open from six in the evening"));Sleep=0;
	SetHour(12);LieDown();Expect(Sleep<=0,TEXT("no sleep at noon"));

	const int32 Wires=S->Links.Num(),Cable=C->Inventory->CountOf("Cable");
	EraseLink(Wires-1);
	Expect(S->Links.Num()==Wires-1&&Lines.Num()==S->Links.Num()&&C->Inventory->CountOf("Cable")==Cable+1,TEXT("one wire taken down, cable back"));

	AWWResourceNode* Tree=nullptr;
	for(TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)if(A->Item=="Wood"&&!A->bSpent&&FVector::Dist2D(A->GetActorLocation(),Home)>1800){Tree=*A;break;}
	Expect(Tree!=nullptr,TEXT("a tree away from the camp"));
	if(Tree)
	{
		const FVector At=Tree->GetActorLocation();
		auto Down=[&]{Tree->RegrowSeconds=0;for(int32 I=0;I<20&&!Tree->bSpent;I++)Tree->Hit(C->Inventory,EWWTool::Axe,Home);Fell(At);};
		Down();GrowBack();Expect(Tree->bSpent,TEXT("a tree felled just now stays down"));
		S->Time+=GXTreeSeconds+5;
		AddUnit("Chest",At,0);GrowBack();Expect(Tree->bSpent,TEXT("no tree grows through a building"));
		Unit=S->Units.Num()-1;Remove();GrowBack();Expect(!Tree->bSpent&&S->Cut.IsEmpty()&&S->CutAt.IsEmpty(),TEXT("then it stands again"));
	}

	// Water and oil: is there really ground a pump and a well can stand on?
	int32 Wet2=0,Wells=0;
	for(const auto& M:Mud)for(double X=-M.W;X<=M.W;X+=100)for(double Y=-M.W;Y<=M.W;Y+=100)
	{
		const FVector P=Land(FVector(M)+FVector(X,Y,0));
		Wet2+=Wetland(P)&&Level(P,0,Shape("Pump"),26);
	}
	if(const auto* Bed=Deposits.FindByPredicate([](const FGXDeposit& D){return D.Item=="Oil";}))
		for(double X=-600;X<=600;X+=100)for(double Y=-600;Y<=600;Y+=100){const FVector P=Land(Bed->Pos+FVector(X,Y,0));Wells+=FVector::Dist2D(P,Bed->Pos)<=600&&Level(P,0,Shape("OilRig"),20);}
	UE_LOG(LogTemp,Display,TEXT("GENESIS CAMP places: %d for a pump in %d hollows, %d for a well"),Wet2,Mud.Num(),Wells);
	Expect(Mud.IsEmpty()||Wet2>=12,TEXT("a pump has somewhere to stand"));
	Expect(Deposits.IsEmpty()||Slot!=TEXT("Genesis_FirVale")||Wells>=8,TEXT("a well has somewhere to stand"));

	// The stream: wet in the middle, dry on the bank, and a place for a pump along it.
	if(const auto* Brook=AWWStream::Of(C,Origin))
	{
		int32 Wetter=0,Drier=0,Pumps=0,Rows=0;
		for(int32 I=20;I<Brook->Path.Num()-20;I+=20,Rows++)
		{
			const FVector P(Brook->Path[I]),Along=(FVector(Brook->Path[I+2])-FVector(Brook->Path[I-2])).GetSafeNormal2D(),Over(-Along.Y,Along.X,0);
			const FVector Middle=Land(P);
			Wetter+=InWater(Middle)&&P.Z-Middle.Z<90;
			for(double Side:{-1.,1.})
			{
				const FVector Bank=Land(P+Over*Side*(Brook->Path[I].W+FMath::Max(Brook->Banks[I].X,Brook->Banks[I].Y)+90));
				Drier+=!InWater(Bank)&&Bank.Z>P.Z;
				Pumps+=Wetland(Bank)&&Level(Bank,0,Shape("Pump"),26);
			}
		}
		UE_LOG(LogTemp,Display,TEXT("GENESIS CAMP stream: %d of %d places wet in the middle, %d of %d banks dry, %d for a pump"),Wetter,Rows,Drier,Rows*2,Pumps);
		Expect(Wetter>=Rows*.95&&Drier>=Rows*1.8&&Pumps>=6,TEXT("the stream runs in its bed"));
	}

	// A pitched roof over two rooms gets its ridge and its four closed ends, and nothing of them is left when it is gone.
	{
		const int32 Old=S->Units.Num();const FVector P=Land(Home+FVector(-1500,-1500,0))+FVector(0,0,30);
		AddUnit("Base",P,0);const int32 A1=S->Units.Last().Id;AddUnit("Base",P+FVector(300,0,0),0);const int32 B1=S->Units.Last().Id;
		for(int32 I:{0,1})for(int32 S1:{-1,1})AddUnit("Wall",P+FVector(300*I,150*S1,0),90*S1,I?B1:A1);
		AddUnit("RoofSlope",P+FVector(0,0,289.4),0);AddUnit("RoofSlope",P+FVector(300,0,289.4),180);
		Trim();Expect(RoofTrim.Num()==5,*FString::Printf(TEXT("a pitched roof is closed by itself (%d of 5)"),RoofTrim.Num()));
		while(S->Units.Num()>Old){Unit=S->Units.Num()-1;Remove();}
		Trim();Expect(RoofTrim.IsEmpty(),TEXT("and leaves nothing behind"));
	}

	// The end of the story.
	S->Era=UGenesisSave::LastEra;
	for(const auto& N:CoreNeeds()){C->Inventory->Add(N.Item,N.Count);}
	C->Inventory->Add("Filter",-C->Inventory->CountOf("Filter"));
	FeedCore();Expect(!CoreFull()&&WWStacks::Count(S->Core,"NeuralChip")==25,TEXT("core takes what there is"));
	C->Inventory->Add("Filter",10);FeedCore();Expect(CoreFull()&&S->Milestones.Contains("CoreFilled"),TEXT("core full"));
	FeedCore();Expect(!S->Milestones.Contains("Genesis"),TEXT("no start without power"));
	const FVector By=Station->GetActorLocation();
	const int32 P0=S->Units.Num();
	AddUnit("FuelGen",By+FVector(1500,0,0),0);AddUnit("Pole",By+FVector(700,0,0),0);
	S->Units[P0].Input.Add({"Fuel",20});AddLink(S->Units[P0].Id,S->Units[P0+1].Id,"Wire");
	for(int32 I=0;I<20;I++){AddUnit("Windmill",By+FVector(1500,2000+1300*I,0),0);if(I<3)AddLink(S->Units.Last().Id,S->Units[P0+1].Id,"Wire");else AddLink(S->Units.Last().Id,S->Units[S->Units.Num()-2].Id,"Wire");}
	Work(1);
	FeedCore();Expect(!S->Milestones.Contains("Genesis")&&CorePower()<CorePowerNeed,TEXT("a field of turbines does not wake the core"));
	AddUnit("FuelGen",By+FVector(1900,0,0),0);S->Units.Last().Input.Add({"Fuel",20});
	while(S->Units.Num()>P0+3){const int32 I=S->Units.Num()-2;Unit=I;Remove();}
	AddLink(S->Units[P0+2].Id,S->Units[P0+1].Id,"Wire");
	Work(1);
	UE_LOG(LogTemp,Display,TEXT("GENESIS CAMP spare power %.0f kW"),CorePower());
	FeedCore();Expect(bAsk&&!S->Milestones.Contains("Genesis"),TEXT("the core asks who leads"));
	Choose(1);Expect(S->Milestones.Contains("Genesis")&&Beam&&Finale>0&&!bAsk,TEXT("GENESIS started"));
	Expect(S->Path==2&&S->Thrift()<1&&S->Boost()<1.01f&&TaleOf(RadioTales-1)==TaleList().Num()-1,TEXT("and the answer counts"));
	Expect(Shelves[3].ContainsByPredicate([&](int32 I){return S->Catalog->Entries[I].Item=="Fusion";})!=S->Kept("Fusion"),TEXT("the reactor after the end, or kept for the three nights"));
	EraTest();
	UE_LOG(LogTemp,Display,TEXT("GENESIS CAMP TEST %s (%d failed)"),Fail?TEXT("FAIL"):TEXT("PASS"),Fail);
#endif
}
#undef GX
