"""Tests for the support-ticket MCP server.

Covers: triage logic (including below-threshold escalation), search filters,
and the write guardrails (dry-run default, escalate confirm flag). Also a
smoke test that drives the real MCP tools in-process via FastMCP's client.
"""

import asyncio

import pytest

from core import TicketNotFoundError, TicketStore
from triage import CONFIDENCE_THRESHOLD, triage_text


@pytest.fixture
def store():
    return TicketStore().fresh()


# ---------------------------------------------------------------------------
# Triage
# ---------------------------------------------------------------------------
def test_triage_clear_billing_answers():
    result = triage_text(
        "Charged twice for last month's visit. The invoice shows $129 but my "
        "bank shows two charges of $129. Please refund the duplicate charge."
    )
    assert result["category"] == "billing"
    assert result["confidence"] >= CONFIDENCE_THRESHOLD
    assert result["recommendation"] == "answer"


def test_triage_clear_technical_urgent():
    result = triage_text(
        "The thermostat is not working, the screen is blank and the heating "
        "will not turn on. It is cold and we need help urgently."
    )
    assert result["category"] == "technical"
    assert result["recommendation"] == "answer"
    assert result["suggested_priority"] == "high"


def test_triage_ambiguous_escalates_below_threshold():
    # One billing keyword and one scheduling keyword: a tie -> low confidence.
    result = triage_text(
        "Hi, I have a question about my recent visit. The appointment time "
        "was changed and I am not sure about the charge on my statement."
    )
    assert result["confidence"] < CONFIDENCE_THRESHOLD
    assert result["recommendation"] == "escalate"


def test_triage_no_match_escalates():
    result = triage_text("Hello? Is anyone there? Just checking in.")
    assert result["category"] == "unclear"
    assert result["confidence"] < CONFIDENCE_THRESHOLD
    assert result["recommendation"] == "escalate"


def test_triage_seeded_tickets(store):
    # Every seeded ticket triages to a real category; ambiguous ones escalate.
    for ticket in store.tickets:
        result = store.triage(ticket["id"])
        assert result["ticket_id"] == ticket["id"]
        assert 0 <= result["confidence"] <= 100
        if result["confidence"] < CONFIDENCE_THRESHOLD:
            assert result["recommendation"] == "escalate"
        else:
            assert result["recommendation"] == "answer"


def test_triage_ambiguous_seeded_ticket_escalates(store):
    # NW-1011 is deliberately vague (billing + scheduling signals).
    result = store.triage("NW-1011")
    assert result["recommendation"] == "escalate"
    assert result["confidence"] < CONFIDENCE_THRESHOLD


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
def test_search_by_query(store):
    results = store.search(query="thermostat")
    assert [r["id"] for r in results] == ["NW-1003"]


def test_search_by_status(store):
    results = store.search(status="resolved")
    assert {r["id"] for r in results} == {"NW-1010", "NW-1012"}


def test_search_by_priority(store):
    results = store.search(priority="urgent")
    assert {r["id"] for r in results} == {"NW-1003", "NW-1009"}


def test_search_by_category(store):
    results = store.search(category="billing")
    assert {r["id"] for r in results} == {"NW-1001", "NW-1008"}


def test_search_combined_filters(store):
    results = store.search(status="open", priority="high")
    assert {r["id"] for r in results} == {"NW-1001", "NW-1006"}


def test_search_no_match_returns_empty(store):
    assert store.search(query="zebra") == []


def test_get_ticket_found_and_missing(store):
    ticket = store.get("NW-1001")
    assert ticket["customer_name"] == "Alex Morgan"
    assert ticket["description"].startswith("I was charged twice")
    with pytest.raises(TicketNotFoundError):
        store.get("NW-9999")


# ---------------------------------------------------------------------------
# Drafting
# ---------------------------------------------------------------------------
def test_draft_reply_uses_matching_kb_article(store):
    draft = store.draft_reply("NW-1001")
    assert draft["kb_article_id"] == "KB-01"  # duplicate charge article
    assert draft["needs_human_review"] is True
    assert "NW-1001" in draft["draft"]
    assert "Alex" in draft["draft"]


def test_draft_reply_never_sends(store):
    draft = store.draft_reply("NW-1004")
    assert draft["kb_article_id"] == "KB-04"  # login / password reset
    assert "Draft only" in draft["note"]


# ---------------------------------------------------------------------------
# Write guardrails
# ---------------------------------------------------------------------------
def test_create_defaults_to_dry_run(store):
    before = len(store.tickets)
    result = store.create(
        subject="Test ticket",
        description="Just a test",
        customer_name="Test Person",
    )
    assert result["dry_run"] is True
    assert "would_create" in result
    assert len(store.tickets) == before  # nothing was written


def test_create_writes_only_when_dry_run_false(store):
    result = store.create(
        subject="Leaky faucet",
        description="Kitchen faucet drips constantly.",
        customer_name="Test Person",
        category="technical",
        priority="high",
        dry_run=False,
    )
    assert result["dry_run"] is False
    assert result["created"]["id"] == "NW-1013"
    assert result["created"]["status"] == "open"
    assert len(store.tickets) == 13


def test_create_rejects_bad_category_and_priority(store):
    with pytest.raises(ValueError):
        store.create("x", "y", "z", category="teleportation")
    with pytest.raises(ValueError):
        store.create("x", "y", "z", priority="catastrophic")


def test_escalate_without_confirm_is_preview_only(store):
    result = store.escalate("NW-1002", "Customer asked for a manager", confirm=False)
    assert result["escalated"] is False
    assert "would_happen" in result
    assert store.get("NW-1002")["status"] == "open"  # unchanged


def test_escalate_with_confirm_changes_ticket(store):
    result = store.escalate("NW-1002", "Customer asked for a manager", confirm=True)
    assert result["escalated"] is True
    ticket = store.get("NW-1002")
    assert ticket["status"] == "escalated"
    assert any("Escalated to Tier 2" in note for note in ticket["notes"])


def test_escalate_missing_ticket(store):
    with pytest.raises(TicketNotFoundError):
        store.escalate("NW-9999", "nope", confirm=True)


# ---------------------------------------------------------------------------
# MCP layer smoke test (real tools, in-process client)
# ---------------------------------------------------------------------------
def test_mcp_tools_end_to_end():
    from fastmcp import Client
    from server import mcp

    async def run():
        async with Client(mcp) as client:
            tools = await client.list_tools()
            names = {t.name for t in tools}
            assert {
                "search_tickets", "get_ticket", "triage_ticket",
                "draft_reply", "create_ticket", "escalate_ticket",
            } <= names

            found = await client.call_tool("search_tickets", {"status": "open"})
            assert len(found.data) > 0

            triaged = await client.call_tool("triage_ticket", {"ticket_id": "NW-1001"})
            assert triaged.data["category"] == "billing"
            assert triaged.data["recommendation"] == "answer"

            # Guardrail holds at the MCP layer too: no confirm, no change.
            preview = await client.call_tool(
                "escalate_ticket",
                {"ticket_id": "NW-1006", "reason": "smoke test"},
            )
            assert preview.data["escalated"] is False

            resources = await client.list_resources()
            uris = {str(r.uri) for r in resources}
            assert "tickets://list" in uris
            assert "kb://articles" in uris

    asyncio.run(run())
