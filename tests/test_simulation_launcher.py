# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""A Git-free simulator inside a repository must not inherit its parent's SHA."""
from pathlib import Path
import importlib.util
import subprocess
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('launcher',Path(__file__).resolve().parents[1]/'tools/run_simulation.py')
launcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(launcher)

class SnapshotIdentityTests(unittest.TestCase):
    def test_git_discovery_stops_at_snapshot_parent(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            subprocess.run(['git','init','-q',str(root)],check=True)
            snapshot=root/'outputs/simulator';snapshot.mkdir(parents=True)
            command=['git','-C',str(snapshot),'rev-parse','--show-toplevel']
            before=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(before.returncode,0)
            after=subprocess.run(command,env=launcher.simulator_environment(snapshot),capture_output=True,text=True)
            self.assertNotEqual(after.returncode,0)

if __name__=='__main__':unittest.main()
