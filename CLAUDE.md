# Voice Bridge

Mac-side voice bridge server for a handheld LLM device. See SPEC.md for full architecture.

## Commands

- `uv sync` — install dependencies
- `uv run src/main.py` — start server on 0.0.0.0:8000
- `curl -X POST http://localhost:8000/voice -F "audio=@test_whisper.m4a" -o response.mp3` — test full pipeline
- `afplay response.mp3` — play result
- `uv run python src/talk.py` — push-to-talk voice client (hold Right Option to speak)

## Code Layout

- `src/main.py` — FastAPI server, three endpoints (/voice, /transcribe, /tts)
- `src/audio.py` — STT (mlx-whisper) and TTS (OpenAI API)
- `src/llm.py` — LLM call, POSTs transcript to nanoclaw voice channel
- `src/talk.py` — Mac push-to-talk client, records mic on Right Option and calls /voice endpoint

## Conventions

- Endpoints use plain `def` (not `async def`) so FastAPI runs them in a threadpool, avoiding event loop blocking from whisper inference.
- `llm.py` calls nanoclaw's voice channel (`NANOCLAW_URL`, default `http://localhost:3002/message`). Keep the `get_response(str) -> str` interface stable.
- LLM system prompt lives in nanoclaw's group memory, not here.
- API keys come from shell env vars, not .env files.
- `WHISPER_MODEL=mlx-community/whisper-tiny` for fast dev iteration (default model is ~3GB).
