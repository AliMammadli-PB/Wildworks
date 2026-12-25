"""Leaves, needles and bark of the found plants on plain materials of our own. Until 0.9.3 build 2 they stood on the glTF importer's master:
no light came through a leaf (nearly black against the sky), a leaf before the eye filled the view, and the palm's trunk was drawn in the
engine's grey grid, as was a crown for a moment after its tree was felled.
  M_FoundLeaf    one picture; light comes through; thins out from 80 to 20 cm before the eye (not in the shadow, nor for the rays)
  M_FoundFern    the same with normals and roughness: the undergrowth
  M_FoundCard    M_FoundLeaf cut out by its picture's alpha: the leaves that are flat cards with a picture of a leaf on them (the leaf and the berry
                 one picks up, the greenhouse's crops). The importer's master has no mask at all and painted the empty part of the card black
  M_FoundBark    picture, normals, roughness; opaque. Tools/notch_fx.py makes the axe's twin of it. Nearer than five metres it has a grain of its
                 own (Material Maker, Tools/detail_maps.py): the scans lie 1.1 m high on a trunk, a millimetre to a pixel. FINE says how close and how strong on which
  M_Default_Wind the bushes, ferns and fir twigs of /Game/Props: the same thinning laid over the mask they have; their light is left as it was
The low patches (M_GroundCover) keep no mask: they reach the knee, and a mask on every blade of the ground would be dear.
All instances of one stand on one set of shaders: no switches, so nothing is left to be built the first time a tree falls.
Run after found_import.py and found_skins.py, and ALWAYS run notch_fx.py after it: the twins of the bark still hang on the old master.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/leaf_skins.py -unattended -RenderOffscreen -nosound
Writes: Content/Materials/M_Default_Wind and Content/Genesis/Found (Base, the plants' Materials, and a texture only if its flags were wrong). Look for "WWL" in the log; "WWL BAD" is a fault.
  -wwnofinebark   the bark without its fine relief, as it was up to build 8
  -wwbarktrial    changes nothing: builds the bark's fine relief on a material of its own, one cause left out at a time, writes "WWL trial" for each, and throws it away"""
import sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import detail_import
eal, lib, tools, reg = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools(), u.AssetRegistryHelpers.get_asset_registry()
FOUND = '/Game/Genesis/Found'; BASE = FOUND + '/Base'; GLTF = '/InterchangeAssets/gltf/Textures'
P, S, T = u.MaterialProperty, u.MaterialSamplerType, u.TextureCompressionSettings
WHITE, FLAT, PLAIN = f'{GLTF}/T_White_srgb', f'{GLTF}/T_Generic_N', f'{GLTF}/T_White_Linear'
bad = []
def fault(s): bad.append(s); u.log_error(f'WWL BAD {s}')

def sort(t):   # how a material has to read this picture
    c = t.get_editor_property('compression_settings')
    return S.SAMPLERTYPE_NORMAL if c == T.TC_NORMALMAP else S.SAMPLERTYPE_MASKS if c == T.TC_MASKS else S.SAMPLERTYPE_COLOR if t.get_editor_property('srgb') else S.SAMPLERTYPE_LINEAR_COLOR
KINDS = dict(BaseColorTexture=(WHITE, S.SAMPLERTYPE_COLOR), NormalTexture=(FLAT, S.SAMPLERTYPE_NORMAL), MetallicRoughnessTexture=(PLAIN, S.SAMPLERTYPE_LINEAR_COLOR))

def new(m, kind, x, y, **kw):
    e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y); assert e, kind
    for k, v in kw.items(): e.set_editor_property(k, v)
    return e
def wire(a, out, b, into): assert lib.connect_material_expressions(a, out, b, into), f'{a.get_name()} to {b.get_name()}.{into}'
def pin(a, out, p): assert lib.connect_material_property(a, out, p), str(p)
def built(m):
    errors = lib.recompile_material(m)   # 5.x: the compiler's messages, none if all is well
    if m.get_name() == TRIAL: MESSAGES[:] = [str(e) for e in errors or ()]; return not errors   # never saved
    if errors and TRIES.get(m.get_name(), 0) > 1: u.log_warning(f'WWL {m.get_name()} refused, {len(errors)} messages, the first: {str(errors[0])[:400]}'); return False   # master() has a plainer one; this is not saved
    for e in errors or (): fault(f'{m.get_name()}: {e}')
    eal.save_loaded_asset(m, False); return not errors

