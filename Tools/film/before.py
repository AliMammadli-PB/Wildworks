# More of the time before the flight: the workshop. Read by prologue.py.
def spin(b, at, turn): b.root.location = at; b.root.rotation_quaternion = Euler((0, 0, turn)).to_quaternion(); return b.root
def stride(b, f, phase, much=1.):   # legs of one who walks; phase in steps, much 0 stands
    a = math.sin(math.pi * phase)
    for k, s in (('L', 1), ('R', -1)): b.bend('upperleg01.' + k, (0, 1, 0), -.42 * s * a * much); b.bend('lowerleg01.' + k, (0, 1, 0), (.10 + .55 * max(0, s * math.cos(math.pi * phase))) * much); b.bend('foot.' + k, (0, 1, 0), -.10 * much)
    b.pose(f, Stand=1)
def south(door=1.5):   # the wall the door is in
    p = surf('Plaster', 'worn_plaster_wall', 2.6, (.60, .66, .62), .85, .5); y = -3.2; mesh('South', *join([box(-3.5, -door, y - .12, y, 0, 3.2), box(door, 3.5, y - .12, y, 0, 3.2), box(-door, door, y - .12, y, 2.5, 3.2)]), p, False)
def chart_roll(name='Roll', long=.62, r=.026):   # a rolled chart lying along X, a thread round it
    from PIL import Image
    im = kept('chart', new_chart).convert('RGB').rotate(90, expand=True); v, f = [], []; turns, n = 4, 160
    for i in range(n + 1): u = i / n; a = 6.28318 * turns * u; q = r * (.62 + .38 * u); v += [(-long / 2 + .002 * math.sin(9 * u), q * math.cos(a), q * math.sin(a)), (long / 2 + .003 * math.sin(7 * u + 1), q * math.cos(a), q * math.sin(a))]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]; o = mesh(name, v, f, paint('RollPaper', (.74, .73, .68), .75)); o.modifiers.new('T', 'SOLIDIFY').thickness = .0004
    for x in (-.17, .18): mesh('Thread', *tube([(x + .001 * math.sin(5 * a), (r + .0014) * math.cos(a), (r + .0014) * math.sin(a)) for a in np.linspace(0, 6.28318, 40)], .0009, 6, False), paint('ThreadR', (.35, .04, .03), .8), parent=o)
    return o
def wall_clock_(at):
    """An iron wall clock with a second hand; returns what turns"""
    from PIL import Image, ImageDraw
    e = empty('Clock'); e.location = at; im = Image.new('RGB', (1024, 1024), (222, 214, 190)); d = ImageDraw.Draw(im); c = 512
    for k in range(60): a = math.radians(6 * k); r0 = 430 if k % 5 else 400; d.line((c + r0 * math.sin(a), c - r0 * math.cos(a), c + 462 * math.sin(a), c - 462 * math.cos(a)), (26, 24, 22), 6 if k % 5 else 16)
    for k in range(1, 13): a = math.radians(30 * k); d.text((c + 330 * math.sin(a), c - 330 * math.cos(a)), str(k), (26, 24, 22), font(92, True), 'mm')
    d.text((c, 660), 'BAKI', (110, 40, 30), font(40, True), 'mm'); up = Euler((math.pi / 2, 0, 0)).to_quaternion(); ax = Matrix.Rotation(math.pi / 2, 3, 'X'); n = 96
    a = Image.new('L', im.size, 0); ImageDraw.Draw(a).ellipse((4, 4, 1020, 1020), 255); im.putalpha(a); m = picture_on('ClockFace', im, .5, alpha=True); q = sheet('Face', .27, .27, m, e, 2); q.location = (0, -.030, 0); q.rotation_quaternion = up; mesh('Case', *shifted(lathe([(.150, 0), (.156, .010), (.156, .040), (.150, .050), (.142, .050), (.138, .046), (.137, .031)], n), (0, 0, 0), ax), paint('ClockIron', (.05, .08, .075), .42, .3), parent=e)
    mesh('Pane', *shifted(lathe([(.140, .044), (.09, .0465), (.0005, .048)], n), (0, 0, 0), ax), glass('Pane', (1, 1, 1), .02, 1.05), parent=e); out = []
    for k, (l, w, y, col_) in enumerate(((.070, .0055, -.033, 'HandDark'), (.108, .0038, -.035, 'HandDark'), (.115, .0012, -.037, 'KeyRed'))): h = empty(f'Hand{k}', e); h.location = (0, y, 0); mesh('HandPlate', *box(-w, w, -.0005, .0005, -.022, l), paint(col_, (.03, .028, .026) if k < 2 else (.50, .035, .02), .4), False, h); out.append(h)
    return out
