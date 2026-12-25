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
