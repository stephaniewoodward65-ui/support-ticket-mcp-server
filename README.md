# Support Ticket MCP Server

A public portfolio piece: an MCP server for a fictional home-services company
(**Northwind Home Services**) that demonstrates the core patterns of
production AI support operations — ticket search, rule-based triage with a
confidence floor, knowledge-base-grounded reply drafting, and guarded writes.

Everything here is synthetic: the company, the customers, the tickets, and
the knowledge base. No real customer data, no real company systems.

## What it does

| Tool | What it does |
| --- | --- |
| `search_tickets` | Filter tickets by text query, status, priority, or category |
| `get_ticket` | Full detail for one ticket by id (e.g. `NW-1001`) |
| `triage_ticket` | Classify a ticket: category, confidence (0–100), suggested priority, and a recommendation to **answer** or **escalate** |
| `draft_reply` | Draft a customer reply grounded in the knowledge base (draft only — never sent) |
| `create_ticket` | Create a ticket — **dry-run by default**; only writes when `dry_run=false` |
| `escalate_ticket` | Escalate to the Tier 2 queue — **preview only unless `confirm=true`** |

| Resource | Contents |
| --- | --- |
| `tickets://list` | All tickets (summary view, JSON) |
| `kb://articles` | All knowledge-base articles (JSON) |

## Guardrails

These are the point of the exercise — they mirror how production AI-ops
tooling stays safe:

- **Reads are side-effect free.** Search, get, triage, and drafting never
  change anything.
- **Writes need explicit confirmation.** `create_ticket` defaults to a dry
  run that previews what *would* be created. `escalate_ticket` previews
  what *would* happen unless `confirm=true` is passed.
- **Triage has a confidence floor (50%).** Below it, the recommendation is
  always `escalate` — the assistant does not guess. Clear matches score
  50+; ambiguous ones (e.g. a ticket with both billing and scheduling
  signals) score low and go to a human.
- **Drafts are drafts.** Every reply is marked `needs_human_review: true`
  and nothing is ever sent from this server.
- **Every tool call is logged** to stderr (stdout is reserved for the MCP
  protocol, so logs never corrupt it).

## Install and run

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run the server (stdio transport)
python server.py
# ... or via the FastMCP CLI:
fastmcp run server.py
```

## Connect it to Claude Desktop

Add this to your Claude Desktop config
(`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS,
`%APPDATA%\Claude\claude_desktop_config.json` on Windows):

```json
{
  "mcpServers": {
    "support-ticket-mcp": {
      "command": "/absolute/path/to/support-ticket-mcp/.venv/bin/python",
      "args": ["/absolute/path/to/support-ticket-mcp/server.py"]
    }
  }
}
```

Restart Claude Desktop, then try prompts like:

- *"Show me all open urgent tickets."*
- *"Triage ticket NW-1011 — should we answer it or escalate?"*
- *"Draft a reply to NW-1001 about the double charge."*
- *"Create a ticket for a customer whose faucet is leaking."*
  (Watch it dry-run first — then ask it to create it for real.)
- *"Escalate NW-1006 to Tier 2."*
  (Watch it preview first — then confirm.)

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest test_server.py -v
```

Tests cover triage logic (including below-threshold escalation), search
filters, and the write guardrails (dry-run default, escalate confirm flag),
plus an end-to-end smoke test that drives the real MCP tools in-process.

A raw stdio smoke test is in `scripts/smoke_stdio.py` — it spawns the
server as a subprocess and speaks MCP JSON-RPC to it:

```bash
python scripts/smoke_stdio.py
```

## Architecture

```
server.py       FastMCP server: tools, resources, stderr logging (thin wrappers)
core.py         Business rules: TicketStore (search/get/triage/draft/create/escalate)
triage.py       Pure rule-based classifier + confidence scoring (no I/O)
data.py         Synthetic seed data: 12 tickets, 6 knowledge-base articles
test_server.py  pytest suite (unit + in-process MCP smoke test)
scripts/        Raw stdio smoke test (subprocess + JSON-RPC)
```

The logic is deliberately split so the rules (`core.py`, `triage.py`) can be
tested without any MCP machinery, and the server layer stays thin.

## How this maps to production AI-ops work

This is a small, self-contained version of the kind of tooling that runs
behind a real support operation:

- **Triage with a confidence floor** is how an AI assistant decides what it
  may answer on its own and what must go to a person. The 50% floor, the
  escalation path, and the audit trail are the difference between a demo
  and a system a team can trust.
- **Knowledge-base-grounded drafting** is how replies stay accurate: the
  assistant answers from approved help content, not from memory, and a
  human reviews before anything reaches a customer.
- **Guarded writes** (dry-run defaults, explicit confirmation, read-only
  lookups) are how automations touch real systems — payments, tickets,
  customer records — without silent mistakes.
- **Logging every tool call** is how you debug, measure, and improve the
  system after it ships: answer rates, escalation rates, and agreement
  with human outcomes all come from those logs.

The same patterns — confidence thresholds, shadow-mode evaluation,
dry-run-by-default writes, and per-call logging — apply whether the
underlying systems are a helpdesk, a CRM, a billing platform, or an
internal ops hub. The integrations change; the discipline doesn't.
