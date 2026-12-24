"""Lexical retrieval over one institute's FAQs and knowledge entries (no paid services).

An optional LLM layer could later re-rank these candidates; it must only choose
among them, never write facts of its own.
"""
from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from rapidfuzz import fuzz

from app.models import FAQ, KnowledgeEntry
from app.utils.text import tokenize

FAQ_THRESHOLD = 0.55
AMBIGUITY_MARGIN = 0.03


@dataclass
class Match:
    item: FAQ | KnowledgeEntry
    score: float


class FAQIndex:
    def __init__(self, faqs: Sequence[FAQ], vocabulary: set[str]) -> None:
        self.entries: list[tuple[FAQ, list[list[str]], set[str]]] = []
        frequency: Counter[str] = Counter()
        for faq in faqs:
            variants = [tokenize(v, vocabulary) for v in [faq.question, *faq.alternatives]]
            variants = [v for v in variants if v]
            keywords = {t for word in faq.keywords for t in tokenize(word, vocabulary)}
            self.entries.append((faq, variants, keywords))
            frequency.update({t for v in variants for t in v} | keywords)
        total = max(len(faqs), 1)
        self.idf = {t: math.log(1 + total / n) for t, n in frequency.items()}
        self.unseen = math.log(1 + total)  # unknown words count strongly against a match

    def _weight(self, tokens: set[str]) -> float:
        return sum(self.idf.get(t, self.unseen) ** 2 for t in tokens)

    def search(self, tokens: list[str]) -> list[Match]:
        query = set(tokens)
        if not query:
            return []
        matches = []
        for faq, variants, keywords in self.entries:
            best = 0.0
            for variant in variants:
                words = set(variant)
                cosine = self._weight(query & words) / math.sqrt(self._weight(query) * self._weight(words))
                ratio = fuzz.token_sort_ratio(" ".join(tokens), " ".join(variant)) / 100
                best = max(best, cosine, ratio if ratio >= 0.88 else 0.0)
            if query & keywords:
                best += min(0.3, 0.2 * len(query & keywords)) * (1.0 if len(query) <= 4 else 0.5)
            if best > 0:
                matches.append(Match(faq, round(min(best, 1.0), 3)))
        return sorted(matches, key=lambda m: (-m.score, m.item.id))


def search_knowledge(entries: Sequence[KnowledgeEntry], tokens: list[str], vocabulary: set[str]) -> Match | None:
    """Return an entry only if its title is hit and it covers most of the question."""
    query = set(tokens)
    best: Match | None = None
    for entry in entries:
        title = set(tokenize(entry.title, vocabulary))
        if not query & title:
            continue
        body = title | set(tokenize(entry.content, vocabulary))
        coverage = len(query & body) / len(query)
        score = round(0.5 * coverage + 0.3 * len(query & title) / len(query), 3)
        if coverage >= 0.75 and (best is None or score > best.score):
            best = Match(entry, score)
    return best
