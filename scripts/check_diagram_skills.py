"""Validate the six installed entry points and their relative Markdown links."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / 'skills'
NAMES = ('cp-data-structures', 'cp-graph', 'cp-computational-geometry',
         'geometry-construction', 'function-plotter', 'math-illustration')


def check():
    for name in NAMES:
        skill = ROOT / name
        body = (skill / 'SKILL.md').read_text(encoding='utf-8-sig')
        if not body.startswith('---\nname: '+name+'\ndescription: ') or '\n---\n' not in body:
            raise ValueError(f'Invalid skill header: {name}')
        if not (skill / 'agents' / 'openai.yaml').is_file():
            raise ValueError(f'Missing UI manifest: {name}')
        for path in re.findall(r'\]\((references/[^)]+)\)', body):
            if not (skill / path).is_file():
                raise ValueError(f'Missing reference: {name}/{path}')
        print(name, 'OK')


if __name__ == '__main__':
    check()
