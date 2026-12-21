"""Prints what the fir trees are made of: bounds, material slots, the textures each material reads. For looking, changes nothing."""
import unreal as u
for n in ('SM_Fir_A', 'SM_Fir_B', 'SM_Fir_C'):
    m = u.load_asset(f'/Game/Props/fir_tree_01/StaticMeshes/{n}')
    b = m.get_bounding_box()
    u.log_warning(f'WWT {n} z {b.min.z:.0f}..{b.max.z:.0f} xy {b.min.x:.0f}..{b.max.x:.0f} lods {m.get_num_lods()} tris {m.get_num_triangles(0)} nanite {m.get_editor_property("nanite_settings").enabled}')
    for i, s in enumerate(m.static_materials):
        mat = s.material_interface
        base = mat.get_base_material() if mat else None
        tex = [t.get_name() for t in u.MaterialEditingLibrary.get_used_textures(mat)] if mat else []
        u.log_warning(f'WWT   slot {i} {s.material_slot_name} {mat.get_path_name() if mat else None} base {base.get_name() if base else None} tex {tex}')
s = u.load_asset('/Game/Props/tree_stump_01/StaticMeshes/tree_stump_01'); b = s.get_bounding_box()
u.log_warning(f'WWT stump z {b.min.z:.0f}..{b.max.z:.0f} xy {b.min.x:.0f}..{b.max.x:.0f}')