TRIAL, MESSAGES = 'M_BarkTrial', []
MARK = 'WWL near'; CLIP = .3333
def thin(m, x=-900, y=1200):   # the mask: whole from 80 cm on, gone at 20. Laid over the mask that is there, if there is one
    was, out = lib.get_material_property_input_node(m, P.MP_OPACITY_MASK), lib.get_material_property_input_node_output_name(m, P.MP_OPACITY_MASK)
    if was and str(was.get_editor_property('desc')) == MARK: return False   # done on an earlier run
    def code(text, names, x, y):
        c = new(m, 'Custom', x, y, code=text, output_type=u.CustomMaterialOutputType.CMOT_FLOAT1); ins = []
        for n in names: i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
        c.set_editor_property('inputs', ins); return c
    # -.2 .. 1: the dither adds up to a half to what it is given, so at 0 one leaf's pixel in six would still stand
    near = code('return saturate((D-20)/60)*1.2-.2;', ['D'], x, y); wire(new(m, 'PixelDepth', x - 250, y), '', near, 'D')
    dots = new(m, 'MaterialFunctionCall', x + 250, y); assert dots.set_material_function(u.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA'))
    wire(near, '', dots, str(lib.get_material_expression_input_names(dots)[0]))   # Alpha Threshold
    whole = new(m, 'Constant', x + 250, y + 200, r=1.)
    shade = new(m, 'ShadowReplace', x + 550, y); wire(dots, '', shade, 'Default'); wire(whole, '', shade, 'Shadow')   # the shadow keeps every leaf, or it would flicker with each step
    rays = new(m, 'RayTracingQualitySwitch', x + 800, y); names = [str(n) for n in lib.get_material_expression_input_names(rays)]
    wire(shade, '', rays, names[0]); wire(whole, '', rays, names[1])
    gate = code('return N<.3333?0:M;', ['N', 'M'], x + 1050, y); gate.set_editor_property('desc', MARK); wire(rays, '', gate, 'N')
    if was: wire(was, out, gate, 'M')
    else: wire(whole, '', gate, 'M'); m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED); m.set_editor_property('opacity_mask_clip_value', .3333)
    pin(gate, '', P.MP_OPACITY_MASK); return True

