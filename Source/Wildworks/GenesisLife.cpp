// What lives round the player without being hunted, and what the body says for itself: grouse that burst out of the heather, gulls over the
// surf, ducks that leave the lake when somebody comes, trout in the shallows, frogs in the fen at night; an empty stomach that growls,
// smoke that fills a shut house and makes one cough; lizards and crickets on the dry land; and the wind, which carries a hunter's smell.
#include "GenesisSession.h"
#include "WWDiary.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "WWStream.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix,int32 Count);

enum {GXGrouse,GXGull,GXDuck,GXDuckSwim,GXFish,GXLizard,GXLizardRun,GXFliers};
static const TCHAR* const GXFlier[GXFliers]={TEXT("Grouse"),TEXT("Gull"),TEXT("Duck"),TEXT("DuckSwim"),TEXT("Fish"),TEXT("Lizard"),TEXT("LizardRun")};
static constexpr int32 GXMost[GXFliers]={9,5,7,7,8,3,3};
static constexpr float GXSmokeFloor=34; // as the cold: it takes the health down to here and no further

// Which way the wind blows: from the west more often than not, and never the same for a whole day. The compass shows where it comes from.
FVector UGenesisSession::WindWay() const {return FRotator(0,20+65*FMath::Sin(S->Time/1300.f),0).Vector();}

// One instance of each for as many as are ever seen at once; whoever is not there lies under the world. A model that has not been brought in is left out.
bool UGenesisSession::LifeReady()
{
	if (Heaven) return true;
	if (Slot!=TEXT("Genesis_FirVale")) return false;
	Heaven=C->GetWorld()->SpawnActor<AActor>();
	if (!Heaven) return false;
	auto* Middle=NewObject<USceneComponent>(Heaven);
	Heaven->SetRootComponent(Middle);Middle->RegisterComponent();
	for (int32 K=0;K<GXFliers;K++)
	{
		auto* Many=NewObject<UInstancedStaticMeshComponent>(Heaven);
		auto* Shape=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),GXFlier[K],GXFlier[K],GXFlier[K]),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (Shape) Many->SetStaticMesh(Shape);
		Many->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Many->SetCastShadow(K!=GXFish);
		Many->SetNumCustomDataFloats(6); // how far the wing goes (cm), how often a second, where in its beat, and which way (Tools/found_import.py, wings)
		Many->SetBoundsScale(1.6f);
		Many->SetupAttachment(Middle);
		Many->RegisterComponent();
		if (Shape) for (int32 I=0;I<GXMost[K];I++) Many->AddInstance(FTransform(FQuat::Identity,FVector(0,0,-90000),FVector(.01)),true);
		Wings.Add(Many);
	}
	return true;
}
int32 UGenesisSession::Flying(int32 Kind) const {int32 N=0;for (const auto& B:Flock) N+=B.Kind==Kind;return N;}

