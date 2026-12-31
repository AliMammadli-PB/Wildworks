"""What lies outside the room of the story's first scene (Art/genesis/room), as in its pictures: a ball of night round it, with the storm's sea and the dead lighthouse painted
from where he sits, and the rain. Needs bpy; the sky is Poly Haven's overcast_soil_puresky (CC0), the lighthouse is the game's own.
  python3 Tools/room_night.py <sky.hdr> <mayak.glb> <scratch folder> [width of the picture of all round, 8192]
  python3 Tools/room_night.py rain     only the rain"""
import bpy, math, random, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
ALONE = sys.argv[1:] == ['rain']; SKY, MAYAK, TMP = map(Path, sys.argv[1:4]) if not ALONE else (None,) * 3; W = int(sys.argv[4]) if len(sys.argv) > 4 else 8192
OUT = Path(__file__).resolve().parents[1] / 'Art/genesis/room'; SEAT = (-.40, -.30, 1.20); D = bpy.data; R = math.radians
SHARP = (-45, 125, -40, 32)   # degrees: from right of the door to left of the window (0 is the door's way, 90 the window's), and from the wet ground up. Elsewhere there are walls
def new(): bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh(name, v, f, mat, uv=None):
    m = D.meshes.new(name); m.from_pydata(v, [], f); m.materials.append(mat); o = D.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    if uv:
        u = m.uv_layers.new(name='UVMap').data
        for p in m.polygons:
            for k, l in enumerate(p.loop_indices): u[l].uv = uv[p.index][k]
    return o
def panorama():
    new(); s = bpy.context.scene; w = D.worlds.new('w'); s.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); N, L = t.nodes.new, t.links.new
    ou, bg, en, hs, gm, mx = N('ShaderNodeOutputWorld'), N('ShaderNodeBackground'), N('ShaderNodeTexEnvironment'), N('ShaderNodeHueSaturation'), N('ShaderNodeGamma'), N('ShaderNodeMix')
    en.image = D.images.load(str(SKY)); hs.inputs['Saturation'].default_value = .2; gm.inputs[1].default_value = 1.7; mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (1, .90, .74, 1)
    L(en.outputs[0], gm.inputs[0]); L(gm.outputs[0], hs.inputs['Color']); L(hs.outputs[0], mx.inputs[6]); L(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = .026; L(bg.outputs[0], ou.inputs[0])
    q = D.materials.new('sea'); q.use_nodes = True; t = q.node_tree; b = t.nodes['Principled BSDF']; N, L = t.nodes.new, t.links.new; b.inputs['IOR'].default_value = 1.33
    at, fr, mc, ro = N('ShaderNodeAttribute'), N('ShaderNodeValToRGB'), N('ShaderNodeMix'), N('ShaderNodeMath'); at.attribute_name = 'foam'; L(at.outputs['Fac'], fr.inputs[0]); fr.color_ramp.elements[0].position, fr.color_ramp.elements[1].position = .02, .35
    mc.data_type = 'RGBA'; mc.inputs[6].default_value, mc.inputs[7].default_value = (.004, .010, .013, 1), (.55, .60, .62, 1); L(fr.outputs[0], mc.inputs[0]); L(mc.outputs[2], b.inputs['Base Color'])
    ro.operation = 'MULTIPLY_ADD'; ro.inputs[1].default_value, ro.inputs[2].default_value = .7, .09; L(fr.outputs[0], ro.inputs[0]); L(ro.outputs[0], b.inputs['Roughness'])
    sea = mesh('sea', [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [(0, 1, 2, 3)], q); m = sea.modifiers.new('o', 'OCEAN'); m.geometry_mode = 'GENERATE'; m.repeat_x = m.repeat_y = 9; m.resolution = m.viewport_resolution = 14
    for k, v in dict(spatial_size=90, size=1, wave_scale=1.9, wind_velocity=17, choppiness=1.15, wave_alignment=.55, wave_direction=R(200), use_normals=False, use_foam=True, foam_coverage=.12, foam_layer_name='foam', random_seed=3, time=4.1).items(): setattr(m, k, v)
    sea.location = (-405, -405, -4.6)
    bpy.ops.import_scene.gltf(filepath=str(MAYAK)); e = D.objects.new('mayak', None); s.collection.objects.link(e)
    for o in bpy.context.selected_objects:
        if not o.parent: o.parent = e
    e.location, e.scale = (18, 215, -5.5), (1.15,) * 3
    rock = D.materials.new('rock'); rock.use_nodes = True; rock.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.045, .043, .04, 1); v, f, r, n = [], [], random.Random(8), 26
    for j in range(8):
        for i in range(n): a = 2 * math.pi * i / n; k = j / 7; rr = (30 - 24 * k) * (1 + .22 * math.sin(a * 3 + 1) + .12 * math.sin(a * 7)) * r.uniform(.88, 1.1); v.append((rr * math.cos(a) * 1.5, rr * math.sin(a), -3 + 7 * k ** .7 * r.uniform(.8, 1.1)))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(7) for i in range(n)] + [tuple(7 * n + i for i in range(n))]; mesh('isle', v, f, rock).location = (18, 215, -7.5)
    c = D.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.clip_end = 2000; o = D.objects.new('c', c); s.collection.objects.link(o); s.camera = o; o.location = SEAT; o.rotation_euler = (R(90), 0, 0)   # its middle is the window's way
    s.render.engine = 'CYCLES'; y = s.cycles; y.device = 'CPU'; y.use_denoising = True; y.max_bounces = 4; y.diffuse_bounces = 1; y.glossy_bounces = 3; y.caustics_reflective = False; y.use_adaptive_sampling = True; y.adaptive_threshold = .03; s.render.threads_mode = 'AUTO'
    s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'
    def shoot(name, w1, spp, part=None):
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w1, w1 // 2, 100; y.samples = spp; s.render.use_border = bool(part); s.render.use_crop_to_border = bool(part)
        if part: s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = part
        s.render.filepath = str(TMP / f'{name}.exr'); bpy.ops.render.render(write_still=True)
    a0, a1, e0, e1 = SHARP; shoot('round', 2048, 48); shoot('sharp', W, 64, (.5 + (90 - a1) / 360, .5 + (90 - a0) / 360, .5 + e0 / 180, .5 + e1 / 180))
