"""Builds /Game/Maps/Island: Fir Vale as it stands on /Game/Maps/FirVale, in the middle of an island of four kilometres. The vale's own square keeps its
wood, its beds, its stream and everything a save knows; the land under and round it is new, dug and levelled by Tools/island_make.py. What grows
outside is not in the map: AWWIsland sets it out. May be run again at any time: it starts from FirVale each time.
Before it, in this order:
  1. Tools/vale_export.py in the editor           the vale's real ground (Art/island/vale.xz)
  2. python Tools/island_make.py                    heights, maps, rivers
  3. python Tools/island_surfaces.py                the ground's pictures
  4. Tools/found_import.py, Tools/real_import.py    the models and the sounds of the sea
  5. Tools/island_ground.py, then Tools/plains_ground.py -wwisland, then Tools/island_water.py, then Tools/stone.py
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/island_build.py -unattended -RenderOffscreen -AllowCommandletRendering
  -wwnobake   leaves out the grass and footstep maps (minutes), to look at the land first"""
import collections, json, math, random, sys, time
from pathlib import Path
import unreal as u
sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / 'Art/island/out'
DEST, TAG, MAP = '/Game/Genesis/Island', 'Island', '/Game/Maps/Island'
CX, CY, HALF = 6000, 12000, 26000
eal, les, acts = u.EditorAssetLibrary, u.get_editor_subsystem(u.LevelEditorSubsystem), u.get_editor_subsystem(u.EditorActorSubsystem)
cmd = u.SystemLibrary.get_command_line().lower(); began = time.time()
say = lambda t: u.log_warning(f'WWI {time.time() - began:.0f} s: {t}')
isle = json.loads((OUT / 'island.json').read_text(encoding='utf-8'))
load = lambda p: u.load_asset(p) or (_ for _ in ()).throw(AssertionError(f'{p} is missing'))
ground, rim = load(f'{DEST}/M_IslandGround'), load('/Game/Genesis/Plains/M_ValeOnIsland')
stream_skin, sea_skin, lake_skin = load('/Game/Genesis/Stream/M_StreamWater'), load(f'{DEST}/M_Sea'), load(f'{DEST}/M_Lake')
raw = (OUT / 'height.r16').stat().st_size; SIDE = int(round(math.sqrt(raw / 2))); COMPONENTS = (SIDE - 1) // 126; assert (COMPONENTS * 126 + 1) ** 2 * 2 == raw
found = lambda n: load('/Game/Genesis/Found/{0}/StaticMeshes/{0}'.format(n if n.startswith('Canopy') else 'GX_' + n))
def model(name): return found(name[3:]) if name.startswith('GX_') else load('/Game/Props/%s/StaticMeshes/%s' % tuple(name.split('/')))

# ---- the map, and what of FirVale stays
if eal.does_asset_exist(MAP): assert les.load_level('/Engine/Maps/Entry') and eal.delete_asset(MAP)
assert les.new_level_from_template(MAP, '/Game/Maps/FirVale'), 'no copy of FirVale'
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
every = acts.get_all_level_actors(); gone = collections.Counter()
for a in every:
    if not isinstance(a, u.StaticMeshActor): continue
    at, (o, e) = a.get_actor_location(), a.get_actor_bounds(False)
    if max(abs(at.x - CX), abs(at.y - CY)) > HALF or max(e.x, e.y) > 6000:   # the hills that stood round the vale as a painted backdrop go too
        gone[a.static_mesh_component.static_mesh.get_name() if a.static_mesh_component.static_mesh else '?'] += 1; acts.destroy_actor(a)
plants = u.WWIsland.clear_beyond(every[0], u.Vector2D(CX, CY), HALF)
say(f'taken out beyond the vale: {plants} plants, things {dict(gone)}')