def tell(h, sec):   # seconds after 23:00
    m = sec // 60 + ease((sec % 60) / .18) * 0; a = (11 + m / 60) * math.pi / 6, m * math.pi / 30, (sec - .85 * (1 - ease((sec % 1) / .12)) if sec % 1 < .12 else math.floor(sec)) * math.pi / 30
    for o, q in zip(h, a): o.rotation_quaternion = Euler((0, q, 0)).to_quaternion()
    return h
def palm_of(tip, way, back, up=.016, along=.105): d = Vector(way).normalized(); b = Vector(back); b = (b - d * b.dot(d)).normalized(); return Vector(tip) - d * along - b * up

def s101():
    """A strip of light under the door, boots that stop in it, the knock, and the door goes up"""
    workshop(); bench_things(); recorders(); work_light(90); south(); door, up = roller_door(3., 2.5, (0, -3.2, 0)); wet = surf('Quay', 'hangar_concrete_floor', 3., (.30, .32, .34), .16, .5); mesh('QuayGround', *box(-14, 14, -20, -3.2, -.2, -.004), wet, False); L = camera(35, 2.8)
    lamp('AREA', (0, -2.2, 2.2), (0, -3.6, 0), 130, 1.4, (1., .66, .36)); [lamp('AREA', (x, -2.75, .30), (x, -5., -.25), 9, .5, (1., .66, .36)) for x in np.linspace(-1.3, 1.3, 10)]; lamp('SPOT', (-7, -9, 7), (1, -3.2, 1), 160, .3, (.45, .62, 1.), 1.2); dark((.012, .018, .035), .5); FINAL and dusty((8, 6, 3.4), (0, -5.5, 1.6), .0025)
    n = Body('NigarWork'); r = chart_roll(); k0 = 2.5
    def go(t, f):
        w = ease(t / 2.1); phase = 4 * min(1, t / 2.1); at = Vector((-.95, -5.1, .905)).lerp(Vector((.05, -3.80, .905)), w); way = math.atan2(1.3, 1.0) if t < 2.1 else 0; a = mix(math.atan2(1.30, 1.0), math.pi / 2, ease((t - 1.4) / .7)); stride(n, f, phase, 1 - ease((t - 1.5) / .6)); out = [spin(n, at, a)]
        tap = sum(math.exp(-((t - k0 - q) / .05) ** 2) for q in KNOCK[:3]); ready = ease((t - 1.9) / .5) * (1 - ease((t - 3.9) / .5)); down = ease((t - 3.9) / .7); tip = Vector((at.x + .24, at.y + .30 - .22 * down, 1.05 - .25 * down)).lerp(Vector((.24, -3.31 + .045 - .09 * (1 - tap), 1.36)), ready); out.append(n.hand('R', tip, Vector((-.1, .9 - .7 * down, .5 * ready - .3 - .8 * down)), Vector((.1, -.4, 1)).lerp(Vector((.9, .1, .1)), down), .12))
        s = Vector((math.cos(a + math.pi / 2), math.sin(a + math.pi / 2), 0)); g = Vector((math.cos(a), math.sin(a), 0)); hold_ = at + s * .24 + g * .10 + Vector((0, 0, .16)); r.location = hold_; r.rotation_quaternion = Euler((0, -.35, a)).to_quaternion(); out += [r, n.hand('L', hold_ + g * .04 + Vector((0, 0, -.03)), g * .9 + s * -.2, s, .15)]
        u = ease((t - 5.0) / 1.9); up(.040 + 2.3 * u); q = ease((t - 5.1) / 1.9); look(Vector((.62, -6.35, .20 + 1.05 * q)), Vector((.05, -3.2, .30 + .80 * q)), 0, .10, t, 6); L.data.dof.focus_distance = 2.9; return out + [door]
    return go
