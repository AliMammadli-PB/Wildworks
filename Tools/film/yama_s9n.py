"""s9a.blend -> s9n.blend: enişin yeni sonu (küknar meşəsi).
blender -b --factory-startup --python yama_s9n.py -- s9a.blend s9b.blend s9n.blend
Rəqəmlər yama_s9n.npz-dədir (bu faylın yanında). Küknarın özü s9b.blend-in içindən götürülür (GX_SpruceA, B, C); s9a-da küknar modeli yoxdur."""
import bpy,sys,os,numpy as np
A,B,OUT=[os.path.abspath(p) for p in sys.argv[sys.argv.index('--')+1:][:3]]
R=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'yama_s9n.npz'),allow_pickle=False)
bpy.ops.wm.open_mainfile(filepath=A); D=bpy.data; S=bpy.context.scene; DU=D.objects['DUNYA']
if 'Mese_Yaxin' in D.collections: raise SystemExit('bu fayl artıq yamaqlanıb')
# yol: 759-cu kadrdan sonra dünyanın yeri
a=DU.animation_data.action; FC=a.fcurves if hasattr(a,'fcurves') else a.layers[0].strips[0].channelbags[0].fcurves
for f in FC:
    if f.data_path!='location': continue
    new={int(round(k)):v for k,v in zip(R['kadr_%d'%f.array_index],R['yol_%d'%f.array_index])}; n=0
    for k in f.keyframe_points:
        fr=int(round(k.co[0]))
        if fr in new: d=new[fr]-k.co[1]; k.co[1]+=d; k.handle_left[1]+=d; k.handle_right[1]+=d; n+=1
    if n!=len(new): raise SystemExit('DUNYA açarları uyğun gəlmir: başqa s9a')
    f.update()
# sadə ağaclar və adanın kobud yeri aşağı düşür
for nm in('Firs','Island'):
    me=D.objects[nm].data
    if len(me.vertices)!=int(R[nm+'_n']): raise SystemExit(nm+' uyğun gəlmir: başqa s9a')
    c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); c=c.reshape(-1,3); c[R[nm+'_i'],2]=R[nm+'_z']; me.vertices.foreach_set('co',c.ravel()); me.update()
# küknarlar
AD=['GX_SpruceA','GX_SpruceB','GX_SpruceC']
with D.libraries.load(B) as (src,dst):
    if not set(AD)<=set(src.meshes): raise SystemExit('s9b.blend-də küknar yoxdur')
    dst.meshes=list(AD)
ME=dst.meshes
for mt in {m for me in ME for m in me.materials if 'Needles' in m.name}:
    n_=mt.node_tree; b_=next(q for q in n_.nodes if q.type=='BSDF_PRINCIPLED'); lk=b_.inputs['Base Color'].links[0].from_socket; cd=n_.nodes.new('ShaderNodeCameraData'); mr=n_.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value,mr.inputs[2].default_value=35,130; n_.links.new(cd.outputs['View Distance'],mr.inputs[0]); mm=n_.nodes.new('ShaderNodeMix'); mm.data_type='RGBA'; mm.blend_type='MULTIPLY'; mm.clamp_result=False; mm.inputs[7].default_value=(1.45,1.42,2.1,1); n_.links.new(mr.outputs[0],mm.inputs[0]); n_.links.new(lk,mm.inputs[6]); n_.links.new(mm.outputs[2],b_.inputs['Base Color'])
G=D.collections.new('Mese_Yaxin'); S.collection.children.link(G)
for i,t in enumerate(R['agac']): o=D.objects.new('Kuknar_%03d'%i,ME[int(t[7])]); G.objects.link(o); o.parent=DU; o.location=t[:3]; o.rotation_euler=t[3:6]; o.scale=(t[6],)*3
# meşənin yeri
n=int(round(len(R['yer'])**.5)); q=np.arange(n*n).reshape(n,n); fa=np.stack([q[:-1,:-1],q[:-1,1:],q[1:,1:],q[1:,:-1]],-1).reshape(-1,4); me=D.meshes.new('Mese_Yer'); me.from_pydata(R['yer'].astype(float).tolist(),[],fa.tolist()); at=me.attributes.new('qalin','FLOAT','POINT'); at.data.foreach_set('value',R['qalin']); [setattr(p,'use_smooth',True) for p in me.polygons]
m=D.materials.new('MeseYeri'); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; Lk=nt.links.new; bs=N['Principled BSDF']; out=N['Material Output']; tc=N.new('ShaderNodeTexCoord')
def noi(sc,det=8.,ro=.65): x=N.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=sc; x.inputs['Detail'].default_value=det; x.inputs['Roughness'].default_value=ro; Lk(tc.outputs['Object'],x.inputs['Vector']); return x.outputs[0]
def rmp(v,stops): x=N.new('ShaderNodeValToRGB'); cr=x.color_ramp; cr.elements[0].position,cr.elements[1].position=stops[0][0],stops[-1][0]; cr.elements[0].color=(*stops[0][1],1); cr.elements[1].color=(*stops[-1][1],1); [setattr(cr.elements.new(p),'color',(*c_,1)) for p,c_ in stops[1:-1]]; Lk(v,x.inputs[0]); return x.outputs[0]
def mx(f,a,b): x=N.new('ShaderNodeMix'); x.data_type='RGBA'; Lk(f,x.inputs[0]); Lk(a,x.inputs[6]); Lk(b,x.inputs[7]); return x.outputs[2]
lit=rmp(noi(7.,9.),[(.3,(.030,.020,.012)),(.5,(.085,.055,.032)),(.7,(.17,.12,.075))]); moss=rmp(noi(3.5,9.,.7),[(.3,(.020,.032,.010)),(.55,(.050,.075,.022)),(.75,(.10,.125,.045))]); col=mx(rmp(noi(.35,7.),[(.44,(0,0,0)),(.56,(1,1,1))]),lit,moss); Lk(col,bs.inputs['Base Color']); bs.inputs['Roughness'].default_value=.95
bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.8; bu.inputs['Distance'].default_value=.10; Lk(noi(5.,10.,.72),bu.inputs['Height']); Lk(bu.outputs[0],bs.inputs['Normal'])
av=N.new('ShaderNodeAttribute'); av.attribute_name='qalin'; tr=N.new('ShaderNodeBsdfTransparent'); ms=N.new('ShaderNodeMixShader'); Lk(av.outputs['Fac'],ms.inputs[0]); Lk(tr.outputs[0],ms.inputs[1]); Lk(bs.outputs[0],ms.inputs[2]); Lk(ms.outputs[0],out.inputs['Surface'])
me.materials.append(m); o=D.objects.new('Mese_Yer',me); G.objects.link(o); o.parent=DU
S.frame_set(590); out_=[i.filepath for i in D.images if i.source=='FILE' and not i.packed_file and i.users]
if out_: bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('YAMA HAZIR',len(R['agac']),'küknar, bayırda qalan',len(out_),os.path.getsize(OUT)//2**20,'MB')
