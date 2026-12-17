"""Trigger'ları aerospace.db üzerinde dener. Her test bir transaction içinde çalışır ve geri alınır,
yani veritabanı değişmez. Kullanım: python scripts/test_triggers.py"""
import sqlite3
import sys
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "aerospace.db"
conn = sqlite3.connect(DB, isolation_level=None)   # transaction'ları elle yönet
failed = 0


def run(name, sql, params=(), expect_error=None, check=None):
    """expect_error: hata mesajında geçmesi gereken metin. check: (sorgu, beklenen) -> sonuç doğrulama."""
    global failed
    conn.execute("BEGIN")
    try:
        try:
            conn.execute(sql, params)
            error = None
        except sqlite3.Error as e:
            error = str(e)

        ok = (expect_error in error) if expect_error else error is None
        if ok and check:
            ok = conn.execute(check[0]).fetchone()[0] == check[1]
        print(f"{'OK  ' if ok else 'FAIL'} {name}" + ("" if ok else f"  (hata: {error})"))
        failed += not ok
    finally:
        conn.execute("ROLLBACK")


route_id = conn.execute("SELECT MIN(route_id) FROM route").fetchone()[0]
FL = "INSERT INTO flight (route_id, flight_number, scheduled_dep, scheduled_arr, actual_dep, actual_arr, status) VALUES (?,?,?,?,?,?,?)"

run("geçerli uçuş eklenir", FL, (route_id, "T1", "2026-01-01T10:00", "2026-01-01T12:00", None, None, "scheduled"))
run("varış kalkıştan önce -> reddedilir", FL, (route_id, "T2", "2026-01-01T12:00", "2026-01-01T10:00", None, None, "scheduled"),
    expect_error="planlanan varış")
run("geçersiz tarih -> reddedilir", FL, (route_id, "T3", "dün", "2026-01-01T10:00", None, None, "scheduled"),
    expect_error="ISO 8601")
run("iptal uçuşa gerçek saat -> reddedilir", FL,
    (route_id, "T4", "2026-01-01T10:00", "2026-01-01T12:00", "2026-01-01T10:05", None, "cancelled"),
    expect_error="iptal edilen")
run("landed ama varış saati yok -> reddedilir", FL,
    (route_id, "T5", "2026-01-01T10:00", "2026-01-01T12:00", "2026-01-01T10:05", None, "landed"),
    expect_error="gerçek varış saati gerekli")

# Otomatik durum + denetim kaydı
conn.execute("BEGIN")
conn.execute(FL, (route_id, "T6", "2026-01-01T10:00", "2026-01-01T12:00", None, None, "scheduled"))
fid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
conn.execute("UPDATE flight SET actual_dep='2026-01-01T10:05' WHERE flight_id=?", (fid,))
s1 = conn.execute("SELECT status FROM flight WHERE flight_id=?", (fid,)).fetchone()[0]
conn.execute("UPDATE flight SET actual_arr='2026-01-01T12:10' WHERE flight_id=?", (fid,))
s2 = conn.execute("SELECT status FROM flight WHERE flight_id=?", (fid,)).fetchone()[0]
log = conn.execute("SELECT old_status||'>'||new_status FROM flight_audit WHERE flight_id=? ORDER BY audit_id", (fid,)).fetchall()
conn.execute("ROLLBACK")
ok = (s1, s2) == ("departed", "landed") and [r[0] for r in log] == ["scheduled>departed", "departed>landed"]
print(f"{'OK  ' if ok else 'FAIL'} otomatik durum: {s1} -> {s2}, denetim: {[r[0] for r in log]}")
failed += not ok

# Fırlatma ve silme korumaları
site = conn.execute("SELECT MIN(launch_site_id) FROM launch_site").fetchone()[0]
run("geçersiz fırlatma tarihi -> reddedilir",
    "INSERT INTO launch (launch_site_id, launch_date, outcome) VALUES (?, '2026-13-45', 'unknown')", (site,),
    expect_error="launch_date")
run("fırlatması olan roket silinemez", "DELETE FROM rocket WHERE rocket_id=(SELECT rocket_id FROM launch WHERE rocket_id IS NOT NULL LIMIT 1)",
    expect_error="fırlatmaları var")
run("rotası olan havalimanı silinemez", "DELETE FROM airport WHERE airport_id=(SELECT origin_id FROM route LIMIT 1)",
    expect_error="rotalar var")

print("\nTüm testler geçti." if not failed else f"\n{failed} test başarısız.")
sys.exit(1 if failed else 0)
