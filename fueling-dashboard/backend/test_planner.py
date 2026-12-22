# Sample numbers only.
from checks import evaluate
from planner import build_schedule, make_pieces

TRUCKS_PICK = {"order": "trucks_pick", "trucks_take": "biggest", "wait_for_fuel": False, "staffing": "listed"}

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
            "category": "Fuel servicing vehicles",
            "name": "R-9",
            "units": 2,
            "connections": 1,
            "gpm": 600,
            "connection_gpm": 600,
            "capacity": 5000,
            "times": TRUCK_TIMES,
        },
        {
            "category": "Fuel servicing vehicles",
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
            "name": "Fillstand",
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


def test_tanker_surge_fuels_all_36_loads_by_1304():
    result = evaluate("trucks", TANKER_SURGE)
    assert result["yes"]
    assert result["fueled_count"] == 36
    assert result["last_done"] == 13 * 60 + 4
    assert sum(unit["refills"] for unit in result["units"]) == 58


def test_three_people_staff_one_truck():
    short_on_people = {
        **TANKER_SURGE,
        "people": {"Servicing crew member": 1, "Refueling operator": 1, "Fuel servicing equipment operator": 1},
    }
    result = evaluate("trucks", short_on_people)
    assert len([unit for unit in result["units"] if unit["staffed"]]) == 1
    assert not result["yes"]


def test_aircraft_with_fewer_options_gets_the_truck_it_needs():
    inputs = {
        **TANKER_SURGE,
        "aircraft_types": {
            "C-130": {"aircraft_type": "Cargo", "fuel_load": 5000, "points": 1, "gpm_per_point": 600},
            "F-16": {
                **TANKER_SURGE["aircraft_types"]["F-16"],
                "not_compatible": {"R-9": "Not compatible in this test"},
            },
        },
        "aircraft": [
            {"name": "C-130", "quantity": 1, "sorties": 1, "cool_down": 0, "priority": 99},
            {"name": "F-16", "quantity": 1, "sorties": 1, "cool_down": 0, "priority": 99},
        ],
        "equipment": [
            {**TANKER_SURGE["equipment"][0], "units": 1},
            {**TANKER_SURGE["equipment"][1], "units": 1},
            TANKER_SURGE["equipment"][2],
        ],
    }
    schedule = build_schedule("trucks", TRUCKS_PICK, inputs)
    assert schedule["aircraft_visits"]["F-16 #1"][0]["unit"] == "R-11 #1"
    assert schedule["aircraft_visits"]["C-130 #1"][0]["unit"] == "R-9 #1"


def test_no_hydrant_equipment_at_a_fuel_truck_airfield():
    r12 = {**TANKER_SURGE["equipment"][1], "category": "Fuel servicing vehicles", "name": "R-12", "capacity": 0}
    pit = {**TANKER_SURGE["equipment"][2], "category": "Hydrant", "name": "Hydrant pit", "units": 4}
    inputs = {
        **TANKER_SURGE,
        "airfield": {**TANKER_SURGE["airfield"], "dispensing_method": "fuel truck"},
        "equipment": TANKER_SURGE["equipment"] + [r12, pit],
    }
    result = evaluate("all", inputs)
    assert not any(unit["name"] == "R-12" for unit in result["units"])
    assert any(item["name"] == "Fuel dispensing" for item in result["limits"])
    assert result["yes"]


def test_unknown_dispensing_method_plans_nothing():
    inputs = {**TANKER_SURGE, "airfield": {**TANKER_SURGE["airfield"], "dispensing_method": "unknown"}}
    result = evaluate("trucks", inputs)
    assert result["fueled_count"] == 0
    assert not result["yes"]


def test_every_aircraft_gets_its_first_load_before_any_gets_a_second():
    jets = {"name": "F-16", "quantity": 4, "sorties": 2, "cool_down": 20, "priority": 99}
    one_truck = {**TANKER_SURGE, "aircraft": [jets]}
    one_truck["equipment"] = [{**TANKER_SURGE["equipment"][1], "units": 1}, TANKER_SURGE["equipment"][2]]
    visits = build_schedule("trucks", TRUCKS_PICK, one_truck)["units"][0]["visits"]
    assert [visit["tail"] for visit in visits] == ["F-16 #1", "F-16 #2", "F-16 #3", "F-16 #4"] * 2
    assert visits[0]["segs"][0][2] == "Position the equipment"


def test_next_load_waits_for_the_sortie_and_cool_down():
    jet = {"name": "F-16", "quantity": 1, "sorties": 2, "sortie_minutes": 60, "cool_down": 20, "priority": 99}
    one_jet = {**TANKER_SURGE, "aircraft": [jet]}
    first, second = build_schedule("trucks", TRUCKS_PICK, one_jet)["aircraft_visits"]["F-16 #1"]
    assert second["start"] == first["aircraft_done"] + 60 + 20
    assert (second["sortie_minutes"], second["cool_down"]) == (60, 20)


def test_each_aircraft_and_sortie_can_have_its_own_length():
    jets = {"name": "F-16", "quantity": 2, "sorties": 2, "sortie_minutes": 60, "cool_down": 0, "priority": 99}
    jets["sortie_lengths"] = [[30], [90]]
    visits = build_schedule("trucks", TRUCKS_PICK, {**TANKER_SURGE, "aircraft": [jets]})["aircraft_visits"]
    for tail, flown in [("F-16 #1", 30), ("F-16 #2", 90)]:
        first, second = visits[tail]
        assert second["sortie_minutes"] == flown
        assert second["ready"] == first["aircraft_done"] + flown


def test_work_stops_at_midnight():
    # The second fueling starts at 23:46. Positioning, bonding and part of the hookup happen before 24:00.
    jet = {"name": "F-16", "quantity": 1, "sorties": 2, "sortie_minutes": 1400, "cool_down": 0, "priority": 99}
    one_truck = {**TANKER_SURGE, "aircraft": [jet]}
    one_truck["equipment"] = [{**TANKER_SURGE["equipment"][1], "units": 1}, TANKER_SURGE["equipment"][2]]
    schedule = build_schedule("trucks", TRUCKS_PICK, one_truck)
    first, second = schedule["aircraft_visits"]["F-16 #1"]
    assert not first["stopped"]
    assert second["stopped"]
    assert [seg[:2] for seg in second["segs"]] == [["positioning", 4], ["bond", 2], ["hookup", 8]]
    assert schedule["missed_why"]["F-16 #1"] == "The fueling cannot be completed before 24:00"
    assert schedule["hookups"] == 2
    assert schedule["units"][0]["fuel"] == 6000 - 1100


def test_crew_without_a_hydrant_pit_goes_to_other_equipment():
    r12 = {**TANKER_SURGE["equipment"][1], "category": "Fuel servicing vehicles", "name": "R-12", "units": 3}
    pits = {**TANKER_SURGE["equipment"][2], "category": "Hydrant", "name": "Hydrant pit", "units": 2}
    r11 = {**TANKER_SURGE["equipment"][1], "units": 1}
    inputs = {**TANKER_SURGE, "equipment": [r12, pits, r11, TANKER_SURGE["equipment"][2]]}
    inputs["people"] = {"Servicing crew member": 3, "Refueling operator": 3, "Fuel servicing equipment operator": 3}
    schedule = build_schedule("all", TRUCKS_PICK, inputs)
    staffed = [unit["label"] for unit in schedule["units"] if unit["staffed"]]
    assert sorted(staffed) == ["R-11 #1", "R-12 #1", "R-12 #2"]
    assert [unit["not_running"] for unit in schedule["units"] if unit["label"] == "R-12 #3"] == [
        "No hydrant pit available"
    ]


def test_force_pumps_at_its_slowest_part():
    def part(name, gpm):
        return {
            "category": "FORCE",
            "name": name,
            "units": 1,
            "connections": 2,
            "gpm": gpm,
            "connection_gpm": 600,
            "capacity": 0,
            "times": TRUCK_TIMES,
        }

    parts = [
        part("Bladder", 600),
        part("R-18 pumping unit", 500),
        part("R-19 filter separator", 300),
        part("R-20 servicing platform", 600),
    ]
    pieces, missing_inputs, _ = make_pieces("force", parts)
    assert [piece["gpm"] for piece in pieces] == [300]

    parts[0]["gpm"] = 0
    pieces, missing_inputs, _ = make_pieces("force", parts)
    assert pieces == []
    assert missing_inputs == ["Bladder (max GPM per unit)"]


def test_hydrant_equipment_pumps_no_faster_than_its_pit():
    r12 = {**TANKER_SURGE["equipment"][1], "name": "R-12", "units": 1, "gpm": 1000, "connection_gpm": 1000}
    pit = {**TANKER_SURGE["equipment"][2], "category": "Hydrant", "name": "Hydrant pit", "units": 1, "gpm": 600}
    inputs = {**TANKER_SURGE, "equipment": [r12, pit]}
    schedule = build_schedule("hydrant", TRUCKS_PICK, inputs)
    assert [unit["lane_gpm"] for unit in schedule["units"]] == [600]


def test_type_iii_hydrants_count_as_pits():
    r12 = {**TANKER_SURGE["equipment"][1], "name": "R-12", "units": 1, "gpm": 1000, "connection_gpm": 1000}
    pit = {**TANKER_SURGE["equipment"][2], "category": "Hydrant", "name": "Type III hydrant", "units": 1, "gpm": 600}
    inputs = {**TANKER_SURGE, "equipment": [r12, pit]}
    schedule = build_schedule("hydrant", TRUCKS_PICK, inputs)
    assert [(unit["not_running"], unit["lane_gpm"]) for unit in schedule["units"]] == [("", 600)]


def fuel_limit(result):
    return next(limit for limit in result["limits"] if limit["name"] == "Fuel")


def test_fuel_check_counts_only_fuel_in_staffed_trucks():
    # 900,000 on hand, and 30 people make 10 crews for 10 trucks. Only the staffed trucks' fuel can be used.
    short = {**TANKER_SURGE, "fuel_on_hand": 400000}
    text = fuel_limit(evaluate("trucks", short))["text"]
    assert "400,000 gal on hand and 58,000 gal in staffed trucks" in text


def test_fuel_check_leaves_out_truck_fuel_for_hydrant_plans():
    pit = {**TANKER_SURGE["equipment"][2], "category": "Hydrant", "name": "Hydrant pit", "units": 4, "gpm": 600}
    r12 = {
        **TANKER_SURGE["equipment"][1],
        "name": "R-12",
        "units": 4,
        "gpm": 1000,
        "connection_gpm": 600,
        "capacity": 0,
    }
    inputs = {**TANKER_SURGE, "fuel_on_hand": 400000, "equipment": TANKER_SURGE["equipment"] + [pit, r12]}
    text = fuel_limit(evaluate("hydrant", inputs))["text"]
    assert "400,000 gal on hand and 0 gal in staffed trucks" in text


def test_fewer_crews_than_equipment_is_fine_when_every_load_is_fueled():
    small_day = {
        **TANKER_SURGE,
        "aircraft": [{"name": "F-16", "quantity": 2, "sorties": 1, "cool_down": 15, "priority": 99}],
        "people": {"Servicing crew member": 1, "Refueling operator": 1, "Fuel servicing equipment operator": 1},
    }
    personnel = next(limit for limit in evaluate("trucks", small_day)["limits"] if limit["name"] == "Personnel")
    assert personnel["status"] == "ok"
    assert (
        personnel["text"]
        == "1 of 10 pieces of equipment staffed (3 people, 3 each). That was enough to fuel every load."
    )


def test_equipment_drives_out_and_moves_between_aircraft():
    times = {**TRUCK_TIMES, "drive_out": 6, "move": 3}
    r11 = {**TANKER_SURGE["equipment"][1], "units": 1, "times": times}
    fillstand = TANKER_SURGE["equipment"][2]
    inputs = {
        **TANKER_SURGE,
        "aircraft": [{"name": "F-16", "quantity": 2, "sorties": 1, "cool_down": 15, "priority": 99}],
        "equipment": [r11, fillstand],
    }
    visits = build_schedule("trucks", TRUCKS_PICK, inputs)["units"][0]["visits"]
    assert [visit["pre_segs"] for visit in visits] == [
        [["drive", 6, "Drive to the first aircraft"]],
        [["drive", 3, "Move to the next aircraft"]],
    ]
    assert [visit["start"] for visit in visits] == [6, visits[0]["aircraft_done"] + 3]


def test_blank_travel_times_take_no_time():
    r11 = {**TANKER_SURGE["equipment"][1], "units": 1}
    inputs = {
        **TANKER_SURGE,
        "aircraft": [{"name": "F-16", "quantity": 2, "sorties": 1, "cool_down": 15, "priority": 99}],
        "equipment": [r11, TANKER_SURGE["equipment"][2]],
    }
    visits = build_schedule("trucks", TRUCKS_PICK, inputs)["units"][0]["visits"]
    assert [visit["pre_segs"] for visit in visits] == [[], []]
