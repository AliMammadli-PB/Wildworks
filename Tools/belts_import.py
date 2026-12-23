"""Brings the belts (Art/genesis/belts, made by Art/blender/belts.py) into /Game/Genesis/Belts, with their two materials: the frame, and the rubber that runs.
UGenesisSession::Model takes them before the ones of /Game/Genesis/Machines. Needs a renderer:
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/belts_import.py -unattended -RenderOffscreen -nosound
The rubber moves by custom primitive data 0: pictures (metres of the model) a second; 0 stands still. GenesisBelt.cpp sets it."""
import unreal as u
from pathlib import Path
src, home = Path(__file__).resolve().parents[1] / 'Art/genesis/belts', '/Game/Genesis/Belts'
lib, tools, eal, P = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialProperty
assert (src / 'Belts.glb').stat().st_size > 1e6, 'Belts.glb is only a pointer: git lfs pull'
def bring(f, where):
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True; tools.import_asset_tasks([t])
bring(src / 'Belts.glb', '/Game/Genesis')
pic = {}
for f in sorted(src.glob('*.jpg')):
    bring(f, f'{home}/Pictures'); x = pic[f.stem] = u.load_asset(f'{home}/Pictures/{f.stem}'); kind = f.stem.rsplit('_', 1)[1]
    x.set_editor_property('srgb', kind == 'Color'); x.set_editor_property('compression_settings', {'Normal': u.TextureCompressionSettings.TC_NORMALMAP, 'ORM': u.TextureCompressionSettings.TC_MASKS}.get(kind, u.TextureCompressionSettings.TC_DEFAULT))
    if kind == 'Normal': x.set_editor_property('flip_green_channel', True)   # Blender bakes them for OpenGL
    eal.save_loaded_asset(x, False)
KIND = {'Color': u.MaterialSamplerType.SAMPLERTYPE_COLOR, 'Normal': u.MaterialSamplerType.SAMPLERTYPE_NORMAL, 'ORM': u.MaterialSamplerType.SAMPLERTYPE_MASKS, 'Mask': u.MaterialSamplerType.SAMPLERTYPE_MASKS}
def material(sheet, runs=False):
    at = f'{home}/M_{sheet}'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset(f'M_{sheet}', home, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('used_with_spline_meshes', True); m.set_editor_property('used_with_instanced_static_meshes', True)
    def new(kind, x, y, **kw):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    def wire(a, out, b, into): assert lib.connect_material_expressions(a, out, b, into), f'{a.get_name()} to {into}'
    def pin(a, out, p): assert lib.connect_material_property(a, out, p), p
    tex = {k: new('TextureSample', -700, i * 260, texture=pic[f'{sheet}_{k}'], sampler_type=KIND[k]) for i, k in enumerate(('Color', 'Normal', 'ORM'))}
    if runs:   # V falls along the way once the file is in here, so to move on is to add
        uv, t, pace, way, both, add = new('TextureCoordinate', -1500, 0), new('Time', -1700, 200), new('ScalarParameter', -1700, 300, parameter_name='Pace', default_value=0., use_custom_primitive_data=True, primitive_data_index=0), new('Multiply', -1500, 200), new('AppendVector', -1200, 200), new('Add', -1000, 100)
        zero, turn = new('Constant', -1400, 320, r=0.), new('Frac', -1350, 200)
        wire(t, '', way, 'A'); wire(pace, '', way, 'B'); wire(way, '', turn, ''); wire(zero, '', both, 'A'); wire(turn, '', both, 'B'); wire(uv, '', add, 'A'); wire(both, '', add, 'B'); [wire(add, '', e, 'UVs') for e in tex.values()]
    # The same metre of steel again and again shows; large clouds of dirt that lie in the world, not on the piece, hide it.
    where, flat, size, cloud = new('WorldPosition', -1500, 900), new('ComponentMask', -1300, 900, r=True, g=True, b=False, a=False), new('Multiply', -1100, 900, const_b=1 / 430), new('TextureSample', -900, 900, texture=pic['BeltGrime_Mask'], sampler_type=KIND['Mask'])
    wire(where, '', flat, ''); wire(flat, '', size, 'A'); wire(size, '', cloud, 'UVs')
    tone, c = new('LinearInterpolate', -500, 800, const_a=.62, const_b=1.12), new('Multiply', -300, 0); wire(cloud, 'R', tone, 'Alpha'); wire(tex['Color'], 'RGB', c, 'A'); wire(tone, '', c, 'B'); pin(c, '', P.MP_BASE_COLOR)
    dull, r = new('LinearInterpolate', -500, 1000, const_a=1.18, const_b=.95), new('Multiply', -300, 500); wire(cloud, 'R', dull, 'Alpha'); wire(tex['ORM'], 'G', r, 'A'); wire(dull, '', r, 'B'); pin(r, '', P.MP_ROUGHNESS)
    pin(tex['Normal'], 'RGB', P.MP_NORMAL); pin(tex['ORM'], 'B', P.MP_METALLIC); pin(tex['ORM'], 'R', P.MP_AMBIENT_OCCLUSION); lib.recompile_material(m); eal.save_loaded_asset(m, False); return m
wears = {'BeltFrame': material('BeltFrame'), 'BeltKit': material('BeltKit'), 'BeltRubber': material('BeltRubber', True)}
sms, n = u.get_editor_subsystem(u.StaticMeshEditorSubsystem), 0
for a in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(home, recursive=True):
    if str(a.asset_class_path.asset_name) != 'StaticMesh': continue
    mesh = a.get_asset(); short = mesh.get_name()[3:]; n += 1; s = sms.get_nanite_settings(mesh)
    if s.enabled: s.enabled = False; sms.set_nanite_settings(mesh, s, apply_changes=True)   # hundreds of bent pieces: plain ones that grow simpler with distance
    sms.remove_collisions(mesh); o = u.StaticMeshReductionOptions(); o.auto_compute_lod_screen_size = False
    o.reduction_settings = [u.StaticMeshReductionSettings(percent_triangles=p, screen_size=z) for p, z in ((1., 1.), (.45, .24), (.16, .10), (.06, .035))]; sms.set_lods(mesh, o)
    for i, slot in enumerate(mesh.static_materials):
        name = f'{slot.material_slot_name} {slot.material_interface.get_name() if slot.material_interface else ""}'; fit = next((k for k in wears if k in name), None); assert fit, f'{short}: nothing for {name}'; mesh.set_material(i, wears[fit])
    eal.save_loaded_asset(mesh, False); e = mesh.get_bounds().box_extent
    u.log_warning(f'WW belt {short}: {e.x:.0f} x {e.y:.0f} x {e.z:.0f}, {[mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]} triangles, {mesh.get_num_sections(0)} paints')
u.log_warning(f'WW belts import done: {n} models'); assert n == 5
