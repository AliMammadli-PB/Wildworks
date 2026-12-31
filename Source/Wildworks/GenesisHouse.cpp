// The player's own house (Art/blender/homestead.py): the first one he builds, and the one thing without which no age follows the Neolithic.
// There are two of it. The one built now (FGXUnit::Big) has two floors, doors between its rooms and a cellar; the small one of one room stays in older saves
// as it is, with what stands in it. Either is one unit: the shell is its body, glass, cellar and doors hang on that (the small one's door is its part).
// What the game has to know of them stands in one FPlan each, in centimetres from the middle of the floor, the front door towards +X.
// One walks down to the cellar: under the upper half of the stairs of the hall a second flight goes through the floor, turns on a landing and comes down into the
// room. The ground lies on under the house: his body takes no notice of it while he is within its walls (HouseGround), and it is not drawn where the way goes
// (Tools/ground_hole.py, MPC_House).
#include "GenesisSession.h"
#include "GenesisTables.h"
#include "GenesisCards.h"
#include "GenesisLearn.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWStream.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Landscape.h"
#include "Materials/MaterialParameterCollection.h"
#include "EngineUtils.h"
#if WITH_EDITOR
#include "StaticMeshCompiler.h"
#endif
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWHouse
{
	// The free floor of a room; so high over it is the lowest beam; so high its air goes; under a roof, how high that is at the side walls and how fast it rises from there.
	struct FRoom {double X0,X1,Y0,Y1,Floor,High,Air,Eave=0,Rises=0;};
	struct FLeaf {FName Look;FVector Hinge;float Shut,Swings;double Wide;}; // a door: how it lies in its frame, how far it opens, how wide it is. It runs from its hinge to -Y of itself
	struct FPlan
	{
		double Back,Front,Side;       // the whole of it on the ground, with porch and steps
		double Step,Deepest,StepMost; // the ground the model was drawn for; how far its stones reach down; how deep the ground may lie before the lowest step
		double Ridge,Wide;            // how high it is; round its middle no plant stays
		FVector Hearth;float Mouth;   // the kiln's own place, and which way its mouth looks there
		double SlabX0,SlabX1,SlabY0,SlabY1,SlabHigh; // the stone round it
		FVector Chimney;              // where the smoke comes out
		TArray<FRoom> Rooms;          // the ground floor first
		TArray<FBox> Keep;            // nothing is set down here: stairs, the hatch, the way of a door
		TArray<FLeaf> Leaves;         // the front door first
		bool bCellar=false;
		double WallX=0,WallY=0;       // the outer faces of its walls: within them the ground does not hold him
		TArray<FBox> Newer;           // places that were free before the stairs of the cellar were there: what stands there in an older game is moved
		FVector Top=FVector::ZeroVector,Low=FVector::ZeroVector,Loft=FVector::ZeroVector; // free floor before the way down, near its foot, and near the well upstairs
		FVector Fire=FVector::ZeroVector;float FireLook=0; // the wood generator's place in the cellar
		FVector Pot=FVector::ZeroVector; // and where the smoke of that comes out
		TArray<FVector> Lamps;                // the cellar's own light: the hooks it hangs on
		TArray<FVector4> Rooms1;              // and that of the rooms above, W: how much of it
		TArray<FVector4> Torches;             // on the way down, where no day comes under the stair; W: which way each looks from its wall
		TArray<FBox> Panes;                   // where one sees out of it: the windows and the front door, a little outside the wall
		FVector Hook=FVector::ZeroVector;    // where a lantern hangs over the first step of these stairs, so that one sees from the hall that a way goes down there
		FVector Knob=FVector::ZeroVector;     // where a cable reaches the house from outside
		FVector Chess=FVector::ZeroVector; // the table he plays the robot at; the robot sits with its back to the wall behind, he sits towards +X
		FVector Domino=FVector::ZeroVector,Domino2=FVector::ZeroVector; // the domino table, the robot towards +X; and where it goes in a house of an older game that has something standing there
	};
	constexpr double Clear=14;        // so far the ground stays under the floor
	FBox DominoBox() {return FBox(FVector(-25,10,-450),FVector(175,150,-200));}
	const FPlan& Of(bool bBig)
	{
		static const FPlan Small=[]
		{
			FPlan P={-300,510,385,45,125,75,440,500,FVector(-150,-150,5),0,-230,-54,-242,-58,5,FVector(-150,-150,527)};
			P.Rooms={FRoom{-231,231,-311,311,0,233,440}};
			P.Leaves={FLeaf{"PlayerHouseDoor",FVector(243,47.5,0),0,100,95}};
			return P;
		}();
		static const FPlan Large=[] // Art/genesis/found/models.json, "BigHouse", its points: the Y and every yaw turned round. Three rooms and the hall below, two under the roof, the cellar
		{
			FPlan P={-545,732,595,45,125,75,780,860,FVector(-320,-361,5),0,-400,-210,-529,-269,5,FVector(-320,-361,836)};
			P.Pot=FVector(-320,-447,830);
			P.Knob=FVector(-150,-574,238);
			P.Rooms={FRoom{-85,401,-140,441,0,261,285},FRoom{-401,-95,-140,531,0,261,285},FRoom{-401,55,-531,-150,0,261,285},FRoom{65,401,-531,-150,0,261,285}, // hall, sleep, work, play
				FRoom{-401,401,-35,531,290,300,480,96,.9},FRoom{-401,401,-531,-45,290,300,480,96,.9},FRoom{-470,375,-545,545,-450,253,300},
				FRoom{-35,369,419,545,-160,0,450}}; // the last: the two stairs, one over the other. Nothing is set down there
			P.Keep={FBox(FVector(-50,428,0),FVector(401,531,261)),FBox(FVector(-85,360,0),FVector(90,531,200)), // the stairs, and where one comes to the way down
				FBox(FVector(-60,435,290),FVector(322,531,390)),FBox(FVector(-140,435,290),FVector(-50,531,490)), // the well it comes up through, and its head
				FBox(FVector(-360,-490,290),FVector(-280,-318,480)),FBox(FVector(-337,-464,0),FVector(-303,-430,261)), // the chimney upstairs, the pipe of the generator below
				FBox(FVector(300,-65,0),FVector(401,65,210)),FBox(FVector(-50,-235,0),FVector(52,-85,210)),FBox(FVector(166,-235,0),FVector(268,-85,210)), // where each door turns, and before it
				FBox(FVector(-178,28,0),FVector(-30,122,210)),FBox(FVector(-56,-130,290),FVector(46,20,500)),
				FBox(FVector(90,418,-340),FVector(375,545,-150)),FBox(FVector(238,410,-450),FVector(375,545,-150)),FBox(FVector(238,120,-450),FVector(375,437,-150)), // the stairs of the cellar, the landing, and where one steps off them
				FBox(FVector(318,-545,-450),FVector(375,545,-150)), // the bare rock and what has fallen from it
				FBox(FVector(-65,185,-450),FVector(-35,215,-175)),FBox(FVector(-65,-145,-450),FVector(-35,-115,-175)),FBox(FVector(-65,409,-450),FVector(-35,439,-175)),FBox(FVector(229,409,-450),FVector(259,439,-175)),FBox(FVector(229,230,-450),FVector(259,260,-175)), // its posts
				FBox(FVector(-470,-50,-450),FVector(-210,210,-200)),DominoBox()}; // the chess table, the domino table
			// What it is furnished with: "boxes" of BigHouseThings and BigHouseCellarThings in the same file.
			static const int16 Things[][6]={{61,172,-149,-95,0,212},{-84,-39,197,327,0,213},{326,394,82,150,0,85},{348,384,160,196,0,58},{378,390,-150,-100,-2,152},{-396,-234,-201,-152,0,95},{-237,-174,-248,-203,-1,93},
				{-224,-56,-166,-150,49,169},{28,54,-456,-296,96,153},{34,47,-358,-324,75,125},{-398,-378,-24,70,157,198},{-396,-348,29,95,0,74},{-111,-96,340,470,156,167},{-139,-101,475,525,0,15},
				{-390,-315,455,519,0,23},{153,312,-387,-305,0,106},{161,211,-303,-253,0,44},{252,308,-307,-253,0,44},{210,270,-448,-388,0,44},{96,156,-380,-320,0,44},{66,84,-374,-308,135,201},
				{381,401,-480,-418,96,143},{69,175,-529,-487,0,244},{287,378,-509,-415,0,102},{389,400,-237,-215,92,161},{351,400,-398,-276,0,78},{-67,68,-523,-461,290,388},{-21,29,-458,-406,290,334},
				{36,64,-492,-471,366,376},{127,222,-360,-287,290,392},{164,228,-508,-410,290,387},{124,175,-498,-453,290,320},{-384,-328,272,328,290,354},{-384,-328,204,260,290,356},{-383,-328,137,191,290,353},
				{293,376,195,282,290,383},{331,389,86,187,290,324},{-376,-328,67,125,290,306},{-224,-112,-541,-495,-450,-344},{-450,-40,510,543,-370,-269},{-1,74,363,437,-450,-363},{77,151,363,437,-450,-363},
				{59,93,331,365,-450,-401},{-466,-425,451,485,-450,-382},{40,280,-529,-434,-450,-301},{-99,27,-534,-442,-450,-353},{-30,19,-483,-435,-450,-420}};
			for (const auto& T:Things) P.Keep.Add(FBox(FVector(T[0],T[2],T[4]),FVector(T[1],T[3],T[5])));
			P.Leaves={FLeaf{"PlayerHouseDoor",FVector(413,47.5,0),0,100,95},FLeaf{"HouseInnerDoor",FVector(-33,-145,0),90,-100,81},FLeaf{"HouseInnerDoor",FVector(183,-145,0),90,-100,81},
				FLeaf{"HouseInnerDoor",FVector(-90,117,0),0,-100,81},FLeaf{"HouseInnerDoor",FVector(-39,-40,290),90,-100,81}};
			P.bCellar=true;
			P.WallX=410;P.WallY=540;
			P.Newer={FBox(FVector(238,410,-450),FVector(375,545,-150)),FBox(FVector(238,120,-450),FVector(375,437,-150)),FBox(FVector(318,-545,-450),FVector(375,545,-150)),
				FBox(FVector(229,409,-450),FVector(259,439,-175)),FBox(FVector(229,230,-450),FVector(259,260,-175)),FBox(FVector(235,435,290),FVector(322,531,390))};
			P.Top=FVector(-50,400,0);P.Low=FVector(170,250,-450);P.Loft=FVector(180,395,290);
			P.Fire=FVector(-358,-427,-450);
			P.Chess=FVector(-340,80,-450);
			P.Domino=FVector(75,80,-450);P.Domino2=FVector(-135,-300,-450);
			P.Lamps={FVector(100,-60,-175),FVector(-250,-316,-175),FVector(110,-316,-175)}; // the one over the chess table comes with it
			P.Rooms1={FVector4(160,90,261,1),FVector4(-250,205,261,1.5),FVector4(-160,-314,261,1),FVector4(230,-314,261,1),FVector4(0,230,593,1.5),FVector4(0,-180,593,1.5)}; // "lamp_hooks"
			P.Torches={FVector4(-83,400,150,0),FVector4(361,484,-100,180),FVector4(244,235,-290,-90),FVector4(-98,533,440,-90)}; // by the opening, over the landing, on the post at the foot, at the head of the stairs upstairs
			P.Panes={FBox(FVector(440,-394,96),FVector(440,-290,192)),FBox(FVector(440,186,96),FVector(440,290,192)),FBox(FVector(-440,146,96),FVector(-440,250,192)),FBox(FVector(-440,366,96),FVector(-440,470,192)),
				FBox(FVector(-200,-570,84),FVector(-96,-570,180)),FBox(FVector(180,-570,84),FVector(284,-570,180)),FBox(FVector(-300,570,84),FVector(-196,570,180)),
				FBox(FVector(-62,-570,396),FVector(62,-570,496)),FBox(FVector(-62,570,396),FVector(62,570,496)),FBox(FVector(440,-52,10),FVector(440,52,210))};
			P.Hook=FVector(8,507,195);
			return P;
		}();
		return bBig?Large:Small;
	}
	const FPlan& Of(const FGXUnit& U) {return Of(U.Big);}
	FVector Local(const FGXUnit& U,FVector P) {return FRotator(0,U.Yaw,0).UnrotateVector(P-U.Pos);}
	FVector World(const FGXUnit& U,FVector In) {return U.Pos+FRotator(0,U.Yaw,0).RotateVector(In);}
	bool Within(const FPlan& Its,const FVector& In) {return Its.bCellar&&FMath::Abs(In.X)<Its.WallX&&FMath::Abs(In.Y)<Its.WallY&&In.Z>-600&&In.Z<320;}
	bool Over(const FRoom& R,const FVector& In,double More) {return In.X>R.X0-More&&In.X<R.X1+More&&In.Y>R.Y0-More&&In.Y<R.Y1+More;}
	// The room P is in, as the house has it, or that whose floor or wall it lies on.
	const FRoom* RoomAt(const FPlan& Its,const FVector& In,double More)
	{
		const FRoom* Best=nullptr;
		for (const double By:{0.,More}) // on the wall between two of them it is the one he stands in
		{
			for (const auto& R:Its.Rooms) if (Over(R,In,By)&&In.Z>R.Floor-10&&In.Z<R.Floor+R.Air&&(!Best||R.Floor>Best->Floor)) Best=&R;
			if (Best) break;
		}
		return Best;
	}
	FVector2D Runs(const FLeaf& L,float Open) {const FVector D=FRotator(0,L.Shut+L.Swings*Open,0).RotateVector(FVector(0,-1,0));return FVector2D(D.X,D.Y);} // from the hinge to its edge
}

