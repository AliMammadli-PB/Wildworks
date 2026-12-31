"""The room a scene of the story is played in (Art/genesis/room) to /Game/Genesis/Room, for FGXRoom (Source/Wildworks/GenesisRoom.cpp):
  <Body>.glb (NigarHere, NigarHair, NigarHairLight, NigarScarf, EliHere, EliShade, RaufHere, RaufCap, RaufHair, RoomProps)  bodies of bones: /Game/Genesis/Room/<Body>. How they move does not come in: the game reads it from Content/Genesis/Stages (Tools/reel.py)
  GX_Room*.glb                                          what stands still: /Game/Genesis/Room/Set/GX_Room*; a file of several meshes (GX_RoomShell, Tools/room_split.py) gives one of each, by its own name
  Art/genesis/stages/<stage>/Props.glb and GX_*.glb     the things that move on another scene's stage, /Game/Genesis/Room/<stage>/Props, and what stands still there, /Game/Genesis/Room/Set/GX_*
Every slot gets an instance of a material by its name: glass, tea (what is poured), strands of hair (Tel), the night and the rain outside (Tools/room_night.py), and all the rest by its four pictures. -wwonly=<name>,<stage>,... brings in these alone; -wwonly=skin only makes the skin's material anew, with -wwskin=... to try other numbers (FLESH); -wwonly=glass only the tea glasses' and the tea's, with -wwglass=... (CUP).
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/room_import.py -unattended -RenderOffscreen -nosound"""
import json, re, struct, sys
import unreal as u
from pathlib import Path
SRC, DEST = Path(__file__).resolve().parents[1] / 'Art/genesis/room', '/Game/Genesis/Room'
BODIES = ('NigarHere', 'NigarHair', 'NigarHairLight', 'NigarScarf', 'EliHere', 'EliShade', 'EliFace', 'RaufHere', 'RaufCap', 'RaufHair', 'RaufNape', 'RaufWet', 'RaufVest', 'IlkinHere', 'EliSick', 'RoomProps', 'Props')
GLASS, WET, OWN = ('Glass', 'KettleGlass', 'Pane', 'Drop', 'Water'), ('Tea', 'Stream'), {'Night': 'night', 'Rain': 'rain', 'Frost': 'frost', 'Line': 'line', 'Steam': 'steam', 'Veil': 'veil', 'Beam': 'beam', 'Layer': 'layer', 'Swell': 'swell'}
LIKE = {'GX_Nigar_buynuz': 'GX_Nigar_goz', 'GX_Rauf_buynuz': 'GX_Rauf_goz'}   # the cornea is what one sees of an eye, and it is no glass here: it wears the picture of the ball that lies a millimetre under it, wet and bulging as it is
LIGHT = 100.   # what shines with 1 in Blender shines with 100 candela a square metre here, as the lamps of GenesisRoom.cpp do
lib, eal, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
reg, sms = u.AssetRegistryHelpers.get_asset_registry(), u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
S, P, G = u.MaterialSamplerType, u.MaterialProperty, '/InterchangeAssets/gltf/Textures'
PLAIN = dict(Colour=f'{G}/T_White_srgb', Shines=f'{G}/T_White_srgb', Normals=f'{G}/T_Generic_N', Shine=f'{G}/T_White_Linear')
only = {x for w in u.SystemLibrary.get_command_line().split() if w.startswith('-wwonly=') for x in w.split('=', 1)[1].split(',')}

def fresh(name):
    at = f'{DEST}/{name}'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))
    else: m = tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    m.set_editor_property('used_with_skeletal_mesh', True); m.set_editor_property('used_with_morph_targets', True)
    def new(kind, x, y, **kw):
        e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y)
        for k, v in kw.items(): e.set_editor_property(k, v)
        return e
    def pin(e, out, p): assert lib.connect_material_property(e, out, p), p
    return m, new, pin
def done(m): lib.recompile_material(m); eal.save_loaded_asset(m, False); return m

def solid(name, cut=False, strand=False):   # Colour, Normals, Shine (occlusion, roughness, metal), Shines by itself; cut: hair on cards, by the picture's alpha; strand: every hair a band of its own
    m, new, pin = fresh(name); m.set_editor_property('used_with_nanite', not cut and not strand); m.set_editor_property('two_sided', True)   # as Blender shows it: a gable of one layer whose face looks outward would let the trees in, and the light through the boards
    pic = lambda n, s, y: new('TextureSampleParameter2D', -800, y, parameter_name=n, texture=u.load_asset(PLAIN[n]), sampler_type=s)
    c, tint, dyed = pic('Colour', S.SAMPLERTYPE_COLOR, 0), new('VectorParameter', -800, -250, parameter_name='Tint', default_value=u.LinearColor(1, 1, 1, 1)), new('Multiply', -450, 0)
    lib.connect_material_expressions(c, 'RGB', dyed, 'A'); lib.connect_material_expressions(tint, '', dyed, 'B'); pin(dyed, '', P.MP_BASE_COLOR)
    if strand: pin(new('ScalarParameter', -300, 300, parameter_name='Rough', default_value=.4), '', P.MP_ROUGHNESS); pin(new('Constant', -300, 360, r=.35), '', P.MP_SPECULAR); return done(m)
    if cut:
        m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED); m.set_editor_property('opacity_mask_clip_value', .4); pin(c, 'A', P.MP_OPACITY_MASK)
        pin(new('Constant', -300, 300, r=.62), '', P.MP_ROUGHNESS); pin(new('Constant', -300, 360, r=.18), '', P.MP_SPECULAR); return done(m)
    pin(pic('Normals', S.SAMPLERTYPE_NORMAL, 300), 'RGB', P.MP_NORMAL); o = pic('Shine', S.SAMPLERTYPE_LINEAR_COLOR, 600)
    rough, metal = new('ScalarParameter', -800, 850, parameter_name='Rough', default_value=1.), new('ScalarParameter', -800, 950, parameter_name='Metal', default_value=1.)
    for k, (out, by, p) in enumerate((('G', rough, P.MP_ROUGHNESS), ('B', metal, P.MP_METALLIC))):
        x = new('Multiply', -300, 600 + 150 * k); lib.connect_material_expressions(o, out, x, 'A'); lib.connect_material_expressions(by, '', x, 'B'); pin(x, '', p)
    pin(o, 'R', P.MP_AMBIENT_OCCLUSION); shines(new, pin, pic('Shines', S.SAMPLERTYPE_COLOR, -700)); return done(m)
