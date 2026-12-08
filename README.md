# GroundedCheck

GroundedCheck is a small, deterministic Python command-line tool that checks claims in an AI-generated answer against a supplied reference document. It needs no network access, paid API, or AI service.

## Problem and architecture

Answers can state details that a policy does not support. GroundedCheck splits an answer into sentence-like claims, tokenizes meaningful words, compares each claim against reference sentences, and returns per-claim evidence and a verdict. `grounded_check/checker.py` contains the matching and classification logic; `grounded_check/cli.py` handles files and readable or JSON output. Example inputs live in `examples/`, and pytest coverage lives in `tests/`.

## Installation

Use Python 3.11 or newer. No runtime packages are required. Install pytest to run tests:

```sh
python -m pip install pytest
```

Run commands from the project root.

## Run

```sh
python -m grounded_check.cli --reference examples/reference.txt --answer examples/supported_answer.txt
python -m grounded_check.cli --reference examples/reference.txt --answer examples/supported_answer.txt --json
```

The CLI reports the overall verdict, claims, evidence sentences, explanations, confidence scores, and summary counts. Missing or unreadable paths produce a friendly error and exit code 2. The Python API is `check_answer(reference_text, answer)` from `grounded_check`.

Example text output:

```text
Overall verdict: SUPPORTED

1. Customers can return products within 30 days of purchase.
   Verdict: SUPPORTED (confidence 0.99)
   Evidence:
   - Customers can return products within 30 days of purchase.
   Explanation: The reference sentence matches the claim's key terms and required numeric details.
```

## Verdicts

- **SUPPORTED**: One reference sentence has strong coverage of the claim's meaningful terms, and its numbers and time units match.
- **PARTIALLY_SUPPORTED**: Evidence matches much of the claim, but some meaningful detail is missing. This can include unsupported additions.
- **UNSUPPORTED**: No reference sentence meets the evidence threshold, or overlapping evidence conflicts on numbers, time periods, or negation.

Overall verdict is the most severe per-claim result: unsupported, then partially supported, then supported. An empty answer or reference is reported as unsupported. Confidence is a heuristic score, not a probability.

## Tests

```sh
python -m pytest -v
```

## Limitations and future improvements

Deterministic keyword matching cannot fully understand context, paraphrases, or complex semantic contradictions. It may miss valid claims phrased with different vocabulary and cannot reliably resolve nuanced scope, coreference, or compound logic. Numbers and negation receive explicit checks, but those checks are intentionally simple. Future improvements could include configurable domain vocabularies, stronger sentence segmentation, richer temporal parsing, and optional human review workflows while keeping a deterministic mode.
