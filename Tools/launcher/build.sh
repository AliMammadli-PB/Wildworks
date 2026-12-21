#!/bin/bash
# Builds WildworksLauncher.exe with the Microsoft compiler under Wine (see msvc-wine in ~/UnrealEngine).
cd "$(dirname "$0")"
export WINEPREFIX=$HOME/UnrealEngine/wineprefix WINEDEBUG=-all
M='Z:\home\panda\UnrealEngine\msvc'; V="$M\\VC\\Tools\\MSVC\\14.44.35207"; K="$M\\Windows Kits\\10"; S=10.0.26100.0
export INCLUDE="$V\\include;$K\\Include\\$S\\ucrt;$K\\Include\\$S\\um;$K\\Include\\$S\\shared" LIB="$V\\lib\\x64;$K\\Lib\\$S\\ucrt\\x64;$K\\Lib\\$S\\um\\x64"
wine ~/UnrealEngine/msvc/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x64/cl.exe /nologo /O1 /MT /W3 launcher.c /Fe:WildworksLauncher.exe wininet.lib bcrypt.lib ole32.lib shell32.lib uuid.lib | tr -d '\r' | grep -v '^launcher.c$'
rm -f launcher.obj; wine WildworksLauncher.exe --selftest | tr -d '\r'
