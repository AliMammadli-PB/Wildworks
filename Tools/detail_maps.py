"""The fine relief of rock and soil that a scan has no pixels for when the eye is half a metre away: two seamless pictures, made with Material Maker (MIT).
What is ours in it is the graphs, Art/detail/<name>.ptex: they open in Material Maker as they are. This writes the graphs, has Material Maker draw them (it needs no window
of its own, only a Vulkan driver; Mesa's lavapipe will do) and packs what comes out: red and green the normal (DirectX: green down the picture), blue the height, alpha how rough it is about .5.
    python3 Tools/detail_maps.py --godot <Godot 4.7> --mm <checkout of Material Maker 1.8>     draws both into Art/detail/<name>.png
    python3 Tools/detail_maps.py --graphs                                                      only writes the graphs
    python3 Tools/detail_maps.py --cliff <folder with dark_rock_02_{diff,nor_gl,arm}_2k.jpg>   packs Poly Haven's scan (CC0) for the shore's cliffs into Art/detail/cliff.png
Needs numpy and pillow. Tools/detail_import.py takes the pictures into the project."""
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path

ART = Path(__file__).resolve().parents[1] / 'Art/detail'
N = 2048
SIZES = dict(rock=(60, 5.), soil=(60, 7.))   # bark wears the rock's grain: fissures drawn for it looked scratched on over the scan's own   # how wide it lies on the thing (cm), and from its lowest to its highest (mm)


