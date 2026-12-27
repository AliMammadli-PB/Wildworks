"""The ground of the island outside Fir Vale: the material /Game/Genesis/Island/M_IslandGround, its grass, and the three texture arrays it draws from.
Twenty-two scanned CC0 surfaces and one of single grains of sand (Tools/island_surfaces.py) lie in the arrays. Two pictures of the whole island (Art/island/out/ground1, ground2) say how much
of each kind of land there is at a place; here noise bends their edges and breaks each land up into two or three surfaces, the three strongest on a spot
are drawn, and where they meet the one that stands higher there shows. Steep ground is rock drawn from the side, so that it does not stretch.
Tools/plains_ground.py -wwisland takes the same layer in for the land just outside the vale (M_ValeOnIsland).
  before it: python Tools/island_surfaces.py; python Tools/island_make.py
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/island_ground.py -unattended"""
import sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ground_vt

ROOT = Path(__file__).resolve().parents[1]
DEST = '/Game/Genesis/Island'
lib, eal, tools = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.AssetToolsHelpers.get_asset_tools()
TC, ST, P = u.TextureCompressionSettings, u.MaterialSamplerType, u.MaterialProperty
KIND = u.CustomMaterialOutputType
SIZES = [300, 210, 240, 260, 320, 200, 230, 130, 1500, 300, 200, 300, 400, 200, 300, 340, 290, 300, 200, 220, 150, 210, 40]   # cm, as in island_surfaces.py


def new(name, cls, factory, dest=DEST):
    return u.load_asset(f'{dest}/{name}') or tools.create_asset(name, dest, cls, factory)
def bring(file, dest, kind, srgb, wrap=True):
    t = u.AssetImportTask(); t.filename = str(file); t.destination_path = dest; t.automated = t.replace_existing = True; t.save = False
    tools.import_asset_tasks([t]); a = u.load_asset(f'{dest}/{Path(file).stem}'); assert a, file
    a.set_editor_property('srgb', srgb); a.set_editor_property('compression_settings', kind)
    if not wrap: a.set_editor_property('address_x', u.TextureAddress.TA_CLAMP); a.set_editor_property('address_y', u.TextureAddress.TA_CLAMP)
    eal.save_loaded_asset(a, False)
    return a


