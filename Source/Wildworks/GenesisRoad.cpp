// Over land with a load: the cable way between two towers, for a mountain or a bog.
// The way of its cabins is worked out like a drone's (UGenesisSave::Fly); here is the rope they hang from.
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSound.h"
#include "WWStream.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundAttenuation.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

static constexpr double GXRopeHigh=930,GXCabinDeep=345; // over the foot of a tower; how far a cabin's floor hangs under the rope

// Side: 170 for the rope on the right of whoever looks from P to Q, -170 for the other.
FVector UGenesisSession::RopeAt(FVector P,FVector Q,double T,double Side) const
{
	const FVector Up(0,0,GXRopeHigh),Aside=FRotator(0,(Q-P).Rotation().Yaw+90,0).Vector()*Side;
	const double Sag=FMath::Min(FVector::Dist2D(P,Q)*.02,900.);
	return FMath::Lerp(P,Q,T)+Up+Aside-FVector(0,0,4*Sag*T*(1-T));
}
double UGenesisSession::RopeRoom(FVector P,FVector Q) const
{
	const auto* Isle=AWWIsland::Of(C);
	const int32 N=FMath::Clamp(FMath::CeilToInt32(FVector::Dist2D(P,Q)/400),8,200);
	double Least=1e9;
	for (int32 I=1;I<N;I++) for (double Side:{-170.,170.})
	{
		const FVector At=RopeAt(P,Q,double(I)/N,Side);
		double Floor=0;
		if (!Isle||!Isle->Ground(At.X,At.Y,Floor)) Floor=Land(At).Z;
		Least=FMath::Min(Least,At.Z-GXCabinDeep-Floor);
	}
	return Least;
}
bool UGenesisSession::ByRope(FVector P,double Room) const
{
	for (const auto& L:S->Links)
	{
		if (L.Kind!="Ropeway"||!S->Units.IsValidIndex(L.A)||!S->Units.IsValidIndex(L.B)) continue;
		const FVector A=S->Units[L.A].Pos,B=S->Units[L.B].Pos,Flat(P.X,P.Y,0);
		if (FVector::DistSquared2D(Flat,FMath::ClosestPointOnSegment(Flat,FVector(A.X,A.Y,0),FVector(B.X,B.Y,0)))<Room*Room) return true;
	}
	return false;
}
// The trees between two towers are taken out before the rope goes up, as wide as two cabins need it. In the vale its own old firs stay: there the
// player looks for a gap or makes one with the axe.
void UGenesisSession::ClearAisle(FVector P,FVector Q)
{
	const int32 N=FMath::Max(1,FMath::CeilToInt32(FVector::Dist2D(P,Q)/300));
	if (auto* Isle=AWWIsland::Of(C))
		for (int32 I=0;I<=N;I++)
		{
			const FVector At=FMath::Lerp(P,Q,double(I)/N);
			Isle->Mow(FBox(At-FVector(260,260,3000),At+FVector(260,260,4500)),true);
		}
	const FVector A(P.X,P.Y,0),B(Q.X,Q.Y,0);
	for (TActorIterator<AWWResourceNode> Tree(C->GetWorld());Tree;++Tree)
	{
		const FVector At(Tree->GetActorLocation().X,Tree->GetActorLocation().Y,0);
		if (Tree->Item=="Wood"&&!AWWIsland::InVale(Tree->GetActorLocation())&&FVector::DistSquared(At,FMath::ClosestPointOnSegment(At,A,B))<480.*480) Tree->Destroy();
	}
}
void UGenesisSession::StringRopes(const FGXLink& L,AStaticMeshActor* A)
{
	const FVector P=S->Units[L.A].Pos,Q=S->Units[L.B].Pos,O=A->GetActorLocation();
	const int32 N=FMath::Clamp(FMath::CeilToInt32(FVector::Dist(P,Q)/1500),4,40);
	for (double Side:{-170.,170.}) for (int32 I=0;I<N;I++)
	{
		const double T0=double(I)/N,T1=double(I+1)/N,D=.25/N;
		auto Way=[&](double T){return (RopeAt(P,Q,FMath::Min(1.,T+D),Side)-RopeAt(P,Q,FMath::Max(0.,T-D),Side))/(FMath::Min(1.,T+D)-FMath::Max(0.,T-D))/N;};
		auto* M=NewObject<USplineMeshComponent>(A);
		M->SetMobility(EComponentMobility::Movable);
		M->SetStaticMesh(Model("WireSeg"));
		M->SetForwardAxis(ESplineMeshAxis::X,false);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetupAttachment(A->GetRootComponent());
		M->SetStartScale(FVector2D(1.8),false);M->SetEndScale(FVector2D(1.8),false);
		M->SetStartAndEnd(RopeAt(P,Q,T0,Side)-O,Way(T0),RopeAt(P,Q,T1,Side)-O,Way(T1),true);
		M->RegisterComponent();
	}
}

