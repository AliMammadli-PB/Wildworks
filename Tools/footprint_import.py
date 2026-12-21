"""Makes the footprint decal /Game/Props/FX/M_Footprint from Art/genesis/Footprint.png."""
import unreal
from pathlib import Path
DEST = "/Game/Props"
# Footprint decal: a soft dark patch (Art/genesis/Footprint.png) that the game presses into the ground under each step.
lib = unreal.MaterialEditingLibrary
t = unreal.AssetImportTask()
t.filename = str(Path(__file__).resolve().parents[1] / "Art/genesis/Footprint.png"); t.destination_path = f"{DEST}/FX"
t.automated = t.replace_existing = t.save = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
fp = unreal.load_asset(f"{DEST}/FX/M_Footprint") or unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Footprint", f"{DEST}/FX", unreal.Material, unreal.MaterialFactoryNew())
lib.delete_all_material_expressions(fp)
fp.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)  # before the domain: a decal cannot be opaque even for a moment
fp.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
node = lambda cls, x: lib.create_material_expression(fp, cls, x, 0)
tex = node(unreal.MaterialExpressionTextureSample, -500)
tex.set_editor_property("texture", unreal.load_asset(f"{DEST}/FX/Footprint"))
faint = node(unreal.MaterialExpressionConstant, -500)
faint.set_editor_property("r", 0.55)
mul = node(unreal.MaterialExpressionMultiply, -250)
assert lib.connect_material_expressions(tex, "A", mul, "A") and lib.connect_material_expressions(faint, "", mul, "B")
assert lib.connect_material_property(tex, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
assert lib.connect_material_property(mul, "", unreal.MaterialProperty.MP_OPACITY)
lib.recompile_material(fp)
unreal.EditorAssetLibrary.save_asset(f"{DEST}/FX/M_Footprint")
unreal.log_warning("WW footprint material made")