def shines(new, pin, picture):   # its picture, times its colour, times Glow (the game turns that down when the current goes)
    light, glow, a, b = new('VectorParameter', -800, -900, parameter_name='Light', default_value=u.LinearColor(1, 1, 1, 1)), new('ScalarParameter', -800, -450, parameter_name='Glow', default_value=0.), new('Multiply', -500, -700), new('Multiply', -300, -600)
    lib.connect_material_expressions(picture, 'RGB' if picture.get_class().get_name().endswith('Parameter2D') else '', a, 'A'); lib.connect_material_expressions(light, '', a, 'B'); lib.connect_material_expressions(a, '', b, 'A'); lib.connect_material_expressions(glow, '', b, 'B'); pin(b, '', P.MP_EMISSIVE_COLOR)
def night(name):   # the sky and the sea round it. Under the horizon the picture flows: two tides of it, each fading out before it has drifted too far
    m, new, pin = fresh(name); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('two_sided', True)
    uv, t, c = new('TextureCoordinate', -2400, 0), new('Time', -2400, 400), new('Custom', -1500, 0, output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, description='tides', code='''
float deep = saturate((UV.y - .503) * 9);
float2 drift = float2(.0035 + .002 * sin(UV.x * 90 + T * .31), .010 * deep) * smoothstep(0, .12, deep);
float2 swell = float2(sin(T * .55 + UV.x * 60 + UV.y * 170), sin(T * .8 + UV.x * 140 - UV.y * 260)) * float2(.0006, .0016) * smoothstep(0, .35, deep);
float a = frac(T * .11), b = frac(a + .5);
float2 dx = ddx(UV), dy = ddy(UV);
float3 one = Tex.SampleGrad(TexSampler, UV + swell + drift * (a - .5), dx, dy).rgb, two = Tex.SampleGrad(TexSampler, UV + swell + drift * (b - .5), dx, dy).rgb;
return lerp(one, two, abs(2 * a - 1));''')
    pic = new('TextureObjectParameter', -2400, 200, parameter_name='Shines', texture=u.load_asset(PLAIN['Shines']), sampler_type=S.SAMPLERTYPE_COLOR); ins = []
    for n in ('UV', 'T', 'Tex'): i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    for e, n in ((uv, 'UV'), (t, 'T'), (pic, 'Tex')): assert lib.connect_material_expressions(e, '', c, n), n
    shines(new, pin, c); return done(m)
