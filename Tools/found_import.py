"""Brings Art/genesis/found (Art/blender/found.py: models put together from CC0 scans) into the game: /Game/Genesis/Found/GX_<Name>
and their icons. UGenesisSession::Model takes these before any other model of the same name.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/found_import.py -unattended -RenderOffscreen -nosound"""
import json
import unreal as u
from pathlib import Path
SRC, DEST = Path(__file__).resolve().parents[1] / 'Art/genesis/found', '/Game/Genesis/Found'
SKIP = ('Hammer', 'Roots1', 'Roots2', 'Roots3')   # the hammer has another grip; the firs have roots of their own bark (Tools/roots_import.py)
SOFT = ('Branch', 'Leaf', 'Fiber', 'Rope', 'Berry', 'Meat', 'Roast')   # carried or picked up: nothing to walk into
KIND = json.loads((SRC / 'models.json').read_text(encoding='utf-8'))   # where each of the island's belongs, and whether one bumps into it
SOFT += tuple(n for n, k in KIND.items() if k['bump'] not in ('block', 'mesh') and k['place'] != 'built by the player')   # what the player builds is aimed at, so it is solid
CLOTH = {f'GX_{n}': SRC.parents[1] / f'film/{n}.glb' for n in ('CanopyHung', 'CanopySnow', 'CanopyHeath')}   # the three parachutes, where the film left them
DENSE = ('Cliff', 'Rubble', 'ShoreRock', 'Clump', 'RootGround', 'DeadTree', 'Wreck', 'Driftwood', 'Pine', 'FirYoung', 'StoneGroup', 'PlaneHull', 'MineEntrance')   # many triangles or many of them: Nanite
undergrowth = None   # the clumps' one material
tools, eal, lib = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sms, reg = u.get_editor_subsystem(u.StaticMeshEditorSubsystem), u.AssetRegistryHelpers.get_asset_registry()

def bring(f, where):
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])

