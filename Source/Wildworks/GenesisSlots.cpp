// The sixteen places a game can be saved in, and the page that shows them: on the title screen to load one, there again when a
// new game finds all of them taken, and in the pause menu to save into the one that is picked.
// Place 1 is the file the game has always written, so a save from before there were places lies there by itself. The game goes on
// writing into the place it was begun in or loaded from (SlotNo); saving into another one leaves a copy there and changes nothing else.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWHUD.h"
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
		SaveLost|=Kept.Last().bAny&&!Kept.Last().bWhole;
	}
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
// The version before this one laid one game aside under a name of its own. It gets the first free place from the second on.
void UGenesisSession::HouseOld()
{
	const FString Of=TEXT("Genesis_FirVale"),Old=Of+TEXT("_previous");
	if (NoSave||!ReadSave(Old,S->Catalog)) return;
	for (int32 N=2;N<=SlotCount;N++)
	{
		const FString To=SlotFile(Of,N);
		if (HasSave(To)||HasSave(To+TEXT("_BeforeDeparture"))) continue;
		MoveSave(Old,To);
		if (HasSave(Old+TEXT("_BeforeDeparture"))) MoveSave(Old+TEXT("_BeforeDeparture"),To+TEXT("_BeforeDeparture"));
		UE_LOG(LogTemp,Display,TEXT("GENESIS the game laid aside is now in place %d"),N);
		return;
	}
}
bool UGenesisSession::SaveTo(int32 N)
{
	if (NoSave) return false;
	const FString To=SlotFile(Slot,N),Before=TEXT("_BeforeDeparture");
	if (N!=SlotNo&&HasSave(To)&&!ReadSave(To,S->Catalog)) WipeSave(To,S->Catalog); // puts what cannot be read aside
	SavePoint();
	if (!Save(true,TEXT(""),N)) return false;
	if (N!=SlotNo) CopySave(SlotFile(Slot,SlotNo)+Before,To+Before);
	return true;
}

