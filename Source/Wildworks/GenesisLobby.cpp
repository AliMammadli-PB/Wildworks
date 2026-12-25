// Playing together: the page that the title screen and the Escape menu open. Lets friends into this world, finds theirs, and keeps the list of friends.
// What it does is done elsewhere: the two worlds in GenesisCoop.cpp, the switchboard in WWLine.cpp, the voice in WWTalk.cpp, the home network in WWWire.cpp.
#include "GenesisPaint.h"
#include "GenesisCoop.h"
#include "WWCharacter.h"
#include "WWLine.h"
#include "WWSettings.h"
#include "WWTalk.h"
#include "WWText.h"
#include "HAL/PlatformApplicationMisc.h"

#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

struct FGXLobbyRow
{
	FString Id; // what it is, for as long as it is there: friends come and go above and below it
	FString Says,Value;
	TFunction<void()> Do; // none: a heading, or a line that only tells
	FString Other; // a second button at its right end,
	TFunction<void()> Else; // and what that does
	bool bHead=false,bRight=false,bLit=false;
	FBox2D B=FBox2D(ForceInit),Side=FBox2D(ForceInit);
};
namespace
{
	double GXLobbyLook(const FGXLobbyRow& R) {return R.bHead?1.25:1;} // a heading stands a little off what is before it
}

void UGenesisSession::OpenLobby(bool bOpen)
{
	bLobby=bOpen;LobbyElse=false;LobbyAt.Reset();LobbySaid.Reset();
	auto& Near=FWWNear::Get();
	if (!bOpen) {Near.Close();FWWTalk::Get().bTest=false;C->Sound(C->UiBack,.6f);return;}
	FWWLine::Get().Said.Reset();
	FGXCoop::Get().Watch();
	FWWLine::Get().Want();
}
void UGenesisSession::LobbyTell(const FString& Text)
{
	LobbySaid=Text;LobbyUntil=FPlatformTime::Seconds()+5;
}

