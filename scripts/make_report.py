"""aerospace.db içinden grafik (SVG) ve rapor (Markdown) üretir. Dış kütüphane gerektirmez.

Çıktı: reports/figures/*.svg ve reports/REPORT.md
Kullanım: python scripts/make_report.py
"""
import math
import sqlite3
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports"
FIG = OUT / "figures"

# Renkler: dataviz referans paleti, açık yüzey. Tek seri için slot 1 (mavi).
SURFACE, INK, INK2 = "#ffffff", "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"
SERIES = "#257de0"
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'
W = 720


# --- Yardımcılar -----------------------------------------------------------

def tr(n, dec=0):
    """Türkçe sayı biçimi: 1.234,5"""
    s = f"{n:,.{dec}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def tick_label(n):
    """10.000'in altında tam, üstünde kompakt (10K)."""
    return tr(n) if abs(n) < 10000 else f"{n / 1000:g}K"


def nice_ticks(vmax, target=5):
    raw = vmax / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    top = math.ceil(vmax / step) * step
    n = int(round(top / step))
    return [i * step for i in range(n + 1)], top


def text(x, y, s, size=12, fill=INK2, anchor="start", weight=400, halo=False):
    """halo: yüzey renginde 3px kontur; altından geçen referans çizgisi/çubuk yazıyı bozmasın diye."""
    extra = f' stroke="{SURFACE}" stroke-width="3" paint-order="stroke"' if halo else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}"{extra}>{escape(str(s))}</text>')


def frame(height, title, subtitle, body, desc):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" '
        f'font-family=\'{FONT}\' role="img" aria-label="{escape(title)}">\n'
        f'<title>{escape(title)}</title><desc>{escape(desc)}</desc>\n'
        f'<rect width="{W}" height="{height}" fill="{SURFACE}"/>\n'
        + text(16, 26, title, 16, INK, weight=600) + "\n"
        + text(16, 46, subtitle, 12, INK2) + "\n"
        + "\n".join(body) + "\n</svg>\n"
    )


def hbar(title, subtitle, rows, value_fmt, ref=None, desc=""):
    """Yatay çubuk grafik. rows: [(etiket, değer)] sıralı. ref: (değer, ad) kesikli referans çizgisi."""
    row_h, bar_h, top, bottom = 28, 18, 76, 40
    n = len(rows)
    label_w = max(len(l) for l, _ in rows) * 6.6 + 8
    x0, x1 = 16 + label_w, W - 70
    ticks, vmax = nice_ticks(max(v for _, v in rows))
    sx = lambda v: x0 + (x1 - x0) * v / vmax
    plot_bottom = top + n * row_h
    body, labels = [], []
    for t in ticks:
        body.append(f'<line x1="{sx(t):.1f}" y1="{top - 6}" x2="{sx(t):.1f}" y2="{plot_bottom}" stroke="{GRID}" stroke-width="1"/>')
        body.append(text(sx(t), plot_bottom + 18, tick_label(t), 11, INK2, "middle"))
    body.append(f'<line x1="{x0}" y1="{top - 6}" x2="{x0}" y2="{plot_bottom}" stroke="{AXIS}" stroke-width="1"/>')
    for i, (label, v) in enumerate(rows):
        y = top + i * row_h
        length = sx(v) - x0
        r = 4
        if length > 2 * r:   # taban köşesi dik, veri ucu 4px yuvarlak
            d = (f"M{x0},{y} h{length - r:.1f} a{r},{r} 0 0 1 {r},{r} v{bar_h - 2 * r} "
                 f"a{r},{r} 0 0 1 -{r},{r} h-{length - r:.1f} z")
            body.append(f'<path d="{d}" fill="{SERIES}"/>')
        elif length > 0:
            body.append(f'<rect x="{x0}" y="{y}" width="{max(length, 1):.1f}" height="{bar_h}" fill="{SERIES}"/>')
        body.append(text(x0 - 8, y + bar_h / 2 + 4, label, 12, INK, "end"))
        labels.append(text(sx(v) + 6, y + bar_h / 2 + 4, value_fmt(v), 12, INK, halo=True))
    if ref:
        rv, rname = ref
        body.append(f'<line x1="{sx(rv):.1f}" y1="{top - 6}" x2="{sx(rv):.1f}" y2="{plot_bottom}" stroke="{INK2}" '
                    f'stroke-width="1.5" stroke-dasharray="6 4"/>')
        body.append(text(sx(rv) + 5, top - 12, f"{rname}: {value_fmt(rv)}", 11, INK2))
    body += labels   # yazılar referans çizgisinin üstünde kalsın
    return frame(plot_bottom + bottom, title, subtitle, body, desc or title)


