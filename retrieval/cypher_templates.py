CYPHER_TEMPLATES = {}

CYPHER_TEMPLATES["driver_season_performance"] = """
MATCH (d:Driver {driverId: $driverId})
<-[:BY_DRIVER]-(res:Result)
-[:FOR_RACE]->(r:Race)

WHERE r.year = $year

RETURN
    d.forename + ' ' + d.surname AS Driver,
    sum(res.points) AS Points,
    sum(
        CASE
            WHEN res.position = 1 THEN 1
            ELSE 0
        END
    ) AS Wins,
    sum(
        CASE
            WHEN res.positionOrder <= 3 THEN 1
            ELSE 0
        END
    ) AS Podiums,
    round(avg(toFloat(res.positionOrder)), 2) AS Avg_Finish
"""

CYPHER_TEMPLATES["circuit_history"] = """
MATCH (c:Circuit {circuitId: $circuitId})
<-[:AT_CIRCUIT]-(r:Race)
WITH c, r ORDER BY r.year ASC, r.raceId ASC

RETURN
    c.circuit_name AS Circuit,
    c.circuit_loc AS Location,
    c.circuit_country AS Country,
    count(DISTINCT r) AS Races_Held,
    collect(DISTINCT r.year) AS Seasons
"""

CYPHER_TEMPLATES["constructor_performance"] = """
MATCH (c:Constructor {constructorId: $constructorId})
<-[:FOR_CONSTRUCTOR]-(res:Result)
-[:FOR_RACE]->(r:Race)

MATCH (res)-[:HAS_STATUS]->(s:Status)

WHERE r.year >= $start_year
  AND r.year <= $end_year

WITH
    c,
    count(res) AS Entries,
    sum(res.points) AS Points,
    sum(
        CASE
            WHEN res.position = 1 THEN 1
            ELSE 0
        END
    ) AS Wins,
    sum(
        CASE
            WHEN s.status = 'Finished'
                 OR s.status STARTS WITH '+'
            THEN 1
            ELSE 0
        END
    ) AS Classified

RETURN
    c.constructor_name AS Constructor,
    Points,
    Wins,
    Entries,
    Classified,
    round(
        toFloat(Classified) / Entries,
        4
    ) AS Reliability
LIMIT 1
"""

CYPHER_TEMPLATES["head_to_head"] = """
MATCH (d1:Driver {driverId: $driver1Id})
<-[:BY_DRIVER]-(res1:Result)
-[:FOR_RACE]->(r:Race)

MATCH (d2:Driver {driverId: $driver2Id})
<-[:BY_DRIVER]-(res2:Result)
-[:FOR_RACE]->(r)

MATCH (res1)-[:FOR_CONSTRUCTOR]->(c1:Constructor)
MATCH (res2)-[:FOR_CONSTRUCTOR]->(c2:Constructor)

WHERE c1.constructorId = c2.constructorId
  AND ($constructorId IS NULL
       OR c1.constructorId = $constructorId)

WITH
    d1,
    d2,
    c1,
    r,
    min(res1.positionOrder) AS pos1,
    min(res2.positionOrder) AS pos2

RETURN
    d1.forename + ' ' + d1.surname AS Driver_1,
    d2.forename + ' ' + d2.surname AS Driver_2,
    c1.constructor_name AS Constructor,
    count(r) AS Shared_Races,
    sum(
        CASE WHEN pos1 < pos2
        THEN 1 ELSE 0 END
    ) AS Driver_1_Ahead,
    sum(
        CASE WHEN pos2 < pos1
        THEN 1 ELSE 0 END
    ) AS Driver_2_Ahead

ORDER BY Shared_Races DESC, Constructor ASC
LIMIT 20
"""

CYPHER_TEMPLATES["race_result"] = """
MATCH (r:Race {raceId: $raceId})
-[:AT_CIRCUIT]->(c:Circuit)

MATCH (res:Result)
-[:FOR_RACE]->(r)

MATCH (res)-[:BY_DRIVER]->(d:Driver)

WHERE res.positionOrder <= 3

RETURN
    r.name AS Race,
    r.year AS Year,
    c.circuit_name AS Circuit,
    d.forename + ' ' + d.surname AS Driver,
    res.positionOrder AS Position

ORDER BY Position ASC
LIMIT 3
"""

