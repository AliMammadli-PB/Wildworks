"""Turns the CC0 animal .blend files (OpenGameArt, Cestmir Dammer, kelgar.org) into rigged, animated glTF for the game.
Run once per animal: blender -b --disable-autoexec Art/oga/<dir>/<file>.blend --python Art/blender/prep_animals.py -- <dir> [preview.png]
The files are from Blender 2.76: their materials lose their textures on load, so they are rebuilt here by name."""
import json, os, sys
import bpy

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# source dir -> output name, {action in the file: name in the game}, {material: (colour image, normal image, cut-out?)}
ANIMALS = {
    "deer1": ("stag", {"Idle.000": "Idle", "LookAround.000": "Look", "Eat.001": "Eat", "Run": "Run"},
              {"Body": ("body", "deer-body-normal.png", False), "Head": ("head", "deer-head-normal.png", False),
               "Antlers": ("deer-antlers.png", "deer-antlers-normal.png", False), "Eye": None}),
    "doe": ("doe", {"Idle.000": "Idle", "LookAround.000": "Look", "Eat.001": "Eat", "Run": "Run"},
            {"body": ("doe-body", None, False), "head": ("doe-head", None, False), "Eye": None}),
    "rabbit": ("rabbit", {"Sitting.000": "Idle", "Guarding": "Look", "Running": "Run", "Jump": "Jump"},
               {"Fur.001": ("rabbot-skinn", "rabbit-NORM", False), "Fur": ("Fur-skin", None, True)}),
}
args = sys.argv[sys.argv.index("--") + 1:]
out, actions, materials = ANIMALS[args[0]]

for name, spec in materials.items():
    m = bpy.data.materials[name]
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf, end = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], end.inputs["Surface"])
    bsdf.inputs["Roughness"].default_value = 0.85
    if spec is None:  # an eye: dark and wet
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.02, 0.014, 0.01, 1), 0.15
        continue
    colour, normal, cutout = spec
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images[colour]
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if cutout:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    if normal:
        ntex, nmap = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        ntex.image = bpy.data.images[normal]
        ntex.image.colorspace_settings.name = "Non-Color"
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
if len(args) > 1:  # a look at it before export, with the file's own camera
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.samples, sc.cycles.device = 'CYCLES', 24, 'CPU'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.filepath = 640, 480, 100, args[1]
    world = sc.world or bpy.data.worlds.new("W")
    sc.world, world.use_nodes = world, True
    world.node_tree.nodes["Background"].inputs["Color"].default_value, world.node_tree.nodes["Background"].inputs["Strength"].default_value = (0.8, 0.85, 1, 1), 1.2
    arm.animation_data.action = bpy.data.actions[next(a for a, b in actions.items() if b == "Run")]
    sc.frame_set(4)
    bpy.ops.render.render(write_still=True)

for o in list(bpy.data.objects):  # the file's stage: camera, lamps, floor
    if o != arm and o.parent != arm:
        bpy.data.objects.remove(o)
parts = [o for o in bpy.data.objects if o != arm]  # body, head, eyes, antlers, fur: one skinned mesh in the game
for o in parts:
    o.animation_data_clear()
    # Keep only the UV map each part is textured with, under one name: joined parts otherwise end up reading
    # one another's projection layers.
    uvs = o.data.uv_layers
    keep = next((u.name for u in uvs if u.active_render), uvs[0].name)
    for name in [u.name for u in uvs if u.name != keep]:
        uvs.remove(uvs[name])
    uvs[0].name = "UVMap"
if len(parts) > 1:  # with the objects handed over directly: the file may have been saved in pose mode
    with bpy.context.temp_override(active_object=parts[0], selected_objects=parts, selected_editable_objects=parts):
        bpy.ops.object.join()
parts[0].name = parts[0].data.name = "SK_" + out.capitalize()  # not "Head": a bone has that name
for a in list(bpy.data.actions):
    if a.name in actions:
        a.name = "tmp_" + a.name
    else:
        bpy.data.actions.remove(a)
for a in bpy.data.actions:
    a.name = actions[a.name[4:]]
arm.animation_data.action = bpy.data.actions["Idle"]
bpy.context.scene.frame_set(0)

d = os.path.join(ART, "export", out)
os.makedirs(d, exist_ok=True)
path = os.path.join(d, out + ".gltf")
bpy.ops.export_scene.gltf(filepath=path, export_format='GLTF_SEPARATE', export_texture_dir="textures", export_animations=True,
                          export_animation_mode='ACTIONS', export_force_sampling=True, export_anim_single_armature=True)
g = json.load(open(path))
for m in g.get("materials", []):
    if out == "doe" and "baseColorTexture" in m.get("pbrMetallicRoughness", {}):
        m["pbrMetallicRoughness"]["baseColorFactor"] = [0.5, 0.42, 0.36, 1]  # her pale coat burns out to pink in sunlight
    if m.get("alphaMode") == "BLEND":
        m["alphaMode"], m["alphaCutoff"] = "MASK", 0.35
json.dump(g, open(path, "w"))
print("EXPORT", out, "animations", [(a["name"], len(a["channels"])) for a in g.get("animations", [])], "skins", [len(s["joints"]) for s in g.get("skins", [])],
      "meshes", [m["name"] for m in g["meshes"]], "materials", [(m["name"], m.get("alphaMode", "OPAQUE")) for m in g["materials"]])
