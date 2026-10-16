"""Shared observers; watchdog threads only signal the asyncio loop."""
import asyncio
import os
from dataclasses import dataclass, field
from pathlib import Path
from watchdog.events import FileSystemEventHandler
from watchdog.observers.polling import PollingObserverVFS
from .graph import build_graph
from .scanner import EXCLUDED


def watched_entries(directory):
    """Avoid polling excluded trees and following symlinks outside the project."""
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.name in EXCLUDED or entry.name.startswith('.') or entry.is_symlink():
                continue
            if entry.is_dir(follow_symlinks=False) or entry.name.endswith('.py'):
                yield entry


class ChangeHandler(FileSystemEventHandler):
    def __init__(self, root, loop, changed):
        self.root, self.loop, self.changed = root, loop, changed

    def on_any_event(self, event):
        if event.event_type not in {'created', 'modified', 'deleted', 'moved'}:
            return
        if event.is_directory and event.event_type == 'modified':
            return
        for raw in [event.src_path, getattr(event, 'dest_path', '')]:
            if not raw:
                continue
            path = Path(str(raw))
            try:
                relative = path.relative_to(self.root)
            except ValueError:
                continue
            if any(part in EXCLUDED or part.startswith('.') for part in relative.parts):
                continue
            if event.is_directory or path.suffix == '.py':
                self.loop.call_soon_threadsafe(self.changed.set)
                return


@dataclass
class ProjectWatch:
    observer: object
    changed: asyncio.Event
    queues: set = field(default_factory=set)
    task: asyncio.Task | None = None
    revision: int = 0
    scan_lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class WatchManager:
    def __init__(self):
        self.projects = {}

    async def subscribe(self, root: Path):
        queue = asyncio.Queue(maxsize=1)
        watch = self.projects.get(root)
        if watch is None:
            changed = asyncio.Event()
            # Polling also works on mounted/sandboxed directories where native
            # macOS FSEvents may abort the process instead of raising an error.
            observer = PollingObserverVFS(os.stat, watched_entries, polling_interval=1)
            observer.schedule(ChangeHandler(root, asyncio.get_running_loop(), changed), str(root), recursive=True)
            observer.start()
            watch = ProjectWatch(observer, changed)
            self.projects[root] = watch
            watch.task = asyncio.create_task(self._updates(root, watch))
        watch.queues.add(queue)
        try:
            async with watch.scan_lock:
                graph = await asyncio.to_thread(build_graph, root)
                self._put(queue, {'type': 'snapshot', 'revision': watch.revision, 'graph': graph.model_dump()})
        except BaseException:
            await self.unsubscribe(root, queue)
            raise
        return queue

    @staticmethod
    def _put(queue, message):
        if queue.full():
            queue.get_nowait()
        queue.put_nowait(message)

    async def _updates(self, root, watch):
        while True:
            await watch.changed.wait()
            while True:
                watch.changed.clear()
                await asyncio.sleep(0.2)
                if not watch.changed.is_set():
                    break
            try:
                async with watch.scan_lock:
                    if not root.is_dir():
                        raise OSError("Project directory was removed. Reopen it after restoring the directory.")
                    graph = await asyncio.to_thread(build_graph, root)
                    watch.revision += 1
                    message = {'type': 'snapshot', 'revision': watch.revision, 'graph': graph.model_dump()}
            except Exception as exc:
                message = {'type': 'error', 'message': f'Unable to refresh project: {exc}'}
            for queue in tuple(watch.queues):
                self._put(queue, message)

    async def unsubscribe(self, root, queue):
        watch = self.projects.get(root)
        if watch is None:
            return
        watch.queues.discard(queue)
        if not watch.queues:
            self.projects.pop(root)
            await self._stop(watch)

    async def _stop(self, watch):
        watch.observer.stop()
        if watch.task:
            watch.task.cancel()
            await asyncio.gather(watch.task, return_exceptions=True)
        await asyncio.to_thread(watch.observer.join)

    async def close(self):
        watches = list(self.projects.values())
        self.projects.clear()
        await asyncio.gather(*(self._stop(watch) for watch in watches))
