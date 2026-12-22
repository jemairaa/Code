from planner import (
    DAY,
    HAS_HYDRANTS,
    HYDRANT_FED,
    HYDRANT_PITS,
    NO_EQUIPMENT_FITS,
    PLAN_NOTHING,
    best_schedule,
    dispensing_method,
    refill_minutes,
    round_half_up,
)

METHODS = ["hydrant", "trucks", "force", "all"]

PLAN_NAMES = {
    "trucks_pick": "the first equipment to come free picks its next aircraft",
    "round": "every aircraft once, then again, quickest first",
    "quickest": "quickest fuelings first",
    "biggest": "biggest loads first",
    "grouped": "one aircraft type at a time",
    "grouped_reverse": "one aircraft type at a time, last type first",
    "priority": "your priority numbers",
    "most_aircraft": "equipment the most aircraft can use",
    "fastest": "fastest equipment",
    "listed": "equipment in the order listed",
}


def format_clock(total_minutes):
    return f"{total_minutes // 60}:{total_minutes % 60:02d}"


def plural(count, one, many):
    return one if count == 1 else many


def joined(names):
    return ", ".join(names)


class Checks:
    def __init__(self):
        self.items = []

    def problem(self, name, text, blocks=False):
        self.items.append({"status": "bad", "name": name, "text": text, "blocks": blocks})

    def ok(self, name, text):
        self.items.append({"status": "ok", "name": name, "text": text, "blocks": False})

    def info(self, name, text):
        self.items.append({"status": "info", "name": name, "text": text, "blocks": False})

    def sorted(self):
        order = {"bad": 0, "ok": 1, "info": 2}
        return sorted(self.items, key=lambda item: order[item["status"]])


def evaluate(method, inputs):
    schedule = best_schedule(method, inputs)
    checks = Checks()
    check_fuel(checks, schedule, inputs)
    check_dispensing(checks, inputs, method)
    check_equipment(checks, schedule, inputs, method)
    check_people_and_time(checks, schedule, inputs)
    add_information(checks, schedule, inputs)

    limits = checks.sorted()
    fueled = fueled_visits(schedule)
    total_loads = len(schedule["loads"])
    units = schedule["units"]
    return {
        "method": method,
        "yes": total_loads > 0 and not any(limit["blocks"] for limit in limits),
        "total_loads": total_loads,
        "fueled_count": len(fueled),
        "last_done": max([visit["aircraft_done"] for visit in fueled], default=0),
        "limits": limits,
        "has_equipment": bool(schedule["pieces"]),
        "plan": schedule["plan"],
        "available": schedule["available"],
        "per_equipment": schedule["per_equipment"],
        "fillstand_units": schedule["fillstand"]["units"] if schedule["fillstand"] else 0,
        "tails": list(schedule["aircraft_visits"]),
        "loads_per_tail": loads_per_tail(schedule["loads"]),
        "aircraft_missed": schedule["aircraft_missed"],
        "missed_why": schedule["missed_why"],
        "units": [unit_summary(unit) for unit in units],
        "visits": [{**visit, "truck": unit["label"]} for unit in units for visit in unit["visits"]],
    }


def evaluate_all(inputs):
    return {method: evaluate(method, inputs) for method in METHODS}


def all_visits(schedule):
    return [visit for visits in schedule["aircraft_visits"].values() for visit in visits]


def fueled_visits(schedule):
    return [visit for visit in all_visits(schedule) if visit["aircraft_done"] <= DAY]


def load_types(schedule):
    return list(dict.fromkeys(load["name"] for load in schedule["loads"]))


def fuel_in_staffed_trucks(schedule):
    # Trucks start full, and that fuel is extra on top of fuel on hand. A truck nobody drives can't deliver its fuel,
    # and a plan without trucks can't use it at all.
    return sum(unit["capacity"] for unit in schedule["units"] if unit["is_truck"] and unit["staffed"])


