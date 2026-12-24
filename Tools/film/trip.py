# The opening's first minute, 291 to 299: three who work in one room by the sea, a map between the tea glasses, a plane in the evening; and the grey morning after the jump.
# Read by film.py after friends.py; its room, table and people are meeting()'s.
def found(name, at, turn=0., size=1.):   # one of the game's own things
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ROOT / f'Art/genesis/found/GX_{name}.glb')); e = empty(name); e.location = at; e.scale = [size] * 3; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion()
    for o in [o for o in bpy.data.objects if o not in old and o is not e]: o.parent = o.parent or e
    return e
def evening_water():
    m = paint('EveningSea', (.030, .060, .080), .10); t = m.node_tree; g, b = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .30; b.inputs['Strength'].default_value = .55; h = None
    for scale, w in ((.16, 1.), (.75, .35), (2.6, .10)):
        no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = scale; no.inputs['Detail'].default_value = 5.; t.links.new(g.outputs['Position'], no.inputs['Vector']); k = t.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY_ADD'; k.inputs[1].default_value = w; t.links.new(no.outputs[0], k.inputs[0]); h and t.links.new(h.outputs[0], k.inputs[2]); h = k
    t.links.new(h.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], t.nodes['Principled BSDF'].inputs['Normal']); return m
def capes(far=1., low=0.):   # the other side of the bay, one behind the other
    for k, (x, y, r) in enumerate(((190, -70, 0), (320, 60, 1), (420, -10, 2))): x, y = x * far, y * far; q = random.Random(k); w = 90 * far; top = [(x, y - w + w * 2 / 15 * i, low + far * (9 + 6 * q.random()) * math.sin(math.pi * (i + .3) / 15.6)) for i in range(16)]; mesh('Cape', [(x, y - w, low - 2)] + top + [(x, y + w, low - 2)], [tuple(range(18))], paint('Cape', (.20, .20, .24), 1., haze=True), False)
def doorway(y0=-1.55, y1=-.35, high=2.15):   # the east wall with its door open on the evening sea
    bpy.data.objects.remove(bpy.data.objects['East']); wall_ = mats['Plaster'] if 'Plaster' in mats else bpy.data.materials['Plaster']; wood = surf('Jamb', 'wood_table_worn', 1.1, (.42, .36, .30), None, .6)
    mesh('East', *join([box(3.4, 3.5, -3.2, y0, 0, 3.1), box(3.4, 3.5, y1, WALL, 0, 3.1), box(3.4, 3.5, y0, y1, high, 3.1)]), wall_, False); mesh('Jambs', *join([box(3.36, 3.54, y0 - .02, y0 + .06, 0, high), box(3.36, 3.54, y1 - .06, y1 + .02, 0, high), box(3.36, 3.54, y0, y1, high - .06, high + .02)]), wood, False)
    mesh('Quay', *box(3.5, 14, -9, 9, -.15, -.02), surf('Quay', 'asphalt_track', 5., (.72, .66, .58), None, .5), False); mesh('Out', *box(9, 4000, -3000, 3000, -1.6, -1.5), evening_water(), False)
    for y in (-4.2, -1.9, .4, 2.7): mesh('Post', *tube([(8.3, y, -.4), (8.3, y, .62)], .085, 12), surf('PostW', 'wood_table_worn', .8, (.42, .36, .30), None, .8), True)
    mesh('PostRope', *join([tube([(8.3, a + (b - a) * k / 12, .46 - .30 * math.sin(math.pi * k / 12)) for k in range(13)], .017, 6) for a, b in ((-4.2, -1.9), (-1.9, .4), (.4, 2.7))]), paint('RopeOut', (.34, .27, .17), .9)); found('MotorBoat', (12.4, -3.6, -1.52), 1.75); found('Rowboat', (11.6, 1.5, -1.50), 1.35); thing('metal_jerrycan', (6.6, -2.75, -.02), .8); thing('old_military_crate', (7.4, .55, -.02), .3, .8)
    capes()
    dawn(Vector((.90, -.34, .20)), 4., .5)
def works(who, chart=False, lean=.17):
    w, p = meeting(who, chart, lean, False); doorway(); lamp('AREA', (3.2, -.95, 1.3), (0, -.2, 1.2), 95, 1.1, (1., .70, .42)); return p
