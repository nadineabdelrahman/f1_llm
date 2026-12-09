"""Build the Milestone 3 report from real saved evaluations and manual ratings.

Usage: python -m evaluation.finalize_submission
Optional: --rater1 /path/to/rater1.csv --rater2 /path/to/rater2.csv
The internal --archive-preview option labels archived embedding rows explicitly.
No database writes, API calls, model training, or synthetic human ratings.
"""
from __future__ import annotations
import argparse
import ast
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, Image
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / 'evaluation'
LLM = EVAL / 'llm_results'
PRED = EVAL / 'prediction_results'
RATINGS = LLM / 'qualitative_ratings.csv'
LABELS = ['driver_season_performance','circuit_history','constructor_performance','head_to_head','race_result','qualifying_grid','pit_stop_strategy','season_history','podium_prediction','out_of_scope']
ABBR = dict(zip(LABELS,['DP','CH','CP','HH','RR','QG','PS','SH','PP','OOS']))
ABBR['rephrase']='RP'
MODELS = ['openai/gpt-oss-20b','openai/gpt-oss-120b','qwen/qwen3.8-27b']
SHORT = dict(zip(MODELS,['GPT-OSS 20B','GPT-OSS 120B','Qwen 27B']))
STYLES = ['zero_shot','few_shot','improved']
REFUSAL = 'I do not have the knowledge to answer that question.'


def read_csv(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields=None):
    if not rows and fields is None:
        return
    fields = fields or list(rows[0])
    path=Path(path); tmp=path.with_suffix(path.suffix+'.tmp')
    with tmp.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    tmp.replace(path)


def truth(x):
    return str(x).strip().lower() in {'true','1','yes'}


def num(x):
    try:
        y=float(x)
        return y if math.isfinite(y) else None
    except (ValueError,TypeError):return None


def pct(x):
    y=num(x)
    return '—' if y is None else f'{100*y:.2f}%'


def avg(values):
    a=[v for x in values if (v:=num(x)) is not None]
    return mean(a) if a else None


def metric(x, places=2):
    y=num(x)
    return '—' if y is None else f'{y:.{places}f}'


def rule_predictions(rows):
    # The rule function is deterministic and independent of the neural model import.
    source=ast.parse((ROOT/'preprocessing'/'intent_classifier.py').read_text())
    f=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='classify_rule_based')
    env={'re':re};exec(compile(ast.Module(body=[f],type_ignores=[]),'rules','exec'),env)
    return [env['classify_rule_based'](r['question']) for r in rows]


def merge_raters(files):
    rows=read_csv(RATINGS)
    fields=list(rows[0])
    ids=('model','case','style','answer','context')
    for i,filename in enumerate(files,1):
        if filename is None:continue
        incoming=read_csv(filename)
        lookup={tuple(r.get(k) for k in ids):r for r in incoming}
        if len(lookup)!=len(rows) or any(tuple(r.get(k) for k in ids) not in lookup for r in rows):
            raise ValueError(f'Rater {i} file does not match the saved answers and contexts. Refusing to merge.')
        for r in rows:
            other=lookup[tuple(r.get(k) for k in ids)]
            for k in fields:
                if k.startswith(f'rater{i}_'):
                    r[k]=other.get(k,'')
    write_csv(RATINGS,rows,fields)


def refusal_audit(answers):
    groups=defaultdict(list)
    for r in answers:groups[(r['model'],r['style'])].append(r)
    audit=[]
    for model in MODELS:
        for style in STYLES:
            rows=groups[(model,style)]
            refusals=[r for r in rows if r.get('status')=='ok' and r.get('expected_status') in ('no_results','out_of_scope')]
            def recognised(r):
                s=r['answer'].lower().replace('’',"'").replace('‘',"'")
                return any(x in s for x in ('do not have the knowledge',"don't have the knowledge",'cannot answer','can not answer','unable to answer','insufficient data','not enough information'))
            n=len(refusals)
            corrected=[float(recognised(r)) if r in refusals else num(r.get('correctness')) for r in rows]
            audit.append({'model':model,'style':style,'refusal_items':n,
                'original_refusal_proxy':avg(r.get('refusal') for r in refusals),
                'contraction_aware_refusal':sum(recognised(r) for r in refusals)/n if n else None,
                'exact_refusal_wording':sum(r['answer'].strip()==REFUSAL for r in refusals)/n if n else None,
                'original_correctness_proxy':avg(r.get('correctness') for r in rows),
                'correctness_adjusted_for_refusal_only':avg(corrected)})
    write_csv(EVAL/'refusal_metric_audit.csv',audit)
    return audit


def rating_summary(rows):
    out=[]
    for model in MODELS:
        group=[r for r in rows if r['model']==model]
        for i in (1,2):
            prefix=f'rater{i}_'
            valid=[r for r in group if num(r.get(prefix+'fluency')) in {1,2,3,4,5} and num(r.get(prefix+'causal_flag')) in {0,1}]
            opt1=[r for r in group if num(r.get(prefix+'correctness')) in {0,1}]
            opt2=[r for r in group if num(r.get(prefix+'faithfulness')) in {0,1}]
            out.append({'model':model,'rater':i,'required_complete':len(valid),'total':len(group),
                        'fluency_mean':avg(r[prefix+'fluency'] for r in valid),
                        'causal_flag_rate':avg(r[prefix+'causal_flag'] for r in valid),
                        'correctness_n':len(opt1),'correctness_mean':avg(r[prefix+'correctness'] for r in opt1),
                        'faithfulness_n':len(opt2),'faithfulness_mean':avg(r[prefix+'faithfulness'] for r in opt2)})
    write_csv(EVAL/'human_rating_summary.csv',out)
    return out


def hashes_ok():
    for line in (ROOT/'references'/'original_artifacts.sha256').read_text().splitlines():
        expected,rel=line.split(None,1)
        path=ROOT/rel.strip()
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:return False
    return True


