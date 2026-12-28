#include "WWIsland.h"
#include "WWDiary.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Landscape.h"
#include "LandscapeComponent.h"
#include "LandscapeGrassType.h"
#include "LandscapeInfo.h"
#include "LandscapeProxy.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Scalability.h"
#include "Sound/SoundWave.h"
#include "WWResourceNode.h"
#include "WWSound.h"
#include "WWStream.h"

// ---------------------------------------------------------------- what grows where
namespace WWPlanting // named, and opened only in the functions that use it: other files have their own words for Hard and Tree
{
	enum : uint16 { Hard = 1, Shade = 2, Lies = 4, Clumps = 8, Old = 16, Tree = 32, Many = 64, Faces = 128, Coast = 256, Wades = 512, Leans = 1024, Covers = 2048, Blown = 4096, Vale = 8192 }; // Vale: inside the square alone, and Want is then asked by the side of it (SideOf)
	/** One sort of plant or stone. The land is ruled into squares of Pitch; each may hold one, by the chance its ground gives it. */
	struct FWWKind
	{
		TArray<const TCHAR*> Meshes;  // under /Game/Props: folder/mesh; GX_: one of our own in /Game/Genesis/Found
		float Pitch;                  // cm
		float Want[int32(EWWBiome::Num)]; // sea, beach, vale, old wood, fen, meadow, heath, dry, mountain, snow
		float Small, Big;             // size: times the model's own; above 20 the height in cm
		float Cull;                   // seen this far, cm; 0: from everywhere, and there from the start
		float Slope;                  // the steepest ground it stands on (the Z of its normal)
		float Sink;                   // this far into the ground, cm for a model of its own size
		uint16 Ways;
		float Least = 2.f;            // and the ground must be at least this steep
	};
	const TArray<FWWKind>& Kinds()
	{
		static const TArray<FWWKind> List = {
			// trees
			{ { TEXT("fir_tree_01/SM_Fir_A"), TEXT("fir_tree_01/SM_Fir_B"), TEXT("fir_tree_01/SM_Fir_C") }, 560, { 0, 0, 0, .8f, .1f, .07f, .02f, 0, .05f, .02f }, 900, 2100, 0, .74f, 22, Tree | Shade | Clumps },
			{ { TEXT("fir_tree_01/SM_Fir_A"), TEXT("fir_tree_01/SM_Fir_B") }, 2600, { 0, 0, 0, .6f, 0, .03f, 0, 0, 0, 0 }, 3000, 4500, 0, .86f, 45, Tree | Shade | Old },
			{ { TEXT("GX_PineA"), TEXT("GX_PineB"), TEXT("GX_PineC") }, 640, { 0, 0, 0, .06f, 0, .30f, .12f, 0, .04f, 0 }, 1100, 2400, 0, .72f, 14, Tree | Shade | Clumps },
			{ { TEXT("quiver_tree_01/quiver_tree_01"), TEXT("quiver_tree_02/quiver_tree_02") }, 2200, { 0, 0, 0, 0, 0, 0, 0, .3f, 0, 0 }, 1.3f, 2.3f, 0, .88f, 22, Hard | Shade | Clumps },
			{ { TEXT("dead_quiver_trunk/dead_quiver_trunk") }, 3600, { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }, .9f, 1.6f, 40000, .85f, 4, Hard | Shade },
			{ { TEXT("GX_DeadTree1"), TEXT("GX_DeadTree2"), TEXT("GX_DeadTree3") }, 1300, { 0, 0, 0, .03f, .36f, 0, .02f, 0, .02f, .02f }, .9f, 1.5f, 60000, .8f, 0, Hard | Shade | Leans },
			// the bones of the land: cliffs that face down the slope, sunk into it, and big rock
			{ { TEXT("GX_SeaCliff2"), TEXT("GX_SeaCliff1"), TEXT("GX_SeaCliff3"), TEXT("GX_SeaRock1"), TEXT("GX_SeaRock2") }, 4400, { 0, .3f, 0, .7f, .3f, .7f, .8f, .8f, .8f, .8f }, .8f, 1.15f, 0, .1f, 130, Hard | Shade | Faces | Coast, .86f },
			{ { TEXT("GX_SeaStack"), TEXT("GX_SeaRock2") }, 5600, { .16f, 0, 0, 0, 0, 0, 0, 0, 0, 0 }, .7f, 1.3f, 0, .3f, 0, Hard | Shade | Coast },
			{ { TEXT("GX_RockCliff"), TEXT("GX_MountainRock1"), TEXT("GX_MountainRock2") }, 2400, { 0, 0, 0, .3f, 0, .2f, .5f, .6f, .75f, .6f }, .7f, 1.5f, 0, .1f, 190, Hard | Shade | Faces, .8f },
			{ { TEXT("GX_Rubble1"), TEXT("GX_Rubble2") }, 3000, { 0, .1f, 0, 0, 0, 0, .14f, .06f, .4f, .16f }, .7f, 1.4f, 90000, .6f, 14, Hard | Shade | Lies },
			{ { TEXT("GX_ShoreRock1"), TEXT("GX_ShoreRock2"), TEXT("GX_Rubble3") }, 2600, { 0, .3f, 0, 0, 0, 0, 0, 0, 0, 0 }, .5f, 1.f, 90000, .6f, 25, Hard | Shade | Lies },
			{ { TEXT("namaqualand_boulder_02/namaqualand_boulder_02"), TEXT("namaqualand_boulder_04/namaqualand_boulder_04"), TEXT("namaqualand_boulder_05/namaqualand_boulder_05") }, 1700, { 0, 0, 0, 0, 0, 0, 0, .3f, 0, 0 }, .9f, 3.2f, 90000, .6f, 18, Hard | Shade | Lies | Clumps },
			{ { TEXT("rock_moss_set_01/SM_Rock_01"), TEXT("rock_moss_set_01/SM_Rock_02"), TEXT("rock_moss_set_01/SM_Rock_04"), TEXT("rock_moss_set_01/SM_Rock_05"), TEXT("boulder_01/boulder_01") }, 2100, { 0, .05f, 0, .05f, 0, .05f, .3f, 0, .45f, .25f }, 1.3f, 3.6f, 90000, .5f, 26, Hard | Shade | Lies | Clumps },
			{ { TEXT("dead_tree_trunk/dead_tree_trunk"), TEXT("dead_tree_trunk_02/dead_tree_trunk_02") }, 2300, { 0, .2f, 0, .12f, .3f, .03f, .02f, 0, .02f, 0 }, .7f, 1.5f, 30000, .8f, 6, Hard | Shade | Lies },
			// what stands to the knee and the shoulder
			{ { TEXT("fir_sapling/SM_FirSapling_A"), TEXT("fir_sapling/SM_FirSapling_B"), TEXT("fir_sapling/SM_FirSapling_C"), TEXT("GX_FirYoungA"), TEXT("GX_FirYoungB"), TEXT("GX_FirYoungC") }, 620, { 0, 0, 0, .3f, .1f, .2f, .06f, 0, .1f, .02f }, 150, 480, 24000, .7f, 6, Shade | Clumps },
			{ { TEXT("GX_PineYoungA"), TEXT("GX_PineYoungB"), TEXT("GX_PineYoungC") }, 600, { 0, 0, 0, .04f, 0, .24f, .12f, 0, .03f, 0 }, 170, 560, 24000, .7f, 6, Shade | Clumps },
			{ { TEXT("rock_moss_set_01/SM_Rock_01"), TEXT("rock_moss_set_01/SM_Rock_03"), TEXT("rock_moss_set_01/SM_Rock_05"), TEXT("rock_moss_set_02/SM_Rock_08"), TEXT("rock_moss_set_02/SM_Rock_10"), TEXT("rock_moss_set_02/SM_Rock_13") }, 700, { 0, 0, 0, .1f, .04f, .05f, .22f, 0, .35f, .1f }, .4f, 1.4f, 22000, .5f, 18, Shade | Lies | Clumps },
			{ { TEXT("shrub_02/shrub_02_a"), TEXT("shrub_02/shrub_02_c"), TEXT("shrub_03/shrub_03_a"), TEXT("shrub_03/shrub_03_c"), TEXT("shrub_04/shrub_04") }, 520, { 0, .02f, 0, .08f, .12f, .16f, .34f, 0, .06f, 0 }, .8f, 1.7f, 9000, .68f, 2, Shade | Clumps },
			{ { TEXT("wild_rooibos_bush/wild_rooibos_bush_a"), TEXT("wild_rooibos_bush/wild_rooibos_bush_c"), TEXT("wild_rooibos_bush/wild_rooibos_bush_e") }, 480, { 0, 0, 0, 0, 0, 0, .03f, .26f, 0, 0 }, .8f, 1.6f, 10000, .7f, 2, Shade | Clumps },
			{ { TEXT("GX_Reeds1"), TEXT("GX_Reeds2"), TEXT("GX_Reeds3"), TEXT("GX_Reeds4"), TEXT("GX_Reeds5") }, 190, { .8f, .3f, 0, .8f, .8f, .6f, .3f, 0, 0, 0 }, .7f, 1.1f, 9000, .8f, 6, Shade | Wades },
			{ { TEXT("GX_Tussock"), TEXT("GX_Tussock2"), TEXT("GX_Tussock3") }, 260, { 0, 0, 0, 0, .5f, 0, 0, 0, 0, 0 }, .7f, 1.4f, 7000, .8f, 6, Shade | Clumps },
			{ { TEXT("fern_02/SM_Fern_A"), TEXT("fern_02/SM_Fern_B"), TEXT("fern_02/SM_Fern_C"), TEXT("fern_02/SM_Fern_D") }, 170, { 0, 0, 0, .42f, .02f, .02f, 0, 0, 0, 0 }, 1.f, 2.2f, 5200, .7f, 2, Clumps },
			{ { TEXT("nettle_plant/nettle_plant_tall_a"), TEXT("nettle_plant/nettle_plant_tall_b"), TEXT("nettle_plant/nettle_plant_medium_a") }, 210, { 0, 0, 0, .03f, .22f, .06f, 0, 0, 0, 0 }, 1.4f, 2.6f, 4200, .7f, 2, Clumps },
			{ { TEXT("single_root/single_root"), TEXT("root_cluster_01/root_cluster_01") }, 1300, { 0, .1f, 0, .25f, .25f, 0, 0, 0, 0, 0 }, .6f, 1.1f, 6500, .75f, 2, Lies },
			{ { TEXT("celandine_01/celandine_01_a"), TEXT("celandine_01/celandine_01_c"), TEXT("periwinkle_plant/periwinkle_plant_02"), TEXT("dandelion_01/dandelion_01_b"), TEXT("dandelion_01/dandelion_01_d") }, 130, { 0, 0, 0, .02f, 0, .22f, .02f, 0, 0, 0 }, .9f, 1.6f, 3300, .7f, 2, Clumps },
			{ { TEXT("crystalline_iceplant/crystalline_iceplant_a"), TEXT("crystalline_iceplant/crystalline_iceplant_d"), TEXT("crystalline_iceplant/crystalline_iceplant_g") }, 260, { 0, .02f, 0, 0, 0, 0, 0, .14f, 0, 0 }, .8f, 1.6f, 4000, .7f, 1, Clumps },
			{ { TEXT("GX_MeadowTuft1"), TEXT("GX_MeadowTuft2"), TEXT("GX_MeadowTuft3"), TEXT("GX_MeadowTuft4"), TEXT("GX_MeadowTuft5") }, 150, { 0, 0, 0, .06f, .08f, .3f, .15f, 0, .03f, 0 }, .8f, 1.5f, 4200, .7f, 2, Clumps },
			// spruces with boughs down to the ground stand where there is light: at the edge of the wood, in gaps, by the lakes
			{ { TEXT("GX_SpruceA"), TEXT("GX_SpruceB") }, 1500, { 0, 0, 0, .2f, .05f, .2f, .07f, 0, .06f, 0 }, .75f, 1.25f, 0, .74f, 16, Tree | Shade | Clumps },
			{ { TEXT("GX_SpruceC") }, 1250, { 0, 0, 0, .08f, .06f, .14f, .08f, 0, .07f, 0 }, .7f, 1.25f, 0, .72f, 12, Tree | Shade | Clumps },
			{ { TEXT("GX_SnowSpruceA") }, 1000, { 0, 0, 0, 0, 0, 0, 0, 0, 0, .34f }, .6f, 1.3f, 0, .7f, 12, Tree | Shade | Clumps },
			{ { TEXT("GX_SpruceYoungA"), TEXT("GX_SpruceYoungB") }, 850, { 0, 0, 0, .14f, .05f, .16f, .06f, 0, .08f, 0 }, .6f, 1.3f, 24000, .7f, 5, Shade | Clumps },
			{ { TEXT("GX_SnowSpruceB"), TEXT("GX_SnowSpruceC") }, 760, { 0, 0, 0, 0, 0, 0, 0, 0, 0, .3f }, .6f, 1.25f, 24000, .7f, 5, Shade | Clumps },
			{ { TEXT("GX_SnowDrift1"), TEXT("GX_SnowDrift2"), TEXT("GX_SnowDrift3") }, 1050, { 0, 0, 0, 0, 0, 0, 0, 0, .02f, .4f }, .6f, 1.5f, 30000, .8f, 7, Hard | Shade | Lies | Clumps | Blown },
			{ { TEXT("GX_WoodWild1"), TEXT("GX_WoodWild2"), TEXT("GX_WoodWild3"), TEXT("GX_WoodWild4") }, 700, { 0, .05f, 0, .22f, .1f, .05f, .02f, 0, .02f, 0 }, .6f, 1.15f, 3600, .75f, 1, Lies },
			// the cover of the ground, edge to edge but for the glades
			{ { TEXT("GX_MeadowPatch1"), TEXT("GX_MeadowPatch2"), TEXT("GX_MeadowPatch3") }, 145, { 0, 0, 0, .1f, .12f, 1.9f, .3f, 0, .05f, 0 }, .85f, 1.1f, 5200, .72f, 1, Clumps | Covers },
			{ { TEXT("GX_HeathPatch1"), TEXT("GX_HeathPatch2"), TEXT("GX_HeathPatch3") }, 145, { 0, 0, 0, 0, .06f, .12f, 1.7f, .04f, .3f, 0 }, .85f, 1.1f, 5200, .68f, 1, Clumps | Covers },
			{ { TEXT("GX_SedgePatch1"), TEXT("GX_SedgePatch2") }, 145, { 0, 0, 0, 0, 1.6f, 0, 0, 0, 0, 0 }, .85f, 1.1f, 5200, .8f, 1, Clumps | Covers },
			{ { TEXT("GX_WoodPatch1"), TEXT("GX_WoodPatch2") }, 190, { 0, 0, 0, 1.4f, .15f, .06f, 0, 0, 0, 0 }, .85f, 1.1f, 4800, .7f, 1, Clumps | Covers },
			{ { TEXT("GX_StoneGroup1"), TEXT("GX_StoneGroup2"), TEXT("GX_StoneGroup3"), TEXT("GX_StoneGroup4") }, 420, { 0, .14f, 0, 0, 0, .02f, .14f, .3f, .3f, .05f }, .7f, 1.5f, 4500, .6f, 3, Lies | Clumps },
			{ { TEXT("GX_Shell") }, 260, { 0, .1f, 0, 0, 0, 0, 0, 0, 0, 0 }, .5f, 1.1f, 2200, .8f, 1, Lies },
			{ { TEXT("GX_DryLeaf1"), TEXT("GX_DryLeaf2"), TEXT("GX_DryBranch") }, 320, { 0, 0, 0, 0, 0, 0, 0, .26f, 0, 0 }, .8f, 1.4f, 3000, .75f, 0, Lies | Clumps },
			{ { TEXT("GX_Reeds1"), TEXT("GX_Reeds2"), TEXT("GX_Reeds3"), TEXT("GX_Reeds4"), TEXT("GX_Reeds5") }, 230, { 0, 0, 0, 0, .55f, 0, 0, 0, 0, 0 }, .55f, 1.f, 9000, .8f, 8, Shade | Clumps }, // beds of reed in the fen
			// sixty-six looks of some forty-five kinds (Art/blender/species.py), each where it would grow
			{ { TEXT("GX_Tree_Oak"), TEXT("GX_Tree_OakAutumn"), TEXT("GX_Tree_Beech"), TEXT("GX_Tree_BeechAutumn"), TEXT("GX_Tree_Hornbeam"), TEXT("GX_Tree_Elm") }, 1500, { 0, 0, 0, .22f, 0, .06f, 0, 0, 0, 0 }, .75f, 1.3f, 0, .78f, 14, Tree | Shade | Clumps }, // broad trees among the firs of the old wood
			{ { TEXT("GX_Tree_Linden"), TEXT("GX_Tree_Ash"), TEXT("GX_Tree_Chestnut"), TEXT("GX_Tree_Walnut"), TEXT("GX_Tree_Plane"), TEXT("GX_Tree_Ivied") }, 2300, { 0, 0, 0, .14f, 0, .1f, 0, 0, 0, 0 }, .75f, 1.2f, 0, .82f, 14, Tree | Shade | Clumps }, // single large ones
			{ { TEXT("GX_Tree_Maple"), TEXT("GX_Tree_MapleAutumn"), TEXT("GX_Tree_MapleRed"), TEXT("GX_Tree_SweetgumAutumn"), TEXT("GX_Tree_RedOak"), TEXT("GX_Tree_BeechCopper") }, 1900, { 0, 0, 0, .1f, 0, .1f, .04f, 0, 0, 0 }, .75f, 1.2f, 0, .78f, 12, Tree | Shade | Clumps }, // the coloured ones
			{ { TEXT("GX_Tree_Birch"), TEXT("GX_Tree_BirchAutumn"), TEXT("GX_Tree_Aspen"), TEXT("GX_Tree_AspenAutumn") }, 900, { 0, 0, 0, .08f, .1f, .14f, .16f, 0, .03f, 0 }, .6f, 1.2f, 0, .72f, 8, Tree | Shade | Clumps }, // light woods, in groups
			{ { TEXT("GX_Tree_Rowan"), TEXT("GX_Tree_Hawthorn"), TEXT("GX_Tree_Apple"), TEXT("GX_Tree_Hazel"), TEXT("GX_Tree_CherryBloom"), TEXT("GX_Tree_Magnolia") }, 1300, { 0, 0, 0, .1f, .03f, .12f, .1f, 0, 0, 0 }, .7f, 1.2f, 0, .76f, 6, Tree | Shade | Clumps }, // low trees at the edges
			{ { TEXT("GX_Tree_Alder"), TEXT("GX_Tree_Willow"), TEXT("GX_Tree_WeepingWillow"), TEXT("GX_Tree_Poplar") }, 1300, { 0, 0, 0, 0, .24f, .05f, 0, 0, 0, 0 }, .7f, 1.2f, 0, .84f, 10, Tree | Shade | Clumps }, // wet ground
			{ { TEXT("GX_Tree_Larch"), TEXT("GX_Tree_LarchAutumn"), TEXT("GX_Tree_Cedar"), TEXT("GX_Tree_BlackPine") }, 1400, { 0, 0, 0, 0, 0, .04f, .1f, 0, .12f, 0 }, .65f, 1.2f, 0, .68f, 14, Tree | Shade | Clumps }, // high ground
			{ { TEXT("GX_Tree_Yew"), TEXT("GX_Tree_Juniper"), TEXT("GX_Tree_Thuja"), TEXT("GX_Tree_Cypress") }, 1700, { 0, 0, 0, .06f, 0, .04f, .12f, 0, .05f, 0 }, .6f, 1.1f, 0, .72f, 6, Tree | Shade | Clumps }, // dark evergreens
			{ { TEXT("GX_Tree_StonePine"), TEXT("GX_Tree_Olive") }, 1500, { 0, .03f, 0, 0, 0, 0, .05f, .05f, 0, 0 }, .7f, 1.15f, 0, .8f, 10, Tree | Shade | Clumps }, // warm slopes above the shore
			{ { TEXT("GX_Tree_LarchSnow"), TEXT("GX_Tree_BirchSnow"), TEXT("GX_Tree_OakSnow"), TEXT("GX_Tree_RowanSnow"), TEXT("GX_Tree_ThujaSnow") }, 1000, { 0, 0, 0, 0, 0, 0, 0, 0, .02f, .24f }, .6f, 1.15f, 0, .7f, 10, Tree | Shade | Clumps }, // under snow: only where snow lies
			{ { TEXT("GX_Tree_BareOld") }, 3200, { 0, 0, 0, .08f, .12f, 0, 0, 0, .06f, 0 }, .7f, 1.1f, 0, .8f, 14, Tree | Shade | Clumps }, // bare
			{ { TEXT("GX_Tree_CoconutPalm") }, 1600, { 0, .12f, 0, 0, 0, 0, 0, 0, 0, 0 }, .7f, 1.1f, 0, .86f, 10, Tree | Shade | Clumps }, // the shore
			{ { TEXT("GX_Tree_DatePalm"), TEXT("GX_Tree_DatePalm"), TEXT("GX_Tree_DoumPalm"), TEXT("GX_Tree_FanPalm") }, 1900, { 0, .05f, 0, 0, 0, 0, 0, .16f, 0, 0 }, .75f, 1.15f, 0, .86f, 10, Tree | Shade | Clumps }, // the desert; thicker near the oil pools and the brook. Not the clump of three: it is one model, and one axe felled all three
			{ { TEXT("GX_Tree_DwarfPalm") }, 1100, { 0, .08f, 0, 0, 0, 0, 0, .12f, 0, 0 }, .7f, 1.3f, 0, .8f, 6, Shade | Clumps }, // low
			{ { TEXT("GX_Tree_Acacia"), TEXT("GX_Tree_AcaciaYoung"), TEXT("GX_Tree_Mesquite"), TEXT("GX_Tree_PaloVerde") }, 1700, { 0, 0, 0, 0, 0, 0, 0, .2f, 0, 0 }, .7f, 1.2f, 0, .84f, 8, Tree | Shade | Clumps }, // the desert
			{ { TEXT("GX_Tree_Tamarisk"), TEXT("GX_Tree_Saxaul"), TEXT("GX_Tree_Mulga") }, 1100, { 0, 0, 0, 0, 0, 0, 0, .2f, 0, 0 }, .6f, 1.2f, 0, .78f, 6, Shade | Clumps }, // desert shrubs, also on the dunes
			{ { TEXT("GX_Tree_Joshua"), TEXT("GX_Tree_DragonTree") }, 2600, { 0, 0, 0, 0, 0, 0, 0, .16f, 0, 0 }, .8f, 1.2f, 0, .84f, 8, Tree | Shade | Clumps }, // odd ones, far apart
			{ { TEXT("GX_Tree_Baobab") }, 9000, { 0, 0, 0, 0, 0, 0, 0, .35f, 0, 0 }, .8f, 1.15f, 0, .93f, 30, Tree | Shade | Clumps }, // a landmark: some five or six on the whole island
			{ { TEXT("GX_Tree_AcaciaDead"), TEXT("GX_Tree_SaxaulDead") }, 2100, { 0, 0, 0, 0, 0, 0, 0, .18f, 0, 0 }, .7f, 1.15f, 0, .8f, 8, Tree | Shade | Clumps }, // instead of the bare quiver pole
			// The floor of the fir vale, which the player has under the eye for the first hours: moss, needles and sorrel with a relief of their own, edge to edge
			{ { TEXT("GX_FirCarpet1"), TEXT("GX_FirCarpet2"), TEXT("GX_FirCarpet3") }, 145, { 0, 0, .92f, .95f, .4f, .3f, 0, 0, .8f, 0 }, .85f, 1.1f, 4600, .7f, 2, Covers | Vale },
			{ { TEXT("GX_MeadowPatch1"), TEXT("GX_MeadowPatch2"), TEXT("GX_MeadowPatch3") }, 145, { 0, 0, .1f, .05f, .1f, .85f, 0, 0, .1f, 0 }, .85f, 1.1f, 4600, .72f, 1, Covers | Vale },
			{ { TEXT("GX_SedgePatch1"), TEXT("GX_SedgePatch2") }, 145, { 0, 0, 0, 0, .7f, 0, 0, 0, 0, 0 }, .85f, 1.1f, 4600, .8f, 1, Clumps | Covers | Vale },
			{ { TEXT("GX_WoodPatch1"), TEXT("GX_WoodPatch2") }, 190, { 0, 0, .45f, .7f, .1f, .1f, 0, 0, .25f, 0 }, .85f, 1.1f, 4600, .7f, 1, Clumps | Covers | Vale },
			{ { TEXT("fir_sapling/SM_FirSapling_A"), TEXT("fir_sapling/SM_FirSapling_B"), TEXT("fir_sapling/SM_FirSapling_C"), TEXT("GX_FirYoungA"), TEXT("GX_FirYoungB"), TEXT("GX_FirYoungC") }, 800, { 0, 0, .2f, .3f, .06f, .05f, 0, 0, .22f, 0 }, 130, 380, 14000, .75f, 6, Shade | Clumps | Vale },
			{ { TEXT("shrub_02/shrub_02_a"), TEXT("shrub_02/shrub_02_c"), TEXT("shrub_03/shrub_03_a"), TEXT("shrub_03/shrub_03_c"), TEXT("shrub_04/shrub_04") }, 900, { 0, 0, .14f, .18f, .2f, .2f, 0, 0, .12f, 0 }, .8f, 1.5f, 9000, .75f, 2, Shade | Clumps | Vale },
			// and the groups
			{ {}, 2500, {}, 1, 1, 26000, .78f, 0, Many },
			// Loose branches, twigs and stones. They were grass of the ground, of which nobody can pick up a single blade, and looked the same as those that can be taken.
			// At the end of the list, because what grows where hangs on the number of its row.
			{ { TEXT("dry_branches_medium_01/SM_Branch_A"), TEXT("dry_branches_medium_01/SM_Branch_B"), TEXT("dry_branches_medium_01/SM_Branch_C") }, 380, { 0, 0, 0, .72f, .14f, 0, 0, 0, 0, 0 }, .6f, 1.2f, 3000, .7f, 2, Lies },
			{ { TEXT("GX_TwigClump1"), TEXT("GX_TwigClump2"), TEXT("GX_TwigClump3") }, 260, { 0, 0, 0, .55f, 0, 0, 0, 0, 0, 0 }, .8f, 1.5f, 4600, .7f, 1, Lies },
			{ { TEXT("namaqualand_rocks_01/namaqualand_rocks_02_a"), TEXT("namaqualand_rocks_01/namaqualand_rocks_02_b"), TEXT("namaqualand_rocks_01/namaqualand_rocks_02_c"), TEXT("namaqualand_rocks_01/namaqualand_rocks_02_d") }, 196, { 0, .15f, 0, 0, 0, 0, .28f, .32f, .55f, .1f }, .31f, .89f, 3200, .6f, 2, Lies },
		};
		return List;
	}
	double Wide(const FWWKind& K) { return K.Pitch * FMath::Max(1, FMath::RoundToInt32((K.Cull > 0 ? FMath::Clamp(K.Cull / 2.2f, 3200.f, 20000.f) : 25200.f) / K.Pitch)); } // of one handful

