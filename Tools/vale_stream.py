"""Gives Fir Vale its stream: a spring on the hill in the south-east, a run of small falls down to the vale, a slow brook through the
wood past the start, and away into the fen in the west. Tools/stream_shape.py works out where it goes and what shape it has; this
measures the real ground for it, digs the bed, lays the water, the stones and what grows along it, and bakes the grass again.
Once only: the dug ground is not kept anywhere. To do it over, take Content/Maps/FirVale.umap back from git first.
Before it, in this order:
  1. the game once with -gxplaces on a new game: writes Saved/vale_places.json, every place a save keeps, which the stream goes round
  2. python Tools/stream_textures.py           the foam and light picture
  3. python Tools/fetch_polyhaven.py ganges_river_pebbles           (CC0) the bed
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/vale_stream.py -unattended -RenderOffscreen -AllowCommandletRendering
  -wwlook   only makes the materials again"""
import collections, json, math, random, sys
from pathlib import Path
import unreal as u
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stream_shape as shape

ROOT = Path(__file__).resolve().parents[1]
DEST, TAG = '/Game/Genesis/Stream', 'ValeStream'
LOOK = '-wwlook' in u.SystemLibrary.get_command_line().lower()
lib, eal, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()

# ---- pictures
def bring(file, normal=False, masks=False):
    t = u.AssetImportTask(); t.filename = str(file); t.destination_path = DEST
    t.automated = t.replace_existing = t.save = True
    tools.import_asset_tasks([t])
    a = u.load_asset(f'{DEST}/{file.stem}'); assert a, file
    if normal or masks:
        a.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_NORMALMAP if normal else u.TextureCompressionSettings.TC_MASKS)
        a.set_editor_property('srgb', False)
    eal.save_loaded_asset(a, False)
    return a
def scan(name):
    found = {k: next((f for f in sorted((ROOT / 'Art/polyhaven' / name).glob('*.jpg')) if k in f.stem.lower()), None) for k in ('diff', 'nor', 'arm', 'rough')}
    assert found['diff'] and found['nor'] and (found['arm'] or found['rough']), f'{name}: {found}; run Tools/fetch_polyhaven.py'
    return bring(found['diff']), bring(found['nor'], normal=True), bring(found['arm'] or found['rough'], masks=True), bool(found['arm'])
noise = bring(ROOT / 'Art/genesis/StreamNoise.png', masks=True)
stone_c, stone_n, stone_r, stone_arm = scan('ganges_river_pebbles')
T = '/Game/Props/terrain/Textures/'
soil_c, soil_n, moss_c, moss_n = (u.load_asset(T + n) for n in ('forest_ground_04_Diffuse', 'forest_ground_04_nor_gl', 'forrest_ground_01_Diffuse', 'forrest_ground_01_nor_gl'))
waves = u.load_asset('/Engine/EngineMaterials/WaterNormal') or u.load_asset('/Engine/Functions/Engine_MaterialFunctions02/ExampleContent/Textures/water_n')
assert all((soil_c, soil_n, moss_c, moss_n, waves))

# ---- materials
KIND = u.CustomMaterialOutputType
def custom(m, code, kind, names, x, y):
    c = lib.create_material_expression(m, u.MaterialExpressionCustom, x, y)
    c.set_editor_property('code', code); c.set_editor_property('output_type', kind)
    ins = []
    for n in names: i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    return c
def node(m, cls, x, y, **props):
    e = lib.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def link(a, b, pin='', out=''): assert lib.connect_material_expressions(a, out, b, pin), f'{a.get_name()}.{out} -> {b.get_name()}.{pin}'; return b
def pin(a, prop, out=''): assert lib.connect_material_property(a, out, prop), prop
def picture(m, tex, x, y, normal=False, linear=False):
    k = u.MaterialSamplerType
    return node(m, u.MaterialExpressionTextureObject, x, y, texture=tex, sampler_type=k.SAMPLERTYPE_NORMAL if normal else k.SAMPLERTYPE_MASKS if linear else k.SAMPLERTYPE_COLOR)
def part(m, a, x, y, c): return link(a, node(m, u.MaterialExpressionComponentMask, x, y, r='r' in c, g='g' in c, b='b' in c, a='a' in c))
def fresh(name):
    m = u.load_asset(f'{DEST}/{name}') or tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    lib.delete_all_material_expressions(m)
    return m
P = u.MaterialProperty

