#!/usr/bin/env python3
"""Static checks for the Python blocks and labels in this Ren'Py add-on."""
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
        line = lines[index]
        if re.match(r"^\\s*init python\\s*:\\s*(#.*)?$", line):
            start = index + 1
            index += 1
            body = []
            while index < len(lines):
                current = lines[index]
                if current.strip() and not current.startswith((" ", "\\t")):
                    break
                body.append(current)
                index += 1
            source = textwrap.dedent("".join(body))
            if source.strip():
                blocks.append((start + 1, source))
            continue
        index += 1

    return blocks


def labels_in(path):
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    return re.findall(r"^label\\s+([A-Za-z_][A-Za-z0-9_]*)\\s*(?:\\([^\\n]*\\))?\\s*:", text, re.M)


def main():
    errors = []
    labels = {}

    for root, _, filenames in os.walk(GAME):
        for filename in sorted(filenames):
            if not filename.endswith(".rpy"):
                continue

            path = os.path.join(root, filename)
            rel = os.path.relpath(path, ROOT)

            for line_number, source in extract_python_blocks(path):
                try:
                    compile(source, rel, "exec")
                except SyntaxError as error:
                    errors.append("%s:%s: Python syntax error: %s" %
                                  (rel, line_number + (error.lineno or 1) - 1, error))

            for label in labels_in(path):
                if label in labels:
                    errors.append("Duplicate label %r in %s and %s" %
                                  (label, labels[label], rel))
                else:
                    labels[label] = rel

    if "start" in labels and labels["start"] == "game/ci_demo.rpy":
        errors.append("The add-on must not define DDLC's start label.")

    required = (
        "ci_monitor_tick",
        "ci_anomaly_menu",
        "ci_event_folder_locked",
        "ci_event_character_removed",
        "ci_event_character_restored",
        "ci_replace_monika",
        "ci_demo_just_monika_replacement",
    )
    for label in required:
        if label not in labels:
            errors.append("Required label/screen declaration missing: %s" % label)

    if errors:
        for error in errors:
            print("ERROR:", error)
        return 1

    print("Static checks passed.")
    print("Ren'Py script labels/screens found:", len(labels))
    print("Python init blocks were compiled successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
