// The end of the story. The lamp of the lighthouse is mended and tried in the dark: the friends see it, but not the rocks, for a yellow layer lies over them.
// Once GENESIS runs the layer tears open. At the foot of the tower stands the old test board: whoever cuts the main line there hears what followed the
// silence eight years ago. Then the two tracks of the tape, somebody who speaks for the first time, a boat, and on the shore the choice by which, together
// with the one made before the core, the story has four endings. All of it is in S->Milestones, in this order: LampMended, TestFlash, ClearPass, LampLit,
// Relay, Tracks, Answered, Live, Friends, then Left or Stayed, and End1 to End4. It belongs to the world, not to a player.
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "GenesisCoop.h"
#include "WWCharacter.h"
#include "GenesisPaint.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "WWText.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/LocalFogVolumeComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "Sound/SoundBase.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWEnd
{
	enum : int32 {Mend=12,Flash,Steady,Tape,Begin,Throw,Slide,Speak,Leave,Stay,Inside=36}; // what E means, after the numbers of GenesisSea.cpp, GenesisMine.cpp and GenesisRoad.cpp; Inside: after those of the ship
	const TPair<FName,int32> Parts[]={{"Glass",4},{"Motor",1},{"Cable",10}};
	// Places in the tower, in its own measure: Art/genesis/found/models.json, whose Y and turns have the other sign here.
	const FVector Hinge(344,52,15),Board(-262,0,14),Box(-77,-92,1490),Stand(-118,0,1490); // Stand: free floor in the lamp room, across from the hatch
	constexpr float Swing=83,Silence=4,Tears=75; // degrees the door opens; seconds from the cut to the reserve lamp; seconds the layer takes to go
	constexpr int32 Banks=7;
}
// One of the four endings has been seen; the friends have been heard from, so that he does not think them lost any more.
bool UGenesisSession::EndSeen() const {for (FName K:{FName("End1"),FName("End2"),FName("End3"),FName("End4")}) if (S->Milestones.Contains(K)) return true;return false;}
bool UGenesisSession::News() const {for (FName K:{FName("Answered"),FName("Left"),FName("Stayed")}) if (S->Milestones.Contains(K)) return true;return false;}

// ---- the tower and what stands in it
void UGenesisSession::LayTower()
{
	const auto* Isle=AWWIsland::Of(C);
	const int32 Rock=Isle?Isle->PlaceKind.IndexOfByKey(FName("LampRock")):INDEX_NONE;
	bTower=false;
	if (Rock<0) return;
	const FVector Foot=Land(Isle->PlaceAt[Rock]);
	TowerAt=FTransform(FRotator(0,(-Foot).GetSafeNormal2D().Rotation().Yaw,0),Foot); // as it stands in Tools/island_build.py: its door to the island
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
		if (const UStaticMesh* M=A->GetStaticMeshComponent()->GetStaticMesh();M&&M->GetName()==TEXT("GX_Lighthouse")) {TowerAt=A->GetActorTransform();break;}
	bTower=true;LastTalk=S->Time;
	EndFix();
	auto Put=[&](const TCHAR* What,const FTransform& On,FVector At,bool bSolid)->AStaticMeshActor*
	{
		auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),What,What,What),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Mesh) {UE_LOG(LogTemp,Error,TEXT("GENESIS END no model %s: run Tools/found_import.py"),What);return nullptr;}
		auto* A=Spawn("Cube",On.TransformPosition(At),On.Rotator().Yaw,bSolid);
		A->GetStaticMeshComponent()->SetStaticMesh(Mesh);
		A->SetActorScale3D(FVector::OneVector);
		A->Tags.Add("GenesisTower");
		return A;
	};
	TowerDoor=Put(TEXT("LighthouseDoor"),TowerAt,WWEnd::Hinge,true);
	if (TowerDoor.IsValid()) TowerDoor->GetStaticMeshComponent()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore); // it opens to whoever comes: nobody is pushed by it
	Put(TEXT("RelayBoard"),TowerAt,WWEnd::Board,true);
	const FTransform Desk(TowerAt.GetRotation(),TowerAt.TransformPosition(WWEnd::Board));
	TowerSwitch=Put(TEXT("RelaySwitch"),Desk,FVector(21,0,109),false);
	TowerArm=Put(TEXT("RelayArm"),Desk,FVector(19.6,-8.4,148),false);
	// Their glass, and a small light of their own: the main line on the left, the reserve on the right, and the six.
	BoardGlass.Reset();BoardShine.Reset();
	auto Lamp=[&](const TCHAR* What,FVector At)
	{
		auto* A=Put(What,Desk,At,false);
		auto* Glow=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Signal.M_Signal"));
		UMaterialInstanceDynamic* Skin=nullptr;
		if (A&&Glow)
		{
			auto* M=A->GetStaticMeshComponent();
			const int32 Part=M->GetMaterialSlotNames().IndexOfByPredicate([](FName N){return N.ToString().Contains(TEXT("Glass"));});
			Skin=M->CreateDynamicMaterialInstance(FMath::Max(Part,0),Glow);
		}
		BoardGlass.Add(Skin);
	};
	auto Shine=[&](FVector At,FLinearColor Tint,float Candela)
	{
		auto* A=Spawn("Cube",Desk.TransformPosition(At),0,false);
		A->GetStaticMeshComponent()->SetVisibility(false);
		auto* L=NewObject<UPointLightComponent>(A);
		L->SetMobility(EComponentMobility::Movable);L->SetupAttachment(A->GetRootComponent());
		L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(Candela);L->SetAttenuationRadius(420);L->SetLightColor(Tint);L->SetCastShadows(false);L->SetVisibility(false);
		L->RegisterComponent();
		BoardShine.Add(L);
	};
	Lamp(TEXT("BoardLamp"),FVector(18.6,33,184));Lamp(TEXT("BoardLamp"),FVector(18.6,-33,184));
	for (double Y:{-11.5,-6.9,-2.3,2.3,6.9,11.5}) Lamp(TEXT("CrewLamp"),FVector(16.9,Y,123.4));
	Shine(FVector(34,33,184),FLinearColor(1,.62f,.3f),3);Shine(FVector(34,-33,184),FLinearColor(.45f,1,.6f),3);Shine(FVector(32,0,123.4),FLinearColor(1,.96f,.88f),2.4f);
	BoardWas=-1;SwitchAt=ArmAt=S->Milestones.Contains("Relay")?1:0;
	// The tape that lay under the drive.
	if ((S->Milestones.Contains("TestFlash")||S->Milestones.Contains("ClearPass"))&&!S->Milestones.Contains("RightTape")&&!S->Milestones.Contains("Tracks")) DropTape();
}
void UGenesisSession::DropTape()
{
	if (TapeBox.IsValid()) return;
	TapeBox=Spawn("Cube",TowerAt.TransformPosition(WWEnd::Box+FVector(0,0,2.5)),TowerAt.Rotator().Yaw+24,false);
	TapeBox->SetActorScale3D(FVector(.17,.17,.045));
	Color(TapeBox->GetStaticMeshComponent(),FLinearColor(.2f,.22f,.21f));
}
// A save from before the story had this end. Nothing is taken from it; what it has reached counts, and the rest can be played.
void UGenesisSession::EndFix()
{
	auto& M=S->Milestones;
	const bool bGone=M.Contains("Left")||M.Contains("Stayed");
	if (M.Contains("LampLit")&&!M.Contains("LampMended"))
	{
		M.Add("LampMended");M.Add("TestFlash");M.Add("RightTape");
		if (!bGone&&!M.Contains("Genesis")) M.Add("FlashDue"); // they had come at once: now she says why not yet
		M.Remove("Answered");M.Remove("Friends");
	}
	if (M.Contains("Genesis")&&!M.Contains("ClearPass")) M.Add("ClearPass");
}

