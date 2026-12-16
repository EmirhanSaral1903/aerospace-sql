"""aerospace.db dosyasını sıfırdan kurar: şema + örnek veri."""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "aerospace.db"
SQL_FILES = ["01_schema.sql", "02_seed.sql"]


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        for name in SQL_FILES:
            script = (ROOT / "sql" / name).read_text(encoding="utf-8")
            conn.executescript(script)
        conn.execute("PRAGMA foreign_keys = ON")

        for table in ("country", "operator", "airport", "route", "flight",
                      "rocket", "launch", "satellite"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table:10} {count} satır")

    print(f"\nVeritabanı hazır: {DB_PATH}")


if __name__ == "__main__":
    main()
