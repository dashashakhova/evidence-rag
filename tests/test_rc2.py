import json
from evidence_rag.answer import answer,ExtractiveGenerator
from evidence_rag.contracts import EvidenceChunk
from evidence_rag.retrieval import BM25
from evidence_rag.evidence import rank_candidates

def core():
    return BM25([EvidenceChunk('a','a','A','Срок хранения талонов составляет 17 суток.','срок хранения талонов составляет 17 суток',{'block_start':1,'block_end':1})])

def test_extractive_real_quote():
    r=answer('Какой срок хранения талонов?',core(),ExtractiveGenerator())
    assert r['status']=='answered' and '17 суток' in r['answer']
    assert r['mode']=='extractive' and r['citations'][0]['quote'] in core().chunks[0].text

def test_missing_fact():
    r=answer('Какой серийный номер холодильника?',core(),ExtractiveGenerator())
    assert r['status']=='insufficient_evidence'

def test_selection_id():
    class Selector:
        mode='test_double'
        def select(self,q,c):return 1,{'reason':'test'}
    r=answer('Какой срок хранения талонов?',core(),Selector())
    assert r['status']=='answered' and r['citations'][0]['quote'] in core().chunks[0].text

def test_selection_zero():
    class Selector:
        def select(self,q,c):return 0,{'reason':'test'}
    assert answer('срок хранения',core(),Selector())['status']=='insufficient_evidence'

def test_selection_invalid_id():
    class Selector:
        def select(self,q,c):return 999,{'reason':'test'}
    r=answer('срок хранения',core(),Selector())
    assert r['status']=='generation_invalid' and r['diagnostic']['reason']=='invalid_choice'

def test_legacy_invalid_json():
    r=answer('срок хранения',core(),lambda q,e:'Это не JSON')
    assert r['status']=='generation_invalid' and r['diagnostic']['reason']=='invalid_json'

def test_short_literal():
    r=answer('срок хранения',core(),lambda q,e:json.dumps([{'chunk_id':'a','quote':'17 суток'}]))
    assert r['status']=='answered'

def test_failure_with_real_selector():
    def unavailable(q):raise TimeoutError()
    r=answer('срок хранения талонов',core(),ExtractiveGenerator(),public_query='публичный термин',external=unavailable)
    assert r['status']=='answered' and r['external_status']=='unavailable'

def test_external_fixture():
    text='Фотосинтез — процесс преобразования энергии света в химическую энергию.'
    def external(q):
        assert q=='фотосинтез'
        return [{'chunk_id':'EXT-1','document_id':'EXT-1','document_title':'Фотосинтез','text':text,'source_type':'external','path':'https://example.org','locator':{'url':'https://example.org'}}]
    r=answer('Что такое фотосинтез?',core(),ExtractiveGenerator(),public_query='фотосинтез',external=external)
    assert r['status']=='answered' and r['external_status']=='ok' and r['citations'][0]['quote'] in text

def test_embedding_cache(tmp_path):
    import numpy as np
    from evidence_rag.advanced import Dense
    class Encoder:
        def __init__(self):self.calls=0
        def encode(self,texts,**kwargs):
            self.calls+=1
            return np.tile(np.eye(1,384,dtype=np.float32),(len(texts),1))
    a=Encoder(); b=Encoder(); chunks=core().chunks
    x=Dense(chunks,a,revision='test-revision',cache_dir=tmp_path)
    y=Dense(chunks,b,revision='test-revision',cache_dir=tmp_path)
    assert a.calls==1 and b.calls==0 and np.array_equal(x.matrix,y.matrix)

def test_invalid_quote_not_abstention():
    r=answer('срок хранения',core(),lambda q,e:json.dumps([{'chunk_id':'a','quote':'88 суток'}]))
    assert r['status']=='generation_invalid' and r['diagnostic']['reason']=='quote_not_in_source'
