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
  sample_data.sql   made-up sample rows for trying it out
  test_planner.py   two tests using the tanker example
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
  StepBox.jsx, Tooltip.jsx, useWidth.js, api.js, format.js, reference.js, fueling.css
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
`aircraft_info_fuels` (with its columns). Change the others in `queries.py` to match ATHENA. Load `sample_data.sql` only into a test database.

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

- It builds 30 plans: 5 load orders (round, quickest, biggest, grouped, grouped reverse) × 2 ways to pick a
  truck (soonest free, or one that already has enough fuel) × 3 ways to crew equipment when short on people
  (equipment the most aircraft can use, fastest, or as listed).
- It keeps the plan with the most loads fueled in 24 hours, then the fewest truck refills, then the fewest
  hookups, then the earliest finish.
- Trucks start full. A truck that can hold a whole load refills first if it doesn't have enough for it.
- Two R-11s fuel an aircraft with more than one single point receptacle (TO 00-25-172 4.3.1) when that finishes
  more than a hookup sooner.

## Planned, not built yet

- Trucks choose their next aircraft when they come free, from the aircraft ready then:
  - **Best fuel fit** (aimed at fewest refills): a part-full truck takes the biggest aircraft it can fill with
    what it has; a full truck takes the biggest one waiting.
  - **Quickest**: the aircraft that will take the least time.
- Drop the grouped and grouped reverse orders. They follow the aircraft table's row order and never gave the
  best plan on their own. Keep round and biggest only if they still beat the new orders.
- Open questions: when nothing ready fits a part-full truck, refill now or wait? Do aircraft bigger than any
  truck (KC-135R, C-17) go to a full truck as "the biggest waiting"?
- Multiple source refueling per TO 00-25-172 4.3.1, beyond two R-11s.
- Hooking up two hoses at once only when there are enough people.

## Known limits

- An aircraft's next load starts as soon as its last fueling ends; time away on the sortie isn't counted.
- The number of fillstands isn't used, only fillstand GPM, so trucks never wait in line to refill.
- Moving between aircraft takes no time yet.
- The truck refills check counts refills for a load that finishes after 24:00.
- `aircraft_info_fuels` has no fuel type, so aircraft aren't checked against the airfield's fuel.
- `multipoint_r11_exception` isn't read yet.
- A Y-adapter hose cart splits its GPM evenly between its two hoses until the real rule is in.

## Check it works

`pytest backend/test_planner.py` should pass. Then on the page, pick Sample Air Base East, add 6 KC-135R
(2 sorties, 25 min cool down) and 8 F-16 (3 sorties, 15 min), set the truck times to position 4, unhooking 4,
stow 2, drive to the fillstand 8, and enter 10 of each person. The fuel truck tab should read "Yes, 36 of 36,
last one done at 13:47".
