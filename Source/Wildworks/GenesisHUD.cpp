#include "GenesisSession.h"
#include "Engine/LevelStreaming.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWText.h"
#include "WWHUD.h"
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
   if(X>=18&&X<144&&Y>=28&&Y<788&&int(Y-28)%152<134)return 10+int(Y-28)/152;
   X-=OffsetX(Count);Y-=OffsetY(Count);
   if(X<184||Y<102)return -1;
   const int Col=int(X-184)/334,Row=int(Y-102)/350;
   const int Index=Row*4+Col;
   return Col<4&&Row<2&&Index<Count&&int(X-184)%334<318&&int(Y-102)%350<334?Index:-1;
  }
 };
}
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
// Settings: the sections stand down the left, the open section's rows fill the right. The open section is the one the
// chosen row is in, so Up / Down walks through every section and a click on a section jumps to its first row.
static int Section(const TArray<FWWSettingRow>& Rows,int Index)
{
	int S=0;
	for(int I=0;I<=Index&&I<Rows.Num();I++)if(!Rows[I].Change)S=I;
	return S;
}
static FVector2D SettingPos(const TArray<FWWSettingRow>& Rows,int Index,float W,int Open)
{
	if(!Rows[Index].Change)
	{
		int N=0;
		for(int I=0;I<Index;I++)N+=!Rows[I].Change;
		return {W*.5-624,214.+66*N}; // a section tab, 300 x 56
	}
	if(Section(Rows,Index)!=Open)return {-9999,-9999};
	return {W*.5-272,214.+54*(Index-Open-1)}; // a row, 896 x 48
}
// Under the sections: back to the game, to the title screen, out of the game. On the title screen only the first.
static FBox2D SideButton(int I,float W){return FBox2D(FVector2D(W*.5-624,772.+66*I),FVector2D(W*.5-324,828.+66*I));}
static bool IsAction(const FWWSettingRow& Row){return Row.Value()==WWT(TEXT("press right arrow"));}
void UGenesisSession::Click(float X,float Y,float W)
{
	if(Title && !C->bMenu){TitleClick(X,Y,W);return;}
	if(C->bOwuiOpen)return;
	if(C->bMenu)
	{
		const auto& Rows=WWSettingRows();
		const int Open=Section(Rows,C->MenuRow);
		for(int I=0;I<Rows.Num();I++)
		{
			const auto P=SettingPos(Rows,I,W,Open);
			const bool Tab=!Rows[I].Change;
			if(X<P.X||X>P.X+(Tab?300:896)||Y<P.Y||Y>P.Y+(Tab?56:48))continue;
			C->MenuRow=Tab?I+1:I;
			if(Tab)C->Sound(C->UiMove,.5f);
			else if(Rows[I].Set&&X>P.X+500){Drag=I;Rows[I].Set(FMath::Clamp((X-P.X-540)/240,0.f,1.f));} // a bar: it follows the mouse until the button comes up
			else if(X>P.X+520)C->MenuNav(0,IsAction(Rows[I])||X>P.X+708?1:-1);
			break;
		}
		for(int I=0;I<(Title?1:3);I++)
		{
			if(!SideButton(I,W).IsInside(FVector2D(X,Y)))continue;
			C->Sound(C->UiSelect,.6f);
			if(I==0)Command(15);
			else if(I==1)UGameplayStatics::OpenLevel(C,FName(TEXT("/Game/Maps/AnimQA")),true,TEXT("game=/Script/Wildworks.WWGameMode")); // no ?gxplay: the title screen
			else FPlatformMisc::RequestExit(false);
		}
		return;
	}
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
	using namespace GXC;
	auto Box=[&](float X,float Y,float Width,float Height,FLinearColor Color){H.DrawRect(Color,X*K,Y*K,Width*K,Height*K);};
	auto Print=[&](const FString& V,float X,float Y,FLinearColor Col,float Size=1.f)
	{
		H.Text(V,X,Y,Col,FMath::Max(.82f,Size));
	};
	if(!bReady){Print(TEXT("GENESIS   /   Data unavailable"),60,70,Red);return;}
	if(!bPlaced||FParse::Param(FCommandLine::Get(),TEXT("gxloadpreview")))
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
  const float Share=.85f+.14f*(Total>0?float(Loaded)/Total:FMath::Min(PlaceWait/1.5f,1.f));
  const float Left=W*.5f-490;
  Box(Left-24,884,1028,110,Ink);
  Print(Arrived?GX("Ağaclar, daşlar və düşərgə yerləşdirilir","Placing trees, stones and the camp","Ağaçlar, taşlar ve kamp yerleştiriliyor")
   :Total>0?FString::Printf(TEXT("%s   %d / %d"),*GX("Ətrafdakı ərazi gəlir","The land around you arrives","Çevredeki arazi geliyor"),Loaded,Total)
   :GX("Ətrafdakı ərazi gəlir","The land around you arrives","Çevredeki arazi geliyor"),Left,902,Text,1.35f);
  Print(FString::Printf(TEXT("%d %%"),FMath::RoundToInt(100*Share)),Left+900,898,Copper,1.6f);
  Box(Left,950,980,22,Line);
  Box(Left,950,980*Share,22,Copper);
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
	if(C->bMenu)
	{
		Box(0,0,W,1080,FLinearColor(0,.007,.011,.78));
		Box(W/2-672,54,1344,972,Ink);
		Box(W/2-672,54,1344,4,Copper);
		if(Wolf)H.DrawTexture(Wolf,(W/2-630)*K,78*K,106*K,106*K,0,0,1,1);
		if(Kit)H.DrawTexture(Kit,(W/2+520)*K,80*K,90*K,90*K,0,.5f,.5f,.5f);
		Print(GX("Fasilə","PAUSED","DURAKLATILDI"),W/2-494,88,Copper,.87f);
		Print(WWT(TEXT("SETTINGS")),W/2-494,120,Text,1.6);
		Box(W/2-298,214,2,756,Line);
		const auto& Rows=WWSettingRows();
		const int Open=Section(Rows,C->MenuRow);
		for(int I=0;I<Rows.Num();I++)
		{
			const auto& Row=Rows[I]; const auto P=SettingPos(Rows,I,W,Open);
			if(P.X<0)continue;
			const bool On=I==(Row.Change?C->MenuRow:Open);
			if(!Row.Change)
			{
				Box(P.X,P.Y,300,56,On?Hot:Soft);
				if(On)Box(P.X,P.Y,4,56,Copper);
				Print(WWT(*Row.Label),P.X+24,P.Y+16,On?Text:Muted,1.);
				continue;
			}
			Box(P.X,P.Y,896,48,On?Hot:Soft);
			if(On)Box(P.X,P.Y,4,48,Copper);
			Print(WWT(*Row.Label),P.X+22,P.Y+12,On?Text:Muted,.92);
			if(IsAction(Row)) // something that happens once, not a value: a button
			{
				Box(P.X+596,P.Y+7,280,34,On?Copper:Line);
				Print(GX("Tətbiq et","Apply","Uygula"),P.X+690,P.Y+13,On?OnEmber:Text,.84);
			}
			else if(Row.Set) // a range: a bar the mouse drags, with its number beside it
			{
				const float F=FMath::Clamp(Row.Get(),0.f,1.f);
				Box(P.X+540,P.Y+22,240,4,Line);
				Box(P.X+540,P.Y+22,240*F,4,On?Copper:Muted);
				Box(P.X+534+240*F,P.Y+13,12,22,I==Drag||On?Copper:Text);
				Print(Row.Value(),P.X+806,P.Y+12,Text,.9);
			}
			else
			{
				Print(TEXT("<"),P.X+540,P.Y+12,On?Copper:Muted);
				Print(Row.Value(),P.X+580,P.Y+12,Text,.9);
				Print(TEXT(">"),P.X+864,P.Y+12,On?Copper:Muted);
			}
		}
		for(int I=0;I<(Title?1:3);I++)
		{
			const FBox2D B=SideButton(I,W);
			Box(B.Min.X,B.Min.Y,300,56,Soft);
			Box(B.Min.X,B.Max.Y-2,300,2,I==2?Red:I?Line:Copper);
			Print(I==0?(Title?GX("Geri","Back","Geri"):GX("Oyuna qayıt","Back to the game","Oyuna dön")):I==1?GX("Baş menyu","Main menu","Ana menü"):GX("Oyundan çıx","Quit the game","Oyundan çık"),B.Min.X+24,B.Min.Y+15,I?Muted:Text,1.);
		}
		Print(WWT(TEXT("Up / Down select     Left / Right change     Esc close")),W/2-272,988,Muted,.8);
		return;
	}
	if(Title){DrawTitle(H,W,K);return;}
	if(C->bPack&&!ShowSuit){DrawCraft(H,W,K);return;}
	// Pause, pack and construction have separate input and drawing paths.
	if(C->bBuild&&Building.IsNone())
	{
		const FSiteLayout L(W);
  const auto& Entries=Shelves[Shelf];
  const float Z=L.Scale;
  float MX=0,MY=0;
  int Hit=-1;
  if(auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->GetMousePosition(MX,MY))
   Hit=L.Hit(MX/K,MY/K,Entries.Num());
  if(Hit>=0&&Hit!=99&&Hit!=BuildHover)C->Sound(C->UiMove,.2f);
  BuildHover=Hit;
  auto Panel=[&](float X,float Y,float A,float B,FLinearColor Tint){
   Box(L.Left+X*Z,L.Top+Y*Z,A*Z,B*Z,Tint);
  };
  auto Tile=[&](int Id,float X,float Y,float Size){
   if(auto* Atlas=SiteKit[Id/16].Get())
    H.DrawTexture(Atlas,(L.Left+(X-Size/2)*Z)*K,(L.Top+(Y-Size/2)*Z)*K,Size*Z*K,Size*Z*K,
     (Id%4)*.25f+.001f,((Id%16)/4)*.25f+.001f,.248f,.248f);
  };
  static const TArray<FName> Art={"Bench","Chest","Kiln","Base","Wall","Window","Door","Floor","Roof","Stairs","Bio","Pole","Wire","Miner","Smelter","Press","Belt","Splitter","Merger","CoalGen","Pump","Pipe","OilRig","Refinery","FuelGen"};
  Box(0,0,W,1080,Hex(0x061015,.32f));
  Panel(0,0,1540,816,Ink);
  Panel(0,0,162,816,Hex(0x101a1d));
  for(int I=0;I<ShelfCount;I++){
   const float Y=28+152*I;
   Panel(18,Y,126,134,I==Shelf?Hot:Hit==10+I?Line:Soft);
   if(I==Shelf)Panel(18,Y,5,134,Copper);
   Tile(25+I,81,Y+67,I==Shelf?98:82);
  }
  for(int I=0;I<Entries.Num();I++)
   Panel(186+I*30,42,22,5,Copper);
  Panel(184,81,1320,1,Line);
  if(CraftActions)H.DrawTexture(CraftActions,(L.Left+1464*Z)*K,(L.Top+20*Z)*K,44*Z*K,44*Z*K,.75,0,.25,.25);
  for(int I=0;I<Entries.Num();I++){
   const auto& D=S->Catalog->Entries[Entries[I]];
   const float X=184+L.OffsetX(Entries.Num())+334*(I%4),Y=102+L.OffsetY(Entries.Num())+350*(I/4);
   const bool On=Hit==I,Ready=CanMake(D);
   Panel(X,Y,318,334,On?Copper:Line);
   Panel(X+2,Y+2,314,330,On?Hex(0x304043):Hex(0x1b272b));
   const int Id=Art.IndexOfByKey(D.Item);
   if(Id>=0)Tile(Id,X+159,Y+118,On?214:194);
   else Icon(H,D.Item,L.Left+(X+159)*Z,L.Top+(Y+118)*Z,190*Z,K);
   Tile(Ready?30:31,X+293,Y+25,31);
   H.Text(FString::FromInt(I+1),L.Left+(X+14)*Z,L.Top+(Y+10)*Z,On?Copper:Muted,.88f*Z);
   Panel(X+2,Y+234,314,98,Hex(0x10191c));
   const float Pitch=310.f/FMath::Max(1,D.Cost.Num());
   int J=0;
   for(const auto& Need:D.Cost){
    const int Have=C->Inventory->CountOf(Need.Item);
    const float CX=X+159+Pitch*(J++-.5f*(D.Cost.Num()-1));
    Icon(H,Need.Item,L.Left+CX*Z,L.Top+(Y+266)*Z,52*Z,K);
    const FString Count=FString::Printf(TEXT("%d/%d"),Have,Need.Count);
    H.Text(Count,L.Left+(CX-5*Count.Len())*Z,L.Top+(Y+298)*Z,Have>=Need.Count?Green:Red,.9f*Z);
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
		// The core's list, as the observatory still wants it.
		auto CoreText=[&]{FString R;for(const auto& N:CoreNeeds())R+=FString::Printf(TEXT("%s %d/%d   "),*Name(N.Item),WWStacks::Count(S->Core,N.Item),N.Count);return R;};
		const FString Tasks[]={
			GX("E ilə yerdən 3 lif topla","Collect 3 fibre with E","E ile 3 lif topla"),
			GX("Tab ilə çantanı aç və ip hazırla","Open your pack with Tab and make rope","Tab ile ip yap"),
			GX("Daş və budaq topla, balta hazırla","Gather stone and sticks, craft an axe","Taş ve dal topla, balta yap"),
			GX("Balta ilə 8 odun topla","Chop 8 wood","Baltayla 8 odun topla"),
			GX("İş masası qur və külüng hazırla","Place a bench and craft a pickaxe","Tezgah kur ve kazma yap"),
			GX("Sığınacaq tik. Bünövrə, divar, qapı və dam","Build a shelter with walls, door and roof","Temel, duvar, kapı ve çatı kur"),
			GX("Stansiyanın qeydini dinlə","Play the station recording","İstasyon kaydını dinle"),
			GX("Gil və daşdan soba tik","Build a kiln with clay and stone","Kil ve taşla ocak kur"),
			GX("Sobanın yanında külçə hazırla","Craft an ingot near the kiln","Ocağın yanında külçe yap"),
			GX("İş masasında kabel hazırla, generator qur","Make cable near the bench, build a generator","Tezgahta kablo yap, jeneratör kur"),
			GX("Mədən, soba, pres və sandığı birləşdir","Link a miner, smelter, press and storage","Maden, ocak, pres ve sandığı bağla"),
			GX("Su nasosu və kömür generatoru qur","Build a pump and coal plant","Pompa ve kömür santrali kur"),
			GX("Nefti emal et və enerji istehsal et","Refine oil and generate electricity","Petrol işle ve enerji üret"),
			CoreText(),
			GX("Stansiyanı şəbəkəyə bağla və GENESIS-i işə sal","Power the observatory and start GENESIS","İstasyona güç ver ve GENESIS'i başlat"),
			GX("GENESIS işləyir. Hava təmizlənir. Zavodu genişləndir","GENESIS runs. The air clears. Expand your factory","GENESIS çalışıyor. Hava temizleniyor. Fabrikayı büyüt")};
		constexpr int Last=UE_ARRAY_COUNT(Tasks)-1;
		const int Step=FMath::Clamp(S->Chapter,0,Last);
  const float TaskX=W-566;
  const float HourNow=Hour();
  Box(TaskX,36,530,118,Ink);
  Box(TaskX,36,530,36,Soft);
  Print(FString::Printf(TEXT("%s   %02d / %d"),*GX("TAPŞIRIQ","OBJECTIVE","GÖREV"),FMath::Min(Step+1,Last),Last),TaskX+16,42,Copper,.87f);
  Print(Covered?GX("Sığınacaq","Shelter","Barınak"):Wet>.15f?GX("Yağış","Rain","Yağmur"):(Map==1?GX("Səhra","Desert","Çöl"):Slot==TEXT("Genesis_FirVale")?GX("Küknar dərəsi","Fir Vale","Köknar Vadisi"):Map==2?GX("Düzənlik","Plains","Ova"):GX("Meşə","Forest","Orman")),TaskX+310,42,Muted,.87f);
  Print(FString::Printf(TEXT("%02d:%02d"),int(HourNow),int(HourNow*60)%60),TaskX+445,40,Text,1.04f);
  if(Step==0||Step==3)
  {
   const FName Goal=Step==0?"Fiber":"Wood";
   const int Need=Step==0?3:8,Have=C->Inventory->CountOf(Goal);
   Icon(H,Goal,TaskX+41,110,56,K);
   Print(Step==0?GX("Yerdən lif topla","Gather fibre","Yerden lif topla"):GX("Balta ilə odun topla","Chop wood","Odun kes"),TaskX+83,90,Text,1.1f);
   Box(TaskX+338,92,76,32,Line);
   Print(Step==0?TEXT("E"):TEXT("LMB"),TaskX+(Step==0?370:356),96,Copper,1.04f);
   Print(FString::Printf(TEXT("%d / %d"),Have,Need),TaskX+442,93,Text,1.06f);
   for(int I=0;I<Need;I++)Box(TaskX+12+I*506.f/Need,144,506.f/Need-4,4,I<Have?Green:Line);
  }
  else
  {
   Print(Tasks[Step],TaskX+16,94,Text,Tasks[Step].Len()>44?.84f:1.f);
   for(int I=0;I<Last;I++)Box(TaskX+12+I*506.f/Last,144,506.f/Last-4,4,I<Step?Copper:Line);
  }
  if((!S->Recording||Step==13||Step==14)&&Station.IsValid())
		{
			auto P=H.Project(Station->GetActorLocation()+FVector(0,0,295));
			if(P.Z>0)Print(FString::Printf(TEXT("  /  %dm"),int(FVector::Dist(C->GetActorLocation(),Station->GetActorLocation())/100)),P.X/K,P.Y/K,Copper,.94);
		}
		Box(W/2-2,538,4,4,Text);
		FString Msg;
		if(C->bBuild)
		{
			Msg=Name(Building)+(Preview.IsValid()?GX("    R   Döndər    LMB   Qur","    R   Rotate    LMB   Build","    R   Döndür   LMB   Kur"):StartId?GX("    Giriş seç","    Select input","    Giriş seç"):GX("    Çıxış seç","    Select output","    Çıkış seç"));
			if(auto* Def=S->Def(Building))Msg+=TEXT("    ")+Cost(*Def);
		}
		else if(Items.IsValidIndex(Pickup)&&Pending!="Grab")
		{
			const auto Kind=Items[Pickup].Kind;
			H.DrawRect(GXC::Ink,(W/2-58)*K,593*K,116*K,70*K);
   H.Text(TEXT("E"),W/2-43,611,GXC::Copper,1.3f);
   Icon(H,Kind,W/2+20,628,58,K);
  }
		else if(Station.IsValid()&&Focus.Get()==Station.Get())Msg=TEXT("E    /    ")+(!bCoreAsk()||S->Milestones.Contains("Genesis")?Name("Station"):!CoreFull()?GX("Nüvəyə hissələri ver","Give parts to the core","Çekirdeğe parça ver"):GX("GENESIS-i işə sal","Start GENESIS","GENESIS'i başlat"));
		else if(auto* Node=Cast<AWWResourceNode>(Focus.Get());Node&&!Node->bSpent&&Pending!="Chop")
  {
   Msg=Node->RequiredTool==EWWTool::Pickaxe?
    (C->Inventory->CountOf("Pick")?GX("E  basılı saxla","Hold E","E basılı tut"):Name("Pick"))+TEXT("   /   ")+Name(Node->Item)+FString::Printf(TEXT("   %d / %d"),Node->Hits-Node->HitsRemaining(),Node->Hits):
    Name(Node->Item)+TEXT("   /   ")+Name("Axe");
  }
		else if(auto* U=Target())
		{
			Msg=Name(U->Kind)+(S->Def(U->Kind)->Group=="Build"&&(U->Kind=="Base"||U->Kind=="Wall"||U->Kind=="Window"||U->Kind=="Floor"||U->Kind=="Roof"||U->Kind=="Stairs"||U->Kind=="Lamp")?GX("     X   Sök","     X   Take down","     X   Sök"):TEXT("     E   /   X"));
			if(U->Kind=="Bed")Msg=Name(U->Kind)+GX("     E   Səhərə qədər yat     X   Sök","     E   Sleep until morning     X   Take down","     E   Sabaha kadar uyu     X   Sök");
			if(U->Kind=="Campfire")
			{
				const int Left=U->Fuel+WWStacks::Count(U->Input,"Branch")*UGenesisSave::BurnSeconds("Branch")+WWStacks::Count(U->Input,"Wood")*UGenesisSave::BurnSeconds("Wood");
				Msg=Name(U->Kind)+FString::Printf(TEXT("   %d:%02d"),Left/60,Left%60)+GX("     E   Odun at     X   Sök","     E   Add wood     X   Take down","     E   Odun at     X   Sök");
			}
			if (U->Kind=="Chest"||S->Def(U->Kind)->Power!=0||U->Kind=="Pole")
			{
				Box(W-534,194,494,324,Ink);
				Print(Name(U->Kind)+(U->Upgrade?TEXT("  II"):TEXT("  I")),W-505,216,Copper,1.24);
				Print(FString::Printf(TEXT("%.0f / %.0f kW   %s"),U->Demand,U->Supply,*(U->Tripped?GX("E   Yenidən qoş","E   Reset","E   Sıfırla"):U->Live?GX("İşləyir","On","Açık"):GX("Sönülü","Off","Kapalı"))),W-505,269,U->Live?Green:Red);
				auto List=[&](const TArray<FWWStack>& V){FString R;for(auto I:V)R+=FString::Printf(TEXT("%s ×%d   "),*Name(I.Item),I.Count);return R.Left(45);};
				Print(GX("Giriş     ","In     ","Giriş     ")+List(U->Input),W-505,311,Text,.8);
				Print(GX("Çıxış     ","Out   ","Çıkış     ")+List(U->Output),W-505,343,Text,.8);
				Print(GX("1   Götür    2   Yüklə    3   Boşalt","1   Take    2   Load    3   Empty","1   Al    2   Yükle    3   Boşalt"),W-505,393,Green,.84);
				if(S->Def(U->Kind)->Seconds) Print(TEXT("4   Mk II   /   1 × ")+Name("Gear"),W-505,429,Muted,.82);
				if(U->Kind=="Miner")Print(Name(U->Mined()),W-505,465,Copper,.85);
			}
		}
		else if(S->Links.IsValidIndex(Link))Msg=Name(S->Links[Link].Kind)+GX("     X   Sök","     X   Take down","     X   Sök");
		if(!Msg.IsEmpty())
		{
			const float Span=FMath::Clamp(Msg.Len()*13.f+64,240.f,W-96);
			const float Left=(W-Span)*.5f;
			Box(Left,665,Span,54,Ink);
			Box(Left,665,3,54,Preview.IsValid()&&!Valid?Red:Copper);
			Print(Msg,Left+22,678,Text,.92f);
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
  const float Phase=FMath::Frac(Clock*(Life<30?1.85f:1.03f));
  const float Beat=FMath::Exp(-420.f*FMath::Square(Phase-.15f))+.52f*FMath::Exp(-530.f*FMath::Square(Phase-.32f));
  const float BarY=977,Left=94;
  const float Heart=42+Beat*6+HealthFlash*5;
  Box(33,BarY-9,466,56,Hex(0x081318,.83f));
  if(HealthBar)H.DrawTexture(HealthBar,(63-Heart/2)*K,(BarY+22-Heart/2)*K,Heart*K,Heart*K,0,402/724.f,300/2172.f,302/724.f);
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
  Print(FString::FromInt(FMath::RoundToInt(Life)),451,BarY+3,Life<30?Red:Text,1.f);
  static const FName Belt[]={NAME_None,"Axe","Pick"};
  for(int I=0;I<UE_ARRAY_COUNT(Belt);I++)
  {
   if(I&&C->Inventory->CountOf(Belt[I])<=0)continue;
   const float X=36+I*60,Y=BarY-70;
   const bool Now=I<4&&S->Held==Belt[I];
   Box(X,Y,56,56,Ink);
   if(Now)Box(X,Y+52,56,4,Copper);
   if(I>0)Icon(H,Belt[I],X+28,Y+30,44,K);
   H.Text(FString::FromInt(I+1),X+4,Y+1,Now?Copper:Muted,.82f);
  }
  if(C->Inventory->CountOf("Lantern")>0)
  {
   const float X=36+(C->Inventory->CountOf("Pick")>0?3:C->Inventory->CountOf("Axe")>0?2:1)*60,Y=BarY-70;
   Box(X,Y,56,56,Ink);
   if(bLantern)Box(X,Y+52,56,4,Copper);
   Icon(H,"Lantern",X+28,Y+30,46,K);
   H.Text(TEXT("L"),X+4,Y+1,bLantern?Copper:Muted,.82f);
  }
  if(C->bDuck&&!C->bBuild)
  {
   // C held: where things are, set along the top of the screen by their bearing, with how far.
   struct FSpot{FString Label;FVector At;};
   TArray<FSpot> Spots;
   if(Station.IsValid())Spots.Add({Name("Station"),Station->GetActorLocation()});
   for(const auto& D:Deposits)Spots.Add({D.Item=="Stone"?GX("Daş karxanası","Stone quarry","Taş ocağı"):D.Item=="Oil"?GX("Neft gölməçəsi","Oil seep","Petrol sızıntısı"):D.Item=="Coal"?GX("Kömür yatağı","Coal deposit","Kömür yatağı"):GX("Dəmir yatağı","Iron deposit","Demir yatağı"),D.Pos});
   if(!Mud.IsEmpty())Spots.Add({GX("Su","Water","Su"),FVector(Mud[0])});
   const float Facing=C->GetControlRotation().Yaw,Half=390;
   Box(W/2-Half-70,24,2*Half+140,92,Ink);
   Box(W/2-Half,100,2*Half,2,Line);
   Box(W/2-1,92,2,16,Muted);
   int Row=0;
   for(const auto& P:Spots)
   {
    const FVector To=P.At-C->GetActorLocation();
    const float Turn=FMath::FindDeltaAngleDegrees(Facing,float(To.Rotation().Yaw));
    const bool Ahead=FMath::Abs(Turn)<65;
    const float X=W/2+FMath::Clamp(Turn/65,-1.f,1.f)*Half;
    const FString Far=FString::Printf(TEXT("%s%s   %d m%s"),!Ahead&&Turn<0?TEXT("<   "):TEXT(""),*P.Label,FMath::RoundToInt(float(To.Size2D())/100),!Ahead&&Turn>0?TEXT("   >"):TEXT(""));
    Box(X-2,88,4,24,Ahead?Copper:Muted);
    H.Text(Far,FMath::Clamp(X-Far.Len()*3.5f,W/2-Half-60,W/2+Half+60-Far.Len()*7.f),32+26*(Row++%2),Ahead?Text:Muted,.82f);
   }
  }
  if(Voice>0)
		{
			int N=Voice>12?0:Voice>8?1:Voice>4?2:3;
			const FString LinesAZ[]={GX("Bu qeydi eşidirsənsə, müşahidə stansiyası hələ də işləyir.","If you hear this, the observatory is still running.","Bu kaydı duyuyorsan istasyon hâlâ çalışıyor."),GX("Atmosferdəki dəyişiklik təbii deyil.","The atmospheric change is unnatural.","Atmosferdeki değişim doğal değil."),GX("Biz onu dayandıra biləcək sistemi qurmuşduq.","We built a system that could stop it.","Bunu durdurabilecek sistemi kurduk."),GX("Amma GENESIS-i işə salmağa vaxtımız çatmadı.","But we ran out of time to activate GENESIS.","Ama GENESIS'i başlatmaya zaman kalmadı.")};
			Box(W/2-430,850,860,70,Ink);Print(LinesAZ[N],W/2-407,868,Text);
		}
		if(S->Time<45&&!C->bBuild&&Voice<=0)
		{
			const FString Keys[]={TEXT("E"),TEXT("Q"),TEXT("Tab"),TEXT("B"),TEXT("Esc")};
			const FString Labels[]={GX("Götür","Use","Al"),GX("Alət","Tool","Alet"),GX("Çanta","Pack","Çanta"),GX("Tikinti","Build","Yapı"),GX("Menyu","Menu","Menü")};
			const float L=FMath::Max(392.f,W*.5f-350);
			if(L+700<W)
			{
				Box(L,981,700,59,Ink);
				for(int I=0;I<5;I++)
				{
					const float X=L+12+138*I;
					Box(X,993,48,35,Line);
					Print(Keys[I],X+(Keys[I].Len()>1?7:17),998,Copper,.77f);
					Print(Labels[I],X+57,998,Text,.78f);
				}
			}
		}
	}
	if(Finale>0)
	{
		// The end of the story, told where the recording was: under the view, which stays clear.
		const FString Ending[]={
			GX("GENESIS işə düşdü. Atmosfer təmizlənməyə başlayır.","GENESIS is running. The air has begun to clear.","GENESIS çalıştı. Atmosfer temizlenmeye başlıyor."),
			GX("Onlar başladı. Sən bitirdin.","They began it. You finished it.","Onlar başlattı. Sen bitirdin."),
			GX("Yalın əllə gəldin, planetə nəfəs verdin.","You came with empty hands and gave a planet its breath.","Boş ellerle geldin, bir gezegene nefes verdin."),
			GX("Vadi indi sənindir. İstədiyin qədər tik.","The valley is yours now. Build as far as you like.","Vadi artık senin. Dilediğin kadar inşa et.")};
		const FString& Say=Ending[FMath::Clamp(int((18-Finale)/4.5f),0,3)];
		Box(W/2-430,840,860,84,Ink);Box(W/2-430,840,4,84,Copper);
		Print(TEXT("GENESIS"),W/2-404,850,Copper,.87f);Print(Say,W/2-404,880,Text,1.1f);
	}
	if(Sleep>0)Box(0,0,W,1080,FLinearColor(0,0,0,FMath::Clamp(1.6f-FMath::Abs(Sleep-1.6f)*1.3f,0.f,1.f)));
	if(ToastTime>0){Box(36,52,FMath::Max(460.f,Toast.Len()*8.6f+48),51,Ink);Box(36,52,4,51,Green);Print(Toast,58,64,Text,.84);}
	if(!IsModal()&&(ShowFPS||UWWUserSettings::Get()->bShowFPS))Print(FString::Printf(TEXT("%.0f FPS   %.1f ms"),1.f/Average,Average*1000),W-268,165,Green,.82);
}
#undef GX