CYPHER_TEMPLATES["qualifying_grid_race"] = """
MATCH (r:Race {raceId: $raceId})

MATCH (q:Qualifying)-[:FOR_RACE]->(r)
MATCH (q)-[:BY_DRIVER]->(d:Driver)

WHERE $driverId IS NULL
   OR d.driverId = $driverId

OPTIONAL MATCH (res:Result)-[:FOR_RACE]->(r),
               (res)-[:BY_DRIVER]->(d)

RETURN
    r.name AS Race,
    r.year AS Year,
    d.forename + ' ' + d.surname AS Driver,
    q.position AS Qualifying_Position,
    q.q1 AS Q1,
    q.q2 AS Q2,
    q.q3 AS Q3,
    res.grid AS Grid,
    res.positionOrder AS Finish_Position,
    CASE
        WHEN res.grid > 0
        THEN res.grid - res.positionOrder
        ELSE null
    END AS Places_Gained

ORDER BY Qualifying_Position ASC, Driver ASC
LIMIT 30
"""

CYPHER_TEMPLATES["qualifying_grid_q3"] = """
MATCH (d:Driver {driverId: $driverId})
<-[:BY_DRIVER]-(q:Qualifying)
-[:FOR_RACE]->(r:Race)

WHERE r.year = $year

RETURN
    d.forename + ' ' + d.surname AS Driver,
    r.year AS Year,
    sum(CASE WHEN q.q3 IS NOT NULL AND q.q3 CONTAINS ":"
             THEN 1 ELSE 0 END) AS Q3_Appearances
"""

CYPHER_TEMPLATES["pit_stop_fastest"] = """
MATCH (r:Race {raceId: $raceId})

MATCH (p:PitStop)-[:FOR_RACE]->(r)
MATCH (p)-[:BY_DRIVER]->(d:Driver)

RETURN
    r.name AS Race,
    r.year AS Year,
    d.forename + ' ' + d.surname AS Driver,
    p.stop AS Stop_Number,
    p.lap AS Lap,
    p.duration AS Duration,
    p.milliseconds AS Milliseconds

ORDER BY Milliseconds ASC, Driver ASC, Stop_Number ASC
LIMIT 50
"""

CYPHER_TEMPLATES["pit_stop_driver_count"] = """
MATCH (r:Race {raceId: $raceId})
MATCH (res:Result)-[:FOR_RACE]->(r)
MATCH (res)-[:BY_DRIVER]->(d:Driver {driverId: $driverId})
WHERE EXISTS { MATCH (:PitStop)-[:FOR_RACE]->(r) }
WITH DISTINCT r, d
OPTIONAL MATCH (p:PitStop)-[:FOR_RACE]->(r), (p)-[:BY_DRIVER]->(d)
RETURN r.name AS Race, r.year AS Year,
       d.forename + ' ' + d.surname AS Driver,
       count(p) AS Pit_Stops
"""

CYPHER_TEMPLATES["pit_stop_most"] = """
MATCH (r:Race {raceId: $raceId})

MATCH (p:PitStop)-[:FOR_RACE]->(r)
MATCH (p)-[:BY_DRIVER]->(d:Driver)

WITH
    r,
    d,
    count(p) AS Pit_Stops

ORDER BY Pit_Stops DESC, d.driverId ASC

RETURN
    r.name AS Race,
    r.year AS Year,
    d.forename + ' ' + d.surname AS Driver,
    Pit_Stops

LIMIT 10
"""

CYPHER_TEMPLATES["season_history_team_changes"] = """
MATCH (a:Race {year: $start_year})
WITH count(a) AS first_count
MATCH (b:Race {year: $end_year})
WITH first_count, count(b) AS second_count
WHERE first_count > 0 AND second_count > 0
CALL {
    MATCH (d:Driver)<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(r:Race)
    MATCH (res)-[:FOR_CONSTRUCTOR]->(c:Constructor)

    WHERE r.year IN [$start_year, $end_year]

    WITH d, r.year AS year, c.constructorId AS constructorId, count(res) AS Entries
    ORDER BY d.driverId, year, Entries DESC, constructorId ASC

    WITH d, year, collect(constructorId)[0] AS primaryConstructor

    WITH d,
         max(CASE WHEN year = $start_year THEN primaryConstructor END) AS firstConstructor,
         max(CASE WHEN year = $end_year THEN primaryConstructor END) AS secondConstructor

    WHERE firstConstructor IS NOT NULL
      AND secondConstructor IS NOT NULL
      AND firstConstructor <> secondConstructor

    WITH d ORDER BY d.driverId ASC
    RETURN
        count(d) AS Drivers_Changed,
        collect(d.forename + ' ' + d.surname) AS Drivers
}
RETURN Drivers_Changed, Drivers
LIMIT 1
"""

