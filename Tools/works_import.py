"""Brings the belts (Art/genesis/belts, Art/blender/belts.py) and the machines (Art/genesis/works, Art/blender/works.py) into /Game/Genesis/Belts and /Game/Genesis/Works.
UGenesisSession::Model takes them before the ones of /Game/Genesis/Machines and /Game/Genesis/Found. Needs a renderer:
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/works_import.py -unattended -RenderOffscreen -nosound
Every model wears one baked sheet (Color, Normal, ORM) and, where something glows, the importer's own surface for that. The rubber of a belt moves by custom primitive
data 0: pictures (metres of the model) a second; 0 stands still. GenesisBelt.cpp sets it."""
import json
import unreal as u
from pathlib import Path
art, belts, works = Path(__file__).resolve().parents[1] / 'Art/genesis', '/Game/Genesis/Belts', '/Game/Genesis/Works'
lib, tools, eal, P = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.EditorAssetLibrary, u.MaterialProperty
files = [(art / 'belts/Belts.glb', '/Game/Genesis')] + [(f, works) for f in sorted((art / 'works').glob('GX_*.glb'))]
for f, _ in files: assert f.stat().st_size > 1e3, f'{f.name} is only a pointer: git lfs pull'
def bring(f, where):
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), where
    t.automated = t.replace_existing = t.save = True; tools.import_asset_tasks([t])
for n, (f, where) in enumerate(files + [(art / 'belts/BeltGrime_Mask.jpg', belts)]):
    bring(f, where)
    if n % 8 == 7: u.SystemLibrary.execute_console_command(None, 'obj gc')   # 153 models held at once took all the memory of the PC
for f in sorted((art / 'works').glob('Icon_*.png')): # for the building menu; after found_import.py and machines_import.py, which have older ones of the same names
    bring(f, '/Game/Genesis/UI'); x = u.load_asset('/Game/Genesis/UI/' + f.stem); x.set_editor_property('lod_group', u.TextureGroup.TEXTUREGROUP_UI); x.set_editor_property('never_stream', True); eal.save_loaded_asset(x, False)
bring(art / 'works/GlowRest.png', works); rest = u.load_asset(f'{works}/GlowRest')   # what glows, with every reading at nought (Art/blender/glow.py rest): M_Glow shows it on a machine that stands
for f in sorted((art / 'works').glob('Stain_*.png')): # what machines leave on the ground: a decal each, laid by UGenesisSession::Furnish
    bring(f, works); at = f'{works}/M_{f.stem}'
    if eal.does_asset_exist(at): eal.delete_asset(at)
    m = tools.create_asset(f'M_{f.stem}', works, u.Material, u.MaterialFactoryNew()); m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('material_domain', u.MaterialDomain.MD_DEFERRED_DECAL)   # in this order: a decal cannot be opaque even for a moment
    t = lib.create_material_expression(m, u.MaterialExpressionTextureSample, -500, 0); t.set_editor_property('texture', u.load_asset(f'{works}/{f.stem}')); r = lib.create_material_expression(m, u.MaterialExpressionConstant, -300, 200); r.set_editor_property('r', {'Stain_Oil': .45, 'Stain_Damp': .5}.get(f.stem, .92))
    lib.connect_material_property(t, 'RGB', u.MaterialProperty.MP_BASE_COLOR); lib.connect_material_property(t, 'A', u.MaterialProperty.MP_OPACITY); lib.connect_material_property(r, '', u.MaterialProperty.MP_ROUGHNESS); lib.recompile_material(m); eal.save_loaded_asset(m, False)
