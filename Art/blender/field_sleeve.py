"""Field jacket, dimensions in cm. Run with Blender --background --python."""
import bpy, bmesh
from math import pi, sin, cos, exp
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
bm=bmesh.new()
uv=bm.loops.layers.uv.new()
n=72
last=None
def ring(z,r,fold=0,mat=0):
    global last
    row=[]
    for i in range(n):
        a=2*pi*i/n
        # Compressed cloth bunches into diagonal folds above the sewn cuff.
        w=z+1.1*sin(2*a+.33*z)+.48*sin(3*a-.3*z)
        ripple=.27*sin(1.42*w)+.11*sin(2.84*w)+.16*cos(7*a+.28*z)
        seam=.12*exp(-40*sin(a)**2)
        radius=r+fold*ripple+seam
        row.append(bm.verts.new((.01*radius*cos(a),.0094*radius*sin(a),z*.01)))
    if last:
        prev,h=last
        for i in range(n):
            j=(i+1)%n
            f=bm.faces.new([prev[i],prev[j],row[j],row[i]])
            f.smooth=True
            f.material_index=mat
            for loop,(u,v) in zip(f.loops,[(i,h),(i+1,h),(i+1,z),(i,z)]):
                loop[uv].uv=(3*u/n,v/10)
    last=row,z
ring(-2,.3)
ring(-1,5.35)
for k in range(117):
    z=k*.25
    ring(z,5.75-.034*z+.18*sin(z*.31),min(1,z/4)*(1+.35*sin(.3*z)))
for z,r in [(29.35,4.95),(29.75,4.8),(30,4.1),(30.1,4.05),(30.22,4.52),(30.35,4.59),(30.53,4.59),(30.7,4.48),(33.8,4.22),(34,4.35),(34.18,4.35),(34.33,4.2),(34.5,4.12),(34.65,3.86),(34.65,2.6),(34.45,2.5),(33,.1)]:
    ring(z,r,0,int(z>=30))
mesh=bpy.data.meshes.new('FieldSleeve')
bm.to_mesh(mesh)
bm.free()
obj=bpy.data.objects.new('FieldSleeve',mesh)
bpy.context.collection.objects.link(obj)
for name in ['Canvas','Cuff']:
    mesh.materials.append(bpy.data.materials.new(name))
bpy.ops.export_scene.gltf(filepath=str(Path(__file__).resolve().parents[1]/'genesis/field/Jacket.gltf'),export_format='GLTF_SEPARATE',export_materials='PLACEHOLDER')