def master(name, leaf, rough, card=False, fine=(), without=(), depth=True, guard=True):   # fine: into which of colour, normal and roughness the trunk's fine relief goes
    at = f'{BASE}/{name}'
    if eal.does_asset_exist(at): lib.delete_all_material_expressions(m := u.load_asset(at))   # the same asset again: its instances stay on it
    else: m = tools.create_asset(name, BASE, u.Material, u.MaterialFactoryNew())
    for k in ('nanite', 'instanced_static_meshes', 'voxels', 'static_lighting'): m.set_editor_property('used_with_' + k, k not in without)
    def pic(what, y): d = u.load_asset(KINDS[what][0]); assert d, KINDS[what][0]; return new(m, 'TextureSampleParameter2D', -900, y, parameter_name=what, texture=d, sampler_type=KINDS[what][1])
    c, f, tone = pic('BaseColorTexture', 0), new(m, 'VectorParameter', -900, 250, parameter_name='BaseColorFactor', default_value=u.LinearColor(1, 1, 1, 1)), new(m, 'Multiply', -600, 0)
    wire(c, 'RGB', tone, 'A'); wire(f, 'RGB', tone, 'B'); pin(tone, '', P.MP_BASE_COLOR)
    r = new(m, 'ScalarParameter', -900, 450, parameter_name='RoughnessFactor', default_value=.8)
    if rough:
        pin(pic('NormalTexture', 600), 'RGB', P.MP_NORMAL); o = pic('MetallicRoughnessTexture', 850); by = new(m, 'Multiply', -600, 500)
        wire(o, 'G', by, 'A'); wire(r, '', by, 'B'); pin(by, '', P.MP_ROUGHNESS)
    else: pin(r, '', P.MP_ROUGHNESS)
    if fine:   # the trunk's fine relief: between what is there and what goes out, by the trunk's own mapping, so that it falls with the tree
        # Plain nodes only. As Custom nodes that hand over a float3 it did not compile (25 December 2026): "Instructions must be of an allowed type" in FNaniteVertexFactory with the light map policies.
        # That is a fault of the engine with materials for voxels and static lighting at once, UE-403591: it reads past the end of Verts for the voxels' light map. Plain nodes alone did not cure it
        def do(kind, x, y, a, b=None, /, **kw):   # a, b: (node, its output)
            e = new(m, kind, x, y, **kw); wire(*a, e, 'A' if kind in ('Add', 'Multiply', 'Subtract', 'AppendVector') else '')
            if b: wire(*b, e, 'B')
            return e, ''
        number = lambda name, v, y: (new(m, 'ScalarParameter', -2100, y, parameter_name=name, default_value=v), '')
        at = do('Multiply', -1650, 1300, (new(m, 'TextureCoordinate', -1900, 1300), ''), do('AppendVector', -1900, 1450, number('FineAcross', 2., 1400), number('FineUp', 2., 1500)))
        d = new(m, 'TextureSample', -1450, 1300, texture=detail_import.picture('rock'), sampler_type=S.SAMPLERTYPE_LINEAR_COLOR); wire(*at, d, 'UVs')
        near = do('Saturate', -1450, 1700, do('Add', -1650, 1700, do('Multiply', -1850, 1700, (new(m, 'PixelDepth', -2100, 1700), ''), const_b=-1 / 420), const_b=1.3)) if depth else (new(m, 'Constant', -1450, 1700, r=1.), '')   # 1 at arm's length, 0 five and a half metres off
        near = do('Multiply', -1250, 1700, near, number('Fine', .45, 1800))
        if guard:   # none of it in the shaders for baked light, the only ones that break: with nought here the compiler is left with the plain bark, which it takes. No light is baked in this game, so they are never drawn
            c = detail_import.code(m, '#if HQ_TEXTURE_LIGHTMAP || LQ_TEXTURE_LIGHTMAP\nreturn 0;\n#else\nreturn W;\n#endif', u.CustomMaterialOutputType.CMOT_FLOAT1, ['W'], -1050, 1850); wire(*near, c, 'W'); near = c, ''
        part = lambda out, much, y: do('Multiply', -850, y, do('Multiply', -1050, y, do('Subtract', -1250, y, (d, out), const_b=.5), const_b=much), near)   # what a channel says about its middle, by how near the eye is
        was = lambda p: (lib.get_material_property_input_node(m, p), str(lib.get_material_property_input_node_output_name(m, p)))
        if 'colour' in fine: pin(*do('Multiply', -250, 0, was(P.MP_BASE_COLOR), do('Add', -650, 1300, part('B', 1.3, 1300), const_b=1.)), P.MP_BASE_COLOR)
        if 'rough' in fine: pin(*do('Saturate', -100, 500, do('Add', -250, 500, was(P.MP_ROUGHNESS), part('A', .4, 1500))), P.MP_ROUGHNESS)
        if 'normal' in fine:   # its length does not matter, the engine makes it one
            n = was(P.MP_NORMAL); flat, up = do('ComponentMask', -450, 600, n, r=True, g=True, b=False, a=False), do('ComponentMask', -450, 750, n, r=False, g=False, b=True, a=False)
            lean = do('AppendVector', -650, 900, part('R', 2., 900), part('G', 2., 1050)); pin(*do('AppendVector', -100, 600, do('Add', -250, 600, flat, lean), up), P.MP_NORMAL)
    if leaf:
        m.set_editor_property('two_sided', True); m.set_editor_property('shading_model', u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
        pin(new(m, 'Constant', -300, 220, r=.3), '', P.MP_SPECULAR)
        through, by = new(m, 'VectorParameter', -600, 250, parameter_name='Through', default_value=u.LinearColor(.6, .62, .28, 1)), new(m, 'Multiply', -300, 300)
        wire(tone, '', by, 'A'); wire(through, 'RGB', by, 'B'); pin(by, '', P.MP_SUBSURFACE_COLOR)
        if card: pin(c, 'A', P.MP_OPACITY_MASK); m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED); m.set_editor_property('opacity_mask_clip_value', CLIP)   # thin() lays itself over it
        thin(m)
    good = built(m); return m if good or not fine else None

TRIES = {}
def bark():   # with all of the fine relief; if the compiler refuses that, without its colour, without its normal, and at last the bark as it was before
    ways = [()] if '-wwnofinebark' in u.SystemLibrary.get_command_line().lower() else [('colour', 'normal', 'rough'), ('normal', 'rough'), ('colour', 'rough'), ()]
    for k, fine in enumerate(ways):
        TRIES['M_FoundBark'] = len(ways) - k; m = master('M_FoundBark', False, True, fine=fine)
        if m: u.log_warning(f'WWL M_FoundBark: fine relief in {", ".join(fine) or "nothing, the plain bark"}'); return m
