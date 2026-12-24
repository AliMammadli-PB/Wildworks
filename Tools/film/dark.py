# The same flight by night: shot 500 + n is shot n under a moon. Read by film.py after friends.py. The instruments light the faces, the wing tips carry their red and green,
# and everyone who jumps has a lamp on the harness that shines up into their cloth: three coloured lights that can be told apart from far.
DARK = False
LAMPS = dict(Blue=(.30, .58, 1.), Orange=(1., .52, .18), Torn=(.45, 1., .50))   # Rauf's, Nigar's, Əli's
MOONLIGHT, NIGHT_AIR = (.56, .72, 1.), (.016, .030, .062)
_light, _air, _plane, _canopy, _window, _mist = light, air, plane, canopy, window, mist
def light(sun=SUN, strength=4.2, sky=.55):
    if not DARK: return _light(sun, strength, sky)
    s = bpy.data.lights.new('Moon', 'SUN'); s.energy = 1.0; s.angle = math.radians(.6); s.color = MOONLIGHT; o = bpy.data.objects.new('Moon', s); S.collection.objects.link(o); o.rotation_euler = (-Vector((sun.x, sun.y, .62)).normalized()).to_track_quat('-Z', 'Y').to_euler(); night(4.2)
def air(m, far=None, rgb=None, much=.95): return _air(m, far, rgb or (NIGHT_AIR if DARK else (.52, .62, .74)), much)
def plane(*a, **k):
    e = _plane(*a, **k)
    if DARK:
        lamp('AREA', (.86, 0, .80), (.10, 0, 1.05), 2.6, (1.0, .16), (1., .70, .42), parent=e); lamp('AREA', (.0, 0, 1.40), (-.35, 0, .4), 1.1, .3, (1., .78, .55), parent=e)   # the instruments; the little lamp in the roof
        for y, rgb in ((5.45, (1., .06, .03)), (-5.45, (.05, 1., .25))): mesh('TipLight', *ball((.35, y, 1.40), .05), paint('Tip' + ('L' if y > 0 else 'R'), rgb, .4, glow=60), parent=e)
    return e
def canopy(name):   # by night all three are whole; the cloth is a dark shape with a breath of its lamp's colour in it, the lamp itself a small bright point
    if not DARK: return _canopy(name)
    e = _canopy('Blue' if name == 'Torn' else name); was = e.name; mesh('OwnLamp', *ball((.20, .10, .20), .035), paint('OwnLamp' + name, LAMPS[name], .4, glow=90), parent=e)
    if name == 'Torn':
        with bpy.data.libraries.load(str(ROOT / 'Art/film/CanopyTorn.blend')) as (have, want): want.materials = [m for m in have.materials if 'CanopyOlive' in m]
        q = PARTS.pop(was); e.name = 'CanopyGreen'; PARTS[e.name] = q; q['Canopy_Cloth'].data = q['Canopy_Cloth'].data.copy(); q['Canopy_Cloth'].data.materials[0] = want.materials[0]
    lamp('SPOT', (.10, 0, 2.5), (.1, 0, 7), 230, .05, LAMPS[name], 2.4, parent=e); lamp('POINT', (.62, .12, .15), (0, 0, .7), 2.2, .04, LAMPS[name], parent=e); return e
def window(e, at, to, watts):
    o = _window(e, at, to, watts * (.10 if DARK else 1.))
    if DARK: o.data.color = MOONLIGHT
    return o
def mist(*a, **k):
    if DARK: k['bright'] = .02
    return _mist(*a, **k)
for n_ in (3, 4, 6, 7, 8, 10, 12, 13, 14, 15, 16, 21, 22): SHOTS[500 + n_] = SHOTS[n_]; SECONDS[500 + n_] = SECONDS[n_]; EXPOSE[500 + n_] = 1.
SHOTS[788], SECONDS[788], EXPOSE[788] = SHOTS[288], SECONDS[288], 1.
def alarm(shot, at=(-.75, .10, 1.36)):   # the doors stand open: a red lamp over them, and enough of it to see who goes
    def made():
        go = shot(); e = next(o for o in bpy.data.objects if o.name in PARTS and 'Plane_Propeller' in PARTS[o.name]); lamp('AREA', at, (-.55, -.75, .8), 9, .25, (1., .20, .10), parent=e); lamp('AREA', (.35, .30, 1.30), (-.50, -.85, 1.0), 6, .3, (1., .80, .58), parent=e); return go
    return made
