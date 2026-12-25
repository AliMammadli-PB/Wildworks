"""Brings the animals with a coat of real hair (Art/genesis/animals, made by Art/blender/animals.py and beasts.py, the deer's gaits by gaits.py) into /Game/Genesis/Animals/<kind>:
<kind>, <kind>Idle, <kind>Run ... as WWAnimal.cpp asks for them, with lighter ones for further off.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/animals_import.py -unattended -RenderOffscreen -nosound"""
import sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from since import due
src, home = Path(__file__).resolve().parents[1] / 'Art/genesis/animals', '/Game/Genesis/Animals'
eal, reg = u.EditorAssetLibrary, u.AssetRegistryHelpers.get_asset_registry()
skel = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
CLIPS = ('Idle', 'Look', 'Eat', 'Run', 'Walk', 'Trot', 'Attack', 'Hurt', 'Howl', 'Die')
for f in filter(due, sorted(src.glob('*.glb'))):
    assert f.stat().st_size > 1e6, f'{f.name} is only a pointer: git lfs pull'
    kind = f.stem.lower(); where, raw = f'{home}/{kind}', f'{home}/{kind}/In'
    if eal.does_directory_exist(where): eal.delete_directory(where)
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), raw
    t.automated = t.replace_existing = t.save = True; u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    of = {'SkeletalMesh': [], 'AnimSequence': [], 'MaterialInstanceConstant': []}
    for a in reg.get_assets_by_path(raw, recursive=True): of.get(str(a.asset_class_path.asset_name), []).append(a.get_asset())
    assert len(of['SkeletalMesh']) == 1, f'{f.name}: {[m.get_name() for m in of["SkeletalMesh"]]}'
    mesh, got = of['SkeletalMesh'][0], []
    eal.rename_loaded_asset(mesh, f'{where}/{kind}')
    for a in of['AnimSequence']:
        clip = next((c for c in CLIPS if a.get_name().lower().endswith(c.lower())), None)
        if not clip: u.log_warning(f'WW animal {kind}: what is {a.get_name()}'); continue
        eal.rename_loaded_asset(a, f'{where}/{kind}{clip}'); eal.save_loaded_asset(a, False); got.append(f'{clip} {a.get_play_length():.2f}s')
    n = 1
    try: skel.regenerate_lod(mesh, 4, False, False); n = skel.get_lod_count(mesh)
    except Exception as e: u.log_warning(f'WW animal lods: {e}')
    eal.save_loaded_asset(mesh, False); b = mesh.get_bounds().box_extent
    u.log_warning(f'WW animal {kind}: {2*b.x:.0f} x {2*b.y:.0f} x {2*b.z:.0f}, {n} lods, {len(mesh.materials)} paints, clips {", ".join(sorted(got))}')
# The importer's coats stand on materials of the engine's own that may not be worn by a skeleton: the fawn and the rabbit came out in the engine's grey.
# They get copies of our own that may (as Tools/found_skins.py does for the models that stand still).
lib, base, ours = u.MaterialEditingLibrary, f'{home}/Base', {}
# The fur is many small leaves with a picture of hairs on them. The importer's master leaves the opacity mask empty and would paint the gaps between the hairs too.
P, CLIP = u.MaterialProperty, .42
def fur():
    at, white = f'{base}/M_Fur', u.load_asset('/Engine/EngineResources/WhiteSquareTexture')
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = u.AssetToolsHelpers.get_asset_tools().create_asset('M_Fur', base, u.Material, u.MaterialFactoryNew())
    for k, v in dict(blend_mode=u.BlendMode.BLEND_MASKED, opacity_mask_clip_value=CLIP, two_sided=False, used_with_skeletal_mesh=True).items(): m.set_editor_property(k, v)
    def new(kind, y, **kw):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), -600, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    pic = new('TextureSampleParameter2D', 0, parameter_name='BaseColorTexture', texture=white, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    for e, out, to in ((pic, 'RGB', P.MP_BASE_COLOR), (pic, 'A', P.MP_OPACITY_MASK), (new('Constant', 300, r=.72), '', P.MP_ROUGHNESS), (new('Constant', 400, r=.22), '', P.MP_SPECULAR)): assert lib.connect_material_property(e, out, to), str(to)
    for e in lib.recompile_material(m) or (): u.log_error(f'WW animal fur: {e}')
    eal.save_loaded_asset(m, False); return m
FUR, furred = fur(), []
for d in reg.get_assets_by_path(home, recursive=True):
    if str(d.asset_class_path.asset_name) != 'MaterialInstanceConstant' or not str(d.asset_name).lower().endswith('fur') or str(d.package_name).startswith(base): continue
    mi = d.get_asset(); pic = lib.get_material_instance_texture_parameter_value(mi, 'BaseColorTexture'); assert pic and pic.get_name().lower().endswith('fur'), f'{d.asset_name}: {pic}'
    if not (pic.get_editor_property('do_scale_mips_for_alpha_coverage') and abs(pic.get_editor_property('alpha_coverage_thresholds').w - CLIP) < .001) or pic.get_editor_property('virtual_texture_streaming'):
        for k, v in dict(virtual_texture_streaming=False, do_scale_mips_for_alpha_coverage=True, alpha_coverage_thresholds=u.Vector4(0, 0, 0, CLIP)).items(): pic.set_editor_property(k, v)   # far off as many hairs as near by
        eal.save_loaded_asset(pic, False)
    lib.set_material_instance_parent(mi, FUR); lib.clear_all_material_instance_parameters(mi); o = mi.get_editor_property('base_property_overrides')
    for k in ('override_blend_mode', 'override_opacity_mask_clip_value', 'override_shading_model', 'override_two_sided'): o.set_editor_property(k, False)
    mi.set_editor_property('base_property_overrides', o); lib.set_material_instance_texture_parameter_value(mi, 'BaseColorTexture', pic); lib.update_material_instance(mi); eal.save_loaded_asset(mi, False)
    assert lib.get_material_instance_texture_parameter_value(mi, 'BaseColorTexture') == pic, d.asset_name
    furred.append(str(d.asset_name))
assert lib.get_material_property_input_node(FUR, P.MP_OPACITY_MASK), 'the fur has no mask'
u.log_warning(f'WW animal fur: {len(furred)} of {len(list(src.glob("*.glb")))} {sorted(furred)}')
def worn(m):
    path = m.get_path_name().split('.')[0]
    if path in ours: return ours[path]
    c = m
    if not path.startswith('/Game/'):
        to = f'{base}/{path.strip("/").replace("/", "_")}'; c = u.load_asset(to) if eal.does_asset_exist(to) else eal.duplicate_asset(path, to); assert c, path
    ours[path] = c
    if isinstance(c, u.MaterialInstanceConstant): lib.set_material_instance_parent(c, worn(c.get_editor_property('parent'))); lib.update_material_instance(c)
    else: c.set_editor_property('used_with_skeletal_mesh', True); lib.recompile_material(c)
    eal.save_loaded_asset(c, False); return c
for d in reg.get_assets_by_path(home, recursive=True):
    if str(d.asset_class_path.asset_name) in ('Material', 'MaterialInstanceConstant') and not str(d.package_name).startswith(base): worn(d.get_asset())
u.log_warning(f'WW animal coats: {len(ours)} looked through, own copies {[k for k in ours if not k.startswith("/Game/")]}')
u.log_warning('WW animals import done')