def trial():
    all3 = ('colour', 'normal', 'rough')
    for what, kw in (('the plain bark, has to pass', {}), ('all of it as it was, has to be refused', dict(fine=all3, guard=False)), ('all of it, but not in the shaders for baked light', dict(fine=all3)), ('without voxels', dict(fine=all3, guard=False, without=('voxels',))), ('without static lighting', dict(fine=all3, guard=False, without=('static_lighting',))),
                     ('without the distance to the eye', dict(fine=all3, guard=False, depth=False)), ('colour alone', dict(fine=('colour',), guard=False)), ('normal alone', dict(fine=('normal',), guard=False)), ('roughness alone', dict(fine=('rough',), guard=False))):
        master(TRIAL, False, True, **kw)
        u.log_warning(f'WWL trial, {what}: {"passed" if not MESSAGES else f"refused, {len(MESSAGES)} messages"}')
        for e in dict.fromkeys(MESSAGES): u.log_warning(f'WWL trial    {e[:600]}')
    eal.delete_asset(f'{BASE}/{TRIAL}'); u.log_warning('WWL trial done, nothing was changed')
if '-wwbarktrial' in u.SystemLibrary.get_command_line().lower(): trial(); sys.exit()
LEAF, FERN, BARK, CARD = master('M_FoundLeaf', True, False), master('M_FoundFern', True, True), bark(), master('M_FoundCard', True, False, True)
# whose name says what, first match wins; for leaves also how much of the light comes through, and in what colour
RULES = (('undergrowth', FERN, (.55, .58, .26)), ('treesnow', LEAF, (.5, .52, .56)), ('palmrib', LEAF, (.12, .12, .06)), ('reedhead', LEAF, (.2, .17, .1)),
         ('needles', LEAF, (.42, .46, .22)), ('treeleaf', LEAF, (.62, .65, .28)), ('treeblade', LEAF, (.6, .62, .28)), ('reed', LEAF, (.5, .5, .24)), ('sedge', LEAF, (.5, .5, .24)), ('meadow', LEAF, (.5, .52, .24)),
         ('bark', BARK, None), ('trunk', BARK, None), ('wildwood', BARK, None))
# Of the fine relief: how many of it to one repeat of the trunk's own picture, across and up, and how strong. The first that fits; the rest 2, 2, .45. Measured on the models:
# the trees' bark lies 1.1 m high and .5 to 1.3 m wide, the pines' scanned trunks 2.1 m, the spruces' .7 m. Smooth barks get little of it; young trees and dead wood, whose pictures are fine enough, none
FINE = (('firyoung', (3, 3, 0)), ('pineyoung', (3, 3, 0)), ('spruceyoung', (3, 3, 0)), ('wildwood', (3, 3, 0)), ('pinetrunk', (4, 4, .45)), ('pinebark', (2, 2, .3)), ('sprucetrunk', (1, 1, .45)), ('palmbark', (1, 1, .25)), ('baobab', (4, 4, .3)),
        *((k, (2, 2, .25)) for k in ('birchbark', 'bark005', 'bark007', 'bark008', 'bark009', 'bark010')))