	/** Numbers that hang on the place alone. */
	struct FWWChance
	{
		uint32 S;
		FWWChance(int32 K, int32 I, int32 J) : S(uint32(K) * 0x9E3779B1u ^ uint32(I) * 0x85EBCA77u ^ uint32(J) * 0xC2B2AE3Du) { Next(); Next(); }
		uint32 Next() { S ^= S << 13; S ^= S >> 17; S ^= S << 5; S += 0x6D2B79F5u; return S; }
		float operator()() { uint32 V = Next(); V ^= V >> 15; V *= 0x2C1B3C6Du; V ^= V >> 12; return float(V & 0xFFFFFF) / float(0x1000000); }
		float In(float A, float B) { return A + (B - A) * (*this)(); }
	};

	// The waves: how long (cm), how high (cm), which way they run (degrees; the wind stands in from the west). The same numbers are in the
	// sea's material (Tools/island_build.py), or a swimmer would bob beside the water.
	constexpr double Waves[4][3] = { { 3400, 21, -8 }, { 2100, 12, 24 }, { 1300, 7, -37 }, { 760, 3.2, 11 } };
	constexpr double ValeX = 6000, ValeY = 12000, Half = 26000; // Fir Vale has its own wood

	/** Where a scanned rock ends below: it is an open sheet, and at the ends of a cliff its edge lies metres above the foot in its middle; and of a boulder, which is round below, the underside of its outline (Tools/rock_feet.py). */
	struct FWWFeet { const TCHAR* Name; FVector Least, Most; TArray<FVector> At; };
	const TArray<FWWFeet>& AllFeet()
	{
		static const TArray<FWWFeet> List = {
#include "RockFeet.inl"
		};
		return List;
	}
	const TArray<FVector>* Feet(const UStaticMesh* Mesh) // none for the closed rocks of the sea, whose foot is metres deep
	{
		static TMap<FName, const FWWFeet*> Known;
		if (!Mesh) return nullptr;
		const FName Is = Mesh->GetFName();
		if (const auto* Seen = Known.Find(Is)) return *Seen ? &(*Seen)->At : nullptr;
		const FWWFeet* Its = AllFeet().FindByPredicate([&](const FWWFeet& F) { return Is.ToString() == F.Name; });
		if (Its)
		{
			const FBoxSphereBounds B = Mesh->GetBounds();
			if (!(B.Origin - B.BoxExtent).Equals(Its->Least, 12.) || !(B.Origin + B.BoxExtent).Equals(Its->Most, 12.))
			{
				UE_LOG(LogTemp, Warning, TEXT("WW island: %s has changed since its feet were measured: run Tools/rock_feet.py"), *Is.ToString());
				Its = nullptr;
			}
		}
		Known.Add(Is, Its);
		return Its ? &Its->At : nullptr;
	}
}

