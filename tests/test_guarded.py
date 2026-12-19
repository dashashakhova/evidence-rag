from evidence_rag.answer import answer
from evidence_rag.guarded_selector import GuardedQwen
from evidence_rag.contracts import EvidenceChunk
from evidence_rag.retrieval import BM25

class SelectFirst:
    def __init__(self):self.calls=0
    def select(self,q,c):
        self.calls+=1
        return 1,{"reason":"test_double"}

def engine():
    return BM25([EvidenceChunk('a','a','A','Срок хранения талонов составляет 17 суток.','срок хранения талонов составляет 17 суток',{'block_start':1,'block_end':1})])

def test_guard_refuses_without_call():
    base=SelectFirst()
    r=answer('Какой серийный номер холодильника?', engine(), GuardedQwen(base))
    assert r['status']=='insufficient_evidence' and base.calls==0
    assert r['mode']=='qwen_guarded' and r['diagnostic'].get('eligible_count',0)==0

def test_guard_valid():
    base=SelectFirst()
    r=answer('Какой срок хранения талонов?',engine(),GuardedQwen(base))
    assert r['status']=='answered' and base.calls==1 and '17 суток' in r['answer']
    assert r['diagnostic']['eligible_count']>=1

def test_guard_remapping():
    weak=dict(terms=4,matched=1,coverage=.25,score=.3)
    good=dict(terms=4,matched=4,coverage=1.,score=1.)
    g=GuardedQwen(SelectFirst())
    assert g.select('question',[weak,good])[0]==2

def test_guard_handles_invalid_choice():
    class Invalid:
        def select(self,q,c):return 2,{}
    good=dict(terms=4,matched=4,coverage=1.,score=1.)
    weak=dict(terms=4,matched=1,coverage=.25,score=.3)
    assert GuardedQwen(Invalid()).select('question',[weak,good])[0]==3
