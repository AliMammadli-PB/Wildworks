"""The glass of the wreck's cabin, apart from its hull: what one sees through cannot be drawn by Nanite, and the hull is Nanite.
    python Art/blender/panes.py            (after wreck.py -- PlaneHull PlaneHullPanes)
If GX_PlaneHull.glb still holds its glass (as it did up to build 20), it is taken out and the rest of the file stays byte for byte; GX_PlaneHullPanes.glb stands on the same origin. Run again it paints the panes anew.
The side windows get what the door's has: dust along the rubber, dried rain, scratches of the sand; the windscreen gets thinner cracks that run from the hole, and the same dust."""
import json, math, random, struct
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt as far, gaussian_filter as soft
FOUND = Path(__file__).resolve().parents[2] / 'Art/genesis/found'; HULL, PANES = FOUND / 'GX_PlaneHull.glb', FOUND / 'GX_PlaneHullPanes.glb'; GLASS = ('GX_Clear', 'GX_ClearCracked')

def read(p): b = p.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:]
def tris(d): return sum(d['accessors'][p['indices']]['count'] // 3 for m in d['meshes'] for p in m['primitives'])
def without(d, raw, names):   # the same file less some of its materials, and less every picture and number only they used
    prims = d['meshes'][0]['primitives']; prims[:] = [p for p in prims if d['materials'][p['material']]['name'] not in names]; order = {}
    def keep(kind, i): return order.setdefault(kind, {}).setdefault(i, len(order[kind]))
    for p in prims: p['material'] = keep('materials', p['material']); p['indices'] = keep('accessors', p['indices']); p['attributes'] = {k: keep('accessors', v) for k, v in p['attributes'].items()}
    def textures(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k.endswith('Texture') and isinstance(v, dict) and 'index' in v: v['index'] = keep('textures', v['index'])
                else: textures(v)
    d['materials'] = [d['materials'][i] for i in order['materials']]; [textures(m) for m in d['materials']]; d['textures'] = [d['textures'][i] for i in order['textures']]
    for t in d['textures']: t['source'] = keep('images', t['source'])
    d['images'] = [d['images'][i] for i in order['images']]; d['accessors'] = [d['accessors'][i] for i in order['accessors']]; out, views = bytearray(), []
    for o in d['accessors'] + d['images']: v = dict(d['bufferViews'][o['bufferView']]); a = v.get('byteOffset', 0); out += b'\0' * (-len(out) % 4); v['byteOffset'] = len(out); out += raw[a:a + v['byteLength']]; o['bufferView'] = len(views); views.append(v)
    out += b'\0' * (-len(out) % 4); d['bufferViews'] = views; d['buffers'] = [{'byteLength': len(out)}]; return d, bytes(out)
def write(p, d, raw): j = json.dumps(d, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); p.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(raw)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(raw), b'BIN\0') + raw)

# ---- the glass by itself
d, raw = read(HULL); whole = any(m['name'] in GLASS for m in d['materials']); all_ = tris(d)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(HULL if whole else PANES)); o = next(o for o in bpy.data.objects if o.type == 'MESH'); me = o.data
import bmesh
bm = bmesh.new(); bm.from_mesh(me); at = [i for i, m in enumerate(me.materials) if m.name in GLASS]; bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in at], context='FACES')
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); clear, crack = (next(i for i in at if me.materials[i].name == n) for n in GLASS)
def step(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def grain(n, beta, seed): r = np.random.default_rng(seed); f = np.fft.rfft2(r.normal(size=(n, n))); k = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]) * n; k[0, 0] = 1; a = np.fft.irfft2(f / k ** beta, (n, n)); a -= a.min(); return (a / a.max()).astype('f')
def srgb(c): return np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
def filled(size, faces, uv): im = Image.new('L', (size, size)); q = ImageDraw.Draw(im); [q.polygon([(l[uv].uv.x * size, l[uv].uv.y * size) for l in f.loops], fill=255, outline=255) for f in faces]; return np.asarray(im) > 0   # row 0 is the foot, as Blender keeps its pictures
uv = bm.loops.layers.uv.active; S, T = 2048, 1024; left = {f for f in bm.faces if f.material_index == clear}; panes = []
while left:
    some = [left.pop()]
    for f in some:
        for e in f.edges:
            for g in e.link_faces:
                if g in left: left.discard(g); some.append(g)
    panes.append(some)
