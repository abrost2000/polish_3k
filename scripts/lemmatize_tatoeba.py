"""Lemmatise Polish Tatoeba sentences (native-speaker owned, with an English translation).

Each token's lemma is chosen from Morfeusz2's analyses (SGJP/NKJP conventions, same as the corpora),
using spaCy's contextual POS/lemma to pick between candidates.

Usage: python scripts/lemmatize_tatoeba.py data/raw/tatoeba data/interim/wordlist_full.tsv data/interim/tatoeba_lemmatized.tsv
Output columns: pol_id, text, owner, n_words, tokens (space-separated 'form|lemma' pairs, punctuation removed)
"""
import bz2
import csv
from collections import defaultdict
import re
import sys
from functools import lru_cache
from pathlib import Path

import morfeusz2
import spacy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CTAG_TO_POS, clean_morf_lemma  # noqa: E402

csv.field_size_limit(10**7)

# spaCy (UD) POS -> compatible coarse NKJP classes
UPOS_COMPAT = {
    "NOUN": {"noun"}, "PROPN": {"noun"}, "VERB": {"verb"}, "AUX": {"verb", "pred"},
    "ADJ": {"adj", "verb"}, "DET": {"adj", "pron", "noun", "num"}, "PRON": {"pron", "noun", "adj"},
    "ADV": {"adv", "pred", "part"}, "ADP": {"prep"}, "CCONJ": {"conj", "part"}, "SCONJ": {"conj", "adv"},
    "PART": {"part", "adv", "conj"}, "NUM": {"num", "adj", "noun"}, "INTJ": {"interj", "part"},
}

morf = morfeusz2.Morfeusz()


@lru_cache(maxsize=None)
def morf_cands(form, lower_only=False):
    out = set()
    for f in ({form.lower()} if lower_only else {form, form.lower()}):
        for _, _, (_orth, lemma, tag, *_rest) in morf.analyse(f):
            ctag = tag.split(":")[0]
            pos = CTAG_TO_POS.get(ctag)
            if pos is None:  # skips aglt ('-em' = być), ign (unknown), etc.
                continue
            out.add((clean_morf_lemma(lemma), pos))
    return frozenset(out)


def choose(tok, score, force_lower=False):
    """force_lower: sentence-initial capitalised word that never appears capitalised mid-sentence,
    i.e. not a name ('Rusz się!' -> ruszyć, not a name 'Rusz')."""
    cands = morf_cands(tok.text, force_lower)
    sp_lemma = tok.lemma_.split()[0] if tok.lemma_.strip() else tok.text
    lemmas = {l for l, _ in cands}
    if not cands:
        return sp_lemma.lower() if (tok.pos_ != "PROPN" or force_lower) else sp_lemma
    for l in (sp_lemma, sp_lemma.lower()):
        if l in lemmas:
            return l
    compat = UPOS_COMPAT.get(tok.pos_, set()) if not (force_lower and tok.pos_ == "PROPN") else set()
    pool = {l for l, p in cands if p in compat} or lemmas
    return max(pool, key=lambda l: score.get(l, 0.0))


@lru_cache(maxsize=None)
def extra_segment_lemmas(form, primary):
    """Lemmas of the other parts of a fused word: 'lubiłbyś' = lubić + by (+ aglt -ś, ignored).
    Returns lemmas (one per extra segment) not equal to the primary lemma."""
    segs = defaultdict(set)
    for f in {form, form.lower()}:
        for start, end, (_o, lemma, tag, *_r) in morf.analyse(f):
            if CTAG_TO_POS.get(tag.split(":")[0]):
                segs[(start, end)].add(clean_morf_lemma(lemma))
    if len({s for s, _ in segs}) < 2:
        return ()
    out = []
    for lem in segs.values():
        if primary in lem:
            continue
        out.append(min(lem))  # e.g. {'by'}
    return tuple(dict.fromkeys(l for l in out if l != primary))


def token_pairs(toks, score, mid_caps):
    """[(form, lemma), ...] for a sentence; fused words contribute one pair per extra part."""
    pairs = []
    for j, t in enumerate(toks):
        lem = choose(t, score, force_lower=(j == 0 and t.text[:1].isupper() and t.text not in mid_caps))
        pairs.append((t.text, lem))
        pairs.extend((t.text, x) for x in extra_segment_lemmas(t.text, lem))
    return pairs


def main(src, wordlist, out):
    src = Path(src)
    score = {}
    with open(wordlist, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            score[row["lemma"]] = float(row["score"])

    native = set()
    with open(src / "user_languages.csv", encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3 and p[0] == "pol" and p[1] == "5":
                native.add(p[2])
    with bz2.open(src / "pol-eng_links.tsv.bz2", "rt", encoding="utf-8") as f:
        linked = {int(l.split("\t")[0]) for l in f}

    sents = []
    with bz2.open(src / "pol_sentences_detailed.tsv.bz2", "rt", encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            sid, text, owner = int(p[0]), p[2], p[3]
            if owner in native and sid in linked:
                sents.append((sid, text, owner))
    print(f"{len(sents)} sentences to process", flush=True)
    # capitalised word forms seen mid-sentence anywhere are names (Tom, Boston); other
    # sentence-initial capitals are ordinary words that just start the sentence
    mid_caps = set()
    for _, text, _ in sents:
        words = re.findall(r"[\w-]+", text)
        mid_caps.update(w for w in words[1:] if w[:1].isupper())

    nlp = spacy.load("pl_core_news_md", disable=["ner"])
    with open(out, "w", encoding="utf-8", newline="") as fo:
        w = csv.writer(fo, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["pol_id", "text", "owner", "n_words", "tokens"])
        for i, (doc, (sid, text, owner)) in enumerate(zip(nlp.pipe((s[1] for s in sents), batch_size=512), sents)):
            toks = [t for t in doc if not t.is_punct and not t.is_space]
            pairs = [f"{f}|{l}" for f, l in token_pairs(toks, score, mid_caps)]
            w.writerow([sid, text.replace("\t", " "), owner, len(toks), " ".join(p.replace(" ", "_") for p in pairs)])
            if i % 10000 == 0:
                print(i, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
