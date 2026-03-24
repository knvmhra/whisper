import os

import httpx

NANOCLAW_URL = os.getenv("NANOCLAW_URL", "http://localhost:3002/message")
TIMEOUT = 120.0


def get_response(transcript: str) -> str:
    resp = httpx.post(NANOCLAW_URL, json={"text": transcript}, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()["text"]
