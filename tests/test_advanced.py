import json
import numpy as np
from evidence_rag.contracts import EvidenceChunk
from evidence_rag.advanced import Dense,Hybrid
from evidence_rag.answer import answer
from evidence_rag.external import wikipedia
from evidence_rag.retrieval import BM25

def chunks():
    return [EvidenceChunk('a','a','A','Отпуск составляет 28 дней.','отпуск составляет 28 дней',{}),EvidenceChunk('b','b','B','Пароль меняется ежемесячно.','пароль меняется ежемесячно',{})]
class Encoder:
    def encode(self,texts,**kwargs): return np.array([[1,0] if 'отпуск' in t or 'отдых' in t else [0,1] for t in texts])
def test_dense(): assert Dense(chunks(),Encoder()).search('отдых')[0]['chunk_id']=='a'
def test_hybrid(): assert Hybrid(chunks(),Encoder()).search('отпуск')[0]['chunk_id']=='a'
def test_answer():
    r=answer('отпуск',BM25(chunks()),lambda q,e:json.dumps([{'chunk_id':'a','quote':'Отпуск составляет 28 дней.'}]))
    assert r['status']=='answered' and r['citations'][0]['document_id']=='a'
def test_bad_quote(): assert answer('отпуск',BM25(chunks()),lambda q,e:'[{"chunk_id":"a","quote":"Отпуск 99 дней"}]')['status']=='generation_invalid'
def test_empty(): assert answer('xyz',BM25(chunks()),lambda q,e:'[]')['status']=='insufficient_evidence'
def test_failure():
    def fail(q): raise TimeoutError()
    r=answer('отпуск',BM25(chunks()),lambda q,e:json.dumps([{'chunk_id':'a','quote':'Отпуск составляет 28 дней.'}]),public_query='public',external=fail)
    assert r['external_status']=='unavailable' and r['status']=='answered'
def test_privacy():
    seen=[]
    answer('секрет отпуск',BM25(chunks()),lambda q,e:'[]',public_query='public',external=lambda q:seen.append(q) or [])
    assert seen==['public']
def test_external():
    import io
    data={'query':{'pages':{'1':{'pageid':1,'title':'Test','extract':'Public text here'}}}}
    hits=wikipedia('test',opener=lambda req,timeout:io.BytesIO(json.dumps(data).encode()))
    assert hits[0]['source_type']=='external' and hits[0]['path'].endswith('1')
