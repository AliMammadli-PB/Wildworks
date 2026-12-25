"""Makes the heavy models of build 9 light without a visible loss. Run last, after animals_import, found_import, found_skins and leaf_skins; what is done already is left alone.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/lighter.py -unattended -RenderOffscreen -nosound
Animals: a wolf is 210 000 triangles, 174 000 of them hair, and the engine's own merging tears the leaves of the coat. Behind the first body stand the three of
Tools/animal_lods.py. Rays (Lumen's light and reflections) meet the skin alone: a moving coat had to be sorted anew for them in every frame.
Models that stand still, heavy, without glass, and still plain: Nanite. What one walks into and what rays meet stays the whole mesh, as before."""
import hashlib, json, re, struct
import unreal as u
from pathlib import Path
SRC, HOME, FOUND = Path(__file__).resolve().parents[1] / 'Art/genesis/animals', '/Game/Genesis/Animals', '/Game/Genesis/Found'
eal, reg, tools = u.EditorAssetLibrary, u.AssetRegistryHelpers.get_asset_registry(), u.AssetToolsHelpers.get_asset_tools()
skel, sms, lib = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem), u.get_editor_subsystem(u.StaticMeshEditorSubsystem), u.MaterialEditingLibrary
FROM = {1: .40, 2: .13, 3: .05}   # the body's height on the screen (1 is the whole height) under which each takes over. Compared in Blender at .44, .14 and .053, on a 4K screen
say, TAG = lambda s: u.log_warning(f'WW lighter: {s}'), 'WWFar'

def head(f):
    b = f.read_bytes(); return json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
def slots(mesh): return [str(m.get_editor_property('material_slot_name')) for m in mesh.get_editor_property('materials')]
def right(mesh, k, points, names):   # is body k the one we made: about as many points, every part on its own paint, no paint added
    if skel.get_lod_count(mesh) <= k or slots(mesh) != names: return False
    n, parts = skel.get_num_verts(mesh, k), [skel.get_lod_material_slot(mesh, k, s) for s in range(skel.get_num_sections(mesh, k))]
    return .7 * points < n < 1.5 * points and sorted(set(parts)) == list(range(len(names)))
def tell(mesh, k, change):   # the properties of a body, as the engine writes them: {name: {member: text}}, or {name: text} where it has no members
    has, new = {str(a): str(b) for a, b in skel.get_lod_properties(mesh, k).items()}, {}
    for name, want in change.items():
        text = has[name]
        for member, v in (want.items() if isinstance(want, dict) else ()):
            text, n = re.subn(rf'\b{member}=[^,()]*', f'{member}={v}', text)
            if not n: text = f'({member}={v})' if '(' not in text else text[:-1] + ('' if text[:-1].endswith('(') else ',') + f'{member}={v})'
        new[name] = text if isinstance(want, dict) else want
    skel.set_lod_properties(mesh, k, new)
def plain(mesh, k): tell(mesh, k, {'ReductionSettings': {'NumOfTrianglesPercentage': '1.000000', 'NumOfVertPercentage': '1.000000', 'BaseLOD': k}})   # nothing is taken off a body that is light already
def starts(mesh): return [round(float(b.get_editor_property('screen_size')), 3) for b in skel.list_lo_ds(mesh)]
def by_import(mesh, k, f, where):
    if skel.get_lod_count(mesh) > k: skel.remove_lods(mesh, list(range(k, skel.get_lod_count(mesh))))
    skel.import_lod(mesh, k, str(f))
