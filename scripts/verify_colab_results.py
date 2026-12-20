"""Verify archived local evidence against original Dataset A (no model/API traffic)."""
import argparse,csv,json,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from evidence_rag.ingestion import ingest
from evidence_rag.benchmark import write_json

def main():
    p=argparse.ArgumentParser()
    p.add_argument('dataset');p.add_argument('--reports',default=str(ROOT/'reports/guarded_colab'))
    a=p.parse_args();d=Path(a.reports)
    chunks,res=ingest(a.dataset);idx={c.chunk_id:c for c in chunks}
    rows=list(csv.DictReader((d/'qwen_guarded/answer_review.csv').open(encoding='utf-8-sig')))
    qs={q['id']:q for q in map(json.loads,(ROOT/'eval/questions.jsonl').read_text(encoding='utf8').splitlines())}
    assert set(qs)=={r['id'] for r in rows} and len(rows)==len(qs)==22
    checks=[];ext=[]
    for r in rows:
        for c in json.loads(r['citations']):
            if c['source_type']=='local':
                k=idx.get(c['chunk_id'])
                ok=bool(k and c['quote'] in k.text and c['document_id']==k.document_id and c['path']==k.path and c['locator']==k.locator)
                checks.append({'id':r['id'],'chunk_id':c['chunk_id'],'verified':ok})
            else:
                ext.append({'id':r['id'],'url':c['path'],'external_status':r['external_status'],'raw_external_payload_available':False})
    summary={'documents':res['documents'],'chunks':len(chunks),'errors':len(res['errors']),'questions':len(rows),
         'local_citations_verified':sum(x['verified'] for x in checks),'local_citations_total':len(checks),'details':checks,
         'external_citations':ext,'median_seconds':statistics.median(float(x['seconds']) for x in rows),'total_seconds':sum(float(x['seconds']) for x in rows)}
    write_json(d/'verification.json',summary)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    assert all(x['verified'] for x in checks)
if __name__=='__main__':main()
