"""Capture and verify immutable release inputs; no claim of quality acceptance."""
import argparse, hashlib, json, platform, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def hashes(root=ROOT):
    paths=[root/'pyproject.toml']
    for folder in ('src','configs','eval','tests','scripts','notebooks'):
        paths.extend(p for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and '.egg-info' not in str(p) and p.suffix in ('.py','.json','.jsonl','.ipynb','.toml','.txt','.html'))
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}
def capture(out, revisions):
    if any(not isinstance(v,str) or len(v)!=40 or any(c not in '0123456789abcdef' for c in v) for v in revisions.values()): raise ValueError('Require exact model commit hashes')
    if set(revisions)!= {'embedding','generation'}: raise ValueError('Both model revisions required')
    data={'files':hashes(),'model_revisions':revisions,'python':sys.version,'platform':platform.platform(),'pip_freeze':subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True).splitlines()}
    Path(out).write_text(json.dumps(data,indent=2),encoding='utf8');return data
def verify(path):
    return json.loads(Path(path).read_text())['files']==hashes()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest');a=p.parse_args();sys.exit(0 if verify(a.manifest) else 1)
