"""The falling end of a stream of tea reaches the water it falls into: python3 Tools/grips/axin_ucu.py <props.glb> <bone of the stream> <height it has to reach, m> [write]   (s5: axin_spill .775; the room: spill .009)"""
import sys,json,struct; from pathlib import Path; H_=str(Path(__file__).resolve().parent); sys.path[:0]=[H_,H_+'/..']; import tutma,reel,numpy as np
f,key,floor=sys.argv[1],sys.argv[2],float(sys.argv[3]); write='write' in sys.argv; g=tutma.G(f); names,up,rest=reel.bones(f); J=[g.j['nodes'][k]['name'] for k in g.j['skins'][0]['joints']]; m=g.j['meshes'][0]; tn=m.get('extras',{}).get('targetNames') or []
b=bytearray(open(f,'rb').read()); jl=struct.unpack('<I',b[12:16])[0]; base=20+jl+8
for p in m['primitives']:
    if 'Stream' not in g.j['materials'][p['material']]['name']: continue
    a=p['attributes']; P=g.get(a['POSITION']).astype(float); q=np.array([J[x]==key for x in g.get(a['JOINTS_0'])[:,0]])
    for i,t in enumerate(tn):
        if not t.startswith(key): continue
        ac=g.j['accessors'][p['targets'][i]['POSITION']]; D=g.get(p['targets'][i]['POSITION']).astype(float); X=P+D; y=X[q,1]; lo=y.min(); need=lo-floor; print(t,'sparse' in ac,'low',round(lo,4),'-> down by mm',round(need*1000,1))
        if write and need>0 and lo<floor+.03:
            w=np.clip(1-(X[:,1]-lo)/.045,0,1)*q; sp=ac['sparse']; bi=g.j['bufferViews'][sp['indices']['bufferView']]; bw=g.j['bufferViews'][sp['values']['bufferView']]; ty={5121:'u1',5123:'<u2',5125:'<u4'}[sp['indices']['componentType']]; ix=np.frombuffer(bytes(b),ty,sp['count'],base+bi.get('byteOffset',0)+sp['indices'].get('byteOffset',0)); of=base+bw.get('byteOffset',0)+sp['values'].get('byteOffset',0); assert set(np.flatnonzero(w>0))<=set(ix.tolist())
            for n_,k in enumerate(ix.tolist()):
                if w[k]<=0: continue
                o=of+n_*12+4; y0=struct.unpack('<f',b[o:o+4])[0]; b[o:o+4]=struct.pack('<f',y0-need*w[k])
if write: open(f,'wb').write(b); print('written')