reg = u.AssetRegistryHelpers.get_asset_registry(); found = [a for h in (belts, works) for a in reg.get_assets_by_path(h, recursive=True)]; kind_of = lambda a: str(a.asset_class_path.asset_name)
pic = {}
for a in found:
    if kind_of(a) != 'Texture2D' or str(a.asset_name).startswith(('Stain_', 'GlowRest')): continue
    kind = next((k for k in ('Color', 'Normal', 'ORM', 'Mask') if str(a.asset_name).endswith('_' + k)), None)
    if not kind: u.log_warning(f'WW works: a picture that nobody asked for: {a.asset_name}'); continue
    x, want = a.get_asset(), {'Normal': u.TextureCompressionSettings.TC_NORMALMAP, 'ORM': u.TextureCompressionSettings.TC_MASKS, 'Mask': u.TextureCompressionSettings.TC_MASKS}.get(kind, u.TextureCompressionSettings.TC_DEFAULT); pic[str(a.asset_name)] = x
    if x.get_editor_property('srgb') == (kind == 'Color') and x.get_editor_property('compression_settings') == want: continue   # right already: to build them all again took 6 GB at a stroke
    x.set_editor_property('srgb', kind == 'Color'); x.set_editor_property('compression_settings', want); eal.save_loaded_asset(x, False)   # the importer turns the green of a normal map by itself; it must not be turned twice
KIND = {'Color': u.MaterialSamplerType.SAMPLERTYPE_COLOR, 'Normal': u.MaterialSamplerType.SAMPLERTYPE_NORMAL, 'ORM': u.MaterialSamplerType.SAMPLERTYPE_MASKS, 'Mask': u.MaterialSamplerType.SAMPLERTYPE_MASKS}
def grained(f):   # a model with the number of a grain in its colour and a second UV for it (Art/blender/steel.py)
    with f.open('rb') as b: b.seek(12); n = int.from_bytes(b.read(4), 'little'); b.read(4); model = json.loads(b.read(n))
    return any({'COLOR_0', 'TEXCOORD_1'} <= p['attributes'].keys() for m in model['meshes'] for p in m['primitives'])
def skin():   # the eight fine grains (Art/blender/skin.py) in one array, in the order of their numbers: R and G normal, B roughness, A colour, .5 is no change
    home, src, slices = '/Game/Genesis/Grain', sorted((art.parent / 'skin').glob('WorkSkin_*.png')), []; assert len(src) == 8, 'Art/skin: eight grains'
    a = u.load_asset(f'{home}/TA_WorkSkin') or tools.create_asset('TA_WorkSkin', home, u.Texture2DArray, u.Texture2DArrayFactory())
    for f in src: assert f.stat().st_size > 1e3, f'{f.name} is only a pointer: git lfs pull'; bring(f, home); x = u.load_asset(f'{home}/{f.stem}'); x.set_editor_property('srgb', False); x.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_BC7); slices.append(x)
    a.set_editor_property('source_textures', []); a.set_editor_property('source_textures', slices); a.set_editor_property('srgb', False); a.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_BC7)
    for ax in 'xyz': a.set_editor_property(f'address_{ax}', u.TextureAddress.TA_WRAP)
    eal.save_loaded_asset(a, False); return a
