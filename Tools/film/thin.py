"""Hair that costs less for every frame: every strand stays, with the points that carry its shape. thin(object, points)"""
import bpy, numpy as np
D = bpy.data
def choose(c,N,n,m):
    """The m of n points that all strands keep: those from which the straight pieces leave the strands least (mean of the squares)."""
    p = np.empty(N * n * 3,'f4'); c.attributes['position'].data.foreach_get('vector',p); p=p.reshape(N,n,3)[::max(1,N//4000)]; E=np.full((n,n),0.)
    for a in range(n):
        for b in range(a+2,n):
            w=((np.arange(a+1,b)-a)/(b-a))[None,:,None]; q=p[:,a:a+1]*(1-w)+p[:,b:b+1]*w-p[:,a+1:b]; E[a,b]=(q.astype('f8')**2).sum(2).sum(1).mean()+4*(q**2).sum(2).max(1).mean()
    best=np.full((m,n),np.inf); prev=np.zeros((m,n),int); best[0,0]=0
    for k in range(1,m):
        for b in range(1,n): v=best[k-1,:b]+E[:b,b]; prev[k,b]=v.argmin(); best[k,b]=v.min()
    out=[n-1]
    for k in range(m-1,0,-1): out.append(prev[k,out[-1]])
    print('mean miss',round(1000*(best[m-1,n-1]/n)**.5,2),'mm'); return np.array(out[::-1])
def thin(o, m):
    """The same strands with m points each; every value a point carries is read off between its neighbours."""
    c=o.data; N=len(c.curves); n=len(c.points)//N
    if n<=m or len(c.points)!=n*N: return
    u=choose(c,N,n,m).astype(float); print('points',u.astype(int).tolist()); i=np.minimum(u.astype(int),n-2); w=(u-i).astype('f4'); d=D.hair_curves.new(c.name+'_thin'); d.add_curves([m]*N)
    for a in c.attributes:
        k,f={'FLOAT':(1,'value'),'FLOAT_VECTOR':(3,'vector'),'FLOAT2':(2,'vector'),'INT':(1,'value'),'BOOLEAN':(1,'value'),'INT8':(1,'value'),'FLOAT_COLOR':(4,'color')}.get(a.data_type,(0,''))
        if not k or a.name.startswith('.'): print('left out',o.name,a.name,a.data_type,a.domain); continue
        x=np.empty(len(a.data)*k,'f4' if a.data_type.startswith('FLOAT') else 'i4'); 
        if a.data_type=='BOOLEAN': x=x.astype(bool)
        a.data.foreach_get(f,x)
        if a.domain=='POINT':
            x=x.reshape(N,n,k); x=(x[:,i]*(1-w)[None,:,None]+x[:,i+1]*w[None,:,None]) if a.data_type.startswith('FLOAT') else x[:,np.round(u).astype(int)]; x=x.astype('f4' if a.data_type.startswith('FLOAT') else x.dtype)
        b=d.attributes.get(a.name) or d.attributes.new(a.name,a.data_type,a.domain); b.data.foreach_set(f,x.ravel())
    for s in c.materials: d.materials.append(s)
    d.surface=c.surface; d.surface_uv_map=c.surface_uv_map; o.data=d; print('thin',o.name,n,'to',m,flush=True)
