"""Takes the fine relief drawn with Material Maker (Tools/detail_maps.py, Art/detail/*.png) into the project, and lays the soil's into the vale's own ground.
What a scan has no pixels for when the eye is half a metre away: 4K shows a quarter of a millimetre there, the scans have one to two. It is drawn near the eye only and fades out by five and a half metres.
  D_rock   Tools/stone.py lays it on every rock, Tools/leaf_skins.py on the found trees' trunks      D_soil   laid here
  D_cliff, D_cliff_far  a scan of 2 m, and the same without its large cracks for the farther eye: Tools/stone.py lays it on the shore's cliffs, whose own scan has 67 pixels to the metre
The vale's ground is not built anew: into M_ValeOnIsland and M_PlainsGround, as they are saved, three nodes are set between what they have and what they give.
Its surfaces, its grass and its map stay as they are. Running it again renews them.
UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/detail_import.py -unattended -RenderOffscreen -nosound
  -wwnofine   takes the soil's relief out of the ground again
Look for "WWF" in the log; "WWF BAD" is a fault."""
import unreal as u
from pathlib import Path
lib, eal = u.MaterialEditingLibrary, u.EditorAssetLibrary
DEST, ART = '/Game/Genesis/Detail', Path(__file__).resolve().parents[1] / 'Art/detail'
KIND, P = u.CustomMaterialOutputType, u.MaterialProperty
SOIL = 60.   # cm one picture covers, as in detail_maps.py
MARK = 'WWF fine'

def picture(name, again=False):
    """red, green: the normal, its green down the picture; blue: the height about .5; alpha: how rough about .5"""
    at = f'{DEST}/D_{name}'
    if again or not eal.does_asset_exist(at):
        t = u.AssetImportTask(); t.filename = str(ART / f'{name}.png'); t.destination_path = DEST; t.destination_name = f'D_{name}'; t.automated = t.replace_existing = True; t.save = False
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); a = u.load_asset(at); assert a, f'{ART / name}.png did not come in'
        for k, v in dict(srgb=False, compression_settings=u.TextureCompressionSettings.TC_BC7, compression_no_alpha=False, virtual_texture_streaming=False, address_x=u.TextureAddress.TA_WRAP, address_y=u.TextureAddress.TA_WRAP).items(): a.set_editor_property(k, v)
        eal.save_loaded_asset(a, False); u.log_warning(f'WWF {at}: {a.blueprint_get_size_x()} x {a.blueprint_get_size_y()}')
    return u.load_asset(at)

def node(m, kind, x, y, **kw):
    e = lib.create_material_expression(m, getattr(u, 'MaterialExpression' + kind), x, y); assert e, kind
    for k, v in kw.items(): e.set_editor_property(k, v)
    return e
def code(m, text, kind, names, x, y, desc=''):
    c = node(m, 'Custom', x, y, code=text, output_type=kind); ins = []
    for n in names: i = u.CustomInput(); i.set_editor_property('input_name', n); ins.append(i)
    c.set_editor_property('inputs', ins); c.set_editor_property('desc', desc); return c
def wire(a, out, b, into): assert lib.connect_material_expressions(a, out, b, into), f'{a.get_name()}.{out} -> {b.get_name()}.{into}'

# W: 1 at the feet, 0 five and a half metres off, on a steep slope (it is laid on from straight above), in standing water and past the vale's square, where the island's ground has a fine layer of its own
SOIL_AT = '''float w=saturate(1.3-Depth/420)*smoothstep(.45,.75,N.z)*(1-smoothstep(25000,28000,max(abs(P.x-6000),abs(P.y-12000))));
[branch] if(w<.01) return float4(0,0,.5,.5);
float2 at=P.xy/%.1f; float4 d=F.SampleGrad(FSampler,at,DX.xy/%.1f,DY.xy/%.1f);
return float4((d.rg*2-1)*w, .5+(d.ba-.5)*w);''' % ((SOIL,) * 3)
LAYS = {P.MP_BASE_COLOR: ('return A*(1+(D.z-.5)*.4);', KIND.CMOT_FLOAT3), P.MP_NORMAL: ('return normalize(float3(A.xy+D.xy*.23*smoothstep(.12,.3,R),max(A.z,.05)));', KIND.CMOT_FLOAT3), P.MP_ROUGHNESS: ('return saturate(A+(D.w-.5)*.27*smoothstep(.12,.3,A));', KIND.CMOT_FLOAT1)}

