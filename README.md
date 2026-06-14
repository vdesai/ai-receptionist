# Norwalk AI Receptionist (missed-call text-back)

When a customer calls a business and no one picks up, this catches the call,
texts the customer back instantly, has a short AI conversation to capture what
they need, and texts the lead straight to the owner's phone.

## What you need (one-time, ~30 min)
1. **Anthropic API key** — console.anthropic.com
2. **Twilio account + a phone number** — console.twilio.com (a US number is ~$1/mo;
   trial credit covers your first tests). Grab your **Account SID** and **Auth Token**.

## Setup
```bash
cd ai-receptionist
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env — fill in the keys, your Twilio number, and OWNER_PHONE (your own cell to test)
```

## Run it (local test)
```bash
# terminal 1 — start the app
uvicorn app:app --reload --port 8000

# terminal 2 — expose it to the internet so Twilio can reach it
ngrok http 8000          # copy the https://....ngrok URL it prints
```

Then in the Twilio console, open your phone number's settings:
- **A call comes in** → Webhook → `https://YOUR-NGROK-URL/voice` (HTTP POST)
- **A message comes in** → Webhook → `https://YOUR-NGROK-URL/sms` (HTTP POST)

## Try it
1. From your cell phone, **call your Twilio number**. You'll hear the greeting,
   then get a text a second later.
2. **Text back** like a real customer ("my water heater is leaking, I'm in Norwalk").
3. Watch the AI ask for your name + details, then a **lead summary lands on
   OWNER_PHONE**.

That's the whole product. For a real customer, the only change is: the business
sets their phone to *forward-when-no-answer* to your Twilio number, and you set
`OWNER_PHONE` to their cell.

## Files
- `app.py` — the two webhooks Twilio calls (`/voice`, `/sms`)
- `brain.py` — Claude decides what to text back + extracts the lead
- `store.py` — remembers each caller's conversation
