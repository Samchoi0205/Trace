"""Day 7: score same-entity predictions against the labeled pairs.

Every pair is one yes/no question: "are these two mentions the same entity?"
  gold       the answer key   {pair_id: True/False}  (pairs labeled ? are left out)
  predicted  a matcher's guess {pair_id: True/False}
Run: python -m tracekpg.evaluate
"""
import csv

from tracekpg.config import GOLD_LABEL_COLUMN, GOLD_LABELS_FILE, LABEL_PAIRS_FILE


# --- plumbing: reading the CSV files ---

def load_gold(path=GOLD_LABELS_FILE, column=GOLD_LABEL_COLUMN):
    """{pair_id: True/False} from the answer key. "1" -> True, "0" -> False; "?" and blanks are skipped."""
    gold = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            label = row[column].strip()
            if label in ("1", "0"):
                gold[int(row["pair_id"])] = label == "1"
    return gold


def load_pairs(path=LABEL_PAIRS_FILE):
    """{pair_id: row} with a_text, b_text, type, contexts, etc. from the sampled pairs file."""
    with open(path, newline="", encoding="utf-8") as f:
        return {int(row["pair_id"]): row for row in csv.DictReader(f)}


# --- the metrics: YOU write these three (tests in tests/test_evaluate.py) ---

def confusion_counts(gold, predicted):
    """Return (tp, fp, fn), counting only pair_ids that are in gold.

    tp: gold True,  predicted True    (correctly merged)
    fp: gold False, predicted True    (wrongly merged)
    fn: gold True,  predicted False   (missed a real match)
    """
    tp = fp = fn = 0
    for pair_id, truth in gold.items():
        guess = predicted.get(pair_id, False)
        if truth and guess:
            tp += 1
        elif guess and not truth:
            fp += 1
        elif truth and not guess:
            fn += 1
    return tp, fp, fn
    


def precision_recall_f1(gold, predicted):
    """Return (precision, recall, f1) as floats. Any 0/0 counts as 0.0 instead of crashing."""
    tp, fp, fn = confusion_counts(gold, predicted)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0 
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0 
    f1 = 2 * ((precision * recall) / (precision + recall)) if (precision * recall) > 0 else 0.0

    return precision, recall, f1 


# --- a baseline matcher, so there is something to score before Day 8 ---

def predict_contains(pairs):
    """{pair_id: True/False}: True when one name, lowercased, appears inside the other.
    "Detroit" / "Detroit, Michigan" -> True. "FBI" / "Federal Bureau of Investigation" -> False.
    """
    predicted = {}
    for pair_id, row in pairs.items(): 
        a = row["a_text"].lower()
        b = row["b_text"].lower()
        predicted[pair_id] = a in b or b in a 
    return predicted

        
    


def main():
    gold = load_gold()
    pairs = load_pairs()
    predicted = predict_contains(pairs)
    tp, fp, fn = confusion_counts(gold, predicted)
    precision, recall, f1 = precision_recall_f1(gold, predicted)
    print(f"Scored {len(gold)} labeled pairs ({sum(gold.values())} same, {len(gold) - sum(gold.values())} different)")
    print("Matcher: baseline 'one name contains the other'")
    print(f"  TP {tp}  FP {fp}  FN {fn}")
    print(f"  precision {precision:.3f}  recall {recall:.3f}  F1 {f1:.3f}")


if __name__ == "__main__":
    main()
