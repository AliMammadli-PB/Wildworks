from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix
src=Path(__file__).resolve().parents[1]/'Art/genesis/mining'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src/'Qubzy.glb'))
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
v=np.array([obj.matrix_world@p.co for p in obj.data.vertices])
handle=v[(v[:,1]>1)&(v[:,1]<2.5)]
print(handle.mean(0),np.linalg.svd(handle-handle.mean(0),full_matrices=False)[2])
def center(y):
 b=v[abs(v[:,1]-y)<.16]
 return (b.min(0)+b.max(0))/2
z=center(1.45)-center(2.2)
z/=np.linalg.norm(z)
x=np.cross([0,0,1],z);x/=np.linalg.norm(x)
y=np.cross(z,x)
points=(v-center(2.2))@np.stack([x,y,z]).T
print(points.min(0),points.max(0))
print(np.percentile(np.linalg.norm(points[abs(points[:,2])<1,:2],axis=1),[5,50,95]))
obj.parent=None
obj.matrix_world=Matrix.Identity(4)
for p,xyz in zip(obj.data.vertices,points):
 xyz[:2]*=1-.35*np.clip((xyz[2]-1.25)/.65,0,1)
 xyz[2]*=.77
 p.co=xyz*.092
obj.name=obj.data.name='TrailHammer'
for i,m in enumerate(obj.data.materials):m.name='TH_Alloy_%02d'%i
bpy.ops.export_scene.gltf(filepath=str(src/'TrailHammer.gltf'),export_format='GLTF_SEPARATE',export_yup=True)
import json
file=src/'TrailHammer.gltf'
data=json.loads(file.read_text())
for mat,c in zip(data['materials'],[(.11,.13,.15),(.32,.107,.008),(.95,.36,.022),(.022,.017,.014),(.16,.19,.22)]):
 p=mat['pbrMetallicRoughness']
 p['baseColorFactor']=[*c,1]
 p['roughnessFactor']=.48
 p['metallicFactor']=.42
file.write_text(json.dumps(data,indent=2))

