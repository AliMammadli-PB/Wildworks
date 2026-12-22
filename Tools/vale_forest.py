"""Makes Fir Vale a forest: takes most of the loose rock off the map, and plants firs, saplings and undergrowth thickly over
the 200 m square the game is played in and the land that is seen around it. The start, the meadow beside it and the beds
keep their open ground, and everything placed by hand stays where it is (only rocks are taken).
Trees inside the square are actors, so each can be felled; the wood beyond it and the undergrowth are foliage, which is cheap.
Run again it first removes what it planted before (tag ValeForest, foliage types under /Game/Genesis/Vale). Poly Haven (CC0).
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/vale_forest.py -unattended -AllowCommandletRendering [-wwlist]"""
import collections, math, random
import unreal as u

CX, CY, HALF = 6000, 12000, 10000          # GXVale in GenesisPlay.cpp
OPEN = (1400, 8000, 5600, 12400)           # the meadow to build on (vale_square.py)
TAG, DEST = 'ValeForest', '/Game/Genesis/Vale'
KEPT = 'ValeKept'                          # a rock that stays: running again takes no more of them
# The beds and the oil seep the game finds by itself (FindBeds, FindOil in GenesisCamp.cpp) are not marked on the map. They
# are kept in every save made so far, so no tree may ever stand there: x, y, radius, from the log of a new game.
FOUND = [(8511, 8012, 900), (3965, 5051, 1400), (-1854, 19715, 1300), (7376, 4917, 1300), (-2299, 7925, 1300), (4854, 12368, 700)]
KEEP = .16                                 # of the rocks
ROCKS = ('rock_', 'boulder_', 'stone_01', 'namaqualand_', 'mountainside', 'moon_rock')
LIST = '-wwlist' in u.SystemLibrary.get_command_line().lower()
eal, tools = u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
les, acts = u.get_editor_subsystem(u.LevelEditorSubsystem), u.get_editor_subsystem(u.EditorActorSubsystem)
assert les.load_level('/Game/Maps/FirVale')
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
rnd = random.Random(41)
IFA = u.InstancedFoliageActor

def folder(a):
    m = a.static_mesh_component.static_mesh if isinstance(a, u.StaticMeshActor) else None
    p = m.get_path_name() if m else ''
    return p.split('/Game/Props/')[1].split('/')[0] if '/Game/Props/' in p else p.rsplit('/', 1)[-1]

