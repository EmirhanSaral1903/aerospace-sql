# Aerospace SQL: rapor

`aerospace.db` üzerinden `scripts/make_report.py` ile üretilir. Veri kaynakları ve sınırlamalar için [README](../README.md).

## Veri özeti

| Havacılık | | Uzay | |
|---|---|---|---|
| Havalimanı | 7.698 | Fırlatma | 7.485 |
| Rota | 66.928 | Uydu (yük) | 28.641 |
| Uçuş (New York çıkışlı, 2013 + 2023) | 772.128 | | |

## Uzay

![Yıllık fırlatma](figures/01_launches_per_year.svg)

![Yıllık uydu](figures/02_satellites_per_year.svg)

- Yıllık fırlatma sayısı 2025 yılında 330 ile, fırlatılan uydu sayısı ise 2025 yılında 4.495 ile zirve yaptı. Uydu sayısının fırlatmadan çok daha hızlı artması, tek fırlatmada çok sayıda küçük uydu (kümeler) taşınmasından gelir.
- Fırlatmaların çoğu `LEO` ve `SSO` yörüngelerine gider.

![Yörünge sınıfı](figures/07_orbit_classes.svg)

![Roketler](figures/08_top_rockets.svg)

![Fırlatma üsleri](figures/09_top_launch_sites.svg)

![Başarısız fırlatma oranı](figures/10_failure_rate_by_decade.svg)

- Veritabanında 508 başarısız fırlatma var; başarısızlık oranı 1950'lerde %54 iken 2020'lerde %4,0'e düştü. Sonucu bilinmeyen 26 fırlatma var.
- Fırlatmalar SATCAT'tan, roket, üs ve sonuç bilgisi GCAT'tan gelir. SATCAT'ta yükü olmayan (çoğunlukla başarısız) GCAT fırlatmaları ayrıca eklendi.
- Üs kodları GCAT'ın ayrıntı düzeyindedir: aynı bölgedeki farklı rampa grupları (ör. Baykonur ve GIK-5, Vandenberg ve VS) ayrı üs sayılır.
- Üssün ülkesi, onu işleten devlettir (Sovyetler Birliği Rusya'ya bağlanır; Baykonur Kazakistan'dadır).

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

## Rota mesafesi

![Rota mesafesi](figures/11_route_distance.svg)

- 66.924 rotanın ortalama mesafesi 1.859 km. Rotaların %60'si kısa (< 1.500 km), %30'si orta, %10'si uzun (> 4.000 km) mesafelidir. Ortalama rota mesafesi en yüksek havayolu **Emirates** (4.747 km, en az 100 rotası olanlar arasında).
- Mesafe, `haversine` ile hesaplanan büyük daire mesafesidir (uçulan yol değil). New York rotalarında veri setinin kendi mesafeleriyle karşılaştırıldı: oran ortalama 0,999 (224 rota, en uç değerler 0,975-1,003).

![Mesafeye göre gecikme](figures/12_delay_by_distance.svg)

- Kalkış gecikmesi mesafeyle düzgün artmaz (11,0 dk en kısa grupta, 13,6 dk en uzun grupta), ama varış gecikmesi en uzun uçuşlarda belirgin biçimde daha düşüktür (4,5 dk → 2,1 dk): uzun uçuşlar kalkıştaki gecikmeyi havada daha çok telafi eder.
- Fırlatma üslerinin en yakın IATA kodlu havalimanına uzaklığı: Wallops I (WIMB) 0,3 km (WAL), Newquay 0,9 km (NQY), Mojave 1,9 km (MHV); en uzağı Kirimati 433 km (CXI). Bazı üs koordinatları yaklaşıktır (ör. deniz ve ada üsleri); en uzak değer bu yüzden güvenilir değildir.

### Dikkat

- Rota mesafeleri OpenFlights'taki koordinatlara dayanır; bir havalimanı kaydı hatalıysa mesafe de hatalı çıkar (4 rota bu yüzden imkânsız uzunlukta bulundu ve mesafesi boş bırakıldı).
- Bu bir gözlem verisi: hava koşulu ile gecikme birlikte değişir, ama tek başına nedeni gösterdiği söylenemez (yoğun saat, mevsim ve havayolu etkileri karışır).
- Hava gözlemi planlanan kalkış saatinin saat başına göre eşleşir; yağış ve görüş grupları aynı uçuşları farklı kesitlerden gösterir, toplanmamalıdır.
- Uçuş verisi iki yıl (2013 ve 2023) ve yalnızca New York çıkışlıdır; sonuçlar başka havalimanlarına genellenmez. Saat ve hava grafikleri iki yılı birlikte gösterir.
- İki yılın havayolu listesi aynı değil (ör. 2013'te ExpressJet ve US Airways, 2023'te Republic, Spirit ve Allegiant var); karşılaştırma yalnızca iki yılda da bulunan havayollarını kapsar.
