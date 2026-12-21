"""Imports every Art/export/*/*.gltf into /Game/Props (and Art/audio into /Game/Audio) and sets up Nanite, wind and collision.
Run: UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=Tools/import_assets.py -unattended"""
# Not with -nullrhi: the material copy has to compile once.
import glob, os
import unreal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = "/Game/Props"
# Unreal 5.9 imports every mesh as Nanite. Only dense nature meshes should stay Nanite: the terrain's collision would
# use the coarse fallback mesh, and props with glass cannot be Nanite at all.
NANITE = ("fir_tree_01", "fir_sapling", "pine_sapling_small", "rock_moss_set_01", "rock_moss_set_02", "boulder_01",
          "namaqualand_boulder_04", "tree_stump_01", "dead_tree_trunk", "mountainside", "rock_face_01", "rock_face_02", "rock_07", "rock_09",
          "stone_01", "shrub_02", "shrub_04", "tree_stump_02", "dead_tree_trunk_02", "root_cluster_01", "single_root",
          "quiver_tree_01", "quiver_tree_02", "dead_quiver_trunk", "namaqualand_cliff_01", "namaqualand_boulder_02", "namaqualand_boulder_05",
          "namaqualand_rocks_01", "wild_rooibos_bush")
LEAFY = ("fir_tree_01", "fir_sapling", "pine_sapling_small", "shrub_02", "shrub_04", "quiver_tree_01", "quiver_tree_02", "wild_rooibos_bush")  # Nanite must keep their leaf area
NO_SIMPLE_COLLISION = ("SM_Fir", "SM_Fern", "SM_Branch", "SM_FirSapling", "SM_PineSapling", "dead_tree_trunk", "wooden_axe", "picke_dirty", "terrain",
                       "shrub_", "grass_", "moss_", "quiver_tree", "wild_rooibos", "crystalline", "dead_quiver_branch", "celandine", "dandelion", "periwinkle", "nettle", "root_cluster", "single_root")

tasks = []
for f in sorted(glob.glob(os.path.join(ROOT, "Art/export/*/*.gltf"))):
    if unreal.EditorAssetLibrary.does_directory_exist(f"{DEST}/{os.path.basename(os.path.dirname(f))}"):
        continue  # already imported; delete the folder in Content/Props to re-import
    t = unreal.AssetImportTask()
    t.filename, t.destination_path = f, DEST
    t.automated = t.replace_existing = t.save = True
    tasks.append(t)
for f in sorted(glob.glob(os.path.join(ROOT, "Art/audio/*.wav"))):
    if not unreal.EditorAssetLibrary.does_asset_exist("/Game/Audio/" + os.path.basename(f)[:-4]):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path = f, "/Game/Audio"
        t.automated = t.replace_existing = t.save = True
        tasks.append(t)
# Rock and snow for the mountains: plain texture sets, blended into the terrain's material below.
TERRAIN_TEX = f"{DEST}/terrain/Textures"
for f in sorted(g for n in ("rock_face_03", "snow_02", "forest_ground_04", "forrest_ground_01", "aerial_sand", "gravelly_sand") for g in glob.glob(os.path.join(ROOT, f"Art/polyhaven/{n}/*.jpg"))):
    if not unreal.EditorAssetLibrary.does_asset_exist(f"{TERRAIN_TEX}/{os.path.basename(f)[:-4]}"):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path = f, TERRAIN_TEX
        t.automated = t.replace_existing = t.save = True
        tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)


