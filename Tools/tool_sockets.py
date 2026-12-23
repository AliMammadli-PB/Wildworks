"""Measures the held tools and writes what the game needs to know about them as sockets on each mesh: where the hands
go on the shaft and where the cutting edge is. Nothing is guessed: the shaft's axis, centre and thickness and the edge
come from the mesh's own vertices. Safe to run again (sockets are replaced).
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<this file> -unattended -RenderOffscreen
Sockets: Tool_Pivot (butt of the shaft), Grip_L, Grip_R, Grip_R_SlideStart, Grip_R_SlideEnd, Tool_Head,
Blade_Top, Blade_Center, Blade_Bottom. Socket scale X holds the shaft's radius in cm."""
import statistics
import unreal as u
TOOLS = {'Axe': '/Game/Genesis/Found/GX_StoneAxe/StaticMeshes/GX_StoneAxe', 'Pick': '/Game/Props/picke_dirty_01/StaticMeshes/picke_dirty_01',
         'Hammer': '/Game/Genesis/Found/GX_HandHammer/StaticMeshes/GX_HandHammer'}
STRIKES = {'Hammer': (0, 1)}   # across the shaft: a smith's hammer hits with its flat face, though its pein stands out further
# Where the hands sit, as a fraction of the shaft from its butt to the underside of the head.
HANDS = {'Axe': (.14, .58, .82, .34), 'Pick': (.12, .52, .78, .30), 'Hammer': (.30, .30, .30, .30)}   # left, right, slide start, slide end
for kind, path in TOOLS.items():
    mesh = u.load_asset(path)
    if not mesh: u.log_warning(f'WWT {kind}: no mesh at {path}'); continue
    pts = []
    for s in range(mesh.get_num_sections(0)):
        pts += [(v.x, v.y, v.z) for v in u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, s)[0]]
    if not pts: u.log_warning(f'WWT {kind}: no vertices readable'); continue
    lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    ax = max(range(3), key=lambda i: hi[i] - lo[i]); a, b = [i for i in range(3) if i != ax]   # the shaft runs along the longest side
    N = 24; length = hi[ax] - lo[ax]
    bins = [[] for _ in range(N)]
    for p in pts: bins[min(N - 1, int((p[ax] - lo[ax]) / length * N))].append(p)
    width = [max(max(p[a] for p in q) - min(p[a] for p in q), max(p[b] for p in q) - min(p[b] for p in q)) if q else 0 for q in bins]
    thin = statistics.median(w for w in width if w > 0)
    shaft = [q for q, w in zip(bins, width) if q and w <= thin * 1.6]
    ca = statistics.mean((max(p[a] for p in q) + min(p[a] for p in q)) / 2 for q in shaft)   # the shaft's centre line
    cb = statistics.mean((max(p[b] for p in q) + min(p[b] for p in q)) / 2 for q in shaft)
    head_bins = [i for i, w in enumerate(width) if w > thin * 2.2]
    if not head_bins: u.log_warning(f'WWT {kind}: no head found'); continue
    top = sum(head_bins) / len(head_bins) > N / 2   # which end carries the head
    head = [p for i in head_bins for p in bins[i]]
    h0, h1 = min(p[ax] for p in head), max(p[ax] for p in head)
    butt, neck = (lo[ax], h0) if top else (hi[ax], h1)
    # The edge: the head's vertices farthest from the shaft, to the side they lean most.
    way = STRIKES.get(kind)
    far = max((p for p in head if not way or (p[a] - ca) * way[0] + (p[b] - cb) * way[1] > 0), key=lambda p: (p[a] - ca) ** 2 + (p[b] - cb) ** 2)
    reach = ((far[a] - ca) ** 2 + (far[b] - cb) ** 2) ** .5
    da, db = (far[a] - ca) / reach, (far[b] - cb) / reach
    edge = [p for p in head if (p[a] - ca) * da + (p[b] - cb) * db >= reach * .86]
    def at(along, out=0.0):
        v = [0.0, 0.0, 0.0]; v[ax] = along; v[a] = ca + da * out; v[b] = cb + db * out
        return u.Vector(*v)
    e0, e1 = min(p[ax] for p in edge), max(p[ax] for p in edge)
    out = statistics.mean((p[a] - ca) * da + (p[b] - cb) * db for p in edge)
    l, r, s0, s1 = HANDS[kind]
    spots = {'Tool_Pivot': at(butt), 'Grip_L': at(butt + (neck - butt) * l), 'Grip_R': at(butt + (neck - butt) * r),
             'Grip_R_SlideStart': at(butt + (neck - butt) * s0), 'Grip_R_SlideEnd': at(butt + (neck - butt) * s1),
             'Tool_Head': at((h0 + h1) / 2), 'Blade_Top': at(e1 if top else e0, out), 'Blade_Center': at((e0 + e1) / 2, out),
             'Blade_Bottom': at(e0 if top else e1, out)}
    mesh.modify()
    for s in list(mesh.get_sockets_by_tag('ww')): mesh.remove_socket(s)
    for name, where in spots.items():
        s = u.new_object(u.StaticMeshSocket, mesh)
        s.set_editor_property('socket_name', name); s.set_editor_property('tag', 'ww')
        s.set_editor_property('relative_location', where); s.set_editor_property('relative_scale', u.Vector(thin / 2, 1, 1))
        mesh.add_socket(s)
    u.EditorAssetLibrary.save_loaded_asset(mesh)
    u.log_warning(f'WWT {kind}: {len(pts)} vertices, shaft along {"XYZ"[ax]} {length:.1f} cm, radius {thin / 2:.2f}, head at the {"high" if top else "low"} end '
                  f'{abs(h1 - h0):.1f} cm tall, edge {abs(e1 - e0):.1f} cm long, {out:.1f} cm off the shaft; ' + ', '.join(f'{k} ({v.x:.1f},{v.y:.1f},{v.z:.1f})' for k, v in spots.items()))
