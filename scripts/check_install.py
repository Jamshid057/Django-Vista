"""Smoke-check an installed release package's API and bundled HTTP assets."""
import asyncio
from importlib.resources import files
import re

from django_vista.main import app


async def request(path):
    messages = []
    incoming = asyncio.Queue()
    await incoming.put({'type': 'http.request', 'body': b'', 'more_body': False})
    scope = {
        'type': 'http', 'asgi': {'version': '3.0'}, 'http_version': '1.1',
        'method': 'GET', 'scheme': 'http', 'path': path,
        'raw_path': path.encode(), 'root_path': '', 'query_string': b'',
        'headers': [(b'host', b'localhost')], 'client': ('127.0.0.1', 1),
        'server': ('localhost', 8000),
    }

    async def send(message):
        messages.append(message)

    await asyncio.wait_for(app(scope, incoming.get, send), 5)
    status = next(item['status'] for item in messages if item['type'] == 'http.response.start')
    assert status == 200, (path, status)
    return b''.join(item.get('body', b'') for item in messages)


async def main():
    html = (await request('/')).decode()
    assert 'DjangoVista' in html
    assets = re.findall(r'(?:src|href)="(/assets/[^\"]+)"', html)
    assert assets, 'Release UI has no bundled asset references'
    for path in assets + ['/favicon.svg']:
        assert await request(path), f'Empty bundled asset: {path}'
    # ELK is lazy-loaded, so it is not listed directly in the HTML.
    static = files('django_vista').joinpath('static', 'assets')
    assert any(item.name.startswith('elk.bundled-') for item in static.iterdir())
    print('Installed DjangoVista UI, assets and HTTP routes passed.')


if __name__ == '__main__':
    asyncio.run(main())
