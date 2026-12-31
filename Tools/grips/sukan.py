# sukan.py: Nigar's left hand round the handle of the boat's motor -> sukan.json, which Tools/boat_acts.py takes. The hand is laid on the bar, each joint closes until the skin touches,
# the thumb is sought on the other side. For another bar: A, B its ends, C the thinner end behind (metres, Y up), RG, RT the radii; solve(az, pit, tilt, back): where the fingers point (degrees from X, down), the lean of the palm, how far behind the knuckles.
import sys,itertools,json; from pathlib import Path; HERE=Path(__file__).resolve().parent; sys.path[:0]=[str(HERE),str(HERE.parent)]
import numpy as np,reel,yoxla; from drape import stands; from scipy.spatial.transform import Rotation as Ro; from scipy.optimize import minimize
A,B,C=(np.array(v) for v in((-1.73,.610,-.050),(-1.61,.616,-.056),(-1.95,.595,-.036))); RG,RT=.0245,.0175
def sd(x):
    def cap(a,b,r):
        d=b-a; L=np.linalg.norm(d); d=d/L; t=(x-a)@d; q=np.linalg.norm(x-a-t[...,None]*d,axis=-1); k=q-r; e=np.maximum(-t,t-L); return np.where(e<=0,np.maximum(k,e),np.where(k<=0,e,np.hypot(np.maximum(k,0),e)))
    return np.minimum(cap(A,B,RG),cap(C,A,RT))
names,up,ib,V,W,K,S,E=yoxla.load('NigarHere'); ix=names.index
R=reel.read(HERE.parents[1]/'Content/Genesis/Stages/boat.reel'); c=R['NigarHere'][2]['Sail_Loop']; G0=stands(up,*(np.asarray(x)[:1] for x in c[:3]))[0]
FI=('index','middle','ring','pinky'); hand=ix('hand_l'); kids=[i for i in range(len(names)) if any(names[i].startswith(q) and names[i].endswith('_l') for q in FI+('thumb',))]
dm=K[np.arange(len(V)),W.argmax(1)]; hv=np.flatnonzero(np.isin(dm,[hand]+kids)&~np.array(['opacity' in s for s in S])); Vh=np.c_[V[hv],np.ones(len(hv))]; Wv,Kv,dv=W[hv],K[hv],dm[hv]
# rest: the hand open, from the body's own rest pose (local matrices to the parent)
rest=np.linalg.inv(ib); loc0={i:np.linalg.inv(rest[up[i]])@rest[i] for i in kids}
def pts(M): return sum((Wv[:,k,None]*np.einsum('nij,nj->ni',np.stack([M.get(b,G0[b])@ib[b] for b in Kv[:,k]])[:,:3],Vh)) for k in range(Wv.shape[1]))
def fast(M):
    out=np.zeros((len(hv),3))
    for b in np.unique(Kv): m=(M[b] if b in M else G0[b])@ib[b]; w=(Wv*(Kv==b)).sum(1); out+=w[:,None]*(Vh@m[:3].T)
    return out
u=lambda v:v/np.linalg.norm(v)
def build(pos,Rh,rot):
    M={hand:np.eye(4)}; M[hand][:3,:3]=Rh; M[hand][:3,3]=pos
    low=G0[ix('lowerarm_l')]
    for i in kids: M[i]=M[up[i]]@loc0[i] if i not in rot else M[up[i]]@loc0[i]@np.block([[rot[i],np.zeros((3,1))],[np.zeros((1,3)),1]])
    return M
