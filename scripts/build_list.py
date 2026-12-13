"""Merge KWJP100 (2011-2020, 100M words) and NKJP1M (1M words, incl. spoken) lemma lists into one ranked list.

Ranking ("harmonised score"): weighted geometric mean of dispersion-adjusted frequencies,
    adjusted = ipm * (1 - DP)            (Gries' DP: 0 = evenly spread, 1 = concentrated in few texts)
    score    = adjusted_KWJP ** 0.75  *  adjusted_NKJP ** 0.25
KWJP dominates (100x larger, more recent); NKJP adds spoken + internet language.

Usage: python scripts/build_list.py data/raw/kwjp data/interim/nkjp_lemmas.tsv data/interim/wordlist_full.tsv
"""
import csv
import gzip
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CTAG_TO_POS  # noqa: E402

W_KWJP, W_NKJP = 0.75, 0.25
VALID = re.compile(r"^[a-ząćęłńóśźż]+(-[a-ząćęłńóśźż]+)*$")  # lowercase Polish words only (drops names, numbers, symbols)
GENRES = {"publicystyka": "news", "fikcja": "fiction", "fakt": "nonfiction"}


def read_kwjp(path):
    """-> {lemma: {'freq','ipm','arf','dp_weighted','pos': Counter}}"""
    out = defaultdict(lambda: {"freq": 0.0, "ipm": 0.0, "arf": 0.0, "dpw": 0.0, "pos": Counter()})
    with gzip.open(path, "rt", encoding="utf-8") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            lemma, ctag, freq, ipm, arf, dp = row[0], row[1], float(row[2]), float(row[3]), float(row[4]), float(row[5])
            pos = CTAG_TO_POS.get(ctag)
            if pos is None:
                continue
            e = out[lemma]
            e["freq"] += freq
            e["ipm"] += ipm
            e["arf"] += arf
            e["dpw"] += dp * freq
            e["pos"][pos] += freq
    return out


def main(kwjp_dir, nkjp_path, out_path):
    kwjp_dir = Path(kwjp_dir)
    kw = read_kwjp(kwjp_dir / "kwjp100-slowa-lemma-all.csv.gz")
    genre = {g: read_kwjp(kwjp_dir / f"kwjp100-slowa-lemma-{k}.csv.gz") for k, g in GENRES.items()}
    nk = {}
    with open(nkjp_path, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            nk[row["lemma"]] = row

    nkjp_floor = 0.5  # ipm floor for lemmas missing from the 1M corpus (~half an occurrence)
    rows = []
    for lemma in set(kw) | set(nk):
        if not VALID.match(lemma):
            continue
        k = kw.get(lemma)
        n = nk.get(lemma)
        k_ipm = k["ipm"] if k else 0.0
        k_dp = k["dpw"] / k["freq"] if k and k["freq"] else 1.0
        n_ipm = float(n["nkjp_ipm"]) if n else 0.0
        n_dp = float(n["nkjp_dp"]) if n else 1.0
        adj_k = max(k_ipm * (1 - k_dp), 0.01)
        adj_n = max(n_ipm * (1 - n_dp), nkjp_floor)
        score = math.exp(W_KWJP * math.log(adj_k) + W_NKJP * math.log(adj_n))
        if k:
            tot = sum(k["pos"].values())
            pos = "/".join(p for p, c in k["pos"].most_common() if c / tot >= 0.10)
        else:
            pos = "/".join(p.split(":")[0] for p in n["nkjp_pos"].split(",")[:1])
        rows.append({
            "lemma": lemma,
            "pos": pos,
            "score": round(score, 2),
            "kwjp_freq": int(k["freq"]) if k else 0,
            "kwjp_ipm": round(k_ipm, 2),
            "kwjp_arf_ipm": round(k["arf"] / k["freq"] * k_ipm, 2) if k and k["freq"] else 0,
            "kwjp_dp": round(k_dp, 4),
            "kwjp_ipm_news": round(genre["news"][lemma]["ipm"], 2) if lemma in genre["news"] else 0,
            "kwjp_ipm_fiction": round(genre["fiction"][lemma]["ipm"], 2) if lemma in genre["fiction"] else 0,
            "kwjp_ipm_nonfiction": round(genre["nonfiction"][lemma]["ipm"], 2) if lemma in genre["nonfiction"] else 0,
            "nkjp_freq": int(n["nkjp_freq"]) if n else 0,
            "nkjp_ipm": round(n_ipm, 2),
            "nkjp_dp": round(n_dp, 4) if n else "",
            "nkjp_range_docs": int(n["nkjp_range_docs"]) if n else 0,
            "nkjp_spoken_ipm": float(n["nkjp_spoken_ipm"]) if n else 0,
        })
    rows.sort(key=lambda r: -r["score"])
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["rank"] + list(rows[0]), delimiter="\t")
        w.writeheader()
        for i, r in enumerate(rows, 1):
            w.writerow({"rank": i, **r})
    print(f"{len(rows)} lemmas written")


if __name__ == "__main__":
    main(*sys.argv[1:4])
