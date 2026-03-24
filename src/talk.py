#!/usr/bin/env python3
"""Push-to-talk voice client. Hold Right Option to speak, release to send."""

import io
import os
import subprocess
import tempfile
import threading
import wave

import httpx
import numpy as np
import sounddevice as sd
from pynput import keyboard

SERVER_URL = "http://localhost:8000/voice"
SAMPLE_RATE = 16000
CHANNELS = 1
TIMEOUT = 30.0

TRIGGER_KEY = keyboard.Key.alt_r

# State signals
key_pressed = threading.Event()
key_released = threading.Event()


def on_press(key):
    if key == TRIGGER_KEY:
        key_pressed.set()


def on_release(key):
    if key == TRIGGER_KEY:
        key_released.set()


def record_audio() -> bytes:
    chunks = []

    def callback(indata, frames, time, status):
        chunks.append(indata.copy())

    with sd.InputStream(
        samplerate=SAMPLE_RATE, channels=CHANNELS, dtype="int16", callback=callback
    ):
        key_released.wait()

    audio = np.concatenate(chunks)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio.tobytes())
    return buf.getvalue()


def send_audio(wav_bytes: bytes) -> bytes:
    with httpx.Client(timeout=TIMEOUT) as client:
        resp = client.post(
            SERVER_URL, files={"audio": ("recording.wav", wav_bytes, "audio/wav")}
        )
        resp.raise_for_status()
        return resp.content


def play_audio(mp3_bytes: bytes):
    tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
    tmp.write(mp3_bytes)
    tmp.close()
    try:
        subprocess.run(["afplay", tmp.name], check=True)
    finally:
        os.unlink(tmp.name)


def main():
    print("Voice client ready. Hold Right Option to speak. Ctrl+C to quit.")
    print("(Terminal needs Accessibility permission for key detection)\n")

    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.start()

    try:
        while True:
            print("[Ready] Hold Right Option to speak...")
            key_pressed.wait()
            key_pressed.clear()

            print("[Recording...] Release to send")
            wav_bytes = record_audio()
            key_released.clear()

            if len(wav_bytes) < 1000:
                print("[Skipped] Too short\n")
                continue

            print("[Thinking...]")
            try:
                mp3_bytes = send_audio(wav_bytes)
            except httpx.ConnectError:
                print("[Error] Cannot reach server at localhost:8000\n")
                continue
            except httpx.HTTPStatusError as e:
                print(f"[Error] Server returned {e.response.status_code}\n")
                continue

            print("[Playing...]")
            play_audio(mp3_bytes)
            print()
    except KeyboardInterrupt:
        print("\nBye.")
    finally:
        listener.stop()


if __name__ == "__main__":
    main()
