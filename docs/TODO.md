# To do (as of 2026-12-20 night)

## For the owner to decide or do
- Licence decisions in `docs/ASSET_LICENSES.md` (Electric Dreams as the shipped map; source of `Art/user/hands`; factory models).
- Type in Claude Code: `/plugin marketplace add anthropics/claude-plugins-official`, then
  `/plugin install unreal-engine-skills-for-claude-code@claude-plugins-official`.
- Run `Tools\editor.bat`, open a new Claude Code session in the project and approve the `unreal` MCP server.
- Play (`Tools\wild.bat`) and judge: hand motion, sprint speed, 3x mouse speed, mouse capture, Shift+C, night, rain, DLSS and frame generation, loading screens.
- Say which place shows the "Unreal Engine icon" (a screenshot helps).

## Next for development
- Real arms: candidates with licences that allow this work, not downloaded yet:
  - Quaternius Universal Animation Library 1 and 2: CC0, 120+ body animations on a humanoid rig, retarget to Manny.
  - OpenGameArt "fps arms (rigged only)": CC0, bare rigged arms, about 4,000 vertices, no gloves, no animation.
  - No free CC0 gloved first-person arms were found; gloves would be modelled over the CC0 arms.
- With skeletal arms: Animation Blueprint (idle, walk, sprint, jump, land), finger poses per tool, left-hand IK on two-handed tools.
- Fix the `GX_Grip` texture patch; neutral black leather instead of tinted red.
- Test cases for jump, land, crouch, slide, pick-up, chop, hammer, build.
- Converted map trees and stones are not saved; HUD clock and sky clock differ.
- Windows package and new Setup upload: only when asked. Nothing is committed (backup: `..\Wildworks-backup-2026-12-20`, git ref `refs/backup/2026-12-20`).
