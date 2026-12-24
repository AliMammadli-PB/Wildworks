import sys
sys.argv=['film.py']+sys.argv[1:]
F='/home/user/ww-models/Tools/film/film.py'; __file__=F
src=open(F,encoding='utf-8').read(); a=src.index("if __name__ == '__main__':"); exec(compile(src[:a],F,'exec'),globals())
def s261():   # camp in the morning
    light(SUN,3.); wood(); x,y=LAND_; g=soil(x,y); F_=Vector((x,-y,g)); c=found('Campfire',F_+Vector((.95,.1,0)),0,1.); flames(F_+Vector((.95,.1,.10)),9,.42); lamp('POINT',F_+Vector((.95,.1,.35)),F_,60,.12,(1.,.50,.16)); y_=beside('You',x-.05,-y+.25,-.15,.40,g+.42); y_.curl('L',.4,.3); y_.curl('R',.4,.3); y_.pose(Sit=1); r,k,n=receiver(); r.location=F_+Vector((.25,-.45,.17)); r.rotation_quaternion=Euler((-.2,0,.5)).to_quaternion(); L=camera(32,4.); sm=paint('SmokeC',(.6,.62,.65),1.,alpha=.016); q=random.Random(1); [mesh(f'Sm{i}',*ball((x+.95+.012*i*q.uniform(-.6,1.6),-y+.1+.008*i*q.uniform(-1,1),g+.8+.045*i+q.uniform(-.1,.1)),.06+.0075*i*q.uniform(.6,1.4),n=16),sm) for i in range(130)]
    def go(t,f):
        y_.bend('head',(0,1,0),.28); y_.pose(f,Sit=1); w=[y_.hand('R',(x+.52,-y+.05,g+.62),(.9,0,-.1),(0,.2,1),.15),y_.hand('L',(x+.48,-y+.38,g+.60),(.9,0,-.1),(0,.2,1),.15)]
        look(F_+Vector((2.1+.02*t,-2.7,1.25)),F_+Vector((.35,.25,.75)),0,.1,t,3); L.data.dof.focus_distance=3.3; return [r,*w]
    return go
def s262():   # far off an orange cloth in the trees
    light(SUN,4.); globals()['CLEAR']=20.; wood(60); under_trees(); cover(LAND_,60.); x,y=LAND_; e,q=bring('CanopyHung')
    with bpy.data.libraries.load(str(ROOT/'Art/film/CanopyOrange.blend')) as (h,w): w.materials=[m for m in h.materials if 'Canopy' in m]
    for o in q.values():
        if o.type=='MESH':
            for j,mm in enumerate(o.data.materials):
                if mm and ('Canopy' in mm.name or 'Olive' in mm.name or 'Cloth' in mm.name or 'Silk' in mm.name): o.data.materials[j]=w.materials[0]
            print('MATS',o.name,[mm.name for mm in o.data.materials if mm])
    p=Vector((x+19,-y+22,0)); e.location=(p.x,p.y,land(p.x,-p.y)+1.); e.scale=[1.5]*3; m=beside('You',x+3.2,-y+2.2,.86,.02,land(x+3.2,y-2.2)+.97); m.pose(Stand=1); camera(38)
    def go(t,f): m.pose(f,Stand=1); look(Vector((x-1.2,-y-2.6,land(x,y)+1.95)),Vector((x+9,-y+9.4,land(x,y)+2.6)),0,.1,t,4); return [m.root]
    return go
def s263():   # blue on the snow
    light(SUN_AIR,3.4,.7); n=160; g=np.linspace(-30,30,n); X,Y=np.meshgrid(g,g); Z=.35*np.sin(X/5+1)*np.cos(Y/6)+.12*np.sin(X/1.7+np.sin(Y/2))+np.clip(Y-6,0,40)*.35; gz=lambda a,b: float(Z[int((b+30)/60*(n-1)),int((a+30)/60*(n-1))]); i=np.arange(n*n).reshape(n,n); P=Z.copy()
    for k in range(16): u=-7+k*.62; v=-3.2+.35*u+.14*(-1)**k; P-=.14*np.exp(-((X-u)**2+(Y-v)**2)/.03)
    m=paint('SnowS',(.80,.84,.90),.7); m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=.0; mesh('SnowG',np.stack([X,Y,P],-1).reshape(-1,3).tolist(),np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4).tolist(),m,True); e,q=bring('CanopySnow'); e.location=(0,1.0,gz(0,1.)+.05); r=random.Random(5)
    for k in range(26): a,b=r.uniform(-22,22),r.uniform(6,28); found('SnowSpruce'+'ABC'[k%3],(a,b,gz(a,b)-.1),r.uniform(0,6),r.uniform(.8,1.2))
    camera(32)
    def go(t,f): look(Vector((-5.5+.05*t,-9.5,3.3)),Vector((-.2,1.5,.8)),0,.1,t,5); return []
    return go
