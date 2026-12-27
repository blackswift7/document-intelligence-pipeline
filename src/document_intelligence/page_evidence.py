"""Conservative, field-specific witnesses from extracted PDF pages."""

import re
from calendar import month_abbr, month_name
from collections.abc import Iterator
from datetime import date

from document_intelligence.pdf_extraction import ExtractedPage
from document_intelligence.renewal_notice import periods


PARTY_INTRO = re.compile(r"\b(?:by\s+and\s+between|made\s+between|entered\s+into\s+between|between)\b", re.I)
DATE_INTRO = r"\b(?:dated|made|entered into)(?: and entered into)?\s+(?:as of\s+|on\s+|this\s+)?"
LAW_INTRO = (r"\b(?:governed by(?: and (?:construed|interpreted) in accordance with)?|"
             r"(?:construed|interpreted) in accordance with)\s+")
RENEWAL_NOTICE = re.compile(
    r"\b(?:non[- ]?renewal|not (?:to )?renew|intent(?:ion)? not to renew|"
    r"terminate (?:the |a )?renewal)\b|\brenew\w*\b.{0,150}\bunless\b", re.I,
)


def compact(text: str) -> str:
    return " ".join(text.split())


def literal(text: str) -> str:
    return r"(?<!\w)" + re.escape(compact(text)) + r"(?!\w)"


def date_expression(value: date) -> str:
    years = str(value.year)
    short = value.year % 100
    if value.year == short + (2000 if short <= 68 else 1900):
        years = f"(?:{years}|{short:02})"
    day = f"0?{value.day}" if value.day < 10 else str(value.day)
    month = f"0?{value.month}" if value.month < 10 else str(value.month)
    word = f"(?:{month_name[value.month]}|{month_abbr[value.month]}\\.?)"
    return rf"(?:{value.isoformat()}|{month}/{day}/{years}|{word}\s+{day}(?:st|nd|rd|th)?,?\s+{years})(?![\w/-])"


def page_witnesses(field: str, value, page: ExtractedPage) -> Iterator[str]:
    """Yield source spans that satisfy the limited rule for a single field."""
    source = compact(page.text)
    if field == "document_name":
        if page.page == 1:
            lines = [compact(line) for line in page.text.splitlines() if line.strip()][:20]
            for index in range(len(lines)):
                for count in (1, 2, 3):
                    heading = " ".join(lines[index:index + count])
                    if heading.casefold() == compact(value).casefold():
                        yield heading
        return
    if field == "parties":
        if page.page > 2:
            return
        for cue in PARTY_INTRO.finditer(source[:1800]):
            introduction = source[cue.end():cue.end() + 420]
            occurrences = [re.search(literal(name), introduction, re.I) for name in value]
            if all(occurrences):
                ordered = sorted(occurrences, key=lambda match: match.start())
                joins = [introduction[left.end():right.start()] for left, right in zip(ordered, ordered[1:])]
                if len({match.start() for match in ordered}) == len(ordered) and any(
                    re.search(r"\band\b|&", join, re.I) for join in joins
                ):
                    yield source[cue.start():cue.end() + ordered[-1].end()]
        return
    if field == "agreement_date":
        if page.page <= 2:
            for match in re.finditer(DATE_INTRO + date_expression(value), source[:1800], re.I):
                yield match[0]
        return
    if field == "governing_law":
        jurisdiction = (r"(?:the\s+)?(?:laws?\s+of\s+)?(?:the\s+)?"
                        r"(?:(?:state|commonwealth|province)\s+of\s+)?")
        for match in re.finditer(LAW_INTRO + jurisdiction + literal(value), source, re.I):
            prefix = source[max(0, match.start() - 20):match.start()]
            suffix = source[match.end():match.end() + 20]
            if not re.search(r"\b(?:not|never)\s*$", prefix, re.I) and not re.match(r"\s+(?:and|or)\s+", suffix, re.I):
                yield match[0]
        return
    for sentence in re.split(r"(?<=[.;!?])\s+(?=[A-Z(])", source):
        if len(sentence) > 550 or not re.search(r"\bnotice\b", sentence, re.I):
            continue
        if not RENEWAL_NOTICE.search(sentence):
            continue
        # Skip term lengths such as "one (1) year terms"; any other second duration is ambiguous.
        durations = {(number, unit) for _, number, unit in periods(sentence)}
        if durations == {(value.value, value.unit)}:
            yield sentence
