// A stand-in for the Clause API, to try the web UI without the real backend.
//   node mock_api.mjs [port]          (default 8000)
// Then run the web app with CLAUSE_API_URL=http://127.0.0.1:<port>.
// Same contract as the real API: GET / and POST /ask returning one JSON answer (no streaming).
import { createServer } from "node:http";
import { randomUUID } from "node:crypto";

const port = Number(process.argv[2] ?? 8000);
const json = (res, status, body) => {
  res.writeHead(status, { "content-type": "application/json" });
  res.end(JSON.stringify(body));
};

createServer((req, res) => {
  if (req.method === "GET" && req.url === "/") return json(res, 200, { status: "ok", model: "mock-model-1" });
  if (req.method === "POST" && req.url === "/ask") {
    let raw = "";
    req.on("data", (c) => (raw += c));
    req.on("end", () => {
      let body;
      try { body = JSON.parse(raw); } catch { return json(res, 422, { detail: "Invalid JSON" }); }
      const question = String(body.question ?? "").trim();
      if (!question) return json(res, 422, { detail: [{ msg: "question must not be empty" }] });
      const order = question.match(/[A-Za-z]+\d{6,}/)?.[0];
      const reply = order
        ? {
            answer: `Your order **${order}** has shipped. You can track it at shop.example/track.`,
            tool_calls: [{ name: "get_order", args: { order_id: order } }],
          }
        : {
            answer: `Here’s what the handbook says about “${question}”:\n\n- Refunds are issued within 5–7 business days.\n- Keep your receipt.`,
            tool_calls: [{ name: "search_handbook", args: { query: question } }],
          };
      // a short pause, like a real model
      setTimeout(() => json(res, 200, {
        ...reply,
        thread_id: body.thread_id ?? randomUUID(),
        sources: [{ source: "data/Shop_Handbook.pdf", page: 2, score: 0.82 }],
      }), 900);
    });
    return;
  }
  json(res, 404, { detail: "Not found" });
}).listen(port, "127.0.0.1", () => console.log(`Mock Clause API on http://127.0.0.1:${port}  (GET /, POST /ask)`));
