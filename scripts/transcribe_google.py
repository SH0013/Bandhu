"""Normalize audio clips to 24 kHz mono WAV and transcribe with Google Speech Recognition.

Usage:
    python scripts/transcribe_google.py clip1.opus clip2.wav --language te-IN
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal as sig

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def prepare_wav_24k(src: Path) -> Path:
    """Resample an audio clip to 24 kHz mono 16-bit PCM WAV."""
    if src.suffix.lower() == ".wav":
        info = sf.info(str(src))
        if info.samplerate == 24000 and info.channels == 1:
            return src

    dst = src.with_name(f"{src.stem}_24k.wav")
    data, sample_rate = sf.read(str(src), dtype="float32")
    if data.ndim > 1:
        data = np.mean(data, axis=1)
    num_samples = int(len(data) * 24000 / sample_rate)
    data_24k = sig.resample(data, num_samples).astype(np.float32)
    peak = float(np.max(np.abs(data_24k)))
    if peak > 1e-4:
        data_24k = data_24k / peak * 0.89
    sf.write(str(dst), data_24k, 24000, subtype="PCM_16")
    print(f"Prepared {src.name} -> {dst.name}")
    return dst


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert clips to 24 kHz WAV and transcribe.")
    parser.add_argument("clips", nargs="+", help="Audio clip paths (.wav, .opus, .flac, .ogg)")
    parser.add_argument("--language", default="te-IN", help="Speech recognition locale (default: te-IN)")
    args = parser.parse_args()

    try:
        import speech_recognition as sr
    except ImportError:
        sys.exit("Install SpeechRecognition first: pip install SpeechRecognition")

    recognizer = sr.Recognizer()
    for raw in args.clips:
        src = Path(raw)
        if not src.exists():
            print(f"ERR {src}: File not found")
            continue
        try:
            wav_path = prepare_wav_24k(src)
            with sr.AudioFile(str(wav_path)) as source:
                audio = recognizer.record(source)
            text = recognizer.recognize_google(audio, language=args.language)
            print(f"OK  {wav_path}")
            print(f"    -> {text}")
        except sr.UnknownValueError:
            print(f"ERR {src}: Could not understand audio")
        except Exception as exc:
            print(f"ERR {src}: {exc}")


if __name__ == "__main__":
    main()
