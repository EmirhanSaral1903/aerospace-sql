-- Veri yüklendikten sonra çalışır (build_db.py): index'ler toplu yüklemeden sonra kurulursa daha hızlıdır.

-- Ek index'ler -----------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_operator_iata    ON operator(iata_code) WHERE iata_code IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_airport_country  ON airport(country_id);
CREATE INDEX IF NOT EXISTS idx_satellite_orbit  ON satellite(orbit_class);
CREATE INDEX IF NOT EXISTS idx_satellite_op     ON satellite(operator_id);
CREATE INDEX IF NOT EXISTS idx_launch_site      ON launch(launch_site_id);
-- Uçuşların çoğu 'landed'; ANALYZE sonrası planlayıcı nadir değerlerde (cancelled, diverted) bu index'i seçer
CREATE INDEX IF NOT EXISTS idx_flight_status    ON flight(status);

-- View'lar ---------------------------------------------------------------

-- Uçuş + havayolu + havalimanları + gecikme dakikaları
CREATE VIEW IF NOT EXISTS v_flight_detail AS
SELECT f.flight_id,
       f.flight_number,
       o.name        AS airline,
       oa.iata_code  AS origin,
       da.iata_code  AS destination,
       f.scheduled_dep,
       f.status,
       ROUND((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440, 1) AS dep_delay_min,
       ROUND((julianday(f.actual_arr) - julianday(f.scheduled_arr)) * 1440, 1) AS arr_delay_min
FROM flight f
JOIN route r    ON r.route_id = f.route_id
JOIN operator o ON o.operator_id = r.operator_id
JOIN airport oa ON oa.airport_id = r.origin_id
JOIN airport da ON da.airport_id = r.destination_id;

-- Havayolu bazında özet: uçuş sayısı, iptal oranı, ortalama gecikme, 15 dk+ gecikme oranı
CREATE VIEW IF NOT EXISTS v_airline_delay_stats AS
SELECT airline,
       COUNT(*)                                                    AS flights,
       ROUND(100.0 * SUM(status = 'cancelled') / COUNT(*), 1)      AS cancelled_pct,
       ROUND(AVG(dep_delay_min), 1)                                AS avg_dep_delay_min,
       ROUND(100.0 * SUM(dep_delay_min > 15) / COUNT(dep_delay_min), 1) AS delayed_15_pct
FROM v_flight_detail
GROUP BY airline;

-- Havalimanı bağlantı özeti: giden/gelen rota ve farklı varış noktası sayısı
CREATE VIEW IF NOT EXISTS v_airport_connectivity AS
SELECT a.airport_id,
       a.iata_code,
       a.name,
       c.name AS country,
       (SELECT COUNT(*)                        FROM route r WHERE r.origin_id      = a.airport_id) AS routes_out,
       (SELECT COUNT(*)                        FROM route r WHERE r.destination_id = a.airport_id) AS routes_in,
       (SELECT COUNT(DISTINCT r.destination_id) FROM route r WHERE r.origin_id     = a.airport_id) AS destinations
FROM airport a
LEFT JOIN country c ON c.country_id = a.country_id;

-- Fırlatma detayı: roket, üs, sonuç ve fırlatılan uydu sayısı
CREATE VIEW IF NOT EXISTS v_launch_detail AS
SELECT l.launch_id,
       l.launch_date,
       CAST(strftime('%Y', l.launch_date) AS INTEGER) AS year,
       ro.name  AS rocket,
       ls.name  AS launch_site,
       l.outcome,
       l.mission_name,
       (SELECT COUNT(*) FROM satellite s WHERE s.launch_id = l.launch_id) AS satellites
FROM launch l
LEFT JOIN rocket ro      ON ro.rocket_id = l.rocket_id
JOIN launch_site ls      ON ls.launch_site_id = l.launch_site_id;

-- Yıllık uzay faaliyeti
CREATE VIEW IF NOT EXISTS v_yearly_space_activity AS
SELECT year,
       COUNT(*)                         AS launches,
       SUM(satellites)                  AS satellites,
       SUM(outcome = 'failure')         AS known_failures
FROM v_launch_detail
GROUP BY year;

-- Ülke profili: havacılık ve uzay varlıkları yan yana
CREATE VIEW IF NOT EXISTS v_country_profile AS
SELECT c.iso_code,
       c.name,
       (SELECT COUNT(*) FROM airport a     WHERE a.country_id = c.country_id) AS airports,
       (SELECT COUNT(*) FROM operator o    WHERE o.country_id = c.country_id AND o.type = 'airline') AS airlines,
       (SELECT COUNT(*) FROM launch_site s WHERE s.country_id = c.country_id) AS launch_sites
FROM country c;
