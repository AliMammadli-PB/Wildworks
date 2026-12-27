"""Puts the glass of the wrecked plane into the map that is there: GX_PlaneHullPanes on the very place of GX_PlaneHull. Until build 20 it was part of the hull, and Nanite does not draw what one sees through.
Before it: Tools/found_import.py (GX_PlaneHull, GX_PlaneHullPanes). A new map from Tools/island_build.py has the glass already. May be run again: it then changes nothing.
It writes: Maps/Island.
UnrealEditor-Cmd Wildworks.uproject -ExecutePythonScript=<full path, forward slashes>/Tools/plane_panes.py -unattended -RenderOffscreen -AllowCommandletRendering"""
import unreal as u
say = lambda t: u.log_warning(f'WWI {t}')
at = '/Game/Genesis/Found/GX_{0}/StaticMeshes/GX_{0}'.format; hull, glass = (u.load_asset(at(n)) for n in ('PlaneHull', 'PlaneHullPanes')); assert hull and glass, 'found_import.py first'
sms = u.get_editor_subsystem(u.StaticMeshEditorSubsystem); see = lambda m: [s.material_interface.get_name() for s in m.static_materials if s.material_interface and s.material_interface.get_blend_mode() not in (u.BlendMode.BLEND_OPAQUE, u.BlendMode.BLEND_MASKED)]
assert not see(hull), f'the hull still holds {see(hull)}: the old GX_PlaneHull, import it again'
assert see(glass) and not sms.get_nanite_settings(glass).enabled, 'the glass is not see-through, or it is on Nanite'
les, acts = u.get_editor_subsystem(u.LevelEditorSubsystem), u.get_editor_subsystem(u.EditorActorSubsystem); assert les.load_level('/Game/Maps/Island')
def those(mesh): return [a for a in acts.get_all_level_actors() if isinstance(a, u.StaticMeshActor) and a.static_mesh_component.static_mesh == mesh]
body, there = those(hull), those(glass); assert len(body) == 1, f'{len(body)} hulls on the map'
if there: say(f'the glass is on the map already, {len(there)} time(s)')
else:
    b = body[0]; a = acts.spawn_actor_from_object(glass, b.get_actor_location(), b.get_actor_rotation()); assert a, 'not placed'
    a.set_actor_scale3d(b.get_actor_scale3d()); a.set_actor_label('PlaneHullPanes'); a.tags = b.tags; a.set_folder_path(b.get_folder_path()); a.static_mesh_component.set_mobility(u.ComponentMobility.STATIC)
    assert les.save_current_level(), 'the map was not saved'; say(f'the glass of the plane stands at {a.get_actor_location()}, turned {a.get_actor_rotation()}; map saved')