def s103():
    """The third saucer holds screws. Rauf turns the hand over and pours them in"""
    workshop(); bench_things(); work_light(); L = camera(70, 2.8); tea_glass((-.13, 1.42, TOP)); tea_glass((.15, 1.47, TOP), .7); s = saucer((-.40, 1.40, TOP)); s.rotation_mode = 'QUATERNION'; r = random.Random(4); sc = screws(17); lie = []
    for k, o in enumerate(sc): a, q = r.uniform(0, 6.28), .022 * math.sqrt(r.random()); lie.append((Vector((q * math.cos(a), q * math.sin(a), .0072 + .0032 * (k % 3) * (q < .014))), Euler((math.pi / 2 + r.uniform(-.15, .15), 0, r.uniform(0, 6.28))).to_quaternion(), Vector((r.uniform(-.017, .017), r.uniform(-.019, .019), .003 * (k % 3))), Euler((math.pi / 2 + r.uniform(-.3, .3), 0, r.uniform(0, 6.28))).to_quaternion()))
    y_ = beside('You', -.66, .80, math.pi / 2 - .15, .22); y_.pose(Stand=1); b = beside('Rauf', .28, .82, math.pi / 2 + .55, .26); b.curl('R', .35, .3); b.curl('L', .45, .5); b.pose(Stand=1); home = Vector((-.40, 1.40, TOP))
    def go(t, f):
        near = ease(t / 1.1); y_.curl('R', mix(.30, .16, ease((t - 1.9) / .6)) + .22 * ease((t - 4.7) / .8), .25); y_.pose(f, Stand=1); up_ = ease((t - 1.9) / .75)   # the palm turned up
        tip = Vector((-.55, 1.18, .97)).lerp(home + Vector((-.012, -.006, .040)), near).lerp(Vector((-.36, 1.33, .90)), up_); way = Vector((.30, .90, mix(-.42, .02, up_))); back = Vector((math.sin(math.pi * up_) * .9, -.1, math.cos(math.pi * up_))); out = [y_.hand('R', tip, way, back, .165)]
        p = palm_of(tip, way, back); lift = ease((t - 2.75) / .7); tilt = ease((t - 3.45) / .8) * 1.15; s.location = home.lerp(p + Vector((.055, .035, .085)), lift); s.rotation_quaternion = Quaternion((.25, -.97, 0), -tilt * 1.); out.append(s); edge = s.location
        out.append(b.hand('L', edge + Vector((.035, .012, .012)).lerp(Vector((.03, .01, .012)), lift) + Vector((.10, .02, .05)) * (1 - ease((t - 1.9) / .8)), Vector((-.95, .20, -.25)), Vector((.1, -.35, .9)), .150))
        hold_ = ease((t - 1.45) / .45) * (1 - ease((t - 2.85) / .5)); out.append(b.hand('R', Vector((.10, 1.18, .93)).lerp(tip - way.normalized() * .13 + Vector((.02, .0, .02)), hold_), Vector((-.95, .15, -.15)), Vector((.1, -.2, 1)), .160))
        for k, (o, (a, qa, c, qb)) in enumerate(zip(sc, lie)):
            go_ = 3.72 + .045 * k; fall = min(1, max(0, (t - go_) / .16)); start = s.location + s.rotation_quaternion @ (a + Vector((-.035, 0, .002)) * ease((t - 3.5) / .4)); end = p + c; o.location = start.lerp(end, fall) + Vector((0, 0, -.03 * fall * (fall - 1))); o.rotation_quaternion = (s.rotation_quaternion @ qa).slerp(qb, fall); out.append(o)
        at = Vector((-.22, 2.00, 1.36)); to = Vector((-.37, 1.30, .925)); look(at + Vector((0, -.03 * t / 6, 0)), to, 0, .12, t, 9); L.data.dof.focus_distance = (at - to).length; return out
    return go
