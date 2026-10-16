import tempfile
import unittest
from pathlib import Path
from app.editor import FieldEdit, preview, apply, EditConflict
from app.graph import build_graph


class EditorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.file = self.root / 'models.py'
        self.file.write_text('from django.db import models as m\nclass Item(m.Model):\n    # keep this comment\n    title = m.CharField("Label", max_length=80, default="hello")  # keep too\n\n    def display(self):\n        return self.title\n')

    def edit(self, **kwargs):
        return FieldEdit(project=str(self.root), model='models.Item', name='title', type='CharField', existing='title', options={'max_length': 120, 'null': True}, **kwargs)

    def test_preview_apply_preserves_source_and_updates_graph(self):
        original = self.file.read_bytes()
        result = preview(self.root, self.edit())
        self.assertEqual(original, self.file.read_bytes())
        apply(self.root, self.edit(revision=result['revision']))
        source = self.file.read_text()
        self.assertIn('# keep this comment', source)
        self.assertIn('default="hello")  # keep too', source.replace(', null=True', ''))
        self.assertIn('def display(self):', source)
        field = next(f for f in build_graph(self.root).nodes[0].fields if f.name == 'title')
        self.assertEqual(field.options['max_length'], 120)
        self.assertTrue(field.nullable)

    def test_conflict_and_missing_preview(self):
        result = preview(self.root, self.edit())
        self.file.write_text(self.file.read_text() + '# external change\n')
        with self.assertRaises(EditConflict):
            apply(self.root, self.edit(revision=result['revision']))
        with self.assertRaises(ValueError):
            apply(self.root, self.edit())

    def test_add_field_and_duplicate_rejected(self):
        edit = FieldEdit(project=str(self.root), model='models.Item', name='price', type='DecimalField', options={'max_digits': 10, 'decimal_places': 2})
        edit.revision = preview(self.root, edit)['revision']
        apply(self.root, edit)
        self.assertIn('price = m.DecimalField(max_digits=10, decimal_places=2)', self.file.read_text())
        edit.revision = None
        with self.assertRaises(ValueError):
            preview(self.root, edit)

    def test_invalid_expression_and_implicit_field_rejected(self):
        for edit in [self.edit().model_copy(update={'name': 'bad-name'}), self.edit().model_copy(update={'type': 'ForeignKey'}), self.edit().model_copy(update={'existing': 'id', 'name': 'id'})]:
            with self.assertRaises(ValueError):
                preview(self.root, edit)

    def test_unicode_and_multiline_call(self):
        self.file.write_text('from django.db import models\nclass Item(models.Model):\n    title = models.CharField("Китоб",\n        max_length=80,\n    )  # preserved\n')
        edit = self.edit()
        edit.revision = preview(self.root, edit)['revision']
        apply(self.root, edit)
        self.assertIn('"Китоб"', self.file.read_text())
        self.assertIn('# preserved', self.file.read_text())