void UGenesisSession::OpenSlots()
{
	bSlots=true;TitleConfirm=false;SlotTold.Reset();
	LookAtSlots();
	TitleRow=SlotNo-1;
}
FBox2D UGenesisSession::SlotBox(int32 I,float W) const // a place, or from 16 on the strip in it that goes back to before the choice on the shore
{
	const float X0=Title?700:W/2-624,X1=Title?W-70:W/2+624,Each=(X1-X0-3*14)/4;
	const FVector2D At(X0+(I%4)*(Each+14),204+((I%SlotCount)/4)*178);
	return I<SlotCount?FBox2D(At,At+FVector2D(Each,164)):FBox2D(At+FVector2D(8,126),At+FVector2D(Each-8,156));
}
bool UGenesisSession::HasStrip(int32 I) const {return Title==3&&Shore.IsValidIndex(I)&&Shore[I].bWhole;}
void UGenesisSession::SlotKey(int32 Key)
{
	int32 I=TitleRow%SlotCount;
	bool bStrip=TitleRow>=SlotCount;
	if (Key==9||Key==1) {SlotChoose();return;}
	if (Key==15)
	{
		C->Sound(C->UiBack,.6f);TitleConfirm=false;
		if (bSlots) bSlots=false;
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
	for (int32 I=2*SlotCount-1;I>=0;I--) // the strips lie on the places and come first
		if ((I<SlotCount||HasStrip(I-SlotCount))&&SlotBox(I,W).IsInside(P))
		{
			if (TitleRow!=I) TitleConfirm=false;
			TitleRow=I;SlotChoose();
			return;
		}
	if (Title?X<620:!FBox2D(FVector2D(W/2-672,54),FVector2D(W/2+672,1026)).IsInside(P)) SlotKey(15);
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
	SlotTold.Reset();
	if (bSlots)
	{
		if (Kept[I].bAny&&I+1!=SlotNo&&!Confirmed()) return;
		TitleConfirm=false;
		const bool Good=SaveTo(I+1);
		C->Sound(Good?C->UiSelect:C->UiBack,.6f);
		LookAtSlots();
		SlotTold=Good?FString::Printf(TEXT("Slot %d:   %s"),I+1,*GX("saxlanıldı","saved","kaydedildi")):NoSave?GX("Sınaq rejimi: saxlanmır","Test mode: nothing is saved","Deneme modu: kaydedilmez"):GX("Yaddaş xətası: saxlanmadı","Save failed","Kayıt hatası: kaydedilmedi");
		return;
	}
	if (Title==4) {if (Confirmed()) Play(0,true,I+1);return;}
	if (!(bStrip?Shore:Kept)[I].bWhole) {C->Sound(C->UiBack,.6f);return;} // nothing to load, and the card says why
	if (bStrip&&!Confirmed()) return; // what was played since is written over
	Play(0,false,I+1,bStrip);
}
void UGenesisSession::DrawSlots(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	auto Box=[&](float X,float Y,float Width,float Height,FLinearColor Color){H.DrawRect(Color,X*K,Y*K,Width*K,Height*K);};
	auto Print=[&](const FString& V,float X,float Y,FLinearColor Color,float Size=1.f){H.Text(V,X,Y,Color,Size);};
	const float X0=SlotBox(0,W).Min.X;
	if (bSlots)
	{
		Box(0,0,W,1080,FLinearColor(0,.007f,.011f,.78f));
		Box(W/2-672,54,1344,972,Ink);
		Box(W/2-672,54,1344,4,Copper);
	}
	Print(bSlots?GX("YADDA SAXLA","SAVE GAME","OYUNU KAYDET"):Title==4?GX("YENİ OYUN","NEW GAME","YENİ OYUN"):GX("OYUNU YÜKLƏ","LOAD GAME","OYUNU YÜKLE"),X0,96,Green,.9f);
	Print(bSlots?GX("Hansı slota saxlayaq","Which slot to save in","Hangi slota kaydedelim"):Title==4?GX("16 slotun hamısı doludur","All 16 slots are taken","16 slotun hepsi dolu"):GX("Hansı oyunu açaq","Which game to open","Hangi oyunu açalım"),X0,130,Text,1.7f);
	const FTimespan Zone=FDateTime::Now()-FDateTime::UtcNow();
	for (int32 I=0;I<Kept.Num();I++)
	{
		const auto& G=Kept[I];
		const FBox2D R=SlotBox(I,W);
		const float X=R.Min.X,Y=R.Min.Y,CW=R.GetSize().X,CH=R.GetSize().Y;
		const bool On=TitleRow==I,bPlayed=bSlots&&I+1==SlotNo;
		Box(X,Y,CW,CH,On?Hot:G.bAny?Soft:bSlots?FLinearColor(Soft.R,Soft.G,Soft.B,.4f):Ink);
		Print(FString::Printf(TEXT("%d"),I+1),X+14,Y+8,On?Copper:G.bAny?Text:Muted,1.4f);
		if (G.bWhole)
		{
			Print(FString::Printf(TEXT("%s %d"),*GX("Dövr","Era","Çağ"),G.Era+1),X+60,Y+13,Text,.95f);
			Print(FString::Printf(TEXT("%s %d     %d:%02d"),*GX("Gün","Day","Gün"),FMath::FloorToInt32((G.Time/180+8)/24)+1,int32(G.Time)/3600,int32(G.Time)/60%60),X+14,Y+48,Text,.82f);
			Print((G.When+Zone).ToString(TEXT("%d.%m.%Y  %H:%M")),X+14,Y+74,Muted,.8f);
			if (bPlayed) Print(GX("İndiki oyun","This game","Şimdiki oyun"),X+14,Y+100,Green,.8f);
			else if (G.Mode) Print(G.Mode==1?GX("Sakit","Calm","Sakin"):GX("Çətin","Hard","Zor"),X+14,Y+100,Muted,.8f);
		}
		else Print(G.bAny?GX("Fayl zədələnib","Damaged file","Dosya bozuk"):bPlayed?GX("İndiki oyun","This game","Şimdiki oyun"):GX("Boş","Empty","Boş"),X+14,Y+74,G.bAny?Red:Muted,.85f);
		if (HasStrip(I))
		{
			const FBox2D B=SlotBox(I+SlotCount,W);
			const bool bLit=TitleRow==I+SlotCount;
			Box(B.Min.X,B.Min.Y,B.GetSize().X,B.GetSize().Y,bLit?Copper:Line);
			Print(GX("Seçimdən əvvəl","Before the choice","Seçimden önce"),B.Min.X+8,B.Min.Y+6,bLit?OnEmber:Text,.8f);
		}
		if (On)
		{
			const FLinearColor Rim=TitleConfirm?Red:Copper;
			Box(X,Y,CW,3,Rim);Box(X,Y+CH-3,CW,3,Rim);Box(X,Y,3,CH,Rim);Box(X+CW-3,Y,3,CH,Rim);
		}
	}
	const FString Again=GX("Təsdiq: Enter və ya bir də klik","Enter or another click to confirm","Onay: Enter ya da bir kez daha tıkla");
	const FString Asks=bSlots?GX("buradakı oyunun üstünə yazılacaq.","the game here will be written over.","buradaki oyunun üstüne yazılacak.")
		:Title==4?GX("buradakı oyun silinəcək, yenisi başlayacaq.","the game here will be erased and a new one begins.","buradaki oyun silinecek, yenisi başlayacak.")
		:GX("seçimdən sonra oynadığının üstünə yazılacaq.","what you played since the choice will be written over.","seçimden sonra oynadığının üstüne yazılacak.");
	if (TitleConfirm) Print(FString::Printf(TEXT("Slot %d:   "),TitleRow%SlotCount+1)+Asks+TEXT("   ")+Again,X0,932,Red,.85f);
	else if (!SlotTold.IsEmpty()) Print(SlotTold,X0,932,Green,.95f);
	else Print(bSlots?GX("Oyun özü indiki slota yazılmağa davam edir.","The game itself goes on being written into its own slot.","Oyun kendi slotuna yazılmaya devam eder.")
		:Title==4?GX("Yeni oyun üçün birini seç.","Pick the one the new game may have.","Yeni oyun için birini seç."):FString(),X0,932,Muted,.85f);
	if (bSlots) Print(GX("Oxlar  seç      Enter  saxla      Esc  geri","Arrows  select      Enter  save      Esc  back","Oklar  seç      Enter  kaydet      Esc  geri"),X0,980,Muted,.8f);
}
#undef GX
