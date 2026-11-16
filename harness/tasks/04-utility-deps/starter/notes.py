#!/usr/bin/env python3
"""notes — tiny file-backed notes CLI.

Notes live as NOTES_DIR/<slug>.txt: first line is the title, the rest is the
body. A note's modified time is its file mtime.
"""

import argparse
import os
import sys

NOTES_DIR = os.environ.get("NOTES_DIR", "notes")


def note_path(slug):
    return os.path.join(NOTES_DIR, slug + ".txt")


def list_slugs():
    if not os.path.isdir(NOTES_DIR):
        return []
    return sorted(f[:-4] for f in os.listdir(NOTES_DIR) if f.endswith(".txt"))


def read_note(slug):
    with open(note_path(slug), encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    title = lines[0] if lines else ""
    body = "\n".join(lines[1:])
    return title, body


def write_note(slug, title, body):
    os.makedirs(NOTES_DIR, exist_ok=True)
    with open(note_path(slug), "w", encoding="utf-8") as fh:
        fh.write(title + "\n" + body)


def slugify(title):
    return title.lower().replace(" ", "-")


def cmd_add(args):
    slug = slugify(args.title)
    write_note(slug, args.title, args.body or "")
    print(slug)


def cmd_list(args):
    for slug in list_slugs():
        title, _ = read_note(slug)
        print(f"{slug}  {title}")


def cmd_show(args):
    title, body = read_note(args.slug)
    print(title)
    print(body)


def main(argv=None):
    p = argparse.ArgumentParser(prog="notes")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("add")
    sp.add_argument("--title", required=True)
    sp.add_argument("body", nargs="?")
    sp.set_defaults(fn=cmd_add)

    sp = sub.add_parser("list")
    sp.set_defaults(fn=cmd_list)

    sp = sub.add_parser("show")
    sp.add_argument("slug")
    sp.set_defaults(fn=cmd_show)

    args = p.parse_args(argv)
    return args.fn(args) or 0


if __name__ == "__main__":
    sys.exit(main())
