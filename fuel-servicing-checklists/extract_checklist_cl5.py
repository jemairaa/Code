"""One row per sentence of TO 00-25-172CL-5 (fuel servicing with the R-12 hydrant servicing vehicle), in the order printed.

    python extract_checklist_cl5.py TO_00-25-172CL-5.pdf CL-5_extract.xlsx

The PDF can be a copy marked with a yellow highlighter. Needs: pip install pymupdf pandas openpyxl
"""

import re
import sys

import pandas as pd
import pymupdf
from openpyxl.styles import Font

STEP_MARKERS = [r"[a-z]\.", r"\(\d{1,2}\)", r"\([a-z]\)", r"\d{1,2}"]    # a.  (1)  (a)  1
# The TO number at the top of a page and the page number at the bottom: "Change 10 2-3", "1-3/(1-4 blank)".
PAGE_EDGE = re.compile(r"TO \d\d-\d+-\S+|(Change \d+\s+)?\d{1,2}-\d{1,2}(/\(\d{1,2}-\d{1,2} blank\))?(\s+Change \d+)?|Change \d+")
# A sentence ends at . ? or ! when the next word starts with a capital or an opening bracket.
SENTENCE_END = re.compile(r"(?<=[.?!])\s+(?=[A-Z(])|(?<=[.?!]\))\s+(?=[A-Z(])")
PAGE_NUMBER = re.compile(r"(?<![\d-])\d{1,2}-\d{1,2}(?![\d-])")
# WARNING and CAUTION are pictures, not text. Their pixel size is the only thing that tells them apart.
SIGN_SIZES = {(294, 98): "Warning", (288, 90): "Caution"}
# The type of service each chapter covers, from the chapter titles. Chapters 2, 3 and 4 apply to every type.
SERVICING_TYPES = {
    "1": "Emergency shutdown",
    "2": "General",
    "3": "General",
    "4": "General",
    "5": "Refueling",
    "6": "Defueling",
    "7": "Rapid defueling",
    "8": "Truck filling",
    "9": "ICT",
    "10": "Hot refueling",
    "11": "Concurrent servicing (cargo and passenger)",
}
COLUMNS = ["Row ID", "Paragraph", "Also In", "Section title", "Servicing Type", "Context", "Sentence", "Highlighted", "Block",
           "Personnel", "TO Page"]

# The people the checklist names, as (label, wording). Longer titles come first so that "aircraft servicing supervisor"
# is not also counted as "servicing supervisor".
ROLES = [
    ("Defueling vehicle operator", r"defueling vehicle operator"),
    ("Tank truck operator", r"tank truck operator"),
    ("High-lift operator", r"high-lift operator"),
    ("Refueling unit operator", r"refueling unit operators?"),
    ("Refueling operator", r"refueling operator"),
    # Chapter 3 gives this operator the specialty code 2F0X1, and a caution in chapter 4 calls the operator "the 2F0X1".
    ('Hydrant Servicing Vehicle operator "2F0X1"',
     r"(hydrant servicing vehicle( \(HSV\))?|HSV|vehicle) operator( \(2F0X1\))?|(?<!\()\b2F0X1\b"),
    ("Fuels specialist", r"fuels? specialists?"),
    # "Aircraft Servicing Supervisor/Crew" names two people. The crew is read first, before the supervisor is blanked out.
    ("Concurrent servicing crew", r"concurrent servicing crew|(?<=concurrent servicing supervisor)/crew"),
    ("Aircraft servicing crew", r"(aircraft )?servicing crew|(?<=aircraft servicing supervisor)/crew"),
    ("Aircraft servicing supervisor", r"aircraft servicing supervisor"),
    # The checklist spells CSS out two ways, Chief and Concurrent, for the same supervisor.
    ("Servicing Supervisor (CSS)", r"(chief|concurrent) servicing supervisor( \(CSS\))?|\bCSS\b(?! on the front)"),
    ("Refueling supervisor", r"refueling supervisor"),
    ("Servicing supervisor", r"servicing supervisor"),
    ("Supervisor", r"\bsupervisor\b"),
    ("Crew chief", r"crew chief"),
    ("Aircraft crew", r"aircraft crew"),
    ("Crew member", r"\bcrew member\b|^Crew\b"),
    ("Spotter", r"spotter"),
    ("Driver", r"\bdriver\b"),
    ("Fire guard", r"fire guard"),
    ("Safety observer", r"safety observer"),
    ("Maintenance personnel", r"(aircraft )?maintenance personnel|\bmaintenance(?= or fire department personnel)"),
    ("Fire department", r"fire department( personnel)?"),
    ("Fuel Service Center (FSC)", r"fuel service center( \(FSC\))?|\bFSC\b"),
    ("Passengers", r"passengers"),
    ("Patients", r"patients"),
    ("NAOC personnel", r"NAOC personnel"),
    ("Personnel on board", r"\bpersonnel(?= are remaining on board)"),
    ("Person on top of the unit", r"\ba person(?= must be placed on top of the unit)"),
    ("Refueling/defueling team", r"(refueling/defueling|rapid defueling|refueling|fueling) team|team members"),
    ("Qualified personnel", r"qualified personnel"),
    ("All personnel", r"\ball personnel\b|^personnel\b|\ball concerned\b"),
]
# Different titles the checklist uses for the operator the steps are written for.
OPERATOR_TITLES = {"Refueling unit operator", "Refueling operator", 'Hydrant Servicing Vehicle operator "2F0X1"', "Fuels specialist"}

