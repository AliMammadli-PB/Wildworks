"""Three sacks of cloth, filled and tied (or rolled open) by Blender's cloth solver, for housethings.py. Takes about 2 minutes each.
   python Art/blender/sacks.py        writes Art/genesis/drawings/Sacks.npz: the points in cm, 88 round, 73 rows, then 8 rings of the foot and its middle"""
import bpy, numpy as np
from pathlib import Path
from math import pi, sin, cos
from mathutils import Vector, noise
OUT = Path(__file__).resolve().parents[2] / 'Art/genesis/drawings/Sacks.npz'
def run(name, w, h, tie, seed, frames=70, lean=0., rows=72, lumps=.011, belly=.16, slack=.93, sag=.05):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=frames
    # the tube: circumference 2w, lens-shaped to begin with
    n=88; W=w/100; H=h/100; me=bpy.data.meshes.new('s'); V=[]; F=[]
    for j in range(rows+1):
        t=j/rows
        for i in range(n):
            a=2*pi*i/n; r=W/pi*(.985); x=cos(a)*r*1.12; y=sin(a)*r*.86
            k=(1-.0*t); V.append((x*k+.004*noise.noise(Vector((x*30,y*30,t*9+seed))),y*k+.004*noise.noise(Vector((x*30+9,y*30,t*9+seed))),.01+t*H))
    for j in range(rows):
        for i in range(n): F.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    # the foot: rings to the middle
    base=len(V); R=9
    for q in range(1,R):
        for i in range(n):
            a=2*pi*i/n; r=W/pi*.985*(1-q/R); V.append((cos(a)*r*1.12,sin(a)*r*.86,.01))
    c=len(V); V.append((0,0,.01)); ring=lambda q,i: (i%n) if q==0 else base+(q-1)*n+i%n
    for q in range(R-1):
        for i in range(n): F.append((ring(q,i+1),ring(q,i),ring(q+1,i),ring(q+1,i+1)))
    for i in range(n): F.append((ring(R-1,i+1),ring(R-1,i),c))
    me.from_pydata(V,[],F); me.update(); o=bpy.data.objects.new('s',me); sc.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o
    # filling: a heavy soft body stands inside it as a hidden collider that swells
    bpy.ops.mesh.primitive_plane_add(size=6); fl=bpy.context.object; fl.modifiers.new('c','COLLISION'); fl.collision.cloth_friction=30; fl.collision.thickness_outer=.004
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=1); g=bpy.context.object
    fill=.70 if tie else .80
    for v in g.data.vertices:
        d=v.co.normalized(); r=W/pi*slack*(1.0-belly*(d.z*.5+.5)**1.6-.06*max(0,-d.z-.6)); f=1+.09*noise.noise(d*1.7+Vector((seed,0,0)))
        xy=Vector((d.x,d.y)); L=min(1,xy.length*1.55); xy=xy.normalized()*L if xy.length>1e-5 else xy
        z=max(-.95,min(.96,d.z*1.05)); v.co=Vector((xy.x*r*1.06*f,xy.y*r*.86*f,(z*.5+.5)*H*fill*(1+.05*noise.noise(d*1.5+Vector((0,seed,0))))+.012))
    g.data.update(); N=[v.normal.copy() for v in g.data.vertices]
    for v,nn in zip(g.data.vertices,N):
        dist=noise.voronoi(v.co*(1/.085)+Vector((seed,seed,0)))[0]; v.co+=nn*(lumps*(1-2.0*min(1,dist[0])**2)); v.co.z=max(.012,v.co.z)
    g.data.update(); g.modifiers.new('c','COLLISION'); g.collision.cloth_friction=6; g.collision.thickness_outer=.004; g.collision.use_culling=False
    g.scale=(.86,.86,.9); g.keyframe_insert('scale',frame=1); g.scale=(1.0,1.0,1.0); g.keyframe_insert('scale',frame=20)
    # the neck: a ring of rows drawn together by a pin that follows a shrinking shape
    vg=o.vertex_groups.new(name='pin'); 
    if tie:
        nr=[j for j in range(rows+1) if abs(j/rows-tie)<.016]; idx=[j*n+i for j in nr for i in range(n)]; vg.add(idx,1.,'REPLACE')
        o.shape_key_add(name='b'); k=o.shape_key_add(name='t')
        for j in nr:
            for i in range(n):
                p=V[j*n+i]; a=2*pi*i/n; r=.026*(1+.34*cos(a*11+seed)+.12*sin(a*5+seed)); k.data[j*n+i].co=(cos(a)*r+lean*.01,sin(a)*r,H*(fill+sag)+(p[2]-.01-H*tie))
        top=[rows-1,rows]
        for j in top:
            for i in range(n):
                p=V[j*n+i]; a=2*pi*i/n; r=.075*(1+.42*cos(a*9+seed)+.25*sin(a*4+seed*2)); k.data[j*n+i].co=(cos(a)*r+lean*.022,sin(a)*r,H*(fill+sag)+(1-tie)*H*(.80+.16*sin(a*3+seed)))
        vg.add([j*n+i for j in top for i in range(n)],.55,'REPLACE')
        k.value=0; k.keyframe_insert('value',frame=6); k.value=1; k.keyframe_insert('value',frame=44)
    else:
        o.shape_key_add(name='b'); k=o.shape_key_add(name='t'); z0=H*.90; j0=int(rows*.86)
        for j in range(j0,rows+1):
            for i in range(n):
                a=2*pi*i/n; l=(j-j0)/rows*H; wob=1+.05*sin(a*3+seed)+.03*sin(a*7+seed*2); rr=W/pi*.95*wob; q=.013*(1+.3*sin(a*4+seed)); arc=min(l,pi*q)/q; dn=max(0,l-pi*q); x=rr+q*(1-cos(arc))+.004*sin(a*13); z=z0+q*sin(arc)-dn+.012*sin(a*2+seed)
                k.data[j*n+i].co=(cos(a)*x*1.08,sin(a)*x*.90,z)
            vg.add([j*n+i for i in range(n)],.75 if j<rows-3 else .35,'REPLACE')
        k.value=0; k.keyframe_insert('value',frame=6); k.value=1; k.keyframe_insert('value',frame=36)
    m=o.modifiers.new('cl','CLOTH'); s=m.settings; s.quality=9; s.mass=.35; s.tension_stiffness=s.compression_stiffness=22; s.shear_stiffness=8; s.bending_stiffness=.18; s.air_damping=2.; s.tension_damping=8; s.compression_damping=8
    s.vertex_group_mass='pin'; s.pin_stiffness=1.
    cs=m.collision_settings; cs.collision_quality=4; cs.distance_min=.004; cs.use_self_collision=True; cs.self_distance_min=.003; cs.self_friction=8
    m.point_cache.frame_start=1; m.point_cache.frame_end=frames
    for f in range(1,frames+1): sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg).to_mesh(); P=np.array([v.co for v in e.vertices],'f')*100
    print('WW sack', name, P.min(0), P.max(0), flush=True); return P.astype('f4')
if __name__=='__main__':
    J={'tied':dict(w=66,h=98,tie=.80,seed=3.,lean=1.),'slump':dict(w=70,h=88,tie=.80,seed=11.,lean=5.,belly=.24,sag=.02,slack=.95),'open':dict(w=66,h=74,tie=0,seed=21.,belly=.10,slack=.96)}
    np.savez_compressed(OUT, **{a: run(a, **k) for a, k in J.items()})