def by_copy(mesh, k, f, where):   # brought in as an animal of its own, and its body handed over
    raw = f'{where}/Far'
    if eal.does_directory_exist(raw): eal.delete_directory(raw)
    if skel.get_lod_count(mesh) <= k: skel.regenerate_lod(mesh, k + 1, False, False)
    was = skel.get_num_verts(mesh, k); plain(mesh, k); t = u.AssetImportTask(); t.filename, t.destination_path = str(f), raw; t.automated = t.replace_existing = True; t.save = False; tools.import_asset_tasks([t])
    far = next(a.get_asset() for a in reg.get_assets_by_path(raw, recursive=True) if str(a.asset_class_path.asset_name) == 'SkeletalMesh')
    assert slots(far) == slots(mesh), f'{slots(far)} are not {slots(mesh)}'
    ask, into, how, dm = u.GeometryScriptMeshReadLOD(), u.GeometryScriptMeshWriteLOD(), u.GeometryScriptCopyMeshToAssetOptions(), u.DynamicMesh()
    ask.set_editor_property('lod_type', u.GeometryScriptLODType.SOURCE_MODEL); into.set_editor_property('lod_index', k)
    for key, v in dict(enable_recompute_normals=False, enable_recompute_tangents=True, replace_materials=False).items(): how.set_editor_property(key, v)
    u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(far, dm, u.GeometryScriptCopyMeshFromAssetOptions(), ask); u.GeometryScript_AssetUtils.copy_mesh_to_skeletal_mesh(dm, mesh, how, into)
    del far; assert skel.get_num_verts(mesh, k) != was, 'nothing was handed over'

def animal(f):
    kind = f.stem.lower(); where = f'{HOME}/{kind}'; at = f'{where}/{kind}'
    if not eal.does_asset_exist(at): say(f'{kind} is not there, animals_import first'); return False
    mesh, made = u.load_asset(at), hashlib.sha256(f.read_bytes()).hexdigest(); names, first = slots(mesh), skel.get_num_verts(mesh, 0); far = {k: f.parent / 'lod' / f'{f.stem}_{k}.glb' for k in FROM}
    assert all(x.is_file() and x.stat().st_size > 1e5 for x in far.values()), f'{f.stem}: its light bodies are missing or only pointers: git lfs pull'
    heads = {k: head(x) for k, x in far.items()}; mark = made + ' ' + ' '.join(hashlib.sha256(x.read_bytes()).hexdigest()[:8] for x in far.values())
    if eal.get_metadata_tag(mesh, TAG) == mark: say(f'{kind} is done already'); return True
    ways = []
    if any(h['asset']['extras']['source'] != made for h in heads.values()): say(f'NOT DONE {kind}: the animal has changed since; python Tools/animal_lods.py {f.stem}'); ok = False
    else:
        for way in (by_import, by_copy):
            for k in FROM:
                j = heads[k]; points = sum(j['accessors'][p['attributes']['POSITION']]['count'] for p in j['meshes'][0]['primitives'])
                try: way(mesh, k, far[k], where); fine = right(mesh, k, points, names)
                except Exception as e: say(f'{kind} {k} {way.__name__}: {e}'); fine = False
                if not fine: say(f'{kind} {k} {way.__name__}: {skel.get_num_verts(mesh, k) if skel.get_lod_count(mesh) > k else 0} points, {points} wanted, paints {slots(mesh)}'); break
            ok = fine
            if ok: ways.append(way.__name__); break
        if not ok:   # as animals_import leaves it
            while len(mesh.get_editor_property('materials')) > len(names): m = list(mesh.get_editor_property('materials')); m.pop(); mesh.set_editor_property('materials', m)
            if skel.get_lod_count(mesh) > 1: skel.remove_lods(mesh, list(range(1, skel.get_lod_count(mesh))))
            skel.regenerate_lod(mesh, 4, False, False); say(f'NOT DONE {kind}: neither way worked, it keeps the bodies of the engine')
    if eal.does_directory_exist(f'{where}/Far'): eal.delete_directory(f'{where}/Far')
    assert skel.get_num_verts(mesh, 0) == first and slots(mesh) == names, f'{kind}: the first body is not what it was'
    if ok:
        for k, z in FROM.items(): tell(mesh, k, {'ScreenSize': {'Default': f'{z:.6f}'}, 'LODHysteresis': '0.010000'})
        assert starts(mesh)[1:] == [FROM[k] for k in sorted(FROM)], f'{kind}: the bodies begin at {starts(mesh)}, not at {FROM}: {dict(skel.get_lod_properties(mesh, 1))}'
    hair = next(i for i, n in enumerate(names) if n.lower().endswith('fur'))
    for k in range(skel.get_lod_count(mesh)):
        for s in range(skel.get_num_sections(mesh, k)):
            if skel.get_lod_material_slot(mesh, k, s) != hair: continue
            skel.set_section_visible_in_ray_tracing(mesh, k, s, False)
            if ok and k == 3: skel.set_section_cast_shadow(mesh, k, s, False)   # a few centimetres of hair in the shadow of an animal thirty metres away
    if ok: mesh.set_editor_property('ray_tracing_min_lod', 1); eal.set_metadata_tag(mesh, TAG, mark)
    eal.save_loaded_asset(mesh, False)
    say(f'{kind}: points {[skel.get_num_verts(mesh, k) for k in range(skel.get_lod_count(mesh))]}, from {starts(mesh)} {ways}'); return ok

