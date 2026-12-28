"""People with real faces (Art/blender/people.py, afloat.py; Microsoft Rocketbox, MIT) to /Game/Genesis/People, on the mannequin's bones:
GX_Mate, the friend's body for two in one world, whose jacket takes a colour by Tint (UGenesisSession::MateTick); GX_NigarAfloat and GX_RaufAfloat with
one clip each (<name>Clip), seated in the boat at the end (UGenesisSession::LampTick); GX_RaufSits, who breathes by the fire (FGXSignal::Tick). -wwonly=<name> brings in one alone. Needs a real renderer (no -nullrhi).
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/people_import.py -unattended -RenderOffscreen -nosound"""
import unreal as u
from pathlib import Path
SRC, DEST = Path(__file__).resolve().parents[1] / 'Art/genesis/people', '/Game/Genesis/People'
lib, eal, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
reg = u.AssetRegistryHelpers.get_asset_registry()
S, P = u.MaterialSamplerType, u.MaterialProperty

def find(pics, part, kind):   # how rough it is lies in _R, or in _M with the metal: green in both
    return next((a for k in kind.replace('R', 'RM') for n, a in pics.items() if f'_{part}_{k}'.lower() in f'_{n}'.lower()), None)

def pic(pics, part, kind):
    p = find(pics, part, kind); assert p, f'{part}_{kind} not among {sorted(pics)}'
    p.set_editor_property('srgb', kind == 'C')
    p.set_editor_property('compression_settings', {'C': u.TextureCompressionSettings.TC_DEFAULT, 'N': u.TextureCompressionSettings.TC_NORMALMAP, 'R': u.TextureCompressionSettings.TC_MASKS}[kind])
    if kind == 'C' and part == 'jacket': p.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_BC7)   # it is dark and dyed up to eleven times brighter: the plain way would show blocks
    if kind == 'N': p.set_editor_property('flip_green_channel', True)   # glTF has them for OpenGL
    if part == 'opacity':   # as many strands from afar as close by: the smaller sizes of the picture keep its cut-out share
        p.set_editor_property('do_scale_mips_for_alpha_coverage', True); p.set_editor_property('alpha_coverage_thresholds', u.Vector4(0, 0, 0, .4))
    p.set_editor_property('virtual_texture_streaming', False); eal.save_loaded_asset(p, False); return p

def mother(name, pics, part, hair, plain):   # hair: strands cut out by the picture's alpha, no other pictures; plain: solid, no other pictures either
    at = f'{DEST}/{name}'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('used_with_skeletal_mesh', True); m.set_editor_property('two_sided', True)
    def new(kind, x, y, **kw):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    read = lambda what, kind, sampler, y: new('TextureSampleParameter2D', -700, y, parameter_name=what, texture=pic(pics, part, kind), sampler_type=sampler)
    colour, dull = read('Colour', 'C', S.SAMPLERTYPE_COLOR, 0), new('Constant', -350, 200, r=.18 if hair else .35)   # brighter, the strands mirrored the sky as one grey sheet
    if hair:
        m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED); m.set_editor_property('opacity_mask_clip_value', .4)
        rough = new('Constant', -350, 400, r=.8); ends = [(colour, 'RGB', P.MP_BASE_COLOR), (colour, 'A', P.MP_OPACITY_MASK), (rough, '', P.MP_ROUGHNESS), (dull, '', P.MP_SPECULAR)]
    elif plain:
        ends = [(colour, 'RGB', P.MP_BASE_COLOR), (new('ScalarParameter', -350, 400, parameter_name='Rough', default_value=.6), '', P.MP_ROUGHNESS), (dull, '', P.MP_SPECULAR)]
    else:
        normal, rough = read('Normals', 'N', S.SAMPLERTYPE_NORMAL, 300), read('Shine', 'R', S.SAMPLERTYPE_MASKS, 600)
        tint, dyed = new('VectorParameter', -700, -250, parameter_name='Tint', default_value=u.LinearColor(1, 1, 1, 1)), new('Multiply', -350, 0)
        assert lib.connect_material_expressions(colour, 'RGB', dyed, 'A') and lib.connect_material_expressions(tint, '', dyed, 'B')
        ends = [(dyed, '', P.MP_BASE_COLOR), (normal, 'RGB', P.MP_NORMAL), (rough, 'G', P.MP_ROUGHNESS), (dull, '', P.MP_SPECULAR)]
    for e, out, p in ends: assert lib.connect_material_property(e, out, p), p
    lib.recompile_material(m); eal.save_loaded_asset(m, False); return m
