#!/usr/bin/env python3
"""Compiles the game's own co-op files (the switchboard, the line, the lobby, the talk of two worlds) into one small program without the engine.
   python3 Tools/two/build.py <folder>      ->  <folder>/two        two.py runs several of them against Server/line.py"""
import os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "..", "..", "Source", "Wildworks")
OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT, exist_ok=True)
read = lambda p: open(p, encoding="utf-8").read()
put = lambda n, t: open(os.path.join(OUT, n), "w", encoding="utf-8").write(t)

def cut(text, a, b):
    i = text.index(a); return text[i:text.index(b, i)]

for f in ("GenesisCoop.h", "GenesisWorld.h", "GenesisParty.h", "GenesisParty.cpp", "PartyTalk.h", "ChessPair.h", "DominoNet.h", "DominoNet.cpp", "DominoGame.h", "DominoGame.cpp", "WWLine.h", "WWLine.cpp", "WWWire.h", "WWWire.cpp", "WWTalk.h"):
    shutil.copy(os.path.join(SRC, f), OUT)
for f in ("ue.h", "net.h", "game.h", "main.cpp"): shutil.copy(os.path.join(HERE, f), OUT)
for f, g in (("settings", "WWSettings"), ("text", "WWText"), ("diary", "WWDiary"), ("version", "WWVersion"), ("inventory", "WWInventoryComponent")):
    shutil.copy(os.path.join(HERE, f"fake_{f}.h"), os.path.join(OUT, g + ".h"))

# Of GenesisCoop.cpp everything but what moves models about: the words, the differences, the world handed over, what is learned, and the whole line.
c = read(os.path.join(SRC, "GenesisCoop.cpp"))
coop = '#include "GenesisCoop.h"\n#include "GenesisParty.h"\n#include "WWLine.h"\n#include "WWVersion.h"\n#include "net.h"\n#include "game.h"\n#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))\n'
coop += cut(c, "static FString Tr(", "bool UGenesisSession::MateDrives")
coop += cut(c, "static float GXFilled", "void UGenesisSession::PruneAt") + cut(c, "// Owe: what the other side", "// A blow of the friend's")
coop += cut(c, "// ---- the line\n", "// ---- on the screen")
put("coop.cpp", coop)
# The names are cleaned and shown by the game's own rules, and the stacks counted by them.
s = read(os.path.join(SRC, "WWSettings.cpp")); w = read(os.path.join(SRC, "WWInventoryComponent.cpp"))
put("rules.cpp", '#include "WWSettings.h"\n#include "WWText.h"\n#include "WWInventoryComponent.h"\n' + cut(s, "FString UWWUserSettings::Clean", "const FString& UWWUserSettings::PersonKey")
    + cut(w, "int32 WWStacks::Count", "int32 UWWInventoryComponent::CountOf") + w[w.index("bool WWStacks::Add"):])

# Headers of the engine and of the rest of the game that are asked for and are not here are empty.
for f in list(os.listdir(OUT)):
    if f.endswith((".h", ".cpp")):
        for name in re.findall(r'^\s*#include "([^"]+)"', read(os.path.join(OUT, f)), re.M):
            p = os.path.join(OUT, name)
            if not os.path.exists(p):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                put(name, '#pragma once\n#include "net.h"\n' + ('#include "game.h"\n' if name in ("GenesisSession.h", "GenesisLobby.h", "WWCharacter.h") else ""))
units = ["coop.cpp", "rules.cpp", "main.cpp", "WWLine.cpp", "WWWire.cpp", "GenesisParty.cpp", "DominoNet.cpp", "DominoGame.cpp"]
runs = [(u, subprocess.Popen(["g++", "-std=c++20", "-O1", "-g", "-I.", "-Wall", "-Wextra", "-Wno-unused-parameter", "-Wno-unknown-pragmas", "-Wno-sign-compare", "-Wno-missing-field-initializers", "-c", u, "-o", u + ".o"], cwd=OUT)) for u in units]
if any([r.wait() for _, r in runs]): sys.exit("does not compile")
sys.exit(subprocess.call(["g++", *(u + ".o" for u in units), "-lz", "-lpthread", "-o", "two"], cwd=OUT))
