"""Find the notice period that stops a contract from renewing, with its source clause."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from document_intelligence.pdf_extraction import ExtractedPage

WORDS = {word: number for number, word in enumerate(
    "one two three four five six seven eight nine ten eleven twelve".split(), 1)}
WORDS |= {"fifteen": 15, "twenty": 20, "thirty": 30, "forty-five": 45, "forty five": 45, "sixty": 60,
          "ninety": 90, "one hundred twenty": 120, "one hundred and twenty": 120,
          "one hundred eighty": 180, "one hundred and eighty": 180}
NUMBER = "|".join(sorted(WORDS, key=len, reverse=True))
DURATION = re.compile(
    rf"(?<![\w.,-])(?:(?P<word>{NUMBER})\s*(?:\(\s*(?P<paren>\d{{1,3}})\s*\))?|\(?(?P<digits>\d{{1,3}})\)?)"
    r"[\s-]+(?:(?:calendar|business|full|consecutive)\s+)?(?P<unit>day|week|month|year)s?\b", re.I)
RENEWAL = re.compile(
    r"\brenew\w*|\bnon-?\s?renew\w*|\bextend(?:ed|s)?\b|\bextension\b|\bthen[- ]current\b|"
    r"\b(?:expiration|expiry|end) (?:date )?of (?:the|its|this|such|any|each|then)\b.{0,40}\bterm\b", re.I)
AUTOMATIC = re.compile(
    r"\bautomatic\w*\b.{0,150}\b(?:renew|exten|continu)\w*|\b(?:renew|exten|continu)\w*\b.{0,150}\bautomatic|"
    r"\b(?:renew|exten|continu)\w*\b.{0,300}\bunless\b|\bunless\b.{0,300}\b(?:renew|exten)\w*|"
    r"\bnon-?\s?renew\w*|\bnot (?:to |be )?(?:renew|extend)", re.I)
NOTICE = re.compile(r"\bnoti(?:ce|fy|fies|fied|fication)\b|\bunless\b.{0,120}\bterminat", re.I)
BEFORE_DURATION = re.compile(
    r"(?:at least|not less than|no less than|not fewer than|no later than|not later than|minimum of|upon|within|"
    r"with|giving|unless|a|by)\s+(?:a\s+)?$", re.I)
AFTER_DURATION = re.compile(
    r"^['’]?\s*(?:(?:prior|advance|written)\b|(?:before|in advance|notice)\b|of the end\b)", re.I)
TERM_LENGTH = re.compile(
    r"^['’]?\s*(?:(?:renewal|extension|extended|additional|successive)\s+)?(?:period|term|extension|renewal|increment|each)s?\b",
    re.I)
INSURANCE = re.compile(r"\binsur(?:ance|er|ers|ed)\b|\bcancell?ation, non-?\s?renewal\b", re.I)
SENTENCE_END = re.compile(r"(?<=[.;!?])\s+(?=[A-Z(\"“])")


@dataclass(frozen=True)
class NoticeClause:
    value: int
    unit: str
    page: int
    quote: str
    strength: int


def clauses(pages: Sequence[ExtractedPage]):
    """Yield (page, text) sentences, letting a sentence run over a page break."""
    text, starts = "", []
    for page in pages:
        starts.append((len(text), page.page))
        text += " ".join(page.text.split()) + " "
    start = 0
    for match in [*SENTENCE_END.finditer(text), None]:
        end = match.start() if match else len(text)
        page = max((number for offset, number in starts if offset <= start), default=1)
        yield page, text[start:end].strip()
        start = match.end() if match else end


def periods(text: str):
    """Yield durations other than term lengths, scored by how clearly they describe notice."""
    for match in DURATION.finditer(text):
        before, after = text[max(0, match.start() - 40):match.start()], text[match.end():match.end() + 60]
        if TERM_LENGTH.match(after):
            continue
        points = 2 * bool(BEFORE_DURATION.search(before)) + 2 * bool(AFTER_DURATION.match(after))
        number = int(match["paren"] or match["digits"] or WORDS[match["word"].lower()])
        if number:
            yield points, number, match["unit"].lower() + "s"


def find_notice(pages: Sequence[ExtractedPage], minimum: int = 6) -> NoticeClause | None:
    """Return the strongest clause, preferring the earliest on ties."""
    rows = [(page, text) for page, text in clauses(pages) if text]
    best = None
    for index, (page, text) in enumerate(rows):
        if len(text) > 1500 or not RENEWAL.search(text) or INSURANCE.search(text):
            continue
        options = [text]
        if index + 1 < len(rows) and re.match(r"(?:such|any such|the|this) (?:written )?noti", rows[index + 1][1], re.I):
            options.append(text + " " + rows[index + 1][1])
        for option in options:
            if not NOTICE.search(option):
                continue
            for points, value, unit in periods(option):
                if not points:
                    continue
                strength = points + 3 * bool(AUTOMATIC.search(option)) + bool(re.search(r"\brenew", option, re.I))
                if strength >= minimum and (best is None or strength > best.strength):
                    best = NoticeClause(value, unit, page, option, strength)
    return best