def check_fuel(checks, schedule, inputs):
    airfield = inputs["airfield"]
    on_hand = inputs["fuel_on_hand"]
    types = inputs["aircraft_types"]
    names = load_types(schedule)

    if not airfield:
        checks.problem("Airfield", "The selected airfield was not found in the airfield data.", blocks=True)
    if airfield and on_hand is None:
        checks.problem("Fuel on hand", "The airfield data does not include fuel on hand.", blocks=True)
    if not schedule["loads"]:
        checks.problem(
            "Loads",
            "No loads have been entered. Add at least one aircraft with a quantity and sorties per day.",
            blocks=True,
        )
    no_fuel_load = [name for name in names if not types.get(name, {}).get("fuel_load")]
    if no_fuel_load:
        checks.problem(
            "Fuel per load", f"The aircraft data does not include a fuel load for {joined(no_fuel_load)}.", blocks=True
        )

    # Only aircraft with a fuel type in the data are checked against the airfield's fuel.
    known_fuel = [name for name in names if types.get(name, {}).get("fuel_type")]
    wrong_fuel = [name for name in known_fuel if airfield and types[name]["fuel_type"] != airfield["fuel_type"]]
    if airfield and wrong_fuel:
        text = f"The fuel type for {joined(wrong_fuel)} does not match the airfield's fuel ({airfield['fuel_type']})."
        checks.problem("Fuel type", text, blocks=True)
    elif airfield and known_fuel and len(known_fuel) == len(names):
        checks.ok("Fuel type", f"{airfield['fuel_type']} matches every aircraft.")

    fighters = [name for name in names if types.get(name, {}).get("aircraft_type") == "Fighter"]
    if airfield and fighters and not airfield["fighter_rated"]:
        checks.problem("Fighter rated", f"The airfield is not rated for fighter aircraft ({joined(fighters)}).")

    needed = sum(types.get(load["name"], {}).get("fuel_load") or 0 for load in schedule["loads"])
    in_trucks = fuel_in_staffed_trucks(schedule)
    available = (on_hand or 0) + in_trucks
    source = f"{on_hand or 0:,} gal on hand and {in_trucks:,} gal in staffed trucks"
    if needed > available:
        checks.problem(
            "Fuel",
            f"The loads require {needed:,} gal, but only {available:,} gal is available ({source}).",
            blocks=True,
        )
    else:
        checks.ok("Fuel", f"Needs {needed:,} of {available:,} gal available ({source}).")


def check_dispensing(checks, inputs, method):
    how = dispensing_method(inputs["airfield"])
    if how in PLAN_NOTHING:
        checks.problem(
            "Fuel dispensing",
            f'The airfield\'s fuel dispensing method is "{how}". No fueling can be planned for this airfield.',
            blocks=True,
        )
        return
    hydrant_rows = [
        row
        for row in inputs["equipment"]
        if row["units"] > 0 and (row["name"] in HYDRANT_PITS or row["name"] in HYDRANT_FED)
    ]
    if how and how != HAS_HYDRANTS and hydrant_rows:
        text = (
            f'This airfield has no hydrant system (fuel dispensing method: "{how}"). '
            f"{joined([row['name'] for row in hydrant_rows])} cannot be used and are excluded from the plan. "
            "Fuel servicing vehicles and FORCE may still be brought in."
        )
        checks.problem("Fuel dispensing", text, blocks=method == "hydrant")


