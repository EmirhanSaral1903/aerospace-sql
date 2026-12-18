"""Gerçek veriyi data/raw altındaki dosyalardan veritabanına yükler.

Kaynaklar:
  - OpenFlights (airports, airlines, routes, planes, countries): https://github.com/jpatokal/openflights
  - Celestrak SATCAT (uydu kataloğu):                            https://celestrak.org/pub/satcat.csv
"""
import csv
import math
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
FLIGHT_DATASETS = ("", "_2023")   # dosya soneki: "" = nycflights13 (2013), "_2023" = nycflights23

# Celestrak OWNER kodu -> ISO-2 (yaygın olanlar; kalanı ülkesiz kalır)
OWNER_COUNTRY = {
    "US": "US", "PRC": "CN", "CIS": "RU", "JPN": "JP", "UK": "GB", "FR": "FR",
    "IND": "IN", "GER": "DE", "ITSO": None, "CA": "CA", "ESA": None, "IT": "IT",
    "TURK": "TR", "ISRA": "IL", "ROK": "KR", "SPN": "ES", "AUS": "AU", "BRAZ": "BR",
    "UAE": "AE", "IRAN": "IR", "NOR": "NO", "SWED": "SE", "NETH": "NL", "ARGN": "AR",
}


def _none(v):
    return None if v in ("\\N", "", None) else v


def _read_dat(name):
    with open(RAW / name, encoding="utf-8", newline="") as f:
        yield from csv.reader(f)


def load_countries(conn):
    iso_by_name = {}
    for name, iso, _ in _read_dat("countries.dat"):
        iso = _none(iso)
        if iso and len(iso) == 2:
            conn.execute("INSERT OR IGNORE INTO country (iso_code, name) VALUES (?, ?)", (iso, name))
            iso_by_name[name] = iso
    ids = dict(conn.execute("SELECT iso_code, country_id FROM country"))
    return {n: ids[i] for n, i in iso_by_name.items() if i in ids}, ids


def load_aviation(conn, country_by_name):
    for r in _read_dat("airports.dat"):
        aid, name, city, country, iata, icao, lat, lon, alt = r[:9]
        conn.execute(
            "INSERT OR IGNORE INTO airport VALUES (?,?,?,?,?,?,?,?,?)",
            (int(aid), _none(iata), _none(icao), name, _none(city),
             country_by_name.get(country), float(lat), float(lon),
             round(float(alt) * 0.3048, 1)),
        )

    op_by_airline = {}
    for r in _read_dat("airlines.dat"):
        aid, name = int(r[0]), r[1]
        if aid < 0 or name in ("Unknown", "Private flight"):
            continue
        iata = _none(r[3])
        iata = iata if iata and len(iata) == 2 and r[7] == "Y" else None   # yalnızca aktif havayolları
        conn.execute("INSERT OR IGNORE INTO operator (name, type, iata_code, country_id) "
                     "VALUES (?, 'airline', ?, ?)", (name, iata, country_by_name.get(r[6])))
        if iata:   # aynı adlı eski kayıt önce eklendiyse IATA kodunu tamamla
            conn.execute("UPDATE operator SET iata_code=? WHERE name=? AND type='airline' "
                         "AND iata_code IS NULL", (iata, name))
        op_by_airline[aid] = conn.execute(
            "SELECT operator_id FROM operator WHERE name=? AND type='airline'", (name,)
        ).fetchone()[0]

    airports = {row[0] for row in conn.execute("SELECT airport_id FROM airport")}
    for r in _read_dat("routes.dat"):
        al, src, dst = _none(r[1]), _none(r[3]), _none(r[5])
        if not (al and src and dst):
            continue
        al, src, dst = int(al), int(src), int(dst)
        if al in op_by_airline and src in airports and dst in airports and src != dst:
            conn.execute(
                "INSERT OR IGNORE INTO route (operator_id, origin_id, destination_id) VALUES (?,?,?)",
                (op_by_airline[al], src, dst),
            )

    for name, iata, _icao in _read_dat("planes.dat"):
        manufacturer, _, model = name.partition(" ")
        conn.execute(
            "INSERT OR IGNORE INTO aircraft_type (manufacturer, model) VALUES (?, ?)",
            (manufacturer, model or name),
        )