# Who carries out a step written as a command.
# Chapter 1 says of the whole checklist "These instructions will be used by refueling unit operators".
# Chapter 8 says "the Hydrant Servicing Vehicle Operator will be in charge of the entire operation".
# Chapter 9 says "This checklist is to be utilized by qualified fuels specialists".
PERFORMED_BY = {chapter: "Refueling unit operator" for chapter in SERVICING_TYPES}
PERFORMED_BY["8"] = 'Hydrant Servicing Vehicle operator "2F0X1"'
PERFORMED_BY["9"] = "Fuels specialist"
COMMAND_VERBS = set("""Actuate Adjust Attach Attend Bond Break Brief Check Chock Close Complete Conduct Connect Deactivate Depart
    Disconnect Do Energize Ensure Establish Follow Ground Inspect Maintain Make Monitor Move Notify Observe Obtain Open Perform
    Place Position Prepare Pressurize Proceed Reduce Reinstall Release Remove Report Reset Set Shut Squeeze Stop Stow Use
    Verify""".split())
# "Upon signal from the Aircraft Servicing Supervisor, position hydrant servicing vehicle." is still a command; the verb
# comes after the comma. The first three lines are sentences whose verb is somewhere else.
LEAD_IN = re.compile(r"If the hydrant-servicing vehicle must be moved[^.]*platform, (close)"
                     r"|For normal refueling operations (proceed)"
                     r"|For KC-10, KC/EC/RC-135 rapid defueling (use)"
                     r"|(?:Upon|When|Prior to|If|For|Should|On|In addition)\b[^,]*, (\w+)"
                     r"|Closely (\w+)")
HAND_SIGNAL = re.compile(r"[A-Z][^.:]{0,60}: (?:Hand|Movement)\b")    # "Stop or Cut Engine/Power: Movement of either hand ..."


def plain(text):
    # The PDF stores "fi" and "fl" as single ligature characters. Nothing else is changed.
    return text.replace("\ufb01", "fi").replace("\ufb02", "fl")


def is_page_edge(line):
    # The TO number and the page number are printed in the heading font. "TO 00-25-172." ending a step is body text.
    return PAGE_EDGE.fullmatch(line["text"]) and all("Helvetica" in font for font in line["fonts"])


def is_yellow(fill):
    return fill is not None and fill[0] > 0.9 and fill[1] > 0.9 and fill[2] < 0.3


