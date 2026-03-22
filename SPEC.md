# Voice Bridge — Project Spec

## Goal

A handheld, voice-only personal assistant. User presses a button, speaks, gets a spoken response. Raspberry Pi is the physical device; a Mac server does the heavy lifting.

## Architecture

```
[Raspberry Pi 5]          [Mac Server]                     [Nanoclaw]
 mic + button + speaker    voice-bridge (this repo)         agent framework

 record audio ─────────→  POST /voice
                            ├─ transcribe (mlx-whisper)
                            ├─ POST transcript ──────────→  voice channel
                            │                                ├─ agent processing
                            │                                └─ response text
                            ├─ TTS (OpenAI API) ←────────── plain text, no formatting
                            └─ return mp3 ──────────────→  play audio
```

Pi ↔ Mac connected via Tailscale (encrypted mesh VPN, stable hostnames, works across any network). Mac runs both voice-bridge and nanoclaw.

## Components

### Voice Bridge Server (this repo)

FastAPI server handling audio I/O and pipeline orchestration.

| Component | Tech | Status |
|---|---|---|
| HTTP server | FastAPI on 0.0.0.0:8000 | Done |
| Speech-to-text | mlx-whisper (local, Apple Silicon) | Done |
| LLM | Anthropic SDK stand-in in `llm.py` | Done — swap for nanoclaw |
| Text-to-speech | OpenAI gpt-4o-mini-tts | Done |

Endpoints:
- `POST /voice` — full pipeline: audio in → transcribe → LLM → TTS → audio out
- `POST /transcribe` — audio in → text out
- `POST /tts` — text in → audio out

### Nanoclaw Voice Channel

Nanoclaw needs an `add-voice` skill that:
- Accepts transcript text via HTTP from this server
- Returns plain text response (no markdown, no formatting — output goes directly to TTS)

**Interface contract (this server's perspective):**
- `llm.py` POSTs transcript text to nanoclaw voice channel endpoint
- Receives plain response text back
- That's it — nanoclaw owns everything else (sessions, memory, tools, agent logic)

**`llm.py` swap:** Currently calls Anthropic SDK directly. When nanoclaw voice channel is ready, `get_response(str) -> str` becomes an HTTP call to nanoclaw instead.

### Pi Client

Raspberry Pi 5 with mic, button, speaker, battery.

Software: record audio on button press, POST to voice-bridge `/voice` endpoint, play returned mp3.

### Networking

Tailscale on both Pi and Mac:
- `tailscale serve 8000` on Mac exposes voice-bridge to the tailnet
- Pi hits Mac's stable Tailscale hostname (e.g. `macbook.tailnet.ts.net`)
- Works from any network, not just same LAN

## Implementation Order

1. ~~Voice bridge server~~ — Done
2. Pi client — get hardware working end-to-end with current Anthropic SDK stand-in
3. Nanoclaw voice channel — add-voice skill, swap `llm.py`
4. Tailscale setup

## Environment Variables

Required (exported in shell):
- `OPENAI_API_KEY` — TTS
- `ANTHROPIC_API_KEY` — temporary, until nanoclaw swap

Optional:
- `WHISPER_MODEL` (default: `mlx-community/whisper-large-v3-mlx`)
- `TTS_MODEL` (default: `gpt-4o-mini-tts`)
- `TTS_VOICE` (default: `coral`)
- `LLM_MODEL` (default: `claude-sonnet-4-20250514`)

## Hardware

- Mac (Apple Silicon) — runs voice-bridge + nanoclaw
- Raspberry Pi 5 — handheld device
