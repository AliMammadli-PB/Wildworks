// See GenesisLobby.h. The sheet is 1080 high; the friends take a quarter of its width.
#include "GenesisLobby.h"
#include "GenesisCoop.h"
#include "GenesisParty.h"
#include "WWCharacter.h"
#include "WWLine.h"
#include "WWPad.h"
#include "WWSettings.h"
#include "WWTalk.h"
#include "WWText.h"
#include "HAL/PlatformApplicationMisc.h"

#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))
namespace WWLobbyPage
{
	constexpr double Top=176,Row=54,Side=96;
	FString Fill(const FString& Text,const FString& A,const FString& B=FString(),const FString& D=FString()) {return FString::Format(*Text,{A,B,D});}
	FString Clock(double Seconds) {const int32 S=FMath::Max(0,int32(Seconds));return FString::Printf(TEXT("%d:%02d"),S/60,S%60);}
	FString Letters(const FString& Name) // letters and digits alone, eleven of them: with "-1234" behind them the switchboard's sixteen are full
	{
		FString Out;
		for (const TCHAR L:UWWUserSettings::Clean(Name)) if (L!=' '&&L!='-'&&L!='_') Out.AppendChar(L);
		return Out.Left(11);
	}
}
void UGenesisSession::OpenLobby(bool bOpen) {Lobby->Open(bOpen);}
void FGXLobby::Beep() {Home.C->Sound(Home.C->UiSelect,.6f);}
void FGXLobby::Open(bool bOpen)
{
	using namespace GXC;using namespace WWLobbyPage;
	Home.bLobby=bOpen;bNaming=bFirst1=false;Said.Reset();AskFor.Reset();Swaps=-1;
	auto& Near=FWWNear::Get();
	if (!bOpen) {Near.Close();FWWTalk::Get().bTest=false;Home.C->Sound(Home.C->UiBack,.6f);return;}
	Spots=FGXSpots();From=FromWorld=0;bPicked=false;Were=0;
	auto& Co=FGXCoop::Get();
	FWWLine::Get().Said.Reset();
	if (Home.Title) Co.bStarting=false; // back from the page where the world is picked
	else if (!Co.Guest()) FGXParty::Get().Is.Play=WWParty::World;
	Co.Watch();
	FWWLine::Get().Want();
}
FString FGXLobby::News() const
{
	using namespace GXC;using namespace WWLobbyPage;
	const auto& Co=FGXCoop::Get();
	if (Co.Role!=FGXCoop::ERole::Alone) return Co.Says();
	return FWWLine::Get().Asks.IsEmpty()?FString():GX("Yeni dostluq istəyi var","There is a friend request","Yeni arkadaşlık isteği var");
}
void FGXLobby::Enter(const FString& Where)
{
	using namespace GXC;using namespace WWLobbyPage;
	auto* C=Home.C.Get();
	if (!Home.Title&&!FGXCoop::Get().Two()) for (int32 I=0;I<3&&!C->bMenu;I++) Home.Command(15); // out of a world of their own: it waits under the menu, saved, until the friend starts. The first one may only close a page
	FGXCoop::Get().Call(Where);
	if ((Home.Title||C->bMenu)&&!Home.bLobby) Home.OpenLobby(true);
}
bool FGXLobby::Key(int32 Key)
{
	using namespace GXC;using namespace WWLobbyPage;
	if (Key==13||Key==14) return false; // saving and the frame counter work here too
	if (Key==15||Key==10)
	{
		if (!bNaming) Home.OpenLobby(false);
		else Names(false);
	}
	else if (Key==11||Key==12||Key==3||Key==30) {if (Spots.Go(Key)) Home.C->Sound(Home.C->UiMove,.5f);}
	else if (Key==9||Key==1) {if (Spots.Press()) Beep();}
	return true;
}

// ---- the name
void FGXLobby::First()
{
	using namespace GXC;using namespace WWLobbyPage;
	static bool bOnce=false;
	if (bOnce||Home.bLobby) return;
	bOnce=true;
	auto* Set=UWWUserSettings::Get();
	if (Set->bNickAsked||!Set->Nickname.IsEmpty()||FApp::IsUnattended()||FCString::Strifind(FCommandLine::Get(),TEXT("-gx"))||FCString::Strifind(FCommandLine::Get(),TEXT("-wwshot"))) return; // a test plays with nobody at the keys
	Open(true);Names(true);bFirst1=true;
}
void FGXLobby::Names(bool bUp)
{
	using namespace GXC;using namespace WWLobbyPage;
	auto* Set=UWWUserSettings::Get();
	bNaming=bUp;Spots=FGXSpots();
	if (bUp)
	{
		Bare.Reset();Tag1.Reset();
		if (!UWWUserSettings::Tagged(Set->Nickname,&Bare,&Tag1)) Bare=Letters(Set->Nickname);
		if (Tag1.IsEmpty()) Tag1=UWWUserSettings::NewTag();
		return;
	}
	Set->bNickAsked=true;Set->SaveSettings();
	if (bFirst1) Home.OpenLobby(false);
}
void FGXLobby::Named()
{
	using namespace GXC;using namespace WWLobbyPage;
	if (Bare.Len()<3) {Tell(GX("Adda ən azı 3 hərf olmalıdır","A name has at least 3 letters","Adda en az 3 harf olmalı"));return;}
	auto* Set=UWWUserSettings::Get();
	Set->Nickname=Bare+TEXT("-")+Tag1;
	auto& Far=FWWLine::Get();
	Far.Said.Reset();
	if (Far.Up()) Far.Hello();else Far.Want();
	Names(false);
}
void FGXLobby::DrawName(FGXPaint& P)
{
	using namespace GXC;using namespace WWLobbyPage;
	const double X=P.W/2-370,Y=236,Wide=740;
	P.Box(X-40,Y-40,Wide+80,620,Panel);P.Box(X-40,Y-40,Wide+80,3,Copper);
	P.Write(GX("Adın nə olsun?","What is your name?","Adın ne olsun?"),X,Y+18,46,Text,TEXT("Bold"));
	double At=Y+66;
	for (const FString& Line1:P.Lines(GX("Dostların səni bu adla tapır və oyuna çağırır. Nömrəni oyun özü qoyur ki, eyni adlı oyunçular qarışmasın.","Friends find and invite you by this name. The game adds the number, so that players with the same name are not mixed up.","Arkadaşların seni bu adla bulur ve oyuna çağırır. Numarayı oyun kendisi ekler, aynı adlı oyuncular karışmasın diye."),20,float(Wide))) {P.Write(Line1,X,At,20,Smoky);At+=28;}
	const FBox2D Field(FVector2D(X,Y+136),FVector2D(X+Wide,Y+232));
	const bool On=Spots.Add(TEXT("field"),Field,[this]
	{
		Home.C->OpenBox(GX("Adın: 3-11 hərf və ya rəqəm","Your name: 3 to 11 letters or digits","Adın: 3-11 harf ya da rakam"),Bare,[this](const FString& Now) {FString Its=Now,Its1;if (UWWUserSettings::Tagged(UWWUserSettings::Typed(Now),&Its1)) Its=Its1;Bare=Letters(Its);Spots.At=Bare.Len()<3?TEXT("field"):TEXT("yes");});
	});
	P.Box(Field,Hex(0x0A1013,.9f));P.Rim(Field,On?3:1,On?Copper:Smoky);
	if (Bare.IsEmpty()) P.Write(GX("Adını yaz","Type your name","Adını yaz"),Field.GetCenter().X,Field.GetCenter().Y,34,Smoky,nullptr,1);
	else GXName(P,Bare+TEXT("#")+Tag1,Field.GetCenter().X,Field.GetCenter().Y,52,Text,TEXT("SemiBold"),1,float(Wide-40));
	P.Write(GX("3-11 hərf və ya rəqəm","3 to 11 letters or digits","3-11 harf ya da rakam"),X,Y+254,17,Smoky);
	const bool bBad=!Said.IsEmpty()&&FPlatformTime::Seconds()<SaidTill;
	if (bBad) P.Squeeze(Said,X+Wide,Y+254,18,float(Wide*.6),Red,nullptr,2);
	auto Box=[&](double X0,double Y0,double Many,double High) {return FBox2D(FVector2D(X+X0,Y+Y0),FVector2D(X+X0+Many,Y+Y0+High));};
	Button(P,TEXT("tag"),Box(0,290,360,52),GX("Başqa nömrə","Another number","Başka numara"),[this] {Tag1=UWWUserSettings::NewTag();});
	Button(P,TEXT("any"),Box(380,290,360,52),GX("Mənə ad tap","Find me a name","Bana ad bul"),[this] // for whoever plays with a pad, and has no letters at hand
	{
		static const TCHAR* const Some[]={TEXT("Palma"),TEXT("Bulud"),TEXT("Qartal"),TEXT("Ulduz"),TEXT("Tufan"),TEXT("Vulkan"),TEXT("Kokos"),TEXT("Delfin"),TEXT("Tukan"),TEXT("Kompas"),TEXT("Marcan"),TEXT("Kapitan"),TEXT("Fener"),TEXT("Robinson")};
		const FString Was=Bare;
		while (Bare==Was) Bare=Some[FMath::RandRange(0,int32(UE_ARRAY_COUNT(Some))-1)];
	});
	Button(P,TEXT("yes"),Box(0,370,Wide,68),GX("Təsdiq et","That is my name","Onayla"),[this] {Named();},1,28);
	Button(P,TEXT("later"),Box(0,456,FWWLine::Get().Name.IsEmpty()||bFirst1?Wide:360,46),bFirst1?GX("Sonra seçərəm","I will choose later","Sonra seçerim"):GX("Geri","Back","Geri"),[this] {Names(false);});
	if (!FWWLine::Get().Name.IsEmpty()&&!bFirst1) Button(P,TEXT("forget"),Box(380,456,360,46),Sure(TEXT("forget"))?GX("Əminsən? Dostların da silinir","Sure? Your friends go with it","Emin misin? Arkadaşların da silinir"):GX("Adımı serverdən sil","Delete my name from the server","Adımı sunucudan sil"),[this]
	{
		if (!Asks(TEXT("forget"))) return; // the name is given back, and with it goes all that our server knows of this player
		auto* Set=UWWUserSettings::Get();Set->Nickname.Reset();Set->SaveSettings();FWWLine::Get().Tell(TEXT("forget"));
		Names(false);
	});
	P.Write(GX("Adını sonra Dostlar səhifəsində dəyişə bilərsən","You can change it later on the Friends page","Adını sonra Arkadaşlar sayfasında değiştirebilirsin"),P.W/2,Y+536,18,Smoky,nullptr,1);
}

