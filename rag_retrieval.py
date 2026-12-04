from __future__ import annotations

import re
from typing import Any

_WORD = re.compile(r"[^\W_]+")
_STOP_WORDS = set(
    "a an and are as at be been by can could did do does for from how i in is it me "
    "of on or our please should tell that the their them there these they this to was "
    "were what when where which who why will with would you your about give find show".split()
)
CONTEXT_CHAR_LIMIT = 6500


def tokenize(text: str) -> list[str]:
    words = _WORD.findall(text.lower())
    return [word[:-1] if len(word) > 4 and word.isalpha() and word.endswith("s")
            and not word.endswith(("ss", "us", "is")) else word for word in words]


def query_terms(question: str) -> tuple[str, ...]:
    """Keep exact names, numbers, and codes while skipping common question words."""
    terms = dict.fromkeys(
        word for word in tokenize(question)
        if (len(word) > 1 or word.isdigit()) and word not in _STOP_WORDS
    )
    return tuple(sorted(terms, key=lambda term: not any(char.isdigit() for char in term))[:8])


def select_context(
    candidates: list[dict[str, Any]], terms: tuple[str, ...], top_k: int,
) -> list[dict[str, Any]]:
    """Blend vector position with keyword coverage, then fit nonredundant passages."""
    weights = {term: 2 if any(char.isdigit() for char in term) else 1 for term in terms}
    codes = {term for term in terms if weights[term] == 2 and not term.isdecimal()}
    total_weight = sum(weights.values()) or 1
    scored = []
    for position, match in enumerate(candidates):
        text = (match.get("text") or "").strip()
        if not text:
            continue
        words = set(tokenize(text))
        coverage = sum(weights[term] for term in weights.keys() & words) / total_weight
        relevance = 1 / (1 + position / 12) + 1.25 * coverage + 0.5 * bool(codes & words)
        scored.append((relevance, match, text, words))

    selected: list[dict[str, Any]] = []
    seen_passages: dict[tuple, list[tuple[str, set[str]]]] = {}
    remaining = CONTEXT_CHAR_LIMIT
    for _, match, text, words in sorted(scored, key=lambda item: item[0], reverse=True):
        page = (match.get("source_id"), match.get("page_number", 1))
        previous = seen_passages.setdefault(page, [])
        normalized = " ".join(text.lower().split())
        if any(
            normalized == prior_text or len(words & prior_words) >= .9 * max(len(words), len(prior_words), 1)
            for prior_text, prior_words in previous
        ):
            continue

        # Account for the heading, including the actual source label.
        available = remaining - len(str(page[0])) - 48
        if available < min(len(text), 100):
            continue
        excerpt = text
        if len(text) > available:
            excerpt = text[:available - 1]
            parts = excerpt.rsplit(maxsplit=1)
            excerpt = (parts[0] if len(parts) > 1 and len(parts[0]) >= available * .8 else excerpt) + "…"
        selected.append({**match, "text": excerpt})
        previous.append((normalized, words))
        remaining -= len(excerpt) + len(str(page[0])) + 48
        if len(selected) == top_k:
            break
    return selected
