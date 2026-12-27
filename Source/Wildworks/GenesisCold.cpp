// Cold: the snow, the high ground and a wet coat of water at night take the warmth out of the player; a fire, a roof, a fur
// coat and a hot meal keep it or give it back. It slows the player down and nothing more: nobody dies of it and nothing is lost.
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "Camera/CameraComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
void WWPuff(AActor* Owner, FVector At, FLinearColor Color, float Size, int32 Count, float Rise);

static constexpr double GXWallHigh=289.4; // as GXEaves
static constexpr float GXColdFloor=34; // what the cold leaves of the health

// What a second in this place does to the warmth of 100. Ground as GroundAt tells it: 6 mountain, 7 snow.
float UGenesisSession::Chill(int32 On,bool Dark,bool Fire,bool Roof,bool Coat) const
{
	if (Fire) return 4;
	float Fall=On==7?(Dark?1.2f:.9f):On==6?(Dark?.5f:.3f):Dark&&Soaked>.3f?.25f:0.f;
	if (Fall<=0) return Roof?1.6f:1;
	if (Roof&&Coat) return .4f; // a hut without a fire is enough for whoever is dressed for it
	return -Fall*(On>=6?1+Soaked:1)*(Roof?.3f:1)*(Coat?.2f:1)*(S->Strong>0?.5f:1);
}
void UGenesisSession::ColdTick(float Dt)
{
	const FVector Me=C->GetActorLocation();
	const int32 On=GroundAt(Me);
	const FRotator View=C->GetControlRotation();
	if (!FGXCoop::Get().Two()||Action>0||!View.Equals(IdleView,.01f)||FVector::DistSquared(Me,IdleAt)>25) {IdleFor=0;IdleAt=Me;IdleView=View;}
	else IdleFor+=Dt;
	S->bRests=IdleFor>300;
	if ((ColdLook-=Dt)<=0)
	{
		ColdLook=.5f;bByFire=bByLamp=bHearth=bCampNear=false;
		double Near=270.*270;
		for (const auto& U:S->Units)
		{
			bByLamp|=U.Live&&(U.Kind=="Campfire"||U.Kind=="Lamp"||U.Kind=="Kiln"||UGenesisSave::Lights(U.Kind))&&FVector::DistSquared(U.Pos,Me)<1400.*1400;
			bByFire|=U.Live&&(U.Kind=="Campfire"||U.Kind=="Kiln"||U.Kind=="Smelter"||U.Kind=="CoalGen"||U.Kind=="Bio"||(U.Kind=="Burner"&&U.Busy))&&FVector::DistSquared(U.Pos,Me)<480.*480;
			bCampNear|=U.Live&&U.Kind=="Campfire"&&FVector::DistSquared(U.Pos,Me)<700.*700;
			if (const double Far=FVector::DistSquared2D(U.Pos,Me);U.Live&&U.Kind=="Campfire"&&Far<Near&&FMath::Abs(U.Pos.Z-Me.Z)<200) {Near=Far;bHearth=true;HearthAt=U.Pos;}
		}
	}
	Soaked=C->bSwim?1.f:Wet>.3f&&!Covered?FMath::Min(1.f,Soaked+Dt*Wet/90):FMath::Max(0.f,Soaked-Dt/(bByFire?25/(1+Warming):150));
	if (Body&&FMath::Abs(Soaked-SoakShown)>.02f) {SoakShown=Soaked;Body->SetScalarParameterValueOnMaterials("Wet",Soaked);} // cloth and skin are darker wet, and shine
	const bool Coat=C->Inventory->CountOf("Coat")>0;
	float Turn=Chill(On,Night(),bByFire,Covered,Coat);
	if (Turn<0) Turn*=S->Need();
	else if (bByFire) Turn*=1+Warming;
	if (bHearth&&S->Warmth<70&&!S->Held.IsNone()&&!S->Seen.Contains("Hands"))
	{
		S->Seen.AddUnique("Hands");
		Feedback(GX("Əlin boş olsa, odun başında daha tez isinərsən","With empty hands you warm up faster at the fire","Elin boş olursa ateşin başında daha çabuk ısınırsın"));
	}
	const float Was=S->Warmth;
	S->Warmth=FMath::Clamp(Was+Dt*Turn,0.f,100.f);
	if (S->Warmth<=0&&C->Health>GXColdFloor) {C->Heal=0;C->Hurt(FMath::Min(.6f*Dt,C->Health-GXColdFloor));}
	const float Old=Numb;
	Numb=FMath::FInterpTo(Numb,FMath::Clamp((24-S->Warmth)/24,0.f,1.f),Dt,.9f);
	if (int32(Old*8)!=int32(Numb*8)) C->ApplySpeed(); // stiff legs run slower
	if (Turn<0)
	{
		if (Was>=62&&S->Warmth<62) {Feedback(Coat?GX("Soyuq kürkün altına da keçir. Od yandır","The cold gets through the coat too. Light a fire","Soğuk kürkten de geçiyor. Ateş yak"):GX("Üşüyürsən. Səni od, dam, isti yemək və ya kürk isidir","You are getting cold. A fire, a roof, a hot meal or a fur coat keeps you warm","Üşüyorsun. Ateş, çatı, sıcak yemek ya da kürk ısıtır"));ToastTime=6;}
		if (Was>=24&&S->Warmth<24) {C->Cry(false);Feedback(GX("Əllərin donur: alət ləng işləyir, qaçmaq çətinləşir","Your hands are freezing: tools work slowly and running is hard","Ellerin donuyor: alet yavaş, koşmak zor"));ToastTime=6;}
	}
	// The breath can be seen in the cold, quicker after a run.
	if (Cold>.35f&&!C->bSwim&&(BreathIn-=Dt*(1+1.2f*FMath::Clamp(float(C->GetVelocity().Size2D())/C->SprintSpeed,0.f,1.f)))<=0)
	{
		BreathIn=FMath::FRandRange(2.8f,3.6f);
		const FRotator Look=C->GetControlRotation();
		WWPuff(C,C->Camera->GetComponentLocation()+Look.Vector()*48-FVector(0,0,17)+C->GetVelocity()*.12f,FLinearColor(.86f,.91f,.96f,.2f),.15f,3,0); // small and thin: at full strength it was a grey sheet over half the picture, at .11 nobody saw it
	}
}
// Beside the bed slept in last, or any bed that still stands, else at the camp: for whoever has not saved yet, and after the friends have left.
FVector UGenesisSession::WakeAt(FVector Camp)
{
	const FGXUnit* Bed=S->Units.FindByPredicate([&](const FGXUnit& U){return U.Id==S->HomeBed&&U.Kind=="Bed";});
	if (!Bed) Bed=S->Units.FindByPredicate([](const FGXUnit& U){return U.Kind=="Bed";});
	if (!Bed) return Camp;
	const float High=C->GetSimpleCollisionHalfHeight();
	for (int32 I=0;I<8;I++) // the first side of it with room to stand
	{
		const FVector Foot=Bed->Pos+FRotator(0,Bed->Yaw+90+45*I,0).Vector()*(I%4==0?105:140);
		FHitResult Hit;
		FCollisionQueryParams Q(NAME_None,false,C);
		if (!C->GetWorld()->LineTraceSingleByChannel(Hit,Foot+FVector(0,0,110),Foot-FVector(0,0,120),ECC_Pawn,Q)) continue;
		const FVector At=Hit.ImpactPoint+FVector(0,0,High+3);
		if (!C->GetWorld()->OverlapBlockingTestByChannel(At,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,High-2),Q)) return At;
	}
	return Camp;
}

