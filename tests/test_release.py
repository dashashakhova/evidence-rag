import json,zipfile
from evidence_rag.ingestion import ingest
from evidence_rag.retrieval import BM25
from evidence_rag.release import hashes
from evidence_rag.answer import answer

def test_new_zip_and_directory(tmp_path):
    folder=tmp_path/'new';folder.mkdir();(folder/'policy.txt').write_text('Срок хранения талона составляет 17 суток.',encoding='utf8');(folder/'guide.md').write_text('Код заявки указан на талоне.',encoding='utf8')
    z=tmp_path/'new.zip'
    with zipfile.ZipFile(z,'w') as f:
        for p in folder.iterdir():f.write(p,p.name)
    a,r=ingest(folder);b,s=ingest(z)
    assert a==b and r==s and r['documents']==2 and not r['errors']
    idx=BM25(b); assert idx.search('хранения')[0]['path']=='policy.txt'
    def gen(q,e):return json.dumps([{'chunk_id':e[0]['chunk_id'],'quote':'Срок хранения талона составляет 17 суток.'}])
    assert answer('хранения',idx,gen)['status']=='answered'
    assert answer('несуществующийxyz',idx,gen)['status']=='insufficient_evidence'

def test_hash_changes(tmp_path):
    (tmp_path/'src').mkdir();(tmp_path/'pyproject.toml').write_text('x');p=tmp_path/'src'/'a.py';p.write_text('a');a=hashes(tmp_path);p.write_text('b');assert a!=hashes(tmp_path)

def test_generation_failure():
    from test_advanced import chunks
    def fail(q,e):raise RuntimeError('model offline')
    assert answer('отпуск',BM25(chunks()),fail)['status']=='generation_unavailable'
