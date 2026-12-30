"""Every check that needs neither Unreal nor a window, all at once, in about a minute:
    python Tools/quick.py            all of them
    python Tools/quick.py chess      only those with this in their name
    sudo python3 Tools/quick.py games   two, three and four games over the real server (Tools/two): two minutes, only when it is asked for by name, on Linux as root
The rules of the factory (UGenesisSave::Test over a stand-in for the engine), what the player does with pack, chests, kiln and craft at random, the same of building, planning, leading belts and taking down, the rules of chess (perft), dominoes and cards, their tables played through a frame at a time, the robot's arm, the two friends' first half hour, the plan of the mine, the way through all that is learned,
the texts in three languages, the co-op server, and that no secret and no licence row is missing. Needs a C++20 compiler: g++, clang++, or Visual Studio 2022.
.github/workflows/check.yml runs the same at every push. What needs the game itself is Tools/check.ps1."""
import concurrent.futures, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'Source/Wildworks'
OUT = Path(tempfile.mkdtemp(prefix='ww-quick-'))
PROGRAMS = {   # name: what it is built from, what it is started with, what it must say (its exit code must be 0 as well)
    'chess rules': (['Tools/chess/chess_test.cpp', 'ChessBrain.cpp', 'ChessMaster.cpp'], ['rules'], ''),
    'chess table': (['Tools/chess/table_test.cpp', 'ChessTable.cpp', 'ChessBrain.cpp'], [], ''),
    'chess pair': (['Tools/chess/pair_test.cpp', 'ChessTable.cpp', 'ChessBrain.cpp'], [], 'PAIR: PASS'),
    'chess arm': (['Tools/chess/arm_test.cpp'], [], ''),
    'domino rules': (['Tools/domino/domino_test.cpp', 'DominoGame.cpp'], ['200', 'x'], ''),
    'domino table': (['Tools/domino/table_test.cpp', 'DominoTable.cpp', 'DominoGame.cpp'], [], ''),
    'domino net': (['Tools/domino/net_test.cpp', 'DominoNet.cpp', 'DominoGame.cpp'], [], ''),
    'card rules': (['Tools/cards/card_test.cpp', 'CardGame.cpp'], [], ''),
    'friends': (['Tools/friends_test.cpp'], [], ''),
    'fuel': (['Tools/fuel_test.cpp'], [], ''),
}
SCRIPTS = {'texts': 'Tools/check_text.py', 'mine': 'Tools/mine_check.py', 'learning': 'Tools/learn_check.py', 'rules': 'Tools/rules/rules.py', 'pack': 'Tools/pack/pack.py', 'lines': 'Tools/lines/lines.py', 'co-op server': 'Server/test_line.py'}
LEFT_OUT = 77   # what a script ends with that could not run here: neither good nor bad, and it is said so


def compiler():
    """What builds one program: (sources, exe) -> command."""
    for name in ('g++', 'clang++'):
        if shutil.which(name):
            return lambda files, exe: [name, '-std=c++20', '-O2', f'-I{SRC}', *map(str, files), '-o', str(exe), '-pthread'], None
    for root in (os.environ.get('ProgramFiles(x86)', ''), os.environ.get('ProgramFiles', '')):
        for kind in ('BuildTools', 'Community', 'Professional', 'Enterprise'):
            bat = Path(root) / 'Microsoft Visual Studio/2022' / kind / 'VC/Auxiliary/Build/vcvars64.bat'
            if root and bat.is_file():
                said = subprocess.run(f'"{bat}" >nul && set', shell=True, capture_output=True, text=True, errors='replace').stdout
                env = dict(l.split('=', 1) for l in said.splitlines() if '=' in l)
                cl = shutil.which('cl', path=env.get('PATH') or env.get('Path'))
                return lambda files, exe: [cl, '/nologo', '/std:c++20', '/O2', '/EHsc', '/utf-8', '/D_USE_MATH_DEFINES', f'/I{SRC}', f'/Fo{exe.parent}\\', *map(str, files), f'/Fe:{exe}'], env
    sys.exit('no C++ compiler: install g++, clang++ or the Visual Studio 2022 C++ tools')


