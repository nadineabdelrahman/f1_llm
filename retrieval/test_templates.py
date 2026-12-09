
from retrieval.graph_client import run_query, close_driver
from retrieval.cypher_templates import CYPHER_TEMPLATES


def get_id(query, key, parameters=None):
    rows = run_query(query, parameters)

    if not rows:
        raise ValueError(f"Could not find {key}")

    return rows[0][key]


# Get valid IDs from the knowledge graph

hamilton_id = get_id("""
MATCH (d:Driver)
WHERE d.forename = 'Lewis'
AND d.surname = 'Hamilton'
RETURN d.driverId AS id
LIMIT 1
""", "id")


bottas_id = get_id("""
MATCH (d:Driver)
WHERE d.forename = 'Valtteri'
AND d.surname = 'Bottas'
RETURN d.driverId AS id
LIMIT 1
""", "id")


mercedes_id = get_id("""
MATCH (c:Constructor)
WHERE c.constructor_name = 'Mercedes'
RETURN c.constructorId AS id
LIMIT 1
""", "id")


silverstone_id = get_id("""
MATCH (c:Circuit)
WHERE toLower(c.circuit_name)
CONTAINS 'silverstone'
RETURN c.circuitId AS id
LIMIT 1
""", "id")


race_id = get_id("""
MATCH (r:Race)
WHERE r.name = 'British Grand Prix'
AND r.year = 2020
RETURN r.raceId AS id
LIMIT 1
""", "id")


# Parameters for all 15 templates

TEST_CASES = {

    "driver_season_performance": {
        "driverId": hamilton_id,
        "year": 2020
    },

    "circuit_history": {
        "circuitId": silverstone_id
    },

    "constructor_performance": {
        "constructorId": mercedes_id,
        "start_year": 2014,
        "end_year": 2020
    },

    "head_to_head": {
        "driver1Id": hamilton_id,
        "driver2Id": bottas_id,
        "constructorId": mercedes_id
    },

    "race_result": {
        "raceId": race_id
    },

    "qualifying_grid_race": {
        "raceId": race_id,
        "driverId": None
    },

    "qualifying_grid_q3": {
        "driverId": hamilton_id,
        "year": 2020
    },

    "pit_stop_fastest": {
        "raceId": race_id
    },

    "pit_stop_driver_count": {
        "raceId": race_id,
        "driverId": hamilton_id
    },

    "pit_stop_most": {
        "raceId": race_id
    },

    "season_history_team_changes": {
        "start_year": 2020,
        "end_year": 2021
    },

    "season_history_points_leader": {
        "year": 2020
    },

    "season_history_driver_count": {
        "year": 2020
    },

    "season_history_driver_teams": {
        "driverId": hamilton_id,
        "year": 2020
    },

    "pit_stop_average": {
        "driverId": hamilton_id,
        "year": 2020
    }
}


passed = 0
failed = 0
empty = 0

try:

    for name, parameters in TEST_CASES.items():

        print("\n" + "=" * 60)
        print("TEST:", name)

        try:

            query = CYPHER_TEMPLATES[name]

            results = run_query(
                query,
                parameters
            )

            if results:
                print("STATUS: PASSED")
                print("Total rows:", len(results))
                print("Sample results:", results[:3])
                passed += 1

            else:
                print("STATUS: NO RESULTS")
                empty += 1

        except Exception as error:

            print("STATUS: FAILED")
            print("ERROR:", str(error))
            failed += 1


    print("\n" + "=" * 60)
    print("FINAL TEST SUMMARY")
    print("Total tests:", len(TEST_CASES))
    print("Passed:", passed)
    print("Failed:", failed)
    print("Empty:", empty)

finally:

    close_driver()
