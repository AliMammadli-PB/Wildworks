import sys
sys.argv=['film.py']+sys.argv[1:]
F='/home/user/ww-models/Tools/film/film.py'; __file__=F
src=open(F,encoding='utf-8').read(); a=src.index("if __name__ == '__main__':"); exec(compile(src[:a],F,'exec'),globals())
def s261():   # camp in the morning
    light(SUN,3.); wood(); x,y=LAND_; g=soil(x,y); F_=Vector((x,-y,g)); c=found('Campfire',F_+Vector((.95,.1,0)),0,1.); fl=flames(F_+Vector((.95,.1,.10)),14,.52); fg=mats['FlameG'].node_tree.nodes; [setattr(q_.inputs[1],'default_value',1.15) for q_ in fg if q_.type=='MATH' and q_.name=='Much']; lamp('POINT',F_+Vector((.95,.1,.35)),F_,60,.12,(1.,.50,.16)); y_=beside('You',x-.05,-y+.25,-.15,.40,g+.42); y_.curl('L',.4,.3); y_.curl('R',.4,.3); y_.pose(Sit=1); r,k,n=receiver(); r.location=F_+Vector((.25,-.45,.17)); r.rotation_quaternion=Euler((-.2,0,.5)).to_quaternion(); L=camera(32,4.); sm=paint('SmokeC',(.6,.62,.65),1.,alpha=.016); q=random.Random(1); [mesh(f'Sm{i}',*ball((x+.95+.012*i*q.uniform(-.6,1.6),-y+.1+.008*i*q.uniform(-1,1),g+.8+.045*i+q.uniform(-.1,.1)),.06+.0075*i*q.uniform(.6,1.4),n=16),sm) for i in range(130)]
    def go(t,f):
        y_.bend('head',(0,1,0),.28); y_.pose(f,Sit=1); w=[y_.hand('R',(x+.52,-y+.05,g+.62),(.9,0,-.1),(0,.2,1),.15),y_.hand('L',(x+.48,-y+.38,g+.60),(.9,0,-.1),(0,.2,1),.15)]
        look(F_+Vector((2.1+.02*t,-2.7,1.25)),F_+Vector((.35,.25,.75)),0,.1,t,3); L.data.dof.focus_distance=3.3; return [r,*w]
    return go
def recolour(q,name):   # the hung cloth in the colour of another canopy
    with bpy.data.libraries.load(str(ROOT/f'Art/film/{name}.blend')) as (h,w): w.materials=[m for m in h.materials if 'Canopy' in m]
    for o in q.values():
        if o.type=='MESH':
            for j,mm in enumerate(o.data.materials):
                if mm and any(k in mm.name for k in ('Canopy','Olive','Cloth','Silk')): o.data.materials[j]=w.materials[0]
def sag(a,b,low=.4,n=14): return [tuple(Vector(a).lerp(Vector(b),k/n)-Vector((0,0,low*4*k/n*(1-k/n)))) for k in range(n+1)]
def s262():   # an orange canopy caught in the crowns, its lines and the empty harness under it
    light(SUN,4.); globals()['CLEAR']=20.; wood(60); under_trees(); cover(LAND_,60.); x,y=LAND_; near=60.; X,Y,Z,H_,rn=stand((x-near,y-near,x+near,y+near),1.25)
    F_=Vector((.72,.70,0)).normalized(); R_=Vector((.70,-.72,0)); M=Vector((x+3.2,-y+2.2,0)); k=min(range(len(X)),key=lambda i:(Vector((X[i],-Y[i],0))-(M+F_*8.5-R_*1.6)).length); T=Vector((X[k],-Y[k],Z[k])); print('TREE',T-M,H_[k])
    c=T+Vector((0,0,4.9))-F_*.7; e,q=bring('CanopyHung'); recolour(q,'CanopyOrange'); e.location=c-Vector((0,0,4.6)); e.scale=[1.15]*3; r=random.Random(4); kinds=[bpy.data.objects[f'Wood_Branch{j}'] for j in (1,2,3)]
    for j in range(26): o=bpy.data.objects.new(f'Hold{j}',kinds[j%3].data); S.collection.objects.link(o); w=r.uniform(0,6.28); o.location=T+Vector((.15*math.cos(w),.15*math.sin(w),3.2+.16*j)); o.rotation_euler=(r.uniform(-.4,.4),r.uniform(-.15,.2),w); z_=r.uniform(1.2,1.9); o.scale=(z_,)*3
    P=c-R_*1.7-F_*.8; P.z=T.z+1.75; ln=[tube(sag(c+R_*(-2.2+.42*j)+F_*r.uniform(-.7,.3)+Vector((0,0,r.uniform(-.5,.2))),P+Vector((r.uniform(-.1,.1),0,.42)),r.uniform(.05,.35)),.007,5) for j in range(11)]; mesh('LinesO',*join(ln),paint('LineO',(.70,.62,.50),.7)); b,qb=bring('Pack'); b.location=P; b.rotation_quaternion=Euler((.2,.15,.6)).to_quaternion()
    m=beside('You',M.x,M.y,.80,.02,land(M.x,-M.y)+.97); m.pose(Stand=1); L=camera(34); lamp('AREA',c-F_*5-R_*3,c,420,2.5,(1.,.90,.76))
    def go(t,f): m.bend('head',(0,1,0),-.30); m.pose(f,Stand=1); look(M-F_*3.4+R_*1.0+Vector((0,0,land(M.x,-M.y)+1.75)),T-F_*1.-R_*.3+Vector((0,0,2.7)),0,.1,t,4); return [m.root]
    return go
