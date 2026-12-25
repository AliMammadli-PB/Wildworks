// A factory at work: its window (P: what is made and used a minute, power, side goals, orders, the radio messages), the
// sound of the nearest machines, the smoke over their chimneys, and a big test factory to measure the frame rate with.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "GenesisPaint.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "UObject/UnrealType.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count); // WWCharacter.cpp

// ---- the window
void UGenesisSession::Tally()
{
	if (++PastClock<5) return;
	PastClock=0;
	FlowPast.Add(MoveTemp(S->Flow));
	S->Flow.Reset();
	if (FlowPast.Num()>12) FlowPast.RemoveAt(0);
}
// Where the window's parts stand; drawing and clicking both read it here. While the things made fit into one column, the right side has
// room for the goals and the messages beside each other. With two columns they stand one under the other and closer together.
namespace
{
	constexpr float GXLedgerW=1660,GXLedgerH=960;
	constexpr int32 GXLedgerRows=18;
	struct FGXLedgerPlan
	{
		float L,T,Mid,Wide,TaleX,TaleTop,TaleRow,Foot; // Foot: the goals end above it
		bool bRoomy;
		FGXLedgerPlan(float W,const TArray<TMap<FName,FIntPoint>>& Past)
		{
			TSet<FName> Made;
			for (const auto& Slice:Past) for (const auto& Two:Slice) Made.Add(Two.Key);
			bRoomy=Made.Num()<=GXLedgerRows;
			L=(W-GXLedgerW)/2;T=(1080-GXLedgerH)/2;
			Mid=L+(bRoomy?480:875);Wide=bRoomy?560:755;
			TaleX=bRoomy?Mid+590:Mid;TaleTop=T+(bRoomy?82:566);TaleRow=bRoomy?42:29;
			Foot=T+(bRoomy?GXLedgerH-40:520);
		}
		FBox2D Gift(int32 Way) const
		{
			const FVector2D At(Mid+(bRoomy?0:Way*(Wide+10)/2),T+70+(bRoomy?Way*56:0));
			return FBox2D(At,At+FVector2D(bRoomy?Wide:(Wide-10)/2,46));
		}
		FBox2D Tale(int32 I,int32 First) const // First: how many stand in the first column
		{
			const float Each=((bRoomy?560:Wide)-10)/2;
			const FVector2D At(TaleX+(Each+10)*(I/First),TaleTop+TaleRow*(I%First));
			return FBox2D(At,At+FVector2D(Each,TaleRow-3));
		}
	};
}
void UGenesisSession::DrawLedger(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	auto Box=[&](float X,float Y,float A,float B,FLinearColor Tint){H.DrawRect(Tint,X*K,Y*K,A*K,B*K);};
	FGXPaint P(H,W,K);
	// The sizes were set for the older letters: 1 is a line of 14 points, and Y its upper edge.
	auto Say=[&](const FString& V,double X,double Y,const FLinearColor& Tint,float Size){P.Write(V,X,Y+Size*11.5,Size*20.5f,Tint);};
	auto Head=[&](const FString& V,double X,double Y){P.Write(V,X,Y+11,24,Text,TEXT("SemiBold"));};
	const FGXLedgerPlan At0(W,FlowPast);
	const float L=At0.L,T=At0.T,Mid=At0.Mid,Right=Mid+At0.Wide,TaleEnd=At0.TaleX+(At0.bRoomy?560:At0.Wide);
	Box(0,0,W,1080,Hex(0x061015,.4f));
	Box(L,T,GXLedgerW,GXLedgerH,Hex(0x0B1114,.955f));
	P.Write(GX("Zavod","Factory","Fabrika"),L+30,T+44,44,Text,TEXT("Bold"));
	// All the grids together, and how many machines have something to do.
	float Supply=0,Demand=0,Firm=0;int32 Busy=0,All=0;
	TSet<int32> Seen;
	for (int32 I:S->Machines)
	{
		const auto& U=S->Units[I];
		if (S->Def(U.Kind)->Seconds>0&&!UGenesisSave::Relay(U.Kind)) {All++;Busy+=U.Busy;}
		bool Old=false;Seen.Add(U.Circuit,&Old);
		if (Old) continue;
		const auto& G=S->Grids[U.Circuit];Supply+=G.Supply;Demand+=G.Demand;Firm+=G.Firm;
	}
	// Beside the name where two columns leave the room, else in the table's foot.
	const FString Facts[][2]={{GX("İşləyən maşın","Machines working","Çalışan makine"),FString::Printf(TEXT("%d / %d"),Busy,All)},{GX("Sərfiyyat","Power used","Tüketim"),FString::Printf(TEXT("%.0f / %.0f kW"),Demand,Supply)},{GX("Küləksiz","Without wind","Rüzgârsız"),FString::Printf(TEXT("%.0f kW"),Firm)}};
	for (int32 I=0;I<3;I++)
	{
		const FLinearColor Tint=I==1&&Demand>Supply?Red:Text;
		if (At0.bRoomy) {const float Its=T+GXLedgerH-146+30*I;P.Write(Facts[I][0],L+36,Its,18,Smoky);P.Write(Facts[I][1],L+424,Its,18,Tint,nullptr,2);}
		else P.Write(Facts[I][1],L+220+215*I,T+56,20,Tint,TEXT("SemiBold")),P.Write(Facts[I][0],L+220+215*I,T+30,16,Smoky);
	}
	P.Box(L+30,T+78,At0.bRoomy?400:815,1,Dim);
	// ---- made and used a minute
	const float Minutes=FMath::Max(1,FlowPast.Num())/12.f;
	TMap<FName,FIntPoint> Sum;
	for (const auto& Slice:FlowPast) for (const auto& Two:Slice) Sum.FindOrAdd(Two.Key,FIntPoint(0,0))+=Two.Value;
	for (int32 Side=0;Side<(At0.bRoomy?1:2);Side++)
	{
		const float X=L+30+415*Side;
		Say(GX("Dəqiqədə","A minute","Dakikada"),X+6,T+90,Copper,.84f);
		Say(GX("hazır","made","yapılan"),X+196,T+90,Muted,.84f);
		Say(GX("sərf","used","harcanan"),X+266,T+90,Muted,.84f);
		Say(GX("qalır","left","kalan"),X+344,T+90,Muted,.84f);
	}
	int32 Row=0;
	for (int32 I=0;I<S->Catalog->Entries.Num()&&Row<2*GXLedgerRows;I++)
	{
		const FName Item=S->Catalog->Entries[I].Item;
		const auto* N=Sum.Find(Item);
		if (!N) continue;
		const float X=L+30+415*(Row/GXLedgerRows),Y=T+118+(At0.bRoomy?37:43)*(Row%GXLedgerRows);
		const float Made=N->X/Minutes,Used=N->Y/Minutes,Left=Made-Used;
		const float High=At0.bRoomy?34:40;
		Box(X,Y,400,High,Hair);
		Icon(H,Item,X+22,Y+High/2,32,K);
		P.Squeeze(Name(Item),X+48,Y+High/2,18,144,Text);
		Say(FString::Printf(TEXT("%.0f"),Made),X+202,Y+High/2-10.6f,Text,.92f);
		Say(FString::Printf(TEXT("%.0f"),Used),X+272,Y+High/2-10.6f,Text,.92f);
		Say(FString::Printf(TEXT("%+.0f"),Left),X+344,Y+High/2-10.6f,Left<-.5f?Red:Left>.5f?Green:Muted,.92f);
		Row++;
	}
	if (!Row) for (const FString& Line1:P.Lines(GX("Hələ heç bir maşın işləmir. Mədən, sandıq və generatordan başla","No machine is at work yet. Begin with a miner, a chest and a turbine","Henüz çalışan makine yok. Maden, sandık ve türbinle başla"),18,388)) P.Write(Line1,L+36,T+142+26*Row++,18,Smoky);
	// How many minutes each era took, and how long this one has lasted.
	FString Took;
	for (int32 E=0;E<=UGenesisSave::LastEra&&E<=S->Era;E++)
	{
		const float From=S->EraAt[E],To=S->EraAt[E+1]>0?S->EraAt[E+1]:S->Time;
		if ((E&&From<=0)||(E<S->Era&&S->EraAt[E+1]<=0)) continue; // not written down at the time
		Took+=FString::Printf(TEXT("      %d:  %.0f"),E+1,(To-From)/60);
	}
	if (!Took.IsEmpty()&&!At0.bRoomy) P.Squeeze(GX("Dövrlər, dəqiqə","Eras, minutes","Çağlar, dakika")+Took,L+230,T+GXLedgerH-25,17,610,Smoky);
	else if (!Took.IsEmpty()) P.Squeeze(GX("Dövrlər, dəqiqə","Eras, minutes","Çağlar, dakika")+Took,At0.TaleX,T+GXLedgerH-25,17,560,Smoky);
	// ---- side goals, or the orders once the road has ended
	Box(Mid-20,T+24,1,GXLedgerH-48,Dim);
	float Y=T+34;
	if (const int32 Gift=S->OpenGift();Gift>=0)
	{
		Head(GX("Dövrün hədiyyəsi: birini seç","A gift of the age: choose one","Çağın hediyesi: birini seç"),Mid,Y);
		for (int32 Way=0;Way<2;Way++)
		{
			const auto& Line1=GiftText(Gift,Way);
			const FBox2D Row1=At0.Gift(Way);
			float MX=0,MY=0;
			const auto* PC=Cast<APlayerController>(C->GetController());
			const bool bOver=PC&&WWMouse(PC,MX,MY)&&Row1.IsInside(FVector2D(MX/K,MY/K));
			P.Box(Row1,bOver?Copper:Glow);if (!bOver) P.Box(Row1.Min.X,Row1.Min.Y,4,Row1.GetSize().Y,Copper);
			P.Squeeze(Tr(Line1[0],Line1[1],Line1[2]),Row1.Min.X+18,Row1.GetCenter().Y,20,Row1.GetSize().X-32,bOver?OnEmber:Text);
		}
		Y=At0.Gift(1).Max.Y+(At0.bRoomy?30:20);
	}
	if (S->Milestones.Contains("Genesis"))
	{
		Say(FString::Printf(TEXT("%s      %s   +%.0f %%"),*GX("Sifarişlər","Orders","Siparişler"),*GX("Maşınlar","Machines","Makineler"),100*(S->Boost()-1)),Mid,Y,Copper,.96f);
		Y+=36;
		for (int32 I=0;I<3;I++)
		{
			const FGXGoal Open=Order(I);const int32 Have=FMath::Min(Filled(I),Open.Count);
			Box(Mid,Y,At0.Wide,40,Hair);Box(Mid,Y+37,At0.Wide*Have/Open.Count,3,Copper);
			Icon(H,Open.Item,Mid+24,Y+19,34,K);
			P.Write(Name(Open.Item),Mid+52,Y+19,19,Text);P.Write(FString::Printf(TEXT("%d / %d"),Have,Open.Count),Right-14,Y+19,19,Text,nullptr,2);
			Y+=45;
		}
	}
	else
	{
		Head(GX("Əlavə məqsədlər","Side goals","Yan hedefler"),Mid,Y);
		P.Squeeze(FString::Printf(TEXT("%s     %s %d / %d"),*GX("hərəsi çantaya +25 yer","each: pack holds 25 more","her biri çantaya +25 yer"),*GX("Çanta","Pack","Çanta"),Carried(),PackRoom()),Right,Y+12,18,At0.Wide-190,Smoky,nullptr,2);
		Y+=36;
	}
	for (int32 Pass=0;Pass<2;Pass++) for (const auto& Side:SideGoals()) // what is still open first
	{
		if (Side.Era>S->Age()||S->Kept(Side.Goal.Item)||Y+36>At0.Foot||(Reached(Side.Goal)>=Side.Goal.Count)!=(Pass==1)) continue;
		const auto& G=Side.Goal;const int32 Have=Reached(G);const bool Done=Have>=G.Count;
		if (Done&&S->Milestones.Contains("Genesis")) continue;
		const float High=At0.bRoomy?46:36,In=Y+High/2;
		if (At0.bRoomy) Box(Mid,Y,At0.Wide,High-3,Hair);
		Icon(H,G.Item,Mid+22,In-1,At0.bRoomy?34:30,K);
		const float Its=P.Write(Done?GX("Hazır","Done","Tamam"):FString::Printf(TEXT("%d / %d"),Have,G.Count),Right-14,In-1,18,Done?Green:Text,nullptr,2);
		const float Room=At0.Wide-50-14-Its-12;
		const FString Goal1=Tr(G.Az,G.En,G.Turk);
		const auto Two=P.Lines(Goal1,16,Room);
		if (!At0.bRoomy||P.Long(Goal1,18)<=Room) P.Squeeze(Goal1,Mid+50,In-1,18,Room,Done?Smoky:Text);
		else for (int32 N=0;N<Two.Num()&&N<2;N++) P.Write(Two[N],Mid+50,In-1+(Two.Num()>1?19*N-9.5:0),16,Done?Smoky:Text);
		Y+=High;
	}
	// ---- the messages heard so far
	Head(GX("Radio və qeydlər","Radio and notes","Radyo ve notlar"),At0.TaleX,At0.TaleTop-48);
	P.Squeeze(GX("klik yenidən səsləndirir","a click plays one again","tık yeniden çalar"),TaleEnd,At0.TaleTop-36,18,340,Smoky,nullptr,2);
	for (int32 I=0;I+1<TaleList().Num();I++) // in two columns: the radio, the notes
	{
		const FBox2D B=At0.Tale(I,RadioTales);
		const bool Known=Told(I),On=Known&&Voice>0&&Speech==TaleOf(I);
		P.Box(B,On?Glow:Hair);
		const double In=B.GetCenter().Y;
		if (I<RadioTales) P.Write(FString::FromInt(I+1),B.Min.X+30,In,18,Known?Copper:Smoky,TEXT("SemiBold"),2);
		else P.Box(B.Min.X+18,In-3,6,6,Known?Copper:Dim);
		const auto& Tale=TaleList()[TaleOf(I)];
		if (Known) P.Squeeze(Tr(Tale.Name[1],Tale.Name[0],Tale.Name[2]),B.Min.X+44,In,18,B.GetSize().X-54,Text);
		else P.Box(B.Min.X+44,In-1,28,2,Dim); // not heard yet
	}
	{
		const float At=At0.TaleTop+At0.TaleRow*RadioTales+(At0.bRoomy?50:28),X=At0.TaleX;
		const float Its=P.Write(GX("Vadinin havası","The valley's air","Vadinin havası"),X,At,20,Text,TEXT("SemiBold"));
		P.Write(FString::Printf(TEXT("%.0f / 100"),S->Air),X+Its+14,At,20,S->Air<35?Red:Text,TEXT("SemiBold"));
		const float Rate=P.Write(FString::Printf(TEXT("%+.1f / %s"),S->AirRate,*GX("dəq","min","dk")),TaleEnd,At,18,S->AirRate<0?Red:Green,nullptr,2);
		if (S->AirRate<0) P.Squeeze(GX("Filtr tüstünü saxlayır","A filter holds the smoke back","Filtre dumanı tutar"),TaleEnd-Rate-16,At,17,TaleEnd-X-Rate-Its-130,Smoky,nullptr,2);
		P.Box(X,At+20,TaleEnd-X,6,Dim);P.Box(X,At+20,(TaleEnd-X)*S->Air/100,6,S->Air<35?Red:Copper);
	}
	float KX=L+30;KX+=P.Cap(WWKeyName(WWKey("Ledger")),KX,T+GXLedgerH-25,false,28)+8;KX+=P.Cap(TEXT("Esc"),KX,T+GXLedgerH-25,false,28)+10;P.Write(GX("Bağla","Close","Kapat"),KX,T+GXLedgerH-25,18,Smoky);
}
void UGenesisSession::LedgerClick(float X,float Y,float W)
{
	const FGXLedgerPlan At0(W,FlowPast);
	const FVector2D P(X,Y);
	if (X<At0.L||X>At0.L+GXLedgerW||Y<At0.T||Y>At0.T+GXLedgerH) {Command(22);return;}
	if (S->OpenGift()>=0) for (int32 Way=0;Way<2;Way++) if (At0.Gift(Way).IsInside(P)) {TakeGift(Way);return;}
	for (int32 I=0;I+1<TaleList().Num();I++) if (At0.Tale(I,RadioTales).IsInside(P)) {Speak(I);return;}
}

