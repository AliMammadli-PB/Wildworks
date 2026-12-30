# barmaq_ac.py giriş.reel çıxış.reel əşyalar.glb "Bədən:Hərəkət:l|r:əşya[,əşya]" ... 
# Əşyanın içinə girən barmaqları açır: yalnız barmaq sümüklərinin dönüşü dəyişir (durduğu açıq hala tərəf), zamanda yumşaq; bilək və yerlər dəyişmir.
import sys,re,numpy as np; sys.path[:0]=[__file__.rsplit('/',1)[0] if '/' in __file__ else '.',(__file__.rsplit('/',1)[0] if '/' in __file__ else '.')+'/..']; import reel,yoxla,tutma
from scipy.spatial import cKDTree; from scipy.ndimage import maximum_filter1d as mx,gaussian_filter1d as gs
FI=('thumb','index','middle','ring','pinky'); TT=np.arange(0,1.61,.1); TOL=.0015; SW=yoxla.SW
def slerp(a,b,t):
    a=a/np.linalg.norm(a,axis=-1,keepdims=True); b=b/np.linalg.norm(b,axis=-1,keepdims=True); d=(a*b).sum(-1,keepdims=True); b=np.where(d<0,-b,b); d=np.clip(np.abs(d),0,1); w=np.arccos(d); s=np.sin(w); t=np.asarray(t); lin=a+(b-a)*t; q=np.where(s<1e-4,lin,(np.sin((1-t)*w)*a+np.sin(t*w)*b)/np.where(s<1e-4,1,s)); return q/np.linalg.norm(q,axis=-1,keepdims=True)
class Obj:   # dərinlik funksiyası, əşyanın durduğu yerdəki ölçüsü ilə
    def __init__(s,n,tr):
        P,N=tutma.sampled(tr,80000); s.n=n; s.kind='s'; s.t=cKDTree(P); s.N=N
        if re.match('glass|stekan|cay_stekani',n):
            y0=P[:,1].min(); u=P[:,1]>y0+.03; c=(P[u].min(0)+P[u].max(0))[[0,2]]/2; r=np.hypot(P[:,0]-c[0],P[:,2]-c[1]); h=((P[:,1]-y0)/.003).astype(int); rr=np.array([r[h==q].max() if (h==q).any() else 0 for q in range(h.max()+1)]); rr[rr>.048]=0; s.kind='g'; s.p=(y0,c,rr)
        if n.startswith('jurnal'):
            s.kind='h'; s.o=P[:,[0,2]].min(0); ij=((P[:,[0,2]]-s.o)/.004).astype(int); s.H=np.full(ij.max(0)+1,-9.); np.maximum.at(s.H,(ij[:,0],ij[:,1]),P[:,1])
    def dep(s,x):
        if s.kind=='g': y0,c,rr=s.p; h=((x[...,1]-y0)/.003).astype(int); ok=(h>=0)&(h<len(rr)); return np.where(ok,rr[np.clip(h,0,len(rr)-1)]-np.hypot(x[...,0]-c[0],x[...,2]-c[1]),-1)
        if s.kind=='h': ij=np.floor((x[...,[0,2]]-s.o)/.004).astype(int); ok=((ij>=0)&(ij<s.H.shape)).all(-1); i=np.clip(ij,0,np.array(s.H.shape)-1); d=s.H[i[...,0],i[...,1]]-x[...,1]; return np.where(ok&(d<.07),d,-1)
        D,j=s.t.query(x,distance_upper_bound=.06); ok=D<.06; j=np.where(ok,j,0); v=-((x-s.t.data[j])*s.N[j]).sum(-1); return np.where(ok&(np.abs(v)>.6*D),v,-1)
