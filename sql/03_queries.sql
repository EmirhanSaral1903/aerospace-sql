-- 1) Havayolu bazında ortalama kalkış gecikmesi (dakika)
SELECT o.name AS airline,
       COUNT(*) AS flights,
       ROUND(AVG((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 24 * 60), 1) AS avg_dep_delay_min
FROM flight f
JOIN route r    ON r.route_id = f.route_id
JOIN operator o ON o.operator_id = r.operator_id
WHERE f.actual_dep IS NOT NULL
GROUP BY o.operator_id
ORDER BY avg_dep_delay_min DESC;

-- 2) Roket bazında fırlatma sayısı ve başarı oranı
SELECT ro.name AS rocket,
       COUNT(*) AS launches,
       ROUND(100.0 * SUM(l.outcome = 'success') / COUNT(*), 1) AS success_pct
FROM launch l
JOIN rocket ro ON ro.rocket_id = l.rocket_id
GROUP BY ro.rocket_id
ORDER BY launches DESC;

-- 3) Ülke bazında havalimanı sayısı ve fırlatma üssü sayısı (ortak boyut: country)
SELECT c.name AS country,
       (SELECT COUNT(*) FROM airport a     WHERE a.country_id = c.country_id) AS airports,
       (SELECT COUNT(*) FROM launch_site s WHERE s.country_id = c.country_id) AS launch_sites
FROM country c
ORDER BY airports DESC, launch_sites DESC;

-- 4) Yıllara göre fırlatma sayısı ve önceki yıla göre değişim (window function)
WITH yearly AS (
    SELECT strftime('%Y', launch_date) AS year, COUNT(*) AS launches
    FROM launch
    GROUP BY year
)
SELECT year,
       launches,
       launches - LAG(launches) OVER (ORDER BY year) AS change_vs_prev_year
FROM yearly
ORDER BY year;

-- 5) İstanbul'dan en fazla 2 aktarmayla ulaşılabilen havalimanları (recursive CTE)
WITH RECURSIVE reach(airport_id, hops) AS (
    SELECT airport_id, 0 FROM airport WHERE iata_code = 'IST'
    UNION
    SELECT r.destination_id, reach.hops + 1
    FROM reach
    JOIN route r ON r.origin_id = reach.airport_id
    WHERE reach.hops < 3
)
SELECT a.iata_code, a.city, MIN(reach.hops) AS min_hops
FROM reach
JOIN airport a ON a.airport_id = reach.airport_id
GROUP BY a.airport_id
ORDER BY min_hops, a.iata_code;

-- ======================= Gerçek veri sorguları =======================

-- 6) En çok rotası olan 10 havalimanı (kalkış)
SELECT a.iata_code, a.name, c.name AS country, COUNT(*) AS routes_out
FROM route r
JOIN airport a ON a.airport_id = r.origin_id
LEFT JOIN country c ON c.country_id = a.country_id
GROUP BY a.airport_id
ORDER BY routes_out DESC
LIMIT 10;

-- 7) Türkiye'den kalkan rotaların en yoğun havayolları
SELECT o.name AS airline, COUNT(*) AS routes
FROM route r
JOIN airport a  ON a.airport_id = r.origin_id
JOIN country c  ON c.country_id = a.country_id AND c.iso_code = 'TR'
JOIN operator o ON o.operator_id = r.operator_id
GROUP BY o.operator_id
ORDER BY routes DESC
LIMIT 10;

-- 8) Yıllara göre uydu fırlatma sayısı (son 10 yıl)
SELECT strftime('%Y', l.launch_date) AS year,
       COUNT(DISTINCT l.launch_id) AS launches,
       COUNT(s.satellite_id)       AS satellites
FROM launch l
LEFT JOIN satellite s ON s.launch_id = l.launch_id
GROUP BY year
ORDER BY year DESC
LIMIT 10;

-- 9) Yörünge sınıfına göre uydu dağılımı
SELECT orbit_class, COUNT(*) AS satellites
FROM satellite
GROUP BY orbit_class
ORDER BY satellites DESC;