// ---- E
bool UGenesisSession::Upstairs(FVector In) const {return In.Z>1450&&In.Z<2100&&In.Size2D()<460;}
bool UGenesisSession::AtBoard(FVector In) const {return In.Z<420&&In.Z>-60&&FVector::DistSquared2D(In,WWEnd::Board+FVector(90,0,0))<170.*170;}
bool UGenesisSession::Dusky() const {const float H=Hour();return H>=18.5f||H<5.4f;}
int32 UGenesisSession::EndKey() const
{
	if (!FGXSignal::Old()) return 0;
	if (!bTower||bTracks||bShore||DarkFor>0||bReturn) return 0;
	auto Is=[&](const TCHAR* K){return S->Milestones.Contains(FName(K));};
	const FVector Me=C->GetActorLocation(),In=TowerAt.InverseTransformPosition(Me);
	if (In.Size2D()>25000) return 0;
	if (Upstairs(In))
	{
		if (In.Size2D()>195) return In.Size2D()<330?WWEnd::Inside:0; // out on the gallery, where a jump may land one: the glass has no door
		if (TapeBox.IsValid()&&FVector::DistSquared2D(TapeBox->GetActorLocation(),Me)<260.*260) return WWEnd::Tape;
		if (!Is(TEXT("LampMended"))) return WWEnd::Mend;
		if (Is(TEXT("LampLit"))) return 0;
		return Is(TEXT("ClearPass"))?WWEnd::Steady:Is(TEXT("TestFlash"))?0:WWEnd::Flash;
	}
	if (EndSeen()) return 0;
	if (Is(TEXT("Tracks"))&&!Is(TEXT("Answered"))) return Voice<=0&&In.Size2D()<6000?WWEnd::Speak:0;
	if (AtBoard(In)&&Is(TEXT("LampLit"))&&Is(TEXT("ClearPass")))
	{
		if (!Is(TEXT("Relay"))) return Trial==0?WWEnd::Begin:Trial==2?WWEnd::Throw:0;
		if (!Is(TEXT("Tracks"))) return Voice>0||Trial==3||!Is(TEXT("RightTape"))?0:WWEnd::Slide;
	}
	// On the shore: by the boat, or turned back to the lighthouse. Either way both are offered, and the feet only say which of them is on top (ShoreKey).
	if (Is(TEXT("Friends"))&&S->Seen.Contains("ShoreSaid")&&Voice<=0&&Friends.IsValid()&&Coming>=1&&!Aboard)
	{
		const double Off=FVector::Dist2D(Friends->GetActorLocation(),Me);
		if (Off<1200) return WWEnd::Leave;
		if (Off<3600&&In.Size2D()>520&&(C->GetControlRotation().Vector().GetSafeNormal2D()|(TowerAt.GetLocation()-Me).GetSafeNormal2D())>.82) return WWEnd::Stay;
	}
	return 0;
}
FString UGenesisSession::EndSays(int32 What) const
{
	switch (What)
	{
		case WWEnd::Mend:
		{
			FString Need;
			for (const auto& N:WWEnd::Parts) Need+=FString::Printf(TEXT("    %s %d/%d"),*Name(N.Key),FMath::Min(C->Inventory->CountOf(N.Key),N.Value),N.Value);
			return GX("    /    Lampanı düzəlt","    /    Mend the lamp","    /    Lambayı onar")+Need;
		}
		case WWEnd::Flash: return Dusky()?GX("    /    İşığı sına","    /    Try the light","    /    Işığı dene"):GX("    /    Qaranlığı gözlə və sına","    /    Wait for dark and test it","    /    Karanlığı bekle ve dene");
		case WWEnd::Steady: return GX("    /    Qərb işığını yandır","    /    Light the west light","    /    Batı ışığını yak");
		case WWEnd::Tape: return GX("    /    Lent qutusu:   QAYIT • sağ kanal","    /    A tape box:   RETURN • right channel","    /    Bant kutusu:   DÖN • sağ kanal");
		case WWEnd::Begin: return GX("    /    Köhnə sınağı bərpa et","    /    Resume the old test","    /    Eski testi sürdür");
		case WWEnd::Throw: return GX("    /    Əsas xətti ayır","    /    Cut the main line","    /    Ana hattı ayır");
		case WWEnd::Slide: return GX("    /    Lentin iki kanalını üst-üstə qoy","    /    Lay the two tracks of the tape over each other","    /    Bandın iki kanalını üst üste koy");
		case WWEnd::Speak: return GX("    /    Danış","    /    Speak","    /    Konuş")+GX("          Sol düymə    /    Metala vur","          Left button    /    Knock on the metal","          Sol tuş    /    Metale vur");
		case WWEnd::Leave: case WWEnd::Stay: return GX("    /    Onlarla qayıt, ya da hələlik adada qal","    /    Go back with them, or stay on the island for now","    /    Onlarla dön ya da şimdilik adada kal");
		case WWEnd::Inside: return GX("    /    Lampa otağına keç","    /    Back into the lamp room","    /    Lamba odasına geç");
		default: return FString();
	}
}
void UGenesisSession::EndUse(int32 What)
{
	auto& M=S->Milestones;
	switch (What)
	{
		case WWEnd::Mend:
			for (const auto& N:WWEnd::Parts) if (C->Inventory->CountOf(N.Key)<N.Value) {Feedback(GX("Şüşəsi sınıb, dişliləri duz bağlayıb. Lazımdır:","A pane is broken and salt sits in the gears. It needs:","Camı kırık, dişlileri tuz tutmuş. Gerekenler:")+EndSays(What).RightChop(GX("    /    Lampanı düzəlt","    /    Mend the lamp","    /    Lambayı onar").Len()));ToastTime=6;return;}
			for (const auto& N:WWEnd::Parts) C->Inventory->Add(N.Key,-N.Value);
			M.Add("LampMended");C->Jolt(1.5f);C->Sound(C->ForgeSounds,1.f);
			Feedback(M.Contains("ClearPass")?GX("Lampa hazırdır","The lamp is ready","Lamba hazır"):GX("Lampa hazırdır. Qaranlıqda sına","The lamp is ready. Try it in the dark","Lamba hazır. Karanlıkta dene"));ToastTime=5;
			Checkpoint();Save();break;
		case WWEnd::Flash: SelfBreak(.5f);DarkFor=1.5f;DarkDo=1;C->Sound(C->PickSounds,.5f);break;
		case WWEnd::Steady:
			M.Add("LampLit");C->Jolt(2);C->Sound(C->ForgeSounds,1.f);
			Feedback(GX("Qərb işığı yanır. Aşağıda köhnə sınaq lövhəsi də oyandı","The west light burns. Below, the old test board has woken too","Batı ışığı yanıyor. Aşağıdaki eski test panosu da uyandı"));ToastTime=8;
			Checkpoint();Save();break;
		case WWEnd::Tape:
			M.AddUnique("RightTape");if (TapeBox.IsValid()) TapeBox->Destroy();TapeBox.Reset();
			C->Sound(C->PickSounds,.7f);Feedback(GX("QAYIT • sağ kanal.   İki ox əks istiqamətlərə baxır","RETURN • right channel.   Two arrows point opposite ways","DÖN • sağ kanal.   İki ok ters yönlere bakıyor"));ToastTime=7;
			Save();break;
		case WWEnd::Begin: Trial=1;TrialFor=0;Air(TEXT("scene.knock"));C->Sound(C->PickSounds,.5f);break;
		case WWEnd::Throw: Hush();Trial=3;TrialFor=0;C->Jolt(1.2f);C->Sound(C->ForgeSounds,.8f);break;
		case WWEnd::Slide: bTracks=true;TrackOff=-.64f;TrackFor=TrackBeat=0;C->GetCharacterMovement()->StopMovementImmediately();C->Sound(C->UiSelect,.5f);break;
		case WWEnd::Speak: Answer(true);break;
		case WWEnd::Leave: case WWEnd::Stay:
			bShore=true;bSure=false;Sure=What==WWEnd::Leave?0:1;C->GetCharacterMovement()->StopMovementImmediately();C->Sound(C->UiSelect,.5f);break;
		case WWEnd::Inside:
			C->GetCharacterMovement()->StopMovementImmediately();
			C->SetActorLocation(TowerAt.TransformPosition(WWEnd::Stand)+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),false,nullptr,ETeleportType::TeleportPhysics);
			C->Sound(C->PickSounds,.4f);break;
		default: break;
	}
}
// With them, or here: until it is dark, and then the film. With two, both have picked the same (FGXCoop::Agree).
void UGenesisSession::Depart(bool bLeave)
{
	auto& M=S->Milestones;
	Save(true,TEXT("_BeforeDeparture"));
	M.Remove("Going");M.Remove("Staying");M.Add(bLeave?FName("Going"):FName("Staying"));
	SelfBreak(.5f);DarkFor=1.8f;DarkDo=2;C->Sound(C->UiSelect,.6f); // no word about concrete under the first picture
}
// The choice on the shore: go, stay, or let the boat wait a little (once). What was picked is said in full and asked for once more; only E or Enter,
// and not in the same moment, makes it final.
bool UGenesisSession::ShoreKey(int32 Key)
{
	if (!bShore) return false;
	const int32 Choices=S->Seen.Contains("WaitSaid")?2:3;
	if (bSure)
	{
		if (Key==1||Key==9) {if (SureFor<=0) {bShore=bSure=false;if (FGXCoop::Get().Agree("Boat",Sure==1)) Depart(Sure==0);}}
		else if (Key==2||Key==10||Key==15) {bSure=false;C->Sound(C->UiBack,.4f);}
	}
	else if (Key==11||Key==12) {Sure=(Sure+(Key==11?Choices-1:1))%Choices;C->Sound(C->UiMove,.3f);}
	else if (Key==1||Key==9||Key==20)
	{
		if (Sure<2) {bSure=true;SureFor=.6f;C->Sound(C->UiMove,.6f);return true;}
		bShore=false;S->Seen.Add("WaitSaid");
		Air(S->LastFire>0||S->Milestones.Contains("Campfire")?TEXT("scene.wait"):TEXT("scene.wait_cold"));
	}
	else if (Key==2||Key==10||Key==15) {bShore=false;C->Sound(C->UiBack,.4f);}
	return true;
}
// The left button, where it means something here: a knock for an answer. False: it is a blow like any other.
bool UGenesisSession::EndKnock()
{
	if (IsModal()||bNote||bMap||C->bBuild||EndKey()!=WWEnd::Speak) return false;
	Answer(false);
	return true;
}
void UGenesisSession::Answer(bool bVoice)
{
	S->Milestones.AddUnique("Answered");
	Air(bVoice?TEXT("scene.voice"):TEXT("scene.knocked"));
	Save();
}

