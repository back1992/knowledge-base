"""
Knowledge Base - concept relationship extraction.
"""

from __future__ import annotations

import re

from .models import Relationship

# ── Relationship patterns ────────────────────────────────────────────────────

_RELATION_PATTERNS_CJK = [
    # "X 包括/包含 Y" (X includes Y)
    (re.compile(r"([\u4e00-\u9fff\w]{2,15})\s*(?:包括|包含|涵盖)\s*([\u4e00-\u9fff\w]{2,15})"), "part_of"),
    # "X 是 Y 的一种/一个" (X is a type of Y)
    (re.compile(r"([\u4e00-\u9fff\w]{2,15})\s*是\s*([\u4e00-\u9fff\w]{2,15})\s*(?:的一种|的一个|的一种类型)"), "is_a"),
    # "X 导致/引起 Y" (X causes Y)
    (re.compile(r"([\u4e00-\u9fff\w]{2,15})\s*(?:导致|引起|造成)\s*([\u4e00-\u9fff\w]{2,15})"), "causes"),
    # "X 和/与 Y 相关/有关" (X is related to Y)
    (re.compile(r"([\u4e00-\u9fff\w]{2,15})\s*(?:和|与)\s*([\u4e00-\u9fff\w]{2,15})\s*(?:相关|有关|联系)"), "related_to"),
    # "X 用于/用来 Y" (X is used for Y)
    (re.compile(r"([\u4e00-\u9fff\w]{2,15})\s*(?:用于|用来|应用于)\s*([\u4e00-\u9fff\w]{2,15})"), "used_for"),
]

_RELATION_PATTERNS_EN = [
    # "X includes/contains Y"
    (re.compile(r"\b([A-Z][a-z]+)\s+(?:includes?|contains?|comprises?)\s+([a-z]+(?:\s+[a-z]+)?)\b", re.I), "part_of"),
    # "X is a type/kind of Y"
    (re.compile(r"\b([A-Z][a-z]+)\s+is\s+a\s+(?:type|kind|form)\s+of\s+([a-z]+(?:\s+[a-z]+)?)\b", re.I), "is_a"),
    # "X causes/leads to Y"
    (re.compile(r"\b([A-Z][a-z]+)\s+(?:causes?|leads?\s+to|results?\s+in)\s+([a-z]+(?:\s+[a-z]+)?)\b", re.I), "causes"),
    # "X is related to/associated with Y"
    (re.compile(r"\b([A-Z][a-z]+)\s+(?:is\s+related\s+to|is\s+associated\s+with|relates?\s+to)\s+([a-z]+(?:\s+[a-z]+)?)\b", re.I), "related_to"),
    # "X is used for/to Y"
    (re.compile(r"\b([A-Z][a-z]+)\s+(?:is\s+used\s+(?:for|to)|enables?)\s+([a-z]+(?:\s+[a-z]+)?)\b", re.I), "used_for"),
]


class RelationshipExtractor:
    """Extract relationships between concepts from text."""

    def __init__(self, max_relationships: int = 100):
        self._max_relations = max_relationships

    def extract(self, text: str, terms: list[str] | None = None) -> list[Relationship]:
        """
        Extract relationships between concepts.

        Args:
            text: Full text content
            terms: Optional list of known terms to focus on

        Returns:
            List of Relationship objects
        """
        relationships: list[Relationship] = []

        # Detect language
        is_cjk = self._is_cjk(text)
        patterns = _RELATION_PATTERNS_CJK if is_cjk else _RELATION_PATTERNS_EN

        for pattern, relation_type in patterns:
            for match in pattern.finditer(text):
                source = match.group(1).strip()
                target = match.group(2).strip()

                # Filter by known terms if provided
                # Require BOTH source and target to be known terms
                if terms:
                    if source not in terms or target not in terms:
                        continue
                    # Also skip if source == target
                    if source == target:
                        continue

                # Get context
                start = max(0, match.start() - 30)
                end = min(len(text), match.end() + 30)
                description = text[start:end].replace("\n", " ").strip()

                relationships.append(Relationship(
                    source=source,
                    target=target,
                    relation_type=relation_type,
                    description=description,
                ))


        # Co-occurrence based extraction (fallback)
        # If two terms appear in the same sentence, they're likely related
        if terms:
            sentences = text.split('。')
            for sentence in sentences:
                found_terms = [t for t in terms if t in sentence]
                # If 2+ terms in same sentence, create relationships
                if len(found_terms) >= 2:
                    # Create relationships between all pairs
                    for i, source in enumerate(found_terms):
                        for target in found_terms[i+1:]:
                            # Avoid duplicate with regex-extracted relationships
                            key = (source, target, 'related_to')
                            if key not in {(r.source, r.target, r.relation_type) for r in relationships}:
                                relationships.append(Relationship(
                                    source=source,
                                    target=target,
                                    relation_type='related_to',
                                    description=sentence.strip()[:100],
                                ))

        # Deduplicate
        seen = set()
        unique: list[Relationship] = []
        for rel in relationships:
            key = (rel.source, rel.target, rel.relation_type)
            if key not in seen:
                seen.add(key)
                unique.append(rel)

        return unique[:self._max_relations]

    def _is_cjk(self, text: str) -> bool:
        """Detect if text is primarily CJK."""
        cjk = sum(1 for c in text[:1000] if "\u4e00" <= c <= "\u9fff")
        latin = sum(1 for c in text[:1000] if c.isascii() and c.isalpha())
        return cjk > latin