AWWIsland::AWWIsland()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

AWWIsland* AWWIsland::Of(const UObject* World)
{
	static TWeakObjectPtr<AWWIsland> Last;
	static TWeakObjectPtr<UWorld> Asked; // a map without one is not searched again
	UWorld* W = World ? World->GetWorld() : nullptr;
	if (!W) return nullptr;
	if (Last.IsValid() && Last->GetWorld() == W) return Last.Get();
	if (Asked == W) return nullptr;
	for (TActorIterator<AWWIsland> A(W); A; ++A) { Last = *A; return *A; }
	if (W->HasBegunPlay()) Asked = W;
	return nullptr;
}

uint8 AWWIsland::Read(int32 Map, FVector P) const
{
	const int32 X = FMath::FloorToInt32(P.X / Step) + Side / 2, Y = FMath::FloorToInt32(P.Y / Step) + Side / 2;
	const int32 At = (Map * Side + Y) * Side + X;
	return X < 0 || Y < 0 || X >= Side || Y >= Side || !Maps.IsValidIndex(At) ? 0 : Maps[At];
}

FName AWWIsland::Walked(FVector P, FVector Up) const
{
	if (InVale(P)) return P.Z < -95 ? FName("PM_Mud") : NAME_None; // its hollows
	const EWWBiome Here = Biome(P);
	if (Up.Z < (Here == EWWBiome::Beach ? .79 : .72)) return "PM_Rock"; // where the picture is half rock: sand lies no steeper
	if (Snow(P) > .5f) return "PM_Snow";
	switch (Here)
	{
		case EWWBiome::Sea: case EWWBiome::Beach: case EWWBiome::Dry: return "PM_Sand";
		case EWWBiome::OldWood: return "PM_Leaves";
		case EWWBiome::Fen: return "PM_Mud";
		case EWWBiome::Heath: return "PM_Dirt";
		case EWWBiome::Mountain: case EWWBiome::Snow: return "PM_Rock";
		default: return NAME_None;
	}
}

