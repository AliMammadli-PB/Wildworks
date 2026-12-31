// The player's house to live in: one sits down on its stools, benches, rocking chairs, on the bed and the porch steps; lamps and candles are lit and put out; what lies
// on its shelves and hangs on its walls can be used; and a foot sounds by where it treads: a rug, a board that creaks, the stair, the stones of the cellar.
// The furniture is one model (GX_BigHouseThings), so what is looked at is told by its place: boxes as in Art/blender/housethings.py, Y turned round.
#include "GenesisCards.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix,int32 Count); // WWCharacter.cpp
void WWPuff(AActor* Owner,FVector At,FLinearColor Color,float Size,int32 Count,float Rise); // WWResourceNode.cpp
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWHome
{
	enum EWhat : int32 {Candle,Lantern,Lamp,Books,Food,Drink,Wash,Clock,Tune,Darts,Wheel,Broom,Tools,Block,Logs,Bag,Clothes,Blanket,Shells,Compass,Map,Picture,Cards,Seat};
	enum ESort : int32 {Stool,Bench,Rocker,Steps,Bed};
	struct FThing {int32 What,Which;FBox Box;};
	static FBox Box(double X0,double X1,double Y0,double Y1,double Z0,double Z1) {return FBox(FVector(X0,Y0,Z0),FVector(X1,Y1,Z1));}
	static double Wall(bool bBig) {return bBig?410:240;} // the middle of the front wall; the porch begins there
	static const TArray<FThing>& Things(bool bBig)
	{
		static const TArray<FThing> Small={{Logs,0,Box(254,298,92,256,-12,46)}};
		static const TArray<FThing> Large={
			{Candle,0,Box(244,260,-378,-362,76,108)},{Candle,1,Box(-388,-372,72,88,50,85)},{Candle,2,Box(-62,-46,-520,-504,366,399)},
			{Lantern,3,Box(90,124,-141,-111,113,152)},{Lantern,4,Box(-399,-377,49,71,156,199)},{Lantern,5,Box(83,109,-519,-499,146,186)},
			{Books,0,Box(-399,-377,-26,46,154,196)},{Books,0,Box(69,175,-529,-487,0,214)},{Books,0,Box(35,66,-494,-470,365,378)},
			{Food,0,Box(-84,-39,197,327,0,213)},{Food,1,Box(28,54,-456,-296,75,153)},{Food,3,Box(293,376,195,282,290,383)},{Food,3,Box(331,389,86,187,290,324)},{Food,4,Box(-376,-328,67,125,290,306)},
			{Food,2,Box(-450,-40,508,545,-372,-269)},{Food,3,Box(-466,-425,451,485,-450,-382)},{Food,3,Box(-99,27,-534,-442,-450,-353)},{Food,4,Box(-30,19,-483,-435,-450,-420)},
			{Drink,0,Box(330,392,84,151,0,88)},{Drink,3,Box(201,215,-381,-367,76,109)},{Drink,2,Box(59,93,331,365,-450,-401)},
			{Drink,1,Box(-384,-328,137,328,290,356)},{Drink,1,Box(-1,151,363,437,-450,-363)},{Drink,1,Box(40,280,-529,-434,-450,-301)},
			{Wash,0,Box(348,384,160,196,0,58)},{Clock,0,Box(82,122,-521,-499,90,120)},{Tune,0,Box(386,401,-239,-213,90,163)},{Darts,0,Box(64,76,-367,-315,142,194)},
			{Wheel,0,Box(164,228,-508,-410,290,387)},{Broom,0,Box(376,392,-150,-100,-2,152)},{Tools,0,Box(-224,-56,-168,-150,49,169)},{Block,0,Box(-237,-174,-248,-203,-1,93)},
			{Logs,0,Box(-396,-234,-203,-152,0,95)},{Logs,0,Box(-224,-112,-541,-495,-450,-344)},{Logs,0,Box(424,468,92,256,-12,46)},
			{Bag,0,Box(125,162,-147,-106,43,70)},{Clothes,0,Box(-390,-315,455,519,0,24)},{Blanket,0,Box(60,124,-137,-116,192,213)},{Blanket,0,Box(76,139,-519,-497,8,31)},
			{Shells,0,Box(269,313,-387,-303,73,84)},{Compass,0,Box(13,33,-494,-471,364,377)},{Map,0,Box(-42,25,-520,-467,363,373)},
			{Picture,0,Box(-90,-78,137,204,123,189)},{Picture,1,Box(-102,-90,138,204,123,189)},{Picture,2,Box(306,380,-530,-522,133,191)},{Picture,3,Box(60,72,-248,-192,126,186)},
			{Picture,4,Box(-138,-78,-536,-528,412,484)},{Picture,5,Box(78,138,-536,-528,412,484)},{Picture,6,Box(185,257,-52,-44,418,474)},
			{Cards,0,Box(153,312,-387,-305,40,106)}};
		return bBig?Large:Small;
	}
	static const FVector Tips[]={FVector(252,-370,98),FVector(-380,80,74),FVector(-54,-512,388),FVector(107,-126,128),FVector(-388,60,171),FVector(96,-509,161)}; // the foot of each flame
	static FVector In(const FGXUnit& U,const FVector& P) {return FRotator(0,U.Yaw,0).UnrotateVector(P-U.Pos);}
	static FVector Out(const FGXUnit& U,const FVector& P) {return U.Pos+FRotator(0,U.Yaw,0).RotateVector(P);}
	// How far along the look the box begins; below nought: it is passed by.
	static double Enter(const FBox& B,const FVector& P,const FVector& D)
	{
		double T0=0,T1=1e9;
		for (int32 I=0;I<3;I++)
		{
			if (FMath::Abs(D[I])<1e-6) {if (P[I]<B.Min[I]||P[I]>B.Max[I]) return -1;continue;}
			const double A=(B.Min[I]-P[I])/D[I],Z=(B.Max[I]-P[I])/D[I];
			T0=FMath::Max(T0,FMath::Min(A,Z));T1=FMath::Min(T1,FMath::Max(A,Z));
		}
		return T0<=T1?T0:-1;
	}
	static const FName LampNames[]={FName("Rooms"),FName("Cellar"),FName("Hatch"),FName("Below")};
	static bool OnWall(FName Its) {return Its=="Hatch"||Its=="Below";} // the torches along the stairs to the cellar, and the lantern over them
	static FName Was(FName Its) {return FName(*(TEXT("Was")+Its.ToString()));}
	static FIntVector Spot(const FVector& P) {return FIntVector(FMath::RoundToInt32(P.X/25),FMath::RoundToInt32(P.Y/25),FMath::RoundToInt32(P.Z/25));}
	// What a dart at this place of the board is worth: right and up from its middle, in millimetres of a real one.
	static int32 Points(double Right,double Up)
	{
		static const int32 Round[]={20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5};
		const double R=FMath::Sqrt(Right*Right+Up*Up);
		if (R<6.35) return 50;
		if (R<15.9) return 25;
		if (R>170) return 0;
		double A=FMath::RadiansToDegrees(FMath::Atan2(Right,Up))+9;
		if (A<0) A+=360;
		const int32 Its=Round[FMath::Clamp(int32(A/18),0,19)];
		return Its*(R>162?2:R>99&&R<107?3:1);
	}
}

