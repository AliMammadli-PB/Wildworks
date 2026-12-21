"""Builds /Game/Maps/Plains: a 2 km landscape with light and sky, level round the camp in the middle, with low hills,
muddy hollows and three beds for Miners (Tools/plains_layout.py) further out, and rocks on the beds. It is the map the
owner lays out by hand in the editor (Tools\\editor.bat): sculpt with Landscape mode, plant with Foliage mode.
RUNNING THIS AGAIN REPLACES THE MAP AND EVERYTHING PLACED ON IT. Pass -wwrebuildplains to allow that.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=Tools/build_plains.py -unattended -wwrebuildplains"""
import random
import sys
import unreal
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from plains_layout import DEPOSITS, HOLLOWS, HILLS

# -wwmap=GroundTest builds a 500 m copy under that name instead: a place to try a ground material without touching Plains.
cmd = unreal.SystemLibrary.get_command_line()
NAME = cmd.split("-wwmap=")[1].split()[0].strip('"') if "-wwmap=" in cmd else "Plains"
vale = NAME == "FirVale"
large = NAME in ("Plains", "FirVale")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.EditorAssetLibrary.does_asset_exist(f"/Game/Maps/{NAME}"):
    assert not vale, "FirVale already exists; preserving edits"
    assert NAME != "Plains" or "-wwrebuildplains" in cmd.lower(), "Plains exists: not replacing a map someone may have worked on"
    unreal.EditorAssetLibrary.delete_asset(f"/Game/Maps/{NAME}")
assert les.new_level(f"/Game/Maps/{NAME}"), "could not create level"


def spawn(cls, x=0.0, y=0.0, z=0.0):
    return actors.spawn_actor_from_class(cls, unreal.Vector(x, y, z))


sun = spawn(unreal.DirectionalLight, z=3000)
sun.set_actor_rotation(unreal.Rotator(0, -42, 40), False)
sun.light_component.set_editor_property("intensity", 7.0)
sun.light_component.set_editor_property("atmosphere_sun_light", True)
ground = unreal.load_asset("/Game/Genesis/Plains/M_PlainsGround") or unreal.load_asset("/Game/Props/terrain/Materials/M_Terrain")  # Tools/plains_ground.py makes the first
shapes = [unreal.Vector4(x, y, reach, lift) for x, y, reach, lift in [d[1:] for d in DEPOSITS] + HOLLOWS + HILLS] if large else []
if vale:
    # A pass to the east, with a clear central building site and staggered ridgelines.
    for x, y, radius, height in [(14800,-10900,9600,1700),(16500,14800,8700,1200),
            (-13600,4500,9400,1400),(-22000,-13500,12500,2300),(38000,-2000,11600,2600)]:
        for fraction in (1, .82, .65, .49, .32):
            shapes.append(unreal.Vector4(x,y,radius*fraction,height/5))
assert unreal.GenesisSession.make_landscape(sun, ground, 16 if large else 4, 22.0, 260.0 if shapes else 0.0, shapes), "no landscape"   # rolls 22 cm at most by the camp
spawn(unreal.SkyAtmosphere)
spawn(unreal.SkyLight, z=3000).light_component.set_editor_property("real_time_capture", True)
spawn(unreal.VolumetricCloud)
fog = spawn(unreal.ExponentialHeightFog).component
fog.set_editor_property("fog_density", 0.018)
fog.set_editor_property("fog_height_falloff", 0.08)
ppv = spawn(unreal.PostProcessVolume)
ppv.set_editor_property("unbound", True)
pp = ppv.get_editor_property("settings")
pp.set_editor_property("override_auto_exposure_bias", True)
pp.set_editor_property("auto_exposure_bias", -0.4)
ppv.set_editor_property("settings", pp)
spawn(unreal.PlayerStart, 0, 0, 110)