-- 10) Uydu sayısına göre ilk 10 sahip/operatör
SELECT o.name AS owner_code, COUNT(*) AS satellites
FROM satellite s
JOIN operator o ON o.operator_id = s.operator_id
WHERE o.type = 'company'
GROUP BY o.operator_id
ORDER BY satellites DESC
LIMIT 10;

-- ======================= Uçuş gecikme analizi (2013 + 2023 birlikte) =======================

-- 11) Havayolu bazında uçuş sayısı, iptal oranı ve ortalama kalkış gecikmesi
SELECT o.name AS airline,
       COUNT(*) AS flights,
       ROUND(100.0 * SUM(f.status = 'cancelled') / COUNT(*), 1) AS cancelled_pct,
       ROUND(AVG((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440), 1) AS avg_dep_delay_min
FROM flight f
JOIN route r    ON r.route_id = f.route_id
JOIN operator o ON o.operator_id = r.operator_id
GROUP BY o.operator_id
HAVING flights > 1000
ORDER BY avg_dep_delay_min DESC;

-- 12) Aya göre ortalama kalkış gecikmesi
SELECT strftime('%m', f.scheduled_dep) AS month,
       COUNT(*) AS flights,
       ROUND(AVG((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440), 1) AS avg_dep_delay_min
FROM flight f
WHERE f.actual_dep IS NOT NULL
GROUP BY month
ORDER BY month;

-- 13) Günün saatine göre 15 dakikadan fazla geciken uçuşların oranı
SELECT CAST(strftime('%H', scheduled_dep) AS INTEGER) AS hour,
       COUNT(*) AS flights,
       ROUND(100.0 * SUM((julianday(actual_dep) - julianday(scheduled_dep)) * 1440 > 15) / COUNT(*), 1) AS delayed_pct
FROM flight
WHERE actual_dep IS NOT NULL
GROUP BY hour
ORDER BY hour;

-- 14) New York havalimanlarından en yoğun 10 rota ve rota başına ortalama varış gecikmesi
SELECT oa.iata_code AS origin, da.iata_code AS dest, COUNT(*) AS flights,
       ROUND(AVG((julianday(f.actual_arr) - julianday(f.scheduled_arr)) * 1440), 1) AS avg_arr_delay_min
FROM flight f
JOIN route r    ON r.route_id = f.route_id
JOIN airport oa ON oa.airport_id = r.origin_id
JOIN airport da ON da.airport_id = r.destination_id
WHERE f.actual_arr IS NOT NULL
GROUP BY r.origin_id, r.destination_id
ORDER BY flights DESC
LIMIT 10;

-- ======================= View kullanan sorgular (04_views_indexes.sql) =======================

-- 15) En çok geciken havayolları (15 dk+ gecikme oranına göre)
SELECT * FROM v_airline_delay_stats ORDER BY delayed_15_pct DESC LIMIT 5;

-- 16) Havayolu sayısı en fazla olan ülkeler ve fırlatma üsleri
SELECT * FROM v_country_profile ORDER BY airlines DESC LIMIT 10;

-- 17) En çok uydu taşıyan 5 fırlatma
SELECT launch_date, rocket, launch_site, satellites
FROM v_launch_detail
ORDER BY satellites DESC
LIMIT 5;

-- 18) Son 5 yılın uzay faaliyeti
SELECT * FROM v_yearly_space_activity ORDER BY year DESC LIMIT 5;

-- ======================= Uçak tipi analizi =======================

-- 19) Uçuş sayısına göre en yoğun 10 uçak tipi, ortalama gecikme ve filo yaşı
SELECT manufacturer, model, seats, aircraft, flights, avg_dep_delay_min, avg_age_at_flight
FROM v_aircraft_type_stats
ORDER BY flights DESC
LIMIT 10;

