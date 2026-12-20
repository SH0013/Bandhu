# Export Chats, Import Voices & Clone a Voice

This guide walks through creating your own persona in Bandhu—exporting a WhatsApp conversation, preparing clean voice recordings (your own voice, a relative's, or anyone who consents), importing them into Bandhu, and enabling neural voice cloning.

> **Consent & privacy first:** Only export chats or clone voices with clear permission from the people involved. Keep all personal exports, recordings, and generated indices strictly on your own machine. Bandhu's `.gitignore` excludes `.env`, `data/personas/`, `data/*.db*`, `*.wav`, `*.mp3`, `*.opus`, `*.m4a`, and `*.index` so personal files are not accidentally committed to Git.

---

## Step 1 — Export a WhatsApp chat (optional, for personality & dialect)

WhatsApp chat exports let Bandhu learn a speaker's vocabulary, catchphrases, terms of affection, and conversational rhythm. You can skip this step if you only want to import a voice.

### On iPhone (iOS)
1. Open the chat in **WhatsApp**.
2. Tap the contact's name at the top.
3. Scroll down and tap **Export Chat**.
4. Choose **Without Media** if you only want text (`_chat.txt`), or **Attach Media** if you also want their WhatsApp voice notes (`.opus`).
5. Save or AirDrop the `.zip` archive to your computer and unzip it. You will find `_chat.txt` inside.

### On Android
1. Open the chat in **WhatsApp**.
2. Tap **⋮** (top-right) → **More** → **Export chat**.
3. Choose **Without media** (text only) or **Include media** (text + `.opus` voice notes).
4. Transfer the `.txt` (or `.zip`) file to your computer and unzip it if needed.

> **Tip:** Note the exact speaker name as it appears in `_chat.txt` (for example, the name right before `:` on their messages). You will enter this name when importing so Bandhu extracts only that person's turns.

---

## Step 2 — Export and prepare voice clips

You can record new audio or use existing recordings from:
- **WhatsApp voice notes** (`.opus` files inside an *Attach Media* / *Include media* export)
- **iPhone Voice Memos** (`.m4a` — tap **⋯ → Share → Save to Files** or AirDrop to your computer)
- **Android Recorder** (`.m4a` or `.wav`)
- **Short family videos** (`.mp4` / `.mov` — extract the audio track with `ffmpeg` below)

### What makes a good reference clip
- **Length:** 5 to 15 seconds of continuous speech (around 7–10 seconds works best for IndicF5).
- **Single speaker:** No overlapping voices, TV, or background music.
- **Natural pace:** Everyday conversational tone rather than shouting or whispering.
- **Multiple clips (optional):** For FAISS timbre indexing, uploading 3–5 clean clips improves vocal consistency; the first clip is used as the primary zero-shot reference.

### Convert & trim any audio or video to 24 kHz mono WAV

Install [FFmpeg](https://ffmpeg.org/download.html), then extract a clean 8-second segment (adjust `-ss` start time and `-t` duration):

```sh
# From an audio clip (.opus, .m4a, .mp3) or video (.mp4, .mov):
ffmpeg -ss 00:00:02 -t 8 -i input_clip.m4a -ac 1 -ar 24000 -c:a pcm_s16le ref_24k.wav
```

### Write the verbatim transcript (required for IndicF5)

IndicF5 needs the **exact words spoken** in your reference clip, written in the native script (Telugu script for Telugu, not Latin/Tanglish transliteration).

You can type it yourself, or generate a draft transcript with the helper script and then proofread it:

```sh
# Option 1: Local Whisper (pip install openai-whisper) or SpeechRecognition
python scripts/transcribe_refs.py ref_24k.wav --language te

# Option 2: Auto-resample to 24 kHz WAV + Google Speech Recognition (pip install SpeechRecognition)
python scripts/transcribe_google.py input_clip.opus --language te-IN
```

---

## Step 3 — Import into Bandhu

Start Bandhu locally (`python run_server.py`) and open `http://127.0.0.1:8090/`. You have three ways to import:

### Option A — Web UI (recommended)
1. Click **Studio** in the top navigation bar, then open the **WhatsApp & Audio Ingest** tab.
2. Fill in:
   - **Persona / Target Speaker Name:** exact name from the WhatsApp export (or the display name for a new persona).
   - **Relationship / Role** (e.g., `Grandmother`, `Father`, `Friend`).
   - **Dialect / Region** (e.g., `Telangana`, `Rayalaseema`, `Coastal Andhra`).
3. Attach your WhatsApp `.txt` export (optional) and/or one or more voice clips (`.wav`, `.opus`, `.m4a`, `.mp3`).
4. Paste the **verbatim transcript** of the first voice clip into the transcript field.
5. Click **Save Persona & Ingest**. Bandhu parses the chat, saves the persona locally in SQLite, registers the voice profile under `data/personas/<persona_id>/`, builds a local FAISS timbre index (if the full dependencies are installed), and switches directly to the new persona.

> **Note:** Setting `GEMINI_API_KEY` in `.env` lets Gemini analyze the WhatsApp export for richer dialect & catchphrase extraction. Without a key, Bandhu still parses the chat and builds a rule-based profile.

### Option B — REST API (`curl`)

Import a WhatsApp export:

```sh
curl -X POST http://127.0.0.1:8090/api/persona/upload-chat \
  -F "file=@_chat.txt" \
  -F "target_speaker=Speaker Name" \
  -F "relationship=Father" \
  -F "language=Telugu" \
  -F "dialect=Telangana"
```

Note the `persona_id` returned in the JSON response, then upload one or more voice clips for that `voice_id`:

```sh
curl -X POST http://127.0.0.1:8090/api/persona/upload-audio \
  -F "files=@ref_24k.wav" \
  -F "voice_id=<persona_id>" \
  -F "name=Speaker Name" \
  -F "transcript=<exact verbatim transcript in native script>"
```

### Option C — Manual per-persona folder

Bandhu also auto-loads any folder under `data/personas/<persona_id>/` at startup:

```text
data/personas/my_persona/
├── voice_profile.json
└── reference_audio/
    └── primary_ref_24k.wav
```

Example `voice_profile.json`:

```json
{
  "voice_id": "my_persona",
  "name": "My Persona",
  "reference_audio_path": "data/personas/my_persona/reference_audio/primary_ref_24k.wav",
  "reference_transcript": "నమస్కారం, ఎలా ఉన్నారు?",
  "language_code": "te",
  "gender": "female",
  "sample_rate": 24000
}
```

---

## Step 4 — Enable zero-shot voice cloning (IndicF5 / FAISS)

The lightweight install (`requirements-local.txt`) uses **Edge TTS** synthetic voices so anyone can test Bandhu in under a minute. To actually **clone a voice** from your imported clips, install the full ML stack.

### 1. Install full dependencies + IndicF5

**Windows · PowerShell**

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-deps git+https://github.com/ai4bharat/IndicF5.git
```

**macOS or Linux**

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install --no-deps git+https://github.com/ai4bharat/IndicF5.git
```

*(If you have an NVIDIA GPU, install a CUDA-enabled PyTorch build matching your driver from [pytorch.org](https://pytorch.org/get-started/locally/). IndicF5 runs in near real-time on CUDA; CPU-only inference is much slower and may time out back to Edge TTS + FAISS timbre conversion.)*

### 2. Authorize access to `ai4bharat/IndicF5` on Hugging Face

`ai4bharat/IndicF5` is a gated model repository:
1. Sign in to Hugging Face and accept the model terms at [huggingface.co/ai4bharat/IndicF5](https://huggingface.co/ai4bharat/IndicF5).
2. Authenticate locally so Bandhu can download the weights on first run:

```sh
hf auth login
```

### 3. Configure `.env` and restart

Ensure `.env` has:

```env
TTS_MODE=auto
```

Restart `run_server.py`, then check `http://127.0.0.1:8090/healthz`:
- `"tts_engine": "indicf5_cuda"` — GPU zero-shot voice cloning is active.
- `"tts_engine": "indicf5_cpu"` — IndicF5 is loaded on CPU (falls back to Edge TTS + FAISS timbre conversion if synthesis exceeds the timeout).
- `"tts_engine": "neural_tts"` — Edge TTS is active (with FAISS timbre conversion applied automatically whenever a `voice.index` exists for that persona).

---

## Troubleshooting

| Symptom | Cause & Fix |
| --- | --- |
| Cloned voice sounds garbled or robotic | Make sure your reference transcript matches the clip word-for-word in **native script** (e.g., Telugu script, not Tanglish), and trim silence/music from the clip. |
| Server falls back to Edge TTS instead of IndicF5 | Verify `hf auth login` succeeded, you accepted the terms on `ai4bharat/IndicF5`, and `voice_profile.json` points to an existing `.wav` file with a non-empty transcript. |
| Slow replies on CPU | Zero-shot IndicF5 requires a CUDA GPU for conversational speed. On CPU-only machines, rely on the automatic Edge TTS + FAISS timbre fallback. |
| WhatsApp chat import says no messages parsed | Confirm the file is an unzipped `.txt` export from WhatsApp and that **Target Speaker Name** matches the name as written in the file. |
