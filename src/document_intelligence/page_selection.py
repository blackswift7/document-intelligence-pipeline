"""Pick the contract passages most likely to answer each field, within a fixed budget.

The opening pages usually hold the title, parties and date, while governing law and
renewal notice sit deeper. Each group gets its own share of the budget, so a strong
match for one field cannot push out the passages another field needs.
"""

import re
from collections.abc import Sequence

from document_intelligence.pdf_extraction import ExtractedPage

OPENING_CHARS = 2600
WINDOW_CHARS = 700
WINDOW_STEP = 350
WINDOWS_PER_FIELD = 2

GOVERNING_LAW = (
    (4, re.compile(r"\b(?:governed|construed|interpreted|enforced)\b.{0,120}\blaws?\b", re.I)),
    (3, re.compile(r"\blaws?\s+of\s+(?:the\s+)?(?:state|commonwealth|province|republic|people)", re.I)),
    (2, re.compile(r"\b(?:governing|applicable|controlling) law\b|\bchoice of law\b", re.I)),
    (1, re.compile(r"\bconflicts? of laws?\b|\bwithout (?:regard|giving effect|reference) to\b", re.I)),
)
DURATION = r"(?:\d+\)?|\b(?:thirty|sixty|ninety|one|two|three|six|twelve)\b\)?)\s*(?:calendar |business )?(?:day|week|month|year)s?"
RENEWAL_NOTICE = (
    (4, re.compile(r"\brenew\w*\b.{0,250}\bunless\b.{0,250}\bnotice\b", re.I)),
    (4, re.compile(r"\bnotice\b.{0,120}\b(?:non-?\s?renew\w*|not (?:to )?(?:renew|extend)|intent\w* (?:not )?to renew)", re.I)),
    (3, re.compile(r"\b(?:automatically|successive|additional)\b.{0,120}\b(?:renew|extend|term|period)", re.I)),
    (2, re.compile(r"\brenew(?:al|ed|s)?\b.{0,200}\bnotice\b|\bnotice\b.{0,200}\brenew(?:al|ed|s)?\b", re.I)),
    (2, re.compile(DURATION + r".{0,120}\b(?:prior to|before|in advance)\b.{0,120}\b(?:expir\w+|end|renew\w*|term)\b", re.I)),
)


def windows(pages: Sequence[tuple[int, str]]):
    """Yield overlapping (page index, start, end) spans cut at spaces."""
    for index, (_, text) in enumerate(pages):
        start = 0
        while start < len(text):
            end = min(start + WINDOW_CHARS, len(text))
            if end < len(text):
                end = max(text.rfind(" ", start + WINDOW_STEP, end), start + WINDOW_STEP)
            yield index, start, end
            if end == len(text):
                break
            space = text.find(" ", start + WINDOW_STEP, end)
            start = space + 1 if space >= 0 else end


def score(text: str, cues) -> int:
    return sum(weight for weight, pattern in cues if pattern.search(text))


def merge(spans):
    """Join overlapping spans on the same page so no text is paid for twice."""
    merged = []
    for index, start, end in sorted(spans):
        if merged and merged[-1][0] == index and start <= merged[-1][2] + 1:
            merged[-1][2] = max(merged[-1][2], end)
        else:
            merged.append([index, start, end])
    return merged


def render(pages, spans) -> str:
    return "\n\n".join(f"[Page {pages[index][0]}]\n{pages[index][1][start:end].strip()}"
                       for index, start, end in merge(spans))


def opening(pages, limit: int):
    spans, remaining = [], limit
    for index, (_, text) in enumerate(pages):
        if remaining <= 0:
            break
        end = min(len(text), remaining)
        spans.append((index, 0, end))
        remaining -= end
    return spans


def select_context(pages: Sequence[ExtractedPage], budget: int) -> str:
    """Return page-tagged passages from the whole document, never longer than budget."""
    cleaned = [(page.page, " ".join(page.text.split())) for page in pages if page.text.strip()]
    spans = opening(cleaned, min(OPENING_CHARS, budget - 200))
    candidates = list(windows(cleaned))
    ranked = {
        name: sorted(((value, span) for span in candidates
                      if (value := score(cleaned[span[0]][1][span[1]:span[2]], cues))),
                     key=lambda item: (-item[0], item[1]))
        for name, cues in (("law", GOVERNING_LAW), ("notice", RENEWAL_NOTICE))
    }

    def add(options, limit):
        taken = 0
        for _, (index, start, end) in options:
            if taken == limit:
                break
            if any(i == index and s <= start and end <= e for i, s, e in merge(spans)):
                continue
            if len(render(cleaned, [*spans, (index, start, end)])) <= budget:
                spans.append((index, start, end))
                taken += 1

    add(ranked["law"], WINDOWS_PER_FIELD)
    add(ranked["notice"], WINDOWS_PER_FIELD)
    add(ranked["law"][:6], 1)
    add(ranked["notice"][:6], 1)
    # Spend what is left on more of the opening, where most labels sit.
    limit = OPENING_CHARS
    while limit < budget:
        limit += 200
        longer = [*opening(cleaned, limit), *spans]
        if len(render(cleaned, longer)) > budget or merge(longer) == merge(spans):
            break
        spans = longer
    return render(cleaned, spans)[:budget]
