"""Live integration smoke test of cache and routing; no Groq calls."""
from ui.session import fresh,turn
from retrieval.graph_client import close_driver

def main():
    state=fresh();n=0
    def check(q,status='ok',params=None):
        nonlocal n
        r=turn(q,state)['retrieval'];assert r['status']==status,(q,r)
        if params:assert all(r.get('parameters',{}).get(k)==v for k,v in params.items()),(q,r)
        n+=1;print('PASS',q,r['status'],r.get('parameters',{}))
    try:
        check('How many wins did Lewis Hamilton have in 2021?',params={'driverId':1,'year':2021})
        check('And in 2020?',params={'driverId':1,'year':2020})
        check('Who won the Champions League?','out_of_scope')
        check('2022?',params={'driverId':1,'year':2022})
        check('What about Norris?',params={'driverId':846,'year':2022})
        check('How many points did he score in 2019?',params={'driverId':846,'year':2019})
        state=fresh();check('How many wins did Schumacher have in 2000?','clarification_required')
        check('Michael Schumacher',params={'driverId':30,'year':2000})
        state=fresh();check('How many wins did Lewis Hamilton have?','missing_entities')
        check('2020',params={'driverId':1,'year':2020})
        state=fresh();check('Who took pole at Monaco?','clarification_required');check('2019',params={'raceId':1015})
        state=fresh();check('Predict Norris at the 2024 Miami Grand Prix.','prediction_route')
        print(f'Session integration: {n}/{n} passed')
    finally:close_driver()
if __name__=='__main__':main()
