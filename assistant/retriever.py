"""Hybrid BM25 + lexical/heading booster retriever over handbook sections."""
from __future__ import annotations

import re
from rank_bm25 import BM25Okapi

from assistant.chunker import SectionChunk

STOPWORDS = {
    "the", "is", "at", "which", "on", "a", "an", "and", "or", "for", "to",
    "in", "of", "i", "my", "me", "we", "our", "do", "does", "can", "get",
    "what", "how", "many", "much", "when", "where", "who", "be", "are", "was",
    "were", "with", "as", "by", "if", "it", "its", "from", "that", "this",
    "there", "per", "year", "day", "days",
}


def _stem(word: str) -> str:
    """Lightweight suffix normalization for English plurals/verb forms."""
    if len(word) <= 3 or word.isdigit():
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("es") and len(word) > 4:
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenizer preserving numbers and section codes."""
    clean = re.sub(r"(?<=\d),(?=\d)", "", text.lower())
    tokens = re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)*", clean)
    return [_stem(t) for t in tokens if t not in STOPWORDS and len(t) > 1]


class HandbookRetriever:
    """Indexes active handbook sections and retrieves top-k candidates."""

    def __init__(self, chunks: list[SectionChunk], exclude_superseded: bool = True):
        if exclude_superseded:
            self.chunks = [c for c in chunks if not c.is_superseded]
        else:
            self.chunks = list(chunks)

        self.corpus_tokens = [
            tokenize(f"{c.section_title} {c.section_title} {c.section_title} {c.chapter} {c.content}")
            for c in self.chunks
        ]
        self.bm25 = BM25Okapi(self.corpus_tokens) if self.corpus_tokens else None

    def retrieve(self, query: str, top_k: int = 6, mode: str = "hybrid") -> list[tuple[SectionChunk, float]]:
        """Return top_k (SectionChunk, score) pairs. Supports mode='bm25' or mode='hybrid'."""
        if not self.chunks or not self.bm25:
            return []

        q_tokens = tokenize(query)
        if not q_tokens:
            return []

        bm25_scores = self.bm25.get_scores(q_tokens)
        max_bm25 = max(bm25_scores) if max(bm25_scores) > 0 else 1.0

        results: list[tuple[SectionChunk, float]] = []
        q_set = set(q_tokens)
        explicit_sec = set(re.findall(r"\b(?:[A-Z]\.\d+|\d+\.\d+)\b", query))

        for idx, chunk in enumerate(self.chunks):
            norm_bm25 = float(bm25_scores[idx]) / max_bm25
            if mode == "bm25":
                score = norm_bm25
            else:
                title_tokens = set(tokenize(chunk.section_title))
                overlap = len(q_set & title_tokens) / max(len(title_tokens), 1)
                sec_boost = 0.5 if chunk.section_id in explicit_sec else 0.0
                score = (0.70 * norm_bm25) + (0.30 * overlap) + sec_boost

            results.append((chunk, score))

        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]