"""Local human-rating interface; does not call an LLM or fill ratings automatically."""
import csv
import json
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'evaluation' / 'llm_results' / 'qualitative_ratings.csv'


def read_rows():
    with PATH.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        return list(reader), list(reader.fieldnames)


def valid(row, prefix):
    return row.get(prefix+'fluency') in {'1','2','3','4','5'} and row.get(prefix+'causal_flag') in {'0','1'}


def save_item(item, prefix, ratings):
    # Re-read before writing to preserve the other rater's fields; sequential local use is recommended.
    rows, fields = read_rows()
    ids = ('model', 'case', 'style', 'answer', 'context')
    found = [r for r in rows if all(r.get(k) == item.get(k) for k in ids)]
    if len(found) != 1:
        raise ValueError('The evaluation sheet changed; reload without overwriting answers.')
    for key, value in ratings.items():
        found[0][prefix+key] = '' if value is None else str(value)
    tmp = PATH.with_suffix('.tmp')
    with tmp.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader(); writer.writerows(rows)
    tmp.replace(PATH)


st.set_page_config(page_title='F1 qualitative evaluation', layout='wide')
st.title('Independent human rating · F1 Graph-RAG')
st.caption('Score only actual saved responses. No API requests are made. Each team member must rate independently.')
if not PATH.exists():
    st.error('The existing qualitative_ratings.csv file is missing. Restore your successful LLM evaluation output.'); st.stop()
rows, fields = read_rows()
if not rows:
    st.error('There are no answers to rate.'); st.stop()
rater = st.sidebar.radio('Your independent rater ID', ['Rater 1','Rater 2'])
prefix = 'rater1_' if rater == 'Rater 1' else 'rater2_'
completed = sum(valid(r, prefix) for r in rows)
st.sidebar.metric('Your required ratings', f'{completed}/{len(rows)}')
st.sidebar.progress(completed/len(rows))
st.sidebar.caption('Do not inspect the other rater’s ratings. Use separate members. Scores save to the original CSV.')
with st.sidebar.expander('Rubric', expanded=True):
    st.markdown('**Fluency:** 1 unreadable; 2 major problems; 3 understandable but awkward; 4 clear with minor issues; 5 natural and precise.\n\n**Causal flag:** 1 if a feature is claimed to cause a real-world podium; 0 if no such claim. Probability influence is not causation.\n\n**Optional:** correctness (answers the question accurately), faithfulness (all claims supported by evidence).')
remaining = [i for i,r in enumerate(rows) if not valid(r,prefix)]
show_all = st.sidebar.checkbox('Review previously rated answers', value=False)
if not remaining and not show_all:
    st.success(f'{rater} completed all {len(rows)} mandatory ratings. The CSV has been saved.'); st.stop()
# Keep model identities out of the visible item heading to reduce anchoring.
choices = list(range(len(rows))) if show_all else remaining
index = st.selectbox('Item', choices, format_func=lambda i:f'{i+1}/{len(rows)} · {rows[i]["case"]}', key=f'item_{prefix}_{show_all}_{completed}')
row = rows[index]
st.subheader(row['question'])
if row.get('status') != 'ok':
    st.error('This response is not a successful model answer; do not rate a fallback. Resolve the evaluation first.'); st.stop()
left,right=st.columns([1,1])
with left:
    st.markdown('#### Model answer')
    st.markdown(row['answer'])
with right:
    st.markdown('#### Retrieved evidence (gold context)')
    try:
        c=json.loads(row['context'])
        st.json(c, expanded=1)
    except (ValueError,TypeError):
        st.text(row['context'])

def selected(field, options):
    old=row.get(prefix+field,'')
    return options.index(int(old)) if old.isdigit() and int(old) in options else None

with st.form(f'rating_{prefix}_{index}_{completed}'):
    a,b=st.columns(2)
    with a:
        options=[1,2,3,4,5]
        fluency=st.radio('Fluency (required)', options, index=selected('fluency',options), horizontal=True)
        causal=st.radio('Causal-language flag (required)',[0,1],index=selected('causal_flag',[0,1]),format_func=lambda x:'0 — No causal claim' if x==0 else '1 — Unsupported causal claim')
    with b:
        correctness=st.radio('Correctness (optional)',[0,1],index=selected('correctness',[0,1]),format_func=lambda x:'0 — Incorrect' if x==0 else '1 — Correct',horizontal=True)
        faithfulness=st.radio('Faithfulness (optional)',[0,1],index=selected('faithfulness',[0,1]),format_func=lambda x:'0 — Unsupported claim' if x==0 else '1 — Faithful',horizontal=True)
    submitted=st.form_submit_button('Save and next', type='primary')
if submitted:
    if fluency is None or causal is None:
        st.error('Select the two required ratings yourself before saving.')
    else:
        save_item(row,prefix,{'fluency':fluency,'causal_flag':causal,'correctness':correctness,'faithfulness':faithfulness})
        st.rerun()
