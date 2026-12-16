from planner import DAY, best_schedule, round_half_up, refill_minutes

METHODS = ["hydrant", "trucks", "force", "all"]

PLAN_NAMES = {
    "round": "every aircraft once, then again, quickest first",
    "quickest": "quickest fuelings first",
    "biggest": "biggest loads first",
    "grouped": "one aircraft type at a time",
    "grouped_reverse": "one aircraft type at a time, last type first",
    "priority": "your priority numbers",
    "soonest": "equipment that can start soonest",
    "fuel_first": "trucks that already have enough fuel",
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


def fuel_in_trucks(rows):
    # Trucks start full, and that fuel is extra on top of fuel on hand.
    trucks = [row for row in rows if row["category"] == "Truck / refueler" and row["capacity"] > 0]
    return sum(row["units"] * row["capacity"] for row in trucks)


def check_fuel(checks, schedule, inputs):
    airfield = inputs["airfield"]
    on_hand = inputs["fuel_on_hand"]
    types = inputs["aircraft_types"]
    names = load_types(schedule)

    if not airfield:
        checks.problem("Airfield", "Not found in the data.", blocks=True)
    if airfield and on_hand is None:
        checks.problem("Fuel on hand", "The airfield data has no gallons on hand.", blocks=True)
    if not schedule["loads"]:
        checks.problem("Loads", "No loads entered (N is 0).", blocks=True)
    no_fuel_load = [name for name in names if not types.get(name, {}).get("fuel_load")]
    if no_fuel_load:
        checks.problem("Fuel per load", f"Not in the aircraft data for {joined(no_fuel_load)}.", blocks=True)

    # Only aircraft with a fuel type in the data are checked against the airfield's fuel.
    known_fuel = [name for name in names if types.get(name, {}).get("fuel_type")]
    wrong_fuel = [name for name in known_fuel if airfield and types[name]["fuel_type"] != airfield["fuel_type"]]
    if airfield and wrong_fuel:
        text = f"{joined(wrong_fuel)} fuel type doesn't match the airfield ({airfield['fuel_type']})."
        checks.problem("Fuel type", text, blocks=True)
    elif airfield and known_fuel and len(known_fuel) == len(names):
        checks.ok("Fuel type", f"{airfield['fuel_type']} matches every aircraft.")

    fighters = [name for name in names if types.get(name, {}).get("aircraft_type") == "Fighter"]
    if airfield and fighters and not airfield["fighter_rated"]:
        checks.problem("Fighter rated", f"The airfield isn't rated for fighters ({joined(fighters)}).")

    needed = sum(types.get(load["name"], {}).get("fuel_load") or 0 for load in schedule["loads"])
    in_trucks = fuel_in_trucks(inputs["equipment"])
    available = (on_hand or 0) + in_trucks
    if needed > available:
        text = (
            f"Needs {needed:,} gal, only {available:,} available "
            f"({on_hand or 0:,} on hand + {in_trucks:,} in the trucks)."
        )
        checks.problem("Fuel", text, blocks=True)
    else:
        checks.ok("Fuel", f"Needs {needed:,} of {available:,} gal available.")


def check_equipment(checks, schedule, inputs, method):
    pieces = schedule["pieces"]
    types = inputs["aircraft_types"]
    names = load_types(schedule)

    if schedule["missing_inputs"]:
        checks.problem("Missing inputs", f"Left out until filled in: {'; '.join(schedule['missing_inputs'])}.")
    if method in ("force", "all") and schedule["force_incomplete"]:
        text = "Needs all four parts (bladder, R-18, R-19, R-20); at least one is missing."
        checks.problem("FORCE kit", text, blocks=method == "force")
    if not pieces and not (method == "force" and schedule["force_incomplete"]):
        checks.problem("Equipment", "None entered for this method.", blocks=True)
    if any(piece["is_truck"] for piece in pieces) and not schedule["fillstand"]:
        checks.problem("Fillstand", "No fillstand entered, so trucks can't refill once they're empty.")

    hydrant_pieces = [piece for piece in pieces if piece["hydrant_fed"] and piece["staffed"]]
    if hydrant_pieces and any(piece["no_pit"] for piece in pieces):
        pits = schedule["pits"]
        count = len(hydrant_pieces)
        text = (
            f"{pits} {plural(pits, 'pit', 'pits')} for {count} staffed hydrant "
            f"{plural(count, 'piece', 'pieces')} of equipment; the rest can't run."
        )
        checks.problem("Hydrant pits", text)
    if schedule["slowed_by"] < 1:
        could = round_half_up(schedule["hydrant_gpm"] * 60)
        limit = round_half_up(schedule["dispersal_gpm"] * 60)
        text = (
            f"Hydrant equipment could pump {could:,} gal/h, more than the airfield's {limit:,} gal/h, "
            "so it's slowed to that rate."
        )
        checks.problem("Dispersal rate", text)

    trucks = [unit for unit in schedule["units"] if unit["staffed"] and unit["is_truck"]]
    biggest_truck = max([unit["capacity"] for unit in trucks], default=0)
    too_big = [name for name in names if trucks and types[name]["fuel_load"] > biggest_truck]
    if too_big:
        text = (
            f"{joined(too_big)} {plural(len(too_big), 'holds', 'hold')} more than one truck load "
            f"(largest truck {biggest_truck:,} gal), so trucks refill in the middle of fueling. "
            "TO 00-25-172 4.3.1 allows several R-11s on aircraft with more than one single point refueling receptacle."
        )
        checks.problem("Truck size", text)

    def nothing_fits(name):
        tails = [tail for tail in schedule["aircraft_visits"] if tail.startswith(f"{name} #")]
        why = "No staffed equipment that can fuel it"
        return all(not schedule["aircraft_visits"][tail] and schedule["missed_why"].get(tail) == why for tail in tails)

    cant_use = [name for name in names if nothing_fits(name)]
    if pieces and cant_use:
        checks.problem("Equipment fit", f"{joined(cant_use)} can't use any of the staffed equipment.", blocks=True)

    too_long = [visit["aircraft"] for visit in all_visits(schedule) if visit["aircraft_done"] - visit["start"] > DAY]
    if too_long:
        text = f"{joined(dict.fromkeys(too_long))} can't be fueled in under 24 hours with this method."
        checks.problem("One load", text, blocks=True)


def check_people_and_time(checks, schedule, inputs):
    pieces = schedule["pieces"]
    available = schedule["available"]
    per_equipment = schedule["per_equipment"]
    total_loads = len(schedule["loads"])
    fueled = fueled_visits(schedule)

    staffed = len([piece for piece in pieces if piece["staffed"]])
    if pieces and staffed < len(pieces):
        more = len(pieces) * per_equipment - available
        text = (
            f"{staffed} of {len(pieces)} pieces of equipment staffed ({available} people, {per_equipment} each). "
            f"Staffing all {len(pieces)} would take {more} more {plural(more, 'person', 'people')}."
        )
        checks.problem("Personnel", text, blocks=len(fueled) < total_loads)
    elif pieces:
        text = f"All {len(pieces)} pieces of equipment staffed ({available} people, {per_equipment} each)."
        checks.ok("Personnel", text)

    last_work = max(
        [min(visit["aircraft_done"], DAY) for unit in schedule["units"] for visit in unit["visits"]], default=0
    )
    if last_work > 14 * 60:
        checks.problem("Crew hours", f"Fueling runs until {format_clock(last_work)}, over 14 hours for the same crews.")

    if total_loads and pieces:
        if len(fueled) < total_loads:
            whys = list(dict.fromkeys(schedule["missed_why"].values()))
            why_text = f" ({'; '.join(whys).lower()})" if whys else ""
            text = (
                f"Can't support the {total_loads} loads requested in 24 hours: "
                f"{total_loads - len(fueled)} not fueled{why_text}. Decide the course of action."
            )
            checks.problem("Sorties", text, blocks=True)
        else:
            last_done = max(visit["aircraft_done"] for visit in fueled)
            checks.ok("Time", f"All {total_loads} loads done by {format_clock(last_done)}.")


def add_information(checks, schedule, inputs):
    plan = schedule["plan"]
    units = schedule["units"]
    running = [unit for unit in units if unit["staffed"]]

    how = (
        "By your priority numbers" if inputs["fueling_order"] == "manual" else f"Automatic: {PLAN_NAMES[plan['order']]}"
    )
    text = f"{how}; crews on {PLAN_NAMES[plan['staffing']]}; {PLAN_NAMES[plan['assign']]} first."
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
            "A Y-adapter hose cart fuels two aircraft at once (TO 1.2.19). "
            "Its GPM is split evenly between them until the real rule is in."
        )
        checks.info("Hose carts", text)


def loads_per_tail(loads):
    counts = {}
    for load in loads:
        counts[load["tail"]] = counts.get(load["tail"], 0) + 1
    return counts


def unit_summary(unit):
    keys = ["label", "name", "piece_label", "is_truck", "capacity", "connections", "lanes", "staffed", "not_running"]
    keys.append("refills")
    return {key: unit[key] for key in keys}
