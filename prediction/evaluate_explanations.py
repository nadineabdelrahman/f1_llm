"""Evaluate the same five cases already used in test_prediction, with live SHAP and KG evidence."""
import json, csv, math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from prediction.predictor import load_data, get_driver_race_features, predict_podium
from prediction.explainer import explain_prediction, create_shap_plot
from prediction.graph_context import get_prediction_context
from retrieval.graph_client import close_driver

OUT=Path(__file__).resolve().parents[1]/'evaluation'/'prediction_results'
CASES=[(857,1128),(1,1134),(4,1102),(807,1134),(842,1133)]

def clean(x):
    if hasattr(x,'item'): x=x.item()
    if isinstance(x,float) and not math.isfinite(x): return None
    if isinstance(x,dict): return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [clean(v) for v in x]
    return x

def main():
    OUT.mkdir(parents=True,exist_ok=True); rows=[]
    try:
        for i,(driver,race) in enumerate(CASES,1):
            record={'case':i,'driverId':driver,'raceId':race,'status':'error'}
            try:
                source=load_data(); raw=source[(source.driverId==driver)&(source.raceId==race)].iloc[0]
                extracted=get_driver_race_features(driver,race)
                pred=predict_podium(extracted['features'],validate=False)
                exp=explain_prediction(extracted['features'])
                ctx=get_prediction_context(driver,race,int(raw.constructorId))
                cutoff=ctx.get('data_cutoff'); dates=[r['Date'] for r in ctx.get('driver_recent_form',[]) if r.get('Date')]
                for key in ('driver_circuit_history','constructor_season_history'):
                    dates.extend(r['Last_Race_Date'] for r in ctx.get(key,[]) if r.get('Last_Race_Date'))
                verified=bool(cutoff and ctx.get('status')=='ok' and all(str(d)<str(cutoff) for d in dates))
                same=abs(exp['probability']-pred['probability'])<1e-6
                fig=create_shap_plot(exp); fig.savefig(OUT/f'case_{i}_shap.png',dpi=150,bbox_inches='tight');plt.close(fig)
                record.update(probability=pred['probability'],threshold=pred['threshold'],predicted_class=pred['predicted_class'],actual_podium=extracted['actual_podium'],actual_finish=int(raw.positionOrder),correct=pred['predicted_class']==extracted['actual_podium'],additivity_passed=exp['additivity_passed'],probability_matches=same,cutoff_verified=verified,additivity_error=exp['additivity_error'],status='ok' if same and exp['additivity_passed'] and verified else 'check')
                evidence={**record,'prediction':pred,'explanation':{k:v for k,v in exp.items() if k!='explanation'},'pre_race_context':ctx}
                (OUT/f'case_{i}.json').write_text(json.dumps(clean(evidence),indent=2,default=str,allow_nan=False))
            except Exception as exc: record['error']=f'{type(exc).__name__}: {exc}'
            rows.append(record); print(record,flush=True)
    finally:close_driver()
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/'summary.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    print('Explanation cases verified:',sum(r['status']=='ok' for r in rows),'/',len(rows))
    print('Correct predictions:',sum(bool(r.get('correct')) for r in rows),'/',len(rows))
if __name__=='__main__':main()
