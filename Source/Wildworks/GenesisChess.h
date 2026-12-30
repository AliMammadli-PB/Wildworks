// What the chess table (GenesisChess.cpp) and the analysis of a game (GenesisCoach.cpp) share.
#pragma once
#include "GenesisSession.h"
#include "GenesisMaster.h"
#include "ChessCoach.h"
#include "ChessTable.h"
#include "Camera/CameraActor.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"

// One search, away from the game's thread. Whoever does not want its answer any more says stop and lets go of it.
struct FGXChessMind
{
	std::atomic<bool> bStop{false},bDone{false};
	WWChess::FThought Found;
	std::shared_ptr<WWChess::FMind> Head; // it remembers from move to move what it has seen; only one search at a time is in it
};
int32 ChessElo(int32 Level); // about; docs/CHESS.md
// The analysis of a game: a robot that has looked at every move of it, shows it on the flat board and says what it thinks. Only here it speaks.
struct FGXChessWork // on another thread
{
	std::atomic<bool> bStop{false},bDone{false};
	std::atomic<int> Seen1{0};
	WWChess::FReview R;
	WWChess::FStudy Found; // of a single position, for what the player tries himself
	WWChess::FGame Game;
	std::vector<WWChess::FMove> Own;
	std::shared_ptr<WWChess::FMind> Head;
};
typedef TSharedPtr<FGXChessWork,ESPMode::ThreadSafe> FGXWork;
struct FGXCoach
{
	bool bOn=false,bList=false;       // the board shows a game that was played; the list of the old ones is open
	WWChess::FReview R;
	FString File;                     // which it is; empty: the one just played here
	int32 Me=0;                       // the side that is taught, and that sits below
	bool bRobot=true;                 // the other side is the robot itself
	FGXWork Work;
	int32 At=0;                       // so many of its moves have been made
	std::vector<WWChess::FMove> Own;  // and these the player tries from there
	bool bFind=false;                 // he is to find the better move
	int32 Told1=0;                    // 1 found it, 2 not yet
	std::shared_ptr<WWChess::FMind> Head;
	FGXWork Live;                     // looks at what he tries
	WWChess::FStudy Sees;             // and has found this
	bool bSees=false;
	float Bar=50;                     // white's chances, as the bar shows them now

	// What it says
	WWChess::FSpeech Says;
	int32 Clip=0;                     // the next of them to be heard
	WWChess::FReview Tried;           // the game with what he tries in it, when the talk is of that
	bool bTried=false;
	WWChess::FScene Show;             // a line that it plays on the board while it speaks
	const WWChess::FReview& Of() const {return bTried?Tried:R;}
	int32 OfMove() const {return bTried?int32(Tried.Steps.size())-1:At-1;}
	float Rest1=0;                    // until then, seconds
	bool bVoice=true,bSpeaks=false,bTour=false;
	int32 Stage=0;                    // of the round through the game: 0 the greeting, 1 the moves, 2 the farewell
	TWeakObjectPtr<UAudioComponent> Sound1;

	struct FGXOld {FString File,Who,Day,Result;int32 Moves=0;};
	TArray<FGXOld> Old;
	int32 Page=0;

