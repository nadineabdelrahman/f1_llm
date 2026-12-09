"""Additional live query tests for the final small patch; original 43 QA fixtures stay unchanged."""
from retrieval.graph_client import run_query, close_driver
from retrieval.cypher_templates import CYPHER_TEMPLATES


def main():
    try:
        # A season pair that cannot exist in the original graph must not report a real zero.
        assert not run_query(CYPHER_TEMPLATES['season_history_team_changes'], {'start_year': 2020, 'end_year': 2040})
        assert run_query(CYPHER_TEMPLATES['season_history_team_changes'], {'start_year': 2020, 'end_year': 2020})[0]['Drivers_Changed'] == 0
        print('PASS missing season versus valid zero team changes')
        # Select a real qualifying season with records but no Q3 times; do not hand-pick a gold number.
        rows = run_query('''MATCH (q:Qualifying)-[:BY_DRIVER]->(d:Driver), (q)-[:FOR_RACE]->(r:Race)
            WITH d,r.year AS year,count(q) AS entries,
              sum(CASE WHEN q.q3 IS NOT NULL AND q.q3 CONTAINS ':' THEN 1 ELSE 0 END) AS n
            WHERE entries > 0 AND n = 0 AND year >= 2006
            RETURN d.driverId AS driverId,year ORDER BY year DESC,driverId ASC LIMIT 1''')
        assert rows, 'No suitable zero-Q3 fixture in this dataset'
        got = run_query(CYPHER_TEMPLATES['qualifying_grid_q3'], rows[0])
        assert got and got[0]['Q3_Appearances'] == 0
        print('PASS qualifying records with zero Q3 appearances')
        # Select an entry in a race with some pit-stop records, but no stops for that driver.
        rows = run_query('''MATCH (r:Race)<-[:FOR_RACE]-(res:Result)-[:BY_DRIVER]->(d:Driver)
            WHERE EXISTS { MATCH (:PitStop)-[:FOR_RACE]->(r) }
            AND NOT EXISTS { MATCH (p:PitStop)-[:FOR_RACE]->(r), (p)-[:BY_DRIVER]->(d) }
            RETURN DISTINCT r.raceId AS raceId,d.driverId AS driverId
            ORDER BY raceId DESC,driverId ASC LIMIT 1''')
        assert rows, 'No suitable zero-pit-stop fixture in this dataset'
        got = run_query(CYPHER_TEMPLATES['pit_stop_driver_count'], rows[0])
        assert got and got[0]['Pit_Stops'] == 0
        print('PASS zero recorded pit stops for a known entry')
        # Exact example from the brief: verify cutoff and circuit scope against a separate gold count.
        from preprocessing.pipeline import preprocess_message
        from retrieval.retriever import retrieve
        question = 'How many wins did Lewis Hamilton have at Silverstone before 2020?'
        prep = preprocess_message(question, method='rule')
        assert prep['status'] == 'ok', prep
        result = retrieve(prep['intent'], prep['entities'], question)
        assert result['status'] == 'ok' and result['template'] == 'driver_circuit_before_year', result
        gold = run_query("""MATCH (d:Driver {driverId:1})<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(r:Race)-[:AT_CIRCUIT]->(c:Circuit {circuitId:9})
            MATCH (res)-[:HAS_STATUS]->(s:Status)
            WHERE r.year < 2020 AND res.position=1 AND NOT s.status IN ['Did not qualify','Did not prequalify','Withdrew']
            RETURN count(res) AS Wins""")
        assert result['results'][0]['Wins'] == gold[0]['Wins'], result
        print('PASS driver/circuit/cutoff question from brief')
        question = 'How many wins did Lewis Hamilton have at Silverstone in 2020?'
        prep = preprocess_message(question, method='rule')
        assert prep['status'] == 'ok', prep
        result = retrieve(prep['intent'], prep['entities'], question)
        assert result['status'] == 'ok' and result['template'] == 'driver_circuit_in_year', result
        gold = run_query("""MATCH (:Driver {driverId:1})<-[:BY_DRIVER]-(res:Result)-[:FOR_RACE]->(r:Race)-[:AT_CIRCUIT]->(:Circuit {circuitId:9})
            MATCH (res)-[:HAS_STATUS]->(s:Status)
            WHERE r.year = 2020 AND res.position=1 AND NOT s.status IN ['Did not qualify','Did not prequalify','Withdrew']
            RETURN count(res) AS Wins""")
        assert result['results'][0]['Wins'] == gold[0]['Wins'], result
        print('PASS driver/circuit/single-season question')
        print('Query edge cases: 5/5 passed')
    finally:
        close_driver()

if __name__ == '__main__':
    main()
