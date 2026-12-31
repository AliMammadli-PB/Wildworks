// The nights in which his friend comes out of the dark, sits down beside him by the fire and talks, and it was a dream. A part of FGXSignal. When he lies down or falls asleep where he sits, the night goes on to
// two o'clock; there the fire burns, the friend is there, wet, though no rain falls, and what is said is said as if he were awake: nothing on the screen tells that he is not. Then it is
// morning, he is where he fell asleep, and knows it. At most every second night, never in the night of the first dream (GenesisScene.cpp, "yuxu"). What is said: Tools/radio_talks.json.
#include "GenesisSignal.h"
#include "GenesisCoop.h"
#include "GenesisPaint.h"
#include "GenesisRoom.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWSettings.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

// Tools/story_lines.py writes them. After, Until: steps of the story; bNow: the very next night, whatever the last one was; bKnock: it begins with his two knocks and the third, at once;
// bKnocks: awake he knocks twice, and nothing answers; bMore: something is said after the answer (<Id>.b); Ask: the two things he can say, if any (<Id>.1, <Id>.2). Awake he says <Id>.w.
struct FGXNightTalk {const TCHAR* Id;const TCHAR* After;const TCHAR* Until;bool bNow,bKnock,bKnocks,bMore;const TCHAR* Ask[2][3];};
static const FGXNightTalk GXNights[]={
#include "GenesisDreams.inl"
};
namespace WWNight
{
	enum {Opens,Talks,Asks,Answers,More,Fades,Woke};
	constexpr float Dark=1.1f,Clears=1.9f,Stays=2.4f,Closes=1.5f; // seconds: black, out of the black, silence after the last word, into the black
	constexpr float At1=2;       // o'clock
	constexpr double Reach=15000; // cm: no fire is dreamt of that is further from his bed
}

