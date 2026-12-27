// The sixteen places a game can be saved in, and the page that shows them: on the title screen to load one, there again when a
// new game finds all of them taken, and in the pause menu to save into the one that is picked or to load it.
// Place 1 is the file the game has always written, so a save from before there were places lies there by itself. The game goes on
// writing into the place it was begun in or loaded from (SlotNo); saving into another one leaves a copy there and changes nothing else.
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "HAL/FileManager.h"
#include "Misc/DateTime.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

static constexpr double GXSure=.7; // the second half of a double click is no answer

FString UGenesisSession::SlotFile(const FString& Of,int32 N) {return N<=1?Of:Of+FString::Printf(TEXT("_%02d"),N);}
void UGenesisSession::LookAtSlots()
{
	const FString Of=Title?FString(TEXT("Genesis_FirVale")):Slot; // the one map on the title screen
	Kept.Reset();Shore.Reset();SaveLost=false;
	for (int32 N=1;N<=SlotCount;N++)
	{
		Kept.Add(PeekSave(SlotFile(Of,N),S->Catalog));
		Shore.Add(PeekSave(SlotFile(Of,N)+TEXT("_BeforeDeparture"),S->Catalog));
		SaveLost|=Kept.Last().bAny&&!Kept.Last().bWhole&&!Kept.Last().bNewer;
	}
	LoadPictures();
}
int32 UGenesisSession::LastSlot() const // the one saved last, 0: there is none
{
	int32 Out=0;
	for (int32 I=0;I<Kept.Num();I++) if (Kept[I].bWhole&&(!Out||Kept[I].When>Kept[Out-1].When)) Out=I+1;
	return Out;
}
int32 UGenesisSession::FreeSlot() const
{
	for (int32 I=0;I<Kept.Num();I++) if (!Kept[I].bAny&&!Shore[I].bAny) return I+1;
	return 0;
}
// Games that lie under other names each get the first free place from the second on: the one 0.9.2 laid aside, and one of ours that an
// older game could not open and put away as damaged when a new game was begun there. With no place free they stay where they are.
void UGenesisSession::HouseOld()
{
	if (NoSave) return;
	const FString Of=TEXT("Genesis_FirVale"),Before=TEXT("_BeforeDeparture");
	const FString Aside[][2]={{Of+TEXT("_previous"),Of+TEXT("_previous")+Before},{Of+TEXT("_damaged"),Of+Before+TEXT("_damaged")}};
	for (const auto& Old:Aside)
	{
		if (const auto* Its=ReadSave(Old[0],S->Catalog);!Its||Its->Lost) continue; // one that lost something was put aside by OpenSave, and its game is played on where it was
		for (int32 N=2;N<=SlotCount;N++)
		{
			const FString To=SlotFile(Of,N);
			if (HasSave(To)||HasSave(To+Before)) continue;
			MoveSave(Old[0],To);
			if (ReadSave(Old[1],S->Catalog)) MoveSave(Old[1],To+Before);
			UE_LOG(LogTemp,Display,TEXT("GENESIS the game laid aside is now in place %d"),N);
			break;
		}
	}
}
bool UGenesisSession::SaveTo(int32 N)
{
	if (NoSave) return false;
	const FString To=SlotFile(Slot,N),Before=TEXT("_BeforeDeparture");
	if (N!=SlotNo&&HasSave(To)&&!ReadSave(To,S->Catalog)) WipeSave(To,S->Catalog); // puts what cannot be read aside
	if (N!=SlotNo&&IsNewer(To+Before)) WipeSave(To+Before,S->Catalog); // or it would stay there beside a game it does not belong to
	SavePoint();
	if (!Save(true,TEXT(""),N)) return false;
	if (N==SlotNo) return true;
	CopySave(SlotFile(Slot,SlotNo)+Before,To+Before);
	PicturesDone();
	auto& Files=IFileManager::Get();
	Files.Delete(*PictureFile(N),false,true,true);
	if (Files.FileExists(*PictureFile(SlotNo))) Files.Copy(*PictureFile(N),*PictureFile(SlotNo));
	return true;
}

