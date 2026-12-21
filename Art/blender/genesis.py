"""Blender -b -P genesis.py. Centimetres; X forward, Y right in the game."""
import bpy, math, random
from pathlib import Path
from math import pi,cos,sin
from mathutils import Vector
out=Path(__file__).resolve().parents[1]/'genesis'
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(13)
palette={'ink':(0.016,0.022,0.026),'boot':(.039,.047,.05),'slate':(.095,.124,.14),'red':(.52,.054,.022),'gold':(.94,.31,.047),'steel':(.33,.38,.4),'ivory':(.69,.65,.52),'visor':(.015,.092,.13),'glow':(.07,.82,.67),'hide':(.185,.085,.042),'wood':(.38,.195,.08),'olive':(.095,.123,.069),'leaf':(.165,.32,.043),'rock':(.19,.176,.155),'ore':(.40,.13,.05),'mud':(.35,.16,.097)}
mats={}
for name,color in palette.items():
    m=bpy.data.materials.new('GX_'+name)
    m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Metallic'].default_value=.88 if name in ('steel','visor') else .08
    b.inputs['Roughness'].default_value=.16 if name=='visor' else .42 if name in ('gold','steel') else .76
    if name=='glow':
        b.inputs['Emission Color'].default_value=(*color,1)
        b.inputs['Emission Strength'].default_value=2
    mats[name]=m
parts=[]
def part(at,dims,mat,bev=0,rot=(0,0,0)):
    o=bpy.context.object
    o.location=Vector((at[0],-at[1],at[2]))*.01
    o.dimensions=Vector(dims)*.01
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.rotation_euler=rot
    o.data.materials.append(mats[mat])
    if bev:
        b=o.modifiers.new('edge','BEVEL')
        b.width=bev*.01
        b.segments=3
        bpy.ops.object.modifier_apply(modifier=b.name)
    else:
        for poly in o.data.polygons:poly.use_smooth=True
    parts.append(o)
    return o