mothers = {}
only = next((w.split('=', 1)[1] for w in u.SystemLibrary.get_command_line().split() if w.startswith('-wwonly=')), '')
LONG = {'GX_NigarAfloat': 19.6, 'GX_RaufAfloat': 19.6, 'GX_RaufSits': 4.}   # seconds of the clip, as the code counts on them
# Whose pictures come from two people: slot -> (is it hair, colour, normals, shine)
OWN = {'GX_RaufSits': {'GX_RaufHair_opacity': (True, 'GX_RaufHair_opacity_C'), 'GX_RaufHair_head': (False, 'GX_RaufHair_head_C', 'm027_head_N', 'm027_head_R'), 'GX_Rauf_YasSac': None,
    'GX_Rauf_opacity': (True, 'm022_opacity_C'), 'GX_Rauf_head': (False, 'm022_head_C', 'm022_head_N', 'm022_head_R'), 'GX_Rauf_body': (False, 'Rauf_Body_C', 'm022_body_N', 'm022_body_R')}}

def ready(p, kind, hair):   # as pic(), for a picture that is named outright
    p.set_editor_property('srgb', kind == 'C'); p.set_editor_property('compression_settings', {'C': u.TextureCompressionSettings.TC_DEFAULT, 'N': u.TextureCompressionSettings.TC_NORMALMAP, 'R': u.TextureCompressionSettings.TC_MASKS}[kind])
    if kind == 'N': p.set_editor_property('flip_green_channel', True)
    if hair: p.set_editor_property('do_scale_mips_for_alpha_coverage', True); p.set_editor_property('alpha_coverage_thresholds', u.Vector4(0, 0, 0, .4))
    p.set_editor_property('virtual_texture_streaming', False); eal.save_loaded_asset(p, False); return p

