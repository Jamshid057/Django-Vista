"""Open the local diagram directly from manage.py."""
from pathlib import Path
import sys

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ...cli import main


class Command(BaseCommand):
    help = 'Open an editable Django model diagram in your browser.'
    requires_system_checks = []
    requires_migrations_checks = False

    def add_arguments(self, parser):
        parser.add_argument('--port', type=int, default=8000, help='Local diagram server port (default: 8000).')
        parser.add_argument('--no-browser', action='store_true', help='Print the URL without opening a browser.')
        parser.add_argument('--project', type=Path, help='Override the automatically detected project directory.')

    def handle(self, *args, **options):
        if not 1 <= options['port'] <= 65535:
            raise CommandError('Port must be between 1 and 65535.')
        manage = Path(sys.argv[0]).expanduser().resolve()
        root = options['project']
        if root is None:
            root = manage.parent if manage.name == 'manage.py' and manage.is_file() else Path(getattr(settings, 'BASE_DIR', Path.cwd()))
        root = root.expanduser().resolve()
        if not root.is_dir():
            raise CommandError('Project must be an existing directory.')
        argv = ['serve', str(root), '--port', str(options['port'])]
        if options['no_browser']:
            argv.append('--no-browser')
        self.stdout.write('Starting DjangoVista. Press Ctrl+C to stop.')
        main(argv)
