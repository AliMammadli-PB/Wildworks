// The small things that were missing: needles and leaves that come down from a tree that is struck or falls, sparks of a pick on stone, tufts of an
// animal's coat; and what he does while nobody touches the keys: he looks his tool over, yawns, hums, and after a while goes down on his heels.
#include "GenesisSession.h"
#include "GenesisCards.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Sound/SoundBase.h"
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count); // WWCharacter.cpp

static constexpr int32 GXShreds=130;       // as many as are ever in the air together; the oldest gives way
static constexpr double GXShredFar=3500;   // further off nobody can see one

// One of a set, at its place. A set that is not in the game yet gives way to the second one, and without that to silence.
void UGenesisSession::Clatter(const TCHAR* Prefix,int32 Count,const TCHAR* Instead,int32 Others,FVector Spot1,float Loud,float High,bool bFar)
{
	auto Of=WWLoadSounds(Prefix,Count);
	if (Of.IsEmpty()&&Instead) Of=WWLoadSounds(Instead,Others);
	if (Of.IsEmpty()) return;
	static TMap<FString,int32> Before1; // never the same recording twice running
	int32& Was1=Before1.FindOrAdd(Prefix,-1);
	int32 Now1=FMath::RandHelper(Of.Num());
	if (Now1==Was1&&Of.Num()>1) Now1=(Now1+1+FMath::RandHelper(Of.Num()-1))%Of.Num();
	Was1=Now1;
	WWSay(C,Of[Now1],Spot1,bFar?EWWReach::Blow:EWWReach::Step,Loud*FMath::FRandRange(.88f,1.f),High*FMath::FRandRange(.94f,1.06f));
}

