# basbarmaq.py giriş çıxış əşyalar.glb "Bədən:Hərəkət:l|r:əşya" ... : tutuş boyu dəyişməyən kliplərdə baş barmağı əşyanın kənarına çıxarır (01 və 02 oynağı, bir sabit dönüş)
import sys,itertools,numpy as np; sys.path[:0]=[__file__.rsplit('/',1)[0] if '/' in __file__ else '.',(__file__.rsplit('/',1)[0] if '/' in __file__ else '.')+'/..']; import reel,yoxla,tutma; from barmaq_ac import Obj,SW
from scipy.spatial.transform import Rotation as Ro
R=reel.read(sys.argv[1]); R={n:(a,r,dict(x)) for n,(a,r,x) in R.items()}; pn,pu,pr,O=tutma.props(sys.argv[3])
for sp in sys.argv[4:]:
    b,act,sd,o=sp.split(':'); names,up,ib,V,W,K,S,E=yoxla.load(b); T,Q,_,_=R[b][2][act]; rn=list(R['Things'][0]); tT,tQ,tS,_=R['Things'][2][act]; n=min(len(T),len(tT)); fr=np.arange(0,n,12); PW=tutma.world(rn,[rn.index(pn[pu[pn.index(x)]]) if x in pn and pu[pn.index(x)]>=0 else -1 for x in rn],tT[fr],tQ[fr],tS[fr])[rn.index(o)]; I=np.linalg.inv(PW@np.linalg.inv(pr[pn.index(o)])); B=Obj(o,O[o]); BW=tutma.world(names,up,T[fr],Q[fr],np.ones((len(fr),len(names))))
    ch=[names.index(f'thumb_0{k}_{sd}') for k in(1,2,3)]; dm=K[np.arange(len(V)),W.argmax(1)]; vi=np.flatnonzero(np.isin(dm,ch)); vi=vi[np.random.default_rng(0).permutation(len(vi))[:220]]; Vh=np.c_[V[vi],np.ones(len(vi))]
    def ev(r1,r2,fs=slice(None)):
        M={i:BW[i][fs] for i in np.unique(K[vi])}; ql=lambda i,r:(Ro.from_quat(Q[fr,i][fs])*r).as_quat()
        for i,r in zip(ch,(r1,r2,Ro.identity())): par=M[up[i]] if up[i] in ch else BW[up[i]][fs]; M[i]=par@SW@yoxla.Q2M(T[fr,i][fs],ql(i,r))@SW
        X=0
        for i in M: w=(W[vi]*(K[vi]==i)).sum(1); X=X+w[None,:,None]*np.einsum('fij,nj->fni',(M[i]@ib[i])[:,:3],Vh)
        d=B.dep(np.einsum('fij,fnj->fni',I[fs][:,:3,:3],X)+I[fs][:,None,:3,3]); return d.max(1).max(),d.max(1).min()
    A=np.arange(-45,46,15); res=[]
    for a in itertools.product(A,A,A,(-30,0,30)):
        r1=Ro.from_euler('xyz',a[:3],degrees=True); r2=Ro.from_euler('z',a[3],degrees=True); d=ev(r1,r2,slice(0,1))[0]; res.append((max(d-.001,0)*4000+max(-d-.002,0)*1500+r1.magnitude()*57.3*.25+abs(a[3])*.15,a,d))
    res.sort(key=lambda z:z[0]); best=None
    from scipy.optimize import minimize
    def cost(p): r1=Ro.from_rotvec(p[:3]); r2=Ro.from_rotvec(p[3:]); d=ev(r1,r2,slice(None,None,4))[0]; return max(d-.0005,0)*4000+max(-d-.001,0)*1500+(np.linalg.norm(p[:3])*.25+np.linalg.norm(p[3:])*.25)*57.3
    for z in res[:4]:
        a=z[1]; p=np.r_[Ro.from_euler('xyz',a[:3],degrees=True).as_rotvec(),0,0,np.radians(a[3])]; m=minimize(cost,p,method='Nelder-Mead',options=dict(maxiter=160,xatol=.004,fatol=.05)); best=m if best is None or m.fun<best.fun else best
    r1,r2=Ro.from_rotvec(best.x[:3]),Ro.from_rotvec(best.x[3:]); print(sp,'baş barmaq əvvəl %.1f mm, sonra %.1f mm'%(ev(Ro.identity(),Ro.identity())[0]*1000,ev(r1,r2)[0]*1000),'dönüş dərəcə',round(np.degrees(r1.magnitude())),round(np.degrees(r2.magnitude())))
    for q in R:
        if q[:3]==b[:3] and act in R[q][2] and list(R[q][0])==list(names):
            t_,q_,s_,c_=R[q][2][act]; q_=q_.copy()
            for i,r in zip(ch,(r1,r2)): z=(Ro.from_quat(q_[:,i])*r).as_quat(); z*=np.sign((z*q_[:,i]).sum(1,keepdims=True)); q_[:,i]=z
            R[q][2][act]=(t_,q_,s_,c_)
print(reel.write(sys.argv[2],{n:(a,(np.array(r)[:,:3],np.array(r)[:,3:]),x) for n,(a,r,x) in R.items()}))