def s104():
    """The door goes down behind, pushed by a foot; an orange sleeve lays a rolled chart on the bench and is handed the third earpiece"""
    workshop(); work_light(); south(); door, up = roller_door(3., 2.5, (0, -3.2, 0)); L = camera(50, 2.8); r = chart_roll(); h = headphones(); n = Body('NigarWork'); n.curl('R', .45, .5); n.curl('L', .45, .5); b = beside('Rauf', -.72, 1.02, .55, .12); b.curl('R', .7, .7); b.pose(Stand=1); lamp('AREA', (.4, -1.8, 2.9), (0, -3, 0), 40, 1., (1., .66, .36)); thing('retro_multimeter', (-.30, 1.66, TOP), 2.6, .95); thing('small_oil_can_01', (-.55, 1.52, TOP), 1.2, .75)
    lay = Vector((.16, 1.44, TOP + .029))
    def go(t, f):
        w = ease((t - 1.0) / 1.9); at = Vector((.15, -2.72, .905)).lerp(Vector((.12, .80, .905)), w); stride(n, f, 5 * min(1, max(0, (t - 1.) / 1.9)), ease((t - 1.) / .3) * (1 - ease((t - 2.4) / .5))); up(.42 * (1 - ease((t - .15) / .55))); out = [door]
        if t < 1.: kick = math.sin(math.pi * min(1, max(0, t / .9))); n.bend('upperleg01.R', (0, 1, 0), .35 * kick); n.bend('lowerleg01.R', (0, 1, 0), .55 * kick); n.pose(f, Stand=1)
        out.append(spin(n, at, math.pi / 2)); d = ease((t - 2.5) / .7); carry = at + Vector((0, .36, .14)); r.location = carry.lerp(lay, d); r.rotation_quaternion = Euler((0, 0, mix(.5, .08, d))).to_quaternion(); out.append(r); out.append(n.hand('R', r.location + Vector((.17, -.01, .034)), (-.2, .93, -.25), (.2, .2, 1), .165))
        g = ease((t - 3.0) / .9); give = ease((t - 4.) / .7); m = Vector((-.45, 1.36, .93)).lerp(Vector((-.14, 1.32, .99)), g); m2 = m.lerp(Vector((-.10, 1.20, 1.00)), give); h.location = m2 + Vector((.02, 0, -.075)); h.rotation_quaternion = Euler((0, .15 * math.sin(5 * t), .6)).to_quaternion(); out.append(h)
        out.append(b.hand('R', m + Vector((.0, 0, .022)) + Vector((-.16, -.05, -.02)) * give, (.93, .25, -.05), (-.1, .2, 1), .125)); take = ease((t - 3.3) / .7); out.append(n.hand('L', (r.location + Vector((-.17, -.01, .034))).lerp(m2 + Vector((.03, .02, .022)), take), Vector((.1, .93, -.22)).lerp(Vector((-.35, .92, .05)), take), Vector((-.1, .1, 1)), mix(.165, .13, take)))
        at_ = Vector((.55, 2.02, .985)); to = Vector((mix(.18, .02, ease((t - 2.8) / 1.2)), mix(-2.6, 1.0, ease((t - 1.5) / 1.4)), mix(.42, .93, ease((t - 1.5) / 1.4)))); look(at_, to, 0, .12, t, 4); L.data.dof.focus_distance = mix(3.4, .62, ease((t - 1.6) / 1.)); return out
    return go
def s105():
    """23:16. Down from the clock to two recorders whose needles move alike"""
    workshop(); bench_things(); work_light(70, (.55, 1.40, 1.98)); m = recorders(); spares(); h = wall_clock_((.69, WALL, 1.80)); L = camera(85, 3.2); lamp('SPOT', (.3, .4, 2.6), (.69, WALL, 1.8), 14, .2, (1., .72, .45), .5)
    def go(t, f):
        k = ease((t - 1.9) / 1.9); at = Vector((.69, -.62, 1.62)).lerp(Vector((.70, -.62, 1.26)), k); to = Vector((.69, WALL, 1.80)).lerp(Vector((.70, 1.80, 1.02)), k); look(at, to, 0, .08, t, 11); L.data.dof.focus_distance = (at - to).length; much = .42 + .22 * wobble(3, t, 3) + .10 * wobble(8, t, 7); cough = .4 * math.exp(-((t - 4.9) / .12) ** 2); out = tell(h, 15 * 60 + 58.95 + t)
        for q in m: reels_at(q, t, 1. if q is m[0] else 1.35); out += [*q[1], *needles(q, much + cough)]
        return out
    return go
def keys_at(m, k): return m[0].matrix_basis @ Vector((.020 + k * .0265, -.20, .050))
def s106():
    """His hand over the stop key; it does not press"""
    workshop(); bench_things(); work_light(70, (.55, 1.30, 1.98)); m = recorders(); spares(); L = camera(85, 2.8); b = beside('Rauf', .98, 1.08, math.pi / 2 + .55, .20); b.curl('R', .5, .5); b.bend('finger2-1.R', (0, 1, 0), 0); b.pose(Stand=1); bpy.context.view_layer.update(); at_ = keys_at(m[0], 3)
    def go(t, f):
        near = ease(t / 1.1); back = ease((t - 2.6) / .9); tip = at_ + Vector((.05, -.10, .10)).lerp(Vector((-.012, -.012, .022 + .003 * wobble(2, t, 1.5))), near) + Vector((.02, -.04, .035)) * back; out = [b.hand('R', tip, (-.42, .80, -.42), (.25, .35, .9), .165), b.hand('L', (.72, .98, .72), (.1, .35, -.9), (-.8, .3, .3), .16)]
        for q in m: reels_at(q, t, 1. if q is m[0] else 1.35); out += [*q[1], *needles(q, .42 + .22 * wobble(3, t + 4, 3))]
        at = Vector((.08, 1.06, 1.05)); to = at_ + Vector((-.01, 0, .03)); look(at, to, 0, .12, t, 13); L.data.dof.focus_distance = (at - to).length; return out
    return go
