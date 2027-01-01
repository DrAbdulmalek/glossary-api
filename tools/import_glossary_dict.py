#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2027 DrAbdulmalek
"""Import a GoldenDict-format dictionary (StarDict / MDX / DSL / BGL) into
glossary-api, producing the exact CSV schema the `/api/merge` endpoint
accepts (english, arabic, definition_en, definition_ar, category, source,
term_type, confidence, notes).

pyglossary is GPL-3.0 — it is invoked here as an EXTERNAL CLI tool via
subprocess and is never imported, keeping this repository MIT-clean.

Usage:
    python3 tools/import_glossary_dict.py dict.mdx --direction en2ar -o out.csv
    # then upload out.csv through the web GUI upload zone, or:
    # curl -F "file=@out.csv" http://localhost:7860/api/merge

Requires: pip install pyglossary   (installed separately, runs as a tool)
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import subprocess
import sys
import tempfile

COLUMNS = [
    "english", "arabic", "definition_en", "definition_ar",
    "category", "source", "term_type", "confidence", "notes",
]

TAG_RE = re.compile(r"<[^>]+>")
ENTRY_SEP = "|"  # pyglossary Tabfile packs alternates with \n; we normalise


def strip_html(text: str) -> str:
    """Light HTML cleanup for definitions stored into CSV columns."""
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def run_pyglossary(input_path: str, tsv_path: str) -> None:
    """Convert any supported dictionary to Tabfile (.tsv = word<TAB>definition).

    pyglossary detects formats from file extensions; errors surface verbatim.
    """
    result = subprocess.run(
        ["pyglossary", input_path, tsv_path],
        capture_output=True, text=True, timeout=3600,
    )
    if result.returncode != 0:
        sys.stderr.write(result.stderr or "pyglossary failed\n")
        sys.stderr.write(
            "\nhint: install the converter with:  pip install pyglossary\n"
            "      (it runs as an external GPL tool; this repo stays MIT)\n"
        )
        sys.exit(result.returncode)


def build_csv(tsv_path: str, output_path: str, direction: str,
              source_name: str, category: str) -> tuple[int, int]:
    """Map Tabfile rows to glossary-api columns and write the merge CSV."""
    added = skipped = 0
    with open(tsv_path, "r", encoding="utf-8", errors="replace") as fin, \
         open(output_path, "w", encoding="utf-8", newline="") as fout:
        writer = csv.DictWriter(fout, fieldnames=COLUMNS)
        writer.writeheader()
        for line in fin:
            line = line.rstrip("\n")
            if "\t" not in line:
                skipped += 1
                continue
            word, definition = line.split("\t", 1)
            word = word.strip()
            definition = strip_html(definition)
            if not word or not definition:
                skipped += 1
                continue
            alternates = [a.strip() for a in definition.split("\n") if a.strip()]
            primary = alternates[0] if alternates else definition
            rest = ENTRY_SEP.join(alternates[1:]) or primary

            row = {c: "" for c in COLUMNS}
            row.update({
                "category": category,
                "source": source_name,
                "term_type": "general",
                "confidence": 0.7,
                "notes": f"imported via pyglossary from {os.path.basename(input_path)}",
            })
            if direction == "en2ar":
                row["english"] = word
                row["arabic"] = primary
                row["definition_ar"] = rest
            else:  # ar2en
                row["arabic"] = word
                row["english"] = primary
                row["definition_en"] = rest
            writer.writerow(row)
            added += 1
    return added, skipped


def main() -> int:
    parser = argparse.ArgumentParser(
        description="GoldenDict dictionary -> glossary-api CSV (via external pyglossary)")
    parser.add_argument("input", help="dictionary file (.mdx, .dsl, .ifo/.dict, .bgl, ...)")
    parser.add_argument("--direction", choices=["en2ar", "ar2en"], default="en2ar",
                        help="which side of the dictionary is Arabic (default en2ar)")
    parser.add_argument("-o", "--output", default=None, help="output CSV (default: <input>.glossary.csv)")
    parser.add_argument("--category", default="Dictionary", help="category column value")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        sys.stderr.write(f"input not found: {args.input}\n")
        return 1
    output = args.output or (os.path.splitext(args.input)[0] + ".glossary.csv")
    source_name = os.path.basename(args.input)

    with tempfile.TemporaryDirectory(prefix="glossary-import-") as tmp:
        tsv_path = os.path.join(tmp, "entries.tsv")
        run_pyglossary(args.input, tsv_path)
        added, skipped = build_csv(tsv_path, output, args.direction, source_name, args.category)

    print(f"✓ {added} entries -> {output}   (skipped: {skipped})")
    print("next: upload the CSV through the glossary-api web GUI, or:")
    print(f"  curl -F 'file=@{output}' http://localhost:7860/api/merge")
    return 0


if __name__ == "__main__":
    sys.exit(main())