w = fresh('M_StreamWater')
w.set_editor_property('shading_model', u.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)   # sees the bed through itself, dyed by its real depth, and mirrors the wood
try: w.set_editor_property('refraction_method', u.RefractionMode.RM_INDEX_OF_REFRACTION)
except Exception as e: u.log_warning(f'WWS refraction mode: {e}')
uv, vc, time = node(w, u.MaterialExpressionTextureCoordinate, -1500, 0), node(w, u.MaterialExpressionVertexColor, -1500, 150), node(w, u.MaterialExpressionTime, -1500, 350)
rain = node(w, u.MaterialExpressionScalarParameter, -1500, 450, parameter_name='Rain', default_value=0.)
surface = custom(w, '''// The mesh gives metres across and downstream, and how fast the water runs at each place. Every pattern is carried along by that
// for a second and a half and then handed over to a second copy, so that slow and fast water can lie side by side without tearing.
const float Life=1.6;
float speed=VC.x*2, white=VC.y, deep=VC.z*.6;
float a=frac(T/Life), b=frac(a+.5), swap=abs(a*2-1);
float2 ua=UV-float2(0,speed*(a-.5)*Life), ub=UV-float2(0,speed*(b-.5)*Life)+float2(.37,.11);
float2 slope=0;
const float2 size[3]={float2(.38,.46),float2(1.2,1.7),float2(3.1,4.3)}; const float much[3]={.45,1,.6};
[unroll] for(int i=0;i<3;i++)
{
  float2 drift=float2(i==1?.02:-.013,.03)*T;
  float2 p=UnpackNormalMap(Texture2DSample(W,WSampler,(ua+drift)/size[i])).xy, q=UnpackNormalMap(Texture2DSample(W,WSampler,(ub+drift)/size[i])).xy;
  slope+=lerp(p,q,swap)*much[i];
}
slope*=.1+speed*.42+white*.55;
if(Rain>.02) [unroll] for(int k=0;k<2;k++)
{ // rings where the drops fall
  float2 g=UV/.21+k*.5, c=floor(g);
  float h=frac(sin(dot(c,float2(12.9898,78.233))+k*7.1)*43758.5453), t=frac(T*1.4+h);
  float2 q=frac(g)-.5-.3*(float2(h,frac(h*57.3))-.5); float r=length(q), e=r-t*.42;
  slope+=q/max(r,.02)*sin(e*70)*exp(-abs(e)*22)*(1-t)*Rain*.45;
}
// White water is torn: threads of bubbles that lie along the flow, thickest at the steps of the bed (those stay where they are), dark water
// between them however steep it runs. One even sheet of white looked like snow.
#define WWCARRIED(su,sv,c) lerp(Texture2DSample(F,FSampler,ua*float2(su,sv)).c,Texture2DSample(F,FSampler,ub*float2(su,sv)).c,swap)
float bubbles=max(WWCARRIED(1.25,.67,r),WWCARRIED(2.4,1.25,r)*.8);
float torn=.42*WWCARRIED(.45,.11,b)+.33*WWCARRIED(.9,.2,b)+.45*Texture2DSample(F,FSampler,UV*float2(.125,.32)).b;
float foam=smoothstep(.87-.52*white,1.17-.52*white,torn)*saturate(white*2.5)*(.3+.75*bubbles);
foam=saturate(foam+smoothstep(.67-.44*white,.95-.44*white,torn)*saturate(white*2)*.45*smoothstep(.35,.9,bubbles))*.92;
bubbles=WWCARRIED(1.05,1.05,r);
foam=max(foam,saturate((bubbles-.62)*3)*smoothstep(.05,.005,deep)*.4*saturate(speed*3)); // a thin line of it along the edge
return float4(normalize(float3(slope,1)),foam);''', KIND.CMOT_FLOAT4, ['UV', 'T', 'VC', 'W', 'F', 'Rain'], -1000, 0)
for a, n in ((uv, 'UV'), (time, 'T'), (vc, 'VC'), (picture(w, waves, -1500, 600, normal=True), 'W'), (picture(w, noise, -1500, 800, linear=True), 'F'), (rain, 'Rain')): link(a, surface, n)
foam = part(w, surface, -700, 250, 'a')
pin(part(w, surface, -700, 0, 'rgb'), P.MP_NORMAL)
pin(link(foam, custom(w, 'return float3(.60,.67,.66)*F;', KIND.CMOT_FLOAT3, ['F'], -400, -200), 'F'), P.MP_BASE_COLOR)
pin(link(foam, custom(w, 'return lerp(.045,.75,F);', KIND.CMOT_FLOAT1, ['F'], -400, 0), 'F'), P.MP_ROUGHNESS)
pin(link(foam, custom(w, 'return F*.9;', KIND.CMOT_FLOAT1, ['F'], -400, 200), 'F'), P.MP_OPACITY)
pin(node(w, u.MaterialExpressionConstant, -400, 350, r=.255), P.MP_SPECULAR)
pin(node(w, u.MaterialExpressionConstant, -400, 450, r=1.16), P.MP_REFRACTION)   # how far the bed is shifted on the screen, no more: with 1.333 fast water bent the stones into marble (island_water.py)
body = node(w, u.MaterialExpressionSingleLayerWaterMaterialOutput, -300, 700)
pins = [str(n) for n in lib.get_material_expression_input_names(body)]
u.log_warning(f'WWS water body takes {pins}')
def into(word, a):
    name = next(n for n in pins if word in n.lower().replace(' ', '')); link(a, body, name)