def check_equipment(checks, schedule, inputs, method):
    pieces = schedule["pieces"]
    types = inputs["aircraft_types"]
    names = load_types(schedule)

    if schedule["missing_inputs"]:
        checks.problem(
            "Missing inputs",
            f"Excluded from the plan until the missing values are entered: {'; '.join(schedule['missing_inputs'])}.",
        )
    if method in ("force", "all") and schedule["force_incomplete"]:
        text = "FORCE requires all four components (bladder, R-18, R-19 and R-20). At least one is missing."
        checks.problem("FORCE", text, blocks=method == "force")
    explained = any(item["name"] == "Fuel dispensing" for item in checks.items)
    if not pieces and not explained and not (method == "force" and schedule["force_incomplete"]):
        checks.problem("Equipment", "No equipment has been entered for this fueling method.", blocks=True)
    if any(piece["is_truck"] for piece in pieces) and not schedule["fillstand"]:
        checks.problem("Fillstand", "No fillstand has been entered. Trucks cannot be refilled once they are empty.")

    hydrant_pieces = [piece for piece in pieces if piece["hydrant_fed"]]
    if any(piece["no_pit"] for piece in hydrant_pieces):
        pits = schedule["pits"]
        count = len(hydrant_pieces)
        text = (
            f"There {plural(pits, 'is', 'are')} {pits} hydrant {plural(pits, 'pit', 'pits')} for {count} "
            f"{plural(count, 'piece', 'pieces')} of hydrant equipment. Equipment without a pit cannot operate, "
            "so no crew is assigned to it."
        )
        checks.problem("Hydrant pits", text)
    if schedule["slowed_by"] < 1:
        could = round_half_up(schedule["hydrant_gpm"] * 60)
        limit = round_half_up(schedule["dispersal_gpm"] * 60)
        text = (
            f"Hydrant equipment can pump {could:,} gal/h, which exceeds the airfield's dispersal rate of "
            f"{limit:,} gal/h. Hydrant flow is limited to {limit:,} gal/h."
        )
        checks.problem("Dispersal rate", text)

    trucks = [unit for unit in schedule["units"] if unit["staffed"] and unit["is_truck"]]
    biggest_truck = max([unit["capacity"] for unit in trucks], default=0)
    too_big = [name for name in names if trucks and types[name]["fuel_load"] > biggest_truck]
    if too_big:
        text = (
            f"The fuel load for {joined(too_big)} exceeds the largest truck's capacity ({biggest_truck:,} gal), "
            "so trucks must refill partway through fueling. TO 00-25-172, 4.3.1 permits multiple R-11s on aircraft "
            "with more than one single point refueling receptacle."
        )
        checks.problem("Truck size", text)

    def nothing_fits(name):
        tails = [tail for tail in schedule["aircraft_visits"] if tail.startswith(f"{name} #")]
        return all(
            not schedule["aircraft_visits"][tail] and schedule["missed_why"].get(tail) == NO_EQUIPMENT_FITS
            for tail in tails
        )

    cant_use = [name for name in names if nothing_fits(name)]
    if pieces and cant_use:
        checks.problem(
            "Equipment fit", f"None of the staffed equipment is compatible with {joined(cant_use)}.", blocks=True
        )

    too_long = [visit["aircraft"] for visit in all_visits(schedule) if visit["aircraft_done"] - visit["start"] > DAY]
    if too_long:
        text = f"A single load for {joined(dict.fromkeys(too_long))} cannot be completed within 24 hours using this method."
        checks.problem("One load", text, blocks=True)


def check_people_and_time(checks, schedule, inputs):
    pieces = schedule["pieces"]
    available = schedule["available"]
    per_equipment = schedule["per_equipment"]
    total_loads = len(schedule["loads"])
    fueled = fueled_visits(schedule)

    # Hydrant equipment without a pit can't run, so it doesn't need a crew.
    can_run = [piece for piece in pieces if not piece["no_pit"]]
    staffed = len([piece for piece in pieces if piece["staffed"]])
    if can_run and staffed < len(can_run) and len(fueled) == total_loads:
        text = (
            f"{staffed} of {len(can_run)} pieces of equipment staffed ({available} people, {per_equipment} each). "
            "That was enough to fuel every load."
        )
        checks.ok("Personnel", text)
    elif can_run and staffed < len(can_run):
        more = len(can_run) * per_equipment - available
        text = (
            f"Only {staffed} of {len(can_run)} pieces of equipment can be staffed ({available} people available, "
            f"{per_equipment} required for each). Staffing all {len(can_run)} requires {more} more "
            f"{plural(more, 'person', 'people')}."
        )
        checks.problem("Personnel", text, blocks=len(fueled) < total_loads)
    elif can_run:
        text = f"All {len(can_run)} pieces of equipment staffed ({available} people, {per_equipment} each)."
        checks.ok("Personnel", text)

    last_work = max(
        [min(visit["aircraft_done"], DAY) for unit in schedule["units"] for visit in unit["visits"]], default=0
    )
    if last_work > 14 * 60:
        checks.problem(
            "Crew hours", f"Fueling continues until {format_clock(last_work)}, exceeding 14 hours for the same crews."
        )

    if total_loads and pieces:
        if len(fueled) < total_loads:
            whys = list(dict.fromkeys(schedule["missed_why"].values()))
            why_text = f" ({'; '.join(whys).lower()})" if whys else ""
            text = (
                f"The {total_loads} loads requested cannot all be supported within 24 hours. "
                f"{total_loads - len(fueled)} {plural(total_loads - len(fueled), 'load is', 'loads are')} not fueled"
                f"{why_text}. Determine the course of action."
            )
            checks.problem("Sorties", text, blocks=True)
        else:
            last_done = max(visit["aircraft_done"] for visit in fueled)
            checks.ok("Time", f"All {total_loads} loads done by {format_clock(last_done)}.")