// ---- the truck. It is put down at a truck stop and driven by hand; whoever drives it from one stop to another and back has shown it a way, and gets
// out while it goes on by itself (UGenesisSave::Haul). A stop fills it or empties it, as the player sets it.
static constexpr double GXDock=476; // how far in front of a stop it stands, its back to the ramp
static const FVector GXWheels[4]={{135,-74,37},{135,74,37},{-135,-74,37},{-135,74,37}}; // as the model was drawn its outer side is on the left

int32 UGenesisSession::TruckStopAt(FVector P,double Room) const
{
	return S->Units.IndexOfByPredicate([&](const FGXUnit& U){return U.Kind=="TruckStop"&&FVector::DistSquared(U.Pos+FRotator(0,U.Yaw,0).Vector()*GXDock,P)<Room*Room;});
}
int32 UGenesisSession::NearTruck() const
{
	const FVector Me=C->GetActorLocation();
	int32 Best=-1;double Least=360.*360;
	for (int32 I=0;I<S->Trucks.Num();I++) if (const double D=FVector::DistSquared2D(S->Trucks[I].Pos,Me);D<Least&&FMath::Abs(S->Trucks[I].Pos.Z-Me.Z)<300) {Least=D;Best=I;}
	return Best;
}
// What E means by a truck: 8 put one down, 9 climb in, 10 get out.
int32 UGenesisSession::RoadKey() const
{
	if (Driving>=0) return 10;
	if (NearTruck()>=0) return 9;
	if (C->Inventory->CountOf("Truck")>0)
		if (const int32 Stop=TruckStopAt(C->GetActorLocation(),900);Stop>=0)
		{
			const FVector Dock=S->Units[Stop].Pos+FRotator(0,S->Units[Stop].Yaw,0).Vector()*GXDock;
			if (S->Trucks.Num()<12&&!S->Trucks.ContainsByPredicate([&](const FGXTruck& T){return FVector::DistSquared2D(T.Pos,Dock)<600.*600;})) return 8;
		}
	return 0;
}
FString UGenesisSession::RoadSays(int32 What) const
{
	auto Load=[&](const FGXTruck& T){int32 N=0;for (const auto& In:T.Load) N+=In.Count;return FString::Printf(TEXT("     %d / %d"),N,UGenesisSave::TruckRoom);};
	if (What==8) return GX("    /    Yük maşınını bura qoy","    /    Put the truck down here","    /    Kamyonu buraya koy");
	if (What==10&&bRides) return GX("    /    Düş","    /    Get out","    /    İn");
	if (What==10&&S->Trucks.IsValidIndex(Driving))
	{
		const auto& T=S->Trucks[Driving];
		return (T.Knows?GX("    /    Düş, yolu özü gedəcək","    /    Get out, it will drive the way itself","    /    İn, yolu kendisi gidecek"):GX("    /    Düş","    /    Get out","    /    İn"))+FString::Printf(TEXT("     %d %s"),FMath::RoundToInt(FMath::Abs(Rigs.IsValidIndex(Driving)?Rigs[Driving].Go:0)*.036f),*GX("km/saat","km/h","km/sa"))+Load(T)
			+(T.Knows||T.Halts.IsEmpty()?FString():GX("     yol yazılır, dayanacaq: ","     learning the way, stops: ","     yol kaydediliyor, durak: ")+FString::FromInt(T.Halts.Num()));
	}
	if (const int32 I=NearTruck();What==9&&I>=0&&MateDrives(S->Trucks[I].Pos)) return GX("    /    Yanında otur","    /    Sit beside them","    /    Yanına otur");
	else if (What==9&&I>=0)
		return GX("    /    Yük maşınını sür","    /    Drive the truck","    /    Kamyonu sür")+Load(S->Trucks[I])+(S->Trucks[I].Runs?GX("     özü işləyir","     it drives itself","     kendisi çalışıyor"):FString())+GX("     X   Çantaya yığ","     X   Into the pack","     X   Çantaya al");
	return FString();
}
void UGenesisSession::RoadUse(int32 What)
{
	if (What==8)
	{
		const int32 Stop=TruckStopAt(C->GetActorLocation(),900);
		if (Stop<0||C->Inventory->CountOf("Truck")<=0) return;
		const auto& U=S->Units[Stop];
		FVector On;FRotator Lean;
		const FVector At=U.Pos+FRotator(0,U.Yaw,0).Vector()*GXDock;
		if (!Rest(nullptr,At,U.Yaw,On,Lean)||FMath::Abs(Lean.Pitch)>25||FMath::Abs(Lean.Roll)>25) {Feedback(GX("Dayanacağın önü yük maşını üçün çox dikdir","The ground in front of the stop is too steep for it","Durağın önü kamyon için fazla dik"));return;}
		C->Inventory->Add("Truck",-1);
		auto& T=S->Trucks.AddDefaulted_GetRef();
		T.Pos=On;T.Yaw=U.Yaw;
		Garage();
		C->Sound(C->ForgeSounds,.8f);
		Save();
	}
	else if (What==9)
	{
		Driving=NearTruck();
		if (Driving<0) return;
		auto& T=S->Trucks[Driving];
		bRides=MateDrives(T.Pos);
		if (!bRides) {T.Runs=false;T.Go=0;}
		if (!bRides&&Rigs.IsValidIndex(Driving)) {T.Pos=Rigs[Driving].At;Rigs[Driving].Go=0;}
		S->Held=NAME_None;Equip=.32f;
		C->GetCharacterMovement()->StopMovementImmediately();
		C->GetCharacterMovement()->SetMovementMode(MOVE_None);
		if (C->Controller) C->Controller->SetControlRotation(FRotator(-4,T.Yaw,0));
		C->Sound(C->ForgeSounds,.35f);
		if (!bRides&&!S->Milestones.Contains("Truck")) {S->Milestones.Add("Truck");Feedback(GX("W baxdığın yerə aparır, S geri. Bir dayanacaqdan o birinə sür və qayıt: yolu öyrənəcək","W takes you where you look, S backs up. Drive from one stop to another and back: it learns the way","W baktığın yere götürür, S geri. Bir duraktan diğerine sür ve dön: yolu öğrenir"));ToastTime=10;}
	}
	else if (What==10) GetOut();
}
void UGenesisSession::GetOut()
{
	if (!S->Trucks.IsValidIndex(Driving)) {Driving=-1;return;}
	auto& T=S->Trucks[Driving];
	const FVector F=FRotator(0,T.Yaw,0).Vector(),Side(-F.Y,F.X,0);
	const float Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	for (const FVector& To:{Side*-170-F*20,Side*170-F*20,Side*-170+F*160,Side*170+F*160,F*-330,F*330})
	{
		const double Z=RoadUnder(T.Pos+To,Rigs.IsValidIndex(Driving)?Rigs[Driving].Body.Get():nullptr);
		const FVector P(T.Pos.X+To.X,T.Pos.Y+To.Y,Z);
		if (Z<-1e8||FMath::Abs(Z-T.Pos.Z)>220) continue;
		FCollisionQueryParams Q(NAME_None,false,C);
		if (C->GetWorld()->OverlapBlockingTestByChannel(P+FVector(0,0,Half+12),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(C->GetCapsuleComponent()->GetScaledCapsuleRadius(),Half),Q)) continue;
		if (!bRides&&T.Knows&&FVector::Dist2D(T.Pos,FVector(T.Spot(T.Travel)))<1500)
		{
			T.Runs=true;
			Feedback(GX("Yük maşını yolu özü gedir","The truck goes on by itself","Kamyon yola kendisi devam ediyor"));
		}
		Driving=-1;bRides=false;
		C->SetActorLocation(P+FVector(0,0,Half+6),false,nullptr,ETeleportType::TeleportPhysics);
		C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		C->Sound(C->ForgeSounds,.3f);
		Save();
		return;
	}
	Feedback(GX("Qapını açmağa yer yoxdur, bir az irəli sür","No room to open the door, drive on a little","Kapıyı açacak yer yok, biraz ileri sür"));
}
void UGenesisSession::PackTruck(int32 I)
{
	if (!S->Trucks.IsValidIndex(I)||Driving>=0) return;
	auto All=S->Trucks[I].Load;WWStacks::Add(All,"Truck",1);
	if (!FitsAll(All)) return; // it stays where it is, with all that is on it
	for (const auto& T:All) Stow(T.Item,T.Count);
	S->Trucks.RemoveAt(I);
	Garage();
	C->Sound(C->PickSounds,.6f);
	Save();
}
// Every truck of the save has a body, its wheels and what may lie on its bed.
void UGenesisSession::Garage()
{
	for (auto& R:Rigs) if (R.Body.IsValid()) R.Body->Destroy();
	Rigs.Reset();
	for (const auto& T:S->Trucks)
	{
		auto& R=Rigs.AddDefaulted_GetRef();
		R.At=R.Track=T.Pos;R.Lean=FRotator(0,T.Yaw,0);
		auto* A=Spawn("Truck",T.Pos,T.Yaw);
		R.Body=A;
		if (!A) continue;
		A->Tags.Reset();A->Tags.Add("GenesisTruck");
		A->GetStaticMeshComponent()->SetCastShadow(true);
		auto Part=[&](FName K,FVector At)
		{
			auto* M=NewObject<UStaticMeshComponent>(A);
			M->SetMobility(EComponentMobility::Movable);M->SetStaticMesh(Model(K));
			M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetGenerateOverlapEvents(false);
			M->SetupAttachment(A->GetRootComponent());M->SetRelativeLocation(At);
			M->RegisterComponent();
			return M;
		};
		for (const FVector& At:GXWheels) R.Wheels.Add(Part("TruckWheel",At));
		for (const char* K:{"TruckCrate1","TruckCrate2","TruckCrate3","TruckOre","TruckOreFull"}) {R.Cargo.Add(Part(FName(K),FVector(-144.5,0,75.5)));R.Cargo.Last()->SetVisibility(false);}
		auto* L=NewObject<USpotLightComponent>(A);
		L->SetMobility(EComponentMobility::Movable);L->SetupAttachment(A->GetRootComponent());
		L->SetRelativeLocationAndRotation(FVector(212,0,84),FRotator(-5,0,0));
		L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(2600);L->SetAttenuationRadius(4200);L->SetInnerConeAngle(14);L->SetOuterConeAngle(36);
		L->SetLightColor(FLinearColor(1,.9f,.72f));L->SetCastShadows(false);L->SetVisibility(false);
		L->RegisterComponent();
		R.Lamps=L;
	}
}
double UGenesisSession::RoadUnder(FVector P,const AActor* Own) const
{
	FHitResult Hit;FCollisionQueryParams Q(NAME_None,false,C);
	if (Own) Q.AddIgnoredActor(Own);
	return C->GetWorld()->LineTraceSingleByChannel(Hit,P+FVector(0,0,170),P-FVector(0,0,450),ECC_WorldStatic,Q)?Hit.ImpactPoint.Z:-1e9;
}
// How it stands on its four wheels at a place; false where one of them would hang in the air.
bool UGenesisSession::Rest(const AActor* Own,FVector At,float Course,FVector& On,FRotator& Lean) const
{
	const FVector F=FRotator(0,Course,0).Vector(),Side(-F.Y,F.X,0);
	double H[4];
	for (int32 I=0;I<4;I++) if ((H[I]=RoadUnder(At+F*GXWheels[I].X+Side*GXWheels[I].Y,Own))<-1e8) return false;
	On=FVector(At.X,At.Y,(H[0]+H[1]+H[2]+H[3])/4);
	Lean=FRotator(FMath::RadiansToDegrees(FMath::Atan2((H[0]+H[1]-H[2]-H[3])/2,270.)),Course,FMath::RadiansToDegrees(FMath::Atan2((H[0]+H[2]-H[1]-H[3])/2,148.)));
	return true;
}
void UGenesisSession::Drive(FGXTruck& T,FGXRig& R,FVector Push,bool Fast,float Dt)
{
	const float Look=C->GetControlRotation().Yaw;
	const double Ahead=Push|FRotator(0,Look,0).Vector(),Aside=Push|FRotator(0,Look+90,0).Vector();
	const bool Still=Push.IsNearlyZero(.05),Back=!Still&&Ahead<-.5;
	const float Climb=FMath::Clamp(R.Lean.Pitch*(Back?-1:1)/45.f,0.f,.6f),Want=Still?0.f:(Back?-280.f:Fast?1250.f:820.f)*(1-Climb);
	R.Go=FMath::FInterpConstantTo(R.Go,Want,Dt,FMath::Abs(Want)<FMath::Abs(R.Go)||Want*R.Go<0?620.f:300.f);
	// The faster it goes, the less the wheels are turned: at full speed it needs forty metres to come round.
	const float Most=34/(1+FMath::Square(R.Go/600)),Turn=Still?0.f:Back?float(Aside)*32:FMath::FindDeltaAngleDegrees(T.Yaw,float(Push.Rotation().Yaw));
	R.Steer=FMath::FInterpTo(R.Steer,FMath::Clamp(Turn,-Most,Most),Dt,5.f);
	if (FMath::Abs(R.Go)<1) return;
	const AActor* Own=R.Body.Get();
	const float Course=T.Yaw+FMath::RadiansToDegrees(R.Go/270*FMath::Tan(FMath::DegreesToRadians(R.Steer)))*Dt;
	const FVector F=FRotator(0,Course,0).Vector(),Side(-F.Y,F.X,0),Next=T.Pos+F*(R.Go*Dt);
	if (R.Go>150&&FVector::DistSquared2D(T.Pos,R.Broke)>80.*80) {R.Broke=T.Pos;const FVector Nose=T.Pos+F*(290+R.Go*.12);Crush(Nose-Side*90,Nose+Side*90,45);} // young trees go down before it
	FVector On=Next;FRotator Lean;
	double Level=0,Deep=0;
	FCollisionQueryParams Q(NAME_None,false,C);
	if (Own) Q.AddIgnoredActor(Own);
	auto Hits=[&](FVector P,const FRotator& Way){return C->GetWorld()->OverlapBlockingTestByChannel(P+Way.Quaternion().GetUpVector()*112,Way.Quaternion(),ECC_Pawn,FCollisionShape::MakeBox(FVector(222,90,48)),Q);};
	const bool Stands=Rest(Own,Next,Course,On,Lean);
	const bool Drowns=(Afloat(On,Level,Deep)&&Deep>70)||(AWWStream::Of(C,On)&&AWWStream::Of(C,On)->Depth(On)>70);
	const bool Steep=!Stands||On.Z-T.Pos.Z>45||(R.Go>0?Lean.Pitch>33:Lean.Pitch<-33)||FMath::Abs(Lean.Roll)>31;
	if (!Drowns&&!Steep&&(!Hits(On,Lean)||Hits(T.Pos,FRotator(R.Lean.Pitch,T.Yaw,R.Lean.Roll)))) {T.Pos=On;T.Yaw=FRotator::NormalizeAxis(Course);R.Lean=FMath::RInterpTo(FRotator(R.Lean.Pitch,Course,R.Lean.Roll),Lean,Dt,9.f);return;}
	if (FMath::Abs(R.Go)>350) {C->Jolt(2.2f);C->Sound(C->ForgeSounds,.7f);}
	if (Steep&&!Drowns) Self("truck.steep");
	if (ToastTime<=0&&(Drowns||Steep)) Feedback(Drowns?GX("Bura yük maşını üçün dərindir","The water is too deep for the truck","Burası kamyon için derin"):GX("Bura yük maşını üçün dikdir","This is too steep for the truck","Burası kamyon için dik"));
	R.Go*=-.12f;
}
// Stops the truck stands at while it is driven are written down, and the way between them; back at the first one it knows its round.
void UGenesisSession::LearnWay(FGXTruck& T,float Pace)
{
	if (T.Knows)
	{
		if (FVector::Dist2D(T.Pos,FVector(T.Spot(T.Travel)))<1500) return;
		T.Knows=T.Stands=false;T.Way.Reset();T.Halts.Reset(); // driven off somewhere else
	}
	const FVector4 Here(T.Pos,T.Yaw);
	if (const int32 Stop=FMath::Abs(Pace)<60?TruckStopAt(T.Pos,340):-1;Stop>=0&&(T.Halts.IsEmpty()||T.Halts.Last().Id!=S->Units[Stop].Id))
	{
		const int32 Id=S->Units[Stop].Id;
		if (T.Halts.IsEmpty()) T.Way.Reset();
		T.Way.Add(Here);
		auto& H=T.Halts.AddDefaulted_GetRef();
		H.Id=Id;H.At=T.Way.Num()-1;
		C->Sound(C->UiSelect,.6f);
		if (T.Halts.Num()<2) Feedback(GX("Buradan başlayır. O biri dayanacağa sür","It starts here. Drive to the other stop","Buradan başlıyor. Diğer durağa sür"));
		else if (Id!=T.Halts[0].Id) Feedback(GX("Dayanacaq yazıldı. Növbətiyə və ya birinciyə qayıt","Noted. On to the next one, or back to the first","Durak kaydedildi. Sonrakine ya da ilkine dön"));
		else
		{
			// The end is drawn over to where it began, or it would jump there at every round.
			const FVector4 First=T.Way[0];
			const FVector Off=FVector(First)-T.Pos;const float Twist=FMath::FindDeltaAngleDegrees(T.Yaw,float(First.W));
			const int32 N=T.Way.Num(),Span=FMath::Min(8,N-T.Halts[T.Halts.Num()-2].At-1);
			for (int32 I=1;I<=Span;I++) {auto& P=T.Way[N-1-Span+I];const double Share=double(I)/Span;P=FVector4(FVector(P)+Off*Share,P.W+Twist*Share);}
			T.Knows=T.Stands=true;T.Next=T.Halts.Num()-1;T.Travel=N-1;T.Idle=0;
			Feedback(GX("Yolu öyrəndi. Düş, özü işləsin","It knows the way. Get out and let it work","Yolu öğrendi. İn, kendisi çalışsın"));
		}
		ToastTime=6;
		return;
	}
	if (T.Halts.IsEmpty()||FVector::Dist2D(T.Pos,FVector(T.Way.Last()))<250) return;
	if (T.Way.Num()<4000) {T.Way.Add(Here);return;}
	T.Way.Reset();T.Halts.Reset();
	Feedback(GX("Bu yol çox uzundur, yenidən başla","This way is too long, start again","Bu yol çok uzun, yeniden başla"));
}
void UGenesisSession::RoadTick(float Dt)
{
	if (!bPlaced||Title||bFilm) return;
	if (Rigs.Num()!=S->Trucks.Num()||Rigs.ContainsByPredicate([](const FGXRig& R){return !R.Body.IsValid();})) Garage();
	const FVector Me=C->GetActorLocation();
	if (Driving>=0&&(!Rigs.IsValidIndex(Driving)||FVector::DistSquared2D(S->Trucks[Driving].Pos,Me)>700.*700)) // carried off some other way: fainted, moved by a test
	{
		Driving=-1;bRides=false;
		if (C->GetCharacterMovement()->MovementMode==MOVE_None) C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	}
	if (bRides&&Driving>=0&&!MateDrives(S->Trucks[Driving].Pos)) bRides=false; // they got out, or are gone: the wheel is mine
	const float H=Hour();
	for (int32 I=0;I<Rigs.Num();I++)
	{
		auto& T=S->Trucks[I];auto& R=Rigs[I];
		auto* A=R.Body.Get();
		if (!A) continue;
		const double Off=FVector::Dist2D(T.Pos,Me);
		if (Steers(I))
		{
			Drive(T,R,IsModal()||Frozen()?FVector::ZeroVector:C->GetLastMovementInputVector().GetClampedToMaxSize2D(1),C->bSprint,Dt);
			LearnWay(T,R.Go);
			R.At=T.Pos;R.Lean.Yaw=T.Yaw;
		}
		else if (T.Runs)
		{
			const FVector F=FRotator(0,T.Yaw,0).Vector(),Side(-F.Y,F.X,0);
			auto Before=[&](FVector P,double Far){const FVector Gap=P-T.Pos;return FMath::Abs(Gap.Z)<300&&(Gap|F)>0&&(Gap|F)<Far&&FMath::Abs(Gap|Side)<190;};
			T.Blocked=!T.Stands&&Before(Me,640);
			for (int32 J=0;J<S->Trucks.Num()&&!T.Blocked;J++) T.Blocked=J!=I&&!T.Stands&&!S->Trucks[J].Blocked&&Before(S->Trucks[J].Pos,900);
			const float Was=R.Lean.Yaw;
			R.Go=T.Go;
			FVector To=T.Pos+F*(T.Go*Acc),On;FRotator Lean(R.Lean.Pitch,T.Yaw,R.Lean.Roll);
			if (Off<16000&&T.Go>0&&Rest(A,To,T.Yaw,On,Lean)) To=On;
			R.At=FVector::DistSquared2D(R.At,To)>1500.*1500?To:FMath::VInterpTo(R.At,To,Dt,7.f);
			R.Lean=FMath::RInterpTo(R.Lean,Lean,Dt,7.f);
			if (R.Go>50&&Dt>0) R.Steer=FMath::FInterpTo(R.Steer,FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan(FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(Was,float(R.Lean.Yaw))/Dt)*270/R.Go)),-34.f,34.f),Dt,6.f);
		}
		else if (FGXCoop::Get().Two()&&FVector::DistSquared2D(R.At,T.Pos)<1500.*1500) // the friend drives it: told ten times a second, shown without the steps between
		{
			const FVector Old1=R.At;
			R.At=FMath::VInterpTo(R.At,T.Pos,Dt,8.f);
			R.Lean=FMath::RInterpTo(R.Lean,FRotator(R.Lean.Pitch,T.Yaw,R.Lean.Roll),Dt,8.f);
			R.Go=Dt>0?FMath::FInterpTo(R.Go,float((R.At-Old1)|FRotator(0,T.Yaw,0).Vector())/Dt,Dt,8.f):0;
			FVector On;FRotator Lean;
			if (FMath::Abs(R.Go)>20&&Off<16000&&Rest(A,R.At,T.Yaw,On,Lean)) {R.At.Z=On.Z;R.Lean=FMath::RInterpTo(R.Lean,Lean,Dt,8.f);}
		}
		else {R.Go=0;R.At=T.Pos;}
		// Its engine shakes it a little, and its wheels turn as far as it goes.
		const bool On1=I==Driving||T.Runs||FMath::Abs(R.Go)>30;
		R.Roll=FMath::Fmod(R.Roll+FMath::RadiansToDegrees(R.Go*Dt/38),360.f);
		if (Off<30000)
		{
			const float Shake=On1?FMath::Sin(S->Time*61)*.12f:0;
			A->SetActorLocationAndRotation(R.At,R.Lean+FRotator(Shake,0,Shake*.7f)); // no teleport: it smears what moves (WWResourceNode, the hinge)
			for (int32 N=0;N<R.Wheels.Num();N++) if (auto* W=R.Wheels[N].Get())
				W->SetRelativeRotation(FRotator(0,N<2?R.Steer:0,0).Quaternion()*FRotator(-R.Roll,0,0).Quaternion()*FRotator(0,N%2?180:0,0).Quaternion());
			int32 All=0,Rock=0;
			for (const auto& In:T.Load) {All+=In.Count;static const TSet<FName> Loose={"IronOre","CopperOre","Coal","Stone","Clay","Quartz","Titanium"};if (Loose.Contains(In.Item)) Rock+=In.Count;}
			const bool Bulk=Rock>0&&Rock==All,Shows[5]={!Bulk&&All>0,!Bulk&&All>60,!Bulk&&All>120,Rock>0&&!(Bulk&&All>100),Bulk&&All>100};
			for (int32 N=0;N<R.Cargo.Num();N++) if (auto* M=R.Cargo[N].Get();M&&M->IsVisible()!=Shows[N]) M->SetVisibility(Shows[N]);
			if (auto* L=R.Lamps.Get();L&&L->IsVisible()!=(On1&&(H>18||H<6.4f))) L->SetVisibility(!L->IsVisible());
		}
		if (On1&&Off<7000)
		{
			if (!R.Hum.IsValid())
				if (auto* Wave=Sounds.FindRef("LoopFuelGen").Get())
				{
					if (!Earshot) Earshot=WWReach(EWWReach::Machine);
					R.Hum=UGameplayStatics::SpawnSoundAttached(Wave,A->GetRootComponent(),NAME_None,FVector(150,0,80),EAttachLocation::KeepRelativeOffset,false,.4f,1,0,Earshot,nullptr,true);
				}
			if (auto* Hum=R.Hum.Get())
			{
				// Three gears: the engine climbs in each and drops back at the change.
				const float Pace=FMath::Min(FMath::Abs(R.Go)/1250,.999f)*3,In=FMath::Frac(Pace);
				R.Rev=FMath::FInterpTo(R.Rev,.62f+(FMath::Abs(R.Go)<20?0:.22f+.42f*In+.07f*int32(Pace)),Dt,4.f);
				Hum->SetPitchMultiplier(R.Rev);
				Hum->SetVolumeMultiplier(FMath::Max(.001f,WWFx*((I==Driving?.42f:.6f)+.45f*FMath::Min(1.f,FMath::Abs(R.Go)/700))));
			}
		}
		else if (auto* Hum=R.Hum.Get()) {Hum->FadeOut(.8f,0);R.Hum.Reset();}
		// The marks of its tyres.
		if (Off<7000&&FMath::Abs(R.Go)>30&&FVector::DistSquared2D(R.At,R.Track)>198.*198)
		{
			R.Track=R.At;
			const int32 G=GroundAt(R.At);
			if (TyreMarks.IsEmpty()) for (const TCHAR* On2:{TEXT("Mud"),TEXT("Snow")}) TyreMarks.Add(LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/M_TruckTrack%s.M_TruckTrack%s"),On2,On2),nullptr,LOAD_NoWarn|LOAD_Quiet));
			if (auto* Skin=TyreMarks[G==7].Get();Skin&&G!=6)
				if (auto* D=UGameplayStatics::SpawnDecalAtLocation(C,Skin,FVector(70,100,100),R.At-R.Lean.Vector()*60,(R.Lean.Quaternion()*FRotator(-90,0,0).Quaternion()).Rotator(),150)) {D->SetFadeOut(90,60,false);D->SetFadeScreenSize(.004f);}
		}
		if (I==Driving)
		{
			C->SetActorLocation(A->GetActorTransform().TransformPosition(FVector(-26,bRides?34:-34,84)),false,nullptr,ETeleportType::TeleportPhysics);
			if (C->GetCharacterMovement()->MovementMode!=MOVE_None) C->GetCharacterMovement()->SetMovementMode(MOVE_None);
		}
	}
}
// dev: -gxshow=truck stands by one that is being loaded, =cab sits in it, =rope looks up at a cable way.
void UGenesisSession::RoadShow(const FString& What)
{
#if !UE_BUILD_SHIPPING
	const FVector Here=C->GetActorLocation(),F=FRotator(0,C->GetControlRotation().Yaw,0).Vector(),Side(-F.Y,F.X,0);
	auto Look=[&](FVector P,FVector To){C->SetActorLocation(P+FVector(0,0,100),false,nullptr,ETeleportType::TeleportPhysics);if (C->Controller) C->Controller->SetControlRotation((To-P-FVector(0,0,165)).Rotation());};
	const float Course=F.Rotation().Yaw;
	if (What==TEXT("rope"))
	{
		const int32 N=S->Units.Num();
		AddUnit("CableTower",Land(Here+F*1400),Course);
		for (double Far=20000;Far>=6000;Far-=1000) if (RopeRoom(S->Units[N].Pos,Land(Here+F*(1400+Far)))>60||Far<=6000) {AddUnit("CableTower",Land(Here+F*(1400+Far)),Course);break;}
		ClearAisle(S->Units[N].Pos,S->Units[N+1].Pos);
		AddLink(S->Units[N].Id,S->Units[N+1].Id,"Ropeway");
		S->Links.Last().Travel=1500;
		Look(Land(Here+Side*-700),S->Units[N].Pos+F*700+FVector(0,0,620));
	}
	else
	{
		AddUnit("TruckStop",Land(Here+F*1100+Side*-500),Course+90);
		C->Inventory->Add("Truck",1);
		const auto U=S->Units.Last();
		C->SetActorLocation(U.Pos+FRotator(0,U.Yaw,0).Vector()*700+FVector(0,0,120),false,nullptr,ETeleportType::TeleportPhysics);
		RoadUse(8);
		if (S->Trucks.IsEmpty()) {UE_LOG(LogTemp,Display,TEXT("GENESIS ROAD show: no room for the truck"));return;}
		S->Trucks.Last().Load={{"IronOre",60},{"Plate",80}};
		if (What==TEXT("cab")) RoadUse(9);
		else Look(Land(S->Trucks.Last().Pos-F*620+Side*260),S->Trucks.Last().Pos+FVector(0,0,95));
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS ROAD show %s"),*What);
#endif
}
// dev: part of -gxeratest.
void UGenesisSession::RoadTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const FString& What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS ROAD ok: %s"),*What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS ROAD FAIL: %s"),*What);}};
	const FVector Here=C->GetActorLocation();
	const auto Bag=C->Inventory->GetStacks();const auto Miles=S->Milestones;
	const int32 Units1=S->Units.Num();
	Expect(S->Def("Truck")&&S->Def("TruckStop")&&S->Def("CableTower")&&S->Def("Ropeway")&&Model("Truck")&&Model("TruckStop")&&Model("TruckWheel")&&Model("CableTower")&&Model("CableCabin"),TEXT("the truck and the cable way have their models"));
	// A piece of level ground, on the island if there is one.
	FVector Flat=FVector::ZeroVector,On;FRotator Lean;
	for (int32 I=0;I<400&&Flat.IsZero();I++)
	{
		const FVector P=Land(Origin+FRotator(0,I*37.f,0).Vector()*(2500+I*60));
		bool Good=P.Z>-1000000&&!InWater(P);
		for (int32 K=0;K<6&&Good;K++) Good=Rest(nullptr,P+FVector(GXDock+K*400,0,0),0,On,Lean)&&FMath::Abs(Lean.Pitch)<9&&FMath::Abs(Lean.Roll)<9&&!C->GetWorld()->OverlapBlockingTestByChannel(On+FVector(0,0,150),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeBox(FVector(260,130,80)));
		if (Good) Flat=P;
	}
	Expect(!Flat.IsZero(),TEXT("level ground to drive on"));
	if (!Flat.IsZero())
	{
		AddUnit("TruckStop",Flat,0);
		C->SetActorLocation(Flat+FVector(GXDock,300,150),false,nullptr,ETeleportType::TeleportPhysics);
		C->Inventory->SetStacks({{"Truck",1}});
		Expect(RoadKey()==8,TEXT("E puts the truck down by a stop"));RoadUse(8);
		Expect(S->Trucks.Num()==1&&Rigs.Num()==1&&Rigs[0].Body.IsValid()&&C->Inventory->CountOf("Truck")==0,TEXT("there it stands"));
		Expect(RoadKey()==9,TEXT("E climbs in"));RoadUse(9);
		Expect(Driving==0,TEXT("one sits in it"));
		if (Driving==0)
		{
			auto& T=S->Trucks[0];
			RoadTick(.03f);
			Expect(T.Halts.Num()==1,TEXT("the way begins at the stop"));
			const FVector From=T.Pos;
			for (int32 I=0;I<120;I++) {Drive(T,Rigs[0],FVector(1,0,0),false,1/30.f);LearnWay(T,Rigs[0].Go);}
			const double Far=FVector::Dist2D(From,T.Pos);
			UE_LOG(LogTemp,Display,TEXT("GENESIS ROAD it went %.0f m in 4 s, %.0f km/h, %d points of its way"),Far/100,Rigs[0].Go*.036,T.Way.Num());
			Expect(Far>900&&T.Way.Num()>3,TEXT("it drives and remembers"));
			if (C->Controller) C->Controller->SetControlRotation(FRotator(0,0,0));
			for (int32 I=0;I<400&&FVector::Dist2D(From,T.Pos)>100;I++) {Drive(T,Rigs[0],FVector(-1,0,0),false,1/30.f);LearnWay(T,Rigs[0].Go);}
			Expect(FVector::Dist2D(From,T.Pos)<=110,TEXT("it backs up"));
			C->SetActorLocation(T.Pos+FVector(0,0,90),false,nullptr,ETeleportType::TeleportPhysics);
			Expect(RoadKey()==10,TEXT("E gets out"));RoadUse(10);
			Expect(Driving<0,TEXT("and one is out"));
		}
		Driving=-1;C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		C->Inventory->SetStacks({});
		S->Trucks[0].Load={{"Plate",SlotMost*PackRoom()},{"IronOre",SlotMost},{"Stone",SlotMost}};
		PackTruck(0);
		Expect(S->Trucks.Num()==1&&S->Trucks[0].Load.Num()==3&&Carried()==0,TEXT("with more on it than the pack holds it stays"));
		S->Trucks[0].Load={{"Plate",30}};
		PackTruck(0);
		Expect(S->Trucks.IsEmpty()&&C->Inventory->CountOf("Truck")==1&&C->Inventory->CountOf("Plate")==30,TEXT("it goes back into the pack"));
	}
	// Two towers and the rope between them.
	const FVector P=Land(Origin+FVector(2500,1500,0)),Q=P+FVector(12000,0,3000);
	Expect(RopeAt(P,Q,0,-170).Equals(P+FVector(0,-170,GXRopeHigh),1)&&RopeAt(P,Q,.5,-170).Z<(P.Z+Q.Z)/2+GXRopeHigh-100,TEXT("the rope hangs from tower to tower"));
	while (S->Units.Num()>Units1) {Unit=S->Units.Num()-1;Remove();}
	S->Trucks.Reset();Garage();
	S->Milestones=Miles;C->Inventory->SetStacks(Bag);
	C->SetActorLocation(Here,false,nullptr,ETeleportType::TeleportPhysics);
#endif
}
#undef GX
