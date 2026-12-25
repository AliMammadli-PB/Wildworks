#include "GenesisSession.h"
#include "WWDiary.h"
#include "PipelineStateCache.h"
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

namespace
{
 struct FSiteLayout
 {
  float Left,Top,Scale;
  explicit FSiteLayout(float W)
  {
   Scale=FMath::Min(1.f,(W-64)/1540);
   Left=(W-1540*Scale)/2; Top=540-408*Scale;
  }
  static float OffsetX(int Count){return Count<4?(4-Count)*167.f:0.f;}
  static float OffsetY(int Count){return Count<=4?175.f:0.f;}
  int Hit(float X,float Y,int Count) const
  {
   X=(X-Left)/Scale;Y=(Y-Top)/Scale;
   if(X<0||X>=1540||Y<0||Y>=816||(X>=1450&&Y<83))return 99;
   if(X>=18&&X<144&&Y>=22&&Y<798&&int(Y-22)%97<88)return 10+int(Y-22)/97;
   X-=OffsetX(Count);Y-=OffsetY(Count);
   if(X<184||Y<102)return -1;
   const int Col=int(X-184)/334,Row=int(Y-102)/350;
   const int Index=Row*4+Col;
   return Col<4&&Row<2&&Index<Count&&int(X-184)%334<318&&int(Y-102)%350<334?Index:-1;
  }
 };
}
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
	if((Title||C->bMenu)&&TapClick(X,Y))return;
	if(bLobby){LobbyClick(X,Y,W);return;}
	if(bOpens)return;
	if(Title && !C->bMenu){TitleClick(X,Y,W);return;}
	if(bSlots){SlotClick(X,Y,W);return;}
	if(Dead>0){DeadClick(X,Y,W);return;}
	if(C->bMenu){MenuClick(X,Y,W);return;}
	if(bLedger){LedgerClick(X,Y,W);return;}
	if(C->bPack&&ChestOpen){ChestClick(X,Y,W);return;}
	if(C->bPack&&!ShowSuit){CraftClick(X,Y,W);return;}
	if(C->bBuild&&Building.IsNone())
	{
		const int Hit=FSiteLayout(W).Hit(X,Y,Shelves[Shelf].Num());
  if(Hit==99)Command(17);
  else if(Hit>=10&&Hit<10+ShelfCount){Shelf=Hit-10;C->Sound(C->UiSelect,.4f);}
  else if(Hit>=0)Option(Hit);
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
void UGenesisSession::Draw(AWWHUD& H,float W,float K)
{
	const FWWStep Step1(TEXT("the words on the screen"));
	using namespace GXC;
	if(bReady)Listen();
	auto Box=[&](float X,float Y,float Width,float Height,FLinearColor Color){H.DrawRect(Color,X*K,Y*K,Width*K,Height*K);};
	auto Print=[&](const FString& V,float X,float Y,FLinearColor Col,float Size=1.f)
	{
		H.Text(V,X,Y,Col,FMath::Max(.82f,Size));
	};
	if(!bReady){Print(TEXT("GENESIS   /   Data unavailable"),60,70,Red);return;}
	if(C->Dive>0&&!C->Murk)Box(0,0,W,1080,FLinearColor(.006f,.05f,.055f,FMath::Min(.55f,C->Dive/14))); // the eye is under the water, and the picture of it is not there (Tools/under_fx.py)
	if(!bPlaced||bGetsReady||bOpens||FParse::Param(FCommandLine::Get(),TEXT("gxloadpreview")))
	{
		// The streamed map is still arriving around the player: cover the half-built world.
		const float T=C->GetWorld()->GetRealTimeSeconds();
		const float Scale=FMath::Max(W/1672.f,1080.f/941.f)*(1.04f+.03f*FMath::Sin(.26f*T));
		if(Forest)H.DrawTexture(Forest,(W-1672*Scale)*K/2,(1080-941*Scale)*K/2,1672*Scale*K,941*Scale*K,0,0,1,1);
		Box(0,0,W,1080,Hex(0x071313,.28f));
		const float EmblemSize=238+9*FMath::Sin(T*2.8f);
  if(Wolf)H.DrawTexture(Wolf,(W-EmblemSize)*K*.5f,(970-EmblemSize)*K*.5f,EmblemSize*K,EmblemSize*K,0,0,1,1);
  for(int I=0;I<8;I++){
   const float Phase=I*PI/4+T*1.8f;
   Box(W*.5f+146*FMath::Cos(Phase)-3,482+146*FMath::Sin(Phase),6,6,Hex(0xFFAF5A,(I+1)*.12f));
  }
		for(int I=0;I<44;I++)
		{
			const float A=FMath::Frac(I*.618f+T*(.03f+.001f*(I%13)));
			Box(FMath::Fmod(I*173.f,W)+20*FMath::Sin(T+I),1080*(1-A),3,3,Hex(0xFFC47A,FMath::Sin(A*PI)));
		}
		int32 Total=0,Loaded=0;
  for(const ULevelStreaming* Stream:C->GetWorld()->GetStreamingLevels())
  {
   if(!Stream||!Stream->ShouldBeLoaded())continue;
   ++Total;
   if(Stream->IsLevelLoaded())++Loaded;
  }
  // The same bar as the map load (Wildworks.cpp), which ends at 85 %: the ground around the player streams in, then
  // the camp is furnished in one long frame.
  const bool Arrived=Total>0?Loaded>=Total:PlaceWait>1.5f;
  const bool bWaits=bGetsReady||bOpens; // for the picture
  const float Share=bOpens?.85f+.14f*(ReadyMost>0?1.f-float(ReadyLeft)/ReadyMost:0.f):bGetsReady?.93f+.06f*FMath::Max(ReadyMost>0?1.f-float(ReadyLeft)/ReadyMost:0.f,ReadyWay/7.f)*(ReadyLeft>0?.6f:1.f):.85f+.08f*(Total>0?float(Loaded)/Total:FMath::Min(PlaceWait/1.5f,1.f));
  const float Left=W*.5f-490;
  Box(Left-24,884,1028,bWaits?156:110,Ink);
  const double Waited=bWaits&&ReadyFrom>0?FPlatformTime::Seconds()-ReadyFrom:0;
  if(Waited>6)Print(GX("Yeni kompüterdə və yeni versiyada bir dəfə uzun çəkir","It takes long once on a new computer and with a new version","Yeni bilgisayarda ve yeni sürümde bir kez uzun sürer")
   +(Waited>10?GX("        Enter    Gözləmədən gir","        Enter    Go in at once","        Enter    Beklemeden gir"):FString()),Left,1002,Muted,.9f);
  Print(bWaits?GX("Görüntü hazırlanır","Preparing graphics","Görüntü hazırlanıyor")+(ReadyLeft>0?FString::Printf(TEXT("   %d"),ReadyLeft):FString()):Arrived?GX("Ağaclar, daşlar və düşərgə yerləşdirilir","Placing trees, stones and the camp","Ağaçlar, taşlar ve kamp yerleştiriliyor")
   :Total>0?FString::Printf(TEXT("%s   %d / %d"),*GX("Ətrafdakı ərazi gəlir","The land around you arrives","Çevredeki arazi geliyor"),Loaded,Total)
   :GX("Ətrafdakı ərazi gəlir","The land around you arrives","Çevredeki arazi geliyor"),Left,902,Text,1.35f);
  Print(FString::Printf(TEXT("%d %%"),FMath::RoundToInt(100*Share)),Left+900,898,Copper,1.6f);
  Box(Left,950,980,22,Line);
  Box(Left,950,980*Share,22,Copper);
		return;
	}
	if(bFilm){DrawFilm(H,W,K);return;}
	if(bPhoto){DrawPhoto(H,W,K);return;}
	if(DrawDead(H,W,K))return;
	if(Intro>0&&bLying)
	{
		// The eyes open on the wood. Without the film they stay shut a little longer.
		const float Shut=FilmShut>0?FilmShut:FilmAt>0?.22f:1.2f;
		Box(0,0,W,1080,FLinearColor(0,0,0,1-FMath::SmoothStep(0.f,Shut,2.6f-Intro)));
		return;
	}
	if(Intro>0)
	{
		float Age=10-Intro;
		Box(0,0,W,1080,FLinearColor(0,0,0,1-FMath::SmoothStep(.6f,2.8f,Age)));
		float Border=540*(1-FMath::SmoothStep(.6f,3.f,Age)) + 72*FMath::SmoothStep(0.f,3.f,Age)*(1-FMath::SmoothStep(8.f,10.f,Age));
		Box(0,0,W,Border,Ink);Box(0,1080-Border,W,Border,Ink);
		if(Age>3)
		{
			Print(TEXT("G E N E S I S     /     01"),80,712,Copper,1.1);
			if(Age>4) Print(GX("Atmosferdə naməlum çirklənmə","Unknown atmospheric contamination","Bilinmeyen atmosfer kirliliği"),80,761,Text,1.2);
			if(Age>6) Print(GX("Rabitə kəsilib. Şəbəkə deaktivdir.","Signal lost. Network offline.","Sinyal yok. Ağ devre dışı."),80,805,Text);
		}
		Print(GX("Enter    Keç","Enter    Skip","Enter    Atla"),W-212,1015,Muted,.84);return;
	}
	if(C->bOwuiOpen)return;
	if(SnapTick())return;
	if(Title||C->bMenu)Taps.Reset();
	if(Title&&C->bMenu)bSettings=true;
	if(!Title&&!C->bMenu)bLobby=false;
	if(bLobby){DrawLobby(H,W,K);return;}
	if(bSlots){DrawSlots(H,W,K);return;}
	if(C->bMenu){if(bSettings)DrawSettings(H,W,K);else DrawPause(H,W,K);return;}
	if(Title){DrawTitle(H,W,K);return;}
	if(bLedger){DrawLedger(H,W,K);return;}
	if(bChess){ChessDraw(H);return;}
	if(C->bPack&&ChestOpen){DrawChest(H,W,K);return;}
	if(C->bPack&&!ShowSuit){DrawCraft(H,W,K);return;}
	// Pause, pack and construction have separate input and drawing paths.
	if(C->bBuild&&Building.IsNone())
	{
		const FSiteLayout L(W);
  const auto& Entries=Shelves[Shelf];
  const float Z=L.Scale;
  float MX=0,MY=0;
  int Hit=-1;
  if(auto* PC=Cast<APlayerController>(C->GetController());PC&&WWMouse(PC,MX,MY))
   Hit=L.Hit(MX/K,MY/K,Entries.Num());
  if(Hit>=0&&Hit!=99&&Hit!=BuildHover)C->Sound(C->UiMove,.2f);
  BuildHover=Hit;
  FGXPaint P(H,W,K);
  auto Slab=[&](float X,float Y,float A,float B,FLinearColor Tint){
   Box(L.Left+X*Z,L.Top+Y*Z,A*Z,B*Z,Tint);
  };
  auto Tile=[&](int Id,float X,float Y,float Size){
   if(auto* Atlas=SiteKit[Id/16].Get())
    H.DrawTexture(Atlas,(L.Left+(X-Size/2)*Z)*K,(L.Top+(Y-Size/2)*Z)*K,Size*Z*K,Size*Z*K,
     (Id%4)*.25f+.001f,((Id%16)/4)*.25f+.001f,.248f,.248f);
  };
  static const TArray<FName> Art={"Bench","Chest","Kiln","Base","Wall","Window","Door","Floor","Roof","Stairs","Bio","Pole","Wire","Miner","Smelter","Press","Belt","Splitter","Merger","CoalGen","Pump","Pipe","OilRig","Refinery","FuelGen"};
  auto Say=[&](const FString& V,float X,float Y,float Px,const FLinearColor& Tint,const TCHAR* Weight=nullptr,int32 Align=0,float Most=1e4){return P.Squeeze(V,L.Left+X*Z,L.Top+Y*Z,Px*Z,Most*Z,Tint,Weight,Align)/Z;};
  Box(0,0,W,1080,Hex(0x061015,.4f));
  Slab(0,0,1540,816,Hex(0x0B1114,.955f));
  static const FName Face[ShelfCount]={"Campfire","Base","Platform","Windmill","Pole","Smelter","Belt","Pump"};
  auto Draw1=[&](FName K1,float X,float Y,float Size){if(const int Id=Art.IndexOfByKey(K1);Id>=0&&!Pictured(K1))Tile(Id,X,Y,Size);else Icon(H,K1,L.Left+X*Z,L.Top+Y*Z,Size*.95f*Z,K);}; // as it will stand there; the old sheet only for what has no picture of its own
  for(int I=0;I<ShelfCount;I++){
   const float Y=22+97*I;
   Slab(18,Y,126,88,I==Shelf?GXC::Glow:Hit==10+I?FLinearColor(1,1,1,.13f):GXC::Hair);
   if(I==Shelf)Slab(18,Y,4,88,Copper);
   if(!Shelves[I].IsEmpty())Draw1(Face[I],81,Y+44,I==Shelf?80:70);
  }
  if(Entries.IsEmpty())Say(GX("Bu bölmə sonrakı dövrlərdə açılır","This shelf opens in a later era","Bu bölüm sonraki çağlarda açılır"),844,400,24,GXC::Smoky,nullptr,1);
  const float Titled=Say(GX("Tikinti","Build","Yapı"),186,42,44,Text,TEXT("Bold"));
  Say(Sources(),186+Titled+24,46,18,GXC::Smoky);
  Slab(184,81,1320,1,GXC::Dim);
  {
   const FVector2D M(L.Left+1486*Z,L.Top+42*Z);const double R=9*Z;const FLinearColor& V=Hit==99?Text:GXC::Smoky;
   P.Pen.Line(M-FVector2D(R,R),M+FVector2D(R,R),2.5,V,V);P.Pen.Line(M+FVector2D(-R,R),M+FVector2D(R,-R),2.5,V,V);P.Pen.Flush();
  }
  for(int I=0;I<Entries.Num();I++){
   const auto& D=S->Catalog->Entries[Entries[I]];
   const float X=184+L.OffsetX(Entries.Num())+334*(I%4),Y=102+L.OffsetY(Entries.Num())+350*(I/4);
   const bool On=Hit==I,Ready=CanMake(D);
   Slab(X,Y,318,334,On?GXC::Glow:FLinearColor(1,1,1,.045f));
   Slab(X,Y,318,3,On?Copper:GXC::Dim);
   if(On)Slab(X,Y,4,334,Copper);
   Slab(X+14,Y+331,290,3,Ready?Green:Red);
   Draw1(D.Item,X+159,Y+100,On?186:172);
   P.Cap(FString::FromInt(I+1),L.Left+(X+14)*Z,L.Top+(Y+28)*Z,false,28*Z);
   if(D.Power)Say(FString::Printf(TEXT("%+.0f kW"),D.Power),X+304,Y+28,20,D.Power>0?Green:GXC::Smoky,TEXT("SemiBold"),2);
   const FString Does=D.Item=="Bench"?GX("Alət və hissələr burada düzəlir","Tools and parts are made here","Alet ve parçalar burada yapılır"):D.Item=="Kiln"?GX("Filiz burada külçəyə əriyir","Ore is smelted into ingots here","Cevher burada külçe olur"):D.Item=="Torch"?GX("Divardan asılır, budaqla yanır","Hangs on a wall, burns branches","Duvara asılır, dalla yanar"):D.Item=="ClayLamp"?GX("Masaya qoyulur və ya tavandan asılır","On a table or from the ceiling","Masaya konur ya da tavana asılır"):FString();
   Say(Name(D.Item),X+16,Y+(Does.IsEmpty()?214:197),26,Ready||On?FLinearColor::White:Hex(0xC3CECD),TEXT("SemiBold"),0,288);
   if(!Does.IsEmpty())Say(Does,X+16,Y+222,18,GXC::Smoky,nullptr,0,288);
   Slab(X+14,Y+242,290,1,GXC::Dim);
   const float Pitch=FMath::Min(96.f,300.f/FMath::Max(1,D.Cost.Num()));
   int J=0;
   for(const auto& Need:D.Cost){
    const int Have=Has(Need.Item);
    if(D.Cost.Num()>5){ // the house takes seven things: two rows of four, the number beside its picture
     const float CellX=X+16+73*(J%4),CellY=Y+266+41*(J/4);
     J++;
     Icon(H,Need.Item,L.Left+(CellX+14)*Z,L.Top+CellY*Z,30*Z,K);
     Say(FString::Printf(TEXT("%d/%d"),Have,Need.Count),CellX+31,CellY,18,Have>=Need.Count?Green:Red,TEXT("SemiBold"),0,41);
     continue;
    }
    const float CX=X+159+Pitch*(J++-.5f*(D.Cost.Num()-1));
    Icon(H,Need.Item,L.Left+CX*Z,L.Top+(Y+274)*Z,48*Z,K);
    Say(FString::Printf(TEXT("%d/%d"),Have,Need.Count),CX,Y+311,22,Have>=Need.Count?Green:Red,TEXT("SemiBold"),1,Pitch-4);
   }
  }
  return;
 }
 if(C->bPack)
	{
		float X=W-765;
		Box(X-20,0,785,1080,Ink);
		Box(X-20,0,4,1080,Copper);
		Print(TEXT("GENESIS    /    01"),X+16,43,Green,.84);
		Print(GX("Hazırlama","Craft","Üretim"),X+14,85,Text,1.85);
		auto& List=Recipes;
		for(int I=0;I<8 && List.IsValidIndex(I+8*Page);I++)
		{
			auto& D=S->Catalog->Entries[List[I+8*Page]];
			float Y=180+I*87;
			bool OK=CanMake(D);
			Box(X,Y,721,81,Soft);
			Box(X,Y,4,81,OK?Green:Muted);
			Print(FString::Printf(TEXT("%02d"),I+1),X+20,Y+22,OK?Green:Muted,1.12f);
			Print(Name(D.Item),X+83,Y+9,Text,1.02);
			if(D.Power)Print(FString::Printf(TEXT("%+.0f kW"),D.Power),X+565,Y+9,D.Power>0?Green:Copper,.85);
			Print(Cost(D),X+83,Y+44,OK?Green:Muted,.76);
		}
		Print(FString::Printf(TEXT("C   /   %d   —   %d     >"),Page+1,(List.Num()+7)/8),X+21,922,Copper);
		Print(GX("1–8   Seç       Esc   Menyu","1–8   Select       Esc   Menu","1–8   Seç       Esc   Menyu"),X+21,995,Muted,.86);
		Box(38,44,390,66,Ink);
		Print(GX("Geyim","Suit","Giysi"),60,58,Copper,1.25);
		if(C->bPack)
		{
			const auto& Bag=C->Inventory->GetStacks();
			for(int I=0;I<12&&!ShowSuit;I++)
			{
				const int N=BagPage*12+I;if(!Bag.IsValidIndex(N))continue;
				float SX=W*(.5+(-36.56+11.04*(I%4))/92.),SY=540-W*(8.28-9.2*(I/4))/92.+W*.029;
				Box(SX-W*.049,SY,W*.098,29,Ink);
				Print(FString::Printf(TEXT("%s  ×%d"),*Name(Bag[N].Item),Bag[N].Count),SX-W*.046,SY+4,N==Selected?Copper:Text,.72);
			}
			if(!ShowSuit&&Bag.IsEmpty())Print(WWT(TEXT("empty")),W*.24,512,Muted,1.3);
			Box(38,940,X-78,95,Ink);
			Print(GX("V   Geyim       F   Növbəti cib       R   Fırlat","V   Suit       F   Next pocket       R   Rotate","V   Giysi       F   Sonraki cep       R   Döndür"),60,951,Text,.87);
			if(Bag.IsValidIndex(Selected))
				Print(Name(Bag[Selected].Item)+GX("     E   Götür     G   Yerə at","     E   Equip     G   Drop","     E   Kuşan     G   Bırak"),60,990,Green,.88);
		}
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
		if(MapUp<=0&&!bCompass)DrawGoals(H,W,K); // the map needs the corner for its title, and the wide compass its right end
		const auto* Open=NextGoal();
  if(Open&&(Open->Item=="Station"||Open->Item=="Genesis")&&Station.IsValid())
		{
			auto P=H.Project(Station->GetActorLocation()+FVector(0,0,295));
			if(P.Z>0)Print(FString::Printf(TEXT("  /  %dm"),int(FVector::Dist(C->GetActorLocation(),Station->GetActorLocation())/100)),P.X/K,P.Y/K,Copper,.94);
		}
		// The first clay is shown without asking: nobody knows yet what a clay bank looks like.
		// Berries the same way, once hunger has begun and the pack holds nothing against it.
		auto Point=[&](const FVector& At,const FString& What,FLinearColor Tint)
		{
			const FVector P=H.Project(At+FVector(0,0,130));
			const float X=P.X/K,Y=P.Y/K;
			if(P.Z<=0||X<60||X>W-60||Y<60||Y>1020||(X>W-600&&Y<430))return; // nor over the goals in the corner
			const FString Far=FString::Printf(TEXT("%s   %d m"),*What,FMath::RoundToInt(float(FVector::Dist2D(At,C->GetActorLocation()))/100));
			Box(X-2,Y+18,4,16,Tint);Print(Far,X-Far.Len()*4,Y-6,Text,.8f);
		};
		if(!bCompass&&!C->bBuild)
		{
			if(Open&&Open->Item=="Kiln")
				if(const FVector* Bank=NearClay();Bank&&S->Def("Kiln")&&C->Inventory->CountOf("Clay")<WWStacks::Count(S->Def("Kiln")->Cost,"Clay"))
					Point(*Bank,GX("Gil yatağı","Clay bank","Kil yatağı"),DepositTint("Clay"));
			if(FVector Bush;WantsBerries(Bush))Point(Bush,Name("Berry"),Red);
		}
		if(C->bBuild)DrawPorts(H,W,K);
		else DrawFull(H,K);
		Box(W/2-2,538,4,4,Text);
		FString Msg;
		if(!Planning())DrawSites(H,W,K);
		if(C->bSwim&&C->Breath<.985f) // the air he has left; it comes back at the surface
		{
			FGXPaint P(H,W,K);
			const FLinearColor Tone=C->Breath<.3f?GXC::Red:GXC::Text;
			P.Write(GX("Hava","Air","Hava"),W/2,700,20,Tone,TEXT("SemiBold"),1);
			P.Box(W/2-122,718,244,12,GXC::Hex(0x05090B,.6f));
			P.Box(W/2-120,720,240*C->Breath,8,Tone);
		}
		if(bWreck)DrawWreck(H,W,K);
		if(!Planning()&&(C->bBuild||S->Sites.IsValidIndex(Plot)))DrawBuildBar(H,W,K);
		else if(Items.IsValidIndex(Pickup)&&Pending!="Grab")
		{
			const auto Kind=Items[Pickup].Kind;
			FGXPaint P(H,W,K);
			P.Box(W/2-58,593,116,70,GXC::Panel);P.Cap(WWKeyName(WWKey("Take")),W/2-46,628);
   Icon(H,Kind,W/2+20,628,58,K);
   const int32 Lies=Items[Pickup].Count,Free=Kind=="Bag"?1:RoomFor(Kind);
   if(Lies>1)P.Write(FString::Printf(TEXT("×%d"),Lies),W/2+68,628,24,GXC::Text,TEXT("SemiBold"));
   if(Kind=="Leaf"&&Items[Pickup].Id>0&&RoomFor("Fiber")>=2){Icon(H,"Fiber",W/2+146,628,50,K);P.Write(TEXT("×2"),W/2+176,628,24,GXC::Text,TEXT("SemiBold"));} // stripped on the spot
   if(Free<(Items[Pickup].Id<0?1:Lies)) // seen before the hand goes out
   {
    H.DrawRect(GXC::Red,(W/2-58)*K,663*K,116*K,3*K);
    H.Middle(C->Inventory->CountOf(Kind)+Lies>ItemMost?GX("Bundan artıq götürmək olmur","You cannot carry more of it","Bundan fazlası taşınmaz"):GX("Çanta doludur","The pack is full","Çanta dolu"),W/2,672,GXC::Red,1.f);
   }
			if (Kind=="Bag") if (const auto* Left=S->Drops.FindByPredicate([&](const FGXUnit& U){return U.Id==-Items[Pickup].Id;})) H.Middle(WhoseBag(*Left),W/2,572,GXC::Text,.95f);
  }
		else if(Station.IsValid()&&Focus.Get()==Station.Get())Msg=TEXT("E    /    ")+(!bCoreAsk()||S->Milestones.Contains("Genesis")?Name("Station"):!S->Seen.Contains("Confession")?GX("Cihazları dinlə","Listen to the instruments","Cihazları dinle"):!CoreFull()?GX("Nüvəyə hissələri ver","Give parts to the core","Çekirdeğe parça ver")+[&]{FString R;for(const auto& N:CoreNeeds())R+=FString::Printf(TEXT("    %s %d/%d"),*Name(N.Item),WWStacks::Count(S->Core,N.Item),N.Count);return R;}():GX("GENESIS-i işə sal","Start GENESIS","GENESIS'i başlat"));
		else if(!NoteOf(Focus.Get()).IsNone())Msg=bNote?FString():WWKeyName(WWKey("Take"))+(NoteOf(Focus.Get())=="chart"?GX("    /    Xəritəyə bax","    /    Look at the chart","    /    Haritaya bak"):GX("    /    Qeydi oxu","    /    Read the note","    /    Notu oku"));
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
			if(const auto* Bed=LodeBy(Focus->GetActorLocation(),Off))Msg+=GX(". Mədən maşınının yeri yaxındadır:  ",". A miner has its place near by:  ",". Maden makinesinin yeri yakında:  ")+Name(Bed->Item)+FString::Printf(TEXT(", %d m"),FMath::Max(1,FMath::RoundToInt32(Off/100)));
		}
		else if(auto* U=Target())
		{
			Msg=Name(U->Kind)+(S->Def(U->Kind)->Group=="Build"&&(U->Kind=="Base"||U->Kind=="Wall"||U->Kind=="Window"||U->Kind=="Floor"||U->Kind=="Roof"||U->Kind=="Stairs"||U->Kind=="Lamp"||U->Kind=="Platform"||U->Kind=="Ramp"||U->Kind=="Pole"||U->Kind=="Tower"||U->Kind=="Socket"||UGenesisSave::Packs(U->Kind))?FString():TakesE(*U))+GX("     X   Sök","     X   Take down","     X   Sök");
			if(U->Kind=="DronePort"&&S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind=="Air"&&L.From==U->Id;}))Msg+=GX("   (əvvəl dron, sonra meydança)","   (the drone first, then the port)","   (önce dron, sonra istasyon)");
			if(U->Kind=="DronePort"&&U->Live)Msg+=TEXT("     ")+WWKeyName(WWKey("Photo"))+GX("   Kameralı dron","   Camera drone","   Kameralı dron");
			if(U->Kind=="PlayerHouse")Msg=HouseSays(*U);
			if(U->Kind=="Bench")Msg=Name(U->Kind)+GX("     E   Hissə düzəlt     X   Sök","     E   Make parts     X   Take down","     E   Parça yap     X   Sök");
			if(U->Kind=="Kiln")Msg=Name(U->Kind)+GX("     E   Aç     X   Sök","     E   Open     X   Take down","     E   Aç     X   Sök");
			if(U->Kind=="Kiln")
			{
				if(const int32 In=S->InKiln(*U))Msg=Name(U->Kind)+FString::Printf(TEXT("     %s %d   %.0f %%"),*Name(U->Recipe),In,100*U->Progress/UGenesisSave::SmeltSeconds)+GX("     E   Aç","     E   Open","     E   Aç");
				if(!U->Output.IsEmpty())Msg=Name(U->Kind)+GX("     Hazırdır: ","     Done: ","     Hazır: ")+Name(U->Output[0].Item)+FString::Printf(TEXT(" %d"),U->Output[0].Count)+GX("     E   Aç","     E   Open","     E   Aç");
			}
			if(UGenesisSave::Lights(U->Kind))Msg=LightSays(*U);
			if(U->Kind=="Bed")Msg=Name(U->Kind)+GX("     E   Səhərə qədər yat     X   Sök","     E   Sleep until morning     X   Take down","     E   Sabaha kadar uyu     X   Sök");
			if(U->Kind=="Campfire")
			{
				const int All=U->Fuel+WWStacks::Count(U->Input,"Branch")*UGenesisSave::BurnSeconds("Branch")+WWStacks::Count(U->Input,"Wood")*UGenesisSave::BurnSeconds("Wood"),Left=U->Rained?All/2:All;
				Msg=Name(U->Kind)+FString::Printf(TEXT("   %d:%02d"),Left/60,Left%60)+GX("     E   Odun və ya ət qoy     X   Sök","     E   Add wood or meat     X   Take down","     E   Odun veya et koy     X   Sök");
				bool Cooks=false;
				for(FName Raw:{FName("Meat"),FName("Fish")})if(const int32 N=WWStacks::Count(U->Input,Raw)){Msg+=FString::Printf(TEXT("     %s %d"),*Name(Raw),N)+(Cooks?FString():FString::Printf(TEXT("   %.0f %%"),100*U->Progress/UGenesisSave::CookSeconds));Cooks=true;}
				if(Cooks&&!U->Live)Msg+=GX("   yanmır, odun qoy","   not burning, add wood","   yanmıyor, odun koy");
				if(!U->Output.IsEmpty())Msg=Dishes(*U);
				else if(Cooks)Msg+=GX("     3   Geri götür","     3   Take back","     3   Geri al");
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
			float Below=400; // the grid stands under the machine
			if(UGenesisSave::Crate(U->Kind)||U->Kind=="Tank"||(Def.Power!=0&&U->Kind!="Lamp"&&U->Kind!="Windmill"))
			{
				Below=DrawMachine(H,*U,W,K)+10;
			}
			if(S->Era>=3&&!C->bBuild&&(Def.Power!=0||UGenesisSave::Grid(U->Kind)||UGenesisSave::Crate(U->Kind)||U->Kind=="Tank"))Msg+=TEXT("     ")+WWKeyName(WWKey("Copy"))+GX("   Ətrafı ilə kopyala","   Copy with what is round it","   Çevresiyle kopyala");
			if(U->Tripped)Msg=Name(U->Kind)+GX("     E   Qoruyucunu qaldır     X   Sök","     E   Reset the fuse     X   Take down","     E   Sigortayı kaldır     X   Sök");
			if(!UGenesisSave::Crate(U->Kind)&&(Def.Power!=0||UGenesisSave::Grid(U->Kind)))DrawPower(H,W,K,Below);
		}
		else if(S->Links.IsValidIndex(Link)&&S->Links[Link].Kind=="Pipe")
		{
			const auto& L=S->Links[Link];
			Msg=Name(L.Fluid.IsNone()?L.Kind:L.Fluid)+(L.Weak?GX("   təzyiq ora çatmır: təzyiq nasosu qoy","   the pressure does not lift it that high: add a booster pump","   basınç oraya yetmiyor: basınç pompası koy")
				:FString::Printf(TEXT("   %.0f / %s      %s %.0f %%"),L.Rate,*GX("dəq","min","dk"),*GX("Dolu","Full","Dolu"),100*L.Fill/UGenesisSave::Volume(L)))+GX("     X   Sök","     X   Take down","     X   Sök");
		}
		else if(S->Links.IsValidIndex(Link))Msg=Name(S->Links[Link].Kind)+(S->Links[Link].Kind=="Wire"?FString():FString::Printf(TEXT("   %.0f / %s"),UGenesisSave::PerMinute(S->Links[Link]),*GX("dəq","min","dk")))
			+(UGenesisSave::Laid(S->Links[Link].Kind)&&!UGenesisSave::Crate(S->Units[S->Links[Link].A].Kind)&&S->Units[S->Links[Link].A].Kind!="Tank"?FString(TEXT("   1 kW")):FString())+GX("     X   Sök","     X   Take down","     X   Sök");
		if(Planning())
		{
			Msg=GX("Sol düymə   Qur     ","Left button   Build     ","Sol tuş   Kur     ")+WWKeyName(WWKey("Turn"))+GX(" və ya təkər   Döndər     "," or the wheel   Turn     "," ya da teker   Döndür     ")+WWKeyName(WWKey("Copy"))+GX("   Bağla","   Stop","   Kapat");
			const float Wide=62*PlanCost.Num()+20,From=(W-Wide)/2;
			Box(From,570,Wide,86,Ink);
			for(int32 I=0;I<PlanCost.Num();I++)
			{
				const int32 Have=Has(PlanCost[I].Item);
				Icon(H,PlanCost[I].Item,From+41+62*I,602,46,K);
				FGXPaint(H,W,K).Write(FString::FromInt(PlanCost[I].Count),From+41+62*I,640,18,Have>=PlanCost[I].Count?Green:Red,TEXT("SemiBold"),1);
			}
		}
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
		if(Msg.IsEmpty()&&!Preview.IsValid()&&!C->bBuild&&Plot<0)if(const FString Sea=SeaSays();!Sea.IsEmpty())Msg=WWKeyName(WWKey("Take"))+Sea;
		if(!Preview.IsValid()&&!C->bBuild)if(const FString Rungs=LadderSays();!Rungs.IsEmpty())Msg=Rungs;
		if(!Msg.IsEmpty())
		{
			DrawNotice(H,Msg,W,K,Preview.IsValid()&&!Valid);
		}
		// Vitals and equipped tool
  // Vitals. The wolf bar is one sheet with the empty row above the full one: the full row is laid over the empty one
  // as far along as health reaches, so the eight cells go dark from the right.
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
     if(Side<2)Box(Side?W-At-13:At,0,13,1080,Hex(0xa01408,Fade));
     else Box(0,Side==2?At:1080-At-13,W,13,Hex(0xa01408,Fade));
    }
   }
  }
  const float Phase=FMath::Frac(Clock*(Life<30?1.85f:1.03f));
  const float Beat=FMath::Exp(-420.f*FMath::Square(Phase-.15f))+.52f*FMath::Exp(-530.f*FMath::Square(Phase-.32f));
  const float BarY=936,Left=94;
  const float Heart=42+Beat*6+HealthFlash*5;
  Box(32,BarY-12,474,116,GXC::Panel);
  Box(32,BarY-12,4,116,Life<30?Red:Copper);
  FGXPaint Vital(H,W,K);
  if(HealthBar)H.DrawTexture(HealthBar,(63-Heart/2)*K,(BarY+16-Heart/2)*K,Heart*K,Heart*K,0,402/724.f,300/2172.f,302/724.f);
  for(int Cell=0;Cell<8;++Cell)
  {
   const float X=Left+44*Cell,Y=BarY+4-Beat*(Life<30?2:1);
   const float Fill=FMath::Clamp(Life*.08f-Cell,0.f,1.f);
   const float Trail=FMath::Clamp(HealthTrail*.08f-Cell,0.f,1.f);
   Box(X,Y,37,23,Hex(0x304047));
   if(Trail>Fill)Box(X,Y,37*Trail,23,Hex(0xf28b58));
   if(Fill>0)
   {
    const float Glint=FMath::Max(0.f,1.f-FMath::Abs(FMath::Fmod(Clock*4,16.f)-Cell));
    const FLinearColor Tint=FMath::Lerp(Life<30?Red:Green,FLinearColor::White,.08f*Beat+.20f*Glint);
    Box(X,Y,37*Fill,23,FMath::Lerp(Tint,Red,HealthFlash));
    Box(X,Y,37*Fill,2,Hex(0xf2fff9,.48f));
   }
  }
  auto DrawVitalRow=[&](float Y,float Value,const FLinearColor& Tint)
  {
   const float Percent=FMath::Clamp(Value,0.f,100.f);
   Box(Left,Y-6,345,12,Hex(0x304047));
   if(Percent>0) Box(Left,Y-6,3.45f*Percent,12,Tint);
   Vital.Write(FString::FromInt(FMath::RoundToInt(Percent)),452,Y,21,Tint,TEXT("SemiBold"));
  };
  const float FoodY=BarY+57, HeatY=BarY+86; // clear of the wolf above, also when it beats
  const FLinearColor FoodTint=S->Food<25?FMath::Lerp(Red,Text,.35f*Beat):S->Strong>0?Hex(0xffd27a):Copper;
  const FLinearColor HeatTint=S->Warmth<24?FMath::Lerp(Hex(0x9fdcff),Text,Beat):Hex(0x7cc4ea);
  DrawVitalRow(FoodY,S->Food,FoodTint);
  DrawVitalRow(HeatY,S->Warmth,HeatTint);
  // Fork and thermometer, independent of font glyph coverage.
  for(int Prong=0;Prong<3;++Prong)Box(58+5*Prong,FoodY-11,3,10,FoodTint);
  Box(58,FoodY-2,13,3,FoodTint);
  Box(63,FoodY,3,11,FoodTint);
  Box(62,HeatY-11,5,17,HeatTint);
  Box(59,HeatY+3,11,8,HeatTint);
  for(int Mark=0;Mark<3;++Mark)Box(69,HeatY-10+5*Mark,4,2,HeatTint);
  if(S->Strong>0&&S->Food>=25)Print(FString::Printf(TEXT("%s %d:%02d"),*Tr(TEXT("Güc"),TEXT("Strength"),TEXT("Güç")),int32(S->Strong)/60,int32(S->Strong)%60),518,FoodY,Hex(0xffd27a),.82f);
  if(S->Food<25)Vital.Cap(WWKeyName(WWKey("Eat")),518,FoodY,false,28);
  FGXPaint(H,W,K).Write(FString::FromInt(FMath::RoundToInt(Life)),452,BarY+16,26,Life<30?Red:Text,TEXT("SemiBold"));
  static const FName Belt[]={NAME_None,"Axe","Pick"};
  const float BarStart=36;
  for(int I=0;I<UE_ARRAY_COUNT(Belt);I++)
  {
   if(I&&C->Inventory->CountOf(Belt[I])<=0)continue;
   const float X=BarStart+I*68,Y=BarY-84;
   const bool Now=I<4&&S->Held==Belt[I];
   Box(X,Y,64,64,GXC::Panel);
   if(Now){Box(X,Y,64,64,GXC::Glow);Box(X,Y+60,64,4,Copper);}
   if(I>0)Icon(H,Belt[I],X+34,Y+(I==1?32:34),I==1?58:48,K); // the axe is a thin stick in its picture
   FGXPaint(H,W,K).Write(FString::FromInt(I+1),X+5,Y+11,18,Now?Copper:Muted,TEXT("SemiBold"));
  }
  if(C->Inventory->CountOf("Lantern")>0)
  {
   const float X=BarStart+(C->Inventory->CountOf("Pick")>0?3:C->Inventory->CountOf("Axe")>0?2:1)*68,Y=BarY-84;
   Box(X,Y,64,64,GXC::Panel);
   if(bLantern){Box(X,Y,64,64,GXC::Glow);Box(X,Y+60,64,4,Copper);}
   Icon(H,"Lantern",X+34,Y+34,48,K);
   FGXPaint(H,W,K).Write(WWKeyName(WWKey("Lamp")),X+5,Y+11,18,bLantern?Copper:Muted,TEXT("SemiBold"));
  }
  if(bCompass&&!bShown)S->Seen.AddUnique("Compass");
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
		if(S->Time<75&&!C->bBuild&&Lift()<=0&&(Voice<=0||OnAir>=0))
		{
			const FString Keys[]={WWKeyName(WWKey("Take")),WWKeyName(WWKey("Tool")),WWKeyName(WWKey("Pack")),WWKeyName(WWKey("Build")),TEXT("Esc")};
			const FString Labels[]={GX("Götür","Use","Al"),GX("Alət","Tool","Alet"),GX("Çanta","Pack","Çanta"),GX("Tikinti","Build","Yapı"),GX("Menyu","Menu","Menü")};
			FGXPaint P(H,W,K);
			float Wide=0;
			for(int I=0;I<5;I++)Wide+=(I?30:0)+FMath::Max(32.f,P.Long(Keys[I],19.2f,TEXT("SemiBold"))+18)+10+P.Long(Labels[I],18);
			float X=FMath::Max(520.f,(W-Wide)/2);
			if(X+Wide<W-20)P.Box(X-14,984,Wide+28,52,GXC::Panel); // the words lie over the hand and bright leaves
			if(X+Wide<W-20)for(int I=0;I<5;I++){X+=P.Cap(Keys[I],X,1010)+10;X+=P.Write(Labels[I],X,1010,18,Text)+30;}
		}
	}
	DrawCoop(H,W,K);
	if(EraShow>0&&Finale<=0&&!C->bBuild)DrawEra(H,W,K);
	else if(SideShow>0&&Finale<=0&&!C->bBuild)DrawSide(H,W,K);
	if(Finale>0)
	{
		// The end of the story, told where the recording was: under the view, which stays clear.
		const FString Ending[]={
			GX("GENESIS işə düşdü. Atmosfer təmizlənməyə başlayır.","GENESIS is running. The air has begun to clear.","GENESIS çalıştı. Atmosfer temizlenmeye başlıyor."),
			GX("Onlar başladı. Sən bitirdin.","They began it. You finished it.","Onlar başlattı. Sen bitirdin."),
			S->Path==2?GX("Açar səndədir. Bu dəfə onu heç kim gizlicə çevirməyəcək.","The switch is yours. This time no one will turn it in secret.","Anahtar sende. Bu kez onu kimse gizlice çevirmeyecek."):GX("Artıq heç bir əl onu söndürə bilməz. Sənin əlin də.","No hand can switch it off now. Not even yours.","Artık hiçbir el onu kapatamaz. Senin elin bile."),
			S->Kept("Fusion")?GX("Yeni çertyoj: molekulyar yığıcı.","A new drawing: the molecular assembler.","Yeni çizim: moleküler birleştirici."):GX("Yeni çertyojlar: sintez reaktoru və molekulyar yığıcı.","New drawings: the fusion reactor and the molecular assembler.","Yeni çizimler: füzyon reaktörü ve moleküler birleştirici.")};
		const FString& Say=Ending[FMath::Clamp(int((18-Finale)/4.5f),0,3)];
		DrawWords(H,TEXT("GENESIS"),Say,924,W,K);
	}
	if(Sleep>0)Box(0,0,W,1080,FLinearColor(0,0,0,FMath::Clamp(1.6f-FMath::Abs(Sleep-1.6f)*1.3f,0.f,1.f)));
	DrawSelf(H,W);
	DrawEnd(H,W,K);
	if(!bFilm&&!bReturn&&DarkFor<=0)DrawToast(H,K);
	if(bHeavy&&!IsModal()){const FString Load=FString::Printf(TEXT("%s   %d / %d"),*GX("Çanta ağırdır","Pack too heavy","Çanta ağır"),Carried(),PackRoom());FGXPaint P(H,W,K);Box(33,860,P.Long(Load,18)+34,36,GXC::Panel);Box(33,860,4,36,Red);P.Write(Load,52,878,18,Red);}
	if(!IsModal()&&(ShowFPS||UWWUserSettings::Get()->bShowFPS))Print(FString::Printf(TEXT("%.0f FPS   %.1f ms"),1.f/Average,Average*1000),W-268,10,Green,.82); // over the goals, not on them
}
#undef GX