FVector UGenesisSession::HouseMiddle(FVector Where,float Heading,bool bBig)
{
	const auto& Its=WWHouse::Of(bBig);
	return Where+FRotator(0,Heading,0).RotateVector(FVector((Its.Back+Its.Front)/2,0,0));
}
double UGenesisSession::HouseWide(bool bBig) {return WWHouse::Of(bBig).Wide;}
double UGenesisSession::HouseRidge(bool bBig) {return WWHouse::Of(bBig).Ridge;}
FVector UGenesisSession::HouseChimney(const FGXUnit& U,bool bBelow) {const auto& Its=WWHouse::Of(U);return WWHouse::World(U,bBelow&&Its.bCellar?Its.Pot:Its.Chimney);}
// A cable that joins what stands in the house, or in its cellar, to something outside does not run through walls and ground: it ends at the knob on the wall,
// and within the house it goes up behind the boards. In is where it is seen to do so, one for each end; zero: it hangs free.
void UGenesisSession::WireEnds(const FGXUnit& A,const FGXUnit& B,FVector& P,FVector& Q,FVector* In) const
{
	P=Hook(A);Q=Hook(B);
	auto Home=[&](const FGXUnit& U)->const FGXUnit*
	{
		if (UGenesisSave::Laid(U.Kind)||U.Kind=="PlayerHouse") return nullptr;
		for (const auto& H:S->Units) if (H.Big&&H.Kind=="PlayerHouse"&&FVector::DistSquared2D(H.Pos,U.Pos)<900.*900&&InRoom(H,U.Pos+FVector(0,0,20))) return &H;
		return nullptr;
	};
	const FGXUnit *HA=Home(A),*HB=Home(B);
	if (In) {In[0]=HA&&HA!=HB?P:FVector::ZeroVector;In[1]=HB&&HA!=HB?Q:FVector::ZeroVector;}
	if (HA==HB) return;
	if (HA) P=WWHouse::World(*HA,WWHouse::Of(*HA).Knob);
	if (HB) Q=WWHouse::World(*HB,WWHouse::Of(*HB).Knob);
}
bool UGenesisSession::HouseHolds(FVector Where,float Heading,FVector P,double More,bool bBig)
{
	const auto& Its=WWHouse::Of(bBig);
	const FVector In=FRotator(0,Heading,0).UnrotateVector(P-Where);
	return In.X>Its.Back-More&&In.X<Its.Front+More&&FMath::Abs(In.Y)<Its.Side+More;
}
// What the house would stand on: its floor lies over the ground, and the box that has to be free begins above it. A fire or a bag there was shut in underneath.
AActor* UGenesisSession::HouseShuts(FVector Where,float Heading,bool bBig) const
{
	auto Shut=[&](const FVector& P){return HouseHolds(Where,Heading,P,40,bBig)&&FMath::Abs(P.Z-Where.Z)<600;};
	for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++) if (Bodies[I].Body.IsValid()&&Shut(S->Units[I].Pos)) return Bodies[I].Body.Get();
	for (const auto& I:Items) if (I.Kind=="Bag"&&I.Model.IsValid()&&Shut(I.Model->GetActorLocation())) return I.Model.Get();
	return nullptr;
}
bool UGenesisSession::InHouse(const FGXUnit& U,FVector P)
{
	if (U.Kind!="PlayerHouse") return false;
	const auto& Its=WWHouse::Of(U);
	const FVector In=WWHouse::Local(U,P);
	return Its.Rooms.ContainsByPredicate([&](const WWHouse::FRoom& R){return WWHouse::Over(R,In,.01)&&In.Z>R.Floor-3&&In.Z<R.Floor+Its.SlabHigh+6;});
}
bool UGenesisSession::InRoom(const FGXUnit& U,FVector P)
{
	return U.Kind=="PlayerHouse"&&WWHouse::RoomAt(WWHouse::Of(U),WWHouse::Local(U,P),10)!=nullptr;
}
double UGenesisSession::HouseFloor(const FGXUnit& U,FVector P)
{
	const auto* R=WWHouse::RoomAt(WWHouse::Of(U),WWHouse::Local(U,P),40);
	return U.Pos.Z+(R?R->Floor:0);
}
// The floor lies over the highest ground under it, and its stones must reach the lowest. Before the steps the ground may not fall away.
FName UGenesisSession::HouseSits(FVector& At,float Heading,bool bBig) const
{
	const auto& Its=WWHouse::Of(bBig);
	const FRotator Lies(0,Heading,0);
	const auto* Isle=AWWIsland::Of(C);
	double Top=-1e9,Low=1e9;
	bool bWet=false;
	const int32 Rows=bBig?6:4;
	for (int32 I=0;I<=Rows;I++) for (int32 J=0;J<=Rows;J++)
	{
		const FVector P=Land(At+Lies.RotateVector(FVector(FMath::Lerp(Its.Back,Its.Front,double(I)/Rows),FMath::Lerp(-Its.Side,Its.Side,double(J)/Rows),0)));
		Top=FMath::Max(Top,P.Z);Low=FMath::Min(Low,P.Z);
		const auto* Brook=AWWStream::Of(C,P);
		bWet|=(Brook&&Brook->By(P,30))||(Isle&&Isle->Depth(P)>0);
	}
	const double Foot=Land(At+Lies.RotateVector(FVector(Its.Front-30,0,0))).Z;
	At.Z=FMath::Max(Top+WWHouse::Clear,Foot+Its.Step);
	if (Low<-1000000) return "Stand";
	if (bWet) return "Water";
	return At.Z-Low>Its.Deepest||At.Z-Foot>Its.StepMost?FName("Slope"):FName();
}
// Every thing has its own place or its own way to stand. The kiln goes on the hearth and nowhere else, the wood generator to the foot of the chimney.
// What else is set down turns its back to the nearest wall and stands against it when it is aimed near; R turns it a quarter on from there.
bool UGenesisSession::HouseSpot(FName K,const FGXUnit& U)
{
	const auto& Its=WWHouse::Of(U);
	const FRotator Lies(0,U.Yaw,0);
	const bool bBelow=WWHouse::Local(U,C->GetActorLocation()).Z<-60;
	if (K=="Kiln"||(K=="Burner"&&Its.bCellar))
	{
		const bool bKiln=K=="Kiln";
		if (bKiln==bBelow||(bKiln&&HouseFloor(U,C->GetActorLocation())>U.Pos.Z+100)) return false; // he is on another floor
		Yaw=FRotator::NormalizeAxis(U.Yaw+(bKiln?Its.Mouth:Its.FireLook));
		Placement=WWHouse::World(U,bKiln?Its.Hearth:Its.Fire);
		return true;
	}
	if (K=="Campfire") return false; // it is a house of wood
	FVector In=WWHouse::Local(U,Aim),Mid;
	const auto* Room=InHouse(U,Aim)?WWHouse::RoomAt(Its,In,40):WWHouse::RoomAt(Its,WWHouse::Local(U,C->GetActorLocation()),40); // the foot of a wall is that of the room he is in
	if (!Room) return false;
	const double Off[]={Room->X1-In.X,Room->Y1-In.Y,In.X-Room->X0,In.Y-Room->Y0}; // to the walls at +X, +Y, -X, -Y
	int32 Near=0;
	for (int32 I=1;I<4;I++) if (Off[I]<Off[Near]) Near=I;
	if (HouseWall>=0&&HouseWall<4&&Off[HouseWall]<Off[Near]+20) Near=HouseWall; // in a corner it does not turn to and fro
	HouseWall=Near;
	const auto* Mesh=Models.Find(Shown(K));
	const FVector Its1=Mesh&&*Mesh?(*Mesh)->GetBounds().BoxExtent:FVector(1);
	const float HeadTurn=K=="Bed"||Its1.X<=Its1.Y+5?0.f:-90.f; // the head of a bed is to the wall; what is long along its X has a long side to it
	Yaw=FRotator::NormalizeAxis(U.Yaw+90*Near+180+HeadTurn+90*HouseTurn);
	const FQuat Turned=FRotator(0,Yaw-U.Yaw,0).Quaternion();
	const FVector Size=RoomOf(K,FVector::ZeroVector,Turned,Mid),Ax=Turned.GetAxisX().GetAbs(),Ay=Turned.GetAxisY().GetAbs();
	constexpr double Gap=6; // the planks stand up to four centimetres inside what the plan calls the wall
	double Reach[2];
	bool bFits=true;
	for (int32 Axis=0;Axis<2;Axis++)
	{
		Reach[Axis]=Size.X*Ax[Axis]+Size.Y*Ay[Axis];
		const double Under=!Axis&&Room->Rises>0?FMath::Max(0.,(Mid.Z+Size.Z+4-Room->Eave)/Room->Rises):0; // under the roof what is tall stands further in
		const double From=(Axis?Room->Y0:Room->X0)+Reach[Axis]+Gap+Under-Mid[Axis],To=(Axis?Room->Y1:Room->X1)-Reach[Axis]-Gap-Under-Mid[Axis];
		if (From>To) {In[Axis]=(From+To)/2;bFits=false;continue;} // too big for the room
		In[Axis]=FMath::Clamp(FMath::GridSnap(In[Axis],10.),From,To);
		if (Near%2==Axis&&Off[Near]<Reach[Axis]+Under+70) In[Axis]=Near<2?To:From; // against the wall
	}
	const double X=In.X+Mid.X,Y=In.Y+Mid.Y;
	const bool bSlab=Room->Floor==0&&X+Reach[0]>Its.SlabX0&&X-Reach[0]<Its.SlabX1&&Y+Reach[1]>Its.SlabY0&&Y-Reach[1]<Its.SlabY1;
	In.Z=Room->Floor+(bSlab?Its.SlabHigh:0);
	Placement=WWHouse::World(U,In);
	const FBox Takes(FVector(X-Reach[0],Y-Reach[1],In.Z+3),FVector(X+Reach[0],Y+Reach[1],In.Z+3+2*Size.Z));
	for (const auto& Free:Its.Keep) bFits&=!Free.Intersect(Takes);
	bFits&=!Lore->Blocks(U,Takes);
	if (Its.bCellar&&K!="Burner"&&Room->Floor<0) bFits&=!FBox(Its.Fire+FVector(-120,-115,0),Its.Fire+FVector(120,115,240)).Intersect(Takes); // that place is kept for the generator
	return bFits&&In.Z-Room->Floor+Mid.Z+Size.Z<Room->High;
}
void UGenesisSession::Hang(const FGXUnit& U,FGXVisual& V)
{
	if (!V.Body.IsValid()) return;
	auto Put=[&](FName K,const FVector& At,bool bSolid)->UStaticMeshComponent*
	{
		auto* Mesh=Model(K);
		if (!Mesh) return nullptr;
		auto* M=NewObject<UStaticMeshComponent>(V.Body.Get());
		M->SetMobility(EComponentMobility::Movable);
		M->SetupAttachment(V.Body->GetStaticMeshComponent());
		M->SetStaticMesh(Mesh);
		M->SetRelativeLocation(At);
		M->SetGenerateOverlapEvents(false);
		M->SetCollisionProfileName(bSolid?"BlockAll":"NoCollision");
		M->SetCastShadow(bSolid);
		M->RegisterComponent();
		V.Body->AddInstanceComponent(M);
		return M;
	};
	const auto& Its=WWHouse::Of(U);
	Lore->Dress(U,V);
	Put(U.Big?"BigHousePanes":"PlayerHousePanes",FVector::ZeroVector,false);
	if (!U.Big)
	{
		V.Part=Spawn("PlayerHouseDoor",U.Pos,U.Yaw);
		V.Part->GetStaticMeshComponent()->SetCastShadow(true);
		SwingDoor(U,V,true); // it was made in the middle of the room, and a body that is only moved gets there with the next step of the physics
		return;
	}
	if (auto* Under=Put("BigHouseCellar",FVector::ZeroVector,true)) Under->ComponentTags.Add("Shell");
	for (const FVector& At:Its.Lamps) HouseLamp(Put("HangLamp",At,false),"Cellar"); // no day comes in there: these are the house's own, and burn while somebody is below
	for (const FVector4& At:Its.Rooms1) HouseLamp(Put("HangLamp",FVector(At),false),"Rooms",float(At.W)); // and these from dusk to dawn; what he hangs up himself comes on top
	for (const FVector4& At:Its.Torches) if (auto* Lit=Put("Torch",FVector(At),false)) {Lit->SetRelativeRotation(FRotator(0,At.W,0));HouseLamp(Lit,At.Z<-200?"Below":"Hatch",At.Z<-200?1.5f:At.Z<0?1.f:At.Z<290?.7f:.8f,1);}
	HouseLamp(Put("Lantern",Its.Hook,false),"Hatch",.55f,2);
	Put("BigHouseThings",FVector::ZeroVector,true);Put("BigHouseCellarThings",FVector::ZeroVector,true); // what it is furnished with
	for (const TCHAR* Hand:{TEXT("ClockHour"),TEXT("ClockMinute")}) if (auto* M=Put(Hand,FVector(102,-508,102.73),false)) M->ComponentTags.Add(Hand); // of the clock on the bookcase: FGXParlour::Hands turns them
	Tables->ChessDress(U,V,FTransform(FRotator(0,180,0),Its.Chess));
	bool bTaken=false;
	for (const auto& Other:S->Units) bTaken|=Other.Id!=U.Id&&WWHouse::DominoBox().ExpandBy(FVector(30,30,20)).IsInside(WWHouse::Local(U,Other.Pos));
	Tables->DominoDress(U,V,FTransform(bTaken?Its.Domino2:Its.Domino),bTaken);
	V.Leaves.Reset();V.Ajar.Reset();
	for (int32 I=0;I<Its.Leaves.Num();I++)
	{
		V.Leaves.Add(Put(Its.Leaves[I].Look,Its.Leaves[I].Hinge,true));
		V.Ajar.Add(I?(U.Doors>>I)&1?1.f:0.f:U.Progress);
	}
	SwingDoor(U,V,true);
}
void UGenesisSession::SwingDoor(const FGXUnit& U,FGXVisual& V,bool bAtOnce) const
{
	const auto& Its=WWHouse::Of(U);
	const auto How=bAtOnce?ETeleportType::TeleportPhysics:ETeleportType::None;
	if (V.Part.IsValid()) V.Part->SetActorLocationAndRotation(WWHouse::World(U,Its.Leaves[0].Hinge),FRotator(0,U.Yaw+U.Progress*Its.Leaves[0].Swings,0),false,nullptr,How);
	for (int32 I=0;I<V.Leaves.Num()&&I<Its.Leaves.Num();I++) if (V.Leaves[I].IsValid())
		V.Leaves[I]->SetRelativeRotation(FRotator(0,Its.Leaves[I].Shut+(I?V.Ajar[I]:U.Progress)*Its.Leaves[I].Swings,0),false,nullptr,How);
}
// The door he looks at, or its frame: 0 the front door, then those inside. -1: none.
int32 UGenesisSession::HouseDoor(const FGXUnit& U) const
{
	const auto& Its=WWHouse::Of(U);
	const int32* At=S->Index.Find(U.Id);
	const auto* V=At&&Bodies.IsValidIndex(*At)?&Bodies[*At]:nullptr;
	if (V&&V->Part.IsValid()&&V->Part.Get()==Focus.Get()) return 0;
	const FVector In=WWHouse::Local(U,Aim);
	int32 Best=-1;
	double Close1=26;
	for (int32 I=0;I<Its.Leaves.Num();I++)
	{
		const auto& L=Its.Leaves[I];
		if (In.Z<L.Hinge.Z-15||In.Z>L.Hinge.Z+230) continue;
		const FVector2D P(In.X-L.Hinge.X,In.Y-L.Hinge.Y);
		const float Open=I?V&&V->Ajar.IsValidIndex(I)?V->Ajar[I]:0.f:U.Progress;
		for (const FVector2D& D:{WWHouse::Runs(L,0),WWHouse::Runs(L,Open)}) // its frame, and where it stands
			if (const double Far=(P-D*FMath::Clamp(P|D,0.,L.Wide)).Size();Far<Close1) {Close1=Far;Best=I;}
	}
	return Best;
}
FString UGenesisSession::HouseSays(const FGXUnit& U) const
{
	if (const FString Table=Tables->ChessSays(U);!Table.IsEmpty()) return Table;
	if (const FString Table=Tables->DominoSays(U);!Table.IsEmpty()) return Table;
	if (const FString Board=Lore->Says(U);!Board.IsEmpty()) return Board;
	if (const FString Thing=Parlour->Says(U);!Thing.IsEmpty()) return Thing;
	const int32 Its=HouseDoor(U);
	const bool Open=Its==0?U.Open:Its>0&&((U.Doors>>Its)&1);
	return Name(U.Kind)+(Its<0?FString():Open?GX("     E   Qapını bağla","     E   Close the door","     E   Kapıyı kapat"):GX("     E   Qapını aç","     E   Open the door","     E   Kapıyı aç"))+GX("     X   Sök","     X   Take down","     X   Sök");
}
void UGenesisSession::HouseLeaves(TFunctionRef<void(FName,const FVector&,float)> Each)
{
	for (const auto& L:WWHouse::Of(true).Leaves) Each(L.Look,L.Hinge,L.Shut);
}
void UGenesisSession::HouseUse(FGXUnit& U)
{
	if (!Tables->ChessSays(U).IsEmpty()) {Tables->ChessUse(U);return;}
	if (!Tables->DominoSays(U).IsEmpty()) {Tables->DominoUse(U);return;}
	if (!Lore->Says(U).IsEmpty()) {Lore->Use(U);return;}
	if (Parlour->Use(U)) return;
	const int32 Which=HouseDoor(U);
	if (Which<0) return;
	if (Which==0) U.Open=!U.Open; else U.Doors^=1<<Which;
	Clatter(TEXT("door_creak"),2,TEXT("creak"),3,WWHouse::World(U,WWHouse::Of(U).Leaves[Which].Hinge)+FVector(0,0,110),.5f,1.f,false);
}
// Whether the lamps of its cellar are to be seen from P, and those of the rooms above: on the stairs both are.
bool UGenesisSession::HouseShows(const FGXUnit& U,const FVector& P,bool bBelow)
{
	const auto& Its=WWHouse::Of(U);
	const FVector In=WWHouse::Local(U,P);
	if (!Its.bCellar||!WWHouse::Within(Its,In)) return !bBelow;
	return bBelow?In.Z<60||(In.Z<250&&In.X>-85&&In.X<100&&In.Y>330):In.Z>-250; // he stands with his middle 88 over the floor
}
// P is under the floor of a big house, on its stairs or in its cellar.
bool UGenesisSession::HouseUnder(const FGXUnit& U,const FVector& P)
{
	const auto& Its=WWHouse::Of(U);
	const FVector In=WWHouse::Local(U,P);
	return U.Kind=="PlayerHouse"&&WWHouse::Within(Its,In)&&In.Z<0;
}
// The ground lies on under his house, and its way down goes through it. For whoever asks what lies under P within its walls, the ground is not there.
void UGenesisSession::SkipGround(FCollisionQueryParams& Q,const FVector& P) const
{
	for (const auto& U:S->Units)
	{
		if (U.Kind!="PlayerHouse"||!U.Big||!WWHouse::Within(WWHouse::Of(U),WWHouse::Local(U,P))) continue;
		for (TActorIterator<ALandscapeProxy> A(C->GetWorld());A;++A) Q.AddIgnoredActor(*A);
		return;
	}
}
// Without ground_hole.py the land lies in the opening over the stairs. Where he looks into it and sees nothing of the land through a window or a door, the land can be taken away
// unseen, and he sees the steps before he is on them.
bool UGenesisSession::HouseGlance(const FGXUnit& U) const
{
	const auto& Its=WWHouse::Of(U);
	const FVector Eye1=C->Camera->GetComponentLocation(),Look1=C->Camera->GetForwardVector();
	const double Cone=FMath::Cos(FMath::Atan(FMath::Tan(FMath::DegreesToRadians(double(C->Camera->FieldOfView)/2))*1.15)+.1); // out to the corners of the picture and a little over
	FCollisionQueryParams Q;
	Q.AddIgnoredActor(C.Get());
	auto Sees=[&](const FVector& In)
	{
		const FVector To=WWHouse::World(U,In);
		if (((To-Eye1).GetSafeNormal()|Look1)<Cone) return false;
		FHitResult H;
		return !C->GetWorld()->LineTraceSingleByChannel(H,Eye1,To,ECC_Visibility,Q);
	};
	bool bWay=false;
	for (const double X:{-10.,40.,90.,150.,220.}) for (const double Y:{452.,487.,520.}) bWay=bWay||Sees(FVector(X,Y,-6)); // over the ground: it is never nearer to the floor than Clear
	if (!bWay) return false;
	for (const FBox& P:Its.Panes)
		for (int32 I=0;I<9;I++)
		{
			const FVector Part(I%3*.47+.03,I/3*.47+.03,0),Size=P.GetSize();
			if (Sees(P.Min+(Size.X>1?FVector(Size.X*Part.X,0,Size.Z*Part.Y):FVector(0,Size.Y*Part.X,Size.Z*Part.Y)))) return false;
		}
	return true;
}
// His body goes through the ground within the walls of a big house and nowhere else. Every one at a game sees to himself, at the house he is in.
// What is seen: the grounds of the island leave out the way down of the house that MPC_House names, that is the one nearest to him: into another nobody sees from there.
// Where the grounds cannot do that (Tools/ground_hole.py has not been run) the land is not drawn while he is on the way down: from there nothing of it is to be seen.
void UGenesisSession::HouseGround()
{
	const FVector Me=C->GetActorLocation();
	const FGXUnit* Near=nullptr;
	double Best=20000.*20000;
	for (const auto& U:S->Units) if (U.Kind=="PlayerHouse"&&U.Big) if (const double Far=FVector::DistSquared2D(U.Pos,Me);Far<Best) {Best=Far;Near=&U;}
	const FVector In=Near?WWHouse::Local(*Near,Me):FVector::ZeroVector;
	const bool bIn=Near&&!C->bSwim&&WWHouse::Within(WWHouse::Of(*Near),In);
	if (bIn!=bGroundOff||(bIn&&(GroundLook+=C->GetWorld()->GetDeltaSeconds())>1)) // now and then again: a piece of land may have been brought in since
	{
		GroundLook=0;bGroundOff=bIn;
		for (TActorIterator<ALandscapeProxy> A(C->GetWorld());A;++A) C->GetCapsuleComponent()->IgnoreActorWhenMoving(*A,bIn);
	}
	const FLinearColor At=Near?FLinearColor(float(Near->Pos.X),float(Near->Pos.Y),float(Near->Yaw),1):FLinearColor(0,0,0,0);
	if (!Holes&&!bHoles) Holes=LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Genesis/MPC_House.MPC_House"),nullptr,LOAD_NoWarn|LOAD_Quiet);
	if (!bHoles||!At.Equals(HoleAt,.001f))
	{
		if (!bHoles) UE_LOG(LogTemp,Display,TEXT("WW house: the ground %s"),Holes?TEXT("leaves out the way to the cellar (MPC_House)"):TEXT("has no hole, Tools/ground_hole.py was not run: it is not drawn while he looks into the way down or is on it"));
		bHoles=true;HoleAt=At;
		if (Holes)
		{
			const double Turn=FMath::DegreesToRadians(double(At.B));
			UKismetMaterialLibrary::SetVectorParameterValue(C,Holes,"HouseAt",At);
			UKismetMaterialLibrary::SetVectorParameterValue(C,Holes,"HouseTurn",FLinearColor(float(FMath::Cos(Turn)),float(FMath::Sin(Turn)),0,0));
		}
	}
	if (Holes) return;
	bool bHide=bIn&&In.Z<80&&In.Z>-150&&In.X>-60&&In.Y>419; // his feet are lower than the floor, his eyes may still be over the ground
	GlanceRest=FMath::Max(0.f,GlanceRest-C->GetWorld()->GetDeltaSeconds());
	if (!bHide&&bIn&&In.Z>=80&&(bLandHid||GlanceRest<=0)) // hidden, it has to be back in the same frame a window comes into sight; hiding it has time
	{
		bHide=HouseGlance(*Near);
		if (!bLandHid) GlanceRest=.1f;
	}
	if (bHide==bLandHid) return;
	if (!bHide) GlanceRest=.4f;
	bLandHid=bHide;
	for (TActorIterator<ALandscapeProxy> A(C->GetWorld());A;++A) A->SetActorHiddenInGame(bHide);
}
// The big house of an older game had no stairs to its cellar, and the opening upstairs was shorter. What stands or lies where they are now is moved to the next free place on
// the same floor, with all that is in it and on it, and so is he himself. Called when a game is opened, before anything of it is in the world.
void UGenesisSession::HouseMend()
{
	for (int32 H=0;H<S->Units.Num();H++)
	{
		const FGXUnit U=S->Units[H];
		if (U.Kind!="PlayerHouse"||!U.Big) continue;
		const auto& Its=WWHouse::Of(U);
		auto Floor=[&](const FVector& In)->const WWHouse::FRoom* {for (const auto& R:Its.Rooms) if (R.High>0&&WWHouse::Over(R,In,12)&&FMath::Abs(In.Z-R.Floor)<14) return &R;return nullptr;}; // it stands on the floor itself. Who is on the stairs is not
		auto Takes=[&](const FGXUnit& Of,const FVector& In)
		{
			Model(Shape(Of.Kind,Of.Big)); // nothing has asked for it yet, and without it its size is not known
			FVector Mid;
			const FQuat Turned=FRotator(0,Of.Yaw-U.Yaw,0).Quaternion();
			const FVector Half=RoomOf(Of.Kind,FVector::ZeroVector,Turned,Mid),Ax=Turned.GetAxisX().GetAbs(),Ay=Turned.GetAxisY().GetAbs();
			const FVector Wide(Half.X*Ax.X+Half.Y*Ay.X,Half.X*Ax.Y+Half.Y*Ay.Y,Half.Z);
			return FBox(In+Mid-Wide+FVector(0,0,3),In+Mid+Wide+FVector(0,0,3));
		};
		auto Meets=[](const TArray<FBox>& All,const FBox& B){for (const auto& One:All) if (One.Intersect(B)) return true;return false;};
		for (int32 N=0;N<S->Units.Num();N++)
		{
			const FGXUnit X=S->Units[N];
			if (N==H||X.Kind=="PlayerHouse"||UGenesisSave::Laid(X.Kind)) continue;
			const FVector In=WWHouse::Local(U,X.Pos);
			const auto* R=Floor(In);
			if (!R||!Meets(Its.Newer,Takes(X,In))) continue;
			TArray<FBox> Stands;
			for (int32 K=0;K<S->Units.Num();K++) if (K!=N&&K!=H&&S->Units[K].Parent!=X.Id&&!UGenesisSave::Laid(S->Units[K].Kind)&&FVector::DistSquared2D(S->Units[K].Pos,U.Pos)<900.*900) Stands.Add(Takes(S->Units[K],WWHouse::Local(U,S->Units[K].Pos)));
			FVector Best=In;
			double Least=1e12;
			for (double PX=R->X0+10;PX<R->X1;PX+=10) for (double PY=R->Y0+10;PY<R->Y1;PY+=10)
			{
				const FVector P(PX,PY,In.Z);
				const double Off=FVector::DistSquared2D(P,In);
				if (Off>=Least) continue;
				const FBox B=Takes(X,P);
				const double Under=R->Rises>0?FMath::Max(0.,(B.Max.Z-R->Floor+4-R->Eave)/R->Rises):0;
				if (B.Min.X<R->X0+4+Under||B.Max.X>R->X1-4-Under||B.Min.Y<R->Y0+4||B.Max.Y>R->Y1-4||Meets(Its.Keep,B)||Meets(Stands,B)) continue;
				Best=P;Least=Off;
			}
			if (Least>1e11) {UE_LOG(LogTemp,Warning,TEXT("WW house: no other place for %s, it stays on the stairs"),*X.Kind.ToString());continue;}
			const FVector By=WWHouse::World(U,Best)-X.Pos;
			S->Units[N].Pos+=By;
			const FBox Was=Takes(X,In);
			auto Over1=[&](const FVector& P){const FVector At=WWHouse::Local(U,P);return At.X>Was.Min.X&&At.X<Was.Max.X&&At.Y>Was.Min.Y&&At.Y<Was.Max.Y&&At.Z>In.Z+14&&At.Z<Was.Max.Z+20;}; // a lamp on a chest
			for (auto& On:S->Units) if (On.Id!=X.Id&&(On.Parent==X.Id||Over1(On.Pos))) On.Pos+=By;
			for (auto& D:S->Drops) if (Over1(D.Pos)) D.Pos+=By;
			UE_LOG(LogTemp,Display,TEXT("WW house: %s stood where the stairs are now, moved by %.0f cm"),*X.Kind.ToString(),By.Size());
		}
		auto Moves=[&](FVector& P,double Up)
		{
			const FVector In=WWHouse::Local(U,P-FVector(0,0,Up));
			const auto* R=Floor(In);
			if (!R||!Meets(Its.Newer,FBox(In-FVector(30,30,0),In+FVector(30,30,60)))) return;
			P=WWHouse::World(U,R->Floor<0?Its.Low:Its.Loft)+FVector(0,0,In.Z-R->Floor+Up);
		};
		for (auto& D:S->Drops) Moves(D.Pos,0);
		Moves(S->Location,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	}
}
void UGenesisSession::HouseTick(float Dt)
{
	HouseGround();
	for (int32 N=0;N<S->Units.Num()&&N<Bodies.Num();N++) // the doors inside
	{
		const auto& U=S->Units[N];
		if (U.Kind!="PlayerHouse"||!U.Big) continue;
		auto& V=Bodies[N];
		if (V.Body.IsValid())
		{
			const FVector Me1=C->GetActorLocation();
			const bool bUpper=HouseShows(U,Me1,false);
			auto Burn=[&](FName Which,bool bOn){for (auto* Part:V.Body->GetComponentsByTag(USceneComponent::StaticClass(),Which)) if (auto* Of=Cast<USceneComponent>(Part);Of->IsVisible()!=bOn) Of->SetVisibility(bOn);};
			const double Off=FVector::Dist2D(Me1,U.Pos);
			const float Now=Hour();
			Burn("Cellar",HouseShows(U,Me1,true));Burn("Below",HouseShows(U,Me1,true));Burn("Hatch",Off<2000);Burn("Rooms",Off<9000&&bUpper&&(Now>18.2f||Now<6.3f)); // the windows are lit when he comes home
		}
		bool bMoves=false;
		for (int32 I=1;I<V.Ajar.Num();I++)
		{
			const float Was=V.Ajar[I],To=(U.Doors>>I)&1?1.f:0.f;
			if (Was==To) continue;
			V.Ajar[I]=FMath::FInterpConstantTo(Was,To,Dt,2.2f);bMoves=true;
			if (V.Ajar[I]<=0) Clatter(TEXT("door_shut"),3,TEXT("impact_wood_heavy"),5,WWHouse::World(U,WWHouse::Of(U).Leaves[I].Hinge)+FVector(0,0,110),.45f,1.05f,false);
		}
		if (bMoves) SwingDoor(U,V);
	}
	// Whoever is under the ground by a house and yet not in its cellar has fallen out of it, or it was taken down over him.
	if ((HouseLook-=Dt)>0||!Alive()||C->bSwim) return;
	HouseLook=1;
	const FVector Me=C->GetActorLocation();
	const FGXUnit* By=nullptr;
	for (const auto& U:S->Units)
	{
		if (HouseUnder(U,Me)&&InRoom(U,Me)) {HouseSunk=0;bCellar=true;return;}
		if (U.Kind=="PlayerHouse"&&U.Big&&Me.Z<U.Pos.Z-150&&HouseHolds(U.Pos,U.Yaw,Me,300,true)) // no ground lies so deep under its floor
		{
			if (InRoom(U,Me)) {HouseSunk=0;bCellar=true;return;}
			By=&U;
		}
	}
	if (!By&&!bCellar) {HouseSunk=0;return;}
	const FVector Top=Land(Me);
	if (Top.Z<-1000000||Me.Z>Top.Z-60||InMine(Me)) {HouseSunk=0;bCellar=false;return;}
	if (++HouseSunk<2) return;
	HouseSunk=0;bCellar=false;
	C->GetCharacterMovement()->StopMovementImmediately();
	if (By) C->SetActorLocation(WWHouse::World(*By,WWHouse::Of(*By).Top)+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),false,nullptr,ETeleportType::TeleportPhysics);
	else C->SetActorLocation(Top+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+6),false,nullptr,ETeleportType::TeleportPhysics);
}

