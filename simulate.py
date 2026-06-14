"""Try the AI receptionist right in your terminal — no Twilio, no phone needed.

Pretend you're a customer who just got sent to voicemail. Set ANTHROPIC_API_KEY
in .env, then run:  python simulate.py
"""

import os

from dotenv import load_dotenv

import brain

load_dotenv()
BUSINESS_NAME = os.getenv("BUSINESS_NAME", "Norwalk Premier Realty")
BUSINESS_TYPE = os.getenv("BUSINESS_TYPE", "real_estate")


def main() -> None:
    print(f"\n📞  (ring ring... you called {BUSINESS_NAME} — no answer)\n")

    messages: list[dict] = []
    first = brain.first_message(BUSINESS_NAME, BUSINESS_TYPE)
    messages.append({"role": "assistant", "content": first})
    print(f"🤖  Receptionist: {first}\n")

    while True:
        try:
            user = input("📱  You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n(ended)")
            return
        if not user:
            continue

        messages.append({"role": "user", "content": user})
        result = brain.respond(messages, BUSINESS_NAME, BUSINESS_TYPE)
        reply = result["reply"]
        messages.append({"role": "assistant", "content": reply})
        print(f"\n🤖  Receptionist: {reply}\n")

        if result.get("lead_complete"):
            print("=" * 55)
            print("✅  LEAD CAPTURED — this text would go to the agent's phone:")
            print(f"    {result.get('lead_summary')}")
            print("=" * 55)
            return


if __name__ == "__main__":
    main()
