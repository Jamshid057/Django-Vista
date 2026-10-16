# Distribution roadmap

## Core package — implemented foundation

The root pyproject.toml defines the `django-vista` distribution. It exposes
`django_vista.build_graph`, `django-vista graph` and `django-vista serve`. Release wheels
bundle the Vite UI, allowing use without Node. backend/app is mapped to the installed
`django_vista` package by setuptools; all internal imports are relative.

Before a public release: check PyPI name availability, choose repository/maintainer
metadata, validate the wheel on supported operating systems and Python versions,
exercise the bundled UI in a browser, tag a version and publish through a reviewed
release workflow. PyPI upload is not part of local implementation.

## VS Code — next integration

Implement a thin TypeScript extension with an “Open DjangoVista” command. Use the
selected Python interpreter, verify the package is installed, start the CLI on a
free local port and own/stop that process with the panel lifecycle. Pass the active
workspace path. Adapt frontend assets to an editor webview's resource/CSP rules;
reuse graph data and revisioned snapshots. Add a reveal-source action using model
file locations. Test multi-root workspaces and reconnect behavior.

## PyCharm — after the core release

Implement a thin JetBrains tool window with the same local process protocol. Use
the configured interpreter and project root. Test JCEF support, lifecycle cleanup,
interpreter changes and navigation to model sources. Keep model analysis in Python
rather than duplicating the parser in Kotlin.

## Shared boundaries

Editors own interpreter selection, panel rendering and navigation. The Python
package owns scanning, graph generation and live updates. Protocol versioning,
explicit lifecycle behavior and integration tests are prerequisites before either
extension is advertised as supported. No editor SDK dependencies are needed in
the core package.
