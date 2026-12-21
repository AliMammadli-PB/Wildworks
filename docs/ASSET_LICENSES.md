# Asset licences and the "Allows usage with AI" flag

Checked on fab.com on 2026-12-20. Fab's listing field "Allows usage with AI" was read for every Fab pack this project
touches or was asked to touch. This file states facts found; it is not legal advice. Open decisions are at the end.

## Fab packs marked "Allows usage with AI: No"

| Pack | Publisher | In the project? | How it is used |
|---|---|---|---|
| Electric Dreams Env | Epic Games | **Yes**: the only map (`/Game/Levels/ElectricDreams_Env`) | Linked from the user's own download by `Tools/link_electric_dreams.ps1` (junctions, not in git). The game loads it by path. |
| Custom Gloves for MetaHuman - Rigged | VoxelForge-3D | **Yes**, since 2026-12-20 | The first-person hands (`GX_Open`, `GX_Grip`) are made from its glove mesh by `Art/blender/gloves.py` (copy in `Art/user/gloves`). The files on disk hold no skeleton and no textures; the leather is the CC0 Poly Haven one. The owner states the publisher gave permission; not seen by the AI assistant. Keep it in writing. |
| OWUI Settings Menu (Free) | GOUTAM Lab | **Yes**, since 2026-12-20: `Content/OWUI` (634 files) | Pause and settings menu. The owner states the publisher gave them the source and permission for this use; that permission was not seen by the AI assistant. Keep it in writing. The pack's music uses the MuseScore General SoundFont (MIT), notices in `Content/OWUI/Art/Music/CREDITS_AUDIO.txt`. |
| Game Animation Sample | Epic Games | No (downloaded to `..\gloves`, 7 GB, not in the project) | The owner states Epic gave permission; not seen by the AI assistant. Only its folder names and project file were read. |
| Lyra Starter Game | Epic Games | No | Not downloaded. |
| Animation Starter Pack | Epic Games | No | Not downloaded. |

### What happened with Electric Dreams (to be decided by the owner)
- It was integrated on 2026-12-20 **before** its flag was checked. During that work an AI assistant (Claude) did the
  following with it: read its project config and source file names, listed its content folder names, logged the names
  and sizes of its static meshes at runtime, and looked at about ten in-game screenshots showing the map.
- From the moment the flag was found (evening of 2026-12-20) no screenshot or file of that map has been given to the AI.
  Tests now run on `/Game/Maps/AnimQA`, built from engine basic shapes and this project's own models.
- Code written for that map refers to it by name only: the level path, the mesh-name words "Hornbeam", "Boulder",
  "ForestRock" (`UGenesisSession::Claim`), and the DLSS/time-of-day/placement code paths.
- The screenshots taken earlier are in `Saved/Screenshots/WindowsEditor/` (ScreenShot00000 to 00013).

## Other third-party content
| Content | Source | Licence | Note |
|---|---|---|---|
| Trees, rocks, props under `Content/Props` | Poly Haven | CC0 | fetched by `Tools/fetch_polyhaven.py` |
| Glove leather texture `leather_red_02` | Poly Haven | CC0 | tinted black in code |
| Manny mannequin, its animations (`Content/Characters/Mannequins`) | Unreal Engine template content | Unreal Engine EULA | not a Fab listing |
| Factory models under `Content/Meshes` | "Epic's Factory Environment Collection" (per a code comment) | **not verified** | flag on Fab not checked yet |
| First-person hand model `Art/user/hands/` (Hands.fbx) | downloaded by the user, source unknown | **unknown** | the current hands are built from it by `Art/blender/hands.py` |
| NVIDIA DLSS / Streamline plugins (`Plugins/DLSS`, `Plugins/Streamline*`) | developer.nvidia.com | NVIDIA RTX SDK EULA (accepted by the user) | not in git |

## Open decisions (left for the owner)
1. Keep Electric Dreams as the shipped map, or return to an own map (the old forest and valley maps are in git history).
2. Where did `Art/user/hands` come from and what is its licence? If unknown, it needs replacing before release.
3. Check the Fab flag and licence of the factory models in `Content/Meshes`.

## Quaternius Universal Animation Library 1 and 2 (added 2026-12-21)

- Source: https://opengameart.org/content/universal-animation-library and .../universal-animation-library-2 (author's own uploads; also quaternius.com). Free "Standard" versions only; the paid Pro/Source tiers were not bought.
- Licence: CC0 1.0 (public domain), stated in the `License.txt` inside each archive; copies in `Art/third_party/quaternius/`. Commercial use, modification and AI workflows are not restricted; safe in a public repository.
- In the project: `Art/third_party/quaternius/UAL1.fbx`, `UAL2.glb` -> `/Game/Genesis/Arms` (mannequin mesh, skeleton, 88 clips) via `Tools/arms_import.py`.
- Used by `Source/Wildworks/GenesisArms.cpp`: the player's own first-person body.
- The earlier self-made gloves (`/Game/Genesis/Hands/Rig`, Custom Gloves pack) are no longer drawn by default; `-wwoldhands` brings them back.
- Looked at and not used: Epic First Person Template (its arm animations are weapon ones: pistol/rifle), wrad-arms (low-poly; not needed).
