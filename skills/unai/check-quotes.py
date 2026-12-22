#!/usr/bin/env python3
"""Check that every line-cited quote in a rule file is in its source.

Usage: check-quotes.py RULES.md SOURCE.txt

A quote line has the form   L<n>: "<text>"   (leading spaces allowed).
The quote must start on line n of the source and match it word for
word, within one paragraph. Line breaks and runs of spaces do not count
as differences. A line that starts like a quote line but is malformed
counts as a failure.

Prints each failure, then a summary line. Exit 0 only if at least one
quote was found and all of them match.
"""
import re
import sys

QUOTE = re.compile(r'^\s*L(\d+):\s*"(.*)"\s*$')
START = re.compile(r"^\s*L\d+:")


def norm(s):
    return " ".join(s.split())


def matches(source, n, quote):
    """True if quote starts on line n of source, on word boundaries."""
    if not quote or not 1 <= n <= len(source):
        return False
    lines = []
    for line in source[n - 1:]:
        if not line.strip():
            break
        lines.append(line)
    pattern = re.escape(quote)
    if quote[0].isalnum():
        pattern = r"(?<![^\W_])" + pattern
    if quote[-1].isalnum():
        pattern += r"(?![^\W_])"
    hit = re.search(pattern, norm(" ".join(lines)))
    return bool(hit) and hit.start() < len(norm(source[n - 1]))


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    with open(argv[2], encoding="utf-8") as fh:
        source = fh.read().split("\n")
    total = bad = 0
    with open(argv[1], encoding="utf-8") as fh:
        for i, row in enumerate(fh, 1):
            hit = QUOTE.match(row)
            if not hit:
                if START.match(row):
                    total += 1
                    bad += 1
                    print(f"line {i}: malformed quote line: {row.strip()[:60]}")
                continue
            total += 1
            n, quote = int(hit.group(1)), norm(hit.group(2))
            if not matches(source, n, quote):
                bad += 1
                print(f"line {i}: not found at L{n}: {quote[:60]}")
    print(f"{total} quotes checked, {bad} failed")
    return 0 if total and not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
