"""Gerçek veriyi data/raw altındaki dosyalardan veritabanına yükler.

Kaynaklar:
  - OpenFlights (airports, airlines, routes, planes, countries): https://github.com/jpatokal/openflights
  - Celestrak SATCAT (uydu kataloğu):                            https://celestrak.org/pub/satcat.csv
"""
import csv
import sqlite3
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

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
        conn.execute("INSERT OR IGNORE INTO operator (name, type) VALUES (?, 'airline')", (name,))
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


def _read_gcat(name):
    header = None
    with open(RAW / name, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#Launch_Tag"):
                header = line[1:].rstrip("\n").split("\t")
            elif header and not line.startswith("#"):
                yield dict(zip(header, (x.strip() for x in line.rstrip("\n").split("\t"))))


def load_rockets(conn):
    """McDowell GCAT launch.tsv: roket, kurum ve sonuç bilgisini mevcut fırlatmalara işler."""
    rockets, agencies = {}, {}
    matched = 0
    for r in _read_gcat("launch.tsv"):
        code = r["LaunchCode"]
        if not code.startswith("O"):                 # yalnızca yörüngeye yönelik fırlatmalar
            continue
        row = conn.execute("SELECT launch_id FROM launch WHERE designator = ?",
                           (r["Launch_Tag"],)).fetchone()
        if not row:
            continue

        agency = r["Agency"]
        if agency not in agencies:
            conn.execute("INSERT OR IGNORE INTO operator (name, type) VALUES (?, 'company')", (agency,))
            agencies[agency] = conn.execute(
                "SELECT operator_id FROM operator WHERE name=? AND type='company'", (agency,)
            ).fetchone()[0]

        lv = r["LV_Type"]
        if lv not in rockets:
            conn.execute("INSERT OR IGNORE INTO rocket (name, operator_id, reusable) VALUES (?,?,?)",
                         (lv, agencies[agency], int(lv in REUSABLE)))
            rockets[lv] = conn.execute("SELECT rocket_id FROM rocket WHERE name=?", (lv,)).fetchone()[0]

        outcome = "success" if code.startswith("OS") else "failure" if code.startswith("OF") else "unknown"
        mission = None if r["Mission"] in ("-", "") else r["Mission"]
        conn.execute(
            "UPDATE launch SET rocket_id=?, outcome=?, mission_name=? WHERE launch_id=?",
            (rockets[lv], outcome, mission, row[0]),
        )
        matched += 1
    print(f"  roketle eşleşen fırlatma: {matched}")


def load_all(conn):
    country_by_name, country_ids = load_countries(conn)
    load_aviation(conn, country_by_name)
    load_space(conn, country_ids)
    if (RAW / "launch.tsv").exists():
        load_rockets(conn)
