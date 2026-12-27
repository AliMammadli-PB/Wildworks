"""Pictures of one finished machine as the game shows it: the baked sheet with the fine grain of Art/skin over it, on concrete, under a real sky.
  blender -b --factory-startup -P Art/blender/shots.py -- MODEL.glb OUT_FOLDER SKY.hdr BACKDROP.hdr CONCRETE_FOLDER WIDTH HEIGHT SAMPLES NAME=ex,ey,ez,tx,ty,tz,mm ...
A view: where the eye is, what it looks at (metres), the lens. SKY gives light and what shines in steel, BACKDROP is seen behind. A model without the second UV is shown without the grain. WW_DAY=.06: at dusk. WW_SHADE=1: in open shade. WW_BLUE=1: under a blue sky. WW_ROD=x,y: a rod of 1.8 m stands there."""
import bpy, os, sys
from math import cos, sin, pi, radians
from pathlib import Path
from mathutils import Vector
DAY = float(os.environ.get('WW_DAY', 1)); SKIN = Path(__file__).resolve().parents[1] / 'skin'

def picture(t, f, data): n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(f), check_existing=True); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return n
def grained(m, o): # what the game's material does: normal, gloss and tone of one of eight grains, chosen by the vertex colour
    t = m.node_tree; new, l = t.nodes.new, t.links.new; b = t.nodes['Principled BSDF']; uv = o.data.uv_layers[1].name
    def do(op, *a):
        n = new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate(a): l(v, n.inputs[i]) if not isinstance(v, (int, float)) else setattr(n.inputs[i], 'default_value', v)
        return n.outputs[0]
    def vec(op, *a): n = new('ShaderNodeVectorMath'); n.operation = op; [l(v, n.inputs[i]) for i, v in enumerate(a)]; return n
    q = new('ShaderNodeVertexColor'); q.layer_name = o.data.color_attributes[0].name; s = new('ShaderNodeSeparateColor'); l(q.outputs[0], s.inputs[0]); which = do('FLOOR', do('MULTIPLY', s.outputs[0], 8.)); at = new('ShaderNodeUVMap'); at.uv_map = uv; rgb = a = None
    for i, f in enumerate(sorted(SKIN.glob('WorkSkin_*.png'))):
        p = picture(t, f, True); p.image.alpha_mode = 'CHANNEL_PACKED'; l(at.outputs[0], p.inputs[0]); mine = do('COMPARE', which, float(i), .1); v = vec('SCALE', p.outputs[0]); l(mine, v.inputs['Scale']); w = do('MULTIPLY', p.outputs[1], mine); rgb, a = (vec('ADD', rgb, v.outputs[0]).outputs[0], do('ADD', a, w)) if rgb else (v.outputs[0], w)
    s = new('ShaderNodeSeparateXYZ'); l(rgb, s.inputs[0]); k = new('ShaderNodeCombineColor'); l(s.outputs[0], k.inputs[0]); l(s.outputs[1], k.inputs[1]); k.inputs[2].default_value = 1; nm = new('ShaderNodeNormalMap'); nm.uv_map = uv; l(k.outputs[0], nm.inputs['Color'])
    l(vec('NORMALIZE', vec('ADD', b.inputs['Normal'].links[0].from_socket, vec('SUBTRACT', nm.outputs[0], new('ShaderNodeNewGeometry').outputs['Normal']).outputs[0]).outputs[0]).outputs[0], b.inputs['Normal'])
    l(do('MINIMUM', do('MAXIMUM', do('ADD', b.inputs['Roughness'].links[0].from_socket, do('SUBTRACT', s.outputs[2], .5)), .03), 1.), b.inputs['Roughness'])
    color = next(n for n in t.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name.split('.')[0].endswith('_Color')); v = vec('SCALE', color.outputs[0]); l(do('MULTIPLY', a, 2.), v.inputs['Scale']); l(v.outputs[0], b.inputs['Base Color'])