def s107():
    """The knock on the tape: both needles jump, a screw falls; the picture stays on the hand"""
    workshop(); bench_things(); work_light(70, (.30, 1.25, 1.98)); m = recorders(); L = camera(100, 3.5); y_ = beside('You', .98, 1.02, math.pi / 2 + .75, .16); y_.curl('R', .13, .10); y_.pose(Stand=1); r = random.Random(9); sc = screws(9, 5); q_ = [(Vector((r.uniform(-.022, .016), r.uniform(-.018, .030), .003 + .002 * (k % 2))), Euler((math.pi / 2 + r.uniform(-.3, .3), 0, r.uniform(0, 6.28))).to_quaternion()) for k in range(9)]; q_[0] = (Vector((.040, .022, .006)), q_[0][1])
    way, back = Vector((-.86, .50, .05)), Vector((-.12, .22, -1)); base = Vector((.40, 1.40, 1.035)); k0 = .7
    def go(t, f):
        start_ = sum(.006 * math.exp(-max(0, t - k0 - q) / .09) * (t > k0 + q) for q in KNOCK[:3]); close = ease((t - 2.4) / 1.2); y_.curl('R', .13 + .16 * close, .10 + .12 * close); y_.pose(f, Stand=1); tip = base + Vector((0, .0008 * wobble(5, t, 3), -start_)); out = [y_.hand('R', tip, way, back, .165)]; p = palm_of(tip, way, back)
        for k, (o, (a, qa)) in enumerate(zip(sc, q_)):
            fall = max(0, t - k0 - .26) if k == 0 else 0; o.location = p + a + Vector((.12 * fall, .03 * fall, -4.9 * fall * fall)); o.rotation_quaternion = Quaternion((.6, .5, .6), 14 * fall) @ qa; out.append(o)
        hit = max(math.exp(-max(0, t - k0 - q) / .10) * (t >= k0 + q - .02) for q in KNOCK[:3])
        for q in m: reels_at(q, t, 1. if q is m[0] else 1.35); out += [*q[1], *needles(q, .10 + .9 * hit)]
        at = Vector((.40, .78, 1.33)); to = p + Vector((-.035, .02, 0)); look(at, to, 0, .10, t, 14); L.data.dof.focus_distance = (at - to).length; return out
    return go
def s108():
    """A shadow nods; Rauf's hand pushes his own tea over"""
    workshop(); bench_things(); work_light(38); old_set((-.22, 1.95, TOP), .10); L = camera(50, 2.); fa, bl = fan((-.80, 1.72, TOP), -.35, .78); m = recorders(); one = tea_glass((-.13, 1.42, TOP), .12); g = tea_glass((.42, 1.45, TOP), .75); lamp('SPOT', (-.75, -1.2, 2.35), (-.2, 1.7, .9), 230, .03, (1., .62, .34), .9)
    y_ = beside('You', -.42, .52, math.pi / 2, .10); b = beside('Rauf', .92, .86, math.pi / 2 + .45, .24); b.curl('R', .4, .4); b.curl('L', .38, .3); b.pose(Stand=1)
    def go(t, f):
        nod = sum(math.exp(-((t - q) / .22) ** 2) for q in (1.3, 1.95)); y_.bend('neck01', (0, 1, 0), .30 * nod + .08); y_.bend('head', (0, 1, 0), .22 * nod); y_.pose(f, Stand=1); s = ease((t - 2.9) / 1.5); g.location = Vector((.42, 1.45, TOP)).lerp(Vector((.06, 1.40, TOP)), s); near = ease((t - 2.2) / .6); off = ease((t - 4.7) / .8); tip = g.location + Vector((.052, -.004, .022)) + Vector((.14, -.10, .06)) * (1 - near) + Vector((.16, -.08, .05)) * off
        out = [g, b.hand('L', tip, (-.93, .30, -.16), (.1, -.1, 1), .160)]; bl.rotation_quaternion = Euler((29. * t, 0, 0)).to_quaternion(); out.append(bl); reels_at(m[0], t); out += [*m[0][1], *needles(m[0], .4 + .2 * wobble(3, t, 3))]
        at = Vector((.12, .52, 1.03)); to = Vector((-.02, 1.5, .90)); look(at, to, 0, .12, t, 15); L.data.dof.focus_distance = (at - Vector((.05, 1.42, .86))).length; return out
    return go