double AWWIsland::Wave(FVector P) const
{
	using namespace WWPlanting;
	double Up = 0;
	for (const auto& W : Waves)
	{
		const double K = 2 * PI / W[0], A = FMath::DegreesToRadians(W[2]);
		Up += W[1] * FMath::Sin((P.X * FMath::Cos(A) + P.Y * FMath::Sin(A)) * K - FMath::Sqrt(981. * K) * SeaClock);
	}
	double Floor;
	const double Room = Ground(P.X, P.Y, Floor) ? FMath::Clamp((SeaLevel - Floor) / 320., .12, 1.) : 1.; // the shallows take them down
	return Up * Room * (.5 + 1.5 * Rough);
}

double AWWIsland::Surface(FVector P) const
{
	if (const int32 Lake = Read(3, P); Lake > 0 && Lakes.IsValidIndex(Lake - 1)) return Lakes[Lake - 1].Z;
	return P.Z < SeaLevel + 90 ? SeaLevel + Wave(P) : Nowhere;
}

double AWWIsland::Over(const UObject* World, FVector P)
{
	double Level = Nowhere;
	if (const auto* Brook = AWWStream::Of(World, P)) if (const float Deep = Brook->Depth(P); Deep > 0.f) Level = P.Z + Deep;
	if (const auto* Isle = Of(World)) if (const double Still = Isle->Surface(P); Still > P.Z) Level = FMath::Max(Level, Still);
	return Level;
}

void AWWIsland::Splash(AActor* Whose, FVector At, int32 Drops, float Size)
{
	WWSplash(Whose, At, Drops, Size);
}

bool AWWIsland::ByLake(FVector P, double Room) const
{
	for (int32 I = 0; I < 9; I++)
	{
		const FVector Q = P + (I ? FRotator(0, 45. * I, 0).Vector() * Room : FVector::ZeroVector);
		if (const int32 Lake = Read(3, Q); Lake > 0 && Lakes.IsValidIndex(Lake - 1) && P.Z - Lakes[Lake - 1].Z < 150. && P.Z > Lakes[Lake - 1].Z - 60.) return true;
	}
	return false;
}

bool AWWIsland::Ground(double X, double Y, double& Z) const
{
	if (!Land.IsValid()) return false;
	const TOptional<float> H = Land->GetHeightAtLocation(FVector(X, Y, 0));
	if (!H.IsSet()) return false;
	Z = H.GetValue();
	return true;
}

// The land is drawn coarser with distance, piece by piece (126 m each), and slides from one shape to the next as the eye moves; what stands on it was set
// down on the full shape and stays. The map was saved with a screen size of 1.2 (the engine's own is .5): a piece left its full shape some 70 m from its
// middle, so hills rose and sank as one walked, by up to a metre close by and ten far off, and rocks showed daylight under them. Now a piece keeps its full
// shape to some 330 m, and no point of it is drawn a pixel off on a 1440 lines screen (99 in 100, 90 degree lens). It costs triangles: 2.2 million in view, not .2.
// The numbers are read when a piece is made ready for drawing, so all are made ready anew: at the start, and when the player changes the view distance.
void AWWIsland::KeepShape()
{
	static const bool bOld = FParse::Param(FCommandLine::Get(), TEXT("wwoldland")); // dev: as it was, to compare
	const int32 Level = FMath::Clamp(Scalability::GetQualityLevels().ViewDistanceQuality, 0, 3);
	if (bOld || Level <= ShapeLevel) return; // finer at once, coarser only at the next start: the picture lowers this level by itself where frames are missing, and the hills would sink before the eye
	ShapeLevel = Level;
	// where a piece leaves its full shape (its size on the screen), how much further off it has become the next one, and how much further each one after that
	static constexpr float Shape[4][3] = { { .5f, 1.25f, 3.f }, { .35f, 1.25f, 3.f }, { .25f, 2.f, 3.f }, { .25f, 2.f, 3.f } };
	for (TActorIterator<ALandscapeProxy> A(GetWorld()); A; ++A)
	{
		UE_LOG(LogTemp, Display, TEXT("WW land: %s kept its shape down to %.2f of the screen (%.2f, %.2f), now %.2f (%.2f, %.2f)"), *A->GetName(), A->LOD0ScreenSize, A->LOD0DistributionSetting, A->LODDistributionSetting, Shape[Level][0], Shape[Level][1], Shape[Level][2]);
		A->LOD0ScreenSize = Shape[Level][0];
		A->LOD0DistributionSetting = Shape[Level][1];
		A->LODDistributionSetting = Shape[Level][2];
		A->MarkComponentsRenderStateDirty();
	}
}

// Every half minute, and with -wwlandlog every three seconds: a piece can be no finer than what is loaded of its picture of heights. How many near the eye are short of it?
void AWWIsland::LandLog(FVector At) const
{
#if !UE_BUILD_SHIPPING // the players' build writes no such line, and went over all the land for it
	int32 Near1 = 0, Short = 0, Worst = 0;
	if (Land.IsValid()) for (ULandscapeComponent* Piece : Land->LandscapeComponents)
	{
		if (!Piece || FVector::DistSquared2D(Piece->Bounds.Origin, At) > FMath::Square(30000.)) continue;
		const UTexture2D* Heights = Piece->GetHeightmap();
		if (!Heights) continue;
		const int32 Less = Heights->GetNumMips() - Heights->GetNumResidentMips();
		Near1++; Short += Less > 0; Worst = FMath::Max(Worst, Less);
	}
	UE_LOG(LogTemp, Display, TEXT("WW land: %d pieces within 300 m of %s, %d without their finest heights, %d steps short at worst"), Near1, *At.ToCompactString(), Short, Worst);
#endif
}

// ---------------------------------------------------------------- the water
void AWWIsland::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Lay();
}

void AWWIsland::Lay()
{
	for (auto& S : Sheets) if (S) S->DestroyComponent();
	Sheets.Reset(); Skins.Reset(); Sea = nullptr;
	auto Put = [&](UStaticMesh* M, UMaterialInterface* Mat, FVector At) -> UStaticMeshComponent*
	{
		if (!M || !Mat) return nullptr;
		auto* S = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		S->SetMobility(EComponentMobility::Movable);
		S->SetStaticMesh(M);
		S->SetCastShadow(false);
		S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		S->bReceivesDecals = false;
		S->bAffectDistanceFieldLighting = S->bAffectDynamicIndirectLighting = false;
		S->BoundsScale = 1.02f;
		S->SetupAttachment(RootComponent);
		S->RegisterComponent();
		S->SetWorldLocation(At);
		if (auto* Skin = S->CreateDynamicMaterialInstance(0, Mat)) Skins.Add(Skin);
		Sheets.Add(S);
		return S;
	};
	Sea = Put(SeaSheet, SeaSkin, FVector(0, 0, SeaLevel));
	for (int32 I = 0; I < LakeSheets.Num() && I < Lakes.Num(); I++) Put(LakeSheets[I], LakeSkin, FVector(Lakes[I].X, Lakes[I].Y, Lakes[I].Z));
}

