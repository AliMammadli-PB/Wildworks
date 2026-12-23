# The 123 s before the flight, shots P1 to P22 of design/kino/kadrlar-0.9.1.md, here as 101 to 122. Read into film.py's own names after its other shots.
exec(compile((Path(__file__).parent / 'props.py').read_text(encoding='utf-8'), 'props.py', 'exec'), globals())
Body.LOOK.update({k + 'Work': 'Crew' + k for k in ('Rauf', 'Nigar', 'You')})
SECONDS.update({101: 7, 102: 4, 103: 6, 104: 5, 105: 6.5, 106: 3.5, 107: 4, 108: 6, 109: 6, 110: 5, 111: 5.5, 112: 3.5, 113: 11, 114: 6, 115: 4.5, 116: 5, 117: 6.5, 118: 5, 119: 4.5, 120: 5, 121: 6, 122: 7.5})
KNOCK = (0., .22, .97, 2.07)   # two quick, one apart, the answer

# ---- the workshop: the bench along its north wall, the door in the south one. X east, Y north; the bench's top at .80
TOP = .80; WALL = 2.12
def workshop(bench=True, door=False):
    plaster = surf('Plaster', 'worn_plaster_wall', 2.6, (.60, .66, .62), .85, .5); floor = surf('Floor', 'concrete_floor_worn_001', 2.4, (.62, .60, .57), None, .5)
    mesh('FloorS', *box(-3.4, 3.4, -3.2, WALL, -.1, 0), floor, False); mesh('North', *box(-3.4, 3.4, WALL, WALL + .1, 0, 3.1), plaster, False); mesh('East', *box(3.4, 3.5, -3.2, WALL, 0, 3.1), plaster, False); mesh('West', *box(-3.5, -3.4, -3.2, WALL, 0, 3.1), plaster, False); mesh('Ceiling', *box(-3.4, 3.4, -3.2, WALL, 3.1, 3.2), plaster, False)
    if not bench: return
    wood = surf('BenchTop', 'wood_table_worn', 1.1, (.62, .50, .40), None, .7); leg = surf('BenchLeg', 'rusty_painted_metal', .9, (.45, .55, .52), None, .4)
    for k in range(4): rounded(mesh(f'Plank{k}', *box(-1.75, 1.75, 1.26 + k * .212, 1.26 + k * .212 + .209, TOP - .045, TOP), wood, True), .003).location.y = 0
    for x in (-1.6, 0, 1.6): mesh('Leg', *join([box(x - .03, x + .03, y - .03, y + .03, 0, TOP - .045) for y in (1.33, 2.02)] + [box(x - .025, x + .025, 1.33, 2.02, TOP - .10, TOP - .045)]), leg, False)
    board = surf('PegBoard', 'plywood', 1.2, (.50, .40, .30), .8, .3); mesh('Board', *box(-1.72, .12, WALL - .02, WALL, 1.02, 1.95), board, False)
    shelf = rounded(mesh('Shelf', *box(-1.75, .1, WALL - .27, WALL, 1.60, 1.625), wood, True), .003)
def bench_things():
    """What always lies there. Everything old, mended or half open"""
    thing('Television_01', (-1.42, 1.84, TOP), .32, .95); thing('vintage_radio_transceiver', (-.93, 1.86, TOP), 0., .85, ('vintage_radio_transceiver',)) if False else None
    thing('boombox', (-1.30, 1.98, 1.625), .05, .8); thing('portable_cassette_player', (-.72, 1.96, 1.695), .3, 1.); thing('cassette_player', (-.45, 1.97, 1.625 + .11), -.2, 1.); thing('cardboard_box_01', (-.13, 1.97, 1.63), .1, .55); thing('retro_multimeter', (-1.0, 1.93, TOP), .25, .95); thing('circuit_board', (-.62, 1.52, TOP + .012), .5, .5); thing('screwdriver', (-.80, 1.44, TOP + .014), rot=(math.pi / 2, 0, 1.1)); thing('pliers', (-.50, 1.36, TOP + .012), rot=(math.pi / 2, 0, .5))
    thing('small_oil_can_01', (-1.02, 1.62, TOP), 2.2, .75); thing('stationery_supplies', (.06, 1.93, TOP + .07), .4, 1., ('pencilcup', 'pencil_old', 'pen_blue')) if False else None; thing('bench_vice_01', (1.52, 1.45, TOP + .06), -1.6, .13) if False else None; thing('metal_toolbox', (1.55, 1.90, TOP), -.25, .8)
    for k, (n, x, z, r) in enumerate((('combination_wrench', -1.55, 1.38, 0), ('pliers', -1.38, 1.45, 0), ('screwdriver', -1.26, 1.44, 0), ('flathead_screwdriver', -1.14, 1.42, 0), ('combination_wrench', -.98, 1.38, .06), ('pliers', -.62, 1.44, .05), ('flathead_screwdriver', -.48, 1.42, 0))): thing(n, (x, WALL - .035, z), rot=(math.pi / 2, 0, 0) if 'wrench' in n else (0, 0, 0)); mesh('Peg', *tube([(x, WALL - .01, z + (.03 if 'wrench' not in n else .12)), (x, WALL - .055, z + (.03 if 'wrench' not in n else .12))], .003, 6), paint('Steel', (.42, .41, .39), .33, 1.))
