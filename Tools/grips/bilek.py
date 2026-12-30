# bilek.py reel əşyalar.glb "Bədən:Hərəkət:l|r:əşya" ... : ovuc (bilək sümüyü) əşyadan çıxmaq üçün nə qədər və hansı tərəfə getməlidir (UE sm, reel-in kök oxları)
import sys,numpy as np; sys.path[:0]=[__file__.rsplit('/',1)[0] if '/' in __file__ else '.',(__file__.rsplit('/',1)[0] if '/' in __file__ else '.')+'/..']; import reel,yoxla,tutma; from barmaq_ac import Obj
R=reel.read(sys.argv[1]); pn,pu,pr,O=tutma.props(sys.argv[2])
for sp in sys.argv[3:]:
    b,act,sd,obs=sp.split(':'); names,up,ib,V,W,K,S,E=yoxla.load(b); T,Q,_,_=R[b][2][act]; rn=list(R['Things'][0]); tT,tQ,tS,_=R['Things'][2][act]; n=min(len(T),len(tT)); PW=tutma.world(rn,[rn.index(pn[pu[pn.index(x)]]) if x in pn and pu[pn.index(x)]>=0 else -1 for x in rn],tT[:n],tQ[:n],tS[:n]); BW=tutma.world(names,up,T[:n],Q[:n],np.ones((n,len(names)))); h=names.index('hand_'+sd); d=K[np.arange(len(V)),W.argmax(1)]; vi=np.flatnonzero(d==h)[::3]; x=np.einsum('fij,nj->fni',(BW[h]@ib[h])[:,:3],np.c_[V[vi],np.ones(len(vi))]); best=np.zeros(n); dr=np.zeros((n,3))
    for o in O:
        if not any(o.startswith(q) for q in obs.split(',')) or o not in rn: continue
        m=PW[rn.index(o)]@np.linalg.inv(pr[pn.index(o)]); B=Obj(o,O[o])
        for f in range(n):
            if abs(np.linalg.det(m[f][:3,:3]))<.1: continue
            I=np.linalg.inv(m[f]); y=x[f]@I[:3,:3].T+I[:3,3]; z=B.dep(y); j=z.argmax()
            if z[j]>best[f]:
                best[f]=z[j]
                if B.kind=='g': c=B.p[1]; e=np.array([y[j,0]-c[0],0,y[j,2]-c[1]])
                elif B.kind=='h': e=np.array([0,1.,0])
                else: e=B.N[B.t.query(y[j])[1]]
                e=m[f][:3,:3]@e; dr[f]=e/np.linalg.norm(e)
    ue=dr[:,[0,2,1]]   # yoxla-dakı çevirmənin tərsi
    k=np.flatnonzero(best>.003); print(sp,'ovuc girmir' if not len(k) else ''); s=0
    for i in range(1,len(k)+1):
        if i==len(k) or k[i]-k[i-1]>6:
            q=k[s:i]; w=q[best[q].argmax()]; mm=best[w]*100; print(f'   {q[0]/30:.2f}-{q[-1]/30:.2f} s: ən çox {mm:.1f} sm ({w/30:.2f} s), itələmə X{ue[w,0]*mm:+.1f} Y{ue[w,1]*mm:+.1f} Z{ue[w,2]*mm:+.1f}'); s=i