def motor(at, turn=0.):   # the flat four out of the plane, on two blocks: finned cylinders, their covers, a sump, the pipes
    e = empty('Motor'); e.location = at; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion(); al = paint('MotorCase', (.30, .31, .32), .46, .75); fin = paint('Fins', (.23, .23, .235), .42, .85); red = paint('Covers', (.50, .060, .035), .38); pipe = paint('Pipe', (.33, .23, .16), .36, .9); side = Matrix.Rotation(math.pi / 2, 3, 'Y')
    rounded(mesh('Case', *box(-.12, .12, -.27, .27, .10, .34), al, True, e), .03, 4); rounded(mesh('Sump', *box(-.09, .09, -.20, .20, .04, .11), al, True, e), .02, 3); mesh('Shaft', *shifted(lathe([(.001, 0), (.075, 0), (.075, .02), (.035, .025), (.035, .09), (.10, .095), (.10, .115), (.001, .115)], 40), (0, -.27, .22), Matrix.Rotation(math.pi / 2, 3, 'X')), pipe, True, e)
    for s in (-1, 1):
        for y in (-.13, .13):
            prof = [(.001, 0)]
            for k in range(11): z = .012 + k * .0125; prof += [(.058, z), (.082, z + .001), (.082, z + .004), (.058, z + .005)]
            m = side if s > 0 else side @ Matrix.Rotation(math.pi, 3, 'X'); prof += [(.001, .15)]; v, f = lathe(prof, 40); v = [((q[2] + .11) * s, q[0] + y, q[1] + .23) for q in v]; mesh('Cyl', v, f, fin, True, e); rounded(mesh('Cover', *box(min(s * .25, s * .315), max(s * .25, s * .315), y - .075, y + .075, .16, .30), red, True, e), .014, 3)
            mesh('Exhaust', *tube([(s * .24, y, .16), (s * .25, y, .10), (s * .20, y - .02, .06), (s * .12, y - .05, .05)], .016, 10), pipe, True, e); mesh('Lead', *tube([(s * .24, y + .02, .305), (s * .20, y + .03, .37), (s * .08, y * .5, .38), (0, 0, .345)], .0045, 6), paint('Lead', (.02, .02, .02), .5), True, e)
    for y in (-.17, .17): mesh('Block', *box(-.13, .13, y - .035, y + .035, 0, .045), surf('BlockW', 'wood_table_worn', .6, (.75, .6, .45), None, .5), False, e)
    return e
def s291():
    """Əli, near, over a small open wireless in the evening light; the screwdriver turns; at the call he looks up"""
    p = works(('You',)); L = camera(48, 2.8); y = p['You']; r, k_, n_ = receiver(); r.location = Vector((-.13, -.31, 1.185)); r.rotation_quaternion = Euler((0, -.95, -1.45)).to_quaternion(); d = thing('screwdriver', (0, 0, 0))[0]; y.curl('R', 1.0, .75); y.curl('L', .55, .4); y.pose(Stand=1); tip = Vector((-.125, -.325, 1.245)); up_ = Vector((-.45, -.25, .85)).normalized()
    def go(t, f):
        up = ease((t - 2.6) / .6); heed(y, t, 2, .42 * (1 - up) - .08 * up, turn=.16 * up)
        for g in (f - 1, f, f + 1): y.rider.tell(g, (.16 * up, -.34 * (1 - up) + .06 * up))
        a = .55 * math.sin(4.2 * t) * (1 - up); at_ = tip + up_ * (.115 + .03 * up); d.location = at_; d.rotation_quaternion = (-up_).to_track_quat('Z', 'Y') @ Euler((0, 0, a)).to_quaternion()
        ax = r.rotation_quaternion @ Vector((0, 0, 1)); w = [clasped(y, 'R', f, at_ + up_ * .055, -up_, .0135, (.62, -.70, 0), off=.030), clasped(y, 'L', f, r.location - ax * .055, ax, .034, (-.80, -.45, 0), off=.030)]
        at = Vector((.42 - .03 * t, -1.88 + .03 * t, 1.52)); to = Vector((.05, -.08, 1.43)); look(at, to, 0, .18, t, 131); L.data.dof.focus_distance = (at - Vector((-.14, -.06, 1.62))).length; return [r, d, *w]
    return go
