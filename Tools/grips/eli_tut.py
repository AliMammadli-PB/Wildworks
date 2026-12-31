# eli_tut.py otaq.reel çıxış.reel : Give və After_Loop-da Əlinin sağ əli stəkanı şüşəyə girmədən tutur, baş barmaq stəkanın yanından dolanır; Give 17.3-19 s-də Nigarın sol əli Əlinin biləyindən qalxır.
# Dəyişən: EliHere upperarm_r, lowerarm_r, hand_r, sağ barmaqlar; NigarHere upperarm_l, lowerarm_l, hand_l (yalnız dönüş).
import sys,numpy as np; import el; from el import *; from scipy.optimize import least_squares; from scipy.spatial.transform import Rotation as Ro; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d as gs, maximum_filter1d as mf
S3=np.array([[1,0,0],[0,0,1],[0,1,0.]]); un=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True); tr=lambda M:np.swapaxes(M,-1,-2); step=lambda x:(lambda u:u*u*(3-2*u))(np.clip(x,0,1)); FN=('thumb','index','middle','ring','pinky')
def minrot(a,b): c=np.cross(a,b); s=np.linalg.norm(c,axis=-1); g=np.arctan2(s,(a*b).sum(-1)); return Ro.from_rotvec(c/np.maximum(s,1e-9)[:,None]*g[:,None]).as_matrix()
def load(b,a):
    names,up,ib,V,W,K,S,E=yoxla.load(b); T,Q=R[b][2][a][:2]; return dict(b=b,N=names,up=up,ib=ib,V=V,W=W,K=K,E=E,T=T,Q=Q.astype(float).copy(),BW=np.array(tutma.world(names,up,T,Q,np.ones((len(T),len(names))))))
def world(B): return np.array(tutma.world(B['N'],B['up'],B['T'],B['Q'],np.ones((len(B['T']),len(B['N'])))))
def ik(B,sd,HP,HR):   # bilək yeni yerə, əl yeni dönüşə; dirsək istiqaməti saxlanır
    N=B['N'].index; u,l,h=N('upperarm_'+sd),N('lowerarm_'+sd),N('hand_'+sd); W=B['BW']; s,e0,h0=W[u][:,:3,3],W[l][:,:3,3],W[h][:,:3,3]; la=np.linalg.norm(e0-s,axis=1); lb=np.linalg.norm(h0-e0,axis=1); d=HP-s; D=np.linalg.norm(d,axis=1); ok=np.clip(D,None,(la+lb)*.998); dr=d/D[:,None]; x=(la**2-lb**2+ok**2)/(2*ok); y=np.sqrt(np.maximum(la**2-x**2,0)); v=e0-s; v=un(v-dr*(v*dr).sum(1,keepdims=True)); e=s+dr*x[:,None]+v*y[:,None]
    UN=minrot(un(e0-s),un(e-s))@W[u][:,:3,:3]; LN=minrot(un(h0-e0),un(HP-e))@W[l][:,:3,:3]; C=W[B['up'][u]][:,:3,:3]
    for b,M in((u,tr(C)@UN),(l,tr(UN)@LN),(h,tr(LN)@HR)): q=Ro.from_matrix(S3@M@S3).as_quat(); B['Q'][:,b]=q*np.where((q*B['Q'][:,b]).sum(1)<0,-1,1)[:,None]
    return (D/(la+lb)).max()
def verts(B,sd,pre): dm=B['K'][np.arange(len(B['V'])),B['W'].argmax(1)]; b=[i for i,n in enumerate(B['N']) if n.endswith('_'+sd) and any(n.startswith(f) for f in pre)]; return np.flatnonzero(np.isin(dm,b)),dm
def skin(B,vi,BW):    # BW: (bone,F,4,4)
    X=0; Vh=np.c_[B['V'][vi],np.ones(len(vi))]
    for i in np.unique(B['K'][vi]):
        w=(B['W'][vi]*(B['K'][vi]==i)).sum(1)
        if w.any(): X=X+w[None,:,None]*np.einsum('fij,nj->fni',(BW[i]@B['ib'][i])[:,:3],Vh)
    return X
