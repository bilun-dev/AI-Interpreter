# AI Interpreter — Real-Time EN ↔ VI Translation

A proof-of-concept desktop tool that listens to speech and translates between English and Vietnamese in near real-time. Built for OnPoint's Assignment — Problem 1: The AI Interpreter.

---

## The Problem

Hiring a cabin interpreter costs up to **$1,000 per two-hour session**. For frequent internal events — town halls, all-hands, cross-team syncs — that adds up fast. This tool replaces that with a **$2.76 API call**.

---

## What It Does

You speak. It transcribes. It translates. That's it.

- Speak in **English** → Vietnamese appears on screen
- Speak in **Vietnamese** → English appears on screen
- Both languages shown side by side in real time
- No manual switching — it detects the language automatically

---

## How to Run It

**1. Install dependencies**

```bash
pip install assemblyai google-cloud-translate PyQt6
```

**2. Set up Google Cloud credentials**

```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your-key.json"
```

**3. Start the app**

```bash
python3 UI.py
```

A window opens with two columns — English on the left, Vietnamese on the right. Hit **Start**, speak into your mic, and translations appear within ~1.5 seconds.

---

## How It Works

Three components, each doing one job:

**`UI.py`** — PyQt6 desktop UI. Starts the STT session, displays transcripts in real time, and shows translations as they arrive. Runs STT and translation in background threads so the UI never freezes.

**`translator.py`** — Singleton Google Cloud Translation client. Initialises once on import and reuses the connection on every call, avoiding reconnection overhead.

**`en_to_vi.py` / `vi_to_en.py`** — Terminal versions for testing. `en_to_vi.py` handles EN → VI using AssemblyAI's `u3-rt-pro` model. `vi_to_en.py` handles VI → EN using `whisper-rt`.

```
Mic → AssemblyAI Whisper-RT → Language detected ("en" or "vi")
    → ThreadPoolExecutor (4 workers) → Google Cloud Translate
    → msg_queue → PyQt6 UI (English column | Vietnamese column)
```

STT and translation run in separate threads. The microphone never stops listening while Google Cloud is processing.

---

## Cost Estimate (2-hour session)

| Service | Model | Rate | Usage | Cost |
|---|---|---|---|---|
| AssemblyAI | Whisper-RT | $0.30 / hr | 2 hours | $0.60 |
| Google Cloud | Translation API | $20 / 1M chars | ~108K chars | $2.16 |
| **Total** | | | | **$2.76** |

Compared to $1,000 for a human interpreter — **99.7% cost reduction**.

---

## Limitations

- **Translation fires after each completed sentence** — ~0.5–1s gap between speech ending and translation appearing. Near real-time, not instant.
- **One speaker at a time** — no speaker diarisation, so overlapping voices produce mixed transcripts.
- **Requires internet** — both APIs need a stable connection. No offline fallback.
- **POC-grade error handling** — no auto-reconnect, no session logging, no crash recovery.
- **Model trade-off** — some higher-accuracy models don't support Vietnamese yet.
- **UI scope** — PyQt6 was chosen for speed of development. A web-based UI would be better for production.

---

## What I'd Do With More Time

- Add speaker diarisation so you can tell who said what
- Export the full transcript + translations as a PDF after each session
- Build a web version so it runs in a browser without installation
- Add confidence scores next to each translation
- Auto-reconnect if either API drops mid-session

---

## Files

```
UI.py           — desktop app, run this for the full experience
translator.py   — Google Cloud translation wrapper (shared by all files)
en_to_vi.py          — EN → VI terminal version (AssemblyAI u3-rt-pro)
vi_to_en.py         — VI → EN terminal version (AssemblyAI whisper-rt)
README.md       — this file
```

---

## Agentic Coding Journey

I used AI (Claude) as a development assistant throughout this build — not as something that wrote the project for me. It was useful for comparing STT and translation model options, generating boilerplate, debugging issues, and looking up library patterns quickly. I verified everything against official documentation.

The most useful moment: I used AI to reason through how to keep transcription responsive while running translation in the background. It suggested a ThreadPoolExecutor approach. I traced the threading model, understood the queue behaviour, and validated the API usage before committing to the design.

My approach — use AI to accelerate exploration, but understand the architecture, trade-offs, and technical decisions behind the final system.

---

## GitHub

[github.com/bilun-dev](https://github.com/bilun-dev)