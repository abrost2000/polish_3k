"""Generate example-sentence audio with Piper (pl_PL-darkman-medium), fully offline.

Writes data/audio/pierogi_<sha1 of sentence text>.mp3 (MP3, 48 kbps mono, via lameenc): one file per
distinct sentence, so unchanged sentences keep their recording when the deck is rebuilt.
MP3 (not AAC/m4a): Anki's built-in web view cannot play AAC in HTML5 audio, but plays MP3 everywhere.
Already existing files are skipped, so the script can be stopped and restarted.

Usage (from the tts_piper environment):
  cd tts_piper && uv run python -I ../scripts/generate_audio.py ../output/anki_notes.tsv ../data/audio voices/pl_PL-darkman-medium.onnx
"""
import csv
import hashlib
import re
import io
import sys
import time
import wave
from pathlib import Path

import lameenc
from piper import PiperVoice


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).replace("&nbsp;", " ").strip()


def audio_name(text):
    """File name for a sentence's audio (text = sentence without HTML)."""
    return "pierogi_" + hashlib.sha1(text.encode()).hexdigest()[:12] + ".mp3"


def main(notes_path, out_dir, model):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    voice = PiperVoice.load(model)
    jobs = {}
    for r in csv.DictReader(open(notes_path, encoding="utf-8"), delimiter="\t"):
        for n in (1, 2, 3):
            text = plain(r[f"Example{n}"])
            if text:
                jobs[out / audio_name(text)] = text
    jobs = list(jobs.items())
    todo = [j for j in jobs if not j[0].exists()]
    print(f"{len(jobs)} sentences, {len(todo)} to generate", flush=True)
    t0 = time.time()
    for i, (dest, text) in enumerate(todo, 1):
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            voice.synthesize_wav(text, w)
        buf.seek(0)
        with wave.open(buf, "rb") as w:
            rate, pcm = w.getframerate(), w.readframes(w.getnframes())
        enc = lameenc.Encoder()
        enc.set_bit_rate(48)
        enc.set_in_sample_rate(rate)
        enc.set_channels(1)
        enc.set_quality(2)
        part = dest.with_suffix(".part")
        part.write_bytes(enc.encode(pcm) + enc.flush())
        part.rename(dest)
        if i % 250 == 0 or i == len(todo):
            el = time.time() - t0
            print(f"{i}/{len(todo)} done, {el / 60:.1f} min elapsed, ~{el / i * (len(todo) - i) / 60:.1f} min left", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
