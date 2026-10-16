import asyncio
from fastapi import WebSocket, WebSocketDisconnect


async def stream_graph(websocket: WebSocket, project: str, resolve_root):
    origin = websocket.headers.get('origin')
    same_origin = str(websocket.url).split('/ws', 1)[0].replace('ws://', 'http://', 1).replace('wss://', 'https://', 1)
    if origin and origin not in {same_origin, 'http://localhost:5173', 'http://127.0.0.1:5173'}:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    try:
        root = resolve_root(project)
    except (ValueError, OSError) as exc:
        await websocket.send_json({'type': 'error', 'message': str(exc)})
        await websocket.close(code=1008)
        return
    manager = websocket.app.state.watchers
    queue = None
    tasks = []
    try:
        queue = await manager.subscribe(root)

        async def send():
            while True:
                await websocket.send_json(await queue.get())

        async def receive():
            while True:
                await websocket.receive_text()

        tasks = [asyncio.create_task(send()), asyncio.create_task(receive())]
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    except WebSocketDisconnect:
        pass
    except (OSError, RuntimeError) as exc:
        try:
            await websocket.send_json({'type': 'error', 'message': str(exc)})
            await websocket.close(code=1011)
        except (RuntimeError, WebSocketDisconnect):
            pass
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if queue is not None:
            await manager.unsubscribe(root, queue)
