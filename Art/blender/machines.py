"""The machines of Art/blender/factory.py in steel that was photographed: paint, rust and dirt at their true size instead of a drawn skin, edges that catch
the light, and the ones that were too low or did not show what they do, made anew.
  blender -b -P Art/blender/machines.py [-- names]     after Tools/fetch_polyhaven.py
Writes Art/genesis/machines/Machines.glb (all of them in one file, so that they share one set of surfaces) and an icon of each; with names, only a look: /tmp/machines.
Names, measures and the places of moving parts are those of factory.py, but for: Refinery 6.4 m, Tower 22 m (its wires meet at z 2140, was 905)."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import factory, kit            # these empty the scene, and found.py does so once more: what they made of surfaces is put in anew below
from power import *
from power import turned
import found
from island import cloud, big, save, MADE, photo
pieces.clear(); kit.sc = factory.sc = found.sc
OUT = found.ROOT / 'Art/genesis/machines' if not found.only else Path('/tmp/machines'); OUT.mkdir(parents=True, exist_ok=True)

# ---- one set of surfaces
def paint_(name, color, worn=.12, **kw): return rusty('Kit' + name, color, worn, 2048, **kw)
def raw(name, color, rough=(.28, .55)): # bare metal, rubbed and a little stained
    n = 1024; f = big(cloud(512, 1.4, (1, 1), 8), n); g = big(cloud(512, .8, (.15, 5), 9), n); a = np.array(color, 'f') * (.78 + .22 * f + .12 * (g - .5))[..., None]; r = rough[0] + (rough[1] - rough[0]) * (.6 * f + .4 * g); nm = photo('rusty_metal_04', 'nor_gl', n) * .35 + np.array([.5, .5, 1.], 'f') * .65
    return surface(name, picture(save(a, f'Kit{name}_c.jpg')), picture(save(nm, f'Kit{name}_n.jpg'), data=True), picture(save(np.repeat(r[..., None], 3, -1), f'Kit{name}_r.jpg'), data=True), metal=.9)
def cloth_(name, color, k): # rubber, plastic: matt, dusty
    n = 1024; f = big(cloud(512, 1.3, (1, 1), 12), n)[..., None]; a = np.array(color, 'f') * (.8 + .4 * f) + .035 * np.clip(f - .55, 0, 1); return surface(name, picture(save(a, f'Kit{name}_c.jpg')), None, None, k=k)
from factory import B, C, R, P, bolts, louvre, gauge, skid, mouth, spout, cabinet
from factory import flange as flange_
SOFT_ = dict(yellow=lambda: paint_('Yellow', (188, 138, 38)), green=lambda: paint_('Green', (66, 92, 74)), blue=lambda: paint_('Blue', (50, 84, 108)), grey=lambda: paint_('Grey', (128, 132, 130), .10), white=lambda: paint_('White', (196, 192, 178), .03), dark=lambda: paint_('Dark', (56, 59, 60), .16), red=lambda: paint_('Red', (142, 40, 30), .10),
    steel=lambda: raw('SteelRaw', (.50, .50, .48)), shaft=lambda: raw('SteelBright', (.66, .66, .65), (.12, .3)), rusty=lambda: paint_('Rusty', (92, 62, 48), .8), copper=lambda: raw('CopperRaw', (.66, .34, .20)), gold=lambda: raw('BrassRaw', (.66, .50, .24)), rubber=lambda: cloth_('RubberBlack', (.075, .075, .078), .85), black=lambda: cloth_('PlasticBlack', (.07, .072, .075), .5), plastic=lambda: cloth_('PlasticGrey', (.55, .56, .55), .5),
    ceramic=brown, wafer=lambda: flat('Wafer', (.10, .13, .22), .12, .8), pcb=lambda: flat('Board', (.012, .10, .045), .4), beton=lambda: ph('concrete_floor_02'), deck=lambda: ph('concrete_floor_02'), girder=lambda: paint_('Green', (66, 92, 74)), plank=lambda: wood('Beam'), wood=lambda: wood('Beam'), bark=lambda: ph('bark_brown_02'), cut=lambda: acg('TreeEnd001'), straw=lambda: ph('bark_brown_02', (1.6, 1.4, 1.0)), needles=lambda: flat('Needles', (.022, .055, .018), .7), leafy=lambda: flat('Leafy', (.05, .11, .02), .7),
    coal=lambda: cloth_('CoalBlack', (.10, .10, .105), .5), stone=lambda: ph('castle_wall_slates'), boards=lambda: wood('Board'), beam=lambda: wood('Beam'), gravel=lambda: ph('castle_wall_slates'),
    linen=lambda: ph('rough_linen'), cloth=lambda: ph('rough_linen', (.9, .35, .22)), char=lambda: cloth_('CoalBlack', (.10, .10, .105), .5), iron=lambda: raw('SteelRaw', (.50, .50, .48)), oil=lambda: flat('OilFilm', (.004, .004, .004), .06), rope=lambda: acg('Rope001'))
class Shelf(dict): # a surface is made when the first part asks for it
    def __missing__(self, k): self[k] = v = once('kit:' + k, SOFT_[k]); return v
kit.M = factory.M = S = Shelf()
def lit(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength; return m
factory.screen, factory.amber, factory.lamp = lit('GX_Screen', (.08, .55, .42), 2.5), lit('GX_Amber', (1., .36, .06), 3.), lit('GX_Signal', (.4, .4, .4), .2); kit.glow, kit.fire = lit('GX_LampGlow', (1., .56, .2), 6.), lit('GX_Fire', (1., .32, .06), 4.); factory.glow, factory.fire = kit.glow, kit.fire; molten = lambda: once('molten', lambda: lit('GX_Fire', (1., .30, .05), 5.))
_tube = kit.tube
def tube(at, r, h, mat, n=32, top=None, rot=(0, 0, 0)): # remembers its axis, so that its picture goes round it
    o = _tube(at, r, h, mat, n, top, rot); from mathutils import Euler; a = Euler(rot).to_matrix() @ Vector((0, 0, 1)); o['axis'] = list(a); o['mid'] = [v * .01 for v in at]; return o
kit.tube = factory.tube = tube
def wrap(o, T=2.5): # the picture at its true size: round what is round, flat on what is flat
    me = o.data; uv = (me.uv_layers.active or me.uv_layers.new(name='UVMap')).data; j, k = random.random(), random.random(); ax = Vector(o['axis']) if 'axis' in o else None
    if ax: mid = Vector(o['mid']); u = ax.orthogonal().normalized(); v = ax.cross(u)
    for p in me.polygons:
        n = p.normal; q = [me.vertices[me.loops[i].vertex_index].co for i in p.loop_indices]
        if ax and abs(n.dot(ax)) < .8:
            c = p.center - mid; a0 = math.atan2(c.dot(v), c.dot(u)); r = max((w - mid - ax * (w - mid).dot(ax)).length for w in q)
            for i, w in zip(p.loop_indices, q): d = w - mid; a = math.atan2(d.dot(v), d.dot(u)); a += 2 * pi * round((a0 - a) / 2 / pi); uv[i].uv = (j + a * r / T, k + d.dot(ax) / T)
        else:
            m = max(range(3), key=lambda i: abs(n[i]))
            for i, w in zip(p.loop_indices, q): x = ((w.y, w.z), (w.x, w.z), (w.x, w.y))[m]; uv[i].uv = (j + x[0] / T, k + x[1] / T)
def take(): # from the factory's hands into ours
    for o in kit.parts:
        o.data.materials.append(None) if not o.data.materials else None
        if len(kit.parts) > 40 and len(o.data.polygons) > 1000: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .16; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
        wrap(o); bpy.context.view_layer.objects.active = o; w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; bpy.ops.object.modifier_apply(modifier='w'); parts.append(o)
    kit.parts.clear()
NEW = {}
def anew(name): return lambda f: NEW.setdefault(name, f)

# ---- made anew, or with something added
def old(name): factory.pieces[name][0]()
def lumps(at, spread, n, size, mat): # coal, ore: broken pieces in a heap
    for i in range(n):
        a, r = rnd(0, 6.28), math.sqrt(random.random()); o = kit.stone((at[0] + cos(a) * spread[0] * r, at[1] + sin(a) * spread[1] * r, at[2] + spread[2] * (1 - r)), size * rnd(.7, 1.3), .8, mat); q = kit.parts[-1]
        d = q.modifiers.new('d', 'DECIMATE'); d.ratio = .06; bpy.context.view_layer.objects.active = q; bpy.ops.object.modifier_apply(modifier='d'); q.data.polygons.foreach_set('use_smooth', [False] * len(q.data.polygons))
@anew('CoalGen')
def f():
    old('CoalGen')   # and a bunker of coal over its fire door
    for s in (-1, 1): B(-50, -8 + s * 30, 132, 34, 3, 44, 'dark', .6); 
    B(-66, -8, 132, 3, 60, 44, 'dark', .6); B(-34 + .5, -8, 128, 3, 60, 36, 'dark', .6); B(-50, -8, 112, 34, 60, 3, 'dark', .4); lumps((-50, -8, 142), (13, 25, 12), 46, 5., 'coal')
@anew('Smelter')
def f():
    old('Smelter'); B(57, 0, 66, 34, 11, 1.4, molten(), .3)   # the metal as it runs out, and light in the seam of the lid
    for s in (-1, 1): B(57, s * 8, 67, 34, 3.4, 7, 'steel', .5)
    R(0, 0, 110.5, 50.6, 1.1, molten())
@anew('Tower')
def f(): # 22 m of lattice for the long lines
    H, a0, a1 = 2200, 118, 26; w = lambda h: a1 + (a0 - a1) * max(0, 1 - h / 1500) ** 1.15; z = [20]
    while z[-1] < H - 60: z.append(min(H, z[-1] + max(78, w(z[-1]) * 1.55)))
    z[-1] = H; L = lambda a, b, r: angle_iron(a, b, r)
    for a in (-1, 1):
        for c in (-1, 1): B(a * a0, c * a0, 6, 52, 52, 44, 'beton', 2.4); bolts(a * a0, c * a0, 29, 15, 4, 'z', 2); [L((a * w(p), c * w(p), p), (a * w(q), c * w(q), q), 9 if p < 1500 else 6.5) for p, q in zip(z, z[1:])]
    for p, q in zip(z, z[1:]):
        for s in (-1, 1):
            for x in (0, 1):
                g = lambda u, h: (u * w(h), s * w(h), h) if x else (s * w(h), u * w(h), h); L(g(-1, p), g(1, q), 4); L(g(1, p), g(-1, q), 4); L(g(-1, q), g(1, q), 4.4)
    for h, r in ((1640, 330), (1890, 270), (2120, 210)): # arms, and strings of glass under their ends
        for s in (-1, 1):
            tip = (0, s * r, h + 10)
            for x in (-1, 1): L((x * w(h), s * w(h), h), tip, 5); L((x * w(h + 62), s * w(h + 62), h + 62), tip, 4)
            for t in (.33, .66): p = [tuple(v0 + (v1 - v0) * t for v0, v1 in zip((x * w(h + k), s * w(h + k), h + k), tip)) for x in (-1, 1) for k in (0, 62)]; L(p[0], p[1], 3); L(p[2], p[3], 3); L(p[0], p[2], 3); L(p[1], p[3], 3); L(p[0], p[3], 3)
            for i in range(9): C(0, s * r, h - 6 - 8 * i, 9, 3.4, 'ceramic', 'z', 18, 3.4)
            P([(0, s * r, h + 8), (0, s * r, h - 82)], 1.2, 'steel', 0, 2); B(0, s * r, h - 84, 26, 4, 6, 'steel', .6)
    C(0, 0, H + 40, 3, 90, 'steel'); C(0, 0, 2140, 6, 10, 'ceramic')
    for i in range(52): s = 1 if i % 2 else -1; h = 260 + i * 36; P([(w(h) + 1, w(h), h), (w(h) + 14, w(h) + (6 if s > 0 else -6), h)], 1, 'steel', 0, 1)
    B(a0 - 14, 0, 210, 2, 60, 40, 'yellow', .4); B(a0 - 12.6, 0, 210, .8, 6, 26, 'black', 0, (.5, 0, 0)); [L((w(200) - 2, s * w(200), h), (w(200) - 2, -s * w(200), h), 3) for s in (1,) for h in (196, 224)]
def angle_iron(a, b, w): # an L of steel from a to b
    a, b = Vector((a[0], -a[1], a[2])), Vector((b[0], -b[1], b[2])); d = b - a; q = d.to_track_quat('Z', 'Y'); t = max(.5, w * .1)
    for x, y, sx, sy in ((w / 2, t / 2, w, t), (t / 2, w / 2, t, w)):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (sx * .01, sy * .01, d.length * .01); o.location = (a + d / 2 + q @ Vector((x - w / 2, y - w / 2, 0))) * .01; o.rotation_euler = q.to_euler(); kit.keep(o, 'steel', False)
@anew('Refinery')
def f(): # two columns, their condensers and drums on one base; stairs, a deck with a rail half way up, a flare pipe
    skid(134, 134, 12); tall, low = (-24, -22), (34, 30)
    C(*tall, 30, 30, 36, 'dark', n=40, top=25); C(*tall, 330, 25, 566, 'white', n=48, bev=3); C(*tall, 624, 25, 22, 'white', n=48, top=9, bev=2); C(*low, 26, 24, 28, 'dark', n=36, top=19); C(*low, 200, 19, 322, 'grey', n=40, bev=3); C(*low, 370, 19, 18, 'grey', n=40, top=7)
    for h in (48, 130, 212, 294, 376, 458, 540, 612): R(*tall, h, 25.4, 1.5, 'steel')
    for h in (40, 120, 200, 280, 358): R(*low, h, 19.4, 1.3, 'steel')
    for x, y, h, r in ((*tall, 316, 58), (*low, 262, 44)): # decks with a rail
        C(x, y, h, r, 3, 'dark', n=36); [P([(x + cos(a) * (r - 2), y + sin(a) * (r - 2), h), (x + cos(a) * (r - 2), y + sin(a) * (r - 2), h + 96)], 1.5, 'yellow', 0, 2) for a in [i * pi / 5 for i in range(10)]]; [R(x, y, h + k, r - 2, 1.4, 'yellow') for k in (48, 96)]; R(x, y, h + 6, r - 1, 1.2, 'yellow'); [B(x + cos(a) * r * .62, y + sin(a) * r * .62, h - 13, r * .6, 3, 24, 'dark', .4, (0, 0, a)) for a in [i * pi / 2 + .4 for i in range(4)]]
    C(-6, 58, 34, 15, 104, 'grey', 'x', 40, bev=4); [B(x, 58, 17, 7, 26, 14, 'dark', .6) for x in (-42, 30)]; C(46, -40, 48, 17, 72, 'blue', n=40, bev=5); [R(46, -40, h, 17.3, 1.1, 'steel') for h in (24, 72)]
    P([(-24, -22, 634), (-24, -22, 664), (20, -22, 664), (34, 0, 600), (34, 30, 480), (34, 30, 378)], 5, 'steel', 22); P([(0, -22, 470), (12, -22, 470), (12, 30, 440), (12, 30, 300), (18, 30, 300)], 4, 'steel', 14); P([(0, -28, 250), (46, -28, 250), (46, -40, 200), (46, -40, 82)], 4.4, 'steel', 14); P([(0, -18, 120), (8, 0, 120), (8, 58, 90), (8, 58, 48)], 3.6, 'copper', 12)
    P([(-46, -34, 40), (-58, -46, 40), (-58, -46, 700)], 4.4, 'rusty', 12); C(-58, -46, 712, 7, 26, 'rusty', top=5); [B(-50, -40, h, 22, 4, 4, 'dark', .4, (0, 0, .6)) for h in (200, 400, 560)]
    spout(-1); spout(1); P([(50, 0, 62), (34, 0, 62), (34, 14, 62)], 7, 'steel', 8); P([(-50, 0, 62), (-34, 0, 62), (-30, -8, 62)], 7, 'steel', 6)
    for i in range(52): h = 24 + i * 11.4; (abs(h - 316) > 6) and P([(-55, -30, h), (-55, -14, h)], .9, 'yellow', 0, 2)
    for y in (-30, -14): P([(-55, y, 14), (-55, y, 412), (-49, y, 420), (-49, y, 612)], 1.4, 'yellow', 3, 2)
    for h in (180, 230, 280, 440, 490, 540, 590): P([(-55, -30, h), (-76, -38, h), (-84, -22, h), (-76, -6, h), (-55, -14, h)], 1., 'yellow', 12, 2)
    for a in (-38, -22, -6): P([({-38: -76, -22: -84, -6: -76}[a], a, 180), ({-38: -76, -22: -84, -6: -76}[a], a, 280)], .9, 'yellow', 0, 2)
    gauge(34, 9, 150, 'y', -1); gauge(46, -58, 60, 'y', -1); C(12, 30, 380, 7, 2, 'red', 'y', 24); C(24, -28, 262, 7, 2, 'red', 'z', 24); cabinet(-6, 40, 92, 34, 14, 46, 'grey', 1)

LIST = 'Assembler Beam BeltLeg BeltSeg Bio Booster CoalGen Column Drill DronePort Drone Blades Forester Grab FuelGen Fusion Miner OilRig Plug Press Pump Refinery Rotor Server Smelter Sorter Switch Synth Tank Tower Windmill Motor Gear Filter Plate'.split()
def go():
    for name in LIST:
        if found.only and name not in found.only: continue
        random.seed(sum(map(ord, name))); noise.seed_set(5); (NEW.get(name) or factory.pieces[name][0])(); take(); gather(name)
def gather(name): # as found.finish, but kept for one file
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]; len(parts) > 1 and bpy.ops.object.join(); o = bpy.context.object; parts.clear(); o.name = o.data.name = 'GX_' + name
    used = [s.material for s in o.material_slots]; order = list(dict.fromkeys(used)); idx = [order.index(used[p.material_index]) for p in o.data.polygons]; o.data.materials.clear(); [o.data.materials.append(m) for m in order]; o.data.polygons.foreach_set('material_index', idx); [o.data.uv_layers.remove(u) for u in o.data.uv_layers[1:]]
    [o.data.attributes.remove(a) for a in [a for a in o.data.attributes if a.name == 'grain']]
    b = [Vector(c) * 100 for c in o.bound_box]; lo, hi = ([f(p[i] for p in b) for i in range(3)] for f in (min, max)); print(f'WW {name}: {sum(len(p.vertices) - 2 for p in o.data.polygons)} triangles, {" x ".join(f"{hi[i] - lo[i]:.0f}" for i in range(3))} cm, foot {lo[2]:.0f}, {len(order)} surfaces', flush=True)
    kit.done.append(o); sc.collection.objects.unlink(o)   # away from under the feet of the next one
def send(o, path): bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='JPEG', export_jpeg_quality=90)

if __name__ == '__main__':
    go(); [sc.collection.objects.link(o) for o in kit.done]
    if found.only: # each apart, to look at
        for o in kit.done: bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); send(o, OUT / f'GX_{o.name[3:]}.glb')
    else:
        [(o.select_set(True), setattr(o, 'hide_render', True)) for o in kit.done]; send(None, OUT / 'Machines.glb'); kit.SHOWN.update(Windmill={'Rotor': (62, 0, 742)}, Miner={'Drill': (0, 0, 120)}, OilRig={'Beam': (0, 0, 252)}, Forester={'Grab': (-46, -34, 197)}); kit.icons(OUT, skip=('Blades', 'Column', 'BeltLeg', 'Plug', 'Rotor', 'Drill', 'Beam', 'Grab', 'BeltSeg'))
