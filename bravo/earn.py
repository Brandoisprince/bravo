"""Money helpers: turn a few details into something that earns — an estimate, an invoice,
a listing, a proposal, a follow-up. Each returns a strong instruction for the Director, which
writes the finished, ready-to-send text (and asks for anything important that's missing).

Deliberately general so it fits construction, real estate, reselling, and selling services.
"""
from __future__ import annotations

import time

# kind -> (button label, what the Director is told to produce)
EARN_KINDS: dict[str, tuple[str, str]] = {
    "estimate": ("🧾 Price estimate / quote",
                 "Write a clear, professional job estimate the owner can send to a customer. "
                 "Include: a short intro line, an itemized list (labor, materials, each with a "
                 "line price), a subtotal, any tax/fees if given, and a bold total. Add a line "
                 "for timeline and one for what's NOT included. Keep prices only if the owner gave "
                 "them; otherwise mark them [your price] so nothing is invented. End with a polite "
                 "call to action to approve the work."),
    "invoice": ("💵 Invoice",
                "Write a professional invoice. Include the invoice number and today's date exactly "
                "as given below, bill-to, an itemized table of work/items with line totals, subtotal, "
                "tax if given, and a bold amount due. Add payment terms (due date, how to pay). "
                "Use the owner's real numbers; mark anything missing as [fill in]."),
    "ad": ("📣 Listing / ad",
           "Write a punchy listing the owner can post on Craigslist, Facebook Marketplace, or "
           "Nextdoor. Give a short catchy title, 3-6 benefit-driven lines, the price, the "
           "location/area if given, and a clear 'message me to ...' call to action. Honest and "
           "specific — no hype or false claims. Offer a shorter version too."),
    "proposal": ("📑 Proposal / bid",
                 "Write a short, persuasive proposal/bid to win the job. Include: the client's need "
                 "in one line, the owner's approach, what's delivered, a price or price range, a "
                 "timeline, and why to choose the owner (reliability, quality). Professional and "
                 "confident, not pushy."),
    "followup": ("✉️ Follow-up message",
                 "Write a friendly, brief follow-up message to a customer or lead to move the deal "
                 "forward (answer a question, nudge for a decision, confirm scheduling). Warm, "
                 "respectful of their time, with one clear next step. Give a text-message-length "
                 "version and an email version."),
    "outreach": ("🤝 Pitch a client",
                 "Write a short, warm outreach message to a specific prospect the owner names — a "
                 "homeowner, property manager, landlord or local business that could use the "
                 "owner's work (construction, repairs, renovations, or whatever the owner's "
                 "profile says). One or two lines on a real improvement the owner noticed, what the "
                 "owner offers, and a low-pressure ask to chat. Honest and specific; no spammy "
                 "hype, no fake urgency. Give a short text/DM version and a slightly longer email "
                 "version. If the owner gave no prospect, ask who it is and what they do first."),
    "bounty": ("🛡️ Write up a security finding",
               "Help the owner write a clear, professional vulnerability report — ONLY for a target "
               "the owner is authorized to test (a bug-bounty program that invites testing, or a "
               "client who hired them). Structure it like a real report: title, severity, affected "
               "area, clear reproduction steps, impact, and a concrete fix. Factual and responsible. "
               "If the owner hasn't confirmed authorization, remind them that testing a site without "
               "permission is illegal, and ask which authorized program or signed client this is for "
               "before writing the report."),
    "price": ("🔎 What should I charge?",
              "Help the owner price this fairly. Lay out the cost pieces (materials, labor hours x "
              "rate, overhead, a healthy profit margin), show a low/typical/high range, and explain "
              "the reasoning in plain language so the owner can defend the number. Note where a "
              "local market check would sharpen it. Do not pretend to know local rates you weren't given."),
}


def invoice_label(n: int | None) -> str:
    return f"INV-{int(n or 1):03d}"


def build_prompt(kind: str, details: str, business: str = "", now: float | None = None,
                 invoice_no: int | None = None) -> str:
    """Return the Director instruction for a money task. Raises KeyError on an unknown kind.

    `business` is the owner's saved profile (company, name, phone, rate, license...) so the
    deliverable comes out filled in with real details instead of [placeholders].
    """
    _, instruction = EARN_KINDS[kind]
    details = (details or "").strip()
    business = (business or "").strip()
    profile = (f"\n\nThe owner's business details (use these to fill in the document — don't leave "
               f"them as placeholders):\n{business}" if business else "")
    given = f"\n\nDetails for this specific job:\n{details}" if details else (
        "\n\nThe owner gave no job details yet — ask for the 3-4 most important specifics you need, "
        "then show a filled-in example using clearly-marked placeholders.")
    lt = time.localtime(now if now is not None else time.time())
    facts = f"\n\nToday's date is {time.strftime('%B', lt)} {lt.tm_mday}, {lt.tm_year} (use it; never invent a date)."
    if kind == "invoice":
        facts += f" Invoice number: {invoice_label(invoice_no)}."
    return (
        "You are helping the business owner make money. " + instruction + profile + given + facts +
        "\n\nWrite the finished text, ready to copy and send. No preamble, no 'here is' — just the "
        "deliverable. Fill in every detail you were given; only use a [placeholder] for something "
        "genuinely missing. Keep it tight and professional, in plain text that pastes cleanly.")


def kinds() -> list[dict]:
    """For the phone UI: the pickable money tasks."""
    return [{"kind": k, "label": label} for k, (label, _) in EARN_KINDS.items()]
