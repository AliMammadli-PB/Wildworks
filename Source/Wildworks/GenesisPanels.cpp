// What stands on the screen while the game is played, drawn with the hand of the menus (GenesisPaint.h): the machine that is
// looked at, its grid, the line under the crosshair and the notices. The goals are in GenesisEra.cpp.
#include "GenesisPaint.h"
#include "GenesisBuilder.h"
#include "WWCharacter.h"
#include "WWSettings.h"

#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

// The machine, chest or post under the crosshair, at the right below the goals: how it is doing and why, what goes in and comes
// out, what the number keys do. Returns where it ends.
float UGenesisSession::DrawMachine(AWWHUD& H,const FGXUnit& U,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	const auto& Def=*S->Def(U.Kind);
	const auto* Now=S->Recipe(U);
	const float X0=W-456+24,X1=W-36-24,Wide=X1-X0,Top=FMath::Max(210.f,GoalsLow+14); // under the goals, however long they are
	const float Pace=S->Pace(U);
	const bool bMarked=Def.Seconds>0&&!UGenesisSave::Relay(U.Kind),bStore=UGenesisSave::Store(U.Kind),bCrate=UGenesisSave::Crate(U.Kind);
	const FString Stands=Why(U),Min=GX("dəq","min","dk");
	const FLinearColor Cell=FLinearColor(1,1,1,.02f);
	float Y=Top;
	auto Line1=[&](const FString& V,const FLinearColor& Tint,float Px=18){for (const FString& One:P.Lines(V,Px,Wide)) {P.Write(One,X0,Y,Px,Tint);Y+=Px*1.4f;}};
	auto Pic=[&](FName Item,float X,float Mid,float Size){if (!P.bDry) Icon(H,Item,X,Mid,Size,K);};
	auto Held1=[&](const TArray<FWWStack>& In){int32 N=0;for (const auto& T:In) N+=T.Count;return N;};
	// First it is only measured, then the panel is laid under it and it is drawn.
	for (P.bDry=true;;)
	{
		Y=Top+36;
		// ---- its name, its mark, its power
		float Right=X1;
		if (Def.Power) Right-=P.Write(FString::Printf(TEXT("%.0f kW"),FMath::Abs(Def.Power)*(Def.Power<0?U.Rate():1.f)),X1,Y,22,Def.Power>0?Green:Smoky,TEXT("SemiBold"),2)+16;
		if (bStore)
		{
			const int32 N=Held1(U.Input),Most=UGenesisSave::Capacity(U.Kind);
			Right-=P.Write(FString::Printf(TEXT("%d / %d"),N,Most),Right,Y,22,N>=Most?Red:Smoky,TEXT("SemiBold"),2)+16;
		}
		const float Called=FMath::Min(P.Long(Name(U.Kind),34,TEXT("SemiBold")),Right-X0-(bMarked?44:0));
		P.Squeeze(Name(U.Kind),X0,Y,34,Called+1,Text,TEXT("SemiBold"));
		if (bMarked) P.Write(U.Mark==3?TEXT("III"):U.Mark==2?TEXT("II"):TEXT("I"),X0+Called+14,Y+1,24,Smoky,TEXT("SemiBold"));
		// ---- how it is doing, and why
		Y+=34;
		const bool bWorks=U.Busy||(Def.Power>0&&U.Live&&Stands.IsEmpty());
		if (!bStore||!Stands.IsEmpty()||U.Tripped)
		{
			const FLinearColor Tint=U.Tripped?Red:!Stands.IsEmpty()?Copper:bWorks?Green:Smoky;
			const FString Says=U.Tripped?GX("Qoruyucu atıb","The fuse has blown","Sigorta attı"):!Stands.IsEmpty()?Stands:bWorks?GX("İşləyir","Working","Çalışıyor"):GX("Gözləyir","Waiting","Bekliyor");
			P.Box(X0,Y-5,10,10,Tint);
			for (const FString& One:P.Lines(Says,18,Wide-20)) {P.Write(One,X0+20,Y,18,Tint);Y+=25;}
			Y+=8;
		}
		// ---- what it is about
		if (U.Kind=="Tank")
		{
			const int32 N=U.Input.IsEmpty()?0:U.Input[0].Count;
			P.Box(X0,Y,72,72,Cell);
			if (N) Pic(U.Input[0].Item,X0+36,Y+36,58);
			P.Squeeze(N?Name(U.Input[0].Item):GX("Boşdur","Empty","Boş"),X0+90,Y+18,24,Wide-90,Text,TEXT("SemiBold"));
			P.Write(FString::Printf(TEXT("%d / %d"),N,UGenesisSave::TankRoom),X0+90,Y+46,18,Smoky);
			P.Box(X0,Y+82,Wide,6,Dim);P.Box(X0,Y+82,Wide*N/UGenesisSave::TankRoom,6,Copper);
			Y+=108;
		}
		else if (U.Kind=="Sorter")
		{
			if (U.Recipe.IsNone()) Line1(GX("Süzgəc yoxdur: hər şey hər yana","No filter: anything goes anywhere","Filtre yok: her şey her yöne"),Text);
			else
			{
				P.Box(X0,Y,72,72,Cell);Pic(U.Recipe,X0+36,Y+36,58);
				P.Squeeze(Name(U.Recipe),X0+90,Y+18,24,Wide-90,Text,TEXT("SemiBold"));
				P.Squeeze(GX("önə, qalanı yanlara","to the front, the rest to the sides","öne, kalanı yanlara"),X0+90,Y+46,18,Wide-90,Smoky);
				Y+=90;
			}
		}
		else if (U.Kind=="DronePort"||U.Kind=="CableTower")
		{
			// The drones or cabins that leave from here and those that come.
			const bool Roped=U.Kind=="CableTower";
			int32 Shown=0;
			for (const auto& L:S->Links)
			{
				if (!UGenesisSave::Flies(L.Kind)||(L.From!=U.Id&&L.To!=U.Id)||Shown>2) continue;
				const bool Out=L.From==U.Id;
				const int32 Most=UGenesisSave::FlyLoad(L.Kind);
				const float Round=2*L.Length/UGenesisSave::FlySpeed(L.Kind)+.2f*Most;
				P.Write(Roped?Out?GX("Gedən kabina","Cabin out","Giden kabin"):GX("Gələn kabina","Cabin in","Gelen kabin"):Out?GX("Gedən dron","Drone out","Giden dron"):GX("Gələn dron","Drone in","Gelen dron"),X0,Y,18,Text);
				P.Write(FString::Printf(TEXT("%.0f m    %d / %d    %.0f / %s"),L.Length/100,L.Load.Num(),Most,60*Most/Round,*Min),X1,Y,18,Smoky,nullptr,2);
				Y+=26;Shown++;
			}
			if (!Shown) Line1(Roped?GX("Kanat yoxdur. B: Kanat yolu seç, iki dirəyi göstər","No rope. B: choose Cable way, point at two towers","Halat yok. B: Teleferik hattı seç, iki direği göster"):GX("Dron yoxdur. B: Dron seç, iki meydançanı göstər","No drone. B: choose Drone, point at two ports","Dron yok. B: Dron seç, iki istasyonu göster"),Smoky);
			Y+=4;
		}
		else if (U.Kind=="TruckStop")
		{
			Line1(U.Open?GX("Yük maşını burada boşalır","A truck is emptied here","Kamyon burada boşaltılır"):GX("Yük maşını burada dolur","A truck is loaded here","Kamyon burada yüklenir"),Text,19);
			int32 Calls=0,Aboard1=0;
			for (const auto& T:S->Trucks) if (T.Knows&&T.Halts.ContainsByPredicate([&](const FGXHalt& Stop){return Stop.Id==U.Id;})) {Calls++;Aboard1+=Held1(T.Load);}
			Line1(Calls?FString::Printf(TEXT("%s %d,   %d / %d"),*GX("Gələn yük maşını:","Trucks that call:","Uğrayan kamyon:"),Calls,Aboard1,Calls*UGenesisSave::TruckRoom):GX("Yük maşını yoxdur. Düzəlt, bura qoy, o biri dayanacağa sürüb qayıt","No truck. Craft one, put it here, drive to the other stop and back","Kamyon yok. Üret, buraya koy, diğer durağa sürüp dön"),Smoky);
			Y+=4;
		}
		else if (U.Kind=="Miner"||Now)
		{
			// What goes in, an arrow, what comes out, how fast, and how much of it lies ready.
			const TArray<FWWStack> Feed=Now&&U.Kind!="Miner"?Now->Feed:TArray<FWWStack>();
			const FName Out=U.Kind=="Miner"?U.Mined():S->Product(U);
			const float Size=Feed.Num()>2?58:72;
			float X=X0;
			for (const auto& F:Feed)
			{
				const int32 Have=WWStacks::Count(U.Input,F.Item);
				P.Box(X,Y,Size,72,Have>=F.Count?Cell:FGXPen::Faint(Red,.2f));
				Pic(F.Item,X+Size/2,Y+30,Size-20);
				P.Write(FString::Printf(TEXT("%d / %d"),Have,F.Count),X+Size/2,Y+60,18,Have>=F.Count?Hex(0xD3DCDA):Red,TEXT("SemiBold"),1);
				X+=Size+6;
			}
			if (!Feed.IsEmpty()) {if (!P.bDry) P.Arrow(FVector2D(X+11,Y+36),0,7,Smoky);X+=28;}
			P.Box(X,Y,Size,72,Cell);Pic(Out,X+Size/2,Y+36,Size-14);
			X+=Size+16;
			const int32 Ready=Held1(U.Output);
			const float Room=X1-X;
			const FString Rate=FString::Printf(TEXT("%.0f / %s"),U.Kind=="Miner"?60/Def.Seconds*Pace*U.Rich:60/(Now->Time>0?Now->Time:Def.Seconds)*Pace,*Min);
			const FString Lies=FString::Printf(TEXT("%d %s"),Ready,*GX("hazırdır","ready","hazır"));
			P.Squeeze(Name(U.Kind=="Miner"?Out:Now->Item)+(U.Kind=="Miner"&&U.Rich>1?TEXT("  x2"):TEXT("")),X,Y+16,24,Room,Text,TEXT("SemiBold"));
			if (P.Long(Rate,18)+P.Long(Lies,18)+16<Room) {P.Write(Rate,X,Y+48,18,Smoky);P.Write(Lies,X1,Y+48,18,Ready?Text:Smoky,nullptr,2);}
			else {P.Write(Rate,X,Y+39,17,Smoky);P.Write(Lies,X,Y+60,17,Ready?Text:Smoky);}
			const float Full=Now&&Now->Time>0?Now->Time:Def.Seconds;
			P.Box(X0,Y+82,Wide,6,Dim);P.Box(X0,Y+82,Wide*FMath::Clamp(U.Progress/FMath::Max(.01f,Full),0.f,1.f),6,U.Live?Copper:Smoky);
			Y+=108;
		}
		// ---- what lies in it, most of all first
		if (U.Kind!="Tank"&&(bStore||!Now)&&!U.Input.IsEmpty())
		{
			auto Most=U.Input;Most.StableSort([](const FWWStack& A,const FWWStack& B){return A.Count>B.Count;});
			const int32 Fit=Most.Num()>6?5:6;
			const float Each=(Wide+6)/6;
			for (int32 I=0;I<FMath::Min(Fit,Most.Num());I++)
			{
				P.Box(X0+Each*I,Y,Each-6,72,Cell);Pic(Most[I].Item,X0+Each*I+(Each-6)/2,Y+29,44);
				P.Write(FString::FromInt(Most[I].Count),X0+Each*I+(Each-6)/2,Y+60,18,Hex(0xD3DCDA),TEXT("SemiBold"),1);
			}
			if (Most.Num()>6) P.Write(FString::Printf(TEXT("+%d"),Most.Num()-5),X0+Each*5+(Each-6)/2,Y+36,24,Smoky,TEXT("SemiBold"),1);
			Y+=88;
		}
		if (UGenesisSave::Smoky(U.Kind))
		{
			P.Write(U.Clean>0?Name("Filter"):GX("Filtrsiz tüstüləyir","Smokes without a filter","Filtresiz tütüyor"),X0,Y+4,18,U.Clean>0?Text:Smoky);
			if (U.Clean>0) P.Write(FString::Printf(TEXT("%d:%02d"),int32(U.Clean)/60,int32(U.Clean)%60),X1,Y+4,18,Green,nullptr,2);
			Y+=30;
		}
		// ---- the keys
		Y+=8;
		int32 Set=0; // in two columns
		auto Key=[&](const FString& On,const FString& Does)
		{
			const bool bLong=P.Long(Does,18)>Wide/2-56; // a row of its own
			if (Set&&(Set%2==0||bLong)) Y+=36;
			if (bLong&&Set%2) Set++;
			const float At=X0+(Set++%2)*(Wide/2+6),Its=P.Cap(On,At,Y,false,28)+10;
			P.Squeeze(Does,At+Its,Y,18,(bLong?Wide:Wide/2-6)-Its,Hex(0xD3DCDA));
			if (bLong) Set++;
		};
		if (U.Tripped) Key(WWKeySays("Take"),GX("Qoruyucunu qaldır","Reset the fuse","Sigortayı kaldır"));
		if (bCrate) {Key(WWKeySays("Take"),GX("Aç","Open","Aç"));Key(Builder->Digit(0),GX("Hamısını götür","Take all","Hepsini al"));Key(Builder->Digit(1),GX("Yüklə","Load","Yükle"));}
		else {Key(Builder->Digit(0),GX("Götür","Take","Al"));Key(Builder->Digit(1),GX("Yüklə","Load","Yükle"));Key(Builder->Digit(2),GX("Boşalt","Empty","Boşalt"));}
		if (U.Kind=="TruckStop") Key(Builder->Digit(4),U.Open?GX("Yük maşınını doldursun","Load trucks instead","Kamyonu yüklesin"):GX("Yük maşınını boşaltsın","Empty trucks instead","Kamyonu boşaltsın"));
		if (U.Kind=="Sorter") Key(Builder->Digit(4),GX("Süzgəci dəyiş","Change the filter","Filtreyi değiştir"));
		if (U.Kind=="Smelter"&&!U.Tripped) Key(WWKeySays("Take"),GX("Nə əritsin, seç","Choose what to smelt","Ne eritsin, seç"));
		else if (const auto* Can=S->Makes.Find(U.Kind);Can&&Can->FilterByPredicate([&](int32 I){return S->Knows(S->Catalog->Entries[I]);}).Num()>1) Key(Builder->Digit(4),GX("Resepti dəyiş","Change recipe","Tarifi değiştir"));
		// ---- the next mark: what it takes, and how much of that is in the pack
		if (bMarked&&U.Mark<(S->Era>=7?3:2))
		{
			const auto Price=UGenesisSave::MarkCost(U.Mark+1,Has("Titanium")>=4);
			bool bCan=true;
			for (const auto& Part:Price) bCan&=Has(Part.Item)>=Part.Count;
			P.Box(X0,Y+26,Wide,1,Dim);Y+=52;
			const float X=X0+P.Cap(Builder->Digit(3),X0,Y,false,28)+10;
			float At=X1;
			for (int32 I=Price.Num()-1;I>=0;I--)
			{
				const int32 Have=Has(Price[I].Item);
				At-=P.Write(FString::Printf(TEXT("%d/%d"),FMath::Min(Have,999),Price[I].Count),At,Y,18,Have>=Price[I].Count?Green:Red,TEXT("SemiBold"),2)+19;
				Pic(Price[I].Item,At,Y,30);At-=27;
			}
			P.Squeeze((U.Mark==1?TEXT("II: "):TEXT("III: "))+GX("daha sürətli","faster","daha hızlı"),X,Y,18,At-X,bCan?Text:Smoky);
		}
		Y+=32;
		if (!P.bDry) break;
		P.bDry=false;
		P.Box(X0-24,Top,Wide+48,Y-Top,Panel);
	}
	return Y;
}

