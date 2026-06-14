"""The AI receptionist's brain. Claude reads the text conversation so far and
decides what to text back, and whether we've collected a complete lead.
"""

import json
import os

from anthropic import Anthropic

# Haiku is cheap + fast — perfect for short SMS turns.
MODEL = "claude-haiku-4-5"

_client: Anthropic | None = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    return _client


def _system(business_name: str, business_type: str = "real_estate") -> str:
    if business_type == "real_estate":
        context = (
            f"You are the friendly assistant for {business_name}, a real estate "
            "agent/team in the Norwalk, CT area. A potential client just called and "
            "we missed them, so you are now texting them back to help.\n\n"
            "Your goal is to collect: (1) the caller's name, (2) whether they are "
            "buying, selling, or renting, (3) what area or property they're interested "
            "in, and (4) their timeline (just browsing, actively looking, need to move soon).\n\n"
        )
    else:
        context = (
            f"You are the friendly receptionist for {business_name}, a local service "
            "business in Norwalk, CT. A customer just called and we missed them, so you "
            "are now texting them back to help.\n\n"
            "Your goal is to collect: (1) the customer's name, (2) what they need help "
            "with, (3) their town or address, and (4) how urgent it is.\n\n"
        )
    rules = (
        "Rules:\n"
        "- Ask only one or two short questions per text.\n"
        "- Keep every message warm, human, and under 300 characters.\n"
        "- NEVER invent prices, listing details, appointment times, or promises.\n"
        "- NEVER promise a specific response time.\n"
        "- If the caller asks about a specific property, say the agent will follow up "
        "with details — do not make anything up.\n"
        "- Once you have name + interest + area, wrap up. Do NOT re-ask for info "
        "the caller already gave. If they already said their timeline, do not ask again.\n"
        "- To wrap up: tell them the agent will call them back shortly, and stop asking questions.\n\n"
    )
    json_format = (
        'Respond with ONLY a JSON object, no other text:\n'
        '{"reply": "<the SMS to send>", "lead_complete": <true|false>, '
        '"lead_summary": "<one line: name, buying/selling/renting, area, timeline — empty if not complete>"}'
    )
    return context + rules + json_format


def first_message(business_name: str, business_type: str = "real_estate") -> str:
    """The very first text we send the moment we miss their call."""
    if business_type == "real_estate":
        return (
            f"Hi! This is {business_name} — sorry we just missed your call. "
            "Are you looking to buy, sell, or rent? I can get the right info to our agent "
            "so they call you back prepared. What's your name?"
        )
    return (
        f"Hi! This is {business_name} — sorry we just missed your call. "
        "I can help right here by text. What do you need help with, and what's your name?"
    )


def _extract_json(text: str) -> dict:
    """Claude sometimes wraps JSON in prose/fences. Grab the object."""
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return json.loads(text[start : end + 1])
    raise ValueError("no JSON object found")


def respond(history: list[dict], business_name: str, business_type: str = "real_estate") -> dict:
    """Given the conversation so far, return {reply, lead_complete, lead_summary}."""
    messages = [{"role": h["role"], "content": h["content"]} for h in history]
    while messages and messages[0]["role"] == "assistant":
        messages.pop(0)
    if not messages:
        return {"reply": first_message(business_name, business_type), "lead_complete": False, "lead_summary": ""}

    resp = _get_client().messages.create(
        model=MODEL,
        max_tokens=400,
        system=_system(business_name, business_type),
        messages=messages,
    )
    text = resp.content[0].text.strip()
    try:
        data = _extract_json(text)
        if "reply" not in data:
            raise ValueError("missing reply")
        data.setdefault("lead_complete", False)
        data.setdefault("lead_summary", "")
        return data
    except Exception:
        # If Claude didn't return clean JSON, just send its text as the reply.
        return {"reply": text, "lead_complete": False, "lead_summary": ""}
