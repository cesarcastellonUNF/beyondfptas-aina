# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Check every member of an exported release ZIP against its embedded manifest."""
from pathlib import PurePosixPath
import argparse
import hashlib
import json
import zipfile

def verify_archive(path):
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        if len(set(names))!=len(names):raise ValueError('Duplicate ZIP entries')
        for name in names:
            p=PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts or '.git' in p.parts:
                raise ValueError('Unsafe ZIP member')
        manifests=[n for n in names if n.endswith('/RELEASE_MANIFEST.json')]
        if len(manifests)!=1:raise ValueError('Expected one release manifest')
        manifest=json.loads(archive.read(manifests[0]))
        prefix=manifests[0].removesuffix('RELEASE_MANIFEST.json')
        expected={prefix+p for p in manifest['files']}|{manifests[0]}
        if set(names)!=expected:raise ValueError('Missing or unlisted release members')
        for name,record in manifest['files'].items():
            with archive.open(prefix+name) as stream:
                digest=hashlib.file_digest(stream,'sha256').hexdigest()
            if archive.getinfo(prefix+name).file_size!=record['size_bytes'] or digest!=record['sha256']:
                raise ValueError('Release member hash/size mismatch: '+name)
        return dict(artifact_version=manifest['artifact_version'],files_verified=len(manifest['files']),
                    source_tree=manifest['source_tree'],failures=0,git_history_included=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',required=True)
    args=parser.parse_args()
    print(json.dumps(verify_archive(args.archive),indent=2))

if __name__=='__main__':main()
