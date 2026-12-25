"""The small high-winged plane of the film, seen from outside: sheet metal over frames and ribs, measured like the real four-seaters of its kind (8.3 m long, 11 m across, wheels 42 cm).
The panels, rivets, doors, windows and the dirt behind them are drawn here at 1 mm a dot and laid on from the side and from above. Own work, no real maker's name."""
import os, tempfile
import craft
from craft import *
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, gaussian_filter1d, uniform_filter1d
WHITE, BLUE, INK = (.66, .655, .62), (.022, .085, .255), (.02, .02, .02)
# half width, top and bottom of the hull, radius of its corners above and below, by the way from nose to tail
SHAPE = np.array([(-2.66, .455, 1.37, .665, .21, .22), (-2.20, .485, 1.400, .615, .20, .22), (-1.72, .515, 1.430, .575, .17, .20), (-1.33, .530, 1.455, .555, .15, .18), (-1.30, .531, 1.470, .553, .15, .18), (-.64, .545, 1.985, .535, .11, .17), (-.45, .548, 2.030, .535, .10, .16), (.10, .550, 2.045, .535, .10, .16), (.92, .545, 2.030, .545, .10, .16), (1.06, .535, 1.985, .555, .11, .18), (1.72, .455, 1.620, .625, .19, .23), (1.95, .425, 1.580, .660, .20, .24), (2.6, .335, 1.530, .775, .20, .22), (3.6, .215, 1.468, .945, .15, .16), (4.5, .115, 1.415, 1.09, .09, .09), (5.0, .055, 1.385, 1.17, .045, .045)])
def hull_at(y):
    """The section at y, as SHAPE has it, its kinks rounded, the nose drawn in to a blunt bowl."""
    d = np.linspace(-3.2, 5.6, 1761); q = [gaussian_filter1d(np.interp(d, SHAPE[:, 0], SHAPE[:, k]), 7) for k in range(1, 6)]; w, t, b, r1, r2 = (np.interp(y, d, k) for k in q); s = np.clip((y + 2.66) / .40, 0, 1); g = (1 - (1 - s) ** 2.7) ** (1 / 2.7); g = max(g, .02); m = 1.04
    e = np.clip((5.0 - y) / .10, 0, 1); g *= max(.05, math.sqrt(1 - (1 - e) ** 2)); m = 1.04 if y < 0 else 1.28; return w * g, m + (t - m) * g, m + (b - m) * g, r1 * g, r2 * g
def section(y):
    w, t, b, r1, r2 = hull_at(y); out = []
    for cx, cz, r, a in ((w, t, r1, 0), (-w, t, r1, 90), (-w, b, r2, 180), (w, b, r2, 270)):
        r = min(r, w * .98, (t - b) * .49); q = np.radians(np.linspace(a, a + 90, 22)); out.append(np.c_[cx - math.copysign(r, cx) + r * np.cos(q), cz - (r if cz == t else -r) + r * np.sin(q)])
    p = np.concatenate([np.concatenate([out[k], (out[k][-1] + (out[(k + 1) % 4][0] - out[k][-1]) * np.linspace(0, 1, 16)[1:-1, None])]) for k in range(4)]); k = np.clip((p[:, 1] - 1.38) / .65, 0, 1); p[:, 0] *= 1 - .085 * k; return np.c_[p[:, 0], np.full(len(p), y), p[:, 1]]   # the cabin leans in a little towards the roof