def s292():
    """An engine on the table; Rauf comes up from behind it, wiping nothing off"""
    p = works(('Rauf',)); p['Rauf'].rider.glad = 1.; L = camera(45, 2.8); r = p['Rauf']; motor((.76, -.40, DESK.z), .35); home = r.root.location.copy(); r.curl('L', .55, .4); r.curl('R', .75, .5); wr = thing('combination_wrench', (.98, -.62, DESK.z + .008), .7)[0]; z = DESK.z
    def go(t, f):
        up = ease((t - .7) / .9); r.root.location = home + Vector((0, .05 * (1 - up), -.40 * (1 - up))); heed(r, t, 8, .22 * (1 - up) - .10 * up, turn=-.22 * up)
        for g in (f - 1, f, f + 1): r.rider.tell(g, (-.18 * up, -.2 * (1 - up) + .05 * up))
        w = [r.hand('L', (1.02, -.27, z + .24), (-.35, -.80, -.30), (.35, -.10, .9), .16), r.hand('R', (.60, -.24, z + .27), (.10, -.90, -.30), (-.1, -.05, 1), .16)]
        at = Vector((.30 + .02 * t, -2.05 + .03 * t, 1.50)); to = Vector((.66, .0, 1.44)); look(at, to, 0, .18, t, 132); L.data.dof.focus_distance = (at - Vector((.82, -.08, 1.62))).length; return [r.root, wr, *w]
    return go
def s293():
    """Nigar in the open door with the sea behind; the plane's key goes round on a finger"""
    p = works(()); L = camera(60, 2.8); n = beside('Nigar', 3.05, -.98, math.pi - .10, .0, .97); n.curl('L', .3, .25); n.curl('R', .95, .75); [n.bend(f'finger2-{j}.R', Vector(n.side['R'][0]).cross(-Vector(n.side['R'][1])), -.35) for j in (1, 2)]; n.rider.glad = .7; n.pose(Stand=1); st = paint('KeySteel', (.62, .60, .56), .25, 1.); k = empty('Key'); mesh('Ring', *tube([(.013 * math.cos(a), .013 * math.sin(a), 0) for a in np.linspace(0, 6.2832, 25)], .0011, 6), st, True, k); mesh('Bit', *join([box(.013, .062, -.003, .003, -.001, .001), box(.030, .062, -.005, .001, -.001, .001)]), st, False, k); mesh('Tag', *box(-.055, -.013, -.007, .007, -.0008, .0008), paint('Tag', (.75, .10, .04), .5), False, k)
    lamp('AREA', (1.6, -2.2, 1.9), (3.0, -.98, 1.45), 34, .9, (1., .82, .64))
    def go(t, f):
        heed(n, t, 5, -.03, turn=.06)
        for g in (f - 1, f, f + 1): n.rider.tell(g, (.05, .0))
        tip = Vector((2.72, -.80, 1.30)); k.location = tip + Vector((-.004, 0, -.012)); k.rotation_quaternion = Euler((0, math.pi / 2, 0)).to_quaternion() @ Euler((0, 0, 7.5 * t)).to_quaternion(); w = [n.hand('R', tip, (-.62, -.15, .62), (.55, .45, .65), .175), n.hand('L', (3.36, -1.485, 1.40), (.45, -.10, .88), (-.55, .80, .1), .16)]
        at = Vector((1.02 + .03 * t, -1.12, 1.50)); to = Vector((3.0, -.93, 1.40)); look(at, to, 0, .16, t, 133); L.data.dof.focus_distance = (at - Vector((2.92, -.98, 1.55))).length; return [k, *w]
    return go
def s294():
    """All three round the table, a map between the tea glasses: where to?"""
    p = works(('You', 'Nigar', 'Rauf'), True); L = camera(32, 4.)
    for b in p.values(): b.rider.glad = .45
    def go(t, f):
        a = ease((t - 2.2) / .6); heed(p['You'], t, 2, .16, turn=.05); heed(p['Nigar'], t, 5, .16 - .16 * a, turn=.40 * a - .1); heed(p['Rauf'], t, 8, .16 - .05 * a, turn=-.25 * a)
        for n, e_ in (('You', (0, -.25)), ('Nigar', (.1 * a, -.25 * (1 - a))), ('Rauf', (-.1 * a, -.25 * (1 - a)))): [p[n].rider.tell(g, e_) for g in (f - 1, f, f + 1)]
        at = Vector((-.55, -2.45, 1.70)).lerp(Vector((-.45, -2.15, 1.66)), ease(t / 6)); to = Vector((.34, .1, 1.24)); look(at, to, 0, .18, t, 134); L.data.dof.focus_distance = (at - Vector((.4, .25, 1.5))).length; return all_hands(p, t)
    return go
