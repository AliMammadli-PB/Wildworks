"""The lower trunk of the firs as it was scanned, SM_Fir_A_Trunk and so on beside SM_Fir_A: never drawn, only felt by the rays that measure a cut
(AWWResourceNode::MeasureCut). Rays meet the coarse stand-in that Nanite keeps of a tree, not the bark one sees; an old giant is the same scan six to
nine times as thick, and the wood of its stump stood out over the bark like a lid (276). Also tells how far the two are apart: "WWK SM_Fir_A at 45 cm:".
Run again only when the firs themselves were changed (import_assets.py, fir_bark.py).
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<full path>/Tools/trunk_twins.py -unattended -RenderOffscreen"""
import math, statistics
import unreal as u
G, Q, MT, ED = u.GeometryScript_AssetUtils, u.GeometryScript_MeshQueries, u.GeometryScript_Materials, u.GeometryScript_MeshEdits
eal, sms = u.EditorAssetLibrary, u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
ROOT, HIGH, SIDES = '/Game/Props/fir_tree_01/StaticMeshes', 350., 64   # cm: nobody cuts higher than that in the model's own size
say = lambda t: u.log_warning('WWK ' + t)

def read(mesh, kind):
    dm, lod = u.DynamicMesh(), u.GeometryScriptMeshReadLOD(); lod.set_editor_property('lod_type', kind)
    G.copy_mesh_from_static_mesh_v2(mesh, dm, u.GeometryScriptCopyMeshFromAssetOptions(), lod); return dm

def bark(mesh): return {i for i, s in enumerate(mesh.static_materials) if s.material_interface and any(w in s.material_interface.get_name().lower() for w in ('trunk', 'bark'))}

def sort(dm, slots):   # the triangles of the lower trunk, and the numbers of all the others
    stay, rest = [], []
    for t in range(Q.get_num_triangle_i_ds(dm)):
        mi = MT.get_triangle_material_id(dm, t); mi = mi[0] if isinstance(mi, tuple) else mi
        p = [x for x in Q.get_triangle_positions(dm, t) if isinstance(x, u.Vector)] if mi in slots else []
        if len(p) == 3 and min(v.z for v in p) < HIGH: stay.append([(v.x, v.y, v.z) for v in p])
        else: rest.append(t)
    return stay, rest

def outline(tris, z):   # the furthest wood from the middle at that height, all round: what a ray from outside would meet
    cut = []
    for p in tris:
        q = []
        for a, b in ((p[0], p[1]), (p[1], p[2]), (p[2], p[0])):
            if (a[2] < z) != (b[2] < z): f = (z - a[2]) / (b[2] - a[2]); q.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
        if len(q) == 2: cut.append(q)
    if len(cut) < 5: return None
    return cut

def round_it(cut, heart):
    out = [0.] * SIDES
    for i in range(SIDES):
        dx, dy = math.cos(2 * math.pi * i / SIDES), math.sin(2 * math.pi * i / SIDES)
        for (ax, ay), (bx, by) in cut:
            ax, ay, bx, by = ax - heart[0], ay - heart[1], bx - heart[0], by - heart[1]; sa, sb = dx * ay - dy * ax, dx * by - dy * bx
            if (sa < 0) == (sb < 0): continue
            f = sa / (sa - sb); r = dx * (ax + (bx - ax) * f) + dy * (ay + (by - ay) * f); out[i] = max(out[i], r)
    return out

made = 0
for k in 'ABC':
    at = f'{ROOT}/SM_Fir_{k}'; m = u.load_asset(at)
    if not m: say(f'SM_Fir_{k} is not there'); continue
    slots = bark(m); dm = read(m, u.GeometryScriptLODType.SOURCE_MODEL); true, rest = sort(dm, slots)
    try: felt, _ = sort(read(m, u.GeometryScriptLODType.RENDER_DATA), slots)
    except Exception as e: felt = []; say(f'SM_Fir_{k}: the stand-in could not be read, {e}')
    say(f'SM_Fir_{k}: {len(true)} triangles of the lower trunk as scanned, {len(felt)} in what rays meet, slots {sorted(slots)}')
    for z in (15, 30, 45, 60, 80, 120):
        a, b = outline(true, z), outline(felt, z)
        if not a or not b: say(f'SM_Fir_{k} at {z} cm: {"nothing" if not a else "nothing for the rays"}'); continue
        pts = [p for s in a for p in s]; heart = [(min(p[c] for p in pts) + max(p[c] for p in pts)) / 2 for c in (0, 1)]
        a, b = round_it(a, heart), round_it(b, heart); off = [y - x for x, y in zip(a, b) if x > 0 and y > 0]
        if off: say(f'SM_Fir_{k} at {z} cm: {statistics.median(a):.1f} cm in radius, the stand-in stands out by {statistics.fmean(off):+.2f} cm in the mean, {min(off):+.2f} to {max(off):+.2f}')
    if len(true) < 200: say(f'NOT DONE SM_Fir_{k}: too little trunk'); continue
    for t in rest: ED.delete_triangle_from_mesh(dm, t, True)
    to = at + '_Trunk'
    if eal.does_asset_exist(to): eal.delete_asset(to)
    new = eal.duplicate_asset(at, to); s = sms.get_nanite_settings(new); s.enabled = False; sms.set_nanite_settings(new, s, apply_changes=False)
    o = u.GeometryScriptCopyMeshToAssetOptions()
    for name, v in dict(enable_recompute_normals=False, enable_recompute_tangents=False, enable_remove_degenerates=True, replace_materials=False, apply_nanite_settings=False, emit_transaction=False).items(): o.set_editor_property(name, v)
    G.copy_mesh_to_static_mesh(dm, new, o, u.GeometryScriptMeshWriteLOD()); sms.remove_collisions(new)   # only its own triangles: no hull round them
    try: new.set_editor_property('support_ray_tracing', False)
    except Exception as e: say(f'ray tracing stays: {e}')
    b = new.get_bounds(); top = b.origin.z + b.box_extent.z; n = new.get_num_triangles(0); on = sms.get_nanite_settings(new).enabled
    if on or n < .9 * len(true) or top < 150: say(f'NOT DONE SM_Fir_{k}: {n} triangles, up to {top:.0f} cm, Nanite {on}'); eal.delete_asset(to); continue
    eal.save_loaded_asset(new, False); made += 1; say(f'SM_Fir_{k}_Trunk: {n} triangles, up to {top:.0f} cm')
say(f'done: {made} of 3')
