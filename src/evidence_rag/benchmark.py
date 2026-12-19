"""Provisional internal benchmark. Status, exact citations and correctness are separate."""
import json,time,csv
from pathlib import Path
from .evaluation import evaluate
from .answer import answer

def write_json(path,value):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf8")
    tmp.replace(path)

def save_answers(out,reviews,errors):
    if not reviews:return
    tmp=out/'answer_review.csv.tmp'
    with tmp.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(reviews[0]));w.writeheader();w.writerows(reviews)
    tmp.replace(out/'answer_review.csv')
    summary={}
    for kind in ('answerable','unanswerable','external'):
        rs=[r for r in reviews if r['kind']==kind]
        summary[kind]={'n':len(rs),**{s:sum(r['status']==s for r in rs) for s in ('answered','insufficient_evidence','generation_invalid','generation_unavailable')}}
        summary[kind]['refused']=summary[kind]['insufficient_evidence']
    write_json(out/'answer_status.json',summary)
    write_json(out/'errors.json',errors)

def run(engines, questions, out, generator=None, external_enabled=False, answer_engine=None, progress=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    results={}; reviews=[]; errors=[]
    for split in ('dev','test'):
        qs=[q for q in questions if q['split']==split]
        results[split]={}
        for name,engine in engines.items():
            start=time.perf_counter(); r=evaluate(engine,qs,5);r['seconds']=time.perf_counter()-start;results[split][name]=r
            for row in r['rows']:
                if row['recall']<1: errors.append(dict(split=split,engine=name,type='retrieval_miss',**row))
    write_json(out/'retrieval.json',results)
    write_json(out/'errors.json',errors)
    if generator is not None:
        selected=answer_engine or ('hybrid' if 'hybrid' in engines else 'bm25')
        engine=engines[selected]
        for q in questions:
            if q['kind']=='external' and not external_enabled:continue
            start=time.perf_counter()
            r=answer(q['query'],engine,generator,public_query=q.get('public_query'))
            elapsed=time.perf_counter()-start
            gold=set(q.get('relevant_document_ids',[]))
            cited={c['document_id'] for c in r['citations']}
            row=dict(id=q['id'],split=q['split'],kind=q['kind'],query=q['query'],engine=selected,mode=r['mode'],status=r['status'],external_status=r['external_status'],seconds=elapsed,answer=r['answer'],citations=json.dumps(r['citations'],ensure_ascii=False),gold_document_match=bool(gold&cited) if gold else '',diagnostic=json.dumps(r['diagnostic'],ensure_ascii=False),reference=q.get('reference_excerpt',''),correctness='',relevance='',review_notes='')
            reviews.append(row)
            if (q['kind']=='unanswerable' and r['status']!='insufficient_evidence') or (q['kind'] in ('answerable','external') and r['status']!='answered'):errors.append(dict(type='answer_status_mismatch',**row))
            elif gold and not gold&cited:errors.append(dict(type='gold_document_mismatch',**row))
            save_answers(out,reviews,errors)
            if progress: print(q['id'],r['status'],r['diagnostic']['reason'],round(elapsed,2),flush=True)
    return results