SERIES2 = "#f47230"   # kategorik slot 2 (turuncu); slot 1 ile bitişik çift doğrulanmış


def hbar_grouped(title, subtitle, rows, series, value_fmt, desc=""):
    """Gruplu yatay çubuk: rows = [(etiket, [değer_1, değer_2])], series = [(ad, renk), (ad, renk)]."""
    bar_h, gap, group_gap, top, bottom = 12, 2, 14, 94, 40
    pitch = 2 * bar_h + gap + group_gap
    n = len(rows)
    label_w = max(len(l) for l, _ in rows) * 6.6 + 8
    x0, x1 = 16 + label_w, W - 70
    ticks, vmax = nice_ticks(max(v for _, vs in rows for v in vs))
    sx = lambda v: x0 + (x1 - x0) * v / vmax
    plot_bottom = top + n * pitch - group_gap
    body = []
    for t in ticks:
        body.append(f'<line x1="{sx(t):.1f}" y1="{top - 8}" x2="{sx(t):.1f}" y2="{plot_bottom}" stroke="{GRID}" stroke-width="1"/>')
        body.append(text(sx(t), plot_bottom + 18, tick_label(t), 11, INK2, "middle"))
    body.append(f'<line x1="{x0}" y1="{top - 8}" x2="{x0}" y2="{plot_bottom}" stroke="{AXIS}" stroke-width="1"/>')
    # gösterge: renk örneği + ad (metin renkleri metin tokenı)
    lx = x0
    for name, color in series:
        body.append(f'<rect x="{lx}" y="{top - 30}" width="10" height="10" rx="2" fill="{color}"/>')
        body.append(text(lx + 15, top - 21, name, 12, INK2))
        lx += 70
    labels = []
    for i, (label, vals) in enumerate(rows):
        y0 = top + i * pitch
        body.append(text(x0 - 8, y0 + bar_h + 5, label, 12, INK, "end"))
        for j, v in enumerate(vals):
            y = y0 + j * (bar_h + gap)
            length = sx(v) - x0
            r = 4
            color = series[j][1]
            if length > 2 * r:
                d = (f"M{x0},{y} h{length - r:.1f} a{r},{r} 0 0 1 {r},{r} v{bar_h - 2 * r} "
                     f"a{r},{r} 0 0 1 -{r},{r} h-{length - r:.1f} z")
                body.append(f'<path d="{d}" fill="{color}"/>')
            else:
                body.append(f'<rect x="{x0}" y="{y}" width="{max(length, 1):.1f}" height="{bar_h}" fill="{color}"/>')
            labels.append(text(sx(v) + 6, y + bar_h - 2, value_fmt(v), 11, INK, halo=True))
    body += labels
    return frame(plot_bottom + bottom, title, subtitle, body, desc or title)


