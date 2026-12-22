import pytest
from tracekpg.evaluate import (
    confusion_counts,
    load_gold,
    precision_recall_f1,
    predict_contains,
)

# answer key for 5 pairs: 1, 2, 5 are the same entity; 3, 4 are different.
GOLD = {1: True, 2: True, 3: False, 4: False, 5: True}


# --- confusion_counts ---

def test_counts_on_a_mixed_example():
    predicted = {1: True, 2: False, 3: True, 4: True, 5: True}
    # tp: 1, 5   fp: 3, 4   fn: 2
    assert confusion_counts(GOLD, predicted) == (2, 2, 1)


def test_pairs_missing_from_gold_are_ignored():
    # pair 99 was labeled "?" so it isn't in gold: a guess about it can't count either way.
    predicted = {1: True, 2: True, 3: False, 4: False, 5: True, 99: True}
    assert confusion_counts(GOLD, predicted) == (3, 0, 0)


def test_gold_pair_with_no_prediction_counts_as_predicted_different():
    predicted = {1: True}
    # 2 and 5 are real matches nobody predicted: two misses.
    assert confusion_counts(GOLD, predicted) == (1, 0, 2)


# --- precision_recall_f1 ---

def test_perfect_predictions_score_one():
    assert precision_recall_f1(GOLD, dict(GOLD)) == (1.0, 1.0, 1.0)


def test_scores_on_a_mixed_example():
    predicted = {1: True, 2: False, 3: True, 4: True, 5: True}
    precision, recall, f1 = precision_recall_f1(GOLD, predicted)
    assert precision == pytest.approx(2 / 4)
    assert recall == pytest.approx(2 / 3)
    assert f1 == pytest.approx(2 * (0.5 * 2 / 3) / (0.5 + 2 / 3))


def test_predicting_nothing_same_does_not_crash():
    predicted = {i: False for i in GOLD}
    # no predicted positives means precision is 0/0: report 0.0, don't raise ZeroDivisionError.
    assert precision_recall_f1(GOLD, predicted) == (0.0, 0.0, 0.0)


def test_high_precision_low_recall():
    predicted = {1: True, 2: False, 3: False, 4: False, 5: False}
    precision, recall, _ = precision_recall_f1(GOLD, predicted)
    assert precision == 1.0
    assert recall == pytest.approx(1 / 3)


# --- predict_contains (baseline) ---

def test_baseline_contains():
    pairs = {
        1: {"a_text": "Detroit", "b_text": "Detroit, Michigan"},
        2: {"a_text": "Harris Corporation", "b_text": "harris"},
        3: {"a_text": "FBI", "b_text": "Federal Bureau of Investigation"},
        4: {"a_text": "Boeing", "b_text": "Airbus"},
    }
    assert predict_contains(pairs) == {1: True, 2: True, 3: False, 4: False}


# --- load_gold (plumbing) ---

def test_load_gold_skips_unsure_and_blank(tmp_path):
    path = tmp_path / "labels.csv"
    path.write_text("pair_id,model_label,model_reason\n1,1,same\n2,0,diff\n3,?,unsure\n4,,blank\n")
    assert load_gold(path, "model_label") == {1: True, 2: False}
