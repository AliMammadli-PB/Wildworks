import sys; sys.path[:0]=['/root/w/n1','/root/w/e1']; import numpy as np,reel,yoxla,tutma; from barmaq_ac import Obj
R=reel.read(sys.argv[1]); act='Give'; qn,qu,qr,qo=tutma.props('/dev/shm/w/p_otaq.glb'); rn=list(R['Things'][0]); par=[rn.index(qn[qu[qn.index(x)]]) if x in qn and qu[qn.index(x)]>=0 else -1 for x in rn]; gl=tutma.world(rn,par,*R['Things'][2][act][:3])[rn.index('glass')]@np.linalg.inv(qr[qn.index('glass')]); y0,cc,rr=Obj('glass',qo['glass']).p; hh=np.arange(len(rr))*.003+.0015
def depth(b,sd='r'):
    names,up,ib,V,W,K,S,E=yoxla.load(b); T,Q=R[b][2][act][:2]; BW=tutma.world(names,up,T,Q,np.ones((len(T),len(names)))); dm=K[np.arange(len(V)),W.argmax(1)]; out={}; I=np.linalg.inv(gl)
    for f in('thumb','index','middle','ring','pinky','hand'):
        vi=np.flatnonzero(np.isin(dm,[i for i,n in enumerate(names) if n.startswith(f) and n.endswith('_'+sd)]))[::3]; X=0; Vh=np.c_[V[vi],np.ones(len(vi))]
        for i in np.unique(K[vi]): w=(W[vi]*(K[vi]==i)).sum(1); X=X+w[None,:,None]*np.einsum('fij,nj->fni',(BW[i]@ib[i])[:,:3],Vh)
        Y=np.einsum('fij,fnj->fni',I[:,:3,:3],X)+I[:,None,:3,3]; h=Y[...,1]-y0; r=np.hypot(Y[...,0]-cc[0],Y[...,2]-cc[1]); d=np.where((h>0)&(h<hh[-1]),np.interp(h,hh,rr)-r,-.2); out[f]=d.max(1)*1000
    return out,BW,names
if __name__=='__main__':
    e,_,_=depth('EliHere'); g,_,_=depth('NigarHere'); mv=np.r_[0,np.linalg.norm(np.diff(gl[:,:3,3],axis=0),axis=1)*1000]
    for k in [*range(478,530,2),540,570,600,640]: print(round(k/30,2),'Əli',{f:round(v[k]) for f,v in e.items()},'| Nigar',{f:round(v[k]) for f,v in g.items()},'stəkan mm/kadr',round(mv[k],1))
