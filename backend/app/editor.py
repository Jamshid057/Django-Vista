"""Small, source-preserving field edits; never execute project expressions."""
import ast
import difflib
import hashlib
import keyword
import threading
from pathlib import Path

from pydantic import BaseModel, Field
from .parser import build_registry, InheritanceResolver, expression

FIELD_TYPES = {'CharField', 'TextField', 'IntegerField', 'BigIntegerField', 'SmallIntegerField',
               'PositiveIntegerField', 'BooleanField', 'DecimalField', 'FloatField', 'DateField',
               'DateTimeField', 'TimeField', 'EmailField', 'URLField', 'UUIDField', 'JSONField',
               'SlugField', 'BinaryField'}
OPTIONS = {'null', 'blank', 'unique', 'max_length', 'max_digits', 'decimal_places'}
_lock = threading.Lock()


class FieldEdit(BaseModel):
    project: str
    model: str
    name: str
    type: str
    existing: str | None = None
    options: dict[str, bool | int] = Field(default_factory=dict)
    revision: str | None = None


class EditConflict(ValueError):
    pass


def prepare(root: Path, edit: FieldEdit):
    root = root.resolve()
    if not edit.name.isidentifier() or keyword.iskeyword(edit.name):
        raise ValueError('Enter a valid Python field name.')
    if edit.existing and edit.name != edit.existing:
        raise ValueError('Renaming fields is not supported yet.')
    if edit.type not in FIELD_TYPES or set(edit.options) - OPTIONS:
        raise ValueError('Unsupported field type or option.')
    for key, val in edit.options.items():
        if key in {'null', 'blank', 'unique'}:
            if type(val) is not bool:
                raise ValueError(f'{key} must be a boolean.')
        elif type(val) is not int or val < (0 if key == 'decimal_places' else 1):
            raise ValueError(f'{key} must be a valid integer.')
    registry = build_registry(root)
    info = registry.classes.get(edit.model)
    if not info or not InheritanceResolver(registry).is_model(edit.model):
        raise ValueError('Model was not found. Reopen the editor.')
    path = info.file
    if path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError('Model file must be inside the project.')
    raw = path.read_bytes()
    source = raw.decode('utf-8-sig')
    revision = hashlib.sha256(raw).hexdigest()
    if edit.revision and edit.revision != revision:
        raise EditConflict('The file changed. Preview the change again before applying.')
    tree = ast.parse(source)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == info.name)
    lines = source.splitlines(keepends=True)
    def offset(node, end=False):
        line = node.end_lineno if end else node.lineno
        column = node.end_col_offset if end else node.col_offset
        return sum(len(s) for s in lines[:line - 1]) + len(lines[line - 1].encode('utf-8')[:column].decode('utf-8'))
    assignments = {n.targets[0].id: n for n in cls.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    if edit.existing:
        stmt = assignments.get(edit.existing)
        if not stmt or not isinstance(stmt.value, ast.Call):
            raise ValueError('Only explicitly declared fields can be edited.')
        call = stmt.value
        resolved = registry.canonical(info.resolve(expression(call.func)))
        if not resolved.startswith('django.db.models.') or resolved.rsplit('.', 1)[-1] not in FIELD_TYPES:
            raise ValueError('Only standard scalar Django fields can be edited.')
        old_type = resolved.rsplit('.', 1)[-1]
        if old_type != edit.type:
            raise ValueError('Changing an existing field type is not supported yet.')
        if any(k.arg is None for k in call.keywords):
            raise ValueError('Fields using **kwargs cannot be edited.')
        patches = []
        present = {k.arg for k in call.keywords}
        for k in call.keywords:
            if k.arg in edit.options:
                patches.append((offset(k.value), offset(k.value, True), repr(edit.options[k.arg])))
        missing = [f'{key}={val!r}' for key, val in edit.options.items() if key not in present]
        if missing:
            close = offset(call, True) - 1
            # Insert before closing paren; a trailing comma already separates arguments.
            prefix = source[offset(call):close].rstrip()
            separator = '' if prefix.endswith(('(', ',')) else ', '
            patches.append((close, close, separator + ', '.join(missing)))
        updated = source
        for start, end, replacement in sorted(patches, reverse=True):
            updated = updated[:start] + replacement + updated[end:]
    else:
        if edit.name == 'pk' or edit.name in assignments:
            raise ValueError('This field name already exists or is reserved.')
        from .graph import build_graph
        model = next(n for n in build_graph(root).nodes if n.id == edit.model)
        if any(f.name == edit.name for f in model.fields) or any(getattr(n, 'name', None) == edit.name for n in cls.body):
            raise ValueError('This field name already exists.')
        aliases = [local for local, target in info.imports.items() if target == 'django.db.models']
        if not aliases:
            raise ValueError('Adding fields requires an import such as from django.db import models.')
        if edit.type == 'CharField' and not edit.options.get('max_length'):
            raise ValueError('CharField requires max_length.')
        if edit.type == 'DecimalField' and not {'max_digits', 'decimal_places'} <= edit.options.keys():
            raise ValueError('DecimalField requires max_digits and decimal_places.')
        first = cls.body[0]
        if first.lineno == cls.lineno:
            raise ValueError('Expand the one-line model class before adding fields.')
        indent = lines[first.lineno - 1][:first.col_offset]
        newline = '\r\n' if '\r\n' in source else '\n'
        position = sum(len(s) for s in lines[:cls.end_lineno])
        declaration = f'{indent}{edit.name} = {aliases[0]}.{edit.type}(' + ', '.join(f'{k}={v!r}' for k, v in edit.options.items()) + ')' + newline
        updated = source[:position] + ('' if source[:position].endswith('\n') else newline) + declaration + source[position:]
    if edit.type == 'DecimalField' and edit.options.get('decimal_places', 0) > edit.options.get('max_digits', 10**9):
        raise ValueError('decimal_places cannot exceed max_digits.')
    ast.parse(updated)
    output = (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + updated.encode('utf-8')
    diff = ''.join(difflib.unified_diff(source.splitlines(True), updated.splitlines(True), fromfile=str(path.relative_to(root)), tofile=str(path.relative_to(root))))
    return path, output, {'file': str(path), 'revision': revision, 'diff': diff}


def preview(root, edit):
    return prepare(root, edit)[2]


def apply(root, edit):
    if not edit.revision:
        raise ValueError('Preview the change before applying.')
    with _lock:
        path, output, result = prepare(root, edit)
        # Check again immediately before writing, including changes made outside this server.
        if hashlib.sha256(path.read_bytes()).hexdigest() != edit.revision:
            raise EditConflict('The file changed. Preview again.')
        path.write_bytes(output)
    return result
