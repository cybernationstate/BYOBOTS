"""Restore shared runtime and model archives from this checkout using Python 3.9+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
PACKS = ROOT / 'packages'
PRODUCTS = ['Derby', 'FoxyBot', 'Riff-Deck']


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def safe_path(root, relative):
    target = root / relative
    if (not relative or Path(relative).is_absolute() or '..' in Path(relative).parts
            or '\\' in relative or target.resolve() != target):
        raise ValueError(f'Unsafe path {relative!r}')
    return target


def read_archive(spec):
    # One temporary file at a time. All bytes are local to this checkout.
    tmp = tempfile.TemporaryFile()
    try:
        for filename, expected in spec['parts']:
            data = safe_path(PACKS, filename).read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f'Incorrect part {filename}')
            tmp.write(data)
        tmp.seek(0)
        return tmp
    except BaseException:
        tmp.close()
        raise


# Keep the original dependency chunks intact. The R4 hosts supersede these
# exact R3 executables. Unknown files always require a manual backup first.
OLD_HOSTS = {
    "bin/linux/sota": "e38302bdd155f748c403d35d009b17b974fb47ae3605e7b2e284878363fcb99f",
    "bin/ros/sota_ros": "ef8b699079399d5654fec195d16074358d683598d4af013086d14aca477d8eb5",
    "bin/windows/Sota.exe": "6af8979589ac8e67465476ab747ee2f3ff1a04bb4a31e6f65dbfc71dcff2e858"
}


def install(z, record, root, checksums, group):
    if group == "runtime" and record.filename in OLD_HOSTS:
        return 0
    name = record.filename
    # Preserve the original mesh archive byte for byte, outside the active CAD.
    if name.startswith("mechanical/gpu/") and root.name in ("Derby", "FoxyBot"):
        name = "archive/r3/" + name
    dest = safe_path(root, name)
    if name not in checksums or record.is_dir():
        raise ValueError(f'Unexpected entry {name}')
    expected = checksums[name]
    previous = OLD_HOSTS.get(name) if group == "hosts-r4" else None
    if dest.exists():
        actual = digest(dest) if dest.is_file() else ""
        if actual == expected:
            return 0
        if actual != previous:
            raise ValueError(f'Local changes at {dest}. Back up and move this file before retrying.')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as out:
        staged = Path(out.name)
        try:
            with z.open(record) as src:
                shutil.copyfileobj(src, out, 1024 * 1024)
            out.close()
            if digest(staged) != expected:
                raise ValueError(f'Incorrect release file {name}')
            staged.chmod(0o755 if (record.external_attr >> 16) & 0o111 else 0o644)
            if dest.exists() and (not previous or digest(dest) != previous):
                raise FileExistsError(dest)
            os.replace(staged, dest)
        finally:
            out.close()
            staged.unlink(missing_ok=True)
    return 1


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('products', nargs='*', help='Derby, FoxyBot or Riff-Deck. Default is all.')
    cli.add_argument('--check', action='store_true', help='Verify restored trees without writing files')
    args = cli.parse_args()
    selected = list(dict.fromkeys(args.products or PRODUCTS))
    if not set(selected).issubset(PRODUCTS):
        cli.error('Choose from ' + ', '.join(PRODUCTS))
    index = json.loads((PACKS / 'index.json').read_text(encoding='utf-8'))
    manifests = {}
    for name in selected:
        p = safe_path(ROOT, name) / 'SHA256SUMS'
        manifests[name] = {k: sha for sha, k in
                           (line.split('  ', 1) for line in p.read_text(encoding='utf-8').splitlines())}
    if not args.check:
        for group, spec in index.items():
            targets = [n for n in selected if n in spec['products']]
            if not targets:
                continue
            with read_archive(spec) as tmp, zipfile.ZipFile(tmp) as z:
                if len(set(z.namelist())) != spec['files'] or len(z.infolist()) != spec['files']:
                    raise ValueError(f'Archive count mismatch for {group}')
                count = sum(install(z, entry, ROOT / n, manifests[n], group)
                            for n in targets for entry in z.infolist())
            print(f'{group} restored {count} files', flush=True)
    for name in selected:
        print(f'Checking {name}', flush=True)
        for path, sha in manifests[name].items():
            f = safe_path(ROOT / name, path)
            if not f.is_file() or digest(f) != sha:
                raise ValueError(f'Missing or modified file {name}/{path}')
        print(f'{len(manifests[name])} release files match')


if __name__ == '__main__':
    main()