def clear(name, colour, opacity, rough, mirror=False):   # seen through: panes and glasses, and what is in them; Stain: tea in the water, of the colour Stained; mirror: what it mirrors is as bright as on black glass, however thin it is (its colour alone goes by the opacity)
    m, new, pin = fresh(name); m.set_editor_property('blend_mode', u.BlendMode.BLEND_ALPHA_COMPOSITE if mirror else u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('two_sided', False)
    m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    edge, more, sum_ = new('Fresnel', -900, 300, exponent=4., base_reflect_fraction=.04), new('Multiply', -650, 300), new('Add', -400, 300)
    for e, x, to in ((edge, more, 'A'), (new('ScalarParameter', -900, 560, parameter_name='Rim', default_value=.45), more, 'B'), (more, sum_, 'A'), (new('ScalarParameter', -650, 560, parameter_name='Body', default_value=opacity), sum_, 'B')): assert lib.connect_material_expressions(e, '', x, to), to   # a glass shows by its edge
    stain, full, thick, mix = new('ScalarParameter', -900, -200, parameter_name='Stain', default_value=0.), new('Multiply', -650, 450, const_b=.55), new('Add', -200, 300), new('LinearInterpolate', -400, 0)
    for e, x, to in ((stain, full, 'A'), (sum_, thick, 'A'), (full, thick, 'B'), (new('Constant3Vector', -900, 0, constant=u.LinearColor(*colour, 1)), mix, 'A'), (new('Constant3Vector', -900, 120, constant=u.LinearColor(.30, .085, .012, 1)), mix, 'B'), (stain, mix, 'Alpha')): assert lib.connect_material_expressions(e, '', x, to), to
    if mirror: dim = new('Multiply', -150, 0); lib.connect_material_expressions(mix, '', dim, 'A'); lib.connect_material_expressions(thick, '', dim, 'B'); mix = dim
    pin(thick, '', P.MP_OPACITY); pin(mix, '', P.MP_BASE_COLOR); pin(new('Constant', -400, 150, r=rough), '', P.MP_ROUGHNESS); pin(new('Constant', -400, 200, r=.55), '', P.MP_SPECULAR); return done(m)
CUP = [float(x) for x in (re.search(r'-wwglass=([\d.,]+)', u.SystemLibrary.get_command_line()) or [0, '.05,.7,.05,2.4,.08'])[1].split(',')]   # everywhere, at its edges, on its lip and its foot, how narrow the edge is, how rough
def drink(name):   # tea: four tenths of what stands behind it, seen through as much of it as lies in the way (Thick: centimetres through its middle), and over that its own colour in the light: nearly black through the middle, amber where it is thin. All of what is behind: the saucer's edge cut it into two teas, dark above and bright below; none: tomato juice. It is lit as a body of tea is, not by which way its side looks (the belly's lower half looks down and was black). Drawn before the glass round it, whose slot comes after
    m, new, pin = fresh(name); m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); m.set_editor_property('tangent_space_normal', False)
    scene, thick, own, n, v = new('SceneColor', -1100, 400), new('ScalarParameter', -1100, 250, parameter_name='Thick', default_value=6.4), new('ScalarParameter', -1100, 150, parameter_name='Own', default_value=1.), new('VertexNormalWS', -1100, 650), new('CameraVectorWS', -1100, 750)
    pin(custom(new, -600, 250, 'float In = saturate(abs(dot(normalize(N), V))); return Scene.rgb * exp(-float3(.20, .52, 1.0) * Thick * lerp(.25, 1., In)) * lerp(.95, .42, Own);', Scene=scene, Thick=thick, Own=own, N=n, V=v), '', P.MP_EMISSIVE_COLOR)
    up = new('VertexInterpolator', -900, 900); assert lib.connect_material_expressions(new('PreSkinnedNormal', -1100, 900), '', up, ''), 'up'   # its own top and bottom are no thin edge: they shone orange
    pin(custom(new, -600, -200, 'float In = max(saturate(abs(dot(normalize(N), V))), smoothstep(.5, .9, abs(Up.z))); return Own * lerp(float3(.15, .040, .008), float3(.032, .0065, .0018), pow(In, .7));', N=n, V=v, Up=up, Own=own), '', P.MP_BASE_COLOR)
    pin(custom(new, -600, 650, 'return normalize(N * .45 + float3(0, 0, 1));', N=n), '', P.MP_NORMAL)
    pin(new('Constant', -400, -50, r=1.), '', P.MP_OPACITY); pin(new('Constant', -400, 450, r=.35), '', P.MP_ROUGHNESS); pin(new('Constant', -400, 520, r=0.), '', P.MP_SPECULAR); return done(m)   # it lies against the glass: the glass has the mirror
def cup(name):   # a tea glass in a hand: seen by its edges, its lip and its foot, which are pale in the light of the room. As thin and black as a pane it was not there, and a red puck hung under her fingers (seen in the game, 31 December)
    m, new, pin = fresh(name); m.set_editor_property('blend_mode', u.BlendMode.BLEND_ALPHA_COMPOSITE); m.set_editor_property('two_sided', False); m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    up = new('VertexInterpolator', -900, 700); assert lib.connect_material_expressions(new('PreSkinnedNormal', -1100, 700), '', up, ''), 'up'   # upright, however she tilts it
    number = lambda n, y, v: new('ScalarParameter', -1100, y, parameter_name=n, default_value=v)
    there = custom(new, -600, 300, 'float In = saturate(abs(dot(normalize(N), V))); return saturate(All + lerp(Edge * pow(1. - In, Sharp), Lip, smoothstep(.45, .85, abs(Up.z)))).xxx;', N=new('VertexNormalWS', -1100, 500), V=new('CameraVectorWS', -1100, 600), Up=up, All=number('All', 0, CUP[0]), Edge=number('Edge', 80, CUP[1]), Lip=number('Lip', 160, CUP[2]), Sharp=number('Sharp', 240, CUP[3]))
    much, pale = new('ComponentMask', -350, 300, r=True, g=False, b=False, a=False), new('Multiply', -350, 0)
    for e, x, to in ((there, much, ''), (there, pale, 'A'), (new('VectorParameter', -600, 0, parameter_name='Pale', default_value=u.LinearColor(.34, .38, .38, 1)), pale, 'B')): assert lib.connect_material_expressions(e, '', x, to), to
    pin(much, '', P.MP_OPACITY); pin(pale, '', P.MP_BASE_COLOR); pin(new('Constant', -350, 150, r=CUP[4]), '', P.MP_ROUGHNESS); pin(new('Constant', -350, 220, r=.8), '', P.MP_SPECULAR); return done(m)
IS_CUP = re.compile(r'(Props|RoomGlass|RoomGlassEmpty|GX_s29)_(2_|Shard_)?Glass$')   # a tea glass, by its instance's name: not a pane, a lamp or a dial
def custom(new, x, y, code, **ins):   # a few lines of its own; ins: what goes in, a node or (node, its pin)
    c = new('Custom', x, y, output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, description='of its own', code=code); names = []
    for n in ins: i = u.CustomInput(); i.set_editor_property('input_name', n); names.append(i)
    c.set_editor_property('inputs', names)
    for n, e in ins.items(): e, out = e if isinstance(e, tuple) else (e, ''); assert lib.connect_material_expressions(e, out, c, n), n
    return c
