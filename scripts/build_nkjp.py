"""Count lemma frequencies + dispersion (Gries' DP across documents) in the NKJP 1M manually annotated subcorpus.

Usage: python scripts/build_nkjp.py data/raw/nkjp1m data/interim/nkjp_lemmas.tsv
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CTAG_TO_POS, parse_interp  # noqa: E402

INTERP_RE = re.compile(r'<f name="interpretation">\s*<string>(.*?)</string>', re.S)
CHANNEL_RE = re.compile(r'taxonomy-NKJP-channel" target="#([^"]+)"')


def unescape(s):
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")


def main(src, out):
    src = Path(src)
    doc_counts = {}          # doc -> Counter[lemma]
    doc_sizes = {}           # doc -> tokens (non-punct, non-ignored-agglutinate)
    spoken_docs = set()
    pos_counts = defaultdict(Counter)
    for d in sorted(p for p in src.iterdir() if p.is_dir()):
        xml = (d / "ann_morphosyntax.xml").read_text(encoding="utf-8")
        hdr = (d / "header.xml").read_text(encoding="utf-8")
        if "kanal_mowiony" in CHANNEL_RE.findall(hdr):
            spoken_docs.add(d.name)
        c = Counter()
        n = 0
        for m in INTERP_RE.finditer(xml):
            lemma, ctag = parse_interp(unescape(m.group(1)))
            if ctag in ("interp", "aglt"):
                continue
            n += 1
            pos = CTAG_TO_POS.get(ctag)
            if pos is None:
                continue
            c[lemma] += 1
            pos_counts[lemma][pos] += 1
        doc_counts[d.name] = c
        doc_sizes[d.name] = n

    total = sum(doc_sizes.values())
    spoken_total = sum(doc_sizes[d] for d in spoken_docs)
    expected = {d: doc_sizes[d] / total for d in doc_sizes}
    freq = Counter()
    per_lemma_docs = defaultdict(dict)
    for d, c in doc_counts.items():
        for k, v in c.items():
            freq[k] += v
            per_lemma_docs[k][d] = v

    with open(out, "w", encoding="utf-8") as f:
        f.write("lemma\tnkjp_pos\tnkjp_freq\tnkjp_ipm\tnkjp_dp\tnkjp_range_docs\tnkjp_spoken_ipm\n")
        for lemma, fr in freq.most_common():
            docs = per_lemma_docs[lemma]
            pos = ",".join(f"{k}:{v}" for k, v in pos_counts[lemma].most_common())
            # Gries' DP: 0.5 * sum |observed share - expected share| over all documents
            dp = sum(abs(docs.get(d, 0) / fr - e) for d, e in expected.items()) / 2
            sp = sum(v for d, v in docs.items() if d in spoken_docs)
            f.write(f"{lemma}\t{pos}\t{fr}\t{fr / total * 1e6:.2f}\t{dp:.4f}\t{len(docs)}\t{sp / spoken_total * 1e6:.2f}\n")
    print(f"docs={len(doc_sizes)} tokens={total} spoken_docs={len(spoken_docs)} spoken_tokens={spoken_total} lemmas={len(freq)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