def floor(x, y):
    hit = unreal.SystemLibrary.line_trace_single(sun, unreal.Vector(x, y, 5000), unreal.Vector(x, y, -5000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else None


def rock(mesh, x, y, size, sink=.2):
    z = floor(x, y)
    if z is None: return False
    a = spawn(unreal.StaticMeshActor, x, y, z - sink * size)
    a.static_mesh_component.set_static_mesh(mesh)
    wide = max(mesh.get_bounds().box_extent.x, mesh.get_bounds().box_extent.y) * 2
    a.set_actor_scale3d(unreal.Vector(size / wide, size / wide, size / wide))
    a.set_actor_rotation(unreal.Rotator(rng.uniform(-8, 8), rng.uniform(0, 360), rng.uniform(-8, 8)), False)
    a.set_folder_path("Rocks")
    return True


# The beds: a marker the game reads (tags Deposit and what it holds; scale = reach in metres), boulders round the rim
# and loose rock inside. The project's own scanned rocks (Poly Haven, CC0): they have collision.
rng, placed, missed = random.Random(4107), 0, 0
rocks = [m for m in (unreal.load_asset(p) for p in ["/Game/Props/rock_moss_set_01/StaticMeshes/SM_Rock_01", "/Game/Props/rock_moss_set_01/StaticMeshes/SM_Rock_03",
         "/Game/Props/rock_moss_set_01/StaticMeshes/SM_Rock_05", "/Game/Props/namaqualand_boulder_04/StaticMeshes/namaqualand_boulder_04"]) if m]
import math
for item, x, y, reach, _ in DEPOSITS if large and rocks else []:
    mark = spawn(unreal.TargetPoint, x, y, 300)
    mark.tags = ["Deposit", item]
    mark.set_actor_scale3d(unreal.Vector(reach / 100, reach / 100, reach / 100))
    mark.set_actor_label(f"Deposit_{item}")
    for i in range(46):
        rim = i < 18
        far, turn = (rng.uniform(.86, 1.06) if rim else math.sqrt(rng.uniform(.02, .7))) * reach, rng.uniform(0, 2 * math.pi)
        ok = rock(rng.choice(rocks), x + far * math.cos(turn), y + far * math.sin(turn), rng.uniform(260, 620) if rim else rng.uniform(60, 190), .3 if rim else .2)
        placed, missed = placed + ok, missed + (not ok)
for i in range(60 if large and rocks else 0):   # and a few out on the plain, none on the camp
    far, turn = rng.uniform(9000, 90000), rng.uniform(0, 2 * math.pi)
    ok = rock(rng.choice(rocks), far * math.cos(turn), far * math.sin(turn), rng.uniform(70, 420))
    placed, missed = placed + ok, missed + (not ok)
unreal.log_warning(f"WW rocks: {placed} placed, {missed} without ground under them")
if vale:
    trees = [unreal.load_asset("/Game/Props/fir_tree_01/StaticMeshes/SM_Fir_"+suffix) for suffix in "ABC"]
    assert all(trees)
    sites = []
    for cx, cy in [(2400,-1700),(4300,2300),(-3200,1800),(-5300,-2400),(8000,-7400),
                   (12000,9500),(-9200,4300),(16100,-10400),(20600,6000),(-13500,-9900),
                   (-18300,13000),(6000,-21700),(-29000,7200),(32000,-7600)]:
        for _ in range(18):
            x,y = rng.gauss(cx,1000),rng.gauss(cy,930)
            if math.hypot(x,y)<1250 or (x>0 and abs(y)<680): continue
            if any(math.hypot(x-a,y-b)<510 for a,b in sites): continue
            if any(math.hypot(x-a,y-b)<r+200 for _,a,b,r,_ in DEPOSITS): continue
            z = floor(x,y)
            if z is None: continue
            sites.append((x,y))
            mesh = rng.choice(trees)
            scale = rng.uniform(850,1750)/(2*mesh.get_bounds().box_extent.z)
            base = mesh.get_bounds().origin.z-mesh.get_bounds().box_extent.z
            tree = spawn(unreal.StaticMeshActor,x,y,z-base*scale-22)
            tree.static_mesh_component.set_static_mesh(mesh)
            tree.set_actor_scale3d(unreal.Vector(scale,scale,scale))
            tree.set_actor_rotation(unreal.Rotator(0,0,rng.uniform(-180,180)),False)
            tree.set_folder_path("Fir groves")
    unreal.log_warning(f"WW FirVale trees: {len(sites)}")
assert unreal.GenesisSession.bake_landscape(sun), "no grass"   # the grass and the footstep surfaces, or a game run has neither
assert les.save_current_level()
unreal.log_warning(f"WW {NAME} built: {len(actors.get_all_level_actors())} actors")
