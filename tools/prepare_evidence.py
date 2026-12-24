# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Restore the canonical evidence payload from the checked-in compressed archive."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'evidence/CAGE2_Anonymous_Reviewer_Evidence.zip'
EXPECTED = '4f6e04ec677efd4a6906368f9711ba439438d41005cfaa7d4ccd45469fff8235'

def main():
    if not ARCHIVE.exists():
        parts = sorted((ROOT/'evidence/archive_parts').glob('evidence.zip.part*'))
        if len(parts) != 6:
            raise SystemExit('Expected six archive parts; obtain a complete repository checkout.')
        temporary = ARCHIVE.with_suffix('.assembling')
        with temporary.open('wb') as output:
            for part in parts:
                with part.open('rb') as source:
                    import shutil
                    shutil.copyfileobj(source, output)
        with temporary.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != EXPECTED:
                temporary.unlink()
                raise SystemExit('Reassembled archive SHA256 mismatch')
        temporary.rename(ARCHIVE)
    with ARCHIVE.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != EXPECTED:
        raise SystemExit('Archive SHA256 mismatch; no files extracted.')
    prefix = 'CAGE2_Anonymous_Evidence/'
    with zipfile.ZipFile(ARCHIVE) as archive:
        # Check every destination and existing file before making changes.
        entries = []
        for item in archive.infolist():
            if item.is_dir():
                continue
            if not item.filename.startswith(prefix):
                raise SystemExit('Unexpected archive path')
            relative = Path(item.filename[len(prefix):])
            if relative.is_absolute() or '..' in relative.parts:
                raise SystemExit('Unsafe archive path')
            destination = ROOT / 'campaign' / relative
            if destination.exists():
                with archive.open(item) as stream:
                    expected = hashlib.file_digest(stream, 'sha256').hexdigest()
                with destination.open('rb') as stream:
                    actual = hashlib.file_digest(stream, 'sha256').hexdigest()
                if actual != expected:
                    raise SystemExit(f'Refusing to overwrite modified evidence: {relative}')
            entries.append((item, destination))
        restored = 0
        for item, destination in entries:
            if destination.exists():
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(item) as stream, destination.open('wb') as output:
                import shutil
                shutil.copyfileobj(stream, output)
            restored += 1
    print(json.dumps({'archive_sha256': digest, 'restored_files': restored,
                      'payload_directory': 'campaign'}, indent=2))

if __name__ == '__main__':
    main()
