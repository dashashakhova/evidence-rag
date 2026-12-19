import json
import zipfile
import urllib.request
import urllib.error
from pathlib import Path
from evidence_rag.corpus import ingest_knowledge
from evidence_rag.api import CorpusService, start_server
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def docx(path, text):
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('word/document.xml',f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>')

def corpus(tmp_path):
    root=tmp_path/'Dataset_new';(root/'documents').mkdir(parents=True)
    (root/'README.txt').write_text('Readme is not evidence',encoding='utf8')
    docx(root/'documents'/'TEST-001.docx','Срок хранения талонов составляет 17 суток.')
    (root/'manifest.jsonl').write_text(json.dumps({'id':'TEST-001','title':'Срок хранения'},ensure_ascii=False),encoding='utf8')
    return root

def test_corpus_readme_and_id(tmp_path):
    root=corpus(tmp_path)
    chunks,report=ingest_knowledge(root/'documents')
    assert report['documents']==1 and not report['errors'] and chunks[0].document_id=='TEST-001'
    z=tmp_path/'corpus.zip'
    with zipfile.ZipFile(z,'w') as f:
        for p in root.rglob('*'):
            if p.is_file():f.write(p,p.relative_to(root.parent).as_posix())
    assert ingest_knowledge(z)==(chunks,report)

def test_corpus_flat_without_manifest(tmp_path):
    root=tmp_path/'flat';root.mkdir()
    docx(root/'X-01.docx','Отчет готовится в течение пяти дней.')
    chunks,report=ingest_knowledge(root)
    assert report['documents']==1 and chunks[0].document_id=='X-01'

def request(base,path,payload=None):
    req=urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),
        headers={'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=10) as r:return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read())

def test_http_lifecycle(tmp_path):
    root=corpus(tmp_path)
    s=CorpusService({'C':root/'documents'},tmp_path/'index',{},mode='extractive')
    server=start_server(s)
    base=f'http://127.0.0.1:{server.server_port}'
    try:
        assert request(base,'/health')[1]['index_ready'] is False
        assert request(base,'/ask',{'question':'Срок хранения талонов?'})[0]==409
        code,h=request(base,'/index',{})
        assert code==200 and h['index_ready'] and h['documents_indexed']==1
        assert request(base,'/health')[1]['chunks_indexed']==1
        code,r=request(base,'/ask',{'question':'Какой срок хранения талонов?'})
        assert code==200 and r['status']=='answered' and '17 суток' in r['answer']
        assert r['sources'][0]['source_id']=='TEST-001'
        assert request(base,'/ask',{'question':''})[0]==400
        assert request(base,'/index',{'dataset':'../secret'})[0]==400
        with urllib.request.urlopen(base+'/') as r:
            assert r.status==200 and b'EvidenceRAG' in r.read()
    finally:server.shutdown();server.server_close()
