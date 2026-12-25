"""Brings Art/genesis/factory (Art/blender/factory.py) into the game: /Game/Genesis/Factory and the icons. Needs a renderer:
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/factory_import.py -unattended -RenderOffscreen -nosound
With -wwfield it brings only Field.glb, the newest pieces, to /Game/Genesis/Field
(blender -b -P Art/blender/factory.py -- Sorter DronePort Drone Blades Trap Meat Roast Berry Tank Booster Fusion Synth Seed Forester Grab Wood).
Run Tools/found_import.py after it: the scanned models have better pictures of four of these pieces.
Then run Tools/genesis_catalog.py the same way."""
import unreal as u
from pathlib import Path
src = Path(__file__).resolve().parents[1] / 'Art/genesis/factory'
field = '-wwfield' in u.SystemLibrary.get_command_line().lower()
lib, tools, eal = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary

def bring(f, where):
    t = u.AssetImportTask()
    t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])

bring(src / ('Field.glb' if field else 'Factory.glb'), '/Game/Genesis')
FIELD = ('Sorter', 'DronePort', 'Drone', 'Trap', 'Meat', 'Roast', 'Berry', 'Tank', 'Booster', 'Fusion', 'Synth', 'Seed', 'Forester', 'Wood')
for f in [src / f'Icon_{k}.png' for k in FIELD] if field else sorted(src.glob('Icon_*.png')):
    bring(f, '/Game/Genesis/UI')
    x = u.load_asset('/Game/Genesis/UI/' + f.stem)
    x.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI); x.set_editor_property('never_stream', True)
    eal.save_loaded_asset(x, False)

