"""Times are minutes from the start of the day. A load is one full fill of one aircraft."""

import itertools
import math
import re

DAY = 24 * 60

# FORCE is added in make_pieces, since it is four separate parts.
METHOD_EQUIPMENT = {
    "hydrant": ["R-12", "Hose Cart (MH-2 Series)"],
    "trucks": ["R-9", "R-11"],
    "force": [],
    "all": ["R-9", "R-11", "R-12", "Hose Cart (MH-2 Series)"],
}
# fuel_airfield_points names hydrant pits either way.
HYDRANT_PITS = ["Hydrant pit", "Type III hydrant"]
HYDRANT_FED = ["R-12", "Hose Cart (MH-2 Series)"]
# Values of the airfield's fuel_dispensing_method. Fuel servicing vehicles and FORCE can be brought in anywhere,
# hydrant equipment only works where the airfield has hydrants, and PLAN_NOTHING values mean nothing is planned.
HAS_HYDRANTS = "hydrants"
PLAN_NOTHING = ["manual (over-wing delivery from drums)", "no capablity", "unknown"]
NO_EQUIPMENT_FITS = "No staffed equipment is compatible with this aircraft"
FORCE_PARTS = ["Bladder", "R-18 pumping unit", "R-19 filter separator", "R-20 servicing platform"]

TRUCKS_TAKE = ["biggest", "quickest"]
# The older way: fuel the loads in one fixed order. Kept as extra plans so the result is never worse than it was.
ORDERS = ["round", "quickest", "biggest", "grouped", "grouped_reverse"]
STAFFINGS = ["most_aircraft", "fastest", "listed"]


def minutes(value):
    return value or 0


def round_half_up(value):
    # Python's round() rounds 0.5 to the even number.
    return math.floor(value + 0.5)


def gallons_text(gallons):
    return f"{gallons:,}"


def gallons_in(step_name):
    # "Pumping 1,100 gal" gives 1100.
    match = re.search(r"([\d,]+) gal", step_name)
    return int(match.group(1).replace(",", "")) if match else 0


def item_key(category, name):
    # Every FORCE part counts as one "FORCE" for compatibility.
    return "FORCE" if category and category.startswith("FORCE") else name


def cant_use(aircraft_types, aircraft_name, item):
    return item in aircraft_types.get(aircraft_name, {}).get("not_compatible", {})


def sortie_length(row, aircraft_index, sortie):
    # Sortie lengths can differ by aircraft and by sortie. A blank one uses the row's length.
    lengths = row.get("sortie_lengths") or []
    length = None
    if aircraft_index < len(lengths) and sortie <= len(lengths[aircraft_index]):
        length = lengths[aircraft_index][sortie - 1]
    return row.get("sortie_minutes", 60) if length is None else length


def loads_in_order(aircraft_rows, aircraft_types):
    # Tail numbers keep counting across rows of the same type: two F-16 rows of 4 give F-16 #1-#8.
    first_numbers = []
    count_so_far = {}
    for row in aircraft_rows:
        first_numbers.append(count_so_far.get(row["name"], 0) + 1)
        count_so_far[row["name"]] = count_so_far.get(row["name"], 0) + row["quantity"]

    loads = []
    most_sorties = max([row["sorties"] for row in aircraft_rows], default=0)
    for sortie in range(1, most_sorties + 1):
        for row, first_number in zip(aircraft_rows, first_numbers):
            if sortie > row["sorties"]:
                continue
            info = aircraft_types.get(row["name"], {})
            # Rough minutes to fuel it, used only to sort the fixed orders.
            pump_rate = (info.get("points") or 1) * (info.get("gpm_per_point") or 1)
            est_minutes = (info.get("fuel_load") or 0) / pump_rate
            for i in range(row["quantity"]):
                loads.append(
                    {
                        "name": row["name"],
                        "tail": f"{row['name']} #{first_number + i}",
                        "sortie_before": sortie_length(row, i, sortie - 1) if sortie > 1 else 0,
                        "sortie_after": sortie_length(row, i, sortie),
                        "cool_down": row["cool_down"],
                        "sortie": sortie,
                        "priority": row["priority"],
                        "est_minutes": est_minutes,
                    }
                )
    return loads