def picture(f, normal=False, colour=False):   # one that lies beside the bodies by itself (Art/genesis/room/skin): what it says are numbers, but for the colours
    t = u.AssetImportTask(); t.filename, t.destination_path, t.destination_name = str(f), f'{DEST}/Skins', f'T_{f.stem}'; t.automated = t.replace_existing = t.save = True; tools.import_asset_tasks([t]); p = u.load_asset(f'{DEST}/Skins/T_{f.stem}'); assert p, f'{f.name} did not come in'
    p.set_editor_property('srgb', colour); p.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP if normal else u.TextureCompressionSettings.TC_BC7 if colour else u.TextureCompressionSettings.TC_MASKS)
    if normal: p.set_editor_property('flip_green_channel', True)
    p.set_editor_property('virtual_texture_streaming', False); eal.save_loaded_asset(p, False); return p
# the engine's own numbers glowed: lids, nostrils, the chin's underside and the skin between the fingers were red as if lit from within (seen on the computer, 30 December). How far light goes in, how soon it is lost on its way through, and what is left of it
FLESH = [float(x) for x in (re.search(r'-wwskin=([\d.,]+)', u.SystemLibrary.get_command_line()) or [0, '.1,8,.3,.3,.3,.25,.06'])[1].split(',')]   # share of the engine's way, times its loss, tint of what comes through (3), share of the painted softness, added roughness
def flesh(p):
    s = p.get_editor_property('settings'); born = type(s)()   # always from the engine's own, however often this runs
    for k, f in (('mean_free_path_distance', lambda v: v * FLESH[0]), ('scatter_radius', lambda v: v * FLESH[0]), ('extinction_scale', lambda v: v * FLESH[1]), ('transmission_tint_color', lambda v: u.LinearColor(*FLESH[2:5], 1))):
        try: was = born.get_editor_property(k); s.set_editor_property(k, f(was)); u.log_warning(f'WW skin {k}: {was} -> {s.get_editor_property(k)}')
        except Exception as e: u.log_warning(f'WW skin: no {k} ({e})')
    p.set_editor_property('settings', s); eal.save_loaded_asset(p, False)
def skin(name):   # a face and its hands: light goes in and comes out again beside it, as much as Skin says (red; green: how rough, blue: how much it mirrors: Tools/skin_maps.py); the net of pores lies over the big forms
    m, new, pin = fresh(name); at = f'{DEST}/SP_RoomSkin'; m.set_editor_property('two_sided', True); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_SUBSURFACE_PROFILE)
    p = u.load_asset(at) if eal.does_asset_exist(at) else tools.create_asset('SP_RoomSkin', DEST, u.SubsurfaceProfile, u.SubsurfaceProfileFactory()); assert p, 'no profile'; flesh(p); m.set_editor_property('subsurface_profile', p)
    pores = picture(SRC / 'skin/GX_Pores.png', True); pic = lambda n, s, y: new('TextureSampleParameter2D', -1200, y, parameter_name=n, texture=u.load_asset(PLAIN[n]), sampler_type=s)
    c, n, o = pic('Colour', S.SAMPLERTYPE_COLOR, 0), pic('Normals', S.SAMPLERTYPE_NORMAL, 300), pic('Shine', S.SAMPLERTYPE_LINEAR_COLOR, 900); k = new('TextureSampleParameter2D', -1200, 1200, parameter_name='Skin', texture=u.load_asset(PLAIN['Shine']), sampler_type=S.SAMPLERTYPE_LINEAR_COLOR)
    fine, tint, dyed = new('TextureSample', -1200, 600, texture=pores, sampler_type=S.SAMPLERTYPE_NORMAL), new('VectorParameter', -1200, -250, parameter_name='Tint', default_value=u.LinearColor(1, 1, 1, 1)), new('Multiply', -450, 0)
    for e, out, x, to in ((new('TextureCoordinate', -1500, 600, u_tiling=17., v_tiling=17.), '', fine, 'UVs'), (c, 'RGB', dyed, 'A'), (tint, '', dyed, 'B')): assert lib.connect_material_expressions(e, out, x, to), to
    pin(dyed, '', P.MP_BASE_COLOR); pin(custom(new, -600, 400, 'return normalize(float3(N.xy + D.xy * Deep * In, max(N.z, .05)));', N=(n, 'RGB'), D=(fine, 'RGB'), Deep=new('ScalarParameter', -1200, 800, parameter_name='Pores', default_value=.38), In=(k, 'R')), '', P.MP_NORMAL)
    soft, dull = new('Multiply', -600, 1150, const_b=FLESH[5]), new('Add', -600, 1250, const_b=FLESH[6]); lib.connect_material_expressions(k, 'R', soft, 'A'); lib.connect_material_expressions(k, 'G', dull, 'A')
    pin(soft, '', P.MP_OPACITY); pin(dull, '', P.MP_ROUGHNESS); pin(k, 'B', P.MP_SPECULAR); pin(o, 'R', P.MP_AMBIENT_OCCLUSION); return done(m)
