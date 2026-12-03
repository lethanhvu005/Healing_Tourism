"""Compare protected references with the fixed pre-implementation baseline."""
import hashlib
import json
from pathlib import Path


def verify(root):
    manifest = json.loads((root / 'docs/qa/prototype-baseline.json').read_text(encoding='utf-8'))
    failures = []
    for name, expected in manifest['sha256'].items():
        path = root / name
        if not path.is_file():
            failures.append(name + ': missing')
            continue
        data = path.read_bytes()
        if path.suffix in ('.html', '.css'):
            data = data.replace(b'\r\n', b'\n')
        if hashlib.sha256(data).hexdigest() != expected:
            failures.append(name + ': changed content')
    return failures


if __name__ == '__main__':
    failures = verify(Path(__file__).resolve().parents[1])
    if failures:
        raise SystemExit('\n'.join(failures))
    print('PASS: 11 protected references match SHA-256 baseline (text CRLF normalized).')
