#!/usr/bin/env python3
"""
Knowledge Base - standalone demo script.

Usage:
    python main.py                          # Extract knowledge from chapter04.pdf
    python main.py --pdf /path/to/file.pdf  # Use a different PDF
    python main.py --format markdown        # Markdown output (default: json)
    python main.py -o knowledge.json        # Save to file
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

# Default PDF path
DEFAULT_PDF = Path(__file__).parent.parent / "data" / "chapter04.pdf"
DEFAULT_OUTPUT = Path(__file__).parent / "output"


def main():
    parser = argparse.ArgumentParser(
        description="Knowledge Base demo - extract terms, summaries, relationships, flashcards from PDF",
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        default=DEFAULT_PDF,
        help=f"Path to PDF file (default: {DEFAULT_PDF})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output directory (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="json",
        help="Output format (default: json)",
    )
    parser.add_argument(
        "--max-terms",
        type=int,
        default=30,
        help="Max terms to extract (default: 30)",
    )
    parser.add_argument(
        "--max-flashcards",
        type=int,
        default=50,
        help="Max flashcards to generate (default: 50)",
    )
    parser.add_argument(
        "--section",
        choices=["terms", "summaries", "relationships", "flashcards", "all"],
        default="all",
        help="Which section to display (default: all)",
    )

    args = parser.parse_args()

    # Check PDF exists
    if not args.pdf.exists():
        print(f"Error: PDF file not found: {args.pdf}", file=sys.stderr)
        sys.exit(1)

    from knowledge_base import KnowledgeExtractor

    print("=" * 70)
    print("Knowledge Base Demo")
    print("=" * 70)
    print(f"PDF: {args.pdf}")
    print(f"Max terms: {args.max_terms}")
    print(f"Max flashcards: {args.max_flashcards}")
    print()

    # Extract knowledge
    print("Extracting knowledge...")
    print("-" * 70)

    extractor = KnowledgeExtractor(
        max_terms=args.max_terms,
        max_flashcards=args.max_flashcards,
    )

    start_time = time.time()
    kb = extractor.extract_from_pdf(args.pdf)
    elapsed = time.time() - start_time

    print(f"✓ Extracted in {elapsed:.2f}s")
    print(f"  Title: {kb.title}")
    print(f"  Terms: {len(kb.terms)}")
    print(f"  Summaries: {len(kb.summaries)}")
    print(f"  Relationships: {len(kb.relationships)}")
    print(f"  Flashcards: {len(kb.flashcards)}")
    print()

    # Display results
    show_all = args.section == "all"

    if show_all or args.section == "terms":
        print("=" * 70)
        print(f"TERMS ({len(kb.terms)})")
        print("=" * 70)
        for i, term in enumerate(kb.terms[:15], 1):
            print(f"\n{i}. {term.term}")
            print(f"   Definition: {term.definition[:120]}")
            if term.context:
                print(f"   Context: {term.context[:100]}...")

    if show_all or args.section == "summaries":
        print(f"\n{'=' * 70}")
        print(f"SUMMARIES ({len(kb.summaries)})")
        print("=" * 70)
        for i, summary in enumerate(kb.summaries[:10], 1):
            print(f"\n{i}. {summary.title}")
            print(f"   {summary.content[:150]}")
            if summary.key_points:
                print(f"   Key points:")
                for point in summary.key_points[:3]:
                    print(f"     • {point[:80]}")

    if show_all or args.section == "relationships":
        print(f"\n{'=' * 70}")
        print(f"RELATIONSHIPS ({len(kb.relationships)})")
        print("=" * 70)
        for i, rel in enumerate(kb.relationships[:15], 1):
            print(f"\n{i}. {rel.source}  →[{rel.relation_type}]→  {rel.target}")
            if rel.description:
                print(f"   {rel.description[:100]}")

    if show_all or args.section == "flashcards":
        print(f"\n{'=' * 70}")
        print(f"FLASHCARDS ({len(kb.flashcards)})")
        print("=" * 70)
        for i, card in enumerate(kb.flashcards[:10], 1):
            print(f"\n--- Card {i} ({card.difficulty}) ---")
            print(f"Q: {card.question}")
            print(f"A: {card.answer[:120]}")

    # Save output
    args.output.mkdir(parents=True, exist_ok=True)

    if args.format == "json":
        output_file = args.output / "knowledge.json"
        output_file.write_text(
            json.dumps(kb.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    else:
        output_file = args.output / "knowledge.md"
        output_file.write_text(_format_markdown(kb), encoding="utf-8")

    print(f"\n{'=' * 70}")
    print(f"Saved to: {output_file}")
    print("=" * 70)


def _format_markdown(kb) -> str:
    """Format knowledge base as Markdown."""
    lines: list[str] = [f"# {kb.title}\n"]

    if kb.terms:
        lines.append("## Key Terms\n")
        for term in kb.terms:
            lines.append(f"### {term.term}\n")
            lines.append(f"**Definition:** {term.definition}\n")
            if term.context:
                lines.append(f"*Context:* {term.context[:150]}\n")
            lines.append("")

    if kb.summaries:
        lines.append("## Summaries\n")
        for summary in kb.summaries:
            lines.append(f"### {summary.title}\n")
            lines.append(f"{summary.content}\n")
            if summary.key_points:
                lines.append("**Key Points:**")
                for point in summary.key_points:
                    lines.append(f"- {point}")
            lines.append("")

    if kb.relationships:
        lines.append("## Relationships\n")
        for rel in kb.relationships:
            lines.append(f"- **{rel.source}** → *{rel.relation_type}* → **{rel.target}**")
        lines.append("")

    if kb.flashcards:
        lines.append("## Flashcards\n")
        for i, card in enumerate(kb.flashcards, 1):
            lines.append(f"### Card {i} ({card.difficulty})\n")
            lines.append(f"**Q:** {card.question}\n")
            lines.append(f"**A:** {card.answer}\n")

    return "\n".join(lines)


if __name__ == "__main__":
    main()
