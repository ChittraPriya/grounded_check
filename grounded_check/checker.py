"""Simple deterministic checks of answer claims against a reference text.

This module uses lexical overlap and explicit checks for numbers and negation.
It is deliberately transparent, but it cannot replace semantic review.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

Verdict = str
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "for", "from",
    "in", "is", "it", "must", "of", "on", "or", "the", "their", "this", "to",
    "under", "within", "with", "after", "before", "product", "products",
}
NEGATIONS = {"no", "not", "never", "cannot", "can't", "without", "neither", "nor"}
NUMBER_PATTERN = re.compile(r"\b\d+(?:\.\d+)?\b")


def normalize_text(text: str) -> str:
    """Lowercase and normalize whitespace and typographic punctuation."""
    text = text.replace("’", "'").replace("–", "-").replace("—", "-")
    return " ".join(text.lower().split())


def split_into_claims(answer: str) -> list[str]:
    """Split an answer into sentence-like claims, keeping decimals intact."""
    normalized = answer.strip()
    if not normalized:
        return []
    parts = re.split(r"(?<=[.!?])\s+|\n+|\s+[•;]\s+", normalized)
    claims: list[str] = []
    for part in parts:
        part = re.sub(r"^[\s•\-*\d.)]+", "", part).strip()
        if part:
            claims.append(part)
    return claims


def tokenize(text: str) -> list[str]:
    """Return meaningful lowercase words, excluding common function words."""
    return [word for word in re.findall(r"[a-z]+(?:'[a-z]+)?|\d+(?:\.\d+)?", normalize_text(text))
            if word not in STOP_WORDS]


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def _numbers(text: str) -> list[str]:
    return NUMBER_PATTERN.findall(normalize_text(text))


def _has_negation(text: str) -> bool:
    return bool(set(tokenize(text)) & NEGATIONS)


def find_matching_evidence(claim: str, reference_text: str) -> list[dict[str, Any]]:
    """Find reference sentences with meaningful lexical overlap.

    Candidate strength combines claim token coverage and Jaccard similarity.
    Numbers and temporal units must also match; this avoids treating a shared
    topic as evidence for a different quantity or time period.
    """
    claim_tokens = set(tokenize(claim))
    if not claim_tokens:
        return []
    claim_numbers = _numbers(claim)
    claim_time = set(re.findall(r"\b(?:business\s+days?|days?|weeks?|months?|years?|hours?)\b", normalize_text(claim)))
    matches: list[dict[str, Any]] = []
    for sentence in _sentences(reference_text):
        ref_tokens = set(tokenize(sentence))
        overlap = claim_tokens & ref_tokens
        coverage = len(overlap) / len(claim_tokens)
        union = claim_tokens | ref_tokens
        jaccard = len(overlap) / len(union) if union else 0.0
        ref_numbers = _numbers(sentence)
        ref_time = set(re.findall(r"\b(?:business\s+days?|days?|weeks?|months?|years?|hours?)\b", normalize_text(sentence)))
        number_match = not claim_numbers or claim_numbers == ref_numbers
        time_match = not claim_time or claim_time == ref_time
        # Require strong coverage and at least two content terms. A single
        # generic shared word is never enough to count as evidence.
        if len(overlap) >= 2 and coverage >= 0.55 and number_match and time_match:
            matches.append({"text": sentence, "coverage": coverage, "jaccard": jaccard})
    return sorted(matches, key=lambda item: (item["coverage"], item["jaccard"]), reverse=True)


def detect_contradictions(claim: str, reference_text: str) -> list[str]:
    """Return reference sentences that overlap but conflict in numbers or negation."""
    claim_tokens = set(tokenize(claim))
    conflicts: list[str] = []
    for sentence in _sentences(reference_text):
        overlap = claim_tokens & set(tokenize(sentence))
        if len(overlap) < 2:
            continue
        numbers_differ = bool(_numbers(claim) and _numbers(sentence) and _numbers(claim) != _numbers(sentence))
        time_differ = bool(
            re.search(r"\b(?:business\s+days?|days?|weeks?|months?|years?|hours?)\b", normalize_text(claim))
            and re.search(r"\b(?:business\s+days?|days?|weeks?|months?|years?|hours?)\b", normalize_text(sentence))
            and re.findall(r"\b(?:business\s+days?|days?|weeks?|months?|years?|hours?)\b", normalize_text(claim))
            != re.findall(r"\b(?:business\s+days?|days?|weeks?|months?|years?|hours?)\b", normalize_text(sentence))
        )
        negation_differs = _has_negation(claim) != _has_negation(sentence)
        if numbers_differ or time_differ or negation_differs:
            conflicts.append(sentence)
    return conflicts


def classify_claim(claim: str, reference_text: str) -> dict[str, Any]:
    """Classify one claim and explain the evidence used."""
    matches = find_matching_evidence(claim, reference_text)
    conflicts = detect_contradictions(claim, reference_text)
    if matches:
        best = matches[0]
        score = min(0.99, 0.55 + 0.35 * best["coverage"] + 0.1 * best["jaccard"])
        verdict: Verdict = "SUPPORTED" if best["coverage"] >= 0.85 else "PARTIALLY_SUPPORTED"
        explanation = "The reference sentence matches the claim's key terms and required numeric details."
        evidence = [item["text"] for item in matches]
    elif conflicts:
        verdict, score = "UNSUPPORTED", 0.9
        evidence = conflicts
        explanation = "The reference discusses the same details but conflicts on a number, time period, or negation."
    else:
        verdict, score = "UNSUPPORTED", 0.15
        evidence = []
        explanation = "No reference sentence met the minimum meaningful word-overlap threshold."
    return {
        "original_claim": claim,
        "verdict": verdict,
        "confidence_score": round(score, 2),
        "evidence": evidence,
        "explanation": explanation,
    }


def check_answer(reference_text: str, answer: str) -> dict[str, Any]:
    """Check all answer claims and return verdicts and counts."""
    results = [classify_claim(claim, reference_text) for claim in split_into_claims(answer)]
    counts = Counter(item["verdict"] for item in results)
    if not results or not reference_text.strip():
        overall = "UNSUPPORTED"
    elif counts["UNSUPPORTED"]:
        overall = "UNSUPPORTED"
    elif counts["PARTIALLY_SUPPORTED"]:
        overall = "PARTIALLY_SUPPORTED"
    else:
        overall = "SUPPORTED"
    return {
        "overall_verdict": overall,
        "total_claims": len(results),
        "supported_count": counts["SUPPORTED"],
        "partially_supported_count": counts["PARTIALLY_SUPPORTED"],
        "unsupported_count": counts["UNSUPPORTED"],
        "claims": results,
    }
