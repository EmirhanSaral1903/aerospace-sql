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
python scripts/build_db.py
```

Bu komut `aerospace.db` dosyasını oluşturur, şemayı kurar ve örnek veriyi yükler.

## Yol haritası

- [x] Şema tasarımı
- [x] Örnek veri ve ilk sorgular
- [ ] OpenFlights verisini yükleme (havalimanı, hava yolu, rota)
- [ ] Space Devs / Celestrak verisini yükleme (fırlatma, uydu)
- [ ] Uçuş gecikme analizi
- [ ] Fırlatma başarı oranı analizi
- [ ] View, index ve trigger'lar
