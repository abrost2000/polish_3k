"""Build the Pierogi 3k Anki package (.apkg) from the repo files, including sentence audio.

Run with genanki:  uv run --with genanki python -I scripts/build_apkg.py output/anki_notes.tsv data/audio dist/pierogi_3k.apkg

Note type 'Pierogi 3k' = anki/notetype/ (minimal design; one i+1 sentence per word).
Note GUIDs come from the lemma, so a later release updates existing notes instead of duplicating them.
New cards are introduced in 'Number' order (the i+1 order from scripts/build_1t.py).
"""
import csv
import hashlib
import os
import re
import sys
import tempfile
from pathlib import Path

import genanki

ROOT = Path(__file__).resolve().parent.parent
NT = ROOT / "anki/notetype"
MODEL_ID = 1765700000101   # fixed, unique to Pierogi 3k
DECK_ID = 1765700000102
DECK_NAME = "Pierogi 3k"
DESCRIPTION = """<b>Pierogi 3k</b> — the 3000 most frequent Polish words, one new word per card (i+1).<br>
Each card has one short sentence built from words you've already seen, with an English translation
and audio.<br>
<a href="https://github.com/abrost2000/polish_3k">github.com/abrost2000/polish_3k</a>"""


def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).replace("&nbsp;", " ").strip()


def audio_name(text):
    return "pierogi_" + hashlib.sha1(text.encode()).hexdigest()[:12] + ".mp3"


def main(notes_path, audio_dir, out_path):
    fields = (NT / "fields.txt").read_text(encoding="utf-8").split()
    model = genanki.Model(
        MODEL_ID, "Pierogi 3k",
        fields=[{"name": f} for f in fields],
        templates=[{"name": "Card 1",
                    "qfmt": (NT / "front.html").read_text(encoding="utf-8"),
                    "afmt": (NT / "back.html").read_text(encoding="utf-8")}],
        css=(NT / "style.css").read_text(encoding="utf-8"),
        sort_field_index=0,
    )
    deck = genanki.Deck(DECK_ID, DECK_NAME, description=DESCRIPTION)
    audio_dir = Path(audio_dir)
    media = [str(NT / "_literata.woff2")]   # card typeface (SIL OFL 1.1)
    missing = []

    with tempfile.TemporaryDirectory() as stage:
        stage = Path(stage)
        rows = sorted(csv.DictReader(open(notes_path, encoding="utf-8"), delimiter="\t"), key=lambda r: int(r["Number"]))
        for r in rows:
            values = {f: r.get(f, "") for f in fields}
            src = audio_dir / audio_name(plain(r["Sentence"]))
            if not src.exists():
                missing.append(r["Word"])
            else:
                if not (stage / src.name).exists():
                    os.link(src, stage / src.name)
                    media.append(str(stage / src.name))
                values["SentenceAudio"] = f"[sound:{src.name}]"
            deck.add_note(genanki.Note(model=model, fields=[values[f] for f in fields],
                                       tags=["pierogi_3k", *r["Tags"].split()],
                                       guid=genanki.guid_for("pierogi_3k", r["Word"]), due=int(r["Number"])))
        if missing:
            raise SystemExit(f"{len(missing)} sentences have no audio file, e.g. {missing[:5]} — run generate_audio.py")
        pkg = genanki.Package(deck)
        pkg.media_files = media
        pkg.write_to_file(out_path)
    print(f"{len(deck.notes)} notes, {len(media)} media files -> {out_path} ({Path(out_path).stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main(*sys.argv[1:4])
