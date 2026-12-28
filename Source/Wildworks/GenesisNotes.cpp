// What Rauf and Nigar left behind: pages in their own hand, read as they are held. First a roof, then the search: each is laid
// when the one before has been read, or when its age has come, and tells where the next may be. The texts and the pages are made by Tools/notes_art.py from Tools/notes.json.
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "GenesisFriends.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Algo/Find.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundWave.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

struct FGXPage{FName Id;const TCHAR* Text[3];}; // Azerbaijani, English, Turkish
static const FGXPage GXPages[]={
#include "GenesisNotes.inl"
};
// Where each lies: from the middle of its place, cm; the ray that finds what is under it begins this high over the land; and which place it leads to.
struct FGXLies{FName Id,Place;FVector2D At;float Over,Lift,Turn;FName Next;TArray<FWWStack> With;};
static const TArray<FGXLies>& GXLies()
{
	static const TArray<FGXLies> List={
		{"orange_canopy","StoneArch",{120,60},1,1,35,"Mast",{{"Rope",4},{"Roast",2}}},               // tied with orange cloth, under the arch
		{"mast","Mast",{-260,-240},150,0,190,"IceStation",{{"Cable",4},{"Copper",10}}},              // on the crate
		{"blue_canopy","IceStation",{38,-86},270,0,95,"LakeHouse",{{"Coal",12},{"Rope",2}}},         // on the table in the wagon, under the window
		{"lake_house","LakeHouse",{-30,332},170,0,100,"Wreck",{{"Roast",2},{"Plank",10}}},           // on the table
		{"davits","Wreck",{-141,-1084},150,0,20,NAME_None,{{"Rope",6},{"Plate",8}}},                 // on the sand under them
		{"transfer","Rig",{464,368},150,.3f,180,NAME_None,{}},                                       // on the table their wages were counted out on, before whoever stands east of it
		{"captain","Wreck",{900,1420},0,0,40,NAME_None,{}},                                          // on the chart table of the ship's bridge: LayBridge
		{"mechanic","ReedHuts",{-170,-330},150,0,25,NAME_None,{}},                                   // on the crate between the huts, the back of a photograph
		{"chart","Plane",{-37,13},62,1,110,"StoneArch",{{"Cable",4},{"Plate",6}}}};                // on the floor, just inside the door
	return List;
}
static const FName GXTrail[]={"orange_canopy","mast","blue_canopy","camp","lake_house","davits"}; // the plane is a find of its own
static const FGXPage* GXPage(FName Id) {for (const auto& P:GXPages) if (P.Id==Id) return &P;return nullptr;}

