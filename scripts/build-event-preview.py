"""After npm run build, copy the static cases and standalone presentation shell.

Run: python scripts/build-event-preview.py --output PATH
Only generated output is written; existing route source and team data are untouched.
"""
import argparse
import shutil
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('--output',required=True)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
out=Path(args.output).resolve()
assert out!=root and root not in out.parents, 'Choose an output directory outside the source repository'
assert (root/'build/index.html').is_file(), 'Run npm run build first'
shutil.copytree(root/'build',out,dirs_exist_ok=True)
shutil.copy2(root/'presentation-preview/index.html',out/'index.html')
print(f'Preview static files: {out}')
