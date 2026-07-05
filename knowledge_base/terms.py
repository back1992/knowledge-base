"""
Knowledge Base - term and definition extraction from text.
"""

from __future__ import annotations

import re

from .models import Term

# ── Definition patterns (CJK + English) ──────────────────────────────────────

# Patterns that reliably indicate definitions
_DEFINITION_PATTERNS_CJK = [
    # "X 是指 Y" / "X 定义为 Y" / "X 指的是 Y"
    re.compile(r'([\u4e00-\u9fff]{2,10})\s*(?:是指|定义为|指的是|即所谓)\s*[：:]?\s*(.{10,120}?)[。；]'),
    # "所谓X是指 Y" / "所谓X就是 Y"
    re.compile(r'所谓([\u4e00-\u9fff]{2,10})\s*(?:是指|就是|是指)\s*[：:]?\s*(.{10,120}?)[。；]'),
]

_DEFINITION_PATTERNS_EN = [
    re.compile(r'\b([A-Z][a-z]+(?:\s+[a-z]+)?)\s+(?:is|are)\s+(?:defined as|known as|called|referred to as)\s+([^.]{10,120})\.', re.I),
    re.compile(r'^([A-Z][a-z]+(?:\s+[a-z]+)?)\s*:\s*([^.]{10,120})\.', re.M),
]

# Numbered sub-concepts like "1. 完形趋向（good form）"
_SUBCONCEPT_RE = re.compile(
    r'^\d+\.\s*([\u4e00-\u9fff\w]{2,15})（([^）]+)）\s*\n(.{10,200}?)[。\n]',
    re.M
)

# Bold-style definitions: "X  Y" where X is a concept name
_CONCEPT_HEADER_RE = re.compile(
    r'^\d+\.\s*([\u4e00-\u9fff]{2,10})（[^）]*）',
    re.M
)

# Common sentence fragment patterns that should be rejected
_FRAGMENT_PATTERNS = [
    re.compile(r'^(根本|完全|基本|已经|还是|仍然|依然|其实|当然|于是|所以|因此|然而|但是|不过|虽然|如果|即使|尽管|不仅|而且)'),
    re.compile(r'^(一种|这个|那个|这些|那些|某个|某些|有的|有的)'),
    re.compile(r'(了|的|着|过|在|把|被|向|从|与|和|或)$'),
    re.compile(r'^(略了|忽略了|省略了)'),
]

# Stopwords that should not be terms
_STOPWORDS = {
    '前提', '准备', '因素', '方式',
    '一种', '两种', '三类', '几种', '多种',
    '无非', '所谓', '装车', '卸车', '误会',
    # Function words and generic terms
    '一个', '就是', '他们', '这个', '比如',
    '的信', '际传', '际传播', '择性', '的人际', '的信息',
    '新事物',
}

# N-gram noise patterns to filter out
_NGRAM_NOISE = {
    '传播', '信息', '理解', '人们', '事物', '活动', '心理',
    '方面', '左右', '认知', '机制', '感知', '影响', '效应',
    '人际', '符号', '互动', '定律', '范围', '过程', '结果', '阶段',
    '选择',
    '传播学引论', '学引论', '引论',
    '相通或相似', '相通或相', '通或相似', '类似与相近',
    '左右认知', '心理机制',
    '编码与译码',
}


def _is_sentence_fragment(text: str) -> bool:
    """Check if text looks like a sentence fragment rather than a term."""
    if len(text) > 8:
        return True
    for pat in _FRAGMENT_PATTERNS:
        if pat.search(text):
            return True
    # Reject if text contains any stopword as substring
    # (e.g. "装车过程" contains both "装车" and "过程")
    for sw in _STOPWORDS:
        if sw in text:
            return True
    return False



# Section title patterns for CJK
_SECTION_TITLE_RE = re.compile(
    r'^(?:第[一二三四五六七八九十百千]+[章节篇部])\s+([\u4e00-\u9fff][\u4e00-\u9fffA-Za-z·、与和及或]+?)\s*$',
    re.MULTILINE
)

