"""Day 7: sample mention pairs into a CSV for hand labeling (same entity or not).

Random pairs would be almost all obviously different, so the sample is biased toward
hard cases on purpose, in three groups (strata):
  shared_word    same type, share a meaningful word   ("Trae Stephens" / "Stephens")
  same_document  same type, same article              ("AV" / "AeroVironment")
  random         same type, anywhere                  (easy "different" pairs)
Scores measured on this set are scores on hard cases, not on all possible pairs.
"""
import argparse
import csv
import random
import re
from collections import defaultdict
from pathlib import Path

from tracekpg import db
from tracekpg.config import (
    DB_FILENAME,
    LABEL_CONTEXT_CHARS,
    LABEL_PAIRS_FILE,
    PAIR_SAMPLE_SEED,
    PAIR_STOPWORDS,
    PAIRS_RANDOM,
    PAIRS_SAME_DOCUMENT,
    PAIRS_SHARED_WORD,
)

CSV_COLUMNS = [
    "pair_id", "label", "notes",
    "a_text", "b_text", "type", "a_context", "b_context", "a_doc", "b_doc",
    "stratum", "a_id", "b_id",
]
# a stratum gives up after this many tries per pair wanted, so a tiny database can't loop forever.
MAX_TRIES_PER_PAIR = 200


def name_words(surface_text):
    """Lowercase words of a name, minus stopwords: "Lockheed Martin Corp." -> {"lockheed", "martin"}."""
    words = re.findall(r"[a-z0-9]+", surface_text.lower())
    return {w for w in words if w not in PAIR_STOPWORDS}


def same_name(a, b):
    return a["surface_text"].strip().lower() == b["surface_text"].strip().lower()


def pair_key(a, b):
    """Order-free key on the two names, so "AV / AeroVironment" isn't labeled twice from two articles."""
    return tuple(sorted((a["surface_text"].lower(), b["surface_text"].lower())))


def context(raw_text, mention, width=LABEL_CONTEXT_CHARS):
    offset = mention["char_offset"]
    if offset is None:
        return "(name not found verbatim in the article)"
    start = max(0, offset - width)
    end = offset + len(mention["surface_text"]) + width
    snippet = raw_text[start:end].replace("\n", " ")
    return f"...{snippet}..."


def try_add(pair, chosen, seen):
    a, b = pair
    if a["id"] == b["id"] or a["entity_type"] != b["entity_type"] or same_name(a, b):
        return False
    key = pair_key(a, b)
    if key in seen:
        return False
    seen.add(key)
    chosen.append(pair)
    return True


def sample_shared_word(mentions, n, rng, seen):
    by_word = defaultdict(list)
    for m in mentions:
        for w in name_words(m["surface_text"]):
            by_word[(m["entity_type"], w)].append(m)
    starters = [m for m in mentions if name_words(m["surface_text"])]
    chosen = []
    for _ in range(n * MAX_TRIES_PER_PAIR):
        if len(chosen) == n or not starters:
            break
        a = rng.choice(starters)
        word = rng.choice(sorted(name_words(a["surface_text"])))
        b = rng.choice(by_word[(a["entity_type"], word)])
        try_add((a, b), chosen, seen)
    return chosen


def sample_same_document(mentions, n, rng, seen):
    by_doc_type = defaultdict(list)
    for m in mentions:
        by_doc_type[(m["document_id"], m["entity_type"])].append(m)
    groups = [g for g in by_doc_type.values() if len(g) >= 2]
    chosen = []
    for _ in range(n * MAX_TRIES_PER_PAIR):
        if len(chosen) == n or not groups:
            break
        a, b = rng.sample(rng.choice(groups), 2)
        try_add((a, b), chosen, seen)
    return chosen


def sample_random(mentions, n, rng, seen):
    by_type = defaultdict(list)
    for m in mentions:
        by_type[m["entity_type"]].append(m)
    types = sorted(t for t, group in by_type.items() if len(group) >= 2)
    chosen = []
    for _ in range(n * MAX_TRIES_PER_PAIR):
        if len(chosen) == n or not types:
            break
        a, b = rng.sample(by_type[rng.choice(types)], 2)
        if a["document_id"] != b["document_id"]:
            try_add((a, b), chosen, seen)
    return chosen


def sample_pairs(mentions, seed=PAIR_SAMPLE_SEED, n_shared=PAIRS_SHARED_WORD,
                 n_same_doc=PAIRS_SAME_DOCUMENT, n_random=PAIRS_RANDOM):
    """Returns a shuffled list of (stratum, mention_a, mention_b). No name pair appears twice."""
    rng = random.Random(seed)
    seen = set()
    tagged = []
    for stratum, sampler, n in [
        ("shared_word", sample_shared_word, n_shared),
        ("same_document", sample_same_document, n_same_doc),
        ("random", sample_random, n_random),
    ]:
        tagged += [(stratum, a, b) for a, b in sampler(mentions, n, rng, seen)]
    # shuffled so the labeler isn't primed by seeing all the look-alikes together.
    rng.shuffle(tagged)
    return tagged


def build_rows(conn, tagged_pairs):
    texts = {}

    def raw_text(document_id):
        if document_id not in texts:
            texts[document_id] = db.get_document(conn, document_id)["raw_text"]
        return texts[document_id]

    rows = []
    for i, (stratum, a, b) in enumerate(tagged_pairs, start=1):
        rows.append({
            "pair_id": i, "label": "", "notes": "",
            "a_text": a["surface_text"], "b_text": b["surface_text"], "type": a["entity_type"],
            "a_context": context(raw_text(a["document_id"]), a),
            "b_context": context(raw_text(b["document_id"]), b),
            "a_doc": a["title"], "b_doc": b["title"],
            "stratum": stratum, "a_id": a["id"], "b_id": b["id"],
        })
    return rows


def write_pairs_csv(rows, out_path=LABEL_PAIRS_FILE, force=False):
    out = Path(out_path)
    # labels are an hour of hand work: never overwrite them by accident.
    if out.exists() and not force:
        raise FileExistsError(f"{out} already exists (it may hold your labels). Use --force to overwrite.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main(db_path=DB_FILENAME, out_path=LABEL_PAIRS_FILE, force=False):
    conn = db.get_connection(db_path)
    tagged = sample_pairs(db.get_mentions_for_sampling(conn))
    rows = build_rows(conn, tagged)
    conn.close()
    write_pairs_csv(rows, out_path, force)
    counts = defaultdict(int)
    for stratum, _, _ in tagged:
        counts[stratum] += 1
    print(f"Wrote {len(rows)} pairs to {out_path}: " + ", ".join(f"{k} {v}" for k, v in counts.items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sample mention pairs into a CSV for hand labeling.")
    parser.add_argument("--force", action="store_true", help="overwrite an existing pairs file")
    args = parser.parse_args()
    main(force=args.force)