def program(name, build, env):
    files, args, must = PROGRAMS[name]
    folder = OUT / name.replace(' ', '-'); folder.mkdir()
    exe = folder / 'test.exe'
    p = subprocess.run(build([ROOT / f if '/' in f else SRC / f for f in files], exe), capture_output=True, text=True, errors='replace', env=env, cwd=folder)
    if p.returncode:
        return False, 'does not compile\n' + (p.stdout + p.stderr)[-1500:]
    p = subprocess.run([str(exe), *args], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300, stdin=subprocess.DEVNULL)
    said = (p.stdout + p.stderr).strip()
    return p.returncode == 0 and 'WRONG' not in said and must in said, said


def script(name):
    p = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / SCRIPTS[name])], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300, cwd=ROOT)
    return None if p.returncode == LEFT_OUT else p.returncode == 0, (p.stdout + p.stderr).strip()


def games():
    """The game's own co-op code as programs of their own, each with a network of its own."""
    if not sys.platform.startswith('linux') or os.geteuid():
        return None, 'left out: Linux, as root'
    said = ''
    for step in (['build.py', OUT / 'games'], ['two.py', OUT / 'games']):
        p = subprocess.run([sys.executable, str(ROOT / 'Tools/two' / step[0]), str(step[1])], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
        said = (p.stdout + p.stderr).strip()
        if p.returncode: return False, said
    return True, said


def secrets():
    """Nothing in the repository looks like a key, a token or a password."""
    looks = re.compile(rb'-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{32,}|AKIA[0-9A-Z]{16}|xox[bap]-[A-Za-z0-9-]{20,}')
    kinds = {'.cpp', '.h', '.c', '.cs', '.py', '.ps1', '.sh', '.bat', '.md', '.txt', '.ini', '.json', '.yml', '.conf', '.service', '.uproject', '.uplugin'}
    files = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard'], capture_output=True, text=True, encoding='utf-8', cwd=ROOT).stdout.splitlines()
    found = []
    for f in files:
        p = ROOT / f
        if p.suffix in kinds and p != Path(__file__).resolve() and p.is_file() and p.stat().st_size < 4 << 20:
            for m in looks.finditer(p.read_bytes()):
                found.append(f'{f}: {m[0][:12].decode()}...')
    return not found, '\n'.join(found) or f'{len(files)} files, none'


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ''
    build, env = compiler() if any(only in n for n in PROGRAMS) else (None, None)
    tasks = {n: (lambda n=n: program(n, build, env)) for n in PROGRAMS} | {n: (lambda n=n: script(n)) for n in SCRIPTS} | {'secrets': secrets}
    if only and only in 'games': tasks['games'] = games
    bad, left, start = 0, 0, time.time()
    with concurrent.futures.ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        jobs = {pool.submit(t): n for n, t in tasks.items() if only in n}
        for job in concurrent.futures.as_completed(jobs):
            try:
                ok, said = job.result()
            except Exception as e:
                ok, said = False, repr(e)
            left += ok is None
            bad += ok is not None and not ok
            last = said.splitlines()[-1] if said else ''
            print(f"{'left' if ok is None else 'ok  ' if ok else 'FAIL'} {jobs[job]:14} {last[:150]}", flush=True)
            if ok is False:
                print('\n'.join('     ' + l for l in said.splitlines()[-25:]), flush=True)
    shutil.rmtree(OUT, ignore_errors=True)
    print(f"{f'{bad} FAILED' if bad else 'NOTHING HAS THAT IN ITS NAME' if not jobs else f'ALL OK BUT {left} LEFT OUT' if left else 'ALL OK'} in {time.time() - start:.0f} s")
    sys.exit(bool(bad) or not jobs)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
