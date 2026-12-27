// What there is to do for its own sake, and after the end: the counter behind the old firs and the deer of one morning, a young tree beside the first stump, the
// new aerial at the reed huts; then Sevda's job (the count opens the forest capsule) and the three nights without a break that open the reactor.
// S->Milestones: Job (she has called), Census, Capsule, NightAsk, Reactor, Aerial. AfterStory: this world's GENESIS was woken when the two drawings had
// already to be earned; the worlds from before keep them (UGenesisSave::Kept).
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "GenesisPaint.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/DecalComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWAfter
{
	enum : int32 {Counter=30,Tally,Plant,Card}; // what E means, after the numbers of GenesisOldCamp.cpp
	constexpr float Watch=150;                  // seconds one stands there
	constexpr double Meadow=8600;               // from the slit to where they graze
	constexpr int32 Nights=3;
	constexpr float Grow=3*4320;                // seconds until the young tree has its size
	const FVector Hand(-14,30,112);             // the counter on its board, in the measure of the lookout: it looks to +X
	static int32 Night(float Time) {return FMath::FloorToInt32((Time/180+8-18)/24);} // which night, from six in the evening
	static float Into(float Time) {return Time/180+8-18-24*Night(Time);}              // and how many hours into it
}
static UStaticMesh* GXAfterMesh(const TCHAR* What) {return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),What,What,What),nullptr,LOAD_NoWarn|LOAD_Quiet);}

