"""Static source registry. Project code is never imported or executed."""
from __future__ import annotations
import ast
import json
from dataclasses import dataclass, field
from pathlib import Path
from .schemas import DiagnosticSchema
from .scanner import scan_sources


MODEL_BASES = {'django.db.models.Model', 'django.db.models.base.Model'}
# Abstract models shipped with Django; classes extending them are models even
# though their own fields are not inspected.
AUTH_MODEL_BASES = {
    'django.contrib.auth.models.AbstractUser',
    'django.contrib.auth.models.AbstractBaseUser',
    'django.contrib.auth.models.PermissionsMixin',
    'django.contrib.auth.base_user.AbstractBaseUser',
}


def expression(node: ast.AST) -> str:
    return ast.unparse(node)


def value(node: ast.AST):
    try:
        literal = ast.literal_eval(node)
        # Binary defaults and other non-JSON literals remain source expressions.
        json.dumps(literal, allow_nan=False)
        return literal
    except (ValueError, TypeError):
        return expression(node)


@dataclass
class ClassInfo:
    name: str
    module: str
    file: Path
    node: ast.ClassDef
    imports: dict[str, str]
    app: str
    abstract: bool = False
    proxy: bool = False

    @property
    def id(self):
        return f'{self.module}.{self.name}'

    def resolve(self, name: str) -> str:
        first, _, rest = name.partition('.')
        if first in self.imports:
            return self.imports[first] + ('.' + rest if rest else '')
        return f'{self.module}.{name}'


@dataclass
class Registry:
    classes: dict[str, ClassInfo] = field(default_factory=dict)
    aliases: dict[str, str] = field(default_factory=dict)
    diagnostics: list[DiagnosticSchema] = field(default_factory=list)
    auth_user_models: set[str] = field(default_factory=set)

    @property
    def auth_user_model(self) -> str | None:
        """The project's AUTH_USER_MODEL label, or None when absent or conflicting."""
        return next(iter(self.auth_user_models)) if len(self.auth_user_models) == 1 else None

    def canonical(self, name):
        seen = set()
        while name in self.aliases and name not in seen:
            seen.add(name)
            name = self.aliases[name]
        return name


def build_registry(root: Path) -> Registry:
    registry = Registry()
    app_labels = {}
    sources = []
    for path in scan_sources(root):
        parts = list(path.relative_to(root).with_suffix('').parts)
        if parts[-1] == '__init__':
            parts.pop()
        module = '.'.join(parts) or root.name
        try:
            tree = ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
        except (SyntaxError, UnicodeError, OSError) as error:
            registry.diagnostics.append(DiagnosticSchema(severity='error', code='source_error', message=str(error), file=str(path), line=getattr(error, 'lineno', None)))
            continue
        imports = {}
        package = module if path.name == '__init__.py' else module.rpartition('.')[0]
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports[alias.asname or alias.name.split('.')[0]] = alias.name if alias.asname else alias.name.split('.')[0]
            elif isinstance(node, ast.ImportFrom):
                prefix = node.module or ''
                if node.level:
                    pieces = package.split('.') if package else []
                    prefix = '.'.join(pieces[:len(pieces) - node.level + 1] + ([prefix] if prefix else []))
                for alias in node.names:
                    if alias.name != '*':
                        imports[alias.asname or alias.name] = '.'.join(filter(None, [prefix, alias.name]))
                    else:
                        registry.diagnostics.append(DiagnosticSchema(severity='warning', code='wildcard_import', message='Wildcard imports cannot be resolved statically.', file=str(path), line=node.lineno))
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'AUTH_USER_MODEL' for t in node.targets):
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    registry.auth_user_models.add(node.value.value)
        for local, target in imports.items():
            registry.aliases[f'{module}.{local}'] = target
        if path.name == 'apps.py':
            for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
                attrs = {n.targets[0].id: value(n.value) for n in cls.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
                if isinstance(attrs.get('name'), str):
                    app_labels[attrs['name']] = attrs.get('label', attrs['name'].split('.')[-1])
        sources.append((path, module, tree, imports))
    for path, module, tree, imports in sources:
        app_module = module.split('.models')[0] if '.models' in module else module.rpartition('.')[0]
        app = app_labels.get(app_module, app_module.split('.')[-1] or root.name)
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            info = ClassInfo(node.name, module, path, node, imports, app)
            for meta in (n for n in node.body if isinstance(n, ast.ClassDef) and n.name == 'Meta'):
                for attr in meta.body:
                    if isinstance(attr, ast.Assign) and isinstance(attr.targets[0], ast.Name):
                        key, val = attr.targets[0].id, value(attr.value)
                        if key in {'abstract', 'proxy'}:
                            setattr(info, key, val is True)
                        elif key == 'app_label' and isinstance(val, str):
                            info.app = val
            registry.classes[info.id] = info
    return registry


class InheritanceResolver:
    def __init__(self, registry: Registry):
        self.registry = registry
        self.cache = {}
        self.active = set()

    def is_model(self, name: str) -> bool:
        name = self.registry.canonical(name)
        if name in MODEL_BASES or name in AUTH_MODEL_BASES:
            return True
        if name in self.cache:
            return self.cache[name]
        if name in self.active:
            self.registry.diagnostics.append(DiagnosticSchema(severity='error', code='inheritance_cycle', message=f'Inheritance cycle at {name}'))
            return False
        info = self.registry.classes.get(name)
        if not info:
            return False
        self.active.add(name)
        result = any(self.is_model(info.resolve(expression(base))) for base in info.node.bases)
        self.active.remove(name)
        self.cache[name] = result
        return result
