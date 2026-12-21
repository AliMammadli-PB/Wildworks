# First-person hands: test report (2026-12-20, night)

Run with `powershell -ExecutionPolicy Bypass -File Tools\anim_test.ps1` on `/Game/Maps/AnimQA` (engine cubes, two
Poly Haven firs; no third-party map content). 1920x1080, windowless, RTX 5080. One screenshot per case in `Saved\AnimQA\`.

| Case | Ran | fps | Screenshot looked at | Result |
|---|---|---|---|---|
| idle (empty hands) | yes | 234 | yes | both gloved hands in view, open, relaxed |
| walk | yes | 251 | no | not looked at |
| sprint (empty) | yes | 258 | yes | first run: hands dropped out of view; fixed (smaller drop, hands pump in turn); rerun shows the leading hand in view |
| axe held | yes | 245 | yes | axe gripped, off hand open; see problem 1 |
| axe, sprinting | yes | 256 | yes | axe carried lower, stays in view |
| pick held | yes | 246 | no | not looked at |
| craft window | yes | 232 | no | not looked at |

Every run logs the same 3 engine checks, from the Electric Dreams sample's sound subsystem (`EDSMixManagerSubsystem`), not from game code.

## What changed in the hands tonight (`GenesisPose.cpp`)
- Gloves and cuffs tinted dark (were red leather).
- Turning the view now rotates the hands into the turn; the off hand follows later than the leading hand.
- The two hands bob and breathe out of phase.
- Sprint posture: arms tuck in and pump alternately; the tool wrist tips forward.
- Motion is eased with frame-rate independent interpolation.

## Not done / not checked
- A single still cannot show motion: sway, bob timing, jump and landing were **not judged in motion**. Play it to judge.
- No jump, land, crouch, slide, pick-up, chop-swing, hammer or build case in the script yet.
- No skeletal arms, Animation Blueprint, Control Rig or IK: the hands are still two posed static meshes (open and grip)
  with forearm cylinders. Fingers do not move.
- The look of the new hand motion on the Electric Dreams map was not checked (its screenshots are not given to the AI).

## Problems seen
1. Grip hand: the fist shows a flat striped patch on the thumb side (stretched texture on `GX_Grip`). Needs a model fix.
2. In sun the gloves read dark brown, not black (dark tint over red leather).
3. Night on the forest map: exposure value changed from 3 (pitch black in a test shot) to 1.5; the new value was not looked at.
