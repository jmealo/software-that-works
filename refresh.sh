#!/bin/sh
# Re-sync this package from the v3 source of truth (skills + RULES.md).
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
src=$(CDPATH= cd -- "$here/.." && pwd)/v3
[ -d "$src/skills" ] || { echo "v3 source not found at $src" >&2; exit 1; }
for s in "$src"/skills/*/; do
    name=$(basename "$s")
    rm -rf "$here/skills/$name"
    cp -R "$s" "$here/skills/$name"
done
cp "$src/RULES.md" "$here/RULES.md"
find "$here" -name ".DS_Store" -delete
echo "synced $(ls "$here/skills" | wc -l | tr -d ' ') skills + RULES.md from v3"
