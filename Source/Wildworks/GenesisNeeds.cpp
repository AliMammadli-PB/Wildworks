#include "GenesisNeeds.h"
#include "GenesisCoop.h"
#include "GenesisPaint.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/App.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))
static constexpr float GXNobodyAfter=120; // seconds without a key, the mouse or the pad
static constexpr float GXNeedsPeace=6;    // seconds after coming back in which nothing takes hold of him yet
static constexpr float GXBagNotice=25;    // seconds the notice stands, counted only while it can be read

// ---- is anybody there?
bool FGXNeeds::Nobody(float Dt)
{
	if ((Home.NoSave&&!Home.bGuest)||WWByFile()||FApp::IsUnattended()||!FSlateApplication::IsInitialized()) return false; // a test plays with nobody at the keys
	const auto& App=FSlateApplication::Get();
	Behind=App.IsActive()?0:Behind+Dt;
	// A button that is held tells nothing new: whoever walks or works is there. In a boat or a car the way goes on by itself.
	const bool bBusy=Home.Action>0||(!Home.Aboard&&Home.Driving<0&&C->GetVelocity().Size2D()>30);
	Still=bBusy?0:Still+Dt;
	return Behind>.5f||(Still>GXNobodyAfter&&App.GetCurrentTime()-App.GetLastUserInteractionTime()>GXNobodyAfter);
}
void FGXNeeds::Tick(float Dt)
{
	if (!bLooked)
	{
		bLooked=true;
		if (!S->Seen.Contains("Heaps")) {S->Seen.Add("Heaps");Heaps();} // once in a world: from here on they are told apart as they are laid down
		if (Bag()) Home.bTellBag=true; // a game that is opened again says so too, not only the one he died in
	}
	if (Nobody(Dt))
	{
		if (Gone<=0)
		{
			WWNote(TEXT("nobody at the game (%s): hunger, cold and beasts stand still"),Behind>.5f?TEXT("another window is in front"):TEXT("no key for two minutes"));
			for (const auto& B:Home.Beasts) if (B.IsValid()&&!B->bDead&&FVector::DistSquared2D(B->GetActorLocation(),C->GetActorLocation())<7000.*7000) B->Leave(60);
		}
		Gone+=Dt;Grace=GXNeedsPeace;
	}
	else if (Gone>0)
	{
		WWNote(TEXT("somebody is back after %.0f s"),Gone);
		if (Gone>60&&S->Mode!=1&&!S->Ample()&&!Home.IsModal())
		{
			Home.Feedback(GX("Sən yox ikən acmadın, üşümədin, heyvanlar da yaxın gəlmədi. Qalan hər şey işləyirdi","While you were away you did not hunger or freeze, and no beast came near. All else went on","Sen yokken acıkmadın, üşümedin, hayvanlar da yaklaşmadı. Geri kalan her şey çalışıyordu"));
			Home.ToastTime=6;
		}
		Gone=0;
	}
	else Grace=FMath::Max(0.f,Grace-Dt);
	S->bAway=Gone>0||Grace>0;
	if (!S->bAway) Warn(Dt);
}

