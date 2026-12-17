"""Settings from environment variables or the .env file. Everything is free and optional."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:  # python-dotenv is optional
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except Exception:
    pass


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


@dataclass
class Settings:
    # One free Groq key powers both speech-to-text and the AI explanation. https://console.groq.com/keys
    groq_key: str = _env("GROQ_API_KEY") or _env("LLM_API_KEY")

    # Speech-to-text for recordings: auto | groq | local | off
    stt_engine: str = _env("STT_ENGINE", "auto")
    groq_stt_model: str = _env("GROQ_STT_MODEL", "whisper-large-v3-turbo")
    whisper_model: str = _env("WHISPER_MODEL", "small")     # offline option: tiny | base | small | medium
    whisper_device: str = _env("WHISPER_DEVICE", "cpu")
    whisper_compute: str = _env("WHISPER_COMPUTE", "int8")

    # AI explanation (optional). Groq by default, or Ollama offline (LLM_BASE_URL=http://localhost:11434/v1)
    llm_base_url: str = _env("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    llm_model: str = _env("LLM_MODEL", "openai/gpt-oss-120b")

    max_upload_mb: int = int(_env("MAX_UPLOAD_MB", "25"))
    allowed_origins: str = _env("ALLOWED_ORIGINS", "*")

    @property
    def llm_api_key(self) -> str:
        return self.groq_key if "groq.com" in self.llm_base_url else _env("LLM_API_KEY")


settings = Settings()
