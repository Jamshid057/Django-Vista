"""Command routing tests without requiring Django for the static scanner suite."""
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch


class ShowModelsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manage = self.root / 'manage.py'
        self.manage.write_text('# manage fixture')
        class BaseCommand:
            pass
        class CommandError(Exception):
            pass
        django = types.ModuleType('django')
        conf = types.ModuleType('django.conf')
        conf.settings = types.SimpleNamespace(BASE_DIR=self.root)
        core = types.ModuleType('django.core')
        management = types.ModuleType('django.core.management')
        base = types.ModuleType('django.core.management.base')
        base.BaseCommand, base.CommandError = BaseCommand, CommandError
        modules = {'django': django, 'django.conf': conf, 'django.core': core, 'django.core.management': management, 'django.core.management.base': base}
        path = Path(__file__).resolve().parents[1] / 'app' / 'management' / 'commands' / 'showmodels.py'
        spec = importlib.util.spec_from_file_location('app.management.commands.showmodels', path)
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(self.module)
        self.error = CommandError
        self.command = self.module.Command()
        self.command.stdout = io.StringIO()

    def test_manage_directory_and_port(self):
        with patch.object(sys, 'argv', [str(self.manage), 'showmodels']), patch.object(self.module, 'main') as main:
            self.command.handle(project=None, port=8001, no_browser=True)
            main.assert_called_once_with(['serve', str(self.root.resolve()), '--port', '8001', '--no-browser'])

    def test_base_dir_fallback_and_browser_default(self):
        with patch.object(sys, 'argv', ['django-admin']), patch.object(self.module, 'main') as main:
            self.command.handle(project=None, port=8000, no_browser=False)
            main.assert_called_once_with(['serve', str(self.root.resolve()), '--port', '8000'])

    def test_override(self):
        target = self.root / 'other'
        target.mkdir()
        with patch.object(self.module, 'main') as main:
            self.command.handle(project=target, port=8000, no_browser=True)
            self.assertEqual(main.call_args.args[0][1], str(target.resolve()))

    def test_invalid_port_and_directory(self):
        with patch.object(self.module, 'main') as main:
            for options in [dict(project=None, port=0, no_browser=True), dict(project=self.root / 'missing', port=8000, no_browser=True)]:
                with self.assertRaises(self.error):
                    self.command.handle(**options)
            main.assert_not_called()
