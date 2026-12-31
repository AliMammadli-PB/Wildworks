#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "GenesisTables.h"
#include "GenesisCards.h"
#include "GenesisBuilder.h"
#include "GenesisLearn.h"
#include "GenesisFelt.h"
#include "GenesisLobby.h"
#include "GenesisNeeds.h"
#include "WWDiary.h"
#include "WWLoading.h"
#include "PipelineStateCache.h"
#include "TextureResource.h"
#include "Engine/LevelStreaming.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWIsland.h"
#include "WWStream.h"
#include "WWText.h"
#include "GenesisPaint.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Kismet/GameplayStatics.h"

// A bed's own colour on the compass.
FLinearColor DepositTint(FName Item)
{
 return Item=="Clay"?FLinearColor(.62f,.2f,.09f):Item=="Coal"?FLinearColor(.02f,.02f,.025f):Item=="CopperOre"?FLinearColor(.08f,.5f,.34f):Item=="IronOre"?FLinearColor(.42f,.1f,.05f):Item=="Oil"?FLinearColor(.16f,.08f,.36f):Item=="Quartz"?FLinearColor(.78f,.62f,.74f):Item=="Sulfur"?FLinearColor(.72f,.58f,.05f):Item=="Salt"?FLinearColor(.82f,.84f,.86f):Item=="Sand"?FLinearColor(.66f,.52f,.3f):Item=="Titanium"?FLinearColor(.2f,.27f,.36f):FLinearColor(.45f,.45f,.42f);
}
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
void UGenesisSession::Click(float X,float Y,float W)
{
	if(Faint>0)return;
	if(C->bOwuiOpen||!WWKeyWait.IsNone())return;
	if(Lobby->NoticeClick(X,Y))return;
	if(Lobby->EdgeClick(X,Y))return;
	if((Title||C->bMenu)&&TapClick(X,Y))return;
	if(bLobby){Lobby->Click(X,Y);return;}
	if(bOpens)return;
	if(Title && !C->bMenu){TitleClick(X,Y,W);return;}
	if(bSlots){SlotClick(X,Y,W);return;}
	if(Dead>0){DeadClick(X,Y,W);return;}
	if(C->bMenu){MenuClick(X,Y,W);return;}
	if(bLedger){LedgerClick(X,Y,W);return;}
	if(Learning()){Lore->Click(X,Y);return;}
	if(C->bPack&&ChestOpen){ChestClick(X,Y,W);return;}
	if(C->bPack&&!ShowSuit){CraftClick(X,Y,W);return;}
	if(C->bBuild&&Building.IsNone())
	{
		Builder->MenuClick(X,Y,W);
		return;
 }
 if(X>W-765 && X<W-45)
	{
		if(Y>=180 && Y<180+8*87)Option(int32(Y-180)/87);
		if(Y>900&&Y<977)Command(3);
		return;
	}
	if(C->bPack)
	{
		for(int I=0;I<12;I++)
		{
			const float SX=W*(.5+(-36.56+11.04*(I%4))/92.);
			const float SY=540-W*(8.28-9.2*(I/4))/92.;
			if(FMath::Abs(SX-X)<W*.058&&FMath::Abs(SY-Y)<W*.05)
			{
				const int N=BagPage*12+I;
				Selected=C->Inventory->GetStacks().IsValidIndex(N)&&Selected!=N?N:-1;
				Spin=0;return;
			}
		}
		Selected=-1;
	}
}
// The same picture and line as while the map loads (Wildworks.cpp), which ends at 85 %. Nothing on it that a player has no use for: no counts and no names of what is being loaded.
void UGenesisSession::DrawLoading(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	if (Forest) P.Picture(Forest,FBox2D(FVector2D(0,0),FVector2D(W,1080)));else P.Box(0,0,W,1080,Hex(0x0B1114));
	P.Down(0,W,660,1080,Hex(0x060A10,0),Hex(0x060A10,.88f));
	if (Wolf) P.Picture(Wolf,FBox2D(FVector2D(96,892),FVector2D(180,976)));
	int32 Total=0,Loaded=0;
	for (const ULevelStreaming* Stream:C->GetWorld()->GetStreamingLevels()) if (Stream&&Stream->ShouldBeLoaded()) {++Total;Loaded+=Stream->IsLevelLoaded();}
	// One way from 1 to 100: the map's load ends at 50, the land round the player arrives until 56, the picture is made ready until 100. The bar runs after it and never stands quite still.
	const double Now1=FPlatformTime::Seconds();
	const float Pace=float(FMath::Min(Now1-LoadSeen,.1)),Goal1=bOpens?.5f+.5f*ReadyShare:bGetsReady?.56f+.44f*ReadyShare:.5f+.06f*(Total>0?float(Loaded)/Total:FMath::Min(PlaceWait/1.5f,1.f));
	LoadSeen=Now1;
	LoadShown=FMath::Max(LoadShown,.5f);
	if (Goal1>LoadShown) LoadShown=FMath::Min(Goal1,LoadShown+(Goal1-LoadShown)*3*Pace+.03f*Pace);
	P.Write(bGetsReady||bOpens?GX("Görüntü hazırlanır","Preparing the picture","Görüntü hazırlanıyor"):GX("Yüklənir","Loading","Yükleniyor"),204,934,24,Text);
	P.Write(FString::Printf(TEXT("%d %%"),FMath::RoundToInt(100*LoadShown)),W-96,934,24,Text,nullptr,2);
	P.Box(96,1000,W-192,4,FLinearColor(1,1,1,.14f));P.Box(96,1000,(W-192)*LoadShown,4,Copper);
	const double Waited=(bGetsReady||bOpens)&&ReadyFrom>0?Now1-ReadyFrom:0;
	if (Waited>5) P.Write(bOpens?GX("İlk açılışda bir az uzun çəkir","The first time takes a little longer","İlk açılış biraz uzun sürer")
		:GX("Xəritə, kölgələr və işıq hazırlanır. Bir-iki dəqiqə çəkə bilər","The land, the shadows and the light are made ready. It may take a minute or two","Harita, gölgeler ve ışık hazırlanıyor. Bir iki dakika sürebilir"),96,1040,18,Smoky);
	if (Waited<=(bOpens?20:90)) return; // the same as TitlePass and MayPass in GenesisReady.cpp
	const FString Skip=GX("Gözləmədən davam et","Go on without waiting","Beklemeden devam et");
	P.Write(Skip,W-96,1040,18,Smoky,nullptr,2);P.Cap(TEXT("Enter"),W-108-P.Long(Skip,18),1040,true,28);
}
// Boxes and words in units of a screen 1080 high.
struct FGXHudPen
{
	AWWHUD& H;float K;
	void Box(float X,float Y,float Width,float Height,FLinearColor Color) const {H.DrawRect(Color,X*K,Y*K,Width*K,Height*K);}
	void Print(const FString& V,float X,float Y,FLinearColor Col,float Size=1.f) const {H.Text(V,X,Y,Col,FMath::Max(.82f,Size));}
};
// The first ten seconds: the eyes open, and the title of the story stands between two bars.
void UGenesisSession::DrawWaking(const FGXHudPen& Pen,float W)
{
	using namespace GXC;
	if(bLying)
	{
		// The eyes open on the wood. Without the film they stay shut a little longer.
		const float Shut=FilmShut>0?FilmShut:FilmAt>0?.22f:1.2f;
		if(FilmShut>=0)Pen.Box(0,0,W,1080,FLinearColor(0,0,0,1-FMath::SmoothStep(0.f,Shut,StandUp-Intro)));
		return;
	}
	float Age=10-Intro;
	Pen.Box(0,0,W,1080,FLinearColor(0,0,0,1-FMath::SmoothStep(.6f,2.8f,Age)));
	float Border=540*(1-FMath::SmoothStep(.6f,3.f,Age)) + 72*FMath::SmoothStep(0.f,3.f,Age)*(1-FMath::SmoothStep(8.f,10.f,Age));
	Pen.Box(0,0,W,Border,Ink);Pen.Box(0,1080-Border,W,Border,Ink);
	if(Age>3)
	{
		Pen.Print(TEXT("G E N E S I S     /     01"),80,712,Copper,1.1f);
		if(Age>4) Pen.Print(GX("Atmosferdə naməlum çirklənmə","Unknown atmospheric contamination","Bilinmeyen atmosfer kirliliği"),80,761,Text,1.2f);
		if(Age>6) Pen.Print(GX("Rabitə kəsilib. Şəbəkə deaktivdir.","Signal lost. Network offline.","Sinyal yok. Ağ devre dışı."),80,805,Text);
	}
	Pen.Print(GX("Enter    Keç","Enter    Skip","Enter    Atla"),W-212,1015,Muted,.84f);
}
// What he wears, and what else can be made, beside his figure.
void UGenesisSession::DrawSuit(const FGXHudPen& Pen,float W)
{
	using namespace GXC;
	float X=W-765;
	Pen.Box(X-20,0,785,1080,Ink);
	Pen.Box(X-20,0,4,1080,Copper);
	Pen.Print(TEXT("GENESIS    /    01"),X+16,43,Green,.84f);
	Pen.Print(GX("Hazırlama","Craft","Üretim"),X+14,85,Text,1.85f);
	auto& List=Recipes;
	for(int I=0;I<8 && List.IsValidIndex(I+8*Page);I++)
	{
		auto& D=S->Catalog->Entries[List[I+8*Page]];
		float Y=180+I*87;
		bool OK=CanMake(D);
		Pen.Box(X,Y,721,81,Soft);
		Pen.Box(X,Y,4,81,OK?Green:Muted);
		Pen.Print(FString::Printf(TEXT("%02d"),I+1),X+20,Y+22,OK?Green:Muted,1.12f);
		Pen.Print(Name(D.Item),X+83,Y+9,Text,1.02f);
		if(D.Power)Pen.Print(FString::Printf(TEXT("%+.0f kW"),D.Power),X+565,Y+9,D.Power>0?Green:Copper,.85f);
		Pen.Print(Cost(D),X+83,Y+44,OK?Green:Muted,.76f);
	}
	Pen.Print(FString::Printf(TEXT("C   /   %d   —   %d     >"),Page+1,(List.Num()+7)/8),X+21,922,Copper);
	Pen.Print(GX("1–8   Seç       Esc   Menyu","1–8   Select       Esc   Menu","1–8   Seç       Esc   Menyu"),X+21,995,Muted,.86f);
	Pen.Box(38,44,390,66,Ink);
	Pen.Print(GX("Geyim","Suit","Giysi"),60,58,Copper,1.25);
	if(C->bPack)
	{
		const auto& Bag=C->Inventory->GetStacks();
		for(int I=0;I<12&&!ShowSuit;I++)
		{
			const int N=BagPage*12+I;if(!Bag.IsValidIndex(N))continue;
			float SX=W*(.5+(-36.56+11.04*(I%4))/92.),SY=540-W*(8.28-9.2*(I/4))/92.+W*.029;
			Pen.Box(SX-W*.049,SY,W*.098,29,Ink);
			Pen.Print(FString::Printf(TEXT("%s  ×%d"),*Name(Bag[N].Item),Bag[N].Count),SX-W*.046,SY+4,N==Selected?Copper:Text,.72f);
		}
		if(!ShowSuit&&Bag.IsEmpty())Pen.Print(WWT(TEXT("empty")),W*.24,512,Muted,1.3f);
		Pen.Box(38,940,X-78,95,Ink);
		Pen.Print(GX("V   Geyim       F   Növbəti cib       R   Fırlat","V   Suit       F   Next pocket       R   Rotate","V   Giysi       F   Sonraki cep       R   Döndür"),60,951,Text,.87f);
		if(Bag.IsValidIndex(Selected))
			Pen.Print(Name(Bag[Selected].Item)+GX("     E   Götür     G   Yerə at","     E   Equip     G   Drop","     E   Kuşan     G   Bırak"),60,990,Green,.88f);
	}
}
// The air he has left under water.
void UGenesisSession::DrawBreath(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	if(C->bSwim&&C->Breath<.985f) // the air he has left; it comes back at the surface
	{
		FGXPaint P(H,W,K);
		const FLinearColor Tone=C->Breath<.3f?GXC::Red:GXC::Text;
		P.Write(GX("Hava","Air","Hava"),W/2,752,20,Tone,TEXT("SemiBold"),1); // under the line of the crosshair
		P.Box(W/2-122,770,244,12,GXC::Hex(0x05090B,.6f));
		P.Box(W/2-120,772,240*C->Breath,8,Tone);
	}
}
// What the crosshair is on, and what can be done with it: as a picture, or as words in Msg.
// A thing on the ground: its picture, how many lie there, and whether they fit in.
void UGenesisSession::DrawPickup(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	const auto Kind=Items[Pickup].Kind;
	FGXPaint P(H,W,K);
	P.Box(W/2-58,593,116,70,GXC::Panel);P.Cap(WWKeySays("Take"),W/2-46,628);
	Icon(H,Kind,W/2+20,628,58,K);
	const int32 Lies=Items[Pickup].Count,Free=Kind=="Bag"?1:RoomFor(Kind);
	if(Lies>1)P.Write(FString::Printf(TEXT("×%d"),Lies),W/2+68,628,24,GXC::Text,TEXT("SemiBold"));
	if(Kind=="Leaf"&&Items[Pickup].Id>0&&RoomFor("Fiber")>=2){Icon(H,"Fiber",W/2+146,628,50,K);P.Write(TEXT("×2"),W/2+176,628,24,GXC::Text,TEXT("SemiBold"));} // stripped on the spot
	if(Free<(Items[Pickup].Id<0?1:Lies)) // seen before the hand goes out
	{
		H.DrawRect(GXC::Red,(W/2-58)*K,663*K,116*K,3*K);
		H.Middle(GX("Çanta doludur","The pack is full","Çanta dolu"),W/2,672,GXC::Red,1.f);
	}
	if (Kind=="Bag") if (const auto* Left=S->Drops.FindByPredicate([&](const FGXUnit& U){return U.Id==-Items[Pickup].Id;})) H.Middle(WhoseBag(*Left),W/2,572,GXC::Text,.95f);
}
// A machine or a piece of a house: what it does just now, and its keys.
void UGenesisSession::SaysUnit(AWWHUD& H,float W,float K,FGXUnit* U,FString& Msg)
{
	using namespace GXC;
	Msg=Name(U->Kind)+(S->Def(U->Kind)->Group=="Build"&&(U->Kind=="Base"||U->Kind=="Wall"||U->Kind=="Window"||U->Kind=="Floor"||U->Kind=="Roof"||U->Kind=="Stairs"||U->Kind=="Lamp"||U->Kind=="Platform"||U->Kind=="Ramp"||U->Kind=="Pole"||U->Kind=="Tower"||U->Kind=="Socket"||UGenesisSave::Packs(U->Kind))?FString():TakesE(*U))+GX("     X   Sök","     X   Take down","     X   Sök");
	if(U->Kind=="DronePort"&&S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind=="Air"&&L.From==U->Id;}))Msg+=GX("   (əvvəl dron, sonra meydança)","   (the drone first, then the port)","   (önce dron, sonra istasyon)");
	if(U->Kind=="DronePort"&&U->Live)Msg+=TEXT("     ")+WWKeySays("Photo")+GX("   Kameralı dron","   Camera drone","   Kameralı dron");
	if(U->Kind=="PlayerHouse")Msg=HouseSays(*U);
	if(U->Kind=="Bench")Msg=Name(U->Kind)+GX("     E   Hissə düzəlt     X   Sök","     E   Make parts     X   Take down","     E   Parça yap     X   Sök");
	if(U->Kind=="Kiln")Msg=Name(U->Kind)+GX("     E   Aç     X   Sök","     E   Open     X   Take down","     E   Aç     X   Sök");
	if(U->Kind=="Kiln")
	{
		if(S->Starved(*U))Msg=Name(U->Kind)+GX("     Yanacaq yoxdur     E   Aç","     No fuel     E   Open","     Yakıt yok     E   Aç");
		if(const int32 In=FMath::Max(S->InKiln(*U),U->Live?1:0))Msg=Name(U->Kind)+FString::Printf(TEXT("     %s %d   %.0f %%"),*Name(U->Recipe),In,100*U->Progress/UGenesisSave::SmeltSeconds)+GX("     E   Aç","     E   Open","     E   Aç");
		if(!U->Output.IsEmpty())Msg=Name(U->Kind)+GX("     Hazırdır: ","     Done: ","     Hazır: ")+Name(U->Output[0].Item)+FString::Printf(TEXT(" %d"),U->Output[0].Count)+GX("     E   Aç","     E   Open","     E   Aç");
	}
	if(UGenesisSave::Lights(U->Kind))Msg=LightSays(*U);
	if(U->Kind=="Bed"&&!BedTime())Msg=Name(U->Kind)+GX("     E   Otur, yatmaq axşam olar     X   Sök","     E   Sit down, sleep comes at night     X   Take down","     E   Otur, uyku akşam olur     X   Sök");
	else if(U->Kind=="Bed")Msg=Name(U->Kind)+GX("     E   Səhərə qədər yat     X   Sök","     E   Sleep until morning     X   Take down","     E   Sabaha kadar uyu     X   Sök");
	if(U->Kind=="Campfire")
	{
		const int All=UGenesisSave::Burning(*U),Left=U->Rained?All/2:All;
		Msg=Name(U->Kind)+FString::Printf(TEXT("   %d:%02d"),Left/60,Left%60)+GX("     E   Yanacaq və ya ət qoy     X   Sök","     E   Add fuel or meat     X   Take down","     E   Yakıt veya et koy     X   Sök");
		bool Cooks=false;
		for(FName Raw:{FName("Meat"),FName("Fish")})if(const int32 N=WWStacks::Count(U->Input,Raw)){Msg+=FString::Printf(TEXT("     %s %d"),*Name(Raw),N)+(Cooks?FString():FString::Printf(TEXT("   %.0f %%"),100*U->Progress/UGenesisSave::CookSeconds));Cooks=true;}
		if(Cooks&&!U->Live)Msg+=GX("   yanmır, yanacaq qoy","   not burning, add fuel","   yanmıyor, yakıt koy");
		if(!U->Output.IsEmpty())Msg=Dishes(*U);
		else if(Cooks)Msg+=TEXT("     ")+Builder->Digit(2)+GX("   Geri götür","   Take back","   Geri al");
	}
	const auto& Def=*S->Def(U->Kind);
	if(U->Kind=="Switch")Msg=Name(U->Kind)+(U->Open?GX("     E   Qoş","     E   Switch on","     E   Aç"):GX("     E   Söndür","     E   Switch off","     E   Kapat"))+GX("     X   Sök","     X   Take down","     X   Sök");
	if(U->Kind=="Trap")Msg=Name(U->Kind)+(U->Output.IsEmpty()?FString::Printf(TEXT("   %.0f %%"),100*U->Progress/UGenesisSave::TrapSeconds)+(U->Calm<1?GX("   maşınlar heyvanları qorxudur","   machines near by scare the game away","   yakındaki makineler hayvanları ürkütüyor"):FString()):FString::Printf(TEXT("   %s %d"),*Name("Meat"),WWStacks::Count(U->Output,"Meat"))+GX("     E   Götür","     E   Take","     E   Al"))+GX("     X   Sök","     X   Take down","     X   Sök");
	if(U->Kind=="SaltRack")
	{
		const int32 Done=WWStacks::Count(U->Output,"DriedMeat"),Raw=WWStacks::Count(U->Input,"Meat")+WWStacks::Count(U->Input,"Fish"),Salted=WWStacks::Count(U->Input,"Salt");
		Msg=Done?Name("DriedMeat")+FString::Printf(TEXT("   %d"),Done)+GX("     E   Götür     X   Sök","     E   Take     X   Take down","     E   Al     X   Sök"):Name(U->Kind)+FString::Printf(TEXT("   %s %d   %s %d   "),*Name("Meat"),Raw,*Name("Salt"),Salted)+(Raw&&Salted?FString::Printf(TEXT("%.0f %%"),100*U->Progress/UGenesisSave::DrySeconds):FString())+GX("     E   Ət və duz qoy     X   Sök","     E   Add meat and salt     X   Take down","     E   Et ve tuz koy     X   Sök");
	}
	if(U->Kind=="FishTrap")Msg=Name(U->Kind)+(U->Output.IsEmpty()?FString::Printf(TEXT("   %.0f %%"),100*U->Progress/UGenesisSave::FishSeconds)+(U->Calm<1?GX("   yaxındakı səbətlər balığı bölüşür","   the baskets near by share the fish","   yakındaki sepetler balığı paylaşıyor"):FString()):FString::Printf(TEXT("   %s %d"),*Name("Fish"),WWStacks::Count(U->Output,"Fish"))+GX("     E   Götür","     E   Take","     E   Al"))+GX("     X   Sök","     X   Take down","     X   Sök");
	if(U->Kind=="Windmill")Msg=Name(U->Kind)+FString::Printf(TEXT("   %.1f / %.0f kW"),Def.Power*S->Gale(*U),Def.Power)+(U->Calm<1?GX("   qonşu turbin küləyi kəsir","   a turbine near by takes its wind","   yakındaki türbin rüzgârı kesiyor"):FString())+GX("     X   Sök","     X   Take down","     X   Sök");
	if(U->Kind=="Solar")Msg=Name(U->Kind)+FString::Printf(TEXT("   %.1f / %.0f kW"),Def.Power*S->Sun()*U->Calm,Def.Power)+(U->Calm<=0?GX("   damın altında gün düşmür, açıq yerə qoy","   no sun under a roof, set it in the open","   çatının altına güneş düşmez, açık yere koy"):S->Sun()<=0?GX("   gecə yatır, səhər işləyəcək","   it sleeps at night and works in the morning","   gece uyur, sabah çalışacak"):FString())+GX("     X   Sök","     X   Take down","     X   Sök");
	float Below=FMath::Max(210.f,GoalsLow+14); // the grid stands under the machine, or under the goals
	if(!bAllGoals&&(UGenesisSave::Crate(U->Kind)||U->Kind=="Tank"||(Def.Power!=0&&U->Kind!="Lamp"&&U->Kind!="Windmill"&&U->Kind!="Solar")))
	{
		Below=DrawMachine(H,*U,W,K)+10;
	}
	if(S->Era>=3&&!C->bBuild&&(Def.Power!=0||UGenesisSave::Grid(U->Kind)||UGenesisSave::Crate(U->Kind)||U->Kind=="Tank"))Msg+=TEXT("     ")+WWKeySays("Copy")+GX("   Ətrafı ilə kopyala","   Copy with what is round it","   Çevresiyle kopyala");
	if(const FString Its=Signal->UnitSays(*U);!Its.IsEmpty())Msg=Its;
	if(U->Tripped)Msg=Name(U->Kind)+GX("     E   Qoruyucunu qaldır     X   Sök","     E   Reset the fuse     X   Take down","     E   Sigortayı kaldır     X   Sök");
	if(!bAllGoals&&!UGenesisSave::Crate(U->Kind)&&(Def.Power!=0||UGenesisSave::Grid(U->Kind)))DrawPower(H,W,K,Below);
}
void UGenesisSession::DrawSight(AWWHUD& H,float W,float K,FString& Msg)
{
	using namespace GXC;
	if(!Planning()&&(C->bBuild||S->Sites.IsValidIndex(Plot)))DrawBuildBar(H,W,K);
	else if(Items.IsValidIndex(Pickup)&&Pending!="Grab")
	{
		DrawPickup(H,W,K);
	}
	else if(Station.IsValid()&&Focus.Get()==Station.Get())Msg=WWKeySays("Take")+TEXT("    /    ")+(!FGXSignal::Old()?Signal->StationSays():!bCoreAsk()||S->Milestones.Contains("Genesis")?Name("Station"):!S->Seen.Contains("Confession")?GX("Cihazları dinlə","Listen to the instruments","Cihazları dinle"):!CoreFull()?GX("Nüvəyə hissələri ver","Give parts to the core","Çekirdeğe parça ver")+[&]{FString R;for(const auto& N:CoreNeeds())R+=FString::Printf(TEXT("    %s %d/%d"),*Name(N.Item),WWStacks::Count(S->Core,N.Item),N.Count);return R;}():GX("GENESIS-i işə sal","Start GENESIS","GENESIS'i başlat"));
	else if(!NoteOf(Focus.Get()).IsNone())Msg=bNote?FString():WWKeySays("Take")+(NoteOf(Focus.Get())=="chart"?GX("    /    Xəritəyə bax","    /    Look at the chart","    /    Haritaya bak"):GX("    /    Qeydi oxu","    /    Read the note","    /    Notu oku"));
	else if(PlaceOf(Focus.Get())>=0)Msg=GX("E    /    Tapılan qeydi dinlə","E    /    Play the note left here","E    /    Bırakılan notu dinle");
	else if(auto* Node=Cast<AWWResourceNode>(Focus.Get());Node&&!Node->bSpent&&Pending!="Chop")
	{
		Msg=Node->RequiredTool==EWWTool::Pickaxe?
			(C->Inventory->CountOf("Pick")?GX("Sol düymə ilə vur və ya E basılı saxla","Strike with the left button or hold E","Sol tuşla vur ya da E basılı tut"):GX("Külüng lazımdır: iş masasında düzəlt","Needs a pickaxe: make one at the workbench","Kazma gerekli: tezgahta yap"))+TEXT("   /   ")+Name(Node->Item)+FString::Printf(TEXT("   %d / %d"),Node->Hits-Node->HitsRemaining(),Node->Hits):
			Name(Node->Item)+TEXT("   /   ")+Name("Axe");
		if(TooFar(Node)&&(Node->RequiredTool!=EWWTool::Pickaxe||C->Inventory->CountOf("Pick")))Msg=Name(Node->Item)+GX("   /   Yaxınlaş","   /   Come nearer","   /   Yaklaş");
	}
	else if(TooBig(Focus.Get()))
	{
		Msg=GX("Külüng üçün çox böyükdür","Too big for a pickaxe","Kazma için çok büyük");
		double Off=0;
		if(Focus->ActorHasTag("Small")&&!MayBuild("Miner"))Msg+=GX(". Yanındakı kiçik daşları sındır",". Break the smaller stones beside it",". Yanındaki küçük taşları kır");
		else if(const auto* Bed=LodeBy(Focus->GetActorLocation(),Off))Msg+=GX(". Mədən maşınının yeri yaxındadır:  ",". A miner has its place near by:  ",". Maden makinesinin yeri yakında:  ")+Name(Bed->Item)+FString::Printf(TEXT(", %d m"),FMath::Max(1,FMath::RoundToInt32(Off/100)));
	}
	else if(auto* U=Target())
	{
		SaysUnit(H,W,K,U,Msg);
	}
	else if(S->Links.IsValidIndex(Link)&&S->Links[Link].Kind=="Pipe")
	{
		const auto& L=S->Links[Link];
		Msg=Name(L.Fluid.IsNone()?L.Kind:L.Fluid)+(L.Weak?GX("   təzyiq ora çatmır: təzyiq nasosu qoy","   the pressure does not lift it that high: add a booster pump","   basınç oraya yetmiyor: basınç pompası koy")
			:FString::Printf(TEXT("   %.0f / %s      %s %.0f %%"),L.Rate,*GX("dəq","min","dk"),*GX("Dolu","Full","Dolu"),100*L.Fill/UGenesisSave::Volume(L)))+GX("     X   Sök","     X   Take down","     X   Sök");
	}
	else if(S->Links.IsValidIndex(Link))Msg=Name(S->Links[Link].Kind)+(S->Links[Link].Kind=="Wire"?FString():FString::Printf(TEXT("   %.0f / %s"),UGenesisSave::PerMinute(S->Links[Link]),*GX("dəq","min","dk")))
		+(UGenesisSave::Laid(S->Links[Link].Kind)&&!UGenesisSave::Crate(S->Units[S->Links[Link].A].Kind)&&S->Units[S->Links[Link].A].Kind!="Tank"?FString(TEXT("   1 kW")):FString())+GX("     X   Sök","     X   Take down","     X   Sök");
}
// What a plan costs, and its keys.
void UGenesisSession::DrawCosts(const FGXHudPen& Pen,AWWHUD& H,float W,float K,FString& Msg)
{
	using namespace GXC;
	if(Planning())
	{
		Msg=GX("Sol düymə   Qur     ","Left button   Build     ","Sol tuş   Kur     ")+WWKeySays("Turn")+GX(" və ya təkər   Döndər     "," or the wheel   Turn     "," ya da teker   Döndür     ")+WWKeySays("Copy")+GX("   Bağla","   Stop","   Kapat");
		const float Wide=62*PlanCost.Num()+20,From=(W-Wide)/2;
		Pen.Box(From,570,Wide,86,Ink);
		for(int32 I=0;I<PlanCost.Num();I++)
		{
			const int32 Have=Has(PlanCost[I].Item);
			Icon(H,PlanCost[I].Item,From+41+62*I,602,46,K);
			FGXPaint(H,W,K).Write(FString::FromInt(PlanCost[I].Count),From+41+62*I,640,18,Have>=PlanCost[I].Count?Green:Red,TEXT("SemiBold"),1);
		}
	}
}
// The question before the end, over everything else.
void UGenesisSession::DrawAsk(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	if(bAsk)
	{
		// The one question the story asks before the end.
		const FString Called[]={GX("Sərbəst idarə","Free control","Serbest kontrol"),GX("Əl ilə idarə","Manual control","Elle kontrol")};
		const FString Ways[]={GX("GENESIS-i heç kim söndürə bilməz. İstehsal 25% sürətlənir. Hava təhlükəli olanda filtrsiz maşını özü dayandırır. Filtr qoysan, dərhal qaytarır.","Nobody can switch GENESIS off. Production is 25% faster. When the air is dangerous, it stops machines without a filter by itself. Fit a filter and it gives them back at once.","GENESIS'i kimse kapatamaz. Üretim %25 hızlanır. Hava tehlikeli olunca filtresiz makineyi kendisi durdurur. Filtre takarsan hemen geri verir."),
			GX("Açar səndə qalır. GENESIS heç nəyi dayandırmır. Maşınlar 30% az enerji işlədir. Havaya özün cavabdehsən.","The key stays with you. GENESIS stops nothing. Machines use 30% less power. You answer for the air.","Anahtar sende kalır. GENESIS hiçbir şeyi durdurmaz. Makineler %30 az enerji harcar. Havadan sen sorumlusun.")};
		FGXPaint P(H,W,K);
		const TArray<FString> Rows[]={P.Lines(Ways[0],20,740),P.Lines(Ways[1],20,740)};
		const float High=204+29*(Rows[0].Num()+Rows[1].Num())+72,Top=290;
		P.Box(W/2-430,Top,860,High,GXC::Panel);P.Box(W/2-430,Top,4,High,Copper);
		P.Squeeze(GX("GENESIS hazırdır. Söndürəni kim olacaq?","GENESIS is ready. Who will hold the switch?","GENESIS hazır. Anahtar kimde olacak?"),W/2-398,Top+44,34,800,Text,TEXT("SemiBold"));
		float Y=Top+104;
		for(int32 I=0;I<2;I++)
		{
			P.Cap(FString::FromInt(I+1),W/2-398,Y);
			P.Write(Called[I],W/2-348,Y,26,Text,TEXT("SemiBold"));Y+=36;
			for(const FString& Row:Rows[I]){P.Write(Row,W/2-348,Y,20,GXC::Smoky);Y+=29;}
			Y+=24;
		}
		P.Write(GX("Bu seçim geri qaytarılmır","This cannot be taken back","Bu seçim geri alınamaz"),W/2-398,Y+4,18,Copper);
	}
}
// Health, food, warmth and the belt.
void UGenesisSession::DrawVitals(const FGXHudPen& Pen,AWWHUD& H,float W,float K)
{
	using namespace GXC;
	const float Life=FMath::Clamp(C->Health,0.f,100.f);
	const float Clock=C->GetWorld()->GetTimeSeconds(),Dt=C->GetWorld()->GetDeltaSeconds();
	if(HealthLast<0)HealthTrail=HealthLast=Life;
	if(Life<HealthLast)HealthFlash=1;
	HealthLast=Life;
	HealthFlash=FMath::Max(0.f,HealthFlash-Dt*2.4f);
	HealthTrail=FMath::Max(Life,HealthTrail-Dt*32.f*(1-HealthFlash));
	if(C->HurtShow>0)
	{
		// Which side the blow came from: that edge of the screen goes red, and all of it when it came from nowhere, like a fall.
		const FVector Blow=C->HurtFrom.IsZero()?FVector::ZeroVector:FRotator(0,-C->GetControlRotation().Yaw,0).RotateVector(C->HurtFrom-C->GetActorLocation()).GetSafeNormal2D();
		const float Sides[4]={float(-Blow.Y),float(Blow.Y),float(Blow.X),float(-Blow.X)}; // left, right, ahead, behind
		for(int32 Side=0;Side<4;Side++)
		{
			const float Much=Blow.IsZero()?.6f:FMath::Max(0.f,Sides[Side]);
			if(Much<.15f)continue;
			for(int32 Band=0;Band<14;Band++)
			{
				const float At=Band*13.f,Fade=.34f*Much*C->HurtShow*FMath::Square(1-Band/14.f);
				if(Side<2)Pen.Box(Side?W-At-13:At,0,13,1080,Hex(0xa01408,Fade));
				else Pen.Box(0,Side==2?At:1080-At-13,W,13,Hex(0xa01408,Fade));
			}
		}
	}
	const float Phase=FMath::Frac(Clock*(Life<30?1.85f:1.03f));
	const float Beat=FMath::Exp(-420.f*FMath::Square(Phase-.15f))+.52f*FMath::Exp(-530.f*FMath::Square(Phase-.32f));
	// Three round gauges on one sheet from Blender (Art/blender/vitals.py), two of its pixels for one here: at the left the empty gauges and below them their light, at the right the wolf, the two signs
	// and the bright edges. The light is grey on the sheet, so any colour can be given to it. It is cut once, across the groove, and the bright edge with its smooth sides lies on the cut.
	struct FGauge {float X,Y,Mid,Half,EndU;}; // its middle, the middle of the groove, half its width, where its bright edge is on the sheet
	static constexpr FGauge Big={62,60,50,5,704},Meal={182,74,38,4,752},Warm={286,74,38,4,752};
	const float BarX=32,BarY=922,Rim=6;
	const FVector2D Spread(1024,544);
	FGXPaint Vital(H,W,K);
	auto Lay=[&](float U,float V,float Wide,float High,float X,float Y,float Goes,const FLinearColor& Tint)
	{
		if(HealthBar)H.DrawTexture(HealthBar,X*K,Y*K,Wide/2*Goes*K,High/2*Goes*K,U/Spread.X,V/Spread.Y,Wide/Spread.X,High/Spread.Y,Tint);
	};
	TArray<FCanvasUVTri> Shapes;
	auto Quad=[&](const FVector2D (&At)[4],const FVector2D (&Seen)[4],const FLinearColor& Tint) // where on the panel, where on the sheet
	{
		for(int32 N=1;N<3;N++)
		{
			FCanvasUVTri Half;
			auto Put=[&](int32 Of,FVector2D& Pos,FVector2D& UV,FLinearColor& Its){Pos=FVector2D(BarX+At[Of].X,BarY+At[Of].Y)*K;UV=FVector2D(Seen[Of].X/Spread.X,Seen[Of].Y/Spread.Y);Its=Tint;};
			Put(0,Half.V0_Pos,Half.V0_UV,Half.V0_Color);
			Put(N,Half.V1_Pos,Half.V1_UV,Half.V1_Color);
			Put(N+1,Half.V2_Pos,Half.V2_UV,Half.V2_Color);
			Shapes.Add(Half);
		}
	};
	// The groove goes from the lower left over the top to the lower right, three quarters of the round.
	auto Shine=[&](const FGauge& G,float Value,const FLinearColor& Tint)
	{
		if(Value<=0||!HealthBar||!HealthBar->GetResource())return;
		const float Start=.75f*PI,Ends=.16f,Stop=Start+1.5f*PI*FMath::Clamp(Value,1.5f,100.f)/100; // Ends: the round ends of the groove lie outside the scale
		const float From=Start-Ends,To=Value>=100?Stop+Ends:Stop;
		auto Point=[&](float Turn,float Far){return FVector2D(G.X+Far*FMath::Cos(Turn),G.Y+Far*FMath::Sin(Turn));};
		auto Lit=[&](const FVector2D& P){return FVector2D((P.X+Rim)*2,272+(P.Y+Rim)*2);};
		const float In=G.Mid-G.Half-2,Out=G.Mid+G.Half+2;
		const int32 Steps=FMath::Max(1,FMath::CeilToInt((To-From)/.06f));
		for(int32 N=0;N<Steps;N++)
		{
			const float A=From+(To-From)*N/Steps,B=From+(To-From)*(N+1)/Steps;
			const FVector2D At[4]={Point(A,In),Point(A,Out),Point(B,Out),Point(B,In)};
			const FVector2D Seen[4]={Lit(At[0]),Lit(At[1]),Lit(At[2]),Lit(At[3])};
			Quad(At,Seen,Tint);
		}
		if(Value<100)
		{
			const FVector2D Mid=Point(Stop-1/G.Mid,G.Mid),Away(FMath::Cos(Stop)*8,FMath::Sin(Stop)*8),Along(-Away.Y,Away.X);
			const FVector2D At[4]={Mid-Along+Away,Mid+Along+Away,Mid+Along-Away,Mid-Along-Away};
			const FVector2D Seen[4]={FVector2D(G.EndU,240),FVector2D(G.EndU+32,240),FVector2D(G.EndU+32,272),FVector2D(G.EndU,272)};
			Quad(At,Seen,FMath::Lerp(Tint,FLinearColor::White,.2f));
		}
	};
	const bool bWeak=Life<30;
	Lay(0,0,692,272,BarX-Rim,BarY-Rim,1,bWeak?FMath::Lerp(FLinearColor::White,FLinearColor(1.9f,.5f,.4f),.55f*Beat):FLinearColor::White);
	const FLinearColor LifeTint=FMath::Lerp(FMath::Lerp(bWeak?Red:Green,FLinearColor::White,.10f*Beat),Red,HealthFlash);
	const FLinearColor FoodTint=S->Food<25?FMath::Lerp(Red,Text,.35f*Beat):S->Strong>0?Hex(0xffd27a):Copper;
	const FLinearColor HeatTint=S->Warmth<24?FMath::Lerp(Hex(0x9fdcff),Text,Beat):Hex(0x7cc4ea);
	if(HealthTrail>Life)Shine(Big,HealthTrail,Hex(0xf28b58));
	Shine(Big,Life,LifeTint);
	Shine(Meal,S->Food,FoodTint);
	Shine(Warm,S->Warmth,HeatTint);
	if(Shapes.Num())
	{
		FCanvasTriangleItem Item(Shapes,HealthBar->GetResource());
		Item.BlendMode=SE_BLEND_Translucent;
		H.Canvas->DrawItem(Item);
	}
	const float Heart=1+.04f*Beat+.04f*HealthFlash;
	Lay(704,0,136,132,BarX+Big.X-34*Heart,BarY+54-33*Heart,Heart,FMath::Lerp(FLinearColor::White,FLinearColor(1.6f,.55f,.45f),FMath::Max(HealthFlash,bWeak?.5f*Beat:0.f)));
	Lay(704,144,80,80,BarX+162,BarY+48,1,S->Food<25?FoodTint:FLinearColor::White);
	Lay(800,144,80,80,BarX+266,BarY+49,1,S->Warmth<24?HeatTint:FLinearColor::White);
	auto Count=[&](const FGauge& G,float Down,float Value,float Px,const FLinearColor& Tint){Vital.Write(FString::FromInt(FMath::RoundToInt(FMath::Clamp(Value,0.f,100.f))),BarX+G.X,BarY+G.Y+Down,Px,Tint,TEXT("SemiBold"),1);};
	Count(Big,43,Life,27,bWeak?Red:Text);
	Count(Meal,33,S->Food,21,FoodTint);
	Count(Warm,33,S->Warmth,21,HeatTint);
	// Over the gauge of food: the key to eat with, or how long the strength of a good meal lasts.
	if(S->Food<25)
	{
		const FString Eat=WWKeySays("Eat");
		Vital.bDry=true;const float Wide=Vital.Cap(Eat,0,0,false,24);Vital.bDry=false;
		Vital.Cap(Eat,BarX+Meal.X-Wide/2,BarY+12,false,24);
	}
	else if(S->Strong>0)
	{
		const FString Left=FString::Printf(TEXT("%s %d:%02d"),*Tr(TEXT("Güc"),TEXT("Strength"),TEXT("Güç")),int32(S->Strong)/60,int32(S->Strong)%60);
		const float Wide=Vital.Long(Left,18,TEXT("SemiBold"))+16;
		Vital.Box(BarX+Meal.X-Wide/2,BarY,Wide,24,GXC::Panel);
		Vital.Write(Left,BarX+Meal.X,BarY+12,18,Hex(0xffd27a),TEXT("SemiBold"),1);
	}
	Builder->DrawBelt(H,W,K,BarY-6);
}
// For the first minute: the five keys one cannot do without.
void UGenesisSession::DrawKeys(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	if(S->Time<75&&!C->bBuild&&BarAt+1<GFrameCounter&&(Voice<=0||OnAir>=0))
	{
		const FString Keys[]={WWKeySays("Take"),WWKeySays("Tool"),WWKeySays("Pack"),WWKeySays("Build"),TEXT("Esc")};
		const FString Labels[]={GX("Götür","Use","Al"),GX("Alət","Tool","Alet"),GX("Çanta","Pack","Çanta"),GX("Tikinti","Build","Yapı"),GX("Menyu","Menu","Menü")};
		FGXPaint P(H,W,K);
		float Wide=0;
		for(int I=0;I<5;I++)Wide+=(I?30:0)+FMath::Max(32.f,P.Long(Keys[I],19.2f,TEXT("SemiBold"))+18)+10+P.Long(Labels[I],18);
		float X=FMath::Max(520.f,(W-Wide)/2);
		if(X+Wide<W-20)P.Box(X-14,984,Wide+28,52,GXC::Panel); // the words lie over the hand and bright leaves
		if(X+Wide<W-20)for(int I=0;I<5;I++){X+=P.Cap(Keys[I],X,1010)+10;X+=P.Write(Labels[I],X,1010,18,Text)+30;}
	}
}
// The end of the story.
void UGenesisSession::DrawFinale(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	if(Finale>0)
	{
		if(!FGXSignal::Old())
		{
			DrawWords(H,TEXT("GENESIS"),GX("GENESIS işə düşdü: tək özü 200 kW verir. Mayaka getməzdən əvvəl 4 kWh ehtiyat yığ","GENESIS is running: it gives 200 kW all by itself. Store 4 kWh before you go to the lighthouse","GENESIS çalıştı: tek başına 200 kW veriyor. Fenere gitmeden önce 4 kWh biriktir"),924,W,K);
			return;
		}
		// The end of the story, told where the recording was: under the view, which stays clear.
		const FString Ending[]={
			GX("GENESIS işə düşdü. Atmosfer təmizlənməyə başlayır.","GENESIS is running. The air has begun to clear.","GENESIS çalıştı. Atmosfer temizlenmeye başlıyor."),
			GX("Onlar başladı. Sən bitirdin.","They began it. You finished it.","Onlar başlattı. Sen bitirdin."),
			S->Path==2?GX("Açar səndədir. Bu dəfə onu heç kim gizlicə çevirməyəcək.","The switch is yours. This time no one will turn it in secret.","Anahtar sende. Bu kez onu kimse gizlice çevirmeyecek."):GX("Artıq heç bir əl onu söndürə bilməz. Sənin əlin də.","No hand can switch it off now. Not even yours.","Artık hiçbir el onu kapatamaz. Senin elin bile."),
			S->Kept("Fusion")?GX("Yeni çertyoj: molekulyar yığıcı.","A new drawing: the molecular assembler.","Yeni çizim: moleküler birleştirici."):GX("Yeni çertyojlar: sintez reaktoru və molekulyar yığıcı.","New drawings: the fusion reactor and the molecular assembler.","Yeni çizimler: füzyon reaktörü ve moleküler birleştirici.")};
		const FString& Say=Ending[FMath::Clamp(int((18-Finale)/4.5f),0,3)];
		DrawWords(H,TEXT("GENESIS"),Say,924,W,K);
	}
}
void UGenesisSession::Draw(AWWHUD& H,float W,float K)
{
	const FWWStep Step1(TEXT("the words on the screen"));
	using namespace GXC;
	if(bReady){const FWWStep Step2(TEXT("what is said is listened to"));Listen();}
	const FGXHudPen Pen{H,K};
	if(!bReady){Pen.Print(TEXT("GENESIS   /   Data unavailable"),60,70,Red);return;}
	if(C->Dive>0&&!C->Murk)Pen.Box(0,0,W,1080,FLinearColor(.006f,.05f,.055f,FMath::Min(.55f,C->Dive/14))); // the eye is under the water, and the picture of it is not there (Tools/under_fx.py)
	const bool bLoads=!bPlaced||bGetsReady||bOpens||FParse::Param(FCommandLine::Get(),TEXT("gxloadpreview"));
	WWLoading::Show(bLoads);
	if(bLoads)
	{
		DrawLoading(H,W,K); // the streamed map is still arriving, or its picture is not ready: cover the half-built world
		return;
	}
	LoadShown=0;
	if(bFilm)
	{
		DrawFilm(H,W,K);
		if(!bFilm||!C->bMenu)return;
		Taps.Reset(); // the menu over a scene of the story
		if(bLobby)Lobby->Draw(H,W,K);else if(bSlots)DrawSlots(H,W,K);else if(bSettings)DrawSettings(H,W,K);else DrawPause(H,W,K);
		return;
	}
	if(bPhoto){DrawPhoto(H,W,K);return;}
	if(DrawDead(H,W,K))return;
	if(Intro>0)
	{
		DrawWaking(Pen,W);return;
	}
	if(C->bOwuiOpen)return;
	if(SnapTick())return;
	if(Title||C->bMenu)Taps.Reset();
	if(Title&&C->bMenu)bSettings=true;
	if(!Title&&!C->bMenu)bLobby=false;
	if(Felt->Up()){Felt->Draw(H);return;}
	if(Title==1&&!C->bMenu)Lobby->First();
	if(bLobby){Lobby->Draw(H,W,K);return;}
	if(bSlots){DrawSlots(H,W,K);return;}
	if(C->bMenu){if(bSettings)DrawSettings(H,W,K);else DrawPause(H,W,K);return;}
	if(Title){DrawTitle(H,W,K);return;}
	if(Signal->Dreaming()){Signal->DreamDraw(H,W,K);if(OnAir>=0&&Voice>0)DrawTalk(H,W,K);return;}
	if(bLedger){DrawLedger(H,W,K);return;}
	if(Tables->bChess){Tables->ChessDraw(H);return;}
	if(Tables->bDomino){Tables->DominoDraw(H);return;}
	if(Parlour->Draw(H))return;
	if(Learning()){Lore->Draw(H);return;}
	if(C->bPack&&ChestOpen){DrawChest(H,W,K);return;}
	if(C->bPack&&!ShowSuit){DrawCraft(H,W,K);return;}
	// Pause, pack and construction have separate input and drawing paths.
	if(C->bBuild&&Building.IsNone())
	{
		Builder->DrawMenu(H,W,K);
		return;
	}
	if(C->bPack)
	{
		DrawSuit(Pen,W);
	}
	else
	{
		static const bool bShown=FParse::Param(FCommandLine::Get(),TEXT("gxcompass")); // dev: the compass as if its key were held
		auto* Own=Cast<APlayerController>(C->GetController());
		const bool bCompass=Own&&(Own->IsInputKeyDown(WWKey("Page"))||bShown)&&!C->bBuild;
		if(Numb>.02f) // the ice grows in from the edges, under everything that is to be read
		{
			static TWeakObjectPtr<UTexture2D> Ice;
			if(!Ice.IsValid())Ice=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/Frost.Frost"));
			if(Ice.IsValid())H.DrawTexture(Ice.Get(),0,0,W*K,1080*K,0,0,1,1,FLinearColor(1,1,1,.85f*Numb),BLEND_Translucent);
		}
		bAllGoals=bCompass;
		if(MapUp<=0)DrawGoals(H,W,K); // the map needs the corner for its title; while the compass is held all of them stand below it
		const auto* Open=NextGoal();
		TOptional<FVector> HouseAhead;
		if(Open&&(Open->Item=="Station"||Open->Item=="Genesis")&&Station.IsValid())
		{
			HouseAhead=Station->GetActorLocation()+FVector(0,0,165);
		}
		// The first clay is shown without asking: nobody knows yet what a clay bank looks like.
		// Berries the same way, once hunger has begun and the pack holds nothing against it.
		auto Point=[&](const FVector& At,const FString& What,FLinearColor Tint)
		{
			const FVector P=H.Project(At+FVector(0,0,130));
			const float X=P.X/K,Y=P.Y/K;
			if(P.Z<=0||X<60||X>W-60||Y>1020||Y<150||(X>W-520&&Y<GoalsLow+40))return; // nor over the compass and the goals in the corner
			const FString Far=FString::Printf(TEXT("%s   %d m"),*What,FMath::RoundToInt(float(FVector::Dist2D(At,C->GetActorLocation()))/100));
			FGXPaint Sign(H,W,K);
			const float Half=Sign.Long(Far,18)/2;
			Sign.Box(X-Half-10,Y-14,2*Half+20,28,Hex(0x0B1114,.72f));Sign.Box(X-2,Y+18,4,16,Tint);Sign.Write(Far,X,Y,18,Text,nullptr,1);
		};
		if(!bCompass&&!C->bBuild)
		{
			// One at a time, what matters most first: five of them together were a tangle.
			FVector Its;FString What;
			const FVector* Bank=Open&&(Open->Item=="Kiln"||Open->Item=="learn.Kiln")?NearClay():nullptr;
			if(S->Food<25&&WantsBerries(Its))Point(Its,Name("Berry"),Red);
			else if(Signal->Shows(Its,What))Point(Its,What,GXC::Copper);
			else if(HouseAhead)Point(*HouseAhead,Name("Station"),GXC::Copper);
			else if(Lore->Shows(Open,Its))Point(Its,Name("learn.Board"),GXC::Copper); // all of it is at hand: there it goes
			else if(Bank&&S->Def("Kiln")&&C->Inventory->CountOf("Clay")<WWStacks::Count(S->Def("Kiln")->Cost,"Clay"))Point(*Bank,GX("Gil yatağı","Clay bank","Kil yatağı"),DepositTint("Clay"));
			else if(WantsBerries(Its))Point(Its,Name("Berry"),Red);
		}
		if(C->bBuild)DrawPorts(H,W,K);
		else DrawFull(H,K);
		Pen.Box(W/2-2,538,4,4,Text);
		FString Msg;
		Builder->DrawPlan(H,W,K);
		DrawBreath(H,W,K);
		if(bWreck)DrawWreck(H,W,K);
		DrawSight(H,W,K,Msg);
		DrawCosts(Pen,H,W,K,Msg);
		DrawAsk(H,W,K);
		if(Msg.IsEmpty()&&!Preview.IsValid()&&!C->bBuild&&Plot<0)if(const FString Sea=SeaSays();!Sea.IsEmpty())Msg=WWKeySays("Take")+Sea;
		if(!Preview.IsValid()&&!C->bBuild)if(const FString Rungs=LadderSays();!Rungs.IsEmpty())Msg=Rungs;
		if(!Msg.IsEmpty()&&!Signal->Cuts()&&!ByFallen()) // their own words stand there
		{
			if(const FString Said=Builder->Worded(Msg);!Said.IsEmpty())DrawNotice(H,Said,W,K,Preview.IsValid()&&!Valid);
		}
		DrawVitals(Pen,H,W,K);
		if(bCompass&&!bShown){S->Seen.AddUnique("Compass");S->Seen.AddUnique("Tasks");}
		if(bCompass||(!C->bBuild&&MapUp<=0&&NoteUp<=0&&EraShow<=0&&Finale<=0))
		{
			DrawSeek(H,W,K,bCompass);
		}
		if(bNote&&NoteUp>.55f)
		{
			// The page is in their own hand; below it the same words in plain letters.
			DrawWords(H,FString(),NoteText(NoteId),962,W,K);
		}
		else if(Voice>0)
		{
			if(OnAir>=0)DrawTalk(H,W,K);
		}
		DrawKeys(H,W,K);
	}
	DrawCoop(H,W,K);
	if(EraShow>0&&Finale<=0&&!C->bBuild)DrawEra(H,W,K);
	else if(SideShow>0&&Finale<=0&&!C->bBuild)DrawSide(H,W,K);
	DrawFinale(H,W,K);
	if(Sleep>0)Pen.Box(0,0,W,1080,FLinearColor(0,0,0,FMath::Clamp(1.6f-FMath::Abs(Sleep-1.6f)*1.3f,0.f,1.f)));
	DrawSelf(H,W,K);
	Care->Draw(H,W,K); // where his bag lies, after he has died
	DrawEnd(H,W,K);
	Signal->Draw(H,W,K);
	if(!bFilm&&!bReturn&&DarkFor<=0)DrawToast(H,K);
	if(bHeavy&&!IsModal()){const FString Load=FString::Printf(TEXT("%s   %d / %d"),*GX("Çanta ağırdır","Pack too heavy","Çanta ağır"),PackUsed(),PackRoom());FGXPaint P(H,W,K);Pen.Box(36,808,P.Long(Load,20,TEXT("SemiBold"))+34,36,GXC::Panel);Pen.Box(36,808,4,36,Red);P.Write(Load,55,826,20,Red,TEXT("SemiBold"));} // over the row of tools, which begins at 852
	if(!IsModal()&&(ShowFPS||UWWUserSettings::Get()->bShowFPS))Pen.Print(FString::Printf(TEXT("%.0f FPS   %.1f ms"),1.f/Average,Average*1000),W-268,10,Green,.82f); // over the goals, not on them
}
#undef GX
