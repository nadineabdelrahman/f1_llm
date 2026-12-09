import csv
import os
import re


BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATA_DIR = os.path.join(BASE_DIR, "data")


def normalize(text):
    return re.sub(
        r"[^a-z0-9]",
        "",
        text.lower()
    )


def load_csv(filename):
    path = os.path.join(DATA_DIR, filename)

    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


drivers = load_csv("drivers.csv")
constructors = load_csv("constructors.csv")
circuits = load_csv("circuits.csv")
races = load_csv("races.csv")

def extract_driver(text):
    text_lower = text.lower()

    matches = []

    for driver in drivers:
        full_name = (
            driver["forename"] + " " + driver["surname"]
        ).strip()

        surname = driver["surname"].strip()

        if full_name.lower() in text_lower:
            return {
                "status": "ok",
                "driverId": int(driver["driverId"]),
                "driver": full_name
            }

        if re.search(
            rf"\b{re.escape(surname.lower())}\b",
            text_lower
        ):
            matches.append(driver)

    if len(matches) == 1:
        driver = matches[0]

        return {
            "status": "ok",
            "driverId": int(driver["driverId"]),
            "driver": (
                driver["forename"]
                + " "
                + driver["surname"]
            )
        }

    if len(matches) > 1:
        return {
            "status": "ambiguous",
            "entity": "driver",
            "options": [
                d["forename"] + " " + d["surname"]
                for d in matches
            ]
        }

    return None

def extract_drivers(text):
    text_lower = text.lower()

    found = []
    matched_driver_ids = set()

    # Work on a copy so matched full names can be removed
    remaining_text = text_lower

    # 1. Match full driver names first
    for driver in drivers:
        full_name = (
            driver["forename"] + " " + driver["surname"]
        ).strip()

        if full_name.lower() in remaining_text:
            found.append({
                "driverId": int(driver["driverId"]),
                "driver": full_name
            })

            matched_driver_ids.add(
                int(driver["driverId"])
            )

            remaining_text = remaining_text.replace(
                full_name.lower(),
                " "
            )

    # 2. Remove constructor names/aliases before surname matching
    for constructor in constructors:
        name = constructor["name"].lower()

        remaining_text = re.sub(
            rf"(?<!\w){re.escape(name)}(?!\w)",
            " ",
            remaining_text
        )

    for alias in CONSTRUCTOR_ALIASES:
        remaining_text = re.sub(
            rf"(?<!\w){re.escape(alias.lower())}(?!\w)",
            " ",
            remaining_text
        )

    # 3. Match surnames in what remains
    for driver in drivers:

        driver_id = int(driver["driverId"])

        if driver_id in matched_driver_ids:
            continue

        surname = driver["surname"].strip()

        if re.search(
            rf"\b{re.escape(surname.lower())}\b",
            remaining_text
        ):
            found.append({
                "driverId": driver_id,
                "driver": (
                    driver["forename"]
                    + " "
                    + driver["surname"]
                )
            })

    return sorted(found, key=lambda d: min([m.start() for m in re.finditer(r"\b" + re.escape(d["driver"].lower()) + r"\b", text_lower)] or [m.start() for m in re.finditer(r"\b" + re.escape(d["driver"].split()[-1].lower()) + r"\b", text_lower)] or [len(text_lower)]))   

CONSTRUCTOR_ALIASES = {
    "redbull": "Red Bull",
    "red bull racing": "Red Bull",
    "mercedes amg": "Mercedes",
    "mercedes-amg": "Mercedes",
    "mclaren": "McLaren",
    "ferrari": "Ferrari",
    "aston martin": "Aston Martin",
    "alpine": "Alpine F1 Team"
}


def extract_constructor(text):
    text_lower = text.lower()
    compact_text = normalize(text)

    # Check aliases first
    for alias, official_name in CONSTRUCTOR_ALIASES.items():

        if normalize(alias) in compact_text:

            for constructor in constructors:
                if constructor["name"].lower() == official_name.lower():
                    return {
                        "status": "ok",
                        "constructorId": int(constructor["constructorId"]),
                        "constructor": constructor["name"]
                    }

    # Check official constructor names as whole words/phrases
    for constructor in constructors:

        name = constructor["name"].strip()

        pattern = rf"(?<!\w){re.escape(name.lower())}(?!\w)"

        if re.search(pattern, text_lower):
            return {
                "status": "ok",
                "constructorId": int(constructor["constructorId"]),
                "constructor": name
            }

    return None   

def extract_circuit(text):
    aliases = {"monaco": 6, "monza": 14, "spa": 13, "silverstone": 9, "suzuka": 22}
    for alias, cid in aliases.items():
        if re.search(rf"\b{alias}\b", text.lower()):
            for c in circuits:
                if int(c["circuitId"]) == cid:
                    return {"status": "ok", "circuitId": cid, "circuit": c["name"]}

    text_lower = text.lower()

    matches = []

    for circuit in circuits:

        circuit_name = circuit["name"].strip()
        city = circuit["location"].strip()

        if circuit_name.lower() in text_lower:
            return {
                "status": "ok",
                "circuitId": int(circuit["circuitId"]),
                "circuit": circuit_name
            }

        if re.search(
            rf"\b{re.escape(city.lower())}\b",
            text_lower
        ):
            matches.append(circuit)

    if len(matches) == 1:
        circuit = matches[0]

        return {
            "status": "ok",
            "circuitId": int(circuit["circuitId"]),
            "circuit": circuit["name"]
        }

    if len(matches) > 1:
        return {
            "status": "ambiguous",
            "entity": "circuit",
            "options": [
                c["name"]
                for c in matches
            ]
        }

    return None    

