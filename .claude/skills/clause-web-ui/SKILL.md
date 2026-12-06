---
name: clause-web-ui
description: Install the complete, production-ready Clause web UI (Next.js 16 + React 19 + Tailwind 4) for a Clause-style AI support agent whose FastAPI backend has a plain JSON POST /ask endpoint. Non-streaming by design. Use when a student asks to add, build, set up, recreate or reset the Clause web app, chat UI or frontend for their agent API, or says "/clause-web-ui". Not for the API itself, and never for building a streaming (SSE) chat.
---

# Clause web UI (non-streaming)

This skill puts a finished chat interface in the project's `web/` folder. It is a copy of the reference Clause app, not something to rebuild: **install the template, configure it, verify it.** Do not hand-write the components, redesign them, or "improve" them unless the student asks for a specific change.

## Hard rules

1. **No streaming, ever.** The UI calls the API's `POST /ask` and waits for one JSON answer. Do not create or call `/ask/stream`, Server-Sent Events, `StreamingResponse`, `EventSource`, `ReadableStream`/`getReader()`, WebSockets or a typing caret, in the web app **or** the API. If the student's API has only a streaming endpoint, stop and tell them the skill needs `POST /ask` (see `reference/api-contract.md`); don't add a streaming client.
2. **Web only.** Don't edit the `api/` folder. If the API is missing `/ask` or the health route, show the student the snippet in `reference/api-contract.md` and let them decide.
3. **Use the template as is.** Same files, same look, same behaviour. Branding goes through `app/lib/brand.ts`; nothing else needs editing to rename the agent.
4. **Never overwrite silently.** The installer refuses to replace existing files that differ. Show the student the list and ask before re-running with `--force`.

## Steps

### 1. Look before installing

- Find the project root (the folder with `api/`, or the current folder) and the target: `web/` unless the student names another folder.
- Check the API side read-only, to set the right paths:
  - Grep the API for the question route (usually `@app.post("/ask"` in `api/app/main.py`) and the health route (`@app.get("/")`).
  - Note the port the API runs on (default `8000`).
- If `web/` already has a different app, tell the student what's there before going on.

### 2. Install

From the project root:

```bash
bash .claude/skills/clause-web-ui/scripts/install.sh web
```

(If the skill lives in `~/.claude/skills/`, use that path instead. `--force` only after the student agrees.)

It copies the template (Next.js config, `app/`, icons, lockfile, README, `.gitignore`, `.env.example`) and creates `.env.local` if missing.

### 3. Configure

Edit `web/.env.local` only if the API differs from the defaults:

```
CLAUSE_API_URL=http://127.0.0.1:8000
CLAUSE_ASK_PATH=/ask
CLAUSE_HEALTH_PATH=/
```

If the student wants a different agent name, tagline or texts, edit `web/app/lib/brand.ts` (and the logo files listed in `reference/customize.md`). For their own tools (beyond `search_handbook` and `get_order`), add labels to `TOOLS` in `web/app/components/activity.tsx`.

### 4. Install packages and verify

```bash
cd web && npm install
cd .. && bash .claude/skills/clause-web-ui/scripts/check.sh web
```

`check.sh` must print **All checks passed**. It runs:
1. the no-streaming guard (fails on any streaming code in `app/`),
2. the required-files list,
3. `tsc --noEmit` and ESLint.

Fix any failure before going on. Don't weaken the checks.

### 5. Run it

```bash
cd api && uv run fastapi dev app/main.py     # terminal 1, http://127.0.0.1:8000
cd web && npm run dev                        # terminal 2, http://localhost:3000
```

No API yet, or want to see the UI alone? Use the bundled stand-in, which has the same contract:

```bash
node .claude/skills/clause-web-ui/scripts/mock_api.mjs 8000
```

Optionally confirm the wiring from the terminal while both are running:

```bash
curl -s localhost:3000/api/health
curl -s -X POST localhost:3000/api/chat -H 'content-type: application/json' -d '{"question":"Where is my order Scom20261001?"}'
```

### 6. Report

Tell the student, briefly: where the app was installed, the settings used, the check result, and the two commands to run it. Mention `web/README.md` for the feature list and `app/lib/brand.ts` for rebranding.

## What the student gets

The full feature list is in `reference/features.md` (use it as an acceptance checklist). In short: welcome screen with name and help topics, chat with tools-used list, order card, sources and feedback; Pinned/Recents sidebar with search and a ⋯ menu (pin, rename, delete with confirm); editable title; resources panel; offline banner and queued sending; voice dictation; custom tooltips; light/dark; mobile layout.

## Files in this skill

| Path | Purpose |
|---|---|
| `template/` | The complete Next.js app, copied into `web/` |
| `scripts/install.sh` | Copies the template safely (`--force` to overwrite) |
| `scripts/check.sh` | No-streaming guard + required files + type-check + lint |
| `scripts/mock_api.mjs` | Zero-dependency stand-in API (`GET /`, `POST /ask`) |
| `reference/api-contract.md` | The exact JSON the UI expects, with the matching FastAPI code |
| `reference/customize.md` | Where to change name, logo, colours, topics, tools |
| `reference/features.md` | Feature checklist for a finished install |

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| "Clause can't be reached right now" banner | API not running, or wrong `CLAUSE_API_URL` / `CLAUSE_HEALTH_PATH`. `curl` the API's health route. Restart `npm run dev` after editing `.env.local`. |
| Error box "The support agent returned 404" | `CLAUSE_ASK_PATH` doesn't match the API route. |
| Error box with a validation message | The API rejected the body; it must accept `{ "question", "thread_id" }`. |
| No model name bottom-right | The health route doesn't return `model`. Optional. |
| Orders show "looked up" instead of a status badge | The API's `tool_calls` have no `output`. Optional; see the contract. |
| `npm install` fails | Needs Node.js 20.9 or newer (`node -v`). |
| Voice buttons missing | The browser has no Web Speech API (e.g. Firefox). Expected. |
