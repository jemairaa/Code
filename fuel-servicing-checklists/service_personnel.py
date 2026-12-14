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

# Job codes (Air Force Specialty Codes) as (file, code, role as the checklist prints it, wording that finds it in a chapter).
# CL-4 prints a code beside the role in the chapter itself. CL-5 prints its codes once, in the chapter 3 team list
# ("Hydrant Servicing Vehicle Operator (2F0X1)"), so a CL-5 chapter gets a code when it names that same role.
CODES = [
    (CL4, "2F0X1", "fuels specialist", r"2F0X1 fuels specialist"),
    (CL4, "2F0X1", "vehicle operator", r"vehicle operator \(2F0X1\)"),
    (CL4, "2F0X1", "refueling operators", r"refueling operators \(2F0X1\)"),
    # CL-4 chapter 2 prints the code with no role: "available 2F0X1 (or civilian equivalent)".
    (CL4, "2F0X1", "", r"available 2F0X1"),
    (CL4, "2A3X3", "Refueling Supervisor", r"Refueling Supervisor \(2A3X3\)"),
    (CL4, "2AXXX", "Aircraft Turnaround Supervisor", r"Aircraft Turnaround Supervisor \(2AXXX\)"),
    (CL5, "2F0X1", "Hydrant Servicing Vehicle Operator", r"Hydrant Servicing Vehicle (\(HSV\) )?Operator|HSV Operator"),
    (CL5, "2A5X1 or other authorized AFSC", "Aircraft Servicing Supervisor", r"Aircraft Servicing Supervisor"),
    (CL5, "2A5X1 or other authorized AFSC", "Aircraft Servicing Crew", r"Aircraft Servicing (Supervisor/)?Crew"),
]

# Sentences that say who a chapter is written for and what they must hold, as (file, wording that finds the sentence,
# who with the job code if the sentence prints one, the requirement as worded). The first one found in a chapter is used,
# so the general "qualified personnel" comes last.
AS_DIRECTED = "in accordance with TO 00-25-172 and MAJCOM directives"
CERTIFICATIONS = [
    (CL4, r"2F0X1 fuels specialist who is certified to hot refuel aircraft", "2F0X1 (fuels specialist)",
     f"certified to hot refuel aircraft {AS_DIRECTED}"),
    (CL4, r"2F0X1 fuels specialist who is certified to perform hot Integrated Combat Turnarounds", "2F0X1 (fuels specialist)",
     f"certified to perform hot Integrated Combat Turnarounds (ICT) {AS_DIRECTED}"),
    (CL4, r"CSO-qualified fuels specialists", "none printed (fuels specialists)", "CSO-qualified"),
    (CL4, r"Qualified E4-B hot refueling specialists", "none printed (E4-B hot refueling specialists)", "Qualified"),
    (CL5, r"Qualified E-4B hot refueling fuel specialists", "none printed (E-4B hot refueling fuel specialists)", "Qualified"),
    (CL5, r"qualified fuels specialists who are thoroughly knowledgeable in ICT procedures", "none printed (fuels specialists)",
     "qualified and thoroughly knowledgeable in ICT procedures"),
    (CL4, r"for use by qualified personnel", "none printed (qualified personnel)", "for use by qualified personnel"),
    (CL5, r"for use by qualified personnel", "none printed (qualified personnel)", "for use by qualified personnel"),
]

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


def codes_named(checklist, rows):
    text = " ".join(rows["Sentence"])
    roles_by_code = {}
    for file, code, role, wording in CODES:
        if file == checklist and re.search(wording, text, re.IGNORECASE):
            roles_by_code.setdefault(code, [])
            if role:
                roles_by_code[code].append(role)
    # The code first, then the roles it goes with in brackets: "2A3X3 (Refueling Supervisor)".
    return "; ".join(f"{code} ({', '.join(roles)})" if roles else code for code, roles in roles_by_code.items())


def certification_stated(checklist, rows):
    text = " ".join(rows["Sentence"])
    for file, wording, who, requirement in CERTIFICATIONS:
        if file == checklist and re.search(wording, text):
            return who, requirement
    return "", ""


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
        roles = crew_roles(checklist, chapter, rows)
        certified, certification = certification_stated(checklist, rows)
        table.append({
            "Service": service,
            "File": checklist,
            "Equipment": equipment_named(checklist, chapter, rows),
            # A team size stated in the chapter is used; otherwise the crew roles the chapter names are counted.
            "People": size or len(roles),
            "Personnel": "; ".join(roles),
            "Codes": codes_named(checklist, rows),
            "Certified personnel": certified,
            "Certification": certification,
            "Stated in TO": "Yes" if size else "No",
        })

table = pd.DataFrame(table).sort_values(["Service", "File", "Equipment"])

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    table.to_excel(writer, sheet_name="Personnel", index=False, freeze_panes=(1, 0))
    sheet = writer.sheets["Personnel"]
    sheet.auto_filter.ref = sheet.dimensions
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for letter, width in {"A": 30, "B": 20, "C": 26, "D": 10, "E": 80, "F": 90, "G": 46, "H": 90, "I": 14}.items():
        sheet.column_dimensions[letter].width = width

print(f"{len(table)} rows written to {output_path}")
