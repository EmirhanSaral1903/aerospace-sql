# Aerospace SQL: rapor

`aerospace.db` üzerinden `scripts/make_report.py` ile üretilir. Veri kaynakları ve sınırlamalar için [README](../README.md).

## Veri özeti

| Havacılık | | Uzay | |
|---|---|---|---|
| Havalimanı | 7.698 | Fırlatma | 7.012 |
| Rota | 66.928 | Uydu (yük) | 28.641 |
| Uçuş (New York çıkışlı, 2013 + 2023) | 772.128 | | |

## Uzay

![Yıllık fırlatma](figures/01_launches_per_year.svg)

![Yıllık uydu](figures/02_satellites_per_year.svg)

- Yıllık fırlatma sayısı 2025 yılında 313 ile, fırlatılan uydu sayısı ise 2025 yılında 4.495 ile zirve yaptı. Uydu sayısının fırlatmadan çok daha hızlı artması, tek fırlatmada çok sayıda küçük uydu (kümeler) taşınmasından gelir.
- Fırlatmaların çoğu `LEO` ve `SSO` yörüngelerine gider.

![Yörünge sınıfı](figures/07_orbit_classes.svg)

![Roketler](figures/08_top_rockets.svg)

Roket sayıları yalnızca GCAT ile eşleşen fırlatmaları kapsar; yükü hiç yörüngeye girmeyen başarısız fırlatmalar çoğunlukla yoktur.

## Havacılık

![Havalimanları](figures/06_top_airports.svg)

## Gecikme analizi (New York, 2013 ve 2023)

İki yıl, aynı havalimanlarından (JFK, LGA, EWR) kalkan uçuşlar:

| | 2013 | 2023 |
|---|---|---|
| Uçuş | 336.776 | 435.352 |
| İptal oranı | %2,5 | %2,5 |
| Sapma oranı | %0,3 | %0,4 |
| Ortalama kalkış gecikmesi | 12,6 dk | 13,8 dk |
| Ortalama varış gecikmesi | 6,9 dk | 4,3 dk |
| 15 dk'dan fazla geciken kalkış | %21,8 | %21,2 |

![Havayolu gecikmesi](figures/03_airline_delay.svg)

- İki yılda da 1.000'den fazla uçuşu olan 6 havayolundan gecikmesi en çok artan **JetBlue Airways** (+10,8 dk), en çok azalan **Endeavor Air** (-9,3 dk).
- Kalkış gecikmesi ortalamada arttı (12,6 → 13,8 dk), varış gecikmesi ise azaldı (6,9 → 4,3 dk). Planlanan uçuş süreleri değişmiş olabilir; bu veriden nedenini söyleyemeyiz.

![Saate göre gecikme](figures/04_delay_by_hour.svg)

- Gecikme gün içinde birikir: en düşük 06:00 grubu (2,6 dk), en yüksek 22:00 grubu (24,7 dk).

![Hava koşulu](figures/05_weather_delay.svg)

- Yağışsız saatlerde ortalama 12,0 dk, yoğun yağışta 40,9 dk. Görüşü 1 milin altında olan saatlerde 25,5 dk.

### Dikkat

- Bu bir gözlem verisi: hava koşulu ile gecikme birlikte değişir, ama tek başına nedeni gösterdiği söylenemez (yoğun saat, mevsim ve havayolu etkileri karışır).
- Hava gözlemi planlanan kalkış saatinin saat başına göre eşleşir; yağış ve görüş grupları aynı uçuşları farklı kesitlerden gösterir, toplanmamalıdır.
- Uçuş verisi iki yıl (2013 ve 2023) ve yalnızca New York çıkışlıdır; sonuçlar başka havalimanlarına genellenmez. Saat ve hava grafikleri iki yılı birlikte gösterir.
- İki yılın havayolu listesi aynı değil (ör. 2013'te ExpressJet ve US Airways, 2023'te Republic, Spirit ve Allegiant var); karşılaştırma yalnızca iki yılda da bulunan havayollarını kapsar.
