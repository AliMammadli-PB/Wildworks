"""Undergrowth, more firs and boulders for the wide part of Fir Vale: the 520 m square played on (ValeHalf in GenesisSession.h) outside the
200 m of Tools/vale_forest.py, which it leaves exactly as it is. All of it is foliage; the game itself turns the firs near the player
into trees that can be felled (Lend in GenesisWild.cpp). Run again it first removes what it planted before.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/vale_wide.py -unattended -AllowCommandletRendering"""
import collections, math, random
import unreal as u

CX, CY, NEAR, HALF = 6000, 12000, 10000, 26000
DEST = '/Game/Genesis/ValeWide'
eal, tools = u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
les, acts = u.get_editor_subsystem(u.LevelEditorSubsystem), u.get_editor_subsystem(u.EditorActorSubsystem)
assert les.load_level('/Game/Maps/FirVale')
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
rnd = random.Random(97)
IFA = u.InstancedFoliageActor
solid = [a for a in acts.get_all_level_actors() if isinstance(a, u.StaticMeshActor)]
out = lambda x, y, pad=0: max(abs(x - CX), abs(y - CY)) > NEAR + pad
reg = u.AssetRegistryHelpers.get_asset_registry()
meshes = lambda *f: [d.get_asset() for n in f for d in reg.get_assets_by_path(f'/Game/Props/{n}', recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']

def ground(x, y):
    r = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, 20000), u.Vector(x, y, -20000), u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, solid, u.DrawDebugTrace.NONE, True)
    t = r.to_tuple() if r else None
    return (t[4], t[6]) if t else (None, None)

def kind(name, mesh, cull, shadow=True):
    path = f'{DEST}/FT_{name}'
    ft = u.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(f'FT_{name}', DEST, u.FoliageType_InstancedStaticMesh, u.FoliageType_InstancedStaticMeshFactory())
    ft.set_editor_property('mesh', mesh)
    ft.set_editor_property('cull_distance', u.Int32Interval(int(cull * .7), cull))
    ft.set_editor_property('cast_shadow', shadow)
    body = ft.get_editor_property('body_instance'); body.set_editor_property('collision_profile_name', 'NoCollision'); ft.set_editor_property('body_instance', body)
    ft.set_editor_property('enable_density_scaling', cull < 20000)
    eal.save_loaded_asset(ft, False)
    IFA.remove_all_instances(world, ft)
    return ft

