# The opening's new beginning, 281 to 286: a voice in the wireless, three friends round a table, their faces, the empty place on the chart. Read by film.py after the endings; people are the Riders in their own clothes.
DESK = Vector((0, -.42, .84)); SET = Vector((-.60, -.42, .84)); SEEN = dict(You=(-.16, .13, -1.62), Nigar=(.36, .16, -1.75), Rauf=(.90, .12, -1.98)); TALL = dict(You=1.655, Nigar=1.555, Rauf=1.665)   # where each stands and which way they are turned
def meeting(who=('You', 'Nigar', 'Rauf'), chart=True, lean=.17, wireless=True):
    """The workshop with its lamp on: a table under it, the wireless at its left end, the three behind it"""
    workshop(); bench_things(); recorders(); dark((.10, .11, .13), .10); x, y, z = DESK; wood = surf('DeskTop', 'wood_table_worn', 1.2, (.80, .62, .47), None, .7); leg = surf('DeskLeg', 'rusty_painted_metal', .9, (.45, .55, .52), None, .4)
    for k in range(4): rounded(mesh(f'Desk{k}', *box(-1.0, 1.0, y - .42 + k * .212, y - .42 + k * .212 + .209, z - .04, z), wood, True), .003)
    mesh('DeskLegs', *join([box(a - .03, a + .03, b - .03, b + .03, 0, z - .04) for a in (-.9, .9) for b in (y - .34, y + .34)] + [box(-.93, .93, y - .35, y - .31, z - .12, z - .04)]), leg, False); w = old_set(SET + Vector((0, .10, 0)), 1.05) if wireless else None
    if chart: c = sheet('DeskChart', .84, .60, picture_on('DeskChart', kept('chart', new_chart) if wireless else kept('chart_plain', lambda: new_chart(hole=False)), .8), None, 60, lambda a, b: .0025 + .0018 * math.sin(9 * a + 2) * math.sin(7 * b) + .012 * max(0, abs(a) - .36) / .06 * max(0, b + .1)); c.location = Vector((.22, y - .02, z)); c.rotation_quaternion = Euler((0, 0, .06)).to_quaternion()
    tea_glass((.80, y + .02, z)); tea_glass((-.18, y - .32, z), .6); thing('screwdriver', (-.30, y - .22, z + .014), rot=(math.pi / 2, 0, .7)); thing('stationery_supplies', (.78, y + .30, z + .07), .4, 1., ('pencilcup',)) if False else None
    thing('hanging_industrial_lamp', (.18, y + .15, 2.02 + 1.36), 0., 1.); mesh('Bulb', *ball((.18, y + .15, 2.135), .034), paint('BulbLit', (1., .74, .46), .3, glow=60)); lamp('SPOT', (.18, y + .15, 2.06), (.18, y + .10, 0), 190, .06, (1., .72, .44), 2.5)
    lamp('AREA', (.9, -2.3, 2.35), (.35, .25, 1.45), 62, 1.3, (1., .80, .60)); lamp('AREA', (-2.4, 1.2, 2.5), (.3, .2, 1.5), 34, .7, (.50, .66, 1.)); lamp('AREA', (.6, 1.45, 2.6), (.2, WALL, 1.4), 24, .9, (1., .78, .52)); FINAL and dusty((6.7, 5.2, 3.), (0, -.55, 1.55), .010)   # the lamp; what comes back from the walls; the window; the bench behind
    out = {}
    for n in who: a = SEEN[n]; b = beside(n, a[0], a[1], a[2], lean, .97); b.pose(Stand=1); out[n] = b
    return w, out
def heed(b, t, seed, at=0., nod=0., turn=0.):   # somebody who listens: breath, a head that is never quite still
    b.bend('head', (0, 1, 0), at + .016 * wobble(seed, t, .7) + nod); b.bend('neck01', (0, 0, 1), .05 * wobble(seed + 1, t, .35) + turn); b.bend('spine01', (0, 1, 0), .012 * math.sin(1.6 * t + seed)); b.pose(round(t * FPS) + 1, Stand=1)
