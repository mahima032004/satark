"""Turn a call recording into text (Hindi, Hinglish or English). Both options are free.

1. Groq Whisper (recommended): set GROQ_API_KEY in .env. Fast and very good at Hindi.
   Free key: https://console.groq.com/keys
2. Whisper on your own laptop (offline): pip install -r requirements-offline.txt
   The first run downloads the model once.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass

import httpx

log = logging.getLogger("satark.stt")

# Whisper sometimes "hears" these on silence or noise
_NOISE = {"धन्यवाद", "धन्यवाद।", "thank you", "thank you.", "thanks for watching", "सब्सक्राइब", "subscribe", "you", "बहुत बहुत धन्यवाद"}


@dataclass
class Segment:
    start: float
    text: str


def _clean(segs: list[Segment]) -> list[Segment]:
    out = []
    for s in segs:
        t = s.text.strip()
        if t and t.lower() not in _NOISE:
            out.append(Segment(round(s.start, 1), t))
    return out


class GroqSTT:
    name = "Groq Whisper"

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
        self.client = httpx.AsyncClient(timeout=120)
        self.ready = True

    async def transcribe(self, data: bytes, filename: str, lang: str) -> list[Segment]:
        # Groq accepts flac, mp3, mp4, mpeg, mpga, m4a, ogg, wav, webm. WhatsApp .opus notes are ogg inside.
        if filename.lower().endswith(".opus"):
            filename = filename[:-5] + ".ogg"
        form = {"model": self.model, "response_format": "verbose_json", "temperature": "0"}
        if lang in ("hi", "en"):
            form["language"] = lang
        r = await self.client.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            data=form,
            files={"file": (filename or "audio.wav", data)},
        )
        if r.status_code != 200:
            raise RuntimeError(f"Groq speech-to-text error {r.status_code}: {r.text[:200]}")
        j = r.json()
        segs = [Segment(float(s.get("start", 0)), s.get("text", "")) for s in (j.get("segments") or [])]
        if not segs and j.get("text"):
            segs = [Segment(0.0, j["text"])]
        return _clean(segs)


class LocalWhisper:
    def __init__(self, model_size: str, device: str, compute: str):
        self.model_size = model_size
        self.device = device
        self.compute = compute
        self.model = None
        self.ready = False
        self.error: str | None = None

    @property
    def name(self) -> str:
        return f"Whisper {self.model_size} (offline)"

    def load(self):
        try:
            from faster_whisper import WhisperModel

            log.info("loading %s, the first run downloads it...", self.name)
            self.model = WhisperModel(self.model_size, device=self.device, compute_type=self.compute)
            self.ready = True
            log.info("offline speech-to-text ready")
        except Exception as e:
            self.error = str(e)
            log.warning("offline whisper unavailable: %s", e)

    def transcribe_sync(self, data: bytes, lang: str) -> list[Segment]:
        segments, _ = self.model.transcribe(
            io.BytesIO(data), language=lang if lang in ("hi", "en") else None, beam_size=1,
            vad_filter=True, condition_on_previous_text=False,
        )
        segs = [Segment(s.start, s.text) for s in segments if s.no_speech_prob < 0.6]
        return _clean(segs)


def create(s):
    """Pick the speech-to-text engine from settings. Returns None when nothing is set up."""
    if s.stt_engine in ("groq", "auto") and s.groq_key:
        return GroqSTT(s.groq_key, s.groq_stt_model)
    if s.stt_engine in ("local", "auto"):
        try:
            import faster_whisper  # noqa: F401

            return LocalWhisper(s.whisper_model, s.whisper_device, s.whisper_compute)
        except ImportError:
            pass
    return None