def extract_years(text):

    years = re.findall(
        r"\b(19\d{2}|20\d{2})\b",
        text
    )

    years = [int(year) for year in years]

    if len(years) >= 2:
        return {
            "start_year": years[0],
            "end_year": years[1]
        }

    if len(years) == 1:
        return {
            "year": years[0]
        }

    return {} 

def extract_race(text):
    text_lower = text.lower()

    years = extract_years(text)
    target_year = years.get("year")

    matches = []

    for race in races:

        race_name = race["name"].strip()

        if race_name.lower() in text_lower:

            if target_year is not None:
                if int(race["year"]) == target_year:
                    return {
                        "status": "ok",
                        "raceId": int(race["raceId"]),
                        "race": race_name,
                        "year": int(race["year"])
                    }

            matches.append(race)

    explicit_match = bool(matches)
    if target_year is not None:
        matches = [r for r in matches if int(r["year"]) == target_year]
    if not matches and not explicit_match:
        circuit = extract_circuit(text)
        short_names = [r for r in races if re.search(
            rf"\b{re.escape(r['name'].removesuffix(' Grand Prix').lower())}\b", text_lower)]
        matches = short_names
        if not matches and circuit and circuit.get("status") == "ok":
            matches = [r for r in races if int(r['circuitId']) == circuit['circuitId']]
        if target_year is not None:
            matches = [r for r in matches if int(r['year']) == target_year]
    if len(matches) == 1:
        race = matches[0]

        return {
            "status": "ok",
            "raceId": int(race["raceId"]),
            "race": race["name"],
            "year": int(race["year"])
        }

    if len(matches) > 1:
        return {
            "status": "ambiguous",
            "entity": "race",
            "message": "Please specify the race year."
        }

    return None     

def extract_entities(text):

    entities = {}

    driver = extract_driver(text)
    constructor = extract_constructor(text)
    circuit = extract_circuit(text)
    race = extract_race(text)
    years = extract_years(text)

    found_drivers = extract_drivers(text)

    if len(found_drivers) >= 2:
        entities["drivers"] = found_drivers

    if driver:
        entities["driver"] = driver

    if constructor:
        entities["constructor"] = constructor

    if circuit:
        entities["circuit"] = circuit

    if race:
        entities["race"] = race

    entities.update(years)

    return entities  

REQUIRED_ENTITIES = {
    "driver_season_performance": ["driver", "year"],
    "circuit_history": ["circuit"],
    "constructor_performance": ["constructor"],
    "head_to_head": ["drivers"],
    "race_result": ["race"],
    "qualifying_grid": ["race"],
    "pit_stop_strategy": ["race"],
    "season_history": [],
    "podium_prediction": ["driver"],
    "out_of_scope": []
}        

def validate_entities(intent, entities, question=""):
    from retrieval.routing import select_template, REQUIRED
    key = select_template(intent, question)

    required = REQUIRED.get(key, REQUIRED_ENTITIES.get(intent, []))

    # Head-to-head requires exactly two drivers
    if intent == "head_to_head":

        found_drivers = entities.get("drivers", [])

        if len(found_drivers) == 2 and found_drivers[0]["driver"].split()[-1].casefold() == found_drivers[1]["driver"].split()[-1].casefold():
            return {"status": "clarification_required", "entity": "drivers", "options": [d["driver"] for d in found_drivers], "message": "Please specify the two full driver names."}
        if len(found_drivers) < 2:
            return {
                "status": "missing_entities",
                "missing": ["drivers"],
                "message": "Please provide two drivers to compare."
            }

        if len(found_drivers) > 2:
            return {
                "status": "clarification_required",
                "entity": "drivers",
                "message": "Please specify exactly two drivers.",
                "options": [
                    d["driver"]
                    for d in found_drivers
                ]
            }

        return {
            "status": "ok"
        }

    # Check ambiguity
    for key, value in entities.items():
        if isinstance(value, dict):
            if (key in required or (key == "driver" and intent == "qualifying_grid" and "race" in required)) and value.get("status") == "ambiguous":
                return {
                    "status": "clarification_required",
                    "entity": key,
                    "message": f"Please clarify which {key} you mean.",
                    "options": value.get("options", [])
                }

    # Check missing required entities
    missing = []

    for entity in required:
        if entity not in entities:
            missing.append(entity)

    if missing:
        return {
            "status": "missing_entities",
            "missing": missing,
            "message": (
                "Please provide: "
                + ", ".join(missing)
            )
        }

    return {
        "status": "ok"
    }

if __name__ == "__main__":

    tests = [
        "How many points did Hamilton score in 2021?",
        "How reliable was redbull between 2014 and 2021?",
        "How many wins did Hamilton have at Silverstone?",
        "Who won the 2019 German Grand Prix?",
        "How many wins did Schumacher have?"
    ]

    for question in tests:
        print("\nQUESTION:")
        print(question)

        print("ENTITIES:")
        print(
            extract_entities(question)
        )    


