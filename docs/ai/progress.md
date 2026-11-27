# Current state

## 2026-11-28 — 0.1.1 prepared (not yet published)

- Fixed unresolved `settings.AUTH_USER_MODEL` relations found on a real project:
  the parser now reads a literal top-level `AUTH_USER_MODEL = "app.Model"` from
  scanned sources (`Registry.auth_user_model`; missing or conflicting values stay
  unresolved, never defaulting to `auth.User`).
- Classes extending Django's `AbstractUser`/`AbstractBaseUser`/`PermissionsMixin`
  are now models (`AUTH_MODEL_BASES` in `parser.py`); previously custom user models
  were absent from the graph. Their inherited fields are still not shown and
  `unresolved_base` warns. Contract updated in `docs/GRAPH_CONTRACT.md`.
- Result on an external project: 15→16 nodes, 13→21 edges, 8→0
  `unresolved_relation`. Backend: 48 tests passed (3 new). Wheel/sdist built,
  `twine check` and `scripts/check_install.py` passed. Version bumped to 0.1.1.
- README rewritten for PyPI readers (absolute links; removed Git setup, release
  build, naming table, roadmap and validation sections).
- Added `.github/workflows/release.yml` (tag `v*` → tests, build, `check_install`, then
  PyPI trusted publishing from the `pypi` environment). The PyPI project lists
  `Jamshid057/Django-Vista`, workflow `release.yml`, environment `pypi` as a trusted
  publisher (configured 2026-11-28). The workflow itself has not run yet.
- Not done: live-update, field-edit and migration-check flows were not exercised in
  a browser; 0.1.1 is not uploaded to PyPI.

## 2026-11-28 — 0.1.0 published to PyPI

- Published `django-vista` 0.1.0 (wheel + sdist) to PyPI via `twine upload`:
  https://pypi.org/project/django-vista/0.1.0/. Tagged `v0.1.0` locally.
- Pre-release checks: 44 backend tests passed on Python 3.12 (with runtime
  dependencies installed); `scripts/build_release.py` on Node 24; `twine check`
  passed; local wheel and the PyPI-installed package both passed
  `scripts/check_install.py`; `django-vista --version` reports 0.1.0.
- Upload was manual with an API token, not a reviewed release workflow. Versions
  on PyPI are immutable: further changes need a new version number.
- Still outstanding: browser acceptance of the bundled UI, cross-OS/Python wheel
  checks, and a reviewed (e.g. trusted-publishing) release workflow.

## 2026-10-16 — DjangoVista rename and repository preparation

- Renamed UI/API branding, CLI, Python package mapping, Django AppConfig, CI,
  install checks, license attribution, and documentation to DjangoVista.
- Distribution/CLI: `django-vista`; import/installed app: `django_vista`.
- Renamed the root documentation to `README.md`, expanded English contribution
  and Git setup instructions, and added the supplied GitHub repository links.
- Backend: 44 tests passed on Python 3.14.6. Frontend: 3 tests, production build,
  and lint passed on Node 26.4.0. The existing lazy ELK chunk warning remains.
- Built wheel/sdist with cached setuptools 83.0.0 (the `build` module was absent
  and network access unavailable). Installed the wheel to a temporary target
  without dependencies, reusing local runtime dependencies. CLI version/export
  and bundled UI/assets passed; clean online installation remains unverified.
- Git initialization was blocked by filesystem permissions on `.git`; no local
  commit, remote configuration, or push was performed. Commands for the supplied
  remote are in `docs/GIT_SETUP.md`.
- Browser acceptance and remote CI remain outstanding. No PyPI release performed.

## 2026-10-12 — global memory verification

Verified global `~/.codex/skills/project-memory/SKILL.md` and
`~/.codex/AGENTS.md`; the skill is exposed in this session's available skills
and its global instructions are loaded. Reused existing project notes, added
the missing overview, and linked the maintenance workflow from project AGENTS.md.
Root resolved from the working directory's instructions/manifest because this
checkout has no Git metadata. Documentation only; no application tests rerun.

## 2026-10-12 — knowledge baseline

Created `AGENTS.md` and the four `docs/ai/` notes from source and existing docs.
Documentation-only task; application code unchanged. No application tests rerun.

Implemented:

- Static scanner/parser and diagnostic graph with Django relations/inheritance.
- FastAPI HTTP/WebSocket delivery, shared polling and reconnect-safe sessions.
- Diagram search/app filters, layout/drag preservation, minimap and zoom.
- Scalar-field diff preview/apply and revision conflict handling.
- Explicit migration-status checks and optional `manage.py showmodels` command.
- Library/CLI, bundled-wheel build, CI and install verification scripts.

## Validation and known limits

`docs/VALIDATION.md` records earlier test/build/lint/package checks and synthetic
measurements; these are historical results, not validation of this baseline.
Its 30-backend/3-frontend test totals and 0.5-second polling measurement must not
be assumed current. Source now uses **1-second polling plus 0.2-second debounce**.

This session's earlier server launch was blocked by sandbox socket permissions
(`127.0.0.1:8000`); it did not establish a running server. Earlier validation also
records sandbox network/FSEvents limits and in-process ASGI coverage.

Remaining limits: dynamic/custom Django behavior, field rename/delete/type and
relationship editing, model creation, persistent workspaces, and editor plugins
are not implemented. Browser acceptance, clean dependency installation and
cross-platform wheel checks remain release validation work. Large ELK chunk and
browser performance on larger/complex graphs remain measurement concerns.

## Planned, not implemented

`docs/DISTRIBUTION.md` outlines core release preparation, then VS Code and
PyCharm integrations. Maintainer metadata and publishing require
separate release work; repository docs report no PyPI/marketplace release.
`PLAN.md` is historical planning context, not the source of current status.

Future sessions: replace stale status, record significant completed changes and
actual verification, and keep outstanding work explicit. Avoid a verbose daily log.
