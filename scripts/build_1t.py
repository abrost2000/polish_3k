"""Order the 3000 words i+1 style ("1T" / snowball) and pick each card's main sentence.

Order: frequency order, but a word may be pulled forward by up to WINDOW places when that lets it have
a sentence whose only new word is the target; no word is ever delayed by more than WINDOW places. Words are "known" once their card has appeared.
Free words: names and other capitalised words (Tom, Boston, Francuz). Sentences containing any other
word outside the 3000 list are not used.

Main sentence per card, in order of preference:
  1. Tatoeba i+1 (only new word = target)
  2. hand-written i+1 from data/manual/i1_sentences.tsv (re-verified here)
  3. Tatoeba i+2 (one extra new word, preferably one coming up soon)
  4. otherwise: listed in data/interim/needs_i1.tsv for a hand-written sentence

Usage: python scripts/build_1t.py   (paths are fixed relative to the repo)
"""
import bz2
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
csv.field_size_limit(10**7)
WINDOW = 25
MAXLEN = 12


def read_tsv(path, **kw):
    return list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t", **kw))


def unknown_set(lemmas, known):
    return {l for l in lemmas if not l[:1].isupper() and l not in known}


def load_tatoeba(rank):
    """-> {sid: (text, owner, n_words, lemmas, forms_by_lemma)} for usable sentences."""
    out = {}
    for r in read_tsv(ROOT / "data/interim/tatoeba_lemmatized.tsv", quoting=csv.QUOTE_NONE, escapechar="\\"):
        n = int(r["n_words"])
        if not 2 <= n <= MAXLEN:
            continue
        pairs = [p.rsplit("|", 1) for p in r["tokens"].split()]
        lem = {l for _, l in pairs}
        if any(l not in rank for l in lem if not l[:1].isupper()):
            continue
        forms = defaultdict(list)
        for f, l in pairs:
            forms[l].append(f)
        out[int(r["pol_id"])] = (r["text"], r["owner"], n, lem, forms)
    return out


