"""Brings Art/genesis/found (Art/blender/found.py: models put together from CC0 scans) into the game: /Game/Genesis/Found/GX_<Name>
and their icons. UGenesisSession::Model takes these before any other model of the same name.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/found_import.py -unattended -RenderOffscreen -nosound"""
import json, struct, sys, tempfile
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from since import due
SRC, DEST = Path(__file__).resolve().parents[1] / 'Art/genesis/found', '/Game/Genesis/Found'
SKIP = ('Hammer', 'Roots1', 'Roots2', 'Roots3')   # the hammer has another grip; the firs have roots of their own bark (Tools/roots_import.py)
SOFT = ('Branch', 'Leaf', 'Fiber', 'Rope', 'Berry', 'Meat', 'Roast', 'Fish', 'FishRoast', 'Burnt', 'FishBurnt', 'Grouse', 'Gull', 'Duck', 'DuckSwim', 'HangFiber', 'HangBranch', 'HangLeaf', 'HangBerry', 'SkewerRaw', 'SkewerHalf', 'SkewerDone', 'SkewerBite1', 'SkewerBite2', 'SkewerBurnt', 'SkewerBurntBite', 'FishStickRaw', 'FishStickDone', 'FishStickBite', 'FishStickHalf', 'FishStickBurnt', 'JerkyHand', 'JerkyBite', 'MeatHand')   # carried or picked up: nothing to walk into
KIND = json.loads((SRC / 'models.json').read_text(encoding='utf-8'))   # where each of the island's belongs, and whether one bumps into it
SOFT += tuple(n for n, k in KIND.items() if k['bump'] not in ('block', 'mesh') and k['place'] != 'built by the player')   # what the player builds is aimed at, so it is solid
CLOTH = {f'GX_{n}': SRC.parents[1] / f'film/{n}.glb' for n in ('CanopyHung', 'CanopySnow', 'CanopyHeath')}   # the three parachutes, where the film left them
DENSE = ('LakeHouse', 'PlayerHouse', 'BigHouse', 'Cliff', 'Rubble', 'ShoreRock', 'Clump', 'RootGround', 'DeadTree', 'Wreck', 'Driftwood', 'Pine', 'FirYoung', 'StoneGroup', 'Patch', 'Spruce', 'SnowDrift', 'WoodWild', 'WoodPile', 'TrunkTwigs', 'StreamBank', 'GravelSpit', 'WetStones', 'Shingle', 'Scree', 'FirCarpet', 'RootBank', 'Tree_', 'SeaRock', 'SeaStack', 'MountainRock', 'PlaneHull', 'Mine', 'Lode', 'Base', 'Footing', 'Roof')   # many triangles or many of them: Nanite
shared = {}   # one material for all clumps, one for all patches
tools, eal, lib = u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialEditingLibrary
sms, reg = u.get_editor_subsystem(u.StaticMeshEditorSubsystem), u.AssetRegistryHelpers.get_asset_registry()

def bring(f, where, name=''):
    t = u.AssetImportTask(); t.filename, t.destination_path, t.destination_name = str(f), where, name
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])

KEEP = ('srgb', 'compression_settings', 'flip_green_channel', 'lod_group', 'mip_gen_settings', 'address_x', 'address_y', 'lod_bias', 'max_texture_size', 'filter', 'virtual_texture_streaming')

def pictures(f):   # a model brought in again gets a new mesh, but keeps its old pictures: those of the file go over them, with the settings they have
    b = f.read_bytes(); size = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + size]); data = b[28 + size:]; n = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i in j.get('images', ()):
            at = f'{DEST}/{f.stem}/Textures/{i.get("name")}'
            if 'bufferView' not in i or not eal.does_asset_exist(at): continue
            v = j['bufferViews'][i['bufferView']]; s = v.get('byteOffset', 0); src = Path(tmp) / (i['name'] + ('.png' if i['mimeType'] == 'image/png' else '.jpg')); src.write_bytes(data[s:s + v['byteLength']])
            old = u.load_asset(at); was = {k: old.get_editor_property(k) for k in KEEP}
            bring(src, at.rsplit('/', 1)[0], i['name'])
            new = u.load_asset(at)
            for k in KEEP:
                if new.get_editor_property(k) != was[k]: new.set_editor_property(k, was[k])
            eal.save_loaded_asset(new, False); n += 1
    if n: u.log_warning(f'WW found {f.stem}: {n} pictures anew')

