# Voice Bridge Server

Mac-side server for a handheld voice-only LLM device. Accepts audio, transcribes with mlx-whisper, gets a response from Claude, converts to speech with OpenAI TTS, returns audio.

See [SPEC.md](SPEC.md) for full project architecture and roadmap.

## Requirements

- macOS with Apple Silicon
- Python 3.13+
- [uv](https://github.com/astral-sh/uv) — Python package manager
- [ffmpeg](https://ffmpeg.org/) — required by mlx-whisper for audio decoding
- `OPENAI_API_KEY` — for TTS (gpt-4o-mini-tts)
- `ANTHROPIC_API_KEY` — for LLM (Claude, temporary until nanoclaw integration)

## Setup

Install system dependencies:

```bash
brew install uv ffmpeg
```

Export API keys in your shell (add to your `.zshrc` or equivalent):

```bash
export OPENAI_API_KEY=sk-...
export ANTHROPIC_API_KEY=sk-ant-...
```

Install Python dependencies:

```bash
uv sync
```

First run downloads the whisper model (~3GB). Set `WHISPER_MODEL=mlx-community/whisper-tiny` for faster dev iteration.

## Run

```bash
uv run main.py
```

Server starts on `0.0.0.0:8000`.

## Usage

Record a test audio file (e.g. using QuickTime Player > File > New Audio Recording, or `brew install sox` then `rec test.wav`). Then:

```bash
# Full pipeline: audio in, spoken response out
curl -X POST http://localhost:8000/voice -F "audio=@your_recording.m4a" -o response.mp3
afplay response.mp3

# Transcription only
curl -X POST http://localhost:8000/transcribe -F "audio=@your_recording.m4a"

# TTS only
curl -X POST http://localhost:8000/tts -H "Content-Type: application/json" -d '{"text":"Hello"}' -o output.mp3
```

Accepts wav, mp3, m4a, and other formats supported by ffmpeg.
