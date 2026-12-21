---
name: wildworks-project
description: "User's game Wildworks — UE5.9 first-person co-op factory/automation game; full plan in WILDWORKS_PLAN.md"
metadata:
  node_type: memory
  type: project
  originSessionId: 4f0097b7-0578-4e62-8486-5ec8ef944f12
  modified: 2026-12-19T18:27:28.966Z
---

User is building **Wildworks** (working title): first-person open-world factory/automation game, no shooting, 2–4 co-op via Steam P2P, Unreal Engine 5.9 with C++, realistic graphics from free assets, completely free release (itch.io demo then Steam). Plan confirmed 2026-12-19 via grilling; full decisions in `/home/panda/Desktop/testler/WILDWORKS_PLAN.md`.

**Why:** User switched from Unity → Unreal for realistic graphics; dropped shooting in favor of a manual-work → robots → conveyors loop; budget is $0.
**How to apply:** Development starts on a new Windows PC (Phase 0 in the plan). Old Unity prototype GrindFPS was deleted. User prefers questions as interactive inputs (AskUserQuestion), one by one, not in chat text; speaks Azerbaijani.

2026-12-19: user decided not to wait for the Windows PC; development started on this CachyOS laptop. Project lives in /home/panda/Desktop/testler/Wildworks (UE C++ skeleton, Blender props via Art/blender/make_models.py). UE 5.9 Linux download needs the user to sign in to their Epic account.

2026-12-20: UE 5.9 installed at ~/UnrealEngine/UE_5.9 (no debug symbols). Chapter 0 gameplay, Poly Haven CC0 forest level and STORY.md exist; rebuild steps are in WILDWORKS_PLAN.md. The 6 GB GPU cannot run two game instances at once (Vulkan out of memory), so ask the user to close their game window before a graphical test run.

Since 2026-12-20 the game runs as "Genesis" (map `/Game/Maps/Genesis`, flag `-genesis`, sources `Genesis*.cpp`, start with `Tools/wild`), written outside this session from the user's GENESIS research PDF. First-person hands are static posed meshes from `Art/blender/hands.py`. Do not test with flags that change graphics presets: the settings file `Saved/Config/LinuxEditor/GameUserSettings.ini` is shared with the user's own game and gets saved.

2026-12-20: Title screen added (GenesisTitle.cpp: Continue / New game → map cards / Load / Settings / Quit). User rejected the desert map (built at /Game/Maps/Desert but off the menu) and wants Epic's "Electric Dreams Env" (Fab, in their library, not yet on disk) as the first map. They also rejected the hand model from Downloads and will supply a new one. Stamina removed, Shift+C slide added, Kenney CC0 sounds in Art/audio. Windowed test runs receive the user's clicks: never test with flags that can write saves.

## 2026-12-20 (night): performance audit and UI brand
- Measured with `Tools/bench.sh <label> <preset 0-4|-1> <w> <h> [-wwgpu]` (nothing saved; `-wwpreset=`, `-wwscale=`, `-wwnosun` dev flags). On this laptop (RTX 3050 6 GB) 1080p: Low 45 FPS, Medium 17, High 6, Epic 3.
- The card never leaves power state P5 under full load (memory clock 810 of 7001 MHz, 40 W, nvidia-smi "SW Power Capping" counter runs the whole time); `powerprofilesctl set performance` did not change it. Needs root to look further; the user was told. Until fixed, every GPU number here is several times worse than the card's class.
- Engine's `RunHardwareBenchmark` is unusable here (scored the 3050 at 13000, chose Epic). The game instead starts at High with "Adaptive resolution" 45 FPS, which lowers render scale and then the whole preset from measured frame rate (`UWWUserSettings::Adapt`). DefaultsVersion 4 applied this once to the user's settings (they were on Epic; now Low).
- Kept fixes: tree wind no longer invalidates cached shadows (Rigid), Epic shadow bias 0 and fog grid 12/96 in DefaultScalability.ini, hand meshes not Nanite, Cinematic level in the menu. Config backup: Saved/ConfigBackup-2026-12-20/.
- UI follows `docs/brand-guidelines.md`; palette lives in `namespace GXC` (GenesisSession.h). HUD font lacks capital "Ə".
- Hands: black patches were a stale material pointing at the old model's texture; `Tools/hands_import.py` now deletes GX_skin before importing. User still wants a different, more real hand model.
- User gave a sudo password in chat; I do not type passwords, so nothing needing root was done.

2026-12-20 (evening): user asked for the map to be a desert with climbable mountains, rare trees, red gloves, "90% reality". Desert (/Game/Maps/Desert, slot Genesis_Desert) is now the first map on the title and what Tools/wild opens; the valley stays second. Terrain is slope-limited to 31° in Art/blender/valley.py. On this laptop the desert runs High at ~45-90 FPS where the forest gave 6. Dev flag -gxclick=x,y (1080 units) tests menu clicks. Still open: realistic animal pack (needs the user's Fab/Sketchfab account), realistic item models.