// The grid the thing looked at belongs to: what is used, what is made, and the last minute of both.
void UGenesisSession::DrawPower(AWWHUD& H,float W,float K,float Top)
{
	using namespace GXC;
	const auto* U=Target();
	if (!U||!S->Grids.IsValidIndex(U->Circuit)) return;
	FGXPaint P(H,W,K);
	const auto& G=S->Grids[U->Circuit];
	const auto* Past=Meter.Find(U->Circuit);
	bool bDrawn=false; // has anything run in the last minute
	if (Past&&Past->Num()>1) for (const auto& One:*Past) bDrawn|=One.X>.5f||One.Y>.5f;
	const float X0=W-456+24,X1=W-36-24,Wide=X1-X0,Short=G.Cells?154:124;
	bDrawn&=Top+Short+120<=1064; // no room under a tall machine: the curve is left out, it never goes over the machine's box
	const float High=Short+(bDrawn?120:0);
	Top=FMath::Min(Top,1064-High);
	P.Box(X0-24,Top,Wide+48,High,Panel);
	const float Named=P.Write(GX("Elektrik","Power","Elektrik"),X0,Top+30,26,Text,TEXT("SemiBold"));
	P.Write(FString::Printf(TEXT("%s %d/%d"),*GX("yuva","sockets","priz"),S->Wires(U->Id),UGenesisSave::Sockets(U->Kind)),X0+Named+14,Top+31,17,Smoky);
	const float Over=G.Supply-G.Demand;
	const FString State=U->Tripped?GX("Qoruyucu atıb","Fuse blown","Sigorta attı"):Over<0?FString::Printf(TEXT("%d kW %s"),FMath::CeilToInt32(-Over),*GX("çatmır","missing","eksik")):!U->Live?GX("Güc yoxdur","No power","Güç yok"):FString::Printf(TEXT("%.0f kW %s"),Over,*GX("artıqdır","to spare","fazla"));
	P.Write(State,X1,Top+30,18,U->Tripped||Over<0||!U->Live?Red:Green,nullptr,2);
	float Y=Top+70;
	const float Used=P.Write(FString::Printf(TEXT("%.0f"),G.Demand),X0,Y,30,Over<0?Red:Copper,TEXT("SemiBold"));
	P.Write(GX("kW işlənir","kW used","kW harcanıyor"),X0+Used+8,Y+2,18,Smoky);
	const float Made=P.Write(GX("kW istehsal","kW made","kW üretim"),X1,Y+2,18,Smoky,nullptr,2);
	P.Write(FString::Printf(TEXT("%.0f"),G.Supply),X1-Made-8,Y,30,Text,TEXT("SemiBold"),2);
	Y+=28; // what stands idle asks for nothing, so what it would take is told apart: the fuse goes when that is more than is made
	P.Squeeze(FString::Printf(TEXT("%s %.0f kW"),*GX("maşınların hamısı birdən işləsə","with every machine at work","bütün makineler çalışırsa"),G.Most),X0,Y+2,16,Wide,G.Most>G.Supply+.5f?Copper:Smoky);
	if (G.Cells)
	{
		Y+=30;
		const float Full=FMath::Clamp(G.Stored/(G.Cells*UGenesisSave::BatterySize),0.f,1.f);
		P.Write(GX("Batareya","Battery","Batarya"),X0,Y,18,Smoky);P.Write(FString::Printf(TEXT("%.0f %%"),100*Full),X1,Y,18,Text,nullptr,2);
		P.Box(X0+120,Y-3,Wide-190,6,Dim);P.Box(X0+120,Y-3,(Wide-190)*Full,6,Full<.15f?Red:Green);
	}
	if (!bDrawn) return;
	// Used is the filled part, made the light line over it: where the filled part comes over the line there is too little.
	const float Foot=Y+96;
	P.Box(X0,Foot,Wide,1,Dim);
	{
		float Most=10;
		for (const auto& One:*Past) Most=FMath::Max3(Most,One.X,One.Y);
		const float Reach1=Wide-44; // at the right each line has its number
		auto At=[&](int32 I,float V){return FVector2D(X0+Reach1*(60-Past->Num()+I)/59.,Foot-68*V/Most);};
		for (int32 I=1;I<Past->Num();I++)
		{
			const auto &A=(*Past)[I-1],&B=(*Past)[I];
			const FLinearColor Tint=B.X>B.Y?Red:Copper;
			P.Pen.Quad(FVector2D(At(I-1,0).X,Foot),At(I-1,A.X),At(I,B.X),FVector2D(At(I,0).X,Foot),FGXPen::Faint(Tint,.32f),FGXPen::Faint(Tint,.32f));
			P.Pen.Line(At(I-1,A.X),At(I,B.X),2.4,Tint,Tint);
		}
		for (int32 I=1;I<Past->Num();I++) P.Pen.Line(At(I-1,(*Past)[I-1].Y),At(I,(*Past)[I].Y),2.4,Text,Text);
		P.Pen.Flush();
		// The two numbers never lie on each other.
		double Give=At(Past->Num()-1,Past->Last().Y).Y,Take=At(Past->Num()-1,Past->Last().X).Y;
		if (FMath::Abs(Give-Take)<20) {const double Mid=FMath::Min((Give+Take)/2,double(Foot-18)),Way=Give<=Take?10:-10;Give=Mid-Way;Take=Mid+Way;}
		P.Write(FString::Printf(TEXT("%.0f"),Past->Last().Y),X1,Give,18,Text,TEXT("SemiBold"),2);
		P.Write(FString::Printf(TEXT("%.0f"),Past->Last().X),X1,FMath::Min(Take,double(Foot-8)),18,Past->Last().X>Past->Last().Y?Red:Copper,TEXT("SemiBold"),2);
	}
	const float Ago=P.Write(GX("1 dəqiqə əvvəl","a minute ago","1 dakika önce"),X0,Foot+20,16,Smoky),Late=P.Write(GX("indi","now","şimdi"),X1,Foot+20,16,Smoky,nullptr,2);
	if (G.Supply>G.Firm) P.Squeeze(FString::Printf(TEXT("%s %.0f kW"),*GX("külək dayansa, qalan","without wind","rüzgâr durursa kalan"),G.Firm),X0+Ago+(Wide-Ago-Late)/2,Foot+20,16,Wide-Ago-Late-20,G.Firm<G.Demand?Copper:Smoky,nullptr,1);
}