FName UGenesisSession::NoteOf(const AActor* A) const {return A&&A->Tags.Num()>1&&A->Tags[0]=="Note"?A->Tags[1]:NAME_None;}
// The page she left by a fire, or at the old camp because there was none, begins in another way.
FName UGenesisSession::PageOf(FName Id) const {return Id=="camp"&&S->Seen.Contains("CampCold")?FName("camp_cold"):Id;}
FString UGenesisSession::NoteText(FName Id) const
{
	const auto* P=GXPage(PageOf(Id));
	return P?Tr(P->Text[0],P->Text[1],P->Text[2]):FString();
}
void UGenesisSession::LayNote(FName Id,FVector At,float Turn)
{
	if (!FGXSignal::Old()) return;
	const bool Chart=Id=="chart",Open1=Id=="accounts"||Id=="transfer"; // those two are open sheets, the others lie folded under a stone
	auto* A=Spawn(Id=="camp"||Id=="orange_canopy"?FName("NoteOrange"):FName("Note"),At,Turn,false);
	auto* M=A->GetStaticMeshComponent();
	if (Chart) // the chart itself, folded small
	{
		M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/UI/SM_PaperMap.SM_PaperMap")));
		A->SetActorScale3D(FVector(.46f));
		NoteSkin(M,Id);
	}
	else if (auto* Sheet=Open1?LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/UI/SM_NoteSheet.SM_NoteSheet")):nullptr) {M->SetStaticMesh(Sheet);M->EmptyOverrideMaterials();NoteSkin(M,Id);}
	A->Tags={"Note",Id};
	// Paper is thin: what the eye meets is a small box round it, which nothing else can feel.
	auto* Feel=NewObject<UBoxComponent>(A);
	Feel->SetupAttachment(A->GetRootComponent());
	Feel->SetBoxExtent(FVector(20,20,9)/A->GetActorScale3D().X);
	Feel->SetRelativeLocation(FVector(0,0,5));
	Feel->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Feel->SetCollisionResponseToAllChannels(ECR_Ignore);
	Feel->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
	Feel->SetGenerateOverlapEvents(false);
	Feel->RegisterComponent();
	NotesLaid.Add(A);
}
UMaterialInstanceDynamic* UGenesisSession::NoteSkin(UStaticMeshComponent* M,FName Id)
{
	auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/UI/M_NoteSheet.M_NoteSheet"));
	const FString File=FString::Printf(TEXT("Note_%s%s"),*PageOf(Id).ToString(),*Tr(TEXT("AZ"),TEXT("EN"),TEXT("TR")));
	auto* Page1=LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/UI/%s.%s"),*File,*File));
	if (!Base||!Page1) {UE_LOG(LogTemp,Error,TEXT("GENESIS note %s: no page, run Tools/ui_import.py and map_import.py"),*File);return nullptr;}
	auto* Skin=M->CreateDynamicMaterialInstance(0,Base);
	Skin->SetTextureParameterValue("Page",Page1);
	return Skin;
}
// Once, when the island is furnished.
void UGenesisSession::LayNotes()
{
	if (!FGXSignal::Old()) {LayBridge();return;}
	SearchTick();
	LayTrail(true);
	LayBridge();
	if (!S->CampNote.IsZero()) LayNote("camp",S->CampNote,130);
}
// Nobody looks for anybody before the first morning in a house. An age that has come opens what belongs to it, so nobody is locked out.
bool UGenesisSession::MayLie(FName Id) const
{
	if (!Algo::Find(GXTrail,Id)||S->Notes.Contains(Id)) return true; // what the crew left was there before them
	if (!SearchOn()) return false;
	const bool bIce=S->Notes.Contains("blue_canopy");
	return Id=="blue_canopy"?S->Notes.Contains("mast")||S->Age()>=2:Id=="camp"?bIce||S->Age()>=3:Id=="lake_house"?(bIce&&!S->CampNote.IsZero())||S->Age()>=3
		:Id=="davits"?S->Notes.Contains("lake_house")||S->Age()>=4:true;
}
int32 UGenesisSession::TrailRead() const {int32 N=0;for (FName K:GXTrail) N+=S->Notes.Contains(K);return N;}
void UGenesisSession::SearchTick()
{
	if (S->Ample()) return; // the creative game has no story to follow
	const auto Morning=[](float T){return FMath::FloorToInt32((T/180+2)/24);}; // how many times it has been six
	if (!SearchOn())
	{
		const auto* House=Eras()[1].Goals.FindByPredicate([](const FGXGoal& G){return G.Item=="PlayerHouse";});
		if (S->HouseAt<0&&House&&Reached(*House)>=House->Count) S->HouseAt=S->Time;
		const bool bPage=TrailRead()>0||!S->CampNote.IsZero(); // a save from before this was kept
		if (!WWFriends::Begins(ShortCall(),S->Age(),S->HouseAt>=0,Morning(S->Time)>Morning(S->HouseAt),Morning(S->Time),bPage)) return;
		S->SearchAt=S->Time;
		UE_LOG(LogTemp,Display,TEXT("GENESIS the search begins at %.0f s"),S->Time);
	}
	// The first mark: the orange cloth, once he has had it in clear view by day; after ten minutes without it anyway.
	const auto* Isle=AWWIsland::Of(C);
	const int32 N=Isle?Isle->PlaceKind.Find("ChuteOrange"):INDEX_NONE;
	if (!bPlaced||N==INDEX_NONE||S->Seen.Contains("ChuteOrange")||S->Notes.Contains("orange_canopy")) return;
	const FVector Eye=C->Camera->GetComponentLocation(),Cloth=Isle->PlaceAt[N]+FVector(0,0,500),Way=Cloth-Eye;
	bool bClear=!Night()&&Way.Size()<150000&&(Way.GetSafeNormal()|C->Camera->GetForwardVector())>.86;
	for (double Far=3000;bClear&&Far<Way.Size()-2000;Far+=1000) // the land between; a tree does not hide it for long
	{
		const FVector P=Eye+Way.GetSafeNormal()*Far;
		double Z=0;
		if (Isle->Ground(P.X,P.Y,Z)&&Z>P.Z) bClear=false;
	}
	CanopySeen=bClear?CanopySeen+1:0;
	if (CanopySeen<3&&S->Time-S->SearchAt<600) return;
	S->Seen.Add("ChuteOrange");
	Feedback(GX("Pusulada:   ","On the compass:   ","Pusulada:   ")+PlaceName("ChuteOrange"));ToastTime=7;
}
void UGenesisSession::LayTrail(bool bNow)
{
	if (!FGXSignal::Old()) return;
	const auto* Isle=AWWIsland::Of(C);
	if (Isle) for (const auto& L:GXLies())
	{
		const int32 N=Isle->PlaceKind.Find(L.Place);
		if (N==INDEX_NONE||L.Id=="captain"||!MayLie(L.Id)||NotesLaid.ContainsByPredicate([&](const TWeakObjectPtr<AStaticMeshActor>& W){return W.IsValid()&&W->Tags.Num()>1&&W->Tags[1]==L.Id;})) continue;
		if (!bNow&&FVector::DistSquared2D(Isle->PlaceAt[N],C->GetActorLocation())<9000.*9000) continue; // not while he stands there
		FVector P=Isle->PlaceAt[N]+FVector(L.At,0);
		if (!Isle->Ground(P.X,P.Y,P.Z)) {UE_LOG(LogTemp,Error,TEXT("GENESIS note %s: no ground"),*L.Id.ToString());continue;}
		FHitResult Hit;
		FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
		if (L.Over>1&&C->GetWorld()->LineTraceSingleByChannel(Hit,P+FVector(0,0,L.Over),P-FVector(0,0,30),ECC_Visibility,Q)) P=Hit.ImpactPoint;
		LayNote(L.Id,P+FVector(0,0,L.Lift),L.Turn);
	}
}
// Nigar comes to the camp once, while the player is far off: a page tied with orange cloth beside the fire used last.
bool UGenesisSession::Visit()
{
	if (!S->CampNote.IsZero()||!MayLie("camp")||S->Milestones.Contains("TestFlash")) return false; // by then she has been seen on the water
	const FGXUnit* Fire=S->Units.FindByPredicate([&](const FGXUnit& U){return U.Id==S->LastFire&&U.Kind=="Campfire";});
	const auto* Isle=AWWIsland::Of(C);
	const int32 Old=Fire||S->LastFire>0||!Isle?INDEX_NONE:Isle->PlaceKind.Find("Camp"); // whoever never made a fire is looked for at the old camp
	if (!Fire&&Old==INDEX_NONE) return false;
	const FVector Hearth=Fire?Fire->Pos:Isle->PlaceAt[Old];
	const int32 FireId=Fire?Fire->Id:0;
	if (FVector::DistSquared2D(Hearth,C->GetActorLocation())<25000.*25000) return false;
	FCollisionQueryParams Q;Q.bTraceComplex=true;
	for (double Out=135;Out<900;Out+=70) for (int32 K=0;K<12;K++)
	{
		const FVector P=Land(Hearth+FRotator(0,30*K+Out*.4,0).Vector()*Out);
		if (P.Z<-1000000||FMath::Abs(P.Z-Hearth.Z)>160||InWater(P)) continue;
		if (S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Id!=FireId&&FVector::DistSquared2D(U.Pos,P)<190.*190;})) continue;
		FHitResult Over;
		if (C->GetWorld()->LineTraceSingleByChannel(Over,P+FVector(0,0,400),P+FVector(0,0,14),ECC_Visibility,Q)) continue; // under a roof, in a bush
		S->CampNote=P;
		if (!Fire) S->Seen.AddUnique("CampCold");
		LayNote("camp",P,FMath::FRandRange(0.f,360.f));
		Save();
		return true;
	}
	return false;
}
// Once a second.
void UGenesisSession::NotesTick()
{
	if (!HasMap()||Title||bFilm) return;
	const FVector Me=C->GetActorLocation();
	for (const auto& U:S->Units) if (U.Kind=="Campfire"&&U.Live&&FVector::DistSquared2D(U.Pos,Me)<700.*700)
	{
		S->LastFire=U.Id;
		// In the dark he is told before it goes out, once each time it burns low.
		const float Left=UGenesisSave::Burning(U)/(U.Rained?2:1);
		if (Left>75) LowFire=0;
		else if (Left<50&&LowFire!=U.Id&&(Hour()>=19||Hour()<6)&&ToastTime<=0&&Voice<=0&&!IsModal()) {LowFire=U.Id;Feedback(GX("Ocaq sönür, odun at","The fire is dying, put wood on it","Ateş sönüyor, odun at"));ToastTime=6;}
		break;
	}
	if (!FGXSignal::Old()) return; // nobody is looked for by their letters any more
	SearchTick();
	// The first morning says what it is about, once he is up and has been told nothing else. Who has read a page of theirs knows.
	if (SearchOn()&&!S->Seen.Contains("SearchSaid")&&Sleep<=0&&Intro<=0&&Voice<=0&&ToastTime<=0&&EraShow<=0&&!IsModal()&&(!ShortCall()||C->GetWorld()->GetTimeSeconds()>SelfEnd+1.5))
	{
		S->Seen.Add("SearchSaid");
		bool bKnows=false;for (FName K:GXTrail) bKnows|=S->Notes.Contains(K);
		if (!bKnows)
		{
			Feedback(S->HouseAt>=0&&Hour()>=6&&Hour()<10?GX("Səhər açıldı, heç kim gəlmədi. Nigarla Cavidanı axtar","Morning, and nobody has come. Look for Nigar and Javidan","Sabah oldu, kimse gelmedi. Nigar ile Cavidan'ı ara")
				:GX("Nigarla Cavidanı axtar","Look for Nigar and Javidan","Nigar ile Cavidan'ı ara"));ToastTime=8;
			if (ShortCall()&&UWWUserSettings::Get()->SelfTalk>0) {Air(TEXT("word.search"));FriendAt=C->GetWorld()->GetTimeSeconds();} // his call to them, not one of several
			else Self("lonely");
		}
	}
	// The ages of oil and of computers each have a place that asks a question: it goes on the compass as they begin.
	for (const auto& X:{TPair<int32,FName>(6,FName("Rig")),TPair<int32,FName>(7,FName("ReedHuts"))}) if (S->Era>=X.Key&&!S->Seen.Contains(X.Value)&&ToastTime<=0&&EraShow<=0&&Voice<=0)
	{
		S->Seen.Add(X.Value);
		Feedback(GX("Pusulada:   ","On the compass:   ","Pusulada:   ")+PlaceName(X.Value));ToastTime=7;
		break;
	}
	Visit();
	LayTrail(false);
	if (!S->CampNote.IsZero()&&!S->Notes.Contains("camp")&&!S->Seen.Contains("NoteSaid")&&FVector::DistSquared2D(S->CampNote,Me)<2200.*2200&&ToastTime<=0)
	{
		S->Seen.Add("NoteSaid");
		Feedback(GX("Burada kimsə olub.","Someone was here.","Buraya biri gelmiş."));ToastTime=7;
	}
	// Her canopy hangs there empty; from it the arch can be seen, where she waited.
	if (SearchOn()&&!S->Seen.Contains("StoneArch")) if (const auto* Isle=AWWIsland::Of(C)) if (const int32 N=Isle->PlaceKind.Find("ChuteOrange");N!=INDEX_NONE&&(S->Notes.Contains("chart")||FVector::DistSquared2D(Isle->PlaceAt[N],Me)<1500.*1500))
	{
		S->Seen.Add("StoneArch");
		Feedback(GX("Pusulada:   ","On the compass:   ","Pusulada:   ")+PlaceName("StoneArch"));ToastTime=7;
	}
	if (const auto* Isle=AWWIsland::Of(C);Isle&&Voice<=0&&!S->Seen.Contains("Call.hello")&&S->Seen.Contains("Call.start")) if (const int32 N=Isle->PlaceKind.Find("Camp");N!=INDEX_NONE&&FVector::DistSquared2D(Isle->PlaceAt[N],Me)<1600.*1600)
	{
		S->Seen.Add("Call.hello");Air(TEXT("scene.hello"));
	}
	// Who comes to a place before its story has got there has a word for it all the same.
	if (const auto* Isle=AWWIsland::Of(C);Isle&&Voice<=0) for (const auto& X:{TPair<FName,const TCHAR*>("Wreck",TEXT("early_boat")),TPair<FName,const TCHAR*>("ChuteBlue",TEXT("early_snow"))})
	{
		const FName Said=*(FString(TEXT("Call."))+X.Value);
		const int32 N=Isle->PlaceKind.Find(X.Key);
		if (N==INDEX_NONE||S->Seen.Contains(Said)||(X.Key=="Wreck"?!S->CampNote.IsZero()||S->Notes.Num()>0:S->Seen.Contains("Call.Rauf"))||FVector::DistSquared2D(Isle->PlaceAt[N],Me)>1800.*1800) continue;
		S->Seen.Add(Said);Air(FString(TEXT("scene."))+X.Value);break;
	}
	LayLog();
	FriendsTick();
	Calls();
}
// The page of the night shift, by the door of the observatory, from the day its instruments have current.
void UGenesisSession::LayLog()
{
	if (S->Era<5||!Station.IsValid()||NotesLaid.ContainsByPredicate([](const TWeakObjectPtr<AStaticMeshActor>& W){return W.IsValid()&&W->Tags.Num()>1&&W->Tags[1]=="shift_log";})) return;
	const FTransform Hut=Station->GetActorTransform();
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);Q.AddIgnoredActor(Station.Get());
	for (double Out:{330.,390.,450.}) for (double Side:{0.,70.,-70.,140.,-140.})
	{
		const FVector P=Land(Hut.TransformPosition(FVector(Out,Side,0)));
		FHitResult Wall;
		if (P.Z<-1000000||FMath::Abs(P.Z-Hut.GetLocation().Z)>90||InWater(P)||C->GetWorld()->LineTraceSingleByChannel(Wall,P+FVector(0,0,150),P+FVector(0,0,8),ECC_Visibility,Q)) continue;
		LayNote("shift_log",P+FVector(0,0,1),Hut.Rotator().Yaw+65);
		return;
	}
}
// At the observatory: his own voice of eight years ago, and what he has told nobody.
void UGenesisSession::Confess()
{
	if (!FGXSignal::Old()) return;
	if (S->Era<5&&!S->Recording) {Feedback(GX("Cihazlar cərəyansızdır. Hələ heç nə eşidilmir","The instruments have no current. There is nothing to hear yet","Cihazlarda akım yok. Henüz duyulacak bir şey yok"));return;}
	S->Recording=true;S->Seen.AddUnique("Confession");
	Air(TEXT("scene.confession"));
	Save();
}
// The friends on the receiver, each once. He hears them; they cannot hear him.
bool UGenesisSession::Calls()
{
	if (S->Ample()||(NoSave&&!bNotesTest)||bNote||Voice>0||Intro>0||Sleep>0||IsModal()||C->bMenu||Finale>0||EraShow>0) {CallAt=FMath::Max(CallAt,4.f);return false;}
	auto Once=[&](const TCHAR* Which){const FName Done=*(FString(TEXT("Call."))+Which);if (S->Seen.Contains(Done)) return false;S->Seen.Add(Done);return Air(FString(TEXT("call."))+Which);};
	if (S->Era<=0&&(S->Time<90||!S->Seen.Contains("Call.start")))
	{
		if (!Once(TEXT("start"))) return false;
		S->Seen.AddUnique("Call.half"); // the rest of it waits for the first current: GenesisFriends.cpp
		FriendAt=C->GetWorld()->GetTimeSeconds();
		return true;
	} // later too, if the first minutes were spent in windows
	// The first computer lays the two halves of an old recording over each other, and what was missing from the receiver goes back into it.
	if (S->Milestones.Contains("Computer")&&!S->Seen.Contains("Call.computer"))
	{
		S->Seen.Add("Call.computer");Air(TEXT("scene.computer"));
		Feedback(GX("Qəbuledicinin çatışmayan hissəsi yerinə qoyuldu","The missing part is back in the receiver","Alıcının eksik parçası yerine takıldı"));ToastTime=8;
		Save();return true;
	}
	if (S->Milestones.Contains("TestFlash")) return false; // they have seen the light (GenesisEnd.cpp)
	const auto* Isle=AWWIsland::Of(C);
	auto Place=[&](FName Kind){const int32 N=Isle?Isle->PlaceKind.Find(Kind):INDEX_NONE;return N==INDEX_NONE?FVector(1e9):Isle->PlaceAt[N];};
	// What Rauf left on a tape: where his roof is, or once a wind turbine stands by the mast.
	if (const FVector Mast=Place("Mast");SearchOn()&&(FVector::DistSquared2D(Place("IceStation"),C->GetActorLocation())<4000.*4000
		||((!ShortCall()||S->Age()>2)&&S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind=="Windmill"&&FVector::DistSquared2D(U.Pos,Mast)<15000.*15000;})))) if (Once(TEXT("Rauf"))) return true;
	// All six pages read: a few words from the shore, and the morning after a call from the ship.
	if (S->Notes.Contains("last_call")) return false;
	const bool bLate=S->Milestones.Contains("Genesis")&&!S->Milestones.Contains("LampLit"); // straight to the end without their pages: he hears that they got away before they see his light
	if (!bLate) for (FName K:GXTrail) if (!S->Notes.Contains(K)) return false;
	if ((CallAt-=1)>0) return false;
	if (S->ShipAt<=0&&!bLate) {S->ShipAt=FMath::Max(1.f,S->Time);Air(TEXT("scene.ship"));Save();return true;}
	auto Morning=[](float T){return FMath::FloorToInt32((T/180+2)/24);}; // how many times it has been six
	if (!bLate&&Morning(S->Time)<=Morning(S->ShipAt)) return false;
	S->Notes.Add("last_call");
	S->Seen.AddUnique("LampRock");
	Air(TEXT("call.last_call"));
	Save();
	return true;
}
void UGenesisSession::ReadNote(FName Id)
{
	if (!GXPage(Id)||Frozen()) return;
	if (Algo::Find(GXTrail,Id)) Self("see.note"); // a hand he knows
	bMap=false;bNote=true;NoteId=Id;
	C->Sound(C->PickSounds,.35f);
	// Whoever wrote the page reads it, where it has been spoken.
	if (NoteVoice) NoteVoice->Stop();
	const FString File1=TEXT("Note_")+Id.ToString()+Tr(TEXT("AZ"),TEXT("EN"),TEXT("TR"));
	auto* Wave=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Tale/%s.%s"),*File1,*File1),nullptr,LOAD_NoWarn|LOAD_Quiet);
	NoteVoice=nullptr;NoteWave=Wave;
	if (NoteSheet) {NoteSheet->DestroyComponent();NoteSheet=nullptr;NoteUp=0;}
	if (S->Notes.Contains(Id)) return;
	S->Notes.Add(Id);
	CallAt=20;NoteThen=Id;
	const auto* L=GXLies().FindByPredicate([&](const FGXLies& X){return X.Id==Id;});
	FString Got;
	if (L) for (const auto& T:L->With) if (S->Def(T.Item)) {Stow(T.Item,T.Count);Got+=FString::Printf(TEXT("+%d %s   "),T.Count,*Name(T.Item));}
	const FName Next=Id=="camp"?FName("LakeHouse"):L?L->Next:NAME_None;
	if (!Next.IsNone()&&!S->Seen.Contains(Next)&&(Id!="chart"||SearchOn())) // nothing lies under the arch before he looks for them: NotesTick
	{
		S->Seen.Add(Next);
		Got+=GX("Pusulada:   ","On the compass:   ","Pusulada:   ")+PlaceName(Next);
	}
	if (Id=="filter_key")
	{
		const bool bHut=FilterDoor.IsValid(); // the lever is in the filter house; where that found no ground, the page does it as it once did
		S->Milestones.AddUnique("YellowKey");
		if (!bHut) S->Milestones.AddUnique("FilterKey");
		if (MineRelic.IsValid()) MineRelic->SetActorHiddenInGame(true);
		C->Sound(C->PickSounds,.7f);
		if (!bHut) Got+=GX("Filtrlər iki dəfə çox işləyir","Filters last twice as long","Filtreler iki kat uzun dayanır");
		else if (!S->Milestones.Contains("FilterKey"))
		{
			S->Seen.AddUnique("FilterHouse");
			Got+=GX("Sarı açar səndədir.   Pusulada:   ","You have the yellow key.   On the compass:   ","Sarı anahtar sende.   Pusulada:   ")+PlaceName("FilterHouse");
		}
	}
	if (Id=="chart") Got+=GX("Sahil xətti xəritənə köçürüldü","The coast is copied onto your map","Kıyı çizgisi haritana geçirildi");
	if (!Got.IsEmpty()) {Feedback(Got);ToastTime=9;}
	Save();
}
// Any key that means something else puts the page away.
bool UGenesisSession::NoteKey(int32 Key)
{
	if (!bNote) return false;
	if (Key==14||Key==21) return false; // the frame counter, the lantern to read by
	bNote=false;C->Sound(C->PickSounds,.25f);
	return Key==1||Key==10||Key==15||Key==20;
}
// The page in the hands, next to MapTick.
void UGenesisSession::NoteTick(float Dt)
{
	if (bNote&&(Frozen()||C->bSwim||IsModal()||C->bBuild)) bNote=false;
	if (!bNote) NoteWave=nullptr;
	else if (NoteWave&&C->GetWorld()->GetTimeSeconds()>SelfEnd) {NoteVoice=UGameplayStatics::SpawnSound2D(C,NoteWave,WWTalk,1,0,nullptr,false,false);NoteWave=nullptr;}
	if (!bNote&&NoteVoice) {NoteVoice->FadeOut(.4f,0);NoteVoice=nullptr;}
	if (!bNote&&NoteUp<=0&&!NoteThen.IsNone()&&Voice<=0&&!Frozen()) {Air(TEXT("note.")+NoteThen.ToString());NoteThen=NAME_None;} // the page is down: what he says to it
	NoteUp=FMath::FInterpConstantTo(NoteUp,bNote&&MapUp<=0?1.f:0.f,Dt,3.4f);
	for (const auto& Weak:NotesLaid) if (auto* A=Weak.Get()) if (const bool Gone=NoteUp>0&&A->Tags[1]==NoteId;A->IsHidden()!=Gone) A->SetActorHiddenInGame(Gone); // it is in the hands
	if (NoteUp<=0) {if (NoteSheet&&NoteSheet->IsVisible()) NoteSheet->SetVisibility(false);return;}
	const bool Chart=NoteId=="chart";
	if (!NoteSheet)
	{
		auto* Shape=LoadObject<UStaticMesh>(nullptr,Chart?TEXT("/Game/Genesis/UI/SM_PaperMap.SM_PaperMap"):TEXT("/Game/Genesis/UI/SM_NoteSheet.SM_NoteSheet"));
		if (!Shape) {UE_LOG(LogTemp,Error,TEXT("GENESIS note: no sheet, run Tools/map_import.py"));bNote=false;NoteUp=0;return;}
		NoteSheet=NewObject<UStaticMeshComponent>(C);
		NoteSheet->SetupAttachment(C->Camera);
		NoteSheet->SetStaticMesh(Shape);
		NoteSheet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		NoteSheet->SetCastShadow(false);
		NoteSheet->bReceivesDecals=false;
		NoteSheet->RegisterComponent();
		NoteSkin(NoteSheet,NoteId);
	}
	if (!NoteSheet->IsVisible()) NoteSheet->SetVisibility(true);
	ByDay(NoteSheet);
	const float Up=FMath::SmoothStep(0.f,1.f,NoteUp);
	const FQuat Tilt=FRotationMatrix::MakeFromXZ(FVector(.26,0,.965),FVector(-.965,0,.26)).ToQuat();
	FVector At(Chart?44.f:33.f,0,(Chart?1.5f:0.f)-(Chart?50:30)*(1-Up));
	At+=FVector(0,-C->Sway.X*.35f,C->Sway.Y*.35f+.3f*FMath::Sin(S->Time*2.1f)-.45f*FMath::Abs(FMath::Cos(C->Stride))*FMath::Min(1.f,float(C->GetVelocity().Size2D())/400));
	NoteSheet->SetRelativeTransform(FTransform(FRotator(0,0,.8f*FMath::Sin(S->Time*.9f)).Quaternion()*Tilt,At,FVector::OneVector));
}
// Part of -gxeratest, on the island.
void UGenesisSession::NotesTest()
{
#if !UE_BUILD_SHIPPING
	const auto* Isle=AWWIsland::Of(C);
	if (!Isle||!HasMap()) return;
	auto Expect=[&](bool Good,const FString& What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS NOTES ok: %s"),*What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS NOTES FAIL: %s"),*What);}};
	const TArray<FName> Read1=S->Notes,Seen=S->Seen;const FVector Left=S->CampNote;const int32 Fire1=S->LastFire,Milestone=S->Era;
	const int32 Units=S->Units.Num(),Laid=NotesLaid.Num();
	// First a roof, then the search.
	const auto Made1=S->Made;const float Began=S->SearchAt,Roof=S->HouseAt,Hour1=S->Time;const bool bPlaced1=bPlaced;
	bPlaced=false;S->SearchAt=S->HouseAt=-1;S->Era=0;S->Notes.Reset();S->CampNote=FVector::ZeroVector;S->Made.Reset();S->Time=1800;
	SearchTick();Expect(!SearchOn()&&!MayLie("orange_canopy")&&!MayLie("camp")&&MayLie("mechanic"),TEXT("nobody is looked for before there is a house"));
	S->Did("Base");S->Did("Wall",3);S->Did("Door");S->Did("Roof");S->Did("Trap",3);
	SearchTick();Expect(S->HouseAt<0,TEXT("a hut of parts or three traps are not his house"));
	S->Did("PlayerHouse");
	SearchTick();Expect(!SearchOn()&&S->HouseAt==1800,TEXT("nor on the day it is built"));
	S->Time=4100;SearchTick();Expect(SearchOn()&&MayLie("orange_canopy")&&MayLie("mast")&&!MayLie("blue_canopy")&&!MayLie("davits"),TEXT("the search begins with the first morning in it"));
	S->Notes.Add("mast");Expect(MayLie("blue_canopy")&&!MayLie("lake_house")&&!MayLie("camp"),TEXT("one page leads to the next"));
	S->Notes.Add("blue_canopy");Expect(MayLie("camp")&&!MayLie("lake_house"),TEXT("she comes to the camp before the lake house"));
	S->CampNote=FVector(1);Expect(MayLie("lake_house"),TEXT("and then has been there"));
	S->SearchAt=S->HouseAt=-1;S->Notes.Reset();S->CampNote=FVector::ZeroVector;S->Made.Reset();S->Time=180*70+10;SearchTick();Expect(SearchOn(),TEXT("whoever builds nothing searches from the third morning"));
	S->SearchAt=-1;S->Time=100;S->Era=3;SearchTick();Expect(SearchOn()&&MayLie("lake_house"),TEXT("an old save in the Iron Age has the search on"));
	bPlaced=bPlaced1;S->Made=Made1;S->Time=Hour1;S->HouseAt=Roof;S->Era=Milestone;S->SearchAt=0;
	S->Notes=TArray<FName>(GXTrail,UE_ARRAY_COUNT(GXTrail));LayTrail(true);
	for (const auto& L:GXLies())
	{
		const auto* A=NotesLaid.FindByPredicate([&](const TWeakObjectPtr<AStaticMeshActor>& W){return W.IsValid()&&W->Tags[1]==L.Id;});
		const FVector P=A?(*A)->GetActorLocation():FVector::ZeroVector;
		double Z=0;
		const bool bAloft=L.Id=="captain"; // eight metres up, on the ship
		Expect(A&&(*A)->GetStaticMeshComponent()->GetStaticMesh()&&Isle->Ground(P.X,P.Y,Z)&&P.Z>Z-8&&P.Z<Z+(bAloft?1200:230)&&(bAloft||!InWater(P)),FString::Printf(TEXT("%s lies %.0f cm over the land"),*L.Id.ToString(),P.Z-Z));
		Expect(LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/UI/Note_%sEN.Note_%sEN"),*L.Id.ToString(),*L.Id.ToString()))!=nullptr,TEXT("and has its page"));
	}
	const FVector Here=C->GetActorLocation();
	const auto Bag=C->Inventory->GetStacks();const int32 Aimed=Unit;
	S->CampNote=FVector::ZeroVector;S->Notes={"blue_canopy"};S->Era=FMath::Max(S->Era,2);
	AddUnit("Campfire",Land(Origin+FVector(-2600,1900,0)),0);S->LastFire=S->Units.Last().Id;
	C->SetActorLocation(Land(Origin+FVector(-2600,2300,0))+FVector(0,0,120),false,nullptr,ETeleportType::TeleportPhysics);
	Expect(!Visit(),TEXT("nobody comes while the player is at home"));
	C->SetActorLocation(Land(Origin+FVector(-2600,29500,0))+FVector(0,0,120),false,nullptr,ETeleportType::TeleportPhysics);
	Expect(Visit()&&FVector::Dist2D(S->CampNote,S->Units.Last().Pos)<900,TEXT("she leaves a page by the fire"));
	Expect(!Visit(),TEXT("and comes only once"));
	const float Ends=Finale;Finale=0; // the camp test comes here in the middle of the ending
	S->Notes.Reset();bNotesTest=true;
	for (FName K:GXTrail) if (K!="camp") {NoteUp=0;ReadNote(K);bNote=false;}
	const float Clock1=S->Time;
	const bool bWoke=S->Milestones.Remove("Genesis")>0; // awake, it would not wait for the pages
	S->Time=FMath::Max(S->Time,100.f);S->Milestones.Remove("LampLit");S->Milestones.Remove("TestFlash");const float Ship=S->ShipAt;S->ShipAt=0;S->Seen.AddUnique("Call.computer"); // past the first call, before the lamp
	Hush();EraShow=0;CallAt=0;Calls();Expect(!S->Notes.Contains("last_call"),TEXT("the receiver is silent while one is unread"));
	NoteUp=0;ReadNote("camp");bNote=false;Hush();EraShow=0;CallAt=0;Calls();if (S->ShipAt<=0) {Hush();CallAt=0;Calls();}
	Expect(S->ShipAt>0&&!S->Notes.Contains("last_call"),TEXT("then a word from the shore"));Hush();CallAt=0;Calls();Expect(!S->Notes.Contains("last_call"),TEXT("and no call before the next morning"));
	S->Time+=4320;Hush();CallAt=0;Calls();
	Expect(S->Notes.Contains("last_call")&&Voice>0&&S->Seen.Contains("LampRock"),TEXT("the ship calls, and the lamp is on the compass"));
	S->Milestones.AddUnique("Genesis");S->Notes={"mast"};Hush();CallAt=0;Calls();
	Expect(S->Notes.Contains("last_call")&&Voice>0,TEXT("GENESIS awake without their pages: she calls all the same"));
	if (!bWoke) S->Milestones.Remove("Genesis");
	bNotesTest=false;Finale=Ends;Hush();NoteThen=NAME_None;S->Time=Clock1;
	for (int32 I=Laid;I<NotesLaid.Num();I++) if (auto* A=NotesLaid[I].Get()) A->Destroy();
	NotesLaid.SetNum(FMath::Min(Laid,NotesLaid.Num()));
	if (S->Units.Num()>Units) {Unit=S->Units.Num()-1;Remove();}
	Unit=Aimed;C->Inventory->SetStacks(Bag);
	S->SearchAt=Began;S->ShipAt=Ship;S->Notes=Read1;S->Seen=Seen;S->CampNote=Left;S->LastFire=Fire1;S->Era=Milestone;bNote=false;NoteUp=0;
	C->SetActorLocation(Here,false,nullptr,ETeleportType::TeleportPhysics);
#endif
}
#undef GX
