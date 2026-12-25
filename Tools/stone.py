"""One skin for every rock, cliff, stump, root and driftwood of the island: /Game/Genesis/Island/M_Stone. Each keeps its own scan and gets what a scan cannot have:
  - at its foot the ground it stands on, in that ground's own colour and relief, whatever lies there (Tools/ground_vt.py), with a ragged edge, and earth splashed up above it
  - moss on what faces up where the land is damp and green, snow where snow lies; both known from the two maps the ground itself is drawn from (island_ground.py)
  - wet and dark along rivers and the sea, and in the rain (MPC_Weather)
  - on the shore's cliffs (Bed) the layers and cracks of a sharp scan, nearer than ten metres: their own has 67 pixels to the metre and is a cloud from close by. Its colour stays, as the slow colour over them
  - a fine grain of its own nearer than five metres, where the scan runs out of pixels: broken stone, drawn with Material Maker (Tools/detail_maps.py). Before, it was the scan with lichen, on every rock
The models' slots are given an instance <old>_Stone beside the old one; running it again finds the old one and makes it anew.
  before it: found_import.py, found_skins.py, island_ground.py, detail_import.py
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/stone.py -unattended -RenderOffscreen -nosound
  -wwstonelook    only makes the skin itself again, not the instances"""
import sys
import unreal as u
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import island_ground as isle, ground_vt, rain_fx, detail_import
from island_ground import lib, eal, tools, KIND, P, ST, custom, node, link, mask, near, new, DEST
# begins with: how high the ground climbs its foot (cm), how much moss it takes, how strong the fine grain is
PROPS = {'rock_07': (16, .9, .5), 'rock_09': (16, .9, .5), 'rock_moss_set': (18, .5, .5), 'boulder_01': (26, .9, .8), 'namaqualand_boulder': (30, .8, .8), 'namaqualand_cliff': (60, .7, 1), 'namaqualand_rocks': (6, .5, .4),
         'rock_face': (60, .8, 1), 'stone_01': (8, .6, .4), 'tree_stump': (16, .9, .3), 'dead_tree_trunk': (14, 1, .3), 'root_cluster': (10, .7, .3), 'single_root': (8, .7, .3), 'dead_quiver_trunk': (10, 0, .3)}
FOUND = {'RockCliff': (90, .8, 1), 'SeaCliff': (90, .5, 1), 'SeaRock': (60, .4, 1), 'SeaStack': (80, .4, 1), 'MountainRock': (70, .7, 1), 'Rubble': (22, .7, .7), 'ShoreRock': (30, .3, .8), 'StoneGroup': (10, .6, .5), 'WetStones': (12, .5, .5),
         'Driftwood': (12, .1, .3), 'RootGround': (12, .8, .3)}

BED = ('SeaCliff', 'SeaRock', 'SeaStack')   # these wear the sharp scan (D_cliff)