// Part of -gxeratest: he can afford it with a stone axe, it stands on the land, he walks in by the door, and his things fit into it.
void UGenesisSession::HouseTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS HOUSE ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS HOUSE FAIL: %s"),What);}};
	const auto* D=S->Def("PlayerHouse");
	Expect(D&&D->Era==1&&D->Requires.IsNone(),TEXT("it is known in the Neolithic and needs no bench"));
	if (!D) return;
	int32 Weighs=0;
	bool bReach=true;
	for (const auto& T:D->Cost)
	{
		Weighs+=T.Count;
		const auto* Of=S->Def(T.Item);
		bReach&=Of&&Of->Era<=1&&Of->Requires.IsNone()&&T.Item!="Clay"&&!T.Item.ToString().EndsWith(TEXT("Ore"))&&T.Item!="Coal"; // these want a pickaxe
	}
	Expect(bReach&&Weighs>250&&Weighs<=500&&WWStacks::Count(D->Cost,"Rope")>4,TEXT("the stone axe is enough for all of it, and it takes two loads"));
	Expect(Model("PlayerHouse")&&Model("PlayerHouseDoor")&&Model("PlayerHousePanes"),TEXT("the models of the small one are there"));
	const bool bBig=Shape("PlayerHouse")!="PlayerHouse";
	const auto& Its=WWHouse::Of(bBig);
	bool bAll=bBig&&Model("BigHousePanes")&&Model("BigHouseCellar");
	for (const auto& L:Its.Leaves) bAll&=Model(L.Look)!=nullptr;
	Expect(bAll,TEXT("and those of the big one"));
	if (!Model("PlayerHouse")||!Model("PlayerHouseDoor")) return;
	const auto& Down=Its.Rooms[0];

	const FVector Here=C->GetActorLocation();
	const float Head=30;
	FVector Spot=FVector::ZeroVector;
	bool bFound=false;
	for (int32 I=0;I<500&&!bFound;I++)
	{
		Spot=Land(Here+FRotator(0,137.5f*I,0).Vector()*(1200+40.*I));
		if (Spot.Z<-1000000||!HouseSits(Spot,Head,bBig).IsNone()) continue;
		FVector Mid;
		const FQuat R=FRotator(0,Head,0).Quaternion();
		const FVector Half=RoomOf("PlayerHouse",Spot,R,Mid);
		FCollisionQueryParams Q;Q.AddIgnoredActor(C);
		bFound=!Blocked(Mid,R,Half,Q)&&PlotAt("PlayerHouse",Spot,Head,0)<0;
	}
	Expect(bFound,TEXT("there is room for it within two hundred metres"));
	if (!bFound) return;
	UE_LOG(LogTemp,Display,TEXT("GENESIS HOUSE the nearest place found for it is %.0f m away"),FVector::Dist2D(Spot,Here)/100);
	const auto Bag=C->Inventory->GetStacks(),Made1=S->Made;
	const auto Miles=S->Milestones;
	const int32 Had=S->Units.Num(),WasUnit=Unit;
	const float WasYaw=Yaw;const FVector WasAim=Aim,WasPlace=Placement;
	AddUnit("PlayerHouse",Spot,Head,0,0,bBig);
	const FGXUnit U=S->Units.Last();
	auto At=[&](double X,double Y,double Z){return U.Pos+FRotator(0,Head,0).RotateVector(FVector(X,Y,Z));};
	Expect(Bodies.Last().Body.IsValid()&&(Bodies.Last().Part.IsValid()||(Bodies.Last().Leaves.Num()==Its.Leaves.Num()&&Bodies.Last().Leaves[0].IsValid())),TEXT("it has a body and a door"));
	Expect(InHouse(U,At(Down.X1-60,0,0))&&InHouse(U,At(Down.X0+8,Down.Y1-11,0))&&!InHouse(U,At(Its.Front-60,0,0))&&!InHouse(U,At(Down.X1-60,0,200)),TEXT("its floor is known"));
	for (const auto& R:Its.Rooms) if (R.High>0) Expect(InHouse(U,At(R.X1-20,R.Y1-20,R.Floor))&&InRoom(U,At(R.X1-20,R.Y1-20,R.Floor+165))&&FMath::Abs(HouseFloor(U,At(R.X1-20,R.Y1-20,R.Floor+1))-U.Pos.Z-R.Floor)<1,*FString::Printf(TEXT("so is that of the room at %.0f"),R.Floor));
	Expect(InRoom(U,At(Down.X1-60,0,165))&&!InRoom(U,At(Its.Front-80,0,165)),TEXT("under its roof he is indoors, on the porch not"));
	const float Radius=C->GetCapsuleComponent()->GetScaledCapsuleRadius(),Tall=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const auto Man=FCollisionShape::MakeCapsule(Radius,Tall);
	FCollisionQueryParams Q1;Q1.AddIgnoredActor(C);
	FHitResult H1;
	const FVector Sill=Its.Leaves[0].Hinge-FVector(0,Its.Leaves[0].Wide/2,0);
	auto Walks=[&]{return !C->GetWorld()->SweepSingleByChannel(H1,At(Sill.X+117,Sill.Y,Tall+8),At(Sill.X-143,Sill.Y,Tall+8),FQuat::Identity,ECC_Pawn,Man,Q1);};