// So many get up at a place and are off, away from whoever came.
void UGenesisSession::Flush(FVector At,int32 Kind,int32 N)
{
	if (!LifeReady()||!Wings[Kind]->GetStaticMesh()) return;
	const float Off=float((At-C->GetActorLocation()).GetSafeNormal2D().Rotation().Yaw);
	for (int32 I=0;I<N&&Flying(Kind)<GXMost[Kind];I++)
	{
		FGXWing B;
		B.Kind=Kind;B.At=At+FVector(FMath::FRandRange(-90.f,90.f),FMath::FRandRange(-90.f,90.f),20);
		B.Go=FRotator(0,Off+FMath::FRandRange(-48.f,48.f),0).Vector()*FMath::FRandRange(720.f,1050.f)+FVector(0,0,FMath::FRandRange(320.f,520.f));
		B.Age=-.09f*I;B.Phase=FMath::FRand();B.Turn=FMath::FRandRange(-14.f,14.f);
		Flock.Add(B);
	}
	if (const auto Of=WWLoadSounds(TEXT("bird_burst"),4);!Of.IsEmpty()) WWSay(C,Of[FMath::RandHelper(Of.Num())],At+FVector(0,0,80),EWWReach::Blow,N>3?1.f:.7f,Kind==GXGrouse?FMath::FRandRange(1.2f,1.4f):FMath::FRandRange(.9f,1.05f));
}
// A tree has come down: whatever sat near by is up and away. By day, where grouse live, and not at every tree.
void UGenesisSession::Unhang()
{
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
	{
		auto* M=A->GetStaticMeshComponent();
		if (const UStaticMesh* Look=M->GetStaticMesh();!Look||Look->GetName()!="CanopyHung") continue;
		const FVector At=A->GetActorLocation();
		if (!S->Seen.Contains("CanopyDown")&&!S->Cut.ContainsByPredicate([&](const FVector& P){return FVector::DistSquared2D(P,At)<450.*450;})) return;
		auto* Low=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/Found/CanopyHeath/StaticMeshes/CanopyHeath.CanopyHeath"));
		if (!Low) return;
		S->Seen.AddUnique("CanopyDown"); // it stays down when the fir has grown again
		UMaterialInterface *Silk=M->GetMaterial(0),*Cords=M->GetMaterial(1);
		M->SetMobility(EComponentMobility::Movable);
		M->SetStaticMesh(Low);
		M->SetMaterial(0,Silk);M->SetMaterial(1,Cords);
		A->SetActorTransform(LieOf(Land(At),A->GetActorRotation().Yaw,1,200,0));
		UE_LOG(LogTemp,Display,TEXT("GENESIS canopy: its fir is down, it lies at %s"),*A->GetActorLocation().ToCompactString());
		return;
	}
}
void UGenesisSession::Startle(FVector Near)
{
	SelfLanded(Near);
	Unhang();
	const double Now1=C->GetWorld()->GetTimeSeconds();
	const int32 Field1=GroundAt(Near);
	if (Now1<StartleAt||Hour()<6||Hour()>19||InMine(Near)||Field1==4||Field1==5||Field1==7) return;
	StartleAt=Now1+25;
	Flush(Land(Near),GXGrouse,FMath::RandRange(2,4));
}
// Fish and ducks: how high the water stands at a place, and how deep it is. Lakes, the sea and the brooks.
bool UGenesisSession::Wade(FVector P,double& Top,double& Deep) const
{
	if (Afloat(P,Top,Deep)) return true;
	const auto* Brook=AWWStream::Of(C,P);
	double Across=0;
	const int32 Row=Brook?Brook->Near(P,Across):-1;
	if (Row<0||Across>=Brook->Path[Row].W) return false;
	Top=Brook->Path[Row].Z;Deep=Brook->Flow[Row].X*(1-FMath::Square(Across/Brook->Path[Row].W));
	return true;
}

