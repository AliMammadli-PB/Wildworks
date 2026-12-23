"""Measures every tree's trunk from its own vertices and writes it on the mesh as a socket named Trunk: where the trunk's
axis is at chest height, and (scale X) how thick it is there. AWWResourceNode sizes its collision and its notch from it,
so the axe meets the bark and not a guessed cylinder around it. Run headless after adding a tree."""
import unreal as u
eal = u.EditorAssetLibrary
reg = u.AssetRegistryHelpers.get_asset_registry()
for d in [*reg.get_assets_by_path('/Game/Props', recursive=True), *(d for d in reg.get_assets_by_path('/Game/Genesis/Found', recursive=True) if str(d.asset_name).startswith(('GX_Pine', 'GX_Spruce', 'GX_SnowSpruceA', 'GX_Tree_')) and ('Young' not in str(d.asset_name) or 'GX_Tree_' in str(d.asset_name)))]:
    name = str(d.asset_name).lower()
    if str(d.asset_class_path.asset_name) != 'StaticMesh' or not any(k in name for k in ('fir', 'tree', 'pine', 'birch', 'oak', 'spruce')) or 'stump' in name: continue
    m = d.get_asset()
    b = m.get_bounds()
    if b.box_extent.z < 150: continue   # a sapling or a log, not something to fell
    rings = []
    for s in range(m.get_num_sections(0)):
        v = u.ProceduralMeshLibrary.get_section_from_static_mesh(m, 0, s)[0]
        low = [p for p in v if 110 < p.z < 240]   # where an axe lands
        if len(low) < 3: continue
        cx, cy = sum(p.x for p in low) / len(low), sum(p.y for p in low) / len(low)
        r = sorted(((p.x - cx) ** 2 + (p.y - cy) ** 2) ** .5 for p in low)
        rings.append((r[len(r) // 2], cx, cy, len(low)))
    if not rings: u.log_warning(f'WW trunk {d.asset_name}: no trunk found'); continue
    r, cx, cy, n = min(rings)   # the trunk is the thinnest thing standing there; branches and needles spread wider
    for old in [k for k in m.get_sockets_by_tag('ww')]: m.remove_socket(old)
    k = u.StaticMeshSocket(m)
    k.set_editor_property('socket_name', 'Trunk'); k.set_editor_property('tag', 'ww')
    k.set_editor_property('relative_location', u.Vector(cx, cy, 130)); k.set_editor_property('relative_scale', u.Vector(r, 1, 1))
    m.add_socket(k)
    eal.save_loaded_asset(m, False)
    u.log_warning(f'WW trunk {d.asset_name}: radius {r:.1f} cm at {cx:.1f},{cy:.1f} from {n} vertices')
