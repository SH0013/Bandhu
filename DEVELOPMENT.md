# Developer Guide

This guide covers testing, optional integrations (Gemini, Telegram, WhatsApp, voice cloning), and Google Cloud deployment for Bandhu. For the quickest way to run the local web demo, see [README.md](README.md).

## Dependency profiles

| File | Includes | Use when |
| --- | --- | --- |
| `requirements-local.txt` | FastAPI, Uvicorn, SQLite fallback, Edge TTS, `google-genai` | Running the local web UI quickly without ML or GCP packages |
| `requirements.txt` | Everything above plus Google Cloud SDKs, PyTorch, Transformers, FAISS, `pytest` | Running tests, GPU voice cloning, FAISS timbre transfer, or Cloud Run builds |

If you installed `requirements-local.txt` and want to run the test suite without the full ML stack, install only the test packages:

```sh
pip install pytest pytest-asyncio
```

## Running tests

Run the automated test suite from the repository root:

```sh
pytest -v
```

`pyproject.toml` configures `pythonpath = ["src"]` and `--asyncio-mode=auto`. Tests use SQLite and synthetic/mock paths, so they do not require a Gemini API key or Google Cloud credentials.

## Environment variables

Copy `.env.example` to `.env` and fill in only the values you need. Leaving optional keys blank keeps those integrations disabled.

| Variable | Default | Purpose |
| --- | --- | --- |
| `HOST` | `127.0.0.1` in `.env.example` (`0.0.0.0` in code) | Bind address for `run_server.py` |
| `PORT` | `8090` in `.env.example` (`8080` in code) | HTTP port for `run_server.py` |
| `ENVIRONMENT` | `development` | Runtime label returned by `/healthz` |
| `USE_SQLITE_FALLBACK` | `true` | Use local SQLite (`data/bandhu_store.db`) instead of Firestore |
| `GEMINI_API_KEY` | empty | Enables Gemini responses via `google-genai`; empty uses built-in fallback replies |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Primary Gemini model ID |
| `GEMINI_FALLBACK_MODEL` | `gemini-3.5-flash-lite` | Optional fallback model ID |
| `TTS_MODE` | `auto` | Voice synthesis mode (`auto`, `indicf5`, `gcp_tts`, `mock`) |
| `GCP_PROJECT_ID` | unset | Google Cloud project for Firestore, GCS, and Cloud TTS |
| `FIRESTORE_DATABASE` | `(default)` | Firestore database name when `USE_SQLITE_FALLBACK=false` |
| `GCS_AUDIO_BUCKET` | unset | Cloud Storage bucket for audio files |
| `TELEGRAM_BOT_TOKEN` | empty | Telegram Bot API token from `@BotFather` |
| `TELEGRAM_POLLING` | `false` | Set `true` to run Telegram long polling inside the FastAPI server |
| `CAREGIVER_TELEGRAM_CHAT_ID` | empty | Optional Telegram chat ID for experimental caregiver alerts |
| `WHATSAPP_PHONE_NUMBER_ID` | empty | Meta WhatsApp Cloud API phone number ID |
| `WHATSAPP_ACCESS_TOKEN` | empty | Meta WhatsApp Cloud API access token |
| `WHATSAPP_VERIFY_TOKEN` | `bandhu_secure_verify_token_2026` | Webhook verification token for Meta `GET /api/webhook/whatsapp` |

## Voice synthesis tiers

`AdaptiveVoiceSynthesizer` (`src/bandhu/audio/tts.py`) picks the first available engine:

1. **IndicF5 zero-shot cloning** — Used when `torch`, `transformers`, and a local reference clip exist for the active persona. Runs fastest on a CUDA GPU.
2. **Edge TTS (+ optional FAISS timbre transfer)** — Used by the lightweight local setup (`te-IN-MohanNeural` for Pappa, `te-IN-ShrutiNeural` for Grandma). Requires internet access to reach the Edge TTS service. If a local `voice.index` exists for the persona, FAISS timbre conversion is applied on top.
3. **Google Cloud Text-to-Speech** — Optional fallback when GCP credentials and `google-cloud-texttospeech` are configured.

If audio synthesis fails or the machine is offline, `/api/chat` still returns the text reply with `audio_url: null`.

For full step-by-step instructions on exporting WhatsApp chats, preparing audio clips, installing `ai4bharat/IndicF5`, and cloning a voice, see [VOICE_CLONING.md](VOICE_CLONING.md).

