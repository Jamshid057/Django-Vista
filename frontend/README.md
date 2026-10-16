# DjangoVista frontend

React/TypeScript model explorer using React Flow and ELK.

```bash
npm ci
npm run dev
```

Start the Python backend as described in the repository's README.md. Vite uses
port 5173 with strictPort so the configured CORS origins remain predictable.

`VITE_API_URL` overrides the backend URL. Development defaults to
http://127.0.0.1:8000; a bundled production build uses its own origin.

```bash
npm run test
npm run lint
npm run build
```

Use Node 24+. Tests use Node's built-in test runner and TypeScript stripping.
Build output is bundled into Python release wheels by scripts/build_release.py.
