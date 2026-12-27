"""The rules of the factory without Unreal: writes the catalogue of Tools/genesis_catalog.py as a table, builds GenesisWorld.cpp and GenesisFuel.cpp over the small
stand-in for the engine in Tools/rules/ue, and runs UGenesisSave::Test. Tools/quick.py calls it (python Tools/quick.py rules). It wants clang++ or g++: with Visual Studio
alone it only says so, and there the same test runs in the game with -gxtest."""
import shutil, subprocess, sys, tempfile, types
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FILES = [HERE / 'rules_test.cpp'] + [ROOT / 'Source/Wildworks' / f for f in ('GenesisWorld.cpp', 'GenesisFuel.cpp', 'WWInventoryComponent.cpp')]
INCLUDE = [HERE / 'ue', ROOT / 'Source/Wildworks']


class Row(dict):
    def set_editor_properties(self, values): self.update(values)


def catalogue():
    """The rows genesis_catalog.py would put into the asset, in the same order."""
    kept = {}
    asset = types.SimpleNamespace(set_editor_property=lambda name, rows: kept.update({name: rows}))
    sys.modules['unreal'] = types.SimpleNamespace(WWStack=Row, GenesisDef=Row, load_asset=lambda path: asset,
        EditorAssetLibrary=types.SimpleNamespace(does_asset_exist=lambda path: True, save_loaded_asset=lambda *a: True))
    script = ROOT / 'Tools/genesis_catalog.py'
    try:
        exec(compile(script.read_text(encoding='utf-8'), str(script), 'exec'), {'__name__': 'catalogue', '__file__': str(script)})
    finally:
        del sys.modules['unreal']
    stacks = lambda s: ' '.join(f"{t['count']}*{t['item']}" for t in s)
    return '\n'.join('\t'.join(str(x) for x in (r['item'], r['title'], r['english'], r['turkish'], r['group'], stacks(r['cost']), r['requires'], r['power'], r['seconds'],
        r['era'], r['machine'], stacks(r['feed']), r['time'], r['gives'], r['page'])) for r in kept['entries'])


if __name__ == '__main__':
    build = shutil.which('clang++') or shutil.which('g++')
    if not build: print('left out: neither clang++ nor g++ is here'); sys.exit(77) # Tools/quick.py says so and does not call it good
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / 'catalog.txt').write_text(catalogue(), encoding='utf-8')
        subprocess.run([build, '-std=c++20', '-O1', '-g', *sys.argv[1:], *(f'-I{d}' for d in INCLUDE), *map(str, FILES), '-o', folder + '/rules'], check=True)
        sys.exit(subprocess.run([folder + '/rules', folder + '/catalog.txt']).returncode)