// ---- the two tracks: the right one is pushed over the left by hand. It comes a little nearer by itself after a while; the player says when it is done.
bool UGenesisSession::TrackKey(int32 Key)
{
	if (!bTracks) return false;
	const float Was=TrackOff;
	if (Key==10||Key==12) TrackOff-=.03f;
	else if (Key==3||Key==11) TrackOff+=.03f;
	else if (Key==1||Key==9||Key==20)
	{
		if (FMath::Abs(TrackOff)>.035f) {C->Sound(C->UiBack,.5f);return true;}
		bTracks=false;S->Milestones.AddUnique("Tracks");
		C->Sound(C->UiSelect,.8f);Air(TEXT("scene.right"));Save();
	}
	else if (Key==15) {bTracks=false;C->Sound(C->UiBack,.4f);}
	TrackOff=FMath::Clamp(TrackOff,-1.f,1.f);
	if (Was!=TrackOff) C->Sound(C->UiMove,.3f);
	return true;
}
void UGenesisSession::DrawEnd(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	auto Box=[&](float X,float Y,float A,float B,FLinearColor Tint){H.DrawRect(Tint,X*K,Y*K,A*K,B*K);};
	DrawAfter(H,W);
	if (bTracks)
	{
		const float X=W/2-460,Y=330;
		FGXPaint P(H,W,K);
		Box(X,Y,920,330,GXC::Panel);Box(X,Y,4,330,Copper);
		P.Write(GX("İlk zərbələri üst-üstə gətir","Bring the first knocks together","İlk vuruşları üst üste getir"),X+28,Y+34,32,Text,TEXT("SemiBold"));
		P.Write(GX("Qayıt, sağ kanal","Return, right channel","Dön, sağ kanal"),X+28,Y+68,18,GXC::Smoky);
		const bool bGood=FMath::Abs(TrackOff)<=.035f;
		// A track: the hiss of the tape, and in it two quick knocks and one apart.
		auto Row=[&](float Top,float Off,FLinearColor Tint)
		{
			Box(X+28,Top+38,864,1,Line);
			for (int32 I=0;I<216;I++)
			{
				const float T=I/216.f-Off*.42f;
				float High=T<0||T>1?0:3+5*FMath::Abs(FMath::Sin(T*431)*FMath::Sin(T*97+1.3f));
				for (float Hit:{.32f,.39f,.63f}) if (T>=Hit) High+=34*FMath::Exp(-(T-Hit)*62);
				if (High>0) Box(X+28+4*I,Top+38-High,2.4f,2*High,Tint);
			}
		};
		Row(Y+92,0,Muted);Row(Y+176,TrackOff,bGood?Green:Copper);
		P.Write(GX("Sol","Left","Sol"),X+28,Y+100,16,GXC::Smoky);P.Write(GX("Sağ","Right","Sağ"),X+28,Y+184,16,GXC::Smoky);
		float KX=X+28;
		if (bGood) {KX+=P.Cap(WWKeySays("Take"),KX,Y+294)+10;P.Write(GX("Birləşdir","Join them","Birleştir"),KX,Y+294,20,Green);}
		else
		{
			KX+=P.Cap(WWKeySays("Left"),KX,Y+294)+8;KX+=P.Cap(WWKeySays("Right"),KX,Y+294)+10;
			P.Write(GX("və ya siçan təkəri: sağ kanalı çək","or the wheel: slide the right channel","ya da fare tekerleği: sağ kanalı kaydır"),KX,Y+294,20,Text);
		}
	}
	if (bShore)
	{
		const int32 Choices=S->Seen.Contains("WaitSaid")?2:3;
		const float High=bSure?(Dusky()?196.f:226.f):118.f+76*Choices,X=W/2-430,Y=880-High;
		FGXPaint P(H,W,K);
		Box(X,Y,860,High,GXC::Panel);Box(X,Y,4,High,Copper);
		float KX=X+28;
		const float Foot=Y+High-34;
		auto Key=[&](const FString& On,const FString& Does){KX+=P.Cap(On,KX,Foot)+(Does.IsEmpty()?8:10);if (!Does.IsEmpty()) KX+=P.Write(Does,KX,Foot,18,Text)+30;};
		if (bSure)
		{
			P.Write(Sure==0?GX("Onlarla qayıdıram","I am going back with them","Onlarla dönüyorum"):GX("Hələlik adada qalıram","I am staying on the island for now","Şimdilik adada kalıyorum"),X+28,Y+42,40,Text,TEXT("SemiBold"));
			P.Write(GX("Hekayə bu seçimlə bitir. Ondan sonra ada yenə sənindir.","The story ends with this choice. After it the island is still yours.","Hikâye bu seçimle biter. Ondan sonra ada yine senin."),X+28,Y+88,20,GXC::Smoky);
			if (!Dusky()) P.Write(GX("Qayıq qaranlıqda yola düşür: axşama kimi gözləyəcəksən.","The boat leaves in the dark: you will wait for evening.","Tekne karanlıkta yola çıkar: akşama kadar bekleyeceksin."),X+28,Y+118,20,GXC::Smoky);
			Key(WWKeySays("Take"),GX("Təsdiqlə","Confirm","Onayla"));Key(TEXT("Esc"),GX("Hələ yox","Not yet","Henüz değil"));
		}
		else
		{
			P.Write(GX("Qayıq gözləyir","The boat is waiting","Tekne bekliyor"),X+28,Y+30,28,Text,TEXT("SemiBold"));
			const FString What[]={GX("Onlarla qayıt","Go back with them","Onlarla dön"),GX("Hələlik adada qal","Stay on the island for now","Şimdilik adada kal"),GX("Bir az gözlə","Wait a little","Biraz bekle")};
			const FString More[]={GX("Cavidan və Nigarla birlikdə evə","Home, together with Javidan and Nigar","Cavidan ve Nigar'la birlikte eve"),GX("Onlar gedir, işıq səninlə qalır","They leave, the light stays with you","Onlar gider, ışık seninle kalır"),GX("Qayıq hələ tələsmir","The boat is in no hurry yet","Teknenin henüz acelesi yok")};
			for (int32 I=0;I<Choices;I++)
			{
				const float Top=Y+54+76*I;
				if (I==Sure) {Box(X+16,Top,828,68,GXC::Glow);Box(X+16,Top,4,68,Copper);}
				P.Write(What[I],X+40,Top+23,28,I==Sure?FLinearColor::White:Hex(0xC3CECD),TEXT("SemiBold"));P.Write(More[I],X+40,Top+50,18,GXC::Smoky);
			}
			Key(WWKeySays("Forward"),FString());Key(WWKeySays("Back"),GX("Seç","Choose","Seç"));Key(WWKeySays("Take"),GX("Davam","Go on","Devam"));Key(TEXT("Esc"),GX("Geri","Back","Geri"));
		}
	}
	const float Dark=bReturn?1.f:DarkFor<=0?0.f:DarkDo?FMath::Clamp((1.5f-DarkFor)/.8f,0.f,1.f):FMath::Clamp(DarkFor/.5f,0.f,1.f);
	if (Dark>0) Box(0,0,W,1080,FLinearColor(0,0,0,Dark));
	if (bReturn)
	{
		FGXPaint(H,W,K).Write(GX("İşığı söndürmə","Keep the light on","Işığı söndürme"),W/2,470,72,Text,TEXT("Bold"),1);
		FGXPaint P(H,W,K);
		const FString Back=GX("Adaya qayıt","Return to the island","Adaya dön"),On=WWKeySays("Take");
		if (S->Milestones.Contains("Left")) P.Write(GX("Bir müddət sonra","Some time later","Bir süre sonra"),W/2,528,22,GXC::Smoky,nullptr,1); // he sailed away with them, and stands here again
		const float X=W/2-(FMath::Max(32.f,P.Long(On,19.2f,TEXT("SemiBold"))+18)+12+P.Long(Back,24))/2;
		P.Write(Back,X+P.Cap(On,X,592)+12,592,24,Text);
	}
}