def glass(a): return tutma.world(rn,par,*R['Things'][2][a][:3])[rn.index('glass')]@np.linalg.inv(qr[qn.index('glass')])
def dep(Y): h=Y[...,1]-y0; r=np.hypot(Y[...,0]-cc[0],Y[...,2]-cc[1]); return np.where((h>0)&(h<hh[-1]),np.interp(h,hh,rr)-r,-.05)
OQ_={b:R[b][2]['Give'][1].astype(float).copy() for b in('EliHere','NigarHere')}; G=load('EliHere','Give'); gl=glass('Give'); nm=G['N']; HB=nm.index('hand_r'); FB={f:[nm.index(f'{f}_0{k}_r') for k in(1,2,3)] for f in FN}; ALLB=[i for f in FN for i in FB[f]]; rel=np.linalg.inv(gl)@G['BW'][HB]; k0=560; qn_=G['Q']/np.linalg.norm(G['Q'],axis=-1,keepdims=True); hold=(np.abs(rel-rel[k0]).max((1,2))<2e-4)&(2*np.degrees(np.arccos(np.clip(np.abs((qn_[:,ALLB]*qn_[k0,ALLB]).sum(-1)),0,1))).max(1)<.3); KH=np.flatnonzero(~hold)[np.flatnonzero(~hold)<k0].max()+1; print('tutuş başlayır',round(KH/30,2))
rng=np.random.default_rng(0); vi,dm=verts(G,'r',(*FN,'hand')); vi=vi[rng.permutation(len(vi))[:1500]]; grp={f:np.isin(dm[vi],FB[f] if f!='hand' else [HB]) for f in(*FN,'hand')}
def hmat(H,Q,x):      # H: hand (F,4,4) stəkan fəzasında; Q: yerli dönüşlər (F,bone,4); x: (F,15,3) əlavə dönüş vektorları
    n=len(H); M={HB:H}; q=0
    for f in FN:
        P_=H
        for i in FB[f]: L=yoxla.SW@yoxla.Q2M(G['T'][:n,i],(Ro.from_quat(Q[:,i])*Ro.from_rotvec(x[:,q])).as_quat())@yoxla.SW; P_=P_@L; M[i]=P_; q+=1
    return M
def sk(M,v): 
    X=0; tot=0; Vh=np.c_[G['V'][v],np.ones(len(v))]
    for i in M:
        w=(G['W'][v]*(G['K'][v]==i)).sum(1)
        if w.any(): X=X+w[None,:,None]*np.einsum('fij,nj->fni',(M[i]@G['ib'][i])[:,:3],Vh); tot=tot+w
    return X/np.maximum(tot,1e-6)[None,:,None]
H0=rel[k0:k0+1]; Q0=G['Q'][k0:k0+1]; RG=np.array([1/r for f in FN for r in((8,6,8) if f=='thumb' else (10,4,4),(10,1.5,1.5) if f!='thumb' else (10,8,3),(10,1.5,1.5) if f!='thumb' else (10,4,3)) for r in r])
def full(z): H=H0.copy(); H[0,:3,3]+=z[:3]; H[0,:3,:3]=Ro.from_rotvec(z[3:6]).as_matrix()@H0[0,:3,:3]; return H,z[6:].reshape(1,15,3)
def res(z):
    H,x=full(z); d=dep(sk(hmat(H,Q0,x),vi))[0]; o=[np.maximum(d+.0004,0)*2500]; o+=[[min(d[grp[f]].max()+.0004,0)*600] for f in FN]; return np.concatenate([*o,z[:3]*60,np.degrees(z[3:6])/6,np.degrees(z[6:])*RG*.6])
