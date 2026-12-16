# Table and column names are listed in schema.sql. In ATHENA the airfield columns come from airfield_info_airfield;
# point the airfield queries there once its table name and key column are confirmed.
import os

import psycopg
from psycopg.rows import dict_row


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def airfield_list():
    with connect() as conn:
        return conn.execute("SELECT icao, name FROM airfields ORDER BY name").fetchall()


def airfield(icao):
    with connect() as conn:
        return conn.execute(
            """
            SELECT icao, name, fuel_type, fighter_rated,
                   fuel_dispensing_method AS dispensing_method,
                   fuel_dispersal_rate_pgh AS dispersal_gph,
                   gal_on_hand AS fuel_on_hand
            FROM airfields
            WHERE icao = %s
            """,
            (icao,),
        ).fetchone()


def airfield_equipment(icao):
    # Times aren't stored; the page starts each item with sample times.
    with connect() as conn:
        return conn.execute(
            """
            SELECT category, equipment AS name, units, connections,
                   unit_gpm::float AS gpm,
                   connection_gpm::float AS connection_gpm,
                   capacity_gal AS capacity
            FROM fuel_airfield_points
            WHERE icao = %s
            ORDER BY category, equipment
            """,
            (icao,),
        ).fetchall()


def aircraft_types():
    # aircraft_info_fuels has no fuel type yet, so the fuel type check skips these aircraft.
    with connect() as conn:
        rows = conn.execute("""
            SELECT aircraft_name, aircraft_type,
                   aircraft_fuel_load AS fuel_load,
                   COALESCE(refuel_points, 1) AS points,
                   receipt_per_point_gpm::float AS gpm_per_point
            FROM aircraft_info_fuels
            ORDER BY aircraft_name
            """).fetchall()
        blocked = conn.execute("SELECT aircraft, equipment, reason FROM aircraft_equipment_incompatible").fetchall()

    types = {}
    for row in rows:
        name = row.pop("aircraft_name")
        types[name] = {**row, "fuel_type": None, "not_compatible": {}}
    for row in blocked:
        if row["aircraft"] in types:
            types[row["aircraft"]]["not_compatible"][row["equipment"]] = row["reason"] or ""
    return types
