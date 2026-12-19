import io, zipfile, json
from evidence_rag.ingestion import ingest,parse_docx,chunk_blocks,normalize
from evidence_rag.retrieval import BM25

def test_order():
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z: z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Первый</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Таблица</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:p><w:r><w:t>Последний</w:t></w:r></w:p></w:body></w:document>')
    assert parse_docx(b.getvalue())==[(1,'Первый'),(2,'Таблица'),(3,'Последний')]
def test_chunk():
    text='слово '*100; c=chunk_blocks([(1,text)],{'id':'x','title':'x','path':'x'},100,20)
    assert all(0<len(x.text)<=100 for x in c)
    assert ''.join(x.text for x in c)==text
    assert len({x.chunk_id for x in c})==len(c)
def test_transfer(tmp_path):
    (tmp_path/'a.txt').write_text('Срок отпуска 28 дней',encoding='utf8'); (tmp_path/'b.txt').write_text('Пароль необходимо сменить',encoding='utf8')
    c,r=ingest(tmp_path); assert r['documents']==2 and not r['errors']; idx=BM25(c)
    assert idx.search('отпуска')[0]['path']=='a.txt'; assert idx.search('пароль')[0]['path']=='b.txt'; assert idx.search('xyz')==[]; assert idx.search('')==[]
    assert ingest(tmp_path)[0]==c
    assert idx.search('пароль')==idx.search('пароль')
def test_bad_file(tmp_path):
    (tmp_path/'bad.docx').write_bytes(b'bad'); (tmp_path/'ok.txt').write_text('Текст',encoding='utf8'); c,r=ingest(tmp_path); assert len(c)==1 and len(r['errors'])==1

def test_manifest_hash(tmp_path):
    (tmp_path/'x.txt').write_text('Текст',encoding='utf8'); (tmp_path/'manifest.jsonl').write_text(json.dumps({'id':'x','sha256':'bad'})); c,r=ingest(tmp_path); assert not c and r['errors']

def test_metrics(tmp_path):
    from evidence_rag.evaluation import evaluate
    (tmp_path/'a.txt').write_text('отпуск',encoding='utf8'); c,_=ingest(tmp_path)
    r=evaluate(BM25(c),[{'query':'отпуск','relevant_document_ids':[c[0].document_id]}]); assert r['metrics']=={'recall':1.0,'mrr':1.0,'ndcg':1.0}
