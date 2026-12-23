"""CC0 things of Poly Haven the new scenes of the film stand on (workshop, hangar). Fetched into Art/film/cache/haven, which is not in the repository.
  python Tools/film/fetch.py [--res 1k|2k|4k]      what is there already is not fetched again"""
import concurrent.futures as cf, json, sys, urllib.request
from pathlib import Path
OUT = Path(__file__).resolve().parents[2] / 'Art/film/cache/haven'; RES = sys.argv[sys.argv.index('--res') + 1] if '--res' in sys.argv else '2k'
MODELS = '''vintage_radio_transceiver boombox cassette_player portable_cassette_player bench_vice_01 desk_lamp_arm_01 modified_thermos retro_multimeter screwdriver screwdrivers_02 flathead_screwdriver metal_stool_01
 wooden_stool_01 hanging_industrial_lamp wall_clock metal_tool_chest metal_toolbox small_oil_can_01 cardboard_box_01 pliers combination_wrench circuit_board Television_01 worn_metal_rack industrial_storage_cart
 stationery_supplies office_notepads metal_jerrycan old_military_crate wooden_ladder propane_tank industrial_wall_lamp power_box_01 metal_trash_can clipboard'''.split()
SURFACES = '''worn_plaster_wall concrete_floor_worn_001 wood_table_worn rusty_painted_metal rusty_metal_04 worn_corrugated_iron asphalt_track hangar_concrete_floor concrete_wall_008 denim_fabric knitted_fleece plywood rough_linen painted_metal_shutter'''.split()
UA = {'User-Agent': 'gamedev-asset-fetch/1.0'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
def one(name, model):
    d = json.loads(get(f'https://api.polyhaven.com/files/{name}')); base = OUT / name; base.mkdir(parents=True, exist_ok=True)
    if model:
        q = d['gltf']; g = q[RES if RES in q else sorted(q)[0]]['gltf']; todo = {Path(g['url']).name: g['url'], **{k: v['url'] for k, v in g['include'].items()}}
        old = base / f'{name}_{RES}.gltf'
    else:
        todo = {}
        for kind, out in (('Diffuse', 'diff'), ('Rough', 'rough'), ('Displacement', 'disp')):
            if kind in d: r = d[kind]; r = r[RES if RES in r else sorted(r)[0]]; todo[f'{out}.jpg'] = (r.get('jpg') or r['png'])['url']
    for k, u in todo.items():
        p = (base / k).resolve(); assert base.resolve() in p.parents, k
        if not p.exists(): p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(get(u))
    return name
if __name__ == '__main__':
    bad = 0
    with cf.ThreadPoolExecutor(8) as ex:
        for n, f in [(n, ex.submit(one, n, m)) for m, l in ((True, MODELS), (False, SURFACES)) for n in l]:
            try: f.result()
            except Exception as e: bad += 1; print('not fetched:', n, e)
    print(f'{len(MODELS) + len(SURFACES) - bad} things in {OUT}'); sys.exit(bool(bad))