TArray<FGXLobbyRow> UGenesisSession::LobbyRows()
{
	TArray<FGXLobbyRow> Out;
	auto& Co=FGXCoop::Get();
	auto& Far=FWWLine::Get();
	auto* Set=UWWUserSettings::Get();
	const bool bAlone=Co.Role==FGXCoop::ERole::Alone;
	bool bRight=false;
	auto Head=[&](const FString& Says) {FGXLobbyRow R;R.Says=Says;R.bHead=true;R.bRight=bRight;Out.Add(MoveTemp(R));};
	auto Add=[&](const TCHAR* Id,const FString& Says,const FString& Value,TFunction<void()> Do) -> FGXLobbyRow&
	{
		FGXLobbyRow R;R.Id=Id;R.Says=Says;R.Value=Value;R.Do=MoveTemp(Do);R.bRight=bRight;
		return Out.Add_GetRef(MoveTemp(R));
	};
	const FString Go=GX("Seç","Choose","Seç");

	// ---- the world, his own or the friend's
	Head(Co.Guest()?GX("Dostunun dünyası","Your friend's world","Arkadaşının dünyası"):GX("Sənin dünyan","Your world","Senin dünyan"));
	if (Co.Asks())
	{
		auto& R=Add(TEXT("door"),Co.Says(),GX("Burax","Let in","İçeri al"),[] {FGXCoop::Get().Answer(true);});
		R.bLit=true;R.Other=GX("Rədd et","Refuse","Reddet");R.Else=[] {FGXCoop::Get().Answer(false);};
	}
	if (Co.Guest())
		Add(TEXT("leave"),Co.Two()?GX("Dünyadan çıx","Leave the world","Dünyadan çık"):GX("Qoşulmağı dayandır","Stop joining","Katılmayı durdur"),FString(),[] {FGXCoop::Get().Leave();});
	else if (Title)
	{
		if (const int32 Last=LastSlot())
			Add(TEXT("open"),GX("Son oyunu aç və dost çağır","Open the last game to a friend","Son oyunu aç, arkadaş çağır"),FString::Printf(TEXT("Slot %d"),Last),[this,Last] {FGXCoop::Get().bOpenNext=true;OpenLobby(false);Play(0,false,Last);});
		else
			Add(TEXT("open"),GX("Əvvəl yeni oyun başla","Start a new game first","Önce yeni oyun başlat"),Go,[this] {OpenLobby(false);Title=2;TitleRow=0;});
	}
	else
		Add(TEXT("open"),GX("Dostlara və LAN-a açıq","Open to friends and LAN","Arkadaşlara ve LAN'a açık"),bAlone?GX("Bağlı","Off","Kapalı"):GX("Açıq","On","Açık"),[] {FGXCoop::Get().Switch();}).bLit=!bAlone;
	if (Co.Open())
	{
		Add(TEXT("code"),GX("Dostun üçün kod","Code for a friend","Arkadaşın için kod"),!Far.Code.IsEmpty()?Far.Code:Far.Up()?FString(TEXT("...")):GX("server cavab vermir","no answer from the server","sunucu cevap vermiyor"),[this]
		{
			const FString Code=FWWLine::Get().Code;
			if (Code.IsEmpty()) return;
			FPlatformApplicationMisc::ClipboardCopy(*Code);LobbyTell(GX("Kod kopyalandı. Dostuna göndər","The code is copied. Send it to your friend","Kod kopyalandı. Arkadaşına gönder"));
		});
		Add(TEXT("ip"),Far.bReach?GX("Ünvan (IP)","Address (IP)","Adres (IP)"):GX("LAN ünvanı (IP)","LAN address (IP)","LAN adresi (IP)"),Co.Address(),[this]
		{
			FPlatformApplicationMisc::ClipboardCopy(*FGXCoop::Get().Address());LobbyTell(GX("Ünvan kopyalandı","The address is copied","Adres kopyalandı"));
		});
	}
	if (Co.Two())
	{
		Add(TEXT("break"),GX("Fasilə: oyun ikiniz üçün dayanır","Break: the world stops for both","Mola: oyun ikiniz için durur"),Co.bBreak?GX("Açıq","On","Açık"):GX("Bağlı","Off","Kapalı"),[] {auto& It=FGXCoop::Get();It.Break(!It.bBreak);}).bLit=Co.bBreak;
		Add(TEXT("line"),GX("Dosta yaz","Write to the friend","Arkadaşa yaz"),FString(),[] {FGXCoop::Get().Write();});
	}

	// ---- somebody else's
	if (!Co.Guest())
	{
		Head(GX("Dostuna qoşul","Join a friend","Arkadaşına katıl"));
		Add(TEXT("join"),GX("Kod, ad və ya IP yaz","Type a code, a name or an IP","Kod, ad ya da IP yaz"),FString(),[this]
		{
			C->OpenBox(GX("Dostunun kodu, adı və ya IP ünvanı","Your friend's code, name or IP address","Arkadaşının kodu, adı ya da IP adresi"),UWWUserSettings::Get()->LastCall,[](const FString& Where)
			{
				auto* Now=UWWUserSettings::Get();Now->LastCall=Where;Now->SaveSettings();
				FGXCoop::Get().Call(Where);
			});
		});
		if (bAlone)
		{
			const auto& Games=FWWNear::Get().Games;
			for (int32 I=0;I<Games.Num()&&I<4;I++)
			{
				const FString At=Games[I].Where;
				Add(*(TEXT("lan")+At),TEXT("LAN: ")+Games[I].Name,GX("Qoşul","Join","Katıl"),[At] {FGXCoop::Get().Call(At);}).bLit=true;
			}
			if (Games.IsEmpty()) Add(TEXT(""),GX("LAN-da açıq oyun axtarılır","Looking for open games on the LAN","LAN'da açık oyun aranıyor"),FString(),nullptr);
		}
	}

	// ---- friends
	bRight=true;
	Head(GX("Dostlar","Friends","Arkadaşlar"));
	const bool bNamed=Far.Up()&&!Far.Name.IsEmpty();
	{
		auto& R=Add(TEXT("name"),GX("Sənin adın","Your name","Senin adın"),Set->Nickname.IsEmpty()?GX("Yaz","Type it","Yaz"):Set->Nickname,[this]
		{
			C->OpenBox(GX("Adın: 3-16 hərf və ya rəqəm","Your name: 3 to 16 letters or digits","Adın: 3-16 harf ya da rakam"),UWWUserSettings::Get()->Nickname,[](const FString& Name)
			{
				auto* Now=UWWUserSettings::Get();Now->Nickname=UWWUserSettings::Clean(Name);Now->SaveSettings();
				auto& Line1=FWWLine::Get();Line1.Said.Reset();
				if (Line1.Up()) Line1.Hello();else Line1.Want();
			});
		});
		if (bNamed) // the name is given back, and with it goes all that our server knows of this player
		{
			R.Other=LobbySure(TEXT("name"))?GX("Əminsən?","Sure?","Emin misin?"):GX("Sil","Delete","Sil");
			R.Else=[this]
			{
				if (!LobbyAsks(TEXT("name"))) return;
				auto* Now=UWWUserSettings::Get();Now->Nickname.Reset();Now->SaveSettings();FWWLine::Get().Tell(TEXT("forget"));
			};
		}
	}
	for (const FString& Who:Far.Asks)
	{
		auto& R=Add(*(TEXT("ask")+Who),FString::Printf(TEXT("%s %s"),*Who,*GX("dost olmaq istəyir","wants to be friends","arkadaş olmak istiyor")),GX("Qəbul et","Accept","Kabul et"),[Who] {FWWLine::Get().Tell(TEXT("yes"),TEXT("name"),Who);});
		R.bLit=true;R.Other=GX("Rədd et","Refuse","Reddet");R.Else=[Who] {FWWLine::Get().Tell(TEXT("no"),TEXT("name"),Who);};
	}
	if (bNamed) Add(TEXT("add"),GX("Dost əlavə et","Add a friend","Arkadaş ekle"),FString(),[this]
	{
		C->OpenBox(GX("Dostunun oyundakı adı","Your friend's name in the game","Arkadaşının oyundaki adı"),FString(),[this](const FString& Name)
		{
			auto& Line1=FWWLine::Get();Line1.Said.Reset();Line1.Tell(TEXT("ask"),TEXT("name"),Name);
			LobbyTell(FString::Printf(TEXT("%s: %s"),*Name,*GX("istək göndərildi","the request is sent","istek gönderildi")));
		});
	});
	else Add(TEXT(""),!Far.Up()?GX("Serverə qoşulur. IP ilə qoşulmaq onsuz da olur","Reaching the server. Joining by IP works without it","Sunucuya bağlanıyor. IP ile katılmak onsuz da olur"):GX("Dost əlavə etmək üçün əvvəl adını yaz","To add friends, type your name first","Arkadaş eklemek için önce adını yaz"),FString(),nullptr);
	for (const auto& F:Far.Friends)
	{
		const FString Who=F.Name;
		const bool bOpen=F.bOpen,bOn=F.bOn;
		auto& R=Add(*(TEXT("friend")+Who),Who,Co.Two()&&Co.Friend==Who?GX("səninlədir","is with you","seninle"):bOpen?GX("dünyası açıqdır: qoşul","world open: join","dünyası açık: katıl"):bOn?GX("oyundadır: çağır","in the game: call","oyunda: çağır"):GX("oyunda deyil","not in the game","oyunda değil"),[this,Who,bOpen,bOn]
		{
			auto& It=FGXCoop::Get();
			if (It.Two()&&It.Friend==Who) return;
			if (bOpen) It.Call(Who);
			else if (!bOn) LobbyTell(FString::Printf(TEXT("%s %s"),*Who,*GX("indi oyunda deyil","is not in the game now","şu an oyunda değil")));
			else if (!It.Open()) LobbyTell(GX("Əvvəl öz dünyanı aç, sonra çağır","Open your world first, then call","Önce dünyanı aç, sonra çağır"));
			else {FWWLine::Get().Tell(TEXT("call"),TEXT("name"),Who);LobbyTell(FString::Printf(TEXT("%s %s"),*Who,*GX("çağırıldı","was called","çağrıldı")));}
		});
		R.bLit=bOpen||bOn;
		const FString Id=R.Id;
		R.Other=LobbySure(Id)?GX("Əminsən?","Sure?","Emin misin?"):GX("Sil","Remove","Sil");
		R.Else=[this,Who,Id] {if (LobbyAsks(Id)) FWWLine::Get().Tell(TEXT("end"),TEXT("name"),Who);};
	}

	// ---- the voice
	Head(GX("Səs","Voice","Ses"));
	const int32 Mode=FMath::Clamp(Set->TalkMode,0,2);
	Add(TEXT("talk"),GX("Danışıq","Talking","Konuşma"),Mode==0?FString::Printf(TEXT("%s  %s"),*WWKeyName(WWKey("Talk")),*GX("basılı olanda","while held","basılıyken")):Mode==1?GX("mikrofon həmişə açıq","microphone always open","mikrofon hep açık"):GX("Bağlı","Off","Kapalı"),[]
	{
		auto* Now=UWWUserSettings::Get();Now->TalkMode=(FMath::Clamp(Now->TalkMode,0,2)+1)%3;Now->SaveSettings();
	});
	const auto& Ear=FWWTalk::Get();
	Add(TEXT("try"),GX("Mikrofonu yoxla: özünü eşit","Try the microphone: hear yourself","Mikrofonu dene: kendini duy"),!Ear.bTest?GX("Bağlı","Off","Kapalı"):Ear.bDeaf?GX("mikrofon tapılmadı","no microphone found","mikrofon bulunamadı"):Ear.Speaks()?GX("eşidilir","it hears you","duyuyor"):GX("danış","say something","konuş"),[] {FWWTalk::Get().bTest=!FWWTalk::Get().bTest;}).bLit=Ear.bTest&&Ear.Speaks();
	return Out;
}
// A thing that cannot be taken back is asked for twice within four seconds.
bool UGenesisSession::LobbySure(const FString& Id) const {return LobbyAsk==Id&&FPlatformTime::Seconds()-LobbyAskAt<4;}
bool UGenesisSession::LobbyAsks(const FString& Id)
{
	const bool bYes=LobbySure(Id);
	LobbyAsk=bYes?FString():Id;LobbyAskAt=FPlatformTime::Seconds();
	return bYes;
}
// Where each of them stands: two columns, their steps no higher than the page allows.
void UGenesisSession::LobbyLay(TArray<FGXLobbyRow>& Rows,float W) const
{
	const double Wide=FMath::Min(860.,(W-248)/2.);
	for (int32 Side=0;Side<2;Side++)
	{
		double Sum=0;
		for (const auto& R:Rows) if (int32(R.bRight)==Side) Sum+=GXLobbyLook(R);
		const double Step=FMath::Min(50.,770/FMath::Max(1.,Sum)),X=96+Side*(Wide+56);
		double Y=212;
		for (auto& R:Rows)
		{
			if (int32(R.bRight)!=Side) continue;
			const double High=Step*GXLobbyLook(R);
			R.B=FBox2D(FVector2D(X,Y),FVector2D(X+Wide,Y+High));
			if (R.Else) R.Side=FBox2D(FVector2D(X+Wide-132,Y+5),FVector2D(X+Wide-8,Y+High-6));
			Y+=High;
		}
	}
}
bool UGenesisSession::LobbyKey(int32 Key)
{
	if (Key==13||Key==14) return false; // saving and the frame counter work here too
	if (Key==15||Key==10) {OpenLobby(false);return true;}
	auto Rows=LobbyRows();
	LobbyLay(Rows,LobbyWide);
	int32 Now=Rows.IndexOfByPredicate([&](const FGXLobbyRow& R){return R.Do&&R.Id==LobbyAt;});
	if (Now<0) {Now=Rows.IndexOfByPredicate([](const FGXLobbyRow& R){return bool(R.Do);});LobbyElse=false;}
	if (Now<0) return true;
	auto To=[&](int32 I) {LobbyAt=Rows[I].Id;LobbyElse=false;C->Sound(C->UiMove,.5f);};
	if (Key==11||Key==12)
	{
		const int32 Way=Key==12?1:-1,Num=Rows.Num();
		for (int32 I=(Now+Way+Num)%Num;I!=Now;I=(I+Way+Num)%Num) if (Rows[I].Do) {To(I);break;}
	}
	else if (Key==3||Key==30)
	{
		if (Key==3&&Rows[Now].Else&&!LobbyElse) {LobbyElse=true;C->Sound(C->UiMove,.5f);return true;}
		if (Key==30&&LobbyElse) {LobbyElse=false;C->Sound(C->UiMove,.5f);return true;}
		if (Rows[Now].bRight==(Key==3)) return true;
		int32 Best=-1;
		for (int32 I=0;I<Rows.Num();I++)
			if (Rows[I].Do&&Rows[I].bRight==(Key==3)&&(Best<0||FMath::Abs(Rows[I].B.Min.Y-Rows[Now].B.Min.Y)<FMath::Abs(Rows[Best].B.Min.Y-Rows[Now].B.Min.Y))) Best=I;
		if (Best>=0) To(Best);
	}
	else if (Key==9||Key==1)
	{
		LobbyAt=Rows[Now].Id;
		C->Sound(C->UiSelect,.6f);
		if (LobbyElse&&Rows[Now].Else) Rows[Now].Else();else Rows[Now].Do();
	}
	return true;
}
void UGenesisSession::LobbyClick(float X,float Y,float W)
{
	auto Rows=LobbyRows();
	LobbyLay(Rows,W);
	const FVector2D P(X,Y);
	for (auto& R:Rows)
	{
		if (!R.Do||!R.B.IsInside(P)) continue;
		LobbyAt=R.Id;LobbyElse=R.Else&&R.Side.IsInside(P);
		C->Sound(C->UiSelect,.6f);
		if (LobbyElse) R.Else();else R.Do();
		return;
	}
}
void UGenesisSession::DrawLobby(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	auto& Co=FGXCoop::Get();
	auto& Far=FWWLine::Get();
	LobbyWide=W;
	if (Co.Role==FGXCoop::ERole::Alone) FWWNear::Get().Look();else FWWNear::Get().Close();
	if (!Far.Up()&&Far.Quiet()>20) Far.Want();
	FGXPaint P(H,W,K);
	if (Title) DrawBack(H,W,K);
	P.Box(0,0,W,1080,Hex(0x0A1013,.88f));
	P.Write(GX("Birgə oyna","Play together","Birlikte oyna"),96,76,54,Text,TEXT("Bold"));

	// How it stands, in one line.
	const bool bTold=!LobbySaid.IsEmpty()&&FPlatformTime::Seconds()<LobbyUntil;
	FString Says=Co.Says();
	FLinearColor Tint=Co.Two()?Green:Co.Role==FGXCoop::ERole::Alone?Smoky:Copper;
	if (!Far.Said.IsEmpty()) {Says=Far.Said;Tint=Red;}
	else if (bTold) {Says=LobbySaid;Tint=Copper;}
	else if (Says==TEXT("-")) Says=GX("Dünya iki nəfərlikdir. Dostuna kodu göndər, ya da onunkunu yaz","A world is for two. Send your friend the code, or type theirs","Dünya iki kişilik. Arkadaşına kodu gönder ya da onunkini yaz");
	P.Box(98,134,10,10,Tint);
	P.Squeeze(Says,122,139,22,W-122-96,Tint);
	if (Co.Open()&&!Co.Two()) P.Squeeze(GX("Windows icazə istəsə, icazə ver: dost bu yolla gəlir","If Windows asks, allow it: that is how a friend comes in","Windows izin isterse izin ver: arkadaşın bu yolla gelir"),122,172,18,W-122-96,Smoky);

	auto Rows=LobbyRows();
	LobbyLay(Rows,W);
	FVector2D Mouse;
	if (MouseMoved(H,K,Mouse)) for (const auto& R:Rows) if (R.Do&&R.B.IsInside(Mouse)) {LobbyAt=R.Id;LobbyElse=R.Else&&R.Side.IsInside(Mouse);}
	if (!Rows.ContainsByPredicate([&](const FGXLobbyRow& R){return R.Do&&R.Id==LobbyAt;}))
		if (const auto* First=Rows.FindByPredicate([](const FGXLobbyRow& R){return bool(R.Do);})) {LobbyAt=First->Id;LobbyElse=false;}
	for (const auto& R:Rows)
	{
		const double Mid=R.B.GetCenter().Y,Wide=R.B.GetSize().X;
		if (R.bHead) {P.Write(R.Says,R.B.Min.X,Mid+4,26,Copper,TEXT("SemiBold"));P.Box(R.B.Min.X,R.B.Max.Y-1,Wide,1,Dim);continue;}
		if (!R.Do) {P.Squeeze(R.Says,R.B.Min.X+18,Mid,19,Wide-36,Smoky);continue;}
		const bool On=R.Id==LobbyAt;
		if (On&&!LobbyElse) {P.Across(R.B.Min.X,R.B.Max.X,R.B.Min.Y,R.B.Max.Y-1,Hex(0xF28A3C,.26f),Hex(0xF28A3C,.04f));P.Box(R.B.Min.X,R.B.Min.Y,4,R.B.GetSize().Y-1,Copper);}
		P.Box(R.B.Min.X,R.B.Max.Y-1,Wide,1,Dim);
		const double End=R.Else?R.Side.Min.X-16:R.B.Max.X-16,Half=(End-R.B.Min.X)*.56;
		P.Squeeze(R.Says,R.B.Min.X+18,Mid,22,R.Value.IsEmpty()?End-R.B.Min.X-18:Half,On?FLinearColor::White:Text);
		P.Squeeze(R.Value,End,Mid,20,End-R.B.Min.X-Half-30,R.bLit?Green:On?Text:Smoky,nullptr,2);
		if (R.Else)
		{
			const bool bOver=On&&LobbyElse;
			P.Box(R.Side,bOver?Copper:Dim);
			P.Squeeze(R.Other,R.Side.GetCenter().X,Mid,18,R.Side.GetSize().X-14,bOver?OnEmber:Text,nullptr,1);
		}
	}
	DrawTaps(P,96,{{TEXT("Up|Down|Left|Right"),GX("Seç","Select","Seç"),0},{TEXT("Enter"),GX("Təsdiq","Confirm","Onayla"),9},{TEXT("Esc"),GX("Geri","Back","Geri"),15}});
}
