// Light in the house before there is any current: a torch on the wall and a lamp of clay, on a table or hung from the ceiling. They burn down,
// and are fed and put out with one key. And where the smoke of a kiln comes out: over the roof it stands under.
// The numbers are those of the models (Art/blender/homestead.py), in centimetres, the flame of a torch towards +X from the wall.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWTorch
{
	struct FLight {FVector Flame;double Tall;float Candela,Reach;}; // where its flame stands, how high that is, and how far it lights
	const FLight Wall1{FVector(34,0,45),26,6.5f,1000},Table1{FVector(12.9,0,8.6),5,2.8f,700},Hung1{FVector(0,0,-52),4.5,4.8f,950}; // the light of the hanging one is under its arms, or they would lie across the room as shadows
	const FVector Wicks[]={FVector(40,0,-30.6),FVector(0,40,-29.4),FVector(-40,0,-30.6),FVector(0,-40,-29.4)}; // it has four flames
	const FLight& Of(FName Kind,bool bHung) {return Kind=="Torch"?Wall1:bHung?Hung1:Table1;}
	constexpr double Low1=95,High1=165; // so high over the floor a torch is hung
	const FVector KilnPipe(0,0,150); // the mouth of the pipe a kiln has of itself
	constexpr double OverRoof=32,CapMouth=57; // so far a pipe stands out of a roof, and so high over it the hat on it lets the smoke out
	double Beam(const FGXUnit& House,double Floor) {return House.Big&&Floor<House.Pos.Z+100?246:150;} // what is fixed higher than this over a floor of his house hangs; under the big one's ceilings there are cupboards nearly as high
	bool Ceils(FName K) {return K=="RoofSlope"||K=="RoofPeak"||K=="Roof"||K=="Floor";}
	TArray<FName> Food(FName Kind) {return Kind=="Torch"?TArray<FName>{"Branch","Wood"}:TArray<FName>{"Burnt","FishBurnt","Fish","Meat"};} // a lamp burns fat, and what was burnt at the fire is good enough for it
}

// ---- where the smoke goes
// A kiln has a pipe of its own; in his house all smoke goes up the chimney. Zero: that of the machine itself.
FVector UGenesisSession::FlueOf(const FGXUnit& U) const
{
	for (const auto& H:S->Units) if (H.Kind=="PlayerHouse"&&InHouse(H,U.Pos)) return HouseChimney(H,U.Pos.Z<H.Pos.Z-60);
	if (U.Kind!="Kiln") return FVector::ZeroVector;
	const FVector Own=U.Pos+FRotator(0,U.Yaw,0).RotateVector(WWTorch::KilnPipe);
	const double* Top=Flues.Find(U.Id);
	return Top?FVector(Own.X,Own.Y,*Top):Own;
}
// A kiln under a roof he has built himself gets as much pipe as it takes to stand out of it. Looked at again now and then: the roof may come later, or go.
void UGenesisSession::TendFlues()
{
	auto *Pipe=Model("FluePipe"),*Cap=Model("FlueCap");
	if (!Pipe) return; // not brought in yet
	TSet<int32> There;
	for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
	{
		const auto& U=S->Units[I];
		if (U.Kind!="Kiln"||!Bodies[I].Body.IsValid()) continue;
		There.Add(U.Id);
		if (FVector::DistSquared(U.Pos,C->GetActorLocation())>9000.*9000||S->Units.ContainsByPredicate([&](const FGXUnit& H){return H.Kind=="PlayerHouse"&&InHouse(H,U.Pos);})) continue;
		AStaticMeshActor* A=Bodies[I].Body.Get();
		const FVector From=U.Pos+FRotator(0,U.Yaw,0).RotateVector(WWTorch::KilnPipe);
		FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(A);Q.AddIgnoredActor(C);
		double Top=0,Roof=0;
		FHitResult Hit;
		FVector High=From+FVector(0,0,1500);
		for (int32 N=0;N<6&&C->GetWorld()->LineTraceSingleByChannel(Hit,High,From,ECC_Visibility,Q);N++) // past the leaves over it to the first roof
		{
			const AActor* On=Hit.GetActor();
			const int32 Its=Bodies.IndexOfByPredicate([&](const FGXVisual& V){return On&&V.Body.Get()==On;});
			if (RoofTrim.ContainsByPredicate([&](const TWeakObjectPtr<AStaticMeshActor>& R){return On&&R.Get()==On;})||(S->Units.IsValidIndex(Its)&&WWTorch::Ceils(S->Units[Its].Kind))) {Roof=Hit.ImpactPoint.Z;Top=Roof+WWTorch::OverRoof;break;}
			if (On) Q.AddIgnoredActor(On);
			High=Hit.ImpactPoint;
		}
		const double Mouth=Top<=0?0:Top+(Cap?WWTorch::CapMouth:0);
		const double* Was=Flues.Find(U.Id);
		if (Was?FMath::Abs(*Was-Mouth)<3:Top<=0) continue;
		for (auto* Part:A->GetComponentsByTag(UStaticMeshComponent::StaticClass(),"Flue")) Part->DestroyComponent();
		if (Top<=0) {Flues.Remove(U.Id);continue;}
		Flues.Add(U.Id,Mouth);
		auto Put=[&](UStaticMesh* Mesh,double Z,double Long)
		{
			auto* M=NewObject<UStaticMeshComponent>(A);
			M->SetMobility(EComponentMobility::Movable);
			M->SetupAttachment(A->GetStaticMeshComponent());
			M->SetStaticMesh(Mesh);
			M->SetRelativeLocation(FVector(WWTorch::KilnPipe.X,WWTorch::KilnPipe.Y,Z));
			M->SetRelativeScale3D(FVector(1,1,Long));
			M->SetCollisionProfileName("NoCollision");
			M->ComponentTags.Add("Flue");
			M->RegisterComponent();
			A->AddInstanceComponent(M);
		};
		const double Whole=Top-From.Z;
		const int32 Many=FMath::Max(1,FMath::CeilToInt32(Whole/100));
		for (int32 N=0;N<Many;N++) Put(Pipe,WWTorch::KilnPipe.Z+N*Whole/Many,Whole/Many/100);
		if (Cap) Put(Cap,WWTorch::KilnPipe.Z+Whole,1);
		if (auto* Collar=Model("FlueCollar")) Put(Collar,WWTorch::KilnPipe.Z+Roof-From.Z,1); // clay round it where it goes through
	}
	for (auto It=Flues.CreateIterator();It;++It) if (!There.Contains(It.Key())) It.RemoveCurrent();
}