#if WITH_EDITOR
	if (auto* Shell=Bodies.Last().Body.IsValid()?Bodies.Last().Body->GetStaticMeshComponent():nullptr) // the editor may still be building it, and until then it has no body
	{
		UStaticMesh* Its1=Shell->GetStaticMesh();
		FStaticMeshCompilingManager::Get().FinishCompilation(MakeArrayView(&Its1,1));
		Shell->RecreatePhysicsState();
	}
#endif
	Expect(C->GetWorld()->LineTraceSingleByChannel(H1,At(Sill.X-100,Sill.Y,160),At(Sill.X-100,Sill.Y,-60),ECC_Visibility,Q1)&&FMath::Abs(H1.ImpactPoint.Z-U.Pos.Z)<4,TEXT("he stands on its floor"));
	Expect(C->GetWorld()->LineTraceSingleByChannel(H1,At(Sill.X-100,Sill.Y,160),At(Sill.X-100,Sill.Y,900),ECC_Visibility,Q1),TEXT("the roof is over his head"));
#if WITH_EDITOR
	UStaticMesh* Leaf=Model(Its.Leaves[0].Look); // the editor may still be building it, and until then it has no body
	FStaticMeshCompilingManager::Get().FinishCompilation(MakeArrayView(&Leaf,1));
	if (Bodies.Last().Part.IsValid()) Bodies.Last().Part->GetStaticMeshComponent()->RecreatePhysicsState();
	if (Bodies.Last().Leaves.Num()&&Bodies.Last().Leaves[0].IsValid()) Bodies.Last().Leaves[0]->RecreatePhysicsState();