def page_lines(page):
    # Notability saves highlighter strokes as filled yellow shapes, not as PDF highlight annotations.
    strokes = [d["rect"] for d in page.get_drawings() if is_yellow(d.get("fill"))]

    pieces = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(span["text"] for span in line["spans"])
            text = plain(text).strip()
            if text:
                fonts = {span["font"] for span in line["spans"]}
                pieces.append({"box": pymupdf.Rect(line["bbox"]), "text": text, "fonts": fonts, "words": []})

    for x0, y0, x1, y1, word, *_ in page.get_text("words"):
        middle = pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2)
        marked = any(stroke.contains(middle) for stroke in strokes)
        for piece in pieces:
            if piece["box"].contains(middle):
                piece["words"].append((word, marked))
                break

    # A step letter and its text are stored as separate pieces at the same height. Join them into one line.
    lines = []
    for piece in sorted(pieces, key=lambda p: (round(p["box"].y0 / 4), p["box"].x0)):
        if lines and abs(lines[-1]["box"].y0 - piece["box"].y0) < 4:
            lines[-1]["text"] += " " + piece["text"]
            lines[-1]["fonts"] |= piece["fonts"]
            lines[-1]["words"] += piece["words"]
        else:
            lines.append(piece)
    return lines


def sign_positions(page):
    signs = []
    for image in page.get_images(full=True):
        kind = SIGN_SIZES.get((image[2], image[3]))
        if kind:
            for rect in page.get_image_rects(image[0]):
                # Rects outside the page belong to a neighbouring page.
                if 0 <= rect.y0 < page.rect.height:
                    signs.append((rect.y0, kind))
    return signs


def marker_level(word):
    for level, pattern in enumerate(STEP_MARKERS):
        if re.fullmatch(pattern, word):
            return level
    return None


def is_next_marker(marker, previous, text):
    # "(2) Close valve" after "(1)" is a sub-step. "25 feet from the aircraft" is running text.
    def position(m):
        m = m.strip("()")
        return ord(m) - 96 if m.isalpha() else int(m)

    expected = position(previous) + 1 if previous else 1
    rest = text[len(marker):].strip()
    return position(marker) == expected and rest[:1].isupper()


def read_checklist(pdf_path):
    doc = pymupdf.open(pdf_path)
    rows = []
    row = None
    chapter_no = chapter = section = pending_number = ""
    reading_chapter_title = False
    heading = []
    markers = ["", "", "", ""]
    parents = [None, None, None, None]
    block = "Text"
    started = False

    def new_row(kind, page_label, step="", above=()):
        rows.append({"TO Page": page_label, "chapter_no": chapter_no, "chapter": chapter, "section": section, "step": step, "number": "",
                     "Block": kind, "above": [r for r in above if r], "lines": [], "words": [], "fonts": []})
        return rows[-1]

    for page in doc:
        lines = page_lines(page)
        if not started and not any(line["text"] == "CHAPTER 1" for line in lines):
            continue    # title page, contents and foreword
        started = True

        page_label = ""
        for line in lines:
            found = PAGE_NUMBER.search(line["text"])
            if is_page_edge(line) and found and not page_label:
                page_label = found.group(0)

        items = [(line["box"].y0, "line", line) for line in lines if not is_page_edge(line)]
        items += [(top, "sign", kind) for top, kind in sign_positions(page)]

        for _, what, item in sorted(items, key=lambda i: i[0]):
            if what == "sign":
                block, row = item, None
                continue

            line, text = item, item["text"]
            is_heading = all("Helvetica" in font for font in line["fonts"])

            if re.fullmatch(r"CHAPTER \d+", text):
                chapter_no, chapter, section = text.split()[1], "", ""
                reading_chapter_title = True
                row, block = None, "Text"
                markers, parents = ["", "", "", ""], [None, None, None, None]
                continue
            if re.fullmatch(r"\d+\.\d+(\.\d+)?", text):
                pending_number = text    # "12.2" is printed beside its heading
                continue
            if is_heading and text == "NOTE":
                block, row = "Note", None
                continue
            if is_heading:
                # The chapter title ends where the first numbered heading starts: "7.1 RAPID DEFUELING ...".
                if reading_chapter_title and not text.endswith(".") and not re.match(r"\d+\.\d+ ", text):
                    chapter = f"{chapter} {text}".strip()
                    continue
                reading_chapter_title = False
                heading.append(text)
                if text.endswith("."):
                    section = f"{pending_number} {' '.join(heading)}".strip().rstrip(".")
                    # A heading too long for the line breaks a word: "PROCE-" / "DURES".
                    section = re.sub(r"(?<=[A-Z]{3})- (?=[A-Z]{3})", "", section)
                    heading, pending_number = [], ""
                    markers, parents = ["", "", "", ""], [None, None, None, None]
                row, block = None, "Text"
                continue

            first_word = text.split()[0]
            level = marker_level(first_word)
            is_step = level is not None and (level == 0 or is_next_marker(first_word, markers[level], text))

            if is_step:
                markers[level] = first_word
                markers[level + 1:] = [""] * (3 - level)
                row = new_row("Step", page_label, "".join(markers), parents[:level])
                parents[level] = row
                parents[level + 1:] = [None] * (3 - level)
                block = "Step"
                text, words = text[len(first_word):].strip(), line["words"][1:]
            elif text.startswith("•"):
                row = new_row(block, page_label)
                text, words = text[1:].strip(), line["words"][1:]
            elif re.match(r"\d+\.\d+\.\d+ ", text):
                # A numbered heading can run into its paragraph: "3.1.1 Type III Hydrant Systems. Type III hydrant ..."
                row = new_row("Text", page_label)
                row["number"] = first_word
                markers, parents = ["", "", "", ""], [None, None, None, None]
                text, words = text[len(first_word):].strip(), line["words"][1:]
            else:
                if row is None:
                    row = new_row(block, page_label)
                words = line["words"]

            row["lines"].append(text)
            # Each word carries its page, so a sentence can cite the page it is printed on.
            row["words"] += [(word, is_marked, page_label) for word, is_marked in words]
            row["fonts"] += line["fonts"]
    return rows


