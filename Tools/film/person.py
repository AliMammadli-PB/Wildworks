"""The friends, made from Reom (CC-BY: ComplexAce, Hope; CharMorph) : one body, their own shapes, skin and hair. Read by the shots of the new film."""
import bpy, os, math, random
import numpy as np
from mathutils import Vector, Matrix
SRC = os.environ.get('WWREOM', '/tmp/w/cm/d/characters/reom'); D = bpy.data
SLOTS = ('Sclera_Cornea', 'Iris', 'Pupil', 'Face', 'Torso', 'Arms', 'Legs', 'Mouth', 'Tongue', 'Gums', 'Teeth')
def morph(co, name, v, level='L2'):
    p = os.path.join(SRC, 'morphs', level, name)
    if os.path.exists(p + '.npy'): co += v * np.load(p + '.npy')
    else: z = np.load(p + '.npz'); co[z['idx']] += v * z['delta']
def textures(tree, size, seen):
    if tree.as_pointer() in seen: return
    seen.add(tree.as_pointer())
    for n in tree.nodes:
        if n.type == 'GROUP' and n.node_tree: textures(n.node_tree, size, seen)
        if n.type == 'TEX_IMAGE' and n.name.startswith('tex_'):
            f = n.name[4:]; q = next((os.path.join(SRC, 'textures', d, f + e) for d in (size, '') for e in ('.png', '.jpg') if os.path.exists(os.path.join(SRC, 'textures', d, f + e))), None)
            if not q: q = next((os.path.join(SRC, '..', '..', 'textures', f + e) for e in ('.png', '.jpg') if os.path.exists(os.path.join(SRC, '..', '..', 'textures', f + e))), None)
            if not q: print('no picture for', n.name, 'in', tree.name); continue
            n.image = D.images.load(q, check_existing=True); n.image.colorspace_settings.name = 'sRGB' if 'BaseColor' in f else 'Non-Color'
def body(name, shape, skin, size='4K'):
    with D.libraries.load(os.path.join(SRC, 'char.blend')) as (a, b): b.objects = ['cm_reom']; b.materials = [m for m in a.materials if m in SLOTS]
    o = b.objects[0]; mats = {m.name.split('.')[0]: m for m in b.materials}; me = o.data; o.name = me.name = name; bpy.context.scene.collection.objects.link(o); at = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('material_index', at); me.materials.clear(); seen = set()   # clear() forgets which face has which
    for s in SLOTS: m = mats[s]; m.name = f'{name}_{s}'; me.materials.append(m); textures(m.node_tree, size, seen)
    me.polygons.foreach_set('material_index', at)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == 'GROUP':
                for k, v in skin.items():
                    if k in n.inputs: n.inputs[k].default_value = v
    co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    if os.path.exists(os.path.join(SRC, 'morphs', 'L1', 'Default.npy')): co = np.load(os.path.join(SRC, 'morphs', 'L1', 'Default.npy')).copy()
    for k, v in shape.items(): morph(co, k, v)
    me.vertices.foreach_set('co', co.ravel()); me.shade_smooth(); me.update(); o['co'] = 1; s = o.modifiers.new('Fine', 'SUBSURF'); s.levels = 1; s.render_levels = 3; return o, co
