import math,re
from collections import Counter,defaultdict
from .ingestion import normalize

def tokenize(text): return re.findall(r'[^\W_]+',normalize(text),flags=re.UNICODE)
class BM25:
    def __init__(self,chunks,k1=1.5,b=.75):
        if k1<=0 or not 0<=b<=1: raise ValueError('Invalid BM25 parameters')
        self.chunks=list(chunks); self.k1=k1; self.b=b; self.postings=defaultdict(list); self.lengths=[]
        for i,c in enumerate(self.chunks):
            tokens=tokenize(c.search_text); self.lengths.append(len(tokens))
            for term,tf in Counter(tokens).items(): self.postings[term].append((i,tf))
        self.avgdl=sum(self.lengths)/max(1,len(self.lengths)) or 1
    def search(self,query,k=5):
        if k<1: raise ValueError('k must be positive')
        scores=defaultdict(float); n=len(self.chunks)
        for term in sorted(set(tokenize(query))):
            posting=self.postings.get(term,()); df=len(posting); idf=math.log1p((n-df+.5)/(df+.5))
            for i,tf in posting:
                scores[i]+=idf*tf*(self.k1+1)/(tf+self.k1*(1-self.b+self.b*self.lengths[i]/self.avgdl))
        return [{'score':s,**self.chunks[i].to_dict()} for i,s in sorted(scores.items(),key=lambda x:(-x[1],self.chunks[x[0]].chunk_id))[:k]]