# Common conjunctions/particles to split from titles
_TITLE_SPLITTERS = ['与', '和', '及', '或', '的', '在', '对', '关于']


def _extract_section_titles(text: str) -> list[str]:
    """Extract concept names from section/chapter titles.
    
    Examples:
        "第一节 编码与译码" -> ["编码", "译码"]
        "第二节 选择性定律" -> ["选择性定律"]
        "第三节 人际传播" -> ["人际传播"]
    """
    # Generic words to filter out
    generic_words = {
        '所讲', '理解', '而言', '活动', '机制', '心理', '认知', '感知',
        '影响', '效应', '传播', '定律', '互动', '符号',
        '左右认知', '心理机制', '编码活动',
    }
    
    titles = []
    for match in _SECTION_TITLE_RE.finditer(text):
        title_text = match.group(1).strip()
        if not title_text or len(title_text) < 2:
            continue
        
        # Split on conjunctions to get individual concepts
        parts = [title_text]
        for splitter in _TITLE_SPLITTERS:
            new_parts = []
            for part in parts:
                if splitter in part:
                    sub = [p.strip() for p in part.split(splitter) if p.strip()]
                    new_parts.extend(sub)
                else:
                    new_parts.append(part)
            parts = new_parts
        
        # Filter: keep parts that look like concept names (2-6 chars, mostly CJK)
        for part in parts:
            if 2 <= len(part) <= 6:
                cjk_chars = sum(1 for c in part if '\u4e00' <= c <= '\u9fff')
                if cjk_chars >= len(part) * 0.6:  # At least 60% CJK
                    # Filter out generic words
                    if part not in generic_words:
                        titles.append(part)
    
    return titles


def _extract_cjk_ngrams(text: str, min_count: int = 3, min_paragraphs: int = 2) -> list[tuple[str, int]]:
    """Extract frequent CJK n-grams (2-4 chars) that appear across multiple paragraphs.
    
    This is a lightweight alternative to jieba for identifying domain terms.
    Returns list of (term, count) tuples sorted by frequency.
    """
    # Split into paragraphs (approximate)
    paragraphs = re.split(r'\n\n+|[。！？]', text)
    
    # Count n-grams per paragraph and across paragraphs
    ngram_para_count: dict[str, int] = {}
    ngram_total_count: dict[str, int] = {}
    
    for para in paragraphs:
        para = para.strip()
        if len(para) < 10:
            continue
        
        seen_in_para = set()
        # Extract 2-5 char CJK sequences
        for n in (2, 3, 4, 5):
            for i in range(len(para) - n + 1):
                ngram = para[i:i+n]
                # Must be entirely CJK characters (no punctuation, spaces, or numbers)
                if not all('\u4e00' <= c <= '\u9fff' for c in ngram):
                    continue
                # Reject n-grams that start or end with function words
                _func_chars = set('的了是在把被从与和及这个那些他们她它我你有一不也就都要会能可以')
                if ngram[0] in _func_chars or ngram[-1] in _func_chars:
                    continue
                
                ngram_total_count[ngram] = ngram_total_count.get(ngram, 0) + 1
                if ngram not in seen_in_para:
                    ngram_para_count[ngram] = ngram_para_count.get(ngram, 0) + 1
                    seen_in_para.add(ngram)
    
    # Filter: must appear in multiple paragraphs and meet min_count
    candidates = []
    for ngram, para_count in ngram_para_count.items():
        if para_count >= min_paragraphs and ngram_total_count[ngram] >= min_count:
            candidates.append((ngram, para_count))
    
    # Sort by length (descending) first, then by paragraph count
    # Longer n-grams are more likely to be domain concepts
    candidates.sort(key=lambda x: (-len(x[0]), -x[1]))
    
    return candidates