def cover(folder):   # what the patches of ground cover are made of: light comes through the blades, and their tips stir
    pic = next(d.get_asset() for d in reg.get_assets_by_path(folder, recursive=True) if str(d.asset_class_path.asset_name) == 'Texture2D'); at = f'{DEST}/M_GroundCover'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset('M_GroundCover', DEST, u.Material, u.MaterialFactoryNew())
    for k, v in dict(two_sided=True, shading_model=u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, used_with_nanite=True, used_with_instanced_static_meshes=True).items(): m.set_editor_property(k, v)
    P = u.MaterialProperty
    def new(kind, x, y, **kw):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    def wire(a, out, b, into): assert lib.connect_material_expressions(a, out, b, into), f'{a.get_name()} to {into}'
    def pin(a, out, p): assert lib.connect_material_property(a, out, p), p
    t = new('TextureSample', -700, 0, texture=pic); pin(t, 'RGB', P.MP_BASE_COLOR); pin(new('Constant', -300, 150, r=.86), '', P.MP_ROUGHNESS); pin(new('Constant', -300, 220, r=.3), '', P.MP_SPECULAR)
    # The engine turns the normal over on the back of a two sided face. The blades' normals look up on purpose, so half of them looked into the ground and were black, most of all the skirt of a bush. Turned twice it stays
    side, over = new('TwoSidedSign', -700, -260), new('Multiply', -300, -200); wire(new('Constant3Vector', -500, -160, constant=u.LinearColor(0, 0, 1)), '', over, 'A'); wire(side, '', over, 'B'); pin(over, '', P.MP_NORMAL)
    through, tint = new('Multiply', -300, 300), new('Constant3Vector', -500, 380, constant=u.LinearColor(.46, .46, .22)); wire(t, 'RGB', through, 'A'); wire(tint, '', through, 'B'); pin(through, '', P.MP_SUBSURFACE_COLOR)
    uv, v, tip = new('TextureCoordinate', -1300, 600), new('ComponentMask', -1100, 600, r=False, g=True, b=False, a=False), new('OneMinus', -900, 600); wire(uv, '', v, ''); wire(v, '', tip, '')   # its picture has the foot below, the tip above
    wind = new('MaterialFunctionCall', -500, 600); wind.set_material_function(u.load_asset('/Engine/Functions/Engine_MaterialFunctions01/WorldPositionOffset/SimpleGrassWind'))
    for e, into in ((new('ScalarParameter', -800, 520, parameter_name='WindIntensity', default_value=.3), 'WindIntensity'), (tip, 'WindWeight'), (new('Constant', -800, 700, r=.12), 'WindSpeed'), (new('Constant3Vector', -800, 780), 'AdditionalWPO')): wire(e, '', wind, into)
    pin(wind, '', P.MP_WORLD_POSITION_OFFSET); lib.recompile_material(m); eal.save_loaded_asset(m, False); return m

