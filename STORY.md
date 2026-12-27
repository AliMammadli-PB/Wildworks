# Wildworks — hekayə

Bu, hazırkı oyunun (Genesis rejimi) hekayəsinin xülasəsidir. Sözlərin özü buradadır: danışıqlar `Tools/talk.json`, səhifələr `Tools/tales.json`, tapılan məktublar `Tools/notes.json`.
Ada, Meridian və dörd bölgə ilk layihənin hekayəsi idi; o mətnlər köhnə rejimdə, `Source/Wildworks/WWRules.cpp` faylında qalıb.

**Aşağıda hekayənin sonu da yazılıb.**

## Kimlər var

- **Əli** — oyunçu. Təyyarədən paraşütlə adaya düşür, öz-özünə danışır.
- **Nigar və Rauf** — onunla uçan dostları. Adanın o biri tərəfinə düşüblər, Raufun ayağı zədələnib. Onları radiodan və qoyub getdikləri məktublardan eşidirik.
- **İlkin Rəhimov** — səkkiz il əvvəl burada işləmiş stansiyanın baş mühəndisi. Radio qəbuledicisi onun lentlərini hər yeni dövrdə bir-bir açır.
- **Sevda Quliyeva** — stansiyanın bioloqu. Yazılarını adada tapırsan. Filtrləri kimin söndürdüyünü o bilir.
- **Tofiq Əlizadə** — mexanik. Şaxtadan qayıtmayıb.
- **GENESIS** — İlkinin nüvəsi: meşənin necə nəfəs aldığını öyrənən maşın. Sonda İlkinin səsi ilə danışır.

## Nə baş verib

Qırx nəfər üç aylığa hava ölçməyə gəlmişdi. Hava hər ay pisləşirdi, onlar da ölçməyi dayandırıb tikməyə başladılar. Şirkət seçim qoydu: ya filtrlər söndürülsün, ya maaş yoxdur.
Hesabatda yazıldı ki, filtrlər özləri xarab olub. Əslində açarı İlkin çevirmişdi ki, qırx ailə maaşını alsın. Sevda onun adını hesabata yazdı, heç kim oxumadı.
Otuz üç nəfər getdi, yeddisi qaldı və nüvənin vərəqlərini bölüşdü.

İlkin nüvəni elə qurdu ki, onu bir daha heç kim söndürə bilməsin, öz əli də. Sevda bundan tüstüdən çox qorxurdu. Bu mübahisəni sən həll edirsən.

## Oyunun gedişi

| Dövr | Nə açılır |
|---|---|
| Mezolit | İp, balta, ilk ağac |
| Neolit | Ev, iş masası, külüng, çarpayı, soba |
| Mis | Mis, kabel, odun generatoru, ilk mədən, külək generatoru |
| Dəmir | Əritmə, pres, lövhə, dişli, batareya |
| Sənaye inqilabı | Kömür, su nasosu, kömür generatoru, beton |
| Elektrik | Yığma maşını, motorlar, stansiyanın təmiri |
| Neft | Neft qülləsi, emal zavodu, plastik, yanacaq generatoru |
| Kompüter | Silisium, sxemlər, kompüterlər |
| Süni intellekt | Neyron çiplər, server, modellər və sonda nüvə: küləkdən asılı olmayan iki yüz kilovat |

Hər dövr keçəndə radio oyanır və İlkin danışır. Sevdanın yazıları dağılmış yerlərdədir: tonqal, yıxılmış qüllə, filtr evi, dirək, şaxta.

## Son

1. Nüvədən əvvəl bir seçim var: onu söndürə bilən açar səndə qalsın, ya olmasın.
2. GENESIS işə düşəndən sonra mayakın üstündəki sarı qat açılır, dostlar işığı görə bilir.
3. Mayakın altındakı köhnə sınaq lövhəsində səkkiz il əvvəlki sükutdan sonra nə olduğunu eşidirsən, lentin iki kanalını üst-üstə qoyursan və cavab verirsən.
4. Sahildə ikinci seçim: dostlarla qayıt, ya da adada qal.

İki seçim birlikdə dörd son verir (`GenesisEnd.cpp`). Sondan sonra oyun davam edir: Sevdanın işi, üç fasiləsiz gecə və açılan yeni çertyojlar (`GenesisAfter.cpp`).

## Necə danışılır

- Danışıqlar üç dildə yazılıb. Səs hələlik yalnız Azərbaycan dilindədir.
- Məktublar və lentlər dünyanın özündədir, oyunu dayandırmır.
- İki nəfər oynayanda hekayə ortaqdır, dünya ev sahibinin yaddaşında qalır.
