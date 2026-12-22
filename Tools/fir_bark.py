"""The bark of the firs. Poly Haven's fir has a scanned foot and above it a plain trunk that its own Blender shader tiles over one
panel of the foot's picture (its lower left corner: clean bark). That shader does not come with the file: above two metres SM_Fir_A
was smeared out fifty times too long, SM_Fir_B wore the whole picture, dead leaves and moss included, and the third had no
mapping at all, one flat brown. This lays the trunk above the foot, and all of the third's, on that panel. Running it again does no harm.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path>/Tools/fir_bark.py -unattended -AllowCommandletRendering"""
import collections, math, statistics
import unreal as u
G, Q, MT, UV = u.GeometryScript_AssetUtils, u.GeometryScript_MeshQueries, u.GeometryScript_Materials, u.GeometryScript_UVs
ROOT, lib = '/Game/Props/fir_tree_01', u.MaterialEditingLibrary
TALL = 87.   # cm of bark on the panel, from the foot's own scale
PANEL = dict(a=(.03, .29, .60, .97), b=(.065, .33, .62, .97))   # left, right, top, bottom of it in the picture

def lay(k, slot, whole, panel):
    m = u.load_asset(f'{ROOT}/StaticMeshes/SM_Fir_{k}')
    dm, lod = u.DynamicMesh(), u.GeometryScriptMeshReadLOD()
    lod.set_editor_property('lod_type', u.GeometryScriptLODType.SOURCE_MODEL)
    G.copy_mesh_from_static_mesh_v2(m, dm, u.GeometryScriptCopyMeshFromAssetOptions(), lod)
    ids, verts, pos = [], [], []
    for t in range(Q.get_num_triangle_i_ds(dm)):
        mi = MT.get_triangle_material_id(dm, t); mi = mi[0] if isinstance(mi, tuple) else mi
        if mi != slot: continue
        i = Q.get_triangle_indices(dm, t); i = i[0] if isinstance(i, tuple) else i
        p = [x for x in Q.get_triangle_positions(dm, t) if isinstance(x, u.Vector)]
        ids.append(t); verts.append((i.x, i.y, i.z)); pos.append([(v.x, v.y, v.z) for v in p])
    def size(p):
        (ax, ay, az), (bx, by, bz) = [[p[n][c] - p[0][c] for c in range(3)] for n in (1, 2)]
        return math.hypot(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)
    sizes = [size(p) for p in pos]; limit = statistics.median(sizes) * 40
    plain = [n for n, x in enumerate(sizes) if x > limit]   # the big triangles between the rings of the plain trunk
    rows = {v: p for n in plain for v, p in zip(verts[n], pos[n])}
    keys = sorted(rows, key=lambda v: rows[v][2]); rings = [[keys[0]]]
    for v in keys[1:]:
        if rows[v][2] - rows[rings[-1][-1]][2] > 8: rings.append([])
        rings[-1].append(v)
    middle = lambda ps: [statistics.fmean(p[c] for p in ps) for c in range(3)]
    heart = [middle([rows[v] for v in r]) for r in rings]; level = [h[2] for h in heart]
    # The panel is laid on to and fro, so nothing shows where it ends; it may only turn round on a ring, never inside a triangle.
    turn = [z / TALL for z in level]; plain_turn = list(turn)
    for n in range(math.ceil(turn[0]), int(turn[-1]) + 1): turn[min(range(len(turn)), key=lambda i: abs(plain_turn[i] - n))] = n
    ring = {v: j for j, r in enumerate(rings) for v in r}
    axis = []   # the middle of the trunk at each height of the foot
    if whole:
        slices = collections.defaultdict(list)
        for ps in pos:
            for q in ps:
                if q[2] < level[0] - 5: slices[int(q[2] // 20)].append(q)
        axis = [middle(slices[n]) for n in sorted(slices)]
    axis += heart
    def centre(z):
        if z <= axis[0][2]: return axis[0]
        for lo, hi in zip(axis, axis[1:]):
            if z <= hi[2]: f = (z - lo[2]) / max(hi[2] - lo[2], .01); return [lo[c] + (hi[c] - lo[c]) * f for c in range(2)]
        return axis[-1]
    left, right, top, bottom = panel; done = 0
    for n in range(len(ids)) if whole else plain:
        t, vs, ps = ids[n], verts[n], pos[n]
        if whole and max(q[2] for q in ps) < 25 and min(math.hypot(q[0] - axis[0][0], q[1] - axis[0][1]) for q in ps) > 24:   # the ground scanned with the foot: dead leaves
            fold = lambda x: abs((x / 60 + 1) % 2 - 1)
            UV.set_mesh_triangle_u_vs(dm, 0, t, u.GeometryScriptUVTriangle(*[u.Vector2D(.07 + .17 * fold(q[0]), .33 + .19 * fold(q[1])) for q in ps]), True); done += 1
            continue
        a, s = [], []
        for v, p in zip(vs, ps):
            j = ring.get(v); c = heart[j] if j is not None else centre(p[2])
            a.append((math.atan2(p[1] - c[1], p[0] - c[0]) / (2 * math.pi)) % 1); s.append(turn[j] if j is not None else p[2] / TALL)
        mid = math.atan2(sum(math.sin(x * 2 * math.pi) for x in a), sum(math.cos(x * 2 * math.pi) for x in a)) / (2 * math.pi) % 1
        a = [mid + (x - mid + .5) % 1 - .5 for x in a]   # one piece, also across the seam
        w = [u.Vector2D(left + (right - left) * x, bottom - (bottom - top) * abs((y + 1) % 2 - 1)) for x, y in zip(a, s)]
        UV.set_mesh_triangle_u_vs(dm, 0, t, u.GeometryScriptUVTriangle(*w), True); done += 1
    o = u.GeometryScriptCopyMeshToAssetOptions()
    for name, v in dict(enable_recompute_normals=False, enable_recompute_tangents=True, enable_remove_degenerates=False, replace_materials=False, apply_nanite_settings=False, emit_transaction=False).items(): o.set_editor_property(name, v)
    w = u.GeometryScriptMeshWriteLOD()
    before = m.get_editor_property('nanite_settings').enabled
    G.copy_mesh_to_static_mesh(dm, m, o, w)
    assert m.get_editor_property('nanite_settings').enabled == before
    u.EditorAssetLibrary.save_loaded_asset(m, False)
    u.log_warning(f'WW bark {k}: {done} of {len(ids)} triangles laid, {len(rings)} rings from {level[0]:.0f} cm, nanite {before}, {[s.material_interface.get_name() for s in m.static_materials]}')

lay('A', 1, False, PANEL['a'])
lay('B', 1, False, PANEL['b'])
lay('C', 3, True, PANEL['a'])
# The third had the branches' bark, laid out for branches: it wears the first one's trunk (and so its twin that can be cut).
m = u.load_asset(f'{ROOT}/StaticMeshes/SM_Fir_C')
m.set_material(3, u.load_asset(f'{ROOT}/Materials/fir_tree_01_trunk_a')); u.EditorAssetLibrary.save_loaded_asset(m, False)
u.log_warning(f'WW bark done, the third wears {m.get_material(3).get_name()}')
