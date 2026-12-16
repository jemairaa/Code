"""Times are minutes from the start of the day. A load is one full fill of one aircraft."""

import math

DAY = 24 * 60

# FORCE kits are added in make_pieces, since a kit is four separate parts.
METHOD_EQUIPMENT = {
    "hydrant": ["R-12", "MH-2 with Y-adapter"],
    "trucks": ["R-9", "R-11"],
    "force": [],
    "all": ["R-9", "R-11", "R-12", "MH-2 with Y-adapter"],
}
HYDRANT_FED = ["R-12", "MH-2 with Y-adapter"]
FORCE_PARTS = ["Bladder", "R-18 pumping unit", "R-19 filter separator", "R-20 servicing platform"]

ORDERS = ["round", "quickest", "biggest", "grouped", "grouped_reverse"]
ASSIGNS = ["soonest", "fuel_first"]
STAFFINGS = ["most_aircraft", "fastest", "listed"]


def minutes(value):
    return value or 0


def round_half_up(value):
    # Python's round() rounds 0.5 to the even number.
    return math.floor(value + 0.5)


def gallons_text(gallons):
    return f"{gallons:,}"


def item_key(category, name):
    # Every FORCE part counts as one "FORCE kit" for compatibility.
    return "FORCE kit" if category and category.startswith("FORCE") else name


def cant_use(aircraft_types, aircraft_name, item):
    return item in aircraft_types.get(aircraft_name, {}).get("not_compatible", {})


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
            # Rough minutes to fuel it, used only to sort quickest first.
            pump_rate = (info.get("points") or 1) * (info.get("gpm_per_point") or 1)
            est_minutes = row["cool_down"] + (info.get("fuel_load") or 0) / pump_rate
            for i in range(row["quantity"]):
                loads.append(
                    {
                        "name": row["name"],
                        "tail": f"{row['name']} #{first_number + i}",
                        "cool_down": row["cool_down"],
                        "sortie": sortie,
                        "priority": row["priority"],
                        "est_minutes": est_minutes,
                    }
                )
    return loads


