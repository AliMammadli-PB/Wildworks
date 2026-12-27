"""What covers the open ground: patches two metres across that lie edge to edge and into each other - meadow grass, heath, sedge of the fen, low growth of the wood.
  blender -b -P Art/blender/cover.py [-- names]      writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Our own shapes and colours, all on one picture (material GroundCover). Two sided blades, no mask; their normals look up, so that a field is lit as one: import them. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from things import *
from island import n2
pieces.clear()
R = 118. # a patch is thick to 85 cm from its middle and thins out to here
N = np

# ---- one picture: a column for each kind of blade, its foot below
TONES = dict( # foot, middle, tip (0..255)
    grass1=((44, 52, 20), (74, 96, 32), (112, 128, 52)), grass2=((40, 46, 18), (62, 84, 28), (92, 112, 42)), grass3=((58, 60, 26), (98, 110, 44), (140, 142, 72)), straw=((92, 78, 46), (146, 126, 78), (182, 162, 108)),
    heath1=((104, 80, 54), (84, 92, 42), (122, 126, 66)), heath2=((106, 80, 54), (92, 84, 46), (124, 104, 66)), bloom=((110, 84, 60), (128, 80, 98), (172, 112, 138)), faded=((108, 84, 58), (124, 88, 64), (164, 126, 100)),
    sedge1=((92, 84, 48), (112, 112, 52), (142, 128, 66)), sedge2=((74, 74, 38), (92, 102, 44), (128, 122, 58)), rust=((94, 66, 38), (142, 98, 54), (168, 128, 78)), white=((196, 192, 176), (226, 222, 206), (238, 234, 220)),
    leaf1=((34, 48, 22), (52, 74, 32), (70, 94, 42)), leaf2=((44, 54, 26), (66, 82, 38), (94, 108, 54)), yellow=((190, 148, 22), (214, 172, 30), (226, 190, 52)), stem=((70, 52, 34), (88, 66, 42), (96, 76, 50)))
COL = {k: i for i, k in enumerate(TONES)}
# How much of its colour each keeps, in light. The blades used to be lit from below on their backs (Tools/found_import.py, cover), and the tones above were chosen by eye in that half light: rightly lit, meadow and sedge
# were twice as bright as they had been in the game. The game takes this picture from the first patch, so it holds for all
KEEP = dict.fromkeys(TONES, .47) | dict.fromkeys(('sedge1', 'sedge2', 'rust'), .43) | dict.fromkeys(('leaf1', 'leaf2', 'stem'), .8) | dict.fromkeys(('heath1', 'heath2', 'bloom', 'faded'), .66)
WOODY = ('heath1', 'heath2', 'bloom', 'faded')   # heather is a shrub: down in it one sees brown wood, not a black hole
def cover():
    def make():
        n, w = 1024, 64; t = N.linspace(1, 0, n)[:, None]; im = N.zeros((n, n, 3), 'f'); r = N.random.default_rng(3)
        for i, (a, b, c) in enumerate(TONES.values()):
            a, b, c = (N.array(q, 'f') / 255 for q in (a, b, c)); k = N.where(t < .5, a + (b - a) * t * 2, b + (c - b) * (t * 2 - 1)); vein = N.convolve(r.random(w), N.ones(5) / 5, 'same')[None, :, None]; im[:, i * w:(i + 1) * w] = k[:, None] * (.72 + .56 * vein)
        for i, k in enumerate(TONES): low = .95 if k in WOODY else .2; im[-72:, i * w:(i + 1) * w] *= N.concatenate([N.linspace(1, low, 32), N.full(40, low)])[:, None, None]   # the lowest rows: the dark inside of a bush, broad enough to stay dark in the small mips
        im *= N.repeat([KEEP[k] ** (1 / 2.2) for k in TONES], w)[None, :, None]
        im *= (.86 + .28 * cloud(n, .9, seed=6))[..., None]; m = surface('GroundCover', picture(save(im, 'cover_c.jpg')), None, None, k=.86); m.use_backface_culling = False; return m
    return once('cover', make)

class Field: # gathers triangles, then becomes one body
    def __init__(f, seed): f.r = N.random.default_rng(seed); f.V, f.T, f.U, f.M, f.k = [], [], [], [], 0
    def add(f, V, T, U, up): f.V.append(V); f.T.append(T + f.k); f.U.append(U); f.M.append(up); f.k += len(V)
    def spots(f, n, clump=0., size=16., r=R): # even, or drawn together into clumps
        a, q = f.r.uniform(0, 2 * pi, n), N.sqrt(f.r.random(n)); q = N.where(q > .72, .72 + (q - .72) * f.r.uniform(.6, 1.45, n), q) * r; P = N.stack([q * N.cos(a), q * N.sin(a)], 1)
        if clump: c = f.spots(max(4, int(n * .045)), r=r * .93); near = c[((P[:, None] - c[None]) ** 2).sum(2).argmin(1)]; P = P + (near - P) * (clump * f.r.random((n, 1)) ** .7) + f.r.normal(0, size * .12, (n, 2))
        return P
    def blades(f, P, long, wide, bend, tones, seg=2, way=None, lean=(.02, .35), foot=-1.5, z=0.): # z, lean: one for all or one for each
        n = len(P); r = f.r; long = long * r.uniform(.6, 1.2, n); a = r.uniform(0, 2 * pi, n) if way is None else way; W = N.stack([N.cos(a), N.sin(a), a * 0], 1); s = r.uniform(-.9, .9, n); S = N.stack([-N.sin(a + s), N.cos(a + s), a * 0], 1); p = N.concatenate([P, N.full((n, 1), foot) + N.reshape(z, (-1, 1))], 1); g = r.uniform(*lean, n) if isinstance(lean, tuple) else lean + r.normal(0, .16, n); b = bend * r.uniform(.3, 1.4, n); w = wide * r.uniform(.7, 1.2, n)
        rows = []
        for i in range(seg + 1):
            t = i / seg; k = (w * (.55 + .45 * min(1, t * 4)) * (1 - t ** 2) * .5)[:, None]; rows += [p - S * k, p + S * k] if i < seg else [p]; g = g + b / seg * (.35 + 1.3 * t); p = p + (W * N.sin(g)[:, None] + N.array((0, 0, 1.)) * N.cos(g)[:, None]) * (long / seg)[:, None]
        m = 2 * seg + 1; V = N.stack(rows, 1).reshape(-1, 3); T = [q for i in range(seg - 1) for q in ((2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2))] + [(2 * seg - 2, 2 * seg - 1, 2 * seg)]; T = (N.array(T)[None] + N.arange(n)[:, None, None] * m).reshape(-1, 3)
        T = T[:, ::-1]   # a blade that leans out shows its upper side: that is its front. The other way round it was seen from behind, its normal turned over, and the whole skirt of a bush was black
        c = N.array([COL[k] for k in tones])[r.integers(0, len(tones), n)]; u0 = (c + r.uniform(.1, .75, n)) / 16; U = N.stack([N.stack([u0 + (.008 if j % 2 else 0), u0 * 0 + min(.985, .015 + (j // 2) / seg)], 1) for j in range(m)], 1).reshape(-1, 2)
        f.add(V, T, U, N.repeat(W * .28 + N.array((0, 0, 1.)), m, 0)); return p, g, a, long
    def leaves(f, C, D, long, wide, tones, v=(.2, .9), fold=.25): # small pointed leaves: C where each is fixed, D the way it points; two triangles
        n = len(C); r = f.r; D = D / (N.linalg.norm(D, axis=1, keepdims=True) + 1e-6); S = N.cross(D, N.array((0, 0, 1.)) + r.normal(0, .5, (n, 3))); S /= N.linalg.norm(S, axis=1, keepdims=True) + 1e-6; up = N.cross(S, D); long = (long * r.uniform(.65, 1.25, n))[:, None]; w = (wide * r.uniform(.7, 1.2, n))[:, None]
        V = N.stack([C, C + D * long * .5 + S * w / 2 + up * w * fold, C + D * long, C + D * long * .5 - S * w / 2 + up * w * fold], 1).reshape(-1, 3); T = (N.array(((0, 1, 2), (0, 2, 3)))[None] + N.arange(n)[:, None, None] * 4).reshape(-1, 3)
        c = N.array([COL[k] for k in tones])[r.integers(0, len(tones), n)]; u0 = (c + r.uniform(.12, .7, n)) / 16; v0 = v if isinstance(v, N.ndarray) else r.uniform(*v, n); U = N.stack([N.stack([u0 + e, N.clip(v0 + d, .02, .98)], 1) for e, d in ((.004, -.06), (0, 0), (.004, .06), (.008, 0))], 1).reshape(-1, 2); f.add(V, T, U, N.repeat(N.array((0, 0, 1.)) + D * .35, 4, 0))
    def cushions(f, C, rad, high, tone, each, tones, long, wide, leafy=False): # low rounded bushes: stiff shoots (one triangle each), or leaves (two) over matted old ones
        r = f.r; P, Z, A, G, K = [], [], [], [], []
        for c in C:
            q = rad * r.uniform(.55, 1.4); h = high * r.uniform(.65, 1.25) * (q / rad) ** .5; o = r.uniform(0, 99); lob = lambda a, t: q * (1 + .55 * n2(cos(a) * 1.6 + o, sin(a) * 1.6, t))
            if leafy: # it was one smooth dome: from above every bush was a dark plate with some leaves on it
                k = int(each * .3 * (q / rad) ** 2); a = r.uniform(0, 2 * pi, k); t = N.sqrt(r.random(k)) * .95; w = N.array([lob(x, 0) for x in a]) * t; b = r.uniform(0, 2 * pi, k)
                f.leaves(N.stack([c[0] + w * N.cos(a) - 3.2 * N.cos(b), c[1] + w * N.sin(a) - 3.2 * N.sin(b), h * (.08 + .5 * (1 - t ** 2) * r.random(k))], 1), N.stack([N.cos(b), N.sin(b), r.normal(.1, .3, k)], 1), 8.6 * (1.15 - .5 * t), 5.2 * (1.15 - .5 * t), (tone, tones[0]), (.08, .38))
            k = int(each * (1 if leafy else 1.7) * (q / rad) ** 2); a = r.uniform(0, 2 * pi, k); t = N.sqrt(r.random(k)); w = N.array([lob(x, 0) for x in a]); P.append(N.stack([c[0] + w * t * N.cos(a), c[1] + w * t * N.sin(a)], 1)); Z.append(h * (1 - t ** 2.6)); A.append(a + r.normal(0, .5, k)); G.append(t * .8); K.append(w * t)
        P, Z, A, G, K = (N.concatenate(q) for q in (P, Z, A, G, K)); n = len(P)
        if leafy: D = N.stack([N.cos(A), N.sin(A), A * 0 + .55], 1) + r.normal(0, .45, (n, 3)); d = r.random(n); f.leaves(N.concatenate([P, (Z - d * long * 1.6)[:, None]], 1), D, long, wide, tones, N.clip(.95 - d * .75, .05, .95))
        else: # heather has no body: its shoots come out of the ground close together and spread up to the dome (a body showed as a flat brown plate between them)
            B = A + r.normal(0, .3, n); far = K * .55; f.blades(P - N.stack([N.cos(B), N.sin(B)], 1) * far[:, None], N.hypot(far, Z + 2) * 1.12, wide, .25, tones, 1, B, N.arctan2(far, Z + 2), -2.)
    def sprigs(f, P, high, tones, n_leaf=9, long=2.4, wide=.75, spread=.55, bare=.25): # upright shoots set round with small leaves
        n = len(P); r = f.r; a = r.uniform(0, 2 * pi, n); g = N.abs(r.normal(0, spread, n)); h = high * r.uniform(.55, 1.15, n); d = N.stack([N.cos(a) * N.sin(g), N.sin(a) * N.sin(g), N.cos(g)], 1); F = N.concatenate([P, N.full((n, 1), -1.)], 1); up = N.array((0, 0, 1.))
        s = N.stack([-N.sin(a), N.cos(a), a * 0], 1) * .16; U0 = (COL['stem'] + .4) / 16; V = N.stack([F - s, F + s, F + d * h[:, None] * .95], 1).reshape(-1, 3); f.add(V, N.arange(3 * n).reshape(-1, 3), N.tile(N.array(((U0, .1), (U0 + .01, .1), (U0, .9))), (n, 1)), N.tile(up, (3 * n, 1)))
        t = N.tile(N.linspace(bare, 1, n_leaf), n) + r.normal(0, .02, n * n_leaf); i = N.repeat(N.arange(n), n_leaf); b = r.uniform(0, 2 * pi, len(i)); C = F[i] + d[i] * (h[i] * t)[:, None] + up * (2. * t * t)[:, None]; D = N.stack([N.cos(b), N.sin(b), b * 0], 1) * (1.05 - .55 * t)[:, None] + d[i] * .8
        f.leaves(C, D, long * (1.15 - .45 * t), wide, tones, N.clip(t, .05, .95))
    def done(f):
        V, T, U, M = (N.concatenate(q) for q in (f.V, f.T, f.U, f.M)); me = bpy.data.meshes.new('cover'); me.from_pydata((V / 100).tolist(), [], T.tolist()); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', U[T.ravel()].astype('f').ravel()); me.materials.append(cover()); me.polygons.foreach_set('use_smooth', [True] * len(T)); M = M / N.linalg.norm(M, axis=1, keepdims=True); me.normals_split_custom_set_from_vertices(M.tolist()); o = bpy.data.objects.new('cover', me); sc.collection.objects.link(o); parts.append(o)

def meadow(seed, low, tall, dry, flowers=0, clover=0):
    f = Field(seed); f.blades(f.spots(low, .45, 22), 19, 1.6, 1.0, ('grass1', 'grass1', 'grass2', 'grass3'), 2); f.blades(f.spots(tall, .8, 12), 36, 1.15, 1.15, ('grass1', 'grass3', 'grass2'), 3); f.blades(f.spots(dry, .7, 16), 30, .85, 1.5, ('straw', 'straw', 'grass3'), 3, lean=(.1, .7))
    if tall: # stalks in seed over the rest
        p, g, a, _ = f.blades(f.spots(tall // 7, .3), 58, .32, .5, ('straw', 'grass3'), 3); i = N.repeat(N.arange(len(p)), 6); k = f.r.random(len(i)); d = N.stack([N.cos(a) * N.sin(g), N.sin(a) * N.sin(g), N.cos(g)], 1); f.leaves(p[i] - d[i] * (k * 9)[:, None], d[i] + f.r.normal(0, .35, (len(i), 3)), 2.1, .55, ('straw',), (.5, .95))
    if clover: # low round leaves in threes
        c = N.repeat(f.spots(clover, .8, 22), 3, 0); a = N.tile(N.arange(3) * 2 * pi / 3, clover) + N.repeat(f.r.uniform(0, 6, clover), 3); z = N.repeat(f.r.uniform(4, 11, clover), 3); f.leaves(N.concatenate([c, z[:, None]], 1), N.stack([N.cos(a), N.sin(a), a * 0 + .15], 1), 2.6, 2.3, ('leaf1', 'grass2'), (.4, .9), .1)
    if flowers:
        for col, n in (('white', flowers), ('yellow', flowers // 2)):
            p, _, _, _ = f.blades(f.spots(n, .75, 14), 24 if col == 'white' else 20, .3, .35, ('grass2',), 2); i = N.repeat(N.arange(n), 6); a = N.tile(N.arange(6) * pi / 3, n) + f.r.normal(0, .1, 6 * n); f.leaves(p[i], N.stack([N.cos(a), N.sin(a), a * 0 + .25], 1), 1.5 if col == 'white' else 1.2, .8, (col,), (.4, .9), .1)
    f.done()
def heath(seed, n, rad, high, each, bloom, grass, berry=0):
    f = Field(seed); C = f.spots(n, r=R * .84); f.cushions(C, rad, high, 'heath2', each, ('heath1', 'heath1', 'heath2', 'leaf2') + bloom, 10, 1.9)   # two greens: old shoots and this year's
    f.blades(f.spots(46, .85, 20), high * 1.15, .55, .7, ('stem', 'faded'), 2, lean=(.1, .8))   # twigs that died and stayed
    f.blades(f.spots(grass // 2, .6), 21, .7, .7, ('straw', 'rust', 'grass3'), 3, lean=(.05, .4))   # few, and upright: twice as many, bent over by a right angle, lay about on the ground
    if berry: f.sprigs(f.spots(berry, .8, 18), 9, ('leaf1', 'leaf2'), 7, 2.4, 1.5, .5, .3)
    f.done()
def sedge(seed, n, high, clump, moss):
    f = Field(seed); f.blades(f.spots(n, clump, 11), high, 1.35, 1.5, ('sedge1', 'sedge2', 'sedge1', 'rust'), 4, lean=(.03, .5)); f.blades(f.spots(n // 3, .4), high * .5, 1.2, 1.9, ('rust', 'straw'), 3, lean=(.3, 1.1)); f.sprigs(f.spots(moss, .8, 24), 5, ('leaf2', 'sedge2'), 6, 1.6, .7, .5, .1)
    p, g, a, _ = f.blades(f.spots(9, .5), high * 1.05, .3, .3, ('sedge2',), 3); i = N.repeat(N.arange(9), 9); f.leaves(p[i], f.r.normal(0, 1, (len(i), 3)) + N.array((0, 0, .4)), 1.7, 1.5, ('white',), (.3, .9)); f.done() # cotton grass
def wood(seed, n, each, grass, shoots): # bilberry, wood grass, seedlings: the floor between the trees
    f = Field(seed); f.cushions(f.spots(n, r=R * .85), 21, 17, 'leaf1', each, ('leaf1', 'leaf1', 'leaf2'), 4.3, 2.9, True); f.blades(f.spots(grass, .75, 14), 27, .95, 1.5, ('grass2', 'grass1', 'straw'), 3, lean=(.05, .6)); f.sprigs(f.spots(shoots, .3), 30, ('leaf1',), 20, 4., .6, .15, .1); f.done()
pieces['MeadowPatch1'] = lambda: meadow(1, 1260, 150, 130, clover=40); pieces['MeadowPatch2'] = lambda: meadow(2, 1060, 230, 190); pieces['MeadowPatch3'] = lambda: meadow(3, 1180, 90, 80, 26, 100)
pieces['HeathPatch1'] = lambda: heath(4, 12, 27, 18, 320, ('bloom', 'faded'), 170, 30); pieces['HeathPatch2'] = lambda: heath(5, 10, 24, 14, 270, ('faded',), 260, 50); pieces['HeathPatch3'] = lambda: heath(6, 15, 27, 22, 300, ('bloom', 'bloom', 'heath2'), 90)
pieces['SedgePatch1'] = lambda: sedge(7, 520, 48, .85, 70); pieces['SedgePatch2'] = lambda: sedge(8, 440, 36, .7, 110)
pieces['WoodPatch1'] = lambda: wood(9, 11, 198, 150, 3); pieces['WoodPatch2'] = lambda: wood(10, 7, 215, 480, 3)

if __name__ == '__main__': run(('Meadow', 'Heath', 'Sedge', 'WoodP'))
