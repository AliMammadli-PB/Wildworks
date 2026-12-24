# The same flight by night: shot 500 + n is shot n under a moon. Read by film.py after friends.py. The instruments light the faces, the wing tips carry their red and green,
# and everyone who jumps has a lamp on the harness that shines up into their cloth: three coloured lights that can be told apart from far.
DARK = False
MOONLIGHT, NIGHT_AIR = (.56, .72, 1.), (.016, .030, .062)
_light, _air, _plane, _canopy, _window, _mist = light, air, plane, canopy, window, mist
def light(sun=SUN, strength=4.2, sky=.55):
    if not DARK: return _light(sun, strength, sky)
    s = bpy.data.lights.new('Moon', 'SUN'); s.energy = .85; s.angle = math.radians(.6); s.color = MOONLIGHT; o = bpy.data.objects.new('Moon', s); S.collection.objects.link(o); o.rotation_euler = (-Vector((sun.x, sun.y, .62)).normalized()).to_track_quat('-Z', 'Y').to_euler(); night(5.5)
def air(m, far=None, rgb=None, much=.95): return _air(m, far, rgb or (NIGHT_AIR if DARK else (.52, .62, .74)), much)
def plane(*a, **k):
    e = _plane(*a, **k)
    if DARK:
        lamp('AREA', (.86, 0, .80), (.10, 0, 1.05), 2.6, (1.0, .16), (1., .70, .42), parent=e); lamp('AREA', (.0, 0, 1.40), (-.35, 0, .4), 1.1, .3, (1., .78, .55), parent=e)   # the instruments; the little lamp in the roof
        for y, rgb in ((5.45, (1., .06, .03)), (-5.45, (.05, 1., .25))): mesh('TipLight', *ball((.35, y, 1.24), .05), paint('Tip' + ('L' if y > 0 else 'R'), rgb, .4, glow=60), parent=e)
    return e
def canopy(name):
    e = _canopy(name)
    if DARK: lamp('SPOT', (.10, 0, 2.5), (.1, 0, 7), 1500, .05, (1., .90, .76), 2.4, parent=e); lamp('POINT', (.62, .12, .15), (0, 0, .7), 1.6, .04, (1., .84, .66), parent=e)
    return e
def window(e, at, to, watts):
    o = _window(e, at, to, watts * (.10 if DARK else 1.))
    if DARK: o.data.color = MOONLIGHT
    return o
def mist(*a, **k):
    if DARK: k['bright'] = .05
    return _mist(*a, **k)
for n_ in (3, 4, 6, 7, 8, 10, 12, 13, 14, 15, 16, 21, 22): SHOTS[500 + n_] = SHOTS[n_]; SECONDS[500 + n_] = SECONDS[n_]; EXPOSE[500 + n_] = 1.
SHOTS[788], SECONDS[788], EXPOSE[788] = SHOTS[288], SECONDS[288], 1.