CARDS, LEAFSET = ('GX_Leaf', 'GX_Berry', 'GX_GreenhouseCrop1', 'GX_GreenhouseCrop2', 'GX_GreenhouseCrop3'), ('leafset', CARD, (.6, .64, .28))   # of these only the leaves: their twigs and fruit stay as they are
PLANTS = ('GX_Tree_', 'GX_Pine', 'GX_Spruce', 'GX_SnowSpruce', 'GX_FirYoung', 'GX_Reeds', 'GX_Tussock', 'GX_MeadowTuft', 'GX_WoodWild', 'GX_FirCarpet')
done, left = {}, []
for d in reg.get_assets_by_path(FOUND, recursive=True):
    where = str(d.package_name); of = where[len(FOUND) + 1:].split('/')[0]; name = str(d.asset_name)
    if str(d.asset_class_path.asset_name) != 'MaterialInstanceConstant' or where.startswith(BASE) or name.endswith('_Cut') or not (of in CARDS or of.startswith(PLANTS) or 'Clump' in of): continue
    if of in CARDS and LEAFSET[0] not in name.lower(): continue
    rule = LEAFSET if of in CARDS else next((r for r in RULES if r[0] in name.lower()), None)
    if not rule: left.append(f'{of}/{name}'); continue
    _, onto, through = rule; mi = d.get_asset()
    # read before the parent goes: what the importer gave it
    has = {str(x) for x in lib.get_texture_parameter_names(mi)}; numbers = {str(x) for x in lib.get_scalar_parameter_names(mi)}; colours = {str(x) for x in lib.get_vector_parameter_names(mi)}
    pics = {k: lib.get_material_instance_texture_parameter_value(mi, k) for k in KINDS if k in has}
    r = lib.get_material_instance_scalar_parameter_value(mi, 'RoughnessFactor') if 'RoughnessFactor' in numbers else 1.
    f = lib.get_material_instance_vector_parameter_value(mi, 'BaseColorFactor') if 'BaseColorFactor' in colours else u.LinearColor(1, 1, 1, 1)
    lib.set_material_instance_parent(mi, onto); lib.clear_all_material_instance_parameters(mi)
    o = mi.get_editor_property('base_property_overrides')   # the importer's "opaque" would undo the mask
    for k in ('override_blend_mode', 'override_opacity_mask_clip_value', 'override_shading_model', *(('override_two_sided',) if through else ())): o.set_editor_property(k, False)
    mi.set_editor_property('base_property_overrides', o)
    for k, t in pics.items():
        if not t or t.get_path_name().split('.')[0] == KINDS[k][0] or (k != 'BaseColorTexture' and onto in (LEAF, CARD)): continue
        if isinstance(t, u.Texture2D) and (t.get_editor_property('virtual_texture_streaming') or sort(t) != KINDS[k][1]):   # read the wrong way a picture is replaced by the engine's own
            u.log_warning(f'WWL {t.get_name()} was {sort(t)}, virtual {t.get_editor_property("virtual_texture_streaming")}')
            t.set_editor_property('virtual_texture_streaming', False); t.set_editor_property('srgb', k == 'BaseColorTexture')
            t.set_editor_property('compression_settings', T.TC_NORMALMAP if k == 'NormalTexture' else T.TC_DEFAULT); eal.save_loaded_asset(t, False)
        if onto == CARD and not (t.get_editor_property('do_scale_mips_for_alpha_coverage') and abs(t.get_editor_property('alpha_coverage_thresholds').w - CLIP) < .001):
            t.set_editor_property('do_scale_mips_for_alpha_coverage', True); t.set_editor_property('alpha_coverage_thresholds', u.Vector4(0, 0, 0, CLIP)); eal.save_loaded_asset(t, False)   # the smaller pictures keep as much leaf as the large one, or it wastes away with distance
        lib.set_material_instance_texture_parameter_value(mi, k, t)
        if lib.get_material_instance_texture_parameter_value(mi, k) != t: fault(f'{of}/{name} did not take {k}')
    lib.set_material_instance_scalar_parameter_value(mi, 'RoughnessFactor', r); lib.set_material_instance_vector_parameter_value(mi, 'BaseColorFactor', f)
    if onto == BARK:
        for k, v in zip(('FineAcross', 'FineUp', 'Fine'), next((v for w, v in FINE if w in f'{of}/{name}'.lower()), (2, 2, .45))): lib.set_material_instance_scalar_parameter_value(mi, k, float(v))
    if through: lib.set_material_instance_vector_parameter_value(mi, 'Through', u.LinearColor(*through, 1))
    lib.update_material_instance(mi); eal.save_loaded_asset(mi, False); done.setdefault(onto.get_name(), []).append(f'{of}/{name}')
    if not pics.get('BaseColorTexture') and 'palmrib' not in name.lower() and 'reedhead' not in name.lower(): fault(f'{of}/{name} has no picture')

props = u.load_asset('/Game/Materials/M_Default_Wind')
if not props: fault('M_Default_Wind is missing')
elif not lib.get_material_property_input_node(props, P.MP_OPACITY_MASK): fault('M_Default_Wind has no mask to lay the thinning over: left as it was')
elif thin(props, 2000, 2400): built(props)
for k, v in done.items(): u.log_warning(f'WWL {k}: {len(v)} materials')
short = [f for f in CARDS if not any(x.startswith(f + '/') for x in done.get('M_FoundCard', ()))]
if short: fault(f'no leaves found on {short}')
if left: u.log_warning(f'WWL left as they were: {left}')
if not any('GX_PalmBark' in x for x in done.get('M_FoundBark', ())): fault('the palms\' bark was not found')
u.log_warning(f'WWL done, {len(bad)} faults. Now run notch_fx.py')