CYPHER_TEMPLATES["season_history_points_leader"] = """
MATCH (d:Driver)<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(r:Race)
WHERE r.year = $year
WITH d, sum(res.points) AS Points
WITH max(Points) AS best,
     collect({Driver: d.forename + ' ' + d.surname, Points: Points}) AS rankings
UNWIND [row IN rankings WHERE row.Points = best] AS row
RETURN row.Driver AS Driver, row.Points AS Points
ORDER BY Driver ASC
LIMIT 50
"""

CYPHER_TEMPLATES["season_history_driver_count"] = """
MATCH (d:Driver)<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(r:Race)
WHERE r.year = $year
WITH r.year AS Season, count(DISTINCT d) AS Drivers
RETURN Drivers
"""

CYPHER_TEMPLATES["season_history_driver_teams"] = """
MATCH (d:Driver {driverId: $driverId})
<-[:BY_DRIVER]-(res:Result)
-[:FOR_RACE]->(r:Race)

MATCH (res)-[:FOR_CONSTRUCTOR]->(c:Constructor)

WHERE r.year = $year
WITH d, c ORDER BY c.constructor_name ASC

RETURN
    d.forename + ' ' + d.surname AS Driver,
    collect(DISTINCT c.constructor_name) AS Constructors
"""

CYPHER_TEMPLATES["pit_stop_average"] = """
MATCH (d:Driver {driverId: $driverId})
<-[:BY_DRIVER]-(p:PitStop)
-[:FOR_RACE]->(r:Race)

WHERE r.year = $year

WITH
    d,
    r,
    count(p) AS Stops_Per_Race

RETURN
    d.forename + ' ' + d.surname AS Driver,
    $year AS Year,
    round(avg(toFloat(Stops_Per_Race)), 2) AS Avg_Pit_Stops
"""
# Separate grid-gain ranking: do not confuse qualifying order with places gained.
CYPHER_TEMPLATES["qualifying_grid_gains"] = """
MATCH (r:Race {raceId: $raceId})<-[:FOR_RACE]-(res:Result)-[:BY_DRIVER]->(d:Driver)
WHERE res.grid > 0 AND res.position IS NOT NULL
RETURN r.name AS Race, r.year AS Year, d.forename + ' ' + d.surname AS Driver,
res.grid AS Grid, res.positionOrder AS Finish_Position,
res.grid - res.positionOrder AS Places_Gained
ORDER BY Places_Gained DESC, Driver ASC
LIMIT 30
"""

# Driver-specific circuit statistics are distinct from circuit inventory and whole-season totals.
# Retain the Milestone 2 convention of excluding non-start records.
CYPHER_TEMPLATES["driver_circuit_before_year"] = """
MATCH (d:Driver {driverId: $driverId})<-[:BY_DRIVER]-(res:Result)
-[:FOR_RACE]->(r:Race)-[:AT_CIRCUIT]->(c:Circuit {circuitId: $circuitId})
MATCH (res)-[:HAS_STATUS]->(s:Status)
WHERE r.year < $year AND NOT s.status IN ['Did not qualify', 'Did not prequalify', 'Withdrew']
RETURN d.forename + ' ' + d.surname AS Driver, c.circuit_name AS Circuit,
       $year AS Before_Year, count(DISTINCT r) AS Starts,
       sum(CASE WHEN res.position = 1 THEN 1 ELSE 0 END) AS Wins,
       sum(CASE WHEN res.positionOrder <= 3 THEN 1 ELSE 0 END) AS Podiums,
       sum(res.points) AS Points, round(avg(toFloat(res.positionOrder)), 2) AS Avg_Finish
"""
CYPHER_TEMPLATES["driver_circuit_in_year"] = """
MATCH (d:Driver {driverId: $driverId})<-[:BY_DRIVER]-(res:Result)
-[:FOR_RACE]->(r:Race)-[:AT_CIRCUIT]->(c:Circuit {circuitId: $circuitId})
MATCH (res)-[:HAS_STATUS]->(s:Status)
WHERE r.year = $year AND NOT s.status IN ['Did not qualify', 'Did not prequalify', 'Withdrew']
RETURN d.forename + ' ' + d.surname AS Driver, c.circuit_name AS Circuit,
       $year AS Year, count(DISTINCT r) AS Starts,
       sum(CASE WHEN res.position = 1 THEN 1 ELSE 0 END) AS Wins,
       sum(CASE WHEN res.positionOrder <= 3 THEN 1 ELSE 0 END) AS Podiums,
       sum(res.points) AS Points, round(avg(toFloat(res.positionOrder)), 2) AS Avg_Finish
"""
