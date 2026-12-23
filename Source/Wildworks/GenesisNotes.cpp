// What Rauf and Nigar left behind: pages in their own hand, read as they are held. Each stands alone, in any order, and tells
// where the next may be. The texts and the pages are made by Tools/notes_art.py from Tools/notes.json.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSettings.h"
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
		{"orange_canopy","ChuteOrange",{149,-118},1,7,35,"Mast",{{"Rope",4},{"Roast",2}}},          // on a smooth fold of the silk
		{"mast","Mast",{-260,-240},150,0,190,"IceStation",{{"Cable",4},{"Copper",10}}},              // on the crate
		{"blue_canopy","IceStation",{395,8},150,0,95,"LakeHouse",{{"Coal",12},{"Rope",2}}},          // before the door of the cabin
		{"lake_house","LakeHouse",{-30,332},170,0,100,"Wreck",{{"Roast",2},{"Plank",10}}},           // on the bench
		{"davits","Wreck",{-141,-1084},150,0,20,NAME_None,{{"Rope",6},{"Plate",8}}},                 // on the sand under them
		{"chart","Plane",{-37,13},62,1,110,"ChuteOrange",{{"Cable",4},{"Plate",6}}}};                // on the floor, just inside the door
	return List;
}
static constexpr bool GXLamp=true; // the last call asks for the lamp on the rock (GenesisSea.cpp)
static const FName GXTrail[]={"orange_canopy","mast","blue_canopy","camp","lake_house","davits"}; // the plane is a find of its own
static const FGXPage* GXPage(FName Id) {for (const auto& P:GXPages) if (P.Id==Id) return &P;return nullptr;}