def blank_inputs(row):
    blanks = []

    def need(value, label):
        if value in (None, "", 0):
            blanks.append(label)

    if row["category"] == "Fillstands":
        need(row["gpm"], "GPM per unit")
        return blanks
    if row["category"] == "Hydrant" or row["name"] in ("Bladder", "R-19 filter separator"):
        return blanks

    need(row["gpm"], "GPM per unit")
    if row["name"] != "R-18 pumping unit":
        need(row["connections"], "connections per unit")
        need(row["connection_gpm"], "GPM per connection")
    is_tank_truck = row["category"] == "Truck / refueler" and row["name"] != "R-12"
    if is_tank_truck:
        need(row["capacity"], "capacity")
    if row["name"] == "R-18 pumping unit":
        return blanks

    times = row["times"]
    for key, label in [
        ("position", "position the equipment"),
        ("bond", "bond"),
        ("hookup", "hookup"),
        ("unhooking", "unhooking"),
        ("stow", "stow"),
    ]:
        if times.get(key) is None:
            blanks.append(label)
    if is_tank_truck:
        for key, label in [
            ("drive_to", "drive to the fillstand"),
            ("fillstand_hookup", "hookup at the fillstand"),
            ("fillstand_unhooking", "unhooking at the fillstand"),
        ]:
            if times.get(key) is None:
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
        t = piece["times"]
        trip = (
            minutes(t.get("drive_to"))
            + minutes(t.get("drive_back"))
            + minutes(t.get("fillstand_hookup"))
            + minutes(t.get("fillstand_unhooking"))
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


def make_pieces(method, rows):
    allowed = METHOD_EQUIPMENT[method]
    pieces = []
    missing_inputs = []

    for row in rows:
        if row["name"] not in allowed or row["units"] <= 0:
            continue
        blanks = blank_inputs(row)
        if blanks:
            missing_inputs.append(f"{row['name']}: {', '.join(blanks)}")
            continue
        for i in range(1, row["units"] + 1):
            pieces.append(
                {
                    **row,
                    "label": f"{row['name']} #{i}",
                    "is_truck": row["category"] == "Truck / refueler" and row["capacity"] > 0,
                    "hydrant_fed": row["name"] in HYDRANT_FED,
                    # A hose cart with a Y-adapter can fuel two aircraft at once (TO 00-25-172, 1.2.19),
                    # so it gets one lane per connection. Everything else fuels one aircraft at a time.
                    "lanes": row["connections"] if row["name"] == "MH-2 with Y-adapter" else 1,
                }
            )

    # A FORCE kit needs all four parts, so kits = the smallest count of any part.
    # The R-18 and R-20 together set the pump rate; the R-20 sets the connections and times.
    part_rows = [next((row for row in rows if row["name"] == name), None) for name in FORCE_PARTS]
    part_units = [row["units"] if row else 0 for row in part_rows]
    force_incomplete = any(units > 0 for units in part_units) and any(units == 0 for units in part_units)
    if method in ("force", "all"):
        r18, r20 = part_rows[1], part_rows[3]
        for row in (r18, r20):
            if row and row["units"] > 0 and blank_inputs(row):
                missing_inputs.append(f"{row['name']}: {', '.join(blank_inputs(row))}")
        kits = min(part_units)
        if kits > 0 and not blank_inputs(r18) and not blank_inputs(r20):
            for i in range(1, kits + 1):
                pieces.append(
                    {
                        **r20,
                        "name": "FORCE kit",
                        "category": "FORCE (brought in)",
                        "label": f"FORCE kit #{i}",
                        "gpm": min(r18["gpm"], r20["gpm"]),
                        "is_truck": False,
                        "hydrant_fed": False,
                        "lanes": 1,
                    }
                )

    return pieces, missing_inputs, force_incomplete


def refill_minutes(unit, fillstand):
    t = unit["times"]
    fill = math.ceil(unit["capacity"] / fillstand["gpm"]) if fillstand else 0
    return (
        minutes(t.get("drive_to"))
        + minutes(t.get("fillstand_hookup"))
        + fill
        + minutes(t.get("fillstand_unhooking"))
        + minutes(t.get("drive_back"))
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
        t = unit["times"]
        amount = min(unit["capacity"] - unit["fuel"], self.pool)
        self.pool -= amount
        segs.append(["refill", minutes(t.get("drive_to")), "Drive to the fillstand"])
        segs.append(["refill", minutes(t.get("fillstand_hookup")), "Hookup at the fillstand"])
        segs.append(["fill", max(1, math.ceil(amount / self.fillstand["gpm"])), f"Fill {gallons_text(amount)} gal"])
        segs.append(["refill", minutes(t.get("fillstand_unhooking")), "Unhooking at the fillstand"])
        segs.append(["refill", minutes(t.get("drive_back")), "Drive back"])
        unit["fuel"] += amount
        unit["refills"] += 1

    def needs_refill_first(self, unit, fuel_load):
        # A truck that can hold the whole load refills first if it doesn't have enough. An empty truck always refills.
        if not unit["is_truck"] or not self.can_refill():
            return False
        return unit["fuel"] == 0 or (unit["capacity"] >= fuel_load and unit["fuel"] < fuel_load)

    def fueling_start(self, unit, fuel_load, ready):
        refill_time = refill_minutes(unit, self.fillstand) if self.needs_refill_first(unit, fuel_load) else 0
        return max(unit["clock"] + refill_time, ready)

    def has_fuel_for(self, unit, fuel_load):
        # Every load is a full fill, so the fuel for all of it has to be there.
        if unit["is_truck"]:
            return unit["fuel"] + (self.pool if self.fillstand else 0) >= fuel_load
        return self.pool >= fuel_load

    def miss(self, tail, ready, why):
        self.aircraft_missed[tail] = ready
        self.missed_why[tail] = why

    def count_hookups(self, segs):
        self.hookups += len([seg for seg in segs if seg[0] == "hookup"])

    def first_steps(self, unit, cool_down):
        t = unit["times"]
        segs = []
        if cool_down:
            segs.append(["cool-down", cool_down, "Cool down"])
        segs.append(["positioning", minutes(t.get("position")), "Position the equipment"])
        segs.append(["bond", minutes(t.get("bond")), "Bond"])
        segs.append(["hookup", minutes(t.get("hookup")), "Hookup"])
        return segs

    def estimate_done(self, unit, info, ready, cool_down):
        t = unit["times"]
        start = self.fueling_start(unit, info["fuel_load"], ready)
        points_used = 1 if unit["lanes"] > 1 else min(unit["connections"] or 1, info["points"])
        # The aircraft only takes fuel through the receptacles a hose is connected to.
        gpm = min(unit["lane_gpm"], points_used * unit["connection_gpm"], points_used * info["gpm_per_point"])
        done = (
            start
            + cool_down
            + minutes(t.get("position"))
            + minutes(t.get("bond"))
            + minutes(t.get("hookup"))
            + math.ceil(info["fuel_load"] / gpm)
            + minutes(t.get("unhooking"))
            + minutes(t.get("stow"))
        )
        if unit["is_truck"] and unit["capacity"] < info["fuel_load"]:
            fuel_at_start = unit["capacity"] if self.needs_refill_first(unit, info["fuel_load"]) else unit["fuel"]
            mid_refills = math.ceil(max(0, info["fuel_load"] - fuel_at_start) / unit["capacity"])
            done += mid_refills * (
                minutes(t.get("unhooking")) + refill_minutes(unit, self.fillstand) + minutes(t.get("hookup"))
            )
        return start, done, gpm

    def fuel(self, load):
        tail = load["tail"]
        info = self.aircraft_types.get(load["name"])
        self.aircraft_visits.setdefault(tail, [])
        if tail in self.aircraft_missed:
            return
        ready = self.aircraft_ready.get(tail, 0)
        if not info or not info.get("fuel_load"):
            self.miss(tail, ready, "No fuel per load in the aircraft data")
            return

        fits = [
            unit
            for unit in self.running
            if not cant_use(self.aircraft_types, load["name"], item_key(unit["category"], unit["name"]))
        ]
        if not fits:
            self.miss(tail, ready, "No staffed equipment that can fuel it")
            return
        usable = [unit for unit in fits if self.has_fuel_for(unit, info["fuel_load"])]
        if not usable:
            if self.fillstand or not any(unit["is_truck"] for unit in fits):
                self.miss(tail, ready, "Fuel on hand is used up")
            else:
                self.miss(tail, ready, "Trucks are empty and there is no fillstand to refill them")
            return

        # "soonest" takes whatever can start first. "fuel_first" prefers a truck that already has enough fuel.
        def rank(unit):
            penalty = (
                1 if self.plan["assign"] == "fuel_first" and self.needs_refill_first(unit, info["fuel_load"]) else 0
            )
            return penalty, self.fueling_start(unit, info["fuel_load"], ready)

        unit = min(usable, key=rank)
        start, single_done, gpm = self.estimate_done(unit, info, ready, load["cool_down"])
        if start >= DAY:
            self.miss(tail, ready, "No staffed equipment free before the end of the day")
            return

        if info["points"] > 1 and self.fuel_with_two_r11s(load, info, ready, usable, single_done):
            return

        pre_start = unit["clock"]
        pre_segs = []
        if self.needs_refill_first(unit, info["fuel_load"]):
            self.refill(unit, pre_segs)
        t = unit["times"]
        segs = self.first_steps(unit, load["cool_down"])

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
                segs.append(["unhooking", minutes(t.get("unhooking")), "Unhooking"])
                self.refill(unit, segs)
                segs.append(["hookup", minutes(t.get("hookup")), "Hookup"])
        segs.append(["unhooking", minutes(t.get("unhooking")), "Unhooking"])
        segs.append(["stow", minutes(t.get("stow")), "Stow"])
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
        }
        unit["visits"].append(visit)
        self.aircraft_visits[tail].append(visit)
        unit["clock"] = done
        self.aircraft_ready[tail] = done

    def fuel_with_two_r11s(self, load, info, ready, usable, single_done):
        # TO 00-25-172 4.3.1: R-11s may multiple source refuel an aircraft with more than one single point
        # receptacle. Two are used only when that finishes more than a hookup sooner.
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
        t = r11s[0]["times"]
        trip = max(refill_minutes(unit, self.fillstand) for unit in r11s)
        rounds = math.ceil(info["fuel_load"] / (r11s[0]["capacity"] + r11s[1]["capacity"]))
        pair_done = (
            pair_start
            + load["cool_down"]
            + minutes(t.get("position"))
            + minutes(t.get("bond"))
            + minutes(t.get("hookup"))
            + math.ceil(info["fuel_load"] / combined)
            + (rounds - 1) * (minutes(t.get("unhooking")) + trip + minutes(t.get("hookup")))
            + minutes(t.get("unhooking"))
            + minutes(t.get("stow"))
        )
        if single_done - pair_done <= minutes(t.get("hookup")) or pair_start >= DAY:
            return False

        trucks = []
        for unit in r11s:
            pre_start = unit["clock"]
            pre_segs = []
            if self.needs_refill_first(unit, info["fuel_load"]):
                self.refill(unit, pre_segs)
            trucks.append(
                {
                    "unit": unit,
                    "pre_start": pre_start,
                    "pre_segs": pre_segs,
                    "segs": self.first_steps(unit, load["cool_down"]),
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
            }
            truck["unit"]["visits"].append(visit)
            truck["unit"]["clock"] = done
            first_visit = first_visit or visit
        self.aircraft_visits[load["tail"]].append(first_visit)
        self.aircraft_ready[load["tail"]] = done
        return True


def build_schedule(method, plan, inputs):
    rows = inputs["equipment"]
    airfield = inputs["airfield"]
    aircraft_types = inputs["aircraft_types"]
    loads = loads_in_order(inputs["aircraft"], aircraft_types)

    fillstand = next(
        (row for row in rows if row["category"] == "Fillstands" and row["units"] > 0 and row["gpm"] > 0), None
    )
    pits = sum(row["units"] for row in rows if row["name"] == "Hydrant pit")
    pieces, missing_inputs, force_incomplete = make_pieces(method, rows)

    # Only as many pieces run as the people entered can staff, the same crew all day.
    per_equipment = inputs["per_equipment"] or 1
    available = sum(inputs["people"].values())
    staffable = available // per_equipment
    load_types = list(dict.fromkeys(load["name"] for load in loads))
    for piece in pieces:
        piece["staffed"] = False
    for piece in staffing_order(pieces, plan["staffing"], load_types, aircraft_types)[:staffable]:
        piece["staffed"] = True

    # Hydrant equipment needs a free hydrant pit. Staffed pieces beyond the number of pits don't run.
    pits_left = pits
    for piece in pieces:
        piece["no_pit"] = False
        if piece["hydrant_fed"] and piece["staffed"]:
            if pits_left > 0:
                pits_left -= 1
            else:
                piece["no_pit"] = True

    # Hydrant equipment together can't pump faster than the airfield's dispersal rate, so it's slowed to fit.
    hydrant_gpm = sum(
        piece["gpm"] for piece in pieces if piece["hydrant_fed"] and piece["staffed"] and not piece["no_pit"]
    )
    dispersal_gpm = airfield["dispersal_gph"] / 60 if airfield else math.inf
    slowed_by = dispersal_gpm / hydrant_gpm if hydrant_gpm > dispersal_gpm else 1

    # A Y-adapter hose cart gets one unit per hose. Its GPM is split evenly between them until the real rule is in.
    units = []
    for piece in pieces:
        effective_gpm = piece["gpm"] * slowed_by if piece["hydrant_fed"] else piece["gpm"]
        for lane in range(1, piece["lanes"] + 1):
            not_running = ""
            if not piece["staffed"]:
                not_running = "Not staffed"
            elif piece["no_pit"]:
                not_running = "No hydrant pit free"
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
                    "staffed": piece["staffed"] and not piece["no_pit"],
                    "not_running": not_running,
                }
            )

    day = FuelingDay(units, fillstand, inputs["fuel_on_hand"], aircraft_types, plan)
    for load in order_loads(loads, plan["order"], aircraft_types):
        day.fuel(load)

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


def best_schedule(method, inputs):
    # Best = most loads fueled in 24 hours, then fewest truck refills, then fewest hookups, then earliest finish.
    orders = ["priority"] if inputs["fueling_order"] == "manual" else ORDERS
    best = None
    best_score = None
    for order in orders:
        for assign in ASSIGNS:
            for staffing in STAFFINGS:
                schedule = build_schedule(method, {"order": order, "assign": assign, "staffing": staffing}, inputs)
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
