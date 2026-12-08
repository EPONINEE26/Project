from pathlib import Path
import collections
import hashlib
import json
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / 'github-upload-ready/repository'
BASE = next(p for p in (ROOT / 'Project').iterdir() if p.name.endswith('Team Project'))
NAMES = ['fcha_1026_update_20261027', 'fcha_tantan_1104_3', 'fcha_tantan_1105', 'fcha_tantan_1105_1']
NAMES.append(next(p.name for p in BASE.iterdir() if p.name.startswith('fcha_tantan_1105_2 (')))

def git(*args, data=None, cwd=REPO):
    p = subprocess.run(['git', *args], cwd=cwd, input=data, capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors='replace'))
    return p.stdout.rstrip(b'\r\n')

def tree(ref):
    result = {}
    for row in git('ls-tree', '-r', '-z', ref).split(b'\0'):
        if row:
            meta, path = row.split(b'\t', 1)
            mode, kind, oid = meta.split()
            result[path] = (mode, oid)
    return result

old = git('rev-parse', 'HEAD').decode()
assert old == '46e4b8a11725b16fda5d229527b1a65cedd7cc1b', 'Unexpected local HEAD'
before = tree(old)
scopes = [(BASE / n).relative_to(ROOT).as_posix() for n in NAMES]
paths = sorted(set(git('ls-files', '--cached', '--others', '--exclude-standard', '-z', '--', *scopes, cwd=ROOT).split(b'\0')) - {b''})
updates = []
counts = collections.Counter()
missing = collections.Counter()
large = {}
for raw in paths:
    name = raw.decode('utf-8')
    path = ROOT / name
    folder = path.relative_to(BASE).parts[0]
    if not path.is_file():
        missing[folder] += 1
        continue
    size = path.stat().st_size
    if size > 10 * 1024**2:
        assert size <= 2 * 1024**3, 'File exceeds LFS limit; do not split or rename'
        h = hashlib.sha256()
        with path.open('rb') as f:
            while block := f.read(8 * 1024**2):
                h.update(block)
        sha = h.hexdigest()
        dest = REPO / '.git/lfs/objects' / sha[:2] / sha[2:4] / sha
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, dest)
        # Check cached objects before reusing them; original files may have changed.
        check = hashlib.sha256()
        with dest.open('rb') as f:
            while block := f.read(8 * 1024**2):
                check.update(block)
        assert check.hexdigest() == sha, 'Cached LFS object does not match its SHA-256'
        payload = f'version https://git-lfs.github.com/spec/v1\noid sha256:{sha}\nsize {size}\n'.encode()
        large[name] = {'sha256': sha, 'bytes': size}
    else:
        payload = path.read_bytes()
    oid = git('hash-object', '-w', '--stdin', data=payload)
    mode = before.get(raw, (b'100644', None))[0]
    if before.get(raw) != (mode, oid):
        updates.append((mode, oid, raw))
    counts[folder] += 1

assert updates, 'No changes found'
git('update-index', '-z', '--index-info', data=b''.join(mode+b' '+oid+b'\t'+name+b'\0' for mode, oid, name in updates))
newtree = git('write-tree').decode()
new = git('commit-tree', newtree, '-p', old, data=b'Update requested team project folders with original names\n').decode()
after = tree(new)
assert before.keys() <= after.keys(), 'Existing file removed'
prefixes = [(p + '/').encode() for p in scopes]
for path, entry in before.items():
    if not any(path.startswith(p) for p in prefixes):
        assert after[path] == entry, 'Unrelated file changed'
for mode, oid, path in updates:
    assert after[path] == (mode, oid)
assert {p.split(b'/')[0] for p in after} == {b'Project'}
git('update-ref', 'refs/heads/master', new, old)
report = {'commit': new, 'original_folder_names': NAMES, 'selected_local_files': dict(counts), 'missing_local_files_preserved_remotely': dict(missing), 'changed_or_added_files': len(updates), 'added_files': len(after.keys()-before.keys()), 'deleted_files': 0, 'large_files': large}
(ROOT / 'github-upload-ready/selected-update-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
