"""Reads only, changes and saves nothing: which of the engine's own tools for building Niagara systems a Python script can reach in this editor.
  UnrealEditor-Cmd Wildworks.uproject /Engine/Maps/Entry -ExecutePythonScript=<repo>/Tools/niagara_probe.py -unattended -RenderOffscreen -nosound"""
import unreal as u
for name in sorted(n for n in dir(u) if 'Niagara' in n and any(k in n for k in ('Edit', 'Tool', 'Factory', 'Ext'))):
    u.log_warning(f"WW niagara {name}: {', '.join(k for k in vars(getattr(u, name)) if not k.startswith('_'))[:600]}")
found = [str(a.package_name) for a in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_path('/Niagara', recursive=True) if str(a.asset_class_path.asset_name) in ('NiagaraSystem', 'NiagaraEmitter')]
u.log_warning(f'WW niagara {len(found)} systems and emitters come with the engine')
for path in sorted(found): u.log_warning(f'WW niagara asset {path}')