def blank_inputs(row):
    name = row["name"]
    blanks = []
    if row["category"] == "Hydrant":
        return blanks

    if not row["gpm"]:
        blanks.append("max GPM per unit")
    # The fillstand and the FORCE parts other than the R-20 only need a max GPM. The slowest FORCE part sets
    # how fast FORCE pumps; the R-20 sets the connections and step times.
    if row["category"] == "Fillstands" or name in ("Bladder", "R-18 pumping unit", "R-19 filter separator"):
        return blanks

    if not row["connections"]:
        blanks.append("connections per unit")
    if not row["connection_gpm"]:
        blanks.append("max GPM per connection")
    is_tank_truck = row["category"] == "Fuel servicing vehicles" and name != "R-12"
    if is_tank_truck and not row["capacity"]:
        blanks.append("capacity")

    steps = [
        ("position", "position the equipment"),
        ("bond", "bond"),
        ("hookup", "hookup"),
        ("unhooking", "unhooking"),
        ("stow", "stow"),
    ]
    if is_tank_truck:
        steps += [
            ("drive_to", "drive to the fillstand"),
            ("fillstand_hookup", "hookup at the fillstand"),
            ("fillstand_unhooking", "unhooking at the fillstand"),
        ]
    for key, label in steps:
        if row["times"].get(key) is None:
            blanks.append(label)
    return blanks


def order_loads(loads, order, aircraft_types):
    # "round" is every aircraft's first load, then every second load, and so on.
    type_order = list(dict.fromkeys(load["name"] for load in loads))

    def fuel_load(load):
        return aircraft_types.get(load["name"], {}).get("fuel_load") or 0

    sort_keys = {
        "round": lambda load: (load["sortie"], load["est_minutes"]),
        "quickest": lambda load: (load["est_minutes"], load["sortie"]),
        "biggest": lambda load: (-fuel_load(load), load["sortie"]),
        "grouped": lambda load: (type_order.index(load["name"]), load["sortie"]),
        "grouped_reverse": lambda load: (-type_order.index(load["name"]), load["sortie"]),
        "priority": lambda load: (load["priority"], load["sortie"], load["est_minutes"]),
    }
    return sorted(loads, key=sort_keys[order])


def staffing_order(pieces, how, load_types, aircraft_types):
    def rate(piece):
        if not piece["is_truck"]:
            return piece["gpm"]
        times = piece["times"]
        trip = (
            minutes(times.get("drive_to"))
            + minutes(times.get("drive_back"))
            + minutes(times.get("fillstand_hookup"))
            + minutes(times.get("fillstand_unhooking"))
        )
        return piece["capacity"] / (piece["capacity"] / piece["gpm"] + trip)

    def aircraft_served(piece):
        item = item_key(piece["category"], piece["name"])
        return len([name for name in load_types if not cant_use(aircraft_types, name, item)])

    if how == "fastest":
        return sorted(pieces, key=lambda piece: -rate(piece))
    if how == "most_aircraft":
        return sorted(pieces, key=lambda piece: (-aircraft_served(piece), -rate(piece)))
    return list(pieces)


def dispensing_method(airfield):
    value = (airfield or {}).get("dispensing_method")
    return value.strip().lower() if value else None


def equipment_the_airfield_allows(rows, airfield):
    how = dispensing_method(airfield)
    if how is None:
        return rows
    if how in PLAN_NOTHING:
        return []
    if how != HAS_HYDRANTS:
        return [row for row in rows if row["name"] not in HYDRANT_PITS and row["name"] not in HYDRANT_FED]
    return rows