def terrain_material(name="M_Terrain", desert=False):
    """Forest floor in the valley, rock where the ground is steep or high, snow on the tops that are flat enough to hold it.
    desert: sand wherever a foot can stand, bare sandstone on every cliff, no snow."""
    lib = unreal.MaterialEditingLibrary
    # Rebuilt in place, so the terrain meshes that already use it keep their link.
    m = unreal.load_asset(f"{DEST}/terrain/Materials/{name}") or unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, f"{DEST}/terrain/Materials", unreal.Material, unreal.MaterialFactoryNew())
    lib.delete_all_material_expressions(m)
    at = [0]

    def node(cls, **props):
        at[0] += 1
        n = lib.create_material_expression(m, cls, -2400 + 110 * (at[0] % 20), 260 * (at[0] // 20))
        for k, v in props.items():
            n.set_editor_property(k, v)
        return n

    def link(src, dst, pin=""):
        assert lib.connect_material_expressions(src, "", dst, pin), f"terrain: {src.get_name()} -> {dst.get_name()}.{pin}"
        return dst

    def op(cls, a, b):
        n = node(cls)
        link(a, n, "A"), link(b, n, "B")
        return n

    num = lambda v: node(unreal.MaterialExpressionConstant, r=v)
    sat = lambda a: link(a, node(unreal.MaterialExpressionSaturate))
    blue = lambda a: link(a, node(unreal.MaterialExpressionComponentMask, r=False, g=False, b=True, a=False))
    ramp = lambda a, start, width: sat(op(unreal.MaterialExpressionDivide, op(unreal.MaterialExpressionSubtract, a, num(start)), num(width)))  # 0 at start, 1 at start + width

    def layer(name, diffuse, tiling, uv=None):
        """(colour, normal, roughness) of one texture set; `tiling` repeats per terrain UV unit (3 m)."""
        uv = uv or node(unreal.MaterialExpressionTextureCoordinate, u_tiling=tiling, v_tiling=tiling)
        outs = []
        for suffix, kind, srgb, comp in ((diffuse, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, True, unreal.TextureCompressionSettings.TC_DEFAULT),
                                         ("nor_gl", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, False, unreal.TextureCompressionSettings.TC_NORMALMAP),
                                         ("arm", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, False, unreal.TextureCompressionSettings.TC_MASKS)):
            tex = unreal.load_asset(f"{TERRAIN_TEX}/{name}_{suffix}")
            assert tex, f"terrain texture {name}_{suffix} is missing"
            if tex.get_editor_property("srgb") != srgb or tex.get_editor_property("compression_settings") != comp:
                tex.set_editor_property("srgb", srgb)
                tex.set_editor_property("compression_settings", comp)
                unreal.EditorAssetLibrary.save_loaded_asset(tex)
            outs.append(link(uv, node(unreal.MaterialExpressionTextureSample, texture=tex, sampler_type=kind), "UVs"))
        rough = node(unreal.MaterialExpressionComponentMask, r=False, g=True, b=False, a=False)
        link(outs[2], rough)
        return outs[0], outs[1], rough

    up = blue(node(unreal.MaterialExpressionVertexNormalWS))   # 1 on flat ground, 0 on a wall
    high = blue(node(unreal.MaterialExpressionWorldPosition))  # cm above the valley floor
    rock = ramp(link(up, node(unreal.MaterialExpressionOneMinus)), 0.1, 0.16) if desert else \
        sat(op(unreal.MaterialExpressionMax, ramp(link(up, node(unreal.MaterialExpressionOneMinus)), 0.12, 0.2), ramp(high, 2200, 2600)))
    snow = op(unreal.MaterialExpressionMultiply, ramp(high, 5200, 1400), ramp(up, 0.5, 0.25))
    # Rock is drawn twice: from above for the flatter ground, and from the side for walls, where a texture laid
    # from above would be stretched into streaks.
    pos = node(unreal.MaterialExpressionWorldPosition)
    axis = lambda r, g, b: link(pos, node(unreal.MaterialExpressionComponentMask, r=r, g=g, b=b, a=False))
    side = op(unreal.MaterialExpressionAppendVector, op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionAdd, axis(True, False, False), axis(False, True, False)), num(0.0007)),
              op(unreal.MaterialExpressionMultiply, axis(False, False, True), num(-0.001)))
    wall = ramp(link(up, node(unreal.MaterialExpressionOneMinus)), 0.3, 0.25)
    flat_rock, side_rock, stone = layer("rock_face_03", "Diffuse", 0.3), layer("rock_face_03", "Diffuse", 0, side), []
    for a, b in zip(flat_rock, side_rock):
        lerp = node(unreal.MaterialExpressionLinearInterpolate)
        link(a, lerp, "A"), link(b, lerp, "B"), link(wall, lerp, "Alpha")
        stone.append(lerp)
    # The rock set is a pale sandstone; cool and darken it to mountain granite, and break the repeat up with the
    # same texture read at a much larger scale.
    macro = layer("rock_face_03", "Diffuse", 0.043)[0]
    grey = node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0.95, 1.0, 1.12, 1))
    stone[0] = op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, stone[0], macro), grey)
    if desert:
        # Fine sand with gravel underfoot, coloured by a photo of dunes from the air so the plain is not one flat tone;
        # the cliffs keep the sandstone's own warm colour.
        stone[0] = op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, layer("rock_face_03", "Diffuse", 0, side)[0], macro), num(1.9))
        sand, air = layer("gravelly_sand", "Diffuse", 1.0), layer("aerial_sand", "Diffuse", 0.09)[0]
        def pale(colour, tint):  # the photos are a deep orange; real dunes at noon are paler
            d = node(unreal.MaterialExpressionDesaturation)
            f = num(0.5)
            link(colour, d, ""), link(f, d, "Fraction")
            t = node(unreal.MaterialExpressionConstant3Vector)
            t.set_editor_property("constant", unreal.LinearColor(*tint))
            return op(unreal.MaterialExpressionMultiply, d, t)
        tone = pale(op(unreal.MaterialExpressionMultiply, op(unreal.MaterialExpressionMultiply, sand[0], air), num(3.4)), (1.25, 1.08, 0.82))
        stone[0] = pale(stone[0], (1.2, 1.0, 0.82))
        for i, (prop, a, b) in enumerate(((unreal.MaterialProperty.MP_BASE_COLOR, tone, stone[0]), (unreal.MaterialProperty.MP_NORMAL, sand[1], stone[1]), (unreal.MaterialProperty.MP_ROUGHNESS, sand[2], stone[2]))):
            lerp = node(unreal.MaterialExpressionLinearInterpolate)
            link(a, lerp, "A"), link(b, lerp, "B"), link(rock, lerp, "Alpha")
            assert lib.connect_material_property(lerp, "", prop)
        lib.recompile_material(m)
        unreal.EditorAssetLibrary.save_loaded_asset(m)
        return m
    # The valley floor: grass with twigs, broken by patches of bare stony earth. The patches and a slow change of
    # brightness come from the earth texture read hundreds of times larger, so no two metres look alike and the
    # repeat does not show from a distance.
    red = lambda a: link(a, node(unreal.MaterialExpressionComponentMask, r=True, g=False, b=False, a=False))
    grass, earth = layer("forrest_ground_01", "Diffuse", 1.4), layer("forest_ground_04", "Diffuse", 1.0)
    bare = ramp(red(layer("forest_ground_04", "Diffuse", 0.023)[0]), 0.11, 0.06)   # the texture's mean red is 0.14 linear
    shade = op(unreal.MaterialExpressionAdd, op(unreal.MaterialExpressionMultiply, red(layer("forest_ground_04", "Diffuse", 0.11)[0]), num(3.2)), num(0.52))
    lush = node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(0.62, 0.8, 0.5, 1))  # the photo is of dry late-summer grass
    grass = (op(unreal.MaterialExpressionMultiply, grass[0], lush), grass[1], grass[2])
    floor = []
    for a, b in zip(grass, earth):
        lerp = node(unreal.MaterialExpressionLinearInterpolate)
        link(a, lerp, "A"), link(b, lerp, "B"), link(bare, lerp, "Alpha")
        floor.append(lerp)
    floor[0] = op(unreal.MaterialExpressionMultiply, floor[0], shade)
    layers = [floor, stone, layer("snow_02", "Diffuse", 0.5)]
    for i, prop in enumerate((unreal.MaterialProperty.MP_BASE_COLOR, unreal.MaterialProperty.MP_NORMAL, unreal.MaterialProperty.MP_ROUGHNESS)):
        mix = layers[0][i]
        for other, alpha in ((layers[1][i], rock), (layers[2][i], snow)):
            lerp = node(unreal.MaterialExpressionLinearInterpolate)
            link(mix, lerp, "A"), link(other, lerp, "B"), link(alpha, lerp, "Alpha")
            mix = lerp
        assert lib.connect_material_property(mix, "", prop)
    lib.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m)
    unreal.log("WW terrain material made")
    return m


