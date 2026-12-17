"""Satark server.

Run:  python -m uvicorn app.main:app --port 8000    then open http://localhost:8000
"""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import transcribe as stt_mod
from .config import settings
from .engine.detector import Detector
from .engine.llm import LLMAnalyzer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
log = logging.getLogger("satark")
WEB = Path(__file__).resolve().parents[1] / "web"

detector = Detector.load()
llm = LLMAnalyzer.from_settings(settings)
stt = stt_mod.create(settings)


@asynccontextmanager
async def lifespan(_app):
    if isinstance(stt, stt_mod.LocalWhisper):
        asyncio.get_running_loop().run_in_executor(None, stt.load)  # big model loads in the background
    log.info("Satark ready. Speech-to-text: %s. AI explanation: %s",
             stt.name if stt else "NOT SET UP (add GROQ_API_KEY to .env)", "on" if llm else "off")
    log.info("Open http://localhost:8000 in Chrome or Edge")
    yield


app = FastAPI(title="Satark", lifespan=lifespan)


@app.exception_handler(Exception)
async def _any_error(_req, e: Exception):
    # show the real reason in the app and in the terminal instead of a bare "500"
    log.exception("server error")
    return JSONResponse({"error": "server_error", "detail": f"{type(e).__name__}: {e}"[:300]}, status_code=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.allowed_origins.split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def _stt_status() -> str:
    if stt is None:
        return "off"
    if stt.ready:
        return "on"
    return "error" if getattr(stt, "error", None) else "loading"


@app.get("/api/health")
async def health():
    return {"ok": True, "stt": _stt_status(), "stt_name": stt.name if stt else None, "ai": llm is not None}


async def _analyse(lines: list[tuple[str, float]]) -> dict:
    s = detector.new_session()
    for text, t in lines:
        s.add(text, "caller", t)
    if llm and s.utts:
        s.set_llm(await llm.analyze([(u.who, u.text) for u in s.utts]))
    return s.summary()


@app.post("/api/analyze-audio")
async def analyze_audio(file: UploadFile = File(...), lang: str = Form("hi")):
    """Recording in -> transcript, risk score, scam type and the reasons it is dangerous."""
    if stt is None:
        return JSONResponse({"error": "stt_off"}, status_code=503)
    if not stt.ready:
        return JSONResponse({"error": "stt_loading"}, status_code=503)
    data = await file.read()
    if not data:
        return JSONResponse({"error": "empty"}, status_code=400)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        return JSONResponse({"error": "too_big", "max_mb": settings.max_upload_mb}, status_code=413)
    try:
        if isinstance(stt, stt_mod.GroqSTT):
            segs = await stt.transcribe(data, file.filename or "audio.wav", lang)
        else:
            segs = await asyncio.to_thread(stt.transcribe_sync, data, lang)
    except Exception as e:
        log.warning("transcription failed: %s", e)
        return JSONResponse({"error": "stt_failed", "detail": str(e)[:300]}, status_code=502)
    if not segs:
        return JSONResponse({"error": "no_speech"}, status_code=422)
    try:
        summary = await _analyse([(s.text, s.start) for s in segs])
    except Exception as e:
        log.exception("analysis failed")
        return JSONResponse({"error": "analysis_failed", "detail": f"{type(e).__name__}: {e}"[:300]}, status_code=500)
    return {"transcript": [{"t": s.start, "text": s.text} for s in segs], "summary": summary,
            "stt": stt.name, "ai": llm is not None}


class TextIn(BaseModel):
    text: str


@app.post("/api/analyze-text")
async def analyze_text(body: TextIn):
    """Same analysis for a pasted transcript (one sentence per line)."""
    lines = [ln.strip() for ln in body.text.splitlines() if ln.strip()]
    if not lines:
        return JSONResponse({"error": "empty"}, status_code=400)
    summary = await _analyse([(ln, float(i)) for i, ln in enumerate(lines)])
    return {"transcript": [{"t": float(i), "text": ln} for i, ln in enumerate(lines)], "summary": summary, "ai": llm is not None}


def _page(name: str):
    async def page():
        return FileResponse(WEB / f"{name}.html")
    return page


for _name in ("app", "privacy", "terms"):
    app.add_api_route(f"/{_name}", _page(_name), methods=["GET"], include_in_schema=False)

app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
