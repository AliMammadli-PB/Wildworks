import unreal as u
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'Art/genesis/mining'
for f in [src/'TrailHammer.gltf',*src.glob('*.wav')]:
 t=u.AssetImportTask()
 t.filename=str(f)
 t.destination_path='/Game/Audio' if f.suffix=='.wav' else '/Game/Genesis/Mining'
 t.automated=t.replace_existing=t.save=True
 u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
 u.log_warning('MINING '+str(t.imported_object_paths))

# Interchange preserves old materials on reimport. Refresh our own five alloy slots.
import json
lib=u.MaterialEditingLibrary
for mat in json.loads((src/'TrailHammer.gltf').read_text())['materials']:
 name=mat['name']
 assert name.startswith('TH_Alloy_')
 m=u.load_asset('/Game/Genesis/Mining/TrailHammer/Materials/'+name)
 p=mat['pbrMetallicRoughness']
 assert isinstance(m,u.MaterialInstanceConstant)
 assert lib.set_material_instance_vector_parameter_value(m,'BaseColorFactor',u.LinearColor(*p['baseColorFactor']))
 lib.set_material_instance_scalar_parameter_value(m,'MetallicFactor',p['metallicFactor'])
 lib.set_material_instance_scalar_parameter_value(m,'RoughnessFactor',p['roughnessFactor'])
 lib.update_material_instance(m)
 u.EditorAssetLibrary.save_loaded_asset(m,False)
