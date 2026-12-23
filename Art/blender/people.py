"""Əli, Nigar, Rauf and others as real people: Microsoft Rocketbox avatars (MIT, (c) 2020 Microsoft), photographed faces and clothes, dressed in our colours, their makers' marks taken off.
  git clone --depth 1 --filter=blob:none --no-checkout https://github.com/microsoft/Microsoft-Rocketbox <dir>      then, in it: git checkout HEAD -- Assets/Avatars/Adults/<Name> ...
  blender -b -P Art/blender/people.py -- --from <dir> [Eli Nigar Rauf]         writes Art/film/People<Name>.blend (not kept in the repository) and Art/genesis/found/GX_<Name>.glb
The body keeps the library's bones (Bip01 ...). Metres, Z up, looks along -Y as the library has it."""
import sys, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
ROOT = Path(__file__).resolve().parents[2]; ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SRC = Path(ARGS[ARGS.index('--from') + 1]) if '--from' in ARGS else ROOT.parent / 'Microsoft-Rocketbox'
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def blur(m, n=2):
    for _ in range(n): m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5
    return m
def grid(a): h, w = a.shape[:2]; return np.meshgrid(np.arange(w) / w, np.arange(h) / h)   # parts of the picture, from its upper left
def lum(a): return a @ np.array([.3, .59, .11], np.float32)
def recolour(a, m, rgb, mean, keep=1.): l = lum(a); new = np.clip((l / mean) ** keep, 0, 3)[..., None] * np.array(rgb, np.float32); m = blur(m.astype(np.float32))[..., None]; return a * (1 - m) + new.clip(0, 1) * m
def eli(a):   # the grey coat turned olive
    X, Y = grid(a); sat = a.max(-1) - a.min(-1); m = (sat < .10) & (((X > .28) & (X < .73) & (Y < .84)) | ((Y > .43) & (Y < .84) & ((X < .31) | (X > .69)))) & (lum(a) > .05); return recolour(a, m, (.27, .265, .135), .235, .95)
def nigar(a):   # the brown jacket turned orange, the scarf dark
    X, Y = grid(a); r, b = a[..., 0], a[..., 2]; m = (r > b * 1.12) & (lum(a) < .34) & (Y < .84) & ~((Y < .275) & ((X < .325) | (X > .675))) & ~((abs(X - .5) < .06) & (Y > .44) & (Y < .62) & (r > .35)); a = recolour(a, m, (.60, .235, .065), .16, .85); red = (r > .35) & (a[..., 1] < .25) & (abs(X - .5) < .06) & (Y > .45) & (Y < .64); return recolour(a, red, (.10, .10, .11), .25)
def rauf(a):   # the grey of the jacket turned blue too, the maker's mark painted over
    X, Y = grid(a); a = a.copy(); h, w = a.shape[:2]; x0, x1, y0, y1 = int(.518 * w), int(.606 * w), int(.488 * h), int(.520 * h); left = a[y0:y1, x0 - 6:x0 - 2].mean(1, keepdims=True); right = a[y0:y1, x1 + 2:x1 + 6].mean(1, keepdims=True); t = np.linspace(0, 1, x1 - x0)[None, :, None]; a[y0:y1, x0:x1] = left * (1 - t) + right * t
    sat = a.max(-1) - a.min(-1); m = (sat < .14) & (lum(a) > .30) & (X > .32) & (X < .68) & (Y < .78) & ~((abs(X - .497) < .010) & (Y > .40)); return recolour(a, m, (.040, .115, .30), .70, 1.3)