P=lambda M,n:M[ix(n+'_l')][:3,3]
# axes of the hand itself, in its own frame at rest
M0=build(rest[hand][:3,3],rest[hand][:3,:3],{}); f=u(P(M0,'middle_01')-P(M0,'hand')); lat=P(M0,'index_01')-P(M0,'pinky_01'); lat=u(lat-f*(lat@f)); pn=np.cross(f,lat); 
th=P(M0,'thumb_03')-P(M0,'hand'); X=fast(M0); 
# palm side: the side to which the finger tips bend / where the thumb lies
pn=pn if (th@pn)>0 else -pn; F0=np.stack([f,lat,pn],1); print('thumb on palm side',th@pn, 'lat',th@lat)
def orient(way,palm): w=u(np.array(way)); n=np.array(palm,float); n=u(n-w*(n@w)); l=np.cross(n,w) if np.linalg.det(np.stack([f,lat,pn],1))>0 else np.cross(w,n); return np.stack([w,l,n],1)@F0.T@rest[hand][:3,:3]
gl=lambda v:np.array([v[0],v[2],-v[1]],float)
def solve(az,pit,tilt,back,off=0.):
    way=(np.cos(np.radians(az))*np.cos(np.radians(pit)),np.sin(np.radians(az))*np.cos(np.radians(pit)),-np.sin(np.radians(pit))); palm=(-.0+np.sin(np.radians(tilt))*.0,np.sin(np.radians(tilt)),-np.cos(np.radians(tilt)))
    Rh=orient(gl(way),gl(palm)); w=u(gl(way)); n=u(gl(palm)-w*(gl(palm)@w))
    M=build(np.zeros(3),Rh,{}); knu=(P(M,'index_01')+P(M,'pinky_01'))/2; mid=A+(B-A)*(.5+off)  # the middle of the grip under a point 'back' behind the knuckles
    pos=mid-(knu-w*back)-n*.03; pal=dv==hand
    for it in range(40):
        X=fast(build(pos,Rh,{})); m=sd(X[pal]).min(); pos=pos+n*(m+.001)*.8
        if abs(m+.001)<2e-4: break
    rot={}; info={}
    for q in FI:
        for j,mx in((1,95),(2,110),(3,75)):
            i=ix(f'{q}_0{j}_l'); own=(dv==i)|((dv==ix(f'{q}_0{j+1}_l')) if j<3 else False); best=0
            M=build(pos,Rh,rot); ax=np.linalg.inv(M[i][:3,:3]/np.linalg.norm(M[i][:3,:3],axis=0))@np.cross(w,n)
            for a in range(-10 if j==1 else 0,mx+1,3):
                rot[i]=Ro.from_rotvec(u(ax)*np.radians(a)).as_matrix(); d=sd(fast(build(pos,Rh,rot))[own if j==3 else dv==i]).min()
                if d<-.0012: break
                best=a
            rot[i]=Ro.from_rotvec(u(ax)*np.radians(best)).as_matrix(); info[f'{q}{j}']=best
    return pos,Rh,rot,info,w,n
def score(pos,Rh,rot):
    X=fast(build(pos,Rh,rot)); d=sd(X); return {q:(round(1000*d[dv==ix(q)].min(),1)) for q in[f'{a}_0{j}_l' for a in FI for j in(1,2,3)]+['hand_l']}
pos,Rh,rot,info,w,n=solve(60,10,-20,.0); print(info)
t=[ix(f'thumb_0{j}_l') for j in(1,2,3)]; own=np.isin(dv,t); tip=dv==t[2]; l=np.cross(n,w)
def M_(p): r=dict(rot); r[t[0]]=Ro.from_rotvec(p[:3]).as_matrix(); r[t[1]]=Ro.from_rotvec(p[3:6]).as_matrix(); r[t[2]]=Ro.from_rotvec(p[6:9]).as_matrix(); return build(pos,Rh,r)
sub=np.flatnonzero(own); keepV,keepW,keepK,keepd=Vh,Wv,Kv,dv
def cost(p):
    global Vh,Wv,Kv,hv
    M=M_(p); X=np.zeros((len(sub),3))
    for b in np.unique(Kv[sub]): m=(M[b] if b in M else G0[b])@ib[b]; ww=(Wv[sub]*(Kv[sub]==b)).sum(1); X+=ww[:,None]*(Vh[sub]@m[:3].T)
    d=sd(X); pen=np.maximum(-d-.0008,0); gap=max(d[tip[sub]].min(),0); mid=max(d[dv[sub]==t[1]].min()-.004,0)
    Pt=M[t[2]][:3,3]; ax=u(B-A); r=Pt-A; r=r-ax*(r@ax); below=(u(r)@n)   # the thumb comes round the other side: under the grip rather than on top
    return pen.sum()*3000+(pen.max()*3e4)+gap*1500+mid*600+max(0,-.0-below)*1.5+(np.linalg.norm(p[:3])*1.+np.linalg.norm(p[3:6])*1.1+np.linalg.norm(p[6:9])*1.1)*.8
best=None; rs=np.random.default_rng(0)
import time; T0=time.time()
for k in range(14):
    r=minimize(cost,rs.normal(0,.35,9) if k else np.zeros(9),method='Powell',options=dict(maxiter=12,xtol=1e-3,ftol=1e-3))
    if best is None or r.fun<best.fun: best=r; print(k,round(r.fun,3),np.degrees([np.linalg.norm(r.x[a:a+3]) for a in(0,3,6)]).round(),round(time.time()-T0))
    if time.time()-T0>75: break
p=best.x; r=dict(rot); [r.__setitem__(t[j],Ro.from_rotvec(p[3*j:3*j+3]).as_matrix()) for j in range(3)]
X=fast(build(pos,Rh,r)); d=sd(X); print({names[q]:round(1000*d[dv==q].min(),1) for q in np.unique(dv)})
M=build(pos,Rh,r); out={names[i]:(np.linalg.inv(M[up[i]])@M[i]).round(6).tolist() for i in kids}
r5=lambda m:np.asarray(m).round(5).tolist(); print('hand (cm, boat: X bow, Z up)',(np.array([pos[0],-pos[2],pos[1]])*100).round(2))
(HERE/'sukan.json').write_text(json.dumps({'hand_l':r5(M[hand]),**{k:r5(v) for k,v in out.items()}}).replace(', "','\n, "')+'\n')