# The firs that are there already: more go between them, in stands with clearings, and the undergrowth gathers at their feet.
trunks, near = [], collections.defaultdict(list)
def note(x, y): trunks.append((x, y)); near[(int(x // 600), int(y // 600))].append((x, y))
for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
    m = c.static_mesh
    if c.get_world() != world or not m or not m.get_name().startswith('SM_Fir_') or 'ValeWide' in c.get_path_name(): continue
    for i in range(c.get_instance_count()):
        t = c.get_instance_transform(i, True); t = t[-1] if isinstance(t, tuple) else t
        if t: note(t.translation.x, t.translation.y)
u.log_warning(f'WWW {len(trunks)} far firs stand already')
assert trunks, 'run vale_forest.py first'
def room(x, y, d):
    i, j = int(x // 600), int(y // 600)
    return all(math.hypot(x - a, y - b) > d for p in (-1, 0, 1) for q in (-1, 0, 1) for a, b in near[(i + p, j + q)])
waves = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0, 6.28)) for _ in range(9)]
thick = lambda x, y: .5 + .5 * math.sin(sum(math.sin((x * a + y * b) / 2600 + c) for a, b, c in waves) * .9)
# Four woods, one to each side, that run into one another: a stony heath to the east, a tall old wood to the south (+Y), a wet hollow full of
# ferns to the west, a meadow with flowers and lone trees to the north. How much of each planting a side carries, against the count asked for:
SIDES = ('heath', 'old', 'fen', 'meadow')
WANT = dict(WideFir=(.25, 1, .45, .12), WideYoung=(.7, .5, .6, .25), WideRock=(1, .15, .1, .12), WideFern=(.06, .5, 1, .05), WideNettle=(.1, .3, 1, .2),
            WideShrub=(.8, .2, .7, .5), WideTwigs=(.4, 1, .6, .1), WideRoots=(.3, 1, .7, 0), WideFlower=(.15, .05, .3, 1))
def here(name, x, y):
    """The chance that a plant of this kind is wanted at a place: between two sides it is a mix of both."""
    a = (math.degrees(math.atan2(y - CY, x - CX)) + 14 * math.sin((x + 2 * y) / 3100)) % 360 / 90; i = int(a); f = a - i; f = f * f * (3 - 2 * f); w = WANT[name]
    return w[i % 4] * (1 - f) + w[(i + 1) % 4] * f
firs = [u.load_asset(f'/Game/Props/fir_tree_01/StaticMeshes/SM_Fir_{k}') for k in 'ABC']
planted = collections.Counter()

def scatter(name, pool, n, size, cull, shadow=True, by_tree=.6, clump=1, slope=.72, apart=0, lie=False, sink=2, woods=None):
    """size: a scale's low and high, or with woods the height in cm of a tree."""
    got = collections.defaultdict(list); total = tries = 0
    while total < n and tries < n * 30:
        tries += 1
        if rnd.random() < by_tree: a, d = rnd.uniform(0, 6.28), rnd.uniform(80, 520); x, y = rnd.choice(trunks); x, y = x + math.cos(a) * d, y + math.sin(a) * d
        else: x, y = CX + rnd.uniform(-1, 1) * (HALF + 1500), CY + rnd.uniform(-1, 1) * (HALF + 1500)
        if max(abs(x - CX), abs(y - CY)) > HALF + 1500 or not out(x, y, 120) or rnd.random() > here(name, x, y): continue
        if woods and (thick(x, y) < .3 or not room(x, y, apart)): continue
        for _ in range(rnd.randint(1, clump)):
            px, py = x + rnd.gauss(0, 85) * (clump > 1), y + rnd.gauss(0, 85) * (clump > 1)
            p, q = ground(px, py)
            if p is None or q.z < slope: continue
            i = rnd.randrange(len(pool)); b = pool[i].get_bounds()
            s = rnd.triangular(*size) / (2 * b.box_extent.z) if woods else rnd.uniform(*size)
            rot = u.MathLibrary.make_rot_from_zx(q, u.Vector(rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) if lie else u.Rotator(rnd.uniform(-4, 4), rnd.uniform(-4, 4), rnd.uniform(0, 360))
            foot = (b.origin.z - b.box_extent.z) * s if woods else 0
            got[i].append(u.Transform(u.Vector(px, py, p.z - foot - sink * s), rot, u.Vector(s, s, s))); total += 1
            if woods: note(px, py)
    for i, l in got.items(): IFA.add_instances(world, kind(f'{name}{i}', pool[i], cull, shadow), l)
    planted[name] += total

scatter('WideFir', firs, 1100, (900, 2100, 1450), 120000, by_tree=0, apart=420, slope=.78, sink=22, woods=True)

def giants(n, near):
    """The old ones: firs of 30 to 45 m, more than twice as thick for their height as the rest, so the trunk is one to one and a half metres through.
    Most stand in the old wood; a few (near) in the first 200 m, away from the start and every bed, to be seen on the first day."""
    beds = [(a.get_actor_location(), a.get_actor_scale3d().x * 100) for a in acts.get_all_level_actors() if isinstance(a, u.TargetPoint) and len(a.tags) and str(a.tags[0]) in ('Deposit', 'Mud')]
    beds = [(b.x, b.y, r) for b, r in beds] + [(8511, 8012, 900), (3965, 5051, 1400), (-1854, 19715, 1300), (7376, 4917, 1300), (-2299, 7925, 1300), (4854, 12368, 700)]   # FOUND in vale_forest.py
    things = [(a.get_actor_location(), a.get_actor_bounds(False)[1]) for a in solid]
    got, stood = collections.defaultdict(list), []
    # Not the third fir: its scan has a piece of the ground round the foot, which stands up like a mat at this size.
    for close in (True, False):
        want = near if close else n; tries = 0
        while want and tries < 6000:
            tries += 1
            if close: a, d = rnd.uniform(0, 6.28), rnd.uniform(4200, 9400); x, y = CX + math.cos(a) * d, CY + math.sin(a) * d
            else: x, y = CX + rnd.uniform(-1, 1) * HALF, CY + rnd.uniform(-1, 1) * HALF
            if not close and (not out(x, y, 300) or rnd.random() > here('WideFir', x, y)): continue
            if (1100 < x < 5900 and 7700 < y < 12700) or any(math.hypot(x - a, y - b) < r + 500 for a, b, r in beds): continue   # the meadow and the beds
            if not room(x, y, 330) or any(math.hypot(x - a, y - b) < (1800 if close else 1300) for a, b in stood): continue
            if any(abs(x - p.x) < e.x + 160 and abs(y - p.y) < e.y + 160 and e.x < 2500 for p, e in things): continue
            p, q = ground(x, y)
            if p is None or q.z < .86: continue
            i = rnd.randrange(2); b = firs[i].get_bounds(); s = rnd.triangular(3000, 4500, 3600) / (2 * b.box_extent.z); w = s * rnd.uniform(2.1, 2.6)   # the model's trunk is only 11 cm in radius for its 12 to 17 m
            got[i].append(u.Transform(u.Vector(x, y, p.z - (b.origin.z - b.box_extent.z) * s - 45), u.Rotator(0, 0, rnd.uniform(0, 360)), u.Vector(w, w, s)))
            note(x, y); stood.append((x, y)); want -= 1; planted['Giant'] += 1
            if close: u.log_warning(f'WWW giant near the start at {x:.0f} {y:.0f}')
    for i, l in got.items(): IFA.add_instances(world, kind(f'WideGiant{i}', firs[i], 150000), l)
giants(70, 9)
scatter('WideYoung', meshes('fir_sapling'), 1000, (180, 480, 290), 24000, by_tree=.7, apart=170, sink=6, woods=True)
scatter('WideRock', meshes('rock_moss_set_01', 'rock_moss_set_02'), 700, (.5, 1.9), 26000, by_tree=.35, clump=3, slope=.6, sink=18)
scatter('WideFern', meshes('fern_02'), 6000, (.8, 1.7), 5000, False, .75, 4)
scatter('WideNettle', meshes('nettle_plant'), 1600, (.8, 1.4), 4200, False, .4, 5)
scatter('WideShrub', meshes('shrub_02', 'shrub_03', 'shrub_04'), 1300, (.8, 1.7), 8000, True, .5, 2)
scatter('WideTwigs', meshes('dry_branches_medium_01'), 1100, (.7, 1.4), 4600, False, .85, lie=True)
scatter('WideRoots', meshes('single_root', 'root_cluster_01'), 200, (.6, 1.1), 6500, by_tree=.9, lie=True)
scatter('WideFlower', meshes('celandine_01', 'periwinkle_plant', 'dandelion_01'), 3600, (.8, 1.4), 3300, False, .12, 7)
assert les.save_current_level()
u.log_warning(f'WWW planted {dict(planted)}')
