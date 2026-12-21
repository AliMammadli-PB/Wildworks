"""Add a closed, rolled leather wrist to the existing licensed glove without changing its rig."""
from pathlib import Path
import bpy,bmesh,math
import numpy as np
from mathutils import Vector
root=Path(__file__).resolve().parents[1]/'genesis'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(root/'GX_Hand.fbx'))
o=next(o for o in bpy.data.objects if o.type=='MESH')
# The fingertips overlap in projection. Follow the connected outer shell
# and lining separately beyond the webbing, then blend back into the palm.
rig=o.parent
pts=np.array([(o.matrix_world@v.co)[:] for v in o.data.vertices])*100
edges=np.array([e.vertices[:] for e in o.data.edges])
parent=np.arange(len(pts))
def island_root(i):
    while parent[i]!=i:
        i=parent[i]
    return i
for i,j in edges:
    if min(pts[i,0],pts[j,0])>3:
        parent[island_root(i)]=island_root(j)
islands=np.array([island_root(i) for i in range(len(pts))])
owner=np.full(len(pts),-1)
for c,count in zip(*np.unique(islands,return_counts=True)):
    if count<30:continue
    part=pts[islands==c]
    if part[:,1].mean()<0:continue
    owner[islands==c]=np.searchsorted([-6,-3,0],part[:,2].mean())
names=['pinky','ring','middle','index']
cuts=[[-.45,2.35,4.1],[.45,4.05,6.35],[.8,4.95,7.45],[.8,5,7.5]]
groups=[g.name for g in o.vertex_groups]
w=np.zeros((len(pts),len(groups)))
for v in o.data.vertices:
    for g in v.groups:w[v.index,g.group]=g.weight
thumb=w[:,[i for i,k in enumerate(groups) if k.startswith('thumb')]].sum(1)
for i,(x,y,z) in enumerate(pts):
    if x< -1.6 or thumb[i]>.01:continue
    f=owner[i] if owner[i]>=0 else np.searchsorted([-5.5,-2.0,1.7],z)
    t=np.clip((x-np.array(cuts[f])+1.15)/2.30,0,1)
    t=t*t*(3-2*t)
    w[i]=0
    w[i,groups.index('hand')]=1-t[0]
    for j,weight in enumerate([t[0]-t[1],t[1]-t[2],t[2]]):
        w[i,groups.index(names[f]+'_'+str(j+1))]=weight
# Smooth only the shared palm. Avoid transferring influence across fingers.
a,b=edges.T
base=(pts[:,0]<3.4)&(pts[:,0]>-1.7)&(thumb<.01)
for step in range(5):
    acc=w.copy()
    np.add.at(acc,a,w[b])
    np.add.at(acc,b,w[a])
    w[base]=acc[base]/acc[base].sum(axis=1,keepdims=True)
for col,g in enumerate(o.vertex_groups):
    g.remove(list(range(len(pts))))
    for i in np.flatnonzero(w[:,col]>.001):g.add([int(i)],float(w[i,col]),'REPLACE')
bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for f,name in enumerate(names):
    chain=[rig.data.edit_bones[name+'_'+str(k)] for k in (1,2,3)]
    centres=[]
    for x in cuts[f]+[pts[owner==f,0].max()]:
        ref=max(x,3.36)
        q=pts[(owner==f)&(np.abs(pts[:,0]-ref)<.55)]
        y,z=(q.min(0)+q.max(0))[1:]/2
        centres.append(rig.matrix_world.inverted()@(Vector((x,y,z))*.01))
    for j,bone in enumerate(chain):
        bone.head=centres[j]
        bone.tail=centres[j+1]
bpy.ops.object.mode_set(mode='OBJECT')
bm=bmesh.new()
bm.from_mesh(o.data)
uv=bm.loops.layers.uv.verify()
d=bm.verts.layers.deform.verify()
group=o.vertex_groups['hand'].index
last=None
n=64
# Widen over the glove opening, then close the back under the sleeve.
for x,r in [(-8.2,.2),(-8.35,3.12),(-8.55,3.75),(-8.65,3.96),(-8.84,4.08),(-9.12,4.08),(-9.32,3.95),(-9.46,3.82),(-9.65,3.89),(-12.9,3.8),(-13.1,3.93),(-13.3,3.96),(-13.55,3.88),(-13.7,3.7),(-16.45,3.63),(-16.85,3.35),(-17.1,2.9),(-17.4,.01)]:
    row=[]
    for i in range(n):
        a=i*math.tau/n
        p=Vector((x,1.3+r*.94*math.cos(a),.28+r*1.14*math.sin(a)))*.01
        v=bm.verts.new(o.matrix_world.inverted()@p)
        v[d][group]=1
        row.append(v)
    if last:
        for i in range(n):
            j=(i+1)%n
            f=bm.faces.new([last[i],row[i],row[j],last[j]])
            f.smooth=True
            for l,(u,t) in zip(f.loops,[(i,h),(i,x),(i+1,x),(i+1,h)]):l[uv].uv=(u/n,t/24)
    last=row
    h=x
bm.to_mesh(o.data)
bm.free()
bpy.ops.export_scene.fbx(filepath=str(root/'field/FieldHand.fbx'),object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,mesh_smooth_type='FACE')
