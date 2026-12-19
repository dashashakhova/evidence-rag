from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class EvidenceChunk:
    chunk_id: str
    document_id: str
    document_title: str
    text: str
    search_text: str
    locator: dict
    topic: str = ''
    source_type: str = 'local'
    source_format: str = 'docx'
    ocr: bool | None = None
    path: str = ''
    def to_dict(self): return asdict(self)