void UGenesisSession::OpenSlots(bool bLoad)
{
	bSlots=true;bSlotLoad=bLoad;TitleConfirm=false;SlotTold.Reset();
	LookAtSlots();
	TitleRow=SlotNo-1;
}
FBox2D UGenesisSession::SlotBox(int32 I,float W) const // a place, or from 16 on the button in it that goes back to before the choice on the shore
{
	const double Each=(W-192-3*34)/4;
	const FVector2D At(96+(I%4)*(Each+34),196+((I%SlotCount)/4)*194);
	return I<SlotCount?FBox2D(At,At+FVector2D(Each,178)):FBox2D(At+FVector2D(Each-190,12),At+FVector2D(Each-12,46));
}
bool UGenesisSession::HasStrip(int32 I) const {return (Title==3||(bSlots&&bSlotLoad))&&Shore.IsValidIndex(I)&&Shore[I].bWhole&&!Kept[I].bNewer;} // nothing is written over a newer game
void UGenesisSession::SlotKey(int32 Key)
{
	int32 I=TitleRow%SlotCount;
	bool bStrip=TitleRow>=SlotCount;
	if (Key==9||Key==1) {SlotChoose();return;}
	if (Key==15)
	{
		C->Sound(C->UiBack,.6f);TitleConfirm=false;
		if (bSlots) bSlots=bSlotLoad=false;
		else {Title=Title==4?2:1;TitleRow=0;}
		return;
	}
	if (Key==3||Key==10) {I=I/4*4+(I%4+(Key==3?1:3))%4;bStrip=false;}
	else if (Key==12) {if (!bStrip&&HasStrip(I)) bStrip=true;else {I=(I+4)%SlotCount;bStrip=false;}}
	else if (Key==11) {if (bStrip) bStrip=false;else {I=(I+SlotCount-4)%SlotCount;bStrip=HasStrip(I);}}
	else return;
	TitleRow=I+(bStrip?SlotCount:0);
	TitleConfirm=false;SlotTold.Reset();
	C->Sound(C->UiMove,.5f);
}
void UGenesisSession::SlotClick(float X,float Y,float W)
{
	const FVector2D P(X,Y);
	for (int32 I=2*SlotCount-1;I>=0;I--) // the buttons lie on the places and come first
		if ((I<SlotCount||HasStrip(I-SlotCount))&&SlotBox(I,W).IsInside(P))
		{
			if (TitleRow!=I) TitleConfirm=false;
			TitleRow=I;SlotChoose();
			return;
		}
}
void UGenesisSession::SlotChoose()
{
	const int32 I=TitleRow%SlotCount;
	const bool bStrip=TitleRow>=SlotCount;
	if (!Kept.IsValidIndex(I)) return;
	auto Confirmed=[&]
	{
		const double Now=FPlatformTime::Seconds();
		if (TitleConfirm) return Now-TitleAsked>=GXSure;
		TitleConfirm=true;TitleAsked=Now;C->Sound(C->UiMove,.5f);
		return false;
	};
	SlotTold.Reset();bSlotBad=false;
	if (bSlots&&!bSlotLoad)
	{
		if (Kept[I].bAny&&I+1!=SlotNo&&!Confirmed()) return;
		TitleConfirm=false;
		const bool Good=SaveTo(I+1);
		C->Sound(Good?C->UiSelect:C->UiBack,.6f);
		LookAtSlots();
		SlotTold=Good?FString::Printf(TEXT("Slot %d:   %s"),I+1,*GX("saxlanıldı","saved","kaydedildi")):NoSave?GX("Sınaq rejimi: saxlanmır","Test mode: nothing is saved","Deneme modu: kaydedilmez"):GX("Yaddaş xətası: saxlanmadı","Save failed","Kayıt hatası: kaydedilmedi");
		bSlotBad=!Good;
		return;
	}
	if (Title==4) {if (Confirmed()) Play(0,true,I+1);return;}
	if (!(bStrip?Shore:Kept)[I].bWhole) {C->Sound(C->UiBack,.6f);return;} // nothing to load, and the card says why
	if (bStrip&&!Confirmed()) return; // what was played since is written over
	if (bSlots&&!bStrip&&I+1==SlotNo) {bSlots=bSlotLoad=false;Command(15);return;} // it is the game that stands still behind this page
	if (bSlots&&!MayLeave())
	{
		C->Sound(C->UiBack,.6f);bSlotBad=true;
		SlotTold=GX("İndiki oyun saxlanılmadı: diskə yazmaq alınmır. Bir də seçsən, saxlanılmadan bağlanacaq","This game was not saved: the disk cannot be written to. Choose again and it is closed without saving","Şimdiki oyun kaydedilmedi: diske yazılamıyor. Bir daha seçersen kaydedilmeden kapanır");
		return;
	}
	Play(0,false,I+1,bStrip);
}
void UGenesisSession::DrawSlots(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	const bool bSave=bSlots&&!bSlotLoad;
	FVector2D Mouse;
	if (MouseMoved(H,K,Mouse))
		for (int32 I=2*SlotCount-1;I>=0;I--)
			if ((I<SlotCount||HasStrip(I-SlotCount))&&SlotBox(I,W).IsInside(Mouse))
			{
				if (TitleRow!=I) {TitleRow=I;TitleConfirm=false;SlotTold.Reset();}
				break;
			}
	if (!bSlots) DrawBack(H,W,K);
	P.Box(0,0,W,1080,Hex(0x0A1013,bSlots?.87f:.84f));
	P.Write(bSave?GX("Yadda saxla","Save game","Oyunu kaydet"):Title==4?GX("Yeni oyun","New game","Yeni oyun"):GX("Oyunu yüklə","Load game","Oyunu yükle"),96,76,54,Text,TEXT("Bold"));
	const FString Again=GX("Təsdiq: Enter və ya bir də klik","Enter or another click to confirm","Onay: Enter ya da bir kez daha tıkla");
	const int32 Of=TitleRow%SlotCount;
	const bool bNewer=Kept.IsValidIndex(Of)&&Kept[Of].bNewer;
	const FString Asks=bNewer?GX("buradakı oyun daha yeni versiyanındır. Silinmir, faylı kənara qoyulacaq.","the game here is from a newer version. It is not erased, its file is put aside.","buradaki oyun daha yeni bir sürümden. Silinmez, dosyası kenara konur.")
		:bSave?GX("buradakı oyunun üstünə yazılacaq.","the game here will be written over.","buradaki oyunun üstüne yazılacak.")
		:Title==4?GX("buradakı oyun silinəcək, yenisi başlayacaq.","the game here will be erased and a new one begins.","buradaki oyun silinecek, yenisi başlayacak.")
		:GX("seçimdən sonra oynadığının üstünə yazılacaq.","what you played since the choice will be written over.","seçimden sonra oynadığının üstüne yazılacak.");
	if (TitleConfirm) P.Squeeze(FString::Printf(TEXT("Slot %d:  "),TitleRow%SlotCount+1)+Asks+TEXT("  ")+Again,98,132,22,W-196,Red);
	else if (!SlotTold.IsEmpty()) P.Squeeze(SlotTold,98,132,22,W-196,bSlotBad?Red:Green);
	else P.Squeeze(bSave?GX("Hansı slota saxlayaq? Oyun özü indiki slota yazılmağa davam edir.","Which slot to save in? The game itself goes on being written into its own slot.","Hangi slota kaydedelim? Oyun kendi slotuna yazılmaya devam eder.")
		:Title==4?GX("16 slotun hamısı doludur. Yeni oyun üçün birini seç.","All 16 slots are taken. Pick the one the new game may have.","16 slotun hepsi dolu. Yeni oyun için birini seç.")
		:GX("Hansı oyunu açaq? Oynadığın slot özü yenilənir, o birilərinə toxunulmur.","Which game to open? The slot you play is kept up to date by itself, the others are not touched.","Hangi oyunu açalım? Oynadığın slot kendiliğinden güncellenir, diğerlerine dokunulmaz."),98,132,20,W-196,Smoky);

	const FDateTime Here=FDateTime::Now();
	const FTimespan Zone=Here-FDateTime::UtcNow();
	for (int32 I=0;I<Kept.Num();I++)
	{
		const auto& G=Kept[I];
		const FBox2D R=SlotBox(I,W);
		const double X=R.Min.X,Y=R.Min.Y,Wide=R.GetSize().X,High=R.GetSize().Y;
		const bool On=TitleRow==I,bPlayed=bSlots&&I+1==SlotNo;
		UTexture2D* Art=SlotArt.IsValidIndex(I)?SlotArt[I].Get():nullptr;
		if (G.bWhole)
		{
			P.Box(R,Soft);
			P.Picture(Art,R);
			P.Down(X,X+Wide,Y+High*.2,R.Max.Y,Hex(0x080D10,Art?.07f:0),Hex(0x080D10,.96f));
			if (Art) P.Down(X,X+Wide,Y,Y+High*.4,Hex(0x080D10,.45f),Hex(0x080D10,0)); // the number is read on a bright sky too
		}
		else {P.Box(R,FLinearColor(1,1,1,.014f));P.Rim(R,1,FLinearColor(1,1,1,.06f));}
		P.Write(FString::FromInt(I+1),X+16,Y+29,32,G.bAny?Text:Hex(0x7D8F92),TEXT("Bold"));
		if (G.bWhole)
		{
			const FDateTime When=G.When+Zone;
			const int32 Ago=(Here.GetDate()-When.GetDate()).GetDays();
			FString Then=Ago==0?GX("bu gün","today","bugün")+When.ToString(TEXT(" %H:%M")):Ago==1?GX("dünən","yesterday","dün")+When.ToString(TEXT(" %H:%M")):When.ToString(TEXT("%d.%m.%Y"));
			FString Name1=FString::Printf(TEXT("%s %d, %s %d"),*GX("Dövr","Era","Çağ"),G.Era+1,*GX("gün","day","gün"),FMath::FloorToInt32((G.Time/180+8)/24)+1);
			if (G.Mode) Name1+=TEXT(", ")+(G.Mode==1?GX("sakit","calm","sakin"):G.Mode==3?GX("yaradıcı","creative","yaratıcı"):GX("çətin","hard","zor"));
			P.Squeeze(Name1,X+16,R.Max.Y-55,31,Wide-32,FLinearColor::White,TEXT("SemiBold"));
			P.Write(FString::Printf(TEXT("%d:%02d %s"),int32(G.Played)/3600,int32(G.Played)/60%60,*GX("oynanıb","played","oynandı")),X+16,R.Max.Y-24,18,Hex(0xD3DCDA));
			if (bPlayed) P.Write(GX("İndiki oyun","This game","Şimdiki oyun"),R.Max.X-16,R.Max.Y-24,18,Green,nullptr,2);
			else P.Write(Then,R.Max.X-16,R.Max.Y-24,18,Hex(0xD3DCDA),nullptr,2);
		}
		else P.Write(G.bNewer?GX("Oyunun yeni versiyası lazımdır","Needs a newer version of the game","Oyunun yeni sürümü gerekli"):G.bAny?GX("Fayl zədələnib","Damaged file","Dosya bozuk"):bPlayed?GX("İndiki oyun","This game","Şimdiki oyun"):GX("Boş","Empty","Boş"),X+16,R.Max.Y-23,18,G.bNewer?Copper:G.bAny?Red:bPlayed?Green:Smoky);
		if (HasStrip(I))
		{
			const FBox2D B=SlotBox(I+SlotCount,W);
			const bool bLit=TitleRow==I+SlotCount;
			P.Box(B,bLit?TitleConfirm?Red:Copper:Panel);P.Rim(B,1,bLit?Copper:Hex(0x6D8085));
			P.Squeeze(GX("Seçimdən əvvəl","Before the choice","Seçimden önce"),B.GetCenter().X,B.GetCenter().Y,16,B.GetSize().X-16,bLit?OnEmber:Text,nullptr,1);
		}
		if (On) P.Rim(FBox2D(R.Min-FVector2D(4,4),R.Max+FVector2D(4,4)),4,TitleConfirm?Red:Copper);
	}
	DrawTaps(P,96,{{TEXT("Up|Down|Left|Right"),GX("Seç","Select","Seç"),0},{TEXT("Enter"),bSave?GX("Saxla","Save","Kaydet"):Title==4?GX("Buradan başla","Start here","Buradan başla"):GX("Aç","Open","Aç"),9},{TEXT("Esc"),GX("Geri","Back","Geri"),15}});
}
#undef GX