# ---- the land
assert u.WWIsland.raise_land(acts.get_all_level_actors()[0], ground, str(OUT / 'height.r16'), COMPONENTS), 'no land'
land = next(a for a in acts.get_all_level_actors() if isinstance(a, u.Landscape)); land.tags = [TAG]
inner = 0
for c in land.get_components_by_class(u.LandscapeComponent):   # only the pieces the vale lies on need both grounds
    p = c.get_world_location()
    if p.x < CX + HALF + 100 and p.x + 12600 > CX - HALF - 100 and p.y < CY + HALF + 100 and p.y + 12600 > CY - HALF - 100: c.set_editor_property('override_material', rim); inner += 1
say(f'{COMPONENTS * COMPONENTS} pieces of land, {inner} of them the vale and its rim')
for prop, value in (('cast_shadow', True), ('static_lighting_resolution', 0.), ('lod0_screen_size', .25), ('lod0_distribution_setting', 2.), ('lod_distribution_setting', 3.)):   # how long the land keeps its shape: as AWWIsland::KeepShape
    try: land.set_editor_property(prop, value)
    except Exception as e: u.log_warning(f'WWI land {prop}: {e}')
import ground_vt; ground_vt.lay(land)
def height(x, y):
    r = u.SystemLibrary.line_trace_single(world, u.Vector(x, y, 60000), u.Vector(x, y, -20000), u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [a for a in placed], u.DrawDebugTrace.NONE, True)
    return r.to_tuple()[4].z if r else None
placed = [a for a in acts.get_all_level_actors() if not isinstance(a, u.LandscapeProxy)]
tries = [height(x, y) for x in range(-190000, 190001, 38000) for y in range(-190000, 190001, 38000)]
assert all(t is not None for t in tries), f'{sum(t is None for t in tries)} holes in the land'
old = next((a for a in every if isinstance(a, u.WWStream)), None); assert old, 'FirVale has no stream: this needs the map of 0.7.0'
gap = [v.z - height(v.x, v.y) for v in list(old.get_editor_property('path'))[8::60]]
say(f'the land lies {min(gap):.0f} to {max(gap):.0f} cm under the vale\'s stream'); assert min(gap) > 0, 'the vale is not where it was: run vale_export.py and island_make.py again'

# ---- the sheets of still water: squares of four metres
def spawn(cls, at, label, tags=()):
    a = acts.spawn_actor_from_class(cls, at); a.set_actor_label(label); a.tags = [TAG, *tags]; a.set_folder_path(TAG); return a
lakes = []
for l in isle['lakes']:
    x, y, z = l['pos']; points, at, corners = [], {}, []
    def corner(i, j):
        if (i, j) not in at: at[(i, j)] = len(points); points.append(u.Vector((4 * i - (SIDE - 1) / 2) * 100 - x, (4 * j - (SIDE - 1) / 2) * 100 - y, 0))
        return at[(i, j)]
    for i, j in l['cells']: a, b, c, d = corner(i, j), corner(i + 1, j), corner(i, j + 1), corner(i + 1, j + 1); corners += [a, b, c, b, d, c]
    m = u.WWStream.make_sheet(f"{DEST}/SM_Lake_{l['name'].replace(' ', '')}", points, [u.Vector2D(p.x / 100, p.y / 100) for p in points], [u.LinearColor(1, 1, 1, 1)] * len(points), corners, lake_skin, False); assert m
    eal.save_loaded_asset(m, False); lakes.append(m)

# ---- the island itself
i = spawn(u.WWIsland, u.Vector(0, 0, 0), 'Island'); assert i.take_maps(str(OUT / 'maps.bin')), 'maps.bin does not fit'
i.set_editor_property('sea_level', isle['sea']); i.set_editor_property('sea_sheet', load(f'{DEST}/SM_Sea')); i.set_editor_property('sea_skin', sea_skin)
i.set_editor_property('lakes', [u.Vector4(*l['pos'], l['reach']) for l in isle['lakes']]); i.set_editor_property('lake_sheets', lakes); i.set_editor_property('lake_skin', lake_skin)
i.set_editor_property('bed_item', [b['item'] for b in isle['beds']]); i.set_editor_property('bed_at', [u.Vector4(*b['pos'], b['radius']) for b in isle['beds']])
i.set_editor_property('bed_rich', [2. if b['radius'] >= 2000 else 1. for b in isle['beds']])   # the wide ones lie far out and give twice
i.set_editor_property('place_kind', [p['kind'] for p in isle['places']]); i.set_editor_property('place_at', [u.Vector(*p['pos']) for p in isle['places']])
i.set_editor_property('flats', [u.Vector(*f['pos'][:2], f['radius']) for f in isle['flats']])
def struct(cls, **props):
    s = cls()
    for k, v in props.items(): s.set_editor_property(k, v)
    return s
