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

The table and column names in `schema.sql` are placeholders, except `fuel_airfield_points`. Change them in
`queries.py` to match ATHENA. Load `sample_data.sql` only into a test database.

Frontend: copy `frontend/src/fueling` into the React app, render `<FuelingDashboard />` on the Fuels tab, and
send `/api` requests to the FastAPI server (for example, a Vite `server.proxy` entry for `/api`).

## Check it works

`pytest backend/test_planner.py` should pass. Then on the page, pick Sample Air Base East, add 6 KC-135R
(2 sorties, 25 min cool down) and 8 F-16 (3 sorties, 15 min), set the truck times to position 4, unhooking 4,
stow 2, drive to the fillstand 8, and enter 10 of each person. The fuel truck tab should read "Yes, 36 of 36,
last one done at 13:47".
