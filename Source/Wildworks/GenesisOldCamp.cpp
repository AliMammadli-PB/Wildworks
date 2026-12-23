// The camp of those who came before, a stone's throw from where one lands: seven beds round a dead fire, six of them made, on the seventh a pair of gloves and an
// empty wage envelope; and on a crate the box with nine windows. İlkin's nine tapes come from it: with every age one more of its windows stands open.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

static UStaticMesh* GXCampMesh(const TCHAR* What) {return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),What,What,What),nullptr,LOAD_NoWarn|LOAD_Quiet);}

// Free and nearly level ground for something so wide: nothing of the player's close to it, nothing standing on it, no water.
bool UGenesisSession::ClearSpot(FVector P,double Room,double Near) const
{
	if (P.Z<-1000000||InWater(P)||Dip(P,Room*.4)>Room*.05+4) return false;
	if (S->Units.ContainsByPredicate([&](const FGXUnit& U){return FVector::DistSquared2D(U.Pos,P)<FMath::Square(Room+Near);})) return false;
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
	FHitResult Hit;
	for (int32 J=0;J<9;J++)
	{
		const FVector R=P+(J<8?FRotator(0,45*J,0).Vector()*Room*(J%2?.45:.8):FVector::ZeroVector);
		if (C->GetWorld()->LineTraceSingleByChannel(Hit,R+FVector(0,0,250),R+FVector(0,0,FMath::Max(14.,Room*.25)),ECC_Visibility,Q)) return false;
	}
	return true;
}

