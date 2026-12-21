# Wildworks — davam üçün xülasə (2026-12-21)

Bu faylı yeni Claude sessiyasına ver: "docs/HANDOFF.md oxu və davam et".
İstifadəçi Azərbaycan/Türk dilində yazır; Azərbaycanca cavab ver.

## Layihə
- Birinci şəxsdən, döyüşsüz, co-op fabrik oyunu. Unreal Engine 5.9, C++.
- Hazırkı rejim **Genesis**: ibtidai sağ qalma → fabrik → planetin bərpası.
- Tam plan: `docs/WILDWORKS_PLAN.md`. Hekayə: `STORY.md`. Yaddaş qeydləri: `docs/memory/`.
- Sayt: playmint.tr/game (canlı versiya 0.2.1). **İstifadəçi açıq deməyincə release etmə.**
- Əvvəlki kompüter: CachyOS, i5-12450H, RTX 3050 6 GB, 1080p@144.

## Yeni kompüterdə qurulum
1. `git lfs install`, sonra repo-nu klonla (aktivlər LFS-dədir, ~2 GB).
2. UE 5.9 lazımdır. Yığma (Linux):
   `<UE>/Engine/Build/BatchFiles/Linux/Build.sh WildworksEditor Linux Development -project="$PWD/Wildworks.uproject"`
   Windows-da `Build.bat WildworksEditor Win64 Development ...`.
3. Repoda **olmayanlar**: `Binaries/ Intermediate/ Saved/ DerivedDataCache/` (yenidən yaranır),
   `Art/polyhaven/` və `Art/export/` (`Tools/fetch_polyhaven.py` ilə yenidən yüklənir; yalnız
   aktivləri yenidən import etmək lazım olsa gərəkdir — `Content/` artıq hazırdır).
   Yaddaş (save) faylları və `Saved/MapBackup-2026-12-20/` köhnə kompüterdə qalıb.
4. Oyunu aç: `Tools/wild` (Linux; `/Game/Maps/Desert` açır). Yol sabitləri köhnə kompüterə
   görədir (`~/UnrealEngine/UE_5.9`), lazım olsa düzəlt.

## Faydalı əmrlər
- Şəkil sınağı: `UnrealEditor Wildworks.uproject /Game/Maps/<Desert|Genesis> -genesis -gxtest -gxskip -game -windowed -ResX=1600 -ResY=900 -wwlang=1 -wwshot=12`
  → `Saved/Screenshots/`, logda "GENESIS TEST PASS" olmalıdır.
- Dev bayraqları: `-gxtest -gxskip -gxkit -gxpick -gxpack -gxcraft=N -gxtitle=N -gxnew -gxfactory
  -gxclick=x,y -wwpreset=N -wwscale= -wwshot= -wwmenu -wwat=x,y,yaw,pitch -wwwalk -wwrun`.
  `-gxtest`/`-wwshot` save yazmır; `-gxnew` `Genesis_Test` slotundan istifadə edir.
- Relyef: `blender -b --python Art/blender/valley.py [-- Desert]` → `Tools/valley_import.py`
  (`GENESIS_MAP_NAME=Desert`) → köhnə .umap-ı kənara çək → `GENESIS_MAP=Desert|1 Tools/build_level.py`.
- Mətn yoxlaması: `python3 Tools/check_text.py`. Ölçmə: `MAP=Desert Tools/bench.sh <ad> <preset> <w> <h>`.

## Son sessiyada edilənlər (20–21 dekabr)
- **Yeni xəritə Səhra** (`Content/Maps/Desert.umap`): qum təpələri, hamar dağlar, 42 seyrək ağac.
  Menyuda birinci xəritədir (slot `Genesis_Desert`); meşə vadisi ikincidir (slot `Genesis`).
- **Dağlar**: hər iki xəritədə yamac 31°-dən dik deyil (`valley.py` slope limiter, assert ilə);
  qaya divarları kiçik daşlarla əvəz olundu; dünya kənarı 238 m radiusda məhdudlaşır.
- **Əllər** (`GenesisPose.cpp`): qırmızı dəri əlcək (`Tools/glove_import.py`, M_Glove), hər iki əl
  dayananda görünür, qaçanda yellənmə/gecikmə, boş əl qolun xətti üzrə, tünd dəri qol.
- **Menyu** (`GenesisHUD.cpp`, `GenesisTitle.cpp`, `WWSettings.*`): ayarlar yenidən çəkildi —
  bölmə tabları, siçanla sürüşən barlar (həssaslıq, FOV, səs, görüntü miqyası), "Oyuna qayıt /
  Baş menyu / Oyundan çıx"; xəritə kartına klik oyunu başladır.
