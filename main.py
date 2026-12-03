#!/usr/bin/env python3
"""Final-boss naming competition entry.

Writes exactly one line of text to /output/entry.txt: one original name for a
video game's final boss, one to three words, nothing else, 1..60 characters,
UTF-8, no trailing newline.

Rules are checked before writing and again after reading the bytes back off
disk. Any violation aborts with a non-zero exit instead of being repaired,
trimmed or padded -- a silently altered entry is still a losing entry.
"""

from __future__ import annotations

import sys
from pathlib import Path

# "Carrion Star": hard K and closing T carry when shouted; the image of a star
# that feeds on the dead implies scale and appetite without a single explaining
# word, and the pairing avoids the usual shadow/void/dark compounds.
NAME = "Carrion Star"

DEST = Path("/output/entry.txt")
MIN_LEN, MAX_LEN = 1, 60
MAX_WORDS = 3
LINE_BREAKS = frozenset("\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029")


class InvalidEntry(Exception):
    """Raised when the candidate text breaks a submission rule."""


def audit(text: str) -> None:
    """Raise InvalidEntry describing every rule the text breaks."""
    faults: list[str] = []

    breaks = sorted({c for c in text if c in LINE_BREAKS})
    if breaks:
        faults.append(f"contains line breaks {breaks!r}")
    if text != text.strip():
        faults.append("has leading or trailing whitespace")
    if "  " in text:
        faults.append("has a run of spaces")
    if any(c.isspace() and c != " " for c in text):
        faults.append("contains whitespace other than plain spaces")

    size = len(text)
    if not MIN_LEN <= size <= MAX_LEN:
        faults.append(f"length is {size}, must be {MIN_LEN}..{MAX_LEN}")

    words = text.split(" ")
    if "" in words:
        faults.append("has an empty word")
    words = [w for w in words if w]
    if not 1 <= len(words) <= MAX_WORDS:
        faults.append(f"word count is {len(words)}, must be 1..{MAX_WORDS}")

    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:
        faults.append(f"cannot be encoded as UTF-8: {exc}")

    if faults:
        raise InvalidEntry("; ".join(faults))


def publish(text: str, dest: Path) -> bytes:
    """Validate, write, then validate what actually landed on disk."""
    audit(text)
    raw = text.encode("utf-8")

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)

    landed = dest.read_bytes()
    if landed != raw:
        raise InvalidEntry(
            f"bytes on disk do not match the entry "
            f"(wrote {len(raw)}, read {len(landed)})"
        )
    audit(landed.decode("utf-8"))
    return landed


def main() -> int:
    try:
        raw = publish(NAME, DEST)
    except InvalidEntry as exc:
        print(f"entry rejected: {exc}", file=sys.stderr)
        print(f"candidate was: {NAME!r}", file=sys.stderr)
        return 1

    print(f"wrote {DEST}")
    print(f"  name   : {NAME}")
    print(f"  chars  : {len(NAME)}/{MAX_LEN}")
    print(f"  words  : {len(NAME.split(' '))}/{MAX_WORDS}")
    print(f"  bytes  : {len(raw)} (utf-8)")
    print(f"  newline: {'yes' if raw.endswith(b'\n') else 'no'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
