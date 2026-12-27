"""Downloads CC0 models/textures from Poly Haven into Art/polyhaven/<id>/.
Usage: python3 Tools/fetch_polyhaven.py [--sizes] [names]   (list is below; re-running skips finished files; with names only those, and no sounds)"""
import hashlib, json, os, sys, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Art", "polyhaven")
UA = {"User-Agent": "gamedev-asset-fetch/1.0"}
# id: resolution
MODELS = {
    "fir_tree_01": "2k", "fir_sapling": "2k", "pine_sapling_small": "2k", "tree_stump_01": "2k", "dead_tree_trunk": "2k",
    "rock_moss_set_01": "2k", "rock_moss_set_02": "2k", "boulder_01": "2k", "namaqualand_boulder_04": "2k",
    "namaqualand_stones_01": "2k", "fern_02": "1k", "dry_branches_medium_01": "1k",
    "wooden_axe_03": "2k", "picke_dirty_01": "2k", "WoodenTable_03": "2k", "bench_vice_01": "1k",
    "wooden_crate_02": "2k", "old_military_crate": "2k", "metal_toolbox": "1k", "portable_generator": "2k",
    "vintage_spacecraft_instrument": "2k", "power_box_01": "2k", "Lantern_01": "1k", "flood_lights": "1k",
    # mountains and undergrowth
    "mountainside": "2k", "rock_face_01": "2k", "rock_face_02": "2k", "rock_07": "2k", "rock_09": "2k", "stone_01": "2k",
    "shrub_01": "1k", "shrub_02": "1k", "shrub_03": "1k", "shrub_04": "1k", "grass_medium_01": "1k", "grass_medium_02": "1k",
    "moss_01": "1k", "celandine_01": "1k", "dandelion_01": "1k", "periwinkle_plant": "1k", "nettle_plant": "1k",
    "tree_stump_02": "2k", "dead_tree_trunk_02": "2k", "root_cluster_01": "2k", "single_root": "2k",
    # desert (the Namaqualand set)
    "quiver_tree_01": "2k", "quiver_tree_02": "2k", "dead_quiver_trunk": "2k", "dead_quiver_branch_01": "1k",
    "namaqualand_cliff_01": "2k", "namaqualand_boulder_02": "2k", "namaqualand_boulder_05": "2k", "namaqualand_rocks_01": "2k",
    "wild_rooibos_bush": "1k", "crystalline_iceplant": "1k",
    # things in the hand and in the camp (Art/blender/found.py)
    "cross_pein_hammer": "1k", "wooden_table_02": "1k", "cement_bag": "1k", "wooden_bucket_01": "1k", "barrel_03": "1k",
    "metal_jerrycan_green": "1k", "compost_bag_02": "1k", "classic_laptop": "1k", "namaqualand_boulder_03": "2k",
    # the island (Art/blender/island.py)
    "lifebuoy": "1k", "life_jacket": "1k", "plastic_container": "1k",
    # what stands in the player's big house (Art/blender/housethings.py)
    "Rockingchair_01": "1k", "WoodenTable_01": "1k", "wooden_stool_01": "1k", "wooden_stool_02": "1k", "wine_barrel_01": "1k", "wicker_basket_02": "1k", "wooden_bowl_01": "1k", "wooden_bowl_02": "1k",
    "wooden_cutting_board": "1k", "brass_pot_01": "1k", "brass_pot_02": "1k", "brass_pan_01": "1k", "ceramic_pot": "1k", "wooden_candlestick": "1k", "wooden_lantern_01": "1k", "wooden_bookshelf_worn": "1k",
    "hand_plane_no4": "1k", "handsaw_wood": "1k", "rusted_spade_01": "1k", "vintage_hand_drill": "1k", "wooden_broom": "1k", "seadogs_compass": "1k", "wooden_ladder": "1k", "book_encyclopedia_set_01": "1k", "metal_jug": "1k",
    "dartboard": "1k", "Ukulele_01": "1k", "sungka_board": "1k", "chess_set": "1k", "painted_wooden_bench": "1k", "hanging_picture_frame_01": "1k", "hanging_picture_frame_02": "1k", "hanging_picture_frame_03": "1k",
    "fancy_picture_frame_01": "1k", "dutch_ship_medium": "1k", "mantel_clock_01": "1k", "vintage_suitcase": "1k", "fishermans_hat": "1k", "wine_bottles_01": "1k", "brass_goblets": "1k", "spinning_wheel_01": "1k", "small_wooden_table_01": "1k",
    # rock, coast and wood floor of the island (Art/blender/nature.py)
    "coastal_cliff_01": "4k", "coastal_cliff_02": "4k", "coastal_cliff_04": "4k", "namaqualand_cliff_02": "4k",
    "coast_rocks_03": "4k", "coast_rocks_05": "2k", "coast_land_rocks_02": "2k", "coast_land_rocks_03": "2k", "sand_rocks_small_01": "2k",
    "bark_debris_01": "1k", "pine_roots": "2k", "pine_tree_01": "2k", "pine_sapling_medium": "1k",
    "fir_sapling_medium": "1k", "grass_bermuda_01": "1k", "lambis_shell": "1k", "coast_rocks_01": "2k", "dry_quiver_leaf": "1k", "dead_quiver_branch_02": "1k",
    # the bridge of the Sevil (Art/blender/bridge.py)
    "medical_box": "1k", "metal_stool_01": "1k",   # the wagon of the ice station (Art/blender/icecabin.py)
    "barrel_stove": "2k", "old_bed_frame": "1k", "pot_enamel_01": "1k", "vintage_oil_lamp": "1k", "wooden_bucket_02": "1k", "wicker_basket_01": "1k",   # the house on the lake (Art/blender/lakehouse.py)
    "painted_wooden_chair_02": "1k", "vintage_radio_transceiver": "2k", "industrial_wall_lamp": "1k", "vintage_binocular": "1k",
    "ocean_buoy": "2k", "plastic_crate_02": "1k", "plastic_jerrycan": "1k", "oil_tin": "1k",   # what the sea brought (Art/blender/island.py)
    "rubber_boots": "1k", "garden_gloves_01": "1k", "shrub_sorrel_01": "1k", "weed_plant_02": "1k", "searsia_lucida": "1k", "searsia_burchellii": "1k",
}
TEXTURES = {"aerial_sand": "2k", "gravelly_sand": "2k", "forrest_ground_01": "2k", "forest_ground_04": "2k", "forest_leaves_04": "2k", "rock_face_03": "2k", "snow_02": "2k",
    # what the factory is built of (Art/blender/factory.py)
    "concrete_floor_02": "2k", "green_metal_rust": "2k", "weathered_brown_planks": "2k", "brown_planks_03": "2k", "castle_wall_slates": "2k", "roof_09": "2k",
    # the boards of the houses, one picture made of eight (Art/blender/planks.py)
    "old_planks_02": "1k", "dark_wooden_planks": "1k", "wood_planks": "1k", "wood_planks_grey": "1k", "brown_planks_09": "1k", "wooden_planks": "1k",
    # Art/blender/found.py
    "clay_plaster": "1k", "bark_brown_02": "1k",
    # Art/blender/island.py
    "rusty_metal_04": "2k", "rusty_metal_05": "2k", "rust_coarse_01": "1k", "weathered_planks": "1k", "sand_01": "1k", "mud_cracked_dry_03": "1k", "brown_mud_03": "1k",
    # Art/blender/film.py
    "brown_leather": "1k", "rough_linen": "1k", "rock_pitted_mossy": "1k",
    # the shore cliffs seen near by, for the next round of Tools/stone.py
    "dark_rock_02": "2k",
    # the bed of the stream (Tools/vale_stream.py)
    "ganges_river_pebbles": "2k"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60)


