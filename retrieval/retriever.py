from retrieval.graph_client import run_query
from retrieval.cypher_templates import CYPHER_TEMPLATES

from retrieval.routing import select_template
import re

def retrieve(intent, entities, question=""):

    if intent in ("out_of_scope", "podium_prediction"):
        return {"status": "out_of_scope" if intent == "out_of_scope" else "prediction_route", "results": []}
    template_key = select_template(intent, question)

    if template_key not in CYPHER_TEMPLATES:
        return {
            "status": "unsupported_intent",
            "results": []
        }

    query = CYPHER_TEMPLATES[template_key]

    parameters = {}

    # Driver
    if "driver" in entities:
        driver = entities["driver"]

        if driver.get("status") == "ok":
            parameters["driverId"] = driver["driverId"]

    # Constructor
    if "constructor" in entities:
        constructor = entities["constructor"]

        if constructor.get("status") == "ok":
            parameters["constructorId"] = constructor["constructorId"]


    # Circuit
    if "circuit" in entities:
        circuit = entities["circuit"]

        if circuit.get("status") == "ok":
            parameters["circuitId"] = circuit["circuitId"]        

    # Year
    if "year" in entities:
        parameters["year"] = entities["year"]

        # A single year can also act as a range
        parameters["start_year"] = entities["year"]
        parameters["end_year"] = entities["year"]

    # Year range
    if "start_year" in entities:
        parameters["start_year"] = entities["start_year"]

    if "end_year" in entities:
        parameters["end_year"] = entities["end_year"]

    # Multiple drivers for head-to-head
    if "drivers" in entities:
        found_drivers = entities["drivers"]

        if len(found_drivers) >= 2:
            parameters["driver1Id"] = found_drivers[0]["driverId"]
            parameters["driver2Id"] = found_drivers[1]["driverId"]

    # Race
    if "race" in entities:
        race = entities["race"]

        if race.get("status") == "ok":
            parameters["raceId"] = race["raceId"]       

    # Constructor is optional for head-to-head
    if intent == "head_to_head":
        parameters.setdefault(
            "constructorId",
            None
        )         

    if template_key == "qualifying_grid_race":
        parameters.setdefault("driverId", None)

    required = set(re.findall(r"\$([A-Za-z_][A-Za-z_0-9]*)", query))
    missing = sorted(required - parameters.keys())
    if missing:
        return {"status": "missing_entities", "missing": missing, "results": [], "template": template_key, "message": "Please provide: " + ", ".join(missing)}
    if any(v is None for k,v in parameters.items() if k in required and not (k == "constructorId" and intent == "head_to_head") and not (k == "driverId" and template_key == "qualifying_grid_race")):
        return {"status": "missing_entities", "results": [], "template": template_key}
    parameters = {k:v for k,v in parameters.items() if k in required}
    if parameters.get("start_year", 0) > parameters.get("end_year", 9999):
        return {"status": "invalid_input", "results": [], "message": "Start year must precede end year."}
    try:
        results = run_query(query, parameters)
    except Exception:
        return {"status": "query_error", "results": [], "template": template_key, "query": query, "parameters": parameters, "message": "Knowledge graph query failed."}


    if not results:
        return {
            "status": "no_results",
            "template": template_key,
            "message": "The knowledge graph has no data for this question.",
            "results": [],
            "query": query,
            "parameters": parameters
        }

    return {
        "status": "ok",
        "template": template_key,
        "results": results,
        "query": query,
        "parameters": parameters
    }

if __name__ == "__main__":

    question = "What was Lewis Hamilton's average number of pit stops during 2020?"

    entities = {
        "driver": {
            "status": "ok",
            "driverId": 1,
            "driver": "Lewis Hamilton"
        },
        "year": 2020
    }

    result = retrieve(
        "pit_stop_strategy",
        entities,
        question
    )

    print(result)
