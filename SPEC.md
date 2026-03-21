# Voice Bridge — Project Spec

## Goal

A handheld, voice-only personal assistant device. User presses a button, speaks, gets a spoken response. The Raspberry Pi is the physical device; this Mac server does all the heavy lifting.

## Full System Architecture

```
[Raspberry Pi 5]                    [Mac Server]                    [External]
 mic + button + speaker              this repo                      APIs
 battery-powered

 record audio ──POST /voice──→ receive audio
                                 │
                                 ├─ mlx-whisper (local)
                                 │   audio → text
                                 │
                                 ├─ nanoclaw (agent)        ───→ Claude API
                                 │   text → response text
                                 │   (currently: Anthropic SDK
                                 │    stand-in in llm.py)
                                 │
                                 ├─ OpenAI TTS API          ───→ OpenAI API
                                 │   response text → audio
                                 │
                                 └─ return audio ──────────→ play audio
```

## Components

### Mac Server (this repo) — DONE

FastAPI server handling the audio pipeline.

| Component | Tech | Status |
|---|---|---|
| HTTP server | FastAPI on 0.0.0.0:8000 | Done |
| Speech-to-text | mlx-whisper (local, Apple Silicon) | Done |
| LLM | Anthropic SDK (temporary) | Done — needs nanoclaw swap |
| Text-to-speech | OpenAI gpt-4o-mini-tts API | Done |

Endpoints:
- `POST /voice` — full pipeline: audio in, audio out
- `POST /transcribe` — audio in, text out
- `POST /tts` — text in, audio out (usable as nanoclaw tool later)

### Nanoclaw Integration — TODO

Replace `llm.py` with nanoclaw as the brain. Nanoclaw is a Node.js agent framework (https://github.com/qwibitai/nanoclaw) that orchestrates Claude agents in containers.

Plan: Add a "voice" channel to nanoclaw. This server sends transcripts to nanoclaw, nanoclaw processes them (with agent capabilities, memory, tools), and has a voice_respond skill that:
1. Optimizes LLM output for speech (raw agent output may be formatted for writing)
2. Calls this server's /tts endpoint to generate audio

The `/tts` endpoint exists as a standalone service for this reason.

### Pi Client — TODO

Raspberry Pi 5 with:
- Microphone for audio input
- Button to trigger recording
- Speaker for playback
- Battery for portability

Software: record audio on button press, POST to Mac server's /voice endpoint, play the returned mp3.

### Conversation Memory — TODO

Currently each request to `llm.py` is stateless. For a personal assistant, need at minimum a rolling conversation history. This may be handled by nanoclaw instead of this server.

## Environment Variables

Required (exported in shell):
- `OPENAI_API_KEY`
- `ANTHROPIC_API_KEY` (temporary, until nanoclaw integration)

Optional:
- `WHISPER_MODEL` (default: `mlx-community/whisper-large-v3-mlx`)
- `TTS_MODEL` (default: `gpt-4o-mini-tts`)
- `TTS_VOICE` (default: `coral`)
- `LLM_MODEL` (default: `claude-sonnet-4-20250514`)

## Hardware

- Mac (Apple Silicon) — server
- Raspberry Pi 5 — handheld device
