"""Builds /Game/Maps/Forest: terrain, light, the camp, and the forest scattered on the ground.
Run after import_assets.py (delete Content/Maps/Forest.umap first if it exists):
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=Tools/build_level.py -unattended -nullrhi"""
import json, math, os, random
import unreal

GENESIS = os.getenv("GENESIS_MAP") in ("1", "Desert")   # GENESIS_MAP=1: the valley; GENESIS_MAP=Desert: the desert
DESERT = os.getenv("GENESIS_MAP") == "Desert"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
random.seed(2087)
T = json.load(open(os.path.join(ROOT, "Art/genesis/Desert.json" if DESERT else "Art/genesis/Valley.json" if GENESIS else "Art/export/terrain/heights.json")))
SIZE, N, HEIGHTS = T["size"], T["n"], T["heights"]


def ground(x, y):
    """Terrain height in cm at a position in cm (glTF flips Blender Y, and splits each quad on its 00-11 diagonal)."""
    fx = min(max((x / 100 + SIZE / 2) / SIZE * N, 0), N - 1e-6)
    fy = min(max((-y / 100 + SIZE / 2) / SIZE * N, 0), N - 1e-6)
    i, j, u, v = int(fx), int(fy), fx % 1, fy % 1
    h = HEIGHTS
    diagonal = min(u, v)
    return 100 * (h[j][i] * (1 - max(u, v)) + h[j][i + 1] * (u - diagonal)
                  + h[j + 1][i] * (v - diagonal) + h[j + 1][i + 1] * diagonal)


def mesh(folder, name=None):
    # A file with a single mesh is imported under the file's name, not the mesh's.
    m = unreal.load_asset(f"/Game/Props/{folder}/StaticMeshes/{name or folder}") or unreal.load_asset(f"/Game/Props/{folder}/StaticMeshes/{folder}")
    assert m, f"missing mesh {folder}/{name}"
    return m


def every(*folders, plants=False):
    """All meshes imported from these asset folders. plants: only those worth scattering by the hundred
    (the sets also hold thumb-sized tufts and a few very dense models)."""
    out = [unreal.load_asset(a.split(".")[0]) for f in folders for a in unreal.EditorAssetLibrary.list_assets(f"/Game/Props/{f}/StaticMeshes")]
    if plants:
        out = [m for m in out if m.get_bounds().box_extent.z > 4 and m.get_num_triangles(0) < 12000]
    assert out, f"no meshes in {folders}"
    return out


les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
assert les.new_level("/Game/Maps/Desert" if DESERT else "/Game/Maps/Genesis" if GENESIS else "/Game/Maps/Forest"), "could not create level"


def spawn(cls, x=0.0, y=0.0, z=None, yaw=0.0, lift=0.0):
    return actors.spawn_actor_from_class(cls, unreal.Vector(x, y, (ground(x, y) if z is None else z) + lift), unreal.Rotator(0, 0, yaw))


def prop(m, x, y, yaw=0.0, scale=1.0, lift=0.0, collide=True):
    a = spawn(unreal.StaticMeshActor, x, y, yaw=yaw, lift=lift)
    a.static_mesh_component.set_static_mesh(m)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    if not collide:
        a.static_mesh_component.set_collision_profile_name("NoCollision")
    return a


