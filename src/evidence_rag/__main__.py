import argparse,json
from pathlib import Path
from .ingestion import ingest
from .contracts import EvidenceChunk
from .retrieval import BM25

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('build'); b.add_argument('dataset'); b.add_argument('--out',default='index'); b.add_argument('--size',type=int,default=1500); b.add_argument('--overlap',type=int,default=250)
    s=sub.add_parser('search'); s.add_argument('query'); s.add_argument('--index',default='index'); s.add_argument('-k',type=int,default=5)
    a=p.parse_args()
    if a.cmd=='build':
        chunks,report=ingest(a.dataset,a.size,a.overlap); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
        (out/'chunks.jsonl').write_text(''.join(json.dumps(c.to_dict(),ensure_ascii=False)+'\n' for c in chunks),encoding='utf-8'); (out/'ingestion_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps({k:v for k,v in report.items() if k!='processed'},ensure_ascii=False)); return int(bool(report['errors'] or not chunks))
    chunks=[EvidenceChunk(**json.loads(l)) for l in (Path(a.index)/'chunks.jsonl').read_text(encoding='utf-8').splitlines()]; print(json.dumps(BM25(chunks).search(a.query,a.k),ensure_ascii=False,indent=2)); return 0
if __name__=='__main__': raise SystemExit(main())
