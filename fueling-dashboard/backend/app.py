from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import queries
from checks import evaluate_all

app = FastAPI()


class AircraftRow(BaseModel):
    name: str
    quantity: int = 0
    sorties: int = 0
    sortie_minutes: int = 60
    # One list per aircraft in the row, one length per sortie. Blank means use sortie_minutes.
    sortie_lengths: list[list[int | None]] | None = None
    cool_down: int = 0
    priority: int | None = None


class EquipmentRow(BaseModel):
    category: str
    name: str
    units: int = 0
    connections: int = 0
    gpm: float = 0
    connection_gpm: float = 0
    capacity: int = 0
    times: dict[str, int | None] = {}


class PlanRequest(BaseModel):
    icao: str | None = None
    aircraft: list[AircraftRow]
    equipment: list[EquipmentRow]
    people: dict[str, int]
    per_equipment: int = 3
    fueling_order: str = "auto"


@app.get("/api/fueling/airfields")
def list_airfields():
    return queries.airfield_list()


@app.get("/api/fueling/airfields/{icao}")
def airfield_details(icao: str):
    airfield = queries.airfield(icao)
    if airfield is None:
        raise HTTPException(status_code=404, detail="Airfield not found")
    return {"airfield": airfield, "equipment": queries.airfield_equipment(icao)}


@app.get("/api/fueling/aircraft-types")
def aircraft_types():
    return queries.aircraft_types()


@app.post("/api/fueling/plan")
def plan(request: PlanRequest):
    airfield = queries.airfield(request.icao) if request.icao else None
    equipment = [row.model_dump() for row in request.equipment]
    for row in equipment:
        # A blank "drive back" means the same as "drive to the fillstand".
        if row["times"].get("drive_back") is None:
            row["times"]["drive_back"] = row["times"].get("drive_to")

    # A blank priority sorts after every number the user entered.
    inputs = {
        "airfield": airfield,
        "fuel_on_hand": airfield["fuel_on_hand"] if airfield else None,
        "aircraft_types": queries.aircraft_types(),
        "aircraft": [{**row.model_dump(), "priority": row.priority or 99} for row in request.aircraft],
        "equipment": equipment,
        "people": request.people,
        "per_equipment": request.per_equipment,
        "fueling_order": request.fueling_order,
    }
    return evaluate_all(inputs)
