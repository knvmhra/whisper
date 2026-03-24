# Voice Bridge

Mac-side voice bridge for [nanoclaw](https://github.com/qwibitai/nanoclaw). Handles the audio modality — speech-to-text (mlx-whisper, local) and text-to-speech (OpenAI API) — while nanoclaw handles the agent.

```
[Hold Right Option] → mic → mlx-whisper → nanoclaw agent → OpenAI TTS → speaker
```

## How it works

**From nanoclaw's perspective:** the push-to-talk skill adds a voice channel that listens on HTTP. It receives transcript text, routes it through the agent pipeline like any other channel message, and returns the response as text.

**From the bridge's perspective:** it records audio, transcribes it locally with mlx-whisper, POSTs the transcript to nanoclaw's voice channel, receives the agent's text response, converts it to speech with OpenAI TTS, and plays it back.

## Requirements

- macOS with Apple Silicon
- Python 3.13+
- [uv](https://github.com/astral-sh/uv)
- [ffmpeg](https://ffmpeg.org/)
- A running nanoclaw instance with the [push-to-talk skill](https://github.com/knvmhra/nanoclaw/tree/skill/add-push-to-talk) installed
- `OPENAI_API_KEY` env var (for TTS)

## Setup

```bash
brew install uv ffmpeg
uv sync
```

First run downloads the whisper model (~3GB). Set `WHISPER_MODEL=mlx-community/whisper-tiny` for faster iteration.

## Usage

Start the bridge server:

```bash
uv run src/main.py
```

In another terminal, start the push-to-talk client:

```bash
uv run python src/talk.py
```

Hold **Right Option**, speak, release. You'll hear the response.

Your terminal app needs Accessibility permission (System Settings > Privacy & Security > Accessibility) for global hotkey detection.

## Configuration

| Env var | Default | Description |
|---------|---------|-------------|
| `NANOCLAW_URL` | `http://localhost:3002/message` | Nanoclaw voice channel endpoint |
| `WHISPER_MODEL` | `mlx-community/whisper-large-v3-mlx` | MLX whisper model |
| `TTS_MODEL` | `gpt-4o-mini-tts` | OpenAI TTS model |
| `TTS_VOICE` | `coral` | TTS voice (alloy, ash, ballad, coral, echo, fable, nova, onyx, sage, shimmer) |
| `TTS_SPEED` | `1.0` | TTS speed (0.25–4.0) |

## Server Endpoints

The bridge also exposes individual endpoints for testing:

```bash
# Full pipeline: audio in → spoken response out
curl -X POST http://localhost:8000/voice -F "audio=@recording.m4a" -o response.mp3

# Transcription only
curl -X POST http://localhost:8000/transcribe -F "audio=@recording.m4a"

# TTS only
curl -X POST http://localhost:8000/tts -H "Content-Type: application/json" -d '{"text":"Hello"}' -o output.mp3
```
