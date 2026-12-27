"""The player's goods without Unreal: cuts what moves them (pack, chests, kiln, smelter, craft, meals, fires) word for word out of Source/Wildworks, builds it over the
stand-in of Tools/rules/ue and lets a hand that knows no better do all of it at random. Nothing may be lost, doubled or overfull on the way: pack_test.cpp says what is asked.
Tools/quick.py calls it (python Tools/quick.py pack). It wants clang++ or g++, like the rules."""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'Source/Wildworks'
sys.path.insert(0, str(HERE.parent / 'rules'))
from rules import catalogue
CUT = {   # file: the functions taken from it, in the order they are needed
    'GenesisStory.cpp': 'PackRoom Carried SlotsOf PackUsed PackSlots Provide RoomFor Fits TooMuch FitsAll NoRoom FitsMade Stow Unload SideGoals',
    'GenesisBuild.cpp': 'CanMake WhyNot NearChests Has Pay',
    'GenesisChest.cpp': 'ChestKeeps ChestSum ChestHere ChestMove ChestAll',
    'GenesisKiln.cpp': 'KilnKnows KilnMakes KilnRole KilnRefuses KilnLater KilnChoices KilnChosen KilnPick KilnUses KilnLies KilnMove SmelterMove SmelterLoad KilnLoad KilnTake KilnTest',
    'GenesisStove.cpp': 'GXStoveNone Row Fit Heat Lay Price Put Click Wheel TakeBack Lasts Usable Room GXStoveQuick Ready Quick Near Burn Tell Refuses',
    'GenesisCraft.cpp': 'KilnHere Make PackAmount MovePack',
    'GenesisPackMenu.cpp': 'EMenuRow PackMenuRows PackMenuHas OpenPackMenu ClosePackMenu PackMenuDo PackMenuAnswer',
    'GenesisMeal.cpp': 'GXHotMeal GXRoasted GXCharred MealOf Eat EatChosen FireHere PutOn',
}


def cut(text, name, file):
    """One function, or a constant or an enum, as it stands there: it begins at the edge of a line, or one tab in inside a namespace, and ends with a brace at that same edge."""
    begin = next(filter(None, (re.search(rf'^({tab})[A-Za-z][^\n;=]*(?<![\w>.]){name}\b(?=\s*[(=:])[^\n]*', text, re.M) for tab in ('', '\t'))), None)
    if not begin: sys.exit(f'pack: {name} is not in {file} any more')
    if re.search(r'[;}]\s*(//.*)?$', begin[0]): return begin[0]
    end = text.index(f'\n{begin[1]}}}', begin.end())
    return text[begin.start():text.index('\n', end + 1)]


if __name__ == '__main__':
    build = shutil.which('clang++') or shutil.which('g++')
    if not build: print('left out: neither clang++ nor g++ is here'); sys.exit(77) # Tools/quick.py says so and does not call it good
    out = [re.search(r'^class FGXStove\n.*?^};', (SOURCE / 'GenesisStove.h').read_text(encoding='utf-8'), re.M | re.S)[0], 'using FGXMeal = UGenesisSession::FGXMeal;']
    for file, names in CUT.items():
        text = (SOURCE / file).read_text(encoding='utf-8')
        out.append(f'// ---- {file}\n' + '\n'.join(re.findall(r'^#define (?:GX|SAY)\(.*', text, re.M)))
        out += [cut(text, name, file) for name in names.split()] + ['#undef GX\n#undef SAY']
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / 'catalog.txt').write_text(catalogue(), encoding='utf-8')
        (Path(folder) / 'cut.inl').write_text('\n'.join(out), encoding='utf-8')
        files = [HERE / 'pack_test.cpp'] + [SOURCE / f for f in ('GenesisWorld.cpp', 'GenesisFuel.cpp', 'WWInventoryComponent.cpp')]
        extra = [a for a in sys.argv[1:] if a.startswith('-')]
        subprocess.run([build, '-std=c++20', '-O1', '-g', *extra, f'-I{folder}', f'-I{HERE}', f"-I{HERE.parent / 'rules/ue'}", f'-I{SOURCE}', *map(str, files), '-o', folder + '/pack'], check=True)
        sys.exit(subprocess.run([folder + '/pack', folder + '/catalog.txt', *(a for a in sys.argv[1:] if not a.startswith('-'))]).returncode)