panes.sort(key=lambda P: (sum(f.calc_center_median().x for f in P) / len(P), P[0].calc_center_median().y)); assert len(panes) == 4, len(panes)
col, alpha, rough = np.zeros((S, S, 3), 'f') + (.02, .02, .018), np.zeros((S, S), 'f'), np.full((S, S), .5, 'f'); L = .90   # metres that one quarter of the picture holds
for k, P in enumerate(panes):
    big = max(P, key=lambda f: f.calc_area()).normal; n = sum((f.normal * (1 if f.normal.dot(big) > 0 else -1) * f.calc_area() for f in P), Vector()).normalized(); up = (Vector((0, 0, 1)) - n * n.z).normalized(); side = up.cross(n)
    V = np.array([(v.co.dot(side), v.co.dot(up)) for f in P for v in f.verts]); lo, hi = V.min(0), V.max(0); assert max(hi - lo) < L - .03, hi - lo; lo -= .012; ox, oy = k % 2, k // 2
    for f in P:
        for l in f.loops: l[uv].uv = ((l.vert.co.dot(side) - lo[0]) / L / 2 + ox / 2, (l.vert.co.dot(up) - lo[1]) / L / 2 + oy / 2)
    cut = slice(oy * T, oy * T + T), slice(ox * T, ox * T + T); pane = filled(S, P, uv)[cut]; cm = L * 100 / T; r = far(pane) * cm; y, x = np.mgrid[:T, :T].astype('f'); a, b, c = (grain(T, q, 31 + 10 * k + i) for i, q in enumerate((1.4, .9, 1.1)))
    height = (y - pane.any(1).argmax()) * cm; run = soft(grain(T, .5, 34 + 10 * k), (46, 1.1)); run = (run - run.min()) / (run.max() - run.min())
    rim = np.exp(-np.maximum(r - .25, 0) / (.55 + 2.6 * step(a, .3, .75))); foot = np.exp(-np.maximum(height, 0) / (2.5 + 7 * step(a, .3, .7))); film = .055 + .11 * step(a * .7 + b * .3, .42, .66); streak = step(run, .56, .78) * step(b, .3, .6) * (.35 + .65 * step(height, 34, 4))
    dirt = np.clip(film + .50 * rim * (.55 + .45 * b) + .34 * foot * (.5 + .5 * c) + .15 * streak + step(b, .66, .74) * .22 * step(a, .4, .6), 0, .72); rng = np.random.default_rng(8 + k); im = Image.new('L', (T * 2, T * 2)); q = ImageDraw.Draw(im)
    for i in range(130):   # most follow the wiping hand, some go anywhere
        u, v = rng.uniform(0, T * 2, 2); w = rng.normal(.35, .22) if i % 4 else rng.uniform(0, 3.1); l = rng.gamma(2., 45); e = rng.normal(0, .25); q.line([(u + l * f * math.cos(w + e * f), v + l * f * math.sin(w + e * f)) for f in np.linspace(0, 1, 9)], fill=int(rng.uniform(50, 215)), width=1 + (i % 11 == 0))
    line = np.asarray(im.resize((T, T), Image.LANCZOS), 'f') / 255; seal = step(r + .10 * (a - .5), 1.55, 1.40); bulge = np.sqrt(np.clip(1 - ((r - .75) / .85) ** 2, 0, 1)); w = np.clip(line * 1.3, 0, 1)[..., None]
    dust = np.array((.300, .245, .170), 'f') * (.72 + .55 * c[..., None]); dust = dust * (1 - w) + np.array((.62, .62, .60), 'f') * w; rubber = (.011 + .016 * bulge * (.6 + .8 * b) + .050 * step(c, .56, .74) * (1 - bulge * .5))[..., None] * np.array((1.06, 1., .90), 'f')
    col[cut] = dust * (1 - seal[..., None]) + rubber * seal[..., None]; alpha[cut] = np.maximum(np.clip(dirt + line * .30, 0, .8), seal); rough[cut] = np.clip(.10 + 1.25 * np.clip(dirt - .06, 0, 1) + line * .3, 0, .9) * (1 - seal) + (.58 + .25 * c) * seal

