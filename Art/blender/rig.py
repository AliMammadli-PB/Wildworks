"""What carries a jumper: webbing with its weave and its sewing, the metal that joins it, the lines. Read by film.py after its own tools (exec), so all of those are here."""
def heights(h, much): nx, ny = -(np.roll(h, -1, 1) - np.roll(h, 1, 1)) * much, -(np.roll(h, 1, 0) - np.roll(h, -1, 0)) * much; nm = np.stack([nx, ny, np.ones_like(nx)], -1); return nm / np.linalg.norm(nm, axis=-1, keepdims=True) * .5 + .5
def webbing(name='Harness', tint=(104, 100, 72), sewn=False):
    """u across the band, v along it, one picture for four widths: a herringbone of thick threads between two bound edges; sewn: with the riggers' zigzag in light thread"""
    def make():
        W, H = 512, 2048; Y, X = np.mgrid[0:H, 0:W].astype('f'); u, v = X / W, Y / W; leg = np.abs((u * 4) % 1 - .5) * 2; rib = np.sin(2 * pi * (v * 22 + leg * 2.6)); warp = np.sin(2 * pi * u * 44); edge = ramp(np.abs(u - .5), .43, .012); body_ = (.5 + .5 * rib) ** .7 * (.75 + .25 * warp); bind = .55 + .45 * np.abs(np.sin(2 * pi * v * 30)); h = body_ * (1 - edge) + bind * edge * 1.15; line_ = ramp(np.abs(np.abs(u - .5) - .27), .012, .006) * .4; h = h - line_
        g = big(cloud(1024, 1.5, seed=21), 2048)[:H, :W]; w = big(cloud(1024, 1.2, seed=22), 2048)[:H, :W]; c = srgb(tint)[None, None] * (.62 + .42 * h + .20 * (g - .5))[..., None]; dirt = (ramp(w, .55, .25) * .30 + ramp(np.abs(u - .5), .40, .10) * .22)[..., None]; c = c * (1 - dirt) + srgb((70, 62, 48)) * dirt
        if sewn:   # rows of zigzag, and a box round them
            z = (v * 5.2) % 1; zig = np.abs(z - .5) * 2; th = np.zeros_like(u)
            for q in (.20, .40, .60, .80): th = np.maximum(th, ramp(np.abs(u - (q - .055 + .11 * zig)), .013, .006))
            th = np.maximum(th, ramp(np.abs(np.abs(u - .5) - .40), .010, .006) * (np.sin(2 * pi * v * 26) > -.3)); knot = .75 + .25 * np.sin(2 * pi * v * 52); c = c * (1 - th)[..., None] + srgb((188, 176, 134)) * (th * knot)[..., None]; h = h * (1 - .7 * th) + 1.5 * th * knot
        n = 'web' + ('sewn' if sewn else '') + name; m = surface(name + ('Sewn' if sewn else ''), picture(save(np.clip(c, 0, 1), n + '_c.jpg')), picture(save(heights(h, 2.2), n + '_n.jpg'), data=True), k=.78); return m
    return once_('web' + name + str(sewn), make)
def braid():
    def make():
        n = 256; Y, X = np.mgrid[0:n, 0:n].astype('f') / n; a, b = np.sin(2 * pi * (X * 4 + Y * 4)), np.sin(2 * pi * (X * 4 - Y * 4)); h = np.maximum(a, b) * .5 + .5; c = srgb((186, 178, 146))[None, None] * (.55 + .5 * h)[..., None]; return surface('Line', picture(save(np.clip(c, 0, 1), 'braid_c.jpg')), picture(save(heights(h, 1.4), 'braid_n.jpg'), data=True), k=.8)
    return once_('braid', make)
def steel(): return once_('rigsteel', lambda: flat('RigSteel', (.40, .39, .37), .34, 1.))
def band(P, w, mat, thick=.28, start=0.):
    """A band through [(point, its outward way)], cm, with round edges; the weave runs along it"""
    P = [(Vector(p), Vector(m).normalized()) for p, m in P]; sec = [(-.5, 0), (-.47, .8), (-.36, 1), (0, 1.06), (.36, 1), (.47, .8), (.5, 0), (.36, -.25), (0, -.3), (-.36, -.25)]; ku = [0, .02, .12, .5, .88, .98, 1, .88, .5, .12]; V, F, uv, L_ = [], [], [], [start]; k = len(sec)
    for i, (p, m) in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0]).normalized(); s = m.cross(d).normalized(); m = d.cross(s); V += [p + s * (x * w) + m * (y * thick) for x, y in sec]; i and L_.append(L_[-1] + (p - P[i - 1][0]).length)
    for i in range(len(P) - 1):
        for a in range(k): b = (a + 1) % k; F.append((i * k + a, i * k + b, i * k + k + b, i * k + k + a)); v0, v1 = L_[i] / (4 * w), L_[i + 1] / (4 * w); uv += [(ku[a], v0), (ku[b], v0), (ku[b], v1), (ku[a], v1)]
    for q in (tuple(range(k))[::-1], tuple(len(V) - k + a for a in range(k))): F.append(q); uv += [(.5, .0)] * k
    o = mesh('band', V, F, mat, uv, True); parts.append(o); return o