def collect(archive_preview=False):
    intent=read_csv(EVAL/'intent_results.csv')
    labelled=read_csv(EVAL/'intent_test_set.csv')
    rule_now=rule_predictions(intent)
    source_rule_matches=all(r['rule_prediction']==p for r,p in zip(intent,rule_now))
    if archive_preview:
        # Do not write reconstructed/mixed rows back into the authoritative CSV.
        intent=[{**r,'rule_prediction':p} for r,p in zip(intent,rule_now)]
    qa=read_csv(EVAL/'qa_results.csv')
    pred=read_csv(PRED/'summary.csv')
    models=read_csv(LLM/'model_comparison.csv')
    answers=read_csv(LLM/'answers.csv')
    ratings=read_csv(RATINGS)
    audit=refusal_audit(answers)
    human=rating_summary(ratings)
    regfile=EVAL/'final_regression_results.json'
    regressions=json.loads(regfile.read_text()) if regfile.exists() else []
    from retrieval.cypher_templates import CYPHER_TEMPLATES
    # 40 items per model: 4 historical QA cases in each of 8 intents,
    # 4 OOS cases, and 4 distinct prediction driver/race contexts.
    expected_cases={f'Q{i}' for i in list(range(1,33))+list(range(37,41))}|{f'P{i}' for i in range(1,5)}
    coverage=Counter(r['label'] for r in intent)
    cases_ok=(len(ratings)==120 and all({r['case'] for r in ratings if r['model']==m}==expected_cases for m in MODELS)
              and len({(r['model'],r['case'],r['style']) for r in ratings})==120
              and all(r['status']=='ok' and r['style']=='improved' for r in ratings))
    quality_complete=cases_ok and all(x['required_complete']==x['total']==40 for x in human)
    checks={
      'labelled_intent_set':len(intent)>=50 and set(coverage)==set(LABELS) and min(coverage.values())>=4 and [(r['question'],r['label']) for r in intent]==[(r['question'],r['label']) for r in labelled],
      'current_intent_rows':source_rule_matches and not archive_preview,
      'intent_matrices_present':all((EVAL/p).exists() for p in ['rule_confusion_matrix.png','embedding_confusion_matrix.png']),
      'retrieval_tests':len(qa)>=30 and len(qa)==len(read_csv(EVAL/'qa_test_set.csv')) and all(truth(r['passed']) for r in qa),
      'five_prediction_explanations':len(pred)>=5 and {r['predicted_class'] for r in pred}>={'0','1'} and all(r['status']=='ok' and all(truth(r[k]) for k in ('additivity_passed','probability_matches','cutoff_verified')) for r in pred),
      'original_model_artifacts':hashes_ok(),
      'llm_matrix_complete':len(models)==9 and {(r['model'],r['style']) for r in models}=={(m,s) for m in MODELS for s in STYLES} and all(int(r['attempted'])==47 and int(r['successful'])==47 and int(r['api_errors'])==0 for r in models) and len(answers)==423 and all(r['status']=='ok' for r in answers) and len({(r['model'],r['style'],r['case']) for r in answers})==423,
      'qualitative_coverage':cases_ok,
      'two_raters_required_fields':quality_complete,
      'final_regression_suite':{r['test'] for r in regressions}=={'retrieval','query_edges','session','fallback','plot'} and all(r['passed'] for r in regressions),
      'setup_files_present':all((ROOT/p).exists() for p in ['README.md','requirements.txt','.gitignore','.env.example','config.example.txt']),
    }
    status={'ready_for_team_review':all(checks.values()),'checks':checks,'rule_accuracy':sum(r['label']==r['rule_prediction'] for r in intent)/len(intent),'embedding_accuracy':sum(r['label']==r['embedding_prediction'] for r in intent)/len(intent),'required_ratings_completed':sum(r['required_complete'] for r in human),'required_rating_items':240,'archive_preview':archive_preview,'scope':'Local artifact checks only; team must verify independent human rating provenance and GitHub submission.'}
    (EVAL/'submission_status.json').write_text(json.dumps(status,indent=2)+'\n')
    return dict(intent=intent,qa=qa,pred=pred,models=models,answers=answers,ratings=ratings,audit=audit,human=human,regressions=regressions,checks=checks,status=status,n_templates=len(CYPHER_TEMPLATES),coverage=coverage,archive_preview=archive_preview)

# Layout system
FONT='ReportSans';BOLD='ReportSans-Bold'
pdfmetrics.registerFont(TTFont(FONT,font_manager.findfont(font_manager.FontProperties(family='DejaVu Sans'))))
pdfmetrics.registerFont(TTFont(BOLD,font_manager.findfont(font_manager.FontProperties(family='DejaVu Sans',weight='bold'))))
pdfmetrics.registerFontFamily(FONT,normal=FONT,bold=BOLD,italic=FONT,boldItalic=BOLD)
NAVY=colors.HexColor('#17263A'); INK=colors.HexColor('#243549'); MUTED=colors.HexColor('#526477'); RED=colors.HexColor('#B92735'); TEAL=colors.HexColor('#116B69'); LIGHT=colors.HexColor('#F2F5F7'); BORDER=colors.HexColor('#D6DEE5'); WHITE=colors.white
W=A4[0]-84
S={
 'title':ParagraphStyle('Title',fontName=BOLD,fontSize=28,leading=33,textColor=NAVY,spaceAfter=12),
 'section':ParagraphStyle('Section',fontName=BOLD,fontSize=20,leading=25,textColor=NAVY,spaceAfter=12),
 'sub':ParagraphStyle('Sub',fontName=BOLD,fontSize=12,leading=16,textColor=TEAL,spaceBefore=10,spaceAfter=6),
 'body':ParagraphStyle('Body',fontName=FONT,fontSize=9.4,leading=14,textColor=INK,spaceAfter=7),
 'small':ParagraphStyle('Small',fontName=FONT,fontSize=8.1,leading=11.6,textColor=MUTED,spaceAfter=6),
 'cell':ParagraphStyle('Cell',fontName=FONT,fontSize=7.6,leading=10.4,textColor=INK),
 'th':ParagraphStyle('TH',fontName=BOLD,fontSize=7.7,leading=10.2,textColor=WHITE),
 'kpi':ParagraphStyle('KPI',fontName=BOLD,fontSize=19,leading=23,textColor=TEAL,alignment=TA_CENTER),
 'kpilabel':ParagraphStyle('KPIlabel',fontName=FONT,fontSize=8,leading=11,textColor=MUTED,alignment=TA_CENTER),
}


def p(text,style='body',markup=False):
    return Paragraph(str(text) if markup else escape(str(text)).replace('\n','<br/>'),S[style])


def tab(headers,rows,widths=None,fontsize=None):
    widths=widths or [W/len(headers)]*len(headers)
    data=[[p(h,'th') for h in headers]]+[[p(v,'cell') for v in r] for r in rows]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[WHITE,LIGHT]),('LINEBELOW',(0,0),(-1,0),0.7,TEAL),
        ('LINEBELOW',(0,1),(-1,-1),0.3,BORDER),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),
        ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    return t


def section(story,n,title):
    if story:story.append(PageBreak())
    story.append(p(f'{n:02d} / {title}','section'))


def paragraph(story,text,style='body'):
    story.append(p(text,style))


def sub(story,text):story.append(p(text,'sub'))


def kpis(items):
    t=Table([[p(v,'kpi') for v,l in items],[p(l,'kpilabel') for v,l in items]],colWidths=[W/len(items)]*len(items))
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),LIGHT),('TOPPADDING',(0,0),(-1,0),12),('BOTTOMPADDING',(0,-1),(-1,-1),12),('LINEAFTER',(0,0),(-2,-1),.6,WHITE)]));return t