int32 FGXSignal::NextDream() const
{
	if (!On()||!Has(TEXT("S.dream"))||!Has(TEXT("S.beds"))||FGXCoop::Get().Two()) return INDEX_NONE;
	int32 Best=INDEX_NONE;
	for (int32 I=0;I<UE_ARRAY_COUNT(GXNights);I++)
	{
		const auto& One=GXNights[I];
		if (!Has(One.After)||Has(One.Until)||S->Seen.Contains(FName(One.Id))||(!One.bNow&&Night()-S->DreamNight<2)) continue;
		if (I==0) return S->Seen.Contains("yuxu.r6")?INDEX_NONE:0; // he wonders where the other comes from: that is said the first time
		Best=I;                                                // and then what belongs to where the story is now
	}
	return Best;
}
// A place to sit by that fire: level with it, with room for a man, the first one from From round either way.
bool FGXSignal::BySide(const FVector& Fire,double From,double Far,double Least,double Most,FVector& At) const
{
	FCollisionQueryParams Q;Q.AddIgnoredActor(C.Get());
	for (double Off=Least;Off<=Most;Off+=12) for (const double Side1:{1.,-1.})
	{
		const FVector P=Home.Land(Fire+FRotator(0,From+Side1*Off,0).Vector()*Far);
		if (FMath::Abs(P.Z-Fire.Z)>55||C->GetWorld()->OverlapBlockingTestByChannel(P+FVector(0,0,98),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,60),Q)) continue;
		At=P;
		return true;
	}
	return false;
}
// It is dark before his eyes, and the night is to pass. True: it does not yet.
bool FGXSignal::Dream(bool bBed)
{
	const int32 Which=NextDream();
	if (Which<0) return false;
	const FVector Me=C->GetActorLocation();
	int32 Fire=INDEX_NONE;
	double Off=FMath::Square(bBed?WWNight::Reach:600.);
	for (int32 I=0;I<S->Units.Num();I++) if (S->Units[I].Kind=="Campfire") if (const double Far=FVector::DistSquared(S->Units[I].Pos,Me);Far<Off) {Off=Far;Fire=I;}
	if (Fire<0) return false;
	const FVector Its=S->Units[Fire].Pos;
	const int32 Warm=S->Units[Fire].Id;
	double Way=(Me-Its).Rotation().Yaw;
	FVector Mine=Me,Over;
	if (bBed&&!BySide(Its,Way,185,0,180,Mine)) return false;
	Way=(Mine-Its).Rotation().Yaw;
	if (!BySide(Its,Way,165,58,106,Over)) return false;
	DreamFed=S->Food;DreamFrom=Me;DreamLook=C->GetControlRotation();bDreamBed=bBed;
	if (const float Now=Home.Hour();Now>=12||Now<WWNight::At1) Home.PassTo(WWNight::At1);
	if (auto* Burns=S->Units.FindByPredicate([Warm](const FGXUnit& U){return U.Id==Warm;})) {Burns->Fuel=FMath::Max(Burns->Fuel,240.f);Burns->Live=true;}
	C->GetCharacterMovement()->StopMovementImmediately();
	if (bBed) C->SetActorLocation(Mine+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),false,nullptr,ETeleportType::TeleportPhysics);
	const FVector Eye=Mine+FVector(0,0,bBed?112:30),Between=FMath::Lerp(Its+FVector(0,0,35),Over+FVector(0,0,88),.62);
	if (auto* PC=C->GetController()) PC->SetControlRotation((Between-Eye).Rotation());
	if (Rauf.IsValid()) Rauf->Destroy();
	Rauf=SitDown(Over,FMath::Lerp(Its,Mine,.42));
	if (auto* Wood=Rauf.IsValid()?Stump():nullptr) // he brings what he sits on, and it goes with him
	{
		auto* Under1=NewObject<UStaticMeshComponent>(Rauf.Get());
		Under1->SetStaticMesh(Wood);Under1->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Under1->SetupAttachment(Rauf->GetRootComponent());Under1->RegisterComponent();
	}
	// He comes out of the dark, round what he will sit on, from the side away from him who watches; where something stands in that way, or the ground is too uneven, he sits there already.
	DreamWay.Reset();
	if (auto* He=GXNights[Which].bKnock?nullptr:Cast<AGXGuest>(Rauf.Get()))
	{
		const TCHAR* const From=FVector::DotProduct(He->GetActorRightVector(),Mine-Over)<0?TEXT("Comes_L"):TEXT("Comes_R");
		TArray<FVector> Points;
		bool bFree=He->Way(From,Points);
		FCollisionQueryParams Q;Q.AddIgnoredActor(C.Get());Q.AddIgnoredActor(He);
		for (const FVector& P:Points)
		{
			const FVector G=Home.Land(P);
			if (FMath::Abs(G.Z-Over.Z)>70||(FVector::DistSquared2D(P,Over)>FMath::Square(75.)&&C->GetWorld()->OverlapBlockingTestByChannel(G+FVector(0,0,108),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(26,70),Q))) bFree=false;
		}
		if (bFree) DreamWay=From;
	}
	Shade=0;Sat=0;bOpen=false;
	Dreamt=Which;DreamPart=WWNight::Opens;DreamFor=0;DreamPick=0;DreamDrop=5;Home.bDreams=true;
	Home.Hush();Home.Sleep=0;
	UE_LOG(LogTemp,Display,TEXT("GENESIS dream %s: %s, the fire at %s, he at %s, the friend at %s %s"),GXNights[Which].Id,bBed?TEXT("from the bed"):TEXT("where he sat"),*Its.ToCompactString(),*Mine.ToCompactString(),*Over.ToCompactString(),!Rauf.IsValid()?TEXT("(NOT THERE)"):DreamWay.IsEmpty()?TEXT("and sits"):*DreamWay);
	return true;
}
void FGXSignal::DreamTick(float Dt)
{
	using namespace WWNight;
	const float Was=DreamFor;
	DreamFor+=Dt;
	auto Next=[&](int32 Part){UE_LOG(LogTemp,Display,TEXT("GENESIS dream: part %d after %.1f s"),Part,DreamFor);DreamPart=Part;DreamFor=0;};
	if (Dreamt<0)
	{
		// Awake again: the last word is his alone.
		if (Woken<0) return;
		const auto& Last=GXNights[Woken];
		for (const float T:{1.3f,1.62f}) if (Last.bKnocks&&Was<T&&DreamFor>=T) Beep(TEXT("Signal_knock"),.8f,T>1.5f?1.03f:1.f);
		if (DreamFor<(Last.bKnocks?5.2f:1.5f)||Home.Waking>0||Home.Voice>0) return;
		const FString Says1=FString(Last.Id)+TEXT(".w");
		Woken=INDEX_NONE;
		Home.Air(Says1);
		return;
	}
	const auto& D=GXNights[Dreamt];
	const FString Id=D.Id;
	if ((DreamDrop-=Dt)<0&&DreamPart!=Fades) {DreamDrop=FMath::FRandRange(2.8f,5.5f);Beep(TEXT("Signal_drop"),.09f,FMath::FRandRange(.9f,1.1f));} // it drips from him
	switch (DreamPart)
	{
	case WWNight::Opens:
		if (auto* He=DreamWay.IsEmpty()?nullptr:Cast<AGXGuest>(Rauf.Get()))
		{
			if (Was<Dark&&DreamFor>=Dark) He->Come(*DreamWay);
			if (DreamFor>=Dark&&!He->Comes()) {DreamWay.Reset();Next(Talks);Home.Air(Id);return;} // he sits, and says it
			const FVector Hips=He->Hips();
			const float Goal=FMath::GetMappedRangeValueClamped(FVector2f(20,90),FVector2f(0,1),float(FVector::Dist2D(Hips,He->GetActorLocation())))*float(Home.Land(Hips).Z-He->GetActorLocation().Z);
			DreamRise=Was<Dark?Goal:FMath::FInterpTo(DreamRise,Goal,Dt,6);
			if (He->Comes()) He->Raise(DreamRise);
			return;
		}
		if (D.bKnock) for (const float T:{Dark+.9f,Dark+1.22f,Dark+1.9f}) if (Was<T&&DreamFor>=T) Beep(TEXT("Signal_knock"),.85f,T>Dark+1.5f?.94f:1.f); // the third comes at once: he is not alone
		if (DreamFor<Dark+(D.bKnock?3.2f:Clears)) return;
		Next(Talks);Home.Air(Id);
		return;
	case Talks:
		if (Home.Voice>0||DreamFor<.5f) return;
		Next(*D.Ask[0][0]?Asks:Fades);
		return;
	case Asks:
		if (auto* PC=Cast<APlayerController>(C->GetController());PC&&DreamFor>.35f)
			DreamPick=PC->IsInputKeyDown(EKeys::One)||PC->IsInputKeyDown(EKeys::Up)?1:PC->IsInputKeyDown(EKeys::Two)||PC->IsInputKeyDown(EKeys::Down)?2:DreamFor>45?1:0;
		if (!DreamPick) return;
		C->Sound(C->UiSelect,.5f);
		Next(Answers);Home.Air(Id+(DreamPick==1?TEXT(".1"):TEXT(".2")));
		return;
	case Answers:
		if (Home.Voice>0||DreamFor<.5f) return;
		Next(D.bMore?More:Fades);
		if (D.bMore) Home.Air(Id+TEXT(".b"));
		return;
	case More:
		if (Home.Voice<=0&&DreamFor>.5f) Next(Fades);
		return;
	default:
		if (DreamFor>=Stays+WWNight::Closes+.25f) Wake();
	}
}
// The black before his eyes is that of the night again, and it passes to its end.
void FGXSignal::Wake()
{
	const FName Its(GXNights[Dreamt].Id);
	S->Seen.AddUnique(Its);S->DreamNight=Night();
	Woken=Dreamt;Dreamt=INDEX_NONE;DreamFor=0;Home.bDreams=false;
	if (Rauf.IsValid()) Rauf->Destroy();
	Rauf.Reset();
	if (bDreamBed)
	{
		C->SetActorLocation(DreamFrom,false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=C->GetController()) PC->SetControlRotation(DreamLook);
		S->Food=DreamFed; // the hunger of the whole night is counted there
		Home.Sleep=1.59f;Home.bSlept=true; // and he gets up as on any other morning
		Home.PassNight();
		UWWUserSettings::Get()->Rise();
		return;
	}
	Home.PassTo(6.5f);Home.DarkFor=.5f;Slept();Home.Checkpoint();Home.Save();
}
void FGXSignal::DreamDraw(AWWHUD& H,float W,float K) const
{
	using namespace GXC;
	using namespace WWNight;
	FGXPaint P(H,W,K);
	const float Black=DreamPart==WWNight::Opens?1-FMath::Clamp((DreamFor-Dark)/Clears,0.f,1.f):DreamPart==Fades?FMath::Clamp((DreamFor-Stays)/WWNight::Closes,0.f,1.f):0.f;
	if (Black>0) P.Box(0,0,W,1080,FLinearColor(0,0,0,Black));
	if (DreamPart!=Asks) return;
	for (int32 I=0;I<2;I++)
	{
		const auto& Can=GXNights[Dreamt].Ask[I];
		const float Y=836+I*64;
		P.Box(W/2-340,Y-26,680,52,Panel);P.Box(W/2-340,Y-26,3,52,Copper);
		P.Cap(FString::FromInt(I+1),W/2-318,Y);
		P.Write(Home.Tr(Can[0],Can[1],Can[2]),W/2-264,Y,23,Text);
	}
}
#undef GX
