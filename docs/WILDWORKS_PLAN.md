# Wildworks: oyun planı

> Yeni kompüterdə Claude Code-a belə yazın: **"WILDWORKS_PLAN.md faylını oxu və Faza 0-dan davam et"**.
> Bu plan 2026-12-19-da sorğu-sual (grilling) ilə təsdiqlənib. İşçi adı: Wildworks.

## Oyun bir cümlədə
Birinci şəxs görünüşlü, açıq dünyalı zavod oyunu. Oyunçu əvvəlcə əllə işləyib az pul qazanır, sonra robotlarla, ən sonda maşın və konveyerlərlə hər şeyi avtomatlaşdırır. 2–4 nəfər co-op oynamaq olur. Atışma yoxdur.

## Qərarlar

| Mövzu | Qərar |
|---|---|
| Əsas oyun | Əl işi → az pul → robotlar → maşın, konveyer, zavod |
| Döyüş | Yoxdur |
| Dünya | Seed ilə yaranan təxminən 16×16 km xəritə, 4 biom |
| Biomlar | **Meşə** (start: odun, daş, dəmir) · **Səhra** (neft, mis, günəş) · **Qarlı dağ** (nadir metal, soyuq) · **Sahil/bataqlıq** (balıq, duz, külək) |
| Fəaliyyətlər | Ağac kəsmə, qazma, yığma, əkinçilik, heyvandarlıq, balıq, yemək bişirmə, nəqliyyat, ev tikmə |
| İqtisadiyyat | Resurs → emal → məhsul → bazarda sat → pul. Pul texnologiya və maşın açır |
| Inkişaf | 8 pilləli texnologiya ağacı. Pillə 0: əl işi. Pillə 1–2: robotlar (kəsici, qazıcı, daşıyıcı). Pillə 3+: maşınlar, konveyer, elektrik. Pillələr pul və məhsul təhvili ilə açılır |
| Final | Bütün 4 biomu birləşdirən nəhəng enerji stansiyası və şəbəkə. Bitəndən sonra oyun davam edir |
| Rejimlər (oyunun əvvəlində seçilir) | **Peace:** təhlükə, aclıq və ölüm yoxdur. **Normal:** vəhşi heyvan, düşmə zərəri, qaranlıq gecə; ölümdə çantanın bir hissəsi itir. **Survival:** üstəlik aclıq, susuzluq, soyuq; ölümdə hər şey yerdə qalır |
| Co-op | 2–4 nəfər, Steam P2P, host oyunçu. Pul və texnologiya ümumidir, çanta hər oyunçunun özünə məxsusdur. Dünyanı host saxlayır |
| Uzunluq | Demo 2–3 saat, tam oyun 80–150 saat |
| Engine | **Unreal Engine 5.9**, əsas məntiq C++, Blueprint yalnız vizual ayarlar üçün |
| AI aləti | Epic-in rəsmi **Unreal MCP** serveri (UE 5.9-un içindədir, Claude Code-a qoşulur) |
| Qrafika | Realistik. Pulsuz assetlər: Megascans (Fab), Poly Haven, ambientCG |
| Repo | **Azure DevOps** (pulsuz private, git + LFS) |
| Platforma | Windows + Linux/Steam Deck. Mac sonra, Mac kompüter olanda |
| Dillər | İngilis (əsas), Azərbaycan, Türk |
| Save | Lokal + Steam Cloud. Modlar buraxılışda yoxdur |
| Qiymət | Tamamilə pulsuz, heç bir ödəniş yoxdur |
| Buraxılış | itch.io demo → Steam səhifəsi → Next Fest → Early Access → 1.0 |
| Büdcə | $0. Yeganə xərc Steam Direct haqqıdır ($100), o da Steam mərhələsində |
| Dev kompüter | Yeni Windows kompüter. İş orada başlayır |