-- 20) Havayolu başına en çok kullanılan uçak tipi (window function)
WITH usage AS (
    SELECT airline, aircraft_model, COUNT(*) AS flights,
           ROW_NUMBER() OVER (PARTITION BY airline ORDER BY COUNT(*) DESC) AS rn
    FROM v_flight_detail
    WHERE aircraft_model IS NOT NULL
    GROUP BY airline, aircraft_model
)
SELECT airline, aircraft_model, flights
FROM usage
WHERE rn = 1
ORDER BY flights DESC;

-- 21) Uçak yaşı ile gecikme ilişkisi: üretim yılı onyıllarına göre ortalama kalkış gecikmesi
SELECT (ac.year_built / 10) * 10 AS decade,
       COUNT(DISTINCT ac.aircraft_id) AS aircraft,
       COUNT(*) AS flights,
       ROUND(AVG((julianday(f.actual_dep) - julianday(f.scheduled_dep)) * 1440), 1) AS avg_dep_delay_min
FROM flight f
JOIN aircraft ac ON ac.aircraft_id = f.aircraft_id
WHERE f.actual_dep IS NOT NULL AND ac.year_built IS NOT NULL
GROUP BY decade
ORDER BY decade;

-- ======================= Hava durumu etkisi (v_flight_weather) =======================

-- 22) Yağış durumuna göre gecikme ve iptal oranı
SELECT CASE WHEN precip_in IS NULL THEN 'veri yok'
            WHEN precip_in = 0     THEN 'yağış yok'
            WHEN precip_in < 0.1   THEN 'hafif (<0.1 in)'
            ELSE 'yoğun (>=0.1 in)' END AS precipitation,
       COUNT(*) AS flights,
       ROUND(AVG(dep_delay_min), 1) AS avg_dep_delay_min,
       ROUND(100.0 * SUM(status = 'cancelled') / COUNT(*), 1) AS cancelled_pct
FROM v_flight_weather
GROUP BY precipitation
ORDER BY avg_dep_delay_min;

-- 23) Görüş mesafesine göre gecikme ve iptal oranı
SELECT CASE WHEN visibility_mi IS NULL THEN 'veri yok'
            WHEN visibility_mi < 1  THEN '< 1 mil'
            WHEN visibility_mi < 5  THEN '1-5 mil'
            WHEN visibility_mi < 10 THEN '5-10 mil'
            ELSE '10 mil (açık)' END AS visibility,
       COUNT(*) AS flights,
       ROUND(AVG(dep_delay_min), 1) AS avg_dep_delay_min,
       ROUND(100.0 * SUM(status = 'cancelled') / COUNT(*), 1) AS cancelled_pct
FROM v_flight_weather
GROUP BY visibility
ORDER BY MIN(COALESCE(visibility_mi, 99));

-- 24) Rüzgâr hızına göre ortalama gecikme (10 mph'lik gruplar)
SELECT CAST(wind_speed_mph / 10 AS INTEGER) * 10 AS wind_from_mph,
       COUNT(*) AS flights,
       ROUND(AVG(dep_delay_min), 1) AS avg_dep_delay_min
FROM v_flight_weather
WHERE wind_speed_mph IS NOT NULL
GROUP BY wind_from_mph
HAVING flights > 500
ORDER BY wind_from_mph;

-- 25) Gece don riski: sıcaklık bandına göre iptal oranı ve gecikme
SELECT CASE WHEN temp_f < 32 THEN 'donma altı (<32°F)'
            WHEN temp_f < 60 THEN 'serin (32-60°F)'
            WHEN temp_f < 80 THEN 'ılık (60-80°F)'
            ELSE 'sıcak (>=80°F)' END AS temperature,
       COUNT(*) AS flights,
       ROUND(AVG(dep_delay_min), 1) AS avg_dep_delay_min,
       ROUND(100.0 * SUM(status = 'cancelled') / COUNT(*), 1) AS cancelled_pct
FROM v_flight_weather
WHERE temp_f IS NOT NULL
GROUP BY temperature
ORDER BY MIN(temp_f);

-- ======================= Yıl karşılaştırması (2013 ve 2023) =======================

