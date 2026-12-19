"""CPU dense retrieval and reciprocal rank fusion."""
import numpy as np
import hashlib,json,os
from pathlib import Path
from .retrieval import BM25

class Dense:
    def __init__(self, chunks, encoder=None, revision=None, cache_dir=None):
        self.chunks=list(chunks)
        if encoder is None:
            from sentence_transformers import SentenceTransformer
            encoder=SentenceTransformer('intfloat/multilingual-e5-small', device='cpu', revision=revision)
        self.encoder=encoder
        passages=['passage: '+c.document_title+'\n'+c.search_text for c in self.chunks]
        self.matrix=None
        cache=None
        if cache_dir is not None and revision and self.chunks:
            key=hashlib.sha256(json.dumps([revision,passages],ensure_ascii=False).encode()).hexdigest()
            cache=Path(cache_dir)/("e5-"+key+".npy")
            if cache.is_file():
                try:
                    m=np.load(cache,allow_pickle=False)
                    if m.shape==(len(passages),384) and m.dtype==np.float32 and np.isfinite(m).all():self.matrix=m
                except (ValueError,OSError):pass
        if self.matrix is None and passages:
            self.matrix=self.encode(passages)
            if cache is not None:
                cache.parent.mkdir(parents=True,exist_ok=True)
                tmp=cache.with_suffix(".tmp.npy")
                np.save(tmp,self.matrix,allow_pickle=False)
                os.replace(tmp,cache)
    def encode(self, texts):
        x=np.asarray(self.encoder.encode(texts,batch_size=16,normalize_embeddings=True),dtype=np.float32)
        return x / np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-12)
    def search(self,query,k=5):
        if k<1: raise ValueError('k must be positive')
        if not query.strip() or self.matrix is None: return []
        scores=self.matrix @ self.encode(['query: '+query])[0]
        order=sorted(range(len(scores)),key=lambda i:(-scores[i],self.chunks[i].chunk_id))[:k]
        return [dict(self.chunks[i].to_dict(),score=float(scores[i])) for i in order]

class Hybrid:
    def __init__(self,chunks,encoder=None, revision=None, cache_dir=None):
        chunks=list(chunks); self.lexical=BM25(chunks); self.dense=Dense(chunks,encoder,revision,cache_dir)
    def search(self,query,k=5):
        if k<1: raise ValueError('k must be positive')
        scores={}; hits={}
        for engine in (self.lexical,self.dense):
            for rank,h in enumerate(engine.search(query,max(20,k)),1):
                cid=h['chunk_id']; hits[cid]=h; scores[cid]=scores.get(cid,0)+1/(60+rank)
        return [dict(hits[cid],score=scores[cid]) for cid in sorted(scores,key=lambda c:(-scores[c],c))[:k]]