def rests(b, k, tip, way, s=1): return b.hand(k, Vector(tip), way, (0, .12 * s, 1), .165)
def dial(w, f, much):
    m = mats['SetDial'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; m.default_value = much; m.keyframe_insert('default_value', frame=f)
def all_hands(p, t):   # on the edge of the table, in front of each
    z = DESK.z + .010; o = []
    if 'You' in p: o += [rests(p['You'], 'L', (.02, -.21, z), (.05, -.90, -.42)), rests(p['You'], 'R', (-.36, -.20, z), (.10, -.90, -.42))]
    if 'Nigar' in p: o += [rests(p['Nigar'], 'L', (.52, -.21, z), (-.15, -.90, -.42)), rests(p['Nigar'], 'R', (.23, -.20, z), (.08, -.90, -.42))]
    if 'Rauf' in p: o += [rests(p['Rauf'], 'L', (.93, -.25, z), (-.45, -.80, -.42)), rests(p['Rauf'], 'R', (.68, -.20, z), (-.25, -.90, -.42))]
    return o
def s281():
    """Dark dial, a crackle; it lights up and a voice is in the room. Nothing else"""
    w, p = meeting(()); L = camera(50, 2.8); on_ = SET + Vector((0, .10, .15))
    def go(t, f):
        lit = ease((t - .7) / .25) * (1 - .35 * (1.15 < t < 1.25)); dial(w, f, .02 + 1.5 * lit * (1 + .10 * wobble(3, t, 9)))
        at = Vector((.30, -1.12, 1.12)).lerp(Vector((.12, -.96, 1.07)), ease(t / 7)); to = Vector((-.50, -.31, .985)); look(at, to, 0, .15, t, 101); L.data.dof.focus_distance = (at - on_).length; return all_hands(p, t)
    return go
def s282():
    """All three round the table, listening"""
    w, p = meeting(); L = camera(32, 4.)
    def go(t, f):
        dial(w, f, 1.5 * (1 + .10 * wobble(3, t, 9))); lean = .05 * ease((t - 1.) / 1.5); heed(p['You'], t, 2, -.02); heed(p['Nigar'], t, 5, .03 + lean); heed(p['Rauf'], t, 8, -.02 + lean)
        at = Vector((.95, -2.55, 1.62)).lerp(Vector((.80, -2.15, 1.56)), ease(t / 7)); to = Vector((.22, .1, 1.24)); look(at, to, 0, .18, t, 102); L.data.dof.focus_distance = (at - Vector((.4, .25, 1.5))).length; return all_hands(p, t)
    return go
def near_(n, seed, side, acts, lens=75):   # acts: from, over, head's turn, head's nod, eyes' yaw and pitch
    def shot():
        w, p = meeting(); L = camera(lens, 2.4); a = SEEN[n]; face = Vector((a[0] + .22 * math.cos(a[2]), a[1] + .22 * math.sin(a[2]), TALL[n]))
        def go(t, f):
            dial(w, f, 1.5 * (1 + .10 * wobble(3, t, 9))); v = list(acts[0][2:])
            for q in acts[1:]: k = ease((t - q[0]) / q[1]); v = [mix(x, y, k) for x, y in zip(v, q[2:])]
            for m, s in (('You', 2), ('Nigar', 5), ('Rauf', 8)): heed(p[m], t, s, v[1] if m == n else .02, turn=v[0] if m == n else 0.)
            for g in (f - 1, f, f + 1): p[n].rider.tell(g, (v[2], v[3]))
            at = face + Vector((side + .015 * t, -1.30 + .03 * t, .02)); look(at, face + Vector((.10 * (1 if side > 0 else -1), 0, -.045)), 0, .20, t, seed); L.data.dof.focus_distance = (at - face).length - .06; return all_hands(p, t)
        return go
    return shot
SHOTS[283] = near_('Nigar', 103, .10, ((0, 0, -.10, .10, -.05, -.28), (.7, .45, .40, -.20, .20, .10)))
SHOTS[284] = near_('Rauf', 104, -.34, ((0, 0, -.16, .08, -.20, -.22), (1.3, .5, -.10, -.20, -.10, .08)))
SHOTS[285] = near_('You', 105, .30, ((0, 0, -.18, .10, -.12, -.22), (1.9, .5, .20, -.22, .14, .10)))
def s286():
    """The chart from above: Rauf's finger goes from the coast over the sea and stops in a square with nothing in it"""
    was = SEEN['Rauf']; SEEN['Rauf'] = (.21, -1.00, math.pi / 2 + .5); w, p = meeting(('Rauf',), lean=.20); SEEN['Rauf'] = was; bpy.data.objects['DeskChart'].location.y -= .15; L = camera(40, 5.); n = p['Rauf']; c = Vector((.22, DESK.y - .17, DESK.z)); M_ = Euler((0, 0, .06)).to_matrix(); hole = c + M_ @ Vector((.168, .012, .006)); port = c + M_ @ Vector((-.275, .095, .006)); n.curl('R', 1.15, .7); [n.bend(f'finger2-{j}.R', Vector(n.side['R'][0]).cross(-Vector(n.side['R'][1])), .12) for j in (1, 2, 3)]; n.pose(Stand=1)
    def go(t, f):
        heed(n, t, 5, .10); q = ease((t - 1.) / 2.2); a = 3.6 * max(0, t - 3.5); tip = port.lerp(hole, q) + Vector((0, 0, .012 * math.sin(math.pi * q))) + Vector((.030 * math.cos(a) - .030, .030 * math.sin(a), 0)) * ease((t - 3.5) / .3)
        at = Vector((c.x + .01, c.y - .03, c.z + .90)); to = c + Vector((.01, .05, 0)); look(at, to, 0, .15, t, 106); L.data.dof.focus_distance = (at - to).length; return [rests(n, 'L', (-.14, c.y - .13, DESK.z + .010), (.10, .90, -.42), -1), n.hand('R', tip, (.02, .80, -.60), (.0, -.62, .78), .175)]
    return go
def s288(): return s10('You')
def s289():
    """On his back on the moss under the torn cloth: he opens his eyes, looks about, nobody. The wireless lies by his head"""
    light(SUN, 5.); wood(); g = soil(*LAND_); F_ = Vector((LAND_[0], -LAND_[1], g)); hung(-.35, .55, .4); you = Body('You'); you.rider.bare = True; lie = Euler((0, 0, math.pi / 2)).to_quaternion() @ Euler((0, -math.pi / 2 + .10, 0)).to_quaternion(); you.root.location = F_ + Vector((0, .62, .17)); you.root.rotation_quaternion = lie; you.curl('L', .35, .3); you.curl('R', .35, .3); head = you.root.location + lie @ Vector((.08, 0, .72)); r, _, _ = receiver(); r.location = F_ + Vector((.27, head.y - F_.y - .12, 0)); r.location.z = soil(r.location.x, -r.location.y) + .035; r.rotation_quaternion = Euler((0, -1.35, .9)).to_quaternion(); L = camera(40, 2.8); cloth_ = lamp('AREA', head + Vector((1.2, -1.0, 1.9)), head, 45, 1.2, (1., .90, .76))
    def go(t, f):
        look_ = .38 * ease((t - 1.9) / .6) - .80 * ease((t - 3.2) / .8); you.bend('neck01', (0, 0, 1), look_ * .5); you.bend('head', (0, 0, 1), look_ * .6); you.bend('spine01', (0, 1, 0), .02 * math.sin(2.4 * t)); you.pose(f, Stand=1)
        for q in (f - 1, f, f + 1): you.rider.tell(q, (look_ * .5, .0), .3)
        w = [you.hand(k, you.root.location + Vector((s * .46, .02 + .05 * s, -.08)), Vector((s * .35, .9, -.1)), Vector((0, .1, 1)), .15) for k, s in (('L', -1), ('R', 1))]
        at = head + Vector((.30, .34, .98 - .03 * t)); look(at, head + Vector((.03, -.02, .02)), 0, .3, t, 109); L.data.dof.focus_distance = (at - head).length - .08; return [you.root, *w]
    return go
def s290():
    """The wireless on the moss, framed like the first picture; its dial lights up and behind it a face turns"""
    light(SUN, 5.); wood(); g = soil(*LAND_); F_ = Vector((LAND_[0], -LAND_[1], g)); you = Body('You'); you.rider.bare = True; lie = Euler((0, 0, math.pi / 2)).to_quaternion() @ Euler((0, -math.pi / 2 + .02, 0)).to_quaternion(); you.root.location = F_ + Vector((0, .62, .125)); you.root.rotation_quaternion = lie; head = you.root.location + lie @ Vector((.08, 0, .72)); r, _, _ = receiver(); L = camera(50, 2.8); r.location = head + Vector((.36, -.17, 0)); r.location.z = soil(r.location.x, -r.location.y) + .06
    def go(t, f):
        if f == 1: print('HEAD', you.rider.arm.matrix_world, head, r.location)
        look_ = -1.05 * ease((t - 2.0) / .9); you.bend('neck01', (0, 0, 1), look_ * .6); you.bend('head', (0, 0, 1), look_ * .6); you.pose(f, Stand=1); [you.rider.tell(q, (look_ * .3, 0.), .3) for q in (f - 1, f, f + 1)]
        at = r.location + Vector((.62 - .012 * t, -.10, .10)); look(at, r.location + Vector((0, .075, .035)), 0, .2, t, 110); L.data.dof.focus_distance = (at - r.location).length; return [you.root]
    return go
for k in (281, 282, 286, 288, 289, 290): SHOTS[k] = globals()[f's{k}']
SECONDS.update({281: 7, 282: 7, 283: 4, 284: 4, 285: 4, 286: 6, 288: 5, 289: 6, 290: 7}); EXPOSE.update({k: .15 for k in range(281, 287)}); EXPOSE.update({288: .7, 289: .6, 290: .6})

_blow = SHOTS[7]
def s07_stops():
    """The blow, and then what it did: the propeller comes to a stand and a little smoke goes back from the engine; the last second is on it"""
    step = _blow(); e = next(o for o in bpy.data.objects if o.name in PARTS and 'Plane_Propeller' in PARTS[o.name]); p = PARTS[e.name]['Plane_Propeller']; q = p.copy(); q.data = p.data.copy(); q.name = 'Stopped'; S.collection.objects.link(q); q.rotation_mode = 'QUATERNION'; rest = p.rotation_quaternion.copy() if p.rotation_mode == 'QUATERNION' else p.rotation_euler.to_quaternion(); blade = next(m for m in bpy.data.materials if m.name.split('.')[0] == 'GX_Blade')
    for k, m in enumerate(q.data.materials): q.data.materials[k] = blade if m.name.startswith('Unseen') else m
    discs = [o for o in bpy.data.objects if o.name.split('.')[0] in ('Disc', 'DiscTip')]; sm = smoke(e, 46); fume = paint('Fume', (.16, .16, .17), 1., alpha=.22); [o.data.materials.clear() or o.data.materials.append(fume) for o in sm]; hit = .92; w = Vector((math.cos(HEAD), math.sin(HEAD), 0)); s = Vector((-w.y, w.x, 0))
    def go(t, f):
        out = step(t, f); u = t - hit; slow_ = u > .30
        for o, off in [(q, not slow_), (p, slow_)] + [(d, slow_) for d in discs]: o.hide_render = off; o.keyframe_insert('hide_render', frame=f)
        v = max(0, u - .30); q.rotation_quaternion = Euler((9.5 * (1 - math.exp(-2.4 * v)) + .30 * v * math.exp(-v), 0, 0)).to_quaternion() @ rest
        for k, o in enumerate(sm):
            a = k * .020; o.location = B(plane_at(u - a)) + w * 2.2 + Vector((0, 0, .80 + 1.5 * a)) + s * (.10 * wobble(k, 1.) + .5 * a) if u > .25 + a else Vector((0, 0, -900)); o.scale = [(.12 + .75 * a) * min(1, .3 + max(0, u - a) * .5)] * 3
        if u > 0:
            now = e.location + w * 2.9 + Vector((0, 0, .4)); k = 1 - math.exp(-1.1 * u); at = now + w * (7.5 - 3.7 * k) + s * (2.6 - .9 * k) + Vector((0, 0, -.7 + .45 * k)); look(at, now + Vector((0, 0, .25 - .1 * k)) - w * .2 - s * .35 * k, 0, 1.5 + 6 * math.exp(-3 * u), t, 16, 5.)
        return out + [q, *sm]
    return go
SHOTS[7] = s07_stops; SECONDS.update({4: 7.5, 6: 3, 7: 4.}); EXPOSE.update({4: .75, 6: .75, 15: 1.15, 16: 1.7})