def make_pieces(method, rows):
    allowed = METHOD_EQUIPMENT[method]
    pieces = []
    missing_inputs = []

    for row in rows:
        if row["name"] not in allowed or row["units"] <= 0:
            continue
        blanks = blank_inputs(row)
        if blanks:
            missing_inputs.append(f"{row['name']} ({', '.join(blanks)})")
            continue
        for i in range(1, row["units"] + 1):
            pieces.append(
                {
                    **row,
                    "label": f"{row['name']} #{i}",
                    "is_truck": row["category"] == "Fuel servicing vehicles" and row["capacity"] > 0,
                    "hydrant_fed": row["name"] in HYDRANT_FED,
                    # A hose cart with a Y-adapter can fuel two aircraft at once (TO 00-25-172, 1.2.19),
                    # so it gets one lane per connection. Everything else fuels one aircraft at a time.
                    "lanes": row["connections"] if row["name"] == "Hose Cart (MH-2 Series)" else 1,
                }
            )

    # FORCE needs all four parts, so the number of sets is the smallest count of any part.
    part_rows = [next((row for row in rows if row["name"] == name), None) for name in FORCE_PARTS]
    part_units = [row["units"] if row else 0 for row in part_rows]
    force_incomplete = any(units > 0 for units in part_units) and any(units == 0 for units in part_units)
    if method in ("force", "all"):
        parts_with_blanks = False
        for row in part_rows:
            if row and row["units"] > 0 and blank_inputs(row):
                missing_inputs.append(f"{row['name']} ({', '.join(blank_inputs(row))})")
                parts_with_blanks = True
        sets = min(part_units)
        if sets > 0 and not parts_with_blanks:
            r20 = part_rows[3]
            for i in range(1, sets + 1):
                pieces.append(
                    {
                        **r20,
                        "name": "FORCE",
                        "category": "FORCE",
                        "label": f"FORCE #{i}",
                        "gpm": min(row["gpm"] for row in part_rows),
                        "is_truck": False,
                        "hydrant_fed": False,
                        "lanes": 1,
                    }
                )

    return pieces, missing_inputs, force_incomplete


def refill_minutes(unit, fillstand):
    times = unit["times"]
    fill = math.ceil(unit["capacity"] / fillstand["gpm"]) if fillstand else 0
    return (
        minutes(times.get("drive_to"))
        + minutes(times.get("fillstand_hookup"))
        + fill
        + minutes(times.get("fillstand_unhooking"))
        + minutes(times.get("drive_back"))
    )


