// Things the story is told by, each to be found once: the blue cup at the old camp, Rauf's boot at the lake house, and in the mine Tofiq's badge and
// the wagon the cup may be laid on. None of them is needed for anything. What has become of them is in S->Milestones (Cup, CupLaid, Boot, Badge), and is
// remembered on the shore and in the endings (GenesisEnd.cpp, GenesisFilm.cpp).
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWThing
{
	enum : int32 {Cup=22,Boot,Badge,Lay}; // what E means, after the numbers of GenesisEnd.cpp
	const FVector Wagon(2130,2160,0),Board(1700,-200,150); // in the measure of the mine (GenesisMine.cpp): his cart; from where the wall with the board is looked for
}

void UGenesisSession::LayThings()
{
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle) return;
	auto Is=[&](const TCHAR* K){return S->Milestones.Contains(FName(K));};
	auto Place=[&](FName Kind){const int32 N=Isle->PlaceKind.IndexOfByKey(Kind);return N==INDEX_NONE?FVector(1e9):Land(Isle->PlaceAt[N]);};
	// Its model, or as long as there is none a plain shape of that size (m).
	auto Put=[&](const TCHAR* What,FVector At,FRotator Turn,const TCHAR* Shape,FVector Size,FLinearColor Tint)
	{
		auto* A=Spawn(Shape,At,Turn.Yaw,false);
		auto* M=A->GetStaticMeshComponent();
		if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),What,What,What),nullptr,LOAD_NoWarn|LOAD_Quiet)) M->SetStaticMesh(Mesh);
		else {A->SetActorScale3D(Size);Color(M,Tint);A->AddActorWorldOffset(FVector(0,0,50*Size.Z));}
		A->SetActorRotation(Turn);
		M->SetCastShadow(true);
		A->Tags.Add("GenesisThing");
		return A;
	};
	const FLinearColor Blue(.05f,.13f,.42f),Leather(.09f,.05f,.03f);
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
	FHitResult Hit;
	if (const FVector Camp=Place("Camp");Camp.X<1e8)
	{
		// The nearest free and level ground round the old camp, from so far out; what the player has built there goes before.
		auto Free=[&](double Out,double Room,FVector& P)
		{
			for (;Out<1600;Out+=60) for (int32 I=0;I<12;I++)
			{
				P=Land(Camp+FRotator(0,30*I+Out*.4,0).Vector()*Out);
				if (FMath::Abs(P.Z-Camp.Z)<150&&ClearSpot(P,Room,170)) return true;
			}
			return false;
		};
		LayOldCamp(Camp);
		FVector P;
		if (FGXSignal::Old()&&!Is(TEXT("Cup"))&&Free(130,30,P)) CupThing=Put(TEXT("BlueCup"),P,FRotator(0,200,0),TEXT("Cylinder"),FVector(.09,.09,.08),Blue);
	}
	if (const FVector House=Place("LakeHouse");House.X<1e8)
	{
		FVector P=House+FVector(-30,245,0);
		if (C->GetWorld()->LineTraceSingleByChannel(Hit,P+FVector(0,0,170),P-FVector(0,0,60),ECC_Visibility,Q)) P=Hit.ImpactPoint;
		BootThing=Put(TEXT("Boot"),P+FVector(0,0,Is(TEXT("Boot"))?5:0),FRotator(0,70,Is(TEXT("Boot"))?88:0),TEXT("Cube"),FVector(.28,.1,.26),Leather);
		if (!FGXSignal::Old()) BootThing->GetStaticMeshComponent()->SetVisibility(false,false); // the house keeps its light, which hangs on it
		// The sky in its three windows and the door, which alone left the bed and the shelf black at noon, the lamp on the table and the coals in the open stove.
		// In the measure of the model (Art/blender/lakehouse.py; its Y turned), from the floor the boot stands on. HouseLight says when each of them is lit.
		struct FGlow {FVector At;float Reach,Wide;FLinearColor Tint;};
		const FLinearColor Sky(.78f,.89f,1),Oil(1,.66f,.34f),Coals(1,.36f,.1f);
		HouseLamps.Reset();
		for (const FGlow& G:{FGlow{{105,300,130},420,30,Sky},{{-105,380,130},420,30,Sky},{{0,405,127},420,30,Sky},{{95,0,110},420,40,Sky},{{-66,420,125},900,3,Oil},{{-58,232,42},300,10,Coals}})
		{
			auto* L=NewObject<UPointLightComponent>(BootThing.Get());
			L->SetMobility(EComponentMobility::Movable);
			L->SetWorldLocation(FVector(House.X,House.Y,P.Z)+G.At);
			L->SetIntensityUnits(ELightUnits::Candelas);L->SetAttenuationRadius(G.Reach);L->SetSourceRadius(G.Wide);L->SetLightColor(G.Tint);
			L->SetCastShadows(false);L->SetVisibility(false);
			L->RegisterComponent();
			HouseLamps.Add(L);
		}
	}
}
void UGenesisSession::HouseLight()
{
	if (HouseLamps.Num()<6||!HouseLamps[4].IsValid()) return;
	static const float Much=[]{float V=1;FParse::Value(FCommandLine::Get(),TEXT("gxhouselight="),V);return V;}(); // dev: how much of the sky's part
	const float Clock=Hour(),Day=FMath::Clamp(Clock-5.5f,0.f,1.f)*FMath::Clamp(19.5f-Clock,0.f,1.f);
	const double Far=FVector::Dist(HouseLamps[4]->GetComponentLocation(),C->GetActorLocation());
	for (int32 I=0;I<HouseLamps.Num();I++) if (auto* L=HouseLamps[I].Get())
	{
		// The lamp and the stove burn once somebody has been there: from when the page lies on the table.
		const bool bSky=I<4,bLit=bSky?Day>0&&Far<2500:Far<9000&&MayLie("lake_house");
		if (bLit) L->SetIntensity(bSky?.7f*Day*Much:I==4?6.f:1.6f);
		if (L->IsVisible()!=bLit) L->SetVisibility(bLit);
		if (const bool bThrows=I==4&&Far<1800;bool(L->CastShadows)!=bThrows) L->SetCastShadows(bThrows);
	}
}
// The board on the wall of the room by the shaft, and the cup on his cart. The tunnels are met by a line only some time after they are set out, so this is tried until it is done.
void UGenesisSession::HangBadge()
{
	if (!bMine||BadgeThing.IsValid()) return;
	auto Is=[&](const TCHAR* K){return S->Milestones.Contains(FName(K));};
	auto Put=[&](const TCHAR* What,FVector At,FRotator Turn,FVector Size,FLinearColor Tint)
	{
		auto* A=Spawn("Cube",At,Turn.Yaw,false);
		auto* M=A->GetStaticMeshComponent();
		if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),What,What,What),nullptr,LOAD_NoWarn|LOAD_Quiet)) M->SetStaticMesh(Mesh);
		else {A->SetActorScale3D(Size);Color(M,Tint);A->AddActorWorldOffset(FVector(0,0,50*Size.Z));}
		A->SetActorRotation(Turn);
		M->SetCastShadow(true);
		A->Tags.Add("GenesisThing");
		return A;
	};
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
	FHitResult Hit;
	const FVector From=MineFoot.TransformPosition(WWThing::Board),Out=MineFoot.TransformVector(FVector(0,-1,0));
	if (C->GetWorld()->LineTraceSingleByChannel(Hit,From,From+Out*600,ECC_Visibility,Q))
	{
		BoardOn=FTransform((-Out).Rotation(),Hit.ImpactPoint-Out*3); // its face to +X
		Put(TEXT("BadgeBoard"),BoardOn.GetLocation(),BoardOn.Rotator(),FVector(.04,1.1,.7),FLinearColor(.16f,.1f,.06f));
		BadgeThing=Put(TEXT("Badge"),BoardOn.TransformPosition(FVector(4.2,27,-1.5)),BoardOn.Rotator(),FVector(.01,.09,.06),FLinearColor(.7f,.5f,.08f));
		if (Is(TEXT("Badge"))) MoveBadge();
		if (Is(TEXT("CupLaid"))) LayCup();
	}
}
void UGenesisSession::MoveBadge() {if (BadgeThing.IsValid()) BadgeThing->AddActorWorldOffset(BoardOn.TransformVector(FVector(0,-54,0)));} // from "inside" to "outside"
void UGenesisSession::LayCup()
{
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
	FHitResult Hit;
	const FVector Over=MineFoot.TransformPosition(WWThing::Wagon+FVector(0,0,220)),P=C->GetWorld()->LineTraceSingleByChannel(Hit,Over,Over-FVector(0,0,220),ECC_Visibility,Q)?Hit.ImpactPoint:Over-FVector(0,0,110);
	auto* A=Spawn("Cylinder",P,MineFoot.Rotator().Yaw+30,false);
	auto* M=A->GetStaticMeshComponent();
	if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/Found/GX_BlueCup/StaticMeshes/GX_BlueCup.GX_BlueCup"),nullptr,LOAD_NoWarn|LOAD_Quiet)) M->SetStaticMesh(Mesh);
	else {A->SetActorScale3D(FVector(.09,.09,.08));Color(M,FLinearColor(.05f,.13f,.42f));A->AddActorWorldOffset(FVector(0,0,4));}
	CupThing=A;
}