n = 0
for f in sorted(SRC.glob('GX_*.glb')) + sorted(CLOTH.values()):
    name = f.stem.removeprefix('GX_'); cloth = f'GX_{name}' in CLOTH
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
    if name == 'Campfire':   # its coals are dead until the game lights them (GenesisCamp.cpp, GXEmber)
        for slot in mesh.static_materials:
            m = slot.material_interface
            if 'Ember' not in m.get_name() or not isinstance(m, u.MaterialInstanceConstant): continue
            for p in lib.get_scalar_parameter_names(m):
                if 'EmissiveStrength' in str(p): lib.set_material_instance_scalar_parameter_value(m, p, 0.); u.log_warning(f'WW ember: {p} on {m.get_name()}')
            lib.update_material_instance(m); eal.save_loaded_asset(m, False)
    if 'Clump' in name:   # twelve models, one picture: the first brings it, the others drop their copies
        if undergrowth is None:
            undergrowth = mesh.static_materials[0].material_interface; o = undergrowth.get_editor_property('base_property_overrides') if isinstance(undergrowth, u.MaterialInstanceConstant) else None
            if o: o.set_editor_property('override_two_sided', True); o.set_editor_property('two_sided', True); undergrowth.set_editor_property('base_property_overrides', o); lib.update_material_instance(undergrowth); eal.save_loaded_asset(undergrowth, False)
        elif mesh.static_materials[0].material_interface != undergrowth:
            mesh.set_material(0, undergrowth); eal.save_loaded_asset(mesh, False)
            for d in reg.get_assets_by_path(f'{DEST}/{f.stem}', recursive=True):
                if str(d.asset_class_path.asset_name) != 'StaticMesh': eal.delete_asset(str(d.package_name))
    s = sms.get_nanite_settings(mesh); dense = any(w in name for w in DENSE)
    if s.enabled != dense or dense:
        s.enabled = dense
        needles = name.startswith(('Pine', 'FirYoung'))
        if needles:   # what the axe feels for is the plain mesh behind Nanite's: a tenth of the needles, but the trunk in its shape
            try: s.fallback_target = u.NaniteFallbackTarget.PERCENT_TRIANGLES; s.fallback_percent_triangles = .12
            except Exception as e: u.log_warning(f'WW nanite fallback: {e}')
        grown = needles or name.startswith('DeadTree')   # kept by area, their trunks and boughs became black boards ten metres long from forty metres off
        if grown: s.shape_preservation = u.NaniteShapePreservation.VOXELIZE   # needs r.Nanite.AllowVoxels, and materials that say so (found_skins.py)
        elif dense and 'Clump' in name:
            try: s.shape_preservation = u.NaniteShapePreservation.PRESERVE_AREA   # leaves stay full far away
            except Exception:
                try: s.preserve_area = True
                except Exception as e: u.log_warning(f'WW nanite area: {e}')
        sms.set_nanite_settings(mesh, s, apply_changes=True)
    if tris > 6000 and not dense:   # a rim of ten outcrops and a row of kilns: lighter ones from further off
        o = u.StaticMeshReductionOptions(); o.auto_compute_lod_screen_size = False
        o.reduction_settings = [u.StaticMeshReductionSettings(percent_triangles=p, screen_size=z) for p, z in ((1., 1.), (.4, .25), (.12, .08))]
        sms.set_lods(mesh, o)
    sms.remove_collisions(mesh)
    if cloth:   # it hangs over the head or lies under the boot: seen, not bumped into
        for slot in mesh.static_materials:
            m = slot.material_interface
            if isinstance(m, u.MaterialInstanceConstant): o = m.get_editor_property('base_property_overrides'); o.set_editor_property('override_two_sided', True); o.set_editor_property('two_sided', True); m.set_editor_property('base_property_overrides', o); lib.update_material_instance(m); eal.save_loaded_asset(m, False)
    elif name not in SOFT or name in ('Reeds1', 'Reeds2', 'Reeds3', 'Tussock'): mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(mesh, False); n += 1
    e, c = mesh.get_bounds().box_extent, mesh.get_bounds().origin
    u.log_warning(f'WW found {name}: {2 * e.x:.0f} x {2 * e.y:.0f} x {2 * e.z:.0f} cm, foot at {c.z - e.z:.0f}, {tris} triangles, {mesh.get_num_lods()} lods, {mesh.get_num_sections(0)} parts')
for f in sorted(SRC.glob('Icon_*.png')):
    if f.stem[5:] in SKIP: continue
    bring(f, '/Game/Genesis/UI')
    x = u.load_asset('/Game/Genesis/UI/' + f.stem)
    x.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI); x.set_editor_property('never_stream', True)
    eal.save_loaded_asset(x, False)
# Soot on the ground under a fire: a stain, not a thing.
bring(SRC.parent / 'ground/Soot_Ground.png', DEST)
where = f'{DEST}/M_SootGround'
if eal.does_asset_exist(where): eal.delete_asset(where)
m = tools.create_asset('M_SootGround', DEST, u.Material, u.MaterialFactoryNew())
m.set_editor_property('material_domain', u.MaterialDomain.MD_DEFERRED_DECAL); m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)
t = lib.create_material_expression(m, u.MaterialExpressionTextureSample, -500, 0); t.set_editor_property('texture', u.load_asset(f'{DEST}/Soot_Ground'))
r = lib.create_material_expression(m, u.MaterialExpressionConstant, -300, 200); r.set_editor_property('r', .95)
lib.connect_material_property(t, 'RGB', u.MaterialProperty.MP_BASE_COLOR); lib.connect_material_property(t, 'A', u.MaterialProperty.MP_OPACITY); lib.connect_material_property(r, '', u.MaterialProperty.MP_ROUGHNESS)
lib.recompile_material(m); eal.save_loaded_asset(m, False)
u.log_warning(f'WW found import done: {n} models')