def s295():
    """The map from above: Əli's finger goes down the coast, past the last name, and stays there"""
    was = SEEN['You']; SEEN['You'] = (-.02, -.99, math.pi / 2 + .25); p = works(('You',), True, .20); SEEN['You'] = was; bpy.data.objects['DeskChart'].location.y -= .13; L = camera(40, 5.); n = p['You']; c = Vector((.22, DESK.y - .15, DESK.z)); M_ = Euler((0, 0, .06)).to_matrix(); on = lambda x, y: c + M_ @ Vector(((x - .5) * .84, (.5 - y) * .60, .006)); way = [on(*q) for q in ((.185, .46), (.200, .54), (.215, .62), (.228, .67))]; n.curl('R', 1.15, .7); [n.bend(f'finger2-{j}.R', Vector(n.side['R'][0]).cross(-Vector(n.side['R'][1])), .12) for j in (1, 2, 3)]; n.pose(Stand=1)
    def go(t, f):
        heed(n, t, 5, .10); q = 3 * ease((t - .8) / 2.4); i = min(2, int(q)); tip = way[i].lerp(way[i + 1], q - i)
        at = Vector((c.x - .10, c.y - .09, c.z + .86)); to = c + Vector((-.10, -.06, 0)); look(at, to, 0, .15, t, 135); L.data.dof.focus_distance = (at - to).length; return [rests(n, 'L', (-.34, c.y - .16, DESK.z + .010), (.10, .90, -.42), -1), n.hand('R', tip, (.02, .80, -.60), (.0, -.62, .78), .175)]
    return go
def s296():
    """Evening, the hall open to the west: a bag goes into the cabin, a rod over a shoulder"""
    doors = hangar(); hall_things(); dawn(Vector((.94, .28, .09)), 5., .5); e = parked(); L = camera(30, 5.); mesh('Out', *box(160, 9000, -6000, 6000, -.6, -.5), evening_water(), False); capes(4.5, -.5)
    for o, s in zip(doors, (-1, 1)): o.location.y = s * 5.6
    x, y = e.location.x, e.location.y; r = beside('Rauf', x - .55, y - 1.55, math.pi / 2, .10, .90); a = beside('You', x - 1.9, y - 2.5, .35, .02, .90); n = beside('Nigar', x + 1.9, y - 1.75, 2.6, .02, .90); bag, q = bring('Pack'); PARTS[bag.name] = q; rod = mesh('Rod', *tube([(0, 0, -.55), (0, 0, .2), (0, 0, 1.0), (0, .02, 1.75)], [.012, .009, .005, .002], 8), paint('Rod', (.20, .10, .04), .3)); rod.rotation_mode = 'QUATERNION'
    for b in (r, a, n): b.curl('L', .7, .55); b.curl('R', .7, .55); b.pose(Stand=1)
    lamp('AREA', (x + .5, y - 5.5, 3.2), (x - .3, y - 1.5, 1.2), 160, 1.6, (1., .80, .58))
    def go(t, f):
        k = ease((t - .5) / 1.3); at_ = Vector((x - .55, y - 1.12, 1.02)).lerp(Vector((x - .50, y - .92, 1.38)), k); bag.location = at_ + Vector((0, .16, -.05)); bag.rotation_quaternion = Euler((.1, 0, math.pi / 2)).to_quaternion(); heed(r, t, 8, -.02); heed(a, t, 2, .02, turn=.15); heed(n, t, 5, .0, turn=.1); hold_ = a.root.location + Vector((.24, -.22, .28)); rod.location = hold_; rod.rotation_quaternion = Euler((-.10, -.42, 0)).to_quaternion()
        w = [r.hand('L', at_ + Vector((-.15, .06, 0)), (.35, .92, .1), (-.9, .2, .3), .15), r.hand('R', at_ + Vector((.15, .06, 0)), (-.35, .92, .1), (.9, .2, .3), .15), a.hand('R', hold_, (.55, .2, .35), (.3, -.85, .3), .12), a.hand('L', a.root.location + Vector((.05, .30, -.10)), (.15, 0, -1), (0, 1, 0), .15), n.hand('R', n.root.location + Vector((-.10, .52, .35)), (-.1, 1., .2), (0, -.3, 1), .16), n.hand('L', n.root.location + Vector((-.05, -.28, -.10)), (-.1, 0, -1), (0, -1, 0), .15)]
        at = Vector((x - 2.6 + .10 * t, y - 6.6, 1.55)); to = Vector((x + .2, y - 1.0, 1.35)); look(at, to, 0, .15, t, 136); L.data.dof.focus_distance = (at - r.root.location).length; return [bag, rod, *w]
    return go