class TermExtractor:
    """Extract key terms and definitions from text."""

    def __init__(self, max_terms: int = 50):
        self._max_terms = max_terms

    def extract(self, text: str, page_map: dict[int, str] | None = None, sections: list[dict] | None = None) -> list[Term]:
        """
        Extract terms and definitions from text.

        Args:
            text: Full text content (already merged paragraphs)
            page_map: Optional mapping of line index to page number

        Returns:
            List of Term objects
        """
        terms: list[Term] = []
        is_cjk = self._is_cjk(text)

        # 1. Try definition patterns
        patterns = _DEFINITION_PATTERNS_CJK if is_cjk else _DEFINITION_PATTERNS_EN
        for pattern in patterns:
            for match in pattern.finditer(text):
                term_text = match.group(1).strip()
                definition = match.group(2).strip()

                if len(term_text) < 2 or len(term_text) > 8:
                    continue

                # Strip common prefixes
                for prefix in ('所谓', '这个', '那种', '这些', '那些'):
                    if term_text.startswith(prefix):
                        term_text = term_text[len(prefix):]
                if len(term_text) < 2:
                    continue

                # Reject sentence fragments (contains verb phrases, too many chars)
                if _is_sentence_fragment(term_text):
                    continue

                terms.append(Term(
                    term=term_text,
                    definition=definition,
                    context=text[max(0, match.start() - 30):match.end() + 30].replace('\n', ' '),
                ))

        # 2. Try numbered sub-concepts (e.g. "1. 完形趋向（good form）")
        for match in _SUBCONCEPT_RE.finditer(text):
            term_text = match.group(1).strip()
            english = match.group(2).strip()
            definition = match.group(3).strip()
            terms.append(Term(
                term=term_text,
                definition=definition,
                context=f"{term_text}（{english}）",
                category="concept",
            ))

        # 3. Try concept headers without definitions
        for match in _CONCEPT_HEADER_RE.finditer(text):
            term_text = match.group(1).strip()
            # Get the following paragraph as definition
            after = text[match.end():match.end() + 300]
            definition = after.split('。')[0].strip() if '。' in after else after[:150].strip()
            if definition and len(definition) > 10:
                terms.append(Term(
                    term=term_text,
                    definition=definition,
                    context=match.group(0),
                    category="concept",
                ))

        # 4. Extract terms with importance keywords as fallback
        if len(terms) < 5:
            terms.extend(self._extract_keyword_terms(text, is_cjk))

        # 4. Extract terms from section titles (high priority)
        if sections:
            section_titles = []
            for sec in sections:
                title = sec.get('title', '')
                section_titles.extend(_extract_section_titles(title))
            
            # Add section title terms if not already captured
            existing_terms = {t.term for t in terms}
            for title_term in section_titles:
                if title_term not in existing_terms and title_term not in _STOPWORDS:
                    # Find definition in text (look for first occurrence)
                    idx = text.find(title_term)
                    if idx >= 0:
                        context = text[max(0, idx-30):min(len(text), idx+150)].replace('\n', ' ')
                        # Extract definition from context
                        defn_match = re.search(
                            rf'{re.escape(title_term)}[\s]*(?:是指|即|就是|指的是|是指|为)[\s：:]*(.{{10,100}}?)[。；\n]',
                            context
                        )
                        definition = defn_match.group(1) if defn_match else f"{title_term}是本章讨论的核心概念之一"
                        terms.append(Term(
                            term=title_term,
                            definition=definition,
                            context=context,
                            category="section_title",
                        ))
                        existing_terms.add(title_term)
        
        # Deduplicate before frequency analysis
        seen = set()
        unique: list[Term] = []
        for term in terms:
            if term.term not in seen:
                seen.add(term.term)
                unique.append(term)
        terms = unique

        # 5. Extract high-frequency CJK n-grams to supplement terms
        # Always run to catch domain concepts that regex/section miss
        if True:
            existing_terms = {t.term for t in terms}
            ngram_candidates = _extract_cjk_ngrams(text, min_count=5, min_paragraphs=5)
            # Pre-filter candidates to remove noise before processing
            filtered_candidates = []
            for ngram, count in ngram_candidates[:30]:  # Check more candidates
                # Skip if contains an existing term as substring (redundant)
                if any(term_name in ngram and term_name != ngram for term_name in existing_terms):
                    continue
                # Skip n-grams ending with "论" if shorter version exists as candidate
                if ngram.endswith('论') and ngram[:-1] in {n for n, _ in ngram_candidates}:
                    continue
                filtered_candidates.append((ngram, count))
            
            for ngram, count in filtered_candidates[:15]:  # Process top 15 clean candidates
                if ngram not in existing_terms and ngram not in _STOPWORDS:
                    # Skip if this n-gram is already captured as a term
                    if ngram in existing_terms:
                        continue
                    # Skip if this n-gram is a substring of an existing term
                    if any(ngram in t.term for t in terms if len(ngram) < len(t.term)):
                        continue
                    # Skip noise words
                    if ngram in _NGRAM_NOISE:
                        continue
                    # Skip if starts with common function characters
                    if ngram[0] in '的了是在把被从与和及':
                        continue
                    # Find definition
                    idx = text.find(ngram)
                    if idx >= 0:
                        context = text[max(0, idx-30):min(len(text), idx+150)].replace('\n', ' ')
                        defn_match = re.search(
                            rf'{re.escape(ngram)}[\s]*(?:是指|即|就是|指的是|为)[\s：:]*(.{{10,100}}?)[。；\n]',
                            context
                        )
                        definition = defn_match.group(1) if defn_match else f"{ngram}在文中出现{count}次，是重要概念"
                        terms.append(Term(
                            term=ngram,
                            definition=definition,
                            context=context,
                            category="frequency",
                        ))
                        existing_terms.add(ngram)
                        if len(terms) >= 25:
                            break
            
            # Post-filter: remove shorter frequency terms that are substrings of longer
            # frequency terms, but only if the longer term has equal or higher frequency
            freq_terms = [t for t in terms if t.category == "frequency"]
            freq_counts = {t.term: t.definition for t in freq_terms}
            terms = [t for t in terms if not (
                t.category == "frequency" and 
                any(
                    t.term != other.term and 
                    t.term in other.term and 
                    len(other.term) > len(t.term)
                    for other in freq_terms
                )
            )]
            # Also remove frequency terms that are already covered by section_title terms
            section_terms = {t.term for t in terms if t.category == "section_title"}
            terms = [t for t in terms if not (
                t.category == "frequency" and 
                any(t.term in s or s in t.term for s in section_terms)
            )]
        
        # Deduplicate by term name
        seen = set()
        unique_terms: list[Term] = []
        for term in terms:
            key = term.term
            if key not in seen:
                seen.add(key)
                unique_terms.append(term)

        return unique_terms[:self._max_terms]

    def _extract_keyword_terms(self, text: str, is_cjk: bool) -> list[Term]:
        """Fallback: extract terms that appear with definition-like keywords."""
        terms: list[Term] = []
        definition_kw = {'定义', '是指', '概念', '含义', '所谓', '指的是'} if is_cjk else {'defined', 'means', 'refers'}

        sentences = re.split(r'[。！？\n.!?]', text)
        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 15 or len(sent) > 200:
                continue

            if any(kw in sent for kw in definition_kw):
                # Extract the subject (first noun phrase)
                if is_cjk:
                    match = re.match(r'([\u4e00-\u9fff]{2,8})', sent)
                else:
                    match = re.match(r'([A-Z][a-z]+(?:\s+[a-z]+)?)', sent)

                if match:
                    term_text = match.group(1)
                    definition = sent[len(term_text):].strip().lstrip('，,、：: ')
                    if len(definition) >= 10:
                        terms.append(Term(
                            term=term_text,
                            definition=definition[:200],
                            context=sent,
                        ))

        return terms

    def _is_cjk(self, text: str) -> bool:
        """Detect if text is primarily CJK."""
        cjk = sum(1 for c in text[:1000] if '\u4e00' <= c <= '\u9fff')
        latin = sum(1 for c in text[:1000] if c.isascii() and c.isalpha())
        return cjk > latin