every = acts.get_all_level_actors()
inside = lambda x, y, pad=0: abs(x - CX) < HALF + pad and abs(y - CY) < HALF + pad
have = collections.Counter((folder(a), inside(a.get_actor_location().x, a.get_actor_location().y)) for a in every if isinstance(a, u.StaticMeshActor))
u.log_warning(f'WWF before: {sorted(have.items())}')
u.log_warning(f'WWF kinds of actor: {dict(collections.Counter(type(a).__name__ for a in every))}')
if not LIST:
    gone = kept = 0
    for a in every:
        if a.actor_has_tag(TAG): acts.destroy_actor(a); continue
        if not isinstance(a, u.StaticMeshActor) or not folder(a).startswith(ROCKS): continue
        if a.actor_has_tag(KEPT): kept += 1; continue
        o, e = a.get_actor_bounds(False)
        wide = 2 * max(e.x, e.y, e.z)
        if rnd.random() < (KEEP if wide < 420 else KEEP * .5): a.tags = list(a.tags) + [KEPT]; kept += 1
        else: acts.destroy_actor(a); gone += 1
    u.log_warning(f'WWF rocks: {gone} taken away, {kept} left')

    every = acts.get_all_level_actors()
    solid = [a for a in every if isinstance(a, u.StaticMeshActor)]
    beds = [(a.get_actor_location(), a.get_actor_scale3d().x * 100) for a in every if isinstance(a, u.TargetPoint) and len(a.tags) and str(a.tags[0]) in ('Deposit', 'Mud')] + [(u.Vector(x, y, 0), r) for x, y, r in FOUND]
    mud = [(a.get_actor_location(), a.get_actor_scale3d().x * 100) for a in every if isinstance(a, u.TargetPoint) and len(a.tags) and str(a.tags[0]) == 'Mud']
    start = next(a.get_actor_location() for a in every if isinstance(a, u.PlayerStart))
    trunks = [(a.get_actor_location().x, a.get_actor_location().y) for a in solid if folder(a) == 'fir_tree_01']
    fix = [a for a in solid]
    def ground(x, y):
        r = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, 20000), u.Vector(x, y, -20000), u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, fix, u.DrawDebugTrace.NONE, True)
        t = r.to_tuple() if r else None
        return (t[4], t[6]) if t else (None, None)
    noise = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0, 6.28)) for _ in range(9)]
    def thick(x, y):   # 0 a glade, 1 deep wood: a few slow waves crossing each other
        return .5 + .5 * math.sin(sum(math.sin((x * a + y * b) / 1500 + c) for a, b, c in noise) * .9)
    def free(x, y, pad):
        if OPEN[0] - pad < x < OPEN[2] + pad and OPEN[1] - pad < y < OPEN[3] + pad: return False
        if math.hypot(x - start.x, y - start.y) < 900 + pad: return False
        return all(math.hypot(x - p.x, y - p.y) > r + pad for p, r in beds)
    firs = [u.load_asset(f'/Game/Props/fir_tree_01/StaticMeshes/SM_Fir_{k}') for k in 'ABC']
    assert all(firs)
    near = collections.defaultdict(list)
    for x, y in trunks: near[(int(x // 600), int(y // 600))].append((x, y))
    def room(x, y, d):
        i, j = int(x // 600), int(y // 600)
        return all(math.hypot(x - a, y - b) > d for p in (-1, 0, 1) for q in (-1, 0, 1) for a, b in near[(i + p, j + q)])
    def upright(mesh, x, y, scale, sink):
        p, n = ground(x, y)
        if p is None or n.z < .78: return None
        b = mesh.get_bounds()
        return u.Transform(u.Vector(x, y, p.z - (b.origin.z - b.box_extent.z) * scale - sink), u.Rotator(rnd.uniform(-2, 2), rnd.uniform(-2, 2), rnd.uniform(0, 360)), u.Vector(scale, scale, scale))
    def scale_of(mesh):   # 9 to 19 m tall
        return rnd.triangular(900, 1900, 1350) / (2 * mesh.get_bounds().box_extent.z)

    def kind(name, mesh, cull, solid_=False, shadow=True):
        path = f'{DEST}/FT_{name}'
        ft = u.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(f'FT_{name}', DEST, u.FoliageType_InstancedStaticMesh, u.FoliageType_InstancedStaticMeshFactory())
        ft.set_editor_property('mesh', mesh)
        ft.set_editor_property('cull_distance', u.Int32Interval(int(cull * .7), cull))
        ft.set_editor_property('cast_shadow', shadow)
        body = ft.get_editor_property('body_instance')
        body.set_editor_property('collision_profile_name', 'BlockAll' if solid_ else 'NoCollision')
        ft.set_editor_property('body_instance', body)
        ft.set_editor_property('enable_density_scaling', not solid_)
        eal.save_loaded_asset(ft, False)
        IFA.remove_all_instances(world, ft)
        return ft

    planted = collections.Counter()
    # The wood of the square: actors, felled one by one.
    tries = 0
    while planted['Fir'] < 190 and tries < 9000:
        tries += 1
        x, y = CX + rnd.uniform(-1, 1) * (HALF - 150), CY + rnd.uniform(-1, 1) * (HALF - 150)
        t = thick(x, y)
        if t < .38 or rnd.random() > t or not free(x, y, 350) or not room(x, y, 330 + 380 * (1 - t)): continue
        mesh = rnd.choice(firs)
        at = upright(mesh, x, y, scale_of(mesh), 22)
        if not at: continue
        a = acts.spawn_actor_from_object(mesh, at.translation, at.rotation.rotator())
        a.set_actor_scale3d(at.scale3d); a.tags = [TAG, 'Fir']; a.set_folder_path(f'{TAG}/Fir')
        a.static_mesh_component.set_mobility(u.ComponentMobility.STATIC)
        near[(int(x // 600), int(y // 600))].append((x, y)); trunks.append((x, y)); fix.append(a); planted['Fir'] += 1
    # Around it, out of reach: the same firs as foliage, so that wherever the land shows there is a wood on it. Close by the
    # trees stand near enough to hide the plain; further off they thin out, up to 450 m.
    out = collections.defaultdict(list)
    for reach, most, apart in ((7000, 1000, 400), (38000, 2400, 620)):
        made = tries = 0
        while made < most and tries < most * 12:
            tries += 1
            x, y = CX + rnd.uniform(-1, 1) * (HALF + reach), CY + rnd.uniform(-1, 1) * (HALF + reach)
            if inside(x, y, 100) or not room(x, y, apart) or reach > 7000 and (inside(x, y, 6500) or thick(x / 3, y / 3) < .3): continue
            i = rnd.randrange(3); at = upright(firs[i], x, y, scale_of(firs[i]), 22)
            if at: out[i].append(at); near[(int(x // 600), int(y // 600))].append((x, y)); made += 1
    for i, l in out.items(): IFA.add_instances(world, kind(f'FarFir{i}', firs[i], 120000), l); planted['FarFir'] += len(l)
    # Young firs, 2 to 5 m, fill the gaps between those trunks at the height of the eye: there the bare sky showed through.
    reg = u.AssetRegistryHelpers.get_asset_registry()
    young = [d.get_asset() for d in reg.get_assets_by_path('/Game/Props/fir_sapling', recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']
    out = collections.defaultdict(list); made = tries = 0
    while made < 900 and tries < 12000:
        tries += 1
        x, y = CX + rnd.uniform(-1, 1) * (HALF + 6000), CY + rnd.uniform(-1, 1) * (HALF + 6000)
        if inside(x, y, 60) or not room(x, y, 160): continue
        i = rnd.randrange(len(young)); at = upright(young[i], x, y, rnd.triangular(200, 500, 300) / (2 * young[i].get_bounds().box_extent.z), 6)
        if at: out[i].append(at); made += 1
    for i, l in out.items(): IFA.add_instances(world, kind(f'YoungFir{i}', young[i], 26000), l); planted['YoungFir'] += len(l)
    # Undergrowth, thickest under the trees and round the mud.
    meshes = lambda *f: [d.get_asset() for n in f for d in reg.get_assets_by_path(f'/Game/Props/{n}', recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']
    wet = lambda x, y: any(math.hypot(x - p.x, y - p.y) < r + 500 for p, r in mud)
    pit = lambda x, y: any(math.hypot(x - p.x, y - p.y) < r * .8 for p, r in mud)
    def under(name, pool, n, lo, hi, cull, shadow=True, by_tree=.7, clump=1, lie=False):
        got = collections.defaultdict(list); total = tries = 0
        while total < n and tries < n * 12:
            tries += 1
            if rnd.random() < by_tree and trunks:
                x, y = rnd.choice(trunks); a, d = rnd.uniform(0, 6.28), rnd.uniform(70, 420); x, y = x + math.cos(a) * d, y + math.sin(a) * d
            else: x, y = CX + rnd.uniform(-1, 1) * HALF, CY + rnd.uniform(-1, 1) * HALF
            if not inside(x, y, 1500) or not free(x, y, 60) and not wet(x, y) or pit(x, y) and not lie: continue
            for _ in range(rnd.randint(1, clump)):
                px, py = x + rnd.gauss(0, 70) * (clump > 1), y + rnd.gauss(0, 70) * (clump > 1)
                p, q = ground(px, py)
                if p is None or q.z < .7: continue
                s = rnd.uniform(lo, hi); i = rnd.randrange(len(pool))
                rot = u.MathLibrary.make_rot_from_zx(q, u.Vector(rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) if lie else u.Rotator(rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd.uniform(0, 360))
                got[i].append(u.Transform(u.Vector(px, py, p.z - 2 * s), rot, u.Vector(s, s, s))); total += 1
        for i, l in got.items(): IFA.add_instances(world, kind(f'{name}{i}', pool[i], cull, shadow=shadow), l)
        planted[name] += total
    under('Fern', meshes('fern_02'), 1500, .8, 1.7, 5500, shadow=False, clump=4)
    under('Nettle', meshes('nettle_plant'), 380, .8, 1.4, 4500, shadow=False, by_tree=.4, clump=5)
    under('Sapling', meshes('fir_sapling', 'pine_sapling_small'), 260, .7, 1.7, 12000, by_tree=.55)
    under('Shrub', meshes('shrub_02', 'shrub_03', 'shrub_04'), 300, .8, 1.6, 8000, by_tree=.5, clump=2)
    under('Twigs', meshes('dry_branches_medium_01'), 330, .7, 1.4, 5000, shadow=False, by_tree=.85, lie=True)
    under('Roots', meshes('single_root', 'root_cluster_01'), 60, .6, 1.1, 7000, by_tree=.9, lie=True)
    under('Flower', meshes('celandine_01', 'periwinkle_plant'), 420, .8, 1.4, 3500, shadow=False, by_tree=.25, clump=6)

    fog = next((a for a in every if isinstance(a, u.ExponentialHeightFog)), None)
    if fog:   # light through the trees: rays and depth, not a white wall
        c = fog.component
        for k, v in dict(fog_density=.034, fog_height_falloff=.05, enable_volumetric_fog=True, volumetric_fog_scattering_distribution=.55, volumetric_fog_extinction_scale=.55, volumetric_fog_distance=9000.,
                         # the sky's average is darker and bluer than its rim, and stood as a dark band where the land ends
                         sky_atmosphere_ambient_contribution_color_scale=u.LinearColor(2.1, 1.95, 1.75, 1)).items():
            try: c.set_editor_property(k, v)
            except Exception as e: u.log_warning(f'WWF fog {k}: {e}')
    assert u.GenesisSession.bake_landscape(next(a for a in every if isinstance(a, u.Landscape))), 'no grass'   # by the material as it is now
    assert les.save_current_level()
    u.log_warning(f'WWF planted {dict(planted)}; {len(trunks)} trees near the square')