void UGenesisSession::LayAfter()
{
	const auto* Isle=AWWIsland::Of(C);
	bLookout=false;HandCount.Reset();AerialCard.Reset();Sapling.Reset();
	if (!Isle) return;
	auto Site=[&](FName Kind){const int32 N=Isle->PlaceKind.IndexOfByKey(Kind);return N==INDEX_NONE?FVector(1e9):Land(Isle->PlaceAt[N]);};
	const FLinearColor Wood(.15f,.105f,.065f),Iron(.09f,.095f,.1f);
	auto Set=[&](FVector At,FRotator Turn,FVector Size,FLinearColor Tint,bool bSolid)
	{
		auto* A=Spawn("Cube",At,Turn.Yaw,bSolid);
		A->SetActorRotation(Turn);A->SetActorScale3D(Size);
		A->GetStaticMeshComponent()->SetCastShadow(true);
		Color(A->GetStaticMeshComponent(),Tint);
		A->Tags.Add("GenesisThing");
		return A;
	};
	if (const FVector Ring=Site("FirRing");Ring.X<1e8)
	{
		// At the edge of the old firs, over the open terrace north of them.
		const FVector Ahead(0,-1,0),Side(1,0,0);
		for (double Out=1400;Out<4200&&!bLookout;Out+=200) for (double Off:{0.,400.,-400.,800.,-800.})
		{
			const FVector P=Land(Ring+Ahead*Out+Side*Off);
			if (!ClearSpot(P,120,300)) continue;
			LookoutAt=FTransform(Ahead.Rotation(),P);bLookout=true;
			break;
		}
		if (bLookout)
		{
			const FRotator Face=LookoutAt.Rotator();
			auto On=[&](FVector At){return LookoutAt.TransformPosition(At);};
			if (auto* Whole=GXAfterMesh(TEXT("Lookout"))) {auto* A=Set(On(FVector::ZeroVector),Face,FVector(1),Wood,true);A->GetStaticMeshComponent()->SetStaticMesh(Whole);A->GetStaticMeshComponent()->EmptyOverrideMaterials();}
			else
			{
				for (double Y:{-96.,96.}) Set(On(FVector(6,Y,100)),Face,FVector(.1,.1,2.2),Wood,true);
				for (int32 I=0;I<5;I++) Set(On(FVector(0,(I%2?2.5:-2.5),12+23*I)),Face+FRotator(0,0,I%2?.6f:-.5f),FVector(.026,2.06,.215),Wood*(.85f+.1f*(I%3)),true);
				Set(On(FVector(0,0,187)),Face,FVector(.026,2.06,.3),Wood,true); // between them the slit, as high as the eyes
				Set(On(FVector(-14,0,106)),Face,FVector(.26,1.8,.03),Wood*.9f,true);
			}
			auto* A=Set(On(WWAfter::Hand),Face,FVector(.06,.08,.08),Iron,false);
			if (auto* Mesh=GXAfterMesh(TEXT("HandCounter"))) {A->GetStaticMeshComponent()->SetStaticMesh(Mesh);A->GetStaticMeshComponent()->EmptyOverrideMaterials();A->SetActorScale3D(FVector(1));A->SetActorLocation(On(WWAfter::Hand-FVector(0,0,4)));}
			HandCount=A;
		}
		UE_LOG(LogTemp,Display,TEXT("GENESIS lookout %s"),bLookout?*LookoutAt.GetLocation().ToCompactString():TEXT("has no place"));
	}
	if (const FVector Huts=Site("ReedHuts");Huts.X<1e8)
	{
		// The new aerial somebody has put up, and the card with the day on its foot.
		for (double Out=420;Out<1500&&!AerialCard.IsValid();Out+=90) for (int32 I=0;I<8;I++)
		{
			const FVector P=Land(Huts+FRotator(0,45*I+20,0).Vector()*Out);
			if (!ClearSpot(P,60,200)) continue;
			if (auto* Whole=GXAfterMesh(TEXT("Aerial"))) {auto* A=Set(P,FRotator::ZeroRotator,FVector(1),Iron,true);A->GetStaticMeshComponent()->SetStaticMesh(Whole);A->GetStaticMeshComponent()->EmptyOverrideMaterials();}
			else
			{
				Set(P+FVector(0,0,270),FRotator::ZeroRotator,FVector(.06,.06,5.6),Iron*2.6f,true);
				for (int32 J=0;J<5;J++) Set(P+FVector(0,0,540-26*J),FRotator(0,30,0),FVector(.014,.95-.12*J,.014),Iron*4,false);
				Set(P+FVector(0,0,95),FRotator::ZeroRotator,FVector(.2,.28,.36),FLinearColor(.32f,.33f,.3f),true);
			}
			AerialCard=Set(P+FVector(11,0,98),FRotator::ZeroRotator,FVector(.004,.15,.1),FLinearColor(.72f,.7f,.62f),false);
			break;
		}
	}
	LayDrag();
	if (!S->SaplingAt.IsZero()) RaiseSapling();
}
// The way somebody dragged a lifeboat up from the water, long since dry: one line from the shore to the back of the huts, and the feet of two beside it.
void UGenesisSession::LayDrag()
{
	DragFrom=DragTo=FVector::ZeroVector;
	const auto* Isle=AWWIsland::Of(C);
	const int32 N=Isle?Isle->PlaceKind.IndexOfByKey(FName("ReedHuts")):INDEX_NONE;
	auto* Skin=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/Found/M_BoatDrag.M_BoatDrag"),nullptr,LOAD_NoWarn|LOAD_Quiet);
	if (N==INDEX_NONE||!Skin) return;
	// The boards of island_build.py run from the huts straight to the pool, at 46 degrees; the boat came up nine metres beside them.
	const FVector Down=FRotator(0,46.2,0).Vector(),Back=Isle->PlaceAt[N]+FVector(-Down.Y,Down.X,0)*900-Down*100;
	double Out=2400;
	while (Out<17000&&!InWater(Land(Back+Down*Out))) Out+=200;
	if (Out>=17000) {UE_LOG(LogTemp,Display,TEXT("GENESIS drag mark: no way to the water"));return;}
	DragFrom=Back+Down*Out;DragTo=Back;
	for (double Off=0;Off<Out;Off+=200)
	{
		const FVector P=Land(Back+Down*Off),Q=Land(Back+Down*(Off+100)),R=Land(Back+Down*(Off-100));
		if (P.Z<-1000000||FMath::Abs(Q.Z-R.Z)>120) continue;
		const FQuat Lean=(R-Q).Rotation().Quaternion();
		if (auto* D=UGameplayStatics::SpawnDecalAtLocation(C,Skin,FVector(60,100,100),P,(Lean*FRotator(-90,0,0).Quaternion()).Rotator())) D->SetFadeScreenSize(.002f);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS drag mark: %d m from the huts to the water, to %s"),FMath::RoundToInt32(Out/100),*DragFrom.ToCompactString());
}
void UGenesisSession::RaiseSapling()
{
	auto* A=Spawn("Cube",S->SaplingAt,37,false);
	auto* Mesh=GXAfterMesh(TEXT("SpruceYoungA"));
	if (!Mesh) Mesh=GXAfterMesh(TEXT("FirYoungA"));
	if (Mesh) A->GetStaticMeshComponent()->SetStaticMesh(Mesh);
	A->GetStaticMeshComponent()->SetCastShadow(true);
	A->Tags.Add("GenesisThing");
	Sapling=A;
}

// ---- E
FVector UGenesisSession::FirstStump() const {return !S->FirstCut.IsZero()?S->FirstCut:S->Cut.Num()?S->Cut[0]:FVector::ZeroVector;}
AWWAnimal* UGenesisSession::Aimed() const // the deer under the crosshair that has not been counted this morning
{
	const FVector Eye=C->Camera->GetComponentLocation(),Look=C->GetControlRotation().Vector();
	AWWAnimal* Best=nullptr;double Most=.9982;
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);
	for (const auto& Weak:Beasts)
	{
		auto* A=Weak.Get();
		if (!A||A->bDead||(A->Kind!=EWWAnimal::Doe&&A->Kind!=EWWAnimal::Stag)||Tallied.Contains(Weak)) continue;
		const FVector P=A->GetActorLocation()+FVector(0,0,A->Middle());
		const double On=(P-Eye).GetSafeNormal()|Look;
		if (On<Most||FVector::DistSquared(P,Eye)>16000.*16000) continue;
		FHitResult Hit;
		if (C->GetWorld()->LineTraceSingleByChannel(Hit,Eye+Look*60,P,ECC_Visibility,Q)&&Hit.GetActor()!=A&&FVector::DistSquared(Hit.ImpactPoint,P)>250.*250) continue; // a trunk or a hill is before it
		Most=On;Best=A;
	}
	return Best;
}
int32 UGenesisSession::AfterKey() const
{
	const FVector Me=C->GetActorLocation(),Eye=C->Camera->GetComponentLocation(),Look=C->GetControlRotation().Vector();
	if (CensusFor>0&&Aimed()) return WWAfter::Tally;
	auto Seen1=[&](const TWeakObjectPtr<AStaticMeshActor>& A,double Reach){return A.IsValid()&&FVector::DistSquared(A->GetActorLocation(),Eye)<Reach*Reach&&((A->GetActorLocation()-Eye).GetSafeNormal()|Look)>.93;};
	if (bLookout&&Seen1(HandCount,220)) return WWAfter::Counter;
	if (!S->Milestones.Contains("Aerial")&&Seen1(AerialCard,260)) return WWAfter::Card;
	if (S->SaplingAt.IsZero()&&WWStacks::Count(S->Made,"Greenhouse")>0)
		if (const FVector Stump=FirstStump();!Stump.IsZero()&&FVector::DistSquared(Stump,Me)<260.*260) return WWAfter::Plant;
	return 0;
}
FString UGenesisSession::AfterSays(int32 What) const
{
	switch (What)
	{
		case WWAfter::Counter: return CensusFor>0?GX("    /    Saymağı bitir","    /    Finish counting","    /    Saymayı bitir"):Hour()<4.5f||Hour()>=11?GX("    /    Sayğac. Marallar səhər çıxır, 05:00 ilə 11:00 arası","    /    A hand counter. The deer come out between 05:00 and 11:00","    /    Sayaç. Geyikler sabah çıkar, 05:00 ile 11:00 arası")
			:GX("    /    Sayğacı götür, maralları say","    /    Take the counter and count the deer","    /    Sayacı al, geyikleri say");
		case WWAfter::Tally: return GX("    /    Say","    /    Count it","    /    Say");
		case WWAfter::Plant: return GX("    /    Kəsdiyin ilk ağacın yerinə ting ək   (1 su, 2 biokütlə)","    /    Plant a young tree by the first one you felled   (1 water, 2 biomass)","    /    Kestiğin ilk ağacın yerine fidan dik   (1 su, 2 biyokütle)");
		case WWAfter::Card: return GX("    /    Antenanın kağızına bax","    /    Look at the card on the aerial","    /    Antenin kâğıdına bak");
		default: return FString();
	}
}
void UGenesisSession::AfterUse(int32 What)
{
	auto& M=S->Milestones;
	switch (What)
	{
		case WWAfter::Counter:
			C->Sound(C->UiMove,.6f);
			if (CensusFor>0) {CensusEnd();return;}
			if (Hour()<4.5f||Hour()>=11) return;
			CensusFor=WWAfter::Watch;Tallied.Reset();TallyFawn=0;bLonely=false;
			Graze();
			return;
		case WWAfter::Tally:
			if (auto* A=Aimed())
			{
				Tallied.Add(A);if (A->Mother.IsValid()) TallyFawn++;
				C->Sound(C->UiSelect,.6f);
				if (Tallied.Num()==2) Air(TEXT("scene.census_two"));
			}
			return;
		case WWAfter::Plant:
			if (C->Inventory->CountOf("Water")<1||C->Inventory->CountOf("Biomass")<2) {SelfLacks(C->Inventory->CountOf("Water")<1?FName("Water"):FName("Biomass"));Feedback(GX("1 su və 2 biokütlə lazımdır","It takes 1 water and 2 biomass","1 su ve 2 biyokütle gerekir"));C->Sound(C->PickSounds,.3f);return;}
			for (int32 I=0;I<8&&S->SaplingAt.IsZero();I++)
				if (const FVector P=Land(FirstStump()+FRotator(0,(C->GetActorLocation()-FirstStump()).Rotation().Yaw+45*((I+1)/2)*(I%2?1:-1),0).Vector()*105);P.Z>-1000000&&!InWater(P)&&FMath::Abs(P.Z-FirstStump().Z)<90) S->SaplingAt=P-FVector(0,0,2);
			if (S->SaplingAt.IsZero()) return;
			C->Inventory->Add("Water",-1);C->Inventory->Add("Biomass",-2);
			S->SaplingTime=S->Time;M.AddUnique("Planted");
			RaiseSapling();C->Sound(C->PickSounds,.9f);
			Save();
			return;
		case WWAfter::Card:
			M.AddUnique("Aerial");C->Sound(C->PickSounds,.35f);
			Feedback(GX("Antenanın qurulduğu gün yazılıb: biz uçmazdan yeddi gün əvvəl","The day it was put up is written on it: seven days before we flew","Antenin kurulduğu gün yazılı: biz uçmadan yedi gün önce"));ToastTime=8;
			Air(S->Notes.Contains("mechanic")?TEXT("scene.aerial"):TEXT("scene.aerial_early"));
			Save();
			return;
		default: return;
	}
}

