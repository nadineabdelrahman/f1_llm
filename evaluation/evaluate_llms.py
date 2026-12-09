"""Run from milestone3: python -m evaluation.evaluate_llms. No fabricated API results."""
import argparse, csv, hashlib, json, re, statistics, time, unicodedata
from collections import defaultdict
from pathlib import Path
from llm.service import MODELS, IMPROVEMENTS, REFUSAL, generate, key, qa_context, prediction_context, dumps

ROOT=Path(__file__).resolve().parents[1]
EVAL=ROOT/'evaluation'; OUT=EVAL/'llm_results'
# Each fixture has an explicit answer target (column names, not handwritten facts).
TARGETS={1:['Wins'],2:['Podiums'],3:['Points'],4:['Avg_Finish'],5:['Races_Held'],6:['Location','Country'],7:['Seasons'],8:['Races_Held'],9:['Reliability'],10:['Points'],11:['Wins'],12:['Classified'],13:['Driver_1','Driver_2','Driver_1_Ahead','Driver_2_Ahead','Shared_Races'],14:['Driver_1','Driver_2','Driver_1_Ahead','Driver_2_Ahead','Shared_Races'],15:['Driver_1','Driver_2','Driver_1_Ahead','Driver_2_Ahead','Shared_Races'],16:['Driver_1','Driver_2','Driver_1_Ahead','Driver_2_Ahead','Shared_Races'],17:['Driver'],18:['Driver'],19:['Circuit'],20:['Circuit'],21:['Driver'],22:['Q3_Appearances'],23:['Driver','Places_Gained'],24:['Grid'],25:['Driver','Duration'],26:['Pit_Stops'],27:['Driver','Pit_Stops'],28:['Avg_Pit_Stops'],29:['Drivers'],30:['Driver','Points'],31:['Drivers'],32:['Constructors'],41:['Wins'],42:['Podiums']}
FEATURE_ALIASES={'grid':['starting grid','grid position','grid'],'qualifying_position':['qualifying position','qualifying'],'q1_relative_gap':['q1 relative gap','q1 gap'],'driver_podium_last5':['recent podium','podium rate','last five podium'],'driver_finish_last5':['recent finish','average finish'],'driver_points_last5':['recent points','recent driver points','points last five','points in the last five'],'driver_prior_starts':['previous starts','prior starts','career starts'],'constructor_podium_last5':['constructor podium','team podium'],'driver_standing_points':['driver standing points','driver championship points'],'driver_standing_position':['driver standing','driver championship position'],'driver_standing_wins':['driver standing wins','driver wins'],'constructor_standing_points':['constructor standing points','team championship points'],'constructor_standing_position':['constructor standing','team standing','constructor championship position'],'constructor_standing_wins':['constructor standing wins','team wins'],'circuit_prior_podium_rate':['circuit podium rate','podium history at the circuit'],'age':['age'],'home_race':['home race'],'round':['race round','round'],'driverId_category':['driver id','driver identity'],'constructorId_category':['constructor id','constructor identity','team identity'],'circuitId_category':['circuit id','circuit identity'],'grid_nonstandard':['nonstandard grid','non-standard grid']}

def norm(s):return ' '.join(unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().lower().replace('_',' ').split())
def scalars(obj):
    if isinstance(obj,dict):
        for v in obj.values():yield from scalars(v)
    elif isinstance(obj,(list,tuple)):
        for v in obj:yield from scalars(v)
    elif obj is not None:yield obj

def numbers(s):
    # Ignore digits inside feature labels (Q3, last5); accept ordinary decimals and comma groups.
    return [float(x.replace(',','')) for x in re.findall(r'(?<![\w.])[+-]?\d+(?:,\d{3})*(?:\.\d+)?(?![\w.])',str(s))]

def near(n,allowed):return any(abs(n-x)<1e-8 for x in allowed)
def has_value(answer,value,field=''):
    if isinstance(value,(int,float)) and not isinstance(value,bool):
        candidates=[float(value)]
        if field=='Reliability':candidates.append(round(value*100,4))
        if field=='percentage':candidates += [round(value,1),round(value,2)]
        return any(near(n,candidates) for n in numbers(answer))
    s=norm(value); a=norm(answer)
    if not s:return True
    if re.fullmatch(r'\d+(\.\d+)?',s):return has_value(answer,float(s))
    return s in a