groups = []
for g in json.loads((ROOT / 'Art/island/groups.json').read_text()):
    pieces = []
    for name, x, y, sink, pitch, yaw, roll, size, parent, how in g['pieces']:   # sink: how far its foot is under the ground
        mesh = model(name); b = mesh.get_bounds(); foot = 0. if abs(pitch) > 45 else (b.origin.z - b.box_extent.z) * size
        pieces.append(struct(u.WWPiece, mesh=mesh, at=u.Vector(x, y, -foot - sink), turn=u.Rotator(pitch=pitch, yaw=yaw, roll=roll), size=size, parent=parent, upright='u' in how, hard='h' in how))
    groups.append(struct(u.WWGroup, name=g['name'], want=[g['want'].get({'PineMeadow': 'PineMeadow', 'DryLand': 'DryLand'}.get(n, n), 0.) for n in isle['biomes']], pieces=pieces))
i.set_editor_property('groups', groups)
say(f"{len(isle['beds'])} beds, {len(isle['places'])} places, {len(groups)} groups of {sum(len(g.get_editor_property('pieces')) for g in groups)} things")

# ---- the rivers
def between(rows, k, key): j = min(int(k), len(rows) - 1); q = rows[min(j + 1, len(rows) - 1)]; return rows[j][key] + (q[key] - rows[j][key]) * (k - j)
grain = random.Random(4)
for r in isle['rivers']:
    rows = [{key: between(r['rows'], k / 2, key) for key in ('x', 'y', 'z', 'half', 'deep', 'white', 'speed')} for k in range(2 * len(r['rows']) - 1)]   # every half metre, as AWWStream wants it
    s = spawn(u.WWStream, u.Vector(0, 0, 0), r['name'], ['River'])
    s.set_editor_property('path', [u.Vector4(q['x'], q['y'], q['z'], q['half']) for q in rows]); s.set_editor_property('flow', [u.Vector(q['deep'], q['white'], q['speed']) for q in rows]); s.set_editor_property('banks', [u.Vector2D(150, 150)] * len(rows))
    points, uv, colours, cols = [], [], [], 13
    for k, q in enumerate(rows):
        a, b = rows[max(0, k - 1)], rows[min(len(rows) - 1, k + 1)]; l = math.hypot(b['x'] - a['x'], b['y'] - a['y']) or 1; sx, sy = -(b['y'] - a['y']) / l, (b['x'] - a['x']) / l; w = q['half'] + 60
        for c in range(cols):
            f = 2 * c / (cols - 1) - 1; d = f * w; deep = q['deep'] * max(0, 1 - abs(d / q['half']) ** 2.2); foam = q['white'] * (.5 + .7 * grain.random()) * (1 - .35 * abs(f))
            points.append(u.Vector(q['x'] + sx * d, q['y'] + sy * d, q['z'] + 1.5 + q['white'] * (grain.random() - .5) * 6)); uv.append(u.Vector2D(d / 100, k / 2)); colours.append(u.LinearColor(min(1, q['speed'] * (1 - .7 * f * f) / 200), min(1, foam), min(1, deep / 60), 1))
    sheets, per = [], 160
    for n, a in enumerate(range(0, len(rows) - 1, per)):
        b = min(len(rows), a + per + 1); t = []
        for k in range(b - a - 1):
            for c in range(cols - 1): q = k * cols + c; t += [q, q + 1, q + cols, q + 1, q + cols + 1, q + cols]
        m = u.WWStream.make_sheet(f"{DEST}/SM_{r['name'].replace(' ', '')}_{n:02d}", points[a * cols:b * cols], uv[a * cols:b * cols], colours[a * cols:b * cols], t, stream_skin, False); assert m; eal.save_loaded_asset(m, False); sheets.append(m)
    s.set_editor_property('water', sheets)
    if hasattr(s, 'rerun_construction_scripts'): s.rerun_construction_scripts()
    under = [q['z'] - height(q['x'], q['y']) for q in rows[20:-40:50]]; say(f"{r['name']}: {len(rows) / 2:.0f} m, {min(under):.0f} to {max(under):.0f} cm deep in the middle")