def level():
    """Where the beds of stones lie on the land all round, how the land leans, and how high it stands over the sea (island_make.py). Read point by point while the grass is baked, so whole and without smaller copies."""
    out = {}
    for n in ('even', 'lean', 'shore'):   # shore as island_water.py brings it
        a = out[n] = bring(ROOT / f'Art/island/out/{n}.png', DEST, TC.TC_GRAYSCALE, False, wrap=False)
        if n != 'shore': a.set_editor_property('mip_gen_settings', u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        a.set_editor_property('never_stream', True); eal.save_loaded_asset(a, False)
    return out
def pictures(again=False):
    """The arrays and the two maps, made when they are missing (or again, when the pictures have changed)."""
    out, src = {}, sorted((ROOT / 'Art/island/ready').glob('*_c.png'))
    for part, kind, srgb in (('c', TC.TC_BC7, True), ('n', TC.TC_NORMALMAP, False), ('arh', TC.TC_BC7, False)):
        name = f'TA_Ground_{part}'; a = None if again else u.load_asset(f'{DEST}/{name}')
        if not a or len(a.get_editor_property('source_textures')) != len(src):   # surfaces have been added
            assert len(src) == len(SIZES), f'{len(src)} surfaces ready: run Tools/island_surfaces.py'
            slices = [bring(str(f)[:-6] + f'_{part}.png', f'{DEST}/Surfaces', kind, srgb) for f in src]
            a = new(name, u.Texture2DArray, u.Texture2DArrayFactory()); a.set_editor_property('source_textures', []); a.set_editor_property('source_textures', slices)
            a.set_editor_property('srgb', srgb); a.set_editor_property('compression_settings', kind)
            for ax in 'xyz': a.set_editor_property(f'address_{ax}', u.TextureAddress.TA_WRAP)
            eal.save_loaded_asset(a, False); u.log_warning(f'WWI {name}: {len(slices)} surfaces')
        out[part] = a
    for n in ('ground1', 'ground2'): out[n] = bring(ROOT / f'Art/island/out/{n}.tga', DEST, TC.TC_BC7, False, wrap=False)
    out.update(level())
    out['noise'] = u.load_asset('/Game/Genesis/Plains/GroundNoise'); assert out['noise'], 'run Tools/plains_ground.py first'
    return out


# ---- what lies where. The same lines serve the colours and the grass; NZ(size) is our tiling noise, three fields in one.
LAND = '''
float3 n60=NZ(9000), n12=NZ(1900), n3=NZ(520);
float2 bend=(n60.rg-.5)*3400+(n12.rg-.5)*1100;
float2 at=P/403200+.5, off=(P+bend)/403200+.5;
float4 ga=G1.SampleLevel(G1Sampler,off,0), gb=G2.SampleLevel(G2Sampler,off,0), gs=G2.SampleLevel(G2Sampler,at,0);
float oldw=ga.r, heath=ga.g, dry=ga.b, sand=max(ga.a,G1.SampleLevel(G1Sampler,at,0).a), wet=gs.r, hi=saturate((gs.g-.1)*1.25), snow=gb.b, stones=gs.a;
float meadow=saturate(1-oldw-heath-dry-sand), fen=smoothstep(.2,.34,gb.r)*meadow; meadow-=fen;
float bank=smoothstep(.55,.95,wet)*(1-snow);
float a=n60.b*.55+n12.g*.45, b=n12.b*.6+n3.r*.4;
#define RAMP(v,from,width) saturate(((v)-(from))/(width))
// the rock with lichen (10): brought to a common brightness its spots had become six times lighter than the stone, and on a slope they ran together into white lines. about its mean, half of that
#define CALM(c) sqrt((c)*float3(.125,.120,.110))
'''
GROUND = 'const float S[23]={' + ','.join(f'{s}.' for s in SIZES) + '};' + LAND.replace('NZ(9000)', 'NG(9000)').replace('NZ(1900)', 'NG(1900)').replace('NZ(520)', 'NG(520)').replace('NG(', 'Nz.SampleGrad(NzSampler,P/').replace('P/9000)', 'P/9000,DX/9000,DY/9000).rgb').replace('P/1900)', 'P/1900,DX/1900,DY/1900).rgb').replace('P/520)', 'P/520,DX/520,DY/520).rgb') + '''
float low=1-hi, w[22];
w[0]=oldw*low;            w[1]=oldw*low*1.5*RAMP(a,.5,.12);   w[2]=(oldw*1.7*RAMP(b+.14*saturate(-N.y*2),.58,.1)+fen*1.5*RAMP(b,.62,.08))*low;
w[3]=meadow*low;          w[4]=meadow*low*1.5*RAMP(a,.62,.1); w[5]=meadow*low*1.5*RAMP(n60.g,.7,.06);
w[6]=fen*low;             w[7]=(fen+bank*.8*(1-sand))*low*1.6*RAMP(wet+b*.3-.15,.6,.2);
w[8]=heath*low;           w[9]=heath*low*1.5*RAMP(a,.55,.1)+hi*1.3*RAMP(a,.56,.1);
w[10]=heath*low*1.6*RAMP(1-N.z,.16,.1)+hi*1.4*RAMP(b,.58,.1); w[11]=hi*(1-dry);
float pan=RAMP(a,.6,.06);   // the desert is sand: rippled by the wind, soft where it has gathered; stony ground and cracked clay only in the pans between
w[12]=hi*dry+dry*low*1.9*pan*RAMP(b,.47,.1); w[13]=dry*low*2.1*pan*RAMP(N.z,.985,.012)*RAMP(.55-b,0,.1); w[14]=dry*low*.8*RAMP(n60.b,.55,.2);
w[20]=dry*low*1.25;       w[21]=dry*low*1.9*RAMP(b+saturate(1-N.z)*1.2,.54,.1);
w[17]=sand*low;           w[18]=sand*low*2.2*RAMP(-Z,1352,34); w[19]=sand*low*1.6*RAMP(b,.63,.06)+stones*1.9;
float sn=saturate(snow*1.3-.1)*RAMP(N.z+(n3.g-.5)*.2,.62,.14);
[unroll] for(int j=0;j<22;j++) if(j<15||j>16) w[j]*=1-sn;
w[15]=sn;                 w[16]=sn*1.5*RAMP(a,.54,.12);
int3 id=0; float3 t=0;   // the three that count most here
[unroll] for(int i=0;i<22;i++)
{
  float v=w[i];
  if(v>t.x) { t=float3(v,t.xy); id=int3(i,id.xy); } else if(v>t.y) { t=float3(t.x,v,t.y); id=int3(id.x,i,id.y); } else if(v>t.z) { t.z=v; id.z=i; }
}
float3 arh[3], s=0;
[unroll] for(int k=0;k<3;k++) { arh[k]=.5; [branch] if(t[k]>.02) { float z=S[id[k]]; arh[k]=A.SampleGrad(ASampler,float3(P/z,id[k]),DX/z,DY/z).rgb; s[k]=t[k]+arh[k].b*.5; } }
float blend=.24+.3*saturate(dry*low*(1-pan));   // one sand passes softly into the other
float3 f=max(s-(max(s.x,max(s.y,s.z))-blend),0)*(t>.02); f/=max(dot(f,1),1e-4);
float far=saturate((Depth-1800)/6000);   // the same surface five times larger takes over with distance: its repeat never gets to show
float3 col=0, nor=0, o=0; float sandy=0; float close=saturate(1.3-Depth/420);   // under the feet the same surface once more, five times finer: the scan has run out of pixels there
[unroll] for(int q=0;q<3;q++) [branch] if(f[q]>.004)
{
  float z=S[id[q]], y=z*5.3; float3 c=0;
  [branch] if(far<1) c+=C.SampleGrad(CSampler,float3(P/z,id[q]),DX/z,DY/z).rgb*(1-far);
  [branch] if(far>0) c+=C.SampleGrad(CSampler,float3(P/y+.37,id[q]),DX/y,DY/y).rgb*far;
  if(id[q]==10) c=CALM(c);
  [branch] if(close>.01&&!(id[q]==14||id[q]==17||id[q]>=20))   // sand has grains of its own below
  {
    float m=z*.19; float h=A.SampleGrad(ASampler,float3(P/m+.21,id[q]),DX/m,DY/m).b; c*=lerp(1,.64+.72*h,close*.7);
    nor.xy+=UnpackNormalMap(B.SampleGrad(BSampler,float3(P/m+.21,id[q]),DX/m,DY/m)).xy*close*.55*f[q];
  }
  col+=c*f[q]; o+=arh[q]*f[q];
  nor+=UnpackNormalMap(B.SampleGrad(BSampler,float3(P/z,id[q]),DX/z,DY/z)).xyz*f[q];
  if(id[q]==14||id[q]==17||id[q]>=20) sandy+=f[q];
}
sandy*=1-sn;
float grain=sandy*saturate(1-(Depth-260)/700);
[branch] if(grain>.01)   // sand is grains: near the eye each one has its own shape, shade and glint
{
  float z=S[22]; float2 g2=mul(P/z,float2x2(.82,-.57,.57,.82)), gx=mul(DX/z,float2x2(.82,-.57,.57,.82)), gy=mul(DY/z,float2x2(.82,-.57,.57,.82));
  float3 g=C.SampleGrad(CSampler,float3(g2,22),gx,gy).rgb/float3(.390,.250,.132), ga2=A.SampleGrad(ASampler,float3(g2,22),gx,gy).rgb, gn=UnpackNormalMap(B.SampleGrad(BSampler,float3(g2,22),gx,gy)).xyz;
  col*=lerp(1,g,grain*.85); nor.xy+=mul(float2x2(.82,-.57,.57,.82),gn.xy)*grain*.6; o.g=lerp(o.g,ga2.g,grain*.8); o.r*=lerp(1,ga2.r,grain*.5);
}
{ float3 sc=saturate(col*1.22); col=lerp(col,lerp(dot(sc,.3333)*float3(.96,1,1.05),sc,.35),sn); }   // snow is white, blue in its hollows; the scans carry a brown grain
// Sand lies no steeper than 34 degrees: on the beach the rock comes out sooner than inland (from 33 degrees, whole at 42; inland 40 and 48), and is as whole there. It was held back by as much
// as the map said beach, so that a bank of fifty degrees wore half its pebbles, laid on from above and drawn out
float cl=RAMP(1-N.z+(b-.5)*.14,lerp(.23,.16,sand),.1);
[branch] if(cl>.01)   // steep: rock, from the east, from the south, and from above with its beds laid across the slope. From the sides alone a slope of forty degrees was drawn askew, in long streaks
{
  float e=10, z=420, sx=N.x<0?-1:1, sy=N.y<0?-1:1; float3 k3=pow(abs(N)+1e-3,6); k3/=dot(k3,1);
  float side=k3.x/(k3.x+k3.y); float4 k4=float4(k3.xy,k3.z*side,k3.z*(1-side)), s4=-9;
  float2 u4[4]={float2(P.y,-Z)/z, float2(P.x,-Z)/z+.45, float2(P.y,sx*P.x)/z+.2, float2(P.x,sy*P.y)/z+.65}, x4[4]={float2(DX.y,-DZ.x)/z, float2(DX.x,-DZ.x)/z, float2(DX.y,sx*DX.x)/z, float2(DX.x,sy*DX.y)/z}, y4[4]={float2(DY.y,-DZ.y)/z, float2(DY.x,-DZ.y)/z, float2(DY.y,sx*DY.x)/z, float2(DY.x,sy*DY.y)/z};
  float wave=(Nz.SampleLevel(NzSampler,P/9000,6).g-.5)*.9+(Nz.SampleLevel(NzSampler,P/1900,6).g-.5)*.12; u4[0].y+=wave; u4[1].y+=wave;   // only the large swell of the noise: its fine part folded the rock into streaks. the beds of the rock rise and sink: dead level, the same four metres drew stripes round every hill
  float3 c1=0, r1=0, b3=0, r4[4]; float farc=saturate((Depth-700)/3500);   // from afar five times larger here too, and sooner
  const float big=.183, sway=.37;
  [unroll] for(int d=0;d<4;d++) { r4[d]=0; [branch] if(k4[d]>.04) { r4[d]=A.SampleGrad(ASampler,float3(u4[d],e),x4[d],y4[d]).rgb; s4[d]=k4[d]+r4[d].b*.5; } }
  float4 f4=max(s4-(max(max(s4.x,s4.y),max(s4.z,s4.w))-.12),0); f4/=dot(f4,1);   // where two meet, the one that stands higher there shows: laid over each other they looked woven
  [unroll] for(int g4=0;g4<4;g4++) [branch] if(f4[g4]>.004)
  {
    float2 v=u4[g4], vx=x4[g4], vy=y4[g4];
    [branch] if(farc<1) c1+=C.SampleGrad(CSampler,float3(v,e),vx,vy).rgb*f4[g4]*(1-farc);
    [branch] if(farc>0) c1+=C.SampleGrad(CSampler,float3(v*big+sway,e),vx*big,vy*big).rgb*f4[g4]*farc;
    float3 b1=UnpackNormalMap(B.SampleGrad(BSampler,float3(v,e),vx,vy)).xyz;
    r1+=r4[g4]*f4[g4]; b3+=(g4==0||g4==2?float3(b1.y*sx,b1.x,b1.z):float3(b1.x,b1.y*sy,b1.z))*f4[g4];   // down the picture is down the slope
  }
  b3=normalize(b3); c1=CALM(c1);
  // in the dry land the same rock is stained by its iron. A second picture stood there, of loose earth: it hung on walls of seventy degrees, and began at a line as sharp as a knife that ran down the cliff in spikes.
  // The stain has no edge, and is told apart from the sides: read from above, a spot of a metre is a streak of four on such a wall
  float3 blot=Nz.SampleLevel(NzSampler,float2(P.y,Z)/1700,1).rgb*k3.x+Nz.SampleLevel(NzSampler,float2(P.x,Z)/1700,1).rgb*k3.y+Nz.SampleLevel(NzSampler,P/1700,1).rgb*k3.z;
  float iron=smoothstep(.12,.8,dry+(blot.r-.5)*.7)*(.65+.7*blot.g);
  float grey=dot(c1,float3(.3,.5,.2)); c1=lerp(c1,lerp(grey.xxx,c1,.55)*float3(1.52,1.06,.70),saturate(iron));
  float g=saturate(cl+(r1.b-o.b)*2*cl*(1-cl));
  col=lerp(col,c1*lerp(.8,1.12,n60.r),g); nor=lerp(nor,b3*float3(1.3,1.3,1),g); o=lerp(o,r1,g);
}
col*=lerp(lerp(.84,1,sn),lerp(1.12,1.03,sn),Nz.SampleGrad(NzSampler,P/41000,DX/41000,DY/41000).r*.6+n60.g*.4);
// what the sea wets, sand or rock: in tongues, here half a metre up and there nearly two. It was one level line, and none at all where the map says no beach
float surf=RAMP(-Z+(n12.g-.5)*150+(n3.b-.5)*50+(n60.r-.5)*70,1330,45)*(1-fen);
float soak=saturate(max(max(bank,fen*.75*RAMP(wet,.3,.3))*(1-.6*cl),surf*(1-.25*cl)))*(1-sn);   // wet ground is darker and shines; rock drinks little of the rain, but the waves keep it wet
float pool=fen*RAMP(.55-o.b+wet*.25,.38,.08)*RAMP(n12.g,.44,.1);
col*=lerp(1,.52,soak); col=lerp(col,float3(.012,.011,.008),pool*.8);
nor=lerp(nor,float3(0,0,1),max(pool,far*.45));
float rainy=saturate(Wet)*(1-sn), still=pool;   // still: standing water, the only thing here as smooth as a mirror
[branch] if(rainy>.02)   // what rain does besides making it dark (that is done for every ground alike, further on): mud, puddles, water running down
{
  float level=RAMP(N.z,.962,.03)*(1-saturate(cl*3)), dip=n12.g*.5+n3.b*.34+(1-o.b)*.26;   // where water gathers
  float mud=sandy*RAMP(rainy,.3,.5)*(1-sand)*RAMP(dip+n60.r*.2,.6-.12*rainy,.1)*RAMP(N.z,.9,.06);
  [branch] if(mud>.01)   // the sand between the ridges has turned to mud
  {
    float z=S[7]*1.3; float3 mc=C.SampleGrad(CSampler,float3(P/z,7),DX/z,DY/z).rgb, ma=A.SampleGrad(ASampler,float3(P/z,7),DX/z,DY/z).rgb;
    float g=saturate(mud+(ma.b-.5)*2*mud*(1-mud)); col=lerp(col,mc*float3(4.6,3.5,2.7),g); o=lerp(o,float3(ma.r,ma.g*.6,ma.b),g); nor=lerp(nor,UnpackNormalMap(B.SampleGrad(BSampler,float3(P/z,7),DX/z,DY/z)).xyz*float3(1.4,1.4,1),g);
  }
  float pud=level*(1-sand*.8)*RAMP(dip-saturate(o.b-.5)*.12,.68-.13*rainy+sandy*.04,.035)*RAMP(rainy,.35,.4)*(1-pool);
  float2 ring=0;
  [branch] if(pud>.05&&Rain>.02&&Depth<1600) [unroll] for(int k=0;k<2;k++)   // drops fall into it
  {
    float2 cell=P/(k?23.:31.)+k*.37, at2=floor(cell); float3 h=frac(sin(float3(dot(at2,float2(127.1,311.7)),dot(at2,float2(269.5,183.3)),dot(at2,float2(419.2,371.9))))*43758.5453);
    float age=frac(T*.9+h.z), now=floor(T*.9+h.z); float2 v=frac(cell)-(.3+.4*frac(h.xy+now*float2(.37,.71))); float l=length(v), e=(l-age*.3)/.035;
    ring+=v/max(l,.01)*exp(-e*e)*sin(e*3)*(1-age)*step(h.x,Rain);
  }
  col=lerp(col,col*.42,pud); o.g=lerp(o.g,.09,pud); o.r=lerp(o.r,1,pud); nor=lerp(nor,float3(ring*.45*saturate(1-Depth/1600),1),pud); still=max(still,pud);
  float run=saturate(cl*2)*rainy; [branch] if(run>.05)   // a film of water runs down the rock
  {
    float2 side=float2(dot(P,normalize(float2(-N.y,N.x)+1e-4)),Z); float f1=Nz.SampleLevel(NzSampler,float2(side.x/210,(side.y+T*70)/2600),0).g, f2=Nz.SampleLevel(NzSampler,float2(side.x/90,(side.y+T*110)/900),0).r;
    float g=RAMP(f1*.6+f2*.4,.57,.1)*run; o.g=lerp(o.g,.6,g); col*=1-.28*g;   // narrow runs. The rain's own shine (x .42) comes on top: at .16 it made them .07, foil
  }
}
Nor=normalize(nor); Arh=float3(o.r,lerp(max(lerp(o.g,o.g*.55,soak),.57*rainy*(1-still)),.06,pool),1);   // x .42 in full rain: nothing but standing water is smoother than .24
return col;'''
GRASS = LAND.replace('NZ(9000)', 'Nz.SampleLevel(NzSampler,P/9000,0).rgb').replace('NZ(1900)', 'Nz.SampleLevel(NzSampler,P/1900,0).rgb').replace('NZ(520)', 'Nz.SampleLevel(NzSampler,P/520,0).rgb') + '''
// How the land leans and how high it stands over the sea, from pictures of it. While the grass is baked the engine reads the height from another place of the same piece (see BakeLandscape), and the normal
// with it: beds of pebbles lay on a wall of seventy-five degrees
float lean=Lean.SampleLevel(LeanSampler,at,0).r, up=(Shore.SampleLevel(ShoreSampler,at,0).r*255-128)*4;
float bed=Even.Load(int3(int2(floor(P/100+.5))+2016,0)).r;   // may a bed of stones lie here: the land goes on level under its rim, and is no steeper than loose stones lie
// where GROUND lays rock over a steep place (its cl) no tuft holds: they hung there in the air, the outer half of each over the drop
float crag=RAMP(1-lean+(b-.5)*.14,lerp(.20,.13,sand),.08);
float soft=(1-hi)*(1-saturate(snow*1.6))*(1-stones)*(1-RAMP(wet,.86,.1)*(1-fen))*(1-crag)*(1-RAMP(75-up,0,30)), bare=1-RAMP(snow,.12,.2);
float shingle=saturate(sand*(1-hi)*RAMP(b,.58,.075)+RAMP(stones,.3,.3))*bare*bed;   // where GROUND shows its pebbles (w[19]): the same stones, standing up, and the last of them a step or two out on the sand
float scree=saturate(hi*(1-dry)*(1-RAMP(a,.48,.12))*RAMP(n12.r,.36,.18))*bare*bed;   // and its rubble (w[11]), with paths left between; the steep rock is a wall and carries none
Two=float4(oldw*.9*RAMP(b,.4,.15)*soft, oldw*.8*soft+fen*.15*soft, (hi*.7+heath*.5*RAMP(b,.5,.15)+dry*.6*RAMP(a,.58,.08)+sand*.35*RAMP(b,.6,.08))*(1-saturate(snow*2))*(1-crag)+stones*.9*(1-crag), shingle);
Walk=float4(saturate(oldw*(1-hi)),saturate(max(fen,bank*(1-stones))),saturate(hi),saturate(max(sand,dry*(1-hi)*(1-.7*RAMP(a,.62,.06)))));
return float4(meadow*(1-.8*RAMP(n60.g,.7,.06))+fen*.35+heath*.3+oldw*.4*RAMP(b,.6,.1), meadow*RAMP(n60.g,.42,.14)*(1-RAMP(n60.g,.66,.05))+fen*.6*RAMP(b,.45,.15), heath*.8*RAMP(a,.38,.2)+sand*.2*RAMP(b,.55,.1)+dry*.05, 0)*soft+float4(0,0,0,scree);'''


def custom(m, code, kind, names, more=()):
    c = lib.create_material_expression(m, u.MaterialExpressionCustom, 600, 0)
    c.set_editor_property('code', code); c.set_editor_property('output_type', kind)
    ins = []
    for n in names: i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins)
    outs = []
    for n, k in more: o = u.CustomOutput(); o.set_editor_property('output_name', n); o.set_editor_property('output_type', k); outs.append(o)
    if outs: c.set_editor_property('additional_outputs', outs)
    return c
