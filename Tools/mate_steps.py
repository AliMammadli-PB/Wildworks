"""The friend's body from further off, made by hand (Art/genesis/people/GX_Mate_LOD1.glb and _LOD2.glb) in place of the two lighter ones that people_import.py let the engine make.
Run it after people_import.py. If anything is not as it should be, nothing is saved: the engine's own lighter ones stay, and the log says why ("WW steps BAD").
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/mate_steps.py -unattended -RenderOffscreen -nosound"""
import json, struct, time
import unreal as u
from pathlib import Path
SRC, AT = Path(__file__).resolve().parents[1] / 'Art/genesis/people', '/Game/Genesis/People/GX_Mate'
skel, eal, LONGEST = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem), u.EditorAssetLibrary, 600   # seconds for one of them
MADE = {1: 'GX_Mate_LOD1.glb', 2: 'GX_Mate_LOD2.glb'}

def corners_in(f):   # what the file itself says, so that a new issue of the body needs no change here
    b = f.read_bytes(); j = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
    return sum(j['accessors'][p['attributes']['POSITION']]['count'] for m in j['meshes'] for p in m['primitives'])

def bring(mesh, slots):   # one try at both; each yield gives the editor a frame: the import goes on in them
    for i, name in MADE.items():
        f = SRC / name; assert f.exists() and f.stat().st_size > 1e6, f'{name} is missing or only a pointer: git lfs pull'
        job, since = skel.import_lod_from_file(mesh, i, str(f)), time.time(); assert job, f'{name}: not begun'
        while not job.get_editor_property('is_complete'):
            assert time.time() - since < LONGEST, f'{name}: not done after {LONGEST} s'
            yield
        assert not job.get_editor_property('error'), f'{name}: {job.get_editor_property("error")}'
    for _ in range(5): yield   # the second one builds the whole body again: both are looked at after that
    for i, name in MADE.items():
        corners = corners_in(SRC / name)
        worn = mesh.get_editor_property('materials'); assert len(worn) == slots, f'{name} brought {len(worn) - slots} paints of its own'
        on = [skel.get_lod_material_slot(mesh, i, s) for s in range(skel.get_num_sections(mesh, i))]
        assert on and all(0 <= s < slots for s in on) and len(set(on)) == len(on), f'{name}: its parts are on slots {on}'
        n = skel.get_num_verts(mesh, i); assert corners * .8 < n < corners * 1.25, f'{name}: {n} corners, the file has {corners}'
        u.log_warning(f'WW steps: {name} is step {i}, {n} corners, on {[str(worn[s].get_editor_property("material_interface").get_name()) for s in on]}')

def whole(mesh):   # people_import.py lets the engine thin steps 1 and 2 out of step 0, and it did so again over what had been imported: these two are taken as they are
    how = mesh.get_editor_property('lod_settings'); assert how, 'no settings for the steps: people_import.py first'
    groups = list(how.get_editor_property('lod_groups'))
    for i in MADE:
        o = groups[i].get_editor_property('reduction_settings')
        o.set_editor_property('num_of_triangles_percentage', 1.0); o.set_editor_property('num_of_vert_percentage', 1.0); o.set_editor_property('base_lod', i)
        groups[i].set_editor_property('reduction_settings', o)
    how.set_editor_property('lod_groups', groups); mesh.set_editor_property('lod_settings', how)

def loose(mesh): mesh.set_editor_property('lod_settings', None)   # the sizes at which they change stay written in the body itself

def work():
    mesh = u.load_asset(AT); assert mesh, f'{AT} is not there: people_import.py first'
    slots = len(mesh.get_editor_property('materials')); assert skel.get_lod_count(mesh) >= 3, 'no lighter ones to replace: people_import.py first'
    for way in (whole, loose):
        try: way(mesh); yield from bring(mesh, slots); break
        except Exception as e:
            u.log_warning(f'WW steps, {way.__name__}: {e}')
            if way is loose: raise
    how = mesh.get_editor_property('lod_settings')
    if how: eal.save_loaded_asset(how, False)
    eal.save_loaded_asset(mesh, False); u.log_warning(f'WW steps: done, saved ({way.__name__}), corners {[skel.get_num_verts(mesh, i) for i in range(skel.get_lod_count(mesh))]}')

going, handle = work(), None
def frame(_):
    try: next(going); return
    except StopIteration: pass
    except Exception as e: u.log_warning(f'WW steps BAD, nothing saved: {e}')   # no error: the build goes on with the engine's own
    u.unregister_slate_post_tick_callback(handle); u.EditorPythonScripting.set_keep_python_script_alive(False)
u.EditorPythonScripting.set_keep_python_script_alive(True)   # the editor stays open until the last frame above
handle = u.register_slate_post_tick_callback(frame)