def architecture():
    d=Drawing(W,250)
    def box(x,y,w,h,lines,accent=TEAL):
        d.add(Rect(x,y,w,h,rx=5,ry=5,fillColor=LIGHT,strokeColor=BORDER,strokeWidth=.7))
        d.add(Rect(x,y+h-4,w,4,fillColor=accent,strokeColor=None))
        for j,line in enumerate(lines):d.add(String(x+w/2,y+h/2+((len(lines)-1)/2-j)*11-3,line,fontName=BOLD if j==0 else FONT,fontSize=7.1,fillColor=NAVY,textAnchor='middle'))
    def arrow(x1,y1,x2,y2,dashed=False):
        d.add(Line(x1,y1,x2,y2,strokeColor=MUTED,strokeWidth=1,strokeDashArray=[3,3] if dashed else None))
        a=math.atan2(y2-y1,x2-x1); l=5
        d.add(Polygon([x2,y2,x2-l*math.cos(a-.5),y2-l*math.sin(a-.5),x2-l*math.cos(a+.5),y2-l*math.sin(a+.5)],strokeColor=None,fillColor=MUTED))
    w=90;h=44;xs=[20,118,216,314,412];y1=137;y2=25
    box(118,205,284,37,['Streamlit: user input','Intent classification + entity extraction + session cache'],RED)
    # Draw two explicit exits from the input stage, outside the two rows of boxes.
    d.add(Line(163,205,163,193,strokeColor=MUTED,strokeWidth=1))
    d.add(Line(65,193,163,193,strokeColor=MUTED,strokeWidth=1))
    arrow(65,193,65,y1+h)
    d.add(Line(118,223,7,223,strokeColor=MUTED,strokeWidth=1))
    d.add(Line(7,223,7,y2+h/2,strokeColor=MUTED,strokeWidth=1))
    arrow(7,y2+h/2,xs[0],y2+h/2)
    d.add(String(216,188,'HISTORICAL QA',fontName=BOLD,fontSize=8,fillColor=TEAL))
    boxes=[['Cypher library','Fixed templates'],['Neo4j KG','Original M2'],['Retrieved rows','Named fields'],['Grounded LLM','Two models'],['Chat answer','Trace + log']]
    for x,ls in zip(xs,boxes):box(x,y1,w,h,ls)
    for x,z in zip(xs,xs[1:]):arrow(x+w,y1+h/2,z,y1+h/2)
    d.add(String(20,82,'PREDICTION ROUTE / DIRECT MANUAL INPUT',fontName=BOLD,fontSize=8,fillColor=RED))
    boxes2=[['Editable form','22 pre-race features'],['Saved RF','Probability + class'],['Live SHAP','Local contributions'],['Grounded LLM','SHAP + prior facts'],['Prediction UI','Plot + explanation']]
    for x,ls in zip(xs,boxes2):box(x,y2,w,h,ls,RED)
    for x,z in zip(xs,xs[1:]):arrow(x+w,y2+h/2,z,y2+h/2)
    d.add(Line(xs[1]+w/2,y1,xs[1]+w/2,110,strokeColor=MUTED,strokeDashArray=[3,3]))
    d.add(Line(xs[1]+w/2,110,xs[3]+w/2,110,strokeColor=MUTED,strokeDashArray=[3,3]))
    arrow(xs[3]+w/2,110,xs[3]+w/2,y2+h,True)
    d.add(String(210,116,'Strictly pre-race facts from the same graph',fontName=FONT,fontSize=7.1,fillColor=MUTED))
    d.add(String(4,6,'Clarification and no-data refusals are deterministic; the LLM never generates Cypher or a prediction.',fontName=FONT,fontSize=7.1,fillColor=MUTED))
    return d


def confusion(rows,field):
    true_labels=LABELS;pred_labels=LABELS+(['rephrase'] if any(r[field]=='rephrase' for r in rows) else [])
    counts=Counter((r['label'],r[field]) for r in rows)
    matrix=[['True / predicted']+[ABBR[x] for x in pred_labels]]+[[ABBR[y]]+[str(counts[y,x]) for x in pred_labels] for y in true_labels]
    widths=[83]+[(W-83)/len(pred_labels)]*len(pred_labels)
    t=Table(matrix,colWidths=widths,rowHeights=[19]+[16.4]*len(true_labels),hAlign='LEFT')
    styles=[('FONTNAME',(0,0),(-1,-1),FONT),('FONTNAME',(0,0),(-1,0),BOLD),('FONTSIZE',(0,0),(-1,-1),7.4),('ALIGN',(0,0),(-1,-1),'CENTER'),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('BACKGROUND',(0,0),(-1,0),NAVY),('TEXTCOLOR',(0,0),(-1,0),WHITE),('BACKGROUND',(0,1),(0,-1),LIGHT),('GRID',(0,0),(-1,-1),.25,BORDER)]
    for i,y in enumerate(true_labels,1):
        for j,x in enumerate(pred_labels,1):
            n=counts[y,x]
            if n:
                styles.append(('BACKGROUND',(j,i),(j,i),colors.HexColor('#D9EDE9') if x==y else colors.HexColor('#F8DFDF')))
                styles.append(('FONTNAME',(j,i),(j,i),BOLD))
    t.setStyle(TableStyle(styles));return t


def get_q(qa,i):return next(r for r in qa if int(r['id'])==i)


def first_result(qa,i):
    r=json.loads(get_q(qa,i).get('gold_facts','[]') or '[]');return r[0] if r else {}


def prediction_case(i):return json.loads((PRED/f'case_{i}.json').read_text())


def diagram_shap(case):
    e=case['explanation']; items=e['positive_features'][:5]+e['negative_features'][:5]
    d=Drawing(W,205); x0=315; maxv=max(abs(float(r['percentage_points'])) for r in items); scale=130/maxv
    d.add(String(4,189,'Local contribution (percentage points)',fontName=BOLD,fontSize=9,fillColor=NAVY))
    d.add(Line(x0,16,x0,175,strokeColor=MUTED,strokeWidth=.6))
    for i,r in enumerate(items):
        y=168-i*15.3; v=float(r['percentage_points']);length=abs(v)*scale
        label=r['feature']+' = '+str(r['value'])
        if len(label)>43:label=label[:42]+'…'
        d.add(String(4,y-2,label,fontName=FONT,fontSize=7.1,fillColor=INK))
        d.add(Rect(x0 if v>=0 else x0-length,y-5,length,10,rx=1,fillColor=TEAL if v>=0 else RED,strokeColor=None))
        d.add(String(x0+length+4 if v>=0 else x0-length-4,y-2,f'{v:+.3f}',fontName=BOLD,fontSize=7.2,fillColor=INK,textAnchor='start' if v>=0 else 'end'))
    d.add(String(4,3,'Top displayed effects only; all 22 contributions reconstruct the probability.',fontName=FONT,fontSize=7,fillColor=MUTED))
    return d


