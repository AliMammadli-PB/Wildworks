# 23:16 Yeddi Diş Adası

(Əvvəlki adı Wildworks. Layihə faylı, modul və qovluq adları elə qalıb.)

Birinci şəxs görünüşlü, döyüşsüz zavod və sağ qalma oyunu. Əliboş adaya düşürsən, daş baltadan süni intellektə qədər doqquz dövr keçirsən, zavod qurursan və vadinin havasını
təmizləyirsən. Tək və ya iki nəfər oynanır. Dillər: Azərbaycan, ingilis, türk. Unreal Engine 5.9, C++.

## Haradan başlamalı

| Nə lazımdır | Harada |
|---|---|
| Layihənin vəziyyəti və qaydaları | [docs/HANDOFF.md](docs/HANDOFF.md) |
| Açıq qalan işlər | [docs/TODO.md](docs/TODO.md) |
| Hekayə | [STORY.md](STORY.md) |
| İki nəfərlik oyun | [docs/COOP.md](docs/COOP.md) |
| Şahmat və domino | [docs/CHESS.md](docs/CHESS.md), [docs/DOMINO.md](docs/DOMINO.md) |
| Aktivlərin lisenziyaları | [docs/ASSET_LICENSES.md](docs/ASSET_LICENSES.md) |
| İlk plan (2026-12-19, çoxu dəyişib) | [docs/WILDWORKS_PLAN.md](docs/WILDWORKS_PLAN.md) |

## Qurulum

1. `git lfs install`, sonra repo-nu klonla. Aktivlər LFS-dədir.
2. Unreal Engine 5.9 və Visual Studio 2022-nin C++ alətləri lazımdır.
3. Yığ (`<UE>` mühərrikin qovluğudur):

```powershell
& "<UE>\Engine\Build\BatchFiles\Build.bat" WildworksEditor Win64 Development "-project=$PWD\Wildworks.uproject" -NoHotReload -WaitMutex
```

## Yoxlama

| Əmr | Nə edir |
|---|---|
| `python Tools/quick.py` | Unreal-sız bütün yoxlamalar, təxminən on saniyə: şahmat, domino, mətnlər, server. GitHub hər push-da eynisini işə salır |
| `Tools\check.ps1` | Kodu yığır və oyunun öz qayda sınaqlarını adada pəncərəsiz oynayır. Uzun çəkir, çox yaddaş istəyir |
| `Tools\coop.ps1` | İki oyunu bir kompüterdə birləşdirir |

`-gx...` və `-ww...` açarları sınaq üçündür. Oyunçuya gedən (Shipping) buraxılışda onlar işləmir; yalnız `-wwlang=`, `-wwpreset=`, `-wwscale=` və `-wwnohz` qalır.

## Buraxılış

```powershell
Tools\release.ps1 0.9.8 -Shown "0.9.8 b16"
```

Bu, oyunu `..\Build\Wildworks-Windows` qovluğuna yığır və heç nə göndərmir. `-Publish` onu sayta çıxarır: **yalnız layihə sahibi açıq deyəndə.**

## Kod

| Yer | Nə var |
|---|---|
| `Source/Wildworks/GenesisSession.*` | Dünyada gedən oyun: hər sahə öz `Genesis*.cpp` faylındadır |
| `Source/Wildworks/GenesisWorld.*` | Saxlanan dünya və zavodun hesabı (`UGenesisSave`) |
| `Source/Wildworks/GenesisTables.h` | Şahmat və domino masaları, sessiyadan ayrı sinif |
| `Source/Wildworks/GenesisCoop.*`, `WWWire.*`, `WWLine.*` | İki nəfərlik oyun və xətti |
| `Source/Wildworks/WW*.cpp` | Personaj, ayarlar, ekran, gamepad, jurnal |
| `Source/ElectricDreamsSample` | Epic-in nümunə modulu, öz kodumuz deyil |
| `Server/` | Dostları birləşdirən server |
| `Tools/launcher/` | Oyunçunun başladıcısı və quraşdırıcısı |
| `Tools/`, `Art/` | Modelləri, səsləri və xəritəni hazırlayan skriptlər və mənbələr |

Ekrandakı hər mətn üç dildə yazılır: `GX("az","en","tr")` və ya `WWText.cpp`-də bir sətir.

# 23:16 Isle of Seven Teeth

A first-person survival and automation game in Unreal Engine 5.9 (C++). The game itself, with its installer, is at https://playmint.tr/game. It was called Wildworks before; the project file, the module and the folders keep that name.

### Building it from this repository

A clone alone does not build. Some parts may not be given on by us, and some are made again from what is here.

You need Windows, Unreal Engine 5.9 with Visual Studio 2022, Git LFS, Python 3 with Pillow, NumPy and SciPy, and much free space: the sample named below is 56 GB alone.

1. `git clone`, then `git lfs pull`.
2. **Electric Dreams Environment** (Epic, free in Fab, under its own licence): download it for your engine. `Tools\link_electric_dreams.ps1 -ED <its folder>` (on the same drive) links its folders into the project: `Content` (Megascans, PCG, Levels and more), `Plugins\SP_*`, `Source\ElectricDreamsSample`, `Config\DefaultGameplayTags.ini`.
3. **NVIDIA DLSS and Streamline** for Unreal Engine 5.9 (from developer.nvidia.com, under NVIDIA's licence): put the plugins into `Plugins`. Without them take `DLSS`, `StreamlineCore`, `StreamlineReflex` and `StreamlineDLSSG` out of `Wildworks.uproject`.
4. **The player's character** is a model whose licence does not let us pass it on. Without `Content\Genesis\Character` the game shows an earlier body in its place.
5. `python Tools\island_surfaces.py` makes the pictures of the island's ground (`Art\island\ready`). Only needed if you change the ground.
6. Open `Wildworks.uproject`, let it compile, and start with the map `/Game/Maps/Island`.

`Tools\make_world.ps1` imports models, sounds and materials again after a change in `Art`. `Tools\check.ps1` runs the game's own tests. `Tools\release.ps1` makes the package for the site.

### Where things are

- `Source/Wildworks`: the game. `GenesisSession.h` is the heart of it, each `Genesis*.cpp` one part (camp, machines, belts, story, chess, co-op).
- `Content/Genesis`, `Art`: our own models, sounds and pictures, and where they come from.
- `docs/HANDOFF.md`: how each part works and what has not been tried yet (in Azerbaijani).
- `docs/ASSET_LICENSES.md`: the source and licence of everything that is not our own. Read it before you use anything from here elsewhere.