# ---- the windscreen: laminated glass struck twice. Its picture lies as film.py laid it, one metre and four across, three quarters of a metre up
def struck():
    r = random.Random(19); D = S * 2; im = Image.new('L', (D, D)); q = ImageDraw.Draw(im); wide, tall = 1.04, .74   # metres; the picture is not square on the glass, so all is drawn in metres
    def go(p, a, l): return p[0] + math.cos(a) * l, p[1] + math.sin(a) * l
    def seg(p, t, light, mm): q.line((p[0] / wide * D, p[1] / tall * D, t[0] / wide * D, t[1] / tall * D), fill=int(255 * min(1, light)), width=max(1, round(mm / 1000 / wide * D)))
    for c, reach, rays, first in (((.69 * wide, .46 * tall), .72, 27, .10), ((.26 * wide, .62 * tall), .30, 17, .004)):   # the hole, and a stone from the propeller
        ways = [(i + r.uniform(-.38, .38)) * 2 * math.pi / rays for i in range(rays)]; lines = []
        for a in ways:   # a ray runs nearly straight, bends a little where it meets a flaw, forks once or not at all, and catches the light only here and there
            p, b, l, stop, pts, glint = go(c, a, first), a, first, first + reach * r.triangular(.12, 1, .42), [], r.uniform(.35, .9); pts.append((l, p)); fork = r.uniform(.3, .8) * stop if r.random() < .4 else 9
            while l < stop:
                n = r.uniform(.012, .035); b += r.gauss(0, .035); t = go(p, b, n); glint = min(1, max(.18, glint + r.uniform(-.3, .3))); fade = 1 - .55 * l / stop; seg(p, t, glint * fade, .7 + 1.1 * max(0, 1 - l / .16)); p = t; l += n; pts.append((l, p))
                if l > fork:
                    fork = 9; z, e, m = p, b + r.choice((-1, 1)) * r.uniform(.25, .6), r.uniform(.03, .16)
                    while m > 0: t = go(z, e, .018); seg(z, t, glint * .6, .5); z = t; e += r.gauss(0, .05); m -= .018
            lines.append(pts)
        for ring, l in enumerate([first + .012 * 1.42 ** i for i in range(9)]):   # arcs from ray to ray, close together by the blow, rare further out
            for i in range(rays):
                if r.random() > (.80 - .085 * ring): continue
                ends = [min(P, key=lambda s: abs(s[0] - l * r.uniform(.94, 1.06))) for P in (lines[i], lines[(i + 1) % rays])]
                if any(abs(e[0] - l) > .03 for e in ends): continue
                (x0, y0), (x1, y1) = (e[1] for e in ends); mx, my = (x0 + x1) / 2, (y0 + y1) / 2; k = r.uniform(.0, .10); mx += (mx - c[0]) * k; my += (my - c[1]) * k; g = r.uniform(.25, .85) * (1 - ring * .06); seg((x0, y0), (mx, my), g, .6); seg((mx, my), (x1, y1), g * r.uniform(.6, 1), .6)
        for i in range(260 if first > .05 else 90): p = go(c, r.uniform(0, 6.3), first + abs(r.gauss(0, .035 if first > .05 else .012))); a = r.uniform(0, 6.3); seg(p, go(p, a, r.uniform(.001, .006)), r.uniform(.4, 1), r.uniform(.5, 1.6))   # crushed glass and flakes
    return np.asarray(im.resize((S, S), Image.LANCZOS), 'f') / 255
