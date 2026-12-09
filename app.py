import json, re, math, uuid
from pathlib import Path
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from ui.session import fresh, turn
from ui.evidence import race_graph
from llm.service import MODELS, qa_context, prediction_context, log_turn, generate
from prediction.predictor import load_model, load_data, get_driver_race_features
from prediction.service import prediction_service, json_safe
from prediction.explainer import create_shap_plot
from preprocessing.entity_extractor import drivers, races, constructors, circuits

st.set_page_config(page_title='F1 Graph-RAG',page_icon='🏁',layout='wide')
for k,v in {'cache':fresh(),'history':[],'view':'Chat','prefill':{},'revision':0,'prediction_result':None}.items():
    if k not in st.session_state:st.session_state[k]=v
s=st.session_state
if s.pop('next_view',None)=='Prediction':s.view='Prediction'
st.title('🏁 F1 Graph-RAG')
st.caption('Historical knowledge graph · original podium model · evidence-grounded explanations')
with st.sidebar:
    st.header('Session')
    if st.button('Clear conversation'):
        s.cache=fresh();s.history=[];s.prefill={};s.prefill_text='';s.prediction_result=None;s.revision+=1;st.rerun()
    st.radio('View',['Chat','Prediction'],key='view')
    a=st.selectbox('Model A',MODELS,index=1)
    b=st.selectbox('Model B',[m for m in MODELS if m!=a])
    style=st.selectbox('Prompt',['improved','few_shot','zero_shot'])
    method=st.selectbox('Intent classifier',['rule','embedding'])
    st.caption('Cached entities and intent')
    st.json(s.cache)

def answer_panel(r):
    st.caption(r['model'])
    if r.get('status')=='api_error':st.warning('API connection error')
    st.markdown(r['answer'])
    st.caption(f"Latency: {r.get('latency',0):.2f}s · input tokens: {r.get('input_tokens')} · output tokens: {r.get('output_tokens')}")

def render_turn(item):
    with st.chat_message('user'):st.write(item['question'])
    with st.chat_message('assistant'):
        result=item['retrieval']; status=result['status']
        if item.get('responses'):
            for col,r in zip(st.columns(2),item['responses']):
                with col:answer_panel(r)
        else:st.write(result.get('message','Open Prediction to complete the inputs.'))
        if status=='ok':
            with st.expander('Retrieval trace'):
                st.write('Intent:',item['intent']);st.json(item['entities']);st.write('Template:',result.get('template'));st.code(result.get('query',''),language='cypher');st.json(result.get('parameters',{}));st.dataframe(result.get('results',[]),width='stretch')
                # Current templates return projected scalar rows, not Neo4j nodes/edges.
                graph=result.get('graph')
                if graph and graph.get('nodes'):
                    nodes=graph['nodes'];edges=graph.get('edges',[])
                    def quote(v):return json.dumps(str(v))
                    dot='digraph G {\n'+ '\n'.join(quote(n['id'])+' [label='+quote(n.get('label',n['id']))+'];' for n in nodes)+'\n'+'\n'.join(quote(e['source'])+' -> '+quote(e['target'])+' [label='+quote(e['type'])+'];' for e in edges)+'\n}'
                    st.graphviz_chart(dot);st.dataframe(nodes);st.dataframe(edges);st.code(graph['query'],language='cypher');st.json(graph['parameters'])
                    for e in edges:
                        labels={n['id']:n['type']+': '+n['label'] for n in nodes};st.text(f"({labels[e['source']]})-[:{e['type']}]->({labels[e['target']]})")
                elif result.get('graph_unavailable'):st.caption('Optional graph evidence unavailable; the projected facts are shown above.')
                else:st.caption('Projected values returned by the template; no graph objects were returned.')

def log(question,item,responses):
    # No secrets; every turn gets a record even when it did not invoke an LLM.
    records=responses or [{'model':None,'prompt':None,'answer':item['retrieval'].get('message','Prediction view opened.'),'latency':0,'input_tokens':None,'output_tokens':None,'status':item['retrieval']['status']}]
    log_turn(question,item['intent'],item['entities'],item['retrieval'],records)