// Who is there goes its way: birds, lizards, fish.
void UGenesisSession::FlockTick(float Dt,const FVector& Me,const AWWIsland* Isle,float Pace1,bool Day,bool Deep1)
{
	const float Home=Isle?float(Isle->SeaLevel):0;
	if (Isle) GullAt=GullAt.IsZero()?Isle->ShorePoint():FMath::VInterpConstantTo(GullAt,Isle->ShorePoint(),Dt,320);
	for (int32 I=Flock.Num()-1;I>=0;I--)
	{
		auto& B=Flock[I];
		B.Age+=Dt;B.Fast=FMath::Max(0.f,B.Fast-Dt);
		const double Gap=FVector::Dist2D(B.At,Me);
		bool Gone=B.Age>90;
		if (B.Kind==GXGrouse||B.Kind==GXDuck)
		{
			if (B.Age<0) continue; // still in the grass: they do not all go at once
			const double Climb=FMath::FInterpTo(float(B.Go.Z),B.Kind==GXDuck?190.f:-30.f,Dt,.45f);
			B.Go=B.Go.RotateAngleAxis(B.Turn*Dt,FVector::UpVector);B.Go.Z=Climb;
			B.At+=B.Go*Dt*FMath::Min(1.f,.35f+B.Age*1.6f);
			Gone|=B.Age>16||Gap>17000;
		}
		else if (B.Kind==GXGull)
		{
			B.Go=B.Go.RotateAngleAxis(B.Turn*Dt,FVector::UpVector);
			B.At+=(B.Go+(FVector(GullAt.X,GullAt.Y,0)-FVector(B.At.X,B.At.Y,0))*.05)*Dt;
			B.At.Z=Home+B.Level+140*FMath::Sin(B.Age*.31f+B.Phase*6);
			B.Age=FMath::Fmod(B.Age,80.f);
			Gone=!Day||Wet>.7f||!Isle||Isle->Shore()>16000;
		}
		else if (B.Kind==GXLizard)
		{
			// It lies in the sun until somebody is nearly upon it, darts off, stops dead, and darts again.
			if (B.Fast<=0&&Gap<(C->Low()||Pace1<120?190:420))
			{
				B.Fast=FMath::FRandRange(.5f,1.2f);
				B.Go=(B.At-Me).GetSafeNormal2D().RotateAngleAxis(FMath::FRandRange(-55.f,55.f),FVector::UpVector)*FMath::FRandRange(230.f,330.f);
				if (const auto* Rustle=C->Steps.Find("brush")) C->Foot(Rustle->List,B.At,.14f,1.5f);
			}
			if (B.Fast>0)
			{
				const FVector Way=B.Go.GetSafeNormal2D(),Next=Land(B.At+B.Go*Dt),Nose=Land(Next+Way*14);
				if (Next.Z<-1000000||FMath::Abs(Next.Z-B.At.Z)>34||InWater(Next)) B.Fast=0; // a wall, an edge: it stays where it is
				else {B.At=Next;if (FMath::Abs(Nose.Z-Next.Z)<16) B.Turn=FMath::RadiansToDegrees(float(FMath::Atan2(Nose.Z-Next.Z,14.)));}
			}
			Gone=Gap>2600||Wet>.5f||!Day||Deep1;
		}
		else
		{
			// On the water and in it: slowly, in curves, turning back where it gets shallow; quickly when somebody is upon them.
			const bool Fish=B.Kind==GXFish;
			const double Room=Fish?(C->Low()||Pace1<120?170:380):(C->Low()?650:Pace1>600?1900:1350);
			if (!Fish&&(Gap<Room||(Aboard&&Gap<2400)))
			{
				DuckRest=260;
				if (const auto Of=WWLoadSounds(TEXT("duck"),4);!Of.IsEmpty()) WWSay(C,Of[FMath::RandHelper(Of.Num())],B.At,EWWReach::Blow,.9f,FMath::FRandRange(1.f,1.1f));
				const FVector From=B.At;
				const int32 N=Flying(GXDuckSwim);
				if (Isle) AWWIsland::Splash(C,From,5,1.1f);
				Flock.RemoveAll([](const FGXWing& W){return W.Kind==GXDuckSwim;});
				Flush(From,GXDuck,N);
				break; // the list is another one now
			}
			if (Fish&&Gap<Room&&B.Fast<=0) {B.Fast=FMath::FRandRange(.6f,1.1f);B.Go=(B.At-Me).GetSafeNormal2D().RotateAngleAxis(FMath::FRandRange(-40.f,40.f),FVector::UpVector)*B.Go.Size2D();}
			B.Go=B.Go.RotateAngleAxis(B.Turn*FMath::Sin(B.Age*.4f+B.Phase*6)*Dt,FVector::UpVector);
			const FVector Next=B.At+B.Go*(B.Fast>0?8.f:1.f)*Dt;
			double Top=0,Deep=0;
			if (Wade(Next+B.Go.GetSafeNormal2D()*30,Top,Deep)&&Deep>(Fish?26:18)&&FMath::Abs(Top-B.Level)<120)
			{
				B.Level=Top;B.At=Next;
				B.At.Z=Fish?Top-FMath::Clamp(Deep*(.4+.2*B.Phase),14.,90.):Top+1.5*FMath::Sin(B.Age*1.7f+B.Phase*6);
			}
			else B.Go=B.Go.RotateAngleAxis(150*FMath::Min(1.f,Dt*3)+4,FVector::UpVector); // round, away from the bank
			if (Fish) {Gone|=Gap>3200;}
			else {B.Age=FMath::Fmod(B.Age,80.f);Gone=Gap>14000||!Day;}
		}
		if (Gone) Flock.RemoveAtSwap(I);
	}
}
// Gulls at the shore, ducks and fish on the lakes.
void UGenesisSession::WaterLife(const FVector& Me,const AWWIsland* Isle,bool Day,bool Deep1)
{
	if (Isle&&Day&&!Deep1&&GullRest<=0)
	{
		GullRest=5;
		if (Isle->Shore()<9000&&Wet<.6f&&!Flying(GXGull)&&Wings[GXGull]->GetStaticMesh())
			for (int32 I=0,N=FMath::RandRange(2,GXMost[GXGull]);I<N;I++)
			{
				FGXWing B;
				B.Kind=GXGull;B.Phase=FMath::FRand();B.Turn=(FMath::RandBool()?1:-1)*FMath::FRandRange(11.f,22.f);B.Level=FMath::FRandRange(1100.f,2700.f);
				B.At=GullAt+FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(1500.f,3600.f);
				B.Go=FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(700.f,950.f);
				Flock.Add(B);
			}
	}
	if (Isle&&Day&&!Deep1&&DuckRest<=0)
	{
		DuckRest=3;
		if (!Flying(GXDuckSwim)&&Wings[GXDuckSwim]->GetStaticMesh())
			for (const auto& L:Isle->Lakes)
			{
				if (FVector::Dist2D(FVector(L),Me)>L.W+5000||L.Z>3000) continue; // no ducks on the cold water under the peak
				for (int32 Try=0;Try<12&&!Flying(GXDuckSwim);Try++)
				{
					const FVector P=Me+FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(2600.f,7000.f);
					double Top=0,Deep=0;
					if (!Afloat(P,Top,Deep)||Deep<45||FMath::Abs(Top-L.Z)>80) continue;
					for (int32 I=0,N=FMath::RandRange(3,GXMost[GXDuckSwim]);I<N;I++)
					{
						FGXWing B;
						B.Kind=GXDuckSwim;B.Phase=FMath::FRand();B.Turn=FMath::FRandRange(8.f,20.f);
						B.At=P+FVector(FMath::FRandRange(-260.f,260.f),FMath::FRandRange(-260.f,260.f),0);
						if (!Afloat(B.At,Top,Deep)||Deep<20) continue;
						B.Level=B.At.Z=Top;B.Go=FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(18.f,42.f);
						Flock.Add(B);
					}
				}
			}
		else if (Flying(GXDuckSwim))
			if (const auto* B=Flock.FindByPredicate([](const FGXWing& W){return W.Kind==GXDuckSwim;});FMath::FRand()<.3f)
				if (const auto Of=WWLoadSounds(TEXT("duck"),4);!Of.IsEmpty()) WWSay(C,Of[FMath::RandHelper(Of.Num())],B->At,EWWReach::Blow,.45f,FMath::FRandRange(.95f,1.1f));
	}
	if (FishIn<=0&&!Deep1)
	{
		FishIn=.8f;
		if (Flying(GXFish)<GXMost[GXFish]&&Wings[GXFish]->GetStaticMesh())
			for (int32 Try=0;Try<4;Try++)
			{
				const FVector P=Me+FRotator(0,C->GetControlRotation().Yaw+FMath::FRandRange(-80.f,80.f),0).Vector()*FMath::FRandRange(500.f,2300.f);
				double Top=0,Deep=0;
				if (!Wade(P,Top,Deep)||Deep<34||Deep>420||FMath::Abs(Top-Me.Z)>900) continue;
				FGXWing B;
				B.Kind=GXFish;B.Phase=FMath::FRand();B.Turn=FMath::FRandRange(20.f,60.f);B.Level=Top;
				B.At=FVector(P.X,P.Y,Top-FMath::Clamp(Deep*(.4+.2*B.Phase),14.,90.));
				B.Go=FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(12.f,38.f);
				Flock.Add(B);
				break;
			}
	}
}
// Lizards and crickets, frogs, an owl, and what sits in the heather.
void UGenesisSession::LandLife(float Dt,const FVector& Me,const AWWIsland* Isle,float Pace1,float Clock,bool Day,bool Deep1,int32 On)
{
	// On the dry land something is always lying in the sun, and crickets sing until somebody comes near.
	if (Isle&&On==5&&Day&&!Deep1&&Wet<.3f)
	{
		if ((LizardIn-=Dt)<=0)
		{
			LizardIn=2;
			if (Pace1>60&&Flying(GXLizard)<GXMost[GXLizard]&&Wings[GXLizard]->GetStaticMesh())
			{
				const FVector P=Land(Me+FRotator(0,C->GetControlRotation().Yaw+FMath::FRandRange(-50.f,50.f),0).Vector()*FMath::FRandRange(800.f,1700.f));
				if (P.Z>-1000000&&FMath::Abs(P.Z-Me.Z)<300&&!InWater(P))
				{
					FGXWing B;
					B.Kind=GXLizard;B.At=P;B.Phase=FMath::FRand();B.Go=FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector();
					const FVector Nose=Land(P+B.Go*14);
					if (FMath::Abs(Nose.Z-P.Z)<16) {B.Turn=FMath::RadiansToDegrees(float(FMath::Atan2(Nose.Z-P.Z,14.)));Flock.Add(B);}
				}
			}
		}
		if ((CricketIn-=Dt)<=0)
		{
			CricketIn=FMath::FRandRange(1.2f,6.f);
			if (const auto Of=WWLoadSounds(TEXT("cricket"),4);!Of.IsEmpty())
				WWSay(C,Of[FMath::RandHelper(Of.Num())],Me+FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(900.f,2600.f)-FVector(0,0,70),EWWReach::Step,FMath::FRandRange(.25f,.6f),FMath::FRandRange(.92f,1.1f));
		}
	}
	// Frogs call in the dark by the pools, and hold their breath while somebody runs past.
	if (Pace1>300) FrogIn=FMath::Max(FrogIn,5.f);
	if (FrogIn<=0)
	{
		FrogIn=FMath::FRandRange(.8f,5.f);
		if ((Clock>19.5f||Clock<5.5f)&&!Deep1&&Cold<.1f&&(On==2||(Isle&&Isle->ByLake(Me,2500)&&On!=7)))
			if (const auto Of=WWLoadSounds(TEXT("frog"),4);!Of.IsEmpty())
				WWSay(C,Of[FMath::RandHelper(Of.Num())],Me+FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(700.f,3000.f)-FVector(0,0,60),EWWReach::Step,FMath::FRandRange(.4f,.8f),FMath::FRandRange(.85f,1.15f));
	}
	// An owl, far off among the trees, on a dry night: now and then, never often.
	if (OwlIn<=0)
	{
		OwlIn=FMath::FRandRange(45.f,150.f);
		if ((Clock>20.5f||Clock<4.5f)&&!Deep1&&!Aboard&&Cold<.1f&&Wet<.1f&&(On==-1||On==1||On==3))
			if (const auto Of=WWLoadSounds(TEXT("owl"),2);!Of.IsEmpty())
				WWSay(C,Of[FMath::RandHelper(Of.Num())],Me+FRotator(0,FMath::FRandRange(0.f,360.f),0).Vector()*FMath::FRandRange(2500.f,5000.f)+FVector(0,0,700),EWWReach::Tree,FMath::FRandRange(.5f,.8f),FMath::FRandRange(.94f,1.04f));
	}
	// Whoever crashes through the heather puts up what sat in it: one, sometimes a whole covey. Whoever creeps does not.
	if (Day&&!Deep1&&!Aboard&&!C->bSwim&&!C->Low()&&Pace1>260) Strolled+=Pace1*Dt;
	if (Strolled>NextFlush)
	{
		static const bool Often=FParse::Param(FCommandLine::Get(),TEXT("gxlife")); // dev: every ten steps
		Strolled=0;NextFlush=Often?1000:FMath::FRandRange(7000.f,19000.f);
		const FVector P=Land(Me+FRotator(0,float(C->GetVelocity().Rotation().Yaw)+FMath::FRandRange(-35.f,35.f),0).Vector()*FMath::FRandRange(650.f,1050.f));
		const int32 There=P.Z>-1000000?GroundAt(P):5;
		if ((There==-1||There==0||There==1||There==3||There==6)&&FMath::Abs(P.Z-Me.Z)<400&&!InWater(P)&&!S->Units.ContainsByPredicate([&](const FGXUnit& U){return FVector::DistSquared2D(U.Pos,P)<2500.*2500;}))
			Flush(P,GXGrouse,FMath::FRand()<.6f?1:FMath::FRand()<.6f?FMath::RandRange(2,3):FMath::RandRange(5,GXMost[GXGrouse]));
	}
}
// All of them as one picture.
void UGenesisSession::DrawFlock()
{
	TArray<FTransform> Where[GXFliers];
	for (const auto& B:Flock)
	{
		const bool Scurries=B.Kind==GXLizard&&B.Fast>0;
		const int32 Shown=Scurries&&Wings[GXLizardRun]->GetStaticMesh()?int32(GXLizardRun):B.Kind;
		auto& List=Where[Shown];
		if (List.Num()>=GXMost[Shown]||B.Age<0) continue;
		const float Yaw1=float(B.Go.Rotation().Yaw);
		FRotator Way(0,Yaw1,0);
		float Beat[6]={0,0,B.Phase,0,0,1};
		if (B.Kind==GXGrouse) {Beat[0]=17;Beat[1]=B.Age<3||FMath::Fmod(B.Age,2.4f)<1.3f?9.f:0.f;Way.Pitch=FMath::Clamp(float(B.Go.Z)/16,-8.f,26.f);if (Beat[1]==0) Beat[0]=0;}
		else if (B.Kind==GXDuck) {Beat[0]=21;Beat[1]=5.5f;Way.Pitch=FMath::Clamp(float(B.Go.Z)/22,0.f,20.f);}
		else if (B.Kind==GXGull) {const float Cycle=FMath::Fmod(B.Age+B.Phase*7,7.f);Beat[0]=20*FMath::SmoothStep(0.f,.5f,Cycle)*(1-FMath::SmoothStep(1.8f,2.6f,Cycle));Beat[1]=2.1f;Way.Roll=B.Turn*1.1f;}
		else if (B.Kind==GXFish) {const FVector Side=FRotator(0,Yaw1+90,0).Vector();Beat[0]=B.Fast>0?3.4f:2.f;Beat[1]=B.Fast>0?7.f:1.6f;Beat[3]=float(Side.X);Beat[4]=float(Side.Y);Beat[5]=0;}
		else if (B.Kind==GXLizard) Way.Pitch=B.Turn+(!Scurries&&FMath::Fmod(B.Age+5*B.Phase,7.f)<.9f?4*FMath::Abs(FMath::Sin(B.Age*11)):0); // it nods at whoever looks
		Wings[Shown]->SetCustomData(List.Num(),MakeArrayView(Beat,6),false);
		FVector Size(B.Kind==GXFish?.8+.7*B.Phase:.92+.16*B.Phase);
		if (Scurries&&int32(B.Age*18)%2) Size.Y=-Size.Y; // the other half of its step
		List.Add(FTransform(Way,B.At,Size));
	}
	for (int32 K=0;K<GXFliers;K++)
	{
		auto* Many=Wings[K].Get();
		if (!Many||!Many->GetStaticMesh()||(Where[K].IsEmpty()&&!FlockOut[K])) continue;
		FlockOut[K]=!Where[K].IsEmpty();
		while (Where[K].Num()<GXMost[K]) Where[K].Add(FTransform(FQuat::Identity,FVector(0,0,-90000),FVector(.01)));
		Many->BatchUpdateInstancesTransforms(0,Where[K],true,true,false);
	}
}
void UGenesisSession::LifeTick(float Dt)
{
	const FWWStep Timed1(TEXT("birds and fish"));
	if (Title||bFilm||!LifeReady()) return;
	const FVector Me=C->GetActorLocation();
	const auto* Isle=AWWIsland::Of(C);
	const float Pace1=float(C->GetVelocity().Size2D()),Clock=Hour();
	const bool Day=Clock>6&&Clock<19,Deep1=InMine(Me);
	BodySays(Dt);
	if (Deep1) Flock.Reset(); // none of them down there

	// ---- who is there goes its way
	FlockTick(Dt,Me,Isle,Pace1,Day,Deep1);

	// ---- who comes. Asked a few times a minute; none of it is ever saved.
	GullRest-=Dt;DuckRest-=Dt;FishIn-=Dt;FrogIn-=Dt;OwlIn-=Dt;
	const int32 On=GroundAt(Me);
	WaterLife(Me,Isle,Day,Deep1);
	LandLife(Dt,Me,Isle,Pace1,Clock,Day,Deep1,On);

	// ---- and all of it is drawn
	DrawFlock();
}

