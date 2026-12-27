# Açıq işlər (2026-12-26)

Köhnə siyahı (2026-12-20) git tarixçəsindədir. Buraxılışların təfərrüatı: `docs/HANDOFF.md`.

## Yalnız layihə sahibi edə bilər

- **Başladıcının imzası.** Yeniləmə https ilə gəlir və hər fayl sha256 ilə yoxlanır, amma siyahının özü imzalanmır: serverə girən adam oyunçulara başqa fayl göndərə bilər. Bunun üçün gizli açar
  lazımdır. O, sahibdə qalmalı və ehtiyat nüsxəsi olmalıdır: itsə, oyunçuların başladıcısı bir daha yenilənməz. Qərar veriləndən sonra yoxlama `launcher.c` (`FetchManifest`) və `publish.py`-a yazılır.
- **Lisenziyalar** (`docs/ASSET_LICENSES.md`): əl modeli (mənbəyi tapılıb, CC BY 4.0; oyuna qaytarmaq sahibin qərarıdır), Fab-da "AI: No" işarəli paketlər, NVIDIA bildirişləri.
- **İki kompüterdə iki nəfərlik oyun.** İndiyə qədər yalnız bir kompüterdə iki oyunla sınanıb.
- **Zəif kompüterdə sürət.** 6 GB və 8 GB videokartda ölçülməyib.

## Kod

- `UGenesisSession` hələ də çox böyükdür. Şahmat və domino ayrıldı (`GenesisTables.h`); eyni üsulla növbəti namizədlər: foto rejimi, nərdivan, körpü, lobbi, dostlar.
- 100 sətirdən uzun 70 funksiya var. Ən uzunları: `Anim` (`GenesisPose.cpp`, 550 sətir), `Tick` (`GenesisPlay.cpp`, 529), `Draw` (`GenesisHUD.cpp`, 482).
- Birgə oyun iki nəfərlikdir. Daha çoxu üçün `FGXNews` və `FGXTruth` bir neçə qonağa görə yenidən qurulmalıdır.
- İki nəfər şahmat və ya domino masasında birlikdə oynaya bilmir: masada oturanın oyunu ikisi üçün də saxlanır.
- Gamepad düymələrini ayarlarda dəyişmək olmur, yalnız klaviatura düymələrini dəyişmək olur.

## Yoxlanmalı

- 2026-12-26 dəyişikliklərindən sonra `Tools\check.ps1` bütöv işləməyib. Ondan əvvəlki son nəticədə `ground` sınağı düşmüşdü (yerdən yuxarıda qalan 175 nöqtə).
