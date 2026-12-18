PRAGMA foreign_keys = ON;

-- Ortak boyut tabloları -------------------------------------------------

CREATE TABLE country (
    country_id   INTEGER PRIMARY KEY,
    iso_code     TEXT NOT NULL UNIQUE CHECK (length(iso_code) = 2),
    name         TEXT NOT NULL
);

-- Havayolu, uzay ajansı veya şirket
CREATE TABLE operator (
    operator_id  INTEGER PRIMARY KEY,
    name         TEXT NOT NULL,
    iata_code    TEXT,   -- yalnızca havayolları için
    type         TEXT NOT NULL CHECK (type IN ('airline', 'space_agency', 'company', 'military')),
    country_id   INTEGER REFERENCES country(country_id),
    UNIQUE (name, type)
);

-- Havacılık -------------------------------------------------------------

CREATE TABLE airport (
    airport_id   INTEGER PRIMARY KEY,
    iata_code    TEXT UNIQUE,
    icao_code    TEXT UNIQUE,
    name         TEXT NOT NULL,
    city         TEXT,
    country_id   INTEGER REFERENCES country(country_id),
    latitude     REAL CHECK (latitude  BETWEEN -90  AND 90),
    longitude    REAL CHECK (longitude BETWEEN -180 AND 180),
    elevation_m  REAL
);

CREATE TABLE aircraft_type (
    aircraft_type_id INTEGER PRIMARY KEY,
    manufacturer     TEXT NOT NULL,
    model            TEXT NOT NULL,
    seats            INTEGER CHECK (seats > 0),
    range_km         INTEGER CHECK (range_km > 0),
    UNIQUE (manufacturer, model)
);

-- Tek tek uçaklar (kuyruk numarasıyla); tipe aircraft_type_id ile bağlanır
CREATE TABLE aircraft (
    aircraft_id      INTEGER PRIMARY KEY,
    tailnum          TEXT NOT NULL UNIQUE,
    aircraft_type_id INTEGER NOT NULL REFERENCES aircraft_type(aircraft_type_id),
    year_built       INTEGER CHECK (year_built BETWEEN 1900 AND 2100),
    engines          INTEGER CHECK (engines >= 0),
    engine_type      TEXT
);

CREATE TABLE route (
    route_id        INTEGER PRIMARY KEY,
    operator_id     INTEGER NOT NULL REFERENCES operator(operator_id),
    origin_id       INTEGER NOT NULL REFERENCES airport(airport_id),
    destination_id  INTEGER NOT NULL REFERENCES airport(airport_id),
    distance_km     REAL CHECK (distance_km >= 0),   -- büyük daire (haversine) mesafesi; build_db.py hesaplar
    CHECK (origin_id <> destination_id),
    UNIQUE (operator_id, origin_id, destination_id)
);

CREATE TABLE flight (
    flight_id        INTEGER PRIMARY KEY,
    route_id         INTEGER NOT NULL REFERENCES route(route_id),
    aircraft_id      INTEGER REFERENCES aircraft(aircraft_id),
    aircraft_type_id INTEGER REFERENCES aircraft_type(aircraft_type_id),   -- aircraft_id'den türetilir (sorgu kolaylığı)
    flight_number    TEXT NOT NULL,
    scheduled_dep    TEXT NOT NULL,   -- ISO 8601
    scheduled_arr    TEXT NOT NULL,
    actual_dep       TEXT,
    actual_arr       TEXT,
    status           TEXT NOT NULL DEFAULT 'scheduled'
                     CHECK (status IN ('scheduled', 'departed', 'landed', 'cancelled', 'diverted'))
);

