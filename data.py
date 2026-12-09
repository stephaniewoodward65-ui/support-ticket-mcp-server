"""Synthetic seed data for the Northwind Home Services support-ticket MCP server.

Everything here is fictional: the company, the customers, the tickets, and the
knowledge-base articles. No real customer data, no real company data.
"""

# ---------------------------------------------------------------------------
# Tickets
# ---------------------------------------------------------------------------
# Fields: id, subject, description, customer_name, customer_email, category,
# priority, status, created_at, channel, notes (internal notes, list of str).

TICKETS = [
    {
        "id": "NW-1001",
        "subject": "Charged twice for last month's visit",
        "description": (
            "I was charged twice on my card for the furnace check on Nov 18. "
            "The invoice shows $129 but my bank shows two charges of $129. "
            "Please refund the duplicate charge."
        ),
        "customer_name": "Alex Morgan",
        "customer_email": "alex.morgan@example.com",
        "category": "billing",
        "priority": "high",
        "status": "open",
        "created_at": "2026-12-07T09:14:00",
        "channel": "email",
        "notes": [],
    },
    {
        "id": "NW-1002",
        "subject": "Need to reschedule Thursday's appointment",
        "description": (
            "Something came up at work and I need to move my Thursday 2pm "
            "plumbing appointment to next week, any day after Tuesday works."
        ),
        "customer_name": "Priya Sharma",
        "customer_email": "priya.sharma@example.com",
        "category": "scheduling",
        "priority": "medium",
        "status": "open",
        "created_at": "2026-12-07T11:02:00",
        "channel": "chat",
        "notes": [],
    },
    {
        "id": "NW-1003",
        "subject": "Thermostat not working after install",
        "description": (
            "The new thermostat your technician installed yesterday is not "
            "working. The screen is blank and the heating will not turn on. "
            "It is cold in the house and we need help urgently."
        ),
        "customer_name": "Jordan Lee",
        "customer_email": "jordan.lee@example.com",
        "category": "technical",
        "priority": "urgent",
        "status": "open",
        "created_at": "2026-12-08T07:41:00",
        "channel": "phone",
        "notes": [],
    },
    {
        "id": "NW-1004",
        "subject": "Can't log in to my account",
        "description": (
            "I forgot my password and the reset email never arrives. I tried "
            "twice. Can you help me get back into my account so I can see my "
            "upcoming appointments?"
        ),
        "customer_name": "Sam Rivera",
        "customer_email": "sam.rivera@example.com",
        "category": "account",
        "priority": "medium",
        "status": "in_progress",
        "created_at": "2026-12-06T15:26:00",
        "channel": "email",
        "notes": ["Reset link re-sent once; customer still reports no email."],
    },
    {
        "id": "NW-1005",
        "subject": "Refund for cancelled water heater install",
        "description": (
            "We cancelled the water heater installation last week before the "
            "technician arrived. When will the deposit be refunded to my card? "
            "It has been 5 business days."
        ),
        "customer_name": "Taylor Nguyen",
        "customer_email": "taylor.nguyen@example.com",
        "category": "refund",
        "priority": "medium",
        "status": "open",
        "created_at": "2026-12-05T10:08:00",
        "channel": "email",
        "notes": [],
    },
    {
        "id": "NW-1006",
        "subject": "Technician never showed up",
        "description": (
            "I waited all morning for the technician and nobody came or called. "
            "The appointment was for 9am to 12pm today. Very disappointed, "
            "please let me know what happened."
        ),
        "customer_name": "Casey Brooks",
        "customer_email": "casey.brooks@example.com",
        "category": "scheduling",
        "priority": "high",
        "status": "open",
        "created_at": "2026-12-08T12:33:00",
        "channel": "chat",
        "notes": [],
    },
    {
        "id": "NW-1007",
        "subject": "Question about warranty coverage",
        "description": (
            "Does the warranty cover the blower motor that was replaced in "
            "October? It is making the same noise again and I want to know if "
            "a follow-up visit would be covered before I book one."
        ),
        "customer_name": "Robin Patel",
        "customer_email": "robin.patel@example.com",
        "category": "general",
        "priority": "low",
        "status": "waiting_on_customer",
        "created_at": "2026-12-04T16:47:00",
        "channel": "email",
        "notes": ["Asked customer for the October invoice number."],
    },
    {
        "id": "NW-1008",
        "subject": "Invoice amount doesn't match the quote",
        "description": (
            "The quote for the drain repair was $180 but the invoice says $240. "
            "Can someone explain the difference and correct the billing if the "
            "quote should have applied?"
        ),
        "customer_name": "Jamie Chen",
        "customer_email": "jamie.chen@example.com",
        "category": "billing",
        "priority": "medium",
        "status": "open",
        "created_at": "2026-12-08T09:55:00",
        "channel": "email",
        "notes": [],
    },
    {
        "id": "NW-1009",
        "subject": "Water leaking under the kitchen sink",
        "description": (
            "There is water leaking under the kitchen sink since last night. "
            "It is a steady drip and the cabinet floor is wet. We turned off "
            "the valve but need a technician as soon as possible."
        ),
        "customer_name": "Dana Kim",
        "customer_email": "dana.kim@example.com",
        "category": "technical",
        "priority": "urgent",
        "status": "in_progress",
        "created_at": "2026-12-08T08:19:00",
        "channel": "phone",
        "notes": ["Emergency visit booked for today 2pm."],
    },
    {
        "id": "NW-1010",
        "subject": "Update my service address",
        "description": (
            "We moved to a new house last month. Please update the service "
            "address on my account to 14 Maple Grove Lane and transfer my "
            "maintenance plan to the new address."
        ),
        "customer_name": "Morgan Ellis",
        "customer_email": "morgan.ellis@example.com",
        "category": "account",
        "priority": "low",
        "status": "resolved",
        "created_at": "2026-12-03T13:12:00",
        "channel": "chat",
        "notes": ["Address updated; plan transferred."],
    },
    {
        "id": "NW-1011",
        "subject": "Something seems off with my recent visit",
        "description": (
            "Hi, I have a question about my recent visit. The appointment time "
            "was changed and I am not sure about the charge on my statement. "
            "Could someone look into this for me? Thanks."
        ),
        "customer_name": "Riley Thompson",
        "customer_email": "riley.thompson@example.com",
        "category": "general",
        "priority": "medium",
        "status": "open",
        "created_at": "2026-12-08T14:02:00",
        "channel": "email",
        "notes": [],
    },
    {
        "id": "NW-1012",
        "subject": "Annual maintenance plan renewal",
        "description": (
            "My annual maintenance plan renews next month. Can you confirm the "
            "renewal price and what is included this year? I would like to keep "
            "the same coverage if the price has not changed much."
        ),
        "customer_name": "Avery Johnson",
        "customer_email": "avery.johnson@example.com",
        "category": "general",
        "priority": "low",
        "status": "resolved",
        "created_at": "2026-12-02T10:44:00",
        "channel": "email",
        "notes": ["Renewal confirmed at $189/year, same coverage."],
    },
]