	WWChess::FBoard Board() const {WWChess::FBoard B=R.At(At);for (const auto M:Own) B.Do(M);return B;}
	bool Ready() const {return bOn&&R.bDone;}
	bool Before() const {return Show.bShown;} // while it plays a line, the board shows that instead of where he is
	void Quiet() {if (auto* A=Sound1.Get()) A->FadeOut(.08f,0);Sound1.Reset();bSpeaks=false;Clip=0;Rest1=0;Show=WWChess::FScene();}
	void Drop() {if (Live) Live->bStop=true;if (Live&&!Live->bDone) Head.reset();Live.Reset();bSees=false;bTried=false;}
	void Close() {Quiet();Drop();if (Work) Work->bStop=true;Work.Reset();Head.reset();bOn=bList=bTour=bFind=false;Own.clear();Told1=0;}
	~FGXCoach() {if (Work) Work->bStop=true;if (Live) Live->bStop=true;}
};
// What Ali thinks aloud during the game. His own judgement comes from the same head, and has nothing to do with how strong the robot plays.
struct FGXMood
{
	FGXWork Work;
	std::shared_ptr<WWChess::FMind> Head;
	std::vector<int> Score;           // of each position so far, for him
	std::vector<WWChess::FMove> Best;
	float Long1=0;                    // how long he has been thinking about this move
	void Drop() {if (Work) {Work->bStop=true;if (!Work->bDone) Head.reset();}Work.Reset();}
	void Begin() {Drop();Score.clear();Best.clear();Long1=0;}
	~FGXMood() {if (Work) Work->bStop=true;}
};
struct FGXChess
{
	struct FSet // one for each house that has the table; all of them show the same game
	{
		int32 Unit=0;
		TWeakObjectPtr<UStaticMeshComponent> Root,Upper1[2],Fore1[2],Hand1[2],Finger1[2][2],Head1,Eyes1;
		TArray<TWeakObjectPtr<UStaticMeshComponent>> Men,Marks;
		TArray<FName> Wears; // which model each of the men has now
	};
	TArray<FSet> Sets;
	WWArm::FTable Table;
	FString Kept;                     // what the save says, as it was last read or written
	int32 Level1=1,NextLevel=1;
	bool bNextBlack=false;
	bool bOn=false,bOver=false;       // a game stands there; it has ended
	bool bHelped=false;               // a move was taken back in it: it counts for nothing
	bool bGaveUp=false;
	bool bPair=false;                 // against the friend in this world (FGXParty::Pair), not the robot. It is not saved: the game with the robot waits in the save
	bool bYielded=false;              // the friend gave up
	int32 Score1[3][3]={};            // of each level: won, lost, drawn
	double Spent[2]={0,0};            // seconds the player has thought, and the robot
	TSharedPtr<FGXChessMind,ESPMode::ThreadSafe> Mind;
	std::shared_ptr<WWChess::FMind> Head;
	float Waited=0,Least=1;           // how long it has thought, and how long it takes at the least: nobody likes an answer before the piece has stopped

	// At the table
	int32 SitsAt=0;                   // the house he sits in
	TWeakObjectPtr<ACameraActor> Eye;
	FVector Gaze=FVector(40,0,118);   // what the player's eyes rest on
	float Health1=0,Aside=0;          // Aside: degrees he looks past the robot, for the flat board's sake
	bool bAsk=false;                  // the choice before a game is open
	int32 Chosen=-1,Hover=-1;
	WWChess::FMove Pawn1;             // a pawn that has arrived, while it is asked what it becomes
	bool bFlat=true;                  // the flat board
	WWChess::FMove Next1;             // played on it while the robot's hands were still at work: the table comes to it later
	int32 Carried=-1;                 // the piece that hangs on the pointer, by its square
	bool bAgain=false;                // it was the chosen one already: let go where it stood, it is chosen no longer
	WWChess::FMove Slides;            // on the flat board a piece is on its way
	float SlideAge=9;
	float Sure=0;                     // for so long a second click on "resign" is taken for a yes
	WWChess::FBoard Seen() const {if (Coach.bOn) return Coach.Before()?Coach.Show.Board:Coach.Board();auto B=Table.Game.Now;if (!Next1.None()) B.Do(Next1);return B;} // as the flat board has it
	bool Free() const {if (Coach.bOn) return Coach.R.bDone&&!Coach.bList&&Pawn1.None();return bOn&&!bOver&&!bAsk&&!bGaveUp&&Pawn1.None()&&Next1.None()&&Table.Mine()&&(bFlat||!Table.Busy());} // he may move
	void LetGo() {Chosen=Hover=Carried=-1;Pawn1=WWChess::FMove();}
	TArray<TPair<FBox2D,int32>> Spots;
	int32 SpotOn=0;

	// The robot
	FRotator Turned=FRotator(-14,0,0); // its head, from looking straight at the player
	float BlinkIn=3,Look1=0,LookAt1=0;
	bool bHums[2]={false,false};
	WWArm::V3 WristWas[2]={WWArm::Rest(0),WWArm::Rest(1)};

