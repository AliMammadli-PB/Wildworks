"""Food over the fire and in the hand: meat and trout on a stick, raw, half done, roasted and burnt; the same bitten into; a strip of dried meat; a piece of raw meat.
  blender -b -P Art/blender/meal.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does. None of them needs an icon: only food.py's lie in the pack.
Every stick stands on its butt at the origin, Z up, 62 cm long: the game plants it at the fire (GenesisCamp.cpp, Spits) or puts it into the hand (GenesisPose.cpp). Same shapes and surfaces as food.py, all ours."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from food import *
import food
trout = food.trout   # the fish on its stick, before its bake
pieces.clear()
UP = Matrix.Rotation(-pi / 2, 4, 'Y')   # what was built along X stands up

def bitten(o, bites): # teeth: every bite is a row of small hollows; bites: (middle, inwards, radius), cm. Tells which points lie in one
    P = [v.co * 100 for v in o.data.vertices]; seen = [0.] * len(P)
    for c, n, r in bites:
        c, n = Vector(c), Vector(n).normalized(); side = n.cross(Vector((1, 0, 0)) if abs(n.x) < .8 else Vector((0, 1, 0))).normalized(); other = n.cross(side); teeth = [(c + side * r * .82 * sin(a) + n * r * .55 * cos(a) + other * r * .5 * h, r * .52) for h in (-1, 0, 1) for a in (-1.2, -.6, 0, .6, 1.2)] + [(c, r * .95), (c - n * r * .7, r * 1.1)]
        for _ in range(3):
            for i, p in enumerate(P):
                for q, k in teeth:
                    d = p - q
                    if d.length < k: # pushed inwards until it lies on the far side of the tooth
                        b = d.dot(n); p = p + n * (-b + math.sqrt(max(0, b * b + k * k - d.length_squared))); seen[i] = 1.
                P[i] = p
    for i, p in enumerate(P):
        if seen[i]: p += Vector((N3(p * 1.6), N3(p * 1.6 + Vector((7, 0, 0))), N3(p * 1.6 + Vector((0, 7, 0))))) * .16
    o.data.vertices.foreach_set('co', [c * .01 for p in P for c in p]); o.data.update(); return seen

def burnt_(g): # the crust of food.py; dark and dry inside where it was bitten
    c, r, _, h = cinder(g); k = g.ramp(g.attr('own')[1], .35, .7); line = g.fog(.22, 5, .62, .3, stretch=(1, 1, 6)); return g.mix(k, c, g.mix(g.ramp(line, .32, .68), (.050, .021, .012), (.165, .078, .043))), g.mix(k, r, .74), 0., g.mix(k, h, g.mul(line, .16))
def seared(done): # 0 raw, 1 roasted, 2 burnt; in between the outside has turned grey and brown and the seams are still red
    def make(g):
        if done > 1: return burnt_(g)
        c0, r0, _, h0 = raw(g); c1, r1, _, h1 = crisp(g); seam, knife, seed = g.attr('flesh'); own_ = g.attr('own'); a, b = g.fog(1.9, 6, .62, off=31.), g.fog(.5, 6, .66, off=8.)
        if done >= 1: c, r, h = c1, r1, h1
        elif done <= 0: return c0, r0, 0., h0
        else:
            grey = g.mix(a, (.088, .036, .021), (.185, .088, .052)); grey = g.mix(g.mul(g.ramp(b, .5, .72), .5), grey, (.10, .036, .017)); t = g.ramp(g.add(g.mul(own_[0], .7), g.add(g.mul(g.sub(a, .5), .9), g.ramp(seam, 0, .7, -.18, .1))), -.20, .06); c = g.mix(t, c0, grey); c = g.mix(g.ramp(g.add(own_[0], g.mul(g.sub(b, .5), .6)), .30, .52), c, c1); r = g.mix(t, r0, .36); h = g.add(g.mul(h0, .5), g.mul(h1, .5))
        eaten = own_[1]; line = g.fog(.22, 5, .62, .3, stretch=(1, 1, 6)); inside = g.mix(g.ramp(line, .32, .68), (.120, .046, .030), (.34, .165, .115)); inside = g.mix(g.mul(g.ramp(b, .54, .72), .5), inside, (.33, .085, .062)); k = g.ramp(eaten, .35, .7); return g.mix(k, c, inside), g.mix(k, r, .50), 0., g.mix(k, h, g.mul(line, .16))
    return make
def peeled(g): # a hazel stick without its bark: burnt at the tip, dark with juice where the meat sat
    x, y, z = g.xyz; a, f = g.fog(1.2, 6, .6, stretch=(1, 1, 9)), g.fog(.35, 5, stretch=(1, 1, 12)); c = g.mix(a, (.20, .125, .060), (.38, .265, .15)); wet = g.mul(g.ramp(g.add(z, g.mul(g.fog(2, 5), 5.)), 37., 42.), .72); c = g.mix(wet, c, (.075, .030, .013)); c = g.mix(g.ramp(g.add(z, g.mul(g.fog(3, 5), 6.)), 59., 64.), c, (.020, .012, .008)); return c, g.mix(wet, .78, .42), 0., g.mul(f, .04)
def stick(): pipe(path((0, .3, -.3), (0, -.2, 16), (0, .25, 34), (0, -.1, 50), (0, 0, 62), n=5), lambda t: .56 - .13 * t if t < .94 else .43 * (1 - (t - .94) / .068), stuff('peeled', peeled, .05), 10)

SAG = 2.42   # raw meat hangs: which way is down for what leans over the fire (GenesisMeal.cpp, Spits), as an angle from the stick
def skewer(done, bites=0):
    """Every stage has its own outline, so that it can be told from far off and in the dark. Raw: thick slabs, one against the other, hanging down from the stick.
    Half done: drawn together, hanging less. Done: four chunks with bare stick between them. Burnt: small crooked lumps far from each other.
    bites: 0 whole; 1 the top piece gone and the next bitten; 2 one bitten piece left"""
    random.seed(41); m = stuff(f'seared{done}', seared(done), 0); fat, wide, sag = {0: (1.12, 1.3, 1.), .5: (1.06, .45, .45), 1: (.95, 0, 0), 2: (.60, -1.35, 0)}[done]; x = 36.6
    for n, L in enumerate((4.8, 3.7, 4.9, 3.5)):
        middle = x + L / 2; x += L + 1.0; h, w = rnd(2.6, 3.5) * fat, rnd(2.7, 3.6) * fat; e = lambda: rnd(-.45, .45); own_ = [rnd(-.5, .5), rnd(.7, 1.2), rnd(-.7, .7), rnd(0, 3), rnd(0, 3), e() * .5]; L += wide
        cuts = [((L / 2, 0, 0), (1, e(), e())), ((-L / 2, 0, 0), (-1, e(), e())), ((0, h * rnd(.45, .72), 0), (e(), 1, e())), ((0, 0, -w * rnd(.5, .75)), (e(), e(), -1)), ((0, 0, w * rnd(.55, .85)), (e(), e(), 1))]; turn, lean, off = rnd(0, 6.28), e() * (.4 if done < 2 else 1.1), (rnd(-.4, .4), rnd(-.4, .4)); long = rnd(.8, 1.2)
        if n < (4, 3, 1)[bites]:
            muscles = [((0, 0, 0), (L * .66, h, w), (own_[3], 0, 0)), (tuple(c * min(1, fat) for c in own_[:3]), (L * .56, h * .66, w * .66), (own_[4], 0, own_[5]))]
            if sag: # the slab folds over the stick, its lower end hangs free
                turn, off = e() * .8, (0, 0); d = 2.9 * sag * long; cuts = [cuts[0], cuts[3], cuts[4]]; muscles += [((d * cos(SAG), d * sin(SAG), own_[2]), (2.2 + 2.3 * sag * long, 1.75, w * .72), (0, 0, SAG + own_[5]))]
            k = len(parts); o = flesh_body(muscles, m, 1000, cuts, cell=.10, wrinkle=2.3 if done > 1 else 1.9 if done else 1.3, soften_=3, seed=n * 1.9 + 3); eaten = [0.] * len(o.data.vertices)
            if bites and n == (3, 2, 0)[bites]: turn, off = 0, (0, 0); s = 1. if done < 2 else .68; eaten = bitten(o, [((1.5 * s, 1.9 * s, .5), (-.35, -1, -.1), 1.45 * s), ((.6 * s, 1.7 * s, -1.3 * s), (-.1, -1, .3), 1.25 * s)] + [((1.7, .9, 1.9), (-.4, -.5, -1), 1.3)] * (bites > 1))
            P = [v.co * 100 for v in o.data.vertices]; far = max(p.length for p in P); tag(o, 'own', [(p.length / far - .55 + .12 * min(1, done) + .30 * max(0, p.normalized().z), q, 0) for p, q in zip(P, eaten)]); moved(k, UP @ T(middle, *off) @ Matrix.Rotation(turn, 4, 'X') @ Matrix.Rotation(lean, 4, 'Z'))
    stick()
for n_, a_ in dict(SkewerRaw=(0,), SkewerHalf=(.5,), SkewerDone=(1,), SkewerBite1=(1, 1), SkewerBite2=(1, 2), SkewerBurnt=(2,), SkewerBurntBite=(2, 1)).items(): good(n_, size=1024)(lambda a_=a_: skewer(*a_))

def wetskin(g): # the trout before the fire: silver flank, olive back, dark spots; red flesh where it was scored
    cut, kind, _ = g.attr('trout'); x, y, z = g.xyz; a, b = g.fog(2.8, 7, .64), g.fog(.6, 6, .66, off=6.); scale_ = g.cells(.24, stretch=(1.25, 1, 1)); back = g.ramp(g.sub(y, g.mul(g.mul(x, x), .0105)), -1.0, 2.3)
    c = g.mix(back, g.mix(a, (.25, .24, .205), (.42, .405, .36)), g.mix(a, (.050, .060, .030), (.115, .125, .062))); pink = g.mul(g.ramp(back, .10, .30), g.ramp(back, .62, .38)); c = g.mix(g.mul(pink, .42), c, (.42, .155, .13)); spots = g.mul(g.ramp(g.cells(1.0, warp=.3), .25, .17), g.ramp(back, .22, .55), .85); c = g.mix(spots, c, (.020, .020, .016)); c = g.mix(g.mul(g.ramp(scale_, .28, .55), .20), c, (.085, .088, .072)); flake = g.fog(.34, 4, .6, .5, 5., (.5, 3, 1)); c = g.mix(g.ramp(cut, .30, .70), c, g.mix(flake, (.36, .115, .075), (.58, .285, .205)))
    fin, eye, wood = g.ramp(kind, .5, .9), g.ramp(kind, 1.5, 1.9), g.ramp(kind, 2.5, 2.9); c = g.mix(fin, c, g.mix(g.fog(.9, 6), (.090, .080, .045), (.26, .215, .13))); ball = g.mix(g.ramp(cut, .52, .60), (.40, .33, .15), (.006, .006, .006)); c = g.mix(eye, c, g.mix(g.ramp(cut, .22, .02), ball, (.05, .05, .04))); c = g.mix(wood, c, g.mix(g.fog(1.2, 6, .6, stretch=(9, 1, 1)), (.19, .118, .058), (.36, .25, .14))); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(.9), .2, .85)), .45), c, (.03, .02, .015))
    return c, g.mix(wood, g.mix(eye, g.mix(fin, g.ramp(b, .3, .7, .20, .36), .4), .08), .78), 0., g.mul(g.sub(1, wood), g.add(g.mul(b, .03), g.mul(scale_, -.03)))
def opened(g): # the roasted trout, pale and flaky where teeth went in
    c, r, k, h = roasted(g); cut, kind, _ = g.attr('trout'); t = g.ramp(cut, 1.1, 1.4); flake = g.fog(.42, 4, .6, .5, 5., (.45, 3, 1.4)); return g.mix(t, c, g.mix(g.ramp(flake, .30, .66), (.27, .155, .092), (.62, .46, .33))), g.mix(t, r, .46), k, g.add(h, g.mul(t, flake, .12))
def greying(g): # half done: the skin has gone dull and brown in patches, the cuts pale
    c0, r0, _, h0 = wetskin(g); c1, r1, k, h1 = roasted(g); cut, kind, _ = g.attr('trout'); a, b = g.fog(2.4, 6, .62, off=17.), g.fog(.5, 6, .66); t = g.ramp(g.add(a, g.mul(g.sub(b, .5), .7)), .44, .60); dull = g.mix(.6, c0, g.mix(b, (.15, .105, .058), (.33, .25, .145))); c = g.mix(g.mul(t, .85), dull, c1); c = g.mix(g.mul(g.ramp(cut, .35, .75), .8), c, g.mix(b, (.40, .27, .18), (.62, .47, .34))); return c, g.mix(t, .46, r1), k, g.add(g.mul(h0, .5), g.mul(h1, .5))
def fish(skin=None, bites=()):
    KNOWN.pop('roasted', None)
    if skin: stuff('roasted', skin, 0)   # the name under which the trout looks for its surface: it finds this one instead
    trout(); o = parts[0]
    if bites:
        old = np.empty(len(o.data.vertices) * 3); o.data.attributes['trout'].data.foreach_get('vector', old); old = old.reshape(-1, 3); eaten = 1.6 * np.array(bitten(o, bites)); old[:, 0] = np.maximum(old[:, 0] * (old[:, 1] < 1.5), eaten); old[eaten > 0, 1:] = 0; o.data.attributes['trout'].data.foreach_set('vector', old.ravel()); m = o.data.materials[0]
        for i in range(8): # ribs left standing in the hollow
            x = 6.9 - .92 * i; y0 = .0105 * x * x; pipe(path((x, y0 + .15, 2.0), (x - .35, y0 - 1.0, 2.75 - .05 * i), (x - .9, y0 - 1.95 - .25 * sin(i * 2.1), 2.55), n=4), lambda t: .075 * (1 - .6 * t), m, 6); q = parts[-1]; tag(q, 'trout', [(1.6, 0., 0.)] * len(q.data.vertices))
FAT_BITE = [((6.0, -1.9, 3.4), (-.1, 1, -.45), 1.75), ((3.4, -2.2, 3.5), (0, 1, -.45), 1.9), ((.9, -2.1, 3.4), (.1, 1, -.45), 1.7)]
def stood(name, *how, heat=None): fish(*how); bake(name, size=1024); heat and food.warped(parts[0], *heat); moved(0, Matrix.Rotation(pi / 2, 4, 'Y') @ Matrix.Translation((-36, -2, -1.4)))   # stood up after the bake: its surface knows back from belly by where they lie. The butt was at x = 36
# raw: a full belly, the tail straight; the fire bends the tail and draws the body in; burnt: a thin black hook without fins
for n_, a_, heat_ in (('FishStickRaw', (wetskin,), (0, 1.28)), ('FishStickHalf', (greying,), (17., 1.06)), ('FishStickDone', (), (8.2, .84, .94, .8)), ('FishStickBite', (opened, FAT_BITE), (8.2, .84, .94, .8)), ('FishStickBurnt', (food.cindered,), (5.2, .74, .78, .34))): pieces[n_] = lambda n_=n_, a_=a_, heat_=heat_: stood(n_, *a_, heat=heat_)

def strip(eaten): # one strip of the dried meat, held at its lower end; eaten: bitten off a little above the hand
    m = stuff('jerky', jerky_, 0); nu, nv, L = 60, 220, 19.; V, A = [], []; end = lambda u: 1. if not eaten else .60 - .022 * abs(sin(u * pi * 3)) ** .8 - .03 * sin(pi * u) + .012 * N3(Vector((u * 9, 1, 2)))
    for s in (1, -1):
        for j in range(nv + 1):
            for k in range(nu + 1):
                u, v = k / nu, j / nv; t = v * end(u); w = 4.3 * (.42 + .58 * max(0, sin(pi * (.03 + .94 * t))) ** .42) * (1 + .22 * n2(t * 2.6, 3.) + .13 * n2(t * 8, 8 + 5 * round(u))); torn = eaten and v > .97; e = max(abs(2 * u - 1), abs(2 * v - 1) ** 9 if not (eaten and v > .5) else 0); y = (u - .5) * w + .8 * n2(t * 1.9, 9.); z = L * t; x = .9 * n2(t * 2.6, 4., u * 1.3) + (2 * u - 1) ** 2 * (.35 + .8 * n2(t * 2.2, 20.)); fold = sin(z * 2.3 + 5 * n2(z * .35, y * .35, 4.)) * .5 + 1.1 * n2(z * .9, y * .45, s); fold *= .55 + .9 * abs(n2(z * .2, y * .2, 3.)); V.append(Vector((x + s * (.36 * (1 - e ** 3) ** .55 * (1 + .4 * n2(t * 5, u * 2.5, 1.)) + (.10 * fold + .05 * n2(z * 2.2, y * 2.2, 5.)) * (1 - e ** 4)) * (.55 if torn else 1), y, z))); A.append((t, 1. if torn else e, fold))
    n = (nu + 1) * (nv + 1); I = lambda j, k, s: s * n + j * (nu + 1) + k; F = [(I(j, k, 0), I(j + 1, k, 0), I(j + 1, k + 1, 0), I(j, k + 1, 0)) for j in range(nv) for k in range(nu)]; F = [q[::-1] for q in F] + [tuple(c + n for c in q) for q in F]; rim = [I(0, k, 0) for k in range(nu + 1)] + [I(j, nu, 0) for j in range(1, nv + 1)] + [I(nv, k, 0) for k in range(nu - 1, -1, -1)] + [I(j, 0, 0) for j in range(nv - 1, 0, -1)]; F += [(a, b_, b_ + n, a + n) for a, b_ in zip(rim, rim[1:] + rim[:1])]
    o = quads(V, F, m, True, 3.); tag(o, 'strip', A); o['tris'] = 1500; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
good('JerkyHand', size=1024)(lambda: strip(False)); good('JerkyBite', size=1024)(lambda: strip(True))
@good('MeatHand', size=1024)
def _(): # a raw piece as long as the hand is wide
    flesh_body([((0, 0, 0), (6.0, 3.0, 2.2), (0, 0, .1)), ((.6, 1.6, -.2), (5.0, 2.0, 1.7), (0, 0, -.2))], stuff('raw', raw, 0), 1500, [((4.6, 0, 0), (1, .22, .10)), ((-4.8, 0, 0), (-1, .15, .05))], seed=6.); moved(0, UP @ T(4.8, 0, 0))

if __name__ == '__main__': run(tuple(pieces))
