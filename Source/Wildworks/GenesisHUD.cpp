#include "GenesisSession.h"
#include "Engine/LevelStreaming.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWIsland.h"
#include "WWStream.h"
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
// Settings: the sections stand down the left, the open section's rows fill the right. The open section is the one the
// chosen row is in, so Up / Down walks through every section and a click on a section jumps to its first row.
static int Section(const TArray<FWWSettingRow>& Rows,int Index)
{
	int S=0;
	for(int I=0;I<=Index&&I<Rows.Num();I++)if(!Rows[I].Change)S=I;
	return S;
}
static float SettingStep(const TArray<FWWSettingRow>& Rows,int Open) // a long section stands closer, so that its last row does not lie on the help line at 988
{
	int N=0;
	while(Rows.IsValidIndex(Open+1+N)&&Rows[Open+1+N].Change)N++;
	return FMath::Min(54.f,762.f/FMath::Max(1,N));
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
	return {W*.5-272,214.+SettingStep(Rows,Open)*(Index-Open-1)}; // a row, 896 wide, 6 lower than the step
}
// Under the sections: back to the game, to the title screen, out of the game, and above them (3) the places to save in. On the title screen only the first.
static FBox2D SideButton(int I,float W){const double Y=I==3?706.:772.+66*I;return FBox2D(FVector2D(W*.5-624,Y),FVector2D(W*.5-324,Y+56));}
static bool IsAction(const FWWSettingRow& Row){return Row.Value()==WWT(TEXT("press right arrow"));}
void UGenesisSession::Click(float X,float Y,float W)
{
	if(Title && !C->bMenu){TitleClick(X,Y,W);return;}
	if(bSlots){SlotClick(X,Y,W);return;}
	if(Dead>0){DeadClick(X,Y,W);return;}
	if(C->bOwuiOpen||!WWKeyWait.IsNone())return;
	if(C->bMenu)
	{
		const auto& Rows=WWSettingRows();
		const int Open=Section(Rows,C->MenuRow);
		for(int I=0;I<Rows.Num();I++)
		{
			const auto P=SettingPos(Rows,I,W,Open);
			const bool Tab=!Rows[I].Change;
			if(X<P.X||X>P.X+(Tab?300:896)||Y<P.Y||Y>P.Y+(Tab?56:SettingStep(Rows,Open)-6))continue;
			C->MenuRow=Tab?I+1:I;
			if(Tab)C->Sound(C->UiMove,.5f);
			else if(Rows[I].Set&&X>P.X+500){Drag=I;Rows[I].Set(FMath::Clamp((X-P.X-540)/240,0.f,1.f));} // a bar: it follows the mouse until the button comes up
			else if(X>P.X+520)C->MenuNav(0,IsAction(Rows[I])||X>P.X+708?1:-1);
			break;
		}
		for(int I=0;I<(Title?1:4);I++)
		{
			if(!SideButton(I,W).IsInside(FVector2D(X,Y)))continue;
			C->Sound(C->UiSelect,.6f);
			if(I==0)Command(15);
			else if(I==3)OpenSlots();
			else if(I==1)UGameplayStatics::OpenLevel(C,FName(TEXT("/Game/Maps/AnimQA")),true,TEXT("game=/Script/Wildworks.WWGameMode")); // no ?gxplay: the title screen
			else FPlatformMisc::RequestExit(false);
		}
		return;
	}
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
	using namespace GXC;
	if(bReady)Listen();
	auto Box=[&](float X,float Y,float Width,float Height,FLinearColor Color){H.DrawRect(Color,X*K,Y*K,Width*K,Height*K);};
	auto Print=[&](const FString& V,float X,float Y,FLinearColor Col,float Size=1.f)
	{
		H.Text(V,X,Y,Col,FMath::Max(.82f,Size));
	};
	if(!bReady){Print(TEXT("GENESIS   /   Data unavailable"),60,70,Red);return;}
	if(C->Dive>0)Box(0,0,W,1080,FLinearColor(.006f,.035f,.04f,FMath::Min(.9f,C->Dive/14))); // the eye is under the water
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
	if(bSlots){DrawSlots(H,W,K);return;}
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
		const float High=SettingStep(Rows,Open)-6,Lift=(48-High)/2; // the words were set for a row of 48
		for(int I=0;I<Rows.Num();I++)
		{
			const auto& Row=Rows[I]; auto P=SettingPos(Rows,I,W,Open);
			if(P.X<0)continue;
			const bool On=I==(Row.Change?C->MenuRow:Open);
			if(!Row.Change)
			{
				Box(P.X,P.Y,300,56,On?Hot:Soft);
				if(On)Box(P.X,P.Y,4,56,Copper);
				Print(WWT(*Row.Label),P.X+24,P.Y+16,On?Text:Muted,1.);
				continue;
			}
			Box(P.X,P.Y,896,High,On?Hot:Soft);
			if(On)Box(P.X,P.Y,4,High,Copper);
			P.Y-=Lift;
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
		for(int I=0;I<(Title?1:4);I++)
		{
			const FBox2D B=SideButton(I,W);
			Box(B.Min.X,B.Min.Y,300,56,Soft);
			Box(B.Min.X,B.Max.Y-2,300,2,I==2?Red:I==1?Line:Copper);
			Print(I==0?(Title?GX("Geri","Back","Geri"):GX("Oyuna qayıt","Back to the game","Oyuna dön")):I==1?GX("Baş menyu","Main menu","Ana menü"):I==3?GX("Yadda saxla","Save game","Oyunu kaydet"):GX("Oyundan çıx","Quit the game","Oyundan çık"),B.Min.X+24,B.Min.Y+15,I==1||I==2?Muted:Text,1.);
		}
		Print(WWT(TEXT("Up / Down select     Left / Right change     Esc close")),W/2-272,988,Muted,.8);
		return;
	}
	if(Title){DrawTitle(H,W,K);return;}
	if(bLedger){DrawLedger(H,W,K);return;}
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
  static const FName Face[ShelfCount]={"Campfire","Base","Platform","Windmill","Pole","Smelter","Belt","Pump"};
  auto Draw1=[&](FName K1,float X,float Y,float Size){if(const int Id=Art.IndexOfByKey(K1);Id>=0&&!Pictured(K1))Tile(Id,X,Y,Size);else Icon(H,K1,L.Left+X*Z,L.Top+Y*Z,Size*.95f*Z,K);}; // as it will stand there; the old sheet only for what has no picture of its own
  for(int I=0;I<ShelfCount;I++){
   const float Y=22+97*I;
   Panel(18,Y,126,88,I==Shelf?Hot:Hit==10+I?Line:Soft);
   if(I==Shelf)Panel(18,Y,5,88,Copper);
   if(!Shelves[I].IsEmpty())Draw1(Face[I],81,Y+44,I==Shelf?80:70);
  }
  if(Entries.IsEmpty())H.Text(GX("Bu bölmə sonrakı dövrlərdə açılır","This shelf opens in a later era","Bu bölüm sonraki çağlarda açılır"),L.Left+560*Z,L.Top+390*Z,Muted,1.1f*Z);
  for(int I=0;I<Entries.Num();I++)
   Panel(186+I*30,42,22,5,Copper);
  Panel(184,81,1320,1,Line);
  H.Text(GX("Tikinti: yerə qoyulanlar","Build: what stands on the ground","Yapı: yere konanlar"),L.Left+186*Z,L.Top+12*Z,Text,1.02f*Z);
  H.Text(Sources(),L.Left+186*Z,L.Top+54*Z,Muted,.9f*Z);
  if(CraftActions)H.DrawTexture(CraftActions,(L.Left+1464*Z)*K,(L.Top+20*Z)*K,44*Z*K,44*Z*K,.75,0,.25,.25);
  for(int I=0;I<Entries.Num();I++){
   const auto& D=S->Catalog->Entries[Entries[I]];
   const float X=184+L.OffsetX(Entries.Num())+334*(I%4),Y=102+L.OffsetY(Entries.Num())+350*(I/4);
   const bool On=Hit==I,Ready=CanMake(D);
   Panel(X,Y,318,334,On?Copper:Line);
   Panel(X+2,Y+2,314,330,On?Hex(0x304043):Hex(0x1b272b));
   Draw1(D.Item,X+159,Y+112,On?200:184);
   H.Text(Name(D.Item),L.Left+(X+14)*Z,L.Top+(Y+206)*Z,Text,.88f*Z);
   if(D.Item=="Bench"||D.Item=="Kiln")H.Text(D.Item=="Bench"?GX("Alət və hissələr burada düzəlir","Tools and parts are made here","Alet ve parçalar burada yapılır"):GX("Filiz burada külçəyə əriyir","Ore is smelted into ingots here","Cevher burada külçe olur"),L.Left+(X+14)*Z,L.Top+(Y+186)*Z,Muted,.7f*Z);
   if(D.Power)H.Text(FString::Printf(TEXT("%+.0f kW"),D.Power),L.Left+(X+228)*Z,L.Top+(Y+206)*Z,D.Power>0?Green:Muted,.84f*Z);
   Tile(Ready?30:31,X+293,Y+25,31);
   H.Text(FString::FromInt(I+1),L.Left+(X+14)*Z,L.Top+(Y+10)*Z,On?Copper:Muted,.88f*Z);
   Panel(X+2,Y+234,314,98,Hex(0x10191c));
   const float Pitch=310.f/FMath::Max(1,D.Cost.Num());
   int J=0;
   for(const auto& Need:D.Cost){
    const int Have=Has(Need.Item);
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
		static const bool bShown=FParse::Param(FCommandLine::Get(),TEXT("gxcompass")); // dev: the compass as if its key were held
		auto* Own=Cast<APlayerController>(C->GetController());
		const bool bCompass=Own&&(Own->IsInputKeyDown(WWKey("Page"))||bShown)&&!C->bBuild;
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
			if(P.Z<=0||X<60||X>W-60||Y<60||Y>1020)return;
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
		if(C->bBuild)
		{
			Msg=Name(Building)+(Preview.IsValid()?GX("    R   Döndər    LMB   Qur","    R   Rotate    LMB   Build","    R   Döndür   LMB   Kur"):Building=="Wire"?(StartId?GX("    İkinci yuvanı seç","    Select the second socket","    İkinci prizi seç"):GX("    Yuva seç","    Select a socket","    Priz seç")):!StartId?GX("    Çıxış və ya giriş seç","    Select an output or an input","    Çıkış veya giriş seç"):StartOut?GX("    Giriş seç","    Select input","    Giriş seç"):GX("    Çıxış seç","    Select output","    Çıkış seç"));
			if(Preview.IsValid()&&!Preview->IsHidden()&&!Valid)Msg=Name(Building)+TEXT("     ")+WhyNotHere(); // red, and why
			if(UGenesisSave::Laid(Building)&&StartId)Msg+=GX("    və ya yerə dirək qoy    Təkər   Hündürlük","    or set a post on the ground    Wheel   Height","    veya yere direk koy    Teker   Yükseklik")+FString::Printf(TEXT("   %.1f m"),(62+BeltUp)/100.f)+(BeltPosts.IsEmpty()?FString():GX("    R   Dirəyi geri al","    R   Take the post back","    R   Direği geri al"));
			if(Building=="Platform"&&Raise>0)Msg+=FString::Printf(TEXT("    +%d m"),Raise/100);
			if(Building=="Platform")Msg+=GX("    Təkər   Hündürlük","    Wheel   Height","    Teker   Yükseklik");
			if(Building=="RoofSlope"||Building=="RoofPeak")Msg+=GX("    Təkər   Bir və ya iki tərəfə","    Wheel   One fall or two","    Teker   Tek veya çift eğim");
			if(auto* Def=S->Def(Building))Msg+=TEXT("    ")+Cost(*Def);
		}
		else if(Items.IsValidIndex(Pickup)&&Pending!="Grab")
		{
			const auto Kind=Items[Pickup].Kind;
			H.DrawRect(GXC::Ink,(W/2-58)*K,593*K,116*K,70*K);
   H.Text(WWKeyName(WWKey("Take")),W/2-43,611,GXC::Copper,1.3f);
   Icon(H,Kind,W/2+20,628,58,K);
   const int32 Lies=Items[Pickup].Count,Free=Kind=="Bag"?1:RoomFor(Kind);
   if(Lies>1)H.Text(FString::Printf(TEXT("×%d"),Lies),W/2+64,617,GXC::Text,1.f);
   if(Free<(Items[Pickup].Id<0?1:Lies)) // seen before the hand goes out
   {
    H.DrawRect(GXC::Red,(W/2-58)*K,663*K,116*K,3*K);
    H.Middle(C->Inventory->CountOf(Kind)+Lies>ItemMost?GX("Bundan artıq götürmək olmur","You cannot carry more of it","Bundan fazlası taşınmaz"):GX("Çanta doludur","The pack is full","Çanta dolu"),W/2,672,GXC::Red,1.f);
   }
  }
		else if(Station.IsValid()&&Focus.Get()==Station.Get())Msg=TEXT("E    /    ")+(!bCoreAsk()||S->Milestones.Contains("Genesis")?Name("Station"):!S->Seen.Contains("Confession")?GX("Cihazları dinlə","Listen to the instruments","Cihazları dinle"):!CoreFull()?GX("Nüvəyə hissələri ver","Give parts to the core","Çekirdeğe parça ver")+[&]{FString R;for(const auto& N:CoreNeeds())R+=FString::Printf(TEXT("    %s %d/%d"),*Name(N.Item),WWStacks::Count(S->Core,N.Item),N.Count);return R;}():GX("GENESIS-i işə sal","Start GENESIS","GENESIS'i başlat"));
		else if(!NoteOf(Focus.Get()).IsNone())Msg=bNote?FString():WWKeyName(WWKey("Take"))+(NoteOf(Focus.Get())=="chart"?GX("    /    Xəritəyə bax","    /    Look at the chart","    /    Haritaya bak"):GX("    /    Qeydi oxu","    /    Read the note","    /    Notu oku"));
		else if(PlaceOf(Focus.Get())>=0)Msg=GX("E    /    Tapılan qeydi dinlə","E    /    Play the note left here","E    /    Bırakılan notu dinle");
		else if(auto* Node=Cast<AWWResourceNode>(Focus.Get());Node&&!Node->bSpent&&Pending!="Chop")
  {
   Msg=Node->RequiredTool==EWWTool::Pickaxe?
    (C->Inventory->CountOf("Pick")?GX("E  basılı saxla","Hold E","E basılı tut"):GX("Külüng lazımdır: iş masasında düzəlt","Needs a pickaxe: make one at the workbench","Kazma gerekli: tezgahta yap"))+TEXT("   /   ")+Name(Node->Item)+FString::Printf(TEXT("   %d / %d"),Node->Hits-Node->HitsRemaining(),Node->Hits):
    Name(Node->Item)+TEXT("   /   ")+Name("Axe");
   if(TooFar(Node)&&(Node->RequiredTool!=EWWTool::Pickaxe||C->Inventory->CountOf("Pick")))Msg=Name(Node->Item)+GX("   /   Yaxınlaş","   /   Come nearer","   /   Yaklaş");
  }
		else if(TooBig(Focus.Get()))Msg=GX("Külüng üçün çox böyükdür. Bu yatağı mədən maşını qazar","Too big for a pickaxe. A miner can work this bed","Kazma için çok büyük. Bu yatağı maden makinesi kazar");
		else if(auto* U=Target())
		{
			Msg=Name(U->Kind)+(S->Def(U->Kind)->Group=="Build"&&(U->Kind=="Base"||U->Kind=="Wall"||U->Kind=="Window"||U->Kind=="Floor"||U->Kind=="Roof"||U->Kind=="Stairs"||U->Kind=="Lamp"||U->Kind=="Platform"||U->Kind=="Ramp"||U->Kind=="Pole"||U->Kind=="Tower"||U->Kind=="Socket"||UGenesisSave::Packs(U->Kind))?GX("     X   Sök","     X   Take down","     X   Sök"):TEXT("     E   /   X"));
			if(U->Kind=="DronePort"&&S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind=="Air"&&L.From==U->Id;}))Msg+=GX("   (əvvəl dron, sonra meydança)","   (the drone first, then the port)","   (önce dron, sonra istasyon)");
			if(U->Kind=="DronePort"&&U->Live)Msg+=TEXT("     ")+WWKeyName(WWKey("Photo"))+GX("   Kameralı dron","   Camera drone","   Kameralı dron");
			if(U->Kind=="Bench")Msg=Name(U->Kind)+GX("     E   Hissə düzəlt     X   Sök","     E   Make parts     X   Take down","     E   Parça yap     X   Sök");
			if(U->Kind=="Kiln")Msg=Name(U->Kind)+GX("     E   Filiz ərit     X   Sök","     E   Smelt ore     X   Take down","     E   Cevher erit     X   Sök");
			if(U->Kind=="Kiln")
			{
				if(const int32 In=S->InKiln(*U))Msg=Name(U->Kind)+FString::Printf(TEXT("     %s %d   %.0f %%"),*Name(U->Recipe),In,100*U->Progress/UGenesisSave::SmeltSeconds)+GX("     E   Filiz ərit","     E   Smelt ore","     E   Cevher erit");
				if(!U->Output.IsEmpty())Msg=Name(U->Output[0].Item)+FString::Printf(TEXT("   %d     E"),U->Output[0].Count);
			}
			if(U->Kind=="Bed")Msg=Name(U->Kind)+GX("     E   Səhərə qədər yat     X   Sök","     E   Sleep until morning     X   Take down","     E   Sabaha kadar uyu     X   Sök");
			if(U->Kind=="Campfire")
			{
				const int Left=U->Fuel+WWStacks::Count(U->Input,"Branch")*UGenesisSave::BurnSeconds("Branch")+WWStacks::Count(U->Input,"Wood")*UGenesisSave::BurnSeconds("Wood");
				Msg=Name(U->Kind)+FString::Printf(TEXT("   %d:%02d"),Left/60,Left%60)+GX("     E   Odun və ya ət qoy     X   Sök","     E   Add wood or meat     X   Take down","     E   Odun veya et koy     X   Sök");
				bool Cooks=false;
				for(FName Raw:{FName("Meat"),FName("Fish")})if(const int32 N=WWStacks::Count(U->Input,Raw)){Msg+=FString::Printf(TEXT("     %s %d"),*Name(Raw),N)+(Cooks?FString():FString::Printf(TEXT("   %.0f %%"),100*U->Progress/UGenesisSave::CookSeconds));Cooks=true;}
				if(Cooks&&!U->Live)Msg+=GX("   yanmır, odun qoy","   not burning, add wood","   yanmıyor, odun koy");
				for(FName Made:{FName("FishRoast"),FName("Roast")})if(const int32 N=WWStacks::Count(U->Output,Made))Msg=Name(Made)+FString::Printf(TEXT("   %d     E"),N);
			}
			const auto& Def=*S->Def(U->Kind);
			if(U->Kind=="Switch")Msg=Name(U->Kind)+(U->Open?GX("     E   Qoş","     E   Switch on","     E   Aç"):GX("     E   Söndür","     E   Switch off","     E   Kapat"))+GX("     X   Sök","     X   Take down","     X   Sök");
			if(U->Kind=="Trap")Msg=Name(U->Kind)+(U->Output.IsEmpty()?FString::Printf(TEXT("   %.0f %%"),100*U->Progress/UGenesisSave::TrapSeconds)+(U->Calm<1?GX("   maşınlar heyvanları qorxudur","   machines near by scare the game away","   yakındaki makineler hayvanları ürkütüyor"):FString()):FString::Printf(TEXT("   %s %d     E"),*Name("Meat"),WWStacks::Count(U->Output,"Meat")))+GX("     X   Sök","     X   Take down","     X   Sök");
			if(U->Kind=="SaltRack")
			{
				const int32 Done=WWStacks::Count(U->Output,"DriedMeat"),Raw=WWStacks::Count(U->Input,"Meat")+WWStacks::Count(U->Input,"Fish"),Salted=WWStacks::Count(U->Input,"Salt");
				Msg=Done?Name("DriedMeat")+FString::Printf(TEXT("   %d     E"),Done):Name(U->Kind)+FString::Printf(TEXT("   %s %d   %s %d   "),*Name("Meat"),Raw,*Name("Salt"),Salted)+(Raw&&Salted?FString::Printf(TEXT("%.0f %%"),100*U->Progress/UGenesisSave::DrySeconds):FString())+GX("     E   Ət və duz qoy     X   Sök","     E   Add meat and salt     X   Take down","     E   Et ve tuz koy     X   Sök");
			}
			if(U->Kind=="FishTrap")Msg=Name(U->Kind)+(U->Output.IsEmpty()?FString::Printf(TEXT("   %.0f %%"),100*U->Progress/UGenesisSave::FishSeconds)+(U->Calm<1?GX("   yaxındakı səbətlər balığı bölüşür","   the baskets near by share the fish","   yakındaki sepetler balığı paylaşıyor"):FString()):FString::Printf(TEXT("   %s %d     E"),*Name("Fish"),WWStacks::Count(U->Output,"Fish")))+GX("     X   Sök","     X   Take down","     X   Sök");
			if(U->Kind=="Windmill")Msg=Name(U->Kind)+FString::Printf(TEXT("   %.1f / %.0f kW"),Def.Power*S->Gale(*U),Def.Power)+(U->Calm<1?GX("   qonşu turbin küləyi kəsir","   a turbine near by takes its wind","   yakındaki türbin rüzgârı kesiyor"):FString())+GX("     X   Sök","     X   Take down","     X   Sök");
			if(UGenesisSave::Crate(U->Kind)||U->Kind=="Tank"||(Def.Power!=0&&U->Kind!="Lamp"&&U->Kind!="Windmill"))
			{
				const float X=W-566;float Y=400;
				const auto* Now=S->Recipe(*U);
				Box(X,Y,530,290,Ink);Box(X,Y,530,40,Soft);
				const float Pace=S->Pace(*U);
				const bool Marked=Def.Seconds>0&&!UGenesisSave::Relay(U->Kind);
				Print(Name(U->Kind)+(!Marked?TEXT(""):U->Mark==3?TEXT("  III"):U->Mark==2?TEXT("  II"):TEXT("  I")),X+16,Y+8,Copper,1.1f);
				if(UGenesisSave::Store(U->Kind)){int32 N=0;for(const auto& Held1:U->Input)N+=Held1.Count;Print(FString::Printf(TEXT("%d / %d"),N,UGenesisSave::Capacity(U->Kind)),X+(Def.Power?290:420),Y+9,N>=UGenesisSave::Capacity(U->Kind)?Red:Muted,.92f);if(N>=UGenesisSave::Capacity(U->Kind))Print(GX("DOLU","FULL","DOLU"),X+(Def.Power?230:350),Y+9,Red,.92f);}
				if(Def.Power)Print(FString::Printf(TEXT("%+.0f kW"),Def.Power*(Def.Power<0?U->Rate():1.f)),X+420,Y+9,Def.Power>0?Green:Muted,.92f);
				Y+=54;
				if(U->Kind=="Tank")
				{
					const int32 N=U->Input.IsEmpty()?0:U->Input[0].Count;
					if(N)Icon(H,U->Input[0].Item,X+46,Y+26,52,K);
					Print(N?Name(U->Input[0].Item)+FString::Printf(TEXT("   %d / %d"),N,UGenesisSave::TankRoom):GX("Boşdur","Empty","Boş"),X+(N?86:16),Y+16,Text,.96f);
					Box(X+16,Y+76,498,5,Line);Box(X+16,Y+76,498.f*N/UGenesisSave::TankRoom,5,Copper);
				}
				else if(U->Kind=="Sorter")
				{
					if(!U->Recipe.IsNone())Icon(H,U->Recipe,X+46,Y+26,52,K);
					Print(U->Recipe.IsNone()?GX("Süzgəc yoxdur: hər şey hər yana","No filter: anything goes anywhere","Filtre yok: her şey her yöne"):Name(U->Recipe)+GX("   önə, qalanı yanlara","   to the front, the rest to the sides","   öne, kalanı yanlara"),X+(U->Recipe.IsNone()?16:86),Y+16,Text,.92f);
				}
				else if(U->Kind=="DronePort"||U->Kind=="CableTower")
				{
					// The drones or cabins that leave from here and those that come.
					const bool Roped=U->Kind=="CableTower";
					float Line1=Y;
					for(const auto& L:S->Links)
					{
						if(!UGenesisSave::Flies(L.Kind)||(L.From!=U->Id&&L.To!=U->Id)||Line1>Y+50)continue;
						const bool Out=L.From==U->Id;
						const int32 Most=UGenesisSave::FlyLoad(L.Kind);
						const float Round=2*L.Length/UGenesisSave::FlySpeed(L.Kind)+.2f*Most;
						Print(FString::Printf(TEXT("%s   %.0f m   %d / %d   %.0f / %s"),*(Roped?Out?GX("Gedən kabina","Cabin out","Giden kabin"):GX("Gələn kabina","Cabin in","Gelen kabin"):Out?GX("Gedən dron","Drone out","Giden dron"):GX("Gələn dron","Drone in","Gelen dron")),L.Length/100,L.Load.Num(),Most,60*Most/Round,*GX("dəq","min","dk")),X+16,Line1,Text,.86f);
						Line1+=25;
					}
					if(Line1==Y&&Roped)Print(GX("Kanat yoxdur. B: Kanat yolu seç, iki dirəyi göstər","No rope. B: choose Cable way, point at two towers","Halat yok. B: Teleferik hattı seç, iki direği göster"),X+16,Y,Muted,.86f);
					else if(Line1==Y)Print(GX("Dron yoxdur. B: Dron seç, iki meydançanı göstər","No drone. B: choose Drone, point at two ports","Dron yok. B: Dron seç, iki istasyonu göster"),X+16,Y,Muted,.86f);
				}
				else if(U->Kind=="TruckStop")
				{
					Print(U->Open?GX("Yük maşını burada boşalır","A truck is emptied here","Kamyon burada boşaltılır"):GX("Yük maşını burada dolur","A truck is loaded here","Kamyon burada yüklenir"),X+16,Y,Text,.92f);
					int32 Calls=0,Aboard1=0;
					for(const auto& T:S->Trucks)if(T.Knows&&T.Halts.ContainsByPredicate([&](const FGXHalt& Stop){return Stop.Id==U->Id;})){Calls++;for(const auto& In:T.Load)Aboard1+=In.Count;}
					Print(Calls?FString::Printf(TEXT("%s %d     %d / %d"),*GX("Gələn yük maşını:","Trucks that call:","Uğrayan kamyon:"),Calls,Aboard1,Calls*UGenesisSave::TruckRoom):GX("Yük maşını yoxdur. Düzəlt, bura qoy, o biri dayanacağa sürüb qayıt","No truck. Craft one, put it here, drive to the other stop and back","Kamyon yok. Üret, buraya koy, diğer durağa sürüp dön"),X+16,Y+27,Muted,.82f);
				}
				else if(U->Kind=="Miner")
				{
					Icon(H,U->Mined(),X+46,Y+26,52,K);
					Print(FString::Printf(TEXT("%s%s   %.0f / %s"),*Name(U->Mined()),U->Rich>1?TEXT("  x2"):TEXT(""),60/Def.Seconds*Pace*U->Rich,*GX("dəq","min","dk")),X+86,Y+16,Text,.96f);
				}
				else if(Now)
				{
					// Parts, an arrow, what comes out and how fast.
					float At=X+40;
					for(const auto& F:Now->Feed){Icon(H,F.Item,At,Y+22,48,K);Print(FString::Printf(TEXT("%d/%d"),WWStacks::Count(U->Input,F.Item),F.Count),At-18,Y+48,WWStacks::Count(U->Input,F.Item)>=F.Count?Green:Red,.82f);At+=66;}
					if(!Now->Feed.IsEmpty()){Print(TEXT(">"),At-14,Y+12,Copper,1.1f);At+=34;}
					Icon(H,S->Product(*U),At,Y+22,54,K);
					Print(Name(Now->Item),At+38,Y+4,Text,.96f);
					Print(FString::Printf(TEXT("%.0f / %s"),60/(Now->Time>0?Now->Time:Def.Seconds)*Pace,*GX("dəq","min","dk")),At+38,Y+28,Muted,.84f);
				}
				if(Def.Seconds)
				{
					const float Full=Now&&Now->Time>0?Now->Time:Def.Seconds;
					Box(X+16,Y+76,498,5,Line);Box(X+16,Y+76,498*FMath::Clamp(U->Progress/Full,0.f,1.f),5,U->Live?Copper:Muted);
				}
				auto List=[&](const TArray<FWWStack>& V){FString R;for(const auto& T:V)R+=FString::Printf(TEXT("%s %d   "),*Name(T.Item),T.Count);return R.Left(46);};
				if(UGenesisSave::Crate(U->Kind)) // what lies in it, most of all first
				{
					auto Most=U->Input;Most.StableSort([](const FWWStack& A,const FWWStack& B){return A.Count>B.Count;});
					for(int32 I=0;I<Most.Num()&&I<7;I++){Icon(H,Most[I].Item,X+44+66*I,Y+60,52,K);Print(FString::FromInt(Most[I].Count),X+30+66*I,Y+94,Text,.86f);}
					if(Most.Num()>7)Print(FString::Printf(TEXT("+%d"),Most.Num()-7),X+484,Y+50,Muted,.92f);
				}
				else Print(GX("Giriş     ","In     ","Giriş     ")+List(U->Input),X+16,Y+94,Text,.86f);
				if(UGenesisSave::Smoky(U->Kind))Print(U->Clean>0?FString::Printf(TEXT("%s   %d:%02d"),*Name("Filter"),int32(U->Clean)/60,int32(U->Clean)%60):GX("Filtrsiz","No filter","Filtresiz"),X+350,Y+120,U->Clean>0?Green:Muted,.86f);
				if(Def.Power<0&&!UGenesisSave::Store(U->Kind))Print(GX("Çıxış     ","Out   ","Çıkış     ")+List(U->Output),X+16,Y+120,Text,.86f);
				if(UGenesisSave::Crate(U->Kind))Print(WWKeyName(WWKey("Take"))+GX("   Aç    1   Hamısını götür    2   Yüklə","   Open    1   Take all    2   Load","   Aç    1   Hepsini al    2   Yükle"),X+16,Y+156,Green,.86f);
				else Print(GX("1   Götür    2   Yüklə    3   Boşalt","1   Take    2   Load    3   Empty","1   Al    2   Yükle    3   Boşalt"),X+16,Y+156,Green,.86f);
				FString More;
				if(Marked&&U->Mark<(S->Era>=7?3:2))
				{
					More=U->Mark==1?TEXT("4   Mk II   ("):TEXT("4   Mk III   (");
					for(const auto& Part:UGenesisSave::MarkCost(U->Mark+1,Has("Titanium")>=4))More+=FString::Printf(TEXT(" %d %s "),Part.Count,*Name(Part.Item));
					More+=TEXT(")    ");
				}
				if(U->Kind=="TruckStop")More+=U->Open?GX("5   Yük maşınını doldursun","5   Load trucks instead","5   Kamyonu yüklesin"):GX("5   Yük maşınını boşaltsın","5   Empty trucks instead","5   Kamyonu boşaltsın");
				if(U->Kind=="Sorter")More+=GX("5   Süzgəci dəyiş","5   Change the filter","5   Filtreyi değiştir");
				if(const auto* Can=S->Makes.Find(U->Kind);Can&&Can->FilterByPredicate([&](int32 I){return S->Knows(S->Catalog->Entries[I]);}).Num()>1)More+=GX("5   Resepti dəyiş","5   Change recipe","5   Tarifi değiştir");
				Print(More,X+16,Y+184,Muted,.86f);
				if(const FString Stands=Why(*U);!Stands.IsEmpty())Print(Stands,X+16,Y+208,Hex(0xffc36a),.86f);
				if(U->Tripped)Print(GX("E   Qoruyucunu qaldır","E   Reset the fuse","E   Sigortayı kaldır"),X+16,Y+208,Red,.86f);
			}
			if(S->Era>=3&&!C->bBuild&&(Def.Power!=0||UGenesisSave::Grid(U->Kind)||UGenesisSave::Crate(U->Kind)||U->Kind=="Tank"))Msg+=TEXT("     ")+WWKeyName(WWKey("Copy"))+GX("   Ətrafı ilə köçür","   Copy with what is round it","   Çevresiyle kopyala");
			if(U->Tripped)Msg=Name(U->Kind)+GX("     E   Qoruyucunu qaldır     X   Sök","     E   Reset the fuse     X   Take down","     E   Sigortayı kaldır     X   Sök");
			if(!UGenesisSave::Crate(U->Kind)&&(Def.Power!=0||UGenesisSave::Grid(U->Kind)))DrawPower(H,W,K);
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
			Msg=GX("Sol düymə   Qur     ","Left button   Build     ","Sol tuş   Kur     ")+WWKeyName(WWKey("Turn"))+GX("   Döndər     ","   Turn     ","   Döndür     ")+WWKeyName(WWKey("Copy"))+GX("   Bağla","   Stop","   Kapat");
			const float Wide=62*PlanCost.Num()+20,From=(W-Wide)/2;
			Box(From,570,Wide,86,Ink);
			for(int32 I=0;I<PlanCost.Num();I++)
			{
				const int32 Have=Has(PlanCost[I].Item);
				Icon(H,PlanCost[I].Item,From+41+62*I,602,46,K);
				Print(FString::FromInt(PlanCost[I].Count),From+30+62*I,628,Have>=PlanCost[I].Count?Green:Red,.8f);
			}
		}
		if(bAsk)
		{
			// The one question the story asks before the end.
			const FString Ways[]={GX("SƏRBƏST İDARƏ. GENESIS-i heç kim söndürə bilməz. İstehsal 25% sürətlənir. Hava təhlükəli olanda filtrsiz maşını özü dayandırır. Filtr qoysan, dərhal qaytarır.","FREE CONTROL. Nobody can switch GENESIS off. Production is 25% faster. When the air is dangerous, it stops machines without a filter by itself. Fit a filter and it gives them back at once.","SERBEST KONTROL. GENESIS'i kimse kapatamaz. Üretim %25 hızlanır. Hava tehlikeli olunca filtresiz makineyi kendisi durdurur. Filtre takarsan hemen geri verir."),
				GX("ƏL İLƏ İDARƏ. Açar səndə qalır. GENESIS heç nəyi dayandırmır. Maşınlar 30% az enerji işlədir. Havaya özün cavabdehsən.","MANUAL CONTROL. The key stays with you. GENESIS stops nothing. Machines use 30% less power. You answer for the air.","ELLE KONTROL. Anahtar sende kalır. GENESIS hiçbir şeyi durdurmaz. Makineler %30 az enerji harcar. Havadan sen sorumlusun.")};
			TArray<FString> Rows[2];
			for(int32 I=0;I<2;I++)
			{
				TArray<FString> Parts;Ways[I].ParseIntoArray(Parts,TEXT(" "));
				Rows[I].AddDefaulted();
				for(const FString& Part:Parts)
				{
					if(Rows[I].Last().Len()+Part.Len()>74)Rows[I].AddDefaulted();
					Rows[I].Last()+=(Rows[I].Last().IsEmpty()?TEXT(""):TEXT(" "))+Part;
				}
			}
			const float High=126+27*(Rows[0].Num()+Rows[1].Num())+18,Top=290;
			Box(W/2-430,Top,860,High,Ink);Box(W/2-430,Top,4,High,Copper);
			Print(GX("GENESIS hazırdır. Söndürəni kim olacaq?","GENESIS is ready. Who will hold the switch?","GENESIS hazır. Anahtar kimde olacak?"),W/2-400,Top+18,Copper,1.2f);
			float Y=Top+66;
			for(int32 I=0;I<2;I++)
			{
				Print(FString::FromInt(I+1),W/2-400,Y,Copper,1.05f);
				for(const FString& Row:Rows[I]){Print(Row,W/2-366,Y,Text,1.f);Y+=27;}
				Y+=18;
			}
			Print(GX("Bu seçim geri qaytarılmır","This cannot be taken back","Bu seçim geri alınamaz"),W/2-400,Y,Muted,.84f);
		}
		if(Msg.IsEmpty()&&!Preview.IsValid()&&!C->bBuild)if(const FString Sea=SeaSays();!Sea.IsEmpty())Msg=WWKeyName(WWKey("Take"))+Sea;
		if(!Msg.IsEmpty())
		{
			const float Span=FMath::Clamp(Msg.Len()*13.f+64,240.f,W-96);
			const float Left=(W-Span)*.5f;
			Box(Left,665,Span,54,Ink);
			Box(Left,665,3,54,Preview.IsValid()&&!Valid?Red:Copper);
			if(Undoing>0)Box(Left,716,Span*FMath::Min(1.f,Undoing/UndoHold),3,Red); // held long enough, it comes down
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
  if(Numb>.02f)
  {
   static TWeakObjectPtr<UTexture2D> Ice;
   if(!Ice.IsValid())Ice=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Genesis/UI/Frost.Frost"));
   if(Ice.IsValid())H.DrawTexture(Ice.Get(),0,0,W*K,1080*K,0,0,1,1,FLinearColor(1,1,1,.85f*Numb),BLEND_Translucent);
  }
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
  // Hunger: one line under the cells.
  Box(Left,BarY+34,345,7,Hex(0x304047));
  if(S->Need()>0||S->Food<99)Box(Left,BarY+34,3.45f*S->Food,7,S->Food<25?Red:S->Strong>0?Hex(0xffd27a):Copper);
  if(S->Strong>0&&S->Food>=25)Print(FString::Printf(TEXT("%s %d:%02d"),*Tr(TEXT("Güc"),TEXT("Strength"),TEXT("Güç")),int32(S->Strong)/60,int32(S->Strong)%60),451,BarY+24,Hex(0xffd27a),.72f);
  if(S->Food<25)Print(WWKeyName(WWKey("Eat")),451,BarY+24,Red,.82f);
  // Warmth: a second line, there only while some of it is missing.
  if(S->Warmth<99)
  {
   Box(Left,BarY+43,345,4,Hex(0x304047));
   Box(Left,BarY+43,3.45f*S->Warmth,4,S->Warmth<24?FMath::Lerp(Hex(0x9fdcff),FLinearColor::White,Beat):Hex(0x7cc4ea));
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
   H.Text(WWKeyName(WWKey("Lamp")),X+4,Y+1,bLantern?Copper:Muted,.82f);
  }
  if(bCompass&&!bShown)S->Seen.AddUnique("Compass");
  if(bCompass||(!C->bBuild&&MapUp<=0&&NoteUp<=0&&EraShow<=0&&Finale<=0))
  {
   DrawSeek(H,W,K,bCompass);
  }
  if(bNote&&NoteUp>.55f)
  {
   // The page is in their own hand; below it the same words in plain letters.
   TArray<FString> Words,Rows;NoteText(NoteId).ParseIntoArray(Words,TEXT(" "));
   Rows.AddDefaulted();
   for(const FString& Word:Words)
   {
    if(Word==TEXT("/")){Rows.AddDefaulted();continue;}
    if(Rows.Last().Len()+Word.Len()>78)Rows.AddDefaulted();
    Rows.Last()+=(Rows.Last().IsEmpty()?TEXT(""):TEXT(" "))+Word;
   }
   const float High=22+27*Rows.Num(),Top=962-High;
   Box(W/2-400,Top,800,High,Ink);Box(W/2-400,Top,4,High,Copper);
   for(int32 R=0;R<Rows.Num();R++)Print(Rows[R],W/2-378,Top+9+27*R,Text,.96f);
  }
  else if(Voice>0)
		{
			if(OnAir>=0)DrawTalk(H,W,K);
		}
		if(S->Time<75&&!C->bBuild&&(Voice<=0||OnAir>=0))
		{
			const FString Keys[]={WWKeyName(WWKey("Take")),WWKeyName(WWKey("Tool")),WWKeyName(WWKey("Pack")),WWKeyName(WWKey("Build")),TEXT("Esc")};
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
	if(EraShow>0&&Finale<=0&&!C->bBuild)DrawEra(H,W,K);
	else if(SideShow>0&&Finale<=0&&!C->bBuild)DrawSide(H,W,K);
	if(Finale>0)
	{
		// The end of the story, told where the recording was: under the view, which stays clear.
		const FString Ending[]={
			GX("GENESIS işə düşdü. Atmosfer təmizlənməyə başlayır.","GENESIS is running. The air has begun to clear.","GENESIS çalıştı. Atmosfer temizlenmeye başlıyor."),
			GX("Onlar başladı. Sən bitirdin.","They began it. You finished it.","Onlar başlattı. Sen bitirdin."),
			S->Path==2?GX("Açar səndədir. Bu dəfə onu heç kim gizlicə çevirməyəcək.","The switch is yours. This time no one will turn it in secret.","Anahtar sende. Bu kez onu kimse gizlice çevirmeyecek."):GX("Artıq heç bir əl onu söndürə bilməz. Sənin əlin də.","No hand can switch it off now. Not even yours.","Artık hiçbir el onu kapatamaz. Senin elin bile."),
			GX("Yeni çertyojlar: sintez reaktoru və molekulyar yığıcı.","New drawings: the fusion reactor and the molecular assembler.","Yeni çizimler: füzyon reaktörü ve moleküler birleştirici.")};
		const FString& Say=Ending[FMath::Clamp(int((18-Finale)/4.5f),0,3)];
		Box(W/2-430,840,860,84,Ink);Box(W/2-430,840,4,84,Copper);
		Print(TEXT("GENESIS"),W/2-404,850,Copper,.87f);Print(Say,W/2-404,880,Text,1.1f);
	}
	if(Sleep>0)Box(0,0,W,1080,FLinearColor(0,0,0,FMath::Clamp(1.6f-FMath::Abs(Sleep-1.6f)*1.3f,0.f,1.f)));
	DrawSelf(H,W);
	DrawEnd(H,W,K);
	if(ToastTime>0&&!bFilm&&!bReturn&&DarkFor<=0){Box(36,52,FMath::Max(460.f,Toast.Len()*8.6f+48),51,Ink);Box(36,52,4,51,Green);Print(Toast,58,64,Text,.84);}
	if(bHeavy&&!IsModal()){const FString Load=FString::Printf(TEXT("%s   %d / %d"),*GX("Çanta ağırdır","Pack too heavy","Çanta ağır"),Carried(),PackRoom());Box(33,860,300,36,Ink);Box(33,860,4,36,Red);Print(Load,48,867,Red,.86f);}
	if(!IsModal()&&(ShowFPS||UWWUserSettings::Get()->bShowFPS))Print(FString::Printf(TEXT("%.0f FPS   %.1f ms"),1.f/Average,Average*1000),W-268,10,Green,.82); // over the goals, not on them
}
#undef GX
