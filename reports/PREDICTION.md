# Gecikme tahmini

Hedef: bir uçuşun **kalkış gecikmesinin 15 dakikadan uzun olması**. Özellikler `v_flight_features` view'ından gelir (plan saati, havayolu, rota, mesafe, uçak tipi ve yaşı, planlanan saatteki hava gözlemi, aynı havalimanı-saatteki planlı uçuş sayısı). Model: scikit-learn `HistGradientBoostingClassifier`. İptal edilen uçuşlar hariç tutulmuştur.

## Sonuçlar

| Senaryo | Eğitim | Test | Gecikme oranı | ROC-AUC | Referans AUC | Ort. kesinlik (AP) | Referans AP |
|---|---:|---:|---:|---:|---:|---:|---:|
| A) 2013 ile eğit → 2023'te test | 328.521 | 424.614 | %21,2 | 0,662 | 0,637 | 0,347 | 0,288 |
| B) 2023 içinde %80 / %20 | 339.691 | 84.923 | %21,3 | 0,760 | 0,638 | 0,500 | 0,293 |

Referans: yalnızca günün saatine göre eğitim ortalamasını kullanan basit tahmin. AUC 0,5 şans düzeyidir; AP için şans düzeyi gecikme oranının kendisidir.

En yüksek riskli %10'luk grupta 2023 uçuşlarının %43'i gecikti; bu, genel orana göre 2,0 kat (lift). En düşük riskli grupta oran %9.

![Özellik önemi](figures/13_delay_feature_importance.svg)

![Risk grupları](figures/14_delay_risk_deciles.svg)

## Dikkat edilecekler

- **Hava gözlemi, tahmin yerine geçer.** Gerçek kullanımda kalkıştan önce yalnızca hava *tahmini* bilinir; bu yüzden sonuçlar hafif iyimserdir.
- **Önceki uçuşun gecikmesi kullanılmadı.** Veri yalnızca New York kalkışlarını içerir, bu yüzden uçağın zincirleme rotasyonu izlenemez. Gerçek hayatta bu, en güçlü tek sinyaldir.
- **Veri kayması.** Senaryo A, 10 yıl önceki davranışla bugünü tahmin eder; B ile arasındaki fark bu kaymanın bedelidir.
- **Basınç ve ay gibi değişkenler tarih vekili olabilir.** Aynı gün ve saatteki tüm uçuşlar aynı hava değerini paylaşır; model belirli günleri ezberleyebilir. B senaryosundaki yüksek skorun bir kısmı bundan gelir (rastgele bölmede aynı günün uçuşları hem eğitimde hem testte bulunur); A senaryosu bu etkiden arınmış, daha dürüst sayıdır.
- Özellik önemi, permütasyon yöntemiyle ölçülür; birbiriyle ilişkili değişkenler (ör. saat ve yoğunluk) önemi paylaşır.

Yeniden üretmek için: `pip install -r requirements-optional.txt scikit-learn numpy` ve `python scripts/predict_delay.py`.
