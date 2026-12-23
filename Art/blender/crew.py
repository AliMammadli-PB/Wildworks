"""The three friends on the ground, for the film's new scenes: bare hands, a work shirt or a jumper, no faces. MakeHuman's base body (CC0) under our own clothes, as in film.py.
  blender -b -P Art/blender/crew.py [-- CrewRauf CrewNigar CrewYou]      writes Art/film/<Name>.blend and .glb
The hands carry pictures of their own, seen square on the palm and on the back: lines, nails, veins; Əli's also the scar on the thumb and the marks of nails in the palm."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import film
from film import *
from film import garment, body, limb, tree, on, pipe, path, cloth, plastic, metal, once_, skeleton, part, run_film, rubber, strap, patch_, solid
import cv2
pieces.clear(); film.NEAR = 14; film.MOST = 9
N, SPAN = 4096, .26   # pixels, metres of a hand's picture

def frame(k):   # of a hand at rest: its middle, along the fingers, across towards the thumb, out of the back
    _, _, B, _ = body(); w = Vector(B['wrist.' + k][0]); d = (Vector(B['finger3-1.' + k][0]) - w).normalized(); a = Vector(B['finger2-1.' + k][0]) - Vector(B['finger5-1.' + k][0]); a = (a - d * a.dot(d)).normalized(); n = d.cross(a) * (1 if k == 'L' else -1); n = n if n.dot(Vector((0, 1 if k == 'L' else -1, .3))) > 0 else -n
    return w + d * .075, d, a, n
def lay(k, p): c, d, a, n = frame(k); q = Vector(p) - c; return np.array([(q.dot(a) / SPAN + .5) * N, (.5 - q.dot(d) / SPAN) * N])   # to pixels: fingers up, thumb to the right
def soft(im, s): return cv2.GaussianBlur(im, (0, 0), s) if s > .3 else im
mm = N / SPAN / 1000
class Mark:   # a small picture and where it lies in the large one, so that a hundred lines do not cost a hundred large pictures
    def __init__(s, at, a): s.at, s.a = at, a
    def __mul__(s, k): return Mark(s.at, s.a * k)
    def blend(s, big, k, rgb): w = s.a[..., None] * k; big[s.at] = big[s.at] * (1 - w) + np.array(rgb, 'f') * w
class Sheet(np.ndarray):
    def __iadd__(s, o):
        if isinstance(o, Mark): np.asarray(s)[o.at] += o.a; return s
        return super().__iadd__(o)
    def __isub__(s, o): s += o * -1; return s
def marked(lo, hi, draw, blur):
    m = int(4 * blur * mm + 12 * mm); x0, y0 = (int(max(0, v - m)) for v in lo); x1, y1 = (int(min(N, v + m)) for v in hi); im = np.zeros((max(1, y1 - y0), max(1, x1 - x0)), 'f'); draw(im, np.array([x0, y0])); return Mark((slice(y0, y0 + im.shape[0]), slice(x0, x0 + im.shape[1])), soft(im, blur * mm))
def stroke(pts, width, blur=.3):   # a line through points in pixels, thin at its ends; widths in mm
    q = np.array(pts, 'f'); t = np.linspace(0, 1, 160); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; s /= s[-1]; g = min(3, len(q) - 1); co = [np.polyfit(s, q[:, i], g) for i in (0, 1)]; p = np.stack([np.polyval(c, t) for c in co], -1)
    def draw(im, o):
        for i in range(159): w = width * mm * (.25 + .75 * math.sin(math.pi * (i + .5) / 159) ** .6); cv2.line(im, tuple(int(v * 16) for v in p[i] - o), tuple(int(v * 16) for v in p[i + 1] - o), 1., max(1, round(w)), cv2.LINE_AA, 4)
    return marked(p.min(0), p.max(0), draw, blur)
def spot(c, rx, ry, turn=0., blur=1.): c = np.array(c); r = np.array([max(rx, ry)] * 2) * mm; return marked(c - r, c + r, lambda im, o: cv2.ellipse(im, tuple(int(v * 16) for v in c - o), (int(rx * mm * 16), int(ry * mm * 16)), turn, 0, 360, 1., -1, cv2.LINE_AA, 4), blur)
def cloudy(cells, seed): r = np.random.default_rng(seed); return cv2.resize(r.random((cells, cells), 'f'), (N, N), interpolation=cv2.INTER_CUBIC)
def pictures_(who, k, tone, grime, marks):
    """colour and height of the palm and of the back"""
    _, _, B, _ = body(); r = np.random.default_rng(sum(map(ord, who + k))); J = {(f, j): lay(k, B[f'finger{f}-{j}.{k}'][0]) for f in range(1, 6) for j in (1, 2, 3)}; T = {f: lay(k, B[f'finger{f}-3.{k}'][1]) for f in range(1, 6)}; W = lay(k, B['wrist.' + k][0]); out = {}
    cl = cloudy(26, 1) * .5 + cloudy(90, 2) * .3 + cloudy(300, 3) * .2; wide = {1: 11, 2: 9.5, 3: 9.8, 4: 9.2, 5: 7.8}
    for side in ('Palm', 'Back'):
        palm = side == 'Palm'; c = np.empty((N, N, 3), 'f'); c[:] = np.array(tone, 'f') * ((1.12, 1.0, .98) if palm else (1, 1, 1)); h = np.zeros((N, N), 'f').view(Sheet); red = ((cl - .5) * .5).view(Sheet); dark = np.zeros((N, N), 'f').view(Sheet)
        for f in range(1, 6):
            red += spot(T[f], 9, 11, blur=5) * (.55 if palm else .25)
            for j in (1, 2, 3):
                p = J[f, j]; q = J[f, j + 1] if j < 3 else T[f]; d = (q - p) / np.linalg.norm(q - p); s = np.array([-d[1], d[0]]); w = wide[f] * mm * (1.25 if j == 1 else 1.)
                if palm:
                    if f == 1 and j == 1: continue
                    if j == 1: p = p + d * 17 * mm   # the skin between the fingers reaches further than the joint
                    for n_, off in enumerate((0, 1.9) if j < 3 else (0,)):
                        bow = r.uniform(-.8, .8) * mm; L = stroke([p - s * w + d * off * mm, p + d * (off * mm + bow), p + s * w + d * off * mm], .5, .22); h -= L * .55 * (1 if n_ == 0 else .6); dark += L * .5 * (1 if n_ == 0 else .6)
                else:
                    if j == 1 and f > 1: red += spot(p, 9, 8, blur=5) * .55; h += spot(p, 6, 6, blur=4) * .3; continue
                    red += spot(p, 6.5, 6, blur=3.5) * .45
                    for off in np.linspace(-4.2, 4.2, 9) + r.uniform(-.3, .3, 9): L = stroke([p - s * w * r.uniform(.45, .7) + d * (off * 1.25) * mm, p + d * off * mm * .8, p + s * w * r.uniform(.45, .7) + d * (off * 1.25) * mm], .32, .22); h -= L * .34; dark += L * .16
        up = np.array([0, -1.]); sd = np.array([1., 0])
        if palm:
            P = lambda x, y: W + sd * x * mm + up * y * mm   # millimetres from the wrist, thumb to the right
            for pts, wd, dp in (([(-1, 12), (4, 34), (14, 52), (30, 62)], .75, 1.), ([(-30, 44), (-10, 52), (12, 58), (31, 65)], .65, .85), ([(-36, 62), (-20, 68), (0, 74), (12, 86)], .7, .95), ([(-3, 18), (2, 45), (4, 66)], .4, .4)): L = stroke([P(*q) for q in pts], wd, .28); h -= L * .8 * dp; dark += L * .55 * dp
            for _ in range(46): x, y, a, l = r.uniform(-34, 30), r.uniform(8, 80), r.uniform(-.5, 2.2), r.uniform(4, 15); L = stroke([P(x, y), P(x + l * .5 * math.cos(a) + 1, y + l * .5 * math.sin(a)), P(x + l * math.cos(a), y + l * math.sin(a))], .25, .2); v = r.uniform(.12, .4); h -= L * v * .6; dark += L * v * .3
            for y in (-2, 1.5): L = stroke([P(-26, y), P(0, y + 3), P(26, y)], .5, .25); h -= L * .6; dark += L * .4
            if marks:   # four crescents where his own nails have gone in, half healed
                for f, (x, y) in zip((2, 3, 4, 5), ((13, 48), (2, 45), (-9, 42.5), (-19, 41))): c_ = P(x, y); L = stroke([c_ + np.array([-4.2, 1.2]) * mm, c_ + np.array([0, -1.6]) * mm, c_ + np.array([4.2, 1.2]) * mm], 1.0, .22); red += spot(c_, 5, 3, blur=1.6) * .9; dark += L * .75; h -= L * .7
        else:
            for f in range(1, 6):   # nails: pale moon, pink bed, white rim, a dark line of skin round them
                p, t = J[f, 3], T[f]; d = (t - p) / np.linalg.norm(t - p); s = np.array([-d[1], d[0]]); s = s if s[0] > 0 else -s; a_ = math.degrees(math.atan2(d[1], d[0])) + 90; w = wide[f] * (.62 if f > 1 else .5); l = 6.6 if f > 1 else 7.5; q = t - d * (l - 1.2) * mm + (s * 2.2 * mm if f == 1 else 0)
                spot(q, w + .5, l + .5, a_, .25).blend(c, .5, np.array(tone, 'f') * (.70, .55, .50)); bed = spot(q, w, l, a_, .18); bed.blend(c, .95, np.array(tone, 'f') * (1.22, 1.22, 1.25)); spot(q - d * (l - 1.6) * mm, w * .6, 1.9, a_, .5).blend(c, .55, (.86, .72, .66)); h += spot(q, w + .35, l + .35, a_, .3) * -.5; h += bed * .75
                e = stroke([q - s * w * .75 * mm + d * (l * .62) * mm, q + d * (l * .93) * mm, q + s * w * .75 * mm + d * (l * .62) * mm], 1.5, .2); e.blend(c, .7, (.86, .78, .70) if not grime else (.45, .38, .32))
            for a_, b_, m_ in ((2, 3, .5), (3, 4, .45), (4, 5, .55)):   # veins run between the knuckles and meet
                q = J[a_, 1] * (1 - m_) + J[b_, 1] * m_ - up * 9 * mm; e = W + sd * r.uniform(-9, 9) * mm + up * 12 * mm; mid = (q + e) / 2 + sd * r.uniform(-7, 7) * mm; V = stroke([q, q * .6 + mid * .4 + sd * 2.5 * mm, mid, e], 3.0, 1.2); h += V * .5; V.blend(c, .16, (.36, .34, .33))
        if marks and k == 'R':   # an old cut across the ball of the thumb and over its side
            p, t = J[1, 3], T[1]; d = (t - p) / np.linalg.norm(t - p); s = np.array([-d[1], d[0]]); m_ = p + d * 1.5 * mm; q = [m_ - s * 9 * mm - d * 5 * mm, m_ - s * 2 * mm + d * 1 * mm, m_ + s * 8 * mm + d * 7 * mm]; L = stroke(q, 1.5, .25); h += L * .5; L.blend(c, .75, (.80, .60, .52)); red += stroke(q, 4.5, 1.2) * .3
            for i in range(5): u = i / 4; e = np.array(q[0]) * (1 - u) + np.array(q[2]) * u; L2 = stroke([e - d * 2.6 * mm, e + d * 2.6 * mm], .55, .2); h += L2 * .2; L2.blend(c, .4, (.78, .58, .5))
        h, red, dark = (np.asarray(q) for q in (h, red, dark)); rd = np.clip(red, -.6, 1.6)[..., None]; c = c * (1 + rd * np.array([.10, -.16, -.18], 'f')); c *= 1 - np.clip(dark, 0, 1)[..., None] * np.array([.35, .55, .60], 'f') * (1 + .5 * grime); c *= (.93 + .14 * cl)[..., None]
        if grime: g = np.clip((cloudy(60, 9) * .6 + cloudy(240, 10) * .4 - .52) * 3.2, 0, 1) * grime; c = c * (1 - g[..., None] * .55) + np.array([.05, .042, .036], 'f') * g[..., None] * .55
        h += (cloudy(700, 21) - .5) * .10 + (cloudy(1400, 22) - .5) * .10;
        out[side] = (c, h)
    return out
def nail_of(k):   # MakeHuman's fingertips carry nails of their own: what lies on them, by the way it faces and how near the end it is
    _, d, a, n = frame(k); return n
def hand(who, k, tone, grime, marks, thin):
    """One bare hand with its forearm to the elbow; two materials, palm and back, laid square on"""
    V, _, B, _ = body(); s = 1 if k == 'L' else -1; elbow = Vector(B['lowerarm01.' + k][0]); o = garment(lambda p, kk: (kk == 'hand' or (kk == 'arm' and (Vector(p) - elbow).dot(Vector(B['wrist.' + k][0]) - elbow) > -.004)) and p[1] * s > 0, thin or .00001, plastic(), 0, 0, 3, 'hand' + k, thick=0)
    im = pictures_(who, k, tone, grime, marks); me = o.data; me.materials.clear(); c0, d, a, n = frame(k); u = me.uv_layers[0]; tips = [(Vector(B[f'finger{f}-3.{k}'][0]), Vector(B[f'finger{f}-3.{k}'][1])) for f in range(1, 6)]
    for i, side in enumerate(('Palm', 'Back')):
        c, h = im[side]; e = np.repeat(np.clip(h * .35 + .55, 0, 1)[..., None], 3, -1); me.materials.append(skin_(f'Skin{who}{k}{side}', c, e))
    for q in me.polygons:
        q.material_index = 1 if q.normal.dot(n) > -.05 else 0
        for l in q.loop_indices: p = me.vertices[me.loops[l].vertex_index].co - c0; u.data[l].uv = (p.dot(a) / SPAN + .5, p.dot(d) / SPAN + .5)
    return o
def skin_(name, c, e):
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; L = t.links.new
    def pic(a, nm, data):
        a = np.clip(a, 0, 1); i = bpy.data.images.new(nm, N, N); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; q = np.ones((N, N, 4), 'f'); q[..., :3] = a[::-1]; i.pixels.foreach_set(q.ravel()); i.file_format = 'JPEG'; i.pack(); x = t.nodes.new('ShaderNodeTexImage'); x.image = i; return x
    L(pic(c, name + 'C', False).outputs[0], b.inputs['Base Color']); bump = t.nodes.new('ShaderNodeBump'); bump.inputs['Distance'].default_value = .0011; bump.inputs['Strength'].default_value = .8; L(pic(e, name + 'H', True).outputs[0], bump.inputs['Height']); L(bump.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = .47; b.inputs['Subsurface Weight'].default_value = .18; b.inputs['Subsurface Radius'].default_value = (1., .32, .16); b.inputs['Subsurface Scale'].default_value = .0035; b.inputs['Coat Weight'].default_value = .05; return m
def crew(who, top, tex, tone, grime=0., marks=False, sleeve=.62, thin=0., hair=(.05, .035, .025)):
    """sleeve: how far down the forearm the sleeve comes, 0 the elbow, 1 the wrist"""
    V, _, B, _ = body(); shirt = cloth('Shirt' + who, top[0], top[1], tex); pants = cloth('Work' + who, (.34, .33, .33), .2, 'denim_fabric' if (ROOT / 'Art/polyhaven/denim_fabric').exists() else 'rough_linen')
    def on_arm(p):
        k = 'L' if p[1] > 0 else 'R'; a, b = Vector(B['lowerarm01.' + k][0]), Vector(B['wrist.' + k][0]); return (Vector(p) - a).dot(b - a) / (b - a).length_squared
    garment(lambda p, k: (k == 'trunk' and p[2] > .87) or (k == 'arm' and on_arm(p) < sleeve) or (k == 'head' and p[2] < 1.435), .012, shirt, .008, 5, 2, 'shirt', fold=(9, 9, 16), tile=.22, thick=.003)
    garment(lambda p, k: k in ('leg', 'trunk') and .1 < p[2] < .985, .012, pants, .006, 5, 1, 'trousers', fold=(9, 9, 13)); T = tree([p for p in parts if p.name.startswith('shirt')])
    for s, k in ((1, 'L'), (-1, 'R')):
        a, b = Vector(B['lowerarm01.' + k][0]), Vector(B['wrist.' + k][0]); d = (b - a).normalized(); c = a.lerp(b, sleeve - .02); u = d.orthogonal().normalized(); w = d.cross(u); ring = []
        for i in range(39): v = u * math.cos(i * math.pi / 18) + w * math.sin(i * math.pi / 18); hit = T.ray_cast(c + v * .12, -v); ring.append((hit[0] if hit[0] and (hit[0] - c).length < .09 else c + v * .046) * 100)
        pipe(ring, .42, cloth('Cuff', (.10, .10, .11), .6, tex) if who == 'Rauf' else shirt, 10, (.12, 10), flat_=3.2); hand(who, k, tone, grime, marks, thin)
    skin = once_('neck', lambda: flat('SkinNeck', tone, .5)); garment(lambda p, k: k == 'head', .001, skin, 0, 0, 1, 'head'); garment(lambda p, k: k == 'head' and (p[2] > 1.585 or p[0] < .02) and p[2] > 1.49, .014, cloth('Hair' + who, tuple(c * 6 for c in hair), .6), .004, 3, 1, 'hair', fold=(30, 30, 12))
    garment(lambda p, k: k == 'foot' or (k == 'leg' and p[2] < .2), .011, cloth('Boot', (.35, .3, .3), .4, 'brown_leather'), .002, 6, 0, 'boots', tile=.16, thick=.004, voxel=.01); o = part('Figure_' + who, sharp=60); skeleton(o)
pieces['CrewRauf'] = lambda: crew('Rauf', ((.16, .40, 1.10), .1), 'rough_linen', (.52, .325, .225), .55, sleeve=.90)
pieces['CrewNigar'] = lambda: crew('Nigar', ((1.45, .52, .17), .1), 'rough_linen', (.68, .455, .345), .0, sleeve=.93, thin=-.0009)
pieces['CrewYou'] = lambda: crew('You', ((.62, .62, .31), .15), 'rough_linen', (.62, .395, .28), .12, True, sleeve=.93)
if __name__ == '__main__': run_film()
