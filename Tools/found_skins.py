"""The found models' materials come from the glTF importer and stand on materials of the engine's own, which cannot be told what they are used for: planted
as instances, or seen from afar as voxels, they turned into the engine's grey default. This gives them copies of our own under /Game/Genesis/Found/Base that
may be used for all of it. Run after found_import.py."""
import unreal as u
eal, lib, reg = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.AssetRegistryHelpers.get_asset_registry()
FOUND = '/Game/Genesis/Found'; BASE = FOUND + '/Base'; ours = {}
def own(m):   # our copy of an engine material or instance, with everything it stands on
    path = m.get_path_name().split('.')[0]
    if path.startswith('/Game/'): return m
    if path in ours: return ours[path]
    to = f'{BASE}/{path.strip("/").replace("/", "_")}'
    c = u.load_asset(to) if eal.does_asset_exist(to) else eal.duplicate_asset(path, to); assert c, path
    if isinstance(m, u.MaterialInstanceConstant): lib.set_material_instance_parent(c, own(m.get_editor_property('parent'))); lib.update_material_instance(c)
    else:
        for use in ('used_with_instanced_static_meshes', 'used_with_nanite', 'used_with_voxels', 'used_with_static_lighting'):
            try: c.set_editor_property(use, True)
            except Exception as e: u.log_warning(f'WWK {use}: {e}')
        lib.recompile_material(c)
    eal.save_loaded_asset(c, False); ours[path] = c; u.log_warning(f'WWK {path} is now {to}'); return c
n = 0
for d in reg.get_assets_by_path(FOUND, recursive=True):
    if str(d.asset_class_path.asset_name) != 'MaterialInstanceConstant' or str(d.package_name).startswith(BASE): continue
    m = d.get_asset(); p = m.get_editor_property('parent')
    if p and not p.get_path_name().startswith('/Game/'): lib.set_material_instance_parent(m, own(p)); lib.update_material_instance(m); eal.save_loaded_asset(m, False); n += 1
u.log_warning(f'WWK {n} materials stand on our own copies')
