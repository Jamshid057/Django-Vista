"""Explicit runtime checks using the project's selected Python interpreter."""
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from pydantic import BaseModel


class MigrationCheck(BaseModel):
    project: str
    python: str = ''


def check(root: Path, request: MigrationCheck):
    manage = root / 'manage.py'
    if not manage.is_file() or manage.is_symlink():
        raise ValueError('Open the directory containing manage.py to check migrations.')
    candidates = [root / '.venv' / 'bin' / 'python', root / 'venv' / 'bin' / 'python', root / '.venv' / 'Scripts' / 'python.exe']
    python = Path(request.python).expanduser() if request.python.strip() else next((p for p in candidates if p.is_file()), Path(sys.executable))
    if not python.is_absolute() or not python.is_file():
        raise ValueError('Enter an absolute path to the project Python interpreter.')
    environment = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONUNBUFFERED': '1'}
    def run(args):
        try:
            result = subprocess.run([str(python), str(manage), *args, '--no-color'], cwd=root, env=environment,
                                    stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace', timeout=20)
        except subprocess.TimeoutExpired as exc:
            raise ValueError('Migration check timed out. Check the project environment and database connection.') from exc
        return {'exit_code': result.returncode, 'output': (result.stdout + result.stderr)[-100000:]}
    # Separate dry-run output from --check (recent Django versions suppress details with --check).
    changes = run(['makemigrations', '--dry-run', '--noinput', '--verbosity', '3'])
    status = run(['makemigrations', '--dry-run', '--noinput', '--check'])
    applied = run(['showmigrations', '--plan'])
    pending = [line.strip() for line in applied['output'].splitlines() if re.match(r'^\s*\[ \]', line)]
    has_error = changes['exit_code'] != 0 or status['exit_code'] not in (0, 1)
    return {'python': str(python), 'model_changes': None if has_error else status['exit_code'] == 1,
            'changes': changes, 'check': status, 'applied': applied,
            'pending': pending if applied['exit_code'] == 0 else None,
            'commands': [shlex.join([str(python), 'manage.py', command]) for command in ['makemigrations', 'migrate']]}
