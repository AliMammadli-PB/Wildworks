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
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

// ---- the window
void UGenesisSession::Tally()
{
	if (++PastClock<5) return;
	PastClock=0;
	FlowPast.Add(MoveTemp(S->Flow));
	S->Flow.Reset();
	if (FlowPast.Num()>12) FlowPast.RemoveAt(0);
}
namespace {constexpr float GXLedgerW=1560,GXLedgerH=884,GXTaleTop=520,GXTaleRow=24,GXGiftTop=64,GXGiftRow=36;}
void UGenesisSession::DrawLedger(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	auto Box=[&](float X,float Y,float A,float B,FLinearColor Tint){H.DrawRect(Tint,X*K,Y*K,A*K,B*K);};
	FGXPaint P(H,W,K);
	// The sizes were set for the older letters: 1 is a line of 14 points, and Y its upper edge.
	auto Say=[&](const FString& V,double X,double Y,const FLinearColor& Tint,float Size){P.Write(V,X,Y+Size*11.5,Size*20.5f,Tint);};
	auto Head=[&](const FString& V,double X,double Y){P.Write(V,X,Y+11,24,Text,TEXT("SemiBold"));};
	auto Cut=[](const FString& V,int32 N){return V.Len()>N?V.Left(N-1)+TEXT("."):V;};
	const float L=(W-GXLedgerW)/2,T=(1080-GXLedgerH)/2,Mid=L+960;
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
	Say(FString::Printf(TEXT("%s   %d / %d"),*GX("İşləyən maşın","Machines working","Çalışan makine"),Busy,All),L+200,T+36,Text,.84f);
	Say(FString::Printf(TEXT("%s   %.0f / %.0f kW"),*GX("Sərfiyyat","Power used","Tüketim"),Demand,Supply),L+450,T+36,Demand>Supply?Red:Text,.84f);
	Say(FString::Printf(TEXT("%s   %.0f kW"),*GX("Küləksiz","Without wind","Rüzgârsız"),Firm),L+730,T+36,Muted,.84f);
	Box(L+30,T+78,890,1,Dim);
	// ---- made and used a minute
	const float Minutes=FMath::Max(1,FlowPast.Num())/12.f;
	TMap<FName,FIntPoint> Sum;
	for (const auto& Slice:FlowPast) for (const auto& Two:Slice) Sum.FindOrAdd(Two.Key,FIntPoint(0,0))+=Two.Value;
	for (int32 Side=0;Side<(Sum.Num()>17?2:1);Side++)
	{
		const float X=L+30+455*Side;
		Say(GX("Dəqiqədə","A minute","Dakikada"),X+6,T+90,Copper,.84f);
		Say(GX("hazır","made","yapılan"),X+222,T+90,Muted,.84f);
		Say(GX("sərf","used","harcanan"),X+300,T+90,Muted,.84f);
		Say(GX("qalır","left","kalan"),X+382,T+90,Muted,.84f);
	}
	int32 Row=0;
	for (int32 I=0;I<S->Catalog->Entries.Num()&&Row<34;I++)
	{
		const FName Item=S->Catalog->Entries[I].Item;
		const auto* N=Sum.Find(Item);
		if (!N) continue;
		const float X=L+30+455*(Row/17),Y=T+118+43*(Row%17);
		const float Made=N->X/Minutes,Used=N->Y/Minutes,Left=Made-Used;
		Box(X,Y,440,39,Hair);
		Icon(H,Item,X+22,Y+20,34,K);
		Say(Cut(Name(Item),18),X+48,Y+9,Text,.88f);
		Say(FString::Printf(TEXT("%.0f"),Made),X+228,Y+9,Text,.92f);
		Say(FString::Printf(TEXT("%.0f"),Used),X+306,Y+9,Text,.92f);
		Say(FString::Printf(TEXT("%+.0f"),Left),X+384,Y+9,Left<-.5f?Red:Left>.5f?Green:Muted,.92f);
		Row++;
	}
	if (!Row) Say(GX("Hələ heç bir maşın işləmir. Mədən, sandıq və generatordan başla","No machine is at work yet. Begin with a miner, a chest and a turbine","Henüz çalışan makine yok. Maden, sandık ve türbinle başla"),L+36,T+130,Muted,.9f);
	// How many minutes each era took, and how long this one has lasted.
	FString Took;
	for (int32 E=0;E<=UGenesisSave::LastEra&&E<=S->Era;E++)
	{
		const float From=S->EraAt[E],To=S->EraAt[E+1]>0?S->EraAt[E+1]:S->Time;
		if ((E&&From<=0)||(E<S->Era&&S->EraAt[E+1]<=0)) continue; // not written down at the time
		Took+=FString::Printf(TEXT("      %d:  %.0f"),E+1,(To-From)/60);
	}
	if (!Took.IsEmpty()) Say(GX("Dövrlər, dəqiqə","Eras, minutes","Çağlar, dakika")+Took,L+230,T+GXLedgerH-34,Muted,.84f);
	// ---- side goals, or the orders once the road has ended
	Box(Mid-20,T+24,1,GXLedgerH-48,Dim);
	float Y=T+34;
	if (const int32 Gift=S->OpenGift();Gift>=0)
	{
		Head(GX("Dövrün hədiyyəsi: birini seç","A gift of the age: choose one","Çağın hediyesi: birini seç"),Mid,Y);
		for (int32 Way=0;Way<2;Way++)
		{
			const auto& Line1=GiftText(Gift,Way);const float At=T+GXGiftTop+GXGiftRow*Way;
			const FBox2D Row1(FVector2D(Mid,At),FVector2D(Mid+570,At+GXGiftRow-4));
			float MX=0,MY=0;
			const auto* PC=Cast<APlayerController>(C->GetController());
			const bool bOver=PC&&PC->GetMousePosition(MX,MY)&&Row1.IsInside(FVector2D(MX/K,MY/K));
			P.Box(Row1,bOver?Copper:Glow);if (!bOver) P.Box(Mid,At,4,GXGiftRow-4,Copper);
			P.Squeeze(Tr(Line1[0],Line1[1],Line1[2]),Mid+18,At+(GXGiftRow-4)/2,18,540,bOver?OnEmber:Text);
		}
		Y+=GXGiftRow*2+40;
	}
	if (S->Milestones.Contains("Genesis"))
	{
		Say(FString::Printf(TEXT("%s      %s   +%.0f %%"),*GX("Sifarişlər","Orders","Siparişler"),*GX("Maşınlar","Machines","Makineler"),100*(S->Boost()-1)),Mid,Y,Copper,.96f);
		Y+=36;
		for (int32 I=0;I<3;I++)
		{
			const FGXGoal Open=Order(I);const int32 Have=FMath::Min(Filled(I),Open.Count);
			Box(Mid,Y,570,40,Hair);Box(Mid,Y+37,570.f*Have/Open.Count,3,Copper);
			Icon(H,Open.Item,Mid+24,Y+19,34,K);
			Say(Name(Open.Item),Mid+52,Y+9,Text,.9f);Say(FString::Printf(TEXT("%d / %d"),Have,Open.Count),Mid+440,Y+9,Text,.9f);
			Y+=45;
		}
	}
	else
	{
		Say(FString::Printf(TEXT("%s      %s   %d / %d"),*GX("Əlavə məqsədlər: hərəsi çantaya +25 yer","Side goals: each makes the pack hold 25 more","Yan hedefler: her biri çantaya +25 yer"),*GX("Çanta","Pack","Çanta"),Carried(),PackRoom()),Mid,Y,Copper,.84f);
		Y+=34;
	}
	for (int32 Pass=0;Pass<2;Pass++) for (const auto& Side:SideGoals()) // what is still open first
	{
		if (Side.Era>S->Age()||S->Kept(Side.Goal.Item)||Y>T+GXTaleTop-66||(Reached(Side.Goal)>=Side.Goal.Count)!=(Pass==1)) continue;
		const auto& G=Side.Goal;const int32 Have=Reached(G);const bool Done=Have>=G.Count;
		if (Done&&S->Milestones.Contains("Genesis")) continue;
		Icon(H,G.Item,Mid+16,Y+15,28,K);
		Say(Cut(Tr(G.Az,G.En,G.Turk),52),Mid+42,Y+5,Done?Muted:Text,.86f);
		Say(Done?GX("Hazır","Done","Tamam"):FString::Printf(TEXT("%d / %d"),Have,G.Count),Mid+484,Y+5,Done?Green:Text,.86f);
		Y+=34;
	}
	// ---- the messages heard so far
	Say(GX("Radio mesajları və tapılan qeydlər: klik yenidən səsləndirir","Radio messages and notes found: a click plays one again","Radyo mesajları ve bulunan notlar: tık yeniden çalar"),Mid,T+GXTaleTop-30,Copper,.84f);
	for (int32 I=0;I+1<TaleList().Num();I++) // in two columns: the radio, the notes
	{
		const float At=T+GXTaleTop+GXTaleRow*(I%RadioTales),Mid1=Mid+288*(I/RadioTales);
		const bool Known=Told(I),On=Known&&Voice>0&&Speech==TaleOf(I);
		Box(Mid1,At,282,GXTaleRow-2,On?Glow:Hair);
		Say(I<RadioTales?FString::FromInt(I+1):FString(TEXT("*")),Mid1+12,At+1,Known?Copper:Muted,.82f);
		const auto& Tale=TaleList()[TaleOf(I)];
		Say(Known?Tr(Tale.Name[1],Tale.Name[0],Tale.Name[2]):FString(TEXT(". . .")),Mid1+42,At+1,Known?Text:Muted,.82f);
	}
	{
		const float At=T+GXTaleTop+GXTaleRow*RadioTales+22;
		Say(FString::Printf(TEXT("%s   %.0f / 100"),*GX("Vadinin havası","The valley's air","Vadinin havası"),S->Air),Mid,At,Copper,.9f);
		Say(FString::Printf(TEXT("%+.1f / %s"),S->AirRate,*GX("dəq","min","dk")),Mid+250,At,S->AirRate<0?Red:Green,.86f);
		if (S->AirRate<0) Say(GX("Filtr tüstünü saxlayır","A filter holds the smoke back","Filtre dumanı tutar"),Mid+340,At,Muted,.84f);
		Box(Mid,At+26,570,4,Dim);Box(Mid,At+26,5.7f*S->Air,4,S->Air<35?Red:Copper);
	}
	float KX=L+30;KX+=P.Cap(WWKeyName(WWKey("Ledger")),KX,T+GXLedgerH-25,false,28)+8;KX+=P.Cap(TEXT("Esc"),KX,T+GXLedgerH-25,false,28)+10;P.Write(GX("Bağla","Close","Kapat"),KX,T+GXLedgerH-25,18,Smoky);
}
void UGenesisSession::LedgerClick(float X,float Y,float W)
{
	const float L=(W-GXLedgerW)/2,T=(1080-GXLedgerH)/2;
	if (X<L||X>L+GXLedgerW||Y<T||Y>T+GXLedgerH) {Command(22);return;}
	if (S->OpenGift()>=0&&X>L+960&&X<L+1530&&Y>=T+GXGiftTop&&Y<T+GXGiftTop+2*GXGiftRow) {TakeGift(int32((Y-T-GXGiftTop)/GXGiftRow));return;}
	const int32 I=FMath::FloorToInt32((Y-T-GXTaleTop)/GXTaleRow);
	if (X>L+960&&X<L+1530&&I>=0&&I<RadioTales) Speak(I+(X>L+1246?RadioTales:0));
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
	for (int32 I:S->Machines)
	{
		const auto& U=S->Units[I];
		const auto* T=GXTrade(U.Kind)&&Goes(U.Id,U.Live&&U.Busy)?GXTrade(U.Kind):nullptr;
		if (const double D=FVector::DistSquared(U.Pos,Ear);T&&D<Reach)
		{
			if (!U.Big||U.Kind!="Miner"||!Sounds.Contains("LoopDrill")) {List.Add({Rank(U.Id,D),U.Id,T->Sound,T->Loud,U.Pos+FVector(0,0,T->Flue.Z>400?T->Flue.Z:100)});continue;}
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
		Say->SetPitchMultiplier(.94f+.12f*(GetTypeHash(Heard.Key)%97)/96.f); // no two of a kind in step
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
		if (const double D=FVector::DistSquared(U.Pos,Eye);D<6000.*6000) Lit.Emplace(D,I);
	}
	Lit.Sort([](const auto& A,const auto& B){return A.Key<B.Key;});
	for (int32 N=0;N<FMath::Min(Lit.Num(),3+3*Quality);N++)
	{
		const auto& U=S->Units[Lit[N].Value];
		const auto* T=GXTrade(U.Kind);
		const FVector At=U.Pos+(T?FRotator(0,U.Yaw,0).RotateVector(T->Flue):FVector(0,0,U.Kind=="Kiln"?150:85));
		const FLinearColor Tint=!T?FLinearColor(.5f,.5f,.5f,.05f):U.Clean>0?FLinearColor(.7f,.74f,.8f,.14f):U.Kind=="CoalGen"?FLinearColor(.06f,.065f,.075f,.6f):U.Kind=="Refinery"?FLinearColor(.66f,.7f,.76f,.32f):FLinearColor(.2f,.22f,.25f,.42f); // a little blue: the low sun turned it red
		WWPuff(Bodies[Lit[N].Value].Body.Get(),At,Tint,T?T->Puff:.8f,1,85+15*Gust);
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