const TArray<FGXParlour::FSeat>& FGXParlour::Seats(bool bBig)
{
	auto Porch=[](TArray<FSeat>& All,double X) // the bench under the window, and the edge of the porch with the feet on the steps
	{
		All.Add({FVector(X+38,-177,34),0,FVector(0,1,0),42,WWHome::Bench,WWHome::Box(X+14,X+56,-238,-116,-12,38)});
		All.Add({FVector(X+166,0,-12),0,FVector(0,1,0),40,WWHome::Steps,WWHome::Box(X+150,X+270,-60,60,-78,-6)});
	};
	static const TArray<FSeat> Small=[&]{TArray<FSeat> All;Porch(All,WWHome::Wall(false));return All;}();
	static const TArray<FSeat> Large=[&]
	{
		TArray<FSeat> All={
			{FVector(186,-278,44),-90,FVector::ZeroVector,0,WWHome::Stool,WWHome::Box(161,211,-303,-253,0,46)}, // the first four stand round the cards
			{FVector(280,-280,44),-90,FVector::ZeroVector,0,WWHome::Stool,WWHome::Box(252,308,-307,-253,0,46)},
			{FVector(240,-418,44),90,FVector::ZeroVector,0,WWHome::Stool,WWHome::Box(210,270,-448,-388,0,46)},
			{FVector(126,-350,44),0,FVector::ZeroVector,0,WWHome::Stool,WWHome::Box(96,156,-380,-320,0,46)},
			{FVector(92,-121,44),90,FVector(1,0,0),14,WWHome::Bench,WWHome::Box(61,172,-149,-95,0,48)},
			{FVector(4,-432,334),-90,FVector::ZeroVector,0,WWHome::Stool,WWHome::Box(-21,29,-458,-406,290,336)},
			{FVector(340,-470,44),132,FVector::ZeroVector,0,WWHome::Rocker,WWHome::Box(287,378,-509,-415,0,102)},
			{FVector(182,-330,334),160,FVector::ZeroVector,0,WWHome::Rocker,WWHome::Box(127,222,-360,-287,290,392)},
			{FVector(373,-337,46),180,FVector(0,1,0),36,WWHome::Bench,WWHome::Box(351,400,-398,-276,0,78)}};
		Porch(All,WWHome::Wall(true));
		return All;
	}();
	return bBig?Large:Small;
}
const FGXUnit* FGXParlour::Around(const FVector& P) const
{
	for (const auto& U:S->Units) if (U.Kind=="PlayerHouse"&&FVector::DistSquared2D(U.Pos,P)<1000.*1000&&UGenesisSession::HouseHolds(U.Pos,U.Yaw,P,20,U.Big)&&FMath::Abs(P.Z-U.Pos.Z)<900) return &U;
	return nullptr;
}
int32 FGXParlour::Today() const {return int32((S->Time/180+8)/24);}

// ---- what he looks at. Of two things in one line it is the smaller: the candle, not the table it stands on.
FGXParlour::FFound FGXParlour::Look(const FGXUnit& U) const
{
	FFound Got;
	const FVector Seen=C->Camera->GetComponentLocation(),P=WWHome::In(U,Seen),D=FRotator(0,U.Yaw,0).UnrotateVector(C->Camera->GetForwardVector());
	const double Far=FVector::Dist(Seen,Home.Aim)+8;
	auto Try=[&](int32 What,int32 Which,const FBox& B,double Reach)
	{
		const double At=WWHome::Enter(B,P,D),Room=B.GetVolume();
		if (At>=0&&At<FMath::Min(Far,Reach)&&(Got.What<0||Room<Got.Big)) Got={What,Which,Room,P+D*At};
	};
	for (const auto& T:WWHome::Things(U.Big)) Try(T.What,T.Which,T.Box,T.What==WWHome::Darts?345:235);
	const FVector Me=WWHome::In(U,C->GetActorLocation());
	const auto& All=Seats(U.Big);
	for (int32 I=0;I<All.Num();I++) if (FVector::DistSquared2D(Me,All[I].At)<200.*200&&FMath::Abs(Me.Z-90-All[I].At.Z)<130) Try(WWHome::Seat,I,All[I].Box,260);
	if (LampsIn==U.Id) for (int32 I=0;I<Lamps1.Num();I++) if (Lamps1[I].Glow.IsValid()) Try(WWHome::Lamp,I,FBox::BuildAABB(Lamps1[I].In,WWHome::OnWall(Lamps1[I].Its)?FVector(15,15,24):FVector(28,28,24)),260);
	return Got;
}
FString FGXParlour::Says(const FGXUnit& U) const
{
	if (U.Kind!="PlayerHouse"||!Home.Alive()||C->bBuild) return FString();
	const FFound F=Look(U);
	FString Its,Does;
	const FString Opens=GX("Aç","Open","Aç"),Looks=GX("Bax","Look","Bak");
	switch (F.What)
	{
	case WWHome::Candle:case WWHome::Lantern:case WWHome::Lamp:
		Its=F.What==WWHome::Candle?GX("Şam","Candle","Mum"):F.What==WWHome::Lantern?GX("Fənər","Lantern","Fener"):WWHome::OnWall(Lamps1[F.Which].Its)?Lamps1[F.Which].bGlass?GX("Fənər","Lantern","Fener"):GX("Məşəl","Torch","Meşale"):GX("Lampa","Lamp","Lamba");
		Does=Burns(U,F)?GX("Söndür","Put out","Söndür"):GX("Yandır","Light","Yak");break;
	case WWHome::Books:Its=GX("Kitablar","Books","Kitaplar");Does=GX("Oxu","Read","Oku");break;
	case WWHome::Food:Its=F.Which==0?GX("Qab dolabı","Dresser","Büfe"):F.Which==1?GX("Ərzaq rəfi","Food shelf","Erzak rafı"):F.Which==2?GX("Bankalar","Jars","Kavanozlar"):F.Which==3?GX("Kisələr","Sacks","Çuvallar"):GX("Səbət","Basket","Sepet");Does=GX("Bir şey ye","Eat something","Bir şey ye");break;
	case WWHome::Drink:Its=F.Which==0?GX("Su çəlləyi","Water barrel","Su fıçısı"):F.Which==1?GX("Çəllək","Barrel","Fıçı"):F.Which==2?GX("Güyüm","Jug","Güğüm"):GX("Şüşə","Bottle","Şişe");Does=F.Which==0?GX("Su iç","Drink","Su iç"):GX("Bir qurtum iç","Take a sip","Bir yudum iç");break;
	case WWHome::Wash:Its=GX("Vedrə","Bucket","Kova");Does=GX("Əl-üzünü yu","Wash","Elini yüzünü yıka");break;
	case WWHome::Clock:Its=GX("Saat","Clock","Saat");Does=Looks;break;
	case WWHome::Tune:Its=GX("Ukulele","Ukulele","Ukulele");Does=GX("Çal","Play","Çal");break;
	case WWHome::Darts:Its=GX("Dart","Darts","Dart");Does=GX("Nişan al və at","Aim and throw","Nişan al ve at");break;
	case WWHome::Wheel:Its=GX("Cəhrə","Spinning wheel","Çıkrık");Does=GX("İp əyir","Spin rope","İp eğir")+FString::Printf(TEXT("   3 %s"),*Home.Name("Fiber"));break;
	case WWHome::Broom:Its=GX("Süpürgə","Broom","Süpürge");Does=GX("Süpür","Sweep","Süpür");break;
	case WWHome::Tools:Its=GX("Alətlər","Tools","Aletler");Does=GX("Düzəlt","Make something","Bir şey yap");break;
	case WWHome::Block:Its=GX("Kötük","Chopping block","Kütük");Does=GX("Odunu yar","Split wood","Odunu yar")+FString::Printf(TEXT("   1 %s"),*Home.Name("Wood"));break;
	case WWHome::Logs:Its=GX("Odun qalağı","Firewood","Odun yığını");Does=GX("Götür","Take some","Al");break;
	case WWHome::Bag:Its=GX("Çanta","Bag","Çanta");Does=Opens;break;
	case WWHome::Clothes:Its=GX("Çamadan","Suitcase","Bavul");Does=GX("Quru paltar geyin","Put on dry clothes","Kuru giysi giy");break;
	case WWHome::Blanket:Its=GX("Adyal","Blanket","Battaniye");Does=GX("Bürün","Wrap up in it","Sarın");break;
	case WWHome::Shells:Its=GX("Sunqka","Sungka","Sungka");Does=GX("Qabıqları düz","Set the shells","Kabukları diz");break;
	case WWHome::Compass:Its=GX("Kompas","Compass","Pusula");Does=Looks;break;
	case WWHome::Map:Its=GX("Ada xəritəsi","Map of the island","Ada haritası");Does=Looks;break;
	case WWHome::Picture:Its=GX("Şəkil","Drawing","Resim");Does=Looks;break;
	case WWHome::Cards:Its=GX("Kart","Cards","Kâğıt");Does=CardsGoOn()?GX("Oyuna davam et","Go on with the game","Oyuna devam et"):GX("Otur və oyna","Sit down and play","Otur ve oyna");break;
	case WWHome::Seat:
	{
		const int32 Sort=Seats(U.Big)[F.Which].Sort;
		Its=Sort==WWHome::Stool?GX("Kətil","Stool","Tabure"):Sort==WWHome::Bench?GX("Skamya","Bench","Bank"):Sort==WWHome::Rocker?GX("Yırğalanan kreslo","Rocking chair","Sallanan koltuk"):GX("Pilləkən","Steps","Basamaklar");
		Does=bSits?GX("Qalx","Get up","Kalk"):GX("Otur","Sit down","Otur");break;
	}
	default:return FString();
	}
	return Its+TEXT("     E   ")+Does;
}

