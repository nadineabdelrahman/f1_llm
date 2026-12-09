"""Pure session controller; no Streamlit dependency."""
import re
from preprocessing.pipeline import preprocess_message
from preprocessing.entity_extractor import extract_entities, validate_entities
from retrieval.retriever import retrieve

REFUSAL='I do not have the knowledge to answer that question.'
def fresh(): return {'entities':{},'intent':None,'question':'','pending':None}
def turn(text,state,method='rule'):
    p=preprocess_message(text,method=method); intent=p.get('intent'); new=p.get('entities',{}) or extract_entities(text)
    pending=state.get('pending'); short=bool(re.match(r'^(?:and\b|what about\b|how about\b|\d{4}\s*\??$)',text.strip(),re.I)); pronoun=bool(re.search(r'\b(he|his|they|their|that driver|that team)\b',text,re.I))
    slot_reply=bool(pending and new and intent in ('out_of_scope',None))
    follow=bool(state.get('intent') and (short or pronoun or slot_reply))
    if pending and (slot_reply or short or pronoun):
        base=pending; intent=base['intent']; route=base['question']; entities=dict(base['entities'])
    elif follow:
        base=state; entities=dict(base['entities']); route=state['question'] if intent in (None,'out_of_scope') else text; intent=state['intent'] if intent in (None,'out_of_scope') else intent
    else: entities={}; route=text
    if intent in (None,'out_of_scope'):
        return {'intent':intent,'entities':{},'route':text,'retrieval':{'status':p.get('status','out_of_scope'),'results':[],'message':p.get('message',REFUSAL)}}
    if 'year' in new or 'start_year' in new:
        for k in ('year','start_year','end_year'):entities.pop(k,None)
        if 'race' not in new and entities.get('race',{}).get('race'):
            resolved=extract_entities(entities['race']['race']+' '+str(new.get('year',''))); entities.pop('race',None); entities.update({k:v for k,v in resolved.items() if k=='race'})
    if 'driver' in new and 'drivers' not in new: entities.pop('drivers',None)
    entities.update(new)
    if intent=='head_to_head':entities.pop('driver',None)
    # Re-extract a race after clarification, using the original named GP and supplied year.
    if entities.get('race',{}).get('status')=='ambiguous' and 'year' in entities:
        resolved=extract_entities(route+' '+str(entities['year']));
        if resolved.get('race',{}).get('status')=='ok':entities['race']=resolved['race']
    validation=validate_entities(intent,entities,route)
    if validation['status']!='ok':
        state['pending']={'intent':intent,'question':route,'entities':entities}
        result={**validation,'results':[]}
        if validation.get('options'):result['message']=validation.get('message','Please clarify.')+' Options: '+', '.join(map(str,validation['options']))
    else:
        state.update(intent=intent,question=route,entities=entities,pending=None)
        result={'status':'prediction_route','results':[]} if intent=='podium_prediction' else retrieve(intent,entities,route)
    return {'intent':intent,'entities':entities,'route':route,'retrieval':result}