// ---- the page
void FGXLobby::Draw(AWWHUD& H,float W,float K)
{
	using namespace GXC;using namespace WWLobbyPage;
	auto& Co=FGXCoop::Get();
	auto& Far=FWWLine::Get();
	auto& Pa=FGXParty::Get();
	if (Co.Role==FGXCoop::ERole::Alone) FWWNear::Get().Look();else FWWNear::Get().Close();
	if (!Far.Up()&&Far.Quiet()>20) Far.Want();
	FGXPaint P(H,W,K);
	if (Home.Title) Home.DrawBack(H,W,K);
	P.Box(0,0,W,1080,Hex(0x0A1013,.88f));
	FVector2D Mouse;
	const bool bMoved=Home.MouseMoved(H,K,Mouse);
	if (bNaming) DrawName(P);
	else
	{
		// A friend with whom a world has been played comes in: that world is what the page proposes.
		if (Pa.Host()&&Home.Title&&!bPicked&&Pa.Mates.Num()>Were)
		{
			const auto All=Worlds();
			for (const int32 N:All) if (Home.Kept[N-1].Mates.ContainsByPredicate([&](const FGXKeptMate& X){return Pa.Mates.ContainsByPredicate([&](const FGXParty::FMate& Y){return Y.bIn&&Y.Name==X.Name;});})) {Pa.Is.Play=WWParty::Again;Pa.Slot=N;break;}
		}
		if (!Pa.Mates.ContainsByPredicate([](const FGXParty::FMate& X){return !X.bIn;})) Were=Pa.Mates.Num();
		const double Left=FMath::Clamp(W*.25,370.,480.),X=Side+Left+44,Wide=W-Side-X;
		DrawHead(P);
		DrawFriends(P,Side,Left);
		DrawSlots(P,X,Wide);
		DrawPlays(P,X,Wide);
		DrawChoice(P,X,Wide);
		DrawFoot(P,X,Wide);
	}
	Spots.Done(bMoved,Mouse);
	Home.DrawTaps(P,96,{{TEXT("Up|Down|Left|Right"),GX("Seç","Select","Seç"),0},{TEXT("Enter"),GX("Təsdiq","Confirm","Onayla"),9},{TEXT("Esc"),bNaming&&bFirst1?GX("Sonra","Later","Sonra"):GX("Geri","Back","Geri"),15}});
}
void FGXLobby::DrawHead(FGXPaint& P)
{
	using namespace GXC;using namespace WWLobbyPage;
	auto& Co=FGXCoop::Get();
	auto& Far=FWWLine::Get();
	auto* Set=UWWUserSettings::Get();
	P.Write(GX("Dostlar","Friends","Arkadaşlar"),Side,76,54,Text,TEXT("Bold"));
	const double R=P.W-Side;
	if (Set->Nickname.IsEmpty()) Button(P,TEXT("name"),FBox2D(FVector2D(R-300,52),FVector2D(R,104)),GX("Özünə ad seç","Choose your name","Kendine ad seç"),[this] {Names(true);},1,22);
	else
	{
		Button(P,TEXT("name"),FBox2D(FVector2D(R-130,56),FVector2D(R,100)),GX("Dəyiş","Change","Değiştir"),[this] {Names(true);},0,18);
		Button(P,TEXT("copy"),FBox2D(FVector2D(R-280,56),FVector2D(R-140,100)),GX("Kopyala","Copy","Kopyala"),[this]
		{
			FPlatformApplicationMisc::ClipboardCopy(*UWWUserSettings::Shown(UWWUserSettings::Get()->Nickname));
			Tell(GX("Adın kopyalandı. Dostuna göndər, səni əlavə etsin","Your name is copied. Send it to a friend, so that they add you","Adın kopyalandı. Arkadaşına gönder, seni eklesin"));
		},0,18);
		const float Long1=GXName(P,UWWUserSettings::Shown(Set->Nickname),R-300,78,30,Text,TEXT("SemiBold"),2,float(P.W*.3));
		GXBadge(P,FVector2D(R-300-Long1-40,78),24,Set->Jacket);
	}
	// How it stands, in one line.
	FString Says=Co.Says();
	FLinearColor Tint=Co.Two()?Green:Co.Role==FGXCoop::ERole::Alone?Smoky:Copper;
	if (!Far.Said.IsEmpty()) {Says=Far.Said;Tint=Red;}
	else if (!Said.IsEmpty()&&FPlatformTime::Seconds()<SaidTill) {Says=Said;Tint=Copper;}
	else if (Says==TEXT("-")) Says=Home.Title?GX("Dostunu seç: dəvət gedir və lobbi açılır","Pick a friend: they are invited and the lobby opens","Arkadaşını seç: davet gider ve lobi açılır"):GX("Dostunu seç: bu dünyaya dəvət gedir","Pick a friend: they are invited into this world","Arkadaşını seç: bu dünyaya davet gider");
	P.Box(Side+2,133,10,10,Tint);
	P.Squeeze(Says,Side+26,138,22,float(P.W-2*Side-26),Tint);
}

