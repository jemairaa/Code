"""People needed for each service in the CL-4 and CL-5 extracts, as one flat table.

    python service_personnel.py CL-4_extract.xlsx CL-5_extract.xlsx Services_personnel.xlsx

Needs: pip install pandas openpyxl
"""

import re
import sys

import pandas as pd
from openpyxl.styles import Font

cl4_path, cl5_path, output_path = sys.argv[1], sys.argv[2], sys.argv[3]
CL4, CL5 = "TO 00-25-172CL-4", "TO 00-25-172CL-5"

# A sentence that states the size of the team: "Refueling team will consist of a minimum of seven (7) personnel."
TEAM_SIZE = re.compile(r"will consist of (?:a minimum of )?(\w+) (?:\(\d+\) )?(?:team members|personnel)")
NUMBER_WORDS = {"three": 3, "seven": 7}
# Equipment numbers as the checklists print them: "R-11", "R9".
R_NUMBER = re.compile(r"\bR-?(\d+)")
# Hot refueling chapters written for particular aircraft, from the chapter titles.
AIRCRAFT = [("E-?4-?B", "E-4B"), ("HELICOPTER", "helicopters")]

# People the checklists name who are not counted: outside parties, the aircraft's own crew and passengers, and
# general terms such as "all personnel".
NOT_COUNTED = {
    "Fire department", "Base Fire Chief", "Fuels Control Center (FCC)", "Fuels Service Center (FSC)",
    "Fuel Service Center (FSC)", "Operations expediter", "Maintenance personnel", "Pilot", "Aircrew", "Aircraft crew",
    "Passengers", "Patients", "NAOC personnel", "Personnel on board", "Hot refueling specialists", "Qualified personnel",
    "Nonessential personnel", "All personnel", "Fuel servicing team", "Refueling/defueling team",
}
# The count assumes everything is working as it should, so a person named only for when equipment is not working is
# left out. CL-5 8.2: "Units with a non-operational high level shutoff system ... a person must be placed on top".
NOT_COUNTED.add("Person on top of the unit")
# Titles counted as one person. Take a title out of a list to count it on its own.
SAME_PERSON = {}
for title in ['Fuels specialist "2F0X1"', "Fuels specialist", "Fuel servicing equipment operator", "Refueling unit operator",
              "Refueling operator", "FORCE operator", "Fuels personnel", 'Hydrant Servicing Vehicle operator "2F0X1"']:
    SAME_PERSON[title] = "Fuels operator"
for title in ["Aircraft servicing supervisor", "Servicing supervisor", "Refueling supervisor", "Aircraft refueling supervisor",
              "Servicing Supervisor (CSS)", "Aircraft Turnaround Supervisor (ATS)", "Supervisor"]:
    SAME_PERSON[title] = "Supervisor"
for title in ["Crew member", "Aircraft servicing crew", "Concurrent servicing crew"]:
    SAME_PERSON[title] = "Servicing crew member"
# CL-5 4.1: "The 2F0X1 acts as a safety observer during movement of the high-lift."
SAME_PERSON["Safety observer"] = "Fuels operator"
FORCE_OPERATORS = {"R-18 Pumping Unit operator", "R-20 Servicing Platform operator"}


def crew_roles(checklist, chapter, rows):
    roles = []
    for cell in rows["Personnel"]:
        for title in cell.split("; "):
            role = SAME_PERSON.get(title, title)
            # In CL-5 chapter 8 the operator in charge is told to check on "the refueling unit operator", so there
            # the title is a second person and keeps its own name.
            if checklist == CL5 and chapter.startswith("8 ") and title == "Refueling unit operator":
                role = title
            if title and title not in NOT_COUNTED and role not in roles:
                roles.append(role)
    if FORCE_OPERATORS & set(roles):
        # With FORCE the fuels operators are named by position, so the general title adds no one.
        roles.remove("Fuels operator")
    return roles


def stated_team_size(rows):
    for sentence in rows["Sentence"]:
        found = TEAM_SIZE.search(sentence)
        if found:
            number = found.group(1)
            return int(number) if number.isdigit() else NUMBER_WORDS[number]
    return None


def equipment_named(checklist, chapter, rows):
    if checklist == CL5:
        # The whole checklist is written for one vehicle: "Aircraft Fuel Servicing with the R-12 Hydrant Servicing Vehicle".
        return "R-12"
    numbers = {int(number) for number in R_NUMBER.findall(chapter + " " + " ".join(rows["Sentence"]))}
    named = ", ".join(f"R-{number}" for number in sorted(numbers))
    if "(FORCE)" in chapter:
        return f"FORCE ({named})"
    return named or "Not named"


table = []
for checklist, path in [(CL4, cl4_path), (CL5, cl5_path)]:
    sentences = pd.read_excel(path, dtype=str).fillna("")
    # CL-5 chapters 2 to 4 are setup shared by every service, not a service of their own.
    sentences = sentences[sentences["Servicing Type"] != "General"]
    chapters = sentences["Section title"].str.split(":").str[0]
    for chapter, rows in sentences.groupby(chapters, sort=False):
        service = rows["Servicing Type"].mode()[0]
        for wording, aircraft in AIRCRAFT:
            if service == "Hot refueling" and re.search(wording, chapter):
                service = f"{service}, {aircraft}"
        size = stated_team_size(rows)
        table.append({
            "Service": service,
            "File": checklist,
            "Equipment": equipment_named(checklist, chapter, rows),
            # A team size stated in the chapter is used; otherwise the crew roles the chapter names are counted.
            "People": size or len(crew_roles(checklist, chapter, rows)),
            "Stated in TO": "Yes" if size else "No",
        })

table = pd.DataFrame(table).sort_values(["Service", "File", "Equipment"])

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    table.to_excel(writer, sheet_name="Personnel", index=False, freeze_panes=(1, 0))
    sheet = writer.sheets["Personnel"]
    sheet.auto_filter.ref = sheet.dimensions
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for letter, width in {"A": 30, "B": 20, "C": 26, "D": 10, "E": 14}.items():
        sheet.column_dimensions[letter].width = width

print(f"{len(table)} rows written to {output_path}")
