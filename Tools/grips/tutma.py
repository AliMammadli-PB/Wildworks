# tutma.py <reel...>: barmaq/ovuc təpələri əldə tutulan əşyanın içinə nə qədər girir; əşya hərəkət edəndə əldən nə qədər aralıdır
import sys,os,re,numpy as np; sys.path[:0]=[__file__.rsplit('/',1)[0] if '/' in __file__ else '.',(__file__.rsplit('/',1)[0] if '/' in __file__ else '.')+'/..']; import reel,yoxla; from drape import Glb; G=type('G',(Glb,),dict(get=lambda s,i:s[i])); from scipy.spatial import ConvexHull,cKDTree
QAB=re.compile(r'^(glass|stekan|cay_stekani|qelem|pencil|button|lever|spoon|key_|bolt)'); BERK=re.compile(r'^(kettle|caynik|radio|papaq|jurnal|door|basin|gx_field|qapi_qolu)'); FN=re.compile(r'^(thumb|index|middle|ring|pinky|hand)_')
def props(f):
    g=G(f); names,up,rest=reel.bones(f); J=[g.j['nodes'][k]['name'] for k in g.j['skins'][0]['joints']]; mp=np.array([names.index(x) for x in J]); O={}
    for p in g.j['meshes'][0]['primitives']:
        a=p['attributes']; v=g.get(a['POSITION']).astype(float); w=g.get(a['WEIGHTS_0']); k=mp[g.get(a['JOINTS_0'])[np.arange(len(v)),w.argmax(1)]]; t=g.get(p['indices']).reshape(-1,3).astype(int)
        for b in np.unique(k):
            n=names[b]
            if QAB.match(n) or BERK.match(n): O.setdefault(n,[]).append(v[t[k[t[:,0]]==b]])
    return names,up,rest,{n:np.concatenate(x) for n,x in O.items() if sum(map(len,x))}
def world(names,up,T,Q,S):
    L=yoxla.Q2M(T,Q); L[...,:3,:3]*=np.asarray(S)[...,None,None]; W=[None]*len(names)
    for i in range(len(names)): m=yoxla.SW@L[:,i]@yoxla.SW; W[i]=m if up[i]<0 else W[up[i]]@m
    return W
def sampled(tr,n=60000):
    a=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]); s=np.linalg.norm(a,axis=1); ok=s>1e-12; tr,a,s=tr[ok],a[ok],s[ok]; r=np.random.default_rng(1); i=r.choice(len(tr),n,p=s/s.sum()); u,v=r.random((2,n)); q=u+v>1; u[q],v[q]=1-u[q],1-v[q]; return tr[i,0]+u[:,None]*(tr[i,1]-tr[i,0])+v[:,None]*(tr[i,2]-tr[i,0]),a[i]/s[i][:,None]