def material(sheet, home=belts, runs=False, bent=False, grain=None):
    at = f'{home}/M_{"Grained" if grain else sheet}'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset(at.rsplit('/', 1)[1], home, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('used_with_spline_meshes', bent); m.set_editor_property('used_with_instanced_static_meshes', True); m.set_editor_property('used_with_nanite', not bent)
    def new(kind, x, y, **kw):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    def wire(a, out, b, into): assert lib.connect_material_expressions(a, out, b, into), f'{a.get_name()} to {into}'
    def pin(a, out, p): assert lib.connect_material_property(a, out, p), p
    tex = {k: new('TextureSampleParameter2D', -700, i * 260, parameter_name=k, texture=pic[f'{sheet}_{k}'], sampler_type=KIND[k]) for i, k in enumerate(('Color', 'Normal', 'ORM'))}
    if runs:   # V falls along the way once the file is in here, so to move on is to add
        uv, t, pace, way, both, add = new('TextureCoordinate', -1500, 0), new('Time', -1700, 200), new('ScalarParameter', -1700, 300, parameter_name='Pace', default_value=0., use_custom_primitive_data=True, primitive_data_index=0), new('Multiply', -1500, 200), new('AppendVector', -1200, 200), new('Add', -1000, 100)
        zero, turn = new('Constant', -1400, 320, r=0.), new('Frac', -1350, 200)
        wire(t, '', way, 'A'); wire(pace, '', way, 'B'); wire(way, '', turn, ''); wire(zero, '', both, 'A'); wire(turn, '', both, 'B'); wire(uv, '', add, 'A'); wire(both, '', add, 'B'); [wire(add, '', e, 'UVs') for e in tex.values()]
    # The same metre of steel again and again shows; large clouds of dirt that lie in the world, not on the piece, hide it.
    where, flat, size, cloud = new('WorldPosition', -1500, 900), new('ComponentMask', -1300, 900, r=True, g=True, b=False, a=False), new('Multiply', -1100, 900, const_b=1 / 430), new('TextureSample', -900, 900, texture=pic['BeltGrime_Mask'], sampler_type=KIND['Mask'])
    wire(where, '', flat, ''); wire(flat, '', size, 'A'); wire(size, '', cloud, 'UVs')
    tone, c = new('LinearInterpolate', -500, 800, const_a=.62, const_b=1.12), new('Multiply', -300, 0); wire(cloud, 'R', tone, 'Alpha'); wire(tex['Color'], 'RGB', c, 'A'); wire(tone, '', c, 'B')
    dull, r = new('LinearInterpolate', -500, 1000, const_a=1.18, const_b=.95), new('Multiply', -300, 500); wire(cloud, 'R', dull, 'Alpha'); wire(tex['ORM'], 'G', r, 'A'); wire(dull, '', r, 'B'); bump = None
    if grain:   # from near: which of the eight is in the red of the vertex, one sheet of it covers half a metre, laid on from the side the face looks to (steel.py, grain)
        red, eight, whole, twice, at3 = new('VertexColor', -1900, 1300), new('Multiply', -1700, 1300, const_b=8.), new('Floor', -1550, 1300), new('TextureCoordinate', -1700, 1200, coordinate_index=1), new('AppendVector', -1400, 1200)
        fine = new('TextureSample', -1200, 1200, texture=grain, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); wire(red, 'R', eight, 'A'); wire(eight, '', whole, ''); wire(twice, '', at3, 'A'); wire(whole, '', at3, 'B'); wire(at3, '', fine, 'UVs')
        way, face, lean, turn, bump = new('VertexNormalWS', -1400, 1500), new('Transform', -1200, 1500, transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD, transform_type=u.MaterialVectorCoordTransform.TRANSFORM_LOCAL), new('Custom', -900, 1400, output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, code=
            'float2 g=(G.rg-.5)*2; float3 n=abs(N); return n.z>=n.x&&n.z>=n.y?float3(g.x,-g.y,0):n.y>=n.x?float3(g.x,0,g.y):float3(0,-g.x,g.y);'), new('Transform', -700, 1400, transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL, transform_type=u.MaterialVectorCoordTransform.TRANSFORM_TANGENT), new('Add', -500, 1300)
        need = []
        for k in 'GN': i = u.CustomInput(); i.set_editor_property('input_name', k); need.append(i)
        lean.set_editor_property('inputs', need); wire(way, '', face, ''); wire(fine, 'RGB', lean, 'G'); wire(face, '', lean, 'N'); wire(lean, '', turn, ''); wire(tex['Normal'], 'RGB', bump, 'A'); wire(turn, '', bump, 'B')
        two, c1, less, r1, held = new('Multiply', -900, 1200, const_b=2.), new('Multiply', -150, 0), new('Subtract', -900, 1100, const_b=.5), new('Add', -150, 500), new('Clamp', 0, 500, min_default=.03, max_default=1.)
        wire(fine, 'A', two, 'A'); wire(c, '', c1, 'A'); wire(two, '', c1, 'B'); wire(fine, 'B', less, 'A'); wire(r, '', r1, 'A'); wire(less, '', r1, 'B'); wire(r1, '', held, ''); c, r = c1, held
    pin(c, '', P.MP_BASE_COLOR); pin(r, '', P.MP_ROUGHNESS)
    if runs: # dull rubber, not grey with sky; and its paint, by far the brightest on it, shines a little by itself, so that at night too one sees where it runs. NightGlow 0: not at all
        matt, own, glow, shine = new('Constant', -300, 700, r=.15), new('Multiply', -500, -200), new('ScalarParameter', -500, -350, parameter_name='NightGlow', default_value=.06), new('Multiply', -300, -200)
        wire(tex['Color'], 'RGB', own, 'A'); wire(tex['Color'], 'RGB', own, 'B'); wire(own, '', shine, 'A'); wire(glow, '', shine, 'B'); pin(shine, '', P.MP_EMISSIVE_COLOR); pin(matt, '', P.MP_SPECULAR)
    pin(bump, '', P.MP_NORMAL) if bump else pin(tex['Normal'], 'RGB', P.MP_NORMAL)
    pin(tex['ORM'], 'B', P.MP_METALLIC); pin(tex['ORM'], 'R', P.MP_AMBIENT_OCCLUSION); lib.recompile_material(m); eal.save_loaded_asset(m, False); return m
wears = {'BeltFrame': material('BeltFrame', bent=True), 'BeltKit': material('BeltKit'), 'BeltRubber': material('BeltRubber', runs=True, bent=True)}
def shining():
    """What glows on every machine, as the importer would paint it, but it goes out: custom primitive data 1 is 0 while the machine runs and 1 while it stands (UGenesisSession::UpdateVisuals)."""
    at = f'{works}/M_Glow'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset('M_Glow', works, u.Material, u.MaterialFactoryNew())
    shine = next(a.get_asset() for a in found if str(a.asset_name) == 'Glow_Color' and '/GX_SmelterBig/' in str(a.package_name))   # the newest: older models have the picture of their day, with fewer cells on it, the rest where they were
    m.set_editor_property('used_with_nanite', True); m.set_editor_property('used_with_instanced_static_meshes', True); made = []
    def new(kind, **kw):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), -900 + 200 * (len(made) % 4), 200 * (len(made) // 4)); made.append(e)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    low, t, dark, on, glow, dim, skin, rough = new('TextureSample', texture=rest, sampler_type=KIND['Color']), new('TextureSample', texture=shine, sampler_type=KIND['Color']), new('ScalarParameter', parameter_name='Dark', default_value=0., use_custom_primitive_data=True, primitive_data_index=1), new('LinearInterpolate', const_a=3., const_b=0.), new('Multiply'), new('LinearInterpolate', const_a=1., const_b=.22), new('Multiply'), new('Constant', r=.28)
    now = new('LinearInterpolate')
    for a, out, b, into in ((dark, '', on, 'Alpha'), (dark, '', dim, 'Alpha'), (t, 'RGB', now, 'A'), (low, 'RGB', now, 'B'), (dark, '', now, 'Alpha'), (now, '', glow, 'A'), (on, '', glow, 'B'), (now, '', skin, 'A'), (dim, '', skin, 'B')): assert lib.connect_material_expressions(a, out, b, into), into
    for a, p in ((glow, P.MP_EMISSIVE_COLOR), (skin, P.MP_BASE_COLOR), (rough, P.MP_ROUGHNESS)): assert lib.connect_material_property(a, '', p), p
    # what GlowRest marks in its alpha stays dimly lit without power too: the ring round the number, so that a machine is found at night. 'Rest' says how strongly (1: a third of what it is with power)
    stay, still, faint, both, much = new('Multiply'), new('Multiply'), new('Multiply'), new('Add'), new('ScalarParameter', parameter_name='Rest', default_value=1.)
    for a, out, b, into in ((low, 'A', stay, 'A'), (dark, '', stay, 'B'), (stay, '', still, 'A'), (much, '', still, 'B'), (low, 'RGB', faint, 'A'), (still, '', faint, 'B'), (glow, '', both, 'A'), (faint, '', both, 'B')): assert lib.connect_material_expressions(a, out, b, into), into
    assert lib.connect_material_property(both, '', P.MP_EMISSIVE_COLOR)
    lib.recompile_material(m); eal.save_loaded_asset(m, False); return m
wears['Glow'] = shining()
def pane():
    """The clear panes of the synthesiser and the servers: hardly there from the front, a sheen at a slant."""
    at = f'{works}/M_ClearGlass'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset('M_ClearGlass', works, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('two_sided', True); m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    def new(kind, y, **kw):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), -400, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    slant = new('Fresnel', 200, exponent=4., base_reflect_fraction=.07)
    for e, p in ((new('Constant3Vector', 0, constant=u.LinearColor(.02, .03, .028)), P.MP_BASE_COLOR), (new('Constant', 100, r=.06), P.MP_ROUGHNESS), (slant, P.MP_OPACITY)): assert lib.connect_material_property(e, '', p), p
    lib.recompile_material(m); eal.save_loaded_asset(m, False); return m
wears['ClearGlass'] = pane()
arms = {f'Big{part}{side}' for part in ('Turret', 'Arm', 'Fore', 'Grip', 'Held') for side in 'AB'}   # the two robots of the big assembler
lamps = 'Ready', 'Run', 'Beacon'
gen = {name + part for name, parts in (('Burner', ('Wheel', 'Run')), ('Battery', ('Fan', 'Ready', *(f'Charge{i}' for i in range(1, 6)))), ('BatteryH', ('Ready', *(f'Charge{i}' for i in range(1, 6)))), ('BatteryS', ('FanA', 'FanB', 'Ready', *(f'Charge{i}' for i in range(1, 6)))), ('FuelGen', ('FanA', 'FanB', 'Wheel', 'Flap', *lamps)), ('CoalGen', ('Fan', 'Wheel', *lamps)), ('BioGen', ('Fan', 'Wheel', *lamps)), ('Fusion', ('Fan', *lamps)),
    ('Synth', ('Head', 'FanA', 'FanB', 'Glass', *lamps[:2])), ('Server', ('Carriage', 'FanA', 'FanB', 'FanC', 'FanD', 'Glass', *lamps[:2])), ('Refinery', ('Wheel', 'Fan', *lamps[:2])), ('OilRig', ('Crank', 'Arms', 'Beam', 'Rod', *lamps[:2])),
    ('Pump', ('Shaft', 'Fan', *lamps[:2])), ('Tank', ('Pointer', *lamps[:2])), ('Wind', ('Rotor', *lamps)),
    ('Split', ('Arm', *lamps[:2])), ('Merge', ('RollL', 'RollR', *lamps[:2])), ('Sort', lamps[:2]), ('Tank', ('Level',)), ('Booster', ('Shaft', *lamps[:2])), ('Port', ('Lift', *lamps[:2])), ('Wood', ('Crane', 'Saw', *lamps[:2]))) for part in parts}   # what turns, lifts and shines on the big power plants
kin = {'MinerWheel', 'PressRam', 'PressGuard', 'PressNewRam', 'PressNewGuard', 'SmelterStream', 'SmelterBars', 'SmelterGate', 'AssemblerBigCell'} | arms | gen   # cut out of another model and wearing its sheet
names = [f.stem[3:] for f, where in files if where == works and f.stem[3:] not in kin]; mother = material(names[0], works) if names else None
rich = {f.stem[3:] for f, where in files if where == works and grained(f)}; finer = material(names[0], works, grain=skin()) if rich else None   # the sheet of a machine of twelve metres is coarse from near: these have the grain over it
for name in names: # one material, and a child of it for each machine
    at = f'{works}/MI_{name}'
    if eal.does_asset_exist(at): eal.delete_asset(at)
    wears[name] = mi = tools.create_asset(f'MI_{name}', works, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); lib.set_material_instance_parent(mi, finer if name in rich else mother)
    for k in ('Color', 'Normal', 'ORM'): lib.set_material_instance_texture_parameter_value(mi, k, pic[f'{name}_{k}'])
    eal.save_loaded_asset(mi, False)
no_touch = {'Drill', 'MinerHead', 'MinerAuger', 'MinerWheel', 'PressRam', 'PressGuard', 'PressNewRam', 'PressNewGuard', 'SmelterStream', 'SmelterBars', 'SmelterGate', 'Beam', 'Rotor', 'Grab', 'Blades', 'Plug', 'LiftSeg', 'LiftHead', 'OilCrank', 'OilArms', 'OilRod', 'AsmTurret', 'AsmUpper', 'AsmFore', 'AsmHand'} | arms | gen   # these move, or hang where one walks; the rest is walked into as it is
sms, n = u.get_editor_subsystem(u.StaticMeshEditorSubsystem), 0
for a in found:
    if kind_of(a) != 'StaticMesh': continue
    if n % 4 == 3: u.SystemLibrary.execute_console_command(None, 'obj gc')
    mesh = a.get_asset(); short = mesh.get_name()[3:]; n += 1; belt = short.startswith('Belt'); s = sms.get_nanite_settings(mesh)
    if not belt and s.enabled and mesh.get_num_triangles(0) <= 3000: # fresh from the importer it is Nanite already, and what is counted is its small stand-in: the batteries stayed plain
        s.enabled = False; sms.set_nanite_settings(mesh, s, apply_changes=True)
    many = mesh.get_num_triangles(0); want = not belt and many > 3000
    if want or s.enabled: # machines are Nanite as before; the bent pieces of a belt are plain ones that grow simpler with distance
        s.enabled = want
        try: s.fallback_target = u.NaniteFallbackTarget.PERCENT_TRIANGLES; s.fallback_percent_triangles = .3 if short in no_touch else 1.
        except Exception as e: u.log_warning(f'WW nanite fallback: {e}')
        sms.set_nanite_settings(mesh, s, apply_changes=True)
    if short in rich: b = sms.get_lod_build_settings(mesh, 0); b.generate_lightmap_u_vs = False; sms.set_lod_build_settings(mesh, 0, b)   # its second UV is the grain's
    sms.remove_collisions(mesh)
    if belt or not want:
        o = u.StaticMeshReductionOptions(); o.auto_compute_lod_screen_size = False; o.reduction_settings = [u.StaticMeshReductionSettings(percent_triangles=p, screen_size=z) for p, z in ((1., 1.), (.45, .24), (.16, .10), (.06, .035))]; sms.set_lods(mesh, o)
    if not belt and short not in no_touch: mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag', u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if short == 'Forester' and eal.does_asset_exist(at := '/Game/Genesis/Found/GX_Wood/StaticMeshes/GX_Wood'): # its logs wear the pictures that the firewood brought already, so that each lies in memory once
        [wears.setdefault(str(s.material_slot_name).replace('GX_', '', 1), s.material_interface) for s in u.load_asset(at).static_materials if s.material_interface]
    for i, slot in enumerate(mesh.static_materials):
        name = str(slot.material_slot_name) if str(slot.material_slot_name).startswith('GX_') else slot.material_interface.get_name() if slot.material_interface else ''
        if name == 'GX_Glow' and slot.material_interface and short not in kin: wears.setdefault('Glow', slot.material_interface)   # one picture and one material for all that glows (Art/blender/glow.py), not one for each file
        fit = wears.get(name.replace('GX_', '', 1))
        if fit: mesh.set_material(i, fit)
        else: assert not belt, f'{short}: nothing for {name}'   # what glows keeps the importer's
    eal.save_loaded_asset(mesh, False); e = mesh.get_bounds().box_extent
    u.log_warning(f'WW work {short}: {e.x:.0f} x {e.y:.0f} x {e.z:.0f}, {[mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]} triangles, {mesh.get_num_sections(0)} paints{", Nanite" if want else ""}')
u.log_warning(f'WW works import done: {n} models'); assert n == 5 + len(names) + sum(f.stem[3:] in kin for f, _ in files)
