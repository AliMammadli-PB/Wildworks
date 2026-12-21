#include "GenesisSession.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "WWCharacter.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMeshActor.h"

enum GXPart {RightHand,LeftHand,RightSleeve,LeftSleeve,Pack,Inspected,Helmet,Torso,LegR,LegL,ShinR,ShinL,BootR,BootL,ArmR,ArmL,Slot0,Sheet=Slot0+12,UpperR,UpperL};
void UGenesisSession::MakeRig()
{
	C->Camera->SetEnableFirstPersonFieldOfView(true);
	C->Camera->SetFirstPersonFieldOfView(90);
	C->Camera->SetEnableFirstPersonScale(true);
	C->Camera->SetFirstPersonScale(.52f);
	C->Arms->SetVisibility(false); C->Arms->SetComponentTickEnabled(false);
	C->GetMesh()->SetOwnerNoSee(true); // the robot mannequin is gone from your own view; the hands are real ones now
	C->GetMesh()->SetCastShadow(false); // unseen, it still threw its arms' shadow on the real hands: jagged black patches on the skin
	C->ToolMesh->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	// First-person parts are drawn scaled towards the camera, but shadows use their unscaled place in the world, so the
	// tool's shadow landed on the hand and forearm as jagged black patches. Nothing held in the hands casts a shadow.
	C->ToolMesh->SetCastShadow(false);
	auto Part=[&](FName K){
		auto* M=NewObject<UStaticMeshComponent>(C);
		M->SetupAttachment(C->Camera);
		M->SetStaticMesh(Model(K));
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetOnlyOwnerSee(true);
		M->SetCastShadow(false);
		M->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		M->SetVisibility(false);
		M->RegisterComponent();
		ViewParts.Add(M);
	};
	for(const char* K:{"Open","Open","Forearm","Forearm","Pack","Stone","Helmet","Suit","Leg","Leg","Shin","Shin","Boot","Boot","Sleeve","Sleeve"})Part(FName(K));
	for(int I=0;I<12;I++)Part("Stone");
	// Sleeves of the same hide as the gloves, darker: bare forearms ended in a hard line at the glove's edge.
	if(auto* Hide=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/Hands/Materials/M_Glove.M_Glove")))
	{
		auto* Sleeve=UMaterialInstanceDynamic::Create(Hide,C);
		Sleeve->SetVectorParameterValue("Tint",FLinearColor(.06f,.065f,.07f)); // a dark work jacket's cuff
		for(int I:{RightSleeve,LeftSleeve})ViewParts[I]->SetMaterial(0,Sleeve);
		// Black leather work gloves: the same hide as before, tinted. (The red pair read as boxing gloves.)
		auto* Glove=UMaterialInstanceDynamic::Create(Hide,C);
		Glove->SetVectorParameterValue("Tint",FLinearColor(.1f,.1f,.11f));
		for(int I:{RightHand,LeftHand})ViewParts[I]->SetMaterial(0,Glove);
	}
	// The gloves are one skinned mesh each, with three bones a finger (Art/blender/gloves.py), drawn in place of the
	// static hand. Without the asset the two static poses stay.
	MakeBody();
	if(Body)for(int Side=0;Side<2;Side++)ViewParts[Side]->SetStaticMesh(nullptr); // the grips stay, as what the arms reach for and the tool hangs on
	else if(auto* Skin=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Genesis/Hands/Rig/GX_Hand.GX_Hand")))
		for(int Side=0;Side<2;Side++)
		{
			auto* F=NewObject<UPoseableMeshComponent>(C);
			F->SetupAttachment(ViewParts[Side]);
			F->SetSkinnedAssetAndUpdate(Skin);
			F->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			F->SetOnlyOwnerSee(true);
			F->SetCastShadow(false);
			F->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			F->SetVisibility(false);
			F->RegisterComponent();
			F->SetMaterial(0,ViewParts[Side]->GetMaterial(0));
			ViewParts[Side]->SetStaticMesh(nullptr);
			Fingers[Side]=F;
		}
	Part("Cube"); // the craft window's dark background, behind the item models; unlit, or daylight turns it beige
	ViewParts[Sheet]->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineDebugMaterials/BlackUnlitMaterial.BlackUnlitMaterial")));
	// Upper arms, shoulder to elbow: the same sleeve as the forearm.
	for(int I:{UpperR,UpperL}){Part("Forearm");ViewParts[I]->SetMaterial(0,ViewParts[RightSleeve]->GetMaterial(0));}
	// Independent wrist space: grip, shaft and support hand all inherit the same pivot.
	C->ToolMesh->AttachToComponent(ViewParts[RightHand],FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	Rain=NewObject<UInstancedStaticMeshComponent>(C);
	Rain->SetupAttachment(C->GetRootComponent());
	Rain->SetUsingAbsoluteRotation(true);
	Rain->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rain->SetGenerateOverlapEvents(false);
	Rain->SetStaticMesh(Model("Cube"));
	Rain->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Drop.M_Drop")));
	Rain->SetCastShadow(false);
	Rain->RegisterComponent();
	for(int I=0;I<410;I++)
	{
		Drops.Emplace(Random.FRandRange(-550,550),Random.FRandRange(-550,550),Random.FRandRange(-160,600));
		Rain->AddInstance(FTransform(Drops.Last()));
	}
	Rain->SetVisibility(false);
}
void UGenesisSession::Anim(float Dt)
{
	const float T=S->Time;
	const float Speed=FMath::Clamp(float(C->GetVelocity().Size2D())/C->SprintSpeed,0.f,1.f);
	Run=FMath::FInterpTo(Run,FMath::GetMappedRangeValueClamped(FVector2D(C->WalkSpeed+40,C->SprintSpeed-60),FVector2D(0,1),float(C->GetVelocity().Size2D())),Dt,5);
	SwayLate=FMath::Vector2DInterpTo(SwayLate,C->Sway,Dt,9); // exponential easing: the same motion at 30, 60 or 120 frames a second
	const float Exert=1-C->Stamina/100.f;
	const float Breath=FMath::Sin(T*2.1f)*.48f+Exert*FMath::Sin(T*4.2f);
	if (BreathLoop){BreathLoop->SetVolumeMultiplier(.08f+.6f*Exert+.3f*Speed+(Intro>0?.55f:0));BreathLoop->SetPitchMultiplier(1+.6f*Exert);}
	if(Intro>0)
	{
		Intro=FMath::Max(0.f,Intro-Dt);
		const float Up=FMath::SmoothStep(1.3f,8.1f,10-Intro);
		C->Camera->SetRelativeLocation({12*FMath::Sin(Up*PI),0,-58+122*Up+Breath});
		C->Camera->SetRelativeRotation(FRotator(-25*(1-Up)-24*FMath::Sin(Up*PI),-20*(1-Up),-62*(1-Up)));
		if(Intro<=0)
		{
			S->Awakened=true;
			C->Camera->bUsePawnControlRotation=true;
			C->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
			C->Camera->SetRelativeRotation(FRotator::ZeroRotator);
			Save();
		}
	}
	else C->Camera->AddLocalOffset(FVector(0,0,Breath*.28f));
	OpenAmount=FMath::FInterpConstantTo(OpenAmount,C->bPack?1.f:0.f,Dt,3);
	const float Open=FMath::SmoothStep(0.f,1.f,OpenAmount);
	Equip=FMath::Max(0.f,Equip-Dt);
	const bool Pick=S->Held=="Pick", Carry=!S->Held.IsNone()&&Open<.1f&&!C->bBuild&&Pending!="Grab"&&Intro<=0;
	const float Progress=Action>0?1-Action/ActionLength:0;
	const float Reach=FMath::Sin(Progress*PI);
	const float Arc=Pending!="Chop"?0:Progress<.29f?-.49f*FMath::SmoothStep(0.f,.29f,Progress):
		Progress<.57f?FMath::Lerp(-.49f,1.f,FMath::SmoothStep(.29f,.57f,Progress)):1-FMath::SmoothStep(.57f,1.f,Progress);
	const float Rise=Intro>0?FMath::Sin((10-Intro)*PI*.1f):0.f;
	const float Bob=FMath::Cos(C->Stride)*Speed;
	// Arms have weight. They trail the body when it strafes, jumps or lands, and pump with the stride at a run.
	const FVector Local=C->GetActorRotation().UnrotateVector(C->GetVelocity());
	Lag=FMath::VInterpTo(Lag,FVector(0,FMath::Clamp(Local.Y/420,-1.,1.),FMath::Clamp(Local.Z/520,-1.,1.)),Dt,6);
	const float Pump=FMath::Sin(C->Stride)*Speed*Speed;
	const FVector Weight(0,-Lag.Y*3.2f,-Lag.Z*5.5f-3*Speed);
	FVector Hand(41+Reach*6+Pump*4.5f,21+Bob*2.6f-C->Sway.X,-16+Breath-2.6f*FMath::Abs(Bob)+C->Sway.Y);
	Hand+=Weight;
	// At a sprint the arms tuck in a little and pump up and down in turn. (A 4.5 cm drop took the empty hands out of view.)
	const float Swing=FMath::Sin(C->Stride)*2.5f*Run;
	Hand+=FVector(-2,1,-1.5f+Swing)*Run;
	// Turning the head: the hands follow late and lean into the turn, the leading hand first and more.
	const FQuat Look=FRotator(C->Sway.Y*1.3f,-C->Sway.X*1.7f,-C->Sway.X*1.2f).Quaternion();
	const FQuat LookLate=FRotator(SwayLate.Y*.9f,-SwayLate.X*1.2f,-SwayLate.X*.8f).Quaternion();
	Hand.Z-=FMath::Sin(PI*Equip/.32f)*21;
	if(!Carry) Hand+=FVector(-3,-2,-1+Rise*11); // empty hands rest in view, not below the screen
	if(Pending=="Grab"||Pending=="Build")Hand+=FVector(14,-21,22)*Reach;
	if(Pick&&Carry) Hand+=FVector(6,0,-1);
	Hand+=FVector(15,-16,4)*Arc;
	const FVector Shaft=Pick?FVector(.47,-.17,.87):FVector(.44,-.11,.89);
	const FQuat Turn=Look*FRotator(-54*Arc-Pump*6-9*Run,-14*Arc+Lag.Y*3,(Pick?0:-18*Arc)-Lag.Y*6).Quaternion(); // the swing, before the grip
	const FQuat Wrist=Turn*FRotationMatrix::MakeFromZX(Carry?Shaft:FVector(0,0,1),FVector(1,0,0)).ToQuat();
	auto Show=[&](int I,bool Visible){
		if(ViewParts[I]->IsVisible()!=Visible)ViewParts[I]->SetVisibility(Visible);
		if(I<2&&Fingers[I]&&Fingers[I]->IsVisible()!=Visible)Fingers[I]->SetVisibility(Visible);
	};
	auto Pose=[&](int I,FVector P,FQuat Q,FVector Size){
		Show(I,true);
		ViewParts[I]->SetRelativeTransform(FTransform(Q,P,Size));
	};
	C->ToolMesh->SetVisibility(Carry&&!C->bMenu&&!C->bPack);
	if(Carry)
	{
		C->ToolMesh->SetStaticMesh(Model(S->Held));
		C->ToolMesh->SetRelativeLocationAndRotation(FVector(0,0,Pick?-82:-25),FRotator(0,Pick?42:-99,0));
	}
	const bool Ready=Body!=nullptr; // the ready-made body: no glove or sleeve parts, its arms follow the grips
	FTransform Grips[2];bool Reached[2]={false,false};
	for(int Side=0;Side<2;Side++)
	{
		const int Sign=Side?-1:1;
		// ponytail: the ready-made body swings the pick one-handed; its left forearm wrung flat reaching across to the shaft.
		const bool Assist=Side&&Carry&&Pick&&!Body;
		const bool Visible=!C->bMenu&&!ShowSuit&&(Open<.99f||C->bPack); // the free hand stays in view beside an axe
		Show(Side,Visible);Show(RightSleeve+Side,Visible&&!Ready);Show(UpperR+Side,Visible&&!Ready);
		if (!Visible)continue;
		// The off hand is half a beat behind the leading one and breathes a little apart from it: two arms, not one bar.
		const float BobLeft=FMath::Cos(C->Stride+.7f)*Speed, BreathLeft=FMath::Sin(T*2.1f+.9f)*.48f+Exert*FMath::Sin(T*4.2f+.5f);
		auto P=Side?FVector(37-Pump*4.5f-2*Run,-19+BobLeft*2.6f-SwayLate.X*.6f-Run,-16.5f+BreathLeft-2.6f*FMath::Abs(BobLeft)+SwayLate.Y*.6f+11*Rise-(1.5f+Swing)*Run)+Weight:Hand;
		FQuat Q=Side?FRotator(Pump*6,15+Lag.Y*3,-Lag.Y*6).Quaternion():Wrist;
		if (Assist){P=Hand+Wrist.RotateVector(FVector(0,0,13));Q=Wrist;}
		if (Open>0)
		{
			P=FMath::Lerp(P,FVector(40,Side?-39:6,-14+Reach*4),Open);
			Q=FRotator(0,Side?30:-38,0).Quaternion();
		}
		const bool Holds=Carry&&(!Side||Assist);
		const bool Skinned=Ready||Fingers[Side];
		// Fingers close round a tool, half close into a running fist, hang a little bent at rest and open to reach.
		Curl[Side]=FMath::FInterpTo(Curl[Side],Holds?1.f:FMath::Clamp(.16f+.55f*Run-.16f*Reach,0.f,1.f),Dt,11);
		if(auto* F=Fingers[Side].Get())
		{
			const auto& Ref=F->GetSkinnedAsset()->GetRefSkeleton();
			static const TCHAR* Finger[]={TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky"),TEXT("thumb")};
			static const float Across[]={14,30,36}; // the thumb closes across the fingers, about the hand's Y (THUMB_BEND in gloves.py)
			static const float Bend[]={66,85,50};
			for(int N=0;N<5;N++)for(int K=0;K<3;K++)
			{
				const int B=F->GetBoneIndex(FName(*FString::Printf(TEXT("%s_%d"),Finger[N],K+1)));
				if(B<0||!F->BoneSpaceTransforms.IsValidIndex(B))continue;
				FQuat Above=FQuat::Identity; // the parent's turn in the hand's frame: each joint is a hinge about the hand's Z
				for(int Up=Ref.GetParentIndex(B);Up>=0;Up=Ref.GetParentIndex(Up))Above=Ref.GetRefBonePose()[Up].GetRotation()*Above;
				const float Late=FMath::Clamp(Curl[Side]*1.25f-.06f*N,0.f,1.f); // the little finger closes last
				// The thumb only closes on a tool: on an empty or running hand it rests along the first finger.
				const FQuat Hinge=N==4?FQuat(Above.UnrotateVector(FVector::RightVector),FMath::DegreesToRadians(Across[K]*FMath::Clamp(Curl[Side]*2-1,0.f,1.f)))
					:FQuat(Above.UnrotateVector(FVector::UpVector),FMath::DegreesToRadians(Bend[K]*Late*(N==3?1.15f:1)));
				F->BoneSpaceTransforms[B].SetRotation(Hinge*Ref.GetRefBonePose()[B].GetRotation());
			}
			F->MarkRefreshTransformDirty();
		}
		else if(!Ready)ViewParts[Side]->SetStaticMesh(Model(Holds?"Grip":"Open"));
		// The arm is a chain: a shoulder that stays put beside the camera, an upper arm and a forearm of fixed lengths, and
		// an elbow that bends down and out. One stretched tube from a fixed elbow read as a stick when the hand went far.
		FVector Shoulder(-6,Sign*21,-25);
		auto Bend=[&](FVector Wrist){
			const float Upper=31,Lower=27;
			// A reach past the arm's length leans the shoulder in after the hand; the elbow never locks straight.
			const float Most=(Upper+Lower)*.93f;
			Shoulder=FVector(-6,Sign*21,-25);
			if(const float Over=float((Wrist-Shoulder).Size())-Most;Over>0)Shoulder+=(Wrist-Shoulder).GetSafeNormal()*Over;
			const FVector To=Wrist-Shoulder; const float Far=FMath::Clamp(float(To.Size()),6.f,Most);
			const FVector Dir=To.GetSafeNormal();
			const float Near=(Upper*Upper-Lower*Lower+Far*Far)/(2*Far);
			const FVector Pole=FVector::VectorPlaneProject(FVector(-.2,Sign*.75,-1),Dir).GetSafeNormal();
			return Shoulder+Dir*Near+Pole*FMath::Sqrt(FMath::Max(0.f,Upper*Upper-Near*Near));
		};
		FVector Elbow=Bend(P-(P-Shoulder).GetSafeNormal()*12); // a first guess: the wrist is about 12 behind the hand's middle
		// An empty hand carries on the line of its forearm, palm turned a little down. Posed apart from the arm it sat
		// at an angle to it, and the wrist showed as an open crack.
		// The glove model is a left hand: it is the right side that is mirrored (Flip), so each palm faces inwards.
		// Empty hands are carried thumbs up, leaning a little towards each other.
		const int Flip=Ready?1:Fingers[Side]?-Sign:Sign;
		if(Open<=0&&!(Carry&&(!Side||Assist)))Q=(Side?LookLate:Look)*FRotationMatrix::MakeFromXZ(P-Elbow,Skinned?FVector(0,-.4*Sign,1):FVector(0,.6*Sign,1)).ToQuat();
		if(Holds&&Open<=0&&Skinned)
		{
			// The gloved hand is long: it turns about the shaft until it lies along its own forearm, or the wrist reads as
			// broken. The tool hangs on the right hand, so it is turned back by as much and keeps facing where it did.
			const FQuat Along=Turn*FRotationMatrix::MakeFromZX(Shaft,Turn.UnrotateVector(P-Elbow)).ToQuat();
			if(!Side)
			{
				// Under the mirrored right hand the tool is mirrored back, and its turn is written in the mirrored frame.
				const FQuat Back=(Along.Inverse()*Q)*FRotator(0,Pick?42:-99,0).Quaternion();
				C->ToolMesh->SetRelativeRotation(Ready?Back:FQuat(-Back.X,Back.Y,-Back.Z,Back.W));
				C->ToolMesh->SetRelativeScale3D(FVector(1,Ready?1:-1,1));
			}
			Q=Along;
		}
		Pose(Side,P,Q,FVector(1,Flip,1));
		Grips[Side]=FTransform(Q,P);Reached[Side]=true;
		if(Ready)continue;
		// The sleeve (3.3 cm at the wrist) closes over the glove's cuff, whose mouth is drawn in to 1.9 by 2.8 cm about (-16.3, -1.6, 0).
		const FVector Joint=P+Q.RotateVector(Fingers[Side]?FVector(-13,-1.6*Flip,0):FVector(-7,3.5*Sign,0));
		Elbow=Bend(Joint);
		const FVector Fore=Joint-Elbow; // longer than the forearm only when the hand is out of the arm's reach
		Pose(UpperR+Side,Shoulder,FRotationMatrix::MakeFromZ(Elbow-Shoulder).ToQuat(),FVector(1.3,1.3,(Elbow-Shoulder).Size()/35));
		const float Thin=1; // the sleeve model is 35 long
		Pose(RightSleeve+Side,Elbow,FRotationMatrix::MakeFromZ(Fore).ToQuat(),FVector(Thin,Thin,Fore.Size()/(Fingers[Side]?35:29)));
	}
	Show(Pack,false);
	Show(Sheet,false);
	if(C->bPack&&!ShowSuit)
	{
		// Exactly behind the window (1700 x 860 of a 1080-high screen, centred), so the world stays in view around it.
		Pose(Sheet,FVector(90,0,0),FQuat::Identity,FVector(.01,1.8*FMath::Min(1700.f,ViewW-60)/ViewW,1.8*860/ViewW));
		for(int I:{RightHand,LeftHand,RightSleeve,LeftSleeve,UpperR,UpperL})Show(I,false); // hands off the window
		Reached[0]=Reached[1]=false;
	}
	if(Ready)PoseBody(Dt,Grips,Reached,Intro<=0&&!ShowSuit);
	// A point of the craft window (1080-high units) as a place in front of the camera, Depth cm away.
	auto Hang=[&](FVector2D At,float Depth){return FVector(Depth,(At.X/ViewW-.5)*2*Depth,(540-At.Y)*2*Depth/ViewW-50*(1-Open));};
	const auto& Bag=C->Inventory->GetStacks();
	for(int I=0;I<12;I++)
	{
		const int N=BagPage*12+I;
		Show(Slot0+I,false);
		if(Open<=0||ShowSuit||!Bag.IsValidIndex(N))continue;
		auto* Mesh=Model(Bag[N].Item); if(!Mesh)continue;
		auto Bounds=Mesh->GetBounds();
		float Size=2.3f/FMath::Max(1.,Bounds.BoxExtent.GetMax());
		FQuat Q=FRotator(-9,11,56).Quaternion();
		FVector P=Hang(SlotAt(I),46);
		ViewParts[Slot0+I]->SetStaticMesh(Mesh);
		Pose(Slot0+I,P-Q.RotateVector(Bounds.Origin*Size),Q,FVector(Size));
	}
	Show(Inspected,false);
	if(Open>0 && !ShowSuit)
	{
		// The middle of the craft window: the pack item that was clicked, else what the chosen recipe makes.
		const TArray<int32> Shown=CraftList();
		const FName Item=Bag.IsValidIndex(Selected)?Bag[Selected].Item:Shown.IsValidIndex(Craft)?S->Catalog->Entries[Shown[Craft]].Item:NAME_None;
		if(auto* M=Model(Item))
		{
			auto B=M->GetBounds(); const float Size=4.6f/FMath::Max(1.,B.BoxExtent.GetMax());
			FQuat Q=FRotator(-15,T*32+Spin,16).Quaternion();
			ViewParts[Inspected]->SetStaticMesh(M);
			Pose(Inspected,Hang(ShowAt(),32)-Q.RotateVector(B.Origin*Size),Q,FVector(Size));
		}
	}
	const bool Avatar=ShowSuit&&C->bPack;
	for(int I=Helmet;I<Slot0;I++)Show(I,Avatar);
	if(Avatar)
	{
		const FQuat Q=FRotator(0,168+Spin+FMath::Sin(T)*12,0).Quaternion();
		auto Gear=[&](int I,FVector Offset){Pose(I,FVector(65,-18,-30)+Q.RotateVector(Offset*.35),Q,FVector(.35));};
		Gear(Torso,{0,0,91+Breath}); Gear(Helmet,{0,0,161+Breath});
		for(int J=0;J<2;J++)
		{
			const double Sign=J?1:-1;
			Gear(LegR+J,{0,Sign*11,49});Gear(ShinR+J,{0,Sign*11,10});
			Gear(BootR+J,{0,Sign*11,0});Gear(ArmR+J,{0,Sign*27,105});
			Gear(J,{0,Sign*26,77});Gear(RightSleeve+J,{0,Sign*28,80});
		}
	}
}
void UGenesisSession::WeatherTick(float Dt)
{
	const int Phase=Weather<0?int(S->Time/112)%5:Weather;
	Covered=false;
	for(const auto& U:S->Units)
		if ((U.Kind=="Roof"||U.Kind=="Floor")&&U.Pos.Z>C->Camera->GetComponentLocation().Z &&
			(U.Pos-C->GetActorLocation()).GetAbs().X<150 && FMath::Abs(U.Pos.Y-C->GetActorLocation().Y)<150){Covered=true;break;}
	Wet=FMath::FInterpTo(Wet,Map==0&&(Phase==2||Intro>0)?1.f:0.f,Dt,.8f); // it does not rain in the desert
	Gust=(Phase==4?2.4f:1.f)*(.75f+.23f*FMath::Sin(.68f*S->Time));
	if(Fog)Fog->SetFogDensity(FMath::FInterpTo(Fog->FogDensity,Phase==3?.19f:.027f+Wet*.048f,Dt,.4f));
	if(Soil){Soil->SetScalarParameterValue("Dryness",1-Wet*.76f);Soil->SetScalarParameterValue("SoilTint",.91f-.45f*Wet);}
	if(Needle)Needle->SetScalarParameterValue("WindIntensity",Gust*4.8f);
	if(WindLoop) WindLoop->SetVolumeMultiplier((Covered?.08f:.32f)*Gust);
	if(RainLoop) RainLoop->SetVolumeMultiplier(Wet*(Covered?.1f:.52f));
	const bool Show=Wet>.05f&&!Covered;
	if(Rain->IsVisible()!=Show)Rain->SetVisibility(Show);
	if(!Show)return;
	const float Angle=FMath::Sin(S->Time*.08f);
	for(int I=0;I<Drops.Num();I++)
	{
		FVector& D=Drops[I];
		D.Z-=Dt*(1010+I%210); D.X+=Gust*Dt*135; D.Y+=Angle*Dt*80;
		if (D.Z<-90 || D.X>600 || FMath::Abs(D.Y)>620)
			D=FVector(Random.FRandRange(-590,490),Random.FRandRange(-530,530),Random.FRandRange(410,610));
		Rain->UpdateInstanceTransform(I,FTransform(FRotator(7*Gust,0,Angle*5),D,FVector(.002,.002,.12*Wet)),false,I==Drops.Num()-1,true);
	}
}