def join_lines(lines, vocabulary):
    # A word broken at a line end ("depart-" / "ment") is rejoined only when the whole word is printed
    # somewhere else in the checklist, so real hyphens ("hand-" / "held") are kept.
    text = ""
    for line in lines:
        if not text.endswith("-"):
            text = f"{text} {line}".strip()
            continue
        head = re.search(r"[\w’']+-$", text)
        tail = re.match(r"[\w’']+", line)
        if not (head and tail and line[:1].isalpha()):
            text += line    # "C-" / "130 aircraft"
            continue
        whole = (head.group(0)[:-1] + tail.group(0)).lower()
        hyphenated = (head.group(0) + tail.group(0)).lower()
        if whole in vocabulary or (hyphenated not in vocabulary and head.group(0)[1:-1].islower()):
            text = text[:-1] + line
        else:
            text += line
    return text


def letters(text):
    # Ligatures and punctuation differ between the joined text and the PDF's words, so compare letters only.
    return re.sub(r"[^a-z0-9]", "", plain(text).lower())


def highlighted(words):
    total = sum(len(word) for word, _, _ in words)
    marked = sum(len(word) for word, is_marked, _ in words if is_marked)
    share = marked / total if total else 0
    if share >= 0.5:
        return "Yes"
    return "Partly" if share >= 0.1 else ""


def split_sentences(text, words):
    # Hand each sentence the words that belong to it, so a highlight is judged sentence by sentence.
    words = list(words)
    sentences = []
    for sentence in SENTENCE_END.split(text):
        letters_left = len(letters(sentence))
        own_words = []
        while words and letters_left > 0:
            own_words.append(words.pop(0))
            letters_left -= len(letters(own_words[-1][0]))
        sentences.append((sentence, own_words))
    return sentences


def roles_named(sentence):
    found = []
    for label, wording in ROLES:
        match = re.search(wording, sentence, re.IGNORECASE)
        if match:
            found.append((match.start(), label))
            # Blank the words out so a shorter title further down the list cannot match them again.
            sentence = re.sub(wording, lambda m: " " * len(m.group(0)), sentence, flags=re.IGNORECASE)
    return [label for _, label in sorted(found)]


def is_command(sentence):
    sentence = sentence.lstrip("(")
    # "Use of the D-2 straight throat nozzle ... is preferred." states a preference.
    if HAND_SIGNAL.match(sentence) or sentence.startswith("Use of "):
        return False
    lead_in = LEAD_IN.match(sentence)
    if lead_in:
        verb = next(group for group in lead_in.groups() if group)
    else:
        verb = sentence.split()[0]
        if not verb[0].isupper():
            return False
    return verb.split("/")[0].capitalize() in COMMAND_VERBS


