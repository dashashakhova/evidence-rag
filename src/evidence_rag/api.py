"""Local HTTP service and browser UI, with a configurable corpus and frozen core."""
import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from importlib.resources import files

from .answer import answer, ExtractiveGenerator, LocalGenerator
from .benchmark import write_json
from .corpus import ingest_knowledge
from .guarded_selector import GuardedQwen
from .retrieval import BM25

ROOT=Path(__file__).resolve().parents[2]

class CorpusService:
    def __init__(self, datasets, index_dir, revisions, mode="qwen_guarded", cache_dir=None,
                 retriever_factory=None, generator=None):
        if not datasets: raise ValueError("No datasets configured")
        if mode not in ("qwen_guarded","extractive"): raise ValueError("Unknown mode")
        self.datasets={k:Path(v) for k,v in datasets.items()}
        self.index_dir=Path(index_dir)
        self.revisions=dict(revisions)
        self.mode=mode
        self.cache_dir=cache_dir
        self.retriever_factory=retriever_factory
        self.generator=generator
        self.retriever=None
        self.lock=threading.RLock()
        self.state={"index_ready":False,"status":"not_indexed","dataset":None,
                    "documents_indexed":0,"chunks_indexed":0,"mode":mode}
    def health(self):
        return {**self.state,"datasets":list(self.datasets)}
    def index(self,dataset=None):
        if dataset is None: dataset=next(iter(self.datasets))
        if dataset not in self.datasets: raise ValueError("Unknown dataset")
        with self.lock:
            self.retriever=None
            self.state={"index_ready":False,"status":"indexing","dataset":dataset,
                        "documents_indexed":0,"chunks_indexed":0,"mode":self.mode}
            try:
                now=time.perf_counter()
                chunks,report=ingest_knowledge(self.datasets[dataset])
                folder=self.index_dir if len(self.datasets)==1 else self.index_dir/dataset
                folder.mkdir(parents=True,exist_ok=True)
                write_json(folder/"ingestion_report.json",report)
                if report["errors"] or not chunks: raise RuntimeError("Indexation failed; inspect ingestion_report.json")
                temp=folder/"chunks.jsonl.tmp"
                temp.write_text("".join(json.dumps(c.to_dict(),ensure_ascii=False)+"\n" for c in chunks),encoding="utf-8")
                temp.replace(folder/"chunks.jsonl")
                if self.retriever_factory:
                    retriever=self.retriever_factory(chunks)
                elif self.mode=="extractive":
                    retriever=BM25(chunks)
                else:
                    from .advanced import Hybrid
                    retriever=Hybrid(chunks,revision=self.revisions["embedding"],cache_dir=self.cache_dir)
                if self.generator is None:
                    self.generator=ExtractiveGenerator() if self.mode=="extractive" else GuardedQwen(LocalGenerator(revision=self.revisions["generation"]))
                self.retriever=retriever
                self.state={"index_ready":True,"status":"ready","dataset":dataset,
                            "documents_indexed":report["documents"],"chunks_indexed":len(chunks),
                            "errors":0,"mode":self.mode,"index_seconds":round(time.perf_counter()-now,3)}
                write_json(folder/"health.json",self.health())
                return self.health()
            except Exception:
                self.retriever=None
                self.state={**self.state,"status":"index_error"}
                raise
    def ask(self,question,public_query=None):
        if not isinstance(question,str) or not question.strip():raise ValueError("Укажите непустой вопрос")
        if len(question)>4000:raise ValueError("Вопрос слишком длинный")
        if public_query is not None and (not isinstance(public_query,str) or len(public_query)>1000):raise ValueError("Некорректный публичный запрос")
        with self.lock:
            if not self.state["index_ready"]:raise RuntimeError("Index not ready; run POST /index")
            t=time.perf_counter()
            result=answer(question,self.retriever,self.generator,public_query=public_query)
            # API source_id alias is the original source/document ID, never a new hash for known DOCX.
            result["citations"]=[{**c,"source_id":c["document_id"]} for c in result["citations"]]
            result["sources"]=result["citations"]
            return {**result,"dataset":self.state["dataset"],"seconds":round(time.perf_counter()-t,3)}

def make_server(service,host="127.0.0.1",port=8000):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass # no query/response logs
        def emit(self,status,body,mime="application/json; charset=utf-8"):
            if not isinstance(body,bytes):
                body=json.dumps(body,ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers();self.wfile.write(body)
        def do_GET(self):
            path=urlsplit(self.path).path
            if path=="/health":self.emit(200,service.health())
            elif path=="/":
                self.emit(200,files("evidence_rag").joinpath("web","index.html").read_bytes(),"text/html; charset=utf-8")
            else:self.emit(404,{"error":"Not found"})
        def do_POST(self):
            p=urlsplit(self.path).path
            if p not in ("/index","/ask","/query","/answer"):
                self.emit(404,{"error":"Not found"});return
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<=n<=65536:raise ValueError("Invalid request size")
                if n and self.headers.get_content_type()!="application/json":raise ValueError("Use application/json")
                payload=json.loads(self.rfile.read(n)) if n else {}
                if not isinstance(payload,dict):raise ValueError("Use JSON object")
                if p=="/index":
                    self.emit(200,service.index(payload.get("dataset")))
                else:
                    if not service.health()["index_ready"]:
                        self.emit(409,{"error":"Index not ready; run POST /index"});return
                    self.emit(200,service.ask(payload.get("question",payload.get("query")),payload.get("public_query")))
            except (ValueError,TypeError) as e:self.emit(400,{"error":str(e)})
            except RuntimeError as e:self.emit(503,{"error":str(e)})
            except Exception as e:self.emit(500,{"error":type(e).__name__+": "+str(e)[:300]})
    return ThreadingHTTPServer((host,port),Handler)

def start_server(service,host="127.0.0.1",port=0):
    server=make_server(service,host,port)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    return server

def main():
    p=argparse.ArgumentParser(description="EvidenceRAG local service")
    p.add_argument("--data-dir",default=os.environ.get("DATA_DIR"))
    p.add_argument("--index-dir",default=os.environ.get("INDEX_DIR","index"))
    p.add_argument("--host",default="127.0.0.1")
    p.add_argument("--port",type=int,default=int(os.environ.get("PORT","8000")))
    p.add_argument("--cache-dir",default=os.environ.get("E5_CACHE_DIR"))
    p.add_argument("--offline",action="store_true")
    args=p.parse_args()
    if not args.data_dir:p.error("Set DATA_DIR or --data-dir")
    rev=json.loads((ROOT/"configs/model_revisions.json").read_text())
    mode="extractive" if args.offline else "qwen_guarded"
    service=CorpusService({"default":args.data_dir},args.index_dir,rev,mode,args.cache_dir)
    server=make_server(service,args.host,args.port)
    print(f"EvidenceRAG: http://{args.host}:{server.server_port} ; POST /index",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
