# API contract (no streaming)

The web UI needs exactly two endpoints from the FastAPI backend. Both are plain request/response JSON.
**Never add or call a streaming endpoint** (`/ask/stream`, Server-Sent Events, `StreamingResponse`, WebSockets).

## `POST /ask` (path configurable with `CLAUSE_ASK_PATH`)

Request (sent by the web app's `/api/chat` route):

```json
{ "question": "Where is my order Scom20261001?", "thread_id": "8b1c…" }
```

- `question`: 1–2000 characters (the UI enforces the same limit)
- `thread_id`: the conversation id; the agent uses it as its memory key. `null` on the first turn is allowed.

Response `200`:

```json
{
  "answer": "Your order **Scom20261001** has shipped…",
  "thread_id": "8b1c…",
  "tool_calls": [
    { "name": "search_handbook", "args": { "query": "order tracking" } },
    { "name": "get_order", "args": { "order_id": "Scom20261001" }, "output": "{\"order_id\":\"Scom20261001\",\"order_status\":\"Shipped\"}" }
  ],
  "sources": [{ "source": "data/Shop_Handbook.pdf", "page": 2, "score": 0.82 }]
}
```

| Field | Required | Used for |
|---|---|---|
| `answer` | yes | The reply (Markdown: bold, lists, links, code) |
| `thread_id` | no | Echoed back; the UI keeps its own id |
| `tool_calls[].name`, `.args` | no | "Used N tools" list and the resources panel counts |
| `tool_calls[].output` | no | If `get_order` has a JSON string output with `order_id` / `order_status`, the UI shows an order card with a status badge. Without it the order is listed as "looked up". |
| `sources[]` | no | Source chips under the answer (`page` is 0-based; shown as page + 1) |

Errors: any non-2xx. FastAPI's `{"detail": "..."}` (or a validation list) is shown to the user in the error box with a Retry button.

## Health check: `GET /` (path configurable with `CLAUSE_HEALTH_PATH`)

```json
{ "status": "ok", "model": "gemini-3.5-flash-lite" }
```

Any 2xx = online. `model` is optional; when present it's shown bottom-right ("Gemini 3.5 Flash Lite").

## Matching FastAPI code

This is what the Clause API already has (`api/app/main.py`, `api/app/schemas/agent.py`). Use it as the reference if a project's API is missing a piece:

```python
from fastapi import FastAPI, Request
from app.core.config import get_settings
from app.schemas.agent import AgentReply, AskRequest

@app.get("/")
def health():
    return {"status": "ok", "model": get_settings().chat_model}

@app.post("/ask", response_model=AgentReply)
async def ask_query(body: AskRequest, req: Request) -> AgentReply:
    return await req.app.state.agent.ask(body.question, body.thread_id)
```

```python
class AskRequest(Schema):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    thread_id: str | None = None

class ToolCall(Schema):
    name: str
    args: dict[str, Any] = Field(default_factory=dict)

class AgentReply(Schema):
    answer: str
    thread_id: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
```

If the API's health route returns only `{"status": "ok"}`, the UI still works; it just doesn't show a model name.