def laid(T, pts, w, lift=.0045, n=9, rounds=14):   # a band's way over the clothes, metres in, cm out: drawn tight, never under the cloth
    q = path(*[M(p) for p in pts], n=n); c = [on(T, p / 100, lift) for p in q]; p = [a for a, _ in c]; m = [b for _, b in c]
    for r in range(rounds):
        p = [p[0]] + [(p[i - 1] + p[i] * 2 + p[i + 1]) / 4 for i in range(1, len(p) - 1)] + [p[-1]]; m = [(m[max(i - 1, 0)] + m[i] * 2 + m[min(i + 1, len(m) - 1)]).normalized() for i in range(len(m))]
        for i in range(len(p)):
            d = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); s = m[i].cross(d).normalized(); up = -1.
            for e in (-.45, 0, .45): a = p[i] + s * e * w / 100; f, nn, _, _ = T.find_nearest(a); up = max(up, lift - (a - f).dot(nn if nn.dot(m[i]) >= 0 else m[i]))
            if up > 0: p[i] = p[i] + m[i] * min(up, .012 if r < rounds - 2 else .05)
    return [(a * 100, b) for a, b in zip(p, m)]
def spot(P, k): i = min(len(P) - 2, int(k * (len(P) - 1))); p, m = P[i]; d = (P[i + 1][0] - P[max(0, i - 1)][0]).normalized(); s = m.cross(d).normalized(); return p, s, d, d.cross(s) * -1 if d.cross(s).dot(m) < 0 else d.cross(s)
def ringed(at_, w, h, r, mat=None, corner=.9, rise=0.):   # a frame of round bar, w across the band, h along it
    p, s, d, m = at_; w, h, q = w / 2, h / 2, min(corner, w / 2, h / 2); pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 1.5 * pi)): pts += [(sx * (w - q) + q * cos(a0 + a), sy * (h - q) + q * sin(a0 + a)) for a in [k * pi / 12 for k in range(7)]]
    pts.append(pts[0]); return pipe([p + s * x + d * y + m * rise for x, y in pts], r, mat or steel(), 10, (.1, 20))
def bar(at_, w, y, r, rise=0., mat=None): p, s, d, m = at_; return pipe([p - s * w / 2 + d * y + m * rise, p + s * w / 2 + d * y + m * rise], r, mat or steel(), 10, (.1, 20))
def slide(P, k, w):   # an adapter: a frame with a sliding bar, the band over it and back, its loose end sewn over
    a = spot(P, k); ringed(a, w + 1.7, 4.4, .34, rise=.25); bar(a, w + 1.2, .25, .40, .62); p, s, d, m = a; band([(p + d * t + m * z, m) for t, z in ((-2.0, .34), (-1.2, .60), (-.3, 1.02), (.25, 1.16), (.8, 1.02), (1.7, .56), (3.4, .42), (6.5, .40), (8.6, .46))], w * .98, webbing(), .24)
def dee(at_, w, h, r, rise=.3): p, s, d, m = at_; pts = [(w / 2 * cos(a), h * sin(a)) for a in [k * pi / 16 for k in range(17)]]; return pipe([p + s * x + d * y + m * rise for x, y in [(-w / 2 + .3, 0)] + pts[::-1] + [(w / 2 - .3, 0)] if True] + [p - s * (w / 2 - .3) + m * rise], r, steel(), 10, (.1, 20))
def clasp(at_, w):   # chest: a snap hook on a flat body, a V-ring in its mouth
    p, s, d, m = at_; ringed(at_, w + 1.2, 1.9, .28, rise=.3); q = (p + d * 2.4, s, d, m); rbox(p + d * 2.3 + m * .45, (.1, .1, .1), .02, steel()); pipe([p + d * 1.0 + m * .45, p + d * 2.0 + m * .55], 1.05, steel(), 14, (.1, 20), flat_=.45) ; pipe([p + s * x + d * y + m * .55 for x, y in ((0, 1.9), (.9, 2.3), (1.25, 3.3), (.9, 4.3), (0, 4.75), (-.9, 4.3), (-1.2, 3.5))], .36, steel(), 10, (.1, 20)); pipe([p + s * x + d * y + m * .62 for x, y in ((-1.15, 3.4), (-.75, 2.2))], .26, steel(), 8, (.1, 20)); e = (p + d * 5.4, s, d, m); return ringed(e, w + 1.2, 1.9, .28, rise=.35)
def eyelet(p, m, r=.55): m = Vector(m).normalized(); u = m.orthogonal().normalized(); v = m.cross(u); return pipe([Vector(p) + (u * cos(a) + v * sin(a)) * r for a in [k * 2 * pi / 16 for k in range(17)]], r * .34, once_('brass', lambda: flat('Brass', (.55, .36, .13), .35, 1.)), 8, (.1, 10))
def softened(o, arm_groups=None, mat='GX_Jacket', low=1.12, times=16):
    """The coat's bone weights spread along the cloth: an arm put up drew the seam under it to rags"""
    me = o.data; names = [m.name for m in me.materials]; use = np.zeros(len(me.vertices), bool)
    for p in me.polygons:
        if names[p.material_index].startswith(mat):
            for i in p.vertices: use[i] = me.vertices[i].co.z > low
    W = np.zeros((len(use), len(o.vertex_groups)), 'f')
    for i in np.nonzero(use)[0]:
        for g in me.vertices[i].groups: W[i, g.group] = g.weight
    E = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); E = E[use[E[:, 0]] & use[E[:, 1]]]; deg = np.bincount(E.ravel(), minlength=len(use))[:, None].clip(1)
    for _ in range(times): N = np.zeros_like(W); np.add.at(N, E[:, 0], W[E[:, 1]]); np.add.at(N, E[:, 1], W[E[:, 0]]); W = np.where(deg > 0, W * .4 + .6 * N / deg, W)
    for i in np.nonzero(use)[0]:
        top = np.argsort(-W[i])[:8]; t = W[i, top].sum()
        for g in list(me.vertices[i].groups): o.vertex_groups[g.group].remove([int(i)])
        [o.vertex_groups[int(g)].add([int(i)], float(W[i, g] / t), 'REPLACE') for g in top if W[i, g] > .002]
