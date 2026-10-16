import tempfile
import unittest
from pathlib import Path
from app.graph import build_graph


class SpecialFieldTests(unittest.TestCase):
    def graph(self, source):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'models.py').write_text(source, encoding='utf-8')
            return build_graph(root)

    def test_explicit_parent_link_is_single_inheritance_edge(self):
        graph = self.graph('''from django.db import models
class Parent(models.Model):
    title = models.CharField(max_length=20)
class Child(Parent):
    owner = models.OneToOneField('Parent', parent_link=True, on_delete=models.CASCADE, related_name='child')
''')
        child = next(node for node in graph.nodes if node.name == 'Child')
        self.assertEqual([f.name for f in child.fields], ['owner'])
        self.assertTrue(child.fields[0].primary_key)
        self.assertTrue(child.fields[0].unique)
        self.assertEqual(len(graph.edges), 1)
        edge = graph.edges[0]
        self.assertEqual((edge.field, edge.relation, edge.target), ('owner', 'Inheritance', 'models.Parent'))
        self.assertEqual(edge.related_name, 'child')
        self.assertEqual(edge.on_delete, 'CASCADE')

    def test_composite_primary_key_has_no_fake_id(self):
        graph = self.graph('''from django.db import models
class Membership(models.Model):
    pk = models.CompositePrimaryKey('user_id', 'team_id')
    user_id = models.IntegerField()
    team_id = models.IntegerField()
''')
        fields = {f.name: f for f in graph.nodes[0].fields}
        self.assertNotIn('id', fields)
        self.assertTrue(fields['pk'].primary_key)
        self.assertTrue(fields['pk'].unique)
        self.assertEqual(fields['pk'].options['component_fields'], ['user_id', 'team_id'])

    def test_generic_relationships_are_diagnosed(self):
        graph = self.graph('''from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
class Item(models.Model):
    content_object = GenericForeignKey()
    children = GenericRelation('Item')
''')
        warnings = [item for item in graph.diagnostics if item.code == 'unsupported_field']
        self.assertEqual(len(warnings), 2)
        self.assertEqual(graph.edges, [])
