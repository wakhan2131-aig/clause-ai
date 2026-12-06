#!/usr/bin/env bash
# Copies the Clause web UI template into a project folder.
#
#   bash install.sh [target-dir] [--force]
#
#   target-dir  where the Next.js app goes (default: ./web, relative to where you run it)
#   --force     overwrite files that already exist in target-dir (otherwise the script stops and lists them)
#
# It never deletes anything, never touches node_modules, and never copies a .env.local
# over an existing one.
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMPLATE="$SKILL_DIR/template"

TARGET="web"
FORCE=0
for arg in "$@"; do
  case "$arg" in
    --force) FORCE=1 ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) TARGET="$arg" ;;
  esac
done

[ -d "$TEMPLATE/app" ] || { echo "error: template not found at $TEMPLATE" >&2; exit 1; }
mkdir -p "$TARGET"
TARGET="$(cd "$TARGET" && pwd)"

# every template file, as a path relative to the template
FILES=()
while IFS= read -r f; do FILES+=("$f"); done < <(cd "$TEMPLATE" && find . -type f ! -name '.DS_Store' | sed 's|^\./||' | sort)

# what would be overwritten (env.example is installed as .env.example)
CONFLICTS=()
for f in "${FILES[@]}"; do
  dest="$f"; [ "$f" = "env.example" ] && dest=".env.example"
  if [ -e "$TARGET/$dest" ] && ! cmp -s "$TEMPLATE/$f" "$TARGET/$dest"; then CONFLICTS+=("$dest"); fi
done

if [ "${#CONFLICTS[@]}" -gt 0 ] && [ "$FORCE" -ne 1 ]; then
  echo "These files already exist in $TARGET and differ from the template:" >&2
  printf '  %s\n' "${CONFLICTS[@]}" >&2
  echo "Nothing was copied. Re-run with --force to overwrite them (commit or back them up first)." >&2
  exit 2
fi

for f in "${FILES[@]}"; do
  dest="$f"; [ "$f" = "env.example" ] && dest=".env.example"
  mkdir -p "$TARGET/$(dirname "$dest")"
  cp "$TEMPLATE/$f" "$TARGET/$dest"
done

# a starting .env.local, only if there isn't one
if [ ! -e "$TARGET/.env.local" ]; then
  cp "$TEMPLATE/env.example" "$TARGET/.env.local"
  ENV_NOTE="created .env.local from .env.example"
else
  ENV_NOTE="kept your existing .env.local"
fi

echo "Installed ${#FILES[@]} files into $TARGET ($ENV_NOTE)."
[ "${#CONFLICTS[@]}" -gt 0 ] && echo "Overwrote ${#CONFLICTS[@]} existing file(s)."
echo
echo "Next:"
echo "  cd \"$TARGET\" && npm install"
echo "  bash \"$SKILL_DIR/scripts/check.sh\" \"$TARGET\"   # no-streaming guard + type-check + lint"
echo "  npm run dev                                        # http://localhost:3000"
