// The cards on the table of the evening room: a patience for one (Klondike, one card drawn, turned over as often as one likes) and "Durak" for two (throw-in, 36 cards).
// Standard library only, so that Tools/cards/card_test.cpp can play thousands of games without the engine.
// Durak is written for two seats, not for a player and a robot: whoever sits there knows only what FSeen says, and speaks in moves of one word ("QS", "take", "done"),
// so a second person can take the robot's seat over the line without the other hand ever being sent.
#pragma once
#include <cstdint>
#include <string>
#include <vector>

namespace WWCards
{
	// A card is a number, 0 to 51: suit*13+rank. Rank 0 is the two, 8 the ten, 9 jack, 10 queen, 11 king, 12 ace.
	enum ESuit : int {Spades,Hearts,Clubs,Diamonds};
	inline constexpr int Jack=9,Queen=10,King=11,Ace=12,Six=4;
	inline constexpr int Card(int Suit,int Rank) {return Suit*13+Rank;}
	inline constexpr int Suit(int C) {return C/13;}
	inline constexpr int Rank(int C) {return C%13;}
	inline constexpr int Step(int C) {return (C%13+1)%13;}          // the patience counts from the ace: 0 to 12
	inline constexpr bool Red(int C) {return (C/13&1)!=0;}
	inline constexpr uint64_t Bit(int C) {return uint64_t(1)<<C;}
	int Count(uint64_t Cards);
	std::string Name(int C);                                       // "QS", "10H"
	int Named(const std::string& Word);                            // -1: no card
	uint64_t Mix(uint64_t& Seed);                                  // the next number of a row that begins with Seed

	// ---- the patience
	inline constexpr int Piles=7;
	enum EPlace : int8_t {Pile0=0,Waste=7,Home0=8,Stock=12};       // Home0+suit
	struct FMove {int8_t From=-1,To=-1,Many=1;bool None() const {return From<0;}}; // From Stock: one is drawn, or the waste turned over
	struct FPatience
	{
		std::vector<int8_t> Lies[Piles],Left,Open;                 // Left: face down, its last is drawn next; Open: the waste, its last lies on top
		int8_t Down[Piles]={},Home[4]={};                          // so many of a pile are face down; so many cards are home
		uint64_t Seed=0;
		std::vector<FMove> Done;                                   // everything that was moved: what is written into the save, and what is taken back
		int Turns=0;                                               // how often the waste was turned over

		void Deal(uint64_t Seed1);
		bool Live() const {return Seed!=0;}
		bool Can(FMove M) const;
		bool Do(FMove M);
		bool Undo();
		bool Won() const {return Home[0]+Home[1]+Home[2]+Home[3]==52;}
		int Top(int Place) const;                                  // the card that can be taken there, -1: none
		int HomeOf(int Place) const;                               // where its top card may go up, -1: nowhere yet
		int Run(int Pile) const {return int(Lies[Pile].size())-Down[Pile];} // so many lie open
		bool Clear() const;                                        // nothing is face down any more: the rest goes home by itself
		FMove Best(uint64_t* Dice=nullptr) const;                  // a move that helps; none: nothing is left but to take back or deal anew
		std::string Write() const;
		bool Read(const std::string& From);                        // every move is made again, so what is read can only be a true game
		int All() const;                                           // 52, always
	private:
		void Make(FMove M);
	};
	// The next deal from this number on which a plain player is known to get home: none is dealt that cannot be won.
	uint64_t Winnable(uint64_t Seed);

	// ---- durak
	inline constexpr int Take=-2,Pass=-1,Most=6;                   // moves that are no card: the defender takes up; the attacker has no more to lay
	enum EPhase : int8_t {Attack,Defend,PileOn,Over};              // PileOn: the other takes, and what matches may still go along
	// What one of the two can see and remember. Never the other's hand.
	struct FSeen
	{
		int8_t Seat=0,Attacker=0,Phase=Attack,Trump=-1,Room=Most;  // Trump: the card; Room: so many may be laid this time
		int8_t Deck=0,Theirs=0,NTable=0,Loser=-1;                  // Deck: still to be drawn, the trump with them; Loser at the end, -1: nobody
		int8_t Laid[Most]={-1,-1,-1,-1,-1,-1},Beat[Most]={-1,-1,-1,-1,-1,-1};
		uint64_t Mine=0,Gone=0,Known=0;                            // Known: cards the other has taken up before everybody's eyes
		int Turn() const {return Phase==Over?-1:Phase==Defend?1-Attacker:Attacker;}
		bool May(int Move) const;
		std::vector<int> Moves() const;
		std::string Write() const;
		bool Read(const std::string& From);
	};
	struct FDurak
	{
		int8_t Deck[36]={},NDeck=0,Trump=-1,Attacker=0,Phase=Over,Room=Most,NTable=0,Loser=-1; // Deck[0] is the trump, drawn last
		int8_t Laid[Most]={},Beat[Most]={};
		uint64_t Held[2]={0,0},Gone=0,Known[2]={0,0};

		void Deal(uint64_t Seed,int Starter);                      // Starter -1: who holds the lowest trump
		int Turn() const {return Phase==Over?-1:Phase==Defend?1-Attacker:Attacker;}
		FSeen See(int Seat) const;
		bool Do(int Move);                                         // by whose turn it is; false: not allowed, and nothing has changed
		int All() const;                                           // 36, always
	private:
		void End(bool bTaken);
	};
	bool Beats(int C,int Over,int Trump);                          // Trump: any card of that suit
	std::string Say(int Move);                                     // "QS", "take", "done"
	bool Hear(const std::string& Word,int& Move);
	// The robot. It is given what the seat sees and nothing more. Quick: by rule of thumb only, as it imagines both sides when it thinks further.
	int Thumb(const FSeen& Me);
	int Think(const FSeen& Me,uint64_t Dice,int Tries=160);

	// Game after game: who won attacks next.
	struct FEvening
	{
		FDurak Now;
		int Won[2]={0,0},Draws=0;
		uint64_t Seed=0;
		int Starter=-1;
		std::vector<int8_t> Done;
		bool Live() const {return Seed!=0;}
		void Begin(uint64_t Seed1);                                // a new game; the count stays
		bool Do(int Move);
		std::string Write() const;
		bool Read(const std::string& From);
	};
}
