"""Turns the raw Poly Haven downloads into game-ready glTF files and builds the terrain.
Run: blender -b --python Art/blender/prep_assets.py [-- asset_id ... terrain]
Each output mesh gets its origin at the centre of its footprint, on the ground (z = 0); trees get it at the foot of the trunk."""
import glob, json, math, os, sys
import bpy, bmesh
from mathutils import Matrix, Vector, noise

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(ART, "polyhaven"), os.path.join(ART, "export")

# asset id -> {output mesh name: object-name prefix, or list of prefixes to join}
ASSETS = {
    "fir_tree_01": {"SM_Fir_A": "fir_tree_01_a", "SM_Fir_B": "fir_tree_01_b", "SM_Fir_C": "fir_tree_01_c"},
    "fir_sapling": {"SM_FirSapling_A": "fir_sapling_a", "SM_FirSapling_B": "fir_sapling_b", "SM_FirSapling_C": "fir_sapling_c"},
    "pine_sapling_small": {"SM_PineSapling_A": "pine_sapling_small_a", "SM_PineSapling_B": "pine_sapling_small_b"},
    "tree_stump_01": {"SM_Stump": "tree_stump_01"},
    "dead_tree_trunk": {"SM_DeadTrunk": "dead_tree_trunk"},
    "rock_moss_set_01": {f"SM_Rock_{i:02}": f"rock_moss_set_01_rock{i:02}" for i in range(1, 7)},
    "rock_moss_set_02": {f"SM_Rock_{i:02}": f"rock_moss_set_02_rock{i:02}" for i in range(7, 14)},
    "boulder_01": {"SM_Boulder": "boulder_01"},
    "namaqualand_boulder_04": {"SM_IronOre": "boulder_04"},
    "fern_02": {f"SM_Fern_{c.upper()}": f"fern_02_{c}" for c in "abcd"},
    "dry_branches_medium_01": {f"SM_Branch_{c.upper()}": f"dry_branches_medium_01_{c}" for c in "abc"},
    "wooden_axe_03": {"SM_Axe": "wooden_axe_03"},
    "picke_dirty_01": {"SM_Pickaxe": "picke_dirty_01"},
    "WoodenTable_03": {"SM_Workbench": ["WoodenTable_03"]},
    "bench_vice_01": {"SM_Vice": ["bench_vice"]},
    "wooden_crate_02": {"SM_Crate": ["wooden_crate_02"]},
    "old_military_crate": {"SM_SupplyCrate": ["old_military_crate_a", "old_military_crate_lid_a", "old_military_crate_loop_a",
                                              "old_military_crate_latch_a", "old_military_crate_cloth_a"]},
    "metal_toolbox": {"SM_Toolbox": ["metal_toolbox"]},
    "portable_generator": {"SM_Generator": ["portable_generator"]},
    "vintage_spacecraft_instrument": {"SM_Beacon": "vintage_spacecraft_instrument"},
    "power_box_01": {"SM_PowerBox": ["power_box_01"]},
    "Lantern_01": {"SM_Lantern": ["Lantern_01"]},
}
# Scenery added in bulk: every object in the file becomes its own mesh, named after the object.
AUTO = ("mountainside", "rock_face_01", "rock_face_02", "rock_07", "rock_09", "stone_01", "shrub_02", "shrub_03", "shrub_04",
        "grass_medium_01", "grass_medium_02", "celandine_01", "dandelion_01", "periwinkle_plant", "nettle_plant",
        "tree_stump_02", "dead_tree_trunk_02", "root_cluster_01", "single_root",
        "quiver_tree_01", "quiver_tree_02", "dead_quiver_trunk", "dead_quiver_branch_01", "namaqualand_cliff_01",
        "namaqualand_boulder_02", "namaqualand_boulder_05", "namaqualand_rocks_01", "wild_rooibos_bush", "crystalline_iceplant")


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']


def ground(o, trunk=False):
    """Bake the transform, then move the mesh so its footprint centre sits on the origin.
    trunk: centre on the trunk instead. A fir's crown is lopsided, so its footprint centre is up to half a metre
    off the trunk, and a tree planted by that point hangs in the air on a slope."""
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    lo = Vector(map(min, zip(*o.bound_box)))
    hi = Vector(map(max, zip(*o.bound_box)))
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    if trunk:  # the bare trunk between knee and chest height, above the root flare
        ring = [v.co for v in o.data.vertices if 0.5 <= v.co.z - lo.z <= 1.3]
        cx, cy = (min(c.x for c in ring) + max(c.x for c in ring)) / 2, (min(c.y for c in ring) + max(c.y for c in ring)) / 2
    o.data.transform(Matrix.Translation((-cx, -cy, -lo.z)))
    o.data.update()


def export(name):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name + ".gltf")
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLTF_SEPARATE', export_apply=True, export_texture_dir="textures")
    # Blender writes needle/leaf cards as BLEND; a game needs them alpha-tested (shadows, depth, Nanite).
    g = json.load(open(path))
    for m in g.get("materials", []):
        if m.get("alphaMode") == "BLEND" and "glass" not in m["name"]:
            m["alphaMode"], m["alphaCutoff"] = "MASK", 0.4
    json.dump(g, open(path, "w"))
    print("EXPORT", name, [(m["name"], m.get("alphaMode", "OPAQUE")) for m in g.get("materials", [])])


ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []  # optional: asset ids (or "terrain") to redo

