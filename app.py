"""Missed-call text-back AI receptionist.

Flow:
  1. A customer calls the business and gets no answer, so the call forwards to
     our Twilio number  ->  Twilio hits POST /voice.
  2. We play a short "sorry we missed you, texting you now" message and fire off
     the first SMS to the caller.
  3. The customer texts back  ->  Twilio hits POST /sms  ->  Claude replies and
     collects the lead. When the lead is complete, we text it to the owner.

Run locally:
  uvicorn app:app --reload --port 8000
Then expose it with: ngrok http 8000  (point Twilio webhooks at the ngrok URL).
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response
from twilio.rest import Client

import brain
import store

load_dotenv()

TWILIO_NUMBER = os.environ["TWILIO_NUMBER"]
OWNER_PHONE = os.environ["OWNER_PHONE"]
BUSINESS_NAME = os.getenv("BUSINESS_NAME", "our company")

_twilio = Client(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"])

app = FastAPI()

EMPTY_TWIML = '<?xml version="1.0" encoding="UTF-8"?><Response/>'


def _send_sms(to: str, body: str) -> None:
    _twilio.messages.create(to=to, from_=TWILIO_NUMBER, body=body)


@app.get("/")
def health():
    return {"status": "ok", "business": BUSINESS_NAME}


@app.post("/voice")
async def voice(request: Request):
    """A missed call landed here. Greet briefly, then text the caller."""
    form = await request.form()
    caller = form.get("From")

    if caller:
        store.reset(caller)
        first = brain.first_message(BUSINESS_NAME)
        store.append(caller, "assistant", first)
        try:
            _send_sms(caller, first)
        except Exception as e:
            print(f"[voice] failed to send first SMS to {caller}: {e}")

    twiml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Response><Say voice="Polly.Joanna">'
        f"Thanks for calling {BUSINESS_NAME}. Sorry we missed you. "
        "We are texting you right now so we can help. Talk soon."
        "</Say><Hangup/></Response>"
    )
    return Response(content=twiml, media_type="application/xml")


@app.post("/sms")
async def sms(request: Request):
    """The caller texted back. Let Claude handle it and capture the lead."""
    form = await request.form()
    caller = form.get("From")
    body = form.get("Body", "")

    if not caller:
        return Response(content=EMPTY_TWIML, media_type="application/xml")

    store.append(caller, "user", body)
    result = brain.respond(store.history(caller), BUSINESS_NAME)
    reply = result["reply"]
    store.append(caller, "assistant", reply)

    try:
        _send_sms(caller, reply)
    except Exception as e:
        print(f"[sms] failed to reply to {caller}: {e}")

    if result.get("lead_complete") and not store.is_done(caller):
        summary = result.get("lead_summary") or "New lead (see conversation)"
        try:
            _send_sms(OWNER_PHONE, f"NEW LEAD via AI receptionist:\n{summary}\nCaller: {caller}")
        except Exception as e:
            print(f"[sms] failed to notify owner: {e}")
        store.mark_done(caller)

    return Response(content=EMPTY_TWIML, media_type="application/xml")
