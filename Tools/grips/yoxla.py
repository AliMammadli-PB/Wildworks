# yoxla.py: bütün reel-lərdə bədənlər öz hərəkəti ilə; parçanın dartılması (tilin uzanması) və başqa bədənə girmə
import sys,glob,os,numpy as np; sys.path[:0]=[__file__.rsplit('/',1)[0] if '/' in __file__ else '.',(__file__.rsplit('/',1)[0] if '/' in __file__ else '.')+'/..']; from drape import Glb; G=type('G',(Glb,),dict(get=lambda s,i:s[i])); import reel
from scipy.spatial import cKDTree
D=__file__.rsplit('/',1)[0]+'/../../Art/genesis/room/' if '/' in __file__ else '../../Art/genesis/room/'; FI={n:D+n+'.glb' for n in('EliHere','NigarHere','RaufHere','IlkinHere','EliSick')}
SW=np.diag([1,1,1.,1])[[0,2,1,3]]; BO={}
def Q2M(T,Q):
    x,y,z,w=np.moveaxis(Q/np.linalg.norm(Q,axis=-1,keepdims=True),-1,0); M=np.zeros(Q.shape[:-1]+(4,4)); M[...,0,0]=1-2*(y*y+z*z); M[...,0,1]=2*(x*y-z*w); M[...,0,2]=2*(x*z+y*w); M[...,1,0]=2*(x*y+z*w); M[...,1,1]=1-2*(x*x+z*z); M[...,1,2]=2*(y*z-x*w); M[...,2,0]=2*(x*z-y*w); M[...,2,1]=2*(y*z+x*w); M[...,2,2]=1-2*(x*x+y*y); M[...,:3,3]=T/100; M[...,3,3]=1; return M
def load(n):
    if n in BO: return BO[n]
    f=FI[n]; g=G(f); names,up,rest=reel.bones(f); ib=np.linalg.inv(rest); J=[g.j['nodes'][k]['name'] for k in g.j['skins'][0]['joints']]; mp=np.array([names.index(x) for x in J]); V=[];W=[];K=[];S=[];E=[];o=0
    for m in g.j['meshes']:
        for p in m['primitives']:
            a=p['attributes']; v=g.get(a['POSITION']).astype(float); w=g.get(a['WEIGHTS_0']).astype(float); w/=w.sum(1,keepdims=True); i=g.get(p['indices']).reshape(-1,3).astype(int); s=g.j['materials'][p['material']]['name']; V.append(v);W.append(w);K.append(mp[g.get(a['JOINTS_0'])]);S+=[s]*len(v)
            if not any(q in s for q in('Tel','opacity','Qas','Dirnaq','yas','goz','Sirga')): e=np.sort(np.concatenate([i[:,[0,1]],i[:,[1,2]],i[:,[2,0]]]),1); e=np.unique(e,axis=0); E.append(e+o)
            o+=len(v)
    BO[n]=(names,up,ib,np.concatenate(V),np.concatenate(W),np.concatenate(K),np.array(S),np.concatenate(E)); return BO[n]
def pose(n,T,Q):
    names,up,ib,V,W,K,S,E=load(n); L=Q2M(T,Q); G_=[None]*len(names)
    for i in range(len(names)): m=SW@L[i]@SW; G_[i]=m if up[i]<0 else G_[up[i]]@m
    M=np.stack(G_)@ib; R=np.zeros((len(V),3)); Vh=np.c_[V,np.ones(len(V))]
    for k in range(4): R+=W[:,k:k+1]*np.einsum('nij,nj->ni',M[K[:,k]][:,:3],Vh)
    return R,np.stack(G_)
if __name__=='__main__':
    for f in sys.argv[1:]:
        R=reel.read(f)
        for n in R:
            if n not in FI: continue
            names,up,ib,V,W,K,S,E=load(n); L0=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1); big=L0>.0015; out=[]
            for act,(T,Q,_,_) in R[n][2].items():
                worst=(0,)
                for k in range(0,len(T),20 if len(T)>300 else 12):
                    P,_g=pose(n,T[k],Q[k]); l=np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1); d=l-L0; bad=(d>.012)&(l>3*L0)&big; c=int(bad.sum())
                    if c>worst[0]: v=E[bad][:,0]; sl,cn=np.unique(S[v],return_counts=True); bn,cb=np.unique(K[v,0],return_counts=True); worst=(c,round(k/30,1),round(float(d[bad].max()*1000)),dict(zip(sl.tolist(),cn.tolist())),names[bn[cb.argmax()]])
                if worst[0]>12: out.append((act,)+worst)
            print(os.path.basename(f),n,'dartılma:' if out else 'təmiz'); [print('    ',x) for x in out]
