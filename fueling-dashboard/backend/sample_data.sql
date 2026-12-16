-- Made-up sample data for trying the page out.

INSERT INTO airfields (icao, name, fuel_type, fighter_rated, fuel_dispersal_rate_pgh, gal_on_hand) VALUES
    ('XNOR', 'Sample Air Base North',   'JP-8',  true,  60000, 400000),
    ('XEAS', 'Sample Air Base East',    'JP-8',  true,  90000, 900000),
    ('XWES', 'Sample Air Base West',    'JP-8',  false, 40000, 600000),
    ('XCEN', 'Sample Air Base Central', 'JP-8',  true,  50000, 500000),
    ('XSOU', 'Sample Field South',      'Jet A', false,  9000,  20000);

INSERT INTO fuel_airfield_points (icao, category, equipment, units, connections, unit_gpm, connection_gpm, capacity_gal) VALUES
    ('XNOR', 'Hydrant',          'Hydrant pit',         8, 1,  600, 600, NULL),
    ('XNOR', 'Truck / refueler', 'R-9',                 0, 1,  600, 600, 5000),
    ('XNOR', 'Truck / refueler', 'R-11',                6, 2,  600, 600, 6000),
    ('XNOR', 'Truck / refueler', 'R-12',                3, 2, 1000, 600, NULL),
    ('XNOR', 'Fillstands',       'C-300',               2, 1,  600, 600, NULL),
    ('XNOR', 'Hose carts',       'MH-2 with Y-adapter', 0, 2,  600, 600, NULL),
    ('XEAS', 'Truck / refueler', 'R-9',                 2, 1,  600, 600, 5000),
    ('XEAS', 'Truck / refueler', 'R-11',                8, 2,  600, 600, 6000),
    ('XEAS', 'Fillstands',       'C-300',               3, 1,  600, 600, NULL);

INSERT INTO aircraft_info_fuels (aircraft_name, aircraft_type, aircraft_fuel_load, refuel_points, receipt_per_point_gpm) VALUES
    ('F-16',    'Fighter',  1100, 1,  275),
    ('F-35',    'Fighter',  1800, 1,  450),
    ('C-130',   'Airlift',  6000, 1,  500),
    ('C-17',    'Airlift', 35500, 1, 1000),
    ('KC-135R', 'Tanker',  31200, 2, 1000),
    ('C-5',     'Airlift', 51000, 2,  600);

INSERT INTO aircraft_equipment_incompatible (aircraft, equipment, reason) VALUES
    ('F-16', 'R-12',                'Sample pairing'),
    ('F-16', 'MH-2 with Y-adapter', 'Sample pairing'),
    ('C-17', 'MH-2 with Y-adapter', 'Sample pairing'),
    ('C-5',  'MH-2 with Y-adapter', 'Sample pairing');