def old_set(at, turn=0.):   # a wooden wireless with a lit dial: our own
    e = empty('Wireless'); e.location = at; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion(); from PIL import Image, ImageDraw
    w = surf('SetWood', 'wood_table_worn', .7, (.60, .33, .17), .3, .15, coat=.5); rounded(mesh('Box', *box(-.23, .23, -.20, 0, 0, .29), w, True, e), .022, 5); im = Image.new('RGB', (1024, 256), (236, 178, 96)); d = ImageDraw.Draw(im)
    for j, row in enumerate((('BAKI', 'TBİLİSİ', 'AŞQABAD', 'TEHRAN', 'ANKARA'), ('6', '7', '9', '12', '16', '25', '49'))): [d.text(((i + .5) * 1024 / len(row), 60 + 120 * j), s, (60, 25, 10), font(34, True), 'mm') for i, s in enumerate(row)]; d.line((20, 118 + 2 * j, 1004, 118 + 2 * j), (60, 25, 10), 3)
    q = sheet('Dial', .36, .075, picture_on('SetDial', im, .4, glow=.55), e, 2); q.location = (0, -.2015, .085); q.rotation_quaternion = Euler((math.pi / 2, 0, 0)).to_quaternion(); mesh('Hand', *box(.03, .0315, -.2032, -.2022, .05, .12), paint('KeyRed', (.50, .035, .02), .35), False, e); cl = surf('SetCloth', 'rough_linen', .12, (.55, .42, .26), .95, .6); mesh('Cloth', *box(-.195, .195, -.2012, -.19, .14, .265), cl, False, e); mesh('Bars', *join([box(-.2, .2, -.206, -.2, z, z + .006) for z in (.17, .20, .23)]), paint('Gilt', (.62, .40, .13), .28, 1.), False, e)
    for x in (-.19, .19): mesh('SetKnob', *shifted(lathe([(.017, 0), (.016, .014), (.0005, .016)], 32), (x, -.2, .030), Matrix.Rotation(math.pi / 2, 3, 'X')), paint('Bakelite', (.06, .025, .015), .25), parent=e)
    return e
def work_light(watts=55, at=(-.15, 1.50, 1.98)):   # one warm lamp over the bench, the rest dark
    dark((.03, .045, .08), .10); thing('hanging_industrial_lamp', (at[0], at[1], at[2] + 1.36), 0., 1.); lamp('SPOT', (at[0], at[1], at[2] + .045), (at[0], at[1], 0), watts * 3, .045, (1., .66, .36), 2.35); mesh('Bulb', *ball((at[0], at[1], at[2] + .115), .032), paint('BulbLit', (1., .70, .40), .3, glow=60)); FINAL and dusty((6.7, 5.2, 3.), (0, -.55, 1.55), .018)
    lamp('AREA', (2.9, -2.4, 2.3), (0, 1, 1), 26, 1.2, (.40, .58, 1.))   # the night through the door's cracks
def reels_at(m, t, speed=1.): m[1][0].rotation_quaternion = m[1][1].rotation_quaternion = Euler((0, 1.9 * t * speed, 0)).to_quaternion()
def needles(m, much): [setattr(n, 'rotation_quaternion', Euler((0, math.radians(-44 + 88 * min(1, max(0, much))), 0)).to_quaternion()) for n in m[2]]; return m[2]
def recorders(): a = tape_machine((.42, 1.97, TOP), .06, .72, .40, '5'); b = tape_machine((.96, 1.96, TOP), -.10, .97, .06, None, 1., True); return a, b
def spares():   # the other four of the five labelled reels, leaning and lying
    for k, (x, y, z, r) in enumerate(((1.30, 1.62, TOP + .0055, (math.pi / 2, 0, .4)), (1.33, 1.60, TOP + .0175, (math.pi / 2, 0, -.7)), (1.29, 1.63, TOP + .0295, (math.pi / 2, 0, 1.9)), (1.25, 2.03, TOP + .092, (-.16, .3, 0)))): e = reel(f'Spare{k}', label=str(k + 1)); e.location = (x, y, z); e.rotation_quaternion = Euler((-r[0], r[1], r[2])).to_quaternion() if k < 3 else Euler(r).to_quaternion()
def s102():
    workshop(); bench_things(); work_light(); old_set((-.22, 1.95, TOP), .10); L = camera(50, 2.); f_, bl = fan((-.80, 1.72, TOP), -.35, .78); toy = toy_plane((-.24, 1.55, 1.27)); m = recorders(); spares(); tea_glass((-.13, 1.42, TOP)); tea_glass((.15, 1.47, TOP), .7); saucer((-.40, 1.40, TOP)); r = random.Random(4)
    for k, o in enumerate(screws(17)): a, q = r.uniform(0, 6.28), .022 * math.sqrt(r.random()); o.location = (-.40 + q * math.cos(a), 1.40 + q * math.sin(a), TOP + .0072 + .0032 * (k % 3) * (q < .014)); o.rotation_quaternion = Euler((math.pi / 2 + r.uniform(-.15, .15), 0, r.uniform(0, 6.28))).to_quaternion()
    def go(t, f):
        toy.rotation_quaternion = Euler((.10 * math.sin(1.9 * t + .4), .05 * math.sin(2.3 * t), 1.9 + .75 * math.sin(1.25 * t))).to_quaternion(); bl.rotation_quaternion = Euler((29. * t, 0, 0)).to_quaternion(); [reels_at(q, t) for q in m[:1]]; w = needles(m[0], .45 + .2 * wobble(3, t, 3)); at = Vector((mix(-1.02, -.45, ease(t / 4.4)), .22, 1.22)); to = Vector((mix(-.52, -.20, ease(t / 4.4)), 1.55, 1.02)); look(at, to, 0, .12, t, 5); L.data.dof.focus_distance = (Vector((-.2, 1.45, .9)) - at).length; return [toy, bl, *m[0][1], *w]
    return go
SHOTS.update({n: globals()[f's{n}'] for n in range(101, 123) if f's{n}' in globals()})
EXPOSE.update({n: 1. for n in range(101, 123)})