void UGenesisSession::LayOldCamp(FVector Camp)
{
	TapeCase.Reset();Wage.Reset();Shutters.Reset();BoxShown=-1;
	auto Set=[&](FName What,FVector At,float Turn,bool bSolid)
	{
		auto* A=Spawn(What,At,Turn,bSolid);
		A->GetStaticMeshComponent()->SetCastShadow(true);
		A->Tags.Add("GenesisThing");
		return A;
	};
	auto Look=[&](double Out,double Far,double Room,FVector& P)
	{
		for (;Out<Far;Out+=50) for (int32 I=0;I<12;I++) if (P=Land(Camp+FRotator(0,30*I+Out*.4,0).Vector()*Out);FMath::Abs(P.Z-Camp.Z)<150&&ClearSpot(P,Room,400)) return true;
		return false;
	};
	// Where somebody has made the place their own, it is theirs.
	FVector Fire;
	if (S->Units.ContainsByPredicate([&](const FGXUnit& U){return FVector::DistSquared2D(U.Pos,Camp)<900.*900;})||!Look(0,700,70,Fire)) {UE_LOG(LogTemp,Display,TEXT("GENESIS old camp: taken"));return;}
	const bool bWoods=S->Cut.IsEmpty(); // the first time the young growth is trodden down here; where one has been at work, nothing vanishes under the hands
	if (bWoods) ClearWood(Fire,520);
	auto* Ash=Set("Campfire",Fire,20,false);
	auto* Burnt=Ash->GetStaticMeshComponent();
	const TArray<FName> Slots=Burnt->GetMaterialSlotNames();
	for (int32 I=0;I<Slots.Num();I++) if (Slots[I].ToString().Contains(TEXT("Ember"))) // cold for years
	{
		auto* Cold1=UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")),Burnt);
		Cold1->SetVectorParameterValue("Color",FLinearColor(.035f,.033f,.03f));
		Burnt->SetMaterial(I,Cold1);
	}
	Set("CookPot",Fire,50,false);
	// The crate with the box, within reach of the fire.
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
	FHitResult Hit;
	FVector P;
	for (int32 I=0;I<16&&!TapeCase.IsValid();I++)
	{
		P=Land(Fire+FRotator(0,45*(I%8)+100,0).Vector()*(I<8?165:215));
		if (!ClearSpot(P,45,200)) continue;
		const float Turn=(Fire-P).Rotation().Yaw;
		auto* Crate=Set("Cube",P,Turn+90,true);
		if (auto* Wood=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Props/wooden_crate_02/StaticMeshes/wooden_crate_02.wooden_crate_02"),nullptr,LOAD_NoWarn|LOAD_Quiet)) Crate->GetStaticMeshComponent()->SetStaticMesh(Wood);
		else Crate->SetActorScale3D(FVector(.5));
		const FVector Mid=Crate->GetStaticMeshComponent()->Bounds.Origin;
		const FVector Top=C->GetWorld()->LineTraceSingleByChannel(Hit,Mid+FVector(0,0,120),Mid-FVector(0,0,60),ECC_Visibility,Q)?Hit.ImpactPoint:P+FVector(0,0,50);
		const FTransform On(FRotator(0,Turn,0),FVector(Mid.X,Mid.Y,Top.Z));
		// 34 deep, 46 wide, 20 high, its lid to the sky and its front to the fire; the windows three by three, the first on the left.
		auto* Case=Set("Cube",On.GetLocation(),Turn,false);
		auto* Steel=GXCampMesh(TEXT("TapeBox"));
		if (Steel) Case->GetStaticMeshComponent()->SetStaticMesh(Steel);
		else {Case->SetActorScale3D(FVector(.34,.46,.2));Color(Case->GetStaticMeshComponent(),FLinearColor(.055f,.065f,.045f));Case->AddActorWorldOffset(FVector(0,0,10));}
		TapeCase=Case;
		auto* Leaf=GXCampMesh(TEXT("TapeShutter"));
		for (int32 K=0;K<9;K++)
		{
			const FVector At=On.TransformPosition(FVector(9.5-9.5*(K/3),13*(K%3-1),20));
			if (!Steel) // the model has a drawing of its age behind each
			{
				auto* Pane=Set("Cube",At+FVector(0,0,.2),Turn,false);Pane->SetActorScale3D(FVector(.066,.092,.006));Pane->GetStaticMeshComponent()->SetCastShadow(false);
				Color(Pane->GetStaticMeshComponent(),FLinearColor(.62f,.56f,.42f));
			}
			auto* Lid=Set("Cube",At+On.TransformVector(FVector(-3.6,0,Leaf?.25:.9)),Turn,false);
			if (Leaf) Lid->GetStaticMeshComponent()->SetStaticMesh(Leaf);
			else {Lid->SetActorScale3D(FVector(.072,.098,.008));Color(Lid->GetStaticMeshComponent(),FLinearColor(.12f,.12f,.11f));Lid->AddActorWorldOffset(On.TransformVector(FVector(3.6,0,0)));}
			Shutters.Add(Lid);
		}
	}
	// The beds, their feet to the fire.
	int32 Made=0;
	TArray<FVector> Laid;
	for (int32 N=0;N<7;N++) for (int32 Try=0;Try<18;Try++)
	{
		P=Land(Fire+FRotator(0,51.4*N+10+(Try%3-1)*13,0).Vector()*(330+45*(Try/3)));
		if (FMath::Abs(P.Z-Fire.Z)>110||!ClearSpot(P,105,250)||Laid.ContainsByPredicate([&](const FVector& B){return FVector::DistSquared2D(B,P)<215.*215;})) continue;
		const FRotator Face(0,(Fire-P).Rotation().Yaw+3*(N%3)-3,0);
		auto* Bed1=Set("Bed",P,Face.Yaw,true);
		Laid.Add(P);
		auto Over=[&](FVector At){const FVector R=P+Face.RotateVector(At);return Bed1->GetStaticMeshComponent()->LineTraceComponent(Hit,R+FVector(0,0,170),R-FVector(0,0,20),Q)?Hit.ImpactPoint:R+FVector(0,0,50);};
		if (++Made<7) Set("BlanketRoll",Over(FVector(-60,0,0)),Face.Yaw+4*(N%2),false);
		else
		{
			if (auto* Pair=GXCampMesh(TEXT("WorkGlove"))) Set("Cube",Over(FVector(18,-7,0)),Face.Yaw-8,false)->GetStaticMeshComponent()->SetStaticMesh(Pair);
			else for (double Y:{-9.,8.})
			{
				auto* Glove=Set("Cube",Over(FVector(18,Y,0)),Face.Yaw+(Y<0?-8:14),false);
				Glove->SetActorScale3D(FVector(.24,.11,.022));Color(Glove->GetStaticMeshComponent(),FLinearColor(.2f,.14f,.07f));Glove->AddActorWorldOffset(FVector(0,0,1));
			}
			auto* Paper=Set("Cube",Over(FVector(20,17,0))+FVector(0,0,.4),Face.Yaw+32,false);
			if (auto* Mesh=GXCampMesh(TEXT("WageEnvelope"))) Paper->GetStaticMeshComponent()->SetStaticMesh(Mesh);
			else {Paper->SetActorScale3D(FVector(.22,.11,.004));Color(Paper->GetStaticMeshComponent(),FLinearColor(.55f,.47f,.34f));}
			Wage=Paper;
		}
		break;
	}
	BoxTick(0);
	UE_LOG(LogTemp,Display,TEXT("GENESIS old camp at %s: %d beds, box %s"),*Fire.ToCompactString(),Made,TapeCase.IsValid()?TEXT("on its crate"):TEXT("has no place"));
}
// The windows of the ages one has heard from stand open.
void UGenesisSession::BoxTick(float Dt)
{
	if (Shutters.IsEmpty()) return;
	const float Want=FMath::Clamp(S->Heard,0,9);
	if (BoxShown<0) BoxShown=Want;
	else if (BoxShown==Want) {if (Dt>0) return;}
	else
	{
		if (FMath::Frac(BoxShown)==0&&BoxShown<Want&&TapeCase.IsValid()&&FVector::DistSquared(TapeCase->GetActorLocation(),C->GetActorLocation())<900.*900) C->Sound(C->UiSelect,.5f); // a small spring lets go
		BoxShown=FMath::FInterpConstantTo(BoxShown,Want,Dt,1.4f);
	}
	for (int32 K=0;K<Shutters.Num();K++) if (auto* A=Shutters[K].Get())
	{
		const float Up=FMath::Clamp(BoxShown-K,0.f,1.f);
		const FRotator Flat(0,TapeCase.IsValid()?TapeCase->GetActorRotation().Yaw:0,0);
		A->SetActorRotation(Flat+FRotator(104*FMath::SmoothStep(0.f,1.f,Up),0,0));
		// A plain leaf turns about its middle, so it is moved to its edge as it stands up.
		if (const FVector At=TapeCase.IsValid()?TapeCase->GetActorLocation():A->GetActorLocation();A->GetActorScale3D().X<.5f&&TapeCase.IsValid())
			A->SetActorLocation(FVector(At.X,At.Y,At.Z+10)+Flat.RotateVector(FVector(9.5-9.5*(K/3)-3.6*Up,13*(K%3-1),.9+3.6*Up)));
	}
}
FString UGenesisSession::CampSays(int32 What) const
{
	return What==28?GX("    /    Zərfin içinə bax","    /    Look into the envelope","    /    Zarfın içine bak"):GX("    /    Qutunun qapağına bas","    /    Press the lid of the box","    /    Kutunun kapağına bas");
}
int32 UGenesisSession::CampKey() const // 28 the envelope, 29 the box
{
	const FVector Eye=C->Camera->GetComponentLocation(),Look=C->GetControlRotation().Vector();
	auto Seen1=[&](const TWeakObjectPtr<AStaticMeshActor>& A){return A.IsValid()&&FVector::DistSquared(A->GetActorLocation(),Eye)<270.*270&&((A->GetActorLocation()-Eye).GetSafeNormal()|Look)>.94;};
	if (Seen1(Wage)) return 28;
	return S->Heard>0&&Voice<=0&&Seen1(TapeCase)?29:0;
}
void UGenesisSession::CampUse(int32 What)
{
	C->Sound(C->PickSounds,.5f);
	if (What==28) {Feedback(GX("Maaş zərfi. İçi boşdur","A wage envelope. Nothing in it","Maaş zarfı. İçi boş"));ToastTime=5;return;}
	Speak(FMath::Min(S->Heard,9)-1); // the last one he has sent; the tenth is not from him
}
#undef GX
