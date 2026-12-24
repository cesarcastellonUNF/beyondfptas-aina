# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Render caption-based replacement manuscript diagrams; requires Graphviz dot."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]/'paper/figures'
for name in ('defense_framework','evaluation_overview'):
    subprocess.run(['dot','-Tpng','-Gdpi=180',str(root/(name+'.dot')),
                    '-o',str(root/(name+'.png'))],check=True)
    subprocess.run(['dot','-Tsvg',str(root/(name+'.dot')),
                    '-o',str(root/(name+'.svg'))],check=True)
    print(name)