FLIERS = 'Grouse Gull Duck DuckSwim Fish'.split()
def wings(name, mesh):   # birds and fish: the red of the vertices says how far out on the wing (or towards the tail) a point is, and the game how that beats (GenesisLife.cpp)
    pics = [d.get_asset() for d in reg.get_assets_by_path(f'{DEST}/{mesh.get_name()}', recursive=True) if str(d.asset_class_path.asset_name) == 'Texture2D']
    pic = next((t for t in pics if t.get_editor_property('srgb')), pics[0]); at = f'{DEST}/M_Wings_{name}'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset(f'M_Wings_{name}', DEST, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('two_sided', True); m.set_editor_property('used_with_instanced_static_meshes', True); P = u.MaterialProperty
    def new(kind, x, y, **kw):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    t = new('TextureSample', -700, 0, texture=pic); lib.connect_material_property(t, 'RGB', P.MP_BASE_COLOR); T, S = u.TextureCompressionSettings, u.MaterialSamplerType
    def more(word, y):   # its normals, and occlusion, roughness and metal in one, if it has them: the wet scales of a fish
        x = next((q for q in pics if q.get_name().endswith(word)), None)
        if not x: return None
        c = x.get_editor_property('compression_settings'); return new('TextureSample', -700, y, texture=x, sampler_type=S.SAMPLERTYPE_NORMAL if c == T.TC_NORMALMAP else S.SAMPLERTYPE_MASKS if c == T.TC_MASKS else S.SAMPLERTYPE_COLOR if x.get_editor_property('srgb') else S.SAMPLERTYPE_LINEAR_COLOR)
    bumps, orm = more('_Normal', -300), more('_ORM', 250) or more('_Rough', 250)   # a bird has roughness alone, with nothing in the other two: that is the shine of its eyes
    if bumps: lib.connect_material_property(bumps, 'RGB', P.MP_NORMAL)
    if orm: lib.connect_material_property(orm, 'G', P.MP_ROUGHNESS); lib.connect_material_property(orm, 'R', P.MP_AMBIENT_OCCLUSION)
    else: lib.connect_material_property(new('Constant', -300, 150, r=.8), '', P.MP_ROUGHNESS)
    beat = new('Custom', -400, 500, output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, code='float r=saturate(R); return normalize(float3(X,Y,Z)+float3(0,0,1e-5))*pow(r,1.35)*Far*sin(6.2831853*(T*Often+Phase-.16*r));')
    names = ['R', 'T', 'Far', 'Often', 'Phase', 'X', 'Y', 'Z']; ins = []
    for k in names: i = u.CustomInput(); i.set_editor_property('input_name', k); ins.append(i)
    beat.set_editor_property('inputs', ins)
    wire = lambda e, out, into: lib.connect_material_expressions(e, out, beat, into) or u.log_error(f'WW wings {name}: {into} is not wired')
    wire(new('VertexColor', -900, 400), 'R', 'R'); wire(new('Time', -900, 500), '', 'T')
    for k, into in enumerate(names[2:]): wire(new('PerInstanceCustomData', -900, 600 + 90 * k, data_index=k, const_default_value=0.), '', into)
    lib.connect_material_property(beat, '', P.MP_WORLD_POSITION_OFFSET); lib.recompile_material(m); eal.save_loaded_asset(m, False)
    for k in range(len(mesh.static_materials)): mesh.set_material(k, m)

n = 0
for f in sorted(SRC.glob('GX_*.glb')) + sorted(CLOTH.values()):
    name = f.stem.removeprefix('GX_'); cloth = f'GX_{name}' in CLOTH or name == 'Canopy'
    if name in SKIP or not due(f): continue
    assert f.stat().st_size > 1000, f'{f.name} is only a pointer: git lfs pull'
    again = eal.does_asset_exist(f'{DEST}/{f.stem}/StaticMeshes/{f.stem}'); bring(f, DEST)
    if again: pictures(f)
    mesh = u.load_asset(f'{DEST}/{f.stem}/StaticMeshes/{f.stem}')
    assert mesh, f'{f.stem} did not come in as {DEST}/{f.stem}/StaticMeshes/{f.stem}'
    tris = mesh.get_num_triangles(0); leafy = name in ('Leaf', 'Berry', 'HangFiber', 'HangLeaf', 'HangBerry')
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
    kin = '' if name.startswith('Tree_') else next((k for k in ('Clump', 'Patch', 'OldBed', 'ReaderReel') if k in name), '')   # a clump of palms is no fern: it wore their picture, and its own bark and leaves were thrown away
    if kin:   # many models, one picture: the first brings it, the others drop their copies
        if kin not in shared:
            shared[kin] = mesh.static_materials[0].material_interface; shared[kin, 1] = [x.material_interface for x in mesh.static_materials][1:]; o = shared[kin].get_editor_property('base_property_overrides') if isinstance(shared[kin], u.MaterialInstanceConstant) else None
            if kin == 'Patch': shared[kin] = cover(f'{DEST}/{f.stem}'); mesh.set_material(0, shared[kin])
            elif o: o.set_editor_property('override_two_sided', True); o.set_editor_property('two_sided', True); shared[kin].set_editor_property('base_property_overrides', o); lib.update_material_instance(shared[kin]); eal.save_loaded_asset(shared[kin], False)
        elif mesh.static_materials[0].material_interface != shared[kin]:
            mesh.set_material(0, shared[kin])
            for i, x in enumerate(shared[kin, 1][:len(mesh.static_materials) - 1], 1): mesh.set_material(i, x)   # the plate on the old beds: its pictures go with the copies too
            eal.save_loaded_asset(mesh, False)
            for d in reg.get_assets_by_path(f'{DEST}/{f.stem}', recursive=True):
                if str(d.asset_class_path.asset_name) != 'StaticMesh': eal.delete_asset(str(d.package_name))
    if name in FLIERS: wings(name, mesh)
    if name.startswith(('GX_Shingle', 'GX_Scree', 'Shingle', 'Scree')):   # thousands lie flat on the ground: neither the rays nor Lumen's far light need them
        try: mesh.set_editor_property('support_ray_tracing', False)
        except Exception as e: u.log_warning(f'{name} support_ray_tracing: {e}')
    s = sms.get_nanite_settings(mesh); dense = any(w in name for w in DENSE) and not name.endswith(('Panes', 'PlayerHouseDoor'))
    if s.enabled != dense or dense:
        s.enabled = dense
        needles = name.startswith(('Pine', 'FirYoung', 'Spruce', 'SnowSpruce', 'Tree_'))
        if needles:   # what the axe feels for is the plain mesh behind Nanite's: a tenth of the needles, but the trunk in its shape
            try: s.fallback_target = u.NaniteFallbackTarget.PERCENT_TRIANGLES; s.fallback_percent_triangles = .25 if 'Magnolia' in name else .12   # at .12 the magnolia's thin trunk fell apart and the axe went through it (tree_sockets.py: 2 posts)
            except Exception as e: u.log_warning(f'WW nanite fallback: {e}')
        elif name.startswith(('LakeHouse', 'PlayerHouse', 'BigHouse', 'WreckStern', 'Mine', 'PlaneHull', 'Lode')) and not kin:   # one walks in these: the plain mesh behind Nanite's is their floor and their walls. Left to itself it may be off by a hundredth of the whole length
            e = mesh.get_bounds().box_extent
            try: s.fallback_target = u.NaniteFallbackTarget.RELATIVE_ERROR; s.fallback_relative_error = min(1., 100. / (2 * (e.x ** 2 + e.y ** 2 + e.z ** 2) ** .5))   # about a centimetre
            except Exception as x: u.log_warning(f'WW nanite floor: {x}')
        grown = needles or name.startswith(('DeadTree', 'TrunkTwigs'))   # kept by area, their trunks and boughs became black boards ten metres long from forty metres off
        if grown: s.shape_preservation = u.NaniteShapePreservation.VOXELIZE   # needs r.Nanite.AllowVoxels, and materials that say so (found_skins.py)
        elif dense and kin:
            try: s.shape_preservation = u.NaniteShapePreservation.PRESERVE_AREA   # leaves stay full far away
            except Exception:
                try: s.preserve_area = True
                except Exception as e: u.log_warning(f'WW nanite area: {e}')
        sms.set_nanite_settings(mesh, s, apply_changes=True)
    if tris > 6000 and not dense:   # a rim of ten outcrops and a row of kilns: lighter ones from further off
        o = u.StaticMeshReductionOptions(); o.auto_compute_lod_screen_size = False
        o.reduction_settings = [u.StaticMeshReductionSettings(percent_triangles=p, screen_size=z) for p, z in ((1., 1.), (.4, .25), (.12, .08))]
        sms.set_lods(mesh, o)
    if name.startswith('Heap'):   # hundreds ride by in their tubs: about 500 triangles from some fifteen metres on
        o = u.StaticMeshReductionOptions(); o.auto_compute_lod_screen_size = False
        o.reduction_settings = [u.StaticMeshReductionSettings(percent_triangles=p, screen_size=z) for p, z in ((1., 1.), (min(1., 500 / tris), .035))]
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
# The timber pieces of a house: every wall is the same mesh, and three in a row looked printed. They all wear one picture of twenty planks (Art/blender/planks.py), and M_Timber gives each board of each piece another
# plank of it: rows 0-10 are boards, 11-14 beams, 15-17 shingles, 18-19 shingles with moss, and a board only ever changes with its own kind. It also starts somewhere else along the grain and has a tone of its own, over
# the tone the model carries in its vertex colours (damp feet, dark ends and splits). The chance comes from where the piece stands, in whole centimetres, so it is the same in every frame and after every load; the leaf of the
# door swings, and with it that point, so it takes no chance ('Chance' 0). One material and one set of pictures, the wall's, serve all pieces; the copies each of them brought are deleted. A second run changes nothing.
TIMBER = ('Wall', 'Window', 'DoorFrame', 'Floor', 'Base', 'Roof', 'RoofSlope', 'RoofPeak', 'RoofRidge', 'RoofBack', 'GableSlope', 'GablePeak', 'Stairs', 'Door')
def timber():
    at, mark = f'{DEST}/Base/M_Timber', '3'; P, S, G = u.MaterialProperty, u.MaterialSamplerType, '/InterchangeAssets/gltf/Textures'
    kinds = dict(BaseColorTexture=(f'{G}/T_White_srgb', S.SAMPLERTYPE_COLOR), NormalTexture=(f'{G}/T_Generic_N', S.SAMPLERTYPE_NORMAL), MetallicRoughnessTexture=(f'{G}/T_White_Linear', S.SAMPLERTYPE_LINEAR_COLOR))
    m = u.load_asset(at) if eal.does_asset_exist(at) else tools.create_asset('M_Timber', f'{DEST}/Base', u.Material, u.MaterialFactoryNew())
    if eal.get_metadata_tag(m, 'WWTimber') != mark:
        lib.delete_all_material_expressions(m); [m.set_editor_property(f'used_with_{k}', True) for k in ('nanite', 'instanced_static_meshes')]
        def new(kind, x, y, **kw):
            e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y); [e.set_editor_property(k, v) for k, v in kw.items()]; return e
        def wire(a, out, b, into): assert lib.connect_material_expressions(a, out, b, into), f'{a.get_name()} to {b.get_name()}.{into}'
        def pin(a, out, p): assert lib.connect_material_property(a, out, p), str(p)
        def do(kind, x, y, a, b=None, **kw):
            e = new(kind, x, y, **kw); wire(a, '', e, 'A' if b or kind in ('Add', 'Subtract', 'Multiply', 'Divide') else ''); b and wire(b, '', e, 'B'); return e
        stands = new('ObjectPositionWS', -5100, 0); run = new('Transform', -5100, 300, transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=u.MaterialVectorCoordTransform.TRANSFORM_WORLD); wire(new('Constant3Vector', -5300, 300, constant=u.LinearColor(0, -1, 0, 0)), '', run, '')
        far = do('Multiply', -4700, 300, do('DotProduct', -4900, 300, stands, run), new('ScalarParameter', -4900, 500, parameter_name='Long', default_value=0.))      # floors: how far along its boards the piece lies. That is taken out of the chance, so the pieces of one line have the same planks in the same order, and each goes on in the picture (400 long) where the last one ended
        whole = do('Round', -4300, 0, do('Subtract', -4500, 0, stands, do('Multiply', -4500, 300, run, far))); step = new('Constant3Vector', -4100, 200, constant=u.LinearColor(.00206, .002516, .0019, 0))   # three metres on, the next piece, is far from this one's number
        part = do('Frac', -3500, 0, do('Multiply', -3700, 0, whole, step)); chance = do('Multiply', -2900, 0, do('Frac', -3100, 0, do('DotProduct', -3300, 0, part, new('Constant3Vector', -3500, 200, constant=u.LinearColor(1, 1, 1, 0)))), new('ScalarParameter', -3100, 200, parameter_name='Chance', default_value=1.))
        uv = new('TextureCoordinate', -3500, 500); across = new('ComponentMask', -3300, 500, r=False, g=True, b=False, a=False); wire(uv, '', across, ''); row = do('Floor', -2900, 500, do('Multiply', -3100, 500, across, const_b=20.))
        past = [do('Saturate', -2500, 500 + 150 * i, do('Subtract', -2700, 500 + 150 * i, row, const_b=q)) for i, q in enumerate((10., 14., 17., 18.))]      # 0 or 1: is it a beam or more, a shingle or more, one under a green film or moss, moss. The last two keep their row
        def sum3(y, k, start): e = [do('Multiply', -2300, y + 100 * i, p, const_b=q) for i, (p, q) in enumerate(zip(past, k))]; return do('Add', -1500, y, do('Add', -1700, y, do('Add', -1900, y, do('Add', -2100, y, e[0], e[1]), e[2]), e[3]), const_b=start)
        first, many = sum3(500, (11., 4., 3., 1.), 0.), sum3(900, (-7., -1., -2., 0.), 11.)
        k = do('Add', -1300, 500, do('Subtract', -1500, 500, row, first), do('Floor', -1500, 300, do('Multiply', -1700, 300, chance, const_b=97.)))
        turns = do('Floor', -900, 700, do('Add', -1000, 700, do('Divide', -1100, 700, k, many), const_b=.001)); now = do('Add', -600, 500, do('Subtract', -700, 500, k, do('Multiply', -800, 700, turns, many)), first)
        move = new('AppendVector', -300, 300); wire(do('Add', -400, 300, chance, do('Divide', -500, 300, far, const_b=400.)), '', move, 'A'); wire(do('Divide', -400, 500, do('Subtract', -500, 500, now, row), const_b=20.), '', move, 'B'); at_ = do('Add', -200, 200, uv, move)
        def pic(k, y): e = new('TextureSampleParameter2D', 0, y, parameter_name=k, texture=u.load_asset(kinds[k][0]), sampler_type=kinds[k][1]); wire(at_, '', e, 'UVs'); return e
        own = do('Frac', -300, -250, do('Add', -400, -250, do('Multiply', -500, -300, row, const_b=.377), do('Multiply', -500, -150, chance, const_b=13.7))); quiet = do('Subtract', -300, -100, new('Constant', -400, -100, r=.24), do('Multiply', -400, 0, past[1], const_b=.17)); tone = do('Add', -100, -250, do('Multiply', -200, -250, own, quiet), const_b=.87)       # shingles stay close to one another
        paint = new('VertexColor', -300, -500); paint = do('Multiply', -100, -500, paint, paint)       # the mesh keeps the square root of what the model says, nearly
        c, o = pic('BaseColorTexture', 0), pic('MetallicRoughnessTexture', 850); lit = new('Multiply', 300, 0); wire(c, 'RGB', lit, 'A'); wire(do('Multiply', 100, -400, paint, tone), '', lit, 'B'); pin(lit, '', P.MP_BASE_COLOR)
        pin(pic('NormalTexture', 500), 'RGB', P.MP_NORMAL); pin(o, 'G', P.MP_ROUGHNESS); pin(o, 'R', P.MP_AMBIENT_OCCLUSION)
        errors = lib.recompile_material(m)
        if errors: [u.log_error(f'WW timber: {e}') for e in errors]; return u.log_error('WW timber: M_Timber does not compile, the pieces keep what they wear')
        eal.set_metadata_tag(m, 'WWTimber', mark); eal.save_loaded_asset(m, False)
    wears = lambda slot: 'boards' in f'{slot.material_slot_name} {slot.material_interface.get_name() if slot.material_interface else str()}'.lower()      # its slot tells it even while the wall's material is away
    def dress(mi): # onto M_Timber with the pictures it came with
        if mi.get_editor_property('parent') == m: return 0
        has = {str(x) for x in lib.get_texture_parameter_names(mi)}; pics = {k: lib.get_material_instance_texture_parameter_value(mi, k) for k in kinds if k in has}   # read before the parent goes
        assert all(pics.get(k) for k in kinds), f'{mi.get_name()} has no picture under a name we know: {sorted(has)}'
        for k, t in pics.items():
            want = dict(NormalTexture=u.TextureCompressionSettings.TC_NORMALMAP).get(k, u.TextureCompressionSettings.TC_DEFAULT); colour = k == 'BaseColorTexture'
            if t.get_editor_property('compression_settings') != want or t.get_editor_property('srgb') != colour or t.get_editor_property('virtual_texture_streaming'): t.set_editor_property('compression_settings', want); t.set_editor_property('srgb', colour); t.set_editor_property('virtual_texture_streaming', False); eal.save_loaded_asset(t, False)
        lib.set_material_instance_parent(mi, m); lib.clear_all_material_instance_parameters(mi); [lib.set_material_instance_texture_parameter_value(mi, k, t) for k, t in pics.items()]
        lib.update_material_instance(mi); eal.save_loaded_asset(mi, False)
        assert all(lib.get_material_instance_texture_parameter_value(mi, k) == t for k, t in pics.items()), f'{mi.get_name()} did not take its pictures'; return 1
    mesh_ = lambda name: u.load_asset(f'{DEST}/GX_{name}/StaticMeshes/GX_{name}')
    wall = next((s.material_interface for s in mesh_('Wall').static_materials if wears(s)), None)
    if not wall: return u.log_error('WW timber: the wall is still the old one (no material Boards), nothing done')
    done, odd = dress(wall), []
    def like(name, key, value): # the wall's material with one number changed
        path = f'{DEST}/Base/MI_{name}'; mi = u.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(f'MI_{name}', f'{DEST}/Base', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        lib.set_material_instance_parent(mi, wall); lib.set_material_instance_scalar_parameter_value(mi, key, value); lib.update_material_instance(mi); eal.save_loaded_asset(mi, False); return mi
    leaf, deck = like('TimberDoor', 'Chance', 0.), like('TimberFloor', 'Long', 1.)
    for name in TIMBER[1:]:
        if not eal.does_asset_exist(f'{DEST}/GX_{name}/StaticMeshes/GX_{name}'): odd.append(f'{name} is not there'); continue
        mesh, one = mesh_(name), leaf if name == 'Door' else deck if name in ('Floor', 'Base') else wall; at_ = [i for i, s in enumerate(mesh.static_materials) if wears(s) or s.material_interface == one]
        if not at_: odd.append(f'{name} has no material Boards: is it the new model?'); continue
        for i in at_:
            if mesh.static_materials[i].material_interface != one: mesh.set_material(i, one); done += 1
        eal.save_loaded_asset(mesh, False)
        own = sorted((str(d.package_name) for d in reg.get_assets_by_path(f'{DEST}/GX_{name}', recursive=True) if any(w in str(d.asset_name).lower() for w in ('boards', 'planks_'))), key=lambda q: 'planks_' in q.lower()); [eal.delete_asset(q) for q in own]      # the material first, then its pictures
    u.log_warning(f'WW timber: {done} surfaces onto M_Timber, {len(TIMBER)} pieces share the pictures of the wall'); [u.log_error(f'WW timber: {s}') for s in odd]
try: timber()
except Exception as e: u.log_error(f'WW timber: stopped, the pieces not done yet keep what they wear: {type(e).__name__} {e}')   # the rest of this script does not wait for it
# The carpets of the fir wood wear two pictures that other models brought already: theirs are dropped, so that each lies in memory once.
worn = dict(Undergrowth=f'{DEST}/GX_FernClump1/StaticMeshes/GX_FernClump1', GroundCover=f'{DEST}/GX_WoodPatch1/StaticMeshes/GX_WoodPatch1')
for f in sorted(SRC.glob('GX_FirCarpet*.glb')):
    if not due(f): continue
    mesh = u.load_asset(f'{DEST}/{f.stem}/StaticMeshes/{f.stem}')
    for k, slot in enumerate(mesh.static_materials):
        own = slot.material_interface.get_name() if slot.material_interface else ''
        for word, whose in worn.items():
            if word in own and eal.does_asset_exist(whose): mesh.set_material(k, u.load_asset(whose).get_material(0))
    eal.save_loaded_asset(mesh, False)
    for d in reg.get_assets_by_path(f'{DEST}/{f.stem}', recursive=True):
        if any(word.lower() in str(d.asset_name).lower() for word in worn): eal.delete_asset(str(d.package_name))
    u.log_warning(f'WW carpet {f.stem} wears {[s.material_interface.get_name() for s in mesh.static_materials]}')
for f in sorted(SRC.glob('Icon_*.png')):
    if f.stem[5:] in SKIP or not due(f): continue
    name = {'Icon_StoneAxe': 'Icon_Axe', 'Icon_HandHammer': 'Icon_Hammer'}.get(f.stem, f.stem)   # the things they are in the game
    bring(f, '/Game/Genesis/UI', name)
    x = u.load_asset('/Game/Genesis/UI/' + name)
    x.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI); x.set_editor_property('never_stream', True)
    eal.save_loaded_asset(x, False)
