"""Explicit public query only; never forwards local evidence."""
import json, urllib.parse, urllib.request, hashlib

def wikipedia(query, timeout=8, opener=urllib.request.urlopen):
    if not query.strip(): return []
    params={'action':'query','generator':'search','gsrsearch':query,'gsrnamespace':0,'gsrlimit':3,'prop':'extracts','exintro':1,'explaintext':1,'exchars':1200,'format':'json'}
    req=urllib.request.Request('https://ru.wikipedia.org/w/api.php?'+urllib.parse.urlencode(params),headers={'User-Agent':'EvidenceRAG/0.7 educational prototype'})
    with opener(req,timeout=timeout) as response:
        data=json.loads(response.read(2_000_000))
    if 'error' in data: raise RuntimeError('Wikipedia API error')
    hits=[]
    for p in sorted(data.get('query',{}).get('pages',{}).values(),key=lambda p:p.get('index',999)):
        if not p.get('extract'): continue
        url='https://ru.wikipedia.org/?curid='+str(int(p['pageid']))
        cid='EXT-'+hashlib.sha256(url.encode()).hexdigest()[:16]
        hits.append(dict(chunk_id=cid,document_id=cid,document_title=p['title'],text=p['extract'],source_type='external',path=url,locator={'url':url}))
    return hits
