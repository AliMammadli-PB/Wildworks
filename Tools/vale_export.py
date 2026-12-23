"""Reads the real ground of Fir Vale and its stream out of /Game/Maps/FirVale, for the island that is laid round it (Tools/island_make.py).
Changes nothing in the map. Writes Art/island/vale.xz: one line of json (grid, stream), then the heights as 16-bit numbers at the landscape's own scale.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/vale_export.py -unattended"""
import array, json, lzma
from pathlib import Path
import unreal as u

X0, Y0, SIDE = -45000, -39000, 1021   # the corner and how many metres each way: 510 m round the middle of the vale
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/FirVale')
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
every = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
others = [a for a in every if not isinstance(a, u.LandscapeProxy)]
stream = next(a for a in every if isinstance(a, u.WWStream))
heights, missing, last = array.array('H'), 0, 0.
for j in range(SIDE):
    for i in range(SIDE):
        x, y = X0 + i * 100, Y0 + j * 100
        r = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, 60000), u.Vector(x, y, -60000), u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, others, u.DrawDebugTrace.NONE, True)
        if r: last = r.to_tuple()[4].z
        else: missing += 1
        heights.append(max(0, min(65535, round(32768 + last * 1.28))))
head = dict(x0=X0, y0=Y0, side=SIDE, path=[[round(c, 1) for c in (v.x, v.y, v.z, v.w)] for v in stream.get_editor_property('path')],
            flow=[[round(c, 2) for c in (v.x, v.y, v.z)] for v in stream.get_editor_property('flow')], banks=[[round(v.x, 1), round(v.y, 1)] for v in stream.get_editor_property('banks')],
            actors=[[type(a).__name__, str(a.tags[0]) if len(a.tags) else '', str(a.tags[1]) if len(a.tags) > 1 else '', round(a.get_actor_location().x), round(a.get_actor_location().y), round(a.get_actor_location().z), round(a.get_actor_scale3d().x, 2)] for a in every if isinstance(a, (u.TargetPoint, u.PlayerStart))])
raw = heights.tobytes(); n = len(heights)
# neighbours are nearly alike: their differences, high bytes and low bytes apart, press to a third
d = array.array('H', ((heights[k] - (heights[k - 1] if k else 0)) & 65535 for k in range(n))).tobytes()
out = Path(__file__).resolve().parents[1] / 'Art/island/vale.xz'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(lzma.compress(json.dumps(head).encode() + b'\n' + d[0::2] + d[1::2], preset=6))
u.log_warning(f"WWV {n} heights, {missing} missing, {min(heights) / 1.28 - 25600:.0f} to {max(heights) / 1.28 - 25600:.0f} cm; the stream leaves at {head['path'][-1]}; {out.stat().st_size / 1e6:.1f} MB")
