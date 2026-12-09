//1. Query 1
MATCH (d:Driver)<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(r:Race)
WHERE r.year = 2021
WITH d,
     sum(res.points) AS Points,
     sum(CASE WHEN res.position = 1 THEN 1 ELSE 0 END) AS Wins
RETURN d.forename + ' ' + d.surname AS Driver,
       Points,
       Wins
ORDER BY Points DESC, Wins DESC

//2. Query 2
MATCH (c:Constructor)<-[:FOR_CONSTRUCTOR]-(res:Result)-[:FOR_RACE]->(r:Race)
MATCH (res)-[:HAS_STATUS]->(s:Status)
WHERE r.year >= 2014 AND r.year <= 2021
WITH c,
     count(res) AS Entries,
     sum(
         CASE
             WHEN s.status = 'Finished'
                  OR s.status STARTS WITH '+'
             THEN 1
             ELSE 0
         END
     ) AS Classified
WHERE Entries >= 100
RETURN c.constructor_name AS Constructor,
       Entries,
       Classified,
       toFloat(Classified) / Entries AS Reliability
ORDER BY Reliability DESC

//3. Query 3
MATCH (h:Driver {driverId: 1})<-[:BY_DRIVER]-(hr:Result)-[:FOR_RACE]->(r:Race)
MATCH (b:Driver {driverId: 822})<-[:BY_DRIVER]-(br:Result)-[:FOR_RACE]->(r)
MATCH (hr)-[:FOR_CONSTRUCTOR]->(c:Constructor)<-[:FOR_CONSTRUCTOR]-(br)
WITH c,
     r,
     min(hr.positionOrder) AS hPos,
     min(br.positionOrder) AS bPos
RETURN c.constructor_name AS Constructor,
       count(r) AS Shared_Races,
       sum(CASE WHEN hPos < bPos THEN 1 ELSE 0 END) AS Hamilton_Ahead,
       sum(CASE WHEN bPos < hPos THEN 1 ELSE 0 END) AS Bottas_Ahead
ORDER BY Shared_Races DESC

//4. Query 4
MATCH (d:Driver)<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(r:Race)-[:AT_CIRCUIT]->(c:Circuit {circuitId: 6})
MATCH (res)-[:HAS_STATUS]->(s:Status)
WHERE r.date < date('2020-01-01')
  AND NOT s.status IN [
      'Did not qualify',
      'Did not prequalify',
      'Withdrew'
  ]
WITH d,
     count(DISTINCT r) AS Starts,
     round(avg(toFloat(res.positionOrder)), 2) AS Avg_Finish,
     sum(CASE WHEN res.position = 1 THEN 1 ELSE 0 END) AS Wins
WHERE Starts >= 5
RETURN d.forename + ' ' + d.surname AS Driver,
       Starts,
       Avg_Finish,
       Wins
ORDER BY Avg_Finish ASC, Wins DESC

//5. Query 5
MATCH (d:Driver)<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(r:Race)
MATCH (res)-[:FOR_CONSTRUCTOR]->(c:Constructor)
WHERE r.year IN [2020, 2021]
WITH d,
     r.year AS year,
     c.constructorId AS constructorId,
     count(res) AS Entries
ORDER BY d.driverId, year, Entries DESC, constructorId ASC
WITH d,
     year,
     collect(constructorId)[0] AS primaryConstructor
WITH d,
     max(CASE WHEN year = 2020 THEN primaryConstructor END) AS primary2020,
     max(CASE WHEN year = 2021 THEN primaryConstructor END) AS primary2021
WHERE primary2020 IS NOT NULL
  AND primary2021 IS NOT NULL
  AND primary2020 <> primary2021
WITH d.forename + ' ' + d.surname AS Driver
ORDER BY Driver
WITH collect(Driver) AS Drivers
RETURN size(Drivers) AS Drivers_Changed,
       Drivers