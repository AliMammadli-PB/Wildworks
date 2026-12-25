// Food: what is eaten and what it does, how it looks in the hand, and what roasts over a campfire. The models: Art/blender/meal.py.
#include "GenesisSession.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

// ---- hunger. An empty stomach stops wounds from closing, and then takes the health too: the player faints and wakes at the camp.
// Food is a gain before it is a duty: a hot meal gives eight minutes of strength, so a camp with a fire is worth going back to,
// and nobody who is busy building has to eat more than once in three quarters of an hour.
static constexpr float GXHotMeal=480;
// The bites, in seconds after the food came up, and how long all of it takes.
static constexpr float GXBiteAt[]={.4f,1.05f,1.7f},GXMealLong=2.4f; // the first at once: who has clicked waits for it
static bool GXRoasted(FName K){return K=="Roast"||K=="FishRoast";}
static bool GXCharred(FName K){return K=="Burnt"||K=="FishBurnt";}

const UGenesisSession::FGXMeal* UGenesisSession::MealOf(FName K)
{
	static const FGXMeal Meals[]={ // the best first
		{"Roast",45,12,{"SkewerDone","SkewerBite1","SkewerBite2"},27,35},
		{"FishRoast",34,10,{"FishStickDone","FishStickBite","FishStickBite"},13,235},
		{"DriedMeat",30,4,{"JerkyHand","JerkyBite",NAME_None},3,90},
		{"Berry",7,0,{NAME_None,NAME_None,NAME_None},0,0},
		{"Burnt",15,0,{"SkewerBurnt","SkewerBurntBite","SkewerBurntBite"},27,35}, // forgotten over the fire: it fills a little and gives no strength
		{"FishBurnt",12,0,{"FishStickBurnt","FishStickBurnt","FishStickBurnt"},13,235},
		{"Meat",12,-8,{"MeatHand","MeatHand",NAME_None},2,0},
		{"Fish",10,-5,{"FishStickRaw","FishStickRaw","FishStickRaw"},13,235}};
	for (const auto& M:Meals) if (M.Item==K) return &M;
	return nullptr;
}
void UGenesisSession::Eat(FName What,int32 Most)
{
	const bool bPicked=!What.IsNone();
	static const FName Best[]={"Roast","FishRoast","DriedMeat","Berry","Burnt","FishBurnt","Meat","Fish"};
	if (What.IsNone()) for (FName K:Best) if (C->Inventory->CountOf(K)>0) {What=K;break;}
	const FGXMeal* M=MealOf(What);
	const bool bHot=bPicked&&S->Strong<60&&GXRoasted(What)&&C->Inventory->CountOf(What)>0; // a full stomach still has room for strength, when it was asked for by name
	if (S->Food>94&&!bHot) {Self("eat.full");Feedback(GX("Ac deyilsən","You are not hungry","Aç değilsin"));return;}
	if (!M||C->Inventory->CountOf(What)<=0) {Self("eat.none");Feedback(GX("Yeməyə heç nə yoxdur. Giləmeyvə yığ və ya ov et","Nothing to eat. Pick berries or hunt","Yiyecek yok. Böğürtlen topla ya da avlan"));return;}
	const bool bRaw=M->Health<0;
	if (bRaw) Most=1; // nobody makes himself sick ten times over with one click
	int32 Eaten=0;
	const float Before=S->Food;
	while (Eaten<Most&&(!Eaten||S->Food<=94)&&C->Inventory->Add(What,-1))
	{
		Eaten++;
		S->Food=FMath::Min(100.f,S->Food+M->Food);
		if (!bRaw) C->Health=FMath::Min(100.f,C->Health+M->Health);
	}
	if (!Eaten) return;
	if (bRaw) {Self("hurt.raw");C->Hurt(FMath::Clamp(C->Health-20.f,0.f,-M->Health));} // felt like any other hurt, but nobody dies of a meal
	else Self("eat");
	if (GXRoasted(What)) S->Strong=GXHotMeal;
	if (What=="DriedMeat") S->Fed=900;
	Feedback((Eaten>1?FString::Printf(TEXT("%d   "),Eaten):FString())+Name(What)+FString::Printf(TEXT("   +%.0f"),Eaten>1?S->Food-Before:M->Food)+(bRaw?GX("   Çiy ət mədəni ağrıdır, tonqalda qızart","   Raw meat makes you sick, roast it","   Çiğ et mideyi bozar, ateşte kızart"):GXRoasted(What)?GX("   Güc gəldi: 8 dəqiqə alət cəld işləyir, yara tez sağalır","   Strength: for 8 minutes tools work quicker and wounds close faster","   Güç geldi: 8 dakika alet hızlı çalışır, yara çabuk kapanır"):GXCharred(What)?GX("   Yanıb, az doyurur. Əti tonqalda çox saxlama","   Burnt, it fills little. Do not leave meat on the fire too long","   Yanmış, az doyurur. Eti ateşte çok bırakma"):FString()));
	if (GXRoasted(What)) ToastTime=5;
	bEating=true;EatItem=What;EatFor=0;
}
void UGenesisSession::EatChosen()
{
	const auto& Bag=C->Inventory->GetStacks();
	if (!Bag.IsValidIndex(Selected)) return;
	const FName K=Bag[Selected].Item;
	const int32 Had=Bag[Selected].Count;
	Eat(K,PackAmount());
	if (C->Inventory->CountOf(K)==Had) {C->Sound(C->UiBack,.5f);return;} // not hungry
	Selected=-1;
	if (C->bPack) Command(16); // the window closes: one sees oneself eat
}
// With food in the hand nobody strikes, unless something that bites stands near: then the meal is dropped for the blow.
bool UGenesisSession::MouthFull() const
{
	return bEating&&!Beasts.ContainsByPredicate([&](const auto& B){return B.IsValid()&&!B->bDead&&(B->Kind==EWWAnimal::Wolf||B->Kind==EWWAnimal::Boar||B->Kind==EWWAnimal::Stag)&&FVector::DistSquared(B->GetActorLocation(),C->GetActorLocation())<1200.*1200;});
}
// ---- in the hand. It comes up from below, goes to the mouth three times, and what is left is dropped. The food has done its
// work already when this begins, so nothing is lost if a blow, a fall into the water or a menu breaks it off.
void UGenesisSession::EatTick(float Dt)
{
	if (bEating)
	{
		const bool bBusy=(Action>0&&Pending!="Craft")||C->bBuild||bMap||bNote;
		if (!Alive()||C->bSwim||Aboard||Driving>=0||Sleep>0||(bBusy&&EatFor>0)) bEating=false;
		else if (!bBusy&&!IsModal())
		{
			const float Was=EatFor;
			EatFor+=Dt;
			for (float At1:GXBiteAt) if (Was<At1&&EatFor>=At1) Clatter(TEXT("eat"),3,TEXT("pickup"),3,C->Camera->GetComponentLocation()-FVector(0,0,12),.95f,1.f,false);
			if (EatFor>=GXMealLong) bEating=false;
		}
	}
	const bool bOut=bEating&&EatFor>0;
	EatUp=FMath::FInterpTo(EatUp,bOut?1.f:0.f,Dt,bOut?14.f:7.f);
	if (!bOut&&EatUp<.002f) EatUp=0;
}
bool UGenesisSession::PoseMeal(FTransform& Hand,UStaticMeshComponent* Shown)
{
	const FGXMeal* M=MealOf(EatItem);
	if (!M) return false;
	float Bite1=0;int32 Bitten1=0;
	for (float At1:GXBiteAt)
	{
		const float Off=FMath::Abs(EatFor-At1)/.3f;
		if (Off<1) Bite1=FMath::Max(Bite1,FMath::SmoothStep(0.f,1.f,1-Off));
		if (EatFor>=At1) Bitten1++;
	}
	const float Below=1-FMath::SmoothStep(0.f,.25f,EatFor)+FMath::SmoothStep(GXMealLong-.4f,GXMealLong-.05f,EatFor);
	const bool bStick=M->Grip>10;
	const FVector Rest1=bStick?FVector(34,-15,-20):FVector(31,-11,-15),Lips=bStick?FVector(27,-13,-28):FVector(20,-5,-17);
	const FVector P1=FMath::Lerp(Rest1,Lips,double(Bite1))-FVector(0,0,34*Below)+FVector(0,-C->Sway.X*.4,C->Sway.Y*.4);
	EatAlong=FMath::Lerp(FVector(-.05,.3,1),FVector(-.45,.42,.8),double(Bite1)).GetSafeNormal();
	Hand=FTransform(FRotationMatrix::MakeFromZX(EatAlong,FVector(1,.25,0)).ToQuat()*FRotator(8,0,0).Quaternion(),P1);
	if (!Shown) return true;
	const FName Look1=M->Held[FMath::Min(Bitten1,2)];
	const FQuat Face1=FRotationMatrix::MakeFromZY(EatAlong,FVector(-1,0,0)).ToQuat()*FRotator(0,M->Face,0).Quaternion();
	UStaticMesh* Mesh=Look1.IsNone()?nullptr:Model(Look1);
	FTransform Way(Face1,P1-EatAlong*M->Grip);
	if (!Mesh)
	{
		if (Bitten1>2||(Look1.IsNone()&&!M->Held[0].IsNone())) {Shown->SetVisibility(false);return true;} // eaten up
		// Berries, and whatever has not been brought in yet: the model that lies in the pack, small enough for a hand, and less of it after each bite.
		Mesh=Model(EatItem);
		if (!Mesh) return true;
		const FBoxSphereBounds B=Mesh->GetBounds();
		const double Size=(EatItem=="Berry"?5.:8.)/FMath::Max(1.,B.BoxExtent.GetMax())*(1-.22*Bitten1);
		Way=FTransform(Face1,P1+EatAlong*4-Face1.RotateVector(B.Origin*Size),FVector(Size));
	}
	if (Shown->GetStaticMesh()!=Mesh) Shown->SetStaticMesh(Mesh);
	Shown->SetRelativeTransform(Way);
	if (!Shown->IsVisible()) Shown->SetVisibility(true);
	return true;
}
// ---- over the fire
FGXUnit* UGenesisSession::FireHere() const
{
	FGXUnit* Out=nullptr;
	double Least=440;
	for (auto& U:S->Units) if (const double Far=FVector::Dist(U.Pos,C->GetActorLocation());U.Kind=="Campfire"&&Far<Least) {Least=Far;Out=&U;}
	return Out;
}
FString UGenesisSession::Dishes(const FGXUnit& U) const
{
	FString Out;
	for (FName K:{FName("Roast"),FName("FishRoast"),FName("Burnt"),FName("FishBurnt")}) if (const int32 N=WWStacks::Count(U.Output,K)) Out+=Name(K)+FString::Printf(TEXT(" %d     "),N);
	const bool bGood=WWStacks::Count(U.Output,"Roast")+WWStacks::Count(U.Output,"FishRoast")>0;
	if (const int32 Raw1=WWStacks::Count(U.Input,"Meat")+WWStacks::Count(U.Input,"Fish")) Out+=U.Live?FString::Printf(TEXT("%s %d  %.0f %%     "),*GX("Bişir","Roasting","Pişiyor"),Raw1,100*U.Progress/UGenesisSave::CookSeconds):FString::Printf(TEXT("%s %d     "),*GX("Çiy","Raw","Çiğ"),Raw1);
	else if (bGood&&U.Live&&U.Over>UGenesisSave::CharSeconds/2)
	{
		const int32 Left1=FMath::Max(0,FMath::CeilToInt32(UGenesisSave::CharSeconds-U.Over));
		Out+=FString::Printf(TEXT("%s %d:%02d     "),*GX("Yanmağa qalır","Burns in","Yanmasına"),Left1/60,Left1%60);
	}
	return Out+GX("E   Götür","E   Take","E   Al");
}
void UGenesisSession::PutOn()
{
	const auto& Bag=C->Inventory->GetStacks();
	if (!Bag.IsValidIndex(Selected)) return;
	const FName K=Bag[Selected].Item;
	if (K!="Meat"&&K!="Fish") return;
	auto* Pit=FireHere();
	if (!Pit)
	{
		const bool bAny=S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="Campfire";});
		Feedback(bAny?GX("Tonqala yaxınlaş","Go up to the campfire","Kamp ateşine yaklaş"):GX("Tonqal lazımdır: B ilə qur","Needs a campfire: build one with B","Kamp ateşi gerekli: B ile kur"));
		C->Sound(C->UiBack,.5f);
		return;
	}
	// Twenty pieces at most, or they would leave no room for the wood. As much wood as it takes, branches before logs.
	const int32 Waits=WWStacks::Count(Pit->Input,"Meat")+WWStacks::Count(Pit->Input,"Fish"),Much=FMath::Min(PackAmount(),UGenesisSave::CookMost-Waits);
	if (Much<=0) {Feedback(GX("Tonqal doludur","The campfire is full","Kamp ateşi dolu"));C->Sound(C->UiBack,.5f);return;}
	auto Burns=[&]{return Pit->Fuel+WWStacks::Count(Pit->Input,"Branch")*UGenesisSave::BurnSeconds("Branch")+WWStacks::Count(Pit->Input,"Wood")*UGenesisSave::BurnSeconds("Wood");};
	for (FName Log1:{FName("Branch"),FName("Wood")})
		while (Burns()<(Waits+Much)*UGenesisSave::CookSeconds&&!S->Full(*Pit,Log1)&&C->Inventory->Add(Log1,-1)) WWStacks::Add(Pit->Input,Log1,1);
	if (Burns()<=0) {Feedback(GX("Budaq və ya odun lazımdır","It needs branches or wood","Dal veya odun gerekli"));C->Sound(C->UiBack,.5f);return;}
	int32 Laid1=0;
	while (Laid1<Much&&!S->Full(*Pit,K)&&C->Inventory->Add(K,-1)) {WWStacks::Add(Pit->Input,K,1);Laid1++;}
	if (!Laid1) {Feedback(GX("Tonqal doludur","The campfire is full","Kamp ateşi dolu"));C->Sound(C->UiBack,.5f);return;}
	Selected=C->Inventory->GetStacks().IndexOfByPredicate([&](const FWWStack& T){return T.Item==K;}); // none when it was the last
	Self("roast");
	Feedback(FString::Printf(TEXT("%d   "),Laid1)+Name(K)+GX("   tonqaldadır, bişəndə E ilə götür","   on the fire, take it with E when it is done","   ateşte, pişince E ile al"));
	C->Sound(C->PickSounds,.7f);
}
void UGenesisSession::HoldRow(float Across)
{
	const auto& Bag=C->Inventory->GetStacks();
	const FGXMeal* M=Bag.IsValidIndex(Selected)?MealOf(Bag[Selected].Item):nullptr;
	if (!M) Command(1);
	else if (M->Health<0&&Across>.5f) PutOn();
	else EatChosen();
}
// Sticks round the fire, one for each piece: first what is done, then what has burnt, then what roasts now, then what waits. Told from what lies in the
// campfire, so they are right after loading too; they are only touched when that changes.
void UGenesisSession::Spits(int32 I)
{
	static constexpr int32 Ring=8;
	const FGXUnit& U=S->Units[I];
	auto& V=Bodies[I];
	static const FName Kinds[]={"Roast","FishRoast","Burnt","FishBurnt","Meat","Fish"},Looks[]={"SkewerDone","FishStickDone","SkewerBurnt","FishStickBurnt","SkewerRaw","FishStickRaw"};
	int32 Count1[6],Now=U.Progress>.45f*UGenesisSave::CookSeconds; // the piece whose turn it is looks half done from here on
	const int32 Turn0=Now?WWStacks::Count(U.Input,"Meat")>0?4:5:-1;
	for (int32 N=0;N<6;N++) {Count1[N]=FMath::Min(Ring,WWStacks::Count(N<4?U.Output:U.Input,Kinds[N]));Now=Now*16+Count1[N];}
	if (V.Spits==Now||(V.Spits<0&&!Now)) return;
	V.Spits=Now;
	TArray<FName,TInlineAllocator<Ring>> Row1;
	for (int32 N=0;N<6;N++) for (int32 J=0;J<Count1[N]&&Row1.Num()<Ring;J++) Row1.Add(N==Turn0&&!J?N==4?FName("SkewerHalf"):FName("FishStickHalf"):Looks[N]);
	for (FName& Look1:Row1) if (!Model(Look1)) Look1=Look1==FName("SkewerBurnt")?FName("SkewerDone"):Look1==FName("FishStickBurnt")?FName("FishStickDone"):Look1==FName("FishStickHalf")?FName("FishStickRaw"):Look1; // not brought in yet
	auto* Root1=V.Body->GetStaticMeshComponent();
	const auto Have=V.Body->GetComponentsByTag(UStaticMeshComponent::StaticClass(),"Spit");
	for (int32 N=0;N<FMath::Max(Row1.Num(),Have.Num());N++)
	{
		auto* Stick=Have.IsValidIndex(N)?Cast<UStaticMeshComponent>(Have[N]):nullptr;
		UStaticMesh* Mesh=Row1.IsValidIndex(N)?Model(Row1[N]):nullptr;
		if (!Stick)
		{
			if (!Mesh) continue;
			// Stuck into the ground outside the stones, all leaning in over the embers at the same slope. At these eight places none of
			// them goes through a stone (measured on GX_Campfire; measure again if its ring changes).
			const double Turn1=FMath::DegreesToRadians(44.+45*(N*3%Ring));
			const FVector Out1(FMath::Cos(Turn1),FMath::Sin(Turn1),0),Up1=FVector(0,0,.743)-Out1*.669;
			Stick=NewObject<UStaticMeshComponent>(V.Body.Get());
			Stick->SetMobility(EComponentMobility::Movable);
			Stick->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Stick->SetupAttachment(Root1);
			Stick->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromZX(Up1,FVector(-Out1.Y,Out1.X,0)).ToQuat(),Out1*62-Up1*5));
			Stick->ComponentTags.Add("Spit");
			Stick->RegisterComponent();
		}
		if (Mesh) Stick->SetStaticMesh(Mesh);
		Stick->SetVisibility(Mesh!=nullptr);
	}
}
#undef GX