def material(path):
    m = u.load_asset(path)
    if not m:
        folder, name = path.rsplit('/', 1)
        m = tools.create_asset(name, folder, u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(m)
    return m

if field:
    sms, n = u.get_editor_subsystem(u.StaticMeshEditorSubsystem), 0
    for data in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_path('/Game/Genesis/Field', recursive=True):
        name = str(data.asset_name)
        if str(data.asset_class_path.asset_name) != 'StaticMesh' or not name.startswith('GX_'): continue
        mesh = data.get_asset(); n += 1
        s = sms.get_nanite_settings(mesh)
        if s.enabled: s.enabled = False; sms.set_nanite_settings(mesh, s, apply_changes=True)
        sms.remove_collisions(mesh)
        if name not in ('GX_Drone', 'GX_Blades'): mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(mesh, False)
        e = mesh.get_bounds().box_extent
        u.log_warning(f'WW field {name}: {e.x:.0f} x {e.y:.0f} x {e.z:.0f}, {mesh.get_num_sections(0)} parts')
    u.log_warning(f'WW field import done: {n} models')
    raise SystemExit

# A lamp on a machine: only light, of the colour the game gives it.
m = material('/Game/Genesis/M_Signal')
m.set_editor_property('used_with_nanite', True)   # a game build cannot add that by itself, and the lamp was drawn in the engine's grey
m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
c = lib.create_material_expression(m, u.MaterialExpressionVectorParameter, -600, 0)
c.set_editor_property('parameter_name', 'Color'); c.set_editor_property('default_value', u.LinearColor(1, .1, .03, 1))
k = lib.create_material_expression(m, u.MaterialExpressionConstant, -600, 250); k.set_editor_property('r', 6.)
x = lib.create_material_expression(m, u.MaterialExpressionMultiply, -300, 0)
assert lib.connect_material_expressions(c, '', x, 'A') and lib.connect_material_expressions(k, '', x, 'B')
assert lib.connect_material_property(x, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
lib.recompile_material(m); eal.save_loaded_asset(m, False)

# Belts, pipes and wires are bent along their way: that needs a material compiled for spline meshes, which the importer's are
# not (a packaged game would show the grey default instead). One of our own reads the same baked textures.
m = material('/Game/Genesis/Factory/M_Bent')
m.set_editor_property('used_with_spline_meshes', True)
def tex(name, kind, y, normal=False):
    t = lib.create_material_expression(m, u.MaterialExpressionTextureSampleParameter2D, -600, y)
    t.set_editor_property('parameter_name', name)
    t.set_editor_property('sampler_type', kind)
    t.set_editor_property('texture', u.load_asset('/Engine/EngineMaterials/DefaultNormal' if normal else '/Engine/EngineMaterials/DefaultDiffuse'))
    return t
color = tex('Color', u.MaterialSamplerType.SAMPLERTYPE_COLOR, 0)
bump = tex('Normal', u.MaterialSamplerType.SAMPLERTYPE_NORMAL, 300, True)
rough = lib.create_material_expression(m, u.MaterialExpressionScalarParameter, -600, 600); rough.set_editor_property('parameter_name', 'Rough'); rough.set_editor_property('default_value', .6)
metal = lib.create_material_expression(m, u.MaterialExpressionScalarParameter, -600, 700); metal.set_editor_property('parameter_name', 'Metal'); metal.set_editor_property('default_value', 0.)
P = u.MaterialProperty
for a, out, p in ((color, 'RGB', P.MP_BASE_COLOR), (bump, 'RGB', P.MP_NORMAL), (rough, '', P.MP_ROUGHNESS), (metal, '', P.MP_METALLIC)):
    assert lib.connect_material_property(a, out, p), p
lib.recompile_material(m); eal.save_loaded_asset(m, False)

found = {str(a.asset_name): a for a in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_path('/Game/Genesis/Factory', recursive=True)}
def texture(name, kind):   # the exporter may have renamed or merged a picture: the closest match
    hit = [a for n, a in found.items() if n.startswith(f'T_{name}_{kind}') and str(a.asset_class_path.asset_name) == 'Texture2D']
    return hit[0].get_asset() if hit else None

no_touch = {'Column', 'Plug', 'Rotor', 'Drill', 'Beam', 'BeltSeg', 'BeltLeg', 'LiftSeg', 'PipeSeg', 'PipeLeg', 'PipeRise', 'WireSeg'}
sms = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
n = 0
for name, data in sorted(found.items()):
    if str(data.asset_class_path.asset_name) != 'StaticMesh': continue
    mesh = data.get_asset(); short = name[3:]; n += 1
    s = sms.get_nanite_settings(mesh)
    if s.enabled: s.enabled = False; sms.set_nanite_settings(mesh, s, apply_changes=True)
    sms.remove_collisions(mesh)
    if short not in no_touch:
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if short in ('BeltSeg', 'PipeSeg', 'WireSeg'):
        for i, slot in enumerate(mesh.static_materials):
            where = f'/Game/Genesis/Factory/MI_{short}_{i}'
            if eal.does_asset_exist(where): eal.delete_asset(where)
            mi = tools.create_asset(f'MI_{short}_{i}', '/Game/Genesis/Factory', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
            lib.set_material_instance_parent(mi, m)
            for kind in ('Color', 'Normal'):
                t = texture(short, kind)
                if t: lib.set_material_instance_texture_parameter_value(mi, kind, t)
                else: u.log_warning(f'WW factory: no {kind} picture for {short}')
            bare = 'Metal' in str(slot.material_slot_name) or 'Metal' in slot.material_interface.get_name()
            lib.set_material_instance_scalar_parameter_value(mi, 'Metal', .8 if bare else 0.); lib.set_material_instance_scalar_parameter_value(mi, 'Rough', .42 if bare else .75)
            eal.save_loaded_asset(mi, False); mesh.set_material(i, mi)
    eal.save_loaded_asset(mesh, False)
    e = mesh.get_bounds().box_extent
    u.log_warning(f'WW factory {short}: {e.x:.0f} x {e.y:.0f} x {e.z:.0f}, {mesh.get_num_sections(0)} parts')
u.log_warning(f'WW factory import done: {n} models')
