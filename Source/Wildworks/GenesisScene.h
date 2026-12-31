// The scenes of 23:16 that are watched and answered with a key: how it began, the dream inside the dream, the lighthouse, the choice on the shore, the two
// endings. A scene is a row of beats out of GenesisScenes.inl (Tools/story_lines.py): a picture, a line, words on the screen, a key that is waited for.
// Its pictures are films (Content/Movies/<id>.mp4, the last frame stays) or stills (/Game/Genesis/Film/Still_<id>); without either the words stand on black.
#pragma once
#include "GenesisSession.h"
#include "GenesisRoom.h"
#include "Engine/Texture2D.h"
#include "MediaPlayer.h"
#include "MediaTexture.h"
#include "UObject/StrongObjectPtr.h"

class FGXScene
{
	UGenesisSession& Home;
	TObjectPtr<AWWCharacter>& C;
	TObjectPtr<UGenesisSave>& S;
public:
	explicit FGXScene(UGenesisSession& Whose):Home(Whose),C(Whose.C),S(Whose.S),Room(Whose) {}
	bool Play(const TCHAR* Name); // false: there is none of that name
	bool Fetch(const TCHAR* Name); // before it is played, asked every frame: its first room and what is said there comes from the disk; true: it is here
	bool Plays() const {return !Name1.IsEmpty();}
	bool Live() const {return Plays()&&(Room.IsOpen()||bHere);} // it is played in its room, or on the island itself: the world runs, and the game in it waits
	void Draw(AWWHUD& H,float W,float K); // drawn, not ticked: the game stands still behind it
	void Skip();
	bool bAuto=false; // dev: every key is pressed for the player after a moment
	int32 Helped=2;   // and this of the two is chosen for him
	FString Where() const; // dev
private:
	void Next();
	void Over();
	void Picture(const FString& Id);
	float Speak(const TCHAR* Id,const TCHAR* Who,bool bRadio); // seconds; 0: nobody has said it yet, and it is only read
	void Silent();
	float FilmLeft(float Till) const;
	void PressTick(float Dt,class APlayerController* PC);
	bool Down(class APlayerController* PC,FName Key) const;
	void Say(AWWHUD& H,float W,const FString& Who,const FString& Words) const;
	bool Beside(AWWHUD& H,float W,float K,float Wide,float Dt,FVector2D& Out); // where the word for a key stands; true: by the thing itself
	FVector2D Slides=FVector2D::ZeroVector; // how far it still is from there
	int32 Spot=-1,SpotOf=-1;float SpotFor=0;
	void Seek(int32 I); // which room comes next after this beat
	FString Ahead,AheadOf;TArray<FSoftObjectPath> Voices; // it, and who is heard in it
	void Soon(); // what the next beats show and say
	TSharedPtr<FStreamableHandle> NextUp;int32 NextOf=-2; // it, kept until the beat after them, and of which beat
	FGXRoom Room;
	bool Enter(const FString& Of); // onto the stage of an act
	void Leave(); // out of the room, and the pictures go on
	// He wakes on the island, where the game goes on from: no film and no room.
	void Awake(const TCHAR* How); // "Back": he lies on his back and his eyes open; "Side": his head turns to the radio beside it; "Dies": the radio's lamp grows weak
	void HereTick(float Dt,class APlayerController* PC,bool bLook);
	void HereEnds();
	void Lids(struct FGXPaint& P,float W) const; // over the picture, as far as they are shut
	bool bHere=false,bWeak=false;
	float HereFor=0,TurnFor=0,TurnLong=0,Calm=0; // seconds since he began to wake, and into the turn of his head; how long the mouse has been still
	FVector EyeFrom=FVector::ZeroVector,EyeTo=FVector::ZeroVector,EyeIs=FVector::ZeroVector;
	FQuat WayFrom=FQuat::Identity,WayTo=FQuat::Identity,WayIs=FQuat::Identity;
	FVector2D Glance=FVector2D::ZeroVector; // where the player looks beside that
	TWeakObjectPtr<class ACameraActor> Eye;
	TWeakObjectPtr<class UAudioComponent> Lungs;
	FString Name1;
	int32 At=-1;             // the beat
	float Since=0,Long=0;    // seconds into it, and how long it lasts; Long<0: until a key says so
	double Drawn=0;bool bRaised=false;
	bool bWasDown=true,bGrip=false,bWasHeld=false;
	float Held=0,SkipFor=0,ShotFor=0,ShotLong=0,Ended=0;
	int32 Pick=0,Raps=0;
	float RapFor=-1,RapLong=0; // RapLong: of an act that brings its own knocks
	bool bDims=false; // what is played goes dark before it is left
	bool bSettles=false; // a stage was opened, and stays behind the dark until all of it can be drawn
	float Stays=0; // how much of a film's last picture still stands before the stage that goes on from it
	bool bToWhite=false,bWhite=false; // the act that goes on ends in white light, and so the next picture comes out of white
	TStrongObjectPtr<class UTexture2D> Now,Was;
	TStrongObjectPtr<class UMediaPlayer> Player;
	TStrongObjectPtr<class UMediaTexture> Film;
	TStrongObjectPtr<class UMediaPlayer> OldPlayer;   // the film before it, on its last picture until the new one has come through
	TStrongObjectPtr<class UMediaTexture> OldFilm;
	TWeakObjectPtr<class UAudioComponent> FilmFx;     // /Game/Genesis/Film_<id>: all that is heard in a film but words and what is around. With it the scene's own noises are left out
	bool bFilmFx=false,bCut=false,bGoesOn=false,bRan=false; // bCut: a film takes the place of what was there at once, as films do; bGoesOn: only it melts quickly into its own next part; bRan: it has begun to move
	void Close();                                     // whatever film is on
	FString Last; // the picture shown last, by name
	float NowFor=0,WasFor=0,Fade=1; // how long each picture has stood, and how far the new one has come through
	TWeakObjectPtr<class UAudioComponent> Around,Voice; // what is heard under it, and who speaks
};