// ---- hunger
void FGXNeeds::Starve(float Dt)
{
	if (S->Food>0) {Worn=0;return;}
	const float Goes=Dt*S->Need();
	if (Goes<=0) return;
	if ((Groan+=Dt)>12) {Groan=0;C->Cry(false);} // it hurts, and is heard to
	if (Worn<=0&&C->Health>Rest+.05f) {C->Hurt(FMath::Min(Bites*Goes,C->Health-Rest));return;}
	if ((Worn+=Goes)>Last) C->Hurt(Bites*Goes);
}
float FGXNeeds::Lasts() const
{
	if (S->Need()<=0) return 1e6f;
	return (FMath::Max(0.f,Last-Worn)+C->Health/Bites)/S->Need();
}
// Told when it begins, when it grows worse, and again and again while it takes his health: he may be deep in his work.
void FGXNeeds::Warn(float Dt)
{
	const int32 Now=S->Need()<=0?0:S->Food<=0?(C->Health<=Rest+1?4:3):S->Food<10?2:S->Food<25?1:0;
	Again-=Dt;
	const bool bTell=Now>Stage||(Now>=3&&Again<=0);
	Stage=Now;
	if (!bTell) return;
	Again=Now==4?25:45;
	FString Has;
	for (const auto& T:C->Inventory->GetStacks()) if (const auto* M=Home.MealOf(T.Item);M&&M->Health>=0) {Has=Home.Name(T.Item);break;}
	const FString Says=Now==1?GX("Acsan: yaraların yavaş sağalır, sonra canın da azalacaq","You are hungry: wounds close slowly, and later it takes your health","Açsın: yaraların yavaş kapanıyor, sonra canın da azalacak")
		:Now==2?GX("Çox acsan: bir azdan canın azalmağa başlayacaq","You are very hungry: soon it begins to take your health","Çok açsın: birazdan canın azalmaya başlayacak")
		:Now==3?GX("Acından zəifləyirsən: canın azalır","You are starving: your health is going","Açlıktan zayıflıyorsun: canın azalıyor")
		:GX("Acından ölürsən: {n} dəqiqən qalıb","You are starving to death: {n} min left","Açlıktan ölüyorsun: {n} dakikan kaldı").Replace(TEXT("{n}"),*FString::FromInt(FMath::Max(1,FMath::CeilToInt32(Lasts()/60))));
	Home.Feedback(Says+TEXT(".   ")+(Has.IsEmpty()?GX("Giləmeyvə yığ, balıq tut və ya ov et","Pick berries, fish or hunt","Böğürtlen topla, balık tut ya da avlan"):WWKeySays("Eat")+GX("   Ye: ","   Eat: ","   Ye: ")+Has));
	Home.ToastTime=Now>=3?8:6;
	if (Now==2) Home.Self("low.food"); // the first word, and the last ones, are SelfTick's
}

