# Wildworks

A first-person survival and automation game in Unreal Engine 5.9 (C++). The game itself, with its installer, is at https://playmint.tr/game.

## Building it from this repository

A clone alone does not build. Some parts may not be given on by us, and some are made again from what is here.

You need Windows, Unreal Engine 5.9 with Visual Studio 2022, Git LFS, Python 3 with Pillow, NumPy and SciPy, and much free space: the sample named below is 56 GB alone.

1. `git clone`, then `git lfs pull`.
2. **Electric Dreams Environment** (Epic, free in Fab, under its own licence): download it for your engine. `Tools\link_electric_dreams.ps1 -ED <its folder>` (on the same drive) links its folders into the project: `Content` (Megascans, PCG, Levels and more), `Plugins\SP_*`, `Source\ElectricDreamsSample`, `Config\DefaultGameplayTags.ini`.
3. **NVIDIA DLSS and Streamline** for Unreal Engine 5.9 (from developer.nvidia.com, under NVIDIA's licence): put the plugins into `Plugins`. Without them take `DLSS`, `StreamlineCore`, `StreamlineReflex` and `StreamlineDLSSG` out of `Wildworks.uproject`.
4. **The player's character** is a model whose licence does not let us pass it on. Without `Content\Genesis\Character` the game shows an earlier body in its place.
5. `python Tools\island_surfaces.py` makes the pictures of the island's ground (`Art\island\ready`). Only needed if you change the ground.
6. Open `Wildworks.uproject`, let it compile, and start with the map `/Game/Maps/Island`.

`Tools\make_world.ps1` imports models, sounds and materials again after a change in `Art`. `Tools\check.ps1` runs the game's own tests. `Tools\release.ps1` makes the package for the site.

## Where things are

- `Source/Wildworks`: the game. `GenesisSession.h` is the heart of it, each `Genesis*.cpp` one part (camp, machines, belts, story, chess, co-op).
- `Content/Genesis`, `Art`: our own models, sounds and pictures, and where they come from.
- `docs/HANDOFF.md`: how each part works and what has not been tried yet (in Azerbaijani).
- `docs/ASSET_LICENSES.md`: the source and licence of everything that is not our own. Read it before you use anything from here elsewhere.
