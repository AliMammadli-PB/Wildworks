"""The island's grounds leave out the way down to the cellar of the player's big house (Art/blender/bighouse.py): M_IslandGround and M_ValeOnIsland become masked, and where the stairs
go through the ground they are not drawn. Which house it is, and how it is turned, stands in /Game/Genesis/MPC_House: UGenesisSession::HouseGround sets it to the one nearest to the
player; with no big house near there is no hole. This is only for the eye. For the body the same function leaves the ground out.
Writes these assets and no others: /Game/Genesis/MPC_House (made once), /Game/Genesis/Island/M_IslandGround, /Game/Genesis/Plains/M_ValeOnIsland.
After island_ground.py, plains_ground.py -wwisland and island_grass.py, which make the two grounds anew without it (make_world.ps1 keeps the order). It may be run again: what it finds done it leaves alone.
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/ground_hole.py -unattended -RenderOffscreen -nosound
  -wwundo      makes them opaque again, as they were, and takes MPC_House away: the game then hides the land while he looks into the way down or is on it (it asks for MPC_House)
  -wwcheck     changes nothing, says "WWH ok" or "WWH BAD" for each: before a package, because b21 went out without this step and the grass lay over the stairs"""
import unreal as u
lib, eal, tools, P, KIND = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools(), u.MaterialProperty, u.CustomMaterialOutputType
HOME = '/Game/Genesis'; MPC = f'{HOME}/MPC_House'; GROUNDS = (f'{HOME}/Island/M_IslandGround', f'{HOME}/Plains/M_ValeOnIsland')
SAID = 'WW the way down to the cellar'      # stands in the node, so that it is known again
# as seen from the house: X to the porch, Y as in Unreal. The first flight along the gable with the landing at its end; the landing and the second flight
CODE = '''float2 d=P.xy-At.xy; float2 q=float2(dot(d,Turn.xy),dot(d,float2(-Turn.y,Turn.x)));
bool a=q.x>-37 && q.x<369 && q.y>419 && q.y<550, b=q.x>245 && q.x<369 && q.y>243 && q.y<421;
return At.w>.5 && (a||b) ? 0 : 1;'''

def collection():
    c = u.load_asset(MPC) if eal.does_asset_exist(MPC) else None
    if c: return c
    def four(name): p = u.CollectionVectorParameter(); p.set_editor_property('parameter_name', name); p.set_editor_property('default_value', u.LinearColor(0, 0, 0, 0)); return p
    c = tools.create_asset('MPC_House', HOME, u.MaterialParameterCollection, u.MaterialParameterCollectionFactoryNew()); assert c, MPC
    c.set_editor_property('vector_parameters', [four('HouseAt'), four('HouseTurn')]); eal.save_loaded_asset(c, False); u.log_warning('WWH made MPC_House'); return c
def node(m, cls, x, y, **props):
    e = lib.create_material_expression(m, cls, x, y)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def link(a, b, pin='', out=''): assert lib.connect_material_expressions(a, out, b, pin), f'{a.get_name()}.{out} -> {b.get_name()}.{pin}'; return b
def custom(m, code, pins, x, y, kind=KIND.CMOT_FLOAT1):
    c = node(m, u.MaterialExpressionCustom, x, y, code=code, output_type=kind, description=SAID); ins = []
    for n in pins: i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    for n, (a, out) in pins.items(): link(a, c, n, out)
    return c

def cut(path, c):
    m = u.load_asset(path); name = path.rsplit('/', 1)[1]
    if not m: u.log_warning(f'WWH {name} is not there, left out'); return
    had = lib.get_material_property_input_node(m, P.MP_OPACITY_MASK)
    masked = m.get_editor_property('blend_mode') == u.BlendMode.BLEND_MASKED
    if had and masked: u.log_warning(f'WWH {name} has its hole already, nothing changed'); return
    if not had:
        w = node(m, u.MaterialExpressionWorldPosition, 0, 1600)
        flat = link(w, node(m, u.MaterialExpressionTruncateLWC, 200, 1600)) if hasattr(u, 'MaterialExpressionTruncateLWC') else custom(m, 'return WSDemote(W);', {'W': (w, '')}, 200, 1600, KIND.CMOT_FLOAT3)
        at, turn = (node(m, u.MaterialExpressionCollectionParameter, 200, y, collection=c, parameter_name=n) for n, y in (('HouseAt', 1750), ('HouseTurn', 1900)))
        hole = custom(m, CODE, {'P': (flat, ''), 'At': (at, ''), 'Turn': (turn, '')}, 500, 1700)
        whole = node(m, u.MaterialExpressionRuntimeVirtualTextureReplace, 800, 1700)      # what the ground writes down of itself for others has no hole
        link(hole, whole, 'Default'); link(node(m, u.MaterialExpressionConstant, 500, 1900, r=1.), whole, 'VirtualTextureOutput'); had = whole
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_MASKED)      # the pin is there only in a masked one
    assert lib.connect_material_property(had, '', P.MP_OPACITY_MASK), f'{name}: no opacity mask'
    lib.recompile_material(m); assert eal.save_loaded_asset(m, False), f'{name} was not saved'
    u.log_warning(f'WWH {name}: opaque -> masked, leaves out the way down of the house that MPC_House names')
def undo(path):
    m = u.load_asset(path); name = path.rsplit('/', 1)[1]
    if not m or m.get_editor_property('blend_mode') != u.BlendMode.BLEND_MASKED: u.log_warning(f'WWH {name} is opaque, nothing changed'); return
    seen, todo = [], [lib.get_material_property_input_node(m, P.MP_OPACITY_MASK)]
    while todo:
        e = todo.pop()
        if e and e not in seen: seen.append(e); todo += list(lib.get_inputs_for_material_expression(m, e))
    for e in seen: lib.delete_material_expression(m, e)
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_OPAQUE); lib.recompile_material(m); assert eal.save_loaded_asset(m, False), f'{name} was not saved'
    u.log_warning(f'WWH {name}: masked -> opaque, {len(seen)} nodes taken out')

def check(path):
    m = u.load_asset(path) if eal.does_asset_exist(path) else None
    good = m and m.get_editor_property('blend_mode') == u.BlendMode.BLEND_MASKED and lib.get_material_property_input_node(m, P.MP_OPACITY_MASK) and eal.does_asset_exist(MPC)
    (u.log_warning if good else u.log_error)(f"WWH {'ok' if good else 'BAD'} {path.rsplit('/', 1)[1]}: the way down to the cellar is {'left out' if good else 'NOT left out, the ground lies over the stairs'}")

told = u.SystemLibrary.get_command_line().lower()
if '-wwcheck' in told:
    for g in GROUNDS: check(g)
elif '-wwundo' in told:
    for g in GROUNDS: undo(g)
    if eal.does_asset_exist(MPC): u.log_warning(f'WWH MPC_House taken away: {eal.delete_asset(MPC)}')
else:
    both = collection()
    for g in GROUNDS: cut(g, both)