def orbit_class(row):
    try:
        apogee, perigee, inc = float(row["APOGEE"]), float(row["PERIGEE"]), float(row["INCLINATION"])
    except ValueError:
        return None
    if row["ORBIT_CENTER"] != "EA":
        return "other"
    if 35000 <= perigee <= 36500 and 35000 <= apogee <= 36500:
        return "GEO"
    if apogee < 2000:
        return "SSO" if 96 <= inc <= 100 else "LEO"
    if apogee - perigee > 10000:
        return "HEO"
    return "MEO"


def load_space(conn, country_ids):
    sites, launches, owners = {}, {}, {}
    with open(RAW / "satcat.csv", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["OBJECT_TYPE"] == "PAY"]

    for r in rows:
        code = r["LAUNCH_SITE"]
        if code and code not in sites:
            cur = conn.execute("INSERT INTO launch_site (name) VALUES (?)", (code,))
            sites[code] = cur.lastrowid
        owner = r["OWNER"]
        if owner and owner not in owners:
            iso = OWNER_COUNTRY.get(owner)
            conn.execute(
                "INSERT OR IGNORE INTO operator (name, type, country_id) VALUES (?, 'company', ?)",
                (owner, country_ids.get(iso)),
            )
            owners[owner] = conn.execute(
                "SELECT operator_id FROM operator WHERE name=? AND type='company'", (owner,)
            ).fetchone()[0]

    for r in rows:
        desig = r["OBJECT_ID"][:8]          # 1957-001A -> 1957-001
        if desig not in launches and r["LAUNCH_SITE"] and r["LAUNCH_DATE"]:
            cur = conn.execute(
                "INSERT INTO launch (launch_site_id, launch_date, designator, outcome) "
                "VALUES (?,?,?, 'unknown')",
                (sites[r["LAUNCH_SITE"]], r["LAUNCH_DATE"], desig),
            )
            launches[desig] = cur.lastrowid

    for r in rows:
        conn.execute(
            "INSERT OR IGNORE INTO satellite (norad_id, name, operator_id, launch_id, orbit_class) "
            "VALUES (?,?,?,?,?)",
            (int(r["NORAD_CAT_ID"]), r["OBJECT_NAME"], owners.get(r["OWNER"]),
             launches.get(r["OBJECT_ID"][:8]), orbit_class(r)),
        )


REUSABLE = {"Falcon 9", "Falcon Heavy", "Starship"}

# McDowell GCAT devlet kodu -> ISO-2 (SU, işleten devlet olarak Rusya'ya bağlanır; Baykonur Kazakistan'dadır)
GCAT_STATE = {"US": "US", "SU": "RU", "RU": "RU", "CN": "CN", "GUF": "GF", "J": "JP", "IN": "IN", "NZ": "NZ",
              "KI": "KI", "IR": "IR", "IL": "IL", "KE": "KE", "KP": "KP", "KR": "KR", "AU": "AU", "DZ": "DZ",
              "BR": "BR", "N": "NO", "UK": "GB", "I": "IT", "F": "FR", "D": "DE", "CA": "CA", "E": "ES"}
