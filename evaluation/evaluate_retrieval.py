"""Run from the project root. Gold queries use manually specified templates and IDs, not inferred routing."""
import csv, json, re
from pathlib import Path
from collections import Counter
from preprocessing.pipeline import preprocess_message
from preprocessing.entity_extractor import extract_entities, validate_entities
from retrieval.retriever import retrieve
from retrieval.cypher_templates import CYPHER_TEMPLATES
from retrieval.graph_client import run_query, close_driver

ROOT=Path(__file__).resolve().parent

def canonical(rows):
    def normalize(x):
        if isinstance(x,dict): return {k:normalize(v) for k,v in x.items()}
        if isinstance(x,list): return sorted([normalize(v) for v in x],key=lambda v:json.dumps(v,sort_keys=True,default=str))
        return x
    return normalize(rows)

def evaluate_case(case):
    question=case['question']; gold_template=case['expected_template']; gold_params=json.loads(case['parameters'])
    gold=run_query(CYPHER_TEMPLATES[gold_template],gold_params) if gold_template else []
    processed=preprocess_message(question,method='rule')
    # Isolated cache simulation for the two follow-up fixtures. Person 4 must test the actual UI cache separately.
    if case['previous_question']:
        previous=preprocess_message(case['previous_question'],method='rule')
        intent=previous['intent']; entities=dict(previous['entities']); entities.update(extract_entities(question))
        question_for_route=case['previous_question']
        processed={'intent':intent,'entities':entities,**validate_entities(intent,entities,question_for_route)}
    else: question_for_route=question
    status=processed['status']; result={'status':status,'results':[]}
    if status=='ok': result=retrieve(processed['intent'],processed['entities'],question_for_route)
    status=result['status']; template=result.get('template',''); params=result.get('parameters',{})
    correct_status=status==case['expected_status']
    correct_route=not gold_template or (template==gold_template and params==gold_params)
    correct_facts=canonical(result.get('results',[]))==canonical(gold)
    passed=correct_status and correct_route and correct_facts
    stage='' if passed else ('intent/entity' if processed['status']!='ok' or (gold_template and not template) else 'query/routing')
    return {**case,'actual_status':status,'actual_intent':processed.get('intent'),'actual_template':template,'actual_parameters':json.dumps(params,default=str),'gold_facts':json.dumps(gold,default=str,ensure_ascii=False),'retrieved_facts':json.dumps(result.get('results',[]),default=str,ensure_ascii=False),'passed':passed,'failure_stage':stage}

def main():
    rows=[]
    try:
        with (ROOT/'qa_test_set.csv').open() as f:
            for case in csv.DictReader(f):
                try: result=evaluate_case(case)
                except Exception as exc: result={**case,'passed':False,'failure_stage':'execution','actual_status':'error','error':type(exc).__name__}
                rows.append(result); print(case['id'], 'PASS' if result['passed'] else 'FAIL',case['question'],result.get('actual_status'))
    finally: close_driver()
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (ROOT/'qa_results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader();w.writerows(rows)
    count=sum(r['passed'] for r in rows)
    report=['# Retrieval evaluation',f'Passed {count}/{len(rows)} ({count/len(rows):.1%}).','Gold facts retrieved from manually selected parameterized templates at evaluation time. This checks routing and row agreement, not independent factual correctness or LLM quality.','Follow-up fixtures use a simulated cache; production cache requires Person 4 integration.','## Failures by stage',str(dict(Counter(r['failure_stage'] for r in rows if not r['passed'])))]
    for r in rows:
        if not r['passed']: report.append(f"- Q{r['id']}: {r['question']} — expected {r['expected_status']}/{r['expected_template']}; got {r.get('actual_status')}/{r.get('actual_template','')}. Stage: {r['failure_stage']}.")
    (ROOT/'retrieval_evaluation_report.md').write_text('\n\n'.join(report)+'\n');print(f'QA: {count}/{len(rows)} passed')
if __name__=='__main__':main()
