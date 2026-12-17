# सतर्क Satark

Satark listens to a phone call recording and tells you how dangerous it is, which lines are dangerous, and why. It works in Hindi, Hinglish and English. It is free and open source.

It does two things:

1. **Audio check.** Upload a call recording or WhatsApp voice note, or hold the phone near the laptop and let Satark listen. You get a risk score out of 100, the scam type, every dangerous line with the reason it is dangerous, what to do next, and the full transcript.
2. **Demo calls.** Six calls: four real Indian scam scripts (digital arrest, SIM KYC / OTP, son's-voice emergency, part-time task job) and two genuine calls (bank reminder, delivery OTP), played like a phone call so you can watch Satark react line by line.

Made by **Mahima Yadav** (mahimayadav6627@gmail.com, GitHub [mahima032004](https://github.com/mahima032004)). Suggestions, bugs, or want to contribute? Open an issue or send an email.

---

## Run it on your laptop (Windows)

You need **Python 3.10 or newer** (python.org, tick "Add Python to PATH" while installing) and **Google Chrome**.

1. **Unzip** `Satark.zip` anywhere, for example on the Desktop.
2. **Get a free Groq key** (used to turn the audio into text): go to https://console.groq.com/keys, sign in with Google, click **Create API Key**, copy it.
3. **Double-click `run.bat`.** The first time it installs everything (2 to 3 minutes) and creates a file called `.env`. Close the window when the site opens.
4. **Open `.env`** with Notepad and paste your key after `GROQ_API_KEY=`, like `GROQ_API_KEY=gsk_abc123...`. Save.
5. **Double-click `run.bat` again.** Chrome opens http://localhost:8000.
6. **Try it:** click **Demo calls**, pick "Digital arrest", press the green answer button. Then go to **Audio check**, drop in any call recording, and press **Check**.

macOS / Linux: same steps, but run `./run.sh` in a terminal instead of `run.bat`.

### Without internet (optional)
Run `pip install -r requirements-offline.txt` once, then set `STT_ENGINE=local` in `.env`. The first check downloads the Whisper model (about 480 MB); after that, audio check works with no key and no internet.

### If something goes wrong
| You see | Fix |
| --- | --- |
| "Speech-to-text is not set up on the server" | The Groq key is missing in `.env`. Add it and run `run.bat` again. |
| "Microphone blocked" | Click the lock icon left of the address bar, allow Microphone, reload. Use Chrome or Edge. |
| `python` is not recognised | Reinstall Python and tick "Add Python to PATH". |
| Port 8000 already in use | Close the other `run.bat` window and try again. |

Demo calls work even without the key. Only the audio check needs it.

---

## How Satark decides

```
recording -> speech to text (Groq Whisper, or Whisper offline)
          -> 1. rules: 990+ Hindi / Hinglish / English scam patterns in 18 tactics, tolerant of
                speech-to-text spelling mistakes, plus combinations (threat + "pay to settle" = extortion)
          -> 2. a text classifier (scikit-learn: character + word n-grams, calibrated linear SVM),
                trained on 18,000 scam and genuine call snippets with speech-to-text style noise
          -> 3. AI judge (Groq openai/gpt-oss-120b, free key): reads the whole call, even with
                wrong spellings, and explains each dangerous line. Retired models are skipped automatically.
          -> risk score, scam type, dangerous lines with reasons, advice
```

**Accuracy.** On 50 hand-written test calls that were never used while building it (`tests/eval_calls_c.py`), rules + classifier
caught 22 of 25 scams and kept 22 of 25 genuine calls calm (88%; the old version scored 80%). The AI judge comes on top of
that when the Groq key is set. These are written transcripts, not real recordings, so test it on real calls before relying on
any number. Run `python tests/evaluate.py` to check it yourself.

The rules and classifier run on your laptop. The recording is not stored; see `/privacy`.

## Folders
```
app/        FastAPI server: transcribe.py (speech to text), engine/ (rules, classifier, AI)
web/        the website: index.html (landing), app.html (the two tools), privacy, terms
web/data/   lexicon.json (scam patterns + reasons), scenarios.json (demo calls)
data/       training sentences for the classifier
scripts/    build_dataset.py (training data)
tests/      test calls + evaluate.py
docs/       DEPLOY.md (put it online for free), LAUNCH_CHECKLIST.md, PITCH.md
```

## Licence
MIT. See `LICENSE`.
