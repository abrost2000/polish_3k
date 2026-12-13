"""Build a shareable Anki package (.apkg) from the repo files, including sentence audio.

Uses genanki (run with:  uv run --with genanki python -I scripts/build_apkg.py ...).
Note type: anki/notetype/ (adapted 'eggrolls' type from 5mdld/anki-english-mwld-decks), with its own
model ID so it never clashes with the original English deck. Note GUIDs are derived from the lemma,
so a later release can update existing notes instead of duplicating them.

Usage: python scripts/build_apkg.py output/anki_notes.tsv data/audio dist/pl3k.apkg
"""
import csv
import hashlib
import os
import sys
import tempfile
from pathlib import Path

import genanki

ROOT = Path(__file__).resolve().parent.parent
NT = ROOT / "anki/notetype"
MODEL_ID = 1765614000001   # fixed, unique to this deck
DECK_ID = 1765614000002
DECK_NAME = "pl3k"


def stable_guid(lemma):
    return genanki.guid_for("polish_3k", lemma)


def main(notes_path, audio_dir, out_path):
    fields = (NT / "fields.txt").read_text(encoding="utf-8").split()
    model = genanki.Model(
        MODEL_ID, "pl3k (eggrolls, Polish)",
        fields=[{"name": f} for f in fields],
        templates=[{"name": "Card 1",
                    "qfmt": (NT / "front.html").read_text(encoding="utf-8"),
                    "afmt": (NT / "back.html").read_text(encoding="utf-8")}],
        css=(NT / "style.css").read_text(encoding="utf-8"),
        sort_field_index=0,
    )
    deck = genanki.Deck(DECK_ID, DECK_NAME,
                        description="The 3000 most frequent Polish words with English glosses, Tatoeba example sentences "
                                    "and offline Piper audio. https://github.com/abrost2000/polish_3k")
    audio_dir = Path(audio_dir)
    media = [str(NT / "_dict-light.svg"), str(NT / "_dict-dark.svg")]

    with tempfile.TemporaryDirectory() as stage:
        stage = Path(stage)
        rows = sorted(csv.DictReader(open(notes_path, encoding="utf-8"), delimiter="\t"), key=lambda r: int(r["NoteID"]))
        for r in rows:
            nid = int(r["NoteID"])
            values = {f: r.get(f, "") for f in fields}
            for n in (1, 2, 3):
                src = audio_dir / f"polfreq_{nid:04d}_ex{n}.m4a"
                if r.get(f"Example{n}") and src.exists():
                    name = "_" + src.name   # underscore: Anki's Check Media never flags it as unused
                    os.link(src, stage / name)
                    media.append(str(stage / name))
                    values[f"ExampleAudio{n}"] = name
            deck.add_note(genanki.Note(model=model, fields=[values[f] for f in fields],
                                       tags=["polish_freq3000", *r["Tags"].split()],
                                       guid=stable_guid(r["Word"]), due=nid))
        pkg = genanki.Package(deck)
        pkg.media_files = media
        pkg.write_to_file(out_path)
    print(f"{len(deck.notes)} notes, {len(media)} media files -> {out_path} ({Path(out_path).stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main(*sys.argv[1:4])