# ---- World ----
terrain = prop(unreal.load_asset("/Game/Genesis/Desert/StaticMeshes/Desert") if DESERT else unreal.load_asset("/Game/Genesis/Valley/StaticMeshes/Valley") if GENESIS else mesh("terrain"), 0, 0)
terrain.set_actor_label("Terrain")
terrain.set_editor_property("tags", ["Terrain"])
sun = spawn(unreal.DirectionalLight, z=3000)
sun.set_actor_rotation(unreal.Rotator(0, -38 if DESERT else -32, 40), False)  # low morning sun through the firs; long dune shadows
sun.light_component.set_editor_property("intensity", 7.0)
sun.light_component.set_editor_property("atmosphere_sun_light", True)
spawn(unreal.SkyAtmosphere, z=0)
spawn(unreal.SkyLight, z=3000).light_component.set_editor_property("real_time_capture", not GENESIS)
spawn(unreal.VolumetricCloud, z=0)
fog = spawn(unreal.ExponentialHeightFog, z=0).component
fog.set_editor_property("fog_density", 0.012 if DESERT else 0.035)  # dry air: you see the mesas across the plain
fog.set_editor_property("fog_height_falloff", 0.08)
fog.set_editor_property("enable_volumetric_fog", True)
ppv = spawn(unreal.PostProcessVolume, z=0)
ppv.set_editor_property("unbound", True)
pp = ppv.get_editor_property("settings")
pp.set_editor_property("override_auto_exposure_bias", True)
pp.set_editor_property("auto_exposure_bias", -0.4)  # the engine default washes the forest floor out
ppv.set_editor_property("settings", pp)
spawn(unreal.PlayerStart, -350, 0, lift=110)

# ---- Camp (the ground is flat within 18 m of the origin) ----
Station = unreal.load_class(None, "/Script/Wildworks.WWStation")


def station(kind, m, x, y, yaw=0.0, lift=0.0):
    s = spawn(Station, x, y, yaw=yaw, lift=lift)
    s.get_editor_property("mesh").set_static_mesh(m)
    s.set_editor_property("type", kind)
    return s


if not GENESIS:
    station(unreal.WWStationType.WORKBENCH, mesh("WoodenTable_03", "SM_Workbench"), 250, -220, yaw=20)
    prop(mesh("bench_vice_01", "SM_Vice"), 215, -235, yaw=20, lift=83)
    prop(mesh("Lantern_01", "SM_Lantern"), 290, -205, lift=83)
    # Loose things you can shove around.
    for loose in (prop(mesh("metal_toolbox", "SM_Toolbox"), 330, -130, yaw=70, lift=5), prop(mesh("old_military_crate", "SM_SupplyCrate"), 60, 420, yaw=75, lift=5)):
        loose.set_mobility(unreal.ComponentMobility.MOVABLE)
        loose.static_mesh_component.set_simulate_physics(True)
    station(unreal.WWStationType.MARKET, mesh("wooden_crate_02", "SM_Crate"), 180, 300, yaw=-15)
    prop(mesh("old_military_crate", "SM_SupplyCrate"), 300, 330, yaw=30)
    prop(mesh("tree_stump_01"), 520, 40, yaw=10)
    station(unreal.WWStationType.BEACON, mesh("vintage_spacecraft_instrument"), 520, 40, yaw=180, lift=52)
    prop(mesh("portable_generator", "SM_Generator"), 600, 150, yaw=200)
    prop(mesh("power_box_01", "SM_PowerBox"), 640, -40, yaw=160)

# ---- Forest ----
Node = unreal.load_class(None, "/Script/Wildworks.WWResourceNode")
HALF = SIZE * 50 - 1500  # keep clear of the terrain edge, cm


def spots(count, clear, accept=lambda x, y: True, top=3500):
    """Random ground positions at least `clear` cm from the camp centre, below `top` cm (the valley, unless told otherwise)."""
    out = []
    while len(out) < count:
        # Denser towards the camp, where the player spends the first hours.
        r, a = clear + (HALF * 1.3 - clear) * random.random() ** 1.7, random.uniform(0, math.tau)
        x, y = r * math.cos(a), r * math.sin(a)
        if GENESIS and (abs(y-3400-600*math.sin(x/2000)) < 420 or math.hypot(x-1360,y-420) < 380):
            continue
        if abs(x) < HALF and abs(y) < HALF and ground(x, y) < top and accept(x, y):
            out.append((x, y))
    return out