STONE = '''#define RAMP(v,from,width) saturate(((v)-(from))/(width))
float2 at=P.xy/403200+.5; float4 g1=G1.SampleLevel(G1Sampler,at,0), g2=G2.SampleLevel(G2Sampler,at,0);
float vale=1-smoothstep(25000,28000,max(abs(P.x-6000),abs(P.y-12000)));
float dry=g1.b*(1-vale), sand=g1.a*(1-vale), snow=saturate(g2.b*1.3-.1)*(1-vale), old=max(g1.r,vale*.9), open=saturate(1-old-g1.g-dry-sand);
float3 big=Nz.SampleGrad(NzSampler,P.xy/1700,DX.xy/1700,DY.xy/1700).rgb;
float2 q=P.xy+P.z*float2(.73,.41), qx=DX.xy+DX.z*float2(.73,.41), qy=DY.xy+DY.z*float2(.73,.41);   // slanting, so that it does not smear down a face
float3 fine=Nz.SampleGrad(NzSampler,q/310,qx/310,qy/310).rgb;
float3 col=Col, n=normalize(NW); float ao=lerp(1,Arm.r,Shade), rough=saturate(Arm.g*Rough);
float3 k=pow(abs(N)+1e-3,4); k/=k.x+k.y+k.z;
float bed=saturate(1.5-Depth/700)*Bed;   // whole to three and a half metres, gone by ten and a half
[branch] if(bed>.01)
{
  // from close by all of it; from farther off only in places a yard or two wide, and only on the dark bare stone: over pale lichen and green its cracks look drawn on
  float bare=(1-smoothstep(.12,.26,dot(col,float3(.3,.6,.1))))*(1-smoothstep(.04,.16,(col.g-col.r)/(col.g+col.r+.01))), some=smoothstep(.36,.56,Nz.SampleGrad(NzSampler,q/900+.3,qx/900,qy/900).r);
  bed*=lerp(.6+.4*bare,bare*some,saturate((Depth-150)/350));
  const float z=200.;
  float3 dx=DX/z, dy=DY/z, w=P/z;   // by the world, not by the model: its layers lie level on every wall, as the sea laid them. The picture's own down is down
  // every two metres of height begin at another place along the wall, or the same crack would stand above itself; the cut runs in a bed's own dark joint
  float2 lay=frac(sin(floor(-w.z-.163)*float2(12.99,78.23))*float2(437.6,358.5));
  float4 x=0, y=0, t=0; float2 e=float2(w.y+lay.x,-w.z), ex=float2(dx.y,-dx.z), ey=float2(dy.y,-dy.z), s=float2(w.x+lay.y,-w.z), sx=float2(dx.x,-dx.z), sy=float2(dy.x,-dy.z);
  float whole=saturate((420-Depth)/120);   // the large stepped cracks: gone by 4.2 m, where one would see the same one twice
  [branch] if(whole>.001) { x+=whole*L.SampleGrad(LSampler,e,ex,ey); y+=whole*L.SampleGrad(LSampler,s,sx,sy); t+=whole*L.SampleGrad(LSampler,w.xy+.71,dx.xy,dy.xy); }
  [branch] if(whole<.999) { x+=(1-whole)*L2.SampleGrad(L2Sampler,e,ex,ey); y+=(1-whole)*L2.SampleGrad(L2Sampler,s,sx,sy); t+=(1-whole)*L2.SampleGrad(L2Sampler,w.xy+.71,dx.xy,dy.xy); }
  float2 h=x.ba*k.x+y.ba*k.y+t.ba*k.z; float2 a=x.rg*2-1, b=y.rg*2-1, c=t.rg*2-1;
  col*=lerp(1,h.x*2,bed)*lerp(1,exp2((h.y-.5)*float3(1,0,-1)),bed); rough=saturate(rough+(h.x-.5)*.25*bed); ao*=lerp(1,saturate(.35+h.x*1.4),bed*.6);
  n=normalize(n+bed*(float3(0,a.x,-a.y)*k.x+float3(b.x,0,-b.y)*k.y+float3(c,0)*k.z));
}
float close=saturate(1.3-Depth/420)*Detail;
[branch] if(close>.01)
{
  const float z=60.;
  // no stone is equally rough all over: worn smooth and broken places, a foot or two wide; and where the scan has a crack or an edge of its own the grain gives way to it
  float worn=lerp(.45,1.2,smoothstep(.34,.64,Nz.SampleGrad(NzSampler,q/130,qx/130,qy/130).g))*(1-.5*smoothstep(.04,.2,1-dot(n,N)));
  float3 dx=DX/z, dy=DY/z, w=P/z;
  float4 x=F.SampleGrad(FSampler,w.yz,dx.yz,dy.yz), y=F.SampleGrad(FSampler,w.xz+.37,dx.xz,dy.xz), t=F.SampleGrad(FSampler,w.xy+.71,dx.xy,dy.xy);   // from the east, the south and above; four pictures read where there were six. h.y: the grains of its minerals, pale and rough or dark and smooth
  float2 h=x.ba*k.x+y.ba*k.y+t.ba*k.z; float2 a=x.rg*2-1, b=y.rg*2-1, c=t.rg*2-1;
  col*=(1+(h.x-.5)*.75*close*worn)*(1+(h.y-.5)*.7*close); rough=saturate(rough+(h.y-.5)*.45*close); n=normalize(n+close*worn*.75*(float3(0,a)*k.x+float3(b.x,0,b.y)*k.y+float3(c,0)*k.z));
}
float up=P.z-GZ, there=step(1e-4,dot(GC,1));   // over the ground under it
float green=saturate(old*.95+open*(.25+.7*g2.r)+g1.g*.22)*(1-snow)*Moss;
float m=RAMP(n.z+(fine.g-.5)*.75+(big.b-.5)*.7+(1-ao)*.3,1.2-.8*green,.16)*step(.03,green)*(1-dry);
[branch] if(m>.004)
{
  const float z=118, e=2; float3 c=C.SampleGrad(CSampler,float3(P.xy/z,e),DX.xy/z,DY.xy/z).rgb, h=A.SampleGrad(ASampler,float3(P.xy/z,e),DX.xy/z,DY.xy/z).rgb; float2 b=UnpackNormalMap(B.SampleGrad(BSampler,float3(P.xy/z,e),DX.xy/z,DY.xy/z)).xy;
  m=saturate(m+(h.b-.5)*3*m*(1-m)); col=lerp(col,c*lerp(.8,1.15,big.r),m*.94); n=normalize(lerp(n,normalize(N+float3(b,0)*.9),m*.75)); rough=lerp(rough,.93,m);
}
float s=RAMP(n.z*.6+N.z*.4+(fine.r-.5)*.4,1.02-.62*snow,.1)*step(.06,snow);
[branch] if(s>.004)
{
  const float z=300, e=15; float3 c=C.SampleGrad(CSampler,float3(P.xy/z,e),DX.xy/z,DY.xy/z).rgb; float2 b=UnpackNormalMap(B.SampleGrad(BSampler,float3(P.xy/z,e),DX.xy/z,DY.xy/z)).xy;
  c=saturate(c*1.22); c=lerp(c,dot(c,.3333)*float3(.96,1,1.05),.35); col=lerp(col,c,s); n=normalize(lerp(n,normalize(N+float3(b,.4)),s*.85)); rough=lerp(rough,.62,s); ao=lerp(ao,1,s*.7);
}
float lie=smoothstep(.15,.55,N.z);   // the ground's picture is laid on from straight above and is drawn out 1/N.z times: long streaks on a steep face, which so keeps its own stone down to a hand's breadth
float reach=lerp(min(Foot,14),Foot,lie)*(.35+1.1*saturate(fine.r*.75+big.g*.5-.12)), f=(1-smoothstep(reach*.3,reach,up))*there;
col*=lerp(1,.74,saturate(1-up/(Foot*2.6))*there*(1-f)*(1-s));   // what the rain throws up
col=lerp(col,GC,f); n=normalize(lerp(n,GN,f*.85)); rough=lerp(rough,GR,f); ao=lerp(ao,.9,f);
float bank=smoothstep(.55,.95,g2.r)*(1-vale)*(1-snow), soak=saturate(max(bank*saturate(1.5-up/40),sand*RAMP(-P.z,1290,70)))*(1-f);
float rain=Wet*(1-s)*(1-snow);
col*=lerp(1,.55,soak)*lerp(1,lerp(.66,.56,f),rain*(1-soak*.6)); rough*=lerp(1,.42,soak)*lerp(1,lerp(.5,.42,f),rain*(1-soak*.6));
Nor=n; Arh=float3(ao,saturate(rough),Arm.b*Metal*(1-max(f,max(m,s))));
return col;'''


