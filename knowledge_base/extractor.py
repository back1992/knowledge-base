"""
Knowledge Base - main extraction orchestrator.

Uses the same PDF text merging logic as rag-indexer to produce clean paragraphs
before running term extraction, summaries, relationships, and flashcards.
"""

from __future__ import annotations

import re
from pathlib import Path

import fitz

from .models import KnowledgeBase
from .terms import TermExtractor
from .summaries import SummaryGenerator
from .relationships import RelationshipExtractor
from .flashcards import FlashcardGenerator

# Section header patterns
_HEADER_RE = re.compile(
    r'^(第[一二三四五六七八九十\d]+[章节篇部]|'
    r'\d+\.\d+|'
    r'[A-Z]\.\s|'
    r'Chapter\s|Part\s|Section\s)',
    re.I
)

_GARBAGE_RE = re.compile(
    r'^[\s\x08\u200b\u2003\u0c5c\u00a0]*$|^[^\u4e00-\u9fff\w]{1,3}$'
)


def _is_cjk_pair(a: str, b: str) -> bool:
    def is_cjk(c: str) -> bool:
        return '\u4e00' <= c <= '\u9fff' or c in '，。！？、；：""''（）《》'
    return is_cjk(a) or is_cjk(b)


def _merge_lines(lines: list[str]) -> str:
    """Merge PDF lines into proper paragraphs (same logic as rag-indexer)."""
    if not lines:
        return ""

    paragraphs: list[str] = []
    current = ""

    for line in lines:
        line = line.replace('\x08', '').replace('\u200b', '').strip()

        if not line or _GARBAGE_RE.match(line):
            if current:
                paragraphs.append(current)
                current = ""
            continue

        if _HEADER_RE.match(line):
            if current:
                paragraphs.append(current)
            paragraphs.append(line)
            current = ""
            continue

        if not current:
            current = line
            continue

        prev_ends_sentence = current[-1] in '。！？.!?"")）》'

        if prev_ends_sentence:
            paragraphs.append(current)
            current = line
        else:
            if _is_cjk_pair(current[-1], line[0]):
                current += line
            else:
                current += ' ' + line

    if current:
        paragraphs.append(current)

    return '\n'.join(paragraphs)


def _extract_sections(text: str) -> list[dict]:
    """Detect sections from merged text with title, start/end positions."""
    lines = text.split('\n')
    sections: list[dict] = []
    current_title = ""
    current_start = 0

    pos = 0
    for line in lines:
        line = line.strip()
        if _HEADER_RE.match(line):
            if current_title:
                sections.append({
                    "title": current_title,
                    "start": current_start,
                    "end": pos,
                    "page": 0,
                })
            current_title = line
            current_start = pos
        pos += len(line) + 1

    # Add last section
    if current_title:
        sections.append({
            "title": current_title,
            "start": current_start,
            "end": len(text),
            "page": 0,
        })

    return sections


class KnowledgeExtractor:
    """Extract complete knowledge from a PDF document."""

    def __init__(
        self,
        max_terms: int = 50,
        max_summaries: int = 20,
        max_relationships: int = 100,
        max_flashcards: int = 100,
    ):
        self._term_extractor = TermExtractor(max_terms=max_terms)
        self._summary_gen = SummaryGenerator(max_summaries=max_summaries)
        self._relation_extractor = RelationshipExtractor(max_relationships=max_relationships)
        self._flashcard_gen = FlashcardGenerator(max_flashcards=max_flashcards)

    def extract_from_pdf(self, pdf_path: str | Path) -> KnowledgeBase:
        """
        Extract knowledge from a PDF file.

        Merges PDF line breaks into clean paragraphs before extraction.
        """
        doc = fitz.open(str(pdf_path))
        try:
            all_text = []
            for page in doc:
                lines = page.get_text().split('\n')
                merged = _merge_lines(lines)
                all_text.append(merged)
        finally:
            doc.close()

        full_text = '\n'.join(all_text)

        # Get title from first paragraph (skip page numbers / garbage)
        title = self._extract_title(full_text, Path(pdf_path).stem)

        return self.extract_from_text(full_text, title)

    def extract_from_text(self, text: str, title: str = "Untitled") -> KnowledgeBase:
        """
        Extract knowledge from plain text.
        """
        # Detect sections
        sections = _extract_sections(text)

        # Extract terms and definitions
        terms = self._term_extractor.extract(text, sections=sections if sections else None)

        # Generate summaries (with sections if available)
        summaries = self._summary_gen.generate(text, sections if sections else None)

        # Extract relationships
        term_names = [t.term for t in terms]
        relationships = self._relation_extractor.extract(text, terms=term_names)

        # Generate flashcards
        flashcards = self._flashcard_gen.generate(terms, text)

        return KnowledgeBase(
            title=title,
            terms=terms,
            summaries=summaries,
            relationships=relationships,
            flashcards=flashcards,
        )

    def _extract_title(self, text: str, fallback: str) -> str:
        """Extract title from first meaningful paragraph."""
        lines = text.split('\n')
        for line in lines[:10]:
            line = line.strip()
            # Skip page numbers and short garbage
            if line.isdigit():
                continue
            if _GARBAGE_RE.match(line):
                continue
            if 3 <= len(line) <= 100:
                return line
        return fallback