def s298():
    """Grey morning. He lies on the moss under the torn cloth, opens his eyes, looks to one side and to the other. Nobody"""
    light(SUN, 2.2); wood(); g = soil(*LAND_); F_ = Vector((LAND_[0], -LAND_[1], g)); hung(-.35, .55, .4); you = Body('You'); you.rider.bare = True; lie = Euler((0, 0, math.pi / 2)).to_quaternion() @ Euler((0, -math.pi / 2 + .10, 0)).to_quaternion(); you.root.location = F_ + Vector((0, .62, .17)); you.root.rotation_quaternion = lie; you.curl('L', .35, .3); you.curl('R', .35, .3); head = you.root.location + lie @ Vector((.08, 0, .72)); L = camera(40, 2.8); lamp('AREA', head + Vector((1.2, -1.0, 1.9)), head, 34, 1.4, (.86, .93, 1.))
    def go(t, f):
        rise = ease((t - 5.0) / 1.6); side = .55 * ease((t - 2.2) / .6) - 1.15 * ease((t - 3.8) / .8) + .60 * rise; you.root.rotation_quaternion = lie @ Euler((0, .42 * rise, 0)).to_quaternion(); you.bend('neck01', (0, 0, 1), side * .5); you.bend('head', (0, 0, 1), side * .6); you.bend('head', (0, 1, 0), .30 * rise); you.bend('spine01', (0, 1, 0), .02 * math.sin(2.4 * t) + .20 * rise); you.pose(f, Stand=1)
        for q in (f - 1, f, f + 1): you.rider.tell(q, (side * .5, .0), .3)
        w = [you.hand(k, you.root.location + Vector((s * .46, .02 + .05 * s, -.08)), Vector((s * .35, .9, -.1)), Vector((0, .1, 1)), .15) for k, s in (('L', -1), ('R', 1))]
        at = head + Vector((.34 + .06 * rise, .42 + .30 * rise, 1.05 + .18 * rise)); look(at, head + Vector((.03, .04 + .05 * rise, .02 + .16 * rise)), 0, .3, t, 138); L.data.dof.focus_distance = (at - head).length - .08; return [you.root, *w]
    return go
def s299():
    """From far: one small man at the edge of a great wood, mountains over it, no smoke and no roof. The name of the game stands here"""
    light(SUN, 2.6); island(2); island(1, (-160, -160, 344, 344), 'Near'); sea(); rivers(); firs((-900, -900, 900, 900), 1.); camera(28); x, y = LAND_; y_ = Body('You'); y_.rider.bare = True; y_.root.location = (x, -y, land(x, y) + .95); y_.root.rotation_quaternion = Euler((0, 0, .8)).to_quaternion()
    def go(t, f):
        y_.pose(f, Stand=1); at = Vector((x - 13 - .9 * t, -y - 15 - 1.1 * t, land(x, y) + 5.5 + 1.1 * t)); look(at, Vector((x + 22, -y + 26, land(x, y) + 5.5)), 0, .15, t, 139); return [y_.root]
    return go
SHOTS.update({n: globals()[f's{n}'] for n in (291, 292, 293, 294, 295, 296, 298, 299)}); SECONDS.update({291: 6, 292: 5.5, 293: 5, 294: 6, 295: 7, 296: 5.5, 298: 9, 299: 11}); EXPOSE.update({291: .2, 292: .2, 293: 0., 294: .2, 295: .15, 296: 1.1, 298: .5, 299: .3})