m=least_squares(res,np.zeros(51),x_scale=np.r_[[.003]*3,[.05]*3,[.1]*45],max_nfev=40); z=m.x; H1,x1=full(z); d=dep(sk(hmat(H1,Q0,x1),vi))[0]; print('tutuş: əl yerdəyişməsi mm',(z[:3]*1000).round(1),'dönmə°',np.degrees(z[3:6]).round(1),'dərinlik mm',{f:round(d[grp[f]].max()*1000,1) for f in grp},'barmaq ən çox°',np.degrees(np.abs(x1)).max().round(1))
# yaxınlaşma: baş barmaq kadr-kadr şüşədən kənarda
A=KH-22; F=np.arange(A,KH+1); n=len(F); w=step((F-A)/(n-1)); Hf=rel[F].copy(); Hf[:,:3,3]+=w[:,None]*z[:3]; Hf[:,:3,:3]=Ro.from_rotvec(w[:,None]*z[3:6]).as_matrix()@Hf[:,:3,:3]; xf=w[:,None,None]*x1; tv=vi[grp['thumb']|grp['hand']]; tv=np.unique(np.r_[tv[grp['thumb'][np.isin(vi,tv)]],tv[rng.permutation(len(tv))[:150]]])
def ap(y): x=xf.copy(); x[1:-1,:3]+=y.reshape(n-2,3,3); return x
def r2(y): x=ap(y); d=dep(sk(hmat(Hf,G['Q'][F],x),tv)); Y=np.r_[np.zeros((1,9)),y.reshape(n-2,9),np.zeros((1,9))]; return np.concatenate([np.maximum(d+.001,0).max(1)*3000,np.maximum(d+.001,0).ravel()*800,np.degrees(y)*np.tile([.03,.03,.03,.3,.3,.04,.3,.3,.04],n-2),(np.degrees(np.diff(Y,2,axis=0))*.12).ravel()])
y=np.zeros((n-2)*9); y0_=y.reshape(n-2,3,3); b=np.sin(np.pi*np.arange(1,n-1)/(n-1)); best=None
for s in(0,.5,-.5):
    for ax in(0,1,2):
        q=np.zeros((n-2,3,3)); q[:,0,ax]=s*b; m2=least_squares(r2,q.ravel(),max_nfev=12); best=m2 if best is None or m2.cost<best.cost else best
        if s==0: break
xs=ap(best.x); d=dep(sk(hmat(Hf,G['Q'][F],xs),vi))*1000; print('yaxınlaşma: baş barmaq dərinliyi mm',d[:,grp['thumb']].max(1).round(1).tolist(),'əlavə dönmə ən çox°',np.degrees(np.abs(best.x)).max().round(1),'kadrdan kadra°',np.degrees(np.abs(np.diff(xs[:,:3],axis=0))).max().round(1))
def put(B,gl_,fr,H,x):
    HP=B['BW'][HB][:,:3,3].copy(); HR=B['BW'][HB][:,:3,:3].copy(); Wn=gl_[fr]@H; HP[fr]=Wn[:,:3,3]; HR[fr]=Wn[:,:3,:3]; print(B['b'],'qol uzanması',round(ik(B,'r',HP,HR),2))
    for q,i in enumerate(ALLB): o=B['Q'][fr,i]; v=(Ro.from_quat(o)*Ro.from_rotvec(x[:,q])).as_quat(); B['Q'][fr,i]=v*np.where((v*o).sum(1)<0,-1,1)[:,None]
