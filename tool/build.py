#!/usr/bin/env python
# -*- coding: utf-8 -*-

import argparse
import base64
import copy
import hashlib
import json
import os
import re
import tokenize
from html import escape
from io import StringIO
from pathlib import Path

ASSET_LINK = re.compile(r"^!\[(.*?)\]\(\.\./assets/(.+)\)[ \t]*$")
MARKDOWN_COMMAND = re.compile(r"^\[(.+)\]\:\s?#.*")
BLOCK_MARKER = re.compile(r"# (BEGIN|END|RIGHT_B|RIGHT_E)(?=\s|$)")
INLINE_MARKER = re.compile(r"# (BLANK|RIGHT)(?=\s|$)")
BLOCK_END = {"BEGIN": "END", "RIGHT_B": "RIGHT_E"}


def find_markers(source):
    lines = source.splitlines(keepends=True)
    ignored = set()
    while True:
        block, inline = {}, set()
        logical_start, depth, previous = True, 0, None
        for token in tokenize.generate_tokens(StringIO("".join(lines)).readline):
            row, col = token.start
            if token.type == tokenize.COMMENT:
                if (match := BLOCK_MARKER.match(token.string)) and not token.line[:col].strip():
                    block[row] = match[1]
                elif INLINE_MARKER.match(token.string):
                    inline.add(row)
                continue
            if token.type == tokenize.NEWLINE:
                logical_start, previous = True, None
                continue
            if token.type in {tokenize.NL, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER}:
                continue
            if token.string in {"!", "%"} and (logical_start or (depth == 0 and previous == "=")):
                # Mask notebook commands only in the copy used for tokenization.
                end = row - 1
                while end + 1 < len(lines) and lines[end].rstrip("\r\n").endswith("\\"):
                    end += 1
                stub = "pass" if logical_start else "None"
                lines[row - 1 : end + 1] = [token.line[:col] + stub + "\n"] + ["\n"] * (end - row + 1)
                ignored.update(range(row, end + 2))
                break
            if token.type == tokenize.OP:
                if token.string in {"(", "[", "{"}:
                    depth += 1
                elif token.string in {")", "]", "}"}:
                    depth -= 1
            logical_start, previous = False, token.string
        else:
            return block, inline, ignored


def validate_blocks(markers, path, cell_number):
    expected, opening_line = None, None
    for line_number, marker in markers.items():
        location = f"{path}: cell {cell_number}, line {line_number}"
        if expected is not None:
            if marker != expected:
                raise ValueError(
                    f"{location}: expected # {expected} for block opened at line {opening_line}, got # {marker}"
                )
            expected = None
        elif marker in BLOCK_END:
            expected, opening_line = BLOCK_END[marker], line_number
        else:
            raise ValueError(f"{location}: unexpected # {marker} without an opening marker")
    if expected is not None:
        raise ValueError(f"{path}: cell {cell_number}, line {opening_line}: missing # {expected}")


def markdown_lines(source, lang):
    """Yield commands and visible lines using the same selection for hashing and embedding."""
    skip = False
    for line in "".join(source).splitlines(keepends=True):
        if match := MARKDOWN_COMMAND.match(line):
            command = match[1]
            if len(command) == 2:
                skip = command.lower() != lang.lower()
            elif command == "END":
                skip = False
            yield line, command
        elif not skip:
            yield line, None


def read_assets(notebook, lang):
    assets = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] != "markdown":
            continue
        for line, command in markdown_lines(cell["source"], lang):
            if command is None and (match := ASSET_LINK.fullmatch(line.rstrip("\r\n"))):
                name = match[2]
                if name not in assets:
                    assets[name] = (Path("assets") / name).read_bytes()
    return assets


def asset_digest(assets):
    entries = [(name, hashlib.sha256(data).hexdigest()) for name, data in sorted(assets.items())]
    return hashlib.sha256(json.dumps(entries).encode()).hexdigest() + "\n"


def stamp_path(path, args):
    return Path(args.output_dir) / (Path(path).name + ".assets.sha256")


def check_assets(path, args):
    stamp = stamp_path(path, args)
    try:
        saved = stamp.read_text(encoding="utf-8")
        notebook = json.loads(Path(path).read_text(encoding="utf-8"))
        return asset_digest(read_assets(notebook, args.lang)) == saved
    except (OSError, ValueError):
        # A real rebuild reports the error; Make's query and dry run must not write anything.
        return False