def s263():   # a blue canopy on the snow: its lines, a pack, and the steps of two who went away
    light(SUN_AIR,3.4,.7); n=160; g=np.linspace(-30,30,n); X,Y=np.meshgrid(g,g); Z=.35*np.sin(X/5+1)*np.cos(Y/6)+.12*np.sin(X/1.7+np.sin(Y/2))+np.clip(Y-6,0,40)*.35; gz=lambda a,b: float(Z[int(round((b+30)/60*(n-1))),int(round((a+30)/60*(n-1)))]); i=np.arange(n*n).reshape(n,n)
    m=paint('SnowS',(.80,.84,.90),.7); mesh('SnowG',np.stack([X,Y,Z],-1).reshape(-1,3).tolist(),np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4).tolist(),m,True); e,q=bring('CanopySnow'); e.location=(.6,1.6,gz(.6,1.6)+.08); e.scale=(1.05,1.05,1.9); r=random.Random(5)
    for k in range(26): a,b=r.uniform(-22,22),r.uniform(7,28); found('SnowSpruce'+'ABC'[k%3],(a,b,gz(a,b)-.1),r.uniform(0,6),r.uniform(.8,1.2))
    P=Vector((-2.6,-3.4,gz(-2.6,-3.4)+.14)); b,qb=bring('Pack'); b.location=P; b.scale=[1.35]*3; b.rotation_quaternion=Euler((0,-1.2,.7)).to_quaternion(); ln=[]
    for k in range(15): u=-1.9+.27*k; A_=Vector((u,.2-.35*math.sin(1.4*(u+1.9)/1.9*1.1),0)); A_.z=gz(A_.x,A_.y)+.30; ln.append(tube([(A_.lerp(P,v)+Vector((.22*math.sin(5*v+k)*math.sin(math.pi*v),.10*math.sin(9*v+2*k)*math.sin(math.pi*v),0))).to_tuple()[:2]+((gz(*A_.lerp(P,v).to_tuple()[:2])+.05+.25*(1-v)**3),) for v in np.linspace(0,1,16)],.013,5))
    mesh('LinesB',*join(ln),paint('LineB',(.05,.10,.26),.7)); dent=paint('Dent',(.20,.30,.50),1.); st=[]
    for who,(px,py,ang) in enumerate(((-2.1,-3.9,.42),(-1.7,-4.5,.42))):
        for k in range(22):
            d=.62*k; an=ang+.45*math.sin(k/7); cx,cy=px+d*math.cos(ang)*1.05,py+d*math.sin(ang)*.95+.25*math.sin(k/4); s_=.14*(-1)**k; cx-=s_*math.sin(an); cy+=s_*math.cos(an)
            if abs(cx)>28 or cy>28: continue
            v=[(cx+l*math.cos(an)-w_*math.sin(an),cy+l*math.sin(an)+w_*math.cos(an)) for l,w_ in [(.17*math.cos(q_)*1.0,.075*math.sin(q_)*(1.15 if math.cos(q_)>0 else .85)) for q_ in np.linspace(0,6.283,17)[:-1]]]; st.append(([(a_,b_,gz(a_,b_)+.035) for a_,b_ in v],[tuple(range(16))]))
    mesh('Steps',*join(st),dent,False); camera(34)
    def go(t,f): look(Vector((-6.2+.05*t,-9.0,3.6)),Vector((.1,-.2,.5)),0,.1,t,5); return []
    return go