def kind_of(t):   # how a material has to read a picture
    c = t.get_editor_property('compression_settings'); T = u.TextureCompressionSettings
    return ST.SAMPLERTYPE_NORMAL if c == T.TC_NORMALMAP else ST.SAMPLERTYPE_MASKS if c == T.TC_MASKS else ST.SAMPLERTYPE_COLOR if t.get_editor_property('srgb') else ST.SAMPLERTYPE_LINEAR_COLOR
def look(first):
    """The skin itself. first: colour, normals, (occlusion, roughness, metal) of any one of the models, so that the readers fit."""
    m = new('M_Stone', u.Material, u.MaterialFactoryNew()); lib.delete_all_material_expressions(m)
    # It knows by itself how wet it is. The rain's own skin over all things (rain_fx.py, M_WetSkin) came on top of that and made it molten black plastic: of what is laid over it only the relief counts.
    for k, v in dict(tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True, material_decal_response=u.MaterialDecalResponse.MDR_NORMAL).items(): m.set_editor_property(k, v)
    t = isle.pictures(); vt = ground_vt.textures(); where = near(m); K = u.RuntimeVirtualTextureMaterialType
    obj = lambda k, kind: node(m, u.MaterialExpressionTextureObject, texture=t[k], sampler_type=kind)
    read = lambda name, pic: node(m, u.MaterialExpressionTextureSampleParameter2D, parameter_name=name, texture=pic, sampler_type=kind_of(pic))
    number = lambda name, v: node(m, u.MaterialExpressionScalarParameter, parameter_name=name, default_value=v)
    colour, normal, arm = (read(n, p) for n, p in zip(('Colour', 'Normals', 'Arm'), first))
    tint = node(m, u.MaterialExpressionMultiply); link(colour, tint, 'A', 'RGB'); link(node(m, u.MaterialExpressionVectorParameter, parameter_name='Tint', default_value=u.LinearColor(1, 1, 1, 1)), tint, 'B')
    turn = link(normal, node(m, u.MaterialExpressionTransform, transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_TANGENT, transform_type=u.MaterialVectorCoordTransform.TRANSFORM_WORLD), '', 'RGB')
    def kept(pic, kind):
        e = node(m, u.MaterialExpressionRuntimeVirtualTextureSample); e.set_editor_property('virtual_texture', pic)
        for k, v in dict(material_type=getattr(K, kind), single_physical_space=pic.get_editor_property('single_physical_space'), adaptive=pic.get_editor_property('adaptive')).items(): e.set_editor_property(k, v)
        return e
    ground, height = kept(vt[0], 'BASE_COLOR_NORMAL_ROUGHNESS'), kept(vt[1], 'WORLD_HEIGHT')
    pins = {'P': (where, ''), 'N': (node(m, u.MaterialExpressionVertexNormalWS), ''), 'NW': (turn, ''), 'DX': (link(where, node(m, u.MaterialExpressionDDX)), ''), 'DY': (link(where, node(m, u.MaterialExpressionDDY)), ''), 'Depth': (node(m, u.MaterialExpressionPixelDepth), ''),
            'Col': (tint, ''), 'Arm': (arm, 'RGB'), 'GC': (ground, 'BaseColor'), 'GN': (ground, 'Normal'), 'GR': (ground, 'Roughness'), 'GZ': (height, 'WorldHeight'), 'Wet': (rain_fx.wetness(m), ''),
            'G1': (obj('ground1', ST.SAMPLERTYPE_LINEAR_COLOR), ''), 'G2': (obj('ground2', ST.SAMPLERTYPE_LINEAR_COLOR), ''), 'Nz': (obj('noise', ST.SAMPLERTYPE_MASKS), ''), 'C': (obj('c', ST.SAMPLERTYPE_COLOR), ''), 'B': (obj('n', ST.SAMPLERTYPE_NORMAL), ''), 'A': (obj('arh', ST.SAMPLERTYPE_LINEAR_COLOR), ''),
            'F': (node(m, u.MaterialExpressionTextureObject, texture=detail_import.picture('rock'), sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR), ''),
            'L': (node(m, u.MaterialExpressionTextureObject, texture=detail_import.picture('cliff'), sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR), ''), 'L2': (node(m, u.MaterialExpressionTextureObject, texture=detail_import.picture('cliff_far'), sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR), ''), 'Bed': (number('Bed', 0.), ''),
            'Foot': (number('Foot', 16.), ''), 'Moss': (number('Moss', .8), ''), 'Detail': (number('Detail', .5), ''), 'Rough': (number('Rough', 1.), ''), 'Shade': (number('Shade', 1.), ''), 'Metal': (number('Metal', 0.), '')}
    c = custom(m, STONE, KIND.CMOT_FLOAT3, list(pins), [('Nor', KIND.CMOT_FLOAT3), ('Arh', KIND.CMOT_FLOAT3)])
    for n, (e, out) in pins.items(): link(e, c, n, out)
    first_out = str(lib.get_material_expression_output_names(c)[0]) if hasattr(lib, 'get_material_expression_output_names') else 'return'
    put = lambda e, out, p: lib.connect_material_property(e, out, p)
    assert put(c, first_out, P.MP_BASE_COLOR) and put(c, 'Nor', P.MP_NORMAL) and put(mask(m, c, 'r', 'Arh'), '', P.MP_AMBIENT_OCCLUSION) and put(mask(m, c, 'g', 'Arh'), '', P.MP_ROUGHNESS) and put(mask(m, c, 'b', 'Arh'), '', P.MP_METALLIC)
    assert put(node(m, u.MaterialExpressionConstant, r=.35), '', P.MP_SPECULAR)
    lib.recompile_material(m); eal.save_loaded_asset(m, False); u.log_warning(f'WWS the skin: {lib.get_num_material_expressions(m)} nodes'); return m