## Messaging channels

### Telegram

1. Create a bot with `@BotFather` and copy the token into `.env` as `TELEGRAM_BOT_TOKEN`.
2. Choose either transport:
   - **Local development (long polling, no public URL required):** set `TELEGRAM_POLLING=true` in `.env` and start `run_server.py`, or run `python scripts/telegram_polling.py`.
   - **Deployed HTTPS server (webhook):** register `https://<your-host>/api/webhook/telegram` with Telegram's `setWebhook` API.
3. Send `/start` to your bot. Built-in commands include `/persona pappa`, `/personas`, and `/help`.

### Meta WhatsApp Cloud API

1. Set `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_ACCESS_TOKEN`, and `WHATSAPP_VERIFY_TOKEN` in `.env`.
2. Point Meta's webhook callback URL to `https://<your-host>/api/webhook/whatsapp` using the same verify token.

## Google Cloud Run deployment

Two helper scripts deploy directly from source using `Dockerfile`:

```powershell
# Windows PowerShell (requires $env:GEMINI_API_KEY)
.\deploy_cloudrun.ps1 -ProjectId "your-gcp-project-id" -Region "us-central1"
```

```sh
# macOS / Linux / Cloud Shell
./deploy_cloudrun.sh "your-gcp-project-id" "us-central1"
```

> **Security note:** Both scripts pass `--allow-unauthenticated` for quick demo deployments. Because `/internal/scheduled-checkin` performs no application-level authentication, remove `--allow-unauthenticated` and grant `roles/run.invoker` to your Cloud Scheduler service account if you expose scheduled check-ins in production. See [ARCHITECTURE.md](ARCHITECTURE.md) for the `gcloud scheduler` commands.

## Key API endpoints

| Method & Path | Purpose |
| --- | --- |
| `GET /` | Web companion interface (`src/bandhu/api/static/index.html`) |
| `GET /healthz` | Service health, active model, and TTS engine |
| `POST /api/chat` | Send a message and optionally synthesize speech |
| `GET /api/audio/{filename}` | Stream a synthesized reply clip |
| `GET /api/personas` | List seeded and custom personas |
| `POST /api/persona/save` | Create or update a custom persona |
| `POST /api/persona/upload-chat` | Parse a WhatsApp `.txt` export into a persona profile |
| `POST /api/persona/upload-audio` | Upload reference clips and build a local voice profile |
| `POST /api/webhook/telegram` | Telegram Bot API webhook |
| `GET / POST /api/webhook/whatsapp` | Meta WhatsApp Cloud API (and legacy Twilio) webhook |
| `POST /internal/scheduled-checkin` | Cloud Scheduler proactive check-in trigger |

## Repository layout

```text
Bandhu/
├── README.md                   # Quick start and overview
├── VOICE_CLONING.md            # Exporting chats, importing voices & IndicF5 cloning
├── DEVELOPMENT.md              # This guide
├── ARCHITECTURE.md             # System architecture and Cloud Scheduler setup
├── SUBMISSION.md               # Original hackathon submission write-up
├── Dockerfile                  # Container build for Cloud Run
├── cloudbuild.yaml             # Cloud Build pipeline
├── deploy_cloudrun.ps1 / .sh   # Cloud Run deployment scripts
├── pyproject.toml              # Project metadata, pytest, ruff, mypy config
├── requirements-local.txt      # Lightweight local web demo dependencies
├── requirements.txt            # Full stack (GCP, ML voice cloning, tests)
├── run_server.py               # Local Uvicorn entry point
├── data/
│   └── sample_chats/           # Fictional sample WhatsApp export used by tests
├── docs/                       # Documentation assets (README screenshot)
├── scripts/                    # Standalone utility and polling scripts
├── src/bandhu/
│   ├── config.py               # Environment settings
│   ├── agent/                  # Gemini agent, dialect prompts, tool dispatch
│   ├── api/                    # FastAPI app, chat channel adapters, web UI
│   ├── audio/                  # Adaptive TTS, IndicF5 cloner, voice manager
│   ├── memory/                 # Firestore store with SQLite fallback
│   ├── persona/                # WhatsApp parser, extractor, models
│   └── voice_clone/            # HuBERT features, FAISS index, timbre converter
└── tests/                      # Pytest suite
```