def lock(name):   # hair: light runs along every one of them. Its normals are its way from root to tip (Tools/face_in.py), and that is what this kind of light asks for
    m, new, pin = fresh(name); m.set_editor_property('two_sided', True); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_HAIR); m.set_editor_property('tangent_space_normal', False)
    c, tint, dyed = new('TextureSampleParameter2D', -800, 0, parameter_name='Colour', texture=u.load_asset(PLAIN['Colour']), sampler_type=S.SAMPLERTYPE_COLOR), new('VectorParameter', -800, -250, parameter_name='Tint', default_value=u.LinearColor(1, 1, 1, 1)), new('Multiply', -450, 0)
    lib.connect_material_expressions(c, 'RGB', dyed, 'A'); lib.connect_material_expressions(tint, '', dyed, 'B'); pin(dyed, '', P.MP_BASE_COLOR); pin(new('VertexNormalWS', -450, 500), '', P.MP_NORMAL); pin(new('ScalarParameter', -300, 300, parameter_name='Rough', default_value=.36), '', P.MP_ROUGHNESS)
    pin(new('ScalarParameter', -300, 380, parameter_name='Mirrors', default_value=.5), '', P.MP_SPECULAR); pin(new('ScalarParameter', -300, 460, parameter_name='Scatter', default_value=.3), '', P.MP_METALLIC); return done(m)   # what is metal elsewhere is, in hair, how much light goes from one to the next
def shade(name):   # what the lids and the lashes throw on an eye: no body, only less light
    m, new, pin = fresh(name); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('two_sided', True)
    pin(new('TextureSampleParameter2D', -800, 0, parameter_name='Colour', texture=u.load_asset(PLAIN['Colour']), sampler_type=S.SAMPLERTYPE_COLOR), 'A', P.MP_OPACITY); pin(new('Constant3Vector', -400, -250, constant=u.LinearColor(0, 0, 0, 1)), '', P.MP_EMISSIVE_COLOR); return done(m)
def frost(name):   # glass one sees no face through: what stands behind is smeared, the more the farther it is from the glass; a palm laid against it is sharp
    m, new, pin = fresh(name); m.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('translucency_lighting_mode', u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); many = 16
    far, near, blur = new('SceneDepth', -2400, 0), new('PixelDepth', -2400, 200), new('ScalarParameter', -2400, 400, parameter_name='Blur', default_value=.11)
    wide = custom(new, -2000, 100, 'float r = clamp(Blur * max(Far - Near, 0) / max(Far, 1) * View.ViewToClip[0][0] * .5, .0008, .05); return float3(r, r, 0);', Far=far, Near=near, Blur=blur); taps = {}
    for k in range(many):
        at = custom(new, -1500, 160 * k, f'float a = 2.39996 * {k} + 6.2831853 * InterleavedGradientNoise(Parameters.SvPosition.xy, View.StateFrameIndexMod8); float r = sqrt(({k} + .5) / {many}) * Wide.x; return float3(cos(a) * r, sin(a) * r * View.ViewSizeAndInvSize.x * View.ViewSizeAndInvSize.w, 0);', Wide=wide)
        two, tap = new('ComponentMask', -1200, 160 * k, r=True, g=True, b=False, a=False), new('SceneColor', -1000, 160 * k, input_mode=u.MaterialSceneAttributeInputMode.OFFSET_FRACTION)
        for e, x in ((at, two), (two, tap)): assert lib.connect_material_expressions(e, '', x, ''), k
        taps[f'S{k}'] = tap
    seen = custom(new, -500, 600, 'return (' + ' + '.join(f'S{k}.rgb' for k in range(many)) + f') / {many} * float3(.80, .90, .85);', **taps)
    pin(seen, '', P.MP_EMISSIVE_COLOR); pin(new('Constant', -400, -50, r=1.), '', P.MP_OPACITY); pin(new('Constant3Vector', -400, -250, constant=u.LinearColor(.02, .024, .022, 1)), '', P.MP_BASE_COLOR); pin(new('Constant', -400, 450, r=.42), '', P.MP_ROUGHNESS); pin(new('Constant', -400, 520, r=.35), '', P.MP_SPECULAR); return done(m)
def line(name):   # the line on the old screen: twice in three hands' breadth a heart's beat, going to the left (the film's own numbers, sehne-19)
    m, new, pin = fresh(name); pin(new('Constant3Vector', -400, -250, constant=u.LinearColor(.004, .012, .006, 1)), '', P.MP_BASE_COLOR); pin(new('Constant', -400, 450, r=.12), '', P.MP_ROUGHNESS)
    c = custom(new, -900, 0, 'float t = frac(UV.x * 3 + T * .9), y = 1 - UV.y; float beat = .34 * max(0, 1 - abs(t - .5) / .035) - .16 * max(0, 1 - abs(t - .58) / .035) + .05 * max(0, 1 - abs(t - .3) / .07); float is = pow(max(0, 1 - abs(y - .5 - beat) / .03), 1.5); return is.xxx;', UV=new('TextureCoordinate', -1300, 0), T=new('Time', -1300, 200))
    shines(new, pin, c); return done(m)
def bright(name, code, **more):   # light in the air and no body: it is added to what stands behind. Light and Glow as with all that shines
    m, new, pin = fresh(name); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE); m.set_editor_property('two_sided', True)
    shines(new, pin, custom(new, -1100, -700, code, UV=new('TextureCoordinate', -1500, -700), T=new('Time', -1500, -500), **{n: new(e, -1500, -300 + 150 * i) for i, (n, e) in enumerate(more.items())})); pin(new('Constant', -400, -50, r=1.), '', P.MP_OPACITY); return done(m)
