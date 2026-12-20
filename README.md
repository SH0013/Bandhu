# Bandhu · బంధు

**A Telugu voice companion for everyday conversations.**

The same question can sound different depending on who asks it. Bandhu explores that difference through two simulated demo characters—Pappa (Hanumakonda, Telangana) and Grandma (Chittoor, Rayalaseema)—and lets you build your own local voice companion from exported chats and voice recordings.

[Run locally](#run-locally) · [Try a conversation](#try-a-conversation) · [Clone a voice](#use-your-own-chat-and-voice) · [Developer guide](DEVELOPMENT.md)

![Bandhu's conversation screen with the Pappa and Grandma presets](docs/bandhu.webp)

## Run locally

You need Git and Python 3.11 or newer. The web demo uses SQLite and includes rule-based replies, so you can try the presets without a Gemini key, Google Cloud project, or GPU. Speech playback uses an online service.

```sh
git clone https://github.com/SH0013/Bandhu.git
cd Bandhu
```

**Windows · PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe run_server.py
```

**macOS or Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-local.txt
cp .env.example .env
.venv/bin/python run_server.py
```

Open [Bandhu on localhost](http://127.0.0.1:8090/) in your browser. Leave the terminal running. Press **Ctrl+C** to stop. On subsequent runs, use only the last command from the Bandhu folder. Keep your own `.env` if you already have one.

## Try a conversation

1. Select **Pappa**. Type **ఏం వండినావు?** (“What did you cook?”) and press Enter.
2. Read the reply. If an audio player appears, press play to hear it.
3. Switch to **Grandma** and repeat the question. Compare the two replies.
4. To speak instead of typing, click the microphone, allow access, and say a short sentence in Telugu. In supported browsers, Bandhu sends the transcript automatically when you finish speaking.

For open-ended conversations, set `GEMINI_API_KEY` in your local `.env` and restart the server. Choose a `GEMINI_MODEL` available to your account. With no key, or if generation fails, Bandhu uses a limited set of responses.

## Use your own chat and voice

You can import your own voice, a relative's voice, or anyone's voice (with their consent) to create a custom persona locally:

1. **Export a WhatsApp chat (optional):** Open the chat on iOS (**Contact name → Export Chat**) or Android (**⋮ → More → Export chat**). Choose **Without Media** for `_chat.txt` only, or **Include/Attach Media** to also export `.opus` voice notes.
2. **Prepare a clean voice clip (5–15 seconds):** Take a single-speaker recording (WhatsApp voice note, Voice Memos, or video clip) with minimal background noise, convert it to 24 kHz mono WAV if needed, and write down the **exact verbatim transcript** in native script.
3. **Import in Bandhu:** Open **Studio → WhatsApp & Audio Ingest** in the web UI, enter the speaker's name, relationship, and dialect, attach the `.txt` export and/or voice clip(s) plus transcript, and click **Save Persona & Ingest**.
4. **Enable neural voice cloning:** Install the full ML stack (`requirements.txt` + `ai4bharat/IndicF5`), accept the model terms on Hugging Face, and run `hf auth login`. On CUDA GPUs, Bandhu synthesizes speech directly in the imported voice via IndicF5; on CPU-only setups, it falls back to Edge TTS (+ local FAISS timbre transfer when full dependencies are installed).

See the full step-by-step **[Export, Import & Voice Cloning Guide](VOICE_CLONING.md)** for exact `ffmpeg` commands, transcription helpers, REST API examples, and troubleshooting.

## How it works

| Stage | What happens |
| --- | --- |
| Input | The browser accepts typed text or transcribes speech using the Telugu locale. |
| Conversation | The selected character supplies the dialect, relationship, and tone. The Python agent uses Gemini when configured or a rule-based fallback. |
| Voice | Uses IndicF5 zero-shot cloning when a local reference clip + GPU stack are configured, or Edge TTS (+ optional FAISS timbre conversion) in the lightweight install. |
| Memory | The local setup stores profiles and saved records in SQLite. Firestore is optional. |

### Before using personal data

The built-in presets are simulated characters using synthetic speech—no family recordings or chat exports are included in this repository. Only import chats or voices you have permission to use, including consent from the people whose voices or messages appear in them.

Local storage does not make the app offline: browser speech recognition may process audio remotely, Edge TTS receives reply text, and enabling Gemini sends conversation context to the configured service. Personal files under `data/personas/`, `.env`, audio clips, and `.index` files are ignored by `.gitignore`. Keep this prototype on localhost; its shared session is intended for one user at a time.

Bandhu is a hackathon prototype. Its check-ins and experimental alerts are not medical advice or an emergency service.

---

Built for the [All Things Agentic Hackathon](https://allthingsagentichackathon.devpost.com/). See the [voice cloning guide](VOICE_CLONING.md), [developer guide](DEVELOPMENT.md), [architecture](ARCHITECTURE.md), and [submission notes](SUBMISSION.md).