def paint():
    import cv2; a0, a1, e0, e1 = SHARP
    def read(name): i = D.images.load(str(TMP / f'{name}.exr')); p = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(p); return p.reshape(i.size[1], i.size[0], 4)[::-1, :, 2::-1]
    far, near = read('round'), read('sharp')
    all_ = cv2.resize(far, (W, W // 2), interpolation=cv2.INTER_CUBIC); x, y = round((.5 + (90 - a1) / 360) * W), round((.5 - e1 / 180) * W / 2); h, w = near.shape[:2]
    k = np.minimum(1, np.minimum(np.minimum.outer(np.arange(h), np.arange(w)), np.minimum.outer(np.arange(h)[::-1], np.arange(w)[::-1])) / 60)[..., None].astype(np.float32); all_[y:y + h, x:x + w] = near * k + all_[y:y + h, x:x + w] * (1 - k)
    top = float(np.percentile(all_, 99.95)); all_ = np.clip(all_ / top, 0, 1); srgb = np.where(all_ < .0031308, all_ * 12.92, 1.055 * all_ ** (1 / 2.4) - .055)
    srgb += (np.random.default_rng(4).random(srgb.shape, np.float32) - .5) / 255; cv2.imwrite(str(TMP / 'night.png'), np.round(np.clip(srgb, 0, 1) * 255).astype(np.uint8)); print('brightest', top); return top   # a dark sky in 8 bits shows its steps without the grain
def models(top):
    new(); s = bpy.context.scene; q = D.materials.new('Night'); q.use_nodes = True; t = q.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1); i = t.nodes.new('ShaderNodeTexImage'); i.image = D.images.load(str(TMP / 'night.png')); i.image.name = 'GX_RoomNight'
    t.links.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = top; nu, nv, far = 96, 48, 150.; v, f, uv = [], [], []
    for j in range(nv + 1):
        for k in range(nu + 1): a, e = R(90 - (k / nu - .5) * 360), R((j / nv - .5) * 180); v.append(tuple(Vector(SEAT) + far * Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))))
    for j in range(nv):
        for k in range(nu): f.append((j * (nu + 1) + k, (j + 1) * (nu + 1) + k, (j + 1) * (nu + 1) + k + 1, j * (nu + 1) + k + 1)); uv.append(((k / nu, j / nv), (k / nu, (j + 1) / nv), ((k + 1) / nu, (j + 1) / nv), ((k + 1) / nu, j / nv)))
    n = mesh('GX_RoomNight', v, f, q, uv); n.data.flip_normals() if n.data.polygons[nu * nv // 2].normal.dot(Vector(SEAT) - n.data.polygons[nu * nv // 2].center) < 0 else None; n.data.shade_smooth(); save(n)
    rain()
    new(); q = D.materials.new('Water'); q.use_nodes = True; q.surface_render_method = 'BLENDED'; q.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .35   # the drop that falls into the bowl
    rings = [(0, -.0026), (.0013, -.0022), (.0022, -.0010), (.0023, .0003), (.0016, .0022), (.0007, .0046), (0, .0066)]; v = [(x * math.cos(k * math.pi / 6), x * math.sin(k * math.pi / 6), z) for x, z in rings for k in range(12)]
    save(mesh('GX_RoomDrop', v, [(j * 12 + k, j * 12 + (k + 1) % 12, j * 12 + 12 + (k + 1) % 12, j * 12 + 12 + k) for j in range(6) for k in range(12)], q))
def rain():   # before the window and before the door, each blown along its wall. One storey of 3.5 m: the game hangs a second one over it and lets both fall
    # It begins where the eaves and the porch end. At night one sees of it what the room's light meets: bright near the pane and the door, lost in the dark farther out. Few are bright and most are faint, as drops are of every size. How bright a streak is stands before the point of its U, across and along it are what comes after and V
    for side, lo, hi, sx, sy, wall in (('A', (-3.5, 2.45), (4.5, 6.5), .3, 0, 1), ('B', (3.85, -2.8), (7.2, 2.8), 0, .3, 0)):
        new(); q = D.materials.new('Rain'); q.use_nodes = True; q.surface_render_method = 'BLENDED'; b = q.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.75, .85, 1, 1); b.inputs['Alpha'].default_value = .25; r, v, f, uv = random.Random(ord(side)), [], [], []
        for _ in range(5200):
            far = r.random() ** 1.6; at = [r.uniform(lo[k], hi[k]) for k in (0, 1)]; at[wall] = lo[wall] + far * (hi[wall] - lo[wall]); x, y = at; z, long, a, wide = r.uniform(0, 3.5), r.uniform(.16, .34), r.uniform(-.6, .6) + (0 if wall else math.pi / 2), r.uniform(.0022, .0042) * (1 + far)   # turned to the room, more or less
            dx, dy, n = wide * math.cos(a), wide * math.sin(a), len(v); lit = max(1, min(15, round(15 * (.2 + .8 * r.random() ** 1.7) / (1 + (far * (hi[wall] - lo[wall]) / 1.9) ** 2))))
            v += [(x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx + sx * long, y + dy + sy * long, z - long), (x - dx + sx * long, y - dy + sy * long, z - long)]; f.append((n, n + 1, n + 2, n + 3)); uv.append(((lit + .02, 1), (lit + .98, 1), (lit + .98, 0), (lit + .02, 0)))
        save(mesh(f'GX_RoomRain{side}', v, f, q, uv))
def save(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=str(OUT / f'{o.name}.glb'), export_format='GLB', use_selection=True, export_yup=True, export_image_format='AUTO'); print(o.name, (OUT / f'{o.name}.glb').stat().st_size)
if __name__ == '__main__': rain() if ALONE else (panorama(), models(paint()))