// Sort: 0 needles, 1 leaves, 2 sparks, 3 embers, 4 tufts and clods, 5 drops of water. None at the lowest effects setting, fewer at the middle ones, none far away.
void UGenesisSession::Shed(FVector From,float Wide,int32 Count,FLinearColor Tint,int32 Sort1)
{
	const int32 Fine=FMath::Min(UWWUserSettings::Get()->GetVisualEffectQuality(),3);
	if (Fine<1||!C||!C->GetWorld()||FVector::DistSquared(From,C->GetActorLocation())>GXShredFar*GXShredFar) return;
	if (!Tray.IsValid())
	{
		AActor* Fresh=C->GetWorld()->SpawnActor<AActor>();
		if (!Fresh) return;
		auto* Middle=NewObject<USceneComponent>(Fresh);
		Fresh->SetRootComponent(Middle);Middle->RegisterComponent();
		Tray=Fresh;Shreds.Reset();ShredNext=0;
	}
	const bool bGlows=Sort1==2||Sort1==3;
	auto* Skin=LoadObject<UMaterialInterface>(nullptr,bGlows?TEXT("/Game/Genesis/M_Signal.M_Signal"):Sort1==5?TEXT("/Game/Props/FX/M_Drop.M_Drop"):TEXT("/Game/Props/FX/M_Chip.M_Chip"));
	if (!Skin) return;
	// The ground is felt a little to the player's side: straight below hangs the trunk's own block, four metres tall.
	const FVector Beside=From+(C->GetActorLocation()-From).GetSafeNormal2D()*(Wide+60);
	FHitResult Floor1;
	const float Ground1=Sort1==5?float(From.Z)-4:C->GetWorld()->LineTraceSingleByChannel(Floor1,Beside,Beside-FVector(0,0,3000),ECC_WorldStatic,FCollisionQueryParams(NAME_None,false,C))?float(Floor1.ImpactPoint.Z):float(From.Z)-600;
	for (int32 I=0;I<FMath::Max(1,Count*Fine/3);I++)
	{
		if (Shreds.Num()<GXShreds) {Shreds.AddDefaulted();ShredNext=Shreds.Num()-1;}
		else ShredNext=(ShredNext+1)%GXShreds;
		auto& One=Shreds[ShredNext];
		if (!One.Part.IsValid())
		{
			const int32 Look1=ShredNext%6;
			auto* Shape=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Props/FX/Chip_%d.Chip_%d"),Look1,Look1));
			if (!Shape) return;
			auto* P=NewObject<UStaticMeshComponent>(Tray.Get());
			P->SetMobility(EComponentMobility::Movable);
			P->SetStaticMesh(Shape);
			P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			P->SetGenerateOverlapEvents(false);
			P->SetCastShadow(false);
			P->bVisibleInRayTracing=false;
			P->bDisallowNanite=true; // a drop is see-through, which Nanite does not draw
			P->SetupAttachment(Tray->GetRootComponent());
			P->RegisterComponent();
			One.Part=P;
		}
		auto* Dyed=Cast<UMaterialInstanceDynamic>(One.Part->GetMaterial(0));
		if (!Dyed||Dyed->Parent!=Skin) {Dyed=UMaterialInstanceDynamic::Create(Skin,One.Part.Get());One.Part->SetMaterial(0,Dyed);}
		Dyed->SetVectorParameterValue("Color",bGlows||Sort1==5?Tint:Tint*FMath::FRandRange(.7f,1.2f));
		One.Sort1=Sort1;One.Age=0;One.Ground=Ground1;One.bLies=false;
		One.At=From+FMath::VRand()*Wide*FMath::Sqrt(FMath::FRand());
		One.Turn=FMath::FRandRange(0.f,6.28f);
		One.Face=FRotator(FMath::FRandRange(-180.f,180.f),FMath::FRandRange(-180.f,180.f),0);
		One.Spin=FRotator(FMath::FRandRange(-160.f,160.f),FMath::FRandRange(-160.f,160.f),0);
		const float Big=FMath::FRandRange(.75f,1.25f);
		const FVector Out=FMath::VRand();
		switch (Sort1)
		{
		case 0:One.Size=FVector(.55,.07,.3)*Big;One.Go=Out*40;One.Sinks=FMath::FRandRange(95.f,170.f);break;
		case 1:One.Size=FVector(.5,.7,.2)*Big;One.Go=Out*40;One.Sinks=FMath::FRandRange(70.f,120.f);break;
		case 2:One.Size=FVector(.22,.045,.2)*Big;One.Go=Out*FMath::FRandRange(120.f,380.f)+FVector(0,0,90);One.Sinks=0;break;
		case 3:One.Size=FVector(.07,.07,.2)*Big;One.Go=FVector(Out.X*35,Out.Y*35,FMath::FRandRange(90.f,190.f));One.Sinks=0;break;
		case 5:One.Size=FVector(.16,.05,.4)*Big*FMath::FRandRange(.6f,1.3f);One.At.Z=From.Z+2;One.Go=FVector(Out.X,Out.Y,0)*FMath::FRandRange(30.f,60.f+Wide*7)+FVector(0,0,FMath::FRandRange(110.f,190.f+Wide*7));One.Sinks=0;break;
		default:One.Size=FVector(.3,.3,.4)*Big;One.Go=Out*110+FVector(0,0,70);One.Sinks=FMath::FRandRange(260.f,420.f);
		}
		One.Life=Sort1==2?FMath::FRandRange(.18f,.7f):Sort1==5?1.2f:Sort1==3?FMath::FRandRange(.7f,1.5f):FMath::Min(9.f,1.6f+float(FMath::Max(0.,One.At.Z-Ground1))/One.Sinks);
		One.Part->SetWorldTransform(FTransform(One.Face,One.At,One.Size));
		One.Part->SetVisibility(true);
	}
}
void UGenesisSession::ShedTick(float Dt)
{
	if (Shreds.IsEmpty()) return;
	const FVector Breeze=WindWay()*FMath::Clamp(Gust,0.f,3.f)*28;
	for (auto& One:Shreds)
	{
		if (One.Age>=One.Life||!One.Part.IsValid()) continue;
		if ((One.Age+=Dt)>=One.Life) {One.Part->SetVisibility(false);continue;}
		if (One.bLies) {if (One.Life-One.Age>.4f) continue;}
		else if (One.Sort1==2||One.Sort1==5) One.Go.Z-=980*Dt;
		else if (One.Sort1==3) One.Go+=(Breeze*.5+FVector(FMath::Sin(One.Turn+One.Age*5)*30,FMath::Cos(One.Turn+One.Age*4)*30,20))*Dt;
		else One.Go=FMath::VInterpTo(One.Go,Breeze+FVector(FMath::Sin(One.Turn+One.Age*2.6f)*34,FMath::Cos(One.Turn+One.Age*2.1f)*34,-One.Sinks),Dt,3);
		if (!One.bLies)
		{
			One.At+=One.Go*Dt;One.Face+=One.Spin*Dt;
			if (One.Sort1==5&&One.At.Z<One.Ground) {One.Age=One.Life;One.Part->SetVisibility(false);continue;} // back in the water
			if (One.Sort1==2&&One.At.Z<One.Ground+1) {One.At.Z=One.Ground+1;One.Go*=FVector(.55,.55,-.38);} // a spark springs once or twice
			else if (One.At.Z<One.Ground+1) {One.At.Z=One.Ground+1;if (One.Sort1!=3) {One.bLies=true;One.Face=FRotator(0,One.Face.Yaw,0);}}
		}
		const bool bFlies=One.Sort1==2||One.Sort1==5; // drawn out along its way, the quicker the longer
		const FVector Long(bFlies?FMath::Clamp(One.Go.Size()/260,.45,1.8):1,1,1);
		if (One.Sort1==2||One.Sort1==3) // white-hot first, then yellow, then a dull red
			if (auto* Hot=Cast<UMaterialInstanceDynamic>(One.Part->GetMaterial(0)))
			{
				const float Cool=One.Age/One.Life,Lit=(One.Sort1==2?2.2f:1.3f)*FMath::Square(1.15f-Cool);
				Hot->SetVectorParameterValue("Color",FLinearColor(Lit,Lit*FMath::Lerp(One.Sort1==2?.74f:.45f,.12f,Cool),Lit*(One.Sort1==2?.34f:.08f)*FMath::Square(1-Cool)));
			}
		One.Part->SetWorldTransform(FTransform(bFlies?One.Go.Rotation():One.Face,One.At,One.Size*Long*FMath::Clamp((One.Life-One.Age)/(One.Sort1==2?.15f:.4f),.05f,1.f)));
	}
}

