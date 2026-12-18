import json
import pytest
from tracekpg import db, extract

# these tests never call the real API: call_model is replaced with a fake that counts its calls.

TEXT = "Anduril Industries was founded by Palmer Luckey in Irvine, California. Luckey also founded Oculus."

GOOD_ANSWER = json.dumps({
    "entities": [
        {"text": "Anduril Industries", "type": "org"},
        {"text": "Palmer Luckey", "type": "person"},
        {"text": "Luckey", "type": "person"},
        {"text": "Irvine, California", "type": "place"},
        {"text": "Palmer Luckey", "type": "person"},
    ],
    "facts": [
        {"subject": "Anduril Industries", "predicate": "founded by", "object": "Palmer Luckey"},
        {"subject": "Luckey", "predicate": "founded", "object": "Oculus"},
        {"subject": "Oculus", "predicate": "founded by", "object": "Luckey"},
    ],
})


def make_db(tmp_path):
    conn = db.get_connection(str(tmp_path / "test.db"))
    db.init_db(conn)
    db.insert_document(conn, "Anduril Industries", "url", "2026-10-10", TEXT)
    return conn


@pytest.fixture
def fake_model(monkeypatch):
    calls = []

    def fake_call_model(client, title, text):
        calls.append(title)
        return fake_call_model.answer, {"input_tokens": 0, "output_tokens": 0}

    fake_call_model.answer = GOOD_ANSWER
    monkeypatch.setattr(extract, "call_model", fake_call_model)
    monkeypatch.setattr(extract, "EXTRACT_LOG_FILE", "/dev/null")
    fake_call_model.calls = calls
    return fake_call_model


def test_second_run_uses_cache_not_api(tmp_path, fake_model):
    conn = make_db(tmp_path)
    extract.extract_document(conn, None, 1, cache_dir=tmp_path / "cache")
    extract.extract_document(conn, None, 1, cache_dir=tmp_path / "cache")
    assert fake_model.calls == ["Anduril Industries"]


def test_rerun_does_not_duplicate_mentions(tmp_path, fake_model):
    conn = make_db(tmp_path)
    extract.extract_document(conn, None, 1, cache_dir=tmp_path / "cache")
    extract.extract_document(conn, None, 1, cache_dir=tmp_path / "cache")
    assert db.count_mentions(conn) == 4  # "Palmer Luckey" listed twice, stored once


def test_offsets_point_at_the_name_in_the_text(tmp_path, fake_model):
    conn = make_db(tmp_path)
    extract.extract_document(conn, None, 1, cache_dir=tmp_path / "cache")
    for m in db.get_mentions_for_document(conn, 1):
        assert TEXT[m["char_offset"]:].startswith(m["surface_text"])


def test_fact_with_unknown_subject_is_dropped(tmp_path, fake_model):
    conn = make_db(tmp_path)
    extract.extract_document(conn, None, 1, cache_dir=tmp_path / "cache")
    subjects = [f["subject"] for f in db.get_facts_for_document(conn, 1)]
    assert subjects == ["Anduril Industries", "Luckey"]  # the "Oculus" fact had no matching mention


def test_malformed_answer_is_logged_not_fatal(tmp_path, fake_model):
    conn = make_db(tmp_path)
    fake_model.answer = '{"entities": [ {"text": "Anduril'  # cut off mid-answer
    assert extract.extract_document(conn, None, 1, cache_dir=tmp_path / "cache") is False
    assert db.count_mentions(conn) == 0
    # the bad answer is still cached on disk, so it can be inspected later
    assert (tmp_path / "cache" / extract.PROMPT_VERSION / "1.json").exists()


def test_answer_missing_lists_is_rejected():
    with pytest.raises(extract.ExtractionError):
        extract.parse_extraction('{"entities": []}')


def test_name_not_in_text_gets_no_offset():
    assert extract.find_offset(TEXT, "Lockheed Martin") is None
