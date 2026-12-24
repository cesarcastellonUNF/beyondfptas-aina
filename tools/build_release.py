# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Export a deterministic, history-free release candidate from a committed tree."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import re
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]

def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args])

def build(root,revision,out):
    root,out=Path(root).resolve(),Path(out).resolve()
    if out.exists() and any(out.iterdir()):
        raise ValueError('Release output must be new or empty')
    tree=git(root,'rev-parse',revision+'^{tree}').decode().strip()
    entries=[]
    for record in git(root,'ls-tree','-rz','--full-tree',revision).split(b'\0'):
        if not record:continue
        header,path=record.split(b'\t',1)
        mode,kind,sha=header.decode().split();path=path.decode()
        parts=PurePosixPath(path).parts
        if (kind!='blob' or mode not in ('100644','100755') or '..' in parts
                or path.startswith('/') or '.git' in parts or '__pycache__' in parts
                or any(p.startswith('.venv') for p in parts)
                or parts[0] in ('outputs','internal_review')
                or path in ('docs/manuscript_notes.md','RELEASE_MANIFEST.json')):
            raise ValueError('Unexpected or private tracked release entry: '+path)
        entries.append((path,mode,sha))
    blobs={path:git(root,'cat-file','blob',sha) for path,mode,sha in entries}
    meta=json.loads(blobs['release.json'])
    version=meta['artifact_version']
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?',version):
        raise ValueError('Invalid artifact version')
    paper_hash=hashlib.sha256(blobs['paper/AINA_v1.tex']).hexdigest()
    if paper_hash!=meta['manuscript_sha256']:
        raise ValueError('Submitted manuscript hash differs')
    manifest=dict(schema_version=1,artifact_version=version,paper_version=meta['paper_version'],
                  source_tree=tree,git_history_included=False,
                  files={path:dict(size_bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
                         for path,data in sorted(blobs.items())})
    manifest_bytes=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode()
    name='beyondfptas-aina-v8.2-'+version
    out.mkdir(parents=True,exist_ok=True)
    target=out/(name+'.zip')
    modes={path:mode for path,mode,sha in entries}
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path,data in [*sorted(blobs.items()),('RELEASE_MANIFEST.json',manifest_bytes)]:
            info=zipfile.ZipInfo(name+'/'+path,date_time=(1980,1,1,0,0,0))
            info.create_system=3;info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=(int(modes.get(path,'100644'),8)<<16)
            archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    with target.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    (out/(name+'.sha256')).write_text(digest+'  '+target.name+'\n')
    (out/(name+'.manifest.json')).write_bytes(manifest_bytes)
    return dict(archive=str(target),sha256=digest,files=len(blobs),source_tree=tree,
                artifact_version=version,git_history_included=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',default='HEAD')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(build(ROOT,args.revision,args.out),indent=2))

if __name__=='__main__':main()
