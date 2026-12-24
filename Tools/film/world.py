# The finished world of the film: film.py --mode final reads this over its own grey blocks. Same names, same places.
# Pictures and plants: Poly Haven and ambientCG (CC0; Tools/fetch_polyhaven.py, Art/island/surfaces), Art/genesis/found.
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
CACHE = ROOT / 'Art/film/cache'; CACHE.mkdir(parents=True, exist_ok=True); HAVEN = ROOT / 'Art/polyhaven'; SURF = ROOT / 'Art/island/surfaces'
LAND_KINDS = np.array([[.05, .10, .13], [.40, .33, .23], [.050, .055, .026], [.036, .043, .021], [.080, .085, .038], [.085, .105, .038], [.120, .098, .056], [.300, .195, .115], [.175, .165, .150], [.80, .83, .88]], np.float32)
def grain(n, beta, seed):
    """A square of noise that repeats, mean 0, spread 1: large shapes over small ones the more, the greater beta"""
    r = np.random.default_rng(seed); f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]); f[0, 0] = 1; a = np.fft.irfft2(np.fft.rfft2(r.normal(size=(n, n))) * f ** (-beta / 2), (n, n)); a -= a.mean(); return (a / a.std()).astype(np.float32)
def pictures():
    """The island and its sea from above, half a metre a pixel, painted once from the game's own height, kinds of land and snow"""
    a, b = CACHE / 'land.jpg', CACHE / 'sea.jpg'
    if a.exists() and b.exists(): return a, b
    N = 8064; maps = np.fromfile(I / 'maps.bin', np.uint8).reshape(4, 1008, 1008); up = lambda m, n=N: np.asarray(Image.fromarray(m).resize((n, n), Image.BICUBIC))
    big, mid, fine = grain(2016, 2.6, 1), grain(2016, 2.0, 2), grain(2016, 1.2, 3); T = 504; out = np.zeros((N, N, 3), np.uint8); h2 = np.asarray(Image.fromarray(H[:4032, :4032]).resize((N, N), Image.BILINEAR)); gy, gx = np.gradient(H[:4032, :4032]); steep = np.asarray(Image.fromarray(np.hypot(gx, gy).astype(np.float32)).resize((N, N), Image.BILINEAR)); snow = up(maps[1]); wet = up(maps[2]); kinds = np.where(maps[0] == 2, 3, maps[0]); masks = [up(np.asarray(Image.fromarray(((kinds == k) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)))) for k in range(10)]
    wide = np.asarray(Image.fromarray(big).resize((N, N), Image.BICUBIC))   # one great square of the slow noise: nothing repeats that can be seen
    for y in range(0, N, T):
        for x in range(0, N, T):
            s = np.s_[y:y + T, x:x + T]; q = np.s_[y % 2016:y % 2016 + T, x % 2016:x % 2016 + T]; m, g, w, slow = mid[q], fine[q], big[q], wide[s]
            k = np.argmax(np.stack([masks[i][s].astype(np.float32) + 55 * np.roll(slow, 97 * i, 1) + 34 * np.roll(m, 137 * i, 0) + 16 * np.roll(g, 71 * i, 1) for i in range(10)]), 0); c = LAND_KINDS[k]; tone = np.exp(.22 * slow + .20 * m + .22 * g)[..., None]; c = c * tone * (1 + np.stack([.10 * w, .02 * w, -.10 * w], -1))
            z = h2[s]; st = steep[s]; d = np.clip(wet[s] / 255., 0, 1)[..., None]; c = c * (1 - .35 * d); rock = np.clip((st + .16 * m + .10 * g - .72) / .22, 0, 1)[..., None]; bands = .82 + .22 * np.sin(z * 1.1 + 2.2 * m + .8 * w)[..., None]; c = c * (1 - rock) + np.array([.150, .138, .122]) * bands * np.exp(.30 * g)[..., None] * rock
            sn = (snow[s] > 40)[..., None] * np.clip((snow[s] / 255. - .42 + .16 * m + .10 * g - .45 * np.clip(st - .9, 0, 1)) / .16, 0, 1)[..., None]; c = c * (1 - sn) + np.array([.80, .83, .88]) * (.96 + .04 * g[..., None]) * sn; shore = np.clip((SEA + 1.1 + .25 * m - z) / .9, 0, 1)[..., None]; c = c * (1 - .5 * shore); c = np.clip(c, 0, 1); out[s] = (np.where(c < .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255).astype(np.uint8)
    Image.fromarray(out).save(a, quality=95); del out
    z = H[:4032, :4032]; d = np.clip(SEA - z, 0, 60); m = np.tile(mid, (2, 2)); g = np.tile(fine, (2, 2)); t = np.exp(-d / 3.2)[..., None]; c = np.array([.006, .026, .040]) * (1 - t) + np.array([.050, .125, .115]) * t; c = c * np.exp(.10 * m)[..., None]; out_ = np.clip(3.2 * np.asarray(Image.fromarray(((d > 3.5) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))) / 255. - .25, 0, 1)   # surf only where the open sea is near
    foam = out_ * np.clip((1.25 - d + .55 * m + .55 * g) / .5, 0, 1) * (d < 3.2) + out_ * np.clip((.30 - np.abs(d - 2.3 + .7 * m) + .28 * g - .15) / .2, 0, 1) * .75
    c = c * (1 - foam[..., None]) + .72 * foam[..., None]; Image.fromarray((np.where(c < .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - .055) * 255).clip(0, 255).astype(np.uint8)).save(b, quality=94); return a, b
def node(t, kind, **kw):
    n = t.nodes.new(kind)
    for k, v in kw.items(): n.inputs[k].default_value = v
    return n
def over(t, picture):   # a picture of the whole island laid over it from above
    g = node(t, 'ShaderNodeNewGeometry'); m = node(t, 'ShaderNodeMapping'); m.inputs['Location'].default_value = (.5, .5, 0); m.inputs['Scale'].default_value = (1 / 4032, 1 / 4032, 1); t.links.new(g.outputs['Position'], m.inputs[0]); i = node(t, 'ShaderNodeTexImage'); i.image = bpy.data.images.load(str(picture), check_existing=True); i.extension = 'EXTEND'; t.links.new(m.outputs[0], i.inputs[0]); return i, g
def photo(t, file, metres, g, data=False, turn=0.):   # a photograph of the ground, tiled every so many metres
    m = node(t, 'ShaderNodeMapping'); m.inputs['Scale'].default_value = [1 / metres] * 3; m.inputs['Rotation'].default_value = (0, 0, turn); t.links.new(g.outputs['Position'], m.inputs[0]); i = node(t, 'ShaderNodeTexImage'); i.image = bpy.data.images.load(str(file), check_existing=True)
    if data: i.image.colorspace_settings.name = 'Non-Color'
    t.links.new(m.outputs[0], i.inputs[0]); return i
def math_(t, op, a, b=None):
    n = node(t, 'ShaderNodeMath'); n.operation = op
    for k, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[k].default_value = v
        else: t.links.new(v, n.inputs[k])
    return n.outputs[0]
HAZE = (.60, .66, .73)
def land_material():
    if 'LandF' in bpy.data.materials: return bpy.data.materials['LandF']
    m = bpy.data.materials.new('LandF'); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; i, g = over(t, pictures()[0]); d = photo(t, SURF / 'forest_ground_04_c.jpg', 3.1, g); d2 = photo(t, SURF / 'rock_ground_02_c.jpg', 23., g, turn=.7)
    grey = lambda q: (lambda b: (t.links.new(q.outputs[0], b.inputs[0]), b.outputs[0])[1])(node(t, 'ShaderNodeRGBToBW')); both = math_(t, 'ADD', math_(t, 'MULTIPLY', grey(d), 2.4), math_(t, 'MULTIPLY', grey(d2), 1.6)); far = math_(t, 'POWER', 2.718, math_(t, 'MULTIPLY', node(t, 'ShaderNodeCameraData').outputs['View Distance'], -1 / 500.)); f = math_(t, 'ADD', math_(t, 'MULTIPLY', math_(t, 'SUBTRACT', both, 1.), far), 1.)
    x = node(t, 'ShaderNodeVectorMath'); x.operation = 'SCALE'; t.links.new(i.outputs[0], x.inputs[0]); t.links.new(f, x.inputs['Scale']); t.links.new(x.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .92; b = node(t, 'ShaderNodeBump', Strength=.55, Distance=.35); n = node(t, 'ShaderNodeTexNoise', Scale=.35, Detail=9., Roughness=.62); t.links.new(g.outputs['Position'], n.inputs['Vector']); t.links.new(n.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal']); air(m, rgb=NIGHT_AIR if DARK else HAZE); return m
grey_island = island
def island(step=4, box_=None, name='Island', skip=None):
    if name == 'Near' and step > 1: return   # the whole of it is that fine already
    o = grey_island(max(2, step // 2) if step > 1 else 1, box_, name, skip); o.data.materials.clear(); o.data.materials.append(land_material()); return o
grey_sea = sea
def sea():
    grey_sea(); m = bpy.data.materials['Sea']; l = m.copy(); l.name = 'LakeF'; l.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.020, .038, .036, 1); l.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .05
    for o in bpy.data.objects:
        if o.name.startswith('Lake') and o.type == 'MESH': o.data.materials[0] = l
    t = m.node_tree; p = t.nodes['Principled BSDF']; i, g = over(t, pictures()[1]); t.links.new(i.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .16; p.inputs['IOR'].default_value = 1.33
    b = next(n for n in t.nodes if n.type == 'BUMP'); old = next(n for n in t.nodes if n.type == 'TEX_NOISE'); old.inputs['Scale'].default_value = .035; old.inputs['Roughness'].default_value = .62; old.inputs['Detail'].default_value = 9; st = node(t, 'ShaderNodeMapping'); st.inputs['Scale'].default_value = (1, .45, 1); st.inputs['Rotation'].default_value = (0, 0, 1.15); t.links.new(g.outputs['Position'], st.inputs[0]); t.links.new(st.outputs[0], old.inputs['Vector']); b.inputs['Distance'].default_value = 4.5; b.inputs['Strength'].default_value = .8
# ---- many of one thing
def scatter(name, at, turn, size, kinds, which, tip=None):
    """The objects of kinds set out at the points at (n x 3), turned about Z and scaled; geometry nodes, so that a hundred thousand cost nothing"""
    k_ = bpy.data.collections.new(name + 'Kinds')
    for i, o in enumerate(kinds):
        o.name = f'{name}{i:02d}'
        for c in list(o.users_collection): c.objects.unlink(o)
        k_.objects.link(o); o.location = (0, 0, 0)
    m = bpy.data.meshes.new(name); m.vertices.add(len(at)); m.vertices.foreach_set('co', np.asarray(at, np.float32).ravel()); rot = np.zeros((len(at), 3), np.float32); rot[:, 2] = turn
    if tip is not None: rot[:, :2] = tip
    for n, kind, v in (('rot', 'FLOAT_VECTOR', rot.ravel()), ('size', 'FLOAT', np.asarray(size, np.float32)), ('kind', 'INT', np.asarray(which, np.int32))): a = m.attributes.new(n, kind, 'POINT'); a.data.foreach_set('vector' if n == 'rot' else 'value', v)
    o = bpy.data.objects.new(name, m); S.collection.objects.link(o); g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes.new; i, q, p, c = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeInstanceOnPoints'), N('GeometryNodeCollectionInfo'); c.inputs[0].default_value = k_; c.inputs[1].default_value = True; c.inputs[2].default_value = True; p.inputs['Pick Instance'].default_value = True
    def attr(n, kind): a = N('GeometryNodeInputNamedAttribute'); a.data_type = kind; a.inputs[0].default_value = n; return next(s for s in a.outputs if s.enabled and s.name == 'Attribute')
    e = N('FunctionNodeEulerToRotation'); L = g.links.new; L(i.outputs[0], p.inputs['Points']); L(c.outputs[0], p.inputs['Instance']); L(attr('kind', 'INT'), p.inputs['Instance Index']); L(attr('rot', 'FLOAT_VECTOR'), e.inputs[0]); L(e.outputs[0], p.inputs['Rotation']); L(attr('size', 'FLOAT'), p.inputs['Scale']); L(p.outputs[0], q.inputs[0]); mod = o.modifiers.new('Set out', 'NODES'); mod.node_group = g; return o
def haven(name, pick=None, haze=False):
    """The parts of a Poly Haven model as single objects at the origin, standing on Z 0"""
    was = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(HAVEN / name / f'{name}.gltf') if (HAVEN / name).exists() else str(ROOT / f'Art/genesis/found/{name}.glb')); new = [o for o in bpy.data.objects if o not in was]; out = []
    for o in new:
        if o.type != 'MESH' or pick and not any(q in o.name for q in pick): continue
        w = o.matrix_world.copy(); o.parent = None; o.data.transform(w.to_3x3().to_4x4()); o.matrix_world = Matrix(); c = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', c); c = c.reshape(-1, 3); o['tall'] = float(c[:, 2].max()); out.append(o)
    [bpy.data.objects.remove(o) for o in new if o not in out]; return out
def far_fir(k):   # a fir of about 1500 triangles for woods seen from the air: whorls of drooping boughs, one metre tall
    r = np.random.default_rng(100 + k); v, f = [], []; n = 40
    for w in range(n):
        u = .07 + .93 * (w / n) ** .92; reach = (.185 + .03 * r.random()) * (1 - u) ** .82 + .008; arms = r.integers(9, 13); a0 = r.random() * 6.28
        for b in range(arms):
            a = a0 + 6.283 * b / arms + r.normal(0, .25); l = reach * r.uniform(.50, 1.22); d, s = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0]); wide = l * r.uniform(.13, .22) + .004; drop = l * r.uniform(.15, .55); o = np.array([0, 0, min(.985, u + r.normal(0, .016))]); i = len(v)
            v += [o + [0, 0, .014], o + d * l * .45 + s * wide - [0, 0, drop * .42], o + d * l * .45 - s * wide - [0, 0, drop * .42], o + d * l * .5 + [0, 0, .010 - drop * .28], o + d * l - [0, 0, drop], o + d * l * .78 + s * wide * .8 - [0, 0, drop * .98], o + d * l * .78 - s * wide * .8 - [0, 0, drop * .98]]; f += [(i, i + 1, i + 3), (i, i + 3, i + 2), (i + 3, i + 1, i + 5), (i + 3, i + 5, i + 4), (i + 3, i + 4, i + 6), (i + 3, i + 6, i + 2)]
    tv, tf = tube([(0, 0, -.02), (0, 0, .5), (0, 0, .97)], [.013, .008, .002], 6); i = len(v); v += [tuple(p) for p in tv]; f += [tuple(q + i for q in p) for p in tf]; o = mesh(f'FarFir{k}', v, f, None, False); m = bpy.data.materials.get('FarFir')
    if not m:
        m = bpy.data.materials.new('FarFir'); m.use_nodes = True; t = m.node_tree; q = t.nodes['Principled BSDF']; i_ = node(t, 'ShaderNodeObjectInfo'); c = node(t, 'ShaderNodeValToRGB'); e = c.color_ramp.elements; e[0].color, e[1].color = (.010, .022, .010, 1), (.034, .048, .014, 1); x = e.new(.55); x.color = (.017, .033, .012, 1); t.links.new(i_.outputs['Random'], c.inputs[0]); t.links.new(c.outputs[0], q.inputs['Base Color']); q.inputs['Roughness'].default_value = .9; q.inputs['Specular IOR Level'].default_value = .08; air(m, rgb=NIGHT_AIR if DARK else HAZE)
    o.data.materials.append(m); return o
def stand(box_=None, much=1.):   # where trees grow, and how tall
    r = np.random.default_rng(11); x0, y0, x1, y1 = box_ or (-2000, -2000, 2000, 2000); n = int((x1 - x0) * (y1 - y0) / 31 * much); x, y = r.uniform(x0, x1, n), r.uniform(y0, y1, n); maps = np.fromfile(I / 'maps.bin', np.uint8).reshape(4, 1008, 1008); j, i = (y / 4 + 504).astype(int), (x / 4 + 504).astype(int); b = maps[0][j, i]
    want = np.array([0, 0, .44, .50, .06, .09, .02, 0, .02, .015])[b]; clump = .55 + .45 * np.sin(x / 37 + 1.7 * np.sin(y / 53)) * np.sin(y / 41 + 1.3 * np.sin(x / 61)); u, v = np.clip(y + 2016, 1, 4031).astype(int), np.clip(x + 2016, 1, 4031).astype(int); z = H[u, v]; st = np.hypot(H[u + 1, v] - H[u - 1, v], H[u, v + 1] - H[u, v - 1]) / 2
    ok = (r.random(n) < want * clump * 1.5) & (z > SEA + 1.5) & (st < .85) & (maps[3][j, i] == 0) & (np.hypot(x - 60, y - 120) > 14) & (np.hypot(x - 92, y - 98) > CLEAR); return x[ok], y[ok], z[ok], r.uniform(9, 21, ok.sum()) * np.where(b[ok] >= 8, .5, 1), r
def firs(box_=None, much=1., near=None, but=None):
    x, y, z, h, r = stand(box_, much * (1. if near else 1.6))
    if but: k = np.hypot(x - but[0], y - but[1]) > but[2]; x, y, z, h = x[k], y[k], z[k], h[k]
    return scatter('Firs', np.stack([x, -y, z - .25], -1), r.uniform(0, 6.28, len(x)), h, [far_fir(k) for k in range(6)], r.integers(0, 6, len(x)))
# ---- cloud
def clouds(z=790., box_=(-4600, -900, -1500, 1700), n=300, seed=4, hole=None, big=1.):
    """A floor of cloud as real volume: a grid of about 13 m made by geometry nodes, and finer breaks in the shader. n over the ground decides how much of it is covered."""
    x0, y0, x1, y1 = box_; wide, deep = x1 - x0, y1 - y0; thin = np.clip(n / (wide * deep / 45000.), .15, 1.6); o = bpy.data.objects.new(f'Cloud{seed}', bpy.data.meshes.new(f'Cloud{seed}')); S.collection.objects.link(o); g = bpy.data.node_groups.new('Cloud', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = g.nodes.new, g.links.new; q, c, p, sep = N('NodeGroupOutput'), N('GeometryNodeVolumeCube'), N('GeometryNodeInputPosition'), N('ShaderNodeSeparateXYZ'); L(p.outputs[0], sep.inputs[0])
    def mth(op, a, b=None, clamp=False):
        m = N('ShaderNodeMath'); m.operation = op; m.use_clamp = clamp
        for k, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float, np.floating)): m.inputs[k].default_value = float(v)
            else: L(v, m.inputs[k])
        return m.outputs[0]
    def noise(scale, detail, flat=False):
        t = N('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; t.inputs['Roughness'].default_value = .55; v = N('ShaderNodeCombineXYZ'); L(mth('ADD', sep.outputs[0], 1000. * seed), v.inputs[0]); L(sep.outputs[1], v.inputs[1])
        if not flat: L(sep.outputs[2], v.inputs[2])
        L(v.outputs[0], t.inputs['Vector']); return t.outputs[0]
    cover = mth('MULTIPLY', mth('SUBTRACT', noise(1 / (420. * big), 2., True), .56 - .13 * thin), 5.2); lump = mth('MULTIPLY', mth('SUBTRACT', noise(1 / (120. * big), 5.), .47), 2.3)   # how high it is heaped here, and its heads
    top = mth('MULTIPLY', mth('SUBTRACT', 1., mth('POWER', 2.718, mth('MULTIPLY', mth('ADD', cover, lump), -.85))), 108.); base = z - 48.;   # never higher than 60 m over z
    up = mth('SUBTRACT', sep.outputs[2], base); d = mth('MULTIPLY', mth('DIVIDE', mth('SUBTRACT', top, up), 26., True), mth('DIVIDE', up, 14., True))
    if hole: far = mth('SQRT', mth('ADD', mth('POWER', mth('SUBTRACT', sep.outputs[0], hole[0]), 2), mth('POWER', mth('ADD', sep.outputs[1], hole[1]), 2))); d = mth('MULTIPLY', d, mth('DIVIDE', mth('SUBTRACT', far, hole[2]), 160., True))
    lo, hi = (x0, -y1, base - 2), (x1, -y0, base + 112.); c.inputs['Min'].default_value, c.inputs['Max'].default_value = lo, hi; cell = 13. if FINAL_CELL is None else FINAL_CELL
    for k, s in enumerate('XYZ'): c.inputs['Resolution ' + s].default_value = max(4, min(640, int((hi[k] - lo[k]) / (cell if k < 2 else cell * .7))))
    L(d, c.inputs['Density']); mt = N('GeometryNodeSetMaterial'); m = bpy.data.materials.get('CloudF') or cloud_material(); mt.inputs['Material'].default_value = m; L(c.outputs[0], mt.inputs[0]); L(mt.outputs[0], q.inputs[0]); mod = o.modifiers.new('Cloud', 'NODES'); mod.node_group = g; o.data.materials.append(m); return o
FINAL_CELL = None
def cloud_material():
    m = bpy.data.materials.new('CloudF'); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); a = node(t, 'ShaderNodeAttribute'); a.attribute_name = 'density'; g = node(t, 'ShaderNodeNewGeometry'); n = node(t, 'ShaderNodeTexNoise', Scale=1 / 58., Detail=9., Roughness=.66, Distortion=.9); t.links.new(g.outputs['Position'], n.inputs['Vector'])
    # the outer half is torn into shreds, and what is left of it is thin: the edge of a cloud is never a skin
    torn = math_(t, 'MULTIPLY', math_(t, 'SUBTRACT', n.outputs[0], .30), 2.7); d = math_(t, 'MAXIMUM', math_(t, 'SUBTRACT', math_(t, 'MULTIPLY', a.outputs['Fac'], 1.55), torn), 0.); d = math_(t, 'MULTIPLY', math_(t, 'POWER', d, 1.5), 1.25); v = node(t, 'ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (.995, .995, .995, 1); v.inputs['Anisotropy'].default_value = .30; t.links.new(math_(t, 'MULTIPLY', d, .085), v.inputs['Density']); v.inputs['Density Attribute'].default_value = ''
    # light that has been scattered more often than we follow it: a little of the sky's own
    v.inputs['Emission Color'].default_value = (.62, .72, .90, 1); t.links.new(math_(t, 'MULTIPLY', d, .00030 if DARK else .0060), v.inputs['Emission Strength']); t.links.new(v.outputs[0], t.nodes['Material Output'].inputs['Volume']); return m
# ---- in the wood
def boughs(rnd, g):   # what one falls through in shot 16: Dizayner's three branches, reaching over the way down from every side
    kinds = [bpy.data.objects[f'Wood_Branch{k}'] for k in (1, 2, 3)]
    for k in range(46):
        o = bpy.data.objects.new(f'Bough{k}', kinds[k % 3].data); S.collection.objects.link(o); a = rnd.uniform(0, 6.28); z = g + 2.6 + 13.5 * k / 46 + rnd.uniform(-.2, .2); far = rnd.uniform(1.25, 1.95); s = rnd.uniform(.9, 1.35); o.scale = (s, s, s); o.location = (LAND_[0] + far * math.cos(a), -LAND_[1] + far * math.sin(a), z); o.rotation_euler = (rnd.uniform(-.5, .5), rnd.uniform(-.05, .35), a + math.pi + rnd.uniform(-.35, .35))
def wood(r=26):
    x0, y0 = LAND_; o = island(1, (-20, -20, 200, 210), 'Near'); near = max(34., r); firs((x0 - 160, y0 - 160, x0 + 160, y0 + 160), 1.25, True, (x0, y0, near));   # the sun of the morning comes to the landing place through a gap
    x, y, z, h, rn = stand((x0 - near, y0 - near, x0 + near, y0 + near), 1.25); u_ = (x - x0) * .961 + (y - y0) * .276; side = abs((y - y0) * .961 - (x - x0) * .276); k = (np.hypot(x - x0, y - y0) < near) & ~((u_ > 0) & (side < 2.6 - .03 * u_)); x, y, z, h = x[k], y[k], z[k], h[k]
    big = haven('fir_tree_01', FIRS); which = rn.integers(0, len(big), len(x)); scatter('Fir', np.stack([x, -y, z - .12], -1), rn.uniform(0, 6.28, len(x)), h / np.array([o['tall'] for o in big])[which], big, which)
    n = 260; g = np.linspace(-13, 13, n); X, Y = np.meshgrid(g, g); Z = np.array([land(x0 + a, y0 + b) for a, b in zip(X.ravel(), Y.ravel())]).reshape(n, n); q = grain(n, 2.6, 5); edge = np.clip((13 - np.maximum(abs(X), abs(Y))) / 2.5, 0, 1); Z += .02 + edge * (.05 + .035 * q); global soil; soil = lambda a_, b_: float(Z[int(np.clip((b_ - y0 + 13) / 26 * (n - 1) + .5, 0, n - 1)), int(np.clip((a_ - x0 + 13) / 26 * (n - 1) + .5, 0, n - 1))]); v = np.stack([x0 + X, -(y0 + Y), Z], -1).reshape(-1, 3); i = np.arange(n * n).reshape(n, n); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist(); floor = mesh('Floor', v, f); under = Z - .5 * np.clip((2.75 - np.hypot(X, Y)) / .6, 0, 1); floor.data.vertices.foreach_set('co', np.stack([x0 + X, -(y0 + Y), under], -1).ravel().astype(np.float32))   # it goes under the finished piece
    w_, parts = bring('Wood'); w_.location = (x0, -y0, float(Z[n // 2, n // 2])); [setattr(parts[f'Wood_Branch{k}'], 'hide_render', True) for k in (1, 2, 3)]; bpy.context.view_layer.update(); piece = parts['Wood_Floor']; inv = piece.matrix_world.inverted(); old_soil = soil
    def on_piece(a_, b_):
        hit, p_, _, _ = piece.ray_cast(inv @ Vector((a_, -b_, 100)), Vector((0, 0, -1))) if math.hypot(a_ - x0, b_ - y0) < 2.7 else (False, None, None, None); return (piece.matrix_world @ p_).z if hit else old_soil(a_, b_)
    soil = on_piece
    m = bpy.data.materials.new('Floor'); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; ge = node(t, 'ShaderNodeNewGeometry'); a, b = [photo(t, SURF / f'{s}_c.jpg', w, ge, turn=u) for s, w, u in (('forest_ground_04', 2.4, 0), ('mud_forest', 2.9, .8))]; na, nb = [photo(t, SURF / f'{s}_n.jpg', w, ge, True, u) for s, w, u in (('forest_ground_04', 2.4, 0), ('mud_forest', 2.9, .8))]; no = node(t, 'ShaderNodeTexNoise', Scale=.55, Detail=4.); t.links.new(ge.outputs['Position'], no.inputs['Vector']); w = node(t, 'ShaderNodeMapRange'); w.inputs[1].default_value, w.inputs[2].default_value = .50, .60; t.links.new(no.outputs[0], w.inputs[0])
    def mixed(i_, j_, kind): x_ = node(t, 'ShaderNodeMix'); x_.data_type = 'RGBA'; t.links.new(w.outputs[0], x_.inputs[0]); s = [k_ for k_ in x_.inputs if k_.type == 'RGBA']; t.links.new(i_.outputs[0], s[0]); t.links.new(j_.outputs[0], s[1]); return next(k_ for k_ in x_.outputs if k_.type == 'RGBA')
    t.links.new(mixed(a, b, 0), p.inputs['Base Color']); nm = node(t, 'ShaderNodeNormalMap', Strength=1.2); nm.space = 'WORLD' if False else 'TANGENT'; bump = node(t, 'ShaderNodeBump', Strength=.7, Distance=.04); bw = node(t, 'ShaderNodeRGBToBW'); t.links.new(mixed(a, b, 0), bw.inputs[0]); t.links.new(bw.outputs[0], bump.inputs['Height']); t.links.new(bump.outputs[0], p.inputs['Normal']); p.inputs['Roughness'].default_value = .9; floor.data.materials.append(m)
    wide = np.arange(-96, 96.1, 1.5); Xw, Yw = np.meshgrid(wide, wide); nw = len(wide); Zw = np.array([land(x0 + a, y0 + b) for a, b in zip(Xw.ravel(), Yw.ravel())]).reshape(nw, nw) + .05 - .6 * np.clip((np.hypot(Xw, Yw) - 88) / 8, 0, 1); i = np.arange(nw * nw).reshape(nw, nw); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); mid = np.maximum(abs(Xw[:-1, :-1] + .75), abs(Yw[:-1, :-1] + .75)).ravel(); far = mesh('FloorFar', np.stack([x0 + Xw, -(y0 + Yw), Zw], -1).reshape(-1, 3), f[(mid > 11.3) & (mid < 96)].tolist()); far.data.materials.append(m)   # the same ground further out, so that the fine piece has no edge from above
    def clear_of(px, py):   # nothing before the lens of shots 17 and 18, on the way of the receiver, under the hand
        a, b = np.array([x0 - 1.75, y0 - .65]), np.array([x0, y0]); u = np.clip(((px - a[0]) * (b - a)[0] + (py - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1); return (np.hypot(px - a[0] - u * (b - a)[0], py - a[1] - u * (b - a)[1]) > .20 + .22 * u) & (np.hypot(px - x0, py - y0 - .07) > .45) & (np.hypot(px - x0 - .46, py - y0 - .16) > .24)
    def strew(name, kinds, count, spread, size, keep=0., low=.0, big_=False):   # keep: how far from the lens and the fallen it stays
        a_, l = rn.uniform(0, 6.28, count), np.abs(rn.normal(0, spread, count)); px, py = x0 + l * np.cos(a_), y0 + l * np.sin(a_); ok = (np.hypot(px - x0 + .5, py - y0 - .4) > keep) & (l < 12.5) & clear_of(px, py) & (l > (0 if big_ else 2.5)); px, py = px[ok], py[ok]; fx, fy = np.clip((px - x0 + 13) / 26 * (n - 1), 0, n - 1).astype(int), np.clip((py - y0 + 13) / 26 * (n - 1), 0, n - 1).astype(int); s = rn.uniform(*size, len(px)); return scatter(name, np.stack([px, -py, Z[fy, fx] - low], -1), rn.uniform(0, 6.28, len(px)), s, kinds, rn.integers(0, len(kinds), len(px)), rn.normal(0, .10, (len(px), 2)))
    strew('FernA', haven('fern_02'), 420, 8, (.55, 1.15), 2.0, .02, True); a_, l = rn.uniform(0, 6.28, 3200), rn.uniform(11, 46, 3200); px, py = x0 + l * np.cos(a_), y0 + l * np.sin(a_); far = haven('GX_FernClump1') + haven('GX_FernClump2') + haven('fern_02'); scatter('FernB', np.stack([px, -py, [land(a, b) - .03 for a, b in zip(px, py)]], -1), rn.uniform(0, 6.28, len(px)), rn.uniform(.7, 1.3, len(px)), far, rn.integers(0, len(far), len(px)))
    strew('Moss', [o_ for k_ in (1, 2, 3) for o_ in haven(f'GX_MossClump{k_}')], 520, 7, (.6, 1.3), .30, .01); strew('Twigs', [o_ for k_ in (1, 2, 3) for o_ in haven(f'GX_TwigClump{k_}')], 420, 7, (.6, 1.2), .25, .0); strew('Sorrel', [o_ for k_ in (1, 2, 3) for o_ in haven(f'GX_SorrelClump{k_}')], 520, 7, (.6, 1.1), .8, .0); strew('Sapling', haven('fir_sapling')[:2], 14, 9, (.5, 1.1), 3.2, .02); strew('Grass', haven('grass_medium_01')[:11], 500, 8, (.7, 1.3), 1.0, .01)
# ---- the last forty metres of the way down (shot 15)
def brook(): import lzma; return np.array(json.loads(lzma.decompress((ROOT / 'Art/island/vale.xz').read_bytes()).split(b'\n', 1)[0])['path']) / 100
def descent():
    x0, y0, near = 78., 130., 90.; firs((-300, -250, 500, 450), 1.3, None, (x0, y0, near)); w = brook()[:, :2]; wet = lambda x, y: np.sqrt(((np.stack([x, y], -1)[:, None] - w[None]) ** 2).sum(-1)).min(1)
    x, y, z, h, rn = stand((x0 - near, y0 - near, x0 + near, y0 + near), 2.1); T = np.linspace(DOWN['You'] - 6.1, DOWN['You'] - 2., 12); way = np.array([who_at('You', t)[:2] for t in T]); off = np.sqrt(((np.stack([x, y], -1)[:, None] - way[None]) ** 2).sum(-1)).min(1)
    k = (np.hypot(x - x0, y - y0) < near) & (wet(x, y) > 3.2) & (off > 2.8); x, y, z, h = x[k], y[k], z[k], h[k]
    big = haven('fir_tree_01', FIRS); which = rn.integers(0, len(big), len(x)); scatter('Fir', np.stack([x, -y, z - .12], -1), rn.uniform(0, 6.28, len(x)), h / np.array([o['tall'] for o in big])[which], big, which)
    def strew(name, kinds, count, reach, size, dry=2.2, low=.03):
        a, r = rn.uniform(0, 6.28, count), reach * np.sqrt(rn.random(count)); px, py = x0 + r * np.cos(a), y0 + r * np.sin(a); d = wet(px, py); k = (d > dry) & (np.hypot(px - 60, py - 120) > 4); px, py = px[k], py[k]
        scatter(name, np.stack([px, -py, [land(a, b) - low for a, b in zip(px, py)]], -1), rn.uniform(0, 6.28, len(px)), rn.uniform(*size, len(px)), kinds, rn.integers(0, len(kinds), len(px)))
    strew('Ferns', haven('GX_FernClump1') + haven('GX_FernClump2'), 5200, 55, (.9, 1.7)); strew('Twigs', haven('GX_TwigClump1') + haven('GX_MossClump1'), 2600, 45, (1., 1.9)); strew('Young', [o for q in 'ABC' for o in haven(f'GX_FirYoung{q}')], 90, 80, (.25, .8), 4.)
    p = brook(); p = p[np.hypot(p[:, 0] - x0, p[:, 1] - y0) < 110]; j = rn.integers(1, len(p) - 1, 1000); d = p[j + 1, :2] - p[j - 1, :2]; d /= np.hypot(*d.T)[:, None]; s = rn.choice([-1, 1], len(j)) * (p[j, 3] + rn.normal(.15, .6, len(j))); px, py = p[j, 0] - d[:, 1] * s, p[j, 1] + d[:, 0] * s
    kinds = [o for q in (1, 2, 3, 4) for o in haven(f'GX_StoneGroup{q}')]
    for m in {s.material for o in kinds for s in o.material_slots}:   # wet, grey river stones
        t = m.node_tree; b = t.nodes['Principled BSDF']; l = b.inputs['Base Color'].links; c = node(t, 'ShaderNodeMix'); c.data_type = 'RGBA'; c.blend_type = 'MULTIPLY'; c.inputs[0].default_value = 1.; s = [q for q in c.inputs if q.type == 'RGBA']; s[1].default_value = (.34, .33, .30, 1)
        if l: t.links.new(l[0].from_socket, s[0]); t.links.new(next(q for q in c.outputs if q.type == 'RGBA'), b.inputs['Base Color'])
    scatter('Stones', np.stack([px, -py, [land(a, b) - .04 for a, b in zip(px, py)]], -1), rn.uniform(0, 6.28, len(px)), 1.1 * np.exp(rn.normal(.35, .5, len(px))), kinds, rn.integers(0, len(kinds), len(px)))
grey_stream = stream
def stream():
    grey_stream(); m = bpy.data.materials.new('BrookF'); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; g = node(t, 'ShaderNodeNewGeometry'); p.inputs['Roughness'].default_value = .07
    n = node(t, 'ShaderNodeTexNoise', Scale=2.6, Detail=7., Roughness=.65); t.links.new(g.outputs['Position'], n.inputs['Vector']); b = node(t, 'ShaderNodeBump', Strength=.55, Distance=.05); t.links.new(n.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])
    f = node(t, 'ShaderNodeTexNoise', Scale=.55, Detail=9., Roughness=.72); t.links.new(g.outputs['Position'], f.inputs['Vector']); r = node(t, 'ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = .56, .70; e[0].color, e[1].color = (.022, .030, .022, 1), (.55, .62, .62, 1); t.links.new(f.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], p.inputs['Base Color'])
    o = bpy.data.objects['Brook']; o.data.materials.clear(); o.data.materials.append(m)
def camp():   # the observatory, as it stands in the game
    for o in haven('GX_Station'): o.rotation_mode = 'XYZ'; o.location = (60, -120, land(60, 120) - .03); o.rotation_euler = (0, 0, math.radians(-197))
FIRS = ['_c_'] if A.light else None   # --light: only the smallest of the three great firs, for a computer with little memory