def pictures_of(m):
    """colour, normals, (occlusion, roughness, metal) of a glTF model's material, and its numbers"""
    pic = {}
    for p in lib.get_texture_parameter_names(m):
        t = lib.get_material_instance_texture_parameter_value(m, p) if isinstance(m, u.MaterialInstanceConstant) else lib.get_material_default_texture_parameter_value(m, p)
        if t and t.get_path_name().startswith('/Game/'): pic[str(p).lower().replace(' ', '')] = t
    pick = lambda *words: next((t for w in words for n, t in pic.items() if w in n), None)
    num = {str(p).lower().replace(' ', ''): lib.get_material_instance_scalar_parameter_value(m, p) for p in lib.get_scalar_parameter_names(m)} if isinstance(m, u.MaterialInstanceConstant) else {}
    tone = next((lib.get_material_instance_vector_parameter_value(m, p) for p in lib.get_vector_parameter_names(m) if 'basecolor' in str(p).lower().replace(' ', '') and 'factor' in str(p).lower()), None) if isinstance(m, u.MaterialInstanceConstant) else None
    return pick('basecolor', 'diffuse', 'albedo'), pick('normal'), pick('metallicrough', 'roughness', 'occlusion'), pick('occlusion'), num, tone, sorted(pic)
def cut_out(m):   # leaves and the like: what is not solid
    while isinstance(m, u.MaterialInstanceConstant):
        o = m.get_editor_property('base_property_overrides')
        if o.get_editor_property('override_blend_mode'): return o.get_editor_property('blend_mode') != u.BlendMode.BLEND_OPAQUE
        m = m.get_editor_property('parent')
    return bool(m) and m.get_editor_property('blend_mode') != u.BlendMode.BLEND_OPAQUE
