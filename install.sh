#!/bin/sh
# stw-skills installer - installs the STW-7 skill set into every coding
# assistant's skill directory it can find (Claude Code, Codex, Cursor,
# OpenCode, Gemini CLI, ZCode, and anything using the ~/.agents convention).
#
# Usage:
#   ./install.sh                # install into all detected tools (user-level)
#   ./install.sh --instructions # also add a "load the skills" block to each
#                               # tool's global instruction file (CLAUDE.md,
#                               # AGENTS.md, GEMINI.md) - this is what makes
#                               # skill loading near-guaranteed
#   ./install.sh --list         # show detected targets, install nothing
#   ./install.sh --tool claude  # only one tool (repeatable: --tool codex ...)
#   ./install.sh --project DIR  # project-level install (DIR/.claude/skills,
#                               # DIR/.agents/skills, DIR/.zcode/skills; with
#                               # --instructions also DIR/AGENTS.md, CLAUDE.md,
#                               # .cursor/rules/stw7.mdc)
#   ./install.sh --dir PATH     # install into an arbitrary skills directory
#   ./install.sh --dry-run      # show what would happen
#   ./install.sh --force        # overwrite existing (differing) copies
#   ./install.sh --uninstall    # remove STW-7 skills and instruction blocks
#
# Zero dependencies, POSIX sh. Idempotent: identical copies are skipped.

set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SKILLS_SRC="$SCRIPT_DIR/skills"
SKILLS="unrepresentable-states single-authority-state bound-amplifiers dependency-cost test-what-you-ship worst-case-interleaving reliability-review"

TOOLS=""
WANT_TOOLS=""
PROJECT_DIR=""
EXTRA_DIR=""
DRY_RUN=0
FORCE=0
UNINSTALL=0
INSTRUCTIONS=0

# tool_name:target_dir pairs (user-level). A target is used only when its
# parent agent directory already exists, so we never litter new dotdirs.
ALL_TARGETS="claude:$HOME/.claude/skills
agents:$HOME/.agents/skills
codex:$HOME/.codex/skills
cursor:$HOME/.cursor/skills
zcode:$HOME/.zcode/skills
gemini:$HOME/.gemini/skills
opencode:$HOME/.config/opencode/skills"

