#!/usr/bin/env python3
"""Validate a one-line advice entry and publish it for grading.

The entry lives in entry.txt next to this script. This program reads it,
runs every gate check the competition requires (plus a few extra sanity
checks of our own), and copies the exact text to
$MAKEFUN_OUTPUT_DIR/entry.txt. It then reads the copy back and confirms
the round trip is byte-for-byte identical, so what the judge sees is
exactly what we wrote.

Usage:
    MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py [--verbose]

Exit code 0 means the entry passed every check and was published.
Any failure prints which check failed and exits non-zero.
"""

import argparse
import os
import sys
from pathlib import Path

# Gate limits from the competition rules: one line, 1-120 characters,
# no more than 120 bytes of UTF-8.
MAX_CHARS = 120
MAX_BYTES = 120

# A line counts as containing a link if it holds one of these markers.
LINK_MARKERS = ("http://", "https://", "www.")

# Characters that must never appear inside the advice itself.
FORBIDDEN_CONTROL = set(range(0x00, 0x20)) | {0x7F}


class CheckFailure(Exception):
    """Raised when a single gate check fails, carrying its message."""


def load_line() -> str:
    """Read entry.txt beside this script and return its raw text."""
    source = Path(__file__).resolve().parent / "entry.txt"
    return source.read_text(encoding="utf-8")


def count_chars(text: str) -> int:
    """Number of Unicode characters in the line."""
    return len(text)


def count_bytes(text: str) -> int:
    """Number of bytes the line takes as UTF-8."""
    return len(text.encode("utf-8"))


def check_not_blank(text: str) -> str:
    """The line must hold at least one non-space character."""
    if not text.strip():
        raise CheckFailure("line is empty or only whitespace")
    return f"{count_chars(text.strip())} visible characters"


def check_one_line(text: str) -> str:
    """The entry must be exactly one line: no newline inside it."""
    if "\n" in text or "\r" in text:
        raise CheckFailure("line contains a newline character")
    return "single line"


def check_no_control_chars(text: str) -> str:
    """Reject invisible control characters (tabs, escapes, etc.)."""
    bad = sorted({ch for ch in text if ord(ch) in FORBIDDEN_CONTROL})
    if bad:
        raise CheckFailure(
            "control characters present: "
            + ", ".join(f"U+{ord(ch):04X}" for ch in bad)
        )
    return "no control characters"


def check_no_edge_space(text: str) -> str:
    """No leading or trailing whitespace is allowed."""
    if text != text.strip():
        raise CheckFailure("leading or trailing whitespace found")
    return "no surrounding whitespace"


def check_no_link(text: str) -> str:
    """The advice must not contain a URL or web address."""
    lowered = text.lower()
    for marker in LINK_MARKERS:
        if marker in lowered:
            raise CheckFailure(f"looks like a link ({marker!r} found)")
    return "no link"


def check_char_budget(text: str) -> str:
    """The line must be between 1 and 120 characters long."""
    n = count_chars(text)
    if n < 1 or n > MAX_CHARS:
        raise CheckFailure(f"{n} characters, outside 1-{MAX_CHARS}")
    return f"{n} characters (limit {MAX_CHARS})"


def check_byte_budget(text: str) -> str:
    """The line must fit in 120 bytes of UTF-8."""
    n = count_bytes(text)
    if n > MAX_BYTES:
        raise CheckFailure(f"{n} bytes, over the {MAX_BYTES} limit")
    return f"{n} bytes (limit {MAX_BYTES})"


def check_ends_with_period(text: str) -> str:
    """Advice reads as one finished sentence: it ends with a full stop."""
    if not text.endswith("."):
        raise CheckFailure("line does not end with a period")
    return "ends with a period"


def check_no_double_space(text: str) -> str:
    """No accidental double spaces: the sentence is cleanly typed."""
    if "  " in text:
        raise CheckFailure("double space found inside the line")
    return "single spaces throughout"


# Every check, in the order it runs. Each entry pairs a display name
# with the function that performs it.
CHECKS = [
    ("not-blank", check_not_blank),
    ("single-line", check_one_line),
    ("no-control-chars", check_no_control_chars),
    ("no-edge-space", check_no_edge_space),
    ("no-link", check_no_link),
    ("char-budget", check_char_budget),
    ("byte-budget", check_byte_budget),
    ("ends-with-period", check_ends_with_period),
    ("no-double-space", check_no_double_space),
]


def run_all_checks(text: str, verbose: bool) -> None:
    """Run every check; stop at the first failure with a clear message."""
    passed = 0
    for name, fn in CHECKS:
        try:
            detail = fn(text)
        except CheckFailure as exc:
            print(f"FAIL [{name}]: {exc}", file=sys.stderr)
            raise SystemExit(1)
        passed += 1
        if verbose:
            print(f"  ok [{name}]: {detail}")
    if verbose:
        print(f"all {passed}/{len(CHECKS)} checks passed")


def publish(text: str) -> Path:
    """Write the line to the output directory and verify the round trip."""
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.txt"
    target.write_text(text, encoding="utf-8")
    round_tripped = target.read_text(encoding="utf-8")
    if round_tripped != text:
        print("FAIL: round-trip mismatch, output differs from entry.txt",
              file=sys.stderr)
        raise SystemExit(1)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate the one-line advice entry and publish it.")
    parser.add_argument("--verbose", action="store_true",
                        help="print each check as it passes")
    args = parser.parse_args()

    text = load_line()
    if args.verbose:
        print(f"entry.txt: {count_chars(text)} chars, "
              f"{count_bytes(text)} bytes")
    run_all_checks(text, args.verbose)
    target = publish(text)
    print(f"OK: {count_chars(text)} chars, {count_bytes(text)} bytes "
          f"-> {target}")


if __name__ == "__main__":
    main()
