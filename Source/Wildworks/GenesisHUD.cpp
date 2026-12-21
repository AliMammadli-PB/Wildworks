#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWText.h"
#include "WWHUD.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Canvas.h"
#include "Kismet/GameplayStatics.h"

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
			if(I==0)C->bMenu=false;
			else if(I==1)UGameplayStatics::OpenLevel(C,FName(*UWorld::RemovePIEPrefix(C->GetWorld()->GetOutermost()->GetName())),true,TEXT("game=/Script/Wildworks.WWGameMode")); // no ?gxplay: the title screen
			else FPlatformMisc::RequestExit(false);
		}
		return;
	}
	if(C->bPack&&!ShowSuit){CraftClick(X,Y,W);return;}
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
	auto Print=[&](FString V,float X,float Y,FLinearColor Col,float Size=1.f){H.Text(V,X,Y,Col,Size);};
	if(!bReady){Print(TEXT("GENESIS   /   Data unavailable"),60,70,Red);return;}
	if(!bPlaced)
	{
		// The streamed map is still arriving around the player: cover the half-built world.
		Box(0,0,W,1080,FLinearColor(Ink.R,Ink.G,Ink.B,1)); Box(W/2-160,560,320,2,Line); Box(W/2-160,560,320*FMath::Fractional(PlaceWait*.5f),2,Copper);
		Print(GX("Dünya yüklənir","Loading the world","Dünya yükleniyor"),W/2-110,500,Text,1.1f);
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
	if(C->bMenu&&!C->bOwuiOpen)
	{
		Box(0,0,W,1080,FLinearColor(0,.007,.011,.78));
		Box(W/2-672,54,1344,972,Ink);
		Box(W/2-672,54,1344,4,Copper);
		Print(TEXT("G E N E S I S"),W/2-624,92,Muted,.8);
		Print(WWT(TEXT("SETTINGS")),W/2-624,122,Text,1.9);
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
	if(IsModal())
	{
		float X=W-765;
		if(!C->bPack) Box(0,0,X,1080,FLinearColor(0,0,0,.34));
		Box(X-20,0,785,1080,Ink);
		Box(X-20,0,4,1080,Copper);
		Print(TEXT("GENESIS    /    ")+FString(C->bPack?TEXT("01"):TEXT("02")),X+16,43,Green,.84);
		Print(C->bPack?GX("Hazırlama","Craft","Üretim"):GX("Tikinti","Construction","İnşaat"),X+14,85,Text,1.85);
		auto& List=C->bPack?Recipes:Plans;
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
		Print(GX("1–8   Seç       Esc   Geri","1–8   Select       Esc   Back","1–8   Seç       Esc   Geri"),X+21,995,Muted,.86);
		Box(38,44,390,66,Ink);
		Print(C->bPack?(ShowSuit?GX("Geyim","Suit","Giysi"):WWT(TEXT("PACK"))):GX("Modul seç","Choose a module","Modül seç"),60,58,Copper,1.25);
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
			GX("Şəbəkə hazırdır. Zavodu genişləndir","Grid online. Expand your factory","Şebeke hazır. Fabrikayı genişlet")};
		// Task card: a quiet label, the task, and how far the story is as a thin bar.
		Box(40,40,640,88,Ink);Box(40,40,4,88,Copper);
		Print(FString::Printf(TEXT("%s  %d / 13"),*GX("Tapşırıq","Task","Görev"),FMath::Clamp(S->Chapter+1,1,13)),64,50,Muted,.76);
		Print(Tasks[FMath::Clamp(S->Chapter,0,13)],64,80,Text,1);
		Box(40,126,640,2,Line);Box(40,126,640*FMath::Clamp(S->Chapter/13.f,0.f,1.f),2,Copper);
		const float Hour=FMath::Fmod(8+S->Time/60,24.f);
		Box(W-296,40,256,56,Ink);
		Print(FString::Printf(TEXT("%02d:%02d"),int(Hour),int(Hour*60)%60),W-276,53,Text);
		Print(Covered?GX("Sığınacaq","Shelter","Barınak"):Wet>.15f?GX("Yağış","Rain","Yağmur"):(Map?GX("Səhra","Desert","Çöl"):GX("Meşə","Forest","Orman")),W-165,55,Muted,.86);
		if(!S->Recording&&Station.IsValid())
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
		else if(Items.IsValidIndex(Pickup)) Msg=TEXT("E    /    ")+Name(Items[Pickup].Kind);
		else if(Station.IsValid()&&Focus.Get()==Station.Get())Msg=TEXT("E    /    ")+Name("Station");
		else if(auto* Node=Cast<AWWResourceNode>(Focus.Get()))Msg=Name(Node->Item)+TEXT("   /   ")+Name(Node->Item=="Wood"?"Axe":"Pick");
		else if(auto* U=Target())
		{
			Msg=Name(U->Kind)+TEXT("     E   /   X");
			if (U->Kind=="Chest"||S->Def(U->Kind)->Power!=0||U->Kind=="Pole")
			{
				Box(W-534,194,494,324,Ink);
				Print(Name(U->Kind)+(U->Upgrade?TEXT("  II"):TEXT("  I")),W-505,216,Copper,1.24);
				Print(FString::Printf(TEXT("%.0f / %.0f kW   %s"),U->Demand,U->Supply,U->Tripped?TEXT("E   RESET"):U->Live?TEXT("ON"):TEXT("OFF")),W-505,269,U->Live?Green:Red);
				auto List=[&](const TArray<FWWStack>& V){FString R;for(auto I:V)R+=FString::Printf(TEXT("%s ×%d   "),*Name(I.Item),I.Count);return R.Left(45);};
				Print(TEXT("IN     ")+List(U->Input),W-505,311,Text,.8);
				Print(TEXT("OUT   ")+List(U->Output),W-505,343,Text,.8);
				Print(GX("1   Götür    2   Yüklə    3   Boşalt","1   Take    2   Load    3   Empty","1   Al    2   Yükle    3   Boşalt"),W-505,393,Green,.84);
				if(S->Def(U->Kind)->Seconds) Print(TEXT("4   Mk II   /   1 × ")+Name("Gear"),W-505,429,Muted,.82);
				if(U->Kind=="Miner")Print(TEXT("5   /   ")+Name(U->Open?"Coal":"IronOre"),W-505,465,Copper,.85);
			}
		}
		if(!Msg.IsEmpty()){Box(W/2-460,745,920,55,Ink);Print(Msg,W/2-433,760,Preview.IsValid()&&!Valid?Red:Text,.92);}
		// Hands card: what you hold, and health as a labelled bar that turns Rust when low.
		Box(40,944,336,96,Ink);
		Print(S->Held.IsNone()?GX("Boş əllər","Empty hands","Boş eller"):Name(S->Held),64,956,Text);
		Print(GX("Sağlamlıq","Health","Sağlık"),64,998,Muted,.72);
		Box(184,1006,168,6,Line);Box(184,1006,C->Health*1.68,6,C->Health<30?Red:Green);
		if(Voice>0)
		{
			int N=Voice>12?0:Voice>8?1:Voice>4?2:3;
			const FString LinesAZ[]={GX("Bu qeydi eşidirsənsə, müşahidə stansiyası hələ də işləyir.","If you hear this, the observatory is still running.","Bu kaydı duyuyorsan istasyon hâlâ çalışıyor."),GX("Atmosferdəki dəyişiklik təbii deyil.","The atmospheric change is unnatural.","Atmosferdeki değişim doğal değil."),GX("Biz onu dayandıra biləcək sistemi qurmuşduq.","We built a system that could stop it.","Bunu durdurabilecek sistemi kurduk."),GX("Amma GENESIS-i işə salmağa vaxtımız çatmadı.","But we ran out of time to activate GENESIS.","Ama GENESIS'i başlatmaya zaman kalmadı.")};
			Box(W/2-430,850,860,70,Ink);Print(LinesAZ[N],W/2-407,868,Text);
		}
		if(S->Time<150||C->bBuild)
			Print(GX("E   Götür     Q   Alət     Tab   Çanta     B   Tikinti     F5   Saxla     Esc   Ayarlar","E   Use     Q   Tool     Tab   Pack     B   Build     F5   Save     Esc   Settings","E   Al     Q   Alet     Tab   Çanta     B   Yapı     F5   Kaydet     Esc   Ayarlar"),415,996,Text,.82);
	}
	if(ToastTime>0){Box(40,140,640,44,Ink);Box(40,140,4,44,Green);Print(Toast,64,150,Text,.84);}
	if(ShowFPS||UWWUserSettings::Get()->bShowFPS)Print(FString::Printf(TEXT("%.0f FPS   %.1f ms"),1.f/Average,Average*1000),W-268,110,Green,.82);
}
#undef GX
