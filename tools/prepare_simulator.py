# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Extract the preserved simulator to a new output directory; never patch source."""
from pathlib import Path
import argparse
import hashlib
import json
import tarfile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', type=Path, default=root/'outputs/simulator')
args = parser.parse_args()
destination = args.out.resolve()
evidence = root/'campaign'
if destination == evidence or evidence in destination.parents:
    parser.error('Simulator output must be outside the canonical evidence directory')
if destination.exists() and any(destination.iterdir()):
    parser.error('Simulator destination must be new or empty')
snapshot = evidence/'simulator_snapshot/cage2-source-anonymous.tar.gz'
manifest = json.loads((evidence/'manifest.json').read_text())
expected = manifest['files']['simulator_snapshot/cage2-source-anonymous.tar.gz']['sha256']
with snapshot.open('rb') as stream:
    if hashlib.file_digest(stream,'sha256').hexdigest() != expected:
        parser.error('Simulator snapshot SHA256 mismatch')
destination.mkdir(parents=True, exist_ok=True)
with tarfile.open(snapshot) as archive:
    archive.extractall(destination, filter='data')
print(destination)