// ---- E
bool FGXParlour::Use(const FGXUnit& U)
{
	if (U.Kind!="PlayerHouse"||C->bBuild) return false;
	const FFound F=Look(U);
	if (F.What<0) return false;
	if (BusyFor>0||Home.Action>0||Home.IsModal()||Home.Frozen()) return true;
	BusyFor=.35f;
	const FVector At=WWHome::Out(U,F.On);
	auto Hears=[&](const TCHAR* Prefix,int32 Count,const TCHAR* Instead,int32 Others,float Loud){Home.Clatter(Prefix,Count,Instead,Others,At,Loud,1.f,false);};
	auto Tell=[&](const FString& Said,float Long1=4){Home.Feedback(Said);Home.ToastTime=Long1;};
	switch (F.What)
	{
	case WWHome::Seat:if (bSits) Rise();else Sit(U,Seats(U.Big)[F.Which]);break;
	case WWHome::Cards:
	{
		if (!bSits)
		{
			const FVector Me=WWHome::In(U,C->GetActorLocation());
			int32 Near=0;
			for (int32 I=1;I<4;I++) if (FVector::DistSquared2D(Me,Seats(true)[I].At)<FVector::DistSquared2D(Me,Seats(true)[Near].At)) Near=I;
			if (!Sit(U,Seats(true)[Near])) break;
		}
		CardsOpen();break;
	}
	case WWHome::Candle:case WWHome::Lantern:case WWHome::Lamp:Switch(U,F);break;
	case WWHome::Books:
	{
		const FString All[]={
			GX("\"Boş əl odun başında daha tez isinir.\"","\"Empty hands warm faster at the fire.\"","\"Boş el ateş başında daha çabuk ısınır.\""),
			GX("\"Canavar işıqdan çəkinir. Gecə yola fənərsiz çıxma.\"","\"Wolves keep out of the light. Never walk at night without a lantern.\"","\"Kurt ışıktan çekinir. Gece yola fenersiz çıkma.\""),
			GX("\"İsti yeməkdən sonra yara iki dəfə tez sağalır.\"","\"After a hot meal a wound closes twice as fast.\"","\"Sıcak yemekten sonra yara iki kat çabuk kapanır.\""),
			GX("\"Qurudulmuş ət on beş dəqiqə aclığı yavaşıdır.\"","\"Dried meat slows hunger for a quarter of an hour.\"","\"Kurutulmuş et açlığı on beş dakika yavaşlatır.\""),
			GX("\"Çiy ət mədəyə düşməndir. Əvvəl oda tut.\"","\"Raw meat is the stomach's enemy. Hold it over the fire first.\"","\"Çiğ et mideye düşmandır. Önce ateşe tut.\""),
			GX("\"Palçıq olan yerdə su da var: nasos orada işləyir.\"","\"Where there is mud there is water: a pump works there.\"","\"Çamur olan yerde su da vardır: pompa orada çalışır.\""),
			GX("\"Ağac hansı tərəfə əyilirsə, son zərbədən əvvəl o biri tərəfə keç.\"","\"Before the last blow go to the side the tree does not lean to.\"","\"Ağaç hangi yana eğiliyorsa, son vuruştan önce öbür yana geç.\"")};
		Leaf=(Leaf<0?FMath::RandHelper(int32(UE_ARRAY_COUNT(All))):Leaf+1)%int32(UE_ARRAY_COUNT(All));
		Hears(TEXT("page"),3,TEXT("hands_rub"),3,.5f);Tell(All[Leaf],7);break;
	}
	case WWHome::Food:
		if (S->Food>94) {Home.Self("eat.full");Tell(GX("Ac deyilsən","You are not hungry","Aç değilsin"),3);}
		else if (AteDay==Today()) Tell(GX("Bu gün ehtiyatdan yemisən. Qalanı sabaha qalsın","You have eaten from the stores today. Leave the rest for tomorrow","Bugün erzaktan yedin. Kalanı yarına kalsın"));
		else {AteDay=Today();S->Food=FMath::Min(100.f,S->Food+15);Hears(TEXT("eat"),3,nullptr,0,.7f);Tell(GX("Ehtiyatdan bir az yedin   +15","You ate a little from the stores   +15","Erzaktan biraz yedin   +15"));Keep();}
		break;
	case WWHome::Drink:
		if (DrankDay==Today()) {Tell(GX("Bu gün içmisən. Qalanı sabaha qalsın","You had your drink today. Leave the rest for tomorrow","Bugün içtin. Kalanı yarına kalsın"),3);break;} // one for a day, whichever he takes it from: like the larder
		DrankDay=Today();
		Hears(TEXT("drink"),3,TEXT("water_step"),3,.5f);BusyFor=1.2f;
		C->Health=FMath::Min(100.f,C->Health+4);if (F.Which==3) S->Warmth=FMath::Min(100.f,S->Warmth+8);
		Tell(F.Which==3?GX("İçin isindi","It warms you inside","İçin ısındı"):GX("Bir az içdin","You had a drink","Biraz içtin"),3);Keep();
		break;
	case WWHome::Wash:
		if (WashDay==Today()) {Tell(GX("Vedrədə su qalmayıb. Sabah təzəsi olacaq","The bucket is empty. Tomorrow there is fresh water","Kovada su kalmadı. Yarın tazesi olacak"),3);break;}
		WashDay=Today();
		Hears(TEXT("water_step"),3,nullptr,0,.45f);Home.Shed(At+FVector(0,0,6),8,10,FLinearColor(.75f,.85f,.9f),5);BusyFor=.9f;
		Tell(GX("Sərin su səni ayıltdı","The cold water wakes you up","Soğuk su seni kendine getirdi"),3);Keep();
		break;
	case WWHome::Clock:
	{
		const float Now=Home.ClockHour();
		Hears(TEXT("clock_chime"),1,TEXT("chess_clock"),2,.5f);BusyFor=1.5f;
		Tell(FString::Printf(TEXT("%02d:%02d      %s %d"),int32(Now)%24,int32(Now*60)%60,*GX("Gün","Day","Gün"),Today()+1));break;
	}
	case WWHome::Tune:Hears(TEXT("uke"),3,TEXT("tool_touch"),4,.7f);BusyFor=WWLoadSounds(TEXT("uke"),1).IsEmpty()?.6f:4.6f;break;
	case WWHome::Darts:Dart(U);break;
	case WWHome::Wheel:Hears(TEXT("wheel"),2,TEXT("creak"),3,.45f);BusyFor=1.4f;Spin();break;
	case WWHome::Broom:
		Hears(TEXT("broom"),3,TEXT("nox_brush"),9,.45f);BusyFor=.7f;
		Home.Shed(C->GetActorLocation()+C->GetActorForwardVector()*70-FVector(0,0,82),26,9,FLinearColor(.36f,.31f,.25f),4);break;
	case WWHome::Tools:case WWHome::Bag:Hears(TEXT("tool_touch"),4,nullptr,0,.4f);Home.Command(16);break; // the same window as the pack: what hands can make is made there
	case WWHome::Block:
		if (C->Inventory->Add("Wood",-1))
		{
			Hears(TEXT("chop_crack"),4,TEXT("impact_wood_heavy"),5,.7f);Home.Shed(At,16,10,FLinearColor(.5f,.34f,.17f),4);BusyFor=.7f;
			Home.Stow("Branch",2);Tell(FString::Printf(TEXT("+2   %s"),*Home.Name("Branch")),2);
		}
		else {Hears(TEXT("impact_wood_medium"),5,nullptr,0,.4f);Home.Self("lack.Wood");Tell(GX("Yarmağa odun yoxdur","There is no wood to split","Yarılacak odun yok"),3);}
		break;
	case WWHome::Logs:
		if (WoodDay==Today()) {Tell(GX("Bu gün götürmüsən. Qalağa sabah yenə odun qoyacaqsan","You took some today. Tomorrow the stack is full again","Bugün aldın. Yarın yığın yine dolu olur"));break;}
		WoodDay=Today();Home.Stow("Wood",3);C->Sound(C->PickSounds,.7f);Tell(FString::Printf(TEXT("+3   %s"),*Home.Name("Wood")),3);Keep();break;
	case WWHome::Clothes:
		Hears(TEXT("cloth"),3,TEXT("sit"),3,.45f);BusyFor=.8f;
		if (Home.Soaked>.05f) {Home.Soaked=0;Tell(GX("Quru paltar geydin","You are in dry clothes now","Kuru giysi giydin"));}
		else Tell(GX("Paltarın onsuz da qurudur","Your clothes are dry as they are","Giysin zaten kuru"),3);
		break;
	case WWHome::Blanket:
		Hears(TEXT("cloth"),3,TEXT("sit"),3,.45f);BusyFor=.8f;
		if (S->Warmth>96||WarmAge<240) Tell(GX("Onsuz da istidir","You are warm enough","Zaten sıcak"),3);
		else {WarmAge=0;S->Warmth=FMath::Min(100.f,S->Warmth+25);Tell(GX("Adyala büründün, isinirsən","You wrap up in the blanket and get warm","Battaniyeye sarındın, ısınıyorsun"));}
		break;
	case WWHome::Shells:Hears(TEXT("shells"),3,TEXT("domino_tick"),4,.5f);BusyFor=1;Tell(GX("Hər yuvaya yeddi qabıq: sunqka belə başlayır","Seven shells to each hole: that is how sungka begins","Her yuvaya yedi kabuk: sungka böyle başlar"));break;
	case WWHome::Compass:
	{
		const float Turn=FMath::FindDeltaAngleDegrees(float(C->GetControlRotation().Yaw),-90.f); // north is -Y (DrawSeek)
		Hears(TEXT("tool_touch"),4,nullptr,0,.25f);
		Tell(FMath::Abs(Turn)<45?GX("Şimal qabağındadır","North is in front of you","Kuzey önünde"):FMath::Abs(Turn)>135?GX("Şimal arxandadır","North is behind you","Kuzey arkanda"):Turn>0?GX("Şimal sağ tərəfindədir","North is to your right","Kuzey sağında"):GX("Şimal sol tərəfindədir","North is to your left","Kuzey solunda"));break;
	}
	case WWHome::Map:Hears(TEXT("page"),3,TEXT("hands_rub"),3,.4f);Home.Command(25);break;
	case WWHome::Picture:
	{
		const FString All[]={
			GX("Mayak. Gecələr gözüm hələ də onun işığını axtarır","The lighthouse. At night my eyes still look for its light","Deniz feneri. Geceleri gözüm hâlâ onun ışığını arıyor"),
			GX("Nigar. Gülümsəyəndə belə baxır","Nigar. That is how she looks when she smiles","Nigar. Gülümserken böyle bakar"),
			GX("Canavar. Yaxşı ki, yalnız şəkildir","A wolf. Good that it is only a drawing","Kurt. İyi ki yalnızca resim"),
			GX("Dağ keçisi. Qayaya ondan yaxşı dırmaşan yoxdur","A mountain goat. Nobody climbs a rock better","Dağ keçisi. Kayaya ondan iyi tırmanan yok"),
			GX("Cavidan. Üzündən zarafat hələ də oxunur","Javidan. One still sees the joke on his face","Cavidan. Yüzünden şaka hâlâ okunuyor"),
			GX("Dost. Baxanda bilirəm ki, tək deyiləm","A friend. When I look at it I know I am not alone","Dost. Bakınca yalnız olmadığımı biliyorum"),
			GX("Maral balası. Tərpənməsən, qaçmaz","A fawn. Keep still and it does not run","Geyik yavrusu. Kımıldamazsan kaçmaz")};
		Tell(All[FMath::Clamp(F.Which,0,int32(UE_ARRAY_COUNT(All))-1)],5);break;
	}
	}
	return true;
}
// Rope as his hands make it, only without the pack.
void FGXParlour::Spin()
{
	const int32 Has=C->Inventory->CountOf("Fiber");
	if (Has<3) {Home.Self("lack.Fiber");Home.Feedback(FString::Printf(TEXT("%s   %d / 3"),*Home.Name("Fiber"),Has));return;}
	if (!C->Inventory->Add("Fiber",-3)) return;
	Home.Stow("Rope",1);S->Milestones.AddUnique("Rope");S->Did("Rope");
	Home.Feedback(TEXT("+1   ")+Home.Name("Rope"));
}
// Three darts, then they are counted. It goes where he aims, the less surely the farther off he stands.
void FGXParlour::Dart(const FGXUnit& U)
{
	const FVector Seen=C->Camera->GetComponentLocation(),P=WWHome::In(U,Seen),D=FRotator(0,U.Yaw,0).UnrotateVector(C->Camera->GetForwardVector());
	if (D.X>-.05) return;
	if (P.X-70<130) {Home.Feedback(GX("Bir az geri çəkil, sonra at","Step back a little, then throw","Biraz geri çekil, sonra at"));return;}
	const double Off=(P.X-70)*.011;
	const FVector Hit=P+D*((70.5-P.X)/D.X);
	auto Shakes=[&]{return (FMath::FRand()+FMath::FRand()+FMath::FRand()-1.5)*1.6*Off;};
	const double Y=Hit.Y+341+Shakes(),Z=Hit.Z-168+Shakes(),Scale=225.5/24; // the board is 48 cm wide, a real one 451 mm
	if (Thrown>=3) {Thrown=Leg=0;for (auto& T:Stuck) if (T.IsValid()) T->SetVisibility(false);}
	const int32 Got=WWHome::Points(-Y*Scale,Z*Scale); // who looks at it has -Y to his right
	const FVector Board(71,Y-341,Z+168);
	BusyFor=.55f;
	Home.Clatter(TEXT("dart"),3,TEXT("chess_put"),4,WWHome::Out(U,Board),.7f,1,false);
	if (const int32 N=Home.S->Units.IndexOfByPredicate([&](const FGXUnit& X){return X.Id==U.Id;});Home.Bodies.IsValidIndex(N)&&Home.Bodies[N].Body.IsValid()&&FMath::Abs(Y)<34&&FMath::Abs(Z)<34)
	{
		auto& One=Stuck[Thrown];
		AStaticMeshActor* Wall=Home.Bodies[N].Body.Get();
		if (One.IsValid()&&One->GetOwner()!=Wall) {One->DestroyComponent();One.Reset();}
		if (!One.IsValid())
			if (auto* Shape=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Props/FX/Chip_0.Chip_0"),nullptr,LOAD_NoWarn|LOAD_Quiet))
			{
				auto* M=NewObject<UStaticMeshComponent>(Wall);
				M->SetMobility(EComponentMobility::Movable);M->SetStaticMesh(Shape);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetGenerateOverlapEvents(false);M->SetCastShadow(false);
				M->SetupAttachment(Wall->GetStaticMeshComponent());M->RegisterComponent();
				if (auto* Skin=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Props/FX/M_Chip.M_Chip"),nullptr,LOAD_NoWarn|LOAD_Quiet)) {auto* Dyed=UMaterialInstanceDynamic::Create(Skin,M);Dyed->SetVectorParameterValue("Color",FLinearColor(.85f,.25f,.05f));M->SetMaterial(0,Dyed);}
				One=M;
			}
		if (One.IsValid())
		{
			const FVector Half=One->GetStaticMesh()->GetBounds().BoxExtent;
			One->SetRelativeTransform(FTransform(FRotator(12,FMath::FRandRange(-8.f,8.f),0),Board+FVector(5,0,0),FVector(6/FMath::Max(.1,Half.X),.45/FMath::Max(.1,Half.Y),.45/FMath::Max(.1,Half.Z))));
			One->SetVisibility(true);
		}
	}
	Leg+=Got;Thrown++;
	FString Said=FString::Printf(TEXT("%d"),Got);
	if (Thrown>1) Said+=FString::Printf(TEXT("      %s %d"),*GX("cəmi","in all","toplam"),Leg);
	if (Thrown==3&&Leg>Best) {Best=Leg;Keep();Said+=TEXT("      ")+GX("Yeni rekord","A new record","Yeni rekor");}
	else if (Thrown==3) Said+=FString::Printf(TEXT("      %s %d"),*GX("rekord","record","rekor"),Best);
	Home.Feedback(Said);
}

// ---- lamps and candles
bool FGXParlour::Burns(const FGXUnit& U,const FFound& F) const
{
	if (F.What==WWHome::Lamp) return Lamps1.IsValidIndex(F.Which)&&Lamps1[F.Which].Glow.IsValid()&&Lamps1[F.Which].Glow->IsVisible();
	const auto* H=Houses.Find(U.Id);
	return H&&(H->Wicks>>F.Which&1);
}
void FGXParlour::Switch(const FGXUnit& U,const FFound& F)
{
	const bool bOn=!Burns(U,F);
	auto& H=Houses.FindOrAdd(U.Id);
	FVector At=F.On;
	if (F.What==WWHome::Lamp)
	{
		const auto& L=Lamps1[F.Which];
		At=L.In;
		const float Now=Home.Hour();
		const bool bSelf=L.Its!="Rooms"||Now>18.2f||Now<6.3f; // what it does by itself at this hour (HouseTick): wanted so, it goes on by itself
		if (bOn==bSelf) H.Lamps.Remove(WWHome::Spot(L.In));else H.Lamps.Add(WWHome::Spot(L.In),bOn);
		if (auto* Hangs=L.Glow->GetAttachParent()) for (USceneComponent* Of:Hangs->GetAttachChildren()) if (Of&&(Of->ComponentHasTag(L.Its)||Of->ComponentHasTag(WWHome::Was(L.Its)))) Of->SetVisibility(bOn);
	}
	else
	{
		At=WWHome::Tips[F.Which];
		if (bOn) H.Wicks|=1u<<F.Which;else H.Wicks&=~(1u<<F.Which);
		Wick(U,F.Which,bOn);
	}
	const FVector There=WWHome::Out(U,At);
	if (bOn) Home.Clatter(TEXT("match"),3,TEXT("hands_rub"),3,There,.5f,1,false);
	else {Home.Clatter(TEXT("blow"),3,TEXT("hands_rub"),3,There,.4f,1,false);WWPuff(C,There+FVector(0,0,5),FLinearColor(.5f,.5f,.52f,.22f),.12f,3,26);}
	BusyFor=.5f;
	LampLook=0;Keep();
}
void FGXParlour::Wick(const FGXUnit& U,int32 Which,bool bOn)
{
	const int32 N=S->Units.IndexOfByPredicate([&](const FGXUnit& X){return X.Id==U.Id;});
	if (!Home.Bodies.IsValidIndex(N)||!Home.Bodies[N].Body.IsValid()) return;
	AStaticMeshActor* A=Home.Bodies[N].Body.Get();
	const FName Its(*FString::Printf(TEXT("Wick%d"),Which));
	auto Parts=A->GetComponentsByTag(USceneComponent::StaticClass(),Its);
	if (Parts.IsEmpty()&&bOn)
	{
		const bool bBare=Which<3;
		auto* L=NewObject<UPointLightComponent>(A);
		L->SetMobility(EComponentMobility::Movable);
		L->SetupAttachment(A->GetStaticMeshComponent());
		L->SetRelativeLocation(WWHome::Tips[Which]+FVector(0,0,bBare?4:2));
		L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(bBare?4.f:5.f);
		L->SetAttenuationRadius(650);L->SetLightColor(FLinearColor(1,.66f,.36f));L->SetSourceRadius(1.5f);
		L->SetCastShadows(true);
		L->ComponentTags={Its,FName("Lit")}; // Lit: counted with the lamps when their shadows are shared out (GenesisCamp.cpp)
		L->RegisterComponent();
		Parts.Add(L);
		if (auto* Tongue=Home.Model("Flame"))
		{
			auto* M=NewObject<UStaticMeshComponent>(A);
			M->SetMobility(EComponentMobility::Movable);M->SetStaticMesh(Tongue);
			if (auto* Fiery=M->CreateDynamicMaterialInstance(0)) Fiery->SetScalarParameterValue("Seed",7.7f*Which+3);
			M->SetCollisionProfileName("NoCollision");M->SetCastShadow(false);
			M->SetupAttachment(A->GetStaticMeshComponent());
			M->SetRelativeLocation(WWHome::Tips[Which]);M->SetRelativeScale3D(FVector((bBare?4.2:3.2)/FMath::Max(1.,Tongue->GetBounds().BoxExtent.Z*2)));
			M->ComponentTags.Add(Its);
			M->RegisterComponent();
			Parts.Add(M);
		}
	}
	for (auto* Part:Parts) if (auto* Of=Cast<USceneComponent>(Part);Of&&Of->IsVisible()!=bOn) Of->SetVisibility(bOn);
}
// Twice a second: which lamps the house has that he is at, and that they are as he left them. A lamp he has seen to is taken out of the hands of HouseTick by another name.
void FGXParlour::LampTick()
{
	Lamps1.Reset();LampsIn=0;
	const FVector Me=C->GetActorLocation();
	const float Now=Home.Hour();
	for (int32 N=0;N<S->Units.Num()&&N<Home.Bodies.Num();N++)
	{
		const auto& U=S->Units[N];
		if (U.Kind!="PlayerHouse"||!U.Big||!Home.Bodies[N].Body.IsValid()) continue;
		const double Off=FVector::Dist2D(U.Pos,Me);
		if (Off>9500) continue;
		const auto* H=Houses.Find(U.Id);
		const bool bUpper=UGenesisSession::HouseShows(U,Me,false);
		if (Off<1200) LampsIn=U.Id;
		TInlineComponentArray<UPointLightComponent*> All(Home.Bodies[N].Body.Get());
		for (auto* L:All) for (const FName Its:WWHome::LampNames)
		{
			const FName Other=WWHome::Was(Its);
			const bool bMine=L->ComponentHasTag(Other);
			if (!bMine&&!L->ComponentHasTag(Its)) continue;
			const FVector In=WWHome::In(U,L->GetComponentLocation());
			if (LampsIn==U.Id) Lamps1.Add({L,In,Its,Cast<UStaticMeshComponent>(L->GetAttachParent())&&Cast<UStaticMeshComponent>(L->GetAttachParent())->GetStaticMesh()==Home.Model("Lantern")});
			const bool* Wants=H?H->Lamps.Find(WWHome::Spot(In)):nullptr;
			auto* Hangs=L->GetAttachParent();
			if (!Hangs||(!Wants&&!bMine)) continue;
			const bool bSees=Its=="Cellar"||Its=="Below"?UGenesisSession::HouseShows(U,Me,true):Its=="Hatch"?Off<2000:bUpper&&Off<9000;
			for (USceneComponent* Of:Hangs->GetAttachChildren())
			{
				if (!Of||!(Of->ComponentHasTag(Its)||Of->ComponentHasTag(Other))) continue;
				Of->ComponentTags.Remove(Wants?Its:Other);Of->ComponentTags.AddUnique(Wants?Other:Its);
				if (Of==L) {if (Wants) Of->ComponentTags.AddUnique("Lit");else Of->ComponentTags.Remove("Lit");}
				if (const bool bShows=Wants?*Wants&&bSees:bSees&&(Its!="Rooms"||Now>18.2f||Now<6.3f);Of->IsVisible()!=bShows) Of->SetVisibility(bShows);
			}
		}
		for (int32 I=0;I<int32(UE_ARRAY_COUNT(WWHome::Tips));I++) Wick(U,I,H&&(H->Wicks>>I&1)&&Off<5000&&bUpper);
	}
}

// ---- he sits
bool FGXParlour::Sit(const FGXUnit& U,const FSeat& On)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	const auto* W=C->GetWorld();
	if (!PC||!W||bSits||Home.IsModal()||Home.Frozen()||C->bBuild||C->bSwim||C->bMenu||Home.Aboard||Home.Driving>=0) return false;
	const FRotator Lies(0,U.Yaw,0);
	FVector Place=On.At;
	if (On.Slides>0) Place+=On.Along*FMath::Clamp((WWHome::In(U,Home.Aim)-On.At)|On.Along,-On.Slides,On.Slides); // on a bench where he looks
	const FVector Top=U.Pos+Lies.RotateVector(Place);
	Faces=float(FRotator::NormalizeAxis(U.Yaw+On.Face));
	const FVector Way=FRotator(0,Faces,0).Vector();
	From=C->Camera->GetComponentLocation();
	// He himself stands beside it meanwhile, where there is room: so he never gets up inside a table, and a save made now is a good one.
	const auto* Cap=C->GetCapsuleComponent();
	const float R=Cap->GetScaledCapsuleRadius(),Half=Cap->GetScaledCapsuleHalfHeight();
	FCollisionQueryParams Q(NAME_None,false,C);
	bool bPlaced1=false;
	for (const float Side:{0.f,50.f,-50.f,90.f,-90.f,135.f,-135.f,180.f}) for (const double Off:{56.,74.,92.})
	{
		if (bPlaced1) break;
		const FVector Foot=Top+FRotator(0,Faces+Side,0).RotateVector(FVector(Off,0,0));
		FHitResult Under;
		if (!W->LineTraceSingleByChannel(Under,Foot+FVector(0,0,25),Foot-FVector(0,0,95),ECC_Pawn,Q)||Under.bStartPenetrating||Under.ImpactNormal.Z<.75f) continue;
		if (Top.Z-Under.ImpactPoint.Z>(On.Sort==WWHome::Steps?20:62)) continue; // a step down is not where he stood
		const FVector There=Under.ImpactPoint+FVector(0,0,Half+3);
		if (W->OverlapBlockingTestByChannel(There,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(R,Half),Q)) continue;
		if (W->LineTraceTestByChannel(Top+FVector(0,0,62),FVector(Foot.X,Foot.Y,Top.Z+62),ECC_Pawn,Q)) continue; // there is a wall between
		C->SetActorLocation(There,false,nullptr,ETeleportType::TeleportPhysics);
		bPlaced1=true;
	}
	C->GetCharacterMovement()->StopMovementImmediately();
	bRocks=On.Sort==WWHome::Rocker;
	Eye=Top+Way*(bRocks?-5:8)+FVector(0,0,bRocks?74:78);
	Stood=C->GetActorLocation();
	bSits=true;bWent=false;SitsIn=U.Id;Weight=0;Turns=.8f;SatFor=0;Rocks=0;Health1=C->Health;
	Home.Clatter(bRocks?TEXT("creak"):TEXT("sit"),3,TEXT("impact_wood_medium"),5,Top,.4f,1.f,false);
	return true;
}
// A bed: its edge on the side he stands at.
void FGXParlour::SitBed(const FGXUnit& U)
{
	const int32 N=S->Units.IndexOfByPredicate([&](const FGXUnit& X){return X.Id==U.Id;});
	if (!Home.Bodies.IsValidIndex(N)||!Home.Bodies[N].Body.IsValid()) return;
	const auto* M=Home.Bodies[N].Body->GetStaticMeshComponent();
	if (!M||!M->GetStaticMesh()) return;
	const FBox B=M->GetStaticMesh()->GetBoundingBox();
	const FTransform Its=M->GetComponentTransform();
	const FVector Me=Its.InverseTransformPosition(C->GetActorLocation()),Mid=B.GetCenter(),Half=B.GetExtent();
	const bool bLong=Half.X>Half.Y; // one sits on its long side
	const double Sign=(bLong?Me.Y-Mid.Y:Me.X-Mid.X)<0?-1:1;
	FVector Edge=Mid;
	if (bLong) {Edge.Y+=Sign*(Half.Y-20);Edge.X+=FMath::Clamp(Me.X-Mid.X,-Half.X*.45,Half.X*.45);}
	else {Edge.X+=Sign*(Half.X-20);Edge.Y+=FMath::Clamp(Me.Y-Mid.Y,-Half.Y*.45,Half.Y*.45);}
	Edge=Its.TransformPosition(Edge);
	FHitResult Hit;
	FCollisionQueryParams Q(NAME_None,true,C);
	double High=Its.TransformPosition(FVector(Mid.X,Mid.Y,B.Min.Z)).Z+45;
	if (C->GetWorld()->LineTraceSingleByChannel(Hit,Edge+FVector(0,0,Half.Z+20),Edge-FVector(0,0,Half.Z),ECC_Visibility,Q)&&Hit.GetActor()==Home.Bodies[N].Body.Get()) High=FMath::Clamp(double(Hit.ImpactPoint.Z),High-25,High+25);
	const FVector Out=Its.TransformVectorNoScale(bLong?FVector(0,Sign,0):FVector(Sign,0,0));
	FSeat On;
	On.At=WWHome::In(U,FVector(Edge.X,Edge.Y,High));
	On.Face=float(FRotator::NormalizeAxis(Out.Rotation().Yaw-U.Yaw));On.Sort=WWHome::Bed;
	Sit(U,On);
}
void FGXParlour::Rise(bool bAtOnce)
{
	if (bCards) CardsClose();
	if (!bSits) return;
	bSits=false;
	Eye=C->Camera->GetComponentLocation();Weight=bAtOnce?0:1; // from where his eyes are now
	if (bAtOnce) Hide(false);
	else Home.Clatter(TEXT("sit"),3,TEXT("impact_wood_medium"),5,Eye-FVector(0,0,70),.28f,1.15f,false);
}
// His body, arms and tool stand beside the seat: they are not seen from it. What shines goes on shining.
void FGXParlour::Hide(bool bGone)
{
	if (bGone==bHid) return;
	bHid=bGone;
	if (bGone)
	{
		Hid.Reset();
		TInlineComponentArray<UPrimitiveComponent*> All(C.Get());
		for (auto* Of:All) if (!Of->bHiddenInGame) {Of->SetHiddenInGame(true);Hid.Add(Of);}
	}
	else {for (auto& Of:Hid) if (Of.IsValid()) Of->SetHiddenInGame(false);Hid.Reset();}
	if (Home.Shade) Home.Shade->SetCastShadow(!bGone);
}
void FGXParlour::SeatTick(float Dt)
{
	if (bSits)
	{
		SatFor+=Dt;
		if (SatFor<.4f) {Stood=C->GetActorLocation();Health1=C->Health;} // he is let down the last centimetres
		const bool bThere=S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Id==SitsIn;});
		const bool bWalks=!bCards&&(!C->GetLastMovementInputVector().IsNearlyZero(.05)||C->bJumpHeld||FVector::DistSquared(C->GetActorLocation(),Stood)>15.*15);
		if (!bThere||!Home.Alive()||Home.Title>0||Home.Sleep>0||Home.bFilm||C->bSwim) {Rise(true);return;}
		if (C->bMenu&&bCards) CardsClose();
		if ((SatFor>.4f&&bWalks)||C->bBuild||C->Slide>0||C->Health<Health1-.5f) Rise();
		else
		{
			Health1=C->Health;
			if (Home.Covered) S->Warmth=FMath::Min(100.f,S->Warmth+Dt*.6f); // a roof, a seat and a moment's rest: slow, but it helps
		}
	}
	Weight=FMath::FInterpConstantTo(Weight,bSits?1.f:0.f,Dt,bSits?1.7f:2.6f);
	Hide(bSits?Weight>.12f:Weight>.35f);
	if (Weight<=0) return;
	auto* PC=Cast<APlayerController>(C->GetController());
	if (bSits&&PC&&(Turns-=Dt)>0) PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(),FRotator(-9,Faces,0),Dt,5.5f)); // to the table, or away from the wall; then he looks where he likes
	FVector Now=Eye;
	if (bSits&&bRocks&&Weight>=1)
	{
		const float Before=FMath::Sin(Rocks);
		Rocks+=Dt*2.2f;
		if (UWWUserSettings::Get()->bHeadBob) Now+=FRotator(0,Faces,0).Vector()*4.5*FMath::Sin(Rocks)-FVector(0,0,1.2)*(1-FMath::Cos(Rocks*2))*.5;
		if ((Before<0)!=(FMath::Sin(Rocks)<0)) Home.Clatter(TEXT("rocker"),4,TEXT("creak"),3,Eye-FVector(0,0,80),.13f,1.f,false);
	}
	C->Camera->SetWorldLocation(FMath::Lerp(bSits?From:C->Camera->GetComponentLocation(),Now,double(FMath::SmoothStep(0.f,1.f,Weight))));
}