def s267():   # the first house: a lit window among the firs, he brings the last of the wood
    sun=Vector((-.80,.45,.10)); light(sun,1.6,.26); wood(60); under_trees(); cover(LAND_,45.); x,y=LAND_; g=soil(x,y); O=Vector((x+.5,-y+7.5,land(x+.5,y-7.5)+.62)); found('LakeHouse',O,.25,1.); found('LakeHousePanes',O,.25,1.)
    lamp('POINT',O+Vector((.2,-1.2,1.9)),O,120,.18,(1.,.56,.22)); lamp('POINT',O+Vector((.9,-3.5,1.5)),O,40,.2,(1.,.56,.22)); W=Vector((x-2.3,-y-.2,g)); found('WoodPile3',W+Vector((-.75,1.1,0)),.4,1.); m=beside('You',W.x,W.y,1.0,.10,g+.95); m.pose(Stand=1)
    lamp('AREA',W+Vector((-2.5,-3.0,3.)),W+Vector((0,0,1.)),170,2.2,(.60,.74,1.)); L=camera(32,4.)
    def go(t,f): m.bend('head',(0,1,0),.12); m.curl('L',.3,.3); m.curl('R',.3,.3); m.pose(f,Stand=1); look(Vector((x-4.6+.04*t,-y-6.8,g+1.75)),Vector((x-.4,-y+3.2,g+1.55)),0,.1,t,4); L.data.dof.focus_distance=8.; return [m.root]
    return go
def s270():   # the lighthouse from the sea, its beam over the water
    night(1.5); night_sea(-.12,.45); out=[]; a=math.radians(92)
    for k,(d,far,size,turn) in enumerate(((92.,170,2.4,.4),(104.,200,2.8,1.9),(80.,230,2.0,2.6),(112.,230,2.6,.9))): q=math.radians(d); found('SeaCliff'+str(k%3+1),(far*math.cos(q),far*math.sin(q),-2),turn,size)
    T=Vector((185*math.cos(a),185*math.sin(a),22.)); found('Lighthouse',T,0,1.5); top=T+Vector((0,0,24.)); s=bpy.data.lights.new('MoonL','SUN'); s.energy=1.6; s.color=(.55,.70,1.); o=bpy.data.objects.new('MoonL',s); S.collection.objects.link(o); o.rotation_euler=Vector((.45,.75,-.5)).to_track_quat('-Z','Y').to_euler()
    g=mesh('LampOn',*ball((0,0,0),1.2,(1,1,1),16),paint('LampOnM',(1.,.76,.42),.5,glow=60.)); g.location=top; lamp('POINT',top,T,9000,1.,(1.,.78,.5)); B=beam(420.,1.2,22.,.16,150.)[0]; B.location=top; camera(35)
    lit=shore_far((-.42,1,0),1300.,works_lights())
    def go(t,f): d=Vector((.80,-.62,-.085)).normalized(); B.rotation_quaternion=d.to_track_quat('Z','Y'); look(Vector((0,-22,3.2+.02*t)),Vector((14,170,26)),0,.1,t,4); return [B]
    return go
