"""
Knowledge Base CLI.

Usage:
    knowledge-base <pdf_file>                    # Extract all knowledge
    knowledge-base <pdf_file> --format json      # JSON output (default)
    knowledge-base <pdf_file> --format markdown  # Markdown output
    knowledge-base <pdf_file> -o knowledge.json  # Save to file
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="knowledge-base",
        description="Extract structured knowledge from PDF documents",
    )
    parser.add_argument("pdf_file", help="Path to PDF file")
    parser.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="json",
        help="Output format (default: json)",
    )
    parser.add_argument(
        "-o", "--output",
        help="Output file path (default: stdout)",
    )
    parser.add_argument(
        "--max-terms",
        type=int,
        default=50,
        help="Maximum number of terms to extract (default: 50)",
    )
    parser.add_argument(
        "--max-flashcards",
        type=int,
        default=100,
        help="Maximum number of flashcards to generate (default: 100)",
    )

    args = parser.parse_args(argv)

    pdf_path = Path(args.pdf_file)
    if not pdf_path.exists():
        print(f"Error: PDF file not found: {pdf_path}", file=sys.stderr)
        return 1

    # Extract knowledge
    from .extractor import KnowledgeExtractor

    extractor = KnowledgeExtractor(
        max_terms=args.max_terms,
        max_flashcards=args.max_flashcards,
    )
    kb = extractor.extract_from_pdf(pdf_path)

    # Format output
    if args.format == "json":
        output = json.dumps(kb.to_dict(), indent=2, ensure_ascii=False)
    else:
        output = _format_markdown(kb)

    # Write output
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"Knowledge base saved to: {args.output}", file=sys.stderr)
    else:
        print(output)

    # Print summary to stderr
    print(
        f"\nExtracted: {len(kb.terms)} terms, {len(kb.summaries)} summaries, "
        f"{len(kb.relationships)} relationships, {len(kb.flashcards)} flashcards",
        file=sys.stderr,
    )

    return 0


def _format_markdown(kb) -> str:
    """Format knowledge base as Markdown."""
    lines: list[str] = []

    lines.append(f"# {kb.title}\n")

    # Terms
    if kb.terms:
        lines.append("## Key Terms\n")
        for term in kb.terms:
            lines.append(f"### {term.term}\n")
            lines.append(f"**Definition:** {term.definition}\n")
            if term.context:
                lines.append(f"*Context:* {term.context[:100]}...\n")
            lines.append("")

    # Summaries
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

    # Relationships
    if kb.relationships:
        lines.append("## Relationships\n")
        for rel in kb.relationships[:20]:
            lines.append(f"- **{rel.source}** → *{rel.relation_type}* → **{rel.target}**")
        lines.append("")

    # Flashcards
    if kb.flashcards:
        lines.append("## Flashcards\n")
        for i, card in enumerate(kb.flashcards[:20], 1):
            lines.append(f"### Card {i} ({card.difficulty})\n")
            lines.append(f"**Q:** {card.question}\n")
            lines.append(f"**A:** {card.answer}\n")
            lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