def nodes(meshes, item, tool, hits, per_hit, count, clear, scale=(0.85, 1.15), trunk=0.0, spent=None, sink=0.0, foot=0.0, accept=lambda x, y: True, top=3500):
    for x, y in spots(count, clear, accept, top):
        s = random.uniform(*scale)
        # Stand it on the lowest ground under its foot (radius `foot` cm), so no root hangs in the air on a slope.
        low = min(ground(x + foot * s * math.cos(a), y + foot * s * math.sin(a)) for a in (k * math.pi / 4 for k in range(8))) if foot else ground(x, y)
        n = spawn(Node, x, y, yaw=random.uniform(0, 360), lift=min(low - ground(x, y), 0) - sink * s)
        n.get_editor_property("mesh").set_static_mesh(random.choice(meshes))
        n.set_actor_scale3d(unreal.Vector(s, s, s))
        for k, v in (("item", item), ("required_tool", tool), ("hits", hits), ("yield_per_hit", per_hit), ("trunk_radius", trunk)):
            n.set_editor_property(k, v)
        if spent:  # a tree: it falls, leaves a stump, and its needles sway only when near
            n.set_editor_property("spent_mesh", spent)
            n.set_editor_property("fall_seconds", 2.6)
            n.get_editor_property("mesh").set_editor_property("world_position_offset_disable_distance", 6000)


firs = [mesh("fir_tree_01", f"SM_Fir_{c}") for c in "ABC"]
if DESERT:  # quiver trees stand far apart; stone is everywhere
    nodes(every("quiver_tree_01", "quiver_tree_02"), "Wood", unreal.WWTool.AXE, 6, 4, 42, 1400, trunk=24.0, spent=mesh("tree_stump_01"), sink=6, foot=30)
    nodes(every("namaqualand_boulder_02", "namaqualand_boulder_05"), "Stone", unreal.WWTool.PICKAXE, 5, 2, 170, 900, scale=(0.5, 0.95), sink=14)
else:
    nodes(firs, "Wood", unreal.WWTool.AXE, 6, 2, 380, 1000, trunk=28.0, spent=mesh("tree_stump_01"), sink=18, foot=65)
    rocks = [mesh(f"rock_moss_set_0{1 if i < 7 else 2}", f"SM_Rock_{i:02}") for i in range(1, 14)]
    nodes(rocks, "Stone", unreal.WWTool.PICKAXE, 5, 2, 110, 900, scale=(0.7, 1.2), sink=12)
# Iron sits on the higher ground: "the red boulders up the slope".
nodes([mesh("namaqualand_boulder_04")], "IronOre", unreal.WWTool.PICKAXE, 6, 1, 45, 2500, scale=(0.5, 0.8), sink=20,
      accept=lambda x, y: ground(x, y) > 250)

# Dressing: nothing here can be harvested, and small plants do not block walking.
DRESSING = (
        (every("wild_rooibos_bush"), 320, 400, 0.8, 1.6, False),
        (every("crystalline_iceplant"), 600, 300, 0.9, 1.8, False),
        (every("dead_quiver_branch_01"), 200, 400, 0.8, 1.5, False),
        ([mesh("dry_branches_medium_01", f"SM_Branch_{c}") for c in "ABC"], 120, 500, 0.8, 1.4, False),
        (every("dead_quiver_trunk"), 45, 900, 0.8, 1.3, True),
        (every("namaqualand_rocks_01", "namaqualand_stones_01"), 90, 700, 0.7, 1.6, True)) if DESERT else (
        ([mesh("fir_sapling", f"SM_FirSapling_{c}") for c in "ABC"] + [mesh("pine_sapling_small", f"SM_PineSapling_{c}") for c in "AB"], 420, 600, 0.8, 1.8, False),
        ([mesh("fern_02", f"SM_Fern_{c}") for c in "ABCD"], 1800, 350, 0.8, 1.6, False),
        ([mesh("dry_branches_medium_01", f"SM_Branch_{c}") for c in "ABC"], 220, 500, 0.8, 1.5, False),
        ([mesh("dead_tree_trunk")], 40, 900, 0.9, 1.6, False),
        ([mesh("boulder_01")], 35, 1200, 0.8, 2.2, True),
        (every("shrub_02"), 160, 500, 0.8, 1.4, False),
        (every("shrub_03", "shrub_04", plants=True), 300, 350, 1.0, 1.8, False),
        (every("grass_medium_01", "grass_medium_02", plants=True), 1500, 300, 1.2, 2.2, False),
        (every("celandine_01", "dandelion_01", "periwinkle_plant", "nettle_plant", plants=True), 500, 350, 1.0, 1.6, False),
        (every("tree_stump_02", "dead_tree_trunk_02", "root_cluster_01", "single_root"), 90, 800, 0.8, 1.4, True))