void AWWIsland::BeginPlay()
{
	const FWWStep Step1(TEXT("the island's beginning"));
	using namespace WWPlanting;
	Super::BeginPlay();
	if (Sheets.IsEmpty()) Lay();
	for (TActorIterator<ALandscapeProxy> A(GetWorld()); A; ++A) if (A->GetLandscapeInfo()) { Land = *A; break; }
	KeepShape();
	// Near the eye too a piece is drawn no finer than what is loaded of its picture of heights, and that is streamed like any other picture. With its finest step
	// missing the crests of the banks were cut off while grass, pebbles and boulders stood on the true ones, 20 to 60 cm in the air, and the water's edge had
	// teeth (0.9.3 b10, bugs 332 and 336). All of them stay in memory now, some 90 MB of the video card's.
	if (Land.IsValid()) for (ULandscapeComponent* Piece : Land->LandscapeComponents)
		if (UTexture2D* Heights = Piece ? Piece->GetHeightmap() : nullptr) Heights->bForceMiplevelsToBeResident = true;
	Tiles.SetNum(Kinds().Num());
	// dev: what the relief of pebbles and rubble costs (Tools/look.ps1 -Sets dlss,nostones); only this run's copy of the two sorts is emptied
	if (FParse::Param(FCommandLine::Get(), TEXT("wwnostones"))) for (const TCHAR* Sort : { TEXT("/Game/Genesis/Island/GT_IsleShingle.GT_IsleShingle"), TEXT("/Game/Genesis/Island/GT_IsleScree.GT_IsleScree") })
		if (auto* Grass = LoadObject<ULandscapeGrassType>(nullptr, Sort)) Grass->GrassVarieties.Reset();
	// The grass that the last rows of the list have taken the place of; again only this run's copy. Not inside the editor, where the asset itself would be changed.
	static const TPair<const TCHAR*, const TCHAR*> Moved[] = { { TEXT("IsleLitter"), TEXT("SM_Branch") }, { TEXT("IsleFloor"), TEXT("TwigClump") }, { TEXT("IslePebble"), TEXT("") } }; // "": all of it
	if (!GIsEditor) for (const auto& Sort : Moved)
		if (auto* Grass = LoadObject<ULandscapeGrassType>(nullptr, *FString::Printf(TEXT("/Game/Genesis/Island/GT_%s.GT_%s"), Sort.Key, Sort.Key)))
			Grass->GrassVarieties.RemoveAll([&](const FGrassVariety& V) { return !*Sort.Value || (V.GrassMesh && V.GrassMesh->GetName().Contains(Sort.Value)); });
	// Each stands square on the very triangle under it. By default it leans to a smooth normal made of its neighbours, and on a sharp crest that lifted one side of a tuft.
	if (!GIsEditor) for (const TCHAR* Sort : { TEXT("IsleShort"), TEXT("IsleTall"), TEXT("IsleDry"), TEXT("IsleFloor"), TEXT("IsleLitter"), TEXT("IsleShingle"), TEXT("IsleScree") })
		if (auto* Grass = LoadObject<ULandscapeGrassType>(nullptr, *FString::Printf(TEXT("/Game/Genesis/Island/GT_%s.GT_%s"), Sort, Sort)))
			for (FGrassVariety& V : Grass->GrassVarieties) V.bAlignToTriangleNormals = true;
	// Every model is fetched now and held. Fetched at the first tile that wanted it, it stopped the walk into each new wood, and again
	// whenever the last tile of its kind had been left behind and the engine had thrown it out.
	const double Fetching = FPlatformTime::Seconds();
	Looks.SetNum(Kinds().Num());
	for (int32 K = 0; K < Kinds().Num(); K++) for (const TCHAR* Path : Kinds()[K].Meshes)
	{
		FString Folder, Name, Full = FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"), Path, Path, Path);
		if (FString(Path).Split(TEXT("/"), &Folder, &Name)) Full = FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"), *Folder, *Name, *Name);
		if (auto* M = LoadObject<UStaticMesh>(nullptr, *Full)) { Looks[K].Add(M); Held.AddUnique(M); }
	}
	UE_LOG(LogTemp, Display, TEXT("WW island: %d models of plants and stones fetched, %.0f ms"), Held.Num(), 1000 * (FPlatformTime::Seconds() - Fetching));
	const double From = FPlatformTime::Seconds();
	for (int32 K = 0; K < Kinds().Num(); K++)
	{
		if (Kinds()[K].Cull > 0) continue;
		const int32 Most = FMath::CeilToInt32(Side * Step / 2 / Wide(Kinds()[K]));
		for (int32 Y = -Most; Y < Most; Y++) for (int32 X = -Most; X < Most; X++) Plant(K, FIntPoint(X, Y));
	}
	int32 Trees = 0, Handfuls = 0;
	for (const auto& Kind : Tiles) for (const auto& T : Kind) for (const auto& C : T.Value) if (C.IsValid()) { Trees += C->GetInstanceCount(); Handfuls++; }
	UE_LOG(LogTemp, Display, TEXT("WW island: %d trees set out in %d handfuls, %.0f ms; %d beds, %d places, %d lakes, land %s, maps %d"), Trees, Handfuls, 1000 * (FPlatformTime::Seconds() - From), BedAt.Num(), PlaceAt.Num(), Lakes.Num(), Land.IsValid() ? TEXT("found") : TEXT("MISSING"), Maps.Num());
	// The sea is heard from its nearest shore: a slow wash, and the breaking waves over it.
	static const TCHAR* Heard[] = { TEXT("/Game/Audio/sea_surf.sea_surf"), TEXT("/Game/Audio/sea_rocks.sea_rocks") };
	for (const TCHAR* Path : Heard)
		if (auto* Wave1 = LoadObject<USoundWave>(nullptr, Path))
		{
			Wave1->bLooping = true;
			auto* V = NewObject<UAudioComponent>(this);
			V->bAutoActivate = false;
			V->SetSound(Wave1);
			V->AttenuationSettings = WWReach(EWWReach::Water);
			V->SetUsingAbsoluteLocation(true);
			V->SetVolumeMultiplier(.001f);
			V->RegisterComponent();
			V->Play();
			Voices.Add(V);
		}
}

void AWWIsland::Tick(float Dt)
{
	const FWWStep Timed1(TEXT("the island"));
	Super::Tick(Dt);
	SeaClock += Dt;
	for (auto& S : Skins) if (S) { S->SetScalarParameterValue("Clock", SeaClock); S->SetScalarParameterValue("Rough", Rough); S->SetScalarParameterValue("Rain", Rain); S->SetScalarParameterValue("Sun", Sun); }
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Eye) return;
	const FVector At = Eye->GetCameraLocation();
	// The sheet is fine under the eye and coarse far out, so it goes along. In steps, or its corners would crawl over the waves.
	if (Sea) Sea->SetWorldLocation(FVector(FMath::GridSnap(At.X, 200.), FMath::GridSnap(At.Y, 200.), SeaLevel));
	if ((LookClock -= Dt) <= 0) { LookClock = .3f; Look(At); KeepShape(); }
	static const bool bLandLog = FParse::Param(FCommandLine::Get(), TEXT("wwlandlog"));
	if ((LogClock -= Dt) <= 0) { LogClock = bLandLog ? 3.f : 30.f; LandLog(At); }
	// A tile of moss has some hundred places, each looked at on its own: whole, it took several frames' worth of time, and a walk stumbled over every one.
	for (const double Until = FPlatformTime::Seconds() + .0012; (Begun.Kind >= 0 || !Queue.IsEmpty()) && FPlatformTime::Seconds() < Until;)
	{
		const auto Next = Begun.Kind >= 0 ? TPair<int32, FIntPoint>(Begun.Kind, Begun.Tile) : Queue.Pop(EAllowShrinking::No);
		if (Begun.Kind < 0 && Tiles[Next.Key].Contains(Next.Value)) continue;
		const double Began = FPlatformTime::Seconds();
		Plant(Next.Key, Next.Value, Until);
		if (const double Took = 1000 * (FPlatformTime::Seconds() - Began); Took > 4) UE_LOG(LogTemp, Display, TEXT("WW island: a tile of kind %d took %.1f ms"), Next.Key, Took); // a tile of groups is never cut in two, and no row of the others: this is what a walk stumbles over
	}
	if (Voices.IsEmpty()) return;
	if ((ShoreClock -= Dt) <= 0)
	{
		ShoreClock = .5f; Near = 1e6f;
		for (int32 A = 0; A < 24; A++) for (float Far = 0; Far < FMath::Min(Near, 30000.f); Far += 500 + Far * .06f)
			if (const FVector P = At + FRotator(0, 15.f * A, 0).Vector() * Far; Biome(P) == EWWBiome::Sea) { Near = Far; ShoreAt = FVector(P.X, P.Y, SeaLevel); break; }
	}
	for (int32 I = 0; I < Voices.Num(); I++)
	{
		const float Loud = (I ? .5f + Rough : .8f) * FMath::GetMappedRangeValueClamped(FVector2f(1500.f, I ? 12000.f : 26000.f), FVector2f(1.f, 0.f), Near + .5f * float(FMath::Abs(At.Z - SeaLevel)));
		Voices[I]->SetWorldLocation(FMath::VInterpTo(Voices[I]->GetComponentLocation(), ShoreAt, Dt, 2.f));
		Voices[I]->SetVolumeMultiplier(FMath::Max(.001f, WWDuck * Loud));
	}
}

// ---------------------------------------------------------------- planting
bool AWWIsland::WaitsFor(int32 Kind, FIntPoint Tile, FVector At) const // is the player near enough to see it?
{
	using namespace WWPlanting;
	const double W = Wide(Kinds()[Kind]);
	const FBox2D Box(FVector2D(Tile.X, Tile.Y) * W, FVector2D(Tile.X + 1, Tile.Y + 1) * W);
	if (Kinds()[Kind].Ways & Vale && (!SideOf || !Box.Intersect(FBox2D(FVector2D(ValeX - Half, ValeY - Half), FVector2D(ValeX + Half, ValeY + Half))))) return false;
	return Box.ComputeSquaredDistanceToPoint(FVector2D(At)) < FMath::Square(double(Kinds()[Kind].Cull));
}

void AWWIsland::Look(FVector At)
{
	const FWWStep Step1(TEXT("which plants are near"));
	using namespace WWPlanting;
	Queue.Reset();
	for (int32 K = 0; K < Kinds().Num(); K++)
	{
		const double Cull = Kinds()[K].Cull, W = Wide(Kinds()[K]);
		if (Cull <= 0) continue;
		for (auto It = Tiles[K].CreateIterator(); It; ++It) // what has been left well behind goes
		{
			const FVector2D Mid = FVector2D(It.Key().X + .5, It.Key().Y + .5) * W;
			if (FVector2D::Distance(Mid, FVector2D(At)) < Cull * 1.2 + W * 1.2) continue;
			for (const auto& C : It.Value()) if (C.IsValid()) C->DestroyComponent();
			It.RemoveCurrent();
		}
		const FIntPoint A(FMath::FloorToInt32((At.X - Cull) / W), FMath::FloorToInt32((At.Y - Cull) / W)), B(FMath::FloorToInt32((At.X + Cull) / W), FMath::FloorToInt32((At.Y + Cull) / W));
		for (int32 Y = A.Y; Y <= B.Y; Y++) for (int32 X = A.X; X <= B.X; X++)
			if (const FIntPoint T(X, Y); !Tiles[K].Contains(T) && WaitsFor(K, T, At)) Queue.Emplace(K, T);
	}
	auto Far = [&](const TPair<int32, FIntPoint>& T) { return FVector2D::DistSquared(FVector2D(T.Value.X + .5, T.Value.Y + .5) * Wide(Kinds()[T.Key]), FVector2D(At)); };
	Queue.Sort([&](const TPair<int32, FIntPoint>& A, const TPair<int32, FIntPoint>& B) { return Far(A) > Far(B); }); // the nearest is taken from the end
}

