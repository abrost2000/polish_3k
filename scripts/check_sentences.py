"""Lemmatise arbitrary Polish sentences exactly like the Tatoeba pipeline (spaCy + Morfeusz2).

Used to verify hand-written i+1 sentences. As a script it reports, for each sentence in
data/manual/i1_sentences.tsv, every lemma that is not yet known at that word's position.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

_nlp = None


def lemmatize_sentences(texts):
    """-> list of [(form, lemma), ...] per sentence (punctuation removed)."""
    global _nlp
    import spacy
    from lemmatize_tatoeba import token_pairs
    if _nlp is None:
        _nlp = spacy.load("pl_core_news_md", disable=["ner"])
    score = {}
    for r in csv.DictReader(open(ROOT / "data/interim/wordlist_full.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        score[r["lemma"]] = float(r["score"])
    mid_caps = set()
    for r in csv.DictReader(open(ROOT / "data/interim/tatoeba_lemmatized.tsv", encoding="utf-8"), delimiter="\t",
                            quoting=csv.QUOTE_NONE, escapechar="\\"):
        mid_caps.update(w for w in re.findall(r"[\w-]+", r["text"])[1:] if w[:1].isupper())
    for t in texts:
        mid_caps.update(w for w in re.findall(r"[\w-]+", t)[1:] if w[:1].isupper())
    out = []
    for doc in _nlp.pipe(texts):
        toks = [t for t in doc if not t.is_punct and not t.is_space]
        out.append(token_pairs(toks, score, mid_caps))
    return out