def node(m, cls, **props):
    e = lib.create_material_expression(m, cls, 200, 0)
    for k, v in props.items(): e.set_editor_property(k, v)
    return e
def link(a, b, pin='', out=''):
    assert lib.connect_material_expressions(a, out, b, pin), f'{a.get_name()}.{out} -> {b.get_name()}.{pin}'
    return b
def mask(m, a, c, out=''): return link(a, node(m, u.MaterialExpressionComponentMask, r='r' in c, g='g' in c, b='b' in c, a='a' in c), '', out)
def near(m):   # the place in single numbers: the island is small enough, and Custom code cannot take the large-world ones
    w = node(m, u.MaterialExpressionWorldPosition)
    if hasattr(u, 'MaterialExpressionTruncateLWC'): return link(w, node(m, u.MaterialExpressionTruncateLWC))
    return link(w, custom(m, 'return WSDemote(W);', KIND.CMOT_FLOAT3, ['W']), 'W')


def layer(m):
    """Puts the island's ground into a material: where to take its colour, its normal, its (occlusion, roughness, -), and what grows and how it sounds."""
    t = pictures(); where = near(m); xy, z = mask(m, where, 'rg'), mask(m, where, 'b')
    obj = lambda k, kind: node(m, u.MaterialExpressionTextureObject, texture=t[k], sampler_type=kind)
    g1, g2, nz = obj('ground1', ST.SAMPLERTYPE_LINEAR_COLOR), obj('ground2', ST.SAMPLERTYPE_LINEAR_COLOR), obj('noise', ST.SAMPLERTYPE_MASKS)
    dx, dy = link(where, node(m, u.MaterialExpressionDDX)), link(where, node(m, u.MaterialExpressionDDY))
    dz = node(m, u.MaterialExpressionAppendVector); link(mask(m, dx, 'b'), dz, 'A'); link(mask(m, dy, 'b'), dz, 'B')
    depth = ground_vt.depth(m, node)
    c = custom(m, GROUND, KIND.CMOT_FLOAT3, ['P', 'Z', 'N', 'DX', 'DY', 'DZ', 'Depth', 'Wet', 'Rain', 'T', 'G1', 'G2', 'Nz', 'C', 'B', 'A'], [('Nor', KIND.CMOT_FLOAT3), ('Arh', KIND.CMOT_FLOAT3)])
    for src, n in ((xy, 'P'), (z, 'Z'), (node(m, u.MaterialExpressionVertexNormalWS), 'N'), (mask(m, dx, 'rg'), 'DX'), (mask(m, dy, 'rg'), 'DY'), (dz, 'DZ'), (depth, 'Depth'), (rained(m), 'Wet'), (rained(m, 'Rain'), 'Rain'), (node(m, u.MaterialExpressionTime), 'T'), (g1, 'G1'), (g2, 'G2'), (nz, 'Nz'),
                   (obj('c', ST.SAMPLERTYPE_COLOR), 'C'), (obj('n', ST.SAMPLERTYPE_NORMAL), 'B'), (obj('arh', ST.SAMPLERTYPE_LINEAR_COLOR), 'A')): link(src, c, n)
    g = custom(m, GRASS, KIND.CMOT_FLOAT4, ['P', 'G1', 'G2', 'Nz', 'Even', 'Lean', 'Shore'], [('Two', KIND.CMOT_FLOAT4), ('Walk', KIND.CMOT_FLOAT4)])
    for src, n in ((xy, 'P'), (g1, 'G1'), (g2, 'G2'), (nz, 'Nz'), *((obj(k, ST.SAMPLERTYPE_LINEAR_GRAYSCALE), k.capitalize()) for k in ('even', 'lean', 'shore'))): link(src, g, n)
    first = str(lib.get_material_expression_output_names(c)[0]) if hasattr(lib, 'get_material_expression_output_names') else 'return'
    plants = dict(IsleShort=mask(m, g, 'r', first), IsleTall=mask(m, g, 'g', first), IsleDry=mask(m, g, 'b', first), IsleFloor=mask(m, g, 'r', 'Two'), IsleLitter=mask(m, g, 'g', 'Two'), IslePebble=mask(m, g, 'b', 'Two'), IsleShingle=mask(m, g, 'a', 'Two'), IsleScree=mask(m, g, 'a', first))
    walk = dict(Leaves=mask(m, g, 'r', 'Walk'), Mud=mask(m, g, 'g', 'Walk'), Rock=mask(m, g, 'b', 'Walk'), Sand=mask(m, g, 'a', 'Walk'))
    return dict(colour=(c, first), normal=(c, 'Nor'), arh=(c, 'Arh'), plants=plants, walk=walk, snow=mask(m, link(link(xy, custom(m, 'return float2(P/403200+.5);', KIND.CMOT_FLOAT2, ['P']), 'P'), node(m, u.MaterialExpressionTextureSample, texture=t['ground2'], sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR), 'UVs'), 'b', 'RGB'))