// Why a machine stands still, in a few words; empty when it does not.
FString UGenesisSession::Why(const FGXUnit& U) const
{
	const auto* D=S->Def(U.Kind);
	if (U.Held) return GX("GENESIS: Bunu mən dayandırmışam. Filtr qoy, yaxud havanın {back} olmasını gözlə.","GENESIS: I stopped this one. Fit a filter, or wait until the air is back to {back}.","GENESIS: Bunu ben durdurdum. Filtre tak ya da havanın {back} olmasını bekle.").Replace(TEXT("{back}"),*FString::FromInt(int32(UGenesisSave::ReinBack)));
	if (UGenesisSave::Store(U.Kind)) return S->Full(U,NAME_None)?GX("Doludur: boşalt və ya birini də qur","It is full: empty it or build another","Dolu: boşalt ya da bir tane daha kur"):FString();
	if (!D||U.Busy||D->Power==0||((UGenesisSave::Relay(U.Kind)||UGenesisSave::Valve(U.Kind))&&U.Live)||UGenesisSave::Store(U.Kind)||UGenesisSave::Grid(U.Kind)||U.Kind=="Lamp"||U.Kind=="Windmill"||U.Kind=="Solar") return FString();
	if (U.Tripped) return FString(); // the panel has its own line for the fuse
	auto Lacks=[&](const TArray<FName>& Any){FString R;for (FName K:Any) R+=(R.IsEmpty()?TEXT(""):TEXT(", "))+Name(K);return GX("Çatmır: ","Missing: ","Eksik: ")+R;};
	auto Has1=[&](FName K){return WWStacks::Count(U.Input,K)>0;};
	if (D->Power>0)
	{
		if (U.Live) return GX("Dayanıb: heç kim enerji istəmir","Idle: nothing asks for power","Boşta: kimse enerji istemiyor");
		TArray<FName> Out;
		if (U.Kind=="CoalGen") {if (!Has1("Coal")) Out.Add("Coal");if (!Has1("Water")) Out.Add("Water");}
		else if (U.Kind=="Burner") return GX("Yanacaq yoxdur: odun, budaq, yarpaq və ya kömür","No fuel: wood, branches, leaves or coal","Yakıt yok: odun, dal, yaprak ya da kömür");
		else Out.Add(U.Kind=="FuelGen"?FName("Fuel"):U.Kind=="Bio"?FName("Biomass"):FName("Water"));
		return Out.IsEmpty()?FString():Lacks(Out);
	}
	if (!U.Live)
		return !S->Wires(U.Id)?GX("Elektrikə qoşulmayıb: naqil çək","Not on the grid: run a wire to it","Elektriğe bağlı değil: kablo çek")
			:U.Supply<=0&&S->Grids.IsValidIndex(U.Circuit)&&!S->Grids[U.Circuit].Makers?GX("Elektrik yoxdur: naqil heç bir generatora çatmır","No power: the wire leads to no generator","Elektrik yok: kablo hiçbir jeneratöre ulaşmıyor")
			:U.Supply<=0?GX("Elektrik yoxdur: generator işləmir","No power: no generator is running","Elektrik yok: jeneratör çalışmıyor")
			:FString::Printf(TEXT("%s   %.0f / %.0f kW"),*GX("Elektrik çatmır","Not enough power","Elektrik yetmiyor"),U.Supply,U.Demand);
	int32 Made=0;
	for (const auto& T:U.Output) Made+=T.Count;
	if (Made>=16) if (const auto* L=S->Links.FindByPredicate([&](const FGXLink& X){return X.From==U.Id&&X.Kind!="Wire";}))
		if (const int32* At=S->Index.Find(L->To);At&&S->Units.IsValidIndex(*At)) return S->Full(S->Units[*At],U.Output[0].Item)?Name(S->Units[*At].Kind)+GX(" doludur, ona görə dayanıb"," is full, so it waits"," dolu, o yüzden bekliyor"):GX("Çıxan yol yavaşdır: daha sürətlisini çək","What leads away is too slow: lay a faster one","Çıkan hat yavaş: daha hızlısını çek");
	if (Made>=16) return GX("Çıxışı doludur: lent və ya boru qoş, ya da götür","Its output is full: add a belt or a pipe, or take it","Çıkışı dolu: bant ya da boru bağla, ya da al");
	if (const auto* R=S->Recipe(U))
	{
		TArray<FName> Out;
		for (const auto& F:R->Feed) if (WWStacks::Count(U.Input,F.Item)<F.Count) Out.Add(F.Item);
		if (!Out.IsEmpty()) return Lacks(Out);
	}
	return FString();
}
// dev: -gxshow=hearth stands cold and with empty hands before a fire, =footing looks up at a hut on the nearest slope (with -wwshot).
void UGenesisSession::ColdShow(const FString& What)
{
#if !UE_BUILD_SHIPPING
	const FVector Here=C->GetActorLocation(),F=FRotator(0,C->GetControlRotation().Yaw,0).Vector();
	auto Look=[&](FVector P,FVector To){C->SetActorLocation(P+FVector(0,0,100),false,nullptr,ETeleportType::TeleportPhysics);if (C->Controller) C->Controller->SetControlRotation((To-P-FVector(0,0,165)).Rotation());};
	if (What==TEXT("hearth"))
	{
		const FVector At=Land(Here+F*190);
		AddUnit("Campfire",At,0);
		S->Units.Last().Input={{"Wood",4}};
		S->Warmth=40;S->Held=NAME_None;
		Look(Land(Here),At+FVector(0,0,70));
	}
	else for (int32 I=0;I<400;I++)
	{
		const FVector At=Land(Here+FRotator(0,137.5f*I,0).Vector()*(300+90.*I));
		double Top=At.Z,Low=At.Z;
		for (int X:{-1,1}) for (int Y:{-1,1}) {const double Z=Land(At+FVector(X*125,Y*125,0)).Z;Top=FMath::Max(Top,Z);Low=FMath::Min(Low,Z);}
		if (At.Z<-1000000||Top-Low<110||Top-Low>200) continue;
		ClearWood(At,600);
		const FVector Pos(At.X,At.Y,Top+20);
		AddUnit("Base",Pos,0);
		const int32 Id=S->Units.Last().Id;
		for (int32 N=0;N<4;N++) AddUnit(N?FName("Wall"):FName("Window"),Pos+FRotator(0,90.f*N,0).Vector()*150,90.f*N,Id);
		AddUnit("RoofPeak",Pos+FVector(0,0,GXWallHigh),0,Id);
		FVector Down=FVector::ZeroVector; // the way the ground falls
		for (int32 N=0;N<8;N++) {const FVector Way=FRotator(0,45.f*N,0).Vector();Down+=Way*(At.Z-Land(At+Way*300).Z);}
		Look(Land(At+Down.GetSafeNormal2D()*820+FVector(-Down.Y,Down.X,0).GetSafeNormal2D()*340),Pos+FVector(0,0,40));
		UE_LOG(LogTemp,Display,TEXT("GENESIS footing: a hut at %s, %.0f cm of fall under it"),*Pos.ToCompactString(),Top-Low);
		break;
	}
#endif
}
void UGenesisSession::ColdTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS COLD ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS COLD FAIL: %s"),What);}};
	const float Strong=S->Strong,WasWet=Soaked;S->Strong=0;Soaked=0;
	Expect(Chill(0,false,false,false,false)>0&&Chill(-1,true,false,false,false)>0,TEXT("the low ground is never cold when dry, not even at night"));
	Expect(100/-Chill(7,false,false,false,false)>90&&100/-Chill(7,false,false,false,false)<140,TEXT("two minutes on the snow in thin clothes"));
	Expect(100/-Chill(7,false,false,false,true)>480,TEXT("eight in a fur coat"));
	Expect(Chill(7,true,true,false,false)>1&&Chill(7,true,false,true,true)>0,TEXT("a fire warms anywhere, a hut whoever wears a coat"));
	Soaked=1;Expect(Chill(3,true,false,false,false)<0&&Chill(3,false,false,false,false)>0,TEXT("wet clothes are cold at night, not by day"));
	Soaked=WasWet;S->Strong=Strong;
	FGXUnit U;U.Kind="Smelter";U.Id=-5;
	Expect(!Why(U).IsEmpty(),TEXT("a smelter with no wire says so"));
	{
		const auto Pack=C->Inventory->GetStacks();
		C->Inventory->SetStacks({});Expect(GivesE(U)==-1&&!TakesE(U).IsEmpty(),TEXT("with nothing to take or to give, E still opens the smelter"));
		C->Inventory->Add(S->Recipe(U)->Feed[0].Item,2);Expect(GivesE(U)==1,TEXT("with ore in the pack, E loads"));
		C->Inventory->SetStacks(Pack);
	}
	U.Live=true;Expect(Why(U).Contains(Name(S->Recipe(U)->Feed[0].Item)),TEXT("one without ore names the ore"));
	U.Output.Add({"Ingot",16});Expect(GivesE(U)==0,TEXT("with ingots ready, E takes"));Expect(!Why(U).Contains(Name(S->Recipe(U)->Feed[0].Item)),TEXT("a full one asks for a belt"));
#endif
}
#undef GX
