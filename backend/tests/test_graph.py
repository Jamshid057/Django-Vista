"""Contract tests using source fixtures; Django itself is never imported."""
from pathlib import Path
import json
import tempfile
import unittest

from app.graph import build_graph
from app.scanner import scan_models


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def source(self, path, source):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source)

    def graph(self):
        return build_graph(self.root)

    def test_public_api_rejects_missing_directory(self):
        with self.assertRaisesRegex(ValueError, 'existing directory'):
            build_graph(self.root / 'missing')

    def test_binary_defaults_do_not_break_json_snapshots(self):
        self.source('app/models.py', r'''from django.db import models
class Attachment(models.Model):
    payload = models.BinaryField(default=b'\xff')
''')
        graph = self.graph()
        json.dumps(graph.model_dump())
        field = next(field for field in graph.nodes[0].fields if field.name == 'payload')
        self.assertIsInstance(field.options['default'], str)

    def test_app_names_do_not_collide(self):
        for app in ('accounts', 'billing'):
            self.source(f'{app}/models.py', 'from django.db import models\nclass User(models.Model):\n    name = models.CharField(max_length=80)\n')
        graph = self.graph()
        self.assertEqual({node.id for node in graph.nodes}, {'accounts.models.User', 'billing.models.User'})

    def test_aliases_and_unrelated_model(self):
        self.source('app/models.py', 'from django.db.models import Model as DjangoModel, CharField as Text\nclass Model: pass\nclass Unrelated(Model): pass\nclass Person(DjangoModel):\n    name = Text(max_length=50)\n')
        graph = self.graph()
        self.assertEqual([node.name for node in graph.nodes], ['Person'])
        self.assertEqual(next(field for field in graph.nodes[0].fields if field.name == 'name').type, 'CharField')

    def test_cycle_reports_diagnostic(self):
        self.source('app/models.py', 'from django.db import models\nclass A(B): pass\nclass B(A): pass\nclass Healthy(models.Model): pass\n')
        graph = self.graph()
        self.assertIn('Healthy', [node.name for node in graph.nodes])
        self.assertTrue(graph.diagnostics)

    def test_syntax_error_preserves_valid_models(self):
        self.source('bad/models.py', 'class Broken(\n')
        self.source('good/models.py', 'from django.db import models\nclass Healthy(models.Model): pass\n')
        graph = self.graph()
        self.assertEqual([node.name for node in graph.nodes], ['Healthy'])
        self.assertTrue(any(d.file and d.line for d in graph.diagnostics))

    def test_relationships_and_field_flags(self):
        self.source('accounts/models.py', 'from django.db import models\nclass User(models.Model): pass\n')
        self.source('shop/models.py', '''from django.db import models
class Item(models.Model):
    code = models.CharField(max_length=20, primary_key=True, unique=True)
    owner = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="items", null=True)
    parent = models.OneToOneField("self", on_delete=models.SET_NULL, null=True)
    users = models.ManyToManyField("accounts.User", related_name="shared_items")
''')
        graph = self.graph()
        item = next(node for node in graph.nodes if node.name == 'Item')
        fields = {field.name: field for field in item.fields}
        self.assertTrue(fields['code'].primary_key)
        self.assertTrue(fields['code'].unique)
        self.assertTrue(fields['owner'].nullable)
        edges = {edge.field: edge for edge in graph.edges}
        self.assertEqual(edges['owner'].target, 'accounts.models.User')
        self.assertEqual(edges['parent'].target, item.id)
        self.assertEqual(edges['users'].target, 'accounts.models.User')
        self.assertEqual(edges['owner'].related_name, 'items')
        self.assertTrue(edges['owner'].on_delete.endswith('CASCADE'))
        self.assertEqual(len({edges[name].relation for name in ('owner', 'parent', 'users')}), 3)

    def test_abstract_and_concrete_inheritance(self):
        self.source('app/models.py', '''from django.db import models
class Timestamp(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        abstract = True
class Parent(Timestamp):
    title = models.CharField(max_length=40)
class Child(Parent):
    quantity = models.IntegerField(default=0)
''')
        graph = self.graph()
        parent = next(node for node in graph.nodes if node.name == 'Parent')
        created = next(field for field in parent.fields if field.name == 'created')
        self.assertEqual(created.inherited_from, 'app.models.Timestamp')
        self.assertTrue(any(edge.source.endswith('.Child') and edge.target == parent.id for edge in graph.edges))

    def test_scanner_skips_generated_directories(self):
        for path in ('app/models.py', 'app/models/extra.py', '.venv/vendor/models.py', 'node_modules/pkg/models.py', 'app/migrations/models.py', '__pycache__/models.py'):
            self.source(path, '')
        self.assertEqual({path.relative_to(self.root).as_posix() for path in scan_models(self.root)}, {'app/models.py', 'app/models/extra.py'})

    def test_split_modules_and_cross_app_import(self):
        self.source('catalog/models/__init__.py', 'from .products import Product\n')
        self.source('catalog/models/products.py', 'from django.db import models\nclass Product(models.Model): pass\n')
        self.source('orders/models.py', 'from django.db import models\nfrom catalog.models import Product as PurchasedProduct\nclass Line(models.Model):\n    product = models.ForeignKey(PurchasedProduct, on_delete=models.PROTECT)\n')
        graph = self.graph()
        self.assertEqual(len(graph.nodes), 2)
        self.assertEqual(graph.edges[0].target, 'catalog.models.products.Product')

    def test_unresolved_relationship_reports_diagnostic(self):
        self.source('app/models.py', 'from django.db import models\nclass Item(models.Model):\n    missing = models.ForeignKey("missing.Thing", on_delete=models.CASCADE)\n')
        graph = self.graph()
        self.assertEqual(len(graph.nodes), 1)
        self.assertFalse(graph.edges)
        self.assertTrue(any(d.code == 'unresolved_relation' for d in graph.diagnostics))

    def test_sample_project_has_resolved_through_model(self):
        root = Path(__file__).resolve().parents[2] / 'examples' / 'sample_project'
        graph = build_graph(root)
        self.assertEqual(len(graph.nodes), 8)
        self.assertFalse(graph.diagnostics)
        products = next(edge for edge in graph.edges if edge.source == 'orders.models.Order' and edge.field == 'products')
        self.assertEqual(products.target, 'catalog.models.products.Product')
        self.assertEqual(products.through, 'orders.models.OrderLine')
        self.assertTrue(next(node for node in graph.nodes if node.name == 'FeaturedProduct').proxy)

    def test_abstract_field_can_be_removed_in_subclass(self):
        self.source('app/models.py', '''from django.db import models
class Base(models.Model):
    optional = models.CharField(max_length=20)
    retained = models.IntegerField(default=0)
    class Meta:
        abstract = True
class Child(Base):
    optional = None
''')
        graph = self.graph()
        child = next(node for node in graph.nodes if node.name == 'Child')
        self.assertNotIn('optional', [field.name for field in child.fields])
        self.assertIn('retained', [field.name for field in child.fields])

    def test_primary_keys_are_unique_without_explicit_unique(self):
        self.source('app/models.py', 'from django.db import models\nclass Explicit(models.Model):\n    code = models.CharField(primary_key=True, max_length=20)\nclass Implicit(models.Model): pass\n')
        graph = self.graph()
        for node in graph.nodes:
            key = next(field for field in node.fields if field.primary_key)
            self.assertTrue(key.unique)

    def test_explicit_non_primary_id_reports_error_without_duplicate(self):
        self.source('app/models.py', 'from django.db import models\nclass Invalid(models.Model):\n    id = models.IntegerField()\n')
        graph = self.graph()
        self.assertEqual([field.name for field in graph.nodes[0].fields], ['id'])
        self.assertTrue(any(d.code == 'invalid_primary_key' for d in graph.diagnostics))

    def test_missing_through_model_is_diagnosed(self):
        self.source('app/models.py', 'from django.db import models\nclass Item(models.Model):\n    peers = models.ManyToManyField("self", through="Missing")\n')
        graph = self.graph()
        self.assertEqual(graph.edges[0].through, 'Missing')
        self.assertTrue(any(d.code == 'unresolved_through' for d in graph.diagnostics))

    def test_abstract_self_rebinds_and_proxy_self_uses_concrete_parent(self):
        self.source('app/models.py', '''from django.db import models
class Abstract(models.Model):
    parent = models.ForeignKey("self", on_delete=models.CASCADE)
    class Meta:
        abstract = True
class Concrete(Abstract): pass
class Proxy(Concrete):
    class Meta:
        proxy = True
class ProxyChain(Proxy):
    class Meta:
        proxy = True
''')
        graph = self.graph()
        edges = {edge.source: edge for edge in graph.edges if edge.field == 'parent'}
        for name in ('Concrete', 'Proxy', 'ProxyChain'):
            self.assertEqual(edges[f'app.models.{name}'].target, 'app.models.Concrete')

    def test_direct_model_base_before_cycle_does_not_recurse(self):
        self.source('app/models.py', 'from django.db import models\nclass A(models.Model, B): pass\nclass B(A): pass\n')
        graph = self.graph()
        self.assertEqual(len(graph.nodes), 2)
        self.assertTrue(any(d.code == 'inheritance_cycle' for d in graph.diagnostics))

    def auth_project(self, settings_source):
        self.source('accounts/models.py', """from django.contrib.auth.models import AbstractUser
from django.db import models
class CustomUser(AbstractUser):
    phone = models.CharField(max_length=20)
""")
        self.source('jobs/models.py', """from django.conf import settings
from django.db import models
class Job(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
""")
        self.source('root/settings.py', settings_source)
        return self.graph()

    def test_auth_user_model_setting_resolves_custom_user(self):
        graph = self.auth_project('AUTH_USER_MODEL = "accounts.CustomUser"\n')
        self.assertIn('accounts.models.CustomUser', {node.id for node in graph.nodes})
        edge = next(edge for edge in graph.edges if edge.field == 'owner')
        self.assertEqual((edge.source, edge.target, edge.on_delete), ('jobs.models.Job', 'accounts.models.CustomUser', 'CASCADE'))
        self.assertFalse(any(d.code == 'unresolved_relation' for d in graph.diagnostics))
        self.assertTrue(any(d.code == 'unresolved_base' for d in graph.diagnostics))

    def assert_owner_unresolved(self, graph):
        self.assertFalse(any(edge.field == 'owner' for edge in graph.edges))
        self.assertTrue(any(d.code == 'unresolved_relation' for d in graph.diagnostics))

    def test_auth_user_model_is_not_guessed_when_setting_is_missing(self):
        self.assert_owner_unresolved(self.auth_project('DEBUG = True\n'))

    def test_auth_user_model_is_not_guessed_when_settings_conflict(self):
        self.auth_project('AUTH_USER_MODEL = "accounts.CustomUser"\n')
        self.source('root/settings_dev.py', 'AUTH_USER_MODEL = "accounts.Other"\n')
        self.assert_owner_unresolved(self.graph())

    def test_custom_user_with_auth_mixins_is_a_model(self):
        self.source('accounts/models.py', """from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
class Member(AbstractBaseUser, PermissionsMixin):
    pass
""")
        self.assertEqual([node.id for node in self.graph().nodes], ['accounts.models.Member'])


if __name__ == '__main__':
    unittest.main()