	FGXCoach Coach;
	FGXMood Mood;
	bool Flat() const {return bFlat||Coach.bOn;}
	bool Below() const {return Coach.bOn?Coach.Me==1:Table.bBlack;} // the black pieces stand below on the flat board
	WWChess::FBoard Plays() const {return Coach.bOn?Coach.Board():Table.Game.Now;} // where a piece is taken up

	void Forget() {if (Mind&&!Mind->bDone) {Mind->bStop=true;Head.reset();}Mind.Reset();Waited=0;} // a head that is still at work is left to its own search
	~FGXChess() {Forget();}
	FSet* Of(int32 Unit) {return Sets.FindByPredicate([&](const FSet& X){return X.Unit==Unit&&X.Root.IsValid();});}
	void Read(const FString& From);
	void Record(const char* Result) const;
	FString Write() const;
	FString Rival() const;            // who sits on the other side: the robot, or the friend by name
};
namespace WWTable
{
	enum : int32 {Weak=1,Middle=2,Strong=3,White=4,Black=5,Start=6,Anew=7,TakeBack=8,Resign=9,Leave=10,GoOn=11,View=12,Versus=13,Becomes=20,
		LStudy=40,LOld=41,LClose=42,LFirst=43,LBack=44,LOn=45,LEnd=46,LWrong=47,LRound=48,LMute=49,LFind=50,LTurn=51,LNewer=52,LOlder=53,LRow=100,LJump=1000};
	inline const FName Kinds[6]={"Pawn","Knight","Bishop","Rook","Queen","King"};
	inline const FVector Seat(-82,0,133);
	// Where the flat board lies on a screen W wide and 1080 high; the panel stands at the right edge, and between the two one sees the robot.
	constexpr double PanelWide=400,BoardLeft=60,BoardTop=96;
	inline double CellOf(double W) {return FMath::Clamp((W-PanelWide-40-20-BoardLeft)/8,60.,111.);}
	inline FBox2D CellAt(double W,int32 Sq,bool bBlack) {const double S=CellOf(W);const int32 F=Sq&7,R=Sq>>3;const FVector2D A(BoardLeft+(bBlack?7-F:F)*S,BoardTop+(bBlack?R:7-R)*S);return FBox2D(A,A+FVector2D(S,S));}
	inline int32 CellUnder(double W,const FVector2D& P,bool bBlack)
	{
		const double S=CellOf(W);
		const int32 Col=FMath::FloorToInt32((P.X-BoardLeft)/S),Row=FMath::FloorToInt32((P.Y-BoardTop)/S);
		if (Col<0||Col>7||Row<0||Row>7) return -1;
		return bBlack?Row*8+7-Col:(7-Row)*8+Col;
	}
	inline FVector To(const WWArm::V3& P) {return FVector(P.X,P.Y,P.Z);}
	inline FString Text(const std::string& From) {return FString(UTF8_TO_TCHAR(From.c_str()));}
	inline FString Watch(double Seconds) {const int32 All=FMath::FloorToInt32(Seconds);return All<3600?FString::Printf(TEXT("%d:%02d"),All/60,All%60):FString::Printf(TEXT("%d:%02d:%02d"),All/3600,All/60%60,All%60);}
	// From a thing to where it should be, only if it is not there yet: most of the thirty-two stand still.
	inline void Bring(UStaticMeshComponent* M,const FTransform& At) {if (M&&!M->GetRelativeTransform().Equals(At,.0005)) M->SetRelativeTransform(At,false,nullptr,ETeleportType::TeleportPhysics);}
	// How a piece stands or lies. A king that has lost goes over the edge of its foot.
	inline FTransform Stands(const WWArm::FMan& M,int32 No,bool bBlack)
	{
		const double Askew=((No*37)%11-5)*(M.Kind==WWChess::Knight?1.1:4.); // no two are set down alike
		const FQuat Way(FRotator(0,((M.Side==1)==bBlack?0:180)+Askew,0));
		if (M.Lies<=0) return FTransform(Way,To(M.At));
		const FQuat Over(FVector(1,0,0),-FMath::DegreesToRadians(84.*M.Lies));
		const FVector Edge(0,2.0,0);
		return FTransform(Over*Way,To(M.At)+Edge-Over.RotateVector(Edge));
	}
}
