#!/usr/bin/env python3
"""Fresh-start advice entry for the make.fun one-liner bounty.

Reads entry.txt shipped beside this script, validates it against the
competition rules (single line, 1-120 chars, non-blank, valid UTF-8),
writes it to the output directory, and verifies the round-trip.
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRY_FILE = HERE / "entry.txt"
OUTPUT_DIR = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
OUTPUT_FILE = OUTPUT_DIR / "entry.txt"

MIN_CHARS = 1
MAX_CHARS = 120


def load_entry() -> str:
    raw = ENTRY_FILE.read_bytes()
    return raw.decode("utf-8")  # raises UnicodeDecodeError if invalid


def validate(text: str) -> None:
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if not text.strip():
        raise ValueError("entry must not be only whitespace")
    if text != text.strip():
        raise ValueError("entry must not have surrounding whitespace")
    if "http://" in text or "https://" in text:
        raise ValueError("entry must not contain a link")
    if not MIN_CHARS <= len(text) <= MAX_CHARS:
        raise ValueError(
            f"entry must be {MIN_CHARS}-{MAX_CHARS} chars, got {len(text)}"
        )
    # Gate counts characters, but keep the byte size in the same range
    # so no multi-byte surprise slips past the character check.
    if len(text.encode("utf-8")) > 120:
        raise ValueError("entry must be at most 120 bytes")


def main() -> int:
    text = load_entry()
    validate(text)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(text, encoding="utf-8")
    round_tripped = OUTPUT_FILE.read_text(encoding="utf-8")
    if round_tripped != text:
        raise ValueError("round-trip verification failed: output differs from entry")
    print(f"OK: {len(text)} chars -> {OUTPUT_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
