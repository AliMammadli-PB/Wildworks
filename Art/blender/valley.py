"""500 m heightfield, grooved river, workshop terraces and canopy floor.
blender -b --python Art/blender/valley.py [-- Desert]   (Desert: dunes, a wadi where the river runs, stepped mesas)
blender -b --python Art/blender/valley.py -- Plains     (2 km: a flat building plain 600 m across its radius, low hills,
                                                         then a ring of mountains; a wide river crosses 430 m from the camp)"""
import bpy,json,math,sys
from mathutils import noise,Vector
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'genesis'
bpy.ops.wm.read_factory_settings(use_empty=True)
NAME=sys.argv[-1] if sys.argv[-1] in ('Desert','Plains') else 'Valley'
n,SIZE=(768,2000) if NAME=='Plains' else (512,500)
def smooth(v):
    v=max(0,min(1,v))
    return v*v*(3-2*v)
def height(x,y):
    d=math.hypot(x,y)
    def a(scale):return noise.noise(Vector((x/scale,y/scale,1.38)))
    if NAME=='Plains':
        # Ground to build a factory on: it rolls by less than half a metre over a hundred. The hills start 560 m out.
        h=(.45*a(140)+.12*a(35))*smooth((d-30)/60)
        h+=smooth((d-560)/160)*(6+8*a(90))+smooth((d-760)/200)*(70+60*a(110)+14*a(25)+3*a(6))
        bank=abs(-y-430-40*math.sin(x/160))
        t=smooth((bank-4)/12)
        return h*t+(-2.5+max(0,bank-2)*.3+.15*a(3))*(1-t)
    elif NAME=='Desert':
        # Long dunes with a soft windward side and a sharper crest, running across the wind; flat-topped mesas beyond.
        phase=(x*.83+y*.56)/15+3.2*a(60)
        dune=(.5+.5*math.sin(phase))**1.7*(4.2+2.2*a(90))
        h=(2.5*a(70)+dune+.05*math.sin(phase*9))*smooth((d-17)/26)
        # Mountains you can walk up: broad ridges, no ledges. The slope limit below makes every face climbable.
        h+=smooth((d-120)/110)*(46+44*a(45)+9*a(11)+.5*a(3))
    else:
        h=(5*a(41)+1.3*a(12)+.28*a(3))*smooth((d-17)/26)
        h+=.095*a(1.5)*smooth((d-7)/8)
        h+=smooth((d-128)/106)*(38+39*a(38)+10*a(8)+3*a(3))
    # River running along X with an eroded shelf, water level -1.3 metres.
    bank=abs(-y-34-6*math.sin(x/20))
    t=smooth((bank-2)/7)*1.
    return h*t+(-2.5+max(0,bank-1)*.54+.15*a(3))*(1-t)
h=[[height((i/n-.5)*SIZE,(j/n-.5)*SIZE) for i in range(n+1)] for j in range(n+1)]
if True:  # both maps: the valley's ravines were where the player got wedged
    # Nothing steeper than 31 degrees (the character walks up to 46): lower every point that stands too far above a
    # neighbour, sweeping both ways until nothing changes. Peaks become scree slopes; the river bed is untouched.
    step=SIZE/n*math.tan(math.radians(31)); N=n+1
    near=[(-1,-1,step*1.414),(-1,0,step),(-1,1,step*1.414),(0,-1,step)]
    for sweep in range(6):
        moved=0
        for order,sign in ((range(N),1),(range(N-1,-1,-1),-1)):
            for j in order:
                row=h[j]
                for i in order:
                    z=row[i]
                    for dj,di,lim in near:
                        jj,ii=j+dj*sign,i+di*sign
                        if 0<=jj<N and 0<=ii<N and h[jj][ii]+lim<z: z=h[jj][ii]+lim
                    if z<row[i]: row[i]=z; moved+=1
        if not moved: break
    worst=max(abs(h[j][i]-h[j][i+1]) for j in range(N) for i in range(n))
    assert worst<=step+1e-6, worst   # the check: no edge of the grid is steeper than the limit
    print('WW terrain max height %.1f m, steepest edge %.1f deg'%(max(map(max,h)),math.degrees(math.atan(worst*n/SIZE))))
vs=[((i/n-.5)*SIZE,(j/n-.5)*SIZE,z) for j,row in enumerate(h) for i,z in enumerate(row)]
faces=[]
for j in range(n):
    for i in range(n):
        k=j*(n+1)+i
        faces.extend([(k,k+1,k+n+2),(k,k+n+2,k+n+1)])
me=bpy.data.meshes.new(NAME)
me.from_pydata(vs,[],faces)
uv=me.uv_layers.new()
uv.data.foreach_set('uv',[v/3.5 for f in faces for k in f for v in vs[k][:2]])
for f in me.polygons:f.use_smooth=True
bpy.context.scene.collection.objects.link(bpy.data.objects.new(NAME,me))
bpy.ops.export_scene.gltf(filepath=str(out/(NAME+'.gltf')),export_format='GLTF_SEPARATE')
(out/(NAME+'.json')).write_text(json.dumps(dict(n=n,size=SIZE,heights=h)))