for aid, outs in {**ASSETS, **dict.fromkeys(AUTO)}.items():
    if ONLY and aid not in ONLY:
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, aid, aid + ".gltf"))
    for o in meshes():  # flatten the hierarchy so joins and origins are simple
        w = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = w
    # Leaf and needle cards: Poly Haven ships opacity as a separate map; wire it in so the exporter packs it.
    for m in bpy.data.materials:
        hits = glob.glob(os.path.join(SRC, aid, "textures", m.name + "_[aA]lpha_*.png"))
        if hits and m.use_nodes:
            n = m.node_tree.nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(hits[0])
            n.image.colorspace_settings.name = "Non-Color"
            m.node_tree.links.new(n.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Alpha"])
            print("ALPHA", m.name)
    if outs is None:
        outs = {o.name.replace("_LOD0", ""): o.name for o in meshes() if "_LOD" not in o.name or o.name.endswith("_LOD0")}
    keep = []
    for out, sel in outs.items():
        if isinstance(sel, str):
            parts = [o for o in meshes() if o.name == sel or o.name.startswith(sel + "_LOD0")]
        else:
            parts = [o for o in meshes() if any(o.name.startswith(p) for p in sel)]
        assert parts, f"{aid}: nothing matches {sel}"
        if len(parts) > 1:
            bpy.ops.object.select_all(action='DESELECT')
            for p in parts:
                p.select_set(True)
            bpy.context.view_layer.objects.active = parts[0]
            bpy.ops.object.join()
        o = parts[0]
        if o.data.users > 1:
            o.data = o.data.copy()
        o.name = o.data.name = out
        ground(o, trunk=aid == "fir_tree_01")
        keep.append(o)
        print(f"MESH {out}: {len(o.data.polygons)} faces, {tuple(round(d, 2) for d in o.dimensions)} m")
    for o in list(bpy.context.scene.objects):
        if o not in keep:
            bpy.data.objects.remove(o)
    export(aid)

# ---- Terrain: rolling forest floor, flattened around the camp at the origin, ringed by mountains ----
SIZE, N, TILE = 600.0, 320, 3.0  # metres across, quads per side, metres per texture repeat


def height(x, y):
    h = 9.0 * noise.noise(Vector((x / 140, y / 140, 3.1))) + 2.5 * noise.noise(Vector((x / 37, y / 37, 8.4))) \
        + 0.35 * noise.noise(Vector((x / 9, y / 9, 1.7)))
    d = math.hypot(x, y)
    h *= min(1.0, max(0.0, (d - 18) / 40))  # flat within 18 m, full relief past 58 m
    # A ring of mountains closes the valley: foothills from 170 m out, ridges up to ~95 m at the edge.
    m = min(1.0, max(0.0, (d - 170) / 110))
    ridge = 1.0 - math.sqrt(noise.noise(Vector((x / 70, y / 70, 5.5))) ** 2 + 0.006)  # rounded crest: a sharp one saws along the grid
    crag = 6.0 * noise.noise(Vector((x / 21, y / 21, 2.2))) + 2.0 * noise.noise(Vector((x / 8, y / 8, 7.7)))  # broken ground on the slopes
    return h + m * m * (3 - 2 * m) * (25 + 70 * ridge * ridge + crag)


if ONLY and "terrain" not in ONLY:
    sys.exit()
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=N, y_segments=N, size=SIZE / 2)
uv = bm.loops.layers.uv.new("UVMap")
for v in bm.verts:
    v.co.z = height(v.co.x, v.co.y)
for f in bm.faces:
    f.smooth = True
    for l in f.loops:
        l[uv].uv = (l.vert.co.x / TILE, l.vert.co.y / TILE)
me = bpy.data.meshes.new("SM_Terrain")
bm.to_mesh(me)
bm.free()
terrain = bpy.data.objects.new("SM_Terrain", me)
bpy.context.scene.collection.objects.link(terrain)

mat = bpy.data.materials.new("M_ForestGround")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]


def tex(suffix, color):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(os.path.join(SRC, "forest_leaves_04", f"forest_leaves_04_{suffix}.jpg"))
    if not color:
        n.image.colorspace_settings.name = "Non-Color"
    return n


nt.links.new(tex("Diffuse", True).outputs["Color"], bsdf.inputs["Base Color"])
nm = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(tex("nor_gl", False).outputs["Color"], nm.inputs["Color"])
nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
sep = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(tex("arm", False).outputs["Color"], sep.inputs["Color"])
nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
me.materials.append(mat)
export("terrain")

# The level builder places props on the ground with the same heights.
step = SIZE / N
json.dump({"size": SIZE, "n": N, "heights": [[round(height(-SIZE / 2 + i * step, -SIZE / 2 + j * step), 3)
                                             for i in range(N + 1)] for j in range(N + 1)]},
          open(os.path.join(OUT, "terrain", "heights.json"), "w"))
print("DONE")
