# Fuels tab: fueling dashboard

Answers "Can this airfield fuel N aircraft loads in 24 hours?" for each fueling method, and shows the plan
on a timeline and a map.

## Files

```
backend/
  app.py            FastAPI endpoints
  queries.py        every PostgreSQL query (the only file that touches the database)
  planner.py        builds the day's fueling schedule and picks the best plan
  checks.py         turns a schedule into the Yes/No answer and the checks
  schema.sql        the tables and columns queries.py expects
  sample_data.sql   synthetic sample rows for trying it out
  test_planner.py   planner tests on sample numbers
frontend/src/fueling/
  FuelingDashboard.jsx   the page: holds the inputs, asks the API for the plan
  AirfieldStep.jsx, AircraftStep.jsx, EquipmentStep.jsx, PersonnelStep.jsx   the four input steps
  AnswerBox.jsx, MethodTabs.jsx    the answer and one tab per method
  Timeline.jsx      24-hour timeline (by aircraft or by equipment)
  MovingView.jsx    "How everything is moving": play, step, follow, running log
  MovingMap.jsx     the map itself
  FollowBox.jsx     the steps of the aircraft or equipment being followed
  movingSteps.js    the math behind the map (timed steps, layout, what's happening at a minute)
  equipment.js      equipment totals and which aircraft can't use what (shared by the input steps)
  plan.js           groups the API's fuelings by aircraft or by equipment
  SortieLengths.jsx the grid of sortie lengths, one box per aircraft and per sortie
  icons.jsx         filled icons for aircraft types, equipment and steps, plus the key
  StepBox.jsx, Tooltip.jsx, useWidth.js, api.js, format.js, reference.js, fueling.css
mock/
  fem-airfield-feasibility.html   the same page as one file with sample data, no backend needed
```

## Run it

Backend:

```
cd backend
pip install -r requirements.txt
export DATABASE_URL=postgresql://user@host/dbname
uvicorn app:app --reload
```

The table and column names in `schema.sql` are placeholders, except `fuel_airfield_points` and
`aircraft_info_fuels` (with its columns). Change the others in `queries.py` to match ATHENA. Load
`sample_data.sql` only into a test database.

Frontend: copy `frontend/src/fueling` into the React app, render `<FuelingDashboard />` on the Fuels tab, and
send `/api` requests to the FastAPI server (for example, a Vite `server.proxy` entry for `/api`).

## How the plan is picked

PM direction (Dec 2026):

- Two modes. **Automatic** is the main one: the planner picks the order. **By priority** lets the user force the
  order with a number per aircraft type. The order is never alphabetical.
- Automatic optimizes for the fewest tank truck refills, then does the quickest fuelings first.
- Personnel go where they get aircraft in the air soonest.
- Fewer hose hookups is better: a hookup takes about 10 minutes, longer than pumping an F-16 (about 4 minutes)
  or a C-130 (about 12). The exception is the KC-135R, which takes about an hour through one receptacle.
- If the requested loads can't all be fueled in 24 hours, the dashboard flags it and the user decides the course
  of action.

How the planner does that now (`planner.py`, `best_schedule`):

- The first equipment to come free picks its next aircraft.
- Aircraft with fewer equipment options go first, and the equipment they need is left for them.
- A truck picks the aircraft that causes the fewest trips to the fillstand. A truck that can hold the whole load
  refills first if it doesn't have enough: one trip and one hookup, instead of pumping what it has and refilling
  partway (one trip and two hookups).
- For an aircraft bigger than a truck, two R-11s are used if that's faster (TO 00-25-172 4.3.1). For other
  aircraft with more than one single point receptacle, two R-11s are used only when that finishes more than a
  hookup sooner.
- Neither of these always wins, so each is tried both ways: trucks take the biggest aircraft first or the quickest
  first, and aircraft wait for a truck that needs fewer refills or take the first one free.
- The older fixed orders (round, quickest, biggest, grouped, grouped reverse; your priority numbers in manual
  mode) are tried too, so the result is never worse than before.
