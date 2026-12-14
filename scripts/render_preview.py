"""Render Pierogi 3k cards to standalone HTML (and PNG via macOS Quick Look) for previews and README screenshots.

Usage: python scripts/render_preview.py OUT_DIR NUMBER [NUMBER ...]
Writes OUT_DIR/card<N>_<front|back>_<light|dark>.html and .png (PNG needs macOS `qlmanage` + `sips`).
"""
import csv
import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NT = ROOT / "anki/notetype"
# Anki's own replay button markup for [sound:...]
REPLAY = ('<a class="replay-button soundLink" href="#"><svg class="playImage" viewBox="0 0 64 64" version="1.1">'
          '<circle cx="32" cy="32" r="29"></circle><path d="M56.502,32.301l-37.502,20.101l0.329,-40.804l37.173,20.703Z"></path></svg></a>')
WIDTH, HEIGHT = 900, 1100


def render(template, fields):
    def section(m):
        name, body = m.group(1), m.group(2)
        return body if fields.get(name, "").strip() else ""
    out = re.sub(r"{{#(\w+)}}(.*?){{/\1}}", section, template, flags=re.S)
    out = re.sub(r"{{text:(\w+)}}", lambda m: html.escape(re.sub(r"<[^>]+>", "", fields.get(m.group(1), ""))), out)
    out = re.sub(r"{{(\w+)}}", lambda m: fields.get(m.group(1), ""), out)
    return re.sub(r"\[sound:[^\]]+\]", REPLAY, out)


def main(out_dir, *numbers):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(NT / "_literata.woff2", out / "_literata.woff2")
    css = (NT / "style.css").read_text(encoding="utf-8")
    rows = {r["Number"]: r for r in csv.DictReader(open(ROOT / "output/anki_notes.tsv", encoding="utf-8"), delimiter="\t")}
    for num in numbers:
        f = dict(rows[num])
        f["SentenceAudio"] = "[sound:x.mp3]"
        for side in ("front", "back"):
            body = render((NT / f"{side}.html").read_text(encoding="utf-8"), f)
            for mode in ("light", "dark"):
                cls = "card" + (" nightMode" if mode == "dark" else "")
                page = (f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0}}'
                        f'body{{width:{HEIGHT}px;height:{HEIGHT}px;display:flex;align-items:center;justify-content:center}}'
                        f'.pierogi{{width:100%}}{css}</style></head>'
                        f'<body class="{cls}">{body}</body></html>')
                name = f"card{num}_{side}_{mode}"
                (out / f"{name}.html").write_text(page, encoding="utf-8")
                if shutil.which("qlmanage"):
                    subprocess.run(["qlmanage", "-t", "-s", str(HEIGHT), "-o", str(out), str(out / f"{name}.html")],
                                   capture_output=True)
                    png = out / f"{name}.html.png"
                    if png.exists():
                        png.rename(out / f"{name}.png")
                        subprocess.run(["sips", "-c", "560", str(HEIGHT), str(out / f"{name}.png")],   # centre crop
                                       capture_output=True)
    print("rendered to", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