def wet():   # strands of hair that hang in his face: one dark colour, a wet shine
    at = f'{DEST}/M_PersonWet'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset('M_PersonWet', DEST, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('used_with_skeletal_mesh', True); m.set_editor_property('two_sided', True)
    c = lib.create_material_expression(m, u.MaterialExpressionConstant3Vector, -350, 0); c.set_editor_property('constant', u.LinearColor(.012, .0095, .008, 1))
    for v, p in ((.4, P.MP_ROUGHNESS), (.56, P.MP_SPECULAR)):
        e = lib.create_material_expression(m, u.MaterialExpressionConstant, -350, 200); e.set_editor_property('r', v); assert lib.connect_material_property(e, '', p)
    assert lib.connect_material_property(c, '', P.MP_BASE_COLOR); lib.recompile_material(m); eal.save_loaded_asset(m, False); return m

# The friend's body has 179 thousand triangles, 107 of them hair. What share of them is drawn, and up to what size: 1 is as high as the screen;
# at 90 degrees of sight it changes at about 5, 12 and 29 m.
STEPS = ((1., 1.), (.5, .5), (.2, .2), (.07, .08))
skel = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
def steps(mesh, name):
    at = f'{DEST}/LOD_{name}'; f = u.DataAssetFactory(); f.set_editor_property('data_asset_class', u.SkeletalMeshLODSettings)
    how = u.load_asset(at) if eal.does_asset_exist(at) else tools.create_asset(f'LOD_{name}', DEST, u.SkeletalMeshLODSettings, f)
    groups = []
    for share, size in STEPS:
        o = u.SkeletalMeshOptimizationSettings()
        for k, v in dict(termination_criterion=u.SkeletalMeshTerminationCriterion.SMTC_NUM_OF_TRIANGLES, num_of_triangles_percentage=share, base_lod=0, max_bones_per_vertex=4).items(): o.set_editor_property(k, v)
        g = u.SkeletalMeshLODGroupSettings()
        for k, v in dict(screen_size=u.PerPlatformFloat(default=size), lod_hysteresis=.02, reduction_settings=o).items(): g.set_editor_property(k, v)
        groups.append(g)
    how.set_editor_property('lod_groups', groups); eal.save_loaded_asset(how, False)
    mesh.set_editor_property('lod_settings', how)
    assert skel.regenerate_lod(mesh, len(STEPS), False, False), 'no lighter bodies: is the plugin Skeletal Mesh Simplifier (SkeletalReduction) on?'
    corners = [skel.get_num_verts(mesh, i) for i in range(skel.get_lod_count(mesh))]
    u.log_warning(f'WW people: {name}, corners at each step {corners}, wanted about {[round(corners[0] * share) for share, _ in STEPS]}')
    assert len(corners) == len(STEPS) and all(b < a * .75 for a, b in zip(corners, corners[1:])), corners

for f in sorted(SRC.glob('GX_*.glb')):
    name = f.stem
    if name != 'GX_Mate' and name not in LONG: continue   # the others are only for the films
    if only and only not in name: continue
    assert f.stat().st_size > 1e6, f'{f.name} is only a pointer: git lfs pull'
    short, raw = name[3:], f'{DEST}/Raw/{name}'
    for old in (f'{DEST}/{name}', f'{DEST}/{name}Clip'):
        assert not eal.does_asset_exist(old) or eal.delete_asset(old), f'{old} does not go: close the editor, take Content/Genesis/People away (this script makes all of it) and run again'
        left = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir())) / f'{old.removeprefix("/Game/")}.uasset'
        if left.exists(): left.unlink(); reg.scan_paths_synchronous([DEST], True)   # deleted, and its file stayed: the new one could not take its name
    if eal.does_directory_exist(raw): eal.delete_directory(raw)
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), raw
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])
    got = [d.get_asset() for d in reg.get_assets_by_path(raw, recursive=True)]
    mesh = next((a for a in got if isinstance(a, u.SkeletalMesh)), None); assert mesh, f'{name}: no body among {[a.get_name() for a in got]}'
    pics = {a.get_name(): a for a in got if isinstance(a, u.Texture2D)}
    slots = list(mesh.get_editor_property('materials')); worn = []
    for s in slots if name in OWN else ():
        old = s.get_editor_property('material_interface'); word = f'{s.get_editor_property("material_slot_name")} {old.get_name() if old else ""}'
        key = next((k for k in OWN[name] if k in word), None); assert key, f'{name}: a slot nobody knows: {word}'
        if not OWN[name][key]: x = wet()
        else:
            hair, *of = OWN[name][key]; at = f'{DEST}/MI_{short}_{key[3:]}'; x = u.load_asset(at) if eal.does_asset_exist(at) else tools.create_asset(f'MI_{short}_{key[3:]}', DEST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
            lib.set_material_instance_parent(x, u.load_asset(f'{DEST}/M_PersonHair' if hair else f'{DEST}/M_Person'))
            for n, k, its in zip(('Colour', 'Normals', 'Shine'), 'CNR', of):
                p = pics.get(its) or next((a for q, a in sorted(pics.items()) if its in q), None); assert p, f'{its} not among {sorted(pics)}'
                lib.set_material_instance_texture_parameter_value(x, n, ready(p, k, hair))
            lib.update_material_instance(x); eal.save_loaded_asset(x, False)
        s.set_editor_property('material_interface', x); worn.append(key)
    for s in () if name in OWN else slots:
        old = s.get_editor_property('material_interface'); word = f'{s.get_editor_property("material_slot_name")} {old.get_name() if old else ""}'
        what = next((p for p in ('head', 'opacity', 'bandage', 'Jacket', 'Gloves', 'Sac', 'Dirnaq') if p in word), 'body')   # Sac: the short hair under the strands, Dirnaq: the nails
        part = 'body' if what == 'Jacket' and not find(pics, what, 'C') else what.lower()   # a jacket without a picture of its own is on the body's
        hair = part == 'opacity'; plain = not hair and not find(pics, part, 'N'); kin = 'M_PersonHair' if hair else 'M_PersonPlain' if plain else 'M_Person'
        if kin not in mothers: mothers[kin] = mother(kin, pics, part, hair, plain)
        at = f'{DEST}/MI_{short}_{what}'; x = u.load_asset(at) if eal.does_asset_exist(at) else tools.create_asset(f'MI_{short}_{what}', DEST, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        lib.set_material_instance_parent(x, mothers[kin])
        for n, k in (('Colour', 'C'),) if hair or plain else (('Colour', 'C'), ('Normals', 'N'), ('Shine', 'R')): lib.set_material_instance_texture_parameter_value(x, n, pic(pics, part, k))
        if plain: lib.set_material_instance_scalar_parameter_value(x, 'Rough', .3 if what == 'Dirnaq' else .62)
        lib.update_material_instance(x); eal.save_loaded_asset(x, False); s.set_editor_property('material_interface', x); worn.append(what)
    mesh.set_editor_property('materials', slots); eal.save_loaded_asset(mesh, False); assert eal.rename_asset(mesh.get_path_name(), f'{DEST}/{name}')
    if name == 'GX_Mate': assert 'Jacket' in worn, worn; steps(u.load_asset(f'{DEST}/{name}'), name); eal.save_asset(f'{DEST}/{name}', False)
    else:
        clip = next((a for a in got if isinstance(a, u.AnimSequence)), None); assert clip, f'{name}: no clip among {[a.get_name() for a in got]}'
        assert abs(clip.get_play_length() - LONG[name]) < .2, f'{name}: {clip.get_play_length():.2f} s, the code counts on {LONG[name]}'
        eal.save_loaded_asset(clip, False); assert eal.rename_asset(clip.get_path_name(), f'{DEST}/{name}Clip')
    b = u.load_asset(f'{DEST}/{name}').get_bounds()
    u.log_warning(f'WW people: {name}, slots {worn}, {b.box_extent.z * 2:.0f} cm tall, {b.box_extent.x * 2:.0f} along X, {b.box_extent.y * 2:.0f} along Y')
u.log_warning('WW people import done')
