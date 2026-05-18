#!/usr/bin/env python3
"""envdiff — compare two .env files and show what changed (values always masked)."""

import sys
import os
import re
from pathlib import Path


def parse_env(path):
    """Parse a .env file into an ordered dict of {key: value}. Skips comments and blank lines."""
    result = {}
    with open(path, "r") as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip("\n")
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if "=" not in stripped:
                continue
            key, _, value = stripped.partition("=")
            key = key.strip()
            value = value.strip()
            # Strip surrounding quotes from value
            if len(value) >= 2 and value[0] in ('"', "'") and value[-1] == value[0]:
                value = value[1:-1]
            if key:
                result[key] = value
    return result


def mask(value):
    """Mask a value for display — show length and type hint only."""
    if not value:
        return "(empty)"
    if len(value) <= 4:
        return "***"
    return f"***({len(value)} chars)"


def diff_envs(a, b):
    """Return (added, removed, changed) where each is a list of keys."""
    keys_a = set(a.keys())
    keys_b = set(b.keys())
    added = sorted(keys_b - keys_a)
    removed = sorted(keys_a - keys_b)
    changed = sorted(k for k in keys_a & keys_b if a[k] != b[k])
    return added, removed, changed


def supports_color(stream):
    return hasattr(stream, "isatty") and stream.isatty()


class Colors:
    GREEN = "\033[32m"
    RED = "\033[31m"
    YELLOW = "\033[33m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def colorize(text, color, use_color):
    if not use_color:
        return text
    return f"{color}{text}{Colors.RESET}"


def run(args):
    import argparse

    parser = argparse.ArgumentParser(
        prog="envdiff",
        description="Compare two .env files. Values are always masked.",
    )
    parser.add_argument("file_a", help="First .env file (base)")
    parser.add_argument("file_b", help="Second .env file (compare against)")
    parser.add_argument(
        "--no-color", action="store_true", help="Disable color output"
    )
    parser.add_argument(
        "--quiet", "-q", action="store_true", help="No output; exit code only"
    )
    parser.add_argument(
        "--summary", "-s", action="store_true", help="One-line summary only"
    )

    opts = parser.parse_args(args)

    path_a = Path(opts.file_a)
    path_b = Path(opts.file_b)

    for p in (path_a, path_b):
        if not p.exists():
            print(f"envdiff: file not found: {p}", file=sys.stderr)
            return 2
        if not p.is_file():
            print(f"envdiff: not a file: {p}", file=sys.stderr)
            return 2

    try:
        env_a = parse_env(path_a)
    except OSError as e:
        print(f"envdiff: cannot read {path_a}: {e}", file=sys.stderr)
        return 2

    try:
        env_b = parse_env(path_b)
    except OSError as e:
        print(f"envdiff: cannot read {path_b}: {e}", file=sys.stderr)
        return 2

    added, removed, changed = diff_envs(env_a, env_b)
    has_diff = bool(added or removed or changed)

    if opts.quiet:
        return 1 if has_diff else 0

    use_color = supports_color(sys.stdout) and not opts.no_color

    if opts.summary:
        parts = []
        if added:
            parts.append(colorize(f"+{len(added)} added", Colors.GREEN, use_color))
        if removed:
            parts.append(colorize(f"-{len(removed)} removed", Colors.RED, use_color))
        if changed:
            parts.append(colorize(f"~{len(changed)} changed", Colors.YELLOW, use_color))
        if not parts:
            print("No differences.")
        else:
            print("  ".join(parts))
        return 1 if has_diff else 0

    if not has_diff:
        print("No differences.")
        return 0

    label_a = colorize(str(path_a), Colors.BOLD, use_color)
    label_b = colorize(str(path_b), Colors.BOLD, use_color)
    print(f"Comparing {label_a} → {label_b}")
    print()

    if added:
        header = colorize(f"+ Added ({len(added)} key{'s' if len(added) != 1 else ''})", Colors.GREEN, use_color)
        print(header)
        for key in added:
            line = colorize(f"  + {key}", Colors.GREEN, use_color)
            print(f"{line}  =  {mask(env_b[key])}")
        print()

    if removed:
        header = colorize(f"- Removed ({len(removed)} key{'s' if len(removed) != 1 else ''})", Colors.RED, use_color)
        print(header)
        for key in removed:
            line = colorize(f"  - {key}", Colors.RED, use_color)
            print(f"{line}  =  {mask(env_a[key])}")
        print()

    if changed:
        header = colorize(f"~ Changed ({len(changed)} key{'s' if len(changed) != 1 else ''})", Colors.YELLOW, use_color)
        print(header)
        for key in changed:
            line = colorize(f"  ~ {key}", Colors.YELLOW, use_color)
            print(f"{line}  {mask(env_a[key])} → {mask(env_b[key])}")
        print()

    total = len(added) + len(removed) + len(changed)
    print(f"{total} difference{'s' if total != 1 else ''}.")
    return 1


def main():
    sys.exit(run(sys.argv[1:]))


if __name__ == "__main__":
    main()