def swell(name):   # black water in a room: a clear mirror that is never quite at rest. No picture; the waves come from where it is, so the water may rise and they stay
    m, new, pin = fresh(name); m.set_editor_property('tangent_space_normal', False)
    n = custom(new, -900, 300, 'float2 p = WSDemote(P).xy * .01, s = 0; float2 d[5] = {float2(.9, .44), float2(-.62, .78), float2(.2, -.98), float2(-.97, -.25), float2(.55, .83)}; float k[5] = {9, 14, 21, 31, 47}, a[5] = {.022, .020, .016, .012, .008}; for (int i = 0; i < 5; i++) { float f = dot(d[i], p) * k[i] + 1.7 * sin(dot(d[(i + 2) % 5], p) * 3.1 + T * .3 + i) - T * sqrt(k[i] * 2.4); s += d[i] * a[i] * cos(f); } return normalize(float3(-s, 1));', P=new('WorldPosition', -1300, 250), T=new('Time', -1300, 400))
    pin(new('Constant3Vector', -400, -250, constant=u.LinearColor(.003, .005, .005, 1)), '', P.MP_BASE_COLOR); pin(new('Constant', -400, 450, r=.04), '', P.MP_ROUGHNESS); pin(new('Constant', -400, 520, r=.27), '', P.MP_SPECULAR); pin(n, '', P.MP_NORMAL); return done(m)
def layer(name):   # a picture of light laid on glass: what is black in it is not there
    m, new, pin = fresh(name); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT); m.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE); m.set_editor_property('two_sided', True)
    shines(new, pin, new('TextureSampleParameter2D', -1100, -700, parameter_name='Shines', texture=u.load_asset(PLAIN['Shines']), sampler_type=S.SAMPLERTYPE_COLOR)); pin(new('Constant', -400, -50, r=1.), '', P.MP_OPACITY); return done(m)
BEAM = 'return (pow(saturate(abs(dot(N, V))) + 1e-4, .45) * pow(saturate(UV.y) + 1e-4, 1.5) * .85).xxx;'   # a lighthouse's: shells one in the other, thin where one looks along them, weaker the farther (the film's own numbers, sehne-23)
STEAM = '''float h = 1 - UV.y, x = UV.x - .5, s = 0;
for (int i = 0; i < 4; i++)
{
    float p = i * 2.4 + 1.3, w = smoothstep(0, .7, h);
    float mid = (i - 1.5) * .045 + w * (.085 * sin(h * 6.5 - T * 1.25 + p) + .045 * sin(h * 15 - T * 2.3 + p * 2.7) + .02 * sin(h * 33 - T * 3.7 + p * 5));
    float wide = lerp(.022, .105, pow(h, .8)) * (1 + .35 * sin(h * 9 - T * 1.7 + p * 3.1));
    float d = (x - mid) / wide;
    s += exp(-d * d) * (.55 + .45 * sin(h * 12 - T * 2.6 + p * 1.9)) * (.55 + .45 * sin(h * 5 - T * .9 + p));
}
s *= smoothstep(0, .05, h) * pow(saturate(1 - h), 1.4) * smoothstep(.5, .38, abs(x)) * .8;
return s.xxx;'''   # four threads of warm air over a glass, thinner and wider the higher they come
RAIN = '''float lit = floor(UV.x) / 15, across = frac(UV.x), y = UV.y;
float s = sin(across * 3.14159);
return (lit * lit * s * s * smoothstep(0, .45, y) * smoothstep(1, .5, y)).xxx;'''   # a streak: soft at its edges and its ends, as bright as the light of the room makes it there (Tools/room_night.py)
mothers = {}
def mother(k):
    if k not in mothers: mothers[k] = dict(solid=lambda: solid('M_Room'), skin=lambda: skin('M_RoomSkin'), lock=lambda: lock('M_RoomLock'), shade=lambda: shade('M_RoomShade'), tear=lambda: clear('M_RoomTear', (.01, .01, .01), .02, .05, True), hair=lambda: solid('M_RoomHair', True), glass=lambda: clear('M_RoomGlass', (.16, .18, .18), .05, .04), tumbler=lambda: clear('M_RoomTumbler', (.02, .02, .02), .05, .04, True), cup=lambda: cup('M_RoomCup'), wet=lambda: drink('M_RoomTea'), strand=lambda: solid('M_RoomStrand', strand=True), night=lambda: night('M_RoomNight'), frost=lambda: frost('M_RoomFrost'), line=lambda: line('M_RoomLine'), steam=lambda: bright('M_RoomSteam', STEAM), veil=lambda: bright('M_RoomVeil', 'return float3(1, 1, 1);'), beam=lambda: bright('M_RoomBeam', BEAM, N='VertexNormalWS', V='CameraVectorWS'), layer=lambda: layer('M_RoomLayer'), swell=lambda: swell('M_RoomSwell'), rain=lambda: bright('M_RoomRain', RAIN))[k]()
    return mothers[k]

def read(f):   # which pictures each slot has: the importer names them after themselves, so the file is asked
    b = f.read_bytes(); j = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); im = lambda t: j['images'][j['textures'][t['index']]['source']].get('name') if t else None; out = {}
    for m in j.get('materials', ()):
        p = m.get('pbrMetallicRoughness', {})
        out[re.sub(r'\.\d+$', '', m['name'])] = dict(Colour=im(p.get('baseColorTexture')), Normals=im(m.get('normalTexture')), Shine=im(p.get('metallicRoughnessTexture')), Shines=im(m.get('emissiveTexture')), light=m.get('emissiveFactor', [0, 0, 0]),
                              glow=m.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1.) * LIGHT * any(m.get('emissiveFactor', ())), tint=p.get('baseColorFactor', [1, 1, 1, 1]), rough=p.get('roughnessFactor', 1.), metal=p.get('metallicFactor', 1.),
                              cut=m.get('alphaMode') in ('MASK', 'BLEND'))
    return out, {k for m in j['meshes'] for k in m.get('extras', {}).get('targetNames', ())}, [n['name'] for n in j['nodes'] if 'mesh' in n]