// ---- every frame
void UGenesisSession::TowerTick(float Dt)
{
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||!bTower) return;
	auto& M=S->Milestones;
	const FVector Me=C->GetActorLocation(),In=TowerAt.InverseTransformPosition(Me);
	const bool bNear=In.Size2D()<8000;
	ClearFor=FMath::Max(0.f,ClearFor-Dt);SureFor=FMath::Max(0.f,SureFor-Dt);
	if (DarkFor>0)
	{
		DarkFor=FMath::Max(0.f,DarkFor-Dt);
		if (DarkDo&&DarkFor<=.5f) {const int32 What=DarkDo;DarkDo=0;AtDark(What);return;}
	}
	if (!FGXSignal::Old())
	{
		Layer(0);
		if (!TowerDoor.IsValid()) return;
		const float Want=S->Milestones.Contains("S.end")&&In.Size2D()<700&&In.Z<700?1.f:0.f; // bolted from inside, until all of it has been told
		TowerDoor->GetStaticMeshComponent()->SetCollisionResponseToChannel(ECC_Pawn,Want>0?ECR_Ignore:ECR_Block);
		if (TowerOpen==Want) return;
		TowerOpen=FMath::FInterpConstantTo(TowerOpen,Want,Dt,1.2f);
		TowerDoor->SetActorRotation(FRotator(0,TowerAt.Rotator().Yaw-WWEnd::Swing*FMath::SmoothStep(0.f,1.f,TowerOpen),0));
		return;
	}
	// GENESIS has been answered, and has introduced itself: the layer over the reef tears, and the archive opens at the test that was never finished.
	if (M.Contains("Genesis")&&!M.Contains("ClearPass")&&Finale<=0&&Voice<=0&&!IsModal()&&(NoSave||S->Heard>UGenesisSave::LastEra+1))
	{
		M.Add("ClearPass");S->Seen.AddUnique("LampRock");Tear=WWEnd::Tears;
		if (!M.Contains("RightTape")&&!M.Contains("Tracks")) DropTape(); // for whoever never tried the lamp before
		Air(TEXT("scene.resume"));
		Feedback(GX("Qərb işığını sabitləşdir.   Pusulada:   ","Steady the west light.   On the compass:   ","Batı ışığını sabitle.   Pusulada:   ")+PlaceName("LampRock"));ToastTime=10;
		Save();
	}
	Tear=FMath::Max(0.f,Tear-Dt);
	Layer(!M.Contains("ClearPass")?1.f:Tear/WWEnd::Tears);
	if (M.Contains("FlashDue")&&Voice<=0&&!IsModal()&&S->Time-LastTalk>20) {M.Remove("FlashDue");Air(TEXT("scene.flash"));}
	if (Voice>0) LastTalk=S->Time;
	if (TowerDoor.IsValid())
	{
		const float Want=In.Size2D()<700&&In.Z<700?1.f:0.f;
		if (TowerOpen!=Want)
		{
			if (bNear&&(TowerOpen<=0||TowerOpen>=1)) C->Sound(C->PickSounds,.3f);
			TowerOpen=FMath::FInterpConstantTo(TowerOpen,Want,Dt,1.2f);
			TowerDoor->SetActorRotation(FRotator(0,TowerAt.Rotator().Yaw-WWEnd::Swing*FMath::SmoothStep(0.f,1.f,TowerOpen),0));
		}
	}
	if (Upstairs(In)&&!M.Contains("LampMended")&&S->Era<5&&!S->Seen.Contains("Call.early_lamp")&&Voice<=0) {S->Seen.Add("Call.early_lamp");Air(TEXT("scene.early_lamp"));}

	// ---- the old test. The tape waits before the order as long as it is let; the hand cuts the line, and four seconds later the way was open.
	if (Trial==1||Trial==2)
	{
		if (!bNear||In.Size2D()>2500) {Trial=0;Hush();}
		else if (Trial==1&&Voice<=0) {Trial=2;Air(TEXT("scene.order"));}
	}
	else if (Trial==3)
	{
		const float Was=TrialFor;
		TrialFor+=Dt;
		if (Was<.3f&&TrialFor>=.3f) Stillness(true); // the blow of the switch, then nothing at all
		if (Was<WWEnd::Silence&&TrialFor>=WWEnd::Silence)
		{
			Stillness(false);
			if (auto* Clank=Spoken(TEXT("Tale"),TEXT("knock_one"))) UGameplayStatics::PlaySound2D(C,Clank,.9f*WWFx,.7f);
			C->Sound(C->ForgeSounds,.7f);C->Jolt(1);
			M.AddUnique("Relay");Save();
		}
		if (Was<6.2f&&TrialFor>=6.2f) {Trial=0;Air(TEXT("scene.relay"));}
	}
	const bool bRelay=M.Contains("Relay"),bPower=M.Contains("LampLit")&&M.Contains("ClearPass");
	const int32 Lit1=!bPower?0:bRelay?2|4:Trial==3?0:1;
	if (Lit1!=BoardWas)
	{
		BoardWas=Lit1;
		for (int32 I=0;I<BoardGlass.Num();I++) if (BoardGlass[I])
		{
			const bool bOn=(Lit1&(I==0?1:I==1?2:4))!=0;
			BoardGlass[I]->SetVectorParameterValue("Color",!bOn?FLinearColor(.03f,.032f,.03f):I==0?FLinearColor(3,1.7f,.7f):I==1?FLinearColor(.9f,3,1.3f):FLinearColor(3,2.9f,2.6f));
		}
		for (int32 I=0;I<BoardShine.Num();I++) if (BoardShine[I]) BoardShine[I]->SetVisibility((Lit1&(1<<I))!=0);
	}
	if (const float Want=bRelay||Trial==3?1.f:0.f;TowerSwitch.IsValid()&&(SwitchAt!=Want||SwitchShown<0))
	{
		SwitchShown=SwitchAt=FMath::FInterpConstantTo(SwitchAt,Want,Dt,7.f);
		TowerSwitch->SetActorRotation(FRotator(0,TowerAt.Rotator().Yaw+80*SwitchAt,0));
	}
	if (const float Want=bRelay?1.f:0.f;TowerArm.IsValid()&&(ArmAt!=Want||ArmShown<0))
	{
		ArmShown=ArmAt=FMath::FInterpConstantTo(ArmAt,Want,Dt,5.f);
		TowerArm->SetActorRotation(TowerAt.GetRotation()*FRotator(0,0,-6*ArmAt).Quaternion());
	}

	if (bShore)
	{
		if (!Friends.IsValid()||!Alive()) bShore=bSure=false;
		else if (const auto* PC=Cast<APlayerController>(C->GetController());PC&&!bSure)
		{
			if (PC->WasInputKeyJustPressed(WWKey("Forward"))) ShoreKey(11);
			if (PC->WasInputKeyJustPressed(WWKey("Back"))) ShoreKey(12);
		}
	}

	// ---- the tracks, by ear too: the same knock from both, as far apart as they are
	if (bTracks)
	{
		TrackFor+=Dt;
		if (const auto* PC=Cast<APlayerController>(C->GetController())) TrackOff=FMath::Clamp(TrackOff+Dt*.4f*(float(PC->IsInputKeyDown(WWKey("Right")))-float(PC->IsInputKeyDown(WWKey("Left")))),-1.f,1.f);
		if (TrackFor>25&&FMath::Abs(TrackOff)>.02f) TrackOff=FMath::FInterpConstantTo(TrackOff,0.f,Dt,.05f);
		const float Was=TrackBeat;
		TrackBeat+=Dt;
		auto Hit=[&](float At){if (Was<At&&TrackBeat>=At) if (auto* Knock1=Spoken(TEXT("Tale"),TEXT("knock_one"))) UGameplayStatics::PlaySound2D(C,Knock1,.35f*WWFx);};
		Hit(.4f);Hit(.42f+.6f*FMath::Abs(TrackOff));
		if (TrackBeat>2.4f) TrackBeat=0;
	}
	if (M.Contains("Answered")&&!M.Contains("Live")&&Voice<=0&&bNear) {M.Add("Live");Air(TEXT("scene.live"));Save();}
	if (M.Contains("Friends")&&!EndSeen()&&!S->Seen.Contains("ShoreSaid")&&Friends.IsValid()&&Coming>=1&&Voice<=0&&FVector::DistSquared2D(Friends->GetActorLocation(),Me)<2400.*2400)
	{
		S->Seen.Add("ShoreSaid");
		Air(M.Contains("Boot")?TEXT("scene.shore_boot"):TEXT("scene.shore"));
	}
}
void UGenesisSession::Stillness(bool bOn) {FApp::SetVolumeMultiplier(bOn?0.f:UWWUserSettings::Get()->MasterVolume);}
// The yellow layer over the reef: banks of low fog where the boat has to come through. Left1: how much of it is still there; they go one after another.
void UGenesisSession::Layer(float Left1)
{
	const bool bSeen=Left1>0&&FVector::DistSquared2D(C->GetActorLocation(),TowerAt.GetLocation())<90000.*90000;
	if (!bSeen)
	{
		for (const auto& A:LayerBanks) if (A.IsValid()) A->Destroy();
		LayerBanks.Reset();
		return;
	}
	const FVector Out=BoatWay(),Side(-Out.Y,Out.X,0);
	if (LayerBanks.IsEmpty())
	{
		for (int32 I=0;I<WWEnd::Banks;I++)
		{
			FVector P=TowerAt.GetLocation()+Out*(7000+4300*I)+Side*((I%2?1:-1)*3600);
			double Level=0,Deep=0;
			if (Afloat(P,Level,Deep)) P.Z=Level;
			auto* A=C->GetWorld()->SpawnActor<AActor>();
			auto* Bank=NewObject<ULocalFogVolumeComponent>(A);
			Bank->SetMobility(EComponentMobility::Movable);
			A->SetRootComponent(Bank);
			Bank->SetWorldLocation(P);Bank->SetWorldScale3D(FVector(13.));
			Bank->FogAlbedo=FLinearColor(.86f,.7f,.34f);Bank->FogPhaseG=.35f;
			Bank->RadialFogExtinction=0;Bank->HeightFogExtinction=1;Bank->HeightFogFalloff=5000;Bank->HeightFogOffset=0;
			Bank->RegisterComponent();
			LayerBanks.Add(A);
		}
		LayerWas=-1;
	}
	if (FMath::Abs(LayerWas-Left1)<.004f) return;
	LayerWas=Left1;
	for (int32 I=0;I<LayerBanks.Num();I++) if (auto* A=LayerBanks[I].Get()) if (auto* Bank=A->FindComponentByClass<ULocalFogVolumeComponent>())
	{
		Bank->HeightFogExtinction=FMath::SmoothStep(0.f,1.f,FMath::Clamp(Left1*WWEnd::Banks-I,0.f,1.f));
		Bank->MarkRenderStateDirty();
	}
}