E_ = [f for f in bm.faces if f.material_index == crack]; pane = filled(S, E_, uv); line = struck(); yy, xx = np.mgrid[:S, :S].astype('f') / S; away = far(pane, sampling=(74 / S, 104 / S)); hole = np.hypot((xx - .69) * 1.04, (yy - .46) * .74) < .29; edge = np.where(hole, 9., away)   # dust gathers along the frame, not along the break
a, b, c = (np.asarray(Image.fromarray(grain(1024, q, 71 + i)).resize((S, S), Image.BICUBIC)) for i, q in enumerate((1.4, .9, 1.1))); rim = np.exp(-np.maximum(edge - .3, 0) / (.8 + 3.2 * step(a, .3, .75))); foot = np.exp(-np.maximum((yy.max() - yy) * 74 - 2, 0) / 9)
dirt = np.clip(.07 + .13 * step(a * .7 + b * .3, .40, .66) + .42 * rim * (.5 + .5 * b) + .20 * foot * (.4 + .6 * c) + .12 * step(b, .64, .74) * step(a, .4, .6), 0, .7); lip = np.exp(-np.abs(away - .15) / .28) * hole * (.35 + .65 * b); line = np.maximum(line, lip * .8); haze = soft(line, 5) * .45; w = np.clip(line * 1.2 + haze, 0, 1)[..., None]
broken = np.dstack([srgb(np.array((.300, .245, .170), 'f') * (.72 + .55 * c[..., None]) * (1 - w) + np.array((.60, .64, .62), 'f') * w), np.clip(dirt + line * .85 + haze * .6, 0, .94)]); dull = np.clip(.10 + 1.2 * np.clip(dirt - .06, 0, 1) + line * .35, 0, .9)

# ---- paint them, and write both files
which = [int(f.material_index == crack) for f in bm.faces]; bm.to_mesh(me); bm.free(); me.materials.clear(); o.name = me.name = 'GX_PlaneHullPanes'
def paint(name, rgba, rough):
    m = bpy.data.materials.new(name + '_'); m.use_nodes = True; m.blend_method = 'BLEND'; m.use_backface_culling = False; t = m.node_tree; B = t.nodes['Principled BSDF']; h = rgba.shape[0]; one = np.ones((h, h), 'f')
    def image(n, px, data): i = bpy.data.images.new(n, h, h, alpha=not data); data and setattr(i.colorspace_settings, 'name', 'Non-Color'); i.pixels.foreach_set(px.astype('f').ravel()); i.update(); i.pack(); e = t.nodes.new('ShaderNodeTexImage'); e.image = i; return e
    e = image(name[3:] + 'Pane_c', rgba, False); t.links.new(e.outputs[0], B.inputs['Base Color']); t.links.new(e.outputs[1], B.inputs['Alpha']); g = image(name[3:] + 'Pane_r', np.dstack([one, rough, one * 0, one]), True); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(g.outputs[0], s.inputs[0]); t.links.new(s.outputs[1], B.inputs['Roughness']); t.links.new(s.outputs[2], B.inputs['Metallic']); return m
new = [paint('GX_Clear', np.dstack([srgb(col), alpha]), rough), paint('GX_ClearCracked', broken, dull)]
for m in list(bpy.data.materials):
    if m not in new: bpy.data.materials.remove(m)
for m in new: m.name = m.name[:-1]; me.materials.append(m)
me.polygons.foreach_set('material_index', which); me.update(); assert [m.name for m in me.materials] == list(GLASS); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=str(PANES), export_format='GLB', use_selection=True, export_yup=True, export_image_format='AUTO', export_animations=False)
if whole: write(HULL, *without(d, raw, GLASS))
h, p = read(HULL)[0], read(PANES)[0]; print('WW hull', tris(h), 'panes', tris(p), [m['name'] for m in p['materials']]); assert len(p['materials']) == 2; assert not any(m.get('alphaMode') == 'BLEND' for m in h['materials']) and (not whole or tris(h) + tris(p) == all_), (tris(h), tris(p), all_)
info = FOUND / 'models.json'; t = info.read_text(encoding='utf-8').split('\n'); k = next(i for i, l in enumerate(t) if l.startswith(' "PlaneHull":')); q = json.loads(t[k].strip().rstrip(',').split(':', 1)[1]); q['triangles'] = tris(h); q['note'] = 'one origin for PlaneHull, PlaneHullPanes, PlaneWing, PlaneTail, PlaneDoor and PlaneProp: put all at the same place'; t[k] = f' "PlaneHull": {json.dumps(q, ensure_ascii=False)},'
t = [l for l in t if not l.startswith(' "PlaneHullPanes":')]; t.insert(k + 1, f' "PlaneHullPanes": {json.dumps(dict(q, note="the glass of the cabin, on the origin of PlaneHull: see-through, so never Nanite; solid, as it was in the hull", triangles=tris(p)), ensure_ascii=False)},'); info.write_text('\n'.join(t), encoding='utf-8'); json.loads('\n'.join(t))
