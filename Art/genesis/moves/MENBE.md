# Hərəkət dəsti v5: Nigar, Əli, Cavidan

Hər personaj üçün `hereket_<ad>.reel` (65 sümük, indiki reel-lərdəki ad və sıra, 30 kadr/san) və `hereket_<ad>.json`.

| Hərəkət | Nədir |
|---|---|
| Idle_Loop | 8 san durmaq, nəfəs, göz qırpma |
| Walk_Loop, Back_Loop, Left_Loop, Right_Loop, Run_Loop | yerində dövrlər; sürət json-dadır (m/san), sol_daban və sag_daban yerə dəyən kadrdır |
| Take, Hold_Loop, Carry_Loop, Put | sağ əldə stəkan |
| Take_Box, Hold_Box_Loop, Carry_Box_Loop, Put_Box | iki əldə 30 sm qutu |

- Take və Take_Box Idle_Loop-un ilk kadrından başlayır, Hold-un ilk kadrında bitir. Put və Put_Box Hold-dan başlayır, Idle-da bitir.
- Yeriş dövrləri Idle duruşunda başlamır və hər personajda başqa kadrdan başlayır (json-da sol_daban, sag_daban): .35 san keçid lazımdır.
- Masa 76 sm. Qutu bədənin mərkəzindən **40 sm** qabaqda, stəkan **36 sm** qabaqda və 16 sm sağdadır (v1-də 40 və 10 idi). Masanın kənarı ən azı 25 sm-də olsun.
- Stəkanın yeri `elde_hand_r`: hand_r sümüyünə görə yer (sm) və dönmə (UE oxları). Stəkan GX_RoomGlassEmpty-nin öz mərkəzindədir, nəlbəkisiz. Qutu Hold/Carry zamanı iki ovucun ortasındadır.
- tutma_kadr: əşya bu kadrdan ələ bağlanır. buraxma_kadr: bu kadrda masada qalır.
- Əlinin qabaqL/R, fold morfları və Nigarın şərfi bu reel-lərdə yoxdur; şərf və saç Tools/drape.py ilə hesablanmalıdır.

Mənbə: Idle, Walk və Jog UAL3 kliplərindən (Quaternius, CC0). Arxaya, yana, götürmək, tutmaq, aparmaq, qoymaq öz işimizdir. Stəkan tutuşu otaq.reel Give səhnəsindən.
Skript: `skript/qur.py <NigarHere|EliHere|RaufHere>`.

v2-də dəyişən: stəkan yuxarıdan tutulur (bilək az bükülür), hərəsinin öz yerişi var, qollar bədənə yaxındır, qaçışda dirsək 75-93 dərəcə, yan addımda çəki keçir. v1-in reel və json faylları ilə qarışdırma: stəkanın `elde_hand_r` yeri də dəyişib. Skript: əvvəl `tutma_fit.py 24`, sonra `qur.py`.

v3-də dəyişən: yalnız Nigar (Walk, Back, Carry, Carry_Box: dayaq dizi az bükülür, çanaq qalxıb). Əli və Cavidanın reel və json faylları v2 ilə eynidir.

**Çay səhnələrində bu stəkan tutuşunu işlətmə:** ovuc stəkanın ağzının üstündədir. Orada səhnənin öz tutuşu qalır.

v4-də dəyişən:
- Cavidan: Walk_Loop, Carry_Loop, Carry_Box_Loop. v3-də ayağın yerdə qaldığı 27-28 kadrdan yalnız 12-si tapılmışdı, qalanında ayaq kadrda 42 mm-ə qədər sürüşürdü, json-da sag_daban da səhv idi (26, düzü 10). İndi ən çoxu 0.5 mm.
- Üçündə də Left_Loop və Right_Loop: ayaq qalxandan sonra yana gedir; yerə dəyən anda sürüşmə 18 mm-dən 12 mm-ə düşdü.
- Qalan hərəkətlər v3 ilə eynidir. Sürüşməni ölçən: skript/surus.py (bütün təmas kadrlarına baxır).

v5-də dəyişən: yalnız Left_Loop və Right_Loop (üçündə də). Yerə dəyən anda sürüşmə 12 mm-dən 5 mm-dən aza düşdü. Qalanı v4 ilə eynidir.
