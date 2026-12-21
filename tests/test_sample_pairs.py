import csv
import pytest
from tracekpg import db
from tracekpg.sample_pairs import (
    CSV_COLUMNS,
    build_rows,
    name_words,
    sample_pairs,
    write_pairs_csv,
)


def make_db(tmp_path):
    conn = db.get_connection(str(tmp_path / "test.db"))
    db.init_db(conn)
    docs = {
        "AeroVironment": "AeroVironment, Inc. (AV) is based in Arlington. Stuart Hindle spoke. Hindle said yes. The U.S. Navy bought drones.",
        "Anduril": "Anduril was founded by Trae Stephens and Palmer Luckey. Stephens and Luckey met the Royal Navy in London.",
        "Boeing": "Boeing builds jets in Seattle for the U.S. Navy and NASA. Boeing Defense is in Arlington.",
    }
    names = {
        "AeroVironment": [("AeroVironment, Inc.", "org"), ("AV", "org"), ("Arlington", "place"),
                          ("Stuart Hindle", "person"), ("Hindle", "person"), ("U.S. Navy", "org")],
        "Anduril": [("Anduril", "org"), ("Trae Stephens", "person"), ("Palmer Luckey", "person"),
                    ("Stephens", "person"), ("Luckey", "person"), ("Royal Navy", "org"), ("London", "place")],
        "Boeing": [("Boeing", "org"), ("Seattle", "place"), ("U.S. Navy", "org"), ("NASA", "org"),
                   ("Boeing Defense", "org"), ("Arlington", "place")],
    }
    for title, text in docs.items():
        db.insert_document(conn, title, "url", "2026-12-21", text)
        doc_id = db.search_documents_by_keyword(conn, title)[0]["id"]
        for surface, etype in names[title]:
            db.insert_mention(conn, doc_id, surface, etype, text.find(surface))
    conn.commit()
    return conn


def test_name_words_drops_stopwords_and_punctuation():
    assert name_words("Lockheed Martin Corporation") == {"lockheed", "martin"}
    assert name_words("U.S. Navy") == {"navy"}


def test_pairs_have_same_type_and_different_names(tmp_path):
    conn = make_db(tmp_path)
    pairs = sample_pairs(db.get_mentions_for_sampling(conn), n_shared=5, n_same_doc=5, n_random=5)
    assert pairs
    for _, a, b in pairs:
        assert a["entity_type"] == b["entity_type"]
        assert a["surface_text"].lower() != b["surface_text"].lower()


def test_no_name_pair_is_sampled_twice(tmp_path):
    conn = make_db(tmp_path)
    pairs = sample_pairs(db.get_mentions_for_sampling(conn), n_shared=10, n_same_doc=10, n_random=10)
    keys = [tuple(sorted((a["surface_text"].lower(), b["surface_text"].lower()))) for _, a, b in pairs]
    assert len(keys) == len(set(keys))


def test_shared_word_pairs_really_share_a_word(tmp_path):
    conn = make_db(tmp_path)
    pairs = sample_pairs(db.get_mentions_for_sampling(conn), n_shared=5, n_same_doc=0, n_random=0)
    assert pairs
    for _, a, b in pairs:
        assert name_words(a["surface_text"]) & name_words(b["surface_text"])


def test_same_seed_gives_same_pairs(tmp_path):
    conn = make_db(tmp_path)
    mentions = db.get_mentions_for_sampling(conn)
    first = [(s, a["id"], b["id"]) for s, a, b in sample_pairs(mentions, seed=1, n_shared=3, n_same_doc=3, n_random=3)]
    second = [(s, a["id"], b["id"]) for s, a, b in sample_pairs(mentions, seed=1, n_shared=3, n_same_doc=3, n_random=3)]
    assert first == second


def test_csv_has_blank_labels_and_context(tmp_path):
    conn = make_db(tmp_path)
    rows = build_rows(conn, sample_pairs(db.get_mentions_for_sampling(conn), n_shared=3, n_same_doc=3, n_random=3))
    out = tmp_path / "pairs.csv"
    write_pairs_csv(rows, out)
    with out.open(newline="", encoding="utf-8") as f:
        read = list(csv.DictReader(f))
    assert list(read[0].keys()) == CSV_COLUMNS
    assert all(r["label"] == "" for r in read)
    assert all(r["a_text"] in r["a_context"] for r in read)


def test_existing_labels_are_not_overwritten(tmp_path):
    out = tmp_path / "pairs.csv"
    out.write_text("my labels")
    with pytest.raises(FileExistsError):
        write_pairs_csv([], out)
    assert out.read_text() == "my labels"
