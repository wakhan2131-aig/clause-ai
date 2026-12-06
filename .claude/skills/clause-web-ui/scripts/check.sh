#!/usr/bin/env bash
# Verifies an installed Clause web UI.
#
#   bash check.sh [app-dir]        (default: ./web)
#
#   1. no streaming anywhere in app/ (the UI must use the plain JSON POST /ask endpoint)
#   2. every file the UI needs is present
#   3. TypeScript type-check and ESLint pass (needs `npm install` first)
set -uo pipefail

APP="${1:-web}"
[ -d "$APP/app" ] || { echo "error: $APP/app not found. Pass the Next.js app folder (e.g. web)." >&2; exit 1; }
cd "$APP"
FAIL=0

echo "1/3  No-streaming guard"
# Anything that reads or produces a stream of events. Comments that just say "no streaming" are fine.
PATTERN='text/event-stream|EventSource|getReader\(|TextDecoderStream|ReadableStream|pipeThrough|ask/stream|StreamingResponse|for await \(|AsyncGenerator|async function\*'
if HITS=$(grep -rnE "$PATTERN" app --include='*.ts' --include='*.tsx' 2>/dev/null); then
  echo "  FAIL: streaming code found. This UI must call POST /ask and wait for the JSON answer:" 
  echo "$HITS" | sed 's/^/    /'
  FAIL=1
else
  echo "  ok: no streaming code"
fi
if [ -e app/lib/stream.ts ]; then echo "  FAIL: app/lib/stream.ts should not exist (use app/lib/ask.ts)"; FAIL=1; fi

echo "2/3  Required files"
REQUIRED=(
  package.json next.config.ts tsconfig.json eslint.config.mjs
  app/layout.tsx app/page.tsx app/globals.css app/icon.svg
  app/api/chat/route.ts app/api/health/route.ts
  app/lib/ask.ts app/lib/brand.ts app/lib/config.ts app/lib/types.ts app/lib/store.ts
  app/lib/use-health.ts app/lib/use-dictation.ts app/lib/model-name.ts
  app/components/support-console.tsx app/components/sidebar.tsx app/components/composer.tsx
  app/components/message.tsx app/components/activity.tsx app/components/markdown.tsx
  app/components/empty-state.tsx app/components/welcome.tsx app/components/resources-panel.tsx
  app/components/editable-title.tsx app/components/conversation-menu.tsx app/components/tooltip.tsx
  app/components/logo.tsx app/components/icons.tsx
)
MISSING=0
for f in "${REQUIRED[@]}"; do [ -e "$f" ] || { echo "  missing: $f"; MISSING=1; }; done
if [ "$MISSING" -eq 0 ]; then echo "  ok: all ${#REQUIRED[@]} files present"; else FAIL=1; fi
grep -q 'ASK_PATH' app/api/chat/route.ts || { echo "  FAIL: app/api/chat/route.ts must forward to ASK_PATH (POST /ask)"; FAIL=1; }

echo "3/3  Type-check and lint"
if [ ! -d node_modules ]; then
  echo "  skipped: run \`npm install\` in $(pwd) first"
  FAIL=1
else
  if npx --no-install tsc --noEmit -p . >/tmp/clause-web-tsc.log 2>&1; then echo "  ok: tsc"; else echo "  FAIL: tsc"; sed 's/^/    /' /tmp/clause-web-tsc.log | head -30; FAIL=1; fi
  if npx --no-install eslint app >/tmp/clause-web-lint.log 2>&1; then echo "  ok: eslint"; else echo "  FAIL: eslint"; sed 's/^/    /' /tmp/clause-web-lint.log | head -30; FAIL=1; fi
fi

echo
if [ "$FAIL" -eq 0 ]; then echo "All checks passed."; else echo "Some checks failed (see above)."; fi
exit "$FAIL"
