import os

from anthropic import Anthropic

LLM_MODEL = os.getenv("LLM_MODEL", "claude-sonnet-4-20250514")

SYSTEM_PROMPT = """\
You are a helpful voice assistant. Respond conversationally and concisely.
Keep responses brief — ideally 1-3 sentences unless the user asks for detail.
Never use markdown, bullet points, numbered lists, or any formatting.
Never say "as an AI" or similar disclaimers.
Speak naturally as if in conversation.\
"""

client = Anthropic()


def get_response(transcript: str) -> str:
    message = client.messages.create(
        model=LLM_MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": transcript}],
    )
    return message.content[0].text