int32 UGenesisSession::ThingKey() const
{
	if (!FGXSignal::Old()) return 0;
	const FVector Eye=C->Camera->GetComponentLocation(),Look=C->GetControlRotation().Vector();
	auto Is=[&](const TCHAR* K){return S->Milestones.Contains(FName(K));};
	auto Seen1=[&](FVector P,double Reach){return FVector::DistSquared(P,Eye)<Reach*Reach&&((P-Eye).GetSafeNormal()|Look)>.93;};
	if (!Is(TEXT("Cup"))&&CupThing.IsValid()&&Seen1(CupThing->GetActorLocation(),280)) return WWThing::Cup;
	if (!Is(TEXT("Boot"))&&BootThing.IsValid()&&Seen1(BootThing->GetActorLocation(),280)) return WWThing::Boot;
	if (!Is(TEXT("Badge"))&&BadgeThing.IsValid()&&Seen1(BadgeThing->GetActorLocation(),260)) return WWThing::Badge;
	if (Is(TEXT("Cup"))&&!Is(TEXT("CupLaid"))&&bMine&&Seen1(MineFoot.TransformPosition(WWThing::Wagon+FVector(0,0,70)),300)) return WWThing::Lay;
	return 0;
}
FString UGenesisSession::ThingSays(int32 What) const
{
	switch (What)
	{
		case WWThing::Cup: return GX("    /    Fincanı götür","    /    Pick up the cup","    /    Fincanı al");
		case WWThing::Boot: return GX("    /    Çəkməni çevir","    /    Turn the boot over","    /    Çizmeyi çevir");
		case WWThing::Badge: return GX("    /    Tofiq   İÇƏRİDƏ → ÇÖLDƏ","    /    Tofiq   INSIDE → OUTSIDE","    /    Tofiq   İÇERİDE → DIŞARIDA");
		case WWThing::Lay: return GX("    /    Fincanı vaqonun üstünə qoy","    /    Set the cup on the wagon","    /    Fincanı vagonun üstüne koy");
		default: return FString();
	}
}
void UGenesisSession::ThingUse(int32 What)
{
	auto& M=S->Milestones;
	C->Sound(C->PickSounds,.6f);
	switch (What)
	{
		case WWThing::Cup: M.Add("Cup");if (CupThing.IsValid()) CupThing->Destroy();CupThing.Reset();Air(TEXT("scene.cup"));break;
		case WWThing::Boot: M.Add("Boot");if (BootThing.IsValid()) {BootThing->SetActorRotation(FRotator(0,70,88));BootThing->AddActorWorldOffset(FVector(0,0,5));}Air(TEXT("scene.boot"));break;
		case WWThing::Badge: M.Add("Badge");MoveBadge();break; // nothing is said
		case WWThing::Lay: M.Add("CupLaid");LayCup();Air(TEXT("scene.sugarless"));break;
		default: return;
	}
	Save();
}
// dev: part of -gxeratest on the island.
void UGenesisSession::ThingTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS THINGS ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS THINGS FAIL: %s"),What);}};
	const TArray<FName> Miles=S->Milestones;
	Expect(CupThing.IsValid()||S->Milestones.Contains("Cup"),TEXT("the cup lies by the old camp"));
	Expect(BootThing.IsValid(),TEXT("the boot stands at the lake house"));
	HangBadge();
	Expect(!bMine||BadgeThing.IsValid(),TEXT("the badge hangs in the mine"));
	if (TapeCase.IsValid())
	{
		const int32 Was=S->Heard;
		S->Heard=4;for (int32 I=0;I<80;I++) BoxTick(.1f);
		Expect(Shutters.Num()==9&&BoxShown==4,TEXT("four tapes heard, four windows open"));
		S->Heard=Was;BoxShown=-1;BoxTick(0);
	}
	if (CupThing.IsValid()&&BootThing.IsValid()) UE_LOG(LogTemp,Display,TEXT("GENESIS THINGS cup %s, boot %s"),*CupThing->GetActorLocation().ToCompactString(),*BootThing->GetActorLocation().ToCompactString());
	for (int32 What:{WWThing::Cup,WWThing::Lay,WWThing::Boot,WWThing::Badge}) if (What!=WWThing::Lay||bMine) ThingUse(What);
	Expect(S->Milestones.Contains("Cup")&&S->Milestones.Contains("Boot")&&S->Milestones.Contains("Badge")&&(!bMine||(S->Milestones.Contains("CupLaid")&&CupThing.IsValid())),TEXT("each can be used once"));
	Hush();
	if (CupThing.IsValid()) CupThing->Destroy();CupThing.Reset();
	S->Milestones=Miles;
#endif
}
#undef GX