## Faktlar (araşdırma, 2026-12)
- **UE 5.9:** 2026-12-10-da çıxıb, UE5-in son böyük versiyasıdır. UE6 Early Access təxminən 2027-də gözlənilir.
- **Unreal MCP:** UE 5.9-da Epic-in rəsmi serveri var (Experimental), redaktorun içində `http://127.0.0.1:8000/mcp` ünvanında işləyir. Claude Code-a `.mcp.json` ilə qoşulur. Ehtiyat variant: `github.com/ChiR24/Unreal_mcp`.
- **Mac build:** yalnız Mac + Xcode ilə mümkündür.
- **Megascans:** 2026-11-dən yenidən daimi pulsuzdur (Fab Standard License, kommersiya istifadəsinə icazə var). Poly Haven və ambientCG: CC0. Fab hər 2 həftədən bir pulsuz asset paylayır.
- **GitHub LFS:** pulsuz limit cəmi 10 GB-dır, ona görə Azure DevOps seçildi.
- **Co-op:** Steam Sockets plugin + Online Subsystem Steam. Test üçün AppID 480 (Spacewar, pulsuz). UE 5.6–5.7-də listen-server xətaları barədə çoxlu forum şikayəti var. Ona görə co-op-u erkən prototipləşdiririk.

## Yol xəritəsi

**Faza 0: yeni kompüterdə qurulum**
1. Epic Games Launcher → UE 5.9.
2. Visual Studio 2022 və ya daha yeni, "Game development with C++" workload ilə.
3. Git, Git LFS və Claude Code.
4. Azure DevOps-da private repo yaradın, `.gitattributes`-də LFS qaydaları olsun (uasset, umap, şəkil, səs).
5. UE C++ layihəsi `Wildworks` (First Person şablonu) → Unreal MCP-ni Claude Code-a qoşun.

**Faza 1: əsas prototip (sadə formalarla)**
- Birinci şəxs personaj, toplama (balta, kirka), çanta, əl dəzgahında emal.
- Seed ilə yaranan meşə biomu (World Partition + PCG), save/load.

**Faza 2: co-op prototipi**
- Steam P2P host/join. Toplama, çanta və tikilən obyektlərin replikasiyası.

**Faza 3: avtomatlaşdırma**
- Pillə 1–2: robotlar.
- Pillə 3: maşınlar, konveyer, elektrik.
- Performans: minlərlə maşın üçün simulyasiya vizualdan ayrı işləyir, render instancing (ISM/HISM) ilə gedir.

**Faza 4: iqtisadiyyat**
- Bazar, satış, texnologiya ağacı (pillə 0–2).
- Rejimlər: Peace/Normal/Survival.

**Faza 5: itch.io demo**
- Meşə biomu, pillə 0–2, co-op, EN/AZ/TR dilləri, realistik qrafika.

**Faza 6: tam oyun**
- Qalan 3 biom, pillə 3–8, əkinçilik/heyvandarlıq/balıq/yemək, nəqliyyat, ev tikmə, final stansiyası.
- Steam səhifəsi → Next Fest → Early Access.

## Risklər
- **Iş həcmi:** realistik qrafika, co-op və nəhəng dünya tək adam üçün çox böyükdür. Hər fazanın sonunda oynanıla bilən versiya olmalıdır.
- **Co-op xətaları:** UE-nin Steam listen-server xətalarına görə Faza 2 erkən gəlir.
- **Performans:** böyük zavodlar + realistik qrafika. Faza 3-dən etibarən profilləşdirmə aparılır.

## Vəziyyət (2026-12-20)

İş bu Linux noutbukunda gedir. UE 5.9 `~/UnrealEngine/UE_5.9` qovluğundadır, layihə `Wildworks/` qovluğunda.

Hazırdır: Fəsil 0 (balta/külüng, resurs nöqtələri, dəzgah, bazar, mayak, tapşırıq zənciri, HUD, yaddaş), Poly Haven CC0 assetləri ilə relyefli meşə xəritəsi, hekayə (`Wildworks/STORY.md`). Qaydaların avtomatik sınağı keçir (`-wwselftest`).

Yoxlanmayıb: yeni xəritənin qrafik görünüşü və FPS (6 GB VRAM-da ikinci oyun pəncərəsi açıq olanda çökür).

Yenidən qurmaq ardıcıllığı:
1. `python3 Tools/fetch_polyhaven.py` — assetləri yükləyir.
2. `blender -b --python Art/blender/prep_assets.py` — modelləri və relyefi hazırlayır.
3. `UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=Tools/import_assets.py -unattended -nullrhi`
4. `Content/Maps/Forest.umap` faylını silib `Tools/build_level.py` skriptini eyni qayda ilə işə sal.