def fetch(url, path, md5=None):
    if os.path.exists(path) and (not md5 or hashlib.md5(open(path, "rb").read()).hexdigest() == md5):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(6):  # the connection stalls now and then; a file is small enough to start over
        try:
            with get(url) as r, open(path + ".part", "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
            break
        except OSError:
            if attempt == 5:
                raise
    os.replace(path + ".part", path)


sizes_only = "--sizes" in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith("-")]
total = 0
for aid, res in {**MODELS, **TEXTURES}.items():
    if only and aid not in only: continue
    files = json.load(get(f"https://api.polyhaven.com/files/{aid}"))
    jobs = []  # (url, relative path, md5, size)
    if aid in MODELS:
        g = files["gltf"][res]["gltf"]
        jobs.append((g["url"], aid + ".gltf", g.get("md5"), g["size"]))
        jobs += [(v["url"], rel, v.get("md5"), v["size"]) for rel, v in g.get("include", {}).items()]
        # The glTF leaves out the opacity maps of leaves and needles; they are separate downloads.
        for key, maps in files.items():
            if key.lower() == "alpha" or key.lower().endswith("_alpha"):
                v = maps[res]["png"]
                jobs.append((v["url"], "textures/" + v["url"].rsplit("/", 1)[1], v.get("md5"), v["size"]))
    else:
        for m in ("Diffuse", "nor_gl", "arm"):
            v = files[m][res]["jpg"]
            jobs.append((v["url"], f"{aid}_{m}.jpg", v.get("md5"), v["size"]))
        if aid == "castle_wall_slates": v = files["Displacement"]["1k"]["png"]; jobs.append((v["url"], f"{aid}_disp.png", v.get("md5"), v["size"]))      # how far each stone stands out: Base and Footing are shaped by it
    size = sum(j[3] for j in jobs)
    total += size
    print(f"{size/1e6:8.1f} MB  {aid}", flush=True)
    if not sizes_only:
        for url, rel, md5, _ in jobs:
            fetch(url, os.path.join(ROOT, aid, rel), md5)