-- Saatlik hava gözlemi (ABD birimleri: °F, mph, inç, mil, mb). observed_at yerel saatin saat başıdır.
CREATE TABLE weather_observation (
    weather_id      INTEGER PRIMARY KEY,
    airport_id      INTEGER NOT NULL REFERENCES airport(airport_id),
    observed_at     TEXT NOT NULL,   -- 'YYYY-MM-DDTHH:00', yerel saat
    temp_f          REAL,
    dewpoint_f      REAL,
    humidity_pct    REAL CHECK (humidity_pct BETWEEN 0 AND 100),
    wind_dir_deg    INTEGER CHECK (wind_dir_deg BETWEEN 0 AND 360),
    wind_speed_mph  REAL CHECK (wind_speed_mph >= 0),
    wind_gust_mph   REAL CHECK (wind_gust_mph >= 0),
    precip_in       REAL CHECK (precip_in >= 0),
    pressure_mb     REAL,
    visibility_mi   REAL CHECK (visibility_mi >= 0),
    UNIQUE (airport_id, observed_at)
);

-- Uzay ------------------------------------------------------------------

CREATE TABLE launch_site (
    launch_site_id INTEGER PRIMARY KEY,
    name           TEXT NOT NULL UNIQUE,
    gcat_code      TEXT UNIQUE,   -- McDowell GCAT üs kodu (CC, KSC, NIIP-5...)
    location       TEXT,          -- tam ad / yer
    country_id     INTEGER REFERENCES country(country_id),   -- üssü işleten devlet
    latitude       REAL CHECK (latitude  BETWEEN -90  AND 90),
    longitude      REAL CHECK (longitude BETWEEN -180 AND 180),
    nearest_airport_id INTEGER REFERENCES airport(airport_id),   -- en yakın IATA kodlu havalimanı (build_db.py hesaplar)
    nearest_airport_km REAL
);

-- Üssün 200 km çevresindeki IATA kodlu havalimanları (build_db.py hesaplar): fırlatma ve sivil hava trafiği köprüsü
CREATE TABLE launch_site_airport_near (
    launch_site_id INTEGER NOT NULL REFERENCES launch_site(launch_site_id),
    airport_id     INTEGER NOT NULL REFERENCES airport(airport_id),
    distance_km    REAL NOT NULL,
    PRIMARY KEY (launch_site_id, airport_id)
);

CREATE TABLE rocket (
    rocket_id        INTEGER PRIMARY KEY,
    name             TEXT NOT NULL UNIQUE,
    operator_id      INTEGER REFERENCES operator(operator_id),
    family           TEXT,
    leo_payload_kg   INTEGER CHECK (leo_payload_kg > 0),
    gto_payload_kg   INTEGER CHECK (gto_payload_kg > 0),
    reusable         INTEGER NOT NULL DEFAULT 0 CHECK (reusable IN (0, 1))
);

CREATE TABLE launch (
    launch_id      INTEGER PRIMARY KEY,
    rocket_id      INTEGER REFERENCES rocket(rocket_id),   -- SATCAT roketi içermez, NULL olabilir
    launch_site_id INTEGER NOT NULL REFERENCES launch_site(launch_site_id),
    launch_date    TEXT NOT NULL,   -- ISO 8601
    designator     TEXT UNIQUE,     -- uluslararası fırlatma kodu, örn. 1957-001
    mission_name   TEXT,
    outcome        TEXT NOT NULL CHECK (outcome IN ('success', 'failure', 'partial', 'unknown'))
);

CREATE TABLE satellite (
    satellite_id  INTEGER PRIMARY KEY,
    norad_id      INTEGER UNIQUE,
    name          TEXT NOT NULL,
    operator_id   INTEGER REFERENCES operator(operator_id),
    launch_id     INTEGER REFERENCES launch(launch_id),
    orbit_class   TEXT CHECK (orbit_class IN ('LEO', 'MEO', 'GEO', 'HEO', 'SSO', 'other')),
    purpose       TEXT
);

-- İndeksler -------------------------------------------------------------

CREATE INDEX idx_flight_route   ON flight(route_id);
CREATE INDEX idx_flight_dep     ON flight(scheduled_dep);
CREATE INDEX idx_route_origin   ON route(origin_id);
CREATE INDEX idx_route_dest     ON route(destination_id);
CREATE INDEX idx_launch_date    ON launch(launch_date);
CREATE INDEX idx_launch_rocket  ON launch(rocket_id);
CREATE INDEX idx_sat_launch     ON satellite(launch_id);
