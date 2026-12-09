"""Northwind Home Services — support-ticket MCP server (stdio transport).

A public portfolio piece: a synthetic-data rebuild of the kind of AI-ops
tooling used in production support operations — ticket search, rule-based
triage with a confidence floor, knowledge-base drafting, and guarded writes.

Run it with:  fastmcp run server.py
  or:          python server.py

Guardrails:
- Reads are side-effect free.
- create_ticket defaults to dry_run=True; escalate_ticket needs confirm=True.
- Triage recommends escalation below the 50% confidence floor.
- Every tool call is logged to stderr (stdout is reserved for the MCP
  protocol, so logs never go there).
"""

import json
import logging
import sys
from functools import wraps

from fastmcp import FastMCP

from core import TicketNotFoundError, TicketStore, list_kb_articles, summarize

# --- logging (stderr only; stdout carries the MCP protocol) -----------------
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("support-ticket-mcp")

mcp = FastMCP("support-ticket-mcp")
store = TicketStore()


def logged(fn):
    """Log every tool call (name + arguments) to stderr."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        log.info("tool_call name=%s args=%s", fn.__name__, json.dumps(kwargs, default=str))
        result = fn(*args, **kwargs)
        log.info("tool_call_ok name=%s", fn.__name__)
        return result

    return wrapper


# ---------------------------------------------------------------------------
# Tools — reads
# ---------------------------------------------------------------------------
@mcp.tool
@logged
def search_tickets(
    query: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
) -> list[dict]:
    """Search support tickets.

    Filters are optional and combine. `query` matches subject, description,
    or customer name. `status` is one of: open, in_progress,
    waiting_on_customer, resolved, escalated.
    """
    return store.search(query=query, status=status, priority=priority, category=category)


@mcp.tool
@logged
def get_ticket(ticket_id: str) -> dict:
    """Get the full detail of one ticket by id (e.g. 'NW-1001')."""
    try:
        return store.get(ticket_id)
    except TicketNotFoundError as exc:
        return {"error": str(exc)}


@mcp.tool
@logged
def triage_ticket(ticket_id: str) -> dict:
    """Classify a ticket and recommend 'answer' or 'escalate'.

    Returns the category, a confidence score (0-100), a suggested priority,
    and the recommendation. Below the 50% confidence floor the recommendation
    is always 'escalate' — the assistant does not guess.
    """
    try:
        return store.triage(ticket_id)
    except TicketNotFoundError as exc:
        return {"error": str(exc)}


@mcp.tool
@logged
def draft_reply(ticket_id: str) -> dict:
    """Draft a customer reply for a ticket, grounded in the knowledge base.

    Returns a draft only — nothing is sent. Every draft needs a human review
    before it goes to the customer.
    """
    try:
        return store.draft_reply(ticket_id)
    except TicketNotFoundError as exc:
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# Tools — writes (guarded)
# ---------------------------------------------------------------------------
@mcp.tool
@logged
def create_ticket(
    subject: str,
    description: str,
    customer_name: str,
    category: str = "general",
    priority: str = "medium",
    dry_run: bool = True,
) -> dict:
    """Create a support ticket.

    Defaults to a dry run: it previews the ticket that WOULD be created and
    writes nothing. Pass dry_run=false to create it for real.
    """
    try:
        return store.create(
            subject, description, customer_name,
            category=category, priority=priority, dry_run=dry_run,
        )
    except ValueError as exc:
        return {"error": str(exc)}


@mcp.tool
@logged
def escalate_ticket(ticket_id: str, reason: str, confirm: bool = False) -> dict:
    """Escalate a ticket to the Tier 2 queue.

    Without confirm=true this only previews what would happen — the ticket
    is not changed. Pass confirm=true to escalate it for real.
    """
    try:
        return store.escalate(ticket_id, reason, confirm=confirm)
    except TicketNotFoundError as exc:
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------
@mcp.resource("tickets://list")
def tickets_list() -> str:
    """JSON list of all tickets (summary view)."""
    return json.dumps([summarize(t) for t in store.tickets], indent=2)


@mcp.resource("kb://articles")
def kb_articles() -> str:
    """JSON list of all knowledge-base articles."""
    return json.dumps(list_kb_articles(), indent=2)


if __name__ == "__main__":
    mcp.run()
