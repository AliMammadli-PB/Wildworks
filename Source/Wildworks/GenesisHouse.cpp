// The player's own house (Art/blender/homestead.py): the first one he builds, and the one thing without which no age follows the Neolithic.
// There are two of it. The one built now (FGXUnit::Big) has two floors, doors between its rooms and a cellar; the small one of one room stays in older saves
// as it is, with what stands in it. Either is one unit: the shell is its body, glass, cellar and doors hang on that (the small one's door is its part).
// What the game has to know of them stands in one FPlan each, in centimetres from the middle of the floor, the front door towards +X.
// The cellar lies wholly under the ground, and the ground has no hole: its hatch and its trapdoor stay shut, and E takes him through in a moment of dark.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWStream.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#if WITH_EDITOR
#include "StaticMeshCompiler.h"
#endif
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWHouse
{
	// The free floor of a room; so high over it is the lowest beam; so high its air goes; under a roof, how high that is at the side walls and how fast it rises from there.
	struct FRoom {double X0,X1,Y0,Y1,Floor,High,Air,Eave=0,Rises=0;};
	struct FLeaf {FName Look;FVector Hinge;float Shut,Swings;double Wide;}; // a door: how it lies in its frame, how far it opens, how wide it is. It runs from its hinge to -Y of itself
	struct FHole {FVector At;double Reach;FVector Stand;float Look;}; // a way through the floor, seen from one side: its middle, how near one looks at it; where he comes out by it, and which way he looks then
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
		FHole Hatch={},Trap={};       // from above: comes out below. From below: comes out above
		FVector Fire=FVector::ZeroVector;float FireLook=0; // the wood generator's place in the cellar
		FVector Pot=FVector::ZeroVector; // and where the smoke of that comes out
		TArray<FVector> Lamps;                // the cellar's own light: the hooks it hangs on
		TArray<FVector4> Rooms1;              // and that of the rooms above, W: how much of it
		FVector Torch=FVector::ZeroVector;    // the one at the hatch, where no day comes under the stair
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
				FRoom{-401,401,-35,531,290,300,480,96,.9},FRoom{-401,401,-531,-45,290,300,480,96,.9},FRoom{-470,310,-545,545,-450,253,300}};
			P.Keep={FBox(FVector(-50,441,0),FVector(401,531,261)),FBox(FVector(-85,360,0),FVector(90,531,200)), // the stair, and the hatch under it
				FBox(FVector(-60,435,290),FVector(240,531,390)),FBox(FVector(-140,435,290),FVector(-50,531,490)), // the well it comes up through, and its head
				FBox(FVector(-360,-490,290),FVector(-280,-318,480)),FBox(FVector(-337,-464,0),FVector(-303,-430,261)), // the chimney upstairs, the pipe of the generator below
				FBox(FVector(300,-65,0),FVector(401,65,210)),FBox(FVector(-50,-235,0),FVector(52,-85,210)),FBox(FVector(166,-235,0),FVector(268,-85,210)), // where each door turns, and before it
				FBox(FVector(-178,28,0),FVector(-30,122,210)),FBox(FVector(-56,-130,290),FVector(46,20,500)),
				FBox(FVector(-10,441,-450),FVector(240,531,-175)),FBox(FVector(180,-300,-450),FVector(310,300,-175)), // the stair of the cellar and the bare rock
				FBox(FVector(-65,418,-450),FVector(-35,448,-175)),FBox(FVector(-65,185,-450),FVector(-35,215,-175)),FBox(FVector(-65,-145,-450),FVector(-35,-115,-175)), // its posts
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
			P.Hatch=FHole{FVector(-25,486,0),75,FVector(238,466,-450),-90};
			P.Trap=FHole{FVector(0,486,-170),150,FVector(90,400,0),-90};
			P.Fire=FVector(-358,-427,-450);
			P.Chess=FVector(-340,80,-450);
			P.Domino=FVector(75,80,-450);P.Domino2=FVector(-135,-300,-450);
			P.Lamps={FVector(100,-60,-175),FVector(-250,-316,-175),FVector(110,-316,-175)}; // the one over the chess table comes with it
			P.Rooms1={FVector4(160,90,261,1),FVector4(-250,205,261,1.5),FVector4(-160,-314,261,1),FVector4(230,-314,261,1),FVector4(0,230,593,1.5),FVector4(0,-180,593,1.5)}; // "lamp_hooks"
			P.Torch=FVector(-83,400,150);
			return P;
		}();
		return bBig?Large:Small;
	}
	const FPlan& Of(const FGXUnit& U) {return Of(U.Big);}
	FVector Local(const FGXUnit& U,FVector P) {return FRotator(0,U.Yaw,0).UnrotateVector(P-U.Pos);}
	FVector World(const FGXUnit& U,FVector In) {return U.Pos+FRotator(0,U.Yaw,0).RotateVector(In);}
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
	double Reach[2];
	bool bFits=true;
	for (int32 Axis=0;Axis<2;Axis++)
	{
		Reach[Axis]=Size.X*Ax[Axis]+Size.Y*Ay[Axis];
		const double Under=!Axis&&Room->Rises>0?FMath::Max(0.,(Mid.Z+Size.Z+4-Room->Eave)/Room->Rises):0; // under the roof what is tall stands further in
		const double From=(Axis?Room->Y0:Room->X0)+Reach[Axis]+2+Under-Mid[Axis],To=(Axis?Room->Y1:Room->X1)-Reach[Axis]-2-Under-Mid[Axis];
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
	HouseLamp(Put("Torch",Its.Torch,false),"Hatch",.7f,true);
	Put("BigHouseThings",FVector::ZeroVector,true);Put("BigHouseCellarThings",FVector::ZeroVector,true); // what it is furnished with
	ChessDress(U,V,FTransform(FRotator(0,180,0),Its.Chess));
	bool bTaken=false;
	for (const auto& Other:S->Units) bTaken|=Other.Id!=U.Id&&WWHouse::DominoBox().ExpandBy(FVector(30,30,20)).IsInside(WWHouse::Local(U,Other.Pos));
	DominoDress(U,V,FTransform(bTaken?Its.Domino2:Its.Domino),bTaken);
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
// The door he looks at, or its frame: 0 the front door, then those inside; HouseHatch and HouseTrap: the way down and the way up. -1: none.
int32 UGenesisSession::HouseDoor(const FGXUnit& U) const
{
	const auto& Its=WWHouse::Of(U);
	const int32* At=S->Index.Find(U.Id);
	const auto* V=At&&Bodies.IsValidIndex(*At)?&Bodies[*At]:nullptr;
	if (V&&V->Part.IsValid()&&V->Part.Get()==Focus.Get()) return 0;
	const FVector In=WWHouse::Local(U,Aim),Me=WWHouse::Local(U,C->GetActorLocation());
	if (Its.bCellar)
	{
		if (Me.Z>-60&&FVector::Dist(In,Its.Hatch.At)<Its.Hatch.Reach) return HouseHatch;
		if (Me.Z<-60&&FVector::Dist(In,Its.Trap.At)<Its.Trap.Reach) return HouseTrap;
	}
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
	if (const FString Table=ChessSays(U);!Table.IsEmpty()) return Table;
	if (const FString Table=DominoSays(U);!Table.IsEmpty()) return Table;
	const int32 Its=HouseDoor(U);
	const bool Open=Its==0?U.Open:Its>0&&Its<HouseHatch&&((U.Doors>>Its)&1);
	return Name(U.Kind)+(Its<0?FString():Its==HouseHatch?GX("     E   Zirzəmiyə düş","     E   Go down to the cellar","     E   Bodruma in"):Its==HouseTrap?GX("     E   Yuxarı çıx","     E   Go up","     E   Yukarı çık")
		:Open?GX("     E   Qapını bağla","     E   Close the door","     E   Kapıyı kapat"):GX("     E   Qapını aç","     E   Open the door","     E   Kapıyı aç"))+(Its<HouseHatch?GX("     X   Sök","     X   Take down","     X   Sök"):FString());
}
void UGenesisSession::HouseLeaves(TFunctionRef<void(FName,const FVector&,float)> Each)
{
	for (const auto& L:WWHouse::Of(true).Leaves) Each(L.Look,L.Hinge,L.Shut);
}
void UGenesisSession::HouseUse(FGXUnit& U)
{
	if (HouseGo) return;
	if (!ChessSays(U).IsEmpty()) {ChessUse(U);return;}
	if (!DominoSays(U).IsEmpty()) {DominoUse(U);return;}
	const int32 Which=HouseDoor(U);
	if (Which<0) return;
	if (Which<HouseHatch)
	{
		if (Which==0) U.Open=!U.Open; else U.Doors^=1<<Which;
		Clatter(TEXT("door_creak"),2,TEXT("creak"),3,WWHouse::World(U,WWHouse::Of(U).Leaves[Which].Hinge)+FVector(0,0,110),.5f,1.f,false);
		return;
	}
	HouseGo=Which==HouseHatch?1:-1;HouseIn=U.Id;HouseDark=0;
	C->GetCharacterMovement()->StopMovementImmediately();
	if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(0,1,.45f,FLinearColor::Black,false,true);
	Clatter(TEXT("door_creak"),2,TEXT("creak"),3,C->GetActorLocation(),.55f,.8f,false);
}
void UGenesisSession::HouseTick(float Dt)
{
	for (int32 N=0;N<S->Units.Num()&&N<Bodies.Num();N++) // the doors inside
	{
		const auto& U=S->Units[N];
		if (U.Kind!="PlayerHouse"||!U.Big) continue;
		auto& V=Bodies[N];
		if (V.Body.IsValid())
		{
			const FVector Me1=C->GetActorLocation();
			const bool bBelow=Me1.Z<U.Pos.Z-150&&HouseHolds(U.Pos,U.Yaw,Me1,100,true);
			auto Burn=[&](FName Which,bool bOn){for (auto* Part:V.Body->GetComponentsByTag(USceneComponent::StaticClass(),Which)) if (auto* Of=Cast<USceneComponent>(Part);Of->IsVisible()!=bOn) Of->SetVisibility(bOn);};
			const double Off=FVector::Dist2D(Me1,U.Pos);
			const float Now=Hour();
			Burn("Cellar",bBelow);Burn("Hatch",Off<2000&&!bBelow);Burn("Rooms",Off<9000&&!bBelow&&(Now>18.2f||Now<6.3f)); // the windows are lit when he comes home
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
	auto Light=[&]{if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1,0,.7f,FLinearColor::Black,false,false);};
	auto Goes=[&](const FGXUnit& U,const WWHouse::FHole& By)
	{
		C->GetCharacterMovement()->StopMovementImmediately();
		C->SetActorLocation(WWHouse::World(U,By.Stand)+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),false,nullptr,ETeleportType::TeleportPhysics);
		if (auto* PC=C->GetController()) PC->SetControlRotation(FRotator(0,U.Yaw+By.Look,0));
	};
	if (HouseGo&&(HouseDark+=Dt)>.55f)
	{
		const auto* U=S->Units.FindByPredicate([&](const FGXUnit& X){return X.Id==HouseIn&&X.Kind=="PlayerHouse";});
		const int32 Way=HouseGo;
		HouseGo=0;
		if (U&&Alive()) {const auto& Its=WWHouse::Of(*U);Goes(*U,Way>0?Its.Hatch:Its.Trap);}
		if (Alive()) Light();
		Clatter(TEXT("door_shut"),3,TEXT("impact_wood_heavy"),5,C->GetActorLocation(),.5f,.9f,false);
	}
	// Whoever is under the ground by a house and yet not in its cellar has fallen out of it, or it was taken down over him.
	if ((HouseLook-=Dt)>0||HouseGo||!Alive()||C->bSwim) return;
	HouseLook=1;
	const FVector Me=C->GetActorLocation();
	const FGXUnit* By=nullptr;
	for (const auto& U:S->Units)
		if (U.Kind=="PlayerHouse"&&U.Big&&Me.Z<U.Pos.Z-150&&HouseHolds(U.Pos,U.Yaw,Me,300,true)) // no ground lies so deep under its floor
		{
			if (InRoom(U,Me)) {HouseSunk=0;bCellar=true;return;}
			By=&U;
		}
	if (!By&&!bCellar) {HouseSunk=0;return;}
	const FVector Top=Land(Me);
	if (Top.Z<-1000000||Me.Z>Top.Z-60||InMine(Me)) {HouseSunk=0;bCellar=false;return;}
	if (++HouseSunk<2) return;
	HouseSunk=0;bCellar=false;
	if (By) Goes(*By,WWHouse::Of(*By).Trap);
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
	FVector Spot;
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
	for (const auto& R:Its.Rooms) Expect(InHouse(U,At(R.X1-20,R.Y1-20,R.Floor))&&InRoom(U,At(R.X1-20,R.Y1-20,R.Floor+165))&&FMath::Abs(HouseFloor(U,At(R.X1-20,R.Y1-20,R.Floor+1))-U.Pos.Z-R.Floor)<1,*FString::Printf(TEXT("so is that of the room at %.0f"),R.Floor));
	Expect(InRoom(U,At(Down.X1-60,0,165))&&!InRoom(U,At(Its.Front-80,0,165)),TEXT("under its roof he is indoors, on the porch not"));
	const float Radius=C->GetCapsuleComponent()->GetScaledCapsuleRadius(),Tall=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const auto Man=FCollisionShape::MakeCapsule(Radius,Tall);
	FCollisionQueryParams Q1;Q1.AddIgnoredActor(C);
	FHitResult H1;
	const FVector Sill=Its.Leaves[0].Hinge-FVector(0,Its.Leaves[0].Wide/2,0);
	auto Walks=[&]{return !C->GetWorld()->SweepSingleByChannel(H1,At(Sill.X+117,Sill.Y,Tall+8),At(Sill.X-143,Sill.Y,Tall+8),FQuat::Identity,ECC_Pawn,Man,Q1);};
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
		Expect(!HouseSpot("Burner",U),TEXT("the wood generator is not for the living room"));
		Stands(Its.Hatch.Stand);Aim=At(Its.Hatch.Stand.X,Its.Hatch.Stand.Y,Its.Hatch.Stand.Z);
		Expect(InRoom(U,C->GetActorLocation())&&HouseSpot("Burner",U),TEXT("below it has its place"));
		Stands(Its.Trap.Stand);
		Expect(InRoom(U,C->GetActorLocation()),TEXT("above the hatch he is in the house"));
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