print(f"{total/1e9:.2f} GB total")
if only: sys.exit()

# Sounds: Kenney "Impact Sounds" (CC0), from a GitHub mirror of the pack.
SOUNDS = {"footstep_grass": 5, "impact_wood_medium": 5, "impact_wood_heavy": 5, "impact_mining": 5, "impact_generic_light": 3}
BASE = "https://raw.githubusercontent.com/Boyquotes/kenney-impact-sounds-for-godot/HEAD/addons/kenney%20impact%20sounds/"
if not sizes_only:
    for name, count in SOUNDS.items():
        for i in range(count):
            fetch(f"{BASE}{name}_{i:03}.ogg", os.path.join(os.path.dirname(ROOT), "audio", f"{name}_{i:03}.ogg"))
    # More Kenney packs (all CC0), saved under the names the game loads: <name>_000, _001, ...
    AUDIO = os.path.join(os.path.dirname(ROOT), "audio")
    RPG = "https://raw.githubusercontent.com/Boyquotes/kenney-rpg-audio-for-godot/HEAD/addons/kenney%20rpg%20audio/"
    UI = "https://raw.githubusercontent.com/Calinou/kenney-interface-sounds/HEAD/addons/kenney_interface_sounds/"
    MORE = {
        "run": [f"{RPG}footstep_{i}.ogg" for i in range(10)],                   # heavier steps for running
        "footstep_sand": [f"{BASE}footstep_snow_{i:03}.ogg" for i in range(5)],  # soft and crunchy: the desert
        "land": [f"{BASE}impact_soft_medium_{i:03}.ogg" for i in range(5)],
        "slide": [f"{RPG}cloth_{i}.ogg" for i in range(1, 5)],
        "creak": [f"{RPG}creak_{i}.ogg" for i in range(1, 4)],                   # a trunk starting to go
        "pickup": [f"{RPG}handle_small_leather.ogg", f"{RPG}handle_small_leather_2.ogg", f"{RPG}drop_leather.ogg"],
        "ui_move": [f"{UI}click_001.wav"], "ui_select": [f"{UI}confirmation_001.wav"], "ui_back": [f"{UI}back_001.wav"],
    }
    for name, urls in MORE.items():
        for i, url in enumerate(urls):
            fetch(url, os.path.join(AUDIO, f"{name}_{i:03}{url[-4:]}"))
    # Unreal imports wav only.
    import glob, subprocess
    for f in glob.glob(os.path.join(AUDIO, "*.ogg")):
        if not os.path.exists(f[:-4] + ".wav"):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f, f[:-4] + ".wav"], check=True)
    print("sounds ok")
