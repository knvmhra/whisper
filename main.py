import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from audio import transcribe, text_to_speech
from llm import get_response

app = FastAPI(title="Voice Bridge")


class TTSRequest(BaseModel):
    text: str


@app.post("/transcribe")
def transcribe_endpoint(audio: UploadFile = File(...)):
    suffix = Path(audio.filename).suffix or ".wav"
    tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    try:
        tmp.write(audio.file.read())
        tmp.close()
        text = transcribe(tmp.name)
        return {"text": text}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": "transcription_failed", "detail": str(e)})
    finally:
        os.unlink(tmp.name)


@app.post("/tts")
def tts_endpoint(req: TTSRequest):
    try:
        audio_bytes = text_to_speech(req.text)
        return Response(content=audio_bytes, media_type="audio/mpeg")
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": "tts_failed", "detail": str(e)})


@app.post("/voice")
def voice_endpoint(audio: UploadFile = File(...)):
    suffix = Path(audio.filename).suffix or ".wav"
    tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    try:
        tmp.write(audio.file.read())
        tmp.close()
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": "upload_failed", "detail": str(e)})

    try:
        transcript = transcribe(tmp.name)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": "transcription_failed", "detail": str(e)})

    try:
        response_text = get_response(transcript)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": "llm_failed", "detail": str(e)})

    try:
        audio_bytes = text_to_speech(response_text)
        return Response(content=audio_bytes, media_type="audio/mpeg")
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": "tts_failed", "detail": str(e)})
    finally:
        os.unlink(tmp.name)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
