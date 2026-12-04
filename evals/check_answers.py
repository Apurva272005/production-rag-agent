"""Score predictions against the labeled institute fixtures without a judge model."""
import argparse
import json
from pathlib import Path
import re


def score_answer(case, prediction):
    answer = str(prediction.get("answer", ""))
    citations = prediction.get("citations", [])
    if case["expected"] is None:
        return not citations and ("couldn’t verify" in answer.lower() or "could not verify" in answer.lower())
    references = {int(number) for number in re.findall(r"\[(\d+)\]", answer)}
    expected_source, expected_page = case["expected"]
    cited_support = any(
        cite.get("index") in references and cite.get("source_id") == expected_source
        and cite.get("page_number") == expected_page and case["evidence"].lower() in cite.get("text", "").lower()
        for cite in citations
    )
    normalize = lambda value: re.sub(r"[^\w]", "", value.casefold())
    answer_text = normalize(answer)
    return cited_support and all(normalize(phrase) in answer_text for phrase in case["answer_terms"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path, help="JSON array of AskResponse objects in fixture order")
    args = parser.parse_args()
    cases = json.loads(Path(__file__).with_name("institute_synthetic.json").read_text(encoding="utf-8"))["cases"]
    predictions = json.loads(args.predictions.read_text(encoding="utf-8"))
    if len(predictions) != len(cases):
        parser.error(f"Expected {len(cases)} predictions")
    passed = sum(score_answer(case, prediction) for case, prediction in zip(cases, predictions))
    print(json.dumps({"cases": len(cases), "grounded_answers_or_abstentions": passed,
                      "pass_rate": passed / len(cases)}, indent=2))
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
