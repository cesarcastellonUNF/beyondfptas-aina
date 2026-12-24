# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Launch the unchanged evaluator without inheriting a parent Git identity.

Activate the simulator environment, then pass the evaluator's usual flags.
For Git-free snapshots, protocol.git_commit is null; use the recorded source hashes.
"""
from pathlib import Path
import argparse
import os
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]

def simulator_environment(repo):
    env=os.environ.copy()
    # Git ignores a ceiling equal to its working directory. The parent stops
    # discovery above the snapshot while still permitting a real .git inside it.
    env['GIT_CEILING_DIRECTORIES']=str(Path(repo).resolve().parent)
    return env

def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--repo',type=Path,required=True)
    args,remaining=parser.parse_known_args()
    repo=args.repo.resolve()
    result=subprocess.run([sys.executable,'-B',str(ROOT/'campaign/source/evaluate.py'),
                           '--repo',str(repo),*remaining],env=simulator_environment(repo))
    raise SystemExit(result.returncode)

if __name__=='__main__':main()
