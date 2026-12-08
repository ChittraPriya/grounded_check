"""Command line interface for GroundedCheck."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .checker import check_answer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check answer claims against a reference document.")
    parser.add_argument("--reference", required=True, help="Path to the reference policy text file")
    parser.add_argument("--answer", required=True, help="Path to the answer text file")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    paths = [Path(args.reference), Path(args.answer)]
    for path in paths:
        if not path.exists() or not path.is_file():
            print(f"Error: file not found: {path}", file=sys.stderr)
            return 2
    try:
        reference = paths[0].read_text(encoding="utf-8")
        answer = paths[1].read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"Error: could not read input file: {exc}", file=sys.stderr)
        return 2
    report = check_answer(reference, answer)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print(f"Overall verdict: {report['overall_verdict']}")
    for index, item in enumerate(report["claims"], 1):
        print(f"\n{index}. {item['original_claim']}\n   Verdict: {item['verdict']} (confidence {item['confidence_score']:.2f})")
        print("   Evidence:")
        if item["evidence"]:
            for evidence in item["evidence"]:
                print(f"   - {evidence}")
        else:
            print("   - None found")
        print(f"   Explanation: {item['explanation']}")
    print("\nSummary:")
    print(f"  Claims: {report['total_claims']}")
    print(f"  Supported: {report['supported_count']}")
    print(f"  Partially supported: {report['partially_supported_count']}")
    print(f"  Unsupported: {report['unsupported_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
