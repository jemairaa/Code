# Sample numbers only.
from checks import evaluate

TRUCK_TIMES = {
    "position": 4,
    "bond": 2,
    "hookup": 10,
    "unhooking": 4,
    "stow": 2,
    "drive_to": 8,
    "drive_back": 8,
    "fillstand_hookup": 5,
    "fillstand_unhooking": 5,
}

TANKER_SURGE = {
    "airfield": {"fuel_type": "JP-8", "fighter_rated": True, "dispersal_gph": 90000},
    "fuel_on_hand": 900000,
    "aircraft_types": {
        "KC-135R": {
            "aircraft_type": "Tanker",
            "fuel_type": "JP-8",
            "fuel_load": 31200,
            "points": 2,
            "gpm_per_point": 1000,
        },
        "F-16": {"aircraft_type": "Fighter", "fuel_type": "JP-8", "fuel_load": 1100, "points": 1, "gpm_per_point": 275},
    },
    "aircraft": [
        {"name": "KC-135R", "quantity": 6, "sorties": 2, "cool_down": 25, "priority": 99},
        {"name": "F-16", "quantity": 8, "sorties": 3, "cool_down": 15, "priority": 99},
    ],
    "equipment": [
        {
            "category": "Truck / refueler",
            "name": "R-9",
            "units": 2,
            "connections": 1,
            "gpm": 600,
            "connection_gpm": 600,
            "capacity": 5000,
            "times": TRUCK_TIMES,
        },
        {
            "category": "Truck / refueler",
            "name": "R-11",
            "units": 8,
            "connections": 2,
            "gpm": 600,
            "connection_gpm": 600,
            "capacity": 6000,
            "times": TRUCK_TIMES,
        },
        {
            "category": "Fillstands",
            "name": "C-300",
            "units": 3,
            "connections": 1,
            "gpm": 600,
            "connection_gpm": 600,
            "capacity": 0,
            "times": {},
        },
    ],
    "people": {"Servicing crew member": 10, "Refueling operator": 10, "Fuel servicing equipment operator": 10},
    "per_equipment": 3,
    "fueling_order": "auto",
}


def test_tanker_surge_fuels_all_36_loads_by_1347():
    result = evaluate("trucks", TANKER_SURGE)
    assert result["yes"]
    assert result["fueled_count"] == 36
    assert result["last_done"] == 13 * 60 + 47
    assert sum(unit["refills"] for unit in result["units"]) == 58


def test_three_people_staff_one_truck():
    short_on_people = {
        **TANKER_SURGE,
        "people": {"Servicing crew member": 1, "Refueling operator": 1, "Fuel servicing equipment operator": 1},
    }
    result = evaluate("trucks", short_on_people)
    assert len([unit for unit in result["units"] if unit["staffed"]]) == 1
    assert not result["yes"]
