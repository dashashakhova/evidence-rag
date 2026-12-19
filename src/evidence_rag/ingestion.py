import hashlib, io, json, re, unicodedata, zipfile
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from .contracts import EvidenceChunk
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
DISCLAIMER = 'Учебный документ. Все реальные данные заменены на учебные псевдонимы. Электронные адреса на example.org недействительны. Подготовлен для учебных целей RAG-хакатона.'
def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().replace('ё','е').split())
def paragraph(p):
    return ''.join((n.text or '') if n.tag == W+'t' else '\t' if n.tag == W+'tab' else '\n' if n.tag in (W+'br',W+'cr') else '' for n in p.iter())
def parse_docx(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        body=ET.fromstring(z.read('word/document.xml')).find(W+'body')
    if body is None: raise ValueError('Missing document body')
    blocks=[]
    for i,b in enumerate(body,1):
        if b.tag==W+'p':
            t=paragraph(b)
            if t.strip(): blocks.append((i,t))
        elif b.tag==W+'tbl':
            for j,row in enumerate(b.findall(W+'tr'),1):
                t=' | '.join('\n'.join(paragraph(p) for p in cell.iter(W+'p')) for cell in row.findall(W+'tc'))
                if t.strip(' |\n'): blocks.append((i,t))
    return blocks

def chunk_blocks(blocks, meta, size=1500, overlap=250):
    if not 0 <= overlap < size or size<100: raise ValueError('Invalid chunk settings')
    # Split long blocks at whitespace; preserve all characters except boundary whitespace.
    pieces=[]
    for loc,text in blocks:
        if normalize(text)==normalize(DISCLAIMER): continue
        while len(text)>size:
            cut=text.rfind(' ',0,size+1)
            if cut<size//2: cut=size
            pieces.append((loc,text[:cut])); text=text[cut:]
        if text.strip(): pieces.append((loc,text))
    out=[]; start=0
    while start<len(pieces):
        end=start; length=0
        while end<len(pieces) and length+len(pieces[end][1])+(end>start)<=size:
            length+=len(pieces[end][1])+(end>start); end+=1
        text='\n'.join(t for _,t in pieces[start:end]); loc={'block_start':pieces[start][0],'block_end':pieces[end-1][0]}
        out.append(EvidenceChunk(chunk_id=f"{meta['id']}::{len(out)+1:05d}",document_id=meta['id'],document_title=meta['title'],text=text,search_text=normalize(text),locator=loc,topic=meta.get('topic',''),source_format=meta.get('source_format','docx'),ocr=meta.get('ocr'),path=meta['path']))
        if end==len(pieces): break
        nxt=end; n=0
        while nxt>start+1 and n+len(pieces[nxt-1][1])+1<=overlap:
            nxt-=1; n+=len(pieces[nxt][1])+1
        start=nxt
    return out

def ingest(path, size=1500, overlap=250):
    path=Path(path); errors=[]; chunks=[]; processed=[]
    if path.is_dir():
        names=sorted(p.relative_to(path).as_posix() for p in path.rglob('*') if p.is_file()); read=lambda n:(path/n).read_bytes()
        return _ingest(names,read,size,overlap)
    with zipfile.ZipFile(path) as z:
        names=[n for n in z.namelist() if not n.endswith('/')]
        if len(names)!=len(set(names)): raise ValueError('Duplicate archive paths')
        return _ingest(names,z.read,size,overlap)

def _ingest(names,read,size,overlap):
    manifests=[n for n in names if PurePosixPath(n).name=='manifest.jsonl']; meta={}; errors=[]; chunks=[]; processed=[]
    if len(manifests)>1: raise ValueError('Multiple manifests')
    if manifests:
        for line in read(manifests[0]).decode('utf-8-sig').splitlines():
            if not line.strip(): continue
            r=json.loads(line); key=r['id']
            if key in meta: raise ValueError('Duplicate manifest ID: '+key)
            meta[key]=r
    seen=set()
    for name in sorted(names):
        suffix=PurePosixPath(name).suffix.lower()
        if suffix not in ('.docx','.txt','.md'):
            if suffix in ('.pdf','.doc','.xlsx','.pptx'): errors.append({'path':name,'error':'Unsupported format'})
            continue
        if PurePosixPath(name).name=='README.md': continue
        stem=PurePosixPath(name).stem; m=dict(meta.get(stem,{})); seen.add(stem)
        try:
            data=read(name)
            if m.get('sha256') and hashlib.sha256(data).hexdigest()!=m['sha256']: raise ValueError('SHA256 mismatch')
            m.setdefault('id',hashlib.sha256(name.encode()).hexdigest()[:20]); m.setdefault('title',stem); m['path']=name
            if any(x['id']==m['id'] for x in processed): raise ValueError('Duplicate document ID')
            blocks=parse_docx(data) if suffix=='.docx' else list(enumerate(data.decode('utf-8-sig').splitlines(),1))
            c=chunk_blocks(blocks,m,size,overlap)
            if not c: raise ValueError('No searchable text')
            chunks.extend(c); processed.append({'id':m['id'],'path':name,'chunks':len(c)})
        except Exception as e: errors.append({'path':name,'error':str(e)})
    errors.extend({'id':k,'error':'Manifest document missing'} for k in sorted(set(meta)-seen))
    return chunks,{'documents':len(processed),'chunks':len(chunks),'processed':processed,'errors':errors,'chunk_size':size,'overlap':overlap}
