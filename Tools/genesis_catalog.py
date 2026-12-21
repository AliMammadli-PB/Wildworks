"""Edit recipes here and run with Unreal's Python commandlet."""
import unreal as u
rows=[]
def make(cls, **values):
    row=cls()
    row.set_editor_properties(values)
    return row
def add(key, names, group='Raw', costs='', station='', power=0, seconds=0):
    recipe=[]
    for pair in costs.split():
        count,item=pair.split('*')
        recipe.append(make(u.WWStack,item=item,count=int(count)))
    az,en,tr=names.split('/')
    rows.append(make(u.GenesisDef,item=key,title=az,english=en,turkish=tr,group=group,cost=recipe,requires=station or 'None',power=power,seconds=seconds))

for k,v in zip('Stone Branch Fiber Leaf Clay IronOre Coal Oil Fuel Water Wood'.split(),
    ['Daş/Stone/Taş','Budaq/Branch/Dal','Lif/Fibre/Lif','Yarpaq/Leaves/Yaprak','Gil/Clay/Kil','Dəmir filizi/Iron ore/Demir cevheri','Kömür/Coal/Kömür','Neft/Oil/Petrol','Yanacaq/Fuel/Yakıt','Su/Water/Su','Odun/Wood/Odun']):add(k,v)
add('Rope','İp/Rope/İp','Craft','3*Fiber')
add('Axe','Daş balta/Stone axe/Taş balta','Craft','2*Stone 1*Branch 1*Rope')
add('Pick','Külüng/Pickaxe/Kazma','Craft','3*Stone 2*Branch 1*Rope')
add('Plank','Taxta/Plank/Tahta','Craft','2*Wood')
add('Ingot','Külçə/Ingot/Külçe','Craft','2*IronOre 1*Wood','Kiln')
add('Cable','Kabel/Cable/Kablo','Craft','1*Ingot 1*Fiber','Bench')
add('Plate','Lövhə/Plate/Levha','Craft','1*Ingot','Bench')
add('Biomass','Biokütlə/Biomass/Biyokütle','Craft','3*Leaf')
add('Gear','Dişli/Gear/Dişli','Craft','2*Plate','Bench')
add('Filter','Filtr/Filter/Filtre','Craft','1*Plate 3*Fiber 1*Coal','Bench')
add('Bench','İş masası/Workbench/Tezgah','Build','8*Wood 4*Stone')
add('Chest','Sandıq/Storage/Sandık','Build','6*Plank')
add('Kiln','Odun sobası/Kiln/Ocak','Build','20*Stone 5*Clay')
add('Base','Bünövrə/Foundation/Temel','Build','3*Plank 2*Stone')
add('Wall','Divar/Wall/Duvar','Build','2*Plank')
add('Window','Pəncərə/Window/Pencere','Build','2*Plank')
add('Door','Qapı/Door/Kapı','Build','2*Plank')
add('Floor','Döşəmə/Floor/Zemin','Build','2*Plank')
add('Roof','Dam/Roof/Çatı','Build','3*Plank')
add('Stairs','Pilləkən/Stairs/Merdiven','Build','3*Plank')
add('Bio','Biogenerator/Biomass burner/Biyojeneratör','Build','2*Plate 1*Cable 2*Stone','Station',30)
add('Pole','Elektrik dirəyi/Power pole/Elektrik direği','Build','1*Wood 1*Cable','Station')
add('Wire','Elektrik xətti/Power line/Elektrik hattı','Link','1*Cable','Station')
add('Miner','Mədən/Miner/Maden','Build','2*Ingot 1*Gear','Station',-5,2)
add('Smelter','Elektrik sobası/Smelter/Dökümcü','Build','4*Stone 2*Plate','Station',-8,3)
add('Press','Pres/Press/Pres','Build','1*Gear 1*Plate','Station',-6,3)
add('Belt','Konveyer/Belt/Bant','Link','1*Plank 1*Fiber','Station')
add('Splitter','Bölücü/Splitter/Ayırıcı','Build','2*Plate','Station',-1,1)
add('Merger','Birləşdirici/Merger/Birleştirici','Build','2*Plate','Station',-1,1)
add('CoalGen','Kömür generatoru/Coal plant/Kömür santrali','Build','4*Plate 2*Gear 2*Coal','Plate',75)
add('Pump','Su nasosu/Water pump/Su pompası','Build','1*Gear 1*Plate','Plate',-4,2)
add('Pipe','Boru/Pipe/Boru','Link','1*Ingot','Plate')
add('OilRig','Neft quyusu/Oil well/Petrol kuyusu','Build','4*Gear 1*Filter','CoalGen',-12,3)
add('Refinery','Neft emalı/Refinery/Rafineri','Build','5*Plate 1*Filter','CoalGen',-15,4)
add('FuelGen','Yanacaq generatoru/Fuel plant/Yakıt jeneratörü','Build','4*Gear 6*Plate','CoalGen',145)
add('Station','Müşahidə stansiyası/Observatory/Gözlem istasyonu')
path='/Game/Genesis/Catalog'
if u.EditorAssetLibrary.does_asset_exist(path): asset=u.load_asset(path)
else:
    factory=u.DataAssetFactory()
    factory.set_editor_property('data_asset_class',u.GenesisCatalog)
    asset=u.AssetToolsHelpers.get_asset_tools().create_asset('Catalog','/Game/Genesis',u.GenesisCatalog,factory)
asset.set_editor_property('entries',rows)
assert u.EditorAssetLibrary.save_loaded_asset(asset,False)