// ---- what a machine sounds like, and how far its chimney is from its foot
struct FGXTrade{FName Kind,Sound;float Loud;FVector Flue;float Puff;}; // Puff 0: no smoke
static const FGXTrade* GXTrade(FName Kind)
{
	static const FGXTrade List[]={
		{"Miner","LoopMiner",.55f,FVector::ZeroVector,0},{"Smelter","LoopSmelter",.6f,FVector(0,0,190),1.1f},{"Press","LoopPress",.6f,FVector::ZeroVector,0},
		{"Assembler","LoopAssembler",.45f,FVector::ZeroVector,0},{"Pump","LoopPump",.45f,FVector::ZeroVector,0},{"OilRig","LoopOilRig",.55f,FVector::ZeroVector,0},
		{"Refinery","LoopRefinery",.5f,FVector(-58,-46,722),1.2f},{"CoalGen","LoopCoalGen",.7f,FVector(-34,-8,220),1.7f},{"Bio","LoopCoalGen",.4f,FVector(-10,0,203),1.1f},
		{"FuelGen","LoopFuelGen",.6f,FVector(14,0,176),1.2f},{"Windmill","LoopWindmill",.4f,FVector(0,0,700),0},{"Server","LoopServer",.45f,FVector::ZeroVector,0},
		{"Booster","LoopPump",.4f,FVector::ZeroVector,0},{"Greenhouse","LoopPump",.18f,FVector::ZeroVector,0},{"Synth","LoopAssembler",.5f,FVector::ZeroVector,0},{"Forester","LoopAssembler",.4f,FVector::ZeroVector,0},{"Fusion","LoopServer",.7f,FVector::ZeroVector,0}};
	for (const auto& T:List) if (T.Kind==Kind) return &T;
	return nullptr;
}
static float GXPitch(int64 Key) {return .94f+.12f*(GetTypeHash(Key)%97)/96.f;} // no two of a kind in step
static bool GXStarts() // has the big generator a voice of its own: five and a half seconds of starting, a loop, four seconds of running down?
{
	static const bool Has=!WWLoadSounds(TEXT("gen_start"),1).IsEmpty()&&!WWLoadSounds(TEXT("gen_stop"),1).IsEmpty();
	return Has;
}
void UGenesisSession::RunGen(const FGXUnit& U,FGXVisual& V,float Dt)
{
	const float Clock=C->GetWorld()->GetTimeSeconds();
	const double Off=FVector::DistSquared(U.Pos,C->Camera->GetComponentLocation());
	if (U.Live&&U.Busy) V.Newest=Clock;
	const bool Runs=Clock-V.Newest<1.5f,bDiesel=U.Kind=="FuelGen"; // what is asked of it comes and goes; it does not stop for a moment without
	V.Fresh+=Dt;
	if (Runs!=(V.Ride>0))
	{
		V.Ride=Runs;V.Fresh=0;
		if (Clock<15&&Runs) {V.Fresh=99;V.Pace=1;} // it was running when he came
		else if (bDiesel&&GXStarts()&&Off<9000.*9000) WWSay(C,WWLoadSounds(Runs?TEXT("gen_start"):TEXT("gen_stop"),1)[0],U.Pos+FVector(0,0,150),EWWReach::Machine,.6f,GXPitch(U.Id));
	}
	const bool Turning=Runs&&(!bDiesel||V.Fresh>1.6f); // first the starter
	V.Pace=FMath::FInterpConstantTo(V.Pace,Turning?1.f:0.f,Dt,bDiesel?(Turning?.3f:.25f):Turning?.16f:.1f); // a turbine takes its time
	if (Off>9000.*9000||V.Lumps.Num()<5) return;
	auto Dark=[](TWeakObjectPtr<UStaticMeshComponent>& M,float Out) // custom primitive data 1, as UpdateVisuals gives it to the whole machine
	{
		if (!M.IsValid()) return;
		const auto& Now=M->GetCustomPrimitiveData().Data;
		if (!Now.IsValidIndex(1)||FMath::Abs(Now[1]-Out)>.01f) M->SetCustomPrimitiveDataFloat(1,Out);
	};
	Dark(V.Lumps[2],U.Live?0:1);
	const float Blink=FMath::Frac(Clock*.8f+U.Id*.37f);
	Dark(V.Lumps[4],Runs?1-FMath::SmoothStep(0.f,.08f,Blink)*(1-FMath::SmoothStep(.3f,.45f,Blink)):1);
	const float Speed=FMath::SmoothStep(0.f,1.f,V.Pace);
	Dark(V.Lumps[3],bDiesel?(Turning?0:1):1-Speed); // a fire, or the plasma, comes and goes slowly
	if (V.Lumps[1].IsValid()) // the gas holds the lid of its stack open, and it trembles on it
		V.Lumps[1]->SetRelativeRotation(FQuat(FVector::YAxisVector,FMath::DegreesToRadians(Speed*(56+1.6f*FMath::Sin(Clock*23+U.Id)+1.1f*FMath::Sin(Clock*37)))));
	if (Speed<=0) return;
	for (auto* Fan:{&V.Turns,&V.Lumps[0]}) if (Fan->IsValid()) (*Fan)->AddLocalRotation(FQuat(FVector::ZAxisVector,Dt*Speed*8.4f));
	if (V.Wheel.IsValid()) V.Wheel->AddLocalRotation(FQuat(FVector::XAxisVector,Dt*Speed*(bDiesel?11.f:9.f)));
}
void UGenesisSession::Hum(float Dt)
{
	if (!bPlaced||(HumClock+=Dt)<.5f) return;
	HumClock=0;
	if (!HandLight)
	{
		// The hands alone get a breath of light of their own: in the shade of the trees they were black against the ground.
		HandLight=NewObject<UPointLightComponent>(C);
		HandLight->SetMobility(EComponentMobility::Movable);
		HandLight->SetupAttachment(C->Camera);
		// Behind and above the eyes, so that the sleeves and the fingers get the same. At arm's length it was four times the sun
		// (which is 7 lux here) and burned gloves and sleeves out to white.
		HandLight->SetRelativeLocation(FVector(-30,0,35));
		HandLight->SetIntensityUnits(ELightUnits::Candelas);
		HandLight->SetAttenuationRadius(260);
		HandLight->SetSourceRadius(18);
		HandLight->SetCastShadows(false);
		HandLight->SetLightingChannels(false,true,false);
		if (auto* Mega=FindFProperty<FBoolProperty>(HandLight->GetClass(),TEXT("bAllowMegaLights"))) Mega->SetPropertyValue_InContainer(HandLight.Get(),false); // the hands' own light stays as it was (Shades)
		HandLight->RegisterComponent();
		TArray<UPrimitiveComponent*> Near={C->ToolMesh.Get()};
		for (auto& Part:ViewParts) Near.Add(Part.Get());
		for (auto& Glove:Fingers) Near.Add(Glove.Get());
		if (Body)
		{
			Near.Add(Body.Get());
			for (const auto& Child:Body->GetAttachChildren()) Near.Add(Cast<UPrimitiveComponent>(Child.Get()));
		}
		for (auto* P:Near) if (P) P->SetLightingChannels(true,true,false);
	}
	const float Clock=Hour(),Day=FMath::Clamp(Clock-5.5f,0.f,1.f)*FMath::Clamp(19.5f-Clock,0.f,1.f);
	static const float Asked=[]{float V=-1;FParse::Value(FCommandLine::Get(),TEXT("gxhandlight="),V);return V;}(); // dev: 0 turns it off
	HandLight->SetIntensity(Asked>=0?Asked:FMath::Lerp(.3f,.5f,Day)); // about half a lux at the hands

	Smoke();
	// The nearest machines at work, and the three nearest belts that carry something, each with a voice of its own.
	struct FHeard{double Far;int64 Key;FName Sound;float Loud;FVector At;};
	TArray<FHeard> List,Belts,Drills;
	const FVector Ear=C->Camera->GetComponentLocation();
	constexpr double Reach=2600.*2600;
	// A belt is empty for a moment between two things and a press waits for the next plate: the sound goes on for a while, and
	// one already heard gives way only to another clearly nearer. Without this they broke off and began again twice a second.
	const float Clock1=C->GetWorld()->GetTimeSeconds();
	auto Goes=[&](int64 Key,bool Now){if (Now) {LastRan.Add(Key,Clock1);return true;} const float* T=LastRan.Find(Key);return T&&Clock1-*T<4;};
	auto Rank=[&](int64 Key,double Far){return VoiceOf.Contains(Key)?Far*.6:Far;};
	static const bool bBlows=!WWLoadSounds(TEXT("press_hit"),3).IsEmpty();
	for (int32 I:S->Machines)
	{
		const auto& U=S->Units[I];
		const bool bOwn=U.Big&&U.Kind=="FuelGen"&&GXStarts()&&Sounds.Contains("LoopGenBig")&&Bodies.IsValidIndex(I); // its loop comes in where its start ends, and goes as its stop begins
		const auto* T=GXTrade(U.Kind)&&(bOwn?Bodies[I].Ride>0&&Bodies[I].Fresh>5:Goes(U.Id,U.Live&&U.Busy))?GXTrade(U.Kind):nullptr;
		if (const double D=FVector::DistSquared(U.Pos,Ear);T&&D<Reach)
		{
			if (U.Big&&U.Kind=="Press"&&bBlows) {List.Add({Rank(U.Id,D),U.Id,"LoopPump",.3f,U.Pos+FVector(0,0,300)});continue;} // its oil pump; its blows come with its ram (RunWorks)
			if (!U.Big||U.Kind!="Miner"||!Sounds.Contains("LoopDrill")) {List.Add({Rank(U.Id,D),U.Id,bOwn?FName("LoopGenBig"):T->Sound,T->Loud,U.Pos+FVector(0,0,T->Flue.Z>400?T->Flue.Z:U.Big?150:100)});continue;}
			// The big miner is heard twice: its auger in the rock, and the crusher that the stones fall into. No more than three of them.
			const FRotator Face(0,U.Yaw,0);
			Drills.Add({Rank(U.Id,D),U.Id,"LoopDrill",.75f,U.Pos+Face.RotateVector(FVector(-20,0,40))});
			Drills.Add({Rank(U.Id,D)+1,int64(U.Id)|(int64(1)<<62),"LoopCrusher",.6f,U.Pos+Face.RotateVector(FVector(103,0,110))});
		}
	}
	for (int32 I=0;I<Lines.Num()&&I<S->Links.Num();I++)
	{
		const auto& Link1=S->Links[I];
		const int64 Key=(int64(Link1.From)<<32)|int64(Link1.To);
		if (!UGenesisSave::IsBelt(Link1.Kind)||!Goes(Key,!Link1.Load.IsEmpty()&&UGenesisSave::Moves(Link1)&&S->Units[Link1.A].Live)) continue;
		double Best=1200.*1200;FVector At;bool Close=false;
		for (int32 J=0;J<Lines[I].Path.Num();J+=4) if (const double D=FVector::DistSquared(Lines[I].Path[J],Ear);D<Best) {Best=D;At=Lines[I].Path[J];Close=true;}
		if (Close) Belts.Add({Rank(Key,Best),Key,"LoopBelt",.42f,At});
	}
	for (int32 I=0;I<Lines.Num()&&I<S->Links.Num();I++)
		if (const auto& Way=S->Links[I];UGenesisSave::Flies(Way.Kind)&&Lines[I].Part.IsValid())
		{
			const int64 Key=(int64(Way.From)<<32)|int64(Way.To);
			const FVector At=Lines[I].Part->GetActorLocation();
			if (const double D=FVector::DistSquared(At,Ear);D<Reach&&Way.Travel>0&&S->Units[Way.A].Live&&S->Units[Way.B].Live) List.Add({Rank(Key,D),Key,Way.Kind=="Air"?FName("LoopDrone"):FName("LoopWindmill"),Way.Kind=="Air"?.55f:.4f,At});
		}
	auto Nearer=[](const FHeard& A,const FHeard& B){return A.Far<B.Far;};
	List.Sort(Nearer);Belts.Sort(Nearer);Drills.Sort(Nearer);
	Drills.SetNum(FMath::Min(Drills.Num(),6));
	List.SetNum(FMath::Min(List.Num(),13-Drills.Num()));List.Append(Drills);Belts.SetNum(FMath::Min(Belts.Num(),3));
	List.Append(Belts);
	if (!Earshot) Earshot=WWReach(EWWReach::Machine);
	for (int32 I=0;I<Voices.Num();I++)
	{
		if (!VoiceOf[I]) continue;
		const auto* Still=List.FindByPredicate([&](const FHeard& Heard){return Heard.Key==VoiceOf[I];});
		if (Still&&Voices[I]->Sound==Sounds.FindRef(Still->Sound)) {if (Still->Sound=="LoopBelt"||Still->Sound=="LoopDrone") Voices[I]->SetWorldLocation(Still->At);continue;}
		Voices[I]->FadeOut(.7f,0);VoiceOf[I]=0;
	}
	for (const auto& V:Voices) V->SetVolumeMultiplier(FMath::Max(.001f,WWFx));
	for (const auto& Heard:List)
	{
		auto* Wave=Sounds.FindRef(Heard.Sound).Get();
		if (!Wave||VoiceOf.Contains(Heard.Key)) continue;
		int32 Free=INDEX_NONE;
		for (int32 I=0;I<Voices.Num();I++) if (!VoiceOf[I]&&!Voices[I]->IsPlaying()) {Free=I;break;}
		if (Free==INDEX_NONE)
		{
			if (Voices.Num()>=22) continue;
			auto* New=NewObject<UAudioComponent>(C);
			New->bAutoActivate=false;New->SetUsingAbsoluteLocation(true);
			New->AttenuationSettings=Earshot;
			New->SetupAttachment(C->GetRootComponent());
			New->RegisterComponent();
			Free=Voices.Add(New);VoiceOf.Add(0);
		}
		auto* Say=Voices[Free].Get();
		VoiceOf[Free]=Heard.Key;
		Say->SetSound(Wave);
		Say->SetWorldLocation(Heard.At);
		Say->SetPitchMultiplier(GXPitch(Heard.Key));
		Say->FadeIn(.6f,Heard.Loud,Wave->GetDuration()<100?FMath::FRandRange(0.f,Wave->GetDuration()*.9f):0.f);
	}
	if (UE_LOG_ACTIVE(LogTemp,VeryVerbose)) // dev: what is heard now
	{
		FString Now;
		for (int32 I=0;I<Voices.Num();I++) if (Voices[I]->IsPlaying()) Now+=FString::Printf(TEXT(" %s@%.0fm%s"),*GetNameSafe(Voices[I]->Sound),FVector::Dist(Voices[I]->GetComponentLocation(),Ear)/100,VoiceOf[I]?TEXT(""):TEXT("(fading)"));
		UE_LOG(LogTemp,VeryVerbose,TEXT("GENESIS hum:%s | music %s %d"),*Now,MusicLoop?*GetNameSafe(MusicLoop->Sound):TEXT("none"),MusicLoop&&MusicLoop->IsPlaying());
	}
}
void UGenesisSession::Smoke()
{
	const int32 Quality=UWWUserSettings::Get()->GetVisualEffectQuality();
	if (Quality<1) return;
	TArray<TPair<double,int32>> Lit;
	const FVector Eye=C->Camera->GetComponentLocation();
	for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
	{
		const auto& U=S->Units[I];
		const bool Fire=U.Kind=="Campfire"||U.Kind=="Kiln";
		if (!U.Live||!Bodies[I].Body.IsValid()||(!Fire&&!U.Busy)) continue;
		const auto* T=GXTrade(U.Kind);
		if (!Fire&&(!T||T->Puff<=0)) continue;
		if (const double D=FVector::DistSquared(U.Pos,Eye);D<FMath::Square(U.Kind=="Kiln"?15000.:6000.)) Lit.Emplace(D,I); // the smoke over his own roof is seen from far off
	}
	Lit.Sort([](const auto& A,const auto& B){return A.Key<B.Key;});
	for (int32 N=0;N<FMath::Min(Lit.Num(),3+3*Quality);N++)
	{
		const auto& U=S->Units[Lit[N].Value];
		const auto* T=GXTrade(U.Kind);
		const auto* Tall=U.Big?Large(U.Kind):nullptr;
		if (U.Kind=="Kiln") // wood smoke, pale but thick: the thin breath of an open fire was all it had, and nobody saw it (312)
		{
			const FVector Top=FlueOf(U);
			auto* Oven=Bodies[Lit[N].Value].Body.Get();
			const bool bOver=Top.Z>U.Pos.Z+220; // out of a chimney over the roof
			const bool bIn=!bOver&&S->Units.ContainsByPredicate([&](const FGXUnit& H){return InRoom(H,Top);});
			const float Low=U.Input.IsEmpty()?.6f:1.f; // it only burns down
			const float Up=bIn?22.f:95+12*Gust,Thick=bIn?.4f:bOver?1.5f:1.f;
			WWPuff(Oven,Top,FLinearColor(.38f,.39f,.41f,(bIn?.09f:.46f)*Low),Thick,1,Up);
			// A puff lives three seconds; where it ends a wider and thinner one goes on, so that the column stands twice as high.
			if (bOver) WWPuff(Oven,Top+WindWay()*FMath::Clamp(Gust,0.f,3.f)*75+FVector(0,0,Up*2.4f),FLinearColor(.4f,.41f,.43f,.24f*Low),Thick*1.5f,1,Up);
			continue;
		}
		const FVector At=U.Pos+(T?FRotator(0,U.Yaw,0).RotateVector(Tall?Tall->Flue:T->Flue):FVector(0,0,85));
		const FLinearColor Tint=!T?FLinearColor(.5f,.5f,.5f,.05f):U.Clean>0?FLinearColor(.7f,.74f,.8f,.14f):U.Kind=="CoalGen"?FLinearColor(.06f,.065f,.075f,.6f):U.Kind=="Refinery"?FLinearColor(.66f,.7f,.76f,.32f):FLinearColor(.2f,.22f,.25f,.42f); // a little blue: the low sun turned it red
		WWPuff(Bodies[Lit[N].Value].Body.Get(),At,Tint,T?T->Puff*(Tall?Tall->Thick:1):.8f,1,85+15*Gust);
		if (Lit[N].Key>2500.*2500) continue;
		if (U.Kind=="Campfire"&&FMath::FRand()<.6f) Shed(U.Pos+FVector(0,0,38),12,3,FLinearColor(1,.45f,.08f),3); // now and then a few embers go up with the smoke
		if (const auto& Pour=Bodies[Lit[N].Value].Turns;U.Big&&U.Kind=="Smelter"&&Pour.IsValid()&&Pour->GetVisibleFlag()) Shed(U.Pos+FRotator(0,U.Yaw,0).RotateVector(FVector(110,0,66)),5,12,FLinearColor(1,.62f,.22f),2); // iron spits where it runs into the mould
	}
}

