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
- In the default first-person view the mannequin provides the body and legs. The field gloves and jacket replace the visible arms. Use `-wwmannequin` for the mannequin arms and `-wwoldhands` for the original glove rig without the body.
- Looked at and not used: Epic First Person Template (its arm animations are weapon ones: pistol/rifle), wrad-arms (low-poly; not needed).

## Field equipment

- `Art/genesis/field/FieldHand.fbx` derives from the existing VoxelForge-3D glove listed above. The same licence applies. `Art/blender/field_cuff.py` adds the closed wrist to GX_Hand. The leather uses the project's existing Poly Haven leather_red_02 maps.
- `Art/blender/field_sleeve.py` generates the jacket geometry. The colour, normal and roughness maps are [Denim Fabric by Rob Tuytel](https://polyhaven.com/a/denim_fabric), CC0, downloaded at 1K.
- `Art/genesis/field/BuildSupplies.png` is a generated transparent inventory atlas for wood, stone, planks and clay.
- Run the Blender scripts in background mode, then run `Tools/field_import.py` and `Tools/field_hand_import.py` with Unreal's Python commandlet and `-AllowCommandletRendering`. The imported assets live under `/Game/Genesis/Field`.

## Ambience, music and the health bar (added 2026-12-21)

- `Art/genesis/Birds.wav`, `Leaves.wav`, `Music.wav` (`/Game/Genesis/Birds|Leaves|Music`): synthesised from sines and noise by `Tools/ambient_audio.py`. Nothing recorded or licensed from anyone.
- `Art/genesis/interface/HealthWolf8.png` (`/Game/Genesis/UI/HealthWolf8`): supplied by the project owner (AI-generated image). Its terms are those of the tool it was made with; not checked here.

## Nox Sound — Essentials Series (footsteps and ambience)

- Source: `Essentials_Series_NOX_SOUND.zip`, supplied by the owner (publisher page: asoundeffect.com/sounddesigner/nox-sound).
- Licence: CC0, as stated in the pack's own `Essentials_Series_README.pdf` ("All these sounds are under CC0 license").
- Used: 173 footsteps (grass, leaves, mud, rock, water, wood, metal, sand; walk, run, jump) and 9 tall-grass movements,
  converted to 16 bit mono in `Art/audio/nox`, imported as `/Game/Audio/nox_*` by `Tools/nox_import.py`;
  the forest birds, forest wind and night loops as `Art/genesis/Birds.wav`, `Leaves.wav`, `Night.wav`.
- The synthesised Birds and Leaves loops they replace are gone; `Music.wav` is still made by `Tools/ambient_audio.py`.

## Techwear outfit and body presets (MetaHuman) — licence not yet confirmed

- Source: `oa_techwearoutfit.mhpkg` and `techwearbodypresets.zip`, supplied by the owner from their Downloads folder.
  Where they were obtained and whether the listing allows use with AI has **not been stated**.
- In the project: `Content/Outfits/`, `Content/EditableCharacters/` and the converted `Content/Genesis/Outfit/Techwear`
  (made by `Tools/outfit_import.py`). Without them the game falls back to the Quaternius mannequin.
- 2026-12-21: committed and pushed to the public GitHub repository on the owner's instruction, so the designer can see
  the body, skeleton and outfit. The licence is still unconfirmed: confirm it, or take the folders out again.
- Until the AI-usage status is known, no screenshot showing this outfit is given to an AI model; it was wired in by log only.

## Plains ground (2026-12-21): Electric Dreams Megascans on the game's own map

- `Tools/plains_ground.py` builds `/Game/Genesis/Plains/M_PlainsGround` from Electric Dreams' Megascans surfaces
  (MossyGrass, DriedGrassOnDampSoil, MossyRockyGround, JungleGround) and grass types from its Kikuyu grass, clover
  and ground cover meshes, at the owner's request. The noise texture, physical materials and layout are our own.
- Electric Dreams is marked "Allows usage with AI: No". **From now on screenshots of the Plains map show these assets
  and are not given to an AI model**; the layout was checked on `/Game/Maps/GroundTest` with the project's CC0
  textures (`-wwground=cc0`), and the Megascans version by log, frame rate and colour statistics only.

## Tree felling sounds and effects (2026-12-21)

- `Art/audio/src/bsb_0705_ax_on_log.wav` and `bsb_2750_chainsaw_and_falling_tree.wav`: BigSoundBank (Joseph Sardin), CC0,
  https://bigsoundbank.com/ax-on-log-s0705.html and https://bigsoundbank.com/chainsaw-and-falling-tree-s2750.html.
  `Tools/chop_audio.py` cuts them into `Art/audio/chop/chop_*.wav`; of the second only the 2.6 s after the saw has
  stopped is used. `chop_swing_*` (the axe through air) is made by that script from noise: ours.
- `Art/genesis/chop/*` (cut decals, splinter models) are drawn by `Tools/chop_art.py`: ours.
- These replace Kenney's `impact_wood_*`, `impact_generic_light_*` and the `creak_*` set for trees; those files stay in the project.

## Factory, power grid and ore models (2026-12-22)

- `Art/genesis/factory/*` and `Content/Genesis/Factory/*` (machines, belts, pipes, wires, poles, decks, house parts, ore
  outcrops, items and their icons): modelled and baked by `Art/blender/factory.py` and `Art/blender/kit.py`. Ours.
- The larger surfaces use Poly Haven photographs (CC0, https://polyhaven.com/license), fetched by `Tools/fetch_polyhaven.py`:
  concrete_floor_02, green_metal_rust, weathered_brown_planks, brown_planks_03, castle_wall_slates, roof_09.
- They replace the Epic Electric Dreams skins the machines wore before.

## The player's character (2026-12-22): "Survival Character FREE" by Arberry — no AI use, no redistribution

- Supplied by the project owner (`survival_character.fbx/.blend/.mb`, `textures.zip` from their Downloads folder, from fab.com).
  The same set is listed at https://www.fab.com/listings/11d20d01-b764-4936-8163-cb20d05c369e ("Allows usage with AI: No")
  and https://www.cgtrader.com/free-3d-models/character/man/survival-character ("Royalty Free License (no AI)"). Matched by
  name, parts, formats and texture sizes; the owner has not yet confirmed which page and which licence tier it was.
- **The files are not in this public repository** (`.gitignore`: `Art/user/survival_character/`, `Content/Genesis/Character/`).
  Only the packaged game carries them. `Tools/character_import.py` makes the assets from the owner's files. Without them the
  game falls back to the earlier body.
- **No picture that shows this character and none of its textures is given to an AI model.** Bone names, vertex counts, texture
  coordinates' tiles and sizes were read by script; its look has to be checked by a person. The hands' grip is worked out by
  measuring (`Wrap`, GenesisArms.cpp) and checked on the CC0 mannequin (`-wwmannequin`).

## The observatory's recording in English and Turkish (2026-12-22)

- `Art/genesis/StationEN.flac`, `StationTR.flac`: spoken by `Tools/station_voice.py`, our own text. English: Kokoro v1.0 (Apache 2.0),
  voice am_michael. Turkish: Piper voice tr_TR-fahrettin-medium (recordings CC0, NabuCasa voice-datasets; fine-tuned from
  Piper's English "lessac" voice). The models themselves are not in the project.

## 0.7.0
- `Content/Genesis/Stream`: the bed, the water and their materials are our own (`Tools/stream_shape.py`, `Tools/vale_stream.py`), with the pebbles of Poly Haven's `ganges_river_pebbles` (CC0)
  and our own `Art/genesis/StreamNoise.png` (`Tools/stream_textures.py`). The stones and plants along it are the Poly Haven models already in the project (CC0).
- `Art/audio/real/stream_calm.flac`, `stream_fast.flac`: cut by `Tools/real_audio.py` from the Nox Sound recordings below (CC0, supplied by the owner). The whole recordings are on the branch `assets/real-sounds`.
- `Art/audio/real/hurt_000-005.flac` (the player hurt): made by `Tools/voice_audio.py` from three recorded voices. `dsplpain` from Freedoom (https://github.com/freedoom/freedoom), `plroof` and `plrpai` from Blasphemer
  (https://github.com/Blasphemer/blasphemer), both under the BSD licence below, which has to go with the game (`Content/Genesis/Licenses/THIRD_PARTY.txt`).
- `Art/audio/real/stag_snort_000-002.flac`: synthesised by the same script.
- `Content/Props/fir_roots` (the roots of the firs): our own, `Art/blender/roots.py`, in the bark of Poly Haven's fir (CC0).
- Recordings from Freesound were tried in development and taken out before the release: that site does not allow automated download.
  - stream_calm: "Ambiance_Stream_Calm_Loop_Stereo", Nox Sound, Essentials Series pack
  - stream_calm: "Ambiance_Stream_Moderate_Skogafoss_Close_Loop_Stereo_01", Nox Sound, Essentials Series pack
  - stream_fast: "Ambiance_Stream_Moderate_Skogafoss_Close_Loop_Stereo_02", Nox Sound, Essentials Series pack
  - stream_fast: "Ambiance_Waterfall_Calm_Loop_Stereo", Nox Sound, Essentials Series pack

## Opening film sounds, 2026-12-23
- `Art/film/sound/*.flac`, cut by `Tools/film_audio.py`. Licences read on each archive.org item on 2026-12-23.
- "Red Library", "Gold Tape" and "SSE Library" (USC Cinema / Sunset Editorial film studio effects): CC0 1.0.
- geese_near: U.S. Fish and Wildlife Service, public domain. geese_flock: Yellowstone National Park Sound Library, public domain; credit NPS & MSU Acoustic Atlas / Jennifer Jerrett.
- forest_morning: recorded by avoelzing near Forbach in the Black Forest, radio aporee, Public Domain Mark 1.0.
  - plane_cabin: "G03-10-Light Plane Piper Cub Interior", https://archive.org/details/GOLD_TAPE_03_Aircraft-Light_Planes
  - plane_outside: "G03-05-Light Plane Steady", https://archive.org/details/GOLD_TAPE_03_Aircraft-Light_Planes
  - plane_pass: "G03-06-Light Plane-Piper Cub", https://archive.org/details/GOLD_TAPE_03_Aircraft-Light_Planes
  - engine_stop: "G03-13-Proctor Light Plane Idles and Stops", https://archive.org/details/GOLD_TAPE_03_Aircraft-Light_Planes
  - engine_cough: "G02-20-Biplane Engine Sputters", https://archive.org/details/GOLD_TAPE_01_02_Aircraft-Biplanes
  - engine_cough: "AEROProp_Small fighter prop motor sputters; dive_CS_USC", https://archive.org/details/SSE_Library_AIRCRAFT
  - cabin_rattle: "METLMvmt_Fender flapping on damaged car; bouncing_CS_USC", https://archive.org/details/SSE_Library_METAL
  - cabin_rattle: "R16-43-Metal Rattling and Dragging", https://archive.org/details/Red_Library_Metal
  - geese_near: "2233-2", https://archive.org/details/CanadaGeeseHonking_876
  - geese_flock: "01-Canada-Geese", https://archive.org/details/nps-yell-sounds-canadagoose
  - wing_beats: "BIRDMisc-WINGS_Goose wing flaps indoors; or indoor fight_CS_USC", https://archive.org/details/SSE_Library_BIRDS
  - wing_beats: "R21-40b-Bird Wings Flapping", https://archive.org/details/Red_Library_Animals_Birds
  - metal_blow: "METLImpt_Man falling on car hood; foley_CS_USC", https://archive.org/details/SSE_Library_METAL
  - glass_crack: "GLASBrk_Small & medium glass breaking; many takes_CS_USC", https://archive.org/details/SSE_Library_GLASS
  - wind_door: "WINDDsgn_Tornado wind; canvas wind machine_CS_USC", https://archive.org/details/SSE_Library_WIND
  - wind_canopy: "R22-14-Classic Whistling Wind", https://archive.org/details/Red_Library_Nature_Wind
  - chute_open: "G39-19-Parachute Swish Snap", https://archive.org/details/GOLD_TAPE_39_Miscellaneous
  - chute_open: "R24-18-Tent or Tarp Whoosh", https://archive.org/details/Red_Library_Foley_Props_3
  - cloth_flap: "R27-32-Heavy Cloth Fluttering or Torch", https://archive.org/details/Red_Library_Foley_Props_5
  - webbing_creak: "R26-20-Foley Saddle Leather and Chains", https://archive.org/details/Red_Library_Foley_Props_4
  - cloth_rip: "R20-12-Paper Rips", https://archive.org/details/Red_Library_Foley_Props_4
  - click: "MECHClik_Metal clicks; several takes_CS_USC", https://archive.org/details/SSE_Library_MECHANICAL
  - branch_snap: "R27-08-Snap and Break Large Stick or Limb", https://archive.org/details/Red_Library_Foley_Props_4
  - branches_whip: "R12-56-Horse Moves Through Heavy Brush", https://archive.org/details/Red_Library_Animals_Horses_1
  - branches_whip: "R22-38-Crush Leaves and Twigs", https://archive.org/details/Red_Library_Foley_Props_3
  - body_fall: "G24-02-Body Fall on Dirt", https://archive.org/details/GOLD_TAPE_24_Body_Falls
  - forest_morning: "RoteLache", https://archive.org/details/aporee_44034_50101
  - radio_shortwave: "COMStatic_Shortwave radio with electrical noises &_CS_USC", https://archive.org/details/SSE_Library_COMMUNICATIONS
  - radio_tuning: "R18-11-Oscillator Tuning", https://archive.org/details/Red_Library_Communications

## Film studio sound effects (USC / Sunset Editorial), 2026-12-23
- Sounds in `Art/audio/real` cut by `Tools/archive_audio.py` from the "Red Library", "Gold Tape" and "SSE Library" collections on archive.org: old film studio effects from the USC Cinema
  and Sunset Editorial collections. Licence: CC0 1.0, as set on every one of these archive.org items (read on 2026-12-23). No single recordist is named there. No credit is required.
- They replace the hurt_* and stag_snort_* of the same names. stream_calm and stream_fast are not touched.
  - chop_hit: "R15-11-Axe Thuds", https://archive.org/details/Red_Library_Tools
  - chop_hit: "WOODImpt_Two people chopping a tree with axes_CS_USC", https://archive.org/details/SSE_Library_WOOD
  - chop_crack: "R27-16-Wood Splinters and Creaks", https://archive.org/details/Red_Library_Creaks
  - chop_crack: "R22-32-Chop and Smash Wood Objects", https://archive.org/details/Red_Library_Foley_Props_2
  - chop_branch: "R27-14-Break Sticks and Twigs", https://archive.org/details/Red_Library_Foley_Props_5
  - chop_rush: "R22-33-Tree Falls and Hits Ground", https://archive.org/details/Red_Library_Nature_Rain
  - chop_rush, chop_thud: "R22-44-Tree Falls and Hits Ground", https://archive.org/details/Red_Library_Nature_Rain
  - chop_thud: "G26-24-Tree Crashes", https://archive.org/details/GOLD_TAPE_26_Crashes
  - tree_creak: "R22-45-Big Wood Creaks", https://archive.org/details/Red_Library_Foley_Props_3
  - splash_big: "R23-45-Jumping Into Water", https://archive.org/details/Red_Library_Water_2
  - splash_big: "R23-06-Man Splashing", https://archive.org/details/Red_Library_Water_1
  - hurt: "R19-16-Male Grunts", https://archive.org/details/Red_Library_Voices_Men_2
  - pain: "R15-29-Man Grunting in Pain", https://archive.org/details/Red_Library_Fights
  - effort: "R27-23-Man Grunts and Strains", https://archive.org/details/Red_Library_Voices_Men_2
  - stag_snort: "R13-04-Horse Snort", https://archive.org/details/Red_Library_Animals_Horses_1
  - stag_snort: "G38-16-Four Horse Snorts", https://archive.org/details/GOLD_TAPE_38_Horses
  - boar: "R01-56-Pig Snorts and Squeals", https://archive.org/details/Red_Library_Animals_Farm
  - bear_roar: "R19-13-Bear Roaring", https://archive.org/details/Red_Library_Animals_Misc
  - gull: "R01-71-Close up Seagull", https://archive.org/details/Red_Library_Animals_Birds
  - wolf_howl: "ANMLWdog_Wolf howls with reverb_CS_USC", https://archive.org/details/SSE_Library_ANIMALS
  - snow_step: "R10-35-Footsteps in Deep Snow", https://archive.org/details/Red_Library_Footsteps_2
  - snow_fall: "SNOWImpt_Body falls in hard snow_CS_USC", https://archive.org/details/SSE_Library_SNOW
  - wind_winter: "R27-28-Big Cold Winter Wind", https://archive.org/details/Red_Library_Nature_Wind
  - wind_arctic: "WIND_Cold Arctic wind_CS_USC", https://archive.org/details/SSE_Library_WIND
  - sea_surf: "WATRSurf_Surf; medium distance; loopable_CS_USC", https://archive.org/details/SSE_Library_WATER
  - sea_rocks: "G53-10-Surf on Rocks", https://archive.org/details/GOLD_TAPE_53_54_Water
  - ship_creak: "R28-03-Large Wood Ship Creaking", https://archive.org/details/Red_Library_Creaks
  - ship_horn: "G37-08-Ship Horn", https://archive.org/details/GOLD_TAPE_37_Horns
  - ship_horn: "HORNAir_Fog horn with echo_CS_USC", https://archive.org/details/SSE_Library_HORNS
  - ship_engine: "G22-24-Steam Boat or Barge", https://archive.org/details/GOLD_TAPE_22_Boats
  - LoopMiner: "TOOLPneu_Pneumatic jack hammer; not much detail_CS_USC", https://archive.org/details/SSE_Library_TOOLS
  - LoopPress: "MACHInd_Metallic pounding in factory_CS_USC", https://archive.org/details/SSE_Library_MACHINES
  - LoopAssembler: "G40-08-Large Clattering Machines", https://archive.org/details/GOLD_TAPE_40_Motors
  - LoopBelt: "R29-19-Conveyor Belt with Workers or Large Machine", https://archive.org/details/Red_Library_Machines_2
  - LoopPump: "G39-12-Noisy Water Pump", https://archive.org/details/GOLD_TAPE_39_Miscellaneous
  - LoopRefinery: "G39-25-Oil Boil", https://archive.org/details/GOLD_TAPE_39_Miscellaneous
  - LoopSmelter: "R22-40-Factory Ambience - Large Furnace", https://archive.org/details/Red_Library_Ambience_3
  - LoopCoalGen: "R09-60-Furnace Flame", https://archive.org/details/Red_Library_Fire
  - LoopCoalGen: "TRNSteam_Old steam engine train idling and pumping_CS_USC", https://archive.org/details/SSE_Library_TRAINS
  - LoopRefinery: "MACHInd_Generator building_CS_USC", https://archive.org/details/SSE_Library_MACHINES
  - LoopFuelGen: "G40-14-Diesel Engine", https://archive.org/details/GOLD_TAPE_40_Motors
  - LoopOilRig: "AMBInd-OIL FIELD_Oil field background_CS_USC", https://archive.org/details/SSE_Library_AMBIENCE
  - LoopWindmill: "MACHAntq-WINDMILL_Windmill turning and creaking_CS_USC", https://archive.org/details/SSE_Library_MACHINES
  - LoopDrone: "R29-06-Mechanical Machine Constant High-Speed Running", https://archive.org/details/Red_Library_Machines_2
  - LoopServer: "MACHHvac_Loud exhaust fan in large interior space_CS_USC", https://archive.org/details/SSE_Library_MACHINES

## 0.6.0
- Tank, booster pump, fusion reactor, molecular assembler, forest capsule and their icons: our own, `Art/blender/factory.py`.
- `Art/genesis/tale/Tale*14-18.flac`: our own text, the same free voices as the messages before them.

## 0.5.0
- `Art/genesis/factory/Field.glb` and its icons (sorter, drone port, drone, trap, meat, roast, berries): our own, `Art/blender/factory.py`.
- `Art/genesis/machine/LoopDrone.flac`: synthesised by `Tools/machine_audio.py drone`.
- `Art/genesis/tale/Tale*10-13.flac` (Sevda's notes): our own text. English: Kokoro v1.0 `af_kore` (Apache 2.0). Turkish and Azerbaijani: Piper `tr_TR-fahrettin-medium` (CC0 recordings), raised in pitch. The Turkish voice `dfki` was not used: its recordings are CC BY-NC-SA.
- The rabbit, stag and doe now also live in Fir Vale: Cestmir Dammer's CC0 animals, as before.

## 0.4.2 sound
- `Art/genesis/machine/*.flac` (twelve machine loops, three pieces of music): synthesised by `Tools/machine_audio.py`. Nothing recorded or licensed from anyone. The old `Music.wav` is no longer imported.
- `Art/genesis/tale/*.flac`, `Art/genesis/StationAZ.flac`: our own text (`Tools/tales.json`, `Tools/station_voice.py`). English: Kokoro v1.0 (Apache 2.0). Turkish and Azerbaijani: Piper `tr_TR-fahrettin-medium` (CC0 recordings).

## Web page (Tools/site)
- `img/hero-*`, `img/og-*` and the nine era pictures: rendered from our own machine models (`Art/blender/factory.py`), with trees, grass and ground made by script. No Electric Dreams/Megascans, no character, not game screenshots.
- `fonts/roboto-*.woff2`: Roboto (SIL Open Font License 1.1, `fonts/OFL.txt`), from `@fontsource-variable/roboto` 5.3.1.
