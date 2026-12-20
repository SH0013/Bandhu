"""Transcribe reference audio clips for IndicF5 zero-shot voice cloning.

Usage:
    python scripts/transcribe_refs.py clip1.wav clip2.wav --language te
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Transcribe reference WAV clips for voice cloning.")
    parser.add_argument("clips", nargs="+", help="One or more audio clip paths (.wav)")
    parser.add_argument("--language", default="te", help="BCP-47 or ISO language code (default: te)")
    parser.add_argument("--whisper-model", default="base", help="OpenAI Whisper model size (default: base)")
    args = parser.parse_args()

    clip_paths = [Path(c) for c in args.clips]
    missing = [str(p) for p in clip_paths if not p.exists()]
    if missing:
        sys.exit(f"File(s) not found: {', '.join(missing)}")

    # 1. Try local OpenAI Whisper first
    try:
        import whisper

        print(f"Using OpenAI Whisper ({args.whisper_model})")
        model = whisper.load_model(args.whisper_model)
        for clip in clip_paths:
            result = model.transcribe(str(clip), language=args.language)
            print(f"{clip}: {result['text'].strip()}")
        return
    except ImportError:
        pass

    # 2. Fall back to SpeechRecognition (Google Web Speech API)
    try:
        import speech_recognition as sr

        locale = args.language if "-" in args.language else f"{args.language}-IN"
        print(f"Using Google Speech Recognition ({locale})")
        recognizer = sr.Recognizer()
        for clip in clip_paths:
            with sr.AudioFile(str(clip)) as source:
                audio = recognizer.record(source)
            try:
                text = recognizer.recognize_google(audio, language=locale)
                print(f"{clip}: {text}")
            except Exception as exc:
                print(f"{clip}: ERROR {exc}")
        return
    except ImportError:
        pass

    sys.exit("No transcription engine available. Install 'openai-whisper' or 'SpeechRecognition'.")


if __name__ == "__main__":
    main()
