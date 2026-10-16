# Local validation

## 2026-10-16 — DjangoVista rename

- 44 backend tests passed on Python 3.14.6.
- 3 frontend tests, TypeScript/Vite build, and Oxlint passed on Node 26.4.0.
- Built `django_vista-0.1.0` wheel and source archive with cached setuptools 83.0.0.
- Installed the wheel into a temporary target with `--no-deps --no-index`, using
  existing local runtime dependencies. Renamed CLI version and sample graph export
  passed. Bundled index, assets, favicon, and lazy ELK checks passed through ASGI.
- The standard isolated build was not exercised: the local `build` module is
  absent and this sandbox cannot download build dependencies.
- Git metadata writes are blocked by filesystem permissions. No commit or push
  was performed; browser acceptance and remote CI remain unverified.

## Historical automated checks

- 30 backend unittest cases passed using Python 3.14.6.
- 3 frontend Node regression tests passed using Node 26.4.0.
- Frontend TypeScript/Vite production build and Oxlint passed.
- Wheel and source archive built using locally cached setuptools.
- Wheel installed into a separate temporary virtual environment without fetching
  dependencies; runtime checks reused existing installed dependencies.
- Installed CLI generated the sample graph from outside the repository.
- Installed package served its index, stylesheet, JavaScript and favicon through
  in-process ASGI checks. The wheel includes the lazy ELK chunk.

Backend coverage includes import aliases, same-name classes, syntax failures,
cycles, all relation kinds, split modules, inheritance/proxy semantics, explicit
through models, composite primary keys, explicit parent links, JSON-safe binary
defaults, invalid IDs and scanner exclusions. Live tests use actual filtered
polling observers and exercise HTTP validation, WebSocket origin checks, initial
snapshots, source create/edit/rename/delete, syntax recovery, reconnect, shared
observers, ignored edits/symlinks, root deletion/reopen and shutdown cleanup.

Frontend regression coverage targets restarted revision counters, closed-project
queued events and invalid revision values. UI behavior was reviewed in source;
it was not exercised in a real browser in this session.

## Historical measurements

Single local runs; these are synthetic observations, not cross-platform guarantees.

| Scenario | Measurement |
| --- | --- |
| Sample project | 8 models, 9 edges, no diagnostics |
| Static scan, 500 models across 50 files | 0.0017 seconds |
| Graph construction, 500 models / 450 relations | 0.0314 seconds |
| Initial watcher subscription + graph, sample | 0.0028 seconds |
| Save to snapshot, sample | 0.7163 seconds |
| Initial watcher subscription + graph, 500 models | 0.0589 seconds |
| Save to snapshot, 500 models | 0.7450 seconds |
| ELK layout, 500 models / 499 tree edges | 216 milliseconds in Node |
| Initial frontend JavaScript | 141 KB gzip |
| Lazy ELK JavaScript chunk | 442 KB gzip |

These historical measurements used 0.5-second polling and 0.2-second debounce.
The current implementation uses 1-second polling and 0.2-second debounce. Browser rendering costs,
complex graph topologies and significantly larger projects remain to be measured.
Vite still reports the large lazy ELK chunk; the warning is not suppressed.

## Environment limits and release checks remaining

The sandbox refused local socket binding and outbound package downloads. HTTP
and WebSocket were tested at the actual ASGI application boundary rather than over
TCP. Existing local dependencies and cached build tools were used; a clean online
dependency installation was not verified here. Native macOS FSEvents also failed
in this sandbox, so the runtime uses portable polling and excludes ignored trees.

Before publishing: run the included CI workflow, perform browser acceptance of
selection/search/layout/drag/reconnect, test wheel installation on supported
Python versions and operating systems, confirm package-name availability and
review project ownership metadata. CI is configured but has not been run remotely.
