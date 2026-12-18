"""Tarayıcı sayfası (docs/) için küçültülmüş veritabanı ve örnek sorgu listesi üretir.

Girdi : aerospace.db (tam veri; önce scripts/build_db.py)
Çıktı : docs/aerospace-lite.db  (uçuş/hava/uçak satırları yok; uçuş özetleri hazır tablo olarak, 03_queries.sql'deki
                                 lite'ta çalışan sorgular için docs/queries.json)
Kullanım: python scripts/build_web_db.py
"""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_queries import statements  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "aerospace.db"
OUT = ROOT / "docs"
DST = OUT / "aerospace-lite.db"

COPY_TABLES = ["country", "operator", "airport", "aircraft_type", "route", "launch_site", "launch_site_airport_near",
               "rocket", "launch", "satellite"]
# Uçuş satırları yerine, aynı adlı hazır özet tablolar (view'lar bunları kullanan sorguları lite'ta da çalıştırır)
MATERIALIZE = ["v_daily_ops", "v_airline_delay_stats", "v_flight_year_summary"]
LITE_VIEWS = ["v_airport_connectivity", "v_launch_detail", "v_yearly_space_activity", "v_country_profile",
              "v_launch_site_stats", "v_rocket_stats", "v_route_detail", "v_launch_site_airport", "v_launch_site_airspace"]


def main():
    if not SRC.exists():
        raise SystemExit("aerospace.db yok: önce python scripts/build_db.py çalıştırın.")
    OUT.mkdir(exist_ok=True)
    DST.unlink(missing_ok=True)
    src = sqlite3.connect(SRC)
    dst = sqlite3.connect(DST)
    dst.execute("ATTACH DATABASE ? AS src", (str(SRC),))
    ddl = dict(src.execute("SELECT name, sql FROM sqlite_master WHERE sql IS NOT NULL AND type IN ('table','view')"))
    for t in COPY_TABLES:
        dst.execute(ddl[t])
        dst.execute(f"INSERT INTO main.{t} SELECT * FROM src.{t}")
    for (isql,) in src.execute("SELECT sql FROM sqlite_master WHERE type = 'index' AND sql IS NOT NULL "
                               f"AND tbl_name IN ({','.join('?' * len(COPY_TABLES))})", COPY_TABLES):
        dst.execute(isql)   # sorgu hızı için indexler de gelsin (tarayıcıda indexsiz tam tarama çok yavaş)
    for v in MATERIALIZE:   # tablo olarak somutlaştır
        dst.execute(f"CREATE TABLE main.{v} AS SELECT * FROM src.{v}")
    for v in LITE_VIEWS:
        dst.execute(ddl[v])
    dst.commit()
    dst.execute("DETACH DATABASE src")
    dst.execute("ANALYZE")
    dst.execute("VACUUM")
    dst.commit()

    # Lite'ta hatasız çalışan sorgular, örnek olarak sayfaya konur
    queries, skipped = [], 0
    for label, sql in statements((ROOT / "sql" / "03_queries.sql").read_text(encoding="utf-8")):
        try:
            dst.execute(sql).fetchall()
        except sqlite3.Error:
            skipped += 1
            continue
        queries.append({"title": label, "sql": sql.strip()})
    (OUT / "queries.json").write_text(json.dumps(queries, ensure_ascii=False, indent=1), encoding="utf-8")
    size = DST.stat().st_size / 1e6
    print(f"  docs/aerospace-lite.db: {size:.1f} MB, {len(queries)} örnek sorgu ({skipped} tanesi tam veri gerektiriyor)")


if __name__ == "__main__":
    main()