def meshes(folder, *words):
    found = [d for d in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(f'/Game/Props/{folder}', recursive=True) if str(d.asset_class_path.asset_name) == 'StaticMesh']
    return [d.get_asset() for d in sorted(found, key=lambda d: str(d.asset_name)) if not words or any(str(d.asset_name).endswith(w) for w in words)]
def ours(name): m = u.load_asset(f'/Game/Genesis/Found/GX_{name}/StaticMeshes/GX_{name}'); assert m, f'GX_{name}: run Tools/found_import.py'; return m
# tufts per 100 m2, where they start and stop fading out (cm), smallest and largest size, shadow
GRASSES = dict(
    IsleShort=(lambda: meshes('grass_medium_01', 'small_a', 'small_b', 'tiny_a', 'tiny_c'), 520, 1800, 3400, 1.3, 2.4, False),
    IsleTall=(lambda: meshes('grass_medium_01', 'tall_a', 'tall_b', 'tall_c', 'mid_b'), 210, 3000, 5200, 1.5, 2.6, True),
    IsleDry=(lambda: meshes('grass_medium_02'), 110, 2600, 4600, .8, 1.5, False),
    IsleFloor=(lambda: [ours(f'{k}Clump{n}') for k in ('Fern', 'Moss', 'Twig', 'Sorrel') for n in (1, 2, 3)], 60, 2600, 4600, .8, 1.5, False),   # Tools/found_import.py
    IsleLitter=(lambda: meshes('dry_branches_medium_01') + [ours(f'BarkBit{k}') for k in 'ABCD'], 16, 1800, 3000, .6, 1.2, False),
    IslePebble=(lambda: meshes('namaqualand_rocks_01') + meshes('rock_moss_set_01')[:3], 26, 1800, 3200, .12, .34, False),
    # The ground's own pebbles and rubble with relief (Art/blender/stonebeds.py), edge to edge; past thirty metres its picture is enough. -wwnostones: without
    IsleShingle=(lambda: [ours(f'Shingle{n}') for n in (1, 2, 3, 4, 5, 6, 7)], 150, 1800, 3000, .8, 1.1, False),
    IsleScree=(lambda: [ours(f'Scree{n}') for n in (1, 2, 3, 4, 5)], 95, 1800, 3000, .8, 1.25, False))
