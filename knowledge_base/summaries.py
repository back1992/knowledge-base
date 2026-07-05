"""
Knowledge Base - section and chapter summary generation.
"""

from __future__ import annotations

import re

from .models import Summary


class SummaryGenerator:
    """Generate summaries from text sections."""

    def __init__(self, max_summaries: int = 20, max_key_points: int = 5):
        self._max_summaries = max_summaries
        self._max_kp = max_key_points

    def generate(self, text: str, sections: list[dict] | None = None) -> list[Summary]:
        """
        Generate summaries from text.

        Args:
            text: Full text content
            sections: Optional pre-detected sections with title, start, end

        Returns:
            List of Summary objects
        """
        if sections:
            return self._summarize_sections(text, sections)
        else:
            return self._summarize_by_paragraphs(text)

    def _summarize_sections(self, text: str, sections: list[dict]) -> list[Summary]:
        """Generate summaries for pre-detected sections."""
        summaries: list[Summary] = []

        for sec in sections[:self._max_summaries]:
            title = sec.get("title", "Untitled")
            section_text = text[sec.get("start", 0):sec.get("end", len(text))]

            # Extract key points (most informative sentences)
            key_points = self._extract_key_points(section_text)

            # Generate summary (first 2-3 sentences or first 200 chars)
            sentences = re.split(r"[。！？\n.!?]", section_text)
            summary_text = ". ".join(s.strip() for s in sentences[:3] if s.strip())[:200]

            if not summary_text and section_text:
                summary_text = section_text[:200].strip()

            summaries.append(Summary(
                title=title,
                content=summary_text,
                key_points=key_points,
                page_range=(sec.get("page", 0), sec.get("page", 0)),
            ))

        return summaries

    def _summarize_by_paragraphs(self, text: str) -> list[Summary]:
        """Generate summaries by splitting into paragraphs."""
        summaries: list[Summary] = []

        # Split on double newline or section headers
        paragraphs = re.split(r"\n\s*\n", text)

        for i, para in enumerate(paragraphs[:self._max_summaries]):
            para = para.strip()
            if len(para) < 50:
                continue

            # Extract title from first line
            lines = para.split("\n")
            title = lines[0].strip()[:80]
            content = para[:200].strip()

            key_points = self._extract_key_points(para)

            summaries.append(Summary(
                title=title,
                content=content,
                key_points=key_points,
            ))

        return summaries

    def _extract_key_points(self, text: str) -> list[str]:
        """Extract the most informative sentences as key points."""
        sentences = re.split(r"[。！？\n.!?]", text)
        scored: list[tuple[float, str]] = []

        definition_kw = {"定义", "是指", "概念", "含义", "即", "所谓", "defined", "means", "refers"}
        important_kw = {"重要", "关键", "核心", "主要", "important", "key", "core", "essential"}

        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 10 or len(sent) > 200:
                continue

            score = 0.0
            sent_lower = sent.lower()

            # Definition keywords
            if any(kw in sent for kw in definition_kw):
                score += 3.0

            # Importance keywords
            if any(kw in sent_lower for kw in important_kw):
                score += 2.0

            # Length bonus (prefer medium-length sentences)
            if 30 <= len(sent) <= 100:
                score += 1.0

            # Named entities (capitalized words, CJK proper nouns)
            if re.search(r"[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+", sent):
                score += 1.0
            if re.search(r"《[^》]+》", sent):
                score += 1.5

            scored.append((score, sent))

        # Sort by score descending, take top N
        scored.sort(key=lambda x: x[0], reverse=True)
        return [s for _, s in scored[:self._max_kp]]
