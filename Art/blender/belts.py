"""The belt, near to: a frame of folded steel with splices, rollers on axles, guide rails on brackets, a rubber belt that runs; its legs in three heights; its drive.
  blender -b -P Art/blender/belts.py       after Tools/fetch_polyhaven.py. WW_QUICK=1: a look only
Writes Art/genesis/belts/Belts.glb and its pictures. Then Tools/works_import.py.
BeltSeg is one metre along X, its belt's top at z 0, cut every 10 cm because the game bends it; ends meet the next one's. BeltLeg hangs down from z 0: S is 48 cm tall (a belt between
two machines on level ground), BeltLeg 100, L 220; the game takes the nearest and stretches it the little that is left. BeltDrive hangs under the first piece of a belt.
Surfaces: BeltFrame and BeltKit are baked sheets, BeltRubber is a picture that repeats every metre along X (its V), so that the game can move it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from steel import *
from PIL import Image
OUT = Path(os.environ['WW_OUT']) if os.environ.get('WW_OUT') else ROOT / 'Art/genesis/belts'; OUT.mkdir(parents=True, exist_ok=True); random.seed(4)
S = lambda k: stuff(k, 100.); mirror = Matrix.Diagonal((1, -1, 1, 1)); shift = lambda x: Matrix.Translation((x * .01, 0, 0))

# ---- rubber: the print of a woven press cloth, scuffs along the way, dust towards the edges. 48 cm by 1 m, runs on in V
def clouds(h, w, a, stretch, seed): # noise that repeats
    r = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(h)[:, None] * h * stretch, np.fft.rfftfreq(w)[None] * w; f = np.hypot(fx, fy); f[0, 0] = 1; q = np.fft.irfft2(np.fft.rfft2(r.standard_normal((h, w))) / f ** a, (h, w)); q -= q.mean(); return np.clip(q / q.std() * .2 + .5, 0, 1).astype('f')
def rubber():
    W, H = (512, 1024) if QUICK else (1024, 2048); y, x = np.mgrid[0:H, 0:W].astype('f'); u, v = x / W, y / H; sm = lambda q, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((q - a) / (b - a), 0, 1))
    weave = .5 + .5 * np.sin(2 * pi * (u * 120 + v * 250)) * np.sin(2 * pi * (u * 120 - v * 250)); f, g, big = clouds(H, W, 1.1, 1, 1), clouds(H, W, 1.2, .06, 2), clouds(H, W, 1.8, .6, 3); edge = sm(abs(u - .5), .33, .5); track = sm(abs(u - .5), .36, .20)
    rub = np.random.default_rng(8); marks = np.zeros((H, W), 'f')
    for _ in range(70): # what sharp things left
        x0, y0, L, s = rub.uniform(.12, .88) * W, rub.integers(H), int(rub.uniform(.02, .22) * H), rub.normal(0, .05); a = rub.uniform(.25, 1)
        for i in range(L): c = int(x0 + s * i); marks[(y0 + i) % H, c % W:(c % W) + rub.integers(1, 3)] = np.maximum(marks[(y0 + i) % H, c % W:(c % W) + 2][:1], a * sin(pi * i / L))
    dust = np.clip(.10 + .62 * edge * (.35 + f) + .30 * sm(big, .45, .8) + .22 * sm(g, .52, .8), 0, 1); worn = track * sm(g, .35, .7)
    c = np.array((.021, .021, .022), 'f') * (.75 + .5 * f)[..., None] * (.80 + .28 * weave)[..., None]; c += np.array((.030, .029, .028), 'f') * worn[..., None]; c = c * (1 - .20 * dust[..., None]) + np.array((.21, .18, .14), 'f') * .20 * dust[..., None] * (.6 + .4 * weave)[..., None]; c += marks[..., None] * .05
    t = (v * 8 - 1.1 * abs(u - .5)) % 1; rib = sm(t, .04, .12) * sm(t, .42, .30) * sm(abs(u - .5), .47, .43); foot = (sm(t, .0, .05) * sm(t, .16, .06) + sm(t, .30, .40) * sm(t, .56, .44)) * (1 - rib)   # eight ribs to the metre, in a shallow V that points the way it runs; worn pale on top, dust at their feet
    c = c * (1 - .35 * foot[..., None]) + np.array((.20, .165, .12), 'f') * .28 * (foot * (.4 + .9 * f))[..., None]; c += np.array((.045, .044, .042), 'f') * (rib * (.35 + .9 * g) * (.4 + .6 * track))[..., None]
    # so that one sees that it runs, and which way: two painted arrows to the metre, and a line along each edge. The paint is worn where goods lie, and it is what the game lets shine a little at night
    q = (v * 2 - 1.05 * abs(u - .5)) % 1; arrow = sm(q, .29, .2925) * sm(q, .5025, .50) * sm(abs(u - .5), .302, .300); line = sm(abs(u - .5), .388, .390) * sm(abs(u - .5), .433, .431)
    chips = sm(clouds(H, W, .75, 1, 12) * .75 + g * .25, .70, .715); paint = np.clip(arrow + line, 0, 1) * np.clip(1.08 - .75 * chips - .18 * sm(g, .6, .85) * arrow - .8 * marks, .10, 1); c = c * (1 - paint[..., None]) + paint[..., None] * (np.array((.62, .34, .03), 'f') * arrow[..., None] + np.array((.60, .57, .48), 'f') * (1 - arrow)[..., None]) * (.86 + .14 * weave)[..., None]
    h = weave * (1 - .55 * worn) * .9 + f * .5 - marks * .9 + rib * 7; k = 2.2 * W / 1024; dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    r = np.clip(.93 - .10 * worn + .12 * dust - .08 * marks - .18 * paint, 0, 1); srgb = lambda a: np.where(a < .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - .055); keep = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1')).save(OUT / f'sheets/BeltRubber_{k}.jpg', quality=93)
    keep(srgb(c), 'Color'); keep(n * .5 + .5, 'Normal'); keep(np.dstack([np.ones_like(r), r, np.zeros_like(r)]), 'ORM'); keep(np.repeat(clouds(512, 512, 1.5, 1, 5)[..., None], 3, -1), 'x'); (OUT / 'sheets/BeltRubber_x.jpg').replace(OUT / 'BeltGrime_Mask.jpg'); m = sheet('BeltRubber', OUT / 'sheets'); m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .15; return m   # dull, else the sky lies on it and it is as grey as the ground

def seg():
    CUT = 10; one = []; add = lambda *o: (one.extend(o), o[0])[1]
    def solo(f, *a, **k): o = f(*a, **k); parts.remove(o); return o
    group = lambda name: (lambda o: (parts.clear(), o)[1])(join(list(parts), name)); parts.clear()
    # the side, once: a channel open outwards, its splices, the nuts of the rollers
    beam([(30.8, .7), (30.8, 2), (26.6, 2), (26.6, -15), (30.8, -15), (30.8, -13.7), (30.3, -13.7), (30.3, -14.5), (27.1, -14.5), (27.1, 1.5), (30.3, 1.5), (30.3, .7)], -60, 60, S('paint'), CUT + 2)   # it and what is on it run on past both ends; cut off after the bake, or every joint would show a bright worn edge
    for s in (-1, 1): box((s * 51.5, 27.35, -6.3), (17, .5, 13.4), S('blue')); [bolt((s * 45.4, 27.6, z), 'y', S('zinc'), .75) for z in (-10.6, -2)]
    for x in (-37.5, -12.5, 12.5, 37.5): lathe((x, 27.1, -3.7), [(1.5, 0), (1.5, .3), (1.1, .3), (1.1, 1.2), (.6, 1.2), (.6, 1.8)], S('zinc'), 'y', 6, .4)
    lathe((0, 27.1, -12), [(1.1, 0), (1.1, 1.)], S('zinc'), 'y', 6, .4)
    # the guide rail: a strip of slippery plastic in a steel holder
    beam([(24.6, 6.8), (25.5, 6.8), (25.5, 7.3), (27, 7.3), (27, 10.1), (25.5, 10.1), (25.5, 10.6), (24.6, 10.6)], -60, 60, S('yellow'), CUT + 2)
    me = parts[-1].data; me.materials.append(S('blue2')); [setattr(p, 'material_index', 1) for p in me.polygons if p.center.y < .2551 and abs(p.normal.x) < .5]
    side = group('side')
    box((-25, 29, 3.1), (4.2, 3.4, 2.2), S('black')); lathe((-25, 29, 2.4), [(.65, 0), (.65, 8.4)], S('steel'), 'z', 6); lathe((-25, 26.9, 8.7), [(.55, 0), (.55, 1.2), (1.25, 1.2), (1.25, 3.3)], S('black'), 'y', 6); lathe((-25, 30.2, 8.7), [(1.6, 0), (1.9, 1.), (1.5, 1.9)], S('black'), 'y', 8)
    hold = group('hold')
    lathe((-37.5, -26.6, -3.7), [(.7, 0), (.7, .5), (2.6, .5), (2.6, 52.7), (.7, 52.7), (.7, 53.2)], S('zinc'), 'y', 9); roll = group('roll')
    lathe((0, -26.6, -12.6), [(2, .8), (2, 52.4)], S('zinc'), 'y', 8); box((-25, 0, -13), (4, 53.2, 3), S('paint')); under = group('under')
    one = [side, hold, roll, under]; unwrap(one, 2048)
    more = [copy(side, mirror), copy(hold, shift(50)), copy(hold, mirror), copy(hold, shift(50) @ mirror)] + [copy(roll, shift(x)) for x in (25, 50, 75)] + [copy(under, Matrix.Identity(4))][:0]
    v, f = [], []; band = beam([(23.6, -.95), (23.6, -.15), (23.2, 0), (-23.2, 0), (-23.6, -.15), (-23.6, -.95)], -50, 50, S('rubber'), CUT, .9); back = beam([(23.4, -10.6), (23.4, -9.9), (-23.4, -9.9), (-23.4, -10.6)], -50, 50, S('rubber'), CUT); parts.clear(); loop = [band, back]
    ghosts = [copy(o, shift(s)) for o in one + more + loop for s in (-120, 120)]   # its neighbours, only for their shade
    skin = bake(one, 'BeltFrame', 2048, OUT / 'sheets'); [bpy.data.objects.remove(g) for g in ghosts]; rub = rubber()
    for o in loop: # V along the way, U across; no caps: the next piece goes on from here
        b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[q for q in b.faces if abs(q.normal.x) > .9], context='FACES'); lay = b.loops.layers.uv.new('UVMap')
        for q in b.faces:
            for k in q.loops: k[lay].uv = (k.vert.co.y / .48 + .5 + (0 if abs(q.normal.y) < .8 else .01), k.vert.co.x + .5)
        b.to_mesh(o.data); b.free(); wear(o, rub)
    for o in [one[0], more[0]]: b = bmesh.new(); b.from_mesh(o.data); [bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-6, plane_co=(s * .5, 0, 0), plane_no=(s, 0, 0), clear_outer=True) for s in (-1, 1)]; b.to_mesh(o.data); b.free()
    [wear(o, skin) for o in one + more]; o = join([side] + [x for x in one + more if x is not side] + loop, 'GX_BeltSeg')
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[q for q in b.faces if abs(q.normal.x) > .9 and abs(abs(q.calc_center_median().x) - .5) < 1e-4], context='FACES'); b.to_mesh(o.data); b.free(); return o

def leg(H, name): # two posts on levelling feet, tied across; from z 0 down to -H
    p = S2; sq = lambda y: [(y - 2.5, 0), (y + 2.5, 0)]; parts.clear()
    for s in (-1, 1):
        lathe((0, s * 26, -H + 5), [(3.54, 0), (3.54, H - 7)], p('paint'), 'z', 4, .4); lathe((0, s * 26, -H + 1), [(1.1, 0), (1.1, 4.5)], p('steel'), 'z', 8); lathe((0, s * 26, -H + 3), [(2, 0), (2, 1.5)], p('zinc'), 'z', 6, .4); lathe((0, s * 26, -H), [(5.4, 0), (5.4, .8), (2, 2.)], p('black'), 'z', 16)
        box((0, s * 26, -1.), (13, 7.6, 1), p('paint')); [bolt((x, s * 27.6, -.7), 'z', p('zinc'), .8) for x in (-4.6, 4.6)]; plate([(-6, -1.5), (6, -1.5), (2.4, -8), (-2.4, -8)], s * 28.6 - .3, s * 28.6 + .3, p('paint'))
    levels = [-H + 12] + ([-H * .5] if H > 60 else []) + ([-H * .25] if H > 150 else [])
    for z in levels: box((0, 0, z), (3, 47, 4), p('paint')); [box((1.9, s * 21.4, z), (.6, 6, 5.4), p('zinc')) for s in (-1, 1)]; [bolt((2.2, s * 21.4, z), 'x', p('zinc'), .75) for s in (-1, 1)]
    for a, b in zip(levels, levels[1:]): h = b - a - 6; box((-1.9, 0, (a + b) / 2), (.6, math.hypot(44, h), 3.2), p('paint'), (math.atan2(h, 44), 0, 0)); 
    o = join(list(parts), 'GX_' + name); parts.clear(); return o
S2 = lambda k: stuff(k)
def drive(): # under the belt: side plates cut open so that one sees the rubber go in and come out, three drums the belt goes round, a geared motor and the guard of its chain
    p = S2; parts.clear()
    for s in (-1, 1): plate([(-23, -14.5), (23, -14.5), (23, -17.2), (17.4, -18), (16.8, -22.6), (11.2, -22.6), (10.6, -18), (7, -18), (3.6, -30.4), (-3.6, -30.4), (-7, -18), (-10.6, -18), (-11.2, -22.6), (-16.8, -22.6), (-17.4, -18), (-23, -17.2)], s * 25.4 - .5, s * 25.4 + .5, p('paint')); [bolt((x, s * 25.8, -17), 'y', p('zinc'), .9, s) for x in (-19, 0, 19)]; lathe((0, s * 25.8, -27), [(4.6, 0), (4.6, 1.2 * s), (3, 2.2 * s), (1.3, 2.2 * s), (1.3, 3 * s)], p('cast'), 'y', 36); [lathe((x, s * 25.8, -20.5), [(2.2, 0), (2.2, 1 * s), (.9, 1 * s), (.9, 1.8 * s)], p('zinc'), 'y', 28) for x in (-14, 14)]
    lathe((0, -25, -27), [(6.2, 0), (7, .8), (7, 49.2), (6.2, 50)], p('steel'), 'y', 40); [lathe((x, -25, -20.5), [(3.2, 0), (3.2, 50)], p('zinc'), 'y', 28) for x in (-14, 14)]
    # the rubber itself: down from the way back over the first small drum, round the big one, up over the other
    def round_(c, R, a0, a1, n): return [(c[0] + R * cos(a0 + (a1 - a0) * i / n), c[1] + R * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    way = [(-24, -10.2)] + round_((-14, -20.5), 3.7, pi * .62, -pi * .10, 10) + round_((0, -27), 7.5, pi * .86, pi * 2.14, 32) + round_((14, -20.5), 3.7, pi * 1.10, pi * .38, 10) + [(24, -10.2)]
    n = len(way); mesh([(x, y, z) for y in (-23.4, 23.4) for x, z in way], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], p('rubber'), .9); o = parts[-1]; t = o.modifiers.new('t', 'SOLIDIFY'); t.thickness, t.offset = .008, 0; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='t')
    mid = lambda i: (Vector((*way[min(i + 1, n - 1)], 0)) - Vector((*way[max(i - 1, 0)], 0))).normalized()
    for s in (-1, 1): # its two white lines, and the edge rubbed grey, so that one sees the rubber go round
        for a, b, k, mat in ((18.6, 19.9, .47, 'strip'), (22.5, 23.6, .47, 'rubedge')):
            for side in (-1, 1): Q = [(x - mid(i).y * k * side, z + mid(i).x * k * side) for i, (x, z) in enumerate(way)]; mesh([(x, s * y, z) for y in (a, b) for x, z in Q], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], p(mat), .9)
        mesh([(x - mid(i).y * k, s * 23.75, z + mid(i).x * k) for k in (-.47, .47) for i, (x, z) in enumerate(way)], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], p('rubedge'), .9)
    box((22, 0, -30.5), (12, 50, 1), p('paint'))                                                                                    # the shelf of the motor
    lathe((23.5, -20, -24.2), [(4.6, 0), (5.9, .6), (5.9, 4), (5.2, 4.2)], p('blue'), 'y', 20); lathe((23.5, -16, -24.2), [(5.2, 0), (5.2, 19), (6, 19), (6, 20.6)], p('blue'), 'y', 20); [box((23.5 + 5.7 * cos(a), -6.8, -24.2 + 5.7 * sin(a)), (1.5, 18, .5), p('blue'), (0, -a, 0)) for a in [i * pi / 8 for i in range(16)]]
    box((23.5, -7, -17.2), (6.5, 8, 4), p('dark')); box((23.5, 10, -24.4), (13, 11, 12), p('blue')); [bolt((23.5 + x, 15.5, -24.4 + z), 'y', p('zinc'), .8) for x in (-4.8, 4.8) for z in (-4.4, 4.4)]; lathe((23.5, 15.5, -24.4), [(3, 0), (3, 2.5), (1.4, 2.5), (1.4, 10)], p('cast'), 'y', 12)
    g = [(-6 + 0, -27 + 6.4)] ; plate([(-5.6, -23), (-2, -20.4), (20, -17.2), (27, -19), (29.5, -24), (27, -29.6), (21, -31.6), (-1, -34.6), (-6, -32), (-7.4, -27)], 29, 32.5, p('yellow')); [bolt((x, 32.5, z), 'y', p('zinc'), .7) for x, z in ((-3.6, -24), (24, -20.6), (24, -28.6), (-3, -31.6))]
    tube(arc((23.5, -10.8, -17.4), (23.5, -17, -16), (17, -21, -16.6)) + [(4, -23.6, -16.6), (-18, -23.6, -16.6)], .55, p('black'), 6)
    o = join(list(parts), 'GX_BeltDrive'); parts.clear(); return o

if __name__ == '__main__':
    a = seg(); a.location.y = 5; legs = [leg(48, 'BeltLegS'), leg(100, 'BeltLeg'), leg(220, 'BeltLegL')]; d = drive(); kit = legs + [d]
    for i, o in enumerate(kit): o.data.transform(shift(120 * i)); o.data.update()   # apart, so that they throw no shade on one another
    unwrap(kit, 2048); m = bake(kit, 'BeltKit', 2048, OUT / 'sheets'); [(o.data.transform(shift(-120 * i)), wear(o, m)) for i, o in enumerate(kit)]; a.location.y = 0
    bpy.context.view_layer.update(); [tell(o) for o in [a] + kit]; send([a] + kit, OUT / 'Belts.glb')
