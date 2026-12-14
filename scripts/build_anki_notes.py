"""Build the Anki import file (one row per note, fields of the 'eggrolls' note type + tags).

Inputs:
  output/polish_freq_3000.tsv                   frequency list + Tatoeba examples
  data/raw/wiktionary/kaikki_polish_top3000.jsonl  English Wiktionary (kaikki.org extract): glosses, IPA, gender/aspect
  data/manual/definitions.tsv                   hand-written definitions for words Wiktionary lacks (lemma, pos_detail, definition)
  data/manual/claude_examples.tsv               hand-written examples for words with no Tatoeba sentence (lemma, pl, en)
Output:
  output/anki_notes.tsv

Usage: python scripts/build_anki_notes.py
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POS_NAMES = {"noun": "noun", "verb": "verb", "adj": "adjective", "adv": "adverb", "pron": "pronoun", "num": "numeral",
             "prep": "preposition", "conj": "conjunction", "part": "particle", "pred": "predicative", "interj": "interjection"}
# our coarse class -> acceptable Wiktionary POS, in preference order
WIKT_POS = {"noun": ["noun", "pron"], "verb": ["verb"], "adj": ["adj", "det", "pron"], "adv": ["adv"],
            "pron": ["pron"], "num": ["num", "adj", "noun"], "prep": ["prep", "postp"], "conj": ["conj"],
            "part": ["particle", "adv"], "pred": ["adv", "verb", "particle", "noun"], "interj": ["intj", "particle"]}
SKIP_SENSE_TAGS = {"obsolete", "archaic", "dialectal", "rare", "Middle-Polish", "historical", "nonstandard", "misspelling"}
MAX_GLOSSES, MAX_GLOSS_LEN = 3, 90


def load_wikt(path):
    E = defaultdict(list)
    with open(path, encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            E[e["word"]].append(e)
    return E


def gloss_list(entry):
    out = []
    for s in entry.get("senses", []):
        tags = set(s.get("tags", []))
        if "form_of" in s or "alt_of" in s or "form-of" in tags or "alt-of" in tags or tags & SKIP_SENSE_TAGS:
            continue
        g = (s.get("glosses") or [None])[-1]
        if not g or "uncertain" in g.lower() or g.lower().startswith(("synonym of", "alternative form", "abbreviation of", "diminutive of", "augmentative of")):
            continue
        short = re.sub(r"\s*\([^()]*\)", "", g).strip(" ;,")
        if short and not short.lower().startswith(("used ", "denotes", "forms ", "creates", "indicates")):
            g = short
        if len(g) > MAX_GLOSS_LEN:
            g = g[:MAX_GLOSS_LEN].rsplit(" ", 1)[0].rstrip(",;:( ") + "…"
        out.append(g)
    return out


def head_info(entry, pos):
    """'dom m inan (diminutive domek)' -> 'm inan'; verbs -> 'impf, pf: zrobić'."""
    for h in entry.get("head_templates", []):
        exp = h.get("expansion", "")
        main = exp.split("(")[0].split()
        codes = [c for c in main[1:] if c in {"m", "f", "n", "pers", "anim", "inan", "impf", "pf", "biasp", "pl", "vir", "nvir"}]
        info = " ".join(dict.fromkeys(codes))
        if pos == "verb":
            m = re.search(r"\b(perfective|imperfective) (?!determinate|indeterminate)([a-ząćęłńóśźż]+)", exp)
            if m:
                info += f", {'pf' if m.group(1) == 'perfective' else 'impf'}: {m.group(2)}"
        return info
    return ""


def ipa_of(entries):
    for e in entries:
        for s in e.get("sounds", []):
            if "ipa" in s and not set(s.get("tags", [])) & {"Middle-Polish", "dialectal", "obsolete"}:
                return s["ipa"].strip("/[]")
    return ""


_morf = None


def forms_of(sentence, lemma):
    """Inflected forms of `lemma` in `sentence` (via Morfeusz2), comma-separated."""
    global _morf
    if _morf is None:
        import morfeusz2
        _morf = morfeusz2.Morfeusz()
    found = []
    for tok in re.findall(r"[\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+", sentence):
        lemmas = {a[2][1].split(":")[0] for a in _morf.analyse(tok)} | {a[2][1].split(":")[0] for a in _morf.analyse(tok.lower())}
        if lemma in lemmas:
            found.append(tok)
    return ", ".join(dict.fromkeys(found))


ABBR = {"m": "masculine", "f": "feminine", "n": "neuter", "pers": "personal", "anim": "animate", "inan": "inanimate",
        "impf": "imperfective", "pf": "perfective", "biasp": "biaspectual", "vir": "virile", "nvir": "non-virile"}


def spell_out_grammar(g):
    """'verb · impf, pf: zrobić' -> 'verb, imperfective (perfective: zrobić)'; 'noun · m inan' -> 'noun, masculine inanimate'."""
    cls, _, detail = g.partition(" · ")
    cls = cls.replace(" / ", " or ")
    if not detail:
        return cls
    extra = ""
    m = re.match(r"^(.*?)\s*(\(.*\))$", detail)
    if m:
        detail, extra = m.group(1), " " + m.group(2)
    main, _, partner = detail.partition(", ")
    words = main.split()
    if words == ["nvir", "pl"] or words == ["pl"]:
        main_txt = "plural only"
    elif words == ["impf", "pf"]:
        main_txt = "imperfective and perfective"
    else:
        seen, out = set(), []
        for w in words:
            if w in ("m", "f", "n") and seen & {"m", "f", "n"}:
                continue   # 'm pers f' (burmistrz): keep the first gender only
            seen.add(w)
            out.append(ABBR.get(w, w))
        main_txt = " ".join(out)
    if partner:
        a, _, verb = partner.partition(": ")
        main_txt += f" ({ABBR.get(a, a)}: {verb})" if verb else f", {ABBR.get(a, a)}"
    return f"{cls}, {main_txt}{extra}"


def prefix_forms(sentence, lemma):
    """Fallback: words in the sentence spelled like the lemma (istnieniu ~ istnienie)."""
    stem = lemma[:max(4, len(lemma) - 3)].lower()
    return ", ".join(dict.fromkeys(t for t in re.findall(r"[\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+", sentence) if t.lower().startswith(stem)))


def main():
    words = list(csv.DictReader(open(ROOT / "output/polish_freq_3000.tsv", encoding="utf-8"), delimiter="\t"))
    W = load_wikt(ROOT / "data/raw/wiktionary/kaikki_polish_top3000.jsonl")
    # hand-written learner glosses (cross-checked against Wiktionary) and word-class/aspect corrections
    manual_gloss = {}
    for gf in sorted((ROOT / "data/manual").glob("glosses_*.tsv")):
        for r in csv.DictReader(open(gf, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
            manual_gloss[r["lemma"]] = r["gloss"]
    pos_override = {r["lemma"]: r["pos"] for r in csv.DictReader(
        open(ROOT / "data/manual/pos_overrides.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)}
    manual_ex = defaultdict(list)
    if (ROOT / "data/manual/claude_examples.tsv").exists():
        for r in csv.DictReader(open(ROOT / "data/manual/claude_examples.tsv", encoding="utf-8"), delimiter="\t"):
            manual_ex[r["lemma"]].append((r["pl"], r["en"]))

    # i+1 order and main sentence per word (scripts/build_1t.py)
    order = {r["lemma"]: r for r in csv.DictReader(open(ROOT / "data/interim/order_1t.tsv", encoding="utf-8", newline=""),
                                                  delimiter="\t")}
    rows, no_def, missing_target = [], [], []
    for w in words:
        lemma, ours = w["lemma"], w["pos"].split("/")
        entries = W.get(lemma, [])
        # order entries: those matching our POS classes (in order of corpus frequency) first
        ordered, seen = [], set()
        for p in ours:
            for wp in WIKT_POS.get(p, []):
                for i, e in enumerate(entries):
                    if e["pos"] == wp and i not in seen:
                        ordered.append(e)
                        seen.add(i)
        if not any(gloss_list(e) for e in ordered):
            ordered = ordered + [e for e in entries if e not in ordered]
        glosses = []
        for e in ordered:
            for g in gloss_list(e):
                key = re.sub(r"\W+", " ", g.lower()).strip()
                if key not in {re.sub(r"\W+", " ", x.lower()).strip() for x in glosses}:
                    glosses.append(g)
        glosses = glosses[:MAX_GLOSSES]
        first = ordered[0] if ordered else None
        detail = head_info(first, ours[0]) if first else ""
        wikt_names = {"noun": "noun", "verb": "verb", "adj": "adjective", "adv": "adverb", "pron": "pronoun", "num": "numeral",
                      "prep": "preposition", "postp": "postposition", "conj": "conjunction", "particle": "particle",
                      "intj": "interjection", "det": "determiner"}
        used_pos = list(dict.fromkeys(wikt_names[e["pos"]] for e in ordered if e["pos"] in wikt_names and gloss_list(e)))
        pos_str = " / ".join(used_pos[:2]) if used_pos else " / ".join(POS_NAMES[p] for p in ours)
        definition = manual_gloss.get(lemma) or "; ".join(glosses)
        pos_full = pos_override.get(lemma) or (pos_str + (f" · {detail}" if detail else ""))
        if not definition:
            no_def.append(lemma)

        o = order[lemma]
        main_forms = o["forms"] or forms_of(o["pl"], lemma) or prefix_forms(o["pl"], lemma)
        if not main_forms:
            missing_target.append(f"{lemma}: {o['pl']}")
        if not o["en"].strip():
            missing_target.append(f"{lemma}: no English translation")
        main_kind = {"i+1": "i+1", "i+1 (hand-written)": "i+1_handwritten", "i+2": "i+2"}[o["kind"]]

        def bold(sent, forms):
            for f in sorted({x.strip() for x in forms.split(",") if x.strip()}, key=len, reverse=True):
                sent = re.sub(rf"(?<![\wąćęłńóśźż]){re.escape(f)}(?![\wąćęłńóśźż])", f"<b>{f}</b>", sent, count=1)
            return sent

        r = int(w["rank"])
        pos_no = int(o["position"])
        tier = (pos_no - 1) // 1000
        rows.append({
            "Number": str(pos_no), "Word": lemma, "Meaning": definition, "Grammar": spell_out_grammar(pos_full),
            "IPA": ipa_of(ordered or entries),
            "Sentence": bold(o["pl"], main_forms), "SentenceMeaning": o["en"], "SentenceAudio": "",
            "Frequency": (f"<span>rank {r}</span><span>{float(w['kwjp_ipm']):,.0f} per million words</span>"
                          f"<span>dispersion {float(w['kwjp_dp']):.2f}</span>"),
            "Notes": "",
            "Tags": " ".join([f"tier::{tier * 1000 + 1:04d}-{(tier + 1) * 1000:04d}", f"main::{main_kind}"]),
        })

    rows.sort(key=lambda x: int(x["Number"]))
    with open(ROOT / "output/anki_notes.tsv", "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t")
        wr.writeheader()
        wr.writerows(rows)
    print(f"{len(rows)} notes; no definition: {len(no_def)} {no_def}")
    print("problems (target not found / no translation):", missing_target)
    for k in ("i+1", "i+1_handwritten", "i+2"):
        print(f"main::{k}:", sum(1 for r in rows if f"main::{k} " in r["Tags"] + " "))


if __name__ == "__main__":
    main()
