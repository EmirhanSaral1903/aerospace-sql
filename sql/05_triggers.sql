-- Trigger'lar veri yüklendikten sonra kurulur (build_db.py): toplu yükleme sırasında
-- 336 bin uçuş için tetiklenmesinler diye. Mevcut veri bu kurallara zaten uyuyor.

-- Denetim tablosu: uçuş durumu değişiklikleri -----------------------------
-- flight_id'ye bilerek FOREIGN KEY verilmedi: uçuş silinse bile kayıt kalır.

CREATE TABLE IF NOT EXISTS flight_audit (
    audit_id    INTEGER PRIMARY KEY,
    flight_id   INTEGER NOT NULL,
    old_status  TEXT,
    new_status  TEXT,
    changed_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now'))
);

-- 1) Uçuş doğrulama (INSERT ve UPDATE) ------------------------------------

CREATE TRIGGER IF NOT EXISTS trg_flight_validate_insert
BEFORE INSERT ON flight
BEGIN
    SELECT CASE
        WHEN datetime(NEW.scheduled_dep) IS NULL OR datetime(NEW.scheduled_arr) IS NULL
            THEN RAISE(ABORT, 'flight: planlanan saatler geçerli bir ISO 8601 tarih olmalı')
        WHEN NEW.scheduled_arr <= NEW.scheduled_dep
            THEN RAISE(ABORT, 'flight: planlanan varış, planlanan kalkıştan sonra olmalı')
        WHEN NEW.status = 'cancelled' AND (NEW.actual_dep IS NOT NULL OR NEW.actual_arr IS NOT NULL)
            THEN RAISE(ABORT, 'flight: iptal edilen uçuşun gerçek saati olamaz')
        WHEN NEW.status = 'landed' AND NEW.actual_arr IS NULL
            THEN RAISE(ABORT, 'flight: inen uçuşun gerçek varış saati gerekli')
        WHEN NEW.actual_dep IS NOT NULL AND NEW.actual_arr IS NOT NULL AND NEW.actual_arr <= NEW.actual_dep
            THEN RAISE(ABORT, 'flight: gerçek varış, gerçek kalkıştan sonra olmalı')
    END;
END;

CREATE TRIGGER IF NOT EXISTS trg_flight_validate_update
BEFORE UPDATE ON flight
BEGIN
    SELECT CASE
        WHEN datetime(NEW.scheduled_dep) IS NULL OR datetime(NEW.scheduled_arr) IS NULL
            THEN RAISE(ABORT, 'flight: planlanan saatler geçerli bir ISO 8601 tarih olmalı')
        WHEN NEW.scheduled_arr <= NEW.scheduled_dep
            THEN RAISE(ABORT, 'flight: planlanan varış, planlanan kalkıştan sonra olmalı')
        WHEN NEW.status = 'cancelled' AND (NEW.actual_dep IS NOT NULL OR NEW.actual_arr IS NOT NULL)
            THEN RAISE(ABORT, 'flight: iptal edilen uçuşun gerçek saati olamaz')
        WHEN NEW.status = 'landed' AND NEW.actual_arr IS NULL
            THEN RAISE(ABORT, 'flight: inen uçuşun gerçek varış saati gerekli')
        WHEN NEW.actual_dep IS NOT NULL AND NEW.actual_arr IS NOT NULL AND NEW.actual_arr <= NEW.actual_dep
            THEN RAISE(ABORT, 'flight: gerçek varış, gerçek kalkıştan sonra olmalı')
    END;
END;

-- 2) Gerçek saat girilince durumu otomatik güncelle ------------------------
-- Yalnızca 'scheduled' veya 'departed' uçuşlar etkilenir. Varış saati -> landed, kalkış saati -> departed.

CREATE TRIGGER IF NOT EXISTS trg_flight_auto_status
AFTER UPDATE OF actual_dep, actual_arr ON flight
WHEN NEW.status IN ('scheduled', 'departed')
BEGIN
    UPDATE flight
    SET status = CASE WHEN NEW.actual_arr IS NOT NULL THEN 'landed'
                      WHEN NEW.actual_dep IS NOT NULL THEN 'departed'
                      ELSE status END
    WHERE flight_id = NEW.flight_id;
END;

-- 3) Durum değişikliklerini denetim tablosuna yaz --------------------------

CREATE TRIGGER IF NOT EXISTS trg_flight_status_audit
AFTER UPDATE OF status ON flight
WHEN OLD.status <> NEW.status
BEGIN
    INSERT INTO flight_audit (flight_id, old_status, new_status)
    VALUES (NEW.flight_id, OLD.status, NEW.status);
END;

-- 4) Fırlatma tarihi doğrulama ---------------------------------------------

CREATE TRIGGER IF NOT EXISTS trg_launch_validate_insert
BEFORE INSERT ON launch
WHEN date(NEW.launch_date) IS NULL
BEGIN
    SELECT RAISE(ABORT, 'launch: launch_date geçerli bir tarih olmalı (YYYY-MM-DD)');
END;

CREATE TRIGGER IF NOT EXISTS trg_launch_validate_update
BEFORE UPDATE OF launch_date ON launch
WHEN date(NEW.launch_date) IS NULL
BEGIN
    SELECT RAISE(ABORT, 'launch: launch_date geçerli bir tarih olmalı (YYYY-MM-DD)');
END;

-- 5) Bağlı kayıtları olan roket/havalimanı silinemez -----------------------
-- SQLite'ta foreign_keys PRAGMA'sı bağlantı başına açılır; bu trigger'lar o ayar kapalı olsa da korur.

CREATE TRIGGER IF NOT EXISTS trg_rocket_protect_delete
BEFORE DELETE ON rocket
WHEN EXISTS (SELECT 1 FROM launch WHERE rocket_id = OLD.rocket_id)
BEGIN
    SELECT RAISE(ABORT, 'rocket: bu roketin fırlatmaları var, silinemez');
END;

CREATE TRIGGER IF NOT EXISTS trg_airport_protect_delete
BEFORE DELETE ON airport
WHEN EXISTS (SELECT 1 FROM route WHERE origin_id = OLD.airport_id OR destination_id = OLD.airport_id)
BEGIN
    SELECT RAISE(ABORT, 'airport: bu havalimanına bağlı rotalar var, silinemez');
END;
