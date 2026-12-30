// Chess between the two who share a world. Each has the whole game on their own table (GenesisChess.cpp); here is what they say to each other about it, and who may
// say what when. The line keeps the order of what is said and loses nothing. Standard library only: Tools/chess/pair_test.cpp plays both sides of it.
#pragma once
#include "PartyTalk.h"
#include <string>

namespace WWPair
{
	enum EWhat : int {Ask,Yes,Back,Move,Yield,Up,Down,End,Whats}; // Back: the invitation is taken back; Up: has got up from the table; Down: sits at it again; End: this game is over and cleared away
	struct FWord
	{
		int What=End,No=0,Black=0,Ply=0; // No: which invitation it is about, so that a late word about an old one changes nothing; Black: the one who says it has the black pieces; Ply: so many moves were made before this one
		std::string Goes;           // "e2e4", "e7e8q"
		std::vector<uint8_t> Pack() const {return WWParty::FOut(WWParty::ESays::Chess).U8(What).U16(No).U8(Black).U16(Ply).Text(Goes,5).B;}
		bool Unpack(const uint8_t* From,size_t Size)
		{
			WWParty::FIn I(From,Size);
			FWord W;
			W.What=I.Up(Whats);W.No=I.U16();W.Black=I.Up(2);W.Ply=I.U16();W.Goes=I.Text(5);
			if (I.What()!=WWParty::ESays::Chess||!I.Good()) return false;
			*this=W;
			return true;
		}
	};
	enum class ENews : int {None,Asked,TakenBack,Begins,Yielded,Ended}; // what a word of the friend has changed
	class FPair
	{
	public:
		enum class EStage : int {None,Asked,Invited,On};
		EStage Stage=EStage::None;
		bool bBlack=false;     // we have the black pieces
		bool bYielded=false;   // the friend has given up
		bool bAway=false;      // the friend is not at the table just now
		std::vector<FWord> Out; // to be sent, in this order

		bool On() const {return Stage==EStage::On;}
		void Call(bool bWantsBlack) // shall we play; or yes, if the friend has asked already
		{
			if (Stage==EStage::Invited) {Accept();return;}
			if (Stage!=EStage::None) return;
			Stage=EStage::Asked;bBlack=bWantsBlack;Now=Last=(Last+1)&0x7fff;Say(Ask);
		}
		void Accept() {if (Stage==EStage::Invited) {Begin(!bTheirs);Say(Yes);}}
		void Withdraw() {if (Stage==EStage::Asked) {Stage=EStage::None;Say(Back);}}
		void Goes(int Ply,const std::string& Name) {if (On()) Say(Move,Ply,Name);}
		void GiveUp() {if (On()) Say(Yield);}
		void Sits(bool bSits) {if (On()) Say(bSits?Down:Up);}
		void Close() {if (On()) {Stage=EStage::None;Next.clear();Say(End);}}
		/** The friend's move, once so many have been made here. False: there is none yet. */
		bool Take(int Ply,std::string& Name)
		{
			if (Next.empty()) return false; // also when the friend has closed the game since: a last move is still to be seen
			Name=Next.front().Ply==Ply?Next.front().Goes:std::string(); // one that belongs elsewhere fits no board
			Next.erase(Next.begin());
			return true;
		}
		bool Waits() const {return !Next.empty();}
		ENews Hear(const FWord& W,bool bHost)
		{
			if (W.What==Ask)
			{
				if (On()) return ENews::None;
				if (Stage==EStage::Asked) // both at once: as the host wants it, under the guest's number
				{
					if (!bHost) return ENews::None;
					Say(Back);Now=Theirs(W.No);Begin(bBlack);Say(Yes); // ours is off: the guest may have taken the other back and still get to hear of it
					return ENews::Begins;
				}
				Now=Theirs(W.No);bTheirs=W.Black!=0;Stage=EStage::Invited;
				return ENews::Asked;
			}
			if (Theirs(W.No)!=Now||Stage==EStage::None) return ENews::None; // about one that is over
			switch (W.What)
			{
			case Yes:if (Stage!=EStage::Asked) return ENews::None;Begin(!W.Black);return ENews::Begins;
			case Back:
				if (Stage==EStage::Invited) {Stage=EStage::None;return ENews::TakenBack;}
				if (On()) {Stage=EStage::None;return ENews::Ended;}
				return ENews::None;
			case Move:if (On()&&Next.size()<2) Next.push_back(W);return ENews::None;
			case Yield:if (!On()) return ENews::None;bYielded=true;return ENews::Yielded;
			case Up:case Down:if (On()) bAway=W.What==Up;return ENews::None;
			case End:if (!On()) return ENews::None;Stage=EStage::None;return ENews::Ended;
			default:return ENews::None;
			}
		}
	private:
		bool bTheirs=false;     // the friend who asked wants the black pieces
		int Now=0,Last=0;       // the invitation this is about: our own ones count up, the friend's have the highest bit set here
		std::vector<FWord> Next;
		static int Theirs(int No) {return No^0x8000;} // what is ours to them is theirs to us
		void Begin(bool bWithBlack) {Stage=EStage::On;bBlack=bWithBlack;bYielded=bAway=false;Next.clear();}
		void Say(int What,int Ply=0,const std::string& Goes1=std::string()) {FWord W;W.What=What;W.No=Now;W.Black=bBlack?1:0;W.Ply=Ply;W.Goes=Goes1;Out.push_back(W);}
	};
}