def target_values(i,rows):
    if not rows:return []
    if i==17:rows=[r for r in rows if r.get('Position')==1]
    elif i==21:rows=[r for r in rows if r.get('Qualifying_Position')==1]
    elif i in (23,25,27):
        field={23:'Places_Gained',25:'Milliseconds',27:'Pit_Stops'}[i]; values=[r[field] for r in rows if r.get(field) is not None]
        if values:
            extreme=min(values) if i==25 else max(values); rows=[r for r in rows if r.get(field)==extreme]
    elif i not in (18,13,14,15,16):rows=rows[:1]
    return [(f,v) for r in rows for f in TARGETS.get(i,[]) for v in scalars(r.get(f))]

def build_cases():
    # Person 2 already independently executes gold and retrieved queries. Reuse its saved results,
    # never run a model-specific retrieval. Verify no fixture was omitted.
    path=EVAL/'qa_results.csv'
    with path.open(encoding='utf8') as f: qa=list(csv.DictReader(f))
    if len(qa)<43:raise SystemExit('Run python -m evaluation.evaluate_retrieval first (43 cases required).')
    from preprocessing.pipeline import preprocess_message
    from preprocessing.entity_extractor import extract_entities
    cases=[]
    for r in qa:
        i=int(r['id']); status=r['actual_status']; expected=r['expected_status']
        if status=='prediction_route':continue # handled by five actual explanation cases below
        if not r.get('gold_facts') or not r.get('retrieved_facts'):raise SystemExit('QA evidence missing: rerun retrieval evaluation.')
        question=r['question']; previous=r.get('previous_question','')
        processed=preprocess_message(previous or question,method='rule')
        entities=dict(processed.get('entities',{}))
        if previous:entities.update(extract_entities(question))
        retrieved=json.loads(r['retrieved_facts']); gold=json.loads(r['gold_facts'])
        context=qa_context(question,r.get('actual_intent') or processed.get('intent'),entities,{'status':status,'template':r.get('actual_template'),'parameters':json.loads(r.get('actual_parameters') or '{}'),'results':retrieved,'message':processed.get('validation',{}).get('message','') if status in ('missing_entities','clarification_required') else ''},previous)
        cases.append({'id':f'Q{i}','kind':'qa','question':question,'context':context,'expected_status':expected,'targets':target_values(i,gold),'qualitative':i<=32 or 37<=i<=40})
    for i in range(1,6):
        evidence=json.loads((EVAL/'prediction_results'/f'case_{i}.json').read_text())
        if evidence.get('status')!='ok' or not evidence.get('cutoff_verified'):raise SystemExit(f'Prediction evidence {i} is not verified.')
        context=prediction_context(evidence)
        context['question']='Explain the podium prediction and its strongest local contributions.'
        cases.append({'id':f'P{i}','kind':'prediction','question':context['question'],'context':context,'expected_status':'ok','targets':[],'qualitative':i<=4})
    return cases

def name_catalog():
    names=set()
    for filename,columns in [('drivers.csv',('forename','surname')),('constructors.csv',('name',)),('circuits.csv',('name',))]:
        path=ROOT/'data'/filename
        if path.exists():
            with path.open(encoding='utf8') as f:
                for r in csv.DictReader(f):
                    name=norm(' '.join(r.get(c,'') for c in columns))
                    if len(name)>5 and (' ' in name or filename!='drivers.csv'):names.add(name)
    return names

