"""Document-level retrieval metrics for manually labeled JSONL queries."""
import argparse,json,math
from pathlib import Path
from .contracts import EvidenceChunk
from .retrieval import BM25

def evaluate(index, questions,k=5):
    rows=[]
    for q in questions:
        gold=set(q['relevant_document_ids'])
        if not gold: continue
        hits=index.search(q['query'],k); ids=list(dict.fromkeys(h['document_id'] for h in hits)); ranks=[i for i,d in enumerate(ids,1) if d in gold]
        dcg=sum(1/math.log2(i+1) for i in ranks); ideal=sum(1/math.log2(i+1) for i in range(1,min(k,len(gold))+1))
        rows.append({'query':q['query'],'recall':len(ranks)/len(gold),'mrr':1/ranks[0] if ranks else 0,'ndcg':dcg/ideal,'retrieved_document_ids':ids})
    return {'k':k,'evaluated':len(rows),'metrics':{m:sum(r[m] for r in rows)/len(rows) if rows else None for m in ('recall','mrr','ndcg')},'rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('questions'); p.add_argument('--index',default='index'); p.add_argument('-k',type=int,default=5); a=p.parse_args()
    c=[EvidenceChunk(**json.loads(l)) for l in (Path(a.index)/'chunks.jsonl').read_text(encoding='utf8').splitlines()]; q=[json.loads(l) for l in Path(a.questions).read_text(encoding='utf8').splitlines() if l.strip()]; print(json.dumps(evaluate(BM25(c),q,a.k),ensure_ascii=False,indent=2))