class FuelingDay:
    def __init__(self, units, fillstand, fuel_on_hand, aircraft_types, plan):
        self.units = units
        self.running = [unit for unit in units if unit["staffed"]]
        self.fillstand = fillstand
        # Fuel on hand is drawn down as hydrants pump and trucks refill at the fillstand.
        # Fuel already in the trucks is extra, on top of it.
        self.pool = fuel_on_hand or 0
        self.aircraft_types = aircraft_types
        self.plan = plan
        self.hookups = 0
        self.aircraft_ready = {}
        self.aircraft_visits = {}
        self.aircraft_missed = {}
        self.missed_why = {}

    def can_refill(self):
        return self.fillstand is not None and self.pool > 0

    def refill(self, unit, segs):
        times = unit["times"]
        amount = min(unit["capacity"] - unit["fuel"], self.pool)
        self.pool -= amount
        segs.append(["refill", minutes(times.get("drive_to")), "Drive to the fillstand"])
        segs.append(["refill", minutes(times.get("fillstand_hookup")), "Hookup at the fillstand"])
        segs.append(["fill", max(1, math.ceil(amount / self.fillstand["gpm"])), f"Fill {gallons_text(amount)} gal"])
        segs.append(["refill", minutes(times.get("fillstand_unhooking")), "Unhooking at the fillstand"])
        segs.append(["refill", minutes(times.get("drive_back")), "Drive back"])
        unit["fuel"] += amount
        unit["refills"] += 1

    def needs_refill_first(self, unit, fuel_load):
        # A truck that can hold the whole load refills first if it doesn't have enough: that's one trip and one
        # hookup, where pumping what it has and refilling partway is one trip and two hookups.
        # An empty truck always refills.
        if not unit["is_truck"] or not self.can_refill():
            return False
        return unit["fuel"] == 0 or (unit["capacity"] >= fuel_load and unit["fuel"] < fuel_load)

    def refills_for(self, unit, fuel_load):
        if not unit["is_truck"] or unit["fuel"] >= fuel_load:
            return 0
        if unit["capacity"] >= fuel_load:
            return 1
        return math.ceil((fuel_load - unit["fuel"]) / unit["capacity"])

    def fueling_start(self, unit, fuel_load, ready):
        refill_time = refill_minutes(unit, self.fillstand) if self.needs_refill_first(unit, fuel_load) else 0
        return max(unit["clock"] + refill_time + self.drive(unit, fuel_load)[0], ready)

    def drive(self, unit, fuel_load):
        # Equipment drives from where it starts the day to its first aircraft, then from one aircraft to the next.
        # After a refill it comes straight from the fillstand ("Drive back"), so there's no extra drive.
        if self.needs_refill_first(unit, fuel_load):
            return 0, ""
        if unit["visits"]:
            return minutes(unit["times"].get("move")), "Move to the next aircraft"
        return minutes(unit["times"].get("drive_out")), "Drive to the first aircraft"

    def drive_and_refill(self, unit, fuel_load, pre_segs):
        drive, name = self.drive(unit, fuel_load)
        if self.needs_refill_first(unit, fuel_load):
            self.refill(unit, pre_segs)
        if drive:
            pre_segs.append(["drive", drive, name])

    def has_fuel_for(self, unit, fuel_load):
        # Every load is a full fill, so the fuel for all of it has to be there.
        if unit["is_truck"]:
            return unit["fuel"] + (self.pool if self.fillstand else 0) >= fuel_load
        return self.pool >= fuel_load

    def miss(self, tail, ready, why):
        self.aircraft_missed[tail] = ready
        self.missed_why[tail] = why

    # After a fueling the aircraft flies its sortie, lands and cools down before its next load. That's the
    # aircraft's time, so it doesn't tie up the equipment. The first load of the day comes before any flying.
    def ready_again(self, load, done):
        return done + load["sortie_after"] + load["cool_down"]

    def cool_down_before(self, load):
        return load["cool_down"] if load["sortie"] > 1 else 0

    def count_hookups(self, segs):
        self.hookups += len([seg for seg in segs if seg[0] == "hookup"])

    def first_steps(self, unit):
        times = unit["times"]
        segs = []
        segs.append(["positioning", minutes(times.get("position")), "Position the equipment"])
        segs.append(["bond", minutes(times.get("bond")), "Bond"])
        segs.append(["hookup", minutes(times.get("hookup")), "Hookup"])
        return segs

    def estimate_done(self, unit, info, ready):
        times = unit["times"]
        start = self.fueling_start(unit, info["fuel_load"], ready)
        points_used = 1 if unit["lanes"] > 1 else min(unit["connections"] or 1, info["points"])
        # The aircraft only takes fuel through the receptacles a hose is connected to.
        gpm = min(unit["lane_gpm"], points_used * unit["connection_gpm"], points_used * info["gpm_per_point"])
        done = (
            start
            + minutes(times.get("position"))
            + minutes(times.get("bond"))
            + minutes(times.get("hookup"))
            + math.ceil(info["fuel_load"] / gpm)
            + minutes(times.get("unhooking"))
            + minutes(times.get("stow"))
        )
        if unit["is_truck"] and unit["capacity"] < info["fuel_load"]:
            fuel_at_start = unit["capacity"] if self.needs_refill_first(unit, info["fuel_load"]) else unit["fuel"]
            mid_refills = math.ceil(max(0, info["fuel_load"] - fuel_at_start) / unit["capacity"])
            done += mid_refills * (
                minutes(times.get("unhooking")) + refill_minutes(unit, self.fillstand) + minutes(times.get("hookup"))
            )
        return start, done, gpm

    def fits(self, load):
        return [
            unit
            for unit in self.running
            if not cant_use(self.aircraft_types, load["name"], item_key(unit["category"], unit["name"]))
        ]

    def usable_units(self, load, fits):
        # Equipment that can fuel this load and start before the day ends. With none, the load is missed.
        tail = load["tail"]
        info = self.aircraft_types.get(load["name"])
        ready = self.aircraft_ready.get(tail, 0)
        if not info or not info.get("fuel_load"):
            self.miss(tail, ready, "The aircraft data has no fuel load for this aircraft")
            return []
        if not fits:
            self.miss(tail, ready, NO_EQUIPMENT_FITS)
            return []
        with_fuel = [unit for unit in fits if self.has_fuel_for(unit, info["fuel_load"])]
        if not with_fuel:
            if self.fillstand or not any(unit["is_truck"] for unit in fits):
                self.miss(tail, ready, "Fuel on hand is exhausted")
            else:
                self.miss(tail, ready, "The trucks are empty and no fillstand is available to refill them")
            return []
        in_time = [unit for unit in with_fuel if self.fueling_start(unit, info["fuel_load"], ready) < DAY]
        if not in_time:
            self.miss(tail, ready, "No staffed equipment is available before the end of the day")
        return in_time

    def rank(self, unit, load, fits, waiting, manual):
        info = self.aircraft_types[load["name"]]
        ready = self.aircraft_ready.get(load["tail"], 0)
        options = len(fits[load["tail"]])
        # Leave this equipment for a waiting aircraft that has fewer equipment options than this one.
        needed_elsewhere = any(
            len(fits[other["tail"]]) < options and unit in fits[other["tail"]] for other in waiting if other is not load
        )
        # A truck takes the aircraft that sends it to the fillstand the fewest times.
        refills = self.refills_for(unit, info["fuel_load"])
        # Neither rule wins every time: biggest first saves refills, quickest first fits more loads in a short day.
        biggest_first = -info["fuel_load"] if unit["is_truck"] and self.plan["trucks_take"] == "biggest" else 0
        done = self.estimate_done(unit, info, ready)[1]
        free_at = max(unit["clock"], ready)
        # Waiting for a truck that needs fewer refills saves trips but can make aircraft wait, so both are tried.
        # Among aircraft ready at the same time, the one with fewer loads done goes first.
        sortie = load["sortie"]
        if self.plan["wait_for_fuel"]:
            key = (refills, free_at, sortie, options, needed_elsewhere, biggest_first, done)
        else:
            key = (free_at, sortie, options, needed_elsewhere, refills, biggest_first, done)
        return (load["priority"],) + key if manual else key

    def run(self, loads, manual):
        # Each aircraft's loads go in sortie order: its next load waits for the one before it.
        queue = {}
        for load in loads:
            queue.setdefault(load["tail"], []).append(load)
            self.aircraft_visits.setdefault(load["tail"], [])

        while True:
            waiting = [
                next_loads[0] for tail, next_loads in queue.items() if next_loads and tail not in self.aircraft_missed
            ]
            if not waiting:
                return
            fits = {load["tail"]: self.fits(load) for load in waiting}
            usable = {load["tail"]: self.usable_units(load, fits[load["tail"]]) for load in waiting}
            pairs = [(unit, load) for load in waiting for unit in usable[load["tail"]]]
            if not pairs:
                continue
            # The equipment that comes free first picks its next aircraft.
            unit, load = min(pairs, key=lambda pair: self.rank(pair[0], pair[1], fits, waiting, manual))
            self.fuel_by_end_of_day(unit, load, usable[load["tail"]])
            queue[load["tail"]].pop(0)

    def run_in_order(self, loads):
        for load in loads:
            self.aircraft_visits.setdefault(load["tail"], [])
            if load["tail"] in self.aircraft_missed:
                continue
            usable = self.usable_units(load, self.fits(load))
            if not usable:
                continue
            fuel_load = self.aircraft_types[load["name"]]["fuel_load"]
            ready = self.aircraft_ready.get(load["tail"], 0)

            def rank(unit):
                refill_first = 1 if self.plan["wait_for_fuel"] and self.needs_refill_first(unit, fuel_load) else 0
                return refill_first, self.fueling_start(unit, fuel_load, ready)

            self.fuel_by_end_of_day(min(usable, key=rank), load, usable)

    # Work goes on until 24:00 and stops there. A fueling still going at 24:00 is cut off and its load is missed.
    # What was done before 24:00 (refills, hookups, fuel pumped) still counts.
    def fuel_by_end_of_day(self, unit, load, usable):
        visits_before = [len(each["visits"]) for each in self.units]
        self.fuel(unit, load, usable)
        tail = load["tail"]
        if self.aircraft_visits[tail][-1]["aircraft_done"] <= DAY:
            return
        for each, count in zip(self.units, visits_before):
            for visit in each["visits"][count:]:
                self.stop_at_midnight(each, visit)
        self.miss(tail, DAY, "The fueling cannot be completed before 24:00")

    def stop_at_midnight(self, unit, visit):
        visit["stopped"] = True
        kept = []
        at = visit["start"]
        for kind, length, name in visit["segs"]:
            step_start = at
            at += length
            minutes_done = max(0, min(length, DAY - step_start))
            if kind in ("pumping", "fill"):
                # Fuel moves in step with the minutes, so a step cut at 24:00 moves only part of its fuel.
                gallons = gallons_in(name)
                gallons_done = round_half_up(gallons * minutes_done / length)
                not_moved = gallons - gallons_done
                if kind == "fill":
                    unit["fuel"] -= not_moved
                    self.pool += not_moved
                elif unit["is_truck"]:
                    unit["fuel"] += not_moved
                else:
                    self.pool += not_moved
                name = name.replace(gallons_text(gallons), gallons_text(gallons_done), 1)
            if step_start >= DAY:
                if kind == "fill":
                    unit["refills"] -= 1
                if kind == "hookup":
                    self.hookups -= 1
                continue
            kept.append([kind, minutes_done, name])
        visit["segs"] = kept

    def fuel(self, unit, load, usable):
        tail = load["tail"]
        info = self.aircraft_types[load["name"]]
        ready = self.aircraft_ready.get(tail, 0)
        start, single_done, gpm = self.estimate_done(unit, info, ready)

        if info["points"] > 1 and self.fuel_with_two_r11s(load, info, ready, usable, single_done):
            return

        pre_start = unit["clock"]
        pre_segs = []
        self.drive_and_refill(unit, info["fuel_load"], pre_segs)
        times = unit["times"]
        segs = self.first_steps(unit)

        # A truck too small for this aircraft pumps until it's empty, refills, and comes back to finish it.
        remaining = info["fuel_load"]
        while remaining > 0:
            gallons = min(remaining, unit["fuel"]) if unit["is_truck"] else remaining
            segs.append(["pumping", max(1, math.ceil(gallons / gpm)), f"Pumping {gallons_text(gallons)} gal"])
            remaining -= gallons
            if unit["is_truck"]:
                unit["fuel"] -= gallons
            else:
                self.pool -= gallons
            if remaining > 0:
                segs.append(["unhooking", minutes(times.get("unhooking")), "Unhooking"])
                self.refill(unit, segs)
                segs.append(["hookup", minutes(times.get("hookup")), "Hookup"])
        segs.append(["unhooking", minutes(times.get("unhooking")), "Unhooking"])
        segs.append(["stow", minutes(times.get("stow")), "Stow"])
        self.count_hookups(segs)

        done = start + sum(seg[1] for seg in segs)
        visit = {
            "aircraft": load["name"],
            "tail": tail,
            "unit": unit["label"],
            "ready": ready,
            "pre_start": pre_start,
            "pre_segs": pre_segs,
            "start": start,
            "segs": segs,
            "aircraft_done": done,
            "gpm": gpm,
            "paired": False,
            "sortie_minutes": load["sortie_before"],
            "cool_down": self.cool_down_before(load),
            "stopped": False,
        }
        unit["visits"].append(visit)
        self.aircraft_visits[tail].append(visit)
        unit["clock"] = done
        self.aircraft_ready[tail] = self.ready_again(load, done)

    def fuel_with_two_r11s(self, load, info, ready, usable, single_done):
        # TO 00-25-172 4.3.1: R-11s may multiple source refuel an aircraft with more than one single point
        # receptacle. For an aircraft bigger than a truck, the faster way wins. Otherwise two trucks mean an
        # extra hookup, so they're used only when that finishes more than a hookup sooner.
        r11s = [unit for unit in usable if unit["name"] == "R-11"]
        r11s = sorted(r11s, key=lambda unit: self.fueling_start(unit, info["fuel_load"], ready))[:2]
        if len(r11s) < 2:
            return False
        pair_fuel = sum(unit["fuel"] for unit in r11s) + (self.pool if self.fillstand else 0)
        if pair_fuel < info["fuel_load"]:
            return False

        pair_start = max(self.fueling_start(unit, info["fuel_load"], ready) for unit in r11s)
        gpms = [min(unit["lane_gpm"], unit["connection_gpm"], info["gpm_per_point"]) for unit in r11s]
        combined = gpms[0] + gpms[1]
        times = r11s[0]["times"]
        trip = max(refill_minutes(unit, self.fillstand) for unit in r11s)
        rounds = math.ceil(info["fuel_load"] / (r11s[0]["capacity"] + r11s[1]["capacity"]))
        pair_done = (
            pair_start
            + minutes(times.get("position"))
            + minutes(times.get("bond"))
            + minutes(times.get("hookup"))
            + math.ceil(info["fuel_load"] / combined)
            + (rounds - 1) * (minutes(times.get("unhooking")) + trip + minutes(times.get("hookup")))
            + minutes(times.get("unhooking"))
            + minutes(times.get("stow"))
        )
        bigger_than_a_truck = info["fuel_load"] > max(unit["capacity"] for unit in r11s)
        saving_needed = 0 if bigger_than_a_truck else minutes(times.get("hookup"))
        if single_done - pair_done <= saving_needed or pair_start >= DAY:
            return False

        trucks = []
        for unit in r11s:
            pre_start = unit["clock"]
            pre_segs = []
            self.drive_and_refill(unit, info["fuel_load"], pre_segs)
            trucks.append(
                {
                    "unit": unit,
                    "pre_start": pre_start,
                    "pre_segs": pre_segs,
                    "segs": self.first_steps(unit),
                }
            )

        # Both trucks pump together. When their fuel runs out they both go refill and come back.
        remaining = info["fuel_load"]
        while remaining > 0:
            on_board = sum(truck["unit"]["fuel"] for truck in trucks)
            chunk = min(remaining, on_board)
            pump = max(1, math.ceil(chunk / combined))
            left = chunk
            for i, truck in enumerate(trucks):
                if i == 0:
                    share = min(truck["unit"]["fuel"], round_half_up(chunk * gpms[0] / combined))
                else:
                    share = left
                truck["unit"]["fuel"] -= share
                left -= share
                truck["segs"].append(["pumping", pump, f"Pumping {gallons_text(share)} gal (with the other R-11)"])
            remaining -= chunk
            if remaining > 0:
                trips = []
                for truck in trucks:
                    trip_segs = [["unhooking", minutes(truck["unit"]["times"].get("unhooking")), "Unhooking"]]
                    self.refill(truck["unit"], trip_segs)
                    trips.append(trip_segs)
                longest = max(sum(seg[1] for seg in trip_segs) for trip_segs in trips)
                for truck, trip_segs in zip(trucks, trips):
                    length = sum(seg[1] for seg in trip_segs)
                    truck["segs"].extend(trip_segs)
                    if longest > length:
                        truck["segs"].append(["refill", longest - length, "Waiting for the other truck"])
                    truck["segs"].append(["hookup", minutes(truck["unit"]["times"].get("hookup")), "Hookup"])

        done = pair_start
        for truck in trucks:
            truck["segs"].append(["unhooking", minutes(truck["unit"]["times"].get("unhooking")), "Unhooking"])
            truck["segs"].append(["stow", minutes(truck["unit"]["times"].get("stow")), "Stow"])
            self.count_hookups(truck["segs"])
            done = max(done, pair_start + sum(seg[1] for seg in truck["segs"]))

        label = f"{r11s[0]['label']} + {r11s[1]['label']}"
        first_visit = None
        for truck in trucks:
            visit = {
                "aircraft": load["name"],
                "tail": load["tail"],
                "unit": label,
                "ready": ready,
                "pre_start": truck["pre_start"],
                "pre_segs": truck["pre_segs"],
                "start": pair_start,
                "segs": truck["segs"],
                "aircraft_done": done,
                "gpm": combined,
                "paired": True,
                "sortie_minutes": load["sortie_before"],
                "cool_down": self.cool_down_before(load),
                "stopped": False,
            }
            truck["unit"]["visits"].append(visit)
            truck["unit"]["clock"] = done
            first_visit = first_visit or visit
        self.aircraft_visits[load["tail"]].append(first_visit)
        self.aircraft_ready[load["tail"]] = self.ready_again(load, done)
        return True


