# Aerospace SQL

[![CI](https://github.com/EmirhanSaral1903/aerospace-sql/actions/workflows/ci.yml/badge.svg)](https://github.com/EmirhanSaral1903/aerospace-sql/actions/workflows/ci.yml)
[![Lisans: MIT](https://img.shields.io/badge/lisans-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57.svg)
[![Canlı demo](https://img.shields.io/badge/demo-tarayıcıda%20SQL-257de0.svg)](https://emirhansaral1903.github.io/aerospace-sql/)

Havacılık ve uzay verisini tek bir ilişkisel veritabanında birleştiren SQL projesi: 7,7 bin havalimanı, 67 bin rota, 772 bin uçuş, 7,5 bin fırlatma ve 28,6 bin uydu; 14 tablo, 16 view, 8 trigger ve 47 analiz sorgusu. **[Tarayıcıda deneyin](https://emirhansaral1903.github.io/aerospace-sql/)**: kurulum yok, sorgular sizin tarayıcınızda çalışır.

## Öne çıkanlar

![Yıllık fırlatma](reports/figures/01_launches_per_year.svg)

![Havayolu gecikmesi](reports/figures/03_airline_delay.svg)

![Hava koşuluna göre gecikme](reports/figures/05_weather_delay.svg)

Tüm grafikler ve bulgular: [`reports/REPORT.md`](reports/REPORT.md).

## Amaç

- Havacılık (havalimanları, havayolları, rotalar, uçuşlar) ve uzay (fırlatma üsleri, roketler, fırlatmalar, uydular) verisini ortak `country` ve `operator` boyut tablolarıyla bağlamak
- Gerçek açık veri setleriyle analiz sorguları yazmak (JOIN, CTE, window function, recursive CTE)
- View, index ve trigger ile veritabanı tasarımını pratik etmek

## Teknoloji

- SQLite (kurulum gerektirmez, tek dosya)
- Python 3.10+ ile veri yükleme, test ve rapor (standart kütüphane; yalnızca 2023 verisini çevirmek için isteğe bağlı `pyreadr` + `pandas`, bkz. `requirements-optional.txt`; gecikme tahmini için `scikit-learn` + `numpy`)

## Yapı

```
aerospace-sql/
├── sql/
│   ├── 01_schema.sql      # tablolar ve constraint'ler
│   ├── 02_seed.sql        # küçük örnek veri
│   ├── 03_queries.sql     # analiz sorguları
│   ├── 04_views_indexes.sql  # view'lar ve ek index'ler
│   └── 05_triggers.sql    # doğrulama, otomatik durum ve denetim trigger'ları
├── .github/workflows/ci.yml  # GitHub Actions: kur, trigger testi, sorgu testi
├── data/                  # indirilen ham veri (git'e eklenmez)
├── scripts/
│   ├── download_data.py   # ham veriyi indirir
│   ├── convert_rda.py     # 2023 .rda dosyalarını CSV'ye çevirir (pyreadr + pandas)
│   ├── load_data.py       # ham veriyi tablolara yükler
│   ├── build_db.py        # veritabanını sıfırdan kurar
│   ├── test_triggers.py   # trigger testleri (veriyi değiştirmez)
│   ├── run_queries.py     # 03_queries.sql'deki her sorguyu çalıştırır (hata denetimi)
│   ├── build_web_db.py    # docs/ sayfası için küçültülmüş veritabanı üretir
│   ├── make_report.py     # grafik (SVG) ve rapor üretir
│   └── predict_delay.py   # gecikme tahmini (scikit-learn, isteğe bağlı)
├── docs/                  # tarayıcıda SQL sayfası (GitHub Pages): index.html, aerospace-lite.db, queries.json
├── reports/               # üretilen raporlar (REPORT.md, PREDICTION.md) ve grafikler
└── README.md
```

## Kurulum

```powershell
python scripts/download_data.py
pip install pyreadr pandas
python scripts/convert_rda.py
python scripts/build_db.py
```

İlk komut ham veriyi `data/raw` altına indirir. 2023 uçuş verisi R biçiminde (`.rda`) geldiği için `convert_rda.py` onu CSV'ye çevirir; bu adım yalnızca `pyreadr` ve `pandas` gerektirir (proje kodunun geri kalanı standart Python kullanır, 2023 dosyaları yoksa yükleyici yalnızca 2013'ü yükler). Son komut `aerospace.db` dosyasını kurup gerçek veriyi yükler (yaklaşık 1-2 dakika). `data/raw` yoksa `build_db.py` küçük örnek veriyle (`sql/02_seed.sql`) çalışır.

### Hızlı deneme (indirmesiz)

Ham veriyi indirmeden de deneyebilirsin: `data/raw` yoksa `build_db.py` küçük örnek veriyle (`sql/02_seed.sql`) çalışır, tüm şema, view ve trigger'lar yine kurulur. GitHub Actions bu yolu her push'ta test eder.

```powershell
python scripts/build_db.py
python scripts/test_triggers.py
python scripts/run_queries.py
```

Ardından `aerospace.db` dosyasını herhangi bir SQLite aracıyla (DB Browser for SQLite, `sqlite3` komut satırı) açıp `sql/03_queries.sql` içindeki sorguları deneyebilirsin.

## Rapor ve grafikler

[`reports/REPORT.md`](reports/REPORT.md): 12 grafik (yıllık fırlatma ve uydu, yörünge sınıfı, roketler, üsler, başarısızlık oranı, rota mesafesi, havalimanları, havayolu/saat/hava koşulu gecikmeleri) ve bulguların özeti. Yeniden üretmek için (dış kütüphane gerekmez, SVG'yi doğrudan yazar):

```powershell
python scripts/make_report.py
```

## Fırlatma başarı oranı

Sorgu 44-46, sonucu bilinen fırlatmalar üzerinden:

- Bir roketin ilk 3 uçuşunda başarı oranı %81,9; 4-10. uçuşlarda %90,5; 11-50. uçuşlarda %94,3; 51. uçuştan sonra %97,6.
- Genel oran 1950'lerde %42,6 iken 1970'lerden beri %94-96 aralığında.
- İlk uçuş riski bugün de sürüyor: 2020'lerde ilk 3 uçuşta %76,5, sonrasında %98,2. 1950'lerde ise iki grup arasında belirgin fark yoktu.

Dikkat: olgunluk farkının bir kısmı hayatta kalma yanlılığıdır, çünkü sık başarısız olan roketler 50 uçuşa ulaşamaz. Ayrıca veride her roket varyantı ayrı sayılır, yani "ilk uçuş" köklü bir ailenin yeni varyantı da olabilir.

## Uzay-havacılık köprüsü

İki alanı bağlayan tablo ve view'lar: `launch_site_airport_near` (her üssün 200 km çevresindeki havalimanları), `v_launch_site_airspace` (çevredeki havalimanı ve rota sayısı), `v_daily_ops` (günlük New York çıkışlı uçuş performansı ile fırlatma sayıları). Sorgu 41-43:

- Sivil hava trafiğine en yakın üsler Wallops (26 havalimanı, 435 rota, 12 km) ve Canaveral/Kennedy (22-23 havalimanı, 297 rota). Canaveral'a en yakın büyük havalimanı Orlando'dur (75 km, 237 rota).
- ABD doğu kıyısında fırlatma olan günlerle olmayan günlerde New York çıkışlı uçuşların gecikme oranı hemen aynı (2013: %22,3 / %21,8, 2023: %21,0 / %21,8). Yani bu veride fırlatmaların NYC gecikmelerine ölçülebilir bir etkisi yok; bu beklenen bir sonuç, hava sahası kısıtlamaları üssün çevresinde yereldir.

## Tarayıcıda SQL

`docs/` klasörü, SQLite'ı WebAssembly ile ([sql.js](https://sql.js.org)) tarayıcıda çalıştıran statik bir sayfadır: [emirhansaral1903.github.io/aerospace-sql](https://emirhansaral1903.github.io/aerospace-sql/). Şema gezgini, örnek sorgular (`03_queries.sql`'den lite sürümde çalışan 31 tanesi) ve serbest SQL alanı vardır. Küçültülmüş veritabanı (~9 MB) uçuş satırları yerine günlük ve havayolu özetlerini içerir. Yenilemek için:

```powershell
python scripts/build_db.py
python scripts/build_web_db.py
```

Yerelde denemek için: `python -m http.server --directory docs`

## Gecikme tahmini

[`reports/PREDICTION.md`](reports/PREDICTION.md): `v_flight_features` view'ından kalkış gecikmesinin 15 dakikayı aşıp aşmayacağını tahmin eden gradient boosting modeli. 2013 ile eğitip 2023'te test etmek ROC-AUC 0,66 verir (yalnızca saate bakan referans: 0,64); 2023 içinde rastgele bölmede 0,76. Aradaki fark hem 10 yıllık kaymadan hem de rastgele bölmede aynı günün uçuşlarının eğitim ve testte birlikte bulunmasından gelir (ayrıntı raporda). Yeniden üretmek için:

```powershell
pip install -r requirements-optional.txt
python scripts/predict_delay.py
```

## View'lar ve index'ler

`sql/04_views_indexes.sql`, `build_db.py` tarafından veri yüklendikten sonra çalıştırılır ve ardından `ANALYZE` yapılır.

| View | Ne verir |
|---|---|
| `v_flight_detail` | uçuş + havayolu + kalkış/varış IATA + uçak tipi + gecikme dakikaları |
| `v_flight_weather` | uçuş + kalkış havalimanındaki saatlik hava (yağış, görüş, rüzgâr, sıcaklık) |
| `v_aircraft_type_stats` | uçak tipi başına uçak sayısı, uçuş sayısı, ortalama gecikme ve yaş |
| `v_airline_delay_stats` | havayolu bazında uçuş sayısı, iptal oranı, ortalama gecikme, 15 dk+ gecikme oranı |
| `v_airport_connectivity` | havalimanı başına giden/gelen rota ve farklı varış sayısı |
| `v_launch_detail` | fırlatma + roket + üs + sonuç + uydu sayısı |
| `v_yearly_space_activity` | yıllık fırlatma, uydu ve bilinen başarısızlık sayısı |
| `v_country_profile` | ülke başına havalimanı, havayolu ve fırlatma üssü sayısı |
| `v_route_detail` | rota başına havayolu, kalkış/varış (şehir, ülke), mesafe, mesafe sınıfı (kısa/orta/uzun) ve uluslararası mı |
| `v_launch_site_airport` | fırlatma üssü ve en yakın IATA kodlu havalimanı (km) |
| `v_launch_site_airspace` | üs çevresinde (200 km) havalimanı ve rota sayısı |
| `v_daily_ops` | günlük uçuş performansı ve fırlatma sayısı |
| `v_launch_site_stats` | üs başına ülke, fırlatma, başarısızlık ve başarı oranı |
| `v_rocket_stats` | roket başına kurum, LEO/GTO kapasitesi, fırlatma, başarı oranı ve ilk/son yıl |

Ek index'ler (`iata_code`, `country_id`, `orbit_class`, `operator_id`, `launch_site_id`, `flight.status`) çoğunlukla filtre sorgularını tarama yerine aramaya çevirir. Örnek: `flight` tablosunda `status = 'cancelled'` sayımı 265 ms'den 3,6 ms'ye düştü. `landed` gibi çok yaygın değerlerde kazanç küçüktür (~48 ms).

## Trigger'lar

`sql/05_triggers.sql` veri yüklendikten sonra kurulur, böylece 772 bin uçuşluk toplu yükleme yavaşlamaz.

| Trigger | Ne yapar |
|---|---|
| `trg_flight_validate_insert/update` | planlanan varış kalkıştan sonra olmalı, tarihler geçerli olmalı; iptal uçuşun gerçek saati olamaz; `landed` uçuşun varış saati zorunlu |
| `trg_flight_auto_status` | gerçek kalkış saati girilince `departed`, gerçek varış saati girilince `landed` yapar |
| `trg_flight_status_audit` | durum değişikliklerini `flight_audit` tablosuna yazar |
| `trg_launch_validate_insert/update` | `launch_date` geçerli bir tarih olmalı |
| `trg_rocket_protect_delete` | fırlatması olan roket silinemez |
| `trg_airport_protect_delete` | rotası olan havalimanı silinemez |

Test için:

```powershell
python scripts/test_triggers.py
```

Her test bir transaction içinde çalışır ve geri alınır, veritabanı değişmez.

## Veri kaynakları

| Kaynak | İçerik | Tablolar |
|---|---|---|
| [OpenFlights](https://github.com/jpatokal/openflights) | havalimanı, havayolu, rota, uçak tipi, ülke | `airport`, `operator`, `route`, `aircraft_type`, `country` |
| [Celestrak SATCAT](https://celestrak.org/pub/satcat.csv) | uydu kataloğu | `satellite`, `launch`, `launch_site`, `operator` |
| [nycflights13](https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/flights.csv) | 2013'te New York (JFK, LGA, EWR) çıkışlı 336.776 uçuş | `flight`, `route` |
| [nycflights23](https://github.com/moderndive/nycflights23) | 2023'te aynı havalimanlarından 435.352 uçuş, uçak ve hava verisi (`.rda`) | `flight`, `route`, `aircraft`, `weather_observation` |
| [nycflights13 planes](https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/planes.csv) | 3.322 uçak: kuyruk no, tip, koltuk, yıl, motor | `aircraft`, `aircraft_type` |
| [nycflights13 weather](https://vincentarelbundock.github.io/Rdatasets/csv/nycflights13/weather.csv) | JFK, LGA, EWR saatlik hava gözlemi (26.112 satır) | `weather_observation` |
| [McDowell GCAT](https://planet4589.org/space/gcat/) `launch`, `sites`, `lv`, `orgs` | roket tipi ve kapasitesi, fırlatan kurum, üs (ad, ülke, koordinat), fırlatma sonucu, SATCAT'ta olmayan fırlatmalar | `rocket`, `launch_site`, `launch`, `operator` |

Yüklenen veri: ~7.7 bin havalimanı, ~66 bin rota, ~28.6 bin uydu, ~7,5 bin fırlatma (508 başarısız), 443 roket tipi, 65 fırlatma üssü, 772 bin uçuş (2013: 337 bin, 2023: 435 bin), 6.332 uçak, 52 bin saatlik hava gözlemi.

Notlar:
- Fırlatmalar SATCAT'tan gelir ve GCAT ile uluslararası fırlatma koduyla (`1975-080`) eşleşir; Yunan harfli 1957-62 kodları aynı gün eşit sayıda fırlatma varsa tarih ve sırayla eşlenir. GCAT'ta yörünge (`O*`) ve derin uzay (`D*`) fırlatmaları alınır, ikinci harf sonucu verir. SATCAT'ta yükü olmayan GCAT fırlatmaları (çoğunlukla başarısızlar) ayrıca eklenir; böylece başarısızlık oranları gerçekçidir (1950'lerde %54, 2020'lerde %4).
- 9 fırlatmanın `rocket_id` alanı boştur: hepsi 1958-62 arasıdır, aynı günde sayıları eşit olmayan fırlatmalar olduğu için eşlenemedi; bu yüzden aynı fırlatma hem SATCAT hem GCAT kaydıyla iki kez geçiyor olabilir. 26 fırlatmanın sonucu `unknown`.
- Üsler GCAT'ın ayrıntı düzeyindedir (ör. `Baykonur` ve `Baykonur (GIK-5)`, `Vandenberg` ve `Vandenberg (VS)` ayrı kayıt). Celestrak'ın kaba üs kodları (`AFETR` gibi) yalnızca GCAT eşleşmesi olmayan birkaç fırlatma için, en sık eşlendikleri GCAT üssüne taşınarak kullanıldı. Üssün ülkesi onu işleten devlettir (SSCB → Rusya, Baykonur Kazakistan'dadır).
- `rocket.leo_payload_kg` ve `gto_payload_kg` GCAT `lv` tablosundandır (aynı adlı varyantlarda en yükseği); 301 roketin LEO, 153'ünün GTO kapasitesi var. Kurum adları GCAT `orgs` tablosundandır; sınıf C → `space_agency`, D → `military`, kalanı `company`. `reusable` yalnızca Falcon 9, Falcon Heavy ve Starship için 1.
- `flight` iki yılı kapsar: 2013 (nycflights13) ve 2023 (nycflights23), ikisi de yalnızca New York çıkışlı. `v_flight_year_summary` yıl bazında özet verir (2023'te kalkış gecikmesi arttı, varış gecikmesi azaldı). Saatler yerel saattir; planlanan varış, kalkıştan önce görünürse ertesi güne alınır. Gerçek saatler plan + gecikme dakikasından hesaplanır. İptal: `cancelled`, kalkıp varışı kayıtlı olmayan: `diverted`.
- Uçuşlardaki havayolu adları veri setinin kendi `airlines` tablosundan gelir ("Inc." gibi ekler atılır; `operator.iata_code` taşır). OpenFlights adları bu amaçla kullanılmadı: aynı IATA kodu orada eski havayollarına aittir (ör. `YX` = "Midwest Airlines", `9E` = "Pinnacle"). Bu yüzden `operator` tablosunda aynı havayolu için OpenFlights'tan gelen (rotalı) ve uçuş setinden gelen (uçuşlu) iki ayrı kayıt olabilir; ikisi birleştirilmedi.
- İki yılın havayolu listesi aynı değil (2013'te ExpressJet, US Airways; 2023'te Republic, Spirit, Allegiant); karşılaştırmalar iki yılda da bulunanlarla sınırlıdır.
- OpenFlights rota verisi eskidir (yaklaşık 2014-2017): örneğin Atatürk Havalimanı `ISL` koduyla rotalıdır, yeni İstanbul Havalimanı (`IST`) rotasızdır. Güncel rotalar için daha yeni bir kaynak gerekir.
- Mesafeler (`route.distance_km`, `launch_site.nearest_airport_km`) `build_db.py` tarafından haversine formülüyle (büyük daire, R = 6371 km) hesaplanır; uçulan yol değildir. New York rotalarında nycflights `distance` değerleriyle karşılaştırıldı: oran ortalama 0,999 (224 rota). OpenFlights'ta yanlış bir havalimanı kaydı (`airport_id` 5613, "Los Alamitos", şehri "Solwesi") 4 Zambiya rotasını 16.000 km gösteriyordu; 15.500 km üstü mesafeler imkânsız sayılıp NULL bırakılır. Fırlatma üslerinin bazı koordinatları yaklaşıktır.
- Uçuşlar uçaklara kuyruk numarasıyla (`tailnum`) bağlanır: `flight.aircraft_id` → `aircraft` → `aircraft_type`. 772.128 uçuşun 708.748'i (%92) eşleşir (2013: %84, 2023: %98); kalanında kuyruk no boş ya da planes dosyasında yok. Aynı kuyruk numarası iki yılda geçerse ilk kaydın (2013) tipi kullanılır. `flight.aircraft_type_id` uçaktan türetilmiş kopyadır (sorgu kolaylığı için).
- Tip adları kaynaktaki gibidir (`A320-232`, `737-824`); OpenFlights'tan gelen genel tip adlarıyla (`A320`) birleştirilmedi. `AIRBUS INDUSTRIE` ve `AIRBUS` tek üretici olarak `AIRBUS` altında toplandı.
- Hava gözlemleri saat başıdır, yerel saat ve ABD birimleridir (°F, mph, inç, mil, mb). Uçuşlar kalkış havalimanındaki, planlanan kalkış saatinin saat başı gözlemiyle eşleşir (`v_flight_weather`); 1.556 uçuşun gözlemi yok. Rüzgâr hızı kaynakta bir yerde 1048 mph (imkânsız); 200 mph üstü değerler NULL yapıldı. `wind_gust_mph` çoğu saatte boş (rüzgâr hamlesi yok), `pressure_mb` ~%10 boş.
- Gözlem, planlanan kalkış saatine göre alınır; gerçek kalkıştaki hava farklı olabilir. Korelasyon nedensellik değildir: kötü hava yaz akşamı fırtınalarıyla ve yoğun saatlerle birlikte görülebilir.
- Koltuk sayısı kaynaktan olduğu gibi alındı; bazı değerler tuhaf (ör. JetBlue ERJ 190 için 20).
- Uydu sahibi Celestrak'ın kısa kodudur (`US`, `CIS`, `PRC`...), `operator.name` olarak saklanır.
- Yörünge sınıfı (`LEO`, `GEO`...) apogee/perigee/eğimden türetilmiştir.

## Yol haritası

- [x] Şema tasarımı
- [x] Örnek veri ve ilk sorgular
- [x] OpenFlights verisini yükleme (havalimanı, hava yolu, rota)
- [x] Celestrak SATCAT verisini yükleme (fırlatma, uydu)
- [x] Roket verisi ve fırlatma sonuçları (McDowell GCAT)
- [x] Uzay verisini tamamla: üs ad/ülke/koordinat, başarısız fırlatmalar, roket kapasitesi (sorgu 29-33)
- [x] Rota mesafesi analizi: büyük daire mesafesi, mesafe-gecikme ilişkisi, üs-havalimanı mesafesi (sorgu 34-39)
- [x] Uçuş verisi (`flight`) ve gecikme analizi (sorgu 11-14)
- [x] Fırlatma başarı oranı analizi: roket olgunluğu ve on yıllar (sorgu 44-46)
- [x] Uzay-havacılık köprüsü: üs çevresi hava trafiği, fırlatma günü etkisi (sorgu 41-43)
- [x] Tarayıcıda SQL sayfası (`docs/`, GitHub Pages)
- [x] Gecikme tahmini (`v_flight_features`, `scripts/predict_delay.py`, sorgu 40)
- [x] View ve index'ler (`04_views_indexes.sql`)
- [x] Trigger'lar (`05_triggers.sql`, testler: `scripts/test_triggers.py`)
- [x] Uçak tipi eşleşmesi (`tailnum`, sorgu 19-21)
- [x] Hava durumunun gecikmeye etkisi (`weather_observation`, `v_flight_weather`, sorgu 22-25)

## Lisans

Kod [MIT](LICENSE) lisansıyla dağıtılır. Üçüncü taraf veri, görsel ve kütüphaneler kendi lisanslarına tabidir.
