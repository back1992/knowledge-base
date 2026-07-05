"""
Knowledge Base - extract structured knowledge from PDF documents.

Extracts:
- Key terms and definitions
- Section summaries with key points
- Concept relationships (is_a, part_of, causes, related_to, used_for)
- Flashcard Q&A pairs for spaced repetition

Usage:
    from knowledge_base import KnowledgeExtractor

    extractor = KnowledgeExtractor()
    kb = extractor.extract_from_pdf("chapter.pdf")

    print(f"Terms: {len(kb.terms)}")
    print(f"Flashcards: {len(kb.flashcards)}")
"""

from .models import Term, Summary, Relationship, Flashcard, KnowledgeBase
from .extractor import KnowledgeExtractor

__all__ = [
    "Term",
    "Summary",
    "Relationship",
    "Flashcard",
    "KnowledgeBase",
    "KnowledgeExtractor",
]

__version__ = "1.0.0"
