-- Synthetic sample data for trying the page out.

INSERT INTO airfields (icao, name, fuel_type, fighter_rated, fuel_dispensing_method, fuel_dispersal_rate_pgh, gal_on_hand) VALUES
    ('XNOR', 'Sample Air Base North',   'JP-8',  true,  'hydrants',   60000, 400000),
    ('XEAS', 'Sample Air Base East',    'JP-8',  true,  'hydrants',   90000, 900000),
    ('XWES', 'Sample Air Base West',    'JP-8',  false, 'hydrants',   40000, 600000),
    ('XCEN', 'Sample Air Base Central', 'JP-8',  true,  'hydrants',   50000, 500000),
    ('XSOU', 'Sample Field South',      'Jet A', false, 'fuel truck',  9000,  20000);

INSERT INTO fuel_airfield_points (icao, category, equipment, units, connections, unit_gpm, connection_gpm, capacity_gal) VALUES
    ('XNOR', 'Hydrant',                 'Hydrant pit',             8, 1,  600, 600, NULL),
    ('XNOR', 'Fuel servicing vehicles', 'R-9',                     0, 1,  600, 600, 5000),
    ('XNOR', 'Fuel servicing vehicles', 'R-11',                    6, 2,  600, 600, 6000),
    ('XNOR', 'Fuel servicing vehicles', 'R-12',                    3, 2, 1000, 600, NULL),
    ('XNOR', 'Fillstands',              'Fillstand',               2, 1,  600, 600, NULL),
    ('XNOR', 'Hose carts',              'Hose Cart (MH-2 Series)', 0, 2,  600, 600, NULL),
    ('XEAS', 'Fuel servicing vehicles', 'R-9',                     2, 1,  600, 600, 5000),
    ('XEAS', 'Fuel servicing vehicles', 'R-11',                    8, 2,  600, 600, 6000),
    ('XEAS', 'Fillstands',              'Fillstand',               3, 1,  600, 600, NULL);

INSERT INTO aircraft_info_fuels (aircraft_name, aircraft_type, aircraft_fuel_load, refuel_points, receipt_per_point_gpm) VALUES
    ('F-16',    'Fighter',  1100, 1,  275),
    ('F-35',    'Fighter',  1800, 1,  450),
    ('C-130',   'Airlift',  6000, 1,  500),
    ('C-17',    'Airlift', 35500, 1, 1000),
    ('KC-135R', 'Tanker',  31200, 2, 1000),
    ('C-5',     'Airlift', 51000, 2,  600);

-- No compatibility rules yet: aircraft_equipment_incompatible stays empty until real data is loaded.
