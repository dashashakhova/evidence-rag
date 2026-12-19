import argparse, collections, csv, hashlib, io, json, re, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def sha(b): return hashlib.sha256(b).hexdigest()
def norm(t): return ' '.join(t.casefold().split())
def inspect_doc(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        bad=z.testzip()
        if bad: raise ValueError('CRC: '+bad)
        root=ET.fromstring(z.read('word/document.xml'))
        body=root.find(W+'body')
        if body is None: raise ValueError('Missing body')
        ps=list(body.iter(W+'p')); texts=[''.join(t.text or '' for t in p.iter(W+'t')) for p in ps]
        text='\n'.join(texts); tables=list(body.iter(W+'tbl'))
        styles=collections.Counter(p.find(W+'pPr/'+W+'pStyle').get(W+'val','') for p in ps if p.find(W+'pPr/'+W+'pStyle') is not None)
        return dict(paragraphs=len(ps),nonempty_paragraphs=sum(bool(t.strip()) for t in texts),chars=len(text),words=len(re.findall(r'\S+',text)),tables=len(tables),table_rows=sum(1 for _ in body.iter(W+'tr')),table_cells=sum(1 for _ in body.iter(W+'tc')),numbered_paragraphs=sum(p.find(W+'pPr/'+W+'numPr') is not None for p in ps),heading_styles=sum(v for k,v in styles.items() if re.search('heading|заголов',k,re.I)),styles=dict(styles),media_files=sum(n.startswith('word/media/') for n in z.namelist()),header_footer_parts=sum(bool(re.fullmatch(r'word/(header|footer)\d+\.xml',n)) for n in z.namelist()),replacement_chars=text.count('\ufffd'),cyrillic_chars=len(re.findall('[А-Яа-яЁё]',text)),text_sha256=sha(norm(text).encode()),numbered_text_paragraphs=sum(bool(re.match(r'^\s*\d+(?:\.\d+)*[.)]?\s+',t)) for t in texts),sample_start=text[:240])
def audit(path):
    rows=[]; errors=[]
    with zipfile.ZipFile(path) as z:
        bad=z.testzip(); names=z.namelist(); manifests=[n for n in names if n.endswith('/manifest.jsonl') or n=='manifest.jsonl']; assert len(manifests)==1
        m=manifests[0]; prefix=m[:-len('manifest.jsonl')]; records=[json.loads(l) for l in z.read(m).decode('utf-8-sig').splitlines() if l.strip()]; files=[n for n in names if n.lower().endswith('.docx')]; ids=collections.Counter(r['id'] for r in records)
        for r in records:
            name=prefix+'documents/'+r['id']+'.docx'; row={**r,'path':name,'status':'ok'}
            try:
                b=z.read(name); row.update(bytes=len(b),hash_match=sha(b)==r['sha256']); row.update(inspect_doc(b))
                if not row['hash_match'] or not row['nonempty_paragraphs']: raise ValueError('Hash mismatch or empty text')
            except Exception as e: row.update(status='error',error=str(e)); errors.append({'id':r['id'],'error':str(e)})
            rows.append(row)
        ok=[r for r in rows if r['status']=='ok']; groups=collections.defaultdict(list)
        for r in ok: groups[r['text_sha256']].append(r['id'])
        summary=dict(archive_sha256=sha(Path(path).read_bytes()),archive_crc_error=bad,manifest_records=len(records),docx_files=len(files),ok=len(ok),errors=errors,duplicate_ids=[k for k,v in ids.items() if v>1],duplicate_archive_names=[k for k,v in collections.Counter(names).items() if v>1],unlisted_files=sorted(set(files)-{r['path'] for r in rows}),topics=dict(collections.Counter(r['topic'] for r in records)),source_formats=dict(collections.Counter(r['source_format'] for r in records)),ocr=dict(collections.Counter(str(r['ocr']) for r in records)),transforms=dict(collections.Counter(t for r in records for t in r['transforms'])),duplicate_text_groups=[v for v in groups.values() if len(v)>1],totals={k:sum(r[k] for r in ok) for k in ['bytes','paragraphs','nonempty_paragraphs','chars','words','tables','table_rows','table_cells','numbered_paragraphs','heading_styles','media_files','header_footer_parts','replacement_chars','numbered_text_paragraphs']},docs_with={k:sum(r[k]>0 for r in ok) for k in ['tables','heading_styles','numbered_paragraphs','numbered_text_paragraphs','media_files','header_footer_parts','replacement_chars']},shortest=sorted([(r['chars'],r['id']) for r in ok])[:5],longest=sorted([(r['chars'],r['id']) for r in ok],reverse=True)[:5])
    return summary,rows
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('archive'); p.add_argument('--out',default='reports'); a=p.parse_args(); out=Path(a.out); out.mkdir(parents=True,exist_ok=True); s,r=audit(a.archive)
    (out/'data_audit.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8'); (out/'document_inventory.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in r),encoding='utf-8'); keys=sorted(set().union(*(x.keys() for x in r))); keys.remove('sample_start')
    with (out/'document_inventory.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore'); w.writeheader(); w.writerows(r)
    print(json.dumps(s,ensure_ascii=False,indent=2)); raise SystemExit(bool(s['errors'] or s['archive_crc_error'] or s['duplicate_ids'] or s['unlisted_files'] or s['duplicate_archive_names']))