def stage(glb, sky, back, floor, W, H, N): # the machine on its concrete, the skies, a camera
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = N; c.use_denoising = True; c.max_bounces = 6; c.sample_clamp_indirect = 6
    try:
        P = bpy.context.preferences.addons['cycles'].preferences; P.compute_device_type = 'OPTIX'; P.get_devices(); gpu = [d for d in P.devices if d.type == 'OPTIX']
        for d in P.devices: d.use = d.type == 'OPTIX'
        if gpu: c.device = 'GPU'
    except (KeyError, TypeError): pass

    for f in glb.split(","): bpy.ops.import_scene.gltf(filepath=f)   # one model, or several at the same place
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        for m in o.data.materials:
            if m and 'Glow' in m.name: b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value = 3.
            elif m and 'grained' not in m and any(n.type == 'TEX_IMAGE' and n.image and n.image.name.split('.')[0].endswith('_Color') for n in m.node_tree.nodes) and len(o.data.uv_layers) > 1 and o.data.color_attributes: m['grained'] = 1; grained(m, o)

    m = bpy.data.materials.new('floor'); m.use_nodes = True; t = m.node_tree; l = t.links.new; b = t.nodes['Principled BSDF']; g = t.nodes.new('ShaderNodeMapping'); l(t.nodes.new('ShaderNodeTexCoord').outputs['Object'], g.inputs[0]); g.inputs['Scale'].default_value = (.33,) * 3
    F = {k: next((f for f in Path(floor).iterdir() if k in f.name.lower()), None) for k in ('diff', 'rough', 'nor')}; p = picture(t, F['diff'], False); l(g.outputs[0], p.inputs[0]); h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value = .62; h.inputs['Saturation'].default_value = .5; l(p.outputs[0], h.inputs['Color']); l(h.outputs[0], b.inputs['Base Color'])
    if F['rough']: p = picture(t, F['rough'], True); l(g.outputs[0], p.inputs[0]); l(p.outputs[0], b.inputs['Roughness'])
    if F['nor']: p = picture(t, F['nor'], True); l(g.outputs[0], p.inputs[0]); q = t.nodes.new('ShaderNodeNormalMap'); q.inputs[0].default_value = .6; l(p.outputs[0], q.inputs['Color']); l(q.outputs[0], b.inputs['Normal'])
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(m)
    w = sc.world = bpy.data.worlds.new('w'); w.use_nodes = True; t = w.node_tree; l = t.links.new; o = next(n for n in t.nodes if n.type == 'OUTPUT_WORLD'); x = t.nodes.new('ShaderNodeMixShader'); l(t.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'], x.inputs[0]); l(x.outputs[0], o.inputs[0])
    for i, (f, yaw, power, colour) in enumerate(((sky, 79, .95, .6), (back, 70, 1.2, 1.))):
        e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(f); g = t.nodes.new('ShaderNodeMapping'); g.inputs['Rotation'].default_value = (0, 0, radians(yaw)); l(t.nodes.new('ShaderNodeTexCoord').outputs['Generated'], g.inputs[0]); l(g.outputs[0], e.inputs[0]); h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = colour; l(e.outputs[0], h.inputs['Color']); b = t.nodes.new('ShaderNodeBackground'); b.inputs[1].default_value = power * DAY; l(h.outputs[0], b.inputs[0]); l(b.outputs[0], x.inputs[1 + i])
        if i == 0 and os.environ.get('WW_BLUE'): q = t.nodes.new('ShaderNodeVectorMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = (.45, .78, 1.55); l(h.outputs[0], q.inputs[0]); l(q.outputs[0], b.inputs[0])   # a clear sky over the wood: what mirrors turns blue
    if os.environ.get('WW_SHADE'): # open shade: a board just large enough to keep the sun off the machine, itself unseen; the sky all round still lights it
        way = Vector((-.50, -.64, .58)).normalized(); bpy.ops.mesh.primitive_plane_add(size=11, location=way * 16 + Vector((0, 0, 2)), rotation=way.to_track_quat('Z', 'Y').to_euler()); q = bpy.context.object; q.visible_camera = q.visible_glossy = False
    if os.environ.get('WW_ROD'): # a surveyor's rod of 1.8 m, as tall as the player: x,y
        x, y = map(float, os.environ['WW_ROD'].split(','))
        for i in range(6): bpy.ops.mesh.primitive_cylinder_add(radius=.035, depth=.3, location=(x, y, .15 + .3 * i)); q = bpy.data.materials.new('rod'); q.use_nodes = True; q.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = ((.6, .03, .02), (.8, .8, .8))[i % 2] + (1,); bpy.context.object.data.materials.append(q)
    cam = sc.camera = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); cam.data.clip_start = .03; r = sc.render; r.resolution_x, r.resolution_y = W, H; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 94; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    return sc, cam
if __name__ == '__main__':
    glb, out, sky, back, floor, *n = sys.argv[sys.argv.index('--') + 1:]; sc, cam = stage(glb, sky, back, floor, *map(int, n[:3])); r = sc.render
    for v in n[3:]:
        name, q = v.split('='); q = [float(k) for k in q.split(',')]; cam.location = q[:3]; cam.data.lens = q[6]; cam.rotation_euler = (Vector(q[3:6]) - Vector(q[:3])).to_track_quat('-Z', 'Y').to_euler(); r.filepath = str(Path(out) / f'{name}.jpg'); bpy.ops.render.render(write_still=True); print('SHOT', r.filepath, flush=True)
