"""Generate example-sentence audio with Piper (pl_PL-darkman-medium), fully offline.

Writes data/audio/polfreq_<NoteID>_ex<N>.m4a (AAC, 32 kbps, via macOS afconvert).
Already existing files are skipped, so the script can be stopped and restarted.

Usage (from the tts_piper environment):
  cd tts_piper && uv run python -I ../scripts/generate_audio.py ../output/anki_notes.tsv ../data/audio voices/pl_PL-darkman-medium.onnx
"""
import csv
import re
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

from piper import PiperVoice


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).replace("&nbsp;", " ").strip()


def main(notes_path, out_dir, model):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    voice = PiperVoice.load(model)
    jobs = []
    for r in csv.DictReader(open(notes_path, encoding="utf-8"), delimiter="\t"):
        for n in (1, 2, 3):
            text = plain(r[f"Example{n}"])
            if text:
                jobs.append((out / f"polfreq_{int(r['NoteID']):04d}_ex{n}.m4a", text))
    todo = [j for j in jobs if not j[0].exists()]
    print(f"{len(jobs)} sentences, {len(todo)} to generate", flush=True)
    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = Path(tmp) / "s.wav"
        for i, (dest, text) in enumerate(todo, 1):
            with wave.open(str(wav_path), "wb") as w:
                voice.synthesize_wav(text, w)
            part = dest.with_suffix(".part.m4a")
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "32000", str(wav_path), str(part)], check=True)
            part.rename(dest)
            if i % 250 == 0 or i == len(todo):
                el = time.time() - t0
                print(f"{i}/{len(todo)} done, {el / 60:.1f} min elapsed, ~{el / i * (len(todo) - i) / 60:.1f} min left", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
