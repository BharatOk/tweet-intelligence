from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class VerificationRunnerTests(unittest.TestCase):
    def run_fixture(self, body=None, location="tests/unit/test_probe.py"):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'scripts').mkdir()
            (root/'tests/unit').mkdir(parents=True)
            (root/'unrelated-cwd').mkdir()
            (root/'tests/__init__.py').touch()
            (root/'tests/unit/__init__.py').touch()
            runner=Path(__file__).resolve().parents[2]/'scripts/run_python_tests.py'
            shutil.copyfile(runner,root/'scripts/run_python_tests.py')
            if body is not None:
                target=root/location
                target.parent.mkdir(parents=True,exist_ok=True)
                (target.parent/'__init__.py').touch()
                target.write_text(body,encoding='utf-8')
            return subprocess.run([sys.executable,str(root/'scripts/run_python_tests.py')],
                                  cwd=root/'unrelated-cwd',capture_output=True,text=True,timeout=20)

    def test_empty_suite_is_not_success(self):
        result=self.run_fixture()
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertIn('No Python tests were discovered',result.stderr)

    def test_assertion_failure_propagates(self):
        result=self.run_fixture('import unittest\nclass Probe(unittest.TestCase):\n def test_case(self): self.fail("controlled failure")\n')
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertIn('controlled failure',result.stderr)

    def test_passing_suite_runs_from_the_script_root(self):
        result=self.run_fixture('import unittest\nclass Probe(unittest.TestCase):\n def test_case(self): self.assertTrue(True)\n')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('Collected 1 Python tests',result.stdout)
        self.assertIn('Ran 1 test',result.stderr)

    def test_collection_failure_propagates(self):
        result=self.run_fixture('raise RuntimeError("controlled collection failure")\n')
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertIn('controlled collection failure',result.stderr)

    def test_root_integration_and_stress_scopes_are_not_silently_dropped(self):
        body='import unittest\nclass Probe(unittest.TestCase):\n def test_case(self): self.assertTrue(True)\n'
        for location in ['tests/test_probe.py','tests/integration/test_probe.py','tests/stress/test_probe.py']:
            with self.subTest(location=location):
                result=self.run_fixture(body,location)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn('Ran 1 test',result.stderr)
