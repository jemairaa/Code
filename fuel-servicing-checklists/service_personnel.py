"""People needed for each chapter of the CL-4 and CL-5 extracts, and a grid of services against personnel.

    python service_personnel.py CL-4_extract.xlsx CL-5_extract.xlsx Services_personnel.xlsx

Needs: pip install pandas openpyxl
"""

import re
import sys

import pandas as pd
from openpyxl.styles import Alignment, Font

cl4_path, cl5_path, output_path = sys.argv[1], sys.argv[2], sys.argv[3]
CL4, CL5 = "TO 00-25-172CL-4", "TO 00-25-172CL-5"
# Left out of the services grid, as in the CL-4 extract.
EMERGENCY_SERVICES = {"Fire department", "Base Fire Chief"}

# A sentence that states the size of the team: "Refueling team will consist of a minimum of seven (7) personnel."
TEAM_SIZE = re.compile(r"will consist of (?:a minimum of )?(\w+) (?:\(\d+\) )?(?:team members|personnel)")
NUMBER_WORDS = {"three": 3, "seven": 7}

# People the checklists name who are not counted: outside parties, the aircraft's own crew and passengers, and
# general terms such as "all personnel".
NOT_COUNTED = EMERGENCY_SERVICES | {
    "Fuels Control Center (FCC)", "Fuels Service Center (FSC)", "Fuel Service Center (FSC)", "Operations expediter",
    "Maintenance personnel", "Pilot", "Aircrew", "Aircraft crew", "Passengers", "Patients", "NAOC personnel",
    "Personnel on board", "Hot refueling specialists", "Qualified personnel", "Nonessential personnel", "All personnel",
    "Fuel servicing team", "Refueling/defueling team",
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
    for paragraph, sentence in zip(rows["Paragraph"], rows["Sentence"]):
        found = TEAM_SIZE.search(sentence)
        if found:
            number = found.group(1)
            return (int(number) if number.isdigit() else NUMBER_WORDS[number]), f'"{sentence}" ({paragraph})'
    return None, ""


people, grid = [], []
for checklist, path in [(CL4, cl4_path), (CL5, cl5_path)]:
    sentences = pd.read_excel(path, dtype=str).fillna("")
    chapters = sentences["Section title"].str.split(":").str[0]
    for chapter, rows in sentences.groupby(chapters, sort=False):
        roles = crew_roles(checklist, chapter, rows)
        size, stated = stated_team_size(rows)
        people.append({
            "Checklist": checklist,
            "Service": rows["Servicing Type"].mode()[0],
            "Chapter": chapter,
            # A team size stated in the chapter is used; otherwise the crew roles the chapter names are counted.
            "People": size or len(roles),
            "Roles named": "; ".join(roles),
            "Stated in the checklist": stated,
        })

    for service, rows in sentences.groupby("Servicing Type", sort=False):
        listed = set()
        for cell in rows["Personnel"]:
            listed.update(title for title in cell.split("; ") if title and title not in EMERGENCY_SERVICES)
        grid.append({"Service": service, "Checklist": checklist, **{title: "X" for title in listed}})

people = pd.DataFrame(people)
grid = pd.DataFrame(grid).fillna("")
# The people listed for the most services come first.
titles = sorted(grid.columns[2:], key=lambda title: (-(grid[title] == "X").sum(), title))
grid = grid[["Service", "Checklist"] + titles].sort_values(["Service", "Checklist"])

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    people.to_excel(writer, sheet_name="People", index=False, freeze_panes=(1, 0))
    grid.to_excel(writer, sheet_name="Services", index=False, freeze_panes=(1, 2))
    for sheet in writer.sheets.values():
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = Font(bold=True)

    sheet = writer.sheets["People"]
    for letter, width in {"A": 18, "B": 40, "C": 70, "E": 70, "F": 80}.items():
        sheet.column_dimensions[letter].width = width

    sheet = writer.sheets["Services"]
    sheet.column_dimensions["A"].width = 40
    sheet.column_dimensions["B"].width = 18
    # The role names are long, so they are turned on their side to keep the columns narrow.
    sheet.row_dimensions[1].height = 230
    for column in sheet.iter_cols(min_col=3):
        sheet.column_dimensions[column[0].column_letter].width = 5
        column[0].alignment = Alignment(text_rotation=90, horizontal="center")
        for cell in column[1:]:
            cell.alignment = Alignment(horizontal="center")

print(f"{len(people)} chapters written to {output_path}")