// ---- his things
int32 FGXNeeds::Count(const TArray<FWWStack>& Of)
{
	int32 N=0;
	for (const auto& T:Of) N+=T.Count;
	return N;
}
bool FGXNeeds::AtHome(const FVector& P) const
{
	return FVector::Dist(P,Home.SafePlace())<Keeps||S->Units.ContainsByPredicate([&](const FGXUnit& U)
	{
		return U.Kind=="PlayerHouse"&&P.Z>U.Pos.Z-700&&P.Z<U.Pos.Z+UGenesisSession::HouseRidge(U.Big)&&UGenesisSession::HouseHolds(U.Pos,U.Yaw,P,0,U.Big); // from the floor of the cellar to the ridge
	});
}
bool FGXNeeds::Lost(const FGXUnit& D) const
{
	if (D.Kind!="Bag"||D.Light||!Home.WhoseBag(D).IsEmpty()) return false;
	return !D.Recipe.IsNone()||!Home.bGuest; // one without a name is his whose world it is
}
const FGXUnit* FGXNeeds::Bag() const
{
	const FGXUnit* Its=nullptr;
	for (const auto& D:S->Drops) if (Lost(D)&&!D.Output.IsEmpty()&&(!Its||D.Id>Its->Id)) Its=&D;
	return Its;
}
// All of it, however heavy: he carried it before.
int32 FGXNeeds::TakeBack()
{
	int32 Got=0;
	for (int32 I=S->Drops.Num()-1;I>=0;I--)
	{
		if (!Lost(S->Drops[I])||!AtHome(S->Drops[I].Pos)) continue;
		const FGXUnit D=S->Drops[I];
		for (const auto& T:D.Output) if (C->Inventory->Add(T.Item,T.Count)) Got+=T.Count;
		if (auto& Co=FGXCoop::Get();Co.Two()&&!Home.bGuest) Co.Buried.Add(-D.Id,D.Output); // the friend may be taking it up in the same moment
		S->Drops.RemoveAt(I);
		if (const int32 At=Home.Items.IndexOfByPredicate([&](const auto& P){return P.Id==-D.Id;});At>=0) // it is not there yet while a world is being opened
		{
			if (Home.Items[At].Model.IsValid()) Home.Items[At].Model->Destroy();
			Home.Items.RemoveAt(At);Home.Pickup=-1;
		}
	}
	if (Got>0) UE_LOG(LogTemp,Display,TEXT("GENESIS %d things taken back out of the bag where he wakes"),Got);
	if (S->Seek=="Bag"&&!Bag()) S->Seek=NAME_None;
	return Got;
}
// Up to b16 what did not fit was put into a bag like the one he falls with, and the compass called both his own. Such a heap is what a felled crown leaves, and little of it.
void FGXNeeds::Heaps()
{
	static const TSet<FName> Crown={"Branch","Leaf","Fiber"};
	for (auto& D:S->Drops)
		if (D.Kind=="Bag"&&!D.Light&&D.Recipe.IsNone()&&!D.Output.IsEmpty()&&Count(D.Output)<40&&!D.Output.ContainsByPredicate([](const FWWStack& T){return !Crown.Contains(T.Item);})) D.Light=true;
	if (S->Seek=="Bag"&&!Bag()) S->Seek=NAME_None;
}
FString FGXNeeds::Way(const FVector& From,const FVector& To) const
{
	const FString Ways[]={GX("şərqdə","to the east","doğuda"),GX("cənub-şərqdə","to the south-east","güneydoğuda"),GX("cənubda","to the south","güneyde"),GX("cənub-qərbdə","to the south-west","güneybatıda"), // north is -Y, as on the compass
		GX("qərbdə","to the west","batıda"),GX("şimal-qərbdə","to the north-west","kuzeybatıda"),GX("şimalda","to the north","kuzeyde"),GX("şimal-şərqdə","to the north-east","kuzeydoğuda")};
	const FVector Off=To-From;
	const int32 At=FMath::RoundToInt32(FRotator::ClampAxis(Off.Rotation().Yaw)/45)%8,High=int32(Off.Z/100);
	return FString::Printf(TEXT("%d m "),int32(Off.Size2D()/100))+Ways[At]
		+(FMath::Abs(High)<10?FString():FString::Printf(TEXT(", %d %s"),FMath::Abs(High),*(High>0?GX("m yuxarıda","m up","m yukarıda"):GX("m aşağıda","m down","m aşağıda"))));
}
void FGXNeeds::Tell()
{
	if (Bag()) {Shows=GXBagNotice;return;}
	if (!bKept) return;
	bKept=false;
	Home.Feedback(GX("Heç nə itirmədin: əşyaların üstündədir","You lost nothing: your things are with you","Hiçbir şey kaybetmedin: eşyaların üzerinde"));
	Home.ToastTime=7;
}
void FGXNeeds::Draw(AWWHUD& H,float W,float K)
{
	if (Shows<=0||Home.IsModal()||C->bBuild||Home.MapUp>0||Home.NoteUp>0||Home.EraShow>0||Home.FadeIn>.5f) return;
	const auto* D=Bag();
	const FVector Me=C->GetActorLocation();
	if (!D||FVector::Dist(D->Pos,Me)<600) {Shows=0;return;} // he stands before it
	Shows-=C->GetWorld()->GetDeltaSeconds();
	using namespace GXC;
	FGXPaint P(H,W,K);
	const float Y=176,Seen=FMath::Clamp(Shows,0.f,1.f);
	auto Of=[&](FLinearColor V){V.A*=Seen;return V;};
	const FString Head=FString::Printf(TEXT("%s: %d"),*GX("Öləndə çantan yerdə qaldı. İçindəki əşyalar","When you died your bag stayed behind. Things in it","Öldüğünde çantan yerde kaldı. İçindeki eşyalar"),Count(D->Output)),Off=Way(Me,D->Pos);
	const FString Keys[]={WWKeySays("Page"),WWKeySays("Map")},Does[]={GX("saxla: pusula","hold: compass","basılı tut: pusula"),GX("xəritə","map","harita")};
	float Foot=P.Long(Off,22,TEXT("SemiBold"));
	for (int32 I=0;I<2;I++) Foot+=28+FMath::Max(32.f,P.Long(Keys[I],19.2f,TEXT("SemiBold"))+18)+10+P.Long(Does[I],18);
	const float Wide=FMath::Max(P.Long(Head,22),Foot)+56,X0=W/2-Wide/2;
	P.Box(X0,Y,Wide,92,Of(Panel));P.Box(X0,Y,4,92,Of(Red));
	P.Write(Head,X0+28,Y+28,22,Of(Text));
	float X=X0+28+P.Write(Off,X0+28,Y+64,22,Of(Copper),TEXT("SemiBold"));
	for (int32 I=0;I<2;I++) {X+=28;X+=P.Cap(Keys[I],X,Y+64)+10;X+=P.Write(Does[I],X,Y+64,18,Of(Text));}
}