// ---- torch and lamp
bool UGenesisSession::LampHangs(const FGXUnit& U) const
{
	if (U.Kind!="ClayLamp"||U.Parent<=0) return false;
	const FGXUnit* On=S->Units.FindByPredicate([&](const FGXUnit& X){return X.Id==U.Parent;});
	if (!On) if (const auto* P=S->Sites.FindByPredicate([&](const FGXSite& X){return X.U.Id==U.Parent;})) On=&P->U;
	if (!On) return false;
	const double Up=U.Pos.Z-On->Pos.Z;
	return On->Kind=="RoofSlope"||On->Kind=="RoofPeak"||(On->Kind=="PlayerHouse"?U.Pos.Z-HouseFloor(*On,U.Pos)>WWTorch::Beam(*On,HouseFloor(*On,U.Pos)):WWTorch::Ceils(On->Kind)&&Up<-2);
}
// The lamp has two shapes: with a foot, and with chains.
bool UGenesisSession::Relamp(AStaticMeshActor* A,bool bHung)
{
	auto* Mesh=Model(bHung?"HangLamp":"ClayLamp");
	if (!A||!Mesh||A->GetStaticMeshComponent()->GetStaticMesh()==Mesh) return false;
	A->GetStaticMeshComponent()->EmptyOverrideMaterials();
	A->GetStaticMeshComponent()->SetStaticMesh(Mesh);
	return true;
}
// Where it would hang or stand: a torch on a wall, looked at; a lamp on what is level, or from the ceiling when that is looked at.
void UGenesisSession::AimLight(const FHitResult& H,const FGXUnit* T)
{
	const FVector Out=H.ImpactNormal;
	const bool bPlan=Plot>=0,bHouse=T&&T->Kind=="PlayerHouse";
	AStaticMeshActor* Its=!bPlan&&Bodies.IsValidIndex(Unit)?Bodies[Unit].Body.Get():nullptr;
	const bool bShell=T&&(bPlan||(Its&&(H.GetComponent()==Its->GetStaticMeshComponent()||(H.GetComponent()&&H.GetComponent()->GetOwner()==Its&&H.GetComponent()->ComponentHasTag("Shell"))))); // a door swings, and a pane holds no nail
	Placement=Aim;Support=T?T->Id:0;Valid=false;Fault="Stand";
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
	auto Meets=[&](const FVector& A,const FVector& B,FHitResult& Hit){return C->GetWorld()->LineTraceSingleByChannel(Hit,A,B,ECC_Visibility,Q)&&Hit.GetActor()==Its;};
	if (Building=="Torch")
	{
		if (!bShell||!(bHouse||T->Kind=="Wall"||T->Kind=="Window")||Out.Size2D()<.6) return;
		Yaw=FRotator::NormalizeAxis(T->Yaw+FMath::GridSnap(FRotator::NormalizeAxis(Out.Rotation().Yaw-T->Yaw),90.));
		const FVector Way=FRotator(0,Yaw,0).Vector();
		{const double Foot=bHouse?HouseFloor(*T,Aim+Way*20):T->Pos.Z;Placement.Z=FMath::Clamp(Aim.Z,Foot+WWTorch::Low1,Foot+WWTorch::High1);}
		if (bPlan) {Valid=true;return;}
		double Off=-1e18;
		FHitResult Hit;
		for (double Up:{-12.,0.,12.}) // timbers are round: its iron lies on the foremost
			if (const FVector P=Placement+FVector(0,0,Up);Meets(P+Way*45,P-Way*45,Hit)) Off=FMath::Max(Off,(Hit.ImpactPoint-Placement)|Way);
		if (Off<-1e17) return;
		Placement+=Way*Off;
		Valid=true;
		return;
	}
	bool bHung=false;
	if (Out.Z>.86)
	{
		const auto* D=T?S->Def(T->Kind):nullptr;
		static const TSet<FName> Not={"Campfire","Kiln","Trap","FishTrap","SaltRack","Bed","Torch","ClayLamp"};
		Valid=!T?IsGround(H):D&&D->Power==0&&D->Group=="Build"&&!Not.Contains(T->Kind)&&!UGenesisSave::Relay(T->Kind)&&!UGenesisSave::Valve(T->Kind)&&!UGenesisSave::Loose(T->Kind)&&!UGenesisSave::Grid(T->Kind);
	}
	else if (bShell&&(bHouse||WWTorch::Ceils(T->Kind)))
	{
		const double Foot=bHouse?HouseFloor(*T,Aim-FVector(0,0,15)):0;
		const bool bOver=!bHouse||Aim.Z>Foot+FMath::Max(190.,WWTorch::Beam(*T,Foot));
		FHitResult Hit;
		if (Out.Z<-.5) bHung=bOver;
		else if (bOver&&Its) // the side of a beam: from its underside
			if (const FVector P=Aim-Out.GetSafeNormal2D()*5;Meets(P-FVector(0,0,60),P+FVector(0,0,30),Hit)&&Hit.ImpactNormal.Z<-.5) {Placement=Hit.ImpactPoint;bHung=true;}
		Valid=bHung;
	}
	if (Preview.IsValid()&&Relamp(Preview.Get(),bHung)) Holo(Preview.Get());
}
void UGenesisSession::DressTorch(const FGXUnit& U,FGXVisual& V)
{
	AStaticMeshActor* A=V.Body.Get();
	if (!A) return;
	auto* Root=A->GetStaticMeshComponent();
	const bool bHung=LampHangs(U);
	if (U.Kind=="ClayLamp") Relamp(A,bHung);
	Root->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore); // he does not bump his head on it
	const auto& Its=WWTorch::Of(U.Kind,bHung);
	auto* L=NewObject<UPointLightComponent>(A);
	L->SetMobility(EComponentMobility::Movable);
	L->SetupAttachment(Root);
	L->SetRelativeLocation(Its.Flame+FVector(U.Kind=="Torch"?6:0,0,Its.Tall*.6));
	L->SetIntensityUnits(ELightUnits::Candelas);
	L->SetIntensity(Its.Candela);
	L->SetAttenuationRadius(Its.Reach);
	L->SetLightColor(U.Kind=="Torch"?FLinearColor(1,.6f,.3f):FLinearColor(1,.7f,.43f)); // about 2500 and 3000 K: redder ones paint a room of wood in one colour
	L->SetSourceRadius(U.Kind=="Torch"?5:2);
	L->SetCastShadows(false); // the nearest ones get theirs in Shades
	L->RegisterComponent();
	L->SetVisibility(false);
	if (auto* Tongue=Model("Flame")) for (int32 N=0;N<(bHung?4:1);N++)
	{
		auto* Flame=NewObject<UStaticMeshComponent>(A);
		Flame->SetMobility(EComponentMobility::Movable);
		Flame->SetStaticMesh(Tongue);
		if (auto* Fiery=Flame->CreateDynamicMaterialInstance(0)) Fiery->SetScalarParameterValue("Seed",FMath::Frac(U.Id*.37f+N*.29f)*40); // no two in step
		Flame->SetCollisionProfileName("NoCollision");
		Flame->SetCastShadow(false);
		Flame->SetupAttachment(Root);
		Flame->SetRelativeLocation(bHung?WWTorch::Wicks[N]:Its.Flame);
		Flame->ComponentTags.Add("Flame");
		Flame->RegisterComponent();
		Flame->SetVisibility(false);
	}
	if (auto* Wave=U.Kind=="Torch"?Sounds.FindRef("Fire").Get():nullptr)
	{
		auto* Near=NewObject<USoundAttenuation>(A);
		Near->Attenuation.AttenuationShapeExtents=FVector(40);
		Near->Attenuation.FalloffDistance=500;
		auto* Crackle=NewObject<UAudioComponent>(A);
		Crackle->SetupAttachment(Root);
		Crackle->bAutoActivate=false;
		Crackle->SetSound(Wave);
		Crackle->AttenuationSettings=Near;
		Crackle->SetVolumeMultiplier(.16f);
		Crackle->SetPitchMultiplier(1.25f);
		Crackle->RegisterComponent();
		WWLoop(Crackle);
	}
}
// The light of a lamp or a torch that belongs to a house and not to him: its flames, all of it under one name, dark until somebody comes.
void UGenesisSession::HouseLamp(UStaticMeshComponent* Lamp,FName Its,float More,int32 Sort)
{
	AActor* A=Lamp?Lamp->GetOwner():nullptr;
	if (!A) return;
	Lamp->SetCastShadow(false);
	const bool bTorch=Sort==1,bGlass=Sort==2;
	const WWTorch::FLight& Fits=bTorch?WWTorch::Wall1:WWTorch::Hung1;
	auto* L=NewObject<UPointLightComponent>(A);
	L->SetMobility(EComponentMobility::Movable);
	L->SetupAttachment(Lamp);
	L->SetRelativeLocation(bGlass?FVector(0,0,10):Fits.Flame+FVector(bTorch?6:0,0,bTorch?Fits.Tall*.6:0));
	L->SetIntensityUnits(ELightUnits::Candelas);
	L->SetIntensity(Fits.Candela*1.6f*More);
	L->SetAttenuationRadius(1200);
	L->SetLightColor(bTorch?FLinearColor(1,.6f,.3f):FLinearColor(1,.7f,.43f));
	L->SetSourceRadius(4);
	L->SetCastShadows(true);
	L->ComponentTags.Add(Its);
	L->RegisterComponent();
	L->SetVisibility(false);
	if (bGlass) return; // its wick glows in the glass by itself
	auto* Tongue=Model("Flame");
	if (!Tongue) return;
	const double Size=Fits.Tall/FMath::Max(1.,Tongue->GetBounds().BoxExtent.Z*2);
	for (int32 N=0;N<(bTorch?1:4);N++)
	{
		auto* Flame=NewObject<UStaticMeshComponent>(A);
		Flame->SetMobility(EComponentMobility::Movable);
		Flame->SetStaticMesh(Tongue);
		if (auto* Fiery=Flame->CreateDynamicMaterialInstance(0)) Fiery->SetScalarParameterValue("Seed",N*11.3f);
		Flame->SetCollisionProfileName("NoCollision");
		Flame->SetCastShadow(false);
		Flame->SetupAttachment(Lamp);
		Flame->SetRelativeLocation(bTorch?Fits.Flame:WWTorch::Wicks[N]);
		Flame->SetRelativeScale3D(FVector(Size));
		Flame->ComponentTags.Add(Its);
		Flame->RegisterComponent();
		Flame->SetVisibility(false);
	}
}
void UGenesisSession::TorchTick(float Dt)
{
	if ((FlueClock+=Dt)>2) {FlueClock=0;TendFlues();}
	const float Clock=C->GetWorld()->GetTimeSeconds();
	const auto* Tongue=Model("Flame");
	const double High=Tongue?FMath::Max(1.,Tongue->GetBounds().BoxExtent.Z*2):1;
	for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
	{
		const auto& U=S->Units[I];
		if (!UGenesisSave::Lights(U.Kind)||!Bodies[I].Body.IsValid()) continue;
		AStaticMeshActor* A=Bodies[I].Body.Get();
		auto* L=A->FindComponentByClass<UPointLightComponent>();
		if (!L) continue;
		if (L->IsVisible()!=U.Live)
		{
			L->SetVisibility(U.Live);
			if (auto* Crackle=A->FindComponentByClass<UAudioComponent>()) {if (U.Live) Crackle->Play(FMath::FRandRange(0.f,5.f));else Crackle->FadeOut(.3f,0);}
			for (auto* Part:A->GetComponentsByTag(UStaticMeshComponent::StaticClass(),"Flame")) Cast<UStaticMeshComponent>(Part)->SetVisibility(U.Live);
		}
		if (!U.Live||FVector::DistSquared(U.Pos,C->GetActorLocation())>6000.*6000) continue;
		const bool bTorch=U.Kind=="Torch";
		const auto& Its=WWTorch::Of(U.Kind,L->GetRelativeLocation().Z<0);
		const float Low=FMath::Clamp(U.Fuel/40.f,.35f,1.f),Restless=bTorch?1.f:.45f; // it sinks before it goes out; a small flame hardly stirs in a room
		const float Flick=(1+Restless*(.12f*FMath::PerlinNoise1D(Clock*7+U.Id*9.7f)+.1f*FMath::PerlinNoise1D(Clock*2.3f+U.Id*3.1f)))*Low;
		L->SetIntensity(Its.Candela*Flick);
		const float Size=float(Its.Tall/High);
		for (auto* Part:A->GetComponentsByTag(UStaticMeshComponent::StaticClass(),"Flame")) Cast<UStaticMeshComponent>(Part)->SetRelativeScale3D(FVector(Size*(.8f+.2f*Low),Size*(.8f+.2f*Low),Size*Flick));
	}
}
// E: lights it, with as much as it takes from the pack, or puts it out.
void UGenesisSession::UseLight(FGXUnit& U)
{
	const FVector At=U.Pos+FRotator(0,U.Yaw,0).RotateVector(WWTorch::Of(U.Kind,LampHangs(U)).Flame);
	if (U.Live) {U.Open=true;U.Live=false;C->Sound(C->UiBack,.3f);WWPuff(C,At,FLinearColor(.5f,.5f,.52f,.07f),.2f,1,40);return;}
	const float Had=U.Fuel;
	for (FName K:WWTorch::Food(U.Kind)) while (U.Fuel+UGenesisSave::LightSeconds(K)<=UGenesisSave::LightMost&&C->Inventory->CountOf(K)>0&&C->Inventory->Add(K,-1)) U.Fuel+=UGenesisSave::LightSeconds(K);
	if (U.Fuel<=0)
	{
		SelfLacks(U.Kind=="Torch"?FName("Burn"):FName("Meat"));
		Feedback(U.Kind=="Torch"?GX("Yanacaq bitib: budaq və ya odun lazımdır","It has burnt down: it needs a branch or a log","Yakıtı bitti: dal ya da odun gerekli"):GX("Yağı bitib: ət və ya balıq lazımdır, yanmışı da olar","The fat is gone: it needs meat or fish, burnt will do","Yağı bitti: et ya da balık gerekli, yanmışı da olur"));
		C->Sound(C->UiBack,.5f);
		return;
	}
	if (U.Fuel>Had) C->Sound(C->PickSounds,.5f);
	U.Open=false;U.Live=true;
	if (U.Kind=="Torch") Shed(At,8,6,FLinearColor(1,.45f,.08f),3);
	C->Sound(C->UiSelect,.4f);
}
FString UGenesisSession::LightSays(const FGXUnit& U) const
{
	const int32 Left=FMath::CeilToInt32(U.Fuel);
	return Name(U.Kind)+(Left>0?FString::Printf(TEXT("   %d:%02d"),Left/60,Left%60):GX("   sönüb","   burnt down","   söndü"))
		+(U.Live?GX("     E   Söndür","     E   Put out","     E   Söndür"):GX("     E   Yandır","     E   Light","     E   Yak"))+GX("     X   Sök","     X   Take down","     X   Sök");
}
#undef GX
