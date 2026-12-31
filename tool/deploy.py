#!/usr/bin/env python
"""Copy the selected build outputs and prune only previously generated files."""

import argparse
import errno
import json
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile

MANIFEST = ".generated-files.json"


def output_path(root, name):
    relative = Path(name)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts or relative == Path(MANIFEST):
        raise ValueError(f"invalid product path: {name!r}")
    path = root / relative
    for parent in path.parents:
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError(f"product path crosses a symlink: {parent}")
    return path


def deploy(root, groups):
    if root.is_symlink():
        raise ValueError(f"unexpected symlink: {root}")
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    manifest = root / MANIFEST
    if manifest.is_symlink():
        raise ValueError(f"unexpected symlink: {manifest}")
    previous = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else []
    if not isinstance(previous, list) or not all(isinstance(name, str) for name in previous):
        raise ValueError(f"invalid product manifest: {manifest}")

    sources = {name: Path(base) / name for base, *names in groups for name in names}
    current = {name: output_path(root, name) for name in sources}
    stale = [output_path(root, name) for name in sorted(set(previous) - current.keys())]

    # Remove obsolete generated files first: a path can change between a file and a directory.
    for path in stale:
        if path.is_file() or path.is_symlink():
            path.unlink()
            for parent in path.parents:
                if parent == root:
                    break
                try:
                    parent.rmdir()
                except OSError as error:
                    if error.errno not in (errno.ENOTEMPTY, errno.EEXIST):
                        raise
                    break

    for name, path in current.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink(missing_ok=True)
        shutil.copy2(sources[name], path, follow_symlinks=False)

    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=root, delete=False) as file:
        temp = Path(file.name)
        try:
            json.dump(sorted(current), file, indent=2)
            file.write("\n")
            file.close()
            temp.replace(manifest)
        finally:
            temp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("output", type=Path)
    parser.add_argument("--from", dest="groups", nargs="+", action="append", required=True)
    args = parser.parse_args()
    try:
        deploy(args.output, args.groups)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
