"""Command-line entry point for source installs and release wheels."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
import webbrowser

from .graph import build_graph


def main(argv=None):
    parser = argparse.ArgumentParser(prog='django-vista', description='Explore Django models without running Django.')
    parser.add_argument('--version', action='version', version='DjangoVista 0.1.1')
    commands = parser.add_subparsers(dest='command', required=True)
    graph = commands.add_parser('graph', help='Write a static graph as JSON')
    graph.add_argument('project', type=Path)
    graph.add_argument('--output', '-o', type=Path)
    serve = commands.add_parser('serve', help='Open the live local diagram server')
    serve.add_argument('project', nargs='?', type=Path)
    serve.add_argument('--port', type=int, default=8000)
    serve.add_argument('--no-browser', action='store_true')
    args = parser.parse_args(argv)
    if args.project is not None:
        args.project = args.project.expanduser().resolve()
        if not args.project.is_dir():
            parser.error('Project must be an existing directory.')
    if args.command == 'graph':
        content = json.dumps(build_graph(args.project).model_dump(), indent=2)
        if args.output:
            args.output.write_text(content + '\n', encoding='utf-8')
        else:
            print(content)
        return
    if not 1 <= args.port <= 65535:
        parser.error('Port must be between 1 and 65535.')
    import uvicorn
    from .main import app
    url = f'http://127.0.0.1:{args.port}'
    if args.project:
        url += '/?' + urlencode({'project': str(args.project)})
    print(f'DjangoVista: {url}')
    if not args.no_browser:
        # Server startup takes a moment; a timer avoids opening a dead page.
        import threading
        timer = threading.Timer(1.0, webbrowser.open, args=(url,))
        timer.daemon = True
        timer.start()
    uvicorn.run(app, host='127.0.0.1', port=args.port)


if __name__ == '__main__':
    main()