// What hangs in the crown of this kind of tree, told by its name: false for a dead or a bare one.
bool UGenesisSession::CrownOf(const FString& Tree,FLinearColor& Tint,int32& Sort1)
{
	auto Named=[&](const TCHAR* Word){return Tree.Contains(Word);};
	if (Named(TEXT("Dead"))||Named(TEXT("Bare"))||Named(TEXT("Palm"))||Named(TEXT("Joshua"))||Named(TEXT("Dragon"))) return false;
	const bool bSnow=Named(TEXT("Snow"));
	const bool bNeedle=Named(TEXT("Fir"))||Named(TEXT("Pine"))||Named(TEXT("Spruce"))||Named(TEXT("Cedar"))||Named(TEXT("Larch"))||Named(TEXT("Yew"))||Named(TEXT("Juniper"))||Named(TEXT("Cypress"))||Named(TEXT("Thuja"))||Named(TEXT("Tamarisk"));
	Sort1=bSnow?4:bNeedle?0:1;
	Tint=bSnow?FLinearColor(.85f,.89f,.95f):Named(TEXT("Autumn"))?FLinearColor(.5f,.27f,.05f):Named(TEXT("Red"))||Named(TEXT("Copper"))?FLinearColor(.36f,.07f,.04f):Named(TEXT("Bloom"))?FLinearColor(.86f,.6f,.66f):bNeedle?FLinearColor(.13f,.16f,.05f):FLinearColor(.16f,.24f,.05f);
	return true;
}

