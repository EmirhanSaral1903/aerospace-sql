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
