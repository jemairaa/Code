-- The tables and columns the queries in queries.py expect.
-- fuel_airfield_points and aircraft_info_fuels (with its columns) are ATHENA's names; the rest are placeholders.
-- If ATHENA's differ, change queries.py (nothing else reads the database) or point a view at these names.

CREATE TABLE airfields (
    icao                     text PRIMARY KEY,
    name                     text NOT NULL,
    fuel_type                text,          -- e.g. JP-8, Jet A
    fighter_rated            boolean,
    fuel_dispensing_method   text,          -- fuel truck, hydrants, manual (over-wing delivery from drums), no capablity, unknown
    fuel_dispersal_rate_pgh  integer,       -- gallons per hour the hydrant system can dispense
    gal_on_hand              integer        -- fuel on hand; blank means the data has no figure
);

-- Fuel equipment at each airfield. The page starts from these rows and the user edits them.
CREATE TABLE fuel_airfield_points (
    icao            text REFERENCES airfields (icao),
    category        text NOT NULL,          -- Hydrant, Fuel servicing vehicles, Fillstands, Hose carts, FORCE
    equipment       text NOT NULL,          -- R-11, Fillstand, Hose Cart (MH-2 Series), ...
    units           integer NOT NULL DEFAULT 0,
    connections     integer,                -- hoses or connections on one unit
    unit_gpm        numeric,                -- what the whole unit pumps
    connection_gpm  numeric,                -- what one connection carries
    capacity_gal    integer,                -- tank trucks only
    PRIMARY KEY (icao, equipment)
);

CREATE TABLE aircraft_info_fuels (
    aircraft_name              text PRIMARY KEY,   -- F-16, C-17, KC-135R, ...
    aircraft_mds_name          text,               -- not used by the page
    aircraft_type              text,               -- Fighter, Airlift, Tanker
    aircraft_fuel_load         integer,            -- one full fill (gal)
    refuel_points              integer,            -- single point refueling receptacles
    receipt_per_point_gpm      numeric,
    multipoint_r11_exception   text                -- not used yet
);

-- Equipment an aircraft can't be fueled with. "FORCE" stands for all FORCE parts.
CREATE TABLE aircraft_equipment_incompatible (
    aircraft   text REFERENCES aircraft_info_fuels (aircraft_name),
    equipment  text NOT NULL,
    reason     text,
    PRIMARY KEY (aircraft, equipment)
);
