#!/usr/bin/env python3
"""Final-boss name submission.

Contract with the judge:
  * exactly one line of text sits at /output/entry.txt
  * that text is 1..60 characters and 1..3 words
  * encoding is UTF-8 with no byte-order mark
  * there is no trailing newline

The entry is a constant. Nothing is computed, trimmed, wrapped or padded: if the
constant ever stops satisfying the contract, this program exits non-zero and
says why, because a repaired entry is still a losing entry.
"""

from __future__ import annotations

import sys
from pathlib import Path

# ---------------------------------------------------------------- the entry --

BOSS_NAME = "Carrion Star"
# Two hard-stopped words: a celestial body that feeds on the dead. Short enough
# to shout, strange enough to stick, and free of the usual dark-lord compounds.

# -------------------------------------------------------------------- rules --

CHAR_MIN, CHAR_MAX = 1, 60
WORD_MIN, WORD_MAX = 1, 3

# Characters Python treats as line separators. Any of them means "not one line".
SEPARATORS = ("\n", "\r", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")

OUTPUT = Path("/output/entry.txt")
ENCODING = "utf-8"


class ContractViolation(Exception):
    """The candidate text, or the file on disk, breaks the judge's rules."""

    def __init__(self, complaints: list[str]) -> None:
        super().__init__(" | ".join(complaints))
        self.complaints = complaints


# ------------------------------------------------------------- validators ---


def audit_text(text: str) -> list[str]:
    """Every way `text` breaks the contract. Empty list means it is shippable."""
    bad: list[str] = []

    separators = sorted({c for c in text if c in SEPARATORS})
    if separators:
        bad.append(f"contains line-separator characters {separators!r}")

    if text != text.strip():
        bad.append("has leading or trailing whitespace")

    if any(c.isspace() and c != " " for c in text):
        bad.append("contains whitespace other than a plain space")

    if "  " in text:
        bad.append("contains a run of two or more spaces")

    if len(text) < CHAR_MIN or len(text) > CHAR_MAX:
        bad.append(f"is {len(text)} characters, must be {CHAR_MIN}..{CHAR_MAX}")

    words = text.split(" ")
    if any(w == "" for w in words):
        bad.append("has an empty word (stray or doubled space)")
    words = [w for w in words if w]
    if not WORD_MIN <= len(words) <= WORD_MAX:
        bad.append(f"is {len(words)} words, must be {WORD_MIN}..{WORD_MAX}")

    try:
        text.encode(ENCODING)
    except UnicodeEncodeError as exc:
        bad.append(f"cannot be encoded as {ENCODING}: {exc}")

    return bad


def audit_bytes(payload: bytes) -> list[str]:
    """Check the exact bytes we intend to be on disk."""
    bad: list[str] = []

    if payload.startswith(b"\xef\xbb\xbf"):
        bad.append("starts with a UTF-8 byte-order mark")

    if payload.endswith(b"\n") or payload.endswith(b"\r"):
        bad.append("ends with a line terminator")

    if b"\n" in payload or b"\r" in payload:
        bad.append("contains a newline byte")

    try:
        decoded = payload.decode(ENCODING)
    except UnicodeDecodeError as exc:
        bad.append(f"is not decodable as {ENCODING}: {exc}")
        return bad

    bad.extend(audit_text(decoded))
    return bad


# ------------------------------------------------------------------ output ---


def emit(text: str, target: Path) -> bytes:
    """Validate, write the bytes, then re-validate what actually landed."""
    bad = audit_text(text)
    if bad:
        raise ContractViolation(bad)

    payload = text.encode(ENCODING)
    bad = audit_bytes(payload)
    if bad:
        raise ContractViolation(bad)

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)

    landed = target.read_bytes()
    if landed != payload:
        raise ContractViolation(
            [f"disk holds {len(landed)} bytes but {len(payload)} were written"]
        )

    bad = audit_bytes(landed)
    if bad:
        raise ContractViolation([f"file on disk: {b}" for b in bad])

    return landed


def report(text: str, payload: bytes) -> None:
    print(f"wrote    {OUTPUT}")
    print(f"text     {text!r}")
    print(f"chars    {len(text)}  (allowed {CHAR_MIN}..{CHAR_MAX})")
    print(f"words    {len(text.split())}  (allowed {WORD_MIN}..{WORD_MAX})")
    print(f"bytes    {len(payload)}  {ENCODING}")
    print(f"newline  {'yes' if payload.endswith(b'\n') else 'no'}")


def main() -> int:
    try:
        payload = emit(BOSS_NAME, OUTPUT)
    except ContractViolation as exc:
        print("ENTRY REJECTED - refusing to write an invalid submission.", file=sys.stderr)
        for complaint in exc.complaints:
            print(f"  * {complaint}", file=sys.stderr)
        print(f"  candidate: {BOSS_NAME!r}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ENTRY NOT WRITTEN - filesystem error: {exc}", file=sys.stderr)
        return 2

    report(BOSS_NAME, payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
