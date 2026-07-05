# Knowledge Base

Extract structured knowledge from PDF documents: terms, definitions, summaries, relationships, and flashcards.

## Installation

```bash
pip install -e .
```

For LLM-enhanced mode (future):
```bash
pip install -e ".[llm]"
export LLM_API_KEY=your_dashscope_key
```

## Usage

### CLI

```bash
# Extract all knowledge (JSON output)
knowledge-base chapter.pdf

# Markdown output
knowledge-base chapter.pdf --format markdown

# Save to file
knowledge-base chapter.pdf -o knowledge.json

# Configure extraction limits
knowledge-base chapter.pdf --max-terms 30 --max-flashcards 50
```

### Python API

```python
from knowledge_base import KnowledgeExtractor

# Extract knowledge from PDF
extractor = KnowledgeExtractor()
kb = extractor.extract_from_pdf("chapter.pdf")

# Access extracted data
for term in kb.terms:
    print(f"{term.term}: {term.definition}")

for card in kb.flashcards:
    print(f"Q: {card.question}")
    print(f"A: {card.answer}")
```

### Export to JSON

```python
import json
from knowledge_base import KnowledgeExtractor

extractor = KnowledgeExtractor()
kb = extractor.extract_from_pdf("chapter.pdf")

# Export as JSON
with open("knowledge.json", "w", encoding="utf-8") as f:
    json.dump(kb.to_dict(), f, indent=2, ensure_ascii=False)
```

## Features

### Terms and Definitions
Extracts key terms with their definitions using pattern matching:
- "X 是指 Y" (Chinese definition patterns)
- "X is defined as Y" (English definition patterns)
- Important terms with context keywords

### Summaries
Generates section summaries with key points:
- Automatic section detection
- Key point extraction using sentence scoring
- Supports CJK and English text

### Relationships
Extracts concept relationships:
- `is_a` - X is a type of Y
- `part_of` - X includes/contains Y
- `causes` - X causes/leads to Y
- `related_to` - X is related to Y
- `used_for` - X is used for Y

### Flashcards
Generates Q&A pairs for spaced repetition:
- Definition flashcards (What is X?)
- Reverse flashcards (definition → term)
- Fill-in-the-blank flashcards
- Difficulty levels: easy, medium, hard

## Output Format

### JSON
```json
{
  "title": "Chapter 4: Data Structures",
  "terms": [
    {
      "term": "数组",
      "definition": "固定大小的顺序容器",
      "context": "数组是固定大小的顺序容器...",
      "page": 5,
      "category": ""
    }
  ],
  "summaries": [
    {
      "title": "4.1 数组",
      "content": "数组是固定大小的顺序容器...",
      "key_points": ["数组支持随机访问", "插入删除需要移动元素"],
      "page_range": [5, 10]
    }
  ],
  "relationships": [
    {
      "source": "数组",
      "target": "数据结构",
      "relation_type": "is_a",
      "description": "数组是一种基本的数据结构"
    }
  ],
  "flashcards": [
    {
      "question": "什么是 数组？",
      "answer": "固定大小的顺序容器",
      "difficulty": "medium",
      "category": "",
      "tags": ["definition", "数组"]
    }
  ]
}
```

### Markdown
Human-readable format with sections for terms, summaries, relationships, and flashcards.

## Features

- **Bilingual**: Works with Chinese and English text
- **Standalone**: No Django or database dependencies
- **Configurable**: Adjust extraction limits
- **Multiple formats**: JSON and Markdown output
- **Full study toolkit**: Terms, summaries, relationships, flashcards