// dev: -gxbig=300 puts that many machines beside the camp, wired, belted and running, for Tools/bench and the frame rate.
void UGenesisSession::BigFactory(int32 N)
{
#if !UE_BUILD_SHIPPING
	const bool bLamps=FParse::Param(FCommandLine::Get(),TEXT("gxlamps")); // and a burning lamp in every aisle, for the price of light at night
	FName Chain[]={"FuelGen","Miner","Smelter","Press","Chest"};
	for (int32 I=0;I<N/5;I++)
	{
		const FVector At=Origin+FVector(900+520*(I%12),-1700+1500*(I/12),0);
		const int32 First=S->Units.Num();
		Chain[0]=I%2?"CoalGen":"FuelGen";
		for (int32 J=0;J<5;J++) AddUnit(Chain[J],Land(At+FVector(J?0:200,J?J*300:0,0)),90);
		S->Units[First].Fuel=1e7f;S->Units[First+1].Ore="IronOre";
		auto Id=[&](int32 J){return S->Units[First+J].Id;};
		AddLink(Id(1),Id(2),I%3==0?"Belt":I%3==1?"Belt2":"Belt3");AddLink(Id(2),Id(3),"Belt");AddLink(Id(3),Id(4),"Belt");
		AddLink(Id(0),Id(1),"Wire");AddLink(Id(1),Id(2),"Wire");AddLink(Id(2),Id(3),"Wire");
		if (bLamps) {AddUnit("Lamp",Land(At+FVector(260,450,0)),90);AddLink(Id(0),Id(5),"Wire");}
	}
	S->Connect();ShowFPS=true;
	UE_LOG(LogTemp,Display,TEXT("GENESIS big factory: %d machines, %d belts and wires"),S->Units.Num(),S->Links.Num());
#endif
}
#undef GX
