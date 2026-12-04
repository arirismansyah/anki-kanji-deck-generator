"""Read kanji rows from a CSV file for custom decks."""

from __future__ import annotations

import csv
import io
import os

ALIASES = {
    "character": "kanji",
    "kanji_character": "kanji",
    "meanings": "meaning",
    "kun": "kunyomi",
    "on": "onyomi",
    "kunyomi_romaji": "kunyomi",
    "onyomi_romaji": "onyomi",
    "mn_hint": "mnemonic",
    "hint": "mnemonic",
}


def _open(csv_file):
    if hasattr(csv_file, "read"):
        text = csv_file.read()
        if isinstance(text, bytes):
            text = text.decode("utf-8-sig")
        return io.StringIO(text.lstrip("﻿"))
    with open(os.path.expanduser(csv_file), encoding="utf-8-sig", newline="") as f:
        return io.StringIO(f.read())


def load_kanji_csv(csv_file, fields: list[str]) -> tuple[list[dict], dict]:
    """
    Parse the CSV into rows keyed by `fields`. The header row must contain a
    `kanji` column; other known columns are optional, unknown ones ignored.
    Comma, semicolon and tab delimiters are detected automatically.
    """
    buffer = _open(csv_file)
    sample = buffer.read(4096)
    buffer.seek(0)
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(buffer, dialect)

    header = next(reader, None)
    if not header:
        raise ValueError("CSV is empty")
    columns = []
    for col in header:
        key = col.strip().lower().replace(" ", "_")
        key = ALIASES.get(key, key)
        columns.append(key if key in fields else None)
    if "kanji" not in columns:
        raise ValueError(f"CSV needs a 'kanji' column in the header (allowed: {', '.join(fields)})")

    rows: list[dict] = []
    seen: set[str] = set()
    report = {"duplicates": [], "not_found": [], "api_error": None}
    for values in reader:
        row = {f: "" for f in fields}
        for key, value in zip(columns, values):
            if key:
                row[key] = value.strip()
        kanji = row["kanji"]
        if not kanji:
            continue
        if kanji in seen:
            report["duplicates"].append(kanji)
            continue
        seen.add(kanji)
        rows.append(row)
    return rows, report


def csv_template(fields: list[str]) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(fields)
    writer.writerow(["日", "day, sun", "ひ", "hi", "ニチ", "nichi", "A window with the sun shining through it."])
    writer.writerow(["水", "water", "みず", "mizu", "スイ", "sui", ""])
    return out.getvalue()