# Brown forest water, clear enough to count the stones at a metre: by the centimetre, red reaches furthest.
into('scattering', node(w, u.MaterialExpressionConstant3Vector, -700, 650, constant=u.LinearColor(.0003, .0004, .00028, 1)))
into('absorption', node(w, u.MaterialExpressionConstant3Vector, -700, 800, constant=u.LinearColor(.0038, .0043, .0095, 1)))
into('phase', node(w, u.MaterialExpressionConstant, -700, 950, r=.35))
lib.recompile_material(w); eal.save_loaded_asset(w, False)

g = fresh('M_StreamBed')
uv, vc, time = node(g, u.MaterialExpressionTextureCoordinate, -1500, 0), node(g, u.MaterialExpressionVertexColor, -1500, 150), node(g, u.MaterialExpressionTime, -1500, 350)
code = '''// Stones in the water and at its edge, dark soil up the bank, moss at the top; wet ground is dark and shines; light dances under water.
float under=VC.x*.6, wet=VC.y, up=VC.z;
float cloud=Texture2DSample(F,FSampler,UV/2.7).b, fine=Texture2DSample(F,FSampler,UV/.8).b;
float soil=smoothstep(.16,.42,up+(cloud-.5)*.5+(fine-.5)*.2), moss=smoothstep(.5,.78,up+(cloud-.5)*.45+(fine-.5)*.3);
float2 us=UV/1.5, ue=UV/2.2, um=UV/1.8;
'''
# Every surface is brought to the average colour its like has in the vale's own ground (WANT in plains_ground.py): divided by its own
# average, which is its smallest mip. Without it the moss was a bright yellow band along the water.
even = lambda t, at, want: f'Texture2DSample({t},{t}Sampler,{at}).rgb/max(Texture2DSampleLevel({t},{t}Sampler,float2(.5,.5),12).rgb,.02)*float3{want}'
colour = custom(g, code + 'float3 c=' + even('SC', 'us', '(.13,.115,.095)') + '''*lerp(.75,1.15,cloud);
c=lerp(c,''' + even('EC', 'ue', '(.074,.052,.034)') + '''*lerp(.8,1.15,cloud),soil);
c=lerp(c,''' + even('MC', 'um', '(.075,.088,.034)') + '''*lerp(.75,1.15,fine),moss);
c*=lerp(1,.45,wet);
c*=lerp(float3(1,1,1),float3(.86,.95,.72),saturate(under*4)); // a skin of algae
float2 p=UV+float2(.03,.09)*T, q=UV*1.13+float2(-.05,.04)*T+.4;
float web=min(Texture2DSample(F,FSampler,p/1.6).g,Texture2DSample(F,FSampler,q/1.6).g);
return c*(1+3.2*web*smoothstep(.02,.1,under)*exp(-under*1.5));''', KIND.CMOT_FLOAT3, ['UV', 'T', 'VC', 'F', 'SC', 'EC', 'MC'], -900, 0)
bump = custom(g, code + '''float3 n=UnpackNormalMap(Texture2DSample(SN,SNSampler,us)).xyz;
n=lerp(n,UnpackNormalMap(Texture2DSample(EN,ENSampler,ue)).xyz,soil); n=lerp(n,UnpackNormalMap(Texture2DSample(MN,MNSampler,um)).xyz,moss);
return normalize(float3(n.xy*1.2,n.z));''', KIND.CMOT_FLOAT3, ['UV', 'VC', 'F', 'SN', 'EN', 'MN'], -900, 400)
shine = custom(g, code + f'''float r=lerp(Texture2DSample(SR,SRSampler,us).{'g' if stone_arm else 'r'},.92,soil);
return lerp(r,.22+.2*fine,wet*(1-moss*.7));''', KIND.CMOT_FLOAT1, ['UV', 'VC', 'F', 'SR'], -900, 800)
f = picture(g, noise, -1500, 500, linear=True)
# The bank ends in tatters, not along a line: its upper edge is torn by the noise, and the ground it lies on shows between.
torn = custom(g, code + 'return 1-smoothstep(.93,.96,up+(cloud-.5)*.1+(fine-.5)*.14);', KIND.CMOT_FLOAT1, ['UV', 'VC', 'F'], -900, 1100)
for a in (colour, bump, shine, torn): link(uv, a, 'UV'); link(vc, a, 'VC'); link(f, a, 'F')
link(time, colour, 'T')
for i, (n, t, to) in enumerate((('SC', stone_c, colour), ('EC', soil_c, colour), ('MC', moss_c, colour), ('SN', stone_n, bump), ('EN', soil_n, bump), ('MN', moss_n, bump), ('SR', stone_r, shine))):
    link(picture(g, t, -1500, 700 + 160 * i, normal=n[1] == 'N', linear=n[1] == 'R'), to, n)
