# Süni intellekt alətləri

Quraşdırma, hər kompüterdə bir dəfə (Windows və Linux):

```
node Tools/ai/setup.mjs
```

Lazım olanlar: Node 20+, git, Claude Code (`claude`), [Bun](https://bun.sh), [uv](https://docs.astral.sh/uv/), Blender (ən azı bir dəfə açılmış).
Çatışmayanı skript sonda yazır; quraşdırıb yenidən işə sal. Sonra Claude Code-u layihə qovluğunda yenidən aç və MCP serverlərini təsdiqlə.

| Alət | Harada | Necə işə düşür |
|---|---|---|
| Epic `unreal-engine-skills-for-claude-code` | `.claude/settings.json` (plagin) | `Tools\editor.bat` redaktoru MCP serveri ilə açır (port 8000) |
| `unreal-harness` skill-ləri | `.claude/settings.json` (plagin `unreal-skills`) | Skill-lər həmişə var |
| `unreal-harness` serveri | `Tools/ai/vendor/unreal-harness` | `cd Tools/ai/vendor/unreal-harness`, `bun run mcp` (port 8765) |
| `ue-mcp-playground` | `.claude/skills/{dev,dev-all,decompose}`, `Plugins/PlaygroundToolset` | `/dev #N`, `/dev-all`, `/decompose`; toolset redaktorla açılır |
| `playwright` | `Tools/ai` | `cd Tools/ai`, `npx playwright test` (`Tools/site/lab` səhifəsini yoxlayır) |
| `playwright-mcp` | `.mcp.json` | Claude Code ilə özü açılır |
| `blender-mcp` (yeni adı `mcp-for-blender`) | `.claude/settings.json` (plagin) + Blender addonu | Blender-də "MCP for Blender" addonu aktiv olmalıdır |

## Məhdudiyyətlər
- **BlueprintEngine quraşdırılmayıb.** GitHub reposunda yalnız README və LICENSE var, kod yoxdur; plagin Fab-da paylanır (yalnız Windows).
- **`unreal-harness`-in C++ redaktor plagini (`UnrealMCP`) layihəyə qoşulmayıb, çünki UE 5.9-da yığılmır.** Müəllif 5.7 üçün yazıb.
  Sınaq (2026-12-21, Linux, UE 5.9.0, commit 09a6bba): `RunUAT BuildPlugin` 15 xəta verdi; əsas səbəblər yerini dəyişmiş `StructUtils/`
  başlıqları və JSON açarlarının yeni tipidir. Windows-da sınanmayıb. Onsuz server açılır, amma redaktora əmr göndərə bilmir.
- `ue-mcp-playground`-un lisenziyası yoxdur, ona görə faylları repoya yazılmır, `setup.mjs` onları hər kompüterdə endirir.
- `/dev-all` PR-ları özü birləşdirir. Yalnız bunu istəyəndə işlət.
- Repo-dan gələn versiyalar `Tools/ai/setup.mjs` içində commit ilə sabitlənib. Claude Code plaginləri isə marketplace-dən gəlir.