bool AWWIsland::Settle(FVector At, double For)
{
	if (Tiles.IsEmpty()) return true;
	const double Until = FPlatformTime::Seconds() + For;
	Finish();
	Look(At);
	while (!Queue.IsEmpty())
	{
		const auto Next = Queue.Pop(EAllowShrinking::No);
		Plant(Next.Key, Next.Value);
		if (FPlatformTime::Seconds() > Until) return Queue.IsEmpty();
	}
	return true;
}

void AWWIsland::Wants(TArray<FSoftObjectPath>& Into)
{
	for (const auto& Kind : WWPlanting::Kinds()) for (const TCHAR* Path : Kind.Meshes)
	{
		FString Folder, Name, Full = FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"), Path, Path, Path);
		if (FString(Path).Split(TEXT("/"), &Folder, &Name)) Full = FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"), *Folder, *Name, *Name);
		Into.AddUnique(FSoftObjectPath(Full));
	}
}

void AWWIsland::Mow(const FBox& Under, bool bTrees)
{
	using namespace WWPlanting;
	Finish(); // or what was reckoned before the building stood would come up through its floor
	for (int32 K = 0; K < Tiles.Num(); K++)
	{
		if (Kinds()[K].Ways & Hard || (!bTrees && (Kinds()[K].Cull <= 0 || Kinds()[K].Ways & Tree))) continue;
		const double W = Wide(Kinds()[K]);
		for (int32 Y = FMath::FloorToInt32(Under.Min.Y / W); Y <= FMath::FloorToInt32(Under.Max.Y / W); Y++) for (int32 X = FMath::FloorToInt32(Under.Min.X / W); X <= FMath::FloorToInt32(Under.Max.X / W); X++)
			if (const FTile* Here = Tiles[K].Find(FIntPoint(X, Y))) for (const auto& C : *Here) if (C.IsValid() && (!(Kinds()[K].Ways & Many) || C->GetCollisionEnabled() == ECollisionEnabled::NoCollision)) // of a group its bushes, not its rocks
				for (int32 I : C->GetInstancesOverlappingBox(Under, true))
					if (FTransform At; C->GetInstanceTransform(I, At, true)) { At.SetScale3D(FVector(.001)); C->UpdateInstanceTransform(I, At, true, true, true); }
	}
}

bool AWWIsland::Open(FVector P, bool bBig) const
{
	if (bBig)
	{
		for (const FVector4& B : BedAt) if (FMath::Square(P.X - B.X) + FMath::Square(P.Y - B.Y) < FMath::Square(B.W + 350)) return false;
		for (const FVector& Q : PlaceAt) if (FMath::Square(P.X - Q.X) + FMath::Square(P.Y - Q.Y) < FMath::Square(1700.)) return false;
	}
	return !Taken || !Taken(P, bBig ? 200.f : 70.f);
}

void AWWIsland::Set(UStaticMesh* Mesh, const TArray<FTransform>& At, bool bHard, bool bShade, float Cull, FTile& Mine)
{
	if (At.IsEmpty()) return;
	auto* C = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
	C->SetMobility(EComponentMobility::Static);
	C->SetStaticMesh(Mesh);
	C->SetCollisionProfileName(bHard ? TEXT("BlockAll") : TEXT("NoCollision"));
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	C->SetCastShadow(bShade);
	C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid; // as MakeSolid does with every plant
	C->WorldPositionOffsetDisableDistance = Cull > 0 && Cull < 12000 ? 2500 : 6000; // no one sees a leaf stir further off
	C->bReceivesDecals = bHard;
	WWNearMask(C, true);
	// The low cover (thousands of patches round the eye) stays out of the ray traced scene: what bounces off a leaf of sorrel nobody sees. -wwplantrays: in, to compare.
	static const bool bRays = FParse::Param(FCommandLine::Get(), TEXT("wwplantrays"));
	if (!bRays && Cull > 0 && Cull <= 10000) C->bVisibleInRayTracing = C->bAffectDistanceFieldLighting = C->bAffectDynamicIndirectLighting = false;
	if (Cull > 0) C->SetCullDistances(int32(Cull * .7f), int32(Cull));
	C->SetupAttachment(RootComponent);
	C->AddInstances(At, false, true);
	C->RegisterComponent();
	Mine.Add(C);
	if (OnTile) OnTile(C);
}

FVector AWWIsland::Tilt(FVector P, double Reach) const
{
	double East, West, South, North;
	if (!Ground(P.X + Reach, P.Y, East) || !Ground(P.X - Reach, P.Y, West) || !Ground(P.X, P.Y + Reach, South) || !Ground(P.X, P.Y - Reach, North)) return FVector::UpVector;
	return FVector(West - East, North - South, 2 * Reach).GetSafeNormal();
}

double AWWIsland::Hangs(const FBoxSphereBounds& B, const FTransform& At, bool bLevel) const
{
	double Most = 0;
	for (int32 I = 0; I < 8; I++)
	{
		const double A = I * PI / 4, Out1 = .84;
		const FVector Edge = At.TransformPosition(B.Origin + FVector(Out1 * FMath::Cos(A) * B.BoxExtent.X, Out1 * FMath::Sin(A) * B.BoxExtent.Y, -B.BoxExtent.Z));
		double Under = 0;
		if (bLevel || Ground(Edge.X, Edge.Y, Under)) Most = FMath::Max(Most, Edge.Z - Under);
	}
	return Most;
}

double AWWIsland::Loose(const UStaticMesh* Mesh, const FTransform& At) const
{
	double Most = -1e9, Under = 0;
	if (const TArray<FVector>* Feet = WWPlanting::Feet(Mesh)) for (const FVector& Foot : *Feet)
	{
		const FVector P = At.TransformPosition(Foot);
		if (Ground(P.X, P.Y, Under)) Most = FMath::Max(Most, P.Z - FMath::Max(Under, SeaLevel)); // under water nobody sees it
	}
	return Most;
}

void AWWIsland::Finish()
{
	if (Begun.Kind >= 0) Plant(Begun.Kind, Begun.Tile);
}