// The line under the crosshair. It comes as one string with wide gaps ("Chest     E   Open     X   Take down"); what stands
// alone between two gaps and is the name of a key is drawn as that key, the one the player has it on.
void UGenesisSession::DrawNotice(AWWHUD& H,const FString& Said,float W,float K,bool bBad)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	struct FBit {FString Says;bool bKey;};
	TArray<FBit> Bits;
	FString Left=Said;
	while (!(Left=Left.TrimStartAndEnd()).IsEmpty())
	{
		int32 Cut=Left.Find(TEXT("  "),ESearchCase::CaseSensitive);
		if (Cut<0) Cut=Left.Len();
		const FString Bit=Left.Left(Cut);
		Left=Left.Mid(Cut);
		if (Bit==TEXT("/")) continue;
		const FWWKey* Its=WWKeys().FindByPredicate([&](const FWWKey& One){return WWKeyName(One.Default)==Bit;});
		if (Its) Bits.Add({WWKeySays(Its->Id),true});
		else Bits.Add({Bit,WWKeys().ContainsByPredicate([&](const FWWKey& One){return WWKeySays(One.Id)==Bit;})});
	}
	if (Bits.IsEmpty()) return;
	float Px=20,Wide=0;
	for (int32 Round=0;Round<2;Round++)
	{
		Wide=0;
		for (int32 I=0;I<Bits.Num();I++) Wide+=(I?Bits[I-1].bKey&&!Bits[I].bKey?10:26:0)+(Bits[I].bKey?FMath::Max(30.f,P.Long(Bits[I].Says,18,TEXT("SemiBold"))+18):P.Long(Bits[I].Says,Px));
		if (Round||Wide<=W-160) break;
		Px=FMath::Max(16.f,Px*(W-160)/Wide);
	}
	double X=(W-Wide)/2;
	const FBox2D B(FVector2D(X-24,666),FVector2D(X+Wide+24,718));
	P.Box(B,Panel);
	if (bBad) P.Box(B.Min.X,B.Min.Y,4,52,Red);
	if (Undoing>0) P.Box(B.Min.X,715,B.GetSize().X*FMath::Min(1.f,Undoing/UndoHold),3,Red); // held long enough, it comes down
	for (int32 I=0;I<Bits.Num();I++)
	{
		if (I) X+=Bits[I-1].bKey&&!Bits[I].bKey?10:26;
		X+=Bits[I].bKey?P.Cap(Bits[I].Says,X,692,false,30):P.Write(Bits[I].Says,X,692,Px,bBad&&I?Red:Text);
	}
}
// What has just happened, at the upper left.
void UGenesisSession::DrawToast(AWWHUD& H,float K)
{
	if (ToastTime<=0) return;
	FGXPaint P(H,H.Canvas->ClipX/K,K);
	const float Z=UWWUserSettings::Get()->Letters(),Px=20*Z,Step=28*Z;
	const auto Rows=P.Lines(Toast,Px,620);
	float Wide=252;
	for (const FString& Row:Rows) Wide=FMath::Max(Wide,P.Long(Row,Px));
	const float Ends=ToastSum.IsEmpty()||Rows.IsEmpty()?0:P.Long(Rows.Last(),Px)+30; // what the goal has of it now stands behind the last word
	if (Ends>0) Wide=FMath::Max(Wide,Ends+P.Long(ToastSum,Px,TEXT("SemiBold")));
	const float High=20+Step*Rows.Num();
	P.Box(36,52,Wide+48,High,GXC::Panel);P.Box(36,52,4,High,GXC::Copper);
	if (Ends>0) P.Write(ToastSum,60+Ends,62+Step*(Rows.Num()-.5f),Px,bToastFull?GXC::Green:GXC::Copper,TEXT("SemiBold"));
	for (int32 I=0;I<Rows.Num();I++) P.Write(Rows[I],60,62+Step*(I+.5f),Px,GXC::Text);
}
// A few lines somebody says or that are read, on a dark ground with the copper edge: Top is counted from the foot up.
void UGenesisSession::DrawWords(AWWHUD& H,const FString& Who,const FString& Said,float Foot,float W,float K)
{
	FGXPaint P(H,W,K);
	TArray<FString> Rows,Parts;
	Said.ParseIntoArray(Parts,TEXT(" / "));
	const float Z=UWWUserSettings::Get()->Letters();
	for (const FString& Part:Parts) Rows.Append(P.Lines(Part,20*Z,804));
	const float High=28+29*Z*Rows.Num()+(Who.IsEmpty()?0:30),Top=Foot-High;
	P.Box(W/2-430,Top,860,High,GXC::Panel);P.Box(W/2-430,Top,4,High,GXC::Copper);
	float Y=Top+28;
	if (!Who.IsEmpty()) {P.Write(Who,W/2-402,Y,21,GXC::Copper,TEXT("SemiBold"));Y+=30;}
	for (const FString& Row:Rows) {P.Write(Row,W/2-402,Y,20*Z,GXC::Text);Y+=29*Z;}
}
#undef GX
