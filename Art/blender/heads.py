"""Where the cable to the pole is tied on each large machine, in the game's axes.   blender -b -P Art/blender/heads.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.argv = sys.argv[:1] + ['--', 'none']
import risers, bigdrill, bigmake; risers.todo.update(bigmake.pieces)
for n in ('FuelGenBig', 'CoalGenBig', 'FusionBig', 'BioGenBig', 'PressNew', 'SmelterBig', 'AssemblerBig', 'MinerBig', *bigmake.pieces):
    bigdrill.HEADS.clear(); _, tree = risers.scene(n); x, y, z = bigdrill.HEADS[0]; ok = risers.ways(tree, risers.Vector((x, y, z + 3))); print('HEAD', n, (x, -y, z), sum(ok), 'of', len(ok), 'ways free; shut:', [(-10 * k) % 360 for k, v in enumerate(ok) if not v], flush=True)
