#!/usr/bin/env python
"""Build distribution ZIPs and prune only recorded outputs."""

import argparse
import stat
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

RECORDS = ".dist-archives"


def file_mode(path):
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return 0


def record_dir(product):
    records = product / RECORDS
    mode = file_mode(records)
    if mode and not stat.S_ISDIR(mode):
        raise ValueError(f"archive record directory is not a directory: {records}")
    return records


def publish(output, build):
    output = output.absolute()
    records = record_dir(output.parent)
    stamp = records / output.name
    stamp_mode = file_mode(stamp)
    if stamp_mode and not stat.S_ISREG(stamp_mode):
        raise ValueError(f"invalid archive record: {stamp}")
    mode = file_mode(output)
    if stat.S_ISREG(mode) and not stamp_mode:
        raise ValueError(f"refusing to overwrite unrecorded ZIP: {output}")
    if mode and not (stat.S_ISREG(mode) or stat.S_ISLNK(mode)):
        raise ValueError(f"archive output is not a regular file or symlink: {output}")

    records.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".zip.") as work:
        archive = Path(work) / output.name
        build(archive)
        # A sibling rename replaces the link itself (even one pointing at a directory).
        if stamp_mode:
            archive.replace(output)
        else:
            with TemporaryDirectory(dir=records, prefix=".record.") as pending:
                record = Path(pending) / stamp.name
                record.touch()
                archive.replace(output)
                record.replace(stamp)


def build_base(archive):
    subprocess.run(["git", "archive", "HEAD", "--format=zip", f"--output={archive}"], check=True)


def build_package(archive, groups):
    for directory, *files in groups:
        if files:
            subprocess.run(["zip", "-rq", str(archive), *files], cwd=directory, check=True)


def prune(product, selected):
    records = record_dir(product)
    if not records.is_dir():
        return
    for stamp in records.iterdir():
        if stamp.suffix != ".zip" or stamp.name in selected or not stat.S_ISREG(file_mode(stamp)):
            continue
        output = product / stamp.name
        mode = file_mode(output)
        if stat.S_ISREG(mode) or stat.S_ISLNK(mode):
            output.unlink(missing_ok=True)
        stamp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("archive", allow_abbrev=False).add_argument("output", type=Path)
    package = commands.add_parser("pack", allow_abbrev=False)
    package.add_argument("output", type=Path)
    package.add_argument("--from", dest="groups", nargs="+", action="append", required=True)
    cleanup = commands.add_parser("prune", allow_abbrev=False)
    cleanup.add_argument("product", type=Path)
    cleanup.add_argument("selected", nargs="*")
    args = parser.parse_args()
    try:
        if args.command == "archive":
            publish(args.output, build_base)
        elif args.command == "pack":
            publish(args.output, lambda archive: build_package(archive, args.groups))
        else:
            prune(args.product, set(args.selected))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
