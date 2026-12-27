#pragma once
#include "ue.h"
#define WWNote(Format,...) WWSays("note",FString::Printf(Format,##__VA_ARGS__))
