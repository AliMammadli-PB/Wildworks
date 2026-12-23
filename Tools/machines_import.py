"""Brings the machines with photographed paint and rust (Art/genesis/machines, made by Art/blender/machines.py) into /Game/Genesis/Machines, and their icons.
UGenesisSession::Model takes them before the baked ones of /Game/Genesis/Factory and /Game/Genesis/Field. After Tools/factory_import.py (M_Bent), before
Tools/genesis_catalog.py. Needs a renderer:
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/machines_import.py -unattended -RenderOffscreen -nosound"""
import unreal as u
from pathlib import Path
src, home = Path(__file__).resolve().parents[1] / 'Art/genesis/machines', '/Game/Genesis/Machines'
lib, tools, eal = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary
assert (src / 'Machines.glb').stat().st_size > 1e6, 'Machines.glb is only a pointer: git lfs pull'

def bring(f, where):
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True; tools.import_asset_tasks([t])
bring(src / 'Machines.glb', '/Game/Genesis')
for f in sorted(src.glob('Icon_*.png')):
    bring(f, '/Game/Genesis/UI'); x = u.load_asset('/Game/Genesis/UI/' + f.stem)
    x.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI); x.set_editor_property('never_stream', True); eal.save_loaded_asset(x, False)

found = {str(a.asset_name): a for a in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(home, recursive=True)}
kind_of = lambda a: str(a.asset_class_path.asset_name)
pictures = {n: a for n, a in found.items() if kind_of(a) == 'Texture2D'}
def picture(paint, kind):   # GX_SteelKitGrey is painted with KitGrey_c, GX_SteelRaw with KitSteelRaw_c
    for want in (paint.replace('GX_Steel', '', 1), paint.replace('GX_', 'Kit', 1)):
        for n, a in pictures.items():
            if f'{want}_{kind}'.lower() in n.lower() and want.lower().startswith('kit'): return a.get_asset()
no_touch = {'Column', 'Plug', 'Rotor', 'Drill', 'Beam', 'BeltSeg', 'BeltLeg', 'Drone', 'Blades', 'Grab'}
sms, bent, n = u.get_editor_subsystem(u.StaticMeshEditorSubsystem), u.load_asset('/Game/Genesis/Factory/M_Bent'), 0
assert bent, 'M_Bent: run Tools/factory_import.py first'
for name, data in sorted(found.items()):
    if kind_of(data) != 'StaticMesh' or not name.startswith('GX_'): continue
    mesh = data.get_asset(); short = name[3:]; n += 1; many = mesh.get_num_triangles(0)
    # Nanite for the large ones: up to forty thousand triangles in a dozen paints, and hundreds of machines. What the hand and the feet feel is the whole mesh.
    s = sms.get_nanite_settings(mesh); want = many > 3000 and short not in ('BeltSeg', 'Blades')
    if want or s.enabled:
        s.enabled = want
        try: s.fallback_target = u.NaniteFallbackTarget.PERCENT_TRIANGLES; s.fallback_percent_triangles = 1. if short not in no_touch else .3
        except Exception as e: u.log_warning(f'WW nanite fallback: {e}')
        sms.set_nanite_settings(mesh, s, apply_changes=True)
    sms.remove_collisions(mesh)
    if short not in no_touch: mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if short == 'BeltSeg':   # bent along its way: only a material made for that will do
        for i, slot in enumerate(mesh.static_materials):
            paint = str(slot.material_slot_name) if str(slot.material_slot_name).startswith('GX_') else slot.material_interface.get_name(); where = f'{home}/MI_BeltSeg_{i}'
            if eal.does_asset_exist(where): eal.delete_asset(where)
            mi = tools.create_asset(f'MI_BeltSeg_{i}', home, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); lib.set_material_instance_parent(mi, bent)
            for key, kind in (('Color', 'c'), ('Normal', 'n')):
                t = picture(paint, kind)
                if t: lib.set_material_instance_texture_parameter_value(mi, key, t)
                elif kind == 'c': u.log_warning(f'WW machines: no picture for {paint}')
            bare = 'Raw' in paint or 'Bright' in paint
            lib.set_material_instance_scalar_parameter_value(mi, 'Metal', .85 if bare else 0.); lib.set_material_instance_scalar_parameter_value(mi, 'Rough', .42 if bare else .8 if 'Rubber' in paint else .6)
            eal.save_loaded_asset(mi, False); mesh.set_material(i, mi)
    eal.save_loaded_asset(mesh, False); e = mesh.get_bounds().box_extent
    u.log_warning(f'WW machine {short}: {e.x:.0f} x {e.y:.0f} x {e.z:.0f}, {many} triangles, {mesh.get_num_sections(0)} paints{", Nanite" if want else ""}')
u.log_warning(f'WW machines import done: {n} models, {len(pictures)} pictures')