-- 26) Yıllık özet: uçuş sayısı, iptal/sapma oranı, ortalama gecikme
SELECT * FROM v_flight_year_summary ORDER BY year;

-- 27) Havayolu başına gecikme, yıla göre yan yana (iki yılda da 1.000'den fazla uçuşu olanlar)
SELECT airline,
       MAX(CASE WHEN year = 2013 THEN avg_dep END) AS delay_2013,
       MAX(CASE WHEN year = 2023 THEN avg_dep END) AS delay_2023,
       ROUND(MAX(CASE WHEN year = 2023 THEN avg_dep END) - MAX(CASE WHEN year = 2013 THEN avg_dep END), 1) AS change_min
FROM (
    SELECT airline, CAST(strftime('%Y', scheduled_dep) AS INTEGER) AS year,
           COUNT(*) AS flights, ROUND(AVG(dep_delay_min), 1) AS avg_dep
    FROM v_flight_detail
    GROUP BY airline, year
    HAVING flights > 1000
)
GROUP BY airline
HAVING COUNT(*) = 2
ORDER BY change_min DESC;

-- 28) Aylara göre ortalama kalkış gecikmesi, iki yıl yan yana
SELECT strftime('%m', scheduled_dep) AS month,
       ROUND(AVG(CASE WHEN scheduled_dep < '2020' THEN (julianday(actual_dep) - julianday(scheduled_dep)) * 1440 END), 1) AS delay_2013,
       ROUND(AVG(CASE WHEN scheduled_dep > '2020' THEN (julianday(actual_dep) - julianday(scheduled_dep)) * 1440 END), 1) AS delay_2023
FROM flight
WHERE actual_dep IS NOT NULL
GROUP BY month
ORDER BY month;

-- ======================= Uzay: üsler, roketler, başarısızlıklar =======================

-- 29) En çok fırlatma yapılan 10 üs, ülke ve başarı oranı
SELECT name, country, launches, failures, success_pct, first_year, last_year
FROM v_launch_site_stats
ORDER BY launches DESC
LIMIT 10;

-- 30) En az 50 fırlatması olan roketlerde başarı oranı (en düşükten)
SELECT name, operator, launches, failures, success_pct, first_year, last_year
FROM v_rocket_stats
WHERE launches >= 50
ORDER BY success_pct
LIMIT 10;

-- 31) En yüksek alçak yörünge (LEO) kapasiteli roketler ve kaç kez uçtukları
SELECT name, operator, leo_payload_kg, gto_payload_kg, launches
FROM v_rocket_stats
WHERE leo_payload_kg IS NOT NULL AND launches > 0
ORDER BY leo_payload_kg DESC
LIMIT 10;

-- 32) Ülke bazında havacılık ve uzay yan yana: havalimanı, havayolu, fırlatma üssü ve toplam fırlatma
SELECT c.name AS country,
       (SELECT COUNT(*) FROM airport a  WHERE a.country_id = c.country_id) AS airports,
       (SELECT COUNT(*) FROM operator o WHERE o.country_id = c.country_id AND o.type = 'airline') AS airlines,
       COUNT(DISTINCT ls.launch_site_id) AS launch_sites,
       COUNT(l.launch_id)                AS launches
FROM country c
JOIN launch_site ls ON ls.country_id = c.country_id
LEFT JOIN launch l  ON l.launch_site_id = ls.launch_site_id
GROUP BY c.country_id
ORDER BY launches DESC
LIMIT 10;

-- 33) Başarısız fırlatmaların on yıllara göre dağılımı
SELECT (CAST(strftime('%Y', launch_date) AS INTEGER) / 10) * 10 AS decade,
       COUNT(*) AS launches,
       SUM(outcome = 'failure') AS failures,
       ROUND(100.0 * SUM(outcome = 'failure') / COUNT(*), 1) AS failure_pct
FROM launch
GROUP BY decade
ORDER BY decade;

-- ======================= Rota mesafesi (büyük daire, km) =======================

-- 34) En uzun 10 rota
SELECT airline, origin_city, destination_city, ROUND(distance_km) AS km
FROM v_route_detail
ORDER BY distance_km DESC
LIMIT 10;

