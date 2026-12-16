INSERT INTO country (country_id, iso_code, name) VALUES
    (1, 'TR', 'Türkiye'),
    (2, 'US', 'Amerika Birleşik Devletleri'),
    (3, 'DE', 'Almanya'),
    (4, 'FR', 'Fransa'),
    (5, 'GB', 'Birleşik Krallık');

INSERT INTO operator (operator_id, name, type, country_id) VALUES
    (1, 'Turkish Airlines', 'airline', 1),
    (2, 'Pegasus Airlines', 'airline', 1),
    (3, 'Lufthansa', 'airline', 3),
    (4, 'NASA', 'space_agency', 2),
    (5, 'SpaceX', 'company', 2),
    (6, 'ESA', 'space_agency', 4);

INSERT INTO airport (airport_id, iata_code, icao_code, name, city, country_id, latitude, longitude, elevation_m) VALUES
    (1, 'IST', 'LTFM', 'Istanbul Airport', 'Istanbul', 1, 41.2753, 28.7519, 99),
    (2, 'SAW', 'LTFJ', 'Sabiha Gökçen Airport', 'Istanbul', 1, 40.8986, 29.3092, 95),
    (3, 'ESB', 'LTAC', 'Esenboğa Airport', 'Ankara', 1, 40.1281, 32.9951, 953),
    (4, 'FRA', 'EDDF', 'Frankfurt Airport', 'Frankfurt', 3, 50.0379, 8.5622, 111),
    (5, 'JFK', 'KJFK', 'John F. Kennedy International', 'New York', 2, 40.6398, -73.7789, 4),
    (6, 'LHR', 'EGLL', 'London Heathrow', 'London', 5, 51.4706, -0.4619, 25);

INSERT INTO aircraft_type (aircraft_type_id, manufacturer, model, seats, range_km) VALUES
    (1, 'Airbus', 'A321neo', 220, 7400),
    (2, 'Boeing', '737-800', 189, 5400),
    (3, 'Boeing', '787-9', 290, 14100);

INSERT INTO route (route_id, operator_id, origin_id, destination_id) VALUES
    (1, 1, 1, 4),
    (2, 1, 1, 5),
    (3, 1, 1, 6),
    (4, 2, 2, 3),
    (5, 3, 4, 1);

INSERT INTO flight (flight_id, route_id, aircraft_type_id, flight_number, scheduled_dep, scheduled_arr, actual_dep, actual_arr, status) VALUES
    (1, 1, 1, 'TK1587', '2026-03-01T08:00', '2026-03-01T10:15', '2026-03-01T08:10', '2026-03-01T10:20', 'landed'),
    (2, 2, 3, 'TK11',   '2026-03-01T09:30', '2026-03-01T13:30', '2026-03-01T10:05', '2026-03-01T14:10', 'landed'),
    (3, 3, 2, 'TK1979', '2026-03-02T07:00', '2026-03-02T09:30', '2026-03-02T07:00', '2026-03-02T09:25', 'landed'),
    (4, 4, 2, 'PC2100', '2026-03-02T12:00', '2026-03-02T13:05', '2026-03-02T12:40', '2026-03-02T13:50', 'landed'),
    (5, 5, 1, 'LH1301', '2026-03-03T06:00', '2026-03-03T09:50', NULL, NULL, 'cancelled');

INSERT INTO launch_site (launch_site_id, name, country_id, latitude, longitude) VALUES
    (1, 'Kennedy Space Center LC-39A', 2, 28.6082, -80.6041),
    (2, 'Cape Canaveral SLC-40', 2, 28.5619, -80.5774),
    (3, 'Guiana Space Centre', 4, 5.2322, -52.7693);

INSERT INTO rocket (rocket_id, name, operator_id, leo_payload_kg, reusable) VALUES
    (1, 'Falcon 9', 5, 22800, 1),
    (2, 'Falcon Heavy', 5, 63800, 1),
    (3, 'Ariane 5', 6, 21000, 0);

INSERT INTO launch (launch_id, rocket_id, launch_site_id, launch_date, mission_name, outcome) VALUES
    (1, 1, 2, '2024-05-10', 'Starlink Group 8-1', 'success'),
    (2, 1, 1, '2024-08-02', 'Crew Rotation', 'success'),
    (3, 2, 1, '2024-10-14', 'Europa Clipper', 'success'),
    (4, 3, 3, '2023-07-05', 'Heinrich Hertz', 'success'),
    (5, 1, 2, '2024-07-11', 'Starlink Group 9-3', 'failure');

INSERT INTO satellite (satellite_id, norad_id, name, operator_id, launch_id, orbit_class, purpose) VALUES
    (1, 90001, 'Starlink-A', 5, 1, 'LEO', 'communications'),
    (2, 90002, 'Starlink-B', 5, 1, 'LEO', 'communications'),
    (3, 90003, 'Europa Clipper', 4, 3, 'other', 'planetary science'),
    (4, 90004, 'Heinrich Hertz', 6, 4, 'GEO', 'communications');
