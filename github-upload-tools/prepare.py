import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'github-upload-ready'
REPO = DEST / 'repository'
LIMIT = 10 * 1024**2
CHUNK = 1024**3

def git(*args, data=None, cwd=ROOT):
    return subprocess.run(['git', *args], input=data, cwd=cwd, check=True, capture_output=True).stdout

def digest(path, git_size=None):
    h = hashlib.sha256()
    g = hashlib.sha1()
    if git_size is not None:
        g.update(f'blob {git_size}\0'.encode())
    with path.open('rb') as f:
        while b := f.read(8 * 1024**2):
            h.update(b)
            g.update(b)
    return h.hexdigest(), g.hexdigest()

def normalized_blob(path, size):
    h = hashlib.sha1(f'blob {size}\0'.encode())
    with path.open('rb') as f:
        tail = b''
        while block := f.read(8*1024**2):
            block = tail + block
            tail = b'\r' if block.endswith(b'\r') else b''
            if tail:
                block = block[:-1]
            h.update(block.replace(b'\r\n', b'\n'))
        h.update(tail)
    return h.hexdigest().encode()

def main():
    if (REPO / '.git/refs/heads/master').exists():
        raise SystemExit('Completed snapshot exists; inspect before rerunning.')
    entries = []
    for row in git('ls-files', '-s', '-z').split(b'\0'):
        if row:
            meta, name = row.split(b'\t', 1)
            mode, oid, stage = meta.split()
            if stage != b'0':
                raise SystemExit('Unmerged index entries found.')
            entries.append((mode, oid, name))
    ids = sorted({oid for _, oid, _ in entries})
    sizes = {a: int(b) for a, b in (row.split() for row in git('cat-file', '--batch-check=%(objectname) %(objectsize)', data=b'\n'.join(ids)+b'\n').splitlines())}
    REPO.mkdir(parents=True, exist_ok=True)
    git('init', '-b', 'master', cwd=REPO)
    alternate = REPO / '.git/objects/info/alternates'
    alternate.write_bytes(((ROOT / '.git/objects').as_posix() + '\n').encode())
    for key in ('user.name', 'user.email'):
        git('config', key, git('config', '--get', key).decode().strip(), cwd=REPO)
    if not git('remote', cwd=REPO).strip():
        git('remote', 'add', 'origin', git('remote', 'get-url', 'origin').decode().strip(), cwd=REPO)
    git('lfs', 'install', '--local', cwd=REPO)
    index = []
    rules = []
    manifest = []
    pointers = {}
    unique_bytes = 0

    def store(path, size, expected=None):
        nonlocal unique_bytes
        sha, original = digest(path, size if expected else None)
        if expected and original.encode() != expected and normalized_blob(path, size) != expected:
            raise RuntimeError(f'Working file differs from staged blob: {path}')
        size = path.stat().st_size
        obj = REPO / '.git/lfs/objects' / sha[:2] / sha[2:4] / sha
        if not obj.exists():
            obj.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, obj)
            unique_bytes += size
        pointer = f'version https://git-lfs.github.com/spec/v1\noid sha256:{sha}\nsize {size}\n'.encode()
        return git('hash-object', '-w', '--stdin', data=pointer, cwd=REPO).strip(), sha

    for number, (mode, oid, rawname) in enumerate(entries, 1):
        name = rawname.decode('utf-8')
        size = sizes[oid]
        if size > LIMIT:
            path = ROOT / name
            if size > 2 * 1024**3:
                parts = []
                full = hashlib.sha256()
                original = hashlib.sha1(f'blob {size}\0'.encode())
                with path.open('rb') as src:
                    partno = 0
                    while True:
                        partname = f'.large-file-parts/{oid.decode()}/part-{partno:04d}'
                        target = REPO / partname
                        target.parent.mkdir(parents=True, exist_ok=True)
                        count = 0
                        with target.open('wb') as out:
                            while count < CHUNK:
                                block = src.read(min(8*1024**2, CHUNK-count))
                                if not block:
                                    break
                                out.write(block)
                                full.update(block)
                                original.update(block)
                                count += len(block)
                        if not count:
                            target.unlink()
                            break
                        pointer, sha = store(target, count)
                        index.append((b'100644', pointer, partname.encode()))
                        rules.append(partname)
                        parts.append({'path': partname, 'bytes': count, 'sha256': sha})
                        partno += 1
                if original.hexdigest().encode() != oid:
                    raise RuntimeError(f'Working file differs from staged blob: {name}')
                manifest.append({'path': name, 'bytes': size, 'sha256': full.hexdigest(), 'parts': parts})
                continue
            if oid not in pointers:
                pointers[oid] = store(path, size, oid)[0]
                print(f'LFS prepared {len(pointers)} unique files, {unique_bytes/1024**3:.2f} GiB', flush=True)
            oid = pointers[oid]
            rules.append(name)
        index.append((mode, oid, rawname))

    attrs = REPO / '.gitattributes'
    attrs.write_text(''.join(json.dumps('/' + p, ensure_ascii=False) + ' filter=lfs diff=lfs merge=lfs -text\n' for p in rules), encoding='utf-8')
    (REPO / 'large-files-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (REPO / 'restore-large-files.py').write_bytes((ROOT / 'github-upload-tools/restore-large-files.py').read_bytes())
    (REPO / 'UPLOAD-README.md').write_text('All staged project files are preserved. Files larger than 10 MiB use Git LFS.\nAfter cloning, run `git lfs pull`, then `python restore-large-files.py` to restore files split to meet the 2 GiB LFS limit. SHA-256 checks verify restoration.\nThe original local repository and files have not been rewritten.\n', encoding='utf-8')
    for filename in ('.gitattributes', 'large-files-manifest.json', 'restore-large-files.py', 'UPLOAD-README.md'):
        oid = git('hash-object', '-w', filename, cwd=REPO).strip()
        index.append((b'100644', oid, filename.encode()))
    git('update-index', '-z', '--index-info', data=b''.join(mode+b' '+oid+b'\t'+name+b'\0' for mode,oid,name in index), cwd=REPO)
    tree = git('write-tree', cwd=REPO).strip().decode()
    commit = git('commit-tree', tree, data=b'Upload complete project with Git LFS and restorable large database\n', cwd=REPO).strip().decode()
    git('update-ref', 'refs/heads/master', commit, cwd=REPO)
    # This is an upload snapshot, not a working checkout. Its objects reference
    # the original repository and LFS objects hard-link unchanged source files.
    report = {'commit':commit, 'original_index_files':len(entries), 'snapshot_files':len(index), 'lfs_unique_bytes':unique_bytes, 'split_originals':manifest, 'repository':str(REPO)}
    (DEST / 'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)

if __name__ == '__main__':
    main()
