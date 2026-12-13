"""Adapt the 'eggrolls-FREQ60K-MWLD-v1' Anki note type for Polish (via AnkiConnect, Anki must be open).

- dictionary button -> English Wiktionary, Polish section (front + back)
- Merriam-Webster logo -> simple book icon (_dict-light.svg / _dict-dark.svg)
- example TTS voices -> Polish (later replaced by offline Piper audio, see anki_add_audio.py)
- translations labelled English (lang="en") and shown in the normal font instead of the Chinese one

Usage: python scripts/anki_update_notetype.py anki/notetype
"""
import base64
import json
import sys
import urllib.request
from pathlib import Path

MODEL = "eggrolls-FREQ60K-MWLD-v1"
DICT_URL = "https://en.wiktionary.org/wiki/"
DICT_NAME = "Wiktionary"


def anki(action, **params):
    req = urllib.request.Request("http://127.0.0.1:8765", json.dumps({"action": action, "version": 6, "params": params}).encode())
    res = json.load(urllib.request.urlopen(req))
    if res.get("error"):
        raise RuntimeError(f"{action}: {res['error']}")
    return res["result"]


def must_replace(s, old, new, count=None):
    n = s.count(old)
    if n == 0 or (count is not None and n != count):
        raise RuntimeError(f"expected {count or '>=1'} occurrence(s) of {old!r}, found {n}")
    return s.replace(old, new)


def fix_header(s):
    s = must_replace(s, 'href="https://www.merriam-webster.com/dictionary/{{Word}}"', f'href="{DICT_URL}{{{{Word}}}}#Polish"', 1)
    s = must_replace(s, 'title="Search in Merriam-Webster"', f'title="Look up in {DICT_NAME}"', 1)
    s = must_replace(s, '<img src="_logo-light.svg" alt="Merriam-Webster" class="logo-light">', '<img src="_dict-light.svg" alt="Dictionary" class="logo-light">', 1)
    s = must_replace(s, '<img src="_logo-dark.svg" alt="Merriam-Webster" class="logo-dark">', '<img src="_dict-dark.svg" alt="Dictionary" class="logo-dark">', 1)
    return s


def main(media_dir):
    media_dir = Path(media_dir)
    for name in ("_dict-light.svg", "_dict-dark.svg"):
        anki("storeMediaFile", filename=name, data=base64.b64encode((media_dir / name).read_bytes()).decode())

    tmpl = anki("modelTemplates", modelName=MODEL)["Card 1"]
    front, back = fix_header(tmpl["Front"]), fix_header(tmpl["Back"])

    front = must_replace(front, "searchButton.href = `https://www.merriam-webster.com/dictionary/${encodeURIComponent(word)}`;",
                         f"searchButton.href = `{DICT_URL}${{encodeURIComponent(word)}}#Polish`;", 1)

    old_voices = """      const voices = [
        'en-US-AriaNeural','en-US-EmmaNeural','en-US-JennyNeural',
        'en-US-ChristopherNeural','en-US-EricNeural','en-US-GuyNeural',
        'en-US-MichelleNeural','en-US-SteffanNeural'
      ];"""
    back = must_replace(back, old_voices, "      const voices = ['pl-PL-ZofiaNeural', 'pl-PL-MarekNeural'];", 1)
    back = must_replace(back, 'lang="zh-Hans"', 'lang="en"', 2)

    css = anki("modelStyling", modelName=MODEL)["css"]
    css = must_replace(css, """  font-size: var(--text-sm);
  font-weight: 400;
  font-family: var(--font-chinese);""", """  font-size: var(--text-sm);
  font-weight: 400;
  font-family: var(--font-family);""", 1)

    anki("updateModelTemplates", model={"name": MODEL, "templates": {"Card 1": {"Front": front, "Back": back}}})
    anki("updateModelStyling", model={"name": MODEL, "css": css})
    print("note type updated")


if __name__ == "__main__":
    main(sys.argv[1])
