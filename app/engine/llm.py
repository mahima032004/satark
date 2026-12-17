"""Layer 3: an AI model reads the whole transcript and judges it (optional, free).

Works with any OpenAI-compatible chat endpoint:
  * Groq free tier  -> LLM_BASE_URL=https://api.groq.com/openai/v1   (fast, needs a free API key)
  * Ollama, offline -> LLM_BASE_URL=http://localhost:11434/v1         (no key, runs on your laptop)
If nothing is configured, Satark still works with Layers 1 + 2.

Groq retires models from time to time (llama-3.3-70b-versatile was shut down on 16 Aug 2026), so a
model that stops answering is skipped and the next one in the list is used automatically.
"""
from __future__ import annotations

import json
import logging
import re

import httpx

log = logging.getLogger("satark.llm")

GROQ_MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
RETIRED = {"llama-3.3-70b-versatile", "llama-3.1-8b-instant", "llama3-70b-8192", "llama3-8b-8192", "mixtral-8x7b-32768",
           "qwen/qwen3-32b", "deepseek-r1-distill-llama-70b", "meta-llama/llama-4-scout-17b-16e-instruct"}
SCAM_TYPES = ["digital_arrest", "extortion", "otp_kyc", "remote_access", "family_emergency", "lure", "refund_trick", "authority_money", "none"]

SYSTEM = f"""You are Satark, a phone-scam detector for Indian users. You get the transcript of a phone call made by
speech-to-text. It may be Hindi (Devanagari), Hinglish (Roman) or English, and it WILL contain spelling mistakes and
wrong words: read it the way it sounds (e.g. "ड्रक्टे" may be "drugs", "लाक" may be "लाख", "सीबीआइ" is "CBI").
Decide how likely it is that the CALLER is a fraudster.

Strong scam signs: pretending to be police / CBI / ED / customs / courier / RBI / bank / telecom / TRAI / army;
saying drugs, a parcel, a case, an FIR or a crime is linked to the person; threats of arrest, jail, "digital arrest",
shame or harm; asking for money to "settle" or "close" a case or to avoid trouble; asking to keep it secret, not hang up,
or stay on a video call; urgency; asking for OTP, PIN, CVV, card number, passwords or an SMS code; asking to install
AnyDesk / an APK / share the screen or click a link; asking to move money to a "safe" or "verification" account;
lottery, prize, loan, job or investment offers that need a fee first; a relative or friend in trouble asking for money
from a new number; "money sent to you by mistake, send it back"; kidnapping or blackmail.
Genuine signs: reminders that say never share OTP; pay only in the official app, website, office or branch; delivery
or ride OTP given at the door; family and friends chatting; appointments. Do not raise risk only because a word like
police, bank or OTP appears.

Reply with ONLY one JSON object, no other text:
{{"risk": <integer 0-100>,
 "scam_type": one of {json.dumps(SCAM_TYPES)},
 "reason_hi": "<two short sentences in simple Hindi (Devanagari): how dangerous the call is and why>",
 "reason_en": "<the same two sentences in simple English>",
 "dangerous_lines": [up to 5 items, only the caller's lines that are dangerous:
   {{"quote": "<copy the words from the transcript exactly as written>",
     "tactic_hi": "<2 to 6 word name of the trick in Hindi>", "tactic_en": "<2 to 6 word name in English>",
     "why_hi": "<one simple Hindi sentence: why this line is dangerous>", "why_en": "<the same in English>"}}],
 "warning_hi": "<if risk >= 60: a warning to the user in simple Hindi, max 25 words; else empty string>"}}"""


class LLMAnalyzer:
    def __init__(self, base_url: str, api_key: str, models: list[str], timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.models = models
        self.client = httpx.AsyncClient(timeout=timeout)

    @classmethod
    def from_settings(cls, s) -> "LLMAnalyzer | None":
        if not s.llm_base_url:
            return None
        groq = "groq.com" in s.llm_base_url
        if groq and not s.llm_api_key:
            log.info("GROQ key not set: AI layer off")
            return None
        models = [m for m in [s.llm_model] if m and m not in RETIRED]
        if groq:
            models += [m for m in GROQ_MODELS if m not in models]
        if not models:
            return None
        return cls(s.llm_base_url, s.llm_api_key, models)

    @property
    def name(self) -> str:
        host = re.sub(r"^https?://", "", self.base_url).split("/")[0]
        return f"{self.models[0]} @ {host}"

    def _body(self, model: str, transcript: str, json_mode: bool) -> dict:
        body = {
            "model": model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"Call transcript (one line per segment):\n{transcript}\n\nReturn the JSON verdict."},
            ],
        }
        if "gpt-oss" in model:
            body.update({"reasoning_effort": "low", "include_reasoning": False, "max_completion_tokens": 2500})
        else:
            body["max_tokens"] = 900
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        return body

    async def analyze(self, lines: list[tuple[str, str]]) -> dict | None:
        transcript = "\n".join(f"{'CALLER' if who != 'user' else 'USER'}: {text}" for who, text in lines[-40:])
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        for model in list(self.models):
            for json_mode in (True, False):
                try:
                    r = await self.client.post(f"{self.base_url}/chat/completions", json=self._body(model, transcript, json_mode), headers=headers)
                except Exception as e:
                    log.warning("AI call failed (%s): %s", model, e)
                    return None
                if r.status_code == 200:
                    try:
                        content = r.json()["choices"][0]["message"].get("content") or ""
                    except Exception:
                        content = ""
                    d = self._parse(content)
                    if d is not None:
                        if model != self.models[0]:  # remember the model that works
                            self.models.remove(model)
                            self.models.insert(0, model)
                        return d
                    log.warning("AI reply from %s was not valid JSON", model)
                    continue
                err = r.text[:300]
                if r.status_code in (400, 404) and re.search(r"model|decommission|not.?found|does not exist", err, re.I):
                    log.warning("AI model %s is not available, trying the next one: %s", model, err)
                    break  # next model
                if r.status_code == 400 and json_mode:
                    continue  # try again without JSON mode
                log.warning("AI call failed (%s): HTTP %s %s", model, r.status_code, err)
                return None
        log.warning("no AI model answered; continuing with rules + classifier")
        return None

    @staticmethod
    def _parse(content: str) -> dict | None:
        m = re.search(r"\{.*\}", content, re.S)
        if not m:
            return None
        try:
            d = json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
        try:
            d["risk"] = max(0, min(100, int(float(d.get("risk", 0)))))
        except (TypeError, ValueError):
            return None
        d["scam_type"] = str(d.get("scam_type") or "none")
        for k in ("reason_hi", "reason_en", "warning_hi"):
            d[k] = str(d.get(k) or "")
        lines = []
        for x in d.get("dangerous_lines") or []:
            if isinstance(x, dict) and str(x.get("quote") or "").strip():
                lines.append({k: str(x.get(k) or "").strip() for k in ("quote", "tactic_hi", "tactic_en", "why_hi", "why_en")})
        d["dangerous_lines"] = lines[:5]
        d["red_flags"] = [x["tactic_en"] for x in lines if x["tactic_en"]][:4]
        return d