# ---------------------------------------------------------------------------
# Knowledge-base articles
# ---------------------------------------------------------------------------
# Fields: id, title, category, body (short, plain-language help content).

KB_ARTICLES = [
    {
        "id": "KB-01",
        "title": "Duplicate charge on your card",
        "category": "billing",
        "body": (
            "If you see the same charge twice, check first whether one entry is "
            "a pending authorization rather than a posted charge — pending "
            "authorizations usually drop off within 3–5 business days. If both "
            "charges have posted, send us the last four digits of the card and "
            "the date of the visit and we will refund the duplicate within "
            "5 business days."
        ),
    },
    {
        "id": "KB-02",
        "title": "Rescheduling or cancelling an appointment",
        "category": "scheduling",
        "body": (
            "You can reschedule or cancel up to 24 hours before your appointment "
            "at no charge. Tell us the ticket or booking number and your preferred "
            "new day and time window, and we will confirm the new slot by email. "
            "Same-day changes may carry a $25 fee."
        ),
    },
    {
        "id": "KB-03",
        "title": "Thermostat or equipment not working after a visit",
        "category": "technical",
        "body": (
            "First check the breaker and the batteries (for battery-powered "
            "thermostats). If the equipment still does not respond, do not try "
            "to open the unit — book a follow-up visit and mention the original "
            "visit date. Follow-up visits within 30 days of an install are "
            "covered at no charge."
        ),
    },
    {
        "id": "KB-04",
        "title": "Account login and password reset",
        "category": "account",
        "body": (
            "Use the 'Forgot password' link on the sign-in page. The reset email "
            "arrives within a few minutes — check spam if you do not see it. "
            "If it still does not arrive, reply to this ticket with the email "
            "address on the account and we will reset it manually."
        ),
    },
    {
        "id": "KB-05",
        "title": "Refunds for cancelled work",
        "category": "refund",
        "body": (
            "Deposits for work cancelled more than 24 hours before the visit are "
            "refunded in full to the original payment method within 5–7 business "
            "days. If it has been longer than 7 business days, reply with the "
            "cancellation date and we will trace the refund."
        ),
    },
    {
        "id": "KB-06",
        "title": "Warranty coverage for parts and labour",
        "category": "general",
        "body": (
            "Parts we install carry a 12-month warranty and our labour a 90-day "
            "warranty. If the same part fails again within the warranty period, "
            "the follow-up visit and replacement are covered. Have your invoice "
            "number ready when you book."
        ),
    },
]
