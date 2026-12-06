"""Run three actual one-change mutations in disposable copies, preserving sources."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = ROOT / 'src/escape_lab/scoring.py'
    original = source.read_bytes()
    out = ROOT / 'docs/evidence/manual_mutants'
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for name, old, new in [('free_hint_removed', 'hints - 1', 'hints'),
                           ('penalty_119', '120 * paid_hints', '119 * paid_hints'),
                           ('third_hint_excluded', 'hints <= 3', 'hints < 3')]:
        with tempfile.TemporaryDirectory(prefix='escape-mutant-') as tmp:
            folder = Path(tmp)
            for directory in ('src', 'tests'):
                shutil.copytree(ROOT / directory, folder / directory,
                                ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache'))
            shutil.copy2(ROOT / 'pyproject.toml', folder / 'pyproject.toml')
            assert original.decode().count(old) == 1
            altered = original.decode().replace(old, new)
            (folder / 'src/escape_lab/scoring.py').write_text(altered)
            result = subprocess.run([sys.executable, '-m', 'pytest', '-q', '--tb=short'],
                                    cwd=folder, capture_output=True, text=True, timeout=60)
            (out / (name + '.log')).write_text(result.stdout + result.stderr)
            row = {'name': name, 'change': f'{old} -> {new}', 'exit': result.returncode,
                   'killed': result.returncode == 1,
                   'mutant_sha256': hashlib.sha256(altered.encode()).hexdigest()}
            records.append(row)
            print(json.dumps(row), flush=True)
    assert source.read_bytes() == original
    (out / 'results.json').write_text(json.dumps({'source_sha256': hashlib.sha256(original).hexdigest(),
                                                'source_unchanged': True, 'mutants': records}, indent=2))
    return int(not all(row['killed'] for row in records))


if __name__ == '__main__':
    raise SystemExit(main())
