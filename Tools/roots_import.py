"""Brings Art/genesis/roots/Roots.glb (Art/blender/roots.py) to /Game/Props/fir_roots/Roots_0..2, in the firs' own bark, and gives the
fallen trunks and root clusters of the props a body: they were walked through.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/roots_import.py -unattended -AllowCommandletRendering"""
import unreal as u
from pathlib import Path
eal, tools = u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
sms = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
reg = u.AssetRegistryHelpers.get_asset_registry()
ROOT = '/Game/Props/fir_roots'
bark = u.load_asset('/Game/Props/fir_tree_01/Materials/fir_tree_01_trunk_a')
assert bark
t = u.AssetImportTask()
t.filename = str(Path(__file__).resolve().parents[1] / 'Art/genesis/roots/Roots.glb'); t.destination_path = ROOT
t.automated = t.replace_existing = t.save = True
tools.import_asset_tasks([t])
def those(path): return [d.get_asset() for d in reg.get_assets_by_path(path, recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']
for m in those(ROOT):   # the importer puts them in folders of its own: the game asks for /Game/Props/fir_roots/Roots_N
    want = f'{ROOT}/{m.get_name()}'
    if m.get_path_name().split('.')[0] == want: continue
    if not eal.does_asset_exist(want): eal.rename_asset(m.get_path_name(), want); continue
    # there from an earlier time: the new shape goes into it, a rename would be refused and the old one stay
    dm, lod = u.DynamicMesh(), u.GeometryScriptMeshReadLOD(); lod.set_editor_property('lod_type', u.GeometryScriptLODType.SOURCE_MODEL)
    u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(m, dm, u.GeometryScriptCopyMeshFromAssetOptions(), lod)
    o = u.GeometryScriptCopyMeshToAssetOptions(); o.set_editor_property('enable_recompute_normals', False); o.set_editor_property('emit_transaction', False)
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, u.load_asset(want), o, u.GeometryScriptMeshWriteLOD()); old = str(m.get_path_name()).split('.')[0]; del m; eal.delete_asset(old)
for n in range(3):
    m = u.load_asset(f'{ROOT}/Roots_{n}'); assert m, n
    m.set_material(0, bark); sms.remove_collisions(m)
    s = sms.get_nanite_settings(m); s.enabled = True; sms.set_nanite_settings(m, s, apply_changes=True)
    eal.save_loaded_asset(m, False)
    e, o = m.get_bounds().box_extent, m.get_bounds().origin
    u.log_warning(f'WW roots {n}: {2 * e.x:.0f} x {2 * e.y:.0f} cm, from {o.z - e.z:.0f} to {o.z + e.z:.0f} high, {m.get_num_triangles(0)} triangles, wears {m.get_material(0).get_name()}')
for left in reg.get_assets_by_path(ROOT, recursive=True):   # the plain material that came with the file
    if str(left.asset_class_path.asset_name) in ('Material', 'MaterialInstanceConstant'): eal.delete_asset(str(left.package_name))
for folder in ('dead_tree_trunk', 'dead_tree_trunk_02', 'root_cluster_01', 'tree_stump_01', 'tree_stump_02'):
    for m in those(f'/Game/Props/{folder}'):
        if sms.get_simple_collision_count(m) + sms.get_convex_collision_count(m): u.log_warning(f'WW solid already: {m.get_name()}'); continue
        m.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(m, False); u.log_warning(f'WW solid now: {m.get_name()}')
u.log_warning('WW roots import done')
