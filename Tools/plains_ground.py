"""The ground of /Game/Maps/Plains: the landscape material /Game/Genesis/Plains/M_PlainsGround, its grass types and its
physical materials, and puts the material on the map's landscape.

Four scanned surfaces (grass, bare soil, pebbly ground, damp mud) are laid out by a tiling noise texture of our own
(Art/genesis/GroundNoise.png), each drawn at two sizes that cross-fade with distance so no repeat shows, and tinted by
a slow change of colour across the plain. Where the material says grass, the landscape grows real grass meshes.

  -wwground=ed    (default) Electric Dreams' Megascans surfaces, Kikuyu grass, clover and ground cover
  -wwground=cc0   the project's own Poly Haven textures and grass: the same layout, for looking at
  -wwisland       makes M_ValeOnIsland instead: the same ground inside Fir Vale's square, the island's (Tools/island_ground.py) just outside it
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/plains_ground.py -unattended"""
import sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from plains_layout import DEPOSITS

lib, eal, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
DEST = '/Game/Genesis/Plains'
ED = '-wwground=cc0' not in u.SystemLibrary.get_command_line().lower()
ISLAND = '-wwisland' in u.SystemLibrary.get_command_line().lower()
S, P, T = '/Game/Megascans/Surfaces', '/Game/Megascans/3D_Plants', '/Game/Props/terrain/Textures'
ms = lambda n: [f'{S}/{n}/T_{n}_01_BC', f'{S}/{n}/T_{n}_01_N', f'{S}/{n}/T_{n}_01_AoRDp']
ph = lambda n: [f'{T}/{n}_Diffuse', f'{T}/{n}_nor_gl', f'{T}/{n}_arm']
LAYERS = dict(grass=ms('MossyGrass'), soil=ms('DriedGrassOnDampSoil'), gravel=ms('MossyRockyGround'), mud=ms('JungleGround'), rock=[ms('IcelandicQuarryRock')[0], ms('MossyRockyGround')[1], ms('IcelandicQuarryRock')[2]]) if ED else \
         dict(grass=ph('forrest_ground_01'), soil=ph('forest_ground_04'), gravel=ph('gravelly_sand'), mud=ph('forest_leaves_04'), rock=ph('gravelly_sand'))