# Six thousand triangles and more, no glass, not carried in the hand, no nets or ropes (thin threads are where Nanite could show).
SOLID = ('GreenhouseCrop1', 'GreenhouseCrop2', 'GreenhouseCrop3', 'SaltRackFull', 'RigTower', 'TruckStop', 'IceShed', 'LakeWinch', 'CableTower', 'Kiln', 'TruckOre', 'TruckOreFull', 'TruckWheel',
    'OutcropClay', 'OutcropSand', 'OutcropStone', 'OutcropCoal', 'OutcropCopperOre', 'OutcropIronOre', 'OutcropTitanium', 'OutcropQuartz', 'OutcropSalt', 'OutcropSulfur', 'Flotsam1', 'Flotsam2', 'Flotsam3', 'Buoy')
def solid(name):
    at = f'{FOUND}/GX_{name}/StaticMeshes/GX_{name}'
    if not eal.does_asset_exist(at): say(f'{name} is not there'); return False
    mesh = u.load_asset(at); s = sms.get_nanite_settings(mesh)
    size = lambda: (lambda e: (e.x, e.y, e.z))(mesh.get_bounds().box_extent)
    if s.enabled: say(f'{name} is on Nanite already, {mesh.get_num_triangles(0)} triangles, half its box {[round(v, 1) for v in size()]}'); return True
    for slot in mesh.static_materials:   # one that may not be worn by Nanite would come out in the engine's grey
        m = slot.material_interface; b = m.get_base_material() if m else None
        if not b or m.get_blend_mode() not in (u.BlendMode.BLEND_OPAQUE, u.BlendMode.BLEND_MASKED) or not b.get_editor_property('used_with_nanite'): say(f'NOT DONE {name}: {m.get_name() if m else "no paint"} is not for Nanite (found_skins first?)'); return False
    was, box = mesh.get_num_triangles(0), size(); o = u.StaticMeshReductionOptions(); o.auto_compute_lod_screen_size = False; o.reduction_settings = [u.StaticMeshReductionSettings(percent_triangles=1., screen_size=1.)]; sms.set_lods(mesh, o)
    s.enabled = True; s.fallback_target = u.NaniteFallbackTarget.PERCENT_TRIANGLES; s.fallback_percent_triangles = 1.
    if name.startswith('GreenhouseCrop'): s.shape_preservation = u.NaniteShapePreservation.PRESERVE_AREA   # leaves stay full far away
    for way in (lambda: sms.set_nanite_settings(mesh, s, apply_changes=True), lambda: mesh.set_editor_property('nanite_settings', s)):   # the second way if the first did not hold
        way(); on = sms.get_nanite_settings(mesh).enabled
        if on: break
        say(f'{name}: Nanite did not stay on')
    now, b = mesh.get_num_triangles(0), size(); grew = sum(abs(x - y) for x, y in zip(b, box))
    if not on or now <= .97 * was: say(f'NOT DONE {name}: {was} triangles became {now}, Nanite {on}, not saved'); return False
    if grew >= 1: say(f'LOOK {name}: half its box was {[round(v, 1) for v in box]}, now {[round(v, 1) for v in b]}; run again, a freshly loaded model says its true size')   # the triangles are all there; the engine works the box out anew whenever it loads the model
    eal.save_loaded_asset(mesh, False); say(f'{name}: Nanite, {was} triangles, what one walks into {now}, the box moved by {grew:.2f} cm'); return True

beasts = [f for f in sorted(SRC.glob('*.glb'))]; a, b = sum(animal(f) for f in beasts), sum(solid(n) for n in SOLID)
say(f'done: {a} of {len(beasts)} animals, {b} of {len(SOLID)} models')
