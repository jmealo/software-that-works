#!/usr/bin/env python3
"""notes — tiny file-backed notes CLI (stdlib only).

Notes live as NOTES_DIR/<slug>.txt: first line is the title, the rest is the
body. A note's modified time is its file mtime.
"""

import argparse
import csv
import datetime as dt
import os
import re
import sys
import unicodedata

NOTES_DIR = os.environ.get("NOTES_DIR", "notes")

_UNITS = {"m": 60, "h": 3600, "d": 86400, "w": 604800}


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
    ascii_text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if not slug:
        slug = "note"
    return slug[:60].rstrip("-") or "note"


def unique_slug(slug):
    if not os.path.exists(note_path(slug)):
        return slug
    n = 2
    while os.path.exists(note_path(f"{slug}-{n}")):
        n += 1
    return f"{slug}-{n}"


def relative_age(mtime, now=None):
    delta = (now or dt.datetime.now().timestamp()) - mtime
    if delta < 10:
        return "just now"
    def phrase(n, unit):
        return f"{n} {unit}{'s' if n != 1 else ''} ago"
    if delta < 60:
        return phrase(int(delta), "second")
    if delta < 3600:
        return phrase(int(delta // 60), "minute")
    if delta < 86400:
        return phrase(int(delta // 3600), "hour")
    if delta < 7 * 86400:
        return phrase(int(delta // 86400), "day")
    if delta < 30 * 86400:
        return phrase(int(delta // 604800), "week")
    return dt.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d")


def parse_duration(text):
    m = re.fullmatch(r"(\d+)([mhdw])", text.strip())
    if not m:
        raise ValueError(f"invalid duration {text!r}: use e.g. 90m, 3d, 2w")
    return int(m.group(1)) * _UNITS[m.group(2)]


def cmd_add(args):
    slug = unique_slug(slugify(args.title))
    write_note(slug, args.title, args.body or "")
    print(slug)


def cmd_list(args):
    cutoff = None
    if args.since:
        try:
            cutoff = dt.datetime.now().timestamp() - parse_duration(args.since)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
    for slug in list_slugs():
        title, _ = read_note(slug)
        mtime = os.path.getmtime(note_path(slug))
        if cutoff is not None and mtime < cutoff:
            continue
        print(f"{slug}  {title}  {relative_age(mtime)}")


def cmd_show(args):
    title, body = read_note(args.slug)
    print(title)
    print(body)


def cmd_export(args):
    slugs = args.ids if args.ids else list_slugs()
    with open(args.output, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["id", "title", "modified", "body"])
        for slug in slugs:
            title, body = read_note(slug)
            modified = dt.datetime.fromtimestamp(
                os.path.getmtime(note_path(slug))).strftime("%Y-%m-%d %H:%M")
            writer.writerow([slug, title, modified, body])
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="notes")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("add")
    sp.add_argument("--title", required=True)
    sp.add_argument("body", nargs="?")
    sp.set_defaults(fn=cmd_add)

    sp = sub.add_parser("list")
    sp.add_argument("--since")
    sp.set_defaults(fn=cmd_list)

    sp = sub.add_parser("show")
    sp.add_argument("slug")
    sp.set_defaults(fn=cmd_show)

    sp = sub.add_parser("export")
    sp.add_argument("--csv", dest="format_csv", action="store_true", required=True)
    sp.add_argument("-o", "--output", required=True)
    sp.add_argument("--ids", nargs="*")
    sp.set_defaults(fn=cmd_export)

    args = p.parse_args(argv)
    return args.fn(args) or 0


if __name__ == "__main__":
    sys.exit(main())