// ---- every frame
// The hands of the clock on the bookcase, in the house whose lamps are looked after: the one he is in or stands before. They go by leaps of a sixth of a minute, too small to be seen.
void FGXParlour::Hands()
{
	const int32* At=LampsIn?S->Index.Find(LampsIn):nullptr;
	const float Now=Home.ClockHour();
	if (!At||!Home.Bodies.IsValidIndex(*At)||!Home.Bodies[*At].Body.IsValid()||(HandsIn==LampsIn&&FMath::Abs(Now-HandsAt)<1.f/360)) return;
	bool bFound=false;
	for (UActorComponent* One:Home.Bodies[*At].Body->GetComponents())
	{
		auto* M=Cast<UStaticMeshComponent>(One);
		const bool bHour=M&&M->ComponentHasTag("ClockHour");
		if (!bHour&&!(M&&M->ComponentHasTag("ClockMinute"))) continue;
		M->SetRelativeRotation(FRotator(bHour?-30.*FMath::Fmod(Now,12.f):-360.*FMath::Frac(Now),0,0)); // both point at twelve, and he sees them from +Y
		bFound=true;
	}
	if (bFound) {HandsIn=LampsIn;HandsAt=Now;}
}
void FGXParlour::Tick(float Dt)
{
	if (!C||!S||!Home.bPlaced) return;
	Dt=FMath::Min(Dt,.1f);
	if (S->Parlour!=Kept) Read(); // another save was opened
	BusyFor=FMath::Max(0.f,BusyFor-Dt);WarmAge+=Dt;CreakAge+=Dt;
	if ((LampLook-=Dt)<=0) {LampLook=.5f;LampTick();}
	Hands();
	SeatTick(Dt);
	CardsTick(Dt);
	if ((TickIn-=Dt)<=0) // the clock on the bookcase is heard in its room
	{
		TickIn+=1;if (TickIn<0) TickIn=1;
		if (const auto* U=LampsIn?S->Units.FindByPredicate([&](const FGXUnit& X){return X.Id==LampsIn;}):nullptr)
			if (const FVector P=WWHome::In(*U,C->GetActorLocation());P.X>65&&P.X<401&&P.Y>-531&&P.Y<-150&&P.Z>0&&P.Z<260) Home.Clatter(TEXT("clock_tick"),2,TEXT("chess_clock"),2,WWHome::Out(*U,FVector(102,-508,100)),.12f,1.f,false);
	}
}
bool FGXParlour::OnBed() const {return bSits&&S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Id==SitsIn&&U.Kind=="Bed";});}
bool FGXParlour::Key(int32 Which)
{
	if (bCards)
	{
		if (Which==13||Which==14) return false; // saving and the frame counter are the game's own
		CardsKey(Which);
		return true;
	}
	if (!bSits||Home.IsModal()||Home.Frozen()||Home.MapUp>.01f||Home.NoteUp>.01f) return false;
	if (Which==17) {Rise();return false;}
	if (Which==20||Which==2||Which==18||Which==19) return true; // nothing is struck or taken down from a stool
	if (Which!=1||Home.Pickup>=0) return false;
	const auto* U=Home.Target();
	const bool bHouse=U&&U->Kind=="PlayerHouse";
	if (OnBed()&&Home.BedTime()&&(!U||U->Kind=="Bed")) {S->HomeBed=SitsIn;Home.LieDown();return true;} // it has grown late while he sat there: he need not get up to lie down
	if (U&&!bHouse&&(U->Kind!="Bed"||Home.BedTime())) return false; // a chest within reach is opened from where he sits
	const FFound F=bHouse?Look(*U):FFound();
	if (F.What>=0&&F.What!=WWHome::Seat) Use(*U);
	else if (bHouse&&F.What<0&&Home.HouseDoor(*U)>=0) return false;
	else Rise();
	return true;
}
bool FGXParlour::Draw(AWWHUD& H)
{
	if (bCards&&Weight>.8f) {CardsDraw(H);return true;}
	const bool bLate=OnBed()&&Home.BedTime();
	if (bSits&&!bCards&&Weight>=1&&(SatFor<8||bLate)&&H.Canvas&&!Home.IsModal()&&!Home.Frozen())
	{
		const float K=H.Canvas->SizeY/1080.f,W=H.Canvas->SizeX/K;
		FGXPaint(H,W,K).Hints(WWKeySays("Take")+TEXT("  ")+(bLate?GX("səhərə qədər yat","sleep until morning","sabaha kadar uyu"):GX("qalx","get up","kalk")),W/2,940);
	}
	return false;
}