# Footprint decal: a dark patch that the game presses into the ground under each step.
if not unreal.EditorAssetLibrary.does_asset_exist(f"{DEST}/FX/M_Footprint"):
    lib = unreal.MaterialEditingLibrary
    fp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Footprint", f"{DEST}/FX", unreal.Material, unreal.MaterialFactoryNew())
    fp.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)  # before the domain: a decal cannot be opaque even for a moment
    fp.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    node = lambda cls, x: lib.create_material_expression(fp, cls, x, 0)
    color = node(unreal.MaterialExpressionConstant3Vector, -300)
    color.set_editor_property("constant", unreal.LinearColor(0.012, 0.009, 0.006, 1))
    # ponytail: a plain dark boot-sized patch. Soft-edged masks (from texture coordinates, and from the distance to the
    # decal's centre) rendered nothing; give it a real boot-print texture when there is one.
    soft = node(unreal.MaterialExpressionConstant, -600)
    soft.set_editor_property("r", 0.5)
    assert lib.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    assert lib.connect_material_property(soft, "", unreal.MaterialProperty.MP_OPACITY)
    lib.recompile_material(fp)
    unreal.EditorAssetLibrary.save_asset(f"{DEST}/FX/M_Footprint")
    unreal.log("WW footprint material made")

sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
registry = unreal.AssetRegistryHelpers.get_asset_registry()