def build_report(data):
    intent,qa,pred,models,audit,human=(data[k] for k in ('intent','qa','pred','models','audit','human'))
    status=data['status'];checks=data['checks'];nq=sum(truth(r['passed']) for r in qa);npred=sum(truth(r['correct']) for r in pred)
    nllm=sum(int(r['successful']) for r in models);attempted=sum(int(r['attempted']) for r in models)
    current='READY FOR TEAM REVIEW' if status['ready_for_team_review'] else 'DRAFT — FINAL CHECKS / HUMAN RATINGS PENDING'
    story=[]
    # Page 1: summary + diagram
    paragraph(story,'GERMAN UNIVERSITY IN CAIRO  /  MET  /  MILESTONE 3','small')
    story.append(p('Formula 1 Graph-RAG\nAssistant','title'))
    paragraph(story,'Grounded historical question answering and explainable pre-race podium prediction')
    paragraph(story,current,'small')
    paragraph(story,'The system joins the existing Milestone 2 Neo4j knowledge graph, the original Milestone 1 fitted Random Forest and three language models. Facts originate from the graph or the fitted prediction pipeline; the language model verbalizes the supplied evidence. No graph schema extension or model retraining is required.')
    story.append(kpis([(f'{nq}/{len(qa)}','Retrieval QA cases'),(f'{nllm}/{attempted}','Successful API calls'),(f'{sum(truth(r["additivity_passed"]) for r in pred)}/{len(pred)}','SHAP additivity checks'),(pct(status['rule_accuracy']),'Rule intent accuracy')]))
    sub(story,'System architecture')
    story.append(architecture())
    paragraph(story,'Figure 1. Two routes share the original graph. The prediction model and SHAP calculation operate on the supplied pre-race feature row; only date-filtered graph facts are sent to the prediction explanation. Source: implementation in app.py, ui/session.py, retrieval/, prediction/ and llm/service.py.','small')
    paragraph(story,'Evaluation scope: the saved QA, prediction and LLM experiments are real outputs. The automatic quality metrics are lexical approximations. The final patch introduces small query and display improvements; local regression status and independent human ratings are reported separately.','small')
    # Page 2: intents
    section(story,2,'Question types and graph coverage')
    examples=[]
    for label,qid,required,tmpl in [
      ('driver_season_performance',1,'Driver; year (circuit for scoped variant)','driver_season_performance'),
      ('circuit_history',5,'Circuit or city','circuit_history'),
      ('constructor_performance',9,'Constructor; year/range','constructor_performance'),
      ('head_to_head',13,'Two drivers; optional constructor','head_to_head'),
      ('race_result',17,'Grand Prix and year','race_result'),
      ('qualifying_grid',21,'Race; driver/year for Q3','qualifying_grid_race'),
      ('pit_stop_strategy',25,'Race; optional driver; or driver/year','pit_stop_fastest'),
      ('season_history',29,'Year(s); optional driver','season_history_team_changes')]:
        f=first_result(qa,qid)
        if qid==1:out=f"{f.get('Driver')}: {f.get('Wins')} wins; {f.get('Points'):g} race-result points."
        elif qid==5:out=f"{f.get('Circuit')}: {f.get('Races_Held')} recorded races."
        elif qid==9:out=f"{f.get('Constructor')}: {f.get('Classified')}/{f.get('Entries')} classified; {float(f.get('Reliability')):.2%}."
        elif qid==13:out=f"{f.get('Shared_Races')} shared races; {f.get('Driver_1_Ahead')} vs {f.get('Driver_2_Ahead')} ahead."
        elif qid==17:out=f"{f.get('Driver')} (P{f.get('Position')}); {f.get('Circuit')}."
        elif qid==21:out=f"{f.get('Driver')}: qualifying P{f.get('Qualifying_Position')}."
        elif qid==25:out=f"{f.get('Driver')}: {f.get('Duration')} s recorded duration."
        else:out=f"{f.get('Drivers_Changed')} drivers changed primary constructor; listed in raw rows."
        examples.append([label.replace('_',' '),required,get_q(qa,qid)['question'],out,tmpl])
    pc=prediction_case(1)
    examples += [['podium prediction','Driver; optional race; 22 editable features','Predict Oscar Piastri at the 2024 Monaco Grand Prix.',f"Prediction view; {float(pc['probability']):.2%}, Not Podium.",'Prediction path (no QA template)'],['out of scope','None',get_q(qa,37)['question'],'Refusal; no retrieval trace.','No Cypher']]
    story.append(tab(['Intent family','Entity slots','Example','Matching result','Template'],examples,[92,80,117,131,W-420]))
    paragraph(story,'The eight historical families have four distinct QA fixtures each (Q1–Q32), plus four out-of-scope cases (Q37–Q40) and four distinct prediction driver/race cases (P1–P4) used for the qualitative sheet. The ten labels include the two non-retrieval routes as the assignment explicitly specifies.','small')
    sub(story,'Schema and newness')
    paragraph(story,f'{data["n_templates"]} parameterized templates are present after the final patch (15 in the original successful 43-case run). The original labels and directions remain unchanged. Driver performance, constructor performance and head-to-head traverse at least two hops; race results and pit-stop/qualifying paths also join event and driver nodes. Driver/year, constructor/range and two-driver comparisons use multiple entity slots.')
    paragraph(story,'Compared with the exact five Milestone 2 verification queries in references/milestone2_verification_queries.cypher, four families overlap: driver season, constructor reliability, head-to-head and season history/team changes. The other six labels are circuit inventory/location (not M2’s driver-at-circuit ranking), race-result facts, qualifying/grid, pit stops, prediction and out-of-scope. Driver-specific circuit statistics are additionally supported as two variants of driver performance, including the brief’s before-year example.','small')
    # Page 3: both matrices and comparison
    section(story,3,'Intent and entity preprocessing')
    story.append(kpis([(f'{round(status["rule_accuracy"]*len(intent))}/{len(intent)}','Rule correct'),(f'{round(status["embedding_accuracy"]*len(intent))}/{len(intent)}','Embedding correct'),(str(len(data['coverage'])),'Intent labels'),(str(min(data['coverage'].values())),'Min. items per label')]))
    paragraph(story,'The rule classifier applies ordered keyword/paraphrase patterns. The neural alternative uses all-MiniLM-L6-v2, averages normalized example embeddings per intent and compares cosine similarity. A best score below 0.30 or margin below 0.02 triggers rephrasing. Explicit out-of-domain patterns, not similarity alone, assign the neural out-of-scope label. The rule classifier is deployed by default because it is more accurate on this set and easy to audit; the embedding alternative remains selectable.')
    if data['archive_preview']:
        paragraph(story,'Snapshot note: rule rows were independently recalculated from the final rule function (48/50), matching the latest local run. The embedding matrix below uses the archived row-level results (44/50); the user reported the same 88% on the latest local rerun, but the refreshed row-level file was not uploaded. The finalizer on the team computer replaces this preview with actual fresh rows.','small')
    sub(story,f'Rule-based confusion matrix  |  {pct(status["rule_accuracy"])}')
    story.append(confusion(intent,'rule_prediction'))
    sub(story,f'Embedding confusion matrix  |  {pct(status["embedding_accuracy"])}')
    story.append(confusion(intent,'embedding_prediction'))
    paragraph(story,'DP driver performance; CH circuit history; CP constructor performance; HH head-to-head; RR race result; QG qualifying/grid; PS pit stops; SH season history; PP prediction; OOS out of scope; RP rephrase. Rows are gold labels; columns are predicted labels. Each gold label has five questions.','small')
    # Page 4: retrieval and session
    section(story,4,'Retrieval, validation and session state')
    sub(story,'Preprocessing and cache')
    paragraph(story,'Entity extraction resolves full names, surnames, short constructor aliases, circuit names/cities, Grand Prix/year and seasons or ranges from the original CSV lookup data. Ambiguous names such as Schumacher trigger options rather than a guessed ID. Template-specific validation requests missing fields. A session cache stores the last valid intent and entity slots; a follow-up replaces only the named slot. Explicit out-of-domain turns leave the previous cache intact.')
    qa_status=Counter(r.get('expected_status','') for r in qa)
    story.append(tab(['QA case group','Count','Expected behavior'],[[k.replace('_',' '),v,{'ok':'Route to a parameterized template; compare gold and retrieved rows.','clarification_required':'Ask which entity is meant.','missing_entities':'Ask for the missing slot.','no_results':'Refuse without LLM world knowledge.','out_of_scope':'Deterministic refusal.','prediction_route':'Open the prediction form.'}.get(k,k)] for k,v in qa_status.items()],[150,55,W-205]))
    sub(story,'Measured evaluation and trace')
    paragraph(story,f'{nq}/{len(qa)} QA cases passed the saved evaluation. Gold template and parameters were selected explicitly in qa_test_set.csv; the actual gold facts were fetched from Neo4j at evaluation time. Matching statuses, parameters and canonicalized rows verifies retrieval/routing agreement, not independent truth of every graph value. Two follow-up fixtures use a simulated cache; the separate live session suite reported 13/13 successful turns.')
    paragraph(story,'The Streamlit trace displays the detected intent, entities, Cypher, parameters and raw rows. For race results, the bounded graph evidence query yields actual Neo4j node IDs and directed relationships: a drawing, node table, edge table and relationship statements. Aggregates such as season totals correctly display values instead of invented graph objects. The live test for the 2019 German Grand Prix showed the Race, Circuit, podium Result and Driver nodes and FOR_RACE, BY_DRIVER and AT_CIRCUIT edges.')
    sub(story,'Query conventions and limits')
    paragraph(story,'The graph client runs read-only templates with named fields and extracted parameters; user text is never interpolated into Cypher. Lists are bounded or aggregated. Classified status means Finished or a +lap status. Primary constructor is selected by recorded entries; constructor renaming can count as a change. Race-result points may omit sprint points. Recorded pit-stop durations are not stationary tyre-change durations. Seasonal pit averages use races with recorded pit-stop data. Ranking results have bounded context; unusually large tie sets may be truncated.')
    paragraph(story,'Final refinements: stable ordering of selected sets/rankings, a tied season-points leader query, distinct no-data versus zero Q3/pit-stop counts, missing-season handling, and driver/circuit/cutoff variants. The separate final regression suite verifies these against Neo4j when run by the team. The original LLM experiment remains the frozen-evidence comparison; it is not relabeled as a new run.','small')
    # Page 5: prediction design
    section(story,5,'Prediction model and leakage prevention')
    paragraph(story,'The application loads the original fitted Random Forest pipeline and original model-specific preprocessing. The four key artifacts (model bundle, modeling table, global SHAP values and preprocessing module) match the SHA-256 hashes of the original Milestone 1 results ZIP. No retraining occurs. Prediction is made after qualifying and before the race; the target is positionOrder ≤ 3. The original validation-selected decision threshold is 0.3963032051264846.')
    story.append(tab(['Split','Rows','Years','Use'],[['Training','2,827','2014–2020','Fit original preprocessing/model; manual numeric ranges and defaults.'],['Validation','880','2021–2022','Original model selection, decision threshold and global SHAP sample.'],['Held-out test','919','2023–2024','Historical prediction/explanation examples.']],[95,65,90,W-250]))
    sub(story,'The 22 features')
    feature_rows=[['Grid and qualifying (4)','grid; grid_nonstandard; qualifying_position; q1_relative_gap','Pre-start position/flag and relative Q1 time gap in the same session.'],['Driver form (4)','driver_podium_last5; driver_finish_last5; driver_points_last5; driver_prior_starts','Shift prior entries by one before five-entry rolling mean; prior-entry count excludes target.'],['Constructor form (1)','constructor_podium_last5','Aggregate at race level, then shift/roll. Prevent same-race teammate leakage.'],['Standings (6)','driver_standing_points/position/wins; constructor_standing_points/position/wins','As-of prior race index, same season only; never current-race outcome.'],['Circuit history (1)','circuit_prior_podium_rate','Shifted expanding mean for driver/circuit pair.'],['Context (3)','age; home_race; round','Known before race; nationality is only a home-country proxy.'],['Categorical identity (3)','driverId_category; constructorId_category; circuitId_category','Saved encoder handles identities; unseen categories processed by fitted model.']]
    story.append(tab(['Group','Feature names','Computation / availability'],feature_rows,[102,184,W-286]))
    sub(story,'Input validation and explanation')
    paragraph(story,'Chat routes to the prediction form with extracted identities and available historical feature values. Unspecified/missing fields use training medians or modes and gray captions. Every field is editable. Numeric inputs are finite and bounded by training minima/maxima; integer fields require integers; rates are fractions. A missing or invalid value returns an error and no probability. The original threshold converts the score to a binary class.')
    paragraph(story,'Live SHAP uses the original permutation explainer with 40 sampled training rows, seed 42, independent masker, reversible categorical codes and (2 × 22 + 1) × 12 evaluations. The original global mean-absolute SHAP findings are reused. The app verifies that the local contributions reconstruct the scored probability. The final display patch shows the true categorical feature values rather than internal codes. Prior graph facts are strictly filtered to dates earlier than the target race; the actual outcome is display-only, never sent to the LLM.','small')
    # Page 6: prediction results
    section(story,6,'Five live explanation cases')
    driver_names={int(r['driverId']):r['forename']+' '+r['surname'] for r in read_csv(ROOT/'data/drivers.csv')}
    race_names={int(r['raceId']):r['year']+' '+r['name'] for r in read_csv(ROOT/'data/races.csv')}
    pred_rows=[]
    for r in pred:
        pred_rows.append([r['case'],driver_names.get(int(r['driverId']),r['driverId']),race_names.get(int(r['raceId']),r['raceId']),pct(r['probability']),'Podium' if r['predicted_class']=='1' else 'Not podium',r['actual_finish'],'Yes' if truth(r['correct']) else 'No','Pass' if truth(r['additivity_passed']) and truth(r['probability_matches']) and truth(r['cutoff_verified']) else 'Fail'])
    story.append(tab(['Case','Driver','Race','Probability','Class','Finish','Correct','Checks'],pred_rows,[35,88,111,67,66,38,45,W-450]))
    paragraph(story,f'{npred}/{len(pred)} predictions were correct in these selected historical cases; {sum(truth(r["additivity_passed"]) for r in pred)}/{len(pred)} passed additivity, probability matching and pre-race date checks. Maximum additivity residual: {max(float(r["additivity_error"]) for r in pred):.2e}. This is a five-case diagnostic, not overall held-out model accuracy. The brief does not set a performance threshold.')
    sub(story,'Case 2: Lewis Hamilton, Belgian Grand Prix 2024')
    case=prediction_case(2);story.append(diagram_shap(case))
    paragraph(story,f'Base probability: {float(case["explanation"]["base_probability"]):.2%}. Final probability: {float(case["probability"]):.2%}. The plot shows selected live SHAP values saved in case_2.json. The top positive grid contribution is about +7.406 percentage points, and the strongest negative driver-standing contribution is about −1.119 percentage points. All 22 values, not merely the displayed subset, sum to the final probability.')
    evidence=case['pre_race_context'];hist=evidence['driver_circuit_history'][0];team=evidence['constructor_season_history'][0]
    paragraph(story,f'Pre-race evidence: {hist["Previous_Entries"]} prior Spa entries, {hist["Previous_Wins"]} wins and {hist["Previous_Podiums"]} podiums; Mercedes had {team["Classified"]}/{team["Entries"]} classified entries ({float(team["Reliability"]):.2%}) in the season before the race. The most recent included event is {team["Last_Race_Date"]}, before cutoff {evidence["data_cutoff"]}.')
    paragraph(story,'Case 1 is a false negative: 39.06% is below the original 39.63% threshold even though the actual finish was second. This is a legitimate model error, not a reason to tune the saved threshold on test cases. SHAP indicates model reliance, not causal effects.','small')
    # Page 7: LLM comparison
    section(story,7,'Three-model LLM experiment')
    paragraph(story,'Models: GPT-OSS 20B and 120B (OpenAI family) and Qwen 27B (Qwen family), accessed using the official Groq Python SDK. Each receives identical frozen retrieved evidence per case. The persona is a Formula 1 knowledge-graph analyst; the context contains the question, intent, entities and results; the task limits answers to supplied facts and specifies units, scope, refusal and noncausal explanation. Few-shot adds worked fictional examples; improved adds a targeted refusal instruction.')
    rows=[]
    for style in STYLES:
        for m in MODELS:
            r=next(r for r in models if r['model']==m and r['style']==style)
            rows.append([SHORT[m],style.replace('_',' '),pct(r['correctness']),pct(r['faithfulness']),pct(r['refusal']),pct(r['fidelity']),metric(r['latency'],2),metric(r['input_tokens'],0),metric(r['output_tokens'],0)])
    story.append(tab(['Model','Prompt','Correct','Faithful','Refusal','Fidelity','Latency (s)','In tokens','Out tokens'],rows,[91,67,53,54,49,49,53,47,W-463]))
    paragraph(story,'Table: original recorded automatic metrics. All 9 configurations processed 47 cases (42 QA + 5 prediction explanations), totaling 423/423 successful calls, zero remaining API failures. Correctness is a lexical required-value/class check; faithfulness screens names/numbers absent from context; refusal is a phrase-recognition proxy; fidelity checks top positive/negative feature names, approximate effects and directional wording. Latency and token counts are means from successful calls. Refusal and fidelity use only applicable cases.','small')
    sub(story,'Model selection')
    paragraph(story,'The original automatic proxy ranks GPT-OSS 120B with the improved prompt highest for correctness (95.74%) and 100% explanation fidelity. GPT-OSS 20B with the improved prompt is faster on this run (0.72 s mean) and has 89.36% faithfulness; Qwen uses the fewest completion tokens under the improved prompt. The application defaults to GPT-OSS 120B + GPT-OSS 20B for side-by-side comparison. These are engineering choices from this sample, not guarantees of correctness. A refusal normalization defect changes the corrected interpretation of the original ranking, as explained on the next page.')
    sub(story,'Reproducibility and traceability')
    paragraph(story,'The complete prompts, retrieved contexts and answers are stored in evaluation/llm_results/runs.jsonl; answers.csv and model_comparison.csv retain the original experiment. The evaluation uses a cache keyed by evidence/model/style. The production app logs every turn with original template and Cypher, entities, retrieved results, prompt, answer, model, latency and input/output tokens. The supplied reviewed log sample contains both successful answers for the same question.','small')
    # Page 8: before/after and metrics audit
    section(story,8,'Before-and-after improvement')
    paragraph(story,'The initial pooled zero-shot quality screen selected refusal as the weakest recorded metric. The improvement instructed the model to emit exactly: “I do not have the knowledge to answer that question.” It was added to the few-shot prompt, and the same three models and cases were rerun. The few-shot condition is retained so the extra instruction can be separated from the examples.')
    rows=[]
    for r in audit:
        rows.append([SHORT[r['model']],r['style'].replace('_',' '),r['refusal_items'],pct(r['original_refusal_proxy']),pct(r['contraction_aware_refusal']),pct(r['exact_refusal_wording']),pct(r['correctness_adjusted_for_refusal_only'])])
    story.append(tab(['Model','Prompt','Refusal n','Original proxy','Refusal audit','Exact wording','Correctness*'],rows,[92,65,50,73,76,72,W-428]))
    paragraph(story,'* Correctness adjusted only for refusal classification; all other lexical flags are unchanged. The new evaluation/refusal_metric_audit.csv is a separate offline audit of the saved answers, not a new LLM run.','small')
    sub(story,'What changed and what did not')
    for style in STYLES:
        group=[r for r in audit if r['style']==style]; paragraph(story,f'{style.replace("_"," ").title()}: mean original refusal proxy {pct(avg(r["original_refusal_proxy"] for r in group))}; contraction-aware refusal {pct(avg(r["contraction_aware_refusal"] for r in group))}; exact wording {pct(avg(r["exact_refusal_wording"] for r in group))}.','body')
    paragraph(story,'All 54 saved refusal-case responses were inspected. GPT-OSS 120B zero-shot used “don’t” rather than “do not”; the original ASCII-normalized phrase checker failed to recognize those six valid refusals. The observed 0% → 100% proxy improvement for that model is therefore not a real improvement in semantic refusal. Few-shot already produced the exact wording for every model. The extra instruction standardizes formatting but does not independently improve semantic refusal in this sample. The corrected refusal-only adjustment gives 97.87% zero-shot correctness proxy for GPT-OSS 120B; this does not prove it is more factually accurate overall.')
    paragraph(story,'The recorded experiment satisfies the requested comparison and targeted rerun, but the original weakest-metric choice was influenced by a measurement defect. A next experiment should target genuine faithfulness/interpretation errors using a separate held-out set and semantic verification, rather than tuning on the current test answers. This limitation is reported transparently.','small')
    # Page 9: error analysis
    section(story,9,'Error analysis and implemented improvements')
    wrong_rule=[r for r in intent if r['label']!=r['rule_prediction']]
    wrong_embedding=[r for r in intent if r['label']!=r['embedding_prediction']]
    rows=[['Intent','Historical podium question initially routed incorrectly; prediction question initially treated as race facts. Current rule misses '+str(len(wrong_rule))+' and embedding misses '+str(len(wrong_embedding))+' on 50 labelled items.','Guard prediction wording; route historical podiums correctly; use minimum similarity/margin and keep rule default.'],
      ['Entity','Short Monaco/Spa names were not resolved in initial integration; seasonal Q3/pit averages incorrectly required a race.','Added aliases and template-specific entity validation. Schumacher ambiguity requests clarification rather than guessing.'],
      ['Query','Grid-gain question originally sorted by qualifying order; absent seasons could resemble a zero result.','Separate grid-gain ranking. Final patch distinguishes missing data from valid zero, handles tied points leaders, and adds circuit/cutoff scope; live regression required.'],
      ['Model / SHAP','Live explanation verification initially failed due to integer category values passed to a string encoder.','Reused reversible SHAP encoding/decoding; all five saved additivity and probability checks passed. Display raw category values rather than mask codes.'],
      ['LLM interpretation','GPT-OSS 20B improved P4 says 0.2469% base and 0.3963% threshold instead of 24.70% and 39.63%, despite the correct predicted class.','Report unit-conversion failure and evaluate numeric explanation manually. Do not equate automatic fidelity with complete correctness.'],
      ['Unsupported facts','Qwen zero-shot Q5 added claims about 59 distinct seasons and missing years, including 1949, not supported by the returned circuit inventory.','Constrain to rows, explicit scope, no outside facts; require faithfulness review.'],
      ['Infrastructure','The initial Python urllib client received HTTP 403 / Cloudflare 1010; an initial evaluation run had failed API calls.','Switched to the official Groq client, retried failed calls using cache, and retained zero remaining errors. Fallback exposes only API connection error.'],
      ['Evaluation','Zero-shot 120B refusals used a contraction missed by the lexical proxy; Q4 answer 8.0 matches gold but original numerical parser rejects trailing punctuation.','Separate refusal audit, retain raw metrics, human qualitative review. Treat screening flags as signals, not proof of hallucination.']]
    story.append(tab(['Stage','Observed problem','Correction / remaining action'],rows,[85,216,W-301]))
    sub(story,'Residual classifier errors')
    residual=[]
    for r in wrong_rule[:2]:residual.append(['Rule',r['question'],ABBR.get(r['label'],r['label']),ABBR.get(r['rule_prediction'],r['rule_prediction'])])
    for r in wrong_embedding[:3]:residual.append(['Embedding',r['question'],ABBR.get(r['label'],r['label']),ABBR.get(r['embedding_prediction'],r['embedding_prediction'])])
    story.append(tab(['Classifier','Question','Gold','Predicted'],residual,[83,W-181,49,49]))
    paragraph(story,'The rule/embedding test set is not edited to force 100% accuracy. Example and evaluation phrasings are kept separate; remaining errors should inform future development on additional held-out questions.','small')
    # Page 10: human eval and limitations
    section(story,10,'Qualitative evaluation and limitations')
    paragraph(story,'The qualitative sheet contains 40 cases per model: four examples per intent family, including four distinct driver/race prediction cases and four refusals. The script prints the items; two independent team members must fill the manual ratings. No automatic rating is represented as a human rating. Fluency rubric: 1 unreadable; 2 major problems; 3 understandable but awkward; 4 clear with minor issues; 5 natural and precise. Causal-language flag: 1 for a feature presented as causing a real-world podium; 0 otherwise. Optional human correctness and faithfulness use 0/1.')
    rows=[[SHORT[r['model']],f'Rater {r["rater"]}',f'{r["required_complete"]}/{r["total"]}',metric(r['fluency_mean'],2),pct(r['causal_flag_rate']),f'{pct(r["correctness_mean"])} ({r["correctness_n"]})',f'{pct(r["faithfulness_mean"])} ({r["faithfulness_n"]})'] for r in human]
    story.append(tab(['Model','Human rater','Complete','Fluency /5','Causal flag','Correctness (n)','Faithful (n)'],rows,[98,72,65,67,67,76,W-445]))
    paragraph(story,f'Mandatory human rating coverage: {status["required_ratings_completed"]}/240 rater-item pairs. Blank values are not counted as zero; the dash denotes unassessed data. The report is regenerated from qualitative_ratings.csv after both members finish. Original answer texts and contexts are retained.','small')
    sub(story,'Remaining limitations')
    paragraph(story,'Fixed intents do not cover every Formula 1 question or complex compositional query; rule patterns can misroute paraphrases and the embedding classifier may ask users to rephrase. The database reflects recorded historical data through 2024, not live race results. Sprint points may be absent, pit-stop timing conventions differ from tyre-change times, and constructor renaming is not harmonized. Bounded rankings and incomplete historical qualifying/pit data constrain coverage.')
    paragraph(story,'The original model’s pre-race inputs may be missing or out of distribution; hypothetical edits are not causal counterfactuals, and original probabilities need not be perfectly calibrated. Permutation SHAP can mask unrealistic correlated-feature combinations; local contributions explain the model rather than real-world causation. The five cases are illustrative. When a historical driver/race cannot be matched, graph evidence and actual finish may be unavailable.')
    paragraph(story,'Prompt grounding reduces, but cannot eliminate, hallucinations and numerical misinterpretation. Lexical scores may reward a wrong attribution or penalize formatting; the refusal audit demonstrates this. External API availability, limits and model changes affect reproducibility. Future work: stronger semantic claim verification, robust paraphrase coverage, exact numerical checking, held-out human-labelled evaluation and more prediction cases.')
    sub(story,'Evidence and reproducibility')
    paragraph(story,'Sources within the repository: evaluation/intent_test_set.csv and intent_results.csv; evaluation/qa_test_set.csv and qa_results.csv; prediction_results/summary.csv and case_*.json; llm_results/answers.csv, runs.jsonl, model_comparison.csv and qualitative_ratings.csv; original f1_outputs/ artifacts and references/milestone2_verification_queries.cypher. The evaluation scripts regenerate the metrics from these files and the original graph.','small')
    # Page 11: final checks / reproducibility
    section(story,11,'Integration verification and submission')
    paragraph(story,'The local Streamlit tests confirmed normal chat, side-by-side model selection, rule and embedding modes, few-shot and improved prompts, follow-up cache, clarification, out-of-scope and empty-data refusals, race graph drawing and tables, historical prediction prefill, editable numeric validation, live SHAP and global importance, pre-race evidence, clear conversation, and the turn log. The user’s original live session test returned 13/13. The final patch adds query edge-case and fallback regression scripts; the table below distinguishes saved evidence from checks not yet rerun.')
    rows=[[k.replace('_',' '),'PASS' if v else 'PENDING',{'current_intent_rows':'Read actual latest row-level results; preview is intentionally marked pending.','two_raters_required_fields':'Two independent humans must finish the qualitative sheet.','final_regression_suite':'Run python -m evaluation.run_final_checks on the original Neo4j-connected computer.'}.get(k,'Checked against saved project artifacts.')] for k,v in checks.items()]
    story.append(tab(['Local check','Status','Basis / action'],rows,[164,69,W-233]))
    sub(story,'Running and submission')
    paragraph(story,'Python 3.12 with requirements.txt; configure the original graph in config.txt and the Groq key in .env (both ignored by Git). Run python -m streamlit run app.py. README.md documents feature computation, unchanged schema, supported/refused questions, and reproduction commands. Credential examples contain placeholders only. Actual API keys and database passwords must not be committed.')
    paragraph(story,'Submission: the repository branch must be named Milestone3, remain private until the first five minutes of the TA evaluation, and include preprocessing, templates, LLM layer, prediction module, interface, evaluators, test sets, README and final report. Submit the repository through https://forms.gle/A43ddkNJEt3CJ8p67 by 10 December 2026 at 23:59. The team must complete the remaining human tasks and review repository privacy/history; this report builder cannot submit the form or verify remote settings.')
    paragraph(story,'No official grade or guarantee of full compliance is inferred from these local tests. The project is assessed on integration, design, functionality and improvement attempts, not a fixed performance threshold.','small')
    
    # Optional screenshot appendix from the team's actual, observed local frontend test.
    evidence_dir=ROOT/'docs'/'evidence'
    shots=[('cached_followup.jpg','Figure 2. Same-session follow-up: cached driver and replacement season, two grounded answers and trace.'),
           ('prediction_view.jpg','Figure 3. Historical Lando Norris / 2024 Miami prediction, original threshold, live SHAP and LLM explanation.'),
           ('graph_trace.jpg','Figure 4. Real Neo4j subgraph and node table for the 2019 German Grand Prix.')]
    def shot(name,caption,maxh):
        path=evidence_dir/name
        from PIL import Image as PILImage
        with PILImage.open(path) as im: iw,ih=im.size
        scale=min(W/iw,maxh/ih)
        fig=Image(str(path),width=iw*scale,height=ih*scale);fig.hAlign='CENTER'
        story.append(fig);paragraph(story,caption,'small')
    if all((evidence_dir/f).is_file() for f,_ in shots):
        section(story,12,'Appendix: live frontend evidence')
        paragraph(story,'Screenshots from the team’s tested local Streamlit application, cropped to the application content. They predate the final small display/query refinements; no screenshots are presented as evidence that those refinements have already run.')
        shot(*shots[0],275);shot(*shots[1],275)
        section(story,13,'Appendix: graph evidence and trace')
        shot(*shots[2],430)
        paragraph(story,'The graph view shows original Result, Driver, Race and Circuit nodes with directed relationships, followed by node/edge tables and relationship statements. For aggregate-only questions, the app displays the projected values rather than inventing graphical nodes.')
        paragraph(story,'The live JSONL log sample in evaluation/sample_turn_log.jsonl provides the complete trace for the embedding-classifier / few-shot model comparison: user message, intent, entity IDs, Cypher, parameters, raw rows, full prompt, model answers, latency and token counts. The full original evaluation records are retained separately.')

    output=ROOT/'Milestone3_Report.pdf'
    def footer(canvas,doc):
        canvas.saveState();canvas.setStrokeColor(BORDER);canvas.line(42,40,A4[0]-42,40)
        canvas.setFont(FONT,7);canvas.setFillColor(MUTED);canvas.drawString(42,27,'F1 GRAPH-RAG  /  MILESTONE 3')
        canvas.drawRightString(A4[0]-42,27,f'{doc.page:02d}  |  '+('TEAM REVIEW' if status['ready_for_team_review'] else 'DRAFT'))
        canvas.restoreState()
    doc=SimpleDocTemplate(str(output),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=38,bottomMargin=52,title='Formula 1 Graph-RAG Assistant | Milestone 3',author='GUC MET project team',subject='System architecture, evaluations, error analysis, limitations and submission verification')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rater1',type=Path);parser.add_argument('--rater2',type=Path)
    parser.add_argument('--archive-preview',action='store_true',help='Only for an explicitly labelled archived-input draft.')
    args=parser.parse_args()
    if args.rater1 or args.rater2:merge_raters([args.rater1,args.rater2])
    data=collect(args.archive_preview)
    path=build_report(data)
    print(f'Saved {path.name}')
    print(f"Intent accuracy: rule {data['status']['rule_accuracy']:.2%}, embedding {data['status']['embedding_accuracy']:.2%}")
    print(f"Mandatory human ratings: {data['status']['required_ratings_completed']}/240")
    for k,v in data['checks'].items():print('PASS' if v else 'PENDING',k)
    if data['status']['ready_for_team_review']:
        print('Local artifact checks complete. Review human independence, team details, GitHub branch/privacy and submit the form.')
    else:
        print('Draft generated. Resolve the PENDING checks before submission. No human ratings were invented.')

if __name__=='__main__':main()