bool AWWIsland::Plant(int32 Kind, FIntPoint Tile, double Until)
{
	const FWWStep Step1(TEXT("planting"));
	using namespace WWPlanting;
	const FWWKind& K = Kinds()[Kind];
	const bool bGoesOn = Begun.Kind == Kind && Begun.Tile == Tile;
	if (bGoesOn && !Tiles[Kind].Contains(Tile)) { Begun = FBegun(); return true; } // left behind before it was whole (Look)
	auto& Mine = Tiles[Kind].FindOrAdd(Tile);
	if (K.Ways & Many) { PlantGroups(Kind, Tile, Mine); return true; }
	const int32 N = FMath::RoundToInt32(Wide(K) / K.Pitch);
	const auto& Models = Looks[Kind];
	if (Models.IsEmpty()) { UE_LOG(LogTemp, Error, TEXT("WW island: no model for plant %d"), Kind); return true; }
	if (!bGoesOn) { Begun = FBegun(); Begun.Kind = Kind; Begun.Tile = Tile; Begun.Mesh.SetNum(Models.Num()); }
	auto& Mesh = Begun.Mesh;
	auto Whole = [&](int32 M) { const FString Is = Models[M]->GetName(); return Is.Contains(TEXT("SeaRock")) || Is.Contains(TEXT("MountainRock")) || Is.Contains(TEXT("SeaStack")); }; // closed all round, with a foot some metres under its zero
	// What stands on a stem: trees, and our own young and dead ones. Their origin is the ground, and the roots spread there and run on into it.
	TArray<bool, TInlineAllocator<8>> Stem;
	for (const auto& Look : Models)
	{
		const FString Is = Look->GetName();
		Stem.Add((K.Ways & Tree) || Is.StartsWith(TEXT("GX_Tree_")) || Is.StartsWith(TEXT("GX_DeadTree")) || Is.StartsWith(TEXT("GX_Pine")) || Is.StartsWith(TEXT("GX_Fir")) || Is.StartsWith(TEXT("GX_Spruce")));
	}
	const bool bBig = (K.Ways & (Tree | Hard)) != 0;
	const int32 Rich = K.Ways & Covers ? Scalability::GetQualityLevels().FoliageQuality : 3; // a weak computer has half of the cover, the weakest none
	if (Rich <= 0) { Begun = FBegun(); return true; }
	const double Stray = K.Ways & Covers ? .4 : .74;
	const int32 Lamp = PlaceKind.IndexOfByKey(FName("LampRock"));
	for (; Begun.Row < N; Begun.Row++) for (int32 I = Tile.X * N, J = Tile.Y * N + Begun.Row; I < (Tile.X + 1) * N; I++)
	{
		if (I == Tile.X * N && Begun.Row > 0 && FPlatformTime::Seconds() > Until) return false; // a row is done whole; every place has its own numbers, so it does not matter when its turn comes
		FWWChance R(Kind + 1, I, J);
		const double X = (I + .5 + Stray * (R() - .5f)) * K.Pitch, Y = (J + .5 + Stray * (R() - .5f)) * K.Pitch;
		if (const double In = Half - FMath::Max(FMath::Abs(X - ValeX), FMath::Abs(Y - ValeY)); K.Ways & Vale ? In < 60 : In > (K.Ways & Faces ? -2500 : -60)) continue;
		FVector P(X, Y, 0);
		const EWWBiome Here = K.Ways & Vale ? SideOf(P, R()) : Biome(P);
		float Chance = K.Want[int32(Here)];
		if (Chance <= 0) continue;
		if (K.Ways & Clumps) Chance *= FMath::SmoothStep(-.42f, .38f, FMath::PerlinNoise2D(FVector2D(X + 777. * Kind, Y) / 3300.) + .35f * FMath::PerlinNoise2D(FVector2D(X, Y + 991. * Kind) / 900.)) * 1.5f; // in stands, with glades between
		if (Rich == 1) Chance *= .5f;
		if (bBig) for (const FVector& F : Flats) if (FMath::Square(X - F.X) + FMath::Square(Y - F.Y) < FMath::Square(F.Z * .85)) { Chance *= .22f; break; } // room to build
		if (R() >= Chance) continue;
		const double Far = K.Ways & Faces ? 450 : 90; // what is large asks the land at large
		double Z, Zx, Zy;
		if (!Ground(X, Y, Z) || !Ground(X + Far, Y, Zx) || !Ground(X, Y + Far, Zy)) continue;
		const FVector Up = FVector(Z - Zx, Z - Zy, Far).GetSafeNormal();
		P.Z = Z;
		if (Up.Z < K.Slope || Up.Z > K.Least) continue;
		if (K.Ways & Blown && Snow(P) < .5f) continue; // a drift on bare rock looked like a white stone
		if (K.Ways & Wades) // with its feet in still water, or beside it
		{
			const int32 Lake = Read(3, P);
			if (!Lake || !Lakes.IsValidIndex(Lake - 1) || Lakes[Lake - 1].Z - Z > 55 || Z - Lakes[Lake - 1].Z > 25) continue;
			if (FMath::PerlinNoise2D(FVector2D(X, Y) / 2600.) < -.08f) continue; // here and there the shore is open
		}
		else if (K.Ways & Coast)
		{
			if (Z > SeaLevel + 1300 || Z < SeaLevel - 500) continue;
			if (Here == EWWBiome::Sea && PlaceAt.ContainsByPredicate([&](const FVector& Q) { return FVector::DistSquared2D(Q, P) < FMath::Square(20000.); })) continue; // clear water where the boats come in
		}
		else if (Z < SeaLevel + 40 || Read(3, P) || Wet(P) > (bBig ? .55f : .93f)) continue; // on dry land, and no trunk in a river
		if (K.Ways & Vale && Here != EWWBiome::Fen) // the vale's mud and gravel are patches of its ground, which only the ground itself knows
		{
			TArray<FHitResult> Hits;
			FCollisionQueryParams Ask(NAME_None, false, this);
			Ask.bReturnPhysicalMaterial = true;
			GetWorld()->LineTraceMultiByObjectType(Hits, P + FVector(0, 0, 60), P - FVector(0, 0, 60), FCollisionObjectQueryParams(ECC_WorldStatic), Ask);
			if (Z < -95 || Hits.ContainsByPredicate([](const FHitResult& Hit) { const FName Soil = Hit.PhysMaterial.IsValid() ? Hit.PhysMaterial->GetFName() : NAME_None; return Soil == "PM_Mud" || Soil == "PM_Gravel"; })) continue;
		}
		if (!Open(P, bBig)) continue;
		const int32 Which = FMath::Min(Models.Num() - 1, int32(R() * Models.Num()));
		const FBoxSphereBounds Box = Models[Which]->GetBounds();
		const float High = Here == EWWBiome::Snow || Here == EWWBiome::Mountain ? .55f : 1.f; // the cold keeps trees low
		float Size = K.Small + (K.Big - K.Small) * .5f * (R() + R());
		// A tree stands on its origin: what of its foot reaches deeper than a hand is meant to be in the ground (Tools/fir_bark.py).
		// So does the cover of the ground: set down on the tip of its one deepest drooping blade, a patch of heather or sedge stood a hand's breadth in the air.
		auto Bottom = [&](const FBoxSphereBounds& B) { const double Z0 = B.Origin.Z - B.BoxExtent.Z; return K.Ways & Tree ? FMath::Max(Z0, -20.) : K.Ways & Covers ? FMath::Max(Z0, -1.5) : Z0; };
		if (K.Small > 20) Size *= (K.Ways & Tree ? High : 1.f) / float(Box.Origin.Z + Box.BoxExtent.Z - Bottom(Box));
		const float Thick = K.Ways & Old ? Size * R.In(2.1f, 2.6f) : Size;
		const float Yaw = K.Ways & Faces ? float(FMath::RadiansToDegrees(FMath::Atan2(Up.Y, Up.X))) + R.In(-14, 14) : K.Ways & Blown ? R.In(-12, 12) : R.In(0, 360); // the wind that heaps the snow comes from the west
		const float Lean = K.Ways & Leans ? 11.f : K.Ways & Faces ? 4.f : 2.5f;
		FQuat Turn = FQuat(FVector::UpVector, FMath::DegreesToRadians(Yaw));
		if (K.Ways & (Lies | Covers)) Turn = FQuat::FindBetweenNormals(FVector::UpVector, Tilt(P, FMath::Clamp(.6 * Box.BoxExtent.Size2D() * Thick, 40., 900.))) * Turn;
		else Turn = FRotator(R.In(-Lean, Lean), 0, R.In(-Lean, Lean)).Quaternion() * Turn;
		if (K.Ways & Coast) P.Z = SeaLevel + 60; // the sea cliffs stand in the water
		// How model M stands here at so many times its size. False: it would hang in the air, or show the open back of a scanned cliff.
		auto Stands = [&](int32 M, float Times, FTransform& Out)
		{
			const FBoxSphereBounds B = Models[M]->GetBounds();
			const float Tall = Size * Times, Wide1 = Thick * Times;
			Out = FTransform(Turn, P - Turn.GetUpVector() * Bottom(B) * Tall - FVector(0, 0, K.Sink * (K.Small > 20 ? 1.f : Tall) + (1 - Up.Z) * (K.Ways & Tree ? 60 : 0)), FVector(Wide1, Wide1, Tall));
			if (Stem[M] && !(K.Ways & Lies)) // set down on their lowest point they stood up to half a metre high, on the tips of their roots; on a slope the side that looks down needs more
			{
				const double Fall = FMath::Min(FMath::Sqrt(FMath::Max(0., 1 - Up.Z * Up.Z)) / FMath::Max(.3, Up.Z), .8);
				const double Foot = (Models[M]->GetName().StartsWith(TEXT("GX_")) ? 3 : 10) * Tall + 55 * Fall * FMath::Min(Tall, 1.5f);
				if (const double Rise = Out.GetLocation().Z - (P.Z - Foot); Rise > 0) Out.AddToTranslation(FVector(0, 0, -Rise)); // only ever down; a felled one is known by its place (UGenesisSave::SameTree)
			}
			if (K.Ways & Covers) // two metres and a half wide and flat: over an edge its rim hung in the air. It goes down until it touches all round, and is left out where that would bury it
			{
				if (Up.Z > .995) return true;
				double Gap = 0, Under = 0;
				for (int32 I1 = 0; I1 < 8; I1++)
				{
					const double A = I1 * PI / 4;
					const FVector Rim = Out.TransformPosition(FVector(B.Origin.X + .84 * FMath::Cos(A) * B.BoxExtent.X, B.Origin.Y + .84 * FMath::Sin(A) * B.BoxExtent.Y, 0));
					if (Ground(Rim.X, Rim.Y, Under)) Gap = FMath::Max(Gap, Rim.Z - Under);
				}
				if (Gap > 18) return false;
				Out.AddToTranslation(FVector(0, 0, -Gap));
				return true;
			}
			const double Height = 2 * B.BoxExtent.Z * Tall;
			// Whatever lies on a broad foot, a stone, a root, a fallen trunk: its whole rim goes into the ground. What stands on a stem has a box as wide as its crown, and is left alone.
			if (K.Ways & Tree || Height > 2.4 * B.BoxExtent.Size2D() * Wide1 || B.BoxExtent.Size2D() * Wide1 < 35) return true;
			if (!(K.Ways & (Hard | Lies))) return true;
			if (K.Ways & Lies || B.BoxExtent.Size2D() * Wide1 < 220)
			{
				const double Edge = Models[M]->GetName().StartsWith(TEXT("GX_")) ? 3 * Tall : -FMath::Min(12., .1 * Height); // an open sheet goes right in; under a boulder's round side a hand of shade may stay
				const double Gap = FMath::Max(Hangs(B, Out), Loose(Models[M], Out) + Edge);
				if (Gap > FMath::Max(12., Height * .62)) return false;
				Out.AddToTranslation(FVector(0, 0, -Gap));
				return true;
			}
			if (Whole(M)) Out.SetLocation(FVector(P.X, P.Y, K.Ways & Coast ? SeaLevel : P.Z - 40. * Tall));
			auto Over = [&](double Front, double Aside) // so high is that point of its foot above the ground; below 0: under it
			{
				const FVector Edge = Out.TransformPosition(B.Origin + FVector(Front * B.BoxExtent.X, Aside * B.BoxExtent.Y, -B.BoxExtent.Z));
				double Under = Edge.Z;
				Ground(Edge.X, Edge.Y, Under);
				return Edge.Z - Under;
			};
			if (!(K.Ways & Coast)) // a slab on a ridge goes down until its foot is in the ground, unless that would bury it
			{
				const double Gap = FMath::Max(Hangs(B, Out), Loose(Models[M], Out) + 3 * Tall);
				if (Gap > Height * .62) return false;
				Out.AddToTranslation(FVector(0, 0, -Gap));
				if (!Whole(M) && Out.TransformPosition(B.Origin + FVector(0, 0, B.BoxExtent.Z)).Z - P.Z < .45 * Height) return false; // with its ends in the ground too little of it would be left to see
			}
			else if (Whole(M)) // in water deeper than its foot is long it hung over the bottom
			{
				double Rest = 1e9;
				for (int32 I = 0; I <= 8; I++)
				{
					const double A = I * PI / 4, Out1 = I < 8 ? .5 : 0.;
					Rest = FMath::Min(Rest, Over(Out1 * FMath::Cos(A), Out1 * FMath::Sin(A)));
				}
				if (Rest > Height * .3) return false;
				if (Rest > 0) Out.AddToTranslation(FVector(0, 0, -Rest - 20));
			}
			else if (const double Gap = Loose(Models[M], Out); Gap > 0)
			{
				if (Gap > Height * .3) return false;
				Out.AddToTranslation(FVector(0, 0, -Gap));
			}
			if (K.Ways & Faces && !Whole(M)) for (double Aside : { -.8, -.4, 0., .4, .8 }) if (Over(-.8, Aside) > -.5 * Height) return false; // land must lie behind it, all along
			return true;
		};
		FTransform Spot;
		// The crown of the lighthouse's rock is bare: the wood that stood on it hid the tower from every shore (390). No top rises over the line from its door to the water a kilometre off.
		if (Stem[Which] && PlaceKind.IsValidIndex(Lamp) && FVector::DistSquared2D(P, PlaceAt[Lamp]) < FMath::Square(27000.))
		{
			if (Stands(Which, 1.f, Spot) && Spot.TransformPosition(Box.Origin + FVector(0, 0, Box.BoxExtent.Z)).Z < PlaceAt[Lamp].Z + 200 - .035 * FVector::Dist2D(P, PlaceAt[Lamp])) Mesh[Which].Add(Spot);
			continue;
		}
		if (!(K.Ways & Faces)) { if (Stands(Which, 1.f, Spot)) Mesh[Which].Add(Spot); continue; }
		bool bFits = false;
		for (float Times : { 1.f, .7f, .5f }) for (int32 M = 0; M < Models.Num() && !bFits; M++) // a long cliff seldom fits a crooked coast: then another, or a smaller one
			if (const int32 One = (Which + M) % Models.Num(); Stands(One, Times, Spot)) { bFits = true; Mesh[One].Add(Spot); }
	}
	while (Begun.Laid < Models.Num())
	{
		const int32 I = Begun.Laid++;
		Set(Models[I], Mesh[I], (K.Ways & Hard) != 0, (K.Ways & Shade) != 0, K.Cull, Mine);
		if (Begun.Laid < Models.Num() && FPlatformTime::Seconds() > Until) return false;
	}
	Begun = FBegun();
	return true;
}