# ---- the Sevil on the west beach, and what came ashore with her
def thing(name, x, y, yaw, sink=0., size=1., pitch=0., roll=0., z=None, solid=True):
    m = found(name); b = m.get_bounds(); z = height(x, y) - (b.origin.z - b.box_extent.z) * size - sink if z is None else z
    a = acts.spawn_actor_from_object(m, u.Vector(x, y, z), u.Rotator(pitch=pitch, yaw=yaw, roll=roll)); a.set_actor_scale3d(u.Vector(size, size, size)); a.set_actor_label(name); a.tags = [TAG, 'Ashore']; a.set_folder_path(TAG)
    placed.append(a)   # or the next thing would find this one's roof for ground: so the lens of the lighthouse hung 21 m above the tower
    a.static_mesh_component.set_mobility(u.ComponentMobility.STATIC)
    if not solid: a.static_mesh_component.set_collision_profile_name('NoCollision')
    return a
wreck = next(p['pos'] for p in isle['places'] if p['kind'] == 'Wreck'); WX, WY = wreck[:2]; YAW = 48.   # she lies along the beach, listing to the sea
c, s_ = math.cos(math.radians(YAW)), math.sin(math.radians(YAW)); by = lambda f, r: (WX + c * f - s_ * r, WY + s_ * f + c * r)
keel = height(WX, WY) + 169 - 110
thing('WreckBow', *by(150, 0), YAW + 7, z=keel + 20, pitch=4, roll=8)
for name in ('WreckStern', 'ShipBridge', 'ShipGangway'): thing(name, *by(-300, 150), YAW - 6, z=keel - 30, pitch=2, roll=13)   # one ship in three models: the same transform (Source/Wildworks/GenesisBridge.cpp)
rnd = random.Random(8)
for name, f, r, yaw, sink in (('ContainerRed', 1150, -1450, 20, 35), ('ContainerBlue', -900, -1900, 112, 80), ('HullPlate', 300, -1000, 70, 14), ('CrateAshore', 700, -900, 15, 12), ('CrateAshore', 1350, -1050, 80, 20), ('CrateAshore', -450, -1250, 200, 25)): thing(name, *by(f, r), yaw, sink, roll=rnd.uniform(-7, 7))
ashore = 0; a, b = by(-300, 150); t = math.radians(YAW - 6); foot = a - 330 * math.cos(t) + 500 * math.sin(t), b - 330 * math.sin(t) - 500 * math.cos(t)   # of the gangway: nothing lies in the way there
for k in range(70):   # along the high-water mark, thicker near the ship
    f = rnd.gauss(0, 3800); r = next((r for r in range(2600, -5000, -60) if (height(*by(f, r)) or -9e9) > isle['sea'] + 55), None)
    if r is None: continue
    name = rnd.choice(('Driftwood1', 'Driftwood2', 'Driftwood3', 'Flotsam1', 'Flotsam2', 'BarkBitB', 'BarkBitD')); at, turn, size = by(f, r - rnd.uniform(-120, 160)), rnd.uniform(0, 360), rnd.uniform(.8, 1.2)
    if math.dist(at, foot) > 480: thing(name, *at, turn, 6, size, solid=name in ('Driftwood1', 'Driftwood2')); ashore += 1
tide = lambda f: next((r for r in range(2600, -5000, -60) if (height(*by(f, r)) or -9e9) > isle['sea'] + 55), None)   # after the others and without their dice, so that those stay where they were
for name, f, up, yaw in (('Buoy', 2300, 140, 65), ('Flotsam3', 1750, 60, 20), ('Flotsam3', -2100, 90, 205), ('Flotsam3', -4300, 40, 110)):
    r = tide(f)
    if r is None: say(f'{name}: no beach at {f}'); continue
    at = by(f, r - up); thing(name, *at, yaw, z=height(*at), solid=name == 'Buoy'); ashore += 1   # both models have the sand at their own nought