if __name__=='__main__':
 for f in sys.argv[1:]:
     st=os.path.basename(f)[:-5].split('.')[0]; pf=str(__import__('pathlib').Path(__file__).resolve().parents[2]/'Art/genesis'/('room/RoomProps.glb' if st=='otaq' else f'stages/{st}/Props.glb')); R=reel.read(f)
     if not os.path.exists(pf) or 'Things' not in R: continue
     pn,pu,pr,O=props(pf); rn=list(R['Things'][0]); H={}; PF={}
     for n,tr in O.items():
         P,N=sampled(tr)
         if re.match('glass|stekan|cay_stekani',n):
             y0=P[:,1].min(); up_=P[:,1]>y0+.03; c=(P[up_].min(0)+P[up_].max(0))[[0,2]]/2; r=np.hypot(P[:,0]-c[0],P[:,2]-c[1]); h=((P[:,1]-y0)/.003).astype(int); rr=np.array([r[h==q].max() if (h==q).any() else 0 for q in range(h.max()+1)]); rr[rr>.048]=0; PF[n]=(y0,c,rr); print(st,n,'hündürlük mm',round((P[:,1].max()-y0)*1000),'radius',(rr[::4]*1000).round().astype(int).tolist())
         H[n]=(ConvexHull(P[:8000]).equations if QAB.match(n) else None,cKDTree(P),N,np.linalg.inv(pr[pn.index(n)]))
     if pn!=rn: print(st,'sümük siyahısı fərqli',set(pn)^set(rn))
     for b in R:
         if b not in yoxla.FI: continue
         names,up,ib,V,W,K,S,E=yoxla.load(b); fk=np.array([bool(FN.match(x)) for x in names]); d=K[np.arange(len(V)),W.argmax(1)]; use=np.flatnonzero(fk[d]); use=use[::max(1,len(use)//5000)]; Vh=np.c_[V[use],np.ones(len(use))]; w=W[use]; k_=K[use]; side=np.array([names[x][-1] for x in d[use]])
         for act,(T,Q,Sc,_) in R[b][2].items():
             if act not in R['Things'][2]: continue
             tT,tQ,tS,_=R['Things'][2][act]; n=min(len(T),len(tT)); fr=np.arange(0,n,4); PW=world(rn,[rn.index(pn[pu[pn.index(x)]]) if x in pn and pu[pn.index(x)]>=0 else -1 for x in rn],tT[fr],tQ[fr],tS[fr]); BW=world(names,up,T[fr],Q[fr],np.ones((len(fr),len(names)))); M=np.stack(BW,1)@ib
             X=np.zeros((len(fr),len(use),3))
             for q in range(4): X+=w[None,:,q:q+1]*np.einsum('fnij,nj->fni',M[:,k_[:,q],:3],Vh,optimize=True)
             for o,(eq,tree,N,ibp) in H.items():
                 if o not in rn: continue
                 po=PW[rn.index(o)]; ok=np.abs(np.linalg.det(po[:,:3,:3]))>.1; mv=np.r_[0,np.linalg.norm(np.diff(po[:,:3,3],axis=0),axis=1)]*30/4
                 for sd in'lr':
                     q=side==sd; dep=np.zeros(len(fr)); gap=np.full(len(fr),9.); cnt=np.zeros(len(fr),int)
                     for i in np.flatnonzero(ok):
                         I=np.linalg.inv(po[i]@ibp); x=X[i][q]@I[:3,:3].T+I[:3,3]; D,j=tree.query(x,distance_upper_bound=.08); hit=D<.08
                         if not hit.any(): continue
                         gap[i]=D.min()
                         if o in PF: y0,c,rr=PF[o]; xx=x[hit]; hh=((xx[:,1]-y0)/.003).astype(int); g_=(hh>=0)&(hh<len(rr)); ins=np.where(g_,rr[np.clip(hh,0,len(rr)-1)]-np.hypot(xx[:,0]-c[0],xx[:,2]-c[1]),-1)
                         elif eq is not None: ins=-(x[hit]@eq[:,:3].T+eq[:,3]).max(1)
                         else: ins=-np.einsum('ij,ij->i',x[hit]-tree.data[j[hit]],N[j[hit]]); ins=np.where(np.abs(ins)>.6*D[hit],ins,0)
                         dep[i]=max(0,ins.max()); wb=names[d[use][q][np.flatnonzero(hit)[ins.argmax()]]] if dep[i]>=dep.max() else wb; cnt[i]=(ins>.004).sum()
                         if dep[i]>0: gap[i]=0
                     if dep.max()>.005: z=np.flatnonzero(dep>.005); print(f'{st} {b} {act} əl_{sd} {o}: GİRİR ən çox {dep.max()*1000:.0f} mm, {fr[dep.argmax()]/30:.1f} s; aralıq {fr[z[0]]/30:.1f}-{fr[z[-1]]/30:.1f} s, {len(z)}/{len(fr)} kadr, təpə {cnt.max()}, {wb}')
                     fl=(gap>.008)&(gap<.05)&(mv>.08)
                     if fl.sum()>2: z=np.flatnonzero(fl); print(f'{st} {b} {act} əl_{sd} {o}: ARALI {gap[fl].max()*1000:.0f} mm; {fr[z[0]]/30:.1f}-{fr[z[-1]]/30:.1f} s, {len(z)} kadr')