usage() { sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

# Instruction-file block ------------------------------------------------------
# Skills load when an agent judges their descriptions relevant - best effort.
# Instruction files (CLAUDE.md / AGENTS.md / GEMINI.md / .cursor rules) are
# loaded into EVERY session unconditionally, so a pointer here is what makes
# skill loading near-guaranteed. The block is marked and idempotent.

INSTR_BEGIN='<!-- BEGIN stw-skills (managed by stw-skills/install.sh; safe to delete) -->'
INSTR_END='<!-- END stw-skills -->'
INSTR_BODY='## STW-7 reliability skills

Before writing or reviewing code, read the matching installed skill (each is
one short file) and follow it:
unrepresentable-states (data models, validation), single-authority-state
(caches, sync, copies of data), bound-amplifiers (retries, queues, fan-out,
polling, timeouts), dependency-cost (adding or updating packages),
test-what-you-ship (tests and testability), worst-case-interleaving
(concurrency, message handling), reliability-review (reviewing any diff).
If none matches, proceed without them.'

# tool:instruction-file pairs (global). Used only when the agent dir exists.
INSTR_TARGETS="claude:$HOME/.claude/CLAUDE.md
codex:$HOME/.codex/AGENTS.md
agents:$HOME/.agents/AGENTS.md
cursor:$HOME/.cursor/AGENTS.md
zcode:$HOME/.zcode/AGENTS.md
gemini:$HOME/.gemini/GEMINI.md
opencode:$HOME/.config/opencode/AGENTS.md"

add_block() { # $1 file
    if grep -q 'BEGIN stw-skills' "$1" 2>/dev/null; then
        echo "  up-to-date   $1"
        return
    fi
    if [ "$DRY_RUN" = 1 ]; then
        echo "  would add block to $1"
        return
    fi
    mkdir -p "$(dirname "$1")"
    printf '\n%s\n%s\n%s\n' "$INSTR_BEGIN" "$INSTR_BODY" "$INSTR_END" >> "$1"
    echo "  added block  $1"
}

remove_block() { # $1 file
    if [ ! -f "$1" ] || ! grep -q 'BEGIN stw-skills' "$1" 2>/dev/null; then
        return
    fi
    if [ "$DRY_RUN" = 1 ]; then
        echo "  would remove block from $1"
        return
    fi
    sed -i.bak '/BEGIN stw-skills/,/END stw-skills/d' "$1" && rm -f "$1.bak"
    printf '%s\n' "$(cat "$1")" > "$1"
    echo "  removed block from $1"
}

do_instructions() {
    echo "[instructions]"
    if [ -n "$PROJECT_DIR" ]; then
        if [ "$UNINSTALL" = 1 ]; then
            remove_block "$PROJECT_DIR/AGENTS.md"
            remove_block "$PROJECT_DIR/CLAUDE.md"
            remove_block "$PROJECT_DIR/.cursor/rules/stw7.mdc"
        else
            add_block "$PROJECT_DIR/AGENTS.md"
            add_block "$PROJECT_DIR/CLAUDE.md"
            if [ "$DRY_RUN" = 1 ]; then
                echo "  would add rule  $PROJECT_DIR/.cursor/rules/stw7.mdc"
            else
                mkdir -p "$PROJECT_DIR/.cursor/rules"
                printf -- '---\ndescription: STW-7 reliability skills\nalwaysApply: true\n---\n%s\n' "$INSTR_BODY" > "$PROJECT_DIR/.cursor/rules/stw7.mdc"
                echo "  added rule    $PROJECT_DIR/.cursor/rules/stw7.mdc"
            fi
        fi
        return
    fi
    IFS='
'
    for line in $INSTR_TARGETS; do
        [ -n "$line" ] || continue
        file=${line#*:}
        if [ -d "$(dirname "$file")" ]; then
            if [ "$UNINSTALL" = 1 ]; then
                remove_block "$file"
            else
                add_block "$file"
            fi
        fi
    done
    unset IFS
}

while [ $# -gt 0 ]; do
    case "$1" in
        --list) TOOLS=skip; shift ;;
        --tool) WANT_TOOLS="$WANT_TOOLS $2"; shift 2 ;;
        --project) PROJECT_DIR=$2; shift 2 ;;
        --dir) EXTRA_DIR=$2; shift 2 ;;
        --dry-run) DRY_RUN=1; shift ;;
        --force) FORCE=1; shift ;;
        --instructions) INSTRUCTIONS=1; shift ;;
        --uninstall) UNINSTALL=1; shift ;;
        -h|--help) usage ;;
        *) echo "unknown option: $1" >&2; usage 1 >&2 ;;
    esac
done

# Resolve the target list ----------------------------------------------------

targets=""

add_target() { # $1 tool label, $2 dir
    targets="$targets
$1|$2"
}

if [ -n "$PROJECT_DIR" ]; then
    [ -d "$PROJECT_DIR" ] || { echo "project dir not found: $PROJECT_DIR" >&2; exit 1; }
    add_target "claude(project)" "$PROJECT_DIR/.claude/skills"
    add_target "agents(project)" "$PROJECT_DIR/.agents/skills"
    add_target "zcode(project)"  "$PROJECT_DIR/.zcode/skills"
else
    IFS='
'
    for line in $ALL_TARGETS; do
        [ -n "$line" ] || continue
        tool=${line%%:*}; dir=${line#*:}
        parent=$(dirname "$dir")
        if [ -d "$parent" ]; then add_target "$tool" "$dir"; fi
    done
    unset IFS
fi
[ -n "$EXTRA_DIR" ] && add_target "custom" "$EXTRA_DIR"

# filter by --tool
if [ -n "$WANT_TOOLS" ]; then
    filtered=""
    IFS='
'
    for line in $targets; do
        [ -n "$line" ] || continue
        tool=${line%%|*}
        for want in $WANT_TOOLS; do
            case "$tool" in "$want"|"$want"*) filtered="$filtered