ORG_TYPE = {"C": "space_agency", "D": "military"}      # GCAT kurum sınıfı: C sivil devlet, D savunma; kalanı şirket
MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def _read_gcat(name, first_col="Launch_Tag"):
    header = None
    with open(RAW / name, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#" + first_col):
                header = line[1:].rstrip("\n").split("\t")
            elif header and not line.startswith("#"):
                yield dict(zip(header, (x.strip() for x in line.rstrip("\n").split("\t"))))


def _gcat_date(value):
    """'1957 Oct  4 1928:34' -> '1957-10-04'"""
    m = re.match(r"(\d{4})\s+([A-Za-z]{3})\w*\s+(\d+)", value)
    return f"{int(m[1]):04d}-{MONTHS[m[2]]:02d}-{int(m[3]):02d}"


def _float(v):
    try:
        return float(v)
    except ValueError:
        return None


def load_rockets(conn):
    """McDowell GCAT (launch, sites, orgs, lv): roket, kurum, üs ve sonuç bilgisini işler.

    1) SATCAT fırlatmaları uluslararası kodla (1975-080) GCAT'a eşlenir; kodu eşleşmeyenler
       (1957-62 Yunan harfli kodlar) aynı gün eşit sayıda fırlatma varsa tarih ve sırayla eşlenir.
    2) Celestrak üs kodları kaba (ör. AFETR hem Canaveral hem Kennedy); üs, GCAT'ın ayrıntılı üssüyle değiştirilir.
    3) SATCAT'ta hiç yükü bulunmayan GCAT yörünge fırlatmaları (özellikle başarısızlar) yeni fırlatma olarak eklenir.
    """
    sites = {r["Site"]: r for r in _read_gcat("sites.tsv", "Site")}
    orgs = {r["Code"]: r for r in _read_gcat("orgs.tsv", "Code")}
    lv_info = {}
    for r in _read_gcat("lv.tsv", "LV_Name"):       # aynı adlı varyantlarda en yüksek LEO kapasitesi
        cap = _float(r["LEO_Capacity"]) or 0
        if r["LV_Name"] not in lv_info or cap > (_float(lv_info[r["LV_Name"]]["LEO_Capacity"]) or 0):
            lv_info[r["LV_Name"]] = r
    country = dict(conn.execute("SELECT iso_code, country_id FROM country"))
    iso = lambda state: country.get(GCAT_STATE.get(state))

    site_ids, agencies, rockets = {}, {}, {}

    def gcat_site(code):
        if code not in site_ids:
            info = sites.get(code.rstrip("?"), {})
            name = info.get("ShortName") or info.get("Name") or code
            if conn.execute("SELECT 1 FROM launch_site WHERE name = ?", (name,)).fetchone():
                name = f"{name} ({code})"
            cur = conn.execute(
                "INSERT INTO launch_site (name, gcat_code, location, country_id, latitude, longitude) VALUES (?,?,?,?,?,?)",
                (name, code, info.get("Name"), iso(info.get("StateCode")),
                 _float(info.get("Latitude", "")), _float(info.get("Longitude", ""))))
            site_ids[code] = cur.lastrowid
        return site_ids[code]

    def agency(code):
        if code not in agencies:
            org = orgs.get(code, {})
            name = org.get("Name") or code
            conn.execute("INSERT OR IGNORE INTO operator (name, type, country_id) VALUES (?,?,?)",
                         (name, ORG_TYPE.get(org.get("Class"), "company"), iso(org.get("StateCode"))))
            agencies[code] = conn.execute(
                "SELECT operator_id FROM operator WHERE name = ? AND type IN ('company','space_agency','military') "
                "ORDER BY operator_id LIMIT 1", (name,)).fetchone()[0]
        return agencies[code]

    def rocket(name, agency_code):
        if name not in rockets:
            info = lv_info.get(name, {})
            leo, gto = (_float(info.get("LEO_Capacity", "")) or None), (_float(info.get("GTO_Capacity", "")) or None)
            conn.execute(
                "INSERT OR IGNORE INTO rocket (name, operator_id, leo_payload_kg, gto_payload_kg, family, reusable) "
                "VALUES (?,?,?,?,?,?)",
                (name, agency(agency_code), int(leo) if leo else None, int(gto) if gto else None,
                 info.get("LV_Family") if info.get("LV_Family") not in (None, "-", "Unknown") else None,
                 int(name in REUSABLE)))
            rockets[name] = conn.execute("SELECT rocket_id FROM rocket WHERE name = ?", (name,)).fetchone()[0]
        return rockets[name]

    def apply(launch_id, r):
        code = r["LaunchCode"]
        outcome = {"S": "success", "F": "failure"}.get(code[1:2], "unknown")
        conn.execute("UPDATE launch SET rocket_id=?, launch_site_id=?, outcome=?, mission_name=? WHERE launch_id=?",
                     (rocket(r["LV_Type"], r["Agency"]), gcat_site(r["Launch_Site"]), outcome,
                      None if r["Mission"] in ("-", "") else r["Mission"], launch_id))

    # O* = yörünge, D* = derin uzay (Ay, gezegenler, Molniya tipi yüksek yörüngeler); ikinci harf sonuç (S/F)
    orbital = [r for r in _read_gcat("launch.tsv") if r["LaunchCode"][:1] in ("O", "D")]
    by_tag = dict(conn.execute("SELECT designator, launch_id FROM launch"))
    designator_of = {lid: tag for tag, lid in by_tag.items()}
    old_site = dict(conn.execute("SELECT l.launch_id, ls.name FROM launch l JOIN launch_site ls USING (launch_site_id)"))

    votes, unmatched = {}, []
    for r in orbital:                                   # 1) kodla eşleştir
        lid = by_tag.get(r["Launch_Tag"])
        if lid is None:
            unmatched.append(r)
            continue
        votes.setdefault(old_site[lid], {}).setdefault(r["Launch_Site"], 0)
        votes[old_site[lid]][r["Launch_Site"]] += 1
        apply(lid, r)
    matched_tag = len(orbital) - len(unmatched)

    free = {}                                           # 1b) kodu eşleşmeyen SATCAT fırlatmaları, güne göre
    for lid, d in conn.execute("SELECT launch_id, launch_date FROM launch WHERE rocket_id IS NULL"):
        free.setdefault(d, []).append(lid)
    gcat_by_date = {}
    for r in unmatched:
        gcat_by_date.setdefault(_gcat_date(r["Launch_Date"]), []).append(r)
    matched_date, new_launches, still = 0, 0, []
    for d, rows in gcat_by_date.items():
        ids = sorted(free.get(d, []), key=lambda i: designator_of[i])        # SATCAT kodları yıl içinde kronolojik
        rows = sorted(rows, key=lambda r: _float(r.get("Launch_JD", "")) or 0)  # GCAT saat sırası
        if rows and len(rows) == len(ids):          # aynı gün eşit sayıda fırlatma: sırayla eşle
            for lid, r in zip(ids, rows):
                apply(lid, r)
                votes.setdefault(old_site[lid], {}).setdefault(r["Launch_Site"], 0)
                votes[old_site[lid]][r["Launch_Site"]] += 1
                matched_date += 1
        else:
            still += rows
    for r in still:                                     # 3) SATCAT'ta olmayan fırlatmalar
        cur = conn.execute(
            "INSERT INTO launch (launch_site_id, launch_date, designator, outcome) VALUES (?,?,?, 'unknown')",
            (gcat_site(r["Launch_Site"]), _gcat_date(r["Launch_Date"]), r["Launch_Tag"]))
        apply(cur.lastrowid, r)
        new_launches += 1

    # 2b) hâlâ Celestrak üssünde kalan fırlatmalar: o kodun en sık eşlendiği GCAT üssüne taşı
    leftover = 0
    for lid, name in list(conn.execute(
            "SELECT l.launch_id, ls.name FROM launch l JOIN launch_site ls USING (launch_site_id) "
            "WHERE ls.gcat_code IS NULL")):
        if name in votes:
            best = max(votes[name], key=votes[name].get)
            conn.execute("UPDATE launch SET launch_site_id=? WHERE launch_id=?", (gcat_site(best), lid))
            leftover += 1
    conn.execute("DELETE FROM launch_site WHERE gcat_code IS NULL "
                 "AND launch_site_id NOT IN (SELECT launch_site_id FROM launch)")
    print(f"  GCAT: kodla {matched_tag}, tarihle {matched_date} eşleşti, {new_launches} yeni fırlatma eklendi "
          f"(SATCAT'ta yok), {leftover} fırlatmanın üssü oy çokluğuyla taşındı; {len(site_ids)} üs, {len(rockets)} roket")


def _ts(date, hhmm, delay_min=0):
    """Tarih + hhmm (örn. 517 -> 05:17) + gecikme dakikası -> ISO 8601 (yerel saat)."""
    hhmm = int(hhmm) % 2400
    base = datetime(date.year, date.month, date.day, hhmm // 100, hhmm % 100)
    return (base + timedelta(minutes=delay_min)).strftime("%Y-%m-%dT%H:%M")


def load_aircraft(conn, suffix=""):
    """nycflights planes{suffix}.csv: uçak tiplerini (koltuk sayısıyla) ve kuyruk numaralı uçakları yükler.

    Aynı kuyruk numarası birden çok yılda geçerse ilk kayıt kalır.
    Döndürür: veritabanındaki tüm uçaklar için {tailnum: (aircraft_id, aircraft_type_id)}
    """
    with open(RAW / f"planes{suffix}.csv", encoding="utf-8", newline="") as f:
        planes = list(csv.DictReader(f))
    for p in planes:   # aynı üretici iki yazımla geçiyor
        p["manufacturer"] = {"AIRBUS INDUSTRIE": "AIRBUS"}.get(p["manufacturer"], p["manufacturer"])

    seats_by_type = {}
    for p in planes:
        if p["seats"] not in ("NA", ""):
            seats_by_type.setdefault((p["manufacturer"], p["model"]), []).append(int(p["seats"]))

    types = {}
    for p in planes:
        key = (p["manufacturer"], p["model"])
        if key in types:
            continue
        seats = seats_by_type.get(key)
        seats = max(set(seats), key=seats.count) if seats else None      # en sık görülen koltuk sayısı
        conn.execute("INSERT OR IGNORE INTO aircraft_type (manufacturer, model, seats) VALUES (?,?,?)",
                     (*key, seats))
        conn.execute("UPDATE aircraft_type SET seats = COALESCE(seats, ?) WHERE manufacturer=? AND model=?",
                     (seats, *key))
        types[key] = conn.execute("SELECT aircraft_type_id FROM aircraft_type WHERE manufacturer=? AND model=?",
                                  key).fetchone()[0]

    for p in planes:
        year = None if p["year"] in ("NA", "") else int(p["year"])
        year = year if year and 1900 <= year <= 2100 else None
        cur = conn.execute(
            "INSERT OR IGNORE INTO aircraft (tailnum, aircraft_type_id, year_built, engines, engine_type) "
            "VALUES (?,?,?,?,?)",
            (p["tailnum"], types[(p["manufacturer"], p["model"])], year,
             int(p["engines"]) if p["engines"] not in ("NA", "") else None,
             None if p["engine"] in ("NA", "") else p["engine"]),
        )
    result = {t: (a, ty) for t, a, ty in conn.execute("SELECT tailnum, aircraft_id, aircraft_type_id FROM aircraft")}
    print(f"  uçak tipi (bu dosya): {len(types)}, toplam uçak (kuyruk no): {len(result)}")
    return result


def load_flights(conn, suffix=""):
    """nycflights13 (2013, New York çıkışlı): flight tablosunu ve eksik rotaları doldurur.

    Saatler yerel saattir. Varış planı, kalkıştan önce görünürse ertesi güne alınır.
    """
    airport = dict(conn.execute("SELECT iata_code, airport_id FROM airport WHERE iata_code IS NOT NULL"))
    airline = {}
    for iata, op_id in conn.execute(
        "SELECT iata_code, operator_id FROM operator WHERE iata_code IS NOT NULL ORDER BY operator_id DESC"
    ):
        airline[iata] = op_id                   # DESC sıra: aynı kodda en küçük id kazanır
    # Havayolu adları veri setinin kendi tablosundan gelir (airlines{suffix}.csv): OpenFlights'ta bir IATA kodu
    # bazen başka bir (eski) havayoluna aittir (ör. YX = "Midwest Airlines", 2023'te Republic Airline).
    if (RAW / f"airlines{suffix}.csv").exists():
        us = conn.execute("SELECT country_id FROM country WHERE iso_code = 'US'").fetchone()
        with open(RAW / f"airlines{suffix}.csv", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                name = re.sub(r"\s+(Inc\.?|Co\.?|Corporation|Corp\.?)$", "", row["name"])
                conn.execute("INSERT OR IGNORE INTO operator (name, type, iata_code, country_id) "
                             "VALUES (?, 'airline', ?, ?)", (name, row["carrier"], us[0] if us else None))
                airline[row["carrier"]] = conn.execute(
                    "SELECT operator_id FROM operator WHERE name=? AND type='airline'", (name,)).fetchone()[0]
    routes = {(o, a, b): r for r, o, a, b in conn.execute(
        "SELECT route_id, operator_id, origin_id, destination_id FROM route")}

    aircraft = load_aircraft(conn, suffix) if (RAW / f"planes{suffix}.csv").exists() else {}
    loaded = skipped = matched_aircraft = 0
    with open(RAW / f"flights{suffix}.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            op, org, dst = airline.get(r["carrier"]), airport.get(r["origin"]), airport.get(r["dest"])
            if not (op and org and dst):
                skipped += 1
                continue
            key = (op, org, dst)
            if key not in routes:
                routes[key] = conn.execute(
                    "INSERT INTO route (operator_id, origin_id, destination_id) VALUES (?,?,?)", key
                ).lastrowid

            day = datetime(int(r["year"]), int(r["month"]), int(r["day"]))
            sched_dep = _ts(day, r["sched_dep_time"])
            sched_arr_dt = datetime.strptime(_ts(day, r["sched_arr_time"]), "%Y-%m-%dT%H:%M")
            if sched_arr_dt.strftime("%Y-%m-%dT%H:%M") <= sched_dep:
                sched_arr_dt += timedelta(days=1)
            sched_arr = sched_arr_dt.strftime("%Y-%m-%dT%H:%M")

            if r["dep_time"] in ("NA", "") or r["dep_delay"] in ("NA", ""):
                status, act_dep, act_arr = "cancelled", None, None
            else:
                act_dep = _ts(day, r["sched_dep_time"], int(r["dep_delay"]))
                if r["arr_time"] in ("NA", "") or r["arr_delay"] in ("NA", ""):
                    status, act_arr = "diverted", None
                else:
                    status = "landed"
                    act_arr = (sched_arr_dt + timedelta(minutes=int(r["arr_delay"]))).strftime("%Y-%m-%dT%H:%M")

            plane = aircraft.get(r["tailnum"], (None, None))
            matched_aircraft += plane[0] is not None
            conn.execute(
                "INSERT INTO flight (route_id, aircraft_id, aircraft_type_id, flight_number, scheduled_dep, "
                "scheduled_arr, actual_dep, actual_arr, status) VALUES (?,?,?,?,?,?,?,?,?)",
                (routes[key], plane[0], plane[1], f"{r['carrier']}{r['flight']}", sched_dep, sched_arr,
                 act_dep, act_arr, status),
            )
            loaded += 1
    print(f"  uçuş yüklendi: {loaded}, havalimanı/havayolu eşleşmediği için atlanan: {skipped}, "
          f"uçakla eşleşen: {matched_aircraft}")


def load_weather(conn, suffix=""):
    """nycflights13 weather.csv: JFK/LGA/EWR saatlik gözlemleri (yerel saat, ABD birimleri).

    Kaynakta bir rüzgâr hızı değeri 1048 mph gibi imkânsızdır; 200 mph üstü ölçümler NULL yapılır.
    Aynı saat için tekrarlanan satırlarda ilki tutulur.
    """
    airport = dict(conn.execute("SELECT iata_code, airport_id FROM airport WHERE iata_code IN ('JFK','LGA','EWR')"))

    def num(v, cast=float):
        return None if v in ("NA", "") else cast(v)

    def wind(v):
        x = num(v)
        return None if x is not None and x > 200 else x

    loaded = 0
    with open(RAW / f"weather{suffix}.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["origin"] not in airport:
                continue
            observed = f"{int(r['year']):04d}-{int(r['month']):02d}-{int(r['day']):02d}T{int(r['hour']):02d}:00"
            cur = conn.execute(
                "INSERT OR IGNORE INTO weather_observation (airport_id, observed_at, temp_f, dewpoint_f, "
                "humidity_pct, wind_dir_deg, wind_speed_mph, wind_gust_mph, precip_in, pressure_mb, visibility_mi) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (airport[r["origin"]], observed, num(r["temp"]), num(r["dewp"]), num(r["humid"]),
                 num(r["wind_dir"], lambda x: int(float(x))), wind(r["wind_speed"]), wind(r["wind_gust"]),
                 num(r["precip"]), num(r["pressure"]), num(r["visib"])),
            )
            loaded += cur.rowcount
    print(f"  hava gözlemi: {loaded}")


EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1, lon1, lat2, lon2):
    """İki nokta arasındaki büyük daire mesafesi (km)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


NEAR_AIRPORT_KM = 200   # fırlatma üssü çevresi (hava sahası köprüsü için)


def compute_distances(conn):
    """route.distance_km ve launch_site.nearest_airport_* alanlarını hesaplar (veri yüklendikten sonra)."""
    rows = conn.execute(
        "SELECT r.route_id, o.latitude, o.longitude, d.latitude, d.longitude FROM route r "
        "JOIN airport o ON o.airport_id = r.origin_id JOIN airport d ON d.airport_id = r.destination_id").fetchall()
    # En uzun ticari rota yaklaşık 15.300 km'dir; üstü, OpenFlights'ta yanlış havalimanı kaydından gelir
    # (ör. airport_id 5613 "Los Alamitos", şehri "Solwesi": Zambiya rotalarını 16.000 km yapıyor). Bu rotalar NULL kalır.
    MAX_PLAUSIBLE_KM = 15500
    dist = [(round(haversine_km(a, b, c, d), 1), rid) for rid, a, b, c, d in rows]
    bad = sum(1 for km, _ in dist if km > MAX_PLAUSIBLE_KM)
    conn.executemany("UPDATE route SET distance_km = ? WHERE route_id = ?",
                     [(km if km <= MAX_PLAUSIBLE_KM else None, rid) for km, rid in dist])

    airports = conn.execute("SELECT airport_id, latitude, longitude FROM airport "
                            "WHERE iata_code IS NOT NULL AND latitude IS NOT NULL").fetchall()
    updated = 0
    for sid, lat, lon in conn.execute(
            "SELECT launch_site_id, latitude, longitude FROM launch_site WHERE latitude IS NOT NULL").fetchall():
        if not airports:
            break
        km, aid = min((haversine_km(lat, lon, alat, alon), a) for a, alat, alon in airports)
        conn.execute("UPDATE launch_site SET nearest_airport_id = ?, nearest_airport_km = ? WHERE launch_site_id = ?",
                     (aid, round(km, 1), sid))
        updated += 1
        near = [(sid, a, round(d, 1)) for a, alat, alon in airports
                if (d := haversine_km(lat, lon, alat, alon)) <= NEAR_AIRPORT_KM]
        conn.executemany("INSERT OR REPLACE INTO launch_site_airport_near VALUES (?, ?, ?)", near)
    print(f"  mesafe: {len(rows)} rota ({bad} tanesi imkânsız uzunlukta, NULL bırakıldı), "
          f"{updated} fırlatma üssü için en yakın havalimanı")


def load_all(conn):
    country_by_name, country_ids = load_countries(conn)
    load_aviation(conn, country_by_name)
    load_space(conn, country_ids)
    if (RAW / "launch.tsv").exists():
        load_rockets(conn)
    for suffix in FLIGHT_DATASETS:   # 2013 ve 2023 New York çıkışlı uçuş setleri
        if (RAW / f"flights{suffix}.csv").exists():
            print(f"  uçuş seti: flights{suffix}.csv")
            load_flights(conn, suffix)
        if (RAW / f"weather{suffix}.csv").exists():
            load_weather(conn, suffix)
