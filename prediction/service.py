"""Integration entry point for Persons 3 and 4; no target outcome in LLM context."""
import math
from prediction.predictor import predict_podium, get_driver_race_features, load_data
from prediction.explainer import explain_prediction
from prediction.graph_context import get_prediction_context

def json_safe(x):
    if hasattr(x,'item'): x=x.item()
    if isinstance(x,float) and not math.isfinite(x): return None
    if isinstance(x,dict): return {k:json_safe(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [json_safe(v) for v in x]
    return x

def prediction_service(features, driver_id=None, race_id=None, constructor_id=None):
    result=predict_podium(features,validate=True)
    if result['status']!='ok':return result
    exp=explain_prediction(features)
    if not exp['additivity_passed'] or abs(exp['probability']-result['probability'])>1e-6:
        return {'status':'explanation_error','message':'Explanation does not reconstruct the scored probability.'}
    context={}
    if all(v is not None for v in (driver_id,race_id,constructor_id)):
        # Avoid mixing edited category fields with unrelated historical evidence.
        try: matches=int(features['driverId_category'])==int(driver_id) and int(features['constructorId_category'])==int(constructor_id)
        except (ValueError,TypeError,KeyError):matches=False
        if matches:
            try:context=get_prediction_context(driver_id,race_id,constructor_id)
            except Exception:context={'status':'unavailable'}
    llm_context=json_safe({'prediction':result,'explanation':{k:v for k,v in exp.items() if k!='explanation'},'pre_race_context':context})
    actual=None
    if driver_id is not None and race_id is not None:
        data=load_data(); rows=data[(data.driverId==int(driver_id))&(data.raceId==int(race_id))]
        if not rows.empty:actual=int(rows.iloc[0].positionOrder)
    return {'status':'ok','prediction':result,'llm_context':llm_context,'shap_result':exp,'actual_finish':actual}