def hold_pose(B,gl_,fr): r_=np.linalg.inv(gl_[fr])@B['BW'][HB][fr]; r_[:,:3,3]+=z[:3]; r_[:,:3,:3]=Ro.from_rotvec(z[3:6]).as_matrix()@r_[:,:3,:3]; return r_,np.repeat(x1,len(fr),0)
fr=np.arange(KH+1,len(G['T'])); h_,x_=hold_pose(G,gl,fr); put(G,gl,np.r_[F,fr],np.concatenate([Hf,h_]),np.concatenate([xs,x_]))
L=load('EliHere','After_Loop'); g2=glass('After_Loop'); fr=np.arange(len(L['T'])); put(L,g2,fr,*hold_pose(L,g2,fr)); dq=2*np.degrees(np.arccos(np.clip(np.abs((G['Q'][-1]*L['Q'][0]).sum(1))/np.linalg.norm(G['Q'][-1],axis=1)/np.linalg.norm(L['Q'][0],axis=1),0,1))); o0=2*np.degrees(np.arccos(np.clip(np.abs((R['EliHere'][2]['Give'][1][-1]*R['EliHere'][2]['After_Loop'][1][0]).sum(1)),0,1))); print('Give→After_Loop sıçrayışı°: əvvəl',o0.max().round(2),'sonra',dq.max().round(2))
def sv(b,a,B): o=R[b][2][a]; R[b][2][a]=(o[0],B['Q'].astype(o[1].dtype),o[2],o[3])
R['EliHere']=(R['EliHere'][0],R['EliHere'][1],dict(R['EliHere'][2])); sv('EliHere','Give',G); sv('EliHere','After_Loop',L)
# Nigarın sol əli
NG=load('NigarHere','Give'); GE=world(G); nv,_=verts(NG,'l',(*FN,'hand')); nv=nv[::2]; ev=np.flatnonzero(np.isin(G['K'][np.arange(len(G['V'])),G['W'].argmax(1)],[HB,nm.index('lowerarm_r'),*ALLB]+[i for i,q in enumerate(nm) if 'lowerarm_twist' in q and q.endswith('_r')])); tri=G['E'] if G['E'].shape[1]==3 else None
fr=np.arange(500,600)
def clash(B,dy=None):
    out=[]; N3=skin(B,nv,world(B)[:,fr]); E3=skin(G,ev,GE[:,fr]); c=GE[nm.index('hand_r')][fr,:3,3]
    for k in range(len(fr)):
        t=cKDTree(E3[k]); D,j=t.query(N3[k],k=12); 
        nb=E3[k][j]; ctr=nb.mean(1); _,_,vt=np.linalg.svd(nb-ctr[:,None]); nn=vt[:,2]; a=GE[nm.index('lowerarm_r')][fr[k],:3,3]; bb=c[k]; f1=GE[nm.index('middle_01_r')][fr[k],:3,3]; o=[]
        for p,q in((a,bb),(bb,f1)): u=np.clip(((N3[k]-p)@(q-p))/((q-p)@(q-p)),0,1); ax=p+u[:,None]*(q-p); o.append(ax)
        ax=np.where((np.linalg.norm(N3[k]-o[0],axis=1)<np.linalg.norm(N3[k]-o[1],axis=1))[:,None],o[0],o[1]); s=np.sign(((ctr-ax)*nn).sum(1)); d_=((ctr-N3[k])*nn).sum(1)*s; out.append(np.where(D[:,0]<.03,d_,-1).max())
    return np.array(out)*1000
c0=clash(NG); print('Nigarın sol əli Əlinin qolunda mm: əvvəl',dict(zip((fr[::6]/30).round(1).tolist(),c0[::6].round(0).tolist())))
need=np.zeros(len(NG['T'])); up_=need.copy(); Bk=NG['Q'].copy()
for it in range(8):
    c=clash(NG); 
    if c.max()<0: break
    need[fr]=np.maximum(need[fr],up_[fr]*(c>-2))+np.maximum(c+2,0)/1000; up_=gs(mf(need,11),3.5); NG['Q']=Bk.copy(); h=NG['BW'][nm.index('hand_l') if NG['N']==nm else NG['N'].index('hand_l')]; ik(NG,'l',h[:,:3,3]+np.c_[0*up_,up_,0*up_],h[:,:3,:3])
print('sonra ən çox',clash(NG).max().round(1),'qalxma mm',(up_.max()*1000).round(1),'kadrlar',(np.flatnonzero(up_>1e-4)[[0,-1]]/30).round(2) if up_.any() else None)
R['NigarHere']=(R['NigarHere'][0],R['NigarHere'][1],dict(R['NigarHere'][2])); z_=up_>1e-5; NG['Q'][~z_]=Bk[~z_]; sv('NigarHere','Give',NG)
for b,B in(('EliHere',G),('NigarHere',NG)):
    for t_,Qx in(('əvvəl',OQ_[b]),('sonra',B['Q'])): q=Qx/np.linalg.norm(Qx,axis=-1,keepdims=True); s_=2*np.degrees(np.arccos(np.clip(np.abs((q[1:]*q[:-1]).sum(-1)),0,1))); print(b,t_,'kadrdan kadra ən çox°',{x:float(s_[:,B['N'].index(x)][470:620].max().round(1)) for x in('upperarm_r','lowerarm_r','hand_r','thumb_01_r','thumb_02_r','upperarm_l','lowerarm_l')})
print(reel.write(sys.argv[2],{n_:(a_,(np.array(r_)[:,:3],np.array(r_)[:,3:]),x_) for n_,(a_,r_,x_) in R.items()}))
