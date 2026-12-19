"""A transparent rubric for a tiny, fictional returns policy. No model calls."""
import argparse

# The passage id, category and number of days are annotations, not model output.
PASSAGES = {"P1": ("regular", 7), "P2": ("sale", 3), "P3": ("delivery", 2)}
# Retrieved passage ids, predicted deadline, passage cited as the rule for a sale item.
CASES = {
    "missing": (["P1", "P3"], 7, "P1"),
    "ignored": (["P1", "P2"], 7, "P1"),
    "lucky": (["P1", "P3"], 3, "P3"),
    "grounded": (["P1", "P2"], 3, "P2"),
}


def score(ids, days, citation):
    # Independent gold label. A number by itself cannot justify the answer.
    evidence = "P2" in ids
    supported = citation in ids and PASSAGES.get(citation) == ("sale", days)
    correct = days == 3
    return evidence, supported, correct


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fix", choices=("retrieval", "answer", "both"))
    fix = parser.parse_args().fix
    for name, (ids, days, citation) in CASES.items():
        if fix in ("retrieval", "both"):
            ids = ["P1", "P2"]
        if fix in ("answer", "both"):
            days, citation = 3, "P2"
        evidence, supported, correct = score(ids, days, citation)
        print(f"{name} evidence={int(evidence)} supported={int(supported)} correct={int(correct)}")