say(f'the wreck lies, {ashore} things along the tide line')

# ---- what the opening film left behind (Tools/film): the plane in the dry pan, a parachute where each of the three came down
def lie(x, y, yaw, reach):   # how the ground tilts under something that long: pitch, roll
    a = math.radians(yaw); f = [height(x + math.cos(a) * r, y + math.sin(a) * r) for r in (-reach, reach)]; s = [height(x - math.sin(a) * r, y + math.cos(a) * r) for r in (-reach, reach)]
    return math.degrees(math.atan2(f[1] - f[0], 2 * reach)), math.degrees(math.atan2(s[0] - s[1], 2 * reach))
spot = {p['kind']: p['pos'] for p in isle['places']}
PX, PY = spot['Plane'][:2]; PYAW = math.degrees(math.atan2(.350, .937)); tilt, lean = lie(PX, PY, PYAW, 350); pz = height(PX, PY); c, s_ = math.cos(math.radians(PYAW)), math.sin(math.radians(PYAW)); on = lambda f, r: (PX + c * f - s_ * r, PY + s_ * f + c * r)
for name in ('PlaneHull', 'PlaneHullPanes', 'PlaneWing', 'PlaneTail', 'PlaneDoor', 'PlaneProp'): thing(name, PX, PY, PYAW, z=pz - 6, pitch=tilt, roll=lean)   # one origin for all six
thing('PlaneTorn', *on(-150, -700), PYAW + 40, 4); thing('PlaneWheel', *on(-620, 130), PYAW - 65, 5)
for name, kind, yaw in (('CanopySnow', 'ChuteBlue', 24.), ('CanopyHeath', 'ChuteOrange', 160.)):
    x, y = spot[kind][:2]; tilt, lean = lie(x, y, yaw, 250); thing(name, x, y, yaw, z=height(x, y) + 2, pitch=tilt, roll=lean, solid=False)
SX, SY = spot['Start'][:2]; HX, HY, HYAW = SX - 35, SY - 55, -22.9   # the same as in the last shot, over the one who lies there
thing('CanopyHung', HX, HY, HYAW, z=height(HX, HY), solid=False); c, s_ = math.cos(math.radians(HYAW)), math.sin(math.radians(HYAW))
for k, (f, r) in enumerate(((-300, 40), (310, -50), (30, -330))):   # the firs it hangs in
    x, y = HX + c * f - s_ * r, HY + s_ * f + c * r; a = acts.spawn_actor_from_object(load('/Game/Props/fir_tree_01/StaticMeshes/SM_Fir_' + 'ABC'[k]), u.Vector(x, y, height(x, y) - 8), u.Rotator(pitch=0, yaw=97. * k, roll=0)); a.set_actor_label(f'ChuteFir{k}'); placed.append(a); a.tags = [TAG]; a.set_folder_path(TAG); a.static_mesh_component.set_mobility(u.ComponentMobility.STATIC)
say('the plane and the three parachutes are down')

