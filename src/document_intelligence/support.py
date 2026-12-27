"""Withhold model answers that the contract's own wording does not support."""

import re
from calendar import month_abbr, month_name
from collections.abc import Sequence
from datetime import date

from document_intelligence.pdf_extraction import ExtractedPage
from document_intelligence.scoring import US_SUFFIX, plain, split_role_text

LAW_CUE = re.compile(r"\blaws?\b", re.I)
LAW_REACH = 160
LAW_ALIASES = {"england": "english", "scotland": "scottish", "peoples republic of china": "prc",
               "germany": "german", "france": "french", "switzerland": "swiss", "israel": "israeli"}


def ordinal(day: int) -> str:
    return rf"0?{day}\s*(?:s\s?t|n\s?d|r\s?d|t\s?h)?"


def date_pattern(value: date) -> re.Pattern:
    """Match the usual written forms of one calendar date."""
    month = rf"(?:{month_name[value.month]}|{month_abbr[value.month]}\.?|{'Sept' if value.month == 9 else month_name[value.month]}\.?)"
    day, year, short = ordinal(value.day), str(value.year), f"{value.year % 100:02}"
    numeric = rf"0?{value.month}[/.-]0?{value.day}[/.-](?:{year}|{short})"
    reverse = rf"0?{value.day}[/.-]0?{value.month}[/.-](?:{year}|{short})"
    return re.compile(
        rf"(?<![\w/-])(?:{value.isoformat()}|{numeric}|{reverse}|{month}\s*{day}\s*,?\s*(?:of\s+)?{year}|"
        rf"{day}\s*(?:\(\w+\)\s*)?(?:day\s+)?(?:of\s+)?[-\s]*{month}\s*,?\s*(?:of\s+)?(?:in the year\s+)?{year})(?![\w/-])", re.I)


def iso_date(value: str) -> str:
    """Rewrite a date with a named month as YYYY-MM-DD; leave anything ambiguous unchanged."""
    text = " ".join(value.replace(",", " ").split())
    months = {name[:3].casefold(): number for number, name in enumerate(month_name) if name}
    match = (re.fullmatch(r"(?P<month>[A-Za-z]+)\.? (?P<day>\d{1,2})(?:st|nd|rd|th)? (?P<year>\d{4})", text, re.I)
             or re.fullmatch(r"(?P<day>\d{1,2})(?:st|nd|rd|th)? (?:day )?(?:of )?(?P<month>[A-Za-z]+)\.? (?P<year>\d{4})",
                             text, re.I))
    if match:
        word = match["month"].casefold()
        number = months.get(word[:3])
        if number and (month_name[number].casefold().startswith(word) or word == "sept"):
            try:
                return date(int(match["year"]), number, int(match["day"])).isoformat()
            except ValueError:
                pass
    return value


def supports_date(value: str, text: str) -> bool:
    try:
        return bool(date_pattern(date.fromisoformat(value)).search(text))
    except ValueError:
        return False


def place_names(value: str) -> list[str]:
    """Split "Ontario, Canada" or "England and Wales" into places, without a US country name."""
    names = []
    for part in re.split(r"[,;/]|\band\b", US_SUFFIX.sub("", value.strip().casefold())):
        name = re.sub(r"^(?:the )?(?:laws? of )?(?:the )?(?:(?:state|commonwealth|province) of )?(?:the )?", "",
                      plain(part))
        if name:
            names += [name, LAW_ALIASES[name]] if name in LAW_ALIASES else [name]
    return names


def supports_law(value: str, text: str) -> bool:
    """Require a named place beside the word "law", as in "laws of the State of X" or "X law"."""
    places = "|".join(map(re.escape, place_names(value)))
    if not places:
        return False
    pattern = re.compile(
        rf"\blaws?\b.*\b(?:of|in|for)\b.*\b(?:{places})\b|\b(?:{places}) (?:\w+ )?laws?\b|"
        rf"\b(?:{places})\b.*\blaws thereof\b")
    return any(pattern.search(plain(text[max(0, match.start() - 100):match.end() + LAW_REACH]))
               for match in LAW_CUE.finditer(text))


def supports_name(value: str, letters: str) -> bool:
    """Compare without spaces, which PDF text often adds or drops inside names."""
    name = plain(split_role_text(value)[0]).replace(" ", "")
    return bool(name) and name in letters


def withhold_unsupported(fields: dict, pages: Sequence[ExtractedPage]) -> tuple[dict, dict]:
    """Return the supported fields, and the answers that were withheld."""
    text = " ".join(" ".join(page.text.split()) for page in pages)
    letters = plain(text).replace(" ", "")
    fields = dict(fields)
    if fields["agreement_date"] is not None:
        fields["agreement_date"] = iso_date(fields["agreement_date"])
    kept, withheld = dict(fields), {}
    checks = {"document_name": lambda value: supports_name(value, letters),
              "agreement_date": lambda value: supports_date(value, text),
              "governing_law": lambda value: supports_law(value, text)}
    for name, check in checks.items():
        if fields[name] is not None and not check(fields[name]):
            kept[name], withheld[name] = None, fields[name]
    if fields["parties"]:
        missing = [party for party in fields["parties"] if not supports_name(party, letters)]
        if missing:
            kept["parties"] = [party for party in fields["parties"] if party not in missing] or None
            withheld["parties"] = missing
    return kept, withheld
