"""Private, localhost-only Gradio app with frozen model revisions."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from evidence_rag.ingestion import ingest
from evidence_rag.retrieval import BM25
from evidence_rag.answer import LocalGenerator,ExtractiveGenerator
from evidence_rag.guarded_selector import GuardedQwen
from evidence_rag.ui import build_ui

def main():
    p=argparse.ArgumentParser()
    p.add_argument('dataset',help='ZIP archive or directory')
    p.add_argument('--cache',default=None)
    p.add_argument('--offline',action='store_true',help='Explicit BM25/extractive fallback, no LLM')
    a=p.parse_args()
    chunks,report=ingest(a.dataset)
    if report['errors'] or not chunks:raise RuntimeError('Index not ready: '+json.dumps(report,ensure_ascii=False))
    if a.offline:
        retriever,generator=BM25(chunks),ExtractiveGenerator()
    else:
        from evidence_rag.advanced import Hybrid
        rev=json.loads((ROOT/'configs/model_revisions.json').read_text())
        retriever=Hybrid(chunks,revision=rev['embedding'],cache_dir=a.cache)
        generator=GuardedQwen(LocalGenerator(revision=rev['generation']))
    build_ui(retriever,generator).launch(server_name='127.0.0.1',share=False)

if __name__=='__main__':main()