k = lambda *i: [f'{P}/KikuyuGrass/SM_KikuyuGrass_{j:02d}' for j in i]
g1 = lambda *s: [f'/Game/Props/grass_medium_01/StaticMeshes/grass_medium_01_{j}' for j in s]
def pool(folder, most, word=''):   # a pack's own small plants, whatever it named them
    found = sorted(str(d.package_name) for d in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(folder, recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh' and word in str(d.asset_name))
    assert found, folder
    return found[:most]
# name: meshes, tufts per 100 m2, where they start and stop fading out (cm), smallest and largest size
GRASS = dict(
    Short=(k(9, 10, 11, 12), 300, 3600, 5200, .8, 1.9), Medium=(k(5, 6, 7, 8), 110, 7000, 9500, .7, 1.6), Clumps=(k(1, 2, 3, 4), 26, 13000, 17000, .7, 1.5),
    Clover=([f'{P}/CloverVarieties/SM_CloverVarieties_{j:02d}' for j in (1, 2, 3)] + [f'{P}/GroundCover/SM_GroundCover_{j:02d}' for j in (1, 2, 4, 6, 7)], 14, 5000, 7000, .6, 1.3),
    Fern=(pool(f'{P}/BeechFern', 4) + pool(f'{P}/SilverLadyFern', 2), 2.6, 5000, 7500, .7, 1.4), Litter=(pool(f'{P}/DeadLeaves', 5), 34, 2200, 3200, .8, 1.5)) if ED else dict(
    Short=(g1('small_a', 'small_b', 'tiny_a'), 700, 3600, 5200, 1.4, 2.4), Medium=(g1('tall_a', 'tall_b', 'tall_c'), 500, 4500, 6000, 1.5, 2.2), Clumps=(g1('mid_b', 'mid_c'), 60, 8000, 10000, 1.4, 2.4),
    Clover=(['/Game/Props/grass_medium_02/StaticMeshes/grass_medium_02_a'], 60, 3500, 5000, .9, 1.5),
    Fern=(pool('/Game/Props/fern_02', 4), 1.3, 4000, 5500, .8, 1.4), Litter=(pool('/Game/Props/dry_branches_medium_01', 3), 4, 2200, 3200, .4, .8))   # the small CC0 tufts stand closer, to cover the ground as the scanned ones do


def make(name, cls, factory):
    return u.load_asset(f'{DEST}/{name}') or tools.create_asset(name, DEST, cls, factory)


# Our own noise: three unrelated tiling fields in R, G and B.
t = u.AssetImportTask()
t.filename = str(Path(__file__).resolve().parents[1] / 'Art/genesis/GroundNoise.png'); t.destination_path = DEST
t.automated = t.replace_existing = t.save = True
tools.import_asset_tasks([t])
noise_tex = u.load_asset(f'{DEST}/GroundNoise')
noise_tex.set_editor_property('srgb', False)
noise_tex.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_MASKS)
eal.save_loaded_asset(noise_tex, False)

phys = {}
for n in ('Grass', 'Dirt', 'Gravel', 'Mud'):   # the footsteps go by these names (WWCharacter::SurfaceSound)
    phys[n] = make(f'PM_{n}', u.PhysicalMaterial, u.PhysicalMaterialFactoryNew())
    eal.save_loaded_asset(phys[n], False)

grass = {}
for n, (meshes, density, near, far, small, big) in GRASS.items():
    g = make(f'GT_{n}', u.LandscapeGrassType, u.LandscapeGrassTypeFactory())
    kinds = []
    for path in meshes:
        mesh = u.load_asset(path)
        assert mesh, path
        v = u.GrassVariety()
        v.set_editor_property('grass_mesh', mesh)
        for prop, value in (('grass_density', u.PerPlatformFloat(default=density / len(meshes))), ('start_cull_distance', u.PerPlatformInt(default=near)), ('end_cull_distance', u.PerPlatformInt(default=far)),
                            ('scaling', u.GrassScaling.UNIFORM), ('scale_x', u.FloatInterval(min=small, max=big)), ('random_rotation', True), ('align_to_surface', True),
                            ('use_grid', True), ('placement_jitter', 1.0), ('cast_dynamic_shadow', n not in ('Short', 'Litter', 'Fern')), ('receives_decals', False)):
            try: v.set_editor_property(prop, value)
            except Exception as e: u.log_warning(f'WWG grass {n} {prop}: {e}')
        kinds.append(v)
    g.set_editor_property('grass_varieties', kinds)
    eal.save_loaded_asset(g, False)
    grass[n] = g

m = make('M_ValeOnIsland' if ISLAND else 'M_PlainsGround', u.Material, u.MaterialFactoryNew())
lib.delete_all_material_expressions(m)
at = [0]


def node(cls, **props):
    at[0] += 1
    x = lib.create_material_expression(m, cls, -3000 + 120 * (at[0] % 24), 240 * (at[0] // 24))
    for key, value in props.items():
        x.set_editor_property(key, value)
    return x


def link(src, dst, pin='', out=''):
    assert lib.connect_material_expressions(src, out, dst, pin), f'{src.get_name()}.{out} -> {dst.get_name()}.{pin}'
    return dst


def op(cls, a, b):
    x = node(cls)
    link(a, x, 'A'), link(b, x, 'B')
    return x


num = lambda v: node(u.MaterialExpressionConstant, r=v)
mul = lambda a, b: op(u.MaterialExpressionMultiply, a, b)
add = lambda a, b: op(u.MaterialExpressionAdd, a, b)
sub = lambda a, b: op(u.MaterialExpressionSubtract, a, b)
sat = lambda a: link(a, node(u.MaterialExpressionSaturate))
inv = lambda a: link(a, node(u.MaterialExpressionOneMinus))
ramp = lambda a, start, width: sat(op(u.MaterialExpressionDivide, sub(a, num(start)), num(width)))   # 0 at start, 1 at start + width
chan = lambda a, c: link(a, node(u.MaterialExpressionComponentMask, r=c == 'r', g=c == 'g', b=c == 'b', a=False))


def lerp(a, b, w):
    x = node(u.MaterialExpressionLinearInterpolate)
    link(a, x, 'A'), link(b, x, 'B'), link(w, x, 'Alpha')
    return x


xy = link(node(u.MaterialExpressionWorldPosition), node(u.MaterialExpressionComponentMask, r=True, g=True, b=False, a=False))
uv = lambda size: op(u.MaterialExpressionDivide, xy, num(size))   # one repeat every `size` cm


def sample(tex, size, out='RGB'):
    comp, K = tex.get_editor_property('compression_settings'), u.MaterialSamplerType
    name = 'NORMAL' if comp == u.TextureCompressionSettings.TC_NORMALMAP else 'MASKS' if comp == u.TextureCompressionSettings.TC_MASKS else 'COLOR' if tex.get_editor_property('srgb') else 'LINEAR_COLOR'
    kind = getattr(K, ('SAMPLERTYPE_VIRTUAL_' if tex.get_editor_property('virtual_texture_streaming') else 'SAMPLERTYPE_') + name)   # Megascans surfaces are virtual textures
    x = node(u.MaterialExpressionTextureSample, texture=tex, sampler_type=kind, sampler_source=u.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
    link(uv(size), x, 'UVs')
    return link(x, node(u.MaterialExpressionComponentMask, r=True, g=True, b=True, a=False), '', out)


n90, n23, n400, n6 = (sample(noise_tex, s) for s in (9000, 2300, 40000, 610))
far = sat(op(u.MaterialExpressionDivide, sub(node(u.MaterialExpressionPixelDepth), num(1200)), num(4000)))   # 0 at the feet, 1 from 52 m


# Seen in play, the soil was desert orange and the grass straw: the scans are of dry ground. A fir wood stands on dark
# brown humus and moss. So each surface is brought to the colour it has here (linear, the mean over the whole picture)
# whichever scan it is made of; what the scan says of light and dark within it stays.
WANT = dict(grass=(.075, .088, .034), soil=(.074, .052, .034), gravel=(.105, .094, .078), mud=(.088, .064, .043), rock=(.092, .086, .078))
def mean(tex):   # a picture's average colour, by drawing it small; nobody has to look at it
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    rt = u.RenderingLibrary.create_render_target2d(world, 64, 64, u.TextureRenderTargetFormat.RTF_RGBA32F)
    look = make('M_GroundMean', u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(look)
    look.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
    s = lib.create_material_expression(look, u.MaterialExpressionTextureSample, 0, 0)
    s.set_editor_property('texture', tex)
    s.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_VIRTUAL_COLOR if tex.get_editor_property('virtual_texture_streaming') else u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    assert lib.connect_material_property(s, 'RGB', u.MaterialProperty.MP_EMISSIVE_COLOR)
    lib.recompile_material(look)
    for _ in range(3): u.RenderingLibrary.draw_material_to_render_target(world, rt, look)
    px = u.RenderingLibrary.read_render_target_raw(world, rt)
    px = px[1] if isinstance(px, tuple) else px
    assert px, 'nothing drawn'
    return [sum(getattr(p, c) for p in px) / len(px) for c in 'rgb']
def layer(paths, both, want=None):
    bc, nor, arm = (u.load_asset(p) for p in paths)
    assert bc and nor and arm, paths
    c, n, a = sample(bc, 310), sample(nor, 310), sample(arm, 310)
    if both:   # the same surface seven times larger takes over with distance: the small repeat never gets to show
        c, n = lerp(c, sample(bc, 2170), far), lerp(n, sample(nor, 2170), far)
    if want:
        is_ = mean(bc); gain = [min(max(w / max(i, .004), .2), 2.5) for w, i in zip(want, is_)]
        u.log_warning(f'WWG {paths[0].rsplit("/", 1)[1]}: mean {[round(i, 3) for i in is_]}, brought to {want} by {[round(g, 2) for g in gain]}')
        c = mul(c, node(u.MaterialExpressionConstant3Vector, constant=u.LinearColor(*gain, 1)))
    return c, n, a


soil_w = ramp(add(add(mul(chan(n90, 'r'), num(.55)), mul(chan(n23, 'g'), num(.3))), mul(chan(n6, 'b'), num(.15))), .53, .13)
gravel_w = mul(ramp(add(mul(chan(n23, 'b'), num(.6)), mul(chan(n6, 'r'), num(.4))), .58, .1), soil_w)
mud_w = ramp(add(mul(chan(n400, 'b'), num(.6)), mul(chan(n90, 'b'), num(.4))), .72, .08)   # patches: at .64 the whole camp stood in it
# The beds a Miner stands on (plains_layout.py) are bare quarry rock with a ragged edge; the hollows, 60 cm and more
# under level, are mud.
ragged = mul(sub(chan(n6, 'g'), num(.5)), num(900))
beds = {}
for item, x, y, reach, _ in DEPOSITS:
    d = op(u.MaterialExpressionDistance, xy, node(u.MaterialExpressionConstant2Vector, r=x, g=y))
    beds[item] = inv(ramp(add(d, ragged), reach * .8, reach * .2))
bed = sat(add(add(beds['Stone'], beds['IronOre']), beds['Coal']))
low = ramp(mul(chan(node(u.MaterialExpressionWorldPosition), 'b'), num(-1)), 60, 70)
mud_g = mul(mud_w, inv(bed))   # for the grass: without the hollows, which BakeLandscape (GenesisArms.cpp) takes out by the ground's own height
mud_w = mul(sat(add(mud_w, low)), inv(bed))
soil_w = sat(add(soil_w, bed))
# The mud's own wetness: standing water where it lies lowest, wet earth to its rim and a little past it.
puddle = mul(ramp(add(mul(chan(n23, 'g'), num(.55)), mul(chan(n6, 'g'), num(.45))), .57, .06), ramp(mud_w, .7, .25))
pool_g = mul(ramp(add(mul(chan(n23, 'g'), num(.55)), mul(chan(n6, 'g'), num(.45))), .57, .06), ramp(mud_g, .7, .25))
damp = sat(mul(mud_w, num(1.6)))
parts = [layer(LAYERS['grass'], True, WANT['grass']), layer(LAYERS['soil'], True, WANT['soil']), layer(LAYERS['gravel'], False, WANT['gravel']), layer(LAYERS['mud'], False, WANT['mud']), layer(LAYERS['rock'], True, WANT['rock'])]
# Where two surfaces meet, the one that stands higher there shows through the other: grass between clods, stones out of the
# mud, not a fade between two pictures. Height is in blue on the scanned surfaces; the CC0 ones have none and just fade.
high = [chan(p[2], 'b') for p in parts]
def settle(below, above, w):   # w, pushed to one side or the other by which of the two is higher
    edge = mul(mul(w, inv(w)), num(4))
    return sat(add(w, mul(mul(sub(above, below), num(1.5)), edge)))
def stack():
    out, h = [], high[0]
    for part, w in zip(high[1:], (soil_w, gravel_w, mud_w, bed)):
        out.append(settle(h, part, w)); h = lerp(h, part, out[-1])
    return out
soil_h, gravel_h, mud_h, bed_h = stack()
mix = lambda i: lerp(lerp(lerp(lerp(parts[0][i], parts[1][i], soil_h), parts[2][i], gravel_h), parts[3][i], mud_h), parts[4][i], bed_h)
tint = mul(lerp(num(.84), num(1.1), add(mul(chan(n400, 'r'), num(.5)), mul(chan(n90, 'g'), num(.5)))),
           lerp(node(u.MaterialExpressionConstant3Vector, constant=u.LinearColor(1, 1, 1, 1)), node(u.MaterialExpressionConstant3Vector, constant=u.LinearColor(.96, 1.02, .9, 1)), chan(n400, 'g')))
arm = mix(2)
rgb = lambda r, g, b: node(u.MaterialExpressionConstant3Vector, constant=u.LinearColor(r, g, b, 1))
ore = mul(lerp(rgb(1, 1, 1), rgb(.3, .3, .32), beds['Coal']), lerp(rgb(1, 1, 1), rgb(1.3, .74, .5), beds['IronOre']))   # coal black, iron rust
wet = lerp(rgb(1, 1, 1), rgb(.4, .35, .29), damp)   # wet earth is darker and browner; under water darker still
wet = lerp(wet, rgb(.22, .19, .155), puddle)
colour = mul(mul(mul(mix(0), tint), ore), wet)
if ISLAND:   # over forty metres outside the square, along a ragged line, the vale's ground gives way to the island's
    import island_ground as isle
    land = isle.layer(m); past = isle.custom(m, 'return smoothstep(0,4200,max(abs(P.x-6000),abs(P.y-12000))-26000+(N-.5)*1800);', u.CustomMaterialOutputType.CMOT_FLOAT1, ['P', 'N'])
    link(isle.mask(m, isle.near(m), 'rg'), past, 'P'); link(chan(n23, 'g'), past, 'N')
    def cross(a, key, part=''):   # the vale's a, the island's own beyond
        b, out_ = land[key]; b = isle.mask(m, b, part, out_) if part else b; x = node(u.MaterialExpressionLinearInterpolate); link(a, x, 'A'); link(b, x, 'B', '' if part else out_); link(past, x, 'Alpha'); return x
else: cross = lambda a, key, part='': a
import rain_fx
rained = rain_fx.wetness(m)   # rain darkens the ground and makes it shine (UGenesisSession::WeatherTick)
assert lib.connect_material_property(mul(cross(colour, 'colour'), lerp(num(1), num(.56), rained)), '', u.MaterialProperty.MP_BASE_COLOR)
still = lerp(link(mix(1), node(u.MaterialExpressionNormalize), 'VectorInput'), rgb(0, 0, 1), puddle)   # water lies flat
if ISLAND and not ED:   # what stands on the ground takes it on at the foot (stone.py). Megascans' surfaces are virtual textures, and one of those may not be drawn into another: with them the vale's own ground stays out of it, as in the material the game has had
    import ground_vt
    ground_vt.write(m, (cross(colour, 'colour'), ''), (link(cross(still, 'normal'), node(u.MaterialExpressionNormalize), 'VectorInput'), ''), (cross(lerp(mul(chan(arm, 'g'), lerp(num(1), num(.5), damp)), num(.06), puddle), 'arh', 'g'), ''),
                    chan(isle.near(m), 'b'), isle.custom, node(u.MaterialExpressionVertexNormalWS))
assert lib.connect_material_property(link(cross(still, 'normal'), node(u.MaterialExpressionNormalize), 'VectorInput'), '', u.MaterialProperty.MP_NORMAL)
assert lib.connect_material_property(mul(cross(lerp(mul(chan(arm, 'g'), lerp(num(1), num(.86), damp)), num(.06), puddle), 'arh', 'g'), lerp(num(1), num(.42), rained)), '', u.MaterialProperty.MP_ROUGHNESS)
assert lib.connect_material_property(cross(chan(arm, 'r'), 'arh', 'r'), '', u.MaterialProperty.MP_AMBIENT_OCCLUSION)
# Damp earth has no skin of water: until 0.8.0 the whole patch shone white against the sky. Only what stands in the hollows does.
assert lib.connect_material_property(lerp(num(.35), num(.22), mul(damp, inv(puddle))), '', u.MaterialProperty.MP_SPECULAR)

green, green_g = mul(inv(soil_w), inv(mud_w)), mul(inv(soil_w), inv(mud_g))
weights = dict(Short=mul(sat(add(green_g, mul(soil_w, num(.1)))), inv(bed)), Medium=mul(green_g, ramp(chan(n23, 'r'), .45, .2)), Clumps=mul(mul(ramp(chan(n90, 'b'), .6, .1), inv(mud_g)), inv(bed)),
               Clover=mul(green_g, ramp(add(mul(chan(n90, 'g'), num(.5)), mul(chan(n23, 'b'), num(.5))), .6, .06)),
               Fern=mul(mul(soil_w, inv(bed)), mul(inv(mud_g), ramp(chan(n23, 'b'), .44, .12))), Litter=mul(mul(soil_w, inv(bed)), inv(pool_g)))   # the forest floor
if ISLAND:   # at most eight kinds: two of the island's go with the vale's six
    weights = {n: mul(w, inv(past)) for n, w in weights.items()}; more = isle.grasses()
    for n in ('IsleShort', 'IsleFloor'): weights[n] = mul(land['plants'][n], past); grass[n] = more[n]
out = node(u.MaterialExpressionLandscapeGrassOutput)
def struct(cls, **props):
    x = cls()
    for key, value in props.items():
        x.set_editor_property(key, value)
    return x


out.set_editor_property('grass_types', [struct(u.GrassInput, name=n, grass_type=grass[n]) for n in weights])
for n, w in weights.items():
    link(w, out, n)
try:
    # the hollows are found by the foot itself (WWCharacter.cpp), for the same reason as with the grass
    surf = dict(Grass=green_g, Dirt=mul(mul(mul(soil_w, inv(gravel_w)), inv(mud_g)), inv(bed)), Gravel=sat(add(mul(gravel_w, inv(mud_g)), bed)), Mud=mud_g)
    po = node(u.MaterialExpressionLandscapePhysicalMaterialOutput)
    po.set_editor_property('inputs', [struct(u.PhysicalMaterialInput, physical_material=phys[n]) for n in surf])
    for n, w in surf.items():
        link(w, po, f'PM_{n}')
    u.log_warning('WWG physical materials by surface: yes')
except Exception as e:
    u.log_warning(f'WWG physical materials by surface: NO ({e})')
m.set_editor_property('phys_material', phys['Grass'])
lib.recompile_material(m)
eal.save_loaded_asset(m, False)
u.log_warning(f'WWG material {"Electric Dreams" if ED else "CC0"}: {lib.get_num_material_expressions(m)} nodes')

eal.delete_asset(f'{DEST}/M_GroundMean')

# -wwgroundonly stops here: the map file cannot be saved while the game has it open. The island's map is built by Tools/island_build.py.
if not ISLAND and '-wwgroundonly' not in u.SystemLibrary.get_command_line().lower():
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Maps/Plains')
    lands = [a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if isinstance(a, u.Landscape)]
    assert lands, 'no landscape on Plains'
    lands[0].set_editor_property('landscape_material', m)
    assert u.GenesisSession.bake_landscape(lands[0]), 'no grass'
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
    u.log_warning('WWG on the landscape and saved')