// ---- who they are
void FGXLobby::DrawFriends(FGXPaint& P,double X,double Wide)
{
	using namespace GXC;using namespace WWLobbyPage;
	auto& Co=FGXCoop::Get();
	auto& Far=FWWLine::Get();
	auto& Pa=FGXParty::Get();
	const double Low=948,High=Low-Top;
	P.Box(X,Top,Wide,High,Panel);
	const bool bNamed=Far.Up()&&!Far.Name.IsEmpty();
	P.Write(FString::Printf(TEXT("%s  %d"),*GX("Dostların","Your friends","Arkadaşların"),Far.Friends.Num()),X+18,Top+30,24,Copper,TEXT("SemiBold"));
	if (bNamed) Button(P,TEXT("add"),FBox2D(FVector2D(X+Wide-168,Top+10),FVector2D(X+Wide-12,Top+50)),GX("+ Əlavə et","+ Add","+ Ekle"),[this]
	{
		Home.C->OpenBox(GX("Dostunun adı və nömrəsi, məsələn Ali#4821","Your friend's name and number, for example Ali#4821","Arkadaşının adı ve numarası, örneğin Ali#4821"),FString(),[this](const FString& Name)
		{
			auto& Line1=FWWLine::Get();
			const FString Its=UWWUserSettings::Typed(Name);
			if (Its.IsEmpty()) return;
			Line1.Said.Reset();Line1.Tell(TEXT("ask"),TEXT("name"),Its);
			Tell(Fill(GX("{0}: dostluq istəyi göndərildi","{0}: the friend request is sent","{0}: arkadaşlık isteği gönderildi"),UWWUserSettings::Shown(Its)));
		});
	},0,18);

	struct FItem {FString Id,Name,Says,Does,Other;FLinearColor Dot=Smoky;TFunction<void()> Do,Else;};
	TArray<FItem> All;
	for (const FString& Who:Far.Asks) // whoever waits for an answer stands on top
	{
		auto& I=All.AddDefaulted_GetRef();
		I.Id=TEXT("ask")+Who;I.Name=UWWUserSettings::Shown(Who);I.Says=GX("dost olmaq istəyir","wants to be friends","arkadaş olmak istiyor");I.Dot=Copper;
		I.Does=GX("Qəbul et","Accept","Kabul et");I.Do=[Who] {FWWLine::Get().Tell(TEXT("yes"),TEXT("name"),Who);};
		I.Other=GX("Yox","No","Hayır");I.Else=[Who] {FWWLine::Get().Tell(TEXT("no"),TEXT("name"),Who);};
	}
	if (Co.Role==FGXCoop::ERole::Alone) for (int32 N=0;N<FWWNear::Get().Games.Num()&&N<4;N++)
	{
		const auto& G=FWWNear::Get().Games[N];
		const FString Where=G.Where;
		auto& I=All.AddDefaulted_GetRef();
		I.Id=TEXT("near")+Where;I.Name=UWWUserSettings::Shown(G.Name);I.Says=GX("yanındadır, eyni evdə","is near, in the same house","yanında, aynı evde");I.Dot=Green;
		I.Does=GX("Gir","Enter","Gir");I.Do=[this,Where] {Enter(Where);};
	}
	for (const auto& F:Far.Friends)
	{
		const FString Who=F.Name;
		auto& I=All.AddDefaulted_GetRef();
		I.Id=TEXT("friend")+Who;I.Name=UWWUserSettings::Shown(Who);
		const bool bHere=With(Who);
		const double Left=Pa.InvitedFor(Who);
		const bool bGo=Goes(F);
		I.Dot=F.bOn?Green:Hex(0x51606A);
		I.Says=Stands(F,bHere,Left);
		if (bHere) {I.Dot=Copper;}
		else if (F.bOn&&!Co.Guest())
		{
			I.Does=bGo?GX("Gir","Enter","Gir"):Left>0?FString():GX("Dəvət et","Invite","Davet et");
			I.Do=[this,Who,bGo] {Bring(Who,bGo);};
		}
		else I.Do=[this,Shown=I.Name,bOn=F.bOn] {Tell(bOn?GX("Dəvəti lobbinin hostu göndərir","The host of the lobby sends invitations","Daveti lobinin hostu gönderir"):Fill(GX("{0} indi oyunda deyil","{0} is not in the game now","{0} şu an oyunda değil"),Shown));};
		const FString Id=I.Id;
		I.Other=Sure(Id)?GX("Silim?","Sure?","Sileyim mi?"):TEXT("×");
		I.Else=[this,Who,Id] {if (Asks(Id)) FWWLine::Get().Tell(TEXT("end"),TEXT("name"),Who);else Tell(Fill(GX("{0} siyahıdan silinsin? Bir də bas","Remove {0} from the list? Press again","{0} listeden silinsin mi? Bir daha bas"),UWWUserSettings::Shown(Who)));};
	}

	// As many as there is room for; the chosen one is always among them.
	const int32 Rows=FMath::FloorToInt32((High-60-78)/Row);
	const int32 Now=All.IndexOfByPredicate([&](const FItem& I){return I.Id==Spots.At||I.Id+TEXT("/2")==Spots.At;});
	if (Now>=0) From=FMath::Clamp(From,Now-Rows+1,Now);
	From=FMath::Clamp(From,0,FMath::Max(0,All.Num()-Rows));
	for (int32 N=0;N<All.Num();N++)
	{
		auto& I=All[N];
		const double Y=Top+60+(N-From)*Row;
		const FBox2D B(FVector2D(X+4,Y),FVector2D(X+Wide-4,Y+Row-2));
		const bool bAway=N<From||N>=From+Rows;
		const double Wide2=I.Else?I.Other.Len()>1?82:40:0;
		const FBox2D End1(FVector2D(B.Max.X-Wide2-4,Y+7),FVector2D(B.Max.X-4,Y+Row-9));
		const bool On=Spots.Add(I.Id,FBox2D(B.Min,FVector2D(I.Else?End1.Min.X-6:B.Max.X,B.Max.Y)),I.Do,bAway);
		if (bAway) continue;
		if (On) {P.Across(B.Min.X,B.Max.X,B.Min.Y,B.Max.Y,Hex(0xF28A3C,.26f),Hex(0xF28A3C,.04f));P.Box(B.Min.X,B.Min.Y,4,B.GetSize().Y,Copper);}
		P.Box(B.Min.X,B.Max.Y,B.GetSize().X,1,Dim);
		P.Pen.Disc(FVector2D(B.Min.X+22,Y+Row/2),6,I.Dot);P.Pen.Flush();
		double End2=(I.Else?End1.Min.X:B.Max.X)-12;
		if (!I.Does.IsEmpty()) End2-=P.Squeeze(I.Does,End2,Y+Row/2,18,float(Wide*.24),On?FLinearColor::White:Copper,TEXT("SemiBold"),2)+12;
		GXName(P,I.Name,B.Min.X+42,Y+17,21,On?FLinearColor::White:Text,nullptr,0,float(End2-B.Min.X-42));
		P.Squeeze(I.Says,B.Min.X+42,Y+38,16,float(End2-B.Min.X-42),I.Dot==Green?Green:Smoky);
		if (I.Else)
		{
			const bool bOver=Spots.Add(I.Id+TEXT("/2"),End1,I.Else);
			if (bOver) P.Box(End1,Copper);
			P.Squeeze(I.Other,End1.GetCenter().X,End1.GetCenter().Y,I.Other.Len()>1?17:22,float(Wide2-8),bOver?OnEmber:Smoky,nullptr,1);
		}
	}
	const double End=Top+60+Rows*Row;
	if (From>0) Button(P,TEXT("up"),FBox2D(FVector2D(X+Wide-250,Top+14),FVector2D(X+Wide-178,Top+46)),FString::Printf(TEXT("↑ %d"),From),[this] {From=FMath::Max(0,From-5);},0,17);
	if (const int32 More=All.Num()-Rows-From;More>0) Button(P,TEXT("down"),FBox2D(FVector2D(X+Wide-92,End+2),FVector2D(X+Wide-12,End+30)),FString::Printf(TEXT("↓ %d"),More),[this] {From+=5;},0,17);
	if (All.IsEmpty()||!bNamed)
	{
		const FString Line1=UWWUserSettings::Get()->Nickname.IsEmpty()?GX("Dost əlavə etmək üçün əvvəl özünə ad seç. Yuxarıda, sağda.","Choose your own name first, then you can add friends. Above, on the right.","Arkadaş eklemek için önce kendine ad seç. Yukarıda, sağda.")
			:!Far.Up()?GX("Serverə qoşulur... Eyni evdəki dost onsuz da burada görünür.","Reaching the server... A friend in the same house shows up here without it.","Sunucuya bağlanıyor... Aynı evdeki arkadaş onsuz da burada görünür.")
			:Far.Name.IsEmpty()?GX("Adın hələ yazılmayıb. Yuxarıda dəyiş.","Your name is not registered yet. Change it above.","Adın henüz kaydedilmedi. Yukarıdan değiştir."):GX("Hələ dostun yoxdur. Adını kopyala və dostuna göndər, ya da onun adını buraya əlavə et.","No friends yet. Copy your name and send it to a friend, or add theirs here.","Henüz arkadaşın yok. Adını kopyala ve arkadaşına gönder, ya da onun adını buraya ekle.");
		double Y=Top+92+FMath::Min(All.Num(),Rows)*Row;
		if (Y<End-60) for (const FString& One:P.Lines(Line1,19,float(Wide-44))) {P.Write(One,X+22,Y,19,Smoky);Y+=27;}
	}
	// In the corner: a code, for a friend who is not in the list.
	const double Y=Low-46;
	P.Box(X,Y-8,Wide,1,Dim);
	Button(P,TEXT("join"),FBox2D(FVector2D(X+12,Y),FVector2D(X+Wide/2-6,Y+36)),GX("Kodla gir","Enter a code","Kodla gir"),Co.Guest()?TFunction<void()>():[this]
	{
		Home.C->OpenBox(GX("Dostunun kodu və ya adı","Your friend's code or name","Arkadaşının kodu ya da adı"),UWWUserSettings::Shown(UWWUserSettings::Get()->LastCall),[this](const FString& Where)
		{
			const FString Its=UWWUserSettings::Typed(Where);
			if (Its.IsEmpty()) return;
			auto* Set=UWWUserSettings::Get();Set->LastCall=Its;Set->SaveSettings();
			Enter(Its);
		});
	},0,17);
	const FBox2D Code(FVector2D(X+Wide/2+6,Y),FVector2D(X+Wide-12,Y+36));
	if (Co.Open()&&!Far.Code.IsEmpty()) Button(P,TEXT("code"),Code,GX("Kod: ","Code: ","Kod: ")+Far.Code,[this]
	{
		FPlatformApplicationMisc::ClipboardCopy(*FWWLine::Get().Code);Tell(GX("Kod kopyalandı. Dostuna göndər","The code is copied. Send it to your friend","Kod kopyalandı. Arkadaşına gönder"));
	},0,17);
	else if (!Co.Guest()) Button(P,TEXT("code"),Code,Co.Open()?FString(TEXT("...")):GX("Kod al","Get a code","Kod al"),Co.Open()?TFunction<void()>():[this] {FGXCoop::Get().Switch();Tell(FGXCoop::Get().Open()?GX("Lobbi açıldı. Kodu dostuna göndər","The lobby is open. Send the code to your friend","Lobi açıldı. Kodu arkadaşına gönder"):FGXCoop::Get().Says());},0,17);
}