for meshes, count, clear, lo, hi, collide in DRESSING:
    groups = {}
    for x, y in spots(count, clear):
        if GENESIS and not collide:
            m = random.choice(meshes)
            s = random.uniform(lo, hi)
            t = unreal.Transform(location=[x,y,ground(x,y)-5],rotation=[0,0,random.uniform(0,360)],scale=[s,s,s])
            groups.setdefault(m, []).append(t)
            continue
        a = prop(random.choice(meshes), x, y, yaw=random.uniform(0, 360), scale=random.uniform(lo, hi), lift=-3, collide=collide)
        height = a.static_mesh_component.static_mesh.get_bounds().box_extent.z
        if not collide:
            a.static_mesh_component.set_editor_property("world_position_offset_disable_distance", 3200)
            a.static_mesh_component.set_editor_property("ld_max_draw_distance", min(16000., 4500. + height * 80))
        if height < 30:  # knee-high plants: no shadow, and not drawn from far away
            a.static_mesh_component.set_editor_property("ld_max_draw_distance", 5000.0)
            a.static_mesh_component.set_editor_property("cast_shadow", False)

    for m, instances in groups.items():
        grove = spawn(unreal.GenesisGrove,z=0)
        plants = grove.get_editor_property("plants")
        plants.set_static_mesh(m)
        plants.set_cull_distances(3200, 7600 if m.get_bounds().box_extent.z < 55 else 14500)
        plants.set_editor_property("world_position_offset_disable_distance",3000)
        plants.add_instances(instances,False,True,False)

# Mountains: rock faces and boulders on the slopes, sunk into the ground, and a thin tree line on the lower sides.
mountain = lambda x, y: ground(x, y) > 2500
MOUNTAIN = ((every("namaqualand_boulder_02", "namaqualand_boulder_05"), 150, 1.5, 3.5),) if DESERT else \
    ((every("rock_07", "rock_09", "stone_01"), 720, 2.0, 6.0),) if GENESIS else \
    ((every("mountainside", "rock_face_01", "rock_face_02"), 420, 2.5, 7.0), (every("rock_07", "rock_09", "stone_01"), 500, 6.0, 30.0))  # Genesis: no house-sized rock faces to fall between
for meshes, count, lo, hi in MOUNTAIN:
    for x, y in spots(count//3 if GENESIS else count, 0, mountain, top=1e9):
        s = random.uniform(lo, hi)
        m = random.choice(meshes)
        a = prop(m, x, y, scale=s, lift=-0.5 * s * m.get_bounds().box_extent.z)  # a quarter of its height under the ground
        a.set_actor_rotation(unreal.Rotator(random.uniform(-12, 12), random.uniform(-12, 12), random.uniform(0, 360)), False)
if not DESERT:
    nodes(firs, "Wood", unreal.WWTool.AXE, 6, 2, 140, 0, trunk=28.0, spent=mesh("tree_stump_01"), sink=40, foot=65, accept=lambda x, y: 3500 <= ground(x, y) < 6000, top=6000)

if GENESIS:
    # Retain a clear workshop site, with a seam in walking distance for the starter mine.
    nodes([mesh("namaqualand_boulder_04")], "IronOre", unreal.WWTool.PICKAXE, 8, 2, 12, 1500, scale=(.48,.62), sink=14, accept=lambda x,y: math.hypot(x-1600,y+580)<1050)
assert les.save_current_level()
unreal.log(f"WW level built: {len(actors.get_all_level_actors())} actors")
