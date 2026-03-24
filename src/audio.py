import os

import mlx_whisper
from openai import OpenAI

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "mlx-community/whisper-large-v3-mlx")
TTS_MODEL = os.getenv("TTS_MODEL", "gpt-4o-mini-tts")
TTS_VOICE = os.getenv("TTS_VOICE", "coral")
TTS_SPEED = float(os.getenv("TTS_SPEED", "1.0"))

openai_client = OpenAI()


def transcribe(audio_path: str) -> str:
    result = mlx_whisper.transcribe(audio_path, path_or_hf_repo=WHISPER_MODEL)
    return result["text"].strip()


def text_to_speech(text: str) -> bytes:
    with openai_client.audio.speech.with_streaming_response.create(
        model=TTS_MODEL,
        voice=TTS_VOICE,
        input=text,
        instructions="Speak naturally and conversationally.",
        speed=TTS_SPEED,
        response_format="mp3",
    ) as response:
        return response.read()
