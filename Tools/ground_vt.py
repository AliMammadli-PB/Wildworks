"""The ground's own colour, normal, roughness and height, kept by the engine in two runtime virtual textures over the whole island, so that what stands on
it can take them on where it touches it (Tools/stone.py). The grounds write them (island_ground.py, plains_ground.py), before the rain: rain changes, and
what is kept is not drawn again. island_build.py lays them over the land.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<repo>/Tools/ground_vt.py       lays them over the island's map as it is, without building it anew"""
import unreal as u
lib, eal = u.MaterialEditingLibrary, u.EditorAssetLibrary
DEST, SIDE = '/Game/Genesis/Island', 403200.   # cm
KINDS = dict(RVT_Ground='BASE_COLOR_NORMAL_ROUGHNESS', RVT_Height='WORLD_HEIGHT')

def put(a, **props):
    for k, v in props.items():
        try: a.set_editor_property(k, v)
        except Exception as e: u.log_warning(f'WWV {a.get_name()} {k}: {e}')
def textures():
    out = []
    for name, kind in KINDS.items():
        a = u.load_asset(f'{DEST}/{name}') if eal.does_asset_exist(f'{DEST}/{name}') else None
        if not a:
            a = u.AssetToolsHelpers.get_asset_tools().create_asset(name, DEST, u.RuntimeVirtualTexture, u.RuntimeVirtualTextureFactory()); assert a, name
            # 2048 tiles of 256: three quarters of a centimetre to a point
            put(a, material_type=getattr(u.RuntimeVirtualTextureMaterialType, kind), tile_count=11, tile_size=2, tile_border_size=2, compress_textures=True, adaptive=False); eal.save_loaded_asset(a, False)
        out.append(a)
    return out

def depth(m, node):   # how far the eye is; while the ground is drawn into the textures, as from close by
    d = node(m, u.MaterialExpressionPixelDepth); r = node(m, u.MaterialExpressionRuntimeVirtualTextureReplace)
    assert lib.connect_material_expressions(d, '', r, 'Default') and lib.connect_material_expressions(node(m, u.MaterialExpressionConstant, r=200.), '', r, 'VirtualTextureOutput'); return r

def write(m, colour, normal, rough, height, custom, near_normal):
    """colour, normal (the ground's own, x east, y south), rough: (node, output). height: a node. custom: island_ground.custom."""
    textures(); K = u.CustomMaterialOutputType
    world = custom(m, 'float3 t=normalize(float3(1,0,0)-V*V.x), b=normalize(cross(V,t)); return normalize(t*N.x+b*N.y+V*max(N.z,.05));', K.CMOT_FLOAT3, ['N', 'V'])
    out = lib.create_material_expression(m, u.MaterialExpressionRuntimeVirtualTextureOutput, 1400, 600)
    for (a, pin), b, to in ((normal, world, 'N'), ((near_normal, ''), world, 'V'), (colour, out, 'BaseColor'), ((world, ''), out, 'Normal'), (rough, out, 'Roughness'), ((height, ''), out, 'WorldHeight')):
        assert lib.connect_material_expressions(a, pin, b, to), f'{a.get_name()}.{pin} -> {b.get_name()}.{to}'

def lay(land):
    """Two volumes over the whole of it, and the land is told to draw itself into them."""
    acts, pics = u.get_editor_subsystem(u.EditorActorSubsystem), textures()
    for a in acts.get_all_level_actors():
        if isinstance(a, u.RuntimeVirtualTextureVolume): acts.destroy_actor(a)
    land.set_editor_property('runtime_virtual_textures', pics)
    put(land, virtual_texture_render_pass_type=u.RuntimeVirtualTextureMainPassType.ALWAYS)
    o, e = land.get_actor_bounds(False)
    for p in pics:
        v = acts.spawn_actor_from_class(u.RuntimeVirtualTextureVolume, u.Vector(o.x - e.x, o.y - e.y, o.z - e.z - 100)); v.set_actor_label(p.get_name()); v.tags = ['Island']; v.set_folder_path('Island')
        v.set_actor_scale3d(u.Vector(2 * e.x, 2 * e.y, 2 * e.z + 200)); c = v.get_component_by_class(u.RuntimeVirtualTextureComponent); c.set_editor_property('virtual_texture', p)
        u.log_warning(f'WWV {p.get_name()} over {2 * e.x / 100:.0f} x {2 * e.y / 100:.0f} m, {2 * e.z / 100:.0f} m high')

if __name__ == '__main__':
    les = u.get_editor_subsystem(u.LevelEditorSubsystem); assert les.load_level('/Game/Maps/Island')
    lay(next(a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if isinstance(a, u.Landscape))); assert les.save_current_level()
    u.log_warning('WWV laid and saved')