# ---- what is drawn on the skin
class Sheet:
    """A drawing of the skin, k dots a metre, (u0, v0) in its lower left corner: colour, relief, glass."""
    def __init__(s, u0, u1, v0, v1, base, k=1000):
        s.u, s.v, s.k = u0, v0, k; s.w, s.h = int((u1 - u0) * k), int((v1 - v0) * k); s.size = (u1 - u0, v1 - v0); M = lambda c=0: Image.new('L', (s.w, s.h), c); s.gap, s.bump, s.glass, s.seal, s.tint, s.bead, s.dirt = M(), M(), M(), M(), M(), M(), M(); s.base = base
    def at(s, p): return [((u - s.u) * s.k, s.h - (v - s.v) * s.k) for u, v in p]
    def line(s, p, on='gap', mm=3., c=255): ImageDraw.Draw(getattr(s, on)).line(s.at(p), c, max(1, round(mm * s.k / 1000)), 'curve')
    def rivets(s, p, step=.028, mm=2.6):
        d = ImageDraw.Draw(s.bump); p = np.array(p, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        for x in np.arange(step / 2, l[-1], step): (u, v), = s.at([(np.interp(x, l, p[:, 0]), np.interp(x, l, p[:, 1]))]); r = mm * s.k / 1000; d.ellipse((u - r, v - r, u + r, v + r), 255)
    def seam(s, p, off=.014, both=True): s.line(p); [s.rivets(np.array(p) + np.array(o)) for o in (((off, 0), (-off, 0)) if abs(p[0][0] - p[-1][0]) < abs(p[0][1] - p[-1][1]) else ((0, off), (0, -off)))[:2 if both else 1]]
    def fill(s, p, on, c=255): ImageDraw.Draw(getattr(s, on)).polygon(s.at(p), c)
    def screw(s, u, v, mm=5): s.line(ring2(u, v, mm / 1000), mm=1.6)
    def finish(s, tag, blow=.16, soot=1.):
        """Three pictures: colour; height with the gaps sunk, the rivets and beads raised; windows. Air drags the dirt out of every gap towards +y (to the right)."""
        G = lambda i, r=0: (lambda a: gaussian_filter(a, r) if r else a)(np.asarray(i, np.float32) / 255); gap, riv, bead = G(s.gap), G(s.bump, .8), G(s.bead); rng = np.random.default_rng(len(tag) + s.w); n = lambda a, b: np.asarray(Image.fromarray(rng.random((max(2, s.h // b), max(2, s.w // a))).astype('f')).resize((s.w, s.h), Image.BICUBIC))
        k = int(blow * s.k); src = np.maximum(gap, .5 * riv) * (.25 + 1.3 * n(60, 60) ** 2); tail = np.zeros_like(src); m = 1.
        for j in (k // 8, k // 3, k): b = uniform_filter1d(src, j, axis=1, origin=-(j // 2 - 1) if j > 3 else 0, mode='constant'); tail += b * m; m *= .8
        cloud = np.clip(.55 * n(420, 260) + .30 * n(120, 60) + .15 * n(30, 14) - .42, 0, 1); d = np.clip(1.05 * tail * soot + .60 * cloud + 1.0 * G(s.dirt, 14) * (.55 + .9 * n(300, 24)) + .55 * gaussian_filter(gap, 3) + .22 * riv, 0, .92)
        C = np.empty((s.h, s.w, 3), 'f'); C[:] = s.base; t = G(s.tint, .6)[..., None]; C = C * (1 - t) + np.array(BLUE, 'f') * t; C *= (1 - .05 * n(900, 500))[..., None]; g = np.array((.060, .050, .040), 'f'); C = C * (1 - d[..., None] * .62) + g * d[..., None] * .62; C *= (1 - .80 * np.clip(gap, 0, 1))[..., None]; S_ = G(s.seal, .6)[..., None]; C = C * (1 - S_) + np.array(INK, 'f') * S_
        C = np.where(C <= .0031308, 12.92 * C, 1.055 * np.maximum(C, 1e-6) ** (1 / 2.4) - .055); H = np.clip(.45 - .40 * gaussian_filter(gap, .7) + .34 * riv + .30 * gaussian_filter(bead, 3) + .10 * S_[..., 0], 0, 1); R = np.clip(.30 + .55 * d + .25 * S_[..., 0], 0, 1); X = np.stack([H, R, G(s.glass, .6)], -1); out = []
        for a, e in ((C, 'c'), (X, 'x')): p = os.path.join(tempfile.gettempdir(), f'plane_{tag}_{e}.png'); q = p + f'.{os.getpid()}'; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(q, 'PNG', compress_level=3); os.replace(q, p); out.append(p)   # whole at once: two shots may be built side by side
        return out
def ring2(u, v, r, n=20): a = np.linspace(0, 2 * np.pi, n + 1); return np.c_[u + r * np.cos(a), v + r * np.sin(a)].tolist()
def soft(p, r, n=8):
    """The polygon with round corners."""
    p = [np.array(q, float) for q in p]; out = []
    for i, q in enumerate(p):
        a, b = p[i - 1] - q, p[(i + 1) % len(p)] - q; la, lb = np.linalg.norm(a), np.linalg.norm(b); k = min(r, la * .45, lb * .45); s, e = q + a / la * k, q + b / lb * k; out += [((1 - t) ** 2 * s + 2 * t * (1 - t) * q + t * t * e).tolist() for t in np.linspace(0, 1, n)]
    return out
PANES = dict(screen=[(-1.345, 1.445), (-.93, 1.445), (-.60, 1.955), (-.60, 2.2), (-1.345, 2.2)], front=[(-.845, 1.435), (-.045, 1.435), (-.045, 1.925), (-.53, 1.925)], back=[(.085, 1.435), (.86, 1.455), (.815, 1.905), (.085, 1.925)], rear=[(.985, 1.475), (1.60, 1.520), (1.72, 1.75), (1.06, 2.2), (.985, 2.2)])
def side():
    s = Sheet(-3.0, 5.2, .45, 2.95, WHITE); top = lambda y: hull_at(y)[1]; bot = lambda y: hull_at(y)[2]; up = lambda y, a=0., b=0.: [(y, bot(y) + a), (y, top(y) - b)]
    lift = lambda y: 1.115 + .035 * y + .030 * max(0, y - 1.5) ** 1.35   # the band climbs towards the tail
    Y = np.linspace(-3, 5.2, 120); B = lambda lo, hi: [(y, lift(y) + hi) for y in Y] + [(y, lift(y) + lo) for y in Y[::-1]]; s.fill(B(-.075, .085), 'tint'); s.fill(B(-.125, -.103), 'tint')
    for k, p in PANES.items(): q = soft(p, .075 if k != 'screen' else .05); s.fill(q, 'glass'); s.line(q + q[:2], 'seal', 13); s.line([(u + (u - np.mean([a for a, _ in q])) * .055, v + (v - np.mean([b for _, b in q])) * .085) for u, v in q + q[:1]], mm=1.5) if k in ('front', 'back') else None
    s.seam(up(-1.72)); s.seam([(-2.60, 1.075), (-1.72, 1.075)], both=False); s.line([(-2.36, .5), (-2.36, 1.5)], mm=3.5); [s.screw(y, 1.095, 6) for y in np.arange(-2.5, -1.75, .125)]   # cowling: ring, upper and lower half, quick fasteners
    s.line(soft([(-2.12, 1.20), (-1.86, 1.20), (-1.86, 1.36), (-2.12, 1.36)], .03) * 2, mm=2); s.line(soft([(-2.05, .76), (-1.84, .76), (-1.84, .92), (-2.05, .92)], .02) * 2, mm=2)
    door = soft([(-.93, .66), (.02, .66), (.02, 1.965), (-.555, 1.965), (-.90, 1.44)], .07); s.line(door + door[:2], mm=6); s.rivets(np.array(door) * (.95, .96) + (-.02, .052), .05); s.fill(soft([(-.17, 1.30), (-.045, 1.30), (-.045, 1.335), (-.17, 1.335)], .015), 'seal'); [s.fill([(-.965, z), (-.905, z), (-.905, z + .07), (-.965, z + .07)], 'bead', 200) for z in (.80, 1.24)]
    for y in (-1.33, .055, .92, 1.30, 1.72, 2.16, 2.62, 3.08, 3.52, 3.95): s.seam(up(y))
    for z in (.70, 1.36): s.seam([(-1.72, z), (-.95, z)], both=False); s.seam([(.05, z), (1.72, z + .02)], both=False)
    s.seam([(1.72, 1.30), (4.75, 1.29)], both=False); s.seam([(1.72, .86), (3.9, 1.10)], both=False); hatch = soft([(1.02, .98), (1.55, .99), (1.55, 1.34), (1.02, 1.34)], .06); s.line(hatch + hatch[:2], mm=5); s.screw(1.51, 1.17, 9); s.line(ring2(2.36, 1.12, .045), mm=2.5); s.line(ring2(3.30, 1.22, .035), mm=2.5); s.fill(ring2(-1.52, .90, .022), 'seal')
    s.fill([(-1.80, .45), (1.9, .45), (1.9, .60), (-1.80, .585)], 'dirt', 210); s.fill([(-2.35, .60), (-1.70, .58), (-1.70, .70), (-2.35, .72)], 'dirt', 120); s.fill([(-2.68, .9), (-2.55, .9), (-2.55, 1.3), (-2.68, 1.3)], 'dirt', 90)
    return s.finish('side')
def wing():
    """One wing from above, x from the root, the leading edge below: air goes to the right in the drawing, so u is the way along the chord."""
    s = Sheet(-.75, 1.15, 0, 5.62, WHITE, 800); le, te = -.62, lambda x: le_te(x)[1]
    for x in np.arange(.30, 5.4, .335): s.rivets([(le_te(x)[0] + .03, x), (le + .74 * 1.62, x)], .032, 3.4)   # ribs: rows of rivets, no gap
    for f in (.10, .27, .62): s.seam([(le_te(0)[0] + f * 1.62, .05), (le_te(2.9)[0] + f * 1.62, 2.9), (le_te(5.35)[0] + f * chord(5.35), 5.35)])
    for x in (1.30, 2.88, 4.20): s.line([(le, x), (.6, x)], mm=3)
    for x in np.arange(.70, 5.05, .115): a, b = le_te(x); s.line([(a + .785 * (b - a), x), (a + .965 * (b - a), x)], 'bead', 17)
    for x, f, r in ((.85, .22, .045), (1.9, .5, .06), (2.62, .34, .06), (3.5, .5, .06), (4.6, .5, .05)): s.line(ring2(le + f * 1.62, x, r), mm=3)
    s.fill([(-.02, 0), (.20, 0), (.20, .42), (-.02, .42)], 'dirt', 60); s.fill([(-.70, 0), (-.58, 0), (-.55, 5.6), (-.70, 5.6)], 'dirt', 120)   # insects and rain on the leading edge
    return s.finish('wing', .22)
def tail():
    s = Sheet(3.85, 5.2, 0, 1.85, WHITE, 800)
    for x in np.arange(.22, 1.7, .29): s.rivets([(4.0, x), (4.50, x)], .032, 3.4)
    s.seam([(4.10, .05), (4.22, 1.7)]); s.seam([(4.50, .05), (4.53, 1.7)], both=False)
    for x in np.arange(.14, 1.66, .10): s.line([(4.63, x), (4.86, x)], 'bead', 15)
    s.fill([(3.9, 0), (4.0, 0), (4.1, 1.8), (3.9, 1.8)], 'dirt', 110); return s.finish('tail', .14)
def fin():
    s = Sheet(2.2, 5.3, 1.1, 2.85, BLUE, 700)
    for z in np.arange(1.62, 2.66, .20): s.rivets([(3.4, z), (4.50, z)], .032, 3.4)
    s.seam([(3.98, 1.4), (4.52, 2.7)]); s.seam([(4.50, 1.4), (4.74, 2.7)], both=False)
    for z in np.arange(1.30, 2.62, .095): s.line([(4.66 + .15 * (z - 1.3), z), (4.92 + .09 * (z - 1.3), z)], 'bead', 15)
    s.fill([(3.4, 1.5), (3.6, 1.5), (4.45, 2.75), (4.2, 2.75)], 'dirt', 70); return s.finish('fin', .12)
def skin(name, sheet, axes, u0, v0, size, wave=.0016, glass=False):
    """Lacquer over sheet metal from a drawing; `axes`: which coordinates it is laid on by. The metal between the frames is never quite flat."""
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; b = N['Principled BSDF']; c = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); L(c.outputs['Object'], s.inputs[0]); v = N.new('ShaderNodeCombineXYZ')
    def M(op, a, b_=0., clamp=False):
        k = N.new('ShaderNodeMath'); k.operation = op; k.use_clamp = clamp
        for i, x in enumerate((a, b_)): L(x, k.inputs[i]) if not isinstance(x, (int, float)) else setattr(k.inputs[i], 'default_value', x)
        return k.outputs[0]
    for i, (ax, o, l) in enumerate(zip(axes, (u0, v0), size)): L(M('DIVIDE', M('SUBTRACT', M('ABSOLUTE', s.outputs[ax]) if ax == 0 else s.outputs[ax], o), l), v.inputs[i])
    def pic_(p, raw): i = N.new('ShaderNodeTexImage'); i.image = D.images.load(p, check_existing=True); i.extension = 'EXTEND'; i.image.colorspace_settings.name = 'Non-Color' if raw else 'sRGB'; L(v.outputs[0], i.inputs[0]); return i.outputs[0]
    col, x = pic_(sheet[0], False), N.new('ShaderNodeSeparateColor'); L(pic_(sheet[1], True), x.inputs[0]); L(col, b.inputs['Base Color']); L(x.outputs[1], b.inputs['Roughness']); b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .12
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.4; n.inputs['Detail'].default_value = 1.5; L(c.outputs['Object'], n.inputs[0]); w = N.new('ShaderNodeBump'); w.inputs['Strength'].default_value = 1; w.inputs['Distance'].default_value = wave * 6; L(n.outputs[0], w.inputs['Height']); u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = 1; u.inputs['Distance'].default_value = .006; L(x.outputs[0], u.inputs['Height']); L(w.outputs[0], u.inputs['Normal']); L(u.outputs[0], b.inputs['Normal']); L(w.outputs[0], b.inputs['Coat Normal'])
    out = next(q for q in N if q.type == 'OUTPUT_MATERIAL'); g = N.new('ShaderNodeNewGeometry'); inner = N.new('ShaderNodeBsdfDiffuse'); inner.inputs[0].default_value = (.055, .052, .048, 1); k = N.new('ShaderNodeMixShader'); L(g.outputs['Backfacing'], k.inputs[0]); L(b.outputs[0], k.inputs[1]); L(inner.outputs[0], k.inputs[2]); last = k
    if glass: p = pane_look(N, L); k = N.new('ShaderNodeMixShader'); L(M('GREATER_THAN', x.outputs[2], .5), k.inputs[0]); L(last.outputs[0], k.inputs[1]); L(p, k.inputs[2]); last = k
    L(last.outputs[0], out.inputs[0]); return m
def pane_look(N, L):
    """A curved sheet of acrylic: one sees through it and in it the sky."""
    f = N.new('ShaderNodeFresnel'); f.inputs[0].default_value = 1.49; a, r, k = N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeBsdfGlossy'), N.new('ShaderNodeMixShader'); a.inputs[0].default_value = (.62, .68, .67, 1); r.inputs[1].default_value = .03; q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = 1.; q.inputs[2].default_value = .035; L(f.outputs[0], q.inputs[0]); L(q.outputs[0], k.inputs[0]); L(a.outputs[0], k.inputs[1]); L(r.outputs[0], k.inputs[2]); return k.outputs[0]
# ---- wings and tail
def chord(x): return 1.62 - .50 * max(0, x - 2.45) / 3.05
def le_te(x): a = -.62 + .10 * max(0, x - 2.45) / 3.05; return a, a + chord(x)
def blade(c, t, a=0., b=1., n=28, camber=.022):
    """The section of a wing between the parts a and b of its chord, cut off square."""
    x = a + (b - a) * (1 - np.cos(np.linspace(0, np.pi, n))) / 2; h = 5 * t * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1015 * x ** 4); m = camber * np.sin(np.pi * x ** .8); up, lo = m + h, m - h
    if a > .3: r = min(.5 * (up[0] - lo[0]), .03); q = np.radians(np.linspace(90, 270, 9)); mid = (up[0] + lo[0]) / 2; nose = np.c_[x[0] + r * np.cos(q) * .9, mid + (up[0] - lo[0]) / 2 * np.sin(q)]; return np.r_[np.c_[x, up][::-1], nose, np.c_[x, lo]] * c
    return np.r_[np.c_[x, up][::-1], np.c_[x, lo][1:]] * c
def wings(look):
    z0 = 2.005
    for s in (-1, 1):
        def part(name, x0, x1, a, b, k=6, tip=False):
            rows = []
            for u in np.linspace(0, 1, 16 if tip else k): x = x0 + (x1 - x0) * u; c = chord(x); q = math.sqrt(max(0., 1 - (u * .995) ** 2)) if tip else 1.; f = blade(c, .125, a, b) * (.42 + .58 * q, .12 + .88 * q); rows.append(np.c_[np.full(len(f), s * x), f[:, 0] + le_te(x)[0] + (1 - q) * c * .30, f[:, 1] + z0 + x * .030 - (1 - q) * .05])
            return sharp(loft(name, rows, look, level=0))
        part('Wing', 0, .60, 0, 1.); part('Wing', .60, 5.12, 0, .735, 14); part('Flap', .612, 2.56, .752, 1.); part('Aileron', 2.575, 5.108, .752, 1., 8); part('Wing', 5.12, 5.34, 0, 1., 3); part('WingTip', 5.34, 5.56, 0, 1., tip=True)
def sharp(o, deg=38):
    o.data.shade_smooth(); o.modifiers.clear(); bm = __import__('bmesh'); b = bm.new(); b.from_mesh(o.data); bm.ops.recalc_face_normals(b, faces=b.faces); [setattr(e, 'smooth', len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(deg)) for e in b.edges]; b.to_mesh(o.data); b.free(); return o
def tails(look, blue):
    for s in (-1, 1):
        def part(name, x0, x1, a, b, tip=False):
            rows = []
            for u in np.linspace(0, 1, 12 if tip else 4): x = x0 + (x1 - x0) * u; c = .98 - .15 * x; q = math.sqrt(max(0., 1 - (u * .99) ** 2)) if tip else 1.; f = blade(c, .085, a, b, camber=0) * (.5 + .5 * q, .15 + .85 * q); rows.append(np.c_[np.full(len(f), s * x), f[:, 0] + 3.93 + .10 * x + (1 - q) * .2, f[:, 1] + 1.375])
            return sharp(loft(name, rows, look, level=0))
        part('Tail', 0, 1.62, 0, .60); part('Elevator', .10, 1.62, .618, 1.); part('TailTip', 1.624, 1.74, 0, 1., True)
    def up(name, z0, z1, a, b, tip=False):
        rows = []
        for u in np.linspace(0, 1, 12 if tip else 5): z = z0 + (z1 - z0) * u; h = (z - 1.42) / 1.22; c = 1.42 - .66 * h; q = math.sqrt(max(0., 1 - (u * .99) ** 2)) if tip else 1.; f = blade(c, .085 - .02 * h, a, b, camber=0) * (.6 + .4 * q, .15 + .85 * q); rows.append(np.c_[f[:, 1], f[:, 0] + 3.52 + .80 * h + (1 - q) * .15, np.full(len(f), z)])
        return sharp(loft(name, rows, blue, level=0))
    up('Fin', 1.40, 2.56, 0, .64); up('Rudder', 1.20, 2.56, .657, 1.); up('FinTip', 2.564, 2.665, 0, 1., True)
    rows = []   # the fillet that runs up from the back of the cabin into the fin
    for y in np.linspace(2.25, 3.86, 24): h = hull_at(y)[1]; k = (y - 2.25) / 1.61; e = .02 + .42 * k ** 2.2; w = .012 + .045 * k; rows.append(np.array([(-w * 1.6, y, h - .04), (-w, y, h + e * .35), (-w * .55, y, h + e * .8), (0, y, h + e), (w * .55, y, h + e * .8), (w, y, h + e * .35), (w * 1.6, y, h - .04)]))
    sharp(loft('Fillet', rows, blue, level=0), 60)
# ---- the rest
def tube(name, p, r, look, flat=1., along=(0, 1, 0)):
    """A stretched, flattened rod through the points p; r: its half depth at each of them."""
    p = np.array(p, float); r = np.full(len(p), r) if np.isscalar(r) else np.array(r); a = np.linspace(0, 2 * np.pi, 25)[:-1]; rows = []
    for i, q in enumerate(p): d = p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.array(along, float); u -= d * (u @ d); u /= np.linalg.norm(u); v = np.cross(d, u); rows.append(q + np.outer(np.cos(a), u) * r[i] + np.outer(np.sin(a), v) * r[i] * flat)
    return sharp(loft(name, rows, look, level=0), 50)
def shoe(x, y, z, look, k=1.):
    """The streamlined shoe over a wheel."""
    rows = []
    for u in np.linspace(0, 1, 26):
        q = max(.02, math.sin(math.pi * u ** .62) ** .72 * (1 - .28 * u)); a = np.linspace(0, 2 * np.pi, 33)[:-1]; c, s = np.cos(a), np.sin(a); rows.append(np.c_[x + np.sign(c) * abs(c) ** .8 * .125 * q * k, np.full(32, y + (-.36 + .92 * u) * k), z + (.055 + .10 * (u - .35)) * k + np.where(s > 0, .20, .115) * np.sign(s) * abs(s) ** .8 * q * k])
    return sharp(loft('Shoe', rows, look, level=0), 60)
def tyre(x, y, z, r, rubber, alu):
    a = [(.44, .30), (.52, .40), (.60, .43), (.70, .46), (.84, .45), (.93, .38), (.985, .26), (1., .12)]; prof = a + [(p, -q) for p, q in a[::-1]]; t = np.linspace(0, 2 * np.pi, 49)[:-1]; W = r * .74; rows = [np.c_[np.full(48, x + q * W), y + np.cos(t) * p * r, z + np.sin(t) * p * r] for p, q in prof]; sharp(loft('Tyre', rows, rubber, caps=False, level=0), 60)
    for s in (-1, 1): sharp(loft('Rim', [np.c_[np.full(48, x + s * q * W), y + np.cos(t) * p * r, z + np.sin(t) * p * r] for p, q in ((.50, .30), (.47, .33), (.44, .22), (.26, .16), (.22, .24), (.14, .26), (.01, .26))], alu, caps=False, level=0), 30)
def ball(at, size, look, name='Ball'): bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=at, segments=40, ring_count=20); o = bpy.context.object; o.name = name; o.scale = size if not np.isscalar(size) else (size,) * 3; o.data.materials.append(look); o.data.shade_smooth(); return o
def seat(x, y, look):
    f = lambda n, q, r: sharp(loft(n, [np.c_[[(x + sx * w * (1 - e), y + yy + sy * d * (1 - e), z) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]] for z, w, d, yy, e in q], look, level=0), 80); f('Seat', [(.86, .21, .22, 0, .1), (.88, .22, .24, 0, 0), (.99, .22, .24, 0, 0), (1.01, .21, .23, 0, .1)], 0); f('SeatBack', [(.98, .20, .06, .25, 0), (1.30, .21, .06, .31, 0), (1.52, .16, .05, .36, 0), (1.55, .14, .03, .365, .1)], 0); f('SeatHead', [(1.58, .12, .045, .37, .1), (1.62, .13, .055, .375, 0), (1.74, .12, .05, .39, 0), (1.76, .10, .03, .39, .1)], 0)
def rider(x, y, cloth, skin_, hair, cans=None):
    ball((x, y + .02, 1.20), (.185, .125, .27), cloth); ball((x, y + .02, 1.38), (.225, .11, .10), cloth); ball((x, y - .015, 1.50), (.055, .055, .10), skin_); ball((x, y - .035, 1.625), (.076, .095, .115), skin_); ball((x, y + .018, 1.668), (.083, .092, .097), hair)
    for s in (-1, 1): cord('Sleeve', np.array([(x + s * .185, y + .02, 1.39), (x + s * .195, y - .10, 1.18), (x + s * .12, y - .36, 1.20)]), .048, cloth)
    if cans: [ball((x + s * .088, y - .02, 1.625), (.022, .042, .05), cans) for s in (-1, 1)]; cord('Band', np.array([(x + math.cos(a) * .092, y - .015, 1.63 + math.sin(a) * .135) for a in np.linspace(0, math.pi, 16)]), .008, cans)
def nose(white, dark, hull):
    """Two mouths for the cooling air beside the propeller and one below, cut out of the bowl."""
    def cutter(x, z, w, h, r): q = soft([(x - w, z - h), (x + w, z - h), (x + w, z + h), (x - w, z + h)], r); rows = [np.array([(a, y, b) for a, b in q]) for y in (-2.9, -2.36)]; o = sharp(loft('Cutter', rows, dark, level=0)); o.hide_render = True; o.hide_viewport = True; o.display_type = 'WIRE'; return o
    for x, z, w, h, r in ((-.255, 1.115, .115, .062, .055), (.255, 1.115, .115, .062, .055), (0, .805, .13, .048, .04)):
        b = hull.modifiers.new('Mouth', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.object = cutter(x, z, w, h, r); b.material_mode = 'TRANSFER'
def plane(at=(0, 0, 0), turn=(0, 0, 0), spin=True, lights=True, crew=True):
    """The whole plane, its nose to -y, its wheels at z 0."""
    old = set(D.objects); S1, S2, S3, S4 = side(), wing(), tail(), fin(); white = skin('HullPaint', S1, (1, 2), -3.0, .45, (8.2, 2.5), glass=True); wingp = skin('WingPaint', S2, (1, 0), -.75, 0, (1.9, 5.62), .0005); tailp = skin('TailPaint', S3, (1, 0), 3.85, 0, (1.35, 1.85), .0005); finp = skin('FinPaint', S4, (1, 2), 2.2, 1.1, (3.1, 1.75))
    plain_ = simple('Lacquer', WHITE, .32, 0, .3); blue = simple('Trim', BLUE, .28, 0, .5); dark = simple('Dark', (.010, .010, .011), .6); alu = metal('Alu', (.58, .58, .57), .34); steel = metal('Steel', (.30, .29, .28), .42); burnt = metal('Exhaust', (.16, .12, .095), .55); rubber = simple('Tyre', (.018, .018, .019), .82); seat_ = simple('SeatCloth', (.075, .070, .062), .85)
    Y = np.unique(np.r_[-2.66 + .40 * (1 - np.cos(np.linspace(0, np.pi / 2, 30))), np.arange(-2.26, 4.9, .035), 4.9 + .10 * np.sin(np.linspace(0, np.pi / 2, 9))]); hull = sharp(loft('Hull', [section(y) for y in Y], white, level=0), 70); nose(plain_, dark, hull); wings(wingp); tails(tailp, finp)
    for s in (-1, 1):
        a, b = np.array([s * .50, -.20, .66]), np.array([s * 2.72, -.10, 2.055]); d = b - a; prof = lambda k: np.c_[blade(.135 * k, .30, camber=0)[:, 0] - .06 * k, blade(.135 * k, .30, camber=0)[:, 1]]; n_ = np.cross(d / np.linalg.norm(d), (0, 1, 0)); rows = [a + d * t + np.outer(prof(k)[:, 0], (0, 1, 0)) + np.outer(prof(k)[:, 1], n_) for t, k in ((0, 1.35), (.045, 1.3), (.06, 1.), (.5, 1.), (.94, 1.), (.955, 1.25), (1, 1.35))]; sharp(loft('Strut', rows, plain_, level=0), 45)
        q = np.linspace(0, 1, 12); tube('Leg', [(s * (.36 + .80 * t), .13 + .02 * t, .60 - .37 * t ** 1.25) for t in q], .062 - .022 * q, plain_, .42); shoe(s * 1.16, .16, .225, plain_); tyre(s * 1.16, .15, .215, .215, rubber, alu); tube('Step', [(s * .74, .10, .47), (s * .74, .02, .30), (s * .80, .0, .285)], .010, steel)
        craft.lens_(np.array([s * 5.52, -.18, 2.13]), .032, (.02, 1, .15, 60) if s < 0 else (1, .03, .015, 60), lights); tube('Whisker', [(s * .02, 4.42, 2.60), (s * .34, 4.72, 2.72)], [.006, .003], steel); ball((s * .28, -2.02, .60), (.05, .13, .035), dark)
    tyre(0, -2.03, .185, .185, rubber, alu); shoe(0, -2.02, .195, plain_, .86); tube('Oleo', [(0, -2.00, .34), (0, -1.96, .52)], .024, alu); tube('Fork', [(0, -1.95, .48), (0, -1.90, .72)], .040, plain_); tube('Scissor', [(0, -1.93, .56), (0, -1.86, .46), (0, -1.96, .38)], .012, steel)
    tube('ExhaustPipe', [(-.20, -1.92, .66), (-.20, -1.86, .54), (-.20, -1.74, .50)], .030, burnt); [tube('Aerial', [(x, y, 2.03), (x, y + .05, 2.19), (x, y + .16, 2.36)], [.022, .014, .006], plain_, .35) for x, y in ((.0, .55), (.0, 1.02))]; tube('Pitot', [(2.95, -.45, 1.985), (2.95, -.47, 1.925), (2.95, -.60, 1.915), (2.95, -.74, 1.915)], [.014, .012, .010, .008], alu); cord('Wire', np.array([(0, 1.02, 2.36), (0, 4.30, 2.63)]), .0022, steel); [ball((s * .85, -.26, 2.135), (.040, .040, .012), steel) for s in (-1, 1)]; tube('Thermometer', [(.12, -.86, 1.85), (.12, -.92, 1.93)], .008, alu)
    sp = [(-2.60, .165), (-2.68, .163), (-2.76, .150), (-2.84, .125), (-2.91, .088), (-2.955, .045), (-2.97, .006)]; a = np.linspace(0, 2 * np.pi, 49)[:-1]; sharp(loft('Spinner', [np.c_[np.cos(a) * r, np.full(48, y), np.sin(a) * r + 1.04] for y, r in sp], blue, level=1), 60)
    if spin: craft.disc()
    else:
        for k in (0, 1): craft.loft('Blade', [(np.c_[craft.foil(.17 * math.sin(.45 + 2.3 * t), .12) - [.07, 0], np.full(40, 0)] @ np.array(Matrix.Rotation(1.1 - .7 * t, 3, 'Z')).T + [0, 0, .08 + .92 * t]) @ np.array(Matrix.Rotation(k * math.pi + .5, 3, 'Y')).T + [0, -2.74, 1.04] for t in np.linspace(0, 1, 9)], dark)
    craft.lens_(np.array([0, 4.62, 2.705]), .030, (1, .05, .02, 90), lights); craft.lens_(np.array([0, -2.555, .80]), .045, (1, .93, .8, 250 if lights else 0), lights)
    floor = [np.c_[[(x * w, y, z) for x, z in ((1, .80), (-1, .80), (-1, .74), (1, .74))]] for y, w in ((-1.3, .48), (.9, .50), (1.7, .40))]; sharp(loft('Floor', floor, seat_, level=0)); sharp(loft('Panel', [np.array([(x, y, z) for x, z in soft([(-.46, 1.10), (.46, 1.10), (.44, 1.44), (-.44, 1.44)], .06)]) for y in (-1.26, -1.02)], dark, level=0)); [seat(x, y, seat_) for x, y in ((-.26, -.36), (.26, -.36), (-.24, .56), (.24, .56))]
    if crew: skin__ = simple('CrewSkin', (.42, .25, .18), .5); hair = simple('CrewHair', (.022, .015, .011), .7); rider(-.26, -.36, simple('CrewRust', (.36, .115, .030), .85), skin__, hair, dark); blue_ = simple('CrewCap', (.030, .050, .110), .8); rider(.26, -.36, simple('CrewNavy', (.040, .055, .105), .85), skin__, blue_); ball((.26, -.385, 1.705), (.088, .100, .058), blue_); ball((.26, -.490, 1.690), (.062, .058, .008), blue_); rider(-.24, .56, simple('CrewOlive', (.080, .088, .045), .85), skin__, hair)
    e = D.objects.new('Plane', None); pic().collection.objects.link(e)
    for o in set(D.objects) - old - {e}:
        if o.parent is None: o.parent = e
    e.location = at; e.rotation_euler = [math.radians(v) for v in turn]; return e
