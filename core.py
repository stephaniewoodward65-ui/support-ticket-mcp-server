"""Core ticket-store logic for the Northwind support-ticket MCP server.

This module holds all the business rules and has no MCP dependency, so it
can be unit-tested directly. The MCP tools in server.py are thin wrappers
around these functions.

Guardrails (deliberate — they mirror production AI-ops practice):
- Reads (search / get / triage / draft) never change anything.
- Writes (create / escalate) need an explicit confirmation flag. create_ticket
  defaults to dry_run=True; escalate_ticket does nothing unless confirm=True.
- Triage never auto-answers below the confidence floor; it recommends
  escalation instead.
"""

import copy

from data import KB_ARTICLES, TICKETS
from triage import CONFIDENCE_THRESHOLD, triage_text

VALID_STATUSES = {"open", "in_progress", "waiting_on_customer", "resolved", "escalated"}
VALID_PRIORITIES = {"low", "medium", "high", "urgent"}


class TicketNotFoundError(KeyError):
    """Raised when a ticket id does not exist in the store."""


class TicketStore:
    """In-memory store seeded with synthetic tickets. Reset with fresh()."""

    def __init__(self, tickets=None):
        self.tickets = copy.deepcopy(tickets if tickets is not None else TICKETS)
        self._next_number = max(
            int(t["id"].split("-")[1]) for t in self.tickets
        ) + 1

    def fresh(self) -> "TicketStore":
        """Return a new store with the original seed data (used by tests)."""
        return TicketStore()

    # -- reads ---------------------------------------------------------------
    def search(self, query=None, status=None, priority=None, category=None):
        """Filter tickets. All filters are optional and combine with AND."""
        results = self.tickets
        if query:
            q = query.lower()
            results = [
                t
                for t in results
                if q in t["subject"].lower()
                or q in t["description"].lower()
                or q in t["customer_name"].lower()
            ]
        if status:
            results = [t for t in results if t["status"] == status.lower()]
        if priority:
            results = [t for t in results if t["priority"] == priority.lower()]
        if category:
            results = [t for t in results if t["category"] == category.lower()]
        return [summarize(t) for t in results]

    def get(self, ticket_id):
        """Full ticket detail, or raise TicketNotFoundError."""
        for ticket in self.tickets:
            if ticket["id"] == ticket_id:
                return copy.deepcopy(ticket)
        raise TicketNotFoundError(f"No ticket with id {ticket_id!r}")

    # -- triage + drafting ---------------------------------------------------
    def triage(self, ticket_id):
        """Classify a ticket and recommend answer vs. escalate."""
        ticket = self.get(ticket_id)
        result = triage_text(f"{ticket['subject']} {ticket['description']}")
        result["ticket_id"] = ticket_id
        result["current_priority"] = ticket["priority"]
        result["confidence_threshold"] = CONFIDENCE_THRESHOLD
        return result

    def draft_reply(self, ticket_id):
        """Draft a customer reply from the ticket + the knowledge base.

        Returns a draft only. Nothing is sent anywhere; a human reviews
        before any reply goes out.
        """
        ticket = self.get(ticket_id)
        triage = triage_text(f"{ticket['subject']} {ticket['description']}")
        category = triage["category"]

        article = next(
            (a for a in KB_ARTICLES if a["category"] == category),
            None,
        )
        if article is None:
            # Fall back to the general warranty/coverage article.
            article = next(a for a in KB_ARTICLES if a["id"] == "KB-06")

        first_name = ticket["customer_name"].split()[0]
        draft = (
            f"Hi {first_name},\n\n"
            f"Thanks for reaching out about ticket {ticket_id} — "
            f"{ticket['subject'].lower()}.\n\n"
            f"{article['body']}\n\n"
            "If that doesn't resolve it, just reply to this message and a "
            "member of our team will pick it up.\n\n"
            "Best regards,\n"
            "Northwind Home Services Support"
        )
        return {
            "ticket_id": ticket_id,
            "customer_name": ticket["customer_name"],
            "category": category,
            "triage_confidence": triage["confidence"],
            "triage_recommendation": triage["recommendation"],
            "kb_article_id": article["id"],
            "kb_article_title": article["title"],
            "draft": draft,
            "needs_human_review": True,
            "note": (
                "Draft only — nothing has been sent. A human reviews every "
                "draft before it goes to the customer."
            ),
        }

    # -- writes (guarded) ----------------------------------------------------
    def create(self, subject, description, customer_name, category="general",
               priority="medium", dry_run=True):
        """Create a ticket. Dry-run (the default) previews without writing."""
        if category.lower() not in {
            "billing", "scheduling", "technical", "account", "refund", "general",
        }:
            raise ValueError(f"Unknown category: {category!r}")
        if priority.lower() not in VALID_PRIORITIES:
            raise ValueError(f"Unknown priority: {priority!r}")

        preview = {
            "id": f"NW-{self._next_number}",
            "subject": subject,
            "description": description,
            "customer_name": customer_name,
            "category": category.lower(),
            "priority": priority.lower(),
            "status": "open",
        }
        if dry_run:
            return {
                "dry_run": True,
                "would_create": preview,
                "note": (
                    "Dry run — no ticket was created. Call again with "
                    "dry_run=false to create it for real."
                ),
            }
        ticket = dict(
            preview,
            customer_email="",
            created_at="2026-12-09T00:00:00",
            channel="api",
            notes=[],
        )
        self.tickets.append(ticket)
        self._next_number += 1
        return {"dry_run": False, "created": copy.deepcopy(ticket)}

    def escalate(self, ticket_id, reason, confirm=False):
        """Escalate a ticket to the Tier 2 queue.

        Without confirm=True this only previews what would happen — the
        ticket is not changed.
        """
        ticket = next(
            (t for t in self.tickets if t["id"] == ticket_id), None
        )
        if ticket is None:
            raise TicketNotFoundError(f"No ticket with id {ticket_id!r}")
        if not confirm:
            return {
                "ticket_id": ticket_id,
                "escalated": False,
                "would_happen": {
                    "status": "open/in_progress -> escalated",
                    "assigned_to": "Tier 2 queue",
                    "internal_note": f"Escalated: {reason}",
                },
                "note": (
                    "Preview only — the ticket was not changed. Call again "
                    "with confirm=true to escalate it."
                ),
            }
        ticket["status"] = "escalated"
        ticket["notes"].append(f"Escalated to Tier 2: {reason}")
        return {
            "ticket_id": ticket_id,
            "escalated": True,
            "ticket": copy.deepcopy(ticket),
        }


def summarize(ticket):
    """Short public view of a ticket (what search results return)."""
    return {
        "id": ticket["id"],
        "subject": ticket["subject"],
        "customer_name": ticket["customer_name"],
        "category": ticket["category"],
        "priority": ticket["priority"],
        "status": ticket["status"],
        "created_at": ticket["created_at"],
    }


def list_kb_articles():
    """All knowledge-base articles (id, title, category, body)."""
    return copy.deepcopy(KB_ARTICLES)
