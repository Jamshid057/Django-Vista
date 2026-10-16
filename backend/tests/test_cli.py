from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from app.cli import main


class CliTests(unittest.TestCase):
    def test_graph_writes_json_to_stdout_and_file(self):
        root = Path(__file__).resolve().parents[2] / 'examples' / 'sample_project'
        output = io.StringIO()
        with redirect_stdout(output):
            main(['graph', str(root)])
        graph = json.loads(output.getvalue())
        self.assertEqual(len(graph['nodes']), 8)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'graph.json'
            main(['graph', str(root), '--output', str(target)])
            self.assertEqual(json.loads(target.read_text()), graph)

    def test_invalid_project_fails_before_serving(self):
        with tempfile.TemporaryDirectory() as directory:
            for command in ('graph', 'serve'):
                error = io.StringIO()
                with redirect_stderr(error), self.assertRaises(SystemExit) as caught:
                    main([command, str(Path(directory) / 'missing')])
                self.assertEqual(caught.exception.code, 2)
                self.assertIn('existing directory', error.getvalue())

    def test_invalid_port_fails(self):
        error = io.StringIO()
        with redirect_stderr(error), self.assertRaises(SystemExit) as caught:
            main(['serve', '--port', '65536', '--no-browser'])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn('Port must be', error.getvalue())