// ---- the body. A stomach under a fifth growls; smoke makes one cough, by a chimney without a filter and most of all in a shut house with a fire in it.
void UGenesisSession::BodySays(float Dt)
{
	const FVector Me=C->GetActorLocation(),Mouth=C->Camera->GetComponentLocation();
	if (S->Food<20&&S->Need()>0&&(BellyIn-=Dt)<=0)
	{
		BellyIn=FMath::FRandRange(35.f,80.f);
		if (const auto Of=WWLoadSounds(TEXT("belly"),3);!Of.IsEmpty()) WWSay(C,Of[FMath::RandHelper(Of.Num())],Me+FVector(0,0,20),EWWReach::Step,.35f,FMath::FRandRange(.42f,.55f));
	}
	if ((RoomClock+=Dt)>1)
	{
		RoomClock=0;bShut=bSooty=false;
		const FGXUnit* Fire=nullptr;
		for (const auto& U:S->Units)
		{
			if (!U.Live) continue;
			if ((U.Kind=="Campfire"||(U.Kind=="Kiln"&&FlueOf(U).Z<U.Pos.Z+220))&&FVector::DistSquared(U.Pos,Me)<750.*750) Fire=&U; // a chimney takes its smoke out
			bSooty|=U.Busy&&UGenesisSave::Smoky(U.Kind)&&WWStacks::Count(U.Input,"Filter")==0&&FVector::DistSquared(U.Pos,Me)<900.*900;
		}
		if (Fire&&Covered&&!InMine(Me))
		{
			// From over the fire outwards, at the height of the chest and of the head: one way out, a door or a window, and it does not gather.
			FCollisionQueryParams Q(NAME_None,true,C);
			int32 Out=0;
			for (int32 I=0;I<40&&!Out;I++)
			{
				const FVector From=Fire->Pos+FVector(0,0,I<20?125:170);
				FHitResult Hit;
				Out+=!C->GetWorld()->LineTraceSingleByChannel(Hit,From,From+FRotator(0,18*I+(I<20?0:9),0).Vector()*1100,ECC_Visibility,Q);
			}
			bShut=!Out;
		}
	}
	const float Was=Fumes;
	Fumes=FMath::FInterpConstantTo(Fumes,bShut?1.f:0.f,Dt,bShut?1/40.f:1/6.f);
	if (Was<.3f&&Fumes>=.3f) {Self("smoke");Feedback(GX("Tüstü evə yığılır. Qapını aç və ya divara pəncərə qoy","Smoke is filling the house. Open the door or put in a window","Duman eve doluyor. Kapıyı aç ya da duvara pencere koy"));ToastTime=6;}
	if (Fumes>.9f&&C->Health>GXSmokeFloor) {C->Heal=0;C->Hurt(FMath::Min(.8f*Dt,C->Health-GXSmokeFloor));}
	if (Fumes>0||Was>0)
	{
		auto& View=C->Camera->PostProcessSettings;
		View.bOverride_SceneColorTint=Fumes>0;View.SceneColorTint=FMath::Lerp(FLinearColor::White,FLinearColor(.74f,.68f,.6f),Fumes);
	}
	{
		// The player's own say over the picture; smoke darkens the edge whatever he has chosen.
		const auto* Set=UWWUserSettings::Get();
		auto& View=C->Camera->PostProcessSettings;
		View.VignetteIntensity=(Set->bVignette?.25f:0.f)+.55f*Fumes;
		View.bOverride_LocalExposureDetailStrength=true;View.LocalExposureDetailStrength=Set->bClarity?1.35f:1.f;
	}
	if (Fumes>.4f||bSooty)
	{
		if ((CoughIn-=Dt*(Fumes>.4f?1.f:.3f))<=0)
		{
			CoughIn=FMath::FRandRange(3.5f,8.f);
			if (const auto Of=WWLoadSounds(TEXT("cough"),4);!Of.IsEmpty()) WWSay(C,Of[FMath::RandHelper(Of.Num())],Mouth-FVector(0,0,14),EWWReach::Step,.55f,FMath::FRandRange(.94f,1.04f));
			C->Jolt(.7f);
		}
	}
	else CoughIn=2;
}
// The first beast that is off before it has seen anybody: the player is told why.
void UGenesisSession::Scented()
{
	if (bScented) return;
	bScented=true;
	Feedback(FString::Printf(TEXT("%s   %s"),*WWKeySays("Page"),*GX("Külək iyini heyvana apardı. Ona küləyin əksinə yaxınlaş, pusula küləyi göstərir","The wind carried your smell to it. Come up against the wind, the compass shows it","Rüzgâr kokunu ona taşıdı. Rüzgâra karşı yaklaş, pusula rüzgârı gösterir")));
	ToastTime=7;
}