pin(colour, P.MP_BASE_COLOR); pin(bump, P.MP_NORMAL); pin(shine, P.MP_ROUGHNESS); pin(torn, P.MP_OPACITY_MASK)
g.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED); g.set_editor_property('opacity_mask_clip_value', .5)
pin(node(g, u.MaterialExpressionConstant, -400, 900, r=.4), P.MP_SPECULAR)
g.set_editor_property('phys_material', u.load_asset('/Game/Genesis/Plains/PM_Gravel'))
lib.recompile_material(g); eal.save_loaded_asset(g, False)
u.log_warning('WWS water and bed materials made')

# ---- the lie of the land
def lay():
    les, acts = u.get_editor_subsystem(u.LevelEditorSubsystem), u.get_editor_subsystem(u.EditorActorSubsystem)
    assert les.load_level('/Game/Maps/FirVale')
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    every = acts.get_all_level_actors()
    assert not any(isinstance(a, u.WWStream) for a in every), 'the stream is dug already: take the map back from git first'
    solid = [a for a in every if isinstance(a, u.StaticMeshActor)]
    land = next(a for a in every if isinstance(a, u.Landscape))
    seen = {}
    def ground(x, y):
        k = (round(x), round(y))
        if k not in seen:
            r = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, 20000), u.Vector(x, y, -20000), u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, solid, u.DrawDebugTrace.NONE, True)
            assert r, f'no ground at {x:.0f} {y:.0f}'
            seen[k] = r.to_tuple()[4].z
        return seen[k]
    kept = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / 'vale_places.json'
    assert kept.exists(), 'start a new game with -gxplaces first'
    beds = [tuple(b) for b in json.loads(kept.read_text())]
    beds += [(a.get_actor_location().x, a.get_actor_location().y, a.get_actor_scale3d().x * 100) for a in every if isinstance(a, u.TargetPoint) and len(a.tags) and str(a.tags[0]) == 'Mud']
    things = []
    for a in solid:
        o, e = a.get_actor_bounds(False); m = a.static_mesh_component.static_mesh
        if m and max(e.x, e.y) < 1500: things.append((a.get_actor_location().x, a.get_actor_location().y, 45) if m.get_name().startswith('SM_Fir_') else (o.x, o.y, max(e.x, e.y)))
    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
        m = c.static_mesh
        if c.get_world() != world or not m or not m.get_name().startswith('SM_Fir_'): continue
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True); t = t[-1] if isinstance(t, tuple) else t
            if t: things.append((t.translation.x, t.translation.y, 60 * t.scale3d.x))
    near = [t for t in things if 12000 < t[1] < 16200 and -29000 < t[0] < 16500]
    beds = [b for b in beds if 11000 - b[2] < b[1] < 17000 + b[2]]
    u.log_warning(f'WWS goes round {len(near)} trunks and stones and {len(beds)} places')
    rows = shape.shape(shape.route(near, beds), ground)
    for x, y, r in beds:
        gap = min(math.hypot(q['x'] - x, q['y'] - y) - q['half'] - max(q['banks']) for q in rows) - r
        if gap < 0: u.log_warning(f'WWS the bank cuts {-gap:.0f} cm into the place at {x:.0f} {y:.0f}')
        assert gap > -300, 'the stream runs over a place a save keeps'
    u.log_warning(f"WWS {len(rows) * .25:.0f} m, falls {(rows[0]['level'] - rows[-1]['level']) / 100:.1f} m, water {min(q['half'] for q in rows) * 2:.0f} to {max(q['half'] for q in rows) * 2:.0f} cm wide, {max(q['deep'] for q in rows):.0f} cm deep at most; past the start at {min(math.hypot(q['x'] - 4300, q['y'] - 10400) for q in rows) / 100:.0f} m")
    shape.bed(rows, ground)   # asks for every height it will need while the land is still whole

    s = acts.spawn_actor_from_class(u.WWStream, u.Vector(0, 0, 0)); s.set_actor_label('Stream'); s.tags = [TAG]
    half = rows[::2]
    s.set_editor_property('path', [u.Vector4(q['x'], q['y'], q['level'], q['half']) for q in half])
    s.set_editor_property('flow', [u.Vector(q['deep'], q['white'], q['speed']) for q in half])
    s.set_editor_property('banks', [u.Vector2D(*q['banks']) for q in half])
    assert s.carve(), 'the ground was not dug'
    def dug(x, y):
        r = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, 20000), u.Vector(x, y, -20000), u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, solid + [s], u.DrawDebugTrace.NONE, True)
        return r.to_tuple()[4].z if r else -1e6
    down = [q['level'] - dug(q['x'], q['y']) for q in rows[8::40]]
    u.log_warning(f'WWS the ground lies {min(down):.0f} to {max(down):.0f} cm under the water')
    assert min(down) > 5, 'the digging did not reach the ground'
    gone = 0
    for a in list(solid):
        p = a.get_actor_location(); o, e = a.get_actor_bounds(False)
        if max(e.x, e.y) < 2500 and s.by(p, 90): solid.remove(a); acts.destroy_actor(a); gone += 1
    u.log_warning(f'WWS {s.clear_plants()} plants and {gone} things taken out of it')

    # ---- bed and water, in pieces of forty metres
    stones = shape.stones(rows, ground)
    def sheets(name, points, uv, colours, cols, mat, solid_):
        out, per = [], 160
        for k, a in enumerate(range(0, len(rows) - 1, per)):
            b = min(len(rows), a + per + 1)
            if b - a < 2: break
            i, j = a * cols, b * cols
            m = u.WWStream.make_sheet(f'{DEST}/{name}_{k:02d}', [u.Vector(*p) for p in points[i:j]], [u.Vector2D(*p) for p in uv[i:j]], [u.LinearColor(*c) for c in colours[i:j]], shape.sheet(cols, b - a), mat, solid_)
            assert m, name
            eal.save_loaded_asset(m, False); out.append(m)
        return out
    s.set_editor_property('bed', sheets('SM_StreamBed', *shape.bed(rows, ground, dug), g, True))
    s.set_editor_property('water', sheets('SM_StreamWater', *shape.water(rows, stones), w, False))
    s.rerun_construction_scripts() if hasattr(s, 'rerun_construction_scripts') else None

    # ---- stones, and what likes wet feet
    IFA, rnd, planted = u.InstancedFoliageActor, random.Random(33), collections.Counter()
    reg = u.AssetRegistryHelpers.get_asset_registry()
    meshes = lambda *f: [d.get_asset() for n in f for d in reg.get_assets_by_path(f'/Game/Props/{n}', recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']
    def plant(name, pool, places, cull, hard=False, shadow=True):   # places: which mesh, x, y, z, scale, up
        got = collections.defaultdict(list)
        for i, x, y, z, size, up in places:
            rot = u.MathLibrary.make_rot_from_zx(up, u.Vector(rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) if up else u.Rotator(rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(0, 360))
            got[i].append(u.Transform(u.Vector(x, y, z), rot, u.Vector(size, size, size)))
        for i, l in got.items():
            path = f'{DEST}/FT_{name}{i}'
            ft = u.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(f'FT_{name}{i}', DEST, u.FoliageType_InstancedStaticMesh, u.FoliageType_InstancedStaticMeshFactory())
            ft.set_editor_property('mesh', pool[i]); ft.set_editor_property('cull_distance', u.Int32Interval(int(cull * .7), cull)); ft.set_editor_property('cast_shadow', shadow)
            b = ft.get_editor_property('body_instance'); b.set_editor_property('collision_profile_name', 'BlockAll' if hard else 'NoCollision'); ft.set_editor_property('body_instance', b)
            ft.set_editor_property('enable_density_scaling', False); eal.save_loaded_asset(ft, False)
            IFA.remove_all_instances(world, ft); IFA.add_instances(world, ft, l); planted[name] += len(l)
    rocks = meshes('rock_moss_set_01', 'rock_moss_set_02')
    big, small = [], []
    for x, y, z, r, i, d in stones:
        k = rnd.randrange(len(rocks)); b = rocks[k].get_bounds(); size = r / max(b.box_extent.x, b.box_extent.y)
        (big if r >= 28 else small).append((k, x, y, z - (b.origin.z - b.box_extent.z) * size - .5 * b.box_extent.z * size, size, None))
    plant('StreamRock', rocks, big, 30000, hard=True); plant('StreamStone', rocks, small, 9000)
    def along(per_metre, low, high):   # places up the banks: low, high as parts of the bank
        for q in rows:
            if rnd.random() < per_metre * .25:
                k = rnd.randrange(2); d = (-1, 1)[k] * (q['half'] + q['banks'][k] * rnd.uniform(low, high)); x, y = q['x'] + q['sx'] * d, q['y'] + q['sy'] * d
                yield x, y, dug(x, y)
    ferns, nettles, grass, shrubs = meshes('fern_02'), meshes('nettle_plant'), meshes('grass_medium_02'), meshes('shrub_02', 'shrub_03')
    def some(pool, places, lo, hi, clump=1):
        out = []
        for x, y, z in places:
            for _ in range(rnd.randint(1, clump)):
                px, py = x + rnd.gauss(0, 45) * (clump > 1), y + rnd.gauss(0, 45) * (clump > 1)
                if not s.by(u.Vector(px, py, 0), 25): out.append((rnd.randrange(len(pool)), px, py, dug(px, py) - 2, rnd.uniform(lo, hi), None))
        return out
    plant('StreamFern', ferns, some(ferns, along(.9, .45, 1.5), .8, 1.7, 3), 6500, shadow=False)
    plant('StreamNettle', nettles, some(nettles, along(.25, .6, 1.6), .8, 1.3, 4), 5000, shadow=False)
    plant('StreamGrass', grass, some(grass, along(2.6, .3, 1.15), 1.1, 2., 3), 5000, shadow=False)
    plant('StreamShrub', shrubs, some(shrubs, along(.1, .9, 1.8), .8, 1.5), 9000)
    # Two dead firs lie across it, where the banks are level: a way over without wet feet.
    trunks = meshes('dead_tree_trunk', 'dead_tree_trunk_02')
    for n, at in enumerate((3300, -7600)):
        q = min((q for q in rows if abs(q['x'] - at) < 1100 and q['white'] < .3), key=lambda q: abs(ground(q['x'] + q['sx'] * (q['half'] + 260), q['y'] + q['sy'] * (q['half'] + 260)) - ground(q['x'] - q['sx'] * (q['half'] + 260), q['y'] - q['sy'] * (q['half'] + 260))) + max(q['banks']) * .2)
        m = trunks[n % len(trunks)]; b = m.get_bounds(); flat = b.box_extent.x >= b.box_extent.y
        size = max(.8, (2 * q['half'] + sum(q['banks']) + 160) / (2 * max(b.box_extent.x, b.box_extent.y)))
        ends = [ground(q['x'] + q['sx'] * k * (q['half'] + q['banks'][k > 0] + 40), q['y'] + q['sy'] * k * (q['half'] + q['banks'][k > 0] + 40)) for k in (-1, 1)]
        yaw = math.degrees(math.atan2(q['sy'], q['sx'])) + (0 if flat else 90)
        a = acts.spawn_actor_from_object(m, u.Vector(q['x'], q['y'], sum(ends) / 2 - (b.origin.z - b.box_extent.z) * size - 12 * size), u.Rotator(0, 0, yaw))
        a.set_actor_scale3d(u.Vector(size, size, size)); a.tags = [TAG, 'Log']; a.static_mesh_component.set_mobility(u.ComponentMobility.STATIC)
        u.log_warning(f"WWS a trunk across at {q['x']:.0f} {q['y']:.0f}, size {size:.2f}")
    assert u.GenesisSession.bake_landscape(land), 'no grass'
    assert les.save_current_level()
    u.log_warning(f'WWS laid: {dict(planted)}')

if not LOOK: lay()
