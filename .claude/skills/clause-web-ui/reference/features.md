# Feature checklist

Use this to confirm a finished install matches the reference Clause UI. Every item is in the template already; nothing needs building.

**Layout**
- [ ] Header: sidebar toggle, editable conversation title (click → indigo-bordered box, Enter saves, Esc cancels), resources toggle (list icon), new chat (`⌘/Ctrl+Shift+O`); thin divider under the header inside a chat
- [ ] Sidebar: logo + name + tagline, New, Search, **Pinned** and **Recents** (fold with the chevron, remembered), name badge (rounded-square initials tile) + theme toggle
- [ ] Sidebar row "⋯" menu: Pin/Unpin (P), Rename (R), Delete (D, red) → confirm dialog (Cancel / red Delete)
- [ ] Resources panel on the right, hidden until opened: Orders, Sources, Used in this conversation (help center searches, order lookups, model)

**Chat**
- [ ] Welcome screen: greeting with the user's name, large box, Help topics, model name, recent conversations link; first visit asks for the name
- [ ] In a chat: slim reply box (14px corners) with ↵ that darkens when there's text; row under it: mic, language chevron, talk button | "Clause is AI and can make mistakes." | live icon + model name
- [ ] While waiting: thinking dots under the agent's name; light stop button (small square inside a spinning indigo ring)
- [ ] Answer: "Used N tools" (expandable), order card when the API gives the output, Markdown text, Sources chips, copy / helpful / not helpful
- [ ] Error: red box with the reason and Retry; stopped replies say "Response stopped"

**States**
- [ ] Offline (browser): banner "You're offline. Check your connection."; sending while offline posts the question and shows "Your message will send when you reconnect.", then sends on reconnect
- [ ] API down: banner "Clause can't be reached right now. Trying again…" and a red "Agent offline" status
- [ ] No banner on the welcome screen
- [ ] Tooltips: small dark label under buttons (above near the bottom edge), short delay
- [ ] Dark mode, phone layout (sidebar and panel slide over the chat)

**Not present, on purpose**
- [ ] No streaming: no `/ask/stream`, no Server-Sent Events, no typing caret
