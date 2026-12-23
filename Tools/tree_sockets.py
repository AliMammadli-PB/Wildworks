"""Measures every tree's trunk from its own vertices and writes it on the mesh as a socket named Trunk: where the trunk's
axis is at chest height, and (scale X) how thick it is there. AWWResourceNode sizes its collision and its notch from it,
so the axe meets the bark and not a guessed cylinder around it. Run headless after adding a tree."""
import os, sys
import unreal as u
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trunk_shape
eal = u.EditorAssetLibrary
editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
reg = u.AssetRegistryHelpers.get_asset_registry()
for d in [*reg.get_assets_by_path('/Game/Props', recursive=True), *(d for d in reg.get_assets_by_path('/Game/Genesis/Found', recursive=True) if str(d.asset_name).startswith(('GX_Pine', 'GX_Spruce', 'GX_SnowSpruceA', 'GX_Tree_')) and ('Young' not in str(d.asset_name) or 'GX_Tree_' in str(d.asset_name)))]:
    name = str(d.asset_name).lower()
    if str(d.asset_class_path.asset_name) != 'StaticMesh' or not any(k in name for k in ('fir', 'tree', 'pine', 'birch', 'oak', 'spruce')) or 'stump' in name: continue
    m = d.get_asset()
    b = m.get_bounds()
    if b.box_extent.z < 150: continue   # a sapling or a log, not something to fell
    wood, rest = [], []
    for s in range(m.get_num_sections(0)):
        v, t, *_ = u.ProceduralMeshLibrary.get_section_from_static_mesh(m, 0, s)
        points = [(p.x, p.y, p.z) for p in v]; corners = []
        for i in range(0, len(t), 3):
            if min(points[t[i]][2], points[t[i + 1]][2], points[t[i + 2]][2]) < 205: corners += (t[i], t[i + 1], t[i + 2])
        slot = str(editor.get_lod_material_slot(m, 0, s)); slots = m.get_editor_property('static_materials')
        leafy = slot.isdigit() and int(slot) < len(slots) and any(w in str(slots[int(slot)].material_slot_name) for w in ('Needle', 'Blade', 'Leaf', 'Leaves', 'Rib', 'Twig', 'Flower'))
        (rest if leafy else wood).append((points, corners))
    found = trunk_shape.trunk(wood) or trunk_shape.trunk(rest)
    if not found: u.log_warning(f'WW trunk {d.asset_name}: no trunk found, taken for a bush of thin stems'); found = 8, 0, 0, 0
    r, cx, cy, n = found
    for old in [k for k in m.get_sockets_by_tag('ww')]: m.remove_socket(old)
    k = u.StaticMeshSocket(m)
    k.set_editor_property('socket_name', 'Trunk'); k.set_editor_property('tag', 'ww')
    k.set_editor_property('relative_location', u.Vector(cx, cy, 130)); k.set_editor_property('relative_scale', u.Vector(r, 1, 1))
    m.add_socket(k)
    eal.save_loaded_asset(m, False)
    u.log_warning(f'WW trunk {d.asset_name}: radius {r:.1f} cm at {cx:.1f},{cy:.1f} found at {n} heights')