def load_translations(sids):
    src = ROOT / "data/raw/tatoeba"
    eng_native = set()
    for line in open(src / "user_languages.csv", encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 3 and p[0] == "eng" and p[1] == "5":
            eng_native.add(p[2])
    links = defaultdict(list)
    for line in bz2.open(src / "pol-eng_links.tsv.bz2", "rt", encoding="utf-8"):
        a, b = map(int, line.split("\t"))
        if a in sids:
            links[a].append(b)
    need = {e for es in links.values() for e in es}
    eng = {}
    for line in bz2.open(src / "eng_sentences_detailed.tsv.bz2", "rt", encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if int(p[0]) in need:
            eng[int(p[0])] = (p[2], p[3])
    best = {}
    for pid, es in links.items():
        c = sorted(((e, *eng[e]) for e in es if e in eng), key=lambda c: (c[2] not in eng_native, len(c[1])))
        if c:
            best[pid] = c[0]
    return best


def sentence_penalty(text, n, lemmas, target_forms=(), rank=None):
    names = sum(1 for l in lemmas if l[:1].isupper())
    pen = names * 1.0 + (0 if 3 <= n <= 8 else abs(n - 5.5) * 0.4) + (0.5 if "Tom" in text else 0)
    # the highlighted form is itself another list word (e.g. 'to' tagged as 'ten'): confusing as a main sentence
    if rank and any(f.lower() in rank and f.lower() != t for t, f in target_forms):
        pen += 5
    return pen


def main():
    words = read_tsv(ROOT / "output/polish_freq_3000.tsv")
    rank = {w["lemma"]: int(w["rank"]) for w in words}
    gloss = {}
    for gf in sorted((ROOT / "data/manual").glob("glosses_*.tsv")):
        for r in read_tsv(gf, quoting=csv.QUOTE_NONE):
            gloss[r["lemma"]] = r["gloss"]

    tat = load_tatoeba(rank)
    trans = load_translations(set(tat))
    tat = {sid: v for sid, v in tat.items() if sid in trans}
    containing = defaultdict(list)
    for sid, (_, _, _, lem, _) in tat.items():
        for l in lem:
            if not l[:1].isupper():
                containing[l].append(sid)

    manual = defaultdict(list)
    mpath = ROOT / "data/manual/i1_sentences.tsv"
    manual_lemmas = {}
    if mpath.exists():
        from check_sentences import lemmatize_sentences
        mrows = read_tsv(mpath, quoting=csv.QUOTE_NONE)
        lemmatized = lemmatize_sentences([r["pl"] for r in mrows])
        for r, pairs in zip(mrows, lemmatized):
            manual[r["lemma"]].append((r["pl"], r["en"]))
            manual_lemmas[r["pl"]] = pairs

    # forced main sentences, e.g. card 1 'być' -> 'Jestem Marek.' (data/manual/main_overrides.tsv)
    overrides = {}
    opath = ROOT / "data/manual/main_overrides.tsv"
    if opath.exists():
        from check_sentences import lemmatize_sentences
        orows = read_tsv(opath, quoting=csv.QUOTE_NONE)
        for r, pairs in zip(orows, lemmatize_sentences([r["pl"] for r in orows])):
            overrides[r["lemma"]] = (r["pl"], r["en"], pairs)

    byrank = sorted(rank, key=rank.get)
    known, used, order, needs = set(), set(), [], []

    def pen(s, w):
        text, _, n, lem, forms = tat[s]
        return sentence_penalty(text, n, lem, [(w, f) for f in forms[w]], rank)

    def i1_cands(w):
        return [sid for sid in containing[w] if sid not in used and unknown_set(tat[sid][3], known) == {w}]

    while len(order) < len(byrank):
        pending = [w for w in byrank if w not in known][: WINDOW + 1]
        if len(order) + 1 - rank[pending[0]] >= WINDOW:
            w = pending[0]   # already WINDOW places late: place it now, whatever sentence it gets
        else:
            w = next((p for p in pending if i1_cands(p)), pending[0])
        entry = {"lemma": w, "rank": rank[w], "kind": "", "sid": "", "pl": "", "en": "", "forms": "", "extra_new": ""}
        c1 = i1_cands(w)
        if w in overrides:
            pl, en, pairs = overrides[w]
            unk = unknown_set({l for _, l in pairs}, known)
            if unk <= {w} and w in {l for _, l in pairs}:
                entry.update(kind="i+1 (hand-written)", pl=pl, en=en,
                             forms=", ".join(dict.fromkeys(f for f, l in pairs if l == w)))
                known.add(w)
                order.append(entry)
                continue
            print(f"  ! override for {w} rejected (other new words {sorted(unk - {w})}): {pl}")
        if c1:
            sid = min(c1, key=lambda s: (pen(s, w), s))
            entry.update(kind="i+1", sid=sid)
        else:
            ok_manual = None
            for pl, en in manual.get(w, []):
                # a derived form may be analysed back to its verb (ustalenia -> ustalić, położony -> położyć):
                # in a sentence written for w, a token spelled like w counts as w
                stem = w[:max(4, len(w) - 3)]
                pairs = [(f, w if (l != w and f.lower().startswith(stem)) else l) for f, l in manual_lemmas[pl]]
                unk = unknown_set({l for _, l in pairs}, known)
                if unk == {w}:
                    ok_manual = (pl, en, pairs)
                    break
                print(f"  ! hand-written sentence for {w} (#{len(order) + 1}) has other new words {sorted(unk - {w})}: {pl}")
            if ok_manual:
                pl, en, pairs = ok_manual
                entry.update(kind="i+1 (hand-written)", pl=pl, en=en,
                             forms=", ".join(dict.fromkeys(f for f, l in pairs if l == w)))
            else:
                c2 = [sid for sid in containing[w] if sid not in used and len(unknown_set(tat[sid][3], known)) == 2]
                if c2:
                    def key(s):
                        other = next(iter(unknown_set(tat[s][3], known) - {w}))
                        return (rank[other] - rank[w] > 300, pen(s, w), rank[other], s)
                    sid = min(c2, key=key)
                    entry.update(kind="i+2", sid=sid, extra_new=next(iter(unknown_set(tat[sid][3], known) - {w})))
                else:
                    entry.update(kind="needs hand-written")
                    needs.append((len(order) + 1, w, rank[w], gloss.get(w, "")))
        if entry["sid"]:
            sid = entry["sid"]
            used.add(sid)
            text, owner, _, _, forms = tat[sid]
            eid, etext, eowner = trans[sid]
            entry.update(pl=text, en=etext, forms=", ".join(dict.fromkeys(forms[w])),
                         owner=owner, eng_id=eid, eng_owner=eowner)
        known.add(w)
        order.append(entry)

    cols = ["position", "lemma", "rank", "kind", "sid", "pl", "en", "forms", "extra_new", "owner", "eng_id", "eng_owner"]
    with open(ROOT / "data/interim/order_1t.tsv", "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=cols, delimiter="\t", extrasaction="ignore")
        wr.writeheader()
        for i, e in enumerate(order, 1):
            wr.writerow({"position": i, **e})
    with open(ROOT / "data/interim/needs_i1.tsv", "w", encoding="utf-8", newline="") as f:
        f.write("position\tlemma\trank\tgloss\n")
        for row in needs:
            f.write("\t".join(map(str, row)) + "\n")

    kinds = defaultdict(lambda: defaultdict(int))
    for i, e in enumerate(order):
        kinds[i // 500][e["kind"]] += 1
    for b in sorted(kinds):
        print(f"cards {b * 500 + 1:4d}-{b * 500 + 500:4d}: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds[b].items())))
    disp = sorted(abs(i + 1 - e["rank"]) for i, e in enumerate(order))
    print(f"rank displacement: median {disp[len(disp) // 2]}, max {disp[-1]}; still needing hand-written: {len(needs)}")


if __name__ == "__main__":
    main()