def box(at,dims,mat='slate',bev=.3,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add()
    return part(at,dims,mat,bev,rot)
def oval(at,dims,mat='ink',rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12)
    return part(at,dims,mat,0,rot)
def tube(at,r,h,mat='steel',rot=(0,0,0),n=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n)
    return part(at,(r*2,r*2,h),mat,.04,rot)
def rod(start,end,r,mat):
    a,b=Vector(start),Vector(end)
    v=b-a
    tube((a+b)/2,r,v.length,mat,Vector((v.x,-v.y,v.z)).to_track_quat('Z','Y').to_euler(),12)
def ring(p,r,w,mat,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=r/100,minor_radius=w/100,major_segments=32,minor_segments=8)
    part(p,tuple(d*100 for d in bpy.context.object.dimensions),mat,0,rot)
def finish(name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join()
    o=bpy.context.object
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    o.name=o.data.name='GX_'+name
    parts.clear()
ax=(0,pi/2,0)
# Segmented protective equipment. Separate sections also drive the first-person rig.
oval((0,0,0),(26,25,29),'slate')
oval((6,0,1),(20,24,21),'ink')
oval((9,0,2),(16,22,16),'visor')
box((8,0,11),(15,25,3),'gold',1.3)
box((10,0,-8),(12,14,8),'boot',2)
for y in [-1,1]:
    tube((11,8*y,-7),3,5,'gold',ax)
    tube((14,8*y,-7),2.4,1,'ink',ax)
    box((-2,12*y,-1),(9,4,14),'gold',1.8)
    box((3,12*y,2),(3,1,4),'glow')
for z in [-10,-8,-6]:box((16,0,z),(1,8,.7),'slate')
finish('Helmet')
oval((0,0,24),(29,45,57),'boot')
box((2,0,29),(30,43,39),'slate',6)
box((15,0,31),(6,31,24),'olive',2)
for y in [-16,16]:
    box((17,y,31),(5,6,37),'ink',1)
    box((20,y,34),(2,6,5),'gold')
    box((17,y*.6,16),(10,13,14),'olive',1)
    box((22,y*.6,19),(2,13,5),'hide')
box((19,2,35),(2,14,5),'ivory')
for i in range(3):box((20.3,-3+i*3,35),(1,1,3),'ink')
tube((0,0,50),13,7,'ink')
tube((0,0,53),13,1,'gold')
box((0,0,4),(34,45,8),'ink',3)
box((18,0,4),(3,10,6),'steel')
finish('Suit')
for name,width,length in [('Sleeve',14,29),('Leg',19,44),('Shin',15,39)]:
    oval((0,0,length*.5),(width,width,length+5),'olive')
    for i in range(5):
        tube((0,0,length*(.18+.045*i)),width*(.42+.018*i),1.2,'boot')
    box((width*.36,0,length*.65),(width*.35,width*.83,length*.59),'slate',2)
    tube((0,0,length*.88),width*.44,3,'gold')
    tube((0,0,length*.94),width*.44,2,'ink')
    finish(name)
box((3,0,5),(29,13,9),'boot',3)
box((3,0,1),(30,14,3),'ink',1)
box((-3,0,13),(16,14,14),'hide',3)
for j in range(4):box((6,0,9+j*1.5),(3,11,1),'slate')
finish('Boot')
# Glove wraps around a shaft along Z. Skin and plates are different materials.
for opened in [False,True]:
    oval((-.6,3.5,0),(10,5.5,10),'boot')
    oval((-3,4.3,0),(9,6,9),'hide')
    box((-1,6,0),(8,2,8),'slate',.85)
    for j in range(3):box((.2-j*1.8,7,0),(.7,.5,6),'boot')
    for i in range(4):
        z=3.35-i*2.15
        pts=[(2,3.5,z),(5.3,2.8,z),(7.9,2.5,z),(9.4-i*.36,2.7,z)] if opened else [(2,3.5,z),(3.35,.5,z),(2,-2.1,z),(-.6,-2.45,z)]
        for j,(a,b) in enumerate(zip(pts,pts[1:])):
            rod(a,b,1.1 if j<2 else .98,'boot' if j!=1 else 'ink')
            oval(a,(2.32,2.32,2.24),'boot')
        oval(pts[-1],(2,2,2),'boot')
        box((2,4.5,z),(2.7,.74,1.6),'gold' if not i else 'slate',.32)
    rod((-4,3,3),(-3,-1,4),1.5,'hide')
    rod((-3,-1,4),(-.5,-2.3,3),1.4,'boot')
    oval((-.5,-2.3,3),(3,2.8,3),'boot')
    tube((-7,5,0),5,5,'ink',ax)
    tube((-8,5,0),5.2,1.4,'gold',ax)
    finish('Open' if opened else 'Grip')
# Physical field case, inside facing -X.
box((2,0,0),(7,54,39),'olive',3)
box((-1,0,0),(3,51,36),'ink',1)
for z in [-18,18]:
    box((-2,0,z),(6,52,2),'hide',.65)
    for y in [-20,20]:box((-5,y,z),(3,4,2.5),'gold')
for y in [-26,26]:box((-2,y,0),(6,2,37),'hide')
for y in [-24,-12,0,12,24]:box((-2.6,y,-1),(3,.4,30),'slate')
for z in [-16,-6,4,14]:box((-2.6,0,z),(3,48,.4),'slate')
for y in [-7,7]:box((0,y,20),(3,3,5),'boot')
box((0,0,22),(3,16,2),'boot')
finish('Pack')
# Resource models
for name,c in [('Stone','rock'),('Clay','mud'),('IronOre','ore'),('Coal','ink'),('Flint','slate')]:
    for i in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1)
        part((i*3,random.random()*5,2.5),(8,7,5),c,0,(0,0,i))
        for f in parts[-1].data.polygons:f.use_smooth=False
    finish(name)
for i in range(6):
    a=i*1.03
    oval((4*cos(a),4*sin(a),1.6),(12,4,.8),'leaf' if i%2 else 'olive',(0,-.18,-a))
finish('Leaf')
for i in range(4):rod((0,i,1),(13-i,3,1.3),.42,'ivory')
finish('Fiber')
for name,r in [('Branch',.9),('Wood',3)]:
    rod((-8,0,r),(8,0,r),r,'hide')
    if r<1:rod((0,0,r),(4,4,1.7),.65,'wood')
    else:tube((8,0,3),2.9,.25,'wood',ax)
    finish(name)
for name,c in [('Rope','wood'),('Cable','ink'),('Pipe','steel')]:
    for i in range(4):ring((0,0,1+1.1*i),5,.64,c)
    box((0,5,2.5),(2,2,5),'gold')
    finish(name)
for name,c in [('Plank','wood'),('Ingot','steel'),('Plate','slate'),('Biomass','olive'),('Filter','ivory')]:
    for i in range(3):box((i*.38,i*.29,.95+i*2),(15,6,1.82),c,.25)
    finish(name)
ring((0,0,1),4,1.75,'steel')
for j in range(12):
    a=j*pi/6
    box((5.9*cos(a),5.9*sin(a),1),(2.2,2,2),'slate',.2,(0,0,-a))
finish('Gear')
for name,c in [('Oil','ink'),('Fuel','red'),('Water','visor')]:
    tube((0,0,6),4,12,c)
    for z in [1,5,10]:tube((0,0,z),4.15,.55,'steel')
    finish(name)
# Modular industrial equipment
for name in ['Bio','Miner','Kiln','Smelter','Press','Splitter','Pole','CoalGen','Pump','OilRig','Refinery','FuelGen','Merger','Station']:
    pole=name=='Pole'
    r=17 if pole else 66
    box((0,0,6),(2*r,2*r,12),'boot',2)
    if pole:
        tube((0,0,135),6,270,'steel')
        for z in [50,225,245,265]:tube((0,0,z),9,8,'gold')
    else:
        box((0,0,48),(119,121,79),'slate',6)
        for sign in (-1,1):
            box((sign*59,0,47),(8,55,44),'gold',1)
            box((sign*63,0,47),(3,47,36),'ink')
            for side in (-48,48):box((sign*57,side,51),(12,11,87),'gold',2)
            for z in range(24,80,9):box((0,sign*61,z),(67,3,4),'boot')
        if name in ['Bio','Kiln','Smelter','CoalGen','Refinery','FuelGen']:
            tube((0,0,114),43,60,'red' if name in ['Kiln','Smelter'] else 'olive')
            for z in [88,104,138]:tube((0,0,z),45,4,'steel')
            for x in [-26,26]:tube((x,0,154),10,35,'boot')
        elif name in ['Miner','Press','OilRig','Pump']:
            for y in [-38,38]:box((0,y,135),(65,15,105),'steel',3)
            box((0,0,182),(82,110,22),'gold',3)
            tube((0,0,135),19,88,'boot')
            for z in range(106,177,14):tube((0,0,z),24,6,'gold')
        elif name=='Station':
            box((0,0,138),(57,105,108),'boot',7)
            box((-29,0,145),(6,86,59),'visor',3)
            for z in range(130,160,8):box((-33,0,z),(2,62,2),'glow')
            tube((0,0,342),4,310)
            for z in range(260,510,55):box((0,0,z),(5,55,5),'gold')
            tube((0,0,500),6,12,'glow')
        else:box((0,0,90),(104,104,14),'gold',2)
    finish(name)
for name in ['Base','Floor','Roof','Wall','Window','Door','Stairs']:
    if name in ['Floor','Roof','Base']:
        for i in range(10):box((i*30-135,0,-5),(29.7,300,10),'wood' if name!='Roof' else 'slate',.6)
        if name=='Base':
            for x in [-125,125]:
                for y in [-125,125]:box((x,y,-34),(23,23,64),'hide',2)
    elif name=='Stairs':
        for i in range(15):box((i*20-140,0,20*i+10),(20,150,20),'wood',.8)
        for y in [-70,70]:rod((-150,y,0),(150,y,300),6,'steel')
    elif name=='Door':
        box((0,0,148),(10,130,296),'hide',1)
        for z in [24,258]:box((0,0,z),(13,128,14),'steel')
        box((-9,46,126),(9,22,7),'gold')
    else:
        for i in range(15):
            z=i*20+10
            if name=='Window' and 95<z<230:
                for y in [-110,110]:box((0,y,z),(12,80,19.9),'wood',.5)
            else:box((0,0,z),(12,300,19.9),'wood',.5)
        for y in [-142,142]:box((0,y,150),(16,16,300),'hide')
    finish(name)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(out/'FieldKit.gltf'),export_format='GLTF_SEPARATE',export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'FieldKit.blend'))