for n_ in (508, 510, 788): SHOTS[n_] = alarm(SHOTS[n_])
_three = SHOTS[521]
def s521():
    """By night Rauf has gone to sleep with his chin on his chest; Nigar flies; Əli looks out at the side and sees no light"""
    step = _three(); r = next(b for b in BODIES if b.who.startswith('Rauf')); y = next(b for b in BODIES if b.who.startswith('You'))
    def go(t, f):
        out = step(t, f); br = .02 * math.sin(1.5 * t); r.bend('neck01', (0, 1, 0), .34 + br); r.bend('head', (.35, 1, .25), .36 + br); r.rider.tell(f, (0, -.5), 0.); r.rider.shut = True; r.pose(f, Sit=1); k = ease((t - 1.6) / .8); y.bend('head', (0, 0, 1), .15 + .70 * k); y.bend('neck01', (0, 1, 0), .10 * k); y.rider.tell(f, (.25 * k, -.12 * k)); y.pose(f, Sit=1); return out
    return go
SHOTS[521] = s521
def carried_lamp(shot, watts, rgb, at=(.10, -.35, -.25)):   # the lamp of the one through whose eyes we look
    def made(): go = shot(); lamp('POINT', at, (0, 0, -3), watts, .05, rgb, parent=cam); return go
    return made
SHOTS[512] = carried_lamp(SHOTS[512], 14, (1., .84, .66)); EXPOSE[512] = 1.4
_birds = SHOTS[506]
def s506():   # the landing light is on: out of the dark they come white
    go = _birds(); e = next(o for o in bpy.data.objects if o.name in PARTS and 'Plane_Propeller' in PARTS[o.name]); lamp('SPOT', (2.6, -.5, -.35), (40, 0, 1.5), 60000, .1, (1., .95, .86), .9, parent=e); return go
SHOTS[506] = s506
_after = SHOTS[522]; SECONDS[522] = 5.5
def s522():
    """He looks after the two lights. The blue one goes out behind the ridge, then the orange one"""
    step = _after(); own = next(o for o in bpy.data.objects if o.name.startswith('CanopyGreen')); [setattr(o, 'scale', (.3, .3, .3)) for o in own.children if o.name.startswith('OwnLamp')]; c3 = canopy('Orange'); n = Body('Nigar'); n.rider.bare = True; T0 = 45.; m = Euler((0, 0, -1.42)).to_matrix(); y = next(b for b in BODIES if b.who.startswith('You')); r = next(b for b in BODIES if b.who.startswith('Rauf')); b2 = next(o for o in bpy.data.objects if o.name in PARTS and o.name.startswith('Canopy') and o is not c3 and any('Blue' in q.name for q in o.children_recursive)) if False else None
    blue = [o for o in bpy.data.objects if o.name in PARTS and o.type == 'EMPTY' and o.name.startswith('CanopyBlue')]
    def go(t, f):
        out = step(t, f); hang(c3, n.root, 'Nigar', T0 + t, f, 5, 17); p = y.root.location; w = riser_grip(n); n.pose(f, Hang=1)
        for cloth_, who_, off, gone in ((blue[0], r.root, Vector((-46 - 14 * t, 8 + 6 * t, 9.5 - 4.6 * t)), 1.15), (c3, n.root, Vector((-60 - 13 * t, 48 + 9 * t, 10.5 - 3.9 * t)), 2.15)):
            cloth_.location = who_.location = p + m @ off; s = 1. if t < gone else .0001; cloth_.scale = who_.scale = [s] * 3
        k = ease((t - .2) / .5); a = ease((t - 1.1) / .7); y.bend('head', (0, 1, 0), -.10 * k + .06 * a); y.bend('neck01', (0, 0, 1), .32 * k - .75 * a); y.rider.tell(f, (.18 * k - .40 * a, .06)); y.pose(f, Hang=1); return out + [c3, n.root, *w]
    return go
SHOTS[522] = s522
def moon(az, up, size=.9, bright=9.):   # a low moon that stands in the picture: the light comes from it, and those before it are black shapes with a bright edge
    d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(up)), math.cos(math.radians(az)) * math.cos(math.radians(up)), math.sin(math.radians(up)))); o = bpy.data.objects['Moon']; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.data.energy = 1.5; far = 30000.
    m = paint('MoonDisc', (1., .95, .84), 1., glow=bright); t = m.node_tree; b = t.nodes['Principled BSDF']; n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .0032; n.inputs['Detail'].default_value = 5.; g = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(g.outputs['Position'], n.inputs['Vector']); r = t.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = .42, .60; e[0].color, e[1].color = (.46, .46, .45, 1), (1., .95, .84, 1); t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs['Emission Color'])
    disc = mesh('Moon', *ball((0, 0, 0), far * math.tan(math.radians(size))), m, True); halo = mesh('Halo', *ball((0, 0, 0), far * math.tan(math.radians(size * 7))), glow_only('HaloAir', (.42, .56, .85), .16, reach=1e9), True)
    for q in (disc, halo): q.visible_shadow = q.visible_diffuse = q.visible_glossy = False
    return lambda: [setattr(q, 'location', cam.location + d * far) for q in (disc, halo)] and [disc, halo]