// A group is copied whole to a place and turned; then every piece looks for its own ground, and one that finds it much higher or lower than
// the group's plane is left out, with all that hangs on it.
void AWWIsland::PlantGroups(int32 Kind, FIntPoint Tile, FTile& Mine)
{
	using namespace WWPlanting;
	const FWWKind& K = Kinds()[Kind];
	const int32 N = FMath::RoundToInt32(Wide(K) / K.Pitch);
	struct FHeap { TArray<FTransform> Near, Mid, Far; };
	TMap<TPair<UStaticMesh*, bool>, FHeap> Heaps;
	for (int32 J = Tile.Y * N; J < (Tile.Y + 1) * N; J++) for (int32 I = Tile.X * N; I < (Tile.X + 1) * N; I++) for (int32 G = 0; G < Groups.Num(); G++)
	{
		const FWWGroup& Group = Groups[G];
		FWWChance R(1000 + G, I, J);
		// Each sort has squares of its own, set off from the others', so that the same one never lies close to itself.
		const double X = (I + FMath::Frac(G * .618) + .4 * R()) * K.Pitch, Y = (J + FMath::Frac(G * .414 + .3) + .4 * R()) * K.Pitch;
		if (FMath::Max(FMath::Abs(X - ValeX), FMath::Abs(Y - ValeY)) < Half + 300) continue;
		const EWWBiome Here = Biome(FVector(X, Y, 0));
		if (!Group.Want.IsValidIndex(int32(Here))) continue;
		const float Thick = FMath::PerlinNoise2D(FVector2D(X, Y) / 4100.); // a third of the land is thick with them, a third nearly open
		if (R() >= Group.Want[int32(Here)] * K.Pitch * K.Pitch / 1.e8f * (Thick > .12f ? 1.75f : Thick > -.12f ? .95f : .3f)) continue;
		double Z, Zx, Zy;
		if (!Ground(X, Y, Z) || !Ground(X + 150, Y, Zx) || !Ground(X, Y + 150, Zy)) continue;
		const FVector P(X, Y, Z), Up = FVector(Z - Zx, Z - Zy, 150).GetSafeNormal();
		if (Up.Z < K.Slope || Z < SeaLevel + 40 || Read(3, P) || Wet(P) > .6f || !Open(P, true)) continue;
		bool bFlat = false;
		for (const FVector& F : Flats) bFlat |= FMath::Square(X - F.X) + FMath::Square(Y - F.Y) < FMath::Square(F.Z * .7);
		if (bFlat) continue;
		const float Size = R.In(.85f, 1.2f);
		const FQuat Way(FVector::UpVector, R.In(0, 2 * PI));
		TArray<bool, TInlineAllocator<32>> Kept;
		Kept.Init(false, Group.Pieces.Num());
		for (int32 Q = 0; Q < Group.Pieces.Num(); Q++)
		{
			const FWWPiece& Piece = Group.Pieces[Q];
			if (!Piece.Mesh || (Kept.IsValidIndex(Piece.Parent) && !Kept[Piece.Parent])) continue;
			const FVector Off = Way.RotateVector(FVector(Piece.At.X, Piece.At.Y, 0) * Size);
			FVector Stand = P + Off;
			if (!Ground(Stand.X, Stand.Y, Stand.Z) || FMath::Abs(Stand.Z - (Z - (Off.X * Up.X + Off.Y * Up.Y) / Up.Z)) > 40 || (Taken && Taken(Stand, Piece.bHard ? 150.f : 70.f))) continue;
			Kept[Q] = true;
			const float Scale = Piece.Size * Size;
			const double Broad = Piece.Mesh->GetBounds().BoxExtent.Size2D() * Scale;
			const FQuat Turn = (Piece.bUpright ? FQuat::Identity : FQuat::FindBetweenNormals(FVector::UpVector, Broad > 60 ? Tilt(Stand, FMath::Min(.6 * Broad, 600.)) : Up)) * Way * Piece.Turn.Quaternion();
			const float Tall = float(Piece.Mesh->GetBounds().SphereRadius) * Scale;
			FHeap& Heap = Heaps.FindOrAdd(TPair<UStaticMesh*, bool>(Piece.Mesh.Get(), Piece.bHard));
			FTransform Spot(Turn, Stand + Turn.GetUpVector() * Piece.At.Z * Size, FVector(Scale));
			// The group was laid out on level ground: how far a piece hangs there is meant, what the slope adds is not.
			if (!Piece.bUpright && Broad > 60)
			{
				const FBoxSphereBounds B = Piece.Mesh->GetBounds();
				const double Meant = Hangs(B, FTransform(Piece.Turn.Quaternion(), FVector(0, 0, Piece.At.Z * Size), FVector(Scale)), true);
				// A rock on a steep slope showed its open underside, up to a metre and a half of it: down till its whole rim is in, and none at all where that would bury it.
				const double Height = 2 * B.BoxExtent.Z * Scale;
				const double Rim = Loose(Piece.Mesh.Get(), Spot) + (Piece.Mesh->GetName().StartsWith(TEXT("GX_")) ? 3 * Scale : -FMath::Min(12., .1 * Height));
				if (Rim > .62 * Height) { Kept[Q] = false; continue; }
				Spot.AddToTranslation(FVector(0, 0, -FMath::Max(FMath::Clamp(Hangs(B, Spot) - Meant, 0., .7 * Tall), Rim)));
			}
			(Tall < 30 ? Heap.Near : Tall < 90 ? Heap.Mid : Heap.Far).Add(Spot);
		}
	}
	for (const auto& H : Heaps)
	{
		Set(H.Key.Key, H.Value.Near, H.Key.Value, false, 3200, Mine);
		Set(H.Key.Key, H.Value.Mid, H.Key.Value, true, 6500, Mine);
		Set(H.Key.Key, H.Value.Far, H.Key.Value, true, 26000, Mine);
	}
}

// ---------------------------------------------------------------- the editor's part
bool AWWIsland::TakeMaps(const FString& File)
{
	Modify();
	return FFileHelper::LoadFileToArray(Maps, *File) && Maps.Num() == 4 * Side * Side;
}

#if WITH_EDITOR
#include "Editor.h"
#include "FoliageType.h"
#include "InstancedFoliageActor.h"
#endif

bool AWWIsland::RaiseLand(AActor* Context, UMaterialInterface* Material, const FString& HeightFile, int32 Components)
{
#if WITH_EDITOR
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	const int32 Quads = Components * 126, Size = Quads + 1;
	TArray<uint8> Raw;
	if (!World || !FFileHelper::LoadFileToArray(Raw, *HeightFile) || Raw.Num() != Size * Size * 2) return false;
	TMap<FGuid, TArray<uint16>> Heights;
	TArray<uint16>& H = Heights.Add(FGuid());
	H.SetNumUninitialized(Size * Size);
	FMemory::Memcpy(H.GetData(), Raw.GetData(), Raw.Num());
	Raw.Empty();
	TArray<ALandscapeProxy*> Was;
	for (TActorIterator<ALandscapeProxy> A(World); A; ++A) Was.Add(*A);
	for (ALandscapeProxy* A : Was) World->EditorDestroyActor(A, true);
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> Paint;
	Paint.Add(FGuid());
	ALandscape* New = World->SpawnActor<ALandscape>(FVector(-50. * Quads, -50. * Quads, 0), FRotator::ZeroRotator);
	if (!New) return false;
	New->LandscapeMaterial = Material;
	New->SetActorRelativeScale3D(FVector(100, 100, 100));
	New->Import(FGuid::NewGuid(), 0, 0, Size - 1, Size - 1, 2, 63, Heights, nullptr, Paint, ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());
	if (ULandscapeInfo* Info = New->GetLandscapeInfo()) Info->UpdateLayerInfoMap(New);
	New->SetActorLabel(TEXT("Landscape"));
	UE_LOG(LogTemp, Warning, TEXT("WW island: land of %d x %d pieces in place of %d old"), Components, Components, Was.Num());
	return true;
#else
	return false;
#endif
}

int32 AWWIsland::ClearBeyond(AActor* Context, FVector2D Middle, double Reach)
{
	int32 All = 0;
#if WITH_EDITOR
	for (TActorIterator<AInstancedFoliageActor> A(Context->GetWorld()); A; ++A)
		A->ForEachFoliageInfo([&](UFoliageType* Type, FFoliageInfo& Info)
		{
			TArray<int32> Gone;
			for (int32 I = 0; I < Info.Instances.Num(); I++)
				if (const FVector P(Info.Instances[I].Location); FMath::Max(FMath::Abs(P.X - Middle.X), FMath::Abs(P.Y - Middle.Y)) > Reach) Gone.Add(I);
			if (Gone.Num()) { A->Modify(); Info.RemoveInstances(Gone, true); All += Gone.Num(); }
			return true;
		});
#endif
	return All;
}