def grasses():
    out = {}
    for name, (pool, density, start, stop, small, big, shadow) in GRASSES.items():
        g = new(f'GT_{name}', u.LandscapeGrassType, u.LandscapeGrassTypeFactory()); kinds, found = [], pool(); assert found, name
        for mesh in found:
            v = u.GrassVariety(); v.set_editor_property('grass_mesh', mesh)
            wide = 2 * max(mesh.get_bounds().box_extent.x, mesh.get_bounds().box_extent.y)
            k = 1. if name != 'IslePebble' else 60. / max(wide, 1)   # stones of any make come out at 7 to 20 cm
            for prop, value in (('grass_density', u.PerPlatformFloat(default=density / len(found))), ('start_cull_distance', u.PerPlatformInt(default=start)), ('end_cull_distance', u.PerPlatformInt(default=stop)), ('scaling', u.GrassScaling.UNIFORM),
                                ('scale_x', u.FloatInterval(min=small * k, max=big * k)), ('random_rotation', True), ('align_to_surface', True), ('use_grid', True), ('placement_jitter', 1.), ('cast_dynamic_shadow', shadow), ('receives_decals', False)):
                try: v.set_editor_property(prop, value)
                except Exception as e: u.log_warning(f'WWI grass {name} {prop}: {e}')
            kinds.append(v)
        g.set_editor_property('grass_varieties', kinds); eal.save_loaded_asset(g, False); out[name] = g
    return out