def build_schedule(method, plan, inputs):
    airfield = inputs["airfield"]
    rows = equipment_the_airfield_allows(inputs["equipment"], airfield)
    aircraft_types = inputs["aircraft_types"]
    loads = loads_in_order(inputs["aircraft"], aircraft_types)

    fillstand = next(
        (row for row in rows if row["category"] == "Fillstands" and row["units"] > 0 and row["gpm"] > 0), None
    )
    pits = sum(row["units"] for row in rows if row["name"] in HYDRANT_PITS)
    pieces, missing_inputs, force_incomplete = make_pieces(method, rows)

    # Hydrant equipment takes its fuel from one pit, so it can't pump faster than the pit. A blank pit GPM sets no
    # limit.
    pit_gpm = max((row["gpm"] for row in rows if row["name"] in HYDRANT_PITS and row["units"] > 0), default=0)
    if pit_gpm > 0:
        for piece in pieces:
            if piece["hydrant_fed"]:
                piece["gpm"] = min(piece["gpm"], pit_gpm)

    # Only as many pieces run as the people entered can staff, the same crew all day. Hydrant equipment also needs
    # a free hydrant pit. A piece without one gets no crew, so that crew goes to the next piece in the order.
    per_equipment = inputs["per_equipment"] or 1
    available = sum(inputs["people"].values())
    crews_left = available // per_equipment
    pits_left = pits
    load_types = list(dict.fromkeys(load["name"] for load in loads))
    for piece in staffing_order(pieces, plan["staffing"], load_types, aircraft_types):
        piece["staffed"] = False
        piece["no_pit"] = piece["hydrant_fed"] and pits_left == 0
        if piece["no_pit"] or crews_left == 0:
            continue
        piece["staffed"] = True
        crews_left -= 1
        if piece["hydrant_fed"]:
            pits_left -= 1

    # Hydrant equipment together can't pump faster than the airfield's dispersal rate, so it's slowed to fit.
    hydrant_gpm = sum(piece["gpm"] for piece in pieces if piece["hydrant_fed"] and piece["staffed"])
    dispersal_gpm = airfield["dispersal_gph"] / 60 if airfield else math.inf
    slowed_by = dispersal_gpm / hydrant_gpm if hydrant_gpm > dispersal_gpm else 1

    # A hose cart with a Y-adapter gets one unit per hose. Its GPM is split evenly between them (an assumption until
    # the split is confirmed).
    units = []
    for piece in pieces:
        effective_gpm = piece["gpm"] * slowed_by if piece["hydrant_fed"] else piece["gpm"]
        for lane in range(1, piece["lanes"] + 1):
            not_running = ""
            if piece["no_pit"]:
                not_running = "No hydrant pit available"
            elif not piece["staffed"]:
                not_running = "Not staffed"
            units.append(
                {
                    **piece,
                    "piece_label": piece["label"],
                    "label": f"{piece['label']} · hose {lane}" if piece["lanes"] > 1 else piece["label"],
                    "lane_gpm": effective_gpm / piece["lanes"],
                    "fuel": piece["capacity"],
                    "clock": 0,
                    "visits": [],
                    "refills": 0,
                    "staffed": piece["staffed"],
                    "not_running": not_running,
                }
            )

    day = FuelingDay(units, fillstand, inputs["fuel_on_hand"], aircraft_types, plan)
    if plan["order"] == "trucks_pick":
        day.run(loads, inputs["fueling_order"] == "manual")
    else:
        day.run_in_order(order_loads(loads, plan["order"], aircraft_types))

    return {
        "plan": plan,
        "loads": loads,
        "units": units,
        "pieces": pieces,
        "aircraft_visits": day.aircraft_visits,
        "aircraft_missed": day.aircraft_missed,
        "missed_why": day.missed_why,
        "hookups": day.hookups,
        "fuel_left": day.pool,
        "missing_inputs": missing_inputs,
        "force_incomplete": force_incomplete,
        "fillstand": fillstand,
        "pits": pits,
        "slowed_by": slowed_by,
        "hydrant_gpm": hydrant_gpm,
        "dispersal_gpm": dispersal_gpm,
        "available": available,
        "per_equipment": per_equipment,
    }


def all_plans(manual):
    plans = []
    for wait, staffing in itertools.product([False, True], STAFFINGS):
        for trucks_take in TRUCKS_TAKE:
            plans.append(
                {"order": "trucks_pick", "trucks_take": trucks_take, "wait_for_fuel": wait, "staffing": staffing}
            )
        for order in ["priority"] if manual else ORDERS:
            plans.append({"order": order, "trucks_take": None, "wait_for_fuel": wait, "staffing": staffing})
    return plans


def best_schedule(method, inputs):
    # Best = most loads fueled in 24 hours, then fewest truck refills, then fewest hookups, then earliest finish.
    best = None
    best_score = None
    for plan in all_plans(inputs["fueling_order"] == "manual"):
        schedule = build_schedule(method, plan, inputs)
        done_times = [
            visit["aircraft_done"]
            for visits in schedule["aircraft_visits"].values()
            for visit in visits
            if visit["aircraft_done"] <= DAY
        ]
        refills = sum(unit["refills"] for unit in schedule["units"])
        score = (-len(done_times), refills, schedule["hookups"], max(done_times, default=0), sum(done_times))
        if best_score is None or score < best_score:
            best = schedule
            best_score = score
    return best