// ---- dev: part of -gxeratest, after the death (GenesisDeath.cpp)
void FGXNeeds::Test()
{
#if !UE_BUILD_SHIPPING
	int32 Fail=0;
	auto Expect=[&](bool Good,const TCHAR* What){Fail+=!Good;UE_LOG(LogTemp,Display,TEXT("GENESIS NEEDS %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),What);};
	const float Food=S->Food,Health=C->Health,Heal=C->Heal;const int32 Mode=S->Mode;const auto Drops=S->Drops;const auto Pack=C->Inventory->GetStacks();const FVector Saved=S->SavedAt;const FName Seek=S->Seek;
	S->Mode=0;S->Food=0;C->Health=100;C->Heal=0;Worn=0;
	float Took=0;
	while (C->Health>Rest+.1f&&Took<2000) {Starve(.5f);Took+=.5f;}
	Expect(Took>300&&Took<400&&Home.Alive(),TEXT("hunger alone takes more than five minutes to wear him down"));
	for (float T=0;T<Last-5;T+=.5f) Starve(.5f);
	Expect(C->Health>Rest-1&&Home.Alive()&&Lasts()>50,TEXT("and then he hangs on"));
	S->bAway=true;const float Was=C->Health;for (int32 I=0;I<2000;I++) Starve(.5f);
	Expect(C->Health==Was&&!C->Hurt(50)&&C->Health==Was&&!Home.Prowl(),TEXT("while nobody is there nothing takes hold of him"));
	S->bAway=false;S->Food=20;Starve(.5f);Expect(Worn==0,TEXT("a meal begins it all anew"));
	const FVector Here=C->GetActorLocation();
	S->SavedAt=Here;S->Drops.Reset();C->Inventory->SetStacks({});
	auto Lay=[&](double Off,FName What,int32 N,bool bHeap){auto& D=S->Drops.AddDefaulted_GetRef();D.Id=S->NextId++;D.Kind="Bag";D.Pos=Here+FVector(Off,0,0);D.Output={{What,N}};D.Light=bHeap;};
	Lay(500,"Stone",7,false);Lay(400,"Stone",3,true);Lay(5000,"Stone",9,false);Lay(6000,"Leaf",6,false);
	Heaps();Expect(!S->Drops[0].Light&&!S->Drops[2].Light&&S->Drops[3].Light,TEXT("a few leaves are a heap, stones may be his bag"));
	Expect(TakeBack()==7&&C->Inventory->CountOf("Stone")==7&&S->Drops.Num()==3,TEXT("the bag that lies where he wakes is in his hands again"));
	Expect(Bag()&&FMath::IsNearlyEqual(Bag()->Pos.X,Here.X+5000,1.)&&Way(Here,Bag()->Pos).StartsWith(TEXT("50 ")),TEXT("the one far off is the one he is told of"));
	S->Food=Food;C->Health=Health;C->Heal=Heal;S->Mode=Mode;S->Drops=Drops;S->SavedAt=Saved;S->Seek=Seek;C->Inventory->SetStacks(Pack);Worn=0;Shows=0;
	UE_LOG(LogTemp,Display,TEXT("GENESIS NEEDS TEST %s"),Fail?TEXT("FAIL"):TEXT("PASS"));
#endif
}
#undef GX
