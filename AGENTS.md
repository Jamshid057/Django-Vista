# DjangoVista project guide

## Start here

DjangoVista is a local Django model explorer (0.1.0 alpha): static Python source
analysis, an interactive live diagram, limited source editing, and explicit
runtime migration checks. It is not itself a Django application or database service.

Read this file, then **only the documentation relevant to the task**:

| Task | Read |
| --- | --- |
| Project purpose and stack | [overview](docs/ai/overview.md) |
| Backend, frontend, API, live updates, packaging | [architecture](docs/ai/architecture.md) |
| Model semantics, persistence, migrations | [database](docs/ai/database.md); [graph contract](docs/GRAPH_CONTRACT.md) for exact semantics |
| Architectural tradeoffs or changing boundaries | [decisions](docs/ai/decisions.md) |
| Current status, limitations, next work | [progress](docs/ai/progress.md) |
| Setup or release | `README.md`, `docs/DISTRIBUTION.md` |

Use those notes to locate relevant source and tests. Do not scan the entire
repository by default. Search narrowly with `rg`; expand only when the task or
conflicting evidence requires it. Source is authoritative when notes disagree.
Avoid generated assets, dependency trees, and build output during discovery.

## Architecture and stack

- Python >=3.12; FastAPI, Uvicorn, Pydantic 2, watchdog polling, WebSockets.
- `backend/app/` is installed as **`django_vista`** via setuptools package mapping.
  Scanner → AST registry/parser → graph schema; API and CLI share `build_graph`.
- React 19, TypeScript 6, Vite 8, React Flow, lazy-loaded ELK, Axios,
  reconnecting-websocket. Node >=24 for source builds.
- `frontend/src/`: app shell, graph hook/services, diagram/editor/migration panels.
- `backend/tests/`: unittest; `frontend/tests/`: Node test runner.
- `scripts/build_release.py` bundles the UI into the Python package. Wheels do
  not require Node. Django is optional, needed for `manage.py showmodels`.

## Conventions and rules

- Follow nearby style: Python snake_case, four-space indentation, relative
  package imports; React function components, PascalCase component files,
  camelCase hooks/services, and type-only imports where appropriate.
- Keep graph analysis static: never import/execute scanned project code or
  query its database. Migration checks are the explicit runtime exception;
  Django also loads apps when invoking `showmodels`.
- Keep `backend/app/schemas.py`, `frontend/src/types/graph.ts`, and the graph
  contract aligned. Discuss contract changes; preserve stable IDs and diagnostics
  instead of guessing unresolved targets.
- Preserve scanner exclusions, local-origin checks, watcher cleanup, revision
  reset on reconnect, and source-edit preview/revision checks.
- Preserve unrelated source formatting/comments when editing fields. Do not
  silently broaden supported edits or execute project expressions.
- Do not commit generated `backend/app/static/`, `frontend/dist/`, `build/`,
  `dist/`, environments, dependencies, or secrets. Publishing is separate work.
- Sample files in `examples/sample_project` are parser fixtures, not a runnable
  Django project. Local CLI binds `127.0.0.1:8000`.

## Validation and knowledge maintenance

Run checks appropriate to changed behavior (no application tests needed for
documentation-only edits):

```sh
PYTHONPATH=backend python -m unittest discover -s backend/tests -v
cd frontend
npm run test
npm run build
npm run lint
```

Parser changes need small source fixtures asserting resolved edges and
diagnostics. Packaging changes also need release/install checks in `scripts/`
and `.github/workflows/checks.yml`.

After significant architectural changes, update the relevant `docs/ai/` notes
in the same task; update the graph contract when its semantics change. Record
decision rationale in `decisions.md` and completed work/validation/remaining
limits in `progress.md`. Keep notes concise, replace stale statements, and
distinguish implementation from plans and historical test results. Update this
index if module ownership or documentation locations change.

For normal coding tasks, apply the global `project-memory` skill at
`~/.codex/skills/project-memory/SKILL.md` before implementation and after
significant code changes. Maintain affected notes and progress in the same task;
this is an agent workflow, not background automation.