def struct(cls, **props):
    x = cls()
    for k, v in props.items(): x.set_editor_property(k, v)
    return x
def sounds(): return {n: new(f'PM_{n}', u.PhysicalMaterial, u.PhysicalMaterialFactoryNew(), '/Game/Genesis/Plains') for n in ('Grass', 'Dirt', 'Gravel', 'Mud', 'Leaves', 'Rock', 'Sand', 'Snow')}


def rained(m, what='Wet'):   # how wet the weather has made it, 0 to 1; Rain: how hard it falls now
    import rain_fx
    return rain_fx.wetness(m, what=what)

def make():
    m = new('M_IslandGround', u.Material, u.MaterialFactoryNew()); lib.delete_all_material_expressions(m)
    l = layer(m); pin = lambda a, p: lib.connect_material_property(a[0], a[1], p)
    wet = rained(m); shine = custom(m, 'return R*lerp(1,.42,saturate(Wet*1.15-Snow));', KIND.CMOT_FLOAT1, ['R', 'Wet', 'Snow']); dark = custom(m, 'return C*lerp(1,.56,saturate(Wet-Snow));', KIND.CMOT_FLOAT3, ['C', 'Wet', 'Snow'])
    for e in (shine, dark): link(wet, e, 'Wet'); link(l['snow'], e, 'Snow')
    link(l['colour'][0], dark, 'C', l['colour'][1]); link(mask(m, l['arh'][0], 'g', 'Arh'), shine, 'R')   # rain darkens the soil and makes it shine; snow it leaves as it is
    ground_vt.write(m, l['colour'], l['normal'], (mask(m, l['arh'][0], 'g', 'Arh'), ''), mask(m, near(m), 'b'), custom, node(m, u.MaterialExpressionVertexNormalWS))
    assert lib.connect_material_property(dark, '', P.MP_BASE_COLOR) and pin(l['normal'], P.MP_NORMAL)
    assert lib.connect_material_property(mask(m, l['arh'][0], 'r', 'Arh'), '', P.MP_AMBIENT_OCCLUSION) and lib.connect_material_property(shine, '', P.MP_ROUGHNESS)
    assert lib.connect_material_property(node(m, u.MaterialExpressionConstant, r=.35), '', P.MP_SPECULAR)
    kinds = grasses(); out = node(m, u.MaterialExpressionLandscapeGrassOutput)
    out.set_editor_property('grass_types', [struct(u.GrassInput, name=n, grass_type=kinds[n]) for n in l['plants']])
    for n, w in l['plants'].items(): link(w, out, n)
    phys = sounds(); [eal.save_loaded_asset(a, False) for a in phys.values()]
    surf = dict(l['walk'], Snow=l['snow'], Grass=l['plants']['IsleShort'], Dirt=l['plants']['IsleDry'], Gravel=l['plants']['IslePebble'])
    try:
        po = node(m, u.MaterialExpressionLandscapePhysicalMaterialOutput); po.set_editor_property('inputs', [struct(u.PhysicalMaterialInput, physical_material=phys[n]) for n in surf])
        for n, w in surf.items(): link(w, po, f'PM_{n}')
    except Exception as e: u.log_warning(f'WWI physical materials by surface: NO ({e})')
    m.set_editor_property('phys_material', phys['Dirt'])
    lib.recompile_material(m); eal.save_loaded_asset(m, False)
    u.log_warning(f'WWI ground of the island: {lib.get_num_material_expressions(m)} nodes')


if __name__ == '__main__':
    pictures(again=True); make()