# ---- the banks of the rivers: undercut with turf and roots where the water runs against them, gravel on the inside of a bend, wet stones where it is quick
rnd, along = random.Random(21), {}
for r in isle['rivers']:
    rows, k = r['rows'], 14
    while k < len(rows) - 14 and rows[k]['z'] > isle['sea'] + 60:
        q, a, b = rows[k], rows[k - 5], rows[k + 5]; ax, ay, bx, by_ = q['x'] - a['x'], q['y'] - a['y'], b['x'] - q['x'], b['y'] - q['y']
        l = math.hypot(ax + bx, ay + by_) or 1; sx, sy = -(ay + by_) / l, (ax + bx) / l; turn = math.degrees(math.atan2(ax * by_ - ay * bx, ax * bx + ay * by_)); outer = -1 if turn > 0 else 1   # turn > 0: it bends to the side s points to
        def bank(name, side, off, size):   # +X of the piece looks to the middle, its zero is the water
            d = side * (q['half'] + off); thing(name, q['x'] + sx * d, q['y'] + sy * d, math.degrees(math.atan2(-side * sy, -side * sx)) + rnd.uniform(-7, 7), size=size, z=q['z']); along[name] = along.get(name, 0) + 1
        if abs(turn) > 4:
            bank(rnd.choice(('StreamBank1', 'StreamBank2')), outer, 95, rnd.uniform(.9, 1.1))
            if rnd.random() < .7: bank('GravelSpit', -outer, 10, rnd.uniform(.85, 1.3))
        elif rnd.random() < .5: bank(rnd.choice(('StreamBank1', 'StreamBank2', 'GravelSpit')), rnd.choice((-1, 1)), 95, rnd.uniform(.85, 1.1))
        if rnd.random() < .25 + q['white']: bank(rnd.choice(('WetStones1', 'WetStones2')), rnd.choice((-1, 1)), -rnd.uniform(0, q['half'] * .8), rnd.uniform(.8, 1.3))
        k += rnd.randint(6, 13)
say(f'along the rivers: {along}')

# ---- what people had built here before (what lies about it to be taken is in UGenesisSession::Ruins). Every one of these places is level.
def stand(name, kind, f=0., r=0., yaw=0., way=0., lift=0.):   # f and r cm from the middle of the place, along and across the way it looks
    x, y = spot[kind][:2]; c, s_ = math.cos(math.radians(way)), math.sin(math.radians(way)); x, y = x + c * f - s_ * r, y + s_ * f + c * r
    a = thing(name, x, y, way + yaw, z=height(x, y) + lift); a.tags = [TAG, 'Left', kind]; return a
stand('WeatherMast', 'Mast')
cabin = stand('IceCabin', 'IceStation'); q = cabin.get_actor_location(); thing('IceCabinDoor', q.x + 306, q.y + 43, 100, z=q.z + 102)   # found open, on the hinge beside its doorway
house = stand('LakeHouse', 'LakeHouse', lift=60); q = house.get_actor_location(); thing('LakeHousePanes', q.x, q.y, 0, z=q.z, solid=False)
stand('LakeWinch', 'LakeHouse', -540, -120, -136)   # behind it, its cable towards the lake
stand('RigTower', 'Rig', 0, -1050, 90)   # its stair comes down towards the pumpjack, its pipes lie to the east
stand('IceShed', 'IceStation', 60, 760, 180)
stand('MineEntrance', 'Shaft', way=40.)   # island_make.py raised a knoll behind it, for this same way
home = math.degrees(math.atan2(-spot['LampRock'][1], -spot['LampRock'][0]))   # its door looks to the island, its lens to the sea
stand('Lighthouse', 'LampRock', way=home); lens = stand('LighthouseLens', 'LampRock', way=home); lens.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE); lens.static_mesh_component.set_collision_profile_name('NoCollision')
stand('ReedHut1', 'ReedHuts', -560, -60); stand('ReedHut2', 'ReedHuts', 380, -470, 14)
fen = min(isle['lakes'], key=lambda l: math.dist(l['pos'][:2], spot['ReedHuts'][:2]))['pos']; way = math.degrees(math.atan2(fen[1] - spot['ReedHuts'][1], fen[0] - spot['ReedHuts'][0]))
for k in range(7): stand('ReedWalk', 'ReedHuts', 620 + 296 * k, 0, way=way, lift=-(k % 3) * 2)   # the boards they walked on, out towards the lake
say(f'mast, ice station, shaft, lighthouse and reed huts stand; the boards run {way:.0f} degrees')

if '-wwnobake' not in cmd:
    assert les.save_current_level()
    assert u.GenesisSession.bake_landscape(land), 'no grass'
    say('grass and footsteps baked')
assert les.save_current_level()
size = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir())) / 'Maps/Island.umap'
say(f'saved, {size.stat().st_size / 1e6:.0f} MB' if size.exists() else 'saved')
