# Aerospace SQL

Havacılık ve uzay verisini tek bir ilişkisel veritabanında birleştiren SQL projesi.

## Amaç

- Havacılık (havalimanları, havayolları, rotalar, uçuşlar) ve uzay (fırlatma üsleri, roketler, fırlatmalar, uydular) verisini ortak `country` ve `operator` boyut tablolarıyla bağlamak
- Gerçek açık veri setleriyle analiz sorguları yazmak (JOIN, CTE, window function, recursive CTE)
- View, index ve trigger ile veritabanı tasarımını pratik etmek

## Teknoloji

- SQLite (kurulum gerektirmez, tek dosya)
- Python 3 ile veri yükleme

## Yapı

```
aerospace-sql/
├── sql/
│   ├── 01_schema.sql      # tablolar ve constraint'ler
│   ├── 02_seed.sql        # küçük örnek veri
│   └── 03_queries.sql     # analiz sorguları
├── data/                  # indirilen ham veri (git'e eklenmez)
├── scripts/
│   └── build_db.py        # veritabanını sıfırdan kurar
└── README.md
```

## Kurulum

```powershell
python scripts/download_data.py
python scripts/build_db.py
```

İlk komut ham veriyi `data/raw` altına indirir, ikincisi `aerospace.db` dosyasını kurup gerçek veriyi yükler. `data/raw` yoksa `build_db.py` küçük örnek veriyle (`sql/02_seed.sql`) çalışır.

## Veri kaynakları

| Kaynak | İçerik | Tablolar |
|---|---|---|
| [OpenFlights](https://github.com/jpatokal/openflights) | havalimanı, havayolu, rota, uçak tipi, ülke | `airport`, `operator`, `route`, `aircraft_type`, `country` |
| [Celestrak SATCAT](https://celestrak.org/pub/satcat.csv) | uydu kataloğu | `satellite`, `launch`, `launch_site`, `operator` |

Yüklenen veri: ~7.7 bin havalimanı, ~66 bin rota, ~28.6 bin uydu, ~7 bin fırlatma.

Notlar:
- SATCAT roket ve fırlatma sonucu içermez; bu yüzden `launch.rocket_id` boş, `outcome` `unknown`. `rocket` tablosu ve `flight` tablosu henüz boş.
- Uydu sahibi Celestrak'ın kısa kodudur (`US`, `CIS`, `PRC`...), `operator.name` olarak saklanır.
- Yörünge sınıfı (`LEO`, `GEO`...) apogee/perigee/eğimden türetilmiştir.

## Yol haritası

- [x] Şema tasarımı
- [x] Örnek veri ve ilk sorgular
- [x] OpenFlights verisini yükleme (havalimanı, hava yolu, rota)
- [x] Celestrak SATCAT verisini yükleme (fırlatma, uydu)
- [ ] Roket verisi ve fırlatma sonuçları (Launch Library / McDowell kataloğu)
- [ ] Uçuş gecikme analizi
- [ ] Fırlatma başarı oranı analizi
- [ ] View, index ve trigger'lar