// ---- who is here
void FGXLobby::Plus()
{
	using namespace GXC;using namespace WWLobbyPage;
	const auto& Far=FWWLine::Get();
	const auto& Pa=FGXParty::Get();
	const FWWLine::FFriend* Only=nullptr;
	int32 Many=0;
	for (const auto& F:Far.Friends) if (F.bOn&&Pa.InvitedFor(F.Name)<=0&&!Pa.Mates.ContainsByPredicate([&](const FGXParty::FMate& X){return X.Name==F.Name;})) {if (!Many++) Only=&F;}
	if (!Only) {Tell(GX("Oyunda olan başqa dost yoxdur. Kodu göndər, o da bununla girə bilər","No other friend is in the game. Send the code, it lets anybody in","Oyunda başka arkadaş yok. Kodu gönder, onunla da girilebilir"));return;}
	if (Many>1) {Spots.At=TEXT("friend")+Only->Name;Tell(GX("Soldan dostunu seç","Pick a friend on the left","Soldan arkadaşını seç"));return;}
	FGXParty::Get().Invite(FString(Only->Name));
	Tell(Fill(GX("{0} dəvət olundu","{0} is invited","{0} davet edildi"),UWWUserSettings::Shown(Only->Name)));
}
void FGXLobby::DrawSlots(FGXPaint& P,double X,double Wide)
{
	using namespace GXC;using namespace WWLobbyPage;
	using namespace WWParty;
	auto& Co=FGXCoop::Get();
	auto& Pa=FGXParty::Get();
	const auto* Set=UWWUserSettings::Get();
	std::vector<FWho> Who=Pa.Is.Who;
	if (Who.empty()) {FWho Me;Me.Name=std::string(TCHAR_TO_UTF8(*Set->Nick()));Me.Coat=FMath::Clamp(Set->Jacket,0,5);Who.push_back(Me);}
	const bool bPairs=Pa.Is.Play==Pairs,bGuest=Co.Guest();
	const int32 Cards=bPairs?4:FMath::Clamp(int32(Who.size()),2,int32(Most));
	const double Gap=18,Y=Top+34,High=262;
	const double Each=FMath::Min(320.,(Wide-Gap*(FMath::Max(Cards,3)-1))/FMath::Max(Cards,3));
	P.Write(Home.Title?GX("Lobbi","Lobby","Lobi"):GX("Bu dünyada","In this world","Bu dünyada"),X,Top+10,24,Copper,TEXT("SemiBold"));
	TArray<FString> Asked;Pa.Asked.GetKeys(Asked);
	const FString Speaks=Co.Two()?FWWTalk::Get().Heard()?Co.Friend:FString():Pa.Speaker();
	static constexpr int32 Order[4]={0,2,1,3}; // partners stand beside each other
	bool bMe=false;
	for (const int S:Pa.Is.Seat) bMe|=S==0;
	for (int32 N=0;N<Cards;N++)
	{
		const int32 Seat=Order[N];
		const double X0=X+N*(Each+Gap)+(bPairs&&N>1?10:0),Mid=X0+Each/2;
		const FBox2D B(FVector2D(X0,Y),FVector2D(X0+Each,Y+High));
		const FWho* W=nullptr;
		if (!bPairs) W=N<int32(Who.size())?&Who[size_t(N)]:nullptr;
		else for (const auto& One:Who) if (One.Peer==Pa.Is.Seat[Seat]||(!bMe&&!Seat&&!One.Peer)) W=&One;
		P.Box(B,Panel);
		if (bPairs) P.Box(X0,Y,Each,4,N<2?Copper:Hex(0x5AA9D6));
		if (bPairs&&!(N&1)) P.Squeeze(N?GX("2-ci komanda","Team 2","2. takım"):GX("1-ci komanda","Team 1","1. takım"),X0+12,Y+20,16,float(Each-24),N?Hex(0x5AA9D6):Copper);
		if (W)
		{
			const FString Its=FGXParty::NameOf(W->Name);
			const FVector2D Face(Mid,Y+88);
			if (Its==Speaks) P.Pen.Ring(Face,54,4,Green);
			GXBadge(P,Face,46,W->Coat,W->At==Ready?1:.7f);
			if (!W->Peer) // the host's crown
			{
				const FVector2D O(Mid,Y+36);
				const FLinearColor Gold=Hex(0xF0C04A);
				for (int32 I=-1;I<2;I++) P.Pen.Tri(O+FVector2D(I*11-7,0),O+FVector2D(I*11,I?-12:-16),O+FVector2D(I*11+7,0),Gold,Gold,Gold);
				P.Pen.Quad(O+FVector2D(-18,0),O+FVector2D(18,0),O+FVector2D(16,6),O+FVector2D(-16,6),Gold,Gold);P.Pen.Flush();
			}
			GXName(P,Its,Mid,Y+156,23,Text,TEXT("SemiBold"),1,float(Each-20));
			const bool bYou=W->Peer==Pa.Is.You;
			if (W->At==Loading&&!Co.Two())
			{
				P.Write(FString::Printf(TEXT("%s %d%%"),*GX("yüklənir","loading","yükleniyor"),W->Load),Mid,Y+184,17,Copper,nullptr,1);
				P.Box(X0+24,Y+198,Each-48,4,Dim);P.Box(X0+24,Y+198,(Each-48)*W->Load/100,4,Copper);
			}
			else P.Squeeze(bYou&&!W->Peer?GX("sən, host","you, the host","sen, host"):bYou?GX("sən, hazır","you, ready","sen, hazır"):!W->Peer?GX("host","host","host"):W->At==Busy?GX("hazır, öz dünyasında gözləyir","ready, waits in their world","hazır, kendi dünyasında bekliyor"):GX("hazır","ready","hazır"),Mid,Y+184,17,float(Each-20),Green,nullptr,1);
			if (!bGuest&&W->Peer>0)
			{
				const int32 Peer=W->Peer;
				const FString Id=FString::Printf(TEXT("out%d"),Peer);
				Button(P,Id,FBox2D(FVector2D(bPairs?Mid+4:X0+14,Y+High-46),FVector2D(X0+Each-14,Y+High-12)),Sure(Id)?GX("Əminsən?","Sure?","Emin misin?"):GX("Çıxar","Send away","Çıkar"),[this,Id,Peer] {if (Asks(Id)) FGXParty::Get().Send(Peer);},0,17);
			}
		}
		else
		{
			const FString Called=Asked.Num()?Asked.Pop():FString();
			const FVector2D Face(Mid,Y+88);
			if (!Called.IsEmpty())
			{
				const double Turn=FPlatformTime::Seconds()*2.2;
				P.Pen.Arc(Face,42,46,Turn,Turn+4.2,Copper);P.Pen.Flush();
				GXName(P,UWWUserSettings::Shown(Called),Mid,Y+156,22,Smoky,TEXT("SemiBold"),1,float(Each-20));
				P.Write(GX("dəvət gözləyir ","invited ","davet bekliyor ")+Clock(Pa.InvitedFor(Called)),Mid,Y+184,17,Copper,nullptr,1);
			}
			else
			{
				const bool bCan=!bGuest&&(!bPairs||FWWLine::Get().bMany||Who.size()<2);
				const bool On=bCan&&Spots.Add(FString::Printf(TEXT("plus%d"),N),FBox2D(B.Min,FVector2D(B.Max.X,B.Max.Y-(bPairs?50:0))),[this] {Plus();});
				if (On) P.Rim(B,2,Copper);
				P.Pen.Ring(Face,46,2,On?Copper:Smoky);
				if (bCan) {const FLinearColor V=On?FLinearColor::White:Text;P.Pen.Line(Face-FVector2D(18,0),Face+FVector2D(18,0),4,V,V);P.Pen.Line(Face-FVector2D(0,18),Face+FVector2D(0,18),4,V,V);}
				P.Pen.Flush();
				if (!bCan) P.Write(bPairs?TEXT("R"):TEXT("?"),Face.X,Face.Y,34,Smoky,TEXT("SemiBold"),1);
				P.Squeeze(bPairs?GX("Robot","Robot","Robot"):GX("Boş yer","Free place","Boş yer"),Mid,Y+156,21,float(Each-20),Smoky,nullptr,1);
				P.Squeeze(bCan?GX("Dost dəvət et","Invite a friend","Arkadaş davet et"):bPairs&&!bGuest?GX("dostla: tezliklə","a friend: soon","arkadaşla: yakında"):FString(),Mid,Y+184,17,float(Each-20),On?Copper:Smoky,nullptr,1);
			}
		}
		if (bPairs&&!bGuest&&Pa.Host()) // who plays with whom
			Button(P,FString::Printf(TEXT("swap%d"),Seat),FBox2D(FVector2D(X0+14,Y+High-46),FVector2D(W&&W->Peer>0?Mid-4:X0+Each-14,Y+High-12)),Swaps==Seat?GX("Kiminlə?","With whom?","Kiminle?"):Swaps>=0?GX("Bununla","With this one","Bununla"):GX("Yer dəyiş","Change seat","Yer değiştir"),[this,Seat]
			{
				if (Swaps<0) Swaps=Seat;
				else {if (Swaps!=Seat) FGXParty::Get().Change(Swaps,Seat);Swaps=-1;}
			},Swaps==Seat?2:0,17);
	}
	if (!bPairs&&int32(Who.size())>2) P.Squeeze(GX("Bu, iki nəfərlikdir: yalnız birinci dost oynayacaq. Dördünüz üçün Domino 2-yə 2 seç","This is for two: only the first friend will play. For all of you pick Dominoes 2 against 2","Bu iki kişilik: yalnız ilk arkadaş oynayacak. Hepiniz için Domino 2'ye 2 seç"),X+Wide,Top+10,17,float(Wide*.75),Copper,nullptr,2);
}

