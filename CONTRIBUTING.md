# Contributing to DjangoVista

DjangoVista is a local Django model explorer built with Python, FastAPI, React,
and TypeScript. Bug reports, documentation improvements, and focused pull
requests are welcome. All user-facing text and project documentation use English.

## Development setup

Use Python 3.12+ and Node 24+. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e . build
python -m uvicorn django_vista.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

On Windows, activate the environment with `.venv\Scripts\activate`.
See [README.md](README.md) for usage, optional Django integration, and limitations.

## Checks

Run backend checks from the root with the virtual environment activated:

```bash
PYTHONPATH=backend python -m unittest discover -s backend/tests -v
```

Run frontend checks from `frontend/`:

```bash
npm run test
npm run build
npm run lint
```

For changes to packaging, names, entry points, or bundled assets, also run from
the root:

```bash
python scripts/build_release.py --skip-install
python -m pip install --force-reinstall --no-deps dist/django_vista-0.1.0-py3-none-any.whl
django-vista --version
django-vista graph examples/sample_project --output /tmp/django-vista-graph.json
python scripts/check_install.py
```

GitHub Actions performs these checks on Python 3.12 and Node 24. Local validation
on another supported version does not replace that CI run.

## Implementation boundaries

Keep project analysis static: never import or execute scanned project code.
Explicit migration checks and Django management-command startup have documented
runtime behavior. Add small source fixtures for parser changes, testing resolved
edges and diagnostics. Preserve source formatting and comments during field edits.

Discuss graph-contract changes before changing its shape. Keep the backend schema,
frontend types, and [graph contract](docs/GRAPH_CONTRACT.md) aligned. Keep generated
frontend assets out of commits; `scripts/build_release.py` bundles them into releases.

## Reports and pull requests

For a bug report, include Python/Node versions, operating system, the command,
expected and actual behavior, and a minimal anonymized model snippet. Do not post
proprietary source, environment files, or credentials.

Pull requests should explain the behavior change and relevant validation. Keep
changes focused and update affected documentation. Package and marketplace
publishing happen separately from feature development.

For initial repository connection and push instructions, see
[Git setup](docs/GIT_SETUP.md).
