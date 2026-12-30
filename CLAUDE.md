# 23:16 (layihə faylında və qovluqlarda köhnə adı: Wildworks)

Unreal Engine 5.9, C++. İstifadəçiyə Azərbaycanca cavab ver.

## Qaydalar
- `main`-ə yalnız inteqrator (Kodlayan) birləşdirir. Qalanlar ayrıca budaqda işləyir.
- Əvvəl hər şey arxa planda, pəncərəsiz yoxlanır. Yeni build istifadəçiyə yalnız hamısı hazır olanda verilir.
- Yayım (`Tools\release.ps1 -Publish`) yalnız layihə sahibi açıq deyəndə.
- İstifadəçinin açıq oyununu bağlama, o oynayarkən yığma. Save-lərinə, sistem və enerji sazlamalarına toxunma. Sınaq yalnız ayrıca save-də.
- "Düzəldi" yalnız sübutla yazılır: build nömrəsi, addımlar, şəkil və ya log. Yoxdursa: "kodda düzəlib, oyunda yoxlanmayıb".
- Parol və token daxil etmə, repoya yazma: repo açıqdır. Lisenziya qəbul etmə.
- Ekrandakı hər mətn üç dildə yazılır: `GX("az","en","tr")` və ya `WWText.cpp`-də bir sətir.

## Yoxlama
- `python Tools/quick.py`: Unreal-sız, bir-iki dəqiqə. Hər dəyişiklikdən sonra.
- `python Tools/check_text.py`: ekrandakı mətnlər (üç dil), bir neçə saniyə.
- `Tools\check.ps1`: kodu yığır və qayda sınaqlarını pəncərəsiz oynayır. Uzun çəkir.
- `Tools\walks.ps1`: gizli gəzintilər.

## Harada nə var
- `README.md`: qurulum və kodun xəritəsi. `docs/TODO.md`: açıq işlər.
- `docs/HANDOFF.md`: hissələrin izahı. Uzundur, yalnız lazım olan bölməni oxu; köhnə bölmələr indiki vəziyyət deyil.
- `docs/memory/`: 20 dekabr 2026-nın qeydləridir. Bu faylla ziddiyyət olsa, bu fayl üstündür.
