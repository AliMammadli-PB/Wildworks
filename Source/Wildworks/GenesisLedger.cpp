// The factory window (P): power, machines, the valley's air, what is made and used a minute, goals and orders, the messages heard so far.
#include "GenesisPaint.h"
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

// The window: at the top the power of all grids with its last minute, the machines and the air; under it a card for each thing that is
// made or used, and the kinds of machines while there is room for them. At the right the gift, the goals or orders, and the messages
// heard so far. Drawing writes down where the gifts and the messages came to lie, and a click looks there.
namespace
{
	constexpr float GXLedgerW=1660,GXLedgerH=960,GXLedgerMain=1012,GXLedgerSide=548;
	struct FGXLedgerSpot {FBox2D Where;int32 Tale,Way;}; // Tale: which message, or -1 and Way is which gift
	TArray<FGXLedgerSpot> GXLedgerSpots;
}
void UGenesisSession::DrawLedger(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	const FLinearColor Card(1,1,1,.045f);
	const TCHAR* const Bold=TEXT("SemiBold");
	const float L=(W-GXLedgerW)/2,T=(1080-GXLedgerH)/2,X0=L+36,X1=X0+GXLedgerMain,S0=L+GXLedgerW-36-GXLedgerSide,S1=S0+GXLedgerSide,Foot=T+GXLedgerH-32;
	GXLedgerSpots.Reset();
	FVector2D Mouse(-1,-1);
	{
		float MX=0,MY=0;
		if (const auto* PC=Cast<APlayerController>(C->GetController());PC&&WWMouse(PC,MX,MY)) Mouse=FVector2D(MX/K,MY/K);
	}
	auto Bar=[&](double X,double Y,double Wide,double High,double Part,const FLinearColor& V){P.Box(X,Y,Wide,High,Dim);P.Box(X,Y,Wide*FMath::Clamp(Part,0.,1.),High,V);};
	P.Box(0,0,W,1080,Hex(0x061015,.55f));
	P.Box(L,T,GXLedgerW,GXLedgerH,Hex(0x0B1114,.97f));
	P.Box(L,T,GXLedgerW,3,Copper);
	// ---- the name, the age, and how to leave
	const float Named=P.Write(GX("Zavod","Factory","Fabrika"),X0,T+48,48,Text,TEXT("Bold"));
	if (Eras().IsValidIndex(S->Era)) P.Write(Tr(Eras()[S->Era].Az,Eras()[S->Era].En,Eras()[S->Era].Turk),X0+Named+20,T+54,22,Smoky,Bold);
	{
		float X=S1-P.Write(GX("Bağla","Close","Kapat"),S1,T+48,18,Smoky,nullptr,2)-10;
		X-=P.Cap(TEXT("Esc"),X,T+48,true,28)+8;P.Cap(WWKeyName(WWKey("Ledger")),X,T+48,true,28);
	}
	// ---- all the grids together, and how many machines have something to do
	struct FGXSort {FName Kind;int32 Busy,All;FString Says;}; // Says: why the first of them that stands still does
	TArray<FGXSort> Sorts;
	float Supply=0,Demand=0,Firm=0,Stored=0;int32 Busy=0,All=0,Cells=0;
	FVector2f Past[60];int32 Newest=0;
	for (auto& One:Past) One=FVector2f(0,0);
	TSet<int32> Seen;
	for (int32 I:S->Machines)
	{
		const auto& U=S->Units[I];
		if (S->Def(U.Kind)->Seconds>0&&!UGenesisSave::Relay(U.Kind))
		{
			All++;Busy+=U.Busy;
			auto* Its=Sorts.FindByPredicate([&](const FGXSort& V){return V.Kind==U.Kind;});
			if (!Its) {Sorts.Add({U.Kind,0,0,FString()});Its=&Sorts.Last();}
			Its->All++;Its->Busy+=U.Busy;
			if (!U.Busy&&Its->Says.IsEmpty()) Its->Says=U.Tripped?GX("Qoruyucu atıb","Fuse blown","Sigorta attı"):Why(U);
		}
		bool Old=false;Seen.Add(U.Circuit,&Old);
		if (Old) continue;
		const auto& G=S->Grids[U.Circuit];Supply+=G.Supply;Demand+=G.Demand;Firm+=G.Firm;Stored+=G.Stored;Cells+=G.Cells;
		if (const auto* Line1=Meter.Find(U.Circuit))
		{
			const int32 Many=FMath::Min(Line1->Num(),60);
			Newest=FMath::Max(Newest,Many);
			for (int32 N=0;N<Many;N++) {Past[59-N].X+=(*Line1)[Line1->Num()-1-N].X;Past[59-N].Y+=(*Line1)[Line1->Num()-1-N].Y;}
		}
	}
	const float Top=T+96,High0=188;
	{
		const FBox2D B(FVector2D(X0,Top),FVector2D(X0+604,Top+High0));
		P.Box(B,Card);
		const float A=X0+20,Z=B.Max.X-20,Over=Supply-Demand;
		P.Write(GX("Elektrik","Power","Elektrik"),A,Top+28,24,Text,Bold);
		if (Supply<=0&&Demand<=0)
		{
			P.Write(GX("Hələ generator işləmir","No generator is running yet","Henüz çalışan jeneratör yok"),A,Top+High0/2+8,20,Smoky);
		}
		else
		{
			P.Write(FString::Printf(TEXT("%d kW %s"),Over<0?FMath::CeilToInt32(-Over):FMath::FloorToInt32(Over),*(Over<0?GX("çatmır","missing","eksik"):GX("artıqdır","to spare","fazla"))),Z,Top+28,18,Over<0?Red:Green,nullptr,2);
			const float Used=P.Write(FString::Printf(TEXT("%.0f"),Demand),A,Top+66,38,Over<0?Red:Copper,Bold);
			P.Write(GX("kW işlənir","kW used","kW harcanıyor"),A+Used+8,Top+70,18,Smoky);
			const float Made=P.Write(GX("kW istehsal","kW made","kW üretim"),Z,Top+70,18,Smoky,nullptr,2);
			P.Write(FString::Printf(TEXT("%.0f"),Supply),Z-Made-8,Top+66,38,Text,Bold,2);
			// Used is the filled part, made the light line over it.
			const float Level0=Top+150;
			P.Box(A,Level0,Z-A,1,Dim);
			float Most=10;
			for (const auto& One:Past) Most=FMath::Max3(Most,One.X,One.Y);
			auto At=[&](int32 I,float V){return FVector2D(A+(Z-A)*I/59.,Level0-54*V/Most);};
			for (int32 I=61-Newest;I<60;I++)
			{
				const FLinearColor Tint=Past[I].X>Past[I].Y?Red:Copper;
				P.Pen.Quad(At(I-1,0),At(I-1,Past[I-1].X),At(I,Past[I].X),At(I,0),FGXPen::Faint(Tint,.3f),FGXPen::Faint(Tint,.3f));
				P.Pen.Line(At(I-1,Past[I-1].X),At(I,Past[I].X),2.4,Tint,Tint);
			}
			for (int32 I=61-Newest;I<60;I++) P.Pen.Line(At(I-1,Past[I-1].Y),At(I,Past[I].Y),2.4,Text,Text);
			P.Pen.Flush();
			const float Its=P.Write(GX("son 1 dəqiqə","the last minute","son 1 dakika"),A,Top+169,16,Smoky);
			float End=Z;
			if (Supply>Firm) End-=P.Write(FString::Printf(TEXT("%s %.0f kW"),*GX("külək dayansa, qalan","without wind","rüzgâr durursa kalan"),Firm),Z,Top+169,16,Firm<Demand?Copper:Smoky,nullptr,2)+24;
			if (Cells)
			{
				const float Full=FMath::Clamp(Stored/(Cells*UGenesisSave::BatterySize),0.f,1.f);
				P.Squeeze(FString::Printf(TEXT("%s %.0f %%"),*GX("batareya","battery","batarya"),100*Full),End,Top+169,16,End-A-Its-20,Full<.15f?Red:Green,nullptr,2);
			}
		}
	}
	for (int32 I=0;I<2;I++) // the machines, the air
	{
		const float X=X0+614+204*I,A=X+18,Wide=194-36;
		P.Box(X,Top,194,High0,Card);
		P.Squeeze(I?GX("Vadinin havası","The valley's air","Vadinin havası"):GX("Maşınlar","Machines","Makineler"),A,Top+28,I?20:24,Wide,Text,Bold);
		const FLinearColor Tint=I?(S->Air<35?Red:Green):!All?Smoky:Busy<All?Copper:Green;
		const float Its=P.Write(I?FString::Printf(TEXT("%.0f"),S->Air):FString::FromInt(Busy),A,Top+80,54,Tint,Bold);
		P.Write(I?FString(TEXT("/ 100")):FString::Printf(TEXT("/ %d"),All),A+Its+8,Top+88,24,Smoky,Bold);
		Bar(A,Top+118,Wide,6,I?S->Air/100:All?double(Busy)/All:0,Tint);
		if (!I) P.Write(GX("işləyir","working","çalışıyor"),A,Top+142,18,Smoky);
		else
		{
			P.Write(FString::Printf(TEXT("%+.1f / %s"),S->AirRate,*GX("dəq","min","dk")),A,Top+142,18,S->AirRate<0?Red:Green);
			if (S->AirRate<0) P.Squeeze(GX("filtr tüstünü saxlayır","a filter holds smoke","filtre dumanı tutar"),A,Top+166,16,Wide+10,Smoky);
		}
	}
	// ---- made and used a minute
	const float Minutes=FMath::Max(1,FlowPast.Num())/12.f;
	TMap<FName,FIntPoint> Sum;
	for (const auto& Slice:FlowPast) for (const auto& Two:Slice) Sum.FindOrAdd(Two.Key,FIntPoint(0,0))+=Two.Value;
	TArray<FName> Goods;
	for (const auto& One:S->Catalog->Entries) if (Sum.Contains(One.Item)&&Goods.Num()<36) Goods.AddUnique(One.Item);
	float Y=Top+High0+40;
	P.Write(GX("İstehsal, dəqiqədə","Production, a minute","Üretim, dakikada"),X0,Y,24,Text,Bold);
	if (Goods.Num())
	{
		float X=X1-P.Write(GX("sərf","used","harcanan"),X1,Y+2,17,Smoky,nullptr,2)-8;
		P.Box(X-16,Y+1,16,2,Text);X-=40;
		X-=P.Write(GX("hazır","made","yapılan"),X,Y+2,17,Smoky,nullptr,2)+8;
		P.Box(X-12,Y-4,12,12,Copper);
	}
	Y+=26;
	const int32 Many=Goods.Num(),Across=Many<=2?1:Many<=8?2:Many<=15?3:4;
	const bool bSmall=Many>15;
	const float Gap=8,Wide1=(GXLedgerMain-Gap*(Across-1))/Across,High1=Many<=2?124:Many<=8?96:bSmall?58:104;
	for (int32 I=0;I<Many;I++)
	{
		const FName Item=Goods[I];
		const FIntPoint N=Sum[Item];
		const float Made=N.X/Minutes,Used=N.Y/Minutes,Left=Made-Used,X=X0+(Wide1+Gap)*(I%Across),Up=Y+(High1+Gap)*(I/Across);
		const FLinearColor Tint=Left<-.5f?Red:Left>.5f?Green:Smoky;
		P.Box(X,Up,Wide1,High1,Card);
		if (Left<-.5f) P.Box(X,Up,3,High1,Red); // it runs out
		const float Pic=bSmall?40:64,Said=X+(bSmall?56:88),Rand=X+Wide1-14;
		Icon(H,Item,X+(bSmall?30:44),Up+High1/2,Pic,K);
		const float Its=P.Write(FMath::Abs(Left)<.5f?FString(TEXT("0")):FString::Printf(TEXT("%+.0f"),Left),Rand,Up+(bSmall||Across==1?High1/2:28),bSmall?24:Across==1?40:32,Tint,Bold,2);
		P.Squeeze(Name(Item),Said,Up+(bSmall?19:Across==1?46:26),bSmall?17:20,(Across==1?250:Rand-Its-10-Said),Text);
		const float Under=bSmall?40:Across==1?76:54;
		const float Figures=P.Write(FString::Printf(TEXT("%.0f"),Made),Said,Up+Under,18,Copper,Bold);
		P.Write(FString::Printf(TEXT("- %.0f"),Used),Said+Figures+6,Up+Under,18,Text,Bold);
		if (bSmall) continue;
		// The last minute, five seconds a column: what was made stands as a column, what was used as a line across it.
		int32 Most=1;
		for (const auto& Slice:FlowPast) if (const auto* V=Slice.Find(Item)) Most=FMath::Max3(Most,V->X,V->Y);
		const float Line0=Across==1?Rand-660:Said+(Across==2?96:0),Last=Across==1?Rand-110:Rand,Each=(Last-Line0)/12,Level0=Up+High1-12,Tall=Across==1?64:Across==2?32:24;
		P.Box(Line0,Level0,Last-Line0,1,Dim);
		for (int32 J=0;J<FlowPast.Num()&&J<12;J++) if (const auto* V=FlowPast[J].Find(Item))
		{
			const float At=Line0+Each*(12-FlowPast.Num()+J);
			P.Box(At,Level0-Tall*V->X/Most,Each-4,Tall*V->X/Most,FGXPen::Faint(Copper,.8f));
			if (V->Y) P.Box(At-1,Level0-Tall*V->Y/Most-1,Each-2,2,Text);
		}
	}
	if (!Many)
	{
		// Nothing runs yet: what a first line is made of. The generator is the first the catalogue has.
		P.Box(X0,Y,GXLedgerMain,150,Card);
		FName First[]={"Miner","Chest",NAME_None};
		int32 Early=MAX_int32;
		for (const auto& One:S->Catalog->Entries) if (One.Power>0&&One.Era<Early) {Early=One.Era;First[2]=One.Item;}
		P.Squeeze(GX("Hələ heç bir maşın işləmir. İlk xətt üçün bunlar lazımdır:","No machine is at work yet. A first line takes these:","Henüz çalışan makine yok. İlk hat için bunlar gerekir:"),X0+24,Y+34,20,GXLedgerMain-48,Text);
		for (int32 I=0;I<3;I++) if (!First[I].IsNone()) {const float X=X0+24+326*I;Icon(H,First[I],X+32,Y+98,64,K);P.Squeeze(Name(First[I]),X+76,Y+98,20,236,Smoky);}
		Y+=150+Gap;
	}
	else Y+=(High1+Gap)*((Many+Across-1)/Across);
	// ---- the kinds of machines
	Y+=26;
	if (Sorts.Num()&&Y+26+56<=Foot)
	{
		P.Write(GX("Maşınlar","Machines","Makineler"),X0,Y,24,Text,Bold);
		Y+=26;
		Sorts.StableSort([](const FGXSort& A,const FGXSort& B){return A.All-A.Busy>B.All-B.Busy;}); // those that stand still first
		// Two in a row, each with what it is doing, if they fit; else four with the numbers alone.
		const bool bWide=((Sorts.Num()+1)/2)*(76+Gap)-Gap<=Foot-Y;
		const int32 InRow=bWide?2:4,Room=InRow*FMath::FloorToInt32((Foot-Y+Gap)/((bWide?76:56)+Gap));
		const float Wide2=(GXLedgerMain-(InRow-1)*Gap)/InRow,Tall2=bWide?76:56;
		for (int32 I=0;I<Sorts.Num()&&I<Room;I++)
		{
			const auto& One=Sorts[I];
			const float X=X0+(Wide2+Gap)*(I%InRow),Up=Y+(Tall2+Gap)*(I/InRow),Mid=Up+Tall2/2-1,Said=X+(bWide?84:62);
			const FLinearColor Tint=One.Busy<One.All?Copper:Green;
			P.Box(X,Up,Wide2,Tall2,Card);
			Icon(H,One.Kind,X+(bWide?44:32),Mid,bWide?60:44,K);
			const float Its=P.Write(FString::Printf(TEXT("%d / %d"),One.Busy,One.All),X+Wide2-14,Mid,bWide?26:20,Tint,Bold,2),Room1=X+Wide2-14-Its-12-Said;
			P.Squeeze(Name(One.Kind),Said,Mid-(bWide?13:0),bWide?20:18,Room1,Text);
			if (bWide)
			{
				const FString Now=One.Busy==One.All?GX("İşləyir","Working","Çalışıyor"):One.Says.IsEmpty()?GX("Gözləyir","Waiting","Bekliyor"):One.Says;
				const auto Two=P.Lines(Now,16,Room1);
				P.Write(Two.Num()>1?Two[0]+TEXT("..."):Now,Said,Mid+14,16,Tint);
			}
			Bar(X,Up+Tall2-3,Wide2,3,double(One.Busy)/One.All,Tint);
		}
		Y+=(Tall2+Gap)*((Sorts.Num()+InRow-1)/InRow);
	}
	// A young factory leaves room: what comes next on the road.
	if (const auto* Ahead=NextGoal();Ahead&&!S->Milestones.Contains("Genesis")&&Y+26+26+116<=Foot)
	{
		Y+=26;
		P.Write(GX("Növbəti iş","Next on the road","Sıradaki iş"),X0,Y,24,Text,Bold);
		Y+=26;
		P.Box(X0,Y,GXLedgerMain,116,Card);P.Box(X0,Y,3,116,Copper);
		Icon(H,Ahead->Item,X0+66,Y+56,92,K);
		const int32 Have=FMath::Min(Reached(*Ahead),Ahead->Count);
		const float Its=P.Write(FString::Printf(TEXT("%d / %d"),Have,Ahead->Count),X1-20,Y+56,34,Have?Copper:Text,Bold,2);
		const auto Said=P.Lines(Tr(Ahead->Az,Ahead->En,Ahead->Turk),20,GXLedgerMain-132-20-Its-24);
		const int32 Many1=FMath::Min(Said.Num(),3);
		for (int32 N=0;N<Many1;N++) P.Write(Said[N],X0+132,Y+56+27*(N-(Many1-1)/2.f),20,Text);
		Bar(X0,Y+113,GXLedgerMain,3,double(Have)/Ahead->Count,Copper);
	}
	// ---- at the right, from the foot up: how many minutes each age took
	float End=Foot;
	{
		const int32 Ages=UGenesisSave::LastEra+1;
		const float Each=(GXLedgerSide-4.f*(Ages-1))/Ages;
		End-=44;
		for (int32 E=0;E<Ages;E++)
		{
			const float From=S->EraAt[E],To=S->EraAt[E+1]>0?S->EraAt[E+1]:S->Time,X=S0+(Each+4)*E;
			const bool bNow=E==S->Era,bKnown=E<=S->Era&&!(E&&From<=0)&&!(E<S->Era&&S->EraAt[E+1]<=0); // not all were written down at the time
			P.Box(X,End,Each,44,bNow?Glow:Card);
			P.Box(X,Foot-3,Each,3,E<S->Era?FGXPen::Faint(Copper,.55f):bNow?Copper:Dim);
			if (E<=S->Era) P.Squeeze(bKnown?FString::Printf(TEXT("%.0f"),(To-From)/60):FString(TEXT("-")),X+Each/2,End+20,20,Each-6,bKnown?Text:Smoky,Bold,1);
		}
		End-=24;
		P.Write(GX("Dövrlər","Ages","Çağlar"),S0,End,20,Text,Bold);
		P.Write(GX("hərəsi neçə dəqiqə çəkib","minutes each one took","her biri kaç dakika sürdü"),S1,End+1,17,Smoky,nullptr,2);
		End-=34;
	}
	// ---- over them the messages heard so far: the radio, the notes
	{
		int32 Heard[2]={0,0};
		const int32 Whole[2]={RadioTales,TaleList().Num()-1-RadioTales};
		for (int32 I=0;I+1<TaleList().Num();I++) Heard[I>=RadioTales]+=Told(I);
		const int32 Rows=FMath::Max(1,FMath::Max(Heard[0],Heard[1]));
		const float Its=Rows>6?32:40,Half=(GXLedgerSide-Gap)/2;
		End-=Rows*(Its+4)-4;
		int32 Next[2]={0,0};
		for (int32 I=0;I+1<TaleList().Num();I++)
		{
			if (!Told(I)) continue;
			const int32 Side=I>=RadioTales;
			const FVector2D At(S0+(Half+Gap)*Side,End+(Its+4)*Next[Side]++);
			const FBox2D B(At,At+FVector2D(Half,Its));
			GXLedgerSpots.Add({B,I,0});
			const bool bOn=Voice>0&&Speech==TaleOf(I),bOver=B.IsInside(Mouse);
			P.Box(B,bOn?Glow:bOver?Dim:Card);
			if (bOn) P.Box(B.Min.X,B.Min.Y,3,Its,Copper);
			const FVector2D Mid(B.Min.X+20,B.GetCenter().Y);
			const FLinearColor Tint=bOn||bOver?Copper:Smoky;
			if (bOn) for (int32 N=0;N<3;N++) P.Box(Mid.X-6+5*N,Mid.Y+6-(N==1?13:8),3,N==1?13:8,Tint); // it sounds
			else {P.Pen.Tri(Mid+FVector2D(-4,-6),Mid+FVector2D(7,0),Mid+FVector2D(-4,6),Tint,Tint,Tint);P.Pen.Flush();}
			const auto& Tale=TaleList()[TaleOf(I)];
			P.Squeeze(Tr(Tale.Name[1],Tale.Name[0],Tale.Name[2]),B.Min.X+38,Mid.Y,18,Half-48,Text);
		}
		for (int32 Side=0;Side<2;Side++)
		{
			const float X=S0+(Half+Gap)*Side;
			if (!Heard[Side]) {P.Box(X,End,Half,Its,Card);P.Squeeze(Side?GX("Qeydlər yerlərdə tapılır","Notes lie about the places","Notlar yerlerde bulunur"):GX("Hələ xəbər gəlməyib","Nothing heard yet","Henüz haber gelmedi"),X+16,End+Its/2,17,Half-26,Smoky);}
			const float Label=P.Write(Side?GX("Qeydlər","Notes","Notlar"):GX("Radio","Radio","Radyo"),X,End-22,20,Text,Bold);
			P.Write(FString::Printf(TEXT("%d / %d"),Heard[Side],Whole[Side]),X+Label+10,End-22,18,Copper,Bold);
			if (Side&&Heard[0]+Heard[1]>0) P.Squeeze(GX("klikdə səslənir","click to play","tıkla, çalsın"),S1,End-21,16,Half-Label-70,Smoky,nullptr,2);
		}
		End-=22+34;
	}
	// ---- and from the top down: a gift to choose, the goals, or the orders once the road has ended
	Y=Top+12;
	if (const int32 Gift=S->OpenGift();Gift>=0)
	{
		P.Squeeze(GX("Dövrün hədiyyəsi: birini seç","A gift of the age: choose one","Çağın hediyesi: birini seç"),S0,Y,24,GXLedgerSide,Text,Bold);
		Y+=24;
		for (int32 Way=0;Way<2;Way++)
		{
			const auto& Line1=GiftText(Gift,Way);
			const FVector2D At(S0+(GXLedgerSide+Gap)/2*Way,Y);
			const FBox2D B(At,At+FVector2D((GXLedgerSide-Gap)/2,64));
			GXLedgerSpots.Add({B,-1,Way});
			const bool bOver=B.IsInside(Mouse);
			P.Box(B,bOver?Copper:Glow);P.Rim(B,1.5,Copper);
			const auto Said=P.Lines(Tr(Line1[0],Line1[1],Line1[2]),18,B.GetSize().X-28);
			for (int32 N=0;N<Said.Num()&&N<2;N++) P.Write(Said[N],B.GetCenter().X,B.GetCenter().Y+(Said.Num()>1?22*N-11:0),18,bOver?OnEmber:Text,nullptr,1);
		}
		Y+=64+34;
	}
	if (S->Milestones.Contains("Genesis"))
	{
		P.Write(GX("Sifarişlər","Orders","Siparişler"),S0,Y,24,Text,Bold);
		P.Write(FString::Printf(TEXT("%s  +%.0f %%"),*GX("Maşınlar","Machines","Makineler"),100*(S->Boost()-1)),S1,Y+2,18,Green,nullptr,2);
		Y+=24;
		for (int32 I=0;I<3;I++)
		{
			const FGXGoal Open=Order(I);const int32 Have=FMath::Min(Filled(I),Open.Count);
			P.Box(S0,Y,GXLedgerSide,48,Card);
			Icon(H,Open.Item,S0+30,Y+23,40,K);
			const float Its=P.Write(FString::Printf(TEXT("%d / %d"),Have,Open.Count),S1-14,Y+23,20,Text,Bold,2);
			P.Squeeze(Name(Open.Item),S0+60,Y+23,19,GXLedgerSide-60-14-Its-12,Text);
			Bar(S0,Y+45,GXLedgerSide,3,double(Have)/Open.Count,Copper);
			Y+=54;
		}
		Y+=26;
	}
	TArray<const FGXGoal*> Open,Done;
	for (const auto& Side:SideGoals()) if (Side.Era<=S->Age()&&!S->Kept(Side.Goal.Item)) (Reached(Side.Goal)>=Side.Goal.Count?Done:Open).Add(&Side.Goal);
	if (!Open.IsEmpty()||!S->Milestones.Contains("Genesis"))
	{
		const float Its=P.Write(GX("Əlavə məqsədlər","Side goals","Yan hedefler"),S0,Y,24,Text,Bold);
		P.Squeeze(FString::Printf(TEXT("%s %d / %d"),*GX("Çanta","Pack","Çanta"),Carried(),PackRoom()),S1,Y+2,18,GXLedgerSide-Its-20,Smoky,nullptr,2);
		Y+=28;
		P.Squeeze(GX("Hər biri çantaya 25 yer əlavə edir","Each one makes room for 25 more in the pack","Her biri çantaya 25 yer ekler"),S0,Y,17,GXLedgerSide,Smoky);
		Y+=18;
	}
	const float Strip=Done.IsEmpty()?0:40; // what is done keeps its place as a row of pictures
	int32 Shown=0;
	for (const auto* G:Open)
	{
		const bool bLast=Shown+1==Open.Num();
		if (Y+50+(bLast?0:24)>End-Strip) break;
		const int32 Have=Reached(*G);
		P.Box(S0,Y,GXLedgerSide,50,Card);
		Icon(H,G->Item,S0+30,Y+24,40,K);
		const float Its=P.Write(FString::Printf(TEXT("%d / %d"),Have,G->Count),S1-14,Y+24,20,Have?Copper:Text,Bold,2);
		const float Room=GXLedgerSide-60-14-Its-12;
		const FString Said=Tr(G->Az,G->En,G->Turk);
		const auto Two=P.Lines(Said,16,Room);
		if (P.Long(Said,18)<=Room||Two.Num()<2) P.Squeeze(Said,S0+60,Y+24,18,Room,Text);
		else for (int32 N=0;N<2;N++) P.Write(Two[N],S0+60,Y+24+19*N-9.5,16,Text);
		Bar(S0,Y+47,GXLedgerSide,3,double(Have)/G->Count,Copper);
		Y+=56;Shown++;
	}
	if (const int32 More=Open.Num()-Shown;More>0) {P.Write(FString::Printf(TEXT("+%d %s"),More,*GX("məqsəd","more goals","hedef")),S0,Y+10,17,Smoky);Y+=24;}
	if (!Done.IsEmpty()&&Y+36<=End)
	{
		float X=S0+P.Write(FString::Printf(TEXT("%s %d"),*GX("Hazır","Done","Tamam"),Done.Num()),S0,Y+18,18,Green)+16;
		for (const auto* G:Done) {if (X+32>S1) break;Icon(H,G->Item,X+16,Y+18,32,K);X+=38;}
	}
}
void UGenesisSession::LedgerClick(float X,float Y,float W)
{
	const float L=(W-GXLedgerW)/2,T=(1080-GXLedgerH)/2;
	if (X<L||X>L+GXLedgerW||Y<T||Y>T+GXLedgerH) {Command(22);return;}
	for (const auto& One:GXLedgerSpots)
	{
		if (!One.Where.IsInside(FVector2D(X,Y))) continue;
		if (One.Tale>=0) Speak(One.Tale);
		else if (S->OpenGift()>=0) TakeGift(One.Way);
		return;
	}
}
#undef GX
