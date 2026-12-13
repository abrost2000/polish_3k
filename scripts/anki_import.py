"""Import output/anki_notes.tsv into Anki via AnkiConnect (Anki must be open).

Notes are added in frequency order, so new cards are introduced from rank 1 upwards.
Usage: python scripts/anki_import.py output/anki_notes.tsv "Polish::Frequency 3000"
"""
import csv
import json
import sys
import urllib.request

MODEL = "eggrolls-FREQ60K-MWLD-v1"


def anki(action, **params):
    req = urllib.request.Request("http://127.0.0.1:8765", json.dumps({"action": action, "version": 6, "params": params}).encode())
    res = json.load(urllib.request.urlopen(req))
    if res.get("error"):
        raise RuntimeError(f"{action}: {res['error']}")
    return res["result"]


def main(path, deck):
    fields = anki("modelFieldNames", modelName=MODEL)
    rows = list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"))
    rows.sort(key=lambda r: int(r["NoteID"]))
    notes = [{
        "deckName": deck, "modelName": MODEL,
        "fields": {f: r.get(f, "") for f in fields},
        "tags": ["polish_freq3000", *r["Tags"].split()],
        "options": {"allowDuplicate": False, "duplicateScope": "deck"},
    } for r in rows]

    anki("createDeck", deck=deck)
    ok = anki("canAddNotes", notes=notes)
    if not all(ok):
        bad = [rows[i]["Word"] for i, x in enumerate(ok) if not x]
        raise SystemExit(f"{len(bad)} notes cannot be added (duplicates?): {bad[:20]}")
    added = 0
    for i in range(0, len(notes), 250):
        ids = anki("addNotes", notes=notes[i:i + 250])
        added += sum(1 for x in ids if x)
    print(f"added {added} notes to '{deck}'")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