$line" ;;
            esac
        done
    done
    unset IFS
    targets=$filtered
    [ -z "$targets" ] && { echo "no target matches --tool$WANT_TOOLS (try --list)" >&2; exit 1; }
fi

if [ "$TOOLS" = "skip" ]; then
    echo "detected targets:"
    IFS='
'
    for line in $targets; do
        [ -n "$line" ] || continue
        echo "  ${line%%|*}  ->  ${line#*|}"
    done
    unset IFS
    exit 0
fi

[ -n "$targets" ] || { echo "no coding tools detected (no ~/.claude, ~/.agents, ~/.codex, ~/.cursor, ~/.zcode, ~/.gemini, or ~/.config/opencode)."; echo "use: ./install.sh --dir <skills-directory> or --project <repo>"; exit 1; }

# Sanity: source skills must exist and be named correctly --------------------

for s in $SKILLS; do
    [ -f "$SKILLS_SRC/$s/SKILL.md" ] || { echo "missing skill in package: $s" >&2; exit 1; }
done

# Install / uninstall ---------------------------------------------------------

ours() { # $1 installed SKILL.md - true if it is one of ours
    grep -q "^name: $1$" "$2" 2>/dev/null \
        && grep -qE "SSW 2026|Software Should Work 2026" "$2" 2>/dev/null
}

changed=0; skipped=0; installed=0; removed=0

IFS='
'
for line in $targets; do
    [ -n "$line" ] || continue
    tool=${line%%|*}; dir=${line#*|}
    echo "[$tool] $dir"
    IFS=' '   # restore word splitting for the skill list inside this iteration
    if [ "$UNINSTALL" = 1 ]; then
        for s in $SKILLS; do
            if [ -f "$dir/$s/SKILL.md" ] && ours "$s" "$dir/$s/SKILL.md"; then
                if [ "$DRY_RUN" = 1 ]; then echo "  would remove  $s"; else rm -rf "$dir/$s"; fi
                removed=$((removed+1))
            fi
        done
        continue
    fi
    [ -d "$dir" ] || { if [ "$DRY_RUN" = 1 ]; then echo "  (would create dir)"; else mkdir -p "$dir"; fi; }
    for s in $SKILLS; do
        dest="$dir/$s"
        if [ -d "$dest" ]; then
            if [ "$FORCE" = 1 ]; then
                [ "$DRY_RUN" = 1 ] || { rm -rf "$dest"; cp -R "$SKILLS_SRC/$s" "$dest"; }
                installed=$((installed+1))
                echo "  replaced     $s (--force)"
            elif diff -rq "$SKILLS_SRC/$s" "$dest" >/dev/null 2>&1; then
                echo "  up-to-date   $s"
            elif ours "$s" "$dest/SKILL.md"; then
                echo "  SKIPPED      $s (differs; use --force to overwrite)"
                skipped=$((skipped+1))
            else
                echo "  SKIPPED      $s (exists, not ours; not touching)"
                skipped=$((skipped+1))
            fi
        else
            if [ "$DRY_RUN" = 1 ]; then
                echo "  would add    $s"
            else
                cp -R "$SKILLS_SRC/$s" "$dest"
                echo "  added        $s"
            fi
            installed=$((installed+1))
        fi
    done
done
unset IFS

if [ "$INSTRUCTIONS" = 1 ] || [ "$UNINSTALL" = 1 ]; then
    do_instructions
fi

if [ "$UNINSTALL" = 1 ]; then
    echo "done: removed $removed skill-directories."
    echo "the STW-7 vocabulary page stays at $SCRIPT_DIR/RULES.md (this package)."
else
    echo "done: $installed added/replaced, $skipped skipped."
    echo "Skills load automatically when a task matches their descriptions."
    echo "Human reference: $SCRIPT_DIR/RULES.md (the STW-7)."
fi
