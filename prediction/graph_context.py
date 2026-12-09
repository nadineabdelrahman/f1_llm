
from retrieval.graph_client import run_query


DRIVER_HISTORY_QUERY = """
MATCH (target:Race {raceId: $raceId})
      -[:AT_CIRCUIT]->(c:Circuit)

MATCH (d:Driver {driverId: $driverId})
      <-[:BY_DRIVER]-(res:Result)
      -[:FOR_RACE]->(r:Race)
      -[:AT_CIRCUIT]->(c)

WHERE date(r.date) < date(target.date)

RETURN
    d.forename + ' ' + d.surname AS Driver,
    c.circuit_name AS Circuit,
    count(res) AS Previous_Entries,
    sum(
        CASE WHEN res.position = 1
        THEN 1 ELSE 0 END
    ) AS Previous_Wins,
    sum(
        CASE WHEN res.positionOrder <= 3
        THEN 1 ELSE 0 END
    ) AS Previous_Podiums,
    round(avg(toFloat(res.positionOrder)), 2)
        AS Average_Finish,
    toString(max(date(r.date))) AS Last_Race_Date
"""


CONSTRUCTOR_HISTORY_QUERY = """
MATCH (target:Race {raceId: $raceId})

MATCH (c:Constructor {
    constructorId: $constructorId
})
<-[:FOR_CONSTRUCTOR]-(res:Result)
-[:FOR_RACE]->(r:Race)

MATCH (res)-[:HAS_STATUS]->(s:Status)

WHERE date(r.date) < date(target.date)
AND r.year = target.year

WITH
    c,
    count(res) AS Entries,
    sum(
        CASE
        WHEN s.status = 'Finished'
        OR s.status STARTS WITH '+'
        THEN 1 ELSE 0
        END
    ) AS Classified,
    sum(
        CASE WHEN res.positionOrder <= 3
        THEN 1 ELSE 0 END
    ) AS Podiums,
    max(date(r.date)) AS Last_Race_Date

RETURN
    c.constructor_name AS Constructor,
    Entries,
    Classified,
    Podiums,
    round(
        toFloat(Classified) / Entries,
        4
    ) AS Reliability,
    toString(Last_Race_Date) AS Last_Race_Date
"""


RECENT_FORM_QUERY = """
MATCH (target:Race {raceId: $raceId})

MATCH (d:Driver {driverId: $driverId})
<-[:BY_DRIVER]-(res:Result)
-[:FOR_RACE]->(r:Race)

WHERE date(r.date) < date(target.date)

RETURN
    r.name AS Race,
    r.year AS Year,
    toString(date(r.date)) AS Date,
    res.positionOrder AS Finish,
    res.points AS Points

ORDER BY date(r.date) DESC
LIMIT 5
"""


def get_prediction_context(
    driver_id,
    race_id,
    constructor_id
):

    race = run_query(
        """
        MATCH (r:Race {raceId: $raceId})

        RETURN r.name AS Race,
               r.year AS Year,
               toString(date(r.date)) AS Date
        LIMIT 1
        """,
        {"raceId": int(race_id)}
    )

    if not race:

        return {
            "status": "no_results",
            "message": "Race not found."
        }

    parameters = {
        "driverId": int(driver_id),
        "raceId": int(race_id),
        "constructorId": int(constructor_id)
    }

    driver_history = run_query(
        DRIVER_HISTORY_QUERY,
        parameters
    )

    constructor_history = run_query(
        CONSTRUCTOR_HISTORY_QUERY,
        parameters
    )

    recent_form = run_query(
        RECENT_FORM_QUERY,
        parameters
    )

    return {
        "status": "ok",
        "race": race[0],
        "driver_circuit_history": driver_history,
        "constructor_season_history":
            constructor_history,
        "driver_recent_form": recent_form,
        "data_cutoff": race[0]["Date"],
        "leakage_rule": (
            "Only races strictly before "
            "the target race date are included."
        )
    }