// ---- what will be played
TArray<int32> FGXLobby::Worlds() const
{
	using namespace GXC;using namespace WWLobbyPage;
	TArray<int32> Out;
	for (int32 I=0;I<Home.Kept.Num();I++) if (Home.Kept[I].bWhole) Out.Add(I+1);
	const auto& Pa=FGXParty::Get();
	auto Worth=[&](int32 N) // the world of who is here comes first, then those with any friend, then his own; among equals the latest
	{
		const auto& K=Home.Kept[N-1];
		double V=double(K.When.ToUnixTimestamp())/1e11;
		if (K.Mates.Num()) V+=1;
		if (K.Mates.ContainsByPredicate([&](const FGXKeptMate& X){return Pa.Mates.ContainsByPredicate([&](const FGXParty::FMate& Y){return Y.Name==X.Name;});})) V+=1;
		return V;
	};
	Out.Sort([&](int32 A,int32 B){return Worth(A)>Worth(B);});
	return Out;
}
FString FGXLobby::World(int32 N,bool bShort) const
{
	using namespace GXC;using namespace WWLobbyPage;
	const auto& K=Home.Kept[N-1];
	const FString Day=FString::FromInt(FMath::FloorToInt32((K.Time/180+8)/24)+1);
	const FGXKeptMate* Mate=nullptr;
	for (const auto& X:K.Mates) if (!Mate||X.Seen>Mate->Seen) Mate=&X;
	// K.When is the file's time, by the world's clock like Seen.
	const FTimespan Here=FDateTime::Now()-FDateTime::UtcNow();
	const FDateTime Then=Mate&&Mate->Seen>0?FDateTime::FromUnixTimestamp(Mate->Seen):K.When;
	const int32 Ago=FMath::Max(0,int32((FDateTime::Now().GetDate()-(Then+Here).GetDate()).GetDays()));
	const FString When=Ago<1?GX("bu gün","today","bugün"):Ago<2?GX("dünən","yesterday","dün"):Fill(GX("{0} gün əvvəl","{0} days ago","{0} gün önce"),FString::FromInt(Ago));
	if (!Mate) return Fill(bShort?GX("gün {0}","day {0}","gün {0}"):GX("Tək oynadığın dünya, gün {0}, {1}","A world of your own, day {0}, {1}","Tek oynadığın dünya, gün {0}, {1}"),Day,When);
	FString Name=UWWUserSettings::Shown(Mate->Name);
	if (K.Mates.Num()>1) Name+=FString::Printf(TEXT(" +%d"),K.Mates.Num()-1);
	return Fill(bShort?GX("{0}, gün {1}","{0}, day {1}","{0}, gün {1}"):GX("{0} ilə dünya, gün {1}, {2}","World with {0}, day {1}, {2}","{0} ile dünya, gün {1}, {2}"),Name,Day,When);
}
void FGXLobby::DrawPlays(FGXPaint& P,double X,double Wide)
{
	using namespace GXC;using namespace WWLobbyPage;
	using namespace WWParty;
	auto& Pa=FGXParty::Get();
	const bool bGuest=FGXCoop::Get().Guest(),bWorld=!Home.Title||(bGuest&&Pa.Is.bInWorld);
	const auto All=Worlds();
	if (!bGuest&&Pa.Is.Play==Again&&!All.Contains(Pa.Slot)) {if (All.Num()) Pa.Slot=All[0];else Pa.Is.Play=WWParty::World;}
	const double Y=Top+318,High=92,Gap=16;
	const int32 Many=bWorld?3:4;
	const double Each=(Wide-Gap*(Many-1))/Many;
	int32 At=0;
	auto Card=[&](int32 Which,const FString& Says,const FString& Note,bool bCan)
	{
		const FBox2D B(FVector2D(X+At*(Each+Gap),Y),FVector2D(X+At*(Each+Gap)+Each,Y+High));At++;
		const bool bIs=Pa.Is.Play==Which;
		const bool On=!bGuest&&bCan&&Spots.Add(FString::Printf(TEXT("play%d"),Which),B,[this,Which] {FGXParty::Get().Is.Play=Which;bPicked=true;FromWorld=0;Swaps=-1;});
		P.Box(B,bIs?Hex(0xF28A3C,.26f):Panel);
		if (bIs||On) P.Rim(B,On?3:2,Copper);
		const FLinearColor Tint=!bCan?Smoky*FLinearColor(1,1,1,.6f):bIs||On?FLinearColor::White:Text;
		P.Squeeze(Says,B.Min.X+16,Y+34,26,float(Each-28),Tint,TEXT("SemiBold"));
		P.Squeeze(Note,B.Min.X+16,Y+66,17,float(Each-28),bIs?Text:Smoky);
	};
	if (bWorld) Card(WWParty::World,GX("Bu dünya","This world","Bu dünya"),GX("birlikdə qur və kəşf et","build and explore together","birlikte kur ve keşfet"),true);
	else
	{
		Card(WWParty::World,GX("Yeni dünya","New world","Yeni dünya"),GX("2 nəfər, sıfırdan","for two, from the start","2 kişi, sıfırdan"),true);
		Card(Again,GX("Davam et","Continue","Devam et"),bGuest?Pa.Is.Play==Again&&Pa.Is.Day>0?Fill(GX("gün {0}","day {0}","gün {0}"),FString::FromInt(Pa.Is.Day)):GX("saxlanmış dünya","a saved world","kayıtlı dünya"):All.IsEmpty()?GX("saxlanmış dünya yoxdur","there is no saved world","kayıtlı dünya yok"):World(Pa.Is.Play==Again?Pa.Slot:All[0],true),!All.IsEmpty());
	}
	Card(Duo,GX("Domino 1-ə 1","Dominoes 1 against 1","Domino 1'e 1"),GX("sən dosta qarşı","you against your friend","sen arkadaşına karşı"),true);
	Card(Pairs,GX("Domino 2-yə 2","Dominoes 2 against 2","Domino 2'ye 2"),bWorld?GX("ikiniz robotlara qarşı","the two of you against robots","ikiniz robotlara karşı"):GX("komanda ilə, boş yerdə robot","in teams, robots fill in","takımla, boş yerde robot"),true);
}
void FGXLobby::DrawChoice(FGXPaint& P,double X,double Wide)
{
	using namespace GXC;using namespace WWLobbyPage;
	using namespace WWParty;
	auto& Co=FGXCoop::Get();
	auto& Pa=FGXParty::Get();
	auto& Far=FWWLine::Get();
	const bool bGuest=Co.Guest(),bWorld=!Home.Title||(bGuest&&Pa.Is.bInWorld);
	const double Y=Top+432,Low=Top+652; // up to where the button begins
	const int32 Play=Pa.Is.Play;
	auto Lines1=[&](const FString& Text1,double At) {for (const FString& One:P.Lines(Text1,19,float(Wide-10))) {P.Write(One,X,At,19,Smoky);At+=27;}return At;};
	if (Play==Duo||Play==Pairs)
	{
		auto Pick=[&](const TCHAR* Id,double At,const FString& Says,std::initializer_list<FString> Words,int32 Is,TFunction<void(int32)> Set)
		{
			P.Squeeze(Says,X,At+22,20,150,Text);
			double X0=X+164;
			const double Each=FMath::Min(190.,(Wide-164-20)/3);
			int32 N=0;
			for (const FString& One:Words) {Button(P,FString::Printf(TEXT("%s%d"),Id,N),FBox2D(FVector2D(X0,At),FVector2D(X0+Each,At+44)),One,bGuest?TFunction<void()>():[Set,N] {Set(N);},N==Is?2:0,19);X0+=Each+10;N++;}
		};
		Pick(TEXT("kind"),Y,GX("Oyun","Game","Oyun"),{TEXT("101"),TEXT("Telefon 365")},Pa.Is.Kind,[](int32 N) {FGXParty::Get().Is.Kind=N;});
		if (Play==Pairs) Pick(TEXT("level"),Y+56,GX("Robotlar","Robots","Robotlar"),{GX("zəif","weak","zayıf"),GX("orta","medium","orta"),GX("güclü","strong","güçlü")},Pa.Is.Level,[](int32 N) {FGXParty::Get().Is.Level=N;});
		double At=Y+(Play==Pairs?132:76);
		At=Lines1(Pa.Is.Kind?GX("Telefon: ucların cəmi 5-ə bölünəndə xal gəlir. 365 xal yığan udur.","Telefon: you score when the ends add up to a multiple of five. The first to 365 wins.","Telefon: uçların toplamı 5'e bölününce puan gelir. 365 puan toplayan kazanır."):GX("101: daşlarını bitir, rəqibin əlində qalan xallar sənin olur. 101 xal yığan udur.","101: get rid of your tiles, what the others still hold is yours. The first to 101 wins.","101: taşlarını bitir, rakibin elinde kalan puanlar senin olur. 101 puan toplayan kazanır."),At);
		if (Play==Pairs&&!bWorld) Lines1(Far.bMany?GX("Üzbəüz oturanlar bir komandadır.","Those who sit opposite each other are a team.","Karşı karşıya oturanlar bir takımdır."):GX("Üç və dörd dostla 2-yə 2: tezliklə. İndi ikiniz robotlara qarşı oynaya bilərsiniz.","2 against 2 with three or four friends: soon. The two of you can already play against robots.","Üç ve dört arkadaşla 2'ye 2: yakında. Şimdi ikiniz robotlara karşı oynayabilirsiniz."),At);
	}
	else if (Play==Again&&!bGuest)
	{
		// The worlds: those with friends first. One press takes the friend and all into it.
		const auto All=Worlds();
		constexpr double Step=44;
		const int32 Rows=FMath::Max(2,FMath::FloorToInt32((Low-Y-4)/Step));
		const int32 Now=All.IndexOfByPredicate([&](int32 N){return Spots.At==FString::Printf(TEXT("world%d"),N);});
		if (Now>=0) FromWorld=FMath::Clamp(FromWorld,Now-Rows+1,Now);
		FromWorld=FMath::Clamp(FromWorld,0,FMath::Max(0,All.Num()-Rows));
		for (int32 I=0;I<All.Num();I++)
		{
			const int32 N=All[I];
			const double At=Y+(I-FromWorld)*Step;
			const FBox2D B(FVector2D(X,At),FVector2D(X+Wide-(All.Num()>Rows?64:0),At+Step-4));
			const bool bAway=I<FromWorld||I>=FromWorld+Rows,bIs=Pa.Slot==N;
			const bool On=Spots.Add(FString::Printf(TEXT("world%d"),N),B,[this,N] {FGXParty::Get().Slot=N;bPicked=true;},bAway);
			if (bAway) continue;
			P.Box(B,bIs?Hex(0xF28A3C,.26f):Panel);
			if (On||bIs) P.Rim(B,On?2:1,Copper);
			const auto& K=Home.Kept[N-1];
			float Together=0;
			for (const auto& M:K.Mates) Together+=M.Together;
			P.Squeeze(World(N,false),X+16,At+20,20,float(B.GetSize().X*.64),bIs||On?FLinearColor::White:Text);
			P.Squeeze(FString::Printf(TEXT("Slot %d, "),N)+(Together>60?Fill(GX("birlikdə {0}","together for {0}","birlikte {0}"),Home.Played(Together)):Home.Played(K.Played)),B.Max.X-14,At+20,17,float(B.GetSize().X*.32),Smoky,nullptr,2);
		}
		if (FromWorld>0) Button(P,TEXT("wup"),FBox2D(FVector2D(X+Wide-56,Y),FVector2D(X+Wide,Y+40)),FString::Printf(TEXT("↑ %d"),FromWorld),[this] {FromWorld-=2;Spots.At=TEXT("wup");},0,17);
		if (const int32 More=All.Num()-Rows-FromWorld;More>0) Button(P,TEXT("wdown"),FBox2D(FVector2D(X+Wide-56,Y+(Rows-1)*Step),FVector2D(X+Wide,Y+Rows*Step-4)),FString::Printf(TEXT("↓ %d"),More),[this] {FromWorld+=2;Spots.At=TEXT("wdown");},0,17);
	}
	else if (!bWorld) Lines1(Play==Again?GX("Host birgə oynadığınız dünyanı açır. Çantan və yerin orada saxlanıb.","The host opens a world you have played together. Your pack and your place are kept there.","Host birlikte oynadığınız dünyayı açıyor. Çantan ve yerin orada saklı."):GX("Yeni adada birlikdə başlayırsınız. Dünya hostun kompüterində saxlanır, dostunun çantası da onunla birgə. Host onu tək də davam etdirə bilər.","You start together on a new island. The world is kept on the host's PC, the friend's pack with it. The host can go on with it alone as well.","Yeni adada birlikte başlıyorsunuz. Dünya hostun bilgisayarında saklanır, arkadaşının çantası da onunla. Host tek başına da devam edebilir."),Y+14);
	else if (Co.Two())
	{
		Button(P,TEXT("break"),FBox2D(FVector2D(X,Y),FVector2D(X+FMath::Min(420.,Wide*.48),Y+52)),Co.bBreak?GX("Fasiləni bitir","End the break","Molayı bitir"):GX("Fasilə: dünya ikiniz üçün dayanır","Break: the world stops for both","Mola: dünya ikiniz için durur"),[] {auto& It=FGXCoop::Get();It.Break(!It.bBreak);},Co.bBreak?2:0,19);
		Button(P,TEXT("line"),FBox2D(FVector2D(X+FMath::Min(420.,Wide*.48)+16,Y),FVector2D(X+2*FMath::Min(420.,Wide*.48),Y+52)),GX("Dosta yaz","Write to your friend","Arkadaşa yaz"),[] {FGXCoop::Get().Write();},0,19);
		Lines1(GX("Dünya hostun kompüterində saxlanır, hər ikinizin çantası da orada.","The world is kept on the host's PC, with the packs of you both.","Dünya hostun bilgisayarında saklanır, ikinizin çantası da orada."),Y+86);
	}
	else Lines1(GX("Dostun dəvəti qəbul edən kimi bu dünyaya gəlir. Siyahıdakı dost qapını döymür, kodla gələn isə səndən icazə istəyir.","A friend comes into this world as soon as they accept. Friends from the list do not knock; whoever comes with the code asks you first.","Arkadaşın daveti kabul edince bu dünyaya gelir. Listedeki arkadaş kapıyı çalmaz, kodla gelen senden izin ister."),Y+14);
}
void FGXLobby::DrawFoot(FGXPaint& P,double X,double Wide)
{
	using namespace GXC;using namespace WWLobbyPage;
	using namespace WWParty;
	auto& Co=FGXCoop::Get();
	auto& Pa=FGXParty::Get();
	auto* Set=UWWUserSettings::Get();
	const bool bGuest=Co.Guest();
	const int32 Play=Pa.Is.Play;
	const double Y=Top+660,R=X+Wide;
	const FBox2D Main(FVector2D(R-FMath::Min(340.,Wide*.42),Y),FVector2D(R,Y+66)),Out(FVector2D(X,Y+8),FVector2D(X+FMath::Min(260.,Wide*.3),Y+58));
	// ---- out of it
	if (Co.Role!=FGXCoop::ERole::Alone)
		Button(P,TEXT("leave"),Out,Sure(TEXT("leave"))?GX("Əminsən?","Sure?","Emin misin?"):bGuest?Co.Two()?GX("Dünyadan çıx","Leave the world","Dünyadan çık"):Pa.Guest()?GX("Lobbidən çıx","Leave the lobby","Lobiden çık"):GX("Dayandır","Stop","Durdur"):Home.Title?GX("Lobbini bağla","Close the lobby","Lobiyi kapat"):GX("Dostlara bağla","Close to friends","Arkadaşlara kapat"),[this]
		{
			if ((!FGXCoop::Get().Two()&&FGXParty::Get().Mates.IsEmpty())||Asks(TEXT("leave"))) FGXCoop::Get().Leave();
		},0,19);
	// ---- and go
	const bool bMate=Pa.Mates.ContainsByPredicate([](const FGXParty::FMate& X1){return X1.bIn;});
	FString Says,Why;
	TFunction<void()> Do;
	if (Pa.Laid()&&(!Pa.bShown||!Pa.bSeen)) {Says=GX("Masaya qayıt","Back to the table","Masaya dön");Do=[] {FGXParty::Get().Sit();};}
	else if (Co.Two()&&(Play==Duo||Play==Pairs))
	{
		Says=GX("Dostunu masaya çağır","Ask your friend to play","Arkadaşını masaya çağır");
		if (Pa.MyDareAt>0) Why=Fill(GX("{0} cavab verir...","{0} is answering...","{0} cevap veriyor..."),Co.Friend);
		else Do=[] {auto& Its=FGXParty::Get();Its.Dare(Its.Is.Kind,Its.Is.Play==Duo?2:4,Its.Is.Level);};
	}
	else if (bGuest) Why=Co.Two()?FString():Pa.Is.bStarts?GX("Oyun açılır...","The game is being opened...","Oyun açılıyor..."):Pa.Guest()?GX("Oyunu host başladır","The host starts the game","Oyunu host başlatır"):FString();
	else if (!Home.Title)
	{
		if (Co.Role==FGXCoop::ERole::Alone) {Says=GX("Dostlara aç","Open to friends","Arkadaşlara aç");Do=[] {FGXCoop::Get().Switch();};}
	}
	else if (Pa.Goes()||Co.bStarting) Why=GX("Oyun açılır...","The game is being opened...","Oyun açılıyor...");
	else
	{
		Says=GX("Başla","Start","Başla");
		if ((Play==Duo||Play==Pairs)&&!bMate) Why=GX("Əvvəl dost dəvət et","Invite a friend first","Önce arkadaş davet et");
		else
		{
			Do=[] {FGXParty::Get().Start();};
			if (!bMate) Why=GX("Dostun sonra da qoşula bilər","Your friend can also join later","Arkadaşın sonra da katılabilir");
		}
	}
	if (!Says.IsEmpty()) Button(P,TEXT("start"),Main,Says,MoveTemp(Do),1,Says.Len()<8?32:24);
	if (!Why.IsEmpty()) P.Squeeze(Why,Says.IsEmpty()?R:Main.Min.X-20,Y+33,20,float((Says.IsEmpty()?R:Main.Min.X-20)-Out.Max.X-24),Copper,nullptr,2);
	// ---- the voice, small
	const double V=Y+84;
	const int32 Mode=FMath::Clamp(Set->TalkMode,0,2);
	const auto& Ear=FWWTalk::Get();
	const double Half=(Wide-16)/2;
	Button(P,TEXT("talk"),FBox2D(FVector2D(X,V),FVector2D(X+Half,V+34)),GX("Səs: ","Voice: ","Ses: ")+(Mode==0?FString::Printf(TEXT("%s "),*WWKeySays("Talk"))+GX("basılı olanda","while held","basılıyken"):Mode==1?GX("mikrofon həmişə açıq","microphone always open","mikrofon hep açık"):GX("Bağlı","Off","Kapalı")),[]
	{
		auto* Now=UWWUserSettings::Get();Now->TalkMode=(FMath::Clamp(Now->TalkMode,0,2)+1)%3;Now->SaveSettings();
	},0,16);
	Button(P,TEXT("try"),FBox2D(FVector2D(X+Half+16,V),FVector2D(R,V+34)),!Ear.bTest?GX("Mikrofonu yoxla","Try the microphone","Mikrofonu dene"):Ear.bDeaf?GX("Mikrofon tapılmadı","No microphone found","Mikrofon bulunamadı"):Ear.Speaks()?GX("Səni eşidirəm","I hear you","Seni duyuyorum"):GX("Danış, özünü eşidəcəksən","Speak, you will hear yourself","Konuş, kendini duyacaksın"),[] {auto& Its=FWWTalk::Get();Its.bTest=!Its.bTest;},Ear.bTest?2:0,16);
}

