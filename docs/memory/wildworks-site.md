---
name: wildworks-site
description: Where the Wildworks test build, bug reports and admin panel live on the user's server (playmint.tr/game)
metadata:
  type: reference
---

Wildworks is published at https://playmint.tr/game/ on the `pos` SSH host (set up 2026-12-20, at the user's request).

- Download: `/var/www/playmint-game/downloads/Wildworks-Linux.tar.gz` (page: `/var/www/playmint-game/index.html`)
- Bug reports: the game (F8) POSTs to `/game/api/report` → `playmint-game.service` (`/opt/playmint-game/reports.py`, port 3311) → `/var/lib/playmint-game/reports.jsonl`
- Admin panel: https://playmint.tr/game/admin, user `admin`, password in `/opt/playmint-game/admin-password.txt` on the server (never print it in chat)
- nginx: `/etc/nginx/snippets/playmint-game.conf`, included from `/etc/nginx/sites-available/playmint`
- Sources are in `Wildworks/Tools/site/`. To release a new version for both platforms: `Tools/release.sh <version>` (`ONLY=linux`/`ONLY=windows` for one; `FULL=1` also re-uploads the Linux tar.gz and Windows `Wildworks-Setup.exe`). Players auto-update on next start (`Tools/launcher/Wildworks.sh`, `Tools/launcher/launcher.c`).
- Windows is built on this Linux laptop under Wine: engine `~/UnrealEngine/UE_5.9_Win` (fetched with legendary, `~/UnrealEngine/egl/fetch_engine.py`), MSVC from msvc-wine in `~/UnrealEngine/msvc`, prefix `~/UnrealEngine/wineprefix`. UAT cannot detect targets under Wine, so build with UBT directly and run BuildCookRun without `-build`. Wine's own D3D12 cannot run the SM6 game, so the Windows build cannot be run here without vkd3d-proton.

Related: [[wildworks-project]]
