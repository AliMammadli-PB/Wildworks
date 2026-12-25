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
	if (Title) FGXCoop::Get().bStarting=false; // back from the page where the game is picked
	FGXCoop::Get().Watch();
	FWWLine::Get().Want();
}
// What waits there for the player, in a few words beside the menu's row. Empty: nothing.
FString UGenesisSession::LobbyNews() const
{
	const auto& Co=FGXCoop::Get();
	const auto& Far=FWWLine::Get();
	if (Co.Role!=FGXCoop::ERole::Alone) return Co.Says();
	for (int32 I=Far.Calls.Num()-1;I>=0;I--) if (FPlatformTime::Seconds()-Far.Calls[I].At<180) return FString::Printf(TEXT("%s %s"),*Far.Calls[I].Name,*GX("səni otağa dəvət edir","invites you to their room","seni odaya davet ediyor"));
	return Far.Asks.IsEmpty()?FString():GX("Yeni dostluq istəyi var","There is a friend request","Yeni arkadaşlık isteği var");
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

	// ---- the room, his own or the friend's. Nothing begins by itself: who is in it waits until the host starts the game.
	Head(Co.Guest()&&!Co.Friend.IsEmpty()&&(Co.InRoom()||Co.Two())?FString::Printf(TEXT("%s: %s"),*GX("Otaq","Room","Oda"),*Co.Friend):GX("Otaq","Room","Oda"));
	if (Co.Asks())
	{
		auto& R=Add(TEXT("door"),Co.Says(),GX("Burax","Let in","İçeri al"),[] {FGXCoop::Get().Answer(true);});
		R.bLit=true;R.Other=GX("Rədd et","Refuse","Reddet");R.Else=[] {FGXCoop::Get().Answer(false);};
	}
	if (Co.Guest())
	{
		if (Co.InRoom()||Co.Two())
		{
			Add(TEXT(""),Co.Friend,GX("host","host","host"),nullptr);
			Add(TEXT(""),Set->Nick(),GX("sən","you","sen"),nullptr);
		}
		Add(TEXT("leave"),Co.Two()?GX("Dünyadan çıx","Leave the world","Dünyadan çık"):Co.InRoom()?GX("Otaqdan çıx","Leave the room","Odadan çık"):GX("Qoşulmağı dayandır","Stop joining","Katılmayı durdur"),FString(),[] {FGXCoop::Get().Leave();});
	}
	else
		Add(TEXT("open"),Title?GX("Otaq aç","Open a room","Oda aç"):GX("Bu dünyanı paylaş / LAN","Share this world / LAN","Bu dünyayı paylaş / LAN"),bAlone?GX("Bağlı","Off","Kapalı"):GX("Açıq","On","Açık"),[] {FGXCoop::Get().Switch();}).bLit=!bAlone;
	if (Co.Open()&&Co.InRoom())
	{
		if (Co.bStarting) Add(TEXT(""),Co.Friend,GX("otaqda gözləyir","waits in the room","odada bekliyor"),nullptr);
		else
		{
			const int32 Last=Title?LastSlot():0;
			auto& R=Add(TEXT("start"),FString::Printf(TEXT("%s: %s"),*GX("Oyunu başlat","Start the game","Oyunu başlat"),*Co.Friend),!Title?FString():Last?FString::Printf(TEXT("Slot %d"),Last):GX("yeni oyun","new game","yeni oyun"),[this,Last]
			{
				FGXCoop::Get().Begin();
				if (!Title) return;
				OpenLobby(false);
				if (Last) Play(0,false,Last);
				else {Title=2;TitleRow=0;}
			});
			R.bLit=true;R.Other=GX("Çıxar","Send away","Çıkar");R.Else=[] {FGXCoop::Get().Answer(false);};
			if (Last)
			{
				Add(TEXT("startnew"),GX("Yeni oyunla başlat","Start with a new game","Yeni oyunla başlat"),FString(),[this] {FGXCoop::Get().Begin();OpenLobby(false);Title=2;TitleRow=0;});
				Add(TEXT("startold"),GX("Başqa saxlanmış oyunla başlat","Start with another saved game","Başka kayıtlı oyunla başlat"),FString(),[this,Last] {FGXCoop::Get().Begin();OpenLobby(false);Title=3;TitleRow=Last-1;});
			}
		}
	}
	else if (Co.Open()&&Co.Stage==FGXCoop::EStage::Idle) Add(TEXT(""),GX("Dost gözlənilir: dəvət et, ya da kodu göndər","Waiting for a friend: invite one, or send the code","Arkadaş bekleniyor: davet et ya da kodu gönder"),FString(),nullptr);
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
		Head(GX("Dostunun otağına qoşul","Join a friend's room","Arkadaşının odasına katıl"));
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
	Far.Calls.RemoveAll([](const FWWLine::FCall& X){return FPlatformTime::Seconds()-X.At>180;});
	if (!Co.Guest()) for (const auto& X:Far.Calls)
	{
		const FString Who=X.Name;
		auto Forget=[Who] {FWWLine::Get().Calls.RemoveAll([&](const FWWLine::FCall& Y){return Y.Name==Who;});};
		auto& R=Add(*(TEXT("call")+Who),FString::Printf(TEXT("%s %s"),*Who,*GX("səni otağa dəvət edir","invites you to their room","seni odaya davet ediyor")),GX("Qəbul et","Accept","Kabul et"),[Who,Forget] {Forget();FGXCoop::Get().Call(Who);});
		R.bLit=true;R.Other=GX("Rədd et","Refuse","Reddet");R.Else=[Who,Forget] {Forget();FWWLine::Get().Tell(TEXT("nay"),TEXT("name"),Who);};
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
		auto& R=Add(*(TEXT("friend")+Who),Who,Co.Two()&&Co.Friend==Who?GX("səninlədir","is with you","seninle"):bOpen?GX("otağı açıqdır: qoşul","room open: join","odası açık: katıl"):bOn?GX("oyundadır: otağa dəvət et","in the game: invite","oyunda: odaya davet et"):GX("oyunda deyil","not in the game","oyunda değil"),[this,Who,bOpen,bOn]
		{
			auto& It=FGXCoop::Get();
			if (It.Two()&&It.Friend==Who) return;
			if (bOpen) {It.Call(Who);return;}
			if (!bOn) {LobbyTell(FString::Printf(TEXT("%s %s"),*Who,*GX("indi oyunda deyil","is not in the game now","şu an oyunda değil")));return;}
			if (It.Guest()) {LobbyTell(GX("Əvvəl bu otaqdan çıx","Leave this room first","Önce bu odadan çık"));return;}
			if (It.Open()&&It.Stage>=FGXCoop::EStage::Asking) {LobbyTell(GX("Otaq iki nəfərlikdir və doludur","The room is for two, and it is full","Oda iki kişilik ve dolu"));return;}
			if (!It.Open()) It.Switch(); // whoever invites has a room
			if (!It.Open()) return;
			FWWLine::Get().Tell(TEXT("call"),TEXT("name"),Who);
			LobbyTell(FString::Printf(TEXT("%s: %s"),*Who,*GX("dəvət göndərildi. Qəbul edəndə otağa girəcək","the invitation is sent. Who accepts comes into the room","davet gönderildi. Kabul edince odaya girecek")));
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
	else if (Says==TEXT("-")) Says=GX("Otaq iki nəfərlikdir. Otaq aç və dostunu dəvət et. Oyunu host başladır","A room is for two. Open one and invite a friend. The host starts the game","Oda iki kişilik. Oda aç ve arkadaşını davet et. Oyunu host başlatır");
	P.Box(98,134,10,10,Tint);
	P.Squeeze(Says,122,139,22,W-122-96,Tint);
	if (Co.Open()&&Co.Stage<=FGXCoop::EStage::Calling) P.Squeeze(GX("Windows icazə istəsə, icazə ver: dost bu yolla gəlir","If Windows asks, allow it: that is how a friend comes in","Windows izin isterse izin ver: arkadaşın bu yolla gelir"),122,172,18,W-122-96,Smoky);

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
		if (!R.Do)
		{
			P.Squeeze(R.Says,R.B.Min.X+18,Mid,19,R.Value.IsEmpty()?Wide-36:Wide*.55,R.Value.IsEmpty()?Smoky:Text);
			P.Squeeze(R.Value,R.B.Max.X-16,Mid,19,Wide*.35,Green,nullptr,2);
			continue;
		}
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
