from pathlib import Path
import os

EXCLUDED = {'.git', '.venv', 'venv', 'env', '__pycache__', 'migrations',
            'node_modules', 'dist', 'build', '.mypy_cache', '.pytest_cache', '.ruff_cache'}


def scan_sources(root: Path) -> list[Path]:
    files = []
    for directory, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED and not d.startswith('.'))
        for name in sorted(names):
            path = Path(directory) / name
            if name.endswith('.py') and not path.is_symlink():
                files.append(path)
    return sorted(files)


def scan_models(root: Path) -> list[Path]:
    return [p for p in scan_sources(root) if p.name == 'models.py' or 'models' in p.relative_to(root).parts]
