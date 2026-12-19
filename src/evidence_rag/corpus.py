"""Corpus adapter: keep the frozen ingestion/retrieval core unchanged.

A conventional dataset contains documents/ and an optional manifest.jsonl.
README and other packaging metadata outside documents/ are excluded.
The original file paths and manifest IDs are preserved.
"""
import json
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from .ingestion import ingest

def _manifest_for(names):
    stems=[PurePosixPath(n).stem for n in names]
    if len(set(stems))!=len(stems):
        raise ValueError("Duplicate document filename stems")
    return "\n".join(json.dumps({"id":s,"title":s},ensure_ascii=False) for s in stems).encode("utf-8")

def _package(names, read, docs, manifest):
    if not docs:
        raise ValueError("No documents in documents/ folder")
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/"knowledge.zip"
        with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED) as out:
            for name in sorted(docs):
                out.writestr(name,read(name))
            if manifest:
                out.writestr(manifest,read(manifest))
            else:
                out.writestr("manifest.jsonl",_manifest_for(docs))
        return ingest(target)

def _doc_names(names,prefix):
    return [n for n in names if n.startswith(prefix) and not n.endswith("/") and PurePosixPath(n).suffix.lower() in (".docx",".txt",".md",".pdf",".doc",".xlsx",".pptx")]

def ingest_knowledge(path):
    path=Path(path)
    if path.is_dir():
        root=path.parent if path.name=="documents" else path
        docs_dir=path if path.name=="documents" else path/"documents"
        if docs_dir.is_dir():
            names=[p.relative_to(root.parent).as_posix() for p in root.rglob("*") if p.is_file()]
            prefix=docs_dir.relative_to(root.parent).as_posix()+"/"
            manifest=(root/"manifest.jsonl").relative_to(root.parent).as_posix()
            return _package(names,lambda n:(root.parent/n).read_bytes(),_doc_names(names,prefix),manifest if manifest in names else None)
        # DATA_DIR can also be a flat folder of DOCX with no parent package.
        files=sorted(p for p in path.iterdir() if p.is_file() and p.suffix.lower()==".docx")
        if files:
            names=[p.name for p in files]
            return _package(names,lambda n:(path/n).read_bytes(),names,"manifest.jsonl" if (path/"manifest.jsonl").is_file() else None)
        return ingest(path)
    with zipfile.ZipFile(path) as z:
        names=[n for n in z.namelist() if not n.endswith("/")]
        if len(set(names))!=len(names):
            raise ValueError("Duplicate archive paths")
        prefixes={n.split("documents/")[0]+"documents/" for n in names if "/documents/" in n or n.startswith("documents/")}
        if not prefixes:
            return ingest(path)
        if len(prefixes)!=1:
            raise ValueError("Archive contains multiple documents/ folders; specify a single corpus")
        prefix=prefixes.pop()
        parent=prefix[:-len("documents/")]
        manifest=parent+"manifest.jsonl"
        return _package(names,z.read,_doc_names(names,prefix),manifest if manifest in names else None)
