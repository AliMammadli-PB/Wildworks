"""The melt in the opened smelter of the film, cut flat a little before its electrodes: white hot at their tips, orange, dark red towards the wall, under a skin of slag that drifts. The game never sees it.
  python Art/blender/melt.py <folder>       needs bpy, numpy, scipy and Pillow
Writes there Film_Melt.glb (the object Melt, same origin as Film_SmelterBig.glb) and melt/0001.jpg to 0192.jpg: its picture in slow swirl, 8 seconds at 24 a second, the end runs into the beginning."""
import sys, bpy, numpy as np
from math import pi, sqrt
from pathlib import Path
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
OUT = Path(sys.argv[-1]); (OUT / 'melt').mkdir(parents=True, exist_ok=True); N = 192
W, FH, TH = 1024, 576, 608; CUT, TOP, LOW, R = -12., 124.4, 52.4, 66.   # the picture: the cut (x, z) above, the surface (x, y) below; centimetres
TIPS = [(17 * np.cos(a), 17 * np.sin(a)) for a in (pi / 2, pi * 7 / 6, pi * 11 / 6)]
rng = np.random.default_rng(3); sm = lambda q, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((q - a) / (b - a), 0, 1))
class Stir: # soft noise that changes with time and comes back to where it began
    def __init__(s, h, w, a):
        fy, fx = np.fft.fftfreq(h)[:, None] * h, np.fft.rfftfreq(w)[None] * w; f = np.hypot(fx, fy); f[0, 0] = 1; s.a = np.fft.rfft2(rng.standard_normal((h, w))) / f ** a; s.a[0, 0] = 0; s.n = rng.integers(-2, 3, s.a.shape); s.h, s.w = h, w; s.d = 1 / np.fft.irfft2(s.a, (h, w)).std()
    def at(s, t): return (np.fft.irfft2(s.a * np.exp(2j * pi * s.n * t), (s.h, s.w)) * s.d).astype('f')
def glow(t): # how hot, 0 to 1, as a colour
    k = [0, .16, .34, .55, .76, 1]; c = np.array([(.012, .006, .005), (.10, .010, .004), (.42, .040, .006), (.95, .20, .016), (1, .46, .07), (1, .84, .46)]); return np.dstack([np.interp(t, k, c[:, i]) for i in range(3)])
def half(z): return np.interp(z, [52.4, 56.4, 66.4, 72.4, 124.4], [20, 49, 64, 66, 66])
x = np.linspace(-R, R, W, dtype='f')[None]; z = np.linspace(TOP, LOW, FH, dtype='f')[:, None]; y = np.linspace(R, CUT, TH, dtype='f')[:, None]
fw = np.sqrt(np.maximum(half(z) ** 2 - CUT ** 2, 1)) - abs(x); fw = np.minimum(fw, z - LOW); tw = R - np.hypot(x, y)
fa, fb, fc, ta, tb, tc = Stir(FH, W, 2.7), Stir(FH, W, 2.7), Stir(FH, W, 2.2), Stir(TH, W, 1.9), Stir(TH, W, 1.9), Stir(TH, W, 1.3)
crust = Stir(FH, W, 1.9).at(0)[:1]; tw_, tz_, td = Stir(TH, W, 2.1), Stir(TH, W, 1.7), Stir(TH, W, 1.6)
def frame(t):
    a, b = fa.at(t), fb.at(t); X, Z = x + 7 * a, z + 7 * b; d = np.min([np.hypot(X - tx, (Z - TOP - 3) * .8) * (1 if ty < 0 else 1.25) for tx, ty in TIPS], 0)
    hot = .92 * np.exp(-(d / 32) ** 1.3) + .33 + .035 * fc.at(t) + .05 * a; hot *= .42 + .58 * sm(fw + 3 * b, 0, 24)
    deep = 2.6 + 1.2 * crust + 2.2 * sm(np.min([abs(x - tx) for tx, ty in TIPS[1:]], 0), 14, 40); skin = sm(TOP - z, deep + 1.4, deep); hot = hot * (1 - skin * sm(np.min([abs(x - tx) for tx, ty in TIPS[1:]], 0), 7, 13) * .86)
    # above: a skin of slag, thick and dull in floes, thin and red between, torn open round the electrodes where it is white hot below
    a, b = ta.at(t), tb.at(t); X, Y = x + 5 * a, y + 5 * b; d = np.min([np.hypot(X - tx, Y - ty) for tx, ty in TIPS], 0); below = .80 * np.exp(-(d / 24) ** 1.4) + .40 + .05 * a
    u, v = tw_.at(t), tz_.at(t); fold = np.exp(-(abs(td.at(t) + .7 * u) / .10) ** 2); thick = sm(tc.at(t) * .55 + .9 * u + .35 * v, -.85, .55) * sm(d + 5 * v, 9, 24)
    top = below * (1 - thick * (.74 + .10 * np.tanh(v))) + .13 * fold * thick * (1 - .6 * sm(d, 25, 50)); top *= .50 + .50 * sm(tw + 3 * b, 0, 16); return glow(np.clip(np.vstack([hot, top]), 0, 1)), np.vstack([np.zeros((FH, W)), thick])
