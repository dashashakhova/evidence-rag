import json
from evidence_rag.benchmark import run
class Engine:
    def search(self,q,k):return []
def test_benchmark(tmp_path):
    q=[dict(id='1',split='test',kind='answerable',query='x',relevant_document_ids=['a'])]
    r=run({'bm25':Engine()},q,tmp_path,lambda q,e:'[]')
    assert r['test']['bm25']['metrics']['recall']==0
    assert len(json.loads((tmp_path/'errors.json').read_text()))==2