-- 35) Havayolu başına ortalama rota mesafesi ve uzun mesafe payı (en az 100 rotası olanlar)
SELECT airline, COUNT(*) AS routes, ROUND(AVG(distance_km)) AS avg_km,
       ROUND(100.0 * SUM(distance_class = 'uzun') / COUNT(*), 1) AS long_haul_pct
FROM v_route_detail
GROUP BY airline
HAVING routes >= 100
ORDER BY avg_km DESC
LIMIT 10;

-- 36) Mesafe sınıfına göre rota sayısı ve uluslararası oran
SELECT distance_class, COUNT(*) AS routes,
       ROUND(100.0 * SUM(international) / COUNT(*), 1) AS international_pct
FROM v_route_detail
GROUP BY distance_class
ORDER BY MIN(distance_km);

-- 37) İstanbul çıkışlı (şehir bazında: Atatürk, Sabiha Gökçen, yeni havalimanı) en uzun 5 rota
-- Not: OpenFlights rotaları eskidir; Atatürk 'ISL' koduyla, yeni İstanbul Havalimanı (IST) ise rotasız görünür.
SELECT destination, destination_city, destination_country, ROUND(distance_km) AS km
FROM v_route_detail
WHERE origin_city = 'Istanbul'
GROUP BY destination
ORDER BY distance_km DESC
LIMIT 5;

-- 38) Mesafe grubuna göre gecikme: uzun uçuşlarda kalkış gecikmesi havada telafi ediliyor mu?
SELECT CASE WHEN distance_km < 800  THEN '1) < 800 km'
            WHEN distance_km < 1600 THEN '2) 800-1.600 km'
            WHEN distance_km < 3200 THEN '3) 1.600-3.200 km'
            ELSE '4) > 3.200 km' END AS distance_group,
       COUNT(*) AS flights,
       ROUND(AVG(dep_delay_min), 1) AS avg_dep_delay_min,
       ROUND(AVG(arr_delay_min), 1) AS avg_arr_delay_min,
       ROUND(AVG(arr_delay_min) - AVG(dep_delay_min), 1) AS made_up_min,
       ROUND(100.0 * SUM(status = 'cancelled') / COUNT(*), 1) AS cancelled_pct
FROM v_flight_detail
GROUP BY distance_group
ORDER BY distance_group;

-- 39) Fırlatma üsleri: havalimanına en yakın ve en uzak üsler
SELECT launch_site, country, iata_code, airport, ROUND(distance_km, 1) AS km
FROM v_launch_site_airport
ORDER BY distance_km
LIMIT 5;

SELECT launch_site, country, iata_code, airport, ROUND(distance_km) AS km
FROM v_launch_site_airport
ORDER BY distance_km DESC
LIMIT 5;

-- ======================= Gecikme tahmini için özellikler (v_flight_features) =======================

-- 40) Aynı havalimanı-saatteki planlı uçuş sayısına (yoğunluk) göre 15 dk+ gecikme oranı
SELECT CASE WHEN origin_hour_flights < 10 THEN '1) < 10 uçuş/saat'
            WHEN origin_hour_flights < 20 THEN '2) 10-19 uçuş/saat'
            WHEN origin_hour_flights < 30 THEN '3) 20-29 uçuş/saat'
            ELSE '4) 30+ uçuş/saat' END AS congestion,
       COUNT(*) AS flights,
       ROUND(100.0 * AVG(delayed_15), 1) AS delayed_15_pct
FROM v_flight_features
WHERE delayed_15 IS NOT NULL
GROUP BY congestion
ORDER BY congestion;

-- ======================= Uzay-havacılık köprüsü =======================

-- 41) Sivil hava trafiğine en yakın fırlatma üsleri: 200 km içindeki havalimanı ve rota sayısı (en az 20 fırlatma)
SELECT launch_site, country, launches, airports_200km, routes_200km, nearest_airport_km
FROM v_launch_site_airspace
WHERE launches >= 20
ORDER BY routes_200km DESC, launches DESC
LIMIT 12;

