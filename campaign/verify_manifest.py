"""Check all anonymous-package payload hashes; Python standard library only."""
from pathlib import Path
import hashlib,json,sys
root=Path(__file__).resolve().parent
manifest=json.loads((root/'manifest.json').read_text())
failed=[]
for name,record in manifest['files'].items():
 p=root/name
 if not p.is_file():failed.append((name,'missing'));continue
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 if p.stat().st_size!=record['size_bytes'] or h.hexdigest()!=record['sha256']:failed.append((name,'hash/size mismatch'))
actual={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file()}
allowed=set(manifest['files'])|{'manifest.json','SHA256SUMS'}
extra=actual-allowed
print(json.dumps({'payload_files_checked':len(manifest['files']),'failures':failed,'unlisted_files':sorted(extra)},indent=2))
sys.exit(bool(failed or extra))