- Among aircraft ready at the same time, the one with fewer loads done goes first.
- Each of those runs with 3 ways to crew equipment when short on people (equipment the most aircraft can use,
  fastest, or as listed): 42 plans in all, 18 in manual mode.
- It keeps the plan with the most loads fueled in 24 hours, then the fewest truck refills, then the fewest
  hookups, then the earliest finish.

## Planned, not built yet

- Multiple source refueling per TO 00-25-172 4.3.1, beyond two R-11s.
- Hooking up two hoses at once only when there are enough people.

## Airfield fuel dispensing method

The airfield's `fuel_dispensing_method` (in ATHENA, from `airfield_info_airfield`) decides what can be used:

- **hydrants**: everything.
- **fuel truck**: fuel servicing vehicles and FORCE can be brought in, but not a hydrant. Hydrant pits, R-12s and hose
  carts can't be picked in the equipment step, a note says why, and the planner leaves them out.
- **manual (over-wing delivery from drums)**, **no capablity**, **unknown**: a warning, and nothing is planned.
- Blank: no limit, as before.

`queries.py` still reads the sample `airfields` table. Point it at `airfield_info_airfield` once its table name
and key column are confirmed.

## Known limits

- Between loads the aircraft flies its sortie (sortie length, 60 minutes unless changed), lands and cools down.
  Each row's "Set each aircraft and sortie" opens one box per aircraft and per sortie; a blank box uses the row's
  length. That's the aircraft's time, so it doesn't tie up the equipment. The first load of the day comes before any flying.
- Work goes on until 24:00 and stops there. A fueling still going at 24:00 is cut off, so that load and the
  aircraft's later loads are not fueled. Steps, refills, hookups and fuel pumped before 24:00 still count.
- Hydrant equipment without a free hydrant pit gets no crew, so that crew goes to the next piece of equipment.
- FORCE pumps at the lowest max GPM of its four parts (bladder, R-18, R-19, R-20).
- R-12s and hose carts pump no faster than the hydrant pit's max GPM, since each takes its fuel from one pit.
- "Hydrant pit" and "Type III hydrant" rows both count as hydrant pits.
- C-300, Ground fuel truck and R-13 (C-303) carry ground fuel only. The Equipment step lists them under "Ground fuel
  only" and the plan doesn't use them. Other equipment the plan doesn't know, such as pumps, is listed under "not
  used by the plan yet".
- The number of fillstands isn't used, only fillstand GPM, so trucks never wait in line to refill.
- Equipment starts the day at its fillstand (trucks) or in the parking area (everything else). "Drive to the
  first aircraft" and "Move to the next aircraft" are times entered per category. Blank takes no time. After a
  refill, "Drive back" brings the truck to the aircraft, so no move time is added.
- The Fuel check counts fuel on hand plus the fuel in staffed trucks only. A truck nobody drives can't deliver its
  fuel, and hydrant equipment can't use truck fuel at all.
- With fewer crews than equipment, the Personnel check is a warning only when some loads aren't fueled.
- The Equipment step no longer shows connections per unit or max GPM per connection. The values from
  `fuel_airfield_points` are still sent to the planner, so equipment added by hand has none.
- `mock/fem-airfield-feasibility.html` still shows the old Equipment step. Its plan matches the backend's.
- `aircraft_info_fuels` has no fuel type, so aircraft aren't checked against the airfield's fuel.
- `multipoint_r11_exception` isn't read yet.
- A hose cart with a Y-adapter splits its GPM evenly between its two hoses. That split is an assumption until it is
  confirmed.

## Check it works

`pytest backend/test_planner.py` should pass. Then on the page, pick Sample Air Base East, add 6 KC-135R
(2 sorties, 25 min cool down) and 8 F-16 (3 sorties, 15 min), set the truck times to position 4, unhooking 4,
stow 2, drive to the fillstand 8, hookup at the fillstand 5, and enter 10 of each person. The fuel truck tab should
read "Yes, 36 of 36 loads fueled" with the last load completed at 13:04.