-- 42) Üssün çevresindeki en büyük havalimanları: Florida kıyısı için 200 km içindeki havalimanları ve rota sayıları
SELECT a.iata_code, a.name AS airport, n.distance_km,
       (SELECT COUNT(*) FROM route r WHERE r.origin_id = a.airport_id) AS routes
FROM launch_site_airport_near n
JOIN airport a ON a.airport_id = n.airport_id
WHERE n.launch_site_id = (SELECT launch_site_id FROM launch_site WHERE name = 'Canaveral')
ORDER BY routes DESC
LIMIT 8;

-- 43) Fırlatma günü etkisi: ABD doğu kıyısında fırlatma olan ve olmayan günlerde New York çıkışlı uçuşlar
SELECT year, launch_day, COUNT(*) AS days, ROUND(AVG(delayed_15_pct), 2) AS avg_delayed_15_pct,
       ROUND(AVG(cancelled_pct), 2) AS avg_cancelled_pct
FROM (SELECT substr(day, 1, 4) AS year,
             CASE WHEN us_east_launches > 0 THEN 'fırlatma var' ELSE 'fırlatma yok' END AS launch_day,
             delayed_15_pct, cancelled_pct
      FROM v_daily_ops)
GROUP BY year, launch_day
ORDER BY year, launch_day;

-- ======================= Fırlatma başarı oranı analizi =======================
-- Oranlar sonucu bilinen fırlatmalar üzerinden hesaplanır ('unknown' hariç).

-- 44) Roket olgunluğu: bir roketin ilk uçuşları sonrakilerden daha mı riskli?
WITH ordered AS (
    SELECT outcome,
           ROW_NUMBER() OVER (PARTITION BY rocket_id ORDER BY launch_date, launch_id) AS flight_no
    FROM launch
    WHERE rocket_id IS NOT NULL AND outcome <> 'unknown'
)
SELECT CASE WHEN flight_no <= 3 THEN '1) 1-3. uçuş'
            WHEN flight_no <= 10 THEN '2) 4-10. uçuş'
            WHEN flight_no <= 50 THEN '3) 11-50. uçuş'
            ELSE '4) 51. ve sonrası' END AS maturity,
       COUNT(*) AS launches,
       SUM(outcome = 'failure') AS failures,
       ROUND(100.0 * SUM(outcome = 'success') / COUNT(*), 1) AS success_pct
FROM ordered
GROUP BY maturity
ORDER BY maturity;

-- 45) On yıllara göre başarı oranı
SELECT CAST(strftime('%Y', launch_date) AS INTEGER) / 10 * 10 AS decade,
       COUNT(*) AS launches,
       SUM(outcome = 'failure') AS failures,
       ROUND(100.0 * SUM(outcome = 'success') / COUNT(*), 1) AS success_pct
FROM launch
WHERE outcome <> 'unknown'
GROUP BY decade
ORDER BY decade;

-- 46) Olgunluk etkisi dönemden bağımsız mı? On yıl içinde ilk 3 uçuş ile sonraki uçuşların başarı oranı
WITH ordered AS (
    SELECT launch_date, outcome,
           ROW_NUMBER() OVER (PARTITION BY rocket_id ORDER BY launch_date, launch_id) AS flight_no
    FROM launch
    WHERE rocket_id IS NOT NULL AND outcome <> 'unknown'
)
SELECT CAST(strftime('%Y', launch_date) AS INTEGER) / 10 * 10 AS decade,
       SUM(flight_no <= 3) AS early_launches,
       ROUND(100.0 * AVG(CASE WHEN flight_no <= 3 THEN outcome = 'success' END), 1) AS early_success_pct,
       SUM(flight_no > 3) AS later_launches,
       ROUND(100.0 * AVG(CASE WHEN flight_no > 3 THEN outcome = 'success' END), 1) AS later_success_pct
FROM ordered
GROUP BY decade
ORDER BY decade;
