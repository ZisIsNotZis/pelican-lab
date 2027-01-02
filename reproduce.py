"""Run the published evidence checks without model access or modifying the checkout."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
CHECKS = {
    'art': ['research_dashboard.py', 'mechanism_scores.py confirm', 'mechanism_scores.py', 'detail_gallery.py', 'drawing_overview.py', 'support_scores.py layout', 'support_scores.py', 'support_scores.py swap', 'part_scores.py', 'part_pairs.py', 'goal_pairs.py', 'language_scores.py', 'color_probe.py', 'space_scores.py', 'calibration_scores.py', 'relation_scores.py relations.zip', 'art_archive.py', 'visual_audit.py', 'audit_art.py', 'prompt_audit.py'],
    'transfer': ['study5.py', 'audit4.py', 'study6.py', 'study6.py --second',
                 'study6.py --wide', 'compare6.py', 'study7.py', 'sensitivity7.py',
                 'study8.py', 'study9.py', 'audit_transfer.py', 'prepare4.py'],
}


def stage(dst):
    # Earlier experiments expected a flat working directory. Recreate it in isolation.
    for directory in ('src', 'data', 'docs', 'galleries'):
        for path in (ROOT / directory).rglob('*'):
            if not path.is_file() or '__pycache__' in path.parts or path.suffix == '.png':
                continue
            target = dst / path.name
            if target.exists():
                raise ValueError(f'Duplicate archive name: {path.name}')
            if path.suffix == '.md':
                text = re.sub(r'\]\((?:\.\./|\./)*(?:[\w-]+/)+([\w.-]+)\)', r'](\1)', path.read_text())
                target.write_text(text)
            else:
                shutil.copyfile(path, target)


def run(which):
    with tempfile.TemporaryDirectory(prefix='pelican-audit-') as folder:
        dst = Path(folder)
        stage(dst)
        if which in ('transfer','all'):
            with zipfile.ZipFile(dst/'checkpoint.zip') as archive:
                archive.extractall(dst)
        for group,commands in CHECKS.items():
            if which not in (group,'all'):
                continue
            for cmd in commands:
                print(f'>>> {cmd}', flush=True)
                subprocess.run([sys.executable,*cmd.split()],cwd=dst,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scope',choices=['art','transfer','all'],nargs='?',default='art')
    run(parser.parse_args().scope)
