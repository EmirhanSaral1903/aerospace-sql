# Aerospace SQL: rapor

`aerospace.db` üzerinden `scripts/make_report.py` ile üretilir. Veri kaynakları ve sınırlamalar için [README](../README.md).

## Veri özeti

| Havacılık | | Uzay | |
|---|---|---|---|
| Havalimanı | 7.698 | Fırlatma | 7.012 |
| Rota | 66.547 | Uydu (yük) | 28.641 |
| Uçuş (NYC, 2013) | 336.776 | | |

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

## Gecikme analizi (New York, 2013)

Genel ortalama kalkış gecikmesi 12,6 dk, iptal oranı %2,5.

![Havayolu gecikmesi](figures/03_airline_delay.svg)

- En yüksek ortalama gecikme **Atlantic Southeast Airlines** (20,0 dk), en düşüğü **US Airways** (3,8 dk).

![Saate göre gecikme](figures/04_delay_by_hour.svg)

- Gecikme gün içinde birikir: en düşük 05:00 grubu (0,7 dk), en yüksek 19:00 grubu (24,8 dk).

![Hava koşulu](figures/05_weather_delay.svg)

- Yağışsız saatlerde ortalama 11,4 dk, yoğun yağışta 40,6 dk. Görüşü 1 milin altında olan saatlerde 29,7 dk.

### Dikkat

- Bu bir gözlem verisi: hava koşulu ile gecikme birlikte değişir, ama tek başına nedeni gösterdiği söylenemez (yoğun saat, mevsim ve havayolu etkileri karışır).
- Hava gözlemi planlanan kalkış saatinin saat başına göre eşleşir; yağış ve görüş grupları aynı uçuşları farklı kesitlerden gösterir, toplanmamalıdır.
- Uçuş verisi tek yıl (2013) ve yalnızca New York çıkışlıdır; sonuçlar başka havalimanlarına genellenmez.