def s268():   # the shore: the boat waits on one hand, the lit works lie on the other, he stands between
    dawn(Vector((.10,.95,.085)),2.2,.34); mesh('Out',*box(-4000,4000,-3,9000,-.6,-.5),evening_water(),False); n=120; gx,gy=np.linspace(-40,40,n),np.linspace(-14,9,n); X,Y=np.meshgrid(gx,gy); r=np.random.default_rng(3); Z=-.42-.085*(Y-1.5)+.05*np.sin(X/2.3+np.sin(Y))+.03*np.sin(X*1.7+Y*2.1); i=np.arange(n*n).reshape(n,n); mesh('ShoreG',np.stack([X,Y,Z],-1).reshape(-1,3).tolist(),np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4).tolist(),surf('ShoreG','asphalt_track',3.,(.62,.52,.42),None,.6),True)
    e=found('MotorBoat',(0,0,0),0,1.); e.location=(-5.6,7.2,-.60); e.rotation_quaternion=Euler((0,0,-2.0)).to_quaternion(); nn=Body('Nigar',e); nn.root.location=(-.75,.3,1.02); nn.pose(Stand=1); rr=Body('Rauf',e); rr.root.location=(-2.02,-.34,.47); rr.pose(Sit=1); ii=Body('Ilkin',e); ii.root.location=(-2.02,.38,.47); ii.pose(Sit=1)
    dark_=paint('WorksD',(.030,.034,.042),1.); pane=paint('WorksP',(1.,.62,.26),.5,glow=7.); red=paint('WorksR',(1.,.12,.05),.5,glow=16.); q=random.Random(6); D=Vector((62,120,0)); prt=[]; pp=[]; rd=[]
    ridge=[(-10+4*k,.0,3.+3.2*math.sin(k/3.1)+1.8*math.sin(k/1.3)+min(k,7)*.6) for k in range(60)]; m_=len(ridge); mesh('Cape',[(D.x-44+a_*1.9,D.y+20,-2) for a_,_,_ in ridge]+[(D.x-44+a_*1.9,D.y+26,c_) for a_,_,c_ in ridge],[(k,k+1,m_+k+1,m_+k) for k in range(m_-1)],paint('CapeD',(.05,.055,.07),1.),True)
    for w_,h_,x_ in ((26,9,0),(16,14,20),(22,7,38),(12,18,-14)):
        prt.append(box(D.x+x_-w_/2,D.x+x_+w_/2,D.y+.05*x_,D.y+14,-1,h_))
        for u in range(int(w_/2.2)):
            for v in range(int(h_/3)):
                if q.random()<.62: a_=D.x+x_-w_/2+1.2+2.2*u; pp.append(box(a_,a_+1.2,D.y+.05*x_-.5,D.y+.05*x_-.2,1.4+3*v,2.7+3*v))
    for x_,h_ in ((-6,34),(6,38),(18,35),(30,32)): prt.append(tube([(D.x+x_,D.y+8,0),(D.x+x_,D.y+8,h_)],[1.8,1.2],20)); rd.append(ball((D.x+x_,D.y+6.6,h_-1),.42,(1,1,1),8))
    mesh('Works',*join(prt),dark_,False); mesh('WorksPanes',*join(pp),pane,False); mesh('WorksLamps',*join(rd),red,False); sm=paint('SmokeW',(.30,.27,.30),1.,alpha=.05)
    for x_,h_ in ((-6,34),(6,38),(18,35)): [mesh('SmW',*ball((D.x+x_+.9*k+q.uniform(-1,1),D.y+8,h_+1.0*k+q.uniform(-.8,.8)),1.2+.22*k,n=12),sm,True) for k in range(22)]
    y_=beside('You',.35,-.6,math.pi/2+.05,.02,.97-.24); y_.pose(Stand=1); lamp('AREA',(-3.,-5.,3.6),(.3,-.6,1.),130,2.4,(1.,.82,.66)); L=camera(30,5.)
    def go(t,f): y_.bend('head',(0,0,1),.42); y_.pose(f,Stand=1); nn.pose(f,Stand=1); rr.pose(f,Sit=1); ii.pose(f,Sit=1); w=nn.hand('R',(-.35,.05,1.75),(.2,0,1.),(-1.,0,0),.15); look(Vector((.15+.02*t,-6.8,1.65)),Vector((.5,12,1.75)),0,.1,t,6); L.data.dof.focus_distance=9.; return [y_.root,nn.root,rr.root,ii.root,e,w]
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
    dawn(Vector((-.60,.80,.07)),3.2,.42); mesh('Out',*box(-4000,4000,-3000,9000,-.6,-.12),evening_water(),False); e=empty('BoatAt'); old=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ROOT/'Art/genesis/found/GX_MotorBoat.glb')); [setattr(o,'parent',o.parent or e) for o in bpy.data.objects if o not in old and o!=e]; wake(e); mats['Foam'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.16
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
for n,x in ((267,1.5),(268,.2),(270,1.5),(266,.0),(261,.6),(262,.6),(263,.0),(264,.2),(265,.7)): SHOTS[n]=globals()[f's{n}']; SECONDS[n]=6; EXPOSE[n]=x
for n in A.shot.split(','): shoot(int(n))
