"""The wide part of Fir Vale: the 520 m square played on (ValeHalf in GenesisSession.h) outside the 200 m of Tools/vale_forest.py, which it
leaves exactly as it is. Undergrowth, more firs, boulders, dead trunks, and one landmark to each of its four sides. The plants are foliage; the
game itself turns the firs near the player into trees that can be felled (Lend in GenesisWild.cpp). Run again it first removes what it planted
before; the stream (Tools/vale_stream.py) stays, and nothing is set in its water. The sides are told apart by what grows there, and in the game
by their air, light and sound (UGenesisSession::SideShare, the same sum as `shares` below).
Before it: the game once with -gxplaces on a new game (Saved/vale_places.json: what the landmarks keep clear of).
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/vale_wide.py -unattended -AllowCommandletRendering"""
import collections, json, math, random
from pathlib import Path
import unreal as u

CX, CY, NEAR, HALF = 6000, 12000, 10000, 26000
DEST = '/Game/Genesis/ValeWide'
eal, tools = u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
les, acts = u.get_editor_subsystem(u.LevelEditorSubsystem), u.get_editor_subsystem(u.EditorActorSubsystem)
assert les.load_level('/Game/Maps/FirVale')
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
rnd = random.Random(97)
IFA = u.InstancedFoliageActor
out = lambda x, y, pad=0: max(abs(x - CX), abs(y - CY)) > NEAR + pad
reg = u.AssetRegistryHelpers.get_asset_registry()
meshes = lambda *f: [d.get_asset() for n in f for d in reg.get_assets_by_path(f'/Game/Props/{n}', recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']
kinds = lambda word: [d.get_asset() for d in reg.get_assets_by_path('/Game/Genesis', recursive=True) if str(d.asset_name).startswith('FT_' + word)]
firs = [u.load_asset(f'/Game/Props/fir_tree_01/StaticMeshes/SM_Fir_{k}') for k in 'ABC']
planted = collections.Counter()

def standing():
    """Every fir that is foliage: the name of its mesh, its place."""
    for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
        m = c.static_mesh
        if c.get_world() != world or not m or not m.get_name().startswith('SM_Fir_'): continue
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True); t = t[-1] if isinstance(t, tuple) else t
            if t: yield m.get_name(), t

# ---- what this file set here before goes first; but the giants of the first wood stay where they are: people have built beside them
known = [(n, t) for n, t in standing() if t.scale3d.x > 1.8 * t.scale3d.z and not out(t.translation.x, t.translation.y)]
for ft in kinds('Wide'): IFA.remove_all_instances(world, ft)
for a in list(acts.get_all_level_actors()):
    if 'ValeWide' in [str(t) for t in a.tags]: acts.destroy_actor(a)
solid = [a for a in acts.get_all_level_actors() if isinstance(a, u.StaticMeshActor)]
points = [a for a in acts.get_all_level_actors() if isinstance(a, u.TargetPoint) and len(a.tags)]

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
    return ft

# ---- the four sides
# Four woods that run into one another: a stony heath to the east, a tall old wood to the south (+Y), a wet hollow full of ferns to the west, a
# meadow with flowers and lone trees to the north. How much of each planting a side carries, against the count asked for:
SIDES = ('heath', 'old', 'fen', 'meadow')
WANT = dict(WideFir=(.05, 1, .22, .02), WideYoung=(.5, .15, .5, .08), WideRock=(1, .08, .05, .03), WideFern=(0, .25, 1, 0), WideNettle=(.05, .15, 1, .1),
            WideShrub=(1, .05, .5, .25), WideTwigs=(.3, 1, .6, .05), WideRoots=(.2, 1, .7, 0), WideFlower=(.05, 0, .1, 1), FarFir=(.1, 1, .4, .05))
def shares(x, y):
    """How much of each side there is at a place. Two fifths of every quarter is the change from one to the next, the rest is one side alone."""
    a = (math.degrees(math.atan2(y - CY, x - CX)) + 14 * math.sin((x + 2 * y) / 3100)) % 360 / 90; i = int(a) % 4
    f = max(0, min(1, (a % 1 - .3) / .4)); f = f * f * (3 - 2 * f)
    return [(1 - f) * (k == i) + f * (k == (i + 1) % 4) for k in range(4)]
def here(name, x, y):
    """The chance that a plant of this kind is wanted at a place."""
    return sum(p * q for p, q in zip(shares(x, y), WANT[name]))

# The stream, when it has been dug: its middle and half its width, by squares of 6 m.
brook = collections.defaultdict(list)
for a in acts.get_all_level_actors():
    if type(a).__name__ == 'WWStream':
        for v in a.get_editor_property('path'): brook[(int(v.x // 600), int(v.y // 600))].append((v.x, v.y, v.w))
def wet(x, y, pad):
    i, j = int(x // 600), int(y // 600)
    return any(math.hypot(x - a, y - b) < w + pad for p in (-1, 0, 1) for q in (-1, 0, 1) for a, b, w in brook[(i + p, j + q)])
trunks, near = [], collections.defaultdict(list)
def note(x, y): trunks.append((x, y)); near[(int(x // 600), int(y // 600))].append((x, y))
def room(x, y, d):
    i, j = int(x // 600), int(y // 600)
    return all(math.hypot(x - a, y - b) > d for p in (-1, 0, 1) for q in (-1, 0, 1) for a, b in near[(i + p, j + q)])

# ---- where the landmarks go: level ground 140 to 200 m from the middle, clear of the stream, the beds and the places a save keeps
saved = Path(u.Paths.project_saved_dir()) / 'vale_places.json'
taken = [tuple(p) for p in json.loads(saved.read_text())] if saved.exists() else []
if not taken: u.log_warning('WWW Saved/vale_places.json is missing: run the game once with -gxplaces on a new game')
beds = [(a.get_actor_location().x, a.get_actor_location().y, a.get_actor_scale3d().x * 100) for a in points if str(a.tags[0]) in ('Deposit', 'Mud')]
beds += [(8511, 8012, 900), (3965, 5051, 1400), (-1854, 19715, 1300), (7376, 4917, 1300), (-2299, 7925, 1300), (4854, 12368, 700)]   # FOUND in vale_forest.py
def site(side, reach):
    """Of the places tried the most level; of two as level, the higher."""
    best = None
    for _ in range(900):
        a, d = rnd.uniform(0, 6.28), rnd.uniform(14000, 20000); x, y = CX + math.cos(a) * d, CY + math.sin(a) * d
        if shares(x, y)[side] < .98 or max(abs(x - CX), abs(y - CY)) > HALF - 3000 or wet(x, y, 600) or any(math.hypot(x - p, y - q) < r + reach + 900 for p, q, r in taken + beds): continue
        zs = [ground(x + math.cos(t * .785) * reach * k, y + math.sin(t * .785) * reach * k)[0] for t in range(8) for k in (.5, 1)]
        if any(z is None for z in zs): continue
        zs = [z.z for z in zs]; score = max(zs) - min(zs) - .12 * sum(zs) / len(zs)
        if best is None or score < best[0]: best = (score, x, y)
    assert best, f'no level place for the {SIDES[side]}'
    return best[1:]
def bend():
    """The fen's: where the stream runs deepest into it."""
    rows = [p for l in brook.values() for p in l if shares(p[0], p[1])[2] > .98 and p[0] > CX - HALF + 3000 and out(p[0], p[1], 3500)]
    return min(rows, key=lambda p: abs(p[0] - (CX - 17500)))[:2] if rows else site(2, 900)
spots = [site(0, 900), site(1, 700), bend(), site(3, 1200)]
keep = [(*spots[0], 1150), (*spots[1], 750), (*spots[3], 3800)]   # nothing else is planted here
clear = lambda x, y: all(math.hypot(x - a, y - b) > r for a, b, r in keep)

# ---- the firs vale_forest.py set all round, as thick on every side: the heath and the meadow keep few of them, from 100 m out to the edge of the
# square; past it they are the wood on the horizon again. Which ones go hangs on the place alone, so a second run takes no more.
def chance(x, y): n = math.sin(round(x) * 12.9898 + round(y) * 78.233) * 43758.5453; return n - math.floor(n)
def stays(t):
    x, y = t.translation.x, t.translation.y
    return not out(x, y) or clear(x, y) and chance(x, y) < here('FarFir', x, y) + max(0, max(abs(x - CX), abs(y - CY)) - HALF) / 8000
far = collections.defaultdict(list)
for n, t in standing(): far[n].append(t)
assert far, 'run vale_forest.py first'
for ft in kinds('FarFir'):
    was = far[ft.get_editor_property('mesh').get_name()]; left = [t for t in was if stays(t)]
    IFA.remove_all_instances(world, ft); IFA.add_instances(world, ft, left)
    planted['FarFir'] += len(left); planted['FarFir taken out'] += len(was) - len(left)
    for t in left: note(t.translation.x, t.translation.y)

# ---- planting
waves = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0, 6.28)) for _ in range(9)]
thick = lambda x, y: .5 + .5 * math.sin(sum(math.sin((x * a + y * b) / 2600 + c) for a, b, c in waves) * .9)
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
            if not clear(px, py) or wet(px, py, 170 if woods else 30): continue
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

def giants(n):
    """The old ones: firs of 30 to 45 m, more than twice as thick for their height as the rest, so the trunk is one to one and a half metres through.
    Most stand in the old wood; nine in the first 200 m, to be seen on the first day, are kept from before. Three close together are the old wood's
    landmark, and one alone the meadow's."""
    got, stood = collections.defaultdict(list), []
    def plant(x, y, low, high, mode, p):
        i = rnd.randrange(2)   # not the third fir: its scan has a piece of the ground round the foot, which stands up like a mat at this size
        b = firs[i].get_bounds(); s = rnd.triangular(low, high, mode) / (2 * b.box_extent.z); w = s * rnd.uniform(2.1, 2.6)   # the model's trunk is only 11 cm in radius for its 12 to 17 m
        got[i].append(u.Transform(u.Vector(x, y, p.z - (b.origin.z - b.box_extent.z) * s - 45), u.Rotator(0, 0, rnd.uniform(0, 360)), u.Vector(w, w, s)))
        note(x, y); stood.append((x, y)); planted['Giant'] += 1
    for name, t in known: got['ABC'.index(name[-1])].append(t); note(t.translation.x, t.translation.y); planted['Giant'] += 1
    a = rnd.uniform(0, 6.28)
    for k in range(3): x, y = spots[1][0] + math.cos(a + k * 2.09) * 330, spots[1][1] + math.sin(a + k * 2.09) * 330; plant(x, y, 4200, 4900, 4500, ground(x, y)[0])
    plant(*spots[3], 4300, 4600, 4500, ground(*spots[3])[0])
    things = [(a.get_actor_location(), a.get_actor_bounds(False)[1]) for a in solid]
    want = n; tries = 0
    while want and tries < 6000:
        tries += 1; x, y = CX + rnd.uniform(-1, 1) * HALF, CY + rnd.uniform(-1, 1) * HALF
        if not out(x, y, 300) or rnd.random() > here('WideFir', x, y) or not clear(x, y) or wet(x, y, 260): continue
        if any(math.hypot(x - a, y - b) < r + 500 for a, b, r in beds) or not room(x, y, 330) or any(math.hypot(x - a, y - b) < 1300 for a, b in stood): continue
        if any(abs(x - p.x) < e.x + 160 and abs(y - p.y) < e.y + 160 and e.x < 2500 for p, e in things): continue
        p, q = ground(x, y)
        if p is None or q.z < .86: continue
        plant(x, y, 3000, 4500, 3600, p); want -= 1
    for i, l in got.items(): IFA.add_instances(world, kind(f'WideGiant{i}', firs[i], 150000), l)

def stand(mesh, x, y, tall, wide, sink, lean):
    """A long stone or a dead trunk set on its end, whichever way its model lies: its longest side up, the others not over wide."""
    e = mesh.get_bounds().box_extent; e = [e.x, e.y, e.z]; up = e.index(max(e)); s = tall / (2 * e[up])
    size = [s if k == up else min(s, wide / (2 * e[k])) for k in range(3)]
    tilt, spin = rnd.uniform(-lean, lean), rnd.uniform(0, 360)
    turn = u.Rotator(pitch=90 + tilt, yaw=spin, roll=0) if up == 0 else u.Rotator(pitch=0, yaw=spin, roll=90 + tilt) if up == 1 else u.Rotator(pitch=tilt, yaw=spin, roll=0)
    p, _ = ground(x, y)
    if p is None: return
    a = acts.spawn_actor_from_object(mesh, p, turn)
    a.set_actor_scale3d(u.Vector(*size)); a.static_mesh_component.set_mobility(u.ComponentMobility.STATIC)
    mid, half = a.get_actor_bounds(False); at = a.get_actor_location()
    a.set_actor_location(u.Vector(at.x + x - mid.x, at.y + y - mid.y, at.z + p.z - sink - (mid.z - half.z)), False, False)
    a.tags = ['ValeWide']; a.set_folder_path('ValeWide')

scatter('WideFir', firs, 850, (900, 2100, 1450), 120000, by_tree=0, apart=420, slope=.78, sink=22, woods=True)
giants(70)
scatter('WideYoung', meshes('fir_sapling'), 1000, (180, 480, 290), 24000, by_tree=.7, apart=170, sink=6, woods=True)
scatter('WideRock', meshes('rock_moss_set_01', 'rock_moss_set_02'), 700, (.5, 1.9), 26000, by_tree=.2, clump=3, slope=.6, sink=18)
scatter('WideFern', meshes('fern_02'), 6000, (.8, 1.7), 5000, False, .5, 4)
scatter('WideNettle', meshes('nettle_plant'), 1600, (.8, 1.4), 4200, False, .3, 5)
scatter('WideShrub', meshes('shrub_02', 'shrub_03', 'shrub_04'), 1300, (.8, 1.7), 8000, True, .2, 2)
scatter('WideTwigs', meshes('dry_branches_medium_01'), 1100, (.7, 1.4), 4600, False, .85, lie=True)
scatter('WideRoots', meshes('single_root', 'root_cluster_01'), 200, (.6, 1.1), 6500, by_tree=.9, lie=True)
blooms = meshes('celandine_01', 'periwinkle_plant', 'dandelion_01')
scatter('WideFlower', blooms, 900, (.8, 1.4), 3300, False, .12, 7)

# The meadow's flowers stand in beds of one kind, 5 to 12 m wide, with bare grass between.
got = collections.defaultdict(list); tries = 0
while planted['Bloom beds'] < 60 and tries < 6000:
    tries += 1; x, y = CX + rnd.uniform(-1, 1) * HALF, CY + rnd.uniform(-1, 1) * HALF
    if not out(x, y, 300) or shares(x, y)[3] < .8: continue
    i, r = rnd.randrange(len(blooms)), rnd.uniform(250, 600); planted['Bloom beds'] += 1
    for _ in range(int(r / 9)):
        px, py = x + rnd.gauss(0, r / 2), y + rnd.gauss(0, r / 2)
        if wet(px, py, 30): continue
        p, q = ground(px, py)
        if p is None or q.z < .72: continue
        s = rnd.uniform(.9, 1.6); got[i].append(u.Transform(u.Vector(px, py, p.z - 2), u.Rotator(rnd.uniform(-4, 4), rnd.uniform(-4, 4), rnd.uniform(0, 360)), u.Vector(s, s, s)))
for i, l in got.items(): IFA.add_instances(world, kind(f'WideBloom{i}', blooms[i], 9000, False), l); planted['Bloom'] += len(l)

# The fen's drowned wood: dead trunks still on their feet, most of them where the stream bends through it.
dead = meshes('dead_tree_trunk', 'dead_tree_trunk_02'); tries = 0
while planted['Dead trunk'] < 60 and tries < 6000:
    tries += 1
    x, y = (spots[2][0] + rnd.gauss(0, 900), spots[2][1] + rnd.gauss(0, 900)) if planted['Dead trunk'] < 26 else (CX + rnd.uniform(-1, 1) * HALF, CY + rnd.uniform(-1, 1) * HALF)
    if not out(x, y, 400) or shares(x, y)[2] < .9 or wet(x, y, 60) or not room(x, y, 260) or any(math.hypot(x - a, y - b) < r + 300 for a, b, r in taken + beds): continue
    stand(rnd.choice(dead), x, y, rnd.triangular(280, 820, 480), 95, 40, 9); note(x, y); planted['Dead trunk'] += 1

# The heath's ring: seven tall stones, a gap where one has gone.
stones = meshes('namaqualand_boulder_02', 'namaqualand_boulder_04', 'namaqualand_boulder_05')
for k in range(8):
    if k != 5: a = k * math.pi / 4 + rnd.uniform(-.06, .06); stand(rnd.choice(stones), spots[0][0] + math.cos(a) * 640, spots[0][1] + math.sin(a) * 640, rnd.uniform(390, 560), 250, 60, 5); planted['Ring'] += 1

for i, (x, y) in enumerate(spots):   # the game's compass and names go by these
    p, _ = ground(x, y); t = acts.spawn_actor_from_class(u.TargetPoint, p); t.tags = ['Side', str(i), 'ValeWide']; t.set_actor_label(f'Side_{SIDES[i]}'); t.set_folder_path('ValeWide')
    u.log_warning(f'WWW {SIDES[i]}: landmark at {x:.0f} {y:.0f}')
assert les.save_current_level()
u.log_warning(f'WWW planted {dict(planted)}')