def dress(short, slots, info, pics):   # an instance for every slot
    for s in slots:
        old = s.get_editor_property('material_interface'); word = f'{s.get_editor_property("material_slot_name")} {old.get_name() if old else ""}'
        key = max((k for k in info if k in word), key=len, default=None); assert key, f'{short}: a slot nobody knows: {word}, not among {list(info)}'
        slot, key = key, LIKE.get(key, key)
        i, plain = info[key], key.split('_')[-1]; kin = OWN[plain] if plain in OWN else 'tumbler' if plain == 'Glass' else 'glass' if plain in GLASS else 'wet' if plain in WET else 'shade' if plain == 'gozkolge' else 'tear' if plain == 'yas' else 'lock' if plain == 'Tel' and short.startswith(('NigarHair', 'Rauf')) else 'strand' if plain == 'Tel' or key == 'GX_IlkinBas_opacity' else 'hair' if i['cut'] else 'solid'; own = SRC / f'skin/{short}_{key}.png'
        if kin == 'solid' and own.exists(): kin = 'skin'
        at = f'{DEST}/Skins'; name = f'MI_{short}_{slot}'; x = u.load_asset(f'{at}/{name}') if eal.does_asset_exist(f'{at}/{name}') else tools.create_asset(name, at, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        kin = 'cup' if kin == 'tumbler' and IS_CUP.search(name) else kin; lib.set_material_instance_parent(x, mother(kin))
        if kin in ('solid', 'skin', 'hair', 'strand', 'lock', 'shade', 'night', 'line', 'steam', 'veil', 'beam', 'layer'):
            if kin in ('solid', 'skin', 'hair', 'strand', 'lock'): lib.set_material_instance_vector_parameter_value(x, 'Tint', u.LinearColor(*i['tint'][:3], 1))
            if kin == 'skin': lib.set_material_instance_texture_parameter_value(x, 'Skin', picture(own)); finer = own.with_name(f'{own.stem}_N.png').exists() or slot != key or plain == 'goz'; lib.set_material_instance_scalar_parameter_value(x, 'Pores', 0. if finer else .38)   # who has pores painted needs none laid over
            if kin not in ('skin', 'hair', 'strand', 'lock', 'shade'): lib.set_material_instance_vector_parameter_value(x, 'Light', u.LinearColor(*i['light'], 1)); lib.set_material_instance_scalar_parameter_value(x, 'Glow', i['glow'])
            for k in dict(skin=('Colour', 'Normals', 'Shine'), hair=('Colour',), strand=('Colour',), lock=('Colour',), shade=('Colour',), night=('Shines',), line=(), steam=(), veil=(), beam=(), layer=('Shines',)).get(kin, ('Colour', 'Normals', 'Shine', 'Shines')):
                if not i[k]: continue
                painted = own.with_name(f'{own.stem}_{k[0]}.png')   # beside the body as it was painted, not pressed
                if kin == 'skin' and k != 'Shine' and painted.exists(): lib.set_material_instance_texture_parameter_value(x, k, picture(painted, k == 'Normals', k == 'Colour')); continue
                p = pics.get(i[k]) or next((a for q, a in sorted(pics.items()) if i[k] in q), None); assert p, f'{i[k]} not among {sorted(pics)}'
                p.set_editor_property('srgb', k in ('Colour', 'Shines')); p.set_editor_property('compression_settings', dict(Colour=u.TextureCompressionSettings.TC_DEFAULT, Shines=u.TextureCompressionSettings.TC_BC7 if kin in ('night', 'layer') else u.TextureCompressionSettings.TC_DEFAULT, Normals=u.TextureCompressionSettings.TC_NORMALMAP, Shine=u.TextureCompressionSettings.TC_MASKS)[k])
                if k == 'Normals': p.set_editor_property('flip_green_channel', True)   # glTF has them for OpenGL
                if kin == 'hair': p.set_editor_property('do_scale_mips_for_alpha_coverage', True); p.set_editor_property('alpha_coverage_thresholds', u.Vector4(0, 0, 0, .4))
                p.set_editor_property('virtual_texture_streaming', False); eal.save_loaded_asset(p, False); lib.set_material_instance_texture_parameter_value(x, k, p)
            if kin in ('strand', 'lock'): lib.set_material_instance_scalar_parameter_value(x, 'Rough', i['rough'])
            if kin == 'solid':
                for k, v in (('Rough', i['rough']), ('Metal', i['metal'] if i['Shine'] or i['metal'] < 1 else 0.)): lib.set_material_instance_scalar_parameter_value(x, k, v)
        if kin == 'rain': lib.set_material_instance_vector_parameter_value(x, 'Light', u.LinearColor(1, .93, .84, 1)); lib.set_material_instance_scalar_parameter_value(x, 'Glow', 11.)   # 60 is white here (ev -5.9)
        if kin == 'lock' and short.startswith('Rauf'): lib.set_material_instance_scalar_parameter_value(x, 'Rough', .5); lib.set_material_instance_scalar_parameter_value(x, 'Mirrors', .35)   # cut short it stands up: smoother, his crown is a white spot
        if kin == 'lock' and short.startswith('Rauf'): lib.set_material_instance_scalar_parameter_value(x, 'Scatter', .04); lib.set_material_instance_scalar_parameter_value(x, 'Mirrors', .08); lib.set_material_instance_vector_parameter_value(x, 'Tint', u.LinearColor(.7, .7, .72, 1))   # as dark as his brows and his beard: in the game his crown came out twice as light as the design's, a brown cap over dark temples
        for k, v in dict(Glass=(('Rim', .85), ('Body', .07)), Stream=(('Thick', .9), ('Own', .3)), yas=(('Rim', .12),)).get(plain, ()): lib.set_material_instance_scalar_parameter_value(x, k, v)   # a drinking glass is looked at from near; a stream is thin: one sees through it (it was orange paint)
        lib.update_material_instance(x); eal.save_loaded_asset(x, False); s.set_editor_property('material_interface', x)
    return slots

n = 0
for f in sorted(SRC.glob('*.glb')) + sorted((SRC.parent / 'stages').glob('*/*.glb')):
    name = f.stem.removeprefix('GX_') if f.stem.removeprefix('GX_') in BODIES else f.stem; stage = f'{f.parent.name}/' if f.parent != SRC else ''; body = name in BODIES
    if only and not only & {name, stage + name, stage.strip('/')}: continue
    if body: name = stage + name
    assert f.stat().st_size > 1000, f'{f.name} is only a pointer: git lfs pull'
    info, shapes, parts = read(f); raw = f'{DEST}/Raw/{name}'; parts = [name] if body or len(parts) < 2 else parts
    clips = [str(d.package_name) for d in reg.get_assets_by_path(DEST, recursive=False) if body and str(d.asset_name).startswith(f'{name}_')]   # of the time when they came in too
    for old in ([f'{DEST}/{name}'] if body else [f'{DEST}/Set/{p}' for p in parts]) + clips:
        assert not eal.does_asset_exist(old) or eal.delete_asset(old), f'{old} does not go: close the editor, take Content/Genesis/Room away (this script makes all of it) and run again'
        left = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir())) / f'{old.removeprefix("/Game/")}.uasset'
        if left.exists(): left.unlink(); reg.scan_paths_synchronous([DEST], True)
    if eal.does_directory_exist(raw): eal.delete_directory(raw)
    t = u.AssetImportTask(); t.filename, t.destination_path = str(f), raw; t.automated = t.replace_existing = t.save = True; tools.import_asset_tasks([t])
    got = [d.get_asset() for d in reg.get_assets_by_path(raw, recursive=True)]; pics = {a.get_name(): a for a in got if isinstance(a, u.Texture2D)}
    meshes = {a.get_name(): a for a in got if isinstance(a, u.SkeletalMesh if body else u.StaticMesh)}; assert len(meshes) == len(parts), f'{name}: {len(parts)} meshes in the file, came {sorted(meshes)}'
    for part in parts:
        mesh = meshes[part] if len(parts) > 1 else next(iter(meshes.values())); kind = 'materials' if body else 'static_materials'; mesh.set_editor_property(kind, dress(name.replace('/', '_'), list(mesh.get_editor_property(kind)), info, pics))
        if not body:
            for k, m in enumerate(mesh.get_editor_property(kind)):   # the light of a lamp hangs inside its bulb and its glass: they throw no shadow, or the room is dark
                if str(m.get_editor_property('material_interface').get_name()).split('_')[-1] in GLASS + WET + ('Bulb', 'Frost'):
                    for i in range(mesh.get_num_sections(0)):
                        if sms.get_lod_material_slot(mesh, 0, i) == k: sms.enable_section_cast_shadow(mesh, False, 0, i)
            sms.remove_collisions(mesh); s = sms.get_nanite_settings(mesh); s.enabled = mesh.get_num_triangles(0) > 3000 and not any(w in k for k in info for w in GLASS + WET + tuple(OWN)); sms.set_nanite_settings(mesh, s, apply_changes=True)
        eal.save_loaded_asset(mesh, False); assert eal.rename_asset(mesh.get_path_name(), f'{DEST}/{part}' if body else f'{DEST}/Set/{part}'); e, c = mesh.get_bounds().box_extent, mesh.get_bounds().origin
        u.log_warning(f'WW room {part}: {2 * e.x:.0f} x {2 * e.y:.0f} x {2 * e.z:.0f} cm about ({c.x:.0f}, {c.y:.0f}, {c.z:.0f})')
    if body: has = {str(m) for m in mesh.get_all_morph_target_names()}; assert shapes - has <= {'dart'}, f'{name}: no shapes {sorted(shapes - has)[:9]} among {len(has)}'
    n += 1; u.log_warning(f'WW room {name}: slots {sorted(info)}, {len(shapes)} shapes')
if 'skin' in only: mother('skin')
if 'glass' in only:
    mother('wet')
    for d in reg.get_assets_by_path(f'{DEST}/Skins', recursive=False):
        if IS_CUP.search(str(d.asset_name)): x = d.get_asset(); lib.set_material_instance_parent(x, mother('cup')); lib.update_material_instance(x); eal.save_loaded_asset(x, False); n += 1; u.log_warning(f'WW room glass: {d.asset_name}')
u.log_warning(f'WW room import done: {n}')