def score(case,r,names):
    if r['status']!='ok':return dict.fromkeys(('correctness','faithfulness','refusal','fidelity'),None)
    a=r['raw_answer']; c=case['context']; exp=case['expected_status']; n=norm(a)
    refusal=any(x in n for x in ('do not have the knowledge','cannot answer','can not answer','no data','insufficient data','not enough information','unable to answer'))
    metrics={'correctness':None,'faithfulness':None,'refusal':None,'fidelity':None}
    if exp in ('out_of_scope','no_results'):
        metrics['refusal']=int(refusal);metrics['correctness']=int(refusal)
    elif exp in ('missing_entities','clarification_required'):
        metrics['correctness']=int('?' in a or any(x in n for x in ('clarify','specify','provide','which driver','which year')))
    elif case['kind']=='qa':
        targets=case['targets']; metrics['correctness']=int(all(has_value(a,v,f) for f,v in targets)) if targets else None
    else:
        p=c['prediction']; e=c['explanation']; pct=p['probability']*100
        pct_ok=any(abs(abs(v)-pct)<=0.55 for v in numbers(a))
        cls_ok=('not podium' in n or 'not finish on the podium' in n or 'non-podium' in n or 'no podium' in n) if not p['predicted_class'] else ('podium' in n and 'not podium' not in n and 'non-podium' not in n)
        metrics['correctness']=int(pct_ok and cls_ok)
        checks=[]
        for label in ('positive_features','negative_features'):
            for f in e.get(label,[])[:1]:
                aliases=[norm(f['feature'])]+FEATURE_ALIASES.get(f['feature'],[])
                found=any(alias in n for alias in aliases)
                amount=any(abs(abs(v)-abs(f['percentage_points']))<=0.15 for v in numbers(a))
                direction=any(word in n for word in (('up','increase','positive','boost','raise','higher') if label=='positive_features' else ('down','decrease','negative','reduce','lower','subtract')))
                checks.append(found and amount and direction)
        metrics['fidelity']=int(all(checks)) if checks else None
    # Conservative lexical screening, not a proof of semantic faithfulness. Human review is required.
    evidence_text=norm(dumps(c)); allowed=[]
    for v in scalars(c):
        if isinstance(v,(int,float)) and not isinstance(v,bool):
            for x in (float(v),float(v)*100):allowed.extend([x,round(x,3),round(x,2),round(x,1),round(x)])
        else:allowed.extend(numbers(v))
    unexpected_numbers=[x for x in numbers(a) if not near(x,allowed)]
    unexpected_names=[name for name in names if re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',n) and name not in evidence_text]
    metrics['faithfulness']=int(not unexpected_numbers and not unexpected_names)
    return metrics

def load_cache(path):
    result={}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r=json.loads(line); result[r['run_key']]=r
            except (ValueError,KeyError):continue
    return result

def run_style(cases,models,style,weakest,cache,names,delay):
    rows=[]
    for case in cases:
        for model in models:
            signature=hashlib.sha256(dumps([case['context'],model,style,weakest if style=='improved' else '']).encode()).hexdigest()
            existing=cache.get(signature)
            if existing and existing['status']=='ok':r=existing
            else:
                result=generate(case['context'],model,style,weakest,force=True)
                r={'run_key':signature,'case':case['id'],'kind':case['kind'],'question':case['question'],'qualitative':case['qualitative'],'expected_status':case['expected_status'],'context':case['context'],**result,**score(case,result,names)}
                with (OUT/'runs.jsonl').open('a',encoding='utf8') as f:f.write(dumps(r)+'\n')
                cache[signature]=r
                if delay:time.sleep(delay)
            rows.append(r);print(style,case['id'],model,r['status'],flush=True)
    return rows

def average(rows,field):
    vals=[r[field] for r in rows if r.get(field) is not None and r['status']=='ok'];return round(statistics.mean(vals),6) if vals else None

def write_csv(path,rows):
    if not rows:return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def summarize(rows,weakest):
    groups=defaultdict(list)
    for r in rows:groups[(r['model'],r['style'])].append(r)
    stats=[]
    for (model,style),rs in groups.items():
        stats.append({'model':model,'style':style,'attempted':len(rs),'successful':sum(r['status']=='ok' for r in rs),'api_errors':sum(r['status']!='ok' for r in rs),**{f:average(rs,f) for f in ('correctness','faithfulness','refusal','fidelity','latency','input_tokens','output_tokens')}})
    write_csv(OUT/'model_comparison.csv',stats)
    write_csv(OUT/'answers.csv',[{k:v for k,v in r.items() if k not in ('context','prompt','run_key')} for r in rows])
    # Preserve manual ratings if evaluation is rerun; rubric covers 40 cases/model for final style.
    path=OUT/'qualitative_ratings.csv'; old={}
    if path.exists():
        with path.open(encoding='utf8') as f:
            for r in csv.DictReader(f):old[(r['model'],r['case'],r['style'],r['answer'])]=r
    ratings=[]
    for r in rows:
        if r['style']!='improved' or not r['qualitative']:continue
        base={k:r[k] for k in ('model','case','style','question','answer','status')}
        base['context']=dumps(r['context']); prev=old.get((r['model'],r['case'],r['style'],r['answer']),{})
        for k in ('rater1_fluency','rater2_fluency','rater1_causal_flag','rater2_causal_flag','rater1_correctness','rater2_correctness','rater1_faithfulness','rater2_faithfulness','notes'):base[k]=prev.get(k,'')
        ratings.append(base);print('RATING ITEM:',r['model'],r['case'],r['question'],r['answer'],flush=True)
    write_csv(path,ratings)
    fields=['model','style','successful','attempted','correctness','faithfulness','refusal','fidelity','latency','input_tokens','output_tokens']
    report=['# LLM evaluation','All models receive identical frozen retrieved evidence per case. Gold targets come from independently selected Person 2 queries.','Correctness, faithfulness and fidelity here are automatic lexical proxies; human ratings are required for semantic claims. Failed API calls are excluded from quality and latency means and counted separately. Production refusals are deterministic; the experiment explicitly calls the LLM on refusal cases.','## Comparison','| '+' | '.join(fields)+' |','|'+'|'.join(['---']*len(fields))+'|']
    for s in stats:report.append('| '+' | '.join(str(s.get(k,'')) for k in fields)+' |')
    report+=['','## Before and after',f'Weakest pooled zero-shot quality metric: **{weakest}**. Improvement: {IMPROVEMENTS[weakest]}','The improved condition adds the targeted instruction to the few-shot prompt. Compare all three styles, including few-shot versus improved to isolate the additional instruction.']
    for m in dict.fromkeys(r['model'] for r in rows):
        vals={s['style']:s.get(weakest) for s in stats if s['model']==m};report.append(f'- {m}: {vals}')
    report+=['','## Error analysis','Review these examples against the saved context; the flags are screening signals rather than confirmed hallucinations.']
    for r in rows:
        if r['status']!='ok' or any(r.get(k)==0 for k in ('correctness','faithfulness','refusal','fidelity')):
            report.append(f"- {r['style']} / {r['model']} / {r['case']}: {r['status']}; flags: "+', '.join(k for k in ('correctness','faithfulness','refusal','fidelity') if r.get(k)==0)+f"; answer: {r['answer'][:400]}")
    report+=['','## Human evaluation','Two independent raters must complete qualitative_ratings.csv (40 cases per model). Fluency: 1 unreadable; 2 substantial problems; 3 understandable but awkward; 4 clear with minor issues; 5 natural and precise. Causal flag: 1 if feature association presented as causation, otherwise 0. Correctness/faithfulness: 1 pass, 0 fail, blank if not assessed. Do not rate API fallbacks as model answers.','## Remaining limitations','Lexical metrics cannot reliably detect wrong attribution, omitted nuance, paraphrased names or invented relationships; human review is necessary. Rate limits or unavailable models can leave incomplete samples. Five explanation cases are not a population-wide accuracy estimate.']
    (OUT/'llm_evaluation_report.md').write_text('\n'.join(report)+'\n',encoding='utf8')
    print('Saved:',OUT,'; qualitative items:',len(ratings))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--delay',type=float,default=2.1);parser.add_argument('--smoke',action='store_true');args=parser.parse_args()
    if not key():raise SystemExit('Missing GROQ_API_KEY. Set it before evaluation.')
    if len(set(MODELS))!=3:raise SystemExit('Configure three distinct models.')
    OUT.mkdir(parents=True,exist_ok=True); cases=build_cases();names=name_catalog();cache=load_cache(OUT/'runs.jsonl')
    if args.smoke:
        for m in MODELS:
            r=generate(cases[0]['context'],m,'zero_shot',force=True);print(m,r['status'],r['answer']);
        return
    zero=run_style(cases,MODELS,'zero_shot','faithfulness',cache,names,args.delay)
    if any(not any(r['model']==m and r['status']=='ok' for r in zero) for m in MODELS):raise SystemExit('At least one model failed every call. Check API access and rerun; successful calls are cached.')
    scores={f:average(zero,f) for f in IMPROVEMENTS}; scores={k:v for k,v in scores.items() if v is not None}
    weakest=min(scores,key=scores.get)
    few=run_style(cases,MODELS,'few_shot',weakest,cache,names,args.delay)
    improved=run_style(cases,MODELS,'improved',weakest,cache,names,args.delay)
    summarize(zero+few+improved,weakest)
    if any(r['status']!='ok' for r in zero+few+improved):print('Some API calls failed; rerun to retry failures. Do not report incomplete results as a complete comparison.')
if __name__=='__main__':main()