# The marks a truck leaves (Art/genesis/ground/TruckTrack*): two metres of both tyres, laid one after the other; and those of a boat that was dragged.
for kind in ('TruckTrackMud', 'TruckTrackSnow', 'BoatDrag'):
    if not due(SRC.parent / f'ground/{kind}_Color.png'): continue
    for part in ('Color', 'Normal', 'Alpha', 'Rough'):
        bring(SRC.parent / f'ground/{kind}_{part}.png', DEST)
        x = u.load_asset(f'{DEST}/{kind}_{part}')
        if part != 'Color': x.set_editor_property('srgb', False)
        if part == 'Normal': x.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP)
        elif part != 'Color': x.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_GRAYSCALE)
        eal.save_loaded_asset(x, False)
    where = f'{DEST}/M_{kind}'
    if eal.does_asset_exist(where): eal.delete_asset(where)
    m = tools.create_asset(f'M_{kind}', DEST, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('material_domain', u.MaterialDomain.MD_DEFERRED_DECAL)
    uv = lib.create_material_expression(m, u.MaterialExpressionTextureCoordinate, -1100, 0)
    turn = lib.create_material_expression(m, u.MaterialExpressionCustom, -900, 0)   # Along 1: the picture's length lies across the decal
    along = lib.create_material_expression(m, u.MaterialExpressionScalarParameter, -1100, 150); along.set_editor_property('parameter_name', 'Along'); along.set_editor_property('default_value', 0)
    a, b = u.CustomInput(), u.CustomInput(); a.set_editor_property('input_name', 'UV'); b.set_editor_property('input_name', 'Along')
    turn.set_editor_property('inputs', [a, b]); turn.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT2)
    turn.set_editor_property('code', 'return Along > .5 ? float2(UV.y, 1 - UV.x) : UV;')
    assert lib.connect_material_expressions(uv, '', turn, 'UV') and lib.connect_material_expressions(along, '', turn, 'Along')
    for n, (part, to, out, sort) in enumerate((('Color', 'MP_BASE_COLOR', 'RGB', 'COLOR'), ('Normal', 'MP_NORMAL', 'RGB', 'NORMAL'), ('Alpha', 'MP_OPACITY', 'R', 'LINEAR_GRAYSCALE'), ('Rough', 'MP_ROUGHNESS', 'R', 'LINEAR_GRAYSCALE'))):
        t = lib.create_material_expression(m, u.MaterialExpressionTextureSample, -500, 260 * n)
        t.set_editor_property('texture', u.load_asset(f'{DEST}/{kind}_{part}')); t.set_editor_property('sampler_type', getattr(u.MaterialSamplerType, f'SAMPLERTYPE_{sort}'))
        assert lib.connect_material_expressions(turn, '', t, 'UVs') and lib.connect_material_property(t, out, getattr(u.MaterialProperty, to))
    lib.recompile_material(m); eal.save_loaded_asset(m, False)
# Soot on the ground under a fire: a stain, not a thing.
bring(SRC.parent / 'ground/Soot_Ground.png', DEST)
where = f'{DEST}/M_SootGround'
if eal.does_asset_exist(where): eal.delete_asset(where)
m = tools.create_asset('M_SootGround', DEST, u.Material, u.MaterialFactoryNew())
m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('material_domain', u.MaterialDomain.MD_DEFERRED_DECAL)   # in this order, or the engine complains of the mode
t = lib.create_material_expression(m, u.MaterialExpressionTextureSample, -500, 0); t.set_editor_property('texture', u.load_asset(f'{DEST}/Soot_Ground'))
r = lib.create_material_expression(m, u.MaterialExpressionConstant, -300, 200); r.set_editor_property('r', .95)
lib.connect_material_property(t, 'RGB', u.MaterialProperty.MP_BASE_COLOR); lib.connect_material_property(t, 'A', u.MaterialProperty.MP_OPACITY); lib.connect_material_property(r, '', u.MaterialProperty.MP_ROUGHNESS)
lib.recompile_material(m); eal.save_loaded_asset(m, False)
u.log_warning(f'WW found import done: {n} models')
