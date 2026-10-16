"""Bundle the Vite UI, then build the Python wheel and source archive."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--skip-install', action='store_true', help='Reuse installed frontend dependencies')
parser.add_argument('--bundle-only', action='store_true', help='Prepare static UI for a source installation')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
if not args.skip_install:
    subprocess.run(['npm', 'ci'], cwd=root / 'frontend', check=True)
subprocess.run(['npm', 'run', 'build'], cwd=root / 'frontend', check=True)
static = root / 'backend' / 'app' / 'static'
if static.exists():
    shutil.rmtree(static)
shutil.copytree(root / 'frontend' / 'dist', static)
if not args.bundle_only:
    # setuptools reuses build/lib; clearing it prevents obsolete UI chunks from
    # leaking into a subsequent wheel after Vite changes content hashes.
    if (root / 'build').exists():
        shutil.rmtree(root / 'build')
    subprocess.run([sys.executable, '-m', 'build'], cwd=root, check=True)
