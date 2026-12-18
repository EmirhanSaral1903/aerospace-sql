-- Veri yüklendikten sonra çalışır (build_db.py): index'ler toplu yüklemeden sonra kurulursa daha hızlıdır.

-- Ek index'ler -----------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_operator_iata    ON operator(iata_code) WHERE iata_code IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_airport_country  ON airport(country_id);
CREATE INDEX IF NOT EXISTS idx_satellite_orbit  ON satellite(orbit_class);
CREATE INDEX IF NOT EXISTS idx_satellite_op     ON satellite(operator_id);
CREATE INDEX IF NOT EXISTS idx_launch_site      ON launch(launch_site_id);
CREATE INDEX IF NOT EXISTS idx_flight_aircraft  ON flight(aircraft_id);
CREATE INDEX IF NOT EXISTS idx_flight_acft_type ON flight(aircraft_type_id);
CREATE INDEX IF NOT EXISTS idx_aircraft_type    ON aircraft(aircraft_type_id);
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
       r.distance_km,
       ac.tailnum,
       at.manufacturer AS aircraft_manufacturer,
       at.model        AS aircraft_model,
       at.seats        AS aircraft_seats,
       ROUND((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440, 1) AS dep_delay_min,
       ROUND((julianday(f.actual_arr) - julianday(f.scheduled_arr)) * 1440, 1) AS arr_delay_min
FROM flight f
JOIN route r    ON r.route_id = f.route_id
JOIN operator o ON o.operator_id = r.operator_id
JOIN airport oa ON oa.airport_id = r.origin_id
JOIN airport da ON da.airport_id = r.destination_id
LEFT JOIN aircraft ac      ON ac.aircraft_id = f.aircraft_id
LEFT JOIN aircraft_type at ON at.aircraft_type_id = f.aircraft_type_id;

-- Uçak tipi bazında özet: filodaki uçak sayısı, uçuş sayısı, ortalama gecikme, ortalama uçak yaşı (uçuş yılına göre)
CREATE VIEW IF NOT EXISTS v_aircraft_type_stats AS
SELECT at.aircraft_type_id,
       at.manufacturer,
       at.model,
       at.seats,
       COUNT(DISTINCT f.aircraft_id)                                   AS aircraft,
       COUNT(f.flight_id)                                              AS flights,
       ROUND(AVG((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440), 1) AS avg_dep_delay_min,
       ROUND(AVG(CAST(strftime('%Y', f.scheduled_dep) AS INTEGER) - ac.year_built), 1) AS avg_age_at_flight
FROM aircraft_type at
JOIN flight f         ON f.aircraft_type_id = at.aircraft_type_id
JOIN aircraft ac      ON ac.aircraft_id = f.aircraft_id
GROUP BY at.aircraft_type_id;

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

-- Uçuş + kalkış havalimanındaki, planlanan kalkış saatine ait hava gözlemi
-- (gözlem yoksa hava sütunları NULL; kalkış saatinin saat başı gözlemiyle eşleşir)
CREATE VIEW IF NOT EXISTS v_flight_weather AS
SELECT f.flight_id,
       f.flight_number,
       o.name       AS airline,
       oa.iata_code AS origin,
       f.scheduled_dep,
       f.status,
       ROUND((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440, 1) AS dep_delay_min,
       w.temp_f,
       w.wind_speed_mph,
       w.wind_gust_mph,
       w.precip_in,
       w.visibility_mi,
       w.pressure_mb
FROM flight f
JOIN route r    ON r.route_id = f.route_id
JOIN operator o ON o.operator_id = r.operator_id
JOIN airport oa ON oa.airport_id = r.origin_id
LEFT JOIN weather_observation w
       ON w.airport_id = r.origin_id
      AND w.observed_at = substr(f.scheduled_dep, 1, 13) || ':00';   -- 'YYYY-MM-DDTHH' + ':00' (strftime'dan ~3 kat hızlı)

-- Yıllık uçuş özeti (flight tablosundaki her yıl için): uçuş, iptal/sapma, gecikme
CREATE VIEW IF NOT EXISTS v_flight_year_summary AS
SELECT CAST(strftime('%Y', scheduled_dep) AS INTEGER) AS year,
       COUNT(*)                                                    AS flights,
       ROUND(100.0 * SUM(status = 'cancelled') / COUNT(*), 1)      AS cancelled_pct,
       ROUND(100.0 * SUM(status = 'diverted')  / COUNT(*), 1)      AS diverted_pct,
       ROUND(AVG((julianday(actual_dep) - julianday(scheduled_dep)) * 1440), 1) AS avg_dep_delay_min,
       ROUND(AVG((julianday(actual_arr) - julianday(scheduled_arr)) * 1440), 1) AS avg_arr_delay_min,
       ROUND(100.0 * SUM((julianday(actual_dep) - julianday(scheduled_dep)) * 1440 > 15)
             / COUNT(actual_dep), 1)                               AS delayed_15_pct
FROM flight
GROUP BY year;

-- Fırlatma üssü özeti: ülke, fırlatma sayısı, başarısızlık ve başarı oranı (sonucu bilinenler üzerinden)
CREATE VIEW IF NOT EXISTS v_launch_site_stats AS
SELECT ls.launch_site_id,
       ls.name,
       ls.gcat_code,
       c.name AS country,
       COUNT(l.launch_id)                                       AS launches,
       SUM(l.outcome = 'failure')                               AS failures,
       ROUND(100.0 * SUM(l.outcome = 'success')
             / NULLIF(SUM(l.outcome IN ('success', 'failure')), 0), 1) AS success_pct,
       MIN(strftime('%Y', l.launch_date))                       AS first_year,
       MAX(strftime('%Y', l.launch_date))                       AS last_year
FROM launch_site ls
LEFT JOIN country c ON c.country_id = ls.country_id
LEFT JOIN launch l  ON l.launch_site_id = ls.launch_site_id
GROUP BY ls.launch_site_id;

-- Roket özeti: kurum, kapasite, fırlatma sayısı ve başarı oranı (sonucu bilinenler üzerinden)
CREATE VIEW IF NOT EXISTS v_rocket_stats AS
SELECT ro.rocket_id,
       ro.name,
       ro.family,
       o.name AS operator,
       ro.leo_payload_kg,
       ro.gto_payload_kg,
       ro.reusable,
       COUNT(l.launch_id)                                       AS launches,
       SUM(l.outcome = 'failure')                               AS failures,
       ROUND(100.0 * SUM(l.outcome = 'success')
             / NULLIF(SUM(l.outcome IN ('success', 'failure')), 0), 1) AS success_pct,
       MIN(strftime('%Y', l.launch_date))                       AS first_year,
       MAX(strftime('%Y', l.launch_date))                       AS last_year
FROM rocket ro
LEFT JOIN operator o ON o.operator_id = ro.operator_id
LEFT JOIN launch l   ON l.rocket_id = ro.rocket_id
GROUP BY ro.rocket_id;

-- Rota detayı: havayolu, kalkış/varış (şehir, ülke), mesafe ve mesafe sınıfı
-- (sınıflar: kısa < 1.500 km, orta 1.500-4.000 km, uzun > 4.000 km)
CREATE VIEW IF NOT EXISTS v_route_detail AS
SELECT r.route_id,
       o.name        AS airline,
       oa.iata_code  AS origin,
       oa.city       AS origin_city,
       oc.name       AS origin_country,
       da.iata_code  AS destination,
       da.city       AS destination_city,
       dc.name       AS destination_country,
       r.distance_km,
       CASE WHEN r.distance_km < 1500 THEN 'kısa'
            WHEN r.distance_km <= 4000 THEN 'orta'
            ELSE 'uzun' END AS distance_class,
       oa.country_id <> da.country_id AS international
FROM route r
JOIN operator o ON o.operator_id = r.operator_id
JOIN airport oa ON oa.airport_id = r.origin_id
JOIN airport da ON da.airport_id = r.destination_id
LEFT JOIN country oc ON oc.country_id = oa.country_id
LEFT JOIN country dc ON dc.country_id = da.country_id;

-- Fırlatma üssü ve en yakın IATA kodlu havalimanı
CREATE VIEW IF NOT EXISTS v_launch_site_airport AS
SELECT ls.launch_site_id,
       ls.name        AS launch_site,
       c.name         AS country,
       a.iata_code,
       a.name         AS airport,
       ls.nearest_airport_km AS distance_km
FROM launch_site ls
LEFT JOIN country c ON c.country_id = ls.country_id
LEFT JOIN airport a ON a.airport_id = ls.nearest_airport_id;

-- Gecikme tahmini için özellik tablosu: yalnızca kalkıştan ÖNCE bilinen bilgiler (plan, rota, uçak, hava gözlemi,
-- aynı havalimanı-saatteki planlı uçuş sayısı). Hedef: delayed_15 (kalkış gecikmesi > 15 dk); iptal edilenlerde NULL.
-- Hava gözlemi, planlanan kalkış saatinin gözlemidir; gerçek bir sistemde bunun yerine tahmin (forecast) kullanılırdı.
CREATE VIEW IF NOT EXISTS v_flight_features AS
SELECT f.flight_id,
       CAST(strftime('%Y', f.scheduled_dep) AS INTEGER) AS year,
       CAST(strftime('%m', f.scheduled_dep) AS INTEGER) AS month,
       CAST(strftime('%w', f.scheduled_dep) AS INTEGER) AS day_of_week,   -- 0 = Pazar
       CAST(strftime('%H', f.scheduled_dep) AS INTEGER) AS hour,
       o.name        AS airline,
       oa.iata_code  AS origin,
       da.iata_code  AS destination,
       r.distance_km,
       at.seats      AS aircraft_seats,
       CAST(strftime('%Y', f.scheduled_dep) AS INTEGER) - ac.year_built AS aircraft_age,
       w.temp_f,
       w.wind_speed_mph,
       w.wind_gust_mph,
       w.precip_in,
       w.visibility_mi,
       w.pressure_mb,
       COUNT(*) OVER (PARTITION BY r.origin_id, substr(f.scheduled_dep, 1, 13)) AS origin_hour_flights,
       ROUND((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440, 1)  AS dep_delay_min,
       CASE WHEN f.actual_dep IS NULL THEN NULL
            WHEN (julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440 > 15 THEN 1
            ELSE 0 END AS delayed_15
FROM flight f
JOIN route r    ON r.route_id = f.route_id
JOIN operator o ON o.operator_id = r.operator_id
JOIN airport oa ON oa.airport_id = r.origin_id
JOIN airport da ON da.airport_id = r.destination_id
LEFT JOIN aircraft ac      ON ac.aircraft_id = f.aircraft_id
LEFT JOIN aircraft_type at ON at.aircraft_type_id = f.aircraft_type_id
LEFT JOIN weather_observation w
       ON w.airport_id = r.origin_id
      AND w.observed_at = substr(f.scheduled_dep, 1, 13) || ':00';

-- ====== Uzay-havacılık köprüsü ======

-- Üssün çevresindeki sivil hava trafiği: 200 km içindeki havalimanı sayısı ve onlardan kalkan rota sayısı
CREATE VIEW IF NOT EXISTS v_launch_site_airspace AS
SELECT ls.launch_site_id,
       ls.name AS launch_site,
       c.name  AS country,
       (SELECT COUNT(*) FROM launch l WHERE l.launch_site_id = ls.launch_site_id) AS launches,
       COUNT(n.airport_id) AS airports_200km,
       COALESCE(SUM((SELECT COUNT(*) FROM route r WHERE r.origin_id = n.airport_id)), 0) AS routes_200km,
       MIN(n.distance_km) AS nearest_airport_km
FROM launch_site ls
LEFT JOIN country c ON c.country_id = ls.country_id
LEFT JOIN launch_site_airport_near n ON n.launch_site_id = ls.launch_site_id
GROUP BY ls.launch_site_id;

-- Günlük özet: o gün New York çıkışlı uçuş performansı ve ABD doğu kıyısı fırlatması (boylam > -90: Florida, Wallops)
CREATE VIEW IF NOT EXISTS v_daily_ops AS
SELECT substr(f.scheduled_dep, 1, 10) AS day,
       COUNT(*) AS flights,
       ROUND(AVG((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440), 2) AS avg_dep_delay_min,
       ROUND(100.0 * AVG(CASE WHEN f.actual_dep IS NULL THEN NULL
            WHEN (julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440 > 15 THEN 1 ELSE 0 END), 2) AS delayed_15_pct,
       ROUND(100.0 * SUM(f.actual_dep IS NULL) / COUNT(*), 2) AS cancelled_pct,
       (SELECT COUNT(*) FROM launch l JOIN launch_site s ON s.launch_site_id = l.launch_site_id
          JOIN country c ON c.country_id = s.country_id
         WHERE l.launch_date = substr(f.scheduled_dep, 1, 10) AND c.name = 'United States' AND s.longitude > -90) AS us_east_launches,
       (SELECT COUNT(*) FROM launch l WHERE l.launch_date = substr(f.scheduled_dep, 1, 10)) AS world_launches
FROM flight f
GROUP BY day;
CREATE INDEX IF NOT EXISTS idx_launch_date ON launch(launch_date);
