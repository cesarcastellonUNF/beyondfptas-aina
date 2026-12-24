# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Check release determinism, exclusion of history, and detection of changed files."""
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'tools'/(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
builder=load('build_release');verifier=load('verify_release')

class ReleaseTests(unittest.TestCase):
    def setup_repo(self,root):
        subprocess.run(['git','init','-q',str(root)],check=True)
        (root/'paper').mkdir();paper=b'Preserved manuscript\n'
        (root/'paper/AINA_v1.tex').write_bytes(paper)
        (root/'release.json').write_text(json.dumps(dict(artifact_version='1.0.0-rc.1',paper_version='AINA v8.2',manuscript_sha256=hashlib.sha256(paper).hexdigest())))
        subprocess.run(['git','-C',str(root),'add','.'],check=True)
        subprocess.run(['git','-C',str(root),'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture'],check=True)

    def test_export_is_deterministic_and_ignores_untracked_notes(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.setup_repo(root)
            (root/'private_review.md').write_text('untracked internal note')
            a=builder.build(root,'HEAD',root/'one');b=builder.build(root,'HEAD',root/'two')
            self.assertEqual(a['sha256'],b['sha256'])
            result=verifier.verify_archive(a['archive']);self.assertEqual(result['files_verified'],2)
            with zipfile.ZipFile(a['archive']) as archive:
                self.assertFalse(any('/.git/' in p or 'private_review' in p for p in archive.namelist()))

    def test_changed_member_fails_verification(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.setup_repo(root)
            a=builder.build(root,'HEAD',root/'one');bad=root/'bad.zip'
            with zipfile.ZipFile(a['archive']) as source,zipfile.ZipFile(bad,'w') as dest:
                for name in source.namelist():
                    data=source.read(name)
                    dest.writestr(name,b'changed' if name.endswith('/paper/AINA_v1.tex') else data)
            with self.assertRaises(ValueError):verifier.verify_archive(bad)

if __name__=='__main__':unittest.main()