if s.view=='Chat':
    for item in s.history:render_turn(item)
    question=st.chat_input('Ask about Formula 1…')
    if question:
        previous=s.cache.get('question','');item=turn(question,s.cache,method);item['question']=question;result=item['retrieval'];item['responses']=[]
        if result['status']=='prediction_route':
            s.prefill=item['entities'];s.prefill_text=question;s.revision+=1;s.prediction_result=None;s.next_view='Prediction'
        elif result['status']=='ok':
            with st.spinner('Generating grounded answers…'):
                context=qa_context(question,item['intent'],item['entities'],result,previous)
                item['responses']=[generate(context,m,style,weakest='refusal') for m in (a,b)]
                try:
                    graph=race_graph(result)
                    if graph:
                        result['graph']=graph
                        for response in item['responses']:response['graph_trace']=graph
                except Exception:result['graph_unavailable']=True
        elif result['status'] in ('out_of_scope','no_results','unsupported_intent'):result['message']='I do not have the knowledge to answer that question.'
        log(question,item,item['responses']);s.history.append(item)
        st.rerun()
else:
    st.header('Podium prediction')
    bundle=load_model();data=load_data();features=bundle['features'];numeric=bundle['numeric'];categorical=bundle['categorical']
    # Ranges are calculated from original training rows, not outcomes of test races.
    train=data[data.year.between(2014,2020)]; ranges={f:(float(train[f].min()),float(train[f].max())) for f in numeric}
    labels={int(d['driverId']):d['forename']+' '+d['surname'] for d in drivers};race_labels={int(r['raceId']):f"{r['year']} {r['name']}" for r in races};team_labels={int(c['constructorId']):c['name'] for c in constructors};circuit_labels={int(c['circuitId']):c['name'] for c in circuits}
    revision=s.revision;pref=s.prefill;driver_options=[None]+sorted(set(data.driverId.astype(int)),key=lambda i:labels.get(i,str(i))); race_options=[None]+sorted(set(data.raceId.astype(int)),reverse=True)
    d=pref.get('driver',{}).get('driverId');r=pref.get('race',{}).get('raceId')
    col1,col2=st.columns(2)
    with col1:did=st.selectbox('Historical driver (optional)',driver_options,index=driver_options.index(d) if d in driver_options else 0,format_func=lambda x:labels.get(x,'Manual / unspecified'),key=f'driver{revision}')
    with col2:rid=st.selectbox('Historical race (optional)',race_options,index=race_options.index(r) if r in race_options else 0,format_func=lambda x:race_labels.get(x,'Manual / unspecified'),key=f'race{revision}')
    historical=data[(data.driverId==did)&(data.raceId==rid)] if did is not None and rid is not None else data.iloc[:0]
    row=historical.iloc[0] if not historical.empty else None
    if did is not None and rid is not None and row is None:st.info('No matching historical feature row. Manual defaults will be used.')
    supplied={}
    if did is not None:supplied['driverId_category']=did
    if rid is not None:
        rr=next((x for x in races if int(x['raceId'])==rid),None)
        if rr:supplied.update(circuitId_category=int(rr['circuitId']),round=int(rr['round']))
    if rid is None and pref.get('circuit',{}).get('status')=='ok':supplied['circuitId_category']=pref['circuit']['circuitId']
    if pref.get('constructor',{}).get('status')=='ok':supplied['constructorId_category']=pref['constructor']['constructorId']
    if d is not None and d not in driver_options:st.warning('Requested driver is not in the modeling table. Choose a supported driver manually.')
    if r is not None and r not in race_options:st.warning('Requested race is not in the modeling table. Choose a supported race manually.')
    for feature,pattern in {'grid':r'\b(?:grid|starting position)\s*(?:position\s*)?(?:=|:|is|of|from)?\s*(\d+(?:\.\d+)?)','qualifying_position':r'\bqualifying(?: position)?\s*(?:=|:|is|of)?\s*(\d+(?:\.\d+)?)'}.items():
        m=re.search(pattern,s.get('prefill_text',''),re.I)
        if m:supplied[feature]=float(m.group(1))
    for f in numeric:
        m=re.search(r'\b'+re.escape(f)+r'\s*[:=]\s*(-?\d+(?:\.\d+)?)',s.get('prefill_text',''),re.I)
        if m:supplied[f]=float(m.group(1))
    st.caption('Gray captions identify automatically filled values. All 22 features are editable. Numeric limits use 2014–2020 training minima and maxima; rates use fractions, not percentages.')
    names={'driverId_category':labels,'constructorId_category':team_labels,'circuitId_category':circuit_labels};values={}; formkey=f'features_{revision}_{did}_{rid}'
    with st.form(formkey):
        cols=st.columns(3)
        for i,f in enumerate(features):
            with cols[i%3]:
                given=f in supplied; default=supplied.get(f,row[f] if row is not None else None)
                if default is None or pd.isna(default): default=train[f].mode().iloc[0] if f in categorical or f in ('grid','grid_nonstandard','qualifying_position','driver_prior_starts','driver_standing_position','driver_standing_wins','constructor_standing_position','constructor_standing_wins','home_race','round') else train[f].median()
                if f in categorical:
                    opts=sorted(set(str(int(float(v))) for v in data[f].dropna())); val=str(int(float(default)));values[f]=st.selectbox(f.replace('_',' '),opts,index=opts.index(val) if val in opts else 0,format_func=lambda x,n=names.get(f,{}):f'{n.get(int(x),x)} ({x})',key=formkey+f)
                else:
                    lo,hi=ranges[f];values[f]=st.text_input(f.replace('_',' '),value=str(default),help=f'Valid training range {lo:g} to {hi:g}. Rates are fractions; points and finish last5 are averages.',key=formkey+f)
                if not given:st.caption('Historical pre-race value · editable' if row is not None and pd.notna(row[f]) else 'Training default · editable')
                else:st.caption('Supplied / selected · editable')
        submitted=st.form_submit_button('Predict')
    if submitted:
        s.prediction_result=None;errors=[]
        for f in numeric:
            try:
                values[f]=float(values[f]);lo,hi=ranges[f]
                if not math.isfinite(values[f]) or not lo<=values[f]<=hi:raise ValueError()
                if f in ('grid','grid_nonstandard','qualifying_position','driver_prior_starts','driver_standing_position','driver_standing_wins','constructor_standing_position','constructor_standing_wins','home_race','round') and not values[f].is_integer():raise ValueError()
            except (ValueError,TypeError):errors.append(f'{f}: enter a valid number within {ranges[f]} (integer where required).')
        if errors:
            for error in errors:st.error(error)
            log_turn('Manual prediction','podium_prediction',json_safe(values),{},[{'status':'invalid_input','model':None,'answer':'Invalid feature input','prompt':None,'latency':0,'input_tokens':None,'output_tokens':None}])
        else:
            try:
                matching=row is not None and all(int(values[f])==int(row[f]) for f in categorical) and int(values['round'])==int(row['round'])
                with st.spinner('Scoring original model and computing live SHAP…'):
                    result=prediction_service(values,did if matching else None,rid if matching else None,int(values['constructorId_category']) if matching else None)
                if result['status']!='ok':
                    st.error(result.get('message',str(result.get('errors','Invalid features or explanation unavailable.'))));log_turn('Prediction','podium_prediction',json_safe(values),{},[{'status':result['status'],'model':None,'answer':'Prediction refused','prompt':None,'latency':0,'input_tokens':None,'output_tokens':None}])
                else:
                    with st.spinner('Generating grounded explanation…'):responses=[generate(prediction_context(result['llm_context']),m,style,weakest='refusal') for m in (a,b)]
                    s.prediction_result=(result,responses,formkey)
                    log_turn(s.get('prefill_text','Manual prediction'),'podium_prediction',json_safe(values),{'results':result['llm_context'].get('pre_race_context',{})},responses)
            except Exception as exc:
                st.error('Prediction could not be completed. Check the original model and feature files. '+type(exc).__name__);log_turn('Prediction','podium_prediction',json_safe(values),{},[{'status':'prediction_error','model':None,'answer':'Prediction could not be completed','prompt':None,'latency':0,'input_tokens':None,'output_tokens':None}])
    if s.prediction_result and s.prediction_result[2]==formkey:
        result,responses,_=s.prediction_result;p=result['prediction'];c1,c2,c3=st.columns(3);c1.metric('Podium probability',f"{p['probability']:.2%}");c2.metric('Predicted class','Podium' if p['predicted_class']==1 else 'Not Podium');c3.metric('Actual historical finish',result.get('actual_finish') if result.get('actual_finish') is not None else 'Unknown');st.caption(f"Original threshold: {p['threshold']:.2%}. Actual finish is display-only, never sent to the LLM.")
        left,right=st.columns(2)
        with left:
            fig=create_shap_plot(result['shap_result']);st.pyplot(fig);plt.close(fig)
        with right:
            for response in responses:answer_panel(response)
        with st.expander('Pre-race evidence'):st.json(result['llm_context'].get('pre_race_context',{}))
