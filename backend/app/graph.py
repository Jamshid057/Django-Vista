"""Build a deterministic graph from Python syntax, without loading Django."""
from pathlib import Path
import ast
from .parser import build_registry, InheritanceResolver, expression, value, MODEL_BASES
from .schemas import GraphSchema, NodeSchema, FieldSchema, EdgeSchema, DiagnosticSchema

RELATIONS = {'ForeignKey', 'OneToOneField', 'ManyToManyField'}


def build_graph(root: Path) -> GraphSchema:
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise ValueError('Project must be an existing directory.')
    registry = build_registry(root)
    resolver = InheritanceResolver(registry)
    models = {key: info for key, info in registry.classes.items() if resolver.is_model(key)}
    nodes = {}
    declarations = {}
    removed_fields = {}
    for key, info in models.items():
        for base in info.node.bases:
            resolved_base = registry.canonical(info.resolve(expression(base)))
            if resolved_base not in registry.classes and resolved_base not in MODEL_BASES | {f'{info.module}.object'}:
                registry.diagnostics.append(DiagnosticSchema(severity='warning', code='unresolved_base',
                    message=f'Cannot inspect external base {resolved_base} of {key}.', file=str(info.file), line=base.lineno))
        fields = []
        declarations[key] = {}
        removed_fields[key] = set()
        for statement in info.node.body:
            name = None
            call = None
            if isinstance(statement, ast.Assign) and isinstance(statement.targets[0], ast.Name):
                name, call = statement.targets[0].id, statement.value
            elif isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
                name, call = statement.target.id, statement.value
            if name is not None and isinstance(call, ast.Constant) and call.value is None:
                removed_fields[key].add(name)
            if name is None or not isinstance(call, ast.Call):
                continue
            function = registry.canonical(info.resolve(expression(call.func)))
            field_type = function.split('.')[-1]
            if not function.startswith('django.db.models.') or not (field_type.endswith('Field') or field_type in RELATIONS or field_type == 'CompositePrimaryKey'):
                if field_type.endswith('Field') or field_type in {'GenericForeignKey', 'GenericRelation'}:
                    registry.diagnostics.append(DiagnosticSchema(severity='warning', code='unsupported_field',
                        message=f'Cannot inspect custom field {function} at {key}.{name}.', file=str(info.file), line=call.lineno))
                continue
            options = {kw.arg: value(kw.value) for kw in call.keywords if kw.arg is not None}
            if field_type == 'CompositePrimaryKey':
                options['component_fields'] = [value(arg) for arg in call.args]
                options['primary_key'] = True
            fields.append(FieldSchema(id=f'{key}.{name}', name=name, type=field_type,
                                      primary_key=options.get('primary_key') is True,
                                      nullable=options.get('null') is True,
                                      unique=options.get('unique') is True or options.get('primary_key') is True or field_type == 'OneToOneField', options=options))
            declarations[key][name] = call
        nodes[key] = NodeSchema(id=key, name=info.name, module=info.module, app=info.app,
                                file=str(info.file), abstract=info.abstract, proxy=info.proxy, fields=fields)
    edges = []
    complete = set()
    explicit_parent_links = set()

    def parents(key):
        info = models[key]
        return [registry.canonical(info.resolve(expression(base))) for base in info.node.bases
                if registry.canonical(info.resolve(expression(base))) in models]

    def inherit(key, active):
        if key in active:
            registry.diagnostics.append(DiagnosticSchema(severity='error', code='inheritance_cycle',
                message=f'Inheritance cycle at {key}', file=str(models[key].file), line=models[key].node.lineno))
            return
        if key in complete:
            return
        active = active | {key}
        node = nodes[key]
        for parent in parents(key):
            inherit(parent, active)
            parent_node = nodes[parent]
            if parent_node.abstract or node.proxy:
                names = {f.name for f in node.fields}
                for source_field in parent_node.fields:
                    if source_field.name not in names and source_field.name not in removed_fields[key]:
                        node.fields.append(source_field.model_copy(update={'id': f'{key}.{source_field.name}', 'inherited_from': source_field.inherited_from or parent}))
                        names.add(source_field.name)
            elif not node.abstract:
                explicit = None
                for candidate in node.fields:
                    if candidate.type != 'OneToOneField' or candidate.options.get('parent_link') is not True:
                        continue
                    call = declarations[key].get(candidate.name)
                    if call is None:
                        continue
                    target_expr = call.args[0] if call.args else next((kw.value for kw in call.keywords if kw.arg == 'to'), None)
                    raw = value(target_expr) if target_expr else None
                    if isinstance(raw, str) and (registry.canonical(models[key].resolve(raw)) == parent or raw == f'{parent_node.app}.{parent_node.name}' or (raw == parent_node.name and parent_node.app == node.app)):
                        explicit = candidate
                        break
                if explicit is not None:
                    explicit_parent_links.add((key, explicit.name, parent))
                    if not any(f.primary_key for f in node.fields):
                        explicit.primary_key = True
                    explicit.unique = True
                    continue
                field_name = parent_node.name.lower() + '_ptr'
                edges.append(EdgeSchema(id=f'{key}.{field_name}:Inheritance:{parent}', source=key,
                                        target=parent, field=field_name, relation='Inheritance'))
                if not any(f.name == field_name for f in node.fields):
                    node.fields.append(FieldSchema(id=f'{key}.{field_name}', name=field_name,
                                                  type='OneToOneField', primary_key=not any(f.primary_key for f in node.fields), unique=True,
                                                  options={'auto_created': True, 'parent_link': True}))
        if not node.abstract and not node.proxy and not any(f.primary_key for f in node.fields) and any(f.name == 'id' for f in node.fields):
            registry.diagnostics.append(DiagnosticSchema(severity='error', code='invalid_primary_key',
                message=f'{key} declares id without primary_key=True; an implicit id cannot be added.', file=str(models[key].file), line=models[key].node.lineno))
        elif not node.abstract and not node.proxy and not any(f.primary_key for f in node.fields):
            node.fields.insert(0, FieldSchema(id=f'{key}.id', name='id', type='AutoField', primary_key=True, unique=True,
                                             options={'auto_created': True, 'default_auto_field': 'project setting not resolved'}))
        complete.add(key)

    for key in nodes:
        inherit(key, set())

    def target_for(raw, info, current):
        if raw == 'self':
            if not nodes[current].proxy:
                return current
            if not info.abstract:
                return info.id
            pending, visited = parents(current), set()
            while pending:
                parent = pending.pop(0)
                if parent in visited:
                    continue
                visited.add(parent)
                if not nodes[parent].proxy and not nodes[parent].abstract:
                    return parent
                pending.extend(parents(parent))
            return current
        canonical = registry.canonical(info.resolve(raw))
        if canonical in nodes:
            return canonical
        if '.' in raw:
            label, name = raw.rsplit('.', 1)
            candidates = [key for key, node in nodes.items() if node.app == label and node.name == name]
        else:
            candidates = [key for key, node in nodes.items() if node.app == nodes[current].app and node.name == raw]
        return candidates[0] if len(candidates) == 1 else None

    for key, node in nodes.items():
        for field in node.fields:
            if field.type not in RELATIONS:
                continue
            origin = field.inherited_from or key
            call = declarations.get(origin, {}).get(field.name)
            if call is None:
                continue
            info = models[origin]
            keywords = {kw.arg: kw.value for kw in call.keywords if kw.arg}
            target_expr = call.args[0] if call.args else keywords.get('to')
            raw = value(target_expr) if target_expr else None
            if (target_expr is not None and not isinstance(target_expr, ast.Constant)
                    and registry.canonical(info.resolve(expression(target_expr))) == 'django.conf.settings.AUTH_USER_MODEL'
                    and registry.auth_user_model):
                raw = registry.auth_user_model
            target = target_for(raw, info, key) if isinstance(raw, str) else None
            if target is None:
                registry.diagnostics.append(DiagnosticSchema(severity='warning', code='unresolved_relation',
                    message=f'Cannot resolve {key}.{field.name} target {raw!r}.', file=str(info.file), line=call.lineno))
                continue
            options = field.options
            deletion = keywords.get('on_delete')
            if deletion is None and len(call.args) > 1 and field.type != 'ManyToManyField':
                deletion = call.args[1]
            through = options.get('through')
            if isinstance(through, str):
                resolved_through = target_for(through, info, key)
                if resolved_through is None:
                    registry.diagnostics.append(DiagnosticSchema(severity='warning', code='unresolved_through',
                        message=f'Cannot resolve {key}.{field.name} through model {through!r}.', file=str(info.file), line=call.lineno))
                through = resolved_through or through
            relation = 'Inheritance' if (key, field.name, target) in explicit_parent_links else field.type
            edges.append(EdgeSchema(id=f'{key}.{field.name}:{relation}:{target}', source=key, target=target,
                field=field.name, relation=relation, related_name=options.get('related_name') if isinstance(options.get('related_name'), str) else None,
                on_delete=expression(deletion).split('.')[-1] if deletion else None,
                through=through if isinstance(through, str) else None))
    return GraphSchema(nodes=sorted(nodes.values(), key=lambda node: node.id),
                       edges=sorted(edges, key=lambda edge: edge.id), diagnostics=registry.diagnostics)