def personnel(row, sentence):
    names = roles_named(sentence)
    # A note, caution or warning written as a command is an instruction to the same reader as the steps.
    if not is_command(sentence):
        return names
    doer = PERFORMED_BY[row["chapter_no"]]
    # In chapter 8 the "refueling unit operator" works the tank truck being filled, so the operator the steps
    # are written for is a second person.
    same_person = {doer} if row["chapter_no"] == "8" else OPERATOR_TITLES
    return names if same_person & set(names) else [doer] + names


def finish_rows(rows):
    vocabulary = set()
    for row in rows:
        for line in row["lines"]:
            vocabulary |= {word.lower() for word in re.findall(r"[\w’']+(?:-[\w’']+)*", line)}
            vocabulary |= {word.lower() for word in re.findall(r"[\w’']+", line)}
    for row in rows:
        row["text"] = join_lines(row["lines"], vocabulary)

    finished = []
    base = ""
    last_section = None
    for row in rows:
        if not row["text"]:
            continue
        if (row["chapter_no"], row["section"]) != last_section:
            last_section = (row["chapter_no"], row["section"])
            numbered = re.match(r"\d+\.\d+(\.\d+)?\b", row["section"])
            base = numbered.group(0) if numbered else row["chapter_no"]
        if row["number"]:
            base = row["number"]
        step = row["step"].replace(".(", "(").rstrip(".")
        chapter_title = f"{row['chapter_no']} {row['chapter']}".strip()

        # Emergency procedures are the sections headed "... EMERGENCY SHUTDOWN PROCEDURES".
        emergency = "EMERGENCY" in row["section"]

        people = []
        for sentence, words in split_sentences(row["text"], row["words"]):
            # "Also observes the servicing vehicle for leaks ..." carries on from the sentence before it.
            if not sentence.startswith("Also "):
                people = personnel(row, sentence)
            finished.append({
                "Row ID": len(finished) + 1,
                "Paragraph": f"{base}.{step}" if step else base,
                "Section title": f"{chapter_title}: {row['section']}" if row["section"] else chapter_title,
                "Servicing Type": SERVICING_TYPES[row["chapter_no"]],
                "Context": " → ".join(parent["text"] for parent in row["above"]),
                "Sentence": sentence,
                "Highlighted": highlighted(words),
                "Block": row["Block"],
                "Personnel": "; ".join(people),
                # A step can run over a page break; the sentence cites the page its first word is on.
                "TO Page": words[0][2],
                "Emergency": emergency,
            })

    return finished


def also_in(sentences):
    # The other paragraphs where the same sentence is printed.
    places = sentences.groupby("Sentence")["Paragraph"].unique()
    return ["; ".join(place for place in places[sentence] if place != own)
            for sentence, own in zip(sentences["Sentence"], sentences["Paragraph"])]


pdf_path, output_path = sys.argv[1], sys.argv[2]
# True keeps only the chapters that have at least one highlighted sentence.
only_highlighted_chapters = False
# False leaves out the sections headed "... EMERGENCY SHUTDOWN PROCEDURES".
include_emergency = False
# Servicing types to leave out.
left_out = ["Emergency shutdown", "Defueling", "Rapid defueling", "Concurrent servicing (cargo and passenger)"]

sentences = pd.DataFrame(finish_rows(read_checklist(pdf_path)))
sentences["Chapter"] = sentences["Section title"].str.split(":").str[0]
if not include_emergency:
    sentences = sentences[~sentences["Emergency"]].copy()
sentences = sentences[~sentences["Servicing Type"].isin(left_out)].copy()
if only_highlighted_chapters:
    highlighted_chapters = sentences.loc[sentences["Highlighted"] == "Yes", "Chapter"].unique()
    sentences = sentences[sentences["Chapter"].isin(highlighted_chapters)].copy()
sentences["Also In"] = also_in(sentences)

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    sentences[COLUMNS].to_excel(writer, sheet_name="Sentences", index=False, freeze_panes=(1, 0))
    sheet = writer.sheets["Sentences"]
    sheet.auto_filter.ref = sheet.dimensions
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for letter, width in {"D": 60, "E": 26, "F": 50, "G": 90, "J": 40}.items():
        sheet.column_dimensions[letter].width = width

print(f"{len(sentences)} rows written to {output_path}")
