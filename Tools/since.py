"""With -wwsince=<commit> on the editor's command line an import script brings in only the files of Art that have changed since that commit:
the thousands of others would come out the same and be written, kept and sent anew. make_world.ps1 -Since <commit> passes it on."""
import re, subprocess
import unreal as u
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
_at = re.search(r'-wwsince=([^\s"]+)', u.SystemLibrary.get_command_line())
_new = None if not _at else set(subprocess.run(['git', 'diff', '--name-only', _at[1], '--', 'Art'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split('\n'))
if _new is not None: u.log_warning(f'WW only what changed since {_at[1]}: {len(_new) - 1} files')
_stale = ROOT / 'Saved/stale.txt'   # what stale.py has taken away has to come in again, however long it is unchanged
if _new is not None and _stale.is_file(): _new |= set(_stale.read_text(encoding='utf-8').split('\n')) - {''}
def due(f):
    return _new is None or Path(f).resolve().relative_to(ROOT).as_posix() in _new