def s264():   # the small boat goes out
    dawn(Vector((.55,.80,.10)),4.,.5); mesh('Out',*box(-4000,4000,-3,9000,-.6,-.5),evening_water(),False); mesh('Shore',*box(-60,60,-30,1.5,-.9,-.42),surf('ShoreS','asphalt_track',4.,(.62,.52,.42),None,.6),False); b=found('MotorBoat',(0,0,0),math.pi/2+.35,1.); rnd=random.Random(2)
    pass
    n_=beside('Nigar',0,0,0,.10,.0); n_.pose(Sit=1); n_.root.parent=None; camera(40)
    def go(t,f): b.location=(3.4+.3*t,19+1.1*t,-.62); n_.root.location=b.location+Vector((-.1,-.3,.95)); n_.root.rotation_quaternion=Euler((0,0,math.pi/2-.3)).to_quaternion(); n_.pose(f,Sit=1); look(Vector((-1.2,-7.5,1.7)),Vector((1.5,12,.7)),0,.15,t,6); return [b,n_.root]
    return go
def s265():   # the desk by night, a hand on the switch
    was=SEEN['You']; SEEN['You']=(.42,-1.02,math.pi-.55); w,p=meeting(('You',),False,.22,True); SEEN['You']=was
    for o in bpy.data.objects:
        if o.type=='LIGHT': o.data.energy*=.4; o.data.color=(.55,.70,1.) if o.data.type=='AREA' else o.data.color
    y=p['You']; y.curl('R',.5,.35); L=camera(48,2.8); mats['SetDial'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=2.4; R_=Euler((0,0,1.05)).to_matrix(); O=SET+Vector((0,.10,0)); K=O+R_@Vector((.17,-.225,.055))
    def go(t,f): heed(y,t,2,.1); at=O+R_@Vector((-.42,-1.0,.36)); look(at,O+R_@Vector((.05,-.20,.13)),0,.1,t,7); L.data.dof.focus_distance=.85; return [y.hand('R',K,R_@Vector((-.1,.95,-.2)),(.1,-.1,1),.16)]
    return go
def s266():   # the friends come for him: the boat under the lighthouse, first light
    dawn(Vector((-.60,.80,.12)),4.,.6); mesh('Out',*box(-4000,4000,-3000,9000,-.6,-.12),evening_water(),False); e=empty('BoatAt'); old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ROOT/'Art/genesis/found/GX_MotorBoat.glb')); [setattr(o,'parent',o.parent or e) for o in bpy.data.objects if o not in old and o!=e]; wake(e); mats['Foam'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.16
    p={}
    for w,at in (('Ilkin',(-2.02,.38,.47)),('Rauf',(-2.02,-.34,.47)),('Nigar',(.60,-.31,.45))): b=p[w]=Body(w,e); b.root.location=at; b.pose(Sit=1)
    b=p['Nigar']; b.curl('L',.75,.5); b.curl('R',.75,.5); p['Ilkin'].curl('L',.35,.3); p['Ilkin'].curl('R',.35,.3); p['Rauf'].curl('L',.35,.3); p['Rauf'].curl('R',.05,.05)
    for k,(a,far,size,turn) in enumerate(((157.,330,2.6,.4),(163.,380,3.0,1.9),(150.5,420,2.2,2.6),(170.,420,2.6,.9))): a=math.radians(a); found('SeaCliff'+str(k%3+1),(far*math.cos(a),far*math.sin(a),-2),turn,size)
    a=math.radians(157.5); T=Vector((345*math.cos(a),345*math.sin(a),22.)); found('Lighthouse',T,0,1.6); g=mesh('LampOn',*ball((0,0,0),1.6,(1,1,1),16),paint('LampOnM',(1.,.72,.38),.5,glow=40.)); g.location=T+Vector((0,0,25.5))
    L=camera(38,4.); lamp('AREA',(3.8,-4.,2.8),(-1.0,0,1.),150,2.4,(1.,.84,.70),parent=e)
    def go(t,f):
        n_,r_,i_=(p[k] for k in ('Nigar','Rauf','Ilkin')); m=rides(e,t); n_.bend('spine01',(0,1,0),.12); n_.bend('head',(0,1,0),-.16); r_.bend('head',(0,0,1),-.35); i_.bend('head',(0,0,1),-.25+.05*wobble(5,t,2.)); [b.pose(f,Sit=1) for b in p.values()]; w=.13*math.sin(6.5*t)
        out=[n_.hand('L',(1.0,-.17,.76),(.75,.1,.45),(-.2,.5,.85),.13),n_.hand('R',(1.0,-.47,.76),(.75,-.1,.45),(-.2,-.5,.85),.13),r_.hand('L',(-1.46,-.22,.66),(.95,.0,-.25),(.25,0,1),.15),r_.hand('R',(-1.62,-.72+w,1.72),(.05,.7*w,1.),(-1.,.1,.05),.15),i_.hand('R',(-1.46,.28,.66),(.95,.0,-.25),(.25,0,1),.15),i_.hand('L',(-1.46,.50,.66),(.95,.0,-.25),(.25,0,1),.15)]
        at=Vector((4.5-.04*t,-2.75,1.62)); to=Vector((-.7,.28,1.12)); look(at,to,0,.12,t,9); L.data.dof.focus_distance=4.9; return [e,*out]+[b.root for b in p.values()]
    return go
for n,x in ((266,.0),(261,.6),(262,.6),(263,.0),(264,.2),(265,.7)): SHOTS[n]=globals()[f's{n}']; SECONDS[n]=6; EXPOSE[n]=x
for n in A.shot.split(','): shoot(int(n))