// ---- underfoot
bool FGXParlour::Step(const FVector& Foot,float Loud,int32 Gait)
{
	const auto* U=S?Around(Foot):nullptr;
	if (!U) return false;
	const FVector P=WWHome::In(*U,Foot);
	const bool bIn=UGenesisSession::InRoom(*U,Foot+FVector(0,0,4));
	const bool bBetween=!bIn&&U->Big&&P.Z<-8&&P.Z>-440&&P.X>-470&&P.X<401&&P.Y>-545&&P.Y<545; // on the way down to the cellar he is in no room
	const double High=Foot.Z-UGenesisSession::HouseFloor(*U,Foot+FVector(0,0,4)); // over the floor of its room: he is on a stair, or on something that stands there
	if (!bIn&&!bBetween&&(P.X<WWHome::Wall(U->Big)||P.X>WWHome::Wall(U->Big)+275||P.Z>60||P.Z<-75||(P.X>WWHome::Wall(U->Big)+182&&FMath::Abs(P.Y)>66))) return false; // beside the porch it is ground again
	auto On=[&](double X0,double X1,double Y0,double Y1){return P.X>X0&&P.X<X1&&P.Y>Y0&&P.Y<Y1;};
	const bool bUp=U->Big&&P.Z>280,bBelow=P.Z<-200,bStair=bBetween||(bIn&&High>13);
	const bool bRug=bIn&&!bStair&&U->Big&&(bUp?On(-79,79,-389,-151):!bBelow&&(On(309,381,-48,48)||On(88,248,32,269)||On(-310,-182,90,290)||On(115,348,-431,-266)));
	const bool bStone=bIn&&(bBelow?!bStair:!bUp&&High<13&&(U->Big?On(-400,-210,-529,-269):On(-230,-54,-242,-58)));
	static const TCHAR* const Gaits[]={TEXT("walk"),TEXT("run"),TEXT("jump")};
	auto Sounds=[&](const TCHAR* Ground,float Much,float High1)
	{
		if (const auto* Set=C->Steps.Find(*FString::Printf(TEXT("%s_%s"),Ground,Gaits[FMath::Clamp(Gait,0,2)]));Set&&Set->List.Num()) C->Foot(Set->List,Foot,Loud*Much,High1);
	};
	C->Underfoot=bStone?"rock":"wood";
	if (bStone) {Sounds(TEXT("rock"),.8f,bBelow?.92f:1.f);return true;}
	if (bRug)
	{
		if (const auto* Soft=C->Steps.Find("carpet");Soft&&Soft->List.Num()) C->Foot(Soft->List,Foot,Loud*(Gait==2?1.3f:Gait?1.f:.8f),Gait==2?.86f:1.f);
		else Sounds(TEXT("wood"),.3f,.78f); // not brought in yet: the boards, from under the rug
		return true;
	}
	Sounds(TEXT("wood"),bStair?.95f:.85f,bStair?1.06f:bUp?.95f:1.f);
	// Some boards are loose, always the same ones; the stair gives a little more often.
	const uint32 Board=HashCombine(GetTypeHash(FMath::FloorToInt32(P.X/45)),HashCombine(GetTypeHash(FMath::FloorToInt32(P.Y/70)),uint32(FMath::FloorToInt32((P.Z+600)/40))));
	if (CreakAge>1.6f&&Board%(bStair?5:11)==0)
	{
		CreakAge=0;
		Home.Clatter(TEXT("board"),5,TEXT("creak"),3,Foot,Loud*(bStair?.42f:.34f),1.f,false);
	}
	return true;
}

