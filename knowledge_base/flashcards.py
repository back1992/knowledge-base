"""
Knowledge Base - flashcard Q&A generation for spaced repetition.
"""

from __future__ import annotations

import re

from .models import Flashcard, Term


class FlashcardGenerator:
    """Generate flashcard Q&A pairs from terms and text."""

    def __init__(self, max_flashcards: int = 100):
        self._max_flashcards = max_flashcards

    def generate(self, terms: list[Term], text: str = "") -> list[Flashcard]:
        """
        Generate flashcards from extracted terms.

        Args:
            terms: List of Term objects with definitions
            text: Optional full text for additional context

        Returns:
            List of Flashcard objects
        """
        flashcards: list[Flashcard] = []

        for term in terms:
            # Definition flashcard
            if term.definition:
                flashcards.append(Flashcard(
                    question=f"什么是 {term.term}？" if self._is_cjk(term.term) else f"What is {term.term}?",
                    answer=term.definition,
                    difficulty="medium",
                    category=term.category,
                    tags=["definition", term.term],
                ))

            # Reverse flashcard (definition → term)
            if term.definition and len(term.definition) > 15:
                # Truncate definition for question
                q_def = term.definition[:100] + "..." if len(term.definition) > 100 else term.definition
                flashcards.append(Flashcard(
                    question=f"以下描述的是什么概念？{q_def}" if self._is_cjk(term.term) else f"What concept does this describe? {q_def}",
                    answer=term.term,
                    difficulty="hard",
                    category=term.category,
                    tags=["reverse", term.term],
                ))

        # Generate additional flashcards from key sentences if we have text
        if text and len(flashcards) < self._max_flashcards:
            flashcards.extend(self._generate_from_sentences(text, terms))

        return flashcards[:self._max_flashcards]

    def _generate_from_sentences(self, text: str, known_terms: list[Term]) -> list[Flashcard]:
        """Generate fill-in-the-blank flashcards from key sentences."""
        flashcards: list[Flashcard] = []
        term_names = {t.term for t in known_terms}

        # Split into sentences
        sentences = re.split(r"[。！？\n.!?]", text)

        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 20 or len(sent) > 150:
                continue

            # Check if sentence contains any known term
            for term_name in term_names:
                if term_name in sent:
                    # Create fill-in-the-blank
                    blanked = sent.replace(term_name, "______", 1)
                    is_cjk = self._is_cjk(term_name)

                    flashcards.append(Flashcard(
                        question=f"填空：{blanked}" if is_cjk else f"Fill in the blank: {blanked}",
                        answer=term_name,
                        difficulty="easy",
                        tags=["fill_blank", term_name],
                    ))
                    break  # Only one flashcard per sentence

        return flashcards

    def _is_cjk(self, text: str) -> bool:
        """Detect if text contains CJK characters."""
        return any("\u4e00" <= c <= "\u9fff" for c in text)
