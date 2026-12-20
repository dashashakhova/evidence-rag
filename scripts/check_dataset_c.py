"""Dataset C transfer and API smoke. Offline explicit mode, no model downloads."""
import argparse,json,sys,tempfile,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from evidence_rag.api import CorpusService,start_server
from evidence_rag.corpus import ingest_knowledge
from evidence_rag.benchmark import write_json
SAMPLES=[
("C-HALL-001","Сколько человек допускается в зале «Маяк»?","36"),
("C-ROOM-001","На сколько человек рассчитана переговорная «Контур»?","12"),
("C-GUEST-001","До какого времени подают заявку на разовый пропуск для посетителя?","14:00"),
("C-LOAD-001","До какого времени направляют перечень оборудования на ввоз?","12:00"),
("C-KIT-001","Сколько микрофонов содержит переносной комплект звука?","два ручных микрофона"),
("C-REC-001","За сколько рабочих дней подают заявку на запись выступления?","четыре рабочих дня"),
("C-STORE-001","Сколько дней хранят исходную видеозапись?","14 календарных дней"),
("C-STREAM-001","За сколько минут до начала эфира проверяют подключение?","20 минут"),
(None,"Каков серийный номер личного холодильника директора?",None)]
def req(base,endpoint,payload=None):
    r=urllib.request.Request(base+endpoint,data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r,timeout=60) as f:return json.loads(f.read())
def main():
    p=argparse.ArgumentParser();p.add_argument('dataset');p.add_argument('--out',default=str(ROOT/'reports/dataset_c'));a=p.parse_args()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        # Reproduce the README's DATA_DIR=documents layout, while preserving manifest IDs.
        with zipfile.ZipFile(a.dataset) as z:
            for n in z.namelist():
                f=(tmp/n).resolve()
                if not f.is_relative_to(tmp.resolve()):raise ValueError("Unsafe path")
            z.extractall(tmp)
        docs=next(tmp.rglob('documents'))
        c1,r1=ingest_knowledge(a.dataset);c2,r2=ingest_knowledge(docs)
        assert c1==c2 and r1==r2 and r2['documents']==8 and not r2['errors']
        s=CorpusService({'C':docs},tmp/'index',{},mode='extractive')
        server=start_server(s);base=f'http://127.0.0.1:{server.server_port}'
        try:
            before=req(base,'/health')
            indexed=req(base,'/index',{})
            health=req(base,'/health')
            assert health['index_ready'] and health['documents_indexed']==8 and health['chunks_indexed']==8
            rows=[]
            for gold,q,needle in SAMPLES:
                r=req(base,'/ask',{'question':q})
                ok=(r['status']=='insufficient_evidence' if gold is None else r['status']=='answered' and any(c['source_id']==gold and needle.casefold() in c['quote'].casefold() for c in r['citations']))
                rows.append({'question':q,'expected_document':gold,'expected_excerpt':needle,'check_pass':ok,'result':r})
                print(q,r['status'],ok,r['answer'][:190])
            write_json(out/'ingestion_report.json',r2)
            write_json(out/'api_smoke.json',{'before':before,'index':indexed,'health':health,'zip_directory_equal':True,'mode':'extractive','independent_test':False,'rows':rows})
            print('HEALTH:',health)
            print('provisional offline fact checks:',sum(r['check_pass'] for r in rows),len(rows))
        finally:server.shutdown();server.server_close()
if __name__=='__main__':main()
