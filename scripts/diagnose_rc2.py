"""Run CPU-only offline extraction benchmark; no model downloads or external traffic."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from evidence_rag.ingestion import ingest
from evidence_rag.retrieval import BM25
from evidence_rag.answer import ExtractiveGenerator
from evidence_rag.benchmark import run,write_json
def main():
    p=argparse.ArgumentParser();p.add_argument('dataset');p.add_argument('--out',default=str(ROOT/'reports'/'rc2_offline'));a=p.parse_args()
    chunks,report=ingest(a.dataset);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    write_json(out/'ingestion_report.json',report)
    if report['errors'] or not chunks:raise RuntimeError('Check ingestion report')
    qs=[json.loads(l) for l in (ROOT/'eval'/'questions.jsonl').read_text(encoding="utf8").splitlines()]
    run({'bm25':BM25(chunks)},qs,out,ExtractiveGenerator(),external_enabled=False,progress=True)
    print((out/'answer_status.json').read_text())
if __name__=='__main__':main()
