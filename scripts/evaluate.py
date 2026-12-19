"""Run a document-level benchmark on a user-supplied corpus and question JSONL."""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from evidence_rag.corpus import ingest_knowledge
from evidence_rag.retrieval import BM25
from evidence_rag.answer import ExtractiveGenerator, LocalGenerator
from evidence_rag.benchmark import run
from evidence_rag.guarded_selector import GuardedQwen

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--data',default=str(ROOT/'examples/demo/documents'))
    p.add_argument('--questions',default=str(ROOT/'eval/questions.jsonl'))
    p.add_argument('--out',default='runs/benchmark')
    p.add_argument('--ml',action='store_true',help='Use E5 hybrid and GuardedQwen on CPU')
    p.add_argument('--external',action='store_true',help='Only explicitly provided public_query fields may be sent to Wikipedia')
    a=p.parse_args()
    chunks,report=ingest_knowledge(a.data)
    if report['errors'] or not chunks: raise RuntimeError('Index not ready; '+json.dumps(report,ensure_ascii=False))
    qs=[json.loads(line) for line in Path(a.questions).read_text(encoding='utf-8').splitlines() if line.strip()]
    if a.ml:
        from evidence_rag.advanced import Hybrid
        rev=json.loads((ROOT/'configs/model_revisions.json').read_text())
        h=Hybrid(chunks,revision=rev['embedding'])
        engines={'bm25':h.lexical,'dense':h.dense,'hybrid':h}
        gen=GuardedQwen(LocalGenerator(revision=rev['generation']))
    else:
        engines={'bm25':BM25(chunks)};gen=ExtractiveGenerator()
    results=run(engines,qs,a.out,generator=gen,external_enabled=a.external,progress=True)
    print(json.dumps({split:{name:r['metrics'] for name,r in methods.items()} for split,methods in results.items()},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