def lay(path, out=False):
    m = u.load_asset(path); assert m, path
    was = {}
    for p in LAYS:
        a, pin = lib.get_material_property_input_node(m, p), lib.get_material_property_input_node_output_name(m, p)
        if not a: u.log_error(f'WWF BAD {path} has nothing at {p}, left as it was'); return False
        if str(a.get_editor_property('desc')).startswith(MARK):   # ours, from an earlier run: what is under it
            ins, names = lib.get_inputs_for_material_expression(m, a), [str(n) for n in lib.get_material_expression_input_names(a)]
            a, pin = ins[names.index('A')], str(a.get_editor_property('desc'))[len(MARK) + 1:]
        assert a, f'{path}: nothing under our own node at {p}'
        was[p] = (a, str(pin))
    if out:
        for p, (a, pin) in was.items(): assert lib.connect_material_property(a, pin, p)
    else:
        where = node(m, 'WorldPosition', -900, 5000); here = node(m, 'TruncateLWC', -700, 5000) if hasattr(u, 'MaterialExpressionTruncateLWC') else code(m, 'return WSDemote(W);', KIND.CMOT_FLOAT3, ['W'], -700, 5000)
        wire(where, '', here, '' if hasattr(u, 'MaterialExpressionTruncateLWC') else 'W')
        dx, dy = node(m, 'DDX', -500, 5100), node(m, 'DDY', -500, 5200); wire(here, '', dx, ''); wire(here, '', dy, '')
        d = code(m, SOIL_AT, KIND.CMOT_FLOAT4, ['P', 'N', 'DX', 'DY', 'Depth', 'F'], -200, 5000)
        for a, n in ((here, 'P'), (node(m, 'VertexNormalWS', -500, 5300), 'N'), (dx, 'DX'), (dy, 'DY'), (node(m, 'PixelDepth', -500, 5400), 'Depth'), (node(m, 'TextureObject', -500, 5500, texture=picture('soil'), sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR), 'F')): wire(a, '', d, n)
        for k, (p, (text, kind)) in enumerate(LAYS.items()):
            a, pin = was[p]; c = code(m, text, kind, ['A', 'D'] + (['R'] if p == P.MP_NORMAL else []), 200, 5000 + 200 * k, f'{MARK} {pin}'); wire(a, pin, c, 'A'); wire(d, '', c, 'D')
            if p == P.MP_NORMAL: wire(*was[P.MP_ROUGHNESS], c, 'R')
            assert lib.connect_material_property(c, '', p), str(p)
    errors = lib.recompile_material(m)
    for e in errors or (): u.log_error(f'WWF BAD {path}: {e}')
    if errors: return False   # not saved: the ground stays as it was
    eal.save_loaded_asset(m, False); u.log_warning(f'WWF {path}: the fine soil is {"out" if out else "in"}, {lib.get_num_material_expressions(m)} nodes'); return True

if __name__ == '__main__':
    out = '-wwnofine' in u.SystemLibrary.get_command_line().lower()
    if not out:
        for n in ('rock', 'soil', 'cliff', 'cliff_far'): picture(n, True)
    for path in ('/Game/Genesis/Plains/M_ValeOnIsland', '/Game/Genesis/Plains/M_PlainsGround'):
        if eal.does_asset_exist(path): lay(path, out)
        else: u.log_warning(f'WWF {path} is not here')
