"""NLP-based resume skill extraction using spaCy, NLTK, and curated taxonomy normalization."""

import re
from functools import lru_cache

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
import spacy
from spacy.matcher import PhraseMatcher

from modules.seed_data import SKILL_CATALOG


@lru_cache(maxsize=1)
def _load_spacy_nlp():
    """Load spaCy English model with safe fallback to blank pipeline."""
    try:
        return spacy.load("en_core_web_sm", disable=["ner", "parser"])
    except Exception:
        return spacy.blank("en")


@lru_cache(maxsize=1)
def _get_nltk_tools():
    """Return NLTK lemmatizer and stopwords set with safe fallback if corpora are missing."""
    lemmatizer = WordNetLemmatizer()
    try:
        sw = set(stopwords.words("english"))
    except (LookupError, OSError):
        sw = {"the", "and", "is", "in", "to", "of", "for", "with", "on", "at", "a", "an"}
    return lemmatizer, sw


@lru_cache(maxsize=1)
def _build_skill_indices():
    """Build alias-to-canonical lookup tables and spaCy PhraseMatcher."""
    nlp = _load_spacy_nlp()
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")

    alias_to_skill = {}
    canonical_map = {}

    for item in SKILL_CATALOG:
        canonical = item["name"]
        category = item["category"]
        canonical_map[canonical.lower()] = (canonical, category)

        phrases = [canonical] + item.get("aliases", [])
        patterns = []
        for phrase in phrases:
            p_low = phrase.strip().lower()
            alias_to_skill[p_low] = (canonical, category)
            # Single-letter skills like 'C' are handled via strict regex to avoid false positives
            if len(p_low) > 1 and not any(ch in p_low for ch in ("+", "#", ".", "/")):
                patterns.append(nlp.make_doc(p_low))
        if patterns:
            matcher.add(canonical, patterns)

    return nlp, matcher, alias_to_skill, canonical_map


# Context-guarded abbreviations that must appear in uppercase or explicit skill delimiters
UPPERCASE_ABBREVIATIONS = {
    "ML": ("Machine Learning", "Data & AI"),
    "DL": ("Deep Learning", "Data & AI"),
    "NLP": ("Natural Language Processing", "Data & AI"),
    "EDA": ("Data Cleaning", "Data & AI"),
}


def _special_boundary_match(text: str, text_lower: str, alias: str) -> str | None:
    """Match skills containing punctuation or short tokens accurately and return matched text."""
    if alias == "c":
        patterns = [
            r"(?<![a-z0-9+#])(c)(?=\s*/\s*c\+\+|\s+programming\b|\s+language\b)",
            r"c\+\+\s*/\s*(c)(?![a-z0-9+#])",
            r"[:,/]\s*(c)(?=\s*[,/;)\n])",
            r"\(\s*(c)\s*\)",
        ]
        for pat in patterns:
            m = re.search(pat, text_lower)
            if m:
                return text[m.start(1):m.end(1)]
        return None

    escaped = re.escape(alias)
    pattern = rf"(?<![a-z0-9_]){escaped}(?![a-z0-9_])"
    m = re.search(pattern, text_lower)
    return text[m.start():m.end()] if m else None


def normalize_skill_name(raw_skill: str) -> tuple[str, str]:
    """Normalize a user-entered or extracted skill phrase into (CanonicalName, Category)."""
    cleaned = re.sub(r"\s+", " ", (raw_skill or "").strip())
    if not cleaned:
        return "", "Technical"

    _, _, alias_to_skill, canonical_map = _build_skill_indices()
    low = cleaned.lower()

    if low in canonical_map:
        return canonical_map[low]
    if low in alias_to_skill:
        return alias_to_skill[low]

    lemmatizer, _ = _get_nltk_tools()
    try:
        lemmatized = " ".join(lemmatizer.lemmatize(tok) for tok in low.split())
        if lemmatized in alias_to_skill:
            return alias_to_skill[lemmatized]
    except (LookupError, OSError):
        pass

    # Title-case unknown custom skills gracefully while preserving uppercase acronyms
    formatted = " ".join(w if w.isupper() and len(w) <= 5 else w.capitalize() for w in cleaned.split())
    return formatted, "Custom / Additional"