// ---- the count
// The deer of this morning, far out on the terrace. Bad air brings fewer of them, very bad air none.
void UGenesisSession::Graze()
{
	const int32 Day=FMath::FloorToInt32((S->Time/180+8)/24);
	if (Grazed==Day) return;
	Grazed=Day;
	const int32 Many=S->Air<45?0:1+FMath::FloorToInt32((S->Air-45)/14);
	FRandomStream R(9071+Day*31);
	AWWAnimal* Dam=nullptr;
	for (int32 I=0,Try=0;I<Many&&Try<40;Try++)
	{
		const FVector P=Land(LookoutAt.TransformPosition(FVector(WWAfter::Meadow+R.FRandRange(-900.f,1600.f),R.FRandRange(-2600.f,2600.f),0)));
		if (P.Z<-1000000||InWater(P)) continue;
		auto* A=Breed(I==2?EWWAnimal::Stag:EWWAnimal::Doe,P,R.FRandRange(0.f,360.f));
		if (I==0) Dam=A;
		I++;
	}
	if (Dam&&Many>1) if (const FVector P=Land(Dam->GetActorLocation()+FVector(150,120,0));P.Z>-1000000) Breed(EWWAnimal::Doe,P,R.FRandRange(0.f,360.f),Dam);
}
void UGenesisSession::CensusEnd()
{
	CensusFor=0;
	const int32 All=Tallied.Num();
	S->Counted=All;S->CountDay=FMath::FloorToInt32((S->Time/180+8)/24);
	auto& M=S->Milestones;
	M.AddUnique("Census");
	FString Out=GX("Müşahidə jurnalı.   Maral: ","Observation log.   Deer: ","Gözlem defteri.   Geyik: ")+FString::FromInt(All);
	if (TallyFawn) Out+=GX("   Bala: ","   Fawns: ","   Yavru: ")+FString::FromInt(TallyFawn);
	if (M.Contains("Job")&&!M.Contains("Capsule"))
	{
		if (All==0||TallyFawn>0) Air(All==0?TEXT("scene.census_zero"):TEXT("scene.census_fawn"),true);
		if (S->Kept("Seed")) Out+=GX("      Yeni resept: ","      New recipe: ","      Yeni tarif: ")+Name("Seed");
		M.Add("Capsule");Sort();
		C->Sound(C->UiSelect,1.f);
	}
	Feedback(Out);ToastTime=8;
	Tallied.Reset();
	Save();
}