FName UGenesisSession::NoteOf(const AActor* A) const {return A&&A->Tags.Num()>1&&A->Tags[0]=="Note"?A->Tags[1]:NAME_None;}
FString UGenesisSession::NoteText(FName Id) const
{
	const auto* P=GXPage(Id);
	return P?Tr(P->Text[0],P->Text[1],P->Text[2]):FString();
}
void UGenesisSession::LayNote(FName Id,FVector At,float Turn)
{
	const bool Chart=Id=="chart";
	auto* A=Spawn(Id=="camp"?FName("NoteOrange"):FName("Note"),At,Turn,false);
	auto* M=A->GetStaticMeshComponent();
	if (Chart) // the chart itself, folded small
	{
		M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/UI/SM_PaperMap.SM_PaperMap")));
		A->SetActorScale3D(FVector(.46f));
		NoteSkin(M,Id);
	}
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
	const FString File=FString::Printf(TEXT("Note_%s%s"),*Id.ToString(),*Tr(TEXT("AZ"),TEXT("EN"),TEXT("TR")));
	auto* Page1=LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/UI/%s.%s"),*File,*File));
	if (!Base||!Page1) {UE_LOG(LogTemp,Error,TEXT("GENESIS note %s: no page, run Tools/ui_import.py and map_import.py"),*File);return nullptr;}
	auto* Skin=M->CreateDynamicMaterialInstance(0,Base);
	Skin->SetTextureParameterValue("Page",Page1);
	return Skin;
}
// Once, when the island is furnished.
void UGenesisSession::LayNotes()
{
	const auto* Isle=AWWIsland::Of(C);
	for (const auto& L:GXLies())
	{
		const int32 N=Isle->PlaceKind.Find(L.Place);
		if (N==INDEX_NONE) continue;
		FVector P=Isle->PlaceAt[N]+FVector(L.At,0);
		if (!Isle->Ground(P.X,P.Y,P.Z)) {UE_LOG(LogTemp,Error,TEXT("GENESIS note %s: no ground"),*L.Id.ToString());continue;}
		FHitResult Hit;
		FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
		if (L.Over>1&&C->GetWorld()->LineTraceSingleByChannel(Hit,P+FVector(0,0,L.Over),P-FVector(0,0,30),ECC_Visibility,Q)) P=Hit.ImpactPoint;
		LayNote(L.Id,P+FVector(0,0,L.Lift),L.Turn);
	}
	if (!S->CampNote.IsZero()) LayNote("camp",S->CampNote,130);
}
// Nigar comes to the camp once, while the player is far off: a page tied with orange cloth beside the fire used last.
bool UGenesisSession::Visit()
{
	if (!S->CampNote.IsZero()||S->Age()<2||S->Milestones.Contains("LampLit")) return false; // once the lamp is lit they come themselves
	const FGXUnit* Fire=S->Units.FindByPredicate([&](const FGXUnit& U){return U.Id==S->LastFire&&U.Kind=="Campfire";});
	if (!Fire) return false;
	if (FVector::DistSquared2D(Fire->Pos,C->GetActorLocation())<25000.*25000) return false;
	FCollisionQueryParams Q;Q.bTraceComplex=true;
	for (double Out=135;Out<900;Out+=70) for (int32 K=0;K<12;K++)
	{
		const FVector P=Land(Fire->Pos+FRotator(0,30*K+Out*.4,0).Vector()*Out);
		if (P.Z<-1000000||FMath::Abs(P.Z-Fire->Pos.Z)>160||InWater(P)) continue;
		if (S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Id!=Fire->Id&&FVector::DistSquared2D(U.Pos,P)<190.*190;})) continue;
		FHitResult Over;
		if (C->GetWorld()->LineTraceSingleByChannel(Over,P+FVector(0,0,400),P+FVector(0,0,14),ECC_Visibility,Q)) continue; // under a roof, in a bush
		S->CampNote=P;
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
	for (const auto& U:S->Units) if (U.Kind=="Campfire"&&U.Live&&FVector::DistSquared2D(U.Pos,Me)<700.*700) {S->LastFire=U.Id;break;}
	Visit();
	if (!S->CampNote.IsZero()&&!S->Notes.Contains("camp")&&!S->Seen.Contains("NoteSaid")&&FVector::DistSquared2D(S->CampNote,Me)<2200.*2200&&ToastTime<=0)
	{
		S->Seen.Add("NoteSaid");
		Feedback(GX("Burada kimsə olub.","Someone was here.","Buraya biri gelmiş."));ToastTime=7;
	}
	// When all six have been read the receiver speaks once more, badly.
	if (!(GXLamp||bNotesTest)||S->Notes.Contains("last_call")) return;
	for (FName K:GXTrail) if (!S->Notes.Contains(K)) return;
	if (bNote||Voice>0||IsModal()||C->bMenu||Finale>0||EraShow>0) {CallAt=FMath::Max(CallAt,4.f);return;}
	if ((CallAt-=1)>0) return;
	S->Notes.Add("last_call");
	Call(TEXT("LastCall"),"last_call",9.4f);
	S->Seen.AddUnique("LampRock");
	Save();
}
void UGenesisSession::Call(const TCHAR* Wave,FName Text,float Long)
{
	if (Radio) Radio->Stop();
	Radio=nullptr;
	Voice=Long;Speech=-2;Said=Text;
	const FString File=Wave+Tr(TEXT("AZ"),TEXT("EN"),TEXT("TR"));
	if (auto* Sound=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Tale/%s.%s"),*File,*File),nullptr,LOAD_NoWarn|LOAD_Quiet))
		Radio=UGameplayStatics::SpawnSound2D(C,Sound,1,1,0,nullptr,false,false);
}
void UGenesisSession::ReadNote(FName Id)
{
	if (!GXPage(Id)||Frozen()) return;
	Self("see.note");
	bMap=false;bNote=true;NoteId=Id;
	C->Sound(C->PickSounds,.35f);
	// Whoever wrote the page reads it, where it has been spoken.
	if (NoteVoice) NoteVoice->Stop();
	const FString File1=TEXT("Note_")+Id.ToString()+Tr(TEXT("AZ"),TEXT("EN"),TEXT("TR"));
	auto* Wave=LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Tale/%s.%s"),*File1,*File1),nullptr,LOAD_NoWarn|LOAD_Quiet);
	NoteVoice=Wave?UGameplayStatics::SpawnSound2D(C,Wave,1,1,0,nullptr,false,false):nullptr;
	if (NoteSheet) {NoteSheet->DestroyComponent();NoteSheet=nullptr;NoteUp=0;}
	if (S->Notes.Contains(Id)) return;
	S->Notes.Add(Id);
	CallAt=20;
	const auto* L=GXLies().FindByPredicate([&](const FGXLies& X){return X.Id==Id;});
	FString Got;
	if (L) for (const auto& T:L->With) if (S->Def(T.Item)&&C->Inventory->Add(T.Item,T.Count)) Got+=FString::Printf(TEXT("+%d %s   "),T.Count,*Name(T.Item));
	const FName Next=Id=="camp"?FName("LakeHouse"):L?L->Next:NAME_None;
	if (!Next.IsNone()&&!S->Seen.Contains(Next))
	{
		S->Seen.Add(Next);
		Got+=GX("Pusulada:   ","On the compass:   ","Pusulada:   ")+PlaceName(Next);
	}
	if (Id=="filter_key")
	{
		S->Milestones.AddUnique("FilterKey");
		if (MineRelic.IsValid()) MineRelic->SetActorHiddenInGame(true);
		C->Sound(C->PickSounds,.7f);
		Got+=GX("Filtrlər iki dəfə çox işləyir","Filters last twice as long","Filtreler iki kat uzun dayanır");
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
	if (!bNote&&NoteVoice) {NoteVoice->FadeOut(.4f,0);NoteVoice=nullptr;}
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
	for (const auto& L:GXLies())
	{
		const auto* A=NotesLaid.FindByPredicate([&](const TWeakObjectPtr<AStaticMeshActor>& W){return W.IsValid()&&W->Tags[1]==L.Id;});
		const FVector P=A?(*A)->GetActorLocation():FVector::ZeroVector;
		double Z=0;
		Expect(A&&(*A)->GetStaticMeshComponent()->GetStaticMesh()&&Isle->Ground(P.X,P.Y,Z)&&P.Z>Z-8&&P.Z<Z+190&&!InWater(P),FString::Printf(TEXT("%s lies %.0f cm over the land"),*L.Id.ToString(),P.Z-Z));
		Expect(LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/UI/Note_%sEN.Note_%sEN"),*L.Id.ToString(),*L.Id.ToString()))!=nullptr,TEXT("and has its page"));
	}
	const TArray<FName> Read1=S->Notes,Seen=S->Seen;const FVector Left=S->CampNote;const int32 Fire1=S->LastFire,Milestone=S->Era;
	const int32 Units=S->Units.Num(),Laid=NotesLaid.Num();
	const FVector Here=C->GetActorLocation();
	const auto Bag=C->Inventory->GetStacks();const int32 Aimed=Unit;
	S->CampNote=FVector::ZeroVector;S->Era=FMath::Max(S->Era,2);
	AddUnit("Campfire",Land(Origin+FVector(-2600,1900,0)),0);S->LastFire=S->Units.Last().Id;
	C->SetActorLocation(Land(Origin+FVector(-2600,2300,0))+FVector(0,0,120),false,nullptr,ETeleportType::TeleportPhysics);
	Expect(!Visit(),TEXT("nobody comes while the player is at home"));
	C->SetActorLocation(Land(Origin+FVector(-2600,29500,0))+FVector(0,0,120),false,nullptr,ETeleportType::TeleportPhysics);
	Expect(Visit()&&FVector::Dist2D(S->CampNote,S->Units.Last().Pos)<900,TEXT("she leaves a page by the fire"));
	Expect(!Visit(),TEXT("and comes only once"));
	const float Ends=Finale;Finale=0; // the camp test comes here in the middle of the ending
	S->Notes.Reset();bNotesTest=true;
	for (FName K:GXTrail) if (K!="camp") {NoteUp=0;ReadNote(K);bNote=false;}
	CallAt=0;NotesTick();Expect(!S->Notes.Contains("last_call"),TEXT("the receiver is silent while one is unread"));
	NoteUp=0;ReadNote("camp");bNote=false;Voice=0;EraShow=0;CallAt=0;NotesTick();
	Expect(S->Notes.Contains("last_call")&&Voice>5&&S->Seen.Contains("LampRock"),TEXT("then it speaks, and the lamp is on the compass"));
	bNotesTest=false;Finale=Ends;Voice=0;Speech=-1;if (Radio) Radio->Stop();
	if (NotesLaid.Num()>Laid) {if (auto* A=NotesLaid.Last().Get()) A->Destroy();NotesLaid.SetNum(Laid);}
	if (S->Units.Num()>Units) {Unit=S->Units.Num()-1;Remove();}
	Unit=Aimed;C->Inventory->SetStacks(Bag);
	S->Notes=Read1;S->Seen=Seen;S->CampNote=Left;S->LastFire=Fire1;S->Era=Milestone;bNote=false;NoteUp=0;
	C->SetActorLocation(Here,false,nullptr,ETeleportType::TeleportPhysics);
#endif
}
