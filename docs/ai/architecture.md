# Architecture

Source-reviewed 2026-10-12; package identity updated 2026-10-16. Paths below are relative to the repository root.

## Backend ownership

| Module under `backend/app/` | Responsibility |
| --- | --- |
| `scanner.py` | Sorted Python source discovery; excludes migrations, environments, hidden/build/dependency/cache trees and symlink files |
| `parser.py` | AST registry, imports/re-exports, app labels, model inheritance detection; no project execution |
| `graph.py` | `build_graph(Path)` resolves fields, inheritance and relations into partial graphs with diagnostics |
| `schemas.py` | Pydantic graph contract; public library exported by `__init__.py` |
| `main.py` | FastAPI routes, root validation, origin checks, static UI and lifespan |
| `watcher.py`, `websocket.py` | Shared per-root observers, full snapshots, disconnect/shutdown cleanup |
| `editor.py` | Source-preserving scalar-field preview/apply with SHA-256 conflict detection |
| `migrations.py` | Explicit selected-interpreter Django subprocess checks |
| `cli.py`, `management/commands/showmodels.py` | JSON export, local server/browser launch, Django command integration |

`backend/app` installs as `django_vista`, not `backend.app`.

## API and live flow

- `GET /graph?project=...` returns `GraphSchema`; invalid roots return 400.
- `/ws?project=...` sends `{type: snapshot, revision, graph}` or
  `{type: error, message}`. Initial subscription scans immediately.
- A root shares one polling observer (currently **1 second**) and scan lock.
  Changes debounce for 0.2 seconds, then rebuild the full graph off the event
  loop. Subscriber queues hold only the newest message (capacity 1).
- Last subscriber disconnect stops its observer/task; application shutdown
  closes all observers. Revisions belong to a watcher session, not durable history.
- `POST /edits/preview`, `/edits/apply`: validated `FieldEdit`, unified diff,
  then revision-checked file write; stale revisions return 409.
- `POST /migrations/check`: explicit runtime check; see [database](database.md).
- POST/WebSocket origins allow the server origin and standard Vite localhost
  origins; HTTP CORS permits the two Vite origins. This is a local tool, with no
  user authentication or remote-hosting architecture.

## Frontend

`app/App.tsx` owns selected path, search/app filters, retry and status. URL
`project` initializes selection. `hooks/useGraph.ts` fetches HTTP first, then
opens a reconnecting socket; abort/cleanup guards discard closed-project events.
`services/session.ts` resets the revision guard on each connection.

`components/diagram/Diagram.tsx` maps graph IDs into React Flow nodes/edges,
lazy-loads layered ELK layout, preserves dragged positions during snapshots,
guards stale async layouts, and falls back to a grid. It includes filtering,
minimap/zoom, manual arrangement and double-click field editing.
`FieldEditor.tsx` previews/applies edits; `MigrationPanel.tsx` performs manual
checks and marks previous results stale after graph revisions.

`services/api.ts`: `VITE_API_URL` override; development defaults to
`http://127.0.0.1:8000`, production uses the page origin. Graph types live in
`types/graph.ts`. UI state is in memory, with no persistent workspace store.

## Build and verification

`pyproject.toml` defines package mapping, CLI and optional Django dependency.
`scripts/build_release.py` builds Vite, replaces `backend/app/static`, clears
stale `build/`, then produces wheel/sdist (or only bundles with `--bundle-only`).
FastAPI serves bundled index/assets/favicon; without a bundle it shows setup help.

`.github/workflows/checks.yml` targets Python 3.12/Node 24: backend tests,
frontend tests/build/lint, release build, wheel reinstall, CLI/static/install
checks. Backend tests cover graph/parser, API/live lifecycle, editing, migrations,
CLI and `showmodels`; frontend tests target session/revision regressions.