def dress(mesh, foot, moss, detail, done):
    bed = any(f'/GX_{k}' in mesh.get_path_name() for k in BED)
    n = 0
    for i, slot in enumerate(mesh.static_materials):
        old = slot.material_interface
        if not old: continue
        path = old.get_path_name().split('.')[0]
        if path.endswith('_Stone'): path = path.removesuffix('_Stone'); old = u.load_asset(path); assert old, path
        if cut_out(old): u.log_warning(f'WWS {path}: cut out, left as it is'); continue
        if path not in done:
            c, nor, arm, occ, num, tone, names = pictures_of(old)
            if not c: u.log_warning(f'WWS {path}: no picture in {names}, left as it is'); done[path] = None; continue
            for t in (c, nor, arm):
                if t and t.get_editor_property('virtual_texture_streaming'): t.set_editor_property('virtual_texture_streaming', False); eal.save_loaded_asset(t, False)
            flat, white = u.load_asset('/Engine/EngineMaterials/DefaultNormal'), u.load_asset('/Engine/EngineResources/WhiteSquareTexture')
            done[path] = dict(pics=(c, nor or flat, arm or white), rough=next((v for k, v in num.items() if 'roughnessfactor' in k), 1.) if arm else .85, shade=1. if arm and occ == arm else 0., tone=tone, names=names)
        d = done[path]
        if not d: continue
        to = f'{path}_Stone'; x = u.load_asset(to) if eal.does_asset_exist(to) else tools.create_asset(to.rsplit('/', 1)[1], to.rsplit('/', 1)[0], u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); assert x, to
        lib.set_material_instance_parent(x, SKIN)
        for name, t in zip(('Colour', 'Normals', 'Arm'), d['pics']): lib.set_material_instance_texture_parameter_value(x, name, t)
        for name, v in (('Foot', foot), ('Moss', moss), ('Detail', detail), ('Bed', bed), ('Rough', d['rough']), ('Shade', d['shade'])): lib.set_material_instance_scalar_parameter_value(x, name, float(v))
        if d['tone']: lib.set_material_instance_vector_parameter_value(x, 'Tint', d['tone'])
        lib.update_material_instance(x); eal.save_loaded_asset(x, False); mesh.set_material(i, x); n += 1
    if n: eal.save_loaded_asset(mesh, False)
    return n


if __name__ == '__main__':
    reg = u.AssetRegistryHelpers.get_asset_registry(); models = []
    for root, table, strip in (('/Game/Props', PROPS, 0), ('/Game/Genesis/Found', FOUND, 3)):
        for d in reg.get_assets_by_path(root, recursive=True):
            if str(d.asset_class_path.asset_name) != 'StaticMesh': continue
            folder = str(d.package_name)[len(root) + 1:].split('/')[0][strip:]; how = next((v for k, v in table.items() if folder.startswith(k)), None)
            if how: models.append((d.get_asset(), how))
    assert models, 'no rocks at all'
    known = {}
    for mesh, _ in models:   # any one with all three pictures, so that the readers of the skin fit
        old = mesh.static_materials[0].material_interface; path = old.get_path_name().split('.')[0].removesuffix('_Stone'); p = pictures_of(u.load_asset(path))
        if all(p[:3]): break
    else: raise AssertionError('none has all three pictures')
    u.log_warning(f'WWS the readers fit {path}: {p[6]}'); SKIN = look(p[:3])
    if '-wwstonelook' not in u.SystemLibrary.get_command_line().lower():
        n = sum(dress(mesh, *how, known) for mesh, how in models)
        u.log_warning(f'WWS {n} slots of {len(models)} models wear it; pictures by name: {sorted({x for d in known.values() if d for x in d["names"]})}')
