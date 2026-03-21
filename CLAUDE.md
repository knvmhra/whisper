# Voice Bridge

Mac-side voice bridge server for a handheld LLM device. See SPEC.md for full architecture.

## Commands

- `uv sync` — install dependencies
- `uv run main.py` — start server on 0.0.0.0:8000
- `curl -X POST http://localhost:8000/voice -F "audio=@test_whisper.m4a" -o response.mp3` — test full pipeline
- `afplay response.mp3` — play result

## Code Layout

- `main.py` — FastAPI server, three endpoints (/voice, /transcribe, /tts)
- `audio.py` — STT (mlx-whisper) and TTS (OpenAI API)
- `llm.py` — LLM call, temporary Anthropic SDK stand-in for nanoclaw

## Conventions

- Endpoints use plain `def` (not `async def`) so FastAPI runs them in a threadpool, avoiding event loop blocking from whisper inference.
- `llm.py` is the nanoclaw swap point. Keep the `get_response(str) -> str` interface stable.
- LLM system prompt bans markdown/formatting — output is spoken, not read.
- API keys come from shell env vars, not .env files.
- `WHISPER_MODEL=mlx-community/whisper-tiny` for fast dev iteration (default model is ~3GB).