CAST = {'Eli': ('Adults/Male_Adult_07', eli), 'Nigar': ('Adults/Female_Adult_07', nigar), 'Rauf': ('Adults/Male_Adult_17', rauf)}
def pixels(p): i = bpy.data.images.load(str(p)); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)[::-1]
def image(name, a, data=False): h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h, alpha=a.shape[2] == 4); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; q = np.ones((h, w, 4), np.float32); q[..., :a.shape[2]] = a[::-1]; i.pixels.foreach_set(q.ravel()); i.pack(); return i
def cloth(m, kind, d, pre, dress):
    """One material from the library's pictures: colour, normals, shine. Skin lets light into it, cloth has a weave seen from near"""
    m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N, L = t.nodes.new, t.links.new; out = N('ShaderNodeOutputMaterial'); b = N('ShaderNodeBsdfPrincipled'); L(b.outputs[0], out.inputs[0]); c = pixels(d / f'{pre}_{kind}_color.tga'); im = c[..., :3]
    if kind == 'body' and dress: im = dress(im)
    x = N('ShaderNodeTexImage'); x.image = image(f'{pre}_{kind}_C', im if kind != 'opacity' else np.dstack([im, c[..., 3]])); L(x.outputs[0], b.inputs['Base Color'])
    if kind == 'opacity': L(x.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = .45; b.inputs['Specular IOR Level'].default_value = .3; return
    X, Y = grid(im); r, g, bl = im[..., 0], im[..., 1], im[..., 2]; skin = (r > .38) & (r > bl * 1.22) & (r < g * 2.1) & (g > bl * .95)
    skin &= ((Y > .80) & ((X < .27) | (X > .73)) if pre != 'f007' else (Y < .26) & ((X < .18) | (X > .82)) | (abs(X - .5) < .06) & (Y > .44) & (Y < .53)) if kind == 'body' else (Y < .72)
    skin = blur(skin.astype(np.float32), 6); q = N('ShaderNodeTexImage'); q.image = image(f'{pre}_{kind}_Skin', np.repeat(skin[..., None], 3, -1), True); s = pixels(d / f'{pre}_{kind}_specular.tga')[..., :3]; sp = lum(s); eye = ((X - (.185 if pre != 'f007' and pre != 'm022' else .19)) ** 2 < 0) if kind == 'body' else (Y > .60) & (X < .36) & (X > .10)
    ro = np.clip(.88 - 1.1 * sp, .32, .95) if kind == 'body' else np.clip(.62 - .55 * sp, .30, .8); ro = ro * (1 - skin) + np.clip(.60 - .6 * sp, .36, .62) * skin; hair = blur(((lum(im) < .20) & (Y < .55)).astype(np.float32), 3) if kind == 'head' else 0; ro = ro * (1 - hair) + .80 * hair; ro = np.where(eye, .08, ro); y = N('ShaderNodeTexImage'); y.image = image(f'{pre}_{kind}_R', np.repeat(ro[..., None], 3, -1), True); L(y.outputs[0], b.inputs['Roughness'])
    n = N('ShaderNodeTexImage'); n.image = image(f'{pre}_{kind}_N', pixels(d / f'{pre}_{kind}_normal.tga')[..., :3], True); k = N('ShaderNodeNormalMap'); k.inputs[0].default_value = 1.; L(n.outputs[0], k.inputs[1]); u = N('ShaderNodeTexCoord'); v = N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 420. if kind == 'head' else 520.; L(u.outputs['UV'], v.inputs[0]); e = N('ShaderNodeBump'); e.inputs['Strength'].default_value = .10; e.inputs['Distance'].default_value = .0006; L(v.outputs[0], e.inputs['Height']); L(k.outputs[0], e.inputs['Normal']); L(e.outputs[0], b.inputs['Normal'])
    b.inputs['Subsurface Radius'].default_value = (1., .35, .18); b.inputs['Subsurface Scale'].default_value = .006; w = N('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = .30; L(q.outputs[0], w.inputs[0]); L(w.outputs[0], b.inputs['Subsurface Weight'])
    if kind == 'head': z = N('ShaderNodeTexImage'); z.image = image(f'{pre}_head_S', np.repeat((.42 * (1 - hair) + .04 * hair)[..., None], 3, -1), True); L(z.outputs[0], b.inputs['Specular IOR Level'])
    if kind == 'body': b.inputs['Sheen Weight'].default_value = .12; b.inputs['Sheen Roughness'].default_value = .5
def lids(arm, down=.0016):   # the library's eyes are wide open: the upper lids come down a little
    W = arm.matrix_world.to_3x3().inverted()
    for k in 'LR': b = arm.pose.bones[f'Bip01 {k}EyeBlinkTop']; b.matrix = Matrix.Translation(W @ Vector((0, 0, -down))) @ b.matrix
def person(name, round_=1):
    where, dress = CAST[name]; base = SRC / 'Assets/Avatars' / where; old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=str(base / 'Export' / f'{base.name}.fbx')); new = [o for o in bpy.data.objects if o not in old]; body = next(o for o in new if o.type == 'MESH' and 'hipoly' in o.name); arm = next(o for o in new if o.type == 'ARMATURE')
    for o in new:
        if o not in (body, arm): bpy.data.objects.remove(o)
    pre = body.data.materials[0].name.split('_')[0]
    for m in body.data.materials: cloth(m, m.name.split('.')[0].split('_', 1)[1], base / 'Textures', pre, dress); m.name = f'GX_{name}_{m.name.split("_", 1)[1]}'
    if arm.animation_data: arm.animation_data_clear()
    body.name = name; arm.name = name + '_Bones'
    bpy.context.view_layer.update(); lids(arm)
    if round_: s = body.modifiers.new('Round', 'SUBSURF'); s.levels = 0; s.render_levels = round_; s.boundary_smooth = 'PRESERVE_CORNERS'
    return body, arm
if __name__ == '__main__':
    for name in [a for a in ARGS if a in CAST] or list(CAST):
        bpy.ops.wm.read_factory_settings(use_empty=True); person(name); (ROOT / 'Art/film').mkdir(exist_ok=True); bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / f'Art/film/People{name}.blend'), compress=True); print('made', name)
