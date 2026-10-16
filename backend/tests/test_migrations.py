import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.migrations import MigrationCheck, check


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'manage.py').write_text('# fixture')
        self.request = MigrationCheck(project=str(self.root), python=sys.executable)

    @patch('app.migrations.subprocess.run')
    def test_pending_changes_and_unapplied(self, run):
        run.side_effect = [subprocess.CompletedProcess([], 0, 'Migrations for shop:\n CreateModel\n', ''), subprocess.CompletedProcess([], 1, '', ''), subprocess.CompletedProcess([], 0, '[X] shop.0001\n[ ] shop.0002\n', '')]
        result = check(self.root, self.request)
        self.assertTrue(result['model_changes'])
        self.assertEqual(result['pending'], ['[ ] shop.0002'])
        args = run.call_args_list[0].args[0]
        self.assertIn('--dry-run', args)
        self.assertIn('--noinput', args)
        self.assertFalse(any('migrate' == part for call in run.call_args_list for part in call.args[0]))

    @patch('app.migrations.subprocess.run')
    def test_errors_are_not_reported_as_clean(self, run):
        run.return_value = subprocess.CompletedProcess([], 1, '', 'Database unavailable')
        result = check(self.root, self.request)
        self.assertIsNone(result['model_changes'])
        self.assertIsNone(result['pending'])

    @patch('app.migrations.subprocess.run')
    def test_timeout(self, run):
        run.side_effect = subprocess.TimeoutExpired('python', 20)
        with self.assertRaisesRegex(ValueError, 'timed out'):
            check(self.root, self.request)

    def test_manage_required(self):
        (self.root / 'manage.py').unlink()
        with self.assertRaisesRegex(ValueError, 'manage.py'):
            check(self.root, self.request)
