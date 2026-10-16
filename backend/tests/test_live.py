"""In-process ASGI acceptance tests with real filesystem observers."""
import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from urllib.parse import urlencode

from app.main import app
from app.watcher import WatchManager


class LiveTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name).resolve()
        self.source = self.root / 'shop' / 'models.py'
        self.source.parent.mkdir()
        self.write_model('Item')
        self.lifespan = app.router.lifespan_context(app)
        await self.lifespan.__aenter__()

    async def asyncTearDown(self):
        await asyncio.wait_for(self.lifespan.__aexit__(None, None, None), 5)
        self.directory.cleanup()

    def write_model(self, name):
        self.source.write_text(f'from django.db import models\nclass {name}(models.Model):\n    name = models.CharField(max_length=80)\n')

    @asynccontextmanager
    async def websocket(self, project=None, origin='http://testserver:8765'):
        incoming, outgoing = asyncio.Queue(), asyncio.Queue()
        scope = {'type': 'websocket', 'asgi': {'version': '3.0'}, 'scheme': 'ws',
                 'path': '/ws', 'raw_path': b'/ws', 'root_path': '',
                 'query_string': urlencode({'project': str(self.root) if project is None else project}).encode(),
                 'headers': [(b'host', b'testserver:8765'), (b'origin', origin.encode())],
                 'client': ('127.0.0.1', 1234), 'server': ('testserver', 8765),
                 'subprotocols': []}
        await incoming.put({'type': 'websocket.connect'})
        task = asyncio.create_task(app(scope, incoming.get, outgoing.put))
        try:
            yield incoming, outgoing
        finally:
            if not task.done():
                await incoming.put({'type': 'websocket.disconnect', 'code': 1000})
            try:
                await asyncio.wait_for(task, 5)
            finally:
                if not task.done():
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)

    async def message(self, queue):
        return await asyncio.wait_for(queue.get(), 5)

    async def snapshot(self, queue, predicate=lambda data: True):
        async def read():
            while True:
                message = await queue.get()
                if message['type'] == 'websocket.send':
                    data = json.loads(message['text'])
                    if data['type'] == 'snapshot' and predicate(data):
                        return data
        return await asyncio.wait_for(read(), 8)

    async def http(self, project):
        outgoing = []
        incoming = asyncio.Queue()
        await incoming.put({'type': 'http.request', 'body': b'', 'more_body': False})
        scope = {'type': 'http', 'asgi': {'version': '3.0'}, 'http_version': '1.1',
                 'method': 'GET', 'scheme': 'http', 'path': '/graph', 'raw_path': b'/graph',
                 'root_path': '', 'query_string': urlencode({'project': project}).encode(),
                 'headers': [(b'host', b'testserver')], 'client': ('127.0.0.1', 1234), 'server': ('testserver', 80)}
        async def send(message):
            outgoing.append(message)
        await asyncio.wait_for(app(scope, incoming.get, send), 5)
        status = next(message['status'] for message in outgoing if message['type'] == 'http.response.start')
        body = b''.join(message.get('body', b'') for message in outgoing if message['type'] == 'http.response.body')
        return status, json.loads(body)

    async def post_edit(self, endpoint, payload, origin='http://testserver'):
        outgoing = []
        incoming = asyncio.Queue()
        await incoming.put({'type': 'http.request', 'body': json.dumps(payload).encode(), 'more_body': False})
        scope = {'type': 'http', 'asgi': {'version': '3.0'}, 'http_version': '1.1',
                 'method': 'POST', 'scheme': 'http', 'path': endpoint, 'raw_path': endpoint.encode(),
                 'root_path': '', 'query_string': b'', 'headers': [(b'host', b'testserver'), (b'content-type', b'application/json'), (b'origin', origin.encode())],
                 'client': ('127.0.0.1', 1234), 'server': ('testserver', 80)}
        async def send(message):
            outgoing.append(message)
        await asyncio.wait_for(app(scope, incoming.get, send), 5)
        status = next(m['status'] for m in outgoing if m['type'] == 'http.response.start')
        body = b''.join(m.get('body', b'') for m in outgoing if m['type'] == 'http.response.body')
        return status, json.loads(body)

    async def test_edit_api_and_live_snapshot(self):
        payload = {'project': str(self.root), 'model': 'shop.models.Item', 'existing': 'name', 'name': 'name', 'type': 'CharField', 'options': {'max_length': 120}}
        async with self.websocket() as (_, outgoing):
            await self.message(outgoing)
            await self.snapshot(outgoing)
            status, result = await self.post_edit('/edits/preview', payload)
            self.assertEqual(status, 200)
            self.assertIn('max_length=80', self.source.read_text())
            payload['revision'] = result['revision']
            status, _ = await self.post_edit('/edits/apply', payload)
            self.assertEqual(status, 200)
            await self.snapshot(outgoing, lambda data: any(f['options'].get('max_length') == 120 for n in data['graph']['nodes'] for f in n['fields']))
            status, _ = await self.post_edit('/edits/apply', payload)
            self.assertEqual(status, 409)
        status, _ = await self.post_edit('/edits/preview', payload, origin='http://evil.example')
        self.assertEqual(status, 403)
        status, _ = await self.post_edit('/migrations/check', {'project': str(self.root)}, origin='http://evil.example')
        self.assertEqual(status, 403)

    async def test_http_graph_and_invalid_path(self):
        status, graph = await self.http(str(self.root))
        self.assertEqual(status, 200)
        self.assertEqual(graph['nodes'][0]['name'], 'Item')
        status, error = await self.http(str(self.root / 'missing'))
        self.assertEqual(status, 400)
        self.assertIn('directory', error['detail'])

    async def test_edit_create_syntax_rename_delete_and_reconnect(self):
        async with self.websocket() as (_, outgoing):
            self.assertEqual((await self.message(outgoing))['type'], 'websocket.accept')
            initial = await self.snapshot(outgoing)
            self.assertEqual(initial['graph']['nodes'][0]['name'], 'Item')
            self.write_model('Updated')
            updated = await self.snapshot(outgoing, lambda data: any(node['name'] == 'Updated' for node in data['graph']['nodes']))
            self.assertGreater(updated['revision'], initial['revision'])
            extra = self.root / 'other' / 'models.py'
            extra.parent.mkdir()
            extra.write_text('from django.db import models\nclass Extra(models.Model): pass\n')
            await self.snapshot(outgoing, lambda data: len(data['graph']['nodes']) == 2)
            self.source.write_text('class Broken(\n')
            await self.snapshot(outgoing, lambda data: bool(data['graph']['diagnostics']))
            self.write_model('Restored')
            await self.snapshot(outgoing, lambda data: not data['graph']['diagnostics'] and len(data['graph']['nodes']) == 2)
            renamed = extra.parent / 'renamed.py'
            extra.rename(renamed)
            await self.snapshot(outgoing, lambda data: any(node['id'] == 'other.renamed.Extra' for node in data['graph']['nodes']))
            renamed.unlink()
            await self.snapshot(outgoing, lambda data: len(data['graph']['nodes']) == 1)
            self.source.unlink()
            await self.snapshot(outgoing, lambda data: not data['graph']['nodes'])
        self.assertFalse(app.state.watchers.projects)
        self.write_model('Reconnected')
        async with self.websocket() as (_, outgoing):
            await self.message(outgoing)
            graph = await self.snapshot(outgoing)
            self.assertEqual(graph['graph']['nodes'][0]['name'], 'Reconnected')
        self.assertFalse(app.state.watchers.projects)

    async def test_subscribers_share_observer_and_cleanup(self):
        manager = WatchManager()
        try:
            first = await manager.subscribe(self.root)
            watch = manager.projects[self.root]
            second = await manager.subscribe(self.root)
            self.assertIs(manager.projects[self.root], watch)
            self.assertEqual(len(watch.queues), 2)
            self.assertEqual((await self.message(first))['type'], 'snapshot')
            await self.message(second)
            self.write_model('Shared')
            async def changed(queue):
                while True:
                    data = await queue.get()
                    if any(node['name'] == 'Shared' for node in data['graph']['nodes']):
                        return data
            messages = await asyncio.wait_for(asyncio.gather(changed(first), changed(second)), 8)
            self.assertEqual(messages[0]['revision'], messages[1]['revision'])
            await manager.unsubscribe(self.root, first)
            self.assertTrue(watch.observer.is_alive())
            await manager.unsubscribe(self.root, second)
            self.assertFalse(manager.projects)
            self.assertFalse(watch.observer.is_alive())
            await manager.subscribe(self.root)
            final_watch = manager.projects[self.root]
            await manager.close()
            self.assertFalse(manager.projects)
            self.assertFalse(final_watch.observer.is_alive())
            self.assertTrue(final_watch.task.done())
        finally:
            await manager.close()

    async def test_websocket_invalid_path_and_origin(self):
        async with self.websocket(project=str(self.root / 'missing')) as (_, outgoing):
            self.assertEqual((await self.message(outgoing))['type'], 'websocket.accept')
            error = await self.message(outgoing)
            self.assertEqual(json.loads(error['text'])['type'], 'error')
            self.assertEqual((await self.message(outgoing))['code'], 1008)
        async with self.websocket(origin='http://evil.example') as (_, outgoing):
            close = await self.message(outgoing)
            self.assertEqual(close['type'], 'websocket.close')
            self.assertEqual(close['code'], 1008)
        self.assertFalse(app.state.watchers.projects)

    async def test_removed_root_errors_and_reopen_recovers(self):
        manager = app.state.watchers
        queue = await manager.subscribe(self.root)
        watch = manager.projects[self.root]
        await self.message(queue)
        shutil.rmtree(self.root)
        error = await self.message(queue)
        self.assertEqual(error['type'], 'error')
        self.assertIn('removed', error['message'])
        self.assertIn('Reopen', error['message'])
        await manager.unsubscribe(self.root, queue)
        self.assertFalse(watch.observer.is_alive())
        self.assertFalse(manager.projects)
        self.source.parent.mkdir(parents=True)
        self.write_model('RestoredRoot')
        reopened = await manager.subscribe(self.root)
        restored = await self.message(reopened)
        self.assertEqual(restored['graph']['nodes'][0]['name'], 'RestoredRoot')
        await manager.unsubscribe(self.root, reopened)
        self.assertFalse(manager.projects)

    async def test_ignored_files_and_symlink_edits_do_not_refresh(self):
        ignored = self.root / '.venv' / 'vendor' / 'models.py'
        ignored.parent.mkdir(parents=True)
        ignored.write_text('ignored = 1\n')
        text = self.root / 'notes.txt'
        text.write_text('first')
        with tempfile.TemporaryDirectory() as external:
            outside = Path(external) / 'models.py'
            outside.write_text('outside = 1\n')
            link = self.root / 'external'
            link.symlink_to(external, target_is_directory=True)
            queue = await app.state.watchers.subscribe(self.root)
            initial = await self.message(queue)
            ignored.write_text('ignored = 2\n')
            text.write_text('second')
            outside.write_text('outside = 2\n')
            with self.assertRaises(TimeoutError):
                await asyncio.wait_for(queue.get(), 1.3)
            self.assertEqual(app.state.watchers.projects[self.root].revision, initial['revision'])
            await app.state.watchers.unsubscribe(self.root, queue)


if __name__ == '__main__':
    unittest.main()