// ---- every frame
void UGenesisSession::AfterTick(float Dt)
{
	if (!FGXSignal::Old()) return;
	if (!AWWIsland::Of(C)||Title>0||bFilm) return;
	auto& M=S->Milestones;
	auto Is=[&](const TCHAR* K){return M.Contains(FName(K));};
	if (CensusFor>0)
	{
		CensusFor=FMath::Max(0.f,CensusFor-Dt);
		if (!bLonely&&CensusFor<WWAfter::Watch*.62f&&Tallied.IsEmpty()&&Voice<=0) {bLonely=true;Air(TEXT("scene.census_none"));}
		if (CensusFor<=0||FVector::DistSquared2D(C->GetActorLocation(),LookoutAt.GetLocation())>1600.*1600) CensusEnd();
	}
	if (auto* A=Sapling.Get()) if (const float Size=FMath::Lerp(.24f,.95f,FMath::Clamp((S->Time-S->SaplingTime)/WWAfter::Grow,0.f,1.f));FMath::Abs(A->GetActorScale3D().X-Size)>.003f) A->SetActorScale3D(FVector(Size));
	if (!DragTo.IsZero()&&!S->Milestones.Contains("Drag")&&!Frozen()&&!IsModal()&&OffDrag(C->GetActorLocation())<260)
	{
		S->Milestones.Add("Drag");
		Feedback(GX("Qayıq bura sürüklənib. Yanında iki nəfərin ayaq izi","A boat was dragged up here. The feet of two people beside it","Buraya bir kayık sürüklenmiş. Yanında iki kişinin ayak izi"));ToastTime=8;
	}
	if (NoSave&&!bAfterTest) return;
	// The morning after the end Sevda calls.
	if (EndSeen()&&!Is(TEXT("Job")))
	{
		auto Morning=[](float T){return FMath::FloorToInt32((T/180+2)/24);};
		if (S->JobAt<=0) S->JobAt=FMath::Max(1.f,S->Time);
		else if (Morning(S->Time)>Morning(S->JobAt)&&Hour()<13&&Voice<=0&&ToastTime<=0&&!IsModal()) {M.Add("Job");S->Seen.AddUnique("FirRing");Air(TEXT("scene.job"),true);Save();}
	}
	if (!Is(TEXT("Capsule"))||!S->Kept("Fusion")) return;
	const int32 Now1=WWAfter::Night(S->Time);const float In=WWAfter::Into(S->Time);
	if (!Is(TEXT("NightAsk")))
	{
		if (In<3&&Voice<=0&&!IsModal()) {M.Add("NightAsk");Air(TEXT("scene.night"),true);Save();}
		return;
	}
	if (In<11.5f)
	{
		if (S->NightOn!=Now1) {S->NightOn=Now1;S->NightBad=In>3.2f;} // one that was begun late is not a whole one
		if (!S->NightBad&&(NightLook-=Dt)<=0)
		{
			NightLook=1;
			// The core hangs on a pole by the observatory: one that carries current is enough.
			bool bLit=false;
			if (Station.IsValid()) for (const auto& U:S->Units)
				if (U.Kind=="Pole"&&S->Grids.IsValidIndex(U.Circuit)&&FVector::Dist2D(U.Pos,Station->GetActorLocation())<2000&&!S->Grids[U.Circuit].Tripped&&S->Grids[U.Circuit].Supply>0) {bLit=true;break;}
			if (!bLit) {S->NightBad=true;Feedback(GX("Nüvənin şəbəkəsi söndü. Bu gecə sayılmır","The core's grid went down. This night does not count","Çekirdeğin şebekesi söndü. Bu gece sayılmaz"));ToastTime=7;}
		}
		return;
	}
	if (S->NightOn!=Now1) return;
	S->NightOn=-1;
	if (S->NightBad) return;
	S->Nights++;
	FString Out=FString::Printf(TEXT("%s   %d / %d"),*GX("Gecə fasiləsiz keçdi.","A night without a break.","Gece kesintisiz geçti."),S->Nights,WWAfter::Nights);
	if (S->Nights>=WWAfter::Nights) {Out+=GX("      Yeni resept: ","      New recipe: ","      Yeni tarif: ")+Name("Fusion");M.Add("Reactor");Sort();}
	Feedback(Out);ToastTime=8;C->Sound(C->UiSelect,.8f);
	Save();
}
FString UGenesisSession::AfterGoal() const
{
	if (!FGXSignal::Old()) return FString();
	auto Is=[&](const TCHAR* K){return S->Milestones.Contains(FName(K));};
	if (!Is(TEXT("Job"))) return FString();
	if (!Is(TEXT("Capsule"))) return GX("Sevda: qoca küknarların yanındakı sayğacla səhər marallarını say","Sevda: count the deer of a morning with the counter by the old firs","Sevda: yaşlı köknarların yanındaki sayaçla sabah geyiklerini say");
	if (Is(TEXT("NightAsk"))&&S->Kept("Fusion")) return FString::Printf(TEXT("%s   %d / %d"),*GX("GENESIS: nüvənin şəbəkəsi üç gecə sönməsin","GENESIS: keep the core's grid up for three nights","GENESIS: çekirdeğin şebekesi üç gece sönmesin"),S->Nights,WWAfter::Nights);
	return FString();
}
void UGenesisSession::DrawAfter(AWWHUD& H,float W)
{
	if (CensusFor<=0) return;
	using namespace GXC;
	FGXPaint P(H,W,H.Canvas->ClipY/1080.f);
	const FString Said=FString::Printf(TEXT("%s %d      %d:%02d"),*GX("Bu səhər","This morning","Bu sabah"),Tallied.Num(),int32(CensusFor)/60,int32(CensusFor)%60);
	const float Wide=FMath::Max(140.f,P.Long(Said,18)+40);
	P.Box(W/2-Wide/2,72,Wide,100,Panel); // under the compass
	P.Write(FString::Printf(TEXT("%03d"),200+Tallied.Num()),W/2,106,48,Text,TEXT("SemiBold"),1); // it still stands where she left it
	P.Write(Said,W/2,150,18,Smoky,nullptr,1);
}
// dev: part of -gxeratest on the island.
void UGenesisSession::AfterTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS AFTER ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS AFTER FAIL: %s"),What);}};
	const TArray<FName> Miles=S->Milestones,Seen2=S->Seen;const float Time1=S->Time,Air1=S->Air;const int32 Era1=S->Era;
	const TArray<FWWStack> Made1=S->Made;
	auto& M=S->Milestones;
	auto Clock=[&](float Hour1){S->Time=180*(FMath::CeilToFloat((S->Time/180+8)/24)*24+Hour1-8);}; // that hour of the next day
	Expect(bLookout&&HandCount.IsValid(),TEXT("the lookout stands by the old firs"));
	Expect(AerialCard.IsValid(),TEXT("the new aerial stands by the huts"));
	Expect(!DragTo.IsZero(),TEXT("a line runs from the water to the huts"));
	bAfterTest=true;
	M={"Genesis","AfterStory","End1"};S->Era=UGenesisSave::LastEra;S->JobAt=0;S->Nights=0;S->NightOn=-1;
	Expect(S->Kept("Seed")&&S->Kept("Fusion")&&Order(1).Item!="Seed",TEXT("capsule and reactor are not known yet"));
	Hush();ToastTime=0;AfterTick(.1f);Clock(8);ToastTime=0;AfterTick(.1f);
	Expect(M.Contains("Job")&&!AfterGoal().IsEmpty(),TEXT("Sevda calls the next morning"));Hush();
	if (bLookout)
	{
		S->Air=100;Grazed=-1;
		const int32 Had=Beasts.Num();
		AfterUse(WWAfter::Counter);Expect(CensusFor>0&&Beasts.Num()>=Had+3,TEXT("clean air brings a herd"));
		int32 Deer=0;for (const auto& B:Beasts) if (B.IsValid()&&B->Kind==EWWAnimal::Doe&&Deer<2) {Tallied.Add(B);Deer++;}
		AfterUse(WWAfter::Counter);Expect(CensusFor<=0&&S->Counted==Deer&&M.Contains("Capsule")&&!S->Kept("Seed")&&S->Kept("Fusion"),TEXT("the count opens the capsule, not the reactor"));
		while (Beasts.Num()>Had) {if (Beasts.Last().IsValid()) Beasts.Last()->Destroy();Beasts.Pop();}
	}
	else M.Add("Capsule");
	Hush();Clock(18.1f);AfterTick(.1f);Expect(M.Contains("NightAsk"),TEXT("GENESIS asks for the night"));Hush();
	for (int32 I=0;I<3;I++)
	{
		// The clock alone: what is judged is that three good nights open it and one bad night only costs itself.
		S->NightOn=WWAfter::Night(S->Time);S->NightBad=I==1;Clock(6);AfterTick(.1f);
		if (I<2) Clock(18.1f);
	}
	Expect(S->Nights==2&&!M.Contains("Reactor"),TEXT("a bad night is lost alone"));
	Clock(18.1f);S->NightOn=WWAfter::Night(S->Time);S->NightBad=false;Clock(6);AfterTick(.1f);
	Expect(S->Nights==3&&M.Contains("Reactor")&&!S->Kept("Fusion"),TEXT("the third opens the reactor"));
	M={"Genesis"};Expect(!S->Kept("Seed")&&!S->Kept("Fusion"),TEXT("an older world keeps both"));
	S->Milestones=Miles;S->Seen=Seen2;S->Time=Time1;S->Air=Air1;S->Era=Era1;S->Made=Made1;bAfterTest=false;S->JobAt=0;S->Nights=0;S->NightOn=-1;S->Counted=0;S->CountDay=-1;Grazed=-1;Hush();Sort();
#endif
}
#undef GX
