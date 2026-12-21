"""Takes every cliff, rock, boulder and stone mesh out of the Electric Dreams forest map: whole actors, the rock parts of
mixed assemblies, and the rock instances PCG scattered. Rocky ground patches stay, they are soil. Safe to run again.
Close the game first: it locks the map's actor files and the save fails.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<this file> -unattended -RenderOffscreen"""
import collections, re
import unreal as u
ROCK = re.compile(r'Cliff|Rock|Boulder|Stone|Pebble|Slab|Shelf|Quarry|Ridge', re.I)
GROUND = re.compile(r'Ground|Path|BeachSand|Embankment|Terrain|RiverBed', re.I)
rock = lambda m: bool(m) and bool(ROCK.search(m.get_name())) and not GROUND.search(m.get_name())
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Levels/ElectricDreams_Env')
guids = [d.guid for d in u.WorldPartitionBlueprintLibrary.get_actor_descs()]
for i in range(0, len(guids), 1000):   # nothing of a World Partition map is loaded until asked for
    try: u.WorldPartitionBlueprintLibrary.pin_actors(guids[i:i + 1000])
    except Exception as e: u.log_warning(f'WWR pin: {str(e)[:200]}')
sub = u.get_editor_subsystem(u.EditorActorSubsystem)
acts = sub.get_all_level_actors()
u.log_warning(f'WWR {len(guids)} actors in the map, {len(acts)} loaded')
doomed, n = [], collections.Counter()
for a in acts:
    comps = [c for c in a.get_components_by_class(u.StaticMeshComponent) if c.static_mesh]
    hit = [c for c in comps if rock(c.static_mesh)]
    if not hit: continue
    if len(hit) == len(comps) and isinstance(a, (u.StaticMeshActor, u.PackedLevelActor)):
        doomed.append(a); n['actors removed whole'] += 1; continue
    a.modify()
    for c in hit:
        c.modify()
        if isinstance(c, u.InstancedStaticMeshComponent):
            n['instances cleared'] += c.get_instance_count(); c.clear_instances()
        c.set_static_mesh(None); c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION); c.set_visibility(False)
        n['components emptied'] += 1
    n['actors stripped of rock parts'] += 1
for i in range(0, len(doomed), 400): sub.destroy_actors(doomed[i:i + 400])
left = sum(1 for a in sub.get_all_level_actors() for c in a.get_components_by_class(u.StaticMeshComponent) if rock(c.static_mesh))
ok = u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
u.log_warning(f'WWR {dict(n)}; rock meshes left {left}; saved {ok}; actors now {len(u.WorldPartitionBlueprintLibrary.get_actor_descs())}')
