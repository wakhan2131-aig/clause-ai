# Customizing for another Clause-style project

Everything below is optional. Change only what the project needs, then run `scripts/check.sh`.

| To change | Edit |
|---|---|
| Agent name, tagline, badge, tab title, description | `app/lib/brand.ts` → `BRAND` |
| Sentences that mention the name (disclaimer, placeholders, offline text) | `app/lib/brand.ts` → `COPY` |
| Browser storage keys (keep two apps on one machine apart) | `app/lib/brand.ts` → `BRAND.storagePrefix` |
| Logo | `app/components/logo.tsx` (in-app) and `app/icon.svg` (tab icon); `app/favicon.ico`, `app/apple-icon.png` |
| Colours (light and dark) | `app/globals.css` → `:root` and `.dark` tokens; `--accent` is the brand colour |
| Help topics on the welcome screen | `app/components/empty-state.tsx` → `TOPICS` |
| Tool names and wording ("Searched the help center", "Looked up order") | `app/components/activity.tsx` → `TOOLS` (key = the tool's `name` from the API; `arg` = which argument to show) |
| Order status badge colours | `app/components/activity.tsx` → `STATUS_STYLES` |
| Resources panel sections | `app/components/resources-panel.tsx` → `summarize()` |
| Voice languages | `app/lib/use-dictation.ts` → `LANGUAGES` |
| API address and paths | `.env.local` → `CLAUSE_API_URL`, `CLAUSE_ASK_PATH`, `CLAUSE_HEALTH_PATH` |

## Adding a new tool

If the agent gets a new tool, e.g. `cancel_order(order_id)`:

1. Add it to `TOOLS` in `activity.tsx`:
   ```ts
   cancel_order: { icon: PackageX, running: "Cancelling order", done: "Cancelled order", arg: "order_id" },
   ```
2. Nothing else is required: it appears under "Used N tools" automatically. Count it in the resources panel by extending `summarize()` if wanted.

## Rules that keep it working

- Keep the browser calling **`/api/chat`** only (never the FastAPI URL directly): no CORS, and the API address stays on the server.
- Keep it **non-streaming**: `app/lib/ask.ts` makes one `fetch`, awaits `res.json()`, and returns. Don't add `stream.ts`, `EventSource`, `getReader()`, `ReadableStream` or an `/ask/stream` call. `scripts/check.sh` fails if any of these appear.
- New buttons get a tooltip with `data-tip="Label"` (not `title=`).
- Rendering stays in client components; conversations live in localStorage, so nothing about a user's history touches the server except the question being asked.