def add_information(checks, schedule, inputs):
    plan = schedule["plan"]
    units = schedule["units"]
    running = [unit for unit in units if unit["staffed"]]

    how = "By your priority numbers" if inputs["fueling_order"] == "manual" else "Automatic"
    text = f"{how}: {PLAN_NAMES[plan['order']]}; crews on {PLAN_NAMES[plan['staffing']]}."
    checks.info("Fueling order", text)

    refills = sum(unit["refills"] for unit in units)
    if any(unit["is_truck"] for unit in running):
        checks.info("Truck refills", f"{refills} {plural(refills, 'refill', 'refills')} at the fillstand.")
    if running:
        checks.info("Hose hookups", f"{schedule['hookups']} hookups at aircraft.")
    pairs = len([visit for visit in all_visits(schedule) if visit["paired"]])
    if pairs:
        text = (
            f"{pairs} {plural(pairs, 'fueling', 'fuelings')} used two R-11s on one aircraft "
            "(TO 00-25-172 4.3.1), where that finished more than a hookup sooner."
        )
        checks.info("Two trucks", text)
    if running:
        add_capability(checks, running, schedule["fillstand"])


def add_capability(checks, running, fillstand):
    gph = 0
    for unit in running:
        if not unit["is_truck"] or not fillstand:
            gph += unit["lane_gpm"] * 60
        else:
            # Trucks lose the time they spend driving to the fillstand and refilling.
            cycle = unit["capacity"] / unit["lane_gpm"] + refill_minutes(unit, fillstand)
            gph += unit["capacity"] / cycle * 60
    text = (
        f"Staffed equipment can pump about {round_half_up(gph):,} gal/h ({round_half_up(gph * 24):,} gal in 24 hours), "
        "counting truck trips to the fillstand."
    )
    checks.info("Dispensing capability", text)

    pumping = steps = refilling = 0
    for unit in running:
        for visit in unit["visits"]:
            for kind, length, _ in visit["pre_segs"] + visit["segs"]:
                if kind == "pumping":
                    pumping += length
                elif kind in ("refill", "fill"):
                    refilling += length
                else:
                    steps += length
    idle = max(0, len(running) * DAY - pumping - steps - refilling)

    def hours(value):
        return f"{round_half_up(value / 6) / 10:g} h"

    lanes = len(running)
    text = (
        f"Pumping {hours(pumping)}, other steps {hours(steps)}, truck refills {hours(refilling)}, idle {hours(idle)} "
        f"(across {lanes} staffed {plural(lanes, 'lane', 'lanes')} over 24 hours)."
    )
    checks.info("Hours used", text)
    if any(unit["lanes"] > 1 for unit in running):
        text = (
            "A hose cart with a Y-adapter fuels two aircraft at once (TO 00-25-172, 1.2.19). "
            "Its GPM is split evenly between the two aircraft."
        )
        checks.info("Hose carts", text)


def loads_per_tail(loads):
    counts = {}
    for load in loads:
        counts[load["tail"]] = counts.get(load["tail"], 0) + 1
    return counts


def unit_summary(unit):
    keys = [
        "label",
        "name",
        "piece_label",
        "is_truck",
        "hydrant_fed",
        "capacity",
        "connections",
        "lanes",
        "staffed",
        "not_running",
        "refills",
    ]
    return {key: unit[key] for key in keys}