srgb = lambda a: np.where(a < .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - .055)
def save(i): im, _ = frame(i / N); f = OUT / f'melt/{i + 1:04d}.jpg'; Image.fromarray((srgb(im) * 255 + .5).astype('u1')).save(f, quality=92); return f
first = save(0); plate = frame(0)[1][FH:]
# the body: its cut face, its surface with the plates standing a little proud
bpy.ops.wm.read_factory_settings(use_empty=True); V, F, UV = [], [], []
H = FH + TH; nx, nz = 96, 40
def grid(at, uv, m, n):
    o = len(V); [(V.append(at(i / m, j / n)), UV.append(uv(i / m, j / n))) for j in range(n + 1) for i in range(m + 1)]; F.extend((o + j * (m + 1) + i, o + j * (m + 1) + i + 1, o + (j + 1) * (m + 1) + i + 1, o + (j + 1) * (m + 1) + i) for j in range(n) for i in range(m))
def face(u, v): z = LOW + (TOP - LOW) * v; w = sqrt(max(half(z) ** 2 - CUT ** 2, 1)); return ((2 * u - 1) * w, CUT, z)
def over(u, v): y = CUT + (R - .05 - CUT) * v; w = sqrt(max(R * R - y * y, 0)); x = (2 * u - 1) * w; j, i = (R - y) / (R - CUT) * (TH - 1), (x + R) / (2 * R) * (W - 1); return (x, y, TOP + (1.3 * plate[int(j), int(np.clip(i, 0, W - 1))] if v > .01 else 0))
grid(face, lambda u, v: ((face(u, v)[0] + R) / (2 * R), 1 - (TOP - face(u, v)[2]) / (TOP - LOW) * FH / H), nx, nz)
grid(over, lambda u, v: ((over(u, v)[0] + R) / (2 * R), (over(u, v)[1] - CUT) / (R - CUT) * TH / H), 160, 110)
me = bpy.data.meshes.new('Melt'); me.from_pydata([tuple(c * .01 for c in p) for p in V], [], F); lay = me.uv_layers.new(name='UVMap'); [setattr(lay.data[l.index], 'uv', UV[l.vertex_index]) for l in me.loops]
o = bpy.data.objects.new('Melt', me); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new('GX_Melt'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.03, .025, .022, 1); b.inputs['Roughness'].default_value = .55; im = t.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(first)); t.links.new(im.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.; me.materials.append(m)
o.select_set(True); bpy.ops.export_scene.gltf(filepath=str(OUT / 'Film_Melt.glb'), export_format='GLB', use_selection=True, export_yup=True, export_image_format='JPEG')
if '--still' not in sys.argv: [save(i) for i in range(1, N)]
