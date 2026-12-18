"""sql/03_queries.sql içindeki her sorguyu aerospace.db üzerinde çalıştırır; SQL hatası varsa 1 ile çıkar.

Boş veya küçük veritabanında (örnek veri) da çalışır: amaç sonuç değil, sorguların geçerli olduğunu doğrulamaktır.
Kullanım: python scripts/run_queries.py
"""
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "aerospace.db"


def statements(sql_text):
    """(etiket, sorgu) çiftleri üretir. Etiket, sorgudan önceki son '-- N) ...' yorumudur."""
    label, buffer = "", ""
    for line in sql_text.splitlines(keepends=True):
        if not buffer.strip():
            m = re.match(r"--\s*(\d+\).*)", line)
            if m:
                label = m.group(1).strip()
            if line.lstrip().startswith("--") or not line.strip():
                continue
        buffer += line
        if sqlite3.complete_statement(buffer):
            yield label, buffer.strip()
            buffer = ""


def main() -> int:
    if not DB.exists():
        print("aerospace.db yok: önce python scripts/build_db.py çalıştırın.")
        return 1
    conn = sqlite3.connect(DB)
    failed = total = 0
    for label, sql in statements((ROOT / "sql" / "03_queries.sql").read_text(encoding="utf-8")):
        total += 1
        try:
            rows = conn.execute(sql).fetchall()
            print(f"OK   {label[:70]} ({len(rows)} satır)")
        except sqlite3.Error as e:
            failed += 1
            print(f"FAIL {label[:70]}: {e}")
    print(f"\n{total} sorgu, {failed} hata.")
    return 1 if failed or total == 0 else 0


if __name__ == "__main__":
    sys.exit(main())