// ---- the box over everything
bool FGXLobby::Notice(FNotice& Out)
{
	using namespace GXC;using namespace WWLobbyPage;
	auto& Co=FGXCoop::Get();
	auto& Pa=FGXParty::Get();
	auto& Far=FWWLine::Get();
	const double Now=FPlatformTime::Seconds();
	Out=FNotice();
	if (bNaming||!Home.bPlaced||Home.bFilm||Home.bPhoto||Home.Faint>0||Home.Dead>0||Home.Intro>0||Home.Sleep>0) return false;
	Out.Yes=GX("Qəbul et","Accept","Kabul et");Out.No=GX("Rədd et","Refuse","Reddet");
	if (Co.Knocks())
	{
		Out.Id=TEXT("door");Out.Says=Co.Says();Out.Share=Co.AsksFor()/60;
		Out.Yes=GX("Burax","Let in","İçeri al");
		Out.Do=[] {FGXCoop::Get().Answer(true);};Out.Dont=[] {FGXCoop::Get().Answer(false);};
		return true;
	}
	if (const auto* X=Pa.Knocks())
	{
		const int32 Peer=X->Peer;
		Out.Id=FString::Printf(TEXT("door%d"),Peer);Out.Says=Fill(GX("{0} lobbiyə girmək istəyir","{0} wants to come into the lobby","{0} lobiye girmek istiyor"),UWWUserSettings::Shown(X->Name));
		Out.Yes=GX("Burax","Let in","İçeri al");
		Out.Do=[Peer] {FGXParty::Get().Knock(Peer,true);};Out.Dont=[Peer] {FGXParty::Get().Knock(Peer,false);};
		return true;
	}
	if (Pa.DareAt>0)
	{
		Out.Id=TEXT("dare");Out.Share=float(1-(Now-Pa.DareAt)/45);
		Out.Says=Fill(Pa.Dared.Seats==2?GX("{0} səni dominoya çağırır: 1-ə 1, {1}","{0} asks you to play dominoes: 1 against 1, {1}","{0} seni dominoya çağırıyor: 1'e 1, {1}"):GX("{0} səni dominoya çağırır: birgə robotlara qarşı, {1}","{0} asks you to play dominoes: together against robots, {1}","{0} seni dominoya çağırıyor: birlikte robotlara karşı, {1}"),Co.Friend,Pa.Dared.Kind?TEXT("Telefon"):TEXT("101"));
		Out.Do=[] {FGXParty::Get().DareSays(true);};Out.Dont=[] {FGXParty::Get().DareSays(false);};
		return true;
	}
	if (Pa.bOffer)
	{
		Out.Id=TEXT("table");Out.Says=GX("Domino masası hazırdır, yerin boşdur","The domino table is laid, your seat is free","Domino masası hazır, yerin boş");
		Out.Yes=GX("Otur","Sit down","Otur");Out.No=GX("Sonra","Later","Sonra");
		Out.Do=[] {FGXParty::Get().Sit();};Out.Dont=[] {FGXParty::Get().Rise();};
		return true;
	}
	Far.Calls.RemoveAll([&](const FWWLine::FCall& X){return Now-X.At>180||(Co.Guest()&&(Co.FriendId==X.Name||Co.Called==X.Name||Far.RoomOf==X.Name));});
	if (Far.Calls.Num())
	{
		const FString Who=Far.Calls.Last().Name;
		auto Forget=[Who] {FWWLine::Get().Calls.RemoveAll([&](const FWWLine::FCall& Y){return Y.Name==Who;});};
		Out.Id=TEXT("call")+Who;Out.Share=float(1-(Now-Far.Calls.Last().At)/180);
		Out.Says=Fill(GX("{0} səni birlikdə oynamağa çağırır","{0} invites you to play together","{0} seni birlikte oynamaya çağırıyor"),UWWUserSettings::Shown(Who));
		Out.Do=[this,Who,Forget] {Forget();Enter(Who);};Out.Dont=[Who,Forget] {Forget();FWWLine::Get().Tell(TEXT("nay"),TEXT("name"),Who);};
		return true;
	}
	// Whoever fell out of a friend's world by a broken line or a crash is offered the way back, as long as it can lead there.
	auto* Set=UWWUserSettings::Get();
	if (Home.Title>0&&Co.Role==FGXCoop::ERole::Alone&&!Set->BackTo.IsEmpty()&&Now-TriedAt>12)
	{
		const double Old=double(FDateTime::UtcNow().ToUnixTimestamp()-Set->BackAt);
		const auto* F=Far.Friends.FindByPredicate([&](const FWWLine::FFriend& X){return UWWUserSettings::Shown(X.Name)==Set->BackName;});
		if (Old>12*3600) return false;
		if (F?!F->bOpen:Old>1800) return false; // their world is closed: nobody would answer
		Out.Id=TEXT("back");Out.Says=Fill(GX("{0} ilə oyununuz yarımçıq qaldı","Your game with {0} was cut off","{0} ile oyununuz yarım kaldı"),Set->BackName);
		Out.Yes=GX("Qayıt","Go back in","Geri dön");Out.No=GX("Lazım deyil","No need","Gerek yok");
		const FString To=F?F->Name:Set->BackTo;
		Out.Do=[this,To] {TriedAt=FPlatformTime::Seconds();Enter(To);};
		Out.Dont=[] {auto* Set1=UWWUserSettings::Get();Set1->BackTo.Reset();Set1->BackName.Reset();Set1->BackAt=0;Set1->SaveSettings();};
		return true;
	}
	return false;
}
bool FGXLobby::Answer(int32 N)
{
	using namespace GXC;using namespace WWLobbyPage;
	FNotice Now;
	if (N<0||N>1||NoticeWas.IsEmpty()||!Notice(Now)||Now.Id!=NoticeWas) return false; // only what has been seen can be answered
	NoticeWas.Reset();Beep();
	(N?Now.Dont:Now.Do)();
	return true;
}
bool FGXLobby::NoticeClick(float X,float Y)
{
	using namespace GXC;using namespace WWLobbyPage;
	if (NoticeWas.IsEmpty()) return false;
	for (int32 I=0;I<2;I++) if (NoticeBox[I].IsInside(FVector2D(X,Y))) return Answer(I);
	return false;
}
void FGXLobby::DrawNotice(AWWHUD& H,float W,float K)
{
	using namespace GXC;using namespace WWLobbyPage;
	DrawEdge(H,W,K);
	FNotice Now;
	if (!Notice(Now)) {NoticeWas.Reset();return;}
	if (Now.Id!=NoticeWas) {NoticeWas=Now.Id;Home.C->Sound(Home.C->UiSelect,1.f);}
	const bool bPlays=!Home.IsModal()&&!Home.Title; // no pointer: the keys answer, or the pad's cross
	const double Wide=660,X=W/2-Wide/2,Y=bPlays?150:18;
	FGXPaint P(H,W,K);
	P.Box(X,Y,Wide,112,Hex(0x0B1114,.97f));P.Rim(FBox2D(FVector2D(X,Y),FVector2D(X+Wide,Y+112)),1,Copper);
	P.Box(X,Y,Wide*FMath::Clamp(Now.Share,0.f,1.f),3,Copper);
	P.Squeeze(Now.Says,W/2,Y+32,23,float(Wide-40),Text,TEXT("SemiBold"),1);
	const FVector2D At=[&] {float MX=-1,MY=-1;const auto* PC=Cast<APlayerController>(Home.C->GetController());if (PC) WWMouse(PC,MX,MY);return FVector2D(MX/K,MY/K);}();
	for (int32 I=0;I<2;I++)
	{
		auto& B=NoticeBox[I];
		B=FBox2D(FVector2D(X+20+I*(Wide/2-4),Y+58),FVector2D(X+I*(Wide/2-4)+Wide/2-16,Y+100));
		const bool On=!bPlays&&B.IsInside(At);
		P.Box(B,On?Copper:I?Dim:Hex(0xF28A3C,.34f));
		const FString Cap1=bPlays&&WWPad::Used()?WWKeySays(I?"Eat":"Turn"):FString::FromInt(I+1);
		const float Long1=P.Cap(Cap1,B.Min.X+8,B.GetCenter().Y,false,28);
		P.Squeeze(I?Now.No:Now.Yes,B.Min.X+Long1+20,B.GetCenter().Y,20,float(B.GetSize().X-Long1-30),On?OnEmber:Text);
	}
}
#undef GX