// ---- the save: "1|best darts, day of the larder, of the wood, of the drink, of the bucket|house wicks x,y,z,on x,y,z,on|house ..."
void FGXParlour::Keep()
{
	FString Text=FString::Printf(TEXT("1|%d %d %d %d %d"),Best,AteDay,WoodDay,DrankDay,WashDay);
	for (const auto& H:Houses)
	{
		if (!H.Value.Wicks&&H.Value.Lamps.IsEmpty()) continue;
		Text+=FString::Printf(TEXT("|%d %u"),H.Key,H.Value.Wicks);
		for (const auto& L:H.Value.Lamps) Text+=FString::Printf(TEXT(" %d,%d,%d,%d"),L.Key.X,L.Key.Y,L.Key.Z,L.Value?1:0);
	}
	S->Parlour=Kept=Text;
}
void FGXParlour::Read()
{
	Kept=S->Parlour;
	Houses.Reset();Best=0;AteDay=WoodDay=DrankDay=WashDay=-1;Thrown=Leg=0;LampLook=0;WarmAge=1000;
	TArray<FString> Parts,Words,Four;
	Kept.ParseIntoArray(Parts,TEXT("|"),false);
	if (Parts.Num()<2||Parts[0]!=TEXT("1")) return; // an older save has nothing here
	Parts[1].ParseIntoArrayWS(Words);
	if (Words.Num()>2) {Best=FCString::Atoi(*Words[0]);AteDay=FCString::Atoi(*Words[1]);WoodDay=FCString::Atoi(*Words[2]);}
	if (Words.Num()>4) {DrankDay=FCString::Atoi(*Words[3]);WashDay=FCString::Atoi(*Words[4]);}
	for (int32 I=2;I<Parts.Num();I++)
	{
		Parts[I].ParseIntoArrayWS(Words);
		if (Words.Num()<2) continue;
		auto& H=Houses.FindOrAdd(FCString::Atoi(*Words[0]));
		H.Wicks=uint32(FCString::Atoi(*Words[1]))&63;
		for (int32 L=2;L<Words.Num();L++) if (Words[L].ParseIntoArray(Four,TEXT(","))==4) H.Lamps.Add(FIntVector(FCString::Atoi(*Four[0]),FCString::Atoi(*Four[1]),FCString::Atoi(*Four[2])),FCString::Atoi(*Four[3])!=0);
	}
}
#undef GX
