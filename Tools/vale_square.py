"""Furnishes the 100 m square of Fir Vale the game is played in for now (GXVale in GenesisPlay.cpp), in the open editor:
  exec(open(r'<repo>/Tools/vale_square.py').read())
The land is the map's own: a flat west half to build on, a hollow in the south-east (the mud), the foot of a hill in the east.
On it go a fir wood with saplings, deadwood (fallen trunks, stumps, roots, branches), undergrowth, flowers and rocks, thickest
in the 50 m around the hollow; the player start and the three deposits are brought inside. Everything placed is tagged
ValeSquare and filed under that outliner folder; running again removes it first. Poly Haven models only (CC0)."""
import math, random
import unreal as u

CX, CY, HALF = 6000, 12000, 5000
CORE = (7500, 13500, 2500)                 # the 50 m that is furnished in full
OPEN = (1400, 8000, 5600, 12400)           # x0 y0 x1 y1: kept clear, to build on
MUD = [(8800, 15900, 13), (8300, 14500, 6)]  # x y radius(m)
TAG = 'ValeSquare'
acts = u.get_editor_subsystem(u.EditorActorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
reg = u.AssetRegistryHelpers.get_asset_registry()
rnd = random.Random(4107)

for a in acts.get_all_level_actors():
    if a.actor_has_tag(TAG): acts.destroy_actor(a)

def meshes(folder):
    return [d.get_asset() for d in reg.get_assets_by_path(f'/Game/Props/{folder}', recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']

def ground(x, y):
    r = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, 20000), u.Vector(x, y, -20000), u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, placed, u.DrawDebugTrace.NONE, True)
    if not r: return None, None
    t = r.to_tuple()
    return t[4], t[6]

def in_open(x, y, pad=0): return OPEN[0] - pad < x < OPEN[2] + pad and OPEN[1] - pad < y < OPEN[3] + pad
def in_mud(x, y, pad=0): return any(math.hypot(x - mx, y - my) < r * 100 + pad for mx, my, r in MUD)
def spot(core=False, keep_open=True, mud=None):
    for _ in range(200):
        if core: x, y = CORE[0] + rnd.uniform(-1, 1) * CORE[2], CORE[1] + rnd.uniform(-1, 1) * CORE[2]
        else: x, y = CX + rnd.uniform(-1, 1) * (HALF - 150), CY + rnd.uniform(-1, 1) * (HALF - 150)
        if keep_open and in_open(x, y, 150): continue
        if mud is True and not in_mud(x, y): continue
        if mud is False and in_mud(x, y, -100): continue
        return x, y
    return None

placed, count = [], {}
def put(kind, mesh, x, y, scale, sink=0., lean=0., solid=True, slope=False, yaw=None, shadow=True):
    p, n = ground(x, y)
    if p is None or mesh is None: return None
    rot = u.Rotator(roll=rnd.uniform(-lean, lean), pitch=rnd.uniform(-lean, lean), yaw=rnd.uniform(0, 360) if yaw is None else yaw)   # Rotator's own order is roll, pitch, yaw
    if slope and n:   # lie on the ground as it lies
        rot = u.MathLibrary.make_rot_from_zx(n, u.Vector(math.cos(rnd.uniform(0, 6.28)), math.sin(rnd.uniform(0, 6.28)), 0))
    a = acts.spawn_actor_from_object(mesh, u.Vector(p.x, p.y, p.z - sink * scale), rot)
    if not a: return None
    a.set_actor_scale3d(u.Vector(scale, scale, scale))
    a.tags = [TAG, kind]
    a.set_folder_path(f'{TAG}/{kind}')
    c = a.static_mesh_component
    c.set_mobility(u.ComponentMobility.STATIC)
    if not solid: c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    if not shadow: c.set_cast_shadow(False)
    placed.append(a); count[kind] = count.get(kind, 0) + 1
    return a

fir, sap = meshes('fir_tree_01'), meshes('fir_sapling') + meshes('pine_sapling_small')
# The wood: stands of three to six firs, each stand with its saplings, none on the building ground or in the mud.
for _ in range(11):
    s = spot(mud=False)
    if not s: continue
    for _ in range(rnd.randint(3, 6)):
        x, y = s[0] + rnd.gauss(0, 420), s[1] + rnd.gauss(0, 420)
        if abs(x - CX) > HALF - 200 or abs(y - CY) > HALF - 200 or in_open(x, y, 250) or in_mud(x, y, 150): continue
        put('Fir', rnd.choice(fir), x, y, rnd.uniform(.8, 1.2), sink=26, lean=2.5)
    for _ in range(rnd.randint(2, 4)):
        x, y = s[0] + rnd.gauss(0, 520), s[1] + rnd.gauss(0, 520)
        if abs(x - CX) < HALF - 200 and abs(y - CY) < HALF - 200 and not in_open(x, y, 100):
            put('Sapling', rnd.choice(sap), x, y, rnd.uniform(.7, 1.4), sink=3, lean=4, solid=False)

def scatter(kind, folders, n, lo, hi, core_share=.6, **kw):
    pool = [m for f in folders for m in meshes(f)]
    if not pool: u.log_warning(f'WW vale: nothing in {folders}'); return
    for i in range(n):
        s = spot(core=rnd.random() < core_share, **{k: v for k, v in kw.items() if k in ('keep_open', 'mud')})
        if s: put(kind, rnd.choice(pool), s[0], s[1], rnd.uniform(lo, hi), **{k: v for k, v in kw.items() if k not in ('keep_open', 'mud')})

scatter('Trunk', ['dead_tree_trunk', 'dead_tree_trunk_02'], 9, .7, 1.1, slope=True, sink=4)
scatter('Stump', ['tree_stump_01', 'tree_stump_02'], 9, .28, .5, sink=6)
scatter('Root', ['root_cluster_01', 'single_root'], 12, .6, 1.1, slope=True, sink=3)
scatter('Branch', ['dry_branches_medium_01', 'dead_quiver_branch_01'], 70, .7, 1.3, slope=True, solid=False, core_share=.7)
scatter('Shrub', ['shrub_02', 'shrub_03', 'shrub_04', 'wild_rooibos_bush'], 46, .8, 1.5, solid=False, sink=2, mud=False)
scatter('Fern', ['fern_02', 'nettle_plant'], 110, .8, 1.5, solid=False, sink=1, shadow=False, core_share=.7, mud=False)
scatter('Flower', ['celandine_01', 'dandelion_01', 'periwinkle_plant'], 90, .8, 1.4, solid=False, shadow=False, keep_open=False, mud=False)
scatter('Rock', ['rock_07', 'rock_09', 'boulder_01'], 16, .35, .9, slope=True, sink=18)
scatter('Stone', ['stone_01', 'rock_moss_set_01', 'rock_moss_set_02', 'namaqualand_rocks_01'], 40, .3, .8, slope=True, sink=6, core_share=.7)
# The hollow: what a wet place gathers. Roots and branches half sunk, stones, no flowers.
scatter('MudWood', ['dry_branches_medium_01', 'single_root', 'root_cluster_01'], 22, .7, 1.2, slope=True, solid=False, sink=5, mud=True, core_share=1)
scatter('MudStone', ['stone_01', 'rock_moss_set_02'], 12, .25, .6, slope=True, sink=8, mud=True, core_share=1)

# Mud itself: where it is (the game's footsteps ask these points), and what it looks like (decals, when the material is there).
mud_mat = u.load_asset('/Game/Props/FX/M_MudPatch')
for mx, my, r in MUD:
    p, _ = ground(mx, my)
    t = acts.spawn_actor_from_class(u.TargetPoint, u.Vector(mx, my, p.z + 20))
    t.set_actor_scale3d(u.Vector(r, r, r)); t.tags = ['Mud', TAG]; t.set_actor_label(f'Mud_{int(r)}m'); t.set_folder_path(f'{TAG}/Mud')
    if mud_mat:
        for i in range(int(r * 1.4)):
            a, d = rnd.uniform(0, 6.28), rnd.uniform(0, 1) ** .7 * r * 100 * .85
            q, _ = ground(mx + math.cos(a) * d, my + math.sin(a) * d)
            dec = acts.spawn_actor_from_class(u.DecalActor, q, u.Rotator(roll=0, pitch=-90, yaw=rnd.uniform(0, 360)))
            dec.decal.set_decal_material(mud_mat)
            size = rnd.uniform(260, 520)
            dec.decal.set_editor_property('decal_size', u.Vector(120, size, size * rnd.uniform(.7, 1.2)))
            dec.tags = [TAG, 'MudDecal']; dec.set_folder_path(f'{TAG}/Mud')
            count['MudDecal'] = count.get('MudDecal', 0) + 1

# The start and the deposits come inside the square.
moved = []
for a in acts.get_all_level_actors():
    cls = type(a).__name__
    if cls == 'PlayerStart':
        p, _ = ground(4300, 10400); a.set_actor_location(u.Vector(p.x, p.y, p.z + 110), False, False); moved.append('PlayerStart')
    if cls == 'TargetPoint' and len(a.tags) > 1 and str(a.tags[0]) == 'Deposit':
        x, y = {'Stone': (2600, 8300), 'IronOre': (10200, 12300), 'Coal': (2600, 15800)}.get(str(a.tags[1]), (None, None))
        if x:
            p, _ = ground(x, y); a.set_actor_location(u.Vector(x, y, p.z), False, False)
            s = a.get_actor_scale3d()
            if s.x > 9: a.set_actor_scale3d(u.Vector(9, 9, 9))   # a bed 9 m across fits the square
            moved.append(f'{a.tags[1]} r{min(s.x, 9):.0f}m')
VALE_RESULT = f'WW vale square: {sum(count.values())} placed {dict(sorted(count.items()))}; moved {moved}; mud material {"yes" if mud_mat else "no"}'
u.log_warning(VALE_RESULT)
