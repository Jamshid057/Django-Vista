# DjangoVista implementation workflow

Status: MVP implemented and automated checks passed. Browser acceptance,
clean online dependency installation and cross-platform release validation remain.
See docs/VALIDATION.md for measured results and environment limits.

## Target

Deliver a local development tool that reads a selected Django project without
executing its code, renders its models and relationships, and updates the diagram
after source changes. Unsupported constructs must produce diagnostics rather than
silently incorrect results. Remote hosting and editor integrations are outside MVP.

## Orchestration

- Lead agent: architecture, API contract, task dependencies, integration and final review.
- Backend agent: scanner, registry, import resolution, fields and graph generation.
- Frontend agent: typed API client, project selection, model nodes and layout.
- Validation agent: independent fixture coverage and acceptance review.

At most four agents run together, including the lead. Assign separate file
ownership before parallel edits. Freeze the graph contract before backend and
frontend implementation. Integration and dependent steps run sequentially.
Every handoff includes changed files, validation results and remaining limitations.

## 1. Baseline and contract

- Fix frontend TypeScript build errors and type API responses.
- Align README installation with the root pip package and release build.
- Define stable model IDs, field IDs, relationship IDs and graph diagnostics.
- Include model app/module/name, field metadata, relationship kind and endpoints.
- Define HTTP validation errors and WebSocket snapshot/revision messages.
- Establish focused Django-source fixtures and reproducible local commands.

Acceptance: frontend build and lint pass; contract is documented and backend
responses are validated by Pydantic; a minimal fixture renders end to end.

## 2. Scanner and registry

- Validate project roots and restrict scanning to the selected project.
- Exclude environments, caches, migrations and generated directories.
- Support models.py and models packages with deterministic discovery.
- Use module-qualified class identities; preserve app labels when discoverable.
- Resolve imports and aliases without importing or executing project code.
- Detect inheritance cycles and distinguish Django Model from unrelated classes.
- Collect per-file read/syntax diagnostics without losing valid files.

Acceptance: same-name models in different apps coexist; Model aliases and local
inheritance resolve; cycles and invalid files produce diagnostics; missing paths
produce actionable errors. External unresolved imports are explicitly reported.

## 3. Fields and relationships

- Parse assigned and annotated Django field declarations and common options.
- Resolve ForeignKey, OneToOneField and ManyToManyField targets, including
  class references, self, ModelName and app_label.ModelName strings.
- Handle abstract inheritance, proxy models, implicit primary keys and concrete
  parent links with documented representation rules.
- Represent explicit through models and on_delete/related_name metadata.
- Preserve unresolved relationships as diagnostics; do not guess targets.
- Implement graph construction separately from HTTP handlers.

Acceptance: fixture graphs cover each relation kind, inheritance and name
collisions; stable IDs persist across rescans; API output matches the contract.

## 4. Diagram UI

- Replace the hardcoded project path with a local project-path input.
- Add loading, error, empty and partial-result states with diagnostics.
- Render model cards with field types, keys and relationship handles.
- Apply ELK layout; support drag, pan, zoom, minimap and fit view.
- Add model search and app filtering.
- Handle request cancellation and stale responses; configure backend URL.

Acceptance: a project can be opened without source edits; populated cards and
correct edges render; failed requests are visible; rapid project switches never
display an older project's result.

## 5. Live synchronization

- Manage watchdog observers through application lifecycle.
- Debounce bursts of create, update, delete and rename events.
- Rescan and publish revisioned full graph snapshots first.
- Reconnect WebSocket clients and fetch a current snapshot after reconnect.
- Retain node positions and selection for models that still exist.
- Clean up observers and connections on project changes and shutdown.

Acceptance: editing, renaming and deleting fixture files updates the UI without
reload; transient syntax errors appear as diagnostics; reconnect restores current
state; switching projects stops old subscriptions.

## 6. Validation and delivery

- Run focused backend fixture tests, frontend build and lint.
- Verify selection -> scan -> graph -> edit -> live update -> reconnect end to end.
- Measure initial scan, layout and update latency on a documented larger fixture.
- Fix reproducible issues and document unsupported dynamic Django constructs.
- Update README with actual features, installation, limitations and usage.

Acceptance: checks pass, acceptance scenarios are verified, performance results
are recorded and documented setup works from a clean dependency installation.

## Dependency order

1 -> 2 -> 3 -> 5 -> 6. Frontend step 4 can run alongside 2 and 3 once the contract
from step 1 is fixed. Validation fixtures can be developed alongside implementation
without editing implementation-owned files.

## After MVP

Incremental parsing based on measured bottlenecks, image export, saved layouts,
editor integrations and Django Admin integration. Schedule these after MVP
acceptance rather than making them prerequisites.

## Distribution work added to scope

Implemented root setuptools packaging, public Python API, graph JSON CLI, local
server CLI, bundled release UI, MIT license, contribution guide and validation CI.
The built wheel and source archive are in dist/. PyPI and editor marketplace
publishing remain separate; VS Code/PyCharm integration design is documented in
docs/DISTRIBUTION.md, with no extensions advertised as implemented.