// ---- the dark, and what happens in it
// The hours go by as in sleep: the factory works through them.
void UGenesisSession::PassTo(float At)
{
	const float Seconds=FMath::Fmod(At-Hour()+24.f,24.f)*180.f;
	const double Start=FPlatformTime::Seconds();
	// ponytail: a factory of thousands would hold the black screen for long, so past two seconds the rest is not worked.
	for (int32 I=0,N=int32(Seconds*10);I<N&&((I&255)||FPlatformTime::Seconds()-Start<2);I++) S->Simulate(.1f);
	S->Time+=Seconds;
	S->Food=FMath::Max(0.f,S->Food-2*Seconds/180*S->Need());
}
void UGenesisSession::AtDark(int32 What)
{
	auto& M=S->Milestones;
	if (What==1)
	{
		if (!Dusky()) PassTo(20.5f);
		M.AddUnique("TestFlash");S->Notes.AddUnique("last_call"); // she has seen the light: the call that asks for it is not needed any more
		DropTape();
		Checkpoint();Save();
		PlayFilm("Light");
	}
	else if (What==2)
	{
		// The world is what it will be the morning after, and saved, before the film begins: whoever leaves the game in the middle of it loses nothing.
		const bool bLeave=M.Contains("Going");
		M.Remove("Going");M.Remove("Staying");M.Remove("Left");M.Remove("Stayed");
		M.Add(bLeave?FName("Left"):FName("Stayed"));
		const FName End(*FString::Printf(TEXT("End%d"),(bLeave?0:2)+(S->Path==2?2:1)));
		M.AddUnique(End);
		PassTo(8);
		if (Friends.IsValid()) Friends->Destroy();
		Friends.Reset();Coming=0;Aboard=false;Hush();
		if (C->GetCharacterMovement()->MovementMode==MOVE_None) C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		C->SetActorLocation(WakeAt(Land(Origin)+FVector(0,0,120)),false,nullptr,ETeleportType::TeleportPhysics);
		C->Health=100;S->Food=FMath::Max(S->Food,50.f);
		SavePoint();Checkpoint();GrowBack();Save();
		PlayFilm(End);
	}
}
void UGenesisSession::PlayFilm(FName Which)
{
	if (NoSave&&!FParse::Param(FCommandLine::Get(),TEXT("gxfilm"))) {FilmOver(Which);return;} // no test sits through it
	Hush();FilmName=Which;bFilm=true;
}
void UGenesisSession::FilmOver(FName Which)
{
	SelfQuiet=C->GetWorld()->GetTimeSeconds()+90; // nothing about the weather or the hour straight after it
	ClearFor=240;DarkFor=.5f;
	if (Which=="Light")
	{
		if (TapeBox.IsValid()) if (auto* PC=C->GetController()) PC->SetControlRotation((TapeBox->GetActorLocation()-C->Camera->GetComponentLocation()).Rotation()); // the last picture of the film
	}
	else bReturn=Which!="End3"; // there the evening goes straight on into the morning
}