# glTF materials are instances of engine materials that are not flagged for Nanite, so Nanite meshes would render
# with the default material. Copy the engine parent chain into the project, flag the root, and re-parent to the copies.
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary


def local(engine_mat):
    dst = "/Game/Materials/" + engine_mat.get_name()
    if eal.does_asset_exist(dst):
        return unreal.load_asset(dst)
    copy = eal.duplicate_asset(engine_mat.get_path_name().split(".")[0], dst)
    if isinstance(copy, unreal.MaterialInstanceConstant):
        mel.set_material_instance_parent(copy, local(copy.get_editor_property("parent")))
        mel.update_material_instance(copy)
    else:
        copy.set_editor_property("used_with_nanite", True)
    eal.save_loaded_asset(copy)
    return copy


def windy(mat):
    """Copy of a project material (or instance chain) whose root sways in the wind through World Position Offset.
    Kept apart from the plain materials so rocks and props do not pay for vertex animation."""
    dst = mat.get_path_name().split(".")[0] + "_Wind"
    if eal.does_asset_exist(dst):
        return unreal.load_asset(dst)
    copy = eal.duplicate_asset(mat.get_path_name().split(".")[0], dst)
    if isinstance(copy, unreal.MaterialInstanceConstant):
        mel.set_material_instance_parent(copy, windy(copy.get_editor_property("parent")))
        mel.update_material_instance(copy)
    else:
        new = lambda cls, y: mel.create_material_expression(copy, cls, -900, y)
        wind = new(unreal.MaterialExpressionMaterialFunctionCall, 1200)
        wind.set_material_function(unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/WorldPositionOffset/SimpleGrassWind"))
        intensity = new(unreal.MaterialExpressionScalarParameter, 1300)
        intensity.set_editor_property("parameter_name", "WindIntensity")
        intensity.set_editor_property("default_value", 0.35)
        speed = new(unreal.MaterialExpressionConstant, 1400)
        speed.set_editor_property("r", 0.12)
        # Sway grows with height above the plant's base: roots stay put, tops move most.
        world, base = new(unreal.MaterialExpressionWorldPosition, 1500), new(unreal.MaterialExpressionObjectPositionWS, 1600)
        up = new(unreal.MaterialExpressionSubtract, 1700)
        z = new(unreal.MaterialExpressionComponentMask, 1800)
        for k, v in (("r", False), ("g", False), ("b", True), ("a", False)):
            z.set_editor_property(k, v)
        height = new(unreal.MaterialExpressionScalarParameter, 1900)
        height.set_editor_property("parameter_name", "WindFullHeight")
        height.set_editor_property("default_value", 1200.0)
        frac, weight = new(unreal.MaterialExpressionDivide, 2000), new(unreal.MaterialExpressionSaturate, 2100)
        none = new(unreal.MaterialExpressionConstant3Vector, 2200)  # the function refuses to compile with this input open
        ok = [mel.connect_material_expressions(world, "", up, "A"), mel.connect_material_expressions(base, "", up, "B"),
              mel.connect_material_expressions(up, "", z, ""), mel.connect_material_expressions(z, "", frac, "A"),
              mel.connect_material_expressions(height, "", frac, "B"), mel.connect_material_expressions(frac, "", weight, ""),
              mel.connect_material_expressions(intensity, "", wind, "WindIntensity"),
              mel.connect_material_expressions(weight, "", wind, "WindWeight"),
              mel.connect_material_expressions(speed, "", wind, "WindSpeed"),
              mel.connect_material_expressions(none, "", wind, "AdditionalWPO"),
              mel.connect_material_property(wind, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)]
        assert all(ok), f"wind graph connections failed: {ok}"
        mel.recompile_material(copy)
    eal.save_loaded_asset(copy)
    return copy


SMALL = ("fern", "grass", "shrub", "nettle", "celandine", "dandelion", "periwinkle")  # knee-high plants
FOLIAGE = ("twig",) + SMALL  # materials that move in the wind
for data in registry.get_assets_by_path(DEST, recursive=True):
    mi = data.get_asset()
    if isinstance(mi, unreal.MaterialInstanceConstant):
        parent = mi.get_editor_property("parent")
        if parent.get_path_name().startswith("/InterchangeAssets/"):
            parent = local(parent)
        if any(k in mi.get_name() for k in FOLIAGE) and not parent.get_name().endswith("_Wind"):
            parent = windy(parent)
            if any(k in mi.get_name() for k in SMALL):  # a fern is 40 cm tall, a fir 19 m
                mel.set_material_instance_scalar_parameter_value(mi, "WindFullHeight", 60.0)
        if parent != mi.get_editor_property("parent"):
            mel.set_material_instance_parent(mi, parent)
            mel.update_material_instance(mi)
            eal.save_loaded_asset(mi)

for data in registry.get_assets_by_path(DEST, recursive=True):
    asset = data.get_asset()
    if not isinstance(asset, unreal.StaticMesh):
        continue
    name = asset.get_name()
    s = sms.get_nanite_settings(asset)
    folder = str(data.package_path).split("/")[3]
    # Needle cards shrink away to bare trunks at a distance unless Nanite keeps their area while simplifying.
    shape = unreal.NaniteShapePreservation.PRESERVE_AREA if folder in LEAFY else unreal.NaniteShapePreservation.NONE
    if s.enabled != (folder in NANITE) or s.shape_preservation != shape:
        s.enabled, s.shape_preservation = folder in NANITE, shape
        sms.set_nanite_settings(asset, s, apply_changes=True)
    if name == "terrain":
        asset.set_material(0, terrain_material())
        terrain_material("M_Desert", True)
    if name == "terrain":  # walk on the real surface
        asset.get_editor_property("body_setup").set_editor_property(
            "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    else:
        # The importer adds a box around every mesh; around a fir that box is the whole crown. Drop it everywhere,
        # and give a fitted hull only to the things that should stop the player.
        sms.remove_collisions(asset)
        if not name.startswith(NO_SIMPLE_COLLISION):
            sms.add_simple_collisions(asset, unreal.ScriptingCollisionShapeType.NDOP26)
    unreal.EditorAssetLibrary.save_loaded_asset(asset)
    b = asset.get_bounds().box_extent
    unreal.log(f"WW {name}: nanite={sms.get_nanite_settings(asset).enabled} {asset.get_num_triangles(0)} tris, {b.x*2:.0f} x {b.y*2:.0f} x {b.z*2:.0f} cm")
unreal.log("WW import done")