def columns(title, subtitle, cols, value_fmt, y_unit, label_idx, desc=""):
    """Dikey sütun grafik. cols: [(etiket, değer)]. label_idx: değeri yazılacak sütunların indeksleri."""
    top, plot_h, bottom = 64, 220, 44
    n = len(cols)
    x0, x1 = 56, W - 20
    slot = (x1 - x0) / n
    bw = min(24, slot - 8)
    ticks, vmax = nice_ticks(max(v for _, v in cols), 4)
    sy = lambda v: top + plot_h - plot_h * v / vmax
    body = []
    for t in ticks:
        body.append(f'<line x1="{x0}" y1="{sy(t):.1f}" x2="{x1}" y2="{sy(t):.1f}" stroke="{GRID}" stroke-width="1"/>')
        body.append(text(x0 - 8, sy(t) + 4, tick_label(t), 11, INK2, "end"))
    body.append(f'<line x1="{x0}" y1="{sy(0):.1f}" x2="{x1}" y2="{sy(0):.1f}" stroke="{AXIS}" stroke-width="1"/>')
    for i, (label, v) in enumerate(cols):
        cx = x0 + slot * (i + 0.5)
        h = plot_h * v / vmax
        r = 4
        d = (f"M{cx - bw / 2:.1f},{sy(0):.1f} V{sy(v) + r:.1f} a{r},{r} 0 0 1 {r},-{r} h{bw - 2 * r:.1f} "
             f"a{r},{r} 0 0 1 {r},{r} V{sy(0):.1f} z") if h > 2 * r else \
            f'M{cx - bw / 2:.1f},{sy(0):.1f} v-{max(h, 1):.1f} h{bw:.1f} v{max(h, 1):.1f} z'
        body.append(f'<path d="{d}" fill="{SERIES}"/>')
        body.append(text(cx, sy(0) + 16, label, 11, INK2, "middle"))
        if i in label_idx:
            body.append(text(cx, sy(v) - 6, value_fmt(v), 12, INK, "middle"))
    body.append(text(x0 + (x1 - x0) / 2, top + plot_h + 36, y_unit, 11, INK2, "middle"))
    return frame(top + plot_h + bottom, title, subtitle, body, desc or title)


