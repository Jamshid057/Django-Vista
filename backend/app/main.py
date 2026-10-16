from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from .migrations import MigrationCheck, check
from .editor import FieldEdit, EditConflict, preview, apply
from .graph import build_graph
from .schemas import GraphSchema
from .watcher import WatchManager
from .websocket import stream_graph


def project_root(project: str) -> Path:
    if not project.strip():
        raise ValueError("Enter a Django project directory.")
    root = Path(project).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("Project directory does not exist or is not a directory.")
    return root


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.watchers = WatchManager()
    try:
        yield
    finally:
        await app.state.watchers.close()


app = FastAPI(title="DjangoVista", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/graph", response_model=GraphSchema)
def graph(project: str) -> GraphSchema:
    try:
        root = project_root(project)
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return build_graph(root)


def edit_request(request: Request, edit: FieldEdit | MigrationCheck, operation):
    origin = request.headers.get('origin')
    allowed = {str(request.base_url).rstrip('/'), 'http://localhost:5173', 'http://127.0.0.1:5173'}
    if origin and origin not in allowed:
        raise HTTPException(status_code=403, detail='Origin is not allowed.')
    try:
        return operation(project_root(edit.project), edit)
    except EditConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (ValueError, OSError, SyntaxError, StopIteration) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post('/edits/preview')
def preview_edit(request: Request, edit: FieldEdit):
    return edit_request(request, edit, preview)


@app.post('/edits/apply')
def apply_edit(request: Request, edit: FieldEdit):
    return edit_request(request, edit, apply)


@app.post('/migrations/check')
def migration_check(request: Request, body: MigrationCheck):
    return edit_request(request, body, check)


@app.websocket("/ws")
async def websocket(websocket: WebSocket, project: str):
    await stream_graph(websocket, project, project_root)


static = Path(__file__).parent / "static"
if (static / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=static / "assets"), name="assets")


@app.get("/", include_in_schema=False)
def index():
    if (static / "index.html").is_file():
        return FileResponse(static / "index.html")
    return HTMLResponse(
        "<h1>DjangoVista backend is ready</h1><p>Run the frontend development server, or build a release with bundled UI.</p><a href='/docs'>API documentation</a>"
    )


@app.get("/favicon.svg", include_in_schema=False)
def favicon():
    path = static / "favicon.svg"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Frontend assets are not bundled.")
    return FileResponse(path, media_type="image/svg+xml")
