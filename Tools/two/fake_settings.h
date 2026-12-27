#pragma once
#include "ue.h"
class UWWUserSettings
{
public:
	int32 Language=0,Jacket=0,TalkMode=0;
	FString Nickname,LastCall,CoopKey,BackTo,BackName;int64 BackAt=0;
	float TalkVolume=.5f,FriendVolume=1;bool bTalkTold=false;
	static UWWUserSettings* Get() {static UWWUserSettings One;return &One;}
	void SaveSettings();
	FString Nick() const;
	static bool Tagged(const FString& Name,FString* Bare=nullptr,FString* Tag=nullptr);
	static FString Shown(const FString& Name);
	static FString Typed(const FString& Text);
	static FString NewTag();
	const FString& PersonKey() {return CoopKey;}
	FString PersonId() {return TEXT("id-")+CoopKey;}
	static FString Clean(const FString& Name);
	static void Calm(TFunction<void()> Do) {Do();}
};
inline FKey WWKey(FName) {return {};}
