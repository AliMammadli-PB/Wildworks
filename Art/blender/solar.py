"""The first solar panel (topic Solar of the learning board): copper sheets baked black in the fire, in a copper frame on a post, with a foot of stone and clay. No wood in it.
  blender -b --factory-startup -P Art/blender/solar.py [-- Solar]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_Solar.glb and its icon.
The sheets look along +X and up; X forward, Y left, Z up, centimetres, the ground at Z 0. The wire is tied to the insulator on the back of the post, at (-46, 0, 122): UGenesisSession::Socket in
GenesisBelt.cpp knows that place. The two pictures of copper are made here; the stone is Poly Haven's (CC0)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from housethings import *
from power import turned, bolt, brown, bare
pieces.clear()
TILT, MID, HIGH, WIDE = math.radians(33), Vector((0, 0, 138)), 156, 236     # how far the sheets lean, their middle, how long and how wide they are
UP_, OUT_ = Vector((-cos(TILT), 0, sin(TILT))), Vector((sin(TILT), 0, cos(TILT)))   # along the sheets to their upper edge, and out of them
on = lambda y, l, d=0.: MID + Vector((0, y, 0)) + UP_ * l + OUT_ * d

def cloud(n, m, s, seed): # soft patches that meet at the edges
    a = np.fft.rfft2(np.random.default_rng(seed).standard_normal((n, m))); y, x = np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(m)[None]; a = np.fft.irfft2(a * np.exp(-2 * (pi * s) ** 2 * (x * x + y * y)), (n, m)); return a / a.std()
def made(name, a, data=False): # rows from above, 0 .. 1
    im = bpy.data.images.new(name, a.shape[1], a.shape[0]); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; q = np.ones((*a.shape[:2], 4), 'f'); q[..., :3] = a.clip(0, 1); im.pixels.foreach_set(q[::-1].ravel()); im.update(); im.pack(); return im
mix = lambda a, b, t: a + (b - a) * t.clip(0, 1)[..., None]
def leaf(): # the whole face at once: 6 x 4 sheets, each fired by itself, with the thin lines that gather the current
    def make():
        H, W = 1024, 1536; y, x = np.mgrid[0:H, 0:W].astype('f'); r = np.random.default_rng(7); i, j = (x * 6 / W).astype(int), (y * 4 / H).astype(int); u, v = x * 6 / W - i, y * 4 / H - j
        tone = r.uniform(-1, 1, (4, 6))[j, i]; warm = r.uniform(0, 1, (4, 6))[j, i]; a, b, c = cloud(H, W, 40, 1), cloud(H, W, 9, 2), cloud(H, W, 1.1, 3)
        C = np.array((.105, .058, .066), 'f') * (1 + .16 * tone + .16 * a + .07 * b + .06 * c)[..., None] + np.array((.050, .012, -.012), 'f') * (warm * .8 + .35 * a)[..., None]
        edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * 256 + 5 * b; C = mix(C, np.array((.30, .135, .10), 'f') * (1 + .1 * c)[..., None], np.exp(-(edge.clip(0) / 9) ** 2) * .75)     # the fire took the rim less
        R = .30 + .05 * a + .03 * b + .10 * np.exp(-(edge.clip(0) / 14) ** 2)
        fine = np.abs((v * 15) % 1 - .5) * 256 / 15; line = np.clip(1.4 - fine, 0, 1) * (edge > 9); bus = np.clip(3.4 - np.minimum(np.abs(u - .3), np.abs(u - .7)) * 256, 0, 1)
        C = mix(C, np.array((.74, .42, .29), 'f') * (1 + .08 * c)[..., None], np.maximum(line * .62, bus)); R = R + .08 * np.maximum(line, bus); D = (np.exp(-((cloud(H, W, 26, 5) - 1.9) / .5) ** 2) * .10)[..., None]; C = C + D * np.array((.9, .8, .65), 'f')    # dust
        return surface('SolarLeaf', made('SolarLeaf_c', C), None, made('SolarLeaf_r', np.dstack([R * 0 + 1, R + D[..., 0], R * 0]), True), metal=.35)
    return once('leaf', make)
def worn(): # copper that has been outside: brown, bright where hands were, green where water stood
    def make():
        n = 512; a, b, c = cloud(n, n, 22, 11), cloud(n, n, 6, 12), cloud(n, n, .9, 13); C = np.array((.50, .275, .19), 'f') * (1 + .10 * a + .06 * b + .05 * c)[..., None]
        C = mix(C, np.array((.70, .40, .28), 'f'), (b - 1.1) * .7); g = ((a * .7 + b * .5 - 1.15) * 1.6).clip(0, 1); C = mix(C, np.array((.33, .47, .40), 'f') * (1 + .08 * c)[..., None], g * .8); R = .42 + .06 * a - .05 * b.clip(0, 2) + .30 * g
        return surface('CopperWorn', made('CopperWorn_c', C), None, made('CopperWorn_r', np.dstack([R * 0 + 1, R, R * 0 + 1 - g * .7]), True), metal=.85)
    return once('worn', make)
def slab(at, size, mat, turn=0., tile=60): # a box that lies in the plane of the sheets; at: (y, along, out)
    w, l, d = (s / 2 for s in size); V = [on(at[0] + x * w, at[1] + y * l, at[2] + z * d) for z in (-1, 1) for x, y in ((-1, -1), (-1, 1), (1, 1), (1, -1))]; o = solid_(V, mat, tile); return o
from island import solid, QUADS
def solid_(V, mat, tile): c = sum(V, Vector()) / 8; f = QUADS[0]; n = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]); q = QUADS if n.dot(sum((V[k] for k in f), Vector()) / 4 - c) > 0 else [g[::-1] for g in QUADS]; return solid(V, q, mat, tile)

@piece('Solar')
def f():
    cu = worn(); w, l = WIDE / 6, HIGH / 4
    slab((0, 0, -1.2), (WIDE - 2, HIGH - 2, 1.2), cu)                          # the tray under the sheets
    for i in range(6):
        for j in range(4): # every sheet by itself, not quite flat to its neighbour
            y, a = (i - 2.5) * w, (j - 1.5) * l; k = rnd(-.10, .10), rnd(-.10, .10); V = [on(-(y + sx * (w / 2 - .7)), a + sy * (l / 2 - .7), .55 + k[0] * sx + k[1] * sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            q = [((i + .5 + sx * .485) / 6, (j + .5 + sy * .485) / 4) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; n = (V[1] - V[0]).cross(V[2] - V[0]); o = (0, 1, 2, 3) if n.dot(OUT_) > 0 else (3, 2, 1, 0); parts.append(mesh('leaf', V, [o], leaf(), [q[m] for m in o], False))
    for s in (-1, 1): soften(slab((s * (WIDE / 2 + 1.2), 0, 0), (4.2, HIGH + 6.6, 6.2), cu), .6); soften(slab((0, s * (HIGH / 2 + 1.2), .1), (WIDE + 6.4, 4.2, 6.2), cu), .6)     # the frame round them
    for s in (-1, 1):
        for a in (-1, 1): [bolt(on(s * (WIDE / 2 + 1.2) + e[0], a * (HIGH / 2 + 1.2) + e[1], 3.0), OUT_, .9) for e in ((0, 0), (-s * 7, 0), (0, -a * 7))]
    for a in (-42, 42): soften(slab((0, a, -4.4), (WIDE - 8, 6, 5), cu), .5)     # two rails across the back, and a beam that carries them
    for y in (-46, 46): soften(slab((y, 0, -8.6), (6, 118, 5), cu), .5)
    # the post stands behind the middle; two stays reach forward to the lower rail
    top = on(0, 34, -13.5); px = top.x; pipe([(px, 0, 16), (px, 0, top.z)], 4.4, cu, 16, (.4, 60)); turned((px, 0, 17), [(9.5, 0), (9.5, 1.6), (6.4, 2.2), (5.6, 7), (4.5, 7.4)], cu, n=20); [bolt((px + 7.7 * cos(q), 7.7 * sin(q), 18.4), (0, 0, 1), 1.) for q in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)]
    pipe([on(-58, 34, -13), on(58, 34, -13)], 3.6, cu, 14, (.35, 60)); turned((px, 0, top.z - 5), [(5.6, 0), (6, .5), (6, 9.5), (5.6, 10)], cu, n=18)
    for s in (-1, 1): a, b = Vector((px + 3, s * 3, 62)), on(s * 46, -40, -11); pipe([a, b], 2.1, cu, 10, (.2, 60)); turned(b - (b - a).normalized() * 2, [(3.2, 0), (3.2, 3)], cu, (b - a).normalized(), n=12)
    turned((px, 0, 58), [(5.4, 0), (5.8, .4), (5.8, 7.6), (5.4, 8)], cu, n=18)
    # the insulator for the wire, and the lead that comes down to it from the sheets
    tip = Vector((-46, 0, 122)); arm = px - 4.2; turned((arm + .6, 0, 122), [(3.2, 0), (3.2, 1.4), (1.5, 1.6), (1.5, 3.4)], bare(), (-1, 0, 0), 12); far = arm - 2.6
    turned((far, 0, 122), [(r, h) for r, h in ((2.4, 0), (4.6, .4), (4.8, 1.3), (2.9, 2.2), (2.8, 3.0), (4.2, 3.4), (4.3, 4.2), (2.5, 5.2), (1.4, 5.8))], brown(), (-1, 0, 0), 18); turned((far - 5.6, 0, 122), [(1.3, 0), (1.3, max(.8, far - 5.6 - tip.x)), (.7, max(1.2, far - 5.2 - tip.x))], cu, (-1, 0, 0), 10)
    rub = tint('Lead', (.035, .030, .028), .8); a, b = on(24, 40, -7), tip + Vector((.8, .6, 0)); pipe([a, a + Vector((-3, -3, -8)), a.lerp(b, .55) + Vector((-6, 2, -7)), b + Vector((-1.5, 3, 4)), b], .75, rub, 7, (.1, 30))
    # the foot: a bed of dressed stone, fired clay round the post, a few stones thrown against it
    st = once('footstone', lambda: ph('castle_wall_slates', (.86, .80, .72), .2)); cy = tint('Clay', (.27, .125, .070), .92)
    for x, y, a, b, h in ((px - 17, -17, 33, 34, 13), (px + 17, -18, 33, 32, 12.4), (px - 17, 17.5, 32, 34, 12.2), (px + 17, 17, 34, 33, 13.4)): soften(box((x, y, h / 2 - 5), (a, b, h + 10), st, (0, 0, rnd(-.04, .04)), 110), 2.2)
    for x, y in ((-1, 0), (1, 0), (0, -1), (0, 1)): soften(box((px + x * 11.5, y * 11.5, 15.4), (11 if x else 22, 22 if x else 11, 6.4), cy, (0, 0, rnd(-.03, .03))), 1.1)
    turned((px, 0, 12.8), [(13, 0), (12.4, 3), (8.6, 4.6)], tint('Mortar', (.30, .24, .18), .95), n=20)
    for x, y, r in ((px + 41, -14, 9), (px + 38, 20, 6), (px - 40, 11, 8), (px - 14, -41, 7), (px + 12, 40, 7.5)):
        V, n, m = [], 12, 8
        for q in range(m + 1):
            for i in range(n): d = Vector((sin(pi * q / m) * cos(2 * pi * i / n), sin(pi * q / m) * sin(2 * pi * i / n), cos(pi * q / m))); g = r * (1 + .5 * noise.noise(d * 1.3 + Vector((x, y, 0))) + .14 * noise.noise(d * 4 + Vector((0, y, x)))); V.append(Vector((x + d.x * g * 1.2, y + d.y * g, r * .25 + d.z * g * .72)))
        F = [(q * n + i, (q + 1) * n + i, (q + 1) * n + (i + 1) % n, q * n + (i + 1) % n) for q in range(m) for i in range(n)]; parts.append(mesh('stone', V, F, st, [((V[k].x + V[k].z * .3) / 110, (V[k].y + V[k].z) / 110) for g in F for k in g]))
    split_(); join_tints()

if __name__ == '__main__':
    run(()); import json; p = OUT / 'models.json'; d = json.loads(p.read_text(encoding='utf-8'))
    for o in finished: d[o.name[3:]] = {'place': 'built by the player', 'bump': 'mesh', 'axe': False, 'note': 'the wire is tied at (-46, 0, 122)', 'triangles': sum(len(f.vertices) - 2 for f in o.data.polygons)}
    dump = lambda v: json.dumps(v, ensure_ascii=False); p.write_text('{\n' + ',\n'.join(f' {dump(k)}: {dump(v)}' for k, v in d.items()) + '\n}\n', encoding='utf-8')