// ---- the next step, for the panel of goals; empty while there is none of this story
FString UGenesisSession::EndGoal() const
{
	if (!FGXSignal::Old()) return FString();
	auto Is=[&](const TCHAR* K){return S->Milestones.Contains(FName(K));};
	if (!bTower) return FString();
	if (EndSeen()) return AfterGoal();
	if (!Is(TEXT("ClearPass"))&&!Is(TEXT("Genesis"))&&Is(TEXT("TestFlash")))
		return GX("Gəmi mayakın qabağındakı sarı laydan keçə bilmir. Onu ancaq GENESIS dağıda bilər","The boat cannot get through the yellow layer off the lighthouse. Only GENESIS can break it up","Tekne fenerin önündeki sarı tabakayı geçemiyor. Onu ancak GENESIS dağıtabilir");
	if (!Is(TEXT("ClearPass"))&&!Is(TEXT("Genesis"))&&S->Era<5&&S->Notes.Contains("last_call"))
		return GX("Nigar mayakın işığını gözləyir. Lampa üçün şüşə və mühərrik lazımdır: Elektrik dövrü","Nigar is waiting for the lighthouse. The lamp needs glass and a motor: Electric Age","Nigar fenerin ışığını bekliyor. Lamba için cam ve motor gerek: Elektrik Çağı");
	if (!Is(TEXT("ClearPass"))) return Is(TEXT("Genesis"))||!S->Seen.Contains("LampRock")||S->Era<5?FString():Is(TEXT("LampMended"))?GX("Mayakın işığını qaranlıqda sına","Try the lighthouse lamp in the dark","Fenerin ışığını karanlıkta dene")
		:GX("Mayakın lampasını düzəlt","Mend the lamp of the lighthouse","Fenerin lambasını onar");
	if (Is(TEXT("Left"))||Is(TEXT("Stayed"))) return FString(); // an old save that has had its end: this one waits to be found
	if (!Is(TEXT("LampLit"))) return Is(TEXT("LampMended"))?GX("Qərb işığını sabitləşdir: mayakın başına qalx","Steady the west light: go up to the lamp","Batı ışığını sabitle: fenerin tepesine çık")
		:GX("Qərb işığını sabitləşdir: mayaka 4 şüşə, 1 mühərrik və 10 kabel apar","Steady the west light: bring 4 glass, 1 motor and 10 cable to the lighthouse","Batı ışığını sabitle: fenere 4 cam, 1 motor ve 10 kablo götür");
	if (!Is(TEXT("Relay"))) return GX("Mayakın aşağı mərtəbəsində köhnə sınağı bərpa et","Resume the old test at the foot of the lighthouse","Fenerin alt katında eski testi sürdür");
	if (!Is(TEXT("Tracks"))&&!Is(TEXT("RightTape"))) return GX("Mayakın başındakı lent qutusunu götür","Take the tape box at the top of the lighthouse","Fenerin tepesindeki bant kutusunu al");
	if (!Is(TEXT("Tracks"))) return GX("Sınaq lövhəsində lentin iki kanalını üst-üstə qoy","At the test board, lay the two tracks of the tape over each other","Test panosunda bandın iki kanalını üst üste koy");
	if (!Is(TEXT("Answered"))) return GX("Mayakın yanında ona cavab ver","Answer him, at the lighthouse","Fenerin yanında ona cevap ver");
	if (!Is(TEXT("Friends"))) return GX("Qayıq işığın içindən keçir. Mayakın yanında gözlə","The boat is coming through the light. Wait by the lighthouse","Tekne ışığın içinden geçiyor. Fenerin yanında bekle");
	if (Friends.IsValid()&&Coming>=1&&S->Seen.Contains("ShoreSaid")&&FVector::DistSquared2D(Friends->GetActorLocation(),C->GetActorLocation())<2400.*2400) return GX("Seç: onlarla qayıt, ya da hələlik adada qal","Choose: go back with them, or stay on the island for now","Seç: onlarla dön ya da şimdilik adada kal");
	return GX("Sahilə en, qayığın yanına","Go down to the shore, to the boat","Kıyıya in, teknenin yanına");
}

