# DjangoVista overview

Local Django model explorer, version 0.1.0 alpha. Reads Python source with AST
and displays relationships in a live interactive diagram. Static analysis does
not execute the selected project or connect to its database.

- Python >=3.12: FastAPI/Uvicorn, Pydantic, watchdog polling and WebSockets.
- React 19, TypeScript 6, Vite 8, React Flow and lazy ELK; Node >=24 for builds.
- Python library and graph-export/server CLI; bundled UI in wheels. Optional
  Django integration exposes `manage.py showmodels`.
- Diagram navigation, filtering and live updates; explicit scalar-field source
  editing and separate runtime migration checks.

Sources: `README.md`, `pyproject.toml`, `frontend/package.json`.
See [architecture](architecture.md) for implementation ownership,
[database](database.md) for model/persistence boundaries, and
[progress](progress.md) for limitations and remaining work.