_drift = SHOTS[514]
def s514():
    """Three lamps part under a low moon; the cloths are black against it, the land lies nearly dark"""
    step = _drift(); follow = moon(21., 13.)
    def go(t, f): out = step(t, f); return out + follow()
    return go
SHOTS[514] = s514
_out = SHOTS[788]
def s788():   # his way out is seen from nearer and lower than Rauf's
    step = _out()
    def go(t, f): out = step(t, f); q = cam.rotation_quaternion; cam.data.lens = 27.; cam.location = cam.location + q @ Vector((.10, -.16, -.12)); cam.rotation_quaternion = q @ Euler((.07, .0, .05)).to_quaternion(); return out
    return go
SHOTS[788] = s788
def against_moon(shot, aside, up, energy=3.):   # the moon stands a little to one side in the picture, so that every cloud has a bright edge
    def made():
        go = shot(); go(0., 1); q = cam.rotation_quaternion @ Vector((0, 0, -1)); follow = moon(math.degrees(math.atan2(q.x, q.y)) + aside, up); bpy.data.objects['Moon'].data.energy = energy
        return lambda t, f: go(t, f) + follow()
    return made
SHOTS[503] = against_moon(SHOTS[503], 13., 5.5, 2.2); SHOTS[507] = against_moon(SHOTS[507], 24., 12., 2.4)
def s516():
    """From beside the trees: the green cloth comes down against the moon, the man under it breaks through the boughs and hangs"""
    light(SUN, 5.); wood(); x, y = LAND_; g = land(x, y); c = canopy('Torn'); you = Body('You'); you.rider.bare = True; you.rider.mood = 1.; dark_shoes(); camera(30); aim = Vector((x, -y, g + 6.)); at = Vector((x - 5.6, -y - 6.4, g + 4.4)); d = (aim - at).normalized(); follow = moon(math.degrees(math.atan2(d.x, d.y)) + 13, 24., 1.); bpy.data.objects['Moon'].data.energy = 2.2; rnd = random.Random(3); lamp('AREA', at + Vector((-1.5, 2.5, 3.)), aim, 260, 2., (.62, .78, 1.))
    side = -2.3 * d.cross(Vector((0, 0, 1))).normalized(); lamp('SPOT', at + Vector((0, 0, 1.2)), aim + side - Vector((0, 0, .5)), 1100, .5, (.70, .84, 1.))   # he hangs before the sky, not before the tree
    if FINAL: boughs(rnd, g)
    def go(t, f):
        q = max(0., t - .95); fall = 12.5 - 7.2 * t if q == 0 else 5.66 + .30 * math.exp(-3.5 * q) * math.cos(9 * q) - .30; sway = .10 * math.exp(-1.2 * q) * math.sin(5.5 * q) if q else .05 * wobble(4, t, 3.); d_ = max(0., t - 2.75); fall -= min(.38, 3.2 * d_ * d_) if d_ < .42 else .38 + 4.9 * (d_ - .42) ** 2; p = Vector((x + 2.4 * sway, -y, g + fall)) + side; r = Euler((sway, .6 * sway, -1.2 + .25 * math.sin(1.4 * t))).to_quaternion(); you.root.location = p; you.root.rotation_quaternion = r
        c.location = p; c.rotation_quaternion = r; s = 1 - .55 * ease(q / .8); c.scale = (s, s, 1 - .22 * ease(q / .9)); kick = .5 * math.sin(9 * t) * (1 if not q else math.exp(-2 * q)); you.bend('spine01', (0, 1, 0), .15 + .2 * kick); you.pose(f, Hang=.75, Sit=.25); w = riser_grip(you)
        look(at, Vector((x, -y, g + mix(7.6, 6.2, ease(t / 1.1)))), 0, .3 + 3. * math.exp(-5 * q) * (q > 0), t, 25, 1.6); return [you.root, c, *w, *follow()]
    return go
SHOTS[516] = s516; SECONDS[516] = 4.4; EXPOSE[516] = 1.2