- **Heyvanlar** (`WWAnimal.cpp`): sürət yumşaq dəyişir, dönmə məhduddur, bədən yerə uyğun əyilir.
- FPS limiti 90, AdaptiveFPS 45 (köhnə kompüterin `GameUserSettings.ini`-sində; repoda yoxdur).

## Windows kompüterinə köçüd (2026-12-20/21, ikinci sessiya)
- İş indi Windows-dadır (Ryzen 7 9800X3D, RTX 5080). UE 5.9: `C:\Users\Cavidan\Epic Games\UE_5.9`, kompilyator: VS 2022 Build Tools
  (+ .NET Framework 4.8.1 Developer Pack, onsuz UBT "SwarmInterface" xətası verir).
- **Xəritə: yalnız Electric Dreams** (`/Game/Levels/ElectricDreams_Env`, slot `Genesis_Dreams`). Köhnə meşə və Səhra menyudan çıxarılıb.
  Epic-in "Electric Dreams Env" nümunəsi (Fab, 56 GB) repoda **yoxdur**: onu Fab-dan UE 5.9 üçün endir, sonra
  `powershell -ExecutionPolicy Bypass -File Tools\link_electric_dreams.ps1` işə sal (məzmunu junction/hard link ilə bağlayır, modulunu və
  3 plaginini kopyalayır). Bunsuz layihə yığılmır.
- Xəritənin öz oyun rejimi var; bizimki URL seçimi ilə qalib gəlir (`?game=/Script/Wildworks.WWGameMode`, `LocalMapOptions`).
- Kodda "Terrain" meşi olmayan xəritə yolu: `UGenesisSession::Ground == nullptr` → `Origin`, `Populate()` (axın bitəndən sonra),
  `SpawnNodes()` (müvəqqəti küknar/daş/filiz), `IsGround()`. Heyvanlar və yağış bu xəritədə söndürülüb.
- Başlatma: `Tools\wild.bat` (yığır, sonra açır). Pəncərəsiz sınaq: `UnrealEditor.exe Wildworks.uproject -genesis -gxtest -gxskip -game
  -RenderOffscreen -nosound -wwshot=150 -abslog=...`.
- **Quraşdırıcı yenidən yazılıb** (`Tools/launcher/launcher.c`, `build.bat`): pəncərəli, ikonlu, fayl yoxlaması, davam edən yükləmə,
  "yeni versiya çıxıb → Yenilə" soruşması, silmə. Köhnə 0.2.1 setup-ı eyni anda bir neçə dəfə açılanda boş siyahı yadda saxlayıb
  "Wildworks.exe is missing" verirdi. Yeni setup hələ **sayta qoyulmayıb** (istifadəçi əvvəl görmək istəyir).
- `Tools/release.sh`, `publish.sh`, `wild`, `bench.sh` hələ Linux üçündür; Windows-da release skripti yazılmayıb.

## Yoxlanılıb / yoxlanılmayıb
- Yoxlanılıb: yığma uğurlu, "GENESIS TEST PASS" hər iki xəritədə, şəkillərlə əllər/menyu/xəritələr.
- Yoxlanılmayıb: dağa əllə çıxmaq, heyvan hərəkəti vizual, siçanla fiziki sürüşdürmə.
- **Meşə xəritəsi ağırdır**: yamacdan çəkilən sınaqda 16 FPS (səhra 46). Uzaq ağaclar kobuddur.

## Açıq qalan işlər
1. Real heyvan paketi (Fab/Sketchfab — istifadəçinin hesabı və lisenziya qəbulu lazımdır; "AI ilə
   istifadə: Xeyr" yazılan paketlərə toxunma).
2. Real əşya modelləri; işıq/kölgə/addım effektləri ("90% reallıq" tələbi).
3. Meşə performansı; PSO donmaları (hər açılışda 100–150); DLSS quraşdırılmayıb.
4. Balta tutanda sağ biləkdə kiçik keçid xətti; yumruq modeli hələ bucaqlıdır.
5. Səhra kartının şəkli köhnədir; `~/Desktop/Wildworks-Test.sh` köhnə Forest rejimini açır.

## İstifadəçinin daimi qaydaları
- Əvvəl lokal test, release yalnız xahişlə. İstifadəçinin açıq oyununu bağlama, o oynayarkən yığma.
- Parol/token daxil etmə, hesabda lisenziya qəbul etmə. Admin panel parolu çatda yazılmır.
- Minimal kod ("ponytail" rejimi), HUD 1080 vahidində, mətnlər `GX("az","en","tr")` / `WWT()`.
