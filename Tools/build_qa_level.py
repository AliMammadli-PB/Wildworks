"""Builds /Game/Maps/AnimQA: a test room made only of the engine's own basic shapes and this project's own models,
for checking the first-person hands without any third-party map content on screen.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=Tools/build_qa_level.py -unattended -nullrhi
Play it:  UnrealEditor.exe Wildworks.uproject /Game/Maps/AnimQA -game -genesis -gxskip -gxtest"""
import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if unreal.EditorAssetLibrary.does_asset_exist("/Game/Maps/AnimQA"):
    unreal.EditorAssetLibrary.delete_asset("/Game/Maps/AnimQA")
assert les.new_level("/Game/Maps/AnimQA"), "could not create level"
cube = unreal.load_asset("/Engine/BasicShapes/Cube")


def box(x, y, z, sx, sy, sz, tag=None):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z))
    a.static_mesh_component.set_static_mesh(cube)
    a.set_actor_scale3d(unreal.Vector(sx, sy, sz))
    if tag:
        a.set_editor_property("tags", [tag])
    return a


box(0, 0, -50, 400, 400, 1, "Terrain")          # 400 m of flat floor, top at height 0; the game looks for this tag
box(300, 1500, 150, 0.3, 8, 3)                   # a wall off to the side (the walk tests go straight ahead along +X)
for i in range(6):                               # steps of rising height, for jumping and landing
    box(-100 + i * 160, -700, 20 + i * 20, 1.5, 1.5, 0.4 + i * 0.4)
sun = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000), unreal.Rotator(0, -50, 40))
sun.light_component.set_editor_property("intensity", 7.0)
sun.light_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 3000))
sky.light_component.set_editor_property("real_time_capture", True)
sky.light_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-350, 0, 110))

# Two of our own firs (Poly Haven, CC0) to swing the axe at.
Node = unreal.load_class(None, "/Script/Wildworks.WWResourceNode")
for k, y in enumerate((-260, 260)):
    n = eas.spawn_actor_from_class(Node, unreal.Vector(60, y, -18))
    n.get_editor_property("mesh").set_static_mesh(unreal.load_asset(f"/Game/Props/fir_tree_01/StaticMeshes/SM_Fir_{'AB'[k]}"))
    for key, v in (("item", "Wood"), ("required_tool", unreal.WWTool.AXE), ("hits", 6), ("yield_per_hit", 2), ("trunk_radius", 28.0), ("fall_seconds", 2.6)):
        n.set_editor_property(key, v)
    n.set_editor_property("spent_mesh", unreal.load_asset("/Game/Props/tree_stump_01/StaticMeshes/tree_stump_01"))
assert les.save_current_level()
unreal.log_warning("WW AnimQA built")
