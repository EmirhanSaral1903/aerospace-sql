"""Kalkış gecikmesi (> 15 dk) tahmini: v_flight_features üzerinde gradient boosting.

İsteğe bağlı bağımlılıklar: scikit-learn, numpy (requirements-optional.txt). Çıktı:
reports/PREDICTION.md, reports/figures/13_delay_feature_importance.svg, 14_delay_risk_deciles.svg

Değerlendirme iki senaryoda yapılır:
  A) 2013 verisiyle eğit, 2023'te test et (dağılım kayması: 10 yıl sonrası)
  B) 2023 içinde rastgele %80 / %20 bölme
Yalnızca kalkıştan önce bilinen özellikler kullanılır (sızıntı yok). Hava gözlemi planlanan saatin gözlemidir;
gerçek bir sistemde yerine hava tahmini konurdu, bu yüzden sonuçlar hafif iyimserdir.
Kullanım: python scripts/predict_delay.py
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_report as mr  # noqa: E402  (grafik yardımcıları)

ROOT = mr.ROOT
CATS = ["airline", "origin", "destination"]
NUMS = ["month", "day_of_week", "hour", "distance_km", "aircraft_seats", "aircraft_age", "temp_f",
        "wind_speed_mph", "wind_gust_mph", "precip_in", "visibility_mi", "pressure_mb", "origin_hour_flights"]
FEATS = CATS + NUMS
NAMES = {"airline": "Havayolu", "origin": "Kalkış havalimanı", "destination": "Varış havalimanı",
         "month": "Ay", "day_of_week": "Haftanın günü", "hour": "Saat", "distance_km": "Rota mesafesi",
         "aircraft_seats": "Uçak koltuk sayısı", "aircraft_age": "Uçak yaşı", "temp_f": "Sıcaklık",
         "wind_speed_mph": "Rüzgâr hızı", "wind_gust_mph": "Rüzgâr hamlesi", "precip_in": "Yağış",
         "visibility_mi": "Görüş mesafesi", "pressure_mb": "Basınç", "origin_hour_flights": "Saatlik yoğunluk"}


def load(c):
    cols = ["year", "delayed_15"] + FEATS
    rows = c.execute(f"SELECT {', '.join(cols)} FROM v_flight_features WHERE delayed_15 IS NOT NULL").fetchall()
    code = {k: {} for k in CATS}
    n = len(rows)
    X = np.full((n, len(FEATS)), np.nan)
    y = np.empty(n, dtype=np.int8)
    year = np.empty(n, dtype=np.int16)
    for i, r in enumerate(rows):
        year[i], y[i] = r[0], r[1]
        for j, v in enumerate(r[2:]):
            if j < len(CATS):
                X[i, j] = code[CATS[j]].setdefault(v, len(code[CATS[j]]))
            elif v is not None:
                X[i, j] = v
    return X, y, year


def make_model():
    return HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.08, max_leaf_nodes=48, min_samples_leaf=100, l2_regularization=1.0,
        categorical_features=list(range(len(CATS))), early_stopping=True, validation_fraction=0.1,
        n_iter_no_change=20, random_state=7)


def deciles(p, y):
    """Risk skoruna göre 10 eşit gruba böl (1 = en düşük risk); her grupta gerçek gecikme oranı (%)."""
    order = np.argsort(p)
    return [100.0 * y[idx].mean() for idx in np.array_split(order, 10)]


def evaluate(name, Xtr, ytr, Xte, yte, hour_idx):
    model = make_model().fit(Xtr, ytr)
    p = model.predict_proba(Xte)[:, 1]
    # Basit referans: yalnızca saate göre eğitim ortalaması
    hr_rate = {h: ytr[Xtr[:, hour_idx] == h].mean() for h in np.unique(Xtr[:, hour_idx])}
    base = np.array([hr_rate.get(h, ytr.mean()) for h in Xte[:, hour_idx]])
    res = {"name": name, "train": len(ytr), "test": len(yte), "prev": 100 * yte.mean(),
           "auc": roc_auc_score(yte, p), "ap": average_precision_score(yte, p),
           "base_auc": roc_auc_score(yte, base), "base_ap": average_precision_score(yte, base),
           "iters": model.n_iter_, "deciles": deciles(p, yte)}
    return model, res


def main():
    db = ROOT / "aerospace.db"
    if not db.exists():
        raise SystemExit("aerospace.db yok: önce python scripts/build_db.py çalıştırın.")
    c = sqlite3.connect(db)
    X, y, year = load(c)
    years = sorted(set(year.tolist()))
    if years != [2013, 2023]:
        raise SystemExit(f"2013 ve 2023 uçuş verisi gerekli (bulunan: {years}); tam veriyle build_db.py çalıştırın.")
    hour_idx = FEATS.index("hour")
    print(f"  {len(y):,} uçuş (iptaller hariç), 15 dk+ gecikme: %{100 * y.mean():.1f}")

    a, b = year == 2013, year == 2023
    model_a, res_a = evaluate("A) 2013 ile eğit → 2023'te test", X[a], y[a], X[b], y[b], hour_idx)
    print(f"  A: AUC {res_a['auc']:.3f}, AP {res_a['ap']:.3f} (referans AUC {res_a['base_auc']:.3f})")

    idx = np.flatnonzero(b)
    rng = np.random.default_rng(7)
    rng.shuffle(idx)
    cut = int(0.8 * len(idx))
    tr_i, te_i = idx[:cut], idx[cut:]
    model_b, res_b = evaluate("B) 2023 içinde %80 / %20", X[tr_i], y[tr_i], X[te_i], y[te_i], hour_idx)
    print(f"  B: AUC {res_b['auc']:.3f}, AP {res_b['ap']:.3f} (referans AUC {res_b['base_auc']:.3f})")

    # Özellik önemi: senaryo A modelinde, 2023 test örnekleminde AUC düşüşü (permütasyon)
    sub = rng.choice(np.flatnonzero(b), 30000, replace=False)
    pi = permutation_importance(model_a, X[sub], y[sub], scoring="roc_auc", n_repeats=3, random_state=7, n_jobs=1)
    imp = sorted(zip(FEATS, pi.importances_mean), key=lambda t: -t[1])
    imp_rows = [(NAMES[f], max(v, 0.0) * 100) for f, v in imp[:10]]
    imp_rows.sort(key=lambda t: -t[1])

    fmt_pp = lambda v: f"{mr.tr(v, 2)} puan"
    mr.save("13_delay_feature_importance.svg", mr.hbar(
        "Gecikmeyi en çok ne belirliyor?", "Değişkeni karıştırınca ROC-AUC kaybı (puan), 2013 modeli, 2023 test örneklemi",
        imp_rows, fmt_pp, desc="Permütasyon önemi"))
    dec = res_a["deciles"]
    mr.save("14_delay_risk_deciles.svg", mr.columns(
        "Yüksek riskli dediği uçuşlar gerçekten gecikiyor",
        "Model risk skoruna göre 10 eşit grup (1 = en düşük risk), 2023 uçuşlarında gerçek gecikme oranı",
        [(str(i + 1), v) for i, v in enumerate(dec)], lambda v: f"%{mr.tr(v, 0)}", "Risk grubu (decile)",
        {0, 4, 9}, desc="Risk decile grafiği"))

    t = lambda r: (f"| {r['name']} | {mr.tr(r['train'])} | {mr.tr(r['test'])} | %{mr.tr(r['prev'], 1)} | "
                   f"{mr.tr(r['auc'], 3)} | {mr.tr(r['base_auc'], 3)} | {mr.tr(r['ap'], 3)} | {mr.tr(r['base_ap'], 3)} |")
    lift = res_a["deciles"][-1] / res_a["prev"]
    md = [
        "# Gecikme tahmini",
        "",
        "Hedef: bir uçuşun **kalkış gecikmesinin 15 dakikadan uzun olması**. Özellikler `v_flight_features` view'ından gelir "
        "(plan saati, havayolu, rota, mesafe, uçak tipi ve yaşı, planlanan saatteki hava gözlemi, aynı havalimanı-saatteki planlı uçuş sayısı). "
        "Model: scikit-learn `HistGradientBoostingClassifier`. İptal edilen uçuşlar hariç tutulmuştur.",
        "",
        "## Sonuçlar",
        "",
        "| Senaryo | Eğitim | Test | Gecikme oranı | ROC-AUC | Referans AUC | Ort. kesinlik (AP) | Referans AP |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
        t(res_a), t(res_b),
        "",
        "Referans: yalnızca günün saatine göre eğitim ortalamasını kullanan basit tahmin. AUC 0,5 şans düzeyidir; "
        "AP için şans düzeyi gecikme oranının kendisidir.",
        "",
        f"En yüksek riskli %10'luk grupta 2023 uçuşlarının %{mr.tr(dec[-1], 0)}'i gecikti; "
        f"bu, genel orana göre {mr.tr(lift, 1)} kat (lift). En düşük riskli grupta oran %{mr.tr(dec[0], 0)}.",
        "",
        "![Özellik önemi](figures/13_delay_feature_importance.svg)",
        "",
        "![Risk grupları](figures/14_delay_risk_deciles.svg)",
        "",
        "## Dikkat edilecekler",
        "",
        "- **Hava gözlemi, tahmin yerine geçer.** Gerçek kullanımda kalkıştan önce yalnızca hava *tahmini* bilinir; bu yüzden sonuçlar hafif iyimserdir.",
        "- **Önceki uçuşun gecikmesi kullanılmadı.** Veri yalnızca New York kalkışlarını içerir, bu yüzden uçağın zincirleme rotasyonu izlenemez. "
        "Gerçek hayatta bu, en güçlü tek sinyaldir.",
        "- **Veri kayması.** Senaryo A, 10 yıl önceki davranışla bugünü tahmin eder; B ile arasındaki fark bu kaymanın bedelidir.",
        "- Özellik önemi, permütasyon yöntemiyle ölçülür; birbiriyle ilişkili değişkenler (ör. saat ve yoğunluk) önemi paylaşır.",
        "",
        "Yeniden üretmek için: `pip install -r requirements-optional.txt scikit-learn numpy` ve `python scripts/predict_delay.py`.",
        "",
    ]
    (ROOT / "reports" / "PREDICTION.md").write_text("\n".join(md), encoding="utf-8")
    print("  yazıldı: reports/PREDICTION.md")


if __name__ == "__main__":
    main()
