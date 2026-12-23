"""Brings Art/genesis/found (Art/blender/found.py: models put together from CC0 scans) into the game: /Game/Genesis/Found/GX_<Name>
and their icons. UGenesisSession::Model takes these before any other model of the same name.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/found_import.py -unattended -RenderOffscreen -nosound"""
import unreal as u
from pathlib import Path
SRC, DEST = Path(__file__).resolve().parents[1] / 'Art/genesis/found', '/Game/Genesis/Found'
SKIP = ('Hammer', 'Roots1', 'Roots2', 'Roots3')   # the hammer has another grip; the firs have roots of their own bark (Tools/roots_import.py)
SOFT = ('Branch', 'Leaf', 'Fiber', 'Rope', 'Berry', 'Meat', 'Roast')   # carried or picked up: nothing to walk into
tools, eal, lib = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sms, reg = u.get_editor_subsystem(u.StaticMeshEditorSubsystem), u.AssetRegistryHelpers.get_asset_registry()

def bring(f, where):
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])

n = 0
for f in sorted(SRC.glob('GX_*.glb')):
    name = f.stem[3:]
    if name in SKIP: continue
    assert f.stat().st_size > 1000, f'{f.name} is only a pointer: git lfs pull'
    bring(f, DEST)
    mesh = u.load_asset(f'{DEST}/{f.stem}/StaticMeshes/{f.stem}')
    assert mesh, f'{f.stem} did not come in as {DEST}/{f.stem}/StaticMeshes/{f.stem}'
    tris = mesh.get_num_triangles(0); leafy = name in ('Leaf', 'Berry')
    for slot in mesh.static_materials:
        m = slot.material_interface
        if leafy and isinstance(m, u.MaterialInstanceConstant):   # leaves are seen from both sides, and cut out of their picture
            o = m.get_editor_property('base_property_overrides')
            for k, v in dict(override_two_sided=True, two_sided=True, override_blend_mode=True, blend_mode=u.BlendMode.BLEND_MASKED).items(): o.set_editor_property(k, v)
            m.set_editor_property('base_property_overrides', o); lib.update_material_instance(m); eal.save_loaded_asset(m, False)
    s = sms.get_nanite_settings(mesh)
    if s.enabled: s.enabled = False; sms.set_nanite_settings(mesh, s, apply_changes=True)
    if tris > 6000:   # a rim of ten outcrops and a row of kilns: lighter ones from further off
        o = u.StaticMeshReductionOptions(); o.auto_compute_lod_screen_size = False
        o.reduction_settings = [u.StaticMeshReductionSettings(percent_triangles=p, screen_size=z) for p, z in ((1., 1.), (.4, .25), (.12, .08))]
        sms.set_lods(mesh, o)
    sms.remove_collisions(mesh)
    if name not in SOFT: mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(mesh, False); n += 1
    e, c = mesh.get_bounds().box_extent, mesh.get_bounds().origin
    u.log_warning(f'WW found {name}: {2 * e.x:.0f} x {2 * e.y:.0f} x {2 * e.z:.0f} cm, foot at {c.z - e.z:.0f}, {tris} triangles, {mesh.get_num_lods()} lods, {mesh.get_num_sections(0)} parts')
for f in sorted(SRC.glob('Icon_*.png')):
    if f.stem[5:] in SKIP: continue
    bring(f, '/Game/Genesis/UI')
    x = u.load_asset('/Game/Genesis/UI/' + f.stem)
    x.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI); x.set_editor_property('never_stream', True)
    eal.save_loaded_asset(x, False)
u.log_warning(f'WW found import done: {n} models')