def line(title, subtitle, pts, value_fmt, peak_label, desc=""):
    """Tek serili çizgi grafik. pts: [(yıl, değer)]. Uç ve zirve doğrudan etiketlenir."""
    top, plot_h, bottom = 64, 200, 40
    x0, x1 = 56, W - 90
    years = [p[0] for p in pts]
    ticks, vmax = nice_ticks(max(v for _, v in pts), 4)
    sx = lambda yr: x0 + (x1 - x0) * (yr - years[0]) / (years[-1] - years[0])
    sy = lambda v: top + plot_h - plot_h * v / vmax
    body = []
    for t in ticks:
        body.append(f'<line x1="{x0}" y1="{sy(t):.1f}" x2="{x1}" y2="{sy(t):.1f}" stroke="{GRID}" stroke-width="1"/>')
        body.append(text(x0 - 8, sy(t) + 4, tick_label(t), 11, INK2, "end"))
    body.append(f'<line x1="{x0}" y1="{sy(0):.1f}" x2="{x1}" y2="{sy(0):.1f}" stroke="{AXIS}" stroke-width="1"/>')
    for yr in range(math.ceil(years[0] / 10) * 10, years[-1] + 1, 10):
        body.append(text(sx(yr), sy(0) + 18, yr, 11, INK2, "middle"))
    path = " ".join(f"{'M' if i == 0 else 'L'}{sx(y):.1f},{sy(v):.1f}" for i, (y, v) in enumerate(pts))
    area = f"{path} L{sx(years[-1]):.1f},{sy(0):.1f} L{sx(years[0]):.1f},{sy(0):.1f} z"
    body.append(f'<path d="{area}" fill="{SERIES}" fill-opacity="0.10"/>')
    body.append(f'<path d="{path}" fill="none" stroke="{SERIES}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    py, pv = max(pts, key=lambda p: p[1])
    ey, ev = pts[-1]
    for (yy, vv) in {(py, pv), (ey, ev)}:   # 2px yüzey halkalı uç noktaları
        body.append(f'<circle cx="{sx(yy):.1f}" cy="{sy(vv):.1f}" r="4" fill="{SERIES}" stroke="{SURFACE}" stroke-width="2"/>')
    if py != ey:
        body.append(text(sx(py) - 8, sy(pv) - 8, f"{peak_label} {py}: {value_fmt(pv)}", 12, INK, "end"))
    body.append(text(sx(ey) + 8, sy(ev) + 4, f"{ey}: {value_fmt(ev)}", 12, INK))
    return frame(top + plot_h + bottom, title, subtitle, body, desc or title)


def save(name, svg):
    FIG.mkdir(parents=True, exist_ok=True)
    (FIG / name).write_text(svg, encoding="utf-8")
    print("  yazıldı:", f"reports/figures/{name}")


# --- Veri ------------------------------------------------------------------

def main():
    db = ROOT / "aerospace.db"
    if not db.exists():
        raise SystemExit("aerospace.db yok: önce python scripts/build_db.py çalıştırın.")
    c = sqlite3.connect(db)
    q = lambda sql: c.execute(sql).fetchall()
    one = lambda sql: c.execute(sql).fetchone()[0]

    kpi = {
        "airports": one("SELECT COUNT(*) FROM airport"),
        "routes": one("SELECT COUNT(*) FROM route"),
        "flights": one("SELECT COUNT(*) FROM flight"),
        "launches": one("SELECT COUNT(*) FROM launch"),
        "satellites": one("SELECT COUNT(*) FROM satellite"),
        "avg_delay": one("SELECT AVG((julianday(actual_dep)-julianday(scheduled_dep))*1440) FROM flight WHERE actual_dep IS NOT NULL"),
        "cancel_pct": one("SELECT 100.0*SUM(status='cancelled')/COUNT(*) FROM flight"),
    }

    # 1-2) Yıllık fırlatma ve uydu
    yearly = {y: (l, s or 0) for y, l, s in q("SELECT year, launches, satellites FROM v_yearly_space_activity")}
    years = range(min(yearly), max(yearly) + 1)
    launches = [(y, yearly.get(y, (0, 0))[0]) for y in years]
    sats = [(y, yearly.get(y, (0, 0))[1]) for y in years]
    save("01_launches_per_year.svg", line(
        "Yıllık yörünge fırlatması", "SATCAT'ta yüklü uydusu olan fırlatmalar, 1957-" + str(max(yearly)),
        launches, lambda v: tr(v), "zirve", "Yıllara göre fırlatma sayısı çizgi grafiği"))
    save("02_satellites_per_year.svg", line(
        "Yıllık fırlatılan uydu sayısı", "Aynı fırlatmalardaki yükler (PAY), 1957-" + str(max(yearly)),
        sats, lambda v: tr(v), "zirve", "Yıllara göre fırlatılan uydu sayısı çizgi grafiği"))

    # 3) Havayolu gecikmesi, iki yıl yan yana
    per_year = q("""
        SELECT airline, CAST(strftime('%Y', scheduled_dep) AS INTEGER) AS year, COUNT(*) AS flights,
               AVG(dep_delay_min) AS avg_dep
        FROM v_flight_detail WHERE dep_delay_min IS NOT NULL GROUP BY airline, year HAVING flights > 1000""")
    by_airline = {}
    for airline, year, _, avg in per_year:
        by_airline.setdefault(airline, {})[year] = avg
    both = {a: d for a, d in by_airline.items() if 2013 in d and 2023 in d}
    airline_rows = sorted(((a, [d[2013], d[2023]]) for a, d in both.items()), key=lambda r: -r[1][1])
    save("03_airline_delay.svg", hbar_grouped(
        "Havayolu başına ortalama kalkış gecikmesi: 2013 ve 2023",
        "New York çıkışlı; iki yılda da 1.000'den fazla uçuşu olan havayolları (dakika)",
        airline_rows, [("2013", SERIES), ("2023", SERIES2)], lambda v: tr(v, 1),
        "Havayollarına göre iki yılın ortalama kalkış gecikmesi gruplu yatay çubuk grafiği"))

    # 4) Günün saatine göre gecikme
    hours = q("SELECT CAST(strftime('%H', scheduled_dep) AS INTEGER) h, "
              "AVG((julianday(actual_dep)-julianday(scheduled_dep))*1440), COUNT(*) FROM flight "
              "WHERE actual_dep IS NOT NULL GROUP BY h HAVING COUNT(*) > 1000 ORDER BY h")
    cols = [(f"{h:02d}", d) for h, d, _ in hours]
    vals = [d for _, d in cols]
    save("04_delay_by_hour.svg", columns(
        "Günün saatine göre ortalama kalkış gecikmesi", "Planlanan kalkış saati, New York çıkışlı 2013 ve 2023 uçuşları birlikte",
        cols, lambda v: tr(v, 1), "planlanan kalkış saati (yerel)", {vals.index(min(vals)), vals.index(max(vals))},
        "Saate göre ortalama gecikme sütun grafiği"))

    # 5) Hava koşulları
    weather_rows = q("""
        SELECT label, AVG(dep_delay_min), COUNT(*) FROM (
          SELECT dep_delay_min, CASE WHEN precip_in = 0 THEN 'Yağış yok'
                                     WHEN precip_in < 0.1 THEN 'Hafif yağış'
                                     ELSE 'Yoğun yağış' END AS label
          FROM v_flight_weather WHERE precip_in IS NOT NULL AND dep_delay_min IS NOT NULL
          UNION ALL
          SELECT dep_delay_min, CASE WHEN visibility_mi < 1 THEN 'Görüş < 1 mil'
                                     WHEN visibility_mi < 5 THEN 'Görüş 1-5 mil'
                                     WHEN visibility_mi < 10 THEN 'Görüş 5-10 mil'
                                     ELSE 'Görüş 10 mil (açık)' END
          FROM v_flight_weather WHERE visibility_mi IS NOT NULL AND dep_delay_min IS NOT NULL
        ) GROUP BY label ORDER BY AVG(dep_delay_min) DESC""")
    save("05_weather_delay.svg", hbar(
        "Hava koşuluna göre ortalama kalkış gecikmesi",
        "2013 ve 2023 birlikte; yağış ve görüş grupları birbirinden bağımsız kesitlerdir (dakika)",
        [(l, d) for l, d, _ in weather_rows], lambda v: tr(v, 1) + " dk",
        ref=(kpi["avg_delay"], "genel ortalama"), desc="Yağış ve görüş koşuluna göre ortalama gecikme çubuk grafiği"))

    # 6) En bağlantılı havalimanları
    ports = q("SELECT a.iata_code || ' ' || a.city, COUNT(*) FROM route r JOIN airport a ON a.airport_id = r.origin_id "
              "GROUP BY a.airport_id ORDER BY COUNT(*) DESC LIMIT 10")
    save("06_top_airports.svg", hbar(
        "En çok kalkış rotası olan 10 havalimanı", "OpenFlights rota verisi; havayolu başına ayrı sayılan benzersiz rotalar",
        ports, lambda v: tr(v), desc="En çok rotası olan havalimanları çubuk grafiği"))

    # 7) Yörünge sınıfı
    names = {"LEO": "LEO (alçak)", "SSO": "SSO (güneş eşzamanlı)", "GEO": "GEO (sabit)", "MEO": "MEO (orta)",
             "HEO": "HEO (eliptik)", "other": "Diğer"}
    orbits = q("SELECT orbit_class, COUNT(*) FROM satellite WHERE orbit_class IS NOT NULL "
               "GROUP BY orbit_class ORDER BY COUNT(*) DESC")
    save("07_orbit_classes.svg", hbar(
        "Uyduların yörünge sınıfı", "Kataloglanmış yükler; sınıf, apogee/perigee/eğimden türetildi",
        [(names.get(k, k), v) for k, v in orbits], lambda v: tr(v), desc="Yörünge sınıfına göre uydu sayısı çubuk grafiği"))

    # 8) Roketler
    rockets = q("SELECT ro.name, COUNT(*) FROM launch l JOIN rocket ro USING (rocket_id) "
                "GROUP BY ro.rocket_id ORDER BY COUNT(*) DESC LIMIT 10")
    save("08_top_rockets.svg", hbar(
        "En çok fırlatma yapan 10 roket tipi", "McDowell GCAT ile eşleşen yörünge fırlatmaları",
        rockets, lambda v: tr(v), desc="Roket tiplerine göre fırlatma sayısı çubuk grafiği"))

    # 11) Rota mesafesi dağılımı
    buckets = q("SELECT CAST(distance_km / 1000 AS INTEGER) AS b, COUNT(*) FROM route "
                "WHERE distance_km IS NOT NULL GROUP BY b ORDER BY b")
    bk = {b: n for b, n in buckets}
    top_b = 14
    cols = [(f"{b}-{b + 1}" if b < top_b else f"{b}+", sum(n for k, n in bk.items() if (k == b if b < top_b else k >= b)))
            for b in range(0, top_b + 1)]
    mode_idx = max(range(len(cols)), key=lambda i: cols[i][1])
    save("11_route_distance.svg", columns(
        "Rotaların mesafe dağılımı", "OpenFlights rotaları; büyük daire mesafesi, 1.000 km'lik gruplar",
        cols, lambda v: tr(v), "mesafe (bin km)", {mode_idx}, "Rota mesafesi dağılımı sütun grafiği"))

    # 12) Mesafe grubuna göre gecikme
    dist_groups = q("""
        SELECT CASE WHEN distance_km < 800  THEN '< 800 km'
                    WHEN distance_km < 1600 THEN '800-1.600 km'
                    WHEN distance_km < 3200 THEN '1.600-3.200 km'
                    ELSE '> 3.200 km' END AS g,
               AVG(dep_delay_min), AVG(arr_delay_min), COUNT(*), MIN(distance_km)
        FROM v_flight_detail WHERE dep_delay_min IS NOT NULL AND arr_delay_min IS NOT NULL
        GROUP BY g ORDER BY MIN(distance_km)""")
    save("12_delay_by_distance.svg", hbar_grouped(
        "Uçuş mesafesine göre gecikme: kalkış ve varış",
        "New York çıkışlı 2013 + 2023 uçuşları (dakika); kalkışı ve varışı kayıtlı uçuşlar",
        [(g, [d, a]) for g, d, a, _, _ in dist_groups], [("Kalkış", SERIES), ("Varış", SERIES2)],
        lambda v: tr(v, 1), "Mesafe grubuna göre ortalama kalkış ve varış gecikmesi"))

    # 9) Fırlatma üsleri
    sites = q("SELECT name || ' (' || COALESCE(country, '?') || ')', launches FROM v_launch_site_stats "
              "ORDER BY launches DESC LIMIT 10")
    save("09_top_launch_sites.svg", hbar(
        "En çok fırlatma yapılan 10 üs", "McDowell GCAT üs kodlarıyla; aynı bölgedeki farklı rampa kodları ayrı sayılır",
        sites, lambda v: tr(v), desc="Fırlatma üslerine göre fırlatma sayısı çubuk grafiği"))

    # 10) On yıllara göre başarısız fırlatma oranı
    decades = q("SELECT (CAST(strftime('%Y', launch_date) AS INTEGER) / 10) * 10, "
                "100.0 * SUM(outcome = 'failure') / COUNT(*), COUNT(*) FROM launch GROUP BY 1 ORDER BY 1")
    save("10_failure_rate_by_decade.svg", columns(
        "Başarısız fırlatma oranı, on yıllara göre", "Sonucu bilinen ve bilinmeyen tüm yörünge ve derin uzay fırlatmaları (%)",
        [(f"{d}'ler", v) for d, v, _ in decades], lambda v: tr(v, 1) + "%", "on yıl",
        set(range(len(decades))), "On yıllara göre başarısız fırlatma oranı sütun grafiği"))

    # --- Rapor ---------------------------------------------------------------
    peak_l = max(launches, key=lambda p: p[1])
    peak_s = max(sats, key=lambda p: p[1])
    summary = {y: r for y, *r in q("SELECT * FROM v_flight_year_summary")}
    s13, s23 = summary[2013], summary[2023]
    change = sorted(((a, d[2023] - d[2013]) for a, d in both.items()), key=lambda x: x[1])
    up, down = change[-1], change[0]
    w = {l: d for l, d, _ in weather_rows}
    fail_total = one("SELECT COUNT(*) FROM launch WHERE outcome = 'failure'")
    unknown_total = one("SELECT COUNT(*) FROM launch WHERE outcome = 'unknown'")
    fail_first, fail_last = decades[0][1], decades[-1][1]
    dist_summary = q("SELECT distance_class, COUNT(*), ROUND(AVG(distance_km)) FROM v_route_detail "
                     "WHERE distance_km IS NOT NULL GROUP BY distance_class")
    n_routes = sum(n for _, n, _ in dist_summary)
    pct = {k: 100.0 * n / n_routes for k, n, _ in dist_summary}
    avg_km = one("SELECT AVG(distance_km) FROM route WHERE distance_km IS NOT NULL")
    long_air = q("SELECT airline, COUNT(*) n, AVG(distance_km) FROM v_route_detail WHERE distance_km IS NOT NULL "
                 "GROUP BY airline HAVING n >= 100 ORDER BY AVG(distance_km) DESC LIMIT 1")[0]
    near = q("SELECT launch_site, iata_code, ROUND(distance_km, 1) FROM v_launch_site_airport "
             "WHERE distance_km IS NOT NULL ORDER BY distance_km LIMIT 3")
    far = q("SELECT launch_site, iata_code, ROUND(distance_km) FROM v_launch_site_airport "
            "WHERE distance_km IS NOT NULL ORDER BY distance_km DESC LIMIT 1")[0]
    g_first, g_last = dist_groups[0], dist_groups[-1]
    best_h, worst_h = min(hours, key=lambda r: r[1]), max(hours, key=lambda r: r[1])

    md = f"""# Aerospace SQL: rapor

`aerospace.db` üzerinden `scripts/make_report.py` ile üretilir. Veri kaynakları ve sınırlamalar için [README](../README.md).

## Veri özeti

| Havacılık | | Uzay | |
|---|---|---|---|
| Havalimanı | {tr(kpi['airports'])} | Fırlatma | {tr(kpi['launches'])} |
| Rota | {tr(kpi['routes'])} | Uydu (yük) | {tr(kpi['satellites'])} |
| Uçuş (New York çıkışlı, 2013 + 2023) | {tr(kpi['flights'])} | | |

## Uzay

![Yıllık fırlatma](figures/01_launches_per_year.svg)

![Yıllık uydu](figures/02_satellites_per_year.svg)

- Yıllık fırlatma sayısı {peak_l[0]} yılında {tr(peak_l[1])} ile, fırlatılan uydu sayısı ise {peak_s[0]} yılında {tr(peak_s[1])} ile zirve yaptı. Uydu sayısının fırlatmadan çok daha hızlı artması, tek fırlatmada çok sayıda küçük uydu (kümeler) taşınmasından gelir.
- Fırlatmaların çoğu `LEO` ve `SSO` yörüngelerine gider.

![Yörünge sınıfı](figures/07_orbit_classes.svg)

![Roketler](figures/08_top_rockets.svg)

![Fırlatma üsleri](figures/09_top_launch_sites.svg)

![Başarısız fırlatma oranı](figures/10_failure_rate_by_decade.svg)

- Veritabanında {tr(fail_total)} başarısız fırlatma var; başarısızlık oranı {decades[0][0]}'lerde %{tr(fail_first, 0)} iken {decades[-1][0]}'lerde %{tr(fail_last, 1)}'e düştü. Sonucu bilinmeyen {tr(unknown_total)} fırlatma var.
- Fırlatmalar SATCAT'tan, roket, üs ve sonuç bilgisi GCAT'tan gelir. SATCAT'ta yükü olmayan (çoğunlukla başarısız) GCAT fırlatmaları ayrıca eklendi.
- Üs kodları GCAT'ın ayrıntı düzeyindedir: aynı bölgedeki farklı rampa grupları (ör. Baykonur ve GIK-5, Vandenberg ve VS) ayrı üs sayılır.
- Üssün ülkesi, onu işleten devlettir (Sovyetler Birliği Rusya'ya bağlanır; Baykonur Kazakistan'dadır).

## Havacılık

![Havalimanları](figures/06_top_airports.svg)

## Gecikme analizi (New York, 2013 ve 2023)

İki yıl, aynı havalimanlarından (JFK, LGA, EWR) kalkan uçuşlar:

| | 2013 | 2023 |
|---|---|---|
| Uçuş | {tr(s13[0])} | {tr(s23[0])} |
| İptal oranı | %{tr(s13[1], 1)} | %{tr(s23[1], 1)} |
| Sapma oranı | %{tr(s13[2], 1)} | %{tr(s23[2], 1)} |
| Ortalama kalkış gecikmesi | {tr(s13[3], 1)} dk | {tr(s23[3], 1)} dk |
| Ortalama varış gecikmesi | {tr(s13[4], 1)} dk | {tr(s23[4], 1)} dk |
| 15 dk'dan fazla geciken kalkış | %{tr(s13[5], 1)} | %{tr(s23[5], 1)} |

![Havayolu gecikmesi](figures/03_airline_delay.svg)

- İki yılda da 1.000'den fazla uçuşu olan {len(both)} havayolundan gecikmesi en çok artan **{up[0]}** ({'+' if up[1] > 0 else ''}{tr(up[1], 1)} dk), en çok azalan **{down[0]}** ({'+' if down[1] > 0 else ''}{tr(down[1], 1)} dk).
- Kalkış gecikmesi ortalamada arttı ({tr(s13[3], 1)} → {tr(s23[3], 1)} dk), varış gecikmesi ise azaldı ({tr(s13[4], 1)} → {tr(s23[4], 1)} dk). Planlanan uçuş süreleri değişmiş olabilir; bu veriden nedenini söyleyemeyiz.

![Saate göre gecikme](figures/04_delay_by_hour.svg)

- Gecikme gün içinde birikir: en düşük {best_h[0]:02d}:00 grubu ({tr(best_h[1], 1)} dk), en yüksek {worst_h[0]:02d}:00 grubu ({tr(worst_h[1], 1)} dk).

![Hava koşulu](figures/05_weather_delay.svg)

- Yağışsız saatlerde ortalama {tr(w['Yağış yok'], 1)} dk, yoğun yağışta {tr(w['Yoğun yağış'], 1)} dk. Görüşü 1 milin altında olan saatlerde {tr(w['Görüş < 1 mil'], 1)} dk.

## Rota mesafesi

![Rota mesafesi](figures/11_route_distance.svg)

- {tr(n_routes)} rotanın ortalama mesafesi {tr(avg_km)} km. Rotaların %{tr(pct['kısa'], 0)}'si kısa (< 1.500 km), %{tr(pct['orta'], 0)}'si orta, %{tr(pct['uzun'], 0)}'si uzun (> 4.000 km) mesafelidir. Ortalama rota mesafesi en yüksek havayolu **{long_air[0]}** ({tr(long_air[2])} km, en az 100 rotası olanlar arasında).
- Mesafe, `haversine` ile hesaplanan büyük daire mesafesidir (uçulan yol değil). New York rotalarında veri setinin kendi mesafeleriyle karşılaştırıldı: oran ortalama 0,999 (224 rota, en uç değerler 0,975-1,003).

![Mesafeye göre gecikme](figures/12_delay_by_distance.svg)

- Kalkış gecikmesi mesafeyle düzgün artmaz ({tr(g_first[1], 1)} dk en kısa grupta, {tr(g_last[1], 1)} dk en uzun grupta), ama varış gecikmesi en uzun uçuşlarda belirgin biçimde daha düşüktür ({tr(g_first[2], 1)} dk → {tr(g_last[2], 1)} dk): uzun uçuşlar kalkıştaki gecikmeyi havada daha çok telafi eder.
- Fırlatma üslerinin en yakın IATA kodlu havalimanına uzaklığı: {near[0][0]} {tr(near[0][2], 1)} km ({near[0][1]}), {near[1][0]} {tr(near[1][2], 1)} km ({near[1][1]}), {near[2][0]} {tr(near[2][2], 1)} km ({near[2][1]}); en uzağı {far[0]} {tr(far[2])} km ({far[1]}). Bazı üs koordinatları yaklaşıktır (ör. deniz ve ada üsleri); en uzak değer bu yüzden güvenilir değildir.

### Dikkat

- Rota mesafeleri OpenFlights'taki koordinatlara dayanır; bir havalimanı kaydı hatalıysa mesafe de hatalı çıkar (4 rota bu yüzden imkânsız uzunlukta bulundu ve mesafesi boş bırakıldı).
- Bu bir gözlem verisi: hava koşulu ile gecikme birlikte değişir, ama tek başına nedeni gösterdiği söylenemez (yoğun saat, mevsim ve havayolu etkileri karışır).
- Hava gözlemi planlanan kalkış saatinin saat başına göre eşleşir; yağış ve görüş grupları aynı uçuşları farklı kesitlerden gösterir, toplanmamalıdır.
- Uçuş verisi iki yıl (2013 ve 2023) ve yalnızca New York çıkışlıdır; sonuçlar başka havalimanlarına genellenmez. Saat ve hava grafikleri iki yılı birlikte gösterir.
- İki yılın havayolu listesi aynı değil (ör. 2013'te ExpressJet ve US Airways, 2023'te Republic, Spirit ve Allegiant var); karşılaştırma yalnızca iki yılda da bulunan havayollarını kapsar.
"""
    OUT.mkdir(exist_ok=True)
    (OUT / "REPORT.md").write_text(md, encoding="utf-8")
    print("  yazıldı: reports/REPORT.md")


if __name__ == "__main__":
    main()