// dev: -gxshow=board|tracks|lamp2|layer|end1..end4 puts the player where that is to be seen; the films with -gxfilm.
void UGenesisSession::EndShow(const FString& What)
{
#if !UE_BUILD_SHIPPING
	if (!bTower) return;
	auto Go=[&](FVector At,FVector Look1){const FVector P=TowerAt.TransformPosition(At);C->GetCharacterMovement()->StopMovementImmediately();C->SetActorLocation(P+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=C->GetController()) PC->SetControlRotation((TowerAt.TransformPosition(Look1)-P-FVector(0,0,165)).Rotation());};
	for (FName K:{FName("LampMended"),FName("TestFlash"),FName("RightTape")}) S->Milestones.AddUnique(K);
	if (What!=TEXT("layer")) for (FName K:{FName("Genesis"),FName("ClearPass"),FName("LampLit")}) S->Milestones.AddUnique(K);
	if (What==TEXT("board")) Go(FVector(-60,0,14),WWEnd::Board+FVector(20,0,140));
	else if (What==TEXT("tracks")) {S->Milestones.AddUnique("Relay");Go(FVector(-60,0,14),WWEnd::Board+FVector(20,0,140));bTracks=true;TrackOff=-.4f;}
	else if (What==TEXT("lamp2")) Go(WWEnd::Stand,FVector(0,0,1660));
	else if (What==TEXT("layer")) Go(FVector(-300,0,1490),FVector(-9000,0,900));
	else if (What.StartsWith(TEXT("end"))) {S->Path=What==TEXT("end2")||What==TEXT("end4")?2:1;S->Milestones.Add(What==TEXT("end1")||What==TEXT("end2")?FName("Going"):FName("Staying"));AtDark(2);}
	UE_LOG(LogTemp,Display,TEXT("GENESIS END show %s at %s"),*What,*C->GetActorLocation().ToCompactString());
#endif
}
// dev: part of -gxeratest on the island. The whole end by the keys a player presses, once for each of the four endings, and the saves of older versions.
void UGenesisSession::EndTest()
{
#if !UE_BUILD_SHIPPING
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||!bTower) return;
	auto Expect=[&](bool Good,const FString& What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS END ok: %s"),*What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS END FAIL: %s"),*What);}};
	const FVector Here=C->GetActorLocation();
	const auto Bag=C->Inventory->GetStacks();const TArray<FName> Miles=S->Milestones,Read=S->Notes,Seen1=S->Seen;
	const float Clock=S->Time,Ends=Finale;const int32 Way=S->Path,Told1=S->Heard,Age1=S->Era;
	const double Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	auto Go=[&](FVector At){C->SetActorLocation(TowerAt.TransformPosition(At)+FVector(0,0,Half+4),false,nullptr,ETeleportType::TeleportPhysics);};
	auto Pass1=[&](float Seconds){for (int32 I=0;I<int32(Seconds*10);I++) {TowerTick(.1f);if (bTower) LampTick(.1f);S->Time+=.1f;}};
	auto Hour1=[&](float H){S->Time+=FMath::Fmod(H-Hour()+24.f,24.f)*180.f;};
	auto Is=[&](const TCHAR* K){return S->Milestones.Contains(FName(K));};
	Expect(TowerDoor.IsValid()&&TowerSwitch.IsValid()&&TowerArm.IsValid()&&BoardGlass.Num()==8&&!BoardGlass.ContainsByPredicate([](const auto& Skin){return !Skin;}),TEXT("the door, the board, the switch, the relay and eight lamps are in the tower"));
	FHitResult Floor1;FCollisionQueryParams Q(NAME_None,true,C);
	for (const FVector& At:{FVector(-60,0,14),WWEnd::Stand,FVector(230,120,1490)})
	{
		const FVector P=TowerAt.TransformPosition(At);
		const bool bFloor=C->GetWorld()->LineTraceSingleByChannel(Floor1,P+FVector(0,0,90),P-FVector(0,0,90),ECC_Pawn,Q);
		Expect(bFloor&&FMath::Abs(Floor1.ImpactPoint.Z-P.Z)<25,FString::Printf(TEXT("one can stand at %.0f cm in the tower (%.0f off)"),At.Z,bFloor?Floor1.ImpactPoint.Z-P.Z:999.));
	}
	Finale=0;
	for (int32 End=1;End<=4;End++)
	{
		const bool bLeave=End<3;
		S->Milestones.Reset();S->Seen.Remove("ShoreSaid");S->Seen.Remove("WaitSaid");Hush();EraShow=0;Trial=0;bTracks=bReturn=bShore=bSure=false;DarkFor=0;DarkDo=0;Coming=0;SureFor=0;
		if (TapeBox.IsValid()) TapeBox->Destroy();TapeBox.Reset();
		if (Friends.IsValid()) Friends->Destroy();Friends.Reset();
		C->Inventory->SetStacks({});Hour1(12);Go(FVector(230,120,1490));
		Expect(EndKey()==WWEnd::Inside,TEXT("from the gallery there is a way back in"));SeaUse();Expect(TowerAt.InverseTransformPosition(C->GetActorLocation()).Size2D()<150,TEXT("and it leads into the lamp room"));
		if (End<4) // the lamp before GENESIS; in the last round after it
		{
			Expect(EndKey()==WWEnd::Mend,TEXT("the lamp can be mended"));SeaUse();Expect(!Is(TEXT("LampMended")),TEXT("not for nothing"));
			for (const auto& N:WWEnd::Parts) C->Inventory->Add(N.Key,N.Value);
			SeaUse();Expect(Is(TEXT("LampMended"))&&C->Inventory->CountOf("Motor")==0,TEXT("it took its parts"));
			Expect(EndKey()==WWEnd::Flash&&!Dusky(),TEXT("by day it waits for the dark"));SeaUse();Pass1(2);
			Expect(Is(TEXT("TestFlash"))&&!Is(TEXT("LampLit"))&&Dusky(),TEXT("tried in the dark, and out again"));
			Expect(EndKey()==WWEnd::Tape,TEXT("a tape box lies there"));SeaUse();Expect(Is(TEXT("RightTape")),TEXT("and is taken"));
			Hush();Expect(EndKey()==0&&EndGoal().Contains(TEXT("GENESIS")),TEXT("nothing more to do before GENESIS, and the goal says why it is needed"));
		}
		S->Milestones.Add("Genesis");S->Path=End%2?1:2;Hush();Pass1(1);
		Expect(Is(TEXT("ClearPass"))&&Voice>0&&Tear>60,TEXT("the layer tears open"));Pass1(80);Expect(Tear<=0&&LayerBanks.IsEmpty(),TEXT("and is gone"));Hush();
		Go(WWEnd::Stand);
		if (End==4)
		{
			Expect(EndKey()==WWEnd::Tape,TEXT("the tape box lies there for whoever comes after GENESIS too"));SeaUse();
			for (const auto& N:WWEnd::Parts) C->Inventory->Add(N.Key,N.Value);
			SeaUse();
		}
		else Expect(EndGoal().Contains(TEXT("GENESIS"))==false,TEXT("the goal no longer asks for GENESIS"));
		Expect(EndKey()==WWEnd::Steady,TEXT("the light can be made steady"));SeaUse();Expect(Is(TEXT("LampLit")),TEXT("it burns"));
		Go(FVector(-60,0,14));Pass1(.2f);Expect(BoardWas==1,TEXT("the main lamp of the board burns"));
		Expect(EndKey()==WWEnd::Begin,TEXT("the old test can be begun"));SeaUse();Expect(EndKey()==0,TEXT("the tape plays"));
		Hush();Pass1(.2f);Hush();Pass1(300);Expect(EndKey()==WWEnd::Throw&&!Is(TEXT("Relay")),TEXT("it waits five minutes for the hand"));
		SeaUse();Pass1(3.5f);Expect(BoardWas==0&&!Is(TEXT("Relay")),TEXT("silence"));Pass1(1);Expect(BoardWas==6&&Is(TEXT("Relay")),TEXT("in the fourth second the reserve lamp and the six"));
		Pass1(3);Hush();Expect(EndKey()==WWEnd::Slide,TEXT("the two tracks"));SeaUse();Expect(bTracks&&Frozen(),TEXT("lie before the player"));
		TrackKey(1);Expect(bTracks,TEXT("not joined while they are apart"));for (int32 I=0;I<40&&TrackOff<-.015f;I++) TrackKey(3);TrackKey(1);
		Expect(!bTracks&&Is(TEXT("Tracks"))&&Voice>0&&EndKey()==0,TEXT("joined, and heard to the end"));Hush();
		Expect(EndKey()==WWEnd::Speak,TEXT("one can answer"));if (bLeave) SeaUse();else Expect(EndKnock(),TEXT("or knock"));
		Expect(Is(TEXT("Answered")),TEXT("answered"));Hush();Pass1(.2f);Expect(Is(TEXT("Live")),TEXT("he speaks"));Hush();Pass1(100);
		Expect(Friends.IsValid()&&Coming>=1&&Is(TEXT("Friends")),TEXT("the boat comes in"));
		if (!Friends.IsValid()) continue;
		C->SetActorLocation(Friends->GetActorLocation()-BoatWay()*(bLeave?300:1500)+FVector(0,0,120),false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=C->GetController()) PC->SetControlRotation((TowerAt.GetLocation()-C->GetActorLocation()).Rotation());
		Pass1(.2f);Expect(S->Seen.Contains("ShoreSaid")&&EndKey()==0,TEXT("they speak first"));Hush();
		const int32 Want=bLeave?WWEnd::Leave:WWEnd::Stay,Row1=bLeave?0:1;
		Expect(EndKey()==Want,TEXT("then one can choose"));SeaUse();
		Expect(bShore&&Frozen()&&Sure==Row1,TEXT("both ways lie before the player, the nearer one on top"));
		while (Sure!=2) ShoreKey(12);ShoreKey(1);Expect(!bShore&&Voice>0&&!EndSeen(),TEXT("they wait when asked"));Hush();
		SeaUse();ShoreKey(1);ShoreKey(1);Expect(bSure&&!EndSeen()&&DarkFor<=0,TEXT("two quick presses are not enough"));
		ShoreKey(15);Expect(bShore&&!bSure,TEXT("he may think again"));ShoreKey(12);ShoreKey(12);Expect(Sure==Row1,TEXT("and there are two ways now"));
		Hour1(End==1?12:21);ShoreKey(1);Pass1(1);ShoreKey(1);Expect(!bShore,TEXT("said and confirmed"));Pass1(3);
		Expect(Is(*FString::Printf(TEXT("End%d"),End))&&Is(bLeave?TEXT("Left"):TEXT("Stayed"))&&FMath::Abs(Hour()-8)<.2f&&FVector::Dist2D(C->GetActorLocation(),TowerAt.GetLocation())>10000,FString::Printf(TEXT("ending %d, and the island goes on the next morning"),End));
		Expect(bReturn==(End!=3),TEXT("three of them ask before they give the island back"));bReturn=false;Pass1(1);Expect(!Frozen(),TEXT("and one can walk"));
		Go(FVector(-60,0,14));Expect(EndKey()==0&&EndGoal().IsEmpty(),TEXT("nothing asks for it a second time"));
	}
	// Saves of 0.9.0 and before.
	struct FOld{const TCHAR* What;TArray<FName> Has;bool bFlash,bPass,bSaid;};
	const FOld Olds[]={{TEXT("lamp lit"),{"LampLit"},true,false,true},{TEXT("friends waiting"),{"LampLit","Answered","Friends"},true,false,true},{TEXT("left"),{"LampLit","Answered","Friends","Left"},true,false,false},
		{TEXT("stayed, GENESIS awake"),{"LampLit","Answered","Friends","Stayed","Genesis"},true,true,false},{TEXT("GENESIS awake, no lamp"),{"Genesis"},false,true,false}};
	for (const auto& X:Olds)
	{
		S->Milestones=X.Has;EndFix();
		const bool bKept=!X.Has.Contains("Left")||Is(TEXT("Left"));
		Expect(bKept&&Is(TEXT("TestFlash"))==X.bFlash&&Is(TEXT("ClearPass"))==X.bPass&&Is(TEXT("FlashDue"))==X.bSaid&&!Is(TEXT("Answered"))&&(!X.Has.Contains("LampLit")||Is(TEXT("LampLit"))),FString::Printf(TEXT("an old save, %s"),X.What));
	}
	Hush();Finale=Ends;Trial=0;Tear=0;DarkFor=0;bReturn=false;ClearFor=0;
	if (TapeBox.IsValid()) TapeBox->Destroy();TapeBox.Reset();
	S->Milestones=Miles;S->Notes=Read;S->Seen=Seen1;S->Time=Clock;S->Path=Way;S->Heard=Told1;S->Era=Age1;
	C->Inventory->SetStacks(Bag);C->SetActorLocation(Here,false,nullptr,ETeleportType::TeleportPhysics);
#endif
}
#undef GX
