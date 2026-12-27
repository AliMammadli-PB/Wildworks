"""What is built, led, cut, planned and taken down, without Unreal: the functions of the game word for word (Tools/pack/pack.py cuts them out), over a stand-in of the world that says
"fits" or "does not fit" as it likes. A builder who knows no better does all of it at random. What a building or a belt cost comes back when it goes, what rides on a belt is never lost,
and a click that is refused has changed nothing: lines_test.cpp says what is asked. Tools/quick.py calls it (python Tools/quick.py lines). It wants clang++ or g++, like the rules."""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / 'Source/Wildworks'
sys.path[:0] = [str(HERE.parent / 'rules'), str(HERE.parent / 'pack')]
from rules import catalogue
from pack import cut
CUT = {   # file: the functions taken from it, in the order they are needed
    'GenesisStory.cpp': 'PackRoom Carried SlotsOf PackUsed RoomFor Fits TooMuch FitsAll NoRoom Stow',
    'GenesisBelt.cpp': 'Gate Doors FreeGate',
    'GenesisBuild.cpp': 'WallPiece Pitched AddUnit AddLink NearChests Has Pay AfterBuilt PlaceLink SetBend MayJoin TieFrom TieOver TieReaches TieFeeds TieClear TurnWheels Place Remove EraseLink DropLink DropEnds Join EndOpen PlaceCut',
    'GenesisSite.cpp': 'AddSite PieceOf Bears DraftOrNot PlotFeed PlotDone PlotDrop PlansLack',
    'GenesisCoop.cpp': 'DropUnit',
    'GenesisWreck.cpp': 'GXSameDoom GXDoomedLink WreckAt WreckGives TakesBack WreckNow',
}

if __name__ == '__main__':
    build = shutil.which('clang++') or shutil.which('g++')
    if not build: print('left out: neither clang++ nor g++ is here'); sys.exit(77) # Tools/quick.py says so and does not call it good
    out = []
    for file, names in CUT.items():
        text = (SOURCE / file).read_text(encoding='utf-8')
        out.append(f'// ---- {file}\n' + '\n'.join(re.findall(r'^#define (?:GX|SAY)\(.*', text, re.M)))
        out += [cut(text, name, file) for name in names.split()] + ['#undef GX\n#undef SAY']
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / 'catalog.txt').write_text(catalogue(), encoding='utf-8')
        (Path(folder) / 'cut.inl').write_text('\n'.join(out).replace(',TInlineAllocator<3>', ''), encoding='utf-8')
        files = [HERE / 'lines_test.cpp'] + [SOURCE / f for f in ('GenesisWorld.cpp', 'GenesisFuel.cpp', 'WWInventoryComponent.cpp')]
        extra = [a for a in sys.argv[1:] if a.startswith('-')]
        subprocess.run([build, '-std=c++20', '-O1', '-g', *extra, f'-I{folder}', f'-I{HERE}', f"-I{HERE.parent / 'rules/ue'}", f'-I{SOURCE}', *map(str, files), '-o', folder + '/lines'], check=True)
        sys.exit(subprocess.run([folder + '/lines', folder + '/catalog.txt', *(a for a in sys.argv[1:] if not a.startswith('-'))]).returncode)