#endif
	Expect(!Walks(),TEXT("the shut door stops him"));
	S->Units.Last().Progress=1;SwingDoor(S->Units.Last(),Bodies.Last(),true);
	Expect(Walks(),TEXT("through the open one he walks in"));
	S->Units.Last().Progress=0;SwingDoor(S->Units.Last(),Bodies.Last(),true);
	const FVector Was1=C->GetActorLocation();
	auto Stands=[&](const FVector& In){C->SetActorLocation(At(In.X,In.Y,In.Z+Tall+4),false,nullptr,ETeleportType::TeleportPhysics);};
	Stands(FVector(Sill.X-100,Sill.Y,0));
	Yaw=Head;Aim=At(Down.X1-60,40,0);
	Expect(HouseSpot("Kiln",U)&&FVector::Dist(Placement,WWHouse::World(U,Its.Hearth))<1,TEXT("the kiln goes on the hearth, wherever he looks"));
	Expect(!HouseSpot("Campfire",U),TEXT("no open fire in a house of wood"));
	if (Its.bCellar)
	{
		Expect(LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Genesis/MPC_House.MPC_House"),nullptr,LOAD_NoWarn|LOAD_Quiet)!=nullptr,TEXT("the ground leaves out the way to the cellar (Tools/ground_hole.py was run)"));
		Expect(!HouseSpot("Burner",U),TEXT("the wood generator is not for the living room"));
		Stands(Its.Low);Aim=At(Its.Low.X,Its.Low.Y,Its.Low.Z);
		Expect(InRoom(U,C->GetActorLocation())&&HouseSpot("Burner",U),TEXT("below it has its place"));
		Stands(Its.Top);
		Expect(InRoom(U,C->GetActorLocation()),TEXT("before the way down he is in the house"));
		// His body on both stairs as it walks: a step up, on, and down again, the ground left out as it is for him.
		FCollisionQueryParams Q2=Q1;
		SkipGround(Q2,C->GetActorLocation());
		auto Goes=[&](TArray<FVector> Way,double Ends)
		{
			FVector P=At(Way[0].X,Way[0].Y,Way[0].Z+Tall+3);
			auto Move=[&](const FVector& By){FHitResult H2;const bool bMet=C->GetWorld()->SweepSingleByChannel(H2,P,P+By,FQuat::Identity,ECC_Pawn,Man,Q2);P+=By*(bMet?FMath::Max(0.,H2.Time-.02):1.);return !bMet;};
			for (int32 I=1;I<Way.Num();I++)
			{
				for (int32 N=0;N<400;N++)
				{
					const FVector To=At(Way[I].X,Way[I].Y,0)-P,By=FVector(To.X,To.Y,0).GetClampedToMaxSize(5);
					if (By.Size()<1) break;
					const double Was2=P.Z;
					Move(FVector(0,0,43));
					const bool bOn=Move(By);
					Move(FVector(0,0,Was2-P.Z-(bOn?50:0)));
					if (!bOn&&FMath::Abs(P.Z-Was2)<.5) {UE_LOG(LogTemp,Display,TEXT("GENESIS HOUSE he stops at %s of the house"),*WWHouse::Local(U,P).ToCompactString());return false;}
				}
			}
			return FMath::Abs(WWHouse::Local(U,P).Z-Tall-Ends)<12;
		};
		Expect(Goes({FVector(356,484,0),FVector(-88,480,0)},290),TEXT("he walks up to the second floor"));
		Expect(Goes({FVector(-88,480,290),FVector(356,484,0)},0),TEXT("and down again"));
		Expect(Goes({FVector(-50,400,0),FVector(-50,484,0),FVector(305,484,0),FVector(305,150,0)},-450),TEXT("he walks down to the cellar"));
		Expect(Goes({FVector(305,150,-450),FVector(305,484,0),FVector(-50,484,0),FVector(-50,400,0)},0),TEXT("and up into the hall"));
		// A chest of an older game that stands where the stairs are now.
		{
			auto Old=S->Units;auto Lay=S->Drops;const FVector Was2=S->Location;
			auto& Box=S->Units.AddDefaulted_GetRef();
			Box.Id=S->NextId+50;Box.Kind="Chest";Box.Pos=At(270,380,-450);Box.Yaw=Head;Box.Input={{"Wood",7}};
			S->Location=At(300,360,-450+Tall);
			HouseMend();
			const FVector Now1=WWHouse::Local(U,S->Units.Last().Pos),Me2=WWHouse::Local(U,S->Location);
			Expect(FMath::Abs(Now1.Z+450)<1&&(Now1.X<238||Now1.Y<120)&&S->Units.Last().Input.Num()==1&&FVector::Dist(Me2,Its.Low+FVector(0,0,Tall))<2,TEXT("what stood there in an older game is moved, and he too"));
			S->Units=Old;S->Drops=Lay;S->Location=Was2;
		}
	}
	for (FName K:{FName("Bed"),FName("Chest"),FName("Bench")})
	{
		FVector Mid;
		Yaw=Head;HouseTurn=0;HouseWall=-1;Aim=At(Down.X1-6,Down.Y1-11,0);
		const bool bFits=Model(K)&&HouseSpot(K,U);
		const FVector Half=RoomOf(K,Placement,FRotator(0,Yaw,0).Quaternion(),Mid);
		Expect(bFits&&!Blocked(Mid+FVector(0,0,4),FRotator(0,Yaw,0).Quaternion(),Half-FVector(1,1,4),Q1),*FString::Printf(TEXT("%s fits into the corner, clear of the walls"),*K.ToString()));
	}
	Aim=At(Down.X1-60,0,0);
	Expect(!HouseSpot("Windmill",U),TEXT("a windmill does not"));
	C->SetActorLocation(Was1,false,nullptr,ETeleportType::TeleportPhysics);
	C->Inventory->SetStacks({});
	Unit=S->Units.Num()-1;Remove();
	bool bBack=S->Units.Num()==Had&&Bodies.Num()==Had;
	for (const auto& T:D->Cost) bBack&=C->Inventory->CountOf(T.Item)>=T.Count;
	Expect(bBack,TEXT("taken down it gives back what it cost"));
	C->Inventory->SetStacks(Bag);S->Made=Made1;S->Milestones=Miles;Unit=WasUnit;Yaw=WasYaw;Aim=WasAim;Placement=WasPlace;
#endif
}
#undef GX
