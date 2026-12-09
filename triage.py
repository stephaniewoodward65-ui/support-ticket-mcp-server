"""Rule-based ticket triage.

Classifies a ticket's text into a category and returns a confidence score
(0-100) plus a recommendation: answer directly, or escalate to a human.

The confidence floor mirrors the production pattern this portfolio piece is
modelled on: the assistant only answers on its own when it is sure enough.
Below the threshold it escalates instead of guessing.

How the score works (deterministic, keyword-based):
- Each category has a list of keywords. We count distinct keyword hits per
  category in the ticket text (subject + description, case-insensitive).
- best  = highest hit count, second = second-highest hit count.
- If best == 0, nothing matched: category is "unclear", confidence is 20.
- Otherwise: confidence = round(100 * best / (best + second + 1)), capped
  at 97. A clear single-category match scores 50+; a tie between two
  categories scores low (e.g. 1 hit each -> 33), which is exactly when a
  human should decide.
"""

import re

CONFIDENCE_THRESHOLD = 50  # Below this, the recommendation is "escalate".

CATEGORY_KEYWORDS = {
    "billing": [
        "bill", "billing", "charge", "charged", "invoice", "payment",
        "overcharged", "double charge", "price", "cost", "statement", "card",
    ],
    "scheduling": [
        "reschedule", "appointment", "book", "booking", "schedule",
        "cancel", "cancellation", "time slot", "showed up", "never came",
        "technician", "visit",
    ],
    "technical": [
        "not working", "broken", "leak", "leaking", "noise", "blank",
        "won't turn on", "will not turn on", "thermostat", "heating",
        "furnace", "drip", "emergency",
    ],
    "account": [
        "log in", "login", "password", "account", "address", "reset",
        "sign-in", "sign in", "email address",
    ],
    "refund": [
        "refund", "refunded", "deposit", "money back", "reimburse",
    ],
    "general": [
        "warranty", "coverage", "renewal", "plan", "question", "confirm",
        "included",
    ],
}

URGENCY_KEYWORDS = [
    "urgent", "urgently", "asap", "emergency", "as soon as possible",
    "not working", "leak", "leaking", "no heat", "no power", "cold",
]


def _count_hits(text: str, keywords: list[str]) -> int:
    """Count how many distinct keywords appear in the text (word-aware)."""
    hits = 0
    for keyword in keywords:
        # Multi-word keywords: plain substring. Single words: word boundary.
        if " " in keyword:
            if keyword in text:
                hits += 1
        elif re.search(rf"\b{re.escape(keyword)}\b", text):
            hits += 1
    return hits


def triage_text(text: str) -> dict:
    """Classify free text. Returns category, confidence, recommendation, reason."""
    text = (text or "").lower()

    scores = {
        category: _count_hits(text, keywords)
        for category, keywords in CATEGORY_KEYWORDS.items()
    }
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_category, best = ranked[0]
    second = ranked[1][1]

    if best == 0:
        return {
            "category": "unclear",
            "confidence": 20,
            "recommendation": "escalate",
            "suggested_priority": "medium",
            "reason": (
                "No category keywords matched. Confidence 20 is below the "
                f"{CONFIDENCE_THRESHOLD}% floor, so a human should triage this."
            ),
            "matched_keywords": [],
        }

    confidence = min(97, round(100 * best / (best + second + 1)))
    recommendation = "answer" if confidence >= CONFIDENCE_THRESHOLD else "escalate"
    matched = [
        kw
        for kw in CATEGORY_KEYWORDS[best_category]
        if _count_hits(text, [kw]) > 0
    ]
    suggested_priority = (
        "high" if any(kw in text for kw in URGENCY_KEYWORDS) else "medium"
    )

    if recommendation == "answer":
        reason = (
            f"Clear '{best_category}' match ({best} keyword hit(s), "
            f"next-best category {second}). Confidence {confidence} is at or "
            f"above the {CONFIDENCE_THRESHOLD}% floor, so the assistant may "
            "draft a reply from the knowledge base."
        )
    else:
        reason = (
            f"Ambiguous match: '{best_category}' ({best} hit(s)) is too close "
            f"to the next category ({second} hit(s)). Confidence {confidence} "
            f"is below the {CONFIDENCE_THRESHOLD}% floor, so this goes to a "
            "human instead of an automated reply."
        )

    return {
        "category": best_category,
        "confidence": confidence,
        "recommendation": recommendation,
        "suggested_priority": suggested_priority,
        "reason": reason,
        "matched_keywords": matched,
    }