def convert(path, args):
    if not path.endswith(".ipynb"):
        return
    with open(path, "r", encoding="utf-8") as f:
        input_file = json.load(f)
    output_file = copy.deepcopy(input_file)
    assets = read_assets(input_file, args.lang)

    att_expr = re.compile(r"^!\[([^\]]*)\]\(attachment:(.+)\)[ \t]*$")

    blank_expr = re.compile(r"^(\s*)(\S.+\s)# BLANK(|\s.*)$")
    right_expr = re.compile(r"^(\s*.*)(\S*\s[-+*/]?=\s)(.*\s)# RIGHT(|\s.*)$")
    begin_expr = re.compile(r"^(\s*)# BEGIN(|\s.*)$")
    end_expr = re.compile(r"^(\s*)# END(|\s.*)$")
    right_b_expr = re.compile(r"^(\s*)# RIGHT_B(|\s.*)$")
    right_e_expr = re.compile(r"^(\s*)# RIGHT_E(|\s.*)$")
    right_i_expr = re.compile(r"^(\s*.*)(\S*\s[-+*/]?=\s)(.*)$")

    def replace_inline(line):
        if args.mode == "ex":
            return right_expr.sub(r"\1\2...  # TODO\4", blank_expr.sub(r"\1...  # TODO\3", line))
        return right_expr.sub(r"\1\2\3# TODO\4", blank_expr.sub(r"\1\2# TODO\3", line))

    branch_name = args.lang.lower()
    if args.mode != "ex":
        branch_name += f"_{args.mode.lower()}"

    cells = []
    for cell_number, cell in enumerate(output_file["cells"], 1):
        if cell["cell_type"] == "markdown":
            source, localized = [], False
            attachments = cell.get("attachments", {})
            for line, command in markdown_lines(cell["source"], args.lang):
                if command is not None:
                    if len(command) == 2:
                        localized = True
                    elif command == "tips":
                        source.append("<details><summary>tips</summary>\n\n")
                    elif command == "/tips":
                        source.append("</details>")
                    elif command == "figc":
                        source.append('<figcaption align = "center">\n')
                    elif command == "/figc":
                        source.append("</figcaption>")
                    continue

                text = line.rstrip("\r\n")
                newline = line[len(text) :]
                if match := ASSET_LINK.fullmatch(text):
                    alt, file_name = match.groups()
                    ext = file_name.split(".")[-1].lower()
                    data = base64.b64encode(assets[file_name]).decode("ascii")
                    line = f'<img src="data:image/{ext};base64,{data}" alt="{escape(alt)}">{newline}'
                elif match := att_expr.fullmatch(text):
                    alt, file_name = match.groups()
                    for mime_type, data in attachments.get(file_name, {}).items():
                        if mime_type.startswith("image/"):
                            line = f'<img src="data:{mime_type};base64,{data}" alt="{escape(alt)}">{newline}'
                            break
                source.append(line)
            if localized and not "".join(source).strip():
                continue
            cell["source"] = source
        if cell["cell_type"] == "code":
            cell["execution_count"] = None
            cell["outputs"] = []
            code = "".join(cell["source"])
            lines = code.splitlines(keepends=True)
            try:
                blocks, inline, ignored = find_markers(code)
            except (tokenize.TokenError, SyntaxError) as error:
                raise ValueError(f"{path}: cell {cell_number}: {error}") from error
            validate_blocks(blocks, path, cell_number)
            if args.mode == "ex":
                source2, is_skip, is_right = [], False, False
                for row, line in enumerate(lines, 1):
                    if row in inline:
                        line = replace_inline(line)
                    marker = blocks.get(row)
                    if marker == "BEGIN":
                        line = begin_expr.sub(r"\1# TODO\2", line)
                        source2.append(line)
                        is_skip = True
                    elif marker == "END":
                        line = end_expr.sub(r"\1...", line)
                        source2.append(line)
                        is_skip = False
                    elif marker == "RIGHT_B":
                        line = right_b_expr.sub(r"\1# TODO\2", line)
                        source2.append(line)
                        is_right = True
                    elif marker == "RIGHT_E":
                        line = right_e_expr.sub(r"\1# end of TODO\2", line)
                        source2.append(line)
                        is_right = False
                    else:
                        if not is_skip:
                            if is_right and row not in ignored:
                                line = right_i_expr.sub(r"\1\2...", line)
                            source2.append(line)
                cell["source"] = source2
            else:
                source = []
                for row, line in enumerate(lines, 1):
                    if row in inline:
                        line = replace_inline(line)
                    if row in blocks:
                        line = begin_expr.sub(r"\1# TODO\2", line)
                        line = end_expr.sub(r"\1# end of TODO\2", line)
                        line = right_b_expr.sub(r"\1# TODO\2", line)
                        line = right_e_expr.sub(r"\1# end of TODO\2", line)
                    source.append(line)
                cell["source"] = source

            cell["source"] = [
                line.replace("[[PROJECT_NAME]]", "rc-bootcamp").replace("[[BRANCH_NAME]]", branch_name)
                for line in cell["source"]
            ]
        cells.append(cell)
    output_file["cells"] = cells
    with open(f"{args.output_dir}/{os.path.basename(path)}", "w", encoding="utf-8") as f:
        json.dump(output_file, f)
    if args.record_assets:
        stamp_path(path, args).write_text(asset_digest(assets), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--output_dir", default="./build")
    parser.add_argument("--lang", default="en")
    parser.add_argument("--mode", default="ex", choices=["ex", "sol"])
    asset_action = parser.add_mutually_exclusive_group()
    asset_action.add_argument("--check-assets", action="store_true")
    asset_action.add_argument("--record-assets", action="store_true")
    args = parser.parse_args()
    if args.check_assets:
        if all(check_assets(path, args) for path in args.paths):
            print("current")
    else:
        for path in args.paths:
            try:
                convert(path, args)
            except (OSError, ValueError) as error:
                parser.exit(1, f"{error}\n")
