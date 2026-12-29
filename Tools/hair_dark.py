"""Cavidan's hair as dark as in the films, and the skin under it dark too, so that no forehead shines through between the strands: paints the pictures inside Art/genesis/room/Rauf{Here,Hair,Nape,Wet}.glb.
Run it once after Tools/room_acts.py has written these bodies anew (from the repository's folder): python3 Tools/hair_dark.py"""
import io, json, struct
import cv2, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
class G:
    def __init__(s,f):
        b=open(f,'rb').read(); L=struct.unpack('<I',b[12:16])[0]; s.j=json.loads(b[20:20+L]); s.B=bytearray(b[28+L:]); s.f=f
    def acc(s,i):
        a=s.j['accessors'][i]; v=s.j['bufferViews'][a['bufferView']]; t={5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4',5122:'<i2',5120:'i1'}[a['componentType']]; n={'SCALAR':1,'VEC3':3,'VEC4':4,'VEC2':2,'MAT4':16}[a['type']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride',0); d=np.dtype(t)
        if st and st!=n*d.itemsize: return np.lib.stride_tricks.as_strided(np.frombuffer(s.B,d,-1 if False else (len(s.B)-o)//d.itemsize,o),(a['count'],n),(st,d.itemsize)).copy()
        return np.frombuffer(s.B,t,a['count']*n,o).reshape(-1,n)
    def img(s,k):
        v=s.j['bufferViews'][s.j['images'][k]['bufferView']]; o=v.get('byteOffset',0); return bytes(s.B[o:o+v['byteLength']])
R='Art/genesis/room/'; TEL=(19,13,10); DARK=np.array([20,14,11.])
def save(g,new):   # new: {image index: bytes}
    j=g.j; V=j['bufferViews']; of={j['images'][k]['bufferView']:b for k,b in new.items()}; out=bytearray()
    for i,v in enumerate(V):
        o=v.get('byteOffset',0); b=of.get(i,bytes(g.B[o:o+v['byteLength']])); out+=b'\0'*(-len(out)%4); v['byteOffset']=len(out); v['byteLength']=len(b); out+=b
    out+=b'\0'*(-len(out)%4); j['buffers'][0]['byteLength']=len(out); t=json.dumps(j,separators=(',',':')).encode(); t+=b' '*(-len(t)%4)
    open(g.f,'wb').write(struct.pack('<III',0x46546C67,2,28+len(t)+len(out))+struct.pack('<II',len(t),0x4E4F534A)+t+struct.pack('<II',len(out),0x004E4942)+out)
def jpg(a): b=io.BytesIO(); Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(b,'JPEG',quality=95,subsampling=0); return b.getvalue()
def tex(g,name):
    m=next(m for m in g.j['materials'] if m['name']==name); return g.j['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
def pts(g,name): return np.concatenate([g.acc(p['attributes']['POSITION']) for m in g.j['meshes'] for p in m['primitives'] if g.j['materials'][p['material']]['name']==name])
here,hair=G(R+'RaufHere.glb'),G(R+'RaufHair.glb'); H=np.concatenate([pts(hair,'GX_Rauf_Tel'),pts(here,'GX_Rauf_Tel')]); T=cKDTree(H); new={}
for n in('GX_Rauf_head','GX_RaufBant_head'):
    p=next(p for m in here.j['meshes'] for p in m['primitives'] if here.j['materials'][p['material']]['name']==n); P=here.acc(p['attributes']['POSITION']); U=here.acc(p['attributes']['TEXCOORD_0']); I=here.acc(p['indices']).reshape(-1,3); c=T.query_ball_point(P,.006,return_length=True); print(n,'hairs near',np.percentile(c,[5,25,50,75,95]))
    b_=n=='GX_RaufBant_head'; w=np.clip((c-(4 if b_ else 15))/(40 if b_ else 60),0,1)
    if n=='GX_Rauf_head': w=w*(P[:,2]>-.2)*np.clip((P[:,1]-1.66)/.02,0,1)   # not the beard's shade nor the neck
    k=tex(here,n); a=np.asarray(Image.open(io.BytesIO(here.img(k))).convert('RGB'),float); z=a.shape[0]; W=np.zeros((z,z),np.float32); M=np.zeros((z,z),np.float32); Q=(U%1.00001)*z
    for t in I:
        q=Q[t]; x0,y0=np.floor(q.min(0)).astype(int)-1; x1,y1=np.ceil(q.max(0)).astype(int)+2; x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,z),min(y1,z)
        if x1-x0>600 or y1-y0>600: continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); e=q[1]-q[0],q[2]-q[0]; det=e[0][0]*e[1][1]-e[0][1]*e[1][0]
        if abs(det)<1e-9: continue
        r=X-q[0][0],Y-q[0][1]; u=(r[0]*e[1][1]-r[1]*e[1][0])/det; v=(r[1]*e[0][0]-r[0]*e[0][1])/det; s=(u>-.05)&(v>-.05)&(u+v<1.05); M[y0:y1,x0:x1]=np.maximum(M[y0:y1,x0:x1],s); W[y0:y1,x0:x1]=np.maximum(W[y0:y1,x0:x1],np.where(s,np.clip(w[t[0]]*(1-u-v)+w[t[1]]*u+w[t[2]]*v,0,1),0))
    N_=lambda q:cv2.GaussianBlur(W*M,(0,0),q)/np.maximum(cv2.GaussianBlur(M,(0,0),q),1e-4); W=np.where(M>0,N_(2. if b_ else 4.),N_(9.)*(cv2.dilate(M,np.ones((31,31)))>0))[...,None]; print('  painted',(W>.5).mean().round(4)); b=a*(1-.92*W)+DARK*.92*W; new[k]=jpg(b)
flat=jpg(np.full((64,64,3),TEL,float)); new[tex(here,'GX_Rauf_Tel')]=flat; save(here,new)
for f in('RaufHair','RaufNape','RaufWet'): g=G(R+f+'.glb'); save(g,{tex(g,'GX_Rauf_Tel'):flat})