// ---- nobody at the keys. Afk: seconds without a step, a look or a blow.
void UGenesisSession::RestTick(float Dt)
{
	ShedTick(Dt);
	if (!C||!S||!bPlaced) return;
	static const float Fast=[]{float V=1;FParse::Value(FCommandLine::Get(),TEXT("gxafk="),V);return FMath::Max(V,1.f);}(); // dev: his patience is so many times shorter
	static const bool bMeasured=FParse::Param(FCommandLine::Get(),TEXT("gxhands"));
	const FRotator Eyes1=C->GetControlRotation();
	const bool bLooked=!Eyes1.Equals(RestEyes,.05f);
	const bool bHurt=C->Health<RestHealth-.5f;
	RestEyes=Eyes1;RestHealth=C->Health;
	const bool bFree=!bMeasured&&!bHurt&&!Frozen()&&!IsModal()&&!Planning()&&!C->bBuild&&!C->bSwim&&!C->bDuck&&Action<=0&&Pending.IsNone()&&Driving<0&&!Aboard
		&&MapUp<=.01f&&NoteUp<=.01f&&C->OnGround>.5f&&C->GetVelocity().SizeSquared2D()<25&&C->Slide<=0;
	if (!bFree)
	{
		if (bResting) {bResting=false;Clatter(TEXT("sit"),3,TEXT("nox_brush"),3,C->GetActorLocation()-FVector(0,0,60),.3f,1.2f,false);}
		if (AfkFor>0&&RestVoice&&RestVoice->IsPlaying()) RestVoice->FadeOut(.25f,0);
		AfkFor=0;
		return;
	}
	if (bEating||(bLooked&&!bResting)) AfkFor=0; // on his heels he may look round and eat without getting up; who eats is not idle
	else AfkFor+=Dt*Fast;
	const double Now1=C->GetWorld()->GetTimeSeconds();
	if (RestVoice&&RestVoice->IsPlaying()&&(bEating||Hushed()||SelfEnd>Now1)) RestVoice->FadeOut(.25f,0); // his own words, the radio: no tune under them
	bool bFoe=false;
	for (const auto& Near1:Beasts) if (Near1.IsValid()&&!Near1->bDead&&(Near1->Kind==EWWAnimal::Wolf||Near1->Kind==EWWAnimal::Boar)&&FVector::DistSquared(Near1->GetActorLocation(),C->GetActorLocation())<3000.*3000) bFoe=true;
	if (bFoe)
	{
		if (bResting) {bResting=false;Clatter(TEXT("sit"),3,TEXT("nox_brush"),3,C->GetActorLocation()-FVector(0,0,60),.3f,1.2f,false);}
		AfkFor=FMath::Min(AfkFor,20.f);
		return;
	}
	if (!bResting&&!Parlour->Sits()&&AfkFor>50&&C->Wade<15)
	{
		bResting=true;
		Clatter(TEXT("sit"),3,TEXT("nox_brush"),3,C->GetActorLocation()-FVector(0,0,60),.4f,1.f,false);
		UE_LOG(LogTemp,Display,TEXT("GENESIS REST: down on his heels after %.0f s"),AfkFor);
	}
	const auto* Set=UWWUserSettings::Get();
	if (AfkFor<60||(YawnIn-=Dt*Fast)>0||Set->SelfTalk<=0||Set->SelfVolume<=0||Hushed()||Now1<SelfEnd+1.5||Now1<SelfQuiet) return;
	YawnIn=FMath::FRandRange(170.f,320.f); // now and then: a man who hums without end is as tiring as one who talks
	bYawned=!bYawned||Night(); // at night he only yawns
	const auto Of=bYawned?WWLoadSounds(TEXT("yawn"),4):WWLoadSounds(TEXT("hum"),4);
	UE_LOG(LogTemp,Display,TEXT("GENESIS REST: %s, %d recordings"),bYawned?TEXT("yawns"):TEXT("hums"),Of.Num());
	if (Of.IsEmpty()) return;
	if (RestVoice) RestVoice->DestroyComponent();
	RestVoice=UGameplayStatics::SpawnSound2D(C,Of[FMath::RandHelper(Of.Num())],Set->SelfVolume*(bYawned?.6f:.45f),FMath::FRandRange(.97f,1.03f),0,nullptr,false,false);
	if (bYawned&&S->Held.IsNone()&&Habit<0) {Habit=HabitWas=6;HabitAt=0;} // a hand goes to the mouth
}
