# Architectural decisions

Existing choices inferred from implementation and repository docs; recorded
2026-10-12. These are not claims about undocumented original discussions.

| Choice | Rationale and consequence |
| --- | --- |
| AST analysis without Django startup | Explore source without its dependencies/database; dynamic behavior remains unsupported and is diagnosed |
| Module-qualified IDs and partial graphs | Avoid same-name collisions and retain valid models when other files fail; unresolved targets are not guessed |
| Python core shared by library/CLI/API | One model-analysis implementation; future editor integrations should own process/UI lifecycle rather than duplicate parsing |
| Optional Django command and explicit migration checks | Keep static scanning usable independently; runtime execution occurs through clearly separate features |
| Portable filtered polling | Native macOS FSEvents failed in the recorded sandbox; exclude irrelevant trees, debounce, and use full rebuilds until measurements justify incremental parsing |
| Shared observer, latest-only queues | Avoid duplicate root watchers and backlog; snapshots replace state rather than replay every file event |
| Session-local revisions | Watchers may restart at zero; clients reset their guard on reconnect and ignore events after project closure |
| React Flow with lazy ELK | Use established diagram controls/layout; keep the large layout engine out of the initial chunk and preserve manual positions |
| Surgical source edits plus hash preview | Preserve unrelated comments/imports/methods; restrict operations and reject stale edits instead of rewriting whole files |
| Bundled frontend in wheels | Local installation can run without Node; source builds need Node and generated assets stay out of commits |
| Localhost serving and origin validation | Fit a local development tool; remote hosting/authentication need a separate design |

For new significant decisions, add the date, choice, reason, and material tradeoff
here; revise architecture/database notes when behavior changes. Keep planned
features in progress rather than describing them as implemented.

## 2026-10-16 — DjangoVista identity

Renamed the project to DjangoVista at the user's request. The distribution and
CLI use `django-vista`; Python imports and Django AppConfig use `django_vista`.
The source stays in `backend/app/` through setuptools mapping. This is a pre-release
rename without legacy aliases. Repository links point to
`https://github.com/Jamshid057/Django-Vista`; no maintainer email is inferred.
