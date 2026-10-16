# Models, persistence and migration checks

DjangoVista has **no application database, ORM tables, or migrations of its own**.
It models another project's source; that project's database engine/schema is
not configured here. `examples/sample_project` is a source-only shop fixture.

## Static model representation

`backend/app/schemas.py` and `frontend/src/types/graph.ts` describe nodes, fields,
edges and diagnostics. Model IDs are root-relative `module.Class`; field IDs
append the field name. Nodes include app/module/source path and abstract/proxy
flags. Fields carry type, primary/unique/null flags, inherited origin and options.
Edges represent ForeignKey, OneToOneField, ManyToManyField or Inheritance.

Supported semantics include aliases/re-exports, split model packages, app labels,
abstract field copying/removal, proxy fields, concrete parent links, explicit
through models and composite primary keys. Missing primary keys receive an
implicit AutoField placeholder; project `DEFAULT_AUTO_FIELD` is not evaluated.
Unresolved/dynamic/custom constructs produce diagnostics rather than invented
database facts. See [exact contract](../GRAPH_CONTRACT.md) before changing semantics.

## Persistence boundaries

- Graphs, watcher revisions, subscriptions and UI positions are ephemeral.
- `django-vista graph ... --output ...` explicitly writes a JSON graph export.
- Field editor writes the selected project's model source, not database schema.
  It supports adding standard scalar fields and updating selected options of
  declared scalar fields; no rename/delete/type/relationship/model creation.
  Preview returns a diff and source hash; apply requires the hash, revalidates
  syntax/path containment and checks conflicts under a process-local lock.
- Source changes trigger graph refresh; migrations remain the user's separate
  Django workflow.

## Explicit runtime checks

`backend/app/migrations.py` requires a non-symlink `manage.py` in the selected
root. It accepts an absolute interpreter path or detects `.venv/bin/python`,
`venv/bin/python`, `.venv/Scripts/python.exe`, then falls back to server Python.
Subprocesses run in the project root, inherit the environment, capture output,
disable stdin and have a 20-second timeout **per command**:

1. `makemigrations --dry-run --noinput --verbosity 3`
2. `makemigrations --dry-run --noinput --check`
3. `showmigrations --plan`

These commands execute project Django code; migration history reads the default
database. DjangoVista neither generates migration files nor applies migrations.
Responses expose outputs/exit codes, model-change status, pending entries and
suggested commands. Errors must stay distinguishable from an up-to-date result.
The UI checks manually and marks results stale on source snapshot revisions.