def extract_skills_from_text(text: str) -> list[dict]:
    """Extract technical skills, tools, frameworks, and soft skills from resume text with evidence."""
    if not text or not text.strip():
        return []

    nlp, matcher, alias_to_skill, _ = _build_skill_indices()
    lemmatizer, _ = _get_nltk_tools()

    doc = nlp(text)
    found: dict[str, dict] = {}

    def record_match(canonical: str, category: str, phrase: str, confidence: float, method: str):
        existing = found.get(canonical)
        evidence = f"Matched '{phrase.strip()}' via {method}"
        if not existing or confidence > existing["confidence"]:
            found[canonical] = {
                "skill_name": canonical,
                "category": category,
                "source": "nlp",
                "confidence": round(confidence, 2),
                "matched_phrase": phrase.strip(),
                "evidence": evidence,
            }

    # 1. spaCy PhraseMatcher pass (case-insensitive exact multi-word & token phrase matching)
    for match_id, start, end in matcher(doc):
        canonical = nlp.vocab.strings[match_id]
        span_text = doc[start:end].text
        _, category = normalize_skill_name(canonical)
        record_match(canonical, category, span_text, 0.97, "spaCy PhraseMatcher")

    # 2. Punctuation-aware & boundary-aware pass for symbols (C++, Node.js, CI/CD, C, etc.)
    text_lower = text.lower()
    for alias, (canonical, category) in alias_to_skill.items():
        if len(alias) == 1 or any(ch in alias for ch in ("+", "#", ".", "/", "-")):
            matched_span = _special_boundary_match(text, text_lower, alias)
            if matched_span:
                record_match(canonical, category, matched_span, 0.95, "boundary pattern")

    # 3. Case-sensitive uppercase abbreviation pass (avoids false positives like '500ml' or 'dl')
    for abbr, (canonical, category) in UPPERCASE_ABBREVIATIONS.items():
        m = re.search(rf"(?<![A-Za-z0-9]){re.escape(abbr)}(?![A-Za-z0-9])", text)
        if m:
            record_match(canonical, category, m.group(0), 0.92, "abbreviation check")

    # 4. NLTK lemmatized contiguous n-gram pass (preserves stopwords & punctuation boundaries to prevent false joins)
    try:
        tokens = nltk.word_tokenize(text_lower)
    except (LookupError, OSError):
        tokens = re.findall(r"[a-z0-9+#.\-/]+|[,;()\n]", text_lower)

    lemma_tokens = []
    for tok in tokens:
        if re.fullmatch(r"[a-z0-9+#.\-/]+", tok):
            try:
                lemma = lemmatizer.lemmatize(tok)
            except (LookupError, OSError):
                lemma = tok
            lemma_tokens.append(lemma)
        else:
            # Hard clause boundary prevents matching across commas, slashes, or sentences
            lemma_tokens.append("|")

    for n in (1, 2, 3, 4):
        for i in range(len(lemma_tokens) - n + 1):
            window = lemma_tokens[i : i + n]
            if "|" in window:
                continue
            gram = " ".join(window)
            if gram in alias_to_skill and len(gram) > 1:
                canonical, category = alias_to_skill[gram]
                record_match(canonical, category, gram, 0.90, "NLTK lemmatized n-gram")

    return sorted(found.values(), key=lambda x: (x["category"], x["skill_name"]))


def get_all_known_skills() -> list[dict]:
    """Return the full curated skill catalog for frontend autocomplete."""
    return [{"name": item["name"], "category": item["category"]} for item in SKILL_CATALOG]
