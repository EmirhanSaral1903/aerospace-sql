"""aerospace.db dosyasını sıfırdan kurar.

data/raw altında ham veri varsa gerçek veriyi yükler (scripts/load_data.py),
yoksa sql/02_seed.sql içindeki küçük örnek veriyi kullanır.
"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import load_data  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "aerospace.db"
TABLES = ("country", "operator", "airport", "aircraft_type", "aircraft", "route", "flight", "weather_observation",
          "launch_site", "rocket", "launch", "satellite")


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript((ROOT / "sql" / "01_schema.sql").read_text(encoding="utf-8"))

        if (load_data.RAW / "satcat.csv").exists():
            print("Gerçek veri yükleniyor...")
            load_data.load_all(conn)
        else:
            print("data/raw bulunamadı, örnek veri yükleniyor...")
            conn.executescript((ROOT / "sql" / "02_seed.sql").read_text(encoding="utf-8"))

        load_data.compute_distances(conn)   # büyük daire mesafeleri (rota, fırlatma üssü -> havalimanı)

        # index ve view'lar veri yüklendikten sonra kurulur
        conn.executescript((ROOT / "sql" / "04_views_indexes.sql").read_text(encoding="utf-8"))
        conn.execute("ANALYZE")
        conn.executescript((ROOT / "sql" / "05_triggers.sql").read_text(encoding="utf-8"))

        for table in TABLES:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table:14} {count:>7} satır")

    print(f"\nVeritabanı hazır: {DB_PATH}")


if __name__ == "__main__":
    main()
