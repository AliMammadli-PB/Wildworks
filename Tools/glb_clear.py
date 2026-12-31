# Which models we bring in say of themselves that light goes through them: python Tools/glb_clear.py [folder]
# A file from outside may mark brass or wood with KHR_materials_transmission; Unreal then makes a see-through material of it.
import glob, json, os, struct, sys

root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'Art', 'genesis')
for path in sorted(glob.glob(os.path.join(root, '**', '*.gl[bt]*'), recursive=True)):
    with open(path, 'rb') as f:
        head = f.read(20)
        if head[:4] == b'glTF':
            text = f.read(struct.unpack('<I', head[12:16])[0])
        elif path.endswith('.gltf'):
            text = head + f.read()
        else:
            print('not here   ', os.path.relpath(path, root))
            continue
    its = json.loads(text)
    for i, m in enumerate(its.get('materials', [])):
        through = m.get('extensions', {}).get('KHR_materials_transmission', {}).get('transmissionFactor', 0)
        if through or m.get('alphaMode') == 'BLEND':
            count = sum(its['accessors'][p['indices']]['count'] // 3 for x in its.get('meshes', []) for p in x['primitives'] if p.get('material') == i and 'indices' in p)
            print('transmission' if through else 'blend       ', os.path.relpath(path, root), m.get('name'), count, 'triangles')
