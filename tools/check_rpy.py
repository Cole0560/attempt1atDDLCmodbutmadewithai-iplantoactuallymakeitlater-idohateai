#!/usr/bin/env python3
"""Static checks for Python blocks and unique labels/screens in this Ren'Py add-on."""
from __future__ import print_function

import os
import re
import sys
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")


def extract_python_blocks(path):
    with open(path, "r", encoding="utf-8") as handle:
        lines = handle.readlines()

    blocks = []
    index = 0
    while index < len(lines):
        if re.match(r"^\s*init python\s*:\s*(#.*)?$", lines[index]):
            start_line = index + 2
            index += 1
            body = []
            while index < len(lines):
                current = lines[index]
                if current.strip() and not current.startswith((" ", "\t")):
                    break
                body.append(current)
                index += 1
            source = textwrap.dedent("".join(body))
            if source.strip():
                blocks.append((start_line, source))
            continue
        index += 1

    return blocks


def declarations_in(path):
    with open(path, "r", encoding="utf-8") as handle:
        source = handle.read()
    pattern = r"^(?:label|screen)\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:\([^\n]*\))?\s*:"
    return re.findall(pattern, source, re.M)


def main():
    errors = []
    declarations = {}

    for root, _, filenames in os.walk(GAME):
        for filename in sorted(filenames):
            if not filename.endswith(".rpy"):
                continue

            path = os.path.join(root, filename)
            relative = os.path.relpath(path, ROOT)

            for line_number, source in extract_python_blocks(path):
                try:
                    compile(source, relative, "exec")
                except SyntaxError as error:
                    actual_line = line_number + (error.lineno or 1) - 1
                    errors.append("%s:%s: Python syntax error: %s" %
                                  (relative, actual_line, error))

            for name in declarations_in(path):
                if name in declarations:
                    errors.append("Duplicate label/screen %r in %s and %s" %
                                  (name, declarations[name], relative))
                else:
                    declarations[name] = relative

    if "start" in declarations:
        errors.append("The add-on must not define DDLC's start label.")

    for root, _, filenames in os.walk(GAME):
        for filename in filenames:
            if filename.endswith(".rpy"):
                path = os.path.join(root, filename)
                with open(path, "r", encoding="utf-8") as handle:
                    if "_clear_layers" in handle.read():
                        errors.append("%s uses _clear_layers, which is newer than classic DDLC's Ren'Py 6.99 engine." %
                                      os.path.relpath(path, ROOT))

    required = (
        "ci_monitor_tick",
        "ci_anomaly_menu",
        "ci_event_folder_locked",
        "ci_event_character_removed",
        "ci_event_character_restored",
        "ci_replace_monika",
        "ci_demo_just_monika_replacement",
    )
    for name in required:
        if name not in declarations:
            errors.append("Required label/screen declaration missing: %s" % name)

    if errors:
        for error in errors:
            print("ERROR:", error)
        return 1

    print("Static checks passed.")
    print("Ren'Py labels/screens found:", len(declarations))
    print("Python init blocks compiled successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