def job(R,pf,spec):
    b,act,sd,obs=spec.split(':'); names,up,ib,V,W,K,S,E=yoxla.load(b); T,Q,Sc,c=R[b][2][act]; Q=Q.copy(); rest=np.array(R[b][1]); n=len(T)
    pn,pu,pr,O=pf; rn=list(R['Things'][0]); tT,tQ,tS,_=R['Things'][2][act]; PW=tutma.world(rn,[rn.index(pn[pu[pn.index(x)]]) if x in pn and pu[pn.index(x)]>=0 else -1 for x in rn],tT[:n],tQ[:n],tS[:n]); n=min(n,len(tT))
    ob=[]; 
    for o in O:
        if any(o.startswith(q) for q in obs.split(',')) and o in rn: m=PW[rn.index(o)]; vis=np.linalg.det(m[:,:3,:3])>.1; I=np.zeros_like(m); I[vis]=np.linalg.inv(m[vis]@np.linalg.inv(pr[pn.index(o)])); ob.append((Obj(o,O[o]),vis,I))
    BW=tutma.world(names,up,T[:n],Q[:n],np.ones((n,len(names)))); dm=K[np.arange(len(V)),W.argmax(1)]; rep=[]
    for f in FI:
        ch=[names.index(f'{f}_0{k}_{sd}') for k in(1,2,3)]; vi=np.flatnonzero(np.isin(dm,ch)); vi=vi[np.random.default_rng(0).permutation(len(vi))[:260]]; Vh=np.c_[V[vi],np.ones(len(vi))]; DP=np.zeros((len(TT),n))
        for ti,t in enumerate(TT):
            M=dict((i,BW[i]) for i in np.unique(K[vi]))
            for i in ch: par=M[up[i]] if up[i] in M and up[i] in ch else BW[up[i]]; M[i]=par@SW@yoxla.Q2M(T[:n,i],slerp(Q[:n,i],np.broadcast_to(rest[i,3:],(n,4)),t))@SW
            X=np.zeros((n,len(vi),3))
            for i in M:
                w=(W[vi]*(K[vi]==i)).sum(1); u=w>0
                if u.any(): X[:,u]+=w[u][None,:,None]*np.einsum('fij,nj->fni',(M[i]@ib[i])[:,:3],Vh[u])
            for o,vis,I in ob:
                if vis.any(): x=np.einsum('fij,fnj->fni',I[vis][:,:3,:3],X[vis])+I[vis][:,None,:3,3]; DP[ti,vis]=np.maximum(DP[ti,vis],o.dep(x).max(1))
        good=DP<=TOL; t=np.where(good.any(0),TT[good.argmax(0)],TT[(DP+.0005*TT[:,None]).argmin(0)]); t0=t.copy()
        loop='Loop' in act; md='wrap' if loop else 'nearest'; t=gs(mx(t,9,mode=md),2.5,mode=md); after=np.array([np.interp(t[k],TT,DP[:,k]) for k in range(n)])
        if t.max()>.02:
            Qr=np.broadcast_to(rest[ch][:,3:],(n,3,4)); Q[:n,ch]=slerp(Q[:n,ch],Qr,t[:,None,None]); rep.append(f'{f} {DP[0].max()*1000:.0f}->{after.max()*1000:.0f}mm (açılma {t.max():.1f}, kadr başına {np.abs(np.diff(t)).max():.2f})')
    for q in R:   # eyni skeletin başqa cisimləri (üz, kölgə) eyni barmaqları alır
        if q[:3]==b[:3] and act in R[q][2] and list(R[q][0])==list(names) and len(R[q][2][act][1])==len(Q):
            fk=[i for i,x in enumerate(names) if x[-2:]=='_'+sd and x.split('_')[0] in FI]; t_,q_,s_,c_=R[q][2][act]; q_=q_.copy(); q_[:,fk]=Q[:,fk].astype(q_.dtype); R[q][2][act]=(t_,q_,s_,c_)
    print(spec,'|','; '.join(rep) or 'dəyişmədi',flush=True)
if __name__=='__main__':
    R=reel.read(sys.argv[1]); R={n:(a,r,dict(x)) for n,(a,r,x) in R.items()}; pf=tutma.props(sys.argv[3])
    for sp in sys.argv[4:]: job(R,pf,sp)
    print(reel.write(sys.argv[2],{n:(a,(np.array(r)[:,:3],np.array(r)[:,3:]),x) for n,(a,r,x) in R.items()}))