class Graph:
    def __init__(self): self.nodes, self.lines = [], []
    def node(self, kind, *inputs, seed=0, **p):
        name = f'{kind}_{len(self.nodes)}'
        self.nodes.append(dict(name=name, type=kind, parameters=p, seed=seed, node_position=dict(x=260 * (len(self.nodes) % 7), y=190 * (len(self.nodes) // 7))))
        self.wire(inputs, name); return name
    def wire(self, inputs, name):
        for k, i in enumerate(inputs):
            if i is not None: a, port = i if isinstance(i, tuple) else (i, 0); self.lines.append({'from': a, 'from_port': port, 'to': name, 'to_port': k})
    def code(self, label, text, *inputs):
        """A shader node of our own: text is GLSL in which a, b, c ... are the inputs, and gives one number."""
        name = f'{label}_{len(self.nodes)}'; ins = 'abcdefgh'[:len(inputs)]
        for k in ins: text = text.replace(f'@{k}', f'${k}($uv)')
        self.nodes.append(dict(name=name, type='shader', parameters={}, node_position=dict(x=260 * (len(self.nodes) % 7), y=190 * (len(self.nodes) // 7)), shader_model=dict(
            code='', instance='', name=label, parameters=[], inputs=[dict(name=k, label=k, type='f', default='0.0') for k in ins], outputs=[dict(f=text, type='f')], **{'global': ''})))
        self.wire(inputs, name); return name
    def out(self, name, high, rough):
        # eight bits make steps in a normal: the height goes out in two pictures, its coarse and its fine part (asked for EXR in a file, Material Maker 1.8 writes PNG all the same)
        for what, n in (('h', self.code('coarse', 'floor(clamp(@a,0.0,1.0)*255.0)/255.0', high)), ('l', self.code('fine', 'fract(clamp(@a,0.0,1.0)*255.0)', high)), ('r', rough)): self.node('export', n, size=11, format=0, suffix=f'{name}_{what}')
        self.node('material', None, None, rough, resolution=1, size=11)   # Material Maker only draws a graph that has a material in it
        ART.mkdir(parents=True, exist_ok=True)
        (ART / f'{name}.ptex').write_text(json.dumps(dict(connections=self.lines, label='Graph', name=name, node_position=dict(x=0, y=0), nodes=self.nodes, parameters={}, seed=0, type='graph'), indent=1))

PERLIN, SIMPLEX, CELL = 1, 2, 3
def noise(g, kind, x, y, octaves, keep, seed, folds=0): return g.node('fbm4', noise=kind, scale_x=x, scale_y=y, folds=folds, iterations=octaves, persistence=keep, lacunarity=2., offset=0., seed=seed)
def cells(g, x, y, seed): return g.node('voronoi2', scale_x=x, scale_y=y, stretch_x=1., stretch_y=1., intensity=1., randomness=1., seed=seed)   # 0: how far to the heart, 1: how far to the rim
def bent(g, what, by, much): return g.node('warp2', what, by, mode=0, amount=much)

def rock():
    g = Graph()
    swell, broken = noise(g, PERLIN, 9, 9, 7, .58, .11), g.node('shard_fbm', sharp=.6, sx=10, sy=10, folds=0, iter=6, per=.58, off=0, seed=.23)
    fine, coarse, grit = cells(g, 150, 150, .31), cells(g, 64, 64, .37), noise(g, PERLIN, 95, 95, 3, .5, .43)
    pits, where, sort = noise(g, PERLIN, 26, 26, 4, .62, .57), noise(g, PERLIN, 5, 5, 3, .5, .61), noise(g, PERLIN, 11, 11, 3, .55, .67)
    crack, hair = (bent(g, (cells(g, n, n, s), 1), noise(g, PERLIN, 8, 8, 4, .5, s + .02), .0011) for n, s in ((4, .71), (9, .83)))
    # one size of grain all over reads as leather: it comes in two sizes and in patches, and goes where the stone is worn
    grain = g.code('grain', 'mix((1.0-clamp(@a*1.3,0.0,1.0))*.07,(1.0-clamp(@b*1.3,0.0,1.0))*.10,smoothstep(.48,.62,@c))*smoothstep(.38,.62,@d)+@e*.10*smoothstep(.34,.60,@d)', (fine, 0), (coarse, 0), sort, where, grit)
    high = g.code('stone', '(@a*.30+@b*.48+@c-smoothstep(.60,.80,@d)*.15-(1.0-smoothstep(0.0,.022,@e))*smoothstep(.46,.58,@f)*.06-(1.0-smoothstep(0.0,.030,@g))*smoothstep(.56,.66,@h)*.025)',
                  swell, broken, grain, pits, crack, where, hair, sort)
    # what it is made of: pale and rough grains, a few dark and smooth ones. The materials let the same picture move the colour
    big, small = cells(g, 170, 170, .41), cells(g, 330, 330, .53); sort1, sort2 = noise(g, PERLIN, 90, 90, 1, .5, .17), noise(g, PERLIN, 170, 170, 1, .5, .29)
    speck = lambda v, d: f'((1.0-smoothstep(.22,.38,{v}))*.28-smoothstep(.64,.80,{v})*.36)*(1.0-smoothstep(.10,.55,{d}))'
    rough = g.code('minerals', f'clamp(.5+(@a-.5)*.35+(@b-.5)*.4+{speck("@c", "@d")}+{speck("@e", "@f")}*.7,0.0,1.0)', swell, grit, sort1, (big, 0), sort2, (small, 0))
    g.out('rock', high, rough)
def soil():
    g = Graph(); push = noise(g, PERLIN, 24, 24, 3, .5, .13)
    big, mid, small = (bent(g, (cells(g, n, n, s), 1), push, much) for n, s, much in ((15, .19, .0005), (38, .29, .00022), (92, .37, .0001)))
    lie, some, fine = noise(g, PERLIN, 7, 7, 5, .5, .41), noise(g, PERLIN, 21, 21, 3, .5, .47), noise(g, PERLIN, 80, 80, 3, .5, .53)
    thread = g.node('scratches2', length=.16, width=.22, layers=14, waviness=.55, angle=20., randomness=1., seed=.59)
    clod = lambda k, r: f'sqrt(clamp({k}/{r},0.0,1.0))'   # round on top, steep at the rim
    high = g.code('crumbs', f'(@d*.46+{clod("@a", ".40")}*smoothstep(.46,.60,@e)*.20+{clod("@b", ".36")}*smoothstep(.36,.56,@d)*.13+{clod("@c", ".36")}*smoothstep(.35,.6,@f)*.06+@f*.13+smoothstep(.05,.55,@g)*.06)', big, mid, small, lie, some, fine, thread)
    rough = g.code('rough', 'clamp(.55+(@a-.5)*.6-smoothstep(.05,.55,@b)*.15,0.0,1.0)', fine, thread)
    g.out('soil', high, rough)
KINDS = dict(rock=rock, soil=soil)


def pack(name, at):
    import numpy as np
    from PIL import Image
    read = lambda what: np.asarray(Image.open(at / f'{name}_{what}.png').convert('RGB'))[..., 0].astype(np.float32) / 255
    h, r = read('h') + read('l') / 255, read('r'); assert h.shape == (N, N), h.shape
    assert h.std() > .01 and (h >= 1).mean() < .001 and (h <= 0).mean() < .001, f'{name}: empty or cut off ({h.min():.2f} to {h.max():.2f})'
    f = np.fft.fftfreq(N); low = np.fft.ifft2(np.fft.fft2(h) * np.exp(-2 * (np.pi * .11 * N) ** 2 * (f[:, None] ** 2 + f[None] ** 2))).real.astype(np.float32)
    h = h - low   # nothing larger than a hand: laid side by side it would show the repeat
    lo, hi = np.percentile(h, (.3, 99.7)); h = (h - lo) / (hi - lo)
    wide, deep = SIZES[name]; k = deep / (wide * 10 / N) / 2; gx, gy = ((np.roll(h, -1, a) - np.roll(h, 1, a)) * k for a in (1, 0))
    z = 1 / np.sqrt(gx * gx + gy * gy + 1); r = r - r.mean() + .5
    Image.fromarray((np.clip(np.dstack([.5 - gx * z / 2, .5 - gy * z / 2, h - h.mean() + .5, r]), 0, 1) * 255 + .5).astype(np.uint8)).save(ART / f'{name}.png')
    print(f'{name}: {wide} cm wide, {deep} mm deep, leans {np.degrees(np.arccos(z)).mean():.0f} degrees on average, at most {np.degrees(np.arccos(z.min())):.0f}')

CRACKS = (((-30, 556, 26), (100, 545, 40), (150, 478, 48), (250, 448, 38), (320, 405, 34), (415, 392, 34), (455, 350, 34), (545, 340, 34)), ((545, 340, 34), (550, 280, 40), (530, 210, 75), (575, 150, 70), (690, 130, 48)), ((565, 150, 40), (572, 40, 24)),
          ((720, 962, 26), (850, 945, 28), (960, 925, 28), (1050, 893, 34), (1085, 870, 34), (1130, 800, 34), (1150, 720, 40), (1165, 640, 34)), ((590, 685, 24), (625, 800, 28)), ((98, 285, 24), (130, 385, 20)))   # the large ones of dark_rock_02 on 1024: x, y, how wide
def cliff(at):
    """2 m of a scanned cliff: red and green the normal (DirectX), blue how light against its middle (.5), alpha how rusty (.5). The colour itself stays the model's own."""
    import numpy as np
    from PIL import Image
    c, n = (np.asarray(Image.open(Path(at) / f'dark_rock_02_{k}_2k.jpg').convert('RGB')).astype(np.float32) / 255 for k in ('diff', 'nor_gl'))
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); light = c @ np.array([.3, .6, .1], np.float32); warm = np.log2((c[..., 0] + 1e-3) / (c[..., 2] + 1e-3)); f = np.fft.fftfreq(N)
    low = lambda x: np.fft.ifft2(np.fft.fft2(x) * np.exp(-2 * (np.pi * .16 * N) ** 2 * (f[:, None] ** 2 + f[None] ** 2))).real
    light = light / low(light); warm = warm - low(warm)   # nothing slower than a yard, or its two metres would show again and again
    n[..., 1] = 1 - n[..., 1]; n[..., :2] -= n[..., :2].mean((0, 1)) - .5
    a = np.clip(np.dstack([n[..., :2], light / light.mean() / 2, .5 + warm / 2]), 0, 1); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(ART / 'cliff.png')
    # and once more for the farther eye, half as large and without its large stepped cracks: six of the same in one view were seen at once.
    # Each is covered with what lies beside it at the same height, so that the beds run on level
    from PIL import ImageDraw, ImageFilter
    M = 1024; a = a.reshape(M, 2, M, 2, 4).mean((1, 3)); out = a.copy(); every = np.zeros((M, M), np.float32); masks = []
    for way in CRACKS:
        im = Image.new('L', (3 * M, 3 * M)); d = ImageDraw.Draw(im)
        for (x, y, r), (X, Y, R) in zip(way, way[1:]):
            for t in np.linspace(0, 1, 40): u, v, w = x + (X - x) * t + M, y + (Y - y) * t + M, r + (R - r) * t; d.ellipse((u - w, v - w, u + w, v + w), fill=255)
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255; m = m.reshape(3, M, 3, M).max((0, 2)); masks.append(m); every = np.maximum(every, m)
    for m in masks:
        rim = (m > .05) & (m < .6); cost = {s: 4 * (np.roll(every, s, 1) * m).sum() / m.sum() + np.abs(np.roll(a, s, 1) - a)[rim].mean() * 6 for s in range(120, M - 119, 8)}; s = min(cost, key=cost.get)
        out += (np.roll(a, s, 1) - out) * m[..., None]; print(f'a crack covered from {s} px beside it, {100 * (np.roll(every, s, 1) * m).sum() / m.sum():.0f} % of that is a crack too')
    out[..., 2] = np.where(out[..., 2] > .5, .5 + .15 * np.tanh((out[..., 2] - .5) / .15), out[..., 2])   # nor its few white spots
    out[..., :2] -= out[..., :2].mean((0, 1)) - .5; Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).save(ART / 'cliff_far.png')


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--godot'); p.add_argument('--mm'); p.add_argument('--graphs', action='store_true'); p.add_argument('--cliff'); p.add_argument('names', nargs='*'); a = p.parse_args()
    if a.cliff: sys.exit(cliff(a.cliff))
    names = a.names or list(KINDS)
    for n in names: KINDS[n]()
    if not a.graphs:
        assert a.godot and a.mm, '--godot and --mm, or --graphs'
        with tempfile.TemporaryDirectory() as t:
            run = [a.godot, '--path', a.mm, '--audio-driver', 'Dummy', '--export-material', '-t', 'Unreal/Unreal Engine 5', '-o', t, '--size', str(N), *(str(ART / f'{n}.ptex') for n in [names[0], *names])]   # the first is drawn before its device stands and comes out empty: once more
            if sys.platform == 'linux' and not os.environ.get('DISPLAY'): run = ['xvfb-run', '-a', *run]
            log = subprocess.run(run, capture_output=True, text=True, timeout=900); missing = [n for n in names if not all((Path(t) / f'{n}_{w}.png').exists() for w in 'hlr')]
            if missing: sys.exit(f'{log.stdout[-3000:]}\n{log.stderr[-3000:]}\nnot drawn: {missing}; there is {os.listdir(t)}')
            for n in names: pack(n, Path(t))
