# 301: what the crash is made of, seen from near; each second one view. To look at a model as the film shows it, before and after work on it.
SECONDS[301] = 10; EXPOSE[301] = .3
VIEWS = [(35, (9.5, -6.2, 1.4), (0, 0, 3.6)), (60, (4.9, -3.6, 3.3), (1.5, -1.0, 5.9)), (50, (1.75, -1.15, .95), (.02, 0, .62)), (70, (.95, -1.0, .75), (.05, .02, .36)), (85, (.75, .75, 1.15), (.05, .19, .92)), (85, (-.75, -.75, 1.1), (.05, -.19, .92)), (45, (-3.0, -4.4, 8.9), (0, 0, 7.2)), (50, (-1.5, -1.3, .95), (-.12, 0, .45))]
def s301():
    light(SUN_AIR); sea(); clouds(z=-120, n=200, box_=(-2600, -2600, 2600, 2600)); camera(35, 11.); c = canopy('Torn'); y = Body("You"); y.curl("L", .95, .7); y.curl("R", .95, .7); y.pose(Hang=1); L = bpy.context.scene.camera.data; blue = canopy('Blue'); oran = canopy('Orange'); r = Body('Rauf'); n = Body('Nigar'); [b.pose(Hang=1) for b in (r, n)]
    for b in (y, r, n): b.rider.mood, b.rider.bare = .8, True
    def go(t, f):
        k = min(len(VIEWS) - 1, int(t)); lens, at, to = VIEWS[k]; opened(c, 1., f); opened(blue, 1., f); opened(oran, 1., f); out = [c, y.root, blue, oran, r.root, n.root]; blue.location = r.root.location = (-14, 7, 1.5); oran.location = n.root.location = (-20, 21, -2.); look(Vector(at), Vector(to), 0, 0, 0, 1); L.lens = lens; L.keyframe_insert('lens', frame=f); L.dof.focus_distance = (Vector(at) - Vector(to)).length
        w = [h for b in (y, r, n) for h in riser_grip(b)]; [b.pose(f, Hang=1) for b in (y, r, n)]; return [*out, *w]
    return go
SHOTS[301] = s301
