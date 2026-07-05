"""
Knowledge Base - data models for extracted knowledge.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Term:
    """A key term with its definition and context."""

    term: str
    definition: str
    context: str = ""
    page: int = 0
    category: str = ""

    def to_dict(self) -> dict:
        return {
            "term": self.term,
            "definition": self.definition,
            "context": self.context,
            "page": self.page,
            "category": self.category,
        }


@dataclass
class Summary:
    """A summary of a section or chapter."""

    title: str
    content: str
    key_points: list[str] = field(default_factory=list)
    page_range: tuple[int, int] = (0, 0)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "content": self.content,
            "key_points": self.key_points,
            "page_range": list(self.page_range),
        }


@dataclass
class Relationship:
    """A relationship between two concepts."""

    source: str
    target: str
    relation_type: str  # e.g., "is_a", "part_of", "causes", "related_to"
    description: str = ""

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "target": self.target,
            "relation_type": self.relation_type,
            "description": self.description,
        }


@dataclass
class Flashcard:
    """A Q&A flashcard pair."""

    question: str
    answer: str
    difficulty: str = "medium"  # easy, medium, hard
    category: str = ""
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "question": self.question,
            "answer": self.answer,
            "difficulty": self.difficulty,
            "category": self.category,
            "tags": self.tags,
        }


@dataclass
class KnowledgeBase:
    """Complete knowledge extracted from a document."""

    title: str
    terms: list[Term] = field(default_factory=list)
    summaries: list[Summary] = field(default_factory=list)
    relationships: list[Relationship] = field(default_factory=list)
    flashcards: list[Flashcard] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "terms": [t.to_dict() for t in self.terms],
            "summaries": [s.to_dict() for s in self.summaries],
            "relationships": [r.to_dict() for r in self.relationships],
            "flashcards": [f.to_dict() for f in self.flashcards],
        }
