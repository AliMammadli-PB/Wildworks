"""Measures every tree's trunk from its own vertices and writes it on the mesh as a socket named Trunk: where the trunk's
axis is at chest height, and (scale X) how thick it is there. AWWResourceNode sizes its collision and its notch from it,
so the axe meets the bark and not a guessed cylinder around it. The leaves of the broad trees are taken out of the collision:
low crowns hang at the height of the eyes, where they stopped the player, caught the axe and were felt as the trunk's outline.
What the body meets of them is a row of posts along the trunk and every limb as thick as an arm, up to over the head.
Run headless after adding a tree."""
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
            if min(points[t[i]][2], points[t[i + 1]][2], points[t[i + 2]][2]) < 240: corners += (t[i], t[i + 1], t[i + 2])
        slot = str(editor.get_lod_material_slot(m, 0, s)); slots = m.get_editor_property('static_materials')
        leafy = slot.isdigit() and int(slot) < len(slots) and any(w in str(slots[int(slot)].material_slot_name) for w in ('Needle', 'Blade', 'Leaf', 'Leaves', 'Rib', 'Twig', 'Flower'))
        (rest if leafy else wood).append((points, corners))
        if leafy and name.startswith('gx_tree_') and editor.is_section_collision_enabled(m, 0, s): editor.enable_section_collision(m, False, 0, s)
    found = trunk_shape.trunk(wood) or trunk_shape.trunk(rest)
    if not found: u.log_warning(f'WW trunk {d.asset_name}: no trunk found, taken for a bush of thin stems'); found = 8, 0, 0, 0
    r, cx, cy, n = found
    for old in [k for k in m.get_sockets_by_tag('ww')]: m.remove_socket(old)
    k = u.StaticMeshSocket(m)
    k.set_editor_property('socket_name', 'Trunk'); k.set_editor_property('tag', 'ww')
    k.set_editor_property('relative_location', u.Vector(cx, cy, 130)); k.set_editor_property('relative_scale', u.Vector(r, 1, 1))
    m.add_socket(k)
    if name.startswith('gx_tree_'):   # rays and the axe meet the wood itself, the body meets the posts
        editor.remove_collisions(m); posts = []
        for z in range(30, 231, 40):
            for pr, px, py, _ in (ring for part in wood for ring in trunk_shape.rings(*part, z)):
                if not 6.5 <= pr < 260: continue
                e = u.KSphylElem(); e.set_editor_property('center', u.Vector(px, py, z)); e.set_editor_property('radius', pr * .95); e.set_editor_property('length', 40.); posts.append(e)
        body = m.get_editor_property('body_setup'); shapes = u.KAggregateGeom(); shapes.set_editor_property('sphyl_elems', posts); body.set_editor_property('agg_geom', shapes)
        for flag in (u.CollisionTraceFlag.CTF_USE_DEFAULT, u.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX): body.set_editor_property('collision_trace_flag', flag)   # a change of it makes the shapes anew
        on = [editor.is_section_collision_enabled(m, 0, s) for s in range(m.get_num_sections(0))]
        u.log_warning(f'WW trunk {d.asset_name}: solid parts {on.count(True)} of {len(on)}, posts {editor.get_simple_collision_count(m)} of {len(posts)}')
    eal.save_loaded_asset(m, False)
    u.log_warning(f'WW trunk {d.asset_name}: radius {r:.1f} cm at {cx:.1f},{cy:.1f} found at {n} heights')