// Part of -gxeratest.
void UGenesisSession::LifeTest()
{
#if !UE_BUILD_SHIPPING
	int32 Good=0,Bad=0;
	auto Expect=[&](bool Yes,const TCHAR* What){(Yes?Good:Bad)++;UE_LOG(LogTemp,Display,TEXT("GENESIS LIFE %s: %s"),Yes?TEXT("ok"):TEXT("FAILED"),What);};
	Expect(LifeReady(),TEXT("there is a sky"));
	if (Heaven)
	{
		for (int32 K=0;K<GXFliers;K++) Expect(Wings[K]->GetStaticMesh()!=nullptr,*FString::Printf(TEXT("the model %s"),GXFlier[K]));
		Flock.Reset();
		if (Wings[GXGrouse]->GetStaticMesh())
		{
			const FVector At=Land(C->GetActorLocation()+FVector(900,0,0));
			Flush(At,GXGrouse,6);
			Expect(Flying(GXGrouse)==6,TEXT("six get up"));
			TArray<FVector> From;for (const auto& B:Flock) From.Add(B.At);
			for (int32 I=0;I<60;I++) LifeTick(1/30.f);
			bool Away=Flying(GXGrouse)==6;
			for (int32 I=0;I<From.Num()&&I<Flock.Num();I++) Away&=Flock[I].At.Z>From[I].Z+150&&FVector::Dist2D(Flock[I].At,C->GetActorLocation())>1200;
			Expect(Away,TEXT("up and away from who came"));
			for (int32 I=0;I<600;I++) LifeTick(1/30.f);
			Expect(!Flying(GXGrouse),TEXT("and gone"));
		}
		Flock.Reset();
	}
	const float Had=Fumes;
	const float Health=C->Health;
	bShut=true;RoomClock=-1000;Fumes=0;
	for (int32 I=0;I<60;I++) BodySays(1);
	Expect(Fumes>.99f&&C->Health<Health&&C->Health>=GXSmokeFloor,TEXT("smoke gathers in a shut house and hurts, but does not kill"));
	bShut=false;
	for (int32 I=0;I<8;I++) BodySays(1);
	Expect(Fumes<=0,TEXT("an open door lets it out"));
	Fumes=Had;C->Health=Health;RoomClock=0;
	Expect(FMath::IsNearlyEqual(WindWay().Size(),1.,.001),TEXT("the wind has a way"));
	UE_LOG(LogTemp,Display,TEXT("GENESIS LIFE: %d ok, %d failed"),Good,Bad);
#endif
}
#undef GX
